"""Request 29 (2026-10-25): convergence figure in §4.7 Computing Cost; AL-1/AL-2 marked done."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
open(os.path.join(H, "content_before_r29.py"), "w", encoding="utf-8").write(s)

# AL-1 and AL-2 were already marked done when the page was last rebuilt.
OLD = ("but settled is not optimal (Section~\\ref{ssec:res_comparison}).\n%\n")
NEW = ("but settled is not optimal (Section~\\ref{ssec:res_comparison}).\n%\n"
       "Figure~\\ref{fig:convergence} shows this for the swarm from which the atmospheric reference was refined: "
       "its best objective falls from 104 to below 1 within 300 generations, as the penalties on the terminal errors vanish, "
       "and changes by \\qty{0.25}{\\percent} over the last 1000, ending \\qty{3}{\\percent} above the refined extremal, "
       "which keeps \\qty{2.22}{\\tonne} more propellant.\n%\n")
FIG_OLD = ("so a flight does not cost the same in each.\n")
FIG_NEW = ("so a flight does not cost the same in each.\n\n"
           "\\begin{figure}[!htbp]\n"
           "  \\centering\n"
           "  \\includegraphics[width=\\linewidth]{Figures/ea_convergence.png}\n"
           "  \\caption{Best objective of the atmospheric reference's swarm, 750 particles, against generation, "
           "with the extremal refined from it.}\n"
           "  \\label{fig:convergence}\n"
           "\\end{figure}\n")
README_OLD = "  Figures/ea_vacuum_coast_bound.png"
README_LINE = "  Figures/ea_convergence.png                  make_all --abstract (Plots/results_figures/extended_abstract.py)\n"

R29 = dict(
    id="R29", title="29. §4.7 Computing Cost: the swarm's convergence",
    ask=("In section 4.7 Computing Cost, add a graph of the objective J′ against the number of generations "
         "of one swarm run (the reference with atmosphere and rotation)."),
    items=[dict(
        id="AM-1",
        where="§4.7 Computing Cost (ExtendedAbstract_resul.tex), new Figures/ea_convergence.png, extended_abstract.py, README",
        title="Add the reference swarm's best objective against generation, with one sentence that cites it",
        why=("Data: the 750 × 1500 seed-3 swarm the atmospheric reference was refined from "
             "(results set _pmp_swarms_750x1500/pmp_baseline). Its archive keeps the swarm's best objective every 25 generations, "
             "61 points; the refined pmp_baseline archive has no history, since the refinement is not a swarm. "
             "Name: the abstract never writes J′. Its objective is J of Eq. (objective), and §3.2 says the indirect swarms add the "
             "transversality term to it, so the axis reads 'Best objective J'. The values are the archive's J′, the same quantity. "
             "What it shows: 104.4 at generation 1, below 1 by generation 300, 0.782 at 500 and 0.780 at 1500, a 0.25 % change over "
             "the last 1000. Above about 1 the objective is dominated by the terminal-error penalties (weights 100), since the "
             "burn-time term is a fraction of the maximum burn; that is my reading of Eq. (objective), not a decomposition the archive stores. "
             "The dashed line is the refined extremal, J′ = 0.756, 3 % lower, which keeps 22 649.0 kg against the swarm's 20 432.4 kg (2.22 t). "
             "On the log axis the last 1000 generations look flat; the sentence gives the numbers. "
             "The sentence goes after 'settled is not optimal', which the figure illustrates, and the float at the end of the subsection. "
             "Size: 3.08 × 2.05 in, every label 10 pt, about a quarter of a column. "
             "Code on approval: ea_convergence() in Plots/results_figures/extended_abstract.py, drawn by make_all --abstract; "
             "make_all hands it the --root so it can read the swarm folder. README gains its line."),
        body=('<figure class="fig"><img src="fig/draft_ea_convergence.png" alt="Draft: best objective against generation" '
              'style="max-width:420px;width:100%"></figure><p class="tcap">Draft, at column width.</p>'),
        rec="Add the figure, the sentence and the README line as shown, and the drawing code.",
        edits=[("@@ER@@", OLD, NEW), ("@@ER@@", FIG_OLD, FIG_NEW)])])

block = "\nR29 = " + repr(R29).replace("'@@ER@@'", "ER") + "\n"
old = "R27, R28]\n"
assert s.count(old) == 1
s = s.replace("\nREQUESTS = [", block + "\nREQUESTS = [").replace(old, "R27, R28, R29]\n")
open(p, "w", encoding="utf-8").write(s)
print("ok")
