"""Requests 24 and 25 (2026-10-24): save space in the abstract. R24 changes no
text (preamble spacing, bibliography fields, figure legends, two optional figure
removals); R25 reports repeated or irrelevant text, each with a proposed cut."""
import os
import shutil

H = os.path.dirname(os.path.abspath(__file__))
T = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()

FILES = {"EMAIN": "ExtendedAbstract.tex", "EB": "ExtendedAbstract_backg.tex",
         "EI": "ExtendedAbstract_intro.tex", "EM": "ExtendedAbstract_imple.tex",
         "ER": "ExtendedAbstract_resul.tex", "EC": "ExtendedAbstract_concl.tex",
         "EBIB": "ExtendedAbstract_ref_db.bib"}
SRC = {k: open(os.path.join(T, "ExtendedAbstract", v), encoding="utf-8", newline="").read()
       .replace("\r\n", "\n") for k, v in FILES.items()}


def e(key, old, new):
    assert SRC[key].count(old) == 1, (key, old[:70], SRC[key].count(old))
    return ("@@%s@@" % key, old, new)


def figblock(png):
    a = SRC["ER"].index("\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/%s}" % png)
    b = SRC["ER"].index("\\end{figure}", a) + len("\\end{figure}")
    return "\n\n" + SRC["ER"][a:b]


# Images: the current figure beside the draft.
os.makedirs(os.path.join(H, "fig"), exist_ok=True)
for f in os.listdir(os.path.join(H, "fig_space")):
    shutil.copy(os.path.join(H, "fig_space", f), os.path.join(H, "fig", "space_" + f))
    shutil.copy(os.path.join(T, "ExtendedAbstract", "Figures", f), os.path.join(H, "fig", "now_" + f))


def pair(png, now_mm, new_mm):
    one = ('<figure style="margin:8px 0"><img src="fig/%s_%s" alt="%s" style="max-width:300px;width:100%%;'
           'border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">%s</figcaption></figure>')
    return ('<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px">'
            + one % ("now", png, "Current " + png, "Now: %d mm tall" % now_mm)
            + one % ("space", png, "Draft " + png, "Draft: %d mm tall" % new_mm) + "</div>")


PRINT = " Heights are at the printed column width (77.5 mm); every label stays 10 pt."

# --- R24: no text changes ----------------------------------------------------
AF1 = e("EMAIN", "\\setcounter{dbltopnumber}{2}\n", r"""\setcounter{dbltopnumber}{2}
%% Space around floats and captions (review AF-1). LaTeX's defaults leave 20 pt
% between a float and the text, 12 pt between two floats and 10 pt between a
% figure and its caption.
\setlength{\textfloatsep}{10pt plus 2pt minus 2pt}
\setlength{\dbltextfloatsep}{10pt plus 2pt minus 2pt}
\setlength{\floatsep}{8pt plus 2pt minus 2pt}
\setlength{\dblfloatsep}{8pt plus 2pt minus 2pt}
\setlength{\intextsep}{8pt plus 2pt minus 2pt}
% caption is already loaded by subcaption. Tables carry their caption on top, so
% the gap goes below it there.
\captionsetup{skip=4pt}
\captionsetup[table]{position=top}
""")

AF2 = e("EMAIN", "\\newcommand{\\eqnref}[1]{Eq.(\\ref{#1})}\n", r"""\newcommand{\eqnref}[1]{Eq.(\ref{#1})}

%% Space above and below displayed equations (review AF-2): 5 pt instead of the
% 10 pt default. \normalsize resets these lengths, so they are appended to it.
\makeatletter
\g@addto@macro\normalsize{%
  \setlength{\abovedisplayskip}{5pt plus 2pt minus 2pt}%
  \setlength{\belowdisplayskip}{5pt plus 2pt minus 2pt}%
  \setlength{\abovedisplayshortskip}{0pt plus 2pt}%
  \setlength{\belowdisplayshortskip}{3pt plus 2pt minus 1pt}}
\makeatother
""")

NATBIB = "\\usepackage[numbers,sort&compress]{natbib} % <<<<< References in numbered list [1],[2],...\n"
AF3 = e("EMAIN", NATBIB, NATBIB + "% No extra space between bibliography entries (review AF-4).\n"
                                  "\\setlength{\\bibsep}{0.5pt plus 0.5pt}\n")

bib = SRC["EBIB"]
BIBLINES = []
for line in bib.split("\n"):
    k = line.strip().split("=")[0].strip().lower()
    drop = k in ("isbn", "issn")
    drop |= k == "url" and any(u in line for u in ("books.google", "dl.acm.org/doi", "mdpi.com",
                                                   "doi.org/10.1063", "sciencedirect.com",
                                                   "digitalcommons.usu.edu"))
    drop |= k == "note" and "Publisher Copyright" in line
    if drop:
        BIBLINES.append(e("EBIB", line + "\n", ""))

R24 = dict(
    id="R24", title="24. Saving space without cutting text",
    ask="Find ways to save space in the Extended Abstract; prioritize other things before cutting text.",
    items=[
        dict(id="AF-1", where="ExtendedAbstract.tex preamble, after the AE-1 float block",
             title="Tighter space around floats and captions (about 80 mm)",
             why=("The abstract has 13 figures and 6 tables. Each keeps LaTeX's defaults: 20 pt between a float and the text, "
                  "12 pt between two floats, and 10 pt between a figure and its caption. "
                  "Halving these saves roughly 14 pt per float, about 80 mm in all, a third of a column. "
                  "The skips stay stretchable, so a column can still balance. "
                  "\\captionsetup works already, since subcaption loads the caption package. "
                  "The table option tells it the caption is on top, so the 4 pt gap goes between caption and table. "
                  "The template fixes margins, font and headings; it says nothing about float spacing. "
                  "Not compile-checked here: look at a page with several figures on Overleaf."),
             rec="Add the block as shown.", edits=[AF1]),
        dict(id="AF-2", where="ExtendedAbstract.tex preamble, after \\eqnref",
             title="Less space around displayed equations (about 40 mm)",
             why=("Sections 2 and 3 have 13 displayed equations. The 10 pt article class puts 10 pt above and below each. "
                  "Setting 5 pt saves about 10 pt per equation, roughly 40 mm. "
                  "The lengths are appended to \\normalsize, since \\normalsize resets them. "
                  "The equations themselves do not change."),
             rec="Add the block as shown.", edits=[AF2]),
        dict(id="AF-3", where="ExtendedAbstract.tex preamble, after natbib",
             title="No gap between bibliography entries (about 45 mm)",
             why=("natbib separates entries by \\bibsep, which defaults to the list item gap (4 pt plus 2 pt at 10 pt). "
                  "With 41 entries, cutting it to 0.5 pt saves about 45 mm. The reference font stays 10 pt."),
             rec="Add the line as shown.", edits=[AF3]),
        dict(id="AF-4", where="ExtendedAbstract_ref_db.bib (the abstract's own copy; the thesis .bib is untouched)",
             title="Drop the fields that print and identify nothing new (about 30 mm)",
             why=("unsrtnat prints every ISBN, ISSN and URL. These edits remove %d lines:" % len(BIBLINES) +
                  " the ISBN and ISSN of ten books and journals;"
                  " the URL of five entries that also print a DOI, which already links to the same paper;"
                  " a Google Books URL for Griffin and Lynch;"
                  " and a publisher-copyright note on Ulrich."
                  " Every entry keeps its authors, title, venue, year, and DOI or URL."
                  " The Scopus URL of Mooij has no DOI to replace it, so it stays."
                  " About 7 printed lines, 30 mm."),
             rec="Delete the %d lines shown." % len(BIBLINES), edits=BIBLINES),
        dict(id="AG-1", where="Figure fig:segmented (ea_segmented.png), extended_abstract.py",
             title="Segmented figure: shorter plot, legend in two columns (−20 mm)",
             why=("The three curves almost coincide, so the square plot shows little that a shorter one does not. "
                  "The legend goes into two columns with shorter labels, and the caption already names the segmented mode. "
                  "Labels: Reference, Optimized hand-off, Fixed hand-off, Hand-off, Waypoint. "
                  "The y-axis ticks become 0, 250, 500, as in the other altitude figures." + PRINT +
                  " Code: ea_segmented() in extended_abstract.py; the PNG is redrawn."),
             body=pair("ea_segmented.png", 84, 64), rec="Apply the change to the code and redraw the figure."),
        dict(id="AG-2", where="Figure fig:coast_bound (ea_vacuum_coast_bound.png), extended_abstract.py",
             title="Coast-bound figure: one legend row (−12 mm)",
             why=("The labels shorten to “2000 s bound” and “3500 s bound” and sit on one row. "
                  "The “Target orbit, 500 km” entry goes: the dashed line sits on the 500 tick and needs no key. "
                  "“(reported)” goes too, since §4.1 states that every result uses the 2000 s bound. "
                  "The plot is slightly shorter." + PRINT + " Code: ea_vacuum_coast_bound()."),
             body=pair("ea_vacuum_coast_bound.png", 65, 53), rec="Apply the change to the code and redraw the figure."),
        dict(id="AG-3", where="Figure fig:peg (ea_peg_altitude.png), extended_abstract.py",
             title="PEG altitude figure: legend in two columns (−9 mm)",
             why=("The caption already says “Powered explicit guidance”, so the legend drops “PEG,” from its labels and fits in two columns: "
                  "Reference, Coast parameter, Direct insertion, No atmosphere, Coast. The plot is unchanged." + PRINT +
                  " Code: the altitude part of ea_peg(); the losses and dynamic-pressure PNGs come out identical."),
             body=pair("ea_peg_altitude.png", 75, 66), rec="Apply the change to the code and redraw the figure."),
        dict(id="AG-4", where="Figure fig:arc_structures (ea_architecture_arc_structures.png), dev-notes/figures/fig_ea_arc_structures.py",
             title="Arc-structure figure: one legend row, and the row names of the text (−6 mm)",
             why=("The legend shortens to “thrust”, “coast” and “impulsive burn” on one row. "
                  "The row names also change to the ones §3.2 uses. The figure says “Brute-force kick search”, "
                  "“Coast-parameter and indirect PMP PSO”, “Direct-insertion PSO” and “Segmented multi-law”; "
                  "the text says apogee check, coast parameter, indirect optimal control, direct insertion and segmented guidance. "
                  "“Direct-insertion PSO” is also wrong for the abstract: §3.2 says its one case is searched by a grid refined by Brent's method." + PRINT +
                  " Code: the abstract-only script fig_ea_arc_structures.py; the thesis figure is untouched."),
             body=pair("ea_architecture_arc_structures.png", 68, 62), rec="Apply the change to the script and redraw the figure."),
        dict(id="AG-5", optional=True, where="§4.2, Figure fig:gt_rotation (ExtendedAbstract_resul.tex)",
             title="Optional: remove the rotation figure (about 60 mm)",
             why=("The figure shows two altitude curves that nearly coincide. "
                  "What §4.2 says about the rotation is in numbers the figure cannot show: 3.36 against 3.30 t, a 55 kg difference, and gravity loss growing by 34 against 9 m/s. "
                  "Table 2 carries them all. This removes a figure, not text: the paragraph only loses its pointer to it. "
                  "The PNG leaves Figures/, the README and zip follow, and the code stops writing it. "
                  "Later figures renumber; every reference is a \\ref."),
             rec="Remove the figure and its citation.",
             edits=[e("ER", figblock("ea_gravity_turn_rotation.png"), ""),
                    e("ER", " (Figure~\\ref{fig:gt_rotation})", "")]),
        dict(id="AG-6", optional=True, where="§4.2, Figure fig:gt_pseudo_forces (ExtendedAbstract_resul.tex)",
             title="Optional: remove the pseudo-force figure (about 70 mm)",
             why=("The figure supports one paragraph whose conclusion is that the pseudo-forces change the trajectory little. "
                  "The three values §4.2 quotes from it (Coriolis up to 0.84 m/s², centrifugal about 0.03 m/s², cross-plane force 18 kN) stay in the text. "
                  "It is the tallest gravity-turn figure, with a three-line caption. "
                  "This removes a figure, not text: the paragraph only loses its pointer to it. "
                  "The PNG leaves Figures/, the README and zip follow, and the code stops writing it. "
                  "Later figures renumber; every reference is a \\ref."),
             rec="Remove the figure and its citation.",
             edits=[e("ER", figblock("ea_gravity_turn_pseudo_forces.png"), ""),
                    e("ER", " (Figure~\\ref{fig:gt_pseudo_forces})", "")]),
    ])

# --- R25: repeated or irrelevant text ----------------------------------------
TABLE_LAWS = SRC["EB"][SRC["EB"].index("\\begin{table}[!htbp]\n  \\centering\n  \\caption{The eight guidance laws compared.}"):
                       SRC["EB"].index("\\paragraph{Gravity turn --}")]

R25 = dict(
    id="R25", title="25. Repeated or irrelevant text (your decision)",
    ask="If you find any repeated or irrelevant information, inform me.",
    items=[
        dict(id="AH-1", where="§2.4 Table 1 (tab:laws) and the open-loop paragraph (ExtendedAbstract_backg.tex)",
             title="Repeated: Table 1 restates the law paragraphs below it (about 45 mm)",
             why=("Each row of Table 1 is said again in §2.4's paragraphs or in the introduction: gravity turn α = 0, the tangent laws, Apollo's linear acceleration, PEG's v_go and the costate law. "
                  "Only two rows are said nowhere else: the constant-pitch-rate law ramps the pitch to the horizontal, and the exponential law is θ = a e^{bt}. "
                  "The proposal moves those two definitions into the open-loop paragraph, which already names both laws, and removes the table. "
                  "Nothing else cites tab:laws. Later tables renumber."),
             rec="Remove the table and move the two definitions as shown.",
             edits=[e("EB", "Table~\\ref{tab:laws} lists the eight laws compared.\n%\nEvery law commands the same single control",
                      "The eight laws compared command the same single control"),
                    e("EB", TABLE_LAWS, ""),
                    e("EB", "as are the pitch rate of the constant-pitch-rate law and the constants $(a,b)$ of the exponential pitch law, introduced in this work.",
                      "as are the pitch rate of the constant-pitch-rate law, which ramps the pitch linearly to the horizontal, and the constants $(a,b)$ of the exponential pitch law $\\theta = a\\,e^{bt}$, introduced in this work.")]),
        dict(id="AH-2", where="§3.5 Experimental Design (ExtendedAbstract_imple.tex) and Table tab:cases",
             title="Repeated: the paragraph lists the cases Table 3 lists (about 8 mm)",
             why=("“it carries the rotation, the engine model and the apogee check”, “it carries direct insertion and the atmosphere” and “the reference is computed in each of the three environments” are the rows of Table 3. "
                  "The proposal keeps why the two laws were chosen and leaves the list to the table."),
             edits=[e("EM", "The gravity turn commands no steering, so the effect of the environment shows in full; it carries the rotation, the engine model and the apogee check.\n%\nPEG steers to an explicit terminal state and recomputes its solution in flight; it carries direct insertion and the atmosphere.\n%\nThe other five laws are flown once, at the baseline, and the optimal reference is computed in each of the three environments flown (Table~\\ref{tab:cases}).",
                      "The gravity turn commands no steering, so the effect of the environment shows in full, and PEG steers to an explicit terminal state and recomputes its solution in flight; the other five laws are flown once, at the baseline (Table~\\ref{tab:cases}).")]),
        dict(id="AH-3", where="§4.1 (ExtendedAbstract_resul.tex, the paragraph after Figure 4)",
             title="Repeated: the cost of losing the rotation, in §4.1 and again in §4.2 (about 6 mm)",
             why=("§4.1 gives the non-rotating reference: 3.30 t less, 454 m/s, 441 m/s of launch-site credit, about 7 kg per m/s. "
                  "§4.2 repeats the 441 m/s and the 3.30 t, where it compares them with the gravity turn. "
                  "§4.5 gives the 6–8 kg per m/s with its reason. The proposal keeps the 3.30 t in §4.1 and points to §4.2."),
             edits=[e("ER", "without the rotation it keeps \\qty{3.30}{\\tonne} less, through \\qty{454}{\\m\\per\\s} more, of which \\qty{441}{\\m\\per\\s} is the launch-site credit, about \\qty{7}{\\kg} of propellant per meter per second.",
                      "without the rotation it keeps \\qty{3.30}{\\tonne} less (Section~\\ref{ssec:res_gt}).")]),
        dict(id="AH-4", where="§4.3 and §4.5 (ExtendedAbstract_resul.tex)",
             title="Repeated: “PEG plans a single burn” four times (about 5 mm)",
             why=("The point is made in §2.4 (“Like the Space Shuttle algorithm, it plans a single burn to its target”, cited to Jaggers), "
                  "in §4.3's first sentence with the same citation, in §4.3's second sentence (“the law plans a single burn to the orbit and renews that plan every cycle”), "
                  "and in §4.5 (“The explicit laws plan a single burn to the orbit and cannot use the coast”). "
                  "The proposal keeps §2.4 and §4.3's second sentence, which adds the renewal every cycle. "
                  "It points §4.3's first sentence back to §2.4 and keeps its Apollo half. "
                  "§4.5 keeps only the consequence. Jaggers stays cited in §2.4."),
             edits=[e("ER", "Both explicit laws were designed for direct insertion: PEG plans a single burn to its target~\\cite{jaggers1974peg}, and the Apollo law, as implemented, steers from engagement to the terminal state with no coast between burns.",
                      "Both explicit laws were designed for direct insertion (Section~\\ref{ssec:guidance}); the Apollo law, as implemented, steers from engagement to the terminal state with no coast between burns."),
                    e("ER", "The explicit laws plan a single burn to the orbit and cannot use the coast (Section~\\ref{ssec:res_peg});",
                      "The explicit laws cannot use the coast (Section~\\ref{ssec:res_peg});")]),
        dict(id="AH-5", where="§4.5 Comparison of All Cases (ExtendedAbstract_resul.tex)",
             title="Repeated: §4.5 restates §4.1, §4.4 and §3.3 (about 12 mm)",
             why=("Four sentences in §4.5 repeat earlier text. "
                  "(1) “the structure of the reference for orbits above about 400 km [Edberg]” is §4.1's sentence with the same citation. "
                  "(2) The open-loop laws' staging at 86–96 km, coasts up to 780 s and climb to 312–365 km are the numbers of §4.4. "
                  "(3) “A particle swarm has no guarantee of converging even to a local optimum… [van den Bergh]” is §3.3's sentence with the same citation, and the 2.56 t is §4.1's. "
                  "(4) “whose family contains the drag-free optimal steering” is said in §2.4 and §4.4. "
                  "Each proposal keeps the claim and points to where it was made."),
             edits=[e("ER", "the structure of the reference for orbits above about \\qty{400}{\\km}~\\cite{Edberg}.",
                      "the structure of the reference (Section~\\ref{ssec:res_reference})."),
                    e("ER", "Three open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, staging at \\qtyrange{86}{96}{\\km} and coasting for at most \\qty{780}{\\s}, after climbing under thrust to \\qtyrange{312}{365}{\\km} (Section~\\ref{ssec:res_other}).",
                      "Three open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, with the higher staging and shorter coasts of Section~\\ref{ssec:res_other}."),
                    e("ER", "A particle swarm has no guarantee of converging even to a local optimum and can stagnate at the best point it has found~\\cite{vandenbergh2010convergence}: the references' swarm points stop up to \\qty{2.56}{\\tonne} short of their extremals, and the gravity turn's gains \\qty{1.06}{\\tonne} when refined.",
                      "The swarm stops short of the optimum (Section~\\ref{ssec:refinement}): the references' swarm points by up to \\qty{2.56}{\\tonne} (Section~\\ref{ssec:res_reference}), and the gravity turn's gains \\qty{1.06}{\\tonne} when refined."),
                    e("ER", "; the open-loop laws, whose family contains the drag-free optimal steering, settle on shorter coasts.",
                      "; the open-loop laws settle on shorter coasts.")]),
        dict(id="AH-6", where="§4.2, pseudo-force paragraph (ExtendedAbstract_resul.tex)",
             title="Repeated: “a launch due east” and the cross-plane term, already in §2.1 (about 3 mm)",
             why=("§2.1 says the launch-site speed is used “as for a launch due east” and that the cross-plane component “cannot act in a planar model and is reported only as a diagnostic”. "
                  "§4.2 says both again. The proposal keeps §4.2's new fact, the 18 kN, and points to §2.1."),
             edits=[e("ER", "The launch-site credit is that of a launch due east and the cross-plane force reaches \\qty{18}{\\kilo\\newton}, which the planar model computes but cannot act on.",
                      "The cross-plane force, which the planar model cannot act on (Section~\\ref{ssec:flight_mechanics}), reaches \\qty{18}{\\kilo\\newton}.")]),
        dict(id="AI-1", where="§3.1 Vehicle and Mission (ExtendedAbstract_imple.tex)",
             title="Irrelevant: atmosphere-exit thresholds no case uses (about 8 mm)",
             why=("“The simulator can also end the atmosphere at a dynamic-pressure threshold of 1000 Pa or an aerothermal-flux threshold of 1135 W/m²” describes options no case in the abstract flies. "
                  "What matters is why the altitude was chosen. The proposal folds that reason into the jettison sentence and keeps the Morgado citation on it."),
             edits=[e("EM", "The \\qty{1900}{\\kg} fairing is jettisoned, and the atmosphere taken as left, as the vehicle climbs through \\qty{65}{\\km}~\\cite{kluever2018space}.\n%\nThe simulator can also end the atmosphere at a dynamic-pressure threshold of \\qty{1000}{\\pascal} or an aerothermal-flux threshold of \\qty{1135}{\\watt\\per\\m\\squared}~\\cite{Morgado2022_MultistagePrelimDesignTrajectoryOpt}; the altitude is preferred because it is the same for every trajectory, whereas a load- or heating-based threshold would move the jettison with the variables being optimized.",
                      "The \\qty{1900}{\\kg} fairing is jettisoned, and the atmosphere taken as left, as the vehicle climbs through \\qty{65}{\\km}~\\cite{kluever2018space}, an altitude that, unlike a load- or heating-based threshold~\\cite{Morgado2022_MultistagePrelimDesignTrajectoryOpt}, does not move with the variables being optimized.")]),
        dict(id="AI-2", where="§3.5 Experimental Design (ExtendedAbstract_imple.tex)",
             title="Irrelevant: one process per case (about 6 mm)",
             why=("“Each case runs in its own process, so no simulator state carries from one case into the next” is a software precaution. "
                  "It does not change any result a reader of the abstract sees. The thesis keeps it."),
             edits=[e("EM", "\n%\nEach case runs in its own process, so no simulator state carries from one case into the next.", "")]),
        dict(id="AI-3", where="§1 Introduction, contributions (ExtendedAbstract_intro.tex)",
             title="Irrelevant and inconsistent: “nine guidance laws” (no space)",
             why=("The same paragraph says eight laws, as do the abstract and Table 1. "
                  "Nine counts classical PEG, which the simulator has but no case flies. "
                  "Here the number adds nothing and reads as a contradiction. The proposal drops it."),
             edits=[e("EI", "in which nine guidance laws, four optimization architectures",
                      "in which the guidance laws, four optimization architectures")]),
        dict(id="AI-4", where="§5 Conclusions, second finding (ExtendedAbstract_concl.tex)",
             title="Repeated within one sentence: the Apollo law named twice (about 2 mm)",
             why=("“PEG, which like the Apollo law was designed for direct insertion, … and the Apollo law behaves alike” names Apollo twice in one sentence. "
                  "The proposal names both laws once."),
             edits=[e("EC", "aimed at the orbit, PEG, which like the Apollo law was designed for direct insertion, cannot use the coast and finishes \\qty{6.79}{\\tonne} short, and the Apollo law behaves alike, while aimed at the coast-start waypoint the same law finishes \\qty{0.77}{\\tonne} short.",
                      "aimed at the orbit, PEG and the Apollo law, both designed for direct insertion, cannot use the coast, and PEG finishes \\qty{6.79}{\\tonne} short, while aimed at the coast-start waypoint it finishes \\qty{0.77}{\\tonne} short.")]),
    ])

block = "\nR24 = " + repr(R24) + "\n\nR25 = " + repr(R25) + "\n"
for k in FILES:
    block = block.replace("'@@%s@@'" % k, k)
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23]\n"
assert s.count(old) == 1
s = s.replace(old, block + old.replace("R23]", "R23, R24, R25]"))
if "EBIB = " not in s.split("R1 = dict")[0]:
    pass  # EBIB is defined later in content.py, before R24
open(p, "w", encoding="utf-8").write(s)
print("added R24, R25;", len(BIBLINES), "bib lines")
