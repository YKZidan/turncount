# turncount

**turncount numbers the turns of a rolled scroll, so that nobody has to place turn numbers by hand.** From the public surface prediction of a whole scan it works out which turn every piece of papyrus belongs to. It tests which of its answers are sure, writes the sure ones as winding constraints for the spiral fitter of the [Vesuvius Challenge](https://scrollprize.org), and unrolls the scroll into one surface per turn. It needs four CPU cores and no graphics card.

![A slice of PHerc. 139 with every piece of sheet in the colour of its turn, and a detail with turn numbers](docs/img/PHerc0139_slice4300.jpg)

*PHerc. 139, slice 4300. Left: every numbered piece of sheet in the colour of its turn. There are seven colours, so they repeat. Right: the white square enlarged, with turn numbers counted from the inside. Nobody has corrected anything by hand.*

The challenge says that relative winding annotations "seem to have a great impact on the spiral fit", and that automating them "will boost scalability by a great extent" ([open problems](https://scrollprize.org/2026_open_problems)). It [asks for constraints](https://scrollprize.org/open_problems/winding_annotations) that meet four points. In short:

| Asked for | turncount |
|---|---|
| "Accurate (or have some way to measure its confidence/accuracy)" | Every answer is tested by solving again with disturbed evidence. What passes is right in [97 to 99.6 %](#how-good-are-the-numbers) of cases on Scroll 1. [A second scroll is worse](#where-it-fails) |
| "Fast enough to process entire scroll volumes" | 7,200 slices of PHerc. 139 in 0.9 hours on four CPU cores |
| "Easy to verify" | Tests in seconds, scoring scripts for all tables, and a page of [what fails](#where-it-fails) |
| "General enough to integrate into "global fitters", like the spiral fit" | The fitter reads the files as they are, and [fits better with them](#what-the-constraints-do-in-the-spiral-fit) |

## What the constraints do in the spiral fit

We ran the challenge's own spiral fitter with and without turncount's constraint lines. A line crosses the sheets from the inside out and says how many turns lie between its points. Then we compared the fits with turn numbers that people have placed by hand. None of these fits was given any.

| Given to the fit besides tracks and normals | neighbouring turns | mean per group | all pairs | median error, turns |
|---|---|---|---|---|
| nothing (plain fit) | 85.5 / 82.7 % | 54.3 / 56.7 % | 20.0 / 19.5 % | 1.59 / 1.65 |
| plain fit, corrected with the best single number | 89.0 / 86.1 % | 63.9 / 60.5 % | 50.0 / 49.7 % | 0.50 / 0.51 |
| plain counting of surfaces along rays | 81.5 / 77.5 % | 61.0 / 57.3 % | 35.9 / 37.5 % | 0.73 / 0.70 |
| **turncount's lines** | 92.5 / 90.8 % | 74.7 / 75.4 % | 74.9 / 73.3 % | 0.23 / 0.25 |

*Two seeds, 1 / 2. Share of label pairs with the right number of turns between them, on 20 groups of labels with 2,429 pairs and 173 pairs of neighbours.*

- **The plain fit has the wrong spacing between turns.** Its 20 % are mostly that. So the fair comparison is the second row, which corrects the spacing with the best single number, chosen on the labels themselves. The lines get 25 and 24 points more of all pairs right (95 % intervals 18 to 31 and 10 to 43).
- **The gains per group and for neighbours** are 11 and 15 points, and 4 and 5 points, over the corrected fit. Both seeds have them, but 20 groups are too few to be sure. Two groups hold 88 % of all pairs.
- **Fibers did not get better.** Along hand-traced fibers, 86 / 85 % of the points stay on one turn with the lines, 82 / 84 % in the plain fit and 86 / 88 % in the corrected one. In the second seed the loss of 3 points is more than chance.
- **Plain counting helps less.** It numbers the predicted surfaces along the same rays one after another, without a solver.

![The same place in two fits: without the lines there are extra turns in empty space, with them the turns lie on the sheets](docs/img/PHercParis4_fit_slice15334.jpg)

*Slice 15334, second seed: the turns of the plain fit (left) and of the fit with turncount's lines (right). We chose a place where the sheets lie apart, because the eye can follow them there.*

This is a small test: slices 15200 to 15600 of PHercParis4 and 2,000 steps on a CPU, where a full fit takes 30,000, without the verified patches that the challenge's team uses. The fitter's code is unchanged, but its settings are not. The lines have a loss weight of 20 instead of 2, 100 of them are drawn per step instead of 4, and the loss that snaps them to whole turns is off. With the defaults, constraints hardly count. No weight was tuned on this slab, but two later choices in turncount were made with scores that included it. [How the test works and how to repeat it](eval/fit/README.md).

## Finished scrolls

| Scroll | Slices | Turns | Surfaces | Constraint lines | Hours |
|---|---|---|---|---|---|
| PHerc0125 (Grand Prize) | all 20,840 | 97 | 7,594 cm² | 71,477 | in parts |
| PHercParis4 (Scroll 1) | all 18,946 | 129 | 11,727 cm² | 80,017 | in parts |
| PHerc0139 | 1200 to 8400 | 117 | 3,141 cm² | 29,340 | 0.9 |
| PHerc1447 (Grand Prize), older version | all 24,297 | 113 | 7,783 cm² | 41,644 | in parts |

The surfaces and constraints of the first three can be downloaded from the [results branch](../../tree/results) (782 MB). The hours are for one computer with four cores and 16 GB of memory that was busy with other work too. "In parts" means that a scroll was done in several sittings and the time was not measured. PHerc1447 was made with a version from the day before, whose lines are longer but less sure.

![Three strips of papyrus from inside PHerc. 125 with its fibers](docs/img/PHerc0125_strips.jpg)

*Inside PHerc. 125, one of the thirteen scrolls of the 2027 Grand Prize, which is crushed flat. Three separate pieces of the unrolled strip near slices 14400, 10800 and 7200, each 7.5 x 1.1 cm, 40 % of the way along the strip. Where fibers run on without a break, the surface stays on its sheet. Black places are holes. There are no turn numbers to score this scroll with, nobody has checked it by hand, and its largest connected flat pieces are small, about 12 cm² over four turns. The public data gives its rolling direction only as likely. Some of the outermost surface is the scroll's case and not papyrus.*

## Text on an automatic surface

![Lines of Greek letters on four turns of PHercParis4, laid flat](docs/img/PHercParis4_w046-049_ink.jpg)

![The same piece in the scan](docs/img/PHercParis4_w046-049_scan.jpg)

*Turns 46 to 49 of PHercParis4 (Scroll 1), slices 13200 to 18000: 22 x 5 cm in one connected piece. turncount numbered, unrolled and flattened this surface, and no hand has touched it. Below, the scan on it. Above, the challenge's published 3D ink prediction for this scan (`ink3d-20260428123845-v3-78k-fullsup`) on the same surface. That model was trained on this scroll and is not ours. So the letters show that the surface stays on its sheet over many centimetres. They are not a new reading, and we chose turns where letters are known to be. Black places are holes: the papyrus is torn there, or turncount found no sheet.*

```sh
turncount flatten PHercParis4 --turns 46 49 --slices 13200 18000
turncount picture PHercParis4 --flat work/PHercParis4/z00000-18946-plus/flat/PHercParis4_z13200-18000_w046-049_flat --pixel 4 --rotate --out scan.png
```

## How good are the numbers?

Scored against all turn numbers that people have placed on PHercParis4, in the windows that were not used to tune the weights. Each cell says how many pairs of labels are right, with the 95 % interval from drawing whole groups of labels, and how many of all pairs that covers.

| Turns between two labels | 1 | 2 to 3 | 4 to 8 | 9 or more |
|---|---|---|---|---|
| pairs of labels (groups) | 824 (111) | 1,318 (108) | 1,901 (77) | 2,598 (31) |
| **sure pairs** | **99.6 %** (99.0 to 100), covers 85 % | **98.5 %** (97.2 to 99.6), covers 83 % | **97.1 %** (94.2 to 99.1), covers 83 % | **97.9 %** (95.0 to 99.9), covers 62 % |
| **pairs on one exported line** | **99.6 %** (99.0 to 100), covers 61 % | **97.4 %** (95.3 to 99.1), covers 59 % | **97.9 %** (96.2 to 99.4), covers 53 % | **96.1 %** (92.3 to 100), covers 36 % |
| all numbered pairs, without the check | 97.8 %, covers 89 % | 95.1 %, covers 89 % | 91.8 %, covers 91 % | 70.7 %, covers 88 % |
| plain counting | 99.4 %, covers 84 % | 96.6 %, covers 84 % | 89.9 %, covers 85 % | 70.8 %, covers 84 % |

- **What is sure.** Every part of the scroll is solved again five times with disturbed evidence. Where a slip of one turn would cost little, some answers slip and others don't. A pair is sure if all answers have the same number of turns between its points.
- **Plain counting** counts the predicted surfaces on the way from label to label. It has to be told where the labels are, so it can't number a scroll. For close pairs it is as good as our sure pairs, and better than our numbers without the check. Far apart, the check makes the difference.
- **Few groups hold most of the far pairs.** Two groups hold 59 % of those nine or more turns apart. With every group counted alike, 89 % of the sure ones are right there.
- **How clean the test is.** The weights were tuned on nine other windows. Two later choices were made while looking at scores that included the windows of this table: how the check weighs links when windows are joined, which changed no number here by more than 0.2 points, and that all answers have to agree and not only most.

Over all windows, sure pairs are right in 99.1, 97.6, 96.3 and 98.1 % of cases, and all numbered pairs in 96.7, 92.2, 87.1 and 74.9 %.

## Where it fails

- **One wrong step shifts everything behind it.** That is why far pairs are wrong more often without the check.
- **Large sheets change their number somewhere.** Half of the hand-checked patches of PHercParis4 have one number throughout, and 71 % of all their points are on the main turn of their patch: 90 % on small patches, 63 % on the largest. Every surface has a trust value for this. Of two points on one patch, some 2 mm apart, 83 % have the same number. Where the trust of both is at least 0.95, it is 94 %, and that keeps 42 % of them.
- **A second scroll is worse.** On PHerc0139, slices 1200 to 8400, with no setting changed, against the turns 23 to 59 that the challenge has published as finished surfaces. Share of pairs right, along the exported lines:

  | Turns apart | 1 | 2 to 3 | 4 to 8 | 9 or more | lines without any mistake |
  |---|---|---|---|---|---|
  | all published turns | 85.0 % | 69.7 % | 52.0 % | 14.5 % | 34 % |
  | without five of them | 94.4 % | 88.7 % | 83.0 % | 69.7 % | 80 % |

  The first row counts every difference as our mistake. The second leaves out w035, w041, w045, w046 and w050, and all pairs with one of them in between. Two of these surfaces are partial. The other three seem to [share a sheet with a neighbour](docs/surface_check.md), which would shift every count across them. We chose the five with turncount's own numbers and the scan, so the second row is not an independent test. The numbers outside the lines are weaker: without the five, 82 % of neighbouring pairs are right.
- **Nothing tells you that a whole scroll is right.** `report.json` says how well a result agrees with its own evidence, no more.
- **It depends on the surface prediction.** The input is the challenge's own, made by a trained network. Where that network misses a sheet or merges two, so does turncount.

## Checking finished surfaces

The turn numbers can also be compared with surfaces that exist. `turncount audit` does this in some minutes after a run. Of the 36 pairs of neighbours among the published turns of PHerc0139, it finds 33 one turn apart. In the other three, w041 and w042 seem to lie on one sheet, so do w045 and w046, and the sheet between w046 and w047 seems to have no surface. The distances between the surfaces say the same. [Figures, pictures and what is unclear](docs/surface_check.md).

## Install

You need Linux or macOS, Python 3.10 or later and a C++17 compiler (g++ or clang). It has been tested on Linux with Python 3.13 and 3.14 and g++ 13.

```sh
git clone --single-branch https://github.com/YKZidan/turncount
cd turncount
python -m venv .venv
source .venv/bin/activate
pip install ".[test]"
pytest
```

The tests take a few seconds and need no network. The compiled part is tuned to the machine it is built on. To build a wheel for other machines, set `TURNCOUNT_PORTABLE=1` first.

## Use

Everything for one scroll:

```sh
turncount run PHerc0139
```

A part of it, to try it out (about 5 minutes and 3 GB of memory, most of it for reading the scan):

```sh
turncount run PHerc0139 --z0 4000 --z1 4800
turncount picture PHerc0139 --z0 4000 --z1 4800 --slice 4300 --corner 3300 2300 --size 200 --numbers --out slice.png
```

You get surfaces in tifxyz form to open in VC3D, winding constraints that `vc_object_ingest` and the spiral fitter take as they are, the settings that the fitter needs with them, and a quality sheet.

- [All steps, options and output files](docs/usage.md), and how to repeat every score on this page
- [Constraints in a spiral fit](docs/spiral_fit.md): what to change in the fitter's settings, and why
- [The method](docs/method.md): how it works, with all weights and where they come from

## How it works

The surface prediction is cut into small pieces of sheet. Neighbouring pieces are linked as "same sheet" or "next sheet". The whole numbers that go against the least evidence are found by minimum cuts, first in windows of 400 slices, then for the whole scroll at once.

## Related work

- [`vc_wgraph`](https://github.com/ScrollPrize/villa/blob/ecd2c46e6d4c97efb8f18b3b1e0af4cb5f66e3ce/vesuvius/docs/wgraph.md) in villa is the challenge's own winding graph. It links traced fibers and solves for their windings with a least absolute error on a graphics card, then rounds. turncount numbers pieces of sheet from the surface prediction, solves for whole numbers directly on a CPU, and says which of them are sure. We have not compared the two.
- [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) (Matt Watts, November 2026) is the closest outside villa. It also gives whole turn numbers by minimum cuts under a convex cost, on a CPU. Its nodes are the published spiral tracks, and it was run on bands of PHerc0343, PHerc0175A and PHerc0483B. turncount starts from the surface prediction itself, joins windows over a whole scroll, writes constraints for the spiral fitter, and is scored on turn numbers placed by hand. We have not run the two on the same data.
- [winding-sync](https://github.com/abundantjoe/winding-sync) (Joseph Balmaceda, 2026) takes relative windings from the scan by structure tensors and reconciles them as whole numbers with least absolute error. That is the same principle, published earlier. The evidence, the scale and the tests differ.
- [winding-ruler](https://github.com/pscamillo/winding-ruler) (pscamillo, 2026) measured how much human windings move the spiral fit, and found that three automatic generators made the fit worse, and that human windings add little where verified patches are dense. That may hold for our lines too. The settings it takes to make constraints count are in [docs/spiral_fit.md](docs/spiral_fit.md).
- [ThaumatoAnakalyptor](https://github.com/schillij95/ThaumatoAnakalyptor) and the graph solvers in [villa](https://github.com/ScrollPrize/villa) number patches or instances of sheet by winding angle.
- The winding model in villa's spiral fitting predicts turn crossings along rays with a neural network.
- [winding-field](https://github.com/LimeGS/winding-field) (Leonel Wainer) and [HercUnwrap](https://github.com/jimmylomro/hercUNet) (Jaime Lomeli-Rodriguez) fit a smooth winding coordinate instead of whole numbers for pieces of sheet.
- windcon (Pray Apostel) extracts same-turn constraints from the scan, and there are tools to place, check and assign winding annotations by [Jashanjot Singh Gill and Nhat Nam Tran](https://scrollprize.org/winners), Sergei Evland and Thomas Kelly.
- The whole-number problem is the one of phase unwrapping. The jump moves are those of Bioucas-Dias and Valadão (2007). Laying the sheet flat follows Sorkine and Alexa (2007) and Liu et al. (2008).

## Who made this

Made by Youssef Zidan. The code and the text were written by an AI coding agent for this entry, and tested on the public scans as described above.

## License

The code is under the [MIT license](LICENSE). What it writes comes from the open data of the Vesuvius Challenge, which is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so the surfaces, constraints and pictures are under that license too. The data is the challenge's dataset "Vesuvius Challenge - CT Scans of Herculaneum Papyri", with its surface, density and ink predictions. How to cite it is on the [data page](https://scrollprize.org/data).
