"""
RESULTS MATRIX HARNESS

Runs the designed set of trajectories behind Chapter 6 and writes one tidy row
per run, so that the results chapter is assembled from a table rather than read
off twenty plots.

The design is one frozen baseline with **one factor changed at a time**, and
the factors are varied *within* a guidance law rather than across all nine. Two
laws are analysed in depth -- the gravity turn as a passive floor and peg_new as
the closed-loop ceiling -- against indirect_pmp as the optimal reference; five
of the remaining six are flown once each for breadth (classical peg is not
flown, see SHOWCASE_LAWS), and peg_new and apollo once more with no optimiser,
flying the reference's own plan (show_ref_track, show_ref_track_apollo).
Everything else in simulation_parameters.py is a fixed condition of the
experiment and is recorded once, in the manifest, rather than swept. See
Chapter 6 §6.1.

Usage
-----
Run the whole matrix (long — see --smoke first):

    python Tese/src/run_results_matrix.py

Prove every case dispatches, in a couple of minutes, before committing a night
to it:

    python Tese/src/run_results_matrix.py --smoke

One case, in-process, with solver output on screen:

    python Tese/src/run_results_matrix.py --case peg_baseline

A subset at a reduced budget, into its own root so the production set is not
touched (--only takes a comma-separated list of substrings; gt_,peg_ is exactly
the ten cases of Chapter 6 sections 6.2 and 6.3):

    python Tese/src/run_results_matrix.py --only gt_,peg_ --budget 50,100 \
        --out Output/results_matrix_r50x100

A new search for a stored Section 6.4 extremal -- its swarm at another budget
and seed, into its own root, refined afterwards by dev-notes/pmp_swarm_polish.py:

    python Tese/src/run_results_matrix.py --case pmp_vacuum --swarm-extremal \
        --budget 750,1500 --set PSO_SEED=3 --out Output/pmp_budget_750x1500/pmp_vacuum/seed_3

Note what --budget does NOT reach. COAST_METHOD="apogee_check" runs no PSO at
all -- its cost is the Ns=1000 brute grid in solver.py, and every grid point is
a complete ra.run() ascent -- so gt_apogee costs the same at any budget and is
usually the most expensive case in the set. PSO_DIRECT_* is already 50x100 in
the shipped config, so --budget 50,100 leaves the two "direct" cases at full
production fidelity. The two show_ref_track cases
(COAST_METHOD="reference_track") run no search either: they fly the plan stored
in the reference cache, identically at any budget.

Per-case output
---------------
Each case writes the standard three-file archive into its own folder --
Output/results_matrix/<case>/<case>.npz, .json and .manifest.json -- plus one
aggregate results_matrix.csv at the top of results_matrix/. The .npz holds the trajectory together with the channels the
Chapter 6 figures need: the PSO convergence curve, the arc boundary times, the
pseudo-force diagnostics, the theta and t_go histories and, for the segmented
cases, the schedule that flew. Those are solver state, not results: they are
gone the moment the subprocess exits, so anything not captured here costs a
re-run of the case to recover. The manifest records the configuration each case
was actually flown under, which is what makes a case comparable against a run
flown six months later.

The writing itself is Archive/store.save_run, the same call main.py makes for an
interactive run, so a batch case and a hand-flown run are the same kind of
object and load through the same Plots.results_figures._data.load. The figures themselves are built offline from these files
by Plots/results_figures/, which is why SAVE_PLOTS stays False -- firing the
per-run debugging suite for every case would write hundreds of PNGs the chapter
does not use.

Isolation
---------
Each case runs in its **own subprocess**. rocket_ascent.py keeps guidance and
ramp state in module globals, and the solvers reset what they know about; a
fresh interpreter per case removes the whole question rather than relying on
those resets covering every field. It costs a process start against a run
measured in tens of minutes.

Pseudo-forces are deliberately NOT set here. Every solver calls
ra.set_pseudo_forces_for_run() at its own entry point, and the segmented solver
does it per trajectory because its reference build legitimately differs from the
trajectories it then flies. Setting it from the harness would fight that.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time as _time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import numpy as np

from Archive import run_record, store

_HERE = Path(__file__).resolve().parent
OUTPUT_DIR = _HERE / "Output" / "results_matrix"


def _set_output_dir(path):
    """Point the batch at a different root.

    A rehearsal at a reduced budget must not be mistaken for, or overwrite, the
    production set: the case folder names are identical, and only the manifest
    records which budget flew. Giving the rehearsal its own root removes the
    question instead of relying on anyone reading the manifest.
    """
    global OUTPUT_DIR
    candidate = Path(path)
    OUTPUT_DIR = candidate if candidate.is_absolute() else _HERE / candidate
    return OUTPUT_DIR

# The two laws the chapter analyses in depth: a passive floor whose trajectory
# shape comes entirely from the kick and the arc timing, and the strongest
# closed-loop law, which is also one of only two that close under every
# architecture. indirect_pmp is neither -- it is its own architecture and enters
# as the reference the other two are measured against.
DEPTH_LAWS = ["gravity_turn", "peg_new"]

# Flown once each at the baseline for the capability section, reported as a
# single summary table with no per-law prose, so the laws the thesis describes
# are flown without giving each a section it does not earn.
#
# Classical peg was dropped from the matrix on 2026-09-22 (user decision), so
# Chapter 6 flies eight of the nine laws Chapter 4 describes and has to say so.
# The law stays in the code and still flies interactively. The arc-1 waypoint
# targeting planned for pso_coast covers apollo and peg_new only; classical peg
# could not take it anyway, since both converge_peg call sites in
# pso_coast_solver hardcode circular speed and ignore a target's.
SHOWCASE_LAWS = [
    "cpr",
    "linear_tangent",
    "bilinear_tangent",
    "apollo",
    "exp_shooting",
]

# Applied to every case before its own overrides. This is the frozen baseline.
BASELINE = {
    "MULTI_GUIDANCE_ENABLED": False,
    "COAST_METHOD": "pso_coast",
    "INCLUDE_DRAG": True,
    "INCLUDE_LIFT": True,
    "ENABLE_EARTH_ROTATION": True,
    "INCLUDE_PSEUDO_FORCES": True,
    "COMPUTE_CROSS_HEADING_COUNTER_FORCE": True,
    "TARGET_ORBITAL_ALTITUDE": 500e3,
    "TARGET_ORBIT_INCLINATION": 51.6,
    "LAUNCH_LATITUDE": 28.5,
    "ATMOSPHERE_EXIT_METHOD": "dynamic_pressure",
    "DYNAMIC_PRESSURE_THRESHOLD": 1000.0,
    # Pinned, and it has to be. Only the legacy run() honours this setting, so
    # under the config default of "triangular" the one apogee_check case would
    # fly a 45 s triangular pitch-over while every other case flew the
    # instantaneous gamma jump of ra.run_stage1() -- which ignores the setting
    # by design. The architecture comparison of Section 6.2 would then differ in
    # two factors rather than one, invisibly, since nothing downstream reports
    # the kick profile.
    "KICK_PROFILE_MODE": "instantaneous",
    # Each guidance law estimates its own t_go rather than being handed the
    # swarm's planned burn-arc countdown. Set True once and measured at full
    # budget on the four cases it reaches -- show_linear_tangent,
    # show_bilinear_tangent, show_apollo, show_peg -- and it does not pay:
    #
    #   law                J' plan / own      propellant plan / own [kg]
    #   linear_tangent       0.779 / 0.786      19434 / 20282
    #   bilinear_tangent     0.783 / 0.769      19643 / 21236
    #   apollo               0.925 / 0.915      11110 / 11101
    #   peg                 (invalid) / 1.003     ---- /  5925
    #
    # Two of the three valid comparisons favour the law's own estimate, and it
    # wins on propellant by 848 and 1593 kg. A reduced-budget rehearsal had
    # suggested a large gain for the planned countdown; that was
    # under-convergence, not signal.
    #
    # peg is worse than unhelpful under the planned countdown: the swarm
    # reported J'=0.888 and the replayed trajectory scored 7.679 against the
    # same objective -- the optimum was not reproducible, and the archived orbit
    # was e=0.032 with periapsis 80.6 km. Under its own estimate the same case
    # reconciles exactly (1.003) and inserts at 499.82 km, e=9e-5. Suspected
    # cause, NOT yet isolated: GuidanceState is mutated inside the ODE
    # right-hand side, which solve_ivp calls at speculative times, and the
    # planned path builds peg's coefficients from a direct compute_peg_AB rather
    # than the iterative converge_peg, so it is far more sensitive to step
    # timing. Same hazard class as the fairing latch.
    #
    # Sections 6.2 and 6.3 are unaffected either way: gravity_turn computes no
    # guidance at all and peg_new solves its own t_go internally (verified
    # bit-identical to 16 digits). TGO_ESTIMATOR is live again with the flag
    # off, and applies to apollo / linear_tangent / bilinear_tangent.
    #
    # Since 2026-09-11 it applies to apollo alone under pso_coast: the two
    # tangent laws are flown open-loop from swarm-chosen constants and consult
    # no t_go at all (Guidance/linear_tangent_steering.py). The plan-vs-own
    # table above was measured on the old closed-loop tangent form and no
    # longer describes them.
    "TGO_ESTIMATOR": "rocket_equation",
    "GUIDANCE_TGO_USE_PSO_PLAN": False,
    # The closed-loop laws refresh their coefficients once per guidance cycle on
    # the state the integrator accepted, not inside the ODE right-hand side where
    # 96-99 % of refreshes landed on solve_ivp's trial points (decision
    # 2026-09-25; dev-notes/refresh_ab.py, worktree.md §4). Reaches the cases
    # whose Stage 2 is steered by apollo or peg_new under pso_coast, direct or the
    # segmented solver; every other case flies identically either way. Every
    # results-matrix archive flown before this is "in_rhs".
    "GUIDANCE_REFRESH_MODE": "cycle",
    # gt_apogee's coast is flown in the rotating frame with the pseudo-forces,
    # the physics every other case flies, and inserts at their target (decision
    # 2026-09-30). The "inertial" coast converted at SECO with the full w*r*cos(lat)
    # and was measured to credit gt_apogee 0.36-0.70 t (worktree.md §4). Reaches
    # the apogee_check case only.
    "APOGEE_CHECK_COAST_FRAME": "rotating",
    # The kick grid refined by Brent between the best point's neighbours, the
    # direct architecture's grid_brent (decision 2026-10-28; +3.2 kg on gt_apogee,
    # 16 more ascents). Reaches the apogee_check case only.
    "APOGEE_CHECK_BRENT_REFINE": True,
    # The two halves of one nozzle model — see rocket_ascent._get_stage1_isp.
    # Required for the pressure loss of Auxiliary/losses.py to be meaningful.
    "ISP_1_MODE": "pressure",
    "THRUST_1_MODE": "pressure",
    "SAVE_PLOTS": False,
}

# Token budgets for --smoke. Enough to exercise every dispatch path and every
# collection branch; far too few to mean anything numerically.
#
# PMP_REFERENCE_CACHE is redirected, and that redirect is load-bearing: a smoke
# run must never be able to write Tese/src/Output/pmp_reference.npz, which is
# TRACKED IN GIT, took hours to build and is the reference every segmented and
# reference_track case flies against. It has been destroyed that way before.
# Until 2026-09-25 smoke also dropped the reference PSO to 8x4 and built a token
# reference into the redirected file. Now the reference budget is left alone and
# the redirected file is a COPY of the tracked one (_prepare_smoke_reference),
# so smoke flies the production reference: a token one ended its first burn at
# 31.7 km, below the segmented hand-off at 120 km, which SEGMENTED_LAW_TERMINATED_ARCS
# refuses. The copy also makes smoke prove that the production reference loads
# under the production configuration without a rebuild.
SMOKE_BUDGET = {
    "PMP_REFERENCE_CACHE": "Tese/src/Output/pmp_reference_smoke.npz",
    "PSO_N_PARTICLES": 8, "PSO_MAX_GENERATIONS": 4,
    "PSO_COAST_N_PARTICLES": 8, "PSO_COAST_MAX_GENERATIONS": 4,
    "PSO_DIRECT_N_PARTICLES": 8, "PSO_DIRECT_MAX_GENERATIONS": 4,
    "PSO_MG_N_PARTICLES": 8, "PSO_MG_MAX_GENERATIONS": 4,
}


def _prepare_smoke_reference(sim_params, tracked_cache):
    """Put a copy of the tracked PMP reference where smoke reads it, and refuse to
    go on if it does not match the configuration in force (the case would rebuild
    it, at the production budget, into the smoke file).

    Called with the case's configuration applied, for the cases that read the
    reference. The copy is written beside the target and renamed over it, so
    smoke cases run side by side never read a half-written file.
    """
    import filecmp
    import Simulation.segment_reference as segref
    src = Path(tracked_cache)
    if not src.is_absolute():
        src = segref._project_root() / src
    dst = segref._abs_cache_path()
    if src.resolve() == dst.resolve():
        raise SystemExit("smoke must not read the tracked reference cache in place")
    if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
        tmp = dst.with_name("%s.%d.tmp" % (dst.name, os.getpid()))
        shutil.copyfile(src, tmp)
        os.replace(tmp, dst)
    if segref._load_cache(dst, segref._reference_input_key()) is None:
        raise SystemExit(
            "smoke: the tracked reference %s does not match this case's configuration, "
            "so the production run would rebuild it" % src)


def budget_overrides(particles, generations):
    """A uniform PSO budget for every swarm-based architecture.

    This is how --budget applies a reduced budget WITHOUT hand-editing
    simulation_parameters.py: an edited config outlives the experiment and
    silently contaminates every later run, which is why nothing here writes to
    that file.

    PMP_REFERENCE_PSO_* is deliberately excluded. Those two are part of the PMP
    reference cache key, so changing them rebuilds and overwrites the tracked
    Output/pmp_reference.npz -- a ~1 h build, and one that has been triggered by
    accident before. A reduced budget is for the cases being flown, never for
    the cached reference they are measured against.
    """
    p, g = int(particles), int(generations)
    return {
        "PSO_N_PARTICLES": p, "PSO_MAX_GENERATIONS": g,
        "PSO_COAST_N_PARTICLES": p, "PSO_COAST_MAX_GENERATIONS": g,
        "PSO_DIRECT_N_PARTICLES": p, "PSO_DIRECT_MAX_GENERATIONS": g,
        "PSO_MG_N_PARTICLES": p, "PSO_MG_MAX_GENERATIONS": g,
    }


def _parse_sets(pairs):
    """["K=V", ...] -> {K: value}. Values are Python literals where possible."""
    import ast
    out = {}
    for item in pairs:
        if "=" not in item:
            raise SystemExit("--set expects KEY=VALUE, got %r" % item)
        k, _, v = item.partition("=")
        k = k.strip()
        if not k.isupper():
            raise SystemExit("--set key must be an uppercase setting name, got %r" % k)
        try:
            out[k] = ast.literal_eval(v.strip())
        except (ValueError, SyntaxError):
            out[k] = v.strip()
    return out


def _parse_budget(text):
    """'50,100' -> (50, 100)."""
    parts = text.split(",")
    if len(parts) != 2:
        raise SystemExit("--budget wants PARTICLES,GENERATIONS (e.g. 50,100), got %r" % text)
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        raise SystemExit("--budget wants two integers, got %r" % text)


# Section 6.4's three rows: polished PMP extremals, full float64 (see build_matrix).
# The baseline one is the tracked pmp_reference.npz's decision_vector (a test
# keeps the two equal).
PMP_BASELINE_EXTREMAL = [-8.872899717256695e-06, -0.0065468515280599675, -0.9999785690985289,
                         1741.2241903000172, 75.59014899864698, 98.39026111577596,
                         1.5366391567133137]
PMP_VACUUM_EXTREMAL = [-8.113784361954927e-06, -0.0064724315369176525, -0.9999790535627066,
                       2500.0, 73.21423887854357, 98.49945215281618,
                       1.5039448773513222]
PMP_NOROT_EXTREMAL = [-1.1535633320292821e-05, -0.009376902100919071, -0.9999560358205348,
                      2380.4605139671053, 78.89231629929867, 98.90160790709174,
                      1.5391404676413174]

# What the three extremals cost to find, offline: the seed-3 swarm each was
# refined from (its archived row) plus the refinement
# (dev-notes/pmp_swarm_polish.py, coast bound PSO_UB[3] = 3500 s; first pass and
# half-step pass, "total wall time" in
# Output/pmp_polish_launchsite_20261006/logs/<case>_seed_3{,_half}.log, and
# pmp_vacuum_seed_3_c2500{,_half}.log for the vacuum row).
# The matrix re-flies each in about a second, so without these the archive would
# present that second as the cost of the most expensive search in the chapter. The
# refinement's trajectory count is not recorded: its Jacobian flights are not
# in least_squares' nfev.
PMP_BASELINE_SEARCH = dict(n_evaluations=1125000, swarm_wall_clock_s=44349.9,
                           refine_wall_clock_s=2793.0,
                           tail_improvement_frac=4.119707563891331e-08,
                           note="750x1500 swarm (seed 3) + refinement, offline")
PMP_VACUUM_SEARCH = dict(n_evaluations=1125000, swarm_wall_clock_s=77859.4,
                         refine_wall_clock_s=922.0,
                         tail_improvement_frac=6.667251009839871e-06,
                         note="750x1500 swarm (seed 3) + refinement, offline")
PMP_NOROT_SEARCH = dict(n_evaluations=1125000, swarm_wall_clock_s=49926.5,
                        refine_wall_clock_s=2092.0,
                        tail_improvement_frac=1.0373927015367263e-09,
                        note="750x1500 swarm (seed 3) + refinement, offline")


def build_matrix():
    """The 22 production cases, in chapter order.

    The design is one frozen baseline with **one factor changed at a time**, but
    the factors are varied *within* each guidance law rather than across all
    nine. Sections 6.2 and 6.3 each take one law and move it along the axes that
    apply to it; 6.4 is the reference; 6.7 shows breadth at reduced depth.
    Sections 6.5 (losses) and 6.6 (comparison) own no runs -- they re-read the
    rows below through a different lens, which is why the chapter is shorter
    than the matrix is wide.
    """
    cases = []

    # --- Section 6.2: gravity turn ---------------------------------------
    # The passive law carries the physics axes. With alpha = 0 after the kick
    # there is no steering logic to confound the response, which is precisely
    # the argument for isolating rotation and the engine model here rather than
    # on a closed-loop law.
    cases.append(dict(name="gt_baseline", section="6.2", factor="baseline",
                      overrides={"GUIDANCE_MODE": "gravity_turn"}))
    cases.append(dict(name="gt_apogee", section="6.2", factor="architecture",
                      overrides={"GUIDANCE_MODE": "gravity_turn",
                                 "COAST_METHOD": "apogee_check"}))
    # Expected to finish SUBORBITAL, and that is the result being collected, not
    # a failure to be fixed. direct is a single continuous Stage-2 burn with no
    # coast, which is delta-v-marginal and closes only for the explicit
    # terminal-constraint laws; the verdict is empirical (identical at 900 and
    # 5000 evaluations, so a true optimum rather than under-convergence). Paired
    # with peg_direct below it is the argument of the chapter for why coast arcs
    # exist. Reported via periapsis_km, which will be negative.
    # Searched by the nested grid + Brent (gamma_p outside, burn length inside),
    # decision 2026-10-28: it lands on the 250x1000 swarm's point (J 42.07327
    # against 42.07300) with 26 067 trajectories against 250 000.
    cases.append(dict(name="gt_direct", section="6.2", factor="architecture",
                      overrides={"GUIDANCE_MODE": "gravity_turn",
                                 "COAST_METHOD": "direct",
                                 "DIRECT_OPTIMIZER": "grid_brent"}))
    # INCLUDE_DRAG=False is the master no-atmosphere switch: it also drops the
    # fairing and zeroes ambient pressure, so this run flies vacuum thrust and
    # vacuum Isp. It differs from the baseline on two counts, not one.
    cases.append(dict(name="gt_vacuum", section="6.2", factor="atmosphere",
                      overrides={"GUIDANCE_MODE": "gravity_turn",
                                 "INCLUDE_DRAG": False}))
    cases.append(dict(name="gt_norot", section="6.2", factor="rotation",
                      overrides={"GUIDANCE_MODE": "gravity_turn",
                                 "ENABLE_EARTH_ROTATION": False,
                                 "INCLUDE_PSEUDO_FORCES": False,
                                 "COMPUTE_CROSS_HEADING_COUNTER_FORCE": False}))
    # Both halves of the nozzle model move together. Scaling thrust with
    # altitude while holding Isp fixed raises implied mass flow ~8% and burns
    # Stage 1 too fast. Under a constant mode losses.py reports
    # pressure_applicable=False rather than a number, and that absence is the
    # result: a deficit computed against a constant thrust would describe a
    # vehicle that was not simulated.
    cases.append(dict(name="gt_sea_level_engine", section="6.2", factor="engine_model",
                      overrides={"GUIDANCE_MODE": "gravity_turn",
                                 "ISP_1_MODE": "sea_level",
                                 "THRUST_1_MODE": "sea_level"}))

    # --- Section 6.3: powered explicit guidance ---------------------------
    # peg_new takes the architecture axis on the two swarm-based strategies,
    # and the environment is stripped in two steps rather than one: the vacuum
    # run removes the atmosphere from the baseline, and the run below it removes
    # the rotation from the vacuum run. Each comparison is still a single factor
    # against the case directly above it.
    cases.append(dict(name="peg_baseline", section="6.3", factor="baseline",
                      overrides={"GUIDANCE_MODE": "peg_new"}))
    # peg_new ends its own burn on its own t_go (decision 2026-09-25), so the only
    # decision variable left is the kick, searched by the deterministic grid +
    # Brent rather than a 250x1000 swarm on one variable. It therefore differs
    # from gt_direct in the cutoff rule as well as the law: gt_direct's swarm
    # picks the burn length, a law with no terminal targeting having no cutoff
    # of its own to use.
    cases.append(dict(name="peg_direct", section="6.3", factor="architecture",
                      overrides={"GUIDANCE_MODE": "peg_new",
                                 "COAST_METHOD": "direct",
                                 "DIRECT_LAW_TERMINATED_CUTOFF": True,
                                 "DIRECT_OPTIMIZER": "grid_brent"}))
    cases.append(dict(name="peg_vacuum", section="6.3", factor="atmosphere",
                      overrides={"GUIDANCE_MODE": "peg_new",
                                 "INCLUDE_DRAG": False}))
    # Read against peg_vacuum, not against peg_baseline: the one factor between
    # them is the rotation. Together they give the idealised case -- no air, no
    # rotating frame -- which is the closest the flyable law comes to the
    # conditions the indirect reference is derived on.
    cases.append(dict(name="peg_vacuum_norot", section="6.3", factor="rotation",
                      overrides={"GUIDANCE_MODE": "peg_new",
                                 "INCLUDE_DRAG": False,
                                 "ENABLE_EARTH_ROTATION": False,
                                 "INCLUDE_PSEUDO_FORCES": False,
                                 "COMPUTE_CROSS_HEADING_COUNTER_FORCE": False}))

    # --- Section 6.4: the reference ---------------------------------------
    # Needs the large PSO budget; a reduced one leaves it far from a closed
    # orbit and it is convergence-limited rather than broken. Since 2026-09-16
    # it carries the rotating-frame pseudo-forces in both stages like every
    # other case (INDIRECT_PMP_STAGE2_FRAME = "rotating_pseudo_forces"); the
    # costate equations stay as published and omit the terms' sub-percent
    # partials -- see pseudo_forces_flown in the collected row and the
    # force_model_note of Plots/results_figures/_data.py.
    #
    # The next three rows are POLISHED extremals, re-flown from their decision
    # vectors rather than swarmed (decision 2026-09-25, reversing 2026-09-17's "raw
    # swarm only"): the swarm alone does not find the PMP optimum, and pmp_baseline must
    # be the very extremal that show_ref_track, show_ref_track_apollo and the
    # segmented waypoints follow -- the tracked pmp_reference.npz, whose
    # decision_vector is this one. Each came from a seed-3 swarm refined by
    # dev-notes/pmp_swarm_polish.py (Levenberg-Marquardt on the orbit and
    # duration-stationarity conditions, half-step), all three from a 750x1500 swarm
    # (dev-notes/pmp-references-750x1500-plan-2026-10-04.md), refined on 2026-10-06
    # with the PMP coast bound PSO_UB[3] = 3500 s (2500 s for pmp_vacuum, below).
    cases.append(dict(name="pmp_baseline", section="6.4", factor="reference",
                      overrides={"GUIDANCE_MODE": "indirect_pmp"},
                      extremal=dict(
                          x=PMP_BASELINE_EXTREMAL,
                          source="Output/pmp_polish_launchsite_20261006/pmp_baseline/"
                                 "seed_3_half/ls3500half_s3_start0_20261006_131915 (seed 3, "
                                 "750x1500 swarm + half-step polish; = pmp_reference.npz)",
                          seed=3, swarm_budget=[750, 1500], search=PMP_BASELINE_SEARCH)))
    # Seed 3's half-step extremal (user decision), refined with its own coast bound
    # of 2500 s (user decision 2026-10-06). Without drag nothing penalises a low
    # pass, and with 3500 s the family runs on to a coast that grazes the surface
    # (lowest point 4.3 km) until the trajectory reaches the ground. At 2500 s the
    # coast is pinned at the bound, where the one-sided coast condition holds.
    cases.append(dict(name="pmp_vacuum", section="6.4", factor="reference",
                      overrides={"GUIDANCE_MODE": "indirect_pmp",
                                 "INCLUDE_DRAG": False,
                                 "PSO_UB": [1.0, 1.0, 1.0, 2500.0, 100.0, 100.0, 1.57]},
                      extremal=dict(
                          x=PMP_VACUUM_EXTREMAL,
                          source="Output/pmp_polish_launchsite_20261006/pmp_vacuum/"
                                 "seed_3_c2500_half/c2500half_s3_start0_20261006_135036 "
                                 "(seed 3, 750x1500 swarm + half-step polish, coast <= 2500 s)",
                          seed=3, swarm_budget=[750, 1500], search=PMP_VACUUM_SEARCH)))
    # The reference of gt_norot's environment, which had none (thesis flag T17):
    # the same three switches, so the two match on every key sec65_losses
    # compares. Built by the pmp_baseline recipe -- 750x1500 from five seeds, each
    # refined (dev-notes/pmp-references-750x1500-plan-2026-10-04.md). Seed 3's
    # half-step extremal is kept, as for pmp_baseline (user decision). Its gamma_p
    # continuation ends where the next step no longer converges, at a 2380 s coast
    # inside the 3500 s bound; its final burn is a 2.9 s circularisation.
    cases.append(dict(name="pmp_norot", section="6.4", factor="reference",
                      overrides={"GUIDANCE_MODE": "indirect_pmp",
                                 "ENABLE_EARTH_ROTATION": False,
                                 "INCLUDE_PSEUDO_FORCES": False,
                                 "COMPUTE_CROSS_HEADING_COUNTER_FORCE": False},
                      extremal=dict(
                          x=PMP_NOROT_EXTREMAL,
                          source="Output/pmp_polish_launchsite_20261006/pmp_norot/"
                                 "seed_3_half/ls3500half_s3_start0_20261006_130738 (seed 3, "
                                 "750x1500 swarm + half-step polish)",
                          seed=3, swarm_budget=[750, 1500], search=PMP_NOROT_SEARCH)))

    # --- Section 6.7: capability showcase ---------------------------------
    for law in SHOWCASE_LAWS:
        cases.append(dict(name="show_" + law, section="6.7", factor="law_breadth",
                          overrides={"GUIDANCE_MODE": law}))
    # peg_new handed the reference's plan, with no optimiser: the kick, the
    # state where the reference's first burn ends (the arc-1 target) and the
    # coast length come from the tracked pmp_reference.npz; both burns end on
    # peg_new's own t_go. Read against pmp_baseline -- its gap is the law's
    # tracking loss -- and NOT against peg_baseline, from which it differs in
    # the arc-1 target, who picks the kick and coast, and the cutoff rule at
    # once. Deterministic and seconds long, so --budget and --smoke do not
    # touch it (under --smoke it flies a copy of the tracked reference). Its coast
    # ends where the flight climbs through the target altitude, not after the
    # reference's coast length (user, 2026-10-07; see REFERENCE_TRACK_COAST_MODE).
    cases.append(dict(name="show_ref_track", section="6.7",
                      factor="reference_tracking",
                      overrides={"GUIDANCE_MODE": "peg_new",
                                 "COAST_METHOD": "reference_track",
                                 "REFERENCE_TRACK_COAST_MODE": "target_altitude"}))
    # The same plan flown by apollo, the other law that takes a full terminal
    # state. A fixed-time law, so its arc 1 ends at the reference's own cutoff
    # instant rather than on its own t_go; its coefficients are refreshed
    # outside the ODE (see reference_track_solver). Read against pmp_baseline and
    # show_ref_track, not against show_apollo. Same coast rule as show_ref_track
    # (user, 2026-10-07).
    cases.append(dict(name="show_ref_track_apollo", section="6.7",
                      factor="reference_tracking",
                      overrides={"GUIDANCE_MODE": "apollo",
                                 "COAST_METHOD": "reference_track",
                                 "REFERENCE_TRACK_COAST_MODE": "target_altitude"}))
    # Two runs on ONE law combination, differing only in who picks the hand-off
    # altitude. The fixed run flies the schedule as written; the optimised run
    # appends the non-first activation altitudes to the PSO decision vector and
    # lets the swarm place them. The comparison is the point: whether the
    # optimiser agrees with the atmospheric/exoatmospheric division of
    # Chapter 4, and what the hand-off altitude is worth if it does not.
    # peg_new ends both of its burns (decision 2026-09-25): arc 1 aims at the PMP
    # reference's coast start and stops on peg_new's own t_go, arc 3 aims at the
    # orbit and stops the same way, so the swarm picks only the kick, the coast
    # and (opt_alt) the hand-off. The swarm-timed form aimed both burns at the
    # orbit. The optimised hand-off is capped at 0.98x the coast-start altitude.
    cases.append(dict(name="show_seg_fixed_alt", section="6.7", factor="segmented",
                      overrides={"MULTI_GUIDANCE_ENABLED": True,
                                 "MULTI_GUIDANCE_OPTIMIZE_ALTITUDES": False,
                                 "SEGMENTED_LAW_TERMINATED_ARCS": True,
                                 "GUIDANCE_SEGMENTS": [("gravity_turn", 0.0),
                                                       ("peg_new", 120e3)]}))
    cases.append(dict(name="show_seg_opt_alt", section="6.7", factor="segmented",
                      overrides={"MULTI_GUIDANCE_ENABLED": True,
                                 "MULTI_GUIDANCE_OPTIMIZE_ALTITUDES": True,
                                 "SEGMENTED_LAW_TERMINATED_ARCS": True,
                                 "GUIDANCE_SEGMENTS": [("gravity_turn", 0.0),
                                                       ("peg_new", 120e3)]}))
    return cases


# =========================================================================
#  The Chapter 5 set: Ascent Cases A to D (thesis Section 5.4)
# =========================================================================

OPEN_LOOP_LAWS = ["cpr", "linear_tangent", "bilinear_tangent", "exp_shooting"]
CLOSED_LOOP_LAWS = ["apollo", "peg_new"]

# Section 4.3.1: the references' five seeds.
CH5_SEEDS = [1, 2, 3, 4, 42]

# The common ascent of Section 5.4.1 and the settings of its searches. Every setting
# the thesis names is pinned here rather than left to the config.
BASELINE_CH5 = {
    **BASELINE,
    "ENABLE_EARTH_ROTATION": False, "INCLUDE_PSEUDO_FORCES": False,
    "COMPUTE_CROSS_HEADING_COUNTER_FORCE": False,
    "TARGET_ORBITAL_ALTITUDE": 280e3,
    "FAIRING_JETTISON_MODE": "altitude", "ALT_NO_ATMOSPHERE": 65e3,
    "TIME_TO_START_KICK": 7.5,
    # The drag polar and the nozzle deficit act in both stages: the exponential
    # atmosphere has no cut-off.
    "STAGE2_DRAG": True, "THRUST_2_MODE": "pressure",
    "STAGE1_LAW": "gravity_turn",
    # CPR without the horizontal clamp (user, 2026-12-10); the b0b3e66 batch flew it with.
    "CPR_HORIZONTAL_CLAMP": False,
    # The kick belongs to the gravity turn (user, 2026-12-10; the b0b3e66 batch flew the
    # gamma jump for every first stage). Every gravity-turn first stage opens with a
    # pitch-and-hold at gamma_p. A steered first stage (C) flies no kick: each law decides
    # its initial pitch. A second pitch-over at Stage-2 ignition (GT_STAGE2_PITCH_HOLD) is
    # D3's alone (user, 2026-12-11): A and B keep the gravity turn with one pitch-over.
    "GRAVITY_TURN_KICK": "pitch_hold",
    "STAGE1_STEERED_KICK": False,
    # gamma_p's lower bound 1.45 rad (not 1.50) in every Case: held, the same flight needs a
    # lower value than jumped, the more so the larger the kick (B_gravity_turn: 1.5135 held
    # = 1.5447 jumped). Stage 1 separates underground below ~1.517 jumped and ~1.46 held
    # (measured 2026-12-10), so 1.45 reaches as far past that edge as 1.50 did.
    "PSO_DIRECT_LB": [1.45, 50.0],
    "DIRECT_GRID_GAMMA_P_BOUNDS": (1.45, 1.57),
    "INDIRECT_PMP_TRANSVERSALITY": "duration_stationarity",
    "INDIRECT_PMP_STAGE2_FRAME": "rotating_pseudo_forces",
    # A and B at 250x1000, C and D at 750x1500.
    "PSO_COAST_N_PARTICLES": 250, "PSO_COAST_MAX_GENERATIONS": 1000,
    "PSO_DIRECT_N_PARTICLES": 250, "PSO_DIRECT_MAX_GENERATIONS": 1000,
    "PSO_N_PARTICLES": 750, "PSO_MAX_GENERATIONS": 1500,
    # One coast bound for A, C and D, so that A and C differ in the steering alone.
    # 3000 s (user, 2026-12-04): the swarm and the SLSQP polish both read it. Measured on
    # A_gravity_turn, the propellant grows with the coast up to that bound
    # (19 803 kg at 2000 s, 19 886 kg at 3000 s, lowest coast point 207 -> 193 km).
    # A_gravity_turn (batch 3) and A_exp_shooting (re-flown 2026-12-13) have their own
    # ranges, with their optimum inside: 3752 s and 2711 s (build_chapter5).
    # Coast floor 10 s, arc-1 floor 5 % (user, 2026-12-05). A zero coast, or a coast that
    # starts at ignition, is a corner where SLSQP sees a stationary point: A_linear_tangent
    # stopped at 0 s / 18 913 kg, and with the 10 s floor alone at 10 s with arc 1 at 0 %
    # (18 875 kg). With both floors its polish climbs to a 2297 s coast, 20 546 kg.
    "PSO_COAST_LB": [10.0, 0.0, 5.0, 1.45],
    "PSO_COAST_UB": [3000.0, 100.0, 100.0, 1.57],
    "PSO_LB": [-1.0, -1.0, -1.0, 10.0, 0.0, 5.0, 1.45],
    "PSO_UB": [1.0, 1.0, 1.0, 3000.0, 100.0, 100.0, 1.57],
    "PSO_DIRECT_W_FPA": 3.0,                 # Section 5.4.4
    # One swarm, run to its last generation, then one SLSQP run from its champion (user,
    # 2026-12-06; no stall hand-off, no restart rounds, no Nelder-Mead). SLSQP stops when
    # an iteration gains under 0.01 kg with the orbit miss under 0.1 of the feasibility
    # tolerances (summed), or after 10 iterations without progress when the orbit cannot
    # be met; 1000 iterations is only a cap. Re-polishing the twelve archived Chapter 5
    # swarm points with central differences (2026-12-06): nine ended on that test in 4
    # to 177 iterations (A and C within 0.02 kg of their best feasible iterate);
    # A_apollo (altitude in 2 m steps; its tolerance is now 10 m, see build_chapter5) and
    # B_cpr stalled infeasible; A_peg_new's mode 0 point was 0.2 kg below its swarm
    # point, which is kept. With the old ftol = 1e-12 the same runs took up to 447
    # iterations or hit the cap. The grid + Brent cases of B are not swarms and are not
    # polished. B_cpr cannot reach the orbit (left as is, user, 2026-12-06): the law
    # never pitches below the horizon (Guidance/cpr_guidance.py), so a burn without a
    # coast ends climbing, gamma = +0.44 deg at the 1 deg/s rate bound, at 2 and 3 deg/s.
    "COAST_REFINE": False, "DIRECT_REFINE": False,
    "SWARM_LOCAL_POLISH": "slsqp",
    "SLSQP_STOP_KG": 0.01, "SLSQP_STOP_MISS": 0.1, "SLSQP_STALL_ITER": 10,
    "SLSQP_MAX_ITER": 1000,
    # Bilinear mid-span fraction up to 0.97 (k = 31; user, 2026-12-05). With a long coast
    # the mid-span falls in it and arc 1 makes nearly the whole pitch change: at 0.9 the
    # A_bilinear_tangent polish sat on the bound, at 0.97 it converges at eta = 0.941 (+2 kg).
    "PSO_COAST_BTS_MID_UB": 0.97,
    # CPR pitch rate down to 0.001 deg/s (user, 2026-12-06; the config default, which the
    # Chapter 6 matrix flies, stays 0.02). A_cpr's polish ended on 0.02 deg/s; with
    # 0.001 it converges inside the box, 20 574.3 kg (+0.5 kg). Read by A and B.
    "PSO_COAST_CPR_THETA_DOT_LB_DEG": 0.001,
}


def build_chapter5():
    """The 26 flights of Section 5.4: seven second-stage laws in A, seven in B, five
    first-stage laws in C, seven in D (two models, a second pitch-over, a load limit, a
    terrain floor, two fairing rules)."""
    cases = []

    def add(name, factor, **overrides):
        cases.append(dict(name=name, section="5.4", factor=factor, overrides=overrides))

    laws = ["gravity_turn"] + OPEN_LOOP_LAWS + CLOSED_LOOP_LAWS
    for law in laws:
        # The closed-loop laws' altitude tolerance is 10 m (user, 2026-12-06). Refreshed
        # once per guidance cycle, their final altitude moves in steps of about 2 m between
        # decision vectors 1e-6 apart: A_apollo's swarm point missed by 2.7 m and its
        # polish could not get under it. 10 m is worth 0.04 kg (a two-burn correction,
        # v*dh/2r = 6 mm/s at 22.9 t); the speed and flight-path tolerances stay (it met
        # both: 0.004 m/s, 1e-6 deg). Read only by the swarm's exit flag and
        # the polish, so B's grid + Brent closed-loop cases do not take it.
        own = {"FEAS_DH_M": 10.0} if law in CLOSED_LOOP_LAWS else {}
        if law == "gravity_turn":
            # Coast 2500-4000 s (user, 2026-12-12; batch 3). Batch 2 ended on the 3000 s
            # bound, 19 885.5 kg; with this range its five seeds converge inside, at
            # 3747-3752 s, 19 984.2-19 984.7 kg.
            own = {"PSO_COAST_LB": [2500.0, 0.0, 5.0, 1.45],
                   "PSO_COAST_UB": [4000.0, 100.0, 100.0, 1.57]}
        if law == "exp_shooting":
            # Coast 1000-4000 s (user, 2026-12-13). With 10-3000 s batches 1 and 2 ended in
            # a short-coast local optimum, 44 s and 18 679 kg. With this range four of five
            # seeds converge inside, at 2711 s, 20 592.8 kg; seed 42 ends on the 1000 s
            # bound, 19 692.0 kg.
            own = {"PSO_COAST_LB": [1000.0, 0.0, 5.0, 1.45],
                   "PSO_COAST_UB": [4000.0, 100.0, 100.0, 1.57]}
        add("A_" + law, "case_A", GUIDANCE_MODE=law, COAST_METHOD="pso_coast", **own)
    for law in laws:
        if law in OPEN_LOOP_LAWS:            # [gamma_p, burn, c2]: swarm
            search = {"DIRECT_OPTIMIZER": "pso", "DIRECT_OPEN_LOOP_CONSTANTS": True}
            if law == "exp_shooting":
                # Without a coast the last burn must end below the horizon. A's box
                # (a >= 0, b <= 0.005) keeps the pitch above it: the first batch ended
                # on a = 0 with gamma 0.29 deg at cutoff. Widened (user, 2026-12-05) to
                # a >= -0.5, b <= 0.05, where batch 2 ended on b's bound, 18 020.0 kg.
                # Batch 3 (user, 2026-12-12): b <= 0.10 /s with |a| <= 1e-10 rad. The law
                # is theta = a exp(b t), so a shrinks as b grows: with the old range of a
                # the pitch spins so fast that a flight takes minutes. Five seeds converge
                # inside, b = 0.079-0.098 /s, 18 022.1-18 022.3 kg.
                search.update(PSO_COAST_EXP_A_LB=-1e-10, PSO_COAST_EXP_A_UB=1e-10,
                              PSO_COAST_EXP_B_UB=0.10)
        else:                                # one or two variables: nested grid + Brent
            search = {"DIRECT_OPTIMIZER": "grid_brent", "DIRECT_REFINE": False,
                      "DIRECT_OPEN_LOOP_CONSTANTS": False,
                      "DIRECT_LAW_TERMINATED_CUTOFF": law == "peg_new"}
        add("B_" + law, "case_B", GUIDANCE_MODE=law, COAST_METHOD="direct", **search)
    for law in ["gravity_turn"] + OPEN_LOOP_LAWS:
        add("C_" + law, "case_C", GUIDANCE_MODE="indirect_pmp", STAGE1_LAW=law)
    # D re-searches C_gravity_turn under another model. INCLUDE_DRAG=False is the
    # no-atmosphere switch: drag, lift, back-pressure and fairing all go.
    add("D1_rotation", "case_D", GUIDANCE_MODE="indirect_pmp", ENABLE_EARTH_ROTATION=True,
        INCLUDE_PSEUDO_FORCES=True, COMPUTE_CROSS_HEADING_COUNTER_FORCE=True)
    # D2 has its own kick and coast ranges (user, 2026-12-09/11): without drag nothing
    # trades against a flat, low climb, so the kick may start the ascent flatter. With the
    # pitch-and-hold kick, Stage 1 separates underground below gamma_p ~ 1.358 rad in
    # vacuum (measured 2026-12-11: 1.355 crashes, 1.360 separates at 2.1 km, -8.8 deg);
    # the lower bound sits just under that edge, so the swarm finds the edge itself. The
    # first batch's best seeds sat on its kick bound (1.50 jumped, 1.421 held) and on the
    # 3000 s coast bound, hence 4000 s. The upper bound is 1.50 rad held (user, 2026-12-12;
    # batch 3): batch 2 cut it at 1.45 to shut out the short-coast family near 1.46 rad, and
    # its seed ended on that bound without reaching the orbit. No minimum altitude (user,
    # 2026-12-09): the best flight skims the ground, which SLSQP therefore takes as a
    # constraint (user, 2026-12-13). Batch 3's five swarms end in the short-coast family,
    # 20 925-21 121 kg; SLSQP with the constraint takes them to 22 633.3-22 639.0 kg.
    add("D2_no_atmosphere", "case_D", GUIDANCE_MODE="indirect_pmp", INCLUDE_DRAG=False,
        PSO_LB=[-1.0, -1.0, -1.0, 10.0, 0.0, 5.0, 1.35],
        PSO_UB=[1.0, 1.0, 1.0, 4000.0, 100.0, 100.0, 1.50], SLSQP_GROUND_CONSTRAINT=True)
    # D3 is B_gravity_turn with a second pitch-over at Stage-2 ignition (user, 2026-12-11).
    # Without a coast the gravity turn cannot level off at 280 km: with alpha = 0 its path
    # stops turning as the speed nears circular, and the kick alone sets where that is
    # (level insertion at 199.8 km). A Stage-2 pitch-and-hold at gamma_ign + delta2 lets
    # it: measured 2026-12-11, delta2 = -30.5 deg levels at 280 km (17 937 kg), and the
    # hold is never released (time constant v/a_T 185-330 s against a 273 s burn), so the
    # second stage flies a constant pitch of -0.6 deg. -10 deg reached 205 km, hence -45.
    # Swarmed: three variables [gamma_p, burn, delta2] at B's budget, one swarm per seed.
    add("D3_stage2_pitchover", "case_D", GUIDANCE_MODE="gravity_turn", COAST_METHOD="direct",
        DIRECT_OPTIMIZER="pso", DIRECT_OPEN_LOOP_CONSTANTS=True,
        GT_STAGE2_PITCH_HOLD=True, GT_STAGE2_KICK_BOUNDS_DEG=[-45.0, 0.0])
    # D4 is C_bilinear_tangent with the peak q*alpha held to 168 kPa deg, the rule of thumb
    # quoted by Edberg and Costa (2022, p. 575), as a constraint of the search (swarm penalty
    # + SLSQP inequality), not a clamp on alpha (user, 2026-12-11). Batch 1's C_bilinear_tangent
    # flew 7.5x that. The bilinear, not the linear tangent: the linear tangent cannot take a
    # gravity turn's pitch (its closest fit peaks at 1 638 kPa deg), so under the limit it
    # must climb near-vertically through max q (~6 t lost, measured with a PEG second stage);
    # the bilinear fits it to 0.65 deg and loses nothing measurable (scratch, 2026-12-11).
    add("D4_load_limit", "case_D", GUIDANCE_MODE="indirect_pmp", STAGE1_LAW="bilinear_tangent",
        QALPHA_LIMIT_KPA_DEG=168.0)
    # D5 is D2 with a terrain floor (user, 2026-12-11): once above 10 km (Everest 8.85 km),
    # the flight never comes back below it. Batch 1's best D2 seed coasted down to 0.66 km;
    # the floor cost 19 kg there (SLSQP from that point, 2026-12-11). Its kick keeps batch
    # 2's 1.45 rad upper bound: that run is final, 22 614.0 kg at 1.424 rad.
    add("D5_vacuum_floor", "case_D", GUIDANCE_MODE="indirect_pmp", INCLUDE_DRAG=False,
        PSO_LB=[-1.0, -1.0, -1.0, 10.0, 0.0, 5.0, 1.35],
        PSO_UB=[1.0, 1.0, 1.0, 4000.0, 100.0, 100.0, 1.45], ALTITUDE_FLOOR_KM=10.0)
    # D6 flies B_peg_new (fast, reaches the orbit) under the two other fairing rules; the
    # third, the 65 km crossing, is B_peg_new itself (user, 2026-12-11). Both thresholds are
    # crossed downward: q below 1000 Pa (~140 s, just before MECO, 73 km on batch 1's flight)
    # or the free-molecular heating 1/2 rho v^3 below 1135 W/m^2 (~202 s, 145 km).
    peg = dict(GUIDANCE_MODE="peg_new", COAST_METHOD="direct", DIRECT_OPTIMIZER="grid_brent",
               DIRECT_REFINE=False, DIRECT_OPEN_LOOP_CONSTANTS=False,
               DIRECT_LAW_TERMINATED_CUTOFF=True, FAIRING_JETTISON_MODE="atmosphere_exit",
               DYNAMIC_PRESSURE_THRESHOLD=1000.0, AEROTHERMAL_FLUX_THRESHOLD=1135.0)
    add("D6_fairing_q", "case_D", ATMOSPHERE_EXIT_METHOD="dynamic_pressure", **peg)
    add("D6_fairing_flux", "case_D", ATMOSPHERE_EXIT_METHOD="aerothermal_flux", **peg)
    return cases


SUITES = {"results_matrix": "the 22 cases of build_matrix",
          "chapter5": "the 26 flights of Section 5.4, at their own budgets"}
SUITE = "results_matrix"


def set_suite(name):
    """Select the run set; the default output root follows it."""
    global SUITE, OUTPUT_DIR
    if name not in SUITES:
        raise SystemExit("unknown suite %r — known: %s" % (name, ", ".join(SUITES)))
    SUITE = name
    OUTPUT_DIR = _HERE / "Output" / name


def suite_baseline():
    return BASELINE_CH5 if SUITE == "chapter5" else BASELINE


def suite_cases():
    return build_chapter5() if SUITE == "chapter5" else build_matrix()


# =========================================================================
#  Worker — one case, in this process
# =========================================================================

def _apply(sim_params, overrides):
    """Set overrides on the config module, refusing to invent new settings.

    A typo in an override name would otherwise be a silent no-op that quietly
    ran the baseline instead of the case, which is the one failure this harness
    must not have.
    """
    for key, value in overrides.items():
        if not hasattr(sim_params, key):
            raise AttributeError(
                "%r is not a setting in simulation_parameters.py — refusing to "
                "create it, since an override that names nothing would silently "
                "run the baseline instead of this case." % key)
        setattr(sim_params, key, value)


def _architecture(sim_params):
    """The dispatch level actually in force, in main.py's precedence order."""
    return run_record.architecture(sim_params)


def _refine_extra(refine):
    """The swarm point a local refinement started from, for the archive (empty when
    the run was not refined)."""
    if not refine:
        return {}
    return {'refine_' + k: v for k, v in refine.items()}


def _dispatch(sim_params, case=None):
    """Run one trajectory.

    Returns ``(time, data, thrust, alpha, result, J, history, extra)``.

    ``result`` is the solver's result dict where there is one; the apogee_check
    path has no such dict, so one is synthesised from the trajectory it returns
    to keep the collection code below uniform. ``extra`` carries whatever a
    particular architecture knows and the others do not.

    Every architecture puts its optimiser's best point in ``extra`` as
    ``decision_vector``, full float64, which lands in the .npz. Until
    2026-09-17 it existed only as the solver's rounded console printout, and a
    PMP vector copied from that printout missed the archived insertion by 107 m
    and 0.14 m/s when re-flown -- no good as the start of a polish, and no way
    to re-fly an archived case exactly. Layout per architecture: see
    Tese/worktree.md section 2.12b.
    """
    arch = _architecture(sim_params)

    # Solvers are imported here, AFTER the overrides are applied, so that any
    # module-level constant derived from the configuration sees the case value.
    if arch == "segmented":
        import Simulation.segmented_guidance_solver as seg
        out = seg.run_segmented(verbose=True)
        # The schedule is the identity of a segmented run and exists nowhere
        # else once this process exits: GUIDANCE_MODE is ignored entirely under
        # MULTI_GUIDANCE_ENABLED, so the config cannot be read back to recover
        # which laws actually flew. Flattened to plain types here because the
        # _Segments object is neither JSON- nor npz-serialisable.
        _sched = list(out['segs'].schedule)
        _alts = out.get('optimized_altitudes')
        extra = {
            'segment_laws': [str(m) for m, _a in _sched],
            'segment_altitudes': [float(a) for _m, a in _sched],
            'optimized_altitudes': ([float(a) for a in _alts] if _alts else []),
            'decision_vector': [float(v) for v in out['best_x']],
        }
        _cs = out['segs'].coast_start
        if _cs is not None:
            # SEGMENTED_LAW_TERMINATED_ARCS: x = [dtc, gamma_p] (+ altitude
            # fractions); the burns are outputs, so the arc-1 target and what arc 1
            # reached are the flight's record, named as reference_track archives them.
            _res = out['result']
            extra.update({
                'arc1_target': [float(_cs.r), float(_cs.v), float(_cs.gamma)],
                'arc1_achieved': ([float(v) for v in _res['y_arc1_end'][1:5]]
                                  if 'y_arc1_end' in _res else [float('nan')] * 4),
                't_arc1_end': float(_res['t_arc2_start']),
                't_arc3_start': float(_res.get('t_arc3_start', float('nan'))),
                't_arc3_end': float(_res['t_arc3_end']),
            })
        return (out['time'], out['data'], out['thrust'], out['alpha'],
                out['result'], out['best_f'], seg.LAST_PSO_MG_HISTORY, extra)

    if arch == "indirect_pmp":
        from Simulation.indirect_pso_solver import run_pso_optimization, run_indirect_full
        import Simulation.indirect_pso_solver as ips
        ext = (case or {}).get("extremal")
        if ext:
            # A stored extremal, re-flown: no search. PSO_SEED and the budget in the
            # manifest are the batch's, not this point's, so its provenance goes in
            # the archive beside it.
            params = [float(v) for v in ext["x"]]
            time_a, data, thrust, alpha, _, result = run_indirect_full(params, verbose=True)
            J = float(ips.compute_augmented_objective(result))
            extra = {'decision_vector': params, 'extremal_source': ext["source"],
                     'extremal_seed': int(ext["seed"]),
                     'extremal_swarm_budget': [int(v) for v in ext["swarm_budget"]],
                     # This run is one flight; the search behind it ran offline.
                     'n_evaluations': 1}
            search = ext.get("search")
            if search:
                extra.update({
                    'search_n_evaluations': int(search["n_evaluations"]),
                    'search_wall_clock_s': float(search["swarm_wall_clock_s"]
                                                 + search["refine_wall_clock_s"]),
                    'search_refine_wall_clock_s': float(search["refine_wall_clock_s"]),
                    'search_tail_improvement_frac': float(search["tail_improvement_frac"]),
                    'search_note': str(search["note"])})
            return (time_a, data, thrust, alpha, result, J, None, extra)
        params, J = run_pso_optimization(verbose=True)
        time_a, data, thrust, alpha, _, result = run_indirect_full(params, verbose=True)
        import Simulation.hybrid_search as hybrid
        return (time_a, data, thrust, alpha, result, J, ips.LAST_PSO_HISTORY,
                {'decision_vector': [float(v) for v in params],
                 'stage1_law': str(sim_params.STAGE1_LAW), **hybrid.archive_extra()})

    if arch == "pso_coast":
        from Simulation.pso_coast_solver import (run_pso_coast_optimization,
                                                 run_pso_coast_full)
        import Simulation.pso_coast_solver as pcs
        import Simulation.hybrid_search as hybrid
        params, J = run_pso_coast_optimization(verbose=True)
        time_a, data, thrust, alpha, _, result, _, _ = run_pso_coast_full(params, verbose=True)
        return (time_a, data, thrust, alpha, result, J, pcs.LAST_PSO_COAST_HISTORY,
                {'decision_vector': [float(v) for v in params],
                 **_refine_extra(pcs.LAST_COAST_REFINE), **hybrid.archive_extra()})

    if arch == "reference_track":
        # No search: the reference cache supplies the plan and peg_new ends both
        # burns. decision_vector is therefore the REFERENCE's (indirect layout),
        # the plan this case was handed; what it flew is realised_schedule.
        import Simulation.reference_track_solver as rts
        from Simulation.pso_coast_solver import compute_coast_objective
        time_a, data, thrust, alpha, _, result, _, _ = rts.run_reference_track(verbose=True)
        return (time_a, data, thrust, alpha, result, compute_coast_objective(result),
                None, rts.archive_extra())

    if arch == "direct":
        from Simulation.direct_pso_solver import (run_direct_optimization,
                                                  run_pso_direct_full)
        import Simulation.direct_pso_solver as dps
        import Simulation.hybrid_search as hybrid
        params, J = run_direct_optimization(verbose=True)
        time_a, data, thrust, alpha, _, result, _, _ = run_pso_direct_full(params, verbose=True)
        extra = {'decision_vector': [float(v) for v in params],
                 **_refine_extra(dps.LAST_DIRECT_REFINE), **hybrid.archive_extra()}
        # grid_brent: the whole landscape it searched, which no re-run can recover
        # without paying for it again.
        for k, v in (dps.LAST_DIRECT_GRID or {}).items():
            extra['direct_grid_' + k] = v
        return (time_a, data, thrust, alpha, result, J, dps.LAST_PSO_DIRECT_HISTORY, extra)

    if arch == "apogee_check":
        from Simulation import solver
        from Simulation import rocket_ascent as ra
        # The kick SEARCH must run with SINGLE_BURN_FULL_SIMULATION False -- that
        # is the optimiser's inner loop, and it is what makes each of the 1000
        # brute-grid points a bare ascent instead of an ascent plus a ~3600 s
        # coast and circularisation.
        ra.SINGLE_BURN_FULL_SIMULATION = False
        kick = solver.find_initial_kick_angle_coast_single_burn()

        # The FINAL run must not. Left False -- the module default, and what this
        # branch used to do -- ra.run() returns at the early exit inside its
        # apogee-match block, handing back the state at SECO on the TRANSFER
        # ELLIPSE: 190 km, e=0.023, still climbing. The coast to apogee and the
        # circularisation burn never happen, so the case was archived as a
        # suborbital insertion and compared against pso_coast cases that had
        # flown theirs. main.py has always set this for its own apogee_check
        # branch; only the harness did not. Fingerprint of the bug in an old
        # archive: t_seco is null, because
        # TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL is assigned only in the
        # full-simulation branch.
        ra.SINGLE_BURN_FULL_SIMULATION = True
        (time_a, data, _alt_stopped, delta_v, _m_prop, thrust, time_thrust,
         alpha, alpha_time, _cor, _cen) = ra.run(kick)
        # No solver result dict on this path; rebuild the same shape from the
        # final state so the collector does not need a special case.
        #
        # state_final_inertial is load-bearing and cannot be inferred by the
        # collector. The "inertial" coast (APOGEE_CHECK_COAST_FRAME) converts the
        # state to the inertial frame BEFORE it propagates the post-SECO coast, so
        # data[:, -1] is already inertial there -- converting it again yields
        # a=7807 km, e=0.119, apoapsis 2359 km for what is really a circular
        # 499 km orbit. The "rotating" coast never converts. The collector cannot
        # work this out from the trajectory, because on the PSO paths state_final
        # is the solver's burn-end state (rotating frame) even though the archived
        # trajectory runs long past it; run() reports it. The "rotating" coast
        # also hands back its insertion state, since its last sample, 1000 s on,
        # is a rotating-frame state far downrange.
        state_final = (np.asarray(data)[:, -1] if ra.STATE_INSERTION is None
                       else np.asarray(ra.STATE_INSERTION))
        result = {'crashed': False, 'state_final': state_final,
                  'circularisation_dv': float(delta_v),
                  'state_final_inertial': bool(ra.FINAL_STATE_INERTIAL)}
        # Latitude is derived, not integrated, and ra.run() does not append it --
        # the PSO solvers do it themselves and main.py does it for this branch.
        # Without it the archived case carries five state rows where every other
        # case carries six, and gt_apogee would be the one case in Chapter 6
        # with no latitude channel to plot.
        data = ra.append_latitude_row(data)
        # The logs are in right-hand-side call order, not time order, and
        # np.interp assumes increasing sample times; both helpers sort first.
        from Plots.plot_state_utils import interpolate_to_time
        thrust = ra.thrust_on_grid(time_a, time_thrust, thrust)
        alpha = interpolate_to_time(alpha_time, alpha, time_a)
        # The brute grid's only decision variable: the kick angle [rad].
        # t_circularisation: the impulsive burn at apogee, which the figures
        # used to find as the largest velocity step after SECO.
        return (time_a, data, thrust, alpha, result, None, None,
                {'decision_vector': [float(kick)],
                 't_circularisation': (float('nan') if ra.TIME_CIRCULARISATION is None
                                       else float(ra.TIME_CIRCULARISATION))})

    raise ValueError("unrecognised architecture: %r" % arch)


# ---------------------------------------------------------------------------
# Collection
# ---------------------------------------------------------------------------
# The row, the channels and the manifest are built by Archive/run_record.py,
# which is where they now live so that main.py can write the same archive for an
# interactive run. This file used to own them, and owned them in a form only a
# matrix case could call: the row builder read case['section'] and
# case['factor'] straight off the case dict. Those two are the `tags` argument
# now, and nothing else changed -- a second copy of this logic that could drift
# from the harness would defeat the point of sharing it.

# Nothing is re-exported here on purpose: a wrapper kept "for compatibility" is
# the second copy this move was meant to remove. Call Archive.run_record
# directly.


def _select_case(name, swarm_extremal=False):
    """The case dict run_case flies.

    ``swarm_extremal`` runs the swarm of a case that otherwise replays a stored
    extremal -- how a new search for that extremal starts (another budget or
    seed, refined offline afterwards). Refused for a case that has none, where
    the flag would silently change nothing.
    """
    cases = {c['name']: c for c in suite_cases()}
    if name not in cases:
        raise SystemExit("unknown case %r — known: %s" % (name, ", ".join(sorted(cases))))
    case = cases[name]
    if swarm_extremal:
        if not case.get('extremal'):
            raise SystemExit("--swarm-extremal: %r has no stored extremal; it swarms "
                             "without the flag" % name)
        case = dict(case, extremal=None)
    return case


def run_case(name, smoke=False, budget=None, sets=None, swarm_extremal=False):
    """Run one case in this process and write its row and trajectory."""
    case = _select_case(name, swarm_extremal)

    from Input_File import simulation_parameters as sim_params
    _apply(sim_params, suite_baseline())
    _apply(sim_params, case['overrides'])
    if smoke:
        tracked_cache = sim_params.PMP_REFERENCE_CACHE
        _apply(sim_params, SMOKE_BUDGET)
        if _architecture(sim_params) in ("segmented", "reference_track"):
            _prepare_smoke_reference(sim_params, tracked_cache)
    elif budget:
        _apply(sim_params, budget_overrides(*budget))
    # Applied last so it beats the case's own overrides too: --set is for the
    # arm of an A/B, not for a factor the matrix already varies.
    if sets:
        _apply(sim_params, sets)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    started = _time.time()
    time_a, data, thrust, alpha, result, J, history, extra = _dispatch(sim_params, case)
    wall_clock = _time.time() - started

    # One writer for the whole simulator. The case name is passed explicitly, so
    # re-running a case replaces it -- the matrix case names ARE the identity of
    # the experiment, and a timestamped id per attempt would leave make_all.py
    # unable to find "gt_baseline". An interactive run gets the timestamped id
    # instead and never overwrites anything.
    # Each case gets its own folder. Twenty-one cases as sixty-three files in one
    # directory is unreadable, and a folder per case also means a single case
    # can be copied, compared or thrown away on its own.
    saved = store.save_run(
        sim_params, time_a, data, thrust, alpha, result,
        J=J, history=history, extra=extra, wall_clock=wall_clock,
        name=name, root=OUTPUT_DIR / name, source="matrix:" + name,
        label="%s / %s" % (case['section'], case['factor']),
        tags={'section': case['section'], 'factor': case['factor']},
        verbose=False)
    print("\n[harness] %s done in %.1f s" % (name, wall_clock))
    return saved['row']


# =========================================================================
#  Driver — every case, one subprocess each
# =========================================================================

def _write_csv(rows, path):
    """Write the rows with the union of their keys, stable column order."""
    preferred = ['case', 'section', 'factor', 'architecture', 'guidance_mode',
                 'include_drag', 'earth_rotation', 'thrust_1_mode',
                 'crashed', 'J_prime',
                 'insertion_alt_km', 'insertion_v_ms', 'insertion_fpa_deg',
                 'eccentricity', 'periapsis_km', 'apoapsis_km',
                 'prop_remaining_kg', 'dv_ideal', 'dv_gravity', 'dv_drag',
                 'dv_steering', 'dv_pressure', 'dv_losses', 'dv_gain',
                 'dv_achieved', 'residual', 't_meco', 't_seco',
                 'n_evaluations', 'wall_clock_s']
    # A set, because `seen` is never added to: the generator this replaced
    # yielded each optional key once PER ROW THAT CARRIED IT, so a key present in
    # all ten rows became ten identical columns. The shipped
    # results_matrix.csv shows it -- circularisation_dv, isp_1_mode and the rest
    # each repeat ten times.
    seen = set(preferred)
    columns = preferred + sorted({k for row in rows for k in row if k not in seen})

    import csv
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _rows_for_csv(rows_run, root):
    """Every case archived under `root`, in matrix order.

    The CSV must describe the DIRECTORY, not the invocation that happened to
    write it last. A batch is naturally run in stages -- Sections 6.2 and 6.3
    one night, 6.4 and 6.7 the next -- and this used to be written from the
    current run's rows alone, so the second invocation silently truncated the
    file to its own cases and discarded the ones already on disk.

    Rows from this run win over what is on disk, so re-running a case replaces
    its row rather than duplicating it.
    """
    fresh = {row.get('case'): row for row in rows_run if row.get('case')}
    merged = []
    for case in suite_cases():
        name = case['name']
        if name in fresh:
            merged.append(fresh[name])
            continue
        path = root / name / (name + ".json")
        if path.exists():
            with open(path, encoding="utf-8") as fh:
                merged.append(json.load(fh))
    return merged


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", help="run a single case in this process")
    parser.add_argument("--suite", choices=list(SUITES), default="results_matrix",
                        help="; ".join("%s: %s" % kv for kv in SUITES.items())
                             + ". Output goes to Output/<suite> unless --out is given")
    parser.add_argument("--only",
                        help="comma-separated substring filter over case names "
                             "(e.g. gt_,peg_ for sections 6.2 and 6.3)")
    parser.add_argument("--smoke", action="store_true",
                        help="token PSO budget — proves dispatch, means nothing numerically")
    parser.add_argument("--budget", metavar="P,G",
                        help="reduced PSO budget, PARTICLES,GENERATIONS (e.g. 50,100). "
                             "Applies to every swarm architecture but NOT to the PMP "
                             "reference cache. Trajectories are the right shape; the "
                             "numbers are not reportable.")
    parser.add_argument("--set", metavar="K=V", action="append", default=[],
                        help="override one BASELINE setting for every case in this "
                             "run, e.g. --set GUIDANCE_TGO_USE_PSO_PLAN=False. "
                             "Repeatable. Values are parsed as Python literals, "
                             "falling back to the bare string. Recorded in each "
                             "case's manifest like any other setting, which is what "
                             "makes an A/B pair self-describing -- pair it with "
                             "--out so the two arms land in different roots.")
    parser.add_argument("--out", metavar="DIR",
                        help="write into this root instead of Output/results_matrix "
                             "(relative paths resolve against Tese/src)")
    parser.add_argument("--swarm-extremal", action="store_true",
                        help="run the swarm of a case that otherwise replays a stored "
                             "extremal (the Section 6.4 rows), to start a new search for "
                             "it; pair it with --budget, --set PSO_SEED=N and --out")
    parser.add_argument("--repolish", metavar="DIR",
                        help="with --case: skip the swarm and polish the champion archived "
                             "in DIR/<case>/<case>.npz (pso_coast and indirect_pmp cases)")
    args = parser.parse_args()

    if args.smoke and args.budget:
        raise SystemExit("--smoke and --budget both set the PSO budget; pick one.")
    budget = _parse_budget(args.budget) if args.budget else None
    sets = _parse_sets(args.set)
    set_suite(args.suite)
    if args.out:
        _set_output_dir(args.out)

    if args.repolish and not args.case:
        raise SystemExit("--repolish takes one --case")
    if args.case:
        if args.repolish:
            from Simulation import hybrid_search
            hybrid_search.load_replay(Path(args.repolish) / args.case / (args.case + ".npz"))
        run_case(args.case, smoke=args.smoke, budget=budget, sets=sets,
                 swarm_extremal=args.swarm_extremal)
        if args.repolish and hybrid_search.REPLAY is not None:
            raise SystemExit("--repolish: this case's solver flew no replayable swarm")
        return

    cases = suite_cases()
    if args.only:
        wanted = [s for s in args.only.split(",") if s]
        cases = [c for c in cases if any(s in c['name'] for s in wanted)]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.smoke:
        tag = "  [SMOKE]"
    elif budget:
        tag = "  [budget %d x %d]" % budget
    else:
        tag = ""
    if sets:
        tag += "  [set %s]" % ", ".join("%s=%r" % kv for kv in sorted(sets.items()))
    print("=" * 70)
    print("RESULTS MATRIX — %d case(s)%s" % (len(cases), tag))
    print("into %s" % OUTPUT_DIR)
    print("=" * 70)

    rows, failures = [], []
    for i, case in enumerate(cases, 1):
        name = case['name']
        print("\n[%d/%d] %s  (§%s)" % (i, len(cases), name, case['section']))
        cmd = [sys.executable, str(Path(__file__).resolve()), "--suite", SUITE,
               "--case", name]
        if args.smoke:
            cmd.append("--smoke")
        if args.budget:
            cmd += ["--budget", args.budget]
        for item in args.set:
            cmd += ["--set", item]
        # Only where there is an extremal to swarm instead of: the child refuses
        # the flag on any other case.
        if args.swarm_extremal and case.get('extremal'):
            cmd.append("--swarm-extremal")
        # The child re-imports this module, so OUTPUT_DIR is back at its default
        # unless --out is forwarded. Passing the resolved path rather than the
        # user's string keeps parent and child writing to the same place however
        # the parent was invoked.
        if args.out:
            cmd += ["--out", str(OUTPUT_DIR)]
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        proc = subprocess.run(cmd, env=env)

        row_path = OUTPUT_DIR / name / (name + ".json")
        if proc.returncode != 0 or not row_path.exists():
            print("  FAILED (exit %d)" % proc.returncode)
            failures.append(name)
            rows.append({'case': name, 'section': case['section'],
                         'factor': case['factor'], 'crashed': True,
                         'harness_error': "exit %d" % proc.returncode})
            continue
        with open(row_path, encoding="utf-8") as fh:
            rows.append(json.load(fh))

    csv_path = OUTPUT_DIR / "results_matrix.csv"
    all_rows = _rows_for_csv(rows, OUTPUT_DIR)
    _write_csv(all_rows, csv_path)
    print("\n" + "=" * 70)
    if len(all_rows) > len(rows):
        print("wrote %s  (%d rows: %d from this run, %d already archived)"
              % (csv_path, len(all_rows), len(rows), len(all_rows) - len(rows)))
    else:
        print("wrote %s  (%d rows)" % (csv_path, len(all_rows)))
    if failures:
        print("FAILED: %s" % ", ".join(failures))
    print("=" * 70)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
