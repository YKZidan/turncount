"""One run over one scroll: which slices, which rolling direction, and where every step keeps files.

A step writes under a temporary name and renames the file when it is complete, so an interrupted run
can be started again with the same command: whatever is there is finished and is not made again.
"""
from __future__ import annotations

import ctypes
import json
import os
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid5

import numpy as np

from .settings import BAND, UUID_NAMESPACE, WINDOW


@dataclass(frozen=True)
class Job:
    """The slices z0 to z1 of one scroll.

    `sense` is +1 if the turn number grows with the angle atan2(y, x) and -1 if it falls with it;
    the spiral fitter calls these CW and ACW. Nodes and links do not depend on it and are shared by
    all runs over the same windows; everything else goes into a folder of its own per range and
    sense, so that runs never mix.
    """

    scroll: str
    work: Path
    z0: int
    z1: int
    sense: int = 1

    def __post_init__(self) -> None:
        if self.sense not in (1, -1):
            raise ValueError(f"sense must be 1 or -1, not {self.sense}")
        if not 0 <= self.z0 < self.z1:
            raise ValueError(f"z0 must be at least 0 and below z1, not {self.z0} and {self.z1}")

    @property
    def starts(self) -> list[int]:
        """First slice of every window. Windows are whole: the last one may pass z1."""
        return list(range(self.z0, self.z1, WINDOW))

    @property
    def scroll_folder(self) -> Path:
        return Path(self.work) / self.scroll

    @property
    def folder(self) -> Path:
        direction = "plus" if self.sense > 0 else "minus"
        return self.scroll_folder / f"z{self.z0:05d}-{self.z1:05d}-{direction}"

    @property
    def axis_file(self) -> Path:
        """Axis found by `turncount axis`, used where the scroll has no published one."""
        return self.scroll_folder / "axis.npy"

    def evidence_file(self, start: int) -> Path:
        return self.scroll_folder / "evidence" / f"{start:05d}.npz"

    @property
    def solved(self) -> Path:
        """Windows numbered on their own, and the numbers that join them."""
        return self.folder / "solved"

    @property
    def seams(self) -> Path:
        """New numbers around the places where two windows meet."""
        return self.folder / "seams"

    @property
    def repeats(self) -> Path:
        """Turn numbers of every window, solved again with disturbed evidence."""
        return self.folder / "repeats"

    @property
    def refined(self) -> Path:
        """Joined windows after the second look at the seams."""
        return self.folder / "refined"

    @property
    def lengths(self) -> Path:
        """Nodes with their length along the spiral."""
        return self.folder / "lengths"

    @property
    def surfaces(self) -> Path:
        return self.folder / "surfaces"

    @property
    def constraints(self) -> Path:
        return self.folder / "constraints"

    @property
    def report_file(self) -> Path:
        """The quality sheet that `turncount check` writes."""
        return self.folder / "report.json"

    @property
    def hours_file(self) -> Path:
        """Hours that every step of `turncount run` has taken so far."""
        return self.folder / "hours.json"

    @property
    def bands(self) -> list[Band]:
        """The parts that are unrolled on their own, from the lowest slices up."""
        height = BAND * WINDOW
        return [
            Band(self.scroll, self.work, z, min(z + height, self.z1), self.sense, self)
            for z in range(self.z0, self.z1, height)
        ]


@dataclass(frozen=True)
class Band(Job):
    """A few windows of a run that are unrolled together.

    It uses the turn numbers of the whole run and has its own folders for lengths and surfaces.
    """

    whole: Job | None = None

    @property
    def folder(self) -> Path:
        return self.whole.folder

    @property
    def lengths(self) -> Path:
        return self.folder / "lengths" / f"z{self.z0:05d}"

    @property
    def surfaces(self) -> Path:
        return self.folder / "surfaces" / f"z{self.z0:05d}"


def window_file(folder: Path, start: int) -> Path:
    """File of the window that starts at slice `start`, in any of the folders above."""
    return folder / f"{start:05d}.npz"


def save_npz(path: Path, **arrays: object) -> None:
    """Saves arrays so that the file is either complete or not there."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.stem}.part{os.getpid()}.npz")
    np.savez(partial, **arrays)
    os.replace(partial, path)


def save_json(path: Path, content: object, indent: int | None = 1) -> None:
    """Saves a JSON file so that it is either complete or not there."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.part{os.getpid()}")
    partial.write_text(json.dumps(content, indent=indent))
    os.replace(partial, path)


def content_uuid(*content: object) -> str:
    """An identity that depends on nothing but the content."""
    return str(uuid5(UUID_NAMESPACE, json.dumps(content)))


def need(path: Path, step: str) -> Path:
    """The path itself, or an error that names the step which makes it."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. Run `turncount {step}` with the same options first."
        )
    return path


def give_back_memory() -> None:
    """Returns freed memory to the system where the C library can do that (glibc).

    Without it a process that has read a window keeps some GB, and so does every process that is
    started from it.
    """
    trim = getattr(ctypes.CDLL(None), "malloc_trim", None)
    if trim is not None:
        trim(0)


def run_parallel(function: Callable, items: Iterable, jobs: int) -> None:
    """Calls function(item) for every item, in `jobs` processes.

    The first error of a process ends the step. A process that the system kills is an error too: a
    multiprocessing.Pool would wait for it forever.
    """
    items = list(items)
    if jobs <= 1 or len(items) <= 1:
        for item in items:
            function(item)
        return
    give_back_memory()
    with ProcessPoolExecutor(min(jobs, len(items))) as pool:
        waiting = [pool.submit(function, item) for item in items]
        try:
            for result in as_completed(waiting):
                result.result()
        except BrokenProcessPool:
            raise ChildProcessError(
                f"One of {jobs} processes was killed, probably because memory ran out. Finished "
                f"files are kept: run the same command again with a smaller --jobs."
            ) from None
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise


def node_key(position: np.ndarray) -> np.ndarray:
    """A whole number per node that is the same in every window the node appears in."""
    quarters = np.round(position * 4).astype(np.int64)
    return quarters @ np.array([1 << 40, 1 << 20, 1])


def match_nodes(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Indices of the nodes that two lists of keys have in common."""
    _, in_a, in_b = np.intersect1d(a, b, return_indices=True)
    return in_a, in_b
