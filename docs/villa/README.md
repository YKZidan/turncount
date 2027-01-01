# The weight of the dense spacing loss in the spiral fit

**Tested in full fits by the author of [PatchTies](https://github.com/mikulrai/PatchTies)** (30,000 steps, PHercParis4, slices 8,500 to 9,000, two seeds): 75.3 and 76.0 % of the marked pairs are right at 12, 92.5 and 92.7 % at 150, 93.4 and 92.5 % at 600. Jumps along traced fibers go up by 27 % at 150 and by 56 % at 600. So 150 is the value to compare with your 12. In our own fits with smaller steps (two slabs, verified patches, the published store, one seed) 12, 150 and 600 had 96.7, 100.0 and 99.5 % on one slab and 54.0, 85.5 and 80.7 % on the other, and 87.9, 87.3 and 82.8 or 84.4, 82.6 and 80.8 % of the fiber points on one winding.

**The rest is about our own short fits with large steps.** The numbers below come from fits at ten times villa's learning rate. With a third of that rate and three times the steps the lead of 600 over 12 goes from 30.7 to 2.9 points on one block and from 20.3 to 26.7 on the other (one seed. With a second one the short fits had 4.5 and 21.7). After each fit's own best correction of the spacing 3.0 and 1.3 points are left, so what the weight brings there is mostly the right spacing (slabs 14000 and 16800, verified patches, the published store, one seed: 75.3 and 90.1 %). The config in the patch has 150, the value from the full fits.

**In small CPU fits on PHercParis4 (2,000 of 30,000 steps), raising `loss_weight_dense_spacing` from 12 to 600 took the share of label pairs with the right winding difference, mean per group, from 72 to 89 % with the published store and verified patches. These are not full-length fits. With tracks in place of the patches it went from 57 to 85 % with the published store, from 51 to 82 % without a store, and from 57 to 92 % with turncount's, which has not seen the scored labels.**

![The longest row of labels in both fits](../img/weight_before_after.jpg)

*To try it:* from the root of villa, `git apply dense-spacing-weight.patch`. Then, in `spiral-fitting`, with your own window, manifest and store:

```sh
FIT_SPIRAL_CONFIG_OVERRIDES="$(jq '. + {"z_begin": 9000, "z_end": 9400}' configs/wind_model/wind_model_w150.json)" \
  python fit_spiral.py --inputs inputs.json --object-store scroll.vcobj --object-store-author me
```

The next thing to settle is a second section or scroll: one full fit at 150 beside your 12. It needs an outer shell in the object store, like every fit with a winding store.

An open [pull request 3100](https://github.com/ScrollPrize/villa/pull/3100) by praysmld uses 360 in `grad_mag` mode, together with a changed loss. There 600 gives too few turns on PHerc. 343, and 1,000 bends a sheet of PHerc. 0211.

*Why it might be.* The spacing loss is a residual in windings. Tracks, patches and point collections are compared in voxels of the spiral, where a winding starts out at 16. A fitted winding that spans two real ones costs 12 (4.5 through the Huber loss in `winding_model` mode). A track with half its points a winding off costs about 400. That balance is not the whole story: with the tracks at a fiftieth and the store at 12, both trial slabs got far worse (46 and 50 %, against 74 and 72 with the store at 600).

*What was run.* villa at `ecd2c46`, code unchanged, but far smaller than a real fit: 2,000 of 30,000 steps, a learning rate of 3e-4 for 3e-5, one flow stage for two, a flow grid of 24 voxels for 16, and fewer samples of tracks and normals. The table: six slabs of 400 slices (from 7600, 9600, 13200, 14000, 14800 and 16800), two seeds, tracks and normals on, verified patches, fibers and all point collections off, `loss_weight_dense_spacing_density` left at 12, `shell_min_confidence` 0. Score: `relative_windings.json`, 31 groups of labels, mean share of correct pairs per group. Rules written before the fits at 600 and after trials on two other slabs (for turncount's store at 12, after the first result), one scoring.

| Spacing from | 12 | 600 | difference (95 %) | after one correction of the spacing |
|---|---|---|---|---|
| lasagna density, factor 0.161 | 50.8 | 81.7 | +30.9 (16.2 to 47.8) | +15.9 (6.7 to 28.2) |
| the published store | 56.5 | 85.4 | +28.9 (17.4 to 42.3) | +13.5 (4.4 to 23.7) |
| turncount's store | 57.3 | 92.0 | +34.7 (21.0 to 52.0) | +18.9 (8.6 to 33.2) |

*What gets worse.* Points of traced fibers that stay on one winding: 76.3 to 72.9 % without a store (-3.5, -6.0 to -0.5), level with the published one, -2.5 with turncount's. After the correction -9.0, -3.6 and -6.1. In voxels no loss is shown: fiber points within 5 voxels of their surface change by -0.4 without a store (-2.4 to +2.3) by +2.2 with the published one (0.4 to 4.0), and by -0.2 with turncount's (-2.2 to +1.4).

*What speaks against it.* On the two trial slabs (one seed) 600 was ahead as it is in three of four comparisons, and behind in all four after each fit's own best correction (by 1 to 9 points). On one of them, without a store, 200 did far better than 12 and 600 (81 % against 59 and 57), so 600 need not be the best value there. On the six slabs of the table 200 lies between: 68 % without a store and 88 % with turncount's (one seed), with fibers hardly worse than at 12.

*With verified patches in place of the tracks.* The published store on five of the six slabs, two seeds: 72.2 to 89.4 % per group, +17.3 (9.5 to 25.4), +16.8 (9.0 to 24.5) after one correction. Over all pairs 66.4 to 89.1 %, with one slab a point behind. Fibers level. The patch samples per step are 90 and 60, six times what villa would scale them to for this height, and the winding pairs 5,389, its own number. A trial on another slab had shown little (75.3 and 76.8 %). Then one seed, exploratory by our rules, gained 21.6 points, so a second one was made to decide alone: 76.3 to 89.2 %, +12.9 (3.4 to 24.7). It repeats the same slabs, store and labels. In it 10 of 25 groups get better, 3 worse, 12 stay.

*Another explanation.* At 600 the other losses end lower, too (patch radius 35.9 for 39.2 over the last 200 steps, normals 4.6 for 7.0). So the heavy weight may only bring a short fit to the right count sooner. One pair with 10,000 steps at the same high rate seemed to speak against that (slab 14000, seed 1, same learning rate): 12 ends at 45.4 % per group and 600 at 88.7 %, after 69.3 and 100 % in the short fits. It is one slab, and longer made both worse, perhaps for the learning rate, ten times villa's. With smaller steps 12 stays behind (first paragraph). The published store was made along a fit that used these labels, and the same people made labels and patches. turncount's store hasn't been tried with patches.

*Limits.* No full-length fit of our own among these, and three longer pairs on this scroll. Two pairs at 12 and 150 have all 30,000 steps, on a coarser grid (slices 11,200 and 15,200, one seed): 61 to 70 % and 61 to 72 % of the pairs right, neither lead certain ([numbers](../weight.md#full-length-on-other-sections)). 600 is the first value tried. The density factor 0.161 comes from labels of this scroll. With the default 0.25 the fit without a store has 52 % at 600 (one seed), so there the weight needs a factor that fits the scroll. A store needs none, but the published one was made along a fit that used those labels, and turncount's run had its density given by hand, a value chosen on other parts of this scroll.

*A second scroll.* On five slabs of PHerc0139 (two seeds, rules written before the fits, no patches) turncount's store has 69.8 % at 600 and 55.9 % at 12: +13.8 (6.8 to 22.1), and +10.5 (6.4 to 16.8) after one correction of the spacing. That leaves out five published turns that look wrong, chosen partly with turncount. With all turns, and rays only cut where others have reported two turns on one sheet or a missing one (#1547, #3076), it is 53.3 against 41.9 %: +11.4 (4.9 to 19.4), looked at after the result. With all turns and no cut it is 30.8 against 28.6 %, and the lead is not certain. Judged by [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled) instead, with no turn left out, pairs up to ten turns apart go from 34.1 to 63.5 % (+29.4 (21.5 to 37.4)). Without a store the weight brought no certain gain there (55.3 against 54.5 %), since the density factor of the file's metadata is off: after one correction 600 leads by 8.7 (5.0 to 13.9).

*The patch* adds one config, `wind_model_w150.json`, for fits with a winding store, and three sentences in `descriptions.json`. It changes no default. The config keeps villa's own length, learning rate and numbers of samples, as PatchTies' full fits did. It leaves `shell_min_confidence` at villa's 0.25, as those fits did. Our own short fits had 0: with the default most winding pairs between the rows of the outer shell are left out ([found by wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge)).

*To repeat it:* `eval/fit/fair_test.py` in https://github.com/YKZidan/turncount
