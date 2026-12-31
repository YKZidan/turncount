"""A store cut down to what a second count confirms."""
import json

import numpy as np
import pytest

from turncount.confirm import confirm, confirmed, main
from turncount.store import write_arrays

FACTS = {"artifact_type": "winding_inference_crossings", "format_version": 1,
         "coordinate_order": "zyx", "scroll": "Invented"}


def write(folder, slipped=0, seed=0, turns=10):
    """Flat sheets 12 voxels apart in x, crossed by rays along x. On the first `slipped` rays the
    numbers behind the fifth sheet are one too high."""
    z, y = (a.ravel() for a in np.meshgrid(np.arange(0, 1000, 20.0), np.arange(0, 60, 20.0)))
    rays = len(z)
    level = np.tile(np.arange(turns), (rays, 1))
    level[:slipped, 5:] += 1
    write_arrays(folder, {
        "ray_origin_zyx": np.stack([z, y, np.zeros(rays)], 1).astype(np.float32),
        "ray_step_zyx": np.tile([0, 0, 1], (rays, 1)).astype(np.float32),
        "seed_winding": np.full(rays, seed, np.int16),
        "crossing_t": np.tile(12.0 * np.arange(turns), rays).astype(np.float32),
        "crossing_level": level.ravel().astype(np.int16),
        "crossing_offsets": (turns * np.arange(rays + 1)).astype(np.int64),
    }, FACTS)
    return rays


def test_equal_counts_are_kept_whole(tmp_path):
    write(tmp_path / "a")
    write(tmp_path / "b", seed=7)
    report = confirm(tmp_path / "a", tmp_path / "b", tmp_path / "out")
    assert report["crossings kept"] == 1
    for name in ("crossing_t", "crossing_level", "crossing_offsets", "ray_origin_zyx"):
        assert np.array_equal(np.load(tmp_path / "a" / "shard_0" / f"{name}.npy"),
                              np.load(tmp_path / "out" / "shard_0" / f"{name}.npy"))


def test_a_slip_costs_one_side_of_it(tmp_path):
    write(tmp_path / "a", slipped=1)
    rays = write(tmp_path / "b", seed=7)
    confirm(tmp_path / "a", tmp_path / "b", tmp_path / "out")
    offsets = np.load(tmp_path / "out" / "shard_0" / "crossing_offsets.npy")
    level = np.load(tmp_path / "out" / "shard_0" / "crossing_level.npy")
    assert len(offsets) == rays + 1
    assert offsets[1] == 5 and np.ptp(level[:5]) == 4
    assert (np.diff(offsets)[1:] == 10).all()


def test_the_second_store_needs_one_count(tmp_path, capsys):
    write(tmp_path / "a")
    write(tmp_path / "b")
    assert main([str(tmp_path / n) for n in ("a", "b", "out")]) == 1
    assert "one numbering" in capsys.readouterr().err
    assert not (tmp_path / "out").exists()


def test_where_the_second_count_is_silent_nothing_is_left(tmp_path):
    write(tmp_path / "a")
    write(tmp_path / "b", seed=7, turns=4)
    report = confirm(tmp_path / "a", tmp_path / "b", tmp_path / "out")
    assert report["crossings kept"] == pytest.approx(0.4)
    assert json.loads((tmp_path / "out" / "confirmed.json").read_text()) == report


def test_a_ray_with_one_answer_goes():
    ray = np.array([0, 0, 0, 1, 1, 2])
    level = np.array([0, 1, 2, 0, 1, 0])
    answer = np.array([5, 6, 8, 3, np.nan, 4])
    assert confirmed(ray, level, answer).tolist() == [True, True, False, False, False, False]
