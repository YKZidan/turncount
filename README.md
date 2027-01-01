# turncount

**One setting of villa's spiral fitter, `loss_weight_dense_spacing`, looks far too low at its default of 12. At 150, 93 % of the hand-marked turn counts are right instead of 76 %, in the one section tested in full.** Those full fits, on Scroll 1, are by the author of [PatchTies](https://github.com/mikulrai/PatchTies), who tested our proposal. The price is 27 % more jumps along the fibers. In our own, smaller fits on three scrolls 150 counts better than 12, too. Two of those pairs ran all 30,000 steps, on a coarser grid, and there neither lead alone is certain. A full fit on a second scroll is missing.

```json
{"loss_weight_dense_spacing": 150}
```

![Full fits of PatchTies at 12, 50, 150 and 600: pairs with the right count go from 76 to 83, 93 and 93 %, jumps along the fibers from 401 to 441, 508 and 628](docs/img/full_fits.png)

*The numbers are those of PatchTies, two fits for each value, drawn by us. The scale on the left begins at 70 %.*

**[Try it with one command](#see-it-for-yourself)**, without a graphics card.

turncount itself is the program that led us there: it numbers the turns of a whole scroll on four CPU cores and writes the file that this weight acts on, a "winding inference store". For seven scrolls [the files are ready](#take-the-files). [jury](https://github.com/RaduGoga/jury), by Radu Goga, uses its count as one of four.

<a id="one-setting-that-gets-most-wrong-turn-counts-right"></a>

## Where 150 has been tried

![Eleven comparisons of 12 and 150 on three scrolls: in each one 150 has more pairs right, from 3 to 32 points more](docs/img/where_150.png)

*The eleven rows of the table below, all in the fitter's default spacing mode. Two seeds for PatchTies' fits and for the six blocks with turncount's store, one for the others.*

A pair is two marked points, and it is right if the fit has the right number of turns between them. The last column is the share of points of traced fibers that stay on one turn, as they should.

| Where | Fits | Pairs right, 12 to 150 | On one turn, 12 to 150 |
|---|---|---|---|
| Scroll 1, slices 8,500 to 9,000 | **full fits of PatchTies**, two seeds | **76 to 93 %** | 401 to 508 jumps, fewer is better |
| Scroll 1, 11,200 to 11,600 | ours, all 30,000 steps, coarser grid, one seed | 61 to 70 %, not certain | 76 to 81 % |
| Scroll 1, 15,200 to 15,600 | the same | 61 to 72 %, not certain | 89 to 88 % |
| Scroll 1, 8,400 to 9,600 | ours, 6,000 steps, one seed | 62 to 76 % | 60 to 65 % |
| Scroll 1, 14,000 to 14,400 | ours, 6,000 steps, with checked patches, one seed | 97 to 100 % | 88 to 87 % |
| Scroll 1, 16,800 to 17,200 | the same | 54 to 86 % | 84 to 83 % |
| Scroll 1, six blocks | ours, 2,000 large steps, turncount's store, two seeds | 57 to 85 % | 77 to 76 % |
| the same six blocks | ours, 2,000 large steps, the challenge's store, one seed | 56 to 79 % | 77 to 78 % |
| PHerc. 139, two blocks | ours, 6,000 steps, sheetwalk's store, one seed | 35 to 63 % | |
| PHerc. 139, five blocks | ours, 2,000 large steps, turncount's store, one seed | 33 to 55 % | |
| PHerc. 332, two blocks | ours, 6,000 steps, sheetwalk's store, one seed | 28 to 47 % | 78 to 73 % |

On PHerc. 139 the yardstick is [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled). By the challenge's published turns the two blocks go from 46 to 56 % without five doubtful ones, and from 28 to 41 % with all of them. The five blocks go from 52 to 66 % without, and with all of them no gain is certain.

- **On Scroll 1 most of the gain is better spacing of the turns.** One correction of the spacing, learned from the marks, takes away most of 150's lead in most of our slower fits there (17 points become 4, 14 become 2 on the longer section, and 11 become 1 on slices 15,200 to 15,600, but on 11,200 to 11,600 nothing is lost). A fit can't make that correction by itself, because it needs marks. The weight needs none. On the other two scrolls most of the lead stays in our fits with smaller steps (28 of 28 points on PHerc. 139, 13 of 19 on PHerc. 332).
- **The price** is in the full fits: 27 % more jumps along the fibers at 150, 56 % at 600, and 14 and 52 % more along checked patches that the fits had not seen.
- **The unrolled surface:** on our longer section it lies better at 150. Of the points of checked patches that the fits had not seen, 62 % are within 5 voxels of it instead of 59 (by chance it would be about 52), and 80 % on the right turn instead of 76. That is one section, one seed and 6,000 of 30,000 steps, and up to there the lead [does not shrink](docs/weight.md#is-it-only-a-faster-start-or-another-seed). In short fits on six blocks a heavier weight shows [no clear change](docs/weight.md#patches-that-the-short-fits-had-not-seen), and on two blocks where the patches were in the fit it follows them [less closely](docs/weight.md#what-it-costs-the-surface). Predicted ink is level where we measured it.
- **What is open:** the full fits cover one section of one scroll, with pairs 1 to 6 turns apart that PatchTies' author had looked at before. That author calls no value the best and wants 150 tested elsewhere before anyone makes it a default. The store in those fits was made along a fit that had used such marks. With turncount's, which has not seen them, the gain is there in our short fits ([57 to 85 %](docs/weight.md#a-store-that-has-not-seen-the-marks), two seeds, 13 points of it, 3 to 26, left after the correction of the spacing), and about as large as with the challenge's store in the same fits (56 to 79 %). On PHerc. 332 about half of the pairs are still wrong at 150.
- **We are not the first to raise it.** An open [pull request 3100](https://github.com/ScrollPrize/villa/pull/3100) to villa by praysmld, whose work goes back to November, uses 360 in full fits, in the fitter's other spacing mode and together with other changes. There 600 gave too few turns on PHerc. 343. We had proposed 600 from small fits, and PatchTies' test showed that 150 counts as well and costs less.

[Everything about these fits](docs/weight.md): the table of PatchTies, all our tables, the rules that we wrote first, and what failed. [A one-page note with a small patch](docs/villa/README.md) is there for villa.

## See it for yourself

This fits one small part of Scroll 1 twice with the model and losses of villa's fitter, unchanged, at 12 and at 150, scores both by points that people have placed, and draws the picture below. You need Linux or a Mac with an Apple chip (macOS 14 or newer), git and a C++ compiler, about 6 GB of memory and 3 GB of disk (up to 8 GB on Linux if pytorch.org can't be reached). You need no graphics card. The two fits took 82 minutes on our busy Linux computer. On a MacBook Air with an M5 the same two fits, side by side, took 11 minutes. There 30 and 83 % of the pairs were right (mean per row of hand-placed turns), against 28 and 79 % on our Linux computer. The script downloads Python, its packages, the code and 2 GB of public data into one new folder, `check-150` in your home folder, and installs nothing outside it. Two packages that such a fit never uses are replaced by empty ones.

```sh
curl -fsSLO https://raw.githubusercontent.com/YKZidan/turncount/main/eval/fit/check-150.sh
bash check-150.sh
```

![The longest row of hand-placed turns in two small fits: with weight 12, 2 of 43 points have the right count from the first one, with 150 it is 34 of 43](docs/img/check_150.png)

*Slices 16,800 to 17,200 of Scroll 1, 2,000 steps, tracks and the challenge's store, one seed. On our computer: pairs right 28 and 79 %, points of traced fibers that stay on one turn 82 and 83 %. This block shows a large gain. On another one 12 is nearly right already ([both](docs/weight.md#with-smaller-steps)).*

**In your own fit** nothing needs to be installed. `fit_spiral.py` on the command line reads the setting from one variable. (The fit service of VC3D doesn't read it. Set the weight there in the fit's settings.) Put it in front of your usual command, and compare with a run without it:

```sh
FIT_SPIRAL_CONFIG_OVERRIDES='{"loss_weight_dense_spacing": 150}' python fit_spiral.py ...
```

If you use overrides already, add the setting inside the same braces. In villa's default mode (`dense_spacing_mode` is `winding_model`) the weight acts through the winding inference store, and only inside the outer shell. In the mode `grad_mag` it acts through the density volume, and needs no store.

## The turn counter

turncount makes its store from the public surface prediction and lasagna volumes. It trains no network (its weights were tuned on parts of Scroll 1).

- **In a fit:** at a weight of 600 a fit with its store keeps the surface that a fit without a store loses. Of the points of patches that the fits had not seen 80 % are on the right turn instead of 76, with a fifth fewer jumps. At 12 the two are level (six blocks of Scroll 1, short fits, two seeds. It is the only one of six comparisons that passes [the rule we wrote first](docs/weight.md#patches-that-the-short-fits-had-not-seen)). It has no certain lead over the challenge's own store, where there is one, and on PHerc. 139 sheetwalk's store fitted better. It has not been in a full fit.
- **As a second count:** for seven scrolls we cut its store down to the numbers that [sheetwalk](https://github.com/musicowololo-source/sheetwalk), by another author, gives as well. On PHerc. 139, 94 % of the pairs in what is left are right, against 85 % in the whole store and 80 % in sheetwalk's. Only 11 % of the pairs get an answer, against 18 and 26 %. Agreement is no proof, because both programs read the same surface prediction. And in a fit the confirmed store is no better than the whole one. [All of it, and how far to trust it](docs/confirmed.md).

## Take the files

turncount has numbered these Grand Prize scrolls over their whole height. Six have a store ready (PHerc0125 has lines and surfaces, and PHerc1447 nothing yet). The [results branch](../../tree/results) has the fitter's default input, a "winding inference store", for six of them and for PHerc0332, each with its constraint lines and the centre line that it belongs to. **For a fit take `NAME-fit.zip`,** which has the whole store and the lines. Or take sheetwalk's, which its author publishes for each of these scrolls and which did better in our small fits. `NAME-confirmed.zip` (10 to 35 MB) has only the numbers that sheetwalk confirms, for checking. Surfaces are there for PHerc0125, PHerc0139 and Scroll 1. `turncount run` makes them for the others, and [`python -m turncount.confirm`](docs/usage.md#keep-only-what-a-second-program-confirms) keeps what a second program says as well.

| Scroll | Slices | Turns | Area of all surfaces | Stable pieces | On the branch | Begin with slices (agreement) |
|---|---|---|---|---|---|---|
| PHerc0191 | 18,977 | 103 | 6,927 cm² | 28% | confirmed store, store, lines | 3,300 to 4,300 (62 %) |
| PHerc0257 | 18,872 | 90 | 4,829 cm² | 28% | confirmed store, store, lines | 12,800 to 13,800 (52 %) |
| PHerc0813 | 16,993 | 93 | 4,061 cm² | 29% | confirmed store, store, lines | 12,600 to 13,600 (55 %) |
| PHerc1218 | 23,247 | 73 | 4,457 cm² | 30% | confirmed store, store, lines | 14,300 to 15,300 (60 %) |
| PHerc1545 | 20,961 | 87 | 5,118 cm² | 32% | confirmed store, store, lines | 2,600 to 3,600 (59 %) |
| PHerc0125 | 20,840 | 97 | 7,594 cm² | 36% | lines, surfaces | |
| PHerc0211 | 19,416 | 81 | 4,764 cm² | 34% | confirmed store, store, lines | 7,800 to 8,800 (71 %) |
| PHerc1447 | 24,297 | 123 | 7,757 cm² | 43% | nothing yet | |

![A film through PHerc. 1545 from one end to the other, with one colour per turn](docs/img/PHerc1545.webp)

*PHerc. 1545. Red is the innermost turn. Mixed colours mean wrong or unsure numbers, and the thin line around it is its case.*

**Where to begin.** The last column names the 1,000 slices in a row in which sheetwalk confirms the largest share of turncount's numbers, and that share. PHerc0332 has 600 to 1,600 (68 %). [Why that helps, and its limits](docs/confirmed.md#where-to-begin).

"Stable pieces" is the share of pieces whose number survives at least 95 % of the runs with disturbed evidence. Nobody has placed turn numbers by hand in these scrolls, so we can't say how many of ours are right, except on PHerc1447, by published surfaces ([below](#where-it-fails)). sheetwalk has numbered surfaces of all eight. [wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge) has stores of version 3 for PHerc0125 and PHerc1447: try those first. windsync has a field for PHerc0211.

This downloads one, joins its parts and checks it:

```sh
curl -fsSLO https://raw.githubusercontent.com/YKZidan/turncount/results/get.sh
sh get.sh PHerc1545-fit.zip
```

**Use it in three steps** ([with every setting explained](docs/spiral_fit.md)):

1. Name `winding_inference` and `umbilicus.json` in the fitter's input manifest.
2. Import the outer shell, unless your scroll has a real one: `vc_object_ingest --db scroll.vcobj --author me --tag spiral-outer-shell --surface outer_shell`. The fitter stops without a shell. With `input_use_outer_shell` off it runs, but leaves the store out without a word.
3. Merge `store_settings.json` into your settings. In `NAME-fit.zip` the weight in it is still 600: change it to 150. It also sets `shell_min_confidence` to 0, where the full fits above kept 0.25.

`eval/fit/check_store.py` asks villa's own code whether it would use a store: of these seven it counts 98.8 to 99.9 % of the pairs, and 99.7 to 100 % in the confirmed ones, at the places we asked about. None of the seven has been in a fit yet.

A heavy weight enforces wrong numbers too. Where the count is poor, a lower one may be better. On PHerc. 332, where turncount's own count is weak, 150 still helped with sheetwalk's store. We have not tried it there with ours.

To make them for another scroll:

```sh
turncount run PHerc0826
```

## What else to know

- **It marks the numbers that it is sure of, and is not equally right everywhere.** On Scroll 1 it is sure of 74 % of all labelled pairs, and 97.6 % of those are right (98.0 % where it was not tuned). On PHerc. 139 it is sure of 39 %, and 77 % are right, if five published turns are left out that seem to be faulty. With them it is 29 %, and only 35 % are right. On PHerc. 332 it is sure of 15 %, and even for neighbouring turns only 64 % are right.
- **For the best count of a whole scroll, use another tool:**
  - [sheetwalk](https://github.com/musicowololo-source/sheetwalk) came out a day earlier, numbers all thirteen Grand Prize scrolls, covers more of the papyrus and writes stores for the fitter as well. In a test by its author, [foliation](https://github.com/saksham-loonker/SpiraFolia) has the right turn at 92 % of its points on PHerc0139, sheetwalk at 89 % and turncount at 62 %.
  - [sheetvote](https://github.com/samvsnvsn/sheetvote) has the fullest input to a spiral fit: patches on which several tracings agree, numbered with sheetwalk's windings, for all thirteen Grand Prize scrolls and tested by its author in fits of full length on Scroll 1.
  - [windvote](https://github.com/Polymindefinitivo/windvote) is better over long distances on Scroll 1, and [jury](https://github.com/RaduGoga/jury) fuses four counts, turncount's among them, into a better one.
  - [windsync](https://github.com/mevlanayalcin/vesuvius-windsync)'s field is the better answer where turncount is unsure. The two together have 86 % of all labelled pairs of Scroll 1 right, where turncount alone has 76 % and windsync's field from turncount's store 70 % ([test](eval/windsync/README.md)).
- **What turncount adds** is a second count to check a first one with, and a mark on the numbers it is sure of.

## Where it fails

- **One wrong step shifts everything behind it.** On PHerc0139 the exported lines count neighbouring turns right in 85 % of cases, and turns nine or more apart in 15 % ([more](docs/accuracy.md#a-second-scroll)).
- **It doesn't count better than the challenge's networks.** Where turncount is sure the two are about level. Over all that its rays cover on PHerc1447, its store is the poorer one: 65 against 76 % ([the test, which failed](eval/networks/README.md)).
- **Where a scroll is in loose pieces**, as PHerc1447 near slice 12000, its numbers can be off by many turns.
- **It takes the case that a scroll lies in for papyrus.** In the slices that we looked at of seven of the eight Grand Prize scrolls above, part of the outermost turn is the case.
- **Nothing tells you that a whole scroll is right.** `report.json` says how well a result agrees with its own evidence, no more.
- **It depends on the surface prediction** of the challenge's trained network. Where that misses a sheet or merges two, so does turncount.
- **Joining costs turns.** It solves windows of 400 slices and joins them, which adds about 5 wrong steps per 1,000 on Scroll 1. The constraint lines leave those steps out.

## What a surface looks like

![Lines of Greek letters on four turns of PHercParis4, laid flat](docs/img/PHercParis4_w046-049_ink.jpg)

*Turns 46 to 49 of Scroll 1, 22 x 5 cm in one piece, unrolled and flattened by turncount without any correction by hand. The 3D ink prediction on it is the challenge's and was trained on this scroll, and we chose a place where letters are known to be. It shows that the surface stays on its sheet ([the same piece in the scan](docs/ink.md)).*

A chosen place proves little, so here are also [four random places from each of four scrolls](docs/random_places.md), good and bad.

## Install

You need Linux or macOS, Python 3.10 or later and a C++17 compiler ([tested versions](docs/usage.md#install)).

```sh
git clone --single-branch https://github.com/YKZidan/turncount
cd turncount
python -m venv .venv
source .venv/bin/activate
pip install ".[test]"
pytest
```



## More

- [All steps, options and output files](docs/usage.md), and how to repeat the accuracy scores and the film
- [Stores and constraints in a spiral fit](docs/spiral_fit.md)
- [The method](docs/method.md): the surface prediction is cut into small pieces of sheet. Neighbouring pieces are linked as "same sheet" or "next sheet", and the whole numbers that go against the least evidence are found by minimum cuts
- [Accuracy in detail](docs/accuracy.md)
- [Related work](docs/related_work.md). Besides those named above, the closest are the challenge's winding graph `vc_wgraph`, [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts, [winding-sync](https://github.com/abundantjoe/winding-sync) by Joseph Balmaceda, and [windcert](https://github.com/Raj037/windcert), which also writes stores without a graphics card, for parts of scrolls

## Who made this

Made by Youssef Zidan. The code and the text were written by an AI coding agent for this entry, and tested on the public scans as described above.

## License

The code is under the [MIT license](LICENSE). What it writes comes from the open data of the Vesuvius Challenge, which is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so the surfaces, constraints and pictures are under that license too. The confirmed stores hold turncount's numbers, chosen with [sheetwalk](https://github.com/musicowololo-source/sheetwalk)'s data, which is under CC BY-NC 4.0 as well. The data is the challenge's dataset "Vesuvius Challenge - CT Scans of Herculaneum Papyri", with its surface, density and ink predictions. How to cite it is on the [data page](https://scrollprize.org/data).
