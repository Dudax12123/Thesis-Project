"""Replace a gravity-turn case of the Chapter 6 results set by its refined point (user, 2026-10-07:
gt_baseline, gt_norot, gt_sea_level_engine).

The refined flight (refine_law_recipe.py: the references' recipe from the swarm point, coast
<= 2000 s) supplies the trajectory and every result field. The swarm row it started from
supplies the convergence history (pso_*), and the search cost is recorded the way the
references record theirs: search_n_evaluations / search_wall_clock_s = swarm + refinement,
search_refine_wall_clock_s, search_tail_improvement_frac, search_note. The manifest gains a
"refined_from" entry. The swarm row is copied first to <set>_pre_gt_refine/<case>.
    adopt_refined_gt.py <chapter-6 set> <refined archive stem> [<case>, default gt_baseline]
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

SET, REF = Path(sys.argv[1]), Path(sys.argv[2])
CASE = sys.argv[3] if len(sys.argv) > 3 else "gt_baseline"
dst = SET / CASE
backup = SET.parent / (SET.name + "_pre_gt_refine") / CASE
if backup.exists():
    raise SystemExit("%s exists; refusing to overwrite the backup" % backup)
shutil.copytree(dst, backup)

stem = dst / CASE
row_s = json.loads(stem.with_suffix(".json").read_text(encoding="utf-8"))
row_r = json.loads(REF.with_suffix(".json").read_text(encoding="utf-8"))
man_r = json.loads(REF.with_name(REF.name + ".manifest.json").read_text(encoding="utf-8"))
with np.load(stem.with_suffix(".npz"), allow_pickle=True) as z:
    swarm = {k: z[k] for k in z.files}
with np.load(REF.with_suffix(".npz"), allow_pickle=True) as z:
    refined = {k: z[k] for k in z.files}

search = {
    "search_n_evaluations": int(row_s["n_evaluations"]) + int(row_r["n_evaluations"]),
    "search_wall_clock_s": float(row_s["wall_clock_s"]) + float(row_r["wall_clock_s"]),
    "search_refine_wall_clock_s": float(row_r["wall_clock_s"]),
    "search_tail_improvement_frac": float(row_s["pso_tail_improvement_frac"]),
    "search_note": "250x1000 swarm + refinement (the references' recipe, coast <= 5000 s, Stage-2 drag + pressure thrust), offline",
}
row = dict(row_r)
row.update({"case": CASE, "label": row_s.get("label", row_r.get("label"))})
row.update({k: row_s[k] for k in ("pso_gbest_first", "pso_gbest_last", "pso_generations",
                                  "pso_tail_improvement_frac") if k in row_s})
row.update(search)

arrays = dict(refined)
for k in ("pso_gen", "pso_gbest"):
    arrays[k] = swarm[k]
for k, v in search.items():
    arrays[k] = np.asarray(v)

man = dict(man_r)
man["refined_from"] = {
    "date": datetime.now().isoformat(timespec="seconds"),
    "decision": "user, 2026-10-25: refined with Stage-2 drag and pressure thrust, coast bound 5000 s",
    "swarm_row": str(backup),
    "swarm_decision_vector": [float(v) for v in swarm["decision_vector"]],
    "swarm_prop_remaining_kg": row_s["prop_remaining_kg"],
    "swarm_J_prime": row_s["J_prime"],
    "method": "Levenberg-Marquardt on the three orbit conditions in (D1, Dc, D3) at fixed gamma_p, "
              "continuation in gamma_p (0.0005 rad, then 0.00025); coast free below its 5000 s bound, "
              "the kick then solved in its place (Output/launch_20261006/refine_law_recipe.py)",
    "refined_archive": str(REF),
}

np.savez(stem.with_suffix(".npz"), **arrays)
stem.with_suffix(".json").write_text(json.dumps(row, indent=1), encoding="utf-8")
stem.with_name(CASE + ".manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
print(CASE + ": %.1f -> %.1f kg, J' %.6f -> %.6f; backup in %s"
      % (row_s["prop_remaining_kg"], row["prop_remaining_kg"], row_s["J_prime"], row["J_prime"], backup))
