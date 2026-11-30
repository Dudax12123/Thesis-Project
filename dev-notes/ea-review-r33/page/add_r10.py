import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
Q1_OLD = r"""The steering of the first burn is close to the linear tangent law: fitted by least squares,"""
Q1_NEW = r"""The steering of the first burn is close to the linear tangent law (Figure~\ref{fig:reference}): fitted by least squares,"""
Q1_CAP_OLD = r"""  \caption{The atmospheric optimal reference.}"""
Q1_CAP_NEW = r"""  \caption{The atmospheric optimal reference, with the linear tangent law fitted to the pitch of its first second-stage burn.}"""

R10 = dict(
    id="R10", title="10. Figure 3: the pitch and its linear-tangent fit in place of Mach",
    ask=("In Figure 3, instead of the Mach we can input the steering angle, so we can reference the figure when saying that the steering of "
         "the first burn is close to the linear tangent law, departing from the pitch flown by 0.32° root mean square."),
    items=[
        dict(
            id="Q-1", where="§4.1 The Optimal Reference: fig:reference (ea_reference_profile.png), its caption, and the tangent-law sentence",
            title="Replace Mach with the second-stage pitch θ and the fitted law, and cite the figure",
            why=("The draft swaps the Mach curve and axis for the pitch θ over the second-stage burns, on its own axis (0–20°), with the "
                 "least-squares linear tangent law dashed over the first burn: the same fit as thesis fig:reference_tangent_fit. "
                 "Its RMS is 0.325°, so the 0.32° in the text stands. "
                 "I drew the pitch, not the angle of attack: the tangent law is a law for θ, so the fit can only be overlaid on θ. "
                 "Before stage 2 the pitch equals γ (α = 0), so it is drawn over the burns only, where the two differ. "
                 "The figure is 0.18 in taller for the extra legend row; every label stays at 10 pt. The text never mentions Mach, so "
                 "nothing else depends on it. "
                 "Code: ea_reference_profile in Plots/results_figures/extended_abstract.py, redrawn with make_all --abstract from the "
                 "Chapter 6 results set (the current figure reproduces from it pixel for pixel). The thesis figures are not touched."),
            body=(fig("fig/draft_ea_reference_profile.png", 420, "Draft: pitch θ and the fitted linear tangent law in place of Mach.")
                  + fig("fig/ea_reference_profile.png", 420, "Now in the abstract.")),
            rec="Apply the figure change, the caption and the citation as shown.",
            edits=[(ER, Q1_OLD, Q1_NEW), (ER, Q1_CAP_OLD, Q1_CAP_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R10")
