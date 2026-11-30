"""Review R24 (space): draft three abstract figures with smaller legends and a
shorter segmented plot. Patches the functions' source from extended_abstract.py
and runs them into fig_space/; extended_abstract.py itself is not touched."""
import os
import sys

H = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src"
OUT = os.path.join(H, "fig_space")
os.environ["FIG_OUT"] = OUT
sys.path.insert(0, SRC)

from Plots.results_figures import extended_abstract as ea  # noqa: E402
from Plots.results_figures import _data, _style as st  # noqa: E402
from Plots.results_figures.make_all import ALL_CASES  # noqa: E402

P = os.path.join(SRC, "Plots", "results_figures", "extended_abstract.py")
src = open(P, encoding="utf-8").read()


def func(name):
    i = src.index("def %s(" % name)
    j = src.find("\n\n\ndef ", i)
    j = src.find("\n\n\nFIGURES", i) if j < 0 else j
    return src[i:j]


def patch(text, pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (a[:80], text.count(a))
        text = text.replace(a, b)
    return text


PATCHED = {
    # Segmented: 2.4 in instead of 3.3, the legend in two columns, short labels.
    "ea_segmented": [
        ("fig, ax = plt.subplots(figsize=(COLUMN_IN, 3.3))",
         "fig, ax = plt.subplots(figsize=(COLUMN_IN, 2.55))"),
        ("        st.tidy(ax, legend=False)\n        fig.subplots_adjust(left=0.18, right=0.97, top=0.98",
         "        ax.set_yticks([0, 250, 500])\n        st.tidy(ax, legend=False)\n"
         "        fig.subplots_adjust(left=0.18, right=0.97, top=0.98"),
        ('segmented_entries = [(opt, st.ACCENT, "-", st.case_label("show_seg_opt_alt")),\n'
         '                         (fixed, st.ENV_COLORS["baseline"], "-",\n'
         '                          st.case_label("show_seg_fixed_alt"))]',
         'segmented_entries = [(opt, st.ACCENT, "-", "Optimized hand-off"),\n'
         '                         (fixed, st.ENV_COLORS["baseline"], "-", "Fixed hand-off")]'),
        ('entries = [(ref, st.INK, ":", "Reference (indirect PMP)")] + segmented_entries',
         'entries = [(ref, st.INK, ":", "Reference")] + segmented_entries'),
        ('pn.mark_waypoint(ax, wp, label="Coast-start waypoint")',
         'pn.mark_waypoint(ax, wp, label="Waypoint")'),
        ("fig.subplots_adjust(left=0.18, right=0.97, top=0.98, bottom=0.44)",
         "fig.subplots_adjust(left=0.18, right=0.97, top=0.975, bottom=0.425)"),
        ('fig.legend(handles, labels, loc="lower center", ncol=1, fontsize=FS,\n'
         '                   frameon=False, bbox_to_anchor=(0.5, 0.0), labelspacing=0.25)',
         'fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=FS,\n'
         '                   frameon=False, bbox_to_anchor=(0.5, 0.0), labelspacing=0.25,\n'
         '                   columnspacing=1.0, handlelength=1.6)'),
        ('return st.save(fig, "ea_segmented.png")', 'return st.save(fig, "ea_segmented.png")'),
    ],
    # Coast bound: one legend row; the dashed target line is read off the axis.
    "ea_vacuum_coast_bound": [
        ("fig, ax = plt.subplots(figsize=(COLUMN_IN, 2.55))",
         "fig, ax = plt.subplots(figsize=(COLUMN_IN, 2.10))"),
        ('styles = (("pmp_vacuum", "Coast bound 2000 s (reported)", st.REFERENCE),\n'
         '              ("pmp_vacuum_c3500", "Coast bound 3500 s", st.ACCENT))',
         'styles = (("pmp_vacuum", "2000 s bound", st.REFERENCE),\n'
         '              ("pmp_vacuum_c3500", "3500 s bound", st.ACCENT))'),
        ('ax.axhline(target, color=st.GREY, linestyle="--", linewidth=0.8,\n'
         '                   label="Target orbit, %.0f km" % target)',
         'ax.axhline(target, color=st.GREY, linestyle="--", linewidth=0.8)'),
        ("fig.subplots_adjust(left=0.18, right=0.97, top=0.97, bottom=0.44)",
         "fig.subplots_adjust(left=0.18, right=0.97, top=0.965, bottom=0.36)"),
        ('fig.legend(handles, labels, loc="lower center", ncol=1, fontsize=FS, frameon=False,',
         'fig.legend(handles, labels, loc="lower center", ncol=2, fontsize=FS, frameon=False,\n'
         '               columnspacing=1.2,'),
    ],
    # PEG altitude: the caption names PEG, so the legend drops it, in two columns.
    "ea_peg": [
        ('(ref, st.INK, ":", "Reference (indirect PMP)"),\n'
         '        (base, st.ACCENT, "-", "PEG, coast-parameter search"),\n'
         '        (cases["peg_direct"], st.ENV_COLORS["baseline"], "-", "PEG, direct insertion"),\n'
         '        (vac, st.ENV_COLORS["no_atmosphere"], "-", "PEG, no atmosphere"),',
         '(ref, st.INK, ":", "Reference"),\n'
         '        (base, st.ACCENT, "-", "Coast parameter"),\n'
         '        (cases["peg_direct"], st.ENV_COLORS["baseline"], "-", "Direct insertion"),\n'
         '        (vac, st.ENV_COLORS["no_atmosphere"], "-", "No atmosphere"),'),
        ('label="Coast (reference)")', 'label="Coast")'),
        ('ax.legend(handles, labels, loc="upper center", ncol=1, fontsize=FS,\n'
         '                  frameon=False, bbox_to_anchor=(0.45, -0.25), labelspacing=0.25,',
         'ax.legend(handles, labels, loc="upper center", ncol=2, fontsize=FS,\n'
         '                  frameon=False, bbox_to_anchor=(0.42, -0.25), labelspacing=0.25,\n'
         '                  columnspacing=1.0,'),
    ],
}

ns = dict(vars(ea))
for name, pairs in (PATCHED.items() if __name__ == "__main__" else ()):
    exec(patch(func(name), pairs), ns)

if __name__ == "__main__":
    st.use_thesis_style()
    root = os.path.join(SRC, "Output", "results_matrix_chapter6_20261007")
    cases = _data.load_many(ALL_CASES + _data.SUPPLEMENTARY_CASES, root=root)
    for name in PATCHED:
        ns[name](cases)
