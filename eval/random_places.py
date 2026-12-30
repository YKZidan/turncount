"""Pictures of exported surfaces at places drawn by lot, with the slice they pass through.

Of every place there are two pictures, one above the other. The upper one is the scan on the
surface, seen from outside. The lower one is a slice of the scan, bent straight along the same
surface: the surface runs along its middle, between the two marks, and the sheets around it lie
above and below. A surface that stays on its sheet has the sheet in the middle from end to end.

A place is a piece of --length voxels along one row of an exported surface, without a hole on that
row. All such pieces are found first, and the lot decides which are drawn.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from common import job_of, options
from PIL import Image, ImageDraw, ImageFont

from turncount.pictures import scan, to_grey
from turncount.scroll import Scroll
from turncount.settings import SURFACE_STEP
from turncount.surfaces import read_tifxyz
from turncount.volumes import ChunkStore

EVERY = 10          # rows of a surface between two rows that are looked at
EDGE = 8            # rows at the upper and lower end that are left out
UP = 110            # voxels above and below the row in the upper picture
DEEP = 45           # voxels to both sides of the surface in the lower picture
STRETCH = 2         # the lower picture is drawn so many times higher
DEPTHS = (-2, 0, 2)     # the upper picture has the brightest of these depths
SMOOTH = 31         # voxels over which the direction of the surface is averaged
MARK = (255, 190, 0)


@dataclass(frozen=True)
class Place:
    folder: Path
    turn: int
    row: int
    first: int      # columns of the unbroken stretch
    last: int
    start: int      # voxels from the beginning of the stretch


def length_along(points: np.ndarray) -> np.ndarray:
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]


def all_places(folder: Path, length: int) -> list[Place]:
    """Every piece of the wanted length on the rows of all surfaces."""
    places = []
    for file in sorted(folder.glob("z*/[!.]*/meta.json")):
        grid, meta = read_tifxyz(file.parent)
        valid = np.isfinite(grid).all(-1)
        for row in range(EDGE, len(grid) - EDGE, EVERY):
            ends = np.flatnonzero(np.diff(np.r_[False, valid[row], False]))
            for first, last in zip(ends[::2], ends[1::2]):
                pieces = int(length_along(grid[row, first:last])[-1] // length)
                places += [Place(file.parent, meta["turn"], row, first, last, k * length)
                           for k in range(pieces)]
    return places


def draw_place(place: Place, length: int, store: ChunkStore, name: str) -> np.ndarray:
    grid, _ = read_tifxyz(place.folder)
    stretch = grid[place.row, place.first:place.last].astype(float)
    along = length_along(stretch)
    wanted = place.start + np.arange(length)
    line = np.stack([np.interp(wanted, along, stretch[:, k]) for k in range(3)], 1)
    padded = np.pad(line, ((SMOOTH // 2, SMOOTH // 2), (0, 0)), "edge")
    smooth = np.stack([np.convolve(padded[:, k], np.ones(SMOOTH) / SMOOTH, "valid")
                       for k in range(3)], 1)
    way = np.gradient(smooth, axis=0)
    across = np.stack([np.zeros(length), -way[:, 2], way[:, 1]], 1)
    across /= np.linalg.norm(across, axis=1)[:, None]

    depths = np.arange(-DEEP, DEEP + 1)
    section = store.sample((line + depths[:, None, None] * across).reshape(-1, 3))
    section = section.reshape(len(depths), length)

    column = np.interp(wanted, along, np.arange(place.first, place.last))
    left = np.floor(column).astype(int)
    right = np.minimum(left + 1, grid.shape[1] - 1)
    part = (column - left)[:, None]
    seen = np.zeros((2 * UP + 1, length))
    for number, height in enumerate(range(-UP, UP + 1)):
        row = int(np.floor(place.row + height / SURFACE_STEP))
        below = place.row + height / SURFACE_STEP - row
        if row < 0 or row + 1 >= len(grid):
            continue
        rows = [(1 - part) * grid[r, left] + part * grid[r, right] for r in (row, row + 1)]
        points = (1 - below) * rows[0] + below * rows[1]
        there = np.isfinite(points).all(1)
        values = [store.sample(points[there] + d * across[there]) for d in DEPTHS]
        seen[number, there] = np.max(values, 0)

    section = np.repeat(to_grey(section.astype(float)), STRETCH, 0)
    gap = np.zeros((8, length), np.uint8)
    picture = Image.fromarray(np.concatenate([to_grey(seen), gap, section])).convert("RGB")
    draw = ImageDraw.Draw(picture)
    middle = 2 * UP + 1 + len(gap) + STRETCH * DEEP + 1
    for end, inward in ((0, 1), (length - 1, -1)):
        for y in (UP, middle):
            draw.polygon([(end, y - 9), (end, y + 9), (end + 16 * inward, y)], fill=MARK)
    text = f"{name}, slice {line[0, 0]:.0f}, turn {place.turn}"
    font = ImageFont.load_default(20)
    draw.rectangle(draw.textbbox((8, 6), text, font=font), fill=(0, 0, 0))
    draw.text((8, 6), text, fill=MARK, font=font)
    return np.array(picture)


def main() -> None:
    parser = options(__doc__, "", 0, 0)
    parser.add_argument("scroll", help="name of the scroll")
    parser.add_argument("--sense", choices=("CW", "ACW"), help="that of the run")
    parser.add_argument("--count", type=int, default=4, help="how many places (default: 4)")
    parser.add_argument("--length", type=int, default=1500, help="voxels (default: 1500)")
    parser.add_argument("--seed", type=int, default=0, help="for the lot (default: 0)")
    parser.add_argument("--out", type=Path, default=Path("places.jpg"))
    chosen = parser.parse_args()
    scroll = Scroll(chosen.scroll, chosen.work)
    chosen.z1 = chosen.z1 or scroll.surface.shape[0]
    chosen.sense = {"CW": 1, "ACW": -1}[chosen.sense] if chosen.sense else scroll.sense()
    places = all_places(job_of(chosen).surfaces, chosen.length)
    drawn = np.random.default_rng(chosen.seed).permutation(len(places))[:chosen.count]
    store = ChunkStore(scan(scroll), keep=3000)
    pictures = [draw_place(places[i], chosen.length, store, chosen.scroll) for i in drawn]
    white = np.full((14, chosen.length, 3), 255, np.uint8)
    rows = [part for picture in pictures for part in (picture, white)][:-1]
    Image.fromarray(np.concatenate(rows)).save(chosen.out, quality=90)
    print(f"{chosen.out}: {len(pictures)} of {len(places)} places")


if __name__ == "__main__":
    main()
