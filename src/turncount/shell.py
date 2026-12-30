"""An outer shell for the spiral fitter, from any winding inference store.

villa's fitter uses a store only where a ray lies inside the scroll's outer shell, a surface around
the whole scroll. Without one it stops, and with the shell switched off it leaves the store out
without a word. Few scrolls have a published shell. This one is the outermost crossing of the store
in every direction from the centre line, widened a little. It says where the store ends, not where
the papyrus does, so its own loss in the fit should have no weight.

    python -m turncount.shell winding_inference umbilicus.json outer_shell
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, maximum_filter

from turncount.job import content_uuid
from turncount.rays import read_umbilicus

COLUMNS = 360           # one per degree
# voxels between two rows of the surface. The fitter trusts a shell where it has many points,
# compared with the densest place. With rows 10 apart its default `shell_min_confidence` drops
# all pairs
ROW_STEP = 5
BLOCK = 50              # slices whose crossings give one row of radii
REACH = (3, 7)          # blocks and degrees in which the outermost crossing counts
SMOOTH = (1, 3)         # blocks and degrees
MARGIN = 15.0           # voxels outside the outermost crossing
WRAP = ("nearest", "wrap")


def read_crossings(store: Path) -> np.ndarray:
    """All crossings of a store, zyx."""
    manifest = json.loads((store / "manifest.json").read_text())
    found = []
    for shard in manifest["shards"]:
        origin, step, offsets, along = (
            np.load(store / shard["name"] / shard["arrays"][name]["file"])
            for name in ("ray_origin_zyx", "ray_step_zyx", "crossing_offsets", "crossing_t"))
        ray = np.repeat(np.arange(len(origin)), np.diff(offsets.astype(np.int64)))
        found.append(origin[ray] + step[ray] * along[:, None])
    return np.concatenate(found) if found else np.zeros((0, 3))


def centre(axis: np.ndarray, z: np.ndarray) -> np.ndarray:
    return np.stack([np.interp(z, axis[:, 0], axis[:, i]) for i in (1, 2)], -1)


def shell_grid(points: np.ndarray, axis: np.ndarray) -> np.ndarray:
    """The shell as a grid of points, zyx: rows along the scroll, columns around it."""
    if not len(points):
        raise SystemExit("The store has no crossings, so there is nothing to draw a shell around.")
    away = points[:, 1:] - centre(axis, points[:, 0])
    column = np.floor(np.arctan2(away[:, 0], away[:, 1]) / (2 * np.pi) % 1 * COLUMNS)
    column = column.astype(int) % COLUMNS
    first = np.floor(points[:, 0].min() / BLOCK) * BLOCK
    block = ((points[:, 0] - first) // BLOCK).astype(int)
    radius = np.zeros((block.max() + 1, COLUMNS))
    np.maximum.at(radius, (block, column), np.hypot(*away.T))
    radius = np.where(radius > 0, maximum_filter(radius, REACH, mode=WRAP), 0)
    # directions without a crossing take the radius of the nearest one that has some
    three = np.tile(radius, 3)
    near = distance_transform_edt(three == 0, return_distances=False, return_indices=True)
    radius = three[tuple(near)][:, COLUMNS:2 * COLUMNS]
    radius = gaussian_filter(radius, SMOOTH, mode=WRAP) + MARGIN
    middle = first + BLOCK * (np.arange(len(radius)) + 0.5)
    z = np.arange(first, first + BLOCK * len(radius) + 1, ROW_STEP)
    radius = np.stack([np.interp(z, middle, r) for r in radius.T], 1)
    # a quarter of a degree in: the middle of one of the fitter's bins, which are half a degree wide
    angle = (np.arange(COLUMNS) + 0.25) / COLUMNS * 2 * np.pi
    around = np.stack([np.sin(angle), np.cos(angle)], -1)
    return np.concatenate([
        np.repeat(z[:, None, None], COLUMNS, 1),
        centre(axis, z)[:, None] + radius[..., None] * around], -1)


def share_inside(points: np.ndarray, grid: np.ndarray, axis: np.ndarray) -> float:
    """The share of crossings that the shell encloses."""
    limit = np.linalg.norm(grid[..., 1:] - centre(axis, grid[:, 0, 0])[:, None], axis=-1)
    away = points[:, 1:] - centre(axis, points[:, 0])
    row = np.rint((points[:, 0] - grid[0, 0, 0]) / ROW_STEP).astype(int).clip(0, len(grid) - 1)
    column = (np.arctan2(away[:, 0], away[:, 1]) / (2 * np.pi) % 1 * COLUMNS).astype(int) % COLUMNS
    return float((np.hypot(*away.T) <= limit[row, column]).mean())


def write_shell(store: Path, umbilicus: Path, folder: Path) -> float:
    """Writes the shell of a store as a tifxyz surface; returns the share of crossings inside."""
    manifest = json.loads((store / "manifest.json").read_text())
    axis = read_umbilicus(umbilicus)
    points = read_crossings(store)
    grid = shell_grid(points, axis).astype(np.float32)
    partial = folder.with_name(f".{folder.name}.part{os.getpid()}")
    partial.mkdir(parents=True, exist_ok=True)
    for channel, name in enumerate("zyx"):
        Image.fromarray(grid[..., channel]).save(partial / f"{name}.tif", compression="tiff_lzw")
    across = np.linalg.norm(np.diff(grid, axis=1), axis=-1).mean()
    name = f"{manifest.get('scroll') or 'scroll'}-outer-shell"
    content = hashlib.sha256(grid.tobytes()).hexdigest()
    meta = {
        "format": "tifxyz", "type": "seg", "name": name,
        "uuid": content_uuid(manifest.get("scroll") or "", "outer_shell", name, content),
        "scale": [1 / float(across), 1 / ROW_STEP],
        "bbox": [grid.reshape(-1, 3).min(0)[::-1].tolist(),
                 grid.reshape(-1, 3).max(0)[::-1].tolist()],
    }
    if manifest.get("coordinates"):
        meta["coordinates"] = manifest["coordinates"]
    (partial / "meta.json").write_text(json.dumps(meta, indent=1))
    if folder.exists():
        shutil.rmtree(folder)
    os.replace(partial, folder)
    return share_inside(points, grid, axis)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("store", type=Path, help="folder with the store's manifest.json")
    parser.add_argument("umbilicus", type=Path, help="umbilicus.json that belongs to the store")
    parser.add_argument("out", type=Path, help="folder to write the surface into")
    options = parser.parse_args()
    inside = write_shell(options.store, options.umbilicus, options.out)
    print(f"{options.out}: {inside:.1%} of the crossings lie inside")


if __name__ == "__main__":
    main()
