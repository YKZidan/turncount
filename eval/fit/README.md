# Do the files help a spiral fit?

The newest fits (150, a falling weight, smaller steps on PHerc. 139 and the confirmed stores) are in [docs/weight.md](../../docs/weight.md).

The older tests on this page run the challenge's own spiral fit (`spiral-fitting` in [villa](https://github.com/ScrollPrize/villa)) twice on one slab of 400 slices of PHercParis4, once as it is and once with the constraint lines of turncount. Then it asks both fits how many turns lie between points whose turn numbers people have placed by hand. No turn numbers placed by hand go into either fit. The centre line of the scroll and its outer shell are the ones the challenge has published.

The fitter's code is not changed. The fit is a small one, made for a CPU: 2,000 steps instead of 30,000, one slab, fewer samples per step. It shows what the lines change in a fit, not how good a full fit is.

## One number: the weight of the spacing

The fitter's loss for the spacing of turns, `loss_weight_dense_spacing`, weighs 12 by default. We asked what 600 does, on the six blocks of PHercParis4 on which nothing had been tuned (slices 7600, 9600, 13200, 14000, 14800, 16800, 400 each, 31 groups of labels, two seeds). The rules were written before the fits at 600 (the one for turncount's store at 12 after the first result was known), and every pair was scored once. The fits are as small as most others on this page: 2,000 steps, tracks, no patches checked by hand, `shell_min_confidence` 0 in all of them.

| spacing from | weight | lines | groups | one constant corrected | two numbers | pairs right, all | neighbours | fibers on one turn | fiber points within 5 voxels |
|---|---|---|---|---|---|---|---|---|---|
| the lasagna volumes (no store) | 12 | no | 50.8 | 65.7 | 66.0 | 28.0 | 81.9 | 76.3 | 47.6 |
| the lasagna volumes (no store) | 600 | no | 81.7 | 81.5 | 81.0 | 81.2 | 93.3 | 72.9 | 47.2 |
| the challenge's store | 12 | no | 56.5 | 72.8 | 70.2 | 33.7 | 86.6 | 76.7 | 48.3 |
| the challenge's store | 600 | no | 85.4 | 86.3 | 83.9 | 86.5 | 94.9 | 76.4 | 50.5 |
| turncount's store | 12 | no | 57.3 | 71.8 | 69.2 | 34.3 | 86.6 | 77.2 | 48.0 |
| turncount's store | 12 | yes | 84.6 | 83.3 | 78.8 | 82.1 | 94.7 | 74.2 | 47.4 |
| turncount's store | 600 | no | 92.0 | 90.6 | 89.0 | 92.0 | 94.5 | 74.7 | 47.8 |

| Difference in pairs right per group | as it is | one constant corrected | two numbers corrected | fibers | fibers, one constant |
|---|---|---|---|---|---|
| no store: 600 minus 12 | **+30.9** (16.2 to 47.8) | +15.9 (6.7 to 28.2) | +15.0 (6.2 to 26.9) | -3.5 (-6.0 to -0.5) | -9.0 (-11.9 to -6.1) |
| the challenge's store: 600 minus 12 | **+28.9** (17.4 to 42.3) | +13.5 (4.4 to 23.7) | +13.7 (6.9 to 22.1) | -0.4 (-1.6 to +1.1) | -3.6 (-4.9 to -2.1) |
| turncount's store: 600 minus 12 | **+34.7** (21.0 to 52.0) | +18.9 (8.6 to 33.2) | +19.8 (9.1 to 33.5) | -2.5 (-5.0 to -0.7) | -6.1 (-8.8 to -4.2) |
| at 600: turncount's store minus no store | +10.3 (2.2 to 18.8) | +9.1 (1.7 to 17.0) | +8.0 (-0.3 to 16.6) | +1.8 (-1.3 to +4.3) | +2.5 (-0.6 to +5.0) |
| at 600: turncount's store minus the challenge's | +6.6 (0.1 to 16.9) | +4.4 (-0.9 to 12.6) | +5.2 (-1.0 to 13.0) | -1.7 (-4.5 to +0.1) | -2.1 (-5.0 to -0.2) |
| turncount's store at 600 minus store and lines at 12 | +7.3 (0.0 to 17.4) | +7.3 (0.1 to 17.5) | +10.2 (-0.2 to 21.1) | +0.5 (-0.6 to +1.5) | +0.7 (-0.3 to +1.7) |
| turncount's store and lines at 12 minus no store at 600 | +3.0 (-7.2 to 11.5) | +1.8 (-8.3 to 10.7) | -2.2 (-17.2 to 9.9) | +1.4 (-1.3 to +3.6) | +1.8 (-0.9 to +4.2) |

What we claim: with this weight these fits count better, without a store, with the challenge's and with turncount's. What we don't: that turncount's store counts better than no store, or than the challenge's, at the same weight. We had asked for all three versions of the score to be clear of zero, and each of those two has one that isn't. And the lines, our earlier way, have no lead over the plain fit with the heavier weight.

- The fits without a store have a density factor (0.161) that comes from labels of this scroll. At 600 they follow it closely: the best correction afterwards is 1.01, where it was 0.84 to 0.87 at 12. **With villa's default factor (0.25) the fit at 600 has 52.0 % per group,** against 82.4 for the same seed with ours (by block 63, 27, 73, 50, 61 and 44). So without a store the weight only helps where the density is right.
- The challenge's store was made along a fit that had used these labels. Its gain could be nothing more than obedience to a store that knows the answers. The gain with turncount's, which has not seen them, can't be explained that way. The one without a store can in part: its density factor comes from labels, and half of the gain goes away when both fits get their best constant.
- **The fit mostly carries the count of its input and extends it.** On the same 31 groups turncount's store answers 88.8 % of the pairs. It has 95.9 % per group right where it answers, and 83.7 % if a missing answer is wrong. The fit with it at 600 has 92.0 % of all. The challenge's store answers 34.4 % of them, with 92.3 and 56.7 %, and its fit has 85.4.
- **It isn't only the balance with the tracks.** With the challenge's store at 12 and the weights of the tracks at a fiftieth, the two tuning blocks had 46.0 and 49.7 %, against 73.7 and 71.9 with the store at 600.
- **One pair of longer fits, 10,000 steps in place of 2,000.** Slices 14000 to 14400, the block with the median gain, checked patches, the challenge's store, seed 1, `fair_test.py`'s settings otherwise unchanged. Decided on beforehand, to be reported whatever it says, and no claim. Share of right pairs, mean per group, along the run:

  | steps | 2,000 | 4,000 | 6,000 | 8,000 | 10,000 | with its best constant | all pairs | fibers |
  |---|---|---|---|---|---|---|---|---|
  | weight 12 | 36.4 | 30.1 | 29.0 | 28.1 | 45.4 | 49.7 | 32.6 | 47.7 |
  | weight 600 | 85.5 | 76.8 | 82.4 | 85.2 | 88.7 | 90.1 | 93.6 | 65.9 |

  The states along the way aren't finished fits: the losses that pull points onto whole turns start at 8,333 steps. The finished short fits of the same block and seed had 69.3 and 100 %. With the second seed the short fit at 12 had 95.5. So the longer run made both worse here, and the gap didn't close. The learning rate was that of the short fits, ten times villa's, which may be why: over 10,000 steps the fits move further in sum than villa's own do in 30,000. So this doesn't show what a full fit does.
- **Smaller steps.** To see whether the gain comes from the high learning rate: the fits with checked patches again, at 1e-4 in place of 3e-4 (villa has 3e-5) and with 6,000 steps in place of 2,000, seed 1, first slices 14000 and 16800. The rule was fixed before: the gain holds if 600 is ahead on every block, of two or more, and by at least half of the short fits' lead. **It holds.** Share of right pairs, mean per group:

  | first slice | short, 12 (seeds 1, 2) | short, 600 | slow, 12 | slow, 600 | slow, with its best constant, 12 / 600 | slow, fibers, 12 / 600 |
  |---|---|---|---|---|---|---|
  | 14000 | 69.3, 95.5 | 100.0, 100.0 | 96.7 | 99.5 | 97.0 / 100.0 | 87.9 / 82.8 |
  | 16800 | 61.4, 62.0 | 81.7, 83.7 | 54.0 | 80.7 | 81.5 / 82.8 | 84.4 / 80.8 |

- turncount's store comes from a run over the whole scroll in which one number was given by hand, the density of a usual gap (`--usual-gap 1.38`), chosen on the tuning windows. Left alone it measures 1.24 in one window. Its weights were tuned on labels in other parts of the scroll.
- On slices 14800 to 15200 the gain with the challenge's store turns into a loss after the correction with one constant (-3.6). With two numbers it is +5.2.
- The brackets draw blocks, and groups within them. An interval from the six blocks alone (Student's t) is wider: 11.8 to 55.0 and 14.8 to 45.3 and 15.6 to 59.9 for the three gains of the weight, still clear of zero after both corrections. For turncount's store against the challenge's it is -3.2 to 19.3, and against its own lines -2.9 to 19.8.
- **The trials on the tuning blocks were weaker.** On 8800 and 11200, one seed (the first number was fitted again later, because the old one had another density factor): no store 59.3 at 12 and 56.9 at 600, 59.2 and 66.0; the challenge's store 61.0 and 73.7, 59.0 and 71.9. With each fit's own best constant, 600 was behind in all four: 75.3 and 66.0, 72.3 and 67.0, 77.2 and 76.2, 73.1 and 72.3.
- **Weights in between**, without a store, one seed, on the same two blocks (per group, and with the best constant):

  | weight | from 8800 | from 11200 |
  |---|---|---|
  | 12 | 59.3 (75.3) | 59.2 (72.3) |
  | 60 | 67.3 (78.9) | 60.5 (69.8) |
  | 200 | 80.8 (86.6) | 62.8 (70.8) |
  | 600 | 56.9 (66.0) | 66.0 (67.0) |

- **Weights in between on the six blocks** (seed 1; pairs right per group, fibers on one turn). This was not one of the main questions.

  | weight | no store | turncount's store |
  |---|---|---|
  | 12 | 49.2, fibers 76.4 | 58.6, fibers 77.0 |
  | 200 | 68.4, fibers 76.9 | 88.1, fibers 75.7 |
  | 600 | 82.4, fibers 72.6 | 92.7, fibers 74.7 |

- **With verified patches and no tracks** (`settings_patches.toml`; villa's default inputs, less the traced fibers and all point collections), with the challenge's store:

  | five blocks, 25 groups | 12 | 600 | 600 minus 12 | one constant corrected | two numbers |
  |---|---|---|---|---|---|
  | seed 1 | 68.1 | 89.7 | +21.6 (12.5 to 30.9) | +23.3 (13.4 to 33.5) | +21.6 (12.3 to 30.2) |
  | seed 2, the deciding one | 76.3 | 89.2 | +12.9 (3.4 to 24.7) | +11.5 (3.0 to 22.6) | +12.7 (4.3 to 23.7) |
  | both | 72.2 | 89.4 | +17.3 (9.5 to 25.4) | +16.8 (9.0 to 24.5) | +16.2 (8.5 to 24.1) |

  By block, both seeds: +11.7, +21.7, +13.0, +17.6, +21.0 (7600, 9600, 13200, 14000, 16800; 14800 was left out for want of time). From the blocks alone the interval of seed 2 is 1.4 to 24.3, and -0.2 to 22.8 with one constant. Over all pairs 66.4 to 89.1, with 13200 a point behind. Fibers 74.3 and 74.2, or 3.4 lower with two numbers (-9.0 to +2.5).

  The rules changed on the way. Two seeds were planned. Memory and time forced a cut to one, and we called that one exploratory. It gained more than we had expected, because the trial on 8800 had shown little (75.3 at 12 and 76.8 at 600, fibers 80.7 and 76.0). So we put the second seed back and wrote down that it alone decides. It repeats the same blocks, patches, store and labels. In it 10 groups get better, 3 worse and 12 stay, and five groups carry most of the gain.

  Patches per step are 90 and 60, where villa would scale its defaults to 15 and 10 for this height. The labels were left out of the fits, but the same people made them and the patches, on the same surfaces, and the store was made along a fit that used them. At 600 the other losses end lower, too, which made us ask whether a longer fit at 12 catches up. In the one pair we ran (above) it didn't.
- An earlier heavier weight, which we found only later: an open [pull request 3100](https://github.com/ScrollPrize/villa/pull/3100) to villa by praysmld (opened on 2 December as #2840) uses 360 in `grad_mag` mode together with a changed loss. The settings that villa keeps use 0, 12 or 24. We could not read the project's discussions.

- In full fits by the author of [PatchTies](https://github.com/mikulrai/PatchTies) 150 counted as well as 600 and cost less ([table](../../README.md#one-setting-that-gets-most-wrong-turn-counts-right)).

To repeat the weight test, [set up villa](#set-it-up) (the run of turncount there is only needed for turncount's rows), fetch the inputs, and make the fits with villa's Python:

```sh
export PYTHONPATH=src
python=work/villa/spiral-fitting/.venv/bin/python
for slab in 7600 9600 13200 14000 14800 16800; do
  $python eval/fit/prepare.py --slab $slab --rays --constraints
done
$python eval/fit/fair_test.py --out work/fit/weight --slabs 7600 9600 13200 14000 14800 16800 \
  --density-factor 0.161 --fits heavy=@600 \
  store=work/fit/public/winding_inference store600=work/fit/public/winding_inference@600
```

These are 48 fits of about 40 minutes with two threads each. It prints four of the scores, as they are and with one constant. For turncount's row add `turncount600=work/PHercParis4/z00000-18946-plus/winding_inference@600` from a run over the whole scroll.

And the row with checked patches, 20 fits of about 90 minutes (the patches take 500 MB):

```sh
python eval/download.py patches
$python eval/fit/fair_test.py --out work/fit/patches --slabs 7600 9600 13200 14000 16800 \
  --patches truth/patches --fits light=work/fit/public/winding_inference \
  heavy=work/fit/public/winding_inference@600
```

### The weight on PHerc. 139

Five blocks of 400 slices (from 1600, 2800, 5200, 6400 and 7600), two seeds, 2,000 steps. The rules were written and committed before the first of these fits, and each comparison was scored once with one seed and once more with both. No setting was chosen on this scroll, but turncount had been scored on it before. No label went into a fit. villa's store loss needs an outer shell and none is published, so all fits here got one made from the outermost crossings of turncount's store, with a weight of zero. The density factor of the fits without a store (0.243) is that of the file's metadata. Share of pairs right, mean per group:

| spacing from | weight | without five doubtful turns | after one correction | neighbouring turns | all published turns | after one correction |
|---|---|---|---|---|---|---|
| turncount's store | 12 | 55.9 | 59.0 | 69.2 | 28.6 | 26.1 |
| turncount's store | 600 | 69.8 | 69.5 | 78.3 | 30.8 | 36.2 |
| the lasagna volumes (no store) | 12 | 54.5 | 58.1 | 68.3 | 25.9 | 22.7 |
| the lasagna volumes (no store) | 600 | 55.3 | 66.8 | 70.1 | 27.6 | 31.9 |

The correction is one factor per arm, chosen on the other four blocks. The differences, each with a 95 % t interval over the five blocks:

| | as they are | after one correction | after two | all published turns | block by block, as they are | the same with all turns |
|---|---|---|---|---|---|---|
| turncount's store: 600 against 12 | 13.8 (6.8 to 22.1) | 10.5 (6.4 to 16.8) | 9.8 (6.0 to 15.8) | 2.3 (-18.1 to 23.4) | +19.3 +4.3 +19.5 +13.9 +15.1 | +18.5 +2.9 +20.1 -14.4 -13.9 |
| turncount's store at 600 against no store at 12 | 15.3 (9.1 to 23.1) | 11.5 (5.5 to 20.6) | 11.5 (6.5 to 19.5) | 5.0 (-14.4 to 25.0) | +22.5 +7.1 +18.5 +15.9 +16.5 | +21.1 +6.2 +20.7 -8.2 -13.2 |
| no store: 600 against 12 | 0.8 (-3.4 to 6.5) | 8.7 (5.0 to 13.9) | 7.9 (2.8 to 14.8) | 1.7 (-12.7 to 16.7) | +5.8 +4.1 +1.6 +1.1 -4.7 | +14.6 +10.4 -2.6 +3.2 -15.5 |
| at 600: turncount's store against no store | 14.4 (6.1 to 23.0) | 2.7 (-0.3 to 7.6) | 3.6 (-1.0 to 9.4) | 3.2 (-12.9 to 19.5) | +16.7 +3.1 +16.9 +14.9 +21.2 | +6.5 -4.2 +23.3 -11.4 +2.3 |

We had asked for a lead that is clear of zero as it is and after both corrections, without the five turns, and a mean that is ahead with all turns. The first two rows pass. The last one is not clear, and we don't claim it: most of that lead is the scale of the density, and it depends on which of the five turns is left out.

What to keep in mind:

- **The count is far from right:** with all published turns only 31 % of pairs are right at 600. There no lead is certain either, and in some blocks 600 is behind (last column).
- **We chose the five turns (35, 41, 45, 46 and 50) partly with turncount.** Others have reported the main faults without it: 45 and 46 lie on one sheet and a sheet is missing before 47 ([#1547](https://github.com/ScrollPrize/villa/issues/1547), [#3060](https://github.com/ScrollPrize/villa/issues/3060)), 41 and 42 share a sheet over much of their area (comments there and [#3076](https://github.com/ScrollPrize/villa/issues/3076)), and 36 lies inside 34 in part of the gap in 35 ([#2167](https://github.com/ScrollPrize/villa/issues/2167)). We looked at other cuts after the result was known. With all turns, and rays only cut between 41 and 42, 45 and 46, and 46 and 47, turncount's store goes from 41.9 to 53.3 % (11.4 (4.9 to 19.4)). If 35 is left out as well, it goes from 45.9 to 62.6 % (16.6 (9.5 to 24.2)). With all 37 turns, but only pairs up to 4 turns apart, turncount's store at 600 leads the plain fit at 12 by 14.5 points (8.2 to 21.1, seed 1), about as much as without the five.
- **Five blocks of one scroll are few.** Groups of one block are not independent of each other, so the intervals go by block.

#### By another unrolling

AndreasHad has unrolled the whole of PHerc. 139 into 118 turns ([version 1.2](https://github.com/AndreasHad04/pherc139-unrolled)). The count comes from the public winding model, not from the published turns, turncount or a spiral fit, though it shares the scan and the centre line with us. Before loading the files we wrote down the rule: 120 rays in each of the five blocks, all of these turns, only points that aren't marked as doubtful, pairs up to ten turns apart, as a jump is expected every few turns. The same fits, mean per ray, two seeds:

| pairs | store, 12 | **store, 600** | no store, 12 | no store, 600 | store: 600 minus 12 | the same after one correction per arm |
|---|---|---|---|---|---|---|
| **up to 10 turns apart (the rule)** | 34.1 | 63.5 | 31.2 | 32.8 | 29.4 (21.5 to 37.4) | 29.4 (24.2 to 34.6) |
| neighbours | 71.4 | 86.6 | 69.3 | 75.0 | 15.2 (12.1 to 18.2) | 13.7 (11.1 to 16.4) |
| up to 4 apart | 49.5 | 74.6 | 46.7 | 51.5 | 25.1 (22.0 to 28.2) | 24.6 (23.0 to 26.3) |
| all, up to 117 apart | 14.3 | 29.5 | 12.5 | 13.2 | 15.2 (1.9 to 28.6) | 18.4 (5.9 to 30.9) |

So the gain is there on a yardstick that we had no part in. What it doesn't show:

- **It isn't a repeat.** These are the fits of the table above, judged a second time.
- **The gain is uneven** (seed 1): 41 points on turns 1 to 10, 52 on 11 to 30, 19 on 31 to 58, 13 on 71 to 90 and 27 on 91 to 118. It fades with distance, from 33 points at ten turns apart to 14 at twenty and 4 at thirty.
- **These numbers have errors, too.** Within the undoubted published turns, both agree on about 74 % of the pairs up to ten apart. Where they agree, the gain is 20 points (6 to 36, seed 1).
- **It doesn't show that turncount's store beats no store.** At 600 the store is ahead by 30.7 (12.9 to 48.4) points, but we hadn't asked for that beforehand, and much of it is the scale of the density.

#### The earlier block

An earlier test on one more block (slices 4000 to 4400, two seeds) had been mixed. Mean per group, seed 1 / seed 2:

| spacing from | weight | without five doubtful turns | with its own best constant | all published turns | with its own best constant |
|---|---|---|---|---|---|
| turncount's store | 12 | 63.9 / 62.5 | 65.0 / 65.4 | 29.2 / 30.7 | 37.0 / 36.2 |
| turncount's store | 600 | 74.5 / 76.9 | 75.1 / 77.1 | 36.6 / 29.8 | 53.4 / 54.4 |
| the lasagna volumes (no store) | 600 | 68.9 / 64.6 | 74.8 / 74.5 | 40.7 / 39.6 | 40.9 / 41.3 |

There we had asked for a lead in both seeds and with both sets of labels. The weight misses that by one seed with all turns, and the store misses it against no store. That is why the rules of the five blocks above were written.

## Stores as the spacing of turns

### The fair test

Seven blocks of 400 slices of PHercParis4, two seeds each. The baseline is villa's own fit with nothing from turncount and without the two handicaps of the first test (below): it sees all samples of the outer shell, and its density factor (0.194) comes from the very labels that score the fits, which favours it. The score is the mean over 80 groups of labels of the pairs right per group. The rules, the baseline and the questions were written down before these fits, and each question was scored once.

| What goes into the fit | groups | pairs right, all | neighbouring turns | fibers on one turn |
|---|---|---|---|---|
| density alone (baseline) | 57.3 | 29.8 | 82.0 | 78.2 |
| turncount's store | 63.3 | 37.2 | 86.7 | 77.7 |
| the challenge's store | 63.5 | 38.6 | 84.4 | 77.6 |
| turncount's store and lines | **82.9** | **81.1** | **93.2** | **74.9** |
| the challenge's store and its rays as lines | **83.0** | **68.4** | **93.6** | **75.9** |

| Difference, pairs right per group | points | interval | one constant corrected | interval |
|---|---|---|---|---|
| store minus baseline | +6.0 | +2.3 to +9.5 | +4.7 | +0.2 to +9.0 |
| store minus the challenge's store | -0.3 | -5.7 to +4.3 | +2.2 | -0.8 to +5.4 |
| store and lines minus baseline | +25.6 | +15.9 to +38.1 | +14.7 | +8.8 to +20.8 |
| store and lines minus the challenge's store and its rays as lines | -0.1 | -5.4 to +5.0 | -2.1 | -6.6 to +3.1 |
| the challenge's store, with its rays as lines minus without | +19.5 | +11.7 to +30.9 | | |

Intervals are 95 %, with blocks drawn and then groups within them. "One constant corrected" multiplies the turns of a fit by one number, learned on the other six blocks. A fit without a count mostly has the spacing a little wrong everywhere, and one number repairs much of that. So the right-hand columns are the fairer size of the gain. A correction with two numbers (one that grows with the turn), which a reviewer tried after seeing the data, leaves +11.5 (4.5 to 17.9) of the gain of store and lines.

What limits this:

- **Fibers get worse with the lines.** 3.3 points fewer stay on one turn (1.7 to 4.6), and 8.6 after the correction (6.9 to 10.1). With the store alone it is 0.5 (interval +0.1 to -1.2), and 2.4 after the correction (1.8 to 3.1).
- **Most of that loss seems to come from the yardstick.** The score allows half a turn, and at the fibers the baseline's turns are wider than those of the fit with lines (median 20 against 18 voxels), so it allows more voxels. We therefore also measured the distance along the radius to the surface that a fiber belongs to in each fit. Within 5 voxels lie 48.3 % of the points with the store and lines and 48.9 % without a count: -0.6 (-1.6 to +0.4), below zero in five of seven blocks. Within 3, 8 and 12 voxels it is -0.4, -0.7 and -0.2. So a small loss may be left. Both fits do this badly: half of the points are more than 5 voxels off, and 9 % more than 24. We looked at this only after the scores above were known. `fiber_space.py` measures it.
- **turncount is not shown to be on par with the challenge's own files.** We wanted to say so only if the interval stayed above -5 points. For the stores it reaches -5.7, for stores with lines -5.4. On average there is next to no difference as they are, and after the correction the challenge's files lead by 2.1 points.
- **The challenge's own rays work as strong lines too.** We turned them into a constraint file (`prepare.py --constraints inference` here, `python -m turncount.rays` for [any store](../../docs/spiral_fit.md#any-other-store-as-lines)) and gave them the weight and the draws that turncount's lines get. That took the challenge's own store from 63.5 to 83.0 % (after one correction from 70.8 to 85.0), with fibers at 75.9 in place of 77.6 %. This was not one of the questions written down before.
- turncount trains no network and needs no graphics card, but it reads the surface prediction of a trained one, and its weights were tuned on people's labels and patches in other blocks of this scroll. The challenge's store was made for this scroll. For most scrolls none is published; the challenge's newer model can make one with a graphics card.
- The gain of the store alone rests on the five blocks of the first test, whose fits with a store were already known. On the two new blocks alone it is +1.6 (-4.0 to +7.7).
- The lines went in with ten times villa's default weight and 25 times as many samples per step, as this package recommends. The test does not separate the lines from those settings. Store and lines together are 19.7 points better than the store alone (11.4 to 30.7), and 10.0 after the correction (4.4 to 15.0).
- The fits are small, on one scroll, and too coarse to unroll anything. In pictures of a cross-section the difference can hardly be seen.

To repeat it, with the file of lines in each slab's folder:

```
python eval/fit/fair_test.py --out work/fit/fair --fits lines=STORE,constraints_lines.json store=STORE
```

It makes the fits that are missing and prints every column, raw and corrected.

### The repeat on six other blocks

The seven blocks had been looked at in earlier tests of ours, so we repeated the main question on six blocks where neither turncount nor a fit had been tuned: slices 7600, 9600, 13200, 14000, 14800 and 16800, 400 each, with 31 groups of labels. New rules, written before the first of the 24 fits; scored once, when all were there. The baseline's density factor is 0.161: that is 0.194 times 0.83, the correction that suited the earlier baseline best, now put into the fit itself (in `baseline.toml`: `dense_grad_mag_factor`). It hardly helped. The best correction afterwards is still 0.84 to 0.87.

| store and lines against baseline | with | without | difference | interval |
|---|---|---|---|---|
| pairs right per group, as it is | 84.6 | 50.8 | +33.9 | +16.8 to +52.1 |
| the same, one constant corrected | 83.3 | 65.7 | +17.7 | +5.0 to +30.7 |
| the same, two numbers corrected | 78.8 | 66.0 | +12.8 | -4.7 to +26.5 |
| pairs right, all | 82.1 | 28.0 | +54.1 | +38.2 to +67.8 |
| neighbouring turns | 94.7 | 81.9 | +12.9 | +7.6 to +17.2 |
| fibers on one turn | 74.2 | 76.3 | -2.1 | -3.9 to -0.2 |
| the same, one constant corrected | 74.3 | 81.5 | -7.3 | -9.3 to -5.2 |
| fiber points within 5 voxels of their surface | 47.4 | 47.6 | -0.2 | -1.5 to +1.5 |

- **It is repeated in part.** We had asked for an interval above zero in all three versions of the first score, and the strictest one reaches below it. The numbers of a correction are learned on the other five blocks, for each kind of fit by itself. Two numbers fit 31 groups too closely: they also make the fits with lines worse than no correction does.
- **One block goes the other way.** On slices 14800 to 15200 the gain is 12 points as it is, -6 with one constant and -22 with two numbers.
- **Fibers.** They are followed worse in turns again. In voxels the two are level: we had set a limit of -2 points before the fits, and the interval stays above it. Both are poor, with half of the points more than 5 voxels off.

### The first test, and what was wrong with it

30 fits, on five blocks of PHercParis4 with two seeds each, with three sources for the spacing of turns. No constraint lines go in, and the weights are the fitter's own. `compare_stores.py` makes and scores them all, see below the table. Mean of the pairs right per group of labels:

| Slices | groups | no store (density) | turncount's store | the challenge's store | turncount minus none | turncount minus the challenge's |
|---|---|---|---|---|---|---|
| 10000 to 10400 | 15 | 60.0 % | 67.8 % | 66.3 % | +7.8 (-3.5 to 18.1) | +1.6 (-2.1 to 5.8) |
| 12800 to 13200 | 8 | 53.7 % | 58.8 % | 64.9 % | +5.2 (-7.8 to 15.4) | -6.1 (-12.0 to -0.3) |
| 13600 to 14000 | 8 | 45.5 % | 58.0 % | 52.2 % | +12.4 (6.0 to 19.4) | +5.8 (2.2 to 9.7) |
| 14400 to 14800 | 8 | 50.9 % | 56.9 % | 72.4 % | +6.0 (-0.0 to 11.8) | -15.5 (-27.8 to -5.0) |
| 15200 to 15600 | 20 | 56.6 % | 60.6 % | 60.5 % | +4.1 (-1.3 to 10.7) | +0.2 (-3.6 to 4.2) |
| **all** | 59 | 54.8 % | 61.3 % | 63.0 % | **+6.6 (2.5 to 10.6)** | -1.7 (-4.8 to 1.1) |
| all but the last | 39 | 53.9 % | 61.7 % | 64.3 % | +7.8 (2.4 to 13.0) | -2.6 (-6.7 to 1.1) |

- **The fits without a store were at a disadvantage**, which we learned from two reviewers after scoring:
  - They kept the fitter's default `shell_min_confidence` of 0.25, and fits with a store had 0. The same number decides where the outer shell counts, so the fits without a store used only 22 to 34 % of its samples.
  - The fitter's default density gives about 1.3 turns per real turn on this scroll. turncount divides such a factor out for itself, but these fits got the density as it is.
  So this table does not show that a store helps. The two stores had the same settings, so it can compare them.
- **The rules**, fixed before the first of these 30 fits: turncount's store is on par with the challenge's if the whole interval is above -5 points. That holds for all five blocks (-4.8), but not without the last one, which older fits of ours had used, and not if whole blocks are drawn, too (-9.1 to 2.9). So these fits don't settle it.
- **The blocks** lie outside those on which turncount's weights were chosen. They are not all of those with many labels: 11600 and 12000 have more groups than three of them, and turncount is sure of fewer right pairs there.
- **All pairs**, where the largest groups count most: 26.7, 34.6 and 36.7 %. Neighbouring turns: 82.4, 85.5 and 84.7 %. Fibers: 78.5, 78.1 and 78.3 %. On slices 10000 to 10400 the fibers are followed 2.6 points worse with turncount's store than without one (1.2 to 4.0), and 4.1 points worse with the challenge's.
- **The intervals** come from drawing whole groups. They do not cover how much the blocks differ from each other. With seed 1 alone the gain over no store is 3.8 points (-1.1 to 8.5).
- turncount's store comes from a run over the whole scroll. Its weights were chosen on other parts of this scroll, with hand-placed labels. That all its answers must agree, which decides what enters the store, was chosen with these parts in view, too. The challenge's store was made along an earlier fit that had hand-checked patches.

After the [setup](#set-it-up), with a finished run over the whole scroll (`turncount run PHercParis4 --usual-gap 1.38`, as we did):

```sh
export PYTHONPATH=src
python=work/villa/spiral-fitting/.venv/bin/python
for slab in 10000 12800 13600 14400 15200; do
  $python eval/fit/prepare.py --slab $slab --rays --run-z0 0 --run-z1 18946
done
$python eval/fit/compare_stores.py --out work/fit/stores --stores \
  challenge=work/fit/public/winding_inference \
  turncount=work/PHercParis4/z00000-18946-plus/winding_inference
```

That is some 18 hours on two cores, or half with two such runs side by side on different `--seeds`.

The rest of this page is about turncount's constraint lines, which say more to the fitter than a store does.

## Set it up

Everything is run from the top folder of turncount.

1. The lines: install turncount as its README says, and run it on the slab. This takes some minutes and up to 6 GB of memory.

   ```sh
   turncount run PHercParis4 --z0 15200 --z1 15600
   ```

2. villa at the commit this test was made for, with its own Python environment. It needs [uv](https://docs.astral.sh/uv/) and a few system libraries, which villa's `spiral-fitting/README.md` lists under "Creating the Spiral Python environment".

   ```sh
   git clone https://github.com/ScrollPrize/villa work/villa
   git -C work/villa checkout ecd2c46e6d4c97efb8f18b3b1e0af4cb5f66e3ce
   (cd work/villa/spiral-fitting && uv sync --frozen --no-group cuda --extra cpu)
   ```

   No graphics card is needed. `uv` still downloads the CUDA build of torch, several GB, because villa asks for it. The test was developed with Python 3.14 and torch 2.12.1, installed package by package; the `uv sync` line above installs torch 2.11.0.

turncount does not have to be installed in villa's environment. The scripts only use two plain Python files of it, which `PYTHONPATH=src` makes visible.

## Run it

```sh
PYTHONPATH=src work/villa/spiral-fitting/.venv/bin/python eval/fit/compare.py --slab 15200
```

- **Download:** about 2 GB, from the public spiral dataset of PHercParis4. 1.2 GB stay in `work/fit`. `prepare.py --help` lists every part.
- **Time:** 30 to 45 minutes per fit on 2 cores, so about 1.5 hours. `--threads` sets the number of cores.
- **Memory:** about 3 GB, or 7 GB with `--all-get rays patches`.

If the command is interrupted, start it again. Finished parts are kept.

To see first whether the setup works, get the inputs and make five steps of the plain fit, which takes about a minute:

```sh
export PYTHONPATH=src
work/villa/spiral-fitting/.venv/bin/python eval/fit/prepare.py --slab 15200
work/villa/spiral-fitting/.venv/bin/python eval/fit/fit.py --slab 15200 --stop 5 --out work/fit/try
```

`work/fit/try/loss.csv` should begin with a loss of 4002.55 in step 0 and end with 3464.30 in step 4. Another processor or version of torch can change the last digits.

More fits:

| Option of `compare.py` | What it adds |
|---|---|
| `--controls count labels fibers inference rays` | up to five more fits, see below |
| `--seeds 1 2` | everything again with a second seed. Do this before believing a small difference |
| `--all-get rays patches` | gives every fit the published winding inference and the hand-checked surface patches, as in the challenge's own fits. Run `python eval/download.py patches` first |
| `--steps 8000` | longer fits |
| `--slab 8600` | the other slab that we used. It needs its own run of turncount |
| `--run-z0 0 --run-z1 18946` | takes the lines from a run over the whole scroll |

## A longer section

The two fits of [1,200 slices](../../docs/weight.md#the-surface-on-a-longer-section). The height comes from one variable, and `--rays` gets the challenge's store. Each fit took seven hours on two cores and 3.5 GB of memory.

```sh
export PYTHONPATH=src SLAB_HEIGHT=1200
python=work/villa/spiral-fitting/.venv/bin/python
$python eval/download.py patches
$python eval/fit/prepare.py --slab 8400 --rays --constraints
$python eval/fit/thin_tracks.py --slab 8400 --keep 3
for weight in 12 150; do
  $python eval/fit/fit.py --slab 8400 --steps 6000 --settings eval/fit/more_settings/long_$weight.toml \
      --store work/fit/public/winding_inference --out work/fit/long_$weight
done
$python eval/fit/surface.py work/fit/long_12 work/fit/long_150 --patches truth/patches
$python eval/fit/score.py work/fit/long_12 work/fit/long_150
```

Our fits were made in parts, with a version of `fit.py` that can go on after a stop. The version here begins with the same losses (we compared the first steps at 150).

## All 30,000 steps

The two pairs of [full length](../../docs/weight.md#full-length-on-other-sections), made on a MacBook Air with an M5. Two fits side by side, with two threads each, took 193 and 212 minutes and up to 4.5 GB of memory each.

```sh
export PYTHONPATH=src
python=work/villa/spiral-fitting/.venv/bin/python
for slab in 11200 15200; do
  $python eval/fit/prepare.py --slab $slab --rays --constraints
  for weight in 12 150; do
    $python eval/fit/fit.py --slab $slab --threads 2 --settings eval/fit/more_settings/full_$weight.toml \
        --store work/fit/public/winding_inference --out work/fit/full-$slab-$weight
  done
  $python eval/fit/score.py work/fit/full-$slab-12 work/fit/full-$slab-150
done
```

The loop above makes them one after the other. Ours ran with villa at `9ee16eb`. The scripts here were written for `ecd2c46` and warn about that.

## The files

| File | What it does |
|---|---|
| `compare.py` | the whole test, by calling the next three |
| `prepare.py` | gets the public inputs, makes the constraint files |
| `fit.py` | one fit |
| `put_patches.py` | puts numbered patches into an object store of villa ([how](../../docs/spiral_fit.md#numbered-patches-instead-of-lines)) |
| `score.py` | scores one or more finished fits and prints the tables |
| `fair_test.py`, `baseline.toml` | the fair test: its fits and their tables, and the settings of its baseline |
| `settings_patches.toml` | the settings of the fits with hand-checked patches in place of tracks |
| `fiber_space.py` | how far fibers lie from their fitted surface, in voxels |
| `compare_stores.py` | the first test with stores: 30 fits and their table |
| `settings.toml` | every setting that differs from villa's defaults, with the default and the reason (for another scroll, `scroll.json` in its folder has some more) |
| `surface.py` | how well the fitted surface lies on checked patches, with intervals for the difference of two fits |
| `surface_results.json` | its counts for the fits on [the page about the weight](../../docs/weight.md#is-it-only-a-faster-start-or-another-seed) |
| `thin_tracks.py` | keeps one track of every three, so that a taller slab fits into memory |
| `more_settings/` | the settings of the fits with smaller steps, of the longer section and of the other scrolls |
| `slab.py` | what the scripts share |

`fit.py` hands the inputs to the fitter directly instead of through an object store. Losses, model, samplers and optimiser are villa's and are imported from the checkout.

## What is the same in both fits, and what is not

The same: tracks, sheet normals, density, outer shell, axis, seed, number of steps, learning rate, all other settings. Tracks near a line are not removed (`track_exclusion_radius` is 0 in all fits), so both fits see the same tracks.

Different in the fit with lines:

1. The lines themselves: about 2,200 of them with 53,000 points on slices 15200 to 15600, from the inside out, every 5 degrees and 40 slices. Doubtful points are left out, so one ray can hold several lines.
2. The weight of their loss is 20 instead of villa's 2. Tracks have 50.
3. 100 lines are drawn per step, with up to 32 points each. villa's default would be 4 on a slab of this height.
4. A second loss, which snaps constraints onto whole turns late in the fit, is off for them. villa's weight for it is 4.

Points 2 to 4 have no effect in the plain fit, because it has no constraints. But they mean that the test is not about villa's defaults: with those, constraints hardly count. The lines are extra information with a strong loss of their own, and the plain fit gets nothing in their place. The control `count` is there for that reason.

Both fits start from the same state and draw the same samples in the first step. After that the draws differ, because the lines use up random numbers too. So even without any effect of the lines the two results would not be equal. A second seed shows how much that is.

## The comparisons

- **`plain`**: tracks, normals and density only.
- **`plain`, windings x a number**: the finished plain fit, corrected with one constant for the spacing of turns. The constant is chosen on the labels that score it, so for pairs of labels this is the most that such a correction can give. A short plain fit can have the right shape and simply too many turns. What the lines gain over this row is more than a better mean spacing.
- **`lines`**: with turncount's lines.
- **`count`**, a crude control: the same angles and heights as the lines, but the surfaces that a ray from the axis meets are just numbered one after another. No links, no solver, no density. The surfaces are the nodes that turncount's step `read` finds. If this fit is as good as the one with lines, then the solver is not needed for this purpose.
- **`labels`**, a control with hand-made data: every other group of labels is fed as constraints, with the same settings as the lines. `compare.py` prints a second set of tables with only the other half, which this fit has not seen. Only those are fair to compare.
- **`fibers`**: the fibers that people have traced by hand, as lines of points that lie on one turn each, with the settings of the lines. They carry no turn numbers. `score.py` then scores fibers that this fit was given, so its column "fibers" means nothing there.
- **`inference`**: the challenge's own winding inference as lines, every ray with its crossings numbered from the inside out, under the same loss, weight and number of draws as turncount's lines. This is the fair test of whose turn numbers are better, because in `rays` they only act through villa's default losses.
- **`rays`**: the plain fit with the challenge's own winding inference, a trained network's guess of where rays cross turns, in place of the density for the spacing of turns. No constraints. This is villa's default way to get the spacing.

## Results

Slices 15200 to 15600, 2,000 steps. Two numbers are two seeds; a row with one number has only the first so far. The first column says what a fit was given besides tracks, normals and density. The winding inference takes the place of the density.

| Given to the fit besides tracks and normals | neighbouring turns | mean per group | all pairs | median error, turns |
|---|---|---|---|---|
| nothing (plain fit) | 85.5 / 82.7 % | 54.3 / 56.7 % | 20.0 / 19.5 % | 1.59 / 1.65 |
| plain fit, corrected with the best single number | 89.0 / 86.1 % | 63.9 / 60.5 % | 50.0 / 49.7 % | 0.50 / 0.51 |
| plain counting of surfaces along rays | 81.5 / 77.5 % | 61.0 / 57.3 % | 35.9 / 37.5 % | 0.73 / 0.70 |
| the published winding inference | 89.0 % | 67.3 % | 25.2 % | 1.34 |
| **turncount's lines** | 92.5 / 90.8 % | 74.7 / 75.4 % | 74.9 / 73.3 % | 0.23 / 0.25 |
| turncount's lines and the winding inference | 91.9 % | 75.5 % | 77.7 % | 0.22 |
| winding inference and hand-checked surfaces | 87.3 / 87.9 % | 67.5 / 57.2 % | 22.6 / 23.1 % | 1.34 / 1.33 |
| winding inference, hand-checked surfaces and turncount's lines | 93.6 / 94.2 % | 76.0 / 76.5 % | 76.8 / 74.5 % | 0.20 / 0.21 |
| winding inference, hand-checked surfaces, and the same inference as strong lines | 93.6 % | 76.2 % | 92.2 % | 0.17 |

**Fibers** are the share of points along hand-traced fibers that stay on one turn: nothing (plain fit) 82.0 / 83.9 %; plain fit, corrected with the best single number 86.2 / 87.5 %; plain counting of surfaces along rays 63.1 / 63.1 %; the published winding inference 82.4 %; turncount's lines 85.5 / 84.6 %; turncount's lines and the winding inference 83.0 %; winding inference and hand-checked surfaces 86.3 / 85.5 %; winding inference, hand-checked surfaces and turncount's lines 85.2 / 85.6 %; the same with the inference as strong lines 84.7 %.

**The last row is a fair test, and turncount loses it in all pairs.** The published winding inference, written as lines with the weight of ours, gets 92.2 % of all pairs right (95 % interval 63 to 95) and turncount's lines 76.8 % (63 to 97). The intervals are that wide because two groups hold 88 % of the pairs. In the largest of them turncount misses a sheet and is one turn short for everything behind it, and that one place makes the difference. In group mean, neighbouring turns and fibers the two are within half a point of each other. This inference is published for PHercParis4 only.

**Half of the hand-placed numbers as input.** A fit that is given every other group of labels gets 23 % of the pairs in the other groups right (one seed), and one with turncount's lines 68 / 62 %.

## A longer fit

One pair on slices 12800 to 13200, seed 1, with 6,000 steps instead of 2,000, decided on beforehand and reported whatever it says:

| Fit | mean per group | the same with its best single number | all pairs | neighbours | fiber points on one turn | fiber points within 5 voxels |
|---|---|---|---|---|---|---|
| plain, 2,000 steps | 48.9 % | 83.2 % | 38.0 % | 80.0 % | 81.8 % | 53.2 % |
| plain, 6,000 steps | 47.3 % | 81.7 % | 35.9 % | 78.3 % | 83.1 % | 53.4 % |
| turncount's store and lines, 2,000 steps | 93.2 % | 93.4 % | 94.0 % | 95.0 % | 76.7 % | 52.1 % |
| turncount's store and lines, 6,000 steps | 96.1 % | 96.4 % | 97.5 % | 98.3 % | 78.8 % | 54.0 % |

On this block the longer fit doesn't close the gap. This is one block and one seed, and the plain fit has the density factor of the first protocol, 0.194. The best single number is chosen on the scored labels, which flatters the plain fit most.

## A second scroll

PHerc0139, slices 4000 to 4400, the same 2,000 steps, two seeds. The rule was written before the second seed: the lines count as a help on this block if they are ahead in both seeds and with both sets of labels. They are. An earlier fit with one seed had shown the same, so this is a repeat and not a blind test. Nothing in turncount or in the fit was tuned on this scroll. There is no spiral dataset for it, so some things differ from the test above:

- The tracks come from a tracer of our own, run on the public surface prediction. There is no outer shell. Both fits get the same.
- Four settings are those of this scroll, in both fits: no outer shell, room for 113 turns instead of 130 (`shell_outer_winding_idx`, `model_gap_expander_num_windings`), and the scale of its density from the metadata of the file, 0.243 instead of 0.25 (`dense_grad_mag_factor`). They are in `scroll.json`.
- The labels are not placed by hand. They are points on the 37 turns (23 to 59) that the challenge has published as finished surfaces, along rays from the axis.
- Five of these surfaces seem to be wrong or are partial: w035, w041, w045, w046 and w050 ([why](../../docs/surface_check.md)). We chose them partly with turncount's own numbers, so scores without them are not independent of it. That is why both are given.

Mean of the two seeds:

| Labels | Fit | neighbouring turns | mean per group | all pairs |
|---|---|---|---|---|
| all 37 turns: 119 rays, 71,320 pairs | plain | 63.9 % | 31.0 % | 31.0 % |
| | plain, corrected with the best single number | 62.2 % | 36.9 % | 36.9 % |
| | **with turncount's lines** | 72.4 % | 40.2 % | 39.9 % |
| | with turncount's lines, corrected in the same way | 71.4 % | 50.8 % | 50.2 % |
| without the five, and no pair across them: 581 pieces of rays, 13,694 pairs | plain | 71.3 % | 62.2 % | 49.3 % |
| | plain, corrected with the best single number | 73.6 % | 64.2 % | 49.8 % |
| | **with turncount's lines** | 80.8 % | 75.5 % | 70.6 % |
| | with turncount's lines, corrected in the same way | 80.6 % | 75.6 % | 71.0 % |

The corrections were chosen for each fit on the labels that are scored, so they flatter both. Per seed the mean per group is 75.3 and 75.7 % with the lines and 64.5 and 59.8 % without, and with all 37 turns 39.2 and 41.2 against 29.3 and 32.6 %. This is one block of one scroll, and the fits got the lines alone, not turncount's store.

The pairs in the upper half are up to 37 turns apart, and most of them have one of the five surfaces in between. If such a surface shares a sheet with its neighbour, counts across it are off by one in the labels, however good the fit is. Two such places can also cancel each other. If only the plain fit is corrected, the lines are 3 points ahead in the upper half.

The inputs, the lines and both sets of labels are in one file of 242 MB, `fit_PHerc0139_z04000.zip`. It isn't online yet. With it, this repeats the test:

```sh
unzip fit_PHerc0139_z04000.zip -d work
export PYTHONPATH=src
python=work/villa/spiral-fitting/.venv/bin/python
inputs=work/fit_PHerc0139_z04000
$python eval/fit/fit.py --inputs $inputs --out work/fit139/plain
$python eval/fit/fit.py --inputs $inputs --constraints $inputs/constraints_lines.json --out work/fit139/lines
$python eval/fit/score.py --inputs $inputs work/fit139/plain work/fit139/lines
$python eval/fit/score.py --inputs $inputs --labels labels_all_turns.json work/fit139/plain work/fit139/lines
```

## Where these fits come from

They were made with the same settings and code paths as `compare.py`, by an earlier form of these scripts, and scored with `score.py`. The lines came from the run over the whole scroll (`--run-z0 0 --run-z1 18946`). The fits that got the winding inference as well as the lines have the 2,234 lines that the current version writes for this slab. The two fits with nothing but the lines are older. A small fix came after them, and 2,218 of the 2,234 lines are exactly the ones that they had. The second seed of the fits with hand-checked surfaces is `compare.py --seeds 2 --all-get rays patches`, run from end to end in a clean copy, with all downloads and its own run of turncount on the slab.

![A slice of two fits, without and with turncount's lines, over the scan](../../docs/img/PHercParis4_fit_slice15334.jpg)

This is slice 15334, second seed. The place was chosen because the sheets lie far apart there, so the eye can follow them. Where they are pressed together, the difference is hard to see.

## The scores

`score.py --help` explains the columns. Things to keep in mind:

- **Few groups hold most pairs.** On slices 15200 to 15600 there are 20 groups of labels with 2,429 pairs, and 2,136 of these are in two groups. "Pairs right" is mostly about those two. "Group mean" counts all groups alike. There the gain of the lines on top of winding inference and patches is 8 points (-8 to 23), and 10 over the corrected fit (-6 to 22), so with 20 groups it is not certain.
- **Pairs are not independent**, so the intervals come from drawing whole groups. With 20 groups they are rough. They do not cover the chance in a fit itself; only more seeds show that.
- **Fibers favour fits with too few turns.** A fiber should stay on one turn, and in a fit that is squeezed every fiber looks flatter. Compare with the rescaled row, too.
- Same-turn labels exist on slices 8600 to 9000, not on 15200 to 15600.

## What is not tested

- **A full fit of our own**: 30,000 steps, two flow stages, a fine flow field, the whole scroll. Two pairs at 12 and 150 have [all the steps](#all-30000-steps), on the coarser grid. The lines have no such fit, and a longer plain fit may catch up with some of the difference.
- **Hand-traced fibers and turn numbers as further inputs**, which the challenge team uses too. The lines may add less then: [winding-ruler](https://github.com/pscamillo/winding-ruler) found that human windings add little where patches are dense.
- **More scrolls than two.** The weight of 20 and the 100 lines per step were chosen on slices 8600 to 9000 of this scroll. The weights inside turncount were chosen on other windows of it, with labels of the same kind.
- **Other weights for the controls.** They use the settings that were chosen for the lines.
- **Whether the unrolled surface gets better to read.** Only turn numbers are scored.
