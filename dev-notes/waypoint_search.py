"""Does a free arc-1 target help peg_new / apollo? (2026-10-30)

The coast-architecture swarm cannot steer a closed-loop law's first Stage-2 burn anywhere but the
final orbit (arc-1 targeting gap), and the refinement recipe cannot touch them: the law, not the
durations, fixes the insertion state. reference_track_solver already flies the law to an
intermediate waypoint and lets it end both burns on its own t_go. This script takes that solver
as it is and replaces the reference's waypoint (h, v, gamma at arc-1 end), the kick gamma_p and,
for apollo, the arc-1 cutoff instant by free parameters, then searches them with Nelder-Mead
from the reference's own values. No solver code is changed: reference_state_at is replaced for
the length of the run.

Usage: waypoint_search.py <peg_new|apollo> <out.json> [max_nfev]
Environment: the Chapter 6 law rows (no Stage-2 drag, vacuum thrust), the c2000 launch-site
reference of the 2026-10-07 set as the starting plan.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

SRC = Path("C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src")
sys.path.insert(0, str(SRC))
import run_results_matrix as rm
from Auxiliary import constants as c
from Input_File import simulation_parameters as sp

LAW = sys.argv[1]
OUT = Path(sys.argv[2])
MAX_NFEV = int(sys.argv[3]) if len(sys.argv) > 3 else 400
CASE = "show_ref_track" if LAW == "peg_new" else "show_ref_track_apollo"
case = next(k for k in rm.build_matrix() if k["name"] == CASE)
rm._apply(sp, rm.BASELINE)
rm._apply(sp, case["overrides"])
sp.EVENTS_PRINT = False
sp.INTERRUPTS_PRINT = False
# A COPY of the cache, so a key mismatch (which would rebuild for ~1 h) cannot overwrite the set's file.
sp.PMP_REFERENCE_CACHE = sys.argv[4] if len(sys.argv) > 4 else str(
    SRC / "Output/results_matrix_chapter6_s2aero_20261029/_reference/"
    "pmp_reference_launchsite_750x1500_c2000_20261007.npz")
sp.PSO_UB = [1, 1, 1, 2000, 100, 100, 1.57]    # the matrix's --set for these cases (part of the cache key)
import Simulation.segment_reference as _segref
import numpy as _np
with _np.load(sp.PMP_REFERENCE_CACHE, allow_pickle=False) as _z:
    _stored = str(_z["key"]) if "key" in _z.files else None
_now = _segref._reference_input_key()
print("cache key matches:", _stored == str(_now), "(stored %s, now %s)" % (str(_stored)[:12], str(_now)[:12]), flush=True)
if _stored is not None and _stored != str(_now):
    sys.exit("reference cache key mismatch: would rebuild the reference")
sp.REFERENCE_TRACK_COAST_MODE = "target_altitude"
import Simulation.reference_track_solver as rts
import Simulation.pso_coast_solver as pcs
from Auxiliary import rocket_specs as r

plan0 = rts.load_plan(verbose=False)
T_REF_ARC1 = plan0["arc1"]
WP0 = rts.reference_state_at(plan0, 0.0 + 0.0) if False else None
_orig_state_at = rts.reference_state_at
R_T = c.R_EARTH + sp.TARGET_ORBITAL_ALTITUDE
V_T = pcs._v_circular_rotating(R_T)


def fly(p, verbose=False):
    """p = [alt_km, v_km_s, gamma_deg, gamma_p_rad(offset), (arc1_s offset)] -> metrics dict."""
    plan = dict(plan0)
    plan["gamma_p"] = float(p[3])
    if LAW == "apollo":
        plan["arc1"] = float(p[4])
    wp = np.array([0.0, c.R_EARTH + p[0] * 1000.0, p[1] * 1000.0, np.deg2rad(p[2]), 0.0])
    rts.reference_state_at = lambda plan_, t, tol=1e-6: wp.copy()
    try:
        out = rts.run_reference_track(plan=plan, verbose=False, waypoint=True,
                                      coast_mode="target_altitude", check_stage1_state=False)
    except Exception as e:                                  # noqa: BLE001
        return {"ok": False, "err": repr(e)}
    finally:
        rts.reference_state_at = _orig_state_at
    res = out[5]
    info = rts.LAST_REFERENCE_TRACK
    if res["crashed"]:
        return {"ok": False, "err": "crashed in " + str(info["crashed_in"])}
    y = res["state_final"]
    sched = info["realised_schedule"]
    prop = float(r.M_PROP_2 * (1.0 - sched[1] / 100.0))
    return {"ok": True, "prop": prop, "dalt": float(y[1] - R_T), "dv": float(y[2] - V_T),
            "dgamma": float(np.rad2deg(y[3])), "coast": float(sched[0]), "arc1": float(info["t_arc1_end"] - info["t_ignition"]),
            "arc3": float(info["t_arc3_end"] - info["t_arc3_start"])}


def cost(p):
    m = fly(p)
    if not m["ok"]:
        return 1e6
    # kg-equivalents: 1 m altitude ~ 0.05 kg is too soft; hold the orbit to 10 m / 0.1 m/s / 0.001 deg
    pen = 50.0 * abs(m["dalt"]) / 100.0 + 50.0 * abs(m["dv"]) / 1.0 + 50.0 * abs(m["dgamma"]) / 0.01
    return -m["prop"] + pen


wp_ref = _orig_state_at(plan0, plan0["time"][0] + 0.0) if False else None
# the reference waypoint: its own arc-1 end, found as the plan's solver does
import Simulation.rocket_ascent as ra          # noqa: E402
t2_start, t_meco, t_ign, y_ign, *_ = rts.fly_stage1(plan0["gamma_p"])
wp = _orig_state_at(plan0, t_ign + plan0["arc1"])
p0 = [(wp[1] - c.R_EARTH) / 1000.0, wp[2] / 1000.0, float(np.rad2deg(wp[3])), plan0["gamma_p"]]
if LAW == "apollo":
    p0.append(plan0["arc1"])
p0 = np.array(p0, dtype=float)
m0 = fly(p0)
print("reference waypoint", p0.tolist())
print("tracking the reference as is:", m0, flush=True)

scale = np.array([5.0, 0.05, 0.5, 0.002] + ([5.0] if LAW == "apollo" else []))
t0 = time.perf_counter()
best = {"p": p0, "cost": cost(p0)}
nfev = [0]


def wrapped(z):
    nfev[0] += 1
    p = p0 + z * scale
    v = cost(p)
    if v < best["cost"]:
        best.update(p=p.copy(), cost=v)
        print("  nfev %d  prop %.1f cost %.1f  p=%s" % (nfev[0], -v, v, np.round(p, 5).tolist()),
              flush=True)
    return v


for restart in range(3):
    z0 = np.zeros_like(p0) if restart == 0 else (best["p"] - p0) / scale
    sol = minimize(wrapped, z0, method="Nelder-Mead",
                   options=dict(maxfev=MAX_NFEV, xatol=1e-4, fatol=1e-3,
                                initial_simplex=np.vstack([z0] + [z0 + np.eye(len(z0))[i] * (1.0 / (restart + 1))
                                                                 for i in range(len(z0))])))
mf = fly(best["p"])
out = {"law": LAW, "p0": p0.tolist(), "ref_flight": m0, "p_best": best["p"].tolist(), "best_flight": mf,
       "nfev": nfev[0], "wall_s": round(time.perf_counter() - t0, 1)}
print(json.dumps(out, indent=1))
OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
