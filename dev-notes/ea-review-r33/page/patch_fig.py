r"""Add --abstract to dev-notes/figures/fig_angle_conventions.py (F-1). Keeps CRLF."""
p = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\figures\fig_angle_conventions.py"
s = open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
R = [
 ('in Section 2.4.2.\n"""\nimport numpy as np',
  "in Section 2.4.2.\n\n--abstract draws the Extended Abstract's copy, ea_frame.png (fig:frame in its Section 2.1), at\n"
  "one column's width with every label at 10 pt: the angles open slightly so their labels clear the\n"
  "arrows, the r label is dropped (the caption gives r = R_E + h) and the sign note moves to the\n"
  'caption.\n"""\nimport sys\n\nimport numpy as np'),
 ("use_thesis_style()\n", 'use_thesis_style()\nABSTRACT = "--abstract" in sys.argv\n'),
 ("GAM, THE = 31.0, 47.0 ", "GAM, THE = (26.0, 50.0) if ABSTRACT else (31.0, 47.0)"),
 ("FS = 11\n", "# The abstract's column is 7.8 cm and the copy prints at ~1.09 of its drawn size.\n"
               "FS = 10 if ABSTRACT else 11\nFL = 10 if ABSTRACT else 12  # vector and angle labels\n"),
 ("fig, ax = plt.subplots(figsize=(6.2, 4.7))", "fig, ax = plt.subplots(figsize=(3.4, 2.6) if ABSTRACT else (6.2, 4.7))"),
 ('ax.text((2.85 * u)[0] - 0.26 * perp[0], (2.85 * u)[1] - 0.26 * perp[1], "$r$", color=GREY, fontsize=FS,\n        ha="center", va="center")',
  'if not ABSTRACT:\n    ax.text((2.85 * u)[0] - 0.26 * perp[0], (2.85 * u)[1] - 0.26 * perp[1], "$r$", color=GREY,\n            fontsize=FS, ha="center", va="center")'),
 ('ax.text(L[0] + 0.06, L[1] - 0.10, "launch site"',
  'ax.text(L[0] + (-0.05 if ABSTRACT else 0.06), L[1] - (0.30 if ABSTRACT else 0.10), "launch site"'),
 (r'ax.text(P[0] + v[0] - 0.10, P[1] + v[1] - 0.12, r"$\vec{v}$", fontsize=12,',
  'ax.text(P[0] + v[0] - (0.05 if ABSTRACT else 0.10), P[1] + v[1] - (0.22 if ABSTRACT else 0.12),\n'
  r'        r"$\vec{v}$", fontsize=FL,'),
 ('angle_arc(ax, P, 0.78, v_dir, b_dir, color=ACCENT, label=r"$' '\\' 'alpha$",\n          lab_scale=0.70, fontsize=12, lw=1.2)',
  'angle_arc(ax, P, 1.00 if ABSTRACT else 0.78, v_dir, b_dir, color=ACCENT, label=r"$' '\\' 'alpha$",\n'
  '          lab_scale=1.16 if ABSTRACT else 0.70, fontsize=FL, lw=1.2)'),
 ("lab_scale=1.40, fontsize=12)", "lab_scale=1.40, fontsize=FL)"),
 ('angle_arc(ax, P, 1.22, HOR, b_dir, color=GREY, label=r"$' '\\' 'theta$",\n          lab_scale=1.15, fontsize=12, lw=0.8)',
  'angle_arc(ax, P, 1.45 if ABSTRACT else 1.22, HOR, b_dir, color=GREY,\n'
  '          label=None if ABSTRACT else r"$' '\\' 'theta$", lab_scale=1.15, fontsize=FL, lw=0.8)\n'
  "if ABSTRACT:  # the bisector falls on v at these angles: label theta below v\n"
  "    tl = P + 1.66 * unit(HOR + 11)\n"
  '    ax.text(tl[0], tl[1], r"$' '\\' 'theta$", color=GREY, fontsize=FL, ha="center", va="center")'),
 ('r"$F_T$", fontsize=12', 'r"$F_T$", fontsize=FL'),
 ('r"$F_D$", fontsize=12', 'r"$F_D$", fontsize=FL'),
 ('r"$F_L$", fontsize=12', 'r"$F_L$", fontsize=FL'),
 ('r"$F_g$", fontsize=12', 'r"$F_g$", fontsize=FL'),
 ("note(ax, 2.24, 1.90,", "if not ABSTRACT:\n  note(ax, 2.24, 1.90,"),
 ('ax.set_xlim(-1.62, 4.05)\nax.set_ylim(0.32, 4.52)\nsave(fig, "angle_conventions.png")',
  'ax.set_xlim(-1.62, 3.55 if ABSTRACT else 4.05)\nax.set_ylim(0.32, 4.52)\n'
  'save(fig, "ea_frame.png" if ABSTRACT else "angle_conventions.png")'),
]
for a, b in R:
    assert s.count(a) == 1, ("missing/dup", a[:70])
    s = s.replace(a, b)
assert "fontsize=12" not in s and "\r" not in s
open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n"))
print("ok")
