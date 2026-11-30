"""Re-fly one pso_coast case's archived decision vector with Stage-2 drag + pressure thrust
off and on (durations fixed by x), and print the insertion-state change.
    measure_s2drag.py <case> <results set>
"""
import json
import sys
from pathlib import Path

import numpy as np

SRC = Path("C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src")
sys.path.insert(0, str(SRC))
import run_results_matrix as rm
from Auxiliary import constants as c
from Input_File import simulation_parameters as sp

CASE, SET = sys.argv[1], Path(sys.argv[2])
case = next(k for k in rm.build_matrix() if k["name"] == CASE)
rm._apply(sp, rm.BASELINE)
rm._apply(sp, case["overrides"])
sp.EVENTS_PRINT = False
sp.INTERRUPTS_PRINT = False
import Simulation.pso_coast_solver as pcs

with np.load(SET / CASE / (CASE + ".npz"), allow_pickle=True) as z:
    x = [float(v) for v in z["decision_vector"]]
out = {}
for on in (False, True):
    sp.STAGE2_DRAG = on
    sp.THRUST_2_MODE = "pressure" if on else "vacuum"
    dtc, dtr, cs, gp, ex = pcs._unpack_coast_x(x)
    res = pcs.run_pso_coast_trajectory(dtc, dtr, cs, gp, **ex)
    s = res["state_final"]
    out[on] = dict(alt_km=(s[1] - c.R_EARTH) / 1e3, v=s[2], fpa_deg=float(np.rad2deg(s[3])))
d = {k: out[True][k] - out[False][k] for k in out[True]}
print(json.dumps(dict(case=CASE, off=out[False], on=out[True], delta=d)))
