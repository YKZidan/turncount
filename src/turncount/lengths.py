"""Step `unroll`: one length along the spiral for every node of the scroll.

The scroll is unrolled in bands of a few windows, so that a wrong turn number strains only its own
band. Inside a band the length is measured from node to node and made consistent from coarse to
fine: first the mean length of every turn, then one smooth correction over the height of the band,
then the detail of every window, tied to the windows below and above. A last slow correction makes
windows agree exactly where they meet. On the way, one of two layers is chosen where the papyrus has
split.
"""
from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
from scipy.sparse import block_diag, coo_matrix, csr_matrix, identity
from scipy.sparse.linalg import splu

from . import settings
from .job import Band, Job, match_nodes, need, node_key, run_parallel, save_npz, window_file
from .join import JoinedWindow, joined_windows
from .settings import WINDOW
from .sheet import (
    choose_layer, distance_along, relax_lengths, sheet_neighbours, spiral_direction
)


@dataclass
class StripNodes:
    """Nodes with their final place on the strip."""

    position: np.ndarray
    normal: np.ndarray
    along: np.ndarray       # unit vector in the direction of growing length
    u: np.ndarray           # length along the spiral, in voxels, from 0 at the inner end
    winding: np.ndarray
    trust: np.ndarray

    def __len__(self) -> int:
        return len(self.u)

    def select(self, use: np.ndarray) -> StripNodes:
        return StripNodes(*(values[use] for values in vars(self).values()))


def turn_span(windows: dict[int, JoinedWindow]) -> tuple[int, int]:
    """First and last turn that hold a fair share of the nodes.

    Stray numbers outside are casing, dust and crumbs.
    """
    lowest, count = -2000, 4000
    nodes = np.zeros(count, np.int64)
    for window in windows.values():
        with np.load(window.path) as data:
            turn = window.turns()[window.main[data["cluster"]]]
        nodes += np.bincount(turn - lowest, minlength=count)
    usual = np.percentile(nodes[nodes > 0], 90)
    full = np.flatnonzero(nodes > settings.MIN_TURN_SHARE * usual)
    good = np.zeros(count, bool)
    good[full] = True
    first = last = full[nodes[full].argmax()]
    while good[first - 1]:
        first -= 1
    while good[last + 1]:
        last += 1
    return int(first) + lowest, int(last) + lowest


def measure_window(band: Band, window: JoinedWindow, span: tuple[int, int]) -> bool:
    """Saves the distances between neighbouring nodes of a window. False if it has too few nodes."""
    path = window_file(band.lengths / "links", window.start)
    if path.exists():
        return True
    nodes = window.nodes(span)
    if len(nodes.position) < settings.MIN_LENGTH_NODES:
        return False
    pairs, weight = sheet_neighbours(nodes.position, nodes.normal, nodes.winding)
    with np.load(window.path) as data:
        slices = data["slices"]
    save_npz(
        path,
        pairs=pairs,
        weight=weight.astype(np.float32),
        distance=distance_along(nodes.position, nodes.normal, pairs).astype(np.float32),
        winding=nodes.winding,
        height=nodes.position[:, 0].astype(np.float32),
        slices=slices,
    )
    return True


@dataclass
class MeanLength:
    """Length along the spiral by winding coordinate alone, the same at every height."""

    first_turn: float
    lengths: np.ndarray     # at BINS_PER_TURN places per turn
    direction: float        # +1 if the spiral direction of the normals leads outwards, else -1

    def at(self, winding: np.ndarray) -> np.ndarray:
        bins = (winding - self.first_turn) * settings.BINS_PER_TURN
        return np.interp(bins, np.arange(len(self.lengths)), self.lengths)


def mean_length(links: list[Path]) -> MeanLength:
    """Fits the length per turn as a function of the winding coordinate, over all windows."""
    first, last = np.inf, -np.inf
    for path in links:
        with np.load(path) as data:
            winding = data["winding"]
        first = min(first, np.floor(winding.min()))
        last = max(last, winding.max())
    bins = int((last - first) * settings.BINS_PER_TURN) + 2
    numerator, denominator = np.zeros(bins), np.zeros(bins)
    for path in links:
        with np.load(path) as data:
            pairs, winding, weight, distance = (
                data[name] for name in ("pairs", "winding", "weight", "distance")
            )
        from_, to = winding[pairs[:, 0]], winding[pairs[:, 1]]
        middle = ((from_ + to) / 2 - first) * settings.BINS_PER_TURN
        middle = np.clip(middle, 0, bins - 1).astype(int)
        turned = to - from_
        numerator += np.bincount(middle, weight * distance * turned, bins)
        denominator += np.bincount(middle, weight * turned * turned, bins)
    direction = 1.0 if numerator.sum() > 0 else -1.0
    window = np.ones(settings.BIN_SMOOTHING)
    weight = np.convolve(denominator, window, "same")
    per_turn = np.convolve(direction * numerator, window, "same") / np.maximum(weight, 1e-9)
    usable = (weight > 1e-6) & (per_turn > settings.MIN_TURN_LENGTH)
    per_turn = np.interp(np.arange(bins), np.flatnonzero(usable), per_turn[usable])
    lengths = np.concatenate([[0], np.cumsum(per_turn / settings.BINS_PER_TURN)])
    return MeanLength(float(first), lengths, direction)


@dataclass
class SmoothCorrection:
    """A slowly varying addition to the mean length, given on a grid of height and length."""

    lowest: float           # height of the first row
    values: np.ndarray      # (rows, columns), GRID_UP slices and GRID_ALONG voxels apart

    @staticmethod
    def cells(u: np.ndarray, height: np.ndarray, shape: tuple[int, int]) -> tuple[np.ndarray, ...]:
        """Row and column of the grid cell of every place, and how far into the cell it lies."""
        x, y = u / settings.GRID_ALONG, height / settings.GRID_UP
        column = np.clip(x.astype(int), 0, shape[1] - 2)
        row = np.clip(y.astype(int), 0, shape[0] - 2)
        return row, column, y - row, x - column

    def apply(self, u: np.ndarray, height: np.ndarray) -> np.ndarray:
        """Corrected lengths of nodes with mean length u."""
        values = self.values
        row, column, up, right = self.cells(u, height - self.lowest, values.shape)
        lower = (1 - right) * values[row, column] + right * values[row, column + 1]
        upper = (1 - right) * values[row + 1, column] + right * values[row + 1, column + 1]
        return u + (1 - up) * lower + up * upper


def _stiffness(rows: int, columns: int) -> csr_matrix:
    """Quadratic cost of differences between neighbouring unknowns of the smooth correction."""
    number = np.arange(rows * columns).reshape(rows, columns)
    a = np.concatenate([number[:, :-1].ravel(), number[:-1].ravel()])
    b = np.concatenate([number[:, 1:].ravel(), number[1:].ravel()])
    cost = np.concatenate([
        np.full(rows * (columns - 1), settings.STIFF_ALONG),
        np.full((rows - 1) * columns, settings.STIFF_UP),
    ])
    return coo_matrix(
        (np.concatenate([cost, cost, -cost, -cost]),
         (np.concatenate([a, b, a, b]), np.concatenate([a, b, b, a]))),
        (rows * columns, rows * columns),
    ).tocsr()


def _solve_two_level(matrix: csr_matrix, right: np.ndarray, rows: int, columns: int) -> np.ndarray:
    """Conjugate gradients with a coarse level: one unknown for COARSE_STEP along the spiral."""
    n = rows * columns
    place = np.arange(columns) / settings.COARSE_STEP
    column = place.astype(int)
    part = place - column
    coarse = column[-1] + 2
    one_row = coo_matrix(
        (np.concatenate([1 - part, part]),
         (np.concatenate([np.arange(columns)] * 2), np.concatenate([column, column + 1]))),
        (columns, coarse),
    ).tocsr()
    spread = block_diag([one_row] * rows, format="csr")
    diagonal = matrix.diagonal() + 1e-6
    coarse_solver = splu((spread.T @ matrix @ spread + 1e-6 * identity(coarse * rows)).tocsc())

    def precondition(r: np.ndarray) -> np.ndarray:
        return 0.6 * r / diagonal + spread @ coarse_solver.solve(spread.T @ r)

    x = np.zeros(n)
    residual = right - matrix @ x
    z = precondition(residual)
    direction = z.copy()
    rho = residual @ z
    target = 1e-6 * np.linalg.norm(right)
    for _ in range(1000):
        image = matrix @ direction
        step = rho / (direction @ image)
        x += step * direction
        residual -= step * image
        if np.linalg.norm(residual) < target:
            break
        z = precondition(residual)
        new_rho = residual @ z
        direction = z + new_rho / rho * direction
        rho = new_rho
    return x


def smooth_correction(links: list[Path], mean: MeanLength) -> SmoothCorrection:
    """Least-squares correction of the mean length over the whole range, from every third link."""
    slices = []
    for path in links:
        with np.load(path) as data:
            slices.append(data["slices"])
    lowest, highest = min(s[0] for s in slices), max(s[1] for s in slices)
    columns = int(mean.lengths[-1] / settings.GRID_ALONG) + 2
    rows = int((highest - lowest) / settings.GRID_UP) + 2
    n = rows * columns
    matrix = csr_matrix((n, n))
    right = np.zeros(n)
    for path in links:
        with np.load(path) as data:
            pairs = data["pairs"][::3]
            weight = data["weight"][::3].astype(float)
            distance = data["distance"][::3]
            u = mean.at(data["winding"])
            height = data["height"] - lowest
        row, column, up, along = SmoothCorrection.cells(u, height, (rows, columns))
        corner = np.stack([
            row * columns + column, row * columns + column + 1,
            (row + 1) * columns + column, (row + 1) * columns + column + 1,
        ], 1)
        share = np.stack(
            [(1 - up) * (1 - along), (1 - up) * along, up * (1 - along), up * along], 1
        )
        a, b = pairs[:, 0], pairs[:, 1]
        missing = mean.direction * distance - (u[b] - u[a])
        use = np.abs(missing) < settings.MAX_CORRECTION
        a, b, missing, weight = a[use], b[use], missing[use], weight[use]
        change = coo_matrix(
            (np.concatenate([-share[a], share[b]], 1).ravel(),
             (np.repeat(np.arange(len(a)), 8), np.concatenate([corner[a], corner[b]], 1).ravel())),
            (len(a), n),
        ).tocsr()
        weighted = change.multiply(weight[:, None]).tocsr()
        matrix = matrix + (change.T @ weighted).tocsr()
        right += change.T @ (weight * missing)
    matrix = (matrix + _stiffness(rows, columns)).tocsr()
    values = _solve_two_level(matrix, right, rows, columns).reshape(rows, columns)
    return SmoothCorrection(float(lowest), values)


def _tie_to(
    start: int, side: str, edge: dict, key: np.ndarray, winding: np.ndarray, u: np.ndarray,
    height: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Compares a window with a finished neighbour in the layer they share.

    Returns the correction that bends the window towards the neighbour, spread over the whole
    height so that nothing is squeezed at the seam, and the shared nodes here and there.
    """
    here, there = match_nodes(key, edge["key"])
    same = np.abs(winding[here] - edge["winding"][there]) < settings.SAME_NODE_TURN
    here, there = here[same], there[same]
    if len(here) < settings.TIE_MIN_NODES:
        return None
    width, first = settings.TIE_BIN, u.min()
    bins = int((u.max() - first) / width) + 2
    number = ((u[here] - first) / width).astype(int)
    bell = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    weight = np.convolve(np.bincount(number, minlength=bins).astype(float), bell, "same")
    total = np.convolve(np.bincount(number, edge["u"][there] - u[here], bins), bell, "same")
    difference = total / np.maximum(weight, 1e-9)
    known = weight > 0.5
    difference = np.interp((u - first) / width - 0.5, np.flatnonzero(known), difference[known])
    up = np.clip((height - start) / WINDOW, 0, 1)
    return (1 - up if side == "below" else up) * difference, here, there


def unroll_window(
    band: Band, mean: MeanLength, smooth: SmoothCorrection, span: tuple[int, int],
    window: JoinedWindow,
) -> None:
    """Final lengths of one window: smooth correction, ties to finished neighbours, fine detail."""
    path = window_file(band.lengths, window.start)
    began = time.time()
    start = window.start
    edges = band.lengths / "edges"
    with np.load(window_file(band.lengths / "links", start)) as data:
        pairs, weight, distance, slices = (
            data[name] for name in ("pairs", "weight", "distance", "slices")
        )
    nodes = window.nodes(span)
    n = len(nodes.position)
    height = nodes.position[:, 0]
    key = node_key(nodes.position)
    u = smooth.apply(mean.at(nodes.winding), height)

    # the layer shared with a finished window keeps its lengths there and, unless much speaks
    # against it, its choices between split layers
    bend: np.ndarray | float = 0.0
    tied, tied_u = [np.zeros(0, int)], [np.zeros(0)]
    kept_before = None
    for side, seam in (("below", start), ("above", start + WINDOW)):
        file = edges / f"{seam:05d}-{side}.npz"
        if not file.exists():
            continue
        with np.load(file) as data:
            edge = dict(data)
        tie = _tie_to(start, side, edge, key, nodes.winding, u, height)
        if tie is None:
            continue
        correction, here, there = tie
        bend = bend + correction
        tied.append(here)
        tied_u.append(edge["u"][there])
        if kept_before is None:
            kept_before = np.zeros(n, np.int8)
        kept_before[here] = np.where(edge["keep"][there], 1, -1)

    u, error = relax_lengths(
        u + bend, pairs, weight.astype(float), mean.direction * distance,
        np.concatenate(tied), np.concatenate(tied_u),
    )
    along = spiral_direction(nodes.normal) * mean.direction
    keep = choose_layer(nodes.position, nodes.normal, u, pairs, nodes.cluster, kept_before)

    # what the neighbours need: this window lies above its own first seam and below the next one
    for side, seam, layer in (
        ("above", start, height < start + settings.CELL),
        ("below", start + WINDOW, height >= start + WINDOW),
    ):
        if layer.any():
            save_npz(
                edges / f"{seam:05d}-{side}.npz",
                key=key[layer], u=u[layer], winding=nodes.winding[layer], keep=keep[layer],
            )
    save_npz(
        path,
        position=nodes.position[keep].astype(np.float32),
        normal=nodes.normal[keep].astype(np.float16),
        along=along[keep].astype(np.float16),
        u=u[keep],
        winding=nodes.winding[keep],
        trust=nodes.trust[keep].astype(np.float16),
        slices=slices,
    )
    print(
        f"{band.scroll} {start}: {n} nodes unrolled, {keep.mean():.1%} kept, error of a link "
        f"{error:.2f} voxels, {time.time() - began:.0f} s",
        flush=True,
    )


def _coarse_lengths(
    band: Band, windows: dict[int, JoinedWindow], span: tuple[int, int]
) -> tuple[MeanLength, SmoothCorrection, list[int]] | None:
    """Mean length and smooth correction of a band, kept on disk once they are found.

    None if no window of the band has enough nodes.
    """
    path = band.lengths / "coarse.npz"
    if not path.exists():
        began = time.time()
        starts = [s for s, window in windows.items() if measure_window(band, window, span)]
        if not starts:
            return None
        links = [window_file(band.lengths / "links", start) for start in starts]
        mean = mean_length(links)
        smooth = smooth_correction(links, mean)
        save_npz(
            path, span=span, starts=starts, first_turn=mean.first_turn, lengths=mean.lengths,
            direction=mean.direction, lowest=smooth.lowest, correction=smooth.values,
        )
        low, high = np.percentile(smooth.values, [5, 95])
        print(
            f"{band.scroll} band {band.z0}: {len(starts)} windows, about "
            f"{mean.lengths[-1]:.0f} voxels long, corrected by {low:.0f} to {high:.0f} voxels, "
            f"{time.time() - began:.0f} s",
            flush=True,
        )
    with np.load(path) as data:
        mean = MeanLength(float(data["first_turn"]), data["lengths"], float(data["direction"]))
        smooth = SmoothCorrection(float(data["lowest"]), data["correction"])
        return mean, smooth, data["starts"].tolist()


def _align_windows(band: Band, starts: list[int]) -> None:
    """A last correction per window that varies slowly along the spiral and over the height.

    The unknowns are its values every ALIGN_BIN voxels at the lower and the upper end of every
    window. It is chosen so that nodes in two windows get one length; those that disagree by much
    count less every round.
    """
    windows = []
    for start in starts:
        with np.load(window_file(band.lengths, start)) as data:
            windows.append({k: data[k] for k in ("position", "u", "winding", "slices")})

    # start: every window shifted by the median difference to the one before
    offset = [0.0]
    shared = []
    for below, above in zip(windows[:-1], windows[1:]):
        if below["slices"][1] <= above["slices"][0]:
            offset.append(offset[-1])
            shared.append(None)
            continue
        low, high = match_nodes(node_key(below["position"]), node_key(above["position"]))
        turn_error = np.abs(below["winding"][low] - above["winding"][high])
        same = turn_error < settings.SAME_NODE_TURN
        low, high = low[same], high[same]
        shared.append((low, high))
        shift = np.median(below["u"][low] - above["u"][high]) if len(low) else 0.0
        offset.append(offset[-1] + float(shift))
    for window, shift in zip(windows, offset):
        window["u"] = window["u"] + shift
    lowest = min(window["u"].min() for window in windows)
    highest = max(window["u"].max() for window in windows)
    bins = int((highest - lowest) / settings.ALIGN_BIN) + 2

    def unknown(window: int, end: int, column: np.ndarray) -> np.ndarray:
        return (window * 2 + end) * bins + column

    rows, columns, values, right, weight = [], [], [], [], []
    count = 0

    def add_rows(entries: list[tuple], wanted: np.ndarray, cost: float) -> None:
        """Equations "sum of value * unknown = wanted", one per element of `wanted`."""
        nonlocal count
        for column, value in entries:
            rows.append(np.arange(count, count + len(wanted)))
            columns.append(column)
            values.append(value)
        right.append(wanted)
        weight.append(np.full(len(wanted), cost))
        count += len(wanted)

    for w, pair in enumerate(shared):
        if pair is None or not len(pair[0]):
            continue
        u_low, u_high = windows[w]["u"][pair[0]], windows[w + 1]["u"][pair[1]]
        entries = []
        for u, sign, window, end in ((u_low, 1, w, 1), (u_high, -1, w + 1, 0)):
            place = (u - lowest) / settings.ALIGN_BIN
            column = place.astype(int)
            part = place - column
            entries.append((unknown(window, end, column), sign * (1 - part)))
            entries.append((unknown(window, end, column + 1), sign * part))
        add_rows(entries, u_high - u_low, 1.0)
    nodes = count
    column = np.arange(bins)
    for w in range(len(windows)):
        one = np.ones(bins)
        for end in (0, 1):
            entries = [(unknown(w, end, column[:-1]), one[1:]),
                       (unknown(w, end, column[1:]), -one[1:])]
            add_rows(entries, np.zeros(bins - 1), settings.ALIGN_STIFF_ALONG)
        entries = [(unknown(w, 0, column), one), (unknown(w, 1, column), -one)]
        add_rows(entries, np.zeros(bins), settings.ALIGN_STIFF_UP)

    matrix = coo_matrix(
        (np.concatenate(values), (np.concatenate(rows), np.concatenate(columns))),
        (count, 2 * len(windows) * bins),
    ).tocsr()
    transposed = matrix.T.tocsr()
    squared = transposed.multiply(transposed)
    right, weight = np.concatenate(right), np.concatenate(weight)
    x = np.zeros(matrix.shape[1])
    for _ in range(settings.ALIGN_ROUNDS if nodes else 0):      # one window alone needs nothing
        error = matrix @ x - right
        trust = weight.copy()
        far = np.maximum(np.abs(error[:nodes]), settings.ALIGN_TOLERANCE)
        trust[:nodes] /= far / settings.ALIGN_TOLERANCE
        diagonal = squared @ trust + 1e-9
        residual = -(transposed @ (trust * error))
        z = residual / diagonal
        direction = z.copy()
        rho = residual @ z
        for _ in range(settings.ALIGN_STEPS):
            image = transposed @ (trust * (matrix @ direction)) + 1e-9 * direction
            step = rho / (direction @ image)
            x += step * direction
            residual -= step * image
            z = residual / diagonal
            new_rho = residual @ z
            direction = z + new_rho / rho * direction
            rho = new_rho
    save_npz(
        band.lengths / "aligned.npz",
        correction=x.reshape(len(windows), 2, bins), lowest=lowest, offset=offset, starts=starts,
    )
    if nodes:
        before = np.median(np.abs(right[:nodes]))
        after = np.median(np.abs((matrix @ x - right)[:nodes]))
        print(
            f"{band.scroll} band {band.z0}: lengths of {nodes} nodes in two windows differ by "
            f"{before:.1f} voxels before the last correction and {after:.2f} after it",
            flush=True,
        )


def unroll_band(
    windows: dict[int, JoinedWindow], span: tuple[int, int], band: Band
) -> None:
    """Gives every node of one band its length along the spiral."""
    windows = {start: windows[start] for start in band.starts if start in windows}
    coarse = _coarse_lengths(band, windows, span)
    if coarse is None:
        print(f"{band.scroll} band {band.z0}: too few nodes to unroll", flush=True)
        return
    mean, smooth, starts = coarse
    # every second window on its own, then the ones between them, each tied to its two neighbours:
    # so differences cannot build up over the height
    for odd in (0, 1):
        for start in starts:
            if start // WINDOW % 2 == odd and not window_file(band.lengths, start).exists():
                unroll_window(band, mean, smooth, span, windows[start])
    _align_windows(band, starts)
    for folder in ("links", "edges"):
        shutil.rmtree(band.lengths / folder, ignore_errors=True)


def unroll(job: Job, jobs: int = 1) -> None:
    """Gives every node its length along the spiral, band by band."""
    todo = [band for band in job.bands if not (band.lengths / "aligned.npz").exists()]
    if not todo:
        return
    windows = joined_windows(job.refined, job)
    span = turn_span(windows)
    run_parallel(partial(unroll_band, windows, span), todo, jobs)
    if not any((band.lengths / "aligned.npz").exists() for band in job.bands):
        raise ValueError(
            f"No window of {job.scroll} has {settings.MIN_LENGTH_NODES} nodes on full turns"
        )


def strip_nodes(band: Band, z0: int, z1: int) -> StripNodes | None:
    """Nodes of a band between two slices with their final length, or None if there are none."""
    with np.load(need(band.lengths / "aligned.npz", "unroll")) as data:
        correction, lowest, offset, starts = (
            data[name] for name in ("correction", "lowest", "offset", "starts")
        )
    margin = 30     # slices beyond the range, so that a surface reaches its edge
    found = []
    for w, start in enumerate(starts.tolist()):
        if start >= z1 or start + WINDOW <= z0:
            continue
        with np.load(window_file(band.lengths, start)) as data:
            height = data["position"][:, 0]
            use = (height < start + WINDOW) & (height >= z0 - margin) & (height < z1 + margin)
            first, last = data["slices"]
            u = data["u"][use] + offset[w]
            place = (u - lowest) / settings.ALIGN_BIN
            column = np.clip(place.astype(int), 0, correction.shape[2] - 2)
            part = place - column
            up = (height[use] - first) / max(last - first, 1)
            lower, upper = (
                (1 - part) * correction[w, end, column] + part * correction[w, end, column + 1]
                for end in (0, 1)
            )
            found.append((
                data["position"][use].astype(np.float64), data["normal"][use].astype(np.float64),
                data["along"][use].astype(np.float64),
                u + ((1 - up) * lower + up * upper) - lowest,
                data["winding"][use], data["trust"][use],
            ))
    if not found:
        return None
    return StripNodes(*(np.concatenate(column) for column in zip(*found)))
