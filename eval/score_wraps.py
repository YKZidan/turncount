"""Scores a result on PHerc0139 against the team's finished turns 23 to 59.

No weight was chosen on this scroll. Every table is printed twice. Five of the finished turns (35,
41, 45, 46 and 50) were left out by hand after looking at them: they are partial or lie on their
neighbour, so how many turns a step across them counts is not known. "Without" compares only turns
between them; "with" takes all finished turns and believes their numbers, so mistakes of the numbers
count as mistakes of the result there. The offset printed for every group of turns between them is
the same where the finished turns and the result agree on the count from one group to the next.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from common import DISTANCES, distance_class, job_of, options
from PIL import Image
from scipy.spatial import cKDTree

from turncount.constraints import KINDS
from turncount.evidence import Evidence
from turncount.job import need
from turncount.join import joined_windows
from turncount.scroll import angles, wrap
from turncount.settings import WINDOW

Image.MAX_IMAGE_PIXELS = None       # the surfaces are larger than Pillow's limit for pictures

UNSURE = (35, 41, 45, 46, 50)       # finished turns that are left out
BETWEEN = (35, 41, 45, 50)          # the groups of turns begin and end here
GROUPS = ("23-34", "36-40", "42-44", "47-49", "51-59")
SEAMS = ((35, 0.39), (51, 0.69), (60, 0.17))    # angle at which the turns below that number begin
TOLERANCE = 4.0                     # voxels between a node and the finished surface
RIGHT = 0.3                         # turns
SHARE = 0.15                        # of the points of the finished surfaces that are used


def finished_turns(
    truth: Path, z0: int, z1: int, axis: np.ndarray, sense: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points of the finished turns, their turn number, and their winding coordinate.

    The turn number changes where the surfaces begin, not at angle zero. The grids are filled in
    four times along both directions, so that every node on them finds a point close by.
    """
    points, windings = [], []
    for number in range(23, 60):
        folder = truth / "wraps" / f"w{number:03d}"
        if not folder.exists():
            continue
        grid = np.stack([np.array(Image.open(folder / f"{c}.tif")) for c in "zyx"], -1)
        valid = (grid > 0).all(-1)
        rows = valid.any(1)
        grid, valid = grid[rows], valid[rows]
        height = np.nanmedian(np.where(valid, grid[..., 0], np.nan), 1)
        rows = (height > z0 - 60) & (height < z1 + 60)
        grid, valid = grid[rows], valid[rows]
        if not len(grid):
            continue
        seam = next(angle for below, angle in SEAMS if number < below)
        angle = angles(grid.reshape(-1, 3), axis).reshape(valid.shape)
        unrolled = np.full(valid.shape, np.nan)     # angle without a jump, from the seam on
        for row in range(len(grid)):
            columns = np.flatnonzero(valid[row])
            if len(columns) > 3:
                along = np.unwrap(angle[row, columns], period=1.0)
                unrolled[row, columns] = along - np.rint(along[0] - seam)
        table = np.dstack([grid, number + sense * (unrolled - seam)])
        whole = valid[:-1, :-1] & valid[1:, :-1] & valid[:-1, 1:] & valid[1:, 1:]
        for s in (0, 0.25, 0.5, 0.75):
            for t in (0, 0.25, 0.5, 0.75):
                filled = (
                    (1 - s) * (1 - t) * table[:-1, :-1] + s * (1 - t) * table[1:, :-1]
                    + (1 - s) * t * table[:-1, 1:] + s * t * table[1:, 1:]
                )[whole]
                use = (filled[:, 0] >= z0) & (filled[:, 0] < z1) & np.isfinite(filled[:, 3])
                points.append(filled[use, :3])
                windings.append(filled[use, 3])
    if not points:
        raise SystemExit(f"No finished turn in {truth / 'wraps'} reaches slices {z0} to {z1}")
    winding = np.concatenate(windings)
    turn = np.ceil(winding - 1e-6) if sense < 0 else np.floor(winding + 1e-6)
    seam = np.select([turn < 34.5, turn < 50.5], [SEAMS[0][1], SEAMS[1][1]], SEAMS[2][1])
    return np.concatenate(points), turn, winding + sense * seam


class FinishedTurns:
    """Looks up which finished turn a point lies on, in the slices of one window."""

    def __init__(self, truth: Path, z0: int, z1: int, axis: np.ndarray, sense: int, rng) -> None:
        points, turn, winding = finished_turns(truth, z0, z1, axis, sense)
        some = rng.random(len(points)) < SHARE
        self.tree = cKDTree(points[some])
        self.turn, self.winding = turn[some], winding[some]

    def at(self, position: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Winding coordinate (nan on no finished turn), turn, and group; -1 for turns left out."""
        distance, nearest = self.tree.query(position, distance_upper_bound=TOLERANCE)
        found = np.isfinite(distance)
        nearest = np.where(found, nearest, 0)
        turn = np.where(found, self.turn[nearest], -1).astype(int)
        group = np.where(np.isin(turn, UNSURE), -1, np.digitize(turn, BETWEEN))
        return np.where(found, self.winding[nearest], np.nan), turn, group


def print_table(title: str, turns: np.ndarray, right: np.ndarray, sure: np.ndarray) -> None:
    """Two rows with the share right by turns apart: without and with the turns left out by hand."""
    for name, use in (("without the five", sure), ("with them", np.ones(len(sure), bool))):
        kind = distance_class(turns[use])
        cells = [
            f"{distance}: {right[use][kind == i].mean():.1%} of {(kind == i).sum()}"
            for i, distance in enumerate(DISTANCES) if (kind == i).any()
        ]
        print(f"  {title}, {name}:", " | ".join(cells))


def score_constraint(
    turn: np.ndarray, angle: np.ndarray, true: np.ndarray, group: np.ndarray, sense: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """All pairs of points of a constraint: turns it counts, is that right, are both turns sure?"""
    inner, outer = np.triu_indices(len(turn), 1)
    counted = turn[outer] - turn[inner]
    apart = true[outer] - true[inner] - sense * wrap(angle[outer] - angle[inner])
    sure = (group[inner] == group[outer]) & (group[inner] >= 0)
    return counted, np.abs(apart - counted) < RIGHT, sure


def main() -> None:
    parser = options(__doc__, "PHerc0139", 8000, -1)
    parser.set_defaults(z0=4000)
    chosen = parser.parse_args()
    job = job_of(chosen)
    with np.load(need(job.constraints / "constraints.npz", "constraints")) as data:
        points = dict(data)
    rng = np.random.default_rng(0)
    nodes_judged = []       # group, turn, error of every node on a finished turn
    pairs_judged = []       # turns apart, right?, sure?
    of_kind = [[], []]      # the same for pairs along chains and along lines
    whole = [[], []]        # per chain and line with two points on finished turns: any mistake?
    for start, window in joined_windows(job.refined, job).items():
        axis = Evidence.load(job.evidence_file(start)).axis
        finished = FinishedTurns(chosen.truth, start, start + WINDOW, axis, job.sense, rng)
        nodes = window.nodes()
        true, turn, group = finished.at(nodes.position)
        node = np.flatnonzero(np.isfinite(true))
        found, true, turn, group = nodes.winding[node], true[node], turn[node], group[node]
        nodes_judged.append(np.stack([group, turn, found - true], 1))

        # random pairs of nodes in one direction: up to 40 slices and 0.01 turns apart
        angle = angles(nodes.position[node], axis)
        ray = (nodes.position[node, 0] // 40).astype(int) * 1000 + (angle * 100).astype(int)
        order = np.argsort(ray, kind="stable")
        for members in np.split(order, np.flatnonzero(np.diff(ray[order])) + 1):
            if len(members) < 2:
                continue
            a, b = rng.choice(members, 12), rng.choice(members, 12)
            apart = true[b] - true[a]
            sure = (group[a] == group[b]) & (group[a] >= 0)
            right = np.abs(found[b] - found[a] - apart) < RIGHT
            use = np.rint(apart) > 0
            pairs_judged.append(np.stack([np.rint(apart), right, sure], 1)[use])

        # every constraint belongs to the window that its first point lies in
        height = points["position"][:, 0]
        for kind in range(len(KINDS)):
            here = (points["kind"] == kind) & (height >= start) & (height < start + WINDOW)
            here = np.flatnonzero(here)
            position = points["position"][here].astype(float)
            true, _, group = finished.at(position)
            known = np.isfinite(true)
            here, position, true, group = here[known], position[known], true[known], group[known]
            angle, counted = angles(position, axis), points["turn"][here]
            cuts = np.flatnonzero(np.diff(points["constraint"][here])) + 1
            for part in np.split(np.arange(len(here)), cuts):
                if len(part) < 2:
                    continue
                pairs = score_constraint(
                    counted[part], angle[part], true[part], group[part], job.sense
                )
                of_kind[kind].append(np.stack(pairs, 1))
                _, right, sure = pairs
                whole[kind].append((right[sure].all(), sure.any(), right.all()))

    group, turn, error = np.concatenate(nodes_judged).T
    for i, name in enumerate(GROUPS):
        here = group == i
        if not here.any():
            continue
        slipped = np.rint(error[here]).astype(int)
        offsets, count = np.unique(slipped, return_counts=True)
        common = offsets[count.argmax()]
        own = []
        for number in np.unique(turn[here]):
            own.append(np.unique(slipped[turn[here] == number], return_counts=True)[1].max()
                       / (turn[here] == number).sum())
        print(f"turns {name}: {here.sum()} nodes, {(abs(error[here] - common) < RIGHT).mean():.1%} "
              f"with one common offset ({common:+d}); each turn on its own: mean "
              f"{np.mean(own):.1%}, worst {np.min(own):.1%}")
    print("share right by turns apart, without and with the five turns left out by hand "
          f"({', '.join(map(str, UNSURE))}: partial, or lying on their neighbour)")
    turns, right, sure = np.concatenate(pairs_judged).T
    print_table("pairs of nodes in one direction", turns, right, sure == 1)
    for kind, name in enumerate(KINDS):
        if not of_kind[kind]:
            continue
        turns, right, sure = np.concatenate(of_kind[kind]).T
        print_table(f"along the exported {name}s", turns, right, sure == 1)
        right_without, judged_without, right_with = np.array(whole[kind], bool).T
        print(f"  {name}s without any mistake: {right_without[judged_without].mean():.1%} of "
              f"{judged_without.sum()} without the five, {right_with.mean():.1%} of "
              f"{len(right_with)} with them")


if __name__ == "__main__":
    main()
