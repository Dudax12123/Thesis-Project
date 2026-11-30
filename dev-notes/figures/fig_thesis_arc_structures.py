"""Figure (thesis, Chapter 4): arc structure of the optimization architectures.

Compact variant of fig_architecture_arc_structures.py, taken from
fig_ea_arc_structures.py (C3 review, 2026-10-28). Same layout; it is drawn for one column of the
abstract (3.08 in), so the row names sit above their bars instead of beside
them, the stage-1 box opens every row (no separate stage-1 band), and the bars are
shorter in proportion. The segmented row (A) is the two-law schedule: one hand-off altitude, law 1
before it and law 2 after it. Every
label is 10 pt at the printed size. Review AG-4 (2026-10-24): the row names are
the abstract's architecture names, and the legend is one row.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from figstyle import use_thesis_style, save, INK, THRUST, COAST

STAGE1 = "#ececec"         # the first stage, common to every architecture

use_thesis_style()

FS = 10.2                  # every label, printed at the column width
W = 6.30                   # the thesis text width
K = W / 3.08               # the abstract layout stretched to it, labels unchanged
SH = 0.18                  # bar height
NAME_DY = 0.03             # gap between a row name and its bar
ROW = 0.28                 # row pitch: name + bar + gap

X0 = 0.03                  # lift-off
IGN = 0.86 * K                 # second-stage ignition
XE = 3.03 * K                  # right end of the longest bar
LX = 0.55                  # bars start here; the case letters sit to their left
TX = lambda x: LX + (x - X0) * (XE - LX) / (XE - X0)

# rows from the top: (name, [(x0, x1, kind)], impulse x or None)
ROWS = [
    ("B, C",
     [(IGN, 1.70 * K, "T"), (1.70 * K, 2.85 * K, "C"), (2.85 * K, XE, "T")], None),
    ("D", [(IGN, XE, "T")], None),
]
SEG_NAME = "A"
# One hand-off altitude, independent of staging (Section 5.1.1): here it falls inside
# stage 1, the first law flies up to it and the second law flies through MECO, the
# coast and the final burn. The laws are named on spans under the bar.
HANDS = (1.32 * K,)
SEG = [(IGN, 1.70 * K, "T"), (1.70 * K, 2.85 * K, "C"), (2.85 * K, XE, "T")]
SPANS = 0.26               # room under the segmented bar for the law spans

LEG = 0.26                 # height of the one legend row
FIRST = 0.38               # top of the figure to the first bar's bottom
H = 1.64
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def bar(x0, x1, y, kind):
    x0, x1 = TX(x0), TX(x1)
    ax.add_patch(Rectangle((x0, y), x1 - x0, SH,
                           fc=THRUST if kind == "T" else COAST,
                           ec=INK, lw=0.8, zorder=4))


def impulse(x, y):
    ax.plot([x, x], [y - 0.06, y + SH + 0.06], color=INK, lw=1.8, zorder=7)


def row(y, name, arcs, imp=None):
    """A row whose bar's bottom is at y, its name above it."""
    ax.text(X0, y + SH / 2, name, fontsize=FS, color=INK, ha="left", va="center")
    # the shared first stage opens every row, so no separate stage-1 band is needed
    ax.add_patch(Rectangle((LX, y), TX(IGN) - LX, SH, fc=STAGE1, ec=INK, lw=0.8, zorder=4))
    ax.text(0.5 * (LX + TX(IGN)), y + SH / 2, "stage 1", ha="center", va="center",
            fontsize=FS, color=INK, zorder=5)
    for x0, x1, kind in arcs:
        bar(x0, x1, y, kind)
    if imp is not None:
        impulse(imp, y)


PITCH = 0.46               # bar + the brackets under it


def spans(y, edges, labels):
    """Brackets under the bar whose bottom is at y, one per span between consecutive edges."""
    ys = y - 0.07
    for lab, (x0, x1) in zip(labels, zip(edges[:-1], edges[1:])):
        a, b = x0 + 0.02, x1 - 0.02
        ax.plot([a, b], [ys, ys], color=INK, lw=0.8, zorder=6)
        for xx in (a, b):
            ax.plot([xx, xx], [ys, ys + 0.05], color=INK, lw=0.8, zorder=6)
        ax.text(0.5 * (x0 + x1), ys - 0.03, lab, ha="center", va="top",
                fontsize=FS, color=INK, zorder=7)


# --- one row per arc structure -------------------------------------------
y = H - 0.04 - SH
row(y, SEG_NAME, SEG)
for xh in HANDS:
    ax.plot([TX(xh)] * 2, [y, y + SH], color=INK if xh < IGN else "white", lw=1.0,
            ls=(0, (2, 1.6)), zorder=6)
# A: hand-offs at altitudes, the last law flying both burns
spans(y, (LX,) + tuple(TX(h) for h in HANDS) + (XE,), ["law %d" % k for k in range(1, len(HANDS) + 2)])
# B, C and D: a gravity turn up to the end of stage 1, then the chosen law to the end
for name, arcs, imp in ROWS:
    y -= PITCH
    row(y, name, arcs, imp)
    spans(y, (LX, TX(IGN), XE), ["Gravity Turn", "Chosen Law"])


# --- legend, one row (review AG-4, 2026-10-24) -------------------------------
L1 = 0.06
ax.add_patch(Rectangle((X0, L1), 0.20, 0.14, fc=THRUST, ec=INK, lw=0.8))
ax.text(X0 + 0.25, L1 + 0.07, "thrust", fontsize=FS, color=INK, va="center")
ax.add_patch(Rectangle((1.35, L1), 0.20, 0.14, fc=COAST, ec=INK, lw=0.8))
ax.text(1.35 + 0.25, L1 + 0.07, "coast", fontsize=FS, color=INK, va="center")

save(fig, "architecture_arc_structures.png")
