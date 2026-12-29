# Results of turncount

This branch holds what [turncount](https://github.com/YKZidan/turncount) made for ten scrolls. The code is on the branch `main`.

## Winding stores and lines for the spiral fitter

| Scroll | Slices | File |
|---|---|---|
| PHerc0191 | all 18,977 | `PHerc0191-fit.zip`, 71 MB |
| PHerc0211 | all 19,416 | `PHerc0211-fit.zip`, 68 MB |
| PHerc0257 | all 18,872 | `PHerc0257-fit.zip`, 54 MB |
| PHerc0332 | 0 to 8,398 | `PHerc0332-fit.zip`, 25 MB |
| PHerc0813 | all 16,993 | `PHerc0813-fit.zip`, 62 MB |
| PHerc1218 | all 23,247 | `PHerc1218-fit.zip`, 65 MB |
| PHerc1545 | all 20,961 | `PHerc1545-fit.zip`, 66 MB |

Each has the fitter's default input (`winding_inference/`), the centre line that belongs to it (`umbilicus.json`), an outer shell, without which the fitter stops (`outer_shell/`), the settings with which it counts in a fit (`store_settings.json`), constraint lines, a report and a README. [How to use them in a fit](https://github.com/YKZidan/turncount/blob/main/docs/spiral_fit.md). None of these seven has been tried in a fit.

## Constraints and surfaces

| Scroll | Slices | Constraints | Surfaces |
|---|---|---|---|
| PHerc0125 | all 20,840 | `PHerc0125-constraints.zip`, 54 MB | `PHerc0125-surfaces.zip`, 225 MB |
| PHercParis4 (Scroll 1) | all 18,946 | `PHercParis4-constraints.zip`, 73 MB | `PHercParis4-surfaces.zip`, 312 MB |
| PHerc0139 | 1200 to 8400 | `PHerc0139-constraints.zip`, 31 MB | `PHerc0139-surfaces.zip`, 87 MB |

## Download

GitHub does not take large files, so every zip is cut into parts of up to 45 MB. This downloads one zip, joins its parts and checks it:

```sh
curl -fsSLO https://raw.githubusercontent.com/YKZidan/turncount/results/get.sh
sh get.sh PHerc1545-fit.zip
```

Or by hand: download all parts of a zip, then join them with `cat PHerc1545-fit.zip.part* > PHerc1545-fit.zip` and compare the result with `SHA256SUMS`.

These are automatic results that nobody has checked by hand. On two scrolls with turn numbers placed by people, 97.6 % (Scroll 1) and 77 % (PHerc0139) of the numbers that turncount is sure of are right. On PHerc0332 only 64 % of its sure pairs of neighbouring turns are. [More on the first page](https://github.com/YKZidan/turncount). They are made from the open data of the [Vesuvius Challenge](https://scrollprize.org), and their licence is CC BY-NC 4.0, like that of the data.
