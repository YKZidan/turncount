"""What the scoring scripts share: options, public labels, and how a label finds its node."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from turncount.job import Job

SPIRAL_DATA = (
    "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/"
)
# windows of PHercParis4 on which the weights were chosen or that were looked at along the way
SEEN_WINDOWS = (8000, 8400, 8800, 9200, 10400, 10800, 11200, 12400, 15600)
DISTANCES = ("1", "2-3", "4-8", "9+")       # turns between two labels, as they are reported
RESAMPLES = 2000        # draws of whole groups of labels for an interval


def options(description: str, scroll: str, z1: int, sense: int) -> argparse.ArgumentParser:
    """Options that say which result to score. They have to match those of the run."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--work", type=Path, default=Path("work"), help="folder of the run")
    parser.add_argument("--truth", type=Path, default=Path("truth"),
                        help="folder that eval/download.py filled")
    parser.add_argument("--z0", type=int, default=0)
    parser.add_argument("--z1", type=int, default=z1)
    parser.set_defaults(scroll=scroll, sense=sense)
    return parser


def job_of(options: argparse.Namespace) -> Job:
    return Job(options.scroll, options.work, options.z0, options.z1, options.sense)


def distance_class(turns: np.ndarray) -> np.ndarray:
    """Index into DISTANCES."""
    return np.digitize(turns, [2, 4, 9])


def read_labels(truth: Path) -> list[tuple[np.ndarray, np.ndarray]]:
    """Groups of labelled points of PHercParis4: positions (zyx) and turn numbers.

    Within a group the differences between turn numbers are known; between groups they are not.
    Groups with one point or without numbers are left out.
    """
    groups = []
    for name in ("relative_windings", "abs_winding"):
        for group in json.loads((truth / f"{name}.json").read_text())["collections"].values():
            points = list(group["points"].values())
            position = np.array([point["p"][::-1] for point in points], float)
            turn = np.array([point["wind_a"] for point in points], float)      # None becomes nan
            if len(points) > 1 and np.isfinite(turn).all():
                order = np.argsort(turn)
                groups.append((position[order], turn[order]))
    return groups


def label_pairs(turn: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """All pairs in a sorted group with different numbers: inner, outer, turns between them."""
    inner, outer = np.triu_indices(len(turn), 1)
    turns = np.rint(turn[outer] - turn[inner]).astype(int)
    different = turns > 0
    return inner[different], outer[different], turns[different]


def attach(
    points: np.ndarray, position: np.ndarray, normal: np.ndarray, tolerance: float
) -> np.ndarray:
    """For every point the node whose tangent plane passes it most closely, or -1.

    The node may be 16 voxels away along the sheet, but only `tolerance` across it.
    """
    distance, node = cKDTree(position).query(points, k=6, distance_upper_bound=22)
    found = np.isfinite(distance)
    node = np.where(found, node, 0)
    way = points[:, None] - position[node]
    across = np.abs((way * normal[node]).sum(-1))
    along = np.sqrt(np.maximum(0, (way**2).sum(-1) - across**2))
    cost = np.where(found & (across < tolerance) & (along < 16), along + 3 * across, np.inf)
    best = cost.argmin(1)
    rows = np.arange(len(points))
    return np.where(np.isfinite(cost[rows, best]), node[rows, best], -1)


def group_interval(good: np.ndarray, counted: np.ndarray, group: np.ndarray) -> str:
    """95 % interval of a share, from drawing whole groups with replacement.

    The pairs of one group share their labels and often their mistakes, so they are not drawn one by
    one.
    """
    _, number = np.unique(group, return_inverse=True)
    of_group = np.stack([np.bincount(number, good), np.bincount(number, counted)], 1)
    if len(of_group) < 2:
        return "one group"
    rng = np.random.default_rng(0)
    drawn = of_group[rng.integers(0, len(of_group), (RESAMPLES, len(of_group)))].sum(1)
    low, high = np.nanpercentile(drawn[:, 0] / np.maximum(drawn[:, 1], 1), [2.5, 97.5])
    return f"{low:.1%} to {high:.1%}"


def print_pairs(
    title: str, turns: np.ndarray, answered: np.ndarray, right: np.ndarray, group: np.ndarray
) -> None:
    """Share right among the answered pairs, and among all, by turns between the two labels."""
    print(f"{title}:")
    kind = distance_class(turns)
    for i, name in enumerate(DISTANCES):
        here = kind == i
        if not here.any():
            continue
        among_answered = right[here].sum() / max(answered[here].sum(), 1)
        of_answered = group_interval(right[here], answered[here], group[here])
        of_all = group_interval(right[here], np.ones(here.sum()), group[here])
        number = np.unique(group[here], return_inverse=True)[1]
        known = np.bincount(number, answered[here])
        each = np.bincount(number, right[here])[known > 0] / known[known > 0]
        largest = np.sort(np.bincount(number))[-2:].sum() / here.sum()
        print(f"  {name:>3} turns apart: right {among_answered:.1%} of the answered "
              f"({of_answered}), {right[here].mean():.1%} of all ({of_all}); {here.sum()} pairs in "
              f"{len(known)} groups, {answered[here].mean():.1%} answered; mean over groups "
              f"{each.mean():.1%} right; the two largest hold {largest:.0%} of the pairs")
