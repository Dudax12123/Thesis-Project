"""The Chapter 6 figures, one per card of the Chapter 6 Organisation Review (2026-12-20).

Each flight is its best seed (ch6_runs.best), loaded through the plot library's loader and drawn with
its style (_style) and panels (_panels). Drawn 6.3 in wide, the thesis text width, with every label at
10 pt, so they print at body size.

Two artefacts of the archived angle record are handled here, as flags T108 and T109 ask of any thesis
figure (Q-11, approved 2026-12-20): pitch and angle of attack are drawn only where the engine burns, so
they do not jump to 0 at cut-off, and the first-stage pitch and angle of attack are rebuilt at the end
of the vertical rise and just before MECO (first_stage_angles), where the record zigzags.

Usage, from Tese/src::

    python -m Plots.results_figures.ch6_figures            # every figure, to FIG_OUT
    python -m Plots.results_figures.ch6_figures ranking    # the named ones

FIG_OUT=.../Thesis_Overleaf/Figures writes them into the thesis (default: Output_Plots/chapter_figures).

Outputs: ch6_case_a, ch6_case_b, ch6_a_vs_b, ch6_case_c, ch6_c_vs_a, ch6_d_model, ch6_d3, ch6_d4,
ch6_ranking, ch6_loss_budget, ch6_search, ch6_seed_spread (.png). ch6_d3 shows D4 and ch6_d4 shows D3:
the file names keep the review's card ids (F-D3, F-D4), the labels follow the thesis (card X-2).
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import matplotlib.pyplot as plt                       # noqa: E402
import numpy as np                                    # noqa: E402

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
RED, TEAL = "#ec4647", "#2a9d8f"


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


def upto(case, t_hi, *channels):
    t = case.time
    k = t <= t_hi
    return (t[k],) + tuple(np.asarray(ch)[k] for ch in channels)


def legend_below(fig, axes, ncol=3):
    h, l = axes.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=ncol, frameon=False, bbox_to_anchor=(0.5, -0.01),
               handlelength=1.6, columnspacing=1.2)


def mark_meco(ax, case, colour=st.GREY):
    if case.t_meco:
        ax.axvline(case.t_meco, color=colour, linestyle=":", linewidth=0.9)


# ---------------------------------------------------------------- Case A
def case_a():
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.6))
    for law in LAWS:
        c = load("A_" + law)
        t, h = _panels.to_insertion(c, c.alt_km)
        k = t <= 600
        a.plot(t[k], h[k], color=LAW_COLOURS[law], label=LAW_NAME[law])
        tp, th = powered(c, c.theta_deg)
        k = (tp <= 600) & (tp >= 20)
        b.plot(tp[k], th[k], color=LAW_COLOURS[law])
    mark_meco(a, load("A_gravity_turn")); mark_meco(b, load("A_gravity_turn"))
    a.set(xlim=(0, 600), xlabel="Time [s]", ylabel="Altitude [km]")
    b.set(xlim=(0, 600), xlabel="Time [s]", ylabel=r"Pitch $\theta$ [deg]")
    for ax, tag in ((a, "a"), (b, "b")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    legend_below(fig, a)
    st.save(fig, "ch6_case_a.png")


def a_vs_b():
    fig, ax = plt.subplots(figsize=(W, 3.6))
    ys = np.arange(len(LAWS))[::-1]
    for y, law in zip(ys, LAWS):
        for grp, mk, off in (("A", "o", 0.12), ("B", "s", -0.12)):
            name = f"{grp}_{law}"
            for r in runs.seeds_of(name):
                if r.orbit_ok:
                    ax.plot(r.prop / 1e3, y + off, marker=mk, ms=4, color=st.FAINT, mfc="none", zorder=1)
            b = runs.best(name)
            ok = b.orbit_ok
            ax.plot(b.prop / 1e3, y + off, marker=mk, ms=7, color=LAW_COLOURS[law],
                    mfc=LAW_COLOURS[law] if grp == "A" else "white", mew=1.6, zorder=3,
                    label=("With a coast (A)" if grp == "A" else "Without a coast (B)") if law == "cpr" else None)
            if not ok:
                ax.annotate("no orbit", (b.prop / 1e3, y + off), xytext=(6, -4), textcoords="offset points",
                            fontsize=10, color=st.GREY)
        if runs.best(f"B_{law}").orbit_ok:
            d = runs.best(f"A_{law}").prop - runs.best(f"B_{law}").prop
            ax.annotate(f"{d:+,.0f} kg".replace(",", " "), (20.9, y), fontsize=10, va="center",
                        color=st.INK)
    ax.set_yticks(ys); ax.set_yticklabels([LAW_NAME[l] for l in LAWS])
    ax.set_xlim(15.8, 21.6); ax.set_ylim(-0.6, len(LAWS) - 0.1); ax.set_xlabel("Propellant left at insertion [t]")
    ax.annotate("A \u2212 B", (20.9, len(LAWS) - 0.55), fontsize=10, color=st.GREY, va="bottom")
    st.tidy(ax, legend=False)
    ax.legend(loc="upper left", frameon=False)
    fig.tight_layout()
    st.save(fig, "ch6_a_vs_b.png")


def case_b():
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.6))
    for law in LAWS:
        c = load("B_" + law)
        t, h = _panels.to_insertion(c, c.alt_km)
        a.plot(t, h, color=LAW_COLOURS[law], label=LAW_NAME[law] + (" (no orbit)" if law == "gravity_turn" else ""),
               linestyle="--" if law == "gravity_turn" else "-")
        tp, th = powered(c, c.theta_deg)
        k = tp >= 20
        b.plot(tp[k], th[k], color=LAW_COLOURS[law], linestyle="--" if law == "gravity_turn" else "-")
    mark_meco(a, load("B_peg_new")); mark_meco(b, load("B_peg_new"))
    a.set(xlim=(0, 520), xlabel="Time [s]", ylabel="Altitude [km]")
    b.set(xlim=(0, 520), xlabel="Time [s]", ylabel=r"Pitch $\theta$ [deg]")
    for ax, tag in ((a, "a"), (b, "b")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    legend_below(fig, a)
    st.save(fig, "ch6_case_b.png")


# ---------------------------------------------------------------- Case C
def case_c():
    fig, (a, b, cax) = plt.subplots(1, 3, figsize=(W, 3.4))
    for law in LAWS[:5]:
        c = load("C_" + law)
        t_hi = c.t_meco
        _, th_fix, al_fix = first_stage_angles("C_" + law)
        tp, th = powered(c, th_fix)
        k = tp <= t_hi
        a.plot(tp[k], th[k], color=LAW_COLOURS[law], label=LAW_NAME[law])
        t, q, al, f = upto(c, t_hi, c.q, al_fix, c.thrust)
        b.plot(t, q / 1e3, color=LAW_COLOURS[law])
        cax.plot(t, np.where(f > 0, q / 1e3 * np.abs(al), np.nan), color=LAW_COLOURS[law])
    cax.axhline(168, color=st.INK, linestyle="--", linewidth=1.0)
    cax.annotate("168", (2, 168), xytext=(0, 3), textcoords="offset points", fontsize=10)
    a.set(xlabel="Time [s]", ylabel=r"Pitch $\theta$ [deg]", xlim=(0, 165))
    b.set(xlabel="Time [s]", ylabel="Dynamic pressure [kPa]", xlim=(0, 165))
    cax.set(xlabel="Time [s]", ylabel=r"$q\,|\alpha|$ [kPa$\cdot$deg]", xlim=(0, 165))
    for ax, tag in ((a, "a"), (b, "b"), (cax, "c")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    legend_below(fig, a, ncol=3)
    st.save(fig, "ch6_case_c.png")


def c_vs_a():
    """Second-stage pitch: the optimal-control law against Case A's open-loop laws (same first stage)."""
    fig, ax = plt.subplots(figsize=(W, 3.3))
    ref = load("C_gravity_turn")
    t0 = ref.t_meco + 8.0
    for law in ["cpr", "linear_tangent", "bilinear_tangent", "exp_shooting", "gravity_turn"]:
        c = load("A_" + law)
        tp, th = powered(c, c.theta_deg)
        k = (tp >= c.t_meco + 8.0) & (tp <= c.t_meco + 8.0 + 330)
        ax.plot(tp[k] - (c.t_meco + 8.0), th[k], color=LAW_COLOURS[law], label=LAW_NAME[law] + " (A)")
    tp, th = powered(ref, ref.theta_deg)
    k = (tp >= t0) & (tp <= t0 + 330)
    ax.plot(tp[k] - t0, th[k], color=OCP, linestyle="--", linewidth=1.8, label="Optimal control (C, gravity turn)")
    ax.set(xlabel="Time from second-stage ignition [s]", ylabel=r"Pitch $\theta$ [deg]", xlim=(0, 270))
    st.tidy(ax, legend=False)
    fig.tight_layout(rect=(0, 0.2, 1, 1))
    legend_below(fig, ax, ncol=2)
    st.save(fig, "ch6_c_vs_a.png")


# ---------------------------------------------------------------- Case D
def d_model():
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.5))
    rows = [("C_gravity_turn", LAW_COLOURS["gravity_turn"], "-", "C, gravity turn"),
            ("D1_rotation", "#0e3d7e", "-", "D1, rotating Earth"),
            ("D2_no_atmosphere", "#84b9f3", "-", "D2, no atmosphere"),
            ("D5_vacuum_floor", RED, "--", "D2.1, D2 with a 10 km floor")]
    for name, col, ls, lab in rows:
        c = load(name)
        t, h = _panels.to_insertion(c, c.alt_km)
        for ax in (a, b):
            ax.plot(t, h, color=col, linestyle=ls, label=lab)
    b.axhline(10, color=st.INK, linestyle=":", linewidth=1.0)
    b.annotate("floor, 10 km", (150, 10), xytext=(0, 3), textcoords="offset points", fontsize=10)
    a.set(xlabel="Time [s]", ylabel="Altitude [km]")
    b.set(xlabel="Time [s]", ylabel="Altitude [km]", ylim=(-2, 60))
    for ax, tag in ((a, "a"), (b, "b")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.17, 1, 1))
    legend_below(fig, a, ncol=2)
    st.save(fig, "ch6_d_model.png")


def d3():
    fig, (a, b, cax) = plt.subplots(1, 3, figsize=(W, 3.3))
    for name, col, ls, lab in (("B_gravity_turn", LAW_COLOURS["gravity_turn"], "--", "B, gravity turn (no orbit)"),
                               ("D3_stage2_pitchover", RED, "-", "D4, second pitch-over")):
        c = load(name)
        t, h, g = _panels.to_insertion(c, c.alt_km, c.gamma_deg)
        a.plot(t, h, color=col, linestyle=ls, label=lab)
        k = t >= c.t_meco
        b.plot(t[k], g[k], color=col, linestyle=ls)
        tp, th = powered(c, c.theta_deg)
        k = tp >= c.t_meco
        cax.plot(tp[k], th[k], color=col, linestyle=ls)
    b.axhline(0, color=st.FAINT, linewidth=0.8)
    a.set(xlabel="Time [s]", ylabel="Altitude [km]")
    b.set(xlabel="Time [s]", ylabel=r"Flight-path angle $\gamma$ [deg]")
    cax.set(xlabel="Time [s]", ylabel=r"Pitch $\theta$ [deg]")
    for ax, tag in ((a, "a"), (b, "b"), (cax, "c")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    legend_below(fig, a, ncol=2)
    st.save(fig, "ch6_d3.png")


def d4():
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.4))
    for name, col, lab in (("C_bilinear_tangent", LAW_COLOURS["bilinear_tangent"], "C, bilinear tangent"),
                           ("D4_load_limit", RED, r"D3, $q\alpha \leq$ 168 kPa$\cdot$deg")):
        c = load(name)
        _, th_fix, al_fix = first_stage_angles(name)
        tp, th = powered(c, th_fix)
        k = tp <= c.t_meco
        a.plot(tp[k], th[k], color=col, label=lab)
        t, q, al, f = upto(c, c.t_meco, c.q, al_fix, c.thrust)
        b.plot(t, np.where(f > 0, q / 1e3 * np.abs(al), np.nan), color=col)
    b.axhline(168, color=st.INK, linestyle="--", linewidth=1.0)
    b.set_yscale("log")
    a.set(xlabel="Time [s]", ylabel=r"Pitch $\theta$ [deg]", xlim=(0, 165))
    b.set(xlabel="Time [s]", ylabel=r"$q\,|\alpha|$ [kPa$\cdot$deg]", xlim=(0, 165), ylim=(1, 3000))
    for ax, tag in ((a, "a"), (b, "b")):
        st.tidy(ax, legend=False); st.panel_tag(ax, tag)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    legend_below(fig, a, ncol=2)
    st.save(fig, "ch6_d4.png")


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


def _rows():
    y, ys, heads = 0.0, [], []
    last = None
    for grp, name in ORDER:
        if grp != last:
            y += 0.9 if last else 0.0
            heads.append((grp, y))
            y += 0.8
            last = grp
        ys.append(y)
        y += 1.0
    return ys, heads, y


HEAD = {"A": "Ascent Case A: gravity turn, any law, coast", "B": "Ascent Case B: gravity turn, any law, no coast",
        "C": "Ascent Case C: open-loop law, optimal control", "D": "Ascent Case D: variants"}


def ranking():
    ys, heads, y_end = _rows()
    fig, ax = plt.subplots(figsize=(W, 0.24 * y_end + 0.9))
    for (grp, name), y in zip(ORDER, ys):
        for r in runs.seeds_of(name):
            if r.orbit_ok:
                ax.plot(r.prop / 1e3, y, "o", ms=3.5, color=st.FAINT, mfc="none", zorder=1)
        b = runs.best(name)
        ok = b.orbit_ok
        ax.plot(b.prop / 1e3, y, "o", ms=6, color=colour(name), mfc=colour(name) if ok else "white", zorder=3)
        if not ok:
            ax.annotate("no orbit", (b.prop / 1e3, y), xytext=(6, -4), textcoords="offset points",
                        fontsize=10, color=st.GREY)
    for grp, y in heads:
        ax.annotate(HEAD[grp], (0.01, y), xycoords=("axes fraction", "data"), fontsize=10, fontweight="bold",
                    va="center", bbox={"fc": "white", "ec": "none", "pad": 1.0})
    ax.set_yticks(ys); ax.set_yticklabels([label(n) for _, n in ORDER])
    ax.set_ylim(y_end - 0.4, -0.6)
    ax.set_xlim(15.8, 24.4)
    ax.set_xlabel("Propellant left at insertion [t]  (filled: best of five seeds; open: the other seeds)")
    st.tidy(ax, legend=False)
    fig.tight_layout()
    st.save(fig, "ch6_ranking.png")


LOSS = [("dv_gravity", "Gravity", "#2f4b7c"), ("dv_drag", "Drag", "#c98a12"),
        ("dv_steering", "Steering", "#b23a2e"), ("dv_pressure", "Pressure", "#8c8c8c")]


def loss_budget():
    ys, heads, y_end = _rows()
    fig, ax = plt.subplots(figsize=(W, 0.24 * y_end + 1.1))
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
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    h, l = ax.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.005),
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


ALL = dict(case_a=case_a, a_vs_b=a_vs_b, case_b=case_b, case_c=case_c, c_vs_a=c_vs_a, d_model=d_model,
           d3=d3, d4=d4, ranking=ranking, loss_budget=loss_budget, search=search,
           seed_spread=seed_spread)

def main(names=None):
    style()
    print("Chapter 6 figures -> %s" % st.OUT_DIR)
    for name in names or ALL:
        ALL[name]()
        print("  drew %s" % name)


if __name__ == "__main__":
    main(sys.argv[1:])
