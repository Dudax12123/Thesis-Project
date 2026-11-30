"""Figure (thesis, Chapter 5): the outer optimization loop and the inner simulation loop.

Horizontal counterpart of the Extended Abstract's fig_ea_optimisation_loop.py. The
optimizer (outer loop) proposes the design vector x and receives the cost J(x).
Inside each evaluation one ascent is flown: x branches into the free variables
left by the architecture and those added by the guidance law, the two meet in the
ascent, and its final state goes to the cost. The figure says nothing of how a
law steers; the definitions of x and J are in the caption. Every label 10 pt at
the printed width (6.3 in).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from figstyle import use_thesis_style, save, INK

use_thesis_style()

FS = 10.0
W, H = 6.30, 3.15
B0 = 0.62
fig = plt.figure(figsize=(W, H - B0))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(B0, H)
ax.axis("off")

PROC = "#dceafa"           # optimizer and cost
SHADE = "#f0f0f0"          # the simulation region
LH = 0.175                 # line height inside a box


def box(x0, x1, y0, y1, lines, fc=PROC):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                boxstyle="round,pad=0,rounding_size=0.05",
                                fc=fc, ec=INK, lw=0.8, zorder=3))
    n = len(lines)
    for i, s in enumerate(lines):
        y = 0.5 * (y0 + y1) + (0.5 * (n - 1) - i) * LH
        ax.text(0.5 * (x0 + x1), y, s, ha="center", va="center",
                fontsize=FS, color=INK, zorder=4)


def arrow(xy0, xy1):
    ax.annotate("", xy=xy1, xytext=xy0, zorder=5,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.9,
                                shrinkA=0, shrinkB=0, mutation_scale=9))


def text(x, y, s, **kw):
    kw.setdefault("ha", "center")
    kw.setdefault("va", "center")
    ax.text(x, y, s, fontsize=FS, color=INK, zorder=5, **kw)


YC = 1.60                                    # centre line of the main row
HB = 0.78                                    # height of the outer boxes
OPT = (0.04, 1.22)
REG = (1.72, 5.12)
COST = (5.62, 6.26)
RY = (0.95, 2.25)                            # the simulation region

box(OPT[0], OPT[1], YC - HB / 2, YC + HB / 2,
    ["Optimizer"])
box(COST[0], COST[1], YC - HB / 2, YC + HB / 2, ["Cost", r"$J(\mathbf{x})$"])

RY = (0.80, 2.50)
REG = (1.72, 5.12)
ax.add_patch(FancyBboxPatch((REG[0], RY[0]), REG[1] - REG[0], RY[1] - RY[0],
                            boxstyle="round,pad=0,rounding_size=0.06",
                            fc=SHADE, ec=INK, lw=0.8, ls=(0, (3, 2)), zorder=1))
text(0.5 * (REG[0] + REG[1]), RY[1] - 0.16,
     r"Inner loop: one ascent, flown with the values in $\mathbf{x}$")
BA = (1.62, 2.10)
BB = (1.10, 1.58)
BX = (2.10, 3.66)
box(*BX, *BA, ["Free variables of", "the architecture"], fc="white")
box(*BX, *BB, ["Variables added by", "the guidance law"], fc="white")
JX = 1.93
for yb in (0.5 * (BA[0] + BA[1]), 0.5 * (BB[0] + BB[1])):
    arrow((JX, yb), (BX[0], yb))
ax.plot([JX, JX], [0.5 * (BB[0] + BB[1]), 0.5 * (BA[0] + BA[1])], color=INK, lw=0.9, zorder=5)
ax.plot([OPT[1], JX], [YC, YC], color=INK, lw=0.9, zorder=5)
ax.plot([JX], [YC], "o", color=INK, ms=3, zorder=6)
text(0.5 * (OPT[1] + REG[0]), YC + 0.17, r"$\mathbf{x}$")


# the two blocks converge on the ascent, which is flown with both
MX = 3.80
AF = (3.98, 4.96)
yA, yB = 0.5 * (BA[0] + BA[1]), 0.5 * (BB[0] + BB[1])
for yb in (yA, yB):
    ax.plot([BX[1], MX], [yb, yb], color=INK, lw=0.9, zorder=5)
ax.plot([MX, MX], [yB, yA], color=INK, lw=0.9, zorder=5)
ax.plot([MX], [YC], "o", color=INK, ms=3, zorder=6)
box(*AF, YC - 0.31, YC + 0.31, ["Ascent", "flown"], fc="white")
arrow((MX, YC), (AF[0], YC))
ax.plot([AF[1], REG[1]], [YC, YC], color=INK, lw=0.9, zorder=5)

# the design vector enters, the final state leaves
arrow((REG[1], YC), (COST[0], YC))
text(0.5 * (REG[1] + COST[0]), YC + 0.17, "final")
text(0.5 * (REG[1] + COST[0]), YC - 0.17, "state")

# outer loop: the cost goes back to the optimizer
OY = 2.75
xc, xo = 0.5 * (COST[0] + COST[1]), 0.5 * (OPT[0] + OPT[1])
ax.plot([xc, xc], [YC + HB / 2, OY], color=INK, lw=0.9, zorder=5)
ax.plot([xc, xo], [OY, OY], color=INK, lw=0.9, zorder=5)
arrow((xo, OY), (xo, YC + HB / 2))
text(0.5 * (xc + xo), OY + 0.17,
     r"Outer loop: the cost $J$ and the next $\mathbf{x}$")

# what x and J are
save(fig, "optimization_loop.png")
