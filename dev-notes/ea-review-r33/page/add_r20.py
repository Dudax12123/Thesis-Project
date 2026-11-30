import os
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
TR = "Thesis_Results.tex"
src = open(os.path.join(r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf", TR), encoding="utf-8", newline="").read().replace("\r\n", "\n")


def once(t):
    assert src.count(t) == 1, t[:70]
    return t


T55_OLD = once("insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant, so these two losses\naccount for almost every shortfall.")
T55_NEW = ("insertion one meter per second of loss costs \\qtyrange{6}{8}{\\kg} of propellant: with the mass at ignition\n"
           "fixed, Eq.~\\eqref{eq:dv_ideal} gives $\\delta m = m_f\\,\\delta V/(g_0 I_{sp})$, with $m_f$ between \\qtyrange{19.8}{26.5}{\\tonne} at\n"
           "insertion and $g_0 I_{sp} = \\qty{3.41}{\\km\\per\\s}$ for the second stage~\\cite{Turner, Edberg}. These two losses therefore\n"
           "account for almost every shortfall.")
T56_OLD = once("second-stage ignition, stages at \\qty{107}{\\km} and pays \\qty{211}{\\m\\per\\s} of steering loss.")
T56_NEW = ("second-stage ignition, stages at \\qty{107}{\\km} and pays \\qty{211}{\\m\\per\\s} of steering loss. Its pitch program\n"
           "starts at the constant $a$ of Section~\\ref{ssec:exp_pitch}, which nothing ties to the flight-path angle\n"
           "at staging, and the swarm set it to \\ang{1} against a flight-path angle of \\ang{41}.")
T57_OLD = once("losses account for almost all of the difference (Section~\\ref{section:losses}).")
T57_NEW = ("losses account for almost all of the difference (Section~\\ref{section:losses}). The gravity loss\n"
           "is the component of gravity along the velocity and vanishes only in horizontal flight\n"
           "(Section~\\ref{sec:performance}), so a vehicle that stages higher and steeper keeps its second\n"
           "stage climbing under thrust for longer~\\cite{Edberg, Ulrich}.")

R20 = dict(
    id="R20", title="20. Thesis: the three explanations flagged in Z-2",
    ask="Z-2 approved: draft the three thesis edits as their own cards.",
    items=[
        dict(id="AB-1", where="Thesis §6.6 Loss Budget (Thesis_Results.tex ~l.610); flag T55",
             title="Why one meter per second costs 6–8 kg",
             why=("The sentence gives the figure without its reason. The rocket equation the thesis already states (Eq. eq:dv_ideal, §2, cited to Turner and Edberg) gives it: "
                  "with the mass at ignition fixed, a velocity increment δV at the end of the burn costs m_f δV/(g₀I_sp) of propellant. "
                  "m_f is 3.9 t of second-stage structure plus the propellant left (no payload), 19.8–26.5 t across the cases. With g₀I_sp = 3.41 km/s (I_sp 348 s), that is 5.8–7.8 kg per m/s. "
                  "The citations are the thesis's own for that equation. Cost: about two lines."),
             rec="Add the reason as shown.", edits=[(TR, T55_OLD, T55_NEW)]),
        dict(id="AB-2", where="Thesis §6.5 Discussion (Thesis_Results.tex ~l.500); flag T56",
             title="Why the exponential law steps to −40°",
             why=("The thesis states the step only. From the archive (show_exp_shooting): at second-stage ignition γ = 41.25° and θ = 1.03°. "
                  "The law's initial pitch is the free constant a ∈ [0, 1.6] rad of §4 (ssec:exp_pitch), so nothing ties it to γ, and the swarm set it near zero. "
                  "The edit states only these facts. Why the swarm chose it is left out: my reading, that it turns a steep staging towards the horizontal at once and buys gravity loss with steering loss, is an inference I have not checked. "
                  "No citation: both facts are this work's (the law is introduced in this work, as §4 says). Cost: about two lines."),
             rec="Add the cause as shown.", edits=[(TR, T56_OLD, T56_NEW)]),
        dict(id="AB-3", where="Thesis §6.6 Discussion (Thesis_Results.tex ~l.678); flag T57",
             title="Why the shortfall follows the staging altitude",
             why=("§6.6 states the correlation; §6.1 has \u201cburning low and early keeps the climb under thrust short\u201d. "
                  "One sentence joins them, from the thesis's own §2.4 (sec:performance): gravity loss vanishes only in horizontal flight, "
                  "so staging higher and steeper keeps the second stage climbing under thrust for longer. Cited to Edberg and Ulrich, as §2.4 cites the drag–gravity trade. Cost: about three lines."),
             rec="Add the sentence as shown.", edits=[(TR, T57_OLD, T57_NEW)]),
    ])

block = ("\nR20 = " + repr(R20).replace("'Thesis_Results.tex'", "TR") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19]\n"
assert s.count(o) == 1
s = s.replace(o, "\nTR = 'Thesis_Results.tex'" + block)
a = 'id\': \'Z-2\', \'where\''
s = s.replace("'id': 'Z-2', 'where'", "'id': 'Z-2', 'done': ('Implemented.', 'Approved: the three thesis edits are drafted as AB-1, AB-2 and AB-3 (section 20).'), 'where'")
assert "AB-1, AB-2 and AB-3 (section 20)" in s
open(p, "w", encoding="utf-8").write(s)
print("added R20")
