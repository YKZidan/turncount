"""turncount's sure numbers and a smooth field together: which numbers are right?

    PYTHONPATH=eval python eval/windsync/both.py PHercParis4 winding_field.npz --work W --truth T
    PYTHONPATH=eval python eval/windsync/both.py PHerc0139 winding_field.npz --work W --truth T \
        --z0 1200 --z1 8400

winding_field.npz comes from windsync, solved from turncount's own store:

    windsync solve --winding-dir .../winding_inference --umbilicus umbilicus.json --out-dir OUT

The mix takes turncount's number where all of its answers agree. Elsewhere it takes the field's
difference, divided by the field's slope against turncount's sure numbers. No label enters. On
PHercParis4 the truth are all placed turn numbers. On PHerc0139 it is the challenge's finished
turns: in every window eight groups of twelve random points, four of them in one direction.
"""
from __future__ import annotations

import json

import numpy as np
from common import job_of, label_pairs, options
from score_labels import number_labels, share_agreeing, turns_between
from score_wraps import BETWEEN, UNSURE, finished_turns
from scipy.interpolate import RegularGridInterpolator

from turncount.job import Job
from turncount.join import joined_windows
from turncount.scroll import angles, wrap
from turncount.settings import MIN_AGREE, WINDOW

RESAMPLES = 10000
POINTS = 12             # per group of random points
IN_LINE = 0.05          # turns of angle between the points of a group in one direction


def load_field(name: str) -> RegularGridInterpolator:
    """The smooth part of windsync's winding, which grows by one per turn outwards."""
    with np.load(name) as data:
        smooth, origin, span = data["w_tilde"], data["origin_zyx"], data["span_zyx"]
    axes = [origin[k] + np.linspace(0, span[k], smooth.shape[k]) for k in range(3)]
    return RegularGridInterpolator(axes, smooth, bounds_error=False, fill_value=np.nan)


def slope_of(field: RegularGridInterpolator, job: Job, axis: np.ndarray) -> float:
    """Turns of the field per turn of turncount.

    From pairs of nodes in one direction that lie more than one turn apart and on whose difference
    all solutions agree.
    """
    rng = np.random.default_rng(0)
    counted, smooth = [], []
    for window in joined_windows(job.refined, job).values():
        nodes = window.nodes()
        with np.load(window.path) as data:
            main = np.flatnonzero(window.main[data["cluster"]])
        if len(main) < 1000:
            continue
        ray = ((nodes.position[:, 0] // 40).astype(int) * 1000
               + (angles(nodes.position, axis) * 100).astype(int))
        first = rng.choice(len(main), 60000)
        first = first[np.argsort(ray[first], kind="stable")]
        step = rng.integers(1, 12, len(first))
        second = first[np.minimum(np.arange(len(first)) + step, len(first) - 1)]
        answers = window.other_answers()[:, main]
        same = (ray[first] == ray[second]) & (answers[:, first] == answers[:, second]).all(0)
        first, second = first[same], second[same]
        turns = nodes.winding[second] - nodes.winding[first]
        moved = field(nodes.position[second]) - field(nodes.position[first])
        use = np.isfinite(moved) & (np.abs(turns) > 1)
        counted.append(turns[use])
        smooth.append(moved[use])
    counted, smooth = np.concatenate(counted), np.concatenate(smooth)
    slope = 1.0
    for _ in range(8):
        near = np.abs(smooth - slope * counted) < 1.5
        slope = (counted * smooth)[near].sum() / (counted * counted)[near].sum()
    return slope


def placed_numbers(job: Job, truth) -> tuple[list, list]:
    """Groups of labels as points and turn numbers, and the unit that is drawn for the interval."""
    labels = json.loads((truth / "relative_windings.json").read_text())["collections"]
    groups = []
    for group in labels.values():
        points = [p for p in group["points"].values() if p.get("wind_a") is not None]
        if len(points) > 1:
            turn = np.array([p["wind_a"] for p in points], float)
            order = np.argsort(turn)
            groups.append((np.array([p["p"][::-1] for p in points], float)[order], turn[order]))
    return groups, list(range(len(groups)))


def random_points(job: Job, truth) -> tuple[list, list]:
    """Groups of random points on the finished turns, with winding coordinates."""
    rng = np.random.default_rng(20261226)
    groups, unit = [], []
    for start in joined_windows(job.refined, job):
        with np.load(job.evidence_file(start)) as data:
            axis = data["axis"]
        points, turn, winding = finished_turns(truth, start, start + WINDOW, axis, job.sense)
        run = np.where(np.isin(turn, UNSURE), -1, np.digitize(turn, BETWEEN))
        points, winding, run = points[run >= 0], winding[run >= 0], run[run >= 0]
        angle = angles(points, axis)
        for number in range(8):
            one = rng.integers(len(points))
            use = run == run[one]
            if number < 4:
                use &= np.abs(wrap(angle - angle[one])) < IN_LINE
            use = np.flatnonzero(use)
            if len(use) < POINTS:
                continue
            chosen = rng.choice(use, POINTS, replace=False)
            chosen = chosen[np.argsort(winding[chosen])]
            groups.append((points[chosen], winding[chosen]))
            unit.append(start)
    return groups, unit


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("scroll", choices=("PHercParis4", "PHerc0139"))
    parser.add_argument("field", help="winding_field.npz")
    chosen = parser.parse_args()
    random = chosen.scroll == "PHerc0139"
    if random:
        chosen.sense = -1
    job = job_of(chosen)
    with np.load(job.evidence_file(job.starts[0])) as data:
        axis = data["axis"]
    field = load_field(chosen.field)
    slope = slope_of(field, job, axis)
    groups, unit = (random_points if random else placed_numbers)(job, chosen.truth)
    rows = []
    numbered = number_labels(job, groups)
    for (position, winding), found, others, which in zip(groups, *numbered, unit):
        angle = angles(position, axis)
        if random:
            inner, outer = np.triu_indices(len(position), 1)
            turns = np.rint(winding[outer] - winding[inner]
                            - job.sense * wrap(angle[outer] - angle[inner]))
            inner, outer = np.where(turns < 0, outer, inner), np.where(turns < 0, inner, outer)
            turns = np.abs(turns)
        else:
            inner, outer, turns = label_pairs(winding)
        counted = turns_between(position, found, axis, job.sense, inner, outer)
        sure = np.isfinite(counted) & (share_agreeing(others, inner, outer) >= MIN_AGREE)
        smooth = field(position) / slope
        smooth = (smooth[outer] - smooth[inner]
                  - job.sense * wrap(angle[outer] - angle[inner]))
        rows.append(np.column_stack([np.full(len(turns), which), turns, counted, sure, smooth])
                    [turns > 0])
    which, turns, counted, sure, smooth = np.concatenate(rows).T
    sure = sure > 0
    names, index = np.unique(which, return_inverse=True)
    draws = np.random.default_rng(0).integers(0, len(names), (RESAMPLES, len(names)))

    def share(right: np.ndarray, of: np.ndarray) -> str:
        top = np.bincount(index, (right & of).astype(float), len(names))
        size = np.bincount(index, of.astype(float), len(names))
        drawn = top[draws].sum(1) / np.maximum(size[draws].sum(1), 1)
        low, high = np.percentile(100 * drawn, [2.5, 97.5])
        return f"{100 * top.sum() / size.sum():.1f} ({low:.1f} to {high:.1f})"

    print(f"{len(turns)} pairs; slope of the field {slope:.4f}; turncount is sure of "
          f"{sure.mean():.1%}")
    every = np.ones(len(turns), bool)
    for within, title in ((0.5, "right"), (1.5, "within one turn")):
        ours, theirs = (np.isfinite(v) & (np.abs(np.round(v) - turns) < within)
                        for v in (counted, smooth))
        print(f"  {title}: turncount {share(ours, every)}, field {share(theirs, every)}, both "
              f"{share(np.where(sure, ours, theirs), every)}; turncount where it is sure "
              f"{share(ours, sure)}")


if __name__ == "__main__":
    main()
