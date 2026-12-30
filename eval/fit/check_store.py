"""Does the fitter use a store and its outer shell? Asks villa's own code, without a fit.

    PYTHON eval/fit/check_store.py FOLDER --z0 9000 --z1 9400

FOLDER holds winding_inference/, umbilicus.json, outer_shell/ and store_settings.json, as
`turncount store` writes them. PYTHON is the one of villa's spiral-fitting (see README.md here). It
loads the store and the shell as the fitter does, draws pairs of crossings and says how many of them
the fitter would count: those with both ends inside the shell where the shell is sure enough.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--z0", type=int, required=True)
    parser.add_argument("--z1", type=int, required=True)
    parser.add_argument("--villa", type=Path, default=Path("work/villa"))
    parser.add_argument("--pairs", type=int, default=20000)
    options = parser.parse_args()
    sys.path.insert(0, str(options.villa / "spiral-fitting"))
    import torch
    from config import Config
    from fit_spiral import ShellPolarMap
    from tifxyz import load_tifxyz
    from winding_supervision import load_winding_inference_store

    points = json.loads((options.folder / "umbilicus.json").read_text())["control_points"]
    axis = np.array(sorted((p["z"], p["y"], p["x"]) for p in points), float)

    def centre(z):
        z = np.asarray(z)
        return np.stack([np.interp(z, axis[:, 0], axis[:, i]) for i in (1, 2)], -1)

    config = Config().as_dict()
    default = config["shell_min_confidence"]
    config.update(json.loads((options.folder / "store_settings.json").read_text()))
    store = load_winding_inference_store(
        options.folder / "winding_inference", "cpu", z_range=(options.z0, options.z1),
        z_to_umbilicus_yx=centre)
    shell = load_tifxyz(str(options.folder / "outer_shell"))
    margin = config["model_flow_bounds_z_margin"]
    envelope = ShellPolarMap(
        shell, centre, options.z0 - margin, options.z1 + margin, config["shell_num_theta_bins"],
        "cpu", config=config)
    low, high = config["winding_model_relative_pair_delta"]
    pairs = store.sample_relative(
        options.pairs, low, high, generator=torch.Generator().manual_seed(1))["points"]
    for name, least in (("with store_settings.json", config["shell_min_confidence"]),
                        ("with the fitter's default confidence", default)):
        envelope._config = {**config, "shell_min_confidence": least}
        limit, radius, _, sure = envelope.lookup(pairs)
        used = (sure & (radius <= limit)).all(-1).float().mean().item()
        print(f"{name} ({least}): the fitter counts {used:.1%} of {len(pairs)} pairs")


if __name__ == "__main__":
    main()
