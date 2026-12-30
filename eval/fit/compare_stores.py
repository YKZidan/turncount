"""Fits several slabs of PHercParis4 with different stores for the spacing, and scores them.

Needs a finished run of turncount over the whole scroll and, for each slab, the files of
prepare.py --rays. Every fit is made once and kept as OUT/STORE_SLAB_SEED, so an interrupted run
goes on where it stopped. With 30 fits of 35 minutes on two cores this takes some 18 hours.

Prints the mean over groups of labels, all pairs, neighbours and fibers for all slabs together, then
for each slab. A share is first averaged over the seeds. The brackets hold 95 % intervals from
drawing whole groups (or fibers), the same draws for both fits of a difference.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import score
from slab import add_villa_options, options, use_villa

RESAMPLES = 10000
COLUMNS = ("group mean", "pairs right", "neighbours", "fibers")

Shares = dict[str, np.ndarray]      # per column: one row per group, right and counted


def fit(folder: Path, slab: int, seed: int, store: Path | None, chosen) -> None:
    """Makes one fit, unless it is there. Refuses a folder with a fit from another store."""
    if (folder / "model.pt").exists():
        old = json.loads((folder / "run.json").read_text()).get("store")
        if old != (store and str(store)):
            raise SystemExit(f"{folder} holds a fit with the store {old}, not {store}")
        return
    command = [sys.executable, str(Path(__file__).with_name("fit.py")), "--out", str(folder)]
    command += ["--slab", str(slab), "--seed", str(seed), "--work", str(chosen.work)]
    command += ["--villa", str(chosen.villa), "--threads", str(chosen.threads)]
    if store:
        command += ["--store", str(store)]
    subprocess.run(command, check=True)


def shares(folders: list[Path], truth: dict) -> Shares:
    """The fits of one slab with one store, averaged over their seeds."""
    measured = [score.measure(truth, score.windings_in_fit(folder, truth)) for folder in folders]
    return {
        name: np.column_stack([
            np.mean([fit[name].right for fit in measured], 0), measured[0][name].counted
        ]).astype(float)
        for name in COLUMNS
    }


def print_scores(title: str, by_store: dict[str, Shares]) -> None:
    """One line per column: every store, then the difference of every two."""
    print(f"\n{title}")
    names = list(by_store)
    for column in COLUMNS:
        table = {name: by_store[name][column] for name in names}
        groups = len(table[names[0]])
        draws = np.random.default_rng(0).integers(0, groups, (RESAMPLES, groups))
        value = {name: rows[:, 0].sum() / rows[:, 1].sum() for name, rows in table.items()}
        drawn = {name: rows[draws, 0].sum(1) / rows[draws, 1].sum(1)
                 for name, rows in table.items()}
        print(f"  {column} ({groups} groups)")
        print("    " + ", ".join(f"{name} {value[name]:.1%}" for name in names))
        for k, second in enumerate(names):
            for first in names[k + 1:]:
                low, high = 100 * np.percentile(drawn[first] - drawn[second], [2.5, 97.5])
                change = 100 * (value[first] - value[second])
                print(f"    {first} minus {second}: {change:+.1f} ({low:+.1f} to {high:+.1f})")


def main() -> None:
    parser = options(__doc__)
    add_villa_options(parser)
    parser.add_argument("--slabs", type=int, nargs="+", default=[10000, 12800, 13600, 14400, 15200])
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--stores", nargs="+", default=[], metavar="NAME=FOLDER",
                        help="stores to compare, besides 'none', which uses the density")
    parser.add_argument("--out", type=Path, required=True, help="folder for all fits")
    chosen = parser.parse_args()
    stores = {"none": None}
    for entry in chosen.stores:
        name, folder = entry.split("=", 1)
        stores[name] = Path(folder)
    for path in stores.values():
        if path and not path.is_dir():
            parser.error(f"there is no folder {path}")

    def folder(name: str, slab: int, seed: int) -> Path:
        return chosen.out / f"{name}_{slab}_{seed}"

    for seed in chosen.seeds:
        for slab in chosen.slabs:
            for name, store in stores.items():
                fit(folder(name, slab, seed), slab, seed, store, chosen)

    use_villa(chosen.villa, chosen.threads)
    by_slab = {}
    for slab in chosen.slabs:
        some = [folder("none", slab, seed) for seed in chosen.seeds]
        place = score.slab_of(some, chosen.work, None)
        truth = score.read_truth(place, None, "relative_windings.json")
        by_slab[slab] = {
            name: shares([folder(name, slab, seed) for seed in chosen.seeds], truth)
            for name in stores
        }
    print_scores("All slabs", {
        name: {c: np.concatenate([by_slab[z][name][c] for z in chosen.slabs]) for c in COLUMNS}
        for name in stores
    })
    for slab in chosen.slabs:
        print_scores(f"Slices {slab} to {slab + 400}", by_slab[slab])


if __name__ == "__main__":
    main()
