# Using turncount

## Steps and options

Everything for one scroll:

```sh
turncount run PHerc0139
```

A part of it, to try it out (about 5 minutes and 3 GB of memory, most of it for reading the scan):

```sh
turncount run PHerc0139 --z0 4000 --z1 4800
turncount picture PHerc0139 --z0 4000 --z1 4800 --from 300000 --to 303000 --out strip.png
turncount picture PHerc0139 --z0 4000 --z1 4800 --slice 4300 --corner 3300 2300 --size 200 --numbers --out slice.png
```

`run` does the steps from `read` to `check` one after another. Each can also be run by itself with the same options. `axis` runs when it is needed, and `flatten`, `audit` and `picture` are for afterwards:

| Step | What it does |
|---|---|
| `read` | reads the predictions and keeps nodes and links, window by window |
| `solve` | numbers the turns of every window |
| `repeat` | solves every window five more times with disturbed evidence, to see which numbers are sure |
| `join` | joins the windows into one numbering |
| `seams` | solves again where two windows meet |
| `unroll` | gives every node its length along the spiral |
| `surfaces` | writes one tifxyz surface per turn |
| `constraints` | writes winding constraints as VC3D point collections, and the settings that a spiral fit needs with them |
| `patches` | writes the sure parts of all turns as numbered patches for the fitter |
| `store` | writes the turn numbers in the fitter's default input format, a winding inference store |
| `check` | writes `report.json`, a quality sheet that needs no known turn numbers |
| `flatten` | lays some turns over many slices flat, as one tifxyz surface |
| `axis` | finds the centre line of a scroll that has no published one (`run` does this when it is needed) |
| `audit` | checks finished surfaces, one per turn: which lie on the same sheet, and where was a sheet skipped? |
| `picture` | draws a piece of the unrolled strip, a slice with every node in the colour of its turn, or the outlines of finished surfaces on a slice |

A run can be stopped at any time. The same command carries on where it left off. To make something again, delete its folder and the folders of the steps after it.

Options worth knowing (`turncount STEP --help` shows all):

- `--sense` is the rolling direction, `CW` or `ACW` (or 1 and -1), as the spiral fitter uses the words. Without it, the direction follows from two properties of the volume in the public metadata, and every step prints where it came from. For some volumes nobody has filled them in. Then `turncount` stops and asks for it: run `read` on a few windows, then `solve` with `--sense CW` and with `--sense ACW`. The right one has the lower costs, sometimes only by a few percent.
- `--z0` and `--z1` are slices of the surface prediction. The work is done in whole windows of 400 slices from `--z0` on. Every range and rolling direction gets its own folder; only what was read from the scan is shared.
- `--jobs` is the number of windows worked on at the same time. For windows with over a million nodes, count on 3 to 5 GB of memory for each in `solve`, `repeat` and `seams`, and up to 8 GB in `unroll`. If the system kills a process, the step ends with an error and keeps its finished files; run it again with a smaller `--jobs`. `read` always takes one window at a time, because one can need 3 to 6 GB. `--threads` speeds it up.
- For six scrolls without a published axis, `axes/` has the centre line that we used, for `--axis`.
- Our scores on PHercParis4 come from a run over the whole scroll with `--usual-gap 1.38`. All other scrolls were run without that option.
- `--axis` and `--usual-gap` have to stay the same for all runs over the same windows. If they change, `read` stops and says what to delete.
- `--work` is the folder for all files. `read` keeps roughly 100 MB per window there.

Behind a proxy, `HTTPS_PROXY` and `SSL_CERT_FILE` are used if they are set.

## What you get

For the example above, in `work/PHerc0139/z04000-04800-minus/`:

- **`surfaces/z04000/PHerc0139_z04000_w000/`, `_w001/` ...**: one [tifxyz](https://github.com/ScrollPrize/villa) surface per turn and band of 1,200 slices, to open in VC3D. Turns are counted from the inside, and a number means the same turn in every band. One point stands for 20 voxels. Columns run from the inside out, rows by rising z. `trust.tif` says, from 1 to 255, how far the turn number of a point can be trusted next to those around it. `meta.json` names the volume and the scale of the coordinates. `turns.json` lists the turns of a band with their area.
- **`constraints/chains.json` and `lines.json`**: VC3D point collections with relative winding numbers, counted like the surfaces, in the form that the spiral fitter reads as `relative_windings`. Chains are short and strict, lines are long. `vc_object_ingest` takes both as they are. [The method](method.md#6-output-surfaces-constraints) says how they are chosen, and [Constraints in a spiral fit](spiral_fit.md) how to use them.
- **`patches/`**: tifxyz tiles of the sure parts of all turns, and `abs_winding.json` with the turn number of each. Not part of `run`; [Numbered patches](spiral_fit.md#numbered-patches-instead-of-lines) says how to give them to the fitter.
- **`constraints/fit_settings.json`**: the settings without which the fitter thins the constraints out and hardly weighs them.
- **`constraints/constraints.npz`**: the points of both files as arrays, to filter them by evidence: `position` (z, y, x), `turn`, `kind` (0 chain, 1 line), `constraint` (the number in the name of the collection) `against` (the share of evidence against the turn number, always below 0.05) and `agree` (always 1: only steps on which all solutions agree are kept).
- **`winding_inference/`**: rays through the scroll with the places where each crosses a sheet, numbered one after another, for `--inputs` of the spiral fitter. Every ray starts at a node and is about 380 voxels long. Only crossings are kept whose number, next to the start, is the same in all solutions. Where turncount knows that a sheet is missing, the numbers jump by more than one.
- **`outer_shell/`**: a tifxyz surface around that store. The fitter stops without an outer shell, and few scrolls have a published one ([how to import it](spiral_fit.md#2-what-the-fit-needs-besides)).
- **`umbilicus.json`**: the centre line that the store belongs to.
- **`store_settings.json`**: the settings with which the fitter gives that store weight beside tracks ([why](spiral_fit.md#give-a-store-weight)).
- **`report.json`**: a quality sheet. It says how well the result agrees with its own evidence, not how many turn numbers are right: nodes, turns, share in the main part, links that go against the numbers, agreement between windows, share of nodes in clean steps, area, number of constraints, and hours per step.
- **`refined/*.npz`**: per window, `position` (z, y, x), `normal`, `turn`, `angle` and `against` (the share of evidence against the number) of every node. The winding coordinate of a node is `turn + sense * angle`.
- **`lengths/z04000/*.npz`**: the nodes of a band that were unrolled, with their length `u` along the spiral.

All positions are in voxels of the public m7 surface prediction of the scroll. For PHerc0139 that is the 9.362 µm scan 20250728140407, for PHercParis4 level 2 of the 2.4 µm scan 20260411134726. The surfaces and the two JSON files say so themselves, under `coordinates`: `volume_uuid` is the id of the scan, and `scale_factor` what its voxel positions were multiplied by (1 for PHerc0139, 0.25 for PHercParis4).

From Python:

```python
from pathlib import Path
from turncount.job import Job
from turncount.join import joined_windows

job = Job("PHerc0139", Path("work"), z0=4000, z1=4800, sense=-1)       # -1 is ACW
nodes = joined_windows(job.refined, job)[4000].nodes()
print(nodes.position[:3], nodes.winding[:3])
```

## Layout

| Folder | What is in it |
|---|---|
| `src/turncount/` | the Python package: one module per step, all constants in `settings.py` |
| `src/cpp/` | the compiled part: nodes and links (`graph.hpp`), minimum cuts (`solve.hpp`), volumes (`volume.hpp`), constants (`settings.hpp`) |
| `eval/` | scripts that score a result against public hand-made data; `eval/fit/` tests the lines in a spiral fit |
| `tests/` | tests on invented scrolls |
| `docs/` | the method |

## See whether the numbers are in order

`turncount picture NAME --slice Z --in-order --corner Y X --size N --out slice.png` draws a slice in colours that go once from the innermost turn (red) to the outermost (violet). A piece of sheet whose number is far off has the wrong colour, which seven repeating colours hide. It does not show numbers that are off by one or two. The film on the first page shows such slices over the whole height:

```sh
PYTHONPATH=eval python eval/film.py PHerc1545 --sense ACW --corner 600 700 --size 6000
```

## Keep only what a second program confirms

```sh
python -m turncount.confirm FIRST SECOND OUT
```

FIRST is the store to cut down, for example `work/PHerc1545/z00000-20961-minus/winding_inference`. SECOND is a store of another program with one numbering for the whole scroll, like the `winding_inference` in the archives `PHerc1545-count.tar.xz` of [sheetwalk](https://github.com/musicowololo-source/sheetwalk/releases/tag/scrolls-1.1.0). Both have to be in voxels of the same volume, which is so for the seven scrolls on the first page. For PHerc0139 it is not: sheetwalk counted it in the scan 20260102150214, and turncount in 20250728140407.

On every ray of FIRST the number of SECOND is looked up at every crossing. The two may differ by one whole number per ray. The crossings on which the most common difference holds are kept. OUT is a store again, with `confirmed.json`, which says how much is left. A scroll takes one to three minutes.

## Lay turns flat

The [picture with the Greek letters](ink.md) was made with these two commands, after a run over the whole scroll. `--ink KEY --ink-only` draws a public ink prediction instead of the scan.

```sh
turncount flatten PHercParis4 --turns 46 49 --slices 13200 18000
turncount picture PHercParis4 --flat work/PHercParis4/z00000-18946-plus/flat/PHercParis4_z13200-18000_w046-049_flat --pixel 4 --rotate --out scan.png
```

## Check it yourself

```sh
python eval/download.py labels wraps patches            # into the folder truth/
python eval/score_wraps.py --z0 4000 --z1 4800          # PHerc0139 against finished turns
python eval/count_crossings.py                          # the simplest rival, on PHercParis4
python eval/score_labels.py --rival crossings.npz       # PHercParis4 against turn numbers placed by hand
python eval/score_all_pairs.py                          # all 16,269 pairs of them: how many are sure, how many right?
python eval/score_chains.py                             # its exported chains against the same labels
python eval/score_patches.py                            # one turn number per hand-checked patch?
python eval/score_surfaces.py                           # exported surfaces against the same patches
python eval/download.py segments                        # surfaces that others made of three Grand Prize scrolls
python eval/score_segments.py PHerc1447                 # do they stay on one turn, and count turns 58, 60, 62 right?
```

`--z0` and `--z1` have to be those of the run. The default is a run over the whole scroll, except for `score_wraps.py` (4000 to 8000). `eval/score_gauge.py` scores the turn numbers by the published rules of [constraint-gauge](https://github.com/pscamillo/constraint-gauge): 97.1 % of neighbouring pairs are exact, and 46 % of all pairs are covered. `eval/score_rays.py` compares the challenge team's own winding rays with the labels (`python eval/download.py rays` first).

`eval/score_stores.py` compares winding inference stores with turncount at the same places. It makes the table of [this comparison](../eval/networks/README.md):

```sh
python eval/score_stores.py PHercParis4 --z1 18946 --store network=FOLDER
python eval/score_stores.py PHerc1447 --z1 24297 --axis axes/PHerc1447.npy --store network=FOLDER
```

FOLDER is a store with its `manifest.json`: for PHercParis4 the folder `winding_inference` of the challenge's spiral dataset (`eval/fit/prepare.py --rays` gets it), for PHerc1447 the one in the pack of [wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge).

## Install

The commands are on the [first page](../README.md#install). turncount has been tested on Linux with Python 3.13 and 3.14 and g++ 13; clang should do as well. The tests take a few seconds and need no network. The compiled part is tuned to the machine it is built on. To build a wheel for other machines, set `TURNCOUNT_PORTABLE=1` first.
