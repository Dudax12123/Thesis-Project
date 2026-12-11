# The kick belongs to the gravity turn: plan (2026-12-10; implemented the same day, not flown)

> **2026-12-11: the run plan is now `batch2-plan-2026-12-11.md`.** The Stage-2 pitch-over is no
> longer flown in A and B: it is `GT_STAGE2_PITCH_HOLD`, Case D3's alone, with δ2 in [−45°, 0°].
> B_gravity_turn is back on grid + Brent. The measurements below still hold.

> **Implemented 2026-12-10 (uncommitted at writing), user decision:** every gravity turn opens with a
> pitch-and-hold, in both stages; a steered first stage flies no kick and each law decides its initial
> pitch. Settings `GRAVITY_TURN_KICK` (`"pitch_hold"`) and `STAGE1_STEERED_KICK` (`False`), both on in
> `BASELINE_CH5` and off by default (old archives replay as flown); see `Tese/worktree.md`.
> - Stage 1: hold at θk = γp (`ra._STAGE1_HOLD_PITCH`, both reset blocks); released ~4 s after the kick.
> - Stage 2 (A, B gravity turn): hold at γ_ign + δ2, δ2 appended to x, box [−10°, 0°]; none after a coast.
>   B_gravity_turn is now swarmed (a grid cannot carry δ2). δ2 alone does not reach 280 km (T95).
> - Case C steered laws: γp pinned to π/2 (lb = ub; the SLSQP polish keeps pinned variables fixed);
>   cpr's c1 = [θ_0, θ̇], θ_0 in [45°, 89°].
> - γp's lower bound 1.50 → 1.45 rad in every Case: the hold's Stage-1 crash edge is ~1.46 (jump ~1.517).
> - Raises: segmented mode, legacy `run()` with gravity_turn or cpr, `direct` grid + Brent for the
>   gravity turn. Tests: `tests/test_gt_kick.py` (13) + updated Chapter 5 tests; full suite 438 passed.
> - **Before the re-fly:** `report.py` hard-codes the b0b3e66 vector layouts (`CONST`, `GRID`): add δ2
>   to the gravity turn in A/B, θ_0 to C cpr, drop B_gravity_turn from `GRID`, and skip pinned
>   variables in `on_bound` (its tolerance is 0 for lb = ub, so it would flag γp). Every Chapter 5 row
>   changes (every flight has a gravity-turn or steered first stage), so the whole batch is re-flown.

> **Prototype result, same day (T95, scratch scripts bgt/hold_test.py, hold_scan2.py):** the pitch and hold
> works in both stages, and the Stage-1 hold reproduces the jump's result (B_gravity_turn's level point
> 199.83 km, 0.5 kg less). But the Stage-2 pitch-over does **not** give B_gravity_turn the 280 km orbit:
> −15° lifts the level point only to 213 km, for 420 kg. Section 1's premise for c2 does not hold; the
> rest of the plan (no kick for the steered C laws, the hold in Stage 1 for D2's wide range) is unaffected.
> The stateless form α = min(θk − γ, 0) needs no release event while γ keeps falling.

User decision (2026-12-10): the kick angle becomes a constant of the gravity-turn law, used only when that
law flies:

- **Stage 1 flown by the gravity turn** (every Case A and B flight, C_gravity_turn, D1, D2): the kick
  γp stays, as the law's constant c1. Nothing changes for these flights.
- **Stage 1 flown by a steered law** (C_cpr, C_linear_tangent, C_bilinear_tangent, C_exp_shooting): no
  kick. The vehicle rises vertically to t_k = 7.5 s and the law steers from there with its own command.
  This removes the kick lower bound those laws sat on (T101).
- **Stage 2 flown by the gravity turn** (A_gravity_turn, B_gravity_turn): a new pitch-over at Stage-2
  ignition, the law's constant c2. This gives B_gravity_turn the third variable it lacks (T95): kick,
  burn length and c2 for altitude, speed and flight-path angle.

## 1. How the Stage-2 kick is modelled

**Not instantaneous.** The Stage-1 kick is an instantaneous jump of γ; at 7.5 s the vehicle flies at
39 m/s, so a 1.5° rotation is worth 1 m/s. At Stage-2 ignition it flies at 3 280 m/s (B_gravity_turn,
archive): an instantaneous rotation would be free velocity, 57 m/s per degree (172 m/s at 3°), of the
order of 1.6 t of propellant per degree. It would corrupt the comparison.

**Recommended: pitch and hold.** At ignition the thrust is pointed at a fixed pitch
θk = γ_ign + δ, with δ = c2 (negative = pitch down), and held there until the velocity turns onto it
(γ = θk). From then on α = 0, the gravity turn. Properties:
- One constant, like the Stage-1 kick. It is what a real pitch-over does: point, hold, release.
- α starts at δ and falls continuously to 0 at the release, so the steering has no jump.
- The cost is paid in the dynamics, through the same α every other law uses: mostly the cos α loss,
  since the air is nearly gone at ignition (q ≈ 150 Pa at 91 km, B_gravity_turn archive).
- For δ < 0, thrust and gravity both turn γ down, so the release always comes in finite time.
  For δ > 0 it may never come; the box is therefore pitch-down only, δ ∈ [−10°, 0°], to be confirmed by
  the pre-screen (step 3).
- The release is a **root-found event** (γ − θk, direction −1), never a flag set in the right-hand side
  (CLAUDE.md, "Never latch an event out of the ODE right-hand side"). The first Stage-2 arc is split
  there and continued with α = 0.
- In Case A the hold ends at the earlier of the release and the end of arc 1. The final burn after the
  coast has no pitch-over.

Alternative, if the event proves awkward: a fixed-length pulse, α = δ for τ seconds then 0. Simpler
(a planned time, integrated exactly), but τ is an arbitrary constant and α jumps at its end.

## 2. Code changes

Each switch defaults to the current behaviour, so the old paths and archives stay byte-identical;
`BASELINE_CH5` turns them on.

| Where | Change |
|---|---|
| `simulation_parameters.py` | `GRAVITY_TURN_STAGE2_KICK` (False), its box `GT_STAGE2_KICK_BOUNDS_DEG` (−10, 0); `STAGE1_KICK_STEERED_LAWS` (True = today) |
| `pso_coast_solver.py` | `_coast_bounds` / `_unpack_coast_x`: gravity_turn appends c2 after γp (as cpr appends its rate). `GuidanceState` carries θk and the hold. One shared helper flies the hold to its event; arc 1 of both the swarm trajectory (`run_pso_coast_trajectory`) and the full one calls it |
| `direct_pso_solver.py` | gravity_turn joins `_OPEN_LOOP_MODES`, so B_gravity_turn's vector is [γp, burn %, c2]. The burn of `run_pso_direct_trajectory` and of `run_pso_direct_full` goes through the same helper |
| `stage1_law.py` | With `STAGE1_KICK_STEERED_LAWS = False`, a steered law flies `ra.run_stage1(0.0)`: no γ jump, the hook steers from t_k |
| `indirect_pso_solver.py` | For a steered Stage-1 law the γp bound is pinned to π/2 (lb = ub), in the swarm and in the polish. The vector layout stays the same, so every C archive keeps one format and shows "no kick" explicitly |
| `run_results_matrix.py` | `BASELINE_CH5` turns both on. B_gravity_turn moves from grid + Brent to the swarm + SLSQP, like B's open-loop laws (a third nested grid would cost ~20× the 1 255 s it took) |
| `report.py`, deck | `CONST["gravity_turn"] = ["δ₂"]` in A and B; γp shown as "no kick" for the steered C laws; T95 and T101 notes |
| `worktree.md` | The two switches, the bounds, the release event |

Not touched: the legacy `apogee_check` path, the segmented and reference-track solvers, the PMP's own
Stage 2 (Case C has no gravity turn in Stage 2), the Chapter 6 matrix (switches off there).

**Tests** (new `tests/test_gt_kick.py`, plus the Chapter 5 suite test):
- δ = 0 re-flies today's A and B gravity turns bit for bit.
- The hold: α = δ at ignition, α → 0 at the release, γ continuous; the release time comes from the
  event, not the time grid.
- Decision-vector layouts: A_gravity_turn 5 variables, B_gravity_turn 3, C steered laws with γp pinned.
- A steered Stage-1 law with the switch off: γ = 90° up to t_k, no jump; C_gravity_turn still kicks.
- Each new archive's decision vector re-flies to its insertion.

## 3. Pre-screen (hours, no swarms), before fixing the bounds

1. **B_gravity_turn:** SLSQP from the archived point with δ added. Expected: 280 km, circular speed and
   γ = 0 together. Measure δ, the propellant left, and whether δ needs a wider box.
2. **A_gravity_turn:** the same from its archive; measure what c2 is worth with a coast available.
3. **The four steered C laws:** SLSQP from each best seed with γp pinned to π/2. Measure the propellant
   change and whether a law constant (e.g. θi) now lands on its own bound.

## 4. Re-fly (from a new frozen worktree, long-run procedure)

| Runs | Why | Budget |
|---|---|---|
| A_gravity_turn, B_gravity_turn | new constant c2 | 250 × 1000 + SLSQP |
| C_cpr, C_linear_tangent, C_bilinear_tangent, C_exp_shooting × 5 seeds | no kick | 750 × 1500 + SLSQP |
| A_cpr, B_cpr | CPR clamp removed (T105); C_cpr is covered above | 250 × 1000 + SLSQP |

24 runs. The b0b3e66 batch flew 25 C swarms in about 23.5 h while sharing the machine with A, B and D;
the time for this set is estimated from the smoke runs, not before. Unchanged and kept: the other A and B
laws, C_gravity_turn, D1, D2.

## 5. Thesis (discussed with the user first)

- Chapter 4, gravity turn: the kick and the Stage-2 pitch-over as the law's constants.
- Chapter 5, Section 5.4: the kick only where the gravity turn flies; the steered Stage-1 laws start from
  vertical flight; the new constant and its bounds in the settings table; Case B's "two variables for
  three conditions" passage (T95).
- T95 and T101 close once the re-fly confirms them.

## Decisions for the user

1. Stage-2 kick model: pitch and hold (recommended), fixed-length pulse, or instantaneous (not
   recommended: 57 m/s of free velocity per degree).
2. δ box: pitch-down only, [−10°, 0°] (recommended), or both signs with a cap on the hold.
3. A_gravity_turn takes c2 too (recommended: one gravity-turn law in A and B), or B only.
4. Fly the CPR re-fly (T105) in the same batch (recommended).

## D2's own ranges (2026-12-11, implemented, not flown)

`build_chapter5`'s D2 overrides `PSO_LB`/`PSO_UB`: gamma_p in [1.35, 1.45] rad held, coast <= 4000 s; every
other entry is the shared box. Measured in vacuum with the hold: Stage 1 separates underground below
gamma_p ~ 1.358 rad (1.355 crashes; 1.360 separates at 2.1 km, -8.8 deg; 1.40 at 29.7 km). Flatter kicks
crash because the gravity turn falls over at low speed after the release, not during the hold, so a
near-horizontal take-off is not reachable with a gravity-turn Stage 1. Jump-to-hold equivalents in vacuum
(same separation state): 1.50 jumped = 1.421 held (the first batch's D2 lower bound), 87.0 deg jumped =
1.4596 held (the short-coast family), so the 1.45 top shuts that family out. With drag (D1) the held edge
is ~1.46. Tests: `test_d2_has_its_own_kick_and_coast_ranges`, `test_vacuum_crash_edge`. Smoke (8x4):
bounds reach the swarm and SLSQP converges.
