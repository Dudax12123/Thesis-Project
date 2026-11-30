"""Q-1: apply the approved draft (draft_ref_pitch.py's replacements) to extended_abstract.py, keeping CRLF."""
import os
import runpy

H = os.path.dirname(os.path.abspath(__file__))
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\extended_abstract.py"
raw = open(P, encoding="utf-8", newline="").read()
assert "\r\n" in raw
src = raw.replace("\r\n", "\n")

# the same replacements the approved draft made, minus the draft-only ones
draft = open(os.path.join(H, "draft_ref_pitch.py"), encoding="utf-8").read()
ns = {}
block = draft[draft.index("REPL = ["):draft.index("for old, new in REPL:")]
exec(block, ns)
repl = [(o, n) for o, n in ns["REPL"] if "draft_ea_reference_profile" not in n]
repl = [(o, n.replace('    print("tangent fit RMS %.3f deg" % rms)\n', "")) for o, n in repl]
repl += [
    ('    """The atmospheric reference against time, in one column (review F-2, second pass).\n\n'
     '    The chapter\'s panel (a): altitude, flight-path angle, thrust acceleration,\n'
     '    dynamic pressure and Mach on five parallel y-axes over one compressed time\n'
     '    axis.',
     '    """The atmospheric reference against time, in one column (review F-2, second pass).\n\n'
     '    The chapter\'s panel (a): altitude, flight-path angle, thrust acceleration,\n'
     '    dynamic pressure and the second-stage pitch on five parallel y-axes over one\n'
     '    compressed time axis. The pitch replaces the chapter\'s Mach (review Q-1,\n'
     '    2026-10-23) and is drawn over the second-stage burns only, where it differs\n'
     '    from gamma; the linear-tangent law fitted to the first burn (sec63._tangent_fit,\n'
     '    as in fig:reference_tangent_fit) is dashed over it.'),
]
for old, new in repl:
    assert src.count(old) == 1, old
    src = src.replace(old, new)
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n"))
print("patched", len(repl), "replacements")
