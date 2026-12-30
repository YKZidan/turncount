"""A store of rays as constraint lines."""
import json

import numpy as np
import pytest
from turncount.rays import lines_of_store


@pytest.fixture
def store(tmp_path):
    """Three rays: numbered outwards, numbered inwards, and one with too few crossings."""
    folder = tmp_path / "shard_0"
    folder.mkdir()
    along = [np.arange(12) * 18.0, np.arange(12) * -18.0, np.arange(3) * 18.0]
    level = [np.arange(12) + 5, np.arange(12) * -1 - 3, np.arange(3)]
    np.save(folder / "ray_origin_zyx.npy", np.array([[100, 0, 50], [100, 0, -50], [100, 0, 50.0]]))
    np.save(folder / "ray_step_zyx.npy", np.array([[0.05, 0, 1], [0, 0, 1], [0, 0, 1.0]]))
    np.save(folder / "crossing_t.npy", np.concatenate(along))
    np.save(folder / "crossing_level.npy", np.concatenate(level))
    np.save(folder / "crossing_offsets.npy", np.array([0, 12, 24, 27]))
    (tmp_path / "manifest.json").write_text(json.dumps(
        {"artifact_type": "winding_inference_crossings", "shards": [{}]}))
    return tmp_path


AXIS = np.array([[0.0, 0, 0], [1000, 0, 0]])


def test_lines_run_from_the_inside_out(store):
    lines = list(lines_of_store(store, AXIS, 0, 1000))
    assert len(lines) == 2
    for line in lines:
        assert (np.diff(np.abs(line.position[:, 2])) > 0).all()
        assert (np.diff(line.turn) == 1).all() and line.turn[0] == 0


def test_only_crossings_between_the_slices(store):
    lines = list(lines_of_store(store, AXIS, 100, 108))
    assert [len(line.turn) for line in lines] == [9, 12]
    assert lines[0].position[:, 0].max() < 108
    assert len(list(lines_of_store(store, AXIS, 0, 1000, every=2))) == 1


def test_numbers_that_grow_inwards_are_turned_round(store):
    before = [line.turn for line in lines_of_store(store, AXIS, 0, 1000)]
    path = store / "shard_0" / "crossing_level.npy"
    np.save(path, -np.load(path))
    after = [line.turn for line in lines_of_store(store, AXIS, 0, 1000)]
    assert np.array_equal(before, after)


def test_refuses_other_folders(tmp_path):
    (tmp_path / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="not a winding inference store"):
        next(lines_of_store(tmp_path, AXIS, 0, 1))
