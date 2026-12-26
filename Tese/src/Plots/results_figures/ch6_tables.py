"""The Chapter 6 tables, one per card of the Chapter 6 Organisation Review (2026-12-20).

The counterpart of ch6_figures, as tables is of make_all. Each table is one booktabs ``tabular``
written to ``<TAB_OUT>/<name>.tex``; the thesis keeps the caption, the label and the float and draws
the body with ``\\resultstable{<name>}``, so no number in a Chapter 6 table is typed by hand. Every
value is read from the final archives that ch6_runs names, through the plot library's loader.

Usage, from Tese/src::

    python -m Plots.results_figures.ch6_tables                 # every table
    python -m Plots.results_figures.ch6_tables ch6_case_a      # the named ones

TAB_OUT=.../Thesis_Overleaf/Tables writes them into the thesis (default: Output_Plots/chapter_tables).

Conventions: propellant to 0.1 kg; each flight is its best seed; the spread, best minus worst seed, is
given only by ch6_search, in the section on the search (user, 2026-12-24); a dash marks a quantity
that does not exist for the flight (a difference against a flight that misses the orbit), never a zero.
Thesis labels follow card X-2 (ch6_runs.THESIS_LABEL). Type stays at body size, 10 pt.
"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import numpy as np                                                    # noqa: E402

from Plots.results_figures import _panels                              # noqa: E402
from Plots.results_figures import ch6_figures as figures              # noqa: E402
from Plots.results_figures import ch6_runs as runs                    # noqa: E402
from Plots.results_figures import validation_falcon9 as val           # noqa: E402
from Plots.results_figures.tables import DASH, num, si_unit_head      # noqa: E402

OUT_DIR = os.environ.get("TAB_OUT", str(_SRC / "Output_Plots" / "chapter_tables"))

QA_LIMIT = 168.0                                                      # kPa deg (Chapter 5, D3)
KPA_DEG = r"[\unit[inter-unit-product=\ensuremath{{}\cdot{}}]{\kilo\pascal\degree}]"
KN = r"[\unit{\kilo\newton}]"
LAW_COL = r">{\raggedright\arraybackslash}p{%s}"


# --- formatting ---------------------------------------------------------------------------
def kg(x, signed=False):
    return num(x, 1, signed=signed)


def spread_cell(case):
    s = runs.spread(case)
    if s is None:
        return DASH
    return r"\num{<0.1}" if s < 0.05 else num(s, 1)


def num_range(lo, hi, digits):
    if lo is None or hi is None:
        return DASH
    a, b = ("%.*f" % (digits, v) for v in (lo, hi))
    a, b = (t.lstrip("-") if float(t) == 0.0 else t for t in (a, b))   # no "-0"
    return r"\num{%s}" % a if a == b else r"\num{%s}--\num{%s}" % (a, b)


def unit(text):
    """A units cell: '[m/s]' through siunitx; a cell already written with \\unit is kept."""
    if not text or text.startswith(r"[\unit"):
        return text
    return si_unit_head(text)


def tabular(spec, head_rows, units, rows):
    """A booktabs tabular with one or more lines of column heads, a line of units, and rows; a row of
    None is an \\addlinespace, a string row is set across every column."""
    n = len(head_rows[0])
    out = [r"\begin{tabular}{%s}" % spec, r"  \toprule"]
    for heads in head_rows:
        out.append("  " + " & ".join(r"\textbf{%s}" % h if h else "" for h in heads) + r" \\")
    if any(units):
        out.append("  " + " & ".join(unit(u) for u in units) + r" \\")
    out.append(r"  \midrule")
    for row in rows:
        if row is None:
            out.append(r"  \addlinespace")
        elif isinstance(row, str):
            out.append(r"  \multicolumn{%d}{l}{%s} \\" % (n, row))
        else:
            out.append("  " + " & ".join(row) + r" \\")
    out += [r"  \bottomrule", r"\end{tabular}"]
    return "\n".join(out) + "\n"


def best(case):
    return runs.best(case)


def b(case, key):
    return best(case).budget.get(key)


def m(case, key):
    return best(case).metrics[key]


# --- Section 6.2-6.5: one table per Ascent Case -------------------------------------------
def ch6_case_a():
    rows = []
    for c in runs.CASE_A:
        r = best(c)
        rows.append([runs.LAW_NAME[c[2:]], kg(r.prop), num(m(c, "coast_s"), 0),
                     num(m(c, "h_meco_km"), 1), num(m(c, "t_seco"), 0), num(b(c, "dv_gravity"), 1),
                     num(b(c, "dv_steering"), 1)])
    return tabular(LAW_COL % "2.7cm" + " r r r r r r",
                   [["Second-stage", "Propellant", "Coast", "MECO", "Insertion", "Gravity", "Steering"],
                    ["law", "left", "", "altitude", "time", "loss", "loss"]],
                   ["", "[kg]", "[s]", "[km]", "[s]", "[m/s]", "[m/s]"], rows)


def _case_loads(cases):
    """The aerodynamic loads of a case behind a gravity turn: when and where each peak falls. The first-stage
    angles are the rebuilt ones of ch6_figures.channels, as in the loads figures."""
    rows = []
    for c in cases:
        case, d = figures.channels(c)
        first = d["t"] <= case.t_meco
        t_q = m(c, "t_qmax")
        rows.append([runs.LAW_NAME[c[2:]], num(m(c, "gamma_p_deg"), 2), num(m(c, "q_max_kpa"), 1), num(t_q, 0),
                     num(float(np.interp(t_q, d["t"], d["h"])), 1), num(float(d["qa"][first].max()), 1),
                     num(float(d["qa"][~first].max()), 1), num(b(c, "dv_drag"), 1)])
    return tabular(LAW_COL % "2.7cm" + " r r r r r r r",
                   [["Second-stage", "Pitch-over", "Maximum", "Time of", "Altitude", r"Peak $q|\alpha|$,",
                     r"Peak $q|\alpha|$,", "Drag"],
                    ["law", "angle", "$q$", "max. $q$", "of max. $q$", "first", "second", "loss"],
                    ["", "", "", "", "", "stage", "stage", ""]],
                   ["", "[deg]", "[kPa]", "[s]", "[km]", KPA_DEG, KPA_DEG, "[m/s]"], rows)


def ch6_a_loads():
    return _case_loads(runs.CASE_A)


def ch6_b_loads():
    return _case_loads(runs.CASE_B)


def ch6_case_b():
    rows = []
    for c in runs.CASE_B:
        r = best(c)
        ok = r.orbit_ok
        a = best("A_" + c[2:])
        rows.append([runs.LAW_NAME[c[2:]] + ("" if ok else r"\textsuperscript{\dag}"), kg(r.prop),
                     kg(a.prop - r.prop, signed=True) if ok else DASH, num(m(c, "h_meco_km"), 1),
                     num(m(c, "t_seco"), 0), num(b(c, "dv_gravity"), 1), num(b(c, "dv_steering"), 1)])
    return tabular(LAW_COL % "2.7cm" + " r r r r r r",
                   [["Second-stage", "Propellant", r"A $-$ B", "MECO", "Insertion", "Gravity", "Steering"],
                    ["law", "left", "", "altitude", "time", "loss", "loss"]],
                   ["", "[kg]", "[kg]", "[km]", "[s]", "[m/s]", "[m/s]"], rows)


def ch6_case_c():
    rows = []
    ref = best("C_gravity_turn").prop
    for c in runs.CASE_C:
        r = best(c)
        rows.append([runs.LAW_NAME[c[2:]], kg(r.prop),
                     DASH if c == "C_gravity_turn" else kg(r.prop - ref, signed=True),
                     num(m(c, "coast_s"), 0), num(m(c, "h_meco_km"), 1), num(b(c, "dv_gravity"), 1),
                     num(b(c, "dv_drag"), 1), num(b(c, "dv_steering"), 1)])
    return tabular(LAW_COL % "2.7cm" + " r r r r r r r",
                   [["First-stage", "Propellant", "Against the", "Coast", "MECO", "Gravity", "Drag", "Steering"],
                    ["law", "left", "gravity turn", "", "altitude", "loss", "loss", "loss"]],
                   ["", "[kg]", "[kg]", "[s]", "[km]", "[m/s]", "[m/s]", "[m/s]"], rows)


def ch6_c_loads():
    """The aerodynamic loads of Case C in the first stage, where its flights differ. The first-stage angles
    are the rebuilt ones of ch6_figures.channels, as in the loads figure."""
    rows = []
    for c in runs.CASE_C:
        case, d = figures.channels(c)
        first = d["t"] <= case.t_meco
        t_q, qa = m(c, "t_qmax"), float(d["qa"][first].max())
        gt = c == "C_gravity_turn"
        rows.append([runs.LAW_NAME[c[2:]], num(m(c, "q_max_kpa"), 1), num(t_q, 0),
                     num(float(np.interp(t_q, d["t"], d["h"])), 1), num(qa, 1 if gt else 0),
                     num(qa / QA_LIMIT, 2 if gt else 1), num(float(d["drag"][first].max()), 1),
                     num(float(np.abs(d["lift"][first]).max()), 1)])
    return tabular(LAW_COL % "2.7cm" + " r r r r r r r",
                   [["First-stage", "Maximum", "Time of", "Altitude", "Peak", "Ratio to", "Peak", "Peak"],
                    ["law", "$q$", "max. $q$", "of max. $q$", r"$q|\alpha|$", "the limit", "drag", "lift"]],
                   ["", "[kPa]", "[s]", "[km]", KPA_DEG, "", KN, KN], rows)


def ch6_case_d():
    rows = []
    for c in runs.CASE_D:
        ref = runs.CHANGES[c]
        r, rr = best(c), best(ref)
        rows.append([runs.THESIS_LABEL[c], runs.VARIANT_CHANGE[c], runs.label(ref), kg(r.prop),
                     kg(r.prop - rr.prop, signed=True) if rr.orbit_ok else DASH])
    return tabular("l l l r r",
                   [["Variant", "Change", "Flight changed", "Propellant", "Against the"],
                    ["", "", "", "left", "flight changed"]],
                   ["", "", "", "[kg]", "[kg]"], rows)


# --- Section 6.6-6.7 and Appendix B ---------------------------------------------------------
GROUP_OF = {**{c: "A" for c in runs.CASE_A}, **{c: "B" for c in runs.CASE_B}, **{c: "C" for c in runs.CASE_C},
            **{c: "D" for c in runs.CASE_D}}


def _grouped(cases):
    """The cases with an \\addlinespace between Ascent Cases."""
    out, last = [], None
    for c in cases:
        if last is not None and GROUP_OF[c] != last:
            out.append(None)
        out.append(c)
        last = GROUP_OF[c]
    return out


def _hours(lo, hi):
    """Hours to one decimal; a search shorter than that prints as <0.1, not as 0.0."""
    return r"\num{<0.1}" if hi < 0.05 else num_range(lo, hi, 1)


def ch6_search():
    """Every flight: the swarm's best point and what the SQP adds to it, or the grid with Brent's method."""
    rows = []
    for c in _grouped(runs.FLIGHTS):
        if c is None:
            rows.append(None)
            continue
        rs = runs.seeds_of(c)
        wall = [r.wall_h for r in rs]
        ev = [r.n_eval / 1e6 for r in rs]
        cost = [_hours(min(wall), max(wall)), num_range(min(ev), max(ev), 2 if min(ev) >= 0.1 else 3 if min(ev) >= 0.01 else 4)]
        name = runs.label(c) + ("" if best(c).orbit_ok else r"\textsuperscript{\dag}")
        if not runs.is_swarm(c):
            rows.append([name, "Grid + Brent", kg(best(c).prop), DASH, DASH] + cost)
            continue
        sw = [r for r in rs if r.swarm_prop is not None and not r.swarm_miss]
        gain = [r.prop - r.swarm_prop for r in sw]
        rows.append([name, num_range(min(r.swarm_prop for r in sw), max(r.swarm_prop for r in sw), 0) if sw else DASH,
                     kg(best(c).prop), spread_cell(c), num_range(min(gain), max(gain), 0) if gain else DASH] + cost)
    return tabular(LAW_COL % "2.8cm" + " r r r r r r",
                   [["Flight", "PSO,", "Propellant", "Spread of", "Gain of", "Wall clock", "Evaluations"],
                    ["", "best point", "left", "five seeds", "the SQP", "", ""]],
                   ["", "[kg]", "[kg]", "[kg]", "[kg]", "[h]", r"[$10^{6}$]"], rows)


# The trials of 2026-10-28/29 on the swarm alone, seed 3 unless several runs are named: optimal control in
# the second stage, 500 km orbit, rotating Earth, coast up to 2000 s. (label, folders under Output/); None
# is an \\addlinespace. The mark a: with the narrower costate ranges of the fifth row.
_T = "pso_theories_20261028/"
NARROW = r"\textsuperscript{a}"
TRIALS = [
    ("None", [_T + "topo_pmp/ring"]), None,
    ("Larger swarm", ["pmp_budget_750x1500/pmp_baseline"]),
    ("Best point of the whole swarm instead of the neighbors", [_T + "topo_pmp/gbest"]),
    ("Restarts around the best point" + NARROW, [_T + "restart/rv_*"]), None,
    ("Costates as two angles", [_T + "costate_angles"]),
    ("Narrower costate ranges", [_T + "costate_rescale/uniform_rv_100x500"]), None,
    ("Quadratic penalties" + NARROW, [_T + "penalty/pmp_quad"]),
    ("Penalty weights that rise during the search" + NARROW, [_T + "penalty/pmp_sched"]),
    ("Self-adaptive penalties", [_T + "self_adaptive/sa_*2000_*"]), None,
    (r"Coast of at least \qty{1500}{\s}" + NARROW, [_T + "coast_lb_1500_250x1000/pmp_rv_wJ1"]),
    ("The same, with the propellant weighted ten times" + NARROW, [_T + "coast_lb_1500_250x1000/pmp_rv_wJ10"]),
    (r"Coast held at \qty{2000}{\s}, only the miss in the cost" + NARROW, [_T + "cap_swarm/C_si_residuals"]), None,
    ("Start around optimized flights", [_T + "ridge_seeded/seeded_wJ1", _T + "ridge_seeded/seeded_wJ1_*"]), None,
    ("Larger swarm, followed by the SQP", [_T + "refine_pmp/c2000"]),      # started from seed 3 of the larger swarm
]
TRIAL_ORBIT = (500e3, 7171.9117)                                      # altitude [m]; speed, rotating frame [m/s]


def trial_runs(patterns):
    """(particles, generations, coast [s], propellant [kg], misses dv, dh, dg) of every run of one trial."""
    out = []
    for pattern in patterns:
        for man in sorted(p for d in runs.OUTPUT.glob(pattern) for p in d.rglob("*.manifest.json")):
            stem = str(man)[:-len(".manifest.json")]
            cfg = json.loads(man.read_text(encoding="utf-8"))["config"]
            row = json.loads(Path(stem + ".json").read_text(encoding="utf-8"))
            assert cfg["GUIDANCE_MODE"] == "indirect_pmp" and cfg["TARGET_ORBITAL_ALTITUDE"] == TRIAL_ORBIT[0], man
            coast = float(np.load(stem + ".npz", allow_pickle=True)["decision_vector"][3])
            out.append((cfg["PSO_N_PARTICLES"], cfg["PSO_MAX_GENERATIONS"], coast, row["prop_remaining_kg"],
                        row["insertion_v_ms"] - TRIAL_ORBIT[1], 1e3 * row["insertion_alt_km"] - TRIAL_ORBIT[0],
                        row["insertion_fpa_deg"]))
    return out


def in_orbit(trial):
    """The tolerance of a swarm point everywhere else in this section."""
    return all(abs(m) <= runs.SWARM_MISS[k] for m, k in zip(trial[4:], ("dv", "dh", "dg")))


def ch6_swarm_trials():
    """What was tried so that the swarm finds the long coast without the SQP."""
    rows = []
    for t in TRIALS:
        if t is None:
            rows.append(None)
            continue
        rs = trial_runs(t[1])
        assert rs and len({r[:2] for r in rs}) == 1, (t[0], [r[:2] for r in rs])
        ok = [r[3] for r in rs if in_orbit(r)]
        budget = (750, 1500) if "SQP" in t[0] else rs[0][:2]        # that manifest holds the settings of the solve only
        rows.append([t[0], r"$%d \times %d$" % budget, "%d of %d" % (len(ok), len(rs)),
                     num_range(min(r[2] for r in rs), max(r[2] for r in rs), 0),
                     num_range(min(ok), max(ok), 0) if ok else DASH])
    return "% The trials: Output/pso_theories_20261028 and Output/pmp_budget_750x1500.\n" + tabular(LAW_COL % "5.9cm" + " c c r r",
                   [["Change", "Particles", "Runs that", "Coast", "Propellant"],
                    ["", r"$\times$ generations", "reach the orbit", "", "left"]],
                   ["", "", "", "[s]", "[kg]"], rows)


def ch6_loss_budget():
    keys = ("dv_ideal", "dv_gravity", "dv_drag", "dv_steering", "dv_pressure", "dv_gain", "residual")
    rows = []
    for c in _grouped(runs.FLIGHTS):
        if c is None:
            rows.append(None)
            continue
        r = best(c)
        cells = [runs.label(c) + ("" if r.orbit_ok else r"\textsuperscript{\dag}"), kg(r.prop)]
        for k in keys:
            v = r.budget.get(k)
            if k == "dv_pressure" and c in runs.NO_ATMOSPHERE:
                cells.append(DASH)
            elif k == "dv_gain" and not v:
                cells.append(DASH)
            else:
                cells.append(num(v, 1))
        rows.append(cells)
    return tabular(LAW_COL % "2.8cm" + " r r r r r r r r",
                   [["Flight", "Propellant", r"Ideal", "Gravity", "Drag", "Steering", "Pressure",
                     "Launch-site", "Residual"],
                    ["", "left", r"$\Delta V$", "loss", "loss", "loss", "loss", "gain", ""]],
                   ["", "[kg]", "[m/s]", "[m/s]", "[m/s]", "[m/s]", "[m/s]", "[m/s]", "[m/s]"], rows)


def ch6_seeds():
    rows = []
    for c in _grouped([c for c in runs.FLIGHTS if runs.is_swarm(c)]):
        if c is None:
            rows.append(None)
            continue
        top = best(c)
        cells = [runs.label(c)]
        for s in runs.SEEDS:
            r = next(x for x in runs.seeds_of(c) if x.seed == s)
            t = r"\num[detect-all]{%.1f}" % r.prop
            if r is top:
                t = r"\textbf{%s}" % t
            elif runs.below_best(r) > runs.AGREE_KG:
                t = r"\textit{%s}" % t
            if r.on_bound:
                t += r"\textsuperscript{\dag}"
            cells.append(t)
        rows.append(cells)
    return tabular(LAW_COL % "4.6cm" + " r r r r r",
                   [["Flight", "Seed 1", "Seed 2", "Seed 3", "Seed 4", "Seed 42"]],
                   ["", "[kg]", "[kg]", "[kg]", "[kg]", "[kg]"], rows)


# --- Appendix B: the design variables of every flight -------------------------------------
def _fixed(v, d):
    return DASH if v is None else r"\num{%.*f}" % (d, v)


def _law_constants(law, c, first_stage):
    """The searched constants of a law as cells, angles in degrees. A constant pitch rate has its initial
    pitch searched only where it steers the first stage."""
    deg = np.degrees
    if law == "cpr":
        start = [r"$\theta_{\mathrm{init}}=%s$" % _fixed(deg(c[0]), 2)] if first_stage else []
        return start + [r"$\dot\theta=%s$" % _fixed(deg(c[-1]), 4)]
    if law in ("linear_tangent", "bilinear_tangent"):
        out = [r"$\theta_i=%s$" % _fixed(deg(c[0]), 2), r"$\theta_f=%s$" % _fixed(deg(c[1]), 2)]
        return out + ([r"$\eta=%s$" % _fixed(c[2], 3)] if law == "bilinear_tangent" else [])
    if law == "exp_shooting":
        a = r"$a=%s$" % (_fixed(c[0], 4) if abs(c[0]) > 1e-9 else r"\num{0}")
        return [a, r"$b=%s$" % _fixed(c[1], 5)]
    return []


def _design(case):
    """The design vector of the best seed by its parts: gamma_p [rad], coast [s], burn fraction [%],
    coast start [%], cells of the law's constants, initial costates (None without optimal control)."""
    x = [float(v) for v in best(case).x]
    if case.startswith("A_"):
        coast, burn, start, gamma_p, *c = x
        return gamma_p, coast, burn, start, _law_constants(case[2:], c, False), None
    if case.startswith(("B_", "D6_")):                                  # no coast; peg has no burn fraction
        gamma_p, *c = x
        return gamma_p, None, c[0] if c else None, None, _law_constants(case[2:], c[1:], False), None
    if case == "D3_stage2_pitchover":
        return x[0], None, x[1], None, [r"$\delta_2=%s$" % _fixed(np.degrees(x[2]), 2)], None
    law = "bilinear_tangent" if case == "D4_load_limit" else case[2:] if case.startswith("C_") else "gravity_turn"
    gamma_p = x[6] if law == "gravity_turn" else None
    return gamma_p, x[3], x[4], x[5], _law_constants(law, x[7:], True), x[:3]


def ch6_design_variables():
    rows = []
    for c in _grouped(runs.FLIGHTS):
        if c is None:
            rows.append(None)
            continue
        gamma_p, coast, burn, start, constants, _ = _design(c)
        rows.append([runs.label(c), _fixed(gamma_p, 4), _fixed(coast, 1), _fixed(burn, 2), _fixed(start, 2),
                     ", ".join(constants) or DASH])
    return tabular(LAW_COL % "3.4cm" + " r r r r l",
                   [["Flight", r"$\gamma_p$", r"$\Delta t_c$", r"$\Delta t_r$", "Coast start",
                     "Constants of the law"]],
                   ["", r"[\unit{\radian}]", r"[\unit{\s}]", r"[\unit{\percent}]", r"[\unit{\percent}]", ""], rows)


def ch6_costates():
    rows = []
    for c in runs.FLIGHTS:
        costates = _design(c)[5]
        if costates:
            lr, lv, lg = costates
            rows.append([runs.label(c), _fixed(lr * 1e6, 3), _fixed(lv * 1e3, 3), _fixed(lg, 5)])
    return tabular(LAW_COL % "3.4cm" + " r r r",
                   [["Flight", r"$\lambda_{0r}\times 10^{6}$", r"$\lambda_{0v}\times 10^{3}$",
                     r"$\lambda_{0\gamma}$"]], ["", "", "", ""], rows)


# --- Section 6.8: validation --------------------------------------------------------------
VALIDATION_FLIGHTS = [("C_gravity_turn", "C, gravity turn"), ("D1_rotation", "D1")]


def _event_row(label, case):
    c = best(case).flight
    t_q, q = val._q(c.time, c.v, c.alt_km)
    ses1, seco1 = val._first_burn(c)
    spans = _panels.burn_intervals(c, stage2_only=True)
    coast = spans[1][0] - spans[0][1] if len(spans) > 1 else None
    final = spans[-1][1] - spans[-1][0] if len(spans) > 1 else None
    return [label, num(t_q[int(np.argmax(q))], 0), num(c.t_meco, 0), num(ses1, 0), num(val.fairing_time(c), 0),
            num(seco1, 0), DASH if coast is None else num(coast, 0), DASH if final is None else num(final, 1)]


def ch6_validation_timeline():
    rows = []
    for label, g in [(r"Sample LEO mission~\cite{SpaceX_FalconUsersGuide_2025}", val.GUIDE_LEO),
                     (r"Starlink, Nov.~2019~\cite{SpaceX_StarlinkPressKit_2019}", val.STARLINK_2019),
                     (r"Paz, Feb.~2018~\cite{NSF_Paz_2018}", val.PAZ_2018)]:
        two = "ses2" in g
        rows.append([label, num(g["maxq"], 0), num(g["meco"], 0), num(g["ses1"], 0), num(g["fairing"], 0),
                     num(g["seco1"], 0), num(g["ses2"] - g["seco1"], 0) if two else DASH,
                     num(g["seco2"] - g["ses2"], 0) if two else DASH])
    rows.append(None)
    for case, label in VALIDATION_FLIGHTS:
        rows.append(_event_row(label, case))
    return tabular("l r r r r r r r",
                   [["Source", "Max-Q", "MECO", "SES-1", "Fairing", "SECO-1", "Coast", "Final burn"]],
                   ["", "[s]", "[s]", "[s]", "[s]", "[s]", "[s]", "[s]"], rows)


def ch6_validation_missions():
    rows = [[r"Sample LEO mission~\cite{SpaceX_FalconUsersGuide_2025}", DASH, DASH, DASH, num(2, 0), DASH],
            [r"Starlink, Nov.~2019~\cite{SpaceX_StarlinkPressKit_2019}", r"\qty{280}{\km} (deployment)",
             num(53, 0), num(15.6, 1), num(2, 0), "Landed"],
            [r"Paz, Feb.~2018~\cite{NSF_Paz_2018}", r"\qty{514}{\km} circular", num(97.44, 2), num(2.1, 1),
             num(1, 0), "Expended"],
            None]
    for case, label in VALIDATION_FLIGHTS:
        c = best(case).flight
        cfg, veh = c.manifest["config"], c.manifest["vehicle"]
        rotating = bool(cfg.get("ENABLE_EARTH_ROTATION"))
        burns = len(_panels.burn_intervals(c, stage2_only=True))
        rows.append([label, r"\qty{%.0f}{\km} circular" % (cfg["TARGET_ORBITAL_ALTITUDE"] / 1e3),
                     num(cfg["TARGET_ORBIT_INCLINATION"], 1) if rotating else DASH,
                     num(veh["M_PAYLOAD"] / 1e3, 0), num(burns, 0), "Expended"])
    return tabular("l l r r r l",
                   [["Source", "Orbit", "Inclination", "Payload", "Stage-2 burns", "First stage"]],
                   ["", "", "[deg]", "[t]", "", ""], rows)


TABLES = [ch6_case_a, ch6_a_loads, ch6_case_b, ch6_b_loads, ch6_case_c, ch6_c_loads, ch6_case_d, ch6_search,
          ch6_swarm_trials,
          ch6_loss_budget, ch6_seeds, ch6_design_variables, ch6_costates, ch6_validation_missions, ch6_validation_timeline]

_HEADER = ("% Generated by Tese/src/Plots/results_figures/ch6_tables.py from the final archives that\n"
           "% ch6_runs.py names. Do not edit by hand: re-run the script.\n")


def write(name, body):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name + ".tex")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_HEADER + body)
    return path


def main(names=None):
    print("Chapter 6 tables -> %s" % OUT_DIR)
    for table in TABLES:
        if names and table.__name__ not in names:
            continue
        print("  wrote %s" % write(table.__name__, table()))


if __name__ == "__main__":
    main(sys.argv[1:])
