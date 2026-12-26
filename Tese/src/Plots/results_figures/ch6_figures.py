"""The Chapter 6 figures, as laid out in the Chapter 6 Rewrite Review (2026-12-22).

Every flight is drawn from lift-off to insertion (flights): altitude, speed, flight-path angle, pitch and steering
angle against time, with its events. The flights of Case A, B or C share one figure, a panel each (case_flights); a
Case D variant has a figure of five plots over the flight it changes (variant). The other figures set flights side by side.

Each flight is its best seed (ch6_runs.best); only search and seed_spread, the figures of Section 6.6, show
the other seeds (user, 2026-12-24). The flights are loaded through the plot library's loader and drawn with
its style (_style) and panels (_panels), 6.3 in wide, the thesis text width, with every label at 10 pt, so
they print at body size.

Two artefacts of the archived angle record are handled here, as flags T108 and T109 ask of any thesis
figure (Q-11, approved 2026-12-20): the angle of attack is drawn only where the engine burns, so it does
not jump to 0 at cut-off, and the first-stage pitch and angle of attack are rebuilt at the end of the
vertical rise and just before MECO (first_stage_angles), where the record zigzags. The pitch of a flight is
drawn until insertion (user, 2026-12-24): with the engine off the simulator flies alpha = 0, so there it is
the flight-path angle.

Usage, from Tese/src::

    python -m Plots.results_figures.ch6_figures            # every figure, to FIG_OUT
    python -m Plots.results_figures.ch6_figures ranking    # the named ones
    python -m Plots.results_figures.ch6_figures A          # the flights of one case
    python -m Plots.results_figures.ch6_figures D1_rotation    # one variant, by its archive name

FIG_OUT=.../Thesis_Overleaf/Figures writes them into the thesis (default: Output_Plots/chapter_figures).

Outputs (.png): ch6_a_flights, ch6_b_flights, ch6_c_flights, ch6_sub_<variant> for Case D, ch6_a_overlay, ch6_a_loads, ch6_a_vs_b, ch6_b_loads,
ch6_c_first_stage, ch6_c_loads, ch6_c_vs_a, ch6_d3_loads, ch6_ranking, ch6_loss_budget, ch6_search, ch6_cost_history,
ch6_cost_end, ch6_cost_sqp, ch6_seed_spread. The names of the Case D files follow the thesis labels (D_FILE), not the archives.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import matplotlib.pyplot as plt                       # noqa: E402
from matplotlib.legend_handler import HandlerTuple    # noqa: E402
from matplotlib.lines import Line2D                   # noqa: E402
from matplotlib.patches import Patch                  # noqa: E402
import numpy as np                                    # noqa: E402

from Auxiliary import atmosphere as atm               # noqa: E402
from Auxiliary import rocket_specs as specs           # noqa: E402
from Plots.results_figures import _panels             # noqa: E402
from Plots.results_figures import _style as st        # noqa: E402
from Plots.results_figures import ch6_runs as runs    # noqa: E402

W = 6.3                                               # thesis text width [in]

# One colour per law (dataviz reference palette, slots 1-7), as on the results page.
LAW_COLOURS = {"gravity_turn": "#257de0", "cpr": "#f47230", "linear_tangent": "#00b894",
               "bilinear_tangent": "#f2a600", "exp_shooting": "#ee7fac", "apollo": "#008a17",
               "peg_new": "#6a4ce2"}
LAWS = runs.LAWS
LAW_NAME = runs.LAW_NAME
OCP = "#1b1b1b"                                       # the optimal-control second stage
RED = "#ec4647"


def style():
    st.use_thesis_style()
    plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10,
                         "legend.fontsize": 10, "xtick.labelsize": 10, "ytick.labelsize": 10,
                         "lines.linewidth": 1.4})


def load(case):
    """The flight's best seed, as a plot-library Case."""
    return runs.best(case).flight


def powered(case, values):
    """values up to insertion, NaN where the engine is off (T109: no jump to 0 at cut-off)."""
    t, v, f = _panels.to_insertion(case, values, case.thrust)
    v = np.where(f > 0.0, v, np.nan)
    return t, v


T_RISE = 7.5                                          # end of the vertical rise (Table events) [s]


def first_stage_angles(name):
    """Pitch and alpha of the first stage with the T108 record artefact removed (Q-11, approved 2026-12-20).

    The archived alpha is interpolated from a right-hand-side log that includes the integrator's trial points,
    so it zigzags from just before the end of the vertical rise to about 1 s after it. gamma is exact. The pitch
    is rebuilt there on the output grid: vertical before the rise ends; then the held pitch-over angle while a
    gravity-turn kick holds it (gamma above gamma_p); for a steered law (no kick, gamma_p = 90 deg), a quadratic
    fitted to the clean record of the next 3 s, which the smooth open-loop law follows. The last 0.3 s before
    MECO, where the log ramps alpha to 0, are rebuilt the same way from the 3 s before them. alpha = pitch - gamma.
    """
    c = load(name)
    t, g = c.time, np.asarray(c.gamma_deg, float)
    th = np.array(c.theta_deg, float)
    th[(t >= T_RISE - 0.25) & (t < T_RISE)] = 90.0
    gp = runs.best(name).metrics["gamma_p_deg"]
    if gp < 89.99:                                    # held kick: pitch = gamma_p until gamma reaches it
        after = np.nonzero((t >= T_RISE) & (g <= gp))[0]
        t_end = t[after[0]] if after.size else T_RISE
        th[(t >= T_RISE) & (t < t_end)] = gp
    else:                                             # steered from the end of the rise
        win = (t >= T_RISE) & (t < T_RISE + 1.2)
        fit = (t >= T_RISE + 1.2) & (t <= T_RISE + 4.2)
        th[win] = np.polyval(np.polyfit(t[fit], th[fit], 2), t[win])
    if c.t_meco:                                      # the same log ramps alpha to 0 just before MECO
        win = (t >= c.t_meco - 0.3) & (t <= c.t_meco)
        fit = (t >= c.t_meco - 3.3) & (t < c.t_meco - 0.3)
        th[win] = np.polyval(np.polyfit(t[fit], th[fit], 2), t[win])
    return t, th, th - g


def legend_below(fig, axes, ncol=3):
    h, l = axes.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, -0.01),
               handlelength=1.6, columnspacing=1.2)


def _aero_forces(c, q, alpha):
    """(drag, lift) [kN] at dynamic pressure q [kPa] and alpha [deg], from the polar of Case.aero_constants."""
    if not c.row.get("include_drag", True):
        return np.zeros_like(q), np.zeros_like(q)
    k = c.aero_constants()
    lift = bool((c.manifest.get("config") or {}).get("INCLUDE_LIFT", True))
    c_l, c_d = atm.aero_coefficients(np.radians(alpha), lift, C_D0=k["C_D0"], C_L_ALPHA=k["C_L_ALPHA"], K_D=k["K_D"])
    return q * c_d * k["A"], q * c_l * k["A"]


def channels(name):
    """(Case, dict of its channels up to insertion). The steering angle is NaN with the engine off.

    The pitch runs to insertion. With the engine off it is the flight-path angle, since the coasts are flown at
    alpha = 0, except the main coast of optimal control, flown at the angle of the costates (Case.alpha_flown).
    The record's jump to alpha = 0 on the last sample, at SECO itself, is left out.

    Keys: t [s], h [km], v [km/s], g, th, al [deg], q [kPa], qa = q|alpha| [kPa deg], drag and lift [kN], from the
    polar the case was flown with (lift signed with alpha: positive pushes the velocity up), interstage, the coast
    from MECO to second-stage ignition, and last, the interval of a final burn shorter than 10 s (None if there is
    none), which is drawn as a dot.
    """
    c = load(name)
    t, th1, al1 = first_stage_angles(name)
    first = t <= c.t_meco
    flown = np.degrees(c.alpha_flown)
    th, al = np.where(first, th1, c.gamma_deg + flown), np.where(first, al1, c.alpha_deg)
    e = c.insertion_index()
    on = c.thrust[:e] > 0
    th = np.array(th[:e], float)
    th[np.nonzero(on)[0][-1] + 1:] = th[on][-1]
    d = {"t": t[:e], "h": c.alt_km[:e], "v": c.v[:e] / 1e3, "g": c.gamma_deg[:e],
         "th": th, "al": np.where(on, al[:e], np.nan), "q": c.q[:e] / 1e3}
    d["qa"] = np.where(on, d["q"] * np.abs(al[:e]), 0.0)
    d["drag"], d["lift"] = _aero_forces(c, d["q"], np.where(on, al[:e], flown[:e]))
    d["interstage"] = (c.t_meco, float(d["t"][on & (d["t"] > c.t_meco + 0.5)][0]))
    coasts = c.coast_intervals()
    d["last"] = (coasts[-1][1], float(d["t"][-1])) if coasts and d["t"][-1] - coasts[-1][1] < 10 else None
    return c, d


# ---------------------------------------------------------------- Cases A to C: one panel per flight
# Altitude, speed and the angles each keep an axis. The scales are matched, so that zero and every grid line
# coincide: one step is 100 km, 3 km/s or 30 deg. The pitch is wide under a thin flight-path angle, so that
# both can be seen where they coincide. The time axis is never cut (user, 2026-12-22).
CURVES = [("h", "Altitude $h$"), ("v", "Speed $v$"), ("g", r"Flight-path angle $\gamma$"),
          ("th", r"Pitch $\theta$"), ("al", r"Steering angle $\alpha$")]
CURVE_COLOUR = {"h": st.INK, "v": st.GREEN, "g": st.THRUST, "th": st.AMBER, "al": st.ACCENT}
CURVE_WIDTH = {"h": 1.0, "v": 1.0, "g": 0.7, "th": 1.9, "al": 1.0}
CURVE_STEP = {"h": 100.0, "v": 3.0, "g": 30.0, "th": 30.0, "al": 30.0}
CURVE_ORDER = {"h": 3.6, "v": 3.6, "g": 3.4, "al": 3.2, "th": 3.0}
EVENTS = ("Pitch-over", "Max $q$", "MECO", "Second pitch-over", "SECO")

D_FILE = {"D1_rotation": "d1", "D2_no_atmosphere": "d2", "D5_vacuum_floor": "d2_1", "D4_load_limit": "d3",
          "D3_stage2_pitchover": "d4", "D6_fairing_q": "d5_q", "D6_fairing_flux": "d5_flux"}
PAIR_LABEL = {"C_gravity_turn": "C, gravity turn", "C_bilinear_tangent": "C, bilinear tangent",
              "B_gravity_turn": "B, gravity turn", "B_peg_new": "B, powered explicit guidance",
              "D1_rotation": "D1", "D2_no_atmosphere": "D2", "D5_vacuum_floor": "D2.1", "D4_load_limit": "D3",
              "D3_stage2_pitchover": "D4", "D6_fairing_q": "D5", "D6_fairing_flux": "D5"}


def flight_file(name):
    return "ch6_sub_%s.png" % (D_FILE.get(name) or name.lower())


def events(name):
    """(label, time) of the marked events, in order: pitch-over, max q, MECO, SECO, and D4's second pitch-over."""
    c, d = channels(name)
    e = [("Pitch-over", T_RISE), ("MECO", c.t_meco), ("SECO", d["t"][-1])]
    if name not in runs.NO_ATMOSPHERE:
        e.append(("Max $q$", runs.best(name).metrics["t_qmax"]))
    if name == "D3_stage2_pitchover":
        e.append(("Second pitch-over", c.t_meco + 8))
    return sorted(((lab, float(x)) for lab, x in e), key=lambda p: p[1])


def numbered(name):
    """[(number, label, time)] of the events of the flight, and the same of the flight it changes (empty if none).

    In the plots of Case D a number names the same event in every flight, so D2 and D2.1, without a max q, have no 2.
    Only D4 has a second pitch-over: SECO is 5 there and 4 elsewhere.
    """
    ev = events(name)
    ev_b = events(runs.CHANGES[name]) if name in runs.CHANGES else []
    seen = {lab for lab, _ in ev + ev_b}
    order = [lab for lab in EVENTS if lab in seen or (ev_b and lab == "Max $q$")]
    return tuple([(order.index(lab) + 1, lab, x) for lab, x in e] for e in (ev, ev_b))


def spread(x, gap, lo, hi):
    """Positions as near x as they can be with at least `gap` between neighbours, inside [lo, hi].
    `gap` is one distance or one for each pair of neighbours."""
    p = np.asarray(x, float).copy()
    gap = np.broadcast_to(gap, max(len(p) - 1, 0))
    for _ in range(4000):
        moved = False
        for i in range(len(p) - 1):
            short = gap[i] - (p[i + 1] - p[i])
            if short > 1e-6:
                p[i] -= short / 2; p[i + 1] += short / 2; moved = True
        p = np.clip(p, lo, hi)
        if not moved:
            break
    return p


def text_row(fig, groups, y, gap_max, x_lo, x_hi=0.995, pad=0.011):
    """Groups laid out in one line of the figure. A group is a list of (text, font weight) and (line style, None)."""
    r = fig.canvas.get_renderer()
    items = [[fig.text(0, y, s, ha="left", va="center", fontsize=10, fontweight=w) if w else s for s, w in g]
             for g in groups]
    widths = [[t.get_window_extent(r).width / fig.bbox.width if hasattr(t, "set_x") else 0.03 for t in g] for g in items]
    total = sum(sum(w) + pad * (len(w) - 1) for w in widths)
    gap = min(gap_max, (x_hi - x_lo - total) / max(len(items) - 1, 1))
    assert gap > 0.008, "the row does not fit: %s" % groups
    x = x_lo
    for g, w in zip(items, widths):
        for t, q in zip(g, w):
            if hasattr(t, "set_x"):
                t.set_x(x)
            else:
                fig.add_artist(Line2D([x, x + 0.03], [y, y], **t))
            x += q + pad
        x += gap - pad


def event_rows(fig, rows, ys, x_lo, x_hi=0.995, gap_max=0.05, pad=0.011):
    """The events of two flights in two lines, (number, label, time) each, with one column for each number."""
    r = fig.canvas.get_renderer()
    cols = []
    for n in sorted({i for row in rows for i, _, _ in row}):
        cells = []
        for row, y, prime in zip(rows, ys, ("", "\u2032")):
            for i, lab, s in row:
                if i == n:
                    cells.append([fig.text(0, y, x, ha="left", va="center", fontsize=10, fontweight=w) for x, w in
                                  (("%d%s" % (i, prime), "bold"), (lab, "normal"), ("%.1f s" % s, "normal"))])
        width = [[q.get_window_extent(r).width / fig.bbox.width for q in c] for c in cells]
        cols.append((cells, width, max(sum(w) + pad * (len(w) - 1) for w in width)))
    gap = min(gap_max, (x_hi - x_lo - sum(c[2] for c in cols)) / (len(cols) - 1))
    assert gap > 0.008, "the event rows do not fit"
    x = x_lo
    for cells, width, total in cols:
        for c, w in zip(cells, width):
            at = x
            for q, dx in zip(c, w):
                q.set_x(at); at += dx + pad
        x += total + gap


def bracket(fig, ax, t0, t1, y, text, end):
    """A dashed line from t0 to t1 with closed ends, of half height `end`, broken in the middle by its name."""
    s = ax.text((t0 + t1) / 2, y, text, ha="center", va="center", fontsize=10)
    e = s.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transData.inverted())
    clear = 0.12 * (e.x1 - e.x0)
    for p, q in ((t0, e.x0 - clear), (t1, e.x1 + clear)):  # drawn from the ends, so that both begin with a dash
        ax.plot([p, q], [y, y], color=st.INK, linewidth=0.8, linestyle="--", zorder=2)
        ax.plot([p, p], [y - end, y + end], color=st.INK, linewidth=0.8, zorder=2)


def event_marks(ev, ev_b, same):
    """[time, number] to write above the plot. An event that falls on the same line in both flights (closer than
    `same` seconds) is written once, "1, 1'"."""
    marks = [[x, "%d" % n] for n, _, x in ev]
    for n, _, x in ev_b:
        own = [m for m, e in zip(marks, ev) if e[0] == n and abs(e[2] - x) < same]
        if own:
            own[0][1] += ", %d\u2032" % n
        else:
            marks.append([x, "%d\u2032" % n])
    return sorted(marks)


def event_numbers(fig, ax, marks, top, inch, left, right):
    """The numbers above the plot, moved apart where the events crowd, each with a leader to its instant.
    top: upper edge of the plot, inch: one inch, both as fractions of the figure height."""
    inv = fig.transFigure.inverted()
    x0 = [inv.transform(ax.transData.transform((x, 0)))[0] for x, _ in marks]
    wide = [0.031 if len(s) < 4 else 0.058 for _, s in marks]
    y = top + 0.2025 * inch
    to_x = spread(x0, [(p + q) / 2 for p, q in zip(wide, wide[1:])], left - 0.02, right)
    for at, to, (_, s) in zip(x0, to_x, marks):
        fig.add_artist(Line2D([at, to], [top + 0.0108 * inch, y - 0.0648 * inch], color=st.GREY, linewidth=0.5))
        fig.text(to, y + 0.0162 * inch, s, ha="center", va="center", fontsize=10, fontweight="bold")


# One panel per flight of the case, all on the same vertical scale (UNIT, the height of one step), so a panel that
# reaches further below zero is taller. Neighbouring flights of similar length share a time scale, drawn as a ruler
# under the last of them. The times of the events are the labels of each panel's own time axis (user, 2026-12-26).
CASE_LAWS = {"A": LAWS, "B": LAWS, "C": LAWS[:5]}
UNIT = {"A": 0.200, "B": 0.185, "C": 0.177}           # one step of the scales [in]
LOWEST = {"A": -0.5, "B": -0.6, "C": -1.35, "B_exp_shooting": -1.12, "B_apollo": -2.5}    # [steps]
TOP_STEP = 3.12
EVENT_ROW, RULER, BETWEEN, KEY = 0.33, 0.25, 0.14, 0.44    # the event times; a time scale; the gap after it; the legend [in]


def time_scale(ends):
    """(upper limit, ticks) of a time axis that holds flights of these lengths [s]."""
    t = max(ends)
    if t < 510:
        return (450 if t < 445 else 510), range(0, 501, 100)
    return t * 1.02, range(0, 4001, 500)


def case_flights(case):
    """Every flight of an Ascent Case in one figure, one panel per law, with one legend."""
    names = ["%s_%s" % (case, law) for law in CASE_LAWS[case]]
    data = {n: channels(n) for n in names}
    ends = {n: data[n][1]["t"][-1] for n in names}
    groups = []                                       # neighbours on one time scale
    for n in names:
        if groups and (ends[n] < 510) == (ends[groups[-1][-1]] < 510):
            groups[-1].append(n)
        else:
            groups.append([n])
    low = {n: LOWEST.get(n, LOWEST[case]) for n in names}
    tall = {n: (TOP_STEP - low[n]) * UNIT[case] for n in names}
    height = 0.05 + sum(tall.values()) + EVENT_ROW * len(names) + RULER * len(groups) + BETWEEN * (len(groups) - 1) + KEY
    left, right = 0.088, 0.872
    fig = plt.figure(figsize=(W, height))
    y, beside = height - 0.05, None                   # [in], from the bottom of the figure
    later = []
    for group in groups:
        x_lim, ticks = time_scale([ends[n] for n in group])
        for n in group:
            y -= tall[n]
            if n == names[len(names) // 2]:           # the axis names stand between two rows of event times
                beside = (y + tall[n] / 2 - 0.05) / height
            later.append((flight_panel(fig, n, data[n], [left, y / height, right - left, tall[n] / height], low[n], x_lim),
                          n, y / height))
            y -= EVENT_ROW
        ruler = fig.add_axes([left, y / height, right - left, 1e-4])
        ruler.set_xlim(0, x_lim); ruler.set_xticks([x for x in ticks if x <= x_lim]); ruler.set_yticks([])
        for side in ("top", "left", "right"):
            ruler.spines[side].set_visible(False)
        ruler.grid(False); ruler.tick_params(labelsize=10, pad=2); ruler.patch.set_visible(False)
        fig.text(right + 0.012, (y - 0.115) / height, "Time [s]", ha="left", va="center", fontsize=10)
        y -= RULER + BETWEEN
    for x, text, col in ((0.012, "Altitude $h$ [km]", CURVE_COLOUR["h"]), (0.918, "Speed $v$ [km/s]", CURVE_COLOUR["v"]),
                         (0.989, "Angles [deg]", st.INK)):
        fig.text(x, beside, text, color=col, rotation=90, ha="center", va="center", fontsize=10)

    fig.canvas.draw()
    for (ax, n, at), letter in zip(later, "abcdefg"):
        event_times(fig, ax, n, at, 1 / height, left, right, "(%s) %s" % (letter, LAW_NAME[n[2:]]))
    ev = numbered(names[0])[0]
    text_row(fig, [[(str(i), "bold"), (lab, "normal")] for i, lab, _ in ev]
             + [[({"color": st.FAINT, "alpha": 0.32, "linewidth": 9, "solid_capstyle": "butt"}, None), ("Coast", "normal")]],
             0.29 / height, 0.05, 0.13)
    text_row(fig, [[({"color": CURVE_COLOUR[k], "linewidth": CURVE_WIDTH[k]}, None), (lab, "normal")] for k, lab in CURVES],
             0.09 / height, 0.03, 0.012)
    st.save(fig, "ch6_%s_flights.png" % case.lower())


def flight_panel(fig, name, flight, box, lo, x_lim):
    """One flight: its five quantities on matched scales. Returns the axes that carry the curves."""
    c, d = flight
    ax = fig.add_axes(box); ax.set_xlim(0, x_lim); ax.set_ylim(lo, TOP_STEP)
    for k, _ in CURVES:
        ax.plot(d["t"], d[k] / CURVE_STEP[k], color=CURVE_COLOUR[k], linewidth=CURVE_WIDTH[k], zorder=CURVE_ORDER[k])
        if k == "al" and d["last"]:
            q = d["t"] >= d["last"][0]
            ax.plot(d["t"][q].mean(), np.nanmean(d[k][q]) / CURVE_STEP[k], "o", ms=3.2, color=CURVE_COLOUR[k], mec="white", mew=0.5, zorder=4)
    for t0, t1 in [d["interstage"]] + c.coast_intervals():
        ax.axvspan(t0, t1, color=st.FAINT, alpha=0.32, linewidth=0, zorder=0)
    for _, x in events(name):
        ax.axvline(x, color=st.GREY, linewidth=0.5, linestyle=(0, (4, 2)), zorder=1)
    for y in (1, 2, 3):
        ax.axhline(y, color=st.FAINT, linewidth=0.5, zorder=0.5)
    ax.axhline(0, color=st.GREY, linewidth=0.6, zorder=1)
    st.tidy(ax, legend=False); ax.grid(False); ax.set_xlim(0, x_lim)
    ax.set_xticks([x for _, x in events(name)], []); ax.tick_params(axis="x", length=3)
    ax.set_yticks(range(4), ["%d" % (100 * i) for i in range(4)]); ax.tick_params(labelsize=10)
    steps = list(range(int(np.ceil(lo)), 4))
    for pos, tick, labels, col in ((1.0, range(4), ["%d" % (3 * i) for i in range(4)], CURVE_COLOUR["v"]),
                                   (1.080, steps, [("%d" % (30 * i)).replace("-", "\u2212") for i in steps], st.INK)):
        r = ax.twinx(); r.set_ylim(lo, TOP_STEP); r.set_yticks(list(tick), labels); r.grid(False); r.patch.set_visible(False)
        r.spines["right"].set_position(("axes", pos))
        for side in ("top", "left", "bottom"):
            r.spines[side].set_visible(False)
        r.spines["right"].set_visible(True); r.spines["right"].set_color(col)
        r.tick_params(axis="y", colors=col, labelsize=10)
    return ax


def event_times(fig, ax, name, at, inch, left, right, title):
    """The number and the time of each event under its tick, moved apart where they crowd, and the name of the law."""
    inv, r = fig.transFigure.inverted(), fig.canvas.get_renderer()
    y = at - 0.215 * inch
    x0, cells = [], []
    for i, _, x in numbered(name)[0]:
        x0.append(inv.transform(ax.transData.transform((x, 0)))[0])
        pair = [fig.text(0, y, s, ha="left", va="center", fontsize=10, fontweight=w) for s, w in ((str(i), "bold"), ("%.1f s" % x, "normal"))]
        cells.append((pair, [t.get_window_extent(r).width / fig.bbox.width for t in pair]))
    pad = 0.013                                       # wide enough that "1  7.5 s" is not read as 17.5 s
    wide = [sum(w) + pad for _, w in cells]
    to_x = spread(x0, [(p + q) / 2 + 0.018 for p, q in zip(wide, wide[1:])], wide[0] / 2 + 0.030, right)
    for p, x, (pair, w), total in zip(x0, to_x, cells, wide):
        fig.add_artist(Line2D([p, x], [at - 0.045 * inch, at - 0.125 * inch], color=st.GREY, linewidth=0.5))
        pair[0].set_x(x - total / 2); pair[1].set_x(x - total / 2 + w[0] + pad)
    a, b = to_x[-2] + wide[-2] / 2, to_x[-1] - wide[-1] / 2
    fig.text((a + b) / 2, y, title, ha="center", va="center", fontsize=10)


# ---------------------------------------------------------------- Case D: five plots per variant
# One plot for each quantity, on one time axis, in the colour the quantity has in the plots of Cases A to C. The flight
# that a variant changes is dashed and red in all five, over the variant, so that both show where they coincide (user,
# 2026-12-25). The steering angle, a dark red in Cases A to C, is violet here, to stand apart from that flight.
PANELS = [("h", "Altitude\n$h$ [km]"), ("v", "Speed\n$v$ [km/s]"), ("g", "Flight-path\nangle $\\gamma$ [deg]"),
          ("th", "Pitch\n$\\theta$ [deg]"), ("al", "Steering\nangle $\\alpha$ [deg]")]
VARIANT_LABEL = {"D6_fairing_q": "D5, fairing on $q$", "D6_fairing_flux": r"D5, fairing on $\frac{1}{2}\rho v^{3}$"}
PANEL_COLOUR = dict(CURVE_COLOUR, al="#7a5bb5")
VARIANT_WIDTH = 1.6
CHANGED = {"color": "#e0202b", "linewidth": 0.9, "linestyle": "--"}
PANEL_H, PANEL_GAP = 0.88, 0.10                       # [in], low enough to share a page with text


def variant(name):
    """The five plots of a Case D variant against the flight it changes."""
    base = runs.CHANGES[name]
    (c, d), (cb, b) = channels(name), channels(base)
    ev, ev_b = numbered(name)
    t_end = max(d["t"][-1], b["t"][-1])
    x_lim = (450 if t_end < 445 else 510) if t_end < 500 else t_end * 1.015
    ticks = range(0, 501, 100) if t_end < 500 else range(0, 4001, 500)
    head, foot = 0.77, 0.64                           # the event rows and numbers; the time axis and the key [in]
    height = head + foot + len(PANELS) * PANEL_H + (len(PANELS) - 1) * PANEL_GAP
    left, right = 0.128, 0.985
    fig = plt.figure(figsize=(W, height))
    axs = [fig.add_axes([left, 1 - (head + i * (PANEL_H + PANEL_GAP) + PANEL_H) / height, right - left, PANEL_H / height])
           for i in range(len(PANELS))]

    def limits(k, step, pad):
        v = np.concatenate([d[k], b[k]]); lo, hi = np.nanmin(v), np.nanmax(v)
        return (min(lo, 0) - pad, hi + pad), np.arange(np.ceil((min(lo, 0) - pad) / step) * step, hi + pad, step)

    angles = [limits(k, 30, 7) for k in ("g", "th")]
    lims = {"h": ((-16, 390 if cb.coast_intervals() else 312), range(0, 301, 100)),    # 390: room for the bracket
             "v": ((-0.45, 9), range(0, 10, 3)), "al": limits("al", 10, 2.5),
            "g": ((min(a[0][0] for a in angles), 97), range(-30, 91, 30))}
    lims["th"] = lims["g"]
    for ax, (k, lab) in zip(axs, PANELS):
        for t0, t1 in [d["interstage"]] + c.coast_intervals():
            ax.axvspan(t0, t1, color=st.FAINT, alpha=0.32, linewidth=0, zorder=0)
        ax.axhline(0, color=st.GREY, linewidth=0.6, zorder=1)
        ax.plot(d["t"], d[k], color=PANEL_COLOUR[k], linewidth=VARIANT_WIDTH, zorder=3)
        ax.plot(b["t"], b[k], zorder=3.2, **CHANGED)
        if k == "al":                                 # a last burn of a second or two is a dot
            for e, col, fill in ((d, PANEL_COLOUR[k], PANEL_COLOUR[k]), (b, CHANGED["color"], "white")):
                if e["last"]:
                    q = e["t"] >= e["last"][0]
                    ax.plot(e["t"][q].mean(), np.nanmean(e[k][q]), "o", ms=3.6, color=fill, mec=col, mew=0.8, zorder=4)
        (lo, hi), at = lims[k]
        ax.set(xlim=(0, x_lim), ylim=(lo, hi)); ax.set_xticks([x for x in ticks if x <= x_lim])
        ax.set_yticks([y for y in at if lo <= y <= hi])
        st.tidy(ax, legend=False); ax.grid(False); ax.tick_params(labelsize=10)
        ax.set_ylabel(lab, fontsize=10); ax.yaxis.set_label_coords(-0.076, 0.5)
        if ax is not axs[-1]:
            ax.tick_params(labelbottom=False)
    axs[-1].set_xlabel("Time [s]", fontsize=10)

    marks = event_marks(ev, ev_b, 1.5 / 72 / (W * (right - left)) * x_lim)
    for x, _ in marks:
        for ax in axs:
            ax.axvline(x, color=st.GREY, linewidth=0.5, linestyle=(0, (4, 2)), zorder=1)
    fig.canvas.draw()
    for ax, (k, _) in zip(axs, PANELS):               # the coast of the dashed flight, where the curves of a coast are not
        y = {"h": 338, "v": 4.0, "g": 50, "th": 50, "al": lims["al"][0][1] - 0.17 * np.ptp(lims["al"][0])}[k]
        for t0, t1 in cb.coast_intervals():
            bracket(fig, ax, t0, t1, y, "Coast\u2032", 0.06 * np.ptp(ax.get_ylim()))
    event_numbers(fig, axs[0], marks, 1 - head / height, 1 / height, left, right)
    event_rows(fig, (ev, ev_b), (1 - 0.12 / height, 1 - 0.34 / height), 0.012 if len(ev) > 4 else left)
    own = tuple(Line2D([], [], color=PANEL_COLOUR[k], linewidth=VARIANT_WIDTH, solid_capstyle="butt") for k, _ in PANELS)
    fig.legend([own, Line2D([], [], **CHANGED)], [VARIANT_LABEL.get(name, PAIR_LABEL[name]), PAIR_LABEL[base]],
               handler_map={tuple: HandlerTuple(ndivide=len(PANELS), pad=0)}, loc="center",
               bbox_to_anchor=((left + right) / 2, 0.1 / height), ncol=2, fontsize=10, frameon=False, handlelength=3.0,
               borderaxespad=0, borderpad=0, columnspacing=1.8)
    st.save(fig, flight_file(name))


def flights():
    for case in CASE_LAWS:
        case_flights(case)
    for name in runs.CHANGES:
        variant(name)


# ---------------------------------------------------------------- Loads and first stage, several flights
LOAD_LABEL = {"al": r"Steering angle $\alpha$ [deg]", "q": "Dynamic pressure $q$ [kPa]",
              "qa": r"$q\,|\alpha|$ [kPa$\cdot$deg]", "drag": "Drag $F_D$ [kN]", "lift": "Lift $F_L$ [kN]"}


def loads(entries, out, panels=("q", "qa", "drag", "lift"), x_hi=200, qa_lim=None, height=5.6, note=4):
    """The aerodynamic loads from lift-off, one panel per channel in panels, in two rows.

    entries: (flight, colour, label). q|alpha| carries the 168 kPa deg rule of thumb, labelled at note on the time
    axis, unless qa_lim ends below it. Four panels put each force under the
    quantity that sets it; five leave the sixth cell to the legend. The interstage coast is shaded as in the plots
    of the flights (user, 2026-12-25); it is the only coast before x_hi, and the same for every entry within 0.2 s.
    """
    coast = channels(entries[0][0])[1]["interstage"]
    cols = 3 if len(panels) == 5 else 2
    fig, axs = plt.subplots(2, cols, figsize=(W, height))
    axs = axs.ravel()
    for name, col, lab in entries:
        _, d = channels(name)
        k = d["t"] <= x_hi
        for ax, key in zip(axs, panels):
            ax.plot(d["t"][k], d[key][k], color=col, label=lab)
    for ax, key, tag in zip(axs, panels, "abcde"):
        ax.axvspan(*coast, color=st.FAINT, alpha=0.32, linewidth=0, zorder=0)
        ax.axvline(coast[0], color=st.GREY, linestyle=":", linewidth=0.9)
        ax.set(xlim=(0, x_hi), ylabel=LOAD_LABEL[key])
        if key in ("q", "drag"):
            ax.set_ylim(bottom=0)
        if key in ("al", "lift"):
            ax.axhline(0, color=st.FAINT, linewidth=0.8, zorder=0)
        if key == "qa":
            if not qa_lim or qa_lim[1] > 168:
                ax.axhline(168, color=st.INK, linestyle="--", linewidth=1.0)
                ax.annotate("168", (note, 168), xytext=(0, 3), textcoords="offset points", fontsize=10)
            if qa_lim:
                ax.set_ylim(*qa_lim)
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    for ax in axs[-cols:]:
        ax.set_xlabel("Time [s]")
    if len(panels) == 5:
        axs[2].set_xlabel("Time [s]")
        axs[5].axis("off")
        axs[5].legend(*axs[0].get_legend_handles_labels(), loc="center", frameon=False, handlelength=1.6,
                      labelspacing=0.9, borderaxespad=0)
        fig.tight_layout()
        st.save(fig, out)
        return
    legend = (0.02 + 0.058 * int(np.ceil(len(entries) / 3))) * min(1.0, 3.5 / height)
    fig.tight_layout(rect=(0, legend, 1, 1))
    legend_below(fig, axs[0])
    st.save(fig, out)


# ---------------------------------------------------------------- Cases A and B
def a_overlay():
    """Altitude of the seven flights of Case A together: their own plots have time axes of different lengths."""
    fig, ax = plt.subplots(figsize=(W, 2.7)); fig.subplots_adjust(left=0.105, right=0.985, top=0.97, bottom=0.17)
    for law in LAWS:
        _, d = channels("A_" + law)
        ax.plot(d["t"], d["h"], color=LAW_COLOURS[law], linewidth=1.2, label=LAW_NAME[law])
        ax.plot(d["t"][-1], d["h"][-1], "o", ms=4, color=LAW_COLOURS[law])
    ax.set(xlim=(0, 4280), ylim=(-8, 300), xlabel="Time [s]", ylabel="Altitude $h$ [km]"); ax.set_yticks([0, 100, 200, 280])
    ax.legend(loc="lower right", ncol=2, fontsize=10, frameon=False, handlelength=1.6, labelspacing=0.3, columnspacing=1.2, borderaxespad=0.2)
    st.tidy(ax, legend=False); ax.tick_params(labelsize=10); ax.grid(False)
    st.save(fig, "ch6_a_overlay.png")


def a_loads():
    loads([("A_" + law, LAW_COLOURS[law], LAW_NAME[law]) for law in LAWS], "ch6_a_loads.png", qa_lim=(0, 200))


def b_loads():
    """q|alpha| peaks at 2.8 kPa deg here, so its axis stops far below the 168 kPa deg rule of thumb."""
    loads([("B_" + law, LAW_COLOURS[law], LAW_NAME[law]) for law in LAWS], "ch6_b_loads.png", qa_lim=(0, 3.2))


CASE_COLOUR = {"A": st.THRUST, "B": "#93a8cc"}         # one hue, dark and light, so that it also reads in grey
COLUMN_NAME = {"gravity_turn": "Gravity\nturn", "cpr": "Constant\npitch rate", "linear_tangent": "Linear\ntangent",
               "bilinear_tangent": "Bilinear\ntangent", "exp_shooting": "Exponential\npitch", "apollo": "Apollo\nguidance",
               "peg_new": "Powered\nexplicit\nguidance"}


def a_vs_b():
    """Propellant left by each law with and without the coast, in pairs of columns from zero (user, 2026-12-25).

    The value is on each column, so there is no grid; a hatched column is a flight that misses the orbit.
    """
    fig, ax = plt.subplots(figsize=(W, 3.6))
    w = 0.36
    for i, law in enumerate(LAWS):
        for case, dx in (("A", -w / 2 - 0.015), ("B", w / 2 + 0.015)):
            b, col = runs.best(f"{case}_{law}"), CASE_COLOUR[case]
            y = b.prop / 1e3
            ax.bar(i + dx, y, w, color=col if b.orbit_ok else "white", edgecolor=col, linewidth=0 if b.orbit_ok else 0.8,
                   hatch=None if b.orbit_ok else "////", zorder=2)
            ax.text(i + dx, y + 0.3, "%.1f" % y, ha="center", va="bottom", fontsize=10)
    ax.set_xticks(range(len(LAWS)), [COLUMN_NAME[law] for law in LAWS]); ax.set_xlim(-0.55, len(LAWS) - 0.45)
    ax.set_ylim(0, 27.5); ax.set_yticks([0, 5, 10, 15, 20, 25]); ax.set_ylabel("Propellant left at insertion [t]")
    st.tidy(ax, legend=False); ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True); s.set_linewidth(0.8); s.set_color(st.INK)
    ax.tick_params(labelsize=10, direction="in"); ax.tick_params(axis="x", length=0)
    ax.legend([Patch(fc=CASE_COLOUR["A"]), Patch(fc=CASE_COLOUR["B"]), Patch(fc="white", ec=CASE_COLOUR["B"], hatch="////")],
              ["Ascent Case A", "Ascent Case B", "Orbit not reached"], loc="upper right", ncol=3, fontsize=10, frameon=False,
              handlelength=1.2, columnspacing=1.4, borderaxespad=0.3)
    fig.tight_layout(pad=0.3)
    st.save(fig, "ch6_a_vs_b.png")


# ---------------------------------------------------------------- Case C
def c_first_stage():
    """The first stage from lift-off to MECO: altitude and speed, then pitch, flight-path and steering angle.

    One panel each, in two rows; the third cell of the first row holds the legend.
    """
    fig, axs = plt.subplots(2, 3, figsize=(W, 4.7))
    legend, ax_of = axs[0, 2], dict(zip(("h", "v", "th", "g", "al"), (*axs[0, :2], *axs[1])))
    for law in LAWS[:5]:
        c, d = channels("C_" + law)
        k = d["t"] <= c.t_meco
        for key, ax in ax_of.items():
            ax.plot(d["t"][k], d[key][k], color=LAW_COLOURS[law], label=LAW_NAME[law], linewidth=1.3)
    labels = (r"Altitude $h$ [km]", r"Speed $v$ [km/s]", r"Pitch $\theta$ [deg]", r"Flight-path angle $\gamma$ [deg]",
              r"Steering angle $\alpha$ [deg]")
    for ax, tag, lab in zip(ax_of.values(), "abcde", labels):
        ax.set(xlabel="Time [s]", ylabel=lab, xlim=(0, 150)); ax.set_xticks([0, 50, 100, 150])
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    ax_of["h"].set_ylim(0, 60); ax_of["h"].set_yticks([0, 20, 40, 60])
    ax_of["v"].set_ylim(0, 4); ax_of["v"].set_yticks([0, 1, 2, 3, 4])
    for key in ("th", "g"):
        ax_of[key].set_ylim(0, 95); ax_of[key].set_yticks([0, 30, 60, 90])
    ax_of["al"].set_yticks([-30, -15, 0, 15, 30]); ax_of["al"].axhline(0, color=st.GREY, linewidth=0.6, zorder=1)
    legend.axis("off")
    legend.legend(*ax_of["h"].get_legend_handles_labels(), loc="center", frameon=False, handlelength=1.6,
                  labelspacing=0.9, borderaxespad=0)
    fig.tight_layout()
    st.save(fig, "ch6_c_first_stage.png")


def c_loads():
    loads([("C_" + law, LAW_COLOURS[law], LAW_NAME[law]) for law in LAWS[:5]], "ch6_c_loads.png", note=178)


def c_vs_a():
    """Second-stage pitch over the first burn: the optimal-control law against the seven laws of Case A."""
    fig, ax = plt.subplots(figsize=(W, 3.9))

    def first_burn(case):
        c = load(case)
        t0, t_end = c.t_meco + 8.0, c.coast_intervals()[0][0]
        t, th = powered(c, c.theta_deg)
        k = (t >= t0) & (t <= t_end)
        return t[k] - t0, th[k]

    for law in ["cpr", "linear_tangent", "bilinear_tangent", "exp_shooting", "gravity_turn", "apollo", "peg_new"]:
        ax.plot(*first_burn("A_" + law), color=LAW_COLOURS[law], label=LAW_NAME[law] + " (A)")
    ax.plot(*first_burn("C_gravity_turn"), color=OCP, linestyle="--", linewidth=1.8,
            label="Optimal control (C, gravity turn)")
    ax.set(xlabel="Time from second-stage ignition [s]", ylabel=r"Pitch $\theta$ [deg]", xlim=(0, 270))
    st.tidy(ax, legend=False)
    fig.tight_layout(rect=(0, 0.21, 1, 1))
    legend_below(fig, ax, ncol=2)
    st.save(fig, "ch6_c_vs_a.png")


# ---------------------------------------------------------------- Case D
def d3_loads():
    """D3 (archive D4_load_limit) between the two first-stage laws of Case C that it falls between.

    q|alpha| is on a linear axis (user, 2026-12-25)."""
    loads([("C_gravity_turn", LAW_COLOURS["gravity_turn"], "C, gravity turn"),
           ("C_bilinear_tangent", LAW_COLOURS["bilinear_tangent"], "C, bilinear tangent"),
           ("D4_load_limit", RED, "D3, bilinear tangent\nwith the load limit")],
          "ch6_d3_loads.png", panels=("al", "q", "qa", "drag", "lift"), qa_lim=(0, 1400), height=5.0,
          note=163)


# ---------------------------------------------------------------- All flights
ORDER = ([("A", "A_" + l) for l in LAWS] + [("B", "B_" + l) for l in LAWS] + [("C", "C_" + l) for l in LAWS[:5]]
         + [("D", n) for n in ("D1_rotation", "D2_no_atmosphere", "D5_vacuum_floor", "D4_load_limit",
                               "D3_stage2_pitchover", "D6_fairing_q", "D6_fairing_flux")])
# thesis labels after card X-2 (archive names keep the run's own number)
D_LABEL = {"D1_rotation": "D1, rotating Earth", "D2_no_atmosphere": "D2, no atmosphere",
           "D5_vacuum_floor": "D2.1, 10 km floor", "D4_load_limit": r"D3, $q\alpha$ limit",
           "D3_stage2_pitchover": "D4, second pitch-over", "D6_fairing_q": "D5, fairing on $q$",
           "D6_fairing_flux": r"D5, fairing on $\frac{1}{2}\rho v^3$"}


def label(name):
    return D_LABEL.get(name) or LAW_NAME[name.split("_", 1)[1]]


def colour(name):
    if name in ("D1_rotation", "D2_no_atmosphere", "D5_vacuum_floor", "D3_stage2_pitchover"):
        return LAW_COLOURS["gravity_turn"]
    if name == "D4_load_limit":
        return LAW_COLOURS["bilinear_tangent"]
    if name.startswith("D6"):
        return LAW_COLOURS["peg_new"]
    return LAW_COLOURS[name.split("_", 1)[1]]


ROW = 0.18                                            # height of a row of ranking and loss_budget [in]


def _rows(gap=0.3, head=0.95):
    """Row positions of the twenty-six flights, with the space above each case's heading and the one below it."""
    y, ys, heads = 0.0, [], []
    last = None
    for grp, name in ORDER:
        if grp != last:
            y += gap if last else 0.0
            heads.append((grp, y))
            y += head
            last = grp
        ys.append(y)
        y += 1.0
    return ys, heads, y


HEAD = {"A": "Ascent Case A: gravity turn, any law, coast", "B": "Ascent Case B: gravity turn, any law, no coast",
        "C": "Ascent Case C: open-loop law, optimal control", "D": "Ascent Case D: variants"}


def ranking():
    """Propellant left by every flight, one row each; one colour for all of them (user, 2026-12-26)."""
    ys, heads, y_end = _rows()
    fig, ax = plt.subplots(figsize=(W, ROW * y_end + 0.55))
    for (grp, name), y in zip(ORDER, ys):
        b = runs.best(name)
        ok = b.orbit_ok
        ax.plot(b.prop / 1e3, y, "o", ms=5.5, color=st.THRUST, mfc=st.THRUST if ok else "white", zorder=3)
        if not ok:
            ax.annotate("no orbit", (b.prop / 1e3, y), xytext=(6, -4), textcoords="offset points",
                        fontsize=10, color=st.GREY)
    for grp, y in heads:
        ax.annotate(HEAD[grp], (0.01, y), xycoords=("axes fraction", "data"), fontsize=10, fontweight="bold",
                    va="center", bbox={"fc": "white", "ec": "none", "pad": 1.0})
    ax.set_yticks(ys); ax.set_yticklabels([label(n) for _, n in ORDER])
    ax.set_ylim(y_end - 0.4, -0.6)
    ax.set_xlim(15.8, 24.4)
    ax.set_xlabel("Propellant left at insertion [t]")
    st.tidy(ax, legend=False)
    fig.tight_layout()
    st.save(fig, "ch6_ranking.png")


LOSS = [("dv_gravity", "Gravity", "#2f4b7c"), ("dv_drag", "Drag", "#c98a12"),
        ("dv_steering", "Steering", "#b23a2e"), ("dv_pressure", "Pressure", "#8c8c8c")]


def loss_budget():
    ys, heads, y_end = _rows()
    fig, ax = plt.subplots(figsize=(W, ROW * y_end + 0.72))
    for (grp, name), y in zip(ORDER, ys):
        b = runs.best(name).budget
        x = 0.0
        for key, lab, col in LOSS:
            v = float(b.get(key) or 0.0)
            ax.barh(y, v, left=x, height=0.7, color=col, label=lab if name == "A_gravity_turn" else None)
            x += v
        g = float(b.get("dv_gain") or 0.0)
        if g:
            ax.barh(y, -g, height=0.7, color="#3f7d55", label="Launch-site gain")
    for grp, y in heads:
        ax.annotate(HEAD[grp], (0.01, y), xycoords=("axes fraction", "data"), fontsize=10, fontweight="bold",
                    va="center", bbox={"fc": "white", "ec": "none", "pad": 1.0})
    ax.set_yticks(ys); ax.set_yticklabels([label(n) for _, n in ORDER])
    ax.set_ylim(y_end - 0.4, -0.6)
    ax.axvline(0, color=st.INK, linewidth=0.8)
    ax.set_xlabel(r"$\Delta V$ [m/s]")
    st.tidy(ax, legend=False)
    fig.tight_layout(rect=(0, 0.17 / fig.get_figheight(), 1, 1))
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.0), borderaxespad=0.1,
               handlelength=1.2, columnspacing=1.0)
    st.save(fig, "ch6_loss_budget.png")


SWARM = [n for _, n in ORDER if runs.is_swarm(n)]


def search():
    fig, ax = plt.subplots(figsize=(W, 0.3 * len(SWARM) + 1.2))
    ys = np.arange(len(SWARM))[::-1]
    for y, name in zip(ys, SWARM):
        for i, r in enumerate(runs.seeds_of(name)):
            dy = (i - 2) * 0.12
            sp = r.swarm_prop
            if sp is not None and not r.swarm_miss:
                ax.plot([sp / 1e3, r.prop / 1e3], [y + dy, y + dy], color=st.FAINT, linewidth=0.9, zorder=1)
                ax.plot(sp / 1e3, y + dy, "o", ms=3.5, color=colour(name), mfc="white", zorder=2)
            ax.plot(r.prop / 1e3, y + dy, "o", ms=3.5, color=colour(name), zorder=3)
    ax.set_yticks(ys); ax.set_yticklabels([label(n) if n[0] == 'D' else f"{n[0]}: {label(n)}" for n in SWARM])
    ax.set_xlabel("Propellant left [t]   (open: swarm point; filled: after SQP)")
    st.tidy(ax, legend=False)
    fig.tight_layout()
    st.save(fig, "ch6_search.png")


def _cost(run):
    """The swarm's record of one seed: generation, and the lowest cost found up to it."""
    z = run.flight._z
    return np.asarray(z["hybrid_hist_gen"]), np.asarray(z["hybrid_hist_gbest"], float)


COST_GROUPS = [("Ascent Case A", runs.CASE_A), ("Ascent Case B and D4", runs.CASE_B + ["D3_stage2_pitchover"]),
               ("Ascent Case C, D1, D2 and D3", runs.CASE_C + ["D1_rotation", "D2_no_atmosphere", "D4_load_limit"]),
               ("D2.1", ["D5_vacuum_floor"])]


def cost_history():
    """The cost of all 105 swarms against their generations, one panel per kind of problem."""
    fig, axes = plt.subplots(2, 2, figsize=(W, 4.7), sharex=True, sharey=True)
    for ax, (title, cases) in zip(axes.flat, COST_GROUPS):
        for r in (r for c in cases if runs.is_swarm(c) for r in runs.seeds_of(c)):
            ax.plot(*_cost(r), color=RED if r.swarm_miss else st.THRUST, linewidth=0.6,
                    zorder=3 if r.swarm_miss else 2)
        ax.axhline(1.0, color=st.INK, linewidth=0.8, linestyle=(0, (4, 3)), zorder=4)
        ax.set_yscale("log"); ax.set_ylim(0.5, 600); ax.set_xlim(0, 1500)
        ax.set_xticks([0, 500, 1000, 1500])
        ax.set_yticks([1, 10, 100]); ax.set_yticklabels(["1", "10", "100"])
        ax.set_title(title, loc="left")
        st.tidy(ax, legend=False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Lowest cost found")
    for ax in axes[1]:
        ax.set_xlabel("Generation")
    fig.tight_layout(h_pad=1.2, w_pad=1.2, rect=(0, 0.1, 1, 1))
    fig.legend(handles=[Line2D([], [], color=st.THRUST, linewidth=1.2, label="Meets the orbit"),
                        Line2D([], [], color=RED, linewidth=1.2, label="Misses the orbit"),
                        Line2D([], [], color=st.INK, linewidth=0.8, linestyle=(0, (4, 3)), label="Cost of 1")],
               loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.035))
    fig.text(0.5, 0.022, SWARM_EXIT + " (1000 or 1500)", ha="center", va="center", fontsize=10)
    st.save(fig, "ch6_cost_history.png")


COST_END = ["B_linear_tangent", "A_cpr", "C_bilinear_tangent", "A_exp_shooting"]
SWARM_EXIT = "Swarm exit flag: maximum number of generations"


def _cost_axes(ax, name, rs):
    n = int(_cost(rs[0])[0][-1])
    ax.set_xlim(0, n); ax.set_ylim(0.76, 0.88)
    ax.set_xticks(np.arange(0, n + 1, n // 2 if n == 1000 else 500)); ax.set_yticks([0.76, 0.80, 0.84, 0.88])
    ax.set_title(label(name) if name[0] == "D" else f"{name[0]}: {label(name)}", loc="left")
    return n


def cost_end():
    """The end of the cost of four flights, each seed, up to the exit of the swarm."""
    fig, axes = plt.subplots(2, 2, figsize=(W, 4.7), sharey=True)
    for ax, name in zip(axes.flat, COST_END):
        rs = runs.seeds_of(name)
        n = _cost_axes(ax, name, rs)
        for r in rs:
            g, cost = _cost(r)
            ax.plot(g, cost, color=st.THRUST, linewidth=0.8, zorder=2)
            ax.plot(n, cost[-1], "o", ms=4.5, color=st.THRUST, mfc="white", zorder=4, clip_on=False)
        st.tidy(ax, legend=False)
    for ax in axes[:, 0]:
        ax.set_ylabel("Lowest cost found")
    for ax in axes[1]:
        ax.set_xlabel("Generation")
    fig.tight_layout(h_pad=1.2, w_pad=1.6, rect=(0, 0.06, 1, 1))
    fig.legend(handles=[Line2D([], [], color=st.THRUST, marker="o", ms=4.5, mfc="white", linewidth=0.8, label=SWARM_EXIT)],
               loc="lower center", frameon=False)
    st.save(fig, "ch6_cost_end.png")


# The exit flag of an SQP solve: its marker and its name in the figure.
SQP_EXIT = {"CONVERGED": ("o", "SQP exit flag: converged"), "ON_BOUND": ("^", "SQP exit flag: converged on a bound"),
            "NOT_KEPT": ("s", "SQP exit flag: converged, not kept")}


def _sqp_exit(run):
    flag = run.row["search_local_exit"]
    if flag.startswith("NOT_KEPT (mode 0"):
        return "NOT_KEPT"
    assert flag.startswith("CONVERGED"), (run, flag)
    return "ON_BOUND" if "ON_BOUND" in flag else "CONVERGED"


def _sqp_cost(run):
    """The accepted iterates of one SQP solve: iteration, and the lowest cost up to it, from the cost of
    the swarm's best point. The cost is that of the swarm without the transversality term, which the SQP
    does not use."""
    z = run.flight._z
    prop, dh, dv, dg = (np.asarray(z["hybrid_polish_hist_" + k], float) for k in ("prop", "dh", "dv", "dg"))
    v = 7737.43                                            # speed of the 280 km circular orbit [m/s]
    cost = (1.0 - prop / specs.M_PROP_2 + 100.0 * abs(dh) / 280e3 + 100.0 * abs(dv) / v
            + (3.0 if run.case[0] == "B" else 10.0) * abs(dg))
    return np.asarray(z["hybrid_polish_hist_iter"], int), np.minimum.accumulate(cost)


def cost_sqp():
    """The same four flights through the SQP: the swarm on the left, the solve in the shaded part."""
    fig = plt.figure(figsize=(W, 5.0))
    outer = fig.add_gridspec(2, 2, hspace=0.42, wspace=0.22, left=0.105, right=0.985, top=0.945, bottom=0.205)
    seen = set()
    for k, name in enumerate(COST_END):
        inner = outer[k // 2, k % 2].subgridspec(1, 2, wspace=0.0)
        ax = fig.add_subplot(inner[0]); bx = fig.add_subplot(inner[1], sharey=ax)
        rs = runs.seeds_of(name)
        n = _cost_axes(ax, name, rs)
        ax.set_xticks([0, n // 2]); bx.set_facecolor("#ececec")
        for r in rs:
            g, cost = _cost(r)
            it, low = _sqp_cost(r)
            end, flag = 1.0 - r.prop / specs.M_PROP_2, _sqp_exit(r)
            seen.add(flag)
            ax.plot(g, cost, color=st.THRUST, linewidth=0.8, zorder=2)
            bx.plot(np.r_[0, it], np.r_[cost[-1], low], color=st.THRUST, linewidth=0.8, zorder=2, drawstyle="steps-post")
            bx.plot(0, cost[-1], "o", ms=4.5, color=st.THRUST, mfc="white", zorder=4, clip_on=False)
            bx.plot(it[-1], end, SQP_EXIT[flag][0], ms=4.5, color=st.THRUST, zorder=4)
            if flag != "CONVERGED":
                bx.annotate(f"{r.seed}", (it[-1], end), xytext=(0, 4), textcoords="offset points", ha="center", va="bottom")
        bx.set_xlim(0, 125); bx.set_xticks([0, 50, 100])
        st.tidy(ax, legend=False); st.tidy(bx, legend=False)
        bx.tick_params(labelleft=False, left=False)
        if k % 2 == 0:
            ax.set_ylabel("Lowest cost found")
        else:
            ax.tick_params(labelleft=False)
        if k // 2:
            ax.set_xlabel("Generation"); bx.set_xlabel("SQP iteration")
    h = [Line2D([], [], color=st.THRUST, marker="o", ms=4.5, mfc="white", linestyle="none", label=SWARM_EXIT)]
    h += [Line2D([], [], color=st.THRUST, marker=m, ms=4.5, linestyle="none", label=t)
          for f, (m, t) in SQP_EXIT.items() if f in seen]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, columnspacing=1.5, handletextpad=0.4)
    st.save(fig, "ch6_cost_sqp.png")


def seed_spread():
    """Each seed's propellant below the best seed of its flight, after the SQP (Q-1, round 2)."""
    fig, ax = plt.subplots(figsize=(W, 0.26 * len(SWARM) + 1.0))
    ys = np.arange(len(SWARM))[::-1]
    for y, name in zip(ys, SWARM):
        for i, r in enumerate(runs.seeds_of(name)):
            d = max(runs.below_best(r), 0.0)
            ax.plot(d, y + (i - 2) * 0.12, "o", ms=3.5, color=colour(name), zorder=3)
            if d > runs.AGREE_KG:
                ax.annotate(f"{r.seed}", (d, y + (i - 2) * 0.12), xytext=(0, 3.5), textcoords="offset points",
                            fontsize=10, ha="center", va="bottom", color=st.INK)
    ax.axvspan(-0.5, runs.AGREE_KG, color=st.FAINT, alpha=0.25, zorder=0, linewidth=0)
    ax.set_xscale("symlog", linthresh=1.0, linscale=0.6)
    ax.set_xlim(-0.5, 3000)
    ax.set_xticks([0, 1, 10, 100, 1000]); ax.set_xticklabels(["0", "1", "10", "100", "1000"])
    ax.set_yticks(ys); ax.set_yticklabels([label(n) if n[0] == 'D' else f"{n[0]}: {label(n)}" for n in SWARM])
    ax.set_xlabel("Propellant below the flight's best seed [kg]   (shaded: within 6 kg)")
    st.tidy(ax, legend=False)
    fig.tight_layout()
    st.save(fig, "ch6_seed_spread.png")


ALL = dict(flights=flights, a_overlay=a_overlay, a_loads=a_loads, a_vs_b=a_vs_b, b_loads=b_loads,
           c_first_stage=c_first_stage,
           c_loads=c_loads, c_vs_a=c_vs_a, d3_loads=d3_loads, ranking=ranking, loss_budget=loss_budget,
           search=search, cost_history=cost_history, cost_end=cost_end, cost_sqp=cost_sqp, seed_spread=seed_spread)


def main(names=None):
    style()
    print("Chapter 6 figures -> %s" % st.OUT_DIR)
    for name in names or ALL:
        ALL[name]() if name in ALL else case_flights(name) if name in CASE_LAWS else variant(name)
        print("  drew %s" % name)


if __name__ == "__main__":
    main(sys.argv[1:])
