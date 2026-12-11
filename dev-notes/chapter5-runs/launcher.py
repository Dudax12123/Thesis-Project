"""Scheduler of the Chapter 5 run set (README.md beside this file).

    launcher.py                 dry run: print every job and check the paths; starts nothing
    launcher.py --test          the same graph at token budget, into ./test_run
    launcher.py --go            the production batch
    --only A_,C_cpr             cases whose name contains one of these substrings
    --seeds 1,2,3,4,42          every C/D swarm at each of these seeds (default: SEED below,
                                one seed per case, batch 1's best; user, 2026-12-11)
    --lm-refine                 also run the separate C/D refinement after each swarm

Jobs: every A, B and D6 case once (D6: grid + Brent, no seed); every other C and D case as one
swarm per seed (D3, a direct swarm, reads PSO_DIRECT_SEED). Each swarm ends in the
in-run SLSQP polish; with --lm-refine a C or D swarm is also followed by the Levenberg-Marquardt
refinement (first pass, retried once with --max-nfev 1200) and the half-step pass. A finished job
(its manifest exists) is skipped, so the batch can be restarted. At most 8 jobs have a P-core
each and 16 share the E-cores; freed P-cores go to the next job. Run it under pythonw from the
frozen worktree (README.md). Logs, status.json and pids.csv go to <root>/_launch.
"""
import argparse
import csv
import ctypes
import datetime
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

PY = r"C:\Users\eduar\miniforge3\envs\pygmo-env\python.exe"
MAIN = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project")
HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1]                      # the checkout this launcher belongs to
SCRIPT = CODE / "Tese" / "src" / "run_results_matrix.py"
POLISH = CODE / "dev-notes" / "pmp_swarm_polish.py"

ap = argparse.ArgumentParser()
ap.add_argument("--go", action="store_true")
ap.add_argument("--test", action="store_true")
ap.add_argument("--only", default="")
ap.add_argument("--seeds", default="")
# Each swarm runs all its generations and ends in one in-run SLSQP polish (BASELINE_CH5,
# 2026-12-06); the separate Levenberg-Marquardt refinement of C and D runs only on request.
ap.add_argument("--lm-refine", action="store_true")
ap.add_argument("--root", default=None)
ARGS = ap.parse_args()
TEST = ARGS.test
ROOT = Path(ARGS.root) if ARGS.root else (HERE / "test_run" if TEST
                                          else MAIN / "Tese" / "src" / "Output" / "chapter5")
# One seed per C/D swarm, batch 1's best (user, 2026-12-11; batch2-plan §1.1). D4 takes its
# comparator C_bilinear_tangent's, D5 D2's; A, B and D3 fly 42 (PSO_SEED, PSO_DIRECT_SEED).
SEED = {"C_gravity_turn": 1, "C_cpr": 4, "C_linear_tangent": 42, "C_bilinear_tangent": 4,
        "C_exp_shooting": 1, "D1_rotation": 42, "D2_no_atmosphere": 42,
        "D3_stage2_pitchover": 42, "D4_load_limit": 4, "D5_vacuum_floor": 42}
FORCED = [int(s) for s in ARGS.seeds.split(",") if s]


def seeds_of(case):
    return FORCED or [SEED[case]]
BUDGET = ["--smoke"] if TEST else []        # production budgets are the suite's own
POLL = 5 if TEST else 30
STATE = ROOT / "_launch"

LAWS = ["gravity_turn", "cpr", "linear_tangent", "bilinear_tangent", "exp_shooting"]
AB = [p + "_" + l for p in "AB" for l in LAWS + ["apollo", "peg_new"]]
CD = (["C_" + l for l in LAWS]
      + ["D1_rotation", "D2_no_atmosphere", "D3_stage2_pitchover", "D4_load_limit",
         "D5_vacuum_floor"])
AB += ["D6_fairing_q", "D6_fairing_flux"]   # grid + Brent: one run each, as B_peg_new
# The Levenberg-Marquardt refinement takes indirect_pmp cases only; D3 is a direct swarm.
# D4 and D5 neither: the refinement knows nothing of their path limits.
PMP = [c for c in CD if c not in ("D3_stage2_pitchover", "D4_load_limit", "D5_vacuum_floor")]
WANT = [s for s in ARGS.only.split(",") if s]
if WANT:
    AB = [c for c in AB if any(s in c for s in WANT)]
    CD = [c for c in CD if any(s in c for s in WANT)]

N_P, N_E = 8, 16                            # i9-14900HX: logical 0-15 P-cores, 16-31 E-cores
E_MASK = sum(1 << i for i in range(16, 32))
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", OPENBLAS_NUM_THREADS="1",
           OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
FLAGS = 0x08000000 | 0x00000200             # no window, own process group
K32 = ctypes.windll.kernel32
K32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
K32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def log(text):
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "launcher.log", "a", encoding="utf-8") as fh:
        fh.write(f"{now()} {text}\n")
    if TEST:
        print(now(), text, flush=True)


class Job:
    def __init__(self, name, prio, cmd, done, then=None):
        self.name, self.prio, self.cmd, self.done, self.then = name, prio, cmd, done, then
        self.proc = self.core = self.rc = self.started = self.ended = None


def manifest(root, case):
    """The archive of a finished run: its manifest is written last."""
    hits = sorted(Path(root).glob(f"**/{case}.manifest.json"), key=lambda p: p.stat().st_mtime)
    return hits[-1].with_name(f"{case}.npz") if hits else None


def harness(case):
    return [PY, "-u", str(SCRIPT), "--suite", "chapter5", "--case", case] + BUDGET


def single(case):
    return Job(case, 10, harness(case) + ["--out", str(ROOT)],
               lambda: manifest(ROOT / case, case))


def swarm(case, seed):
    d = ROOT / "_swarms" / case / f"seed_{seed}"
    return Job(f"{case}_s{seed}_swarm", 100 - seeds_of(case).index(seed),
               # PSO_SEED seeds the PMP swarm, PSO_DIRECT_SEED D3's direct one.
               harness(case) + ["--set", f"PSO_SEED={seed}", "--set", f"PSO_DIRECT_SEED={seed}",
                                "--out", str(d)],
               lambda: manifest(d, case),
               lambda a: ([refine(case, seed, a, "first")]
                          if a and ARGS.lm_refine and case in PMP else []))


def refine(case, seed, start, stage):
    """stage: first -> half, or first -> retry -> half."""
    d = ROOT / "_refined" / case / f"seed_{seed}_{stage}"
    extra = {"first": [], "retry": ["--max-nfev", "1200"], "half": ["--step", "0.00025"]}[stage]

    def then(a):
        if stage == "half":
            return []
        if a:
            return [refine(case, seed, a, "half")]
        return [refine(case, seed, start, "retry")] if stage == "first" else []
    if TEST:
        extra = extra + ["--span", "0.001", "--max-nfev", "3", "--max-nfev-cont", "3"]
    return Job(f"{case}_s{seed}_{stage}", 200, [
        PY, "-u", str(POLISH), "--suite", "chapter5", "--case", case, "--no-swarm",
        "--start", str(start), "--archive-out", str(d), "--tag", f"s{seed}_{stage}"] + extra,
        lambda: manifest(d, case), then)


def set_core(job, k):
    h = ctypes.c_void_p(int(job.proc._handle))
    K32.SetProcessAffinityMask(h, E_MASK if k is None else 0b11 << (2 * k))
    K32.SetPriorityClass(h, 0x4000 if k is None else 0x20)
    job.core = k


def assign(running):
    top = sorted(running, key=lambda j: -j.prio)[:N_P]
    for j in running:
        if j.core is not None and j not in top:
            set_core(j, None)
    free = [k for k in range(N_P) if k not in {j.core for j in running}]
    for j in top:
        if j.core is None and free:
            set_core(j, free.pop(0))


def start(job):
    job.started = now()
    with open(STATE / f"{job.name}.log", "ab") as out:
        job.proc = subprocess.Popen(job.cmd, cwd=str(CODE), env=ENV, stdout=out,
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                    creationflags=FLAGS)
    set_core(job, None)
    with open(STATE / "pids.csv", "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow([job.name, job.proc.pid, job.started])
    log(f"started {job.name}: pid {job.proc.pid}")


def status(jobs, waiting):
    rows = [dict(job=j.name, pid=j.proc.pid if j.proc else None, rc=j.rc, core=j.core,
                 started=j.started, ended=j.ended) for j in jobs]
    tmp = STATE / "status.json.tmp"
    tmp.write_text(json.dumps({"updated": now(), "waiting": [j.name for j in waiting],
                               "jobs": rows}, indent=1), encoding="utf-8")
    os.replace(tmp, STATE / "status.json")


def git(*a):
    return subprocess.run(["git", "-C", str(CODE), *a], capture_output=True, text=True).stdout.strip()


def main():
    queue = [swarm(c, s) for c in CD for s in seeds_of(c)] + [single(c) for c in AB]
    if not (ARGS.go or TEST):
        for j in queue:
            print(("DONE  " if j.done() else "      ") + subprocess.list2cmdline(j.cmd))
        n_sw = sum(len(seeds_of(c)) for c in CD)
        print(f"\n{len(queue)} jobs ({len(AB)} A/B/D6, {n_sw} C/D swarms + their "
              f"refinements) into {ROOT}\ncode {CODE} at {git('rev-parse', '--short', 'HEAD')}, "
              f"{'DIRTY' if git('status', '--porcelain') else 'clean'}\nDry run: nothing started.")
        return
    if ARGS.go and git("status", "--porcelain"):
        raise SystemExit("--go needs a clean frozen worktree (see README.md)")
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "pids.csv", "a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow(["launcher", os.getpid(), now()])
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)     # keep awake
    log(f"launcher pid {os.getpid()}; code {CODE} at {git('rev-parse', 'HEAD')}; {len(queue)} jobs")
    jobs, running = [], []
    while queue or running:
        queue.sort(key=lambda j: -j.prio)
        while queue and len(running) < N_P + N_E:
            job = queue.pop(0)
            jobs.append(job)
            if job.done():
                job.rc = 0
                log(f"skipped {job.name}: archived")
                queue += job.then(job.done()) if job.then else []
                queue.sort(key=lambda j: -j.prio)
                continue
            start(job)
            running.append(job)
        try:
            assign(running)
            status(jobs, queue)
        except Exception:
            log("scheduler error (continuing)\n" + traceback.format_exc())
        if running:
            time.sleep(POLL)
        for job in list(running):
            rc = job.proc.poll()
            if rc is None:
                continue
            running.remove(job)
            job.rc, job.ended, job.core = rc, now(), None
            arch = job.done() if rc == 0 else None
            log(f"exited {job.name}: rc {rc}, {'archived' if arch else 'NOTHING ARCHIVED'}")
            if job.then:
                queue += job.then(arch)
    status(jobs, queue)
    log(f"all jobs done; nothing archived by: {[j.name for j in jobs if not j.done()] or 'none'}")
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        if ARGS.go or TEST:
            log("LAUNCHER STOPPED\n" + traceback.format_exc())
        raise
