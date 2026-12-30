"""Step `constraints`: winding constraints for a spiral fitter, as VC3D point collections.

Two kinds are written. A chain follows single clean steps from sheet to sheet, so that consecutive
points are one turn apart. A line runs from the inside out at one angle and height and names the
turn of every sheet it meets; it reaches further but depends on the solved numbers alone. Both are
cut wherever the solutions with disturbed evidence do not agree on a step.

Next to the two JSON files, constraints.npz holds the same points as arrays with the evidence
against each of them and the share of solutions that agree, and fit_settings.json the settings that
make the spiral fitter use them.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import settings
from .evidence import Evidence, StepLinks
from .job import Job, content_uuid, save_json, save_npz
from .join import JoinedWindow, NodeSet, joined_windows
from .lengths import turn_span
from .scroll import Frame, angles, wrap
from .settings import WINDOW

KINDS = ("chain", "line")


@dataclass
class Constraint:
    """Points in order from the inside out whose turns are known relative to each other."""

    position: np.ndarray    # zyx
    turn: np.ndarray        # whole numbers, counted from the innermost turn of the run
    against: np.ndarray     # share of the evidence at each point that speaks against its turn
    agree: np.ndarray       # share of all solutions that agree on the step from the point before it


def share_agreeing(answers: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Share of all solutions with as many turns between the nodes a and b as the final one."""
    return ((answers[:, a] == answers[:, b]).sum(0) + 1) / (len(answers) + 1)


def clean_steps(
    steps: StepLinks, turn: np.ndarray, angle: np.ndarray, sense: int, against: np.ndarray
) -> np.ndarray:
    """For every node the next node outwards, or -1.

    Only steps count that are a clean single gap, are well supported, and lead one turn outwards in
    the solved numbers as well.
    """
    inwards = steps.turns < 0
    a = np.where(inwards, steps.pairs[:, 1], steps.pairs[:, 0])
    b = np.where(inwards, steps.pairs[:, 0], steps.pairs[:, 1])
    turned = angle[b] - angle[a]
    solved = np.rint(turn[b] - turn[a] + sense * turned - sense * wrap(turned)).astype(int)
    low, high = settings.CHAIN_SPAN
    good = (
        (np.abs(steps.turns) == 1)
        & (solved == 1)
        & (steps.span > low)
        & (steps.span < high)
        & (steps.support >= settings.CHAIN_MIN_SUPPORT)
        & (np.maximum(against[a], against[b]) < settings.CHAIN_MAX_AGAINST)
    )
    outer = np.full(len(turn), -1)
    order = np.argsort(steps.support[good], kind="stable")      # the best supported step is last
    outer[a[good][order]] = b[good][order]
    return outer


def follow_chains(outer: np.ndarray) -> list[np.ndarray]:
    """Runs of steps from the inside out, every node used once."""
    reached = np.zeros(len(outer), bool)
    reached[outer[outer >= 0]] = True
    used = np.zeros(len(outer), bool)
    chains = []
    for first in np.flatnonzero(~reached & (outer >= 0)):
        chain = [first]
        used[first] = True
        node = outer[first]
        while node >= 0 and not used[node]:
            chain.append(node)
            used[node] = True
            node = outer[node]
        if len(chain) >= settings.CHAIN_MIN_LENGTH:
            chains.append(np.array(chain))
    return chains


def spread_evenly(position: np.ndarray, chains: list[np.ndarray], wanted: int) -> list[np.ndarray]:
    """About `wanted` chains, one per cube of space, the longest in each."""
    if len(chains) < settings.CHAINS_TO_SPREAD:
        return chains
    middle = position[[chain[len(chain) // 2] for chain in chains]]
    edge = (np.prod(np.maximum(np.ptp(middle, 0), settings.CELL)) / wanted) ** (1 / 3)
    cube = (middle // edge).astype(np.int64) @ np.array([1 << 40, 1 << 20, 1])
    longest_first = np.argsort([-len(chain) for chain in chains], kind="stable")
    _, best = np.unique(cube[longest_first], return_index=True)
    return [chains[i] for i in longest_first[best]]


def window_steps(job: Job, window: JoinedWindow) -> tuple[Evidence, np.ndarray, np.ndarray]:
    """Evidence of a window, the next node outwards of every node, and which nodes may be used."""
    evidence = Evidence.load(job.evidence_file(window.start))
    with np.load(window.path) as data:
        outer = clean_steps(
            evidence.steps, window.turns(), data["angle"], job.sense, data["against"]
        )
        main = window.main[data["cluster"]]
    return evidence, outer, main


def window_chains(job: Job, window: JoinedWindow, per_window: int) -> list[Constraint]:
    """Chains of a window, spread evenly, without the layer shared with the next one.

    The first point has the number of its turn, and every step adds one. Turns are cut at angle
    zero, so past it these numbers can be one off from those of the surfaces: a chain counts full
    turns wherever it runs.
    """
    evidence, outer, main = window_steps(job, window)
    inside = main & (evidence.nodes[:, 0] < window.start + WINDOW)
    everyone = np.arange(len(outer))
    agree = share_agreeing(window.other_answers(), everyone, outer)
    sure = inside & (outer >= 0) & inside[outer] & (agree >= settings.MIN_AGREE)
    outer = np.where(sure, outer, -1)
    position = evidence.nodes[:, :3]
    turn = window.turns()
    with np.load(window.path) as data:
        against = data["against"]
    return [
        Constraint(
            position[chain], turn[chain[0]] + np.arange(len(chain)), against[chain],
            np.r_[1.0, agree[chain[:-1]]],
        )
        for chain in spread_evenly(position, follow_chains(outer), per_window)
    ]


def radial_lines(
    nodes: NodeSet, answers: np.ndarray, axis: np.ndarray, sense: int, z0: int, z1: int
) -> list[Constraint]:
    """Lines from the inside out: at one angle and height, the best node nearby on every turn.

    Only nodes about whose distance in turns all solutions agree are put into one line.
    """
    use = (
        (nodes.position[:, 0] >= z0)
        & (nodes.position[:, 0] < z1)
        & (nodes.against < settings.CHAIN_MAX_AGAINST)
    )
    position, winding, against = nodes.position[use], nodes.winding[use], nodes.against[use]
    answers = answers[:, use]
    angle = angles(position, axis)
    turn = np.rint(winding - sense * angle).astype(int)
    radius = np.hypot(
        position[:, 1] - np.interp(position[:, 0], axis[:, 0], axis[:, 1]),
        position[:, 2] - np.interp(position[:, 0], axis[:, 0], axis[:, 2]),
    )
    lines = []
    for z in np.arange(z0 + settings.LINE_HEIGHT // 2, z1, settings.LINE_HEIGHT):
        slab = np.flatnonzero(np.abs(position[:, 0] - z) < settings.LINE_SLAB)
        for number in range(settings.LINE_ANGLES):
            target = (number + 0.5) / settings.LINE_ANGLES
            side = np.abs(angle[slab] - target) * 2 * np.pi * radius[slab]
            near = side < settings.LINE_REACH
            side, node = side[near], slab[near]
            if len(node) < settings.LINE_MIN_LENGTH:
                continue
            cost = side + settings.LINE_AGAINST_COST * against[node]
            node = node[np.lexsort((cost, turn[node]))]
            node = node[np.r_[True, np.diff(turn[node]) > 0]]       # the best of every turn
            # the radius has to grow all the way
            grows = radius[node] > np.r_[-1, np.maximum.accumulate(radius[node])[:-1]]
            node = node[grows]
            # nodes with the same answer in every solution have a sure number of turns between them,
            # whatever lies in the middle
            alike = np.unique(answers[:, node], axis=1, return_inverse=True)[1].ravel()
            for group in range(alike.max() + 1):
                part = node[alike == group]
                if len(part) >= settings.LINE_MIN_LENGTH:
                    lines.append(
                        Constraint(position[part], turn[part], against[part], np.ones(len(part)))
                    )
    return lines


def drop_repeats(constraints: list[Constraint]) -> list[Constraint]:
    """Leaves out constraints with the same points as one before.

    Near the axis two lines at neighbouring angles can find the same nodes, and two collections with
    one identity cannot be imported.
    """
    once: dict[bytes, Constraint] = {}
    for constraint in constraints:
        once.setdefault(constraint.position.tobytes(), constraint)
    return list(once.values())


def write_collections(
    path: Path, constraints: list[Constraint], kind: str, scroll: str, frame: Frame
) -> None:
    """Writes constraints of a scroll in the coordinates of its frame."""
    write_points(path, constraints, kind, scroll, frame.coordinates)


def write_points(
    path: Path, constraints: list[Constraint], kind: str, source: str, coordinates: dict | None
) -> None:
    """Writes VC3D point collections, one per constraint, with relative winding numbers.

    Coordinates are x, y, z, as VC3D wants them. The spiral fitter reads such a file as
    `relative_windings`. Every collection has an identity made from its content, and the file says
    in which volume its coordinates are; vc_object_ingest needs both.
    """
    collections = {}
    point_id = 0
    for number, constraint in enumerate(constraints):
        entries = {}
        for position, turn in zip(constraint.position, constraint.turn):
            point_id += 1
            entries[str(point_id)] = {
                "creation_time": 0,
                "p": [round(float(v), 2) for v in position[::-1]],
                "wind_a": float(turn),
            }
        content = [(entry["p"], entry["wind_a"]) for entry in entries.values()]
        collections[str(number + 1)] = {
            "uuid": content_uuid(source, "constraints", kind, content),
            "name": f"{kind}-{number}",
            "color": [0.0, 0.7, 0.6],
            "metadata": {"winding_is_absolute": False},
            "points": entries,
        }
    data = {"vc_pointcollections_json_version": "1", "collections": collections}
    if coordinates:
        data["coordinates"] = coordinates
    save_json(path, data, indent=None)


def save_points(path: Path, constraints: dict[str, list[Constraint]]) -> None:
    """Saves the points of all constraints as arrays, for filtering by evidence.

    `kind` is 0 for chains and 1 for lines. `constraint` is the number in the name of the
    collection: kind 1 and constraint 12 is "line-12".
    """
    parts = [
        (kind, number, constraint)
        for kind, name in enumerate(KINDS)
        for number, constraint in enumerate(constraints[name])
    ]
    size = [len(constraint.turn) for _, _, constraint in parts]
    empty = Constraint(np.zeros((0, 3)), np.zeros(0, int), np.zeros(0), np.zeros(0))
    everything = [constraint for _, _, constraint in parts] + [empty]
    save_npz(
        path,
        position=np.concatenate([c.position for c in everything]).astype(np.float32),
        turn=np.concatenate([c.turn for c in everything]).astype(np.int32),
        constraint=np.repeat([number for _, number, _ in parts], size).astype(np.int32),
        kind=np.repeat([kind for kind, _, _ in parts], size).astype(np.uint8),
        against=np.concatenate([c.against for c in everything]).astype(np.float32),
        agree=np.concatenate([c.agree for c in everything]).astype(np.float32),
    )


def write_constraints(
    job: Job, frame: Frame, per_window: int = settings.CHAINS_PER_WINDOW
) -> None:
    """Writes chains and lines for the whole range, and the settings that go with them."""
    files = {kind: job.constraints / f"{kind}s.json" for kind in KINDS}
    points_file = job.constraints / "constraints.npz"
    settings_file = job.constraints / "fit_settings.json"
    if all(path.exists() for path in (*files.values(), points_file, settings_file)):
        return
    windows = joined_windows(job.refined, job)
    innermost, _ = turn_span(windows)       # the turn that the surfaces call 0
    chains, lines = [], []
    for start, window in windows.items():
        with np.load(job.evidence_file(start)) as data:
            axis = data["axis"]
        chains += window_chains(job, window, per_window)
        with np.load(window.path) as data:
            main = window.main[data["cluster"]]
        lines += radial_lines(
            window.nodes(), window.other_answers()[:, main], axis, job.sense, start, start + WINDOW
        )
    constraints = {"chain": chains, "line": drop_repeats(lines)}
    for constraint in chains + constraints["line"]:
        constraint.turn = constraint.turn - innermost
    for kind, path in files.items():
        write_collections(path, constraints[kind], kind, job.scroll, frame)
    save_points(points_file, constraints)
    save_json(settings_file, settings.FIT_SETTINGS)
    counts = [
        f"{len(found)} {kind}s with {sum(len(constraint.turn) for constraint in found)} points"
        for kind, found in constraints.items()
    ]
    print(f"{job.scroll}: {' and '.join(counts)} written to {job.constraints}", flush=True)
