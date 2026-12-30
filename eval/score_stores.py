"""Winding inference stores against known turn numbers, and turncount's numbers at the same places.

A store is a set of rays with the places where each crosses a sheet, numbered one after another. It
is the default input of villa's spiral fitter. The challenge makes stores with its winding models,
turncount writes one with its step `store`. The question is always the same: how many turns lie
between two points of a ray whose turn numbers are known from elsewhere?

- PHercParis4: the labels that people have placed by hand. The ray is read where it meets the
  label's own sheet, a plane through the label with the normal of turncount's nearest node.
- PHerc1447: the published surfaces w058, w060 and w062 (`python eval/download.py segments`). The
  ray is read where it meets them.

It matters that rays are read where they meet the sheet. Read at the foot of the perpendicular from
the label, a ray that is not at right angles to the sheet is read on another sheet, which costs a
store up to six points.

Example: python eval/score_stores.py PHerc1447 --z0 10800 --z1 14800 --axis axes/PHerc1447.npy \\
    --store v3=PHerc1447/winding_inference
"""
from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

import numpy as np
from common import (
    DISTANCES, RESAMPLES, SEEN_WINDOWS, distance_class, job_of, label_pairs, options
)
from scipy.spatial import cKDTree
from score_labels import labels_in, number_labels, share_agreeing, turns_between

from turncount.evidence import Evidence
from turncount.job import Job
from turncount.join import joined_windows
from turncount.scroll import angles
from turncount.settings import MIN_AGREE, WINDOW

NAMED = {58: "w058", 60: "w060", 62: "w062"}
FINER = 4               # points of a published surface are this many times closer after filling in
STEP = 6.0              # voxels between the points of a ray that look for a surface
MEETS = 4.0             # voxels between a ray and a point of the surface that it meets
SAME_HIT = 12.0         # voxels along a ray within which hits on one surface are one hit
SENSES = {"PHercParis4": 1, "PHerc1447": -1}
LABEL_REACH = 24.0      # voxels along the sheet between a label and a ray that is read for it
LEAST_FACING = 0.5      # cosine between a ray and the normal of the label's sheet


class Store(NamedTuple):
    origin: np.ndarray          # zyx of every ray
    direction: np.ndarray       # of length one
    first: np.ndarray           # first and last crossing of every ray, in voxels along it
    last: np.ndarray
    offsets: np.ndarray         # where the crossings of every ray start
    place: np.ndarray           # of every crossing, in voxels along its ray
    level: np.ndarray           # its number

    def levels(self, ray: np.ndarray, place: np.ndarray) -> np.ndarray:
        """The numbers of a ray between its crossings."""
        parts = [slice(self.offsets[r], self.offsets[r + 1]) for r in ray]
        return np.array([np.interp(p, self.place[s], self.level[s])
                         for p, s in zip(place, parts)])


class Pairs(NamedTuple):
    inner: np.ndarray           # zyx
    outer: np.ndarray
    turns: np.ndarray           # known number of turns between them
    counted: np.ndarray         # by the store
    group: np.ndarray           # drawn as a whole for intervals


def read_store(folder: Path) -> Store:
    shards: list[list[np.ndarray]] = []
    before = 0
    for shard in sorted(folder.glob("shard_*")):
        names = ("ray_origin_zyx", "ray_step_zyx", "crossing_offsets", "crossing_t",
                 "crossing_level")
        origin, step, offsets, place, level = (np.load(shard / f"{n}.npy") for n in names)
        length = np.linalg.norm(step.astype(float), axis=1)
        size = np.diff(offsets)
        shards.append([origin.astype(float), step / length[:, None], offsets[:-1] + before,
                       place * np.repeat(length, size), level.astype(float)])
        before += len(place)
    if not shards:
        raise SystemExit(f"{folder} holds no shard_* folders, so it is not a store")
    origin, direction, start, place, level = (np.concatenate(p) for p in zip(*shards))
    offsets = np.append(start, before).astype(int)
    keep = np.diff(offsets) >= 2
    first = np.where(keep, place[np.minimum(offsets[:-1], before - 1)], 0)
    last = np.where(keep, place[offsets[1:] - 1], -1)
    return Store(origin, direction, first, last, offsets, place, level)


def along_rays(store: Store, low: np.ndarray, high: np.ndarray,
               step: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Points on all rays inside a box: their ray, place along it, and position."""
    ends = [store.origin + t[:, None] * store.direction for t in (store.first, store.last)]
    use = (np.maximum(*ends) >= low).all(1) & (np.minimum(*ends) <= high).all(1)
    rays = np.flatnonzero(use & (store.last > store.first))
    count = np.ceil((store.last[rays] - store.first[rays]) / step).astype(int) + 1
    ray = np.repeat(rays, count)
    number = np.arange(len(ray)) - np.repeat(np.cumsum(count) - count, count)
    place = np.minimum(store.first[ray] + number * step, store.last[ray])
    position = store.origin[ray] + place[:, None] * store.direction[ray]
    inside = ((position >= low) & (position <= high)).all(1)
    return ray[inside], place[inside], position[inside]


def filled_in(grid: np.ndarray) -> np.ndarray:
    """Points of a surface, with more of them between the corners of every small quad."""
    valid = (grid > 0).all(-1)
    corners = [grid[:-1, :-1], grid[1:, :-1], grid[:-1, 1:], grid[1:, 1:]]
    whole = valid[:-1, :-1] & valid[1:, :-1] & valid[:-1, 1:] & valid[1:, 1:]
    longest = np.maximum(np.linalg.norm(corners[1] - corners[0], axis=-1),
                         np.linalg.norm(corners[2] - corners[0], axis=-1))
    whole &= longest < 3 * np.median(longest[whole])
    a, b, c, d = (corner[whole] for corner in corners)
    parts = np.arange(FINER) / FINER
    return np.concatenate([(1 - f) * (1 - g) * a + f * (1 - g) * b + (1 - f) * g * c + f * g * d
                           for f in parts for g in parts])


def pairs_on_surfaces(store: Store, truth: Path, axis: np.ndarray, turns: int) -> Pairs:
    """Pairs of places where a ray meets two published surfaces one after the other.

    Four turns are only counted where the ray meets the surface in between, too.
    """
    grids = {turn: np.load(truth / "segments" / "PHerc1447" / f"{name}.npz")["points"]
             for turn, name in NAMED.items()}
    points = {turn: filled_in(grid.astype(float)) for turn, grid in grids.items()}
    name = np.concatenate([np.full(len(p), turn) for turn, p in points.items()])
    surface = np.concatenate(list(points.values()))
    ray, place, position = along_rays(store, surface.min(0) - 10, surface.max(0) + 10, STEP)
    distance, near = cKDTree(surface).query(position, distance_upper_bound=MEETS + STEP / 2)
    found = np.isfinite(distance)
    ray, place, position, near = ray[found], place[found], position[found], near[found]

    way = surface[near] - position
    ahead = (way * store.direction[ray]).sum(1)
    aside = np.linalg.norm(way - ahead[:, None] * store.direction[ray], axis=1)
    place = place + ahead
    use = (aside < MEETS) & (place >= store.first[ray]) & (place <= store.last[ray])
    ray, place, aside, name = ray[use], place[use], aside[use], name[near[use]]
    order = np.lexsort((place, name, ray))
    ray, place, aside, name = ray[order], place[order], aside[order], name[order]
    fresh = (np.diff(ray) != 0) | (np.diff(name) != 0) | (np.diff(place) > SAME_HIT)
    hit = np.cumsum(np.r_[True, fresh])
    order = np.lexsort((aside, hit))
    best = order[np.r_[True, np.diff(hit[order]) > 0]]          # the closest point of every hit
    best = best[np.lexsort((place[best], ray[best]))]
    ray, place, name = ray[best], place[best], name[best]
    position = store.origin[ray] + place[:, None] * store.direction[ray]
    level = store.levels(ray, place)

    apart = turns // 2          # the names go up by two, so four turns are two hits further
    a = np.flatnonzero(ray[apart:] == ray[:-apart])
    b = a + apart
    known = name[b] - name[a]
    use = np.abs(known) == turns
    if apart == 2:
        use &= name[a + 1] == 60
    a, b, known = a[use], b[use], known[use]
    flip = known < 0
    counted = np.where(flip, level[a] - level[b], level[b] - level[a])
    # does the store number outwards or inwards? The published surfaces are named outwards
    counted *= np.sign(np.median(counted)) or 1
    angle = angles(position[a], axis) % 1
    group = np.floor(position[a, 0] / WINDOW).astype(int) * 8 + np.floor(angle * 8).astype(int)
    inner, outer = np.where(flip, b, a), np.where(flip, a, b)
    return Pairs(position[inner], position[outer], np.full(len(a), turns), counted, group)


def normals_at(job: Job, points: np.ndarray) -> np.ndarray:
    """The normal of the closest node of the result within 12 voxels, or nan."""
    normal = np.full(points.shape, np.nan)
    for start, window in joined_windows(job.refined, job).items():
        here = np.flatnonzero((points[:, 0] >= start) & (points[:, 0] < start + WINDOW))
        if len(here):
            nodes = window.nodes()
            distance, node = cKDTree(nodes.position).query(points[here], distance_upper_bound=12)
            here, node = here[np.isfinite(distance)], node[np.isfinite(distance)]
            normal[here] = nodes.normal[node]
    return normal / np.linalg.norm(normal, axis=1)[:, None]


def pairs_of_labels(store: Store, job: Job, truth: Path, axis: np.ndarray) -> Pairs:
    """Pairs of labels outside the windows used for tuning; nan where the store has no answer.

    Of several rays that pass both labels, the one that passes them most closely counts.
    """
    groups = [g for g in labels_in(job, truth)
              if not any(s <= g[0][0, 0] < s + WINDOW for s in SEEN_WINDOWS)]
    rows = []
    for number, (position, turn) in enumerate(groups):
        inner, outer, turns = label_pairs(turn)
        rows.append((position[inner], position[outer], turns, np.full(len(turns), number)))
    inner, outer, turns, group = (np.concatenate(r) for r in zip(*rows))
    points, index = np.unique(np.concatenate([inner, outer]), axis=0, return_inverse=True)
    index = index.ravel()
    normal = normals_at(job, points)
    ray, _, position = along_rays(store, points.min(0) - 40, points.max(0) + 40, 8.0)
    close = cKDTree(position).query_ball_point(points, LABEL_REACH + 12)
    middle = store.origin + ((store.first + store.last) / 2)[:, None] * store.direction
    centre = np.stack([np.interp(middle[:, 0], axis[:, 0], axis[:, i]) for i in (1, 2)], 1)
    outwards = np.sign(((middle[:, 1:] - centre) * store.direction[:, 1:]).sum(1))

    read: list[dict[int, tuple[float, float]]] = []
    for point, up, near in zip(points, normal, close):
        read.append({})
        rays = np.unique(ray[near]) if near and np.isfinite(up[0]) else np.empty(0, int)
        facing = store.direction[rays] @ up
        rays, facing = rays[np.abs(facing) > LEAST_FACING], facing[np.abs(facing) > LEAST_FACING]
        if not len(rays):
            continue
        place = ((point - store.origin[rays]) @ up) / facing        # where it meets the sheet
        meets = store.origin[rays] + place[:, None] * store.direction[rays]
        aside = np.linalg.norm(meets - point, axis=1)
        use = (aside <= LABEL_REACH) & (place >= store.first[rays]) & (place <= store.last[rays])
        level = store.levels(rays[use], place[use]) if use.any() else []
        read[-1] = {r: (x, y) for r, x, y in zip(rays[use].tolist(), level, aside[use])}
    counted = np.full(len(turns), np.nan)
    for i, (p, q) in enumerate(zip(index[:len(turns)], index[len(turns):])):
        both = read[p].keys() & read[q].keys()
        if both:
            r = min(both, key=lambda r: (max(read[p][r][1], read[q][r][1]), r))
            counted[i] = outwards[r] * (read[q][r][0] - read[p][r][0])
    return Pairs(inner, outer, turns, counted, group)


def ask_result(job: Job, pairs: Pairs, axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """What the result counts between the same points, and whether all its solutions agree."""
    count = len(pairs.turns)
    points = np.concatenate([pairs.inner, pairs.outer])
    winding, answers = (part[0] for part in number_labels(job, [(points, np.zeros(2 * count))]))
    first, second = np.arange(count), np.arange(count) + count
    counted = turns_between(points, winding, axis, job.sense, first, second)
    return counted, np.isfinite(counted) & (share_agreeing(answers, first, second) >= MIN_AGREE)


def compare(title: str, pairs: Pairs, ours: np.ndarray, sure: np.ndarray, use: np.ndarray) -> None:
    """Prints how often each is right alone, and both on the pairs that both answer."""
    right = np.abs(pairs.counted - pairs.turns) < 0.5
    ours_right = np.abs(ours - pairs.turns) < 0.5
    answered = np.isfinite(pairs.counted)
    if not (use & answered).any():
        return
    print(f"{title}: the store answers {(use & answered).sum()} of {use.sum()} pairs, "
          f"{right[use & answered].mean():.1%} right; turncount is sure of "
          f"{(use & sure).sum()}, {ours_right[use & sure].mean():.1%} right")
    for name, ask in (("sure numbers", sure), ("all numbers", np.isfinite(ours))):
        both = use & answered & ask
        if not both.any():
            continue
        group = np.unique(pairs.group[both], return_inverse=True)[1]
        size = np.bincount(group)
        gain = np.bincount(group, ours_right[both].astype(float) - right[both])
        draws = np.random.default_rng(0).integers(0, len(size), (RESAMPLES, len(size)))
        low, high = np.percentile(gain[draws].sum(1) / size[draws].sum(1), [2.5, 97.5])
        middle, low, high = (100 * x for x in (gain.sum() / size.sum(), low, high))
        print(f"  same {both.sum()} pairs in {len(size)} groups, {name}: turncount "
              f"{ours_right[both].mean():.1%}, store {right[both].mean():.1%}, difference "
              f"{middle:+.1f} points ({low:+.1f} to {high:+.1f})")


def main() -> None:
    parser = options(__doc__, "", 0, 1)
    parser.add_argument("scroll", choices=sorted(SENSES))
    parser.add_argument("--store", action="append", required=True, metavar="NAME=FOLDER",
                        help="a folder with manifest.json and shard_0; may be given several times")
    parser.add_argument("--axis", type=Path, help="axis of the run, if it had one")
    chosen = parser.parse_args()
    chosen.sense = SENSES[chosen.scroll]
    job = job_of(chosen)
    axis = np.load(chosen.axis) if chosen.axis else (
        Evidence.load(job.evidence_file(job.starts[0])).axis)
    for item in chosen.store:
        name, _, folder = item.partition("=")
        store = read_store(Path(folder))
        print(f"\n{name}: {len(store.origin)} rays")
        if chosen.scroll == "PHerc1447":
            for turns in (2, 4):
                pairs = pairs_on_surfaces(store, chosen.truth, axis, turns)
                every = np.ones(len(pairs.turns), bool)
                compare(f"{turns} turns apart", pairs, *ask_result(job, pairs, axis), every)
        else:
            pairs = pairs_of_labels(store, job, chosen.truth, axis)
            ours, sure = ask_result(job, pairs, axis)
            kind = distance_class(pairs.turns)
            compare("1-3 turns apart", pairs, ours, sure, kind < 2)
            for i, words in enumerate(DISTANCES):
                compare(f"{words} turns apart", pairs, ours, sure, kind == i)


if __name__ == "__main__":
    main()
