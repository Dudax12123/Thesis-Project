"""Every number the abstract's §4 quotes from the reference and gravity-turn rows, read from a
results set. Run from Tese/src with PYTHONPATH=.:  numbers.py <set root>"""
import json
import sys

import numpy as np

from Plots.results_figures import _data
from Plots.results_figures import sec63_peg as sec63
from Plots.results_figures import _panels as pn

ROOT = sys.argv[1]
names = ["pmp_baseline", "pmp_vacuum", "pmp_norot", "gt_baseline", "gt_apogee", "gt_norot",
         "gt_sea_level_engine", "peg_baseline", "peg_direct", "show_seg_opt_alt", "show_seg_fixed_alt",
         "show_bilinear_tangent", "show_cpr", "show_linear_tangent", "show_exp_shooting", "show_apollo"]
C = {n: _data.load(n, root=ROOT) for n in names}
out = {}
for n, k in C.items():
    r = k.row
    spans = k.coast_intervals()
    i_m = int(np.searchsorted(k.time, k.t_meco))
    co = spans[0] if spans else None
    d = dict(prop_t=r["prop_remaining_kg"] / 1e3, h_meco=float(k.alt_km[i_m]), g_meco=float(k.gamma_deg[i_m]),
             grav=r["dv_gravity"], steer=r["dv_steering"], drag=r["dv_drag"], dv_ideal=r["dv_ideal"],
             q_peak_kpa=float(np.max(k.q) / 1e3), t_q=float(k.time[int(np.argmax(k.q))]),
             orbit=(r["apoapsis_km"], r["periapsis_km"]))
    if co:
        sel = (k.time >= co[0]) & (k.time <= co[1])
        d.update(coast=co[1] - co[0], coast_start_alt=float(k.alt_km[sel][0]),
                 coast_min_alt=float(k.alt_km[sel].min()))
        last = [t for t in k.coast_intervals()]
        d["last_burn"] = (k.t_seco - co[1]) if k.t_seco else None
        d["burn1_end_alt"] = float(k.alt_km[sel][0])
    out[n] = d
ref = C["pmp_baseline"]
b0, b1 = [b for b in pn.burn_intervals(ref, stage2_only=True) if b[1] - b[0] >= sec63.MIN_FIT_S][0]
_, _, rms = sec63._tangent_fit(ref, b0, b1)
out["tangent_rms_deg"] = rms
print(json.dumps(out, indent=1, default=float))
