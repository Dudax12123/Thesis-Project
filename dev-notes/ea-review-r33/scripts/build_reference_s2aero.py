"""Seed a PMP reference cache from a refined pmp_baseline archive into a NEW file (never the
tracked Tese/src/Output/pmp_reference.npz), then prove it loads under the configuration of
every case that reads the reference, each checked in a fresh process.

The code imported is the frozen worktree's, so the cache key is the one the batch flies with.
    build_reference.py --worktree W --archive A.npz --out REF.npz
    build_reference.py --worktree W --out REF.npz --check <case>      (internal)
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

DEPENDENT = ("show_ref_track", "show_ref_track_apollo", "show_seg_fixed_alt", "show_seg_opt_alt")

ap = argparse.ArgumentParser()
ap.add_argument("--worktree", required=True)
ap.add_argument("--archive")
ap.add_argument("--out", required=True)
ap.add_argument("--check")
ap.add_argument("--coast-ub", type=float, default=None,
                help="PMP coast bound PSO_UB[3] the archive was refined with; the dependent "
                     "cases must fly with the same --set PSO_UB")
args = ap.parse_args()
SRC = Path(args.worktree) / "Tese" / "src"
sys.path.insert(0, str(SRC))
OUT = Path(args.out)

import run_results_matrix as rm  # noqa: E402
from Input_File import simulation_parameters as sp  # noqa: E402

rm._apply(sp, rm.BASELINE)
# Stage-2 drag and pressure thrust (2026-10-25): part of the reference key when on.
S2AERO = {"STAGE2_DRAG": True, "THRUST_2_MODE": "pressure"}
rm._apply(sp, S2AERO)
COAST_UB = None
if args.coast_ub is not None:
    COAST_UB = list(sp.PSO_UB)
    COAST_UB[3] = args.coast_ub
if args.check:
    case = next(k for k in rm.build_matrix() if k["name"] == args.check)
    rm._apply(sp, case["overrides"])
    rm._apply(sp, S2AERO)
    rm._apply(sp, {"PMP_REFERENCE_CACHE": str(OUT)})
    if COAST_UB:
        rm._apply(sp, {"PSO_UB": COAST_UB})
    import Simulation.segment_reference as segref  # noqa: E402
    assert segref._abs_cache_path() == OUT, segref._abs_cache_path()
    loaded = segref._load_cache(OUT, segref._reference_input_key()) is not None
    with np.load(OUT, allow_pickle=False) as z:
        has_plan = "decision_vector" in z.files
    print(f"[build_reference] {args.check}: loads {loaded}, plan stored {has_plan}", flush=True)
    sys.exit(0 if loaded and has_plan else 3)

if OUT.exists():
    raise SystemExit(f"{OUT} exists; refusing to overwrite it")
ARCH = Path(args.archive)
if not ARCH.with_name(ARCH.stem + ".manifest.json").exists():
    raise SystemExit(f"{ARCH} has no manifest beside it, so its configuration cannot be checked")
rm._apply(sp, {"PMP_REFERENCE_CACHE": str(OUT)})
if COAST_UB:
    rm._apply(sp, {"PSO_UB": COAST_UB})
import Simulation.segment_reference as segref  # noqa: E402
tracked = (segref._project_root() / "Tese" / "src" / "Output" / "pmp_reference.npz").resolve()
if segref._abs_cache_path().resolve() == tracked:
    raise SystemExit("refusing to write the tracked reference")
segref.cache_from_archive(args.archive, verbose=True, allow_other_search=True)
bad = [case for case in DEPENDENT
       if subprocess.run([sys.executable, __file__, "--worktree", args.worktree, "--out", str(OUT),
                          "--check", case] + (["--coast-ub", str(args.coast_ub)] if COAST_UB else [])).returncode != 0]
if bad:
    print(f"[build_reference] FAILED for {bad}", flush=True)
    sys.exit(4)
print(f"[build_reference] {OUT} loads under all {len(DEPENDENT)} dependent cases", flush=True)
