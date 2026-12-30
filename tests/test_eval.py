"""The scoring scripts on an invented scroll whose labels are known to be right."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from invented import CENTRE, FRAME, GAP, INNER, save_spiral
from turncount.constraints import write_constraints
from turncount.job import Job
from turncount.join import join_windows, refine_seams
from turncount.solver import repeat_windows, solve_windows

EVAL = Path(__file__).resolve().parents[1] / "eval"


def write_labels(path):
    """Groups of labels from the inside out, at a few angles and heights."""
    groups = {}
    for number, angle in enumerate(np.linspace(0.1, 0.9, 6)):
        points = {}
        for turn in range(7):
            radius = INNER + GAP * (turn + angle)
            y = CENTRE + radius * np.sin(2 * np.pi * angle)
            x = CENTRE + radius * np.cos(2 * np.pi * angle)
            points[str(turn)] = {"p": [x, y, 60.0 + 100 * number], "wind_a": turn}
        groups[str(number)] = {"points": points}
    path.write_text(json.dumps({"collections": groups}))


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    """A run over an invented scroll, with the folder for the labels beside it."""
    folder = tmp_path_factory.mktemp("eval")
    job = Job("PHercParis4", folder / "work", 0, 800)
    save_spiral(job, turns=8)
    solve_windows(job)
    repeat_windows(job)
    join_windows(job)
    refine_seams(job)
    write_constraints(job, FRAME)
    write_labels(folder / "relative_windings.json")
    (folder / "abs_winding.json").write_text('{"collections": {}}')
    return job


def score(script, job):
    """What a scoring script prints about a run."""
    options = ["--work", job.work, "--truth", job.work.parent, "--z1", "800"]
    result = subprocess.run(
        [sys.executable, EVAL / script, *options], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.mark.parametrize("script", ["score_labels.py", "score_chains.py"])
def test_perfect_labels_get_full_marks(finished, script):
    everything = score(script, finished).split("all windows:")[1]
    for distance, pairs in ((1, 36), ("4-8", 36)):
        row = next(line for line in everything.splitlines() if f"{distance} turns apart" in line)
        assert "right 100.0% of the answered (100.0% to 100.0%)" in row
        assert f"{pairs} pairs in 6 groups" in row
        if script == "score_labels.py":
            assert "100.0% of all (100.0% to 100.0%)" in row


def write_patch(folder):
    """One checked patch: a piece of turn 3 that passes angle zero, a point every 5 voxels."""
    winding, height = np.meshgrid(np.linspace(2.9, 3.4, 60), np.arange(100, 300, 5.0))
    radius = INNER + GAP * winding
    y = CENTRE + radius * np.sin(2 * np.pi * winding)
    x = CENTRE + radius * np.cos(2 * np.pi * winding)
    folder.mkdir()
    np.savez(folder / "a.npz", points=np.stack([height, y, x], -1).astype(np.float32))


def test_a_perfect_patch_is_on_one_turn(finished):
    write_patch(finished.work.parent / "patches")
    output = score("score_patches.py", finished)
    assert "every 2nd grid point" in output
    assert "all 1 patches: one turn throughout 100.0%, points on the main turn 100.0%" in output


def test_the_interval_draws_whole_groups(monkeypatch):
    monkeypatch.syspath_prepend(str(EVAL))
    from common import group_interval

    group = np.repeat(np.arange(4), 25)
    good = (group > 0).astype(float)            # one group of four is all wrong
    assert group_interval(good, np.ones(100), group) == "25.0% to 100.0%"
    assert group_interval(good[:25], np.ones(25), group[:25]) == "one group"



def test_a_fair_test_can_give_the_spacing_another_weight(monkeypatch):
    """The settings of both kinds of fit stay as they are, but for the number that is given."""
    import tomllib

    monkeypatch.syspath_prepend(str(EVAL / "fit"))
    from fair_test import changed_text

    for file in ("settings.toml", "baseline.toml"):
        text = (EVAL / "fit" / file).read_text()
        before = tomllib.loads(text)
        for name in ("loss_weight_dense_spacing", "dense_grad_mag_factor"):
            after = tomllib.loads(changed_text(text, name, 0.5))
            assert after["every_fit"].pop(name) == 0.5
            before["every_fit"].pop(name, None)
            after["every_fit"].pop("dense_grad_mag_factor", None)
            assert after["every_fit"] == {
                key: value for key, value in before["every_fit"].items()
                if key != "dense_grad_mag_factor"
            }


def test_a_fair_test_reads_what_a_fit_gets(monkeypatch):
    monkeypatch.syspath_prepend(str(EVAL / "fit"))
    from fair_test import Source, read_source

    assert read_source("a/store") == Source("a/store")
    assert read_source("a/store,lines.json") == Source("a/store", "lines.json")
    assert read_source("a/store,lines.json@600") == Source("a/store", "lines.json", 600)
    assert read_source("@600") == Source(weight=600)
    for wrong in ("", ",lines.json", "store@600,lines.json", "store@", "@-5", "@inf", "a@b/store"):
        with pytest.raises(ValueError):
            read_source(wrong)
