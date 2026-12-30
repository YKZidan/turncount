"""The public data of one scroll: surface prediction, direction field and axis, in one frame."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import _core
from .settings import AXIS_SPIKE, WINDOW_MARGIN
from .volumes import (
    ZarrArray, fetch_cached, list_folder, load_slab, scroll_metadata, volume_orientation
)

SENSE_NAMES = {1: "CW", -1: "ACW"}      # what the spiral fitter calls the two rolling directions


@dataclass(frozen=True)
class Frame:
    """What the coordinates of a result mean, for programs that read it."""

    volume: str         # id of the scan in the public metadata
    scale: float        # coordinate = voxel of the scan at full resolution x scale
    voxel_um: float     # edge of a voxel of the coordinates in micrometres

    @property
    def coordinates(self) -> dict[str, object]:
        """The declaration that vc_object_ingest reads from surfaces and point collections."""
        return {"volume_uuid": self.volume, "scale_factor": self.scale}


def without_spikes(axis: np.ndarray, most: float) -> np.ndarray:
    """The axis without points that lie further than `most` voxels beside their two neighbours.

    The angle of every node is taken around the axis. Where a single point of it is wrong by many
    turns, nothing around that height can be unrolled.
    """
    while len(axis) > 3:
        below, here, above = axis[:-2], axis[1:-1], axis[2:]
        part = (here[:, :1] - below[:, :1]) / np.maximum(above[:, :1] - below[:, :1], 1e-6)
        beside = np.linalg.norm((below + part * (above - below) - here)[:, 1:3], axis=1)
        worst = int(beside.argmax())
        if beside[worst] <= most:
            break
        axis = np.delete(axis, worst + 1, 0)
    return axis


def angles(position: np.ndarray, axis: np.ndarray) -> np.ndarray:
    """Angle of zyx positions around the axis, in turns from 0 to 1."""
    y = position[:, 1] - np.interp(position[:, 0], axis[:, 0], axis[:, 1])
    x = position[:, 2] - np.interp(position[:, 0], axis[:, 0], axis[:, 2])
    return (np.arctan2(y, x) / (2 * np.pi)) % 1.0


def wrap(turns: np.ndarray) -> np.ndarray:
    """Difference of two angles as the shorter way round, from -0.5 to 0.5 turns."""
    return (turns + 0.5) % 1.0 - 0.5


class Scroll:
    """Finds the volumes of a scroll. All positions are in voxels of its surface prediction.

    surface       the m7 surface prediction, thresholded at 0.2
    fields        the lasagna volumes "nx", "ny" (sheet normal) and "grad_mag" (winding density)
    to_field      3 x 4 matrix from a prediction voxel (z, y, x, 1) to a full-resolution voxel of
                  the scan the fields were made on, which may be another scan of the same scroll
    field_voxel   edge of a voxel of `fields` in that scan
    gain          turns per prediction voxel for one count of "grad_mag"
    axis          rows of z, y, x along the centre of the scroll, or None if none is published
    voxel_um      edge of a prediction voxel in micrometres
    """

    def __init__(self, name: str, work: Path) -> None:
        self.name = name
        self.cache = Path(work) / "cache"
        metadata = scroll_metadata(name, self.cache)

        folders, _ = list_folder(f"{name}/representations/predictions/surfaces/")
        found = [f for f in folders if "surface-m7" in f and f.endswith("th0.2.zarr/")]
        if not found:
            raise ValueError(f"{name} has no public m7 surface prediction")
        self.surface_key = found[0]
        self.surface = ZarrArray(self.surface_key + "0", self.cache)
        self.volume = self.surface_key.split("/")[-2][:14]
        self.level = 2 if "-m7-L2-" in self.surface_key else 0      # of the scan it was made on
        properties = metadata["volumes"][self.volume]["properties"]
        self.voxel_um = properties["pixel_size_um"] * 2**self.level

        folders, _ = list_folder(f"{name}/representations/predictions/lasagna/")
        if not folders:
            raise ValueError(f"{name} has no public lasagna volumes")
        _, files = list_folder(folders[0])
        manifest_key = [f for f in files if f.endswith(".lasagna.json")][0]
        manifest = json.loads(fetch_cached(manifest_key, self.cache))
        self.fields: dict[str, ZarrArray] = {}
        voxels = {}
        for group in manifest["groups"].values():
            for channel in group["channels"]:
                self.fields[channel] = ZarrArray(folders[0] + group["zarr"], self.cache)
                voxels[channel] = float(manifest["source_to_base"] * 2 ** group["scaledown"])
        self.field_voxel = voxels["nx"]
        self.density_voxel = voxels["grad_mag"]

        field_volume = folders[0].split("/")[-2][:14]
        self.to_field, scale = self._map_to(field_volume, metadata)
        self.gain = manifest["grad_mag_factor"] / manifest["grad_mag_encode_scale"] * scale
        self.axis = self._published_axis(field_volume, scale)

    @property
    def frame(self) -> Frame:
        """Frame of the prediction, and so of all results."""
        return Frame(self.volume, 1 / 2**self.level, self.voxel_um)

    def sense(self) -> int:
        """Rolling direction by the public metadata: +1 or -1 as in Job.

        Every scroll shows the same spiral when it is seen from its top. So the direction in a
        volume follows from whether its slices run from top to bottom and whether its coordinates
        are left-handed: "CW" (+1) if the answers are the same, "ACW" (-1) if not. This is the rule
        of the spiral fitter (surface_orientation.py in villa).
        """
        flags = volume_orientation(self.name, self.volume, self.cache)
        missing = [name for name, value in flags.items() if value is None]
        if missing:
            raise ValueError(
                f"The rolling direction of {self.name} is not known: the public metadata of volume "
                f"{self.volume} has no {' and no '.join(missing)}. To find it, run `turncount "
                f"read` on a few windows, then `turncount solve` on them with --sense CW and with "
                f"--sense ACW. The right one has the lower costs. Give it with --sense from then "
                f"on."
            )
        top_to_bottom, left_handed = flags.values()
        return 1 if top_to_bottom == left_handed else -1

    def _map_to(self, field_volume: str, metadata: dict) -> tuple[np.ndarray, float]:
        """Map from the prediction to the scan of the fields, and how much it enlarges."""
        if field_volume == self.volume:
            scale = float(2**self.level)
            return np.eye(3, 4) * scale, scale
        for source in metadata["sample"]["properties"]["volume_transforms"]:
            if source["from_volume_id"] != self.volume:
                continue
            for transform in source["transforms"]:
                if transform["to_volume_id"] == field_volume:
                    matrix = np.array(transform["matrix"])[:3]      # published in x, y, z order
                    matrix = np.concatenate([matrix[::-1, :3][:, ::-1], matrix[::-1, 3:]], 1)
                    return matrix, np.cbrt(abs(np.linalg.det(matrix[:, :3])))
        raise ValueError(
            f"No public transform leads from volume {self.volume} of {self.name}, on which its "
            f"surfaces were predicted, to volume {field_volume}, on which its fields were made"
        )

    def _published_axis(self, field_volume: str, scale: float) -> np.ndarray | None:
        _, files = list_folder(f"{self.name}/representations/umbilicus/")
        if not files:
            return None
        points = json.loads(fetch_cached(files[-1], self.cache))["control_points"]
        axis = np.array(sorted((p["z"], p["y"], p["x"]) for p in points), float)
        axis_volume = files[-1].split("/")[-1][:14]
        if axis_volume == field_volume and field_volume != self.volume:
            inverse = np.linalg.inv(self.to_field[:, :3])
            axis = (axis - self.to_field[:, 3]) @ inverse.T
            axis = axis[np.argsort(axis[:, 0])]
        elif scale != 1.0:
            axis = axis / scale
        kept = without_spikes(axis, AXIS_SPIKE)
        if len(kept) < len(axis):
            left_out = sorted(set(axis[:, 0].astype(int)) - set(kept[:, 0].astype(int)))
            print(f"{self.name}: {len(left_out)} points of the published axis lie far beside their "
                  f"neighbours and are left out, at slices {', '.join(map(str, left_out))}",
                  flush=True)
        return kept

    def window(self, z0: int, z1: int, axis: np.ndarray, threads: int) -> _core.WindowGraph:
        """Reads the slices z0 to z1 into memory, ready to be turned into nodes and links."""
        if self.density_voxel != self.field_voxel:
            raise ValueError(f"The lasagna volumes of {self.name} do not share one voxel size")
        size_z, size_y, size_x = self.surface.shape
        below, above = z0 - WINDOW_MARGIN, z1 + WINDOW_MARGIN
        surface = load_slab(self.surface, max(0, below), min(size_z, above), packed=True)
        corners = [(z, y, x, 1.0) for z in (below, above) for y in (0, size_y) for x in (0, size_x)]
        heights = (np.array(corners) @ self.to_field.T)[:, 0]
        fields = []
        for channel in ("nx", "ny", "grad_mag"):
            array = self.fields[channel]
            low = max(0, int(heights.min() / self.field_voxel) - 1)
            high = min(array.shape[0], int(heights.max() / self.field_voxel) + 2)
            fields.append(load_slab(array, low, high))
        return _core.WindowGraph(
            surface, *fields,
            to_field=self.to_field.astype(np.float32).tolist(),
            field_voxel=self.field_voxel,
            gain=float(self.gain),
            axis_z=axis[:, 0].astype(np.float32).tolist(),
            axis_y=axis[:, 1].astype(np.float32).tolist(),
            axis_x=axis[:, 2].astype(np.float32).tolist(),
            threads=threads,
        )
