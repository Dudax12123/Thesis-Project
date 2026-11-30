import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
W1_OLD = r"""does no work, and the centrifugal work is \qty{5}{\m\per\s} (Figure~\ref{fig:gt_factors}c)."""
W1_NEW = r"""does no work, and the centrifugal acceleration, integrated along the velocity, adds \qty{5}{\m\per\s} to the speed (Figure~\ref{fig:gt_factors}c)."""

R15 = dict(
    id="R15", title="15. §4.2: the unit of the centrifugal term",
    ask="Section 4.2, line 94: why is the centrifugal unit in m/s?",
    items=[
        dict(
            id="W-1", where="§4.2 Gravity Turn and the Modeling Factors, line 94 (ExtendedAbstract_resul.tex)",
            title="It is a speed gain, not a work: say so",
            why=("The 5 m/s is a term of the velocity budget, the same budget that gives the gravity, drag and steering losses in m/s. "
                 "It is the centrifugal acceleration's component along the velocity, integrated over the flight: \u222b a_cf\u00b7v/|v| dt. "
                 "It is the gravity turn's budget residual: achieved 7 612.7 m/s against ideal 8 881.5 \u2212 losses 1 714.7 + launch-site gain 440.8 = 7 607.6 m/s, "
                 "so 5.1 m/s. Calling it \u201cwork\u201d is the problem: work per unit mass would be in J/kg, which is m\u00b2/s\u00b2. "
                 "The Coriolis half of the sentence is right as it stands, since that acceleration is perpendicular to the velocity and adds no speed. "
                 "The rewrite names the quantity and keeps the number. Cost: none, the line length barely changes."),
            rec="Replace \u201cthe centrifugal work is 5 m/s\u201d as shown.",
            edits=[(ER, W1_OLD, W1_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R15")
