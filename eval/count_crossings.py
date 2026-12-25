"""The simplest rival: count the surfaces that the straight line between two labels crosses.

No graph and no solver, only the public surface prediction. Writes a file for
`score_labels.py --rival`.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from common import job_of, options
from scipy import ndimage
from score_labels import labels_in

from turncount.scroll import Scroll
from turncount.volumes import ChunkStore

NEAR = 9            # half voxels between a label and the middle of its surface


def surface_along(store: ChunkStore, points: np.ndarray) -> np.ndarray:
    """Is there surface at each of the points?"""
    size = np.array(store.array.chunks)
    voxel = np.rint(points).astype(int)
    numbers = voxel // size
    found = np.zeros(len(points), bool)
    chunks = {tuple(number) for number in np.unique(numbers, axis=0).tolist()}
    store.need(chunks)
    for number in chunks:
        chunk = store.chunks[number]
        if chunk is None:
            continue
        here = (numbers == number).all(1)
        z, y, x = (voxel[here] - np.array(number) * size).T
        found[here] = chunk[z, y, x] > 0
    return found


def count_group(store: ChunkStore, position: np.ndarray) -> np.ndarray:
    """Number of the surface at every label along the line through a group, nan if it is on none."""
    points, starts = [], [0]
    for a, b in zip(position[:-1], position[1:]):
        steps = max(2, int(np.linalg.norm(b - a) * 2))      # two points per voxel
        points.append(a + (b - a) * (np.arange(steps) / steps)[:, None])
        starts.append(starts[-1] + steps)
    points.append(position[-1:])
    found = np.pad(surface_along(store, np.concatenate(points)), 8, mode="edge")
    found = ndimage.binary_closing(found, np.ones(4))[8:-8]
    label, count = ndimage.label(found)
    if not count:
        return np.full(len(position), np.nan)
    middle = np.array(ndimage.center_of_mass(found, label, range(1, count + 1))).ravel()
    distance = np.abs(middle[None] - np.array(starts)[:, None])
    return np.where(distance.min(1) < NEAR, distance.argmin(1), np.nan)


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("--out", type=Path, default=Path("crossings.npz"))
    chosen = parser.parse_args()
    job = job_of(chosen)
    store = ChunkStore(Scroll(job.scroll, job.work).surface, keep=60)
    groups = labels_in(job, chosen.truth)
    counts = [count_group(store, position) for position, _ in groups]
    position = np.concatenate([p for p, _ in groups])
    np.savez(chosen.out, position=position, count=np.concatenate(counts))
    print(f"{chosen.out}: {sum(map(len, counts))} labels in {len(groups)} groups")


if __name__ == "__main__":
    main()
