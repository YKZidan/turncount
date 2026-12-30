"""The whole test for one slab: get the inputs, fit without and with turncount's lines, score.

    python eval/fit/compare.py --slab 15200

makes two fits that differ in nothing but the constraints and the three settings that go with them
(see README.md), and prints one table and one of paired differences. More fits:

    --seeds 1 2                  everything again with another seed, scored apart
    --controls count labels fibers      also fits with these constraints of prepare.py
    --controls rays              also a plain fit with the published winding inference
    --controls inference         also a fit with the published winding inference as lines, under the
                                 same loss and weight as turncount's
    --all-get rays patches       every fit also gets the winding inference and the hand-checked
                                 patches (first: python eval/download.py patches)
    --steps 8000                 longer fits

Finished parts are kept, so an interrupted test goes on with the same command.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from slab import Slab, add_villa_options, options

HERE = Path(__file__).resolve().parent


def call(script: str, *arguments: object) -> None:
    """Runs one of the other scripts and stops if it fails."""
    print(f"\n==== {script} ====", flush=True)
    done = subprocess.run([sys.executable, HERE / script, *map(str, arguments)])
    if done.returncode:
        sys.exit(f"{script} failed")


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--slab", type=int, default=15200, help="first slice (default: 15200)")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1])
    parser.add_argument("--controls", nargs="+", default=[],
                        choices=("count", "labels", "fibers", "inference", "rays"))
    parser.add_argument("--all-get", nargs="+", default=[], choices=("rays", "patches"),
                        help="what every fit gets besides tracks, normals and density")
    parser.add_argument("--patches", type=Path, default=Path("truth/patches"),
                        help="folder of eval/download.py patches (default: truth/patches)")
    parser.add_argument("--steps", type=int, help="length of a fit (default: settings.toml)")
    parser.add_argument("--run-z0", type=int, help="--z0 of the run of turncount (default: slab)")
    parser.add_argument("--run-z1", type=int, help="--z1 of the run of turncount")
    add_villa_options(parser)
    chosen = parser.parse_args()
    slab = Slab(chosen.work, chosen.slab)
    place = ["--work", chosen.work, "--slab", chosen.slab]
    villa = ["--villa", chosen.villa, "--threads", chosen.threads]
    kinds = ["lines", *chosen.controls]

    run = []
    for name in ("run_z0", "run_z1"):
        value = getattr(chosen, name)
        if value is not None:
            run += ["--" + name.replace("_", "-"), value]
    if "rays" in [*kinds, *chosen.all_get]:
        run.append("--rays")
    made = [kind for kind in kinds if kind != "rays"]
    call("prepare.py", *place, *run, "--constraints", *made)

    ending = "".join(f"-{name}" for name in sorted(chosen.all_get))
    ending += f"-{chosen.steps}steps" if chosen.steps else ""
    for seed in chosen.seeds:
        fits = []
        for kind in ("plain", *kinds):
            out = slab.folder / "fits" / f"{kind}-seed{seed}{ending}"
            more = ["--constraints", slab.constraints_file(kind)] if kind in made else []
            more += ["--spacing", "winding_model"] if "rays" in [kind, *chosen.all_get] else []
            more += ["--patches", chosen.patches] if "patches" in chosen.all_get else []
            more += ["--steps", chosen.steps] if chosen.steps else []
            call("fit.py", *place, *villa, "--seed", seed, "--out", out, *more)
            fits.append(out)
        call("score.py", "--work", chosen.work, *villa, *fits)
        if "labels" in kinds:
            print("Only on the groups of labels that the fit with labels has not seen:")
            call("score.py", "--work", chosen.work, *villa, "--only", slab.held_out_file, *fits)


if __name__ == "__main__":
    main()
