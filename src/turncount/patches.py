"""Step `patches`: the sure parts of all turns as numbered patches for the spiral fitter.

The fitter holds a patch together as one piece of sheet, and points on it with an absolute turn
number say on which turn it has to lie. So a patch carries more than a line or a ray: the surface
itself and its number. This step cuts the surfaces of `turncount surfaces` into tiles, keeps only
the points whose number can be trusted, and writes

- one tifxyz folder per tile in `patches/`, as VC3D and vc_object_ingest read them, and
- `abs_winding.json`, point collections with the number of every tile. Its points lie exactly on
  points of the tile, so that the fitter's own search ties them to it.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, label

from . import settings
from .job import Job, content_uuid, need, save_json
from .scroll import Frame, angles, wrap
from .surfaces import read_grid, write_tifxyz


def whole_cells(filled: np.ndarray) -> np.ndarray:
    """Cells of a grid whose four corners are there."""
    return filled[:-1, :-1] & filled[1:, :-1] & filled[:-1, 1:] & filled[1:, 1:]


def largest_piece(filled: np.ndarray) -> np.ndarray:
    """The points of the largest connected group of whole cells."""
    pieces, count = label(whole_cells(filled), structure=np.ones((3, 3)))
    kept = np.zeros_like(filled)
    if count:
        cells = pieces == np.bincount(pieces.ravel())[1:].argmax() + 1
        for row, column in ((0, 0), (1, 0), (0, 1), (1, 1)):
            rows, columns = cells.shape
            kept[row:row + rows, column:column + columns] |= cells
    return kept


def marked_points(filled: np.ndarray, angle: np.ndarray) -> np.ndarray:
    """Rows and columns of a few points that get the number, spread over a tile.

    The number of a turn changes at angle zero, and the fitter's axis may differ a little from
    ours. So none of them lies close to it. The fitter trims every patch by a cell before it uses
    it and lets go of the numbers in what it trimmed, so they also lie well inside where they can.
    """
    away = filled & (np.abs(wrap(angle)) > settings.PATCH_SEAM)
    solid = whole_cells(filled)
    for rim in (2, 1, 0):                       # narrow tiles have no point two cells from the edge
        inside = np.zeros_like(filled)
        inside[:-1, :-1] = binary_erosion(solid, np.ones((3, 3)), rim) if rim else solid
        places = np.argwhere(away & inside)
        if len(places):
            break
    if not len(places):
        return places
    wanted = min(settings.PATCH_POINTS, len(places))
    return places[np.linspace(0, len(places) - 1, wanted).astype(int)]


def cut_turn(
    points: np.ndarray, trust: np.ndarray, axis: np.ndarray
) -> list[tuple[int, int, np.ndarray, np.ndarray, np.ndarray]]:
    """Tiles of one turn: first row and column, points (nan where left out), trust, marked places."""
    size = settings.PATCH_SIZE
    known = np.isfinite(points).all(-1)
    angle = np.zeros(known.shape)
    angle[known] = angles(points[known].astype(np.float64), axis)
    sure = known & (trust >= settings.PATCH_TRUST)
    tiles = []
    for row in range(0, max(1, sure.shape[0] - 1), size):
        for column in range(0, max(1, sure.shape[1] - 1), size):
            part = np.s_[row:row + size + 1, column:column + size + 1]
            kept = largest_piece(sure[part])
            if min(kept.shape) < 2 or whole_cells(kept).sum() < settings.PATCH_MIN_CELLS:
                continue
            marked = marked_points(kept, angle[part])
            if len(marked):
                tile = np.where(kept[..., None], points[part], np.nan)
                tiles.append((row, column, tile, trust[part], marked))
    return tiles


def write_patches(job: Job, frame: Frame) -> Path:
    """Writes the patches of all bands and one file with their numbers."""
    with np.load(need(job.evidence_file(job.starts[0]), "read")) as data:
        axis = data["axis"]
    folder = job.folder / "patches"
    if folder.exists():
        shutil.rmtree(folder)
    collections = {}
    point_id = 0
    for band in job.bands:
        for turn in json.loads(need(band.surfaces / "turns.json", "surfaces").read_text()):
            if turn["turn"] < 1:
                continue                        # the fitter counts from one
            surface = band.surfaces / turn["name"]
            trust = np.array(Image.open(surface / "trust.tif")) / 255.0
            for row, column, tile, sure, marked in cut_turn(read_grid(surface), trust, axis):
                name = f"{turn['name']}_r{row:04d}_c{column:04d}"
                write_tifxyz(
                    folder / name, tile, sure, job.scroll, frame,
                    turn=turn["turn"], source="automatic, not checked by hand",
                )
                entries = {}
                for place in marked:
                    point_id += 1
                    entries[str(point_id)] = {
                        "creation_time": 0,
                        "p": [round(float(v), 2) for v in tile[tuple(place)][::-1]],
                        "wind_a": float(turn["turn"]),
                    }
                content = [(entry["p"], entry["wind_a"]) for entry in entries.values()]
                collections[str(len(collections) + 1)] = {
                    "uuid": content_uuid(job.scroll, "patches", name, content),
                    "name": name,
                    "color": [0.9, 0.5, 0.1],
                    "metadata": {"winding_is_absolute": True},
                    "points": entries,
                }
    if not collections:
        raise ValueError(f"No part of any turn in {job.surfaces} is sure enough for a patch")
    path = folder / "abs_winding.json"
    save_json(path, {
        "vc_pointcollections_json_version": "1",
        "coordinates": frame.coordinates,
        "collections": collections,
    }, indent=None)
    print(f"{job.scroll}: {len(collections)} numbered patches in {folder}", flush=True)
    return path
