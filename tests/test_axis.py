"""The axis finder on an invented slice."""
import numpy as np

from turncount.axis import deepest_point


def test_finds_the_middle_of_a_lopsided_roll():
    """Rings around an off-centre point, with random signs of the normals."""
    rng = np.random.default_rng(0)
    y, x = np.mgrid[0:120, 0:150].astype(float)
    centre = np.array([52.0, 66.0])
    dy, dx = y - centre[0], (x - centre[1]) / 1.5
    radius = np.hypot(dy, dx)
    inside = radius < 45
    normal_y, normal_x = dy, dx / 1.5
    size = np.maximum(np.hypot(normal_y, normal_x), 1e-6)
    sign = rng.choice([-1, 1], y.shape)
    slope = size / np.maximum(radius, 1e-6)         # length of the gradient of `radius`
    point, depth = deepest_point(
        sign * normal_x / size, sign * normal_y / size, np.where(inside, 0.2 * slope, 0)
    )
    assert np.abs(point - centre).max() <= 3
    assert abs(np.nanmax(depth) - np.nanmin(depth) - 0.2 * 45) < 1
