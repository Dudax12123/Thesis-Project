# Ascent Cases A–D: how the simulations are run

This note describes how the production batch of thesis Section 5.4 is flown, for the session that edits
the thesis. It describes the method only; results come from the batch.

Written 2026-12-07 from the Thesis-Project code at `9d829b0` and the thesis at Overleaf
`62602ac`.
Sources: `Tese/src/run_results_matrix.py` (`BASELINE_CH5`, `build_chapter5`), `Simulation/hybrid_search.py`,
`Input_File/simulation_parameters.py` and `dev-notes/chapter5-runs/launcher.py`.
The thesis flags concerned are T87–T95 in `dev-notes/thesis-flags.md`.

---

## 1. The flights

21 flights: the pairs of the thesis figure `ascent_case_combinations` and Table `tab:case_summary`.

| Case | First stage | Second stage | Coast | Flights |
|---|---|---|---|---|
| A | gravity turn | gravity turn, constant pitch rate, linear tangent, bilinear tangent, exponential pitch, Apollo guidance, powered explicit guidance | yes | 7 |
| B | gravity turn | the same seven laws | no | 7 |
| C | gravity turn, constant pitch rate, linear tangent, bilinear tangent, exponential pitch | optimal control | yes | 5 |
| D | gravity turn | optimal control | yes | D1: rotating Earth; D2: no atmosphere |

## 2. The common ascent

As in Table `tab:events`:
- non-rotating Earth (except D1);
- exponential atmosphere without wind, with the drag polar and the nozzle back-pressure in both stages;
- vertical rise of 7.5 s, then an instantaneous kick of γ to γ_p;
- 1900 kg fairing jettisoned crossing 65 km (D2 has no fairing: section 6);
- MECO on propellant exhaustion, separation at MECO + 3 s, second-stage ignition at MECO + 8 s;
- target: circular orbit at 280 km, γ = 0;
- figure of merit: the propellant left at insertion.

## 3. The search: a hybrid of particle swarm and SLSQP

Every case searched by a swarm (all of A, the four open-loop laws of B, all of C and D) uses the same
hybrid method, and no other refinement method follows it:

**One particle swarm, run to its last generation, whose best point is handed to one SLSQP run.**

### 3.1 The swarm

- **No stopping test.** The swarm runs every generation: no convergence or stall test ends it early,
  and it is not restarted.
- **Coefficients:**
  - Clerc–Kennedy constriction, ω = 0.7298 and c1 = c2 = 2.05;
  - velocity limited to 0.5 of each variable's range;
  - ring topology with four neighbours.
- **Budget:**
  - A and B: 250 particles × 1000 generations (250 000 ascents);
  - C and D: 750 × 1500 (1 125 000 ascents).
- **Cost:** the penalized sum J of `ssec:cost_function`.
  - Weights w_J = 1, w_h = w_v = 100, w_γ = 10, γ_ref = 1°. Case B uses w_γ = 3.
  - C and D add the transversality residual of the duration-stationarity conditions, with w_H = 10
    (Eq. `indirect_augmented`).
  - A crash costs C = 10^20.
- **Optimal-control costates:** searched on [−1, 1] each, then normalized to unit length at ignition.

### 3.2 The SLSQP run

- **Start:** the swarm's best point.
- **Problem:**
  - it minimizes the second-stage burn time as a fraction of its maximum (J_nd), the quantity the swarm
    minimizes;
  - subject to the three insertion conditions (altitude, speed, flight-path angle) as equality
    constraints, scaled by their tolerances;
  - the terminal conditions are therefore constraints here, not penalties, and the transversality term is
    not used.
- **Variables:** all of the case's design vector, scaled to [0, 1] within the swarm's bounds.
  - For optimal control, the costate direction is varied as two angles, since only the direction of λ0
    matters.
  - γ_p and the first-stage constants are among the variables, so no separate continuation in γ_p is
    needed.
- **Gradients:** central differences with a step of 1e-6 of each scaled range. They become one-sided at a
  bound, or where one of the two probes crashes.
- **Stopping rules:**
  - **Converged:** an iteration changes the propellant by less than 0.01 kg while the orbit miss, summed
    in units of the feasibility tolerances, is below 0.1.
  - **Stalled** (where the orbit cannot be met): 10 iterations running, each under 0.01 kg, with the miss
    reduced by less than 0.1 over them. The run is marked failed if the point is infeasible.
  - **Cap:** 1000 iterations, a safety limit only.
- **What is kept:**
  - The polished point replaces the swarm's only if it is feasible and leaves at least as much propellant.
    Otherwise the swarm's point stands.
  - If the last SLSQP iterate is infeasible, the best feasible ascent it flew is kept.
- **Archive:** each run stores the swarm's per-generation history and exit flag, and the polish's
  accepted iterates and exit flag.

### 3.3 Feasibility tolerances

These are used by both the swarm's exit flag and the SLSQP run:
- 1 m in altitude, 0.01 m/s in speed, 1e-3° in flight-path angle.
- **10 m in altitude for the closed-loop laws of Case A** (Apollo guidance, powered explicit guidance).
  - These laws refresh their solution once per guidance cycle, so their final altitude moves in steps of
    about 2 m between decision vectors 1e-6 apart. A 1 m tolerance cannot be met.
  - A 10 m altitude error is worth about 0.04 kg of propellant.

### 3.4 Grid search with Brent refinement (B with gravity turn, Apollo, PEG)

- **Grid:** 500 values of γ_p over [1.50, 1.57] rad. Apollo and the gravity turn add a nested grid of 21
  burn lengths over 50–100 %.
- **Refinement:** Brent's method, to 1e-7.
- **PEG:** it ends its burn on its own time-to-go, so its only variable is γ_p, and its cost is the
  propellant alone.
- These cases are not followed by SLSQP.

### 3.5 What changes in the thesis text

- **§4 "Local Refinement" (`ssec:pmp_polish`)** now describes:
  - Levenberg–Marquardt on the necessary conditions, with γ_p continuation, for optimal control;
  - Nelder–Mead for the open-loop laws;
  - acceptance at 1 m / 1 cm/s / 1e-4°.
  - **Replace all of this with the single SLSQP run of 3.2**, the same for every swarm case, and the
    tolerances of 3.3.
  - The Levenberg–Marquardt refinement is not used in this batch.
- **§5.4.5 (Case C):** the sentence "refined by a local refinement algorithm, which solves the
  optimality conditions" should describe the same SLSQP run.
- **§4 PSO:** "the search ends only when the last generation is complete" already matches.

## 4. Design vectors and bounds

The design vectors and their order are as in §5.4:
- **A:** [Δt_c, Δt_r%, coast-start%, γ_p, c2]
- **B:** [γ_p, Δt_r%, c2]
- **C, D:** [λ0r, λ0v, λ0γ, Δt_c, Δt_r%, coast-start%, γ_p, c1]

The bounds flown are below. They replace the old Chapter 6 table `tab:pso_settings` that §5.4 cites (T92).

| Variable | A | B (swarm) | C and D |
|---|---|---|---|
| Coast Δt_c [s] | [10, 3000] | — | [10, 3000] |
| Burn fraction Δt_r [%] | [0, 100] | [50, 100] | [0, 100] |
| Coast start [%] | [5, 100] | — | [5, 100] |
| Kick γ_p [rad] | [1.50, 1.57] | [1.50, 1.57] | [1.50, 1.57] |
| Initial costates λ0 | — | — | [−1, 1] each |
| Second-stage pitch rate θ̇ [°/s] | [0.001, 1] | [0.001, 1] | — |
| Second-stage tangent θ_i [°] | [−20, 70] | [−20, 70] | — |
| Second-stage tangent θ_f [°] | [−40, 30] | [−40, 30] | — |
| Second-stage bilinear η | [0.1, 0.97] | [0.1, 0.97] | — |
| Second-stage exponential a [rad] | [0, 1.6] | [−0.5, 1.6] | — |
| Second-stage exponential b [1/s] | [−0.05, 0.005] | [−0.05, 0.05] | — |
| First-stage pitch rate θ̇ [°/s] | — | — | [0.02, 1] |
| First-stage tangent θ_i [°] | — | — | [45, 89] |
| First-stage tangent θ_f [°] | — | — | [−20, 70] |
| First-stage bilinear η | — | — | [0.1, 0.995] |
| First-stage exponential a [rad] | — | — | [0.8, 1.8] |
| First-stage exponential b [1/s] | — | — | [−0.05, 0.005] |

Why some bounds are set as they are (each is a user decision):
- **Coast ≥ 10 s and coast start ≥ 5 %.** A zero coast, or a coast that starts at ignition, is a corner of
  the box where the local search finds a false stationary point.
- **Coast ≤ 3000 s,** the same for A, C and D, so that A and C differ only in the second-stage steering.
- **Pitch rate down to 0.001 °/s,** so that slow pitch programs are admissible.
- **Bilinear η up to 0.97.** With a long coast, almost all of the pitch change falls in the first burn.
- **B's exponential box is wider than A's.** Without a coast, the burn must be able to end pitched below
  the horizon.

Sizes: A 4–7 variables, B 1–5, C 7–10, D 7.

## 5. Seeds

- **A and B:** one search each, seed 42.
- **C and D:** five independent searches each, seeds 1, 2, 3, 4 and 42. Each is a complete swarm plus its
  SLSQP run.
  - All five are archived.
  - The rule for which seed represents a case in Chapter 6 is set after the batch.
- **Total:** 14 searches for A and B, 35 for C and D.

## 6. Model choices per case

- **A, B, C:** the common model of section 2.
- **D1:** C_gravity_turn with a rotating Earth.
  - Launch site at latitude 28.5°.
  - The launch-site speed ω·r·cos φ is credited along-track, in the target as well.
  - Coriolis and centrifugal terms act in both stages.
  - Everything else is as in C_gravity_turn.
- **D2:** C_gravity_turn without the atmosphere.
  - Removed: drag, lift and the nozzle back-pressure (both stages fly their vacuum thrust).
  - No fairing: without an atmosphere none is needed, so the vehicle launches without its 1900 kg
    (booked in the first-stage structure).
  - Everything else is as in C_gravity_turn.
- **Optimal control in all cases:** its costate equations and control law leave out the aerodynamic
  forces, the pseudo-forces and the pressure term of the thrust, as stated in Chapter 3. The state
  equations it flies include them.

## 7. Execution

- **Each flight runs in its own process** and writes its own archive (trajectory, decision vector, swarm
  and SLSQP histories, and a manifest with the whole configuration and the code commit).
- **Frozen checkout:** the batch runs from a frozen copy of the code, so every flight is tied to one
  commit.
- **Machine:** a laptop with 8 performance and 16 efficiency cores, one search per core, all 49 in one
  batch.
- **Measured costs per search** (each figure scaled to the full budget):
  - A and B: about 1 to 7 h;
  - C and D: about 11 h on a performance core;
  - B's grid searches: under a minute to about 1.6 h.
