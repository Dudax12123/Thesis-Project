# Chapter 5 run set (Section 5.4): run plan, 2026-12-03

Nothing here has been flown at production budget.

**Two batches (2026-12-11).** The first (49 runs, 2026-12-08 -> 12-10, b0b3e66, instantaneous kick,
CPR clamp) is kept as flown in `Output/chapter5_batch1_20261210/`, its report frozen in
`Output_Plots/chapter5_report_batch1_20261210/` (a README in each says how it differs). The second batch
(26 flights, 26 jobs, one seed per C/D case: pitch-and-hold kick, no kick for the steered C laws, CPR without
the clamp, D2's own ranges, D3 = B_gravity_turn with a second pitch-over at Stage-2 ignition, D4 =
C_bilinear_tangent under q*alpha <= 168 kPa deg, D5 = D2 above a 10 km floor, D6 = B_peg_new under the q and
heating fairing rules) flies into the plain
names, `Output/chapter5/` and `Output_Plots/chapter5_report/`. `report.py` picks one with `CH5_BATCH`
(default 2); the coordinator deck's scripts set 1. Not launched yet: plan in `batch2-plan-2026-12-11.md`.

## The 21 flights

`run_results_matrix.py --suite chapter5` (`build_chapter5`, `BASELINE_CH5`). All: 280 km circular, no rotation
(except D1), drag polar and nozzle deficit in both stages, vertical rise to 7.5 s, instantaneous kick, fairing at
65 km, coast bound 3000 s (2000 s until 2026-12-04; the baseline table below was flown at 2000 s). Coast floor 10 s and arc-1 floor 5 % (2026-12-05): without them A_linear_tangent's polish stopped on the zero-coast corner (18 913 kg); with them it reaches a 2297 s coast, 20 546 kg.

| Case | Flights | Variables | Search | Seeds | Refinement |
|---|---|---|---|---|---|
| A, open-loop | `A_` gravity_turn, cpr, linear_tangent, bilinear_tangent, exp_shooting | 4 to 7 | 250x1000 | 42 | SLSQP, in the run |
| A, closed-loop | `A_` apollo, peg_new | 4 | 250x1000 | 42 | SLSQP, in the run |
| B, open-loop with constants | `B_` cpr, linear_tangent, bilinear_tangent, exp_shooting | 3 to 5 | 250x1000, w_gamma = 3 | 42 | SLSQP, in the run |
| B, grid + Brent | `B_` gravity_turn, apollo (2 variables), peg_new (gamma_p only) | 1 to 2 | 500 kicks | - | - |
| C | `C_` gravity_turn, cpr, linear_tangent, bilinear_tangent, exp_shooting | 7 to 10 | 750x1500 | 1, 2, 3, 4, 42 | SLSQP, in the run |
| D | `D1_rotation`, `D2_no_atmosphere` | 7 | 750x1500 | 1, 2, 3, 4, 42 | SLSQP, in the run |

Every swarm runs all its generations and hands its champion to one SLSQP run (`SWARM_LOCAL_POLISH = "slsqp"`,
worktree.md §2.11-ter; since 2026-12-06 no stall hand-off, no restart rounds, no Nelder-Mead; central differences).
SLSQP stops when an iteration gains under 0.01 kg with the orbit miss under 0.1 of the feasibility tolerances
(CONVERGED), or, when the orbit cannot be met, after 10 iterations each under 0.01 kg with the miss down by under 0.1
over them (STALLED, or FAILED when infeasible); 1000 iterations is only a cap. The
archive records the swarm's exit flag and history and the polish's flag and accepted iterates (`search_pso_exit`,
`search_local_exit`, `hybrid_hist_*`, `hybrid_polish_hist_*`). The B grids are not swarms and are not polished.

Three settings from the token test (user, 2026-12-06):
- A_apollo and A_peg_new take a 10 m altitude tolerance (`FEAS_DH_M`); the other laws keep 1 m. A_apollo's
  altitude moves in steps of about 2 m.
- The CPR pitch rate goes down to 0.001 deg/s (A_cpr's polish had ended on 0.02).
- B_cpr is left unable to reach the orbit: the law never pitches below the horizon, so without a coast it ends at
  gamma = +0.44 deg (thesis flag T91).

Limits changed for batch 3 (user, 2026-12-12; in `build_chapter5` since 2026-12-13). Batches 1 and 2 flew the old ones:
- A_gravity_turn: coast 2500-4000 s (was 10-3000 s).
- B_exp_shooting: b <= 0.10 /s with |a| <= 1e-10 rad (was b <= 0.05, a from -0.5 to 1.6 rad).
- D2: kick up to 1.50 rad (was 1.45 in batch 2), and its SLSQP takes the ground as a constraint
  (`SLSQP_GROUND_CONSTRAINT`, worktree.md section 2.11-ter). D5 keeps 1.45 rad, as flown.

A_exp_shooting was re-flown on 2026-12-13 (user), five seeds, coast 1000-4000 s (was 10-3000 s; in `build_chapter5`
since). Batches 1 and 2 had ended in a short-coast local optimum (44 s, 18 679 kg). Seeds 1 to 4 converge at 2711 s,
20 592.8 kg; seed 42 ends on the 1000 s bound, 19 692.0 kg. Archives: `Output/chapter5_a_exp_coast1000/_swarms/`.

Settled for the production batch (user, 2026-12-07):
- Every swarm case is the hybrid search: one swarm to its last generation, then one SLSQP run, and no
  other refinement (`--lm-refine` is not used). B's gravity turn, apollo and peg_new keep grid + Brent.
- D2 launches without the fairing: with no atmosphere none is needed (the code's `INCLUDE_DRAG=False`).
- B_exp_shooting keeps b <= 0.05 and is reported on that bound. (Superseded by batch 3, below.)
- Batch 2: one seed per C/D case, batch 1's best (the launcher's `SEED` map; user, 2026-12-11).
  `--seeds 1,2,3,4,42` still flies every C/D case at all five. Batch 1 flew all five: 49 searches.
- Before `--go`, move the 2026-12-05 archives out of `Output/chapter5/` (the launcher skips any case already
  archived, and those swarms stopped early under the removed stall rule).
- The method, written for the thesis: `simulation-approach.md`.

The separate C and D refinement now runs only with `launcher.py --lm-refine` (`dev-notes/pmp_swarm_polish.py --suite chapter5`): Levenberg-Marquardt on the orbit and
duration-stationarity conditions, the gamma_p continuation, then (steered first stage only) a compass search over
gamma_p and c1 in which every trial is a converged extremal; a half-step pass follows.

## Cost

| Jobs | Number | Each | Basis |
|---|---|---|---|
| A and B swarms | 11 | 1 to 7 h | about 250 000 trajectories; 0.016 to 0.1 s each |
| B grids | 3 | 7 min, about 1.6 h (apollo), under 1 min (peg_new) | measured (apollo: extrapolated from 50 min) |
| C and D swarms | 35 | 12 to 22 h | 1.125 M trajectories at 0.041 s; past 750x1500 swarms |
| C and D refinements | 35, only with `--lm-refine` | about 1 h; up to several hours with four outer variables | token tests |

About 31 to 45 h for the whole batch on 8 P-cores and 16 E-cores, laptop on AC. A single swarm uses one core.
`--seeds 3` is the short version: 7 C/D swarms, about one night.

## Launch

1. Commit, then freeze a checkout (batch 1 flew from `Thesis-Project-runs-ch5-final`, b0b3e66):

```powershell
git -C C:\Users\eduar\Desktop\Tese\Code\Thesis-Project worktree add --detach C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-batch2 HEAD
```

Batch 2's copy already exists (made at d897a0f, moved to the D4-D6 commit on 2026-12-11; nothing
has flown from it). To move it again before a launch, with no job running from it:

```powershell
git -C C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-batch2 checkout --detach <commit>
```

2. Dry run from the worktree (prints every command):

```powershell
C:\Users\eduar\miniforge3\envs\pygmo-env\python.exe C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-batch2\dev-notes\chapter5-runs\launcher.py
```

3. Production, windowless and detached:

```powershell
Invoke-CimMethod Win32_Process -MethodName Create -Arguments @{CommandLine='C:\Users\eduar\miniforge3\envs\pygmo-env\pythonw.exe C:\Users\eduar\Desktop\Tese\Code\Thesis-Project-runs-ch5-batch2\dev-notes\chapter5-runs\launcher.py --go'}
```

4. Stop:

```powershell
Import-Csv C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Output\chapter5\_launch\pids.csv -Header job,pid,started | ForEach-Object { Stop-Process -Id $_.pid -ErrorAction SilentlyContinue }
```

Starting it again skips every archived job. A and B archives: `Output/chapter5/<case>`; C and D:
`Output/chapter5/_swarms/<case>/seed_<n>` and `_refined/<case>/seed_<n>_{first,retry,half}`.

## After the batch

1. C and D: choose one extremal per case and copy it to `Output/chapter5/<case>`. Check that the coast, gamma_p and c1
   are not on their bounds, and the lowest point after MECO.
2. A: check the coast bound (3000 s) and the constants' bounds.
3. `make_all` and `tables` still read the old Chapter 6 case names: they need a Chapter 5 set of figures and tables.

## Checked

- pytest passes; the old suite (22 cases) is unchanged.
- Every case dispatched and archived at token budget (`B_apollo` on a reduced kick grid; C and D by `launcher.py --test`).
- A, B: the in-run Nelder-Mead improved every open-loop case (A_cpr at 60x200; at 8x4 every particle crashes).
- C, D: refined from 60x300 swarms (40x120 for gt) in a box narrowed around the known solution. All five C laws and D1
  and D2 converged to a circular 280 km orbit, and the search moved beyond the fixed-gamma_p extremal:

| Case | Start, fixed gamma_p [kg] | Refined [kg] | Ended by |
|---|---|---|---|
| C_gravity_turn | 19 696 | 20 539 | coast at its 2000 s bound |
| C_cpr | 18 609 region | 18 952; 19 727 and rising in a second pass (stopped by me) | c1 search still moving |
| C_linear_tangent | 20 099 region | 20 858 | c1 search finished |
| C_bilinear_tangent | 19 805 region | 20 497 | c1 search finished |
| C_exp_shooting | 18 993 | 19 102 (stopped by me; single-burn-like point) | c1 search still moving |
| D1_rotation | 22 985 region | 23 849 | next solves crash at a 1 456 s coast |
| D2_no_atmosphere | 20 455 | 22 273 | gamma_p span, coast at its 2000 s bound |

  Token numbers: they show the refinement works and are not results.
- Changes after the first version (chapter5 suite only, `STOP_AT`): a solve stops at 0.2 of the tolerance; a stalled LM
  is restarted with smaller differences; a failed gamma_p step is halved up to five times; the c1 search needs 0.5 kg
  per move and stops at 300 solves; near-single-burn extremals are reported.
- Not shown: that the full-box swarm reaches the basin at 280 km. At 60x200 in the full box every first stage stayed
  suborbital. Swarm one C seed first.
