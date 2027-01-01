"""Scores finished fits of one slab on what people have placed and traced by hand.

Give the folders of the fits, the plain one first: all others are compared with it. Every label
gets its winding in the fit, that is its radius in the fitted spiral in units of the width of a
turn, and only differences within one group of labels are looked at. Columns:

  pairs right      pairs of labels of one group with different numbers whose difference in the fit
                   is off by less than half a turn. All pairs count alike, so the few long groups,
                   which have most pairs, decide this number
  group mean       the same share in every group, then the mean of the groups
  neighbours       like the first, but only consecutive labels of a group. They are one turn apart,
                   but for a few places where a label is missing in between
  median error     of the difference of a pair, in turns
  fibers           points of traced fibers less than half a turn from the median of their fiber
  same turn        the same for lines of points that people have marked as lying on one turn

The brackets hold 95 % intervals from drawing whole groups of labels (or whole fibers) with
replacement, because the pairs of one group share their labels and their mistakes.

The second row is the plain fit with all windings multiplied by one number, the one with which most
pairs are right. It is chosen on the labels themselves, so for the pairs it is an upper bound: this
much, and no more, could be won by correcting nothing but the mean spacing of turns. A number below
one also makes every fiber look flatter, so compare the fibers of a fit with this row, too.

The second table has the differences between fits, in percentage points or turns. Both fits get the
same draws of groups for its intervals. With the 20 groups of a slab they are rough.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from slab import (
    Line, Slab, add_villa_options, fibers, numbered_labels, options, same_turn_labels, use_villa
)

RESAMPLES = 2000            # draws of whole groups for an interval
SCALES = np.arange(0.7, 1.3, 0.005)     # tried as the one number for the spacing of turns
POINTS_AT_ONCE = 65536
COLUMNS = ("pairs right", "group mean", "neighbours", "median error", "fibers", "same turn")

Windings = dict[str, list[np.ndarray]]      # "labels", "fibers", "same turn": one array per line


@dataclass(frozen=True)
class Share:
    """How many of the counted things are right, per group."""

    right: np.ndarray
    counted: np.ndarray

    def values(self, draws: np.ndarray) -> np.ndarray:
        """The share right in every draw of groups."""
        return self.right[draws].sum(1) / self.counted[draws].sum(1)


@dataclass(frozen=True)
class Median:
    """Errors per group."""

    errors: list[np.ndarray]

    def values(self, draws: np.ndarray) -> np.ndarray:
        return np.array([np.median(np.concatenate([self.errors[i] for i in d])) for d in draws])


def read_truth(slab: Slab, only: Path | None, file: str) -> dict[str, list[Line]]:
    """Labels, fibers and same-turn points of a slab, or only the groups of labels in a file."""
    labels = [line for line in numbered_labels(slab, file) if np.ptp(line.turn) > 0]
    if only:
        names = set(json.loads(only.read_text()))
        labels = [line for line in labels if line.name in names]
    return {"labels": labels, "fibers": fibers(slab), "same turn": same_turn_labels(slab)}


def load_spiral(folder: Path):
    """The fitted transform of villa: the object, the way from the scan to it, the width of a turn."""
    import torch
    from transforms import SpiralAndTransform

    model = torch.load(folder / "model.pt", weights_only=True)
    config = model["config"]
    low, high = model["z"]
    margin = config["model_flow_bounds_z_margin"]
    radius = config["model_flow_bounds_radius"]
    spiral = SpiralAndTransform(
        flow_integration_steps=config["model_num_flow_integration_steps"],
        flow_integration_solver="rk4",
        umbilicus_zyx=model["umb"],
        flow_min_corner_zyx=torch.tensor([low - margin, -radius, -radius]),
        flow_max_corner_zyx=torch.tensor([high + margin, radius, radius]),
        config=config,
        spiral_outward_sense=model.get("sense", "CW"),
    )
    spiral.load_state_dict(model["state"])
    spiral.requires_grad_(False)
    return spiral, spiral.get_slice_to_spiral_transform(), spiral.get_dr_per_winding()


def windings_in_fit(folder: Path, truth: dict[str, list[Line]]) -> Windings:
    """Winding of every point in a fit: its radius there divided by the width of a turn.

    Turns are cut at angle zero. Where a line passes that angle, villa's own function takes the jump
    out. It needs consecutive points to be less than half a turn apart.
    """
    import torch
    from sample_spiral import get_theta_and_radii, unwrap_shifted_radii

    _, to_spiral, width = load_spiral(folder)

    windings = {}
    for kind, lines in truth.items():
        windings[kind] = []
        if not lines:
            continue
        points = torch.as_tensor(np.concatenate([line.position for line in lines]),
                                 dtype=torch.float32)
        moved = torch.cat([to_spiral(part) for part in points.split(POINTS_AT_ONCE)])
        angle, _, radii = get_theta_and_radii(moved[:, 1:], width)
        sizes = [len(line.turn) for line in lines]
        for theta, shifted in zip(angle.split(sizes), radii.split(sizes)):
            unwrapped, _ = unwrap_shifted_radii(theta, shifted, width)
            windings[kind].append((unwrapped / width).numpy().astype(float))
    return windings


def pair_errors(turn: np.ndarray, winding: np.ndarray) -> np.ndarray:
    """Errors of all pairs of a group with different turn numbers, in turns."""
    a, b = np.triu_indices(len(turn), 1)
    wanted = turn[b] - turn[a]
    return np.abs((winding[b] - winding[a]) - wanted)[wanted != 0]


def neighbours_right(turn: np.ndarray, winding: np.ndarray) -> np.ndarray:
    """Is the difference right between consecutive labels with different numbers?

    The order of the points and not only their numbers says which labels are consecutive.
    """
    wanted = np.diff(turn)
    return (np.abs(np.diff(winding) - wanted) < 0.5)[wanted != 0]


def share_of(rights: list[np.ndarray]) -> Share:
    right = np.array([part.sum() for part in rights], float)
    return Share(right, np.array([len(part) for part in rights], float))


def on_one_turn(windings: list[np.ndarray]) -> Share:
    return share_of([np.abs(winding - np.median(winding)) < 0.5 for winding in windings])


def measure(truth: dict[str, list[Line]], windings: Windings, scale: float = 1.0) -> dict:
    """All columns of the table, still by group, with the windings multiplied by one number."""
    scaled = {kind: [w * scale for w in lines] for kind, lines in windings.items()}
    pairs = list(zip([line.turn for line in truth["labels"]], scaled["labels"]))
    errors = [pair_errors(turn, winding) for turn, winding in pairs]
    all_pairs = share_of([error < 0.5 for error in errors])
    result = {
        "pairs right": all_pairs,
        "group mean": Share(all_pairs.right / all_pairs.counted, np.ones(len(errors))),
        "neighbours": share_of([neighbours_right(turn, winding) for turn, winding in pairs]),
        "median error": Median(errors),
    }
    for kind in ("fibers", "same turn"):
        if scaled[kind]:
            result[kind] = on_one_turn(scaled[kind])
    return result


def best_scale(truth: dict[str, list[Line]], windings: Windings) -> float:
    """The number for the spacing of turns with which most pairs are right."""
    turns = [line.turn for line in truth["labels"]]

    def share_right(scale: float) -> float:
        errors = [pair_errors(turn, w * scale) for turn, w in zip(turns, windings["labels"])]
        return (np.concatenate(errors) < 0.5).mean()

    return float(max(SCALES, key=share_right))


def with_interval(column: str, value: np.ndarray, drawn: np.ndarray, sign: str = "") -> str:
    """A value and the interval that holds 95 % of the draws, for reading."""
    low, high = np.nanpercentile(drawn, [2.5, 97.5])
    if column == "median error":
        return f"{value[0]:{sign}.2f} ({low:{sign}.2f} to {high:{sign}.2f})"
    value, low, high = 100 * value[0], 100 * low, 100 * high
    return f"{value:{sign}.1f} ({low:{sign}.0f} to {high:{sign}.0f})"


def all_values(measured: Share | Median) -> tuple[np.ndarray, np.ndarray]:
    """The value over all groups, and the values of the draws.

    The draws depend on nothing but the number of groups. So two fits get the same ones, and the
    difference of two results is that of paired draws.
    """
    groups = len(measured.right if isinstance(measured, Share) else measured.errors)
    draws = np.random.default_rng(0).integers(0, groups, (RESAMPLES, groups))
    return measured.values(np.arange(groups)[None]), measured.values(draws)


def print_table(title: str, columns: list[str], rows: dict[str, list[str]]) -> None:
    table = [[title, *columns], *([name, *cells] for name, cells in rows.items())]
    widths = [max(len(row[i]) for row in table) for i in range(len(table[0]))]
    lines = ["| " + " | ".join(cell.ljust(w) for cell, w in zip(row, widths)) + " |"
             for row in table]
    lines.insert(1, "|" + "|".join("-" * (width + 2) for width in widths) + "|")
    print("\n".join(lines) + "\n", flush=True)


def slab_of(folders: list[Path], work: Path, inputs: Path | None) -> Slab:
    """The slab of the fits, which has to be the same for all of them."""
    import torch

    slices = {folder: torch.load(folder / "model.pt", weights_only=True)["z"]
              for folder in folders}
    if len({tuple(z) for z in slices.values()}) > 1:
        raise ValueError(f"These fits are of different slabs: {slices}")
    slab = Slab.from_folder(inputs) if inputs else Slab(work, int(slices[folders[0]][0]))
    for folder in folders:
        sense = torch.load(folder / "model.pt", weights_only=True).get("sense", "CW")
        if sense != slab.sense:
            raise ValueError(f"{folder} is a fit with sense {sense}, the scroll has {slab.sense}")
    return slab


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("fits", type=Path, nargs="+", help="folders with a model.pt, plain first")
    parser.add_argument("--only", type=Path,
                        help="JSON list of names: score on these groups of labels only")
    parser.add_argument("--inputs", type=Path,
                        help="folder with all inputs of a slab of another scroll")
    parser.add_argument("--labels", default="relative_windings.json",
                        help="name of the file with the labels (default: relative_windings.json)")
    add_villa_options(parser)
    chosen = parser.parse_args()
    use_villa(chosen.villa, chosen.threads)
    slab = slab_of(chosen.fits, chosen.work, chosen.inputs)
    truth = read_truth(slab, chosen.only, chosen.labels)

    windings = {folder.name: windings_in_fit(folder, truth) for folder in chosen.fits}
    plain, *others = windings
    scale = best_scale(truth, windings[plain])
    rescaled = f"{plain}, windings x {scale:.3f}"
    measured = {plain: measure(truth, windings[plain])}
    measured[rescaled] = measure(truth, windings[plain], scale)
    for name in others:
        measured[name] = measure(truth, windings[name])

    first = measured[plain]
    points = {kind: sum(len(line.turn) for line in lines) for kind, lines in truth.items()}
    pairs = first["pairs right"].counted
    print(f"Slices {slab.z0} to {slab.z1}: {len(pairs)} groups of labels with {pairs.sum():.0f} "
          f"pairs, {np.sort(pairs)[-2:].sum():.0f} of them in the two largest groups, and "
          f"{first['neighbours'].counted.sum():.0f} pairs of neighbours; "
          f"{len(truth['fibers'])} fibers with {points['fibers']} points; "
          f"{len(truth['same turn'])} same-turn lines with {points['same turn']} points\n")
    columns = [column for column in COLUMNS if column in first]
    values = {name: {c: all_values(result[c]) for c in columns}
              for name, result in measured.items()}
    headings = [c if c == "median error" else f"{c}, %" for c in columns]
    print_table("fit", headings, {
        name: [with_interval(c, *row[c]) for c in columns] for name, row in values.items()
    })
    if not others:
        return
    differences = {}
    for name in others:
        for base in (plain, rescaled):
            cells = []
            for column in columns:
                value, drawn = values[name][column]
                base_value, base_drawn = values[base][column]
                cells.append(with_interval(column, value - base_value, drawn - base_drawn, "+"))
            differences[f"{name} minus {base}"] = cells
    print_table("paired difference", columns, differences)


if __name__ == "__main__":
    main()
