# Results of turncount

This branch holds what [turncount](https://github.com/YKZidan/turncount) made for ten scrolls. The code is on the branch `main`.

## Winding stores and lines for the spiral fitter

| Scroll | Slices | Whole store and lines | Only the numbers that sheetwalk confirms |
|---|---|---|---|
| PHerc0191 | all 18,977 | `PHerc0191-fit.zip`, 71 MB | `PHerc0191-confirmed.zip`, 35 MB |
| PHerc0211 | all 19,416 | `PHerc0211-fit.zip`, 68 MB | `PHerc0211-confirmed.zip`, 33 MB |
| PHerc0257 | all 18,872 | `PHerc0257-fit.zip`, 54 MB | `PHerc0257-confirmed.zip`, 25 MB |
| PHerc0332 | 0 to 8,398 | `PHerc0332-fit.zip`, 25 MB | `PHerc0332-confirmed.zip`, 10 MB |
| PHerc0813 | all 16,993 | `PHerc0813-fit.zip`, 62 MB | `PHerc0813-confirmed.zip`, 30 MB |
| PHerc1218 | all 23,247 | `PHerc1218-fit.zip`, 65 MB | `PHerc1218-confirmed.zip`, 31 MB |
| PHerc1545 | all 20,961 | `PHerc1545-fit.zip`, 66 MB | `PHerc1545-confirmed.zip`, 31 MB |

Each zip has the fitter's default input (`winding_inference/`), the centre line that belongs to it (`umbilicus.json`), an outer shell, without which the fitter stops (`outer_shell/`), the settings with which it counts in a fit (`store_settings.json`) and a README. A `-fit.zip` also has constraint lines and a report, and a `-confirmed.zip` has `confirmed.json`, which says how much is left. [How to use them in a fit](https://github.com/YKZidan/turncount/blob/main/docs/spiral_fit.md). None of these seven has been tried in a fit.

**For a fit take the whole store** and set `loss_weight_dense_spacing` to 150 (its `store_settings.json` still has 600, [here is why](https://github.com/YKZidan/turncount#one-setting-that-gets-most-wrong-turn-counts-right)). [sheetwalk](https://github.com/musicowololo-source/sheetwalk) publishes a store for each of these scrolls, too, so try both.

**The confirmed stores are for checking.** They hold only the numbers that sheetwalk gives as well. On PHerc. 139, 94 % of such pairs up to ten turns apart agree with [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled) (automatic, with errors of its own), against 85 % in turncount's whole store and 80 % in sheetwalk's (91 % when cut to the same size). Fewer pairs get an answer: 11 % against 18 and 26 %. In small fits there they did no better than the whole store. They have no constraint lines. They were chosen with sheetwalk's data (CC BY-NC 4.0), and none of its files is inside.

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
sh get.sh PHerc1545-confirmed.zip
```

Or by hand: download all parts of a zip, then join them with `cat PHerc1545-fit.zip.part* > PHerc1545-fit.zip` and compare the result with `SHA256SUMS`.

These are automatic results that nobody has checked by hand. Of the numbers that turncount is sure of, 97.6 % are right on Scroll 1, by turns that people have placed. On PHerc0139, by the published turns, it is 77 % without five that look faulty and 35 % with them. On PHerc0332 only 64 % of its sure pairs of neighbouring turns are. [More on the first page](https://github.com/YKZidan/turncount). They are made from the open data of the [Vesuvius Challenge](https://scrollprize.org), and their licence is CC BY-NC 4.0, like that of the data.
