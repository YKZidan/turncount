"""Puts the numbered patches of `turncount patches` into an object store of villa, and ties each
number to its patch with villa's own search. The spiral fitter then reads the store as it is.

    python eval/fit/put_patches.py work/PHerc0139/z04000-04800-minus/patches scroll.vcobj

Needs villa's Python package vc_object_store. The store is made when it is not there yet.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def array(name: str, values: np.ndarray, kind: str) -> dict:
    data = np.ascontiguousarray(values, dtype=kind)
    return {"name": name, "dtype": kind, "shape": list(data.shape), "data": data.tobytes()}


def reaches(folder: Path, first: float, end: float) -> bool:
    """Whether a patch has a point between these slices."""
    slices = np.array(Image.open(folder / "z.tif"))
    return bool(((slices >= first) & (slices < end)).any())


def put_surface(store, folder: Path, frame: dict, tag: str) -> str:
    """One tifxyz folder as a surface; points that are not there stay at -1."""
    meta = json.loads((folder / "meta.json").read_text())
    points = np.stack([np.array(Image.open(folder / f"{axis}.tif")) for axis in "xyz"], axis=-1)
    points[(points <= 0).any(-1)] = -1
    uuid = store.upsert_object({
        "kind": "surface", "name": folder.name, "tags": [tag], "meta": {"coordinates": frame},
    })
    store.put_geometry(uuid, {
        "kind": "surface", "attributes": {"scale": meta["scale"]},
        "arrays": [array("points", points, "<f4")],
    })
    return uuid


def put_numbers(store, collection: dict, frame: dict, tag: str) -> str:
    """The numbered points of one patch as a point collection with absolute turn numbers."""
    points = sorted(collection["points"].items(), key=lambda item: int(item[0]))
    uuid = store.upsert_object({
        "kind": "point_collection", "name": collection["name"], "tags": [tag],
        "meta": {"coordinates": frame, "source": {
            "winding_is_absolute": True,
            "point_attributes": [{"wind_a": point["wind_a"]} for _, point in points],
        }},
    })
    store.put_geometry(uuid, {"kind": "point_collection", "attributes": {}, "arrays": [
        array("points", [point["p"] for _, point in points], "<f8"),
        array("point_ids", [int(number) for number, _ in points], "<i8"),
    ]})
    return uuid


def put_patches(folder: Path, path: Path, author: str, tag: str, slices=None) -> dict:
    """Fills the store and returns villa's report on the ties it found."""
    from vc_object_store import ObjectStore

    data = json.loads((folder / "abs_winding.json").read_text())
    frame = data["coordinates"]
    chosen = [
        collection for collection in data["collections"].values()
        if slices is None or reaches(folder / collection["name"], *slices)
    ]
    make = ObjectStore.open if path.exists() else ObjectStore.create
    options = {} if path.exists() else {"hostname": "local"}
    with make(str(path), author=author, **options) as store:
        surfaces = [put_surface(store, folder / c["name"], frame, tag) for c in chosen]
        numbers = [put_numbers(store, c, frame, tag) for c in chosen]
        report = dict(store.link_point_collections_to_surfaces())
        own = tied = 0
        for collection, uuid, surface in zip(chosen, numbers, surfaces):
            edges = store.edges_of(uuid)
            tied += len(edges)
            own += sum(surface in (edge["a"], edge["b"]) for edge in edges)
    points = sum(len(c["points"]) for c in chosen)
    print(f"{len(surfaces)} patches, {points} numbered points, {tied} tied to a patch, "
          f"{own} of them to their own")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("patches", type=Path, help="folder written by `turncount patches`")
    parser.add_argument("store", type=Path, help="object store, for example scroll.vcobj")
    parser.add_argument("--author", default="me")
    parser.add_argument("--tag", default="turncount")
    parser.add_argument("--slices", type=float, nargs=2, metavar=("FIRST", "END"),
                        help="only patches that reach into these slices")
    chosen = parser.parse_args()
    put_patches(chosen.patches, chosen.store, chosen.author, chosen.tag, chosen.slices)


if __name__ == "__main__":
    main()
