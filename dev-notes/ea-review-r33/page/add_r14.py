import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
V1_OLD = r"""Without the rotation the gravity turn keeps \qty{3.36}{\tonne} less, close to the reference's \qty{3.30}{\tonne}, so its shortfall barely moves (Figure~\ref{fig:gt_factors}b)."""
V1_NEW = r"""Without the rotation the vehicle loses the \qty{441}{\m\per\s} launch-site credit, and every flight must supply it from its propellant: the gravity turn keeps \qty{3.36}{\tonne} less and the reference \qty{3.30}{\tonne} less (Figure~\ref{fig:gt_factors}b).
%
The two costs differ by only \qty{55}{\kg}, so the gravity turn's shortfall to the reference grows from \qty{0.58}{} to \qty{0.63}{\tonne}: the lost credit is paid almost equally by both, not worse by a law whose steering is fixed by its kick.
%
What separates them is gravity loss, which grows by \qty{34}{\m\per\s} for the gravity turn and by \qty{9}{\m\per\s} for the reference."""

R14 = dict(
    id="R14", title="14. §4.2: the rotation result explained",
    ask=("Section 4.2, line 92: it should be explained in a more comprehensive way, especially the sentence "
         "“close to the reference’s 3.30 t, so its shortfall barely moves”."),
    items=[
        dict(
            id="V-1", where="§4.2 Gravity Turn and the Modeling Factors, line 92 (ExtendedAbstract_resul.tex)",
            title="Say what is lost, that both flights pay it, and what the shortfall becomes",
            why=("The sentence compares two drops without saying what they are or what “shortfall” means here. "
                 "The rewrite names the cause (the 441 m/s launch-site credit, already given in §4.1), states both drops as costs of that one cause, "
                 "and gives the shortfall to the reference before and after: 0.58 t with rotation, 0.63 t without, so it moves by 55 kg. "
                 "The last sentence says where the 55 kg comes from: gravity loss rises 34 m/s for the gravity turn against 9 m/s for the reference. "
                 "Values from the Chapter 6 set (results_matrix.csv): gt_baseline 22 069.8 kg, gt_norot 18 711.4 kg, pmp_baseline 22 649.0 kg, pmp_norot 19 345.3 kg; "
                 "gravity loss 1 613.3 → 1 647.4 m/s and 1 483.7 → 1 492.3 m/s. "
                 "Cost: about two lines of the column."),
            rec="Replace the sentence with the three shown.",
            edits=[(ER, V1_OLD, V1_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R14")
