"""Figures and numbers for the coordinator deck of 2026-12-10 (Chapter 5 batch).

Every figure goes through the project's plot library (Plots/results_figures: _style, the
archive loader), at a slide-sized font. Numbers come from the archives through the
report's own Run class, so the deck and the report read the same values.

    python make_figures.py        -> Output_Plots/chapter5_report_batch1_20261210/deck/*.png + deck_data.json
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["CH5_BATCH"] = "1"                 # the deck is about the first batch (2026-12-10)
spec = importlib.util.spec_from_file_location("report", HERE.parent / "report.py")
rep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rep)                 # puts the frozen worktree's Tese/src on sys.path

import numpy as np                                            # noqa: E402
import matplotlib                                             # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                               # noqa: E402
from Plots.results_figures import _data, _style as st         # noqa: E402

OUT = rep.OUT / "deck"
st.OUT_DIR = str(OUT)

LAW = {"gravity_turn": "Gravity turn", "cpr": "Pitch rate", "linear_tangent": "Linear tangent",
       "bilinear_tangent": "Bilinear tangent", "exp_shooting": "Exponential pitch", "apollo": "Apollo",
       "peg_new": "PEG"}
SEVEN = [st.THRUST, st.ACCENT, st.AMBER, st.VIOLET, st.GREEN, st.INK, "#2a8a8f"]


def slide_style():
    st.use_thesis_style()
    plt.rcParams.update({"font.size": 15, "axes.labelsize": 15, "legend.fontsize": 14,
                         "xtick.labelsize": 14, "ytick.labelsize": 14, "lines.linewidth": 2.0})


def load(run):
    return _data.load(run.case, root=run.root)


# -------------------------------------------------------------------------
def fig_a_trajectory(runs):
    a = [r for r in runs if r.case.startswith("A_")]
    order = ["A_" + k for k in LAW]
    a.sort(key=lambda r: order.index(r.case))
    fig, ax = plt.subplots(figsize=(5.8, 3.7))
    for r, c in zip(a, SEVEN):
        case = load(r)
        s, h = st.thin(case.downrange_km, case.alt_km)
        ax.plot(s / 1e3, h, color=c, label=LAW[r.case[2:]])
    ax.set_xlabel("Downrange [10³ km]")
    ax.set_ylabel("Altitude [km]")
    st.tidy(ax, legend_loc="lower right")
    fig.tight_layout()
    return st.save(fig, "deck_A_trajectory.png")


def fig_c_kick(runs, best):
    """First stage of the best seed of each C law: gamma and alpha around the kick."""
    fig, (ax_g, ax_a) = plt.subplots(1, 2, figsize=(9.6, 3.7))
    for (c, r), col in zip(best.items(), SEVEN):
        case = load(r)
        t = np.asarray(case.time)
        m = t <= 150.0
        lab = LAW[c[2:]]
        ax_g.plot(t[m], np.asarray(case.gamma_deg)[m], color=col, label=lab)
        ax_a.plot(t[m], np.asarray(case.alpha_deg)[m], color=col)
    for ax in (ax_g, ax_a):
        ax.axvline(7.5, color=st.GREY, lw=0.9, ls="--")
        ax.set_xlabel("Time [s]")
    ax_g.text(10, 13, "kick, t = 7.5 s", color=st.GREY, fontsize=14)
    ax_g.set_ylabel("Flight-path angle γ [deg]")
    ax_a.set_ylabel("Angle of attack α [deg]")
    st.panel_tag(ax_g, "a")
    st.panel_tag(ax_a, "b")
    st.tidy(ax_g, legend=False)
    st.tidy(ax_a, legend=False)
    h, l = ax_g.get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.6, columnspacing=1.4)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    return st.save(fig, "deck_C_kick.png")


def fig_d2(runs):
    d2 = sorted([r for r in runs if r.case == "D2_no_atmosphere"], key=lambda r: r.prop, reverse=True)
    fig, ax = plt.subplots(figsize=(6.6, 4.6))
    cols = {42: st.ACCENT, 2: st.AMBER, 3: st.THRUST, 4: st.VIOLET, 1: st.GREEN}
    for r in d2:
        case = load(r)
        s, h = st.thin(case.downrange_km, case.alt_km)
        ax.plot(s / 1e3, h, color=cols[r.seed], label=f"seed {r.seed}: {round(r.prop, 1):,.0f} kg".replace(",", " "))
    low = min(d2, key=lambda r: r.h_low)
    case = load(low)
    i = int(np.argmin(np.where(np.asarray(case.time) > 300, case.alt_km, 1e9)))
    ax.annotate(f"lowest point {low.h_low:.1f} km", xy=(case.downrange_km[i] / 1e3, case.alt_km[i]),
                xytext=(case.downrange_km[i] / 1e3 + 0.5, 150), fontsize=14, color=st.INK,
                arrowprops=dict(arrowstyle="->", color=st.INK, lw=0.9))
    ax.set_xlabel("Downrange [10³ km]")
    ax.set_ylabel("Altitude [km]")
    st.tidy(ax, legend_loc="center right")
    fig.tight_layout()
    return st.save(fig, "deck_D2_trajectory.png")


def fig_cost(runs, best):
    """Swarm cost J against generation for one Case A run and the best Case C seed.

    The dot is the champion's last gain of 1 kg or more (flag T102); the star is the SQP
    result's cost, its burn fraction 1 - prop / M_PROP_2 (feasible, so no penalty).
    """
    from Auxiliary import rocket_specs
    mp2 = float(rocket_specs.M_PROP_2)
    pick = [("A, linear tangent", next(r for r in runs if r.case == "A_linear_tangent"), st.THRUST),
            (f"C, gravity turn (seed {best['C_gravity_turn'].seed})", best["C_gravity_turn"], st.ACCENT)]
    fig, ax = plt.subplots(figsize=(6.4, 4.7))
    for lab, r, col in pick:
        z = np.load(r.root / r.case / f"{r.case}.npz", allow_pickle=True)
        g, J = z["hybrid_hist_gen"], z["hybrid_hist_gbest"]
        P, F = z["hybrid_hist_prop"], z["hybrid_hist_feasible"]
        ax.plot(g, J, color=col, label=lab)
        i0 = int(np.argmax(F))
        top, i_last = P[i0], i0
        for i in range(i0 + 1, len(g)):
            if P[i] - top >= 1.0:
                top, i_last = P[i], i
        ax.plot(g[i_last], J[i_last], "o", color=col, ms=9, zorder=5)
        j_sqp = 1.0 - r.prop / mp2
        ax.annotate("", xy=(g[-1], j_sqp), xytext=(g[-1], J[-1]),
                    arrowprops=dict(arrowstyle="->", color=col, lw=1.6))
        ax.plot(g[-1], j_sqp, "*", color=col, ms=17, zorder=5)
        ax.text(g[-1] - 25, j_sqp + 0.35 * (J[-1] - j_sqp), f"SQP +{(r.prop - P[-1]):,.0f} kg".replace(",", " "),
                color=col, fontsize=14, ha="right", va="center")
    ax.plot([], [], "o", color=st.GREY, ms=9, label="last gain of 1 kg or more")
    ax.plot([], [], "*", color=st.GREY, ms=15, label="after SQP")
    ax.set_ylim(0.77, 0.84)
    ax.set_xlim(0, 1560)
    ax.set_xlabel("Generation")
    ax.set_ylabel("Swarm cost J")
    st.tidy(ax, legend_loc="upper right")
    fig.tight_layout()
    return st.save(fig, "deck_cost.png")


# -------------------------------------------------------------------------
def data(runs, best):
    def row(r):
        rr = r.row
        sw = rr.get("search_local_prop_swarm")
        return dict(key=r.key, case=r.case, seed=r.seed, prop=round(r.prop, 1),
                    swarm=None if sw is None else round(float(sw), 1),
                    orbit_ok=bool(r.orbit_ok), orbit=rep.orbit_text(r).replace("<b>", "").replace("</b>", ""),
                    gamma_p_deg=None if r.value("γp") is None else round(float(np.degrees(r.value("γp"))), 2),
                    coast_s=None if r.value("coast") is None else round(float(r.value("coast")), 0),
                    h_meco=None if r.h_meco is None else round(r.h_meco, 1),
                    h_low=None if r.h_low is None else round(r.h_low, 1),
                    on_bound=r.on_bound(), exit=(rr.get("search_local_exit") or "grid + Brent").split(" (")[0],
                    hours=round((rr.get("wall_clock_s") or 0) / 3600, 1))
    out = dict(runs=[row(r) for r in runs], best={c: r.key for c, r in best.items()})
    for c in rep.C + rep.D:
        mine = [r.prop for r in runs if r.case == c]
        out.setdefault("seed_stats", {})[c] = dict(n=len(mine), best=round(max(mine), 1), lo=round(min(mine), 1),
                                                    spread=round(max(mine) - min(mine), 1))
    (OUT / "deck_data.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    slide_style()
    runs = rep.finished_runs()
    best = {}
    for c in rep.C:
        mine = [r for r in runs if r.case == c]
        best[c] = max(mine, key=lambda r: r.prop)
    fig_a_trajectory(runs)
    fig_c_kick(runs, best)
    fig_d2(runs)
    fig_cost(runs, best)
    d = data(runs, best)
    print(len(d["runs"]), "runs")


if __name__ == "__main__":
    main()
