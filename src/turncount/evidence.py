"""Step `read`: nodes and links of every window, found in the public volumes and kept on disk."""
from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import _core, settings
from .job import Job, give_back_memory, need, save_npz
from .scroll import Scroll


@dataclass
class SheetLinks:
    """Pairs of nodes that seem to lie on one continuous surface."""

    pairs: np.ndarray       # (n, 2) node numbers
    contact: np.ndarray     # share of the straight way between them that has surface
    support: np.ndarray     # small loops around the link that close, minus twice those that do not


@dataclass
class StepLinks:
    """Pairs of nodes on neighbouring sheets. The way starts at the first node, along its normal."""

    pairs: np.ndarray       # (n, 2) node numbers
    turns: np.ndarray       # +1 outwards, -1 inwards; 2 and -2 where the gap looks like two
    span: np.ndarray        # density integral across the gap, in units of a usual gap
    support: np.ndarray


@dataclass
class Evidence:
    """What one window says about the turns."""

    nodes: np.ndarray       # position zyx, normal zyx, thickness, area, outward cosine, density
    sheet: SheetLinks
    steps: StepLinks
    axis: np.ndarray        # rows of z, y, x
    slices: tuple[int, int]
    usual_gap: float
    gap_given: bool = False     # was the usual gap given by hand rather than measured?

    def save(self, path: Path) -> None:
        """Saves the window. Contact is kept in steps of 1/250 and the span as a 16-bit float."""
        save_npz(
            path,
            nodes=self.nodes.astype(np.float32),
            sheet_pairs=self.sheet.pairs,
            sheet_contact=np.rint(self.sheet.contact * 250).astype(np.uint8),
            sheet_support=self.sheet.support,
            step_pairs=self.steps.pairs,
            step_turns=self.steps.turns,
            step_span=self.steps.span.astype(np.float16),
            step_support=self.steps.support,
            axis=self.axis,
            slices=self.slices,
            usual_gap=self.usual_gap,
            gap_given=self.gap_given,
        )

    @classmethod
    def load(cls, path: Path) -> Evidence:
        with np.load(need(path, "read")) as data:
            contact = (data["sheet_contact"] / 250.0).astype(np.float32)
            span = data["step_span"].astype(np.float32)
            return cls(
                nodes=data["nodes"],
                sheet=SheetLinks(data["sheet_pairs"], contact, data["sheet_support"]),
                steps=StepLinks(data["step_pairs"], data["step_turns"], span, data["step_support"]),
                axis=data["axis"],
                slices=tuple(int(z) for z in data["slices"]),
                usual_gap=float(data["usual_gap"]),
                gap_given="gap_given" in data and bool(data["gap_given"]),
            )


def link_nodes(graph: _core.WindowGraph, usual_gap: float | None = None) -> float:
    """Links the nodes of a window and returns the density integral of a usual gap.

    The density volumes are off by a factor that differs between scrolls. The well supported steps
    show it, and only with it can double gaps be told from single ones. So unless `usual_gap` is
    given, the links are made a few times, each time with the gap measured on the links before.
    """

    def link(gap: float, sweeps: int) -> None:
        graph.find_links(gap, settings.MIN_CONTACT, settings.RADIUS_PULL, sweeps)

    gap = usual_gap
    if gap is None:
        gap = settings.FIRST_USUAL_GAP
        for _ in range(settings.GAP_ROUNDS - 1):
            link(gap, settings.ORIENT_SWEEPS_DRAFT)
            _, turns, span, support = graph.step_links()
            clear = (support >= settings.GAP_MIN_SUPPORT) & (np.abs(turns) == 1)
            if clear.any():
                gap = float(gap * np.median(span[clear]))
    link(gap, settings.ORIENT_SWEEPS)
    return gap


def choose_axis(scroll: Scroll, job: Job, axis_file: Path | None = None) -> np.ndarray:
    """The axis given by hand, or the published one, or the one that `turncount axis` found."""
    if axis_file is not None:
        if not axis_file.exists():
            raise FileNotFoundError(f"There is no axis file {axis_file}")
        return np.load(axis_file)[:, :3]
    if scroll.axis is not None:
        return scroll.axis
    if job.axis_file.exists():
        return np.load(job.axis_file)[:, :3]
    raise FileNotFoundError(
        f"{scroll.name} has no published axis. Run `turncount axis {scroll.name}` first, "
        f"or give one with --axis."
    )


def check_window(job: Job, start: int, axis: np.ndarray, usual_gap: float | None) -> None:
    """Refuses a window on disk that was read with another axis or usual gap than asked for now."""
    path = job.evidence_file(start)
    with np.load(path) as data:
        old_axis, old_gap = data["axis"], float(data["usual_gap"])
        was_given = "gap_given" in data and bool(data["gap_given"])
    if old_axis.shape != axis.shape or not np.allclose(old_axis, axis, atol=settings.SAME_AXIS):
        problem = "another axis"
    elif usual_gap is not None and old_gap != usual_gap:
        problem = f"a usual gap of {old_gap:.3f}, not {usual_gap:g}"
    elif usual_gap is None and was_given:
        problem = f"--usual-gap {old_gap:g}, which is not given now"
    else:
        return
    raise ValueError(
        f"{path} was read with {problem}. Give the same options as then. To start again instead, "
        f"delete {path.parent} and the folders of the runs beside it, which were made from it."
    )


def read_windows(
    job: Job, scroll: Scroll, axis_file: Path | None = None, usual_gap: float | None = None,
    threads: int = 4,
) -> None:
    """Reads every window that is not on disk yet. One window can need several GB of memory."""
    axis = choose_axis(scroll, job, axis_file)
    missing = []
    for start in job.starts:
        if job.evidence_file(start).exists():
            check_window(job, start, axis, usual_gap)
        else:
            missing.append(start)
    if not missing:
        return
    size_z, size_y, size_x = scroll.surface.shape
    for start in missing:
        began = time.time()
        end = min(size_z, start + settings.WINDOW + settings.CELL)
        graph = scroll.window(start, end, axis, threads)
        read = time.time()
        graph.find_nodes(start, end, size_y, size_x, settings.CELL, settings.MIN_NODE_AREA)
        gap = link_nodes(graph, usual_gap)
        evidence = Evidence(
            nodes=graph.nodes(),
            sheet=SheetLinks(*graph.sheet_links()),
            steps=StepLinks(*graph.step_links()),
            axis=axis,
            slices=(start, end),
            usual_gap=gap,
            gap_given=usual_gap is not None,
        )
        del graph
        evidence.save(job.evidence_file(start))
        print(
            f"{job.scroll} {start}: {len(evidence.nodes)} nodes, {len(evidence.sheet.pairs)} sheet "
            f"links, {len(evidence.steps.pairs)} steps, usual gap {gap:.3f}; read in "
            f"{read - began:.0f} s, linked in {time.time() - read:.0f} s",
            flush=True,
        )
        give_back_memory()
