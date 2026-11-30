"""dev-notes/pmp_swarm_polish.py from the frozen worktree with the coast bound PSO_UB[3] set to
the first argument (seconds); the remaining arguments go to the polish unchanged. Pinned to the
E-cores at normal priority so it does not share a P-core with the batch's critical jobs.
    polish_coast_ub.py 2500 --case pmp_baseline --no-swarm --start ... --archive-out ... --tag ...
"""
import ctypes
import importlib.util
import sys
from pathlib import Path

if "c2000half_s3" in sys.argv:          # 2000 s refinements: first pass only (user, 6 Oct)
    print("half-step pass skipped: the 2000 s refinements use the first pass only")
    sys.exit(0)
k32 = ctypes.windll.kernel32
k32.SetProcessAffinityMask(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.c_size_t(0xFFFF0000))
WT = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project")
spec = importlib.util.spec_from_file_location("pmp_swarm_polish", WT / "dev-notes" / "pmp_swarm_polish.py")
psp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(psp)
import os
psp.sp.STAGE2_DRAG = os.environ.get("S2_DRAG", "0") == "1"
psp.sp.THRUST_2_MODE = os.environ.get("S2_THRUST", "vacuum")
# The drag-free swarm point is only the initial guess here.
psp.ENVIRONMENT_KEYS_DEFAULTED = ()
print("STAGE2_DRAG", psp.sp.STAGE2_DRAG, "THRUST_2_MODE", psp.sp.THRUST_2_MODE, flush=True)
ub = list(psp.sp.PSO_UB)
ub[3] = float(sys.argv[1])
psp.sp.PSO_UB = ub
# A case that carries its own PSO_UB (pmp_vacuum) would override the bound when main() applies
# its overrides, so the bound is set inside those overrides too.
_build_matrix = psp.rrm.build_matrix


def _build_matrix_with_bound():
    cases = _build_matrix()
    for case in cases:
        if "PSO_UB" in case["overrides"]:
            case["overrides"]["PSO_UB"] = list(ub)
    return cases


psp.rrm.build_matrix = _build_matrix_with_bound
sys.argv = [str(WT / "dev-notes" / "pmp_swarm_polish.py")] + sys.argv[2:]
psp.main()
