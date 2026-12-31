"""Every number the method depends on, with what it means and where it comes from.

Lengths are in voxels of the surface prediction. "Tuned" means chosen by comparing results on a few
windows of PHercParis4 with its public winding labels and hand-checked surface patches. The rest are
tolerances and limits set by hand. The numbers of the compiled part are in src/cpp/settings.hpp.
"""
from uuid import UUID

import numpy as np

# ---- windows -----------------------------------------------------------------------------------
WINDOW = 400                # slices per window
CELL = 20                   # edge of a cell; two windows share one layer of cells
WINDOW_MARGIN = 64          # slices read above and below a window, for links that leave it
MIN_WINDOW_NODES = 50       # a window with fewer nodes is left empty
AXIS_SPIKE = 400            # voxels beside its neighbours from which a point of a published axis is
                            # taken for a mistake. Good ones are up to 343 in the scrolls so far
SAME_AXIS = 0.01            # voxels by which two axes may differ and still count as one

# ---- reading nodes and links -------------------------------------------------------------------
MIN_NODE_AREA = 0.2         # share of a cell's cross-section that a sheet has to cover
MIN_CONTACT = 0.6           # share of the way between two nodes that needs surface for a sheet link
RADIUS_PULL = 0.02          # weight of the direction away from the axis when normals are turned out
FIRST_USUAL_GAP = 1.3       # first guess for the density integral of one gap, in turns
GAP_ROUNDS = 3              # rounds in which that value is measured again
GAP_MIN_SUPPORT = 6         # only steps with this much support are used to measure it
ORIENT_SWEEPS_DRAFT = 10    # sweeps over the normals while the gap is being measured
ORIENT_SWEEPS = 200         # sweeps in the last round

# ---- cost of going against a link (tuned) ------------------------------------------------------
SHEET_COST = 3.0            # cost of a "same sheet" link with the best support, before the table
SHEET_COST_BY_SUPPORT = np.array([0.05, 0.1, 0.25, 0.5, 0.8, 1.0, 1.2])     # support -4, -3 ... 2
STEP_COST = 5.0             # the same for a "next sheet" link
STEP_SUPPORT_EDGES = [-3, 0, 1, 3, 6, 10, 14]
STEP_COST_BY_SUPPORT = np.array([0.0, 0.0, 0.0, 0.0, 0.05, 0.4, 1.0, 1.4])  # between those edges
STEP_COST_BY_TURNS = np.array([0.0, 1.0, 0.6, 0.4])     # by turns in the gap, from 0
MAX_STEP_TURNS = 3
SPAN_TOLERANCE = 0.2        # a gap this close to a whole number of turns keeps its full cost
SPAN_SPREAD = 0.25          # ... and loses it from there on like a bell curve of this width
FULL_SPAN = 0.15            # below this gap (two faces of one sheet) the cost fades to zero

# ---- solving a window --------------------------------------------------------------------------
PIECE_BLOCK = 120           # nodes are first glued into pieces inside blocks of this size
PIECE_MIN_SUPPORT = 2       # ... along sheet links with full support
PIECE_MIN_CONTACT = 0.999   # ... and surface all the way
SOLVE_ROUNDS = 60           # upper limit on the minimum cuts per solve
ENOUGH_WINDOW = 0.003       # a round that gains less than this share of the cost is the last
ENOUGH_JOIN = 0.001         # the same when whole windows are joined
SMOOTH_ROUNDS = 6           # rounds of reweighted least squares that give the starting numbers
SMOOTH_STEPS = 60           # conjugate-gradient steps in each
SMOOTH_FLOOR = 0.1          # errors below this count as this when links are reweighted
CLUSTER_BLOCK = (400, 240, 240)     # nodes that agree move as one in blocks of this size
LEAST_SURENESS = 0.05       # a link between clusters keeps this share of its cost at least
SHARED_NODE_COST = 12.0     # cost per turn when a node in two windows gets two different numbers

# ---- how sure is a number? ----------------------------------------------------------------------
REPEATS = 5                 # times every window is solved again with disturbed evidence
NOISE_SPREAD = 0.7          # a cost is multiplied by e to the power of noise of this spread ...
NOISE_BLOCK = 120           # ... half of it shared by the links of one kind in a block of this size
TRUST_BLOCK = 300           # a number is compared with those of the nodes in a block of this size
MIN_AGREE = 1.0             # share of all solutions that has to agree on each step of a chain

# ---- length along the spiral -------------------------------------------------------------------
BAND = 3                    # windows unrolled together. In a taller band wrong turn numbers strain
                            # more of the strip: with the full height of PHercParis4 fewer points of
                            # the hand-checked patches end up on the surface
MIN_TURN_SHARE = 0.02       # turns with fewer nodes than this share of a full turn are left out
MIN_LENGTH_NODES = 1000     # windows with fewer usable nodes get no length
LENGTH_REACH = 27.0         # longest link used to measure length
LENGTH_OFFSET = 3.5         # allowed offset from the tangent plane ...
LENGTH_OFFSET_SLOPE = 0.15  # ... plus this much per voxel of the link
LENGTH_MAX_TURN = 0.3       # largest difference in turns across such a link
BINS_PER_TURN = 180         # resolution of the mean length of a turn
BIN_SMOOTHING = 31          # bins averaged
MIN_TURN_LENGTH = 5.0       # shorter turns are taken as noise and filled in from their neighbours
GRID_ALONG = 150            # spacing of the smooth correction along the spiral
GRID_UP = 200               # ... and over the height
STIFF_ALONG = 0.05          # how strongly neighbouring corrections are held together
STIFF_UP = 0.5              # ... along the spiral, and over the height
COARSE_STEP = 16            # unknowns per unknown of the coarse level that speeds up the solve
MAX_CORRECTION = 60.0       # links that are off by more than this are not used for the correction
RELAX_SWEEPS = 250          # conjugate-gradient steps for the fine detail of a window
TIE_WEIGHT = 10.0           # how firmly a node keeps the length it got in the neighbouring window
TIE_MIN_NODES = 100         # fewer shared nodes than this do not tie two windows
TIE_BIN = 200.0             # width of the bins in which two windows are compared
SAME_NODE_TURN = 0.1        # a shared node counts only if both windows agree on its turn to this
SPLIT_REACH = 15.0          # two nodes this close on the strip compete for one place ...
SPLIT_GAP = 4.5             # ... if they are further apart than this across the sheet
SPLIT_MAX_CLASH = 0.6       # a piece is dropped when this share of it competes with kept pieces
SPLIT_VOTE = 3.0            # weight of what the neighbouring window kept or dropped
ALIGN_BIN = 240             # spacing of the last correction between windows, along the spiral
ALIGN_ROUNDS = 8            # rounds in which shared nodes that disagree are given less weight
ALIGN_STEPS = 150           # conjugate-gradient steps in each
ALIGN_TOLERANCE = 3.0       # disagreement from which a shared node loses weight
ALIGN_STIFF_ALONG = 4.0     # how strongly the correction resists change along the spiral
ALIGN_STIFF_UP = 1.0        # ... and between the lower and the upper end of a window

# ---- unrolled surface --------------------------------------------------------------------------
SURFACE_STEP = 20           # voxels between two points of an exported surface
SURFACE_TILE = 6000         # length of strip worked on at a time
SURFACE_MARGIN = 60         # nodes taken from beyond the end of a tile
SURFACE_NEIGHBOURS = 16     # nodes blended into one point
SURFACE_SIGMA = 11.0        # width of the blend
SURFACE_REACH = 45.0        # a point further from every node than this stays empty
SURFACE_OFFSET = 5.0        # nodes further than this off the chosen face hardly count
SURFACE_SPLIT = 25.0        # split layers deeper than this are not taken for the inner face
JUMP = 1.6                  # a step this many times too long is a jump to another surface
JUMP_UP = 1.4               # extra allowance over the height, where the grid may be stretched
MIN_SURFACE_POINTS = 200    # a turn with fewer points is not written

# ---- winding constraints -----------------------------------------------------------------------
CHAIN_SPAN = (0.55, 1.3)    # a step of a chain has to be a clean single gap ...
CHAIN_MIN_SUPPORT = 6       # ... with this much support ...
CHAIN_MAX_AGAINST = 0.05    # ... between nodes with less evidence against them than this
CHAIN_MIN_LENGTH = 5        # nodes
CHAINS_PER_WINDOW = 4000    # spread evenly over the volume
CHAINS_TO_SPREAD = 10       # a window with fewer chains keeps them all
LINE_ANGLES = 72            # long lines per turn of the angle
LINE_HEIGHT = 40            # slices between two sets of lines
LINE_SLAB = 12              # a line takes nodes this many slices above and below
LINE_REACH = 14.0           # ... and this far to its side
LINE_AGAINST_COST = 20.0    # voxels of distance that full evidence against a node is worth
LINE_MIN_LENGTH = 8         # nodes

# The winding store: rays as in the challenge's own one
RAY_SPACING = 60.0          # voxels between the starts of two rays
RAY_LENGTH = 192.0          # voxels from the start of a ray to its ends
RAY_REACH = 14.0             # voxels from a ray to a node that stands for a crossing
RAY_MIN_FACING = 0.7        # cosine between a ray and the normal of a sheet that it crosses
RAY_MIN_OUTWARDS = 0.3      # cosine between a ray and the direction away from the axis

# ---- settings of the spiral fitter that go with the constraints --------------------------------
# With its own defaults the fitter thins the constraints out and hardly weighs them. Weight and
# number were chosen on one slab of PHercParis4 (slices 8600 to 9000). docs/spiral_fit.md says what
# each one does. The fitter scales its counts with the height of a fit: 2375 for FIT_SLICES slices
# are 100 for 400.
FIT_SLICES = 9500
FIT_SETTINGS = {
    "loss_weight_unattached_pcl_radius": 20.0,
    "loss_weight_unattached_pcl_dt": 0.0,
    "sample_count_unattached_pcls_per_step": 2375,
    "pcl_unattached_pcl_min_point_spacing": 0.0,
    "track_exclusion_radius": 0.0,
}

# With the store: the fitter counts its loss for a store in turns and that of tracks in voxels, so at
# its default weight of 12 a store hardly pulls beside them. 150 counted about as well as 600 in full
# fits on PHercParis4 by the author of PatchTies, with fewer jumps. Our own short fits used 600. The
# confidence of 0 keeps the pairs that a shell with few points drops, like the published one of
# PHercParis4.
STORE_SETTINGS = {
    "dense_spacing_mode": "winding_model",
    "shell_min_confidence": 0.0,
    "loss_weight_dense_spacing": 150.0,
    "loss_weight_shell_outer": 0.0,     # turncount's shell says where the store ends, no more
}

# ---- numbered patches for the spiral fitter -----------------------------------------------------
PATCH_SIZE = 24             # cells along each edge of a tile, about 4.6 mm
PATCH_TRUST = 0.95          # points with less trust are left out, as in `surely_numbered`
PATCH_MIN_CELLS = 40        # smaller tiles are left out
PATCH_POINTS = 24           # points of a tile that carry its number
PATCH_SEAM = 0.1            # turns that they keep from angle zero

# ---- checking finished surfaces ----------------------------------------------------------------
AUDIT_SLICES = 40           # a place is this many slices high ...
AUDIT_SECTORS = 100         # ... and one of this many sectors of a turn wide
AUDIT_FILL = 4              # points put between two points of a surface's grid, in each direction
AUDIT_NEAR = 4.0            # a node this close to a surface lies on it
AUDIT_MIN_PLACES = 20       # with fewer places two surfaces are not judged
AUDIT_MAJORITY = 0.5        # a verdict needs this share of the places

# ---- identity ----------------------------------------------------------------------------------
# Constraints and surfaces get a UUID made from this one and their content, so that the same result
# has the same identity whenever it is written. (It is uuid5(NAMESPACE_DNS, "turncount").)
UUID_NAMESPACE = UUID("87034578-0d9a-5dc3-8761-a4988cdd9421")
