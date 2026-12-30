"""Turns a winding inference store, of any maker, into constraint lines for the spiral fitter.

    python -m turncount.rays STORE UMBILICUS.json OUT.json --z0 10000 --z1 10400

A store in the format of villa's `winding_inference` holds rays with numbered crossings. The fitter
draws a few pairs of them per step for the spacing of its turns. The same rays can be given to it as
relative windings, which pull every crossing to its turn. In our fits of PHercParis4 that helped
far more than the store alone. The weights that this needs are written to fit_settings.json next to
OUT.json (docs/spiral_fit.md says what each does).

Every ray becomes one line: its crossings between the slices z0 and z1, from the inside out. The
numbers are the store's own. Nothing is checked or corrected here.
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from . import settings
from .constraints import Constraint, write_points
from .job import save_json

ARRAYS = ("ray_origin_zyx", "ray_step_zyx", "crossing_t", "crossing_offsets", "crossing_level")


def read_umbilicus(path: Path) -> np.ndarray:
    """Rows of z, y, x along the centre of the scroll."""
    points = json.loads(path.read_text())["control_points"]
    return np.array(sorted((point["z"], point["y"], point["x"]) for point in points), float)


def longest_run(inside: np.ndarray) -> slice:
    """The longest stretch of neighbouring crossings that are inside."""
    edges = np.flatnonzero(np.diff(np.r_[False, inside, False].astype(int)))
    starts, ends = edges[::2], edges[1::2]
    if not len(starts):
        return slice(0, 0)
    best = (ends - starts).argmax()
    return slice(starts[best], ends[best])


def lines_of_store(
    store: Path, axis: np.ndarray, z0: float, z1: float, every: int = 1
) -> Iterator[Constraint]:
    """One line per ray, or per `every`-th ray, with its crossings between z0 and z1."""
    manifest = json.loads((store / "manifest.json").read_text())
    if manifest.get("artifact_type") != "winding_inference_crossings":
        raise ValueError(f"{store} is not a winding inference store")
    met = 0
    for number, shard in enumerate(manifest["shards"]):
        folder = store / shard.get("name", f"shard_{number}")
        origin, step, along, first, level = (
            np.load(folder / f"{name}.npy", mmap_mode="r") for name in ARRAYS
        )
        first = np.asarray(first, np.int64)
        full = np.flatnonzero(np.diff(first) >= settings.LINE_MIN_LENGTH)
        ends = np.stack([along[first[full]], along[first[full + 1] - 1]])
        height = np.sort(origin[full, 0] + ends * step[full, 0], axis=0)
        for ray in full[(height[1] >= z0) & (height[0] < z1)]:
            here = slice(first[ray], first[ray + 1])
            height = origin[ray, 0] + along[here] * step[ray, 0]
            part = longest_run((height >= z0) & (height < z1))
            if part.stop - part.start < settings.LINE_MIN_LENGTH:
                continue
            met += 1
            if (met - 1) % every:
                continue
            position = (origin[ray] + along[here][part, None] * step[ray]).astype(float)
            turn = np.asarray(level[here][part], int)
            centre = np.stack(
                [np.interp(position[:, 0], axis[:, 0], axis[:, k]) for k in (1, 2)], 1)
            radius = np.linalg.norm(position[:, 1:] - centre, axis=1)
            if np.polyfit(turn, radius, 1)[0] < 0:      # turns have to grow outwards
                turn = -turn
            if turn[0] > turn[-1]:
                position, turn = position[::-1], turn[::-1]
            nothing = np.zeros(len(turn))
            yield Constraint(position, turn - turn[0], nothing, nothing + 1)


def main() -> None:
    text = argparse.RawDescriptionHelpFormatter
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=text)
    parser.add_argument("store", type=Path, help="folder with manifest.json")
    parser.add_argument("umbilicus", type=Path, help="centre line in the store's coordinates")
    parser.add_argument("out", type=Path, help="point collections to write")
    parser.add_argument("--z0", type=float, default=-np.inf, help="first slice")
    parser.add_argument("--z1", type=float, default=np.inf, help="slice after the last one")
    parser.add_argument("--every", type=int, default=1, help="take only every n-th ray")
    chosen = parser.parse_args()
    axis = read_umbilicus(chosen.umbilicus)
    lines = list(lines_of_store(chosen.store, axis, chosen.z0, chosen.z1, chosen.every))
    if not lines:
        parser.error("no ray has enough crossings between these slices")
    manifest = json.loads((chosen.store / "manifest.json").read_text())
    write_points(chosen.out, lines, "ray", str(manifest["fingerprint"]), manifest.get("coordinates"))
    save_json(chosen.out.with_name("fit_settings.json"), settings.FIT_SETTINGS)
    print(f"{len(lines)} lines with {sum(len(line.turn) for line in lines)} points: {chosen.out}")


if __name__ == "__main__":
    main()
