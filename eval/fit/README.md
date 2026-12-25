# Do the lines help a spiral fit?

This test runs the challenge's own spiral fit (`spiral-fitting` in [villa](https://github.com/ScrollPrize/villa)) twice on one slab of 400 slices of PHercParis4, once as it is and once with the constraint lines of turncount. Then it asks both fits how many turns lie between points whose turn numbers people have placed by hand. No turn numbers placed by hand go into either fit. The centre line of the scroll and its outer shell are the ones the challenge has published.

The fitter's code is not changed. The fit is a small one, made for a CPU: 2,000 steps instead of 30,000, one slab, fewer samples per step. It shows what the lines change in a fit, not how good a full fit is.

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
- **Memory:** about 3 GB.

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
| `--controls count labels fibers rays` | up to four more fits, see below |
| `--seeds 1 2` | everything again with a second seed. Do this before believing a small difference |
| `--steps 8000` | longer fits |
| `--slab 8600` | the other slab that we used. It needs its own run of turncount |
| `--run-z0 0 --run-z1 18946` | takes the lines from a run over the whole scroll |

## The files

| File | What it does |
|---|---|
| `compare.py` | the whole test, by calling the next three |
| `prepare.py` | gets the public inputs, makes the constraint files |
| `fit.py` | one fit |
| `score.py` | scores one or more finished fits and prints the tables |
| `settings.toml` | every setting that differs from villa's defaults, with the default and the reason |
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
- **`rays`**: the plain fit with the challenge's own winding inference, a trained network's guess of where rays cross turns, in place of the density for the spacing of turns. No constraints. This is villa's default way to get the spacing.

## The fits in the table on the first page

They were made with the same settings and code paths as `compare.py`, by an earlier form of these scripts, and scored with `score.py`. The lines came from the run over the whole scroll (`--run-z0 0 --run-z1 18946`). After those fits a small fix changed which points a line may hold, and 2,218 of the 2,234 lines that the current version writes for this slab are exactly the ones that the fits had. `compare.py` as a whole, with all downloads, has not been run from end to end in one go.

The picture under the table shows slice 15334. The place was chosen because the sheets lie far apart there, so the eye can follow them. Where they are pressed together, the difference is hard to see.

## The scores

`score.py --help` explains the columns. Things to keep in mind:

- **Few groups hold most pairs.** On slices 15200 to 15600 there are 20 groups of labels with 2,429 pairs, and 2,136 of these are in two groups. "Pairs right" is mostly about those two. "Group mean" counts all groups alike.
- **Pairs are not independent**, so the intervals come from drawing whole groups. With 20 groups they are rough. They do not cover the chance in a fit itself; only more seeds show that.
- **Fibers favour fits with too few turns.** A fiber should stay on one turn, and in a fit that is squeezed every fiber looks flatter. Compare with the rescaled row, too.
- Same-turn labels exist on slices 8600 to 9000, not on 15200 to 15600.

## What is not tested

- **A full fit**: 30,000 steps, two flow stages, a fine flow field, the whole scroll. A longer plain fit may catch up with some of the difference. `--steps 8000` is a first look at that.
- **Fits with verified patches or hand-traced fibers**, which the challenge team uses. The lines may add less there: [winding-ruler](https://github.com/pscamillo/winding-ruler) found that human windings add little where patches are dense.
- **Lines and the published winding inference together** are not part of `compare.py`. `fit.py --constraints ... --spacing winding_model` does it, after `prepare.py --rays`.
- **Other scrolls.** The weight of 20 and the 100 lines per step were chosen on slices 8600 to 9000 of this scroll. The weights inside turncount were chosen on other windows of it, with labels of the same kind.
- **Other weights for the controls.** They use the settings that were chosen for the lines.
- **Whether the unrolled surface gets better to read.** Only turn numbers are scored.
