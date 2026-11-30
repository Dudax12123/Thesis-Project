"""Replace request 8 in content.py: one figure per comparison study, plus the coverage check."""
import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
i, j = s.index("\nR8_NOTE = "), s.index("\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8]\n")
new = r'''
R8_NOTE = ("Every Chapter 6 figure is drawn 15.5 cm wide, so at the 7.8 cm column its text would print at about 5 pt. "
           "Each figure approved here gets a column-width abstract copy drawn by Plots/results_figures/extended_abstract.py "
           "(make_all --abstract), from the same archives, as ea_reference_profile.png and ea_segmented.png were, with every label at 10 pt. "
           "I will draw each copy and its LaTeX on this page for review before anything goes into the abstract.")

R8_MAP = """
<table class="lt"><thead><tr><th>Thesis study (Chapter 6)</th><th>In the abstract's text</th><th>Figure in the abstract</th></tr></thead><tbody>
<tr><td>§6.1 Optimal reference: three environments, five seeds, refinement, coast bound, tangent fit</td><td>§4.1, all of it</td><td>Yes: fig:reference (atmospheric)</td></tr>
<tr><td>§6.2.1 Gravity turn: coast parameter vs apogee check</td><td>§4.2</td><td class="chg">None: N-2 (a)</td></tr>
<tr><td>§6.2.2 Gravity turn: Earth rotation</td><td>§4.2, the propellant only (see N-5)</td><td class="chg">None: N-2 (b)</td></tr>
<tr><td>§6.2.3 Gravity turn: Stage-1 engine model</td><td>§4.2</td><td class="chg">None: N-2 (c)</td></tr>
<tr><td>§6.3 PEG: coast parameter vs direct insertion</td><td>§4.3</td><td class="chg">None: N-3</td></tr>
<tr><td>§6.3.1 PEG: atmosphere</td><td>§4.3</td><td class="chg">None: N-3</td></tr>
<tr><td>§6.4 Segmented guidance: waypoint, fixed vs optimized hand-off</td><td>§4.3</td><td>Yes: fig:segmented</td></tr>
<tr><td>§6.6 Comparison of all cases, loss budget, cost of the architectures</td><td>§4.5</td><td class="chg">Table 1 only: N-1</td></tr>
<tr><td>§6.7 Validation against Falcon 9 flights</td><td>§4.6</td><td>Text only; the thesis has tables, no figure</td></tr>
<tr class="was"><td>§6.5 Remaining laws (excluded, as you asked)</td><td>§4.4</td><td>—</td></tr>
</tbody></table>"""

R8 = dict(
    id="R8", title="8. One figure for each comparison study in §4",
    ask=("About chapter 4 - Results and Discussion: I think we should add more figures to show results. Which ones do you think we should add "
         "from the thesis? Then: do you think it is possible to add at least one plot for each comparison study made, not including the other "
         "guidance laws cases? Is every comparison study made in the thesis present in the extended abstract?"),
    items=[
        dict(
            id="N-0", where="Coverage check, Chapter 6 against §4", keep=True,
            title="Every comparison study is in the abstract; four have no figure",
            why=("Each one-factor study of Chapter 6 is reported in §4, in the same order. What is missing are figures: the abstract has two "
                 "result figures (the reference and segmented guidance), so five studies are text and Table 1 only. One plot per study is "
                 "possible in three figures, by merging the panels of studies that share a law: one for the three gravity-turn factors (N-2), "
                 "one for both PEG factors (N-3), and the arc structure for the comparison of all cases (N-1). Validation has no thesis figure, "
                 "only tables, and I would keep it as text. Together the three figures add about one and a half columns; I cannot count pages "
                 "here, so please check the page limit in Overleaf. One finding is missing from the text rather than the figures: see N-5."),
            body=R8_MAP,
            rec="Nothing to apply; this is the answer to your question. N-1 to N-3 are the figures."),
        dict(
            id="N-1", where="§4.5 Comparison of All Cases, after its first paragraph (thesis fig:arc_structure)",
            title="Comparison of all cases: the arc structure of every case",
            why=("The figure that carries §4's main finding. The text sorts the cases into three groups by how they divide the second stage: "
                 "a long coast of 1663–2721 s for the apogee check, the gravity turn and the segmented cases; short coasts of at most 780 s "
                 "for the open-loop laws; and no coast for PEG. Table 1 lists those numbers in separate columns; the figure shows the groups "
                 "at a glance. The column copy keeps one row per case and moves the legend under the axis; about half a column. " + R8_NOTE),
            body=fig("fig/results_arc_structure.png", 420, "Thesis fig:arc_structure as it is (Chapter 6)."),
            rec="Add it: a column-width copy in §4.5, cited from the paragraph on the three groups."),
        dict(
            id="N-2", where="§4.2 Gravity Turn and the Modeling Factors (thesis fig:gt_architecture, fig:gt_rotation (a), fig:gt_engine (a))",
            title="Gravity turn: one figure, one panel per factor",
            why=("The three gravity-turn studies each have their own thesis figure, three figures in all. The column copy takes one panel from each: "
                 "(a) altitude under the coast-parameter search and the apogee check, with each coast shaded; (b) altitude with and without "
                 "the rotation; (c) first-stage thrust under the pressure-dependent and sea-level engine models, with each cut-off marked. "
                 "Panels stacked, about two-thirds of a column. Left out: the pseudo-force panel of fig:gt_rotation and the specific-impulse and "
                 "mass-flow panels of fig:gt_engine, which the abstract's text does not discuss. " + R8_NOTE),
            body=(fig("fig/results_gt_architecture.png", 520, "Thesis fig:gt_architecture: source of panel (a).")
                  + fig("fig/results_gt_rotation.png", 520, "Thesis fig:gt_rotation: panel (a) becomes panel (b).")
                  + fig("fig/results_gt_engine.png", 520, "Thesis fig:gt_engine: panel (a) becomes panel (c).")),
            rec="Add it: a three-panel column-width figure in §4.2, each panel cited from its sentence."),
        dict(
            id="N-3", where="§4.3 Powered Explicit Guidance, before fig:segmented (thesis fig:peg_architectures and fig:peg_atmosphere)",
            title="PEG: architecture and atmosphere in one figure",
            why=("§4.3 explains why PEG falls 6.8 t short: it climbs straight to the orbit with no coast and pitches the vehicle down through the "
                 "burn, from +14° to below −35°. The abstract shows only the fix (fig:segmented), never the failure. The column copy puts both PEG studies "
                 "on fig:peg_architectures' two panels: (a) altitude of the reference, PEG under the coast-parameter search, PEG by direct "
                 "insertion and PEG without the atmosphere; (b) their angle of attack. Next to fig:segmented, the two read as before and after. "
                 "The no-atmosphere curve replaces fig:peg_atmosphere, whose loss and dynamic-pressure panels the abstract does not discuss; if "
                 "four curves crowd the panels, I will show you the copy with and without it. About half a column. " + R8_NOTE),
            body=(fig("fig/results_peg_architectures.png", 560, "Thesis fig:peg_architectures: the base of the copy.")
                  + fig("fig/results_peg_atmosphere.png", 520, "Thesis fig:peg_atmosphere: its no-atmosphere flight joins the copy.")),
            rec="Add it: a two-panel column-width figure in §4.3, before fig:segmented."),
        dict(
            id="N-4", where="§4.5 Comparison of All Cases (thesis fig:loss_budget and fig:law_ranking)",
            title="Not recommended: the ΔV budget and the propellant ranking",
            optional=True,
            why=("Both draw numbers Table 1 already lists: the ranking chart is its first column again, and the budget repeats its gravity and "
                 "steering columns for five cases. With one figure per study from N-1 to N-3, neither adds a study the abstract lacks."),
            body=(fig("fig/results_loss_budget.png", 480, "Thesis fig:loss_budget.")
                  + fig("fig/results_law_ranking.png", 340, "Thesis fig:law_ranking.")),
            rec="Do not add them; Table 1 gives these numbers."),
        dict(
            id="N-5", where="§4.2, after the sentence on the non-rotating gravity turn",
            title="Optional text: what the rotation study found besides the propellant",
            optional=True,
            why=("The thesis's rotation study (§6.2.2, Discussion) makes three findings §4.2 leaves out. The terms along the path change the "
                 "trajectory little: the Coriolis acceleration, up to 0.84 m/s², does no work, and the centrifugal work is 5 m/s. The credit is "
                 "that of a launch due east, about 129 m/s optimistic for the mission's 44.98° azimuth. And the cross-plane force reaches "
                 "18 kN, which the planar model computes but cannot act on. The last point is the one §5's future work rests on ('so that the "
                 "rotation is resolved on the azimuth flown and the cross-plane terms can act'), so §4 currently gives no result behind it. "
                 "About 50 words; I will draft the sentence if you approve."),
            rec="Optional: add one or two sentences to §4.2 with these three findings."),
    ])
'''
s = s[:i] + new + s[j:]
open(p, "w", encoding="utf-8").write(s)
print("R8 replaced")
