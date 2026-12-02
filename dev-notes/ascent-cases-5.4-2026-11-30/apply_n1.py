"""Apply card N-1 (summary of the ascent cases, Section 5.4.7) to the thesis."""
import os
H = os.path.dirname(os.path.abspath(__file__))
R = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Implementation.tex"
p = open(os.path.join(H, "proposed_5_4.tex"), encoding="utf8").read()
new = p[p.index("%% CARD N-1"):p.index("%% CARD N-2")].split("\n", 1)[1].strip() + "\n"
raw = open(R, "rb").read().decode("utf8")
t = raw.replace("\r\n", "\n")
k = "\\subsection{Summary of the Ascent Cases}"
assert t.count(k) == 1 and t.rstrip().endswith("propellant left at insertion.}")
t = t[:t.index(k)] + new
open(R, "wb").write((t.replace("\n", "\r\n") if "\r\n" in raw else t).encode("utf8"))
