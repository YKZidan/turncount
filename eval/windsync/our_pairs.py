"""turncount's answer on every pair of labels of PHercParis4, with the two points, as an .npz.

    PYTHONPATH=eval python eval/windsync/our_pairs.py ours.npz --work WORK --truth TRUTH
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from common import SEEN_WINDOWS, job_of, label_pairs, options
from score_labels import number_labels, share_agreeing, turns_between

from turncount.evidence import Evidence
from turncount.settings import MIN_AGREE, WINDOW


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("target", type=Path, help="the .npz to write")
    chosen = parser.parse_args()
    job = job_of(chosen)
    labels = json.loads((chosen.truth / "relative_windings.json").read_text())["collections"]
    numbers, groups = [], []
    for number, group in enumerate(labels.values()):
        points = [p for p in group["points"].values() if p.get("wind_a") is not None]
        if len(points) > 1:
            turn = np.array([p["wind_a"] for p in points], float)
            order = np.argsort(turn)
            numbers.append(number)
            groups.append((np.array([p["p"][::-1] for p in points], float)[order], turn[order]))
    windings, answers = number_labels(job, groups)
    axis = Evidence.load(job.evidence_file(job.starts[0])).axis
    rows = []
    for number, (position, turn), winding, others in zip(numbers, groups, windings, answers):
        inner, outer, turns = label_pairs(turn)
        found = turns_between(position, winding, axis, job.sense, inner, outer)
        sure = np.isfinite(found) & (share_agreeing(others, inner, outer) >= MIN_AGREE)
        seen = any(start <= position[0, 0] < start + WINDOW for start in SEEN_WINDOWS)
        rows.append({"group": np.full(len(turns), number), "turns": turns, "found": found,
                     "sure": sure, "seen": np.full(len(turns), seen),
                     "inner": position[inner], "outer": position[outer]})
    np.savez(chosen.target, **{key: np.concatenate([row[key] for row in rows]) for key in rows[0]})
    print(f"{sum(len(row['turns']) for row in rows)} pairs written to {chosen.target}")


if __name__ == "__main__":
    main()
