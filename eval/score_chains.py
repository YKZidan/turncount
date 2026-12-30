"""The exported chains and lines against the turn numbers placed by hand on PHercParis4.

What is scored is constraints.npz, the points of chains.json and lines.json as they are handed to a
fitter: after short chains were dropped and the rest was thinned out. A pair of labels is answered
if one constraint passes both labels, and right if it counts the labelled number of turns between
them. If several constraints pass both, more than half of them have to be right.
"""
from __future__ import annotations

import numpy as np
from common import SEEN_WINDOWS, job_of, label_pairs, options, print_pairs
from scipy.spatial import cKDTree
from score_labels import labels_in

from turncount.constraints import KINDS
from turncount.job import Job, match_nodes, need, node_key
from turncount.join import joined_windows
from turncount.settings import WINDOW

ACROSS, ALONG = 4, 45   # voxels between a label and the point that stands for it


def point_normals(job: Job, position: np.ndarray) -> np.ndarray:
    """Sheet normals at the points of the constraints, from the nodes that these points are."""
    keys, back = np.unique(node_key(position), return_inverse=True)     # some nodes are used twice
    normal = np.zeros((len(keys), 3))
    for window in joined_windows(job.refined, job).values():
        with np.load(window.path) as data:
            here, node = match_nodes(keys, node_key(data["position"]))
            normal[here] = data["normal"][node]
    return normal[back]


def count_between(
    labels: np.ndarray, near: list[list[int]], position: np.ndarray, normal: np.ndarray,
    turn: np.ndarray, constraint: np.ndarray, inner: np.ndarray, outer: np.ndarray,
) -> list[list[int]]:
    """For every pair of labels in a group, the turns that each constraint through both counts."""
    turn_at = []        # per label: constraint -> its number there
    for label, points in zip(labels, near):
        points = np.array(points, int)
        way = label - position[points]
        across = np.abs((way * normal[points]).sum(1))
        along = np.sqrt(np.maximum((way**2).sum(1) - across**2, 0))
        close = (across < ACROSS) & (along < ALONG)
        points = points[close][np.argsort(-across[close], kind="stable")]
        turn_at.append(dict(zip(constraint[points], turn[points])))     # the closest one is last
    return [
        [turn_at[b][c] - turn_at[a][c] for c in turn_at[a].keys() & turn_at[b].keys()]
        for a, b in zip(inner, outer)
    ]


def main() -> None:
    chosen = options(__doc__, "PHercParis4", 18946, 1).parse_args()
    job = job_of(chosen)
    groups = labels_in(job, chosen.truth)
    if not groups:
        raise SystemExit("There are no labels between these slices")
    with np.load(need(job.constraints / "constraints.npz", "constraints")) as data:
        points = dict(data)
    for number, kind in enumerate(KINDS):
        use = points["kind"] == number
        position = points["position"][use].astype(float)
        turn, constraint = points["turn"][use], points["constraint"][use]
        normal = point_normals(job, points["position"][use])
        tree = cKDTree(position)
        rows = []       # per pair: seen window?, group, turns, answered, right
        for index, (labels, label_turn) in enumerate(groups):
            seen = any(start <= labels[0, 0] < start + WINDOW for start in SEEN_WINDOWS)
            inner, outer, turns = label_pairs(label_turn)
            near = tree.query_ball_point(labels, np.hypot(ACROSS, ALONG))
            counts = count_between(
                labels, near, position, normal, turn, constraint, inner, outer
            )
            for turns_here, found in zip(turns, counts):
                right = bool(found) and np.mean(np.array(found) == turns_here) > 0.5
                rows.append((seen, index, turns_here, bool(found), right))
        seen, group, turns, answered, right = np.array(rows, float).T
        print(f"{constraint.max() + 1 if len(constraint) else 0} exported {kind}s")
        for title, here in (
            ("windows seen while tuning", seen == 1),
            ("windows not used to tune the weights", seen == 0),
            ("all windows", seen >= 0),
        ):
            if here.any():
                print_pairs(title, turns[here], answered[here], right[here], group[here])


if __name__ == "__main__":
    main()
