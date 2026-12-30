"""Step `surfaces`: the unrolled scroll as numbered surfaces in the tifxyz format of VC3D.

A tifxyz folder holds the z, y and x of a grid of points as three 32-bit images, -1 where there is
no point, and a meta.json. One folder is written per band and turn, with one point every 20 voxels,
plus an image "trust.tif" that says how far the turn number of a point can be trusted.

Columns run from the inside out and rows by rising z. The spiral fitter calls this the spiral order
and takes it for granted where meta.json has no "grid_orientation" (surface_orientation.py in
villa). Its own exports are turned so that the outermost turn and the top of the scroll come first;
that is not done here because the top is not known for every scroll.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
from functools import partial
from pathlib import Path

import numpy as np
from PIL import Image

from . import settings
from .job import Band, Job, content_uuid, run_parallel, save_json
from .lengths import strip_nodes
from .scroll import Frame
from .settings import SURFACE_STEP as STEP
from .settings import WINDOW
from .sheet import surface_grid


def strip_surface(band: Band) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The strip of a band as one grid: positions (nan where empty), winding, trust."""
    pieces = []
    rows = (band.z1 - band.z0) // STEP
    length = 0.0
    for z in range(band.z0, band.z1, WINDOW):
        nodes = strip_nodes(band, z, z + WINDOW)
        if nodes is None:
            continue
        heights = np.arange(z, min(z + WINDOW, band.z1), STEP)
        length = max(length, float(np.percentile(nodes.u, 99.99)))
        tile = settings.SURFACE_TILE
        for left in np.arange(max(0, np.floor(nodes.u.min() / tile) * tile), length, tile):
            near = (nodes.u > left - settings.SURFACE_MARGIN) & (
                nodes.u < left + tile + settings.SURFACE_MARGIN
            )
            if near.sum() < 30:
                continue
            part = nodes.select(near)
            columns = np.arange(left, left + tile, STEP)
            points, _, nearest = surface_grid(
                part.position, part.normal, part.along, part.u, columns, heights
            )
            winding = np.where(nearest >= 0, part.winding[nearest], np.nan)
            trust = np.where(nearest >= 0, part.trust[nearest], np.nan)
            pieces.append((int((z - band.z0) // STEP), int(left // STEP), points, winding, trust))
    if not pieces:
        raise ValueError(f"No unrolled nodes between slices {band.z0} and {band.z1}")

    width = max(column + points.shape[1] for _, column, points, _, _ in pieces)
    all_points = np.full((rows, width, 3), np.nan, np.float32)
    all_winding = np.full((rows, width), np.nan, np.float32)
    all_trust = all_winding.copy()
    for row, column, points, winding, trust in pieces:
        height = min(points.shape[0], rows - row)
        place = np.s_[row:row + height, column:column + points.shape[1]]
        all_points[place] = points[:height]
        all_winding[place] = winding[:height]
        all_trust[place] = trust[:height]
    all_winding[~np.isfinite(all_points).all(-1)] = np.nan
    return all_points, all_winding, all_trust


def find_jumps(points: np.ndarray) -> np.ndarray:
    """Points whose step to a neighbour is far longer than the grid: a jump between surfaces."""
    bad = np.zeros(points.shape[:2], bool)
    up = np.linalg.norm(np.diff(points, axis=0), axis=-1)
    jump = np.nan_to_num(up) > settings.JUMP * STEP * settings.JUMP_UP
    bad[1:] |= jump
    bad[:-1] |= jump
    along = np.linalg.norm(np.diff(points, axis=1), axis=-1)
    jump = np.nan_to_num(along) > settings.JUMP * STEP
    bad[:, 1:] |= jump
    bad[:, :-1] |= jump
    return bad


def grid_area(points: np.ndarray) -> float:
    """Area in square voxels, as VC3D counts it (surfaceGridArea in villa).

    Every cell is two triangles, and a triangle counts if its three corners are there.
    """
    corner, opposite = points[:-1, :-1], points[1:, 1:]
    diagonal = opposite - corner
    total = 0.0
    for third in (points[:-1, 1:], points[1:, :-1]):
        twice = np.linalg.norm(np.cross(diagonal, third - corner), axis=-1)
        total += float(np.nansum(twice, dtype=np.float64)) / 2
    return total


def square_cm(square_voxels: float, voxel_um: float) -> float:
    return square_voxels * (voxel_um * 1e-4) ** 2


def write_tifxyz(
    folder: Path, points: np.ndarray, trust: np.ndarray, scroll: str, frame: Frame,
    **extra: object,
) -> None:
    """Writes one surface. The folder appears only when it is complete.

    Until then its name begins with a dot, so that no program takes it for a surface.
    """
    partial = folder.with_name(f".{folder.name}.part{os.getpid()}")
    partial.mkdir(parents=True, exist_ok=True)
    valid = np.isfinite(points).all(-1)
    stored = np.where(valid[..., None], points, -1).astype(np.float32)
    for channel, name in enumerate("zyx"):
        Image.fromarray(stored[..., channel]).save(partial / f"{name}.tif", compression="tiff_lzw")
    grey = np.clip(255 * np.nan_to_num(trust), 1, 255)
    grey = np.where(valid, grey, 0).astype(np.uint8)
    Image.fromarray(grey).save(partial / "trust.tif", compression="tiff_lzw")
    inside = stored[valid]
    area = grid_area(points)
    content = hashlib.sha256(stored.tobytes()).hexdigest()
    meta = {
        "format": "tifxyz",
        "type": "seg",
        "uuid": content_uuid(scroll, "surfaces", folder.name, content),
        "name": folder.name,
        "scale": [1 / STEP, 1 / STEP],
        "area_vx2": area,
        "area_cm2": square_cm(area, frame.voxel_um),
        "voxel_size_um": frame.voxel_um,
        "coordinates": frame.coordinates,
        "bbox": [inside.min(0)[::-1].tolist(), inside.max(0)[::-1].tolist()],
        **extra,
    }
    (partial / "meta.json").write_text(json.dumps(meta, indent=1))
    if folder.exists():
        shutil.rmtree(folder)
    os.replace(partial, folder)


def read_grid(folder: Path) -> np.ndarray:
    """Points of a tifxyz surface, zyx; nan where there is none."""
    points = np.stack([np.array(Image.open(folder / f"{name}.tif")) for name in "zyx"], -1)
    return np.where((points > 0).all(-1)[..., None], points, np.nan)


def read_tifxyz(folder: Path) -> tuple[np.ndarray, dict]:
    """Points of a surface and its meta.json."""
    return read_grid(folder), json.loads((folder / "meta.json").read_text())


def turn_of_columns(winding: np.ndarray) -> np.ndarray:
    """Whole turn of every column of the strip: its median winding, made to never go back.

    The last band of a range can be only a few rows high, so fewer points are enough there.
    Empty if no column has enough of them.
    """
    enough = min(6, max(1, len(winding) // 2))
    median = np.array([
        np.nanmedian(column) if np.isfinite(column).sum() >= enough else np.nan
        for column in winding.T
    ])
    known = np.flatnonzero(np.isfinite(median))
    if not len(known):
        return np.zeros(0, int)
    median = np.interp(np.arange(len(median)), known, median[known])
    grows = median[-1] > median[0]
    median = np.maximum.accumulate(median) if grows else np.minimum.accumulate(median)
    return np.floor(median).astype(int)


def write_band(band: Band, frame: Frame) -> None:
    """Cuts the strip of a band into turns: a tifxyz folder for each, and a list of them."""
    done = band.surfaces / "turns.json"
    if done.exists() or not (band.lengths / "aligned.npz").exists():
        return
    began = time.time()
    points, winding, trust = strip_surface(band)
    points[find_jumps(points)] = np.nan
    turn = turn_of_columns(winding)
    # turns are counted from the innermost one of the whole run, so that a number means the same in
    # every band
    with np.load(band.lengths / "coarse.npz") as data:
        innermost = int(data["span"][0]) - (band.sense < 0)
    written = []
    for number in np.unique(turn):
        columns = np.flatnonzero(turn == number)
        part = np.s_[:, columns[0]:columns[-1] + 2]     # one more, so that turns meet
        if np.isfinite(points[part][..., 0]).sum() < settings.MIN_SURFACE_POINTS:
            continue
        name = f"{band.scroll}_z{band.z0:05d}_w{number - innermost:03d}"
        write_tifxyz(
            band.surfaces / name, points[part], trust[part], band.scroll, frame,
            turn=int(number - innermost),
            first_column=int(columns[0]),
            source="automatic, not checked by hand",
        )
        valid = np.isfinite(points[part][..., 0])
        written.append({
            "name": name,
            "turn": int(number - innermost),
            "area_cm2": round(square_cm(grid_area(points[part]), frame.voxel_um), 2),
            "points": int(valid.sum()),
            "filled": round(float(valid.mean()), 3),
        })
    save_json(done, written)
    area = sum(turn["area_cm2"] for turn in written)
    print(
        f"{band.scroll} band {band.z0}: {len(written)} turns with {area:.0f} cm2, "
        f"{time.time() - began:.0f} s",
        flush=True,
    )


def write_surfaces(job: Job, frame: Frame, jobs: int = 1) -> None:
    """Writes the surfaces of all bands."""
    if not any((band.lengths / "aligned.npz").exists() for band in job.bands):
        raise FileNotFoundError(
            f"There is nothing unrolled in {job.lengths}. Run `turncount unroll` with the same "
            f"options first."
        )
    run_parallel(partial(write_band, frame=frame), job.bands, jobs)
    lists = [band.surfaces / "turns.json" for band in job.bands]
    turns = [turn for path in lists if path.exists() for turn in json.loads(path.read_text())]
    area = sum(turn["area_cm2"] for turn in turns)
    print(f"{job.scroll}: {len(turns)} surfaces with {area:.0f} cm2 in {job.surfaces}", flush=True)
