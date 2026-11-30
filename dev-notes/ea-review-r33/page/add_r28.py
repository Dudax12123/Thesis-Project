"""Request 28 (2026-10-25): text for the optimization-loop figure; AK-1 marked done."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
open(os.path.join(H, "content_before_r28.py"), "w", encoding="utf-8").write(s)

# AK-1 was implemented (thesis 53ea3cd, code 074848d) but never marked.
old_ak = "'items': [{'id': 'AK-1', 'where'"
assert s.count(old_ak) == 1
s = s.replace(old_ak, "'items': [{'id': 'AK-1', 'superseded': True, 'done': ('Implemented.', "
              "'Applied as approved. Pushed as thesis 53ea3cd, code 074848d.'), 'where'")

FIG_END = "  \\label{fig:optimisation_loop}\n\\end{figure}\n%\nFour architectures"
SENT = ("Each evaluation flies one trajectory to its final cut-off, along which the active law sets the angle of attack "
        "from the time and the current state: an open-loop law from constants carried in $\\mathbf{x}$, a closed-loop law "
        "from coefficients it recomputes once per guidance cycle on the state the integrator has accepted, and the "
        "indirect method from costates integrated with the state.\n%\n")

R28 = dict(
    id="R28", title="28. Text for the optimization-loop figure",
    ask=("Did you add any text regarding the figure? Was there any text already about what it shows? "
         "If not, recommend text to add."),
    items=[
        dict(id="AL-1", where="§3.2 Optimization Architectures, after Figure 2 (ExtendedAbstract_imple.tex)",
             title="One sentence for the inner loop, which no text describes",
             why=("What was added with the figure: only the pointer (Figure 2) at the end of the existing sentence. "
                  "What the text already says: the outer loop, in that sentence (the optimizer supplies a design vector and receives a scalar cost, "
                  "while the simulation runs whichever law is active), and the events, in §3.4 (each crossing located by Brent's method and the integration restarted). "
                  "What nothing says: the inner loop, i.e. how the law turns the state into α inside one trajectory. "
                  "The sentence names the three ways the laws do it, so the reader sees why the same optimizer serves all of them: "
                  "open-loop laws read constants from x (the tangent laws' θ0, θf), closed-loop laws recompute their coefficients once per guidance cycle "
                  "on the accepted state (the thesis's wording, Ch. 5), and the indirect method integrates its costates with the state. "
                  "It adds about three lines to the column. It names no update period, since the laws differ in it."),
             rec="Insert the sentence after the figure, before 'Four architectures'.",
             edits=[("@@EM@@", FIG_END, FIG_END.replace("%\nFour architectures", "%\n" + SENT + "Four architectures"))]),
        dict(id="AL-2", where="Figure 2 (Figures/ea_optimisation_loop.png, dev-notes/figures/fig_ea_optimisation_loop.py)",
             title="Drop the state symbol y from the figure: the abstract never defines it",
             why=("The figure labels the state y(t) and y_f, but §2.1 calls the state x = [s, r, v, γ, m], and §3.2 also calls the design vector x (Eq. 9), "
                  "as the thesis does (its nomenclature lists both). So y appears nowhere else, and writing x for the state in the figure would clash with the x it already uses for the design vector. "
                  "The redraw below writes the state in words ('state', 'final state'), the law box as 'Guidance law sets α', and the cost box as 'Cost J(x)'. "
                  "Only x and J remain as symbols, both defined in §3.2. Layout and size are unchanged. "
                  "Alternative, not recommended: rename the state to y in §2.1, which takes four edits and departs from the thesis's notation."),
             body=('<div style="display:flex;gap:16px;flex-wrap:wrap">'
                   '<div><p class="tcap">Now</p><img src="fig/ea_optimisation_loop.png" alt="Current figure" style="max-width:300px;width:100%"></div>'
                   '<div><p class="tcap">Proposed</p><img src="fig/draft_ea_optimisation_loop_nosym.png" alt="Proposed figure" style="max-width:300px;width:100%"></div>'
                   '</div>'),
             rec="Redraw the figure as shown (the script changes; no LaTeX changes).",
             edits=[]),
    ])

block = "\nR28 = " + repr(R28).replace("'@@EM@@'", "EM") + "\n"
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24, R25, R26, R27]\n"
assert s.count(old) == 1
s = s.replace(old, block + old.replace("R27]", "R27, R28]"))
open(p, "w", encoding="utf-8").write(s)
print("ok")
