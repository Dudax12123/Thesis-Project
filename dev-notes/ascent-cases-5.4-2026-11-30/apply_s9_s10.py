r"""Apply the approved cards S-9 (summary) and S-10 (Limitations bullets); keeps CRLF."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
F = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Implementation.tex"
CR = bytes([13, 10]).decode()
lines = open(F, "rb").read().decode("utf8").split(CR)
prop = open(os.path.join(HERE, "proposed_5_4.tex"), encoding="utf8").read()
blk = {m.group(1): m.group(2).strip().splitlines()
       for m in re.finditer(r"^%% CARD (\S+) \| [^\n]*\n(.*?)(?=^%% CARD |\Z)", prop, re.S | re.M)}
one = lambda s, a=0: [i for i, l in enumerate(lines) if i >= a and l.lstrip().startswith(s)][0]
# S-9 first (it lies below S-10)
a = one(r"\subsection{Summary of the Ascent Cases}")
b = one(r"\textcolor{red}{The four ascent cases are what", a) + 1
lines[a:b] = blk["S-9"]
a = one(r"\item The optimal-control law can only be used")
b = one(r"\item The engines can only burn at full thrust", a)
lines[a:b] = ["  " + l.strip() for l in blk["S-10"]]
i = one("Most of these limits are kept")
assert lines[i].endswith("Three need their own reason:"), lines[i]
lines[i] = lines[i].replace("Three need their own reason:", "Five need their own reason:")
open(F, "wb").write(CR.join(lines).encode("utf8"))
