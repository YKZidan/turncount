"""Does every hand-checked surface patch of PHercParis4 keep one turn number?

Every second point of a patch is looked up among the numbered nodes, in both directions of its grid,
so a patch of 400 grid points counts as one of 100. A patch is followed over angle zero by its own
connections, so all its points should have the same turn number.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from common import attach, job_of, options
from scipy.spatial import cKDTree

from turncount import _core
from turncount.evidence import Evidence
from turncount.job import Job
from turncount.join import joined_windows
from turncount.lengths import turn_span
from turncount.scroll import angles, wrap
from turncount.settings import WINDOW

EVERY = 2               # points of a patch that are used, in both directions
PAIRS = 200_000         # pairs of points drawn to test the trust
PAIR_SPREAD = 150       # voxels, in each direction, by which they are apart
TOLERANCE = 4.0         # voxels across the sheet between a point and its node
SIZES = ((20, 100), (100, 400), (400, 2000), (2000, 10**9))     # answered points per patch


def read_patches(
    truth: Path, z0: int, z1: int, least: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points of all patches between two slices, their patch, and pairs of grid neighbours."""
    points, patch, links = [], [], []
    count = 0
    for number, file in enumerate(sorted((truth / "patches").glob("*.npz"))):
        with np.load(file) as data:
            grid = data["points"][::EVERY, ::EVERY]
        valid = (grid > 0).all(-1) & (grid[..., 0] >= z0) & (grid[..., 0] < z1)
        if valid.sum() < least:
            continue
        index = np.full(valid.shape, -1)
        index[valid] = np.arange(valid.sum()) + count
        count += int(valid.sum())
        points.append(grid[valid].astype(float))
        patch.append(np.full(valid.sum(), number))
        for a, b in ((index[:-1], index[1:]), (index[:, :-1], index[:, 1:])):
            both = (a >= 0) & (b >= 0)
            links.append(np.stack([a[both], b[both]], 1))
    if not points:
        raise SystemExit(f"No patch in {truth / 'patches'} lies between slices {z0} and {z1}")
    return np.concatenate(points), np.concatenate(patch), np.concatenate(links)


def number_points(
    job: Job, points: np.ndarray, angle: np.ndarray, axis: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Turn number of every point and its trust, from the node it lies on; nan if there is none."""
    turn, trust = np.full(len(points), np.nan), np.full(len(points), np.nan)
    windows = joined_windows(job.refined, job)
    span = turn_span(windows)
    for start, window in windows.items():
        here = np.flatnonzero((points[:, 0] >= start) & (points[:, 0] < start + WINDOW))
        nodes = window.nodes(span)
        if not len(here) or len(nodes.position) < 100:
            continue
        node = attach(points[here], nodes.position, nodes.normal, TOLERANCE)
        here, node = here[node >= 0], node[node >= 0]
        between = wrap(angles(nodes.position[node], axis) - angle[here])
        turn[here] = np.rint(
            nodes.winding[node] - job.sense * between - job.sense * angle[here]
        )
        trust[here] = nodes.trust[node]
    return turn, trust


def score_trust(
    points: np.ndarray, part: np.ndarray, turn: np.ndarray, trust: np.ndarray
) -> None:
    """Do two points of one patch, some way apart, have one turn number?

    Whole patches are no test of the trust, because it is about a point and those around it.
    """
    rng = np.random.default_rng(0)
    first = rng.integers(0, len(points), PAIRS)
    aim = points[first] + rng.normal(size=(PAIRS, 3)) * PAIR_SPREAD
    second = cKDTree(points).query(aim)[1]
    far = np.linalg.norm(points[second] - points[first], axis=1) > PAIR_SPREAD / 2
    use = far & (part[first] == part[second])
    first, second = first[use], second[use]
    same = turn[first] == turn[second]
    lower = np.minimum(trust[first], trust[second])
    for level in (0, 0.5, 0.7, 0.85, 0.95):
        sure = lower >= level
        print(f"pairs of points on one patch, {PAIR_SPREAD / 2:.0f} voxels or more apart, trust of "
              f"both at least {level:.2f}: {sure.mean():.1%} of {len(lower)}, "
              f"{same[sure].mean():.1%} have the same turn number")


def main() -> None:
    chosen = options(__doc__, "PHercParis4", 18946, 1).parse_args()
    job = job_of(chosen)
    points, _, links = read_patches(chosen.truth, job.z0, job.z1, least=4)
    axis = Evidence.load(job.evidence_file(job.starts[0])).axis
    angle = angles(points, axis)
    difference = angle[links[:, 1]] - angle[links[:, 0]]
    seam = job.sense * np.rint(wrap(difference) - difference)
    part, own = _core.join_in_order(len(points), links, seam.astype(np.int32))
    turn, trust = number_points(job, points, angle, axis)
    turn -= own

    answered = np.isfinite(turn)
    parts, number = np.unique(part[answered], return_inverse=True)
    pairs, pair, count = np.unique(
        np.stack([number, turn[answered].astype(int)], 1),
        axis=0, return_inverse=True, return_counts=True,
    )
    main_turn = np.zeros(len(parts), int)
    np.maximum.at(main_turn, pairs[:, 0], count)        # points on the most common turn
    size = np.bincount(number)
    whole = main_turn >= 0.99 * size
    print(f"Points are counted after taking every {EVERY}nd grid point in both directions, so a "
          f"patch has about {EVERY**2} times as many grid points as said here.")
    print(f"{len(points)} points on patches, {answered.mean():.1%} answered")
    print(f"all {len(size)} patches: one turn throughout {whole.mean():.1%}, points on the main "
          f"turn {main_turn.sum() / size.sum():.1%}")
    for low, high in SIZES:
        use = (size >= low) & (size < high)
        if use.any():
            name = f"{low} to {high}" if high < 10**9 else f"{low} or more"
            print(f"patches of {name} points: {use.sum()}, one turn throughout "
                  f"{whole[use].mean():.1%}, points on the main turn "
                  f"{main_turn[use].sum() / size[use].sum():.1%}")
    score_trust(points[answered], part[answered], turn[answered], trust[answered])


if __name__ == "__main__":
    main()
