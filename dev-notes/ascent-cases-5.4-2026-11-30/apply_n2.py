"""Apply card N-2 (the red statement on w_gamma, Section 5.4.4) to the thesis."""
import os
H = os.path.dirname(os.path.abspath(__file__))
R = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Implementation.tex"
p = open(os.path.join(H, "proposed_5_4.tex"), encoding="utf8").read()
new = p[p.index("%% CARD N-2"):].split("\n", 1)[1].strip()
old = (r"The objective is the penalized sum $J$ of Section~\ref{ssec:cost_function}, "
       r"\textcolor{red}{with the flight-path-angle weight lowered to $w_\gamma = 3$.}")
t = open(R, "rb").read().decode("utf8")
assert t.count(old) == 1
open(R, "wb").write(t.replace(old, new).encode("utf8"))
