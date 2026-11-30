"""Append request 8 (results figures) to content.py."""
import os

p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "content.py")
s = open(p, encoding="utf-8").read()
add = r'''
R8_NOTE = ("Every Chapter 6 figure is drawn 15.5 cm wide, so at the 7.8 cm column its text would print at about 5 pt. "
           "Each figure I recommend therefore gets a column-width abstract copy drawn by Plots/results_figures/extended_abstract.py "
           "(make_all --abstract), from the same archives, as ea_reference_profile.png and ea_segmented.png were, with every label at 10 pt. "
           "Approve the ones you want, and I will draw each copy and its LaTeX here for review before anything goes into the abstract.")

R8 = dict(
    id="R8", title="8. More figures for §4 Results and Discussion",
    ask="About chapter 4 - Results and Discussion: I think we should add more figures to show results. Which ones do you think we should add from the thesis?",
    items=[
        dict(
            id="N-1", where="§4.5 Comparison of All Cases, after its first paragraph (thesis fig:arc_structure)",
            title="Add the arc structure of every case",
            why=("This is the figure that carries §4's main finding. The text sorts the cases into three groups by how they divide the "
                 "second stage: a long coast of 1663–2721 s for the apogee check, the gravity turn and the segmented cases; "
                 "short coasts of at most 780 s for the open-loop laws; and no coast at all for PEG. Table 1 gives those numbers in "
                 "separate columns, but the figure shows the three groups at a glance, and it also explains §4.3 and §4.4 (PEG never coasting, and Apollo cutting "
                 "its first burn after 26 s). It is tall, with 17 rows, so the column copy keeps one row per case "
                 "and moves the legend under the axis; about half a column. " + R8_NOTE),
            body=fig("fig/results_arc_structure.png", 420, "Thesis fig:arc_structure as it is (Chapter 6)."),
            rec="Add it: a column-width copy in §4.5, cited from the paragraph on the three groups."),
        dict(
            id="N-2", where="§4.3 Powered Explicit Guidance, before Figure fig:segmented (thesis fig:peg_architectures)",
            title="Add PEG against the reference: altitude and angle of attack",
            why=("§4.3 spends four sentences on why PEG falls 6.8 t short: it climbs straight to the orbit with no coast, and pitches the "
                 "vehicle down through the burn, to α ≈ −38°. The abstract shows only the fix (Figure fig:segmented), never the failure. "
                 "This figure shows both: panel (a) the climb against the reference's low burn and long coast, and panel (b) the "
                 "pitch-down. Put next to fig:segmented, the two read as before and after. The column copy stacks (a) over (b), as "
                 "ea_segmented.png does; about half a column. " + R8_NOTE),
            body=fig("fig/results_peg_architectures.png", 560, "Thesis fig:peg_architectures as it is (Chapter 6)."),
            rec="Add it: a column-width copy in §4.3, cited from the sentence on the coast of 0.01 s and the pitch-down."),
        dict(
            id="N-3", where="§4.5 Comparison of All Cases, the gravity-loss sentence (thesis fig:loss_budget)",
            title="Optional: the ΔV budget of the principal cases",
            optional=True,
            why=("§4.5 says the groups separate on gravity loss, with the explicit laws adding steering loss, and that these two losses "
                 "account for almost every shortfall. This figure shows that for five cases: the gravity bar sets each total, and PEG's "
                 "steering bar is the large orange block. It is weaker than N-1 and N-2, because Table 1 already lists the gravity and "
                 "steering losses of every case, so it repeats numbers the reader has; add it only if there is room. About a third of a "
                 "column. " + R8_NOTE),
            body=fig("fig/results_loss_budget.png", 520, "Thesis fig:loss_budget as it is (Chapter 6)."),
            rec="Optional. Add it only if the abstract has room after N-1 and N-2."),
        dict(
            id="N-4", where="§4.5 Comparison of All Cases (thesis fig:law_ranking)",
            title="Not recommended: the propellant ranking bar chart",
            optional=True,
            why=("The figure people may expect first, but in the abstract it would draw the first column of Table 1 again: the same "
                 "17 numbers, already sorted by environment. N-1 shows what the table cannot. Left out of the recommendation: the "
                 "three reference profiles (the abstract has the atmospheric one), the gravity-turn rotation and engine figures (§4.2 "
                 "states each result in one number), and accuracy against propellant (every case but one inserts within 0.3 km)."),
            body=fig("fig/results_law_ranking.png", 380, "Thesis fig:law_ranking as it is (Chapter 6)."),
            rec="Do not add it; Table 1 already gives these numbers."),
    ])

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8]
'''
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7]\n"
assert s.count(old) == 1
open(p, "w", encoding="utf-8").write(s.replace(old, add))
print("added R8")
