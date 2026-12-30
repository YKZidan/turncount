"""One numbering for a whole scroll, scored on every pair of labels of PHercParis4.

Takes all 16,269 pairs inside the groups of relative_windings.json, whatever their distance and
their window. That is what windsync scores on, too, so its published numbers can be put beside
these. A pair is right if the rounded difference in turns is the labelled one. The brackets hold
95 % intervals from drawing whole groups of labels.
"""
from __future__ import annotations

import json

import numpy as np
from common import RESAMPLES, SEEN_WINDOWS, job_of, label_pairs, options
from score_labels import number_labels, share_agreeing, turns_between

from turncount.evidence import Evidence
from turncount.settings import MIN_AGREE, WINDOW

SPANS = (("1-2", 1, 2), ("3-5", 3, 5), ("6-15", 6, 15), (">15", 16, 999), ("all", 1, 999))


def share(right: np.ndarray, of: np.ndarray, group: np.ndarray) -> str:
    """Share of `right` among `of`, with an interval."""
    index = np.unique(group, return_inverse=True)[1]
    top, bottom = (np.bincount(index, x.astype(float)) for x in (right & of, of))
    draws = np.random.default_rng(0).integers(0, len(top), (RESAMPLES, len(top)))
    low, high = np.nanpercentile(top[draws].sum(1) / bottom[draws].sum(1), [2.5, 97.5])
    return f"{top.sum() / bottom.sum():.1%} ({low:.1%} to {high:.1%})"


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    chosen = parser.parse_args()
    job = job_of(chosen)
    groups = []
    labels = json.loads((chosen.truth / "relative_windings.json").read_text())
    for group in labels["collections"].values():
        points = [p for p in group["points"].values() if p.get("wind_a") is not None]
        if len(points) > 1:
            turn = np.array([p["wind_a"] for p in points], float)
            order = np.argsort(turn)
            groups.append((np.array([p["p"][::-1] for p in points], float)[order], turn[order]))
    windings, answers = number_labels(job, groups)
    axis = Evidence.load(job.evidence_file(job.starts[0])).axis
    rows = []
    for number, ((position, turn), winding, others) in enumerate(zip(groups, windings, answers)):
        inner, outer, turns = label_pairs(turn)
        found = turns_between(position, winding, axis, job.sense, inner, outer)
        seen = any(start <= position[0, 0] < start + WINDOW for start in SEEN_WINDOWS)
        rows.append(np.stack([np.full(len(turns), number), turns, found,
                              share_agreeing(others, inner, outer),
                              np.full(len(turns), seen)], 1))
    group, turns, found, agree, seen = np.concatenate(rows).T
    right = np.abs(found - turns) < 0.5
    sure = np.isfinite(found) & (agree >= MIN_AGREE)
    for title, base in (("all windows", seen >= 0), ("windows not used for tuning", seen == 0)):
        print(f"\n{title}")
        for name, low, high in SPANS:
            use = base & (turns >= low) & (turns <= high)
            every = np.ones(use.sum(), bool)
            print(f"  {name:4s} turns: {use.sum()} pairs; right, silence counted as wrong: "
                  f"{share(right[use], every, group[use])}; sure: "
                  f"{share(sure[use], every, group[use])}, right of those: "
                  f"{share(right[use], sure[use], group[use])}")


if __name__ == "__main__":
    main()
