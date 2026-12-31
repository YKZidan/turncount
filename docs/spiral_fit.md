# Stores and constraints in a spiral fit

How to give what turncount writes to the spiral fitter of the challenge (`spiral-fitting` in [villa](https://github.com/ScrollPrize/villa)), and why it needs a few settings with them. File and line numbers are those of villa's commit `ecd2c46` of 23 December 2026.

## Which store to take

A whole one. `NAME-fit.zip` on the results branch has turncount's, and [sheetwalk](https://github.com/musicowololo-source/sheetwalk) publishes one for every Grand Prize scroll. In small fits on two blocks of PHerc. 139 sheetwalk's did better by one yardstick and as well by the other ([table](weight.md#what-a-store-does-to-a-fit)). A store cut down to the numbers that both programs give did no better than turncount's whole one, though more of its pairs are right. Such a store is for checking. `NAME-confirmed.zip` holds one for seven scrolls, and [`python -m turncount.confirm`](usage.md#keep-only-what-a-second-program-confirms) makes others.

## Give a store weight

**This is the shorter way, and in our short fits it did at least as well as the lines below.** Name the store (`winding_inference/`) with its `umbilicus.json` in the inputs, import the outer shell (section 2) and merge the `store_settings.json` that lies beside it into your settings:

| Setting | Default | Here | Why |
|---|---|---|---|
| `dense_spacing_mode` | `"winding_model"` | the same | Reads the store. |
| `loss_weight_dense_spacing` | 12 (`config.py:645`) | 150 | In `NAME-fit.zip` it is still 600: change it to 150. In full fits by the author of PatchTies, on one section of Scroll 1, 150 counted about as well as 600, with fewer jumps. Our own short fits used 600. See below. |
| `shell_min_confidence` | 0.25 | 0 | With the published shell of PHercParis4 the default leaves out about 80 % of the pairs of a store (found by [wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge)). With the shells that turncount makes, both values keep nearly all. |
| `loss_weight_shell_outer` | 1.0 | 0 | turncount's shell says where the store ends, not where the papyrus does. Leave this line out if you use a real shell. |

It works for any store, and for a fit without one, whose spacing comes from the lasagna volumes. There the density has to be right, though: with a heavy weight the fit follows `dense_grad_mag_factor`, right or wrong. On PHercParis4 the default 0.25 left the count at 52 %, and 0.161, which we took from labels, gave 82 %.

**Why 12 is light.** The loss for the spacing counts in turns, and the losses for tracks, patches and constraints count in voxels of the spiral, where a turn starts out 16 voxels wide. So a fitted turn that spans two real ones costs 12, or 4.5 with a store, whose loss is a Huber loss that bends at half a turn (`winding_model_huber_delta`). A track with half of its points a turn off costs about 50 x 8 = 400.

**What it did.** On six blocks of PHercParis4 the plain fit went from 50.8 to 81.7 % of turns right, the challenge's store from 56.5 to 85.4 %, and turncount's from 57.3 to 92.0 %. Fewer traced fibers stay on one turn: 3.5 points without a store and 0.4 with the challenge's, or 9.0 and 3.6 after a correction of the spacing. The fits had 2,000 steps, tracks, and no patches checked by hand. With such patches in place of the tracks the challenge's store, made along a fit that used these labels, went from 72.2 to 89.4 % on five blocks (two seeds), after a trial on another block that showed little. All of these fits take steps ten times as large as the fitter's own. **With a third of that step size and three times the steps the lead of 600 goes from 30.7 to 2.9 points on one block and from 20.3 to 26.7 on the other (one seed. With a second one the short fits had 4.5 and 21.7). After each fit's own best correction of the spacing 3.0 and 1.3 points are left, so what the weight brings there is mostly the right spacing.** 600 costs fibers: 4 to 5 points fewer stay on one turn. In full fits by the author of [PatchTies](https://github.com/mikulrai/PatchTies) 150 counts as well as 600 and costs less. So take 150 there ([table](../README.md#one-setting-that-gets-most-wrong-turn-counts-right)). 600 is the first value we tried, and a heavy weight enforces wrong numbers too. [All numbers and limits](../eval/fit/README.md#one-number-the-weight-of-the-spacing).

The rest of this page is about the constraint lines. With the store at that weight they may not be needed.

## The constraints

With the fitter's own defaults the constraints are read but hardly count: on a slab of 400 slices, 4 of them are drawn per step, some of their points are thinned out, and they weigh 2 where a track weighs 50. `constraints/fit_settings.json` changes that.

## 1. Import the constraints

The fitter reads point collections from an object store. `vc_object_ingest` puts them there, once:

```sh
C=work/PHerc0139/z04000-04800-minus/constraints
vc_object_ingest --db scroll.vcobj --author me --tag turncount --point-collections $C/lines.json
```

`lines.json` is the file that was tested in a fit. `chains.json` can be imported in the same way.

No `--derive-uuids`, `--volume-uuid` or `--scale-factor` is needed. Every collection has a UUID, and the file says under `coordinates` in which volume its points are. If the options are given all the same, the UUIDs of the file are kept, and a frame that differs from the file's is refused as a "geometry coordinate conflict".

**Which frame.** All objects of a fit have to name one volume, and stored coordinates are divided by their `scale_factor` to get voxels of that volume (villa's README, "Frames and units").

- PHerc0139: volume `20250728140407`, scale factor 1. Nothing to think about.
- PHercParis4: the results are in voxels of level 2 of the 2.4 µm scan, so the file says volume `20260411134726`, scale factor 0.25. The other inputs have to be imported in the same frame, and the fit needs `"fit_volume_level": 2` (`config.py:740`). Then `z_begin`, `z_end` and all distances are in voxels of level 2, like the slices of turncount.
- The published spiral dataset of PHercParis4 is in voxels of level 2 as well, and villa's README imports it with `--scale-factor 1` under a volume name of your choice. To add the lines to such a store, take the frame out of the file and give the same options as for the rest: `jq 'del(.coordinates)' lines.json > plain.json`. In that case leave `fit_volume_level` at 0.

## 2. What the fit needs besides

- **An input manifest** (`--inputs`) with the volume, the facts of the scroll and the umbilicus (villa's README, "Input manifest"). The two orientation properties from the public metadata give the rolling direction by the same rule that turncount uses.
- **An outer shell**: a surface in the store with the tag `spiral-outer-shell`. The fit stops without one (`object_store_inputs.py:827`). Don't switch `input_use_outer_shell` off to get around that: the fitter then leaves out the winding inference as well, without a word (`fit_session.py:413`), and no setting for its weight has any effect. If your scroll has no published shell, turncount writes one beside every store, `outer_shell/`: the outermost crossing in every direction, 15 voxels further out. For a store of another maker, `python -m turncount.shell winding_inference umbilicus.json outer_shell` makes it. Import it with

  ```sh
  vc_object_ingest --db scroll.vcobj --author me --tag spiral-outer-shell --surface outer_shell
  ```

  `python eval/fit/check_store.py FOLDER --z0 9000 --z1 9400` then says, with villa's own code and without a fit, how many pairs of the store the fitter would count.
- **A source for the spacing of turns.** The default, `"dense_spacing_mode": "winding_model"` (`config.py:625`), needs a winding inference. turncount writes one into `winding_inference/`; the challenge's models can make one too. With either, look at `"shell_min_confidence"`: on PHercParis4 the default leaves out about 80 % of the pairs ([wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge)), and 0 keeps them. The same number decides where the outer shell counts in the fit, so 0 changes that, too. Without a winding inference, set `"dense_spacing_mode": "grad_mag"`. It takes the spacing from the lasagna volumes, so the manifest has to name them (`fit_session.py:390`).
- **Tracks**, if you want them: they are off by default (`"input_use_tracks"`, `config.py:537`).

The constraints replace none of these. They say how many turns lie between points; normals, tracks and spacing say where the sheets are.

## 3. Start the fit

`fit_settings.json` holds settings of the fitter and nothing else, so it can be merged with your own:

```sh
export FIT_SPIRAL_CONFIG_OVERRIDES="$(jq '. + {
  "z_begin": 4000, "z_end": 4800, "dense_spacing_mode": "grad_mag", "input_use_tracks": true
}' $C/fit_settings.json)"
python fit_spiral.py --inputs inputs.json --object-store scroll.vcobj --object-store-author me
```

Two lines of the log show that the constraints are in use. `sample_count_unattached_pcls_per_step` should be a quarter of the number of slices, and `unattached_pcl_radius` in the loss should be above zero in the first steps.

In a VC3D session, numbers of samples that you type in are taken as they are, not scaled (`spiral_runtime.py:989`). Set `sample_count_unattached_pcls_per_step` to a quarter of the number of slices there. The other settings are the same.

## What each setting does

A constraint none of whose points lies on a verified patch is an "unattached" collection for the fitter (`pcl_views.py:116`). It is one strip of points in the order of their ids. The radius loss (`losses.py:1262`) takes the radius of every point in the fitted spiral, subtracts its turn number times the width of a turn, and asks that the result be the same along the strip (`losses.py:1467` to `1478`). So only differences between turn numbers count.

| Setting | Default | Here | Why |
|---|---|---|---|
| `loss_weight_unattached_pcl_radius` | 2 (`config.py:634`) | 20 | Weight of that loss. Tracks have 50 (`config.py:640`), and many thousands of them are drawn per step. |
| `sample_count_unattached_pcls_per_step` | 84 (`config.py:509`) | 2375 | Constraints drawn per step. See below. |
| `pcl_unattached_pcl_min_point_spacing` | 16 (`config.py:556`) | 0 | A point closer than this many voxels to the last one kept is left out (`spiral_helpers.py:124`). It is meant for dense points along a fiber. Turns can be closer than 16 voxels, so it takes turns out of a constraint: on PHerc0139, slices 4000 to 4800, 12 % of the points of the lines and 25 % of those of the chains. |
| `track_exclusion_radius` | 16 (`config.py:612`) | 0 | Points of tracks within this distance of a constraint are removed (`tracks.py:2191`; the constraints are part of the "trusted geometry", `fit_spiral.py:1660`). It is meant for verified patches, which replace the tracks beside them. A line touches a sheet in one point and replaces nothing. |
| `loss_weight_unattached_pcl_dt` | 4 (`config.py:635`) | 0 | A second loss that, late in the fit (`fit_spiral.py:873`), snaps a constraint onto whole turns of the current fit. A region that is still off by a turn would be held there. |

**The number of constraints per step.** `fit_spiral.py` multiplies this count, like all its counts, by the number of slices of the fit over 9,500, and rounds it to at least 1 (`scale_counts_for_z_range`, `spiral_helpers.py:81` to `98`; called through `scale_and_split_counts` at `fit_spiral.py:4562`). The file holds the number before scaling: 2375 x 400 / 9500 = 100 constraints per step on a slab of 400 slices, which is what was tested. The default of 84 gives 4. On several GPUs with `optimizer_distributed_split_batch`, the count is then divided among them (`ddp_helpers.py:213`). At most 32 points of a constraint are used per step (`sample_count_unattached_pcl_points_per_step`, `config.py:510`).

Weight and number were chosen on one slab of PHercParis4 (slices 8600 to 9000). They have not been tuned on other scrolls.

## Any other store as lines

The rays of a winding inference store can be given to the fitter as lines too, whoever made it. In [our test](../eval/fit/README.md) that took the challenge's own store from 63.5 to 83.0 % of turns right on PHercParis4, with fibers at 75.9 in place of 77.6 %. Those were fits of 2,000 steps on 400 slices, and it was not one of the questions we had written down before.

```sh
python -m turncount.rays winding_inference umbilicus.json rays.json --z0 10000 --z1 10400
```

This writes one line per ray that has at least eight crossings between the two slices, and `fit_settings.json` with the weights. The fit then gets the store as before, `rays.json` as relative windings, and those weights. The numbers are the store's own, and nothing is checked. The files get large (90 MB for 400 slices of that store), and `--every 5` takes only every fifth ray. We have not tried how many rays are needed. It reads any store with the format's `manifest.json`; we have run it on the challenge's and on sheetwalk's.

## Numbered patches instead of lines

**The lines did better.** In the one block where we tried both (slices 8800 to 9200 of PHercParis4, one seed, a block used for tuning), a fit with numbered patches had 68.3 % of the turns right and one with the lines 88.3 %. Both together had 87.7 %. So use the lines. This section is for those who want to go on from there.

A line says how many turns lie between a few points. A numbered patch says more: here is a piece of the sheet, and it is turn 46. The fitter has always taken both, as hand-checked patches and hand-placed absolute numbers. `turncount patches PHerc0139 --z0 4000 --z1 4800` writes them without a hand, from the surfaces of `turncount surfaces`:

- tiles of 24 by 24 cells of every turn, cut down to the points whose trust is at least 0.95 (on PHercParis4 97.6 % of the pairs of such points were right, on PHerc0139 77 %; see [accuracy.md](accuracy.md)). Tiles with fewer than 40 whole cells are left out;
- `abs_winding.json`, up to 24 points on each tile with the number of its turn. They lie away from the edge, which the fitter trims, and from angle zero, where the number changes.

`python eval/fit/put_patches.py work/.../patches scroll.vcobj` puts both into a store and ties each number to its tile with villa's own search (it needs villa's Python package `vc_object_store`). On slices 10200 to 10600 of PHercParis4 villa's unchanged `fit_spiral.py` read them that way. With another importer, import the tiles as patches and the file as point collections, in the frame described above, and let villa link them.

Then the fit needs, besides section 2:

| Setting | Default | Here | Why |
|---|---|---|---|
| `input_use_verified_patches` | on | on | Reads the tiles. |
| `input_use_pcl_absolute` | on | on | Reads the numbers. |
| `sample_count_absolute_winding_pcls` | 48 | 64 per step after scaling | A slab of 400 slices would otherwise get 2 numbered patches per step (see "The number of constraints per step"). |
| `sample_count_absolute_winding_points_per_pcl` | 4 | 1 | All points of a tile say the same. |
| `shell_outer_winding_idx` | 130 | number of the outermost turn | With absolute numbers the shell has to lie on the right turn as well. |

The tiles are automatic. Where turncount is a whole turn off and does not see it, the patch carries the wrong number and the fitter believes it. Keep them apart from patches that people have checked.

## With annotations made by hand in the same store

Collections with relative turn numbers form one group, `relative_windings`, and every group gets the same share of the draws (`object_store_inputs.py:994` and `1255`, `losses.py:90`). A few dozen annotations made by hand would drown in thousands of lines. A group of their own for the lines prevents that:

```python
import json
from vc_object_store import ObjectStore

lines = json.load(open("lines.json"))["collections"].values()
with ObjectStore.open("scroll.vcobj", author="me") as store:
    for line in lines:
        store.set_meta(line["uuid"], "sampling_group", "turncount")
```

## Fewer, surer constraints

`constraints.npz` holds the share of evidence against every point. To keep only lines on which it stays below 2 % everywhere:

```python
import json
import numpy as np

points = np.load("constraints.npz")
of_lines = points["kind"] == 1
worst = np.zeros(points["constraint"][of_lines].max() + 1)
np.maximum.at(worst, points["constraint"][of_lines], points["against"][of_lines])
data = json.load(open("lines.json"))
data["collections"] = {
    key: line for key, line in data["collections"].items()
    if worst[int(line["name"].split("-")[1])] < 0.02
}
json.dump(data, open("sure_lines.json", "w"))
```
