import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
X1_OLD = r"""Aimed instead at the reference's coast-start waypoint, the same law recovers $6.0$ of the \qty{6.8}{\tonne} (Figure~\ref{fig:segmented}, Table~\ref{tab:all})."""
X1_NEW = r"""The rest of this section concerns the segmented mode, which gives the first burn an intermediate target (Figure~\ref{fig:arc_structures}).
%
In it the gravity turn flies the ascent up to a hand-off altitude, and PEG flies the remainder: its first burn is aimed at the reference's coast-start waypoint instead of the orbit, and both of its burns end on its own time-to-go, while the swarm chooses the hand-off altitude, the kick and the coast.
%
Aimed at the waypoint, PEG recovers $6.0$ of the \qty{6.8}{\tonne} (Figure~\ref{fig:segmented}, Table~\ref{tab:all})."""

R16 = dict(
    id="R16", title="16. §4.3: say that the discussion turns to the segmented case",
    ask="Section 4.3, line 141: there should be a clear explanation that the following discussion is about the segmented case.",
    items=[
        dict(
            id="X-1", where="§4.3 Powered Explicit Guidance and the Coast-Start Waypoint, line 141 (ExtendedAbstract_resul.tex)",
            title="Open the paragraph by naming the segmented mode and what it changes",
            why=("Line 141 moves from PEG under the coast-parameter architecture to the segmented case with only \u201cAimed instead at\u2026\u201d, "
                 "and \u201cthe same law\u201d hides that PEG is now the second law of a schedule. "
                 "The rewrite opens with one sentence that says the rest of §4.3 is the segmented mode, pointing to its arc structure in Figure 2 (fig:arc_structures, §3). "
                 "A second sentence says what the mode is in this case: the gravity turn up to the hand-off altitude, then PEG; "
                 "PEG's first burn aimed at the coast-start waypoint rather than the orbit; both burns ended on PEG's own time-to-go; "
                 "the swarm choosing the hand-off altitude, the kick and the coast. "
                 "This matches the matrix cases (SEGMENTED_LAW_TERMINATED_ARCS on, decision vector [\u0394t_c, \u03b3_p] plus the hand-off altitude) and the two \u201cSegmented\u201d rows of Table 1. "
                 "The result sentence then names PEG instead of \u201cthe same law\u201d. The hand-off sentence further down (line 149) reads correctly after this and is unchanged. "
                 "Cost: about three lines of the column."),
            rec="Replace line 141 with the three sentences shown.",
            edits=[(ER, X1_OLD, X1_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R16")
