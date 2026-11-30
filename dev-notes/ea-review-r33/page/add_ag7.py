import os
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
src = open(r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex",
           encoding="utf-8", newline="").read().replace("\r\n", "\n")
a = src.index(r"\includegraphics[width=\linewidth]{Figures/ea_peg_losses.png}")
a = src.rindex(r"\begin{figure}", 0, a)
b = src.index(r"\end{figure}", a) + len(r"\end{figure}")
block = "\n\n" + src[a:b]
ref = r" (Figure~\ref{fig:peg_losses})"
for t in (block, ref):
    assert src.count(t) == 1
item = dict(id="AG-7", where="§4.3, Figure 10 fig:peg_losses (ExtendedAbstract_resul.tex), extended_abstract.py",
    title="Remove Figure 10, PEG's cumulative losses (about 50 mm)",
    why=("Your suggestion. The figure is cited once, for “the drag loss is only 23 m/s”, a number the sentence already states. "
         "The gravity and steering losses it would show are in Table 4. No text discusses how the losses accumulate. "
         "Removing it takes out the float and that one pointer; the sentence is otherwise unchanged. "
         "Note: Table 4 has no drag column, so the 23 m/s remains only in the text, which is enough. "
         "The PNG leaves Figures/, the README and zip follow, and ea_peg() stops drawing and saving the losses panel. "
         "Figures 11 and 12 become 10 and 11; every reference is a \\ref."),
    rec="Remove the figure, its citation and its code.",
    edits=[("@@ER@@", block, ""), ("@@ER@@", ref, "")])
r = repr(item).replace("'@@ER@@'", "ER")
anchor = "'title': 'Optional: remove the pseudo-force figure (about 70 mm)'"
i = s.index(anchor)
j = s.index("]}", s.index("'edits':", i)) + 2
s = s[:j] + ", " + r + s[j:]
open(p, "w", encoding="utf-8").write(s)
print("added AG-7")
