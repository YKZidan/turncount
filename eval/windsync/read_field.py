"""Read a windsync field at the label points, with windsync's own functions.

Runs in windsync's environment.

    python read_field.py winding_field.npz umbilicus.json relative_windings.json theirs.npz
"""
import json
import sys

import numpy as np
from vesuvius_windsync.field import WindingField
from vesuvius_windsync.io import load_umbilicus

field, axis = WindingField.load(sys.argv[1]), load_umbilicus(sys.argv[2])
with open(sys.argv[3], encoding="utf-8") as file:
    groups = json.load(file)["collections"].values()
rows = [(number, *point["p"][::-1], point["wind_a"])
        for number, group in enumerate(groups) for point in group["points"].values()]
table = np.array(rows, float)
_, smooth, angle = field.evaluate(table[:, 1:4], axis)
residual, _ = field.evaluate_defect(table[:, 1:4])
np.savez(sys.argv[4], group=table[:, 0], place=table[:, 1:4], turn=table[:, 4], smooth=smooth,
         angle=angle, residual=residual, sense=field.s_theta)
print(f"{len(table)} points, {np.isfinite(smooth).sum()} inside the field")
