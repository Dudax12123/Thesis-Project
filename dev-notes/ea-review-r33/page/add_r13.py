import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
U1_A_OLD = r"""staging at \qty{96}{\km} (Figure~\ref{fig:peg}), and the law"""
U1_A_NEW = r"""staging at \qty{96}{\km} (Figure~\ref{fig:peg}a), and the law"""
U1_B_OLD = r"""so the shortfall grows to \qty{7.43}{\tonne}: the loss lies in the arc structure, not in the environment.
"""
U1_B_NEW = r"""so the shortfall grows to \qty{7.43}{\tonne}: the loss lies in the arc structure, not in the environment.
%
With the atmosphere the drag loss is only \qty{23}{\m\per\s} (Figure~\ref{fig:peg}b), and the dynamic pressure peaks at \qty{41}{\kilo\pascal} after \qty{61}{\s}, against the \qty{28}{\kilo\pascal} of the flown Intelsat~35e ascent, which throttled its first stage down from $48$ to \qty{67}{\s}~\cite{TelemetryData_shahar603} (Figure~\ref{fig:peg}c).
"""
U1_C_OLD = r"""  \caption{Powered explicit guidance aimed at the orbit, against the reference: altitude.}"""
U1_C_NEW = r"""  \caption{Powered explicit guidance aimed at the orbit: (a) altitude, against the reference; (b) cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere; (c) dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}"""
U1_BIB_OLD = r"""  isbn      = {978-1-119-15782-3}
}
"""
U1_BIB_NEW = U1_BIB_OLD + r"""
@misc{TelemetryData_shahar603,
  author       = {{shahar603}},
  title        = {Telemetry-Data: Telemetry of {SpaceX} Launch Webcasts},
  year         = {2019},
  url          = {https://github.com/shahar603/Telemetry-Data},
  urldate      = {2026-10-09},
  note         = {Extracted with SpaceXtract, https://github.com/shahar603/SpaceXtract. Accessed: 2026-10-09}
}
"""

R13 = dict(
    id="R13", title="13. Figure 6: the PEG atmosphere panels",
    ask="In Figure 6 the PEG atmosphere-related plots are not in the report, and I want them to be.",
    items=[
        dict(
            id="U-1", where="§4.3 Explicit Guidance: fig:peg (ea_peg.png), its caption, two citations, one new sentence and one bib entry",
            title="Panels (b) losses and (c) dynamic pressure from the thesis's fig:peg_atmosphere",
            why=("Figure 6 now carries the thesis's PEG atmosphere study (fig:peg_atmosphere, §6.3.1). "
                 "Its panel (a), altitude against downrange, is not repeated: Figure 6(a) already shows PEG with and without the atmosphere against time. "
                 "(b) is the cumulative gravity (solid) and drag (dashed) loss of PEG with and without the atmosphere, in the colours of (a). "
                 "(c) is the dynamic pressure of PEG with the atmosphere up to separation, beside the flown Intelsat 35e ascent (dotted) with its throttle-down shaded, "
                 "exactly as in the thesis. All text is at 10 pt, and the figure is 3.07 in wide. "
                 "Cost: the figure grows from 3.35 to 6.6 in, about a third of a column more. "
                 "Text: the staging citation points to (a). A new sentence after the no-atmosphere result cites (b) and (c), with values read from the runs: "
                 "drag loss 23 m/s; PEG peaks at 41 kPa at 61 s; Intelsat 35e at 28 kPa. "
                 "It cites the webcast telemetry the thesis uses, so TelemetryData_shahar603 is copied into the abstract's bib. "
                 "Code: ea_peg in Plots/results_figures/extended_abstract.py gains the two panels."),
            body=(fig("fig/draft_u1_peg.png", 420, "Draft: (a) altitude, (b) losses, (c) dynamic pressure.")
                  + fig("fig/ea_peg.png", 420, "Now in the abstract.")),
            rec="Apply the figure, the caption, the new sentence, the citations and the bib entry as shown.",
            edits=[(ER, U1_A_OLD, U1_A_NEW), (ER, U1_B_OLD, U1_B_NEW), (ER, U1_C_OLD, U1_C_NEW), (EBIB, U1_BIB_OLD, U1_BIB_NEW)]),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R13")
