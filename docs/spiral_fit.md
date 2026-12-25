# Constraints in a spiral fit

How to give the constraints of turncount to the spiral fitter of the challenge (`spiral-fitting` in [villa](https://github.com/ScrollPrize/villa)), and why it needs a few settings with them. File and line numbers are those of villa's commit `ecd2c46` of 23 December 2026.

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
- **An outer shell**: a surface in the store with the tag `spiral-outer-shell`. The fit stops without one (`object_store_inputs.py:827`) unless `input_use_outer_shell` is false (`fit_session.py:365` and `421`).
- **A source for the spacing of turns.** The default, `"dense_spacing_mode": "winding_model"` (`config.py:625`), needs a winding inference, which does not exist for every scroll. Without one, set `"dense_spacing_mode": "grad_mag"`. It takes the spacing from the lasagna volumes, so the manifest has to name them (`fit_session.py:390`).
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
| `pcl_unattached_pcl_min_point_spacing` | 16 (`config.py:556`) | 0 | A point closer than this many voxels to the last one kept is left out (`spiral_helpers.py:124`). It is meant for dense points along a fiber. Turns can be closer than 16 voxels, so it takes turns out of a constraint: on PHerc0139, slices 4000 to 4800, 12 % of the points of the lines and 26 % of those of the chains. |
| `track_exclusion_radius` | 16 (`config.py:612`) | 0 | Points of tracks within this distance of a constraint are removed (`tracks.py:2191`; the constraints are part of the "trusted geometry", `fit_spiral.py:1660`). It is meant for verified patches, which replace the tracks beside them. A line touches a sheet in one point and replaces nothing. |
| `loss_weight_unattached_pcl_dt` | 4 (`config.py:635`) | 0 | A second loss that, late in the fit (`fit_spiral.py:873`), snaps a constraint onto whole turns of the current fit. A region that is still off by a turn would be held there. |

**The number of constraints per step.** `fit_spiral.py` multiplies this count, like all its counts, by the number of slices of the fit over 9,500, and rounds it to at least 1 (`scale_counts_for_z_range`, `spiral_helpers.py:81` to `98`; called through `scale_and_split_counts` at `fit_spiral.py:4562`). The file holds the number before scaling: 2375 x 400 / 9500 = 100 constraints per step on a slab of 400 slices, which is what was tested. The default of 84 gives 4. On several GPUs with `optimizer_distributed_split_batch`, the count is then divided among them (`ddp_helpers.py:213`). At most 32 points of a constraint are used per step (`sample_count_unattached_pcl_points_per_step`, `config.py:510`).

Weight and number were chosen on one slab of PHercParis4 (slices 8600 to 9000). They have not been tuned on other scrolls.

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
