"""Figure: the targets of a segmented schedule.

Spec: Thesis_Optimization_Background.tex, Section 4.5.3 (fig:segmented_waypoints).

A generic two-law schedule on a generic ascent (generic_ascent.py, not
simulator output; user requests 2026-10-28): law k steers from h_k to h_(k+1)
and aims at the reference's state there (its waypoint), its deadline is the
reference's time at that waypoint, and the last law aims at the target orbit.
The third hand-off falls just after law 2's burn ends, early in the coast, so the
burn after the coast is flown by a law of its own that inserts directly into the
orbit (the swarm-timed form). The ascent starts at the origin; the laws and the
coast are named in a legend (sketch review, 2026-10-28). The axes carry no
numbers.

Placed at 0.75\\linewidth (4.73 in); the script prints the scale so every label
can be checked against the 10 pt body text.
"""
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import generic_ascent as ga
from figstyle import use_thesis_style, save, INK, GREY, FAINT, GREEN, AMBER, ACCENT, VIOLET

use_thesis_style()
FS = 9.0
PW = 0.60 * 6.30                # placed at 0.60\linewidth

# hand-off altitude, generic: h_{\mathrm{ho}} lies below MECO (placed further up here), so the hand-off falls in the first stage
T_MECO_FIG = 0.55           # MECO drawn further up the ascent than the shared sketch
H2 = 0.22
T2 = ga.t_at(H2)
COAST = dict(color=GREY, lw=1.6, ls=(0, (1.5, 2.2)))

fig, ax = plt.subplots(figsize=(3.7, 2.15))
ax.spines[["top", "right"]].set_visible(False)

# two laws from lift-off: law 1 up to the waypoint, law 2 from there to insertion
for (a, b), col in (((0.0, T2), GREEN), ((T2, ga.T_COAST0), AMBER),
                    ((ga.T_COAST1, ga.T_END), AMBER)):
    t = ga.grid(a, b)
    ax.plot(t, ga.h(t), color=col, lw=2.4, zorder=5, solid_capstyle="butt")
t = ga.grid(ga.T_COAST0, ga.T_COAST1)
ax.plot(t, ga.h(t), zorder=4, **COAST)
ax.plot([ga.T_END, ga.T_END], [ga.H_ORB - 0.035, ga.H_ORB + 0.035], color=AMBER, lw=1.8,
        zorder=7)

# the hand-off: altitude h_{\mathrm{ho}}, the waypoint on the path, and the reference time there
ax.plot([0.0, T2], [H2, H2], color=FAINT, lw=0.8, ls=(0, (3, 2)), zorder=1)
ax.text(0.01, H2 + 0.012, r"$h_{\mathrm{ho}}$", fontsize=FS, color=INK, ha="left", va="bottom")
ax.plot([T2, T2], [0.0, H2], color=FAINT, lw=0.8, ls=(0, (3, 2)), zorder=1)
ax.plot([T2], [H2], marker="o", ms=7, mfc="white", mec=VIOLET, mew=1.6, zorder=9)

# MECO, after the hand-off
h_meco = float(ga.h(T_MECO_FIG))
ax.plot([T_MECO_FIG], [h_meco], marker="s", ms=6.0, color=INK, zorder=9)
ax.text(T_MECO_FIG + 0.03, h_meco - 0.02, "MECO", fontsize=FS, color=INK, ha="left", va="top")

# target orbit
ax.plot([0.9, ga.T_END + 0.08], [ga.H_ORB, ga.H_ORB], color=INK, lw=0.9, ls=(0, (6, 3)),
        zorder=1)
ax.text(0.9, ga.H_ORB + 0.02, "target orbit", fontsize=FS, color=INK, ha="left", va="bottom")

# the kick, just after lift-off
h_kick = float(ga.h(ga.T_KICK))
ax.plot([ga.T_KICK], [h_kick], marker="o", ms=4.6, color=INK, zorder=8)
ax.annotate("kick", xy=(ga.T_KICK, h_kick), xytext=(0.03, 0.058), fontsize=FS, color=INK,
            ha="left", va="bottom",
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=1, shrinkB=3))

ax.legend(handles=[
    Line2D([], [], color=GREEN, lw=2.4, label="law 1"),
    Line2D([], [], color=AMBER, lw=2.4, label="law 2"),
    Line2D([], [], label="coast", **COAST),
    Line2D([], [], ls="none", marker="o", ms=7, mfc="white", mec=VIOLET, mew=1.6,
           label="hand-off")],
    loc="upper left", fontsize=FS, frameon=False, handlelength=2.2, labelspacing=0.3)

ax.set_xlabel("time", fontsize=FS)
ax.set_ylabel("altitude", fontsize=FS)
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlim(0.0, ga.T_END + 0.08)
ax.set_ylim(0.0, 1.10)

p = save(fig, "segmented_waypoints.png")
w_in = plt.imread(p).shape[1] / 300.0
print("printed scale %.3f -> labels at %.1f pt" % (PW / w_in, FS * PW / w_in))
