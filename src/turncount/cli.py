"""The command line: `turncount STEP SCROLL [options]`."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:       # these need a moment to import, so the functions below do it when needed
    from .job import Job
    from .scroll import Scroll

STEPS = {
    "axis": "find the centre line of a scroll that has no published one",
    "read": "read the scan's predictions and keep nodes and links per window",
    "solve": "number the turns of every window",
    "repeat": "solve every window again with disturbed evidence, to see which numbers are sure",
    "join": "join the windows into one numbering",
    "seams": "solve again where two windows meet",
    "unroll": "give every node its length along the spiral",
    "surfaces": "write one tifxyz surface per turn",
    "constraints": "write winding constraints as VC3D point collections",
    "store": "write the turn numbers in the fitter's default input format",
    "patches": "write the sure parts of all turns as numbered patches for the fitter",
    "check": "write a quality sheet: how well the result agrees with its own evidence",
    "flatten": "lay some turns over many slices flat, as one tifxyz surface",
    "audit": "check finished surfaces: is each one turn away from the next?",
    "picture": "draw the unrolled strip, or a slice with numbered nodes",
    "run": "all steps from reading to the quality sheet; starts where it left off",
}
RUN = ("read", "solve", "repeat", "join", "seams", "unroll", "surfaces", "constraints", "store",
       "check")
WITHOUT_SENSE = ("axis", "read")        # steps whose result does not depend on it


def rolling_direction(text: str) -> int:
    """Reads --sense: CW and ACW as the spiral fitter says it, or 1 and -1."""
    names = {"CW": 1, "1": 1, "+1": 1, "ACW": -1, "-1": -1}
    if text.upper() not in names:
        raise argparse.ArgumentTypeError(f"{text!r} is not CW, ACW, 1 or -1")
    return names[text.upper()]


def make_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("scroll", help="name in the public data, for example PHerc0139")
    common.add_argument("--work", type=Path, default=Path("work"),
                        help="folder for everything that is kept (default: work)")
    common.add_argument("--z0", type=int, default=0,
                        help="first slice, in voxels of the surface prediction (default: 0)")
    common.add_argument("--z1", type=int,
                        help="end of the range (default: the top of the scroll)")
    common.add_argument("--sense", type=rolling_direction, metavar="CW|ACW",
                        help="rolling direction: CW (or 1) if turn numbers grow with the angle "
                             "from +x towards +y, ACW (or -1) if they fall (default: what the "
                             "public metadata says; the right one gives the lower cost in `solve`)")
    common.add_argument("--jobs", type=int, default=2,
                        help="processes for the steps that work window by window (default: 2). For "
                             "windows with over a million nodes each one needs about 3 to 5 GB of "
                             "memory in `solve` and `seams`, and up to 8 GB in `unroll`")

    parser = argparse.ArgumentParser(
        prog="turncount",
        description="Numbers the turns of a rolled papyrus scroll and unrolls it.",
        epilog="Every step needs the ones above it. Files that exist are not made again.",
    )
    steps = parser.add_subparsers(dest="step", required=True, metavar="STEP")
    commands = {
        name: steps.add_parser(name, parents=[common], help=text, description=text.capitalize())
        for name, text in STEPS.items()
    }
    for name in ("read", "run"):
        commands[name].add_argument("--threads", type=int, default=4,
                                    help="threads for finding nodes and links (default: 4)")
        commands[name].add_argument("--axis", type=Path,
                                    help=".npy file with rows of z, y, x (default: the published "
                                         "axis, or the one from `turncount axis`)")
        commands[name].add_argument("--usual-gap", type=float,
                                    help="density integral of a single gap, in turns (default: "
                                         "measured in every window)")
    flat = commands["flatten"]
    flat.add_argument("--turns", type=int, nargs=2, metavar=("FIRST", "LAST"), required=True,
                      help="turns to lay flat, counted from the innermost one")
    flat.add_argument("--slices", type=int, nargs=2, metavar=("FROM", "TO"), required=True,
                      help="slices to cover; whole bands are taken")
    commands["audit"].add_argument(
        "--surfaces", type=Path, metavar="FOLDER", required=True,
        help="folder with one tifxyz folder per turn, named in order from the inside out, in the "
             "voxels of the surface prediction")
    picture = commands["picture"]
    picture.add_argument("--flat", type=Path, metavar="FOLDER",
                         help="draw this surface, written by `flatten`, instead of the strip")
    picture.add_argument("--out", type=Path, required=True, help="image file to write")
    picture.add_argument("--from", dest="u0", type=float, metavar="VOXELS",
                         help="length along the spiral where the drawn part of the strip begins")
    picture.add_argument("--to", dest="u1", type=float, metavar="VOXELS", help="where it ends")
    picture.add_argument("--height", type=int, metavar="Z",
                         help="draw the strip of the band that holds this slice (default: the "
                              "middle one)")
    picture.add_argument("--pixel", type=int, choices=(1, 2, 4, 8), default=1,
                         help="size of a pixel of the strip in voxels (default: 1)")
    picture.add_argument("--ink", metavar="KEY",
                         help="draw a public ink prediction in red over the strip: its folder in "
                              "the open-data bucket, made on the scan of the surfaces")
    picture.add_argument("--ink-only", action="store_true",
                         help="draw the ink in white on black, without the papyrus")
    picture.add_argument("--rotate", action="store_true",
                         help="turn the strip upside down, for scrolls scanned top end first")
    picture.add_argument("--slice", type=int, metavar="Z",
                         help="draw this slice with numbered nodes instead of the strip")
    picture.add_argument("--numbers", action="store_true",
                         help="write the turn numbers on the slice; best for a small square")
    picture.add_argument("--in-order", action="store_true",
                         help="colours that go once from the innermost to the outermost turn of "
                              "the scroll, instead of seven that repeat")
    picture.add_argument("--surfaces", type=Path, nargs="+", metavar="FOLDER",
                         help="draw the outlines of these tifxyz surfaces on the slice instead of "
                              "the nodes")
    picture.add_argument("--corner", type=int, nargs=2, metavar=("Y", "X"), default=(0, 0),
                         help="corner of the drawn square of the slice (default: 0 0)")
    picture.add_argument("--size", type=int, default=1000,
                         help="edge of that square in voxels (default: 1000)")
    return parser


class PublicScroll:
    """Finds the public data of a scroll when it is asked for, and only once."""

    def __init__(self, name: str, work: Path) -> None:
        self.place = name, work
        self.found = None

    def __call__(self) -> Scroll:
        from .scroll import Scroll

        if self.found is None:
            self.found = Scroll(*self.place)
        return self.found


def choose_sense(given: int | None, scroll: PublicScroll) -> int:
    """The rolling direction from the command line or the public metadata, never a guess."""
    from .scroll import SENSE_NAMES

    if given is not None:
        sense, source = given, "as given by --sense"
    else:
        sense = scroll().sense()
        source = f"from the public metadata of volume {scroll().volume}"
    print(f"rolling direction {SENSE_NAMES[sense]} ({sense:+d}), {source}", flush=True)
    return sense


@contextmanager
def timed(job: Job, step: str) -> Iterator[None]:
    """Adds the time that a step takes to the hours kept for the quality sheet."""
    from .job import save_json

    began = time.time()
    try:
        yield
    finally:
        hours = json.loads(job.hours_file.read_text()) if job.hours_file.exists() else {}
        spent = (time.time() - began) / 3600
        hours[step] = round(hours.get(step, 0) + spent, 4)
        save_json(job.hours_file, hours)


def run_step(step: str, options: argparse.Namespace) -> None:
    """Runs one step. The modules are loaded here because they need a moment to import."""
    import numpy as np

    from . import (
        audit, axis, check, constraints, evidence, flatten, join, lengths, patches, pictures,
        solver, store, surfaces,
    )
    from .job import Band, Job

    scroll = PublicScroll(options.scroll, options.work)
    z1 = scroll().surface.shape[0] if options.z1 is None else options.z1
    sense = 1 if step in WITHOUT_SENSE else choose_sense(options.sense, scroll)
    job = Job(options.scroll, options.work, options.z0, z1, sense)

    def read() -> None:
        evidence.read_windows(job, scroll(), options.axis, options.usual_gap, options.threads)

    def strip_band() -> Band:
        middle = (job.z0 + job.z1) // 2 if options.height is None else options.height
        for band in job.bands:
            if band.z0 <= middle < band.z1:
                return band
        raise ValueError(f"Slice {middle} is not between {job.z0} and {job.z1}")

    def draw() -> None:
        if options.ink_only and not options.ink:
            raise ValueError("--ink-only needs --ink")
        if options.slice is not None:
            place = options.slice, *options.corner, options.size
            if options.surfaces:
                image = pictures.draw_outlines(job, *place, options.surfaces)
            else:
                image = pictures.draw_slice(job, *place, options.numbers, options.in_order)
            pictures.save_picture(image, options.out)
            return
        if options.flat is not None:
            values = partial(pictures.draw_sheet, options.flat, scroll(), options.pixel)
        elif options.u0 is None or options.u1 is None:
            raise ValueError("Say what to draw: --flat, --slice, or --from and --to for the strip")
        else:
            values = partial(
                pictures.draw_strip, strip_band(), options.u0, options.u1, options.pixel
            )
        image = pictures.to_grey(values()) if not options.ink_only else None
        if options.ink:
            ink = values(ink=options.ink)
            if options.ink_only:
                image = np.clip(ink, 0, 255).astype("uint8")
            else:
                image = pictures.lay_ink(image, ink)
        if options.rotate:
            image = image[::-1, ::-1]
        pictures.save_picture(image, options.out)

    actions = {
        "axis": lambda: axis.find_axis(job),
        "read": read,
        "solve": lambda: solver.solve_windows(job, options.jobs),
        "repeat": lambda: solver.repeat_windows(job, options.jobs),
        "join": lambda: join.join_windows(job),
        "seams": lambda: join.refine_seams(job, options.jobs),
        "unroll": lambda: lengths.unroll(job, options.jobs),
        "surfaces": lambda: surfaces.write_surfaces(job, scroll().frame, options.jobs),
        "constraints": lambda: constraints.write_constraints(job, scroll().frame),
        "store": lambda: store.write_winding_store(job, scroll().frame.coordinates),
        "patches": lambda: patches.write_patches(job, scroll().frame),
        "check": lambda: check.write_report(job),
        "flatten": lambda: flatten.write_flat(job, scroll().frame, *options.turns, *options.slices),
        "audit": lambda: audit.audit(job, options.surfaces),
        "picture": draw,
    }
    if step != "run":
        actions[step]()
        return
    if options.axis is None and scroll().axis is None:
        print(f"-- axis: {STEPS['axis']}", flush=True)
        axis.find_axis(job)
    for name in RUN:
        print(f"-- {name}: {STEPS[name]}", flush=True)
        with timed(job, name):
            actions[name]()


def main(arguments: list[str] | None = None) -> int:
    """Entry point. Problems that the user can solve are shown as one line."""
    # the processes started here share the cores already, so the libraries below numpy should not
    # start threads of their own; it has to be said before numpy is loaded
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    options = make_parser().parse_args(arguments)
    try:
        run_step(options.step, options)
    except (OSError, ValueError) as error:
        print(f"turncount: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
