# turncount

**One setting of the [Vesuvius Challenge](https://scrollprize.org)'s spiral fitter strongly affects how well short fits count turns.** It gives the spacing of turns a weight of 12. Small fits of Scroll 1 that differ in nothing but this weight count far better with 600:

| pairs of hand-placed points with the right number of turns between them, mean per group | weight 12 | weight 600 |
|---|---|---|
| the challenge's store, with patches checked by hand | 72 % | **89 %** |
| the challenge's store, with tracks | 56 % | **85 %** |
| no store, with tracks | 51 % | **82 %** |
| turncount's store, with tracks | 57 % | **92 %** |

![The same row of 44 hand-counted turns in a fit with weight 12 and in one with 600: 7 and 42 of the other 43 points have the right count from the first one](docs/img/weight_before_after.jpg)

*Slice 16920 of Scroll 1, the longest row of hand-placed turns in the test, with the challenge's store and checked patches. Orange: where the fit puts the turns. At 12 it slips by one turn after the eighth point and by another near the end, so everything behind it is off: 7 of 43 points have the right count from the first one, against 42. Counted from the best point it is 32 against 42.*

The only number that changes is `loss_weight_dense_spacing`. To try it in a fit with a winding store:

```json
{"dense_spacing_mode": "winding_model", "loss_weight_dense_spacing": 600, "shell_min_confidence": 0}
```

The [patch, the command and a one-page note](docs/villa/README.md) are ready. The last value was 0 in our fits at 12 as well.

**These are small fits,** 2,000 steps on a CPU where a full one takes 30,000 on a graphics card, with two seeds on five blocks (first row) or six. Nobody has tried it in a full fit yet. In one pair with 10,000 steps both got worse, perhaps because our steps are ten times as large as the fitter's own, and the gap stayed (45.4 against 88.7 %). Without a store the density has to fit the scroll: the 82 % has one taken from labels, and with the fitter's default it is 52 %. Some traced fibers are followed less well.

**On a second scroll, PHerc. 139,** fits with turncount's store go from 34 to 64 % for pairs up to ten turns apart, judged by [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled). By the challenge's published turns they go from 56 to 70 %, if five doubtful ones are left out (two seeds). [All tests, and what speaks against it](#one-number-in-the-fitter).

**turncount makes a winding store, an input that this setting can use, for a whole scroll on four CPU cores.** It numbers the turns of a rolled scroll from the public surface prediction and lasagna volumes, in a few hours, and writes the winding store that the fitter reads by default. It needs no graphics card and trains no network (its weights were tuned on parts of Scroll 1). It also writes constraint lines and a surface for every turn, and says which of its numbers are sure. Its lead over the other stores in the table isn't established ([why](#one-number-in-the-fitter)).

![A slice of PHerc. 139 with every piece of sheet in the colour of its turn, and a detail with turn numbers](docs/img/PHerc0139_slice4300.jpg)

*PHerc. 139, slice 4300. Left: every numbered piece of sheet in the colour of its turn. There are seven colours, so they repeat. Right: the white square enlarged, with turn numbers counted from the inside. Nobody has corrected anything by hand.*

- **Input files for six Grand Prize scrolls** are [here](#take-the-files), and any other scroll with a surface prediction can be run. We have not tried them in a fit, and nobody knows how many of their numbers are right.
- **Sure is not equally sure everywhere.** On Scroll 1 it is sure of 74 % of all labelled pairs, and 97.6 % of those are right (98.0 % where it was not tuned). On PHerc. 139 it is sure of 39 %, and 77 % are right, if five published turns are left out that seem to be faulty. With them it is 29 %, and only 35 % are right. On PHerc. 332 it is sure of 15 %, and even for neighbouring turns only 64 % are right.
- **For the best count of a whole scroll, use another tool.** [sheetwalk](https://github.com/musicowololo-source/sheetwalk) came out a day earlier, numbers all thirteen Grand Prize scrolls and covers more of the papyrus. In a test by its author, [foliation](https://github.com/saksham-loonker/SpiraFolia) has the right turn at 92 % of its points on PHerc0139, sheetwalk at 89 % and turncount at 62 %. [windvote](https://github.com/Polymindefinitivo/windvote) is better over long distances on Scroll 1, and [jury](https://github.com/RaduGoga/jury) fuses four counts, turncount's among them, into a better one. What turncount adds is a store made on a CPU, and a mark on the numbers it is sure of.
- **Not shown:** a fit of full length, a better unrolling, or a gain on a scroll that has no turn counts yet.

## Take the files

turncount has numbered these Grand Prize scrolls over their whole height. The [results branch](../../tree/results) has the fitter's default input, a "winding inference store", for six of them and for PHerc0332, each with its constraint lines and the centre line that it belongs to. Surfaces are there for PHerc0125, PHerc0139 and Scroll 1. `turncount run` makes them for the others.

| Scroll | Slices | Turns | Area of all surfaces | Stable pieces | On the branch |
|---|---|---|---|---|---|
| PHerc0191 | 18,977 | 103 | 6,927 cm² | 28% | store, lines |
| PHerc0257 | 18,872 | 90 | 4,829 cm² | 28% | store, lines |
| PHerc0813 | 16,993 | 93 | 4,061 cm² | 29% | store, lines |
| PHerc1218 | 23,247 | 73 | 4,457 cm² | 30% | store, lines |
| PHerc1545 | 20,961 | 87 | 5,118 cm² | 32% | store, lines |
| PHerc0125 | 20,840 | 97 | 7,594 cm² | 36% | lines, surfaces |
| PHerc0211 | 19,416 | 81 | 4,764 cm² | 34% | store, lines |
| PHerc1447 | 24,297 | 123 | 7,757 cm² | 43% | nothing yet |

![A film through PHerc. 1545 from one end to the other, with one colour per turn](docs/img/PHerc1545.webp)

*PHerc. 1545, the best-ordered of these scrolls. Red is the innermost turn. Mixed colours mean wrong or unsure numbers, and the thin line around it is its case.*

"Stable pieces" is the share of pieces whose number survives at least 95 % of the runs with disturbed evidence. Nobody has placed turn numbers by hand in these scrolls, so we can't say how many of ours are right. sheetwalk has numbered surfaces of all eight. [wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge) has stores of version 3 for PHerc0125 and PHerc1447: try those first. windsync has a field for PHerc0211.

**Use them in three steps** ([with every setting explained](docs/spiral_fit.md)):

1. Name `winding_inference` and `umbilicus.json` in the fitter's input manifest.
2. Import the outer shell, unless your scroll has a real one: `vc_object_ingest --db scroll.vcobj --author me --tag spiral-outer-shell --surface outer_shell`. The fitter stops without a shell. With `input_use_outer_shell` off it runs, but leaves the store out without a word.
3. Merge `store_settings.json` into your settings. Without it the store has little weight.

`eval/fit/check_store.py` asks villa's own code whether it would use a store: of these seven it counts 98.8 to 99.9 % of the pairs. None of them has been in a fit yet.

With the weight at 600 the store alone did at least as well as store and lines at 12. Both together at 600 were tried on one block only.

A heavy weight enforces wrong numbers too. Where the count is poor, as on PHerc0332, a lower one may be better. We have not tried that.

To make them for another scroll:

```sh
turncount run PHerc0826
```

## One number in the fitter

The fitter's loss for the spacing of turns, `loss_weight_dense_spacing`, has the weight 12. A track weighs 50 and a patch 8, but both are measured in voxels, 16 to a turn, and the spacing in turns. We ran the challenge's own fitter on six blocks of PHercParis4, 400 slices each, with two seeds, and asked each fit for the number of turns between points that people have counted. The rules for the weight were written before the fits at 600 on these six blocks, after trials on two others. The one for turncount's store at 12 came after the first result, and the one for checked patches is told below. Every fit, at 12 as well, has `shell_min_confidence` at 0: with the default the fitter leaves out most winding pairs. So 12 isn't quite the fitter as it comes.

| 31 groups of labels | weight | right, mean per group | after one correction of the spacing | fibers on one turn |
|---|---|---|---|---|
| no store (the lasagna volumes give the spacing) | 12 | 50.8 % | 65.7 % | 76.3 % |
| no store | **600** | **81.7 %** | 81.5 % | 72.9 % |
| the challenge's store | 12 | 56.5 % | 72.8 % | 76.7 % |
| the challenge's store | **600** | **85.4 %** | 86.3 % | 76.4 % |
| turncount's store | 12 | 57.3 % | 71.8 % | 77.2 % |
| turncount's store | **600** | **92.0 %** | 90.6 % | 74.7 % |
| turncount's store and lines | 12 | 84.6 % | 83.3 % | 74.2 % |

![Share of turns right in each of the six blocks, with the weight at 12 and at 600, without a store, with the challenge's and with turncount's](docs/img/weight_blocks.png)

![The same for five blocks of PHerc. 139 with turncount's store, judged by AndreasHad's unrolling and by the challenge's published turns](docs/img/weight_pherc139.png)

*The second scroll, two seeds. Left: every turn, pairs up to ten turns apart. Right: without five turns that look faulty. With them the gain is not certain (below).*

- **The gain comes from the weight alone:** 30.9 points without a store (95 % interval 16.2 to 47.8), 28.9 with the challenge's (17.4 to 42.3) and 34.7 with turncount's (21.0 to 52.0). After the correction 15.9, 13.5 and 18.9 are left, all clear of zero.
- **With checked patches in place of the tracks** the challenge's store goes from 72.2 % to 89.4 % on five of the six blocks (two seeds): +17.3 (9.5 to 25.4), and +16.8 (9.0 to 24.5) after the correction. Every block gains per group, by 11.7 to 21.7. Over all pairs one of the five loses a point. Fibers stay level. These are the fitter's default inputs, less the traced fibers and the counts that people place, with six times as many patches per step as it would take for a slab this small. How we got here: a trial on a tuning block had shown little (75.3 and 76.8 %), so we ran one seed without a claim in mind. It gained 21.6 points, and we let a second seed decide alone: 76.3 to 89.2 %, +12.9 (3.4 to 24.7). It repeats the same blocks and labels, so it speaks against luck in the fit and not about other scrolls. In it 10 of the 25 groups get better, 3 get worse and 12 stay.
- **It costs fibers.** Without a store 3.5 points fewer stay on one turn, and 9.0 fewer after the correction. With the challenge's store it is 0.4 and 3.6, with turncount's 2.5 and 6.1.
- **Other values help too.** A weight of 200 gives 68 % without a store and 88 % with turncount's (one seed), and fibers are hardly worse than at 12. On one tuning block 200 beat 600 by far. 600 is the first value we tried, and we tried nothing higher.
- **It helped on a second scroll, by two yardsticks.** On five slabs of PHerc. 139 (two seeds) we asked how fits with turncount's store count against [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled), which was made without turncount or a spiral fit. Of pairs up to ten turns apart 63.5 % are right at 600 and 34.1 % at 12, a gain of 29.4 (21.5 to 37.4) points. No turn was left out, and the rule was written before we loaded the files. The gain is largest in the inner 30 turns and gone beyond about 20 turns of distance, where hardly anything is right. That count has errors, too.
- **By the challenge's published turns the gain is smaller and less certain.** The same fits have 69.8 % at 600 and 55.9 % at 12, a gain of 13.8 (6.8 to 22.1) points. The fitter without a store at 12 has 54.5 %. This leaves out five published turns that seem to be wrong, and we chose them partly with turncount. So we also scored every turn, and only ended the count where others have reported that two of these turns lie on one sheet or that one is missing ([#1547](https://github.com/ScrollPrize/villa/issues/1547), [#3076](https://github.com/ScrollPrize/villa/issues/3076)): 53.3 against 41.9 %, a gain of 11.4 (4.9 to 19.4) points. We looked at that after the result. With every turn and no such break it is 30.8, 28.6 and 25.9 %, and no lead is certain. Without a store the weight alone changed nothing there (55.3 %), as the density in the file's metadata doesn't fit well. [All numbers](eval/fit/README.md#the-weight-on-pherc-139).
- **It was weaker on two tuning blocks of Scroll 1:** 600 was ahead in three of four comparisons, and behind in all four after each fit's own best correction.
- **The answers may have helped.** Without a store the fit needs a density, and ours comes from labels of this scroll: with the fitter's default the count at 600 is 52 %, not 82. The challenge's store was made along a fit that had used these labels. turncount's has not seen them, but its weights were tuned on other parts of this scroll.
- **What we don't claim for turncount.** By our own rule its store has no established lead. At 600 its store is 10.3 points ahead of no store (2.2 to 18.8), but the strictest version of the score isn't clear of zero (8.0, -0.3 to 16.6). It shows no lead over the challenge's. Its lines, which took fits from 57 to 83 % at a weight of 12, show none over the plain fit at 600.
- **The fits are small:** 2,000 steps on a CPU, where a full one takes 30,000. One pair with 10,000 steps (slices 14000 to 14400, checked patches, one seed) ends at 45.4 % for 12 and 88.7 % for 600. The short fits of this block and seed had 69.3 and 100 %, and with the other seed 95.5 and 100 %. So the longer run made both worse, perhaps because its steps were ten times as large as the fitter's own. It is one block, and no claim. We haven't tried tracks and checked patches together, and we don't know why it works.

[A one-page note and a small patch](docs/villa/README.md) are there for villa's code. `eval/fit/fair_test.py` repeats this, with `--patches` for the first row. [All scores and settings, the earlier tests, and one that was unfair](eval/fit/README.md).

## Together with windsync

[windsync](https://github.com/mevlanayalcin/vesuvius-windsync) solves a smooth winding field for a whole scroll. On all 16,269 labelled pairs of Scroll 1 both tools are right on 76 %. Of the pairs that turncount is sure of, it has 97.6 % right and windsync 81 % (of as many pairs of its own choice 83 % by our rules, and 89 % by a kinder reading that we tried afterwards). Of the others turncount has 12 % and windsync 61 %. After a correction of its scale windsync may lead over all pairs, with 83 %.

So take turncount's number where it is sure and windsync's field, solved from turncount's own store, elsewhere. That gives **86 %** on Scroll 1, where we tried it out. On PHerc. 139, scored once after that, it gives 48 % where turncount alone has 40 %, on pairs up to 11 turns apart and without five surfaces that seem to be faulty. With them, and up to 36 turns apart, it is 22 %, against 15 for turncount and 20 for windsync's field alone. [Rules, intervals and limits](eval/windsync/README.md).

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

- [All steps, options and output files](docs/usage.md), and how to repeat every score and the film
- [Stores and constraints in a spiral fit](docs/spiral_fit.md)
- [The method](docs/method.md): the surface prediction is cut into small pieces of sheet. Neighbouring pieces are linked as "same sheet" or "next sheet", and the whole numbers that go against the least evidence are found by minimum cuts
- [Accuracy in detail](docs/accuracy.md)
- [Related work](docs/related_work.md). Besides those named above, the closest are the challenge's winding graph `vc_wgraph`, [lattice-unroll](https://github.com/mrwatts88/lattice-unroll) by Matt Watts, [winding-sync](https://github.com/abundantjoe/winding-sync) by Joseph Balmaceda, and [windcert](https://github.com/Raj037/windcert), which also writes stores without a graphics card, for parts of scrolls

## Who made this

Made by Youssef Zidan. The code and the text were written by an AI coding agent for this entry, and tested on the public scans as described above.

## License

The code is under the [MIT license](LICENSE). What it writes comes from the open data of the Vesuvius Challenge, which is under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), so the surfaces, constraints and pictures are under that license too. The data is the challenge's dataset "Vesuvius Challenge - CT Scans of Herculaneum Papyri", with its surface, density and ink predictions. How to cite it is on the [data page](https://scrollprize.org/data).
