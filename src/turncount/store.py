"""Step `store`: turn numbers as a winding inference store, the fitter's default input.

villa's spiral fitter takes the spacing of turns from a store of rays. A ray is a straight line
through the scroll with the places where it crosses a sheet, numbered one after another. The
challenge makes such stores with neural networks. This step writes one from turncount's numbers.

Rays start at nodes spread evenly over the scroll and run along the normal of their sheet, as in the
challenge's own store. Only crossings whose distance in turns from the start is the same in all
solutions are kept. Where a sheet is missing or not sure, the numbers jump by more than one.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from turncount import settings
from turncount.job import Job, save_json
from turncount.join import JoinedWindow, NodeSet, joined_windows
from turncount.scroll import angles, wrap
from turncount.shell import write_shell

NAMES = ("ray_origin_zyx", "ray_step_zyx", "seed_winding", "crossing_t", "crossing_level",
         "crossing_offsets")


def digest(value: object) -> str:
    """The fingerprint that villa's loader checks (winding_supervision.py)."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


def choose_seeds(nodes: NodeSet, use: np.ndarray) -> np.ndarray:
    """The best node in every cube of space."""
    index = np.flatnonzero(use)
    if not len(index):
        return index
    cube = np.floor(nodes.position[index] / settings.RAY_SPACING).astype(int)
    order = np.lexsort((nodes.against[index], *cube.T))
    cube = cube[order]
    first = np.r_[True, (np.diff(cube, axis=0) != 0).any(1)]
    return index[order[first]]


def rays_of_window(
    nodes: NodeSet, answers: np.ndarray, axis: np.ndarray, sense: int, z0: int, z1: int
) -> list[tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]]:
    """Origin, direction, places and numbers of the crossings of every ray that starts in z0..z1."""
    clean = nodes.against < settings.CHAIN_MAX_AGAINST
    angle = angles(nodes.position, axis)
    outwards = nodes.position - np.stack(
        [nodes.position[:, 0], *(np.interp(nodes.position[:, 0], axis[:, 0], axis[:, i])
                                 for i in (1, 2))], 1)
    inside = (nodes.position[:, 0] >= z0) & (nodes.position[:, 0] < z1)
    # a ray whose normal hardly points outwards would not say in which direction turns grow
    steep = (nodes.normal * outwards).sum(1) >= (
        settings.RAY_MIN_OUTWARDS * np.linalg.norm(outwards, axis=1))
    seeds = choose_seeds(nodes, clean & inside & steep)
    kept = np.flatnonzero(clean)
    tree = cKDTree(nodes.position[kept])
    rays = []
    along = np.arange(-settings.RAY_LENGTH, settings.RAY_LENGTH + 1, settings.RAY_REACH)
    reach = np.hypot(settings.RAY_REACH, settings.RAY_REACH / 2)
    for seed in seeds:
        origin, direction = nodes.position[seed], nodes.normal[seed]
        near = tree.query_ball_point(origin + along[:, None] * direction, reach)
        node = kept[np.unique(np.concatenate([np.asarray(n, int) for n in near]))]
        offset = nodes.position[node] - origin
        facing = nodes.normal[node] @ direction
        side = np.linalg.norm(offset - (offset @ direction)[:, None] * direction, axis=1)
        fits = (side < settings.RAY_REACH) & (facing > settings.RAY_MIN_FACING)
        fits &= (answers[:, node] == answers[:, seed][:, None]).all(0)
        node, offset, facing, side = node[fits], offset[fits], facing[fits], side[fits]
        # where the ray meets that sheet
        place = (offset * nodes.normal[node]).sum(1) / facing
        level = np.rint(
            nodes.winding[node] - nodes.winding[seed] - sense * wrap(angle[node] - angle[seed])
        ).astype(int)
        order = np.lexsort((side, level))
        order = order[np.r_[True, np.diff(level[order]) > 0]]   # the closest node of every turn
        place, level = place[order], level[order]
        order = np.argsort(place, kind="stable")
        if len(order) < 2 or (np.diff(level[order]) <= 0).any():
            continue                    # numbers that don't grow outwards contradict each other
        rays.append((origin, direction, place[order], level[order]))
    return rays


def write_store(folder: Path, rays: list, facts: dict) -> None:
    """Writes rays with their crossings as a store."""
    size = np.array([len(place) for _, _, place, _ in rays], int)
    write_arrays(folder, {
        "ray_origin_zyx": np.array([r[0] for r in rays], np.float32).reshape(-1, 3),
        "ray_step_zyx": np.array([r[1] for r in rays], np.float32).reshape(-1, 3),
        "seed_winding": np.zeros(len(rays), np.int16),
        "crossing_t": np.concatenate([r[2] for r in rays] or [[]]).astype(np.float32),
        "crossing_level": np.concatenate([r[3] for r in rays] or [[]]).astype(np.int16),
        "crossing_offsets": np.r_[0, np.cumsum(size)].astype(np.int64),
    }, {"artifact_type": "winding_inference_crossings", "format_version": 1,
        "coordinate_order": "zyx", **facts})


def write_arrays(folder: Path, arrays: dict[str, np.ndarray], facts: dict) -> None:
    """Writes the arrays and the manifest that villa's WindingInferenceStore reads."""
    shard = folder / "shard_0"
    shard.mkdir(parents=True, exist_ok=True)
    described = {}
    for name in NAMES:
        file = shard / f"{name}.npy"
        np.save(file, arrays[name])
        described[name] = {
            "file": file.name, "shape": list(arrays[name].shape),
            "dtype": arrays[name].dtype.str, "bytes": int(arrays[name].nbytes),
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        }
    manifest = {
        **facts, "num_rays": len(arrays["seed_winding"]),
        "num_crossings": len(arrays["crossing_t"]),
        "shards": [{"name": "shard_0", "arrays": described}],
    }
    manifest["fingerprint"] = digest(manifest)
    save_json(folder / "manifest.json", manifest, indent=1)


def window_rays(job: Job, start: int, window: JoinedWindow) -> list:
    with np.load(job.evidence_file(start)) as data:
        axis = data["axis"]
    with np.load(window.path) as data:
        main = window.main[data["cluster"]]
    nodes, answers = window.nodes(), window.other_answers()[:, main]
    return rays_of_window(nodes, answers, axis, job.sense, start, start + settings.WINDOW)


def write_umbilicus(path: Path, axis: np.ndarray) -> None:
    """The centre line of the scroll as the challenge's tools read it."""
    points = [{"x": x, "y": y, "z": z, "score": 100} for z, y, x in np.round(axis, 2).tolist()]
    save_json(path, {"control_points": points}, indent=1)


def write_winding_store(job: Job, coordinates: dict | None) -> None:
    with np.load(job.evidence_file(job.starts[0])) as data:
        write_umbilicus(job.folder / "umbilicus.json", data["axis"])
    save_json(job.folder / "store_settings.json", settings.STORE_SETTINGS)
    folder = job.folder / "winding_inference"
    if not (folder / "manifest.json").exists():
        rays = []
        for start, window in joined_windows(job.refined, job).items():
            rays += window_rays(job, start, window)
        write_store(folder, rays, {
            "source": "turncount", "scroll": job.scroll, "coordinates": coordinates,
        })
        crossings = sum(len(ray[2]) for ray in rays)
        print(f"{job.scroll}: {len(rays)} rays with {crossings} crossings written to {folder}",
              flush=True)
    around = job.folder / "outer_shell"
    if not around.exists():
        write_shell(folder, job.folder / "umbilicus.json", around)
        print(f"{job.scroll}: outer shell written to {around}", flush=True)
