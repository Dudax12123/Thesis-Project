"""Build split_draft.py: the three multi-panel abstract figures, each saved as one
PNG per panel (review AC-1). Reads the current functions from extended_abstract.py
and patches them; extended_abstract.py itself is not touched."""
import os
H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
src = open(P, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def func(name):
    i = src.index("def %s(cases):" % name)
    j = src.find("\n\n\ndef ", i)
    return src[i:j if j > 0 else len(src)]


def patch(text, pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (a[:60], text.count(a))
        text = text.replace(a, b)
    return text


HELPER = '''def save_pieces(fig, name, pieces):
    """Save a multi-panel figure as one PNG per piece, so the abstract can place
    the pieces in different columns under one shared caption (review AC-1).

    Each piece is the union of its artists' tight boxes, cut across the full
    width of the figure, so every piece keeps the figure's width and its text
    prints at the same size whichever column it lands in. name holds one %s,
    filled with the piece's suffix: ea_peg_%s.png gives ea_peg_a.png, ..."""
    from matplotlib.transforms import Bbox

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    full = fig.get_tightbbox(renderer)
    to_inches = fig.dpi_scale_trans.inverted()
    paths = []
    for suffix, artists in pieces:
        boxes = [a.get_tightbbox(renderer) for a in artists]
        union = Bbox.union([b for b in boxes if b is not None]).transformed(to_inches)
        box = Bbox.from_extents(full.x0, union.y0, full.x1, union.y1).padded(0.03)
        path = os.path.join(st.OUT_DIR, name % suffix)
        os.makedirs(st.OUT_DIR, exist_ok=True)
        fig.savefig(path, bbox_inches=box)
        print("  wrote %s" % path)
        paths.append(path)
    plt.close(fig)
    return paths
'''

# --- reference: one legend per panel, under its own axes ----------------------
ref = patch(func("ea_reference_profile"), [
    ("    # Axes boxes in inches from the foot: legend (two columns), (b), then (a).\n"
     "    height = 4.87\n",
     "    # Axes boxes in inches from the foot: legend of (b), (b), legend of (a), (a).\n"
     "    # Each panel carries its own legend, so the two can be printed apart.\n"
     "    height = 5.40\n"),
    ("    ax = fig.add_axes([0.150, 2.90 / height, 0.700, 1.86 / height])\n"
     "    ax_b = fig.add_axes([0.150, 1.27 / height, 0.795, 1.03 / height])\n",
     "    ax = fig.add_axes([0.150, 3.30 / height, 0.700, 1.86 / height])\n"
     "    ax_b = fig.add_axes([0.150, 1.05 / height, 0.795, 1.03 / height])\n"),
    ("    legend += [Patch(color=st.FAINT, alpha=0.45, label=\"Coast (%.0f s)\" % (c1 - c0)),\n"
     "               ax.get_legend_handles_labels()[0][-1]]\n"
     "    legend += ax_b.get_legend_handles_labels()[0]\n"
     "    fig.legend(handles=legend, loc=\"lower center\", ncol=2, fontsize=FS, frameon=False,\n"
     "               bbox_to_anchor=(0.486, -0.005), handlelength=1.0, handletextpad=0.35,\n"
     "               columnspacing=0.6, labelspacing=0.2, borderaxespad=0.1, borderpad=0.1)\n"
     "    return st.save(fig, \"ea_reference_profile.png\")",
     "    legend += [Patch(color=st.FAINT, alpha=0.45, label=\"Coast (%.0f s)\" % (c1 - c0)),\n"
     "               ax.get_legend_handles_labels()[0][-1]]\n"
     "    style = dict(loc=\"upper center\", ncol=2, fontsize=FS, frameon=False,\n"
     "                 bbox_transform=fig.transFigure, handlelength=1.0, handletextpad=0.35,\n"
     "                 columnspacing=0.6, labelspacing=0.2, borderaxespad=0.1, borderpad=0.1)\n"
     "    # Column-major fill: the three long names in the first column, the three\n"
     "    # short ones in the second, so no row pairs two long names.\n"
     "    by_label = {h.get_label(): h for h in legend}\n"
     "    order = [names[\"gamma\"], names[\"accel\"], names[\"q\"], names[\"alt\"]]\n"
     "    order += [h.get_label() for h in legend if h.get_label() not in order]\n"
     "    legend = [by_label[k] for k in order]\n"
     "    leg_a = fig.legend(handles=legend, bbox_to_anchor=(0.486, 2.84 / height), **style)\n"
     "    leg_b = fig.legend(handles=ax_b.get_legend_handles_labels()[0],\n"
     "                       bbox_to_anchor=(0.486, 0.59 / height), **style)\n"
     "    return save_pieces(fig, \"ea_reference_profile_%s.png\",\n"
     "                       [(\"a\", list(hosts.values()) + [leg_a]), (\"b\", [ax_b, leg_b])])"),
])

# --- gravity turn: every panel its own time axis -----------------------------
gt = patch(func("ea_gravity_turn"), [
    ("        # Axes boxes in inches from the foot: legend of (c), (c), (b), (a).\n"
     "        height = 6.20\n",
     "        # Axes boxes in inches from the foot: legend of (c), (c), (b), (a). Every\n"
     "        # panel labels its own time axis, so each can be printed apart.\n"
     "        height = 6.60\n"),
    ("        ax_a = fig.add_axes(box(4.50, 1.50))\n"
     "        ax_b = fig.add_axes(box(2.70, 1.50), sharex=ax_a)\n"
     "        ax_c = fig.add_axes(box(0.80, 1.30, 0.64))\n",
     "        ax_a = fig.add_axes(box(4.90, 1.50))\n"
     "        ax_b = fig.add_axes(box(2.75, 1.50), sharex=ax_a)\n"
     "        ax_c = fig.add_axes(box(0.80, 1.30, 0.64))\n"),
    ("        ax_a.tick_params(labelbottom=False)\n"
     "        ax_b.set_xlabel(\"Time [s]\", labelpad=2)\n",
     "        for axis in (ax_a, ax_b):\n"
     "            axis.tick_params(labelbottom=True)\n"
     "            axis.set_xlabel(\"Time [s]\", labelpad=2)\n"),
    ("        fig.legend(handles, labels, loc=\"lower center\", ncol=2, fontsize=FS, frameon=False,\n",
     "        leg_c = fig.legend(handles, labels, loc=\"lower center\", ncol=2, fontsize=FS, frameon=False,\n"),
    ("        return st.save(fig, \"ea_gravity_turn.png\")",
     "        return save_pieces(fig, \"ea_gravity_turn_%s.png\",\n"
     "                           [(\"a\", [ax_a]), (\"b\", [ax_b]), (\"c\", [ax_c, ax_f, leg_c])])"),
])

# --- PEG: (b) names its own colours ------------------------------------------
peg = patch(func("ea_peg"), [
    ("        ax_b.legend(handles=[Line2D([], [], color=st.INK, linewidth=1.1, label=\"Gravity\"),\n"
     "                             Line2D([], [], color=st.INK, linestyle=\"--\", linewidth=1.1,\n"
     "                                    label=\"Drag\")],\n"
     "                    loc=\"upper left\", fontsize=FS, frameon=False, handlelength=1.6,\n"
     "                    labelspacing=0.25, borderpad=0.1)\n",
     "        # (b) names its own colours, so it reads without (a) beside it.\n"
     "        ax_b.legend(handles=[Line2D([], [], color=st.INK, linewidth=1.1, label=\"Gravity\"),\n"
     "                             Line2D([], [], color=st.INK, linestyle=\"--\", linewidth=1.1,\n"
     "                                    label=\"Drag\"),\n"
     "                             Line2D([], [], color=st.ACCENT, linewidth=1.1, label=\"Atmosphere\"),\n"
     "                             Line2D([], [], color=st.ENV_COLORS[\"no_atmosphere\"], linewidth=1.1,\n"
     "                                    label=\"No atmosphere\")],\n"
     "                    loc=\"lower right\", bbox_to_anchor=(1.0, 0.06), ncol=2, fontsize=FS,\n"
     "                    frameon=False, handlelength=1.0,\n"
     "                    handletextpad=0.35, columnspacing=0.6, labelspacing=0.25, borderpad=0.1)\n"),
    ("bbox_to_anchor=(0.45, -0.30)", "bbox_to_anchor=(0.45, -0.25)"),
    ("        return st.save(fig, \"ea_peg.png\")",
     "        return save_pieces(fig, \"ea_peg_%s.png\", [(\"a\", [ax]), (\"b\", [ax_b]), (\"c\", [ax_c])])"),
])

open(os.path.join(H, "split_draft.py"), "w", encoding="utf-8").write(
    "import os\n\n\n" + HELPER + "\n\n" + ref + "\n\n\n" + gt + "\n\n\n" + peg + "\n")
print("split_draft.py written")
