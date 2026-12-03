r"""Build the "Ascent Cases Redesign" review page (Section 5.4), 2026-11-30.

Reads the current thesis (Thesis_Implementation.tex) and the proposal (../proposed_5_4.tex),
shows each card as a word diff against the text it replaces, and writes ascent_cases_review.html
next to this file. Figures are copied into ./fig/ and published beside the page.
"""
import difflib, html, json, os, re, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
THESIS = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
SCR = r"C:\Users\eduar\AppData\Local\Temp\claude\8d0fbe531235107b\7cdbf62c-c14a-4e7c-aa76-01b938c10463\scratchpad\cases54\out"
# every card diffs against the text the page was built on (dc32934); line ranges below refer to it
BASE_COMMIT = "dc32934"
cur = subprocess.run(["git", "-C", THESIS, "show", BASE_COMMIT + ":Thesis_Implementation.tex"],
                     capture_output=True, text=True, encoding="utf8").stdout.splitlines()
L = lambda a, b: "\n".join(cur[a - 1:b])          # 1-based, inclusive
commit = subprocess.run(["git", "-C", THESIS, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()

prop = open(os.path.join(HERE, "..", "proposed_5_4.tex"), encoding="utf8").read()
blocks = {}
for m in re.finditer(r"^%% CARD (\S+) \| ([^\n]*)\n(.*?)(?=^%% CARD |\Z)", prop, re.S | re.M):
    blocks[m.group(1)] = (m.group(2).strip(), m.group(3).strip("\n"))

# S-11 replaces text already in the thesis (S-2, implemented)
_t = subprocess.run(["git", "-C", THESIS, "show", "b45a477:Thesis_Implementation.tex"],
                    capture_output=True, text=True, encoding="utf8").stdout.splitlines()
_i = [k for k, l in enumerate(_t) if l.startswith("Second, a closed-loop law started")][0]
S11 = chr(10).join(_t[_i:_i + 3])

# N-1 replaces the summary subsection now in the thesis
_h = subprocess.run(["git", "-C", THESIS, "show", "4860cd0:Thesis_Implementation.tex"],
                    capture_output=True, text=True, encoding="utf8").stdout.rstrip().splitlines()
_k = [k for k, l in enumerate(_h) if l.startswith(chr(92) + "subsection{Summary of the Ascent Cases}")][0]
N1 = chr(10).join(_h[_k:])

# N-3 to N-6 come from the user's suggestions in the Chapter 5 doc (2026-12-03), made on 2377887
_d = subprocess.run(["git", "-C", THESIS, "show", "2377887:Thesis_Implementation.tex"],
                    capture_output=True, text=True, encoding="utf8").stdout
def span(a, b):
    i = _d.index(a)
    return _d[i:_d.index(b, i) + len(b)]
DOCN = {
    "N-3": span("This chapter joins these parts", "used in this work."),
    "N-4": span("The simulator is a program written", "is the angle of attack."),
    "N-5": span("A single flight needs every one", r"\end{figure}"),
    "N-6": span("The two loops meet only", "the simulator itself."),
}

# N-7 and N-8: the doc suggestion of 2026-12-03 17:24, on 45fe91e
_d = subprocess.run(["git", "-C", THESIS, "show", "45fe91e:Thesis_Implementation.tex"],
                    capture_output=True, text=True, encoding="utf8").stdout
DOCN["N-7"] = span("A closed-loop law takes its coefficients", "set or optimized.")
DOCN["N-8"] = span("The guidance law is one of these decisions.", r"\end{table}")

# the current text each card replaces (line ranges at the commit above)
BASE = {
    "S-1": L(175, 179),
    "S-2": L(181, 195) + "\n\n" + L(291, 291),
    "S-3": L(197, 217),
    "S-4": L(219, 248),
    "S-5": L(288, 311) + "\n\n" + L(279, 286) + "\n\n" + L(312, 319),
    "S-6": L(350, 393),
    "S-7": L(321, 348),
    "S-8": "",
    "S-9": L(396, 417),
    "S-10": L(125, 128),
    "S-11": S11,
    "N-1": N1,
    **DOCN,
    "N-2": "The objective is the penalized sum $J$ of Section~" + chr(92) + "ref{ssec:cost_function}, " + chr(92) + "textcolor{red}{with the flight-path-angle weight lowered to $w_" + chr(92) + "gamma = 3$.}",
}
SRC = {
    "N-7": "§5.2.3, third paragraph (Overleaf 45fe91e); the table comes from §5.3",
    "N-8": "§5.3, paragraph and Table 5.1 (Overleaf 45fe91e)",
    "N-3": "chapter introduction (Overleaf 2377887)",
    "N-4": "§5.1, first paragraph (Overleaf 2377887)",
    "N-5": "§5.1, loop paragraph and Figure 5.1 (Overleaf 2377887)",
    "N-6": "§5.1, last paragraph (Overleaf 2377887)",
    "S-1": "replaces lines 175–179",
    "S-2": "replaces lines 181–195; its fourth paragraph is moved from current Case B (line 291)",
    "S-3": "replaces lines 197–217",
    "S-4": "replaces lines 219–248",
    "S-5": "built from current Case B (lines 288–319) and two paragraphs of current Case A (lines 279–286)",
    "S-6": "built from current Case D (lines 350–393)",
    "S-7": "built from current Case C (lines 321–348)",
    "S-8": "new subsection",
    "S-9": "replaces lines 396–417",
    "S-10": "replaces lines 125–128 of §5.2.4 Limitations",
    "S-11": "replaces two paragraphs of §5.4.1 (implemented from S-2)",
    "N-1": "replaces lines 391 to the end (Overleaf 4860cd0)",
    "N-2": "replaces the last sentence of line 319",
}
WHY = {
    "N-7": "YOUR EDIT: “(Chapter 3)” is struck, and “Maybe table 5.1 should be put in the guidance variables subsection so this sentence can refer it”. RECOMMENDATION: agree. This sentence introduces the constants and the costates, so the table that lists them belongs after it. The sentence now references the table instead of Chapter 3. The caption changes, because the table can no longer speak of the design vector 𝐱, which is only defined in §5.3; the rows do not change. The table stays Table 5.1, so the references from §5.4 and Chapter 6 still hold. Approve together with N-8.",
    "N-8": "YOUR EDIT: “then in section 5.3 when they need table 5.1 it can be also referenced back to here”. RECOMMENDATION: agree. The table leaves §5.3 and the paragraph references it, with its section. The sentence on what an open-loop law and the optimal-control law need is replaced, since §5.2.3 already says it; what §5.3 adds is that these variables enter 𝐱 when they are optimized. The sentence on closed-loop laws stays. Approve together with N-7.",
    "N-3": "YOUR EDIT: “I dont like this paragraph, try to rephrase it”. RECOMMENDATION: the proposal says the same in the same order (simulator, variables and limitations, design vector, cases), without the “It first … It then … Finally” list, and says what an ascent case is in one sentence.",
    "N-4": "YOUR EDITS: show the state equation and reference the Chapter 2 figure with the plane and the forces; reference the equations; the last sentence should not say what each chapter gives. RECOMMENDATION: agree with all three. The figure is the angle and force conventions (fig:angle_conventions). The equations are the five rates of §2.5.2, and the two rotation terms of §2.5.3, which are added only when the Earth rotates. CHECK: Chapter 2 calls the state 𝐱, but in this chapter 𝐱 is the design vector, so the state is shown here without a name. If you want it named, I recommend a different letter than 𝐱. The new equation becomes (5.1) and the others shift by one.",
    "N-5": "YOUR EDIT: the caption should be short, with the description in the text. RECOMMENDATION: agree. The caption keeps its first sentence. Most of the rest was already in the text; only the guidance–dynamics–integration step was missing, so it is added to the inner-loop sentence, and the paragraph is split in two to keep it short. Following your remark on naming chapters (N-4), “of Chapter 4” is also dropped here. The figure itself does not change.",
    "N-6": "YOUR EDIT: the last sentence is struck through, “(Remove)”. RECOMMENDATION: agree. It is also not true for Ascent Case D, which flies other models, and §5.4.1 already states what is common to Cases A to C.",
    "N-1": "Revised from your comments (2026-12-02). Figure: the key only names the ascent cases, D is one tile, and every cell is labelled. Text: the pairs without a case are said to be flyable by the user in the simulator. Table: D is one row, with its model as “Varied” (§5.4.6 gives the two models). A and B exclude optimal control, as you confirmed. CHECK ON THE DISCLAIMER: the code accepts all 28 pairs, but only through the segmented mode, where the hand-off is an altitude (set or searched) and not the stage change, and the first law aims at a waypoint of a stored optimal trajectory. That is not the common ascent of §5.4.1 and conflicts with the Limitations (no waypoint). The sentence is exactly true only after the code hands off at staging. Four of the five ascents of C also need first-stage laws the optimal-control code does not have yet (K-1). RED TEXT: edited to one sentence, no longer red.",
    "N-2": "Revised from your comment (2026-12-02). The claim is that the gravity turn cannot in general meet all the conditions with a single burn (not that it can); each step is now sourced. (1) The thrust does not act on γ at α = 0: Eq. planar_eom_b. (2) The turn is set by the kick: Culler & Fried 1957, abstract (the solutions depend on the thrust-to-weight ratio and the kick parameter; no drag), and Edberg & Costa p. 370 (the kick angle is found by shooting on the final flight-path angle). (3) A steeper turn ends higher and slower: Teofilatto p. 104 (the state at the end of the turn depends on a single parameter). (4) Two variables for three conditions is counting. No source found states the whole conclusion, so it is worded “in general”. That the lower weight favors the altitude comes from our own runs at 500 km; check it at 280 km when Case B is re-flown. The reason is limited to the gravity turn because the other laws steer γ.",
    "S-1": "Drops the story of a broad case narrowed step by step. States up front that A–C are the compared ascents and D is the model study, so each case has its role from the first paragraph.",
    "S-2": "The common ascent now carries the two model choices (atmosphere, no rotation) and the hand-off at the stage change, with both reasons you gave: exit and staging are close in time, and closed-loop/optimal-control laws started before staging would have to predict across it. Revised 2026-11-30: the closeness of exit and staging is now sourced (Edberg & Costa 2022, p. 295; Falcon 9 webcast telemetry of EchoStar 23, Inmarsat-5 F4 and Intelsat 35e: 65 km at 155/158/159 s, MECO at 166/168/166 s), replacing the simulator's own number. The literature argument for an open-loop first stage moves here from current Case B, so it is stated once for all cases.",
    "S-3": "Three rows added: Earth rotation, atmosphere, guidance hand-off. The two model rows say they change only in Case D. The lift-off sentence is kept.",
    "S-4": "The pool every case draws from. 'Hand-off' leaves the pool (the common ascent fixes it) and 'guidance law' and 'law constants' split by stage, so c₁ and c₂ can be told apart in Cases A–C. The paragraph saying the law is the user's choice is dropped: each case now says which law each stage may fly.",
    "S-5": "Current Case B becomes Case A. Its reason to exist: one fixed first stage, so the second-stage laws are compared on equal terms. The literature paragraph moved to the common ascent; the pontani multi-arc and percentage paragraphs come from current Case A, which is removed. The closing paragraph (closed-loop laws are made for direct insertion) is kept as the bridge to Case B.",
    "S-6": "Current Case D becomes Case B. Bridge from A: the closed-loop laws are made for a direct insertion, so B flies them as designed and, set against A, shows what the coast is worth. 'The hand-off is MECO' is dropped (now common).",
    "S-7": "Current Case C, generalised: the first stage may fly any open-loop law, the second stage always the optimal-control law. Bridge: A and B fix the form of the steering in both stages; C asks for the best second-stage steering and lets the first-stage program vary. With the gravity turn it shares Case A's first stage, so the two differ only in the second-stage steering. No trajectory is called a reference (user, 2026-12-01). The design vector gains c₁ (7 to 10 variables). New schematic figure for its flight.",
    "S-8": "New. Re-flies Case C with the gravity turn (gravity turn + optimal control, your comment of 2026-12-02) with rotation on (D1) and without atmosphere (D2), re-optimising each, one model choice at a time. See Q-4.",
    "S-9": "The waterfall diagram goes, as you asked. A short table replaces it as the side-by-side view, and the arc-structure figure is redrawn for A, B and C. Your red closing note is kept as it is.",
    "S-10": "Your comment (2026-12-02): the full explanation is given here, in four bullets: optimal control, no waypoint, why the first law cannot be closed-loop (the orbit plan abandoned, the prediction across staging), and why it is open-loop. The wording 'reference trajectory' is gone.",
    "S-11": "Companion of S-10: with the detail now in the Limitations, §5.4.1 keeps only the conclusions and points there. The first reason for the hand-off (staging close to the atmosphere exit) is not touched. Apply together with S-10.",
}

FIGS = {   # (file, label, status, note)
    "S-2": [("common_phases.png", "fig:common_phases", "changed",
             "The hand-off marker inside Stage 2 is gone: the stage-1 law box now spans kick→MECO, the stage-2 law box ignition→orbit, and 'hand-off' sits over the staging gap. 'architecture' → 'ascent case'.")],
    "S-5": [("arch_variables_A.png", "fig:arch_vars_A", "changed", "Redrawn from current Fig. B with the per-stage pool."),
            ("pso_coast_architecture.png", "fig:pso_coast_architecture", "unchanged", "Kept as it is; caption renamed.")],
    "S-6": [("arch_variables_B.png", "fig:arch_vars_B", "changed", "Redrawn from current Fig. D."),
            ("direct_architecture.png", "fig:direct_architecture", "unchanged", "Kept as it is; caption renamed.")],
    "S-7": [("arch_variables_C.png", "fig:arch_vars_C", "changed", "2026-12-02: first-stage law reads Open-Loop, Any. c₁ joins the design vector; c₂ is the initial costates λ₀ (Table 5.3)."),
            ("ocp_coast_architecture.png", "fig:ocp_coast_architecture", "new", "The Case A schematic with its two legend entries renamed (open-loop law, optimal control).")],
    "S-8": [("arch_variables_D.png", "fig:arch_vars_D", "new", "Defined panel names the base case and the two model changes.")],
    "S-9": [("architecture_arc_structures.png", "fig:arc_structures", "changed", "Rows A, B, C; no altitude hand-off; Case C labelled open-loop law → optimal control.")],
    "N-1": [("ascent_case_combinations.png", "fig:case_combinations", "new", "Replaces fig:arc_structures. Script: dev-notes/figures/fig_ascent_case_combinations.py.")],
}
REMOVED = [
    ("Current Case A, Segmented Multi-Law Guidance (lines 250–286)",
     "Removed. Its two-law idea survives as the per-stage laws of the common ascent; its altitude hand-off does not. Two of its paragraphs (multi-arc decomposition, timing as percentages) move to the new Case A.",
     L(250, 278)),
]
REMOVED_FIGS = ["arch_waterfall.png (fig:arch_waterfall)", "segmented_waypoints.png (fig:segmented_waypoints)"]

QUESTIONS = [
    ("Q-1", "Gravity turn inside Case C",
     "I wrote Case C so that the gravity turn counts as one of its open-loop first-stage laws, so 'C with the gravity turn' shares Case A's first stage (the current pmp_baseline). Keep that, or should C exclude the gravity turn?"),
    ("Q-2", "Kick before an open-loop first-stage law",
     "In Case C, a first-stage law such as the constant pitch rate or the linear tangent starts after the pitch-over kick, so γp stays in x beside c₁. Is that the intent, or should the law replace the kick?"),
    ("Q-3", "Case D: which ascents are re-flown",
     "Answered by your S-8 comment (2026-12-02): Case C with the gravity turn and optimal control. Nothing left to decide here unless you also want a law of Case A re-flown on each model."),
    ("Q-4", "Case D: re-optimise or replay",
     "Answered by S-8 as approved: the design vector is searched again under each model, so D1 and D2 are the best ascents of their models."),
    ("Q-5", "Case letters and labels",
     "I kept the letters A–D with new meanings and kept the LaTeX labels of the subsections they grew from (ssec:pso_coast for A, ssec:direct for B, ssec:indirect_pmp_impl for C), so references from Chapters 3, 6, 7 and Appendix A still resolve. Fine, or rename the labels too?"),
]
KNOCK = [
    "Code: Case C with an open-loop first-stage law other than the gravity turn is not implemented. The indirect solver's first stage is the gravity-turn kick only (indirect_pso_solver → ra.run_stage1). It needs c₁ in the PMP decision vector and the law in Stage 1.",
    "Code: the results-matrix baseline flies a rotating Earth. Cases A–C need it off (ENABLE_EARTH_ROTATION = False), which means re-flying the matrix. That is due anyway after the drag polar (2026-11-30).",
    "Chapter 6: its segmented section (Thesis_Results.tex line 604) and gt_apogee rows belong to cases that no longer exist; the chapter needs restructuring around A–D. The abstract (line 21) and Chapter 7 (lines 27, 111, 158) also still describe a segmented case. Chapter 6 and Appendix A still call a trajectory the reference.",
    "Done (Overleaf 4860cd0, 2026-12-02): the four references to the removed segmented section (Appendix A lines 68, 75, 188; Chapter 6 line 609) point elsewhere or are explained in place.",
    "Chapter 5 elsewhere: §5.2.3 'at most two laws, both … aimed at orbit insertion' still holds. Fig. 5.3 caption and §5.3 need no change.",
]

# ---------------------------------------------------------------- diff
TOK = re.compile(r"\s+|[^\s]+")
def diff_html(a, b):
    ta, tb = TOK.findall(a), TOK.findall(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        A, B = html.escape("".join(ta[i1:i2])), html.escape("".join(tb[j1:j2]))
        if op == "equal": out.append(A)
        if op in ("delete", "replace") and A.strip(): out.append("<del>%s</del>" % A)
        if op in ("insert", "replace") and B.strip(): out.append("<ins>%s</ins>" % B)
        elif op in ("insert", "replace"): out.append(B)
    return "".join(out)

DONE = {k: "Implemented in the thesis, Overleaf c17d93a (2026-11-30)." for k in ("S-1", "S-2", "S-3", "S-4")}
DONE.update({k: "Implemented in the thesis, Overleaf d6ea1f2 (2026-12-01): replaces the old Case A (segmented), B, C and D subsections." for k in ("S-5", "S-6", "S-7")})
DONE["S-8"] = "Implemented in the thesis, Overleaf b45a477 (2026-12-02): new subsection before the summary."
DONE.update({k: "Implemented in the thesis, Overleaf dbf3a44 (2026-12-02)." for k in ("S-9", "S-10")})
DONE["S-2"] +=" The moved sentence was also taken out of current Case B (now line 299), and Figure common_phases was rendered into the thesis."

DONE["N-2"] = "Implemented in the thesis, Overleaf a77f406 (2026-12-02), with a paragraph break before the reason."

DONE.update({k: "Implemented in the thesis, Overleaf 45fe91e (2026-12-03)." for k in ("N-3", "N-4", "N-5", "N-6")})
DONE.update({k: "Implemented in the thesis, Overleaf aafcd2b (2026-12-03)." for k in ("N-7", "N-8")})
DONE["N-1"] = "Implemented in the thesis, Overleaf b5413c6 (2026-12-02)."

cards = []
for cid in ["S-1", "S-2", "S-3", "S-4", "S-5", "S-6", "S-7", "S-8", "S-9", "S-10", "S-11", "N-7", "N-8", "N-3", "N-4", "N-5", "N-6", "N-1", "N-2"]:
    title, new = blocks[cid]
    base = BASE[cid]
    cards.append(dict(id=cid, title=title, src=SRC[cid], why=WHY[cid], new=new, done=DONE.get(cid, ""),
                      diff=diff_html(base, new) if base else "<ins>%s</ins>" % html.escape(new),
                      figs=[dict(f=f, label=l, status=s, note=n) for f, l, s, n in FIGS.get(cid, [])]))

os.makedirs(os.path.join(HERE, "fig"), exist_ok=True)
for c in cards:
    for f in c["figs"]:
        shutil.copy(os.path.join(SCR, f["f"]), os.path.join(HERE, "fig", f["f"]))
for f in ["arch_variables_A.png", "arch_variables_B.png", "arch_variables_C.png", "arch_variables_D.png",
          "arch_waterfall.png", "common_phases.png", "architecture_arc_structures.png"]:
    shutil.copy(os.path.join(THESIS, "Figures", f), os.path.join(HERE, "fig", "cur_" + f))

data = dict(cards=cards, q=[dict(id=a, t=b, q=c) for a, b, c in QUESTIONS], knock=KNOCK,
            removed=[dict(t=t, why=w, diff="<del>%s</del>" % html.escape(x)) for t, w, x in REMOVED],
            removedFigs=REMOVED_FIGS, commit=BASE_COMMIT)
page = open(os.path.join(HERE, "template.html"), encoding="utf8").read()
page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
open(os.path.join(HERE, "ascent_cases_review.html"), "w", encoding="utf8").write(page)
print("built", len(page), "bytes at", commit, "|", len(cards), "cards")
