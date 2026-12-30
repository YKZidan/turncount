# turncount against windsync on PHercParis4

[windsync](https://github.com/mevlanayalcin/vesuvius-windsync) (MIT) solves a smooth winding field for a whole scroll. These scripts put its field and turncount's numbers on the same 16,269 labelled pairs. The [README](../../README.md#together-with-windsync) has the short table.

## All rows

| | turncount | windsync v3 | windsync v4 |
|---|---|---|---|
| **the 74 % of pairs that turncount marks as sure** | **97.6 %** (95.4 to 98.9) | 78 % (73 to 83) | 81 % (76 to 85) |
| as many pairs, picked by the best of four rankings for windsync | | 81 % (76 to 85) | 83 % (79 to 87) |
| as many, by the best reading that we found afterwards | | 84 % (80 to 88) | 89 % (85 to 92) |
| the other 26 % | 12 % (7 to 21) | 58 % (46 to 70) | 61 % (52 to 71) |
| all pairs | 76 % (69 to 82) | 73 % (66 to 79) | 76 % (71 to 81) |

- Silence counts as wrong. The first row is chosen by turncount's own mark, which favours turncount, so rows two and three give windsync its own choice of as many pairs.
- windsync's differences come out about 2 % too large. After a correction that needs no turn numbers, v4 is right on 83 % of all pairs.
- turncount's sure numbers with windsync v4, made from the network's store, for the rest are right on 88 % (84 to 92), and on 91 % (88 to 94) with that correction.
- That all of turncount's answers must agree before it is sure was chosen with all windows in view. With "most of them" it is about 94 % on 79 % of the pairs.
- Half of all pairs lie in ten groups.

## To repeat it

1. Run turncount over PHercParis4 (`turncount run PHercParis4 --usual-gap 1.38`, as we did), get the labels with `python eval/download.py labels` (into `truth/`), and the challenge's `winding_inference` and `umbilicus.json` with `eval/fit/prepare.py --rays` (into `work/fit/public/`; see [the fits](../fit/README.md#set-it-up)).
2. Install windsync in its own environment, and run it on the published `winding_inference` of PHercParis4:
   - **v3:** `windsync solve --winding-dir winding_inference --umbilicus umbilicus.json --out-dir v3 --spiral-sense auto`. It takes 6 minutes on two threads and 4 GB of memory.
   - **v4:** the same with the scan, as in windsync's README. It needs about 8 GB. If the scan doesn't fit in memory, see below.
3. Read and compare:

```bash
python eval/windsync/read_field.py v4/winding_field.npz umbilicus.json relative_windings.json theirs.npz   # windsync's environment
PYTHONPATH=eval python eval/windsync/our_pairs.py ours.npz --work WORK --truth TRUTH
python eval/windsync/compare.py ours.npz theirs.npz
```

## How we did it

- **The rules came first.** The pairs, the reading, the questions and what may be called "ahead" were written down before windsync ran. For the second question windsync got four rankings of its own confidence, and the best one counts.
- **The version** is windsync's main branch of 25 December 2026, with its own settings.
- **The reading is windsync's own:** the difference of the field plus the wrapped angle, rounded.
- **v3** gives the figures of its page to the last digit (73.07 % of the pairs that it covers).
- **v4** came out better here than on its page: 75.8 against 74.2 %. That is outside the one point that our rules allowed, so it is not a reproduction of that figure. We report it because the difference is in windsync's favour. The figure on the page comes from an earlier build. windsync's own rerun with the published code is better, too, and gives the same slope (1.0184) and nearly the same mean error (0.384, here 0.376), but no exact share. We read the scan at level 4 in blocks, where windsync's command averages level 3 by two in one piece. The two are the same up to rounding, away from the edges of the blocks that windsync cuts itself. `scan_in_blocks.py` does this. On a made-up scan the normals agree within 0.02 degrees and the coherence within 0.0001.
- **Two separate reviews** recomputed the numbers of v3 and v4 and found the reading fair. They added the correction of the scale, the ranking "the same answer at 3 % other scale", and the two together, which is the best reading of windsync that we know. These came after the first scores, so they did not decide what is called "ahead". They are in the table because they favour windsync.

## Both tools together

windsync can also solve its field from **turncount's own store**. So the two work together on scrolls for which nobody has published a network's store, and without a graphics card:

```bash
turncount run PHerc0257 --sense CW --axis axes/PHerc0257.npy
cd work/PHerc0257/z00000-18872-plus
windsync solve --winding-dir winding_inference --umbilicus umbilicus.json --out-dir field --spiral-sense cw
```

turncount writes `umbilicus.json`, the centre line of the scroll, next to its store.

Take turncount's number where all of its answers agree. Elsewhere take the difference of the field, divided by its slope against turncount's sure numbers. `both.py` scores this, on PHerc0139 with `--z0 1200 --z1 8400` and the published turns from `python eval/download.py wraps`:

```bash
PYTHONPATH=eval python eval/windsync/both.py PHercParis4 field/winding_field.npz --work work --truth truth
```


- **PHercParis4**, where we chose this way of mixing out of two: 86.1 % of all pairs right (80.7 to 91.5), turncount alone 75.6 %, the field alone 69.7 %.
- **PHerc0139**, scored once after the choice was frozen: 47.8 % (42.4 to 53.3), turncount alone 40.3 %, the field alone 36.7 %. The gain over the better part is 7.5 points (5.6 to 9.5). turncount is sure of 39 % of the pairs there, and 77 % (72 to 81) of those are right.
- **The truth on PHerc0139 is not clean.** These are the challenge's finished turns 23 to 59 without w035, w041, w045, w046 and w050, which seem to be partial or to lie on their neighbour ([why](../../docs/surface_check.md)). We chose those five partly with turncount's own numbers. With all 37 turns, and pairs up to 36 turns apart, turncount is right on 15 % of all pairs, the field on 20 % and both together on 22 %. Of the 29 % that turncount is sure of there, 35 % (30 to 40) are right and 68 % are within one turn. How much of that is the truth's fault, we can't say. Within one turn it is 81.3, 62.4 and 76.4 %.
- With the network's store in place of turncount's, the mix is right on 90.1 % (86.7 to 93.3) on PHercParis4. That was not tested on another scroll.

On PHerc0139 windsync's automatic direction found nothing in turncount's store, so give it with `--spiral-sense`. It moved no score by more than 0.2 points there.

## What to keep in mind

- PHercParis4 is one scroll, and neither tool is blind on it. turncount was tuned on nine of its windows. windsync's defaults were studied on it, and the challenge's `winding_inference` was made along an earlier fit of this scroll.
- windsync is made to guide the spiral fit, where being within one turn everywhere can be worth more than being exact in places. This table does not measure that.
