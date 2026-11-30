"""Chapter 5, Section 5.3: from the variables of a simulation to the design vector.

design_vector_reduction.png: a funnel of narrowing, deepening bands (all variables, free
variables, variables left to the optimizer) that ends in the design vector x. What leaves the
funnel (a minus), or joins it (a plus), is a side note on the right. A dashed frame holds what
the ascent case decides. Below, the size of x picks the search method.

Blue is what reaches x; grey is what is set and leaves. Text at 10 pt for \\linewidth (6.3 in);
the page is saved at its drawn size (see fig_capability_trees.py).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Polygon
from matplotlib.path import Path

from figstyle import use_thesis_style, save

use_thesis_style()
plt.rcParams["font.size"] = 10
plt.rcParams["savefig.bbox"] = None

W, H = 6.25, 4.34
INK, SOFT = "#000000", "#404040"
BLUE, GREY = "#2f5d9a", "#8a8f98"
BANDS = ("#e8edf6", "#d6e1f2", "#c2d3ed")      # deeper as the set narrows
DESIGN = BLUE

CX = 1.96                                       # axis of the funnel
Y_TOP, Y_BOT = 0.03, 3.00                       # the funnel's sides are straight between these
HW_TOP, HW_BOT = 1.91, 1.29                     # half-widths there
NX = 4.10                                       # left edge of the side notes
LH = 0.175


def half(y):
    return HW_TOP + (HW_BOT - HW_TOP) * (y - Y_TOP) / (Y_BOT - Y_TOP)


def rounded_polygon(pts, r):
    """Closed path through pts with each corner rounded over a length r."""
    verts, codes = [], []
    n = len(pts)
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]

        def toward(a, b):
            d = ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
            return (a[0] + (b[0] - a[0]) * r / d, a[1] + (b[1] - a[1]) * r / d)
        a, b = toward(p1, p0), toward(p1, p2)
        verts += [a, p1, b]
        codes += [Path.MOVETO if i == 0 else Path.LINETO, Path.CURVE3, Path.CURVE3]
    verts.append(verts[0]); codes.append(Path.CLOSEPOLY)
    return Path(verts, codes)


def lines_at(ax, x, ym, title, lines=(), ha="center", tc=INK, sc=SOFT):
    y = ym - LH * len(lines) / 2
    ax.text(x, y, title, ha=ha, va="center", fontweight="bold", color=tc, zorder=5)
    for i, s in enumerate(lines, 1):
        ax.text(x, y + i * LH, s, ha=ha, va="center", color=sc, zorder=5)


def band(ax, y0, y1, fc, title, lines):
    pts = [(CX - half(y0), y0), (CX + half(y0), y0), (CX + half(y1), y1), (CX - half(y1), y1)]
    ax.add_patch(PathPatch(rounded_polygon(pts, 0.09), fc=fc, ec="none", zorder=2))
    lines_at(ax, CX, (y0 + y1) / 2, title, lines)


def note(ax, ym, title, lines, color):
    h = LH * (len(lines) + 1) + 0.04
    ax.add_patch(FancyBboxPatch((NX, ym - h / 2), 0.045, h, boxstyle="round,pad=0,rounding_size=0.02",
                                fc=color, ec="none", zorder=3))
    lines_at(ax, NX + 0.12, ym, title, lines, ha="left")


R = 0.09                                        # radius of the signs


def node(ax, y, color, plus):
    """A minus or plus on the funnel's axis, tied to its side note by a straight rule."""
    ax.plot([CX + R, NX - 0.02], [y, y], color=color, lw=1.1, zorder=1)
    ax.add_patch(Circle((CX, y), R, fc="white", ec=color, lw=1.4, zorder=3))
    ax.plot([CX - 0.048, CX + 0.048], [y, y], color=color, lw=1.6, zorder=4)
    if plus:
        ax.plot([CX, CX], [y - 0.048, y + 0.048], color=color, lw=1.6, zorder=4)


def arrow_down(ax, y_from, y_to):
    ax.annotate("", xy=(CX, y_to), xytext=(CX, y_from), zorder=2.5,
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.4, shrinkA=0, shrinkB=0,
                                mutation_scale=9))


def flow(ax, y_from, y_node, y_to):
    """The arrow from one block to the next, passing through the sign between them."""
    ax.plot([CX, CX], [y_from, y_node - R], color=BLUE, lw=1.4, solid_capstyle="butt", zorder=2.5)
    arrow_down(ax, y_node + R, y_to)


fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
ax.set_xlim(0, W); ax.set_ylim(H, 0)

# --- the funnel -----------------------------------------------------------
band(ax, Y_TOP, 0.48, BANDS[0], "All the variables of a simulation",
     ["model and ambient, launcher, guidance"])
band(ax, 0.90, 1.35, BANDS[1], "Free variables: the inputs",
     ["e.g. target altitude, guidance law, kick profile"])
band(ax, 2.55, Y_BOT, BANDS[2], "Left to the optimizer",
     ["e.g. pitch-over angle, coast duration"])

# --- what the ascent case decides: one frame round all of it --------------
ax.add_patch(FancyBboxPatch((0.03, 1.40), 6.19, 1.66, boxstyle="round,pad=0,rounding_size=0.10",
                            fc="none", ec=BLUE, lw=1.0, ls=(0, (4, 2.5)), zorder=1))
for i, word in enumerate(("Decided by the", "ascent case")):
    ax.text(0.13, 1.60 + i * LH, word, ha="left", va="center", fontweight="bold", color=BLUE,
            zorder=6)

Y1, Y2, YP = 0.68, 1.69, 2.21
node(ax, Y1, GREY, False)
node(ax, Y2, GREY, False)
node(ax, YP, BLUE, True)
flow(ax, 0.48, Y1, 0.90)
ax.plot([CX, CX], [1.35, Y2 - R], color=BLUE, lw=1.4, solid_capstyle="butt", zorder=2.5)
flow(ax, Y2 + R, YP, 2.55)
arrow_down(ax, Y_BOT, 3.20)

note(ax, Y1, "Constants", ["set by the simulator, e.g.", "spherical Earth, Falcon 9"], GREY)
note(ax, Y2, "Defined variables", ["by choice or from the literature"], GREY)
note(ax, YP, "From the guidance law", ["its constants or costates, if any"], BLUE)

# --- the design vector ----------------------------------------------------
ax.add_patch(FancyBboxPatch((CX - 0.95, 3.20), 1.90, 0.34,
                            boxstyle="round,pad=0,rounding_size=0.17", fc=DESIGN, ec="none", zorder=2))
ax.text(CX, 3.37, r"Design vector $\mathbf{x}$", ha="center", va="center", fontweight="bold",
        color="white", zorder=5)

# --- its size picks the search -------------------------------------------
XL, XR = 1.42, 4.60
for x1 in (XL, XR):
    d = 1 if x1 > CX else -1
    path = Path([(CX, 3.54), (CX, 3.66), (CX, 3.66), (CX + d * 0.11, 3.66),
                 (x1 - d * 0.11, 3.66), (x1, 3.66), (x1, 3.77), (x1, 3.78)],
                [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3,
                 Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO])
    ax.add_patch(PathPatch(path, fc="none", ec=BLUE, lw=1.4, zorder=1))
    ax.annotate("", xy=(x1, 3.84), xytext=(x1, 3.75), zorder=3,
                arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=1.4, shrinkA=0, shrinkB=0,
                                mutation_scale=9))
ax.text(XL - 0.10, 3.74, "1 or 2 variables", ha="right", va="center", color=INK)
ax.text(XR + 0.10, 3.74, "3 or more", ha="left", va="center", color=INK)

for x0, w, title, sub in ((0.12, 2.60, "Grid search", "with Brent refinement"),
                          (3.30, 2.60, "Particle swarm", "then an optional local refinement")):
    ax.add_patch(FancyBboxPatch((x0, 3.86), w, 0.45, boxstyle="round,pad=0,rounding_size=0.08",
                                fc="white", ec=BLUE, lw=1.0, zorder=2))
    lines_at(ax, x0 + w / 2, 4.085, title, [sub])

save(fig, "design_vector_reduction.png")
