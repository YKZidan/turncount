"""Prepare the scan for windsync v4 in blocks, for computers where it does not fit in memory.

Runs in windsync's environment and calls windsync's own function.

    python scan_in_blocks.py winding_inference umbilicus.json scan.zarr/4 cache.npz
    windsync solve ... --ct-zarr scan.zarr/4 --ct-scale 4.0 --ct-downsample 1 --st-cache cache.npz

scan.zarr/4 is level 4 of the volume, which is level 3 averaged by two, as windsync's README asks
for. Two things make the blocks give what one call would give:
- level 3 averaged by two is read at c / 4 - 0.25 and level 4 at c / 4, so the places are passed one
  voxel lower;
- the coherence uses the 95th percentile of the largest eigenvalue over 64 cells in height and the
  whole width. Each block uses its own, so the eigenvalues are kept and corrected at the end.
"""
import sys
from pathlib import Path

import numpy as np
import vesuvius_windsync.aniso_v4 as windsync
from vesuvius_windsync.field import _extract_ray_intervals
from vesuvius_windsync.io import load_umbilicus, load_winding_store

BLOCK = np.array([16, 25, 31])                  # cells of 48 voxels; about 3 GB of memory
SLAB = windsync.AnisoV4Config().st_z_chunk      # 64 cells
percentile = np.percentile
largest = {}


def keep(values: np.ndarray, share: float) -> float:
    """numpy's percentile, which also keeps the eigenvalues that windsync passes to it."""
    largest["values"] = np.array(values)
    return percentile(values, share)


def grid_of(rays: str, axis: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """First corner, extent and number of cells, as windsync chooses them."""
    found = _extract_ray_intervals(load_winding_store(rays), load_umbilicus(axis))
    origin, span = windsync._bbox_of(np.asarray(found["pos"], float))
    spacing = windsync.AnisoV4Config().resolved_grid_spacing(span)
    return origin, span, np.maximum(np.floor(span / spacing), 2).astype(int) + 1


def main() -> None:
    rays, axis, scan, target = sys.argv[1:5]
    only = [int(number) for number in sys.argv[5:]]         # first cells of one block, for a test
    origin, span, cells = grid_of(rays, axis)
    size = span / cells
    normal, coherence = np.zeros((*cells, 3), "f4"), np.zeros(cells)
    eigenvalue, reference = np.zeros(cells), np.ones(cells)
    windsync.np.percentile = keep
    for first in np.ndindex(*np.ceil(cells / BLOCK).astype(int)):
        low = np.array(first) * BLOCK
        if only and list(low) != only:
            continue
        high = np.minimum(low + BLOCK, cells)
        block = tuple(slice(a, b) for a, b in zip(low, high))
        normal[block], coherence[block] = windsync.compute_structure_tensor_cell_centers(
            scan, origin + low * size - 1.0, (high - low) * size, tuple(high - low),
            ct_scale_from_l0=4.0, device="cpu")
        eigenvalue[block] = largest["values"].reshape(high - low)
        reference[block] = max(1.0, percentile(eigenvalue[block], 95))
        print(f"cells {low} to {high} done", flush=True)
    for start in range(0, cells[0], SLAB):
        slab = slice(start, start + SLAB)
        whole = max(1.0, percentile(eigenvalue[slab], 95))
        coherence[slab] *= ((eigenvalue[slab] + 1e-3 * reference[slab])
                            / (eigenvalue[slab] + 1e-3 * whole))
    windsync._atomic_savez(Path(target), nrm=normal, coh=np.clip(coherence, 0, 1).astype("f4"),
                           origin_zyx=origin, span_zyx=span, grid_shape=cells,
                           cache_version=np.array([windsync.ST_CACHE_VERSION]))


if __name__ == "__main__":
    main()
