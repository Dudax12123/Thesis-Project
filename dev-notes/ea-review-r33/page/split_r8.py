"""Turn the current R8 block into R9 (fresh ids P-*), and restore the answered R8 (N-1..N-4) from add_r8.py."""
import os
import re

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
i, j = s.index("\nR8_NOTE = "), s.index("\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8]\n")
cur = s[i:j]

# --- the new proposal becomes R9 ---------------------------------------------------------
r9 = cur.replace("R8_NOTE", "R9_NOTE").replace("R8_MAP", "R9_MAP").replace("\nR8 = dict(", "\nR9 = dict(")
r9 = r9.replace('id="R8", title="8. One figure for each comparison study in §4"',
                'id="R9", title="9. One figure for each comparison study in §4"')
r9 = r9.replace(('ask=("About chapter 4 - Results and Discussion: I think we should add more figures to show results. Which ones do you think we should add "\n'
                 '         "from the thesis? Then: do you think it is possible'), 'ask=("Do you think it is possible')
r9 = r9.replace('"guidance laws cases? Is every', '"guidance laws cases. Is every')
# drop the items the user rejected in request 8 (arc structure; budget and ranking)
for iid in ("N-1", "N-4"):
    a = r9.index(f'        dict(\n            id="{iid}"')
    b = r9.index("        dict(\n", a + 10)
    r9 = r9[:a] + r9[b:]
r9 = r9.replace('id="N-0"', 'id="P-0"').replace('id="N-2"', 'id="P-1"').replace('id="N-3"', 'id="P-2"').replace('id="N-5"', 'id="P-3"')
r9 = r9.replace("(N-2)", "(P-1)").replace("(N-3)", "(P-2)").replace("see N-5", "see P-3")
r9 = r9.replace("None: N-2 (a)", "None: P-1 (a)").replace("None: N-2 (b)", "None: P-1 (b)").replace("None: N-2 (c)", "None: P-1 (c)")
r9 = r9.replace("None: N-3", "None: P-2").replace("(see N-5)", "(see P-3)")
r9 = r9.replace('<td class="chg">Table 1 only: N-1</td>',
                "<td>Table 1 only: you rejected the arc structure, ΔV budget and ranking figures (N-1, N-3, N-4)</td>")
r9 = r9.replace(("one for the three gravity-turn factors (P-1), "
                 "\"\n                 \"one for both PEG factors (P-2), and the arc structure for the comparison of all cases (N-1)."),
                "one for the three gravity-turn factors (P-1) \"\n                 \"and one for both PEG factors (P-2).")
r9 = r9.replace("Together the three figures add about one and a half columns",
                "The comparison of all cases mixes the laws you excluded and stays as Table 1, since you rejected its figures. Together the two figures add about one and a quarter columns")
r9 = r9.replace("N-1 to N-3 are the figures.", "P-1 and P-2 are the figures.")
r9 = r9.replace("Every comparison study is in the abstract; four have no figure", "Every comparison study is in the abstract; five have no figure")

# --- the answered R8, rebuilt from add_r8.py with the decisions ------------------------------
src = open(os.path.join(H, "add_r8.py"), encoding="utf-8").read()
r8 = src[src.index("\nR8_NOTE = "):src.index("\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8]\n")]
r8 = r8.replace("R8_NOTE", "R8A_NOTE")
rej = 'rejected=True, done=("Rejected.", "Your decision on the page, 2026-10-23."), '
for iid in ("N-1", "N-3", "N-4"):
    r8 = r8.replace(f'id="{iid}", ', f'id="{iid}", {rej}', 1)
r8 = r8.replace('id="N-2", ', 'id="N-2", done=("Superseded.", "Replaced by P-2 in request 9, which adds the no-atmosphere flight."), ', 1)

s = s[:i] + r8 + r9 + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9]\n" + s[j + len("\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8]\n"):]
open(p, "w", encoding="utf-8").write(s)
print("ids:", re.findall(r'id="([NP]-\d)"', s))
