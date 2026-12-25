"""The team's own neural winding rays against the turn numbers placed by hand on PHercParis4.

A ray meets the sheets one after another, so two labels on one ray should be as many crossings
apart as their numbers say. If there is a turncount result, it is scored on the same pairs.
"""
from __future__ import annotations

import numpy as np
from common import distance_class, DISTANCES, job_of, options
from scipy.spatial import cKDTree
from score_labels import labels_in, number_labels, turns_between

from turncount.evidence import Evidence


def crossings(truth, shard: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Position of every crossing of one file of rays, its ray, and its number along the ray."""
    origin, step, t, first = (
        np.load(truth / "rays" / f"{shard}-{name}.npy")
        for name in ("ray_origin_zyx", "ray_step_zyx", "crossing_t", "crossing_offsets")
    )
    first = first.astype(np.int64)
    ray = np.repeat(np.arange(len(origin)), np.diff(first))
    return origin[ray] + t[:, None] * step[ray], ray, np.arange(len(t)) - first[ray]


def main() -> None:
    parser = options(__doc__, "PHercParis4", 18946, 1)
    parser.add_argument("--reach", type=float, default=4.0,
                        help="voxels between a label and the crossing that stands for it")
    chosen = parser.parse_args()
    job = job_of(chosen)
    groups = labels_in(job, chosen.truth)
    position = np.concatenate([p for p, _ in groups])
    turn = np.concatenate([t for _, t in groups])
    group = np.repeat(np.arange(len(groups)), [len(p) for p, _ in groups])
    tree = cKDTree(position)

    votes: dict[tuple[int, int], list[bool]] = {}       # pair of labels -> is each ray right?
    for shard in range(len(list((chosen.truth / "rays").glob("*-crossing_t.npy")))):
        place, ray, number = crossings(chosen.truth, shard)
        distance, label = tree.query(place, distance_upper_bound=chosen.reach)
        near = np.isfinite(distance)
        ray, number, label = ray[near], number[near], label[near]
        for members in np.split(np.arange(len(ray)), np.flatnonzero(np.diff(ray)) + 1):
            for i, a in enumerate(members):
                for b in members[i + 1:]:
                    p, q = sorted((int(label[a]), int(label[b])))
                    if group[p] == group[q] and turn[p] != turn[q]:
                        right = abs(number[a] - number[b]) == abs(turn[p] - turn[q])
                        votes.setdefault((p, q), []).append(right)
    if not votes:
        raise SystemExit("No ray passes two labels of one group")
    pairs = np.array(list(votes))
    rays_right = np.array([np.mean(v) for v in votes.values()])
    kind = distance_class(np.abs(turn[pairs[:, 1]] - turn[pairs[:, 0]]))

    ours = np.full(len(pairs), np.nan)
    if (job.refined / "joined.npz").exists():
        axis = Evidence.load(job.evidence_file(job.starts[0])).axis
        winding = np.concatenate(number_labels(job, groups)[0])
        between = turns_between(position, winding, axis, job.sense, pairs[:, 0], pairs[:, 1])
        difference = turn[pairs[:, 1]] - turn[pairs[:, 0]]
        ours = np.where(np.isfinite(between), np.abs(between - difference) < 0.5, np.nan)
    for i, name in enumerate(DISTANCES):
        here = kind == i
        if not here.any():
            continue
        line = (f"{name} turns apart: {here.sum()} pairs seen by rays, "
                f"right {rays_right[here].mean():.1%}")
        both = here & np.isfinite(ours)
        if both.any():
            line += (f"; on the {both.sum()} pairs that turncount answers: rays "
                     f"{rays_right[both].mean():.1%}, turncount {ours[both].mean():.1%}")
        print(line)


if __name__ == "__main__":
    main()
