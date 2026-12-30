"""A result against surfaces of the Grand Prize scrolls that others have published.

The surfaces (`python eval/download.py segments`) were made by other programs or by hand, and none
of them was used to make turncount. Two questions:

- A surface should stay on one turn. How many of its points have the most common turn number? Parts
  that go around the axis more than once are told apart by their angle.
- Some surfaces are named after their turn, like w058 and w060. Do the exported lines count two
  turns from one to the other?

A point is only judged if it lies on an exported surface of the result.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
from common import job_of, options
from PIL import Image
from scipy.spatial import cKDTree
from score_surfaces import REACH, distance_across

from turncount import _core
from turncount.constraints import KINDS
from turncount.job import Job, need
from turncount.scroll import Scroll, angles, wrap
from turncount.surfaces import read_tifxyz
from turncount.volumes import ChunkStore

ACROSS = 4.0        # voxels between a published surface and a point that lies on it
EVERY = 2           # points of a published surface that are used, in both directions
SAMPLES = 240       # points of a surface that are compared with the surface prediction
BESIDE = 10         # voxels
LEAST = 0.3         # a published surface with a smaller share on the result is not judged. A surface
                    # that lies anywhere has about 0.2, because the sheets are so close together


def exported_turns(folder: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points of the exported surfaces, their turn numbers and their trust."""
    points, turns, trusts = [], [], []
    for file in sorted(folder.glob("z*/[!.]*/meta.json")):
        grid, meta = read_tifxyz(file.parent)
        valid = np.isfinite(grid).all(-1)
        points.append(grid[valid])
        turns.append(np.full(valid.sum(), meta["turn"]))
        trusts.append(np.array(Image.open(file.parent / "trust.tif"))[valid] / 255)
    return np.concatenate(points), np.concatenate(turns), np.concatenate(trusts)


def without_seam(grid_index: np.ndarray, angle: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Whole turns to add to the angle of every point so that it has no jump, and its piece."""
    links = []
    for a, b in ((grid_index[:-1], grid_index[1:]), (grid_index[:, :-1], grid_index[:, 1:])):
        both = (a >= 0) & (b >= 0)
        links.append(np.stack([a[both], b[both]], 1))
    links = np.concatenate(links)
    step = angle[links[:, 1]] - angle[links[:, 0]]
    seam = np.rint(wrap(step) - step).astype(np.int32)
    piece, turns = _core.join_in_order(len(angle), links, seam)
    return turns, piece


def close_to(points: np.ndarray, others: np.ndarray) -> np.ndarray:
    """Which of the others lie in the box around some points?"""
    low, high = points.min(0) - REACH, points.max(0) + REACH
    return ((others > low) & (others < high)).all(1)


def judge_surface(
    name: str, grid: np.ndarray, exported: tuple[np.ndarray, np.ndarray, np.ndarray], job: Job,
    axis: np.ndarray
) -> None:
    """Prints how much of a published surface has one turn number."""
    grid = grid[::EVERY, ::EVERY]
    valid = (grid > 0).all(-1) & (grid[..., 0] >= job.z0) & (grid[..., 0] < job.z1)
    points = grid[valid].astype(float)
    if len(points) < 100:
        return
    near = close_to(points, exported[0])
    surface, turn, trust = (values[near] for values in exported)
    if len(surface) < 100:
        return
    distance, near = cKDTree(surface).query(points, k=8, distance_upper_bound=REACH)
    near = np.where(np.isfinite(distance), near, 0)
    found = np.isfinite(distance[:, 0])
    found &= distance_across(points, surface, near, distance) < ACROSS
    index = np.full(valid.shape, -1)
    index[valid] = np.arange(len(points))
    angle = angles(points, axis)
    turns, piece = without_seam(index, angle)
    found_in_largest = found & (piece == np.bincount(piece).argmax())
    title = f"{name}: {len(points)} points, {found.mean():.0%} on a surface of the result"
    if found.mean() < LEAST:
        print(f"{title}, not judged")
        return
    near = near[:, 0]
    winding = turn[near] + job.sense * (
        angles(surface[near], axis) + wrap(angle - angles(surface[near], axis))
    )
    number = np.rint(winding - job.sense * (angle + turns)).astype(int)
    parts = []
    for least in (0, 0.95):
        use = found_in_largest & (trust[near] >= least)
        if use.any():
            common, count = Counter(number[use].tolist()).most_common(1)[0]
            parts.append(f"{count / use.sum():.0%} of {use.sum()} on turn {common}"
                         + (f" where the trust is {least} or more" if least else ""))
    print(f"{title}; {', '.join(parts)}")


def on_prediction(grid: np.ndarray, store: ChunkStore) -> tuple[float, float]:
    """Share of a published surface that lies on the surface prediction turncount starts from.

    Also the same share for places BESIDE voxels away along the normal, which is what a surface
    gets by chance. Both on SAMPLES random points.
    """
    filled = (grid > 0).all(-1)
    corner = np.argwhere(filled[:-1, :-1] & filled[1:, :-1] & filled[:-1, 1:])
    corner = np.random.default_rng(0).permutation(corner)[:SAMPLES]
    row, column = corner[np.argsort(grid[tuple(corner.T)][:, 0])].T
    points = grid[row, column].astype(float)
    normal = np.cross(grid[row + 1, column] - points, grid[row, column + 1] - points)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-6)[:, None]

    depths = np.arange(-BESIDE - 2, BESIDE + 3)
    hits = []
    for some in range(0, len(points), 20):      # a few at a time, or the volume fills the memory
        part = np.s_[some:some + 20]
        places = points[part][:, None] + depths[None, :, None] * normal[part][:, None]
        hits.append(store.sample(places.reshape(-1, 3)).reshape(-1, len(depths)) > 0)
    hit = np.concatenate(hits)

    def share(offset: int) -> float:
        return float(hit[:, np.abs(depths - offset) <= 2].any(1).mean())

    return share(0), (share(-BESIDE) + share(BESIDE)) / 2


def judge_lines(job: Job, named: dict[int, np.ndarray]) -> None:
    """Prints how often lines and chains count the right turns between two named surfaces."""
    with np.load(need(job.constraints / "constraints.npz", "constraints")) as data:
        points = dict(data)
    position = points["position"].astype(float)
    turn_named = np.full(len(position), -1)
    for number, grid in named.items():
        surface = grid[(grid > 0).all(-1)].astype(float)
        here = np.flatnonzero(close_to(surface, position))
        distance, near = cKDTree(surface).query(position[here], k=8, distance_upper_bound=REACH)
        near = np.where(np.isfinite(distance), near, 0)
        on = np.isfinite(distance[:, 0])
        on &= distance_across(position[here], surface, near, distance) < ACROSS
        turn_named[here[on]] = number
    for kind, title in enumerate(KINDS):
        for inner, outer in combinations(sorted(named), 2):
            of = points["constraint"]
            here = [dict(zip(of[use], points["turn"][use])) for use in (
                (points["kind"] == kind) & (turn_named == number) for number in (inner, outer)
            )]
            counted = [here[1][c] - here[0][c] for c in here[0].keys() & here[1].keys()]
            if counted:
                right = np.mean(np.array(counted) == outer - inner)
                often = Counter(map(int, counted)).most_common(5)
                print(f"{title}s from w{inner:03d} to w{outer:03d}: {right:.1%} of {len(counted)} "
                      f"count {outer - inner} turns; all counts: {dict(often)}")


def main() -> None:
    parser = options(__doc__, "", 0, 0)
    parser.add_argument("scroll", help="PHerc1447, PHerc0800 or PHerc0211")
    parser.add_argument("--sense", choices=("CW", "ACW"), help="that of the run")
    parser.add_argument("--axis", type=Path, help="that of the run, if one was given")
    parser.add_argument("--prediction", action="store_true",
                        help="also say how much of each surface lies on the surface prediction "
                             "(reads it over the network)")
    chosen = parser.parse_args()
    scroll = Scroll(chosen.scroll, chosen.work)
    chosen.z1 = chosen.z1 or scroll.surface.shape[0]
    chosen.sense = {"CW": 1, "ACW": -1}[chosen.sense] if chosen.sense else scroll.sense()
    job = job_of(chosen)
    axis = np.load(chosen.axis) if chosen.axis else scroll.axis
    if axis is None:
        axis = np.load(need(job.axis_file, "axis"))
    exported = exported_turns(job.surfaces)
    store = ChunkStore(scroll.surface, keep=200)
    named = {}
    for file in sorted((chosen.truth / "segments" / chosen.scroll).glob("*.npz")):
        with np.load(file) as data:
            grid = data["points"]
        judge_surface(file.stem, grid, exported, job, axis)
        if chosen.prediction:
            there, beside = on_prediction(grid, store)
            print(f"  on the surface prediction: {there:.0%}, {BESIDE} voxels beside: {beside:.0%}")
        if file.stem.startswith("w") and file.stem[1:].isdigit():
            named[int(file.stem[1:])] = grid
    if len(named) > 1:
        judge_lines(job, named)


if __name__ == "__main__":
    main()
