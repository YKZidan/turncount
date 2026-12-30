"""How far, in voxels, do traced fibers lie from the fitted surface that they belong to?

    fiber_space.py work/fit/plain_12000_1 work/fit/lines_12000_1

score.py asks how many points of a fiber stay within half a turn of the fiber's median turn. A fit
whose turns are too wide passes that more easily. This score takes the distance in space instead.
The surface of a fiber is the one at the median winding of its points. From every point we go in and
out along the radius, look up the winding every two voxels, and take the nearest crossing.

A turn of PHercParis4 is some 18 voxels wide, so points without a crossing within 24 are far off.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import score
from slab import add_villa_options, options, use_villa

SHIFTS = np.arange(-24, 25, 2.0)    # voxels along the radius
WITHIN = (3, 5, 8, 12)
FAR = np.inf                        # no crossing found


def moved_outwards(position: np.ndarray, axis: np.ndarray, distance: float) -> np.ndarray:
    """Points (zyx) moved away from the centre line within their slice."""
    centre = np.stack([np.interp(position[:, 0], axis[:, 0], axis[:, k]) for k in (1, 2)], 1)
    outwards = position[:, 1:] - centre
    outwards /= np.linalg.norm(outwards, axis=1, keepdims=True)
    result = np.array(position, float)
    result[:, 1:] += distance * outwards
    return result


def distances(winding: np.ndarray) -> np.ndarray:
    """Distance of every point of one fiber to its surface. `winding`: one row per shift."""
    middle = len(SHIFTS) // 2
    # the numbering may start one turn off after a shift. Two voxels are far less than half a turn,
    # so any larger step from row to row is such a jump
    smooth = np.unwrap(winding, period=1, axis=0)
    smooth += winding[middle] - smooth[middle]
    winding = smooth - np.median(winding[middle])

    low, high = winding[:-1], winding[1:]
    crosses = (low * high <= 0) & (low != high)
    share = np.divide(-low, high - low, out=np.zeros_like(low), where=crosses)
    crossing = np.abs(SHIFTS[:-1, None] + share * np.diff(SHIFTS)[:, None])
    return np.where(crosses, crossing, FAR).min(0)


def fiber_distances(fit: Path, fibers: list, axis: np.ndarray) -> list[np.ndarray]:
    """For every fiber the distances of its points."""
    lines = {
        str(shift): [
            replace(fiber, position=moved_outwards(fiber.position, axis, shift))
            for fiber in fibers
        ]
        for shift in SHIFTS
    }
    windings = score.windings_in_fit(fit, lines)
    return [
        distances(np.stack([windings[str(shift)][number] for shift in SHIFTS]))
        for number in range(len(fibers))
    ]


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("fits", type=Path, nargs="+", help="folders of fit.py, all of one slab")
    add_villa_options(parser)
    chosen = parser.parse_args()
    use_villa(chosen.villa, chosen.threads)
    slab = score.slab_of(chosen.fits, chosen.work, None)
    points = json.loads((slab.public / "umbilicus.json").read_text())["control_points"]
    axis = np.array(sorted((point["z"], point["y"], point["x"]) for point in points), float)
    fibers = score.read_truth(slab, None, "relative_windings.json")["fibers"]
    print("share of fiber points within " + ", ".join(map(str, WITHIN)) + " voxels")
    for fit in chosen.fits:
        found = np.concatenate(fiber_distances(fit, fibers, axis))
        shares = "  ".join(f"{100 * (found < limit).mean():5.1f} %" for limit in WITHIN)
        print(f"{fit.name:24s} {shares}  median {np.median(found):.1f}")


if __name__ == "__main__":
    main()
