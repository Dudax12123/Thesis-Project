"""S-1: move the approved draft ea_vacuum_coast_bound into extended_abstract.py, keeping CRLF."""
import os

H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
assert "\r\n" in raw
src = raw.replace("\r\n", "\n")

draft = open(os.path.join(H, "draft_coast_bound.py"), encoding="utf-8").read()
func = draft[draft.index("def ea_vacuum_coast_bound(cases):"):draft.index("\n\nea_vacuum_coast_bound(cases)")]
REPL = [
    ('    """The drag-free reference at the 2000 s and 3500 s coast bounds, altitude\n'
     '    against downrange, in one column: the chapter\'s figure with its legend moved\n'
     '    below the axes and the downrange in thousands of kilometres."""\n',
     '    """The drag-free reference at the 2000 s and 3500 s coast bounds, altitude\n'
     '    against downrange, in one column (review S-1, 2026-10-24): the chapter\'s\n'
     '    fig:vacuum_coast_bound with its legend moved below the axes, the downrange\n'
     '    in thousands of kilometres, and the lowest-point label between the curves.\n'
     '    """\n'
     '    from . import _data\n\n'),
    ('    if missing:\n        print("missing", missing)\n        return None\n',
     '    if missing:\n        return _skip("ea vacuum coast bound", missing)\n'),
]
for old, new in REPL:
    assert func.count(old) == 1, old
    func = func.replace(old, new)

old = "\n\nFIGURES = [ea_reference_profile, ea_gravity_turn, ea_peg, ea_segmented]\n"
assert src.count(old) == 1
src = src.replace(old, "\n\n" + func + "\n\nFIGURES = [ea_reference_profile, ea_vacuum_coast_bound, ea_gravity_turn, ea_peg,\n           ea_segmented]\n")
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n"))
print("added ea_vacuum_coast_bound")
