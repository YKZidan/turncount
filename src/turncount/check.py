"""Step `check`: a quality sheet of a finished run, for scrolls on which nothing is known by hand.

None of these numbers says how many turn numbers are right. They say how well the result agrees with
its own evidence, so they show which scrolls and settings to look at first, next to one whose turns
are known.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .constraints import KINDS, window_steps
from .job import Job, need, save_json
from .join import joined_windows, shared_agreement
from .lengths import turn_span
from .scroll import SENSE_NAMES, angles
from .settings import WINDOW
from .solver import weigh_links

EXPLAINED = {
    "nodes": "pieces of sheet that were numbered",
    "turns": "turns that hold a fair share of the nodes",
    "in_main_part": "share of the nodes in the one connected part that is exported",
    "sheet_links_against": "share of the same-sheet links that go against the numbers",
    "steps_against": "share of the next-sheet links that do; many of them weigh nothing",
    "evidence_against": "the same for all links together, by weight",
    "shared_nodes_agree": "share of the nodes in two windows with one number in both, before the "
                          "seams are solved again: mean over all pairs of windows, and the worst",
    "trust": "mean trust of the nodes: how often a node keeps its number next to those around it "
             "when the evidence is disturbed",
    "surely_numbered": "share of the nodes with a trust of at least 0.95",
    "in_clean_steps": "share of the nodes that a clean step joins to the next sheet inwards or "
                      "outwards; chains are made of these",
    "surface_points": "points on the exported surfaces",
    "area_cm2": "their area",
    "chains": "number of exported chains",
    "lines": "number of exported lines",
    "hours": "time taken by each step of `turncount run`",
}


def _count_links(job: Job) -> dict[str, float]:
    """What is counted window by window: nodes, and links that go against the numbers."""
    nodes = main_nodes = clean_nodes = 0
    wrong, links = np.zeros(2), np.zeros(2)         # sheet links and steps
    wrong_weight = weight = trust = 0.0
    sure_nodes = 0
    for window in joined_windows(job.refined, job).values():
        evidence, outer, main = window_steps(job, window)
        # the layer shared with the next window is counted there
        inside = evidence.nodes[:, 0] < window.start + WINDOW
        clean = outer >= 0
        clean[outer[clean]] = True
        nodes += int(inside.sum())
        main_nodes += int((inside & main).sum())
        clean_nodes += int((inside & main & clean).sum())
        share = window.trust()[inside & main]
        trust += float(share.sum())
        sure_nodes += int((share >= 0.95).sum())

        angle = angles(evidence.nodes, evidence.axis)
        found = weigh_links(evidence.sheet, evidence.steps, angle, job.sense)
        against = found.error(window.turns()) != 0
        for kind in (0, 1):
            wrong[kind] += (against & (found.is_step == kind)).sum()
            links[kind] += (found.is_step == kind).sum()
        wrong_weight += float(found.weight[against].sum())
        weight += float(found.weight.sum())
    return {
        "nodes": nodes,
        "in_main_part": main_nodes / max(nodes, 1),
        "sheet_links_against": wrong[0] / max(links[0], 1),
        "steps_against": wrong[1] / max(links[1], 1),
        "evidence_against": wrong_weight / max(weight, 1e-6),
        "trust": trust / max(main_nodes, 1),
        "surely_numbered": sure_nodes / max(main_nodes, 1),
        "in_clean_steps": clean_nodes / max(main_nodes, 1),
    }


def _list_surfaces(job: Job) -> list[dict]:
    """The entries of all lists of turns."""
    files = [band.surfaces / "turns.json" for band in job.bands]
    if not any(file.exists() for file in files):
        need(files[0], "surfaces")
    return [turn for file in files if file.exists() for turn in json.loads(file.read_text())]


def make_report(job: Job) -> dict:
    """Collects the numbers of a finished run."""
    surfaces = _list_surfaces(job)
    with np.load(need(job.constraints / "constraints.npz", "constraints")) as data:
        numbers = {
            name: len(np.unique(data["constraint"][data["kind"] == kind]))
            for kind, name in enumerate(KINDS)
        }
    agree = shared_agreement(joined_windows(job.solved, job))
    first, last = turn_span(joined_windows(job.refined, job))
    report = _count_links(job)
    report = {
        "scroll": job.scroll,
        "slices": [job.z0, job.z1],
        "sense": SENSE_NAMES[job.sense],
        "windows": len(joined_windows(job.refined, job)),
        "turns": last - first + 1,
        **{key: round(value, 4) for key, value in report.items()},
        "shared_nodes_agree": {
            "mean": round(float(np.mean(agree)), 4), "worst": round(min(agree), 4)
        } if agree else None,
        "surfaces": len(surfaces),
        "surface_points": sum(turn["points"] for turn in surfaces),
        "area_cm2": round(sum(turn["area_cm2"] for turn in surfaces), 1),
        "chains": numbers["chain"],
        "lines": numbers["line"],
        "hours": json.loads(job.hours_file.read_text()) if job.hours_file.exists() else None,
    }
    return {**report, "what_they_mean": EXPLAINED}


def write_report(job: Job) -> Path:
    """Writes report.json, unless it is there, and prints the main numbers."""
    if not job.report_file.exists():
        save_json(job.report_file, make_report(job))
    report = json.loads(job.report_file.read_text())
    agree = report["shared_nodes_agree"]
    print(
        f"{report['scroll']}: {report['nodes']} nodes on {report['turns']} turns, "
        f"{report['in_main_part']:.1%} in the main part, {report['evidence_against']:.1%} of the "
        f"evidence against the numbers, {report['in_clean_steps']:.1%} of the nodes in clean steps"
        + (f", {agree['mean']:.1%} of the shared nodes agree between windows" if agree else "")
        + f". Written to {job.report_file}",
        flush=True,
    )
    return job.report_file
