"""Step `axis`: the centre line of a scroll that has no published one.

On a slice, the density field says how fast the turns are counted along the sheet normal, so its
integral is the depth in turns. The axis is where that depth is greatest. The sign of a normal is
not known; it is settled in rounds, starting from "away from the middle of the slice".
"""
from __future__ import annotations

import time

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

from .job import Job
from .scroll import Scroll
from .volumes import ZarrArray, load_plane

EVERY = 800         # slices between two points of the axis
THIN = 8            # every so many voxels of a field are used
SIGN_ROUNDS = 12    # rounds in which the signs of the normals are settled


def _whole_plane(array: ZarrArray, z: int) -> np.ndarray:
    return load_plane(array, z, 0, array.shape[1], 0, array.shape[2])


def _largest_blob(mask: np.ndarray) -> np.ndarray:
    """The largest connected area, without holes and specks."""
    mask = ndimage.binary_fill_holes(ndimage.binary_closing(mask, iterations=3))
    mask = ndimage.binary_opening(mask, iterations=2)
    label, count = ndimage.label(mask)
    if not count:
        return mask
    return label == 1 + np.argmax(ndimage.sum_labels(mask, label, range(1, count + 1)))


def deepest_point(
    normal_x: np.ndarray, normal_y: np.ndarray, density: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The point of a slice that is most turns deep (y, x), and the map of depths.

    Depths come out in the unit of `density` per pixel; a constant factor does not move the point.
    They are found by least squares from the differences between neighbouring pixels and grow
    outwards, so the deepest point has the smallest value.
    """
    mask = _largest_blob(density > 0)
    n = int(mask.sum())
    slope = np.stack([normal_y, normal_x], -1) * density[..., None]
    number = np.full(mask.shape, -1)
    number[mask] = np.arange(n)
    rows, columns = np.nonzero(mask)
    middle = np.array([rows.mean(), columns.mean()])
    away = np.stack(np.meshgrid(*map(np.arange, mask.shape), indexing="ij"), -1) - middle
    sign = np.sign((slope * away).sum(-1))

    first, second, joined = [], [], []
    for a, b in ((number[:-1], number[1:]), (number[:, :-1], number[:, 1:])):
        both = (a >= 0) & (b >= 0)
        first.append(a[both])
        second.append(b[both])
        joined.append(both)
    a, b = np.concatenate(first), np.concatenate(second)
    diagonal = np.bincount(a, minlength=n) + np.bincount(b, minlength=n) + 1e-6
    every = np.arange(n)
    laplacian = splu(coo_matrix(
        (np.concatenate([-np.ones(len(a) * 2), diagonal]),
         (np.concatenate([a, b, every]), np.concatenate([b, a, every])))
    ).tocsc())

    for _ in range(SIGN_ROUNDS):
        down, right = slope[..., 0] * sign, slope[..., 1] * sign
        difference = np.concatenate([
            ((down[:-1] + down[1:]) / 2)[joined[0]],
            ((right[:, :-1] + right[:, 1:]) / 2)[joined[1]],
        ])
        solved = laplacian.solve(np.bincount(b, difference, n) - np.bincount(a, difference, n))
        depth = np.full(mask.shape, np.nan)
        depth[mask] = solved
        smooth = ndimage.gaussian_filter(np.where(mask, depth, np.nanmax(depth)), 1.5)
        gradient_y, gradient_x = np.gradient(smooth)
        new_sign = np.sign(slope[..., 0] * gradient_y + slope[..., 1] * gradient_x)
        changed = (new_sign != sign)[mask].mean()
        sign = new_sign
        if changed < 1e-3:
            break
    smooth[~mask] = np.inf
    return np.array(np.unravel_index(smooth.argmin(), smooth.shape), float), depth


def find_axis(job: Job) -> np.ndarray:
    """Finds the axis every EVERY slices over the whole height and saves it. Rows are z, y, x."""
    if job.axis_file.exists():
        return np.load(job.axis_file)
    scroll = Scroll(job.scroll, job.work)
    normal_x, normal_y, density = (scroll.fields[k] for k in ("nx", "ny", "grad_mag"))
    ratio = round(scroll.field_voxel / scroll.density_voxel)
    rows = []
    for z in range(EVERY // 2, scroll.surface.shape[0], EVERY):
        began = time.time()
        height = (scroll.to_field @ np.array([z, 0, 0, 1.0]))[0]
        layer = int(height / scroll.field_voxel)
        if layer >= normal_x.shape[0]:
            break
        x, y = (
            (_whole_plane(field, layer)[::THIN, ::THIN].astype(float) - 128) / 127
            for field in (normal_x, normal_y)
        )
        density_layer = min(int(height / scroll.density_voxel), density.shape[0] - 1)
        thin = THIN * ratio
        per_pixel = scroll.gain * THIN * scroll.field_voxel
        turns = _whole_plane(density, density_layer)[::thin, ::thin].astype(float) * per_pixel
        size_y, size_x = (min(plane.shape[i] for plane in (x, y, turns)) for i in (0, 1))
        x, y, turns = (plane[:size_y, :size_x] for plane in (x, y, turns))
        if (turns > 0).sum() < 200:
            continue
        point, _ = deepest_point(x, y, turns)
        pixel = THIN * scroll.field_voxel
        in_field = np.array([height, (point[0] + 0.5) * pixel, (point[1] + 0.5) * pixel])
        place = np.linalg.solve(scroll.to_field[:, :3], in_field - scroll.to_field[:, 3])
        rows.append(place)
        print(
            f"{job.scroll} slice {z}: axis at y {place[1]:.0f}, x {place[2]:.0f}, "
            f"{time.time() - began:.0f} s",
            flush=True,
        )
    if not rows:
        raise ValueError(f"The fields of {job.scroll} are empty, so no axis can be found")
    axis = np.array(rows)
    job.axis_file.parent.mkdir(parents=True, exist_ok=True)
    np.save(job.axis_file, axis)
    return axis
