r"""Insert the approved card S-8 (Ascent Case D) before the summary subsection; keeps CRLF."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
F = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Implementation.tex"
lines = open(F, "rb").read().decode("utf8").split("\r\n")
prop = open(os.path.join(HERE, "proposed_5_4.tex"), encoding="utf8").read()
s8 = re.search(r"^%% CARD S-8 \| [^\n]*\n(.*?)(?=^%% CARD )", prop, re.S | re.M).group(1).strip("\n")
assert not any("ssec:model_study}" in l and l.startswith(r"\label") for l in lines)
b = [i for i, l in enumerate(lines) if l.startswith(r"\subsection{Summary of the Ascent Cases}")]
assert len(b) == 1
lines[b[0]:b[0]] = (s8 + "\n\n").split("\n")
open(F, "wb").write("\r\n".join(lines).encode("utf8"))
