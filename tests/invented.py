"""An invented scroll: nodes and links on an Archimedean spiral, made in memory."""
from __future__ import annotations

import numpy as np

from turncount.evidence import Evidence, SheetLinks, StepLinks
from turncount.job import Job
from turncount.scroll import Frame
from turncount.settings import CELL, WINDOW

FRAME = Frame(volume="20260101000000", scale=0.25, voxel_um=10.0)
CENTRE = 500.0      # y and x of the axis
GAP = 20.0          # voxels between two turns
INNER = 60.0        # radius where the spiral begins
PER_TURN = 48       # nodes per turn and layer


def spiral_window(
    start: int, turns: int, wrong_steps: float = 0.0, seed: int = 0
) -> tuple[Evidence, np.ndarray]:
    """One window of the spiral, and the true winding coordinate of every node.

    A share `wrong_steps` of the links to the next sheet claims two turns instead of one.
    """
    rng = np.random.default_rng(seed)
    winding = np.arange(0, turns, 1 / PER_TURN)
    radius = INNER + GAP * winding
    outward = np.stack([
        np.zeros(len(winding)), np.sin(2 * np.pi * winding), np.cos(2 * np.pi * winding)
    ], 1)
    heights = np.arange(start, start + WINDOW + CELL, CELL) + CELL / 2
    layer = len(winding)
    position = np.tile(CENTRE * np.array([0, 1, 1]) + radius[:, None] * outward, (len(heights), 1))
    position[:, 0] = np.repeat(heights, layer)
    nodes = np.zeros((len(position), 10), np.float32)
    nodes[:, :3] = position
    nodes[:, 3:6] = np.tile(outward, (len(heights), 1))

    number = np.arange(len(nodes)).reshape(len(heights), layer)

    def pairs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        return np.stack([a.ravel(), b.ravel()], 1).astype(np.int32)

    sheet = np.concatenate([pairs(number[:, :-1], number[:, 1:]), pairs(number[:-1], number[1:])])
    steps = pairs(number[:, :-PER_TURN], number[:, PER_TURN:])
    span = np.where(rng.random(len(steps)) < wrong_steps, 2.0, 1.0)
    evidence = Evidence(
        nodes=nodes,
        sheet=SheetLinks(sheet, np.ones(len(sheet), np.float32), np.full(len(sheet), 2, np.int8)),
        steps=StepLinks(
            steps, np.ones(len(steps), np.int8), span.astype(np.float32),
            np.full(len(steps), 8, np.int8),
        ),
        axis=np.array([[0.0, CENTRE, CENTRE], [5000.0, CENTRE, CENTRE]]),
        slices=(start, start + WINDOW + CELL),
        usual_gap=1.0,
    )
    return evidence, np.tile(winding, len(heights))


def mirror(evidence: Evidence) -> None:
    """Turns the spiral into one that winds the other way."""
    evidence.nodes[:, 1] = 2 * CENTRE - evidence.nodes[:, 1]
    evidence.nodes[:, 4] *= -1


def save_spiral(job: Job, turns: int, wrong_steps: float = 0.0) -> None:
    """Puts an invented scroll where `turncount read` would leave a real one."""
    for start in job.starts:
        evidence, _ = spiral_window(start, turns, wrong_steps, seed=start)
        if job.sense < 0:
            mirror(evidence)
        evidence.save(job.evidence_file(start))


def spiral_length(turns: float) -> float:
    """Length of the spiral from its inner end, in voxels."""
    winding = np.linspace(0, turns, 20001)
    radius = INNER + GAP * winding
    speed = np.hypot(2 * np.pi * radius, GAP)
    return float(((speed[1:] + speed[:-1]) / 2 * np.diff(winding)).sum())
