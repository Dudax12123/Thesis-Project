# Why the swarm stops short, and where the refinement's ~2 t comes from — draft conclusions

2026-10-29 (session 452fac4f). Every result is stored in `Tese/src/Output/pso_theories_20261028/`
(gitignored): the per-run archives, `test_A/E/F.json`, `pmp_swarms.json`, the launcher logs and the
scripts in `scripts/`. All flights use the current code (launch-site rotation, `"cycle"` refresh,
the matrix BASELINE). The only code change is in the working tree, uncommitted: the
`PSO_*VARIANT/NEIGHB_*` settings and `INDIRECT_PMP_COSTATE_PARAM`. Their defaults are
byte-identical to before (ring, box), and the tests pass, 299 passed and 5 skipped.

The question: the pmp_baseline swarm point is 20 432.4 kg and refines to 22 649.0 kg. gt_baseline
is 21 010.4 kg and refines to 22 069.8 kg. Why does the swarm stop short, and what is the gap made
of?

## 1. The headline: most of the refinement's gain is coast length, not steering

**Test D**: refine both cases with the coast capped at a series of bounds. The cap is the only
change between rows.

| Coast cap | gt refined | PMP refined (coast flown) | PMP − gt |
|---|---|---|---|
| 294.4 s | 20 229.3 kg | 20 600.6 kg (294 s) | +371 kg |
| 538 s | 21 010.9 kg | — | — |
| 600 s | — | 21 448.9 kg (552 s) | +438 kg |
| 1 000 s | 21 571.1 kg | 22 014.7 kg (930 s) | +444 kg |
| 1 500 s | 21 868.5 kg | 22 404.5 kg (1 400 s) | +536 kg |
| 2 000 s | 22 069.8 kg | 22 649.0 kg (1 823 s), as archived | +579 kg |

- At its own coast, each swarm point was already close to the local optimum. gt is 0.5 kg away at
  538 s. The PMP is 168 kg away at 294 s.
- About 2.05 t of the PMP's gain, and about 1.06 t of gt's, comes from coasting longer. The costate
  steering adds 370–580 kg over the gravity turn, growing with the coast.
- So the refinement does not repair the swarm's steering. It moves the solution along a family of
  extremals parameterised by coast length, until the coast reaches its bound.

## 2. Why the swarm does not lengthen the coast

**Test A**: the width of the valley around each refined gt point, scanning one variable at a time,
measured as a fraction of that variable's PSO box.

| ΔJ′ tolerance 0.01 | Coast | Burn % | Coast start % | γ_p |
|---|---|---|---|---|
| at 538 s | 8e-5 | 1e-5 | 1.3e-5 | 8.5e-6 |
| at 2 000 s | 5e-4 | 2e-6 | 2.5e-6 | 1.3e-5 |

- The feasible volume is about 1e-20 of the box. At ΔJ′ 0.001, three of the four widths are below
  1e-6.
- The whole reward for coasting from 538 s to 2 000 s is ΔJ′ 0.0114, about 1 t. A velocity miss of
  a few m/s costs more than that through the penalty weights.
- So the swarm sees a reward that is small, at the end of a ridge that gets thinner as it goes. It
  settles where it first meets the feasible ridge: 240–350 s for every PMP seed, 280–660 s for gt.

**Test B**: gt with the coast pinned at 2 000 s, ring topology, 100×250, five seeds.
- Every seed finds the right shape: γ_p 1.5407, a burn of about 76 % and a coast start of about
  99 %.
- Only seed 42 is nearly feasible: 22 073 kg, J′ 0.7678, periapsis 498.5 km. The other four miss
  velocity by 8–98 m/s, with periapses of 158–402 km and J′ of 0.97–2.14.
- So even when placed in the right region, the swarm cannot land on a feasible band about 2e-6
  wide in the burn variables. Two failures stack: no incentive to explore the coast, and no
  precision once there. A swarm cannot fix the second; a local solver can, which is what the
  refinement is.

## 3. Theories ruled out

- **F, the bound handling.** pagmo clips an out-of-bound particle onto the bound and does not
  re-randomise it. Both topologies sit exactly on a toy problem's bound optimum. Whatever stops
  the coast, it is not that the optimum lies on a bound.
- **Topology (global best against ring), at 250×1000 for the PMP and 100×250 for gt, five seeds
  each:**

  | Run | Mean | sd | Range | Coasts |
  |---|---|---|---|---|
  | PMP, ring | 20 395 kg | 299 kg | 20 087–20 784 kg | 273–355 s |
  | PMP, global best | 18 244 kg (4 seeds) | 1 396 kg | 17 011–20 246 kg | 240–306 s |
  | gt, ring | 20 521 kg | 442 kg | — | 283–656 s |
  | gt, global best | 18 635 kg | 1 326 kg | — | 151–278 s |

  - Seed 42 of the PMP's global-best runs collapsed: Stage 2 never burns, J′ is 78.5, and the
    swarm made no progress for its whole run.
  - Global best is about 2 t worse on both cases, scatters more, and coasts shorter. Every run
    froze, with improvement over the final generations of 1e-6 or less.
  - The ring, which is the current setting, is the right one. Neither topology explores the long
    coast.

## 4. The costate parameterisation (angle form), one seed

The PMP's swarm, seed 3, ring, 250×1000, coast at most 2 000 s, with the two forms compared:

| Form | Propellant | J′ | Coast | Burn % | Coast start % | γ_p |
|---|---|---|---|---|---|---|
| Box, 3 costates | 20 180.7 kg | 0.7891 | 289 s | 78.22 | 91.00 | 1.5451 |
| Angles, 2 | 20 788.9 kg | 0.7813 | 447 s | 77.57 | 86.13 | 1.5432 |

- The angle form found +608 kg and a 55 % longer coast. This is one seed, inside the ring's
  seed-to-seed sd of 299 kg, so it suggests an effect but does not prove one.
- **Caveat:** the angle form's champion sits on a bound. The azimuth a = π exactly, the seam of a
  periodic variable that pagmo treats as a hard bound, which gives λ_γ = 0. The direction it
  found is (λ_v, λ_γ) ≈ (−1, 0), not the refined extremal's.
- **Where the refined extremal is, in costate space.** Its direction is (λ_r, λ_v, λ_γ) ≈ (−1e-5,
  −0.008, −1.000), almost pure λ_γ.
  - The 750×1500 start the refinement used is (−0.33, −0.99), already λ_γ-dominated.
  - Every 250×1000 swarm point in this batch has |λ_v| between 0.23 and 1.0.
  - Flown Stage-2 α of the refined extremal: it swings between −8° and +8° (mean |α| 6.7°). The
    swarm points mostly steer negative, with excursions to −11° to −43°.
  - So the costate-scaling issue noted on 2026-09-19 is visible here too. The useful directions
    are a narrow cone around λ_γ, and a uniform box over [−1, 1]³ puts little of its volume there.
    That is an inference, not a measured result.

**Five seeds (2026-10-29, `costate_angles/seed_{1,2,3,4,42}`, same settings):**

| Seed | Box, 3 costates | Angles, 2 | Difference | Coast, box → angles |
|---|---|---|---|---|
| 1 | 20 296.7 kg | 20 580.1 kg | +283 kg | 273 → 306 s |
| 2 | 20 784.3 kg | 20 682.4 kg | −102 kg | 355 → 330 s |
| 3 | 20 180.7 kg | 20 788.9 kg | +608 kg | 289 → 447 s |
| 4 | 20 628.2 kg | 20 382.8 kg | −245 kg | 315 → 287 s |
| 42 | 20 086.5 kg | 20 276.4 kg | +190 kg | 282 → 299 s |
| mean | 20 395 kg | 20 542 kg | +147 ± 335 kg (sd) | |

- The paired difference is not significant (t ≈ 1.0, 4 degrees of freedom). Seed 3's +608 kg was
  the best seed.
- Every angle point still coasts 287–447 s, and every one has λ_r ≈ −0.002, as in the box form.
  The refined extremal has −1e-5.
- The angle form changes how the direction is sampled but not λ_r's scale: λ_r = sin b, and its
  useful range is still about 1e-8 of the box (§4b).

So, to the user's question: the parameterisation is not what holds the swarm back. The costate
that matters is λ_r, and its scaling is the defect (§4b).

## 4b. Seeded on the ridge, with a heavier propellant weight (2026-10-29)

Setup: the user asked for a low-budget swarm kick-started near the ridge, with a heavier weight on
propellant.
- **Swarm:** pmp_baseline, 50×200, seed 3, ring, box form.
- **Start:** the population is spread round the four refined extremals of the 294.4/600/1000/1500 s
  caps (`ridge_centers.json`; the 2 000 s one is left out). It uses the new
  `INDIRECT_PMP_INIT_CENTERS` / `_SPREAD` settings, whose default `None` is the old uniform start.
- **Weight:** `PENALTY_W_J` = 1, 10 or 100.
- **Output:** `ridge_seeded/`; launchers `launcher_ridge{,2,3}.py`.

| Round | Spread / `PSO_VMAX` | Weights | Result |
|---|---|---|---|
| 1 | 1e-3 / 0.5 (default) | 1, 10, 100 | champion = the 1 400 s centre, unchanged in 10 000 flights; the swarm scattered over the box in generation 1 (avg_dist 0.75) |
| 2 | 1e-3 / 1e-3, 1e-2 | 1, 10, 100 | same: unchanged |
| 3 | 1e-5, 1e-6 / 10× spread | 1, 10 | same: unchanged; even at 1e-6 the perturbed particles average J′ 8–35 |
| control | uniform / 0.5 | 10 | 48 973 kg, but no orbit: 4 003 m/s, periapsis −4 961 km. The heavier weight buys propellant by abandoning the orbit |

**Test G** (`test_G.json`) explains the stall. It shifts one variable at a time at the 1 400 s
point and measures |ΔJ′|:

| Shift (fraction of box) | λ_r | λ_v | burn % | coast start % | γ_p | coast | λ_γ |
|---|---|---|---|---|---|---|---|
| 1e-7 | 2.7 | 2.8e-3 | 5.9e-4 | 4.7e-4 | 3.6e-5 | 5.7e-6 | 2.6e-6 |
| 1e-6 | 28 | 2.9e-2 | 6.3e-3 | 5.1e-3 | 1.6e-3 | 5.7e-5 | 2.6e-5 |
| 1e-5 | crash | 0.30 | 6.3e-2 | 5.1e-2 | 1.7e-2 | 6.2e-4 | 4.2e-4 |

- The whole remaining gain along the ridge, 1 400 → 1 823 s, is ΔJ′ 0.0027.
- λ_r sits at −1.1e-5 in a [−1, 1] box. Its useful range is about 1e-8 of the box, and J′ is 1e3
  times more sensitive to it than to λ_v and 1e6 times more than to λ_γ or the coast.
- So any particle that moves λ_r by more than about 1e-8 of its box loses more than the coast can
  give back. This is the costate-scaling defect of 2026-09-19, now measured. It is a property of
  the box, not of the topology, the budget or the weight.
- **Possible fix, untested:** scale λ_r's box to its physical size, for example ±1e-4, or
  non-dimensionalise the costates before the swarm sees them.

## 4c. Tuning the PSO itself: bounds, restarts, penalty shape, weights (2026-10-29)

The user's constraint: one method for every law, the PSO, tuned. All arms are pmp_baseline at
100×500, seed 3, ring, uniform start, unless stated. Directories are under
`Output/pso_theories_20261028/`.

- **Rescaled costate box** (`costate_rescale/`): uniform starts, 100×500, coast [0, 2 000] s.

  | Box | Result |
  |---|---|
  | Original ±1 | 19 746 kg, J′ 1.88 |
  | λ_r ±1e-4 | no orbit (J′ 12.6) |
  | λ_r ±1e-4, λ_v ±0.05 ("rv") | 20 381 kg, coast 268 s |

  Seeded on the ridge, all four rescaled runs still never left their centre.
- **Settle-and-restart** round the champion, `PENALTY_W_J` = 3 after the first restart
  (`restart/`). Phase 0 improved until generation 350. Six restarts at spread 1e-4–3e-3 never
  improved the champion: 20 268 kg, coast 248 s. The champion's λ_v was −0.0497, close to the
  ±0.05 bound.
- **Quadratic penalties and the rising weight schedule** (`penalty/`, coast [0, 2 000] s).
  - PMP rv: +5 to +38 kg, within seed scatter. Both together missed the orbit (−4.8 m/s,
    periapsis 482 km).
  - gt (100×250): −212 to −725 kg.
  - Every coast stayed 205–323 s. Even the schedule's first stage, with the orbit weights at
    0.01×, did not go to a longer coast.
- **Coast bound [1 500, 3 500] s** (`coast_lb_1500/`):

  | Arm | Propellant | Coast | Orbit |
  |---|---|---|---|
  | PMP, original box | 18 618 kg | 1 528 s | missed, periapsis 361 km |
  | **PMP, rv box** | **22 113 kg** | **1 502 s** | +8.2 m/s, periapsis 500.1 km, lowest 68 km |
  | PMP, rv box + restarts | 9 261 kg | 1 500 s | circular |
  | gt | 13 427 kg | — | **invalid**: flies underground |

  - The rv-box result is 290 kg short of the refined point at 1 400 s and about 1.7 t above every
    swarm point coasting at most 2 000 s.
  - But every PMP arm sits on the lower bound. The swarm still takes the shortest coast it is
    allowed, so the bound sets the coast; the swarm does not find it.
- **Heavier propellant weight with that bound** (rv box): weights 2 and 3 give exactly the
  weight-1 point. Weight 5 coasts 1 988 s but has 21 039 kg and misses by −16.8 m/s. Weight 10
  has 22 181 kg by missing by −27.9 m/s. A heavier weight buys propellant with orbit accuracy;
  it does not move the swarm along the ridge.
- **The crash-detection hole** the gt arm exposed (not fixed; the user's decision).
  - Stage 1's ground event fires only below R_E − 1 km.
  - The coast solver's Stage-2 `_event_crash` (direction −1) catches only a downward crossing of
    the surface, so a Stage 2 that starts below the surface is never flagged.
  - The arm's γ_p 1.5044 staged it at −0.2 km. It then flew through the Earth's interior, down to
    −4 662 km, into a "circular" 500 km orbit.
  - The normal runs never went there: their lowest points are 59–100 km. Whether the PMP solver
    has the same gap is not checked.
- **The same weights at 250×1000** (`coast_lb_1500_250x1000/`, 3.7 h each, P-cores):

  | Weight | Propellant | Coast | Velocity error | Periapsis | Burn % / coast start % |
  |---|---|---|---|---|---|
  | 1, 2, 3 | 22 206.8 kg | 1 500.0 s (on the bound) | +1.0 m/s | 500.0 km | 76.04 / 98.39 |
  | 5 | 22 266.3 kg | 1 500.0 s | −6.4 m/s | 477 km | 75.97 / 98.46 |
  | 10 | 23 042.1 kg | 2 207.6 s | −46.7 m/s | 334 km | 75.14 / 99.24 |

  - At weights 1–3, the larger budget only tightened the point at the bound: from +8.2 to
    +1.0 m/s, and +94 kg. The coast did not climb.
  - That point is about 200–250 kg below the refined ridge at the same coast, which lies between
    22 404 kg at 1 400 s and 22 649 kg at 1 823 s.
  - Weights 5 and 10 again buy propellant with orbit error. Weight 10's long coast comes with a
    47 m/s miss.
  - The 100×500 weight-5 run (1 988 s, 21 039 kg) burned 77.30 %, against about 75.6 % on the
    refined ridge at that coast. It reached the long coast with the wrong burn split, and the
    missing 17 m/s is the cost of that.

- **Why the coast does not move: tests H and H2** (`test_H.json`, `test_H2.json`). At the 1 400 s
  refined point, each variable's valley width (ΔJ′ 0.001) is compared with the ridge's slope,
  from the refined points at 930 s and 1 823 s. The result is how many valley widths each
  variable must move for a 10 s longer coast.

  | Variable | Width | Widths per 10 s, coast a free duration (H) | Coast slaved to the burn (H2) |
  |---|---|---|---|
  | coast | 0.035 s | 283 | — |
  | burn % / coast start % | 1.7e-5 / 2.1e-5 | 443 / 950 | — |
  | first burn t1 (s) | 0.06 ms | 464 | 372 |
  | final burn t3 (s) | 0.011 s | 4.8 | 23 |
  | γ_p | 4e-8 rad | 680 | 413 |
  | λ_v | 1.4e-7 | 61 | 99 |
  | λ_r, λ_γ | — | ≈ 0 | ≈ 0 |

  - A 10 s coast step with everything else fixed costs ΔJ′ +0.37. Along the ridge, 10 s gains
    −7.9e-5, about 4 700 times less.
  - In H2 the coast is chosen best for each perturbation, emulating an apoapsis- or
    altitude-ended coast. The other widths change only by a factor of 1.2–1.6.
  - So it is not the coast that pins the trajectory. It is the first-burn end state
    (t1, γ_p, λ_v), which sets the final orbit with extreme sensitivity, and more so the longer
    the coast it is carried through (test A: the burn widths shrink from 1e-5 to 2e-6 between
    538 s and 2 000 s).
  - Moving along the ridge means moving t1, γ_p and λ_v together in fixed ratios, by hundreds of
    widths each. A PSO step, whose random factors differ per dimension, does not do that.
  - Re-expressing burn % and coast start % in seconds, or ending the coast on an event, does not
    remove the coupling. Only a coordinate along the ridge itself would, and that needs the ridge
    to be known first.

So far, of everything tuned, only the bounds moved the result: the costate box and a coast lower
bound. Topology, budget, restarts, angle form, penalty shape, the penalty schedule and the
propellant weight did not.

## 5. A finding about the thesis's comparison itself (test E)

The 750×1500 seed-3 swarm point the thesis quotes as the start of the refinement was flown at
`29e0bf5`, before `EARTH_ROTATION_MODEL = "launch_site"`. Re-flown under the current model, it
misses the orbit: 495.09 km, +36 m/s, γ 0.77°, J′ 10.0 against the archived 0.78. Its
propellant, a function of burn time only, is unchanged. So "swarm point 20 432.4 kg → refined
22 649.0 kg" compares a point under one rotation model with a refinement under another. Flag
T66.

## Summary

1. The refinement's ~2 t is mostly coast length: the PMP gains 2.05 t from coast and about
   0.17 t from polishing at a fixed coast. gt's 1.06 t is all coast. The costates are worth
   0.37–0.58 t over the gravity turn.
2. The swarm does not explore longer coasts. The reward is about 1 t, ΔJ′ ≈ 0.011, smaller than
   the penalties of the misses on the way, and the ridge thins as the coast grows.
3. Even placed on the long coast, PSO cannot hit the feasible band, about 2e-6 of the box in the
   burn variables. That is a local-solver job.
4. Topology: the ring is right. Global best is about 2 t worse and collapsed once in five.
5. The costate parameterisation (angle form) does not matter significantly: +147 ± 335 kg over
   five seeds.
6. The cause, test G: J′ is about 1e3 times more sensitive to λ_r than to any other variable.
   λ_r's useful range is about 1e-8 of its [−1, 1] box. So even a swarm started on the ridge,
   with any propellant weight or speed limit, never makes one improving step (§4b). Rescaling
   λ_r is the untested fix.
7. The thesis's "swarm → refined" pair crosses two rotation models (T66).

**Not done / possible next steps:** a λ_r box rescaled to its physical size (for example
±1e-4), or costates non-dimensionalised before the swarm, tested seeded on the ridge and from a
uniform start. Neither the thesis nor the matrix changes until the user decides.
