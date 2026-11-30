r"""Request 33 (2026-10-25): the references and gravity-turn rows refined with Stage-2 drag and
pressure thrust at a 5000 s coast bound; §4.1's coast-bound paragraph removed; Table 3, the
figures and every dependent number updated. Numbers from the scratch set
Tese/src/Output/results_matrix_s2aero_c5000_20261025 (session 3c8c507c, c5000/ea_numbers.py)."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
open(os.path.join(H, "content_before_r33.py"), "w", encoding="utf-8").write(s)

THESIS = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
RES = open(os.path.join(THESIS, "ExtendedAbstract", "ExtendedAbstract_resul.tex"), encoding="utf-8").read()
lines = RES.split("\n")
# l.71 (blank) .. l.87 (\end{figure}): the coast-bound paragraph and fig:coast_bound
BLOCK = "\n".join(lines[70:87]) + "\n"
assert BLOCK.startswith("\nEvery search and refinement bounds the coast") and BLOCK.endswith("\\end{figure}\n"), BLOCK[:80]


def img(src, w, cap):
    return (f'<figure class="fig"><img src="{src}" alt="{cap}" style="max-width:{w}px;width:100%"></figure>'
            f'<p class="tcap">{cap}</p>')


def pair(name, cap):
    return (img(f"fig/c5k_{name}.png", 400, f"Draft: {cap}, from the new set.")
            + img(f"fig/cur_{name}.png", 400, f"Now in the abstract: {cap}."))


def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


RUNS = table(
    ["Case", "Seed", "Propellant left", "Coast", "Lowest point in coast", "Now in the abstract"],
    [["Reference, atmospheric", "3 (reported)", "22 633.9 kg", "1840 s (free)", "climbs from 135 km", "22 649.0 kg, 1823 s"],
     ["", "1, 2, 42", "22 600.1–22 634.7 kg", "1795–1898 s", "climbs from 136–140 km", ""],
     ["", "4", "<b>22 783.1 kg</b>", "2481 s", "starts at 118 km", ""],
     ["Reference, drag-free", "3 (best)", "25 206.5 kg", "3091 s", "<b>13 km</b>, 1018 s below 65 km", "24 536.4 kg, 1987 s (2000 s bound)"],
     ["", "1, 2, 4, 42", "24 920.1–25 181.2 kg", "3046–3269 s", "11–24 km", ""],
     ["Reference, non-rotating", "3 (best)", "19 553.9 kg", "2473 s", "starts at 111 km", "19 345.3 kg, 1879 s"],
     ["", "1, 2, 4, 42", "19 491.3–19 535.3 kg", "2252–2822 s", "starts at 111–121 km", ""],
     ["Segmented, optimized hand-off", "—", "21 928.1 kg (re-flown, 7.9 h)", "1679 s", "climbs from 135 km", "21 876.9 kg"],
     ["Segmented, fixed hand-off", "—", "21 821.6 kg (re-flown, 5.8 h)", "1679 s", "climbs from 135 km", "21 819.9 kg"],
     ["Gravity turn, baseline", "—", "22 473.7 kg", "3240 s (free)", "106 km, 6.5 m/s of drag there", "22 069.8 kg, 2000 s (bound)"],
     ["Gravity turn, non-rotating", "—", "19 112.7 kg", "3325 s (free)", "126 km, 0.9 m/s", "18 711.4 kg, 2000 s"],
     ["Gravity turn, sea-level engine", "—", "19 510.2 kg", "3333 s (free)", "103 km, 10.1 m/s", "19 084.6 kg, 2000 s"],
     ["Gravity turn, apogee check", "—", "22 315.8 kg (re-flown)", "2721 s", "climbs from 174 km", "22 315.9 kg"]])

TAB3 = table(
    ["Row of Table 3", "Prop. left [t]", "h<sub>MECO</sub> [km]", "Coast [s]", "Gravity loss [m/s]", "Steering [m/s]"],
    [["Reference (indirect PMP)", "22.65 → <b>22.63</b>", "59.3", "1822.8 → <b>1839.9</b>", "1484 → <b>1483</b>", "34"],
     ["Gravity turn", "22.07 → <b>22.47</b>", "71.3 → <b>65.9</b>", "2000.0 → <b>3240.1</b>", "1613 → <b>1543</b>", "0"],
     ["Segmented, optimized hand-off", "21.88 → <b>21.93</b>", "61.1 → <b>59.7</b>", "1662.8 → <b>1678.6</b>", "1497 → <b>1487</b>", "124 → <b>123</b>"],
     ["Segmented, fixed hand-off", "21.82", "61.5 → <b>61.9</b>", "1662.8 → <b>1679.3</b>", "1498 → <b>1501</b>", "132 → <b>127</b>"],
     ["No atmosphere: Reference", "24.54 → <b>25.21</b>", "60.2 → <b>52.2</b>", "1987.3 → <b>3091.3</b>", "1417 → <b>1335</b>", "32 → <b>35</b>"],
     ["Non-rotating: Reference", "19.35 → <b>19.55</b>", "62.8 → <b>59.8</b>", "1878.9 → <b>2472.9</b>", "1492 → <b>1452</b>", "40 → <b>42</b>"],
     ["Non-rotating: Gravity turn", "18.71 → <b>19.11</b>", "75.8 → <b>71.1</b>", "2000.0 → <b>3324.8</b>", "1647 → <b>1580</b>", "0"],
     ["Sea-level engine: Gravity turn", "19.08 → <b>19.51</b>", "72.0 → <b>67.3</b>", "2000.0 → <b>3332.9</b>", "1720 → <b>1640</b>", "0"]])

SEG = ("Seed 3's waypoint barely moves (coast start 134.8 against 135.4 km, coast 1840 against 1823 s), so the two "
       "segmented cases, flown at the old waypoint, still match the reference they are compared with.")

R33 = dict(
    id="R33", title="33. Stage-2 drag and pressure thrust, coast bound 5000 s",
    ask=("Let's start by making changes to the extended abstract and then we can put them in the thesis. Use the newly "
         "implemented refinement with the drag and thrust losses enabled in stage 2 to substitute the current reference "
         "and gravity turn results. Remove section 4.1 lines 72 through 87, because now we won't have to explain that a "
         "higher coast bound means a dip in the atmosphere. Set the bound to 5000 s for every refined run and rerun the "
         "ones that aren't run yet (reference and gt). Also update Table 3 with the new values and update the plots and "
         "tables needed. Put all your recommendations in the artifact."),
    items=[
        dict(id="AV-0", where="What was run (code aefa15f + one fix; scratch set Output/results_matrix_s2aero_c5000_20261025)",
             title="Every refinement re-run at 5000 s with Stage-2 drag and pressure thrust",
             why=("All runs use STAGE2_DRAG = True and THRUST_2_MODE = \"pressure\". "
                  "The references are refined from all five 750×1500 swarms of each environment (first pass only, as chosen on 7 Oct). "
                  "The gravity-turn rows are refined from their 250×1000 swarm points. "
                  "With drag on, no atmospheric coast reaches the bound, and none falls below 103 km. "
                  "Measured, not assumed: the six other coast-parameter laws (PEG, Apollo, CPR, linear and bilinear tangent, "
                  "exponential), re-flown from their stored decision vectors with both switches on, reach insertion within "
                  "10.3 m and 0.021 m/s of their reported states (under 1 kg), so their searches were not repeated. "
                  "PEG by direct insertion and the two segmented cases were not re-flown: the first burns without a coast "
                  "from 108 km, and the others coast from 135 km, climbing. Re-flown with the switches, the apogee check keeps 0.1 kg less; its Chapter 6 row is kept, "
                  "because the re-flight's wall time, measured on an idle core, would halve its cost-table entry for no "
                  "physical reason. "
                  "One code fix was needed: with the switches on, the apogee check's coast crashed in solve_ivp. The cause "
                  "was np.arange rounding its last output time past the end of the span. The grid is now trimmed to the span "
                  "(rocket_ascent._coast_to_apoapsis); that changes nothing for any run that worked before. It is not committed yet."),
             body=RUNS,
             rec="Nothing to apply here; AV-1 to AV-3 are the decisions, AV-4 onwards the edits.", edits=[]),
        dict(id="AV-1", where="Decision: which atmospheric reference",
             title="Decided: seed 3 for every reference (seed 4 would have kept 149 kg more)",
             why=("<b>Decided (you, in the chat, 2026-10-25): seed 3 for everything, and the two segmented cases re-flown "
                  "against it. Both finished overnight (5.8 and 7.9 h, at 250×1000, from a frozen worktree at aefa15f): their "
                  "rows are in Table 3 (AV-4), the figure in AV-5 and the §4.4 text in AV-17.</b> "
                  "With Stage-2 drag the five seeds no longer agree within 45 kg, as they did when you chose seed 3. "
                  "Four of them (seeds 1, 2, 3 and 42) refine to 22 600–22 635 kg with a coast of 1795–1898 s. "
                  "Seed 4 refines to 22 783.1 kg with a coast of 2481 s, the same long-coast family as every non-rotating "
                  "extremal (2252–2822 s). "
                  "The drafts below use seed 3: it keeps your rule, and its coast-start waypoint barely moves. " + SEG + " "
                  "With seed 4 the waypoint drops 17 km and the coast grows 640 s, so the two segmented cases would have to be "
                  "re-flown, about 8 h. In the drafted figure their flights already stop matching the reference they are "
                  "compared with. "
                  "Seed 4 would change: the gravity-turn shortfall 0.16 → 0.31 t; PEG 6.77 → 6.92 t; segmented 0.76 → 0.91 t "
                  "(before re-flying them); the rotation's cost to the reference 3.08 → 3.23 t; the refinement gain "
                  "1.92–2.56 → 1.42–2.56 t; and in §4.7, the swarm is within 2 % of its final objective by generation 500, not "
                  "0.25 %. "
                  "A seed-3 caveat: the non-rotating reference sits in the long-coast family and the atmospheric one does not. "
                  "Part of the 0.28 t difference in what the rotation costs (AV-11) may come from that, not from the rotation."),
             rec="Decided: seed 3, segmented cases re-flown.", edits=[]),
        dict(id="AV-2", where="Decision: the drag-free reference",
             title="Decided: the drag-free reference at 5000 s as well (now drafted); what it flies",
             why=("<b>Decided (you, in the chat, 2026-10-25): every reference at the 5000 s bound.</b> The drafts now "
                  "use the drag-free seed-3 extremal at 5000 s: 25.21 t, 0.67 t more than the 2000 s row. "
                  "What that row is: Stage-2 drag cannot act without an atmosphere, so nothing resists the descent. It "
                  "stages at 52 km and ends its first burn there, descending at 1.2°. It then coasts 3091 s, 1018 s of "
                  "them below 65 km, down to 13.4 km above the surface. Every seed does the same: 3046–3269 s down to 11–24 km. "
                  "Its continuation in the kick stopped at the end of its span while still improving, 0.0009 rad above the "
                  "search's lower bound, so it is the best point found, not a confirmed interior optimum. "
                  "The atmosphere's cost becomes 2.57 t (265 m/s of ideal ΔV), against 1.90 t at 2000 s. "
                  "Since the abstract no longer explains the bound, I recommend one sentence in §4.1 saying this (AV-16), "
                  "so a reader does not take 2.57 t as the saving of a flyable ascent."),
             rec="Decided: 5000 s; see AV-16 for the caveat sentence.", edits=[]),
        dict(id="AV-3", where="Decision: what is left unchanged",
             title="Not re-flown: the remaining laws and the Starlink validation run",
             why=("The laws: measured under 1 kg (AV-0). The segmented cases are being re-flown (AV-1). "
                  "§4.8's validation reference was refined at a 2500 s bound without the switches, on the validation-starlink "
                  "branch. That is a separate experiment, its table and text name its own bound, and nothing in it depends "
                  "on the baseline rows. Re-running it at 5000 s with drag would take about 30 min in that worktree, if you "
                  "want every refinement under one setting. "
                  "For the thesis later: the five-seed tables (tab:reference_seeds), the coast-bound supplementary runs "
                  "(_gt_coast_bound, pmp_vacuum_c3500) and the §6.1 discussion of the bound all change with this. "
                  "Nothing in the thesis is touched until you say so."),
             rec="Leave them; optionally re-run the Starlink reference at 5000 s with the switches.", edits=[]),
        dict(id="AV-4", where="Table 3 (tab:all, Tables/ea_all_cases.tex) and Table 4 (tab:cost)",
             title="Table 3 regenerated from the new set; Table 4 unchanged",
             why=("Generated by tables.py --abstract --root on the new set, never edited by hand. Eight rows change "
                  "(bold): the three references, the three refined gravity turns and the two re-flown segmented cases. "
                  "Every other row is byte-identical. "
                  "Table 4 (cost) changes in one cell: the segmented swarms' wall clock, 6.2–8.0 → 5.8–7.9 h, from the "
                  "re-flights. The other rows regenerate identically."),
             body=TAB3,
             rec="Write Tables/ea_all_cases.tex and ea_architecture_cost.tex from the new set (TAB_OUT=… tables --abstract --root …).", edits=[]),
        dict(id="AV-5", where="Figures 4, 5, 7, 8, 9, 10 and the convergence figure (make_all --abstract)",
             title="Figures redrawn from the new set",
             why=("Every figure that draws a changed row, redrawn by make_all --abstract --root on the new set with no code "
                  "change: the reference profile and steering (seed 3, coast 1840 s), the gravity-turn altitude (coasts "
                  "3240/3325 s, the baseline's dipping to 106 km), the pseudo-forces, PEG (reference curve), segmented (the "
                  "two re-flights against the new reference) and the convergence (refined line J′ 0.7561). Each draft is "
                  "shown above the current figure. "
                  "ea_vacuum_coast_bound.png goes with AV-9."),
             body=(pair("ea_reference_profile", "the reference profile")
                   + pair("ea_reference_steering", "the reference steering")
                   + pair("ea_gravity_turn_altitude", "the gravity-turn altitude")
                   + pair("ea_gravity_turn_pseudo_forces", "the pseudo-forces")
                   + pair("ea_peg_altitude", "PEG")
                   + pair("ea_segmented", "segmented guidance")
                   + pair("ea_convergence", "the swarm convergence")),
             rec="Write the seven figures into ExtendedAbstract/Figures from the new set.", edits=[]),
        dict(id="AV-6", where="§3.1 Vehicle and Mission, the engine sentences (ll. 26–28)",
             title="Say that the second stage now carries drag and pressure-dependent thrust",
             why=("The paragraph says the second stage flies its vacuum values, which is no longer true of the reference and "
                  "gravity-turn rows. The draft keeps the over-expansion citation and the 59 km / 0.1 % argument. It also "
                  "says why the other laws are not re-flown, with the measured bound. "
                  "The exit area is assumed, not cited (flag T60): rocket_specs.A_E_2, a 3.3 m exit diameter. Its effect at a "
                  "nominal ignition is about 100 N whatever its value; it matters only on a coast that descends, and there "
                  "drag dominates. If you would rather not print an uncited number, drop the clause 'with an assumed exit "
                  "area of 8.55 m²'."),
             rec="Replace the two sentences as shown.",
             edits=[("@@EM@@",
                     r"The first stage is flown with the pressure-dependent engine model of Section~\ref{ssec:flight_mechanics}, its specific impulse scaled linearly with the ambient pressure between its published endpoints; the second stage flies its vacuum values."
                     "\n%\n"
                     r"Its engine is built for vacuum and would be neither efficient nor suitable low in the atmosphere, where its nozzle is over-expanded~\cite{sutton2017rocket}; every case stages above \qty{59}{\km}, where the ambient pressure is below \qty{0.1}{\percent} of its sea-level value, so the vacuum values are kept.",
                     r"The first stage is flown with the pressure-dependent engine model of Section~\ref{ssec:flight_mechanics}, its specific impulse scaled linearly with the ambient pressure between its published endpoints."
                     "\n%\n"
                     r"The second-stage engine is built for vacuum, and its nozzle is over-expanded low in the atmosphere~\cite{sutton2017rocket}; its thrust follows the same model from its vacuum value, with an assumed exit area of \qty{8.55}{\m\squared} and the mass flow held at its vacuum value, and the second stage carries drag."
                     "\n%\n"
                     r"Every case stages above \qty{59}{\km}, where the ambient pressure is below \qty{0.1}{\percent} of its sea-level value, so both terms matter only on a coast that descends into the atmosphere: re-flown with them, the other coast-parameter flights reach insertion within \qty{11}{\m} and \qty{3}{\cm\per\s} of the states reported, and their searches were not repeated.")]),
        dict(id="AV-7", where="§3.2 Optimization Architectures, indirect optimal control (l. 124)",
             title="The PMP state equations carry the drag too; the costates stay as published",
             why=("As agreed in the session that added the switch, the drag enters the state equations of the PMP's second "
                  "stage, and its partials are left out of the costate equations, exactly as for the pseudo-forces."),
             rec="Replace the sentence as shown.",
             edits=[("@@EM@@",
                     r"The state equations carry the pseudo-forces; the costate equations are kept as published.",
                     r"The state equations carry the pseudo-forces and the second-stage drag; the costate equations are kept as published.")]),
        dict(id="AV-8", where="§3.3 Local Refinement, after its last sentence (l. 149)",
             title="State the coast bounds once, and why the drag-free reference keeps 2000 s",
             why=("With §4.1's paragraph removed (AV-9), the abstract would no longer say what the coast bounds are. One "
                  "sentence in the method section does it. With every reference at 5000 s (AV-2) no refined coast reaches "
                  "its bound: the longest is the sea-level gravity turn's, 3333 s."),
             rec="Add the sentence as shown.",
             edits=[("@@EM@@",
                     r"The same refinement applies to the gravity turn, whose three durations are fixed by the three terminal constraints, but not to a closed-loop law, whose terminal errors barely respond to the durations.",
                     r"The same refinement applies to the gravity turn, whose three durations are fixed by the three terminal constraints, but not to a closed-loop law, whose terminal errors barely respond to the durations."
                     "\n%\n"
                     r"The swarms bound the coast at \qty{2000}{\s} and the refinements at \qty{5000}{\s}, which no refined coast reaches.")]),
        dict(id="AV-9", where="§4.1 The Optimal Reference, ll. 72–87: the coast-bound paragraph and fig:coast_bound",
             title="Remove the coast-bound paragraph and its figure",
             why=("As you asked. With drag on the second stage, no atmospheric coast dips, so the paragraph's argument is no "
                  "longer needed. Its drag-free case moves to one sentence in §3.3 (AV-8). fig:coast_bound is cited only here. "
                  "On approval: ea_vacuum_coast_bound leaves extended_abstract.FIGURES, and its PNG and README line are "
                  "removed. Figures after it renumber by one."),
             rec="Delete the block and the figure.",
             edits=[("@@ER@@", BLOCK, ""),
                    ("@@README@@", "  Figures/ea_vacuum_coast_bound.png           make_all --abstract (Plots/results_figures/extended_abstract.py)\n", "")]),
        dict(id="AV-10", where="§4.1 The Optimal Reference: arc structure, tangent fit, environments, refinement",
             title="§4.1's numbers from the new references",
             why=("Read from the new set (atmospheric / drag-free / non-rotating). Staging 59.3 / 52.2 / 59.8 km. The first "
                  "burn ends at 134.8 / 51.7 / 110.6 km: the drag-free one no longer climbs into its coast, so l. 40 is "
                  "split, and its descent is AV-16. Coasts 1840 / 3091 / 2473 s; final burns 2.9–4.5 s. Gravity loss 1483 m/s. "
                  "Tangent fit RMS 0.326°, the same fit as the figure draws. "
                  "The atmosphere costs 2.57 t: 265 m/s of ideal ΔV, 48 of it drag. The rotation costs the reference 3.08 t. "
                  "Peak q is still 54.5 kPa at 71 s, and 38–53 kPa for the others. "
                  "The refinement adds 2.20 / 3.23 / 1.92 t to swarm points that coasted 294 / 365 / 329 s. "
                  "In l. 46, 'the drag-free second stage' is no longer exact. The draft says 'the second stage, above the "
                  "dense atmosphere': it pays 2.8 m/s of drag before its coast."),
             rec="Apply the edits as shown.",
             edits=[("@@ER@@", r"They stage between $59$ and \qty{63}{\km}, and the first second-stage burn does almost all of the remaining work: it ends at \qtyrange{124}{144}{\km},",
                     r"They stage between $52$ and \qty{60}{\km}, and the first second-stage burn does almost all of the remaining work: with the atmosphere it ends at \qtyrange{111}{135}{\km},"),
                    ("@@ER@@", r"The vehicle coasts for \qtyrange{1823}{1987}{\s} to that apoapsis and circularizes in \qtyrange{3}{4}{\s}.",
                     r"The vehicle coasts for \qtyrange{1840}{3091}{\s} to that apoapsis and circularizes in \qtyrange{3}{5}{\s}."),
                    ("@@ER@@", r"and with it the gravity loss, \qty{1484}{\m\per\s} for the atmospheric reference.",
                     r"and with it the gravity loss, \qty{1483}{\m\per\s} for the atmospheric reference."),
                    ("@@ER@@", r"the law departs from the pitch flown by \ang{0.32} root mean square, as expected of a law that is propellant-optimal under assumptions the drag-free second stage nearly meets~\cite{Ulrich}.",
                     r"the law departs from the pitch flown by \ang{0.33} root mean square, as expected of a law that is propellant-optimal under assumptions the second stage, above the dense atmosphere, nearly meets~\cite{Ulrich}."),
                    ("@@ER@@", r"Without the atmosphere the reference keeps \qty{1.89}{\tonne} more, through \qty{183}{\m\per\s} less ideal $\Delta V$, \qty{48}{\m\per\s} of it drag; without the rotation it keeps \qty{3.30}{\tonne} less",
                     r"Without the atmosphere the reference keeps \qty{2.57}{\tonne} more, through \qty{265}{\m\per\s} less ideal $\Delta V$, \qty{48}{\m\per\s} of it drag; without the rotation it keeps \qty{3.08}{\tonne} less"),
                    ("@@ER@@", r"the refinement adds \qtyrange{1.71}{2.56}{\tonne} to the swarm points,",
                     r"the refinement adds \qtyrange{1.92}{3.23}{\tonne} to the swarm points,"),
                    ("@@ER@@", r"the references' swarm points by up to \qty{2.56}{\tonne},",
                     r"the references' swarm points by up to \qty{3.23}{\tonne},")]),
        dict(id="AV-17", where="§4.4 Segmented Guidance (ll. 164–172)",
             title="§4.4 from the two re-flights against the seed-3 reference",
             why=("Read from the re-flown archives. Optimized hand-off: 21 928.1 kg, 0.71 t short of the reference (was "
                  "0.77). PEG recovers 6.07 of its 6.77 t. The first burn ends 37 m high and 0.063° steep of the waypoint "
                  "(was 36 m, 0.062°), at its speed (+1 mm/s). The final burn pays 87 m/s of steering loss (was 88). "
                  "The 'about 6 km' apoapsis rise is not re-derived: the miss is the same, so it stands. "
                  "The hand-off moved: the swarm now puts it at 66.8 km, just after second-stage ignition at 65.6 km, not "
                  "before it. PEG therefore flies almost all of the second stage, and the draft says so. "
                  "The fixed 120 km hand-off: 21 821.6 kg, now 107 kg behind the optimized one (was 57). Single seed, "
                  "as every law swarm, so the 50 kg change is within what §4.6 already calls unresolved."),
             rec="Apply the edits as shown.",
             edits=[("@@ER@@", r"Aimed at the waypoint, PEG recovers $6.0$ of the \qty{6.8}{\tonne}",
                     r"Aimed at the waypoint, PEG recovers $6.1$ of the \qty{6.8}{\tonne}"),
                    ("@@ER@@", r"ending \qty{36}{\m} high and \ang{0.06} steep of the waypoint, at its speed.",
                     r"ending \qty{37}{\m} high and \ang{0.06} steep of the waypoint, at its speed."),
                    ("@@ER@@", r"The remaining \qty{0.77}{\tonne} is lost after the coast",
                     r"The remaining \qty{0.71}{\tonne} is lost after the coast"),
                    ("@@ER@@", r"and the final burn spends \qty{88}{\m\per\s} of steering loss canceling the climb.",
                     r"and the final burn spends \qty{87}{\m\per\s} of steering loss canceling the climb."),
                    ("@@ER@@", r"The optimal hand-off falls at \qty{65}{\km}, just before second-stage ignition, so the gravity turn flies the first stage and PEG the whole of the second,",
                     r"The optimal hand-off falls at \qty{67}{\km}, just after second-stage ignition, so the gravity turn flies the first stage and PEG almost the whole of the second,"),
                    ("@@ER@@", r"fixing it at \qty{120}{\km} costs only \qty{57}{\kg}.",
                     r"fixing it at \qty{120}{\km} costs only \qty{107}{\kg}.")]),
        dict(id="AV-16", where="§4.1, after the sentence on the atmosphere's cost (l. 64)",
             title="Recommended: say what the drag-free reference flies, so 2.57 t is not read as a flyable saving",
             why=("With every reference at 5000 s (AV-2) and §4.1's coast-bound paragraph gone (AV-9), the abstract would "
                  "report the drag-free reference's 2.57 t without saying that it coasts 1018 s below 65 km, down to 13 km "
                  "above the surface. The model allows that because it has no atmosphere; a reader comparing it with the "
                  "atmospheric reference would not guess it. One sentence, about 40 words. It states what the archive "
                  "shows and nothing about flyability that the abstract would then have to defend."),
             rec="Add the sentence as shown.",
             edits=[("@@ER@@", "\n%\n" r"With the atmosphere its dynamic pressure peaks",
                     "\n%\n"
                     r"Nothing resists a low path without the atmosphere: the drag-free reference stages at \qty{52}{\km}, ends its first burn there descending, and coasts down to \qty{13}{\km} above the surface, so its saving is that of an unconstrained model, not of a flyable ascent."
                     "\n%\n" r"With the atmosphere its dynamic pressure peaks")]),
        dict(id="AV-11", where="§4.2 Gravity Turn and the Modeling Factors",
             title="§4.2's numbers; the apogee check now keeps less than the refined flight",
             why=("Three changes of substance. "
                  "(1) The refined gravity turn is 0.16 t short of the reference, not 0.58 t. "
                  "(2) It now keeps 0.16 t more than the apogee check. The old sentence explained the apogee check's lead by "
                  "its coast being free of the 2000 s bound, and both coasts are now free. The draft states only measured "
                  "differences: staging 68.5 against 65.9 km, gravity loss 1576 against 1543 m/s, coast 2721 against 3240 s. "
                  "(3) Without the rotation the gravity turn loses 3.36 t and the reference 3.08 t. The 0.28 t difference "
                  "nearly triples the shortfall, 0.16 → 0.44 t. The reference's gravity loss falls by 32 m/s, while the "
                  "gravity turn's grows by 36 m/s. The non-rotating extremal coasts 633 s longer, which is stated; that this "
                  "causes the fall is my reading, and the draft does not claim it (see the AV-1 caveat). "
                  "Also: Coriolis peak 0.84 → 0.86 m/s², cross-plane force 18 → 19.5 kN, sea-level engine 2.99 → 2.96 t."),
             rec="Apply the edits as shown.",
             edits=[("@@ER@@", r"The baseline gravity turn finishes \qty{0.58}{\tonne} short of the reference",
                     r"The baseline gravity turn finishes \qty{0.16}{\tonne} short of the reference"),
                    ("@@ER@@", r"It stages higher and steeper, at \qty{71}{\km} and \ang{19} against \qty{59}{\km} and \ang{13}, as a law with only its kick to shape the ascent is expected to, and its shortfall is gravity loss, \num{1613} against \qty{1484}{\m\per\s},",
                     r"It stages higher and steeper, at \qty{66}{\km} and \ang{16} against \qty{59}{\km} and \ang{13}, as a law with only its kick to shape the ascent is expected to, and its shortfall is gravity loss, \num{1543} against \qty{1483}{\m\per\s},"),
                    ("@@ER@@", r"The apogee check keeps \qty{0.25}{\tonne} more than the refined coast-parameter flight, at a hundredth of its cost: its impulsive circularization assumes the optimal size and direction, and its coast to apogee, \qty{2721}{\s}, is free of the \qty{2000}{\s} bound (Figure~\ref{fig:gt_altitude}).",
                     r"The apogee check keeps \qty{0.16}{\tonne} less than the refined coast-parameter flight, at a hundredth of its cost and although its impulsive circularization assumes the optimal size and direction: it stages at \qty{68.5}{\km}, pays \qty{1576}{\m\per\s} of gravity loss and coasts \qty{2721}{\s}, against \qty{3240}{\s} (Figure~\ref{fig:gt_altitude})."),
                    ("@@ER@@", r"the gravity turn keeps \qty{3.36}{\tonne} less and the reference \qty{3.30}{\tonne} less (Figure~\ref{fig:gt_altitude}).",
                     r"the gravity turn keeps \qty{3.36}{\tonne} less and the reference \qty{3.08}{\tonne} less (Figure~\ref{fig:gt_altitude})."),
                    ("@@ER@@", r"The two costs differ by only \qty{55}{\kg}, so the gravity turn's shortfall to the reference grows from \qty{0.58}{} to \qty{0.63}{\tonne}: the lost credit is paid almost equally by both, not worse by a law whose steering is fixed by its kick.",
                     r"The two costs differ by \qty{0.28}{\tonne}, so the gravity turn's shortfall to the reference grows from \qty{0.16}{} to \qty{0.44}{\tonne}: the law whose steering is fixed by its kick pays about a tenth more for the lost credit."),
                    ("@@ER@@", r"What separates them is gravity loss, which grows by \qty{34}{\m\per\s} for the gravity turn and by \qty{9}{\m\per\s} for the reference.",
                     r"What separates them is gravity loss, which grows by \qty{36}{\m\per\s} for the gravity turn and falls by \qty{32}{\m\per\s} for the reference, whose non-rotating extremal coasts \qty{633}{\s} longer."),
                    ("@@ER@@", r"the Coriolis acceleration, up to \qty{0.84}{\m\per\s\squared}, does no work,",
                     r"the Coriolis acceleration, up to \qty{0.86}{\m\per\s\squared}, does no work,"),
                    ("@@ER@@", r"the cross-plane force reaches \qty{18}{\kilo\newton},",
                     r"the cross-plane force reaches \qty{19.5}{\kilo\newton},"),
                    ("@@ER@@", r"With constant sea-level thrust and specific impulse the gravity turn keeps \qty{2.99}{\tonne} less,",
                     r"With constant sea-level thrust and specific impulse the gravity turn keeps \qty{2.96}{\tonne} less,")]),
        dict(id="AV-12", where="§4.2, after the apogee-check sentence", optional=True,
             title="Optional: what the long coast pays for its dip",
             why=("The new rows show the drag doing what you intended. Without it, the coast went down to 36 km at a 5000 s "
                  "bound. With it, the gravity turn's coast descends from 146 km to 106 km before climbing to apoapsis, and "
                  "pays 6.5 m/s of drag on the way, which the longer coast more than repays (+0.40 t against the 2000 s "
                  "flight). With the sea-level engine it goes down to 103 km and pays 10 m/s. "
                  "About 35 words. Since §4.1 no longer discusses the bound, this is the one place the abstract would show "
                  "the mechanism."),
             rec="Optional: add the sentence as shown.",
             edits=[("@@ER@@", "\n%\n" r"Without the rotation the vehicle loses",
                     "\n%\n"
                     r"The refined flight's coast first descends from \qty{146}{} to \qty{106}{\km}, where it pays \qty{6.5}{\m\per\s} of drag, before climbing to apoapsis; with the sea-level engine it reaches \qty{103}{\km} and pays \qty{10}{\m\per\s}."
                     "\n%\n" r"Without the rotation the vehicle loses")]),
        dict(id="AV-13", where="§4.3 PEG, §4.4 Segmented Guidance, §4.5 The Remaining Laws, §4.6 Comparison of All Cases",
             title="The shortfalls against the new reference",
             why=("The reference moved by −15 kg, and the gravity turn the open-loop laws are measured against by +0.40 t. "
                  "PEG: 6.77 t short and 543 m/s more gravity loss (was 6.79, 542). Open-loop laws behind the gravity "
                  "turn: 2.57–4.97 t (was 2.16–4.57); gravity losses still above the reference's by more than 400 m/s "
                  "(425–819). Comparison: the reference-structure group is 0.16–0.81 t short (was 0.33–0.83), the others "
                  "2.73–6.77 t (was 2.74–6.79). The segmented section is AV-17."),
             rec="Apply the edits as shown.",
             edits=[("@@ER@@", r"The result is \qty{6.79}{\tonne} short of the reference, with \qty{545}{\m\per\s} of steering loss, an order of magnitude above the typical figure, and \qty{542}{\m\per\s} more gravity loss than the reference.",
                     r"The result is \qty{6.77}{\tonne} short of the reference, with \qty{545}{\m\per\s} of steering loss, an order of magnitude above the typical figure, and \qty{543}{\m\per\s} more gravity loss than the reference."),
                    ("@@ER@@", r"Yet they lose \qtyrange{2.16}{4.57}{\tonne} to the gravity turn,",
                     r"Yet they lose \qtyrange{2.57}{4.97}{\tonne} to the gravity turn,"),
                    ("@@ER@@", r"finish \qtyrange{0.33}{0.83}{\tonne} short of it, while those that climb under thrust towards the orbit finish \qtyrange{2.74}{6.79}{\tonne} short.",
                     r"finish \qtyrange{0.16}{0.81}{\tonne} short of it, while those that climb under thrust towards the orbit finish \qtyrange{2.73}{6.77}{\tonne} short.")]),
        dict(id="AV-14", where="§4.7 Computing Cost (l. 216)",
             title="The refined reference keeps 2.20 t more than its swarm",
             why=("Same seed-3 swarm, so the convergence sentence holds: within 0.25 % by generation 500, last quarter under "
                  "0.004 %, and 3.2 % above the refined extremal (J′ 0.7801 against 0.7561). Only the gain moves: 2.22 → 2.20 t."),
             rec="Apply the edit as shown.",
             edits=[("@@ER@@", r"which keeps \qty{2.22}{\tonne} more propellant", r"which keeps \qty{2.20}{\tonne} more propellant")]),
        dict(id="AV-15", where="§5 Conclusions, findings 1–3 (ll. 22–26)",
             title="The conclusions' numbers, and the rotation finding",
             why=("Finding 1: the long-coast group is within 0.81 t (was 0.83); the 2.7–6.8 t range is unchanged after "
                  "rounding. Finding 2: 6.77 and 0.71 t (the re-flown optimized hand-off). Finding 3: grid search against swarm is now 0.16 t, and the swarm "
                  "side wins. 'They barely change the shortfall between laws' no longer fits the rotation, which moves the "
                  "gravity turn's shortfall from 0.16 to 0.44 t; the draft says that instead. The engine model has no "
                  "sea-level reference, so its effect on the shortfall is not measured, and the draft does not claim one."),
             rec="Apply the edits as shown.",
             edits=[("@@EC@@", r"finish within \qty{0.83}{\tonne} of the reference", r"finish within \qty{0.81}{\tonne} of the reference"),
                    ("@@EC@@", r"PEG finishes \qty{6.79}{\tonne} short, while aimed at the coast-start waypoint it finishes \qty{0.77}{\tonne} short.",
                     r"PEG finishes \qty{6.77}{\tonne} short, while aimed at the coast-start waypoint it finishes \qty{0.71}{\tonne} short."),
                    ("@@EC@@", r"the choice between grid search and swarm by \qty{0.25}{\tonne}, yet they barely change the shortfall between laws.",
                     r"the choice between grid search and swarm by \qty{0.16}{\tonne}, yet the rotation moves the gravity turn's shortfall to the reference only from \qty{0.16}{} to \qty{0.44}{\tonne}.")]),
    ])

block = ("\nR33 = " + repr(R33).replace("'@@ER@@'", "ER").replace("'@@EM@@'", "EM").replace("'@@EC@@'", "EC")
         .replace("'@@README@@'", "README") + "\n")
old = ", R31, R32]\n"
assert s.count(old) == 1 and "\nR33 = " not in s
s = s.replace("\nREQUESTS = [", block + "\nREQUESTS = [").replace(old, ", R31, R32, R33]\n")
open(p, "w", encoding="utf-8").write(s)
print("ok")
