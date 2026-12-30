"""The fair test: a fit with turncount's store and lines against a fit without any turn count.

    fair_test.py --out work/fit/fair --fits lines=STORE,constraints_lines.json
    fair_test.py --out work/fit/fair --fits heavy=@600 store=STORE@600
    fair_test.py --out work/fit/patches --patches work/patches --fits light=STORE heavy=STORE@600

Every slab is fitted without a count (`plain`, with the settings of baseline.toml, whose density is
corrected in its favour) and once per entry of --fits, which names a store, after a comma a file of
lines in the folder of the slab, and after an @ the weight of the spacing of turns
(loss_weight_dense_spacing, default 12). Without a store the entry is the plain fit with that
weight.
With --patches every fit gets hand-checked patches in place of tracks (settings_patches.toml). Then
there is no plain fit, and every entry needs a store. Needs prepare.py --rays for each slab. Every
fit is made once and kept as OUT/NAME_SLAB_SEED, so an interrupted run goes on where it stopped. 28
fits of 40 minutes take some 19 hours on two cores. Those with patches take twice as long.

Seeds are averaged first. The brackets hold 95 % intervals from drawing whole slabs, and then groups
of labels (or fibers) within them, because the slabs differ much. The second table corrects every
fit with one number for the spacing of its turns, chosen on the other slabs.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
import score
from slab import add_villa_options, options, use_villa

RESAMPLES = 10000
SCALES = np.arange(0.7, 1.3, 0.01)
COLUMNS = ("group mean", "pairs right", "neighbours", "fibers")

Table = dict[str, tuple[np.ndarray, np.ndarray]]    # per column: right and counted, by group


class Source(NamedTuple):
    """What one kind of fit gets."""
    store: str = ""
    lines: str = ""     # a file in the folder of the slab
    weight: float | None = None


def read_source(text: str) -> Source:
    """Reads [STORE][,LINES][@WEIGHT]."""
    parts = re.fullmatch(r"([^,@]*)(?:,([^,@]+))?(?:@([0-9.]+))?", text)
    if not parts:
        raise ValueError(f"{text!r} is not [STORE][,LINES][@WEIGHT]")
    store, lines, weight = parts.groups()
    if lines and not store:
        raise ValueError(f"{text!r} has lines without a store")
    if not store and weight is None:
        raise ValueError("a fit without a store or a weight is the plain fit, which is always made")
    return Source(store, lines or "", None if weight is None else float(weight))


def changed_text(settings: str, name: str, value: float) -> str:
    """The text of a settings file with another number for one setting of every fit."""
    head, start, rest = settings.partition("[every_fit]\n")
    if not start:
        raise ValueError("the settings have no section [every_fit]")
    old = re.compile(rf"^{name} = .*\n", re.MULTILINE)
    return head + start + f"{name} = {value}\n" + old.sub("", rest)


def fit(folder: Path, slab: int, seed: int, source: Source, chosen) -> None:
    """Makes one fit. fit.py leaves a finished one alone, and stops if its settings were others."""
    here = Path(__file__).parent
    file = "settings.toml" if source.store else "baseline.toml"
    text = (here / ("settings_patches.toml" if chosen.patches else file)).read_text()
    if source.weight is not None:
        text = changed_text(text, "loss_weight_dense_spacing", source.weight)
    if chosen.density_factor is not None and not source.store:
        text = changed_text(text, "dense_grad_mag_factor", chosen.density_factor)
    settings = Path(f"{folder}.toml")
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(text)
    command = [sys.executable, str(here / "fit.py"), "--out", str(folder), "--slab", str(slab)]
    command += ["--seed", str(seed), "--work", str(chosen.work), "--villa", str(chosen.villa)]
    command += ["--threads", str(chosen.threads), "--settings", str(settings)]
    if source.store:
        command += ["--store", source.store]
    if chosen.patches:
        command += ["--patches", str(chosen.patches)]
    if source.lines:
        command += ["--constraints", f"{chosen.work}/fit/z{slab:05d}/{source.lines}"]
    subprocess.run(command, check=True)


def table(truth: dict, windings: list, scale: float = 1.0) -> Table:
    """The scores of one slab, averaged over the seeds."""
    seeds = [score.measure(truth, one, scale) for one in windings]
    return {
        name: (
            np.mean([np.asarray(seed[name].right, float) for seed in seeds], 0),
            np.asarray(seeds[0][name].counted, float),
        )
        for name in COLUMNS
    }


def draw(sizes: list[int]) -> list[np.ndarray]:
    """Draws of slabs, and of groups within every drawn slab."""
    rng = np.random.default_rng(0)
    first = np.r_[0, np.cumsum(sizes)]
    return [
        np.concatenate([
            first[slab] + rng.integers(0, sizes[slab], sizes[slab])
            for slab in rng.integers(0, len(sizes), len(sizes))
        ])
        for _ in range(RESAMPLES)
    ]


def print_table(title: str, scores: dict[tuple[str, int], Table], slabs: list[int]) -> None:
    print(f"\n{title}")
    names = list(dict.fromkeys(name for name, _ in scores))
    for column in COLUMNS:
        parts = {name: [scores[name, slab][column] for slab in slabs] for name in names}
        right = {name: np.concatenate([part[0] for part in parts[name]]) for name in names}
        counted = np.concatenate([part[1] for part in parts[names[0]]])
        draws = draw([len(part[0]) for part in parts[names[0]]])
        share = {name: 100 * right[name].sum() / counted.sum() for name in names}
        drawn = {
            name: np.array([100 * right[name][i].sum() / counted[i].sum() for i in draws])
            for name in names
        }
        print(f"  {column} ({len(counted)}): "
              + ", ".join(f"{name} {share[name]:.1f} %" for name in names))
        for k, second in enumerate(names):
            for one in names[k + 1:]:
                low, high = np.percentile(drawn[one] - drawn[second], [2.5, 97.5])
                by_slab = " ".join(
                    f"{100 * (a[0].sum() / a[1].sum() - b[0].sum() / b[1].sum()):+.1f}"
                    for a, b in zip(parts[one], parts[second])
                )
                print(f"    {one} minus {second}: {share[one] - share[second]:+.1f} "
                      f"({low:+.1f} to {high:+.1f}), by slab {by_slab}")


def corrected(truth: dict, windings: dict, slabs: list[int]) -> dict[tuple[str, int], Table]:
    """All scores with one number per fit for the spacing, the best one on the other slabs."""
    result = {}
    for name in dict.fromkeys(name for name, _ in windings):
        means = {
            slab: np.array([
                np.mean([score.measure(truth[slab], one, scale)["group mean"].right
                         for one in windings[name, slab]], 0)
                for scale in SCALES
            ])
            for slab in slabs
        }
        for slab in slabs:
            others = np.concatenate([means[other] for other in slabs if other != slab], 1)
            scale = SCALES[others.mean(1).argmax()]
            result[name, slab] = table(truth[slab], windings[name, slab], scale)
    return result


def main() -> None:
    parser = options(__doc__)
    add_villa_options(parser)
    parser.add_argument("--slabs", type=int, nargs="+",
                        default=[10000, 11600, 12000, 12800, 13600, 14400, 15200])
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--fits", nargs="+", required=True, metavar="NAME=[STORE][,LINES][@WEIGHT]")
    parser.add_argument("--out", type=Path, required=True, help="folder for all fits")
    parser.add_argument("--density-factor", type=float,
                        help="dense_grad_mag_factor of the fits without a store "
                             "(default: that of baseline.toml)")
    parser.add_argument("--patches", type=Path,
                        help="folder of hand-checked patches, from eval/download.py patches")
    chosen = parser.parse_args()
    if len(chosen.slabs) < 2:
        parser.error("the correction is learned on other slabs, so give at least two")
    fits = {} if chosen.patches else {"plain": Source()}
    for entry in chosen.fits:
        name, _, text = entry.partition("=")
        if not name or name in fits:
            parser.error(f"{entry!r} needs a name of its own")
        try:
            fits[name] = read_source(text)
        except ValueError as error:
            parser.error(str(error))
        if chosen.patches and not fits[name].store:
            parser.error(f"{entry!r}: with --patches every fit needs a store")

    def folder(name: str, slab: int, seed: int) -> Path:
        return chosen.out / f"{name}_{slab}_{seed}"

    for seed in chosen.seeds:
        for slab in chosen.slabs:
            for name, source in fits.items():
                fit(folder(name, slab, seed), slab, seed, source, chosen)

    use_villa(chosen.villa, chosen.threads)
    truth = {}
    windings = {}
    for slab in chosen.slabs:
        place = score.slab_of([folder(next(iter(fits)), slab, chosen.seeds[0])], chosen.work, None)
        truth[slab] = score.read_truth(place, None, "relative_windings.json")
        for name in fits:
            windings[name, slab] = [
                score.windings_in_fit(folder(name, slab, seed), truth[slab])
                for seed in chosen.seeds
            ]
    scores = {key: table(truth[key[1]], value) for key, value in windings.items()}
    print_table("As they are", scores, chosen.slabs)
    print_table("After one correction of the spacing, learned on the other slabs",
                corrected(truth, windings, chosen.slabs), chosen.slabs)


if __name__ == "__main__":
    main()
