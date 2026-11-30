"""Draft for review AN-1: Figures 7 and 8 (gravity turn, architecture and rotation)
merged into one altitude figure. Run from Tese/src with PYTHONPATH=. ; writes
fig/draft_ea_gravity_turn_altitude.png beside this script."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
from Plots.results_figures import _data, _style as st
from Plots.results_figures import extended_abstract as ea

FS = ea.FS
ROOT = "Output/results_matrix_chapter6_20261007"


def coast_mask(case, t):
    m = np.zeros(t.shape, bool)
    for t0, t1 in case.coast_intervals():
        m |= (t >= t0) & (t <= t1)
    return m


def draw(cases, out):
    entries = [(cases["gt_baseline"], st.ENV_COLORS["baseline"], "Baseline"),
               (cases["gt_apogee"], st.ACCENT, "Apogee check"),
               (cases["gt_norot"], st.ENV_COLORS["no_rotation"], "Non-rotating Earth")]
    with plt.rc_context({"axes.labelsize": FS, "xtick.labelsize": FS,
                         "ytick.labelsize": FS}):
        fig, ax = plt.subplots(figsize=(ea.COLUMN_IN, 2.40))
        for case, colour, label in entries:
            end = case.insertion_index()
            t, alt = st.thin(case.time[:end], case.alt_km[:end])
            coast = coast_mask(case, t)
            # Thrust solid, coast dashed; the samples either side of each switch
            # belong to both, so the two styles join without a gap.
            near = coast | np.r_[coast[1:], False] | np.r_[False, coast[:-1]]
            inner = coast & np.r_[False, coast[:-1]] & np.r_[coast[1:], False]
            ax.plot(t, np.where(inner, np.nan, alt), color=colour, linewidth=1.15,
                    label=label)
            ax.plot(t, np.where(near, alt, np.nan), color=colour, linewidth=1.15,
                    linestyle=(0, (3.0, 1.6)))
        ax.set_ylabel("Altitude [km]", labelpad=2)
        ax.set_xlabel("Time [s]", labelpad=2)
        ax.set_yticks([0, 250, 500])
        ax.set_xlim(0.0, None)
        st.tidy(ax, legend=False)
        fig.subplots_adjust(left=0.18, right=0.97, top=0.975, bottom=0.36)
        handles, labels = ax.get_legend_handles_labels()
        handles.append(Line2D([], [], color=st.INK, linewidth=1.15, linestyle=(0, (3.0, 1.6))))
        labels.append("Coast")
        fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=FS, frameon=False,
                   bbox_to_anchor=(0.5, 0.0), labelspacing=0.25, columnspacing=1.0,
                   handlelength=1.6)
        fig.savefig(out)
        plt.close(fig)
        print("wrote", out)


if __name__ == "__main__":
    st.use_thesis_style()
    cases = _data.load_many(["gt_baseline", "gt_apogee", "gt_norot"], root=ROOT)
    draw(cases, os.path.join(HERE, "fig", "draft_ea_gravity_turn_altitude.png"))
