"""Numbered patches: what is kept of a turn, and where its number is put."""
import numpy as np

from turncount import settings
from turncount.patches import cut_turn, largest_piece, whole_cells

AXIS = np.array([[0.0, 500.0, 500.0], [4000.0, 500.0, 500.0]])
STEP = 20.0


def turn(rows=30, columns=120, radius=300.0):
    """A cylinder around the axis with a point every 20 voxels, from angle 0 on."""
    angle = np.arange(columns) * STEP / radius
    z = 1000 + STEP * np.arange(rows)
    y, x = 500 + radius * np.sin(angle), 500 + radius * np.cos(angle)
    points = np.stack(np.broadcast_arrays(z[:, None], y[None], x[None]), -1).astype(np.float32)
    return points, np.ones((rows, columns))


def test_only_sure_points_are_kept():
    points, trust = turn()
    trust[:, 40:50] = settings.PATCH_TRUST - 0.01
    tiles = cut_turn(points, trust, AXIS)
    kept = {
        (row + r, column + c)
        for row, column, tile, _, _ in tiles
        for r, c in np.argwhere(np.isfinite(tile).all(-1))
    }
    assert kept
    assert not any(40 <= column < 50 for _, column in kept)


def test_a_tile_is_one_piece():
    filled = np.ones((25, 25), bool)
    filled[:, 10:12] = False
    piece = largest_piece(filled)
    assert piece[:, 12:].all() and not piece[:, :12].any()
    assert whole_cells(piece).sum() == 24 * 12


def test_numbers_stay_away_from_the_seam_and_the_edge():
    points, trust = turn()
    for _, _, tile, _, marked in cut_turn(points, trust, AXIS):
        rows, columns = tile.shape[:2]
        assert len(marked) <= settings.PATCH_POINTS
        for r, c in marked:
            assert 0 < r < rows - 1 and 0 < c < columns - 1
            y, x = tile[r, c, 1:] - 500
            angle = np.arctan2(y, x) / (2 * np.pi)
            assert abs(angle) > settings.PATCH_SEAM


def test_a_turn_without_sure_points_gives_nothing():
    points, trust = turn()
    assert cut_turn(points, 0 * trust, AXIS) == []
