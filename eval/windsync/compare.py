"""turncount and windsync on the same labelled pairs of PHercParis4.

    python eval/windsync/compare.py ours.npz theirs.npz

ours.npz comes from our_pairs.py, theirs.npz from read_field.py. A pair counts as right if the
difference in whole turns is the labelled one, and silence counts as wrong. The brackets hold 95 %
intervals from drawing whole groups of labels, the same draws for both tools.
"""
from __future__ import annotations

import argparse

import numpy as np

RESAMPLES = 4000


def differences(ours: dict, theirs: dict) -> tuple[np.ndarray, np.ndarray]:
    """windsync's difference in turns for each pair, by its own formula, and its residual."""
    place = {(int(group), *np.round(point, 3)): index
             for index, (group, point) in enumerate(zip(theirs["group"], theirs["place"]))}
    first, second = (np.array([place[(int(group), *np.round(point, 3))]
                               for group, point in zip(ours["group"], ours[side])])
                     for side in ("inner", "outer"))
    if not np.allclose(theirs["turn"][second] - theirs["turn"][first], ours["turns"]):
        raise SystemExit("the two files do not hold the same labels")
    turned = theirs["angle"][second] - theirs["angle"][first]
    turned = np.arctan2(np.sin(turned), np.cos(turned)) / (2 * np.pi)
    smooth = theirs["smooth"][second] - theirs["smooth"][first]
    residual = np.fmax(theirs["residual"][first], theirs["residual"][second])
    return smooth + float(theirs["sense"]) * turned, residual


def ranks(value: np.ndarray) -> np.ndarray:
    """0 for the surest, 1 for the least sure; pairs without a value come last."""
    value = np.where(np.isfinite(value), value, np.inf)
    rank = np.unique(value, return_inverse=True)[1].astype(float)
    return rank / rank.max()


def from_whole(value: np.ndarray) -> np.ndarray:
    return np.abs(value - np.round(value))


class Groups:
    """Shares of pairs, with whole groups drawn again and again."""

    def __init__(self, group: np.ndarray) -> None:
        names, self.index = np.unique(group, return_inverse=True)
        self.draws = np.random.default_rng(0).integers(0, len(names), (RESAMPLES, len(names)))

    def share(self, right: np.ndarray, of: np.ndarray) -> tuple[float, np.ndarray]:
        top = np.bincount(self.index, (right & of).astype(float))
        size = np.bincount(self.index, of.astype(float))
        drawn = top[self.draws].sum(1) / np.maximum(size[self.draws].sum(1), 1e-9)
        return top.sum() / size.sum(), drawn


def text(share: tuple[float, np.ndarray]) -> str:
    low, high = np.percentile(share[1], [2.5, 97.5])
    return f"{100 * share[0]:5.1f} ({100 * low:.1f} to {100 * high:.1f})"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("ours", help="from our_pairs.py")
    parser.add_argument("theirs", help="from read_field.py")
    chosen = parser.parse_args()
    ours, theirs = (dict(np.load(name)) for name in (chosen.ours, chosen.theirs))
    difference, residual = differences(ours, theirs)
    turns, sure = ours["turns"], ours["sure"].astype(bool)
    inside, every = np.isfinite(difference), np.ones(len(turns), bool)
    our_right = np.isfinite(ours["found"]) & (np.abs(ours["found"] - turns) < 0.5)

    def right(value: np.ndarray, within: int = 0) -> np.ndarray:
        return inside & (np.abs(np.round(value) - turns) < within + 0.5)

    by = {"its residual": ranks(residual),
          "closeness to a whole number": ranks(from_whole(difference)),
          "few turns": ranks(np.abs(difference))}
    by["the sum of the three"] = sum(by.values())
    by["the same answer at 3 % other scale"] = (
        (np.round(difference) != np.round(difference / 1.03)) + from_whole(difference))
    near = inside & (np.abs(difference) < 40)
    scale = min(np.arange(0.98, 1.0501, 0.002),
                key=lambda factor: from_whole(difference[near] / factor).mean())
    corrected = right(difference / scale)
    tie = np.random.default_rng(1).random(len(turns))

    groups = Groups(ours["group"])
    print(f"{len(turns)} pairs; turncount is sure of {sure.mean():.1%}; "
          f"windsync covers {inside.mean():.1%}")

    def line(title: str, a: tuple | None, b: tuple) -> None:
        print(f"  {title:58s} turncount {text(a) if a else '-':24s} windsync {text(b)}"
              + (f"   difference {text((a[0] - b[0], a[1] - b[1]))}" if a else ""))

    for title, of in (("pairs of which turncount is sure", sure), ("the other pairs", ~sure),
                      ("all pairs", every)):
        line(title, groups.share(our_right, of), groups.share(right(difference), of))
    # The first four rankings were fixed before the first score. The others came after it.
    after = {name: (value, right(difference)) for name, value in by.items()}
    after[f"closeness to whole after division by {scale:.3f}"] = (
        ranks(from_whole(difference / scale)), corrected)
    for name, (value, correct) in after.items():
        chosen = np.zeros(len(turns), bool)
        chosen[np.lexsort((tie, np.where(inside, value, np.inf)))[:sure.sum()]] = True
        line(f"as many, picked by {name}", None, groups.share(correct, chosen))
    line("all pairs, within one turn",
         groups.share(np.isfinite(ours["found"]) & (np.abs(ours["found"] - turns) < 1.5), every),
         groups.share(right(difference, 1), every))
    line(f"all pairs, windsync divided by {scale:.3f}", groups.share(our_right, every),
         groups.share(corrected, every))
    both = groups.share(np.where(sure, our_right, right(difference)), every)
    print(f"  {'turncount where it is sure, windsync elsewhere':58s} {text(both)}")
    both = groups.share(np.where(sure, our_right, corrected), every)
    print(f"  {'the same with windsync divided by that number':58s} {text(both)}")


if __name__ == "__main__":
    main()
