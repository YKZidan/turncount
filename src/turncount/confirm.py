"""Keeps of a winding store only the numbers that a second program confirms.

Two programs that count the turns of a scroll in different ways often fail at different places, even
if both read the same surface prediction. So a store can be cut down to what another count says as
well. That repairs nothing: it leaves out places, and more of the bad ones than of the good ones.

On every ray of the first store the second count is asked at every crossing. The two may start
counting anywhere, so on each ray they may differ by one whole number. The crossings on which the
most common difference holds are kept, the others and those without an answer go.

The second store needs one numbering for the whole scroll: a file `crossing_winding.npy` in every
shard, as sheetwalk (https://github.com/musicowololo-source/sheetwalk) writes it, or seeds with
numbers that count from one common turn. turncount's own store numbers every ray from its start, so
it can only be the first one. Both have to be in voxels of the same volume.

    python -m turncount.confirm FIRST SECOND OUT
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from turncount.job import save_json
from turncount.store import write_arrays

ASIDE = 30.0            # voxels between a crossing and the crossings of the second store asked
ALONG = 3.5             # the same along their rays; neighbouring sheets are about 10 voxels apart
NEAREST = 24            # crossings asked at most
LEAST_SHARE = 0.6       # of their votes, weighted by distance, that one number has to get
SLICES = 800            # slices done at once
MARGIN = 200            # rays of the second store that start this far outside of them are asked, too
NO_NUMBER = 9000        # numbers from here on, and below minus this, mark crossings without one


@dataclass(frozen=True)
class Crossings:
    """All crossings of a store, or of a part of it."""

    origin: np.ndarray          # zyx of every ray
    step: np.ndarray            # zyx per unit of `t`
    ray: np.ndarray             # of every crossing
    t: np.ndarray
    level: np.ndarray           # number on its ray
    number: np.ndarray | None   # in the count of the whole scroll, if the store has one

    @property
    def place(self) -> np.ndarray:
        return self.origin[self.ray] + self.t[:, None] * self.step[self.ray]


def read_shards(folder: Path, z0: float = -np.inf, z1: float = np.inf) -> Crossings:
    """The rays that start between two slices, a little more on both sides."""
    parts: list[list[np.ndarray]] = []
    before = 0
    whole = True
    for shard in json.loads((folder / "manifest.json").read_text())["shards"]:
        path = folder / shard["name"]
        origin = np.load(path / "ray_origin_zyx.npy").astype(float)
        use = (origin[:, 0] >= z0) & (origin[:, 0] < z1)
        if not use.any():
            continue
        size = np.diff(np.load(path / "crossing_offsets.npy"))
        ray = np.repeat(np.arange(len(origin)), size)
        kept = use[ray]
        level = np.load(path / "crossing_level.npy")[kept].astype(int)
        seed = np.load(path / "seed_winding.npy").astype(int)
        if (path / "crossing_winding.npy").exists():
            number = np.load(path / "crossing_winding.npy")[kept].astype(int)
        else:
            number = seed[ray[kept]] + level
            whole = whole and bool(seed.any())
        parts.append([origin[use], np.load(path / "ray_step_zyx.npy")[use].astype(float),
                      (np.cumsum(use) - 1)[ray[kept]] + before,
                      np.load(path / "crossing_t.npy")[kept].astype(float), level, number])
        before += int(use.sum())
    if not parts:
        empty = np.zeros((0, 3))
        none = np.zeros(0, int)
        return Crossings(empty, empty, none, none.astype(float), none, none)
    origin, step, ray, t, level, number = (np.concatenate(p) for p in zip(*parts))
    return Crossings(origin, step, ray, t, level, number if whole else None)


def ask(place: np.ndarray, second: Crossings) -> np.ndarray:
    """The number that the second store has at every place, NaN where it has none."""
    answer = np.full(len(place), np.nan)
    use = np.abs(second.number) < NO_NUMBER
    if not use.any() or not len(place):
        return answer
    position = second.place[use]
    normal = second.step[second.ray[use]]
    normal = normal / np.linalg.norm(normal, axis=1, keepdims=True)
    number = second.number[use]
    distance, near = cKDTree(position).query(place, k=NEAREST, distance_upper_bound=ASIDE)
    found = np.isfinite(distance)
    near = np.where(found, near, 0)
    along = np.abs(((place[:, None] - position[near]) * normal[near]).sum(-1))
    found &= along < ALONG
    vote = np.where(found, 1 / (1 + distance), 0)
    said = number[near]
    votes = np.stack([(vote * (said == said[:, [i]])).sum(1) for i in range(NEAREST)], 1)
    votes[~found] = 0
    best = votes.argmax(1)
    row = np.arange(len(place))
    clear = found.any(1) & (votes[row, best] > LEAST_SHARE * vote.sum(1))
    answer[clear] = said[row, best][clear]
    return answer


def confirmed(ray: np.ndarray, level: np.ndarray, answer: np.ndarray) -> np.ndarray:
    """Crossings on which the most common difference of their ray holds, at least two of them."""
    known = np.flatnonzero(np.isfinite(answer))
    keep = np.zeros(len(ray), bool)
    if not len(known):
        return keep
    shift = answer[known].astype(int) - level[known]
    pair, which, count = np.unique(np.stack([ray[known], shift], 1), axis=0,
                                   return_inverse=True, return_counts=True)
    order = np.lexsort((-count, pair[:, 0]))        # the most common difference of every ray first
    first = order[np.r_[True, np.diff(pair[order, 0]) > 0]]
    best = np.zeros(len(pair), bool)
    best[first] = count[first] >= 2
    keep[known] = best[which.ravel()]
    return keep


def confirm(first_folder: Path, second_folder: Path, out: Path) -> dict:
    """Writes the confirmed part of a store. Returns how much is left of it."""
    if out.exists():
        raise ValueError(f"{out} is there already")
    manifest = json.loads((first_folder / "manifest.json").read_text())
    first = read_shards(first_folder)
    place = first.place
    answer = np.full(len(place), np.nan)
    for z0 in np.arange(np.floor(place[:, 0].min() / SLICES) * SLICES, place[:, 0].max() + 1,
                        SLICES):
        here = (place[:, 0] >= z0) & (place[:, 0] < z0 + SLICES)
        second = read_shards(second_folder, z0 - MARGIN, z0 + SLICES + MARGIN)
        if second.number is None:
            raise ValueError(f"{second_folder} numbers every ray from its own start. The second "
                             "store needs one numbering for the whole scroll")
        answer[here] = ask(place[here], second)
    keep = confirmed(first.ray, first.level, answer)
    size = np.bincount(first.ray[keep], minlength=len(first.origin))
    rays = size > 0
    facts = {name: manifest[name] for name in ("scroll", "coordinates") if name in manifest}
    write_arrays(out, {
        "ray_origin_zyx": first.origin[rays].astype(np.float32),
        "ray_step_zyx": first.step[rays].astype(np.float32),
        "seed_winding": np.zeros(rays.sum(), np.int16),
        "crossing_t": first.t[keep].astype(np.float32),
        "crossing_level": first.level[keep].astype(np.int16),
        "crossing_offsets": np.r_[0, np.cumsum(size[rays])].astype(np.int64),
    }, {"artifact_type": "winding_inference_crossings", "format_version": 1,
        "coordinate_order": "zyx", "source": "turncount, only the numbers that a second count "
        "confirms", **facts})
    full = np.bincount(first.ray, minlength=len(first.origin))
    both = np.isfinite(answer)
    after = np.flatnonzero((np.diff(first.ray) == 0) & both[1:] & both[:-1])
    shift = answer - first.level
    report = {
        "crossings": len(keep), "the second count has a number": round(float(both.mean()), 4),
        "crossings kept": round(float(keep.mean()), 4),
        "pairs on one ray kept": round(float((size * (size - 1)).sum() / (full * (full - 1)).sum()),
                                       4),
        "steps between neighbouring crossings on which both agree":
            round(float((shift[after] == shift[after + 1]).mean()), 4) if len(after) else None,
    }
    save_json(out / "confirmed.json", report, indent=1)
    return report


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m turncount.confirm", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("first", type=Path, help="store to cut down (a winding_inference folder)")
    parser.add_argument("second", type=Path, help="store of the other count, with one numbering "
                                                  "for the whole scroll")
    parser.add_argument("out", type=Path, help="folder to write")
    chosen = parser.parse_args(arguments)
    try:
        report = confirm(chosen.first, chosen.second, chosen.out)
    except (OSError, ValueError) as error:
        print(f"turncount: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
