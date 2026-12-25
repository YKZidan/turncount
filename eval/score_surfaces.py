"""The exported surfaces against the hand-checked patches of PHercParis4.

Two questions: how much of a patch lies on an exported surface, and do points that are neighbours on
a patch stay neighbours on the unrolled strip?
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from common import job_of, options
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from score_patches import SIZES, read_patches

from turncount.settings import SURFACE_STEP
from turncount.surfaces import read_tifxyz

REACH = 20.0        # voxels in which a surface point is searched
JOINED = 90.0       # voxels on the strip between neighbours that are still joined


def read_surfaces(folder: Path) -> tuple[np.ndarray, np.ndarray]:
    """Points of all exported turns and their place: band, height and length on its strip."""
    points, places = [], []
    for file in sorted(folder.glob("z*/[!.]*/meta.json")):
        grid, meta = read_tifxyz(file.parent)
        valid = np.isfinite(grid).all(-1)
        row, column = np.nonzero(valid)
        points.append(grid[valid])
        band = np.full(len(row), int(file.parts[-3][1:]))
        length = (column + meta["first_column"]) * float(SURFACE_STEP)
        places.append(np.stack([band, row * float(SURFACE_STEP), length], 1))
    if not points:
        raise SystemExit(f"There are no surfaces in {folder}. Run `turncount surfaces` first.")
    return np.concatenate(points), np.concatenate(places)


def distance_across(
    points: np.ndarray, surface: np.ndarray, near: np.ndarray, distance: np.ndarray
) -> np.ndarray:
    """Distance of points to the plane through the nearest surface points.

    Of two possible planes the one with the better shaped triangle is taken. Where there is none,
    the distance to the nearest surface point stands in.
    """
    corner = surface[near[:, 0]]
    side = [surface[near[:, i]] - corner for i in (1, 2, 3)]
    first, second = np.cross(side[0], side[1]), np.cross(side[0], side[2])
    size_first, size_second = np.linalg.norm(first, axis=1), np.linalg.norm(second, axis=1)
    normal = np.where((size_first >= size_second)[:, None], first, second)
    size = np.maximum(size_first, size_second)
    plane = np.abs(((points - corner) * normal).sum(1)) / np.maximum(size, 1)
    return np.where(np.isfinite(distance[:, 3]) & (size > 50), plane, distance[:, 0])


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("--tolerance", type=float, default=4.0,
                        help="voxels across the sheet within which a point is on the surface")
    chosen = parser.parse_args()
    job = job_of(chosen)
    surface, place = read_surfaces(job.surfaces)
    points, patch, links = read_patches(chosen.truth, job.z0 + 20, job.z1 - 20, least=20)
    distance, near = cKDTree(surface).query(points, k=8, distance_upper_bound=REACH)
    near = np.where(np.isfinite(distance), near, 0)
    found = np.isfinite(distance[:, 0])
    across = distance_across(points, surface, near, distance)
    on_surface = found & (across < chosen.tolerance)
    size = np.unique(patch, return_counts=True)[1]
    print(f"{len(size)} patches with {len(points)} points: {on_surface.mean():.1%} lie on an "
          f"exported surface (within {chosen.tolerance:g} voxels across the sheet), "
          f"{found.mean():.1%} have one within {REACH:g} voxels")

    place = place[near[:, 0]]
    a, b = links.T
    # bands are unrolled on their own, so a link from one to the next says nothing
    both = on_surface[a] & on_surface[b] & (place[a, 0] == place[b, 0])
    joined = both & (np.linalg.norm(place[a, 1:] - place[b, 1:], axis=1) < JOINED)
    print(f"neighbours on a patch that stay neighbours on the strip: "
          f"{joined.sum() / both.sum():.2%}")
    _, piece = connected_components(
        coo_matrix((np.ones(joined.sum()), (a[joined], b[joined])), (len(points), len(points))),
        directed=False,
    )
    count = np.bincount(piece[on_surface], minlength=piece.max() + 1)
    number = np.unique(patch, return_inverse=True)[1]
    largest = np.zeros(len(size), int)
    np.maximum.at(largest, number[on_surface], count[piece[on_surface]])
    for low, high in SIZES:
        use = (size >= low) & (size < high)
        if use.any():
            name = f"{low} to {high}" if high < 10**9 else f"{low} or more"
            print(f"patches of {name} points: {use.sum()}, the largest joined piece holds "
                  f"{largest[use].sum() / size[use].sum():.1%} of their points")


if __name__ == "__main__":
    main()
