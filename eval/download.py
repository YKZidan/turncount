"""Downloads the public hand-made data that the other scripts score against, into one folder.

  labels    turn numbers placed by hand on PHercParis4, 2.5 MB
  patches   about 22,500 hand-checked surface patches of PHercParis4, 500 MB once saved
  rays      turns along rays as a neural network of the challenge team sees them, 170 MB
  segments  published surfaces of the Grand Prize scrolls PHerc1447, PHerc0800 and PHerc0211,
            8 MB
  wraps     finished turns 23 to 59 of PHerc0139 as surfaces, 60 MB

Files that are already there are kept, so an interrupted download can be started again.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from common import SPIRAL_DATA
from PIL import Image

from turncount.scroll import Scroll
from turncount.volumes import BUCKET, fetch, list_folder, scroll_metadata

Image.MAX_IMAGE_PIXELS = None       # some surfaces are larger than Pillow's limit for pictures

LABELS = ("relative_windings", "abs_winding")
RAY_FILES = ("ray_origin_zyx", "ray_step_zyx", "crossing_t", "crossing_offsets")
RAY_SHARDS = 7
SEGMENT_SCROLLS = ("PHerc1447", "PHerc0800", "PHerc0211")
WRAP_VOLUME = "20250728140407"      # the scan that the prediction of PHerc0139 was made on


def save(key: str, path: Path) -> None:
    """Copies one file of the bucket."""
    if path.exists():
        return
    data = fetch(BUCKET + key)
    if data is None:
        raise FileNotFoundError(f"{BUCKET}{key} does not exist")
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".part")
    partial.write_bytes(data)
    os.replace(partial, path)


def save_patch(folder: str, path: Path) -> None:
    """Reads one patch and keeps its points (zyx) in a single file."""
    if path.exists():
        return
    channels = []
    for name in "zyx":
        data = fetch(f"{BUCKET}{folder}{name}.tif")
        if data is None:
            print(f"{folder} has no {name}.tif, left out")
            return
        channels.append(np.array(Image.open(io.BytesIO(data))))
    np.savez_compressed(path, points=np.stack(channels, -1).astype(np.float32))


def wrap_folders(cache: Path) -> dict[str, str]:
    """Folder of every finished turn of PHerc0139 in the frame of the prediction, by its name.

    Many surfaces were moved a little and published again. Only the current ones are taken.
    """
    folders = {}
    for segment in scroll_metadata("PHerc0139", cache)["segments"].values():
        name = re.match(r"w0\d\d", segment.get("suffix") or "")
        if not name:
            continue
        for item in segment["data"]:
            if (
                item["type"] == "tifxyz-transformed"
                and item["parameters"]["target_volume"] == WRAP_VOLUME
                and "superseded_by" not in (item.get("properties") or {})
            ):
                folders[name.group()] = item["origins"][0]["path"]
    return folders


def segment_folders(scroll: str, cache: Path) -> dict[str, str]:
    """Folder of every published surface of a scroll in the frame of the prediction, by its name."""
    volume = Scroll(scroll, cache.parent).volume
    folders = {}
    for segment in scroll_metadata(scroll, cache)["segments"].values():
        for item in segment["data"]:
            if (
                item["type"] == "tifxyz-transformed"
                and item["parameters"]["target_volume"] == volume
                and "superseded_by" not in (item.get("properties") or {})
            ):
                folders[segment["suffix"]] = item["origins"][0]["path"]
    return folders


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("what", nargs="+",
                        choices=("labels", "patches", "rays", "segments", "wraps"))
    parser.add_argument("--truth", type=Path, default=Path("truth"), help="folder to fill")
    options = parser.parse_args()
    truth = options.truth
    jobs: list[tuple] = []
    if "labels" in options.what:
        jobs += [(save, f"{SPIRAL_DATA}{name}.json", truth / f"{name}.json") for name in LABELS]
    if "rays" in options.what:
        for shard in range(RAY_SHARDS):
            for name in RAY_FILES:
                key = f"{SPIRAL_DATA}winding_inference/shard_{shard}/{name}.npy"
                jobs.append((save, key, truth / "rays" / f"{shard}-{name}.npy"))
    if "wraps" in options.what:
        for name, folder in wrap_folders(truth / "cache").items():
            for file in ("x.tif", "y.tif", "z.tif"):
                jobs.append((save, folder + file, truth / "wraps" / name / file))
    if "segments" in options.what:
        for scroll in SEGMENT_SCROLLS:
            folder = truth / "segments" / scroll
            folder.mkdir(parents=True, exist_ok=True)
            for name, key in segment_folders(scroll, truth / "cache").items():
                jobs.append((save_patch, key, folder / f"{name}.npz"))
    if "patches" in options.what:
        (truth / "patches").mkdir(parents=True, exist_ok=True)
        for folder in list_folder(f"{SPIRAL_DATA}verified_patches/")[0]:
            jobs.append((save_patch, folder, truth / "patches" / f"{folder.split('/')[-2]}.npz"))
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(lambda job: job[0](*job[1:]), jobs))
    print(json.dumps({"files": len(jobs), "folder": str(truth)}))


if __name__ == "__main__":
    main()
