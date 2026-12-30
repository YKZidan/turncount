# The comparison with the challenge's winding models: rules, results, and what went wrong

This page says how turncount was compared with the networks, so that others can judge and repeat them.

## The rules, written down before the test

- **Question.** Does turncount count the turns between two known points right more often than the challenge's winding models, on the same pairs?
- **Truth.** PHercParis4: turn numbers that people have placed, in windows on which no weight of turncount was chosen. PHerc1447: the published surfaces w058, w060 and w062.
- **Success** needed at least 5 points on both scrolls, with a 95 % interval above zero from drawing whole groups (groups of labels; blocks of 400 slices by an eighth of a turn).

## What happened

1. The first reading met the rule on both scrolls: +5.0 points on PHercParis4 and +5.8 on PHerc1447.
2. A separate check with its own code found that this reading was unfair to the networks. It read a ray at the foot of the perpendicular from the known point. Where a ray is not at right angles to the sheet, that foot lies on another sheet.
3. Read where the ray meets the sheet, the lead on PHerc1447 is gone (+0.2, -0.9 to 1.3) and the one on PHercParis4 is about half as large (+2.7, 0.8 to 5.0). **So the test failed, and turncount does not claim to count better.**

`python eval/score_stores.py` has the fair reading and prints this table. All pairs are ones that turncount is sure of. The network is `winding_model_9um` on PHercParis4, and version 3 on PHerc1447, from [wsm-v3-bridge](https://github.com/ToukoUrsin/wsm-v3-bridge).

| Scroll, truth | Turns apart | Pairs | turncount | network | difference (95 % interval) |
|---|---|---|---|---|---|
| PHercParis4, turn numbers placed by hand | 1 to 3 | 1,107 | 98.6 % | 95.8 % | +2.7 (0.8 to 5.0) |
| | 4 to 8 | 362 | 96.4 % | 96.1 % | +0.3 (-3.7 to 4.6) |
| PHerc1447, published surfaces | 2 | 15,101 | 90.1 % | 90.0 % | +0.1 (-0.8 to 0.8) |
| | 4 | 5,955 | 86.1 % | 84.4 % | +1.7 (0.0 to 3.2) |

On PHerc1447 it takes the places where the rays meet the surfaces, which are more than the check used.

**There turncount's own store is the poorer one.** Two turns apart, 64.7 % of all 53,254 pairs along its rays are right, and 75.8 % of 31,284 along those of the network. What it covers in addition is less reliable.

## What did not work

turncount and a network that agree are nearly always right. So we took out of the network's store for PHercParis4 what turncount does not confirm (57 % of the crossings), or only what it surely contradicts (1 %, and rays cut in two there), and gave the rest to villa's fitter: slices 8600 to 9000, 2,000 steps, one seed.

| Input | pairs right | mean per group | fibers |
|---|---|---|---|
| store at the default weight, as published | 31.7 % | 63.3 % | 61.3 % |
| the same, only what is confirmed | 30.7 % | 57.1 % | 61.2 % |
| the same, without what is contradicted | 26.0 % | 59.2 % | 60.9 % |
| rays as strong lines, as published | 75.4 % | 71.2 % | 68.3 % |
| the same with another seed | 77.3 % | 76.9 % | 68.0 % |
| only what is confirmed | 80.5 % | 75.5 % | 59.2 % |
| without what is contradicted | 76.3 % | 70.4 % | 65.5 % |

No variant gains more than the second seed does without losing fibers. A fit seems to be hurt more by the loss of coverage than by the wrong counts.

## Limits

- **turncount chooses the places.** "Same pairs" are those of which turncount is sure. There the network is right more often than elsewhere: 90 % on PHerc1447 against 76 % over all its pairs.
- **The networks were not made for this question.** Their rays are read between crossings here. Where a point lies close to a crossing they are more often right.
- **PHercParis4 is not a new scroll for either.** The published network learned from it, and its rays start from a finished fit with hand-checked patches. turncount's weights were chosen on other windows of it.
- **Three surfaces decide PHerc1447.** They lie next to each other in one part of the scroll, and some of their numbers may be wrong.
