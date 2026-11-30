"""P-3: the rotation study's three further findings in §4.2 (thesis §6.2 Discussion), after the non-rotating sentence."""
import os

p = os.path.join(r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract", "ExtendedAbstract_resul.tex")
old = r"""so its shortfall barely moves (Figure~\ref{fig:gt_factors}b); with constant sea-level thrust and specific impulse it keeps \qty{2.99}{\tonne} less,"""
new = r"""so its shortfall barely moves (Figure~\ref{fig:gt_factors}b).
%
The terms along the path change the trajectory little: the Coriolis acceleration, up to \qty{0.84}{\m\per\s\squared}, does no work, and the centrifugal work is \qty{5}{\m\per\s}.
%
The launch-site credit is that of a launch due east, optimistic by about \qty{129}{\m\per\s} for the mission's \ang{44.98} azimuth, and the cross-plane force reaches \qty{18}{\kilo\newton}, which the planar model computes but cannot act on.
%
With constant sea-level thrust and specific impulse the gravity turn keeps \qty{2.99}{\tonne} less,"""
raw = open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
o, n = (old, new.replace("\n", "\r\n")) if crlf else (old, new)
assert raw.count(o) == 1
open(p, "w", encoding="utf-8", newline="").write(raw.replace(o, n))
print("applied, crlf:", crlf)
