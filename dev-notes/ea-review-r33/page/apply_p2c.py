"""P-2 round 3 (edit 2026-10-24: "Remove the PEG steering angles plot"): ea_peg keeps the altitude panel only.
Patches extended_abstract.py (CRLF) and the abstract's citation/caption (CRLF)."""
import os

P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
src = raw.replace("\r\n", "\n")
i = src.index("def ea_peg(cases):")
j = src.index("\n\n\ndef ", i)
NEW = '''def ea_peg(cases):
    """Powered explicit guidance against the reference, in one column (review
    P-2, 2026-10-24): both PEG studies on the altitude panel of the chapter's
    fig:peg_architectures.

    Altitude against time, the reference's long coast compressed and shaded.
    The reference is dotted black, PEG under the coast-parameter search red and
    by direct insertion blue, as in the chapter, and the drag-free PEG flight,
    the chapter's fig:peg_atmosphere, joins them in its environment colour. The
    angle-of-attack panel was dropped in the review's third round, the event
    lines are left out, and the legend runs under the axes.
    """
    from . import _data

    names = ("pmp_baseline", "peg_baseline", "peg_direct", "peg_vacuum")
    missing = _data.missing_from(cases, *names)
    if missing:
        return _skip("ea peg", missing)
    ref = cases["pmp_baseline"]
    entries = [
        (ref, st.INK, ":", "Reference (indirect PMP)"),
        (cases["peg_baseline"], st.ACCENT, "-", "PEG, coast-parameter search"),
        (cases["peg_direct"], st.ENV_COLORS["baseline"], "-", "PEG, direct insertion"),
        (cases["peg_vacuum"], st.ENV_COLORS["no_atmosphere"], "-", "PEG, no atmosphere"),
    ]
    with plt.rc_context({"axes.labelsize": FS, "xtick.labelsize": FS,
                         "ytick.labelsize": FS, "axes.titlesize": FS}):
        fig, ax = plt.subplots(figsize=(COLUMN_IN, 3.35))
        pn.altitude_panel(ax, entries, shade_coasts=False)
        for t0, t1 in ref.coast_intervals():
            ax.axvspan(t0, t1, color=st.INK, alpha=0.12, linewidth=0)
        ax.fill_between([], [], color=st.INK, alpha=0.12, linewidth=0,
                        label="Coast (reference)")
        pn.compress_long_coast(ax, ref, float(ref.time[ref.insertion_index() - 1]) + 10.0,
                               tick_step=200.0, label_y=0.12, fontsize=FS, label_box=True)
        ax.set_yticks([0, 250, 500])
        for curve in ax.get_lines():
            curve.set_linewidth(1.1)
        ax.xaxis.labelpad = 2
        ax.yaxis.labelpad = 2
        st.tidy(ax, legend=False)
        fig.subplots_adjust(left=0.19, right=0.97, top=0.97, bottom=0.45)
        handles, labels = ax.get_legend_handles_labels()
        fig.legend(handles, labels, loc="lower center", ncol=1, fontsize=FS,
                   frameon=False, bbox_to_anchor=(0.5, 0.0), labelspacing=0.25,
                   handlelength=1.6)
        return st.save(fig, "ea_peg.png")'''
src = src[:i] + NEW + src[j:]
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n"))

T = os.path.join(r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract", "ExtendedAbstract_resul.tex")
raw = open(T, encoding="utf-8", newline="").read()
EDITS = [
    (r"""staging at \qty{96}{\km}, and the law pitches the vehicle down through the burn (Figure~\ref{fig:peg}).""",
     r"""staging at \qty{96}{\km} (Figure~\ref{fig:peg}), and the law pitches the vehicle down through the burn."""),
    (r"""  \caption{Powered explicit guidance aimed at the orbit, against the reference: (a) altitude; (b) angle of attack.}""",
     r"""  \caption{Powered explicit guidance aimed at the orbit, against the reference: altitude.}"""),
]
for old, new in EDITS:
    assert raw.count(old) == 1, old[:60]
    raw = raw.replace(old, new)
open(T, "w", encoding="utf-8", newline="").write(raw)
print("code and text patched")
