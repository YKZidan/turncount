// The numbers the compiled part depends on, in one place. SPDX-License-Identifier: MIT
//
// All lengths are in voxels of the surface prediction. The weights of the links are not here but in
// settings.py, because the solver takes them as input.
#pragma once

namespace turncount::settings {

// ---- nodes: pieces of sheet found inside one cubic cell --------------------------------------
constexpr int MIN_VOXELS_DIVISOR = 4;     // a cell needs cell * cell / 4 surface voxels to be used
constexpr float COUNT_FLOOR = 0.12f;      // share of the cross-section below which a layer is empty
constexpr float SPLIT_BELOW = 0.5f;       // a run of layers may be cut below half of its top
constexpr float SPLIT_RISE = 2.0f;        // ... and later rises to more than twice that low point

// ---- "same sheet" links ----------------------------------------------------------------------
constexpr float SHEET_REACH = 1.8f;       // longest link, in cells
constexpr float SHEET_MIN_COSINE = 0.7f;  // smallest |cosine| between the two normals
constexpr float SHEET_OFFSET = 2.0f;      // allowed mean offset from the two tangent planes ...
constexpr float SHEET_OFFSET_SLOPE = 0.12f;       // ... plus this much per voxel of length
constexpr float SHEET_ONE_OFFSET = 3.0f;          // allowed offset from the first tangent plane ...
constexpr float SHEET_ONE_OFFSET_SLOPE = 0.35f;   // ... plus this much per voxel of length
constexpr float SHEET_TOLERANCE = 1.0f;   // surface this close to the way counts as contact

// ---- "next sheet" links: a walk along the normal ---------------------------------------------
constexpr float WALK_STEP = 0.5f;         // length of one step
constexpr int WALK_NORMAL_EVERY = 4;      // steps between two looks at the direction field
constexpr float WALK_TURN_COSINE = 0.5f;  // ignore a field normal that turns away further than this
constexpr int WALK_CLEAR_STEPS = 3;       // steps without surface that end a sheet
constexpr float WALK_CLEAR_LENGTH = 1.5f; // the length of those steps
constexpr float WALK_MAX_SHEET = 14.0f;   // a sheet thicker than this is cut short
constexpr float WALK_MAX_LENGTH = 160.0f; // longest walk
constexpr float WALK_MIN_DENSITY = 0.01f; // keeps the length limit finite where the density is tiny
constexpr float WALK_MAX_UNITS = 3.0f;    // stop after three usual gaps
constexpr float LAND_OFFSET = 1.5f;       // allowed offset between the landing point and a node ...
constexpr float LAND_OFFSET_SLOPE = 0.12f;        // ... plus this much per voxel along the sheet
constexpr float LAND_REACH = 0.9f;        // farthest node along the sheet, in cells
constexpr float LAND_OFFSET_COST = 3.0f;  // one voxel off the sheet counts like three along it
constexpr float DOUBLE_GAP = 2.3f;        // a gap this wide, in usual gaps, hides a lost sheet
constexpr float STEP_SPREAD = 0.35f;      // spread of log(gap / unit) around a clean step
constexpr float DOUBLE_GAP_SCORE = 0.4f;  // a double gap is trusted less

// ---- which way is out --------------------------------------------------------------------------
constexpr float STEP_VOTE = 0.5f;         // a step says less about the direction than a sheet link

}  // namespace turncount::settings
