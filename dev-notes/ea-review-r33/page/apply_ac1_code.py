"""AC-1: extended_abstract.py gains save_pieces() and the three split functions
from split_draft.py (CRLF kept)."""
import os
H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
src = raw.replace("\r\n", "\n")
draft = open(os.path.join(H, "split_draft.py"), encoding="utf-8").read()


def block(text, name):
    i = text.index("def %s(" % name)
    j = text.find("\n\n\ndef ", i)
    return text[i:j if j > 0 else len(text)].rstrip("\n")


for name in ("ea_reference_profile", "ea_gravity_turn", "ea_peg"):
    old = block(src, name)
    assert src.count(old) == 1, name
    src = src.replace(old, block(draft, name))

helper = block(draft, "save_pieces")
anchor = "\n\n\ndef ea_reference_profile(cases):"
assert src.count(anchor) == 1
if "def save_pieces(" not in src:
    src = src.replace(anchor, "\n\n\n" + helper + anchor)
if "\nimport os\n" not in src:
    first = src.index("\nimport ")
    src = src[:first] + "\nimport os" + src[first:]
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n") if crlf else src)
print("code patched")
