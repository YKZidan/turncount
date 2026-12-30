"""One spiral fit of a slab with villa's own fitter, on the CPU.

Model, losses, samplers and optimiser are villa's, imported from a checkout and not changed. The
fitter normally reads its inputs from an object store. Here they are handed to it directly from the
files of prepare.py, which spares building a store. Every setting that differs from villa's defaults
is in settings.toml, with the reason.

Nothing that was placed or checked by hand goes into a fit, unless --constraints names such a file or
--patches is given. Without them the fit has tracks, normals and the spacing of turns, and nothing
else.

Writes model.pt (the fitted transform), run.json (options, all settings, commit of villa, time and
memory) and loss.csv into --out.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import resource
import sys
import time
import tomllib
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from slab import Slab, add_villa_options, options, read_collections, use_villa, villa_commit

if TYPE_CHECKING:
    from fit_spiral import FitContext
    from object_store_inputs import FitInputs, TrackInputs

FIELD_VOXEL = 4             # the fields have one voxel for 4 x 4 x 4 of the slab's
SCALED_COUNTS = (           # samples per step that fit_spiral.py scales with the height of a fit
    "sample_count_patches_per_step",
    "sample_count_patches_per_step_for_dt",
    "sample_count_relative_winding_pcls",
    "sample_count_absolute_winding_pcls",
    "sample_count_unattached_pcls_per_step",
    "sample_count_tracks_per_step",
    "sample_count_dense_normal_points",
    "sample_count_fiber_direction_points",
    "sample_count_winding_model_relative_pairs",
    "sample_count_winding_model_density_pairs",
    "sample_count_regularisation_points",
    "sample_count_shell_samples",
)


def changed_settings(chosen: argparse.Namespace, slab: Slab, file: dict) -> dict:
    """What this fit sets differently from villa's defaults: the settings file and the options."""
    changed = dict(file["every_fit"])
    if chosen.constraints:
        changed.update(file["with_constraints"])
    if chosen.patches:
        changed.update(file["with_patches"])
    changed.update(slab.settings)
    changed["z_begin"] = slab.z0
    changed["z_end"] = slab.z1
    changed["optimizer_random_seed"] = chosen.seed
    if chosen.steps:
        changed["optimizer_num_training_steps"] = chosen.steps
    if chosen.spacing:
        changed["dense_spacing_mode"] = chosen.spacing
    if chosen.store:
        changed.update(file["with_store"])
    steps = changed["optimizer_num_training_steps"]
    for name, (step, of_steps) in file["start_after"].items():
        changed[name] = steps * step // of_steps
    return changed


def full_settings(changed: dict) -> dict:
    """All settings of the fitter. Counts that were changed stay as they are, others are scaled."""
    from config import Config
    from spiral_helpers import scale_and_split_counts

    values = Config(changed).as_dict()
    scale_and_split_counts(values, values["z_begin"], values["z_end"], SCALED_COUNTS, world_size=1)
    values.update({name: changed[name] for name in SCALED_COUNTS if name in changed})
    return values


def track_inputs(slab: Slab, threads: int) -> TrackInputs:
    """The tracks of the slab and the places where they cross, as the fitter wants them.

    The crossings are found by villa's own code, once per slab.
    """
    import object_store_inputs
    from tracks import PackedTrackCollection

    with np.load(slab.tracks_file) as data:
        points = data["position"]
        offsets = data["offsets"]
        family = data["family"].astype(np.int8)
    count = len(family)
    number = np.arange(count, dtype=np.uint64)
    if slab.crossings_file.exists():
        with np.load(slab.crossings_file) as data:
            crossings = dict(data)
    else:
        rows = object_store_inputs._CrossingRows(
            family, number, np.ones(count), [("tracks", 0, count)]
        )
        tracks = [points[offsets[i]:offsets[i + 1]] for i in range(count)]
        crossings = object_store_inputs._compute_track_crossings(
            range(count), tracks, rows, threads
        )
        np.savez(slab.crossings_file, **crossings)

    first = offsets[:-1]
    step = np.zeros(len(points))
    step[1:] = np.linalg.norm(np.diff(points, axis=0), axis=1)
    step[first] = 0
    length = np.add.reduceat(step, first)
    chord = np.linalg.norm((points[offsets[1:] - 1] - points[first]).astype(float), axis=1)
    tortuosity = np.full(count, np.inf)
    np.divide(length, chord, out=tortuosity, where=chord > 0)
    collection = PackedTrackCollection(
        points.astype(np.float32), offsets, number, family, length, tortuosity
    )
    return object_store_inputs.TrackInputs(collection, crossings, {})


def constraint_inputs(path: Path | None) -> dict[int, dict]:
    """Constraints as the fitter has them in memory: collections that lie on no patch."""
    if path is None:
        return {}
    from object_store_inputs import RELATIVE_PCL_GROUP, SAME_WINDING_PCL_GROUP

    collections = {}
    for number, line in enumerate(read_collections(path)):
        numbered = np.isfinite(line.turn)
        if numbered.any() and not numbered.all():
            raise ValueError(f"{path}: collection {line.name} has a point without a turn number")
        points = {}
        for i, (position, turn) in enumerate(zip(line.position, line.turn)):
            points[i] = {
                "id": i,
                "collectionId": number,
                "p": position[::-1].tolist(),
                "zyx": position.astype(np.float32),
                "winding_annotation": float(turn),
                "creation_time": 0,
            }
        collections[number] = {
            "id": number,
            "name": line.name,
            "points": points,
            "color": [0, 0, 0],
            "source_file": None,
            # points without any turn numbers are said to lie on one turn
            "sampling_group": RELATIVE_PCL_GROUP if numbered.any() else SAME_WINDING_PCL_GROUP,
            "metadata": {
                "winding_is_absolute": False,
                "input_role": "object_store",
                "resident_collection_id": number,
            },
        }
    return collections


def cut_patches(slab: Slab, folder: Path) -> None:
    """Keeps the patches of eval/download.py that reach into the slab in one file."""
    files = sorted(folder.glob("*.npz"))
    if not files:
        raise SystemExit(f"{folder} has no patches. Run: python eval/download.py patches")
    kept = {}
    for file in files:
        with np.load(file) as data:
            points = data["points"]
        filled = (points > 0).all(-1)
        height = points[..., 0][filled]
        if len(height) and height.max() >= slab.z0 and height.min() < slab.z1:
            points[~filled] = -1            # how the fitter marks an empty place
            kept[file.stem] = points
    np.savez(slab.patches_file, **kept)


def patch_inputs(slab: Slab, folder: Path | None, settings: dict) -> dict:
    """Hand-checked patches as the fitter has them in memory, prepared by its own code."""
    if folder is None:
        return {}
    import torch
    from spiral_helpers import (
        patch_intersects_z_roi, patch_sampling_quad_mask, prepare_patch_for_fit
    )
    from tifxyz import Patch

    if not slab.patches_file.exists():
        cut_patches(slab, folder)
    patches = {}
    with np.load(slab.patches_file) as data:
        for name in data.files:
            points = data[name]
            filled = points[..., 0] >= 0
            corners = filled[:-1, :-1] & filled[1:, :-1] & filled[:-1, 1:] & filled[1:, 1:]
            if not corners.any():
                continue
            spacing = [
                np.median(np.linalg.norm(points[1:, :-1] - points[:-1, :-1], axis=-1)[corners]),
                np.median(np.linalg.norm(points[:-1, 1:] - points[:-1, :-1], axis=-1)[corners]),
            ]
            scale = torch.tensor([1 / float(step) for step in spacing])
            patch = Patch(torch.from_numpy(points), scale, None, None, name, None)
            patch.name = name
            if not patch_intersects_z_roi(patch, slab.z0, slab.z1):
                continue
            if prepare_patch_for_fit(patch, slab.z0, slab.z1, settings["patch_erode_patches"]):
                continue                    # it gives the reason why a patch cannot be used
            patch._sampling_valid_quad_mask_np = patch_sampling_quad_mask(
                patch, slab.z0, slab.z1, settings["patch_loss_z_margin"]
            )
            patches[name] = patch
    print(f"{len(patches)} patches", flush=True)
    return patches


def fit_inputs(slab: Slab, constraints: Path | None, patches: dict, threads: int) -> FitInputs:
    """Everything that the fitter would otherwise take out of an object store."""
    from object_store_inputs import FitInputs
    from tifxyz import load_tifxyz

    class SlabInputs(FitInputs):
        def report(self, max_named: int = 5) -> list[str]:
            """The original one describes the state of the store, which does not exist here."""
            return [f"{len(self.point_collections)} constraints, {len(self.patches)} patches"]

    collections = constraint_inputs(constraints)
    shell = slab.public / "outer_shell"
    return SlabInputs(
        snapshot=None,
        patches=patches,
        point_collections=collections,
        fibers={},
        fiber_links=[],
        counts=Counter(pcls=len(collections)),
        outer_shell=load_tifxyz(str(shell)) if shell.exists() else None,
        tracks=track_inputs(slab, threads),
    )


def fields_source(slab: Slab) -> Path:
    """A file that tells the fitter to use the fields that prepare.py put into its cache."""
    path = slab.folder / "fields.json"
    stores = {"normal_x": "nx", "normal_y": "ny", "gradient_magnitude": "gm"}
    path.write_text(json.dumps({
        "format": "spiral-lasagna-source",
        "version": 1,
        "identity": slab.fields_name,
        "location": "local",
        "group": "4",
        "stores": stores,
    }))
    return path


def make_context(
    slab: Slab, settings: dict, constraints: Path | None, patches: Path | None, out: Path,
    threads: int, store: Path | None = None
) -> FitContext:
    """villa's fitter with all inputs loaded, ready for the first step."""
    from config import FitConfig
    from fit_session import ScrollSpec, SpiralInputPaths
    from fit_spiral import FitContext

    rays = ""
    if settings["dense_spacing_mode"] == "winding_model":
        rays = str(store or slab.public / "winding_inference")
    context = FitContext(
        FitConfig(settings),
        scroll=ScrollSpec(
            slab.scroll, slab.voxel_um, slab.sense, lasagna_scale=FIELD_VOXEL
        ),
        paths=SpiralInputPaths(
            umbilicus=str(slab.public / "umbilicus.json"),
            lasagna=str(fields_source(slab)),
            winding_inference=rays,
        ),
        run_dir=str(out),
        cache_dir=str(slab.root),
        object_store_inputs=fit_inputs(
            slab, constraints, patch_inputs(slab, patches, settings), threads
        ),
    )
    context.load_host_inputs()
    context.resolve_output_path()
    context.build_device_state()
    return context


def run_steps(context: FitContext, steps: int, loss_file: Path) -> None:
    """The fit itself. Writes every loss of every step, and prints one step in a hundred."""
    begin = time.time()
    with loss_file.open("w", newline="") as file:
        table = csv.writer(file)
        for step in range(steps):
            loss, parts, *_ = context.step(step)
            if step == 0:
                table.writerow(["step", "loss", *parts])
            table.writerow([step, float(loss), *(float(part) for part in parts.values())])
            if step % 100 == 0 or step == steps - 1:
                file.flush()
                seconds = (time.time() - begin) / (step + 1)
                print(f"step {step}: loss {float(loss):.1f}, {seconds:.2f} s per step", flush=True)


def peak_memory_gb() -> float:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / (1e9 if sys.platform == "darwin" else 1e6)


def already_done(out: Path, changed: dict, constraints: Path | None, store: Path | None) -> bool:
    """Is this fit finished? Refuses a folder that holds another one."""
    if not (out / "model.pt").exists():
        return False
    old = json.loads((out / "run.json").read_text())
    new = {
        "changed": changed,
        "constraints": constraints and str(constraints),
        "store": store and str(store),
        "steps_done": changed["optimizer_num_training_steps"],
    }
    if any(old.get(name) != value for name, value in new.items()):
        raise ValueError(f"{out} holds a fit with other settings. Delete it or give another --out")
    return True


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--slab", type=int, default=15200, help="first slice (default: 15200)")
    parser.add_argument("--inputs", type=Path,
                        help="folder with all inputs of a slab of another scroll")
    parser.add_argument("--constraints", type=Path, help="VC3D point collections, all in the slab")
    parser.add_argument("--patches", type=Path,
                        help="folder of hand-checked patches, from eval/download.py patches")
    parser.add_argument("--out", type=Path, required=True, help="folder for the result")
    parser.add_argument("--spacing", choices=("grad_mag", "winding_model"),
                        help="where the spacing of turns comes from (default: settings file)")
    parser.add_argument("--store", type=Path,
                        help="folder of a winding store, the challenge's or one from `turncount "
                             "store`. The spacing and the count of turns come from it")
    parser.add_argument("--steps", type=int, help="length of the fit (default: settings file)")
    parser.add_argument("--stop", type=int,
                        help="end after so many steps, to try things out; nothing else changes")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--settings", type=Path, default=Path(__file__).with_name("settings.toml"))
    add_villa_options(parser)
    chosen = parser.parse_args()
    slab = Slab.from_folder(chosen.inputs) if chosen.inputs else Slab(chosen.work, chosen.slab)
    file = tomllib.loads(chosen.settings.read_text())
    changed = changed_settings(chosen, slab, file)
    if already_done(chosen.out, changed, chosen.constraints, chosen.store):
        print(f"{chosen.out} is finished already")
        return

    begin = time.time()
    commit = villa_commit(chosen.villa)
    chosen.out.mkdir(parents=True, exist_ok=True)
    os.environ.update(file["environment"])
    use_villa(chosen.villa, chosen.threads)
    import torch

    settings = full_settings(changed)
    context = make_context(
        slab, settings, chosen.constraints, chosen.patches, chosen.out, chosen.threads,
        chosen.store
    )
    steps = chosen.stop or settings["optimizer_num_training_steps"]
    run_steps(context, steps, chosen.out / "loss.csv")
    final = dict(context.config.items())
    (chosen.out / "run.json").write_text(json.dumps({
        "slab": slab.z0,
        "constraints": chosen.constraints and str(chosen.constraints),
        "patches": chosen.patches and str(chosen.patches),
        "store": chosen.store and str(chosen.store),
        "changed": changed,
        "steps_done": steps,
        "villa": commit,
        "threads": chosen.threads,
        "minutes": round((time.time() - begin) / 60, 1),
        "peak_memory_gb": round(peak_memory_gb(), 1),
        "settings": final,
    }, indent=1, default=str))
    torch.save({
        "state": context.spiral_and_transform.state_dict(),
        "config": final,
        "z": [slab.z0, slab.z1],
        "sense": slab.sense,
        "umb": context.umbilicus_zyx,
    }, chosen.out / "model.pt")
    print(f"{chosen.out}: {steps} steps in {(time.time() - begin) / 60:.0f} minutes")


if __name__ == "__main__":
    main()
