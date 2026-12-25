"""Steps `join` and `seams`: from windows numbered on their own to one numbering of the scroll.

Two windows share one layer of cells, so the same nodes appear in both and say how the numbers of
one window relate to those of the other. `join` settles all windows at once, moving whole clusters.
`seams` then solves again around every place where two windows meet, with everything half a window
away held to the joined result, so that no answer is left that saw only one side.
"""
from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np

from . import settings
from .evidence import Evidence, SheetLinks, StepLinks
from .job import Job, match_nodes, need, node_key, run_parallel, save_npz, window_file
from .scroll import angles
from .solver import (
    block_key, describe_errors, find_clusters, merge_parallel, most_common, settle, share_against,
    solve, weigh_links
)


def most_common_of(group: np.ndarray, value: np.ndarray) -> np.ndarray:
    """The most common of some whole numbers in every group."""
    lowest = int(value.min())
    width = int(value.max()) - lowest + 1
    kind, count = np.unique(group * width + (value.astype(np.int64) - lowest), return_counts=True)
    order = np.lexsort((count, kind // width))
    last = np.flatnonzero(np.diff(kind[order] // width, append=-1))
    return kind[order][last] % width + lowest


@dataclass
class NodeSet:
    """Nodes of the main part of a scroll that belong to one window."""

    position: np.ndarray    # zyx
    normal: np.ndarray      # unit length, outwards
    winding: np.ndarray     # turn number plus sense times angle: grows by one per turn outwards
    cluster: np.ndarray
    against: np.ndarray     # share of the evidence at the node that the answer goes against
    trust: np.ndarray       # how far the number can be trusted next to those around it


@dataclass
class JoinedWindow:
    """A window together with what `join` found for its clusters."""

    path: Path
    start: int
    shift: np.ndarray       # turns to add, per cluster
    main: np.ndarray        # is the cluster part of the main, connected body of the scroll?
    first_solution: Path    # the window as it was solved on its own
    repeats: Path           # and what came out when it was solved again

    def turns(self) -> np.ndarray:
        """Turn number of every node, in the numbering of the whole scroll."""
        with np.load(self.path) as data:
            return data["turn"] + self.shift[data["cluster"]]

    def other_answers(self) -> np.ndarray:
        """Turns by which every other solution of the window differs from the final numbers.

        One row per solution: the first one, from before the windows were joined, and then those
        with disturbed evidence. A solution as a whole has no fixed first turn, so the most common
        difference is taken out. Only differences between two nodes mean something.
        """
        turn = self.turns()
        with np.load(self.first_solution) as data:
            first = data["turn"] - turn
        with np.load(need(self.repeats, "repeat")) as data:
            moved = np.concatenate([first[None], first + data["moved"].astype(np.int32)])
        return (moved - most_common(moved)).astype(np.int16)

    def trust(self) -> np.ndarray:
        """How far a node's number can be trusted next to those around it, from 0 to 1.

        The share of the other solutions in which the node moves along with most of its block, times
        the share of its own evidence that agrees with it.
        """
        with np.load(self.path) as data:
            position, against = data["position"], data["against"]
        block = np.unique(block_key(position, settings.TRUST_BLOCK), return_inverse=True)[1]
        others = self.other_answers()
        together = np.zeros(len(block))
        for moved in others:
            together += moved == most_common_of(block, moved)[block]
        return together / len(others) * (1 - against)

    def nodes(self, span: tuple[int, int] | None = None) -> NodeSet:
        """Nodes of the main part, if asked only those with turn numbers from span[0] to span[1]."""
        with np.load(self.path) as data:
            cluster = data["cluster"]
            turn = data["turn"] + self.shift[cluster]
            use = self.main[cluster]
            if span is not None:
                use = use & (turn >= span[0]) & (turn <= span[1])
            normal = data["normal"][use].astype(np.float64)
            normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-6)[:, None]
            winding = turn[use] + int(data["sense"]) * data["angle"][use]
            return NodeSet(
                position=data["position"][use].astype(np.float64),
                normal=normal,
                winding=winding.astype(np.float64),
                cluster=cluster[use],
                against=data["against"][use],
                trust=self.trust()[use],
            )


def is_empty(path: Path) -> bool:
    with np.load(path) as data:
        return "empty" in data


def filled_windows(folder: Path, job: Job, step: str) -> list[int]:
    """First slices of the windows in a folder that hold nodes."""
    return [s for s in job.starts if not is_empty(need(window_file(folder, s), step))]


def joined_windows(folder: Path, job: Job) -> dict[int, JoinedWindow]:
    """All windows of a joined folder (`solved` or `refined`), by first slice."""
    step = "seams" if folder == job.refined else "join"
    with np.load(need(folder / "joined.npz", step)) as data:
        shift, part, starts, counts = (data[k] for k in ("shift", "part", "starts", "clusters"))
    ends = np.cumsum(counts)
    size = np.zeros(part.max() + 1, np.int64)       # nodes per connected part
    for start, end, count in zip(starts, ends, counts):
        with np.load(window_file(folder, int(start))) as data:
            nodes = np.bincount(data["cluster"], minlength=count)
        if len(nodes) != count:
            raise ValueError(
                f"The windows in {folder} changed after they were joined. "
                f"Delete {folder / 'joined.npz'} and run `turncount {step}` again."
            )
        np.add.at(size, part[end - count:end], nodes)
    main = part == size.argmax()
    return {
        int(start): JoinedWindow(
            path=window_file(folder, int(start)),
            start=int(start),
            shift=shift[end - count:end],
            main=main[end - count:end],
            first_solution=window_file(job.solved, int(start)),
            repeats=window_file(job.repeats, int(start)),
        )
        for start, end, count in zip(starts, ends, counts)
    }


def shared_agreement(windows: dict[int, JoinedWindow]) -> list[float]:
    """Share of the nodes in two windows with one turn number in both, per pair of windows."""
    agree = []
    below = None
    for window in windows.values():
        with np.load(window.path) as data:
            this = node_key(data["position"]), window.turns(), window.start, data["slices"][1]
        if below is not None and below[3] > window.start:
            low, high = match_nodes(below[0], this[0])
            if len(low):
                agree.append(float((below[1][low] == this[1][high]).mean()))
        below = this
    return agree


def sureness(repeats: Path, cluster: np.ndarray, pairs: np.ndarray) -> np.ndarray:
    """Weight of the links between clusters: the square of the share of solutions that agree.

    Windows disagree about where a slip runs, so something has to give when they are joined. With
    these weights it is a place where the numbers were a guess anyway.
    """
    with np.load(repeats) as data:
        moved = data["moved"]
    size = np.bincount(cluster)
    share = np.ones(len(pairs))
    for row in moved:
        of_cluster = np.rint(np.bincount(cluster, row) / size)
        share += of_cluster[pairs[:, 0]] == of_cluster[pairs[:, 1]]
    share /= len(moved) + 1
    return np.maximum(share**2, settings.LEAST_SURENESS).astype(np.float32)


def join_windows(job: Job) -> None:
    """Finds the turns to add to every cluster of every window, for the whole range at once."""
    path = job.solved / "joined.npz"
    if path.exists():
        return
    began = time.time()
    starts = filled_windows(job.solved, job, "solve")
    if not starts:
        raise ValueError(f"No window between slices {job.z0} and {job.z1} holds any nodes")
    names = ("position", "turn", "cluster", "slices", "cluster_pairs", "cluster_difference",
             "cluster_too_few", "cluster_too_many")
    links = []
    counts = []
    joints = []         # links between the clusters of two windows, one per shared node
    below = None
    for start in starts:
        with np.load(window_file(job.solved, start)) as data:
            window = {name: data[name] for name in names}
        window["first"] = sum(counts)
        counts.append(int(window["cluster"].max()) + 1)
        repeats = need(window_file(job.repeats, start), "repeat")
        sure = sureness(repeats, window["cluster"], window["cluster_pairs"])
        links.append((
            window["cluster_pairs"] + window["first"], window["cluster_difference"],
            window["cluster_too_few"] * sure, window["cluster_too_many"] * sure,
        ))
        if below is not None and below["slices"][1] > start:
            low, high = match_nodes(node_key(below["position"]), node_key(window["position"]))
            pairs = np.stack([
                below["cluster"][low] + below["first"], window["cluster"][high] + window["first"]
            ], 1)
            cost = np.full(len(low), settings.SHARED_NODE_COST)
            joint = (pairs, below["turn"][low] - window["turn"][high], cost, cost)
            joints.append(joint)
        below = window

    n = sum(counts)
    pairs, difference, too_few, too_many = merge_parallel(
        *(np.concatenate(column) for column in zip(*links, *joints))
    )
    part, shift, costs = settle(
        n, pairs, difference, too_few, too_many, enough=settings.ENOUGH_JOIN
    )
    save_npz(path, shift=shift, part=part, starts=starts, clusters=counts, costs=costs)

    agree = [(shift[p[:, 1]] - shift[p[:, 0]] == d).mean() for p, d, _, _ in joints if len(p)]
    print(
        f"{job.scroll}: joined {len(starts)} windows with {n} clusters and {len(pairs)} links, "
        f"cost {costs[0]:.0f} -> {costs[-1]:.0f}, {time.time() - began:.0f} s",
        flush=True,
    )
    if agree:
        print(
            f"shared nodes with one turn number in both windows: {np.mean(agree):.1%}, "
            f"worst pair of windows {min(agree):.1%}",
            flush=True,
        )


def _drop_repeats(first: np.ndarray, second: np.ndarray, count: int) -> np.ndarray:
    """Indices that keep every pair of nodes once."""
    return np.unique(first.astype(np.int64) * count + second, return_index=True)[1]


def _evidence_around(
    below: Evidence, above: Evidence, number_below: np.ndarray, number_above: np.ndarray
) -> tuple[Evidence, np.ndarray]:
    """One piece of evidence out of two windows.

    The numbers say which node of the joint list a node is, or -1 if it is left out. Nodes and links
    that both windows know appear once. Also returns the kept nodes' places in the joint list.
    """
    sheet: list[tuple] = []
    steps: list[tuple] = []
    for window, number in ((below, number_below), (above, number_above)):
        pairs = number[window.sheet.pairs]
        inside = (pairs >= 0).all(1)
        sheet.append((pairs[inside], window.sheet.contact[inside], window.sheet.support[inside]))
        pairs = number[window.steps.pairs]
        inside = (pairs >= 0).all(1)
        steps.append((
            pairs[inside], window.steps.turns[inside], window.steps.span[inside],
            window.steps.support[inside],
        ))
    sheet_columns = [np.concatenate(column) for column in zip(*sheet)]
    step_columns = [np.concatenate(column) for column in zip(*steps)]

    nodes = np.concatenate([below.nodes, above.nodes])
    pairs = np.sort(sheet_columns[0], 1)
    once = _drop_repeats(pairs[:, 0], pairs[:, 1], len(nodes))
    sheet_columns = [column[once] for column in sheet_columns]
    once = _drop_repeats(step_columns[0][:, 0], step_columns[0][:, 1], len(nodes))
    step_columns = [column[once] for column in step_columns]

    used = np.zeros(len(nodes), bool)
    for number in (number_below, number_above):
        used[number[number >= 0]] = True
    renumber = np.cumsum(used) - 1
    sheet_columns[0] = renumber[sheet_columns[0]].astype(np.int32)
    step_columns[0] = renumber[step_columns[0]].astype(np.int32)
    evidence = Evidence(
        nodes=nodes[used],
        sheet=SheetLinks(*sheet_columns),
        steps=StepLinks(*step_columns),
        axis=above.axis,
        slices=(below.slices[0], above.slices[1]),
        usual_gap=above.usual_gap,
    )
    return evidence, np.flatnonzero(used)


def solve_seam(job: Job, joined: dict[int, JoinedWindow], seam: int) -> None:
    """Numbers the nodes within half a window of slice `seam` again and saves their new turns."""
    path = window_file(job.seams, seam)
    if path.exists():
        return
    began = time.time()
    half = settings.WINDOW // 2
    low_window, high_window = joined[seam - settings.WINDOW], joined[seam]
    below = Evidence.load(job.evidence_file(low_window.start))
    above = Evidence.load(job.evidence_file(high_window.start))
    turn = np.concatenate([low_window.turns(), high_window.turns()])

    # the joint list holds the nodes of the lower window and then those of the upper one;
    # a node that both windows know goes by its place in the upper window
    count = len(below.nodes)
    twin = np.full(count, -1)
    in_below, in_above = match_nodes(node_key(below.nodes[:, :3]), node_key(above.nodes[:, :3]))
    twin[in_below] = count + in_above
    height = below.nodes[:, 0]
    number_below = np.where((height >= seam - half) & (height < seam), np.arange(count), -1)
    number_below = np.where(height >= seam, twin, number_below)
    number_above = np.where(
        above.nodes[:, 0] < seam + half, count + np.arange(len(above.nodes)), -1
    )
    # loose parts have no known turn: they stay as they are
    for window, number in ((low_window, number_below), (high_window, number_above)):
        with np.load(window.path) as data:
            number[~window.main[data["cluster"]]] = -1
    number_below[(number_below >= count) & ~np.isin(number_below, number_above)] = -1

    evidence, places = _evidence_around(below, above, number_below, number_above)
    turn = turn[places]
    height = evidence.nodes[:, 0]
    held = (height < seam - half + settings.CELL) | (height >= seam + half - settings.CELL)
    solution = solve(evidence, job.sense, start=turn.astype(np.int32), held=held)
    save_npz(path, key=node_key(evidence.nodes[:, :3]), turn=solution.turn)
    print(
        f"{job.scroll} seam {seam}: {len(turn)} nodes, {(solution.turn != turn).mean():.1%} got a "
        f"new turn, {describe_errors(solution.links, solution.error)}, {time.time() - began:.0f} s",
        flush=True,
    )


def rewrite_window(job: Job, window: JoinedWindow) -> np.ndarray:
    """Puts the new turns of the seams below and above into a copy of a window.

    Clusters and the evidence against every node are worked out again. Returns whether each new
    cluster belongs to the main part.
    """
    with np.load(window.path) as data:
        position, normal, angle, cluster = (
            data[name] for name in ("position", "normal", "angle", "cluster")
        )
    turn = window.turns()
    in_main = window.main[cluster]
    keys = node_key(position)
    for seam in (window.start, window.start + settings.WINDOW):
        path = window_file(job.seams, seam)
        if not path.exists():
            continue
        with np.load(path) as data:
            here, there = match_nodes(keys, data["key"])
            turn[here] = data["turn"][there]
    evidence = Evidence.load(job.evidence_file(window.start))
    n = len(evidence.nodes)
    exact_angle = angles(evidence.nodes, evidence.axis)
    links = weigh_links(evidence.sheet, evidence.steps, exact_angle, job.sense)
    error = links.error(turn)
    cluster = find_clusters(evidence.nodes[:, :3], links, error)
    save_npz(
        window_file(job.refined, window.start),
        position=position,
        normal=normal,
        turn=turn.astype(np.int32),
        angle=angle,
        against=share_against(n, links, error).astype(np.float16),
        cluster=cluster,
        slices=evidence.slices,
        sense=job.sense,
    )
    print(f"{job.scroll} {window.start}: {describe_errors(links, error)}", flush=True)
    return np.bincount(cluster, in_main) > 0.5 * np.bincount(cluster)


def refine_seams(job: Job, jobs: int = 1) -> None:
    """Solves again around every place where two windows meet and writes the refined windows."""
    done = job.refined / "joined.npz"
    if done.exists():
        return
    joined = joined_windows(job.solved, job)
    seams = [start for start in joined if start - settings.WINDOW in joined]
    run_parallel(partial(solve_seam, job, joined), seams, jobs)
    main = [rewrite_window(job, window) for window in joined.values()]
    save_npz(
        done,
        shift=np.zeros(sum(map(len, main)), np.int32),
        part=np.where(np.concatenate(main), 0, 1),
        starts=list(joined),
        clusters=[len(flags) for flags in main],
    )
    shutil.rmtree(job.seams, ignore_errors=True)
