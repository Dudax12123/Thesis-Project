"""Request 26 (2026-10-24): §4.7 and Table 5 against the reference flown to the
Starlink mission only."""
import os
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
src = open(r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex",
           encoding="utf-8", newline="").read().replace("\r\n", "\n")

CAP_OLD = (r"\caption{Event times, flight data~\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019}"
           r" against the reference. All times in seconds.}")
CAP_NEW = (r"\caption{Planned event times of the guide's sample mission and the Starlink flight~\cite{SpaceX_FalconUsersGuide_2025,"
           r" SpaceX_StarlinkPressKit_2019}, against the reference flown to the Starlink mission with its coast bounded"
           r" at \qty{2500}{\s}. All times in seconds.}")

a = src.index(r"No flown Falcon~9 mission matches the configuration")
b = src.index(r"These causes are shared by every case")
TXT_OLD = src[a:b]
TXT_NEW = r"""No flown Falcon~9 mission matches the baseline configuration, so the reference is checked for plausibility by flying it to the mission of the Starlink flight of 11 November 2019, a \qty{280}{\km} circular orbit with a \qty{15.6}{\tonne} payload, the rest of the configuration unchanged and the coast bounded at \qty{2500}{\s}.
%
Its event times are compared with the planned times of that flight and of the sample mission of the launcher's user's guide~\cite{SpaceX_StarlinkPressKit_2019, SpaceX_FalconUsersGuide_2025} (Table~\ref{tab:validation}).
%
The first stage agrees: maximum dynamic pressure at \qty{70}{\s} and main-engine cut-off at \qty{146}{\s}, against $74$ and \qty{153}{\s} for the Starlink flight and $67$ and \qty{145}{\s} for the guide.
%
The arc structure agrees: the reference cuts off at \qty{458}{\s}, coasts and fires a final burn of \qty{1.4}{\s}, where the Starlink flight cut off at \qty{529}{\s}, coasted \qty{2161}{\s} and fired for \qty{2}{\s}.
%
Its coast, \qty{2093}{\s}, is not a measure of agreement: a longer coast still saves propellant, so the coast grows towards its bound.
%
The first burn ends \qty{71}{\s} before the flight's, which follows from known differences in configuration: a first stage burned to depletion with no propellant held for recovery, no throttling, and an \qty{8}{\s} staging interval against \qty{11}{\s}.
%
Flown to its own mission, with no payload, the reference ends its first burn \qty{123}{\s} before that flight, so the payload and the orbit account for \qty{52}{\s} of that gap.
%
"""
for t in (CAP_OLD, TXT_OLD):
    assert src.count(t) == 1

R26 = dict(
    id="R26", title="26. Validation against the Starlink-mission reference only",
    ask="Keep only the 280 km reference in the table; draft §4.7 and the caption to match.",
    items=[dict(id="AJ-1", where="§4.7 Validation and the Table 5 caption (ExtendedAbstract_resul.tex)",
                title="§4.7 compares the Starlink flight with the reference flown to its mission",
                why=("Table 5 now holds the guide's sample mission, the Starlink flight and the reference flown to the Starlink mission. "
                     "The text still quoted the 500 km reference (71, 146, 1823 and 3.9 s, and 108–132 s with Paz), which the table no longer shows. "
                     "The draft takes every number from the three rows of the table, so the reader can check each one. "
                     "Two changes: Paz leaves the text, and the 500 km reference stays only in the 123 s → 71 s comparison, which separates the share of the payload and orbit. "
                     "Payload and orbit are no longer configuration differences, since this reference flies the Starlink mission. "
                     "The coast caveat is the thesis's (§6.8): 2093 s grows towards its 2500 s bound, so it says nothing about agreement. "
                     "The caption gives that bound, so it no longer contradicts §4.1's 2000 s, and says both flight rows are planned times, as the thesis caption does. "
                     "The last sentence (“These causes are shared…”) is unchanged. NSF_Paz_2018 is then cited nowhere and drops out of the bibliography. "
                     "Length: about the same as now."),
                rec="Apply the caption and the paragraph as shown.",
                edits=[("@@ER@@", CAP_OLD, CAP_NEW), ("@@ER@@", TXT_OLD, TXT_NEW)])])

block = "\nR26 = " + repr(R26).replace("'@@ER@@'", "ER") + "\n"
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24, R25]\n"
assert s.count(old) == 1
s = s.replace(old, block + old.replace("R25]", "R25, R26]"))
open(p, "w", encoding="utf-8").write(s)
print("added R26")
