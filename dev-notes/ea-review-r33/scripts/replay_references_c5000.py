"""Re-fly the three PMP references refined on 2026-10-25 -- the 750x1500 seed-3 swarms refined
with the coast up to 5000 s, first pass, Stage-2 drag and pressure thrust on -- through the live
repo's results-matrix harness, so each comes out as a standard matrix row (search cost,
extremal provenance). Adapted from Output/launch_20261006/replay_references.py.

build_matrix's stored extremals are swapped in memory for the refined decision vectors; nothing
tracked is edited.
    replay_references_c5000.py <out root>
"""
import json
import re
import sys
from pathlib import Path

WT = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project")
OUTPUT = WT / "Tese" / "src" / "Output"
POL = OUTPUT / "s2aero_c5000_20261025" / "pmp"
B750 = OUTPUT / "pmp_budget_750x1500"
UB = [1.0, 1.0, 1.0, 5000.0, 100.0, 100.0, 1.57]
NOTE = "coast <= 5000 s, first pass, Stage-2 drag + pressure thrust"
sys.path.insert(0, str(WT / "Tese" / "src"))
import numpy as np  # noqa: E402
import run_results_matrix as rrm  # noqa: E402


SEED = {}   # seed 3 for every reference (user, 2026-10-25); {"pmp_baseline": 4} re-flies the best-of-five


def extremal(case):
    seed = SEED.get(case, 3)
    log = (POL / ("%s_s%d.log" % (case, seed))).read_text(encoding="utf-8", errors="ignore")
    arch = Path(re.findall(r"archived best extremal of start0 \([\d.]+ kg\) to (.+\.npz)", log)[-1].strip())
    with np.load(arch, allow_pickle=True) as z:
        x = [float(v) for v in z["decision_vector"]]
    swarm = json.loads((B750 / case / ("seed_%d" % seed) / case / (case + ".json")).read_text(encoding="utf-8"))
    swarm = swarm.get("row", swarm)
    search = dict(n_evaluations=1125000, swarm_wall_clock_s=float(swarm["wall_clock_s"]),
                  refine_wall_clock_s=float(re.search(r"total wall time (\d+) s", log).group(1)),
                  tail_improvement_frac=float(swarm["pso_tail_improvement_frac"]),
                  note="750x1500 swarm (seed %d) + refinement (%s), offline" % (seed, NOTE))
    source = ("%s (seed %d, 750x1500 swarm + polish, %s)"
              % (arch.parent.relative_to(OUTPUT.parent).as_posix(), seed, NOTE))
    return dict(x=x, source=source, seed=seed, swarm_budget=[750, 1500], search=search)


_build = rrm.build_matrix


def build_with_references():
    cases = _build()
    for case in cases:
        if case["name"] in ("pmp_baseline", "pmp_vacuum", "pmp_norot"):
            case["extremal"] = extremal(case["name"])
            if "PSO_UB" in case["overrides"]:
                case["overrides"]["PSO_UB"] = list(UB)
    return cases


rrm.build_matrix = build_with_references
out = sys.argv[1]
for name in sys.argv[2:] or ("pmp_baseline", "pmp_vacuum", "pmp_norot"):
    sys.argv = ["run_results_matrix.py", "--case", name, "--budget", "250,1000",
                "--set", "PSO_UB=%s" % UB, "--set", "STAGE2_DRAG=True",
                "--set", "THRUST_2_MODE='pressure'", "--out", out]
    rrm.main()
