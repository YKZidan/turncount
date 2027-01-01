# Numbers that a second program confirms

turncount makes its store from the public surface prediction and lasagna volumes, for a whole scroll in a few hours. It trains no network (its weights were tuned on parts of Scroll 1). [sheetwalk](https://github.com/musicowololo-source/sheetwalk), by another author, does the same job in another way. For [seven scrolls](../README.md#take-the-files), six of them Grand Prize scrolls, we have cut turncount's store down to the numbers that sheetwalk gives as well. They are fewer, and more of them are right. We could check that on a scroll outside the seven:

| PHerc. 139, five blocks, by [AndreasHad's unrolling](https://github.com/AndreasHad04/pherc139-unrolled): pairs right | 1 turn apart | 2 to 3 | 4 to 6 | 7 to 10 | all of these | pairs that get an answer |
|---|---|---|---|---|---|---|
| turncount's store | 98 % | 88 % | 76 % | 62 % | 85 % | 18 % |
| sheetwalk's store | 91 % | 82 % | 76 % | 69 % | 80 % | 26 % |
| sheetwalk's, cut to the same size by its own confidence | 96 % | 91 % | 88 % | 86 % | 91 % | 11 % |
| **what both say** | **98 %** | **94 %** | **91 %** | **89 %** | **94 %** | 11 % |

In each of the five blocks what both say is ahead of sheetwalk's cut store, by 2 to 6 points. sheetwalk counted another scan, so our comparison may be unfair to it: with a stricter one the lead halves. We found this after the stores existed, so it is an observation and not a test with rules set before.

**In a fit the confirmed store is no better than the whole one.** We expected a gain and wrote the rule first. In small fits on two blocks of PHerc. 139, one seed, the pairs right are 59 % with either. So for a fit take a whole store. The confirmed numbers are for checking: a label, a traced surface, or another count.

**A second count tells you more than one program's own confidence.** Among the pairs that sheetwalk is surest of (firmness 98 or more), 93 % are right where turncount agrees, and 80 % where it doesn't. The difference is there in each of the five blocks.

## Where to begin

In the [table of the files](../README.md#take-the-files) the last column names the 1,000 slices in a row in which the largest share of turncount's numbers is confirmed, and that share (ends with few crossings are left out). PHerc0332 has 600 to 1,600 (68 %). On PHerc. 139 agreement does tell where the count is right: in ten regions (five blocks, inner and outer half) the share of turncount's pairs 3 to 10 turns apart that are right goes from 60 to 88 %, and it rises with the share that sheetwalk confirms (rank correlation 0.83). We looked at that afterwards, on one scroll. It compares places within one scroll, not scrolls with each other, and at places smaller than these it no longer tells.

## How far to trust the confirmed numbers

- **It is a filter and repairs nothing.** Where the confirmed store has an answer, turncount's whole one is right just as often. Of the pairs on one ray 40 to 62 % are left on the five blocks, and 23 to 42 % on the seven scrolls. A second check with its own code found that about half of the gain comes from which rays are left.
- **Agreement is no proof.** Both programs read the same surface prediction and lasagna volumes, so they can make the same mistake.
- **The yardstick has errors, too.** By the challenge's published turns the gain is there up to six turns apart (4 to 6 apart 70 to 82 %, without five turns that look faulty). Beyond that they are too few to tell.
- **On Scroll 1** there was less to win: 96.2 to 97.2 % by hand-placed points up to ten turns apart.
- **On PHerc. 332** it was not enough. By numbered fibers, 28 of 31 confirmed pairs 2 to 3 turns apart are right (46 of 57 in the whole store), but only 17 of 29 at 4 to 10 turns (26 of 65).
- **The Grand Prize scrolls are harder.** Nobody has placed turn numbers on those six. The two programs agree there on 69 to 78 % of the steps between neighbouring crossings, but on only 17 to 36 % of the pairs about ten turns apart. So at that distance at least one of them is wrong on 64 to 83 % of the pairs, so a whole store is a risk in a fit there, and a heavy weight enforces its errors.
- **Others have put the two together before:** sheetwalk's author on Scroll 1 and PHerc. 125, with a stricter check of every step.

![A slice of PHerc. 139 with every piece of sheet in the colour of its turn, and a detail with turn numbers](img/PHerc0139_slice4300.jpg)

*PHerc. 139, slice 4300. Left: every numbered piece of sheet in the colour of its turn. There are seven colours, so they repeat. Right: the white square enlarged, with turn numbers counted from the inside. Nobody has corrected anything by hand.*
