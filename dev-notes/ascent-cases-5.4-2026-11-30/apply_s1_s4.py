r"""Apply the approved cards S-1..S-4 of the Ascent Cases Redesign page to Thesis_Implementation.tex.

Lines 175-248 (at Overleaf dc32934) are replaced by the four blocks of proposed_5_4.tex, and the
sentence that S-2 moves into the common ascent is removed from current Case B (line 291).
CRLF line endings are kept. --dry prints what would change.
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

# guards: the range must still be what the page was built on
assert lines[174].startswith(r"\section{Ascent Cases}"), lines[174]
assert lines[247].startswith("Unless an ascent case states otherwise"), lines[247]
assert lines[249].startswith(r"\subsection{Ascent Case A: Segmented"), lines[249]

MOVED = (r" Along the endo-atmospheric arc the steering is shaped to limit aerodynamic loading, with a small,"
         r" ideally near-zero, angle of attack, and the gravity turn is a common way of flying it~\cite{Ulrich, Edberg, teofilatto2025trajectories}.")
i291 = 290
assert lines[i291].count(MOVED) == 1, "moved sentence not found once on line 291"

new_block = "\n\n".join(blocks[k] for k in ("S-1", "S-2", "S-3", "S-4")).split("\n")
out = lines[:174] + new_block + lines[248:]
# line 291 shifts by the change in length
shift = len(new_block) - (248 - 174)
j = i291 + shift
assert out[j].count(MOVED) == 1
out[j] = out[j].replace(MOVED, "")

if "--dry" in sys.argv:
    print("replace lines 175-248 (%d lines) with %d lines; old line 291 -> %d trimmed" % (74, len(new_block), j + 1))
    sys.exit()
open(F, "wb").write("\r\n".join(out).encode("utf8"))
print("written; old line 291 is now line", j + 1)
