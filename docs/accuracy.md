# More on the accuracy of the numbers

The [README](../README.md#together-with-windsync) has the main numbers. This page holds the rest.

## All pairs that people have placed on Scroll 1

Scored against all turn numbers that people have placed on PHercParis4, in the windows that were not used to tune the weights. Each cell says how many pairs of labels are right, with the 95 % interval from drawing whole groups of labels, and how many of all pairs that covers.

| Turns between two labels | 1 | 2 to 3 | 4 to 8 | 9 or more |
|---|---|---|---|---|
| pairs of labels (groups) | 824 (111) | 1,318 (108) | 1,901 (77) | 2,598 (31) |
| **sure pairs** | **99.6 %** (99.0 to 100), covers 85 % | **98.5 %** (97.2 to 99.6), covers 83 % | **97.1 %** (94.2 to 99.1), covers 83 % | **97.9 %** (95.0 to 99.9), covers 62 % |
| **pairs on one exported line** | **99.6 %** (99.0 to 100), covers 61 % | **97.4 %** (95.3 to 99.1), covers 59 % | **97.9 %** (96.2 to 99.4), covers 53 % | **96.1 %** (92.3 to 100), covers 36 % |
| all numbered pairs, without the check | 97.8 %, covers 89 % | 95.1 %, covers 89 % | 91.8 %, covers 91 % | 70.7 %, covers 88 % |

- **What is sure.** Every part of the scroll is solved again five times with disturbed evidence. A pair is sure if all answers have the same number of turns between its points.

Two groups of labels hold 59 % of the pairs nine or more turns apart, so that column is the weakest.

## More on that table

- **Few groups hold most of the far pairs.** Two groups hold 59 % of those nine or more turns apart. With every group counted alike, 89 % of the sure ones are right there.
- **How clean the test is.** The weights were tuned on nine other windows. Two later choices were made while looking at scores that included the windows of this table: how the check weighs links when windows are joined, which changed no number in this table by more than 0.2 points, and that all answers have to agree and not only most.
- **Over all windows**, those used for tuning among them, sure pairs are right in 99.1, 97.6, 96.3 and 98.1 % of cases.

- **Of two points on one hand-checked patch**, some 2 mm apart, 83 % have the same number, and 94 % where the trust of both is at least 0.95 (42 % of them).

## A second scroll

On PHerc0139, slices 1200 to 8400, with no setting changed, against the turns 23 to 59 that the challenge has published as finished surfaces. Share of pairs right, along the exported lines:

| Turns apart | 1 | 2 to 3 | 4 to 8 | 9 or more | lines without any mistake |
|---|---|---|---|---|---|
| all published turns | 85.0 % | 69.7 % | 52.0 % | 14.5 % | 34 % |
| without five of them | 94.4 % | 88.7 % | 83.0 % | 69.7 % | 80 % |

The first row counts every difference as our mistake. The second leaves out w035, w041, w045, w046 and w050, and all pairs with one of them in between. Two of these surfaces are partial. The other three seem to [share a sheet with a neighbour](surface_check.md), which would shift counts across them. We chose the five with turncount's own numbers and the scan, so the second row is not an independent test. The numbers outside the lines are weaker: without the five, 82 % of neighbouring pairs are right.

## What joining costs

turncount solves windows of 400 slices and then joins them. On PHercParis4 a window alone loses or adds a turn at 36 of 1,000 steps between people's points, and at 41 after joining. The constraint lines don't suffer from this: they use only steps on which the answer before joining agrees too.
