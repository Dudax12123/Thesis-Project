"""Figures of the Chapter 5 draft of 2026-11-25, derived from two existing scripts.

The cumulative waterfall (arch_waterfall_A, _AB, _ABC; the full one is the existing arch_waterfall.png) and the
Ascent Case C flight (optimal_control_architecture.png). Each is the existing script run with only the rows or
labels changed, so the style cannot drift. Output goes to FIG_OUT, as for every figure script.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def derived(script, edits):
    with open(os.path.join(HERE, script), encoding="utf-8") as f:
        src = f.read()
    for old, new in edits:
        assert src.count(old) == 1, (script, old)
        src = src.replace(old, new)
    exec(compile(src, script, "exec"), {"__name__": "__main__", "__file__": os.path.join(HERE, script)})


for tag, n in (("A", 1), ("AB", 2), ("ABC", 3)):
    derived("fig_arch_waterfall.py", [
        ("for key, name, dfn, dv, nv in ARCH:", "for key, name, dfn, dv, nv in ARCH[:%d]:" % n),
        ('"arch_waterfall.png"', '"arch_waterfall_%s.png"' % tag),
    ])

derived("fig_pso_coast_architecture.py", [
    ('label="law")', 'label="optimal control")'),
    ('"pso_coast_architecture.png"', '"optimal_control_architecture.png"'),
])
