import os, shutil
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
src = open(E, encoding="utf-8", newline="").read().replace("\r\n", "\n")


def once(t):
    assert src.count(t) == 1, t[:70]
    return t


def group(first_png, last_png):
    a = src.rindex("\\begin{figure}", 0, src.index("{Figures/%s}" % first_png))
    b = src.index("\\end{figure}", src.index("{Figures/%s}" % last_png)) + len("\\end{figure}")
    return once(src[a:b])


def fig(png, caption, label):
    return ("\\begin{figure}[!htbp]\n  \\centering\n"
            "  \\includegraphics[width=\\linewidth]{Figures/%s}\n"
            "  \\caption{%s}\n  \\label{%s}\n\\end{figure}" % (png, caption, label))


GROUPS = [
    (("ea_reference_profile_a.png", "ea_reference_profile_b.png"), [
        ("ea_reference_profile.png",
         "The atmospheric optimal reference: altitude, flight-path angle, thrust acceleration and dynamic pressure.",
         "fig:reference"),
        ("ea_reference_steering.png",
         "Steering of the reference's first second-stage burn, with the linear tangent law fitted to the pitch.",
         "fig:reference_steering")]),
    (("ea_gravity_turn_a.png", "ea_gravity_turn_c.png"), [
        ("ea_gravity_turn_architecture.png",
         "Gravity turn altitude under the coast-parameter search and the apogee check, each coast shaded.",
         "fig:gt_architecture"),
        ("ea_gravity_turn_rotation.png",
         "Gravity turn altitude with and without Earth rotation.",
         "fig:gt_rotation"),
        ("ea_gravity_turn_pseudo_forces.png",
         "Pseudo-forces of the rotating gravity-turn flight up to the end of its first second-stage burn, with the lateral force that would cancel the cross-plane term.",
         "fig:gt_pseudo_forces")]),
    (("ea_peg_a.png", "ea_peg_c.png"), [
        ("ea_peg_altitude.png",
         "Powered explicit guidance aimed at the orbit: altitude, against the reference.",
         "fig:peg"),
        ("ea_peg_losses.png",
         "Powered explicit guidance: cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere.",
         "fig:peg_losses"),
        ("ea_peg_dynamic_pressure.png",
         "Powered explicit guidance: dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.",
         "fig:peg_q")]),
]

EDITS = []
for (first, last), figs in GROUPS:
    EDITS.append(("EAPLACEHOLDER", group(first, last), "\n\n".join(fig(*f) for f in figs)))

for old, new in [("Figure~\\ref{fig:reference}a", "Figure~\\ref{fig:reference}"),
                 ("Figure~\\ref{fig:reference}b", "Figure~\\ref{fig:reference_steering}"),
                 ("Figure~\\ref{fig:gt_factors}a", "Figure~\\ref{fig:gt_architecture}"),
                 ("Figure~\\ref{fig:gt_factors}b", "Figure~\\ref{fig:gt_rotation}"),
                 ("Figure~\\ref{fig:gt_factors}c", "Figure~\\ref{fig:gt_pseudo_forces}"),
                 ("Figure~\\ref{fig:peg}a", "Figure~\\ref{fig:peg}"),
                 ("Figure~\\ref{fig:peg}b", "Figure~\\ref{fig:peg_losses}"),
                 ("Figure~\\ref{fig:peg}c", "Figure~\\ref{fig:peg_q}")]:
    EDITS.append(("EAPLACEHOLDER", once(old), new))

imgs = ""
for f in sorted(os.listdir(os.path.join(H, "fig_sep"))):
    shutil.copy(os.path.join(H, "fig_sep", f), os.path.join(H, "fig", "sep_" + f))
    imgs += ('<figure style="margin:8px 0"><img src="fig/sep_%s" alt="Draft figure %s" style="max-width:340px;width:100%%;border:1px solid var(--rule)">'
             '<figcaption style="font-size:.85rem;color:var(--muted)">%s</figcaption></figure>' % (f, f, f))
BODY = '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px">' + imgs + "</div>"

WHY = ("Each panel of the three split figures becomes a figure of its own, with its own number, caption and label, so the text cites it directly. "
       "Figures: the reference becomes two (profile, steering), the gravity turn three (architecture, rotation, pseudo-forces) and PEG three (altitude, losses, dynamic pressure). "
       "Captions: each is its clause of the old shared caption, made to stand alone. "
       "Labels: fig:reference and fig:peg stay on the first of their figures; the others are new (fig:reference_steering, fig:gt_architecture, fig:gt_rotation, fig:gt_pseudo_forces, fig:peg_losses, fig:peg_q). fig:gt_factors goes. "
       "Text: the eight citations drop their panel letters and point to the new labels, for example Figure~\\ref{fig:gt_factors}b becomes Figure~\\ref{fig:gt_rotation}. "
       "The \\ContinuedFloat floats go. "
       "Images: the (a)/(b)/(c) tags are removed and the PNGs get descriptive names; the gravity-turn rotation figure now runs on its own time axis (to 2500 s) instead of sharing the apogee check's. "
       "Everything else is the AC-1 drawing, at the same width and 10 pt. "
       "Code: the three functions in extended_abstract.py drop the tags and pass the new names to save_pieces(). "
       "The old _a/_b/_c PNGs leave Figures/; the README and zip follow. "
       "Numbering: the abstract gains five figure numbers, so every later figure renumbers; every reference is a \\ref, so the text follows.")

R22 = dict(
    id="R22", title="22. Every panel a figure of its own",
    ask="Separate each plot in a figure so they each have their own caption and can be referenced separately.",
    items=[dict(id="AD-1", where="Figures of §4.1, §4.2 and §4.3 (ExtendedAbstract_resul.tex), Figures/, extended_abstract.py",
                title="Eight figures, each with its own caption and label, cited directly",
                why=WHY, body=BODY,
                rec="Apply the eight figures, their captions and labels, the reference updates and the code.",
                edits=EDITS)])

block = ("\nR22 = " + repr(R22).replace("'EAPLACEHOLDER'", "ER") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21]\n"
assert s.count(o) == 1
open(p, "w", encoding="utf-8").write(s.replace(o, block))
print("added R22")
