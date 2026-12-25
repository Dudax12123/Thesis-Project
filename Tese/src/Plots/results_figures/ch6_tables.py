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

import math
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


def lateral_force_kn(case):
    """Peak lateral force over the powered flight [kN]: the cross-heading counter-force the
    pseudo-forces require (the results page's 'Lateral Forces' plot)."""
    c = best(case).flight
    z = c._z
    t = np.asarray(z["suite_time_thrust"] if "suite_time_thrust" in z.files else z["time"], float)
    f = np.asarray(z["suite_cross_force"], float)
    return float(np.max(f[t <= c.t_seco])) / 1e3


def fairing_drop(case):
    """(time [s], altitude [km]) at which the fairing was dropped."""
    c = best(case).flight
    t = val.fairing_time(c)
    return t, float(np.interp(t, c.time, c.alt_km))


def ch6_case_d():
    gp = math.degrees(float(best("D3_stage2_pitchover").x[2]))
    t_q, h_q = fairing_drop("D6_fairing_q")
    t_f, h_f = fairing_drop("D6_fairing_flux")
    t_0, _ = fairing_drop("B_peg_new")
    key = {
        "D1_rotation": r"Launch-site gain \qty{%.1f}{\m\per\s}; peak lateral force \qty{%.1f}{\kilo\newton}"
                       % (b("D1_rotation", "dv_gain"), lateral_force_kn("D1_rotation")),
        "D2_no_atmosphere": r"Lowest point after MECO \qty{%.0f}{\m}" % (m("D2_no_atmosphere", "h_low_km") * 1e3),
        "D5_vacuum_floor": r"Lowest point after MECO \qty{%.2f}{\km}" % m("D5_vacuum_floor", "h_low_km"),
        "D4_load_limit": r"Peak $q|\alpha|$ \qty[inter-unit-product=\ensuremath{{}\cdot{}}]{%.1f}{\kilo\pascal\degree}; "
                         r"$\theta_i$ at its \ang{89} bound" % m("D4_load_limit", "qa_max"),
        "D3_stage2_pitchover": r"$\delta_2 = \ang{%.2f}$; reaches the orbit" % gp,
        "D6_fairing_q": r"Fairing dropped at \qty{%.1f}{\s}, \qty{%.1f}{\km} (\qty{65}{\km}: \qty{%.1f}{\s})"
                        % (t_q, h_q, t_0),
        "D6_fairing_flux": r"Fairing dropped at \qty{%.1f}{\s}, \qty{%.1f}{\km}" % (t_f, h_f),
    }
    rows = []
    for c in runs.CASE_D:
        ref = runs.CHANGES[c]
        r, rr = best(c), best(ref)
        rows.append([runs.THESIS_LABEL[c], runs.VARIANT_CHANGE[c], runs.label(ref), kg(r.prop),
                     kg(r.prop - rr.prop, signed=True) if rr.orbit_ok else DASH, key[c]])
    return tabular(r"l >{\raggedright\arraybackslash}p{2.3cm} >{\raggedright\arraybackslash}p{2.4cm} r r "
                   r">{\raggedright\arraybackslash}p{4.3cm}",
                   [["Variant", "Change", "Flight changed", "Propellant", "Against the", "Key quantity"],
                    ["", "", "", "left", "flight changed", ""]],
                   ["", "", "", "[kg]", "[kg]", ""], rows)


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


def ch6_search():
    rows = []
    for c in _grouped([c for c in runs.FLIGHTS if runs.is_swarm(c)]):
        if c is None:
            rows.append(None)
            continue
        rs = runs.seeds_of(c)
        sw = [r for r in rs if r.swarm_prop is not None and not r.swarm_miss]
        gain = [r.prop - r.swarm_prop for r in sw]
        wall = [r.wall_h for r in rs]
        ev = [r.n_eval / 1e6 for r in rs]
        rows.append([runs.label(c), num_range(min(r.swarm_prop for r in sw), max(r.swarm_prop for r in sw), 0)
                     if sw else DASH, kg(best(c).prop), spread_cell(c),
                     num_range(min(gain), max(gain), 0) if gain else DASH, num_range(min(wall), max(wall), 1),
                     num_range(min(ev), max(ev), 2)])
    return tabular(LAW_COL % "2.8cm" + " r r r r r r",
                   [["Flight", "Swarm's", "After SQP,", "Spread of", "Gain of", "Wall clock", "Evaluations"],
                    ["", "best point", "best seed", "five seeds", "the SQP", "", ""]],
                   ["", "[kg]", "[kg]", "[kg]", "[kg]", "[h]", r"[$10^{6}$]"], rows)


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
          ch6_loss_budget, ch6_seeds, ch6_validation_missions, ch6_validation_timeline]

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
