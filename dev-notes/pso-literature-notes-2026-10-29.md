# PSO in the literature: what each reference says about its limits, and a Pontani-based plan

2026-10-29 (session 452fac4f). Companion to `pso-theories-conclusions-2026-10-29.md`.

**Status of each source:**
- **Read in full:** Pontani 2014, from `Desktop/Tese/References/Optimization/1-s2.0-S0094576513003676-main.pdf`.
- **Read from the arXiv HTML** (ar5iv 2302.04128): Hecht & Botta 2023, §1–4 verbatim. §5 and the end of §4.2.2 came only as a summary.
- **Grepped from the local PDF:** Morgado, Marta & Gil 2022.
- **Search snippets only:** everything else. Those entries are marked *[not read]* and must be checked before the thesis cites them for anything specific.

## 1. Pontani 2014, *PSO of ascent trajectories of multistage launch vehicles* (`pontani2014particle`)

**Problem.** A three-stage air-launched rocket (Muralm), 3-D, four arcs: stage 1, stage 2, a coast, stage 3. The objective is J = t_f − t_3, the upper-stage burn time (Eq. 20).

**How it is set up for the PSO:**
- **The swarm objective has J ≡ 0** (§3.4, below Eq. 52). The swarm minimises only Σ ηᵣ|lᵣ(χ)| over the boundary conditions and the optimality conditions. The burn time is not in the objective; its optimality comes from enforcing the necessary conditions, the Hamiltonian conditions included.
  *Ours does the opposite:* J′ = burn fraction plus penalties, with the transversality only as one weighted penalty.
- **Seven unknowns:** γ(0), ζ(0), three initial costates, Δt_C and Δt_T (§3.5).
  - Every one is governed by a condition. The free initial direction (γ(0), ζ(0)) is governed by λ₃(0) = λ₅(0) = 0 (Eq. 29). The durations are governed by the Hamiltonian conditions (Eqs. 32–33).
  - So the optimum is a root of the conditions, not a trade between objective and penalty.
- **Constraint reduction (§3.3, Eqs. 47–50).** J is scaled by an arbitrary k_J > 0, which merges the two Hamiltonian conditions into H₃,fin − H₄,ini + H₄,fin = 0 plus the inequality H₄,fin < 0.
  - Stated reason: "equality constraints can be challenging to treat"; if the number of unknowns exceeds the number of equalities, "the exploration capability of the PSO algorithm improves" (tests in refs. 23, 24).
  - The merged condition is homogeneous in λ. The thrust direction depends only on ratios of λ, so the costates can be searched in an arbitrary symmetric interval, [−1, 1].
- **Canonical units:** DU = R_E, TU = 806.8 s, μ = 1 (§4). Penalty weights η₁ = 10 on the radius and 1 on the rest, with |·| penalties (Eq. 52). The inequality gets a "fictitious infinite value", i.e. a death penalty.
- **Problem-specific bounds:** γ(0) 10–60°, ζ(0) −60–60°, coast 60–300 s, burn 30–135 s.
- **Settings:** a basic PSO with N = 100 and N_IT = 300. "About 250 iterations were needed to identify the correct solution"; the remainder refined it. 290 min in MATLAB.
- **Result accuracy:** e = 3e-8, i = 45.00°, Ω = 30.00°. The PSO alone reaches the orbit with no local refinement.

**What it says about PSO limitations:**
- The population must grow with the number of unknowns to keep exploring (§1), so the unknowns should be reduced through the necessary conditions first.
- Equality constraints "narrow considerably the search space", and m equalities remove m degrees of freedom (§3.4). Inequalities are "less problematic".
- PSO is computationally expensive compared with gradient methods (§1, ref. 20).
- It names alternatives to penalties without using them: feasibility-preserving schemes, and feasible/infeasible separation (refs. 31, 32).

**How this maps onto our measurements:**
- Our swarm trades a burn reward against penalties. The coast reward (ΔJ′ ≈ 0.011) is smaller than the cost of small misses, so the swarm settles short. That trade does not exist in Pontani's formulation.
- **Our costates are in SI units.** In canonical units the refined `pmp_baseline` extremal's costates are comparable instead of five orders apart:
  - λ_r·DU = −1.052e-5 × 6.378e6 ≈ −67
  - λ_v·VU = −0.00782 × 7 905 ≈ −62
  - λ_γ = −1

  The λ_r outlier of test G is a units artefact, which Pontani's canonical units avoid.

## 2. Pontani & Conway 2014, *indirect swarming method*, JOTA 162 (`pontani2014indirectswarming`) *[not read]*

- Abstract: the PSO searches the initial adjoints, avoids the drawbacks of heuristic methods and needs no starting guess.
- Hecht & Botta (§1) say this line of work was limited to planar minimum-time two-body transfers by the "extreme sensitivity of the final boundary condition residuals" to costate perturbations. That is the same sensitivity as our test G, but it is second-hand; check it in the paper itself.
- Hecht & Botta also note that Pontani & Conway used "the sum of the absolute value" of the residuals, where Hecht & Botta use the squared sum.

## 3. Hecht & Botta 2023, *PSO-based co-state initialization for low-thrust minimum-fuel*, Acta Astronautica 211 (`hecht2023pso`)

**Formulation:**
- **Unknowns:** the seven initial costates (λ_r 3, λ_v 3, λ_m). The flight time is fixed and the times are not searched.
- **Objective (Eq. 28):** J_PSO = eᵀWe, a weighted squared residual with W = diag(10, 10, 10, 1, 1, 1, 1). The residual e = [r − r_f, v − v_f, λ_m(t_f)] includes the transversality λ_m(t_f) = 0.
- **The fuel cost is not in the PSO objective.** The PSO solves only the smooth minimum-energy problem (ε = 1). There is no penalty term.
- **Units:** non-dimensional dynamics (LU, TU, VU; mass in initial-mass units). No costate normalisation.
- **Bounds:** sampling box λ_r ±40, λ_v ±2, λ_m 0–2; search limits ±100, ±10, 0–10.
- **PSO:** MATLAB defaults with an adaptive neighbourhood (minimum fraction 0.05). Stops at 1e-6 improvement over 50 iterations, or 30 min. Swarms of 250 to 5 000, 100 trials each.

**Its continuation, compared with ours:**

| | Hecht & Botta | Our refinement (`dev-notes/pmp_swarm_polish.py`) |
|---|---|---|
| What is continued | a **problem** parameter, ε (energy → fuel, Eq. 7): the problem is deformed from smooth to bang-bang | a **decision** parameter, γ_p: the problem is fixed, and the solver walks along a one-parameter family of its extremals |
| Why | the target problem (bang-bang) has a tiny convergence radius; ε = 1 is smooth and easy | no costate condition governs γ_p (Stage 1 is an open-loop gravity turn), so the conditions alone leave a family |
| Schedule | ε_j = (j² − 1)/(N² − 1), N = 25, fixed, steps shrinking towards ε = 0 (Eq. 33) | ±0.0005 rad steps both ways from the fixed-γ_p extremal, until the γ_p bound or a failure |
| Solver per step | single shooting, NLsolve.jl trust region, STM Jacobian | `least_squares` Levenberg–Marquardt, finite-difference Jacobian, on the square system {alt, vel, fpa, H_coast_end, H_burn1_end − H_last_burn_start} in [costate angles a, b; D1, Dc, D3] |
| Warm start | previous ε (implied) | previous γ_p's converged point |
| Selection | none: ε = 0 is the answer | keep the best propellant along γ_p, i.e. a 1-D outer optimisation |
| Switching | exact, by event location with an STM jump matrix | a pinned coast replaces H_coast_end with the one-sided check |
| Failure noted | a stalled shooting at a rank-deficient Jacobian (a PSO minimum that is not a root) | "a golden-section search failed: its jumps leave the extremal family's basin" |

- **What the two share:** in both, the PSO only supplies a point in the basin and a Newton-type root solver does the rest. Neither asks the PSO to hit the optimum precisely.
- **What the comparison shows:** Hecht & Botta's PSO objective is the conditions alone, as in Pontani. Ours mixes in the cost.

**What it says about PSO and indirect limitations:**
- **Indirect shooting:** convergence is "typically not guaranteed" and "highly dependent on" the initial costates. The costates are "abstract quantities with no clear physical significance". "The convergence radius of indirect shooting methods is often very small".
- **Direct methods** are much less sensitive to the guess.
- **PSO, small swarms:** "premature convergence of the PSO algorithm" (§4.1.2).
- **PSO, large swarms:** at 5 000 particles most runs did not converge within 30 min. In scenario 2, larger swarms gave a lower success rate ("counter-intuitive", §4.2.2).
- **Success rate per trial:** 22–64 % in scenario 1, 67–86 % in scenario 2. Several distinct minimum-fuel solutions were found (six and three).
- **Local minima of J_PSO** (Eq. 42) occur where ∂e/∂λ is rank-deficient and We lies in its null space. There a Newton or trust-region update makes "little to no improvement".
- **Position residuals:** shooting was "most sensitive to large residuals in the final position", which is why W puts 10 on position. That matches our test H: the first-burn end state pins the orbit.
- **Second-order checks** are needed, because a TPBVP solution only satisfies first-order conditions.
- **Integration error near switches** can "severely restrict the convergence of a shooting algorithm".
- **Continuation** is said to widen the convergence radius, but this is qualitative and not measured.

## 4. Morgado, Marta & Gil 2022, SMO 65:192 (local PDF `References/Important/2022_Morgado+Marta+Gil_SMO.pdf`; the bib key `Artigo_Paulo_Gil` is the 2016 conference version)

Our `indirect_pmp` formulation comes from this paper.
- **Unknowns:** (λ_h, λ_V, λ_γ, coast duration, coast start, last-stage duration, γ_p).
- **Solver:** pagmo's PSO with default settings.
- **Penalties:** static, for the trajectory constraints and the transversality. The coast and burn times "are included in the objective function and their optimal value is obtained through the PSO algorithm". So they are optimised through J, not through Hamiltonian conditions, unlike Pontani.
- **Budgets:** 250 × 1 000 to start, judged excessive ("convergence ... after 500 iterations"). Then 100 particles × 250 iterations inside the GA.
- **Their convergence test is loose:** 0.1 % on altitude and velocity, and 0.0175 rad on the FPA. Optimality is not checked.

What it says about limitations:
- Gradient methods need C¹ functions and converge to the nearest local optimum.
- Indirect methods need a hard initialisation, and PSO is used to remove it.
- The global optimum is "hard to find due to the large number of variables and constraints and the presence of multiple local minima".
- **Consequence for us:** the formulation we inherited is the one that puts the cost J inside the PSO objective with static penalties. Our tests show exactly that trade failing.

**Full reading (§4.1, §5, §6, Tables 6, 7, 9, 13, 16; 2026-10-29).**
- **Objective (Eq. 39):** J′ = J + Σ s_c |x_c,f − x_c*| + s₄ |H_f^last + H_f^coast − H_0^last| + C.
  - The transversality is Pontani's merged condition (Eq. 38), with H_f^last < 0.
  - C is a crash or constraint penalty (Eq. 40).
  - **The weights s_c are not given** in the text. Ours are 100/100/10/10.
- **How they handle convergence:** no specific mechanism, only settings.
  - pyGMO defaults (c₁ = c₂ = 2.05, w = 0.7298, max_vel 0.5).
  - Start large (250×1000) and cut to 100×250 once the history flattens ("convergence was
    obtained relatively quickly, after 500 iterations").
  - Narrow the bounds with prior knowledge: pitch 1.54–1.57 rad; for the Electron case a coast
    of 500–3 000 s and last-stage burn 70–95 %.
  - An early stop at 0.1 % altitude and velocity and 0.0175 rad FPA, then one longer run for the
    final design.
  - No local refinement, no repeated seeds, and no check that the result is an extremal.
- **Their results show the same costate scale as our unrefined swarm points.**
  - Proton-K: λ_h −1.97e-3, λ_V −0.915, λ_γ −0.996.
  - Electron: λ_h −0.99e-3 and −1.10e-3, λ_V −0.758 and **+0.999**, λ_γ ≈ −1.
  - Our refined extremals have λ_r ≈ −1e-5 and λ_v ≈ −0.008 in the same units, while our swarm
    points have λ_r ≈ −0.002. So their published optima carry our swarm's signature, with the sign
    of λ_V differing between two near-identical designs. They are probably not extremals either.
- **Their coasts follow the bounds.**
  - Proton-K, coast bound 0–2 000 s: 349 s, coast start 90.56 %, like our short-coast swarm points.
  - Electron, coast bound **500**–3 000 s: 2 345–2 637 s, coast start 98.7–99.2 %, like our refined
    long-coast structure.
  - The long coast appears when the lower bound excludes the short ones, which is what our
    [1 500, 3 500] s test found.
  - The Electron last-stage burn sits on its bound in the reserve case (95.0 %) and near 100 %
    without the reserve, so propellant optimality is barely exercised there.

## 5. Lu, Griffin, Dukeman & Chavez 2008, *rapid optimal multiburn ascent planning* (`lu2008rapid`) *[not read in this session]*

- An indirect multiburn ascent method with a coast arc. Background for how the coast's optimality conditions are posed.
- Nothing on PSO.

## 6. Constraint handling in the PSO (not in the thesis bibliography)

- **pagmo `cstrs_self_adaptive`** (Farmani & Wright) ([pagmo docs](https://esa.github.io/pagmo2/docs/cpp/algorithms/cstrs_self_adaptive.html), [tutorial](https://esa.github.io/pygmo/tutorials/self_adaptive_penalty.html)).
  - It normalises each constraint's violation by its largest value in the population and penalises using the best, worst and highest-objective individuals.
  - It needs no tuning and works without a feasible starting point (tutorial).
  - **Being tested** (`Output/pso_theories_20261028/self_adaptive/`).
  - Limitation found here: one crashed particle scored 1e20 would make every other particle look feasible, so crashes are capped.
- **ε-constrained PSO**, Takahama & Sakai ([Springer](https://link.springer.com/chapter/10.1007/978-3-642-00619-7_3)) *[not read]*.
  - Particles are compared by violation first and objective second, with a level ε that tightens over the run.
  - The authors single out equality constraints and very small feasible regions as the hard case they target.
- **Adaptive relaxation of equality constraints** for swarms ([arXiv cs/0505068](https://arxiv.org/pdf/cs/0505068)) *[not read]*: |h| ≤ ε with a shrinking ε.
- **Surveys** *[not read]*: Rezaee Jordehi 2015 (Neural Computing & Applications), Coello 2002. The general point, from the snippets: penalty methods depend on their weights, and equality constraints are the hard case.

## 7. Plan: a Pontani-style formulation inside the same PSO

The aim: a swarm objective with **no cost term**, whose global minimum (zero) **is** the optimum, in units where no variable is an outlier. Every step stays a pure PSO.

1. **Canonical units for the costates** (DU = R_E, VU = √(μ/R_E), TU = DU/VU).
   - Search λ̃ = (λ_r·DU, λ_v·VU, λ_γ) in a symmetric box. The refined extremal is ≈ (−67, −62, −1), a 45° direction instead of a needle.
   - A one-off map, not a fit to the optima, so it carries over to any mission.
   - *Check:* re-run test G's sensitivities in λ̃; the outlier should be gone.
2. **Close the system with a γ_p condition.**
   - γ_p is the one unknown no condition governs, which is why the refinement needs the outer continuation.
   - Stage 1 is fixed given γ_p, so its first-order condition is λ(t_ign)ᵀ ∂x(t_ign)/∂γ_p = 0 over (r, v, γ). λ_s = 0 and the mass does not depend on γ_p, as in Pontani's Eq. 29 for the free initial direction.
   - ∂x/∂γ_p costs two extra Stage-1 flights per particle, or a table over γ_p, since Stage 1 does not depend on the costates.
   - *Check first:* at the refined extremals (best along γ_p) this residual should be ≈ 0, and at the fixed-γ_p extremals it should not be. If that fails, the condition is wrong and the step stops there.
3. **Swarm objective = residuals only.** Three orbit conditions, H_coast_end = 0, H_burn1_end − H_last_burn_start = 0 and the γ_p condition (six equalities), plus H_burn_end < 0 as a death-penalty inequality.
   - No J, as Pontani and Hecht & Botta do. Absolute values with Pontani's weights (10 on radius), or squared with Hecht & Botta's.
   - Either the existing penalty path or `cstrs_self_adaptive`, depending on what the current test shows.
   - Six unknowns (two costate directions plus the scale, coast, burn, coast start, γ_p) against six equalities is square. That is Pontani's count (seven against six plus one), but at the edge of his "more unknowns than equalities" advice. If it explores badly, merge the two duration conditions with a k_J scaling as in his Eq. 50.
4. **Bounds from physics, not from our optima:** costates ±1 in canonical units; coast, burn and γ_p ranges as wide as the vehicle allows; the coast cap stays the user's choice (2 000 s).
5. **Test** on `pmp_baseline` at 100×500, seed 3, against today's controls (20 381 kg rescaled box; 22 206.8 kg with the coast bound at 250×1000), then five seeds, then `pmp_vacuum` and `pmp_norot`.
   - Success means the swarm's point satisfies the conditions to the refinement's tolerance and matches 22 649 kg.
6. **Thesis impact if adopted:** Chapter 3 or 5 would describe the swarm as solving the necessary conditions (Pontani), not minimising a penalised cost (Morgado). The refinement would then become a polish rather than a 2 t correction.

### 7a. First checks of the plan, 2026-10-29 (`Output/pso_theories_20261028/test_I.json`, `test_I.log`)

- **Step 1, canonical units: confirmed.** At the refined `pmp_baseline` extremal the canonical
  costates are (−0.735, −0.678, −0.011).
  - |ΔJ′| for a shift of 1e-6 of a ±1 box: λ̃_r 2.3e-4, λ̃_v 2.0e-4, λ̃_γ 4.0e-3.
  - Test G in SI units gave λ_r 28 and λ_v 0.029. The worst costate sensitivity falls about
    7 000×, to the level of burn % (6.3e-3) and coast start % (5.1e-3).
  - The outlier was a units artefact.
- **Step 2, the γ_p condition: not met at any refined extremal.** g_n = λ(t_ign)·∂x/∂γ_p
  (normalised) is +0.35 to +0.63 at all eight: the three Chapter 6 references and five 3 500 s-cap
  seeds of `pmp_baseline`.
  - The neighbouring extremals explain it. At γ_p* + 1 mrad the propellant is lower
    (baseline 22 405 kg, coast 1 402 s; norot 19 109 kg; vacuum 24 389 kg) and g_n has the same
    sign.
  - At γ_p* − 1, −2 and −4 mrad the LM never converges: the coast would grow past its cap.
  - So the propellant rises steadily as γ_p falls and the coast lengthens. **The refined points
    are not stationary in γ_p.** They are where the γ_p continuation stopped converging, just
    short of the coast cap.
  - Consistent with this, the five 3 500 s-cap seeds stopped at different coasts (1 620–2 575 s)
    and propellants (22 556–22 826 kg).
  - The sign of g agrees with that direction. The magnitude agrees only to a factor of 3
    (predicted 295 against 891 s/rad of burn for `pmp_baseline`; norot 325 against 865). That
    comparison is weak, because the 1 mrad finite step moves the coast by 420 s.
- **Consequence for the plan.** There is no interior optimum in γ_p, so step 2 as written (close
  the system with g = 0 and a free coast) has no root.
  - The optimum is a **boundary optimum at the coast cap**. This is the same fact as
    "refined, the coast grows to whatever bound is set" (CLAUDE.md, 2026-10-22).
  - The closure consistent with that: pin the coast at the cap (H_coast_end becomes one-sided)
    and require g = 0 on the pinned family. That is five unknowns (two costate angles, D1, D3,
    γ_p) against five equalities (three orbit conditions, H_burn1_end − H_last_burn_start, g).
  - **To check next:** on the pinned family at 2 000 s, does g change sign, and does the
    propellant peak where it does?
- **The swarm's real target.** If the optimum sits on the coast cap, a swarm with the coast as
  a free variable must reach that bound exactly, which is what the coast lower bound helped
  with. Fixing the coast at the cap removes one coupled variable from the search entirely.

- **The coast-pinned check (test J, `scripts/test_J_pinned_family.py`): there is no separate
  pinned family.** At fixed γ_p* (`pmp_baseline`) the coast was pinned past its free value, and the
  4×4 LM (orbit + duration condition, in a, b, D1, D3) was re-solved:

  | Coast pinned at | Converged? | Residual / tolerance |
  |---|---|---|
  | 1 822.8 s (the free value) | yes | — |
  | 1 824.8 s | yes, barely | up to 0.90 |
  | 1 837.8 s | no, stalls after 42 evaluations | 4.9, 3.6, 7.5 |

  H_coast_end stays at about −3e-4 throughout.
  - So at fixed γ_p the orbit conditions admit only one coast. **The extremals form one curve in
    (γ_p, coast) jointly**, which the refinement's γ_p continuation walks.
  - Propellant rises along that curve as the coast lengthens, so the reference optimum is the
    single point where the curve meets the coast cap. There, γ_p is set by the cap and is not
    stationary (g ≠ 0 is expected, as test I found).
  - **Consequence for the swarm.** Pin the coast at the cap and search (costate direction, D1, D3,
    γ_p) with residuals only. The orbit and duration conditions are four equalities in five
    unknowns, but locally the coast fixes γ_p, so the root is expected to be isolated. Fixing the
    coast at the cap removes it from the search. It also removes the "short coast" failure,
    because there is no shorter coast to settle on.
- **The extremal at the cap (tests K and K2, `test_K.json`, `test_K2.json`).**
  - **K: no convergence.** The cap-pinned system was solved directly (4 equations in
    [a, b, D1, D3, γ_p], trust-region least squares, central-difference Jacobian). Two starts per
    reference, γ_p* − 0.4 and − 1.0 mrad. It stalled at 15–50× the tolerance in all cases, and
    up to 10⁴× from the farther start; γ_p barely moved from where it started. This is the
    ill-conditioning of test H again.
  - **K2: the curve traced to the cap.** Free coast, the polish's fixed-γ_p LM, γ_p steps of
    0.05 mrad (one tenth of the polish's), warm-started:

    | Reference | Coast per 0.05 mrad | Propellant per 0.05 mrad | Reaches 2 000 s? | At the cap (interpolated) | Gain over the refined point |
    |---|---|---|---|---|---|
    | `pmp_norot` | +27 s | +11.7 kg | yes, 5 steps | 19 397.6 kg, γ_p 1.539917 | +52.3 kg |
    | `pmp_vacuum` | +12.5 s | +7.3 kg | yes, 2 steps | 24 543.8 kg, γ_p 1.505894 | +7.4 kg |
    | `pmp_baseline` | +23 s | +11.7 kg | **no**: the second step jumps to a 1 177 s coast | ≈ 22 740 kg, extrapolated from 1 step | ≈ +90 kg |

  - So the root at the cap exists, and the curve is smooth and monotone. The refined references
    are 7–90 kg short of their cap optima: the γ_p continuation stops a few tenths of a mrad
    early because its 0.5 mrad step is too coarse for a curve on which the coast moves
    ≈ 500 s per mrad.
  - `pmp_baseline`'s step failure shows the same thing at 0.05 mrad. Continuing in the coast
    itself (pseudo-arclength) would follow the curve better; not tried.
  - **The swarm targets with the coast fixed at 2 000 s** are therefore ≈ 22 740 kg (baseline),
    19 398 kg (norot) and 24 544 kg (vacuum).

- **The cap-pinned swarm (`cap_swarm/`, `pmp_baseline`, 100×500, seed 3, ring, coast
  [2 000, 2 000.001] s).**

  | Arm | Propellant | Miss (v, h) | Burn % / coast start % / γ_p | Final J′ |
  |---|---|---|---|---|
  | A canonical ±1, residuals only (`PENALTY_W_J` 0) | 12 717 kg | −3.4 m/s, 0 m | 86.28 / **100.0** / 1.5600 | 0.048 |
  | B canonical ±1, cost kept | the same point as A | | | |
  | **C SI rescaled box, residuals only** | **22 542 kg** | +2.5 m/s, +884 m | **75.68 / 98.63 / 1.5379** | 0.236 |
  | D canonical, narrowed bounds | 12 974 kg | −5.4 m/s, 0 m | 86.00 (bound) / 100.0 (bound) / 1.5597 | 0.075 |

  - **C reaches the right basin.** This is the first pure-swarm point with the cap extremal's
    structure (target ≈ 22 740 kg, burn ≈ 75.5 %, coast start ≈ 98.5 %, γ_p ≈ 1.5361). It is still
    884 m and 2.5 m/s off, about 200 kg short, and its J′ was flat from generation 401.
  - **The canonical arms fall into a no-final-burn basin** (coast start 100 %, about 10 t worse)
    with λ̃ ≈ (−0.54, −0.58, +0.61). The refined λ̃ is (−0.735, −0.678, −0.011), almost on the
    λ̃_γ = 0 plane.
    - Canonical units move the narrow costate from λ_r to λ_γ (test I: λ̃_γ is the most
      sensitive canonical component). They do not remove it.
    - Coast start ≤ 99.5 % would exclude that basin. Refined values are 98.1–98.9 %.
  - A = B: with the coast pinned, the cost term changes nothing.

### 7b. Self-adaptive constraint handling: failed (`self_adaptive/`, 100×500, seed 3)

| Arm | Propellant | Velocity error | Periapsis | Champion constraints (dh, dv, dg) |
|---|---|---|---|---|
| new bounds, tol 1e-3 | — | −1 435 m/s | −4 295 km | (5e-4, −0.20, −30.3) |
| new bounds, tol 1e-4 | — | −1 325 m/s | −3 994 km | (4e-5, −0.18, −27.0) |
| rescaled box, coast ≤ 2 000 s, tol 1e-3 | — | −5 620 m/s | −6 134 km | (−1e-3, −0.78, −3e-4) |
| original box, coast ≤ 2 000 s, tol 1e-3 | — | −3 706 m/s | — | (−0.94, −0.52, −9e-4) |

- None reached the orbit. Their penalty-path controls did (20 381 kg rescaled box; 19 746 kg
  original box).
- Possible causes, not investigated:
  - the crash cap of 1.0 per constraint competes with real violations of the same size;
  - each iteration re-penalises the population, but `pso_gen` keeps velocities and personal
    bests from the previous penalised objective (`memory=True`);
  - the per-constraint normalisation by the population's largest violation is dominated by
    crashed particles, 92.5 % of the new box.
- As run here, pagmo's self-adaptive handler is worse than the plain penalty.

**Risks:**
- The γ_p condition needs Stage-1 sensitivities with the pseudo-forces on; they are computed by finite difference, so check their noise.
- A residual-only objective has many zeros if the conditions admit several extremals (Hecht & Botta found six), so the zero found must be checked to be the best.
- H_coast_end becomes one-sided where the coast meets its cap.
