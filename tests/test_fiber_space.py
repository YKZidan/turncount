"""The distance of a fiber from its surface, on a spiral that is known."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "eval" / "fit"))
fiber_space = __import__("pytest").importorskip("fiber_space")


def test_distance_in_voxels():
    off = np.array([0.0, 0.0, 0.0, 3.0, -5.0, 40.0])        # voxels from the surface
    width = 18.0
    winding = 30 + (off + fiber_space.SHIFTS[:, None]) / width
    winding[: len(winding) // 3] += 1                       # a jump of the numbering
    winding[-4:, 3] -= 1                                    # and one of a single point
    found = fiber_space.distances(winding)
    assert np.allclose(found[:5], [0, 0, 0, 3, 5], atol=1e-6)
    assert np.isinf(found[5])
