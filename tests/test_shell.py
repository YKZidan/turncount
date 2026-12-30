"""The outer shell around a store."""
import json

import numpy as np
import pytest

from turncount.shell import MARGIN, ROW_STEP, read_crossings, shell_grid, write_shell
from turncount.store import write_store, write_umbilicus
from turncount.surfaces import read_grid

AXIS = np.array([[0.0, 500, 600], [1000, 520, 580]])


def middle(z):
    return np.array([np.interp(z, AXIS[:, 0], AXIS[:, i]) for i in (1, 2)])


@pytest.fixture
def store(tmp_path):
    """Rays in all directions but a sector of thirty degrees, each with three crossings."""
    rays = []
    for z in range(100, 900, 20):
        for degree in range(0, 330, 5):
            out = np.array([np.sin(np.radians(degree)), np.cos(np.radians(degree))])
            rays.append((np.r_[z, middle(z)], np.r_[0, out], np.array([100.0, 200, 300]),
                         np.array([0, 1, 2])))
    write_store(tmp_path / "store", rays, {"scroll": "Made up", "coordinates": {"scale_factor": 1}})
    write_umbilicus(tmp_path / "umbilicus.json", AXIS)
    return tmp_path


def test_the_shell_runs_just_outside_the_last_crossing(store):
    grid = shell_grid(read_crossings(store / "store"), AXIS)
    centre = np.stack([middle(z) for z in grid[:, 0, 0]])
    radius = np.linalg.norm(grid[..., 1:] - centre[:, None], axis=-1)
    assert radius.min() > 300                       # also where no ray went
    assert radius.max() < 300 + MARGIN + 5
    assert (np.diff(grid[:, 0, 0]) == ROW_STEP).all()
    assert grid[0, 0, 0] <= 100 and grid[-1, 0, 0] >= 880


def test_the_shell_is_a_surface_in_the_frame_of_the_store(store):
    inside = write_shell(store / "store", store / "umbilicus.json", store / "outer_shell")
    assert inside == 1
    told = json.loads((store / "outer_shell" / "meta.json").read_text())
    assert told["coordinates"] == {"scale_factor": 1} and len(told["scale"]) == 2
    assert np.isfinite(read_grid(store / "outer_shell")).all()


def test_the_points_lie_in_the_middle_of_the_fitters_bins(store):
    """villa's table has 720 bins around the axis. On an edge between two, a point's bin is luck."""
    grid = shell_grid(read_crossings(store / "store"), AXIS)
    away = grid[10, :, 1:] - middle(grid[10, 0, 0])
    bins = np.arctan2(away[:, 0], away[:, 1]) / (2 * np.pi) % 1 * 720
    assert np.allclose(bins % 1, 0.5, atol=0.01)


def test_an_empty_store_is_refused():
    with pytest.raises(SystemExit):
        shell_grid(np.zeros((0, 3)), AXIS)
