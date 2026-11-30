"""Build sep_draft.py (review AD-1): every panel of the three split figures becomes
a figure of its own, so the (a)/(b)/(c) tags go and each PNG gets a descriptive
name. Reads extended_abstract.py and patches the three functions and the helper's
docstring; extended_abstract.py itself is not touched."""
import os
H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
src = open(P, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def func(name):
    i = src.index("def %s(" % name)
    j = src.find("\n\n\ndef ", i)
    return src[i:j if j > 0 else len(src)]


def patch(text, pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (a[:70], text.count(a))
        text = text.replace(a, b)
    return text


TITLE = ', loc="left", color=st.INK, fontweight="bold", fontsize=FS, pad=2)\n'

helper = patch(func("save_pieces"), [
    ("    \"\"\"Save a multi-panel figure as one PNG per piece, so the abstract can place\n"
     "    the pieces in different columns under one shared caption (review AC-1).\n",
     "    \"\"\"Save a multi-panel figure as one PNG per piece, each a figure of its own\n"
     "    in the abstract with its own caption and label (reviews AC-1, AD-1).\n"),
    ("    prints at the same size whichever column it lands in. name holds one %s,\n"
     "    filled with the piece's suffix: ea_peg_%s.png gives ea_peg_a.png, ...\"\"\"",
     "    prints at the same size whichever column it lands in. name holds one %s,\n"
     "    filled with the piece's name: ea_peg_%s.png gives ea_peg_altitude.png, ...\"\"\""),
])

ref = patch(func("ea_reference_profile"), [
    ("    ax.set_title(\"(a)\"" + TITLE, ""),
    ("    ax_b.set_title(\"(b)\"" + TITLE, ""),
    ("    return save_pieces(fig, \"ea_reference_profile_%s.png\",\n"
     "                       [(\"a\", list(hosts.values()) + [leg_a]), (\"b\", [ax_b, leg_b])])",
     "    return save_pieces(fig, \"ea_reference_%s.png\",\n"
     "                       [(\"profile\", list(hosts.values()) + [leg_a]),\n"
     "                        (\"steering\", [ax_b, leg_b])])"),
])

gt = patch(func("ea_gravity_turn"), [
    ("            ax.set_title(title" + TITLE, ""),
    ("        ax_c.set_title(\"(c)\"" + TITLE, ""),
    # Separate figures: the rotation study runs on its own time axis, not the
    # apogee check's longer one.
    ("        ax_b = fig.add_axes(box(2.75, 1.50), sharex=ax_a)\n",
     "        ax_b = fig.add_axes(box(2.75, 1.50))\n"),
    ("        ax_b.set_xlim(0.0, None)\n",
     "        ax_a.set_xlim(0.0, None)\n        ax_b.set_xlim(0.0, None)\n"),
    ("        return save_pieces(fig, \"ea_gravity_turn_%s.png\",\n"
     "                           [(\"a\", [ax_a]), (\"b\", [ax_b]), (\"c\", [ax_c, ax_f, leg_c])])",
     "        return save_pieces(fig, \"ea_gravity_turn_%s.png\",\n"
     "                           [(\"architecture\", [ax_a]), (\"rotation\", [ax_b]),\n"
     "                            (\"pseudo_forces\", [ax_c, ax_f, leg_c])])"),
])

peg = patch(func("ea_peg"), [
    ("        for axis, tag in ((ax, \"(a)\"), (ax_b, \"(b)\"), (ax_c, \"(c)\")):\n",
     "        for axis in (ax, ax_b, ax_c):\n"),
    ("            axis.set_title(tag" + TITLE, ""),
    ("        return save_pieces(fig, \"ea_peg_%s.png\", [(\"a\", [ax]), (\"b\", [ax_b]), (\"c\", [ax_c])])",
     "        return save_pieces(fig, \"ea_peg_%s.png\", [(\"altitude\", [ax]), (\"losses\", [ax_b]),\n"
     "                                                   (\"dynamic_pressure\", [ax_c])])"),
])

open(os.path.join(H, "sep_draft.py"), "w", encoding="utf-8").write(
    "import os\n\n\n" + helper + "\n\n\n" + ref + "\n\n\n" + gt + "\n\n\n" + peg + "\n")
print("sep_draft.py written")
