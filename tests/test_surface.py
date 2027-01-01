"""The scores of a surface on a patch, and the thinning of tracks, on made-up data."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1] / "eval" / "fit"))
surface = __import__("pytest").importorskip("surface")
thin_tracks = __import__("pytest").importorskip("thin_tracks")


def sheet():
    """A patch of 20 x 30 points, 10 voxels apart, over the seam where the angle starts again."""
    rows, columns = np.mgrid[:20, :30]
    patch = np.stack([100 + 10 * rows, 500 + 10 * columns, np.full(rows.shape, 50)], -1)
    running = 7.8 + 0.4 * columns.ravel() / 29          # radius in turns: 7.8 to 8.2
    angle = running % 1
    return patch.astype(np.float32), angle, running - angle


def test_a_patch_on_one_turn_over_the_seam():
    patch, angle, _ = sheet()
    on_turn = np.where(angle > 0.5, 7.0, 8.0)           # the numbering steps by one at the seam
    points, near, main, jumps, metres = surface.measure_patch(patch, angle, on_turn,
                                                              np.full(600, 4.0))
    assert (points, near, main, jumps) == (600, 600, 600, 0)
    assert np.isclose(metres, (19 * 30 + 20 * 29) * 10 * 9.6e-6)


def test_a_slip_by_one_turn_is_seen():
    patch, angle, _ = sheet()
    on_turn = np.where(angle > 0.5, 7.0, 8.0)
    on_turn.reshape(20, 30)[:, 25:] += 1                # the last five columns are one turn off
    points, near, main, jumps, _ = surface.measure_patch(patch, angle, on_turn, np.full(600, 9.0))
    assert (points, near, main, jumps) == (600, 0, 500, 20)


def test_thinned_tracks_stay_whole(tmp_path, monkeypatch):
    sizes = np.arange(2, 14)
    position = np.repeat(np.arange(12), sizes)[:, None] * np.ones((1, 3))
    file = tmp_path / "fit" / "z08400" / "tracks.npz"
    file.parent.mkdir(parents=True)
    np.savez(file, position=position, offsets=np.concatenate([[0], np.cumsum(sizes)]),
             family=np.arange(12))
    monkeypatch.setattr(sys, "argv", ["thin", "--work", str(tmp_path), "--slab", "8400"])
    for _ in range(2):                                  # a second call changes nothing
        thin_tracks.main()
        with np.load(file) as kept:
            assert len(kept["family"]) == 4
            lengths = np.diff(kept["offsets"])
            assert (lengths == sizes[kept["family"]]).all()
            assert (kept["position"][:, 0] == np.repeat(kept["family"], lengths)).all()
