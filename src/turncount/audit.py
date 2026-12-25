"""Step `audit`: checks the order of finished surfaces of a scroll, one per turn.

Surfaces that people or a fit have made are numbered one after another. If two of them lie on the
same sheet, or a sheet between two of them was skipped, every number beyond is off. Here the turns
between each surface and the next are counted with the numbers of the nodes that lie on them, at
many places. Only places count at which all solutions of the window agree on the step.

Finished surfaces can be partial, so each one is also compared with the next but one, where the one
in between has nothing. There the two should be one turn apart, if the numbers go on at another
angle, or two, if the one in between has a hole.

The surfaces have to be tifxyz folders in the voxels of the surface prediction, and their names in
order from the inside out or from the outside in.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .evidence import Evidence
from .job import Job, save_json
from .join import joined_windows
from .scroll import angles, wrap
from .settings import (
    AUDIT_FILL, AUDIT_MAJORITY, AUDIT_MIN_PLACES, AUDIT_NEAR, AUDIT_SECTORS, AUDIT_SLICES, WINDOW
)
from .surfaces import read_grid


def points_between(grid: np.ndarray, z0: float, z1: float) -> np.ndarray:
    """Points on a surface from slice z0 to z1, filled in between the points of its grid."""
    corners = grid[:-1, :-1], grid[1:, :-1], grid[:-1, 1:], grid[1:, 1:]
    near = np.isfinite(sum(corner[..., 0] for corner in corners))
    near &= (corners[0][..., 0] > z0 - 60) & (corners[0][..., 0] < z1 + 60)
    a, b, c, d = (corner[near] for corner in corners)
    steps = np.arange(AUDIT_FILL) / AUDIT_FILL
    points = np.concatenate([
        (1 - s) * (1 - t) * a + s * (1 - t) * b + (1 - s) * t * c + s * t * d
        for s in steps for t in steps
    ])
    return points[(points[:, 0] >= z0) & (points[:, 0] < z1)]


def places_of(
    place: np.ndarray, turn: np.ndarray, off_centre: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """For every place that a surface crosses with one turn number only: the place and a node."""
    order = np.lexsort((off_centre, place))
    place, turn = place[order], turn[order]
    first = np.flatnonzero(np.diff(place, prepend=-1))
    if not len(first):
        return place, order
    one = np.maximum.reduceat(turn, first) == np.minimum.reduceat(turn, first)
    return place[first][one], order[first][one]


@dataclass
class Pair:
    """Places at which the turns from one surface to another were counted."""

    inner: str
    outer: str
    between: str | None = None      # the surface in between, which is missing at these places
    rows: list[np.ndarray] = field(default_factory=list)    # z, y, x, turns, distance in voxels

    @property
    def places(self) -> np.ndarray:
        return np.concatenate(self.rows) if self.rows else np.zeros((0, 5))


def count_steps(job: Job, surfaces: dict[str, np.ndarray]) -> tuple[list[Pair], list[Pair]]:
    """Counts the turns from every surface to the next one, and to the next but one."""
    names = list(surfaces)
    next_ones = [Pair(*pair) for pair in zip(names, names[1:])]
    skipping = [Pair(a, c, b) for a, b, c in zip(names, names[1:], names[2:])]
    for start, window in joined_windows(job.refined, job).items():
        axis = Evidence.load(job.evidence_file(start)).axis
        nodes = window.nodes()
        with np.load(window.path) as data:
            main = np.flatnonzero(window.main[data["cluster"]])
        others = window.other_answers()[:, main]
        angle = angles(nodes.position, axis)
        sector = np.floor(angle * AUDIT_SECTORS)
        off_centre = np.abs(wrap(angle - (sector + 0.5) / AUDIT_SECTORS))
        place = ((nodes.position[:, 0] // AUDIT_SLICES) * AUDIT_SECTORS + sector).astype(np.int64)
        turn = np.rint(nodes.winding - job.sense * angle).astype(int)

        def count(pair: Pair, one: tuple, other: tuple, without: np.ndarray | None = None) -> None:
            shared, i, j = np.intersect1d(one[0], other[0], return_indices=True)
            a, b = one[1][i], other[1][j]
            use = (others[:, b] == others[:, a]).all(0)
            if without is not None:
                use &= ~np.isin(shared, without)
            a, b = a[use], b[use]
            if len(a):
                apart = other[2].query(nodes.position[a])[0]
                pair.rows.append(np.column_stack([nodes.position[a], turn[b] - turn[a], apart]))

        found: list[tuple | None] = []      # per surface: places, their nodes, its points, all
        for name in names:
            points = points_between(surfaces[name], start, start + WINDOW)
            if not len(points):
                found.append(None)
                continue
            tree = cKDTree(points)
            near = tree.query(nodes.position, distance_upper_bound=AUDIT_NEAR)[0]
            here = np.flatnonzero(np.isfinite(near))
            its_place, chosen = places_of(place[here], turn[here], off_centre[here])
            crossed = np.unique(
                (points[:, 0] // AUDIT_SLICES) * AUDIT_SECTORS
                + np.floor(angles(points, axis) * AUDIT_SECTORS)
            ).astype(np.int64)
            found.append((its_place, here[chosen], tree, crossed))
            number = len(found) - 1
            if number > 0 and found[-2] is not None:
                count(next_ones[number - 1], found[-2], found[-1])
            if number > 1 and found[-3] is not None:
                missing = found[-2][3] if found[-2] is not None else np.zeros(0, np.int64)
                count(skipping[number - 2], found[-3], found[-1], missing)
    return next_ones, skipping


def in_order(folder: Path) -> list[Path]:
    """The tifxyz folders in a folder, sorted so that w9 comes before w10."""
    folders = [path for path in folder.iterdir() if (path / "x.tif").exists()]
    return sorted(folders, key=lambda path: [
        (0, int(part), "") if part.isdigit() else (1, 0, part)
        for part in re.split(r"(\d+)", path.name) if part
    ])


def judge(pair: Pair, outwards: int) -> tuple[dict, str]:
    """What is counted most often between two surfaces, as numbers and in words."""
    rows = pair.places
    counted = (rows[:, 3] * outwards).astype(int)
    kinds, number = np.unique(counted, return_counts=True)
    most = int(kinds[number.argmax()])
    share = float(number.max() / len(rows))
    distance = float(np.median(rows[:, 4]))
    if share < AUDIT_MAJORITY:
        verdict = f"UNCLEAR, most often {most} turns apart"
    else:
        verdict = {0: "THE SAME SHEET", 1: "one turn apart"}.get(most, f"{most} TURNS APART")
    line = f"{pair.inner} to {pair.outer}: {verdict} at {share:.0%} of {len(rows)} places, " \
           f"median distance {distance:.0f} voxels"
    if pair.between:
        line = f"where {pair.between} is missing, {line}"
    return {
        "from": pair.inner, "to": pair.outer, "where_missing": pair.between, "places": len(rows),
        "turns_apart": most, "median_distance": round(distance, 1),
        "share": {int(k): round(float(n / len(rows)), 3) for k, n in zip(kinds, number)},
    }, line


def audit(job: Job, folder: Path) -> None:
    """Prints how many turns lie between each surface and the next, and keeps every odd place."""
    surfaces = {path.name: read_grid(path).astype(float) for path in in_order(folder)}
    if len(surfaces) < 2:
        raise ValueError(f"{folder} does not hold two or more tifxyz surfaces")
    for name, grid in surfaces.items():
        if np.isinf(grid).any():
            raise ValueError(f"Surface {name} has points at infinity")
    next_ones, skipping = count_steps(job, surfaces)
    steps = np.concatenate([pair.places for pair in next_ones])
    if len(steps) < AUDIT_MIN_PLACES:
        raise ValueError(
            f"Only {len(steps)} places were found. Are the surfaces in {folder} between slices "
            f"{job.z0} and {job.z1}, in voxels of the surface prediction of {job.scroll}?"
        )
    outwards = -1 if np.median(steps[:, 3]) < 0 else 1      # the names may run from the outside in
    print(f"median distance from one surface to the next: {np.median(steps[:, 4]):.0f} voxels")
    result = []
    odd = []
    for pair in next_ones + skipping:
        rows = pair.places
        if len(rows) < AUDIT_MIN_PLACES:
            if not pair.between:
                print(f"{pair.inner} to {pair.outer}: only {len(rows)} places, no result")
            continue
        entry, line = judge(pair, outwards)
        print(line)
        result.append(entry)
        counted = (rows[:, 3] * outwards).astype(int)
        strange = counted != 1 if not pair.between else (counted < 1) | (counted > 2)
        for row, turns in zip(rows[strange], counted[strange]):
            position = [round(float(value), 1) for value in row[:3]]
            odd.append({
                "from": pair.inner, "to": pair.outer, "zyx": position, "turns_apart": int(turns)
            })
    path = job.folder / "audit.json"
    save_json(path, {"surfaces": str(folder), "pairs": result, "odd_places": odd})
    print(json.dumps({"written": str(path), "odd_places": len(odd)}))
