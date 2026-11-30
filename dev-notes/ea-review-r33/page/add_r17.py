import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
Y1_OLD = r"""The open-loop laws might have been expected to rank higher, since their family contains the optimal steering, and the bilinear form"""
Y1_NEW = r"""The open-loop laws might have been expected to rank higher, since without aerodynamic forces and with constant gravity their family contains the optimal steering (Section~\ref{ssec:guidance})~\cite{Ulrich}, and the bilinear form"""

R17 = dict(
    id="R17", title="17. §4.4: is the optimal-steering claim set up earlier, and cited?",
    ask="Section 4.4, line 159: has this been said in the introduction or background of the extended abstract? And does it have the needed citations?",
    items=[
        dict(
            id="Y-1", where="§4.4 The Remaining Laws, line 159 (ExtendedAbstract_resul.tex)",
            title="Yes in the background, cited there; line 159 neither points back nor states the conditions",
            why=("The background says it: §2 Guidance Laws (ssec:guidance), paragraph \u201cOpen-loop programs\u201d (backg line 208): "
                 "\u201cNeglecting aerodynamic forces and assuming constant gravity, the propellant-optimal thrust direction takes the bilinear tangent form, "
                 "which reduces to the linear tangent law \u2026 when the terminal downrange is free~\cite{Ulrich}.\u201d "
                 "That sentence also supports \u201cthe wider family\u201d: the linear form is a special case of the bilinear one. "
                 "The introduction does not say it. It names the linear tangent law only as the steering of PEG and the IGM. "
                 "Line 159 has no citation and no pointer back, and it drops the conditions. Without them, \u201ccontains the optimal steering\u201d reads as true for this flight, "
                 "which has drag and inverse-square gravity. The conditions are also half of why the laws can lose. "
                 "The rewrite adds the conditions, a pointer to the background section, and the background's own citation. "
                 "The citation is the one the background already uses (Walter, Astronautics, 2019); I have not rechecked it against the book. "
                 "Cost: about one line."),
            rec="Add the conditions, the section reference and the citation as shown.",
            edits=[(ER, Y1_OLD, Y1_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R17")
