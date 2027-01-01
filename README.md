# turncount

**villa's spiral fitter often miscounts the turns of a rolled scroll. One weight, set to 150 instead of 12, repaired most of that in the one section where it has been tested in full.** We found in small fits that the weight is far too low, and proposed 600. The author of [PatchTies](https://github.com/mikulrai/PatchTies) then tested the idea in full fits on one section of Scroll 1: at 150, 93 % of the hand-marked pairs have the right count, against 76 %. The price is 27 % more jumps along the fibers. In our small fits the surface also follows the checked patches that it was given a little less closely. In small fits on a third scroll, PHerc. 332 (two blocks, one seed), 150 raises the pairs right from 28 to 47 %, so about half are still wrong there.

```json
{"loss_weight_dense_spacing": 150}
```

![Full fits of PatchTies at 12, 50, 150 and 600: pairs with the right count go from 76 to 83, 93 and 93 %, jumps along the fibers from 401 to 441, 508 and 628](docs/img/full_fits.png)

*The numbers are those of PatchTies, two fits for each value, drawn by us. The scale on the left begins at 70 %.*

**[Try it with one command](#see-it-for-yourself)**, without a graphics card.

turncount itself numbers the turns of a whole scroll on four CPU cores and writes the file that this weight acts on, a "winding inference store". For seven scrolls [the files are ready](#take-the-files).

## One setting that gets most wrong turn counts right

villa's spiral fitter has a loss for the spacing of the turns, `loss_weight_dense_spacing`. Its default weight is 12. [Our own fits](#one-number-in-the-fitter) are small ones. **The author of [PatchTies](https://github.com/mikulrai/PatchTies) has tried a heavier one in full fits,** with 30,000 steps and a rule written down first. The fits, the numbers and the values in between are theirs:

| `loss_weight_dense_spacing`, full fits, two seeds each | hand-marked pairs with the right number of turns between them | jumps to another turn along hand-traced fibers |
|---|---|---|
| 12, villa's default | 75.3 and 76.0 % | 406 and 396 |
| 50 | 80.7 and 85.8 % | 417 and 465 |
| **150** | **92.5 and 92.7 %** | 505 and 510 |
| 600 | 93.4 and 92.5 % | 629 and 626 |

- **The gain:** 17 points, at 150 (95 % interval 13 to 22) as at 600 (13 to 23). Nothing else changes: the same patches and the same winding inference.
- **The price:** the fitted turn jumps more often along a fiber that stays on one sheet, by 27 % at 150 and by 56 % at 600. Along the checked patches in the fit it is 14 and 91 %. Along patches that were held out it is 14 and 52 %.
- **The surface** gets better in two of PatchTies' measures at 600: it crosses from sheet to sheet 41 times per metre in place of 51, and 64 % of it lies on one winding of the team's own surface, against 53 %. Two others, the area of held-out patches and the share close to a predicted sheet, show no clear change. At 150 only the area of held-out patches was measured, with no clear change. **Our own small fits point to a cost:** on two blocks of Scroll 1, 74 and 78 % of the points of checked patches lie within 5 voxels of the fitted surface at 12, 70 and 72 % at 150, and 63 and 67 % at 600. These patches were in the fits, and no rule was written before. The share of the surface with predicted ink is level ([numbers](docs/weight.md#what-it-costs-the-surface)). So on those two blocks we claim a better count, and not a better surface.
- **What we recommend now is 150, not our 600.** To try it, put the line above into `FIT_SPIRAL_CONFIG_OVERRIDES` and compare with your default. In our own fits with smaller steps 150 was ahead of 12 and of 600 on both blocks, and lost few fibers ([below](#one-number-in-the-fitter)).
- **What is open:** these fits cover one section of one scroll, slices 8,500 to 9,000 of PHerc. Paris 4. The pairs are 1 to 6 turns apart, and PatchTies' author had looked at them while designing the method. That author calls no value the best and wants 150 tested elsewhere before anyone makes it a default. We did that in small fits on PHerc. 139, where it kept at least two thirds of the gain of 600 ([below](#one-number-in-the-fitter)), and on PHerc. 332, two blocks, one seed, where it raised the pairs right from 28 to 49 % in short fits and from 28 to 47 % with smaller steps. The price: fiber points that stay on one turn went from 78 to 74 % in the short fits and from 78 to 73 % with smaller steps ([numbers](docs/weight.md#a-third-scroll)). A full fit of either is missing. On Scroll 1 there is room elsewhere, too: in PatchTies' full fits of two other windows of 1,000 slices the default has 73 to 87 % of the pairs right. Nobody has tried 150 there. In our own pair with the full 30,000 steps, slices 11,200 to 11,600 of Scroll 1, 60.7 and 70.4 % of the pairs are right at 12 and 150, mean of 28 rows, one seed ([numbers](docs/weight.md#full-length-on-other-sections)). On a section three times as long, 59.2 and 62.0 % of the points of checked patches that the fits had not seen lie within 5 voxels of the surface at 12 and 150 ([numbers](docs/weight.md#the-surface-on-a-longer-section)).
- **We are not the first to raise it.** An open [pull request 3100](https://github.com/ScrollPrize/villa/pull/3100) to villa by praysmld, whose work goes back to November, uses 360 in full fits, in the fitter's other spacing mode (`grad_mag`) and together with a changed loss and a measured density. It also shows a limit: there 600 gave too few turns on PHerc. 343, and 1,000 bent a sheet of PHerc. 0211 until its letters were gone.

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

## One number in the fitter

This is where the setting comes from: villa's own fitter, unchanged, on blocks of 400 slices, with 2,000 large steps on a CPU. The rules were written before the fits that count. Share of pairs right, mean per group of labels (AndreasHad's rows: all pairs up to ten turns apart):

| small fits, two seeds | weight 12 | weight 600 |
|---|---|---|
| Scroll 1, six blocks, no store (density taken from labels. With villa's default 600 has 52 %) | 51 % | 82 % |
| Scroll 1, six blocks, the challenge's store | 57 % | 85 % |
| Scroll 1, five blocks, the challenge's store and checked patches | 72 % | 89 % |
| PHerc. 139, five blocks, turncount's store, by [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled) (automatic, from the challenge's winding model v3, with errors of its own) | 34 % | 64 % |
| the same fits, by the challenge's published turns without five doubtful ones | 56 % | 70 % |

**150 on the second scroll.** Five blocks of PHerc. 139, small fits, one seed: by AndreasHad's unrolling 33, 55 and 64 % of the pairs are right at 12, 150 and 600, and by the published turns without five doubtful ones 52, 66 and 67 %. By the rule that we wrote before these fits, 150 holds there: it has at least two thirds of the gain of 600, though not all of it. These fits have tracks and large steps, and turncount's store. With every published turn, the doubtful ones too, no gain is certain (28 and 33 %, and 150 is behind 12 on two of five blocks). Without a store the weight brought no certain gain on this scroll.

With smaller steps the gain of store and weight together holds, by a rule written before: on two blocks of PHerc. 139, one seed, 29 % of the pairs are right without a store at 12, and 59 % with turncount's at 600. Of that, the weight alone brings the step from 34 to 59 % (turncount's store at 12 and at 600; 47 to 59 % by the published turns without five), though counting every published turn, one of the two blocks shows no gain.

![The same row of 44 hand-counted turns in a fit with weight 12 and in one with 600: 7 and 42 of the other 43 points have the right count from the first one](docs/img/weight_before_after.jpg)

*Two short fits. Slice 16920 of Scroll 1, the longest row of hand-placed turns in the test, with the challenge's store and checked patches. Orange: where the fit puts the turns. At 12 it slips by one turn after the eighth point and by another near the end, so everything behind it is off: 7 of 43 points have the right count from the first one, against 42. Counted from the best point it is 32 against 42.*

- **Why it helps:** at 12 the spacing loss hardly pulls beside the tracks and patches, and the turns are spread wrongly over the radius: too many inside, too few outside. In the short fits with tracks on Scroll 1, that is about half of the gain. We know that because one correction of the spacing, learned from the labels, takes away half of the lead. In the short fits with checked patches it takes away almost nothing, and with smaller steps nearly all: there 600 leads 12 by 14.8 points before the correction and 2.2 after, and 150 by 17.4 and 3.7.
- **With smaller steps 150 did best.** Two blocks of Scroll 1, checked patches, the challenge's store, a third of the learning rate and three times the steps, one seed. The columns give both blocks, and no rule was written for this comparison:

  | weight | pairs right | points of traced fibers that stay on one turn |
  |---|---|---|
  | 12 | 97 and 54 % | 88 and 84 % |
  | **150** | **100 and 86 %** | 87 and 83 % |
  | 600 | 100 and 81 % | 83 and 81 % |

  A weight that starts at 600 and falls to 12 [failed](docs/weight.md#with-smaller-steps).

- **turncount's store** has no certain lead over the challenge's own one, where there is one: 57 % each at 12, 92 against 85 % at 600. It has not been in a full fit.
- **For PHerc. 139 sheetwalk's store fitted better.** In the fits with smaller steps, at 600, 72 % of the pairs are right with it and 59 % with turncount's, by AndreasHad's unrolling. By the published turns without five the two are level (57 and 59 %).

[All fits, tables and limits](docs/weight.md). There is [a one-page note with a small patch](docs/villa/README.md), and `eval/fit/fair_test.py` repeats the large-step fits on Scroll 1. The scripts for the fits with smaller steps, for the PHerc. 139 and PHerc. 332 fits, for the scores by AndreasHad's unrolling and for the surface measures aren't in this repository yet. [All scores and settings, and an earlier test that was unfair](eval/fit/README.md).

## Numbers that a second program confirms

turncount makes its store from the public surface prediction and lasagna volumes, for a whole scroll in a few hours. It trains no network (its weights were tuned on parts of Scroll 1). [sheetwalk](https://github.com/musicowololo-source/sheetwalk), by another author, does the same job in another way. For [seven scrolls](#take-the-files), six of them Grand Prize scrolls, we have cut turncount's store down to the numbers that sheetwalk gives as well. They are fewer, and more of them are right. We could check that on a scroll outside the seven:

| PHerc. 139, five blocks, by [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled): pairs right | 1 turn apart | 2 to 3 | 4 to 6 | 7 to 10 | all of these | pairs that get an answer |
|---|---|---|---|---|---|---|
| turncount's store | 98 % | 88 % | 76 % | 62 % | 85 % | 18 % |
| sheetwalk's store | 91 % | 82 % | 76 % | 69 % | 80 % | 26 % |
| sheetwalk's, cut to the same size by its own confidence | 96 % | 91 % | 88 % | 86 % | 91 % | 11 % |
| **what both say** | **98 %** | **94 %** | **91 %** | **89 %** | **94 %** | 11 % |

In each of the five blocks what both say is ahead of sheetwalk's cut store, by 2 to 6 points. sheetwalk counted another scan, so our comparison may be unfair to it: with a stricter one the lead halves. We found this after the stores existed, so it is an observation and not a test with rules set before.

**In a fit the confirmed store is no better than the whole one.** We expected a gain and wrote the rule first. In small fits on two blocks of PHerc. 139, one seed, the pairs right are 59 % with either. So for a fit take a whole store. The confirmed numbers are for checking: a label, a traced surface, or another count.

**A second count tells you more than one program's own confidence.** Among the pairs that sheetwalk is surest of (firmness 98 or more), 93 % are right where turncount agrees, and 80 % where it doesn't. The difference is there in each of the five blocks.

## Take the files

turncount has numbered these Grand Prize scrolls over their whole height. The [results branch](../../tree/results) has the fitter's default input, a "winding inference store", for six of them and for PHerc0332, each with its constraint lines and the centre line that it belongs to. **For a fit take `NAME-fit.zip`,** which has the whole store and the lines. Or take sheetwalk's, which its author publishes for each of these scrolls and which did better in our small fits. `NAME-confirmed.zip` (10 to 35 MB) has only the numbers that sheetwalk confirms, for checking. Surfaces are there for PHerc0125, PHerc0139 and Scroll 1. `turncount run` makes them for the others, and [`python -m turncount.confirm`](docs/usage.md#keep-only-what-a-second-program-confirms) keeps what a second program says as well.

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

**Where to begin.** The last column names the 1,000 slices in a row in which the largest share of turncount's numbers is confirmed, and that share (ends with few crossings are left out). PHerc0332 has 600 to 1,600 (68 %). On PHerc. 139 agreement does tell where the count is right: in ten regions (five blocks, inner and outer half) the share of turncount's pairs 3 to 10 turns apart that are right goes from 60 to 88 %, and it rises with the share that sheetwalk confirms (rank correlation 0.83). We looked at that afterwards, on one scroll. It compares places within one scroll, not scrolls with each other, and at places smaller than these it no longer tells.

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

## How far to trust the confirmed numbers

- **It is a filter and repairs nothing.** Where the confirmed store has an answer, turncount's whole one is right just as often. Of the pairs on one ray 40 to 62 % are left on the five blocks, and 23 to 42 % on the seven scrolls. A second check with its own code found that about half of the gain comes from which rays are left.
- **Agreement is no proof.** Both programs read the same surface prediction and lasagna volumes, so they can make the same mistake.
- **The yardstick has errors, too.** By the challenge's published turns the gain is there up to six turns apart (4 to 6 apart 70 to 82 %, without five turns that look faulty). Beyond that they are too few to tell.
- **On Scroll 1** there was less to win: 96.2 to 97.2 % by hand-placed points up to ten turns apart.
- **On PHerc. 332** it was not enough. By numbered fibers, 28 of 31 confirmed pairs 2 to 3 turns apart are right (46 of 57 in the whole store), but only 17 of 29 at 4 to 10 turns (26 of 65).
- **The Grand Prize scrolls are harder.** Nobody has placed turn numbers on those six. The two programs agree there on 69 to 78 % of the steps between neighbouring crossings, but on only 17 to 36 % of the pairs about ten turns apart. So at that distance at least one of them is wrong on 64 to 83 % of the pairs, so a whole store is a risk in a fit there, and a heavy weight enforces its errors.
- **Others have put the two together before:** sheetwalk's author on Scroll 1 and PHerc. 125, with a stricter check of every step.

![A slice of PHerc. 139 with every piece of sheet in the colour of its turn, and a detail with turn numbers](docs/img/PHerc0139_slice4300.jpg)

*PHerc. 139, slice 4300. Left: every numbered piece of sheet in the colour of its turn. There are seven colours, so they repeat. Right: the white square enlarged, with turn numbers counted from the inside. Nobody has corrected anything by hand.*

## What else to know

- **It marks the numbers that it is sure of, and is not equally right everywhere.** On Scroll 1 it is sure of 74 % of all labelled pairs, and 97.6 % of those are right (98.0 % where it was not tuned). On PHerc. 139 it is sure of 39 %, and 77 % are right, if five published turns are left out that seem to be faulty. With them it is 29 %, and only 35 % are right. On PHerc. 332 it is sure of 15 %, and even for neighbouring turns only 64 % are right.
- **For the best count of a whole scroll, use another tool.** [sheetwalk](https://github.com/musicowololo-source/sheetwalk) came out a day earlier, numbers all thirteen Grand Prize scrolls and covers more of the papyrus. In a test by its author, [foliation](https://github.com/saksham-loonker/SpiraFolia) has the right turn at 92 % of its points on PHerc0139, sheetwalk at 89 % and turncount at 62 %. [windvote](https://github.com/Polymindefinitivo/windvote) is better over long distances on Scroll 1, and [jury](https://github.com/RaduGoga/jury) fuses four counts, turncount's among them, into a better one. sheetwalk writes stores for the fitter as well. For the fullest input to a spiral fit take [sheetvote](https://github.com/samvsnvsn/sheetvote): patches on which several tracings agree, numbered with sheetwalk's windings, for all thirteen Grand Prize scrolls and tested by its author in fits of full length on Scroll 1. Where turncount is unsure, [windsync](https://github.com/mevlanayalcin/vesuvius-windsync)'s field is the better answer, and the two together have 86 % of all labelled pairs of Scroll 1 right, where turncount alone has 76 % and windsync's field from turncount's store 70 % ([test](eval/windsync/README.md)). What turncount adds is a second count to check a first one with, and a mark on the numbers it is sure of.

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
