# Simulator Configuration — Choices and How They Tangle

This document maps **every choice a user can make** in the launch-ascent simulator and **how each
choice constrains, rewrites, or breaks the others**. It is meant to be read *before* you edit the
config and press run, so you can tell which combinations are valid, which are silently ignored, and
which crash.

All settings live in two files (paths below are relative to `Tese/src/`):

- **`Input_File/simulation_parameters.py`** — the mission/guidance/optimizer config (everything you
  normally tune).
- **`Auxiliary/rocket_specs.py`** — the launch-vehicle constants (single fixed vehicle).

Dispatch and guard logic that ties choices together lives in `main.py`,
`Simulation/rocket_ascent.py`, and the three solvers in `Simulation/` (`pso_coast_solver.py`,
`direct_pso_solver.py`, `indirect_pso_solver.py`). Body constants are fixed in
`Auxiliary/constants.py`.

> ### What this build is NOT
> This is the current (reverted/baseline) code. There is **no vehicle registry / `set_vehicle()`**
> (the vehicle is one flat Falcon-9-like spec you edit by hand), **no `NUM_STAGES` flag** (staging is
> hardwired to exactly two stages), and **no planet/body selector** (Earth-only; `constants.py` is
> fixed). If you came here expecting multi-vehicle / multi-stage / multi-planet switches, they are not
> in this build.

### Legend for the "tangle" markers used throughout

| Marker | Meaning |
|---|---|
| **requires** | Has no effect (silent no-op) unless another flag is also set. |
| **forbids / raises** | An illegal combination — the run aborts with `ValueError`/`ImportError`. |
| **changes behavior** | Legal, but the physics/result differs depending on another choice. |
| **silently ignored** | The setting is read elsewhere but this code path never honors it — no warning. |
| **known-broken / footgun** | Works in some paths, surprises you in others; read the note. |

---

## 1. Decision-tree walkthrough — pick in this order

The choices are *not* independent knobs you can set in any order. The code dispatches on them in a
definite order; setting a downstream choice without respecting an upstream one is how you get silent
no-ops. Walk them top-to-bottom.

```
┌─ STEP 0 ── MULTI_GUIDANCE_ENABLED ? ────────────────────────────────────────┐
│  True  → SEGMENTED (multi-law) world. Ignores the single GUIDANCE_MODE and   │
│          flies the GUIDANCE_SEGMENTS schedule (gravity turn → law@alt → … →   │
│          orbit), each non-final law aiming at an indirect-PMP waypoint, the   │
│          last law inserting to orbit. Built on pso_coast; needs PyGMO + a     │
│          cached PMP reference. STEPS 1–5 then describe the SINGLE-law modes   │
│          only. → see "§1b. Segmented guidance" below.                        │
│  False → continue to STEP 1 (single-law modes).                             │
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 1 ── GUIDANCE_MODE == "indirect_pmp" ? ───────────────────────────────┐
│  YES → dedicated branch (main.py:292). It runs its OWN 7-variable PSO        │
│        (costates + timing + kick) and IGNORES COAST_METHOD / KICK_PROFILE_   │
│        MODE / RUN_FAST / DIRECT_* entirely. Requires PyGMO (hard ImportError │
│        at indirect_pso_solver.py:687). → jump to STEP 6 (env/orbit only).    │
│  NO  → continue to STEP 2.                                                   │
│  NOTE: the shipped default IS "indirect_pmp", so out of the box COAST_METHOD │
│        below is inert until you change GUIDANCE_MODE.                        │
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 2 ── COAST_METHOD (the top-level dispatcher, main.py:405) ────────────┐
│  "pso_coast"            → Simulation/pso_coast_solver.py  (4-var PSO,        │
│                           thrust→coast→thrust, direct insertion). PyGMO req. │
│  "direct"               → Simulation/direct_pso_solver.py (always PSO:       │
│                           2-var PSO over gamma_p + burn %). PyGMO req.       │
│  "apogee_check"         → legacy single-burn-to-apogee + impulsive          │
│                           circularisation (brute-force kick search).        │
│  "reference_track"      → Simulation/reference_track_solver.py (NO search:  │
│                           peg_new or apollo flies the PMP reference's kick, │
│                           arc-1 end state and coast). peg_new ends both     │
│                           burns on its own t_go; apollo ends arc 1 at the   │
│                           reference's cutoff instant. No PyGMO with a       │
│                           valid cache.                                      │
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 3 ── GUIDANCE_MODE × COAST_METHOD compatibility ──────────────────────┐
│  exp_shooting + pso_coast      → SUPPORTED: PSO optimises the pitch-law       │
│                                  coeffs (a, b) as 2 extra decision vars,     │
│                                  re-epoched per arc (no per-arc fsolve).      │
│  lin/biln_tangent + pso_coast  → OPEN-LOOP (2026-09-11): PSO optimises θ0,  │
│                                  θf (+ mid-span η for bilinear); tan θ is    │
│                                  linear/bilinear in time from first ignition │
│                                  to planned final cutoff, NOT re-epoched.    │
│                                  No t_go. Other architectures keep the old   │
│                                  closed-loop form as a fallback.             │
│  apollo + apogee_check         → now RAISES ValueError (main.py): apollo's   │
│                                  vy=0/alt-at-burnout endpoint ≠ the apogee   │
│                                  cut. Use peg_new here, or apollo+direct.    │
│  {grav_turn,lin/biln_tangent,  → ✗ SUBORBITAL under "direct": one burn, no  │
│   cpr,exp_shooting} + direct     coast can't loft to target. Only apollo/    │
│                                  peg/peg_new close it; use pso_coast/apogee. │
│  cpr + apogee_check            → kick forced to 0, no kick optimisation      │
│                                  (main.py:761). cpr flies vertical first.    │
│  cpr + pso_coast/direct        → flies the gamma_p kick like every mode;     │
│                                  PSO optimises theta_dot (1 extra var). The  │
│                                  legacy Stage-1 cpr branch is gated off here │
│                                  (_IN_PSO_STAGE1) so it no longer crashes.   │
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 4 ── KICK_PROFILE_MODE ("triangular" | "instantaneous") ──────────────┐
│  Honored ONLY in the legacy run() path (rocket_ascent.py:1062, 1887),       │
│  i.e. ONLY under apogee_check now. All three PSO solvers call run_stage1(),  │
│  which ALWAYS uses the instantaneous gamma-jump (rocket_ascent.py:2514) →   │
│  "triangular" is a SILENT NO-OP under pso_coast / direct / indirect_pmp.     │
│  Convention also switches: triangular searches kick over                    │
│  [ALPHA_LOWEST, ALPHA_HIGHEST]; instantaneous searches gamma_p in           │
│  [1.50, 1.57] rad with kick_angle = gamma_p − pi/2.                          │                          │
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 5 ── ATMOSPHERE_EXIT_METHOD ──────────────────────────────────────────┐
│  Sets WHEN guidance can switch on. Gates Stage-2 activation for 5 of 7       │
│  modes (linear/bilinear tangent, apollo, peg, peg_new). cpr and             │
│  exp_shooting do not gate their initial trigger on atmosphere exit.         │
│  Only ONE threshold matters, chosen by the method:                          │
│    "altitude" → ALT_NO_ATMOSPHERE ; "dynamic_pressure" →                     │
│    DYNAMIC_PRESSURE_THRESHOLD ; "aerothermal_flux" → AEROTHERMAL_FLUX_THRESH.│
└─────────────────────────────────────────────────────────────────────────────┘
        │
┌─ STEP 6 ── Environment / orbit (applies in every path) ─────────────────────┐
│  ENABLE_EARTH_ROTATION gates the whole pseudo-force/azimuth family:         │
│    COMPUTE_CROSS_HEADING_COUNTER_FORCE requires INCLUDE_PSEUDO_FORCES        │
│    AZIMUTH_INCLINATION_MODE=="iterative" is force-overwritten to            │
│                                        "formula_compare" under pso_coast     │
│                                        (main.py:424).                        │
│  Plus the always-on targets: TARGET_ORBITAL_ALTITUDE,                        │
│  TARGET_ORBIT_INCLINATION, LAUNCH_LATITUDE.                                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Shortcut intuition.** `MULTI_GUIDANCE_ENABLED=True` (§1b) and `GUIDANCE_MODE="indirect_pmp"` are
each a world of their own (ignore steps 1–5 / 2–4 respectively). Otherwise `COAST_METHOD` decides
which solver runs, and *that* decides whether `KICK_PROFILE_MODE` / `RUN_FAST` / the `DIRECT_*`
tolerances mean anything at all.

---

## 1b. Segmented (multi-law) guidance — the `MULTI_GUIDANCE_ENABLED` world

A separate top-level mode (like `indirect_pmp`): when `MULTI_GUIDANCE_ENABLED = True`
(`simulation_parameters.py` §8a-bis) the single `GUIDANCE_MODE` is ignored and the rocket flies an
ordered schedule of guidance laws, each starting at a chosen altitude. Dispatched from `main.py`
(segmented branch) → `Simulation/segmented_guidance_solver.py`. Requires PyGMO.

**What it does.** The FIRST law in `GUIDANCE_SEGMENTS` takes over right after the kick — gravity turn
is no longer a forced prefix, it is just one selectable law (put `("gravity_turn", 0.0)` first for a
passive lead-in). Each subsequent law then takes over at its activation altitude. Every non-final
segment aims at the indirect-PMP optimal `(alt, v, γ)` waypoint at the NEXT activation altitude; the
LAST segment aims at orbit insertion. A guidance law can therefore fly DURING Stage 1 (e.g. apollo
activating at 40 km, sub-MECO) — the thing the single-law modes can't do (they gate guidance on
Stage-2 ignition).

**Anti-collapse t_go.** In segmented mode t_go is the planned-deadline countdown `deadline − t`
(NOT the rocket-equation estimate that saturates at the stage boundary), deadlines sourced from the
PMP reference timing. So the t_go-dependent laws (apollo, linear/bilinear tangent) count down
monotonically across staging instead of pinning at a constant. This is what lets them fly Stage 1.

**Insertion.** Same as `pso_coast`: a thrust→coast→thrust Stage-2 profile with DIRECT orbit
insertion by the final law (no impulsive circularisation). The PSO (base 4-var
`[Δt_c, Δt_r%, coast_start%, γ_p]`, driven by the dedicated `PSO_MG_*` block §2.11-bis) tunes the
kick + burn/coast timing. The activation altitudes are user-fixed by default, or — when
`MULTI_GUIDANCE_OPTIMIZE_ALTITUDES=True` — appended to the decision vector as `(n−1)` extra variables
(every segment except the first) and PSO-optimised to minimise Stage-2 burn time (cumulative-fraction
reparametrisation → strictly increasing, within `MULTI_GUIDANCE_ALT_LB/UB`, `_UB` clamped to the
reference apogee). The single coast typically lands inside the final segment — handled by the per-arc
guidance re-init (`restart_for_new_burn`), the same mechanism single-law pso_coast uses.

**The coast is not a segment boundary.** The schedule is keyed on altitude, so by default the final
law aims at the **orbit** in both Stage-2 burns and the swarm's timing cuts the first one short: the
arc-1 targeting gap of `pso_coast`. With `[("gravity_turn", 0), ("peg_new", 120 km)]` the 120 km
waypoint belongs to the gravity turn, which cannot steer, so no burn has an intermediate target.
`SEGMENTED_LAW_TERMINATED_ARCS = True` (2026-09-25, both matrix segmented cases) closes the gap
(`run_segmented_law_terminated`):
- The laws before the final one fly the schedule as before and burn on until the final law takes
  over.
- The final law, which must be `peg_new`, aims arc 1 at the PMP reference's **coast start** (the
  state where the reference's first burn ends: 164.7 km, 7590.5 m/s, 2.81° for the tracked cache)
  and ends it on its **own t_go**, frozen at `APOLLO_FREEZE_THRESHOLD` (10 s).
- The vehicle coasts the swarm's `Δt_c`.
- Arc 3 aims at the orbit and ends on peg_new's own t_go.

This is `show_ref_track`'s cutoff rule (`reference_track_solver.fly_law_terminated_arc`, cycle
refresh on accepted states). The swarm keeps only the kick, the coast and the hand-off:
x = `[Δt_c, γ_p]` + the altitude fractions. Every activation altitude must lie below the coast
start (a fixed schedule raises otherwise), and the optimised ones are capped at 0.98× its altitude
(161.4 km instead of ~490 km).

Measured on the reference's own kick and coast with the 120 km hand-off:
- Arc 1 misses the coast start by +0.03 km, −0.13 m/s and +0.045°. `show_ref_track` misses by
  0.03 km and 0.1 m/s.
- Arc 3 lasts 1.4 s.
- The insertion orbit is 491.8 × 504.7 km, delivering 25 490.3 kg against the reference's 26 161.2
  kg. The gravity turn flying Stage 2 from ignition to 120 km is part of that gap.
- Each flight costs 0.096 s, against 0.129 s for the swarm-timed form.

Hand-off altitudes of 146 km and above are infeasible at that kick: the unsteered gravity turn never
climbs that high in Stage 2, and the objective rejects them (J ≈ 2924). The fitness J equals the
dense re-run's J exactly. `tests/test_segmented_law_terminated.py` pins all of this.

| Variable (§8a-bis) | Allowed | Default | Controls / tangles |
|---|---|---|---|
| `MULTI_GUIDANCE_ENABLED` | bool | `False` | Master switch. **False ⇒ NOTHING here applies; every single-law path is byte-identical.** True ⇒ ignores `GUIDANCE_MODE`, `COAST_METHOD`, `KICK_PROFILE_MODE`, `RUN_FAST`, `DIRECT_*`, `TGO_ESTIMATOR`, `GUIDANCE_TGO_USE_PSO_PLAN`. |
| `GUIDANCE_SEGMENTS` | list[(law, alt_m)] | `[("gravity_turn",0.0),("apollo",40e3),("peg_new",120e3)]` | Ordered schedule; altitudes strictly increasing (raises otherwise). The FIRST entry flies right after the kick (its altitude normalised to 0.0); gravity turn is a selectable law, NOT a forced prefix. Last entry inserts to orbit. 3+ entries work unchanged. |
| `MULTI_GUIDANCE_OPTIMIZE_ALTITUDES` (§11d) | bool | `True` | Append the `(n−1)` non-first activation altitudes to the PSO decision vector (→ `4+(n−1)` vars) and optimise them to minimise Stage-2 burn time. False ⇒ use the `GUIDANCE_SEGMENTS` altitudes as-is. |
| `MULTI_GUIDANCE_ALT_LB` / `_UB` (§11d) | float m | `10e3` / `TARGET_ORBITAL_ALTITUDE` (500e3) | Bounds for the optimised activation altitudes. `_UB` is now the objective orbit altitude (2026-07-23, was hardcoded `200e3`), still clamped at runtime to 0.98× reference apogee ⇒ effective ~490 km. Lets a late-insertion hand-off go as high as physically sensible. |
| `SEGMENTED_LAW_TERMINATED_ARCS` | bool | `False` | Who ends the two Stage-2 burns. False: the swarm (`[Δt_c, Δt_r %, coast start %, γ_p]`), and the final law aims at the orbit in both. True: the final law, which must be `peg_new`: arc 1 to the reference's coast start and arc 3 to the orbit, each ended on its own t_go; x = `[Δt_c, γ_p]`. Every activation altitude must lie below the coast start; the optimised bound is capped at 0.98× it. See the "coast is not a segment boundary" paragraph above. **The results matrix sets True for both segmented cases (2026-09-25).** |
| `SEGMENT_INTERMEDIATE_FREEZE_THRESHOLD` | float s | `2.0` | Coefficient-freeze t_go for intermediate (non-final) segments; final segment uses `APOLLO_FREEZE_THRESHOLD`. ⚠ **Too low for peg_new since its 2026-09-23 realignment:** λ'_r grows like r_go/t_go³, so below ~10 s the corrector has no fixed point and t_go stops falling. A law-terminated burn frozen at 2 s never ended (ran to propellant exhaustion, `dev-notes/arc1_reference_track.py`); 10 s tracked the PMP waypoint to 0.03 km. Segmented runs are not yet re-flown under it. |
| `PMP_REFERENCE_CACHE` | path | `Tese/src/Output/pmp_reference.npz` | npz cache of the indirect-PMP reference (the waypoint source). First disk-serialised artifact in the repo. Since 2026-09-23 it also stores the reference's `decision_vector`, the plan `COAST_METHOD="reference_track"` flies (`segment_reference.get_pmp_reference_plan`). A cache seeded from an archive before that raises rather than rebuild, and names the archive to re-seed from; a swarm-built one is rebuilt once. |
| `PMP_REFERENCE_USE_CACHE` | bool | `True` | Load the cache if present & input-hash matches; else rebuild. |
| `PMP_REFERENCE_FORCE_RERUN` | bool | `False` | Rebuild the reference even if a valid cache exists. |
| `PMP_REFERENCE_PSO_PARTICLES` | int or `None` | `250` | Reference-build swarm size. `None` ⇒ use `PSO_N_PARTICLES`. Set equal to it on 2026-09-16: same budget and seed as the PMP swarm, so the reference is the `pmp_baseline` trajectory by construction (a change auto-rebuilds). |
| `PMP_REFERENCE_PSO_GENERATIONS` | int or `None` | `1000` | Reference-build generations. `None` ⇒ use `PSO_MAX_GENERATIONS`. Set equal to it on 2026-09-16 (see above). |

**Supported laws** in `GUIDANCE_SEGMENTS`: `gravity_turn`, `apollo`, `peg_new`, `linear_tangent`,
`bilinear_tangent`, `indirect_pmp`, `cpr`, `exp_shooting` (classic `peg` deferred). `cpr` (θ̇) and
`exp_shooting` (a, b) steer by constants the swarm chooses (2026-10-30): each such segment appends
them to the decision vector in schedule order, after the base variables and before any altitude
fractions, with the `PSO_COAST_*` bounds. Both re-initialise at every restart (hand-off, Stage-2
ignition, end of coast); exp_shooting restarts from the same `a` each time, so it steps at each. The two tangent laws are **angle-only** —
they match a waypoint's flight-path angle but not its altitude/velocity, so their waypoint tracking is
weaker than apollo/peg_new (they still reach orbit because the final segment does the insertion). An
`indirect_pmp` segment does not run a live law — it **replays** the stored optimal α from the PMP
reference at the current altitude. The reference is **Stage-2-only** (full-ascent was reverted; see
§2.9), so its atmospheric portion is the gravity turn — a segment flying below Stage-2 ignition tracks
that arc, not an optimised atmospheric control.

**PMP reference build.** The first segmented run builds the indirect-PMP optimal trajectory at
`PMP_REFERENCE_PSO_PARTICLES × PMP_REFERENCE_PSO_GENERATIONS` (250×1000 since 2026-09-16, ≈ 2 h — the PMP swarm's own budget and seed, so the reference is the `pmp_baseline` trajectory by construction). Because they are one deterministic run, the cache can be **seeded from the archived `pmp_baseline` case instead of rebuilt**: `segment_reference.cache_from_archive(<case>.npz)` stores its time/state/α under the key of the configuration in force (apply `run_results_matrix.BASELINE` first) and refuses an archive whose manifest disagrees with that configuration on any key input, budget included (`tests/test_segment_reference_cache.py`). `allow_other_search=True` admits a better trajectory than the configured swarm's — the best **polished extremal across seeds** (`dev-notes/pmp_swarm_polish.py`, which writes such archives under `Output/pmp_polish/<case>/`): seed and budget are then not compared, every physics, bound, frame and transversality input still is, and the archive's path, source, label and seed are stored in the cache as `source`. A forced rebuild replaces it with the configured swarm's output and caches it (key = target orbit + vehicle +
Stage-1 engine MODES + reference-PSO settings; NOT `GUIDANCE_SEGMENTS` / `PSO_COAST_*`, so different
schedules and coast budgets reuse the same reference. `ISP_1_MODE`/`THRUST_1_MODE`/`A_E` joined the
key on 2026-08-18: the raw `ISP_1_*`/`F_THRUST_1_*` figures were already keyed, but the mode that
decides which of them Stage 1 actually flies was not, so a mode switch silently reused a reference
built under a different Stage-1 force history). Later runs load the cache and only pay the ~31-min coast PSO;
each run prints "loaded from cache" vs "building … this is slow". **To rebuild at higher fidelity**,
raise the `PMP_REFERENCE_PSO_*` knobs (or set `PMP_REFERENCE_FORCE_RERUN=True`) and run once — the
cache auto-rebuilds when the value changes. PyGMO is needed only for the build. The currently cached
reference (rebuilt 2026-07-16 at 250×500) inserts at 500.0 km / 7172 m/s / γ≈0 with **J'=0.846**,
apogee 500 km, stores `alpha_full`, and its key matches the current inputs so segmented runs load it
from cache.

**Plots.** Honours `PLOT_SUITE` (§2.12) like every other mode. Under the default `"legacy"`
it renders the SAME 17-plot suite as the single-law modes (channels assembled in
`run_segmented_full`; displayed by the `plt.show()` at the end of `main.py`). By default no PNGs are
written — set `SAVE_PLOTS=True` (§2.12) to also save them to `SAVE_PLOTS_DIR`. The **run itself** is
archived either way (§2.12b), including the segment schedule and the optimised hand-off altitudes,
which exist nowhere else once the process exits. The apollo/θ
steering plots show a brief transient at each intermediate handoff (the law's t_go → 0 right at the
waypoint) — harmless to the flight (altitude/γ/orbit stay smooth).

**Validated** end-to-end at full production. Fixed-altitude headline
`[gravity_turn@0, apollo@40km, peg_new@120km]` inserts at ~500 km / ~7176 m/s / γ≈0, J' ≈ 0.84 ≈ the
PMP-optimal cost. **Altitude-optimised** (2026-07-16, `MULTI_GUIDANCE_OPTIMIZE_ALTITUDES=True`,
`PSO_MG` 100×250): **J' = 0.8406**, insertion 499.8 km / 7182 m/s / −0.017° (orbit e=0.0026),
optimised hand-offs **11.6 km / 117.2 km**. Earlier robustness matrix (peg_new chains, angle-only
intermediates, post-MECO activation, 3-segment) all reach ~500 km, e ≤ 0.003; single-law regression
(flag off) unchanged.

**Combination robustness sweep** (2026-07-22, `PSO_MG` 60×150 medium budget, altitude-optimised,
seed 42, optimized-only). Six law combinations — **all reach a bound ~500 km orbit**, so the
altitude-opt PSO is robust across law choices, not just the tuned default:

| combo | J' | opt. altitudes | orbit peri×apo km (e) |
|-------|----|----------------|------------------------|
| gt→peg_new (2-law) | 0.841 | 172.6 | 498×502 (0.0003) |
| gt→lin_tan→peg_new | 0.857 | 10 / 200 | 469×510 (0.0030) |
| gt→apollo→peg_new (default) | 0.861 | 200 / 200 | 498×502 (0.0003) |
| apollo→peg_new (active-first) | 0.875 | 172.6 | 499×502 (0.0002) |
| gt→apollo (2-law) | 1.249 | 200 | 460×587 (0.0092) |
| gt→peg_new→apollo (order swap) | 1.709 | 200 / 200 | 313×575 (0.0192) |

Takeaways: (1) **the terminal law dominates** — `peg_new` last ⇒ near-circular (e ≤ 0.003); `apollo`
last ⇒ mildly elliptical (e 0.009–0.019, γ lofted ~0.5–1°). (2) **Order matters** — PEG in the middle
with apollo last (swap) is the worst of the six (e=0.019, J'=1.71): the strong insertion law belongs
last. (3) angle-only `linear_tangent` is fine as a *shaping* segment because PEG still closes the
insertion (PSO drove its window to the 10 km floor). (4) active-first (`apollo` from post-kick, no
gravity turn) inserts near-perfectly. (5) Medium budget confirms *capability*, not the global optimum:
several optima sit at the 200 km `ALT_UB` cap, and the default's medium-budget local optimum
(J'=0.861, 200/200 km — apollo's window collapses so PEG dominates) is slightly worse than its
full-fidelity optimum (J'=0.8406, 11.6/117.2 km).

**Full-fidelity re-runs** (2026-07-23, `PSO_MG` 100×250, seed 42, `ALT_UB` = objective altitude
~490 km eff., **plots saved per combo** to `Output/plots_mg_fullfi/<combo>/`, 18–19 PNGs each). All
six re-run and stay **near-circular** — the medium-budget ellipticity of the `apollo`-terminal combos
was largely a convergence artifact:

| combo | med J' → full J' | med → full alts [km] | full orbit peri×apo km (e) |
|-------|------------------|----------------------|-----------------------------|
| gt→peg_new (2-law) | 0.841 → 0.848 | 172.6 → 306.3 | 498×503 (0.0003) |
| gt→apollo→peg_new (default) | 0.861 → 0.852 | 200/200 → 479/485 | 500×500 (0.00003) |
| gt→lin_tan→peg_new | 0.857 → 0.852 | 10/200 → 10/332 | 498×506 (0.0006) |
| apollo→peg_new (active-first) | 0.875 → 0.853 | 172.6 → 140.6 | 500×501 (0.0001) |
| gt→apollo (2-law) | **1.249 → 0.869** | 200 → 233 | 458×534 (0.0055) |
| gt→peg_new→apollo (swap) | **1.709 → 0.941** | 200/200 → 165/186 | 491×508 (0.0013) |

Findings: (a) **full fidelity fixed the two elliptical combos** — #3 e 0.009→0.006, #4 e 0.019→0.0013;
the "order swap is bad" conclusion was mostly under-convergence (its full optimum 165/186 km sits
*below* the old 200 km cap). (b) The raised cap **is binding for some** — default (479/485), gt→peg_new
(306), gt→apollo (233), lin_tan (332) all optimise above 200 km; #4 (165/186) and active-first (141)
stay below. (c) The cap raise is **not universally better J'**: for the well-behaved combos (default,
gt→peg_new, active-first) the wider search + fixed seed found a different, slightly-higher-altitude
basin with marginally worse J' than their best-known (e.g. default 0.852@479/485 vs the prior
0.8406@11.6/117.2) — expected for a non-convex seed-dependent PSO; all still insert near-perfectly.
(d) Best full-fidelity combo: **gt→peg_new** (J'=0.848, e=0.0003, simplest 2-law). Ranking by J':
gt→peg_new < default ≈ lin_tan < active-first < gt→apollo < swap.

---

## 2. Reference catalog — every configurable parameter

Tables grouped by area. Columns: **Variable · Allowed values · Default · Controls · Tangles with**.
Unless noted, line numbers are in `Input_File/simulation_parameters.py`.

### 2.1 Guidance law

> `MULTI_GUIDANCE_ENABLED` (§1b) overrides `GUIDANCE_MODE` entirely: when True the table below is
> moot and the ordered `GUIDANCE_SEGMENTS` schedule flies instead.

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `GUIDANCE_MODE` (L119) | `gravity_turn`, `linear_tangent`, `bilinear_tangent`, `apollo`, `cpr`, `peg`, `peg_new`, `exp_shooting`, `indirect_pmp` | `indirect_pmp` | The ascent steering law (post-kick / Stage-2). | Drives **everything**: `indirect_pmp` overrides `COAST_METHOD`; `cpr`/`exp_shooting`/`linear_tangent`/`bilinear_tangent` add extra PSO vars under `pso_coast`; `apollo` **raises** under `apogee_check` (use `peg_new`); under `direct` only `apollo`/`peg`/`peg_new` reach orbit (others → suborbital); `cpr` skips the kick under apogee_check. Invalid value **raises** (`main.py:201`). |
| `GUIDANCE_UPDATE_RATE` (L124) | float s | `2` | Recompute interval for apollo/linear/bilinear coefficients. | Only matters if `GUIDANCE_COEFFICIENTS_FIXED=False`. **No effect on the tangent laws under `pso_coast`** (open-loop since 2026-09-11). |
| `GUIDANCE_REFRESH_MODE` (L300) | `"in_rhs"`, `"cycle"` | `"in_rhs"` | Where apollo / peg_new / peg / closed-loop tangent refresh their coefficients under `pso_coast`, `direct` and the segmented Stage 2 (2026-09-24). `"in_rhs"`: inside the ODE RHS, on solve_ivp's trial points too (historic). `"cycle"`: once per guidance cycle on the accepted state, each thrust arc integrated cycle by cycle (`pso_coast_solver.solve_guided_arc`). | **Changes the results of the 7 affected matrix cases**; every archive before 2026-09-24 is `"in_rhs"`. **The results matrix flies `"cycle"`** (`run_results_matrix.BASELINE`, decision 2026-09-25); hand-flown `main.py` runs keep the config default `"in_rhs"`. No effect on `reference_track`, `direct`'s law-terminated burn (already outside the ODE), open-loop laws, `indirect_pmp` or `apogee_check`. Does **not** reach a law steering Stage 1 through the segmented hook (still in the RHS). Invalid value **raises**. See §4. |
| `APOLLO_FREEZE_THRESHOLD` (L125) | float s | `10.0` | t_go below which apollo/peg coefficients freeze (stability). | apollo, peg, peg_new only. |
| `APOLLO_THRUST_MAGNITUDE_CONTROL` (L127) | `True`/`False` | `False` | If True, apollo also commands thrust magnitude. | apollo only. |
| `GUIDANCE_COEFFICIENTS_FIXED` (L132) | `True`/`False` | `True` | Compute linear/bilinear coeffs once vs. every update; `t_go` always recomputed each step. | linear/bilinear tangent only; gates `GUIDANCE_UPDATE_RATE`. **Silently ignored under `pso_coast`**, where both tangent laws fly open-loop from PSO constants; still live under `apogee_check`/`direct`/segmented. Note the closed-loop form it gates matches the current γ, so with `False` linear tangent returns α ≡ 0 (audit 2026-09-10). |
| `GUIDANCE_TGO_USE_PSO_PLAN` (L140) | `True`/`False` | `False` | Use PSO-planned burn countdown for t_go instead of rocket-equation estimate. | **silently ignored** outside `pso_coast`/`direct(pso)`; excludes `peg_new`; affects apollo/linear/bilinear/cpr/peg — but under `pso_coast` the tangent laws no longer use t_go (open-loop), so there it reaches apollo/cpr/peg only. |
| `TGO_ESTIMATOR` | `rocket_equation`, `peg_new` | `rocket_equation` | t_go estimator for the scalar-t_go modes: gravity-blind rocket-equation vs. peg_new's gravity-aware estimate. | affects apollo/linear/bilinear/cpr(`"tgo"`); **excludes peg** (own T solver) and peg_new (source); cpr under `pso_coast` unaffected (PSO θ_dot); linear/bilinear under `pso_coast` unaffected (open-loop PSO constants, no t_go). **Cost:** `"peg_new"` runs peg_new's whole predictor–corrector (0.02–0.45 ms) on every right-hand-side evaluation of apollo — measured 0.339 vs 0.078 s per `pso_coast` trajectory since the 2026-09-23 realignment (0.119 s before it). |
| `PSO_COAST_TAN_THETA0_{LB,UB}_DEG`, `PSO_COAST_TAN_THETAF_{LB,UB}_DEG`, `PSO_COAST_BTS_MID_{LB,UB}` | deg / deg / (0,1) | `[-20,70]`, `[-40,30]`, `[0.1,0.9]` (`BASELINE_CH5`: 0.97) | Bounds of the open-loop tangent-law constants under `pso_coast`: pitch (α+γ, from the local horizontal) at first Stage-2 ignition and at the planned final cutoff, and bilinear's mid-span fraction of the change in tan θ (0.5 = linear). | `linear_tangent` appends `θ0, θf` (6 vars), `bilinear_tangent` appends `θ0, θf, η` (7 vars). The law runs in continuous time across the coast (not re-epoched, unlike `exp_shooting`). Measured basis in `Guidance/linear_tangent_steering.py`. |
| `CPR_HORIZONTAL_CLAMP` | `True`/`False` | `False` | Hold CPR's pitch command at the local horizontal once the ramp reaches it. | Every architecture and both stages (`Guidance/cpr_guidance.cpr_alpha`, passed by `pso_coast_solver`, `rocket_ascent` and `stage1_law`). `False` since 2026-12-10 (user): one pitch rate for the whole burn, below the horizontal if the rate and burn length take it there. `True` is the law every CPR archive flown before that date used (Chapter 5 batch b0b3e66, Chapter 6 matrix); `BASELINE_CH5` pins `False`. |
| `CPR_THETA_DOT_MODE` (L150) | `tgo`, `manual` | `manual` | How CPR's constant pitch rate is set. | cpr + **`apogee_check` only**; `manual` activates `CPR_THETA_DOT`. Under `pso_coast` the rate is the PSO var `PSO_COAST_CPR_THETA_DOT_*`. |
| `CPR_THETA_DOT` (L154) | float deg/s (rec. 0.1–0.5) | `0.4` | Manual CPR pitch rate (duration = 90°/rate). | cpr + `apogee_check` + `manual` only. |
| `PEG_MAJOR_LOOP_RATE` (L159) | float s | `2.0` | PEG major-loop recompute period (peg: A,B,T; peg_new: v_go, t_go, λ'_r). | peg, peg_new. |
| `PEG_CONVERGENCE_MODE` (L161) | `damped`, `fixed_iter` | `damped` | PEG Guide+Estimate convergence method. | peg only; `damped` activates damping/tol. |
| `PEG_CONVERGENCE_DAMPING` (L167) | float ∈ (0,1] | `0.5` | Damping factor. | peg + `damped` only. |
| `PEG_CONVERGENCE_TOL` (L169) | float s | `0.5` | Convergence tolerance. | peg + `damped` only. |
| `PEG_CONVERGENCE_MAX_ITER` (L170) | int | `30` | Iteration cap (exact count for `fixed_iter`). | peg only. |

### 2.2 Kick maneuver / initial pitch-over

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `KICK_PROFILE_MODE` (L20) | `triangular`, `instantaneous` | `triangular` | Kick shape: ramped alpha-kick vs. discontinuous gamma jump. | honored **only under `apogee_check`**; **silently ignored** by all PSO solvers (always instantaneous, `rocket_ascent.py:2514`); switches kick-angle convention (alpha vs. gamma_p). |
| `GRAVITY_TURN_KICK` | `instantaneous`, `pitch_hold` | `instantaneous` | How a gravity turn opens. `instantaneous`: the γ jump to γ_p at `TIME_TO_START_KICK`. `pitch_hold` (2026-12-10, user): the thrust is held at the pitch θ_k = γ_p, α = min(θ_k − γ, 0), until the velocity has turned onto it (~4 s at Stage 1), then α = 0 (`gravity_turn.pitch_hold_alpha`, stateless, no event; off at circular speed). γ_p keeps its meaning (γ at the end of the pitch-over) but the same flight needs a lower value held than jumped (1.5135 held = 1.5447 jumped). Stage 1 only; a second pitch-over at Stage-2 ignition is `GT_STAGE2_PITCH_HOLD`. | Stage 1 via `ra._run_stage1a_with_kick` (every architecture's `_fly_stage1`), not when a steering hook is installed (steered / segmented Stage 1). **Raises** under the segmented mode and under legacy `run()` with `cpr`. `BASELINE_CH5` sets `pitch_hold`; every archive before 2026-12-10 flew the jump. The test run `Output/chapter5_kick_test/` (2026-12-10) flew `pitch_hold` when it still carried the Stage-2 hold: its x has δ2, and a replay under today's code is refused. |
| `GT_STAGE2_PITCH_HOLD` | bool | `False` | 2026-12-11 (user): a gravity-turn **second stage** under `pso_coast` or `direct` opens with a pitch-and-hold at γ_ign + δ2; δ2 is appended to x (bounds `GT_STAGE2_KICK_BOUNDS_DEG`), never after a coast (`restart_for_new_burn` clears it). Chapter 5's D3 only; A and B fly one pitch-over. At ~1 g and 3.2 km/s the velocity turns onto the held pitch with a time constant v/a_T of 185–330 s, longer than the burn, so any δ2 that matters is never released: the stage flies a constant pitch. | **Raises** without `GRAVITY_TURN_KICK="pitch_hold"`, for a non-bool, under legacy `run()` with `gravity_turn`, and under `direct` without `DIRECT_OPEN_LOOP_CONSTANTS=True` (a grid cannot carry δ2). A δ2 handed to any other law, or a gravity turn without δ2 while on, raises. |
| `GT_STAGE2_KICK_BOUNDS_DEG` | [lb, ub] deg | `[-45.0, 0.0]` | Box of δ2 = Stage-2 hold pitch − γ at ignition. | Only under `GT_STAGE2_PITCH_HOLD`. Measured on B_gravity_turn's flight (2026-12-11), the level insertion at circular speed: δ2 = 0 → 199.8 km, −10° → 205 km, −20° → 227 km, −30.55° → **280.0 km (17 937 kg)**, −40° → 343 km. Was [−10, 0] until 2026-12-11. |
| `TIME_TO_START_KICK` (L8) | float s | `7.5` | When the kick begins after liftoff. | all kick paths. |
| `DURATION_INITIAL_KICK` (L9) | float s | `45.` | Triangular ramp duration. | `KICK_PROFILE_MODE="triangular"` only. |
| `ALPHA_LOWEST` / `ALPHA_HIGHEST` (L210–211) | float rad | `-deg2rad(5.5)` / `-deg2rad(2.5)` | Kick-angle search bounds (triangular convention). | brute-force search + triangular only; **not** linked to the `[1.50,1.57]` gamma_p PSO bounds. |
| `MAX_ACCEPTED_BURN_TIME` (L212) | float s | `100.` | Max accepted delta-v burn time during search. | apogee_check/brute-force search. |
| `APOGEE_MATCH_TOL_FRAC` (L216) | float (fraction of r_target) | `0.0002` | Apogee-match acceptance tolerance. | `apogee_check` only. |
| `APOGEE_CHECK_COAST_FRAME` | `inertial`, `rotating` | `rotating` (since 2026-10-03) | Physics of the coast from SECO to apogee. `inertial`, the path as it was: the SECO state is converted with the full ω·r·cos φ and coasted without pseudo-forces, then circularised to √(μ/r). `rotating`: the coast is flown on `pso_coast_solver`'s coast ODE (rotating frame, pseudo-forces), SECO is the apogee event itself, converted with the exact planar transform (2026-10-28; before, root-found on the coast), so that coast's apoapsis is the target, and the burn there goes to `v_circular_rotating` (the other cases' target, possibly a retro-burn, cost \|Δv\|). | `apogee_check` only; the results matrix flies `rotating` (§4). `run()` reports the frame of its final state in `ra.FINAL_STATE_INERTIAL` and, under `rotating`, the insertion state in `ra.STATE_INSERTION`. |
| `APOGEE_CHECK_BRENT_REFINE` / `APOGEE_CHECK_BRENT_XATOL` | bool / rad | `False` / `1e-7` | `True`: after the 1000-point γ_p grid, Brent's bounded method between the best point and its two neighbours (`direct_pso_solver._grid_then_brent`), kept only if better; `solver.LAST_N_EVALUATIONS` (archived as `n_evaluations`) counts both. `False` is the plain `scipy.optimize.brute` grid, bit-identical. Measured on gt_apogee (2026-10-28, at `1f3d7ad`): +3.2 kg (22 315.9 → 22 319.1 kg), 16 more ascents, +1.4 s. The optimum sits on the feasibility edge (the next kick shallower returns the apogee-match sentinel), so Brent in effect bisects that edge rather than refining a smooth minimum. | `apogee_check`, either kick profile. The results matrix flies `True` (`BASELINE`, 2026-10-28), and `gt_direct` flies `DIRECT_OPTIMIZER = "grid_brent"` (nested: γ_p outside, burn length inside): it reaches the 250×1000 swarm's point (J 42.07327 against 42.07300) with 26 067 trajectories against 250 000, 735 s against 15 348 s. |
| `RUN_FAST` (L220) | `True`/`False` | `False` | Skip kick optimisation, use `OPTIMAL_KICK_ANGLES`. | `apogee_check` only; **silently ignored** under PSO paths; needs an entry in `OPTIMAL_KICK_ANGLES`. |
| `OPTIMAL_KICK_ANGLES` (L224) | dict {mode: rad} | per-mode (e.g. gravity_turn −3°, apollo −4.5°) | Pre-computed kick angles for fast mode. | `RUN_FAST=True`; **no entry for `cpr`/`indirect_pmp`** → falls back to `INITIAL_KICK_ANGLE`. |
| `INITIAL_KICK_ANGLE` (L237) | float rad | `-deg2rad(3.0)` | Manual single-run kick angle / fast-mode fallback. | single-run + `RUN_FAST` fallback. |

### 2.3 Coast / burn-arc structure

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `COAST_METHOD` (L329) | `apogee_check`, `pso_coast`, `direct`, `reference_track` | `direct` | Top-level dispatcher for Stage-2 insertion structure. `direct` is always PSO (2-var, needs PyGMO). `reference_track` (2026-09-23) runs **no optimiser**: the reference cache (`PMP_REFERENCE_CACHE`) supplies γ_p, the state where the reference's first Stage-2 burn ends (arc-1 target) and the coast duration. `peg_new` ends both burns on its own t_go; `apollo` (a fixed-time law) ends arc 1 at the reference's arc-1 cutoff instant and arc 3 on its own t_go (`TGO_ESTIMATOR`), with its coefficients refreshed outside the ODE (`GuidanceState.apollo_external`). Both freeze at `APOLLO_FREEZE_THRESHOLD`. | **silently ignored** when `GUIDANCE_MODE="indirect_pmp"`; selects solver; gates `DIRECT_*`, `RUN_FAST`, `KICK_PROFILE_MODE` relevance; `pso_coast` adds extra PSO vars for `cpr`/`exp_shooting`/`linear_tangent`/`bilinear_tangent`; `direct` reaches orbit **only** for `apollo`/`peg`/`peg_new` (others → suborbital — solver warns); `reference_track` **raises** for any law but `peg_new` and `apollo`, and raises if Stage 1 does not reproduce the reference's ignition state (tolerance `reference_track_solver.STAGE1_TOL`). Every `PSO_*` budget is inert under it; `PMP_REFERENCE_*` is live (a missing or stale cache is built like the segmented one). |
| `REFERENCE_TRACK_COAST_MODE` | `"duration"`, `"target_altitude"` | `"duration"` | How `reference_track` ends its coast (2026-10-07). `"duration"`: the reference's Δt_c, from wherever arc 1 ended. `"target_altitude"`: where the flight first climbs through `TARGET_ORBITAL_ALTITUDE`, or at its apoapsis if that is lower; Δt_c is then only a horizon (2·Δt_c, raises if neither occurs). `reference_track_solver.coast_to_target_altitude`. | Only under `COAST_METHOD="reference_track"`. **Both matrix reference-track cases fly `"target_altitude"`** (case overrides); hand-flown runs keep `"duration"`. Why: on the 750×1500 2 000 s reference (coast 1 823 s from 135 km) peg_new's arc-1 miss of +0.06° puts the apoapsis at 506.2 km; a fixed-length coast then ignites arc 3 above the target, and peg_new burned 24.3 s instead of 4.0 s (17 035.5 kg). Ending the coast at the flown apoapsis does not help (16 956.1 kg). Climbing through 500 km: 4.6 s, 22 425.7 kg, 504.1 × 495.7 km. apollo's apoapsis (497.8 km) is below the target, so its coast ends there; it still ends 133 m/s short, because its final burn (t_go 3.37 s, frozen at ignition) saturates the vertical channel (α ±90°) to climb 2.3 km. Invalid value **raises**. |
| `DIRECT_INSERTION_VELOCITY_TOL_MS` (L337) | float m/s | `10.0` | "Clean insertion" velocity tolerance. | `COAST_METHOD="direct"` only (else unused). |
| `DIRECT_INSERTION_FPA_TOL_DEG` (L338) | float deg | `0.5` | "Clean insertion" FPA tolerance; also the FPA gate of the orbit trim. | Clean-insertion verdict: `COAST_METHOD="direct"` only. Orbit trim: every architecture (see below). |
| `DIRECT_INSERTION_ALTITUDE_TOL_KM` (L339) | float km | `5.0` | "Clean insertion" altitude tolerance; also the altitude gate of the orbit trim. | Clean-insertion verdict: `COAST_METHOD="direct"` only. Orbit trim: every architecture. **Orbit trim (2026-10-30, report only):** when the insertion altitude and inertial FPA are inside these two tolerances, `Auxiliary/orbit_trim.apsidal_trim` prices the two impulsive apsidal burns that turn the osculating orbit into the target circle: at the first apsis reached (apoapsis if climbing, periapsis if descending) move the opposite apsis to the target, then circularise there. Δv, propellant (rocket equation, `ISP_2`) and burn time (`F_THRUST_2`) per burn, plus the coasts. Written as `trim_*` columns by `run_record.collect_row` (so the archive and `results_matrix.csv` carry it) and printed by `main.py` as the ORBIT TRIM block. The velocity error does not gate it: peg_direct's 492.8 × 507.0 km orbit has a 0.09 m/s speed error and a 0.06° FPA (trim: +1.99 / −1.94 m/s, 23.0 kg, 0.08 s). |

### 2.4 Atmosphere-exit / guidance-start trigger

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `ATMOSPHERE_EXIT_METHOD` (L199) | `altitude`, `dynamic_pressure`, `aerothermal_flux` | `dynamic_pressure` | Criterion to detect atmosphere exit / guidance start. | Gates activation time for 5 of 7 guidance modes (not cpr/exp_shooting). Selects which one threshold below applies. |
| `ALT_NO_ATMOSPHERE` (L200) | float m | `65e3` | Altitude threshold. | Used by the `altitude` exit method **and** by `FAIRING_JETTISON_MODE="altitude"`, which is the default — so this value now affects every atmospheric run, not only the `altitude` method. |
| `FAIRING_JETTISON_MODE` | `altitude`, `atmosphere_exit` | `altitude` | When the 1900 kg fairing (`M_FAIRING`) is dropped. | `altitude` drops it crossing `ALT_NO_ATMOSPHERE` (65 km) — a planned event, identical for every architecture and every PSO particle. `atmosphere_exit` follows `ATMOSPHERE_EXIT_METHOD` instead (the old behaviour). Ignored when `INCLUDE_DRAG=False`, which launches without a fairing at all. |
| `DYNAMIC_PRESSURE_THRESHOLD` (L202) | float Pa | `1000.0` | Dynamic-pressure threshold. | `dynamic_pressure` method only. |
| `AEROTHERMAL_FLUX_THRESHOLD` (L205) | float W/m² | `1135.0` | Aerothermal-flux threshold. | `aerothermal_flux` method only. |

### 2.5 Stage-1 engine performance

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `ISP_1_MODE` | `sea_level`, `vacuum`, `average`, `linear`, `pressure` | `sea_level` | Which Isp Stage 1 uses. | `linear` activates `ISP_1_LINEAR_UPDATE_RATE`; reads `ISP_1_SL`/`ISP_1_VAC` from `rocket_specs.py`. `pressure` needs an altitude — see the note below. |
| `ISP_1_LINEAR_UPDATE_RATE` | float s | `5.0` | Isp ramp step interval. | `ISP_1_MODE="linear"` only. |
| `THRUST_1_MODE` | `sea_level`, `vacuum`, `average`, `linear`, `pressure` | `sea_level` | Which thrust Stage 1 uses. | `linear` activates `THRUST_1_LINEAR_UPDATE_RATE`; reads `F_THRUST_1_SL`/`_VAC`. `pressure` also reads the derived `rocket_specs.A_E`. |
| `THRUST_1_LINEAR_UPDATE_RATE` | float s | `5.0` | Thrust ramp step interval. | `THRUST_1_MODE="linear"` only. |
| `THRUST_2_MODE` | `vacuum`, `pressure` | `vacuum` | Which thrust Stage 2 uses. `pressure`: F = F_THRUST_2 − p_a(h)·A_E_2 with the mass flow held at its vacuum value, so Isp falls by the same factor and burn durations are unchanged (`rocket_ascent.stage2_thrust_isp`, read by all three Stage-2 kernels: legacy, `pso_coast_solver._stage2_ode_guidance`, `indirect_pso_solver._stage2_state_rates`). | Reads `rocket_specs.A_E_2`, an **assumed, uncited** 3.3 m exit diameter. Off by default (byte-identical). Collapses to `vacuum` when `INCLUDE_DRAG=False`. Negligible at a nominal ignition; matters only on an arc that dips back into the atmosphere. The archived thrust record still holds the vacuum rating on PSO Stage-2 arcs. Keys the PMP reference cache when not `vacuum`. (2026-10-25) |

**The `pressure` modes (added 2026-08-18).** Altitude-based rather than time-based:

- `F(h) = F_THRUST_1_VAC - p_a(h)*A_E`, with `A_E = (F_THRUST_1_VAC - F_THRUST_1_SL)/P_0`
  derived in `rocket_specs.py`. Reproduces both published thrust figures exactly, at `h=0`
  and at altitude, and needs no new vehicle data.
- `Isp(h) = ISP_1_VAC - p_a(h)/P_0 * (ISP_1_VAC - ISP_1_SL)`, the twin of the above.
- `p_a` is `atmosphere.ambient_pressure`, the exponential model sharing the density scale
  height; `constants.P_0 = 101325`.

**Set the two together.** Scaling thrust with altitude while holding Isp at its sea-level
value raises the implied mass flow `F/(Isp*g0)` about 8 % above the physical one and burns
Stage 1 too fast. Neither mode holds ramp state, so unlike `linear` they need no
per-trajectory reset.

**They are what makes the pressure loss real.** `Auxiliary/losses.py` reports
`Δv_pressure` only under `THRUST_1_MODE="pressure"` (`pressure_applicable` False otherwise):
under a constant-thrust mode the flown thrust does not depend on ambient pressure, so a
deficit computed against it would describe a vehicle that was not simulated.

**Altitude is threaded, not defaulted.** `thrust_Isp(t, alt)` carries it from
`rocket_dynamics`, and both getters **raise** when `pressure` is selected without one rather
than falling back to sea level — a silent fallback would fly the wrong thrust for the whole
atmospheric arc.

### 2.6 Aerodynamics / physics

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `INCLUDE_DRAG` (L51) | `True`/`False` | `True` | Include aerodynamic drag (F_D = q·C_D·A) in the EOM. **Master no-atmosphere switch.** | `False` ⇒ no-atmosphere mode: lift also forced off, fairing **not carried** (launched without it, `M_FAIRING` dropped from launch mass), atmosphere exit forced to the **altitude** method. No guidance depends on atmosphere exit, so nothing else changes. |
| `INCLUDE_LIFT` (L55) | `True`/`False` | `True` | Include the lift of the drag polar (F_L = q·C_L_ALPHA·α·A) and its induced drag. | False leaves C_D = C_D0. Only effective while `INCLUDE_DRAG=True`. Keys the PMP reference cache, with the polar constants (2026-11-30). |
| `STAGE2_DRAG` | `True`/`False` | `False` | Lift and drag of the polar (`ra.stage2_aero`, at the flown α; zero lift on coasts) on every Stage-2 arc of the population architectures, coasts included: `pso_coast`, `direct`, segmented, `reference_track` (all via `_stage2_ode_guidance`) and the PMP's state equations, whose costates stay as published (drag partials omitted, like the pseudo-forces'); H = λ·f includes it. Without it those arcs are aerodynamically vacuum, so a long coast can dip into the atmosphere for free (gt_baseline refined at a 5000 s bound: coast 3472 s, low point 36 km). | Only effective while `INCLUDE_DRAG=True`. The legacy `apogee_check` path always carries drag. Refused under `INDIRECT_PMP_STAGE2_FRAME="inertial"` (velocity not ground-relative). Keys the PMP reference cache when on; archives without the key count as `False`. (2026-10-25) |

### 2.7 Earth rotation / azimuth

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `ENABLE_EARTH_ROTATION` (L29) | `True`/`False` | `True` | Include Earth-rotation effects in azimuth/ECI. | Master gate for the entire pseudo-force/azimuth family below; changes reported frame and state-vector length. |
| `LAUNCH_LATITUDE` (L30) | float deg | `28.5` | Launch site latitude, held for the whole ascent (`EARTH_ROTATION_MODEL`). | Sets the rotation credit ω·r·cos φ₀ everywhere (target, conversion, budget gain, pseudo-forces) and feeds the azimuth formula `sin(β)=cos(i)/cos(φ)`. |
| `LAUNCH_LONGITUDE` (L31) | float deg | `-80.5` | Launch site longitude (reserved; not yet used). | none currently. |
| `EARTH_ROTATION_MODEL` | `"launch_site"` only | `"launch_site"` | **A label, not a switch** (2026-10-05). The latitude is held at launch and the rotation credited as the launch-site speed ω·r·cos φ₀, never resolved on the azimuth, in the target, the conversion, the budget gain and the pseudo-forces (`earth_rotation.planar_pseudoforce_rates`). | Any other value **raises** (`ra._check_earth_rotation_model`). Recorded in every manifest; part of the PMP reference cache key and of `segment_reference._ARCHIVE_MUST_MATCH`, so pre-change caches and archives are refused; `results_figures` refuses to draw rotation-on rows of two models together (`_data.check_one_rotation_model`). |
| `TARGET_ORBIT_INCLINATION` (L32) | float deg | `51.6` | Desired orbit inclination. | azimuth derivation + `AZIMUTH_INCLINATION_MODE`. |
| `INCLUDE_PSEUDO_FORCES` (L61) | `True`/`False` | `True` | Coriolis/centrifugal in rotating-frame EOM. | **requires** `ENABLE_EARTH_ROTATION`; required by the counter-force flag below. Under `indirect_pmp` it governs both stages by default (`INDIRECT_PMP_STAGE1_PSEUDO_FORCES` for Stage 1, `INDIRECT_PMP_STAGE2_FRAME="rotating_pseudo_forces"` for Stage 2, since 2026-09-16); the `"inertial"` form has no such term in Stage 2 — see the all-or-nothing rule below. |
| `COMPUTE_CROSS_HEADING_COUNTER_FORCE` (L68) | `True`/`False` | `False` | Cross-heading actuator counter-force: the lateral pseudo-force the planar model has no degree of freedom for (assumed actuator-counteracted), evaluated on the launch azimuth since 2026-10-08 (the flown in-plane terms are due east), so **no trajectory effect**; computes/stores/plots the per-step force `m·|a_cross|` [N]. | **requires** `ENABLE_EARTH_ROTATION` **and** `INCLUDE_PSEUDO_FORCES`. Single flag for the whole feature (former `INCLUDE_CROSS_HEADING_PSEUDO_FORCE` merged in; `TRACK_HEADING_STATE` removed). Recomputed on the output grid by `ra.pseudo_force_channels_on_grid`. Under `indirect_pmp` the channels are evaluated along the whole ground-relative trajectory: under the default Stage-2 form they were applied in both stages like every other architecture; under the `"inertial"` form they are *evaluated but not applied* in Stage 2 and the three plot titles say so; all zeros with `INDIRECT_PMP_STAGE1_PSEUDO_FORCES=False`. |
| `AZIMUTH_INCLINATION_MODE` (L55) | `formula_compare`, `formula_back_compare`, `iterative` | `formula_compare` | How launch azimuth is derived/analyzed. Since 2026-10-05 the azimuth enters no equation of motion, so every mode moves only the achieved-inclination diagnostic of the legacy path. | `iterative` **force-overwritten** to `formula_compare` under `pso_coast` (`main.py:424`); only exercised in the legacy path otherwise. |
| `AZIMUTH_ITER_STEP_DEG` (L56) | float deg | `0.1` | Azimuth sweep step. | `iterative` only. |
| `AZIMUTH_ITER_RANGE_DEG` (L57) | float deg | `10.0` | Azimuth sweep half-width. | `iterative` only. |
| `AZIMUTH_ITER_TOL_DEG` (L58) | float deg | `0.05` | Inclination tolerance for the sweep. | `iterative` only. |

### 2.8 Target orbit / mission

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `TARGET_ORBITAL_ALTITUDE` (L26) | float m | `500e3` | Desired circular orbit altitude. | Sets r_target used by every guidance law, the `direct` MECO trigger, and apogee_check acceptance. |

### 2.9 Optimizer — `indirect_pmp` PSO (only when `GUIDANCE_MODE="indirect_pmp"`)

> Requires PyGMO — `indirect_pso_solver.py:687` raises `ImportError` if absent (no scipy fallback).

| Variable | Allowed values | Default | Controls |
|---|---|---|---|
| `PSO_N_PARTICLES` (L261) | int | `250` | Swarm size. |
| `PSO_MAX_GENERATIONS` (L262) | int | `1000` | Max generations. 500 until 2026-09-16; below ~250×1000 the swarm does not reach orbit. |
| `PSO_C1` (L263) | float | `2.05` | Cognitive parameter. |
| `PSO_C2` (L264) | float | `2.05` | Social parameter. |
| `PSO_OMEGA` (L265) | float | `0.7298` | Inertia weight. |
| `PSO_VMAX` (L266) | float | `0.5` | Max normalized particle velocity. |
| `PSO_SEED` (L267) | int | `42` | RNG seed. |
| `PSO_LB` / `PSO_UB` (L271–272) | list[7] floats | `[-1,-1,-1,0,0,0,1.50]` / `[1,1,1,3500,100,100,1.57]` | Bounds for `[λ0_r, λ0_v, λ0_γ, Δt_c, Δt_r%, coast_start%, γ_p]`. The PMP coast bound is 3500 s since 2026-10-06 (the refined references coast 1.7–2.4 ks); `pmp_vacuum` overrides it to 2500 s in its case, because without drag its family runs on to a coast grazing the surface. The law swarms keep 2000 s in `PSO_COAST_UB` / `PSO_MG_UB`. Part of the PMP reference cache key. |
| `PENALTY_W_J` (L286) | float | `1.0` | Burn-time term weight. |
| `PENALTY_W_ALTITUDE` (L287) | float | `100.0` | Altitude-error penalty. |
| `PENALTY_W_VELOCITY` (L288) | float | `100.0` | Velocity-error penalty. |
| `PENALTY_W_FPA` (L289) | float | `10.0` | FPA-error penalty. |
| `PENALTY_W_TRANSVERS` (L290) | float | `10.0` | Transversality penalty weight; which condition is penalised is `INDIRECT_PMP_TRANSVERSALITY` (needs ‖λ₀‖=1). |
| `GAMMA_REF_DEG` (L291) | float deg | `1.0` | FPA non-dimensionalization reference. |
| `INDIRECT_PMP_STAGE2_FRAME` | `"rotating_pseudo_forces"`, `"inertial"`, `"rotating"` | `"rotating_pseudo_forces"` | Frame and force model the Stage-2 PMP arc is propagated and scored in. `"rotating_pseudo_forces"` (default since 2026-09-16, decision 7d): the ground-relative state is propagated in the rotating frame **with the same Coriolis/centrifugal terms every other architecture carries** (`indirect_pso_solver._stage2_pseudo_rates` makes the very call `pso_coast_solver._stage2_ode_guidance` makes; a 600 s ballistic arc agrees to 2e-9 m) against the laws' own target √(μ/r)−v_rot; the costate equations stay as published and omit the partials of those terms — at most 0.3 % of the retained partials component-wise, 2.4e-5 of the costate-rate vector in norm, ∂H/∂s identically zero with the latitude held (2026-10-05), all pinned in `tests/test_pmp_stage1_pseudo_forces.py`; the control law is exact (α is not in the terms) and every H the transversality penalty reads is evaluated with the flown rates. With the terms present the target is level flight at any site and azimuth since `EARTH_ROTATION_MODEL = "launch_site"` (2026-10-05; before, at the baseline site it turned down at −0.13°/min) (`tests/test_pmp_frame.py`). `"inertial"` (2026-09-13 → 2026-09-16): the hand-off converted at separation (exact planar transform, credit ω·r·cos(`LAUNCH_LATITUDE`) along-track, `earth_rotation.rotating_to_inertial_planar`), target √(μ/r), converted back for every consumer — `pallone2016` to the letter. Since 2026-10-05 the exact counterpart of the default at any site (both credit ω·r·cos φ₀ along-track); until then it was not, the terms crediting the azimuth-projected part along a drifting latitude (125 km / 296 m/s apart after 1883 s, ≈ 944 kg). `"rotating"` (until 2026-09-13): rotation-free equations against √(μ/r)−v_rot, in which that target is the apoapsis of an ellipse with periapsis ≈ −890 km (turns down at −0.45°/min; a refinement deleted the circularisation burn to reach it); kept only to reproduce archived rows. In every form `state_final` and the dense output of `run_indirect_full` are **ground-relative**, so the archive, figures and segmented waypoints read them unchanged; the flown state is `state_final_propagated` and the result's `stage2_frame` names the form. **Inert** when `ENABLE_EARTH_ROTATION=False`; **raises** on any other value. Part of the PMP reference cache key (the value itself, so the default change re-keyed the cache without a schema bump). |
| `INDIRECT_PMP_STAGE1_PSEUDO_FORCES` | `True`/`False` | `True` | Whether the PMP's Stage 1 (`run_stage1`'s gravity turn, flown before any costate exists) carries the rotating-frame pseudo-forces like every other architecture. `False` = the whole-ascent exemption flown until 2026-09-16, which handed Stage 2 a state 9.1 km lower, 44 m/s faster and 4.5° shallower than the identical Stage 1 of every other case; kept to reproduce archived rows. **Raises** with `INDIRECT_PMP_STAGE2_FRAME="rotating"` when `True` and with `"rotating_pseudo_forces"` when `False` (two force models in one ascent either way). **Inert** with `ENABLE_EARTH_ROTATION` or `INCLUDE_PSEUDO_FORCES` off. Part of the PMP reference cache key (schema v4). |
| `INDIRECT_PMP_TRANSVERSALITY` | `"duration_stationarity"`, `"pontani_eq38"` | `"duration_stationarity"` | Transversality condition the swarm penalises (`indirect_pso_solver.transversality_residual`). `"duration_stationarity"`: stationarity of the burn time in the solver's own decision variables (burn D1, coast Dc, burn D3), written with the reduced Hamiltonian — `H_coast_end = 0` (one-sided when the coast is at a bound), `H_burn1_end = H_last_burn_start` (engine on), hinge on `H_burn_end < 0`; no mass costate needed, finite-difference verified and satisfiable (`dev-notes/pmp_duration_conditions.py`). `"pontani_eq38"`: the form flown until 2026-09-13, `\|H_burn_end + H_coast_end − H_burn_start\|`, with H at Stage-2 ignition — cannot be satisfied with the orbit constraints; kept to reproduce archived rows bit-identically. **Raises** on any other value. Part of the PMP reference cache key. |

**Full-ascent PMP (REVERTED).** An opt-in full-ascent extension (`INDIRECT_PMP_FULL_ASCENT` + drag-aware adjoints, angle-of-attack clamp, mass costate, full-ascent γ_p bounds) was explored and then **reverted** (commit `d20ac94`): its Stage-1 arc never reproduced the validated `run_stage1` gravity turn (α=0 reached MECO γ ~15–19° too steep and lofted). `indirect_pmp` is therefore **Stage-2-only** — the costates are born at Stage-2 ignition and Stage 1 is the fixed gravity turn. None of the `INDIRECT_PMP_FULL_ASCENT*` knobs exist in the code any more. An `indirect_pmp` `GUIDANCE_SEGMENTS` law (§1b) replays the stored optimal α from the Stage-2-only reference (whose atmospheric portion is the gravity turn); the npz cache stores `alpha_full`.

#### 2.9a First-stage law of `indirect_pmp` (2026-12-03)

| Setting | Values | Default | Effect |
|---|---|---|---|
| `STAGE1_LAW` | `gravity_turn`, `cpr`, `linear_tangent`, `bilinear_tangent`, `exp_shooting` | `gravity_turn` | Steers Stage 1 from the kick to MECO; its constants c1 are appended to x after γ_p (7 to 10 variables). Any other architecture **raises** on a value other than the default. Not combinable with a reference cache. |
| `STAGE1_STEERED_KICK` | `True`/`False` | `True` | Whether a steered first stage (`STAGE1_LAW` ≠ gravity_turn) flies the kick. `False` (2026-12-10, user): no kick, the vehicle rises vertically to `TIME_TO_START_KICK` and the law steers from its own command; γ_p is pinned to π/2 in the search (`stage1_law.pso_bounds`, lb = ub; the polish keeps pinned variables fixed and `_on_bound` never reports them), and `cpr` takes its initial pitch as a constant: c1 = [θ_0, θ̇] (bounds `STAGE1_CPR_THETA_0_BOUNDS_DEG`, default [45, 89]°). Indirect architecture only (Case C). `BASELINE_CH5` sets `False`; the b0b3e66 batch flew `True`, so its steered C rows sat on the γ_p bound (thesis flag T101). |
| `STAGE1_*_BOUNDS*` | pairs | see config | Bounds of c1. Not the second stage's. |

`Simulation/stage1_law.py` flies it through `ra._SEGMENTED_ALPHA_HOOK`. The tangent span ends at the MECO of the nominal gravity turn. A particle whose costates overflow now costs `CRASH_PENALTY` instead of ending the swarm (every law).

The Chapter 5 run set: `run_results_matrix.py --suite chapter5` (26 flights, `BASELINE_CH5`); plan and launcher in `dev-notes/chapter5-runs/`. Four re-flown cases carry their own limits since 2026-12-13 (`build_chapter5`): A_gravity_turn's coast 2500–4000 s, A_exp_shooting's coast 1000–4000 s, B_exp_shooting's `b` ≤ 0.10 /s with |`a`| ≤ 1e-10 rad, D2's kick up to 1.50 rad.

### 2.10 Optimizer — `direct` PSO (only when `COAST_METHOD="direct"`)

> Requires PyGMO — `direct_pso_solver.py:295` raises `ImportError` if absent — **unless
> `DIRECT_OPTIMIZER="grid_brent"`**, which needs SciPy alone.

**Optimiser and burn cutoff (2026-09-19).** Both default to the behaviour every archived direct row
was flown with; `tests/test_direct_grid.py` re-flies the two results-matrix champions on the default
path and reproduces their archived J to the last digit.

| Variable | Values | Default | Notes |
|---|---|---|---|
| `DIRECT_OPTIMIZER` | `"pso"`, `"grid_brent"` | `"pso"` | What searches the (unchanged) objective below. `"grid_brent"`: an exhaustive grid over γ_p, then Brent's bounded minimisation (`scipy.optimize.minimize_scalar`, `brent1973algorithms`) on the bracket around the best grid point. Where the burn time is still a variable it is found **per γ_p** by the same grid + Brent (nested, cached), so the method is 1-D throughout — Chapter 3's "grid where the design space is one-dimensional". Deterministic: `PSO_DIRECT_SEED` and the swarm budget are **inert**. The row's `n_evaluations` is the number of trajectories actually flown, and the `.npz` carries the searched landscape (`direct_grid_gamma_p`, `direct_grid_J`, for the nested search `direct_grid_t_burn_pct`, and `direct_grid_*_on_bound`). **Raises** on any other value. |
| `DIRECT_LAW_TERMINATED_CUTOFF` | bool | `False` | `True` + `GUIDANCE_MODE="peg_new"`: **peg_new ends the burn at its own t_go** and `t_burn_pct` leaves the decision vector (`x = [γ_p]`, under either optimiser). The solver runs the major loop at guidance-cycle boundaries (`PEG_MAJOR_LOOP_RATE`) on accepted states — `GuidanceState.peg_new_external` stops the ODE right-hand side from updating it — and flies the last cycle, once t_go ≤ max(`APOLLO_FREEZE_THRESHOLD`, cycle), to exactly t_go with the coefficients frozen; propellant exhaustion still ends the burn. Why: under the default the optimiser and the law both own the cutoff; the swarm learned peg_new's to within 0.2 s, but J is a knife-edge in `t_burn` (×4 at ±5 s). Side effect: 2.4× cheaper per trajectory (0.097 s vs 0.236 s), because the major loop no longer runs at every RHS call. **Inert** for every other law (no cutoff of their own) and **direct only** — the `pso_coast` arcs still end on the swarm's times. |
| `DIRECT_GRID_GAMMA_P_BOUNDS` / `_POINTS` | tuple rad / int | `(1.50, 1.57)` / `500` | The grid optimiser's own γ_p box, so the swarm's `PSO_DIRECT_LB/UB` stay as flown. An optimum on the box edge is printed as a warning and archived as `direct_grid_gamma_p_on_bound`. |
| `DIRECT_GRID_T_BURN_PCT_BOUNDS` / `_POINTS` | tuple % / int | `(50.0, 100.0)` / `21` | Inner search, when the burn time is a variable. 21 rather than fewer because the gravity turn's J(t_burn) has two branches at fixed γ_p (the 190 km / 502 km misses below). |
| `DIRECT_BRENT_XATOL_GAMMA_P` / `_T_BURN_PCT` | float | `1e-7` / `1e-7` | Brent tolerances (rad / % of `T_MAX_2`). |

| Variable | Default | Notes |
|---|---|---|
| `PSO_DIRECT_N_PARTICLES` (L351) | `50` | Swarm size. |
| `PSO_DIRECT_MAX_GENERATIONS` (L352) | `100` | Max generations. |
| `PSO_DIRECT_C1`/`C2`/`OMEGA`/`VMAX`/`SEED` (L353–357) | `2.05`/`2.05`/`0.7298`/`0.5`/`42` | Standard PSO hyperparameters. |
| `PSO_DIRECT_LB` / `PSO_DIRECT_UB` | `[1.50, 50.0]` / `[1.57, 100.0]` | Bounds for `[γ_p (rad), t_burn% of T_MAX_2]`. |
| `PSO_DIRECT_W_J`/`W_ALTITUDE`/`W_VELOCITY`/`W_FPA` | `1.0`/`100.0`/`100.0`/**`3.0`** | Objective penalty weights (4-term, no transversality). Summed into ONE scalar — `get_nobj()` is 1 and there are no PyGMO constraints — so the terms **trade**: 1 objective unit = 5 km of altitude = 71.7 m/s = 0.1° of FPA = the whole maximum Stage-2 burn. Equivalently the objective declares **50 km ≡ 1°**. |
| `PSO_DIRECT_GAMMA_REF_DEG` | `1.0` | FPA non-dimensionalization reference [deg]. |

**`W_FPA` is 3.0 here and 10.0 in `pso_coast`, deliberately.** Under a single
continuous burn the terminal altitude and flight-path angle are not
independently reachable. With `gravity_turn` the angle of attack is identically
zero, and the only term through which thrust touches γ̇ is `(F_T/m)·sin α`
(`diff_eom_base`, `rocket_ascent.py:1786`) — so γ is an *uncontrolled state*,
and its attainable floor rises with altitude: **0.33° at 190 km, 13.2° at
502 km**. The floor exists because γ̇ = −(1/v)(g − v²/r)·cos γ changes sign at
local circular velocity: burning longer to gain altitude is the same act that
drives v past circular, after which γ *increases* again.

So this weight does not tune a solution — it chooses **which miss to report**.
Measured on a 651-point grid over the whole decision box: at `10.0` the optimum
is 190 km at 0.37°; at **≤ 4.0** it is 502 km at 13.2°, and that branch is flat
all the way down to `0.0`, so `3.0` sits inside the plateau rather than on its
edge. Neither is an orbit (the 502 km one is a ballistic arc through 2371 km
apoapsis with periapsis 899 km below the surface); the altitude is what
Section 6.2 compares, which is why the setting prefers it. `pso_coast` keeps
`10.0` because a coast arc *does* separate the two — `gt_baseline` flies the same
α ≡ 0 law and inserts at 500.000 km with e = 2×10⁻⁶.

Changing this invalidates the two `direct` cases (`gt_direct`, `peg_direct`) and
nothing else.


**The gamma_p lower bound was 1.54 until 2026-09-01, and it was BINDING.** Six of
the twenty results-matrix cases converged to it exactly — `gt_vacuum`,
`peg_vacuum`, `pmp_vacuum`, `peg_vacuum_norot` (near), `show_bilinear_tangent`
and `gt_apogee` — and the split falls almost exactly on the atmosphere factor.
The mechanism: `INCLUDE_DRAG=False` is the master no-atmosphere switch, so it
also zeroes ambient pressure and Stage 1 flies **vacuum thrust**. Higher T/W
means the vehicle wants to pitch over harder and sooner; the bound refused, it
flew too steep, and the cost surfaced as gravity loss. Measured on `gt_vacuum` at
full budget, 1.54 → 1.50:

| | 1.54 | 1.50 |
|---|---|---|
| gravity loss | 2376 m/s | **1749 m/s** |
| propellant remaining | 17758 kg | **22025 kg** |
| J' | 0.808 | **0.770** |
| converged gamma_p | 1.539945 (at bound) | 1.522032 (0.022 clear) |

It also corrected an ordering that had been backwards: the vacuum case now
finishes cheaper than the atmospheric one, as it must. **All four LB lists and
`Simulation/solver.py` must stay in step** — solver.py's apogee_check brute grid
now reads `PSO_COAST_LB[3]`/`PSO_COAST_UB[3]` rather than its own hardcoded
`(1.54, 1.57)`, which had matched only by coincidence and would have been left
behind by this change. Widening invalidates every archived case, since the search
space is shared.

### 2.11 Optimizer — `pso_coast` PSO (only when `COAST_METHOD="pso_coast"`)

> Requires PyGMO — `pso_coast_solver.py:843` raises `ImportError` if absent.

| Variable | Default | Notes |
|---|---|---|
| `PSO_COAST_N_PARTICLES` (L373) | `100` | Swarm size. |
| `PSO_COAST_MAX_GENERATIONS` (L374) | `250` | Max generations. |
| `PSO_COAST_C1`/`C2`/`OMEGA`/`VMAX`/`SEED` (L375–379) | `2.05`/`2.05`/`0.7298`/`0.5`/`42` | Standard PSO hyperparameters. |
| `PSO_COAST_LB` / `PSO_COAST_UB` | `[0, 0, 0, 1.50]` / `[2000, 100, 100, 1.57]` | Bounds for `[Δt_c, Δt_r%, coast_start%, γ_p]`. On 2026-09-16 the Δt_c bound was raised 1000 → 2000 s (decision 1a) and the Δt_r% floor lowered 50 → 0 % (user decision, same day) to equal the PMP swarm's `PSO_UB[3]` / `PSO_LB[4]`, so all three swarms search the same space; no valid law run had used more than 506 s of coast, so the coast change widens the search space rather than moving a known optimum; a zero burn skips both arcs cleanly and is simply a miss the objective rejects. Every archive flown under the old bounds is stale for the results matrix. |
| `PSO_COAST_W_J`/`W_ALTITUDE`/`W_VELOCITY`/`W_FPA` (L394–397) | `1.0`/`100.0`/`100.0`/`10.0` | Objective penalty weights (4-term, no transversality). |
| `PSO_COAST_GAMMA_REF_DEG` (L398) | `1.0` | FPA non-dimensionalization reference [deg]. |

`COAST_REFINE` (default `False`, 2026-12-03): Nelder-Mead on the swarm's objective from its best point, inside the bounds, at most `COAST_REFINE_MAX_EVALS`; the swarm point is kept unless beaten. Open-loop laws only; **silent no-op** for a closed-loop law.

### 2.11-ter Swarm exit and SLSQP polish (all three swarms, 2026-12-04; one swarm, one polish since 2026-12-06)

`Simulation/hybrid_search.py`, read by `pso_coast`, `direct` (PSO only; grid + Brent untouched) and `indirect_pmp`. Config §11d.

- **The swarm always runs all its `*_MAX_GENERATIONS`.** Removed 2026-12-06 (user: one swarm to its last generation, one SLSQP run that ends on marginal improvement): the stall hand-off `SWARM_STALL_HANDOFF`, the restart rounds `SLSQP_ROUNDS`/`SLSQP_ROUND_KG` and `SLSQP_FTOL`. The harness refuses an override that names one (`_apply`), and `tests/test_hybrid_search.py` checks that none returns.
- **Monitor, always on.** Every swarm is recorded from its fitness call, one row per generation (generation 0 = the initial population): champion J′, its propellant, its orbit miss, and the crash fraction of that generation. It reads the evaluations and changes none, so a swarm is bit-identical to before (`tests/test_hybrid_search.py` pins it). Evolving pygmo's `pso` in chunks is **not** bit-identical to one call, even with `memory=True` (measured 2026-12-04), which is why the record is taken inside the fitness call. Archived as `hybrid_hist_{gen,gbest,prop,dh,dv,dg,feasible,crash_frac}`.
- **Exit flag, always on.** `search_pso_exit` in the archive and the CSV: `FEASIBLE`/`INFEASIBLE` (champion within `FEAS_DH_M` = 1 m, `FEAS_DV_MS` = 0.01 m/s, `FEAS_DG_DEG` = 0.001°), `STALLED`/`STILL_IMPROVING` (a diagnostic: was the champion feasible over the last `SWARM_STALL_WINDOW` = 200 generations with its propellant up by less than `SWARM_STALL_KG` = 1 kg? Neither word since 2026-12-11 when the champion missed the orbit in that window; before, an infeasible swarm always read `STILL_IMPROVING`), `ON_BOUND[i]` (variable i within 0.1 % of its bound). The PMP's indices are those of the polish's variables `[a, b, Δt_c, …, c1]`. `HANDED_OFF_AT_GEN_n` appears only when an archive flown with the removed hand-off is replayed.
- **`SWARM_LOCAL_POLISH`** ∈ {`"none"`, `"slsqp"`} (default `"none"`; `"slsqp"` in the Chapter 5 suite, `BASELINE_CH5`, where `COAST_REFINE`/`DIRECT_REFINE` are off): one SLSQP run from the champion, minimising the burn-time fraction subject to dh = dv = dγ = 0, variables scaled to [0, 1]. The PMP polishes its costate direction as two angles (`indirect_pso_solver.costates_to_angles`).
  - **Gradients: central differences** of step `SLSQP_EPS` = 1e-6, one-sided where the box ends within the step or a probe crashes, a zero column when both probes crash (2026-12-06). Forward differences of that step were 19 % off on C_gravity_turn's first costate angle (central: 0.04 %), and SLSQP crawled 3–4 m short of the orbit for 65 to 245 iterations before it got through. A Jacobian costs 2n flights.
  - **Stop rule** (`stop_rule`), in physical units. SLSQP's own test (mode 0) needs an iteration that changes J by less than ftol, with Σ|c| < ftol. With ftol = `SLSQP_STOP_KG` / M_PROP_2 and each constraint the miss over its tolerance times ftol / `SLSQP_STOP_MISS`, it reads: an iteration gains under 0.01 kg, and |dh|/1 m + |dv|/0.01 m/s + |dγ|/0.001° < 0.1 → `CONVERGED`. Row scaling changes neither the QP step nor the L1 merit.
  - **Stall** (an orbit the run cannot meet): `SLSQP_STALL_ITER` = 10 accepted iterates each changing the propellant by under `SLSQP_STOP_KG`, with the miss down by under `SLSQP_STOP_MISS` over them (or 10 iterations accepting no new point). The callback raises `StopIteration` (scipy status 99) and the last accepted iterate is the result: `STALLED` if feasible, `FAILED (stalled: …; infeasible)` if not. The miss is judged over the window, not per iteration: A_bilinear_tangent's fell 13 % an iteration, under 0.1 per step near 0.5, and a per-iteration test stopped it short of mode 0. `SLSQP_MAX_ITER` = 1000 is only a cap.
  - **Crashes.** A crashed flight scores J = 1 and misses of 10 000 km, 10 km/s and 180° (`CRASH_J`, `CRASH_MISS`), so the line search never prefers one. Before 2026-12-06 its 10 km miss was smaller than SLSQP's own iterates' and the line search accepted crashes.
  - **Kept** whenever feasible and not a longer burn than the swarm point, whatever the ending (since 2026-12-05). `search_local_exit` = `CONVERGED`/`STALLED` (`_ON_BOUND[i]`), `IMPROVED (mode n: …)` (kept, another ending), `BEST_VISITED (…; its last iterate crashed|was infeasible)` (the best feasible ascent SLSQP flew; a feasible last iterate always stands), `NOT_KEPT (…; x kg less propellant than the swarm point)` or `FAILED (…; infeasible)`.
  - **Archived:** `search_local_{exit,mode,iterations,n_evaluations,stop_kg,stop_miss,prop_swarm,prop_polished}`, `hybrid_x_swarm`, `hybrid_x_polished` and every accepted iterate as `hybrid_polish_hist_{iter,n_eval,prop,dh,dv,dg,miss,feasible}` (the swarm point first).
  - `run_results_matrix.py --case X --repolish DIR` skips the swarm and polishes the champion archived in `DIR/X/X.npz` (pso_coast and indirect_pmp).
  - **It replaces `COAST_REFINE`'s and `DIRECT_REFINE`'s Nelder-Mead** (skipped, with a console note). For the PMP it imposes no transversality condition: the kept point is an optimum of the parameterised problem, not a certified extremal (`dev-notes/pmp_swarm_polish.py` is unchanged).
- With the polish on, the archive's `n_evaluations` is the flights actually flown (swarm + polish).
- The segmented PMP-reference build calls the swarm with `hybrid_search=False`: the polish is not in the reference cache key, so the reference always flies the plain swarm.
- **A closed-loop law under `GUIDANCE_REFRESH_MODE="cycle"` is piecewise smooth in its variables.** A_apollo's final altitude moves in steps of about 2 m between points 1e-6 apart, against a 1 m tolerance. Its swarm point misses by 3.1 m and the polish stalls at 2.7 m: `FAILED (stalled: …)`, swarm point kept. A_peg_new's polish ends on mode 0 after two iterations at a slightly shorter burn: `NOT_KEPT`.
  - **The Chapter 5 suite gives A_apollo and A_peg_new `FEAS_DH_M` = 10 m** (`build_chapter5`, user 2026-12-06; the config default stays 1 m). 10 m is worth about 0.04 kg. Their speed and flight-path tolerances stay, which A_apollo met (0.004 m/s, 1e-6°). The tolerance is read only by the exit flag and the polish, so B's grid + Brent closed-loop cases do not take it.
- **Path limits of the indirect_pmp search (2026-12-11, Chapter 5 D4 and D5).** `QALPHA_LIMIT_KPA_DEG` and `ALTITUDE_FLOOR_KM`, default `None` = off (J', the metrics and the SLSQP problem are then bit-identical to before). Each flight's value is read after it from its flown samples (`indirect_pso_solver.path_metrics`), never in the ODE right-hand side. The swarm adds `PENALTY_W_PATH` (100) times the relative violation to J'; the SLSQP polish takes each limit as an inequality constraint, in units of its tolerance (`FEAS_QALPHA_REL` = 1e-3 of the limit, `FEAS_FLOOR_M` = 10 m), and `hybrid_search.feasible()` requires it, so a point kept that breaks it is labelled `INFEASIBLE`/`FAILED`. The value at the point kept is archived as `search_qalpha_max_kpa_deg` / `search_h_low_m` (CSV too).
  - `QALPHA_LIMIT_KPA_DEG`: peak q·|α| of the powered flight. Stage 1 from `STAGE1_LAW`'s own pitch on its 0.01 s grid (`stage1_law.pitch_on_grid`; α = θ − γ, as the hook flies it) between the kick time and MECO; Stage 2 on the thrust arcs, α from the costates. **Raises** for a gravity-turn first stage and under `INDIRECT_PMP_CONSTRAINT_HANDLING = "self_adaptive"`. 168 kPa·deg is the rule of thumb quoted by Edberg and Costa (2022), p. 575 (a personal communication from Falangas): cite it as such; Hanson et al. (1995) for the practice. The simulator has no wind, so it bounds the steering α alone.
  - `ALTITUDE_FLOOR_KM`: the lowest altitude after the flight first climbs through the floor (Stage 1 on its grid, each Stage-2 arc's samples, every interior minimum refined by cubic Hermite interpolation with r' = v sin γ). The costates carry no state-constraint multiplier, so a floor that binds on a coast gives the best extremal that respects it, not a proven constrained optimum.
  - **`SLSQP_GROUND_CONSTRAINT` (2026-12-13, Chapter 5 D2; default `False`): the ground as an SLSQP constraint.** A flight that hits the ground is a crash, with no miss and no slope, so SLSQP cannot follow an optimum that skims the surface, and D2's does. When `True`, and only while SLSQP runs (`indirect_pso_solver.ground_constraint()`): the lowest altitude is an inequality, as `ALTITUDE_FLOOR_KM`'s (a floor of `FEAS_FLOOR_M` = 10 m, whose tolerance ends at 0 m; `ALTITUDE_FLOOR_KM`'s own when set), and the crash event sits 200 km underground, so a trial flight that dips has a value. The swarm, J' and the archived flight keep the crash at 0 m; a polished point that crashes there is dropped for the swarm's (`NOT_KEPT`). **Raises** unless `INCLUDE_DRAG = False` (the equations of motion hold underground only without an atmosphere) and `SWARM_LOCAL_POLISH = "slsqp"`. Read by `indirect_pmp` alone: a silent no-op under every other mode.
    - Measured on batch 3's five D2 swarm points (2026-12-13): 20 925–21 121 kg stay put without it; with it 22 636.1 / 22 639.0 / 22 638.1 / 22 633.3 / 22 638.6 kg (seeds 1, 2, 3, 4, 42). SLSQP's path is sensitive: the same start with its costates rescaled (1e-11) took seed 1 to 22 612.5 kg, the others within 1 kg.
  - The case-by-case runner applies `BASELINE_CH5` and the case's overrides on top of the module; neither setting is in `BASELINE_CH5`, so a script that applies D4 and then another case in one process keeps the limit. The harness runs each case in its own process.
- **CPR could never pitch below the horizon until 2026-12-10** (`max(theta_cmd, 0)`, now `CPR_HORIZONTAL_CLAMP`, off by default; user decision 2026-12-10: one pitch rate for the whole burn). Every CPR archive of the b0b3e66 batch (A_cpr, B_cpr, the five C_cpr seeds) was flown with the clamp and is to be re-flown (thesis flag T105). The history: without a coast its burn ended climbing: B_cpr ends at γ = +0.44° whatever the pitch-rate bound (1, 2 and 3 °/s give the same result), and its polish ends FAILED (stalled). The user left the law as it is (2026-12-06); Chapter 5 reports the case as missing the orbit (thesis flag T91). The Chapter 5 suite lowers the CPR pitch-rate lower bound to 0.001 °/s (`BASELINE_CH5`, read by A and B; the config default `PSO_COAST_CPR_THETA_DOT_LB_DEG` stays 0.02 for the Chapter 6 matrix). A_cpr's polish had ended on 0.02 °/s; at 0.001 it converges inside the box, +0.5 kg.
- **Measured 2026-12-06** (central differences, the rule above).
  - **The twelve archived Chapter 5 swarm points**, re-polished with `--repolish`:
    - Nine CONVERGED in 4 to 177 iterations (A and C within 0.02 kg of their best feasible iterate).
    - C_gravity_turn reaches 20 611.1 kg in 48 iterations. With forward differences it stalled 4 m short and kept its 19 419.6 kg swarm point.
    - A_bilinear_tangent: CONVERGED at 20 610.6 kg (STALLED under the per-iteration miss test).
    - A_apollo (1 m tolerance) and B_cpr (the horizon clamp, above) end FAILED (stalled). A_peg_new ends NOT_KEPT.
  - **Seven 40×100 C/D swarms flown end to end** (`--budget 40,100`): six CONVERGED in 39 to 126 iterations from infeasible champions; C_gravity_turn's reaches the same 20 611.1 kg. C_exp_shooting's start was a no-burn point and it stalled in 27 iterations.
  - No run reached the 1000-iteration cap. A polish takes 1 to 4 min.

### 2.11-bis Optimizer — multi-guidance PSO (`PSO_MG_*`, only when `MULTI_GUIDANCE_ENABLED`)

The segmented solver has its **own** PSO block (`simulation_parameters.py` §11d), decoupled from
`PSO_COAST_*` (which it used to reuse). Objective **weights are still shared** with `PSO_COAST_W_*`
(same coast objective, no transversality term).

| Variable | Default | Notes |
|---|---|---|
| `PSO_MG_N_PARTICLES` / `PSO_MG_MAX_GENERATIONS` | `100` / `250` | Swarm size / generations. |
| `PSO_MG_C1`/`C2`/`OMEGA`/`VMAX`/`SEED` | `2.05`/`2.05`/`0.7298`/`0.5`/`42` | Standard PSO hyperparameters. |
| `PSO_MG_LB` / `PSO_MG_UB` | `[0,0,0,1.50]` / `[2000,100,100,1.57]` | Bounds for the 4 base vars `[Δt_c, Δt_r%, coast_start%, γ_p]`. Under `MULTI_GUIDANCE_OPTIMIZE_ALTITUDES` (§1b), `(n−1)` altitude-fraction vars ∈ `[0,1]` are appended. |

### 2.12 Numerical / output

| Variable | Allowed values | Default | Controls | Tangles with |
|---|---|---|---|---|
| `TIME_STEP` (L243) | float s | `0.01` | Output sampling for `t_eval` (integration itself adaptive). | none. |
| `DURATION_AFTER_SIMULATION` (L245) | float s | `1000.` | Extra propagation after reaching orbit. | none. |
| `INTERRUPTS_PRINT` (L251) | `True`/`False` | `False` | Print ODE-interrupt debug. | none. |
| `EVENTS_PRINT` (L252) | `True`/`False` | `True` | Print mission-event log lines. | none. |
| `SAVE_PLOTS` | `True`/`False` | `False` | `False` = display the plot suite only (`plt.show`), write no PNGs. `True` = also save PNGs. Applies to every mode. **Does not affect whether the run is kept** — that is `ARCHIVE_RUNS`. | gates `SAVE_PLOTS_DIR`. |
| `SAVE_PLOTS_DIR` | path | `Output_Plots` | The root for **every** figure the simulator writes — the 20-plot suite, the run card, the comparison overlays and the Chapter 6 set. A relative path resolves against `Tese/src`, *not* the cwd (it used to be cwd-relative, which is where the committed `Tese/src/Tese/src/Output/plots` tree came from). | read whenever any figure is drawn, not only under `SAVE_PLOTS`. |
| `PLOT_SUITE` | `"legacy"`/`"new"`/`"both"`/`"none"` | `"legacy"` | Which suite `main.py` draws at the end of a run. `legacy` = the 20-plot per-run diagnostic suite (`Plots/new_metrics`). `new` = the 4-panel run card of the results chapter (`Plots/results_figures/run_card.py`). `none` = no figures, which is what to use when a long solve should not end by building 20 windows. An unrecognised value falls back to `legacy` with a printed warning. | **No longer gates data retention** — every value including `"none"` writes a full archive (§2.12b). **Only the run card is available from a single run**; the other 15 chapter figures are comparisons ACROSS cases and need a results-matrix batch — `python -m Plots.results_figures.make_all`. |
| `ARCHIVE_RUNS` | `True`/`False` | `True` | Write a complete, self-describing archive of every run — see §2.12b. Independent of `SAVE_PLOTS` and `PLOT_SUITE`. | none. |
| `ARCHIVE_DIR` | path | `Output/runs` | Where archives go. A **relative** path resolves against `Tese/src`, *not* the cwd — unlike `SAVE_PLOTS_DIR`. Absolute paths are used as given. | requires `ARCHIVE_RUNS=True`. |
| `ARCHIVE_LABEL` | free text | `""` | Stored in the manifest and shown by `run_archive.py list`. The only place the *reason* a run was flown is recorded. | requires `ARCHIVE_RUNS=True`. |

### 2.12a Two output roots — data and pictures never mix

`Output/` holds what was simulated, `Output_Plots/` holds what was drawn from it. Keeping them
apart is what lets an archive directory be copied, compared or cleared without dragging a few
hundred PNGs behind it — and what lets `Output/` be, as intended, nothing but `.npz` trajectories
and their sidecars.

```
Tese/src/Output/                     DATA  (ARCHIVE_DIR)
├── runs/<run_id>.npz  .json  .manifest.json     one trio per interactive run
├── runs/index.csv                               browsable index, rebuildable by scan
├── results_matrix/<case>/<case>.npz  .json  .manifest.json   the Chapter 6 batch,
│                                                             one folder per case
├── results_matrix/results_matrix.csv            all 21 rows, at the top level
├── results_matrix_*/                            a batch run with --out, same layout
└── pmp_reference.npz                            the PMP reference: segmented waypoints + reference_track plan (TRACKED)

Tese/src/Output_Plots/               FIGURES  (SAVE_PLOTS_DIR)
├── <run_id>/run_card.png                        PLOT_SUITE = "new" / "both"
├── <run_id>/new_01..new_19.png                  the 20-plot suite: SAVE_PLOTS=True, or `replay`
├── comparisons/<timestamp>_a_vs_b/              run_archive.py compare
└── chapter_figures/                             Plots/results_figures/make_all.py (or FIG_OUT)
```

A run and its figures **share a name**: `Output/runs/<id>.npz` and `Output_Plots/<id>/` are
obviously the same run, with no lookup table. With `ARCHIVE_RUNS=False` there is no archive to
borrow an id from, so one is minted the same way anyway — figures still land under what flew rather
than piling into a shared folder.

Both roots are gitignored (`pmp_reference.npz` is force-added), and both resolve **relative to
`Tese/src`**, so neither depends on the working directory.

### 2.12b Run archiving — what is kept, and how to get it back

Every run writes three files sharing a stem under `ARCHIVE_DIR`:

| File | Holds |
|---|---|
| `<run_id>.npz` | trajectory (`time`, `data`, `thrust`, `alpha`), the pseudo-force diagnostics, the six arc times, the PSO convergence curve, the θ / t_go / cross-heading histories **on their native cadence**, and for segmented runs the schedule and the optimised hand-off altitudes; for results-matrix cases also the optimiser's best point as `decision_vector` at full precision (since 2026-09-17, layout below) |
| `<run_id>.json` | the scalar results row — insertion state, orbital elements, propellant remaining, the full Δv budget. Identical in shape to the results-matrix row, so both feed the same CSV |
| `<run_id>.manifest.json` | every value in `simulation_parameters.py`, every constant in `rocket_specs.py` and `constants.py`, the git commit and dirty flag, library versions, the wall clock, the timestamp and `ARCHIVE_LABEL` |

**`decision_vector`** (results-matrix harness only; interactive `main.py` archives do not carry it yet).
It is what the optimiser returned, before any re-flight, so `x` re-flown through the solver reproduces
the archived trajectory exactly — the solver's console printout is rounded and does not (a PMP vector
copied from it missed the insertion by 107 m / 0.14 m/s). Layout:

| architecture | `decision_vector` |
|---|---|
| `indirect_pmp` | `[λ0_r, λ0_v, λ0_γ, Δt_c [s], Δt_r [% of T_MAX_2], coast start [% of burn], γ_p [rad]]`, costates raw (the solver normalises them) |
| `pso_coast` | `[Δt_c, Δt_r %, coast start %, γ_p]`, then `θ̇` for `cpr`, `a, b` for `exp_shooting`, `θ0, θf` for the tangent laws and `μ` for `bilinear_tangent` (`pso_coast_solver._unpack_coast_x`) |
| `direct` | `[γ_p [rad], t_burn [% of T_MAX_2]]`; `[γ_p]` alone when `DIRECT_LAW_TERMINATED_CUTOFF` hands the cutoff to `peg_new` (the burn time is then an output, in the row) |
| segmented | the 4 coast variables, then the `n−1` activation-altitude fractions when `MULTI_GUIDANCE_OPTIMIZE_ALTITUDES`; under `SEGMENTED_LAW_TERMINATED_ARCS` `[Δt_c, γ_p]` then the fractions (the burns are outputs), beside `arc1_target` (`[r, v, γ]`, the reference's coast start), `arc1_achieved` (`[r, v, γ, m]`) and `t_arc1_end` / `t_arc3_start` / `t_arc3_end` |
| `apogee_check` | `[kick angle [rad]]`, the brute grid's winner |
| `reference_track` | the **reference's** indirect 7-vector — the plan the case was handed, not a search result. What it flew is `realised_schedule`, `[Δt_c, Δt_r %, coast start %, γ_p]` in the `pso_coast` layout, beside `arc1_target`, `arc1_achieved`, `arc1_miss_vs_reference` (`[Δr, Δv, Δγ, Δm]`), the arc times, `arc1_cutoff_rule` (`"law t_go"` for peg_new, `"reference instant"` for apollo) and `reference_source` |

`<run_id>` is `<architecture>_<law>_<YYYYmmdd>_<HHMMSS>`, so **runs accumulate — a second run of the
same configuration never overwrites the first.** The results matrix is the deliberate exception: it
passes its case name explicitly, because `gt_baseline` *is* the identity of that experiment and
`make_all.py` looks for it by name.

This is the same three-file archive the results matrix writes, so
`Plots.results_figures._data.load` is the one loader for a batch case and a hand-flown run alike.
An archive without a `.manifest.json` — anything written before this existed — still loads, with
`Case.manifest == {}`.

**Two directory layouts, one resolver.** The matrix gives each case its own folder
(`results_matrix/gt_baseline/gt_baseline.npz`), because twenty cases as sixty files in one
directory is unreadable and a folder can be copied or discarded on its own. Interactive archives
stay **flat** in `runs/`, since a timestamped id is already unique and a folder per run would only
add a level. `Archive.store.case_dir()` decides which, and every reader — the figures, the CLI,
`compare`, `replay` — goes through it, so nothing downstream knows or cares. A root may hold both.

```bash
python Tese/src/run_archive.py list                    # every archive, newest first
python Tese/src/run_archive.py show <run_id> --config  # results, channels, configuration
python Tese/src/run_archive.py compare <a> <b> [...]   # overlays + a manifest diff
python Tese/src/run_archive.py replay <run_id>         # redraw the 20-plot legacy suite
```

Run ids match by **unique prefix**, and `<dir>::<stem>` reaches into any directory, so a
results-matrix case and an interactive run can go into the same comparison:

```bash
python Tese/src/run_archive.py compare gt_baseline pso_coast_peg_new_20260824
```

`compare` writes the standard overlays (trajectory, angles, losses, propellant, PSO convergence) plus
`compare_manifest.md` — the table of **which settings actually differ** between the runs. That table
is the point: two trajectories that diverge are easy to draw and hard to explain, and the explanation
is nearly always a setting nobody wrote down.

### 2.13 Vehicle / staging constants (`Auxiliary/rocket_specs.py`)

A single fixed (Falcon-9-like) two-stage vehicle. These are plain constants you edit directly — there
is **no registry and no stage-count switch**. Derived ratios (`M_TOTAL_*`, `LAMBDA_*`, `EPSILON_*`,
`PI_*`, L76–98) are computed, not chosen.

| Variable | Line | Default | Controls |
|---|---|---|---|
| `M_PAYLOAD` | 24 | `0e3` | Payload mass [kg]. |
| `M_FAIRING` | 27 | `1900` | Fairing mass [kg], jettisoned at atmosphere exit. |
| `TIME_First_STAGE_SEPARATION` | 32 | `3` | Stage separation delay after MECO [s]. |
| `TIME_SECOND_ENGINE_IGNITION` | 33 | `8` | Stage-2 ignition delay after MECO [s]. |
| `A` | 36 | `10.52` | Cross-sectional area [m²]. |
| `C_D0` | 46 | `0.2` | Zero-lift drag coefficient, Mach-independent (2026-11-30; was a constant `C_D = 0.3`). |
| `C_N_ALPHA` | 47 | `2.0` | Normal-force slope [1/rad]. Derived: `C_L_ALPHA = C_N_ALPHA − C_D0` = 1.8, `K_D = C_N_ALPHA/C_L_ALPHA²` = 0.617. The polar is `C_L = C_L_ALPHA·α`, `C_D = C_D0 + K_D·C_L²` (`atmosphere.aero_coefficients`; was a constant `C_L = 0.1` at any α). |
| `ISP_1_SL` / `ISP_1_VAC` | 45–46 | `283` / `311` | Stage-1 sea-level / vacuum Isp [s] — selected by `ISP_1_MODE`. |
| `F_THRUST_1_SL` / `F_THRUST_1_VAC` | 48–49 | `7607e3` / `8227e3` | Stage-1 sea-level / vacuum thrust [N] — selected by `THRUST_1_MODE`. |
| `M_STRUCTURE_1` / `M_PROP_1` | 53–54 | `25.6e3` / `395.7e3` | Stage-1 structure / propellant mass [kg]. |
| `ISP_2` | 62 | `348` | Stage-2 Isp [s]. |
| `F_THRUST_2` | 63 | `934e3` | Stage-2 thrust [N]. |
| `M_STRUCTURE_2` / `M_PROP_2` | 66–67 | `3900` / `92670` | Stage-2 structure / propellant mass [kg]. |

**Body constants (NOT user choices)** — `Auxiliary/constants.py` fixes `G_0=9.81`, `R_EARTH=6378e3`,
`MU_EARTH=3.986004418e14`, `OMEGA_EARTH=7.2921159e-5`, `RHO_0=1.225`, `H=8500`. Earth-only; there is
no planet selector.

---

## 3. Master compatibility matrix — `GUIDANCE_MODE` × `COAST_METHOD`

`indirect_pmp` is a separate world (it ignores `COAST_METHOD`), so it occupies its own column. Cells
note the governing `file:line`. **Segmented mode (`MULTI_GUIDANCE_ENABLED`, §1b) ignores this matrix
entirely** — it overrides `GUIDANCE_MODE` and always uses the pso_coast-style direct insertion.

**Verdicts below are empirical** — confirmed by a full (guidance × coast) sweep, with under-converged
cells re-run at higher PSO budget to separate "needs more budget" from "structurally can't get there."

| GUIDANCE_MODE | `apogee_check` | `pso_coast` | `direct` (always PSO) | `reference_track` (no search) |
|---|---|---|---|---|
| `gravity_turn` | OK | OK | ✗ **suborbital** — see note | ✗ raises |
| `linear_tangent` | OK (closed-loop fallback) | OK — **open-loop** since 2026-09-11: PSO optimises `θ0, θf` (5th/6th vars), continuous through the coast | ✗ **suborbital** — see note (closed-loop fallback) | ✗ raises |
| `bilinear_tangent` | OK (closed-loop fallback) | OK — **open-loop** since 2026-09-11: PSO optimises `θ0, θf, η` (5th–7th vars), continuous through the coast | ✗ **suborbital** — see note (closed-loop fallback) | ✗ raises |
| `apollo` | ✗ **raises `ValueError`** — incompatible (`main.py`, apogee_check branch); use `peg_new` here, or `apollo` under `direct`/`pso_coast` | OK | OK | OK — arc 1 on the reference's clock, coefficients refreshed outside the ODE. Measured 2026-09-23: arc-1 miss +0.03 km / −3.7 m/s / +0.046°, inserts into a 481 × 501 km orbit, 46 kg behind the reference |
| `cpr` | OK — kick forced to 0 (`main.py:761`) | OK — gamma_p kick + PSO `θ_dot` (5th var); Stage-1 branch gated off (`_IN_PSO_STAGE1`) | ✗ **suborbital** — see note | ✗ raises |
| `peg` | OK | OK | OK | ✗ raises |
| `peg_new` | OK | OK | OK | OK — measured 2026-09-23: arc-1 miss +0.03 km / −0.11 m/s / +0.045°, inserts at 504.8 km, 402 kg behind the reference |
| `exp_shooting` | OK | OK — PSO optimises `a, b` (5th/6th vars), re-epoched per arc | ✗ **suborbital** — see note | ✗ raises |

`indirect_pmp`: ✅ only via its own branch (`main.py:292`); `COAST_METHOD` has **no effect**.
Requires PyGMO. **Needs a large PSO budget** (the production default `250×500`) — a reduced-budget run
leaves it far from a closed orbit (it is convergence-limited, not broken).

> **The `direct` column "✗ suborbital" note.** `COAST_METHOD="direct"` is a *single continuous Stage-2
> burn with no coast* and only **2** PSO knobs (`gamma_p`, burn %). Reaching the target circular orbit
> that way is delta-v-marginal, so it closes **only** for the explicit terminal-constraint laws that
> fly the near-optimal lofting steering — **`apollo`, `peg`, `peg_new`**. For `gravity_turn`,
> `linear_tangent`, `bilinear_tangent`, `cpr`, `exp_shooting` the PSO converges (the result is
> **identical at 900 and 5000 evaluations** → a true optimum, not under-convergence) to a **suborbital**
> insertion (periapsis below the surface). More budget does **not** help; the fix is to use a coast —
> i.e. `pso_coast` or `apogee_check` — for those laws. `direct_pso_solver` prints a warning when paired
> with a non-`{apollo,peg,peg_new}` law.

**PyGMO requirement** applies to all three PSO paths: `indirect_pmp`, `pso_coast`, and `direct` each
raise `ImportError` without it (`indirect_pso_solver.py:687`, `pso_coast_solver.py:843`,
`direct_pso_solver.py:295`). Only `apogee_check` does not need PyGMO.

---

## 4. Gotchas — tangles that bite (silent no-ops & known issues)

Each is legal to set but does something other than what you'd expect. With `file:line`.

- **`KICK_PROFILE_MODE="triangular"` is a silent no-op under any PSO path.** `run_stage1()` always
  calls the instantaneous γ-jump path (`Simulation/rocket_ascent.py:2514`); only the legacy `run()`
  honors the flag (`rocket_ascent.py:1062`, `:1887`). So under `pso_coast` / `direct` /
  `indirect_pmp` the triangular ramp never happens — it only matters for `apogee_check`.

- **`cpr` is physically different depending on `COAST_METHOD`.** The initial pitch angle θ₀ is
  hardcoded to π/2 (vertical) in the legacy `apogee_check` path (`rocket_ascent.py:1076`) but set to
  the *current* flight-path angle γ at guidance start in the PSO path (`pso_coast_solver.py`). Under
  `pso_coast`, θ_dot is a PSO decision variable (not `CPR_THETA_DOT`), and the legacy Stage-1 cpr
  branch is gated off (`_IN_PSO_STAGE1`) so cpr flies the normal gamma_p kick — this fixed the former
  `brentq` Stage-1 crash. Same `GUIDANCE_MODE="cpr"`, different θ₀ → different trajectory per path.

- **`GUIDANCE_TGO_USE_PSO_PLAN` only affects the PSO solvers and skips `peg_new`.** It has no effect
  in the legacy `run()` (always uses the rocket-equation t_go estimate); inside the PSO solvers it
  affects apollo/linear/bilinear/cpr/peg but explicitly not `peg_new`. Since 2026-09-11 the two
  tangent laws consult no t_go under `pso_coast` (open-loop PSO constants), so there it reaches
  apollo/cpr/peg only; it still reaches the tangent laws under `direct` and segmented.

- **`indirect_pmp` (and every PSO path) hard-requires PyGMO.** No scipy fallback despite docstring
  wording; missing PyGMO raises `ImportError` (`indirect_pso_solver.py:687`,
  `pso_coast_solver.py:843`, `direct_pso_solver.py:295`).

- **`DIRECT_INSERTION_*` tolerances are meaningless outside `COAST_METHOD="direct"`** — they only
  grade the "clean insertion" check inside the direct path.

- **`RUN_FAST` is inert under PSO paths and has no `cpr`/`indirect_pmp` entry.** It only short-circuits
  the `apogee_check` branch (`main.py:767`); for an unlisted mode it silently falls back to
  the generic `INITIAL_KICK_ANGLE`.

- **`AZIMUTH_INCLINATION_MODE="iterative"` is force-overwritten to `"formula_compare"` under
  `pso_coast`** (re-running the full PSO per azimuth is too costly) — the config object is mutated at
  runtime (`main.py:424`). Under other PSO paths it is simply never exercised.

- **One rotation credit everywhere: `EARTH_ROTATION_MODEL = "launch_site"` (2026-10-05, user
  decision).** The ascent is planar.
  - The latitude is held at `LAUNCH_LATITUDE` for the whole flight. `get_latitude_from_downrange`
    is gone, and the archived latitude row is constant.
  - The rotation is credited as the launch-site speed ω·r·cos φ₀, along-track in full and never
    resolved on the launch azimuth, in four places: the target `v_circular_rotating`, the
    conversion `ecef_to_eci_velocity`, the budget gain `losses.launch_site_gain`, and the
    pseudo-forces `earth_rotation.planar_pseudoforce_rates`.
  - `planar_pseudoforce_rates` evaluates the ENU terms at heading π/2: a plane rotating at
    Ω = ω cos φ₀, with Δv̇ = Ω²r sin γ and Δγ̇ = 2Ω + Ω²r cos γ / v.
  - The target is therefore exact level flight, and the archive's eccentricity is truthful.
  - The azimuth enters no equation of motion. Only the apogee_check inclination diagnostic reads it.
  - The label is in the PMP reference cache key and `_ARCHIVE_MUST_MATCH`. Any other value raises.

  **What it replaced** (kept 2026-08-31, re-affirmed 2026-09-17):
  - The target, the conversion and the budget used ω·r·cos φ, but the pseudo-forces were resolved on
    the held 44.98° heading at a great-circle latitude, and the budget gain on the azimuth.
  - So the shared target was the APOAPSIS of an ellipse with a 58–74 km periapsis, 123–128 m/s short
    of circular, reachable by coasting with no circularisation burn.
  - The polished PMP coasted 1 282–1 381 s with a 0.0–0.2 s last burn; `gt_baseline` fired 22 s
    after 409 s.
  - The budget residual sat at −112 to −138 m/s in every rotation-on case.
  - Every rotation-on archive and the tracked reference predate the change and are refused.

  **Checking an archive:** the pso_coast trajectory repeats the SECO sample already converted to
  inertial speed. Read the insertion state from the row or the sample BEFORE it, never
  `searchsorted(t_seco, "right") - 1`.

- **Pseudo-forces are all-or-nothing per architecture.** Coriolis and centrifugal are carried for the
  *whole* ascent or not at all, so no trajectory is integrated under one force model before staging
  and a different one after it. `apogee_check`, `pso_coast`, `direct`, segmented **and, since 2026-09-16, `indirect_pmp`** all
  carry them in both stages: the PMP's Stage 1 via `INDIRECT_PMP_STAGE1_PSEUDO_FORCES`, its Stage 2
  via the default `INDIRECT_PMP_STAGE2_FRAME="rotating_pseudo_forces"` (§2.9).
  - **What the PMP's costate equations leave out, and why that is acceptable (decision 7d).** Its
    costate ODEs are `-(∂H/∂x)ᵀ` of the *drag-free, rotation-free* EOM, and `λ_s = 0` holds only
    because nothing in that EOM depends on `s`. With the pseudo-forces in the **state** equations the
    published costate equations omit the partials of those terms: measured along the Stage-2 arc at
    the baseline site (2026-10-05, launch-site model) they are at most 0.3 % of the retained
    gravity/kinematic partials component-wise and 2.4e-5 of the costate-rate vector in norm, and the
    `∂H/∂s` that would make `λ_s` a fourth costate is identically zero, the latitude being held
    (before: < 3e-9 /m). `tests/test_pmp_stage1_pseudo_forces.py` pins both, so the
    approximation stays measured rather than assumed. The control law, Eq. 34, is exact — α does not
    appear in the pseudo-forces — and every Hamiltonian the transversality penalty reads
    (`_hamiltonian_at`) is `λ·f` of the rates actually flown. Carrying `λ_s` properly (a fourth
    costate, 8-variable decision vector, re-derived Eqs. 30b–30d and transversality) remains the
    formulation change it always was; the measurement above is why it is not needed.
  - **The two older forms, kept for archived rows.** Until 2026-09-13 the arc propagated the
    ground-relative state with the rotation-free equations against √(μ/r) − v_rot — in its own
    equations the apoapsis of an Earth-intersecting ellipse, turning down at −0.45°/min — and a local
    refinement (`dev-notes/pmp_local_refine.py`) deleted the circularisation burn to reach it. That
    defect was the *missing terms*, not the frame: with the terms present the same target is level
    flight, at any site and azimuth since 2026-10-05 (until then, with the terms resolved on the
    azimuth, it turned down at −0.13°/min at the baseline site; `tests/test_pmp_frame.py`).
    - **`"inertial"` (2026-09-13 to 2026-09-16).** The hand-off is converted at separation, the
      target is √(μ/r), and the formulation is `pallone2016` to the letter.
    - **Until 2026-10-05 it was not the same physics as the rotating frame with the terms.** The
      transform credited the full ω·r·cos φ along-track (413.8 m/s at hand-off), where the terms
      credited the azimuth-projected part along the drifting latitude (292.5 m/s). The two were
      125 km / 296 m/s apart after 1883 s, a credit worth ≈ 944 kg.
    - **Under the launch-site model both credit ω·r·cos φ₀ along-track,** and the two forms are
      exact counterparts at the baseline site over a 2000 s coast
      (`tests/test_pmp_stage1_pseudo_forces.py`).
    - **Decision 7d** made the rotating form with the terms the default for all five architectures.
  - **Its Stage 1 carries them since 2026-09-16** (`INDIRECT_PMP_STAGE1_PSEUDO_FORCES`). Stage 1 is
    `run_stage1`'s fixed gravity turn, flown before any costate exists, so nothing in the formulation
    is touched; the exemption had handed Stage 2 a state 9.1 km lower, 44 m/s faster and 4.5° shallower
    than the identical Stage 1 of every other case. `indirect_pso_solver._stage1_pseudo_forces()`
    refuses any pairing that integrates one force model before staging and another after it.
  - **The switch is `rocket_ascent.set_pseudo_forces_for_run()`, set by the driving solver and NEVER
    inferred from config.** `segment_reference` builds the PMP reference by running the *indirect*
    solver, so a config-derived gate would mislabel it. For the same reason the segmented solver sets
    the flag **per trajectory** (`run_segmented_trajectory`), not once at `run_segmented()` entry —
    its reference build runs first and legitimately leaves the flag `False`.
  - **Latitude is no longer a state anywhere.** Every path propagates the plain 5-element
    `[s, r, v, γ, m]`. Since 2026-10-05 the latitude is held at its launch value (it used to
    follow a great circle along downrange, `get_latitude_from_downrange`, now removed). The 6th
    row the plots and the archive read is synthesised at output-assembly time by
    `ra.append_latitude_row()` on every path, constant at `LAUNCH_LATITUDE`.
    - **Residual inconsistency, resolved 2026-09-16.** A segmented schedule containing `indirect_pmp`
    as a segment replays a stored α history; until 2026-09-16 that history was extremal for
    pseudo-force-free dynamics while the segment flew with the terms active. The reference is now
    built under the same force model as the segmented laws (default Stage-2 form), so the replayed α
    is extremal for the dynamics it is flown in, to the sub-percent costate approximation above.
    Waypoints and deadlines were unaffected in kind either way — they are targets.
  - **This changed results.** Every PSO/segmented result predating this change is invalid and must be
    regenerated, including the sweeps recorded in §1b/§3. The PMP reference cache key gained a
    `SCHEMA` token (`v2-pseudo-force-gating`) so stale caches invalidate automatically.

- **Cross-heading counter-force is a pure diagnostic.** The planar model has no cross-range degree
  of freedom (the actuator is assumed to cancel the lateral pseudo-force), so it has **no effect on the
  trajectory**. Since 2026-10-08 it, and the Coriolis/centrifugal magnitude channels, are evaluated on
  the launch azimuth, the vehicle's actual heading (`ra.pseudo_force_diagnostics`), while the in-plane
  terms flown stay those of a due-east flight (`planar_pseudoforce_rates`); archives written before
  that date hold the due-east channels, and the Chapter 6 figures recompute them from the state
  (`_data.Case.pseudo_forces_at_azimuth`). `COMPUTE_CROSS_HEADING_COUNTER_FORCE` is the single flag governing it: when True the
  per-step counter-force `m·|a_cross|` [N] is computed, stored and plotted; when False nothing is
  computed. (The former `INCLUDE_CROSS_HEADING_PSEUDO_FORCE` and `TRACK_HEADING_STATE` flags were
  removed — heading is no longer propagated as an ODE state.)

- **`reference_track` is read against the reference, not against `pso_coast` (2026-09-23).**
  `show_ref_track` differs from `peg_baseline` in the arc-1 target, in who picks the kick and the coast,
  and in the cutoff rule at once, so the pair isolates nothing; its gap to `pmp_baseline` is peg_new's
  tracking loss. The same holds for `show_ref_track_apollo` against `show_apollo`. The two
  reference-track cases also differ from each other in the arc-1 cutoff rule (peg_new's own t_go,
  apollo on the reference's clock), which is why apollo's arc 1 burns the reference's propellant
  exactly. Measured: peg_new 492 × 505 km, −402 kg; apollo 481 × 501 km, −46 kg. Properties to
  report with them:
  - **The arc-3 steering is degenerate.** The reference coasts almost to the insertion point, so arc 3
    is one frozen cycle (1.43 s, first t_go already inside the 10 s freeze window). With t_go that
    short the λ′_r term (∝ r_go/t_go³) swamps the steering and α swings −90° → +90° (thrust
    straight down, then straight up). F6.14's panel flags it as "peaks −90, 90°". The burn cannot
    remove the 4.8 km radius error arc 1's +0.045° left, which is most of the 402 kg.
  - **The coast is scheduled, not guided.** It lasts the reference's Δt_c from wherever arc 1 ended,
    so an arc-1 miss is carried into arc 3 uncorrected.
  - **Apollo's arc 3 is degenerate too, and why (2026-09-24).** It lasts 0.19 s and α jumps to
    +90°. The chain:
    1. **Arc 1 ends on the reference's clock.** Apollo is a fixed-time law, so it spends exactly the
       reference's propellant (miss 0 kg). Its steering is not the reference's optimum, and P12
       serves the vertical channel first, so less of that thrust goes along the velocity. That
       leaves a −3.7 m/s speed miss (and +0.046° in γ) that it cannot burn longer to recover.
    2. **The coast is scheduled, not guided (above).** 1447 s later, apollo reaches arc-3 ignition
       2.05 km below the target, sinking at 7.81 m/s, and 2.35 m/s short horizontally.
       peg_new misses γ by the same +0.045° but speed by only 0.1 m/s, and it arrives 4.8 km
       *high*. So the low arrival is apollo's speed deficit.
    3. **Arc 3 is short by construction.** Its length is apollo's own t_go (`TGO_ESTIMATOR` =
       rocket equation, kept by decision 2026-09-24), i.e. the time to add the 8.16 m/s still
       missing at ~42 m/s²: 81.4 s × (1 − e^(−8.16/3414)) = 0.194 s, one frozen cycle. Burning
       longer would overshoot the speed target. The reference itself needs only ~1 m/s (0.025 s).
       The target convention then in force (before 2026-10-05) made the 500 km target state
       reachable by coasting, so the plan puts nearly all the propulsion into arc 1.
    4. **The t_go estimate counts velocity, not position.** Nothing asks for the time a 2 km
       radius correction would need. The polynomial is asked to fix altitude and vertical rate in
       0.19 s, P12 gives all the thrust to the vertical channel (α = +90°), and the burn mostly
       cancels the sink rate. The 2 km carries into the 481 × 501 km orbit.

    **Proposed fixes, none implemented:**
    - **Guided coast end.** Start arc 3 at the vehicle's own apoapsis (or at the target-radius
      crossing), not after the reference's Δt_c. This removes the arrival sink rate, so arc 3 only
      trims speed; the altitude miss remains but the orbit is near-circular at it. It applies to
      both laws.
    - **Arc-1 cutoff on velocity for apollo.** Let apollo's arc 1 end when its velocity-to-be-gained
      to the waypoint is spent, as peg_new's does, instead of on the reference's instant. This
      attacks the root −3.7 m/s. It costs apollo's fixed-time character on arc 1, and it needs a
      waypoint t_go; `TGO_ESTIMATOR` stays as it is.
    - **Mid-coast trim.** Add a small correction burn after arc 1 to cancel the arc-1 miss before
      1447 s of coasting amplifies it. This is an architecture change: a fourth arc.
    - **Terminal attitude hold.** When arc 3's first t_go is shorter than one guidance cycle, fly
      it prograde (attitude hold) instead of the polynomial. This follows Teren 1966 (major loop
      stopped ~10 s before cutoff) and Ma et al. 2025 (hold at t_go ≤ 5 s). It removes the ±90°
      swing, not the altitude miss. It sits with peg_new's λ′-drop / turn-cap item, on hold since
      2026-09-23.
    - **Not proposed:** changing `TGO_ESTIMATOR` (user decision 2026-09-24).

- **peg_new and apollo refresh their coefficients inside the ODE right-hand side under `pso_coast`,
  `direct` and segmented, by default. Fixed behind `GUIDANCE_REFRESH_MODE = "cycle"` since
  2026-09-24; the config default stays `"in_rhs"`, and the results matrix flies `"cycle"` since
  2026-09-25.** The refresh fires whenever `PEG_MAJOR_LOOP_RATE` /
  `GUIDANCE_UPDATE_RATE` has passed, including on `solve_ivp`'s speculative trial points, up to
  `_MAX_STEP` = 10 s ahead on an extrapolated state. It dates the coefficients from that trial time,
  and the integrator then flies them at negative elapsed time. apollo's freeze latch fires the same
  way. The tangent laws' closed-loop refresh has the same form, but under `pso_coast` they fly
  open-loop from the swarm's constants (`_compute_alpha_stage2`, the `open_loop_tan` branch), so it
  is reached only under `direct` and segmented, where no matrix case flies them.
  - Measured 2026-09-23 on apollo's reference-track arc 1: α hit ±90° from t_go ≈ 37 s and the arc
    ended 966 m/s short. Refreshed outside the ODE (`GuidanceState.apollo_external`, as
    `reference_track` does), the same arc lands within 0.03 km / 3.7 m/s / 0.05° of the waypoint.
  - `show_apollo` and every other archived `pso_coast` apollo run flew the in-RHS refresh. So
    does anything flown with the default.
  - peg_new: the 2026-09-22 "92 % of calls" finding. Only `direct`'s law-terminated mode and
    `reference_track` run it outside the ODE.
  - **The fix (2026-09-24):** `GUIDANCE_REFRESH_MODE = "cycle"`.
    - **How it works.** `pso_coast_solver.solve_guided_arc` replaces `solve_ivp` for every guided
      thrust arc of `pso_coast`, `direct` and the segmented Stage 2. With `"cycle"` it integrates
      the arc one guidance cycle at a time:
      - At each boundary the RHS is called once on the accepted state, with
        `GuidanceState.refresh_force` opening the law's own refresh gate if a cycle has elapsed.
      - The cycle is then flown with `refresh_hold` shutting that gate and apollo's freeze latch.
    - **Defaults.** With `"in_rhs"` the helper is plain `solve_ivp`, and both flags are False,
      which leaves every gate as it was. The 203 existing tests and the 7 measured in-RHS values
      are unchanged bit for bit.
    - **Verified.** The production switch reproduces the measurement script's cycle mode bit for
      bit, on the fitness path and on the dense full flights, for all 7 cases.
      `tests/test_guidance_refresh_mode.py` pins four of them and checks that every update happens
      on an accepted cycle boundary.
    - **Not covered.** A law steering Stage 1 through the segmented hook, which is still refreshed
      in the RHS. The 7 matrix cases do not do this. The apollo freeze re-epoch quirk (pcs:576)
      is shared by both modes.
  - **Measured 2026-09-24 on all 7 affected cases** (`dev-notes/refresh_ab.py`). The law code is
    identical in both modes; only the sampling of the refresh changes, onto accepted states at cycle
    boundaries. Output: `Output/refresh_ab/`. The vectors are the archived (stale) ones, and the two
    segmented cases borrow peg_baseline's.
    - **Trial points.** 95.6–99.0 % of coefficient updates land on trial points, up to 6.3–8.8 s
      ahead.
    - **Objective noise.** In-RHS, J is noisy along every decision coordinate: the k-th-difference
      noise is 1e-8 to 3, worst along γ_p (1.8 for `peg_direct`, 2.9 for `show_apollo`, at h = 1e-6
      of the range). With the cycle refresh it is ~1e-12. The production swarms' late gbest gains
      (2e-7–2e-6 over the last ~100 generations) sit below the in-RHS noise.
    - **Cost.** The cycle refresh takes 28–54 % fewer RHS evaluations, and its wall time is within
      −27 %/+18 % of production even with the script's wrapper overhead.
    - **What changes in the flight.**
      - The burns are time-terminated, so the final mass does not change. Only the insertion
        state does: peg_new ends 2.3–3.9 km higher and 25–38 m/s faster at these vectors.
      - `show_apollo`'s 50×100 optimum goes from J 0.965 to 1.278.
      - The steering differs only in the last ~20 s before cutoff, where in-RHS α oscillates
        (`peg_direct`: −14° to +22°).

- **The segmented dense re-run was not the flight the swarm evaluated (found 2026-09-24, FIXED
  2026-09-25: `_thrust_phase` now restarts from `t_events[1]`/`y_events[1]`; the fitness path is
  unchanged, and under the cycle refresh the re-run's J equals the fitness J exactly).**
  `_thrust_phase` restarts from `sol.t[-1]` after the altitude-switch event. With a `t_eval` grid,
  scipy truncates the grid at the last point before the root, so `run_segmented_full` switches law
  up to 0.5 s earlier than `run_segmented_trajectory` does. Measured on `show_seg_*`: J differs by
  1e-3 to 3e-2 between the two, in either refresh mode. Every segmented archive flown before the
  fix carries this.

- **The segmented solver carried the fairing to orbit whenever Stage 2 started below 65 km
  (found and FIXED 2026-09-25).** `run_segmented_trajectory` never made the two
  `ra.shed_fairing_if_due` checks every other PSO architecture makes, at Stage-2 start and at
  ignition. `run_stage1` hands Stage 2 a state that still carries the fairing, so a trajectory
  staging below the criterion flew all of Stage 2 with 1900 kg of dead mass.
  - The reference's own kick is one such trajectory: it stages at T+149.0 s, and the ignition
    check now sheds the fairing at T+154.0 s.
  - At that kick the law-terminated flight burns 1443 kg more propellant with the fairing on.
  - Trajectories staging above 65 km shed it during Stage 1 and are unchanged, including every
    vector pinned in the tests.
  - Every segmented archive whose kick staged low carries the defect.

- **`--smoke` now flies a copy of the tracked reference (2026-09-25).** It used to build an 8×4
  token reference into `pmp_reference_smoke.npz`. That one ended its first burn at 31.7 km, below
  the 120 km hand-off, which `SEGMENTED_LAW_TERMINATED_ARCS` refuses.
  - `SMOKE_BUDGET` no longer reduces `PMP_REFERENCE_PSO_*`.
  - `_prepare_smoke_reference` copies the tracked file over the redirected one before each
    segmented or `reference_track` case.
  - It exits if the copy does not match the case's cache key, which is the rebuild the
    production run would otherwise do.
  - The tracked file still cannot be written by a smoke run.

- **The results-matrix configuration for the production batch (decided case by case,
  2026-09-25).**
  - **Budget.** Every re-flown swarm runs at **250×1000**, matching the kept archives. Pass it as
    `run_results_matrix.py --budget 250,1000`; the config file is not edited, and its defaults
    stay coast/MG 100×250 and direct 50×100.
  - **Refresh.** `GUIDANCE_REFRESH_MODE = "cycle"` in `BASELINE` (see above).
  - **§6.2.** The six gravity-turn archives (8203d94, 09-17/18) are **kept**. Five replay
    bit-identical at HEAD; `gt_apogee` was not replayed.
  - **`peg_direct`.** Now `DIRECT_LAW_TERMINATED_CUTOFF = True` with
    `DIRECT_OPTIMIZER = "grid_brent"`: peg_new ends its own burn, and the kick is the only
    variable (~520 flights). It differs from `gt_direct` in the cutoff rule as well as the law.
  - **§6.4.**
    - The three PMP rows are **polished extremals re-flown from stored decision vectors**
      (`build_matrix` `extremal=`, `run_results_matrix.PMP_*_EXTREMAL`), not swarmed. Each takes
      ~1–2 s.
    - `pmp_baseline` is the tracked `pmp_reference.npz` extremal: seed 3, 750×1500 swarm plus the
      half-step polish, 22 261.2 kg. `show_ref_track`, `show_ref_track_apollo` and the segmented
      waypoints follow this same extremal.
    - `pmp_vacuum` was the best polished vacuum: seed 3, 250×1000 plus the same polish,
      23 952.1 kg. Replaced on 2026-10-05 by a 750×1500 one (below).
    - This reverses the 2026-09-17 "raw swarm only" decision, so Chapter 5/6 must describe
      `dev-notes/pmp_swarm_polish.py`.
    - The archive's manifest carries the batch's `PSO_SEED`/budget. The extremal's own
      provenance is in `extremal_source` / `extremal_seed` / `extremal_swarm_budget`.
    - **2026-10-04: one recipe for every reference**
      (`dev-notes/pmp-references-750x1500-plan-2026-10-04.md`).
      - Every reference is to be built the way `pmp_baseline` was: a 750×1500 swarm from seeds
        1/2/3/4/42, each refined, the best kept.
      - `pmp_vacuum` is re-searched under `--swarm-extremal`, which swarms a case that otherwise
        replays its extremal and is refused on any other case.
      - A new case, `pmp_norot`, is the reference for `gt_norot`: the same three rotation
        switches, so the two match on every environment key. With the rotation off its target
        is a true circular orbit (√(μ/r), no credit), so it carries no coast-to-apoapsis margin.
      - **2026-10-05: `pmp_norot` stored.** Seed 3's half-step extremal, chosen by the user
        to match `pmp_baseline` (seed 2's first pass left 5.6 kg more): 19 384.5 kg, coast
        1 942.8 s, a real 3.2 s final burn, residual −1.6 m/s. Every seed's γ_p continuation
        was stopped by the 2000 s coast bound, not at an interior optimum, with the
        propellant still rising; this is the last converged point. `gt_norot` now has a
        shortfall (1 788 kg) in `tab:gt_results`.
      - The stored rotating-Earth extremals are no starting point there: the same kick stages
        9 km lower and 4° flatter, and Stage 2 crashes.
      - `gt_sea_level_engine` stays without a reference (user, 2026-10-04).
      - **2026-10-05: `pmp_vacuum` rebuilt at 750×1500.**
        - Seeds 1/2/3/4/42 swarmed at 21 977–22 758 kg. Refined, every γ_p continuation
          ended where the last burn vanishes, as for the rotating baseline.
        - First passes: 23 520–23 941 kg. Seeds 1 and 4 reach that end ~400 kg lower, at
          γ_p ≈ 1.5135.
        - Seed 3's half-step extremal is kept (user decision): 23 928.9 kg, γ_p 1.5091949,
          coast 1 413.0 s, final burn 0.069 s, residual −111.4 m/s.
        - That is 23.2 kg below the 250×1000 extremal it replaces (γ_p 1.5088990, final burn
          0.040 s). Both lie on one family; the old run's last converged step landed nearer
          its end, and the new run's next step read 23 951.9 kg without converging.
        - All three references now come from 750×1500 seed-3 swarms.
  - **§6.7.**
    - The five showcase laws and the two reference-tracking cases are kept as defined.
    - The reference-tracking cases now follow the very extremal §6.4 presents.
    - The segmented re-run is fixed (above).
    - **Both segmented cases fly `SEGMENTED_LAW_TERMINATED_ARCS = True`** (decided later that
      day). peg_new aims arc 1 at the reference's coast start and arc 3 at the orbit, and ends
      each on its own t_go. The swarm picks `[Δt_c, γ_p]`, plus the hand-off for `opt_alt`,
      now capped at 161.4 km. Their segmented runs also shed the fairing now (above).
    - `show_seg_opt_alt` keeps its 10 km altitude floor. If its optimum puts the switch below
      Stage-2 ignition (~69 km), peg_new's Stage-1 part refreshes in the RHS, since the cycle
      refresh does not reach the Stage-1 hook; report it with the case.
      - Such a switch also steers Stage 1 towards the coast start.
      - At the reference's kick, a switch at 10–25 km cost ~29 s of Stage-2 burn (~7.8 t)
        against 86–120 km. The swarm is expected to stay clear of it.
  - `tests/test_results_matrix_config.py` pins these.

- **The thrust channel was read from the ODE right-hand-side log, trial points included (found
  and FIXED 2026-09-26).** Every archive showed 0.2–0.9 s of phantom Stage-1 thrust after MECO and
  a ramp over the samples before it; the legacy `apogee_check` path also at its Stage-2 cutoff, and
  it fed the unsorted log straight to `np.interp`. Only the record was wrong, never the flight, but
  `dv_ideal` and `residual` were off by −23.5 to +9.7 m/s.
  - Fix: `rocket_ascent._close_logged_burn` trims the log at each root-found cutoff (MECO in
    `_fly_stage1`, the legacy Stage-2 cutoff before its coast) and closes the burn as a step;
    `rocket_ascent.thrust_on_grid` is the one reader, used by all six assemblers and `main.py`.
  - `tests/test_thrust_record.py`: the recorded Stage-1 thrust integrates to `M_PROP_1` on both
    dispatchers. The pre-fix code misses by 72–103 kg against a 20 kg tolerance.
  - The 21 results-matrix archives were repaired in place from bit-identical re-flights
    (`dev-notes/repair_thrust_record.py`): thrust channel and budget fields only, a `repairs`
    entry in each manifest, originals in `Output/results_matrix_prerepair_20260926/`. Archives
    elsewhere under `Output/` still carry the old record.
  - With the record right, the budget `residual` is ~0 in both rotation-off cases and was −112 to
    −138 m/s in every rotation-on case: the two mixed rotation credits, gone with
    `EARTH_ROTATION_MODEL = "launch_site"` (2026-10-05, see above).

- **The alpha channel had the same disease at the segmented law hand-off (found and FIXED
  2026-09-30).** Stage-2 alpha is interpolated from `GuidanceState.alpha_log`, which the RHS
  appends on every call. When `segmented_guidance_solver._thrust_phase` ends an integration at
  the altitude hand-off, that integration has already probed past the crossing with the old
  law; sorted into the log, those entries interleaved with the new law's.
  - `show_seg_fixed_alt` (hand-off in Stage 2 at 120 km): 6 samples of the gravity turn's
    alpha = 0 at 237.9–246.4 s, dips of up to 9.9° from peg_new's ~11°, and `dv_steering`
    100.43 m/s where the flight's is 100.92. The flight and J were never affected (the log is
    output-only). A scan of the 18 reported archives found no other case; `show_seg_opt_alt`
    hands over in Stage 1, inside one integration.
  - Fix: `GuidanceState.discard_logs_after(t_cut)` (alpha and t_go logs), called at the
    crossing. `tests/test_alpha_record.py` pins it (and fails without it); the exact J and
    final-mass pins in `tests/test_segmented_law_terminated.py` still hold.
  - `show_seg_fixed_alt` repaired in place from a bit-identical re-flight
    (`dev-notes/repair_alpha_record.py`): alpha channel and budget fields only, a `repairs`
    entry in its manifest, CSV row rebuilt, originals in
    `Output/results_matrix_prerepair_20260930/`.

- **The apogee check coasted in a different frame from every other case, and its budget
  recorded no drag (both found and FIXED 2026-09-30).**
  - Frame. At SECO the `apogee_check` path converted the state with the full ω·r·cos φ
    (420.5 m/s at 184 km) and flew the half-orbit coast without pseudo-forces. No other
    architecture converts before insertion, and the rotating-frame physics they fly credits
    less off a due-east heading: coasted that way, gt_apogee's SECO state peaked at 184.6 km,
    not 499 km. At the old kick the other cases' physics costs 695 kg more. New
    `APOGEE_CHECK_COAST_FRAME = "rotating"` (§2) flies their coast and their target. The
    matrix flies it (`run_results_matrix.BASELINE`); the config default stayed `inertial`, which
    is bit-identical to before, until 2026-10-03, when it became `rotating`.
  - Result: gt_apogee re-searched (1000-point grid, 57 s): 22 168.7 → **21 534.2 kg**. SECO
    252.6 km, 1132 s coast, circularisation 1.1 m/s (was 89.8). The search now finds what the
    swarms find: the shared target is the apoapsis of a sub-circular ellipse, reachable by
    coasting (before 2026-10-05; see `EARTH_ROTATION_MODEL` above). It still leads gt_baseline, by
    0.85 t instead of 1.48 t.
  - Drag. The full-simulation branch of `run()` set `rocket_specs.C_D = 0` after SECO and
    never restored it. The flight never saw it: `atmosphere.drag_force` had bound C_D = 0.3 as
    a default at import. `Auxiliary.losses`, imported lazily after the flight, bound 0 instead,
    so every archived apogee_check budget recorded `dv_drag = 0` (gt_apogee: 34.9 m/s at the old
    kick, 30.8 m/s now; residual −113 m/s, with the other rotation-on cases). Line removed.
  - `tests/test_apogee_check_coast.py` pins both (the drag test fails with the line back).
  - Originals of gt_apogee, pmp_baseline, pmp_vacuum and the CSV in
    `Output/results_matrix_pre_apogee_fix_20260930/`.

- **The cost of the two PMP rows is recorded (2026-09-30).** They are extremals re-flown in
  about a second, and their rows used to say 250 000 evaluations (the batch's configured budget)
  and 1 s. They now record `n_evaluations = 1` and, from `run_results_matrix.PMP_*_SEARCH`,
  `search_n_evaluations` / `search_wall_clock_s` / `search_refine_wall_clock_s` /
  `search_tail_improvement_frac` / `search_note`: the seed-3 swarm (750×1500: 1 125 000
  evaluations, 44 350 s; 250×1000: 250 000, 13 119 s) plus the refinement (1 057 s / 1 512 s,
  from `Output/pmp_refine/pmp_swarm_polish_{b750half,s3half_vacuum}.log`). Since 2026-10-05
  `pmp_vacuum`'s are 1 125 000 / 77 859 s / 1 875 s (`pmp_swarm_polish_vacuum_b750half_s3.log`). The refinement's
  trajectory count is not recorded: its Jacobian flights are not in `least_squares`' nfev.
  The apogee check now records its 1000 grid flights (`solver.BRUTE_GRID_POINTS`). The two
  rows were re-flown, bit-identical.

- **J′ does not rank the laws the way propellant does (2026-09-26).** The objective adds weighted
  insertion misses to the burn term, and a swarm that stops short of converging its cutoff time can
  leave a 0.5–1 m/s overspeed that costs ~8 kg of propellant but ~5 s of burn in J′
  (`show_linear_tangent`, `show_exp_shooting`). Rank on `prop_remaining_kg` and read accuracy
  beside it (F6.12 prints the apoapsis-periapsis spread on each bar; F6.13 plots the trade).

- **The default config (`indirect_pmp`) makes most of §2.3/§2.2 inert.** Out of the box,
  `COAST_METHOD="direct"`, `KICK_PROFILE_MODE`, `RUN_FAST`, and the `DIRECT_*` settings are ignored
  until you change `GUIDANCE_MODE` away from `indirect_pmp`.
