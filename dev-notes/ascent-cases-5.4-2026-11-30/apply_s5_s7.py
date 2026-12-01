r"""Apply the approved cards S-5..S-7 of the Ascent Cases Redesign page to Thesis_Implementation.tex.

The old Case A (segmented), B (PSO coast), C (optimal control) and D (direct insertion) subsections,
from "\subsection{Ascent Case A: Segmented" up to the summary subsection, are replaced by the three
blocks of proposed_5_4.tex in the order A, B, C. CRLF line endings are kept. --dry prints the change.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
F = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Implementation.tex"
raw = open(F, "rb").read().decode("utf8")
assert "\r\n" in raw
lines = raw.split("\r\n")
prop = open(os.path.join(HERE, "proposed_5_4.tex"), encoding="utf8").read()
blocks = {m.group(1): m.group(2).strip("\n")
          for m in re.finditer(r"^%% CARD (\S+) \| [^\n]*\n(.*?)(?=^%% CARD |\Z)", prop, re.S | re.M)}

a = [i for i, l in enumerate(lines) if l.startswith(r"\subsection{Ascent Case A: Segmented")]
b = [i for i, l in enumerate(lines) if l.startswith(r"\subsection{Summary of the Ascent Cases}")]
assert len(a) == 1 and len(b) == 1 and a[0] < b[0]
a, b = a[0], b[0]
new_block = ("\n\n".join(blocks[k] for k in ("S-5", "S-6", "S-7")) + "\n\n").split("\n")
out = lines[:a] + new_block + lines[b:]
if "--dry" in sys.argv:
    print("replace lines %d-%d (%d lines) with %d lines" % (a + 1, b, b - a, len(new_block)))
    sys.exit()
open(F, "wb").write("\r\n".join(out).encode("utf8"))
print("written: lines %d-%d replaced by %d lines" % (a + 1, b, len(new_block)))
