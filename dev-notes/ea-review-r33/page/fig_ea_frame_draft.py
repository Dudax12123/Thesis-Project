r"""Draft of an abstract-only column-width variant of dev-notes/figures/fig_angle_conventions.py.

Same drawing; figure size cut to one abstract column, every label at 10 pt, the sign note moved to
the caption. Prints the width it lands at and the scale LaTeX applies at width=\linewidth.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\figures"
os.environ["FIG_OUT"] = os.path.join(HERE, "fig")
sys.path.insert(0, FIGS)
W, H = float(sys.argv[1]), float(sys.argv[2])

src = open(os.path.join(FIGS, "fig_angle_conventions.py"), encoding="utf-8").read()
subs = [
    ("FS = 11", "FS = 10"),
    ("figsize=(6.2, 4.7)", f"figsize=({W}, {H})"),
    ("fontsize=12", "fontsize=10"),
    ('save(fig, "angle_conventions.png")', 'save(fig, "ea_frame.png")'),
    # at column width the labels crowd the drawing: open the angles, drop r (= R_E + h),
    # move the launch-site label below the crust and the velocity label clear of its tip
    ("GAM, THE = 31.0, 47.0", "GAM, THE = 26.0, 50.0"),
    ('ax.text((2.85 * u)[0] - 0.26 * perp[0], (2.85 * u)[1] - 0.26 * perp[1], "$r$"', 'None and ax.text(0, 0, ""'),
    ('ax.text(L[0] + 0.06, L[1] - 0.10, "launch site"', 'ax.text(L[0] - 0.05, L[1] - 0.30, "launch site"'),
    (r'ax.text(P[0] + v[0] - 0.10, P[1] + v[1] - 0.12, r"$\vec{v}$"', r'ax.text(P[0] + v[0] - 0.05, P[1] + v[1] - 0.22, r"$\vec{v}$"'),
    ("angle_arc(ax, P, 0.78, v_dir, b_dir", "angle_arc(ax, P, 1.00, v_dir, b_dir"),
    ("lab_scale=0.70, fontsize=10, lw=1.2", "lab_scale=1.16, fontsize=10, lw=1.2"),
    ("angle_arc(ax, P, 1.22, HOR, b_dir", "angle_arc(ax, P, 1.45, HOR, b_dir"),
    # theta's bisector falls on v at these angles: label it off the bisector, below v
    ('color=GREY, label=r"$\\theta$",', 'color=GREY, label=None,'),
    ("# --- forces ---",
     "_t = P + 1.66 * unit(HOR + 11)\n"
     "ax.text(_t[0], _t[1], r'$\\theta$', color=GREY, fontsize=10, ha='center', va='center')\n"
     "# --- forces ---"),
]
for a, b in subs:
    assert a in src, a
    src = src.replace(a, b)
i, j = src.index("note(ax, 2.24"), src.index("ax.set_xlim")
src = src[:i] + src[j:]
src = src.replace("ax.set_xlim(-1.62, 4.05)", "ax.set_xlim(-1.62, 3.55)")
exec(compile(src, "fig_ea_frame", "exec"), {"__name__": "__main__"})

from PIL import Image  # noqa: E402
im = Image.open(os.path.join(HERE, "fig", "ea_frame.png"))
w_in = im.size[0] / 300
col_in = (160 - 0.3514 * 10) / 2 / 25.4
print(f"png {im.size}, {w_in:.2f} in wide; column {col_in:.2f} in; scale {col_in / w_in:.2f}; 10 pt prints at {10 * col_in / w_in:.1f} pt")
