"""Request 32 (2026-10-25): study the atmosphere on the references, not on PEG; Figure 4 gains the flown Intelsat 35e q."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
open(os.path.join(H, "content_before_r32.py"), "w", encoding="utf-8").write(s)

TI, TM, TR6, TC = "Thesis_Introduction.tex", "Thesis_Methodology.tex", "Thesis_Results.tex", "Thesis_Conclusions.tex"

Q_WHY = ("Checked against the archives: the first stage is the same vehicle and engine in every case, but each kick shapes "
         "its path, so the peak dynamic pressure is not common to all cases. Across the atmospheric cases it runs from "
         "38.4 kPa (PEG, direct insertion) to 54.5 kPa (the reference), and the reference is the highest of all: it stages "
         "lowest, at 59 km, so it stays longest in dense air. The segmented cases, which fly near its kick, reach 53.2-53.4 kPa; "
         "the gravity turn 48.4; PEG 40.9. So the reference shows the worst case, not the typical one, and the sentence says "
         "so. The flown Intelsat 35e curve is the one the PEG figure draws now: shahar603 webcast telemetry, q recomputed "
         "with the simulator's atmosphere, peak 27.9 kPa at 84 s, after the throttle-up.")

R32 = dict(
    id="R32", title="32. The atmosphere studied on the references, not on PEG",
    ask=("We do not need PEG to study the presence of the atmosphere. The first stage is equal in every case, so the "
         "references can be used: add to the dynamic pressure already plotted in Figure 4 a dotted line with the dynamic "
         "pressure of the Intelsat 35e ascent. Present the knock-on edits to the methodology and to the thesis here."),
    items=[
        dict(id="AT-1", where="§4.1 The Optimal Reference, Figure 4 (fig:reference) and its caption; extended_abstract.py",
             title="Figure 4: the flown Intelsat 35e dynamic pressure, dotted in the dynamic-pressure colour",
             why=("Drawn by ea_reference_profile() with three additions: the flight's q dotted on the reference's q axis, cut "
                  "at the same 65 km at which the reference's curve ends; a legend entry 'Intelsat 35e, flown'; and the figure "
                  "0.22 in taller, since the legend now has four rows and the fourth would print into the steering panel. "
                  "The throttle-down band of the PEG figure is not drawn: the panel already shades the coast, and a second "
                  "grey band would read as one. The throttle-down times go into the sentence of AT-2 instead. " + Q_WHY),
             body=('<figure class="fig"><img src="fig/draft_ea_reference_q.png" alt="Draft: Figure 4 with the flown Intelsat 35e dynamic pressure" '
                   'style="max-width:420px;width:100%"></figure><p class="tcap">Draft, at column width.</p>'),
             rec="Change the figure and the caption as shown.",
             edits=[("@@ER@@",
                     r"\caption{The atmospheric optimal reference: altitude, flight-path angle, thrust acceleration and dynamic pressure.}",
                     r"\caption{The atmospheric optimal reference: altitude, flight-path angle, thrust acceleration and dynamic pressure, with that of the flown Intelsat~35e ascent dotted.}")]),
        dict(id="AT-2", where="§4.1 The Optimal Reference, the paragraph after Figure 5 (ExtendedAbstract_resul.tex)",
             title="The atmosphere's cost and the dynamic-pressure comparison move to the reference",
             why=("The drag-free reference already gives what the atmosphere costs: 1.89 t and 183 m/s of ideal ΔV. The clause "
                  "adds how much of that is drag (48 m/s); the abstract never defines the pressure loss, so it is left out "
                  "here and kept in the thesis. The comparison with Intelsat 35e is the sentence that now sits in §4.3, moved "
                  "and re-numbered for the reference. " + Q_WHY),
             rec="Replace the sentence as shown.",
             edits=[("@@ER@@",
                     r"Without the atmosphere the reference keeps \qty{1.89}{\tonne} more, through \qty{183}{\m\per\s} less ideal $\Delta V$; without the rotation it keeps \qty{3.30}{\tonne} less (Section~\ref{ssec:res_gt}).",
                     r"Without the atmosphere the reference keeps \qty{1.89}{\tonne} more, through \qty{183}{\m\per\s} less ideal $\Delta V$, \qty{48}{\m\per\s} of it drag; without the rotation it keeps \qty{3.30}{\tonne} less (Section~\ref{ssec:res_gt})."
                     "\n%\n"
                     r"With the atmosphere its dynamic pressure peaks at \qty{55}{\kilo\pascal} after \qty{71}{\s}, the highest of any case, since it stages lowest, against \qtyrange{38}{53}{\kilo\pascal} for the others and the \qty{28}{\kilo\pascal} of the flown Intelsat~35e ascent, which throttled its first stage down from $48$ to \qty{67}{\s}~\cite{TelemetryData_shahar603} (Figure~\ref{fig:reference}); the model neither throttles nor limits the load.")]),
        dict(id="AT-3", where="§4.3 Powered Explicit Guidance: the last two sentences, fig:peg_q, and the 'No atmosphere' curve of fig:peg",
             title="PEG loses its atmosphere sentences and its dynamic-pressure figure",
             why=("With the atmosphere studied on the references, the drag-free PEG case no longer has a place in the abstract. "
                  "What goes: the 1.24 t / 7.43 t sentence, the 41 kPa sentence (its content moves to §4.1 by AT-2) and fig:peg_q. "
                  "What is lost: the finding that PEG's shortfall lies in the arc structure, not in the environment. §4.4 "
                  "Segmented Guidance makes that point more directly (aimed at the waypoint, the same law recovers 6.0 of the "
                  "6.8 t), so the abstract does not need it. Code on approval: ea_peg() draws only the altitude, without the "
                  "drag-free curve, and stops writing ea_peg_dynamic_pressure.png; that file and its README line are removed. "
                  "Figures after it renumber by one."),
             rec="Delete the two sentences and the figure; redraw fig:peg without the drag-free curve.",
             edits=[("@@ER@@",
                     "\n%\n" r"Without the atmosphere the law keeps \qty{1.24}{\tonne} more, but the drag-free reference gains more still, so the shortfall grows to \qty{7.43}{\tonne}: the loss lies in the arc structure, not in the environment."
                     "\n%\n" r"With the atmosphere the drag loss is only \qty{23}{\m\per\s}, and the dynamic pressure peaks at \qty{41}{\kilo\pascal} after \qty{61}{\s}, against the \qty{28}{\kilo\pascal} of the flown Intelsat~35e ascent, which throttled its first stage down from $48$ to \qty{67}{\s}~\cite{TelemetryData_shahar603} (Figure~\ref{fig:peg_q})." "\n",
                     "\n"),
                    ("@@ER@@",
                     "\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_dynamic_pressure.png}\n  \\caption{Powered explicit guidance: dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}\n  \\label{fig:peg_q}\n\\end{figure}\n\n",
                     ""),
                    ("@@README@@",
                     "  Figures/ea_peg_dynamic_pressure.png         make_all --abstract (Plots/results_figures/extended_abstract.py)\n",
                     "")]),
        dict(id="AT-4", where="Table tab:all, the 'No atmosphere' group; tables.py",
             title="The all-cases table drops the drag-free PEG row",
             why=("The 'No atmosphere' group keeps the reference alone. Code on approval: tables.py's abstract table loses "
                  "peg_vacuum from that group; Tables/ea_all_cases.tex is regenerated, never edited by hand. No other row "
                  "changes."),
             rec="Regenerate the table without the row.", edits=[]),
        dict(id="AT-5", where="§3.5 Experimental Design and its Table 3 (ExtendedAbstract_imple.tex); §1 Introduction",
             title="Sixteen cases, and where the atmosphere is varied",
             why=("The case count falls from seventeen to sixteen in the table caption and the introduction. The table's PEG row "
                  "loses 'no atmosphere'. The sentence on the secondary factors names which law carries which, and says why "
                  "the atmosphere goes on the reference: it acts mainly on the first stage, the same vehicle and engine in "
                  "every case."),
             rec="Apply the edits as shown.",
             edits=[("@@EM@@",
                     r"The secondary factors do not act on every law alike, so they are varied around two laws of opposite kinds rather than across all of them.",
                     r"The secondary factors do not act on every law alike, so they are varied around two laws of opposite kinds, the gravity turn and PEG, rather than across all of them; the atmosphere, which acts mainly on the first stage that every case flies with the same vehicle and engine, is varied on the reference alone."),
                    ("@@EM@@", r"\caption{The seventeen cases.}", r"\caption{The sixteen cases.}"),
                    ("@@EM@@", r"PEG            & baseline; direct insertion; no atmosphere \\",
                     r"PEG            & baseline; direct insertion \\"),
                    ("@@EI@@", "comparison of seventeen trajectories", "comparison of sixteen trajectories")]),
        dict(id="AU-1", where="Thesis §6.1 The Optimal Reference: Figure 6.1 (fig:reference_card), its caption, and the environment paragraph",
             title="Thesis: the same dotted Intelsat 35e line on the atmospheric reference, and the comparison sentence",
             why=("The thesis counterpart of AT-1 and AT-2. Panel (a) of fig:reference_card (sec63.reference_profiles) gets the "
                  "flight's q dotted on its q axis, as in the abstract draft; I will draft it on approval. The sentence keeps "
                  "the thesis's wording on how the flight's q is recomputed, which moves here from §6.3.3. " + Q_WHY),
             rec="Change the figure, caption and paragraph as shown.",
             edits=[(TR6, r"\caption{The three optimal references: (a) atmospheric, (b) drag-free, (c) non-rotating.}",
                     r"\caption{The three optimal references: (a) atmospheric, with the dynamic pressure of the flown Intelsat~35e ascent dotted, (b) drag-free, (c) non-rotating.}"),
                    (TR6, "second each and a credit equal to the speed of the launch site.\n",
                     "second each and a credit equal to the speed of the launch site.\n"
                     r"With the atmosphere the reference's dynamic pressure peaks at \qty{55}{\kilo\pascal} after \qty{71}{\s}"
                     "\n"
                     r"(Figure~\ref{fig:reference_card}a), the highest of any case, since it stages lowest; the others"
                     "\n"
                     r"peak at \qtyrange{38}{53}{\kilo\pascal}. The flown Intelsat~35e ascent, which throttled its first"
                     "\n"
                     r"stage down from $48$ to \qty{67}{\s}~\cite{TelemetryData_shahar603}, peaked at \qty{28}{\kilo\pascal},"
                     "\n"
                     r"its dynamic pressure recomputed from its webcast speed and altitude with the simulator's"
                     "\n"
                     r"atmosphere. The model neither throttles nor limits the load." "\n")]),
        dict(id="AU-2", where="Thesis §6.3 Powered Explicit Guidance: opening paragraph, §6.3.3 Atmosphere with fig:peg_atmosphere, the Discussion paragraph, tab:peg_results",
             title="Thesis: §6.3 loses its drag-free case",
             why=("The subsection Atmosphere and its figure go whole; its q comparison moves to §6.1 (AU-1). The Discussion's "
                  "paragraph on removing the atmosphere goes except its last sentence, which leads into §6.4 and joins the "
                  "direct-insertion paragraph. tab:peg_results is generated: tables.py drops the peg_vacuum row, leaving the "
                  "gravity turn and two PEG cases. No label in this section is cited from elsewhere (checked: "
                  "ssec:peg_atmosphere and fig:peg_atmosphere are used only here)."),
             rec="Apply the edits as shown and regenerate the table.",
             edits=[(TR6, "flown under the coast-parameter and direct-insertion architectures, and without the atmosphere\n(Section~\\ref{ssec:one_factor}). Figure~\\ref{fig:peg_architectures} compares the two\n",
                     "flown under the coast-parameter and direct-insertion architectures\n(Section~\\ref{ssec:one_factor}). Figure~\\ref{fig:peg_architectures} compares the two\n"),
                    (TR6, "Table~\\ref{tab:peg_results} lists, for the three cases and the gravity-turn baseline, the\n",
                     "Table~\\ref{tab:peg_results} lists, for the two cases and the gravity-turn baseline, the\n"),
                    (TR6, "%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%\n\n\\subsection{Atmosphere}\n\\label{ssec:peg_atmosphere}\n\n"
                          "Figure~\\ref{fig:peg_atmosphere} compares the law flown with and without the atmosphere: (a) the altitude against downrange,\n"
                          "(b) the cumulative gravity and drag losses and (c) the dynamic pressure of the flight with\n"
                          "the atmosphere, beside that of the flown Intelsat~35e ascent, which throttled its first stage down\n"
                          "from $48$ to \\qty{67}{\\s}~\\cite{TelemetryData_shahar603}; the flight's dynamic pressure is\n"
                          "recomputed from its webcast speed and altitude with the simulator's atmosphere. Both flights are direct insertions, with coasts of\n"
                          "$0.01$ and \\qty{0.3}{\\s}, so they differ in environment alone; their budgets are in\n"
                          "Table~\\ref{tab:loss_budget} (Section~\\ref{section:losses}).\n\n"
                          "\\begin{figure}[htbp]\n  \\centering\n  \\resultsfig{results_peg_atmosphere}\n"
                          "  \\caption{Powered explicit guidance with and without the atmosphere: (a) altitude;\n"
                          "    (b) cumulative losses; (c) dynamic pressure with the atmosphere, and that of the flown\n"
                          "    Intelsat~35e ascent, throttled down through maximum dynamic pressure.}\n"
                          "  \\label{fig:peg_atmosphere}\n\\end{figure}\n\n",
                     ""),
                    (TR6, "burn of about \\qty{23}{\\kg} would remove.\n\n"
                          "Removing the atmosphere confirms that the loss lies in the arc structure rather than in the\n"
                          "environment. The law keeps \\qty{1.24}{\\tonne} more: the \\qty{23}{\\m\\per\\s} of drag and \\qty{65}{\\m\\per\\s} of pressure loss\n"
                          "vanish, and the steering loss falls by \\qty{108}{\\m\\per\\s} through a different staging state. The\n"
                          "drag-free reference gains more, \\qty{1.89}{\\tonne}, so the shortfall grows from \\qtyrange{6.79}{7.43}{\\tonne}. The law\n"
                          "cannot follow the lower staging and long coast\n"
                          "through which the optimum exploits the drag-free environment.\n"
                          "Section~\\ref{section:segmented_results}",
                     "burn of about \\qty{23}{\\kg} would remove.\n"
                     "Section~\\ref{section:segmented_results}")]),
        dict(id="AU-3", where="Thesis Chapter 5, One Factor at a Time and the case table (Thesis_Methodology.tex); case count in Ch 1, 5 and 6",
             title="Thesis: the atmosphere is varied on the reference; sixteen cases",
             why=("The rationale for the drag-free PEG run ('shows how a law steering to its terminal state absorbs a "
                  "different staging state') goes, and the reason the atmosphere sits on the reference takes its place. The "
                  "generic argument for varying factors around one law used the atmosphere as its example; it now uses the "
                  "rotation, which is still varied around a law. 'Seventeen' becomes 'sixteen' in all six places "
                  "(Introduction, Methodology four times, Results opening)."),
             rec="Apply the edits as shown.",
             edits=[(TM, "secondary factors do not act on the laws identically: what the atmosphere costs a passive\n",
                     "secondary factors do not act on the laws identically: what the rotation costs a passive\n"),
                    (TM, "length from the optimizer, and the atmosphere, whose effect falls on the first stage that every\n"
                         "law flies alike, so that the drag-free run shows how a law steering to its terminal state\n"
                         "absorbs a different staging state. The five remaining laws are each flown once, at the\n"
                         "baseline. The\n"
                         "indirect optimal-control trajectory is computed as the reference in each of the three\n"
                         "environments flown: atmospheric, drag-free and non-rotating.\n",
                     "length from the optimizer. The five remaining laws are each flown once, at the\n"
                     "baseline. The\n"
                     "indirect optimal-control trajectory is computed as the reference in each of the three\n"
                     "environments flown: atmospheric, drag-free and non-rotating. The atmosphere is varied on the\n"
                     "reference alone: it acts mainly on the first stage, which every case flies with the same\n"
                     "vehicle and engine, shaped only by its kick, and the drag-free reference measures what it\n"
                     "costs the best ascent each environment allows.\n"),
                    (TM, "    \\texttt{peg\\_vacuum} & PEG, vector predictor--corrector & no atmosphere \\\\\n", ""),
                    (TM, "reports seventeen trajectories.", "reports sixteen trajectories."),
                    (TM, "bounds the design at seventeen trajectories", "bounds the design at sixteen trajectories"),
                    (TM, "lists the seventeen cases, each", "lists the sixteen cases, each"),
                    (TM, "\\caption{The seventeen cases.}", "\\caption{The sixteen cases.}"),
                    (TR6, "fixed the seventeen cases,", "fixed the sixteen cases,"),
                    (TI, "baseline mission and the seventeen cases flown,", "baseline mission and the sixteen cases flown,")]),
        dict(id="AU-4", where="Thesis §6.5 Comparison and Loss Budget; Conclusions finding 2; the plot library",
             title="Thesis: the drag-free PEG case leaves the comparison, the loss budget and the conclusions",
             why=("The comparison's 'environment variants' sentence keeps the non-rotating gravity turn alone. Conclusions "
                  "finding 2 loses its 1.24 t / 7.43 t sentence; the waypoint result after it carries the finding. The loss "
                  "ranges quoted in §6.5 do not move: PEG without the atmosphere sat inside each of them (gravity 2045 m/s "
                  "within 2026-2302; no drag or pressure loss). Code on approval: peg_vacuum leaves REPORTED_CASES in _data.py "
                  "and joins the archived-but-unreported cases, so tab:loss_budget, fig:loss_budget and "
                  "fig:accuracy_vs_propellant drop it; peg_atmosphere() leaves make_all and results_peg_atmosphere.png is "
                  "deleted from Figures/. The archive itself stays in the results set."),
             rec="Apply the edits as shown and regenerate the figures and tables.",
             edits=[(TR6, "The environment variants stay beside their law:\n"
                          "\\qty{0.63}{\\tonne} for the non-rotating gravity turn, \\qty{7.43}{\\tonne} for powered explicit guidance without the\n"
                          "atmosphere. Every case",
                     "The environment variant stays beside its law:\n"
                     "\\qty{0.63}{\\tonne} for the non-rotating gravity turn. Every case"),
                    (TC, "\\qty{6.79}{\\tonne} short, and the Apollo law behaves alike. Without the atmosphere, powered explicit guidance\n"
                         "        keeps \\qty{1.24}{\\tonne} more but its reference gains more still, so its shortfall grows\n"
                         "        to \\qty{7.43}{\\tonne}: the loss lies in the arc structure, not in the environment. Aimed at the reference's coast-start\n",
                     "\\qty{6.79}{\\tonne} short, and the Apollo law behaves alike. Aimed at the reference's coast-start\n")]),
    ])

block = "\nR32 = " + repr(R32).replace("'@@ER@@'", "ER").replace("'@@EM@@'", "EM").replace("'@@EI@@'", "EI").replace("'@@README@@'", "README") + "\n"
old = ", R31]\n"
assert s.count(old) == 1 and "\nR32 = " not in s
s = s.replace("\nREQUESTS = [", block + "\nREQUESTS = [").replace(old, ", R31, R32]\n")
open(p, "w", encoding="utf-8").write(s)
print("ok")
