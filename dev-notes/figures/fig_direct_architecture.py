"""Figure: the direct insertion architecture.

Spec: Thesis_Optimization_Background.tex, Architecture D (fig:direct_architecture).

A generic ascent (not simulator output), in the style of fig_pso_coast_architecture.py:
a gravity turn entered by the kick flies the first stage, and one guidance law
flies a single continuous second-stage burn that ends on the target orbit. There
is no coast. The axes carry no numbers.

Placed at 0.60\linewidth; the script prints the scale so every label can be
checked against the 10 pt body text.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from scipy.interpolate import PchipInterpolator

from figstyle import use_thesis_style, save, INK, THRUST, AMBER

use_thesis_style()
FS = 9.0
PW = 0.60 * 6.30

T_KICK, T_MECO, T_END = 0.03, 0.55, 1.80
_T = [0.00, 0.15, 0.36, 0.55, 0.80, 1.05, 1.30, 1.55, 1.72, 1.80]
_H = [0.00, 0.05, 0.20, 0.32, 0.43, 0.58, 0.76, 0.92, 0.99, 1.00]
h = PchipInterpolator(_T, _H)

fig, ax = plt.subplots(figsize=(3.7, 2.15))
ax.spines[["top", "right"]].set_visible(False)

for (a, b), col in (((0.0, T_MECO), THRUST), ((T_MECO, T_END), AMBER)):
    t = np.linspace(a, b, 400)
    ax.plot(t, h(t), color=col, lw=2.4, zorder=5, solid_capstyle="butt")
ax.plot([T_END, T_END], [0.965, 1.035], color=AMBER, lw=1.8, zorder=7)

h_kick = float(h(T_KICK))
ax.plot([T_KICK], [h_kick], marker="o", ms=4.6, color=INK, zorder=8)
ax.annotate("kick", xy=(T_KICK, h_kick), xytext=(0.06, 0.12), fontsize=FS, color=INK,
            ha="left", va="bottom",
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=1, shrinkB=3))

h_meco = float(h(T_MECO))
ax.plot([T_MECO], [h_meco], marker="s", ms=6.0, color=INK, zorder=9)
ax.text(T_MECO + 0.03, h_meco - 0.025, "MECO", fontsize=FS, color=INK, ha="left", va="top")

ax.plot([0.9, T_END + 0.08], [1.0, 1.0], color=INK, lw=0.9, ls=(0, (6, 3)), zorder=1)
ax.text(0.9, 1.02, "target orbit", fontsize=FS, color=INK, ha="left", va="bottom")

ax.legend(handles=[
    Line2D([], [], color=THRUST, lw=2.4, label="gravity turn"),
    Line2D([], [], color=AMBER, lw=2.4, label="law")],
    loc="upper left", fontsize=FS, frameon=False, handlelength=2.2, labelspacing=0.3)

ax.set_xlabel("time", fontsize=FS)
ax.set_ylabel("altitude", fontsize=FS)
ax.set_xticks([])
ax.set_yticks([])
ax.set_xlim(0.0, T_END + 0.08)
ax.set_ylim(0.0, 1.10)

p = save(fig, "direct_architecture.png")
w_in = plt.imread(p).shape[1] / 300.0
print("printed scale %.3f -> labels at %.1f pt" % (PW / w_in, FS * PW / w_in))
