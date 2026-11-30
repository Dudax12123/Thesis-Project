"""2026-10-25: archive the decided cards (AL-1, AL-2 implemented; seven rejected)."""
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()

DONE = {
    "AL-1": ("Implemented.", "Applied as proposed: the inner-loop sentence follows Figure 2 in ExtendedAbstract_imple.tex. Pushed as thesis d653a63."),
    "AL-2": ("Implemented.", "Applied as proposed: the figure writes the state in words, and only x and J remain as symbols. Pushed as thesis d653a63, code 9af3d0f."),
}
REJ = ["AF-3", "AF-4", "AG-5", "AG-6", "AH-5", "AH-6", "AI-1"]

for k, d in DONE.items():
    old = "'id': '%s', " % k
    assert s.count(old) == 1, k
    s = s.replace(old, old + "'superseded': True, 'done': %r, " % (d,))
for k in REJ:
    old = "'id': '%s', " % k
    assert s.count(old) == 1, k
    s = s.replace(old, old + "'rejected': True, 'done': ('Rejected.', 'Left as it is.'), ")
open(p, "w", encoding="utf-8").write(s)
print("archived", len(DONE) + len(REJ))
