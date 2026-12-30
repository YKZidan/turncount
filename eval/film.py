"""A film through a scroll, slice after slice, with every turn in a colour of its own.

    PYTHONPATH=eval python eval/film.py PHerc1545 --sense ACW --corner 600 700 --size 6000

The colours go once from the innermost turn (red) to the outermost (violet) and stay the same over
the whole height, so a place with a number that is far off has the wrong colour. Needs a finished
run over the scroll. The bar on the right shows the height.
"""
from __future__ import annotations

from pathlib import Path

from common import job_of, options
from PIL import Image, ImageDraw, ImageFont

from turncount.pictures import draw_slice
from turncount.scroll import Scroll

EDGE = 720          # pixels
MILLISECONDS = 130  # per picture


def main() -> None:
    parser = options(__doc__, "", 0, 0)
    parser.add_argument("scroll", help="name of the scroll")
    parser.add_argument("--sense", choices=("CW", "ACW"), help="that of the run")
    parser.add_argument("--corner", type=int, nargs=2, default=(0, 0), metavar=("Y", "X"))
    parser.add_argument("--size", type=int, default=8000, help="voxels (default: 8000)")
    parser.add_argument("--every", type=int, default=200, help="slices (default: 200)")
    parser.add_argument("--out", type=Path, default=Path("film.webp"))
    chosen = parser.parse_args()
    scroll = Scroll(chosen.scroll, chosen.work)
    chosen.z1 = chosen.z1 or scroll.surface.shape[0]
    chosen.sense = {"CW": 1, "ACW": -1}[chosen.sense] if chosen.sense else scroll.sense()
    job = job_of(chosen)
    font = ImageFont.load_default(20)
    pictures = []
    for z in range(chosen.z0, chosen.z1, chosen.every):
        try:
            drawn = draw_slice(job, z, *chosen.corner, chosen.size, in_order=True)
        except ValueError:          # no numbered nodes at this height
            continue
        picture = Image.fromarray(drawn).resize((EDGE, EDGE), Image.LANCZOS)
        pen = ImageDraw.Draw(picture)
        pen.text((14, EDGE - 36), f"{chosen.scroll}, slice {z:,}", fill="white", font=font)
        low, high = EDGE - 60, 60
        pen.rectangle((EDGE - 20, high, EDGE - 14, low), outline=(90, 90, 90))
        here = low - (low - high) * z / scroll.surface.shape[0]
        pen.rectangle((EDGE - 23, here - 3, EDGE - 11, here + 3), fill="white")
        pictures.append(picture)
    pictures[0].save(chosen.out, save_all=True, append_images=pictures[1:], loop=0,
                     duration=MILLISECONDS, quality=45, method=4)
    print(f"{chosen.out}: {len(pictures)} pictures")


if __name__ == "__main__":
    main()
