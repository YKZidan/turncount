"""Geometry on the unrolled sheet.

Every node has a place on a strip: its length u along the spiral and its height z. The functions
here measure distances along the sheet, choose between split layers, and blend the tangent planes of
the nodes into a smooth grid of 3D positions over the strip.
"""
from __future__ import annotations

import heapq

import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

from . import settings


def _unit_rows(vectors: np.ndarray, least: float = 1e-6) -> np.ndarray:
    return vectors / np.maximum(np.linalg.norm(vectors, axis=1), least)[:, None]


def spiral_direction(normal: np.ndarray) -> np.ndarray:
    """Unit vectors in the sheet and in the slice, at right angles to the outward normals (zyx)."""
    along = np.stack([np.zeros(len(normal)), normal[:, 2], -normal[:, 1]], 1).astype(np.float64)
    return _unit_rows(along)


def sheet_neighbours(
    position: np.ndarray, normal: np.ndarray, winding: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Pairs of nodes on one turn that lie in each other's tangent plane, and how well they do."""
    pairs = cKDTree(position).query_pairs(settings.LENGTH_REACH, output_type="ndarray")
    a, b = pairs[:, 0], pairs[:, 1]
    pairs = pairs[np.abs(winding[b] - winding[a]) < settings.LENGTH_MAX_TURN]
    a, b = pairs[:, 0], pairs[:, 1]
    way = position[b] - position[a]
    offset = np.maximum(np.abs((way * normal[a]).sum(1)), np.abs((way * normal[b]).sum(1)))
    allowed = settings.LENGTH_OFFSET + settings.LENGTH_OFFSET_SLOPE * np.linalg.norm(way, axis=1)
    flat = offset < allowed
    weight = np.exp(-((offset[flat] / settings.LENGTH_OFFSET) ** 2))
    return pairs[flat].astype(np.int32), weight


def distance_along(position: np.ndarray, normal: np.ndarray, pairs: np.ndarray) -> np.ndarray:
    """Signed distance between linked nodes, measured along the spiral."""
    direction = spiral_direction(normal)
    a, b = pairs[:, 0], pairs[:, 1]
    between = _unit_rows(direction[a] + direction[b])
    return ((position[b] - position[a]) * between).sum(1)


def relax_lengths(
    u: np.ndarray, pairs: np.ndarray, weight: np.ndarray, distance: np.ndarray,
    tied: np.ndarray, tied_u: np.ndarray,
) -> tuple[np.ndarray, float]:
    """Lengths that fit the measured distances in the least-squares sense, started from u.

    The nodes `tied` are pulled towards the lengths `tied_u`. A fixed number of conjugate-gradient
    steps brings in the detail and leaves the large shape as it was. Also returns the remaining
    error of a link.
    """
    a, b = pairs[:, 0], pairs[:, 1]
    n = len(u)
    off_diagonal = coo_matrix(
        (np.concatenate([-weight, -weight]), (np.concatenate([a, b]), np.concatenate([b, a]))),
        (n, n),
    ).tocsr()
    degree = np.bincount(a, weight, n) + np.bincount(b, weight, n) + 1e-6
    residual = np.bincount(b, weight * distance, n) - np.bincount(a, weight * distance, n)
    residual = residual - (degree - 1e-6) * u - off_diagonal @ u
    diagonal = degree.copy()
    np.add.at(diagonal, tied, settings.TIE_WEIGHT)
    np.add.at(residual, tied, settings.TIE_WEIGHT * (tied_u - u[tied]))

    change = np.zeros(n)
    z = residual / diagonal
    direction = z.copy()
    rho = residual @ z
    for _ in range(settings.RELAX_SWEEPS):
        image = diagonal * direction + off_diagonal @ direction
        step = rho / (direction @ image)
        change += step * direction
        residual -= step * image
        z = residual / diagonal
        new_rho = residual @ z
        direction = z + new_rho / rho * direction
        rho = new_rho
    u = u + change
    error = u[b] - u[a] - distance
    return u, float(np.sqrt((weight * error * error).sum() / weight.sum()))


def _count_between(pieces: int, piece: np.ndarray, pairs: np.ndarray) -> coo_matrix:
    """How many of the pairs run between any two pieces, as a sparse symmetric table."""
    a, b = piece[pairs[:, 0]], piece[pairs[:, 1]]
    different = a != b
    a, b = a[different], b[different]
    rows, columns = np.concatenate([a, b]), np.concatenate([b, a])
    return coo_matrix((np.ones(len(rows)), (rows, columns)), (pieces, pieces)).tocsr()


def choose_layer(
    position: np.ndarray, normal: np.ndarray, u: np.ndarray, pairs: np.ndarray, cluster: np.ndarray,
    kept_before: np.ndarray | None = None,
) -> np.ndarray:
    """Picks one surface where papyrus has split and two of them share a place on the strip.

    Grows one continuous surface out of the clusters: always the one best connected to what is
    already kept comes next, unless too much of it lies over or under kept nodes. `kept_before`
    holds 1 and -1 for nodes that the neighbouring window kept and dropped, 0 for the others.
    Returns which nodes are kept.
    """
    _, piece = np.unique(cluster, return_inverse=True)
    count = piece.max() + 1
    size = np.bincount(piece, minlength=count)
    strip = np.stack([u, position[:, 0]], 1)
    close = cKDTree(strip).query_pairs(settings.SPLIT_REACH, output_type="ndarray")
    way = position[close[:, 1]] - position[close[:, 0]]
    apart = np.abs((way * normal[close[:, 0]]).sum(1))
    rivals = close[apart > settings.SPLIT_GAP]

    linked = _count_between(count, piece, pairs)
    clashing = _count_between(count, piece, rivals)
    state = np.zeros(count, np.int8)        # 1 kept, -1 dropped
    score = np.zeros(count)                 # links to kept pieces
    clash = np.zeros(count)                 # rival pairs with kept pieces
    if kept_before is not None:
        score += settings.SPLIT_VOTE * np.bincount(piece, kept_before == 1, count)
        clash += settings.SPLIT_VOTE * np.bincount(piece, kept_before == -1, count)

    def rank(i: int) -> float:
        """Connections decide; size breaks ties and picks the first piece."""
        return float(score[i] + size[i] * 1e-3)

    heap = [(-rank(i), i) for i in range(count)]
    heapq.heapify(heap)
    while heap:
        negative_rank, i = heapq.heappop(heap)
        if state[i] or negative_rank > -rank(i) + 1e-9:     # done, or an entry that is out of date
            continue
        if clash[i] > settings.SPLIT_MAX_CLASH * size[i]:
            state[i] = -1
            continue
        state[i] = 1
        row = slice(linked.indptr[i], linked.indptr[i + 1])
        beside = linked.indices[row]
        score[beside] += linked.data[row]
        for j in beside[state[beside] == 0].tolist():
            heapq.heappush(heap, (-rank(j), j))
        row = slice(clashing.indptr[i], clashing.indptr[i + 1])
        clash[clashing.indices[row]] += np.minimum(clashing.data[row], size[i])

    # where kept pieces still clash, the better connected one wins node by node
    keep = state[piece] == 1
    final_rank = score + size * 1e-3
    a, b = rivals[:, 0], rivals[:, 1]
    both = keep[a] & keep[b] & (piece[a] != piece[b])
    a, b = a[both], b[both]
    keep[np.where(final_rank[piece[a]] < final_rank[piece[b]], a, b)] = False
    return keep


def surface_grid(
    position: np.ndarray, normal: np.ndarray, along: np.ndarray, u: np.ndarray,
    grid_u: np.ndarray, grid_z: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Positions on the lattice grid_z x grid_u, blended from the tangent planes of nearby nodes.

    Returns positions (nan where there is no surface), unit normals, and the nearest node of every
    lattice point (-1 where there is none within reach).
    """
    normal = _unit_rows(normal)
    up = np.cross(normal, along)
    rise = np.where(np.abs(up[:, 0]) < 0.2, np.inf, up[:, 0])
    up = up / rise[:, None]                 # the way up the sheet that gains one slice
    lattice = np.stack(np.meshgrid(grid_u, grid_z), -1).reshape(-1, 2)
    distance, node = cKDTree(np.stack([u, position[:, 0]], 1)).query(
        lattice,
        k=settings.SURFACE_NEIGHBOURS,
        distance_upper_bound=settings.SURFACE_REACH,
        workers=-1,
    )
    found = np.isfinite(distance)
    node = np.where(found, node, 0)

    # where the tangent plane of every neighbour passes the lattice point
    guess = (
        position[node]
        + (lattice[:, None, 0] - u[node])[..., None] * along[node]
        + (lattice[:, None, 1] - position[node, 0])[..., None] * up[node]
    )
    offset = ((guess - guess[:, :1]) * normal[node[:, :1]]).sum(-1)
    # where the papyrus has split, stay on the inner face
    near = found & (distance < np.maximum(distance[:, :1] + 14, 20))
    candidates = np.where(near & (offset > -settings.SURFACE_SPLIT), offset, np.inf)
    inner = candidates.argmin(1)
    rows = np.arange(len(lattice))
    face = np.where(near[rows, inner], offset[rows, inner], 0)[:, None]
    offset = np.abs(offset - face)

    bell = np.zeros_like(distance)
    np.exp(-(distance**2) / (2 * settings.SURFACE_SIGMA**2), where=found, out=bell)
    weight = bell * found * np.exp(-((offset / settings.SURFACE_OFFSET) ** 2)) + 1e-12 * found
    points = (weight[..., None] * guess).sum(1) / np.maximum(weight.sum(1), 1e-30)[:, None]
    normals = _unit_rows((weight[..., None] * normal[node]).sum(1), 1e-9)
    points[~found[:, 0]] = np.nan
    nearest = np.where(found[:, 0], node[:, 0], -1)
    shape = (len(grid_z), len(grid_u))
    return points.reshape(*shape, 3), normals.reshape(*shape, 3), nearest.reshape(shape)


def refine_grid(grid: np.ndarray, factor: int) -> np.ndarray:
    """Fills in `factor` points per step of a grid by blending its four corners."""
    height, width = grid.shape[:2]
    y = np.arange((height - 1) * factor) / factor
    x = np.arange((width - 1) * factor) / factor
    j, i = y.astype(int), x.astype(int)
    down, right = (y - j)[:, None, None], (x - i)[None, :, None]
    upper = (1 - right) * grid[j][:, i] + right * grid[j][:, i + 1]
    lower = (1 - right) * grid[j + 1][:, i] + right * grid[j + 1][:, i + 1]
    return (1 - down) * upper + down * lower
