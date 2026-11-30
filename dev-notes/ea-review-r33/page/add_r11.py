import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
R1_TXT_OLD = r"""on an ellipse whose lowest point lies \qty{4.4}{\km} above the surface, keeping \qty{0.68}{\tonne} more."""
R1_TXT_NEW = r"""on an ellipse whose lowest point lies \qty{4.4}{\km} above the surface, keeping \qty{0.68}{\tonne} more (Figure~\ref{fig:coast_bound})."""
R1_FIG_OLD = r"""Keeping it also measures every law against the reference under one limit.
"""
R1_FIG_NEW = r"""Keeping it also measures every law against the reference under one limit.

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_vacuum_coast_bound.png}
  \caption{The drag-free reference at the \qty{2000}{\s} and \qty{3500}{\s} coast bounds.}
  \label{fig:coast_bound}
\end{figure}
"""
R1_RM_OLD = """  Figures/ea_segmented.png                    make_all --abstract (Plots/results_figures/extended_abstract.py)
"""
R1_RM_NEW = R1_RM_OLD + """  Figures/ea_vacuum_coast_bound.png           make_all --abstract (Plots/results_figures/extended_abstract.py)
"""

R11 = dict(
    id="R11", title="11. §4.1: show the coast-bound figure",
    ask="Section 4.1, line 65: we should show the corresponding plot present in the thesis to show what is being talked about here.",
    items=[
        dict(
            id="S-1", where="§4.1 The Optimal Reference, the coast-bound paragraph (l. 65), and the README",
            title="Add a column-width copy of thesis fig:vacuum_coast_bound",
            why=("Line 65 describes the thesis's fig:vacuum_coast_bound: the drag-free reference at the 2000 s bound, and at 3500 s, where it "
                 "stages low and coasts from a lowest point 4.4 km above the surface. The thesis figure is 16 cm wide, so the draft is a "
                 "one-column copy drawn from the same archives (pmp_vacuum and pmp_vacuum_c3500 in the Chapter 6 set): the legend moves under "
                 "the axes, the downrange is in thousands of km, and the lowest-point label sits between the two curves. Every label is 10 pt. "
                 "About a third of a column. The sentence cites it, and it is placed at the end of the paragraph, before §4.2. "
                 "Code: on approval it becomes ea_vacuum_coast_bound() in Plots/results_figures/extended_abstract.py, drawn by make_all "
                 "--abstract like the other abstract figures; the thesis figure is not touched."),
            body=(fig("fig/draft_ea_vacuum_coast_bound.png", 420, "Draft: the abstract's copy, at column width.")
                  + fig("fig/results_vacuum_coast_bound.png", 600, "Thesis fig:vacuum_coast_bound, for comparison.")),
            rec="Add the figure, its citation and the README line as shown.",
            edits=[(ER, R1_TXT_OLD, R1_TXT_NEW), (ER, R1_FIG_OLD, R1_FIG_NEW), (README, R1_RM_OLD, R1_RM_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R11")
