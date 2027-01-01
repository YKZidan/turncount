# The weight of the spacing: all fits, tables and limits

- [The full fits of PatchTies](#the-full-fits-of-patchties)
- [Where the setting comes from](#where-the-setting-comes-from), our small fits
- [The short fits](#the-short-fits), [with smaller steps](#with-smaller-steps), and [on a third scroll](#a-third-scroll)
- [PHerc. 139 with sheetwalk's store](#pherc-139-with-sheetwalks-store)
- [All 30,000 steps on other sections](#full-length-on-other-sections)
- The unrolled surface: [what it costs](#what-it-costs-the-surface), [a longer section](#the-surface-on-a-longer-section), [is it only a faster start](#is-it-only-a-faster-start-or-another-seed), [six blocks](#patches-that-the-short-fits-had-not-seen)
- [A store that has not seen the marks](#a-store-that-has-not-seen-the-marks)
- [How to repeat it](#how-to-repeat-it)

## The full fits of PatchTies

By the author of [PatchTies](https://github.com/mikulrai/PatchTies), with 30,000 steps and a rule written down first. The fits, the numbers and the values in between are theirs:

| `loss_weight_dense_spacing`, full fits, two seeds each | hand-marked pairs with the right number of turns between them | jumps to another turn along hand-traced fibers |
|---|---|---|
| 12, villa's default | 75.3 and 76.0 % | 406 and 396 |
| 50 | 80.7 and 85.8 % | 417 and 465 |
| **150** | **92.5 and 92.7 %** | 505 and 510 |
| 600 | 93.4 and 92.5 % | 629 and 626 |

- **The gain:** 17 points, at 150 (95 % interval 13 to 22) as at 600 (13 to 23). Nothing else changes: the same patches and the same winding inference. That inference was made along a fit that used these marks, and a heavier weight follows it more closely. [With a store that never saw marks](#a-store-that-has-not-seen-the-marks) the gain is there in our short fits, too.
- **The price:** the fitted turn jumps more often along a fiber that stays on one sheet, by 27 % at 150 and by 56 % at 600. Along the checked patches in the fit it is 14 and 91 %. Along patches that were held out it is 14 and 52 %.
- **The surface** gets better in two of PatchTies' measures at 600: it crosses from sheet to sheet 41 times per metre in place of 51, and 64 % of it lies on one winding of the team's own surface, against 53 %. Two others, the area of held-out patches and the share close to a predicted sheet, show no clear change. At 150 only the area of held-out patches was measured, with no clear change. **Our own small fits point to a cost:** on two blocks of Scroll 1, 74 and 78 % of the points of checked patches lie within 5 voxels of the fitted surface at 12, 70 and 72 % at 150, and 63 and 67 % at 600. These patches were in the fits, and no rule was written before. The share of the surface with predicted ink is level ([numbers](#what-it-costs-the-surface)). So on those two blocks we claim a better count, and not a better surface.
- **What we recommend now is 150, not our 600.** To try it, put the line above into `FIT_SPIRAL_CONFIG_OVERRIDES` and compare with your default. In our own fits with smaller steps 150 was ahead of 12 on both blocks and of 600 on one, level with it on the other, and lost few fibers ([below](#where-the-setting-comes-from)).
- **What is open:** these fits cover one section of one scroll, slices 8,500 to 9,000 of PHerc. Paris 4. The pairs are 1 to 6 turns apart, and PatchTies' author had looked at them while designing the method. That author calls no value the best and wants 150 tested elsewhere before anyone makes it a default. We did that in small fits on PHerc. 139, where it kept at least two thirds of the gain of 600 ([below](#where-the-setting-comes-from)) and also helped with sheetwalk's store ([35 to 63 %](#pherc-139-with-sheetwalks-store)), and on PHerc. 332, two blocks, one seed, where it raised the pairs right from 28 to 49 % in short fits and from 28 to 47 % with smaller steps. The price: fiber points that stay on one turn went from 78 to 74 % in the short fits and from 78 to 73 % with smaller steps ([numbers](#a-third-scroll)). A full fit of either is missing. On Scroll 1 there is room elsewhere, too: in PatchTies' full fits of two other windows of 1,000 slices the default has 73 to 87 % of the pairs right. Nobody has tried 150 there in full fits. In our own pair with the full 30,000 steps, slices 11,200 to 11,600 of Scroll 1, 60.7 and 70.4 % of the pairs are right at 12 and 150, mean of 28 rows, one seed ([numbers](#full-length-on-other-sections)). On slices 15,200 to 15,600 it is 61.2 and 72.1 %, most of it better spacing. On a section three times as long, 59.2 and 62.0 % of the points of checked patches that the fits had not seen lie within 5 voxels of the surface at 12 and 150 ([numbers](#the-surface-on-a-longer-section)).
- **We are not the first to raise it.** An open [pull request 3100](https://github.com/ScrollPrize/villa/pull/3100) to villa by praysmld, whose work goes back to November, uses 360 in full fits, in the fitter's other spacing mode (`grad_mag`) and together with a changed loss and a measured density. It also shows a limit: there 600 gave too few turns on PHerc. 343, and 1,000 bent a sheet of PHerc. 0211 until its letters were gone.

## Where the setting comes from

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

![The same row of 44 hand-counted turns in a fit with weight 12 and in one with 600: 7 and 42 of the other 43 points have the right count from the first one](img/weight_before_after.jpg)

*Two short fits. Slice 16920 of Scroll 1, the longest row of hand-placed turns in the test, with the challenge's store and checked patches. Orange: where the fit puts the turns. At 12 it slips by one turn after the eighth point and by another near the end, so everything behind it is off: 7 of 43 points have the right count from the first one, against 42. Counted from the best point it is 32 against 42.*

- **Why it helps:** at 12 the spacing loss hardly pulls beside the tracks and patches, and the turns are spread wrongly over the radius: too many inside, too few outside. In the short fits with tracks on Scroll 1, that is about half of the gain. We know that because one correction of the spacing, learned from the labels, takes away half of the lead. In the short fits with checked patches it takes away almost nothing, and with smaller steps nearly all: there 600 leads 12 by 14.8 points before the correction and 2.2 after, and 150 by 17.4 and 3.7.
- **With smaller steps 150 did best.** Two blocks of Scroll 1, checked patches, the challenge's store, a third of the learning rate and three times the steps, one seed. The columns give both blocks, and no rule was written for this comparison:

  | weight | pairs right | points of traced fibers that stay on one turn |
  |---|---|---|
  | 12 | 97 and 54 % | 88 and 84 % |
  | **150** | **100 and 86 %** | 87 and 83 % |
  | 600 | 100 and 81 % | 83 and 81 % |

  A weight that starts at 600 and falls to 12 [failed](#with-smaller-steps).

- **turncount's store** has no certain lead over the challenge's own one, where there is one: 57 % each at 12, 92 against 85 % at 600. It has not been in a full fit.
- **For PHerc. 139 sheetwalk's store fitted better.** In the fits with smaller steps, at 600, 72 % of the pairs are right with it and 59 % with turncount's, by AndreasHad's unrolling. By the published turns without five the two are level (57 and 59 %).

## The short fits

**Read this first:** these fits take large steps (3e-4, 2,000 of them). With smaller ones the lead of the weight 600 goes from 30.7 to 2.9 points on one block and from 20.3 to 26.7 on the other (one seed. With a second one the short fits had 4.5 and 21.7). After each fit's own best correction of the spacing 3.0 and 1.3 points are left, so what the weight brings there is mostly the right spacing ([the slow fits](#with-smaller-steps)).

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

![The same row of 44 hand-counted turns in a fit with weight 12 and in one with 600: 7 and 42 of the other 43 points have the right count from the first one](img/weight_before_after.jpg)

*Two short fits. Slice 16920 of Scroll 1, the longest row of hand-placed turns in the test, with the challenge's store and checked patches. Orange: where the fit puts the turns. At 12 it slips by one turn after the eighth point and by another near the end, so everything behind it is off: 7 of 43 points have the right count from the first one, against 42. Counted from the best point it is 32 against 42.*

![Share of turns right in each of the six blocks, with the weight at 12 and at 600, without a store, with the challenge's and with turncount's](img/weight_blocks.png)

![The same for five blocks of PHerc. 139 with turncount's store, judged by AndreasHad's unrolling and by the challenge's published turns](img/weight_pherc139.png)

*The second scroll, two seeds. Left: every turn, pairs up to ten turns apart. Right: without five turns that look faulty. With them the gain is not certain (below).*

- **The gain comes from the weight alone:** 30.9 points without a store (95 % interval 16.2 to 47.8), 28.9 with the challenge's (17.4 to 42.3) and 34.7 with turncount's (21.0 to 52.0). After the correction 15.9, 13.5 and 18.9 are left, all clear of zero.
- **With checked patches in place of the tracks** the challenge's store goes from 72.2 % to 89.4 % on five of the six blocks (two seeds): +17.3 (9.5 to 25.4), and +16.8 (9.0 to 24.5) after the correction. Every block gains per group, by 11.7 to 21.7. Over all pairs one of the five loses a point. Fibers stay level. These are the fitter's default inputs, less the traced fibers and the counts that people place, with six times as many patches per step as it would take for a slab this small. How we got here: a trial on a tuning block had shown little (75.3 and 76.8 %), so we ran one seed without a claim in mind. It gained 21.6 points, and we let a second seed decide alone: 76.3 to 89.2 %, +12.9 (3.4 to 24.7). It repeats the same blocks and labels, so it speaks against luck in the fit and not about other scrolls. In it 10 of the 25 groups get better, 3 get worse and 12 stay.
- **It costs fibers.** Without a store 3.5 points fewer stay on one turn, and 9.0 fewer after the correction. With the challenge's store it is 0.4 and 3.6, with turncount's 2.5 and 6.1.
- **Other values help too.** A weight of 200 gives 68 % without a store and 88 % with turncount's (one seed), and fibers are hardly worse than at 12. On one tuning block 200 beat 600 by far. 600 is the first value we tried, and we tried nothing higher.
- **It helped on a second scroll, by two yardsticks.** On five slabs of PHerc. 139 (two seeds) we asked how fits with turncount's store count against [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled), which was made automatically from the challenge's winding model v3, without turncount or a spiral fit. Of pairs up to ten turns apart 63.5 % are right at 600 and 34.1 % at 12, a gain of 29.4 (21.5 to 37.4) points. No turn was left out, and the rule was written before we loaded the files. The gain is largest in the inner 30 turns. It fades to 14 points at 20 turns apart and 4 at 30, where hardly anything is right. That count has errors, too.
- **By the challenge's published turns the gain is smaller and less certain.** The same fits have 69.8 % at 600 and 55.9 % at 12, a gain of 13.8 (6.8 to 22.1) points. The fitter without a store at 12 has 54.5 %. This leaves out five published turns that seem to be wrong, and we chose them partly with turncount. So we also scored every turn, and only ended the count where others have reported that two of these turns lie on one sheet or that one is missing ([#1547](https://github.com/ScrollPrize/villa/issues/1547), [#3076](https://github.com/ScrollPrize/villa/issues/3076)): 53.3 against 41.9 %, a gain of 11.4 (4.9 to 19.4) points. We looked at that after the result. With every turn and no such break it is 30.8, 28.6 and 25.9 %, and no lead is certain. Without a store the weight alone brought no certain gain there (55.3 %), as the density in the file's metadata doesn't fit well. [All numbers](../eval/fit/README.md#the-weight-on-pherc-139).
- **It was weaker on two tuning blocks of Scroll 1:** 600 was ahead in three of four comparisons, and behind in all four after each fit's own best correction.
- **The answers may have helped.** Without a store the fit needs a density, and ours comes from labels of this scroll: with the fitter's default the count at 600 is 52 %, not 82. The challenge's store was made along a fit that had used these labels. turncount's has not seen them, but its weights were tuned on other parts of this scroll.
- **What we don't claim for turncount.** By our own rule its store has no established lead. At 600 its store is 10.3 points ahead of no store (2.2 to 18.8), but the strictest version of the score isn't clear of zero (8.0, -0.3 to 16.6). It shows no lead over the challenge's. Its lines, which took fits from 57 to 83 % at a weight of 12, show none over the plain fit at 600.
- **The fits are small:** 2,000 steps on a CPU, where a full one takes 30,000 on a graphics card, and ten times the learning rate. One pair with 10,000 steps at that rate (slices 14000 to 14400, checked patches, one seed) ended at 45.4 % for 12 and 88.7 % for 600, both worse than their short fits. With 6,000 steps at a third of the rate the same block ends at 96.7 and 99.5 %. So it was probably the large steps that did the harm. In full fits, by the author of PatchTies, 600 holds and 150 counts about as well with fewer jumps.

## What a store does to a fit

We ran the challenge's own fitter on parts of two scrolls, without a store and with turncount's whole one, with the default weight for the spacing of turns (`loss_weight_dense_spacing`, 12) and with 600. The confirmed stores are in the last table.

| short fits, two seeds: right | no store, 12 | no store, 600 | turncount's store, 12 | turncount's store, 600 |
|---|---|---|---|---|
| PHerc. 139, five blocks, pairs up to ten turns apart, by AndreasHad's unrolling | 31 % | 33 % | 34 % | **64 %** |
| the same fits, by the challenge's published turns | 26 % | 28 % | 29 % | 31 % |
| the same, without five turns that look faulty (chosen partly with turncount) | 55 % | 55 % | 56 % | **70 %** |
| Scroll 1, six blocks, by points that people have placed (mean per group) | 51 % | 82 % | 57 % | **92 %** |

- **These are short fits with large steps:** 400 slices, 2,000 of 30,000 steps, ten times the fitter's own learning rate, on a CPU. **With smaller steps the gain of the store on PHerc. 139 holds.** A third of the learning rate and three times the steps, on two of the five blocks, one seed: 29 % without a store and 59 % with turncount's at 600, by AndreasHad's unrolling, where the short fits of the same blocks and seed had 30 and 57 %. The confirmed store is no better than turncount's whole one, and by this yardstick sheetwalk's whole store is 13 to 14 points better than both. By the published turns the three are level (last table).
- **With smaller steps the weight still helps, mostly by getting the spacing right.** On two blocks of Scroll 1, with checked patches and the challenge's store, the lead of 600 over 12 goes from 30.7 to 2.9 points on one block and from 20.3 to 26.7 on the other (one seed. With a second one the short fits had 4.5 and 21.7). After each fit's own best correction of the spacing 3.0 and 1.3 points are left, so what the weight brings there is mostly the right spacing. No fit can make that correction by itself, since it is learned from the labels. At 12 the turns are spread wrongly over the radius: too many inside, too few outside ([below](#with-smaller-steps)). It costs 4 to 5 points of the fibers. For full fits see [the first section](#the-full-fits-of-patchties).
- **Much of what the store brings is the right density of the turns.** With one correction of the spacing, learned from labels, its lead over no store at 600 on PHerc. 139 falls from 14 to 3 points by the published turns without five, which is no certain lead. On Scroll 1 the fits without a store have a density from labels. With the fitter's default they reach 52 %, not 82. turncount had one number set by hand there, the usual gap between turns, chosen on other parts of the scroll.
- **It shows no certain lead over the challenge's own store** where there is one. On Scroll 1 that has 57 % at 12 and 85 % at 600. On PHerc. 1447 it counts better than ours.
- **Not shown:** a full fit with a store of turncount's, a better unrolling, or a gain on a scroll that has no turn counts yet. windsync's author has run fits of 4,000 steps over 8,500 slices, with three seeds, in which a field from outside helped.

| fits with smaller steps, two blocks of PHerc. 139, one seed | no store | turncount's store | its confirmed part | sheetwalk's store |
|---|---|---|---|---|
| pairs up to ten turns apart, by AndreasHad's unrolling | 29 % | 59 % | 59 % | 72 % |
| by the published turns without the five doubtful ones | 43 % | 59 % | 58 % | 57 % |

By the rules written before, the gain of store and weight holds (30 points, and 27 in the short fits of the same blocks), and the confirmed store fails to beat either whole one. Per block (first slices 1600 and 2800), by AndreasHad's unrolling: 25 and 32 % without a store, 49 and 68 with turncount's, 48 and 70 with its confirmed part, 67 and 78 with sheetwalk's.

**The weight alone, with smaller steps:** turncount's store at 12 has 34 % by AndreasHad's unrolling and 47 % by the published turns without five, against 59 % by either at 600. It holds by the same rule. After each fit's own best correction of the spacing the leads are 25 and 13 points. Counting every published turn it is 27 against 34 %, and on the second block there is no gain (29.3 against 28.5 %).

## With smaller steps

The challenge's store and checked patches. Smaller steps are a third of the learning rate, which is still three times the fitter's own, and three times as many. Share of pairs right, mean per group:

| slices of Scroll 1, checked patches, the challenge's store | weight 12 | weight 600 |
|---|---|---|
| 14,000 to 14,400: 2,000 steps at 3e-4, two seeds | 69.3 and 95.5 % | 100.0 and 100.0 % |
| the same block: 6,000 steps at 1e-4, one seed | 96.7 % | 99.5 % |
| 16,800 to 17,200: 2,000 steps at 3e-4, two seeds | 61.4 and 62.0 % | 81.7 and 83.7 % |
| the same block: 6,000 steps at 1e-4, one seed | 54.0 % | 80.7 % |

We wrote the rule before these fits: the gain holds only if 600 is ahead on both blocks, and its mean lead is at least half of that in the short fits with the same seed. Both are so: 14.8 points against 25.5. After each fit's own best correction of the spacing the slow fits have 89.2 and 91.4 %, and 86.1 and 81.8 % of the fiber points stay on one turn.

**The weight of 150 on PHerc. 139** (turncount's store, tracks, 2,000 steps, seed 1, rule written before the fits). Share of pairs right, mean per group, as it is / after each fit's own best correction of the spacing:

| first slice | AndreasHad: 12 | 150 | 600 | published: 12 | 150 | 600 | every published turn: 12 | 150 | 600 |
|---|---|---|---|---|---|---|---|---|---|
| 1600 | 26.4 / 28.4 | 44.4 / 46.1 | 49.5 / 51.1 | 32.6 / 35.5 | 53.9 / 55.6 | 53.4 / 56.0 | 19.9 / 32.3 | 39.7 / 40.0 | 40.2 / 41.7 |
| 2800 | 35.1 / 38.6 | 55.0 / 55.3 | 64.9 / 65.6 | 59.6 / 60.3 | 67.9 / 68.3 | 66.9 / 67.1 | 21.4 / 38.1 | 24.6 / 38.4 | 25.6 / 37.3 |
| 5200 | 33.3 / 47.9 | 58.9 / 59.8 | 74.9 / 75.6 | 58.4 / 67.0 | 76.0 / 77.6 | 77.7 / 79.0 | 29.4 / 36.3 | 46.6 / 46.6 | 48.4 / 48.4 |
| 6400 | 35.9 / 40.7 | 62.4 / 62.4 | 65.0 / 66.7 | 56.5 / 60.1 | 65.4 / 66.4 | 70.7 / 71.0 | 35.0 / 36.6 | 30.1 / 42.1 | 20.4 / 46.8 |
| 7600 | 33.8 / 36.1 | 55.7 / 55.7 | 64.2 / 64.6 | 52.8 / 58.0 | 64.9 / 65.4 | 67.3 / 67.3 | 34.3 / 36.0 | 25.9 / 43.1 | 22.1 / 41.9 |
| mean | 32.9 / 38.3 | 55.3 / 55.9 | 63.7 / 64.7 | 52.0 / 56.2 | 65.6 / 66.7 | 67.2 / 68.1 | 28.0 / 35.9 | 33.4 / 42.0 | 31.3 / 43.2 |

By the rule that we wrote before these fits, 150 holds there: it has at least two thirds of the gain of 600, though not all of it. Counting every published turn it is 28 to 33 %, and 150 is behind 12 on two of the five blocks.

**150, and a weight that starts heavy and ends light.** Scroll 1, checked patches, the challenge's store, 6,000 smaller steps, seed 1, as in the first table of this section. Pairs right per group / the same after the fit's own best correction of the spacing / points of traced fibers that stay on one turn, in %:

| weight | 14,000 to 14,400 | 16,800 to 17,200 |
|---|---|---|
| 12 | 96.7 / 97.0 / 87.9 | 54.0 / 81.5 / 84.4 |
| 150 | 100.0 / 100.0 / 87.3 | 85.5 / 85.9 / 82.6 |
| 600 | 99.5 / 100.0 / 82.8 | 80.7 / 82.8 / 80.8 |
| 600 up to step 2,000, then down to 12 at step 4,000 | 90.5 / 92.1 / 88.8 | 73.0 / 82.1 / 83.3 |

By the rule written before, the falling weight fails: it doesn't keep both the count of 600 and at least half of the fibers. It is not better than a constant 150. No rule was written for 150 against 12 and 600. Two blocks and one seed are a first sign and no more.

## A third scroll

PHerc. 332, two blocks of 400 slices, sheetwalk's store, tracks, 2,000 steps at 3e-4, seed 1. The yardstick is fibers whose turn numbers were placed by people: 194 in the whole scroll, 44 and 42 in these blocks, which have the most. No label went into a fit. For each fiber: the share of other fibers one to ten turns away that have the right number of turns between them, as it is / after each fit's own best correction of the spacing.

| first slice | fibers | weight 12 | weight 150 | fiber points on one turn, 12 and 150 |
|---|---|---|---|---|
| 6000 | 44 | 34.3 / 41.9 % | 59.9 / 59.9 % | 81.3 and 75.8 % |
| 4400 | 42 | 21.5 / 28.1 % | 37.9 / 41.3 % | 75.2 and 71.8 % |
| mean | | 27.9 / 35.0 % | 48.9 / 50.6 % | 78.3 and 73.8 % |

In these short fits 150 is ahead on both blocks, by 21 points in the mean. Neighbouring turns are mixed: 79.8 and 76.9 % on the first block, where 150 is behind, 61.8 and 73.3 % on the second. Over all distances 17.7 and 30.9 %, 10.8 and 17.1 %, so far apart most counts are still wrong. Two blocks, one seed, large steps.

With smaller steps (6,000 at 1e-4, everything else the same):

| first slice | weight 12 | weight 150 | fiber points on one turn, 12 and 150 |
|---|---|---|---|
| 6000 | 35.3 / 43.1 % | 55.9 / 57.0 % | 79.5 and 75.0 % |
| 4400 | 20.6 / 31.0 % | 38.7 / 42.6 % | 76.6 and 70.4 % |
| mean | 28.0 / 37.1 % | 47.3 / 49.8 % | 78.1 and 72.7 % |

By the rule that we wrote before any of these fits, **150 holds on these two blocks of a third scroll:** it had to be ahead on each block and by at least 5 points in the mean. It is ahead by 21 points in the short fits and by 19 in these. After each fit's own best correction of the spacing 16 and 13 points are left. It costs 5 points of the fibers, and more than half of the pairs are still wrong at 150. Neighbouring turns are level on the first block (77.4 and 77.2 %) and better on the second (60.1 and 78.4 %). Over all distances 18.4 and 29.2 %, 11.8 and 17.8 %. One seed. Two more blocks that we had planned (first slices 7,200 and 5,200) were not fitted, for lack of time. A third one, at slices 2,800 to 3,200, was fitted and gives no result: we wanted to score it by 51 test lines of the challenge, taking each for a line on one sheet. They aren't. Each of them runs across about 38 turns and leaves the block, so that score (17 % at 12, 15 % at 150) says nothing about either fit.

## PHerc. 139 with sheetwalk's store

Whoever fits this scroll today would start from [sheetwalk](https://github.com/musicowololo-source/sheetwalk)'s store, which did best there in our fits at 600. So we tried 150 with it, too: two blocks, 6,000 steps at 1e-4, tracks, one seed, rule written first. Two more blocks were planned (first slices 5,200 and 6,400). We dropped them for lack of time before any score. Each cell is as it is / after the fit's own best correction of the spacing:

| pairs right, mean of two blocks | weight 12 | weight 150 | weight 600 |
|---|---|---|---|
| by AndreasHad's unrolling, up to ten turns apart | 34.5 / 34.8 % | 62.6 / 63.1 % | 72.3 / 72.5 % |
| by the published turns without five doubtful ones | 45.5 / 48.3 % | 56.2 / 57.9 % | 56.6 / 58.3 % |
| by every published turn | 27.7 / 36.6 % | 40.8 / 44.2 % | 42.3 / 44.9 % |
| neighbours, by AndreasHad's unrolling | 71.2 / 72.0 % | 82.7 / 84.8 % | 85.1 / 87.5 % |
| points of found tracks on one turn | 94.0 % | 92.0 % | 91.3 % |

**By that rule 150 also helps with sheetwalk's store.** It is ahead of 12 on both blocks by all three yardsticks. The correction of the spacing takes nothing of the lead away by AndreasHad's unrolling, where 600 is better still by 10 points. By every published turn 13 points become 8. The price is 2 points of the tracks, which were an input of these fits. sheetwalk counted another scan of this scroll, and its store was moved into this one.

## What it costs the surface

A right count is not yet a good surface. So we also asked the six fits with smaller steps on Scroll 1 (checked patches, the challenge's store, seed 1) how well their surface lies on the papyrus. We looked at this after those fits existed, no rule was written before, and the checked patches were in the fit.

| | 14,000 to 14,400: 12 / 150 / 600 | 16,800 to 17,200: 12 / 150 / 600 |
|---|---|---|
| points of checked patches within 5 voxels of the fitted surface | 73.7 / 70.3 / 63.4 % | 77.8 / 71.8 / 66.6 % |
| points on their patch's main turn | 94.5 / 92.7 / 89.0 % | 96.6 / 95.2 / 91.4 % |
| jumps to another turn per metre of patch | 184 / 233 / 344 | 125 / 170 / 305 |
| share of the surface with predicted ink | 5.2 / 5.2 / 5.4 % | 7.4 / 7.3 / 7.1 % |
| pairs right, mean per group | 96.7 / 100.0 / 99.5 % | 54.0 / 85.5 / 80.7 % |

The heavier the weight, the less closely the surface follows the patches that it was given, on both blocks. For traced fibers, which were not in the fits, our earlier short fits at 600 showed no such loss ([numbers](villa/README.md)). The ink is level. So on these two blocks 150 shows a better count, and not a better surface.

**On patches that were not in the fit** our first pair is the two short fits of [the example](../README.md#see-it-for-yourself), 16,800 to 17,200, tracks only, 2,000 large steps. At 12 and at 150, 57.2 and 58.1 % of the points lie within 5 voxels of the surface, 84.7 and 86.0 % are on their patch's main turn, and there are 568 and 502 jumps per metre. So this pair shows no cost. That doesn't cancel the table above: those fits had other steps and other inputs, and in the full fits of PatchTies the jumps along held-out patches go up by 14 % at 150. This is one block and one seed, looked at without a rule written before.

## Full length on other sections

30,000 steps at villa's own learning rate, tracks, the challenge's store, seed 1, on a laptop, run by an AI agent. The coarser grid, one flow stage, the fewer samples and `shell_min_confidence` 0 are as in our other fits, so it is villa's full number of steps and not its default fit. We chose the sections before the fits because they have the most marked rows. The corrected column has 12 after its own best correction of the spacing, learned from the marks.

**Slices 11,200 to 11,600:**

| | weight 12 | weight 12, corrected | weight 150 | 150 minus 12 (95 % interval) |
|---|---|---|---|---|
| pairs right, mean of 28 marked rows | 60.7 % | 58.2 % | 70.4 % | +9.7 (-0 to +21) |
| all 613 pairs | 54.6 % | 56.3 % | 64.9 % | +10.3 (-5 to +19) |
| neighbours | 88.0 % | 85.9 % | 88.0 % | +0.0 (-6 to +5) |
| fiber points on one turn | 76.2 % | 75.3 % | 81.1 % | +4.9 (+2 to +8) |

150 is ahead by 9.7 points, which is not a certain gain.

**Slices 15,200 to 15,600:**

| | weight 12 | weight 12, corrected | weight 150 | 150 minus 12 (95 % interval) |
|---|---|---|---|---|
| pairs right, mean of 20 marked rows | 61.2 % | 70.8 % | 72.1 % | +11.0 (-0 to +22) |
| all 2,429 pairs | 20.3 % | 57.4 % | 55.6 % | +35.3 (+12 to +41) |
| neighbours | 85.0 % | 86.7 % | 93.1 % | +8.1 (+6 to +12) |
| fiber points on one turn | 88.6 % | 91.1 % | 88.2 % | -0.3 (-2 to +1) |

150 is ahead by 11 points, which is not a certain gain.

By the rule that we wrote before these fits, 150 holds at this length on both sections: it is ahead on both, and by at least 5 points in the mean.

How far that goes: neither lead alone is certain, and it is one seed on one scroll. On the first section the correction of the spacing doesn't help 12. On the second it brings 12 almost to 150 (70.8 against 72.1 %), and its fibers are then better (91.1 against 88.2 %, by 2.9 points, 1 to 4), so there the gain is mostly spacing. Only the neighbours stay ahead, by 6.4 points (2 to 14). Two of the 20 rows hold 2,136 of the 2,429 pairs there, so "all pairs" says little.

## The surface on a longer section

Slices 8,400 to 9,600 of Scroll 1, three times as long as our other fits, 6,000 steps at 1e-4, one third of the tracks, seed 1. The checked patches, the traced fibers and the marked pairs were all left out of the fits.

| | weight 12 | weight 150 |
|---|---|---|
| patch points within 5 voxels of the surface | 59.2 % | 62.0 % |
| patch points on their patch's main turn | 75.7 % | 80.2 % |
| jumps to another turn per metre of patch | 699 | 624 |
| fiber points on one turn | 60.1 % | 64.7 % |
| pairs right, mean per row | 62.0 % | 76.3 % |
| surface with predicted ink | 4.3 % | 4.3 % |

By the rule that we wrote before these fits, 150 gives a better surface on this section. It is one section and one seed.

![The longest row of marked points on this section, at 12 and at 150: 3 and 27 of 43 points have the right count from the first one](img/long_row.jpg)

*Slice 8,750, the longest marked row of the section. Orange: where the fit puts the turns. Green: the count from the first point is right. At 12 it is off from the fifth point on. At 150 it is right up to turn 30, except at two points near turn 15, and then slips by one, so the last third is wrong.*

## Is it only a faster start, or another seed?

Three objections to the longer section, raised by a reviewer, with the rules for the answers written before we looked.

**Steps.** The fits have 6,000 of 30,000 steps, and both were still improving at the end. If 150 only got there sooner, its lead should shrink. So we measured the states that the fits saved on the way. They aren't finished fits, because the losses that pull points onto whole turns start at step 5,000:

| steps | within 5 voxels, 12 and 150 | on the main turn | jumps per metre |
|---|---|---|---|
| 2,000 | 53.8 and 54.3 % | 70.5 and 73.6 % | 825 and 800 |
| 4,000 | 52.7 and 54.6 % | 72.0 and 75.8 % | 825 and 766 |
| 6,000 | 59.2 and 62.0 % | 75.7 and 80.2 % | 699 and 624 |

The lead grows with the steps in all three. That says nothing about 30,000 steps, where PatchTies found more jumps at 150.

**Another seed** changes the first two numbers by 0.8 and 0.9 points on average, and by 3.4 and 3.1 at most, in 36 pairs of short fits on 400 slices each. The lead on the longer section is 2.8 and 4.4 points on 1,200 slices. We have only one seed there.

**The spacing.** One correction learned from the marks takes the pairs right at 12 from 62.0 to 75.7 %, and at 150 from 76.3 to 77.9. So of the 14 points of lead in the count 2 are left, and no certain ones (-1.8 to 6.1). Such a correction changes numbers and not the surface, so the three numbers above stay as they are.

Two more things to know: about half of the points would lie within 5 voxels by chance (52 %), because a turn is 20 voxels wide. And the challenge's store, which both fits got, was made along a fit that had used the marked points. The checked patches were not in our fits, but we don't know whether that earlier fit had them.

## Patches that the short fits had not seen

The same three numbers for short fits (2,000 large steps, tracks, no patches) on six blocks of Scroll 1, two seeds, 72 fits in all. Mean over the blocks:

| | no store (spacing from labels), 12 and 600 | the challenge's store, 12 and 600 | turncount's store, 12 and 600 |
|---|---|---|---|
| within 5 voxels | 54.7 and 57.8 % | 54.6 and 55.8 % | 54.8 and **60.0 %** |
| on the main turn | 78.4 and 75.6 % | 79.1 and 78.8 % | 79.0 and 79.5 % |
| jumps per metre | 652 and 780 | 649 and 663 | 659 and 622 |

We call a surface better only if all three numbers say so and the 95 % interval of the second is clear of zero. By that rule, written before the measures:

- **The weight alone changes nothing clearly,** with either store (on the main turn -0.2 points with the challenge's, -1.6 to 1.1, and +0.5 with turncount's, -1.3 to 2.3). With turncount's store the surface does come closer to the patches, by 5.2 points (2.6 to 7.9). Without a store 600 makes 127 more jumps per metre (88 to 166) and puts 2.7 points fewer on the main turn (0.2 to 5.3).
- **At 600, turncount's store gives a better surface than no store,** because it keeps what the fit without a store loses: +3.8 points on the main turn (2.5 to 5.2), 158 jumps per metre fewer (112 to 203), and +2.2 points within 5 voxels (-2.6 to 7.0). This is one of six comparisons, and the only one that passes.
- **Against the challenge's store** it lies closer to the patches, by 4.2 points (1.7 to 6.8), and the other two numbers are level. So no clear change. At 12 the three inputs are alike.

600 is not the value that we recommend. turncount's weights were tuned on other parts of this scroll.

## A store that has not seen the marks

The challenge's store was made along a fit that used the marked points, so a weight that makes a fit follow it could gain from that alone. turncount's store has not seen them. So we made the same short fits with it at 150, on six blocks of Scroll 1, two seeds, with a rule written first: ahead on at least four blocks, and the 95 % interval above zero. (We added the second seed after the first one was scored, and kept the rule.)

| turncount's store, six blocks | weight 12 | weight 150 | 150 minus 12 |
|---|---|---|---|
| pairs right, mean of 31 marked rows | 57.3 % | 84.9 % | +27.7 (11.6 to 45.6) |
| the same after one correction of the spacing for each, learned from the marks of the other blocks | 71.8 % | 85.0 % | +13.2 (3.0 to 25.7) |
| neighbours | 86.6 % | 94.5 % | +7.9 (2.8 to 11.7) |
| fiber points on one turn | 77.2 % | 75.8 % | -1.3 (-2.8 to 0.1) |
| fiber points on one turn, after that correction | 81.0 % | 76.4 % | -4.6 (-6.0 to -3.3) |
| points of unseen patches within 5 voxels | 54.8 % | 57.9 % | +3.1 (1.3 to 4.9) |
| on their main turn | 79.0 % | 79.8 % | +0.8 (-2.0 to 3.6) |

**By that rule 150 also helps on Scroll 1 with a store that hasn't seen the marks.** It is ahead on all six blocks, by 3 to 68 points, and on five of them after the correction. The price shows there: with the spacing corrected, 5 points of the fibers are lost. The first seed alone had 58.6 and 85.7 % of the pairs right. On the surface there is no clear change by [our rule](#patches-that-the-short-fits-had-not-seen), though it lies a little closer to the patches. At 200, in fits that existed before, 88.1 % of the pairs are right, and at 600 about 92 % (two seeds).

**With the challenge's store**, in the same fits with one seed and by the same rule, 150 helps too: from 56.3 to 79.1 % of the pairs, +22.8 (13.1 to 34.9), ahead on all six blocks. After the correction of the spacing it is 71.7 and 80.2 %, +8.5 (0.2 to 19.0), ahead on five. That is just clear of zero, and not by stricter intervals. The fibers are level as they are (76.9 and 77.5 %). After the correction 2 points are lost (80.8 and 78.8 %, -3.7 to 0.2), which isn't certain. The surface shows no clear change. The store that hasn't seen the marks gains about as much as the one that has. At 150, with that seed, turncount's store has 85.7 % and the challenge's 79.1 %, and that difference isn't certain (-3.8 to 17.1).

Large steps, and one seed for the challenge's store. turncount's weights were tuned on marks in other windows of this scroll.

## How to repeat it

- **The example** with one command: [`check-150.sh`](../README.md#see-it-for-yourself).
- **The surface numbers:** [`eval/fit/surface.py`](../eval/fit/surface.py) measures any fits of one slab. The counts behind the tables above are in [`eval/fit/surface_results.json`](../eval/fit/surface_results.json).
- **The longer section:** [how we ran it](../eval/fit/README.md#a-longer-section), with the settings in [`eval/fit/more_settings`](../eval/fit/more_settings). Two fits of seven hours on two CPU cores each.
- **The large-step fits on Scroll 1:** `eval/fit/fair_test.py`.
- **Not here yet:** the moved stores and the scoring for PHerc. 139 and PHerc. 332. Their settings are in the same folder. [All scores and settings, and an earlier test that was unfair](../eval/fit/README.md).
