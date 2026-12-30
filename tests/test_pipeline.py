"""All steps after reading, on an invented scroll: from links to surfaces and constraints."""
import json
import shutil
from uuid import UUID

import numpy as np
import pytest
from PIL import Image
from scipy.spatial import cKDTree

from invented import (
    CENTRE, FRAME, GAP, INNER, PER_TURN, save_spiral, spiral_length, spiral_window
)
from turncount.audit import audit
from turncount.check import EXPLAINED, write_report
from turncount.constraints import (
    Constraint, drop_repeats, share_agreeing, write_collections, write_constraints
)
from turncount.evidence import SheetLinks
from turncount.job import Job, window_file
from turncount.join import join_windows, joined_windows, refine_seams
from turncount.lengths import strip_nodes, unroll
from turncount.pictures import outlines
from turncount.settings import SURFACE_STEP
from turncount.solver import repeat_windows, solve_windows
from turncount.store import write_winding_store
from turncount.surfaces import read_tifxyz, turn_of_columns, write_surfaces, write_tifxyz

TURNS = 8


def run_all(job):
    solve_windows(job)
    repeat_windows(job)
    join_windows(job)
    refine_seams(job)
    unroll(job)
    write_surfaces(job, FRAME)
    write_constraints(job, FRAME, per_window=100)
    write_report(job)


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    job = Job("Invented", tmp_path_factory.mktemp("work"), 0, 1600)
    save_spiral(job, TURNS, wrong_steps=0.05)
    run_all(job)
    return job


@pytest.fixture(scope="module")
def mirrored(tmp_path_factory):
    """One window of a scroll that winds the other way."""
    job = Job("Invented", tmp_path_factory.mktemp("mirrored"), 0, 400, sense=-1)
    save_spiral(job, TURNS)
    run_all(job)
    return job


def read_collections(job, kind):
    return json.loads((job.constraints / f"{kind}s.json").read_text())["collections"]


def constraint(position, turn):
    return Constraint(
        np.array(position, float), np.array(turn), np.zeros(len(turn)), np.ones(len(turn))
    )


def true_winding(position):
    return (np.hypot(position[:, 1] - CENTRE, position[:, 2] - CENTRE) - INNER) / GAP


def test_windows_are_joined_into_one_numbering(finished):
    for window in joined_windows(finished.refined, finished).values():
        nodes = window.nodes()
        off = nodes.winding - true_winding(nodes.position)
        first = off[0] if window.start == 0 else first
        assert np.abs(off - first).max() < 0.02


def test_length_follows_the_spiral(finished):
    expected = np.array([spiral_length(w) for w in np.linspace(0, TURNS, 200)])
    assert [(band.z0, band.z1) for band in finished.bands] == [(0, 1200), (1200, 1600)]
    for band in finished.bands:
        nodes = strip_nodes(band, band.z0, band.z1)
        off = nodes.u - np.interp(
            true_winding(nodes.position), np.linspace(0, TURNS, 200), expected
        )
        assert np.ptp(off) < 0.01 * spiral_length(TURNS)
        np.testing.assert_allclose(np.linalg.norm(nodes.along, axis=1), 1, atol=0.01)


def test_surfaces_lie_on_the_spiral_one_turn_each(finished):
    total = 0
    turn_at = {}
    for band in finished.bands:
        listed = json.loads((band.surfaces / "turns.json").read_text())
        assert len(listed) in (TURNS, TURNS + 1)
        for entry in listed:
            points, meta = read_tifxyz(band.surfaces / entry["name"])
            points = points[np.isfinite(points[..., 0])]
            winding = true_winding(points)
            angle = np.arctan2(points[:, 1] - CENTRE, points[:, 2] - CENTRE) / (2 * np.pi)
            off = np.abs((winding - angle + 0.5) % 1 - 0.5)
            assert off.max() * GAP < 2                      # voxels off the sheet
            assert np.ptp(winding) < 1.2
            total += meta["area_cm2"]
            # a turn has the same number in every band
            assert turn_at.setdefault(meta["turn"], winding.mean()) == pytest.approx(
                winding.mean(), abs=0.1
            )
    expected = spiral_length(TURNS) * 1600 * (10e-4) ** 2
    assert total == pytest.approx(expected, rel=0.05)


def test_a_surface_meets_a_slice_where_the_sheet_is(finished):
    folder = next(path for path in sorted(finished.bands[0].surfaces.iterdir()) if path.is_dir())
    grid = read_tifxyz(folder)[0].astype(float)
    lines = outlines(grid, 500.0)
    points = np.concatenate(lines)
    assert len(points) > 10
    distance = cKDTree(grid[np.isfinite(grid[..., 0])]).query(
        np.column_stack([np.full(len(points), 500.0), points])
    )[0]
    assert distance.max() < SURFACE_STEP


def test_a_band_with_next_to_nothing_in_it_has_no_turns():
    winding = np.full((60, 40), np.nan)
    winding[3, 5] = 7.5         # one point is too little for a column to have a turn
    assert len(turn_of_columns(winding)) == 0


def test_a_band_of_a_few_rows_is_still_cut_into_turns():
    # what is left at the end of a range can be thinner than the six rows asked for elsewhere
    winding = np.tile(np.linspace(7.05, 9.95, 60), (4, 1))
    winding[0] = np.nan
    assert np.unique(turn_of_columns(winding)).tolist() == [7, 8, 9]


def test_surfaces_with_wrong_numbers_are_found(finished, tmp_path):
    own = sorted(path for path in finished.bands[0].surfaces.iterdir() if path.is_dir())
    # a skipped turn, and one that was made twice
    for number, path in enumerate([own[1], own[2], own[4], own[5], own[5], own[6]]):
        shutil.copytree(path, tmp_path / f"w{number + 7}")      # w10 comes after w9
    audit(finished, tmp_path)
    result = json.loads((finished.folder / "audit.json").read_text())
    pairs = [pair for pair in result["pairs"] if not pair["where_missing"]]
    assert [pair["turns_apart"] for pair in pairs] == [1, 2, 1, 0, 1]
    assert all(max(pair["share"].values()) > 0.95 for pair in result["pairs"])


def test_surfaces_in_other_voxels_are_refused(finished, tmp_path):
    own = sorted(path for path in finished.bands[0].surfaces.iterdir() if path.is_dir())
    for path in own[:3]:
        points, _ = read_tifxyz(path)
        for name, values in zip("zyx", np.moveaxis(np.nan_to_num(points, nan=-1) + 50_000, -1, 0)):
            (tmp_path / path.name).mkdir(exist_ok=True)
            Image.fromarray(values.astype(np.float32)).save(tmp_path / path.name / f"{name}.tif")
    with pytest.raises(ValueError, match="in voxels of the surface prediction"):
        audit(finished, tmp_path)


def test_constraints_name_the_right_turns(finished):
    for name in ("chains", "lines"):
        data = json.loads((finished.constraints / f"{name}.json").read_text())
        assert data["vc_pointcollections_json_version"] == "1"
        assert len(data["collections"]) > 50
        for line in data["collections"].values():
            points = list(line["points"].values())
            position = np.array([point["p"][::-1] for point in points])     # stored as x, y, z
            turn = np.array([point["wind_a"] for point in points])
            assert line["metadata"] == {"winding_is_absolute": False}
            np.testing.assert_allclose(np.diff(true_winding(position)), np.diff(turn), atol=0.15)


@pytest.mark.parametrize("name", ["finished", "mirrored"])
def test_constraints_and_surfaces_count_turns_alike(name, request):
    job = request.getfixturevalue(name)
    band = job.bands[0]
    surface = {}
    for entry in json.loads((band.surfaces / "turns.json").read_text()):
        points, meta = read_tifxyz(band.surfaces / entry["name"])
        assert entry["turn"] == meta["turn"] == int(entry["name"][-3:])
        surface[meta["turn"]] = cKDTree(points[np.isfinite(points[..., 0])])
    assert min(surface) in (0, 1)       # mirrored, turn 0 holds only the very first nodes
    checked = 0
    for kind in ("chain", "line"):
        for constraint in read_collections(job, kind).values():
            points = list(constraint["points"].values())
            if kind == "chain":     # past angle zero the later points may be one off
                points = points[:1]
            for point in points:
                position = np.array(point["p"][::-1])
                if position[0] < band.z1 and point["wind_a"] in surface:
                    # the next turn is 20 voxels away, a point of the grid at most 14 or, at the
                    # end of a turn, a little more
                    assert surface[point["wind_a"]].query(position)[0] < 18
                    checked += 1
    assert checked > 500


def test_points_as_arrays_match_the_collections(finished):
    with np.load(finished.constraints / "constraints.npz") as data:
        points = dict(data)
    assert set(points) == {"position", "turn", "constraint", "kind", "against", "agree"}
    assert (points["agree"] == 1).all()
    assert ((points["against"] >= 0) & (points["against"] < 0.05)).all()
    for number, kind in enumerate(("chain", "line")):
        for constraint in list(read_collections(finished, kind).values())[::17]:
            of_kind = points["kind"] == number
            here = of_kind & (points["constraint"] == int(constraint["name"].split("-")[1]))
            entries = list(constraint["points"].values())
            assert points["turn"][here].tolist() == [entry["wind_a"] for entry in entries]
            np.testing.assert_allclose(
                points["position"][here][:, ::-1], [entry["p"] for entry in entries], atol=0.01
            )


def test_every_result_has_an_identity_of_its_own(finished, tmp_path):
    found = [
        constraint["uuid"]
        for kind in ("chain", "line") for constraint in read_collections(finished, kind).values()
    ]
    found += [
        json.loads(file.read_text())["uuid"] for file in finished.surfaces.glob("z*/*/meta.json")
    ]
    assert all(str(UUID(text)) == text for text in found)
    assert len(set(found)) == len(found)
    # the same content written again, elsewhere, is the same thing
    again = constraint([[1, 2, 3], [4, 5, 6]], [0, 1])
    names = []
    for folder in ("a", "b"):
        write_collections(tmp_path / folder / "lines.json", [again], "line", "Invented", FRAME)
        written = json.loads((tmp_path / folder / "lines.json").read_text())
        names.append(written["collections"]["1"]["uuid"])
    assert names[0] == names[1]


def test_a_line_is_written_once():
    line = constraint([[1, 2, 3], [4, 5, 6]], [0, 1])
    other = constraint([[1, 2, 3], [4, 5, 7]], [0, 1])
    assert drop_repeats([line, other, line]) == [line, other]


def test_a_window_with_few_chains_still_gives_its_lines(mirrored, monkeypatch, tmp_path):
    monkeypatch.setattr("turncount.constraints.follow_chains", lambda outer: [])
    monkeypatch.setattr(Job, "constraints", tmp_path)
    write_constraints(mirrored, FRAME)
    assert len(read_collections(mirrored, "line")) > 50
    assert not read_collections(mirrored, "chain")


def test_the_report_adds_up(finished):
    report = json.loads(finished.report_file.read_text())
    assert report["sense"] == "CW"
    assert report["nodes"] == TURNS * PER_TURN * 80
    assert report["turns"] == TURNS
    assert report["in_main_part"] == 1
    assert report["shared_nodes_agree"] == {"mean": 1, "worst": 1}
    assert report["sheet_links_against"] == 0
    assert report["steps_against"] == pytest.approx(0.05, abs=0.01)     # the wrong ones
    assert 0 < report["evidence_against"] < 0.05
    assert 0.85 < report["in_clean_steps"] < 0.95       # a wrong step can leave two nodes out
    assert report["area_cm2"] == pytest.approx(spiral_length(TURNS) * 1600 * 1e-6, rel=0.05)
    assert report["surface_points"] > 0.9 * report["area_cm2"] / (400 * 1e-6)
    assert report["chains"] == len(read_collections(finished, "chain"))
    assert report["lines"] == len(read_collections(finished, "line"))
    assert set(EXPLAINED) <= set(report)


def test_collections_have_the_format_of_vc3d(tmp_path):
    constraints = [
        constraint([[1, 2, 3.456], [4, 5, 6]], [0, 1]),
        constraint([[7, 8, 9]], [5]),
    ]
    write_collections(tmp_path / "a.json", constraints, "line", "Invented", FRAME)
    written = json.loads((tmp_path / "a.json").read_text())
    for collection in written["collections"].values():
        UUID(collection.pop("uuid"))
    assert written == {
        "vc_pointcollections_json_version": "1",
        "coordinates": {"volume_uuid": "20260101000000", "scale_factor": 0.25},
        "collections": {
            "1": {
                "name": "line-0",
                "color": [0.0, 0.7, 0.6],
                "metadata": {"winding_is_absolute": False},
                "points": {
                    "1": {"creation_time": 0, "p": [3.46, 2.0, 1.0], "wind_a": 0.0},
                    "2": {"creation_time": 0, "p": [6.0, 5.0, 4.0], "wind_a": 1.0},
                },
            },
            "2": {
                "name": "line-1",
                "color": [0.0, 0.7, 0.6],
                "metadata": {"winding_is_absolute": False},
                "points": {"3": {"creation_time": 0, "p": [9.0, 8.0, 7.0], "wind_a": 5.0}},
            },
        },
    }


def test_tifxyz_can_be_read_back(tmp_path):
    z, x = np.meshgrid(np.arange(100, 200, 20.0), np.arange(40, 160, 20.0), indexing="ij")
    points = np.stack([z, np.full(z.shape, 70.0), x], -1).astype(np.float32)
    points[0, 0] = np.nan
    write_tifxyz(tmp_path / "patch", points, np.zeros(z.shape), "Invented", FRAME, turn=3)
    read, meta = read_tifxyz(tmp_path / "patch")
    np.testing.assert_array_equal(read, points)
    assert meta["format"] == "tifxyz"
    assert meta["scale"] == [0.05, 0.05]
    assert meta["turn"] == 3
    assert meta["bbox"] == [[40, 70, 100], [140, 70, 180]]
    assert meta["area_vx2"] == pytest.approx((4 * 5 - 1) * 400)
    assert meta["area_cm2"] == pytest.approx((4 * 5 - 1) * 400 * 1e-6)
    assert meta["name"] == "patch"
    assert str(UUID(meta["uuid"])) == meta["uuid"]
    assert meta["voxel_size_um"] == 10
    assert meta["coordinates"] == {"volume_uuid": "20260101000000", "scale_factor": 0.25}
    assert list(tmp_path.iterdir()) == [tmp_path / "patch"]
    assert sorted(p.name for p in (tmp_path / "patch").iterdir()) == [
        "meta.json", "trust.tif", "x.tif", "y.tif", "z.tif"
    ]


def test_finished_steps_are_not_run_again(finished):
    files = [path for path in finished.folder.rglob("*") if path.is_file()]
    before = {path: path.stat().st_mtime_ns for path in files}
    run_all(finished)
    after = [path for path in finished.folder.rglob("*") if path.is_file()]
    assert {path: path.stat().st_mtime_ns for path in after} == before


def test_an_interrupted_run_ends_with_the_same_result(finished, tmp_path):
    """Files are missing as if the run had been stopped; the rest is made again, two at a time."""
    job = Job("Invented", tmp_path, 0, 1600)
    save_spiral(job, TURNS, wrong_steps=0.05)
    solve_windows(job, jobs=2)
    window_file(job.solved, 400).unlink()
    solve_windows(job, jobs=2)
    repeat_windows(job)
    join_windows(job)
    refine_seams(job, jobs=2)
    unroll(job, jobs=2)
    (job.bands[0].lengths / "aligned.npz").unlink()
    unroll(job, jobs=2)
    ours, theirs = (strip_nodes(j.bands[0], 0, 1200) for j in (job, finished))
    np.testing.assert_array_equal(ours.position, theirs.position)
    np.testing.assert_allclose(ours.u, theirs.u)


def test_a_missing_step_is_named(tmp_path):
    job = Job("Invented", tmp_path, 0, 400)
    with pytest.raises(FileNotFoundError, match="turncount read"):
        solve_windows(job)
    with pytest.raises(FileNotFoundError, match="turncount solve"):
        join_windows(job)
    with pytest.raises(FileNotFoundError, match="turncount unroll"):
        strip_nodes(job.bands[0], 0, 400)


def test_repeats_show_where_the_numbers_are_a_guess(tmp_path):
    """Beyond turn 4 the sheet is torn. Seven steps lead over the tear, and four of them are
    wrong but count less."""
    job = Job("Invented", tmp_path, 0, 400)
    evidence, winding = spiral_window(0, TURNS)
    outside = winding >= 4
    torn = outside[evidence.sheet.pairs].sum(1) == 1
    evidence.sheet = SheetLinks(
        evidence.sheet.pairs[~torn], evidence.sheet.contact[~torn], evidence.sheet.support[~torn]
    )
    over = np.flatnonzero(outside[evidence.steps.pairs].sum(1) == 1)
    evidence.steps.support[over] = -4       # says nothing
    evidence.steps.support[over[[0, 200, 400]]] = 10
    evidence.steps.support[over[[100, 300, 500, 700]]] = 14
    evidence.steps.span[over[[100, 300, 500, 700]]] = 2.0
    evidence.save(job.evidence_file(0))
    run_all(job)
    window = joined_windows(job.refined, job)[0]
    answers = window.other_answers()
    turn_apart = np.arange(len(winding) - PER_TURN)
    agree = share_agreeing(answers, turn_apart, turn_apart + PER_TURN)
    crosses = outside[turn_apart + PER_TURN] != outside[turn_apart]
    assert (agree[~crosses] == 1).all()
    assert agree[crosses].max() < 1


def test_a_store_comes_with_its_settings_and_the_centre_line(finished):
    write_winding_store(finished, None)
    told = json.loads((finished.folder / "store_settings.json").read_text())
    assert told["loss_weight_dense_spacing"] > 12       # the fitter's default hardly counts
    manifest = json.loads((finished.folder / "winding_inference" / "manifest.json").read_text())
    assert manifest["num_rays"] > 0 and manifest["num_crossings"] > manifest["num_rays"]
    assert (finished.folder / "umbilicus.json").exists()
    assert (finished.folder / "outer_shell" / "x.tif").exists()     # the fitter stops without one
