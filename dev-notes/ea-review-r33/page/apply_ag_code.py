"""Apply one AG item's code patch from space_draft.PATCHED to extended_abstract.py (CRLF kept).
Usage: python apply_ag_code.py ea_segmented"""
import sys, os
sys.argv, name = sys.argv[:1], sys.argv[1]
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import space_draft as sd
P = sd.P
raw = open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
src = raw.replace("\r\n", "\n")
old = sd.func(name)
assert src.count(old) == 1
new = sd.patch(old, sd.PATCHED[name])
src = src.replace(old, new)
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n") if crlf else src)
print("patched", name)
