"""The sheet that `flatten` lays out keeps the lengths it has in the scan."""
import numpy as np

from turncount.flatten import (
    Flat, continue_columns, cut_triangles, lay_flat, resample, stretch
)
from turncount.settings import SURFACE_STEP


def rolled_sheet(rows: int, columns: int, shear: float = 0.0) -> np.ndarray:
    """A sheet rolled around an axis; with `shear` its rows slide along the roll as z grows."""
    row, column = np.mgrid[:rows, :columns] * float(SURFACE_STEP)
    angle = (column + shear * row) / 600
    return np.stack([row + 1000, 2000 + 600 * np.sin(angle), 2000 + 600 * np.cos(angle)], -1)


def test_a_leaning_grid_is_laid_flat() -> None:
    grid = rolled_sheet(30, 80, shear=0.4)
    grid[10:14, 30:36] = np.nan
    triangles = cut_triangles(grid)
    used, triangles = np.unique(triangles, return_inverse=True)
    triangles = triangles.reshape(-1, 3)
    points = grid.reshape(-1, 3)[used]
    start = np.stack(np.unravel_index(used, grid.shape[:2]), 1) * float(SURFACE_STEP)
    assert np.median(stretch(points, start, triangles)[:, 0]) > 1.15
    after = stretch(points, lay_flat(points, start, triangles), triangles)
    assert abs(after - 1).max() < 0.03


def test_bands_are_joined_where_their_sheets_meet() -> None:
    sheet = rolled_sheet(20, 200)
    lower, upper = sheet[:10, :150], sheet[10:, 7:]
    column = continue_columns(lower, upper)
    assert np.allclose(column[30:], np.arange(30, 150) - 7, atol=0.5)
    assert continue_columns(lower, upper + 500) is None


def test_a_cut_stays_open() -> None:
    grid = rolled_sheet(20, 60)
    grid[:, 40:] += 400             # another sheet that is no neighbour of this one in the scan
    triangles = cut_triangles(grid)
    assert triangles.max() < grid.shape[0] * grid.shape[1]
    assert np.unique(triangles % 60).max() == 39
    # two pieces far apart in the scan are not joined by points in the air between them
    place = np.array([[0, 0], [0, 20], [20, 0], [0, 40], [0, 60], [20, 60]], float)
    points = np.column_stack([place, np.zeros(6)]) + [100, 0, 100]
    points[3:] += 1000
    flat = Flat(points, place, np.ones(6), np.array([[0, 1, 2], [3, 4, 5]]))
    found = resample(flat)[0]
    assert np.isfinite(found[..., 0]).sum() == 6
