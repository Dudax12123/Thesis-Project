"""Draft for review: a one-column copy of thesis fig:vacuum_coast_bound for §4.1 (item R-1).

Run from Tese/src with PYTHONPATH=. and FIG_OUT=<scratch dir>. Nothing in the code repo is touched;
on approval this becomes ea_vacuum_coast_bound() in Plots/results_figures/extended_abstract.py.
"""
import os

import matplotlib.pyplot as plt
import numpy as np

from Plots.results_figures import _data, _panels as pn, _style as st
from Plots.results_figures.extended_abstract import COLUMN_IN, FS

st.use_thesis_style()
ROOT = os.path.join("Output", "results_matrix_chapter6_20261007")
cases = _data.load_many(["pmp_vacuum", "pmp_vacuum_c3500"], root=ROOT)


def ea_vacuum_coast_bound(cases):
    """The drag-free reference at the 2000 s and 3500 s coast bounds, altitude
    against downrange, in one column: the chapter's figure with its legend moved
    below the axes and the downrange in thousands of kilometres."""
    names = ("pmp_vacuum", "pmp_vacuum_c3500")
    missing = _data.missing_from(cases, *names)
    if missing:
        print("missing", missing)
        return None
    fig, ax = plt.subplots(figsize=(COLUMN_IN, 2.55))
    styles = (("pmp_vacuum", "Coast bound 2000 s (reported)", st.REFERENCE),
              ("pmp_vacuum_c3500", "Coast bound 3500 s", st.ACCENT))
    for name, label, colour in styles:
        case = cases[name]
        _t, s_km, h_km = pn.to_insertion(case, case.downrange_km, case.alt_km)
        ax.plot(s_km / 1e3, h_km, color=colour, linewidth=1.15, label=label)

    case = cases["pmp_vacuum_c3500"]
    t, s_km, h_km = pn.to_insertion(case, case.downrange_km, case.alt_km)
    after = t > case.t_meco
    i = int(np.argmin(np.where(after, h_km, np.inf)))
    ax.plot(s_km[i] / 1e3, h_km[i], "o", color=st.ACCENT, markersize=4.0, zorder=4)
    ax.annotate("lowest point\n%.1f km" % h_km[i], xy=(s_km[i] / 1e3, h_km[i]),
                xytext=(0.215, 0.165), textcoords="axes fraction",
                fontsize=FS, color=st.ACCENT, ha="left", va="bottom", linespacing=1.0,
                arrowprops={"arrowstyle": "-", "color": st.ACCENT,
                            "linewidth": 0.7, "shrinkA": 1, "shrinkB": 3})
    target = case.row.get("target_alt_km")
    if target is not None:
        ax.axhline(target, color=st.GREY, linestyle="--", linewidth=0.8,
                   label="Target orbit, %.0f km" % target)
    ax.axhline(0.0, color=st.INK, linewidth=0.8)
    ax.set_xlabel(r"Downrange [$10^3$ km]", fontsize=FS, labelpad=2)
    ax.set_ylabel("Altitude [km]", fontsize=FS, labelpad=2)
    ax.set_yticks([0, 250, 500])
    ax.tick_params(labelsize=FS)
    st.tidy(ax, legend=False)
    fig.subplots_adjust(left=0.18, right=0.97, top=0.97, bottom=0.44)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=1, fontsize=FS, frameon=False,
               bbox_to_anchor=(0.5, 0.0), labelspacing=0.25, handlelength=1.6)
    return st.save(fig, "ea_vacuum_coast_bound.png")


ea_vacuum_coast_bound(cases)
