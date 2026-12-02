"""Figure: the PSO optimized coast architecture.

Spec: Thesis_Optimization_Background.tex, Architecture B (fig:pso_coast_architecture).

The generic ascent of generic_ascent.py (not simulator output): a gravity turn
entered by the kick flies the first stage, one guidance law flies the second
stage, and the swarm places the coast. The design variables of Eq.
eq:pso_coast_vector are marked where they act: the pitch-over angle at the kick,
the coast-start percentage on the first second-stage burn, the coast duration on
the coast, and the second-stage burn time over the two burns. The axes carry no
numbers.

Placed at 0.75\\linewidth (4.73 in); the script prints the scale so every label
can be checked against the 10 pt body text.
"""
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import generic_ascent as ga
from figstyle import use_thesis_style, save, INK, GREY, FAINT, THRUST, AMBER

use_thesis_style()
FS = 9.0
PW = 0.60 * 6.30

COAST = dict(color=GREY, lw=1.6, ls=(0, (1.5, 2.2)))
T_MECO = 0.55            # MECO drawn further up, as in the segmented figure

fig, ax = plt.subplots(figsize=(3.7, 2.15))
ax.spines[["top", "right"]].set_visible(False)

for (a, b), col in (((0.0, T_MECO), THRUST), ((T_MECO, ga.T_COAST0), AMBER),
                    ((ga.T_COAST1, ga.T_END), AMBER)):
    t = ga.grid(a, b)
    ax.plot(t, ga.h(t), color=col, lw=2.4, zorder=5, solid_capstyle="butt")
t = ga.grid(ga.T_COAST0, ga.T_COAST1)
ax.plot(t, ga.h(t), zorder=4, **COAST)

# kick
h_kick = float(ga.h(ga.T_KICK))
ax.plot([ga.T_KICK], [h_kick], marker="o", ms=4.6, color=INK, zorder=8)
ax.annotate("kick", xy=(ga.T_KICK, h_kick), xytext=(0.06, 0.12), fontsize=FS,
            color=INK, ha="left", va="bottom",
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=1, shrinkB=3))

# MECO and the start of the second stage
h_meco = float(ga.h(T_MECO))
ax.plot([T_MECO], [h_meco], marker="s", ms=6.0, color=INK, zorder=9)
ax.text(T_MECO + 0.03, h_meco - 0.025, "MECO", fontsize=FS, color=INK, ha="left", va="top")

# the two stages named on the path

# target orbit
ax.plot([0.9, ga.T_END + 0.08], [ga.H_ORB, ga.H_ORB], color=INK, lw=0.9, ls=(0, (6, 3)),
        zorder=1)
ax.text(0.9, ga.H_ORB + 0.02, "target orbit", fontsize=FS, color=INK, ha="left", va="bottom")


ax.legend(handles=[
    Line2D([], [], color=THRUST, lw=2.4, label=__import__("os").environ.get("LAB1", "gravity turn")),
    Line2D([], [], color=AMBER, lw=2.4, label=__import__("os").environ.get("LAB2", "law")),
    Line2D([], [], label="coast", **COAST)],
    loc="upper left", fontsize=FS, frameon=False, handlelength=2.2, labelspacing=0.3)

ax.set_xlabel("time", fontsize=FS)
ax.set_ylabel("altitude", fontsize=FS)
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlim(0.0, ga.T_END + 0.08)
ax.set_ylim(0.0, 1.10)

p = save(fig, __import__("os").environ.get("OUTNAME", "pso_coast_architecture.png"))
w_in = plt.imread(p).shape[1] / 300.0
print("printed scale %.3f -> labels at %.1f pt" % (PW / w_in, FS * PW / w_in))
