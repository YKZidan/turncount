"""Scores turn numbers on PHercParis4 by the rules of constraint-gauge, a benchmark by pscamillo.

https://github.com/pscamillo/constraint-gauge compares generators of winding constraints. This is
our own reading of its published rules, not its code: all pairs of labels in one group that are 1 to
6 turns apart, and a label belongs to the nearest numbered point within half the distance to the
nearest label on a neighbouring turn. The published reference for neighbours is 92.3 % exact.

Points are turncount's nodes. They are 20 voxels apart, and many sheets here are closer, so the
nearest node can lie on another sheet than the label. The other scoring scripts use the tangent
plane of the node instead.
"""
from __future__ import annotations

import numpy as np
from common import job_of, label_pairs, options
from scipy.spatial import cKDTree
from score_labels import labels_in, share_agreeing, turns_between

from turncount.evidence import Evidence
from turncount.join import joined_windows
from turncount.settings import MIN_AGREE, WINDOW

FARTHEST = 6        # turns between two labels


def tolerances(position: np.ndarray, turn: np.ndarray) -> np.ndarray:
    """Half the distance from every label to the nearest one of its group on a neighbouring turn."""
    distance = np.linalg.norm(position[:, None] - position[None], axis=-1)
    distance[np.abs(np.rint(turn[:, None] - turn[None])) != 1] = np.inf
    return distance.min(1) / 2


def main() -> None:
    chosen = options(__doc__, "PHercParis4", 18946, 1).parse_args()
    job = job_of(chosen)
    groups = labels_in(job, chosen.truth)
    axis = Evidence.load(job.evidence_file(job.starts[0])).axis
    position = np.concatenate([p for p, _ in groups])
    reach = np.concatenate([tolerances(*group) for group in groups])
    winding = np.full(len(position), np.nan)
    answers = None
    for start, window in joined_windows(job.refined, job).items():
        here = np.flatnonzero((position[:, 0] >= start) & (position[:, 0] < start + WINDOW))
        if not len(here):
            continue
        nodes = window.nodes()
        distance, node = cKDTree(nodes.position).query(position[here])
        close = distance <= reach[here]
        here, node = here[close], node[close]
        winding[here] = nodes.winding[node]
        with np.load(window.path) as data:
            main_nodes = np.flatnonzero(window.main[data["cluster"]])
        others = window.other_answers()[:, main_nodes[node]].T
        if answers is None:
            answers = np.full((len(position), others.shape[1] + 1), np.nan)
        answers[here] = np.column_stack([others, np.full(len(here), start)])

    rows = []
    first = 0
    for place, turn in groups:
        part = np.s_[first:first + len(turn)]
        first += len(turn)
        inner, outer, turns = label_pairs(turn)
        found = turns_between(place, winding[part], axis, job.sense, inner, outer)
        rows.append(np.stack([turns, found, share_agreeing(answers[part], inner, outer)], 1))
    turns, found, agree = np.concatenate(rows).T
    use = turns <= FARTHEST
    turns, found, agree = turns[use], found[use], agree[use]
    print(f"{len(turns)} pairs of labels 1 to {FARTHEST} turns apart")
    for title, answered in (
        ("all numbered pairs", np.isfinite(found)), ("sure pairs", agree >= MIN_AGREE)
    ):
        off = np.abs(np.rint(found[answered]) - turns[answered])
        near = turns[answered] == 1
        print(f"{title}: {answered.mean():.1%} covered; neighbours exact "
              f"{(off[near] == 0).mean():.1%} of {near.sum()}; all distances exact "
              f"{(off == 0).mean():.1%}; mean error {off.mean():.3f} turns")


if __name__ == "__main__":
    main()
