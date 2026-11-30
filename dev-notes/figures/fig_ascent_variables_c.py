"""Figure 5.2, version C: guidance, launcher and model variables on one ascent.

Plan: dev-notes/ch5-draft-2026-11-25/figure-5.2-plan.md. The upper panel is fig_ascent_variables_b.py (guidance,
plus the launch azimuth and the target inclination). Below it, on the same time axis, one block for the launcher
variables and one for the model and ambient variables: a diamond where a variable acts at one instant, a bar where
it acts over an interval. Values and kinds stay in the three variable trees. Drag is solid up to second-stage
ignition and dashed after it, where it is an option; lift is not simulated and is left out. Schematic, text at
10 pt for \\linewidth. Output: ascent_variables_c.png.
"""
import os

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))

# the upper panel is version B itself, run without its final save, so the two cannot drift
with open(os.path.join(HERE, "fig_ascent_variables_b.py"), encoding="utf-8") as f:
    src = f.read()
tail = 'save(fig, "ascent_variables_b.png")'
assert src.count(tail) == 1
exec(compile(src.replace(tail, ""), "fig_ascent_variables_b.py", "exec"))

W, H_TOP = 6.3, 3.48
H_LAUNCH, H_MODEL, GAP = 1.38, 1.14, 0.08
H = H_TOP + H_LAUNCH + H_MODEL + 2 * GAP
H_LOW = H - H_TOP

# move version B's two axes into the top H_TOP inches
fig.set_size_inches(W, H)
for a in (ax, lane):
    x0, y0, w, hh = a.get_position().bounds
    a.set_position([x0, (H_LOW + y0 * H_TOP) / H, w, hh * H_TOP / H])

# guidance variables that version B does not show
ax.plot([0.0], [float(h(0.0))], marker="o", ms=4.2, color=INK, zorder=5, clip_on=False)
ax.annotate(r"launch azimuth $\beta$", xy=(0.0, 0.0), xytext=(0.34, 0.015), ha="left", va="center",
            fontsize=FS, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=2, shrinkB=3), zorder=4)
for t in ax.texts:
    if t.get_text() == r"target $h_f$":
        t.set_text(r"target $h_f$, $i$")

T_65 = 0.52                      # the 65 km crossing, inside the stage-1 burn
T_SEP = T_MECO + 0.375 * (T_IGN - T_MECO)   # 3 s of the 8 s between cut-off and ignition

LAUNCH = dict(edge="#a8641a", fill="#fbecd9")
MODEL = dict(edge="#2f6b45", fill="#e2f0e6")
BARH = 0.22


def block(y0, height, title, pal):
    """One group below the trajectory; y is in inches from the block's bottom."""
    a = fig.add_axes([0.07, y0 / H, 0.91, height / H], sharex=ax)
    a.set_ylim(0, height)
    a.axis("off")
    a.axhline(height - 0.015, color=pal["edge"], lw=0.8)
    a.text(-0.075, (height - 0.03) / 2, title, rotation=90, ha="center", va="center", fontsize=FS,
           fontweight="bold", color=pal["edge"], clip_on=False, linespacing=1.0)
    for t in (0.0, T_65, T_MECO, T_IGN, T_C0, T_C1, T_END):
        a.plot([t, t], [0, height - 0.03], color="#d5dbe4", lw=0.6, zorder=0)
    return a


def point(a, t, y, text, pal, ha="left"):
    a.plot([t], [y], marker="D", ms=4.6, color=pal["edge"], zorder=4, clip_on=False)
    dx = {"left": 0.025, "right": -0.025, "center": 0.0}[ha]
    a.text(t + dx, y, text, ha=ha, va="center", fontsize=FS, color=INK, zorder=4,
           bbox=dict(fc="white", ec="none", pad=0.6))


def bar(a, t0, t1, y, text, pal, dashed=False):
    a.add_patch(Rectangle((t0, y - BARH / 2), t1 - t0, BARH, fc="white" if dashed else pal["fill"],
                          ec=pal["edge"], lw=0.8, ls=(0, (3, 2)) if dashed else "-", zorder=2))
    a.text((t0 + t1) / 2, y, text, ha="center", va="center", fontsize=FS, color=INK, zorder=3)


la = block(H_MODEL + GAP, H_LAUNCH, "Launcher", LAUNCH)
point(la, 0.0, 1.17, r"lift-off mass: $m_s$, $m_p$, $m_{PL}$, $m_F$", LAUNCH)
point(la, T_SEP, 1.17, "stage-1 structure dropped", LAUNCH)
point(la, T_65, 0.89, r"$m_F$ dropped", LAUNCH, ha="right")
point(la, T_MECO, 0.89, "cut-off at depletion", LAUNCH)
bar(la, 0.0, T_MECO, 0.56, r"stage 1: $F_T$, $I_{sp}$, $A_e$", LAUNCH)
bar(la, T_MECO, T_IGN, 0.56, "delays", LAUNCH)
bar(la, T_IGN, T_C0, 0.56, r"stage 2: $F_T$, $I_{sp}$", LAUNCH)
bar(la, T_C1, T_END, 0.56, r"$F_T$, $I_{sp}$", LAUNCH)
bar(la, 0.0, T_IGN, 0.21, r"reference area and drag coefficient: $A$, $C_D$", LAUNCH)
bar(la, T_IGN, T_END, 0.21, "on stage 2: optional", LAUNCH, dashed=True)

mo = block(0.0, H_MODEL, "Model and\nambient", MODEL)
point(mo, 0.0, 0.89, r"site: $\phi_0$, $h_0$", MODEL)
point(mo, T_65, 0.89, "atmosphere exit, 65 km", MODEL)
bar(mo, 0.0, T_IGN, 0.56, r"atmosphere: $\rho_0$, $p_0$, $h_s$", MODEL)
bar(mo, T_IGN, T_END, 0.56, "drag: optional", MODEL, dashed=True)
bar(mo, 0.0, T_END, 0.21, r"planet $\mu$, $R_E$ (gravity); rotation $\omega_E$ (Coriolis, centrifugal)", MODEL)

p = save(fig, "ascent_variables_c.png")
im = plt.imread(p)
w_in = im.shape[1] / 300.0
print("printed scale %.3f -> labels at %.1f pt, %.2f in tall" % (6.3 / w_in, FS * 6.3 / w_in,
                                                                  im.shape[0] / 300.0 * 6.3 / w_in))
