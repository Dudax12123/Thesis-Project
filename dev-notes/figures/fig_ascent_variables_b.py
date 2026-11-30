"""Figure (option B): the guidance variables placed on an altitude-against-time ascent.

Spec: Chapter 5 capabilities draft, card S-2, second option (2026-11-07). The same content as
fig_ascent_variables.py (option A, a horizontal bar of phases), drawn as an altitude-against-time
ascent. Each phase is a coloured stretch of the curve with a light band behind it, and each
guidance variable is marked where it acts. Its kind (fixed, value, choice, optimized) is left to
the tables.
Schematic, not simulator output: the phase durations are exaggerated so that the short ones (rise,
kick, staging, final burn) can be seen, hence "not to scale". Text at 10 pt for \\linewidth (6.3 in).
Output: ascent_variables_b.png.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
from scipy.interpolate import PchipInterpolator

from figstyle import use_thesis_style, save, INK, GREY, THRUST

use_thesis_style()
FS = 10
plt.rcParams["font.size"] = FS

# exaggerated phase boundaries (normalized time) and the altitude reached at each (1 = target orbit)
T_RISE, T_KICK, T_MECO, T_IGN, T_C0, T_C1, T_END = 0.12, 0.22, 0.70, 0.88, 1.30, 1.70, 1.92
H_ORB = 1.0
_curve = PchipInterpolator([0.0, T_RISE, T_KICK, 0.45, T_MECO, T_IGN, 1.10, T_C0, 1.50, T_C1, T_END],
                           [0.0, 0.035, 0.08, 0.22, 0.38, 0.44, 0.55, 0.62, 0.84, 0.985, 1.0])
h = lambda t: _curve(np.asarray(t, dtype=float))
T_HO = 0.98   # hand-off early in burn 1, so the two law bars are of similar width

fig = plt.figure(figsize=(6.3, 3.48))
ax = fig.add_axes([0.07, 0.2228, 0.91, 0.754])
lane = fig.add_axes([0.07, 0.0172, 0.91, 0.1118], sharex=ax)
ax.set_xlim(-0.02, 2.06)
ax.set_ylim(-0.06, 1.22)

PH = [(0.0, T_RISE, "#e6e6e6", "Rise"), (T_RISE, T_KICK, "#fbeccd", "Kick"),
      (T_KICK, T_MECO, "#e3ebf5", "Stage-1 burn"), (T_MECO, T_IGN, "#ffffff", "Staging"),
      (T_IGN, T_C0, "#e3ebf5", "Burn 1"), (T_C0, T_C1, "#f4f6f9", "Coast"), (T_C1, T_END, "#e3ebf5", "Burn 2")]
for a, b, c, lab in PH:
    ax.axvspan(a, b, color=c, lw=0, zorder=0)
    ax.axvline(b, color="#d5dbe4", lw=0.6, zorder=0)
    ax.text((a + b) / 2, 1.15, lab, ha="center", va="center", fontsize=FS)


def seg(a, b, **kw):
    t = np.linspace(a, b, 200)
    ax.plot(t, h(t), solid_capstyle="butt", zorder=3, **kw)


seg(0.0, T_RISE, color=INK, lw=1.8)                       # vertical rise
seg(T_RISE, T_KICK, color="#c98a12", lw=2.2)              # kick
seg(T_KICK, T_MECO, color=THRUST, lw=2.2)                 # stage-1 burn
seg(T_MECO, T_IGN, color=INK, lw=1.0, ls=(0, (1.5, 1.5)))  # staging, unpowered
seg(T_IGN, T_C0, color=THRUST, lw=2.2)                    # burn 1
seg(T_C0, T_C1, color=GREY, lw=1.4, ls=(0, (4, 2.5)))     # coast
seg(T_C1, T_END, color=THRUST, lw=2.2)                    # burn 2

ax.axhline(H_ORB, color=INK, lw=0.7, ls=(0, (1.5, 2)), zorder=1)
ax.text(2.05, H_ORB + 0.025, r"target $h_f$", ha="right", va="bottom", fontsize=FS, color=INK)

for t, lab, dx, ha in [(T_MECO, "MECO", -0.015, "right"), (T_IGN, "Stage-2\nignition", 0.015, "left")]:
    ax.plot([t, t], [float(h(t)) + 0.03, 0.66], color=INK, lw=0.7, zorder=2)
    ax.text(t + dx, 0.66, lab, ha=ha, va="top", fontsize=FS, linespacing=1.0)


def call(t, xy, text, ha="left"):
    col = INK
    ax.plot([t], [float(h(t))], marker="o", ms=4.2, color=col, zorder=5)
    ax.annotate(text, xy=(t, float(h(t))), xytext=xy, ha=ha, va="center", fontsize=FS, color=col,
                arrowprops=dict(arrowstyle="-", color=col, lw=0.7, shrinkA=2, shrinkB=3), zorder=4)


call(T_RISE, (0.0, 0.92), r"vertical rise $t_k$")
call(T_KICK, (0.30, 0.78), r"kick profile, $\gamma_p$")
call(T_HO, (0.74, 0.14), r"hand-off $h_{\mathrm{ho}}$", ha="center")
call(T_C0, (1.24, 0.86), "burn end", ha="right")
call(T_C1, (1.62, 0.72), "coast end", ha="right")
call(T_END, (1.97, 0.76), "orbit\nclosure", ha="center")


def span(a, b, y, text, xt=None):
    col = INK
    ax.annotate("", xy=(b, y), xytext=(a, y),
                arrowprops=dict(arrowstyle="<|-|>", color=col, lw=0.8, mutation_scale=8, shrinkA=0, shrinkB=0))
    ax.text((a + b) / 2 if xt is None else xt, y - 0.025, text, ha="center", va="top", fontsize=FS, color=col,
            linespacing=1.05)


# label right of centre so the hand-off's dotted line passes clear of it
span(T_IGN, T_C0, 0.30, "$\\Delta t_r\\%$,\ncoast start", xt=1.15)
span(T_C0, T_C1, 0.44, r"$\Delta t_c$")

ax.set_xticks([])
ax.set_yticks([])
for k in ("top", "right"):
    ax.spines[k].set_visible(False)
ax.set_ylabel("Altitude", fontsize=FS)

lane.set_ylim(-0.6, 1.0)
lane.axis("off")
for a, b in [(T_KICK, T_HO), (T_HO, T_END)]:
    lane.add_patch(FancyBboxPatch((a, -0.45), b - a, 0.9, boxstyle="round,pad=0,rounding_size=0.02",
                                  fc="#eef3f9", ec=THRUST, lw=0.8, mutation_aspect=12))
# dotted drop from the hand-off point on the curve to the join between the two law bars
fig.add_artist(ConnectionPatch(xyA=(T_HO, float(h(T_HO))), coordsA=ax.transData, xyB=(T_HO, 0.45),
                               coordsB=lane.transData, color=INK, lw=0.9, ls=(0, (1.2, 1.8)), zorder=2))
lane.text((T_KICK + T_HO) / 2, 0, "law 1", ha="center", va="center", fontsize=FS, color=THRUST)
lane.text((T_HO + T_END) / 2, 0, "law 2", ha="center", va="center", fontsize=FS, color=THRUST)
lane.text(2.06, 0.75, "Time (not to scale)", ha="right", va="bottom", fontsize=FS)

save(fig, "ascent_variables_b.png")
