# Surfaces at places drawn by lot

Pictures of good places prove little, so these places were not chosen. `eval/random_places.py` lists every piece of 1,500 voxels that a row of an exported surface has without a hole, and a random draw (seed 0) picks four per scroll. Nothing was left out or drawn again. Long rows without a hole are more common where the scan is clear, so the draw is about the surfaces that exist and says nothing about the holes.

In each pair the upper picture is the scan on the surface, 1,500 x 221 voxels, seen from outside. The lower one is a slice of the scan, bent straight along the same surface: the surface runs through its middle, from mark to mark. Its heights are doubled. If the surface stays on its sheet, the sheet is in the middle from end to end. If it jumps, the sheet leaves the middle and another one takes its place.

| Scroll | Places to draw from | Length of a place |
|---|---|---|
| PHerc1447 | 7,758 | 13.0 mm |
| PHerc0125 | 4,111 | 14.0 mm |
| PHerc0139 | 3,899 | 14.0 mm |
| PHercParis4 | 8,794 | 14.4 mm |

## PHerc1447 (Grand Prize)

![Four places of PHerc. 1447](img/PHerc1447_places.jpg)

## PHerc0125 (Grand Prize, crushed flat)

![Four places of PHerc. 125](img/PHerc0125_places.jpg)

The fourth place is not papyrus. It is the case that the scroll lies in, and turncount took it for one more sheet. On 1,253 random points of the surfaces of this scroll, 2 % are as smooth as that.

## PHerc0139

![Four places of PHerc. 139](img/PHerc0139_places.jpg)

## PHercParis4 (Scroll 1)

![Four places of Scroll 1](img/PHercParis4_places.jpg)

## Draw your own

```sh
python eval/random_places.py PHerc1447 --count 6 --seed 1
```

It needs a finished run and reads the scan over the network. The surfaces are enough. Those of PHerc0125 are on the results branch: put `PHerc0125` in the command and unpack them into `work/PHerc0125/z00000-20840-plus/surfaces`.
