# Meeting notes with supervisor — 2026-10-29

## Stage 1 waypoint optimisation

**Question raised:** the possibility of optimising the Stage 1 waypoint.

**Current state (segmented guidance)**
- Hand-off altitudes are already search variables: `MULTI_GUIDANCE_OPTIMIZE_ALTITUDES = True`, mapped into `[MULTI_GUIDANCE_ALT_LB, MULTI_GUIDANCE_ALT_UB]`, capped at 0.98 × reference apogee (effective ceiling ≈ 490 km).
  - Code: `Tese/src/Simulation/segmented_guidance_solver.py` (fraction mapping ~l.647, bounds ~l.921); config `Tese/src/Input_File/simulation_parameters.py` (~l.973).
- Segment 0 always flies right after the kick; its altitude is not searched.
- The target waypoint (v, γ) at each hand-off is still taken from the indirect-PMP reference (`segment_reference.py`), not optimised.

**Options for optimising the waypoint**
1. Free the waypoint values (target speed and/or flight-path angle at each hand-off) as decision variables, seeded from the reference.
2. Keep the reference waypoint; the swarm already moves the hand-off altitude (current behaviour, no code change).
3. Re-run the PMP reference with the chosen waypoint as its target (larger methodological change).

**Caution**
- The arc-1 waypoint experiment (2026-09-22) was reverted by the user: the swarm escaped the waypoint and lost 3–7 t of propellant against untargeted runs. Do not re-implement without a fresh go-ahead.
- Two pre-existing defects were found in that work (in-RHS coefficient refresh; `peg_new` corrector drift); see memory `arc1-waypoint-implementation-2026-09-22`.

**Open question for the supervisor**
- Does "Stage 1 waypoint" mean the first hand-off (segment 1 onwards), or the Stage-2 arc-1 target?
