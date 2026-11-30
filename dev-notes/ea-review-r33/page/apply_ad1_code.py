"""AD-1: extended_abstract.py takes the three functions and the save_pieces
docstring from sep_draft.py (CRLF kept)."""
import os
H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
src = raw.replace("\r\n", "\n")
draft = open(os.path.join(H, "sep_draft.py"), encoding="utf-8").read()


def block(text, name):
    i = text.index("def %s(" % name)
    j = text.find("\n\n\ndef ", i)
    return text[i:j if j > 0 else len(text)].rstrip("\n")


for name in ("save_pieces", "ea_reference_profile", "ea_gravity_turn", "ea_peg"):
    old = block(src, name)
    assert src.count(old) == 1, name
    src = src.replace(old, block(draft, name))
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n") if crlf else src)
print("code patched")
