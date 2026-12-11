# Batch 2: what changed in the code and the cases (for the thesis text), 2026-12-11

For a session that proposes edits to the thesis. Propose only: no thesis file is to be written until
the user agrees. The thesis is the separate repo `C:\Users\eduar\Desktop\Tese\Thesis_Overleaf`
(fetch first; Chapter 5 is `Thesis_Implementation.tex`). Batch 2 has not been flown yet, so no
result below is a batch-2 result: the numbers are measurements made beforehand, to be replaced by
the batch's own once it has flown.

Sources in this repo: plan `dev-notes/chapter5-runs/batch2-plan-2026-12-11.md`, flags
`dev-notes/thesis-flags.md` (T95, T99, T101, T103, T105), settings `Tese/worktree.md`.

## 1. The run set: 26 flights, one seed each

| Case | Flights | What it is |
|---|---|---|
| A | 7 | gravity-turn first stage (pitch-and-hold kick), each law in the second stage, thrust–coast–thrust |
| B | 7 | the same first stage, each law in one burn to orbit (no coast) |
| C | 5 | open-loop first-stage law (gravity turn, CPR, linear tangent, bilinear tangent, exponential), optimal-control second stage with a coast |
| D1 | 1 | C_gravity_turn over a rotating Earth |
| D2 | 1 | C_gravity_turn without an atmosphere |
| D3 | 1 | B_gravity_turn with a second pitch-over at second-stage ignition |
| D4 | 1 | C_bilinear_tangent under a load limit, q·α ≤ 168 kPa·deg (new) |
| D5 | 1 | D2 with a 10 km terrain floor (new) |
| D6 | 2 | B_peg_new under the two other fairing rules (new) |

- **One seed per C/D case**, batch 1's best (user, 2026-12-11): C_gravity_turn 1, C_cpr 4,
  C_linear_tangent 42, C_bilinear_tangent 4, C_exp_shooting 1, D1 42, D2 42, D3 42, D4 4 (as
  C_bilinear_tangent), D5 42 (as D2). Batch 1 flew five seeds per C/D case (49 runs); any text
  about five seeds, best/mean/spread over seeds, or "49 runs" no longer describes batch 2.
- Search budgets are unchanged: A, B swarms and D3 at 250 × 1000; C, D1, D2, D4, D5 at 750 × 1500;
  B_gravity_turn, B_apollo, B_peg_new and both D6 runs by grid + Brent; every swarm followed by one
  SLSQP run.

## 2. Changes made before today (commits 4cab652, d897a0f), still to reach the text

1. **The kick is a pitch-and-hold, and it belongs to the gravity turn.** The thrust is held at
   the pitch γ_p, α = min(γ_p − γ, 0), until the velocity has turned onto it (about 4 s in the
   first stage), then α = 0. γ_p keeps its meaning (the flight-path angle at the end of the
   pitch-over), but the same flight needs a lower value held than jumped (1.5135 rad held flies
   the path of 1.5447 rad jumped, within 0.02°). γ_p's lower bound is 1.45 rad (was 1.50) in
   every case but D2. The vehicle hits the ground below about 1.46 rad with drag.
   (Chapter 5 Table "left variables" already says "Pitch held during the kick".)
2. **A steered first stage flies no kick** (Case C's CPR, linear tangent, bilinear tangent,
   exponential; and D4). The vehicle rises vertically to 7.5 s and the law steers from its own
   command. γ_p is not a search variable for them (held at 90°). This answers flag T101 (their
   kick sat on its bound in batch 1). **CPR takes its initial pitch θ_0 as a constant** (search
   range 45–89°), so C_cpr's constants are [θ_0, θ̇].
3. **CPR holds one pitch rate for the whole burn** (flag T105): the clamp that stopped the pitch
   at horizontal is gone. Affects A_cpr, B_cpr, C_cpr.
4. **D2's own ranges** (vacuum): γ_p 1.35–1.45 rad, coast up to 4 000 s. In vacuum the first stage
   hits the ground below about 1.358 rad (77.8°); a near-horizontal start is not possible, because
   the gravity turn tips over at low speed once the hold ends. The upper limit 1.45 rad shuts out
   the short-coast family that trapped three of batch 1's five D2 seeds.
5. **B_gravity_turn misses the orbit by construction** (flag T95). A gravity turn on this second
   stage levels off near 200 km, not 280 km: batch 1 inserted at 280 km climbing at +3.05°
   (periapsis −74 km). It stays a grid + Brent search over (γ_p, burn %), and the miss is reported
   with its reason. **D3 is the proposed fix:** a second pitch-and-hold at second-stage ignition,
   δ_2 = hold pitch − γ at ignition, searched in [−45°, 0°]. Measured beforehand: a level,
   circular 280 km insertion at δ_2 ≈ −30.55°, 17 937 kg left. At about 1 g and 3.2 km/s the
   velocity turns onto the held pitch with a time constant v/a_T of 185–330 s, longer than the
   burn, so the hold is never released: D3's second stage is in practice a constant-pitch burn
   (thrust −0.6° below horizontal), not a gravity turn. Describe it as such.

## 3. Changes made today (uncommitted at the time of writing)

### 3.1 Path limits in the search (new mechanism)

- Two new settings, off by default and on only in D4 and D5: `QALPHA_LIMIT_KPA_DEG` and
  `ALTITUDE_FLOOR_KM`.
- **How they act:** each flight's value is read after it, from its flown samples (never inside
  the equations of motion). The swarm adds a penalty, 100 × the relative violation, to its cost
  J'. The SLSQP refinement takes each limit as an inequality constraint. A point counts as
  feasible only if it meets the limit, and the archive records the value reached
  (`search_qalpha_max_kpa_deg`, `search_h_low_m`).
- **The law is not modified:** it flies its own form; the search must pick constants (and
  costates) that respect the limit. It is not a clamp on α.
- **Chapter 5 sentence that becomes untrue:** `Thesis_Implementation.tex` l.148, "The loads and
  the heating are checked only after the flight, since no path constraint can bound them." D4
  and D5 impose two path constraints through the search.
- **Cost functions:** Eq. `cost_case_C` / `cost_case_D` would need a path-penalty term for D4
  and D5 (the swarm's), or a sentence that D4/D5 add one.

### 3.2 D4: a load limit on C_bilinear_tangent

- q·α ≤ 168 kPa·deg on the powered flight, equivalent to lift ≤ 55.5 kN with this vehicle's drag
  polar (C_L = 1.8 α, A = 10.52 m²). q·α is the peak of q·|α|: the first stage from the law's own
  pitch (α = θ − γ), the second stage's thrust arcs from the costates.
- **Source and how to cite it:** Edberg and Costa (bib key `Edberg`), §9.1.6.3, p. 575, give
  3 500 psf·deg ≈ 168 kPa·deg as "a rule of thumb", from a personal communication with Falangas,
  for the wind-induced α. Cite it as a rule of thumb. Hanson et al. (bib key `hanson1995ascent`)
  for load limits in ascent-trajectory practice. The simulator has no wind, so here the limit
  bounds the steering α alone: a necessary condition, not a sufficient one. Say so.
- **Why the bilinear and not the linear tangent** (measured beforehand, each first stage with
  the same PEG second stage): the linear tangent cannot take a gravity turn's shape (its closest
  fit peaks at 1 638 kPa·deg); under the limit it must climb almost vertically through max q
  and leaves 12.8 t, against 18.9 t for the gravity turn. The bilinear fits the gravity turn's
  pitch to 0.65° rms and under the limit leaves 19.1 t, with the limit active (168.0 kPa·deg).
  Hanson et al. (p. 319) state the same of the linear tangent: load limits "force the trajectory
  to fly far off a linear tangent profile". This can be a finding in Chapter 5 or 6.
- Batch 1's unconstrained C_bilinear_tangent flew 7.5× the limit (1 259 kPa·deg) and left
  21 269 kg; batch 1's C linear tangent 13.5× (flag T103).
- Quick test with the full SLSQP refinement (from a smoke point at 9× the limit): converged to
  q·α = 168.000 kPa·deg, a circular 280 km orbit, 19 117.7 kg left.
- Compared with: C_bilinear_tangent.

### 3.3 D5: a terrain floor on D2

- Once the flight has climbed through 10 km it must never come back below it. 10 km is just above
  the highest terrain (8.85 km). D2 keeps no floor (user decision 2026-12-09), so the pair
  measures what the floor costs.
- **Caveat for the text:** the floor binds on the optimal-control coast, and the costates carry
  no multiplier for a state constraint. D5 is the best trajectory of the optimal-control family
  that respects the floor, not a proven constrained optimum.
- Measured beforehand from batch 1's best D2 point: the coast bottoms out at 10.000 km, at a cost
  of about 19 kg. (Batch 1's best D2 seeds coasted down to 0.7 and 3.3 km, flag T99.)
- Compared with: D2.

### 3.4 D6: the three fairing rules

- B_peg_new (fast, reaches the orbit) flown under each of the three rules of Chapter 2
  (`Thesis_Ascent_Background.tex` l.225, already cited): the 65 km crossing is B_peg_new itself;
  D6_fairing_q drops the fairing when q falls below 1 000 Pa; D6_fairing_flux when ½ρv³ falls
  below 1 135 W/m². No new code: the rules already existed (`FAIRING_JETTISON_MODE`).
- Quick runs (grid + Brent, full fidelity, 53 s each):

  | Rule | Fairing dropped | Propellant left | Against the 65 km rule |
  |---|---|---|---|
  | 65 km crossing (B_peg_new, under the batch-2 code) | 133.1 s, 65.0 km | 18 909.9 kg | — |
  | q < 1 000 Pa | 139.7 s, 72.7 km (before MECO) | 18 871.8 kg | −38.1 kg |
  | ½ρv³ < 1 135 W/m² | 201.5 s, 145.1 km (second stage) | 18 755.7 kg | −154.2 kg |

- Chapter 5 (footnote at l.222) adopts the 65 km crossing as the atmosphere-exit criterion so that
  the fairing is always jettisoned at the same altitude; D6 is the one exception.

## 4. Where the thesis text is affected (to propose, not to write)

- Chapter 5, Ascent Case D section (`ssec:model_study`, l.380 on): it describes D1 and D2 only.
  D3–D6 are not model changes on C_gravity_turn: D3 modifies B_gravity_turn, D4 C_bilinear_tangent,
  D6 B_peg_new. The section's title "Model Study" and its "takes Ascent Case C with the gravity
  turn" framing need rethinking; its figure `arch_variables_D` and Eq. `model_study_vector` cover
  D1/D2 only.
- Chapter 5 overview (l.181, l.188, table l.209–210): "Ascent Case D re-flies one o…" and
  "Changed only in Ascent Case D" for rotation and atmosphere; the fairing rule and the load
  and floor limits are now also changed in Case D.
- Chapter 5 l.148: the sentence on loads in §3.1 above.
- Chapter 5 variable tables and Eq. `indirect_vector`: γ_p is not searched for a steered first
  stage; C_cpr's c1 = [θ_0, θ̇]; D3 adds δ_2; D2 and D5 have their own γ_p range and coast bound.
- Chapter 5 search bounds table (`tab:search_bounds`, l.473 on): γ_p lower bound 1.45 rad;
  D2/D5's 1.35–1.45 rad and 4 000 s; δ_2 ∈ [−45°, 0°]; θ_0 ∈ [45°, 89°].
- Chapter 4 (guidance), the CPR law: one pitch rate for the whole burn, no clamp at horizontal,
  θ_0 as a constant.
- Chapter 6: any text or table about five seeds per case, seed spread, or the batch-1 C/D
  values is about batch 1.
