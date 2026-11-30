"""Request 30 (2026-10-25): shorten the text of §4.7 Computing Cost; AM-1 marked done."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
open(os.path.join(H, "content_before_r30.py"), "w", encoding="utf-8").write(s)

a = "'id': 'AM-1', 'where'"
assert s.count(a) == 1
s = s.replace(a, "'id': 'AM-1', 'superseded': True, 'done': ('Implemented.', "
              "'Applied as approved: figure identical to the draft. Pushed as thesis 5a36724, code 4fd452e.'), 'where'")

T = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
src = open(T, encoding="utf-8", newline="").read().replace("\r\n", "\n")
i = src.index("The architectures differ in what their searches cost")
j = src.index("so a flight does not cost the same in each.") + len("so a flight does not cost the same in each.")
OLD = src[i:j]
assert src.count(OLD) == 1
NEW = ("Table~\\ref{tab:cost} gives the flights and wall-clock time per case: the grid searches take about two minutes "
       "and the swarms hours, and each reference is computed once, the segmented cases reusing the atmospheric one.\n%\n"
       "Every swarm had settled when it stopped, its last quarter of generations improving the objective by less than "
       "\\qty{0.004}{\\percent}, but settled is not optimal: the swarm of the atmospheric reference is within "
       "\\qty{0.25}{\\percent} of its final objective by generation 500 and ends \\qty{3}{\\percent} above the extremal "
       "refined from it, which keeps \\qty{2.22}{\\tonne} more propellant (Figure~\\ref{fig:convergence}).\n%\n"
       "The costs compare only roughly, since a grid search varies one parameter and a swarm up to seven, "
       "and each architecture integrates its flights to its own tolerance (Section~\\ref{ssec:numerics}).")
nw = lambda t: len(t.split())

R30 = dict(
    id="R30", title="30. §4.7 Computing Cost, shorter",
    ask="Shorten the text from section 4.7.",
    items=[dict(
        id="AN-1", where="§4.7 Computing Cost, the paragraph between Table 5 and Figure 13 (ExtendedAbstract_resul.tex)",
        title="Seven sentences to three (%d words to %d)" % (nw(OLD), nw(NEW)),
        why=("What goes, and why it can: (1) 'The architectures differ in what their searches cost as well as in what they find' "
             "only announces the table. (2) 'The flights follow from the search settings of Section 3.2' repeats §3.2; the table "
             "gives the counts. (3) The gravity-turn refinement's 648–693 flights and 19–32 s are negligible beside a swarm's "
             "250 000 flights and hours; the thesis keeps them. (4) The convergence sentence loses 'from 104 to below 1 within "
             "300 generations, as the penalties on the terminal errors vanish', which the figure shows and which rested on my "
             "reading of the objective; it keeps the tail (0.25 % after generation 500) and the 3 % / 2.22 t gap to the "
             "extremal, the point the figure makes. (5) The pointer to §4.6 and the 'penalized objective of Eq. (objective)' "
             "clause go; the rough-comparison sentence keeps its two reasons. "
             "Kept: the two-minutes-versus-hours contrast, the references computed once and reused, the 0.004 % settling "
             "criterion, and every number of Figure 13's sentence that is not in the figure. "
             "Table 5, Figure 13, their captions and labels are unchanged. Saves about five lines of the column."),
        rec="Replace the paragraph as shown.",
        edits=[("@@ER@@", OLD, NEW)])])

block = "\nR30 = " + repr(R30).replace("'@@ER@@'", "ER") + "\n"
old = "R28, R29]\n"
assert s.count(old) == 1
s = s.replace("\nREQUESTS = [", block + "\nREQUESTS = [").replace(old, "R28, R29, R30]\n")
open(p, "w", encoding="utf-8").write(s)
print(nw(OLD), "->", nw(NEW))
