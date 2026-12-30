"""The winding store: rays through invented rings, read the way villa's fitter reads them."""
import hashlib
import json
from dataclasses import replace

import numpy as np

from turncount.join import NodeSet
from turncount.store import digest, rays_of_window, write_store, write_umbilicus

GAP = 16.0
AXIS = np.array([[0.0, 500.0, 500.0], [400.0, 500.0, 500.0]])


def rings(turns, leave_out=()):
    """Nodes on a spiral around AXIS, about 12 voxels apart, and their answers in two solutions."""
    parts = []
    for turn in turns:
        if turn in leave_out:
            continue
        for z in range(100, 300, 12):
            angle = np.arange(0, 1, 12 / (2 * np.pi * GAP * (turn + 5)))
            radius = GAP * (turn + 5 + angle)
            y, x = np.cos(2 * np.pi * angle), np.sin(2 * np.pi * angle)
            parts.append(np.stack([np.full(len(angle), z), y, x, radius, turn + angle], 1))
    z, y, x, radius, winding = np.concatenate(parts).T
    nodes = NodeSet(
        position=np.stack([z, 500 + radius * x, 500 + radius * y], 1),
        normal=np.stack([np.zeros(len(z)), x, y], 1),
        winding=winding, cluster=np.zeros(len(z), int),
        against=np.zeros(len(z)), trust=np.ones(len(z)),
    )
    return nodes, np.zeros((2, len(z)), int)


def test_every_crossing_is_one_turn_further():
    nodes, answers = rings(range(12))
    rays = rays_of_window(nodes, answers, AXIS, 1, 100, 300)
    assert len(rays) > 50
    for _, direction, place, level in rays:
        assert np.isclose(np.linalg.norm(direction), 1)
        assert (np.diff(level) == 1).all()
        assert np.allclose(np.diff(place), GAP, atol=1.5)


def test_a_missing_sheet_leaves_a_jump_and_not_a_wrong_number():
    nodes, answers = rings(range(12), leave_out=(6,))
    jumps = [step for ray in rays_of_window(nodes, answers, AXIS, 1, 100, 300)
             for step in zip(np.diff(ray[2]), np.diff(ray[3]))]
    assert any(turns == 2 for _, turns in jumps)
    assert all(abs(length - turns * GAP) < 2 for length, turns in jumps)


def test_crossings_that_are_not_sure_next_to_the_start_are_left_out():
    nodes, answers = rings(range(12))
    outer = nodes.winding >= 8
    answers[1, outer] = 1               # the second solution slips by one turn there
    for origin, _, place, level in rays_of_window(nodes, answers, AXIS, 1, 100, 300):
        start = np.hypot(*(origin[1:] - 500)) / GAP - 5
        numbers = start + level
        assert (numbers > 7.9).all() or (numbers < 8.1).all()


def test_a_window_without_a_place_to_start_has_no_rays():
    nodes, answers = rings(range(6))
    assert rays_of_window(nodes, answers, AXIS, 1, 300, 400) == []
    turned = replace(nodes, against=nodes.against + 1)
    assert rays_of_window(turned, answers, AXIS, 1, 100, 300) == []


def test_the_manifest_matches_the_arrays(tmp_path):
    nodes, answers = rings(range(6))
    rays = rays_of_window(nodes, answers, AXIS, 1, 100, 300)
    write_store(tmp_path, rays, {"scroll": "invented"})
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    claimed = manifest.pop("fingerprint")
    assert claimed == digest(manifest)
    arrays = manifest["shards"][0]["arrays"]
    for about in arrays.values():
        file = tmp_path / "shard_0" / about["file"]
        assert hashlib.sha256(file.read_bytes()).hexdigest() == about["sha256"]
        assert list(np.load(file).shape) == about["shape"]
    offsets = np.load(tmp_path / "shard_0" / "crossing_offsets.npy")
    assert offsets[-1] == manifest["num_crossings"] and len(offsets) == manifest["num_rays"] + 1
    assert (np.diff(offsets) >= 2).all()


def test_no_rays_give_an_empty_store(tmp_path):
    write_store(tmp_path, [], {})
    assert json.loads((tmp_path / "manifest.json").read_text())["num_rays"] == 0


def test_the_centre_line_keeps_its_order_of_coordinates(tmp_path):
    write_umbilicus(tmp_path / "umbilicus.json", np.array([[0.0, 1.0, 2.0], [9.0, 8.0, 7.0]]))
    points = json.loads((tmp_path / "umbilicus.json").read_text())["control_points"]
    assert points[1] == {"x": 7.0, "y": 8.0, "z": 9.0, "score": 100}
