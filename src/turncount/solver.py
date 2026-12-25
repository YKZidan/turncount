"""Step `solve`: a whole number of turns for every node of a window.

The winding coordinate of a node is its turn number plus (or, for sense -1, minus) its angle around
the axis. A link says how the coordinates of two nodes differ, and with their angles known that is a
whole difference between their turn numbers. The solver finds the numbers that go against the links
with the least total cost.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, replace
from functools import partial

import numpy as np
from scipy.sparse import coo_matrix

from . import _core, settings
from .evidence import Evidence, SheetLinks, StepLinks
from .job import Job, need, run_parallel, save_npz, window_file
from .scroll import angles, wrap


@dataclass
class TurnLinks:
    """Evidence that turn[b] - turn[a] = difference for pairs (a, b)."""

    pairs: np.ndarray
    difference: np.ndarray
    too_few: np.ndarray     # cost of every turn below `difference`
    too_many: np.ndarray    # cost of every turn above it
    is_step: np.ndarray     # next-sheet link rather than same-sheet link

    def error(self, turn: np.ndarray) -> np.ndarray:
        """Turns by which an answer goes against every link."""
        return turn[self.pairs[:, 1]] - turn[self.pairs[:, 0]] - self.difference

    @property
    def weight(self) -> np.ndarray:
        return np.minimum(self.too_few, self.too_many)


def weigh_links(
    sheet: SheetLinks, steps: StepLinks, angle: np.ndarray, sense: int
) -> TurnLinks:
    """Turns the links of a window into costs. The tables in settings.py hold the weights."""

    def across_seam(pairs: np.ndarray) -> np.ndarray:
        """Whole turns to add where the short way between two nodes passes angle zero."""
        difference = angle[pairs[:, 1]] - angle[pairs[:, 0]]
        return sense * np.rint(wrap(difference) - difference).astype(int)

    support = np.clip(sheet.support, -4, 2).astype(int) + 4
    sheet_cost = (
        settings.SHEET_COST
        * settings.SHEET_COST_BY_SUPPORT[support]
        * np.clip(sheet.contact, 0.5, 1) ** 2
    )

    inwards = steps.turns < 0
    step_pairs = steps.pairs.copy()
    step_pairs[inwards] = step_pairs[inwards][:, ::-1]      # all steps now lead outwards
    turns = np.clip(np.rint(steps.span), 1, settings.MAX_STEP_TURNS).astype(int)
    off = np.maximum(np.abs(steps.span - turns) - settings.SPAN_TOLERANCE, 0)
    step_cost = (
        settings.STEP_COST
        * settings.STEP_COST_BY_SUPPORT[np.digitize(steps.support, settings.STEP_SUPPORT_EDGES)]
        * np.exp(-(off**2) / (2 * settings.SPAN_SPREAD**2))
        * settings.STEP_COST_BY_TURNS[turns]
        * np.clip(steps.span / settings.FULL_SPAN, 0, 1)
    )

    cost = np.concatenate([sheet_cost, step_cost])
    return TurnLinks(
        pairs=np.concatenate([sheet.pairs, step_pairs]),
        difference=np.concatenate([across_seam(sheet.pairs), turns + across_seam(step_pairs)]),
        too_few=cost,
        too_many=cost,
        is_step=np.repeat([False, True], [len(sheet.pairs), len(step_pairs)]),
    )


def merge_parallel(
    pairs: np.ndarray, difference: np.ndarray, too_few: np.ndarray, too_many: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Adds up links that say the same about the same two nodes and drops links to oneself.

    Links are first written with the smaller node in front, which swaps the two costs.
    """
    real = pairs[:, 0] != pairs[:, 1]
    pairs, difference, too_few, too_many = (
        values[real] for values in (pairs, difference, too_few, too_many)
    )
    turned = pairs[:, 0] > pairs[:, 1]
    pairs = np.where(turned[:, None], pairs[:, ::-1], pairs).astype(np.int64)
    difference = np.where(turned, -difference, difference).astype(np.int64)
    too_few, too_many = np.where(turned, too_many, too_few), np.where(turned, too_few, too_many)
    if len(difference) and np.abs(difference).max() >= 1 << 15:
        raise ValueError("two parts differ by more than 32767 turns, which cannot be right")
    count = int(pairs.max()) + 1 if len(pairs) else 1
    key = (pairs[:, 0] * count + pairs[:, 1]) * (1 << 16) + difference + (1 << 15)
    _, first, group = np.unique(key, return_index=True, return_inverse=True)
    return (
        pairs[first].astype(np.int32),
        difference[first].astype(np.int32),
        np.bincount(group, too_few).astype(np.float32),
        np.bincount(group, too_many).astype(np.float32),
    )


def smooth_start(
    n: int, pairs: np.ndarray, difference: np.ndarray, too_few: np.ndarray, too_many: np.ndarray,
    start: np.ndarray, part: np.ndarray,
) -> np.ndarray:
    """Real numbers that nearly minimise the same cost, rounded: a start close to the answer.

    Reweighted least squares, each round solved by conjugate gradients. Every part is shifted by its
    most common fraction first, so that rounding splits as few links as possible.
    """
    a, b = pairs[:, 0], pairs[:, 1]
    x = start.astype(float)
    for round_ in range(settings.SMOOTH_ROUNDS):
        if round_ == 0:
            q = np.minimum(too_few, too_many) + 1e-3
        else:
            error = x[b] - x[a] - difference
            slope = np.where(error > 0, too_many, too_few)
            q = slope / np.maximum(np.abs(error), settings.SMOOTH_FLOOR)
        off_diagonal = coo_matrix(
            (np.concatenate([-q, -q]), (np.concatenate([a, b]), np.concatenate([b, a]))), (n, n)
        ).tocsr()
        diagonal = np.bincount(a, q, n) + np.bincount(b, q, n) + 1e-9
        residual = np.bincount(b, q * difference, n) - np.bincount(a, q * difference, n)
        residual = residual - diagonal * x - off_diagonal @ x
        z = residual / diagonal
        direction = z.copy()
        rho = residual @ z
        for _ in range(settings.SMOOTH_STEPS):
            if rho < 1e-9:
                break
            image = diagonal * direction + off_diagonal @ direction
            step = rho / (direction @ image)
            x += step * direction
            residual -= step * image
            z = residual / diagonal
            new_rho = residual @ z
            direction = z + new_rho / rho * direction
            rho = new_rho
    phase = np.exp(2j * np.pi * x)
    mean = np.bincount(part, phase.real, n) + 1j * np.bincount(part, phase.imag, n)
    fraction = np.angle(mean) / (2 * np.pi)
    return np.rint(x - fraction[part]).astype(np.int32)


def settle(
    n: int, pairs: np.ndarray, difference: np.ndarray, too_few: np.ndarray, too_many: np.ndarray,
    enough: float, start: np.ndarray | None = None, held: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, list[float]]:
    """Whole numbers of least cost for n nodes.

    Returns the connected part of every node, its number, and the cost before the first round and
    after every round. Nodes marked in `held` keep their number from `start`.
    """
    order = np.argsort(-np.minimum(too_few, too_many), kind="stable")
    part, along_best = _core.join_in_order(n, pairs[order], difference[order])
    if start is None:
        start = smooth_start(n, pairs, difference, too_few, too_many, along_best, part)
    held = np.zeros(0, np.uint8) if held is None else held.astype(np.uint8)
    turn, costs = _core.settle(
        start, pairs, difference, too_few, too_many, settings.SOLVE_ROUNDS, enough, held
    )
    return part, turn, costs


def block_key(position: np.ndarray, size: float | np.ndarray, shift: float = 0) -> np.ndarray:
    """Number of the block that holds a position."""
    block = ((position + shift) // size).astype(np.int64)
    return block @ np.array([4_000_000, 2_000, 1])


@dataclass
class Solution:
    turn: np.ndarray        # whole turn number of every node
    angle: np.ndarray       # its angle, in turns
    links: TurnLinks
    cost: float             # of all links the answer goes against

    @property
    def error(self) -> np.ndarray:
        return self.links.error(self.turn)


def disturb(links: TurnLinks, position: np.ndarray, rng: np.random.Generator) -> TurnLinks:
    """The same links with other costs, each a few times higher or lower.

    Half of the noise is the same for all links of one kind in a block, because evidence is good or
    bad in whole regions.
    """
    block = (position[links.pairs[:, 0]] // settings.NOISE_BLOCK).astype(np.int64)
    block -= block.min(0)
    region = np.ravel_multi_index(block.T, block.max(0) + 1)
    shared = rng.normal(size=(region.max() + 1, 2))[region, links.is_step.astype(int)]
    noise = (shared + rng.normal(size=len(region))) / np.sqrt(2)
    factor = np.exp(settings.NOISE_SPREAD * noise)
    return replace(links, too_few=links.too_few * factor, too_many=links.too_many * factor)


def solve(
    evidence: Evidence, sense: int, start: np.ndarray | None = None,
    held: np.ndarray | None = None, rng: np.random.Generator | None = None,
) -> Solution:
    """Turn numbers for the nodes of one window.

    Nodes are first glued into pieces along the links that are practically certain, but only inside
    blocks, so that a wrong glue stays small. After the first answer the pieces are made again with
    the block borders moved by half a block, so that no cut has to follow a border.

    With `start` the search begins at those turn numbers; nodes marked in `held` keep them. With
    `rng` the costs of the links are disturbed first.
    """
    position = evidence.nodes[:, :3]
    angle = angles(evidence.nodes, evidence.axis)
    sheet, steps = evidence.sheet, evidence.steps
    links = weigh_links(sheet, steps, angle, sense)
    if rng is not None:
        links = disturb(links, position, rng)
    a, b = links.pairs[:, 0], links.pairs[:, 1]
    n = len(position)
    certain = np.concatenate([
        (sheet.support >= settings.PIECE_MIN_SUPPORT)
        & (sheet.contact >= settings.PIECE_MIN_CONTACT),
        np.zeros(len(steps.pairs), bool),
    ])

    # with a start given, the unknown is the number of turns to add to it
    base = np.zeros(n, np.int64) if start is None else np.asarray(start, np.int64)
    difference = links.difference - (base[b] - base[a])
    turn = None if start is None else np.zeros(n, np.int32)

    for round_ in range(2):
        block = block_key(position, settings.PIECE_BLOCK, round_ * settings.PIECE_BLOCK / 2)
        glue = certain & (block[a] == block[b])
        if turn is not None:
            glue &= turn[b] - turn[a] == difference
        root, inside = _core.join_in_order(n, links.pairs[glue], difference[glue])
        roots, first, piece = np.unique(root, return_index=True, return_inverse=True)
        merged = merge_parallel(
            piece[links.pairs], difference + inside[a] - inside[b], links.too_few, links.too_many
        )
        _, piece_turn, costs = settle(
            len(roots),
            *merged,
            enough=settings.ENOUGH_WINDOW,
            start=None if turn is None else (turn - inside)[first].astype(np.int32),
            held=None if held is None else np.bincount(piece, held) > 0,
        )
        turn = piece_turn[piece] + inside
    return Solution(turn=turn + base, angle=angle, links=links, cost=costs[-1])


def find_clusters(position: np.ndarray, links: TurnLinks, error: np.ndarray) -> np.ndarray:
    """Groups of nodes on one sheet that agree with each other, cut into blocks.

    When windows are joined, a cluster moves as one. Returns the number of the cluster per node.
    """
    a, b = links.pairs[:, 0], links.pairs[:, 1]
    block = block_key(position, np.array(settings.CLUSTER_BLOCK))
    agree = (error == 0) & (block[a] == block[b]) & ~links.is_step
    no_turn = np.zeros(agree.sum(), np.int32)
    root, _ = _core.join_in_order(len(position), links.pairs[agree], no_turn)
    _, cluster = np.unique(root, return_inverse=True)
    return cluster.astype(np.int32)


def share_against(n: int, links: TurnLinks, error: np.ndarray) -> np.ndarray:
    """Share of the evidence at every node that the answer goes against."""
    weight = links.weight
    against = total = 0
    for end in (0, 1):
        against = against + np.bincount(links.pairs[:, end], weight * (error != 0), n)
        total = total + np.bincount(links.pairs[:, end], weight, n)
    return against / np.maximum(total, 1e-6)


def describe_errors(links: TurnLinks, error: np.ndarray) -> str:
    """How much of each kind of link an answer goes against, for the log."""
    wrong = error != 0
    sheet, step = (wrong[links.is_step == kind].mean() for kind in (False, True))
    return f"goes against {sheet:.2%} of the sheet links and {step:.2%} of the steps"


def solve_window(job: Job, start: int) -> None:
    """Numbers one window and saves nodes, turn numbers, clusters and the links between clusters."""
    path = window_file(job.solved, start)
    if path.exists():
        return
    began = time.time()
    evidence = Evidence.load(job.evidence_file(start))
    n = len(evidence.nodes)
    if n < settings.MIN_WINDOW_NODES:
        save_npz(path, empty=True)
        print(f"{job.scroll} {start}: only {n} nodes, left empty", flush=True)
        return
    solution = solve(evidence, job.sense)
    links, error = solution.links, solution.error
    cluster = find_clusters(evidence.nodes[:, :3], links, error)
    pairs, difference, too_few, too_many = merge_parallel(
        cluster[links.pairs], -error, links.too_few, links.too_many
    )
    save_npz(
        path,
        position=evidence.nodes[:, :3],
        normal=evidence.nodes[:, 3:6].astype(np.float16),
        turn=solution.turn.astype(np.int32),
        angle=solution.angle.astype(np.float32),
        against=share_against(n, links, error).astype(np.float16),
        cluster=cluster,
        cluster_pairs=pairs,
        cluster_difference=difference,
        cluster_too_few=too_few,
        cluster_too_many=too_many,
        slices=evidence.slices,
        sense=job.sense,
        cost=solution.cost,
    )
    print(
        f"{job.scroll} {start}: {n} nodes, {cluster.max() + 1} clusters, "
        f"{describe_errors(links, error)}, cost {solution.cost:.0f}, "
        f"{time.time() - began:.0f} s",
        flush=True,
    )


def solve_windows(job: Job, jobs: int = 1) -> None:
    """Numbers every window on its own."""
    run_parallel(partial(solve_window, job), job.starts, jobs)


def repeat_window(job: Job, start: int) -> None:
    """Solves a window again and again with disturbed evidence, each time from the beginning.

    Where the numbers are certain all answers agree. Where a slip costs little, some of them slip
    and others do not. What is saved is by how many turns each answer differs from the first one.
    """
    path = window_file(job.repeats, start)
    if path.exists():
        return
    began = time.time()
    with np.load(need(window_file(job.solved, start), "solve")) as data:
        if "empty" in data:
            save_npz(path, empty=True)
            return
        turn = data["turn"]
    evidence = Evidence.load(job.evidence_file(start))
    moved = np.stack([
        solve(evidence, job.sense, rng=np.random.default_rng([start, number])).turn - turn
        for number in range(settings.REPEATS)
    ])
    save_npz(path, moved=np.clip(moved - most_common(moved), -127, 127).astype(np.int8))
    print(
        f"{job.scroll} {start}: solved {settings.REPEATS} more times, "
        f"{time.time() - began:.0f} s",
        flush=True,
    )


def most_common(moved: np.ndarray) -> np.ndarray:
    """The most common value of every row, as a column."""
    values = [np.unique(row, return_counts=True) for row in moved]
    return np.array([[value[count.argmax()]] for value, count in values])


def repeat_windows(job: Job, jobs: int = 1) -> None:
    """Solves every window again with disturbed evidence."""
    run_parallel(partial(repeat_window, job), job.starts, jobs)
