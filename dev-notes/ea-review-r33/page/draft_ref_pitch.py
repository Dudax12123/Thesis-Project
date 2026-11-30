"""Draft for review: Figure 3 (ea_reference_profile) with the pitch and its linear-tangent fit in place of Mach.

Run from Tese/src with PYTHONPATH=. and FIG_OUT=<scratch dir>. The source function is patched in memory;
extended_abstract.py itself is not touched. Also redraws the current figure as base_*.png for comparison.
"""
import inspect
import os
import sys
import textwrap

from Plots.results_figures import _data, extended_abstract as ea, _style as st

st.use_thesis_style()
ROOT = os.path.join("Output", "results_matrix_chapter6_20261007")
cases = _data.load_many(["pmp_baseline"], root=ROOT)

src = textwrap.dedent(inspect.getsource(ea.ea_reference_profile))
REPL = [
    # the pitch over the second-stage burns replaces Mach
    ('        "mach": np.where(in_atm, case.mach[:end], np.nan),\n',
     '        "theta": np.where(in_burn, case.theta_deg[:end], np.nan),\n'),
    ('    series = {\n',
     '    burns = pn.burn_intervals(case, stage2_only=True)\n'
     '    in_burn = np.zeros(t.size, dtype=bool)\n'
     '    for b0, b1 in burns:\n'
     '        in_burn |= (t >= b0) & (t <= b1)\n'
     '    series = {\n'),
    ('    spec = {k: (c, lim) for k, _l, c, lim in sec63.PROFILE_AXES}\n',
     '    spec = {k: (c, lim) for k, _l, c, lim in sec63.PROFILE_AXES}\n'
     '    spec["theta"] = (sec63.OVERLAY_COLOURS["mach"], (0.0, 20.0 * 540.0 / 500.0))\n'),
    ('             "mach": "Mach"}', '             "theta": r"Pitch $\\theta$, second stage [deg]"}'),
    ('             "q": [0, 60], "mach": [0, 12]}', '             "q": [0, 60], "theta": [0, 20]}'),
    ('              "q": ("right", 1.075), "mach": ("right", 1.18)}', '              "q": ("right", 1.075), "theta": ("right", 1.18)}'),
    ('    for key in ("gamma", "accel", "q", "mach"):', '    for key in ("gamma", "accel", "q", "theta"):'),
    # the least-squares linear-tangent law over the first burn, dashed on the pitch axis
    ('    ax.spines["top"].set_visible(False)\n',
     '    long_burns = [b for b in burns if b[1] - b[0] >= sec63.MIN_FIT_S]\n'
     '    tf, fitted, rms = sec63._tangent_fit(case, *long_burns[0])\n'
     '    hosts["theta"].plot(tf, fitted, color=st.INK, linestyle="--", linewidth=1.0)\n'
     '    legend.append(Line2D([], [], color=st.INK, linestyle="--", linewidth=1.0,\n'
     '                         label=r"Linear tangent, fitted"))\n'
     '    print("tangent fit RMS %.3f deg" % rms)\n'
     '    ax.spines["top"].set_visible(False)\n'),
    ('    burns = pn.burn_intervals(case, stage2_only=True)\n    coasts', '    coasts'),
    ('    fig = plt.figure(figsize=(COLUMN_IN, 3.62))', '    fig = plt.figure(figsize=(COLUMN_IN, 3.80))'),
    ('    ax = fig.add_axes([0.150, 0.475, 0.670, 0.51])', '    ax = fig.add_axes([0.150, 0.500, 0.670, 0.485])'),
    ('    return st.save(fig, "ea_reference_profile.png")', '    return st.save(fig, "draft_ea_reference_profile.png")'),
]
for old, new in REPL:
    assert src.count(old) == 1, old
    src = src.replace(old, new)
ns = dict(vars(ea))
exec(src, ns)
ea.ea_reference_profile(cases)        # current figure, for comparison
os.replace(os.path.join(os.environ["FIG_OUT"], "ea_reference_profile.png"),
           os.path.join(os.environ["FIG_OUT"], "base_ea_reference_profile.png"))
ns["ea_reference_profile"](cases)
print("done")
