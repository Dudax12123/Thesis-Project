import os
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
src = open(E, encoding="utf-8", newline="").read().replace("\r\n", "\n")
a = src.index("The cases fall into three groups")
b = src.index("computed once.", a) + len("computed once.")
old = src[a:b]
EAPLACEHOLDER = "EAPLACEHOLDER"
new = r"""The cases fall into three groups by their shortfall against the reference, and the groups follow the arc structure (Table~\ref{tab:all}).
%
The apogee check, the gravity turn and the two segmented cases finish \qtyrange{0.33}{0.83}{\tonne} short; they stage at \qtyrange{61}{71}{\km} and coast for \qtyrange{1663}{2721}{\s}, the structure of the reference: a low first burn onto an ellipse whose apoapsis is the target altitude, and a short burn there, the scheme recommended for orbits above about \qty{400}{\km}~\cite{Edberg}.
%
Three open-loop laws finish \qtyrange{2.74}{3.29}{\tonne} short, staging at \qtyrange{86}{96}{\km} and coasting for at most \qty{780}{\s}, after climbing under thrust to \qtyrange{312}{365}{\km} (Section~\ref{ssec:res_other}).
%
The exponential law and the explicit laws aimed at the orbit finish \qtyrange{5.15}{6.79}{\tonne} short and stage at \qtyrange{96}{108}{\km}.
%
The explicit laws plan a single burn to the orbit and cannot use the coast (Section~\ref{ssec:res_peg}); the exponential law starts its pitch program at a constant of its own rather than at the flight-path angle, and its swarm chose a pitch of \ang{1} on a \ang{41} climb, a step in the angle of attack to \ang{-40} that costs \qty{211}{\m\per\s} of steering loss.
%
The groups separate on gravity loss: \qtyrange{1496}{1613}{\m\per\s} for the first, against \qty{1484}{\m\per\s} for the reference, \qtyrange{1909}{1949}{\m\per\s} for the second and \qtyrange{2026}{2302}{\m\per\s} for the third, whose explicit laws add \qtyrange{136}{545}{\m\per\s} of steering loss (Table~\ref{tab:all}).
%
Gravity loss is the component of gravity along the velocity, which vanishes only in horizontal flight~\cite{Edberg}, so a vehicle that stages higher and keeps climbing under thrust pays it for longer.
%
At insertion one meter per second of loss costs \qtyrange{6}{8}{\kg} of propellant, the final mass over the effective exhaust velocity in the rocket equation~\cite{Edberg}: \qtyrange{19.8}{26.5}{\tonne} at insertion over the second stage's \qty{3.41}{\km\per\s}.
%
These two losses therefore account for almost every shortfall.
%
Every case inserts within \qty{0.3}{\km} of the circular orbit except direct insertion, which ends its burn on the law's own time-to-go rather than on the target state; its miss changes no position in the ranking.

The search limits the ranking as much as the laws do.
%
A particle swarm has no guarantee of converging even to a local optimum and can stagnate at the best point it has found~\cite{vandenbergh2010convergence}: the references' swarm points stop up to \qty{2.56}{\tonne} short of their extremals, and the gravity turn's gains \qty{1.06}{\tonne} when refined.
%
The long-coast structure is the hardest to find, since a small error at the start of the coast moves the apoapsis by kilometers (Section~\ref{ssec:res_peg}), so only a narrow region of the design space meets the terminal constraints; the open-loop laws, whose family contains the drag-free optimal steering, settle on shorter coasts.
%
The swarm is stochastic~\cite{kennedy1995particle}, and every swarm result other than the references comes from a single run at a fixed seed; across five seeds the references' swarm points spread over up to \qty{0.93}{\tonne}, so a swarm result carries an uncertainty of the order of a tonne, and differences within a group are left unresolved.
%
A swarm solve costs \num{250000} flights, \num{250} particles over \num{1000} generations, and \qtyrange{2.6}{11.1}{\hour} per case; a grid search, which varies one parameter, about two minutes; and each reference \qtyrange{12.7}{22.2}{\hour}, computed once."""

WHY1 = ("Every number is unchanged. Each one now carries its cause, taken from the thesis where the thesis gives one. "
        "From the thesis, with its citations: "
        "the first group flies the reference's structure (low burn, long coast, short burn at apoapsis), which Edberg recommends above about 400 km (thesis §6.1 Discussion, Edberg); "
        "the open-loop laws climb under thrust to 312–365 km (§6.5 Discussion); "
        "the explicit laws plan one burn to the orbit and cannot use the coast (§6.3–6.4, already in abstract §4.3); "
        "gravity loss vanishes only in horizontal flight (thesis §2.4, Edberg); "
        "the swarm has no convergence guarantee and can stagnate (thesis §3, vandenbergh2010convergence); "
        "the long-coast extremal is hard to find because a small coast-start error moves the apoapsis by kilometers (§6.6 Discussion, abstract §4.3); "
        "the seed spread of 0.93 t (§6.6 Discussion); "
        "a grid search varies one parameter (§6.6 Cost). "
        "New here, flagged in Z-2 for the thesis: the kg-per-m/s figure from the rocket equation (F1), the reason for the exponential law's step (F2), "
        "and the link from staging height to gravity loss (F3). "
        "Every citation is already in the abstract's bib: Edberg, vandenbergh2010convergence and kennedy1995particle; the last supports only “the swarm is stochastic”. "
        "Direct insertion now says why it misses: it ends on its own time-to-go. "
        "Cost: about eight lines of the column.")

WHY2 = ("F1. Why one m/s costs 6–8 kg. Thesis §6.1 says “about 7 kg per m/s” and §6.6 “6–8 kg”; neither says why. "
        "With the initial mass fixed, the rocket equation gives δm = m_f·δV/(g₀·I_sp) at the end of the burn. "
        "m_f is 3.9 t of second-stage structure plus the propellant left (no payload): 19.8–26.5 t across the cases. "
        "With I_sp = 348 s, g₀·I_sp = 3.41 km/s, so 5.8–7.8 kg per m/s. "
        "Suggested home: §6.6 Loss Budget, after “6–8 kg of propellant”, citing Turner and Edberg as the thesis does for the rocket equation. "
        "F2. Why the exponential law steps to −40° at second-stage ignition. §6.5 Discussion states the step only. "
        "From the archive (show_exp_shooting): γ = 41.25° and θ = 1.03° at ignition, so the swarm chose a ≈ 1°. "
        "The law's initial pitch is the free constant a ∈ [0, 1.6] rad (thesis §4, Exponential Pitch Law), so nothing ties it to the flight-path angle at staging. "
        "Why the swarm chose it is my inference, not checked: it turns a steep staging towards the horizontal at once, buying gravity loss with 211 m/s of steering loss. "
        "Suggested home: §6.5 Discussion, after the −40° sentence. "
        "F3. Why the shortfall follows the staging altitude. §6.6 Discussion states the correlation; §6.1 Discussion has “burning low and early keeps the climb under thrust short”. "
        "One sentence in §6.6 would join them: gravity loss is the along-velocity component of gravity, zero only in horizontal flight, "
        "so staging higher and steeper leaves the second stage climbing under thrust for longer. Cite Edberg and Ulrich, as §2.4 does. "
        "All three are also parked in dev-notes/thesis-flags.md.")

R18 = dict(
    id="R18", title="18. §4.5: explain why the results are as they are",
    ask=("Section 4.5 should explain why the results are as they are. Use the thesis's explanations; if there are none, or if you find "
         "any others, flag them so we can add them to the thesis. Cite every assumption."),
    items=[
        dict(id="Z-1", where="§4.5 Comparison of All Cases, both paragraphs (ExtendedAbstract_resul.tex)",
             title="Each result with its cause, and a citation for each assumption",
             why=WHY1, rec="Replace §4.5's two paragraphs with the text shown.",
             edits=[(EAPLACEHOLDER, old, new)]),
        dict(id="Z-2", where="Thesis Chapter 6 (Thesis_Results.tex): §6.5 Discussion, §6.6 Loss Budget, §6.6 Discussion",
             title="Flags: three explanations the thesis lacks",
             why=WHY2,
             rec="Approve to have me draft the three thesis edits as their own cards; Reject to leave the thesis as it is."),
    ])

block = ("\nZ1_OLD = " + repr(old) + "\nZ1_NEW = " + repr(new) + "\n"
         + "R18 = " + repr(R18).replace("'EAPLACEHOLDER'", "ER") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17]\n"
assert s.count(o) == 1
open(p, "w", encoding="utf-8").write(s.replace(o, block))
print("added R18")
