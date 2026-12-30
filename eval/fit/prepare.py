"""Gets the public inputs of one slab and makes the constraint files of the test.

Downloaded from the spiral dataset of PHercParis4 in the open-data bucket of the challenge, about
2 GB in all. 1.2 GB stay on disk for the first slab, and 0.8 GB for every further one:

  labels        turn numbers and same-turn points placed by hand, and the axis        2.5 MB
  outer shell   the outside of the scroll as a surface                                 11 MB
  fibers        645 fibers traced by hand, of which only the points are kept          290 MB
  tracks        index of 19.7 million surface tracks                                  340 MB
                ... and those that lie completely in the slab, in pieces              900 MB
  fields        direction of the sheets and density of turns (lasagna), slab only     470 MB
  rays          the published winding inference, only with --rays                     170 MB

Constraint files, all in the same format (VC3D point collections with relative turn numbers):

  lines         lines.json of a run of turncount, the lines that lie in the slab
  count         the crude control: the k-th surface met on a straight ray from the axis gets the
                number k. Same angles and heights as the lines, but no links, no solver, no density.
                Needs the evidence files of the run.
  labels        hand-made: every other group of labels, the rest is held out for the scoring
  fibers        hand-made: the published fiber traces, as lines of points on one turn each. These
                have no turn numbers, so they only tie a turn to itself
  inference     the published winding inference as lines: every ray, with its crossings numbered from
                the inside out. This gives the challenge's own turn counts the same loss and the same
                weight as turncount's lines

The run of turncount is found with --work, --run-z0 and --run-z1. Without them it is a run over
just the slab: turncount run PHercParis4 --z0 15200 --z1 15600. Files that exist are kept.
"""
from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import urllib3
from slab import (
    Line, Slab, longest_part_inside, numbered_labels, options, write_collections
)

from turncount import settings
from turncount.job import Job, need, save_npz

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
DATASET = "PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150/"
LABELS = ("relative_windings.json", "same_windings.json", "umbilicus.json")
SHELL = ("meta.json", "x.tif", "y.tif", "z.tif")
FIBER_SCALE = 4             # fibers are in voxels of the full scan, everything else in level 2
TRACKS = "tracks/2um_ds2_ps256_surf_v2.dbm.vctracks/"
TRACK_INDEX = ("family_codes.i8", "offsets.i64", "z_bounds.i32")
POINT_BYTES = 12            # a point of a track is three 32-bit whole numbers, zyx
TRACK_GAP = 50_000          # bytes between two tracks that are read along rather than skipped
TRACK_PIECE = 8_000_000     # bytes asked for at once, unless one track is longer
FIELDS = {                  # what the fitter calls them: folder in the dataset, channels
    "normals": ("lasagna_inputs/las_008_nx.ome.zarr.respool_g4_pair/", 2),
    "grad_mag": ("lasagna_inputs/las_008_grad_mag.ome.zarr.respool_g4/", 1),
}
FIELD_VOXEL = 4             # the fields have one voxel for 4 x 4 x 4 of the slab's
BRICK = 32                  # edge of a brick of a field, in its voxels
BRICKS_AT_ONCE = 256
CONNECTIONS = 32
RAY_REACH = 600             # voxels in height between the origin of a ray and its last crossing
FIBER_SPACING = 20          # voxels between two points of a fiber that is given to a fit
FIBER_MIN_LENGTH = 40       # voxels; a shorter piece of a fiber is left out

# ---- the crude control ---------------------------------------------------------------------------
COUNT_MIN_COSINE = 0.35     # a surface seen more edge-on than this from the axis is left out
COUNT_MAX_SHIFT = 20.0      # voxels between a node and the point where the ray meets its plane
COUNT_MERGE = 5.0           # crossings closer than this are one surface


# ---- reading the bucket --------------------------------------------------------------------------
def _connections() -> urllib3.PoolManager:
    """Connections to the bucket. Honours HTTPS_PROXY and SSL_CERT_FILE."""
    wanted = {
        "maxsize": CONNECTIONS,
        "ca_certs": os.environ.get("SSL_CERT_FILE"),
        "timeout": urllib3.Timeout(connect=20, read=120),
        "retries": urllib3.Retry(6, backoff_factor=0.3, status_forcelist=[429, 500, 502, 503, 504]),
    }
    proxy = urllib.request.getproxies().get("https")
    if proxy:
        return urllib3.ProxyManager(proxy, **wanted)
    return urllib3.PoolManager(**wanted)


class Bucket:
    """The files of the spiral dataset."""

    def __init__(self) -> None:
        self.connections = _connections()

    def read(self, name: str, start: int = 0, end: int | None = None) -> bytes:
        """A file, or its bytes from `start` up to `end`."""
        headers = {} if end is None else {"Range": f"bytes={start}-{end - 1}"}
        url = BUCKET + DATASET + name
        response = self.connections.request("GET", url, headers=headers)
        if response.status != (200 if end is None else 206):
            raise OSError(f"{url} answered with HTTP {response.status}")
        if end is not None and len(response.data) != end - start:
            raise OSError(f"{url} sent {len(response.data)} bytes instead of {end - start}")
        return response.data

    def save(self, name: str, path: Path) -> None:
        """Copies one file, unless it is there."""
        if path.exists():
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".part")
        partial.write_bytes(self.read(name))
        os.replace(partial, path)

    def names(self, folder: str) -> list[str]:
        """Names of all files in a folder of the dataset."""
        query = {"list-type": "2", "prefix": DATASET + folder}
        found = []
        while True:
            page = self.connections.request("GET", f"{BUCKET}?{urllib.parse.urlencode(query)}")
            if page.status != 200:
                raise OSError(f"The list of files in {folder} cannot be read: HTTP {page.status}")
            text = page.data.decode()
            found += [key[len(DATASET):] for key in re.findall("<Key>([^<]*)<", text)]
            more = re.search("<NextContinuationToken>([^<]*)<", text)
            if not more:
                return found
            query["continuation-token"] = more.group(1)


# ---- public inputs -------------------------------------------------------------------------------
def save_fibers(bucket: Bucket, path: Path) -> None:
    """Keeps the points of all traced fibers in one file."""
    if path.exists():
        return
    names = sorted(name for name in bucket.names("eval_fibers/") if name.endswith(".json"))

    def read_points(name: str) -> np.ndarray:
        points = np.array(json.loads(bucket.read(name))["line_points"], float)
        return points[:, ::-1] / FIBER_SCALE

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        points = list(pool.map(read_points, names))
    offsets = np.cumsum([0] + [len(part) for part in points])
    save_npz(path, position=np.concatenate(points), offsets=offsets)


def group_tracks(start: np.ndarray, end: np.ndarray) -> list[tuple[int, int]]:
    """Groups of tracks to read in one piece each, as first and last + 1.

    The points of all tracks are in one file, sorted by track. Tracks of the slab that are close to
    each other in it are read together with what lies between them, to save requests.
    """
    gap = TRACK_GAP // POINT_BYTES
    piece = TRACK_PIECE // POINT_BYTES
    groups = []
    first = 0
    for track in range(1, len(start)):
        if start[track] - end[track - 1] > gap or end[track] - start[first] > piece:
            groups.append((first, track))
            first = track
    groups.append((first, len(start)))
    return groups


def save_tracks(bucket: Bucket, slab: Slab) -> None:
    """Keeps the tracks that lie completely in the slab."""
    if slab.tracks_file.exists():
        return
    index = {name: slab.public / "tracks" / name for name in TRACK_INDEX}
    for name, path in index.items():
        bucket.save(TRACKS + name, path)
    bounds = np.memmap(index["z_bounds.i32"], "<i4", "r").reshape(-1, 2)
    file_offsets = np.memmap(index["offsets.i64"], "<i8", "r")
    family = np.memmap(index["family_codes.i8"], "i1", "r")
    chosen = np.flatnonzero((bounds[:, 0] >= slab.z0) & (bounds[:, 1] < slab.z1))
    start = np.asarray(file_offsets[chosen])
    end = np.asarray(file_offsets[chosen + 1])
    offsets = np.r_[0, np.cumsum(end - start)]
    points = np.empty((offsets[-1], 3), np.int32)
    groups = group_tracks(start, end)
    size = sum(end[last - 1] - start[first] for first, last in groups) * POINT_BYTES
    print(f"{len(chosen)} tracks: {size / 1e6:.0f} MB in {len(groups)} pieces", flush=True)

    def read_group(group: tuple[int, int]) -> None:
        first, last = group
        begin = int(start[first])
        data = bucket.read(
            TRACKS + "coordinates.i32", begin * POINT_BYTES, int(end[last - 1]) * POINT_BYTES
        )
        piece = np.frombuffer(data, "<i4").reshape(-1, 3)
        for track in range(first, last):
            here = piece[start[track] - begin:end[track] - begin]
            points[offsets[track]:offsets[track + 1]] = here

    with ThreadPoolExecutor(CONNECTIONS) as pool:
        list(pool.map(read_group, groups))
    save_npz(slab.tracks_file, position=points, offsets=offsets, family=np.asarray(family[chosen]))


def save_field(bucket: Bucket, slab: Slab, kind: str) -> None:
    """Keeps the bricks of a field that touch the slab, in the layout of the fitter's own cache.

    `table` says for every place in the volume in which row its brick is, row 0 being an empty
    brick; `brick_coords` says the opposite.
    """
    source, channels = FIELDS[kind]
    folder = slab.root / "lasagna" / slab.fields_name / f"{kind}_g4"
    if (folder / "meta.json").exists():
        return
    index = slab.public / "fields" / kind
    for name in ("meta.json", "table.npy", "brick_coords.npy"):
        bucket.save(source + name, index / name)
    places = np.load(index / "brick_coords.npy")
    layer = FIELD_VOXEL * BRICK
    rows = np.flatnonzero((places[:, 0] >= slab.z0 // layer) & (places[:, 0] <= slab.z1 // layer))
    if (np.diff(rows) != 1).any():
        raise ValueError(f"The bricks of {source} are not sorted by height")
    table = np.zeros_like(np.load(index / "table.npy"))
    table[tuple(places[rows].T)] = np.arange(1, len(rows) + 1)

    folder.mkdir(parents=True, exist_ok=True)
    np.save(folder / "table.npy", table)
    nowhere = np.full((1, 3), -1, places.dtype)
    np.save(folder / "brick_coords.npy", np.concatenate([nowhere, places[rows]]))
    size = BRICK**3
    starts = range(rows[0], rows[-1] + 1, BRICKS_AT_ONCE)
    for channel in range(channels):

        def read_bricks(first: int) -> bytes:
            last = min(first + BRICKS_AT_ONCE, rows[-1] + 1)
            return bucket.read(f"{source}channel_{channel}.u8", first * size, last * size)

        with ThreadPoolExecutor(8) as pool, open(folder / f"channel_{channel}.u8", "wb") as file:
            file.write(bytes(size))
            for data in pool.map(read_bricks, starts):
                file.write(data)
    meta = json.loads((index / "meta.json").read_text())
    meta["rows"] = len(rows) + 1
    meta["lasagna_identity"] = slab.fields_name
    (folder / "meta.json").write_text(json.dumps(meta, indent=1))       # last: marks it as complete


def save_rays(bucket: Bucket, folder: Path) -> None:
    """Copies the published winding inference, for fits with --spacing winding_model."""
    for name in bucket.names("winding_inference/"):
        bucket.save(name, folder / name.removeprefix("winding_inference/"))


# ---- constraints ---------------------------------------------------------------------------------
def lines_in_slab(job: Job, slab: Slab) -> dict:
    """turncount's file, with only those lines whose points all lie in the slab."""
    data = json.loads(need(job.constraints / "lines.json", "constraints").read_text())
    data["collections"] = {
        name: line for name, line in data["collections"].items()
        if all(slab.z0 <= point["p"][2] < slab.z1 for point in line["points"].values())
    }
    return data


def read_axis(slab: Slab) -> np.ndarray:
    """Rows of z, y, x along the centre of the scroll."""
    points = json.loads((slab.public / "umbilicus.json").read_text())["control_points"]
    return np.array(sorted((point["z"], point["y"], point["x"]) for point in points), float)


def nodes_in_slab(job: Job, slab: Slab) -> np.ndarray:
    """turncount's nodes: small pieces of the surface prediction, as position and normal (zyx)."""
    parts = []
    for start in job.starts:
        if start + settings.WINDOW <= slab.z0 or start >= slab.z1:
            continue
        with np.load(need(job.evidence_file(start), "read")) as data:
            nodes = data["nodes"][:, :6].astype(float)
        inside = (nodes[:, 0] >= start) & (nodes[:, 0] < start + settings.WINDOW)
        parts.append(nodes[inside])
    return np.concatenate(parts)


def crossings_on_ray(nodes: np.ndarray, centre: np.ndarray, direction: np.ndarray) -> np.ndarray:
    """Radii at which a ray from the axis goes through a surface, from the inside out.

    A node close to the ray stands for its tangent plane, and the crossing is where the ray meets
    that plane.
    """
    way = nodes[:, :3] - centre
    normal = nodes[:, 3:6]
    along = way @ direction
    aside = np.abs(way @ np.array([0.0, direction[2], -direction[1]]))
    near = (aside < settings.LINE_REACH) & (along > 0)
    way, normal, along = way[near], normal[near], along[near]
    cosine = normal @ direction
    facing = np.abs(cosine) > COUNT_MIN_COSINE
    radius = (way * normal).sum(1)[facing] / cosine[facing]
    radius = np.sort(radius[np.abs(radius - along[facing]) < COUNT_MAX_SHIFT])
    surfaces = np.split(radius, np.flatnonzero(np.diff(radius) > COUNT_MERGE) + 1)
    return np.array([surface.mean() for surface in surfaces if len(surface)])


def counted_lines(nodes: np.ndarray, axis: np.ndarray, slab: Slab) -> list[Line]:
    """The crude control: surfaces numbered one after another along rays from the axis."""
    lines = []
    for z in range(slab.z0 + settings.LINE_HEIGHT // 2, slab.z1, settings.LINE_HEIGHT):
        layer = nodes[np.abs(nodes[:, 0] - z) < settings.LINE_SLAB]
        centre = np.array([z, np.interp(z, axis[:, 0], axis[:, 1]),
                           np.interp(z, axis[:, 0], axis[:, 2])])
        for number in range(settings.LINE_ANGLES):
            angle = 2 * np.pi * (number + 0.5) / settings.LINE_ANGLES
            direction = np.array([0.0, np.sin(angle), np.cos(angle)])
            radius = crossings_on_ray(layer, centre, direction)
            if len(radius) < settings.LINE_MIN_LENGTH:
                continue
            position = np.round(centre + radius[:, None] * direction, 2)
            lines.append(Line(f"count-{len(lines)}", position, np.arange(len(radius))))
    return lines


def split_labels(slab: Slab) -> tuple[list[Line], list[str]]:
    """Every other group of labels to feed, and the names of the others."""
    groups = sorted(numbered_labels(slab), key=lambda line: int(line.name))
    return groups[::2], [line.name for line in groups[1::2]]


def fiber_pieces(slab: Slab) -> list[Line]:
    """Every part of a traced fiber in the slab, with a point every FIBER_SPACING voxels."""
    with np.load(slab.public / "fibers.npz") as data:
        all_points = np.split(data["position"].astype(float), data["offsets"][1:-1])
    lines = []
    for points in all_points:
        inside = np.flatnonzero((points[:, 0] >= slab.z0) & (points[:, 0] < slab.z1))
        for part in np.split(inside, np.flatnonzero(np.diff(inside) > 1) + 1):
            if len(part) < 2:
                continue
            step = np.linalg.norm(np.diff(points[part], axis=0), axis=1)
            along = np.r_[0, np.cumsum(step)]
            if along[-1] < FIBER_MIN_LENGTH:
                continue
            wanted = np.linspace(0, along[-1], int(along[-1] // FIBER_SPACING) + 1)
            position = np.stack([np.interp(wanted, along, points[part, k]) for k in range(3)], 1)
            lines.append(Line(f"fiber-{len(lines)}", position, np.full(len(position), np.nan)))
    return lines


def inference_lines(slab: Slab) -> list[Line]:
    """Every ray of the winding inference as a line, as far as it lies in the slab."""
    axis = read_axis(slab)
    lines = []
    for folder in sorted((slab.public / "winding_inference").glob("shard_*")):
        origin, step, t, first, level = (np.load(folder / f"{name}.npy") for name in (
            "ray_origin_zyx", "ray_step_zyx", "crossing_t", "crossing_offsets", "crossing_level"
        ))
        first = first.astype(np.int64)
        low, high = slab.z0 - RAY_REACH, slab.z1 + RAY_REACH
        for ray in np.flatnonzero((origin[:, 0] > low) & (origin[:, 0] < high)):
            here = slice(first[ray], first[ray + 1])
            position = (origin[ray] + t[here, None] * step[ray]).astype(float)
            part = longest_part_inside(position, slab)
            position, turn = position[part], level[here][part].astype(float)
            if len(turn) < settings.LINE_MIN_LENGTH:
                continue
            centre = np.stack([np.interp(position[:, 0], axis[:, 0], axis[:, k]) for k in (1, 2)], 1)
            radius = np.linalg.norm(position[:, 1:] - centre, axis=1)
            if np.polyfit(turn, radius, 1)[0] < 0:
                position, turn = position[::-1], -turn[::-1]
            lines.append(Line(f"ray-{len(lines)}", np.round(position, 2), turn - turn[0]))
    return lines


def make_constraints(slab: Slab, kind: str, job: Job) -> None:
    """Writes one constraint file, unless it is there."""
    path = slab.constraints_file(kind)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    if kind == "lines":
        path.write_text(json.dumps(lines_in_slab(job, slab)))
    elif kind == "count":
        write_collections(path, counted_lines(nodes_in_slab(job, slab), read_axis(slab), slab))
    elif kind == "fibers":
        write_collections(path, fiber_pieces(slab))
    elif kind == "inference":
        write_collections(path, inference_lines(slab))
    else:
        fed, held_out = split_labels(slab)
        slab.held_out_file.write_text(json.dumps(held_out))
        write_collections(path, fed)
    lines = json.loads(path.read_text())["collections"].values()
    print(f"{path}: {len(lines)} lines, {sum(len(line['points']) for line in lines)} points")


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--slab", type=int, default=15200, help="first slice (default: 15200)")
    parser.add_argument("--constraints", nargs="*", default=["lines"],
                        choices=("lines", "count", "labels", "fibers", "inference"),
                        help="constraint files to make (default: lines)")
    parser.add_argument("--run-z0", type=int, help="--z0 of the run of turncount")
    parser.add_argument("--run-z1", type=int, help="--z1 of the run of turncount")
    parser.add_argument("--rays", action="store_true",
                        help="get the winding inference too, for fit.py --spacing winding_model")
    chosen = parser.parse_args()
    slab = Slab(chosen.work, chosen.slab)
    run_z0 = slab.z0 if chosen.run_z0 is None else chosen.run_z0
    run_z1 = slab.z1 if chosen.run_z1 is None else chosen.run_z1
    job = Job("PHercParis4", chosen.work, run_z0, run_z1, sense=1)

    bucket = Bucket()
    for name in LABELS:
        bucket.save(name, slab.public / name)
    if "fibers" in chosen.constraints:
        save_fibers(bucket, slab.public / "fibers.npz")
    if chosen.rays or "inference" in chosen.constraints:
        print("winding inference ...", flush=True)
        save_rays(bucket, slab.public / "winding_inference")
    for kind in chosen.constraints:         # first, because a missing run should not cost 2 GB
        make_constraints(slab, kind, job)

    print("outer shell and fibers ...", flush=True)
    for name in SHELL:
        bucket.save(f"outer_shell/{name}", slab.public / "outer_shell" / name)
    save_fibers(bucket, slab.public / "fibers.npz")
    print("fields ...", flush=True)
    for kind in FIELDS:
        save_field(bucket, slab, kind)
    print("tracks ...", flush=True)
    save_tracks(bucket, slab)
    print(f"The inputs of slab {slab.z0} are in {slab.folder} and {slab.public}")


if __name__ == "__main__":
    main()
