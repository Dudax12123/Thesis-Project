"""The references' refinement (dev-notes/pmp_swarm_polish.py) applied to a pso_coast law case.

Copy of ea-review-r33/scripts/refine_law_s2aero.py (2026-10-30) that carries the law's extra
decision variables (cpr theta_dot; tangent theta0/thetaf/eta; exp_shooting a, b) unchanged from the
start archive, so every pso_coast law can be refined, not only gravity_turn / peg_new / apollo.

Same recipe, same settings, with the costates removed:
  * at fixed gamma_p, Levenberg-Marquardt (least_squares 'lm', central differences h = 0.01 s)
    on the square system alt, vel, fpa = target, in u = [D1, Dc, D3] (first burn, coast, last
    burn, seconds). The PMP adds the costate angles a, b and their two duration-stationarity
    conditions; a law has no costates, so its durations are fixed by the orbit alone.
    Residuals scaled and judged exactly as there (RES_SCALE, TOL_PHYS: 1 m, 1 cm/s, 1e-4 deg).
  * if the coast leaves its bound it is pinned there. The PMP then drops H_coast_end and
    keeps going; a law has no condition to drop, so the kick is solved for in the coast's
    place, and that point ends the sweep.
  * continuation in gamma_p both ways (step 0.0005 rad, span 0.02), warm-started, keeping the
    best converged point; stops: solve failed, 50 kg past the best, gamma_p bound, span, coast
    bound. Then the half-step pass (0.00025 rad) from the best.
Copied 2026-10-07 from session 8d81b701's scratchpad: runs the frozen worktree's code, starts from
<start_root>/<case>/<case>.npz, and archives the start and the best point under <out>.
Usage: refine_law_recipe.py <case> <coast_ub> <start_root> <out>
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

SRC = Path("C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src")   # live repo (Stage-2 aero A/B)
sys.path.insert(0, str(SRC))
import run_results_matrix as rm
from Auxiliary import constants as c
from Auxiliary import rocket_specs as rs
from Input_File import simulation_parameters as sp

CASE, COAST_UB, START_ROOT, OUT = sys.argv[1], float(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
OUT.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT / (CASE + "_recipe.json")
case = next(k for k in rm.build_matrix() if k["name"] == CASE)
rm._apply(sp, rm.BASELINE)
rm._apply(sp, case["overrides"])
rm._apply(sp, rm.budget_overrides(250, 1000))
sp.EVENTS_PRINT = False
sp.INTERRUPTS_PRINT = False
sp.PSO_COAST_UB = [COAST_UB] + list(sp.PSO_COAST_UB[1:])
import os
sp.STAGE2_DRAG = os.environ.get("S2_DRAG", "0") == "1"
sp.THRUST_2_MODE = os.environ.get("S2_THRUST", "vacuum")
print("STAGE2_DRAG", sp.STAGE2_DRAG, "THRUST_2_MODE", sp.THRUST_2_MODE, "coast UB", COAST_UB, flush=True)
import Simulation.pso_coast_solver as pcs

T_MAX = pcs._T_MAX_2
M_PROP_2 = float(rs.M_PROP_2)
R_T = c.R_EARTH + sp.TARGET_ORBITAL_ALTITUDE
V_T = pcs._v_circular_rotating(R_T)
DC_LB, DC_UB = float(sp.PSO_COAST_LB[0]), float(sp.PSO_COAST_UB[0])
GP_LB, GP_UB = float(sp.PSO_COAST_LB[3]), float(sp.PSO_COAST_UB[3])
RES_SCALE = np.array([1000.0, 10.0, 0.1])     # pmp_swarm_polish's, orbit rows
TOL_PHYS = np.array([1.0, 0.01, 1e-4])        # 1 m, 1 cm/s, 1e-4 deg
H = 1e-2                                      # s, its finite-difference step
NFEV = [0]


EXTRAS = []      # x[4:] of the start point, held fixed


def fly(x):
    """run_pso_coast_trajectory with the law's extras passed by keyword (positional order is
    cpr_theta_dot, exp_a, exp_b, tan_theta0, ... and does not follow the decision vector)."""
    dtc, dtr, cs, gp, extras = pcs._unpack_coast_x(x)
    return pcs.run_pso_coast_trajectory(
        dtc, dtr, cs, gp, cpr_theta_dot=extras.get("cpr_theta_dot"),
        exp_a=extras.get("exp_a"), exp_b=extras.get("exp_b"),
        tan_theta0=extras.get("tan_theta0"), tan_thetaf=extras.get("tan_thetaf"),
        tan_eta=extras.get("tan_eta"))


def x_from(u, gp):
    d1, dc, d3 = u
    T = d1 + d3
    return [dc, 100.0 * T / T_MAX, 100.0 * d1 / T, gp] + list(EXTRAS)


def u_from_x(x):
    T = x[1] / 100.0 * T_MAX
    d1 = x[2] / 100.0 * T
    return np.array([d1, x[0], T - d1]), float(x[3])


def prop_left(u):
    return M_PROP_2 * (1.0 - (u[0] + u[2]) / T_MAX)


def raw_residual(u, gp):
    NFEV[0] += 1
    if u[0] <= 0.01 or u[2] <= 0.01 or u[1] < 0.0 or not (GP_LB <= gp <= GP_UB):
        return None
    try:
        res = fly(x_from(u, gp))
    except Exception:
        return None
    if res["crashed"] or res["state_final"] is None:
        return None
    s = res["state_final"]
    return np.array([s[1] - R_T, s[2] - V_T, np.rad2deg(s[3])])


def lm(f, n, max_nfev):
    def jac(z):
        J = np.zeros((3, n))
        for j in range(n):
            e = np.zeros(n)
            e[j] = H
            J[:, j] = (f(z + e) - f(z - e)) / (2 * H)
        return J
    return least_squares(f, np.zeros(n), jac=jac, method="lm", xtol=1e-12, ftol=1e-12,
                         max_nfev=max_nfev)


def solve(u0, gp, max_nfev=400):
    """(u, gp, converged, coast_free). Free coast: unknowns D1, Dc, D3 at fixed gp. Coast
    beyond a bound: pinned there, unknowns D1, D3 and gp."""
    base = np.array(u0, dtype=float)

    def f_free(z):
        r = raw_residual(base + z, gp)
        return np.full(3, 1e3) if r is None else r / RES_SCALE
    sol = lm(f_free, 3, max_nfev)
    u = base + sol.x
    if DC_LB <= u[1] <= DC_UB:
        r = raw_residual(u, gp)
        return u, gp, r is not None and bool(np.all(np.abs(r) <= TOL_PHYS)), True
    # pinned: the kick takes the coast's place (scaled so H = 0.01 s ~ 1e-5 rad)
    base = np.array(u0, dtype=float)
    base[1] = min(max(u[1], DC_LB), DC_UB)
    GS = 1e-3

    def f_pinned(z):
        uu = base.copy()
        uu[[0, 2]] += z[:2]
        r = raw_residual(uu, gp + GS * z[2])
        return np.full(3, 1e3) if r is None else r / RES_SCALE
    sol = lm(f_pinned, 3, max_nfev)
    u = base.copy()
    u[[0, 2]] += sol.x[:2]
    gpp = gp + GS * sol.x[2]
    r = raw_residual(u, gpp)
    return u, gpp, r is not None and bool(np.all(np.abs(r) <= TOL_PHYS)), False


def polish(u0, gp0, step, span=0.02):
    u, gp, ok, cf = solve(u0, gp0)
    assert ok, "fixed-gamma_p solve did not converge"
    best = {"prop": prop_left(u), "gp": gp, "u": u.copy(), "cf": cf}
    stopped = {}
    if not cf:
        return best, {"-": "coast bound", "+": "coast bound"}
    for direction in (-1.0, +1.0):
        uu, g = u.copy(), gp
        stopped[direction] = "span"
        for _ in range(int(round(span / step))):
            g = g + direction * step
            if not (GP_LB <= g <= GP_UB):
                stopped[direction] = "gamma_p bound"
                break
            un, gn, okn, cfn = solve(uu, g, max_nfev=200)
            print("    gamma_p %.7f (kick %.4f deg): %s | prop %.1f kg | coast %.1f s | D3 %.3f s%s"
                  % (gn, np.rad2deg(np.pi / 2 - gn), "ok" if okn else "FAILED", prop_left(un),
                     un[1], un[2], "" if cfn else " (pinned)"), flush=True)
            if not okn:
                stopped[direction] = "solve failed"
                break
            uu = un
            if prop_left(un) > best["prop"]:
                best = {"prop": prop_left(un), "gp": gn, "u": un.copy(), "cf": cfn}
            elif prop_left(un) < best["prop"] - 50.0:
                stopped[direction] = "past the optimum"
                break
            if not cfn:
                stopped[direction] = "coast bound"
                break
    return best, stopped


t0 = time.perf_counter()
x0 = np.asarray(np.load(START_ROOT / CASE / (CASE + ".npz"))["decision_vector"],
                dtype=float)
EXTRAS[:] = [float(v) for v in x0[4:]]
u0, gp0 = u_from_x(x0)
out = {"case": CASE, "coast_ub": COAST_UB, "x0": x0.tolist(), "prop_start": prop_left(u0)}
for label, step in (("first pass", 0.0005), ("half-step pass", 0.00025)):
    print("=== %s, step %.5f rad" % (label, step), flush=True)
    best, stopped = polish(u0, gp0, step)
    u0, gp0 = best["u"], best["gp"]
    x = x_from(best["u"], best["gp"])
    J = pcs.compute_coast_objective(fly(x))
    out[label] = {"prop_kg": best["prop"], "J": J, "x": [float(v) for v in x],
                  "kick_deg": float(np.rad2deg(np.pi / 2 - best["gp"])), "coast_s": float(x[0]),
                  "last_burn_s": float(best["u"][2]), "coast_free": bool(best["cf"]),
                  "stopped": {str(k): v for k, v in stopped.items()}}
    print("  best: %.1f kg, J' %.9f, kick %.4f deg, coast %.1f s (%s), last burn %.2f s; stopped %s"
          % (best["prop"], J, out[label]["kick_deg"], x[0],
             "free" if best["cf"] else "pinned", best["u"][2], stopped), flush=True)
out["flights"] = NFEV[0]
out["wall_s"] = round(time.perf_counter() - t0, 1)
print("flights %d, wall %.1f s" % (NFEV[0], out["wall_s"]))
OUT_JSON.write_text(json.dumps(out, indent=1), encoding="utf-8")

from Archive import store  # noqa: E402
row0 = json.loads((START_ROOT / CASE / (CASE + ".json")).read_text(encoding="utf-8"))
case_meta = case
for tag, x, note in (("start", x0, "archived swarm point re-flown"),
                     ("refined", np.asarray(out["half-step pass"]["x"]), "references' recipe from the swarm point")):
    name = "%s_%s" % (CASE, tag)
    J_fit = pcs.compute_coast_objective(fly([float(v) for v in x]))
    time_a, data, thrust, alpha, _ti, result, _a, _b = pcs.run_pso_coast_full(
        [float(v) for v in x], verbose=False)
    store.save_run(sp, time_a, data, thrust, alpha, result, J=J_fit, history=None,
                   extra={"decision_vector": [float(v) for v in x], "refine_note": note,
                          "refine_start_x": x0.tolist(),
                          "n_evaluations": int(NFEV[0]) if tag != "start" else 1},
                   wall_clock=out["wall_s"] if tag != "start" else None, name=name,
                   root=OUT / name, source="refine:" + CASE,
                   label="%s / %s" % (case_meta["section"], note),
                   tags={"section": case_meta["section"], "factor": case_meta["factor"]}, verbose=False)
    print("archived %s: J' fitness %.9f, dense %.9f" % (name, J_fit, pcs.compute_coast_objective(result)),
          flush=True)
