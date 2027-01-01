"""Keep one track of every N, drawn at random, so that a taller slab fits into memory.

    SLAB_HEIGHT=1200 python thin_tracks.py --slab 8400 --keep 3

Overwrites tracks.npz of the slab and keeps the whole file beside it as tracks_all.npz. Always
starts from the whole file, so a second call does not thin it again.
"""
from __future__ import annotations

import numpy as np
from slab import Slab, options


def main() -> None:
    parser = options(__doc__)
    parser.add_argument("--slab", type=int, required=True, help="first slice")
    parser.add_argument("--keep", type=int, default=3, help="one of how many (default: 3)")
    parser.add_argument("--seed", type=int, default=0)
    chosen = parser.parse_args()
    thin = Slab(chosen.work, chosen.slab).tracks_file
    whole = thin.with_name("tracks_all.npz")
    if not whole.exists():
        thin.rename(whole)
    with np.load(whole) as tracks:
        position, offsets, family = (tracks[name] for name in ("position", "offsets", "family"))
    draw = np.random.default_rng(chosen.seed).permutation(len(family))
    kept = np.sort(draw[: len(family) // chosen.keep])
    wanted = np.zeros(len(family), bool)
    wanted[kept] = True
    sizes = np.diff(offsets)
    position = position[np.repeat(wanted, sizes)]
    np.savez_compressed(thin, position=position, family=family[kept],
                        offsets=np.concatenate([[0], np.cumsum(sizes[kept])]))
    print(f"{len(kept)} of {len(family)} tracks with {len(position)} points")


if __name__ == "__main__":
    main()
