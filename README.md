# Results of turncount

This branch holds the surfaces and the winding constraints that [turncount](https://github.com/YKZidan/turncount) made for three scrolls. The code is on the branch `main`.

| Scroll | Slices | Constraints | Surfaces |
|---|---|---|---|
| PHerc0125 | all 20,840 | `PHerc0125-constraints.zip`, 54 MB | `PHerc0125-surfaces.zip`, 225 MB |
| PHercParis4 (Scroll 1) | all 18,946 | `PHercParis4-constraints.zip`, 73 MB | `PHercParis4-surfaces.zip`, 312 MB |
| PHerc0139 | 1200 to 8400 | `PHerc0139-constraints.zip`, 31 MB | `PHerc0139-surfaces.zip`, 87 MB |

GitHub does not take large files, so every zip is cut into parts of up to 45 MB. This downloads one zip, joins its parts and checks it:

```sh
curl -fsSLO https://raw.githubusercontent.com/YKZidan/turncount/results/get.sh
sh get.sh PHerc0139-constraints.zip
```

Or by hand: download all parts of a zip, then join them with `cat PHerc0139-surfaces.zip.part* > PHerc0139-surfaces.zip` and compare the result with `SHA256SUMS`.

These are automatic results that nobody has checked by hand. How often their turn numbers are right is measured on the [first page of turncount](https://github.com/YKZidan/turncount#how-good-are-the-numbers). They are made from the open data of the [Vesuvius Challenge](https://scrollprize.org), and their licence is CC BY-NC 4.0, like that of the data.
