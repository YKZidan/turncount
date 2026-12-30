"""Step `picture`: the scan on the unrolled strip, or a slice with every node coloured by turn."""
from __future__ import annotations

import colorsys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .job import Band, Job
from .join import joined_windows
from .lengths import strip_nodes, turn_span
from .scroll import Scroll
from .settings import SURFACE_MARGIN, SURFACE_STEP, WINDOW
from .sheet import refine_grid, surface_grid
from .surfaces import read_grid, read_tifxyz
from .volumes import ChunkStore, ZarrArray, list_folder, load_plane

GRID = 5                # voxels between the points of the grid that is sampled
TILE = 3000             # length of strip drawn at a time
SAMPLE_COLUMNS = 600    # columns sampled at a time
MAX_SLICE = 1100        # a slice wider than this is drawn from a coarser copy of the scan
TURN_COLOURS = 7        # colours before they repeat
LAST_HUE = 0.8          # violet, where the colours go from the first to the last turn
STRAY = (45, 45, 45)    # nodes with a number before the first or after the last turn
NUMBER_SIZE = 24        # pixels; height of a turn number written on a slice
NUMBER_REACH = 64       # pixels between a number and the line that the numbers follow
INK_DEPTHS = tuple(range(-5, 6))        # voxels along the normal that are searched for ink
SHEET_TILE = 40         # rows and columns of a flat sheet drawn at a time
SHEET_CHUNKS = 40       # chunks of the scan kept in memory meanwhile; one can have 16 MB
INK_FAINT, INK_SURE = 60, 200           # values of an ink volume drawn as nothing and as full ink
INK_COLOUR = (235, 45, 30)


def scan(scroll: Scroll, coarser: int = 0) -> ZarrArray:
    """The scan that the surfaces were predicted on, `coarser` levels below the prediction."""
    folders, _ = list_folder(f"{scroll.name}/volumes/")
    found = [f for f in folders if scroll.volume in f and "vcd3d" not in f]
    if not found:
        raise ValueError(f"The scan {scroll.volume} of {scroll.name} is not public")
    return ZarrArray(f"{found[0]}{scroll.level + coarser}", scroll.cache)


def sample_grid(
    store: ChunkStore, points: np.ndarray, normals: np.ndarray, depths: tuple[int, ...]
) -> np.ndarray:
    """Scan values on a grid of positions, the largest one over a few depths along the normal."""
    parts = []
    for left in range(0, points.shape[1], SAMPLE_COLUMNS):
        part = np.s_[:, left:left + SAMPLE_COLUMNS]
        places = [(points[part] + d * normals[part]).reshape(-1, 3) for d in depths]
        values = store.sample(np.concatenate(places))
        parts.append(values.reshape(len(depths), *points[part].shape[:2]).max(0))
    return np.concatenate(parts, 1)


def to_grey(image: np.ndarray) -> np.ndarray:
    """Stretches the contrast to 8 bits; empty places stay black."""
    values = image[image > 0]
    if not len(values):
        return np.zeros(image.shape, np.uint8)
    low, high = np.percentile(values, [1, 99.7])
    return (np.clip((image - low) / (high - low), 0, 1) * 255 * (image > 0)).astype(np.uint8)


def ink_volume(scroll: Scroll, key: str) -> ZarrArray:
    """A public ink prediction made on the same scan as the surfaces, at their scale."""
    if scroll.volume not in key:
        raise ValueError(f"{key} was not made on {scroll.volume}, the scan of the surfaces")
    return ZarrArray(f"{key.rstrip('/')}/{scroll.level}", scroll.cache)


def draw_strip(
    band: Band, u0: float, u1: float, pixel: int = 1, ink: str | None = None
) -> np.ndarray:
    """Scan values on the strip of a band from length u0 to u1, over all its slices.

    `pixel` is the size of a pixel in voxels: 1, 2, 4 or 8. At 1 the brightest of three depths is
    taken, otherwise the coarser copy of the scan. With `ink`, the name of a public ink volume, its
    values are drawn instead, the highest one close to the surface.
    """
    if pixel not in (1, 2, 4, 8):
        raise ValueError(f"a pixel can be 1, 2, 4 or 8 voxels wide, not {pixel}")
    nodes = strip_nodes(band, band.z0, band.z1)
    if nodes is None:
        raise ValueError(f"No unrolled nodes between slices {band.z0} and {band.z1}")
    scroll = Scroll(band.scroll, band.work)
    if ink:
        store = ChunkStore(ink_volume(scroll, ink), keep=SHEET_CHUNKS)
    else:
        store = ChunkStore(scan(scroll, coarser=pixel.bit_length() - 1), keep=500)
    heights = np.arange(band.z0, band.z1 + 1, GRID)
    parts = []
    for left in np.arange(u0, u1, TILE):
        columns = np.arange(left, min(left + TILE, u1) + 1, GRID)
        near = (nodes.u > columns[0] - SURFACE_MARGIN) & (nodes.u < columns[-1] + SURFACE_MARGIN)
        if near.sum() < 20:
            size = [(len(ticks) - 1) * GRID // pixel for ticks in (heights, columns)]
            parts.append(np.zeros(size, np.float32))
            continue
        part = nodes.select(near)
        points, normals, _ = surface_grid(
            part.position, part.normal, part.along, part.u, columns, heights
        )
        points, normals = (
            refine_grid(grid, GRID)[::pixel, ::pixel] for grid in (points, normals)
        )
        if ink:
            parts.append(sample_grid(store, points, normals, INK_DEPTHS))
        elif pixel == 1:
            parts.append(sample_grid(store, points, normals, (-1, 0, 1)))
        else:
            parts.append(sample_grid(store, (points + 0.5) / pixel - 0.5, normals, (0,)))
    return np.concatenate(parts, 1)


def draw_sheet(
    folder: Path, scroll: Scroll, pixel: int = 1, ink: str | None = None
) -> np.ndarray:
    """Scan or ink values on a surface written by `flatten`; the options are those of draw_strip."""
    if pixel not in (1, 2, 4):
        raise ValueError(f"a pixel of a flat sheet can be 1, 2 or 4 voxels wide, not {pixel}")
    grid, _ = read_tifxyz(folder)
    fine = SURFACE_STEP // pixel
    level = 0 if ink else pixel.bit_length() - 1
    array = ink_volume(scroll, ink) if ink else scan(scroll, level)
    store = ChunkStore(array, keep=SHEET_CHUNKS)
    depths = INK_DEPTHS if ink else ((-1, 0, 1) if pixel == 1 else (0,))
    image = np.zeros([(size - 1) * fine for size in grid.shape[:2]], np.float32)
    for left in range(0, grid.shape[1] - 1, SHEET_TILE):
        for top in range(0, grid.shape[0] - 1, SHEET_TILE):
            tile = grid[top:top + SHEET_TILE + 1, left:left + SHEET_TILE + 1]
            if not np.isfinite(tile).any():
                continue
            points = refine_grid(tile, fine)
            normals = np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1))
            normals /= np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-6)
            points = (points + 0.5) / 2**level - 0.5
            values = sample_grid(store, points, np.nan_to_num(normals), depths)
            place = np.s_[top * fine:, left * fine:]
            image[place][:values.shape[0], :values.shape[1]] = values
    return image


def lay_ink(grey: np.ndarray, ink: np.ndarray) -> np.ndarray:
    """The papyrus in grey with the ink in red over it."""
    share = np.clip((ink - INK_FAINT) / (INK_SURE - INK_FAINT), 0, 1)[..., None] * 0.65
    papyrus = np.repeat(grey[..., None], 3, 2)
    return (papyrus * (1 - share) + np.array(INK_COLOUR) * share).astype(np.uint8)


def slice_background(
    job: Job, z: int, y0: int, x0: int, size: int, sheets: bool
) -> tuple[np.ndarray, int, int]:
    """A square of slice z as an RGB picture, the size of its pixels, and how often they repeat."""
    scroll = Scroll(job.scroll, job.work)
    coarser = 0
    while 2 ** (coarser + 1) <= max(1, size // MAX_SLICE):
        coarser += 1
    step = 2**coarser
    box = (z // step, y0 // step, y0 // step + size // step, x0 // step, x0 // step + size // step)
    grey = load_plane(scan(scroll, coarser), *box).astype(float)
    scanned = grey > 0
    low, high = np.percentile(grey[scanned], [1, 99.5]) if scanned.any() else (0, 1)
    grey = np.clip((grey - low) / (high - low), 0, 1) * 200
    if sheets:
        sheet = load_plane(ZarrArray(scroll.surface_key + str(coarser), scroll.cache), *box) > 0
        sheet &= scanned
        grey[sheet] = grey[sheet] * 0.6 + 60
    zoom = max(1, 1000 // size)
    picture = np.repeat(np.repeat(np.stack([grey] * 3, -1), zoom, 0), zoom, 1).astype(np.uint8)
    return picture, step, zoom


def turn_colours() -> list[tuple[int, ...]]:
    return [
        tuple(int(255 * c) for c in colorsys.hsv_to_rgb(i / TURN_COLOURS, 1, 1))
        for i in range(TURN_COLOURS)
    ]


def colours_in_order(turns: int) -> list[tuple[int, ...]]:
    """One colour per turn, from red for the first to violet for the last, every other one paler.

    A number that is far off stands out, which it does not where seven colours repeat.
    """
    return [
        tuple(int(255 * c) for c in colorsys.hsv_to_rgb(
            LAST_HUE * i / max(1, turns - 1), *((1, 1) if i % 2 else (0.75, 0.6))))
        for i in range(turns)
    ]


def write_numbers(picture: np.ndarray, place: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """Writes every turn number once, along the line through the middle that meets most turns.

    `place` holds the nodes as (y, x) in pixels of the picture.
    """
    way = place - np.array(picture.shape[:2]) / 2
    best, direction = 0, np.array([0.0, 1.0])
    for angle in np.linspace(0, np.pi, 24, endpoint=False):
        tried = np.array([np.sin(angle), np.cos(angle)])
        met = len(np.unique(turn[np.abs(way @ (tried[1], -tried[0])) < NUMBER_REACH / 4]))
        if met > best:
            best, direction = met, tried
    aside = np.abs(way @ (direction[1], -direction[0]))
    image = Image.fromarray(picture)
    pen = ImageDraw.Draw(image)
    written: list[np.ndarray] = []
    for number in np.unique(turn):
        here = np.flatnonzero((turn == number) & (aside < NUMBER_REACH))
        if not len(here):
            continue
        spot = place[here[aside[here].argmin()]]
        if all(np.hypot(*(spot - other)) > NUMBER_SIZE for other in written):
            written.append(spot)
            pen.text((spot[1] + 8, spot[0] - NUMBER_SIZE / 2), str(number), fill=(255, 255, 255),
                     font_size=NUMBER_SIZE, stroke_width=3, stroke_fill=(0, 0, 0))
    return np.array(image)


def draw_slice(
    job: Job, z: int, y0: int, x0: int, size: int, numbers: bool = False, in_order: bool = False
) -> np.ndarray:
    """A square of slice z with every node in its turn's colour, and with turn numbers if asked.

    Seven colours repeat, or with `in_order` they go once from the innermost to the outermost turn.
    """
    joined = joined_windows(job.refined, job)
    windows = [window for window in joined.values() if window.start <= z < window.start + WINDOW]
    if not windows:
        raise ValueError(f"Slice {z} has no numbered nodes")
    picture, step, zoom = slice_background(job, z, y0, x0, size, sheets=not numbers)
    first, last = turn_span(joined)
    colours = colours_in_order(last - first + 1) if in_order else turn_colours()
    dot = max(1, zoom * 3 // 2)
    nodes = windows[0].nodes()
    near = np.abs(nodes.position[:, 0] - z) < 12
    place = (nodes.position[near, 1:] - (y0, x0)) / step * zoom
    turn = np.floor(nodes.winding[near]).astype(int) - first
    inside = ((place >= 0) & (place < picture.shape[:2])).all(1)
    for (y, x), number in zip(place[inside].astype(int), turn[inside]):
        if in_order:
            colour = colours[number] if 0 <= number < len(colours) else STRAY
        else:
            colour = colours[number % TURN_COLOURS]
        picture[max(0, y - dot):y + dot, max(0, x - dot):x + dot] = colour
    return write_numbers(picture, place[inside], turn[inside]) if numbers else picture


def outlines(grid: np.ndarray, z: float) -> list[np.ndarray]:
    """Where a tifxyz surface meets slice z: lines of points (y, x) along its columns."""
    above, below = grid[:-1], grid[1:]
    with np.errstate(invalid="ignore", divide="ignore"):
        share = (z - above[..., 0]) / (below[..., 0] - above[..., 0])
        meets = (share >= 0) & (share < 1)
    row = meets.argmax(0)
    column = np.flatnonzero(meets.any(0))
    row = row[column]
    share = share[row, column][:, None]
    points = (1 - share) * above[row, column, 1:] + share * below[row, column, 1:]
    return np.split(points, np.flatnonzero(np.diff(column) > 1) + 1)


def draw_outlines(
    job: Job, z: int, y0: int, x0: int, size: int, folders: list[Path]
) -> np.ndarray:
    """A square of slice z of the scan with the outlines of finished tifxyz surfaces."""
    picture, step, zoom = slice_background(job, z, y0, x0, size, sheets=False)
    image = Image.fromarray(picture)
    pen = ImageDraw.Draw(image)
    colours = turn_colours()
    scale = zoom / step
    shown = 0
    for number, folder in enumerate(folders):
        colour = colours[number * 2 % TURN_COLOURS]
        # each line is a little thinner than the one before it, so that both can be seen where two
        # surfaces lie on one place
        width = max(1, round(2 * zoom * (1 - 0.8 * number / len(folders))))
        inside = False
        for line in outlines(read_grid(folder).astype(float), z):
            line = (line - (y0, x0)) * scale
            inside |= bool(((line > 0) & (line < image.height)).all(1).any())
            pen.line([(x, y) for y, x in line], fill=colour, width=width)
        if inside:
            pen.text((10, 8 + 30 * shown), folder.name, fill=colour, font_size=26, stroke_width=3,
                     stroke_fill=(0, 0, 0))
            shown += 1
    return np.array(image)


def save_picture(image: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(image).save(path)
    print(f"{path}: {image.shape[1]} x {image.shape[0]} pixels, {(image > 0).mean():.0%} filled")
