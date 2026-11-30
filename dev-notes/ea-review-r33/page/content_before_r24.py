r"""Items of the "Extended Abstract Review" page (session 53c90b03, from 2026-10-23).

One section per request the user makes in the chat. Each item:
  id, where, title, why, rec (optional), edits [(file, old, new)] relative to the thesis repo,
  optional: optional=True, keep=True, done=("Implemented.", "detail"), body (raw HTML, e.g. a figure).
build.py checks every old string occurs exactly once (new string once for done items).
"""

EA = "ExtendedAbstract/"
EI = EA + "ExtendedAbstract_intro.tex"
EB = EA + "ExtendedAbstract_backg.tex"
EM = EA + "ExtendedAbstract_imple.tex"
ER = EA + "ExtendedAbstract_resul.tex"
EC = EA + "ExtendedAbstract_concl.tex"
EAB = EA + "ExtendedAbstract_abstr.tex"
EMAIN = EA + "ExtendedAbstract.tex"

README = EA + "ExtendedAbstract_README.txt"

FIG_STYLE = 'style="max-width:{w}px;width:100%"'


def fig(src, w, cap):
    return (f'<figure class="fig"><img src="{src}" alt="{cap}" {FIG_STYLE.format(w=w)}></figure>'
            f'<p class="tcap">{cap}</p>')


R1 = dict(
    id="R1", title="1. A reference-frame figure in §2.1",
    ask="In section 2.1 we should add a figure to show the reference frame. We could use a figure from the thesis.",
    items=[
        dict(
            id="F-1", done=("Implemented, two rounds.", "Round 2 (your edited version): thinner vectors, the crust band along the whole surface, launch site in black; thesis f106d54, code a01deb1. Round 1, as approved: fig_angle_conventions.py --abstract writes ExtendedAbstract/Figures/ea_frame.png (thesis figure unchanged byte for byte), both edits applied, README updated; ref/label sweep clean; thesis ab8ba86, code 5447010. Zip rebuilt."),
            where="§2.1 Ascent Flight Mechanics, after the first paragraph",
            title="Add the thesis's angle-and-force figure (Fig. 2.x, fig:angle_conventions), redrawn at column width",
            why=("§2.1 defines the planar frame in words: a vertical plane over a spherical Earth, the state [s, r, v, γ, m], "
                 "and α = θ − γ measured from the local horizon. The thesis figure that draws exactly this is fig:angle_conventions "
                 "(Chapter 2, at the planar equations of motion): Earth centre O, R_E, h, downrange s from the launch site, the local "
                 "horizon, v, γ, θ, α and the four forces. "
                 "As drawn for the thesis it is 15.7 cm wide, so in one 7.8 cm abstract column its labels would print at about 5.5 pt, "
                 "against the 10 pt rule. The draft below is the same drawing at column width, every label at 10 pt "
                 "(prints at 10.9 pt): θ and α are opened slightly so their labels clear the arrows, the r label is dropped "
                 "(r = R_E + h goes in the caption), and the boxed sign note moves into the caption. "
                 "It costs about a third of a column."),
            body=(fig("fig/ea_frame.png", 420, "Now in the abstract (round 2), at column width.")
                  + fig("fig/angle_conventions.png", 520, "For comparison: the thesis figure.")),
            rec=("Add an --abstract option to dev-notes/figures/fig_angle_conventions.py that writes "
                 "ExtendedAbstract/Figures/ea_frame.png as drafted (the thesis figure stays as it is), "
                 "list it in the abstract README, and apply the two edits shown."),
            edits=[
                (EB,
                 "flight-path angle and mass), the equations of motion are~\\cite{griffin2004space}:",
                 "flight-path angle and mass; Figure~\\ref{fig:frame}), the equations of motion are~\\cite{griffin2004space}:"),
                (EB,
                 "$A_e = (T_{vac}-T_{SL})/p_0$~\\cite{sutton2017rocket}.\n",
                 "$A_e = (T_{vac}-T_{SL})/p_0$~\\cite{sutton2017rocket}.\n"
                 "\n"
                 "\\begin{figure}[!htbp]\n"
                 "  \\centering\n"
                 "  \\includegraphics[width=\\linewidth]{Figures/ea_frame.png}\n"
                 "  \\caption{Planar ascent geometry over a spherical Earth, with $r = R_E + h$. All angles are measured from the local horizon; $\\alpha = \\theta - \\gamma$ is drawn positive, and the kick maneuver is $\\alpha < 0$.}\n"
                 "  \\label{fig:frame}\n"
                 "\\end{figure}\n"),
            ]),
        dict(
            id="F-2", optional=True, rejected=True, done=("Rejected.", "Your decision in the chat, 2026-10-23: not added; F-1 already shows the frame."), where="§2.1, second paragraph (pseudo-forces)",
            title="Alternative or addition: the East–North–Up triad (fig:enu_triad)",
            why=("If by 'reference frame' you meant the rotating frame of the second paragraph, the thesis figure for it is the "
                 "ENU triad, where the pseudo-forces are resolved. I do not recommend it for the abstract: it introduces the azimuth β, "
                 "which the abstract never uses, it needs the BateMuellerWhite1971Fundamentals entry copied into the abstract's bibliography, "
                 "and at column width its smallest labels print at 9.9 pt, so it too needs an abstract copy with larger labels. "
                 "F-1 already shows the frame the equations are written in."),
            body=fig("fig/ENU_Bate.png", 360, "The thesis figure as it is."),
            rec=("Do not add it. If you want it, approve with a note saying whether it replaces F-1 or goes with it, and I will "
                 "draft its column-width copy and caption on this page first.")),
    ])

R2 = dict(
    id="R2", title="2. Sections 2.2 and 2.3: the gain, the target radius, the first stage and the cost function",
    ask=("The formula for the delta_v gain should also be shown in section 2.2. In 2.3, in the phrase \"The vehicle leaves "
         "the pad vertically, at rest relative to the rotating Earth, and must reach a circular orbit of altitude h′\", it should "
         "be mentioned that r′ is the target altitude. In 2.3, line 98, it should be added that the first stage is flown with a "
         "gravity turn. In 2.3, line 100, I would like the cost function to be presented as it is in the thesis, in a more formal way."),
    items=[
        dict(
            id="G-1", done=("Implemented.", "Applied as approved; pushed as thesis c644036; ref/label sweep clean."), where="§2.2 Performance Losses, after Eq. (dv_losses)",
            title="Show the gain as a formula",
            why=("The section ends its budget with 'and the gain is the speed of the launch site' and gives no formula. "
                 "The draft writes the gain the model actually credits: ω_E r′ cos φ, the launch-site speed of §2.1 taken at the "
                 "target radius. It is the same speed subtracted in v′ (§2.3) and computed by losses.launch_site_gain(). "
                 "A discrepancy to know about: the thesis's Eq. (dv_gain) in Chapter 2 writes the launch-site term as V_equator cos φ, "
                 "the speed at the surface, which is about 8 % smaller (R_E against R_E + 500 km) than what the model credits. It also adds "
                 "a ΔV_shaping term, which the budget never computes. Copying the thesis form would carry both into the abstract. "
                 "If you prefer the thesis form anyway, use Edit; the Chapter 2 equation is a separate fix (see the note at the end)."),
            edits=[(EB,
                    "and the gain is the speed of the launch site.\n",
                    "and the gain is the speed of the launch site of Section~\\ref{ssec:flight_mechanics}, taken at the target radius $r'$ of Eq.~\\eqref{eq:terminal},\n"
                    "%\n"
                    "\\begin{equation}\n"
                    "  \\Delta V_{\\mathrm{gain}} = \\omega_E\\, r'\\cos\\phi \\ .\n"
                    "  \\label{eq:dv_gain}\n"
                    "\\end{equation}\n")]),
        dict(
            id="G-2", done=("Implemented.", "Applied as approved; pushed as thesis c644036."), where="§2.3 The Optimal Ascent Problem, line 96 (89 before F-1)",
            title="Define r′ where the target is stated",
            why=("r′ first appears in the definition of v′ two lines below and is never defined. Strictly, r′ is the target radius, "
                 "not the altitude: the altitude is h′, and r′ = R_E + h′. The draft names both in the sentence you pointed to."),
            edits=[(EB,
                    "and must reach a circular orbit of altitude $h'$,\n",
                    "and must reach a circular orbit of altitude $h'$, that is, of radius $r' = R_E + h'$,\n")]),
        dict(
            id="G-3", done=("Implemented.", "Applied as approved; pushed as thesis c644036."), where="§2.3, line 105 (98 before F-1)",
            title="Say that the first stage flies a gravity turn",
            why=("Every architecture flies the first stage the same way: a pitch-over to γ_p, then a gravity turn at α = 0 to "
                 "staging. The sentence names only γ_p, which leaves the reader to infer the gravity turn."),
            edits=[(EB,
                    "The first stage is steered only through the pitch-over angle $\\gamma_p$, and the second stage",
                    "The first stage flies a gravity turn, $\\alpha = 0$, after a pitch-over to the angle $\\gamma_p$, its only control, and the second stage")]),
        dict(
            id="G-4", done=("Implemented.", "Applied as approved; pushed as thesis c644036; ref/label sweep clean."), where="§2.3, line 107 (100 before F-1)",
            title="State the problem in the thesis's formal layout (Eq. optimal_ascent_problem)",
            why=("The thesis states the problem as a Determine / To minimize / Subject to block (Chapter 3, Eq. optimal_ascent_problem). "
                 "The draft keeps that layout and its words. Three differences: 'on the second stage' is dropped, because the sentence "
                 "before it already says so and the line would not fit the column; the initial conditions stay in words, as in the "
                 "abstract's opening sentence; and the thesis's 'No path constraint is imposed' is carried over. "
                 "The new label eq:ocp is not cited anywhere yet."),
            edits=[(EB,
                    "The problem is to choose $\\gamma_p$, the three durations and $\\alpha(t)$ so as to minimize $J = \\Delta t_1 + \\Delta t_3$ subject to Eqs.~\\eqref{eq:eom} and~\\eqref{eq:terminal}.\n",
                    "The problem is therefore\n"
                    "%\n"
                    "\\begin{equation}\n"
                    "\\begin{aligned}\n"
                    "  \\text{Determine} \\quad & \\gamma_p,\\ \\Delta t_1,\\ \\Delta t_c,\\ \\Delta t_3 \\ \\text{and}\\ \\alpha(t) \\\\\n"
                    "  \\text{To minimize} \\quad & J = \\Delta t_1 + \\Delta t_3 \\\\\n"
                    "  \\text{Subject to} \\quad & \\text{Eqs.~\\eqref{eq:eom} and~\\eqref{eq:terminal}}\n"
                    "\\end{aligned}\n"
                    "\\label{eq:ocp}\n"
                    "\\end{equation}\n"
                    "%\n"
                    "No path constraint is imposed.\n")]),
        dict(
            id="G-5", done=("Implemented.", "Your version, fix it in the thesis: Eq. (dv_gain) now reads ω_E (R_E + h′) cos φ + ΔV_shaping, with a sentence pointing to §ssec:frames; pushed as thesis 570d6fc. It matches the 441 m/s Chapter 6 quotes."), where="Thesis, Chapter 2, Eq. (dv_gain) (Thesis_Ascent_Background.tex l.518)", optional=True,
            title="Flag: the thesis's gain equation credits the surface speed, the model the speed at the target radius",
            why=("Found while drafting G-1, and outside the abstract. Eq. (dv_gain) gives V_equator cos φ, and the model credits "
                 "ω_E (R_E + h′) cos φ everywhere: the target, the conversion, the budget and the pseudo-forces, as Chapter 2 "
                 "itself says at l.251 ('the same speed ω_E r cos φ'). No code change, only the thesis text."),
            rec=("Park it as a thesis flag in dev-notes/thesis-flags.md for the thesis review; no edit to the abstract here.")),
    ])

I1_OLD = r"""Indirect methods solve this problem through the first-order necessary conditions, which yield more accurate solutions than direct methods but are acutely sensitive to the initial costates~\cite{BettsSurvey1998, Conway2012SurveyMethodsContinuousDynamicSystems}.
%
For the drag-free second stage, the Hamiltonian $H = \lambda_r\dot r + \lambda_v\dot v + \lambda_\gamma\dot\gamma$ gives the costate equations $\dot{\boldsymbol\lambda} = -\partial H/\partial\mathbf{x}$~\cite{Morgado2022_MultistagePrelimDesignTrajectoryOpt}, and minimizing $H$ with respect to $\alpha$ gives the control law
%
\begin{equation}
  \alpha = \operatorname{atan2}\!\left(-\lambda_\gamma/v,\ -\lambda_v\right) .
  \label{eq:pmp_control}
\end{equation}
%
The costate equations are homogeneous, so only the direction of $\boldsymbol{\lambda}$ matters.
%
The costates are continuous across the arcs, and the free durations are closed by the conditions under which the burn time is stationary with respect to each of them,
"""

I1_NEW = r"""Indirect methods solve this problem through the first-order necessary conditions, which yield more accurate solutions than direct methods but are acutely sensitive to the initial costates~\cite{BettsSurvey1998, Conway2012SurveyMethodsContinuousDynamicSystems}.
%
Adjoining the dynamics $\dot{\mathbf{x}} = \mathbf{f}$ to the cost through the costates $\boldsymbol\lambda$, and the terminal constraints $\boldsymbol\Psi = \mathbf{0}$ of Eq.~\eqref{eq:terminal} through the multipliers $\boldsymbol\nu$, and setting the first variation to zero gives, with the Hamiltonian $H = L + \boldsymbol\lambda^T\mathbf{f}$~\cite{BettsSurvey1998},
%
\begin{equation}
  \dot{\boldsymbol\lambda}^T = -H_{\mathbf{x}} \ , \quad
  H_{u} = 0 \ , \quad
  \boldsymbol\lambda^T(t_f) = \bar\Phi_{\mathbf{x}}\big|_{t_f} \ ,
  \label{eq:foncs}
\end{equation}
%
where $\bar\Phi = J + \boldsymbol\nu^T\boldsymbol\Psi$: a two-point boundary-value problem, with the state constrained at both ends and the costate at the final time.
%
Since $J$ depends only on the arc durations, $L = 0$; nothing depends on downrange, so $\lambda_s \equiv 0$, and for the drag-free second stage $H = \lambda_r\dot r + \lambda_v\dot v + \lambda_\gamma\dot\gamma$, with~\cite{Morgado2022_MultistagePrelimDesignTrajectoryOpt}
%
\begin{subequations}\label{eq:costates}
\begin{align}
  \dot\lambda_r &= \frac{v\cos\gamma}{r^2}\lambda_\gamma - \frac{2\mu}{r^3}\Bigl(\lambda_v\sin\gamma + \frac{\lambda_\gamma\cos\gamma}{v}\Bigr) , \\
  \dot\lambda_v &= -\lambda_r\sin\gamma - \lambda_\gamma\Bigl[\cos\gamma\Bigl(\frac{1}{r} + \frac{\mu}{r^2v^2}\Bigr) \nonumber\\
  &\qquad - \frac{F_T\sin\alpha}{m\,v^2}\Bigr] , \\
  \dot\lambda_\gamma &= -v\lambda_r\cos\gamma + \frac{\mu\lambda_v\cos\gamma}{r^2} \nonumber\\
  &\qquad + \lambda_\gamma\sin\gamma\Bigl(\frac{v}{r} - \frac{\mu}{r^2v}\Bigr) ,
\end{align}
\end{subequations}
%
where $F_T = 0$ on the coast.
%
These are homogeneous in $\boldsymbol\lambda$, so only its direction matters, and the initial costates can be sought in $[-1,1]$.
%
Minimizing $H$ with respect to $\alpha$ gives the control law
%
\begin{equation}
  \alpha = \operatorname{atan2}\!\left(-\lambda_\gamma/v,\ -\lambda_v\right) .
  \label{eq:pmp_control}
\end{equation}
%
By the Weierstrass--Erdmann corner conditions the costates are continuous across the arcs, and since the final time is free, the durations are closed by the conditions under which the burn time is stationary with respect to each of them,
"""

R3 = dict(
    id="R3", title="3. The indirect method, as in the thesis but shorter",
    ask="The indirect method should be described in more detail like in the thesis with less words.",
    items=[
        dict(
            id="I-1", done=("Implemented.", "Applied as approved; pushed as thesis e8e74f6."), where="§2.3 The Optimal Ascent Problem, the indirect-method paragraphs (ll. 109–129)",
            title="Follow the thesis's four steps, one or two sentences each, and show the costate equations",
            why=("The thesis builds the method in four steps (Chapter 3, §'The Indirect Approach'): the necessary conditions from the "
                 "augmented functional, the Hamiltonian and costate equations of the ascent, the control law, and the transversality "
                 "and corner conditions. The abstract now gives only the Hamiltonian, the control law and the stationarity "
                 "conditions, and states the costate equations as −∂H/∂x without writing them. "
                 "The draft keeps the same order in fewer words. It adds the conditions themselves (new Eq. foncs, with the Hamiltonian "
                 "and the endpoint function), the three costate equations from the thesis's Eq. (indirect_costates), each split over two lines "
                 "where it would not fit the column, why λ_s drops out, the [−1, 1] search interval that follows from homogeneity, "
                 "and the corner conditions behind costate continuity. "
                 "The control law, Eq. (stationarity) and the λ_m sentence are kept as they are. Cost: about 100 more words (103 to 203) and two "
                 "displays, roughly a third of a column. Left out on purpose: the augmented functional itself, the "
                 "implicit form of the control law and the Legendre–Clebsch condition. The thesis has them, and the abstract does not "
                 "need them to follow the method. The new labels eq:foncs and eq:costates are not cited elsewhere yet."),
            rec="Replace the paragraphs as shown. They draw only on BettsSurvey1998 and Morgado2022, which are already in the abstract's bibliography.",
            edits=[(EB, I1_OLD, I1_NEW)]),
    ])

EBIB = EA + "ExtendedAbstract_ref_db.bib"
J1_OLD = r"""The \qty{1900}{\kg} fairing is jettisoned as the vehicle climbs through \qty{65}{\km}, an altitude rather than a load threshold so that the jettison does not move with the variables being optimized.
"""
J1_NEW = r"""The \qty{1900}{\kg} fairing is jettisoned, and the atmosphere taken as left, as the vehicle climbs through \qty{65}{\km}~\cite{kluever2018space}.
%
The simulator can also end the atmosphere at a dynamic-pressure threshold of \qty{1000}{\pascal} or an aerothermal-flux threshold of \qty{1135}{\watt\per\m\squared}~\cite{Morgado2022_MultistagePrelimDesignTrajectoryOpt}; the altitude is preferred because it is the same for every trajectory, whereas a load- or heating-based threshold would move the jettison with the variables being optimized.
"""
J1_BIB_OLD = r"""new-fairing/},
  urldate      = {2026-10-12},
  note         = {Accessed: 2026-10-12}
}
"""
J1_BIB_NEW = J1_BIB_OLD + r"""
@book{kluever2018space,
  title     = {Space Flight Dynamics},
  author    = {Kluever, Craig A.},
  year      = {2018},
  publisher = {John Wiley \& Sons},
  address   = {Hoboken, NJ},
  edition   = {2nd},
  series    = {Aerospace Series},
  isbn      = {978-1-119-15782-3}
}
"""

R4 = dict(
    id="R4", title="4. Fairing jettison: the other two criteria, and the source of 65 km",
    ask=("Section 3.1, line 26: add that, despite choosing the 65 km threshold, the code has two more methods of determining the end "
         "of the atmosphere, which defines the fairing jettison (dynamic pressure and aerothermal flux). Also cite the reference for the 65 km threshold."),
    items=[
        dict(
            id="J-1", done=("Implemented.", "Applied as approved; pushed as thesis eb160f7."), where="§3.1 Vehicle and Mission, the fairing sentence (l. 26), and the bibliography",
            title="Name the dynamic-pressure and aerothermal-flux criteria, and cite Kluever for 65 km",
            why=("The thesis (Chapter 5, §'Fairing jettison') cites kluever2018space for the 65 km altitude and gives the two alternative "
                 "thresholds the code offers (FAIRING_JETTISON_MODE): 1000 Pa dynamic pressure and 1135 W/m² aerothermal flux, both from "
                 "Morgado 2022. The draft follows that paragraph in two sentences and keeps the abstract's existing reason for the altitude. "
                 "Morgado 2022 is already in the abstract's bibliography; Kluever is not, so its entry is copied from Thesis_Bibliography_DB.bib. "
                 "Cost: about 35 more words."),
            rec="Replace the sentence as shown and add the Kluever entry to ExtendedAbstract_ref_db.bib.",
            edits=[(EM, J1_OLD, J1_NEW), (EBIB, J1_BIB_OLD, J1_BIB_NEW)]),
    ])

K1_OLD = r"""\paragraph{Apogee check --} A grid search of \num{1000} points over $\gamma_p$.
"""
K1_NEW = r"""\paragraph{Apogee check --} A grid search of \num{1000} points over $\gamma_p \in [1.50,\,1.57]$~\unit{\radian}, the interval the swarms also search.
"""

R5 = dict(
    id="R5", title="5. The pitch-over interval of the apogee check",
    ask="Section 3.2, line 72: we should add the value interval of the γp in the apogee check. Or is it already defined in the extended abstract?",
    items=[
        dict(
            id="K-1", done=("Implemented.", "Applied as approved; pushed as thesis eb160f7."), where="§3.2 Optimization Architectures, the apogee-check paragraph (l. 72)",
            title="State the interval: γp ∈ [1.50, 1.57] rad, shared with the swarms",
            why=("It is not defined anywhere in the abstract: neither the grid nor the swarms' design vector, Eq. (x_coast), gives a range for γp. "
                 "The thesis gives it in Chapter 3, §'Brute-Force Grid Search' (γp ∈ [1.50, 1.57] rad), and the PSO bounds table there uses the same "
                 "interval for every swarm. The code agrees: solver.py takes the grid's bounds from PSO_COAST_LB/UB[3], and the PMP and segmented swarms "
                 "use the same values. Stating it once at its first use, with the remark that the swarms share it, covers Eq. (x_coast) too without a second "
                 "sentence. The draft keeps radians, as the thesis does; in degrees the interval is about 85.9° to 90.0°, if you prefer \ang."),
            rec="Replace the sentence as shown.",
            edits=[(EM, K1_OLD, K1_NEW)]),
    ])

L1_OLD = r"""The state equations carry the pseudo-forces; the costate equations are kept as published, omitting their derivatives, which amount to less than \qty{0.4}{\percent} of the terms retained.
"""
L1_NEW = r"""The state equations carry the pseudo-forces; the costate equations are kept as published.
"""

R6 = dict(
    id="R6", title="6. Drop the omitted-derivatives clause",
    ask=("Section 3.2, line 109: there is no need to say that we omit their derivatives if the impact is so tiny, because then the 0.4 % "
         "would have to be justified. Please just don't say that part."),
    items=[
        dict(
            id="L-1", done=("Implemented.", "Applied as approved; pushed as thesis eb160f7."), where="§3.2 Optimization Architectures, the indirect-optimal-control paragraph (l. 109)",
            title="End the sentence at \"kept as published\"",
            why=("The clause states a measured figure the abstract has no room to support. "
                 "\"Kept as published\" still says what is done, and §2.3's Eq. (costates) shows the published form, so the reader sees which terms are there. "
                 "Nothing else in the abstract cites the 0.4 %."),
            rec="Replace the sentence as shown.",
            edits=[(EM, L1_OLD, L1_NEW)]),
    ])

M1_OLD = r"""The components of the $\Delta V$ budget of Eq.~\eqref{eq:dv_budget} rank nothing; they account for the ranking.
"""
M1_NEW = r"""The cases are ranked by the propellant left alone; the losses and gain of the $\Delta V$ budget, Eq.~\eqref{eq:dv_budget}, are used only to explain that ranking, by showing where one case spends the propellant another keeps.
"""

R7 = dict(
    id="R7", title="7. What the ΔV-budget sentence means",
    ask="Section 3.5, line 187: explain what you mean.",
    items=[
        dict(
            id="M-1", rejected=True, done=("Rejected.", "Your decision on the page, 2026-10-23: you deleted the sentence instead, on Overleaf (9fbc8f7)."), where="§3.5 Results Matrix, the last sentence of the figure-of-merit paragraph (l. 187 at Overleaf)",
            title="Say plainly that the budget explains the ranking but does not decide it",
            why=("The sentence makes two points. First, the cases are ordered by one number only, the propellant left at insertion. "
                 "Second, the terms of Eq. (dv_budget) (gravity, drag, steering and pressure losses, and the rotation gain) are not a second "
                 "criterion: they are reported to explain why one case keeps more propellant than another. §4 uses them that way, e.g. the "
                 "gravity turn's shortfall is gravity loss, 1613 against 1484 m/s, partly offset by the steering loss it never pays. "
                 "\"Rank nothing; they account for the ranking\" is compressed from Chapter 5 (\"They do not rank anything; they account for "
                 "the ranking\"), and in the abstract it reads as a riddle. The draft says the same in plain words, at about 15 more words."),
            rec="Replace the sentence as shown.",
            edits=[(EM, M1_OLD, M1_NEW)]),
    ])

R8A_NOTE = ("Every Chapter 6 figure is drawn 15.5 cm wide, so at the 7.8 cm column its text would print at about 5 pt. "
           "Each figure I recommend therefore gets a column-width abstract copy drawn by Plots/results_figures/extended_abstract.py "
           "(make_all --abstract), from the same archives, as ea_reference_profile.png and ea_segmented.png were, with every label at 10 pt. "
           "Approve the ones you want, and I will draw each copy and its LaTeX here for review before anything goes into the abstract.")

R8 = dict(
    id="R8", title="8. More figures for §4 Results and Discussion",
    ask="About chapter 4 - Results and Discussion: I think we should add more figures to show results. Which ones do you think we should add from the thesis?",
    items=[
        dict(
            id="N-1", rejected=True, done=("Rejected.", "Your decision on the page, 2026-10-23."), where="§4.5 Comparison of All Cases, after its first paragraph (thesis fig:arc_structure)",
            title="Add the arc structure of every case",
            why=("This is the figure that carries §4's main finding. The text sorts the cases into three groups by how they divide the "
                 "second stage: a long coast of 1663–2721 s for the apogee check, the gravity turn and the segmented cases; "
                 "short coasts of at most 780 s for the open-loop laws; and no coast at all for PEG. Table 1 gives those numbers in "
                 "separate columns, but the figure shows the three groups at a glance, and it also explains §4.3 and §4.4 (PEG never coasting, and Apollo cutting "
                 "its first burn after 26 s). It is tall, with 17 rows, so the column copy keeps one row per case "
                 "and moves the legend under the axis; about half a column. " + R8A_NOTE),
            body=fig("fig/results_arc_structure.png", 420, "Thesis fig:arc_structure as it is (Chapter 6)."),
            rec="Add it: a column-width copy in §4.5, cited from the paragraph on the three groups."),
        dict(
            id="N-2", done=("Superseded.", "Replaced by P-2 in request 9, which adds the no-atmosphere flight."), where="§4.3 Powered Explicit Guidance, before Figure fig:segmented (thesis fig:peg_architectures)",
            title="Add PEG against the reference: altitude and angle of attack",
            why=("§4.3 spends four sentences on why PEG falls 6.8 t short: it climbs straight to the orbit with no coast, and pitches the "
                 "vehicle down through the burn, to α ≈ −38°. The abstract shows only the fix (Figure fig:segmented), never the failure. "
                 "This figure shows both: panel (a) the climb against the reference's low burn and long coast, and panel (b) the "
                 "pitch-down. Put next to fig:segmented, the two read as before and after. The column copy stacks (a) over (b), as "
                 "ea_segmented.png does; about half a column. " + R8A_NOTE),
            body=fig("fig/results_peg_architectures.png", 560, "Thesis fig:peg_architectures as it is (Chapter 6)."),
            rec="Add it: a column-width copy in §4.3, cited from the sentence on the coast of 0.01 s and the pitch-down."),
        dict(
            id="N-3", rejected=True, done=("Rejected.", "Your decision on the page, 2026-10-23."), where="§4.5 Comparison of All Cases, the gravity-loss sentence (thesis fig:loss_budget)",
            title="Optional: the ΔV budget of the principal cases",
            optional=True,
            why=("§4.5 says the groups separate on gravity loss, with the explicit laws adding steering loss, and that these two losses "
                 "account for almost every shortfall. This figure shows that for five cases: the gravity bar sets each total, and PEG's "
                 "steering bar is the large orange block. It is weaker than N-1 and N-2, because Table 1 already lists the gravity and "
                 "steering losses of every case, so it repeats numbers the reader has; add it only if there is room. About a third of a "
                 "column. " + R8A_NOTE),
            body=fig("fig/results_loss_budget.png", 520, "Thesis fig:loss_budget as it is (Chapter 6)."),
            rec="Optional. Add it only if the abstract has room after N-1 and N-2."),
        dict(
            id="N-4", rejected=True, done=("Rejected.", "Your decision on the page, 2026-10-23."), where="§4.5 Comparison of All Cases (thesis fig:law_ranking)",
            title="Not recommended: the propellant ranking bar chart",
            optional=True,
            why=("The figure people may expect first, but in the abstract it would draw the first column of Table 1 again: the same "
                 "17 numbers, already sorted by environment. N-1 shows what the table cannot. Left out of the recommendation: the "
                 "three reference profiles (the abstract has the atmospheric one), the gravity-turn rotation and engine figures (§4.2 "
                 "states each result in one number), and accuracy against propellant (every case but one inserts within 0.3 km)."),
            body=fig("fig/results_law_ranking.png", 380, "Thesis fig:law_ranking as it is (Chapter 6)."),
            rec="Do not add it; Table 1 already gives these numbers."),
    ])

R9_NOTE = ("Every Chapter 6 figure is drawn 15.5 cm wide, so at the 7.8 cm column its text would print at about 5 pt. "
           "Each figure approved here gets a column-width abstract copy drawn by Plots/results_figures/extended_abstract.py "
           "(make_all --abstract), from the same archives, as ea_reference_profile.png and ea_segmented.png were, with every label at 10 pt. "
           "I will draw each copy and its LaTeX on this page for review before anything goes into the abstract.")

R9_MAP = """
<table class="lt"><thead><tr><th>Thesis study (Chapter 6)</th><th>In the abstract's text</th><th>Figure in the abstract</th></tr></thead><tbody>
<tr><td>§6.1 Optimal reference: three environments, five seeds, refinement, coast bound, tangent fit</td><td>§4.1, all of it</td><td>Yes: fig:reference (atmospheric)</td></tr>
<tr><td>§6.2.1 Gravity turn: coast parameter vs apogee check</td><td>§4.2</td><td class="chg">None: P-1 (a)</td></tr>
<tr><td>§6.2.2 Gravity turn: Earth rotation</td><td>§4.2, the propellant only (see P-3)</td><td class="chg">None: P-1 (b)</td></tr>
<tr><td>§6.2.3 Gravity turn: Stage-1 engine model</td><td>§4.2</td><td class="chg">None: P-1 (c)</td></tr>
<tr><td>§6.3 PEG: coast parameter vs direct insertion</td><td>§4.3</td><td class="chg">None: P-2</td></tr>
<tr><td>§6.3.1 PEG: atmosphere</td><td>§4.3</td><td class="chg">None: P-2</td></tr>
<tr><td>§6.4 Segmented guidance: waypoint, fixed vs optimized hand-off</td><td>§4.3</td><td>Yes: fig:segmented</td></tr>
<tr><td>§6.6 Comparison of all cases, loss budget, cost of the architectures</td><td>§4.5</td><td>Table 1 only: you rejected the arc structure, ΔV budget and ranking figures (N-1, N-3, N-4)</td></tr>
<tr><td>§6.7 Validation against Falcon 9 flights</td><td>§4.6</td><td>Text only; the thesis has tables, no figure</td></tr>
<tr class="was"><td>§6.5 Remaining laws (excluded, as you asked)</td><td>§4.4</td><td>—</td></tr>
</tbody></table>"""

R9 = dict(
    id="R9", title="9. One figure for each comparison study in §4",
    ask=("Do you think it is possible to add at least one plot for each comparison study made, not including the other "
         "guidance laws cases. Is every comparison study made in the thesis present in the extended abstract?"),
    items=[
        dict(
            id="P-0", done=("Reviewed.", "Approved 2026-10-24; nothing to apply. Its figures went in through P-1 and P-2."), where="Coverage check, Chapter 6 against §4", keep=True,
            title="Every comparison study is in the abstract; only two have a figure",
            why=("Each one-factor study of Chapter 6 is reported in §4, in the same order. What is missing are figures: the abstract has two "
                 "result figures (the reference and segmented guidance), so five studies are text and Table 1 only. One plot per study is "
                 "possible in three figures, by merging the panels of studies that share a law: one for the three gravity-turn factors (P-1) "
                 "and one for both PEG factors (P-2). Validation has no thesis figure, "
                 "only tables, and I would keep it as text. The comparison of all cases mixes the laws you excluded and stays as Table 1, since you rejected its figures. Together the two figures add about one and a quarter columns; I cannot count pages "
                 "here, so please check the page limit in Overleaf. One finding is missing from the text rather than the figures: see P-3."),
            body=R9_MAP,
            rec="Nothing to apply; this is the answer to your question. P-1 and P-2 are the figures."),
        dict(
            id="P-1", done=("Implemented with your edits.", "Round 2 (your edit, 2026-10-24): panel (c) added, the pseudo-forces of thesis fig:gt_rotation (b); caption and a citation in §4.2; pushed as thesis bf68619, code 5ca7580. Round 1: two panels, architecture and rotation; the engine panel left out; pushed as thesis eb160f7 and 638c14a, code b816c38 and c93f188."), where="§4.2 Gravity Turn and the Modeling Factors (thesis fig:gt_architecture, fig:gt_rotation (a), fig:gt_engine (a))",
            title="Gravity turn: one figure, one panel per factor",
            why=("The three gravity-turn studies each have their own thesis figure, three figures in all. The column copy takes one panel from each: "
                 "(a) altitude under the coast-parameter search and the apogee check, with each coast shaded; (b) altitude with and without "
                 "the rotation; (c) first-stage thrust under the pressure-dependent and sea-level engine models, with each cut-off marked. "
                 "Panels stacked, about two-thirds of a column. Left out: the pseudo-force panel of fig:gt_rotation and the specific-impulse and "
                 "mass-flow panels of fig:gt_engine, which the abstract's text does not discuss. " + R9_NOTE),
            body=(fig("fig/ea_gravity_turn.png", 420, "Now in the abstract: fig:gt_factors, three panels (round 2).")
                  + fig("fig/results_gt_architecture.png", 520, "Thesis fig:gt_architecture: source of panel (a).")
                  + fig("fig/results_gt_rotation.png", 520, "Thesis fig:gt_rotation: panel (a) becomes panel (b).")
                  + fig("fig/results_gt_engine.png", 520, "Thesis fig:gt_engine: panel (a) becomes panel (c).")),
            rec="Add it: a three-panel column-width figure in §4.2, each panel cited from its sentence."),
        dict(
            id="P-2", superseded=True, done=("Implemented, three rounds.", "Round 3 (your edit, 2026-10-24): the angle-of-attack panel removed; fig:peg is altitude only; pushed as thesis 7a77af9, code 3b28259. Round 1: fig:peg in the abstract, four curves. Round 2 (your edit, 2026-10-24): thesis fig:peg_atmosphere panel (c) shows dynamic pressure alone, with the flown Intelsat 35e profile (throttled 48-67 s) dotted; Chapter 6 text and caption updated. Pushed as thesis eb160f7 and 638c14a, code b816c38 and c93f188."), where="§4.3 Powered Explicit Guidance, before fig:segmented (thesis fig:peg_architectures and fig:peg_atmosphere)",
            title="PEG: architecture and atmosphere in one figure",
            why=("§4.3 explains why PEG falls 6.8 t short: it climbs straight to the orbit with no coast and pitches the vehicle down through the "
                 "burn, from +14° to below −35°. The abstract shows only the fix (fig:segmented), never the failure. The column copy puts both PEG studies "
                 "on fig:peg_architectures' two panels: (a) altitude of the reference, PEG under the coast-parameter search, PEG by direct "
                 "insertion and PEG without the atmosphere; (b) their angle of attack. Next to fig:segmented, the two read as before and after. "
                 "The no-atmosphere curve replaces fig:peg_atmosphere, whose loss and dynamic-pressure panels the abstract does not discuss; if "
                 "four curves crowd the panels, I will show you the copy with and without it. About half a column. " + R9_NOTE),
            body=(fig("fig/ea_peg.png", 420, "Now in the abstract: fig:peg, altitude only (round 3).")
                  + fig("fig/results_peg_architectures.png", 560, "Thesis fig:peg_architectures: the base of the copy.")
                  + fig("fig/results_peg_atmosphere.png", 520, "Thesis fig:peg_atmosphere, round 2: panel (c) is dynamic pressure, with the flown, throttled Intelsat 35e dotted.")),
            rec="Add it: a two-panel column-width figure in §4.3, before fig:segmented."),
        dict(
            id="P-3", done=("Implemented.", "Applied as approved: two sentences after the non-rotating result; pushed as thesis eb160f7, code b816c38."), where="§4.2, after the sentence on the non-rotating gravity turn",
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
            id="Q-1", superseded=True, done=("Implemented.", "Applied as approved; pushed as thesis eb160f7, code b816c38. Its caption and citation were later replaced by T-1."), where="§4.1 The Optimal Reference: fig:reference (ea_reference_profile.png), its caption, and the tangent-law sentence",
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

R1_TXT_OLD = r"""on an ellipse whose lowest point lies \qty{4.4}{\km} above the surface, keeping \qty{0.68}{\tonne} more."""
R1_TXT_NEW = r"""on an ellipse whose lowest point lies \qty{4.4}{\km} above the surface, keeping \qty{0.68}{\tonne} more (Figure~\ref{fig:coast_bound})."""
R1_FIG_OLD = r"""Keeping it also measures every law against the reference under one limit.
"""
R1_FIG_NEW = r"""Keeping it also measures every law against the reference under one limit.

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_vacuum_coast_bound.png}
  \caption{The drag-free reference at the \qty{2000}{\s} and \qty{3500}{\s} coast bounds.}
  \label{fig:coast_bound}
\end{figure}
"""
R1_RM_OLD = """  Figures/ea_segmented.png                    make_all --abstract (Plots/results_figures/extended_abstract.py)
"""
R1_RM_NEW = R1_RM_OLD + """  Figures/ea_vacuum_coast_bound.png           make_all --abstract (Plots/results_figures/extended_abstract.py)
"""

R11 = dict(
    id="R11", title="11. §4.1: show the coast-bound figure",
    ask="Section 4.1, line 65: we should show the corresponding plot present in the thesis to show what is being talked about here.",
    items=[
        dict(
            id="S-1", superseded=True, done=("Implemented.", "Applied as approved; pushed as thesis eb160f7, code b816c38."), where="§4.1 The Optimal Reference, the coast-bound paragraph (l. 65), and the README",
            title="Add a column-width copy of thesis fig:vacuum_coast_bound",
            why=("Line 65 describes the thesis's fig:vacuum_coast_bound: the drag-free reference at the 2000 s bound, and at 3500 s, where it "
                 "stages low and coasts from a lowest point 4.4 km above the surface. The thesis figure is 16 cm wide, so the draft is a "
                 "one-column copy drawn from the same archives (pmp_vacuum and pmp_vacuum_c3500 in the Chapter 6 set): the legend moves under "
                 "the axes, the downrange is in thousands of km, and the lowest-point label sits between the two curves. Every label is 10 pt. "
                 "About a third of a column. The sentence cites it, and it is placed at the end of the paragraph, before §4.2. "
                 "Code: on approval it becomes ea_vacuum_coast_bound() in Plots/results_figures/extended_abstract.py, drawn by make_all "
                 "--abstract like the other abstract figures; the thesis figure is not touched."),
            body=(fig("fig/draft_ea_vacuum_coast_bound.png", 420, "Draft: the abstract's copy, at column width.")
                  + fig("fig/results_vacuum_coast_bound.png", 600, "Thesis fig:vacuum_coast_bound, for comparison.")),
            rec="Add the figure, its citation and the README line as shown.",
            edits=[(ER, R1_TXT_OLD, R1_TXT_NEW), (ER, R1_FIG_OLD, R1_FIG_NEW), (README, R1_RM_OLD, R1_RM_NEW)]),
    ])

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
            id="T-1", superseded=True, done=("Implemented.", "Applied as approved: two-panel fig:reference with the two-column legend, caption and the (a)/(b) citations; pushed as thesis 9eafe6c, code c61dc3c."), where="§4.1 The Optimal Reference: fig:reference (ea_reference_profile.png), its caption and two citations",
            title="Panel (a) the profile, panel (b) the steering of the first burn",
            why=("Panel (a) drops the pitch axis and the fitted line and keeps altitude, flight-path angle, thrust acceleration and dynamic "
                 "pressure (Mach stays out, as in Q-1). Panel (b) is new: the reference's angle of attack α and pitch θ over the first "
                 "second-stage burn, the arc the law is fitted to, with the least-squares linear tangent law dashed over the pitch (RMS 0.325°, "
                 "so the 0.32° stands). It is drawn over that burn only: before it the pitch equals γ with α = 0, which panel (a) already shows, "
                 "and the 3.9 s final burn would add nothing at this scale. α and θ get colours that no quantity of panel (a) uses. "
                 "One legend in two columns runs under both panels, so every label stays at 10 pt and the figure stays 3.07 in wide. Cost: the figure grows from 3.8 to 5.0 in, "
                 "about 1.2 in more of the column. "
                 "Text: the caption names both panels, and the two citations in §4.1 point to (a) and (b). "
                 "Code: ea_reference_profile in Plots/results_figures/extended_abstract.py is replaced by the two-panel version drawn here."),
            body=(fig("fig/draft_t1_reference_profile.png", 420, "Draft: (a) profile, (b) steering of the first second-stage burn.")
                  + fig("fig/ea_reference_profile.png", 420, "Now in the abstract (Q-1).")),
            rec="Apply the figure, the caption and the two citations as shown.",
            edits=[(ER, T1_A_OLD, T1_A_NEW), (ER, T1_B_OLD, T1_B_NEW), (ER, T1_C_OLD, T1_C_NEW)]),
    ])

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
            id="U-1", superseded=True, done=("Implemented.", "Applied as approved: fig:peg in three panels, caption, the (a)/(b)/(c) citations, the new sentence and the bib entry; pushed as thesis 5247c0b, code 9274146."), where="§4.3 Explicit Guidance: fig:peg (ea_peg.png), its caption, two citations, one new sentence and one bib entry",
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

V1_OLD = r"""Without the rotation the gravity turn keeps \qty{3.36}{\tonne} less, close to the reference's \qty{3.30}{\tonne}, so its shortfall barely moves (Figure~\ref{fig:gt_factors}b)."""
V1_NEW = r"""Without the rotation the vehicle loses the \qty{441}{\m\per\s} launch-site credit, and every flight must supply it from its propellant: the gravity turn keeps \qty{3.36}{\tonne} less and the reference \qty{3.30}{\tonne} less (Figure~\ref{fig:gt_factors}b).
%
The two costs differ by only \qty{55}{\kg}, so the gravity turn's shortfall to the reference grows from \qty{0.58}{} to \qty{0.63}{\tonne}: the lost credit is paid almost equally by both, not worse by a law whose steering is fixed by its kick.
%
What separates them is gravity loss, which grows by \qty{34}{\m\per\s} for the gravity turn and by \qty{9}{\m\per\s} for the reference."""

R14 = dict(
    id="R14", title="14. §4.2: the rotation result explained",
    ask=("Section 4.2, line 92: it should be explained in a more comprehensive way, especially the sentence "
         "“close to the reference’s 3.30 t, so its shortfall barely moves”."),
    items=[
        dict(
            id="V-1", superseded=True, done=("Implemented.", "Applied as approved: line 92 replaced by the three sentences; pushed as thesis a99f3a8."), where="§4.2 Gravity Turn and the Modeling Factors, line 92 (ExtendedAbstract_resul.tex)",
            title="Say what is lost, that both flights pay it, and what the shortfall becomes",
            why=("The sentence compares two drops without saying what they are or what “shortfall” means here. "
                 "The rewrite names the cause (the 441 m/s launch-site credit, already given in §4.1), states both drops as costs of that one cause, "
                 "and gives the shortfall to the reference before and after: 0.58 t with rotation, 0.63 t without, so it moves by 55 kg. "
                 "The last sentence says where the 55 kg comes from: gravity loss rises 34 m/s for the gravity turn against 9 m/s for the reference. "
                 "Values from the Chapter 6 set (results_matrix.csv): gt_baseline 22 069.8 kg, gt_norot 18 711.4 kg, pmp_baseline 22 649.0 kg, pmp_norot 19 345.3 kg; "
                 "gravity loss 1 613.3 → 1 647.4 m/s and 1 483.7 → 1 492.3 m/s. "
                 "Cost: about two lines of the column."),
            rec="Replace the sentence with the three shown.",
            edits=[(ER, V1_OLD, V1_NEW)]),
    ])

W1_OLD = r"""does no work, and the centrifugal work is \qty{5}{\m\per\s} (Figure~\ref{fig:gt_factors}c)."""
W1_NEW = r"""does no work, and the centrifugal acceleration, integrated along the velocity, adds \qty{5}{\m\per\s} to the speed (Figure~\ref{fig:gt_factors}c)."""

R15 = dict(
    id="R15", title="15. §4.2: the unit of the centrifugal term",
    ask="Section 4.2, line 94: why is the centrifugal unit in m/s?",
    items=[
        dict(
            id="W-1", done=("Implemented with your edit.", "Line 94 now gives the centrifugal acceleration, about 0.03 m/s², in place of the 5 m/s; pushed as thesis a99f3a8."), superseded=True, where="§4.2 Gravity Turn and the Modeling Factors, line 94 (ExtendedAbstract_resul.tex)",
            title="It is a speed gain, not a work: say so",
            why=("The 5 m/s is a term of the velocity budget, the same budget that gives the gravity, drag and steering losses in m/s. "
                 "It is the centrifugal acceleration's component along the velocity, integrated over the flight: \u222b a_cf\u00b7v/|v| dt. "
                 "It is the gravity turn's budget residual: achieved 7 612.7 m/s against ideal 8 881.5 \u2212 losses 1 714.7 + launch-site gain 440.8 = 7 607.6 m/s, "
                 "so 5.1 m/s. Calling it \u201cwork\u201d is the problem: work per unit mass would be in J/kg, which is m\u00b2/s\u00b2. "
                 "The Coriolis half of the sentence is right as it stands, since that acceleration is perpendicular to the velocity and adds no speed. "
                 "The rewrite names the quantity and keeps the number. Cost: none, the line length barely changes."),
            rec="Replace \u201cthe centrifugal work is 5 m/s\u201d as shown.",
            edits=[(ER, W1_OLD, W1_NEW)]),
    ])

X1_OLD = r"""Aimed instead at the reference's coast-start waypoint, the same law recovers $6.0$ of the \qty{6.8}{\tonne} (Figure~\ref{fig:segmented}, Table~\ref{tab:all})."""
X1_NEW = r"""The rest of this section concerns the segmented mode, which gives the first burn an intermediate target (Figure~\ref{fig:arc_structures}).
%
In it the gravity turn flies the ascent up to a hand-off altitude, and PEG flies the remainder: its first burn is aimed at the reference's coast-start waypoint instead of the orbit, and both of its burns end on its own time-to-go, while the swarm chooses the hand-off altitude, the kick and the coast.
%
Aimed at the waypoint, PEG recovers $6.0$ of the \qty{6.8}{\tonne} (Figure~\ref{fig:segmented}, Table~\ref{tab:all})."""

R16 = dict(
    id="R16", title="16. §4.3: say that the discussion turns to the segmented case",
    ask="Section 4.3, line 141: there should be a clear explanation that the following discussion is about the segmented case.",
    items=[
        dict(
            id="X-1", done=("Implemented.", "Applied as approved: line 141 replaced by the three sentences; pushed as thesis a99f3a8."), where="§4.3 Powered Explicit Guidance and the Coast-Start Waypoint, line 141 (ExtendedAbstract_resul.tex)",
            title="Open the paragraph by naming the segmented mode and what it changes",
            why=("Line 141 moves from PEG under the coast-parameter architecture to the segmented case with only \u201cAimed instead at\u2026\u201d, "
                 "and \u201cthe same law\u201d hides that PEG is now the second law of a schedule. "
                 "The rewrite opens with one sentence that says the rest of §4.3 is the segmented mode, pointing to its arc structure in fig:arc_structures of the implementation section. "
                 "A second sentence says what the mode is in this case: the gravity turn up to the hand-off altitude, then PEG; "
                 "PEG's first burn aimed at the coast-start waypoint rather than the orbit; both burns ended on PEG's own time-to-go; "
                 "the swarm choosing the hand-off altitude, the kick and the coast. "
                 "This matches the matrix cases (SEGMENTED_LAW_TERMINATED_ARCS on, decision vector [\u0394t_c, \u03b3_p] plus the hand-off altitude) and the two \u201cSegmented\u201d rows of Table 1. "
                 "The result sentence then names PEG instead of \u201cthe same law\u201d. The hand-off sentence further down (line 149) reads correctly after this and is unchanged. "
                 "Cost: about three lines of the column."),
            rec="Replace line 141 with the three sentences shown.",
            edits=[(ER, X1_OLD, X1_NEW)]),
    ])

Y1_OLD = r"""The open-loop laws might have been expected to rank higher, since their family contains the optimal steering, and the bilinear form"""
Y1_NEW = r"""The open-loop laws might have been expected to rank higher, since without aerodynamic forces and with constant gravity their family contains the optimal steering (Section~\ref{ssec:guidance})~\cite{Ulrich}, and the bilinear form"""

R17 = dict(
    id="R17", title="17. §4.4: is the optimal-steering claim set up earlier, and cited?",
    ask="Section 4.4, line 159: has this been said in the introduction or background of the extended abstract? And does it have the needed citations?",
    items=[
        dict(
            id="Y-1", done=("Implemented.", "Applied as approved: line 159 gains the conditions, the pointer to ssec:guidance and the Ulrich citation; pushed as thesis a99f3a8."), where="§4.4 The Remaining Laws, line 159 (ExtendedAbstract_resul.tex)",
            title="Yes in the background, cited there; line 159 neither points back nor states the conditions",
            why=("The background says it: §2 Guidance Laws (ssec:guidance), paragraph \u201cOpen-loop programs\u201d (backg line 208): "
                 "\u201cNeglecting aerodynamic forces and assuming constant gravity, the propellant-optimal thrust direction takes the bilinear tangent form, "
                 "which reduces to the linear tangent law \u2026 when the terminal downrange is free~\cite{Ulrich}.\u201d "
                 "That sentence also supports \u201cthe wider family\u201d: the linear form is a special case of the bilinear one. "
                 "The introduction does not say it. It names the linear tangent law only as the steering of PEG and the IGM. "
                 "Line 159 has no citation and no pointer back, and it drops the conditions. Without them, \u201ccontains the optimal steering\u201d reads as true for this flight, "
                 "which has drag and inverse-square gravity. The conditions are also half of why the laws can lose. "
                 "The rewrite adds the conditions, a pointer to the background section, and the background's own citation. "
                 "The citation is the one the background already uses (Walter, Astronautics, 2019); I have not rechecked it against the book. "
                 "Cost: about one line."),
            rec="Add the conditions, the section reference and the citation as shown.",
            edits=[(ER, Y1_OLD, Y1_NEW)]),
    ])

Z1_OLD = "The cases fall into three groups by their shortfall against the reference (Table~\\ref{tab:all}).\n%\nThe apogee check, the gravity turn and the two segmented cases finish \\qtyrange{0.33}{0.83}{\\tonne} short; they stage at \\qtyrange{61}{71}{\\km} and coast for \\qtyrange{1663}{2721}{\\s}.\n%\nThree open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, staging at \\qtyrange{86}{96}{\\km} and coasting for at most \\qty{780}{\\s}.\n%\nThe exponential law and the explicit laws aimed at the orbit finish \\qtyrange{5.15}{6.79}{\\tonne} short and stage at \\qtyrange{96}{108}{\\km}.\n%\nThe groups separate on gravity loss: \\qtyrange{1496}{1613}{\\m\\per\\s} for the first, against \\qty{1484}{\\m\\per\\s} for the reference, \\qtyrange{1909}{1949}{\\m\\per\\s} for the second and \\qtyrange{2026}{2302}{\\m\\per\\s} for the third, whose explicit laws add \\qtyrange{136}{545}{\\m\\per\\s} of steering loss (Table~\\ref{tab:all}).\n%\nAt insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, so these two losses account for almost every shortfall.\n%\nEvery case inserts within \\qty{0.3}{\\km} of the circular orbit except direct insertion, whose miss changes no position in the ranking.\n\nThe search limits the ranking as much as the laws do.\n%\nThe swarm settles on an arc structure without always finding the best one: the references' swarm points stop up to \\qty{2.56}{\\tonne} short of their extremals, and the gravity turn's gains \\qty{1.06}{\\tonne} when refined.\n%\nEvery swarm result other than the references comes from a single run at a fixed seed, so it carries an uncertainty of the order of a tonne, and differences within a group are left unresolved."
Z1_NEW = "The cases fall into three groups by their shortfall against the reference, and the groups follow the arc structure (Table~\\ref{tab:all}).\n%\nThe apogee check, the gravity turn and the two segmented cases finish \\qtyrange{0.33}{0.83}{\\tonne} short; they stage at \\qtyrange{61}{71}{\\km} and coast for \\qtyrange{1663}{2721}{\\s}, the structure of the reference: a low first burn onto an ellipse whose apoapsis is the target altitude, and a short burn there, the scheme recommended for orbits above about \\qty{400}{\\km}~\\cite{Edberg}.\n%\nThree open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, staging at \\qtyrange{86}{96}{\\km} and coasting for at most \\qty{780}{\\s}, after climbing under thrust to \\qtyrange{312}{365}{\\km} (Section~\\ref{ssec:res_other}).\n%\nThe exponential law and the explicit laws aimed at the orbit finish \\qtyrange{5.15}{6.79}{\\tonne} short and stage at \\qtyrange{96}{108}{\\km}.\n%\nThe explicit laws plan a single burn to the orbit and cannot use the coast (Section~\\ref{ssec:res_peg}); the exponential law starts its pitch program at a constant of its own rather than at the flight-path angle, and its swarm chose a pitch of \\ang{1} on a \\ang{41} climb, a step in the angle of attack to \\ang{-40} that costs \\qty{211}{\\m\\per\\s} of steering loss.\n%\nThe groups separate on gravity loss: \\qtyrange{1496}{1613}{\\m\\per\\s} for the first, against \\qty{1484}{\\m\\per\\s} for the reference, \\qtyrange{1909}{1949}{\\m\\per\\s} for the second and \\qtyrange{2026}{2302}{\\m\\per\\s} for the third, whose explicit laws add \\qtyrange{136}{545}{\\m\\per\\s} of steering loss (Table~\\ref{tab:all}).\n%\nGravity loss is the component of gravity along the velocity, which vanishes only in horizontal flight~\\cite{Edberg}, so a vehicle that stages higher and keeps climbing under thrust pays it for longer.\n%\nAt insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, the final mass over the effective exhaust velocity in the rocket equation~\\cite{Edberg}: \\qtyrange{19.8}{26.5}{\\tonne} at insertion over the second stage's \\qty{3.41}{\\km\\per\\s}.\n%\nThese two losses therefore account for almost every shortfall.\n%\nEvery case inserts within \\qty{0.3}{\\km} of the circular orbit except direct insertion, which ends its burn on the law's own time-to-go rather than on the target state; its miss changes no position in the ranking.\n\nThe search limits the ranking as much as the laws do.\n%\nA particle swarm has no guarantee of converging even to a local optimum and can stagnate at the best point it has found~\\cite{vandenbergh2010convergence}: the references' swarm points stop up to \\qty{2.56}{\\tonne} short of their extremals, and the gravity turn's gains \\qty{1.06}{\\tonne} when refined.\n%\nThe long-coast structure is the hardest to find, since a small error at the start of the coast moves the apoapsis by kilometers (Section~\\ref{ssec:res_peg}), so only a narrow region of the design space meets the terminal constraints; the open-loop laws, whose family contains the drag-free optimal steering, settle on shorter coasts.\n%\nThe swarm is stochastic~\\cite{kennedy1995particle}, and every swarm result other than the references comes from a single run at a fixed seed; across five seeds the references' swarm points spread over up to \\qty{0.93}{\\tonne}, so a swarm result carries an uncertainty of the order of a tonne, and differences within a group are left unresolved."
R18 = {'id': 'R18', 'title': '18. §4.5: explain why the results are as they are', 'ask': "Section 4.5 should explain why the results are as they are. Use the thesis's explanations; if there are none, or if you find any others, flag them so we can add them to the thesis. Cite every assumption.", 'items': [{'id': 'Z-1', 'done': ('Implemented with your edit.', 'Your version as typed, the group names included; its copy of the cost sentence left out, since AA-1 moved it into tab:cost. Pushed as thesis 7e3a1bf.'), 'superseded': True, 'where': '§4.5 Comparison of All Cases, both paragraphs (ExtendedAbstract_resul.tex)', 'title': 'Each result with its cause, and a citation for each assumption', 'why': "Every number is unchanged. Each one now carries its cause, taken from the thesis where the thesis gives one. From the thesis, with its citations: the first group flies the reference's structure (low burn, long coast, short burn at apoapsis), which Edberg recommends above about 400 km (thesis §6.1 Discussion, Edberg); the open-loop laws climb under thrust to 312–365 km (§6.5 Discussion); the explicit laws plan one burn to the orbit and cannot use the coast (§6.3–6.4, already in abstract §4.3); gravity loss vanishes only in horizontal flight (thesis §2.4, Edberg); the swarm has no convergence guarantee and can stagnate (thesis §3, vandenbergh2010convergence); the long-coast extremal is hard to find because a small coast-start error moves the apoapsis by kilometers (§6.6 Discussion, abstract §4.3); the seed spread of 0.93 t (§6.6 Discussion); a grid search varies one parameter (§6.6 Cost). New here, flagged in Z-2 for the thesis: the kg-per-m/s figure from the rocket equation (F1), the reason for the exponential law's step (F2), and the link from staging height to gravity loss (F3). Every citation is already in the abstract's bib: Edberg, vandenbergh2010convergence and kennedy1995particle; the last supports only “the swarm is stochastic”. Direct insertion now says why it misses: it ends on its own time-to-go. Its cost sentence is dropped, now in AA-1's table. Cost: about seven lines of the column.", 'rec': "Replace §4.5's two paragraphs with the text shown.", 'edits': [(ER, "The cases fall into three groups by their shortfall against the reference (Table~\\ref{tab:all}).\n%\nThe apogee check, the gravity turn and the two segmented cases finish \\qtyrange{0.33}{0.83}{\\tonne} short; they stage at \\qtyrange{61}{71}{\\km} and coast for \\qtyrange{1663}{2721}{\\s}.\n%\nThree open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, staging at \\qtyrange{86}{96}{\\km} and coasting for at most \\qty{780}{\\s}.\n%\nThe exponential law and the explicit laws aimed at the orbit finish \\qtyrange{5.15}{6.79}{\\tonne} short and stage at \\qtyrange{96}{108}{\\km}.\n%\nThe groups separate on gravity loss: \\qtyrange{1496}{1613}{\\m\\per\\s} for the first, against \\qty{1484}{\\m\\per\\s} for the reference, \\qtyrange{1909}{1949}{\\m\\per\\s} for the second and \\qtyrange{2026}{2302}{\\m\\per\\s} for the third, whose explicit laws add \\qtyrange{136}{545}{\\m\\per\\s} of steering loss (Table~\\ref{tab:all}).\n%\nAt insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, so these two losses account for almost every shortfall.\n%\nEvery case inserts within \\qty{0.3}{\\km} of the circular orbit except direct insertion, whose miss changes no position in the ranking.\n\nThe search limits the ranking as much as the laws do.\n%\nThe swarm settles on an arc structure without always finding the best one: the references' swarm points stop up to \\qty{2.56}{\\tonne} short of their extremals, and the gravity turn's gains \\qty{1.06}{\\tonne} when refined.\n%\nEvery swarm result other than the references comes from a single run at a fixed seed, so it carries an uncertainty of the order of a tonne, and differences within a group are left unresolved.", "The cases fall into three groups by their shortfall against the reference, and the groups follow the arc structure (Table~\\ref{tab:all}).\n%\nThe apogee check, the gravity turn and the two segmented cases finish \\qtyrange{0.33}{0.83}{\\tonne} short; they stage at \\qtyrange{61}{71}{\\km} and coast for \\qtyrange{1663}{2721}{\\s}, the structure of the reference: a low first burn onto an ellipse whose apoapsis is the target altitude, and a short burn there, the scheme recommended for orbits above about \\qty{400}{\\km}~\\cite{Edberg}.\n%\nThree open-loop laws finish \\qtyrange{2.74}{3.29}{\\tonne} short, staging at \\qtyrange{86}{96}{\\km} and coasting for at most \\qty{780}{\\s}, after climbing under thrust to \\qtyrange{312}{365}{\\km} (Section~\\ref{ssec:res_other}).\n%\nThe exponential law and the explicit laws aimed at the orbit finish \\qtyrange{5.15}{6.79}{\\tonne} short and stage at \\qtyrange{96}{108}{\\km}.\n%\nThe explicit laws plan a single burn to the orbit and cannot use the coast (Section~\\ref{ssec:res_peg}); the exponential law starts its pitch program at a constant of its own rather than at the flight-path angle, and its swarm chose a pitch of \\ang{1} on a \\ang{41} climb, a step in the angle of attack to \\ang{-40} that costs \\qty{211}{\\m\\per\\s} of steering loss.\n%\nThe groups separate on gravity loss: \\qtyrange{1496}{1613}{\\m\\per\\s} for the first, against \\qty{1484}{\\m\\per\\s} for the reference, \\qtyrange{1909}{1949}{\\m\\per\\s} for the second and \\qtyrange{2026}{2302}{\\m\\per\\s} for the third, whose explicit laws add \\qtyrange{136}{545}{\\m\\per\\s} of steering loss (Table~\\ref{tab:all}).\n%\nGravity loss is the component of gravity along the velocity, which vanishes only in horizontal flight~\\cite{Edberg}, so a vehicle that stages higher and keeps climbing under thrust pays it for longer.\n%\nAt insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, the final mass over the effective exhaust velocity in the rocket equation~\\cite{Edberg}: \\qtyrange{19.8}{26.5}{\\tonne} at insertion over the second stage's \\qty{3.41}{\\km\\per\\s}.\n%\nThese two losses therefore account for almost every shortfall.\n%\nEvery case inserts within \\qty{0.3}{\\km} of the circular orbit except direct insertion, which ends its burn on the law's own time-to-go rather than on the target state; its miss changes no position in the ranking.\n\nThe search limits the ranking as much as the laws do.\n%\nA particle swarm has no guarantee of converging even to a local optimum and can stagnate at the best point it has found~\\cite{vandenbergh2010convergence}: the references' swarm points stop up to \\qty{2.56}{\\tonne} short of their extremals, and the gravity turn's gains \\qty{1.06}{\\tonne} when refined.\n%\nThe long-coast structure is the hardest to find, since a small error at the start of the coast moves the apoapsis by kilometers (Section~\\ref{ssec:res_peg}), so only a narrow region of the design space meets the terminal constraints; the open-loop laws, whose family contains the drag-free optimal steering, settle on shorter coasts.\n%\nThe swarm is stochastic~\\cite{kennedy1995particle}, and every swarm result other than the references comes from a single run at a fixed seed; across five seeds the references' swarm points spread over up to \\qty{0.93}{\\tonne}, so a swarm result carries an uncertainty of the order of a tonne, and differences within a group are left unresolved.\n%\nA swarm solve costs \\num{250000} flights, \\num{250} particles over \\num{1000} generations, and \\qtyrange{2.6}{11.1}{\\hour} per case; a grid search, which varies one parameter, about two minutes; and each reference \\qtyrange{12.7}{22.2}{\\hour}, computed once.")]}, {'id': 'Z-2', 'thesis': True, 'done': ('Implemented.', 'Approved: the three thesis edits are drafted as AB-1, AB-2 and AB-3 (section 20).'), 'where': 'Thesis Chapter 6 (Thesis_Results.tex): §6.5 Discussion, §6.6 Loss Budget, §6.6 Discussion', 'title': 'Flags: three explanations the thesis lacks', 'why': "F1. Why one m/s costs 6–8 kg. Thesis §6.1 says “about 7 kg per m/s” and §6.6 “6–8 kg”; neither says why. With the initial mass fixed, the rocket equation gives δm = m_f·δV/(g₀·I_sp) at the end of the burn. m_f is 3.9 t of second-stage structure plus the propellant left (no payload): 19.8–26.5 t across the cases. With I_sp = 348 s, g₀·I_sp = 3.41 km/s, so 5.8–7.8 kg per m/s. Suggested home: §6.6 Loss Budget, after “6–8 kg of propellant”, citing Turner and Edberg as the thesis does for the rocket equation. F2. Why the exponential law steps to −40° at second-stage ignition. §6.5 Discussion states the step only. From the archive (show_exp_shooting): γ = 41.25° and θ = 1.03° at ignition, so the swarm chose a ≈ 1°. The law's initial pitch is the free constant a ∈ [0, 1.6] rad (thesis §4, Exponential Pitch Law), so nothing ties it to the flight-path angle at staging. Why the swarm chose it is my inference, not checked: it turns a steep staging towards the horizontal at once, buying gravity loss with 211 m/s of steering loss. Suggested home: §6.5 Discussion, after the −40° sentence. F3. Why the shortfall follows the staging altitude. §6.6 Discussion states the correlation; §6.1 Discussion has “burning low and early keeps the climb under thrust short”. One sentence in §6.6 would join them: gravity loss is the along-velocity component of gravity, zero only in horizontal flight, so staging higher and steeper leaves the second stage climbing under thrust for longer. Cite Edberg and Ulrich, as §2.4 does. All three are also parked in dev-notes/thesis-flags.md as T55, T56 and T57.", 'rec': 'Approve to have me draft the three thesis edits as their own cards; Reject to leave the thesis as it is.'}]}

R19 = {'id': 'R19', 'title': '19. A computing-cost subsection and a validation table', 'ask': "There should be a new subsection on the computing cost, with a table and some introductory and explanatory text, instead of the values in the text as §4.5 has them. §4.6 should also have a table like the one in the thesis's validation section, comparing the ascents.", 'items': [{'id': 'AA-1', 'done': ('Implemented with your edit and note.', 'Your note asked to check repetition against §3: the grid size, Brent search, swarm and reference budgets, refinement and tolerances repeated it, so those clauses now point to §3 (ssec:architectures, ssec:refinement, ssec:numerics). Table, subsection and README line added; the cost sentence left §4.5; tables.py gains ea_architecture_cost. Pushed as thesis 9d2696b, code 255db33.'), 'superseded': True, 'where': "New §4.6 Computing Cost before Validation; §4.5's last sentence; new Tables/ea_architecture_cost.tex; tables.py", 'title': "Computing Cost: one table of flights and wall clock, with the thesis's explanation", 'why': "A new subsection, §4.6 Computing Cost, between the comparison and the validation, which becomes §4.7. Its table is the thesis's tab:architecture_cost (§6.6 Cost of the Architectures), drawn by a new ea_architecture_cost() in Plots/results_figures/tables.py from the same data, so no number is typed by hand. To fit one column, it drops the tail-improvement column, which the text states instead (below 0.004 %), and shortens the labels. The text comes from the thesis's §6.6, with pointers to the abstract's own method sections in place of citations: the grid and Brent search (§3 Architectures, which cites Brent), the swarm settings, the reference's larger swarm and refinement (§3 Local Refinement, which cites Levenberg–Marquardt), the refinement of the gravity-turn cases (648–693 flights, 19–32 s, from the thesis's caption values), and the thesis's reason the costs compare only roughly. §4.5 loses its cost sentence, now in the table. Z-1 is updated to match, so the two apply in either order. Width: at 10 pt with 4 pt column padding, my estimate is about 3.0 in against the 3.07 in column. With no LaTeX here I cannot confirm it; if Overleaf reports an overfull box, the labels shorten further. Flags for the thesis (T58, T59 in dev-notes/thesis-flags.md): the thesis does not say what machine the wall-clock times were measured on, nor why the coast-parameter swarms range from 2.6 to 11.1 h at one budget. Cost: about a third of a column.", 'body': '<div style="overflow-x:auto;margin:10px 0"><table style="border-collapse:collapse;font-size:.9rem"><thead><tr><th>Architecture<br><small></small></th><th>Flights<br><small>[-]</small></th><th>Wall clock<br><small>[h]</small></th></tr></thead><tbody><tr><td>Apogee check (grid)</td><td style="text-align:right">1000</td><td style="text-align:right">0.035</td></tr><tr><td>Direct insertion (grid)</td><td style="text-align:right">518</td><td style="text-align:right">0.036</td></tr><tr><td>Coast parameter (swarm)</td><td style="text-align:right">250000</td><td style="text-align:right">2.6–11.1</td></tr><tr><td>Segmented (swarm)</td><td style="text-align:right">250000</td><td style="text-align:right">6.2–8.0</td></tr><tr><td>Reference (swarm, refined)</td><td style="text-align:right">1125000</td><td style="text-align:right">12.7–22.2</td></tr></tbody></table></div>', 'rec': 'Add the subsection and its table, and drop the cost sentence from §4.5.', 'edits': [(ER, '\n%\nA swarm solve costs \\num{250000} flights and \\qtyrange{2.6}{11.1}{\\hour} per case, a grid search about two minutes, and each reference \\qtyrange{12.7}{22.2}{\\hour}, computed once.', ''), (ER, '%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%\n\\subsection{Validation}', "%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%\n\\subsection{Computing Cost}\n\\label{ssec:res_cost}\n\nThe architectures differ in what their searches cost as well as in what they find.\n%\nTable~\\ref{tab:cost} gives, for each, the flights evaluated per case and the wall-clock time, as a range over its cases.\n%\nThe grid searches vary one design variable: the apogee check flies \\num{1000} kick angles, and direct insertion \\num{518}, a grid refined by Brent's method (Section~\\ref{ssec:architectures}), about two minutes each.\n%\nEvery swarm flies 250 particles over 1000 generations, \\num{250000} flights per case, and takes hours rather than minutes.\n%\nEach reference adds a larger swarm, 750 particles over 1500 generations, and the refinement of Section~\\ref{ssec:refinement}, and is computed once; the segmented cases reuse the atmospheric one, and the three refined gravity-turn cases add \\numrange{648}{693} flights and \\qtyrange{19}{32}{\\s} of refinement to their swarm.\n%\nEvery swarm had settled when it stopped, its last quarter of generations improving the objective by less than \\qty{0.004}{\\percent}, but settled is not optimal (Section~\\ref{ssec:res_comparison}).\n%\nThe costs compare only roughly: a grid search varies one parameter to meet one terminal condition, while a swarm minimizes the penalized objective of Eq.~\\eqref{eq:objective} over up to seven, and each architecture integrates its flights to its own tolerance, so a flight does not cost the same in each.\n\n\\begin{table}[!htbp]\n  \\centering\n  \\setlength{\\tabcolsep}{4pt}\n  \\caption{Search cost per case of each architecture.}\n  \\label{tab:cost}\n  \\input{Tables/ea_architecture_cost.tex}\n\\end{table}\n\n%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%\n\\subsection{Validation}")]}, {'id': 'AA-2', 'done': ('Implemented.', 'Applied as approved: table*, its citation in the first sentence and the Starlink-mission sentence; tables.py gains ea_validation_timeline; README lists it. Pushed as thesis 9d2696b, code 255db33.'), 'where': '§4.6 Validation (becomes §4.7); new Tables/ea_validation_timeline.tex; tables.py', 'title': "Validation: the thesis's event-time table, cited from the text", 'why': "The thesis's tab:validation_timeline, unchanged, as a two-column-wide table (eight columns do not fit one): the event times of the guide's sample mission, the Starlink flight and Paz, against the reference and the reference flown to the Starlink mission. It is drawn by a new ea_validation_timeline() in tables.py, which returns the thesis table. The caption is the thesis's, citing the same three sources, which the abstract's bib already has. Text: the first sentence of §4.6 cites the table. One sentence, from thesis §6.8 and its Sources of Difference, explains the table's last row: flown to the Starlink mission, the reference ends its first burn 71 s before that flight instead of 123 s, so payload and orbit account for 52 s of the gap. The rest of the subsection already quotes the table's times and is unchanged. Cost: a strip across the page, about 1.4 in tall.", 'body': '<div style="overflow-x:auto;margin:10px 0"><table style="border-collapse:collapse;font-size:.9rem"><thead><tr><th>Source<br><small></small></th><th>Max-Q<br><small>[s]</small></th><th>MECO<br><small>[s]</small></th><th>SES-1<br><small>[s]</small></th><th>Fairing<br><small>[s]</small></th><th>SECO-1<br><small>[s]</small></th><th>Coast<br><small>[s]</small></th><th>Final burn<br><small>[s]</small></th></tr></thead><tbody><tr><td>Sample LEO mission</td><td style="text-align:right">67</td><td style="text-align:right">145</td><td style="text-align:right">156</td><td style="text-align:right">195</td><td style="text-align:right">514</td><td style="text-align:right">2572</td><td style="text-align:right">4</td></tr><tr><td>Starlink, Nov. 2019</td><td style="text-align:right">74</td><td style="text-align:right">153</td><td style="text-align:right">164</td><td style="text-align:right">204</td><td style="text-align:right">529</td><td style="text-align:right">2161</td><td style="text-align:right">2</td></tr><tr><td>Paz, Feb. 2018</td><td style="text-align:right">77</td><td style="text-align:right">149</td><td style="text-align:right">160</td><td style="text-align:right">176</td><td style="text-align:right">538</td><td style="text-align:right">–-</td><td style="text-align:right">–-</td></tr><tr><td>Reference (indirect PMP)</td><td style="text-align:right">71</td><td style="text-align:right">146</td><td style="text-align:right">154</td><td style="text-align:right">154</td><td style="text-align:right">406</td><td style="text-align:right">1823</td><td style="text-align:right">3.9</td></tr><tr><td>Reference, Starlink mission</td><td style="text-align:right">70</td><td style="text-align:right">146</td><td style="text-align:right">154</td><td style="text-align:right">149</td><td style="text-align:right">458</td><td style="text-align:right">2093</td><td style="text-align:right">1.4</td></tr></tbody></table></div>', 'rec': 'Add the table, its citation and the Starlink-mission sentence.', 'edits': [(ER, '\\label{ssec:res_validation}\n\n', '\\label{ssec:res_validation}\n\n\\begin{table*}[!htbp]\n  \\centering\n  \\caption{Event times, flight data~\\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018} against the reference. The guide and Starlink rows are planned times. The coast of the Starlink-mission reference is limited by its \\qty{2500}{\\s} bound.}\n  \\label{tab:validation}\n  \\input{Tables/ea_validation_timeline.tex}\n\\end{table*}\n\n'), (ER, '~\\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018}.\n', '~\\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018} (Table~\\ref{tab:validation}).\n'), (ER, 'and a different target orbit.\n', 'and a different target orbit.\n%\nFlown to the Starlink mission, a \\qty{280}{\\km} circular orbit with a \\qty{15.6}{\\tonne} payload, the reference ends its first burn \\qty{71}{\\s} before that flight instead of \\qty{123}{\\s}, so the payload and the orbit account for \\qty{52}{\\s} of the gap.\n')]}]}

TR = 'Thesis_Results.tex'
R20 = {'id': 'R20', 'title': '20. Thesis: the three explanations flagged in Z-2', 'ask': 'Z-2 approved: draft the three thesis edits as their own cards.', 'items': [{'id': 'AB-1', 'where': 'Thesis §6.6 Loss Budget (Thesis_Results.tex ~l.610); flag T55', 'title': 'Why one meter per second costs 6–8 kg', 'why': "The sentence gives the figure without its reason. The rocket equation the thesis already states (Eq. eq:dv_ideal, §2, cited to Turner and Edberg) gives it: with the mass at ignition fixed, a velocity increment δV at the end of the burn costs m_f δV/(g₀I_sp) of propellant. m_f is 3.9 t of second-stage structure plus the propellant left (no payload), 19.8–26.5 t across the cases. With g₀I_sp = 3.41 km/s (I_sp 348 s), that is 5.8–7.8 kg per m/s. The citations are the thesis's own for that equation. Cost: about two lines.", 'rec': 'Add the reason as shown.', 'edits': [(TR, 'insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, so these two losses\naccount for almost every shortfall.', 'insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant: with the mass at ignition\nfixed, Eq.~\\eqref{eq:dv_ideal} gives $\\delta m = m_f\\,\\delta V/(g_0 I_{sp})$, with $m_f$ between \\qtyrange{19.8}{26.5}{\\tonne} at\ninsertion and $g_0 I_{sp} = \\qty{3.41}{\\km\\per\\s}$ for the second stage~\\cite{Turner, Edberg}. These two losses therefore\naccount for almost every shortfall.')]}, {'id': 'AB-2', 'where': 'Thesis §6.5 Discussion (Thesis_Results.tex ~l.500); flag T56', 'title': 'Why the exponential law steps to −40°', 'why': "The thesis states the step only. From the archive (show_exp_shooting): at second-stage ignition γ = 41.25° and θ = 1.03°. The law's initial pitch is the free constant a ∈ [0, 1.6] rad of §4 (ssec:exp_pitch), so nothing ties it to γ, and the swarm set it near zero. The edit states only these facts. Why the swarm chose it is left out: my reading, that it turns a steep staging towards the horizontal at once and buys gravity loss with steering loss, is an inference I have not checked. No citation: both facts are this work's (the law is introduced in this work, as §4 says). Cost: about two lines.", 'rec': 'Add the cause as shown.', 'edits': [(TR, 'second-stage ignition, stages at \\qty{107}{\\km} and pays \\qty{211}{\\m\\per\\s} of steering loss.', 'second-stage ignition, stages at \\qty{107}{\\km} and pays \\qty{211}{\\m\\per\\s} of steering loss. Its pitch program\nstarts at the constant $a$ of Section~\\ref{ssec:exp_pitch}, which nothing ties to the flight-path angle\nat staging, and the swarm set it to \\ang{1} against a flight-path angle of \\ang{41}.')]}, {'id': 'AB-3', 'where': 'Thesis §6.6 Discussion (Thesis_Results.tex ~l.678); flag T57', 'title': 'Why the shortfall follows the staging altitude', 'why': "§6.6 states the correlation; §6.1 has “burning low and early keeps the climb under thrust short”. One sentence joins them, from the thesis's own §2.4 (sec:performance): gravity loss vanishes only in horizontal flight, so staging higher and steeper keeps the second stage climbing under thrust for longer. Cited to Edberg and Ulrich, as §2.4 cites the drag–gravity trade. Cost: about three lines.", 'rec': 'Add the sentence as shown.', 'edits': [(TR, 'losses account for almost all of the difference (Section~\\ref{section:losses}).', 'losses account for almost all of the difference (Section~\\ref{section:losses}). The gravity loss\nis the component of gravity along the velocity and vanishes only in horizontal flight\n(Section~\\ref{sec:performance}), so a vehicle that stages higher and steeper keeps its second\nstage climbing under thrust for longer~\\cite{Edberg, Ulrich}.')]}]}

R21 = {'id': 'R21', 'title': '21. Multi-panel figures that can split across columns', 'ask': 'Most of the plots are out of place because they are bundled, so they cannot be divided between two columns and take a lot of space. Make it so a bundle of plots can be divided between columns and still share a caption.', 'items': [{'id': 'AC-1', 'superseded': True, 'done': ('Implemented.', 'Applied as approved: eight panel PNGs (pixel for pixel the drafts), five \ContinuedFloat floats, save_pieces() in extended_abstract.py; the three composites removed; README and zip updated. Pushed as thesis 5564cc4, code 23205da.'), 'where': 'Figures 3, 5 and 6 (fig:reference, fig:gt_factors, fig:peg): ExtendedAbstract_resul.tex, Figures/, extended_abstract.py', 'title': 'One float per panel, joined by \\ContinuedFloat under one figure number', 'why': "Why the bundles misplace: each multi-panel figure is one image in one float, 5.0, 6.2 and 6.6 in tall. A float cannot break, so LaTeX holds it until a column has that much room, and the text runs on without it. The fix: each bundle is saved as one PNG per panel, and each panel is its own float. The floats after the first carry \\ContinuedFloat, from the caption package that subcaption already loads, so they keep the same figure number. The full caption and the label stay on the first piece; each later piece is captioned “Figure N: … (continued).” LaTeX can now put (a) at the foot of one column and (b), (c) at the head of the next. Pieces are 1.7–3.1 in tall. Every reference in the text (Figure~\\ref{fig:peg}c and so on) is unchanged, since the panel letters are drawn in the images. What changes in the figures, so each piece reads alone: Figure 3 (reference) gets one legend per panel, (a)'s under (a) and (b)'s under (b), in place of the shared one. Figure 5 (gravity turn): panel (a) gets its own time axis, which it shared with (b). Figure 6 (PEG): panel (b)'s legend names its colours (atmosphere, no atmosphere), which only (a)'s legend did before. Every piece is cut across the full figure width, so the text prints at the same 10 pt in every piece. Code: a new save_pieces() helper in Plots/results_figures/extended_abstract.py, and the three functions call it in place of st.save. They write ea_reference_profile_a/b.png, ea_gravity_turn_a/b/c.png and ea_peg_a/b/c.png, pixel for pixel the drafts here. The three old composite PNGs leave Figures/, and the README and zip follow. Single-panel figures are untouched. Not checked: LaTeX's actual placement, since nothing compiles here. Look at it on Overleaf.", 'body': '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px"><figure style="margin:8px 0"><img src="fig/split_ea_gravity_turn_a.png" alt="Draft piece ea_gravity_turn_a.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_a.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_gravity_turn_b.png" alt="Draft piece ea_gravity_turn_b.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_b.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_gravity_turn_c.png" alt="Draft piece ea_gravity_turn_c.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_c.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_peg_a.png" alt="Draft piece ea_peg_a.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_a.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_peg_b.png" alt="Draft piece ea_peg_b.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_b.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_peg_c.png" alt="Draft piece ea_peg_c.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_c.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_reference_profile_a.png" alt="Draft piece ea_reference_profile_a.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_reference_profile_a.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/split_ea_reference_profile_b.png" alt="Draft piece ea_reference_profile_b.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_reference_profile_b.png</figcaption></figure></div>', 'rec': 'Split the three figures as shown: the panel PNGs, the floats and the code.', 'edits': [(ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile.png}\n  \\caption{The atmospheric optimal reference: (a) profile; (b) steering of its first second-stage burn, with the linear tangent law fitted to the pitch.}\n  \\label{fig:reference}\n\\end{figure}', '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile_a.png}\n  \\caption{The atmospheric optimal reference: (a) profile; (b) steering of its first second-stage burn, with the linear tangent law fitted to the pitch.}\n  \\label{fig:reference}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile_b.png}\n  \\caption[]{The atmospheric optimal reference (continued).}\n\\end{figure}'), (ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn.png}\n  \\caption{Gravity turn, altitude: (a) coast-parameter search and apogee check, each coast shaded; (b) with and without Earth rotation; (c) pseudo-forces of the rotating flight up to the end of its first second-stage burn, with the lateral force that would cancel the cross-plane term.}\n  \\label{fig:gt_factors}\n\\end{figure}', '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_a.png}\n  \\caption{Gravity turn, altitude: (a) coast-parameter search and apogee check, each coast shaded; (b) with and without Earth rotation; (c) pseudo-forces of the rotating flight up to the end of its first second-stage burn, with the lateral force that would cancel the cross-plane term.}\n  \\label{fig:gt_factors}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_b.png}\n  \\caption[]{Gravity turn (continued).}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_c.png}\n  \\caption[]{Gravity turn (continued).}\n\\end{figure}'), (ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg.png}\n  \\caption{Powered explicit guidance aimed at the orbit: (a) altitude, against the reference; (b) cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere; (c) dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}\n  \\label{fig:peg}\n\\end{figure}', '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_a.png}\n  \\caption{Powered explicit guidance aimed at the orbit: (a) altitude, against the reference; (b) cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere; (c) dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}\n  \\label{fig:peg}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_b.png}\n  \\caption[]{Powered explicit guidance aimed at the orbit (continued).}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_c.png}\n  \\caption[]{Powered explicit guidance aimed at the orbit (continued).}\n\\end{figure}')]}]}

R22 = {'id': 'R22', 'title': '22. Every panel a figure of its own', 'ask': 'Separate each plot in a figure so they each have their own caption and can be referenced separately.', 'items': [{'id': 'AD-1', 'done': ('Implemented.', 'Applied as approved: eight figures with their own captions and labels, eight citations repointed, the ContinuedFloat floats removed; PNGs identical to the drafts; the old _a/_b/_c PNGs removed; README and zip updated. Pushed as thesis 02bf6fb, code 34b5154.'), 'where': 'Figures of §4.1, §4.2 and §4.3 (ExtendedAbstract_resul.tex), Figures/, extended_abstract.py', 'title': 'Eight figures, each with its own caption and label, cited directly', 'why': "Each panel of the three split figures becomes a figure of its own, with its own number, caption and label, so the text cites it directly. Figures: the reference becomes two (profile, steering), the gravity turn three (architecture, rotation, pseudo-forces) and PEG three (altitude, losses, dynamic pressure). Captions: each is its clause of the old shared caption, made to stand alone. Labels: fig:reference and fig:peg stay on the first of their figures; the others are new (fig:reference_steering, fig:gt_architecture, fig:gt_rotation, fig:gt_pseudo_forces, fig:peg_losses, fig:peg_q). fig:gt_factors goes. Text: the eight citations drop their panel letters and point to the new labels, for example Figure~\\ref{fig:gt_factors}b becomes Figure~\\ref{fig:gt_rotation}. The \\ContinuedFloat floats go. Images: the (a)/(b)/(c) tags are removed and the PNGs get descriptive names; the gravity-turn rotation figure now runs on its own time axis (to 2500 s) instead of sharing the apogee check's. Everything else is the AC-1 drawing, at the same width and 10 pt. Code: the three functions in extended_abstract.py drop the tags and pass the new names to save_pieces(). The old _a/_b/_c PNGs leave Figures/; the README and zip follow. Numbering: the abstract gains five figure numbers, so every later figure renumbers; every reference is a \\ref, so the text follows.", 'body': '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px"><figure style="margin:8px 0"><img src="fig/sep_ea_gravity_turn_architecture.png" alt="Draft figure ea_gravity_turn_architecture.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_architecture.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_gravity_turn_pseudo_forces.png" alt="Draft figure ea_gravity_turn_pseudo_forces.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_pseudo_forces.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_gravity_turn_rotation.png" alt="Draft figure ea_gravity_turn_rotation.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_gravity_turn_rotation.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_peg_altitude.png" alt="Draft figure ea_peg_altitude.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_altitude.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_peg_dynamic_pressure.png" alt="Draft figure ea_peg_dynamic_pressure.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_dynamic_pressure.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_peg_losses.png" alt="Draft figure ea_peg_losses.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_peg_losses.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_reference_profile.png" alt="Draft figure ea_reference_profile.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_reference_profile.png</figcaption></figure><figure style="margin:8px 0"><img src="fig/sep_ea_reference_steering.png" alt="Draft figure ea_reference_steering.png" style="max-width:340px;width:100%;border:1px solid var(--rule)"><figcaption style="font-size:.85rem;color:var(--muted)">ea_reference_steering.png</figcaption></figure></div>', 'rec': 'Apply the eight figures, their captions and labels, the reference updates and the code.', 'edits': [(ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile_a.png}\n  \\caption{The atmospheric optimal reference: (a) profile; (b) steering of its first second-stage burn, with the linear tangent law fitted to the pitch.}\n  \\label{fig:reference}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile_b.png}\n  \\caption[]{The atmospheric optimal reference (continued).}\n\\end{figure}', "\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_profile.png}\n  \\caption{The atmospheric optimal reference: altitude, flight-path angle, thrust acceleration and dynamic pressure.}\n  \\label{fig:reference}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_reference_steering.png}\n  \\caption{Steering of the reference's first second-stage burn, with the linear tangent law fitted to the pitch.}\n  \\label{fig:reference_steering}\n\\end{figure}"), (ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_a.png}\n  \\caption{Gravity turn, altitude: (a) coast-parameter search and apogee check, each coast shaded; (b) with and without Earth rotation; (c) pseudo-forces of the rotating flight up to the end of its first second-stage burn, with the lateral force that would cancel the cross-plane term.}\n  \\label{fig:gt_factors}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_b.png}\n  \\caption[]{Gravity turn (continued).}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_c.png}\n  \\caption[]{Gravity turn (continued).}\n\\end{figure}', '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_architecture.png}\n  \\caption{Gravity turn altitude under the coast-parameter search and the apogee check, each coast shaded.}\n  \\label{fig:gt_architecture}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_rotation.png}\n  \\caption{Gravity turn altitude with and without Earth rotation.}\n  \\label{fig:gt_rotation}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_gravity_turn_pseudo_forces.png}\n  \\caption{Pseudo-forces of the rotating gravity-turn flight up to the end of its first second-stage burn, with the lateral force that would cancel the cross-plane term.}\n  \\label{fig:gt_pseudo_forces}\n\\end{figure}'), (ER, '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_a.png}\n  \\caption{Powered explicit guidance aimed at the orbit: (a) altitude, against the reference; (b) cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere; (c) dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}\n  \\label{fig:peg}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_b.png}\n  \\caption[]{Powered explicit guidance aimed at the orbit (continued).}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\ContinuedFloat\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_c.png}\n  \\caption[]{Powered explicit guidance aimed at the orbit (continued).}\n\\end{figure}', '\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_altitude.png}\n  \\caption{Powered explicit guidance aimed at the orbit: altitude, against the reference.}\n  \\label{fig:peg}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_losses.png}\n  \\caption{Powered explicit guidance: cumulative gravity (solid) and drag (dashed) losses with and without the atmosphere.}\n  \\label{fig:peg_losses}\n\\end{figure}\n\n\\begin{figure}[!htbp]\n  \\centering\n  \\includegraphics[width=\\linewidth]{Figures/ea_peg_dynamic_pressure.png}\n  \\caption{Powered explicit guidance: dynamic pressure with the atmosphere, beside the flown, throttled Intelsat~35e ascent.}\n  \\label{fig:peg_q}\n\\end{figure}'), (ER, 'Figure~\\ref{fig:reference}a', 'Figure~\\ref{fig:reference}'), (ER, 'Figure~\\ref{fig:reference}b', 'Figure~\\ref{fig:reference_steering}'), (ER, 'Figure~\\ref{fig:gt_factors}a', 'Figure~\\ref{fig:gt_architecture}'), (ER, 'Figure~\\ref{fig:gt_factors}b', 'Figure~\\ref{fig:gt_rotation}'), (ER, 'Figure~\\ref{fig:gt_factors}c', 'Figure~\\ref{fig:gt_pseudo_forces}'), (ER, 'Figure~\\ref{fig:peg}a', 'Figure~\\ref{fig:peg}'), (ER, 'Figure~\\ref{fig:peg}b', 'Figure~\\ref{fig:peg_losses}'), (ER, 'Figure~\\ref{fig:peg}c', 'Figure~\\ref{fig:peg_q}')]}]}

R23 = {'id': 'R23', 'title': '23. Blank space after figures', 'ask': 'After some figures there is just blank space. How can we fix that?', 'items': [{'id': 'AE-1', 'done': ('Implemented.', 'Applied as approved: \raggedbottom and the float limits in the preamble. Pushed as thesis 3f792b8.'), 'where': 'ExtendedAbstract.tex preamble, after \\usepackage{float}', 'title': '\\raggedbottom and looser float limits', 'why': "I cannot compile the abstract here, so this is the likely cause from the source, not a look at the PDF. 1. \\flushbottom. ExtendedAbstract.tex uses \\documentclass[...,twocolumn]{article}, and in two-column mode the article class switches on \\flushbottom: every column is stretched to end at the same height, and when a figure leaves a column short, the stretch goes into the space around the floats and between paragraphs. That is the blank space after figures. \\raggedbottom lets a column end where its text ends. 2. The float limits. The preamble keeps LaTeX's defaults: floats may take at most 70 % of the top and 30 % of the foot of a column, at most 3 per column, and a page of floats alone is accepted when only half full (\\floatpagefraction = 0.5). With the abstract's twelve figures and six tables, LaTeX often cannot fit a figure where it is cited and either defers it or builds a half-empty float page. The new values let a column carry more float and require a float page to be 80 % full. The preamble already loads float but sets none of these. No figure, text or placement option ([!htbp]) changes. If gaps remain after this, they come from a specific float. Tell me which figure, or send a screenshot of the page, and I will look at that one.", 'rec': 'Add the block to the preamble as shown.', 'edits': [(EMAIN, '\\usepackage{float}\n', "\\usepackage{float}\n\n%% Float placement for a two-column page with many figures (review AE-1).\n% twocolumn sets \\flushbottom, which stretches the space around floats to make\n% every column end at the same height: the blank gaps after figures. Let columns\n% end where their text ends instead.\n\\raggedbottom\n% LaTeX's defaults allow at most 70 % of a column for floats at its top and 30 %\n% at its foot, and accept float-only pages half empty. Let floats take more of a\n% column, and fill a float-only page to 80 % before it is used.\n\\renewcommand{\\topfraction}{0.9}\n\\renewcommand{\\bottomfraction}{0.8}\n\\renewcommand{\\textfraction}{0.07}\n\\renewcommand{\\floatpagefraction}{0.8}\n\\renewcommand{\\dbltopfraction}{0.9}\n\\renewcommand{\\dblfloatpagefraction}{0.8}\n\\setcounter{topnumber}{3}\n\\setcounter{bottomnumber}{3}\n\\setcounter{totalnumber}{5}\n\\setcounter{dbltopnumber}{2}\n")]}]}

REQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23]
