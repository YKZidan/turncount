# The settings of the other fits

`fit.py --settings FILE`. The number at the end is `loss_weight_dense_spacing`. Without `--steps` the two `full_*` files make 30,000 steps, and every other file 2,000.

| File | Fits | Learning rate | Steps we made |
|---|---|---|---|
| `long_*` | Scroll 1, slices 8,400 to 9,600, tracks and a store ([how](../README.md#a-longer-section)) | 1e-4 | 6,000 |
| `full_*` | Scroll 1, slices 11,200 and 15,200, tracks and the challenge's store ([how](../README.md#all-30000-steps)) | 3e-5 | 30,000 |
| `slow_patches_*` | Scroll 1, two blocks, checked patches and the challenge's store, no tracks | 1e-4 | 6,000 |
| `short_store_*` | Scroll 1, tracks and a store. For 12 take `../settings.toml` | 3e-4 | 2,000 |
| `slow_other_scroll_*` | PHerc. 139 and PHerc. 332, tracks and a store | 1e-4 | 6,000 |
| `short_other_scroll_*` | the same | 3e-4 | 2,000 |

The inputs for the other two scrolls aren't online yet.
