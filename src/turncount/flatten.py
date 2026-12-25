"""Step `flatten`: some turns over many slices as one sheet, laid flat with little distortion.

The strip of a band has the slice as its height and the length along the spiral as its width. That
is right on average, but papyrus is crumpled, so letters lean where the sheet does. Here the bands
are set on top of each other and the sheet is laid out again so that every small triangle keeps its
shape and size as well as it can ("as rigid as possible", Sorkine and Alexa 2007; Liu et al. 2008).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import median_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

from . import settings
from .job import Band, Job
from .scroll import Frame
from .surfaces import read_tifxyz, write_tifxyz

STEP = settings.SURFACE_STEP
LONGEST_EDGE = 2.5          # steps; a longer edge joins two places that are not neighbours
SEAM_REACH = 2.0            # steps between the edges of two bands that still belong together
SEAM_SMOOTH = 11            # columns over which the shift between two bands is smoothed
MARGIN = 60                 # columns of the next turns that help to find the seam at both ends
ROUNDS = 40                 # rounds of rotating triangles and moving points


@dataclass
class Flat:
    """A sheet as triangles: positions in the scan and in the plane, both in voxels."""

    points: np.ndarray      # (n, 3), zyx
    place: np.ndarray       # (n, 2): down and across
    trust: np.ndarray       # (n,)
    triangles: np.ndarray   # (m, 3)


def strip_of_turns(band: Band, first: int, last: int) -> tuple[np.ndarray, np.ndarray, int] | None:
    """The turns `first` to `last` of a band as one grid, its trust, and its first column."""
    listed = json.loads((band.surfaces / "turns.json").read_text())
    parts = []
    for turn in listed:
        if first <= turn["turn"] <= last:
            folder = band.surfaces / turn["name"]
            points, meta = read_tifxyz(folder)
            trust = np.array(Image.open(folder / "trust.tif")) / 255
            parts.append((meta["first_column"], points, trust))
    if not parts:
        return None
    begin = min(column for column, _, _ in parts)
    end = max(column + points.shape[1] for column, points, _ in parts)
    rows = max(points.shape[0] for _, points, _ in parts)
    grid = np.full((rows, end - begin, 3), np.nan)
    trusts = np.zeros((rows, end - begin))
    for column, points, trust in parts:
        place = np.s_[:points.shape[0], column - begin:column - begin + points.shape[1]]
        empty = ~np.isfinite(grid[place]).all(-1)
        grid[place][empty] = points[empty]
        trusts[place][empty] = trust[empty]
    return grid, trusts, begin


def continue_columns(lower: np.ndarray, upper: np.ndarray) -> np.ndarray | None:
    """Column of the upper grid that continues each column of the lower one, or None if none does.

    Lengths are measured in every band by itself, so the same place has another length in the next
    band. The last row of one and the first row of the other are one step apart on the same sheet.

    The sheet is followed and not the turn number. Where the numbers slip between two bands, the
    columns jump by a whole turn, and the sheet gets a cut there instead of a leap to another sheet.
    """
    edge, start = lower[-1], upper[0]
    known, there = (np.flatnonzero(np.isfinite(row).all(-1)) for row in (edge, start))
    if len(known) < 20 or len(there) < 20:
        return None
    distance, nearest = cKDTree(start[there]).query(edge[known])
    close = distance < SEAM_REACH * STEP
    if close.sum() < 20:
        return None
    known, shift = known[close], (there[nearest[close]] - known[close]).astype(float)
    # single points can find the next sheet where two of them touch
    shift = median_filter(shift, SEAM_SMOOTH, mode="nearest")
    columns = np.arange(lower.shape[1])
    closest = np.abs(columns[:, None] - known).argmin(1)
    return columns + shift[closest].astype(int)


def stack_bands(bands: list[Band], first: int, last: int) -> tuple[np.ndarray, np.ndarray]:
    """The turns of several bands as one grid with a common column for the same place."""
    grids, trusts = [], []
    for band in bands:
        wanted = strip_of_turns(band, first, last)
        strip = strip_of_turns(band, first - 1, last + 1)
        if wanted is None or strip is None:
            raise ValueError(f"Band {band.z0} has none of the turns {first} to {last}")
        grid, trust, begin = strip
        if not grids:       # the first band says where the piece begins and ends
            start = wanted[2] - begin
            margin = min(MARGIN, start)
            width = wanted[0].shape[1]
            columns = np.s_[:, start - margin:start + width + MARGIN]
            grid, trust = grid[columns], trust[columns]
        if grids:
            column = continue_columns(grids[-1], grid)
            if column is None:
                raise ValueError(f"The sheets of the bands below and above {band.z0} do not meet")
            inside = (column >= 0) & (column < grid.shape[1])
            column = np.clip(column, 0, grid.shape[1] - 1)
            grid = np.where(inside[None, :, None], grid[:, column], np.nan)
            trust = np.where(inside, trust[:, column], 0)
        grids.append(grid)
        trusts.append(trust)
    own = np.s_[:, margin:margin + width]
    return np.concatenate(grids)[own], np.concatenate(trusts)[own]


def cut_triangles(grid: np.ndarray) -> np.ndarray:
    """Triangles of the largest piece of a grid whose edges are all short."""
    valid = np.isfinite(grid).all(-1)
    number = np.arange(valid.size).reshape(valid.shape)
    corners = (np.s_[:-1, :-1], np.s_[:-1, 1:], np.s_[1:, :-1], np.s_[1:, 1:])
    a, b, c, d = (number[corner].ravel() for corner in corners)
    triangles = np.concatenate([np.stack([a, b, c], 1), np.stack([b, d, c], 1)])
    triangles = triangles[valid.ravel()[triangles].all(1)]
    position = grid.reshape(-1, 3)[triangles]
    edges = np.linalg.norm(position - np.roll(position, 1, axis=1), axis=-1)
    triangles = triangles[edges.max(1) < LONGEST_EDGE * STEP]
    if not len(triangles):
        raise ValueError("There is no sheet to flatten")
    first, second, third = triangles.T
    links = coo_matrix(
        (np.ones(2 * len(triangles)), (np.r_[first, first], np.r_[second, third])),
        (valid.size, valid.size),
    )
    piece = connected_components(links, directed=False)[1][first]
    return triangles[piece == np.bincount(piece).argmax()]


def lay_flat(points: np.ndarray, start: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """Places in the plane that keep the triangles as rigid as possible, near those of `start`."""
    corner = points[triangles]
    first, second = corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    # every triangle by itself in a plane of its own, with the sense of rotation it has in `start`
    length = np.linalg.norm(first, axis=1)
    along = (first * second).sum(1) / np.maximum(length, 1e-6)
    height = np.linalg.norm(np.cross(first, second), axis=1) / np.maximum(length, 1e-6)
    sides = start[triangles[:, 1:]] - start[triangles[:, :1]]
    sense = np.sign(sides[:, 0, 0] * sides[:, 1, 1] - sides[:, 0, 1] * sides[:, 1, 0])
    zero = np.zeros(len(triangles))
    own = np.stack([
        np.stack([zero, zero], 1), np.stack([length, zero], 1), np.stack([along, sense * height], 1)
    ], 1)

    n = len(points)
    ends, wanted, weights = [], [], []
    for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        from_i, from_j = own[:, i] - own[:, k], own[:, j] - own[:, k]
        cross = np.abs(from_i[:, 0] * from_j[:, 1] - from_i[:, 1] * from_j[:, 0])
        cotangent = (from_i * from_j).sum(1) / np.maximum(cross, 1e-3)
        ends.append((triangles[:, i], triangles[:, j]))
        wanted.append(own[:, j] - own[:, i])
        weights.append(np.clip(cotangent, 0.05, 5) / 2)
    a, b = np.concatenate([e[0] for e in ends]), np.concatenate([e[1] for e in ends])
    weight = np.concatenate(weights)
    matrix = coo_matrix((
        np.concatenate([weight, weight, -weight, -weight]),
        (np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a])),
    ), (n, n)).tocsc()
    # one weak spring to the start keeps the sheet from drifting away and turning around
    matrix = matrix + coo_matrix((np.full(n, 1e-6), (np.arange(n), np.arange(n))), (n, n)).tocsc()
    solver = splu(matrix, permc_spec="COLAMD" if n < 1000 else "MMD_AT_PLUS_A")

    place = start.astype(float).copy()
    for _ in range(ROUNDS):
        turn = np.zeros((len(triangles), 2))        # cosine and sine of the rotation, unscaled
        for (i, j), side, w in zip(ends, wanted, weights):
            now = place[j] - place[i]
            turn[:, 0] += w * (side * now).sum(1)
            turn[:, 1] += w * (side[:, 0] * now[:, 1] - side[:, 1] * now[:, 0])
        turn /= np.maximum(np.linalg.norm(turn, axis=1, keepdims=True), 1e-9)
        pull = 1e-6 * start
        for (i, j), side, w in zip(ends, wanted, weights):
            turned = np.stack([
                turn[:, 0] * side[:, 0] - turn[:, 1] * side[:, 1],
                turn[:, 1] * side[:, 0] + turn[:, 0] * side[:, 1],
            ], 1) * w[:, None]
            for axis in range(2):
                pull[:, axis] += np.bincount(j, turned[:, axis], n)
                pull[:, axis] -= np.bincount(i, turned[:, axis], n)
        place = solver.solve(pull)
    return place


def stretch(points: np.ndarray, place: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """Largest and smallest stretch of every triangle between the plane and the scan."""
    corner, flat = points[triangles], place[triangles]
    first, second = corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0]
    sides = np.stack([flat[:, 1] - flat[:, 0], flat[:, 2] - flat[:, 0]], 1)
    area = sides[:, 0, 0] * sides[:, 1, 1] - sides[:, 0, 1] * sides[:, 1, 0]
    area = np.where(np.abs(area) < 1e-3, 1e-3, area)
    inverse = np.stack([
        np.stack([sides[:, 1, 1], -sides[:, 0, 1]], 1),
        np.stack([-sides[:, 1, 0], sides[:, 0, 0]], 1),
    ], 1) / area[:, None, None]
    slope = np.einsum("nij,njk->nik", inverse, np.stack([first, second], 1))
    return np.linalg.svd(slope, compute_uv=False)


def flatten(bands: list[Band], first: int, last: int) -> tuple[Flat, dict]:
    """Lays some turns flat. Returns the sheet and how much it is stretched before and after."""
    grid, trust = stack_bands(bands, first, last)
    triangles = cut_triangles(grid)
    used, triangles = np.unique(triangles, return_inverse=True)
    triangles = triangles.reshape(-1, 3)
    points = grid.reshape(-1, 3)[used]
    start = np.stack(np.unravel_index(used, trust.shape), 1) * float(STEP)
    place = lay_flat(points, start, triangles)
    report = {}
    for name, where in (("before", start), ("after", place)):
        by = stretch(points, where, triangles)
        off = np.maximum(by[:, 0], 1 / np.maximum(by[:, 1], 1e-3)) - 1
        report[name] = {
            "median_stretch": round(float(np.median(off)), 4),
            "over_20_percent": round(float((off > 0.2).mean()), 4),
        }
    return Flat(points, place, trust.ravel()[used], triangles), report


def resample(flat: Flat) -> tuple[np.ndarray, np.ndarray]:
    """The flat sheet as a regular grid of positions, one per step, and its trust.

    Only points inside a triangle get a position, so holes and cuts stay open.
    """
    place = (flat.place - flat.place.min(0)) / STEP
    size = np.ceil(place.max(0)).astype(int) + 1
    values = np.column_stack([flat.points, flat.trust])
    found = np.full((*size, 4), np.nan)
    corner = place[flat.triangles]
    origin = corner[:, 0]
    first, second = corner[:, 1] - origin, corner[:, 2] - origin
    area = first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]
    low = np.ceil(corner.min(1) - 1e-6).astype(int)
    high = np.floor(corner.max(1) + 1e-6).astype(int)
    solid = np.abs(area) > 1e-6
    for down in range((high - low)[:, 0].max() + 1):
        for across in range((high - low)[:, 1].max() + 1):
            node = low + (down, across)
            here = np.flatnonzero(solid & (node <= high).all(1))
            way = node[here] - origin[here]
            b = (way[:, 0] * second[here, 1] - way[:, 1] * second[here, 0]) / area[here]
            c = (first[here, 0] * way[:, 1] - first[here, 1] * way[:, 0]) / area[here]
            inside = (b >= -1e-6) & (c >= -1e-6) & (b + c <= 1 + 1e-6)
            here, b, c = here[inside], b[inside, None], c[inside, None]
            of_corner = values[flat.triangles[here]]
            found[tuple(node[here].T)] = (
                (1 - b - c) * of_corner[:, 0] + b * of_corner[:, 1] + c * of_corner[:, 2]
            )
    return found[..., :3], found[..., 3]


def write_flat(job: Job, frame: Frame, first: int, last: int, z0: int, z1: int) -> Path:
    """Flattens the turns `first` to `last` between two slices and writes them as one surface."""
    bands = [band for band in job.bands if band.z0 < z1 and band.z1 > z0]
    if not bands:
        raise ValueError(f"No band lies between slices {z0} and {z1}")
    flat, report = flatten(bands, first, last)
    points, trust = resample(flat)
    name = f"{job.scroll}_z{bands[0].z0:05d}-{bands[-1].z1:05d}_w{first:03d}-{last:03d}_flat"
    folder = job.folder / "flat" / name
    folder.parent.mkdir(parents=True, exist_ok=True)
    write_tifxyz(
        folder, points, trust, job.scroll, frame,
        turn=first, last_turn=last, distortion=report, source="automatic, not checked by hand",
    )
    print(f"{folder}: stretch {report}", flush=True)
    return folder
