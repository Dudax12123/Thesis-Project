"""P-1 (edited: two panels, no engine panel): add ea_gravity_turn to extended_abstract.py, keeping CRLF."""
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
assert "\r\n" in raw
src = raw.replace("\r\n", "\n")

FUNC = '''

def ea_gravity_turn(cases):
    """The gravity turn's architecture and rotation studies, in one column
    (review P-1, edited 2026-10-24: the engine-model panel is left out).

    (a) Altitude under the coast-parameter search and the apogee check, each
    coast shaded in its flight's colour, as the chapter's fig:gt_architecture.
    (b) Altitude with and without the rotation of the Earth, the chapter's
    fig:gt_rotation (a), in its colours. Both panels share one time axis.
    """
    from . import _data
    from . import sec62_gravity_turn as sec62

    names = ("gt_baseline", "gt_apogee", "gt_norot")
    missing = _data.missing_from(cases, *names)
    if missing:
        return _skip("ea gravity turn", missing)
    base = cases["gt_baseline"]
    panels = (
        ("(a)", [(base, st.ENV_COLORS["baseline"], "Coast parameter", True),
                 (cases["gt_apogee"], sec62.APOGEE_COLOUR, "Apogee check", True)]),
        ("(b)", [(base, sec62.ROTATING_COLOUR, "Rotating Earth", False),
                 (cases["gt_norot"], sec62.NON_ROTATING_COLOUR, "Non-rotating Earth", False)]),
    )
    with plt.rc_context({"axes.labelsize": FS, "xtick.labelsize": FS,
                         "ytick.labelsize": FS, "axes.titlesize": FS}):
        fig, axes = plt.subplots(2, 1, figsize=(COLUMN_IN, 4.1), sharex=True)
        for ax, (title, entries) in zip(axes, panels):
            for case, colour, label, shade in entries:
                end = case.insertion_index()
                t, alt_km = st.thin(case.time[:end], case.alt_km[:end])
                ax.plot(t, alt_km, color=colour, linewidth=1.15, label=label)
                if shade:
                    for t0, t1 in case.coast_intervals():
                        ax.axvspan(t0, t1, color=colour, alpha=0.12, linewidth=0)
            ax.set_ylabel("Altitude [km]", labelpad=2)
            ax.set_yticks([0, 250, 500])
            ax.set_title(title, loc="left", color=st.INK, fontweight="bold", fontsize=FS, pad=2)
            st.tidy(ax, legend_loc="lower right",
                    legend_kw={"fontsize": FS, "handlelength": 1.4, "borderaxespad": 0.2,
                               "labelspacing": 0.25})
        axes[-1].set_xlabel("Time [s]", labelpad=2)
        axes[-1].set_xlim(0.0, None)
        fig.subplots_adjust(left=0.19, right=0.97, top=0.95, bottom=0.11, hspace=0.32)
        return st.save(fig, "ea_gravity_turn.png")
'''
old = "\n\nFIGURES = [ea_reference_profile, ea_segmented]\n"
assert src.count(old) == 1
src = src.replace(old, FUNC + "\n\nFIGURES = [ea_reference_profile, ea_gravity_turn, ea_segmented]\n")
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n"))
print("added ea_gravity_turn")
