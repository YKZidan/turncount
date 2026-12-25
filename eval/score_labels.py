"""Scores a result on PHercParis4 against all turn numbers that people have placed there.

Every pair of labels in a group says how many turns lie between two points. A pair is answered if
both points have a numbered node close by, and right if the difference is the labelled one. Scores
are given apart for the windows on which weights were chosen and for all others. The brackets hold
95 % intervals from drawing whole groups of labels.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from common import (
    SEEN_WINDOWS, attach, job_of, label_pairs, options, print_pairs, read_labels
)

from turncount.evidence import Evidence
from turncount.job import Job
from turncount.join import joined_windows
from turncount.scroll import angles, wrap
from turncount.settings import MIN_AGREE, WINDOW

TOLERANCE = 3.5     # voxels across the sheet between a label and its node

Group = tuple[np.ndarray, np.ndarray]


def labels_in(job: Job, truth: Path) -> list[Group]:
    """The groups of labels that lie in the slices of a job."""
    groups = read_labels(truth)
    return [g for g in groups if job.z0 <= g[0][:, 0].min() and g[0][:, 0].max() < job.z1]


def number_labels(job: Job, groups: list[Group]) -> tuple[list[np.ndarray], list[np.ndarray]]:
    """What the result says about every label: turns from the axis outwards, nan if nothing.

    The part of a turn that lies between two labels is taken out later, so this is the winding
    coordinate of the node minus the label's own angle, which makes it nearly a whole number.

    Also returns what the other solutions of the window say, one column per solution, with the
    window in the last column.
    """
    position = np.concatenate([p for p, _ in groups])
    winding = np.full(len(position), np.nan)
    answers = np.full((len(position), 1), np.nan)
    windows = joined_windows(job.refined, job)
    for start, window in windows.items():
        here = np.flatnonzero((position[:, 0] >= start) & (position[:, 0] < start + WINDOW))
        if not len(here):
            continue
        nodes = window.nodes()
        node = attach(position[here], nodes.position, nodes.normal, TOLERANCE)
        here, node = here[node >= 0], node[node >= 0]
        winding[here] = nodes.winding[node]
        with np.load(window.path) as data:
            main = np.flatnonzero(window.main[data["cluster"]])
        others = window.other_answers()[:, main[node]].T
        if answers.shape[1] == 1:
            answers = np.full((len(position), others.shape[1] + 1), np.nan)
        answers[here] = np.column_stack([others, np.full(len(here), start)])
    split = np.cumsum([len(p) for p, _ in groups])[:-1]
    return np.split(winding, split), np.split(answers, split)


def share_agreeing(answers: np.ndarray, inner: np.ndarray, outer: np.ndarray) -> np.ndarray:
    """Share of all solutions that see as many turns between two labels as the final one.

    Zero if a label has no answer or the two are in different windows, whose solutions have nothing
    to do with each other.
    """
    same = answers[inner] == answers[outer]
    return np.where(same[:, -1], (same[:, :-1].sum(1) + 1) / same.shape[1], 0)


def turns_between(
    position: np.ndarray, winding: np.ndarray, axis: np.ndarray, sense: int,
    inner: np.ndarray, outer: np.ndarray,
) -> np.ndarray:
    """Turns that the result sees between pairs of labels, without the angle between them."""
    angle = angles(position, axis)
    return winding[outer] - winding[inner] - sense * wrap(angle[outer] - angle[inner])


def count_slips(
    turn: np.ndarray, winding: np.ndarray, position: np.ndarray, axis: np.ndarray, sense: int
) -> tuple[int, int]:
    """Whole turns by which the result slips from one answered label to the next, and the steps."""
    known = np.isfinite(winding)
    if known.sum() < 2:
        return 0, 0
    level = (winding - sense * np.unwrap(angles(position, axis), period=1.0))[known]
    slips = np.rint(np.diff(level) - np.diff(turn[known]))
    return int(np.abs(slips).sum()), len(slips)


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("--rival", type=Path,
                        help="file from count_crossings.py, to compare with")
    chosen = parser.parse_args()
    job = job_of(chosen)
    groups = labels_in(job, chosen.truth)
    windings, answers = number_labels(job, groups)
    axis = Evidence.load(job.evidence_file(job.starts[0])).axis
    rival = None
    if chosen.rival:
        with np.load(chosen.rival) as data:
            rival = {tuple(p): count for p, count in zip(data["position"].tolist(), data["count"])}

    rows = []           # per pair: seen window?, group, turns, answer, rival's answer, agreement
    slips = {True: [0, 0], False: [0, 0]}
    for number, ((position, turn), winding, others) in enumerate(zip(groups, windings, answers)):
        seen = any(start <= position[0, 0] < start + WINDOW for start in SEEN_WINDOWS)
        inner, outer, turns = label_pairs(turn)
        found = turns_between(position, winding, axis, job.sense, inner, outer)
        counted = np.full(len(turns), np.nan)
        if rival:
            count = np.array([rival[tuple(p)] for p in position.tolist()])
            counted = count[outer] - count[inner]
        rows.append(np.stack([
            np.full(len(turns), seen), np.full(len(turns), number), turns, found, counted,
            share_agreeing(others, inner, outer),
        ], 1))
        for i, value in enumerate(count_slips(turn, winding, position, axis, job.sense)):
            slips[seen][i] += value
    seen, group, turns, found, counted, agree = np.concatenate(rows).T
    answered = np.isfinite(found)
    right = np.abs(found - turns) < 0.5

    for title, use, slip in (
        ("windows seen while tuning", seen == 1, slips[True]),
        ("windows not used to tune the weights", seen == 0, slips[False]),
        ("all windows", seen >= 0, [sum(v) for v in zip(*slips.values())]),
    ):
        if not use.any():
            continue
        print_pairs(title, turns[use], answered[use], right[use], group[use])
        whole = [right[use & (group == g)].all() for g in np.unique(group[use])]
        print(f"  {slip[0]} slips in {slip[1]} steps from label to label; groups with every pair "
              f"right: {sum(whole)} of {len(whole)}")
        sure = use & (agree >= MIN_AGREE)
        print_pairs(
            f"{title}, only pairs on which all solutions agree",
            turns[use], sure[use], (right & sure)[use], group[use],
        )
        if rival:
            right_count = np.abs(counted - turns) < 0.5
            print_pairs(
                f"{title}, counting crossings instead",
                turns[use], np.isfinite(counted)[use], right_count[use], group[use],
            )


if __name__ == "__main__":
    main()
