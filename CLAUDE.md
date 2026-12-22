# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

It holds current rules only. How each one came about (dates, measurements, superseded results) is in
`dev-notes/claude-md-history.md`: search it when a rule here looks odd or when a question is about past
results, and do not read it whole. Statements there may be out of date.

## What this is

A thesis project: a 3-DOF two-stage launch-vehicle ascent simulator and trajectory optimizer (Python).
Its point is **fair comparison**: many guidance laws and many optimization strategies flown on the same
vehicle, same mission, same physics.

- `Tese/src/`: the simulator.
- `Tese/worktree.md`: the authoritative map of the configuration.
- `dev-notes/`: session notes, plans and scratch scripts. Not part of the simulator, often stale.
- The LaTeX thesis is in a second repository (next section).

## The thesis is a separate repo

It lives at `C:\Users\eduar\Desktop\Tese\Thesis_Overleaf`, a git repo whose remote is the Overleaf git
bridge. If the session cannot read that path, it has to be added first (`claude --add-dir <path>`).

`Thesis.tex` is the master that `\input`s the chapters:

| Ch. | Title | File |
|---|---|---|
| 1 | Introduction | `Thesis_Introduction.tex` |
| 2 | Ascent Flight Mechanics | `Thesis_Ascent_Background.tex` |
| 3 | Ascent Guidance Laws | `Thesis_Guidance.tex` |
| 4 | Trajectory Optimization | `Thesis_Optimization_Background.tex` |
| 5 | Implementation | `Thesis_Implementation.tex` |
| 6 | Results and Discussion | `Thesis_Results.tex` |
| 7 | Conclusions | `Thesis_Conclusions.tex` (its `\input` is commented out as of 2026-12-22) |

Bibliography: `Thesis_Bibliography_DB.bib`.

- The user also edits in the Overleaf web UI, so **`git fetch` and read the incoming diff before
  editing or rebasing.**
- **Never handle the user's Overleaf password or git token.** The token is embedded in the remote URL,
  so git authenticates by itself; mask it in any output with `sed -E 's#//[^@]*@#//***@#'`.
- **There is no LaTeX toolchain on this machine.** Verify edits with `\ref` / `\label` / `\cite` sweeps.
- `Tese/Ongoing_Chapters/`, `Tese/Thesis_Outline/` and `Tese/legacy_*` in this repo are superseded. Do
  not edit them.

## Commands

Run from the repository root. `pygmo` and `pytest` exist only in the `pygmo-env` conda environment, and
every swarm needs `pygmo`; there is no requirements file (`numpy`, `scipy`, `matplotlib`, `pygmo`).

```bash
C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe Tese/src/main.py
```

```bash
C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe -m pytest Tese/src/tests/ -q
```

One test: append the file and `::TestClass::test_name`. Tests that read archives older than the current
physics skip themselves (`tests/_refly.py`); that is expected.

Import and dependency check: `dev-notes/check_readiness.py`.

**Browse archived runs** (`list`, `show <id> [--config]`, `compare <id> <id> ...`, `replay <id>`; ids
match by unique prefix, and `<dir>::<stem>` reaches into any directory):

```bash
C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe Tese/src/run_archive.py list
```

**Batches** go through `Tese/src/run_results_matrix.py`, one subprocess and one folder per case. Prove
that every case dispatches before committing hours to it:

```bash
C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe Tese/src/run_results_matrix.py --suite chapter5 --smoke
```

- `--suite chapter5` is the current run set, Ascent Cases A–D (`build_chapter5`, `BASELINE_CH5`). Read
  `dev-notes/chapter5-runs/README.md` first. The default suite, `results_matrix`, is the older set.
- `--case <name>` runs one case in this process. `--only a,b` filters by substring; put every substring
  in one call, because the CSV keeps only the last call's rows, and check what it matches (`show_` also
  matches segmented cases).
- `--budget P,G` sets the swarm budgets in memory. It does not reach the PMP reference cache or grid
  searches, and a reduced budget gives numbers that cannot be reported.
- `--out DIR` writes to another root. Use it for any trial, so production archives are not overwritten.

**Runs are long:** tens of minutes for one production swarm, hours for a PMP search, a day or more for a
batch. For tests, cut the budget, but do not conclude that "this combination fails" from a reduced one:
several such conclusions were only under-convergence. Launch production batches only on the user's order.

## Thesis results: Chapter 6

Chapter 6 reports 26 flights, Ascent Cases A–D. Never type its numbers by hand.

- `Plots/results_figures/ch6_runs.py` names the final archive of every flight and seed, all under the
  untracked `Tese/src/Output/`.
- **Archive names are not thesis labels** for Case D: `D5_vacuum_floor` is D2.1, `D4_load_limit` is D3,
  `D3_stage2_pitchover` is D4, and `D6_fairing_*` is D5.
- Redraw the figures and tables after changing any of those archives. Run from `Tese/src` with
  `PYTHONPATH=.`:

```bash
FIG_OUT=C:/Users/eduar/Desktop/Tese/Thesis_Overleaf/Figures C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe -m Plots.results_figures.ch6_figures
```

```bash
TAB_OUT=C:/Users/eduar/Desktop/Tese/Thesis_Overleaf/Tables C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe -m Plots.results_figures.ch6_tables
```

- Table bodies are generated files (`Tables/<name>.tex`), so do not edit them in the thesis repo.
  Captions and labels stay in `Thesis_Results.tex`.
- `make_all` and `tables`, in the same package, draw the previous set, which the thesis no longer uses.

## Configuration is the interface

`Tese/src/Input_File/simulation_parameters.py` is one hand-edited control panel. Changing what the
simulator does normally means editing it, not the code. Vehicle constants are in
`Auxiliary/rocket_specs.py`: one flat Falcon-9-like two-stage vehicle.

**Read the relevant part of `Tese/worktree.md` before touching the config** (it is long, so search it).
It says which combinations are valid, which raise and which are silent no-ops: §1 decision tree, §2
parameter catalog, §3 compatibility matrix, §4 gotchas. Update it when config semantics change.

**The defaults are not what the batches fly.** Each suite overrides them in its baseline (for example,
the matrix flies `GUIDANCE_REFRESH_MODE="cycle"` where the default is `"in_rhs"`). For how an archived
run was flown, read its manifest, not the config file.

Dispatch order in `main.py`; each level overrides the ones below it:

1. `MULTI_GUIDANCE_ENABLED=True`: the segmented multi-law solver. Ignores `GUIDANCE_MODE` and
   `COAST_METHOD`.
2. `GUIDANCE_MODE="indirect_pmp"`: its own swarm over costates, timing and kick. Ignores `COAST_METHOD`.
3. `COAST_METHOD` picks the solver for every other law: `pso_coast`, `direct`, `apogee_check` or
   `reference_track`. Any value `main.py` does not recognise falls through to the apogee check, so a new
   value needs its own branch there.

Nine guidance laws: `gravity_turn`, `linear_tangent`, `bilinear_tangent`, `apollo`, `cpr`, `peg`,
`peg_new`, `exp_shooting`, `indirect_pmp`. Not every law pairs with every coast method (worktree.md §3).

## Architecture

The state is `[s, r, v, γ, m]`: downrange, geocentric radius, speed, flight-path angle, mass. Every
guidance law outputs one thing, `α = θ − γ`, the angle between thrust and velocity. Trajectory arrays are
`data[row, step]`; a constant latitude row is appended for the plots and archives.

```
main.py                      one branch per dispatch level, printing, then the plot suite
run_results_matrix.py        batch suites; run_archive.py browses the archives
Simulation/
  rocket_ascent.py           the physics: EOM, events, legacy run() and run_stage1(); module globals
  solver.py                  apogee_check: grid search over the kick angle
  pso_coast_solver.py        burn–coast–burn swarm; owns GuidanceState and the Stage-2 ODE
  direct_pso_solver.py       single continuous burn; reuses GuidanceState and that ODE
  indirect_pso_solver.py     PMP: propagates the state and three costates
  hybrid_search.py           swarm monitoring and the SLSQP refinement shared by the three swarms
  stage1_law.py              open-loop laws that steer Stage 1 (Ascent Case C)
  reference_track_solver.py  no search: peg_new or apollo flies the PMP reference's plan
  segmented_guidance_solver.py  ordered schedule of (law, altitude)
  segment_reference.py       builds and caches the PMP reference (Output/pmp_reference.npz)
Guidance/                    one module per law, pure functions
Auxiliary/                   constants, atmosphere, gravity, earth_rotation, losses, rocket_specs
Archive/                     run records: writing, finding, comparing
Plots/results_figures/       thesis figures and tables; _data.Case is the loader for any archive
Plots/new_metrics/           the per-run plot suite
```

**There are two guidance dispatchers, and a fix in one does not reach the other.** When you fix a
guidance bug, check both:

- Legacy (`apogee_check`): `rocket_ascent.rocket_dynamics()`, with guidance state in module globals.
- Swarms (`pso_coast`, `direct`, segmented): `pso_coast_solver._compute_alpha_stage2()`, with a
  `GuidanceState` object per trajectory.

So the same `GUIDANCE_MODE` can fly differently under different coast methods (`cpr` is one example).

**Stage 1 is shared** by all swarm solvers through `ra.run_stage1()`. The gravity turn's kick there is set
by `GRAVITY_TURN_KICK` (`"instantaneous"` or `"pitch_hold"`); `KICK_PROFILE_MODE` acts only in the legacy
`run()`.

## Modelling decisions to keep

These were settled with the user or against the source papers. Do not change them without asking.

- **Rotation** (`EARTH_ROTATION_MODEL = "launch_site"`): the ascent is planar, latitude is held at the
  launch site, and the speed ω·r·cos φ₀ is credited along-track in full, in the same way in the target,
  frame conversion, loss budget and pseudo-forces. Never project it on the azimuth or propagate latitude.
- **Pseudo-forces are all or nothing** for a whole ascent. The driving solver sets them with
  `ra.set_pseudo_forces_for_run()`; never infer them from the config.
- **The PMP** carries the pseudo-forces, lift and induced drag in its state equations only. The costate
  equations stay as published.
- **Aerodynamics** are a drag polar: `C_L = C_L_ALPHA·α`, `C_D = C_D0 + K_D·C_L²`. Every kernel goes
  through `ra.aero_forces_at` or `ra.stage2_aero` (the latter under `STAGE2_DRAG`).
- **The fairing** is dropped at a planned altitude, `ALT_NO_ATMOSPHERE` (65 km), by default. The legacy
  path uses an event and the swarms call `ra.shed_fairing_if_due()`; both use `ra._fairing_margin()`.
- **`peg`, `peg_new` and `apollo` follow their sources**, and their known limits are to be reported, not
  patched. Classical `peg` has no unique solution at this vehicle's low thrust-to-weight ratio.
  `peg_new` misbehaves with freeze thresholds under about 10 s.
- **Under `pso_coast`, closed-loop laws steer the burn before the coast towards the final orbit**, not an
  intermediate target. This is documented and deliberately not fixed.
- **Under `pso_coast` the tangent laws are open-loop**: the search picks their constants, and their time
  runs continuously from first Stage-2 ignition to final cutoff, through the coast.

**Archives and references go stale when the physics changes.** Rotation and aerodynamics labels are
checked by the reference cache, the archive guard, the figure loader and the tests. If one refuses an
archive, the archive predates the current model: do not work around the check. The tracked
`pmp_reference.npz` is in that state, so a segmented or `reference_track` flight would start a rebuild
that takes hours and overwrites it. Ask first.

## Rules for editing the code

- **New force terms go in `diff_eom_base`, not in `rocket_dynamics`**, or the swarm solvers miss them.
  Mirror the term in the PMP's own kernel, `indirect_pso_solver._stage2_state_rates`. No test catches a
  missing one.
- **Never latch an event from the ODE right-hand side.** `solve_ivp` calls it at trial times the
  trajectory may never reach. Write an `interrupt_*` function that returns a signed function of the state,
  with `direction` set, and read the crossing from `t_events` / `y_events`, not from the last sample.
- **Read thrust with `ra.thrust_on_grid()`**, never by interpolating `ra.thrust_history`, which also logs
  trial points.
- **Module globals in `rocket_ascent.py` leak between trajectories.** A new global must be reset in both
  reset blocks, in `run()` and `run_stage1()`, and the two must stay in step.
- **Never assign to a constant in `rocket_specs` or `constants` at run time.** Some modules bind them at
  import, so part of the code would keep the old value. Pass the value, or gate the term with a flag.
- **Feature flags keep old paths byte-identical** (`_IN_PSO_STAGE1`,
  `_stage1_kick_handled_by_gamma_jump`, `_SEGMENTED_ALPHA_HOOK`). Preserve that when editing.
- **Under the rotating apogee check, the last sample is 1000 s past insertion.** Read the insertion from
  `ra.STATE_INSERTION` and the frame from `ra.FINAL_STATE_INERTIAL`; do not infer them.
- **To re-fly a solution, use the archive's `decision_vector`.** The printed one is rounded.

## Output

- `Tese/src/Output/` holds data only and `Tese/src/Output_Plots/` holds every figure. Both are ignored by
  git, except the force-added `pmp_reference.npz`. Neither depends on the working directory.
- Every run archives itself as `.npz`, `.json` and `.manifest.json` (`ARCHIVE_RUNS`). The manifest holds
  the full configuration, vehicle constants and git commit. Nothing is overwritten, except by re-running
  a batch case into the same root.
- Standalone scripts that print Greek letters or `°` need `PYTHONIOENCODING=utf-8` on this console.

## Other documentation

- `Tese/README.md`: short overview for users.
- `Tese/Code_Overview/code_overview_detailed.md`: the model explained without source code, useful for
  thesis prose.
- `Tese/Project_Description/`: guidance modes, optimization process, Earth rotation, equations of motion.

If a document disagrees with `Tese/worktree.md` or the code, trust the code, then `worktree.md`.
