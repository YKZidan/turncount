"""What the scripts of this test share: folders, villa's code, and the public labels of one slab.

A slab is 400 slices of PHercParis4. All positions are in voxels of level 2 of the 2.4 um scan
20260411134726, so one voxel is 9.6 um. That is the frame of the published spiral dataset, of
turncount's results and of the fits.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SLAB_HEIGHT = 400
VILLA_COMMIT = "ecd2c46e6d4c97efb8f18b3b1e0af4cb5f66e3ce"       # 23 December 2026
FIBER_STEP = 4          # every fourth point of a fiber is scored
FIBER_MIN_POINTS = 6    # ... if so many of them are in the slab


@dataclass(frozen=True)
class Slab:
    """The slices z0 to z1, and where the test keeps its files."""

    work: Path
    z0: int

    @property
    def z1(self) -> int:
        return self.z0 + SLAB_HEIGHT

    @property
    def root(self) -> Path:
        return Path(self.work) / "fit"

    @property
    def public(self) -> Path:
        """Public files that do not depend on the slab."""
        return self.root / "public"

    @property
    def folder(self) -> Path:
        """Inputs that were cut out or made for this slab, and its fits."""
        return self.root / f"z{self.z0:05d}"

    @property
    def fields_name(self) -> str:
        """Name under which the fitter finds the direction and density fields of the slab."""
        return f"slab{self.z0}"

    @property
    def tracks_file(self) -> Path:
        return self.folder / "tracks.npz"

    @property
    def crossings_file(self) -> Path:
        return self.folder / "crossings.npz"

    @property
    def held_out_file(self) -> Path:
        """Names of the groups of labels that the control `labels` does not see."""
        return self.folder / "labels_held_out.json"

    def constraints_file(self, kind: str) -> Path:
        return self.folder / f"constraints_{kind}.json"


@dataclass(frozen=True)
class Line:
    """Points in a fixed order whose turns are known relative to each other."""

    name: str
    position: np.ndarray    # zyx
    turn: np.ndarray        # all zero where the points are said to lie on one turn


def options(description: str) -> argparse.ArgumentParser:
    """Options that all scripts have."""
    parser = argparse.ArgumentParser(
        description=description, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--work", type=Path, default=Path("work"),
                        help="folder for all files (default: work)")
    return parser


def add_villa_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--villa", type=Path, default=Path("work/villa"),
                        help="checkout of villa (default: work/villa)")
    parser.add_argument("--threads", type=int, default=2)


def use_villa(villa: Path, threads: int) -> None:
    """Makes the fitter's modules importable. Has to run before torch is imported.

    The folder goes to the end of the search path, so that the compiled package `vc_spiral` is
    found where it was installed and not as source code without its compiled parts.
    """
    code = villa.resolve() / "spiral-fitting"
    if not (code / "fit_spiral.py").exists():
        raise FileNotFoundError(f"{code} is not villa's spiral-fitting. Give the checkout: --villa")
    os.environ["OMP_NUM_THREADS"] = str(threads)
    sys.path.append(str(code))
    import torch

    torch.set_num_threads(threads)


def villa_commit(villa: Path) -> str:
    """Commit of the checkout, or "unknown". Says so if it is not the one the test was made for."""
    call = ["git", "-C", str(villa), "rev-parse", "HEAD"]
    answer = subprocess.run(call, capture_output=True, text=True)
    commit = answer.stdout.strip() if answer.returncode == 0 else "unknown"
    if commit != VILLA_COMMIT:
        print(f"Warning: villa is at commit {commit}. This test was made for {VILLA_COMMIT}.")
    return commit


def longest_part_inside(position: np.ndarray, slab: Slab) -> slice:
    """The longest run of consecutive points in the slab: the part that the fitter would use too."""
    inside = (position[:, 0] >= slab.z0) & (position[:, 0] < slab.z1)
    edges = np.flatnonzero(np.diff(np.r_[False, inside, False]))
    starts, ends = edges[::2], edges[1::2]
    if not len(starts):
        return slice(0, 0)
    longest = np.argmax(ends - starts)
    return slice(starts[longest], ends[longest])


def read_collections(path: Path) -> list[Line]:
    """Lines of a VC3D file of point collections, their points in the order of their ids.

    The turn of a point without a number is nan.
    """
    lines = []
    for name, collection in json.loads(path.read_text())["collections"].items():
        points = [point for _, point in sorted(
            collection["points"].items(), key=lambda entry: int(entry[0])
        )]
        if points:
            position = np.array([point["p"][::-1] for point in points], float)
            turn = np.array([point.get("wind_a") for point in points], float)   # None becomes nan
            lines.append(Line(name, position, turn))
    return lines


def write_collections(path: Path, lines: list[Line]) -> None:
    """Writes lines as VC3D point collections with relative turn numbers."""
    collections = {}
    point_id = 0
    for number, line in enumerate(lines):
        points = {}
        for position, turn in zip(line.position, line.turn):
            point_id += 1
            points[str(point_id)] = {
                "creation_time": 0,
                "p": [float(value) for value in position[::-1]],
                "wind_a": float(turn) if np.isfinite(turn) else None,
            }
        collections[str(number + 1)] = {
            "name": line.name,
            "color": [0.0, 0.7, 0.6],
            "metadata": {"winding_is_absolute": False},
            "points": points,
        }
    content = {"vc_pointcollections_json_version": "1", "collections": collections}
    path.write_text(json.dumps(content))


def numbered_labels(slab: Slab) -> list[Line]:
    """Groups of points with turn numbers placed by hand, as far as they lie in the slab."""
    lines = []
    for line in read_collections(slab.public / "relative_windings.json"):
        part = longest_part_inside(line.position, slab)
        turn = line.turn[part]
        if len(turn) > 1 and np.isfinite(turn).all():
            lines.append(Line(line.name, line.position[part], turn))
    return lines


def same_turn_labels(slab: Slab) -> list[Line]:
    """Lines of points that people have marked as lying on one turn."""
    lines = []
    for line in read_collections(slab.public / "same_windings.json"):
        position = line.position[longest_part_inside(line.position, slab)]
        if len(position) > 1:
            lines.append(Line(line.name, position, np.zeros(len(position))))
    return lines


def fibers(slab: Slab) -> list[Line]:
    """Papyrus fibers that people have traced. A fiber stays on one turn."""
    with np.load(slab.public / "fibers.npz") as data:
        all_points = np.split(data["position"], data["offsets"][1:-1])
    lines = []
    for number, points in enumerate(all_points):
        position = points[longest_part_inside(points, slab)][::FIBER_STEP]
        if len(position) >= FIBER_MIN_POINTS:
            lines.append(Line(str(number), position, np.zeros(len(position))))
    return lines
