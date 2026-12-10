# Chapter 5 re-fly: the kick's lower bound (plan, 2026-12-09)

Plan only. Nothing here has been run. Flags T99 and T101 in `dev-notes/thesis-flags.md`.

**Scope since 2026-12-09 (user): D2 only.** Case C is not re-flown: its bound and the reason for it (section 1) are
reported in Chapter 6 as a finding. The C parts below are kept for the record and marked as dropped.

## 1. What binds, and why

Every Ascent Case searches the kick in gamma_p ∈ [1.50, 1.57] rad (85.94–89.95°): `PSO_COAST_LB/UB[3]` for A,
`PSO_LB/UB[6]` for C and D (`run_results_matrix.BASELINE_CH5`), the B grids. The kick is the instantaneous jump
of gamma to gamma_p at t_k = 7.5 s (`TIME_TO_START_KICK`), at 143 m and 39.0 m/s (179 m and 48.5 m/s without an
atmosphere).

| Runs | gamma_p | On the lower bound |
|---|---|---|
| A (7), B (7) | 88.2–89.0° | none |
| C_gravity_turn (5) | 88.21° | none |
| C_exp_shooting, C_linear_tangent, C_cpr (15) | 85.94° | all |
| C_bilinear_tangent (5) | 85.94° (s1: 88.30°) | 4 of 5 |
| D2_no_atmosphere (5) | s2, s42 85.94°; s1, s3, s4 86.96–87.05° | 2 of 5 |
| D1_rotation (5) | still flying | check on ~02:00 |

**Why the steered C laws press on it.** In `Simulation/stage1_law.py` only CPR starts its pitch at gamma_p. The
tangent and exponential laws command their own pitch from the kick on (theta_i, or a), whatever gamma_p is. The
swarm puts that pitch well below the velocity:

| C law (seed 1) | Pitch at the kick | alpha 0.5 s after it | Lowest alpha in Stage 1 |
|---|---|---|---|
| linear_tangent | 51.8° | −27.6° | −34.0° |
| exp_shooting | 66.3° | −15.9° | −19.6° |
| bilinear_tangent | 66.6° | −16.3° | −21.6° |
| cpr | 85.9° (= gamma_p), 0.63°/s | +0.2° | −13.3° |

The thrust then turns the velocity down to the pitch, which costs steering loss and lift-induced drag. A lower
gamma_p does part of that turn inside the kick, **where the jump is free**: the instantaneous kick rotates the
velocity without spending propellant. The swarm is pushing to get more of the turn for free. CPR wants a bigger
kick for the gravity-turn reason (it starts the pitch-over), and it gets it for free too.

**What that means for a wider range.** The gain will be part physics (an earlier pitch-over) and part the free
jump. The free rotation is worth about v_k · Δgamma: 39 m/s × 0.59 rad ≈ 23 m/s if linear_tangent's kick follows
its 51.8° pitch, against ~1 m/s for A and B's 1–2° kicks. The re-fly must measure the jump and report it beside the
propellant.

**D2 is different.** Its Stage 1 is a gravity turn (alpha = 0), so there is no pitch step. A larger kick flattens
the trajectory, and without drag nothing trades against flying low (user, 2026-12-09: the low flight is the
expected physics). The two best seeds burn down to 18 km, coast through a periapsis 0.7–3.3 km up and on to the
280 km apoapsis, with the coast on its 3000 s bound too. That is the transfer from a near-surface ellipse, the
classical vacuum optimum. The three other seeds sit in a second family at 87° (short coast, 1.4 t less).

## 2. Decisions for the user

1. **The C range, given the free jump. Decided (user, 2026-12-09): (c), C is not re-flown; the bound and its
   reason are reported as a finding.** Idea for later (user): a first stage flown by a guidance law needs no kick;
   it could start straight from the law's command, so the law's own pitch makes the turn and pays for it.
   The options weighed were:
   - (a) Widen the C lower bound to 0.785 rad (45°), the lower bound of theta_i and close to exp's a ≥ 0.8 rad.
     Report the kick size and v_k · Δgamma for every run.
   - (b) A moderate widening, e.g. to 1.40 rad (80.2°), a kick of up to 10°.
   - (c) Leave the range and state that it binds (as B_exp_shooting's b). The top three laws are 155 kg apart,
     all on the bound.
   - (d) Make the kick cost something: a finite pitch-over in the PSO Stage 1 (today only the legacy `run()`
     honours `KICK_PROFILE_MODE`), or start every law's pitch at gamma_p. Changes the models and Chapter 5;
     not recommended this late.
2. **The D2 ground clearance. Decided (user, 2026-12-09): no limit.** D2 keeps the crash event at altitude 0
   (`_event_crash`, `indirect_pso_solver.py`) as its only guard, and the report gives the clearance each seed
   reaches. Expect the optimum to press on the ground, and SLSQP to end BEST_VISITED there (the crash is a jump in
   the objective it cannot follow), as both grazing seeds of the first batch did.
3. ~~Re-fly C_gravity_turn too?~~ Dropped with the C re-fly: C keeps one range, [1.50, 1.57] rad, for all five
   laws.
4. **D1.** Re-fly only if its seeds end on the bound. **Resolved 2026-12-10: not needed.** All five seeds converged
   inside the box at gamma_p = 88.03 deg, 24 042.9 kg, spread 0.0 kg.

## 3. Pre-screen (minutes, before any swarm)

No swarms: SLSQP re-polishes of the archived champions with a widened box, through the harness's existing
`--repolish` (indirect_pmp supports it). One process per line, all in parallel, into a scratch root:

```
python run_results_matrix.py --suite chapter5 --case C_linear_tangent \
    --repolish Output/chapter5/_swarms/C_linear_tangent/seed_1 \
    --set "PSO_LB=[-1.0,-1.0,-1.0,10.0,0.0,5.0,0.785]" --out Output/chapter5_kick_prescreen/wide/seed_1
```

- ~~C: the best seed of each bound-limited law (bilinear s4, exp s1, linear s42, cpr s4) at two lower bounds,
  0.785 rad and 1.40 rad. Eight polishes.~~ Dropped (C not re-flown).
- D2: seeds s42 and s3 with `PSO_LB[6]` = 0.30 rad, `PSO_UB[6]` = 1.50 rad and `PSO_UB[3]` = 4000 s.
- D2 feasibility: a Stage-1-only sweep of gamma_p from 0.2 to 1.5 rad under `INCLUDE_DRAG=False`
  (`stage1_law.run_stage1`, seconds), to find the smallest kick that does not crash. It sets D2's lower bound.

Read from each: the interior gamma_p (or the new bound it stops on), the propellant gain, the jump Δgamma and
v_k · Δgamma, alpha after the kick, max q, MECO altitude, lowest altitude after MECO. These are local answers
from one start point: they set the range, they are not results.

## 4. Changes before the re-fly

1. `run_results_matrix.build_chapter5`: per-case bounds, so the manifest and Chapter 5 read one source.
   - ~~C (all five laws): `PSO_LB[6]` = the chosen lower bound.~~ Dropped.
   - D2: `PSO_LB[6]` from the sweep, `PSO_UB[6]` = 1.50 rad (shuts the 87° family that trapped three seeds),
     `PSO_UB[3]` = 4000 s (the transfer coast is ~2620 s from the periapsis; the grazers sat on 3000 s).
   - No minimum altitude for D2 (decision 2).
2. The comment block above `BASELINE_CH5` and Section 5.4's search-settings table: one kick range per case.
3. Tests: the chapter5 cases carry the new bounds. Full suite (399) green.
4. `--smoke --only D2` dispatches the re-flown case.
5. Commit, then a **new** frozen worktree (`Thesis-Project-runs-ch5-kick`) at that commit. D1 is still running
   from `Thesis-Project-runs-ch5-final`, which must not move.

## 5. The re-fly

- Jobs: D2 × 5 seeds (1, 2, 3, 4, 42) = **5 swarms** at 750 × 1500, then one SLSQP run each, as before
  (+5 if D1 needs it). The C jobs (25) are dropped.
- Root: `Output/chapter5_kick/`, same layout (`_swarms/<case>/seed_<n>/<case>/`). The first batch stays where
  it is, for the before/after comparison.
- Launcher: a copy of `launcher_allcores.py` with CODE = the new worktree, ROOT = the new root and `--only D2`.
  Windowless, EcoQoS off, laptop on AC (long-run procedure).
- Start after D1 finishes (~02:00–03:00).
- Wall time: the first batch's D2 swarms took 20.3 h at 0.65 of a CPU each (49 jobs on 32 CPUs). Five jobs get a
  whole P-core each: **roughly 10–13 h**, not measured. A wider box changes the crash fraction, and with it the
  cost (crashed trajectories end early).

## 6. After it

- `report.py`: read the new root for D2 and add a before/after table (bound 1.50 vs the new range: propellant,
  gamma_p, coast, ground clearance, Δgamma, v_k · Δgamma).
- Flags T99 and T101: outcome, then Chapter 5 (search settings, the free kick) and Chapter 6 (results) text,
  discussed first.
