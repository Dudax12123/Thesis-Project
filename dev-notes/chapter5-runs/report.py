"""Chapter 5 results report: one HTML page with every finished run's results and figures.

    report.py            build once from the archives finished so far
    report.py --watch    rebuild whenever a run finishes; exits after the launcher has gone

Output: Tese/src/Output_Plots/chapter5_report/chapter5_results.html, with its figures beside it
(cards/ and groups/). CH5_BATCH=1 rebuilds the first batch's report, in the ..._batch1_20261210
folders (see BATCHES). Every figure comes from the project's plot library: the run card
(Plots/results_figures/run_card) for each run, and the Archive/compare overlays (trajectory,
angles, losses, propellant, swarm convergence) for each group: Case A, Case B, the best seed of
each C law, D1 and D2 against C_gravity_turn, D3 against B_gravity_turn (batch 2), and the
seeds of every C and D case.

Batch 2 (2026-12-11) differs in its decision vectors: the kick's lower bound is 1.45 rad; a
steered first stage (C) flies no kick, so its gamma_p is pinned at pi/2 and C_cpr gains its
initial pitch theta_0; D2 has its own box; D3 is B_gravity_turn's direct swarm plus delta_2,
the second pitch-over at Stage-2 ignition.

The plot code is imported from the frozen worktree the batch runs from, so it is the code
that flew the runs. The page reloads itself every five minutes.
"""
import argparse
import csv
import datetime
import html
import json
import math
import os
import re
import sys
import time
import traceback
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

MAIN = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project")
_SRC = MAIN / "Tese" / "src"
# Two batches (2026-12-11). The first is kept as flown, under its own name; the second is
# flown into the plain names. CH5_BATCH picks one (default: the second). Each batch reads
# the plot code from the frozen worktree that flew it.
# Batch 2 flies from its own frozen worktree (2026-12-11).
BATCHES = {
    "1": {"code": Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-final"),
          "root": _SRC / "Output" / "chapter5_batch1_20261210",
          "out": _SRC / "Output_Plots" / "chapter5_report_batch1_20261210"},
    "2": {"code": Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-batch2"),
          "root": _SRC / "Output" / "chapter5",
          "out": _SRC / "Output_Plots" / "chapter5_report"},
}
BATCH = os.environ.get("CH5_BATCH", "2")
if BATCH not in BATCHES:
    raise SystemExit(f"CH5_BATCH={BATCH!r}: expected one of {sorted(BATCHES)}")
WT = BATCHES[BATCH]["code"]
sys.path.insert(0, str(WT / "Tese" / "src"))

import numpy as np                                            # noqa: E402

ROOT = BATCHES[BATCH]["root"]
LAUNCH = ROOT / "_launch"
OUT = BATCHES[BATCH]["out"]
PAGE = OUT / "chapter5_results.html"
LOG = OUT / "report.log"

LAWS = ["gravity_turn", "cpr", "linear_tangent", "bilinear_tangent", "exp_shooting"]
A = ["A_" + l for l in LAWS + ["apollo", "peg_new"]]
B = ["B_" + l for l in LAWS + ["apollo", "peg_new"]]
C = ["C_" + l for l in LAWS]
D_MODEL = ["D1_rotation", "D2_no_atmosphere"]       # the model study on C_gravity_turn
D3 = "D3_stage2_pitchover"                           # batch 2: B_gravity_turn plus a second pitch-over
D4, D5 = "D4_load_limit", "D5_vacuum_floor"         # batch 2: a q*alpha limit, a terrain floor
D6 = ["D6_fairing_q", "D6_fairing_flux"]            # batch 2: B_peg_new under two fairing rules
D = D_MODEL + ([D3, D4, D5] if BATCH == "2" else [])
D_SINGLE = D6 if BATCH == "2" else []                # grid + Brent: one run each, as Case B
# Batch 1 flew five seeds per C/D case; batch 2 one, batch 1's best (user, 2026-12-11).
if BATCH == "1":
    SEEDS_OF = {c: [1, 2, 3, 4, 42] for c in C + D}
else:
    SEEDS_OF = {"C_gravity_turn": [1], "C_cpr": [4], "C_linear_tangent": [42],
                "C_bilinear_tangent": [4], "C_exp_shooting": [1], "D1_rotation": [42],
                "D2_no_atmosphere": [42], D3: [42], D4: [4], D5: [42]}
N_RUNS = len(A) + len(B) + len(D_SINGLE) + sum(len(SEEDS_OF[c]) for c in C + D)   # 49; 26
# The grid's kick range (DIRECT_GRID_GAMMA_P_BOUNDS): 1.45 rad from batch 2, where the kick is held.
_GP = (1.5, 1.57) if BATCH == "1" else (1.45, 1.57)
GRID = {"B_gravity_turn": [_GP, (50.0, 100.0)], "B_apollo": [_GP, (50.0, 100.0)], "B_peg_new": [_GP],
        **{c: [_GP] for c in D_SINGLE}}
CONST = {"gravity_turn": [], "cpr": ["rate"], "linear_tangent": ["θi", "θf"],
         "bilinear_tangent": ["θi", "θf", "η"], "exp_shooting": ["a", "b"], "apollo": [], "peg_new": []}
# Case C's first-stage constants. From batch 2 a steered first stage flies no kick (gamma_p pinned
# at pi/2), and cpr gains its initial pitch: c1 = [theta_0, theta_dot].
CONST_C = dict(CONST, cpr=["θ0", "rate"]) if BATCH == "2" else CONST
# Trajectories per swarm: A, B and D3 (direct, coast) at 250 x 1000; C, D1 and D2 (PMP) at 750 x 1500.
SWARM_TRAJ = {"AB": 250 * 1001, "CD": 750 * 1501}
if BATCH == "1":
    FINDINGS = {
        "B_gravity_turn": "Finding (T95): two variables for three insertion conditions; the search meets altitude "
                          "and speed and misses γ. Not an orbit. A circularisation burn is open (thesis coordinator).",
        "B_cpr": "Finding (T91): the law never pitches below the horizon, so the burn ends still climbing. "
                 "Orbit, but not the 280 km circle. A circularisation burn is open (thesis coordinator). "
                 "The pitch rate sits on its 1°/s bound: the pitch reaches the horizon 28.5 s after Stage-2 "
                 "ignition and the law's clamp holds it there for 243 of the 272 s burn. The clamp is removed from "
                 "the law since 2026-12-10 (T105); A_cpr, B_cpr and C_cpr are to be re-flown.",
        "A_apollo": "Flag (T100): 13.6 m low against its 10 m tolerance. No swarm particle met it and SLSQP stalled "
                    "at -16 m, so the swarm point is kept. Circular at 279.986 km; the trim closes it for 0.1 kg.",
    }
else:
    FINDINGS = {
        "B_gravity_turn": "Finding (T95): with α = 0 in Stage 2 the turn rate vanishes as the speed nears circular, "
                          "so the kick alone sets where the gravity turn levels off: near 200 km (199.8 km, "
                          "measured 2026-12-10). At 280 km it reaches circular speed still climbing. Not an orbit. "
                          "D3 adds a second pitch-over at Stage-2 ignition (Case D).",
    }
# A seed whose kick ends on a bound of its box. Batch 1: the lower bound only, for the reasons below.
if BATCH == "1":
    BOUND_SIDES = ("lower",)
    BOUND_NOTE = "{case}: seeds {seeds} end on the kick's lower bound, γp = 1.5 rad = 85.94° (flag T101). {why}"
    _PITCH_FIRST = ("Finding: the law commands its own pitch from the kick on, well below the velocity, so the thrust "
                    "starts 16–28° below it; a lower γp would do part of that turn inside the instantaneous kick, "
                    "which costs nothing. Reported as is; Case C is not re-flown.")
    BOUND_WHY = {
        ("C_linear_tangent", "lower"): _PITCH_FIRST,
        ("C_bilinear_tangent", "lower"): _PITCH_FIRST,
        ("C_exp_shooting", "lower"): _PITCH_FIRST,
        ("C_cpr", "lower"): ("Finding: the law starts its pitch at γp and wants a bigger kick to start its pitch-over "
                             "sooner, a turn the instantaneous kick gives for free. Reported as is; Case C is not "
                             "re-flown."),
        ("D2_no_atmosphere", "lower"): ("Without drag the gravity turn wants a flatter take-off (T99). D2 re-fly "
                                        "planned with a wider kick range, not run."),
    }
else:
    BOUND_SIDES = ("lower", "upper")
    BOUND_NOTE = "{case}: seeds {seeds} end on the kick's {side} bound, γp = {val:.3f} rad = {deg:.2f}°. {why}"
    BOUND_WHY = {
        ("D2_no_atmosphere", "upper"): ("Set on purpose (batch-2 plan): D2's upper limit, 1.45 rad held, shuts out "
                                        "the short-coast family (1.4596 rad held) that held three of batch 1's five "
                                        "seeds. Its lower limit, 1.35 rad, sits just under the held pitch below "
                                        "which Stage 1 hits the ground in vacuum (about 1.358 rad)."),
    }
D3_NOTE = ("D3 is B_gravity_turn with a second pitch-over at Stage-2 ignition: the thrust is held at the flight-path "
           "angle at ignition plus δ2 (δ2 from −45° to 0°) until the flight path turns onto it, then α = 0. Stage 2 "
           "pushes at about 1 g at 3.2 km/s, so the path closes on the held pitch with a time constant of 185–330 s "
           "against a 273 s burn: a large pitch-down is held for the whole burn, a constant-pitch burn rather than a "
           "gravity turn. Measured beforehand: δ2 ≈ −30.5° levels at 280 km with 17 937 kg left (flag T95).")
if BATCH == "1":
    SIZES = ("(A, B)", "(C, D)")
    B_CAPTION = ("Overlays of the Case B laws, each curve to its insertion. B_gravity_turn reaches no orbit "
                 "(suborbital, hatched); B_cpr's legend gives the orbit it reaches instead of the 280 km circle.")
    D_TITLE = "Case D: model study on C_gravity_turn"
else:
    SIZES = ("(A, B, D3)", "(C, D1, D2)")
    B_CAPTION = ("Overlays of the Case B laws, each curve to its insertion. A run that reaches no orbit is "
                 "hatched as suborbital (B_gravity_turn, T95); one that reaches another orbit than the 280 km "
                 "circle gives it in its legend.")
    D_TITLE = ("Case D: model study on C_gravity_turn (D1, D2), a second pitch-over (D3), a load limit (D4), "
               "a terrain floor (D5) and the fairing rules (D6)")
D4_NOTE = ("D4 is C_bilinear_tangent with the peak q·α of the powered flight held to 168 kPa·deg, the rule of thumb "
           "quoted by Edberg and Costa (2022, p. 575): a constraint of the search (swarm penalty, SLSQP inequality), "
           "not a clamp on α, so the law flies unchanged and the search picks constants that respect it. Batch 1's "
           "C_bilinear_tangent flew 7.5× the limit. Measured beforehand with a PEG second stage: the bilinear can fly "
           "close to a gravity turn under the limit (19.1 t against the gravity turn's 18.9 t); the linear tangent "
           "cannot (~6 t lost), which is why D4 flies the bilinear.")
D5_NOTE = ("D5 is D2 with a terrain floor: once the flight has climbed through 10 km (Everest 8.85 km) it never "
           "comes back below it, a constraint of the search like D4's. Batch 1's best D2 seed coasted down to "
           "0.66 km; from that point the floor cost 19 kg.")
D6_NOTE = ("D6 flies B_peg_new under the two other fairing rules; the third, the 65 km crossing, is B_peg_new itself. "
           "Each threshold is crossed downward: dynamic pressure below 1 000 Pa (D6_fairing_q) or the free-molecular "
           "heating ½ρv³ below 1 135 W/m² (D6_fairing_flux).")
FLOOR_NOTE = ("{case}: the coast comes down to the floor, lowest point {h:.3f} km after MECO; the floor is a "
              "constraint of its search.")
DIP_NOTE = ("{case}: seeds {seeds} descend after MECO and coast just above the ground (flag T99). Expected "
            "without an atmosphere: no drag loss trades against flying low (user, 2026-12-09). No minimum altitude; "
            "the crash event at 0 m is the only guard.")


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def log(text):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {text}\n")


# =========================================================================
#  The runs
# =========================================================================

class Run:
    def __init__(self, case, seed, root):
        self.case, self.seed, self.root = case, seed, Path(root)
        self.key = case if seed is None else f"{case}_s{seed}"
        self.label = case if seed is None else f"{case} s{seed}"
        from Archive.store import case_dir
        holder = case_dir(self.root, case)
        self.npz_path = holder / f"{case}.npz"
        self.row = json.loads((holder / f"{case}.json").read_text(encoding="utf-8"))
        self.mtime = (holder / f"{case}.manifest.json").stat().st_mtime
        z = np.load(self.npz_path, allow_pickle=True)
        self.x = np.asarray(z["decision_vector"], float) if "decision_vector" in z.files else np.array([])
        self.names, self.bounds = self._layout()
        self.h_meco, self.h_low = self._lowest_after_meco(z)

    @staticmethod
    def _lowest_after_meco(z):
        """Altitude at MECO and the lowest altitude from MECO to the last cutoff [km]."""
        try:
            from Auxiliary import constants
            t, h = z["time"], (z["data"][1] - constants.R_EARTH) / 1e3
            t0 = float(z["t_meco"])
            t1 = float(z["t_seco"]) if "t_seco" in z.files else float(t[-1])
            arc = (t >= t0) & (t <= t1)
            return float(np.interp(t0, t, h)), float(h[arc].min())
        except Exception:
            return None, None

    @property
    def dips(self):
        """True when the flight descends below its MECO altitude after MECO (flag T99)."""
        return self.h_low is not None and self.h_low < self.h_meco - 1.0

    @property
    def ref(self):
        return f"{self.root}::{self.case}"

    def _log(self):
        name = self.case if self.seed is None else f"{self.case}_s{self.seed}_swarm"
        return LAUNCH / f"{name}.log"

    def _layout(self):
        c = self.case
        if c in GRID:
            b = GRID[c]
            names = ["γp", "burn%"][:len(b)]
        else:
            try:
                head = self._log().open(encoding="utf-8", errors="replace").read(200_000)
                m = re.search(r"Bounds\s*:\s*(\[.*\])", head)
                b = eval(m.group(1).replace("np.float64", "float")) if m else []
            except OSError:
                b = []
            if c[0] == "A":
                names = ["coast", "burn%", "coast start%", "γp"] + CONST[c[2:]]
            elif c[0] == "B":
                names = ["γp", "burn%"] + CONST[c[2:]]
            elif c == D3:
                names = ["γp", "burn%", "δ2"]          # B_gravity_turn's direct swarm plus delta_2
            elif c == D4:                              # C_bilinear_tangent's layout
                names = (["λr", "λv", "λγ", "coast", "burn%", "coast start%", "γp"]
                         + CONST_C["bilinear_tangent"])
            elif c[0] == "C":
                names = ["λr", "λv", "λγ", "coast", "burn%", "coast start%", "γp"] + CONST_C[c[2:]]
            else:
                names = ["λr", "λv", "λγ", "coast", "burn%", "coast start%", "γp"] + CONST["gravity_turn"]
        names = (names + [f"x{i}" for i in range(len(names), len(self.x))])[:len(self.x)]
        return names, b

    def value(self, name):
        return float(self.x[self.names.index(name)]) if name in self.names else None

    def pinned(self, name):
        """True when the search held *name* fixed (lb == ub): a steered first stage's gamma_p
        from batch 2, which flies no kick."""
        if name not in self.names:
            return False
        i = self.names.index(name)
        return i < len(self.bounds) and self.bounds[i][0] == self.bounds[i][1]

    def on_bound(self):
        out = []
        for n, v, (lo, hi) in zip(self.names, self.x, self.bounds):
            if n.startswith("λ") or lo == hi:          # a pinned variable is never on a bound
                continue
            tol = 1e-4 * (hi - lo)
            if abs(v - lo) <= tol:
                out.append(f"{n} at lower")
            elif abs(v - hi) <= tol:
                out.append(f"{n} at upper")
        return out

    @property
    def prop(self):
        return float(self.row.get("prop_remaining_kg") or float("nan"))

    @property
    def orbit_ok(self):
        r = self.row
        return (not r.get("crashed") and (r.get("periapsis_km") or -1) > 0
                and abs(r["insertion_alt_km"] - 280.0) * 1e3 < 10.0
                and abs(r["insertion_fpa_deg"]) < 1e-3)


def finished_runs():
    runs = []
    for c in A + B + D_SINGLE:
        if (ROOT / c / f"{c}.manifest.json").exists():
            runs.append(Run(c, None, ROOT))
    for c in C + D:
        for s in SEEDS_OF[c]:
            hits = sorted((ROOT / "_swarms" / c / f"seed_{s}").glob(f"**/{c}.manifest.json"))
            if hits:
                holder = hits[-1].parent
                runs.append(Run(c, s, holder.parent if holder.name == c else holder))
    return runs


# =========================================================================
#  Progress of the runs still flying (trajectories counted in each log)
# =========================================================================

_offsets = {}
PAT = b"Main engine cutoff"


def _count(path):
    n, off, tail = _offsets.get(path, (0, 0, b""))
    try:
        with open(path, "rb") as fh:
            fh.seek(off)
            while True:
                chunk = fh.read(8 << 20)
                if not chunk:
                    break
                buf = tail + chunk                   # tail is shorter than PAT: no double count
                n += buf.count(PAT)
                tail = buf[-(len(PAT) - 1):]
                off += len(chunk)
    except OSError:
        pass
    _offsets[path] = (n, off, tail)
    return n


def running_jobs(done_keys):
    rows = []
    try:
        with open(LAUNCH / "pids.csv", encoding="utf-8") as fh:
            started = {r[0]: r[2] for r in csv.reader(fh) if r and r[0] != "launcher"}
    except OSError:
        return rows
    ended = set()
    try:
        for line in (LAUNCH / "launcher.log").read_text(encoding="utf-8").splitlines():
            m = re.search(r"exited (\S+):", line)
            if m:
                ended.add(m.group(1))
    except OSError:
        pass
    for job, t0 in started.items():
        if job in ended:
            continue
        key = job[:-len("_swarm")] if job.endswith("_swarm") else job
        if key in done_keys:
            continue
        cd = job.endswith("_swarm") and not job.startswith(D3)   # D3 is a direct swarm, A and B's size
        total = SWARM_TRAJ["CD" if cd else "AB"]
        n = _count(LAUNCH / f"{job}.log")
        hours = (datetime.datetime.now() - datetime.datetime.fromisoformat(t0)).total_seconds() / 3600
        rows.append((key, n, total, hours))
    return sorted(rows)


def launcher_alive():
    try:
        import psutil
        with open(LAUNCH / "pids.csv", encoding="utf-8") as fh:
            pids = [int(r[1]) for r in csv.reader(fh) if r and r[0] == "launcher"]
        for pid in pids[-1:]:
            if psutil.pid_exists(pid) and "pythonw" in psutil.Process(pid).name().lower():
                return True
    except Exception:
        pass
    return False


# =========================================================================
#  Figures, through the project's plot library
# =========================================================================

_drawn = {}          # figure key -> signature it was drawn for


def _style(out_dir):
    from Plots.results_figures import _style as st
    st.OUT_DIR = str(out_dir)
    st.use_thesis_style()
    return st


def draw_card(run):
    sig = (run.key, run.mtime)
    path = OUT / "cards" / f"{run.key}.png"
    if _drawn.get(("card", run.key)) == sig and path.exists():
        return path
    import matplotlib.pyplot as plt
    from Plots.results_figures import _data, run_card
    _style(OUT / "cards")
    case = _data.load(run.case, root=run.root)
    run_card.draw(case, f"{run.key}.png", title=f"{run.label}  |  {run.prop:,.1f} kg".replace(",", " "))
    plt.close("all")
    _drawn[("card", run.key)] = sig
    log(f"card {run.key}")
    return path


# One colour per law on the whole page (user, 2026-12-10: the Case B overlays read against the
# cards). The library's overlay cycle has six colours, so a seventh run took the first one's:
# B_peg_new was drawn in B_gravity_turn's blue. These are the dataviz reference palette's slots
# 1-7, which pass its line (adjacent-pair) checks. Case D is a model study on the gravity turn,
# so its runs are the gravity turn's blue, one step darker (D1) and one lighter (D2). D3 is drawn
# against B_gravity_turn alone, in slot 8 (red), which passes against the blue (2026-12-11).
LAW_COLOURS = {"gravity_turn": "#257de0", "cpr": "#f47230", "linear_tangent": "#00b894",
               "bilinear_tangent": "#f2a600", "exp_shooting": "#ee7fac", "apollo": "#008a17",
               "peg_new": "#6a4ce2"}
# D4, D5 and D6_fairing_q take the same red against their own comparator, each in its own figure;
# D6_fairing_flux a teal (#2a9d8f), validated against the red and B_peg_new's purple (2026-12-11).
CASE_COLOURS = {"D1_rotation": "#0e3d7e", "D2_no_atmosphere": "#84b9f3", D3: "#ec4647",
                D4: "#ec4647", D5: "#ec4647", "D6_fairing_q": "#ec4647", "D6_fairing_flux": "#2a9d8f"}


def run_colour(run):
    return CASE_COLOURS.get(run.case) or LAW_COLOURS[run.case.split("_", 1)[1]]


class _ToInsertion:
    """An archive seen up to its insertion, as the run card sees it. A and B archives carry
    ~1000 s of orbit after insertion as a check; drawn on, it reads as flight, and the
    C and D archives and the cards stop at insertion."""

    _CHANNELS = ("time", "downrange_km", "alt_km", "v", "theta_deg", "gamma_deg", "alpha_deg",
                 "q", "mach", "prop_kg")

    def __init__(self, case):
        self._case, self._end = case, case.insertion_index()

    def __getattr__(self, name):
        value = getattr(self._case, name)
        return value[:self._end] if name in self._CHANNELS else value


def group_label(run):
    """The run's label, plus its orbit when it reaches one that is not the 280 km circle (B_cpr).
    A run with no orbit at all is already tagged "suborbital" and hatched by the overlays."""
    r = run.row
    peri, apo = r.get("periapsis_km"), r.get("apoapsis_km")
    if run.orbit_ok or peri is None or peri <= 0 or orbit_text(run).startswith("280 km circular"):
        return run.label
    return f"{run.label} ({peri:.0f} × {apo:.0f} km)"


def draw_group(name, runs, by_law=True):
    """The Archive/compare overlays for a group of runs; returns the figure paths. With *by_law*
    each run takes its law's colour; the seeds of one case take the library's cycle instead."""
    out = OUT / "groups" / name
    if len(runs) < 2:
        return []
    sig = (tuple((r.key, r.mtime) for r in runs), by_law)
    if _drawn.get(("group", name)) == sig:
        return sorted(out.glob("compare_*.png"))
    import matplotlib.pyplot as plt
    from Archive import compare
    st = _style(out)
    for old in out.glob("compare_*.png"):
        old.unlink()
    cases = [_ToInsertion(c) for c in compare.load_all([r.ref for r in runs])]
    labels = [group_label(r) for r in runs]
    colours = [run_colour(r) for r in runs] if by_law else compare._colours(len(cases))
    for fig in compare.FIGURES:
        try:
            fig(cases, labels, colours)
        except Exception:
            log(f"group {name}: {fig.__name__} failed\n" + traceback.format_exc())
        plt.close("all")
    _drawn[("group", name)] = sig
    log(f"group {name}: {len(runs)} runs")
    return sorted(out.glob("compare_*.png"))


# =========================================================================
#  Loads: plots of the twenty-plot suite (Plots/new_metrics), from each archive
# =========================================================================

# The suite draws at 11 x 6 in; at its default 10 pt the labels are small on the page.
SUITE_RC = {"font.size": 15, "axes.titlesize": 16, "axes.labelsize": 15,
            "legend.fontsize": 13, "xtick.labelsize": 13, "ytick.labelsize": 13}
AERO_FIGS = ("q", "aero")                          # every run flown with an atmosphere
ROT_FIGS = ("pseudo", "cross_force", "cross_accel")  # runs flown with the pseudo-forces (D1)
Q_END_FRACTION = 0.01                              # aero plots end where q falls below 1 % of its peak


def suite_inputs(npz_path):
    """The arrays the suite takes, read from an archive the way ``run_archive.py replay`` reads them."""
    from Archive import run_record
    with np.load(npz_path, allow_pickle=True) as z:
        d = {"time": np.asarray(z["time"], float), "data": np.asarray(z["data"], float)}
        for npz_key, kwarg in run_record.REPLAY_KEYS.items():
            if npz_key in z.files:
                d[kwarg] = np.asarray(z[npz_key])
        if "suite_aliases" in z.files:
            for entry in z["suite_aliases"]:
                npz_key, _, target = str(entry).partition("=")
                kwarg = run_record.REPLAY_KEYS.get(npz_key)
                if kwarg is not None and target in z.files:
                    d[kwarg] = np.asarray(z[target])
        d.setdefault("thrust_data", np.asarray(z["thrust"]))
        d.setdefault("time_thrust", d["time"])
        d.setdefault("alpha_data", np.asarray(z["alpha"]))
        d.setdefault("alpha_time_data", d["time"])
        for k in ("t_guidance_start", "t_meco", "t_seco"):
            d[k] = float(z[k]) if k in z.files else None
    return d


def _upto(t, t_end, *arrays):
    keep = t <= t_end
    return (t[keep],) + tuple(a[..., keep] for a in arrays)


def draw_suite(run):
    """Dynamic pressure and drag/lift for a run with an atmosphere; Coriolis/centrifugal and the
    cross-heading loads for a run with the pseudo-forces. Returns ({name: path}, stats)."""
    sig = (run.key, run.mtime)
    cached = _drawn.get(("suite", run.key))
    if cached and cached[0] == sig and all(p.exists() for p in cached[1].values()):
        return cached[1], cached[2]
    import matplotlib.pyplot as plt
    from Plots import plot_state_utils as psu
    from Plots.new_metrics.dynamic_pressure_over_time import plot_dynamic_pressure_over_time
    from Plots.new_metrics.aero_forces_over_time import plot_aero_forces_over_time
    from Plots.new_metrics.pseudo_forces_over_time import plot_pseudo_forces_over_time
    from Plots.new_metrics.cross_heading_counter_force_over_time import plot_cross_heading_counter_force_over_time
    from Plots.new_metrics.cross_heading_accel_over_time import plot_cross_heading_accel_over_time
    from Auxiliary import atmosphere as atm
    from Simulation import rocket_ascent as ra
    from Input_File import simulation_parameters as sp

    out = OUT / "suite" / run.key
    out.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((run.npz_path.with_suffix(".manifest.json")).read_text(encoding="utf-8"))["config"]
    d = suite_inputs(run.npz_path)
    t, data = d["time"], d["data"]
    t_seco = d["t_seco"] if d["t_seco"] is not None else float(t[-1])
    alpha = psu.zero_alpha_when_unpowered(d["alpha_time_data"], d["alpha_data"],
                                          d["time_thrust"], d["thrust_data"])
    paths, stats = {}, {}
    # The suite reads its event markers and the aero switches from module globals; set them to
    # this run's, and put them back.
    saved = (ra.time_guidance_start, ra.time_main_engine_cutoff, ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL,
             sp.INCLUDE_DRAG, sp.INCLUDE_LIFT)
    try:
        ra.time_guidance_start, ra.time_main_engine_cutoff = d["t_guidance_start"], d["t_meco"]
        ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = t_seco
        sp.INCLUDE_DRAG, sp.INCLUDE_LIFT = bool(cfg["INCLUDE_DRAG"]), bool(cfg["INCLUDE_LIFT"])
        with plt.rc_context(SUITE_RC):
            if sp.INCLUDE_DRAG:
                tt, dd = _upto(t, t_seco, data)
                ch = psu.extract_state_channels(dd)
                q = psu.compute_dynamic_pressure(ch["v"], ch["alt"])
                a = psu.interpolate_to_time(d["alpha_time_data"], alpha, tt)
                F_L, F_D = atm.aero_forces(q, a, include_lift=sp.INCLUDE_LIFT)
                i = int(np.argmax(q))
                after = np.nonzero(q[i:] < Q_END_FRACTION * q[i])[0]
                t_end = float(tt[i + after[0]]) if after.size else t_seco
                stats.update(q_max=q[i] / 1e3, t_qmax=float(tt[i]), h_qmax=ch["alt"][i] / 1e3,
                             drag_max=float(F_D.max()) / 1e3, lift_max=float(np.abs(F_L).max()) / 1e3,
                             t_end=t_end, qa_max=float(np.max(q / 1e3 * np.abs(np.degrees(a)))))
                # The suite cuts these two at SECO, since the forces vanish in vacuum. With a coast
                # SECO is 400-3000 s away and the peak is a spike at the left edge, so cut where q
                # has fallen to 1 % of its peak, and drop the SECO marker that would stretch the axis.
                ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = None
                tw, dw = _upto(t, t_end, data)
                paths["q"] = out / "q.png"
                plot_dynamic_pressure_over_time(tw, dw, save_path=paths["q"])
                plt.close("all")
                paths["aero"] = out / "aero.png"
                plot_aero_forces_over_time(tw, dw, alpha, d["alpha_time_data"], save_path=paths["aero"])
                plt.close("all")
                ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = t_seco
            if run.row.get("pseudo_forces_flown"):
                tt, cor, cen, frc, acc = _upto(d["time_thrust"], t_seco, d["coriolis_mag_data"],
                                               d["centrifugal_mag_data"], d["cross_heading_counter_force_data"],
                                               d["cross_heading_accel_data"])
                stats.update(cor_max=float(cor.max()), cen_max=float(cen.max()), cross_acc_max=float(acc.max()),
                             cross_force_max=float(frc.max()) / 1e3)
                paths["pseudo"] = out / "pseudo.png"
                plot_pseudo_forces_over_time(t, d["time_thrust"], d["coriolis_mag_data"],
                                             d["centrifugal_mag_data"], save_path=paths["pseudo"])
                plt.close("all")
                paths["cross_force"] = out / "cross_force.png"
                # The suite's counter-force plot, renamed "Lateral Forces" (user, 2026-12-10).
                fig = plot_cross_heading_counter_force_over_time(tt, frc)
                ax = fig.axes[0]
                ax.set_title("Lateral Forces Over Time")
                for line in ax.get_lines():
                    if line.get_label() == "Cross-Heading Counter Force":
                        line.set_label("Lateral Forces")
                ax.legend()
                fig.savefig(paths["cross_force"], dpi=300, bbox_inches="tight")
                plt.close("all")
                paths["cross_accel"] = out / "cross_accel.png"
                plot_cross_heading_accel_over_time(tt, acc, save_path=paths["cross_accel"])
                plt.close("all")
    finally:
        (ra.time_guidance_start, ra.time_main_engine_cutoff, ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL,
         sp.INCLUDE_DRAG, sp.INCLUDE_LIFT) = saved
        plt.close("all")
    _drawn[("suite", run.key)] = (sig, paths, stats)
    log(f"suite {run.key}: {', '.join(paths) or 'nothing to draw'}")
    return paths, stats


# =========================================================================
#  The page
# =========================================================================

def kg(v):
    return "-" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:,.1f}".replace(",", " ")


def orbit_text(run):
    r = run.row
    peri, apo = r.get("periapsis_km"), r.get("apoapsis_km")
    if run.orbit_ok:
        return "280 km circular"
    if r.get("insertion_fpa_deg") is None:         # a search whose every trajectory crashed
        return "<b>crashed</b>" if r.get("crashed") else "<b>no insertion</b>"
    if peri is None or peri <= 0:
        return f"<b>not an orbit</b> (γ {r['insertion_fpa_deg']:+.2f}°, periapsis {peri:.0f} km)"
    dh = (r["insertion_alt_km"] - 280.0) * 1e3
    if abs(r["insertion_fpa_deg"]) < 1e-3 and (r.get("eccentricity") or 0) < 1e-4:
        return f"280 km circular ({dh:+.1f} m)"
    return f"<b>{peri:.0f} × {apo:.0f} km</b> (γ {r['insertion_fpa_deg']:+.2f}°)"


def search_cells(run):
    r = run.row
    if run.case in GRID:
        return "-", "-", "grid + Brent"
    sw = r.get("search_local_prop_swarm")
    ex = (r.get("search_local_exit") or "-").split(" (")[0]
    it = r.get("search_local_iterations")
    return kg(sw), (f"{run.prop - sw:+,.1f}".replace(",", " ") if sw else "-"), f"{ex} ({it} it)"


def run_table(runs, best=None):
    # D3's second pitch-over gets its own column, in the tables that hold a D3 run only.
    has_d2 = any(r.value("δ2") is not None for r in runs)
    head = ("<tr><th>Run</th><th>Propellant left [kg]</th><th>Swarm point [kg]</th><th>SLSQP gain [kg]</th>"
            "<th>Search end</th><th>Coast [s]</th><th>γ<sub>p</sub> [°]</th>"
            + ("<th>δ<sub>2</sub> [°]</th>" if has_d2 else "") +
            "<th>MECO alt [km]</th>"
            "<th>Lowest after MECO [km]</th><th>Orbit</th><th>On a bound</th><th>Run time [h]</th></tr>")
    body = []
    for r in runs:
        sw, gain, ex = search_cells(r)
        coast = r.value("coast")
        gp = r.value("γp")
        d2 = r.value("δ2")
        cls = ' class="best"' if best and r.key in best else ""
        note = FINDINGS.get(r.case)
        low = ("-" if r.h_low is None else
               f"<b>{r.h_low:.1f}</b> (descends)" if r.dips else f"{r.h_low:.1f}")
        gp_cell = ("no kick" if r.pinned("γp") else "-" if gp is None else f"{math.degrees(gp):.3f}")
        d2_cell = (f"<td class='num'>{'-' if d2 is None else f'{math.degrees(d2):.2f}'}</td>" if has_d2 else "")
        body.append(
            f"<tr{cls}><td><a href='#card-{r.key}'>{html.escape(r.label)}</a></td>"
            f"<td class='num'><b>{kg(r.prop)}</b></td><td class='num'>{sw}</td><td class='num'>{gain}</td>"
            f"<td>{html.escape(ex)}</td><td class='num'>{'-' if coast is None else f'{coast:,.0f}'.replace(',', ' ')}</td>"
            f"<td class='num'>{gp_cell}</td>{d2_cell}"
            f"<td class='num'>{'-' if r.h_meco is None else f'{r.h_meco:.1f}'}</td>"
            f"<td class='num{' warn' if r.dips else ''}'>{low}</td><td>{orbit_text(r)}</td>"
            f"<td>{html.escape(', '.join(r.on_bound()) or '-')}</td>"
            f"<td class='num'>{(r.row.get('wall_clock_s') or 0) / 3600:.1f}</td></tr>")
        if note:
            body.append(f"<tr class='note'><td colspan='{13 if has_d2 else 12}'>{html.escape(note)}</td></tr>")
    return f"<table>{head}{''.join(body)}</table>"


def path_table(runs, suite, key, label, limit, scale, floor=False):
    """D4/D5: each run's value of the path limit, the limit, and the propellant. The value is the
    search's own (archived by the solver) when it flew the limit; otherwise, for the comparator,
    the archive's: the peak q·α of the aero suite, or the lowest altitude after MECO."""
    rows = []
    for r in runs:
        v = r.row.get(key)
        if v is not None:
            v, src = float(v) * scale, "the search's own"
        elif floor:
            v, src = r.h_low, "after MECO, from the archive"
        else:
            v, src = suite.get(r.key, ({}, {}))[1].get("qa_max"), "from the archive (not limited)"
        ok = None if v is None else (v >= limit - 0.01 if floor else v <= limit * (1 + 1e-3))
        rows.append(f"<tr><td>{html.escape(r.label)}</td><td class='num'><b>{kg(r.prop)}</b></td>"
                    f"<td class='num'>{'-' if v is None else f'{v:,.3f}'.replace(',', ' ')}</td>"
                    f"<td class='muted'>{src}</td><td class='num'>{limit:g}</td>"
                    f"<td class='{'' if ok else 'warn'}'>{'-' if ok is None else 'yes' if ok else '<b>no</b>'}</td></tr>")
    return (f"<table><tr><th>Run</th><th>Propellant left [kg]</th><th>{label}</th><th>Read</th>"
            f"<th>Limit</th><th>Within it</th></tr>{''.join(rows)}</table>")


def _fairing_drop(run):
    """(time [s], altitude [km]) of the fairing's 1.9 t step in the archived mass, or (None, None)."""
    try:
        from Auxiliary import constants, rocket_specs
        z = np.load(run.npz_path, allow_pickle=True)
        t, m, r_ = z["time"], z["data"][4], z["data"][1]
        # The fairing's own step (within 10 % of its mass): staging drops far more.
        k = np.flatnonzero(np.abs(-np.diff(m) - rocket_specs.M_FAIRING) < 0.1 * rocket_specs.M_FAIRING)
        if not len(k):
            return None, None
        return float(t[k[0] + 1]), float((r_[k[0] + 1] - constants.R_EARTH) / 1e3)
    except Exception:
        return None, None


def fairing_table(runs):
    """D6: the three fairing rules on B_peg_new: where each drops the fairing, and the propellant."""
    rule = {"B_peg_new": "65 km crossing", "D6_fairing_q": "q below 1 000 Pa",
            "D6_fairing_flux": "½ρv³ below 1 135 W/m²"}
    base = next((r.prop for r in runs if r.case == "B_peg_new"), None)
    rows = []
    for r in runs:
        t, h = _fairing_drop(r)
        d = "-" if base is None or r.case == "B_peg_new" else f"{r.prop - base:+,.1f}".replace(",", " ")
        rows.append(f"<tr><td>{html.escape(r.label)}</td><td>{rule.get(r.case, '-')}</td>"
                    f"<td class='num'>{'-' if t is None else f'{t:.1f}'}</td>"
                    f"<td class='num'>{'-' if h is None else f'{h:.1f}'}</td>"
                    f"<td class='num'><b>{kg(r.prop)}</b></td><td class='num'>{d}</td><td>{orbit_text(r)}</td></tr>")
    return ("<table><tr><th>Run</th><th>Fairing rule</th><th>Dropped at [s]</th><th>at altitude [km]</th>"
            "<th>Propellant left [kg]</th><th>vs the 65 km rule [kg]</th><th>Orbit</th></tr>"
            + "".join(rows) + "</table><p class='muted'>Drop time and altitude read from the 1.9 t step in "
            "the archived mass, to the archive's time step.</p>")


def figures_html(paths, caption=""):
    if not paths:
        return "<p class='muted'>Figures appear once two runs of this group have finished.</p>"
    imgs = "".join(
        f"<a href='{p.relative_to(OUT).as_posix()}?v={int(p.stat().st_mtime)}' target='_blank'>"
        f"<img loading='lazy' src='{p.relative_to(OUT).as_posix()}?v={int(p.stat().st_mtime)}' alt='{p.stem}'></a>"
        for p in paths)
    return (f"<p class='muted'>{caption}</p>" if caption else "") + f"<div class='figs'>{imgs}</div>"


def seed_summary(case, runs):
    mine = [r for r in runs if r.case == case]
    if not mine:
        return None
    ok = [r for r in mine if r.orbit_ok] or mine
    best = max(ok, key=lambda r: r.prop)
    props = [r.prop for r in ok]
    level = [r for r in ok if not r.dips]
    return dict(case=case, n=len(mine), best=best, lo=min(props), hi=max(props), mean=float(np.mean(props)),
                dipping=[r for r in ok if r.dips], best_level=max(level, key=lambda r: r.prop) if level else None)


def _suite_figs(suite, run, names):
    paths = suite.get(run.key, ({}, {}))[0]
    return [paths[n] for n in names if n in paths and paths[n].exists()]


def loads_section(runs, sums, suite):
    """Dynamic pressure, drag and lift: a table of every flight (best seed of C and D), then every
    run's two plots."""
    flights = ([r for r in runs if r.case in A + B + D_SINGLE]
               + [sums[c]["best"] for c in C + D if sums.get(c)])
    rows = []
    for r in flights:
        st_ = suite.get(r.key, ({}, {}))[1]
        name = r.label if r.seed is None else f"{r.case} (best, s{r.seed})"
        if "q_max" in st_:
            rows.append(f"<tr><td>{html.escape(name)}</td><td class='num'>{st_['q_max']:.1f}</td>"
                        f"<td class='num'>{st_['t_qmax']:.1f}</td><td class='num'>{st_['h_qmax']:.1f}</td>"
                        f"<td class='num'>{st_['drag_max']:.1f}</td><td class='num'>{st_['lift_max']:.1f}</td>"
                        f"<td class='num'>{r.row.get('dv_drag', float('nan')):.1f}</td></tr>")
        else:
            rows.append(f"<tr><td>{html.escape(name)}</td><td colspan='6' class='muted'>"
                        "no atmosphere: no dynamic pressure, drag or lift</td></tr>")
    parts = ["<section><h2 id='loads'>Dynamic pressure, drag and lift</h2>"
             "<p class='muted'>The dynamic-pressure and aerodynamic-force plots of the twenty-plot suite "
             "(<code>Plots/new_metrics</code>), drawn from each archive. Drag and lift are the drag polar at the "
             "flown angle of attack. Each plot ends where q has fallen to 1 % of its peak; the suite would run on "
             "to SECO, up to 3 000 s later. D2 flies without an atmosphere, so it has neither plot.</p>"
             "<table><tr><th>Flight</th><th>Max q [kPa]</th><th>at t [s]</th><th>at altitude [km]</th>"
             "<th>Max drag [kN]</th><th>Max |lift| [kN]</th><th>Drag loss [m/s]</th></tr>"
             + "".join(rows) + "</table>"]
    groups = [("Case A", [r for r in runs if r.case in A]), ("Case B", [r for r in runs if r.case in B])]
    groups += [(c, [r for r in runs if r.case == c]) for c in C + D]
    for title, members in groups:
        members = [r for r in members if _suite_figs(suite, r, AERO_FIGS)]
        if not members:
            continue
        body = "".join(figures_html(_suite_figs(suite, r, AERO_FIGS), html.escape(r.label)) for r in members)
        parts.append(f"<details><summary>{title}: dynamic pressure and drag/lift, {len(members)} "
                     f"run{'s' if len(members) > 1 else ''}</summary>{body}</details>")
    parts.append("</section>")
    return "".join(parts)


def rotation_section(runs, sums, suite):
    """D1: Coriolis and centrifugal magnitudes and the cross-heading (lateral) loads, per seed."""
    mine = [r for r in runs if r.row.get("pseudo_forces_flown")]
    if not mine:
        return ""
    best = sums.get("D1_rotation", {}) or {}
    best_key = best["best"].key if best else None
    mine.sort(key=lambda r: (r.key != best_key, r.key))
    rows = []
    for r in mine:
        st_ = suite.get(r.key, ({}, {}))[1]
        if "cor_max" not in st_:
            continue
        rows.append(f"<tr{' class=best' if r.key == best_key else ''}><td>{html.escape(r.label)}</td>"
                    f"<td class='num'>{st_['cor_max']:.3f}</td><td class='num'>{st_['cen_max']:.3f}</td>"
                    f"<td class='num'>{st_['cross_acc_max']:.3f}</td><td class='num'>{st_['cross_force_max']:.1f}</td></tr>")
    parts = ["<section><h2 id='rotation'>Rotating Earth (D1): pseudo-forces and lateral forces</h2>"
             "<p class='muted'>D1 flies C_gravity_turn's laws (gravity-turn First Law, optimal-control Second Law, "
             "coast) with Earth rotation; it is the only Case flown with it. The pseudo-force plots of the "
             "twenty-plot suite, drawn from each D1 archive to insertion. The flown pseudo-forces are those of the "
             "launch-site model, in the plane of flight. The lateral-force and cross-heading acceleration plots are a "
             "diagnostic of the flight on its launch azimuth (51.6° target inclination): the out-of-plane "
             "pseudo-force acceleration the planar model has no degree of freedom for, and the lateral force m·|a| "
             "that would cancel it. They do not change the trajectory.</p>"
             "<table><tr><th>Seed</th><th>Max Coriolis [m/s²]</th><th>Max centrifugal [m/s²]</th>"
             "<th>Max cross-heading accel. [m/s²]</th><th>Max lateral force [kN]</th></tr>"
             + "".join(rows) + "</table>"]
    for i, r in enumerate(mine):
        figs = figures_html(_suite_figs(suite, r, ROT_FIGS), "")
        tag = " (best seed)" if r.key == best_key else ""
        parts.append(f"<details{' open' if i == 0 else ''}><summary>{html.escape(r.label)}{tag}: "
                     f"Coriolis/centrifugal, lateral forces, cross-heading acceleration</summary>{figs}</details>")
    parts.append("</section>")
    return "".join(parts)


def build(watch_note=""):
    runs = finished_runs()
    by = {r.key: r for r in runs}
    done_keys = set(by)
    suite = {}
    for r in runs:
        try:
            draw_card(r)
        except Exception:
            log(f"card {r.key} failed\n" + traceback.format_exc())
        try:
            suite[r.key] = draw_suite(r)
        except Exception:
            log(f"suite {r.key} failed\n" + traceback.format_exc())

    def group(name, members, by_law=True):
        try:
            return draw_group(name, members, by_law)
        except Exception:
            log(f"group {name} failed\n" + traceback.format_exc())
            return []

    a_runs = [by[c] for c in A if c in by]
    b_runs = [by[c] for c in B if c in by]
    sums = {c: seed_summary(c, runs) for c in C + D}
    c_best = [sums[c]["best"] for c in C if sums[c]]
    d_best = [sums[c]["best"] for c in ["C_gravity_turn"] + D_MODEL if sums[c]]
    # D3 against the flight it modifies (batch 2).
    d3_vs_b = ([by["B_gravity_turn"]] if "B_gravity_turn" in by else []) + \
              ([sums[D3]["best"]] if sums.get(D3) else [])

    sections = []
    prog = running_jobs(done_keys)
    flying = ""
    if prog:
        groups = {}
        for k, n, tot, _h in prog:
            g = k.split("_")[0] if k[0] in "AB" else (k[0] if k[0] == "C" else k.split("_")[0])
            groups.setdefault(g, []).append(min(100.0, 100 * n / tot))
        flying = (f"<p class='flying'><b>Still flying: {len(prog)} jobs</b>, swarm progress "
                  + " · ".join(f"{g} {min(v):.0f}–{max(v):.0f} %" if round(min(v)) != round(max(v))
                               else f"{g} {min(v):.0f} %" for g, v in groups.items())
                  + " (<a href='#flying'>per job</a>)</p>")
        rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td class='num'>{n:,}".replace(",", " ") +
            f"</td><td class='num'>{'SLSQP' if n >= tot else f'{100 * n / tot:.1f} %'}</td>"
            f"<td class='num'>{h:.1f}</td></tr>" for k, n, tot, h in prog)
        flying_table = (
            "<section><details id='flying'><summary>Still flying, per job</summary><p class='muted'>Trajectories "
            f"flown, counted in each job's log; a swarm is done at 250 250 {SIZES[0]} or 1 125 750 {SIZES[1]} "
            "trajectories, then its SLSQP run starts.</p><table><tr><th>Job</th><th>Trajectories</th>"
            f"<th>Swarm done</th><th>Hours</th></tr>{rows}</table></details></section>")
    else:
        flying_table = ""

    sections.append("<section><h2 id='case-a'>Case A: gravity-turn first stage, coast</h2>"
                    + (run_table(a_runs) if a_runs else "<p class='muted'>None finished yet.</p>")
                    + figures_html(group("A", a_runs), "Overlays of the Case A laws, each curve to its insertion. One colour per law on the whole page.") + "</section>")
    sections.append("<section><h2 id='case-b'>Case B: no coast</h2>"
                    + (run_table(b_runs) if b_runs else "<p class='muted'>None finished yet.</p>")
                    + figures_html(group("B", b_runs), B_CAPTION) + "</section>")

    for title, cases, anchor in (("Case C: open-loop first stage, optimal-control second stage", C, "case-c"),
                                 (D_TITLE, D, "case-d")):
        parts = [f"<section><h2 id='{anchor}'>{title}</h2>"]
        srows = []
        for c in cases:
            s = sums[c]
            if s:
                b, bl = s["best"], s["best_level"]
                low = (f"<td class='num warn'><b>{b.h_low:.1f}</b> (descends)</td>" if b.dips
                       else f"<td class='num'>{'-' if b.h_low is None else f'{b.h_low:.1f}'}</td>")
                level = ("-" if bl is None else f"{kg(bl.prop)} ({bl.label.split()[-1]})")
                srows.append(f"<tr><td>{c}</td><td class='num'>{s['n']} of {len(SEEDS_OF[c])}</td><td>{b.label}</td>"
                             f"<td class='num'><b>{kg(b.prop)}</b></td>{low}<td class='num'>{level}</td>"
                             f"<td class='num'>{kg(s['mean'])}</td><td class='num'>{kg(s['hi'] - s['lo'])}</td></tr>")
                if s["dipping"] and c == D5:
                    srows.append(f"<tr class='note'><td colspan='8'>{html.escape(FLOOR_NOTE.format(case=c, h=b.h_low))}"
                                 "</td></tr>")
                elif s["dipping"]:
                    seeds = ", ".join(f"{r.label.split()[-1]} to {r.h_low:.1f} km" for r in s["dipping"])
                    srows.append(f"<tr class='note'><td colspan='8'>{html.escape(DIP_NOTE.format(case=c, seeds=seeds))}"
                                 "</td></tr>")
                for side in BOUND_SIDES:
                    kicked = [r for r in runs if r.case == c and f"γp at {side}" in r.on_bound()]
                    if not kicked:
                        continue
                    seeds = ", ".join(r.label.split()[-1] for r in kicked)
                    lo, hi = kicked[0].bounds[kicked[0].names.index("γp")]
                    val = lo if side == "lower" else hi
                    note = BOUND_NOTE.format(case=c, seeds=seeds, side=side, val=val, deg=math.degrees(val),
                                             why=BOUND_WHY.get((c, side), ""))
                    srows.append(f"<tr class='note'><td colspan='8'>{html.escape(note)}</td></tr>")
            else:
                srows.append(f"<tr><td>{c}</td><td class='num'>0 of {len(SEEDS_OF[c])}</td><td colspan='6' class='muted'>"
                             "still flying</td></tr>")
        parts.append("<h3>Best of the seeds</h3><table><tr><th>Case</th><th>Seeds done</th><th>Best seed</th>"
                     "<th>Best [kg]</th><th>Lowest after MECO [km]</th><th>Best without a descent [kg]</th>"
                     "<th>Mean [kg]</th><th>Spread [kg]</th></tr>" + "".join(srows) + "</table>"
                     "<p class='muted'>Best, mean and spread over the seeds that reach the 280 km circle. "
                     "“Descends”: the flight drops more than 1 km below its MECO altitude after MECO (flag T99). "
                     "The ranking is not changed by it.</p>")
        if anchor == "case-c":
            parts.append(figures_html(group("C_best", c_best), "Overlays of each C law's best seed, in its law's colour."))
        else:
            parts.append(figures_html(group("D_vs_C", d_best),
                                      "D1 and D2 (best seeds) against C_gravity_turn (best seed), in the gravity turn's blue: "
                                      "D1 darker, D2 lighter. D1's speed is relative to the rotating Earth."))
            if D3 in D:
                parts.append(f"<h3>D3: a second pitch-over on B_gravity_turn</h3><p>{html.escape(D3_NOTE)}</p>"
                             + figures_html(group("D3_vs_B", d3_vs_b),
                                            "D3 (best seed, red) against B_gravity_turn (blue), each curve to its "
                                            "insertion. B_gravity_turn reaches no orbit (suborbital, hatched)."))
            if D4 in D:
                d4 = ([sums["C_bilinear_tangent"]["best"]] if sums.get("C_bilinear_tangent") else []) + \
                     ([sums[D4]["best"]] if sums.get(D4) else [])
                parts.append(f"<h3>D4: a load limit on C_bilinear_tangent</h3><p>{html.escape(D4_NOTE)}</p>"
                             + path_table(d4, suite, "search_qalpha_max_kpa_deg", "Peak q·α [kPa·deg]", 168.0, 1.0)
                             + figures_html(group("D4_vs_C", d4),
                                            "D4 (red) against C_bilinear_tangent (amber), each curve to its insertion."))
            if D5 in D:
                d5 = ([sums["D2_no_atmosphere"]["best"]] if sums.get("D2_no_atmosphere") else []) + \
                     ([sums[D5]["best"]] if sums.get(D5) else [])
                parts.append(f"<h3>D5: a terrain floor on D2</h3><p>{html.escape(D5_NOTE)}</p>"
                             + path_table(d5, suite, "search_h_low_m", "Lowest point [km]", 10.0, 1e-3,
                                          floor=True)
                             + figures_html(group("D5_vs_D2", d5),
                                            "D5 (red) against D2 (light blue), each curve to its insertion."))
            if D_SINGLE:
                d6 = [by[c] for c in ["B_peg_new"] + D6 if c in by]
                parts.append(f"<h3>D6: the fairing rules on B_peg_new</h3><p>{html.escape(D6_NOTE)}</p>"
                             + fairing_table(d6)
                             + figures_html(group("D6_vs_B", d6),
                                            "B_peg_new (purple, 65 km rule) against D6_fairing_q (red) and "
                                            "D6_fairing_flux (teal)."))
        for c in cases:
            mine = [r for r in runs if r.case == c]
            if not mine:
                continue
            best = {sums[c]["best"].key}
            parts.append(f"<details><summary>{c}: all seeds ({len(mine)} of {len(SEEDS_OF[c])})</summary>"
                         + run_table(mine, best=best)
                         + figures_html(group(f"seeds_{c}", mine, by_law=False),
                                        f"The seeds of {c} overlaid.") + "</details>")
        parts.append("</section>")
        sections.append("".join(parts))

    sections.append(loads_section(runs, sums, suite))
    sections.append(rotation_section(runs, sums, suite))

    cards = []
    for r in runs:
        p = OUT / "cards" / f"{r.key}.png"
        if p.exists():
            src = f"{p.relative_to(OUT).as_posix()}?v={int(p.stat().st_mtime)}"
            cards.append(f"<figure id='card-{r.key}'><a href='{src}' target='_blank'><img loading='lazy' "
                         f"src='{src}' alt='{r.key}'></a><figcaption>{html.escape(r.label)}: "
                         f"{kg(r.prop)} kg, {orbit_text(r)}</figcaption></figure>")
    sections.append("<section><h2 id='cards'>Run cards</h2><p class='muted'>One per run: trajectory, speed "
                    "and angles, pitch and angle of attack, mass. Click a figure for full size.</p>"
                    f"<div class='cards'>{''.join(cards)}</div></section>")
    sections.append(flying_table)

    status = (f"{len(runs)} of {N_RUNS} runs finished · updated {now()} · "
              f"{'batch running' if launcher_alive() else 'launcher not running'}{watch_note}")
    page = (TEMPLATE.replace("{{STATUS}}", status).replace("{{FLYING}}", flying)
            .replace("{{BODY}}", "\n".join(sections)))
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = PAGE.with_suffix(".tmp")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, PAGE)
    return len(runs)


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="300">
<title>Chapter 5 Results</title>
<style>
:root { --bg:#fbfbf8; --fg:#1d1d1b; --muted:#6b6b66; --line:#dcdcd4; --head:#efefe8; --best:#e6f1e3; --note:#f6f1e1; --warn:#f6dcd6; --link:#2d5f8a; }
@media (prefers-color-scheme: dark) { :root { --bg:#1a1a18; --fg:#e8e8e2; --muted:#a0a09a; --line:#3a3a36;
  --head:#262623; --best:#22331f; --note:#332d1c; --warn:#4a2620; --link:#8db8de; } }
body { background:var(--bg); color:var(--fg); font:15px/1.45 system-ui, sans-serif; margin:0; padding:0 16px 48px; }
main { max-width:1280px; margin:0 auto; }
header { padding:20px 0 8px; border-bottom:1px solid var(--line); }
h1 { font-size:22px; margin:0 0 4px; } h2 { font-size:18px; margin:32px 0 8px; } h3 { font-size:15px; margin:16px 0 6px; }
nav a, a { color:var(--link); } nav { margin-top:6px; } nav a { margin-right:14px; }
.muted { color:var(--muted); font-size:13px; }
table { border-collapse:collapse; width:100%; margin:8px 0; font-size:13.5px; display:block; overflow-x:auto; }
th, td { border-bottom:1px solid var(--line); padding:5px 8px; text-align:left; white-space:nowrap; }
th { background:var(--head); font-weight:600; } td.num { text-align:right; font-variant-numeric:tabular-nums; }
tr.best td { background:var(--best); } td.warn, tr.best td.warn { background:var(--warn); } tr.note td { background:var(--note); white-space:normal; font-size:12.5px; }
.figs { display:grid; grid-template-columns:repeat(auto-fill, minmax(420px, 1fr)); gap:10px; margin:10px 0; }
.cards { display:grid; grid-template-columns:repeat(auto-fill, minmax(380px, 1fr)); gap:12px; }
img { width:100%; height:auto; background:#fff; border:1px solid var(--line); border-radius:4px; }
figure { margin:0; } figcaption { font-size:12.5px; color:var(--muted); margin-top:3px; }
details { margin:8px 0; } summary { cursor:pointer; font-weight:600; }
.flying { margin:8px 0 0; font-size:14px; }
@media (max-width:600px) { .figs, .cards { grid-template-columns:1fr; } }
</style></head><body><main>
<header><h1>Chapter 5 results</h1><div class="muted">{{STATUS}}</div>{{FLYING}}
<nav><a href="#case-a">Case A</a><a href="#case-b">Case B</a><a href="#case-c">Case C</a><a href="#case-d">Case D</a><a href="#loads">q, drag, lift</a><a href="#rotation">Rotating Earth</a><a href="#cards">Run cards</a></nav></header>
{{BODY}}
</main></body></html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", action="store_true")
    ap.add_argument("--every", type=int, default=120)
    args = ap.parse_args()
    if args.watch:
        OUT.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(OUT / "report.out", "a", encoding="utf-8", buffering=1)
        try:                                     # opt out of EcoQoS, as the workers are
            import ctypes
            ppt = (ctypes.c_ulong * 3)(1, 1, 0)
            ctypes.windll.kernel32.SetProcessInformation(ctypes.windll.kernel32.GetCurrentProcess(), 4,
                                                         ctypes.byref(ppt), ctypes.sizeof(ppt))
        except Exception:
            pass
        log(f"watcher pid {os.getpid()}")
    last = -1
    while True:
        try:
            n = build(" · this page rebuilds when a run finishes" if args.watch else "")
            if n != last:
                log(f"built: {n} runs")
                last = n
        except Exception:
            log("build failed\n" + traceback.format_exc())
        if not args.watch:
            break
        if not launcher_alive():
            build()
            log("launcher gone: final build, watcher stops")
            break
        time.sleep(args.every)


if __name__ == "__main__":
    main()
