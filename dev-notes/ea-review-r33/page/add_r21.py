import os, re, shutil
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
src = open(E, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def float_of(png):
    i = src.index("{Figures/%s}" % png)
    a = src.rindex("\\begin{figure}", 0, i)
    b = src.index("\\end{figure}", i) + len("\\end{figure}")
    return src[a:b]


def split(old, stem, letters, short):
    cap = re.search(r"\\caption\{(.*)\}\n", old).group(1)
    label = re.search(r"\\label\{([^}]*)\}", old).group(1)
    first = ("\\begin{figure}[!htbp]\n  \\centering\n"
             "  \\includegraphics[width=\\linewidth]{Figures/%s_%s.png}\n"
             "  \\caption{%s}\n  \\label{%s}\n\\end{figure}" % (stem, letters[0], cap, label))
    rest = "".join("\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n"
                   "  \\includegraphics[width=\\linewidth]{Figures/%s_%s.png}\n"
                   "  \\caption[]{%s (continued).}\n\\end{figure}" % (stem, l, short)
                   for l in letters[1:])
    return first + rest


EDITS = []
for png, stem, letters, short in (
        ("ea_reference_profile.png", "ea_reference_profile", "ab", "The atmospheric optimal reference"),
        ("ea_gravity_turn.png", "ea_gravity_turn", "abc", "Gravity turn"),
        ("ea_peg.png", "ea_peg", "abc", "Powered explicit guidance aimed at the orbit")):
    old = float_of(png)
    assert src.count(old) == 1
    EDITS.append(("EAPLACEHOLDER", old, split(old, stem, letters, short)))

os.makedirs(os.path.join(H, "fig"), exist_ok=True)
imgs = ""
for f in sorted(os.listdir(os.path.join(H, "fig_split"))):
    shutil.copy(os.path.join(H, "fig_split", f), os.path.join(H, "fig", "split_" + f))
    imgs += ('<figure style="margin:8px 0"><img src="fig/split_%s" alt="Draft piece %s" style="max-width:340px;width:100%%;border:1px solid var(--rule)">'
             '<figcaption style="font-size:.85rem;color:var(--muted)">%s</figcaption></figure>' % (f, f, f))
BODY = '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px">' + imgs + "</div>"

WHY = ("Why the bundles misplace: each multi-panel figure is one image in one float, 5.0, 6.2 and 6.6 in tall. "
       "A float cannot break, so LaTeX holds it until a column has that much room, and the text runs on without it. "
       "The fix: each bundle is saved as one PNG per panel, and each panel is its own float. "
       "The floats after the first carry \\ContinuedFloat, from the caption package that subcaption already loads, so they keep the same figure number. "
       "The full caption and the label stay on the first piece; each later piece is captioned \u201cFigure N: … (continued).\u201d "
       "LaTeX can now put (a) at the foot of one column and (b), (c) at the head of the next. Pieces are 1.7\u20133.1 in tall. "
       "Every reference in the text (Figure~\\ref{fig:peg}c and so on) is unchanged, since the panel letters are drawn in the images. "
       "What changes in the figures, so each piece reads alone: "
       "Figure 3 (reference) gets one legend per panel, (a)'s under (a) and (b)'s under (b), in place of the shared one. "
       "Figure 5 (gravity turn): panel (a) gets its own time axis, which it shared with (b). "
       "Figure 6 (PEG): panel (b)'s legend names its colours (atmosphere, no atmosphere), which only (a)'s legend did before. "
       "Every piece is cut across the full figure width, so the text prints at the same 10 pt in every piece. "
       "Code: a new save_pieces() helper in Plots/results_figures/extended_abstract.py, and the three functions call it in place of st.save. "
       "They write ea_reference_profile_a/b.png, ea_gravity_turn_a/b/c.png and ea_peg_a/b/c.png, pixel for pixel the drafts here. "
       "The three old composite PNGs leave Figures/, and the README and zip follow. "
       "Single-panel figures are untouched. "
       "Not checked: LaTeX's actual placement, since nothing compiles here. Look at it on Overleaf.")

R21 = dict(
    id="R21", title="21. Multi-panel figures that can split across columns",
    ask=("Most of the plots are out of place because they are bundled, so they cannot be divided between two columns and take a lot of space. "
         "Make it so a bundle of plots can be divided between columns and still share a caption."),
    items=[dict(id="AC-1", where="Figures 3, 5 and 6 (fig:reference, fig:gt_factors, fig:peg): ExtendedAbstract_resul.tex, Figures/, extended_abstract.py",
                title="One float per panel, joined by \\ContinuedFloat under one figure number",
                why=WHY, body=BODY,
                rec="Split the three figures as shown: the panel PNGs, the floats and the code.",
                edits=EDITS)])

block = ("\nR21 = " + repr(R21).replace("'EAPLACEHOLDER'", "ER") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20]\n"
assert s.count(o) == 1
open(p, "w", encoding="utf-8").write(s.replace(o, block))
print("added R21")
