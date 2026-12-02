"""Figure: every pair of laws each ascent case flies, and the pairs two or more cases share (Section 5.4.7).

Columns: first-stage law (open-loop only, Section 5.4.1); rows: second-stage law. A tile is one case
flying that pair. Outlined cells are shared. 10 pt text at \linewidth. Output ascent_case_combinations.png.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

from figstyle import use_thesis_style, save, INK

use_thesis_style()
FS = 10.2
COL = {"A": "#4f77b3", "B": "#3f8a5f", "C": "#7b5ea7", "D1": "#c98a1b", "D2": "#b5523b"}
ST1 = ["Gravity\nTurn", "Constant\nPitch Rate", "Linear\nTangent", "Bilinear\nTangent", "Exponential\nPitch"]
ST2 = ["Gravity Turn", "Constant Pitch Rate", "Linear Tangent", "Bilinear Tangent", "Exponential Pitch",
       "Apollo Guidance", "Powered Explicit", "Optimal Control"]
GROUPS = [("Open-Loop", 0, 4), ("Closed-Loop", 5, 6)]
CELL = {(r, 0): ["A", "B"] for r in range(7)}
CELL[(7, 0)] = ["C", "D1", "D2"]
CELL.update({(7, c): ["C"] for c in range(1, 5)})

W, H = 6.30, 4.62
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")


def t(x, y, s, **k):
    k.setdefault("ha", "center")
    ax.text(x, y, s, fontsize=FS, va="center", color=k.pop("color", INK), zorder=9, linespacing=1.05, **k)


def tile(x, y, w, h, key):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05",
                                fc=COL[key], ec="none", zorder=4))
    t(x + w / 2, y + h / 2 - .005, key, color="white", fontweight="bold")


X0, X1 = 1.78, W - .05
cw = [1.18] + [(X1 - X0 - 1.18) / 4] * 4
RH, TOP, GAP = .345, H - .80, .10
xs = [X0 + sum(cw[:i]) for i in range(5)]
ys, y = [], TOP
for r in range(8):
    y -= (GAP if r in (5, 7) else 0) + RH
    ys.append(y)

t((X0 + X1) / 2, H - .13, "First-Stage Law", fontweight="bold")
t(.36, H - .52, "Second-\nStage Law", fontweight="bold", ha="left") if False else t(.08, H - .52, "Second-Stage Law", fontweight="bold", ha="left")
ax.plot([X0 + .03, X1 - .03], [H - .26] * 2, color="#b9b9b9", lw=.9)
for c in range(5):
    t(xs[c] + cw[c] / 2, H - .52, ST1[c])
for r in range(8):
    t(.36 if r < 7 else .36, ys[r] + RH / 2, ST2[r], ha="left")
for name, a, b in GROUPS:
    y1, y0 = ys[a] + RH - .04, ys[b] + .04
    ax.plot([.28, .28], [y0, y1], color="#999999", lw=1.2)
    ax.text(.14, (y0 + y1) / 2, name, fontsize=FS, rotation=90, ha="center", va="center", color="#555555")
for r in range(8):
    for c in range(5):
        x, yy, w, h = xs[c] + .025, ys[r] + .02, cw[c] - .05, RH - .04
        ks = CELL.get((r, c))
        ax.add_patch(FancyBboxPatch((x, yy), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                    fc="#f4f4f4" if not ks else "white", ec="#e0e0e0", lw=.7, zorder=2))
        if not ks:
            continue
        if len(ks) > 1:
            ax.add_patch(FancyBboxPatch((x, yy), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                        fc="none", ec=INK, lw=1.5, zorder=6))
        p, g = .04, .04
        tw = (w - 2 * p - g * (len(ks) - 1)) / len(ks)
        for i, k in enumerate(ks):
            tile(x + p + i * (tw + g), yy + p, tw, h - 2 * p, k)

# legend: what separates the cases that share a pair
LEG = [[("A", "Coast"), ("B", "No Coast"), ("C", "Coast")],
       [("D1", "Coast, Rotating Earth"), ("D2", "Coast, No Atmosphere")]]
yl = ys[-1] - .34
for row, pos in zip(LEG, ([.08, 1.30, 2.80], [.08, 2.80])):
    for (k, s), x in zip(row, pos):
        tile(x, yl - .115, .34, .23, k)
        t(x + .44, yl, s, ha="left")
    yl -= .32
ax.add_patch(FancyBboxPatch((4.10, ys[-1] - .34 - .115), .34, .23, boxstyle="round,pad=0,rounding_size=0.05",
                            fc="white", ec=INK, lw=1.5))
t(4.54, ys[-1] - .34, "Shared by Cases", ha="left")
p = save(fig, "ascent_case_combinations.png")
print("labels at %.1f pt" % (FS * 6.30 / (plt.imread(p).shape[1] / 300.0)))
