# Checking finished surfaces with the turn numbers

`turncount audit PHerc0139 --surfaces FOLDER` compares finished surfaces, one per turn, with the numbers of a run. At thousands of places it asks how many turns lie between a surface and the next one, and how far apart they are. It does not know which surface is right. It only says where the order of the surfaces and the numbers do not fit together.

We ran it on the 37 turns of PHerc0139 that the challenge has published (w023 to w059, the versions that were current on 25 December 2026), slices 1200 to 8400. It takes 2.5 minutes after a run. 33 of the 36 pairs come out one turn apart, at 64 to 99 % of the places. The other three:

```
w041 to w042: THE SAME SHEET at 83% of 9247 places, median distance 3 voxels
w045 to w046: THE SAME SHEET at 85% of 10792 places, median distance 3 voxels
w046 to w047: 2 TURNS APART at 73% of 9211 places, median distance 34 voxels
```

The distances say the same without any turn number, because neighbours are usually 16 voxels apart. So it seems that two sheets have two surfaces each, and one sheet has none.

![Two places in PHerc0139 where two finished surfaces lie on one sheet](img/PHerc0139_w040-047.jpg)

*The scan at slice 4400 with the outlines of the published surfaces. Left: w041 (green) and w042 (blue). Right: w045 (green), w046 (blue), and the sheet between them and w047 that no surface follows.*

## Others were first

All three findings had been reported in the challenge's tracker before we ran this, in ways that don't use turn numbers from turncount: w045 and w046, and the missing sheet before w047, in [#1547](https://github.com/ScrollPrize/villa/issues/1547) (nerln, August 2026) and [#3060](https://github.com/ScrollPrize/villa/issues/3060) (EconLearn), and w041 and w042 in a comment on #1547 (damsolanke, October 2026). [#3076](https://github.com/ScrollPrize/villa/issues/3076) (mrluker) measures all three again over the whole height and lists more places. [#2167](https://github.com/ScrollPrize/villa/issues/2167) (ChaseHendrick) shows that w036 lies inside w034 in part of the gap in w035. So take this page as an independent check of theirs, not as news.

## What is unclear

Where a surface has a gap, `audit` compares the two on either side of it. These places say less:

```
where w035 is missing, w034 to w036: THE SAME SHEET at 53% of 1390 places, median distance 6 voxels
where w042 is missing, w041 to w043: one turn apart at 79% of 47 places, median distance 16 voxels
where w050 is missing, w049 to w051: one turn apart at 71% of 3834 places, median distance 18 voxels
where w053 is missing, w052 to w054: 2 TURNS APART at 51% of 47 places, median distance 30 voxels
where w056 is missing, w055 to w057: UNCLEAR, most often 2 turns apart at 38% of 47 places, median distance 25 voxels
```

turncount's numbers are wrong at some of all places, too. On the second scroll they are less accurate than on the first, as the [README](../README.md#where-it-fails) says. We trust the three findings above because the numbers, the distances and the scan agree. Somebody who knows how these surfaces were made should look at them before anything is changed.
