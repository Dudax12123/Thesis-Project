"""Figure (Extended Abstract): arc structure of the optimisation architectures.

Abstract-only variant of fig_architecture_arc_structures.py (review item F-1,
2026-10-22). The thesis figure is unchanged. It is drawn for one column of the
abstract (3.08 in), so the row names sit above their bars instead of beside
them, the stage-1 box opens every row (no separate stage-1 band), and the bars are
shorter in proportion. The segmented row shows the one schedule the abstract flies,
gravity turn handing over to PEG, each law named inside its thrust arc. Every
label is 10 pt at the printed size.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

import figstyle
figstyle.OUT_DIR = 'C:/Users/eduar/AppData/Local/Temp/claude/C--Users-eduar-Desktop-Tese-Code-Thesis-Project/53c90b03-5687-44ab-b10d-3e0c6c2951fa/scratchpad/eareview\\fig_space'
from figstyle import use_thesis_style, save, INK, THRUST, COAST

STAGE1 = "#ececec"         # the first stage, common to every architecture

use_thesis_style()

FS = 10.0                  # every label, printed at the column width
W = 3.08                   # one column of the abstract
SH = 0.22                  # bar height
NAME_DY = 0.05             # gap between a row name and its bar
ROW = 0.53                 # row pitch: name + bar + gap

X0 = 0.03                  # lift-off
IGN = 0.86                 # second-stage ignition
XE = 3.03                  # right end of the longest bar

# rows from the top: (name, [(x0, x1, kind)], impulse x or None)
ROWS = [
    ("Apogee check", [(IGN, 1.75, "T"), (1.75, 2.85, "C")], 2.85),
    ("Coast parameter and indirect optimal control",
     [(IGN, 1.70, "T"), (1.70, 2.85, "C"), (2.85, XE, "T")], None),
    ("Direct insertion", [(IGN, 2.62, "T")], None),
]
SEG_NAME = "Segmented guidance"
HAND = 1.80                # hand-off inside the first thrust arc
SEG = [(IGN, 2.20, "T"), (2.20, 2.85, "C"), (2.85, XE, "T")]

LEG = 0.26                 # height of the one legend row
FIRST = 0.46               # top of the figure to the first bar's bottom
H = FIRST + ROW * len(ROWS) + 0.04 + 0.08 + LEG + 0.04
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")


def bar(x0, x1, y, kind):
    ax.add_patch(Rectangle((x0, y), x1 - x0, SH,
                           fc=THRUST if kind == "T" else COAST,
                           ec=INK, lw=0.8, zorder=4))


def impulse(x, y):
    ax.plot([x, x], [y - 0.06, y + SH + 0.06], color=INK, lw=1.8, zorder=7)


def row(y, name, arcs, imp=None):
    """A row whose bar's bottom is at y, its name above it."""
    ax.text(X0, y + SH + NAME_DY, name, fontsize=FS, color=INK, ha="left", va="bottom")
    # the shared first stage opens every row, so no separate stage-1 band is needed
    ax.add_patch(Rectangle((X0, y), IGN - X0, SH, fc=STAGE1, ec=INK, lw=0.8, zorder=4))
    ax.text(0.5 * (X0 + IGN), y + SH / 2, "stage 1", ha="center", va="center",
            fontsize=FS, color=INK, zorder=5)
    for x0, x1, kind in arcs:
        bar(x0, x1, y, kind)
    if imp is not None:
        impulse(imp, y)


y_top = H - FIRST + ROW     # the loop steps down one row before drawing

# --- one row per arc structure -------------------------------------------
y = y_top
bars_y = []
for name, arcs, imp in ROWS:
    y -= ROW
    row(y, name, arcs, imp)
    bars_y.append(y)

# a rule between the single-law architectures and the segmented mode
rule = y - 0.06
ax.plot([X0, XE], [rule, rule], color=INK, lw=0.9, zorder=3)

y -= ROW + 0.04
row(y, SEG_NAME, SEG)
ax.plot([HAND, HAND], [y, y + SH], color="white", lw=1.0, ls=(0, (2, 1.6)), zorder=6)
for x0, x1, lab in ((IGN, HAND, "gravity turn"), (HAND, 2.20, "PEG")):
    ax.text(0.5 * (x0 + x1), y + SH / 2, lab, ha="center", va="center",
            fontsize=FS, color="white", zorder=7)
y_seg = y


# --- legend, two rows --------------------------------------------------------
L1 = 0.06
ax.add_patch(Rectangle((X0, L1), 0.20, 0.14, fc=THRUST, ec=INK, lw=0.8))
ax.text(X0 + 0.25, L1 + 0.07, "thrust", fontsize=FS, color=INK, va="center")
ax.add_patch(Rectangle((0.78, L1), 0.20, 0.14, fc=COAST, ec=INK, lw=0.8))
ax.text(0.78 + 0.25, L1 + 0.07, "coast", fontsize=FS, color=INK, va="center")
ax.plot([1.58, 1.58], [L1 - 0.02, L1 + 0.16], color=INK, lw=1.8)
ax.text(1.66, L1 + 0.07, "impulsive burn", fontsize=FS, color=INK, va="center")

save(fig, "ea_architecture_arc_structures.png")
