"""Chapter 5 results report: one HTML page with every finished run's results and figures.

    report.py            build once from the archives finished so far
    report.py --watch    rebuild whenever a run finishes; exits after the launcher has gone

Output: Tese/src/Output_Plots/chapter5_report/chapter5_results.html, with its figures beside it
(cards/ and groups/). Every figure comes from the project's plot library: the run card
(Plots/results_figures/run_card) for each run, and the Archive/compare overlays (trajectory,
angles, losses, propellant, swarm convergence) for each group: Case A, Case B, the best seed of
each C law, Case D against C_gravity_turn, and the seeds of every C and D case.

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

WT = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-final")
MAIN = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project")
sys.path.insert(0, str(WT / "Tese" / "src"))

import numpy as np                                            # noqa: E402

ROOT = MAIN / "Tese" / "src" / "Output" / "chapter5"
LAUNCH = ROOT / "_launch"
OUT = MAIN / "Tese" / "src" / "Output_Plots" / "chapter5_report"
PAGE = OUT / "chapter5_results.html"
LOG = OUT / "report.log"

LAWS = ["gravity_turn", "cpr", "linear_tangent", "bilinear_tangent", "exp_shooting"]
A = ["A_" + l for l in LAWS + ["apollo", "peg_new"]]
B = ["B_" + l for l in LAWS + ["apollo", "peg_new"]]
C = ["C_" + l for l in LAWS]
D = ["D1_rotation", "D2_no_atmosphere"]
SEEDS = [1, 2, 3, 4, 42]
GRID = {"B_gravity_turn": [(1.5, 1.57), (50.0, 100.0)], "B_apollo": [(1.5, 1.57), (50.0, 100.0)],
        "B_peg_new": [(1.5, 1.57)]}
CONST = {"gravity_turn": [], "cpr": ["rate"], "linear_tangent": ["θi", "θf"],
         "bilinear_tangent": ["θi", "θf", "η"], "exp_shooting": ["a", "b"], "apollo": [], "peg_new": []}
SWARM_TRAJ = {"AB": 250 * 1001, "CD": 750 * 1501}
FINDINGS = {
    "B_gravity_turn": "Finding (T95): two variables for three insertion conditions; the search meets altitude "
                      "and speed and misses γ. Not an orbit. A circularisation burn is open (thesis coordinator).",
    "B_cpr": "Finding (T91): the law never pitches below the horizon, so the burn ends still climbing. "
             "Orbit, but not the 280 km circle. A circularisation burn is open (thesis coordinator).",
    "A_apollo": "Flag (T100): 13.6 m low against its 10 m tolerance. No swarm particle met it and SLSQP stalled "
                "at -16 m, so the swarm point is kept. Circular at 279.986 km; the trim closes it for 0.1 kg.",
}
BOUND_NOTE = "{case}: seeds {seeds} end on the kick's lower bound, γp = 1.5 rad = 85.94° (flag T101). {why}"
_PITCH_FIRST = ("Finding: the law commands its own pitch from the kick on, well below the velocity, so the thrust "
                "starts 16–28° below it; a lower γp would do part of that turn inside the instantaneous kick, which "
                "costs nothing. Reported as is; Case C is not re-flown.")
BOUND_WHY = {
    "C_linear_tangent": _PITCH_FIRST,
    "C_bilinear_tangent": _PITCH_FIRST,
    "C_exp_shooting": _PITCH_FIRST,
    "C_cpr": ("Finding: the law starts its pitch at γp and wants a bigger kick to start its pitch-over sooner, a turn "
              "the instantaneous kick gives for free. Reported as is; Case C is not re-flown."),
    "D2_no_atmosphere": ("Without drag the gravity turn wants a flatter take-off (T99). D2 re-fly planned with a "
                         "wider kick range, not run."),
}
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
            else:
                law = c[2:] if c[0] == "C" else "gravity_turn"
                names = ["λr", "λv", "λγ", "coast", "burn%", "coast start%", "γp"] + CONST[law]
        names = (names + [f"x{i}" for i in range(len(names), len(self.x))])[:len(self.x)]
        return names, b

    def value(self, name):
        return float(self.x[self.names.index(name)]) if name in self.names else None

    def on_bound(self):
        out = []
        for n, v, (lo, hi) in zip(self.names, self.x, self.bounds):
            if n.startswith("λ"):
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
    for c in A + B:
        if (ROOT / c / f"{c}.manifest.json").exists():
            runs.append(Run(c, None, ROOT))
    for c in C + D:
        for s in SEEDS:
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
        cd = job.endswith("_swarm")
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


def draw_group(name, runs):
    """The Archive/compare overlays for a group of runs; returns the figure paths."""
    out = OUT / "groups" / name
    if len(runs) < 2:
        return []
    sig = tuple((r.key, r.mtime) for r in runs)
    if _drawn.get(("group", name)) == sig:
        return sorted(out.glob("compare_*.png"))
    import matplotlib.pyplot as plt
    from Archive import compare
    st = _style(out)
    for old in out.glob("compare_*.png"):
        old.unlink()
    cases = compare.load_all([r.ref for r in runs])
    labels = [r.label for r in runs]
    colours = compare._colours(len(cases))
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
#  The page
# =========================================================================

def kg(v):
    return "-" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:,.1f}".replace(",", " ")


def orbit_text(run):
    r = run.row
    peri, apo = r.get("periapsis_km"), r.get("apoapsis_km")
    if run.orbit_ok:
        return "280 km circular"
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
    head = ("<tr><th>Run</th><th>Propellant left [kg]</th><th>Swarm point [kg]</th><th>SLSQP gain [kg]</th>"
            "<th>Search end</th><th>Coast [s]</th><th>γ<sub>p</sub> [°]</th><th>MECO alt [km]</th>"
            "<th>Lowest after MECO [km]</th><th>Orbit</th><th>On a bound</th><th>Run time [h]</th></tr>")
    body = []
    for r in runs:
        sw, gain, ex = search_cells(r)
        coast = r.value("coast")
        gp = r.value("γp")
        cls = ' class="best"' if best and r.key in best else ""
        note = FINDINGS.get(r.case)
        low = ("-" if r.h_low is None else
               f"<b>{r.h_low:.1f}</b> (descends)" if r.dips else f"{r.h_low:.1f}")
        body.append(
            f"<tr{cls}><td><a href='#card-{r.key}'>{html.escape(r.label)}</a></td>"
            f"<td class='num'><b>{kg(r.prop)}</b></td><td class='num'>{sw}</td><td class='num'>{gain}</td>"
            f"<td>{html.escape(ex)}</td><td class='num'>{'-' if coast is None else f'{coast:,.0f}'.replace(',', ' ')}</td>"
            f"<td class='num'>{'-' if gp is None else f'{math.degrees(gp):.3f}'}</td>"
            f"<td class='num'>{'-' if r.h_meco is None else f'{r.h_meco:.1f}'}</td>"
            f"<td class='num{' warn' if r.dips else ''}'>{low}</td><td>{orbit_text(r)}</td>"
            f"<td>{html.escape(', '.join(r.on_bound()) or '-')}</td>"
            f"<td class='num'>{(r.row.get('wall_clock_s') or 0) / 3600:.1f}</td></tr>")
        if note:
            body.append(f"<tr class='note'><td colspan='12'>{html.escape(note)}</td></tr>")
    return f"<table>{head}{''.join(body)}</table>"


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


def build(watch_note=""):
    runs = finished_runs()
    by = {r.key: r for r in runs}
    done_keys = set(by)
    for r in runs:
        try:
            draw_card(r)
        except Exception:
            log(f"card {r.key} failed\n" + traceback.format_exc())

    def group(name, members):
        try:
            return draw_group(name, members)
        except Exception:
            log(f"group {name} failed\n" + traceback.format_exc())
            return []

    a_runs = [by[c] for c in A if c in by]
    b_runs = [by[c] for c in B if c in by]
    sums = {c: seed_summary(c, runs) for c in C + D}
    c_best = [sums[c]["best"] for c in C if sums[c]]
    d_best = [sums[c]["best"] for c in ["C_gravity_turn"] + D if sums[c]]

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
            "flown, counted in each job's log; a swarm is done at 250 250 (A, B) or 1 125 750 (C, D) "
            "trajectories, then its SLSQP run starts.</p><table><tr><th>Job</th><th>Trajectories</th>"
            f"<th>Swarm done</th><th>Hours</th></tr>{rows}</table></details></section>")
    else:
        flying_table = ""

    sections.append("<section><h2 id='case-a'>Case A: gravity-turn first stage, coast</h2>"
                    + (run_table(a_runs) if a_runs else "<p class='muted'>None finished yet.</p>")
                    + figures_html(group("A", a_runs), "Overlays of the finished Case A laws.") + "</section>")
    sections.append("<section><h2 id='case-b'>Case B: no coast</h2>"
                    + (run_table(b_runs) if b_runs else "<p class='muted'>None finished yet.</p>")
                    + figures_html(group("B", b_runs), "Overlays of the finished Case B laws; "
                                   "runs that do not reach an orbit are marked suborbital or hatched.") + "</section>")

    for title, cases, anchor in (("Case C: open-loop first stage, optimal-control second stage", C, "case-c"),
                                 ("Case D: model study on C_gravity_turn", D, "case-d")):
        parts = [f"<section><h2 id='{anchor}'>{title}</h2>"]
        srows = []
        for c in cases:
            s = sums[c]
            if s:
                b, bl = s["best"], s["best_level"]
                low = (f"<td class='num warn'><b>{b.h_low:.1f}</b> (descends)</td>" if b.dips
                       else f"<td class='num'>{'-' if b.h_low is None else f'{b.h_low:.1f}'}</td>")
                level = ("-" if bl is None else f"{kg(bl.prop)} ({bl.label.split()[-1]})")
                srows.append(f"<tr><td>{c}</td><td class='num'>{s['n']} of 5</td><td>{b.label}</td>"
                             f"<td class='num'><b>{kg(b.prop)}</b></td>{low}<td class='num'>{level}</td>"
                             f"<td class='num'>{kg(s['mean'])}</td><td class='num'>{kg(s['hi'] - s['lo'])}</td></tr>")
                if s["dipping"]:
                    seeds = ", ".join(f"{r.label.split()[-1]} to {r.h_low:.1f} km" for r in s["dipping"])
                    srows.append(f"<tr class='note'><td colspan='8'>{html.escape(DIP_NOTE.format(case=c, seeds=seeds))}"
                                 "</td></tr>")
                kicked = [r for r in runs if r.case == c and "γp at lower" in r.on_bound()]
                if kicked:
                    seeds = ", ".join(r.label.split()[-1] for r in kicked)
                    srows.append(f"<tr class='note'><td colspan='8'>"
                                 f"{html.escape(BOUND_NOTE.format(case=c, seeds=seeds, why=BOUND_WHY.get(c, '')))}"
                                 "</td></tr>")
            else:
                srows.append(f"<tr><td>{c}</td><td class='num'>0 of 5</td><td colspan='6' class='muted'>"
                             "still flying</td></tr>")
        parts.append("<h3>Best of the seeds</h3><table><tr><th>Case</th><th>Seeds done</th><th>Best seed</th>"
                     "<th>Best [kg]</th><th>Lowest after MECO [km]</th><th>Best without a descent [kg]</th>"
                     "<th>Mean [kg]</th><th>Spread [kg]</th></tr>" + "".join(srows) + "</table>"
                     "<p class='muted'>Best, mean and spread over the seeds that reach the 280 km circle. "
                     "“Descends”: the flight drops more than 1 km below its MECO altitude after MECO (flag T99). "
                     "The ranking is not changed by it.</p>")
        if anchor == "case-c":
            parts.append(figures_html(group("C_best", c_best), "Overlays of each C law's best seed."))
        else:
            parts.append(figures_html(group("D_vs_C", d_best),
                                      "D1 and D2 (best seeds) against C_gravity_turn (best seed)."))
        for c in cases:
            mine = [r for r in runs if r.case == c]
            if not mine:
                continue
            best = {sums[c]["best"].key}
            parts.append(f"<details><summary>{c}: all seeds ({len(mine)} of 5)</summary>"
                         + run_table(mine, best=best)
                         + figures_html(group(f"seeds_{c}", mine), f"The seeds of {c} overlaid.") + "</details>")
        parts.append("</section>")
        sections.append("".join(parts))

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

    status = (f"{len(runs)} of 49 runs finished · updated {now()} · "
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
<nav><a href="#case-a">Case A</a><a href="#case-b">Case B</a><a href="#case-c">Case C</a><a href="#case-d">Case D</a><a href="#cards">Run cards</a></nav></header>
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
