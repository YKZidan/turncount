"""What can go wrong around the method: killed processes, a lost network, options that changed."""
import json
import os
import signal
from pathlib import Path

import numpy as np
import pytest
import urllib3

from invented import save_spiral
from turncount import cli, volumes
from turncount.evidence import Evidence, choose_axis, read_windows
from turncount.job import Job, run_parallel
from turncount.scroll import Scroll
from turncount.volumes import ZarrArray, fetch, load_slab

VOLUME = "20260101000000"


def killed_at_two(folder: Path, number: int) -> None:
    if number == 2:
        os.kill(os.getpid(), signal.SIGKILL)
    (folder / str(number)).touch()


def fails_at_two(number: int) -> None:
    if number == 2:
        raise ValueError("two")


class KilledAtTwo:
    """The first of the functions above with its folder, in a form that a process can receive."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def __call__(self, number: int) -> None:
        killed_at_two(self.folder, number)


def test_a_killed_process_ends_the_step(tmp_path):
    with pytest.raises(ChildProcessError, match="smaller --jobs"):
        run_parallel(KilledAtTwo(tmp_path), range(6), jobs=2)


def test_an_error_in_a_process_is_passed_on():
    with pytest.raises(ValueError, match="two"):
        run_parallel(fails_at_two, range(6), jobs=2)


def test_problems_are_shown_as_one_line(monkeypatch, capsys):
    def fail(step, options):
        raise ChildProcessError("killed")

    monkeypatch.setattr(cli, "run_step", fail)
    assert cli.main(["solve", "Invented"]) == 1
    assert capsys.readouterr().err == "turncount: killed\n"


def bare_scroll(folder: Path) -> Scroll:
    """A scroll of which only the name and the volume are known."""
    scroll = Scroll.__new__(Scroll)
    scroll.name, scroll.volume, scroll.cache = "Invented", VOLUME, folder
    scroll.axis = np.array([[0.0, 500, 500], [5000, 500, 500]])
    return scroll


def serve_flags(monkeypatch, top_to_bottom, left_handed) -> None:
    """Lets the public metadata say these two things about the volume."""
    properties = {
        "z_direction_is_top_to_bottom": top_to_bottom, "left_handed_coordinates": left_handed
    }
    metadata = {"samples": {"Invented": {"volumes": {VOLUME: {"properties": properties}}}}}
    monkeypatch.setattr(volumes, "fetch", lambda url: json.dumps(metadata).encode())


@pytest.mark.parametrize("top_to_bottom, left_handed, sense", [
    (False, False, 1), (True, False, -1), (False, True, -1), (True, True, 1),
])
def test_the_rolling_direction_comes_from_the_metadata(
    monkeypatch, tmp_path, capsys, top_to_bottom, left_handed, sense
):
    serve_flags(monkeypatch, top_to_bottom, left_handed)
    scroll = cli.PublicScroll("Invented", tmp_path)
    scroll.found = bare_scroll(tmp_path)
    assert cli.choose_sense(None, scroll) == sense
    assert f"from the public metadata of volume {VOLUME}" in capsys.readouterr().out
    assert cli.choose_sense(-sense, scroll) == -sense       # the command line wins
    assert "as given by --sense" in capsys.readouterr().out


@pytest.mark.parametrize("flags", [(None, False), (True, None)])
def test_an_unknown_rolling_direction_is_an_error(monkeypatch, tmp_path, flags):
    serve_flags(monkeypatch, *flags)
    with pytest.raises(ValueError, match="solve.*lower costs"):
        bare_scroll(tmp_path).sense()
    serve_flags(monkeypatch, True, False)       # filled in later: asked again
    assert bare_scroll(tmp_path).sense() == -1


def test_the_rolling_direction_has_two_spellings():
    parser = cli.make_parser()
    for text, sense in (("CW", 1), ("acw", -1), ("1", 1), ("-1", -1)):
        assert parser.parse_args(["solve", "Invented", "--sense", text]).sense == sense
    assert parser.parse_args(["solve", "Invented"]).sense is None
    with pytest.raises(SystemExit):
        parser.parse_args(["solve", "Invented", "--sense", "2"])


def test_windows_read_with_other_options_are_refused(tmp_path):
    job = Job("Invented", tmp_path, 0, 400)
    save_spiral(job, turns=3)
    scroll = bare_scroll(tmp_path)
    read_windows(job, scroll)           # nothing to do
    with pytest.raises(ValueError, match="usual gap of 1.000, not 1.4"):
        read_windows(job, scroll, usual_gap=1.4)
    scroll.axis = scroll.axis + 1
    with pytest.raises(ValueError, match="another axis"):
        read_windows(job, scroll)
    axis_file = tmp_path / "axis.npy"
    np.save(axis_file, scroll.axis - 1)
    read_windows(job, scroll, axis_file)        # the old axis, given by hand

    evidence = Evidence.load(job.evidence_file(0))
    evidence.gap_given = True
    evidence.save(job.evidence_file(0))
    read_windows(job, scroll, axis_file, usual_gap=1.0)
    with pytest.raises(ValueError, match="--usual-gap 1, which is not given now"):
        read_windows(job, scroll, axis_file)


def test_a_missing_axis_file_is_an_error(tmp_path):
    job = Job("Invented", tmp_path, 0, 400)
    save_spiral(job, turns=3)
    with pytest.raises(FileNotFoundError, match="no axis file"):
        read_windows(job, bare_scroll(tmp_path), tmp_path / "nothing.npy")
    with pytest.raises(FileNotFoundError, match="no axis file"):
        choose_axis(bare_scroll(tmp_path), job, tmp_path / "nothing.npy")


class Answers:
    """Stands in for the connection pool."""

    def __init__(self, status: int = 200, data: bytes = b"", error: Exception | None = None):
        self.status, self.data, self.error = status, data, error

    def request(self, method, url):
        if self.error:
            raise self.error
        return self


def test_only_a_404_means_that_nothing_is_there(monkeypatch):
    monkeypatch.setattr(volumes, "_connections", Answers(404))
    assert fetch("https://example.org/a") is None
    for status in (403, 500):
        monkeypatch.setattr(volumes, "_connections", Answers(status))
        with pytest.raises(OSError, match=f"HTTP {status}"):
            fetch("https://example.org/a")


def test_a_lost_connection_is_one_line(monkeypatch):
    lost = urllib3.exceptions.MaxRetryError(None, "/a", OSError("no route"))
    monkeypatch.setattr(volumes, "_connections", Answers(error=lost))
    with pytest.raises(OSError, match="cannot be read: no route") as caught:
        fetch("https://example.org/a")
    assert "\n" not in str(caught.value)


def test_a_listed_chunk_has_to_be_there(monkeypatch):
    array = ZarrArray.__new__(ZarrArray)
    array.key, array.separator, array.codec = "a", "/", None
    array.shape, array.chunks, array.grid = (8, 8, 8), (8, 8, 8), (1, 1, 1)
    monkeypatch.setattr(volumes, "_connections", Answers(404))
    monkeypatch.setattr(volumes, "list_all", lambda prefix: [])
    assert load_slab(array, 0, 8)[0] == [None]
    monkeypatch.setattr(volumes, "list_all", lambda prefix: ["a/0/0/0"])
    with pytest.raises(OSError, match="is in the list of files"):
        load_slab(array, 0, 8)
