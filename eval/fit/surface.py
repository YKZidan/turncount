"""How well does the fitted surface lie on patches of papyrus that people have checked?

    python surface.py work/fit/z16800/small-12 work/fit/z16800/small-150 --patches truth/patches

Needs the checked patches of PHercParis4 (`python eval/download.py patches`, 500 MB). The score
says something only if the fits did not get them, so leave --patches of fit.py away. All fits must
be of one slab. Three numbers for each fit:

- within 5 voxels (48 um): points of patches so close to the fitted surface of their turn. About
  half would be by chance, since a turn is some 20 voxels wide.
- main turn: points on the turn on which most of their patch lies. A patch is one piece of sheet, so
  all of it belongs on one turn.
- jumps per metre: how often two neighbouring points of a patch lie on different turns, along its
  rows and columns.

The distance is taken along the radius of the fitted spiral. If a patch falls into parts, the first
two numbers count its largest part, and the jumps count all of them.

With more than one fit, the second table has the differences to the first one. Their intervals come
from drawing whole blocks of 100 slices 10,000 times. They do not hold what another seed would
change.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import score
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components
from slab import SLAB_HEIGHT, add_villa_options, options, use_villa

NEAR = 5                # voxels of 9.6 um
VOXEL_METRES = 9.6e-6
BLOCK = 100             # slices
FEWEST_POINTS = 30      # of a patch inside the slab
LONGEST_STEP = 60       # voxels between neighbours in a patch. Farther apart there is a hole
DRAWS = 10000
NAMES = ("within 5 voxels, %", "main turn, %", "jumps per metre")


def patches_in(folder: Path, z0: int) -> dict[str, np.ndarray]:
    """The checked patches as grids of points (zyx). Points outside the slab are -1."""
    found = {}
    for file in sorted(folder.glob("*.npz")):
        points = np.load(file)["points"].astype(np.float32)
        height = points[..., 0]
        inside = (points > 0).all(-1) & (height >= z0) & (height < z0 + SLAB_HEIGHT)
        if inside.sum() < FEWEST_POINTS:
            continue
        rows, columns = np.flatnonzero(inside.any(1)), np.flatnonzero(inside.any(0))
        part = np.where(inside[..., None], points, -1)
        found[file.stem] = part[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    return found


def in_spiral(fit: Path, points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each point: its angle and its winding in turns, and the distance to the nearest turn."""
    import torch
    from sample_spiral import get_theta_and_radii

    _, to_spiral, width = score.load_spiral(fit)
    angles, windings, distances = [], [], []
    for part in torch.as_tensor(points).split(score.POINTS_AT_ONCE):
        moved = to_spiral(part)
        angle, radius, shifted = get_theta_and_radii(moved[:, 1:], width)
        onto = (radius + (shifted / width).round() * width - shifted) / radius
        nearest = moved.clone()
        nearest[:, 1:] *= onto[:, None]
        distances.append(torch.linalg.norm(to_spiral.inv(nearest) - part, dim=1))
        angles.append(angle / (2 * np.pi))
        windings.append(shifted / width)
    return tuple(torch.cat(x).numpy().astype(float) for x in (angles, windings, distances))


def measure_patch(patch: np.ndarray, angle: np.ndarray, winding: np.ndarray,
                  distance: np.ndarray) -> np.ndarray:
    """Points, points near the surface, points on the main turn, jumps, metres of one patch."""
    inside = patch[..., 0] >= 0
    number = np.full(inside.shape, -1)
    number[inside] = np.arange(inside.sum())
    points = patch[inside]
    first = np.concatenate([number[:-1].ravel(), number[:, :-1].ravel()])
    second = np.concatenate([number[1:].ravel(), number[:, 1:].ravel()])
    both = (first >= 0) & (second >= 0)
    first, second = first[both], second[both]
    length = np.linalg.norm(points[second] - points[first], axis=1)
    near = length < LONGEST_STEP
    first, second, length = first[near], second[near], length[near]

    # a turn ends at angle zero. There the winding steps by one, and `lap` takes it back
    lap = np.round(angle[second] - angle[first])
    jumps = np.round(winding[second] + lap) != np.round(winding[first])

    # the same for every point, counted from the first point of the largest connected part
    links = coo_matrix((np.ones(len(first)), (first, second)), 2 * (len(points),)).tocsr()
    links = links + links.T
    part = connected_components(links)[1]
    start = np.flatnonzero(part == np.bincount(part).argmax())[0]
    order, before = breadth_first_order(links, start, directed=False)
    laps = np.zeros(len(points))
    for point in order[1:]:
        laps[point] = laps[before[point]] + np.round(angle[point] - angle[before[point]])
    unwrapped = winding[order] + laps[order]
    main = np.round(np.median(unwrapped))
    return np.array([len(order), (distance[order] < NEAR).sum(),
                     (np.abs(unwrapped - main) < 0.5).sum(), jumps.sum(),
                     length.sum() * VOXEL_METRES])


def measure(fit: Path, patches: dict[str, np.ndarray]) -> dict[int, np.ndarray]:
    """The counts of measure_patch, summed for every block of 100 slices."""
    grids = list(patches.values())
    sizes = [int((grid[..., 0] >= 0).sum()) for grid in grids]
    every = in_spiral(fit, np.concatenate([grid[grid[..., 0] >= 0] for grid in grids]))
    cuts = np.cumsum(sizes)[:-1]
    blocks: dict[int, np.ndarray] = {}
    for grid, *values in zip(grids, *(np.split(value, cuts) for value in every)):
        height = grid[..., 0]
        block = int(np.median(height[height >= 0])) // BLOCK
        blocks[block] = blocks.get(block, 0) + measure_patch(grid, *values)
    return blocks


def three_numbers(counts: np.ndarray) -> np.ndarray:
    points, near, main, jumps, metres = np.moveaxis(counts, -1, 0)
    return np.stack([100 * near / points, 100 * main / points, jumps / metres], -1)


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("fits", type=Path, nargs="+", help="folders of fit.py, all of one slab")
    parser.add_argument("--patches", type=Path, required=True, help="folder of download.py")
    parser.add_argument("--json", type=Path, help="write the counts of every block to this file")
    add_villa_options(parser)
    chosen = parser.parse_args()
    use_villa(chosen.villa, chosen.threads)
    slab = score.slab_of(chosen.fits, chosen.work, None)
    patches = patches_in(chosen.patches, slab.z0)
    print(f"{len(patches)} patches in slices {slab.z0} to {slab.z0 + SLAB_HEIGHT}")

    blocks = [measure(fit, patches) for fit in chosen.fits]
    counts = np.array([[part[block] for block in sorted(part)] for part in blocks])
    print("\n| fit | " + " | ".join(NAMES) + " |\n|---|---|---|---|")
    values = three_numbers(counts.sum(1))
    for fit, row in zip(chosen.fits, values):
        print(f"| {fit.name} | " + " | ".join(f"{value:.1f}" for value in row) + " |")
    draws = np.random.default_rng(0).integers(0, counts.shape[1], (DRAWS, counts.shape[1]))
    drawn = np.array([three_numbers(part[draws].sum(1)) for part in counts])
    if len(chosen.fits) > 1:
        print("\n| difference (95 % interval) | " + " | ".join(NAMES) + " |\n|---|---|---|---|")
    for fit, value, draw in list(zip(chosen.fits, values, drawn))[1:]:
        low, high = np.percentile(draw - drawn[0], [2.5, 97.5], axis=0)
        cells = [f"{d:+.1f} ({a:+.1f} to {b:+.1f})"
                 for d, a, b in zip(value - values[0], low, high)]
        print(f"| {fit.name} minus {chosen.fits[0].name} | " + " | ".join(cells) + " |")
    if chosen.json:
        chosen.json.write_text(json.dumps({
            "columns": ["points", "near", "main turn", "jumps", "metres"],
            "fits": {fit.name: {str(block): part[block].tolist() for block in sorted(part)}
                     for fit, part in zip(chosen.fits, blocks)},
        }, indent=1))


if __name__ == "__main__":
    main()
