import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
T1_A_OLD = r"""Figure~\ref{fig:reference} shows the atmospheric one and Table~\ref{tab:all} lists all three."""
T1_A_NEW = r"""Figure~\ref{fig:reference}a shows the atmospheric one and Table~\ref{tab:all} lists all three."""
T1_B_OLD = r"""The steering of the first burn is close to the linear tangent law (Figure~\ref{fig:reference}):"""
T1_B_NEW = r"""The steering of the first burn is close to the linear tangent law (Figure~\ref{fig:reference}b):"""
T1_C_OLD = r"""  \caption{The atmospheric optimal reference, with the linear tangent law fitted to the pitch of its first second-stage burn.}"""
T1_C_NEW = r"""  \caption{The atmospheric optimal reference: (a) profile; (b) steering of its first second-stage burn, with the linear tangent law fitted to the pitch.}"""

R12 = dict(
    id="R12", title="12. Figure 3: the steering angles in a panel of their own",
    ask=("In Figure 3 we can remove the pitch and the linear tangent dotted line and add another plot with the steering angles of the reference, "
         "the pitch and the linear tangent dotted line."),
    items=[
        dict(
            id="T-1", where="§4.1 The Optimal Reference: fig:reference (ea_reference_profile.png), its caption and two citations",
            title="Panel (a) the profile, panel (b) the steering of the first burn",
            why=("Panel (a) drops the pitch axis and the fitted line and keeps altitude, flight-path angle, thrust acceleration and dynamic "
                 "pressure (Mach stays out, as in Q-1). Panel (b) is new: the reference's angle of attack α and pitch θ over the first "
                 "second-stage burn, the arc the law is fitted to, with the least-squares linear tangent law dashed over the pitch (RMS 0.325°, "
                 "so the 0.32° stands). It is drawn over that burn only: before it the pitch equals γ with α = 0, which panel (a) already shows, "
                 "and the 3.9 s final burn would add nothing at this scale. α and θ get colours that no quantity of panel (a) uses. "
                 "One legend runs under both panels, so every label stays at 10 pt. Cost: the figure grows from 3.8 to 5.6 in, "
                 "about 1.8 in more of the column. "
                 "Text: the caption names both panels, and the two citations in §4.1 point to (a) and (b). "
                 "Code: ea_reference_profile in Plots/results_figures/extended_abstract.py is replaced by the two-panel version drawn here."),
            body=(fig("fig/draft_t1_reference_profile.png", 420, "Draft: (a) profile, (b) steering of the first second-stage burn.")
                  + fig("fig/ea_reference_profile.png", 420, "Now in the abstract (Q-1).")),
            rec="Apply the figure, the caption and the two citations as shown.",
            edits=[(ER, T1_A_OLD, T1_A_NEW), (ER, T1_B_OLD, T1_B_NEW), (ER, T1_C_OLD, T1_C_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R12")
