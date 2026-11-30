r"""F-1 round 2 (user's edited version): in the abstract copy only, thinner vectors, the crust band
along the whole surface arc, and the launch-site label in black. Keeps CRLF."""
p = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\figures\fig_angle_conventions.py"
s = open(p, encoding="utf-8", newline="").read().replace("\r\n", "\n")
R = [
 ("FL = 10 if ABSTRACT else 12  # vector and angle labels\n",
  "FL = 10 if ABSTRACT else 12  # vector and angle labels\n"
  "# vector line widths and head sizes; the abstract copy draws them thinner\n"
  "VW, VH = (1.1, 10) if ABSTRACT else (1.7, 13)\n"
  "TW, TH = (1.3, 11) if ABSTRACT else (2.0, 14)\n"),
 ("th = np.linspace(np.deg2rad(48), np.deg2rad(120), 300)",
  "# the abstract copy runs the crust band along the whole drawn surface\n"
  "th = np.linspace(np.deg2rad(5 if ABSTRACT else 48), np.deg2rad(150 if ABSTRACT else 120), 300)"),
 ('"launch site", fontsize=FS, color=GREY,', '"launch site", fontsize=FS, color=INK if ABSTRACT else GREY,'),
 ("arrow(ax, P, v, color=INK, lw=1.7, scale=13)", "arrow(ax, P, v, color=INK, lw=VW, scale=VH)"),
 ("arrow(ax, P, ft, color=THRUST, lw=2.0, scale=14, zorder=6)", "arrow(ax, P, ft, color=THRUST, lw=TW, scale=TH, zorder=6)"),
 ("arrow(ax, P, 0.90 * unit(v_dir + 180), color=AMBER, lw=1.7, scale=13)", "arrow(ax, P, 0.90 * unit(v_dir + 180), color=AMBER, lw=VW, scale=VH)"),
 ("arrow(ax, P, 0.90 * unit(v_dir + 90), color=GREEN, lw=1.7, scale=13)", "arrow(ax, P, 0.90 * unit(v_dir + 90), color=GREEN, lw=VW, scale=VH)"),
 ("arrow(ax, P, 0.78 * unit(DELTA + 180), color=INK, lw=1.7, scale=13)", "arrow(ax, P, 0.78 * unit(DELTA + 180), color=INK, lw=VW, scale=VH)"),
]
for a, b in R:
    assert s.count(a) == 1, ("missing/dup", a[:70])
    s = s.replace(a, b)
open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n"))
print("ok")
