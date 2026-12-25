"""Reads the public scroll volumes, chunk by chunk, straight from the open-data bucket."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import threading
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numcodecs
import numpy as np
import urllib3

from . import _core
from .job import save_json

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
DOWNLOADS = 48              # chunks fetched at the same time
RETRY_ON = [429, 500, 502, 503, 504]
ORIENTATION_FLAGS = ("z_direction_is_top_to_bottom", "left_handed_coordinates")

_connections: urllib3.PoolManager | None = None


def _pool() -> urllib3.PoolManager:
    """One pool of connections per process. Honours HTTPS_PROXY and SSL_CERT_FILE."""
    global _connections
    if _connections is None:
        options = {
            "maxsize": 128,
            "ca_certs": os.environ.get("SSL_CERT_FILE"),
            "timeout": urllib3.Timeout(connect=20, read=60),
            "retries": urllib3.Retry(6, backoff_factor=0.3, status_forcelist=RETRY_ON),
        }
        proxy = urllib.request.getproxies().get("https")
        if proxy:
            _connections = urllib3.ProxyManager(proxy, **options)
        else:
            _connections = urllib3.PoolManager(**options)
    return _connections


def fetch(url: str) -> bytes | None:
    """Contents of an address, or None if there is nothing there.

    Only 404 means that. The bucket is public and says 404 for a missing file, so a 403 comes from
    something on the way, such as a proxy, and must not pass for an empty chunk.
    """
    try:
        response = _pool().request("GET", url)
    except urllib3.exceptions.HTTPError as error:
        reason = getattr(error, "reason", None) or error
        raise OSError(
            f"{url} cannot be read: {reason}. Check the connection and run the same command again."
        ) from None
    if response.status == 404:
        return None
    if response.status != 200:
        raise OSError(
            f"{url} answered with HTTP {response.status}. Run the same command again later."
        )
    return response.data


def _fetch_public(key: str) -> bytes:
    """A file of the bucket that has to be there."""
    data = fetch(BUCKET + key)
    if data is None:
        raise FileNotFoundError(f"{BUCKET}{key} does not exist")
    return data


def fetch_cached(key: str, cache: Path) -> bytes:
    """A small file of the bucket, kept in the folder `cache` once it has been read."""
    path = cache / hashlib.sha1(key.encode()).hexdigest()
    if path.exists():
        return path.read_bytes()
    data = _fetch_public(key)
    cache.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.part{os.getpid()}-{threading.get_ident()}")
    partial.write_bytes(data)
    os.replace(partial, path)
    return data


def _list(prefix: str, **query: str) -> tuple[list[str], list[str]]:
    """Folders and files that the bucket names under a prefix, page by page."""
    folders: list[str] = []
    files: list[str] = []
    query = {"list-type": "2", "prefix": prefix, **query}
    while True:
        page = fetch(f"{BUCKET}?{urllib.parse.urlencode(query)}")
        if page is None:
            raise OSError(f"The list of files under {BUCKET}{prefix} cannot be read")
        text = page.decode()
        folders += re.findall("<CommonPrefixes><Prefix>([^<]*)<", text)
        files += re.findall("<Key>([^<]*)<", text)
        more = re.search("<NextContinuationToken>([^<]*)<", text)
        if not more:
            return folders, files
        query["continuation-token"] = more.group(1)


def list_all(prefix: str) -> list[str]:
    """Names of all files under a prefix, however deep."""
    return _list(prefix)[1]


def list_folder(prefix: str) -> tuple[list[str], list[str]]:
    """Folders and files directly in a folder of the bucket."""
    return _list(prefix, delimiter="/")


def _samples(raw: bytes) -> dict:
    """What a metadata file of the bucket says, by scroll."""
    if raw[:2] == b"\x1f\x8b":      # it is stored compressed
        raw = gzip.decompress(raw)
    return json.loads(raw)["samples"]


def scroll_metadata(scroll: str, cache: Path) -> dict:
    """What the public metadata file says about one scroll."""
    scrolls = _samples(fetch_cached("metadata.min.json", cache))
    if scroll not in scrolls:
        known = ", ".join(sorted(scrolls))
        raise ValueError(f"There is no public scroll called {scroll}. Known: {known}")
    return scrolls[scroll]


def volume_orientation(scroll: str, volume: str, cache: Path) -> dict[str, bool | None]:
    """The two properties of a volume that say which way a scroll turns in it.

    None where nobody has filled them in. They are only in the full metadata file (20 MB), so what
    it says about all volumes is kept in one small file. It is read again if an answer is missing.
    """
    path = cache / "orientation.json"
    known = json.loads(path.read_text()) if path.exists() else {}
    flags = known.get(scroll, {}).get(volume, {})
    if None in [flags.get(name) for name in ORIENTATION_FLAGS]:
        known = {}
        for name, sample in _samples(_fetch_public("metadata.json")).items():
            known[name] = {
                key: {flag: entry["properties"].get(flag) for flag in ORIENTATION_FLAGS}
                for key, entry in (sample.get("volumes") or {}).items()
            }
        save_json(path, known)
        flags = known.get(scroll, {}).get(volume, {})
    return {name: flags.get(name) for name in ORIENTATION_FLAGS}


class ZarrArray:
    """An 8-bit zarr v2 array in the bucket."""

    def __init__(self, key: str, cache: Path) -> None:
        self.key = key.rstrip("/")
        info = json.loads(fetch_cached(self.key + "/.zarray", cache))
        self.shape = tuple(info["shape"])
        self.chunks = tuple(info["chunks"])
        self.separator = info.get("dimension_separator", ".")
        self.codec = numcodecs.get_codec(info["compressor"]) if info["compressor"] else None
        self.grid = tuple(-(-size // chunk) for size, chunk in zip(self.shape, self.chunks))

    def chunk(self, k: int, j: int, i: int, listed: bool = False) -> np.ndarray | None:
        """One decoded chunk, or None if it is not stored because it is empty.

        A chunk that the bucket has `listed` is not empty, so not finding it is an error.
        """
        url = f"{BUCKET}{self.key}/{self.separator.join(map(str, (k, j, i)))}"
        raw = fetch(url)
        if raw is None and listed:
            raise OSError(f"{url} is in the list of files but cannot be found")
        if raw is None:
            return None
        data = self.codec.decode(raw) if self.codec else raw
        return np.frombuffer(data, np.uint8).reshape(self.chunks)


def pack_bits(chunk: np.ndarray) -> np.ndarray:
    """One bit per voxel, set where the value is above zero."""
    rows = chunk.reshape(-1, chunk.shape[2]) > 0
    packed = np.packbits(rows, axis=1, bitorder="little")
    return packed.reshape(chunk.shape[0], chunk.shape[1], -1)


def load_slab(array: ZarrArray, z0: int, z1: int, packed: bool = False) -> tuple:
    """All chunks that touch the slices z0 to z1, in the form the compiled part takes."""
    layers = range(max(0, z0 // array.chunks[0]), min(array.grid[0], -(-z1 // array.chunks[0])))
    rows, columns = array.grid[1:]
    numbers = [(k, j, i) for k in layers for j in range(rows) for i in range(columns)]
    stored = None
    if array.separator == "/":      # ask first which chunks there are: most of the box is empty
        with ThreadPoolExecutor(16) as pool:
            names = pool.map(list_all, [f"{array.key}/{k}/" for k in layers])
            strip = len(array.key) + 1
            stored = {tuple(map(int, n[strip:].split("/"))) for page in names for n in page}

    def load(number: tuple[int, int, int]) -> np.ndarray | None:
        if stored is not None and number not in stored:
            return None
        chunk = array.chunk(*number, listed=stored is not None)
        if chunk is None or not chunk.any():
            return None
        return pack_bits(chunk).copy() if packed else chunk.copy()

    with ThreadPoolExecutor(DOWNLOADS) as pool:
        chunks = list(pool.map(load, numbers))
    return chunks, layers.start, (len(layers), rows, columns), array.chunks, packed


def load_plane(array: ZarrArray, z: int, y0: int, y1: int, x0: int, x1: int) -> np.ndarray:
    """A rectangle of one slice. What lies outside the volume is zero."""
    size_z, size_y, size_x = array.chunks
    plane = np.zeros((y1 - y0, x1 - x0), np.uint8)

    def paste(number: tuple[int, int]) -> None:
        j, i = number
        chunk = array.chunk(z // size_z, j, i)
        if chunk is None:
            return
        top, left = j * size_y, i * size_x
        y_from, y_to = max(top, y0), min(top + size_y, y1)
        x_from, x_to = max(left, x0), min(left + size_x, x1)
        part = chunk[z % size_z, y_from - top:y_to - top, x_from - left:x_to - left]
        plane[y_from - y0:y_to - y0, x_from - x0:x_to - x0] = part

    rows = range(max(0, y0 // size_y), min(array.grid[1], -(-y1 // size_y)))
    columns = range(max(0, x0 // size_x), min(array.grid[2], -(-x1 // size_x)))
    with ThreadPoolExecutor(32) as pool:
        list(pool.map(paste, [(j, i) for j in rows for i in columns]))
    return plane


class ChunkStore:
    """Decoded chunks of one array. The oldest ones are dropped when there are too many."""

    def __init__(self, array: ZarrArray, keep: int = 350) -> None:
        self.array = array
        self.keep = keep
        self.chunks: dict[tuple[int, int, int], np.ndarray | None] = {}

    def need(self, numbers: set[tuple[int, int, int]]) -> None:
        """Makes sure that these chunks are in memory."""
        new = [number for number in numbers if number not in self.chunks]
        excess = len(self.chunks) + len(new) - self.keep
        if excess > 0:
            for number in [n for n in self.chunks if n not in numbers][:excess]:
                del self.chunks[number]
        with ThreadPoolExecutor(32) as pool:
            self.chunks.update(zip(new, pool.map(lambda number: self.array.chunk(*number), new)))

    def sample(self, points: np.ndarray, threads: int = 4) -> np.ndarray:
        """Values between the voxels at zyx positions; zero outside the volume and for nan."""
        values = np.zeros(len(points), np.float32)
        last = np.array(self.array.shape) - 1
        inside = ((points >= 0) & (points < last)).all(1)       # false for nan as well
        points = points[inside]
        if not len(points):
            return values
        size = np.array(self.array.chunks)
        low = np.floor(points).astype(np.int32) // size
        high = (np.floor(points).astype(np.int32) + 1) // size
        keys = [np.zeros(0, np.int64)]
        for corner in np.ndindex(2, 2, 2):
            k, j, i = np.where(corner, high, low).astype(np.int64).T
            keys.append(np.unique(k << 40 | j << 20 | i))
        numbers = {
            (int(key >> 40), int(key >> 20 & 0xFFFFF), int(key & 0xFFFFF))
            for key in np.unique(np.concatenate(keys))
        }
        self.need(numbers)
        chunks = {number: self.chunks[number] for number in numbers}
        values[inside] = _core.sample_trilinear(points, chunks, tuple(self.array.chunks), threads)
        return values
