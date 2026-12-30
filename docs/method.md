# The method

turncount gives every piece of sheet in a rolled scroll a whole turn number, and from the numbers a place on the unrolled strip. This page says exactly what it computes. All lengths are in voxels of the surface prediction. Every constant is named in [`settings.py`](../src/turncount/settings.py) or, for the compiled part, in [`settings.hpp`](../src/cpp/settings.hpp).

## Input

For each scroll, all from the open-data bucket of the Vesuvius Challenge:

- the **m7 surface prediction**, thresholded at 0.2, of which only "surface or not" is used;
- the **lasagna volumes** `nx` and `ny` (two components of the sheet normal, whose sign is arbitrary) and `grad_mag` (winding density: how many turns are crossed per voxel along the normal);
- the published **axis** (umbilicus), if there is one. Points that lie more than 400 voxels beside the line between their neighbours are taken for mistakes and left out, with a message (PHerc0211 has six near slices 13400 and 16000, PHerc0800 two near its upper end).

Where the lasagna volumes were made on another scan than the surface prediction, the published transform between the two scans maps positions, and its transpose maps normals back.

## 1. Nodes and links (`read`)

The scroll is worked on in windows of 400 slices, plus one layer of cells that two neighbouring windows share.

**Nodes.** The volume is cut into cells of 20 x 20 x 20 voxels. In a cell with at least 100 surface voxels, the voxels are counted in layers along the sheet normal. Every peak of that count is a sheet; a run of layers with two peaks is cut at the dip between them. A sheet that covers at least 0.2 of the cell's cross-section becomes a node, with the mean of its voxels as position. Its normal is first turned away from the axis.

**Same-sheet links** join nodes of neighbouring cells, up to 36 voxels apart, if

- their normals agree within about 45 degrees (cosine at least 0.7),
- each lies close to the tangent plane of the other (the two offsets cancel on a smoothly bent sheet; their mean may be 2 + 0.12 x distance), and
- at least 0.6 of the straight way between them has surface within one voxel. This share is called the *contact*.

**Next-sheet links ("steps").** From every node a walk goes along the normal, outwards and inwards, in steps of half a voxel, following the normal field, until it has left its own sheet, crossed a gap, and reached the middle of the next one. The link goes to the node closest to that place. On the way the winding density is summed up. The density volumes are off by a factor that differs between scrolls, so the sum is divided by the *usual gap*: the median over well supported steps in the same window, measured in two rounds. (The run over the whole of PHercParis4 is the exception: it was given 1.38 with `--usual-gap`. Measured, it is 1.24 on slices 15200 to 15600.) The result is called the *span* of the step: about 1 for a normal gap, about 2 where the prediction missed a sheet.

**Which way is out.** The direction away from the axis is wrong where a scroll is crushed. So every node starts with the cosine between its normal and that direction, and 200 sweeps replace it by the weighted mean of its neighbours' values (weight: contact for sheet links, half the cleanness of the gap for steps, and 0.02 for the starting value). Where the result is negative, the normal is turned round.

**Support.** A link is trusted by the small loops around it. For a sheet link *a-b*: if the next sheets of *a* and *b* are joined as well, that is a loop that closes. If the next sheet of *a* is joined to *b* itself, that is a contradiction. For a step *a-b*: every sheet neighbour of *a* whose own step arrives on the sheet of *b* closes a loop. Support is the number of closed loops minus twice the number of contradictions. (A step that is confirmed by the step back from *b* counts double.)

## 2. Whole numbers (`solve`)

Let the angle of a node around the axis be `t`, in turns from 0 to 1, and its unknown turn number `N`. The *winding coordinate* is `w = N + s t`, where `s` is +1 or -1 depending on the rolling direction (`--sense`; the spiral fitter calls +1 `CW` and -1 `ACW`). It changes smoothly along a sheet and grows by one from a sheet to the next one outwards. So a link says

    N[b] - N[a] = k + s (wrap(d) - d),   d = t[b] - t[a],   wrap(d) = d brought to -0.5 .. 0.5

with `k = 0` for a sheet link and `k` = the span rounded to 1, 2 or 3 for a step. The right side is a whole number.

The solver minimises the sum over all links of

    weight x |N[b] - N[a] - right side|

over whole numbers. The weights are:

- **sheet link:** 3 x (a value by support: 0.05, 0.1, 0.25, 0.5, 0.8, 1, 1.2 for support -4 to 2) x contact². The contact counts as at least 0.5.
- **step:** 5 x (a value by support: 0 below 3, 0.05 from 3, 0.4 from 6, 1 from 10, 1.4 from 14) x exp(-e² / (2 x 0.25²)) x (1, 0.6 or 0.4 for one, two or three turns) x min(1, span / 0.15). Here `e` is how far the span is from the whole number, less 0.2 that is free.

**Where the weights come from.** They were chosen on PHercParis4, by running the solver on a few windows (first slices 8000, 10400, 12400 and 15600, and slices 11000 to 11400, which lie in the windows 10800 and 11200; the last round on 8000 and 12400) with different tables and comparing the answers with two kinds of public hand-made data: turn numbers placed on points across the sheets, and hand-checked surface patches along the sheets. The two pull in opposite directions: heavier sheet links keep patches whole but lose turns between sheets. The windows at 8400, 8800 and 9200 were also looked at while the method was built. The scoring scripts therefore report all nine windows apart from the rest. No weight was chosen on any other scroll.

Two later choices saw scores over all windows, the other ones included: weighing the links between clusters by the *square* of the agreement (section 4; without it, the shares of right pairs in the other windows are within 0.2 points of what they are now), and asking *all* answers to agree in a chain, not most of them. The trust value for surfaces was chosen on hand-checked patches in four windows, two of which are among the others.

**How it is solved.**

1. Sheet links with full support and full contact are practically certain. Along these, nodes are glued into pieces, but only inside blocks of 120 voxels, so that a wrong glue stays small. Parallel links between two pieces are added up.
2. The same cost over real numbers, minimised by six rounds of reweighted least squares, gives a start.
3. From there, the best set of pieces to raise by one is found as a minimum cut, again and again, until a round gains less than 0.3% of the cost. Because the cost is convex, this leads to the global minimum over whole numbers when it runs to the end (Bioucas-Dias and Valadão, 2007). The minimum cut uses two growing search trees (Boykov and Kolmogorov, 2004).
4. Steps 1 and 3 are repeated once with the blocks moved by half a block and the first answer as start, so that no cut has to follow a block border.

## 3. How sure is a number? (`repeat`)

Every window is solved five more times from the beginning, each time with disturbed evidence: the cost of every link is multiplied by a random factor, e to the power of normal noise with a spread of 0.7. Half of the noise is the same for all links of one kind in a block of 120 voxels, because evidence is good or bad in whole regions.

Where a slip would be expensive, all answers agree. Where it costs little, some answers slip and others do not. A solution as a whole has no fixed first turn, so only differences between two nodes are compared. With the first solution of the window and the final number that makes seven answers.

- For **two nodes**, the share of answers with the same number of turns between them says how far their difference can be trusted. Constraints are made with it.
- For **one node**, the *trust* is the share of the other answers in which it keeps its number next to most of the nodes in its block of 300 voxels, times the share of its own evidence that agrees with it. It is written with the surfaces.

This is a simple form of what is known as perturb-and-MAP (Papandreou and Yuille 2011). The share of evidence against a node (`against`, below) looks like a natural measure of doubt too, but between distant points it hardly predicts mistakes: a slip can lie far from both.

## 4. One numbering for the scroll (`join`, `seams`)

**Join.** Within a window, nodes on one sheet that agree with each other are grouped into clusters, cut into blocks of 400 x 240 x 240 voxels. The unknown is now one whole number per cluster of every window. The links are those that run between two clusters, each weighed by the square of the share of answers from `repeat` that agree on it, so that windows that disagree give way where the numbers were a guess. To these comes one link of weight 12 for every node that two windows share. The same solver runs once over the whole range (until a round gains less than 0.1%). The largest connected part is the *main part*; loose crumbs are left out from here on.

**Seams.** Around every place where two windows meet, the nodes up to half a window away on both sides are solved again with the links of both windows. The outermost layer of cells on either side is held to the joined result.

For every node, the share of evidence that goes against its final number is kept (`against`).

## 5. Length along the spiral (`unroll`)

The scroll is unrolled in bands of three windows (1,200 slices). A wrong turn number cannot be laid flat without strain, and in a taller band every error strains more of the strip. Turn numbers are those of the whole scroll, so turn 40 of one band continues in turn 40 of the next.

1. Pairs of nodes on one turn, up to 27 voxels apart and in each other's tangent plane, give signed distances along the winding direction.
2. The mean length per turn is fitted as a function of the winding coordinate alone, in 180 bins per turn.
3. A smooth correction on a grid of 150 voxels (length) x 200 slices (height) is added by least squares.
4. Every second window gets its fine detail from 250 steps of conjugate gradients on its own distances. Then the windows between them do, tied to the finished lengths in the layers they share.
5. **Split layers.** Where papyrus has split, two surfaces claim one place on the strip. One continuous surface is grown out of the clusters: the cluster with the most links to what is already kept comes next, unless more than 0.6 of it competes with kept nodes. The other layer is dropped.
6. A last correction per window, varying slowly over 240 voxels, makes the lengths of shared nodes agree. Nodes that disagree by more than 3 voxels count less.

## 6. Output (`surfaces`, `constraints`)

**Surfaces.** On a lattice with one point every 20 voxels along the strip and over the height, the tangent planes of up to 16 nodes within 45 voxels are blended (Gaussian of 11 voxels; nodes more than about 5 voxels off the chosen face hardly count). Steps to a neighbour that are far too long mark a jump, and the points on both sides are left empty. The strip is cut where the median winding coordinate of a column passes a whole number, so every turn becomes one tifxyz surface per band. Its columns run from the inside out and its rows by rising z. This is the "spiral order" of the spiral fitter, which it takes for granted where `meta.json` has no `grid_orientation` (`surface_orientation.py` in villa). The fitter's own exports are turned so that the outermost turn and the top of the scroll come first. That is not done here, because for many volumes nobody has recorded where the top is. Of villa's tools, only those that read its own exports look at that field.

**Constraints.** Two kinds of VC3D point collections with relative winding numbers:

- *chains* follow steps from sheet to sheet where everything agrees: a clean single gap (span 0.55 to 1.3), support of at least 6, one turn in the solved numbers, and less than 5% of the evidence at both nodes against them. They have at least five points and are spread evenly over the volume;
- *lines* run from the inside out at 72 angles and every 40 slices, and hold the best supported node nearby on every turn. They reach further but rest on the solved numbers alone.

All seven answers of `repeat` have to agree on the number of turns between any two points of a chain or line. A chain is cut at a step on which they do not. A line is divided into groups of points that agree with each other, so a doubtful point in the middle is left out and the line goes on behind it.

**Turn numbers.** Surfaces, lines and chains count alike: turn 0 is the innermost turn that holds a fair share of the nodes (at least 0.02 of a full one) over the whole run. Lines can also pass a few stray pieces inside turn 0 or outside the last turn, for which there is no surface; their numbers are negative or too high for one. A chain begins with the number of its first point's turn and adds one per step. Turns are cut at angle zero, so where a chain passes it, its later numbers can be one off from the surfaces. The constraints are relative all the same: only differences within one chain or line are claimed.

**Identity.** Every surface, chain and line has a UUID made from the scroll, the step and its content. The same result has the same identity whenever it is written, and importing it twice is noticed.

**Quality sheet (`check`).** `report.json` counts how well a result agrees with its own evidence, for scrolls on which no turn is known: the share of links that go against the numbers, the share of nodes in two windows that got one number in both before the seams were solved again, and the share of nodes in clean steps. These numbers say where to look first. They don't say how many turn numbers are right.

## Laying turns flat (`flatten`)

On the strip, a row is a slice and a column is a length along the spiral. Papyrus is crumpled and the scroll is not quite upright, so rows and columns do not cross at right angles everywhere, and letters lean. `flatten` takes some turns over several bands and lays them out again.

1. **Bands are set on top of each other.** The last row of one band and the first row of the next are one step apart. The nearest points of the two rows say which columns belong together. This follows the sheet and not the turn number: where the numbers slip between two bands, the sheet gets a cut and does not leap to another sheet.
2. **The grid becomes triangles.** Triangles with an edge over 2.5 steps are left out, and only the largest connected piece is kept.
3. **As rigid as possible.** Points in the plane are sought so that every triangle keeps its shape and size. In turns, the best rotation of every triangle is found, and then the best places of all points for these rotations (a sparse linear system that is factorised once), for 40 rounds.
4. The result is written as one tifxyz surface with a point every 20 voxels. `meta.json` says how much it is stretched, before and after.

## Checking finished surfaces (`audit`)

Surfaces made by people or by a fit are numbered one after another. If two of them lie on one sheet, or a sheet was skipped, every number beyond is off. `audit` takes one tifxyz surface per turn, named in order, and finds the nodes within 4 voxels of each. A *place* is 40 slices high and a hundredth of a turn wide. At every place that both a surface and the next one cross, the turns between their nodes are counted. A place is left out if one of the surfaces has nodes of two turns there, as at its own seam, or if the disturbed solutions disagree about the step.

Each surface is also compared with the next but one, at places where the one in between is missing. There they should be one turn apart, if the numbers go on at another angle, or two, if the surface in between has a hole.

The answer for a pair is the most common count, if at least half of the places give it, with its share, and the median distance from one surface to the next, which needs no turn numbers. `audit.json` keeps every place with another count than one, with its position. Single places can be wrong for the same reasons as any turn number, so a pair is only worth a look when most places say the same.

## The axis (`axis`)

Needed only where no axis is published. On a slice, the density along the normals is the gradient of the depth in turns. With a guess for the signs of the normals, the depth is found by least squares; its gradient gives better signs, and so on for up to 12 rounds. The axis is where the depth is greatest.

## Known limits

- One wrong turn number shifts everything outside it, so errors add up with the number of turns between two points.
- Where the surface prediction joins two sheets or misses one over a large area, the solver follows it.
- Parts that hang on the scroll by no link are left out.
- The rolling direction is taken from the public metadata: a volume whose slices run from top to bottom and whose coordinates are not left-handed is `ACW`, and each of the two turns it round. Where one of them is missing, it has to be given. Solving a few windows both ways shows it: the right one has the lower cost. On one window of PHerc0139 that was 499,811 against 516,073.
- With more than one thread, links are found in a varying order. Where two answers cost the same, runs can then differ: on one window of PHerc0139, 0.2% of the nodes got another number with four threads than with one, at the same cost. `--threads 1` gives the same result every time.

## References

- G. Papandreou and A. Yuille, "Perturb-and-MAP random fields", ICCV 2011.
- O. Sorkine and M. Alexa, "As-rigid-as-possible surface modeling", Symposium on Geometry Processing 2007.
- L. Liu, L. Zhang, Y. Xu, C. Gotsman and S. J. Gortler, "A local/global approach to mesh parameterization", Computer Graphics Forum 27(5), 2008.
- J. M. Bioucas-Dias and G. Valadão, "Phase unwrapping via graph cuts", IEEE Transactions on Image Processing 16(3), 2007.
- Y. Boykov and V. Kolmogorov, "An experimental comparison of min-cut/max-flow algorithms for energy minimization in vision", IEEE Transactions on Pattern Analysis and Machine Intelligence 26(9), 2004.
