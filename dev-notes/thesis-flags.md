# Thesis flags: backlog

Started 2026-10-01. Items found while fixing the thesis, parked here so they do not interrupt the user's own edit list. Review them together once that list is done. New flags are appended. Thesis line numbers are as of Overleaf `46062bb`.

## Red-note review, 2026-10-07 (Overleaf `a280e4a`; session c918a453)

The user's 41 `\textcolor{red}` notes (Ch 3: 3, Ch 5: 1, Ch 6: 37) and 40 recommendations are on the "Red-Note Review" page, https://claude.ai/artifact/QvMjYpjyggGwgvwPYivmtz (db collection `reviews`, one doc per item id). Source: session scratchpad `review/` (`content.py`, `build.py`, `template.html`; notes extracted by `notes/extract.py`). Nothing edited yet.

- **T40. Ch 2 l.306 promises the cross-heading lateral load "is reported over the ascent in Chapter 6"; it is not.** Page item F1, answered by S2.2 (rotation figure with the `cross_heading_accel` channel: peak 0.54–0.55 m/s² in every rotating case).
- **T41. Ch 2 l.289 says the pseudo-forces take the heading equal to the launch azimuth.** The dynamics use a due-east heading (`earth_rotation.planar_pseudoforce_rates`, π/2); only the inclination diagnostic uses the azimuth. Probably part of T28. Page item F2.
- **T42. Ch 3 (refinement section) says "refined from the swarms of several seeds, and the best extremal kept"; the references are seed 3.** Same as T25/T34; page items F3 and S1.3. At the 3 500 s bound all five seeds were refined (`Output/pmp_polish_launchsite_20261006/logs/`): baseline 22 555.6–22 825.8 kg (seed 4 best), vacuum 24 965.6–25 220.7, norot 17 780.2 (seed 2) and 19 560.5–19 766.6. At 2 000 s only seed 3 exists.
- **T43. The Ch 7 skeleton says "nine guidance laws" and "five optimization strategies"; Chapter 6 flies eight laws.** Check both counts when Chapter 7 is written. **Drafted 2026-10-08** ("Chapter 7 Draft" page, item S1): nine implemented, eight flown, four architectures + the segmented schedule. **Done 2026-10-09** (Chapter 7 written into the thesis, uncommitted).
- **T48. Ch 2 §2.x Launch Azimuth: "This work flies $A_I$ without the correction of Eq. ground_azimuth, so the drift Δi measures the cost of that omission".** The launch-site model flies no heading, and Chapter 6 reports no inclination drift. Replacement drafted on the "Chapter 7 Draft" page (item X1), https://claude.ai/artifact/6ybj5cfTybfQJSkWYEdRPU. 2026-10-08. **Done 2026-10-09**: sentence replaced (planar, no heading, inclination not reported, pointer to §7.2); uncommitted.
- **T44. Ch 4 §4.x (tangent laws) cites Edberg for the assumptions of the linear-tangent law; Edberg does not state them.** Edberg p. 371 says only that the law "is optimal for orbital insertion". Walter (`Ulrich`) §6.4.6, pp. 160–161, states them: no aerodynamic forces, a constant gravity vector, downrange left free. The Ch 4 sentence "Neglecting aerodynamic forces ... constant gravitational acceleration ... linear in time~\cite{Edberg}" should cite `Ulrich` (with Edberg for optimality). The Ch 6 draft (batch 2) already cites them that way. 2026-10-08.
- **T47. Ch 3 §3.x (refinement): `nocedal2006numerical` on the Levenberg–Marquardt sentence was not checked in hand; possible miscitation.** Kept by user decision (K6); marked `% [verify]` in the source. The user will find the book; confirm the LM description (Ch. 10.3) then. 2026-10-08.
- **T46. Ch 2 §2.x (rotation augmentation) says the latitude "follows in closed form from the downrange distance along the launch ground track"; the model holds it at the launch-site value for the whole ascent.** Correction drafted in batch 3 (item B4, with F2). Also on that page: the Ch 3 refinement section's claims, each with its checked source (C3.2). Four cited works could not be read here: Trélat 2012, Conway 2012, Nocedal & Wright 2006, Moré 1978 (image scan only). 2026-10-08.
- **T45. Once the batch-2 text is in, delete the figures it no longer references.** `Figures/results_gt_axes.png`, `results_peg_waypoint.png` and `results_segmented_handoff.png` are replaced by the per-axis, PEG-architecture and merged segmented figures (red-note review S2.2, S3.1, S4.1). 2026-10-08. **Done 2026-10-08** with the batch-2 text (git rm in the thesis working tree, uncommitted).

## Ch. 6 walkthrough v5, 2026-10-07 (final results; session 67a7e9e8)

Page: https://claude.ai/artifact/2xqwupr6w8A68RqJ2oJq7e, version 5. Numbers, figures and tables come from `Output/results_matrix_chapter6_20261007/`, read by the session's scratchpad `facts_v5.py` and rendered into its `render_v5/`. Source in `ch6walk/content_v5.py`. The user's 31 stored answers are reviewed: 30 kept, and S4-T4 cleared, because it applied to the reference-tracking case.

- **Plot library, uncommitted** (`Tese/src/Plots/results_figures/`; full suite 294 passed, 5 skipped):
  - `REPORTED_CASES` drops show_ref_track(_apollo), leaving 17 cases.
  - `peg_waypoint` (figure and table) uses the segmented cases as the waypoint rows.
  - `showcase_laws` gains the gravity-turn and Apollo rows.
  - The showcase α range is taken from the steered samples only. Before, the linear tangent's +13° first burn was clipped off the panel.
  - The `loss_accumulation` legend is moved. This closes the round-2 C13 (the MECO label under the legend). Note that two flags carry the id C13: the other is the `tab:architecture_cost` tail-improvement one, under Code repository.
  - `apollo_waypoint` and `segmented_results` are built on request only.
- **T36. Removing the reference-tracking cases reaches Ch. 5** (page item X11; proposed, not approved).
  - "nineteen" appears at l.410, 479, 535 and 542.
  - `tab:case_matrix` carries the "Coast-start waypoint" group and the `show_ref_track_apollo` row.
  - The "coast-start waypoint" paragraph (l.602–613) should shrink to the waypoint's definition.
  - l.594 and l.626–628 refer to the waypoint cases.
  - Ch. 6: delete §6.4 and the Apollo-waypoint subsection with their floats, and move the segmented section into §6.4's place.
  - **Done in Ch. 6, uncommitted (2026-10-07):** the intro, the X1 paragraph and §6.1 are written in. X11 is applied: §6.4 deleted, the segmented section in its place, the Apollo-waypoint floats out. fig:reference_card (now `results_reference_profiles`), tab:reference_results, fig:peg_waypoint, tab:peg_waypoint and fig:segmented_handoff are re-rendered and recaptioned (part of T33).
  - **Ch. 5: done, exactly X11's list (user, 2026-10-07).**
    - The four counts; at l.479 the same sentence now reads "one group of which changes".
    - tab:case_matrix rows; l.594; the waypoint paragraph reduced to its definition.
    - In the segmented paragraph, the "Unlike the waypoint cases above" clause and the last sentence.
    - Sweep clean. The user chose to keep the unused files.
  - **Fixed afterwards (user, same day; thesis uncommitted):** the three passages below now leave the removed cases out. The code layout reads "two further solvers". One mention is left: the §6.6.2 `\discuss` note ("against the waypoint cases, which search nothing"), which goes when S7-D1 is written in.
  - **Were still naming the removed cases, outside X11's list:**
    - Ch. 5 l.172–179: "three further solvers … reference\_track\_solver.py flies the waypoint cases".
    - Ch. 3 l.365: "The waypoint cases … search nothing".
    - App. A l.25, the tab:full_results caption: "the waypoint cases search nothing".
- **T26, T29, T30: moot.** The final references coast 1 823–1 987 s inside the shared 2 000 s bound. None stops at it, and Ch. 3's [0, 2 000] s is right again.
- **T37. `gt_apogee`'s budget is still cut at SECO** (T27, C16). The page recommends a caption note on its `tab:loss_budget` row for now. The drafts keep its gravity loss (1 180 m/s) out of the group ranges.
- **K13. Check in Overleaf:** `tab:showcase_laws` with six rows; `tab:peg_waypoint` with four rows and 11 columns (K11).
- **§6.2–6.4 written in, 2026-10-07, thesis uncommitted.** S2-D1/D2, S3-D1/D2 and S4-D1/D2 replace their `\discuss` notes. Two new captions (approved in the chat): `fig:gt_baseline_card` and `fig:gt_axes` (2 × 2). `fig:peg_atmosphere` is out of the text; its PNG is kept. Re-rendered from the results set: `results_gt_baseline_card.png`, `results_gt_axes.png`, `gt_results`, `peg_results`, `loss_budget` and `caption_values` (the last two because §6.2–6.3 quote `tab:loss_budget`). T32 is done: `jaggers1974peg` is in the bibliography. The plot library change, uncommitted: `run_card` (b) drops the rotated "Coast" label, which sat on the speed curve. The shading still marks the coast.
  - Still stale in the thesis, for §6.5–6.6 and App. A: `showcase_laws`, `full_results`, `architecture_cost`, and the six §6.6/App. figures.
  - Left out: S2-D1's optional out-of-plane sentence (S2-T6). The approved S2-D2 already says the same thing.
- **T38. §6.2.4 credits part of the apogee check's margin to its impulsive insertion. That is the user's wording, chosen 2026-10-07 against the data.**
  - At apogee γ = 0 by construction, so the 93 m/s impulse corrects speed only. A finite burn of the same Δv would last 2.7 s (C20).
  - The swarm gravity turn's own 18.2 s final burn loses 0.1 m/s of gravity and none of steering (α = 0), so there is little for the impulse to save. The 1.31 t comes from the lower staging and cut-off (gravity loss to SECO 1 180 against 1 768 m/s; T37).
  - To make the sentence consistent, §6.2.1 now gives only the facts of the apogee check. S2-D1's "an idealization, but a small one … the margin comes from the trajectory instead" is out.
  - An examiner could ask for the number. Offer the bounded wording again at the final read.
  - **Update 2026-10-07, after the S7-V1 extension:** `tab:loss_budget` now shows the apogee check's gravity loss to apogee, 1 576 m/s, against 1 768 for the swarm flight. That 192 m/s is worth 1.2–1.5 t at 6–8 kg per m/s, i.e. the whole margin. §6.6.1 ("these two losses account for almost every shortfall") and S7-D2 ("keeps 1.31 t more … by coasting for 2 721 s") now sit beside the §6.2.4 sentence.
- **§6.5–6.6 and App. A written in, 2026-10-07 (thesis 5c95d5f).** S5-D1/D2 and S7-D1/D2/D3 replace their `\discuss` notes. No `\discuss` is left in Ch. 6.
  - Captions: the S5-F2 caption on `tab:showcase_laws`, and a new `tab:loss_budget` caption (approved in the chat).
  - S7-D1 changes, approved in the chat:
    - The bands sentence is corrected: the apogee check is inside the gravity band and below the drag band.
    - The gravity-loss ranges include the apogee check.
    - `(Figure~\ref{fig:loss_budget}b)` becomes `fig:loss_budget`; that figure has one panel.
    - A pointer to `fig:loss_accumulation` is added.
    - The accuracy sentence points to the kept App. figure.
  - User decisions, 2026-10-07:
    - S7-F5: `fig:accuracy_vs_propellant` is kept, against X4/X6.
    - S7-F7: `fig:solve_cost` is out (its PNG is kept).
    - S7-V1: extend the window now.
  - Re-rendered: every remaining stale float. All Ch. 6 floats now come from the results set.
- **§6.1 gains the drag-free coast-bound result (user, 2026-10-07; uncommitted).**
  - A paragraph in `ssec:reference_discussion` plus `fig:vacuum_coast_bound` (`results_vacuum_coast_bound.png`, from `sec63.vacuum_coast_bound`).
  - The supplementary case `pmp_vacuum_c3500` was copied into the results set; `_data.SUPPLEMENTARY_CASES` carries it.
  - Cited to Walter 3rd ed. §6.4.2, pp. 154–155 (`Ulrich`).
  - Lowest point 4.4 km in the model's own altitude (R_E = 6 378.0 km); the earlier "4.3 km" used 6 378.137 km.
  - Page budget (T24): about +0.5 pp.
- **T27, C16, T37: closed by S7-V1 (code `11a0446`).**
  - `run_record.apogee_impulse_index` runs `gt_apogee`'s budget window through the coast to the apoapsis and adds the impulse (ideal Δv; steering 2|Δv| if retro).
  - `rocket_ascent._finish_single_burn_rotating` closes the thrust log to zero at SECO. The archived record held 934 kN through the whole coast. Output-only: trajectories were never affected. Found while doing this.
  - Two regression tests in `test_apogee_check_coast.py` fail on the old code. Full suite: 296 passed, 5 skipped.
  - `gt_apogee` re-flown into the results set, trajectory bit-identical:
    - gravity loss 1 179.6 → 1 575.8 m/s, ideal ΔV 8 754.1 → 8 847.0 m/s, residual +17.4 → −4.8 m/s;
    - the batch wall clock (127.3 s) is kept, with a `repairs` entry; the README records it;
    - the backup is `Output/results_matrix_chapter6_20261007_pre_budget_window/`;
    - re-flown again at `11a0446` (clean) after the commit; identical numbers.

## Launch-site batch, 2026-10-06 (session 8d81b701; launched from worktree `f350460`)

User decisions (2026-10-06): the PMP references are re-swarmed at 250×1000 from seed 3 only, then refined. The four reference-dependent cases wait for the new pmp_baseline extremal. The 750×1500 runs stay stored.

- **T34. The thesis gives the references as 750×1500 swarms from five seeds** (Overleaf `8198fa1`). The following change on adoption; this supersedes T23's premise. **ON HOLD: no thesis changes for now.**
  - Ch. 3 `tab:pso_settings`: the Indirect column (750/1500) and the seed note at l.568–569.
  - Ch. 3 l.712–713: "refined from the swarms of several seeds, and the best extremal kept".
  - Ch. 5 l.590–593: "750 particles over 1500 generations from five random seeds … seed 3 is kept".
  - The search cost: `PMP_*_SEARCH` in `run_results_matrix.py`, and any quoted swarm cost.

User decision (2026-10-07): the references are the three 750×1500 seed-3 swarms refined with the coast up to 2 000 s, first pass only. The four dependent cases fly against `Output/pmp_reference_launchsite_750x1500_c2000_20261007.npz` with `--set PSO_UB=[…, 2000.0, …]`. Earlier flights are kept under `results_matrix_launchsite_20261006/_set_aside_*`.

- **T35. The grid + Brent search is described only for the law-terminated burn** (found 2026-10-07; ON HOLD with the report).
  - Ch. 3 l.645–649 says only that the 500-point grid "is refined by Brent's method". The one Brent's method the thesis describes, at l.321, is the root finder: bisection plus inverse quadratic interpolation. The search uses Brent's minimiser instead: golden section plus parabolic interpolation, `scipy.optimize.minimize_scalar`, bounded. Same citation, `brent1973algorithms`.
  - If `gt_direct` moves to `"grid_brent"` (measured 2026-10-07: same point as the swarm, J′ 42.0733 against 42.0730, 26 067 flights instead of 250 000), the nested form also needs a sentence: a law with no cutoff of its own searches the burn time per γ_p by its own 21-point grid + Brent. Ch. 5 l.596–600 would then cover two cases.

- **T39. Two references resolve to no label** (found by the 2026-10-07 sweep; predates these edits): `ssec:rootfinding` (Ch. 3 l.360) and `ssec:numerical_settings` (Ch. 3 l.839). Both labels exist only in `Legacy Chapters/`.

- **K12. The reference-tracking flights do not hold the reference's coast.**
  - On the 2 000 s pmp_baseline reference (22 649.0 kg; coast 1 823 s, from 135.4 km):
    - `show_ref_track` (peg_new) reaches 508 × 493 km with 17 035.5 kg, 5.6 t below the reference.
    - `show_ref_track_apollo` ends at 498 × 33 km, so it does not reach orbit. Its 22 802.3 kg is not comparable.
  - On the 250×1000 2 000 s reference (coast 1 934 s) the same flights gave 16 517.0 kg and a periapsis of 85.9 km.
  - Cause (measured 2026-10-07): the tracking flights coast for the reference's fixed Δt_c, and arc 1 misses γ by +0.06–0.07°.
    - From a low coast start (135 km, e ≈ 0.035), that miss moves the apoapsis by roughly 6 km.
    - peg_new reaches its final ignition at 505.8 km, still climbing (γ +0.13°). It must descend to 500 km while circularising: 24.3 s of burn against the reference's 4.0 s.
    - On the 3 500 s reference the same miss left it 2 km low (497.8 km), which costs little: 7.9 s, 21 661.5 kg.
    - apollo ends its final burn on its own t_go estimate (C-flag above, l.385): 3.4 s, 133 m/s short.
  - The 2026-09-26 flights (21 859 / 22 215 kg) had final burns of 1.4 s and 0.2 s. Their target was the apoapsis of an ellipse, so arriving near apoapsis was enough.
  - Candidate fixes: end the coast at the flown apoapsis rather than after Δt_c; end apollo's final burn on the orbit conditions.
  - Tried 2026-10-07 on peg_new, against the 750×1500 2 000 s reference. Uncommitted: `REFERENCE_TRACK_COAST_MODE`, default `"duration"`, tests pass.
    - `"apoapsis"` (coast to γ = 0): the apoapsis is 506.2 km, so arc 3 still burns 24.6 s. Result 16 956.1 kg, no gain.
    - Coast ending when the flight first climbs through 500 km (scratchpad `ref_track_target_alt.py`, swaps the event): arc 3 burns 4.6 s. Result 22 425.7 kg, 504.1 × 495.7 km, 223 kg below the reference.
  - **Adopted for `show_ref_track` (user, 2026-10-07; uncommitted).** `REFERENCE_TRACK_COAST_MODE = "target_altitude"`, set as a case override; the `"apoapsis"` trial mode was removed. Re-flown into the launch-site batch: 22 425.7 kg. Full suite: 294 passed, 5 skipped.
    - Thesis impact, ON HOLD with the report: Ch. 5's reference-tracking description says the case flies the reference's coast length. §6.7 must state the coast rule.
    - `show_ref_track_apollo` flies it too (user, 2026-10-07): 22 803.2 kg, 497.8 × 33.2 km, still not in orbit.
      - Its apoapsis (497.8 km) is below the target, so its coast ends there.
      - Its final burn gets t_go = 3.37 s from the rocket equation. That is below the 10 s freeze, so the coefficients are frozen at ignition.
      - Steering the vertical channel first, it needs ~1 200 m/s² to climb 2.3 km and level off in 3.4 s, against ~34 m/s² of thrust. It flies α ≈ +90° then −90°, leaving no horizontal thrust, and ends 133 m/s short.
      - With `TGO_ESTIMATOR = "peg_new"` (diagnostic, `Output/ref_track_apollo_tgo_peg_new_trial_20261007/`): t_go 8.6 s, still frozen; 498.5 × 175.3 km, 21 377.1 kg. A longer t_go alone does not fix it.
      - Open: apollo's final burn cannot both climb 2.2 km and add 135 m/s along-track in a short burn (see also C8).
  - Decide whether §6.7 reports these flights as they are, or whether the tracking flights get one of these fixes.

## `gt_baseline` refinement trial, 2026-10-06 (session 8d81b701; nothing committed)

Scripts in that session's scratchpad: `refine_law_case.py`, `scan_gt_kick.py`, `scan_gt_coast.py`, `archive_gt_c3500.py`. Archives in `Tese/src/Output/law_refine_trial_20261006/`; figures in `Tese/src/Output_Plots/comparisons/gt_baseline_refine_trial/`.

- **C18. The law swarms stop far from their own optimum.** **PARTLY APPLIED (user, 2026-10-07): the three coast-parameter gravity-turn rows of the Chapter 6 set are their refined points** (gt_baseline 22 069.8, gt_norot 18 711.4, gt_sea_level_engine 19 084.6 kg; each coast at the 2 000 s bound). Adopted by `Output/launch_20261006/adopt_refined_gt.py`; swarm rows backed up in `Output/results_matrix_chapter6_20261007_pre_gt_refine/`. peg_new is not refined, and the thesis gives the reason (Ch. 3). The other laws stay at their swarm points.
  - The archived `gt_baseline` point (250×1000 swarm, 20 687.5 kg), refined within the swarm's own box (coast ≤ 2 000 s), reaches 22 069.8 kg: +1 382 kg in 53 s.
    - The coast lengthens from 423 s to the 2 000 s bound and starts at 204 km instead of 328 km. The kick goes from 1.523° to 1.722°, and the last burn is 2.9 s.
    - The orbit closes exactly (J′ 0.761846), and the dense re-run scores the same J′.
  - The refinement closes the orbit for each kick (least squares on the three insertion conditions) and searches the kick alone. On the J′ penalty, Nelder–Mead stalls after +173 kg. That was the method behind the 2026-10-06 law predictions, so they predict what a re-swarm finds, not the laws' optima.
  - On the archived row's commit (`c9a7ea3`) the same refinement gains +844 kg (coast 1 134 s). The shortfall is the swarm's convergence.
  - Consequence for Ch. 6: the references are refined and the laws are not. The predicted gap between `pmp_baseline` and `gt_baseline` is ≈ 1.8 t; refined within 2 000 s, `gt_baseline` is 551 kg below the reference.
  - Decide: refine every swarm case from its archived point (the recipe the references follow) instead of re-swarming, or report the law rows as swarm-limited. Untested beyond the gravity turn: the closed-loop laws and the laws with extra variables need the same orbit-closing step with more free variables.
  - **The references' own recipe works unchanged** (user preference 2026-10-06: one refinement algorithm in the thesis). Script: `law_polish_ref_recipe.py` (scratchpad).
  - **2026-10-22: coast bound kept.** Refined, the gravity turn's coast grows to whatever bound is set: 2500 s → 22 240 kg, 3000 s → 22 417 kg; from 4000 s up it stops near 3 500 s with the coast dipping to 36 km (baseline) / 5 km (sea-level engine). User kept the 2000 s rows (same bound as the references; unflyable coasts beyond). Stated in thesis §6.1, Ch 5, §6.2.4, Ch 7 (7f8c2d5) and the abstract §4.1. Runs: `Output/results_matrix_chapter6_20261007/_gt_coast_bound/`.
    - Same settings as `pmp_swarm_polish.py`: Levenberg–Marquardt at fixed kick, continuation in γ_p (0.0005 rad, then a half step).
    - What changes: no costates. The three durations are solved from the three orbit conditions, where the PMP has five unknowns and five conditions.
    - At a coast bound the PMP drops H_coast_end; a law has no condition to drop, so the kick is solved in the coast's place and the sweep ends there.
    - `gt_baseline`: 22 069.8 kg at 2 000 s (20 s, 603 flights), 22 663.3 kg at 3 500 s. Identical to the trial; the half step changes nothing.
    - It covers the 4-variable cases: the gravity-turn rows, `peg_*` and `show_apollo`. Untested on a closed-loop law.
    - `show_cpr`, `show_exp_shooting` and the two tangent laws also have law constants, which no condition fixes. Proposed: hold them at the swarm's values.
  - **`peg_baseline`: the recipe fails at the first solve, at both coast limits** (`diag_peg.py`, `diag_peg_kick.py`).
    - At the archived point it misses by 48.5 m, −5.7 m/s and −0.122° (J′ 2.13).
    - peg_new steers to the orbit itself, so its altitude miss stays at 41–66 m whatever the durations or the kick. There is no root near the point.
    - Every 3×3 system drawn from D1, Dc, D3 and the kick is near-singular: condition ratio 277–1 161, with the altitude row weakest.
    - The miss also jumps with D1: γ swings 0.3° within 0.4 s, from the 2 s guidance cycle and the freeze.
    - So the recipe covers laws whose terminal state is set by the durations (the gravity turn; to check: tangent, cpr, exponential). The closed-loop laws (`peg_*`, `show_apollo`) need a swarm or a derivative-free method.
  - **`peg_baseline` by Nelder–Mead on J′** (`nm_refine_case.py`; 6 061 flights, 10 min; archive `law_refine_trial_20261006/peg_baseline_refined_nm`).
    - Result: J′ 0.836590 and 16 028.8 kg (−67.5 kg against the row). It misses by 36 m and −0.16 m/s, with γ = 0. Coast 0.04 s (a direct insertion), kick 1.057° (was 1.148°).
    - Not cleanly converged: each restart still found more (J′ 0.8523 → 0.8429 → 0.8404 → 0.8403 → 0.8388 → 0.8366), so it is the best point found, not a verified optimum.
    - J′ pays 1 m/s of miss like ≈ 1.3 t of propellant. The 600-flight estimate kept 16 115 kg with a 1.4 m/s miss; the longer run spent 86 kg more to close it.
    - So the closed-loop law sits close to what its swarm found. Unlike the gravity turn, it has no long-coast family to reach.
  - **Re-run 2026-10-07 on the Chapter 6 set's rows** (user request; frozen worktree `f350460`; coast ≤ 2 000 s, the swarms' own box). Scripts: `Output/launch_20261006/refine_law_{recipe,nm}.py`. Archives: `Output/law_refine_launchsite_20261007/`.
    - `gt_baseline`, references' recipe: 21 010.4 → 22 069.8 kg (+1 059.4 kg), J′ 0.773277 → 0.761846. 693 flights, 33 s.
      - The coast is pinned at the 2 000 s bound, the kick is 1.722° and the last burn 2.88 s. This is the point the 2026-10-06 trial reached from the earlier swarm point: two swarm points, one refined point.
      - That is 579 kg below pmp_baseline (22 649.0 kg, coast 1 823 s, free).
    - `peg_baseline`, Nelder–Mead on J′: no change. J′ stays at 0.839002155 and 15 861.7 kg through three restarts (973 flights, 117 s).
      - The swarm point is a local minimum of J′ in its box. It is a direct insertion (coast 0.01 s), since peg_new aims arc 1 at the final orbit; see the segmented rows for the waypoint.
- **T32. If the laws are refined (C18), the thesis needs no new algorithm, only a wider scope** (Overleaf `8198fa1`). **APPLIED 2026-10-07 for the gravity turn (uncommitted in the thesis repo):** Ch. 3 "matters most for" plus a closing paragraph (scope and why not peg_new); Ch. 5 paragraph "The refined gravity turn"; Ch. 6 numbers in nine places and the `tab:architecture_cost` caption (`
efineFlights`, `
efineWall`). Still open: the section title, and the central-result paragraph of §6.6 (wording proposed, awaiting approval). The list below was the original scope.
  - Ch. 3 `ssec:pmp_polish` ("Local Refinement of the Indirect Extremal"):
    - the title;
    - the rationale "This matters for the indirect trajectory alone", which becomes untrue;
    - one sentence on a law's 3×3 system;
    - the coast-bound rule for a law;
    - "extremal" → "solution" in the continuation paragraph;
    - optionally, the held constants of cpr, exponential and the tangent laws.
  - Ch. 5 l.590: the "optimal reference" paragraph gets a sentence saying every swarm case is refined the same way.
  - Ch. 6:
    - l.44–45 ("reported first and apart from the flyable laws");
    - `Tables/architecture_cost.tex`, whose refinement cost is on the indirect row only (`tables.py`);
    - every PMP-vs-law gap quoted.
- **C19. Stage 2 is aerodynamically vacuum, so the coast bound stands in for the atmosphere.**
  - `pso_coast_solver._stage2_ode_guidance` sets F_L = F_D = 0, and so do the other PSO architectures and the PMP's Stage-2 kernel.
  - Along the `gt_baseline` family that closes the orbit, propellant rises as the coast lengthens, while the coast's lowest point falls: 109 km at 3 250 s, 65 km at 3 400 s, 23 km at 3 500 s. Past ≈ 3 550 s no orbit closes.
  - With the references' 3 500 s bound, the gravity turn therefore keeps 22 663.3 kg, above `pmp_baseline` (22 620.6 kg), on a flight whose post-flight budget puts its drag at 107 km/s.
  - Within 2 000 s nothing is affected (lowest coast point 204 km). `pmp_baseline`'s coast starts at 138 km, climbing.
  - Related: C17 (the bounds differ by architecture), T30 (the drag-free reference skims), the open flag on the PSO paths dropping drag at separation.
  - Decide with C18: one coast bound for every architecture, checked against a minimum coast altitude (≈ 100–120 km), or that minimum as an explicit condition.

## Launch-site rotation model, 2026-10-05 (code uncommitted; nothing re-flown)

User decision: the latitude is held at launch, and the rotation is credited as the launch-site speed ω·r·cos φ₀ everywhere. That covers the target, the conversion and the budget gain, and also the pseudo-forces (`earth_rotation.planar_pseudoforce_rates`, the ENU terms at heading π/2). The azimuth enters no equation of motion. Label: `EARTH_ROTATION_MODEL = "launch_site"`.

- **T28. Thesis passages to revise** (each discussed first). User rule (2026-10-06): write the convention as the model, with no "earlier/new model" contrast anywhere. The reference table keeps its swarm-point values.
  - **Ch. 2**
    - l.226–249: Eq. `sim_ecef_eci` is now the model, everywhere, not a shortcut taken in the conversion only. The "optimistic, bounded by ω r (1 − sin ψ) cos φ" sentence becomes the statement of the convention.
    - l.289–306: ψ appears in the in-plane terms only as π/2. The cross-heading load is that of a due-east flight.
    - l.345–347: the drift sentence. The inclination is no longer an output of the dynamics.
    - l.478–479: "latitude follows in closed form from the downrange" becomes "held at its launch value".
    - Eq. `dv_gain` l.533–539: Gain = ω r cos φ₀ at the insertion radius, 440.8 m/s, not V_eq cos φ.
    - l.529–531: the residual is the centrifugal work.
  - **Ch. 5:** the rotation-convention text. T18 changes nature: the insertion is now circular in the model, so the old disclosure ("129 m/s short of circular, h_a/h_p read 500 km") no longer applies. What remains to state is that the credit is a due-east one, optimistic against a 44.98° azimuth.
  - **Ch. 6:** every credit disclosure and `\discuss` note, the residual column, and the `fig:gt_axes` caption (the latitude inset is removed from `sec62_gravity_turn.py`).
- **C15. RESOLVED by the change.** No heading or latitude enters the pseudo-forces any more.
- **C11. Changed.** The inclination diagnostic (legacy `run()` only) now resolves the state on `LAUNCH_AZIMUTH` at the launch latitude. The dynamics never do this, so it reads as the drift of a vehicle that had flown A_I as its ground heading (≈ 49.8°). Decide whether to keep it.
- **C16. `gt_apogee`'s budget residual is +17.4 m/s, not a few m/s** (verification flight, scratch).
  - The gain is evaluated at the target radius (440.8 m/s), but `gt_apogee`'s budget window ends at SECO, at 174 km (ω r cos φ₀ = 419.9 m/s). Of the residual, +20.9 m/s is that offset and −3.5 m/s is the centrifugal work.
  - Fix: evaluate the gain at the radius where the window ends, or extend the window to the apogee (T27).
  - `gt_baseline`'s residual is −5.8 m/s (was −125.2).
- **C17. Under the new model `gt_apogee` does a Hohmann-like transfer.**
  - Measured on the verification flight: SECO at 174 km, 2 721 s coast to apoapsis, 93.0 m/s circularisation (was 1.1). Propellant left: 22 315.9 kg (archived 21 534.2).
  - The coast exceeds the 2000 s bound the swarms are held to.
  - Report it or bound it for Ch. 6 fairness.
- **Review pass (same day).**
  - The budget identity closes on both verification flights. The residual is −(in-plane centrifugal work) + (gain-radius offset) to within 0.3 m/s.
  - `pmp_norot` re-flies bit-identical, and `gt_norot`'s archived x re-scores to the identical J′, so the two rotation-off rows stay valid.
  - Added `_data.check_one_rotation_model`, called by `make_all` and `tables`, so a partly re-flown matrix cannot be drawn mixed.
  - `force_model_note` no longer flags an inertial Stage 2 flown under the new model.
  - Left stale, as they were already: `Tese/Project_Description/EARTH_ROTATION_CHANGES.md` and `simulator_eom_dynamics_kinematics.tex` (March 2026), and the legacy suite's latitude plot (now a flat line).
- **Tests.** 274 pass and 16 skip until the re-fly (`tests/_refly.py`); the skipped ones re-enable themselves when `pmp_baseline` and the matrix rows carry the label. New: `tests/test_rotation_model.py`, plus rewritten level-flight and frame-counterpart tests. Re-pinned to the current model at the same x: `test_direct_grid` (2 J values) and `test_guidance_refresh_mode` (3 cases). The replayed `pmp_baseline` extremal now scores J′ 121.8, against 0.76: it no longer reaches the target.
- **Not changed, against the plan:** `dev-notes/pmp_swarm_polish.py` `ENVIRONMENT_KEYS` does not get the label. Refusing pre-change archives as starts would block refining the new references from the current extremals, which is the cheapest path to the re-fly.

## Ch. 6 walkthrough, 2026-10-05 (open; decisions on the "Chapter 6 Walkthrough" artifact)

- Page: https://claude.ai/artifact/2xqwupr6w8A68RqJ2oJq7e (db collections `reviews`, `sections`). 87 items, X1–X7 and S1–S7. Source: that session's scratchpad `ch6walk/` (`content.py`, `build.py`).
- **Version 3, 2026-10-06** (89 items; source in session 67a7e9e8's scratchpad `ch6walk/`, where `content_v3.py` patches `content.py`):
  - The user's §6.1 answers are applied: S1-T1 (a table), S1-T3, S1-T4, S1-T5 (no refinement detail) and the S1-F1 figure comment.
  - S1-T2 answered an outdated recommendation, so its stored answer was cleared; the rewritten item quotes it.
  - X2 and X7 are rewritten; X8 (writing before the re-run) and S2-V2 (C17) are new.
  - Every claim at risk carries a `% [re-run]` line and an amber note, with predictions from session 8d81b701 (`predict/`, `predict_pmp*` logs).
- **Version 4, 2026-10-06 evening** (90 items; `content_v4.py` patches v3).
  - The user's answers on 6.1–6.4 are implemented in `Plots/results_figures/`, uncommitted (page item X9):
    - `sec63.reference_profiles`, the new `fig:reference_card` file;
    - `tables.reference_results`: h_MECO and h_coast replace h_a and h_p;
    - `run_card.draw` clips at insertion;
    - `sec62.secondary_axes` is 2×2;
    - `_panels.waypoint_figure` gets MECO/SECO lines;
    - `peg_atmosphere` is out of `FIGURES`;
    - `tables._waypoint_table` splits the steering loss.
  - Tests: 289 pass, 5 skip.
  - The 6.1–6.3 drafts are rewritten from the comments, with the refined references' numbers.
  - Previews: `render_v4/` and `preview_root/` in that session's scratchpad. The law figures are drawn on the pre-re-run archives with their own reference, so no figure mixes models.
- **T29. Ch. 3 `tab:pso_settings` gives the indirect coast bound as [0, 2000] s.**
  - It is 3 500 s for the references since 2026-10-06 (2 500 s for `pmp_vacuum`); the laws keep 2 000 s.
  - Ch. 3 l.666 measures the omitted costate terms "over a 2000 s coast". The refined references coast 1 741–2 500 s, so re-check that bound.
- **T30. CLOSED 2026-10-06 (`fbca83e`).** `pmp_vacuum` carries its own 2 500 s coast bound, which keeps its lowest point at 57 km. Whether §6.1 says so is an optional sentence in S1-D1 (the user's S1-T5 answer: no refinement detail).
- **T31. CLOSED 2026-10-06 by the user (S1-T3).** The model change is to be treated as if it were the model all along, so the swarm-point comparison stays. The drafts quote the gain again: +1.92 to +2.84 t (S1-D2, X3).
- **T32. Add `jaggers1974peg` to the bibliography at the final edits** (S3-T2). It is cited in the S3-D1 draft.
  - Jaggers, R. F., *Asymmetrical booster ascent guidance and control system design study, Volume 5: Space Shuttle powered explicit guidance*. Boeing Aerospace Co., Houston. Report 5-2581-HOU-154, NASA CR-140191, contract NAS9-13568, 28 June 1974. Metadata checked on NTRS 19740024190; the PDF is `References/19740024190 - PEG.pdf`.
  - The supporting line is the footnote to its problem statement: "restricted to a single burn maneuver, i.e., no long coast arcs between stages".
- **T33. Captions to rewrite at the final edits.**
  - `fig:reference_card` now draws three time-history panels, and its tangent-fit panel is gone (0.33° RMS goes in the text).
  - `fig:gt_axes` is 2×2. The caption must say the non-rotating run's pseudo-forces are identically zero and not drawn.
  - `fig:peg_waypoint` and `fig:apollo_waypoint` carry MECO/SECO lines.
  - `tab:reference_results` loses h_a/h_p, so the caption states the 500 km circular insertion.
- **K11. Check in Overleaf:** `tab:peg_waypoint` and `tab:apollo_waypoint` are now 11 columns (steering split), and `fig:reference_card` is ≈ 0.9 pp at 6.3 × 8.2 in.
- **C20. The apogee check's impulsive circularization saves almost nothing** (S2-T2 check).
  - At apogee γ = 0 by construction, and 93 m/s as a finite burn at 934 kN lasts 2.7 s (0.003 rad of arc).
  - Its margin over the swarm's gravity turn is the trajectory (low SECO, long coast) and the swarm's convergence (C18), not the idealization. The S2-D1 draft says so; the user had suggested the impulse explains it.
- **C17, follow-up: the coast bounds differ by architecture.** References 3 500 s, swarm laws 2 000 s, apogee check unbounded (2 721 s predicted). No swarm law is predicted above 818 s. Page item S2-V2 proposes reporting this as is.
- **T27 and C16 together.** The predicted `gt_apogee` has SECO at 174 km, a 2 721 s coast and a 93 m/s circularization. In its SECO-cut window it reads a gravity loss of 1 180 m/s and a residual of +17.4 m/s. S7-V1's window extension fixes both; `gt_apogee` re-flies in about a minute.
- **T27. `gt_apogee`'s ΔV budget is cut at SECO,** so its 1 132 s coast to apogee lies outside the window and its gravity loss (1 378 m/s) is not comparable with the others'. In every other case the coast is inside the window; the reference spends 402 m/s of gravity loss in its coast. Proposed in S7-V1: extend the window to the apogee and add the 1.1 m/s impulse.
- **C14. `run_card.draw` and `sec62.secondary_axes` draw past insertion.** This affects `fig:gt_baseline_card` (a)/(b) and `fig:gt_axes` (c), (d) and (f). Proposed in S2-F1/S2-F3: clip with `_panels.to_insertion`.
- **C15. The pseudo-forces hold the heading at the launch azimuth while the latitude follows the great circle.** This is the dynamics counterpart of C11, found 2026-10-05 while working out the rotation-credit projection (T18).
  - Where: `pso_coast_solver` l.731, `indirect_pso_solver` l.277, `rocket_ascent` l.1331/1761 (legacy) and l.823 (diagnostic). Every architecture does the same, so comparisons between them stay internally consistent.
  - Effect: the speed at which the model holds level flight at 500 km depends on where a case inserts.
    - With the heading held: 7 300.5 m/s for `pmp_baseline` (30.3°), 7 320.2 m/s for `peg_baseline` (35.9°), 7 373.5 m/s for `gt_baseline` (48.4°), 7 388.8 m/s for `show_linear_tangent` (51.5°).
    - With the heading propagated by Clairaut (sin ψ = cos i / cos φ): 7 295–7 301 m/s at every latitude.
  - Any projected target (ω r cos i, 7 301.1 m/s) is level flight for every case only if this is fixed with it. Script: `projection_check.py` in that session's scratchpad.

## `pmp_norot` adopted 2026-10-05 (code `b99acce` + archive `724707a`; thesis `4e30b7e`, not pushed)

- **Result:** seed 3's half-step extremal (user's choice, to match `pmp_baseline`) leaves 19 384.5 kg, on a true 500 km circular orbit.
  - Coast 1 942.8 s; final burn 3.2 s; residual −1.6 m/s, against −112.5 m/s for `pmp_baseline`.
  - `gt_norot`'s shortfall is now 1 788 kg, against 1 574 kg for `gt_baseline`.
  - The rotation is worth 2 877 kg to the reference and 3 091 kg to the gravity turn.
  - The harness re-flies it from the stored vector in 0.5 s, to the same numbers.
- **Code (`b99acce`, 277 tests pass):**
  - `PMP_NOROT_EXTREMAL`/`_SEARCH` in `build_matrix`.
  - `pmp_norot` added to `REPORTED_CASES`, `SWARM_POINT_KG`, `reference_results` and `CASE_LABELS`.
  - `_reference_for` matches non-rotating cases to `pmp_norot`.
  - The ranking figure gets a third reference line; its legend is on one row, and its dagger note now names only the sea-level nozzle.
  - CLAUDE.md and worktree.md updated.
- **Archive (`724707a`):** re-flown at `b99acce`, clean, into `Output/results_matrix_norot_20261005/`, then copied in. The CSV was rebuilt: one row added, the rest unchanged. The `pmp_reference.npz` sha256 is unchanged.
- **Thesis (`4e30b7e`), rendered byte-identical to the approved preview:**
  - Four tables gain a row: `reference_results`, `loss_budget`, `full_results`, and `architecture_cost`'s indirect cell.
  - `gt_results` gains the `gt_norot` shortfall.
  - Four figures gain a bar or point: `law_ranking`, `arc_structure`, `accuracy_vs_propellant`, `solve_cost`.
  - Estimated +0.1 pp.
  - Wording E1–E4, approved: the `tab:gt_results` and `tab:architecture_cost` captions, two §6.1 notes, and one §6.2.4 note.
  - Sweep clean.
- **Closes T22, and T17 for `gt_norot`.** `gt_sea_level_engine` keeps its local treatment.
- **T25. The recipe sentence is 5.6 kg off for `pmp_norot`.** Ch. 3 l.711–712 ("the best extremal kept") and Ch. 5 l.592–593 ("the extremal leaving the most propellant was kept") do not hold: seed 2's first pass left 5.6 kg more than the seed-3 extremal kept.
  - Settle this with T23 at the `pmp_vacuum` gate, which also picks that reference's seed.
- **T26. Disclose the coast bound in §6.1's prose.** Every `pmp_norot` continuation was stopped by the 2000 s coast bound with the propellant still rising (≈ 60 kg per 0.00025 rad). The extremal kept is the last converged one, 57 s short of the bound.
  - The pinned-coast solve at 2000 s failed. Its estimate, 19 421.6 kg, puts at most ≈ 40 kg beyond the reference.

## Outline review, round 4 applied 2026-10-04 (thesis pushed as `3b42c1f`)

- **Applied:** all 10 round-4 items, W5-01 … W7-01, approved on the Thesis Outline and Cuts artifact with no comments. They carry out the round-1 decisions on Ch. 5–7:
  - 12 approved; N6-07, N6-10 and N6-11 rejected; N6-01 is information only.
  - Chat answers: N5-04 goes to §5.2.1, with a pointer in §6.2.4; N6-05 moves to the appendix; N7-01 drops the §6.7.3 clause; the N6-02 card carries the waypoint and the tangent fit.
  - Files: Ch. 5, Ch. 6, Ch. 7, `Thesis.tex` (re-enables `Thesis_Appendix_A.tex`), and `Thesis_Appendix_A.tex` ("Supplementary Results", Appendix B: `fig:accuracy_vs_propellant`, `tab:full_results`, `fig:solve_cost`).
  - Figures: `results_reference_card`, `results_peg_waypoint` and the new `results_gt_axes` rendered into `Figures/`. Five orphaned PNGs removed with `git rm` (staged): `results_reference_trajectory`, `results_peg_vs_reference`, `results_gt_{architecture,rotation,engine}`.
  - Script: `apply_round4.py` in that session's scratchpad.
  - Sweep clean.
- **Estimate:** Ch. 5 9.3 → 9.1 pp, Ch. 6 17.8 → 14.2 pp, Ch. 1–7 78.5 → 74.7 pp. Appendix B adds 2.5 pp, so the appendices hold 6.7 pp. With ≈ 8 pp of Ch. 6 prose to come, ≈ 2.7 pp remain to cut.
- **Plot library, uncommitted (code repo):**
  - `run_card.draw(waypoint=, pitch_fits=)` and `_panels.waypoint_figure(extra=)`.
  - `sec62.secondary_axes` → `results_gt_axes.png`, using `_style.TALL_6`.
  - `sec63.reference_trajectory` and `sec63.peg_vs_reference` are removed.
  - 276 tests pass.
- **T24. The 100-page total is tight.** The appendices hold 6.7 pp (A 4.2, B 2.5), so the total is ≈ 80 + 11–13 (bibliography) + 6.7 ≈ 98–100 pp. Any further float sent to an appendix has to come out of the 80, not be added on top. Calibrate against the Overleaf PDF before moving more.
  - The reference card's faint drag-free line is today's 250×1000 `pmp_vacuum`. Redraw it after the D3 gate (T23).
- **K10.** Check when compiling in Overleaf:
  - Appendix B: its heading, TOC entry, and the numbering of its floats (B.1, B.2);
  - the sideways `tab:full_results` inside the appendix;
  - `fig:gt_axes` (6.3 × 7.8 in at text width) with its caption, on one page;
  - the reference card's panel (b) legend, which now names the waypoint.

## Outline review, round 3 applied 2026-10-04 (thesis pushed as `3cf2451`)

- **Applied:** all 18 round-3 items, W3-01 … W4-10, approved on the Thesis Outline and Cuts artifact with no comments. They carry out the round-1 decisions on Ch. 3–4 and four answers given in the chat:
  - the appendix also takes classical PEG and the exponential shooting fallback;
  - Teofilatto's two-segment programme and CFPAR move there as they are;
  - `fig:kick_profiles` moves whole;
  - N3-13 is written now, with `pmp_norot` added.
  - Files: Ch. 3, Ch. 4, Ch. 5, Ch. 6 (two consequential edits), `Thesis.tex`, and the new `Thesis_Appendix_Guidance.tex` ("Additional Guidance Options", the only appendix built).
  - Script: `apply_round3.py` in that session's scratchpad.
  - One edit beyond the drafted wording: CPR is now defined at its first use (Ch. 4 §4.3.3), because the CFPAR sentence that defined it moved to the appendix.
  - Sweep clean.
- **Estimate:** Ch. 3 23.0 → 20.4 pp, Ch. 4 15.1 → 9.9 pp, Ch. 1–7 86.6 → 78.5 pp. The appendix adds 4.2 pp outside the 80-page limit.
  - With ≈ 8 pp of Ch. 6 prose to come, ≈ 6.5 pp remain to cut.
  - The 100-page total now holds ≈ 80 + 11–13 (bibliography) + 4.2 (appendix), leaving ≈ 3–5 pp for any Ch. 6 floats moved to an appendix.
- **No edit, by decision:** N3-01 (the promoted sections were intended), N3-02, N3-09, N3-14. N3-10 and N3-11 were verified: the flown forms are already described.
- **Still to decide:** round 1 for Chapters 5–7 (N5-01 … N7-01). Decided 2026-10-04; see round 4 above.
- **T22. CLOSED 2026-10-05 (thesis `4e30b7e`).** `pmp_norot` in Ch. 6. Ch. 5 now lists it (`tab:case_matrix`, nineteen cases) and names the non-rotating reference in §5.2.4, but Ch. 6 has no row, figure or prose for it.
  - Once the 750×1500 runs are adopted, add it to `Plots/results_figures` (tables and the reference figures).
  - Give `gt_norot` its shortfall against it in `tab:gt_results`.
  - Then revisit T17.
- **T23. Recheck the N3-13 wording when the runs finish.** Ch. 3 (`tab:pso_settings`: Indirect 750/1500, "seeds 1–4 and 42"; §3.6 and §3.7) and Ch. 5 §5.2.3 now say that every reference comes from 750×1500 swarms flown from five seeds, with the best refined extremal kept.
  - If the D3 gate keeps today's 250×1000 `pmp_vacuum`, these lines need an exception.
  - Also confirm the seed list for all three references.
- **K9.** Check when compiling in Overleaf:
  - Appendix A: its heading and TOC entry, and the numbering of `fig:kick_profiles` and `eq:kick_profile` (A.1);
  - the new `eq:optimal_ascent_problem`: its long `\text{}` row inside `aligned` may overrun the line;
  - `tab:events` (`l l l`, no wrapping);
  - `tab:guidance_laws` without its code-name column;
  - §3.3, which now carries two labels.

## Outline review, round 2 applied 2026-10-04 (thesis pushed as `9495a8b`; plot-library change `bed33f5`)

- **Applied:** W0-01 … W2-13 from the "Round 2" section of the Thesis Outline and Cuts artifact.
  - Files: `Thesis.tex`, Ch. 1, the rebuilt Ch. 2 (script `rebuild_ch2.py` in that session's scratchpad), Ch. 3, Ch. 4, Ch. 5, Ch. 6 and the nomenclature.
  - Re-rendered from code: `tables.py` and `sec65_losses.py` now read ΔV; the outputs are `Tables/loss_budget.tex`, `results_loss_budget.png` and `results_loss_accumulation.png`.
  - Sweep clean. Estimate: Ch. 2 25.3 → 14.4 pp; Ch. 1–7 97.3 → 86.6 pp, plus about 3 blank pages removed. About 15 pp still to cut once Ch. 6 prose (+8 pp) is written.
- **Still to decide:** round 1 for Chapters 3–7 (N3-01 … N7-01). Ch. 3–4 were decided and applied in round 3 (above).
- **T19. `tab:env_params` has no source for ω_E** (7.2921159e-5 rad/s, from `constants.OMEGA_EARTH`). Name one.
- **T20. Reporting Δi and the lateral load in Ch. 6** (user, N2-09). Not yet defined how or where. Before reporting:
  - fix C11;
  - compute both offline from the 18 archives;
  - choose the held or the great-circle heading for F⊥.
  - Ch. 2 l.306 keeps "reported over the ascent in Chapter 6" until the Ch. 6 location is set. Ch. 7's two Future Work items and the §6.2.4 note then go back from "computed" to "reported".
- **T21. CLOSED 2026-10-04.** Ch. 2's pressure-loss equation changed form (W2-13): ∫ p_a A_e/m dt, against vacuum thrust. `Auxiliary/losses.py` l.14 and l.85 integrate exactly this, so the thesis now matches the archived numbers.
- **K8.** Check when compiling in Overleaf:
  - the rebuilt Ch. 2: the Ascent Phases `[H]` figure now opens the chapter;
  - `tab:env_params` in Ch. 5;
  - chapters now open on any page.
- **C13.** `results_loss_accumulation.png`: the vertical "MECO" label overlaps the legend (pre-existing, visible after the re-render).

## Outline and page-cut review of 2026-10-04 (open)

- On the "Thesis Outline and Cuts" artifact (https://claude.ai/artifact/WhBU2mbE9WyBqeaGydw9dB): an outline of every heading with page estimates, and 69 items N0-01 … N7-01. Decisions go to db collection `reviews` and heading tags and notes to `outline`.
- Estimate, ±15 %: 97.3 pp of content in Ch. 1–7, plus ≈ 3 blank pages, plus ≈ 8 pp of Ch. 6 prose still to come. That puts the cut needed for 80 pp at ≈ 28 pp.
- Offered: Tier 1 12.0 pp, Tier 2 9.4 pp, Tier 3 7.7 pp. The script is `page_estimate.py` in that session's scratchpad.
- New findings filed only there:
  - Ch. 2 l.315 still says the lateral load is reported in Ch. 6 (stale since XR1).
  - Ch. 2 l.349 and l.397–404 claim A_G and Δi are reported.
  - `tab:force_params` labels 6378 km the mean Earth radius; it is the equatorial radius.
  - Ch. 3 §3.5–§3.8 were promoted to `\section` in Overleaf `bb9a883`.
  - Ch. 5 l.108 still says "demonstration case".
  - Ch. 7 l.95 cites a vehicle limitation that §6.7.3 does not print.

## Decisions of 2026-10-04 (Chapter 6 Review artifact, 31 items)

- **Applied, uncommitted:** FX1, FX3, MV1, MV2, MV4, DP1–DP7, CA1–CA4, DN1–DN6, OR1, OR2, OR3, CM1.
  - Ch. 5 gains three statements: why the sea-level engine is the alternative (§5.1.1), what `peg_direct` changes besides the architecture (§5.2.3), and the two checks on the delta-v budget (§5.2.4).
  - Ch. 6 §6.7.1 keeps one printed sentence; its verification paragraphs moved to Ch. 5.
  - OR1/OR2: `show_apollo` left `tab:showcase_laws` and `fig:showcase_laws` (now a 2×2 grid), and `peg_baseline` left `tab:segmented_results`. Done in `tables.py` and `sec67_capabilities.py`, re-rendered into the thesis.
  - OR3: `Thesis_Appendix_A.tex` is reduced to its heading and a comment.
- **Rejected, no edit:** RC1 and RC2 (T18 stays parked), FX2 (the seed sentence of §6.7.3 stays; see T9), MV3 (post-separation drag stays in the `tab:loss_budget` caption only; see C3).
- **XR1: option (b), applied.** The inclination diagnostic is unreliable (C11), so Ch. 6 reports neither number. The "Optional" bullet of §6.2.2 is gone; §6.2.4 and Ch. 7's two Future Work items now say the out-of-plane forcing is computed (Section `ssec:pseudo_forces`) rather than reported.

## Decisions of 2026-10-03 ("still open" page of the Chapter 5 Review artifact)

- **Done, uncommitted:**
  - T7: `tables.caption_values` writes `Tables/caption_values.tex`; the preamble inputs it and the two Ch. 6 captions use `\circDvApogee` and `\dragAfterSeparation`.
  - C1, C2, C9, C10: stale comments fixed.
  - C5: `APOGEE_CHECK_COAST_FRAME` now defaults to `"rotating"`; CLAUDE.md and worktree.md updated; 273 tests pass.
- **Round 4 applied, uncommitted:**
  - T1 + T2 (FIG2): arc-structure figure redrawn into `Figures/`, with its caption and drawing note.
  - T12 (T12b): the Hamiltonian jumps at the switches.
  - T15 (T15a–d): Ch. 1 is a short introduction, Ch. 2 the phases and arcs, Ch. 4 the guidance split; B9 says the kick is a step in γ.
  - T16: WIKI (Teren 1966 replaces the Orbiter wiki, whose entry is deleted), BEN (bib title and TM number), MAH (cited as the preprint), R12 and R4 reworded. R11 needed no change.
- **Still open from T16:** R8 (Betts 1998 not in `References/`: kept until the user checks it) and R10 (rejected: both Apollo t_go citations stay, though Bennett was checked and does not give the truncation, and Chandler & Smith 1967 is not in `References/`).
- **T3 (FIG3): approved and applied.** Segmented-schedule figure redrawn for the law-terminated schedule flown, with a new caption, its introducing sentence and its drawing note. The §3.4 sentence now says only the segmented mode steers before ignition.
- **No edit:** T9 (Ch. 5 keeps the seed-3 sentence; closed), T17 and T18 (parked), T8 (to be written with the Ch. 6 results).
- **On hold by the user:** T13 (spelling), C8 (time-to-go constant).
- **Closed with no change:** C3, C4, C6.
- **C7:** approved, but the user deletes the folder; the staging copies are byte-identical to the matrix archives.

## Thesis: open

- **T1. The direct architecture is "cut at circular velocity", but no such event exists.**
  - Where: `fig:arc_structures` (the Direct row, "event: circular velocity reached"). §3.4.3.2 is fixed (§3.4 review, 2026-10-01); the `tab:events` row is deleted (§3.1–3.3 review, S10, 2026-10-02).
  - Code: `direct_pso_solver` registers only crash events. The burn ends at t_burn% (a decision variable) or, when law-terminated, at peg_new's own t_go.
  - §3.4.3 contradicts itself: it describes an event cut-off and then lists t_burn% as a decision variable.
- **T2. `fig:arc_structures` has stale labels.** It is now the only arc-structure figure.
  - The brute-force row says "only variable: kick angle α", but the search runs over γ_p (§3.4.2).
  - The segmented row partitions Stage 2 only, but a law can start in Stage 1 (§3.4.5).
  - Its dimensions do not match the law-terminated forms flown: direct has 1 variable, segmented 2–3.
  - Source: `dev-notes/figures/fig_architecture_arc_structures.py`.
- **T3. One other schematic is stale:** `fig:segmented_schedule` (`segmented_schedule.png`). Script in `dev-notes/figures/`.
  - `fig:dependency_tree` is no longer built: the user commented out Ch. 5 §5.2 Software Implementation on 2026-10-03.
- **T4. CLOSED 2026-10-01 (R5).** §3.4.4 and the `tab:pso_settings` caption now name the law-terminated segmented form flown.
- **T5. CLOSED 2026-10-02 (S10).** The burnout, radius-check, horizontal-flight and apogee-match rows exist on the brute-force path only (`rocket_ascent.py` l.1903); the swarm paths carry only `_event_crash`. They are now marked † in `tab:events`.
- **T6. CLOSED 2026-10-02 (S10).** The "timeline emerges from the physics" sentence is deleted.
- **T7. Numbers are hand-typed in captions:**
  - 1.1 m/s in `tab:full_results` and `tab:loss_budget`;
  - 1.8 m/s in `tab:loss_budget`.

  They do not update when a case is re-flown.
- **T8. The PEG coast rows collapsed to direct insertion** (old "flag 2"). peg_new under `pso_coast` coasts 0.5 s. The Ch. 6 treatment is deferred.
- **T9. CLOSED 2026-10-04 (outline round 3, W3-07).** `tab:pso_settings` and Ch. 5 §5.2.3 now give the references as 750×1500 from five seeds; the laws keep 250×1000 at seed 42. Follow-up in T23. History:
- **T9 (as filed). The PMP swarms are presented as 250×1000, seed 42** (user decision 2026-10-01, R3: omit the exception).
  - In fact the PMP extremals come from seed-3 swarms, the atmospheric one at 750×1500 (`run_results_matrix.py` l.467, l.476).
  - Ch. 5's optimal-reference paragraph (§5.2.3) still states this, against `tab:pso_settings` ("seed 42"). Since `12f255e`, Ch. 6 §6.7 also points to `tab:pso_settings` for "the fixed seed".
  - Decide whether Ch. 5 keeps the sentence.
- **T10. CLOSED 2026-10-02 (Ch. 3 de-duplication, A4).** Ch. 4 §4.4.1 now gives the open-loop tangent form flown under `pso_coast` (`eq:tangent_openloop`) with its bounds, and l.374–375 names the tangent and exponential laws together.
- **T11. CLOSED 2026-10-02 (Ch. 4 review, A1/R3).** §4.4.4.2 now cites `mahajan2025peg`, added to the bib.
- **T12. CLOSED 2026-10-04 (outline round 3, W3-06).** The Multi-arc integration subsubsection is gone; §3.6.3 is now three paragraphs that no longer restate the corner conditions. History:
- **T12 (as filed). §3.4.3.3 (Multi-arc integration) may overstate the corner conditions.**
  - It says the costates "and the Hamiltonian remain continuous by the Weierstrass–Erdmann corner conditions, so no interior jump conditions are imposed".
  - The costates are continuous by construction. H continuity at a thrust/coast switch is an optimality condition, which the penalty enforces only through Eq. `duration_stationarity`; integration does not impose it.
  - Verify against `dev-notes/pmp_duration_conditions.py` before rewording.
- **T13. British and American spellings are mixed across the thesis.**
  - Ch. 3 prose is now American throughout, matching its title and headings (S22, 2026-10-02).
  - The other chapters are still mixed. Census of -ise/-ize, -our/-or, manoeuvre/maneuver and -lled/-led forms (UK/US): Ch. 1 3/23, Ch. 2 31/30, Ch. 4 37/21, Ch. 5 26/10, Ch. 6 11/31.
  - Decide on one convention. The converter is `dev-notes/us_spelling.py` (dry run by default, `--apply` to write): it changes prose only and leaves comments, labels, refs, cites and `\texttt` untouched.
- **T14. CLOSED 2026-10-02 (Ch. 4 review, A5).** `tab:guidance_laws` now has a "Flown as" column instead of the $t_{go}$ column, and §4.2.1 says only Apollo uses the estimate in Ch. 6.
- **T15. Ch. 1 l.65 and Ch. 2 l.850 both describe the three ascent phases** and the endo/exo split. Ch. 3 is not involved; this was left out of the Ch. 3 de-duplication pass.
  - The Ch. 4 review (C1) found that Ch. 4 l.36 says the same: open-loop on the endo arc, closed-loop on the exo arc.
  - Recommendation: Ch. 4 owns it, and Ch. 1 and Ch. 2 reduce to pointers.
  - Not applied: the user kept Ch. 1 and Ch. 2 out of that pass. B9 (Ch. 2 l.120 calls the kick "the limiting case" of an instantaneous α change) waits for the same reason.
- **T16. Ch. 4 citations that need the source in hand** (Ch. 4 review, 2026-10-02; not changed):
  - **R4:** the exponential pitch law (§4.4.5) has no source. Cite one, or say the law is introduced here.
  - **R8:** `BettsSurvey1998` at Ch. 4 l.43 (onboard simplifications, correction terms). `suresh2015integrated` or `tewari2011advanced` may fit better.
  - **R10:** `ChandlerSmith1967IterativeGuidanceMode` for "the classical Apollo expression" of t_go (l.160). It sits inside the A4 paragraph, which was left alone.
  - **R11:** `Ulrich` on the implemented CPR ramp (Eq. `cpr`). Check that it gives the ramp.
  - **R12:** l.211, "Steering laws define the time history of the vehicle flight-path angle~\cite{Ulrich}". The laws command attitude.
  - **Bennett 1970:** the new Apollo paragraph cites `bennett1970lunar` for the vertical-first thrust priority. The attribution comes from the `apollo_guidance` docstring (Luminary P12). Verify it against the paper.
  - **`mahajan2025peg`:** its `booktitle` is "AAS/AIAA Astrodynamics Specialist Conference", inferred from the PDF name (ASC25). The PDF says only "(Preprint) AAS 25-844".
  - **`orbiterwiki_peg`:** a wiki page, last edited 26 Sep 2021, now the source of the classical scalar variant. The page was checked on 2026-10-02 and gives sin(pitch) = A + B·t + C, C = (μ/r² − ω²r)/a₀. Decide whether a wiki source is acceptable; the variant is not flown.
- **T17. Closed for `gt_norot` 2026-10-05 (thesis `4e30b7e`); `gt_sea_level_engine` stays as decided.** Two cases have no reference of their own environment (Ch. 5 review X6, 2026-10-03).
  - `gt_norot` and `gt_sea_level_engine`. Ch. 5 §5.2.4 quotes the shortfall against "the reference of the same environment" and has no clause for them; Ch. 6 `tab:gt_results` handles them locally.
  - User decision: address it later by adding a reference for those cases, not by rewording.
  - 2026-10-04: plan in `dev-notes/pmp-references-750x1500-plan-2026-10-04.md`. A new `pmp_norot` reference (750×1500, five seeds, refined) covers `gt_norot`. The user chose not to build one for `gt_sea_level_engine`, so `tab:gt_results` keeps its local treatment of that case.
  - 2026-10-04 (round 3): Ch. 5 §5.2.4 now names the non-rotating reference, and `tab:case_matrix` lists `pmp_norot`. Ch. 6 waits for the runs (T22).
- **T18. The rotation-credit disclosure is now stated nowhere** (Ch. 5 review O7, user decision 2026-10-03: "drop it").
  - Ch. 5's "Two conventions" paragraph is commented out, and Ch. 3's and Ch. 6's pointers to it are removed. Ch. 6's `\discuss` notes still name the convention.
  - The single-seed limitation survives in Ch. 6 §6.7.
  - Raised again by the Ch. 6 review (2026-10-04, RC1/RC2); both rejected, so this stays parked. The definition exists (Ch. 2 l.258, Ch. 3 l.449); its consequence does not: insertion 129.2 m/s short of circular while the h_a/h_p columns read 500 km. Also, `tab:loss_budget` Gain = ω r_target cos φ sin ψ = 311.5 m/s, not Eq. `dv_gain` (409 m/s), and the residual (−112 to −138) is mostly that 129.2 m/s credit gap, not the pseudo-force work Ch. 2 l.677 names.

## Thesis: check when compiling in Overleaf

- **K1. Table widths are estimated, not compiled.**
  - `tab:full_results` is sideways, with `tabcolsep` 4pt, at about 94 % of the text height.
  - `tab:segmented_results` and `tab:loss_budget` are at about 94 % of the text width.
- **K2.** `tab:events` with the new second-stage ignition row.
- **K3.** The shortened §2.8 page: two `[H]` figures and the event list.
- **K4.** The redrawn `frame_strategy.png` (switch now labelled at insertion) and the new `eq:tangent_openloop` in Ch. 4.
- **K5.** Ch. 4 after its review:
  - `tab:guidance_laws` with its new "Flown as" column;
  - the new `eq:apollo_priority`;
  - the shortened §4.4.4 (PEG);
  - the two new bib entries: `@misc` with `url`/`urldate`, as the SpaceX entries use.
- **K6.** The Ch. 5 review, round 1 (2026-10-03):
  - `tab:fixed_conditions` now has a wrapping `p{0.5\textwidth}` value column and a factor block;
  - `tab:stage_params` has three `\multicolumn{2}{c}` rows (C_D, C_L, reference area);
  - the new `tab:numerics` in Ch. 3 §3.3.1;
  - Ch. 5's new `\begin{comment}` block around the reporting conventions.
- **K7.** The Ch. 6 review (2026-10-04): `fig:showcase_laws` as a 2×2 grid; the longer explanatory paragraph of Ch. 5 §5.2.4; §6.7.1 now one sentence ahead of its notes.

## Code repository

- **C1.** The `shed_fairing_if_due` docstring says MECO is at "71–135 km". Six reported cases cut off at 60.6–66.3 km.
- **C2.** The `simulation_parameters.py` §6 header still says "guidance-start trigger". `ATMOSPHERE_EXIT_METHOD` is read only by the fairing rule under `"atmosphere_exit"` and by the reference-cache key.
- **C3. Post-separation drag.** The swarm paths are drag-free after separation; the brute-force path keeps drag.
  - The thesis discloses it (decided 2026-10-01).
  - Optional fix: apply drag in `_stage2_ode_guidance`, or stop the budget's drag integral at separation.
- **C4.** `tables.SWARM_POINT_KG` is hard-coded, because the swarm archives are untracked.
- **C5.** The `APOGEE_CHECK_COAST_FRAME` config default is still `"inertial"`; the matrix flies `"rotating"`.
- **C6.** The message of `71da0d5` describes only the figures. That commit also holds the α fix, the repair and the worktree changes.
- **C7.** Delete `Tese/src/Output/_clean_rerun_20261001/`, the staging copy of the clean re-runs.
- **C8. The rocket-equation time-to-go uses the wrong burn-time constant** (Ch. 4 review, 2026-10-02).
  - Where: `rocket_ascent.py` l.1139, l.1175, l.1200; `pso_coast_solver._compute_tgo_stage2` l.343–352.
  - It computes T_BUP·(1 − e^(−V_G/V_e)) with T_BUP = m_prop/ṁ. The exact inversion of the rocket equation needs τ = m/ṁ, as `peg_guidance_new` (l.83, l.91) and Ch. 4 Eq. `tgo_peg` already use.
  - Effect: t_go is short by the factor m_prop/m. That is about 4 % at second-stage ignition (96 570 kg against 92 670 kg of propellant) and about 20 % at `show_apollo`'s insertion (15.4 t left).
  - Cases affected: `show_apollo` (coefficients and freeze timing). Also `show_ref_track_apollo`, whose final burn ends when this estimate expires (`reference_track_solver.py` l.242–253).
  - Ch. 4 Eq. `tgo_rocket` documents the code faithfully and calls it "exact". The decision (fix and re-fly, or disclose) sets the thesis wording.
- **C9.** In `simulation_parameters.py`, the l.304 comment calls `"rocket_equation"` the "current default", but l.310 sets `TGO_ESTIMATOR = "peg_new"`. The matrix overrides it to `"rocket_equation"`. Separately, `apollo_guidance.estimate_apollo_time_to_go` (the truncated form) is called only by its tests.
- **C10.** The `simulation_parameters.py` l.203 comment still gives γ_p ∈ [1.54, 1.57] rad for the instantaneous kick. The bounds are [1.50, 1.57] (l.689, l.760, l.808).
- **C11. The achieved-inclination diagnostic uses the launch heading far from the launch site** (found 2026-10-04 while preparing XR1).
  - `rocket_ascent.py` l.2731 passes `heading_stop = LAUNCH_AZIMUTH` to `earth_rotation.achieved_inclination_from_local_state` at the stop latitude. Latitude follows the great circle (`get_latitude_from_downrange`); the heading does not.
  - gt_baseline, evaluated the same way at insertion (latitude 48.4°, 3 896 km downrange): 61.09°, a "drift" of +9.49°. With the great-circle heading at that latitude: 51.35° (−0.25°). At the launch latitude: 49.83° (−1.77°).
  - It is computed only on the legacy `run()` path and is not archived; the swarm architectures never compute it. The pmp archives carry no latitude row.
  - Blocks XR1 (Ch. 6 reporting the inclination gap and the lateral load, so that Ch. 7's Future Work stays true). Peak lateral load under thrust for gt_baseline: 21.5 kN (0.71 m/s², t = 820 s).
- **C12. FIXED 2026-10-04, uncommitted.** `_style.LAW_LABELS` and `CASE_LABELS` printed "Polynomial shooting" for `exp_shooting`; both now read "Exponential pitch", as Ch. 4 and `tab:showcase_laws` do. All 18 results figures were re-rendered into the thesis. Five changed: showcase laws, law ranking, arc structure and the accuracy trade carry the label. The fifth, `results_solve_cost.png`, was stale: it showed gt_apogee's search as 57 s, while the archive from the 2026-10-01 clean re-run records 61 s.
- **C13. `tab:architecture_cost` prints the indirect row's tail improvement as `0.00000--0.00067`** (found 2026-10-05, when `pmp_vacuum` moved to 750×1500).
  - `tables._pct_range` keeps enough decimals for the largest value, 6.7×10⁻⁴ % (`pmp_vacuum`), and the smallest, 1.0×10⁻⁷ % (`pmp_norot`), then rounds to zero.
  - Until 2026-10-05 all three were below 10⁻⁵ % and the cell read `<10^{-5}`.
  - Fix in `_pct_range`, e.g. print `$\le 0.00067$` when the low end rounds to zero, then re-render the tables.

## Closed 2026-10-01

- §2.8.2–2.8.3 removed and relocated; the atmosphere-exit claim corrected everywhere (thesis `2f951df`).
- Post-separation drag disclosed in `tab:loss_budget`; today's additions tightened (thesis `46062bb`).
- The regenerated cost values (0.016→0.017 h, 0.03→0.032 h) are quoted in no prose.
- §3.4 review (R1–R17 except R3) applied; thesis `b29f810`.
- §3.1–3.3 review (S1–S22) applied 2026-10-02; thesis `625ed26`.
- Ch. 3 cross-chapter de-duplication (A1–A11, B1–B2, C1–C17, O1–O2) applied 2026-10-02; thesis `6327c4e`, figure script `0b91c5f`.
  - The plan is in `~/.claude/plans/let-s-review-section-3-4-serialized-blanket.md`.
  - `fig_frame_strategy.py` was relabelled and re-rendered.
- Ch. 4 review applied 2026-10-02 (thesis `08ba055`, label fix `1e34ad8`); the spec is `dev-notes/ch4-implementation-spec.md`.
  - Ch. 4: A1–A3, A5–A7, B1–B8, B10, C2–C8, O1–O12, R1–R3, R5–R7, R9, R13, E1–E9, K1–K5.
  - Ch. 3: B4. Ch. 6: B7. Bib: `mahajan2025peg`, `orbiterwiki_peg`.
  - Excluded by the user: A4, A8, C8 (code), and anything in Ch. 1 or Ch. 2 (C1, B9).
  - Not implementable without the sources: T16.
  - Ch. 4 went from 6431 to 5270 words; the thesis from 35578 to 34442.

## Closed 2026-10-03

- Ch. 5 review, rounds 1 and 2, applied and pushed as thesis `12f255e`.
  - Decisions are stored on the "Chapter 5 Review" artifact (https://claude.ai/artifact/TyN3GYgPDrfmm3xadCy8KJ), db collection `reviews`, one doc per item ID.
  - Rejected: O1 (title), O10, X7, X8. Left as is: D10, E3. Parked: T17 (X6), T18 (O7).
  - Ch. 5 is now §5.1 (Vehicle, with 5.1.1 Engine Model, 5.1.2 Payload Fairing, 5.1.3 Baseline Mission) and §5.2 Experimental Design. Numerical settings moved to Ch. 3 §3.3.1.

## Validation against Falcon 9 data, 2026-10-09

Sources: SpaceX *Falcon User's Guide* (May 2025) Table 10-4, sample LEO timeline; webcast telemetry of Intelsat 35e (expendable, 2017) from `shahar603/Telemetry-Data`. Simulator values from `Output/results_matrix_chapter6_20261007/`. Nothing edited.

- **T49. Fairing jettison: the model sheds it at 140–154 s (65 km); SpaceX's sample LEO timeline sheds it at T+195 s.** Ch 5 §5.1.2 (`ssec:fairing_jettison`) cites `kluever2018space` for 65 km. The real criterion is a free-molecular heating limit, reached higher. Carrying 1.9 t for ~45 s more of the Stage-2 burn costs roughly 10 m/s, i.e. tens of kg of final mass: small, optimistic, and the same for every case. A one-line disclosure would do.
- **T50. Max-Q: the model peaks at 41–55 kPa (61–71 s); three expendable flights peak at 28–31 kPa (80–84 s), throttled down between 48 and 68 s.** Flight q recomputed from webcast speed and altitude with the simulator's atmosphere (dataset's own: 28.5–32.7 kPa). The model flies no payload and no throttle-down. Same overlay: MECO 3.20–3.42 km/s at 146 s against 2.63–2.72 km/s at 166–168 s; altitude and flight-path angle of gt_baseline follow the flights closely. Figure `Plots/results_figures/validation_falcon9.py` (not in make_all), data `Reference_Data/falcon9_webcast/`; both uncommitted.
- **T51. The guide's sample LEO mission coasts 2 572 s and ends with a 4 s burn; the PMP baseline coasts 1 823 s and ends with a 4.0 s burn, gt_baseline 2 000 s (at its bound) and 2.9 s.** Supports the burn–coast–short-burn structure the optimum finds. The 2 000 s coast bound (user decision 2026-10-07) is shorter than this real coast; worth one sentence if Ch 6 or Ch 7 cites the comparison.
- **2026-10-10: T49–T51 are now stated in thesis §6.8 "Results Validation"** (`sec:validation`, items Fairing, Throttle, Objective and constraints; uncommitted), with throttle-down added to §7.2 Future Work. Planned runs: `dev-notes/validation-runs-plan-2026-10-10.md`. The section says the flights carried "a satellite of several tonnes" and that they flew the pre-Block 5 Full Thrust version; neither is cited. Add a source, or keep the wording general.
- **2026-10-10 (later): §6.8 reduced to the PMP reference** (user decision; gt and PEG removed from the figure and tables). Every claim now has a source: the three flight reports are cited (NSF_EchoStar23_2017, NSF_Inmarsat5F4_2017, NSF_Intelsat35e_2017: expendable flights, 5.5–6.8 t payloads, v1.2 Full Thrust, 11–12 s from MECO to SES-1, fairing 39–48 s into the burn), and the model claims point to their sections. The two open citations above are closed. Uncommitted.

## Held-flags review, 2026-10-12 (Overleaf 8767593; session c97aa809)

Page "Held Thesis Flags", https://claude.ai/artifact/PCw9GgKErMJzy1U3dJMi7Y (db collection `reviews`, doc id = card ID with `-` separators). 18 held flags checked against the thesis; the user's decisions:

- **Implemented (thesis, uncommitted):**
  - **T35:** Ch 3 l.581 now names Brent's minimization method (golden section + parabolic interpolation); Ch 5 l.579 "Brent's minimization method".
  - **T18/T28:** Ch 2 l.249 states the launch-site credit as the convention of the whole model (target, budget gain, in-plane pseudo-forces; φ held at the launch site), optimistic by at most ω r (1 − sin ψ) cos φ for other headings.
  - **C18/T32:** Ch 3 section retitled "Local Refinement of Swarm Solutions" (label `ssec:pmp_polish` kept). §6.6 already covers the refined gravity turn; nothing else open.
  - Sweep: unchanged from before the edits (only T39's two dangling refs).
- **Rejected:** C8 (t_go constant stays as documented), C17/C19 (no change; §6.1 already explains the drag-free grazing coast and the 2 000 s bound), T38 (§6.2.4 sentence stays), T20/C11/T40/T41 (Ch 6 already reports the lateral load, §6.2 and the loss section; inclination left to Future Work; Ch 2's promise holds).
- **Hold:** T13, T47, T16 (R4, R8, R10, Bennett, Mahajan), T19.
- **Closed as resolved/moot, no decision needed:** T34, K12, C3.
- **T52 and T39: implemented 2026-10-12 (thesis, uncommitted).** Ch 3 l.357 now reads "applied to a swarm's solution once it has converged", and its single-shooting pointer goes to Appendix `sec:app_exp_shooting`; Ch 3 l.789 points to `tab:numerics`. Sweep: no missing refs, labels or cites.

## Chapter 4 repetition review, 2026-10-13 (Overleaf `e200fba`; session 04a056ae)

Page: "Chapter 4 Repetition Review", https://claude.ai/artifact/DDKFnbriHZK2eSdYGoUGRh (collection `reviews`, doc id = item id `C4-01` … `C4-20`). Item C4-15 is held on this flag.

- **T49. The reverse-rocket-equation time-to-go uses the propellant burn time, not the mass burn time.** Ch 4 Eq. `tgo_rocket` writes t_go = T_BUP(1 − e^{−V_G/v_e}) with T_BUP "the burn time remaining at the current propellant load", and the code does the same (`pso_coast_solver` ~l.342 and `rocket_ascent` ~l.1185: `T_BUP = remaining_prop / mdot`; `rocket_ascent` ~l.1160 uses `M_PROP_2 / mdot_2`). Inverting the rocket equation gives t_go = (m/ṁ)(1 − e^{−V_G/v_e}) with m the current total mass, which is what the PEG estimate Eq. `tgo_peg` uses (τ = m v_e/F_T). With the propellant-only scale the estimate is short by m_prop/m: about 4 % at second-stage ignition, more as propellant runs out. It reaches the Apollo law and any law on the rocket-equation estimator (Table 5.3: the baseline estimator). Apollo's own TBUP is the time to burn the whole mass. Fixing it changes flown results (show_apollo at least), so it needs a decision and a re-fly; until then Ch 4 should not merge the two equations.

## Chapter 3 repetition review, 2026-10-13 (Overleaf `73e9d9c`; session 058ba1da)

Page: "Chapter 3 Repetition Review", https://claude.ai/artifact/LfhFmNJky2341S8BZ5bqVF (collection `reviews`, doc id = item id `C3-01` … `C3-17`, `C3-E1`, `C3-E2`).

- **T53. Stale rotation-credit reasoning in the apogee-check cut-off (thesis Ch 3 §3.5 and code).** Ch 3 l.432–435 says the conversion credits the whole launch-site speed while the pseudo-forces credit only its along-track component, so the Kepler-apogee event brackets SECO from below. Under `EARTH_ROTATION_MODEL = "launch_site"` both use ω r cos φ₀ (Ch 2 l.251), so the reason no longer holds. The thesis sentence is item C3-E1. The same reason sits in the docstring of `rocket_ascent._finish_single_burn_rotating` (~l.2268) and the comment at ~l.2764; the code path itself is unchanged and still root-finds SECO on the rotating coast. Docstring fix not made (code, not asked).
- **Outcome, 2026-10-14:** C3-02, 03, 04, 06, 07, 10, 15, 16, E1, E2 approved and pushed as thesis `f66a56c`; C3-01, 05, 08, 09, 11, 12, 13, 14 rejected; C3-17 no change. T53's thesis half is closed by C3-E1; the code docstring stays open.
- **T53 closed, 2026-10-14.** The docstring and the RuntimeError message of `_finish_single_burn_rotating` now give the actual reason the event brackets SECO from below: `ecef_to_eci_velocity` keeps γ_ECI = γ, which overstates the inertial radial speed while the vehicle climbs, so the Kepler apogee runs ahead of the rotating coast's apoapsis. CLAUDE.md updated to match. Strings only; `test_apogee_check_coast.py` 11/11. Round 2 of the review (thesis): §3.4.1 "population-based", App. A deadline sentence cut, paragraph break restored after the §3.6.1 objective, Eq. 3.10 set on one line.

## Chapter 7 review, 2026-10-14 (Overleaf `0330547`; session 4a85085a)

Page: "Chapter 7 Review", https://claude.ai/artifact/67nGYav3a3XfiL1Hd5yrzj (collection `reviews`, doc id = item id `C7-01` … `C7-19`).

- **T54. Chapter 3 describes a global-best PSO; the code flies pagmo's defaults, a constricted local-best swarm.** Ch 3 Eq. `pso_update` writes v ← ω v + c₁r₁(pᵢ − xᵢ) + c₂r₂(p_g − xᵢ) with p_g "the swarm's global-best position". All four solvers call `pg.pso(gen, omega, eta1, eta2, max_vel, seed)` and leave the rest at pagmo's defaults, checked in pygmo-env 2026-10-14: `variant=5` (canonical with constriction factor: ω multiplies the whole bracket, so the effective acceleration coefficients are χ·2.05 ≈ 1.50) and `neighb_type=2`, `neighb_param=4` (local best over a ring of four neighbours, not the global best). The text after the equation already says χ = 0.7298 is the Clerc–Kennedy constriction, so only the equation form and "global-best" are off. Fix = rewrite Eq. `pso_update` in constriction form and name the lbest ring (cite pagmo, `biscani2020pagmo`). Thesis only; flown results unchanged. Raised while checking the user's PSO-tuning Future Work item (C7-18).
- **Outcome, 2026-10-14:** C7-01…C7-20 approved (C7-02, 06, 09, 17 kept as is) and pushed as thesis `81d17e1`; C7-20 also states p_a(h) = p₀ exp(−h/h_s) in Ch 5 and renames h_s "scale height" in the table and Nomenclature. **C7-21 (the T54 fix) rejected by the user**, so T54 stays open: Ch 3 still describes a global-best swarm, while Ch 7's new "Swarm settings" item proposes varying the neighborhood topology.
- **T54 fixed, 2026-10-14 (user chose the full fix, option 3):** the three C7-21 edits applied to Ch 3 §3.4 on Overleaf `a114d12` (constriction form, p_l, ring of four with `biscani2020pagmo`, `clerc2002particle` on the equation). Sweep clean, CRLF kept. UNCOMMITTED. Provenance found: Morgado, Marta & Gil 2022 (SMO, p. 18) used "the PyGMO default values", c1 = c2 = 2.05, w = 0.7298, v_max = 0.5, and 250 particles × 1000 iterations; the thesis does not yet cite them for these values.
- **T54 closed, 2026-10-14:** pushed as thesis `2387955`, with v_max in the settings table cited to `biscani2020pagmo` instead of `clerc2002particle`.

## Extended Abstract review §4.5, 2026-10-24 (Overleaf `1776dfb`; session 53c90b03)

Page: "Extended Abstract Review", https://claude.ai/artifact/7bvybMEdY2V2B4nT3ds2KB (collection `reviews`, items Z-1, Z-2). Explanations written for abstract §4.5 that Chapter 6 lacks:

- **T55. Why one m/s of loss costs 6–8 kg (Ch 6 §6.1 Discussion "about 7 kg", §6.6 Loss Budget "6–8 kg").** Fixed initial mass, rocket equation: δm = m_f δV/(g₀ I_sp). m_f = 3.9 t structure + propellant left = 19.8–26.5 t; g₀ I_sp = 3.41 km/s (I_sp 348 s) → 5.8–7.8 kg per m/s. Home: §6.6 after "6–8 kg of propellant", cite Turner, Edberg.
- **T56. Why the exponential law steps to −40° at second-stage ignition (Ch 6 §6.5 Discussion states the step only).** Archive show_exp_shooting: γ = 41.25°, θ = 1.03° at ignition, so a ≈ 1°; the law's initial pitch is the free constant a ∈ [0, 1.6] rad (Ch 4 Exponential Pitch Law), not tied to γ. Why the swarm chose it (turn a steep staging horizontal at once, gravity loss bought with 211 m/s of steering loss) is an INFERENCE, not checked.
- **T57. Why the shortfall follows the staging altitude (Ch 6 §6.6 Discussion states the correlation).** Join it to §6.1's "burning low and early keeps the climb under thrust short": gravity loss is the along-velocity component of gravity, zero only in horizontal flight, so staging higher and steeper keeps the second stage climbing under thrust for longer. Cite Edberg, Ulrich (as §2.4).
- **T58. The thesis does not say what machine the wall-clock times were measured on (Ch 6 §6.6 Cost of the Architectures, tab:architecture_cost).** The hours (2.6–11.1 h per swarm case, 12.7–22.2 h per reference) mean little without the processor and how many jobs ran at once. Raised with abstract card AA-1.
- **T59. Why the coast-parameter swarms range from 2.6 to 11.1 h at one budget (Ch 6 §6.6).** Same 250 000 flights per case, so the spread is per-flight cost by law and arc structure; the thesis states the range only. Not measured here.

## Stage-2 drag and pressure thrust, 2026-10-25 (code only, nothing re-flown for the thesis)

- **T60. `rocket_specs.A_E_2` (vacuum-engine nozzle exit area) is assumed, not cited:** a 3.3 m exit diameter, 8.55 m². Only `THRUST_2_MODE="pressure"` reads it. Needs a source before any thesis run uses it; the deficit at a nominal ignition is ~100 N whatever its value.
- **T61. The archived thrust record of PSO Stage-2 arcs holds the vacuum rating** under `THRUST_2_MODE="pressure"` (the arcs are stored as `(sol, F_THRUST_2)` pieces). The flight is right; the record and any budget pressure-loss term for Stage 2 are not.

## Supervisor annotations, Chapter 2, 2026-10-27 (Overleaf `f7fb069`; session eb65e5f3)

- **T62. `Thesis_Methodology.tex` l.337 still lists `AZIMUTH_INCLINATION_MODE`** in the configuration table (Earth-rotation / frames row). C2-30 removed the achieved-inclination diagnostic from the thesis (Ch 2 §2.4.2 and Eq. `achieved_inclination`, Ch 6, Ch 7, the Appendix row and paragraph), so this is the last place that names it. Not removed: the card did not list it. Decision pending: delete the entry from the table, or leave it as a code setting. The simulator still computes and archives the diagnostic.

## Architecture E (§4.5.3) against the code, 2026-10-28 (Overleaf `main` = origin)

Every statement in `ssec:segmented` is implemented. Three gaps between the text and what the code would fly:
- **T63. Swarm-timed hand-off bound.** `tab:segmented_forms` says "up to the target orbit"; `_altitude_bounds` caps it at min(`MULTI_GUIDANCE_ALT_UB`, 0.98× the reference apogee) ≈ 490 km, floor `MULTI_GUIDANCE_ALT_LB` = 10 km.
- **T64. An intermediate vector PEG is configured into the defect `tab:segment_roles` names.** The table says a freeze below ~10 s destabilizes its corrector; `SEGMENT_INTERMEDIATE_FREEZE_THRESHOLD` = 2.0 s, used by every non-final law. Never reached by the flown law-terminated cases (peg_new is final there, frozen at 10 s).
- **T65. Eq. `segment_deadline` counts the reference's coast.** `t_ref(h)` is read along the reference's whole climb to apoapsis, so for a waypoint past its coast start (~165 km), and for the final law in the swarm-timed form (target 500 km), the countdown includes the reference's ~1 800 s coast and is not the burn time left. It drives apollo and the tangent laws (`pso_coast_solver` planned t_go); peg_new computes its own. A waypoint above the coast start is also an unpowered state. The text matches the code; the consequence is not stated.

## PSO theory tests, 2026-10-29 (session 452fac4f; `dev-notes/pso-theories-conclusions-2026-10-29.md`)

- **T66. The "swarm point → refined" comparison crosses two rotation models.** The 750×1500 seed-3 pmp_baseline swarm point (20 432.4 kg) was flown at `29e0bf5`, before `EARTH_ROTATION_MODEL = "launch_site"`. Re-flown under the current model it misses: 495.09 km, +36 m/s, γ 0.77°, J′ 10.0 (archived 0.78). Its propellant is unchanged (burn time only), but it is not an orbit under the model the refined 22 649.0 kg is. Wherever the thesis quotes the pair (Ch 3 refinement, Ch 6 §6.4), either re-fly a swarm point under the current model or say the start is a pre-model point. Also: test D shows ~2.05 t of the refinement's gain is coast length (cap 294 → 2 000 s), not polishing; the thesis may want that split stated.
- **T67. The refined references stop 7–90 kg short of their optimum, which lies on the coast cap** (2026-10-29; `dev-notes/pso-literature-notes-2026-10-29.md` §7a, tests I, J, K2). The extremals form one curve in (γ_p, coast). Propellant rises along it as the coast lengthens, so the optimum is where it meets the 2 000 s cap, not a stationary point in γ_p. The γ_p continuation's 0.5 mrad step is too coarse for a curve on which the coast moves ≈ 500 s per mrad, so it stops early. Traced in 0.05 mrad steps: pmp_norot reaches the cap at 19 397.6 kg (+52.3), pmp_vacuum at 24 543.8 kg (+7.4), pmp_baseline ≈ 22 740 kg (≈ +90, extrapolated; its second fine step failed). Bears on Ch 3 §"Local Refinement" ("the extremal with the shortest burn time is retained" is true of the steps taken, not of the curve), on the §6.4 rows and on every shortfall read against them. No number changes until the user decides.

## Chapter 1 literature review (applied cac2d74, 2026-11-23)
- §1.4 Thesis Overview still says "direct comparisons are limited to two laws on one vehicle and
  one orbit", which the new §1.3 contradicts (Hanson 1995, Ahmad 2018). Replacement sentence ready in
  dev-notes/literature-review-2026-11-22/proposed_litreview_short_2026-11-22.tex (companion edit).
- §1.2.3 (ll. 62–64) still lists the steering laws with old citations (Hull 2011 included); audit
  G-02 suggests one sentence pointing to §1.3.
- Bib fields from memory, to check against the publisher: hargraves1987direct (DOI, end page),
  castellini2014quantitative (Lavagna's first name), dresia2021multidisciplinary (volume/issue).
- Delporte 1992 and Sinha 1990 sentences unverified (Q-2 on hold, PDFs needed).

### §1.3.2 expansion (applied cc07f72, 2026-11-23)
- The velocity-budget paragraph names four losses (gravity, drag, thrust/back-pressure, steering) per Edberg; check it agrees with the loss terms Chapter 2 (`eq:dv_losses`) and the budget tables use.
- `zwack2017post2`: first author is Zwack (not Thomas); the text names no authors, so nothing to fix unless a "Thomas et al." creeps in.

## Dynamics block diagram check, 2026-11-24 (code `HEAD`)
- **T68. Stage 1 flies a lift force; the thesis says lift is not simulated (ab54d3f).** `rocket_dynamics` adds
  `F_L = q·C_L·A` with `C_L = 0.1` whenever `INCLUDE_LIFT and INCLUDE_DRAG`. Both are True in the config and in
  `run_results_matrix.BASELINE`, and every manifest of `results_matrix_chapter6_s2aero_20261029/` records
  `INCLUDE_LIFT: true, C_L: 0.1`. The lift does not depend on α, so it acts at α = 0 throughout the
  Stage-1 gravity turn. The Stage-2 ODEs pass `F_L = 0`. Either the thesis wording or the flown model has to
  change; nothing changed until the user decides.
  - Measured 2026-11-30 (`run_stage1` at gt_baseline's kick, results-matrix BASELINE): the lift raises the
    staging state by +4.9 km, −23.8 m/s, +2.24° (63.7 → 68.6 km). The archive matches the with-lift flight.
    Proposal for an α-dependent model: `dev-notes/lift-alpha-proposal-2026-11-30.md`.
- **T69. The dynamics block diagram zeroes ρ and p_a above h_atm; the code does not (user's choice, 2026-11-24).**
  `atmosphere.atmospheric_density`/`ambient_pressure` are the plain exponential at every altitude; ALT_NO_ATMOSPHERE
  (65 km) is only the fairing crossing. Above 65 km Stage 2 still feeds p_a to the nozzle (`_ambient_pressure_for_run`)
  and flies drag under `STAGE2_DRAG = True` (the Chapter 6 set). If the figure goes into the thesis, the text must
  not claim the simulator cuts the atmosphere off, or the code has to change (and every archive be re-flown).

## Chapter 5 walkthrough, 2026-11-25 (thesis def6128; nothing edited in the thesis)

- Case A: Ch 5 and `arch_waterfall.png` give 4 to 10 variables (any open-loop constants). `segmented_guidance_solver._LAW_PARAMS` appends constants for cpr and exp_shooting only, none for the tangent laws.
- Target orbit: Ch 5, Ch 6 text and Abstract say 280 km (Ch 5 since cb1a385); `simulation_parameters.TARGET_ORBITAL_ALTITUDE` is 500 km, as is the documented Ch 6 results set.
- Direct insertion, law-terminated: Ch 4 §Cost Function says propellant alone; Ch 5 and `direct_pso_solver.compute_direct_objective` use the four-term J.
- Ch 6 (commented out of Thesis.tex) still flies the segmented waypoint and law-terminated form, which Ch 5 says does not exist.
- Appendix A "Simulator Description" is empty, and Ch 5 intro points to it.
- Trees: Lift shown as on/off input (thesis says lift not simulated); eight laws vs nine in the appendix table; triangular kick exists only under apogee circularization, which is not an ascent case.
- `common_phases.png`: says "architecture", and draws the hand-off and two laws as common to every ascent. t_k (ascent_variables_b) vs T_k (guidance tree).

## Section 5.4 ascent cases: code against thesis, 2026-12-02 (thesis b5413c6; user: deal with the code later)

- **T70. No hand-off at the stage change.** §5.4.1 hands off at staging. `segmented_guidance_solver` switches at
  activation altitudes (set or searched), so the hand-off can fall inside either stage.
- **T71. Waypoint in the code, none in the thesis.** Non-final segments aim at an indirect-PMP waypoint from
  `pmp_reference.npz` (also the source of the deadlines); §5.2.4 says no waypoint can be set.
- **T72. The §5.4.7 disclaimer ("No Case" pairs can be flown by the user).** True only through the segmented mode, with
  T70 and T71. Exact once the code hands off at staging. 28 pairs: four first-stage laws (CPR, linear, bilinear,
  exponential) by seven second-stage laws.
- **T73. Case C with a first-stage law other than the gravity turn is not implemented.** `indirect_pso_solver` flies
  `ra.run_stage1` (gravity turn). Needs c1 in the PMP vector and the law in Stage 1. An `indirect_pmp` segment only
  replays a stored alpha. Four of the five Case C ascents depend on it (Q-2 open: is gamma_p kept beside c1?).
- **T74. Tangent laws in segments are closed-loop, angle-only**: `_LAW_PARAMS` adds constants for cpr and exp_shooting
  only. The thesis describes them as open-loop with searched constants.
- **T75. Cases A to C fly a non-rotating Earth; the matrix baseline has rotation on.** D1 turns it on, D2 removes the
  atmosphere; both re-search the 7 variables. The matrix must be re-flown (also due to the drag polar, 2026-11-30).
- **T76. Target orbit: thesis 280 km, code and archives 500 km** (see the 2026-11-25 walkthrough).
- **T77. w_gamma = 3 in Case B.** Reason in §5.4.4 (N-2). "Favors the altitude" was measured at 500 km with the gravity
  turn (`simulation_parameters.py`, PSO_DIRECT_W_FPA comment); check at 280 km. The weight is lowered for every law of
  Case B, while the reason given concerns the gravity turn only.
- **T78. Closed-loop laws in Case A** steer the first burn at the final orbit; the A-B comparison for them measures the
  law as flown, not a coast it planned (§5.4.3 says so; Chapter 6 should repeat it).
- **T79. Chapter 6, abstract and Chapter 7 still use the old cases**: `tab:pso_settings` (old letters, hand-off altitude
  note), segmented section, gt_apogee rows; abstract l. 21; Ch 7 l. 27, 111, 158; "reference" wording in Ch 6 and App. A.
- **T80. Unused figure files**: `architecture_arc_structures.png`, `arch_waterfall.png`. Table tab:case_summary width
  not checked (no LaTeX here).
- **T81. First-stage constants need their own bounds (Case C).** The second-stage bounds exclude the gravity turn
  (theta_i <= 70 deg, eta <= 0.9; the vehicle is at 87 to 89.5 deg after the kick). Flown: CPR 0.02 to 1 deg/s; theta_i
  45 to 89, theta_f -20 to 70 deg; eta 0.1 to 0.995; a 0.8 to 1.8 rad, b -0.05 to 0.005 1/s. Needs rows in Ch. 5's table.
- **T82. gamma_p is nearly redundant beside c1** (Q-2 still open): along an exponential first stage, 0.5 mrad of gamma_p
  moves the propellant by 0.1 kg. Kept as a variable, as the text has it.
- **T83. Refinement of c1 is not described.** Ch. 4 has the gamma_p continuation only; the code adds a compass search
  over gamma_p and c1.
- **T84. Coast bound set to 2000 s** for A, C and D (`BASELINE_CH5`); the last Chapter 6 set used up to 5000 s.
- **T85. Case B search method.** The gravity turn and Apollo use the grid (two variables); check the text. The
  peg_new grid minimises the same four-term J; Ch. 4 describes a propellant-only cost for a law-terminated cutoff.
- T73 is closed in code (2026-12-03, uncommitted): `STAGE1_LAW`, `Simulation/stage1_law.py`. T76: the suite flies 280 km.
- **T86. The coast bound decides some refined extremals.** C_gravity_turn and D2 (token starts) run to the 2000 s bound,
  as the 500 km references did; the text must say the bound is active. D1 ends at a 1456 s coast where solves crash.

## One swarm, one SLSQP run, 2026-12-06 (thesis origin `62602ac`; nothing edited in the thesis)

- **T87. The Local Refinement section (`Thesis_Optimization_Background.tex` l. 322-342) describes Levenberg-Marquardt
  (PMP) and Nelder-Mead (open-loop laws); the Chapter 5 runs use one SLSQP run after every swarm.** Code since
  2026-12-04, stopping rule since 2026-12-06 (`hybrid_search.slsqp_polish`): minimise the burn fraction subject to the
  three orbit conditions, central finite differences (step 1e-6 on the [0, 1]-scaled variables); stop when an iteration
  gains under 0.01 kg with the summed orbit miss under 0.1 of the tolerances (CONVERGED), or after 10 iterations each
  under 0.01 kg with the miss down by under 0.1 over them (STALLED). Sources for the text:
  `dev-notes/hybrid-pso-sqp-sources-2026-12-04.md`. The LM refinement now runs only with `launcher.py --lm-refine`.
- **T88. Acceptance tolerance on the flight-path angle.** The thesis (l. 336) says 1e-4 deg; the code's feasibility
  tolerance `FEAS_DG_DEG` is 1e-3 deg (1 m and 1 cm/s agree). SLSQP's stop demands a tenth of the summed tolerances.
- **T89. l. 271 ("no convergence criterion stops it earlier") now holds for the code.** The stall hand-off that broke it
  in the Chapter 5 suite (2026-12-04 to 2026-12-06) is removed.
- **T90. A_apollo cannot meet the 1 m altitude tolerance.** Under `GUIDANCE_REFRESH_MODE="cycle"` its final altitude
  moves in steps of about 2 m between decision vectors 1e-6 apart (the discrete guidance cycles). Its 250x1000 swarm point
  misses by 3.1 m and the polish stalls at 2.7 m, so the case ends INFEASIBLE/FAILED with its swarm point. Chapter 5
  must either report it as such or state a looser altitude tolerance for the closed-loop laws.
  **Decided (user, 2026-12-06): a 10 m altitude tolerance for the closed-loop laws** (A_apollo, A_peg_new;
  `build_chapter5`). Chapter 5 must state it beside the 1 m / 1 cm/s / 1e-3 deg of the others, with the reason (the
  guidance cycle) and its worth (about 0.04 kg).
  2026-12-08 RESOLVED in the thesis: Case A states it (Chapter 5 Structure Review card A-1, Overleaf 7851b76).
- **T91. B_cpr cannot reach the orbit.** The CPR law never pitches below the horizon (`max(theta_cmd, 0)` in
  `Guidance/cpr_guidance.py`). Without a coast the burn must end slightly pitched down, so B_cpr ends climbing at
  gamma = +0.44 deg, whatever the pitch-rate bound (1, 2 and 3 deg/s). Left as is (user, 2026-12-06): Chapters 5/6
  report the case as missing the orbit and give this reason. B_exp_shooting had the same limit and its box was widened
  (2026-12-05); CPR's is in the law, not the box. Also: the Chapter 5 suite's CPR pitch-rate lower bound is 0.001 deg/s
  (Chapter 6 matrix: 0.02), if the text gives the bounds.
  **Decided (user, 2026-12-09): reported in Chapter 6 as a finding**, not a defect. Production batch (b0b3e66):
  18 277.1 kg; the pitch rate goes to its 1 deg/s bound, the thrust then stays horizontal and the climb freezes at
  gamma = +0.44 deg. Orbit 229 x 331 km (circularising it would cost 192.5 kg). The finding: near circular speed
  g - v^2/r vanishes, so only thrust below the horizon can remove the last of the climb, and CPR never pitches there;
  the B laws that reach the orbit all end pitched down (linear -12.9 deg, bilinear -12.3 deg).
  **Open (user, 2026-12-09): a circularisation burn would fix the miss; to be decided with the thesis coordinator.**
  The harness's own trim (two burns at the apsides) costs 192.5 kg, leaving 18 084.6 kg.

## Section 5.4 against the suite, before the production batch, 2026-12-06 (thesis origin `62602ac`; nothing edited)

The 21 flights, their pairs (Figure "ascent_case_combinations"), design vectors and their order, the shared A/C timing
and kick bounds, B's grid (500 x 21) and w_gamma = 3, and C's costate box and normalization all match the suite.
- **T92. The bounds table Chapter 5 cites is Chapter 6's old one** (`tab:pso_settings`, `ssec:optimizer_settings`). Now:
  coast [10, 3000] s, coast start [5, 100] %, CPR rate [0.001, 1] deg/s, bilinear eta [0.1, 0.97], B's exponential
  a [-0.5, 1.6] rad and b [-0.05, 0.05] /s; C's first-stage bounds (`STAGE1_*_BOUNDS`) are missing; its D column is the
  old Case D. Rewrite with Chapter 6.
  2026-12-08: Chapter 5 no longer cites it; it has its own bounds table, `tab:search_bounds` in the Summary
  (card M-1, Overleaf 7851b76). Chapter 6's old table is left for the Chapter 6 rewrite (T96).
- **T93. D2 changes more than drag and lift.** `INCLUDE_DRAG=False` also removes the nozzle back-pressure (vacuum thrust
  in Stage 1) and launches without the 1900 kg fairing, which every other case carries to its 65 km crossing (at
  second-stage ignition on the long-coast optima). The fairing alone is worth about 35 m/s, about 250 kg at insertion
  (rocket-equation estimate). Section 5.4.6 says only "no drag or lift".
  **Decided (user, 2026-12-07): D2 has no fairing** (without an atmosphere none is needed), as the code flies it.
  §5.4.6 should say D2 removes drag, lift and the nozzle back-pressure, and launches without the fairing.
  Also decided: the hybrid PSO to the last generation + one SLSQP run for every swarm case, with no other
  refinement (T87); B's grid + Brent cases unchanged; B_exp_shooting reported on b = 0.05; all five seeds of C
  and D. The method is written up in `dev-notes/chapter5-runs/simulation-approach.md`.
  2026-12-08 RESOLVED in the thesis: Case D states it (card D-1, Overleaf 7851b76).
- **T94. C_gravity_turn is level with A_bilinear_tangent.** Re-polished at the current code: 20 611.1 against
  20 610.6 kg, same kick (1.5395 rad), coast 2572 against 2558 s, pitch within 1.7 deg (rms 0.5 deg) over burn 1.
  This is what Section 3 (`ssec:tangent`) predicts: the bilinear tangent form is the optimal steering of the vacuum,
  uniform-gravity problem, and run through the coast it is the family the costates generate. Chapter 6 should say so;
  the optimal-control law leads the other second-stage laws by 37 (CPR) to 1931 kg (exponential).
- **T95. B_gravity_turn misses the orbit by construction**: gamma = +3.05 deg at 280 km, periapsis -74 km (two
  variables for three conditions, Section 5.4.4). With B_cpr (T91), 5 of the 7 B laws reach the orbit; Chapter 6
  reports both and ranks neither.
  **Decided (user, 2026-12-09): reported in Chapter 6 as a finding**, not a defect. Production batch (b0b3e66):
  19 240.1 kg at gamma = +3.05 deg, periapsis -74 km (not an orbit). The finding: with alpha = 0 the law has only the
  kick and the burn length; the burn length sets the cutoff speed, and the kick alone then fixes both the altitude and
  gamma at cutoff, so meeting 280 km and gamma = 0 together is a coincidence. The cost weights (100 on h and v, 3 on
  gamma) trade gamma away. Case A avoids it by coasting to apoapsis, where gamma = 0.
  **Open (user, 2026-12-09): a circularisation burn would fix the miss; to be decided with the thesis coordinator.**
  The harness's trim does not apply (periapsis below the surface). Impulsive estimates from the archived cutoff state
  (23 140 kg, Isp 348 s): one burn at cutoff that levels the velocity, 411.9 m/s = 2 630.7 kg, leaving 16 609.4 kg;
  coasting to the 634 km apoapsis, then 105.0 + 99.6 m/s, 1 346.6 kg, leaving 17 893.4 kg. The second adds a coast,
  which is what separates Case A from Case B.
  **Why, measured (2026-12-10): the gravity turn enters a circular orbit directly only at about 200 km.** With
  alpha = 0 through Stage 2 only gravity turns the path, gamma_dot = -(g/v - v/r) cos gamma, and the rate falls to
  zero at circular speed: gamma there is the lowest the flight reaches, and the kick alone sets it. A kick scan
  (b0b3e66 physics, Case B model, full Stage-2 burns; script in the session scratchpad, bgt/scan.py) gives:
  - gamma_p = 1.5447175 rad (88.506 deg): circular speed exactly level at **199.8 km**, burn 78.18 % of T_MAX_2,
    **20 217.8 kg** of propellant left (vehicle mass 24 117.8 kg). The only direct circular insertion this law has.
  - Steeper kicks reach circular speed still climbing: 1.5467 rad (the archived point) at 280.0 km with
    gamma = +3.05 deg; 1.550 rad at 421 km with +8.7 deg.
  - Flatter kicks level off below circular speed and dive: at 1.541 rad gamma = 0 at 116 km, 3 045 m/s short.
  - The archived point re-flies exactly (280.0 km, 7 737.435 m/s = sqrt(mu/r), gamma = +3.05 deg), and the
    grid + Brent optimum is inside both bounds: the miss is the law's, not the search's. Its speed is circular; the
    velocity points 3.05 deg up (7 726.5 m/s horizontal, 411.7 m/s vertical).
  - Context: with no payload, Stage 2 ends near 4 g (934 kN on 23.1 t), so gravity has little time to bend the path.
  The 20 217.8 kg is for a 200 km orbit, another mission, so it does not rank against the 280 km laws.
  **Pitch-and-hold prototype (2026-12-10, scratch, bgt/hold_test.py and hold_scan2.py): a Stage-2 pitch-over does
  not fix it.** Hold law alpha = min(theta_k - gamma, 0) in both stages (Stage 1 from 7.5 s, Stage 2 from ignition
  at gamma_ign + delta2).
  - Stage-1 hold alone reproduces the jump's result: level at circular speed at 199.83 km with 20 217.3 kg
    (jump: 199.8 km, 20 217.8 kg), at a held pitch of 86.72 deg instead of a jump to 88.51 deg. The hold releases
    4 s after the kick (11.5 s). The held pitch IS gamma at the release, so it keeps the name gamma_p (flight-path
    angle at the end of the pitch-over); only its values shift. The hold at 86.72 deg and the jump to 88.51 deg are
    the same flight from the release on (gamma 73.24 deg at 30 s, 49.45 deg at 60 s in both): the jump's path turns
    from 88.51 to 86.72 deg in the 4 s it takes the hold to get there (39 -> 61.6 m/s). So the archived points do not
    carry over (the archived 88.62 deg, held, climbs to 841 km). The box [1.50, 1.57] rad still holds
    B_gravity_turn's value (1.5135 rad), but its lower edge now lies where the hold starts to crash (1.500 crashes,
    1.505 flies); a case whose jump optimum is flatter than B's may reach it.
  - Adding the Stage-2 pitch-down barely moves the level point: delta2 = -2 / -6 / -10 / -15 deg gives
    200.0 / 201.5 / 205.0 / 213.2 km, costing 9 / 56 / 161 / 420 kg. Solving for 280 km stalls at 269.5 km with
    gamma = +2.6 deg. Both pitch-overs set how steep the climb is; the level point is set by the Stage-2
    acceleration over the last part of the burn, which neither changes.
  - **Wider pitch-down, and the decision (2026-12-11).** The full B_gravity_turn swarm with delta2 in [-10, 0] deg
    (Output/chapter5_kick_test/) ended on -10 deg: 280.0 km, gamma +2.86 deg, 613 x -53 km, 19 137.8 kg. Scanned
    further: delta2 = -20 / -30 / -30.55 / -40 deg levels at 227 / 276 / **280.0** / 343 km, with 19 393 / 18 030 /
    **17 937** / 16 241 kg. At -30.55 deg the held pitch is -0.6 deg (gamma 29.9 deg at ignition) and it is never
    released: the velocity turns onto it at a_T sin(alpha)/v plus gravity's (g - v^2/r)/v, both small at ~1 g and
    3.2 km/s, the gap closing with a time constant v/a_T of 185-330 s against a 273 s burn. So the "second pitch-over"
    is a constant-pitch, near-horizontal second stage, not a gravity turn. (Stage 1 releases in ~4 s: 40 m/s, 1.5 g.)
    **User decision:** A and B keep the gravity turn with one pitch-over; B_gravity_turn's miss is reported and
    justified as above; the second pitch-over is a new Case D3 (GT_STAGE2_PITCH_HOLD, delta2 in [-45, 0] deg, 5
    seeds), the proposed fix. Plan: dev-notes/chapter5-runs/batch2-plan-2026-12-11.md.
- **T96. Chapter 6 is compiled again (user's Overleaf commit 62602ac) while it still describes the old run set.**
  Its `ssec:optimizer_settings` / `tab:pso_settings` (Thesis_Results.tex ~l. 175–230) and its references to the
  Levenberg–Marquardt refinement (`ssec:pmp_polish`, l. 247, 324, 348, 856) contradict Chapter 4 once the SQP
  section (Hybrid Search Review, card S-1) is applied. Chapter 5 §5.2.3 still points to `ssec:optimizer_settings`
  (card E-8 moves it to the new §5.4.6). Resolved by the Chapter 6 rewrite after the Chapter 5 batch.
  The Abstract (l. 24), the Extended Abstract (`ssec:refinement`) and the Conclusions describe the same old refinement.
  2026-12-08: Chapter 5's pointer is gone (card N-2, Overleaf 7851b76). Chapter 6, the Abstract, the Extended
  Abstract and the Conclusions are still old.
- **T97. Two references print as ?? since Overleaf c8dde96** (Chapter 4 hybrid cards implemented): §4.2.1's
  `Table~\ref{tab:search_settings}` (card G-4) and §4.2.4's `Section~\ref{ssec:search_settings}` (card S-1). Both labels
  are created by card E-7 (new §5.4.6 Search Settings) of the Hybrid Search Review, not yet answered. Also still old
  after c8dde96: Chapter 5 Case C (l. 374, card E-4) and Appendix A l. 311–313 (card X-1) describe the
  Levenberg–Marquardt refinement under the label that now holds the SQP section.
  2026-12-07: the two ?? leave Chapter 4 with cards M-4 and M-5 of the Chapter 4 Structure Review (Overleaf 8bade7f,
  pushed); Chapter 5 Case C and Appendix A l. 311–313 are still old.
  2026-12-08: Chapter 5 Case C now gives J′ and SQP (card C-1, Overleaf 7851b76). Appendix A l. 311–313 is still old.
- **T98. Chapter 4 says Case B's law-terminated closed-loop flights need no penalty; Chapter 5 says they search the burn
  length with the penalized J.** Chapter 4 §4.2.3 (c8dde96, l. 305): "Where the end of the flight is fixed by construction
  to meet the target, as in direct insertion with a law that ends its own burn (Section~\ref{ssec:direct}), the propellant
  alone is the cost and no penalty is needed." Chapter 5 Case B (l. 326–330): objective is the penalized J with
  w_gamma = 3, and the closed-loop laws are searched on a nested grid over gamma_p and 21 burn lengths. Card M-3 of the
  Chapter 4 Structure Review removes the Chapter 4 sentence; check the code (`direct` architecture, grid cases) before
  the Chapter 5 round and state the right one in Case B.
  2026-12-08 RESOLVED, Chapter 5 is right: `run_direct_grid_optimization` minimizes `compute_direct_objective` (the
  penalized J, `PSO_DIRECT_W_FPA` = 3 in the chapter5 suite) for every B grid, peg_new's law-ended x = [gamma_p]
  included. The Chapter 4 sentence left in 8bade7f (card M-3); no Chapter 5 change needed beyond stating it once.
- **T99. D2's best seeds coast just above the ground: 0.7 and 3.3 km (R_EARTH = 6378 km).** Production batch (b0b3e66),
  2026-12-09. The five D2_no_atmosphere seeds split into two families:
  - Seeds 2 and 42: 22 628.1 / 22 633.5 kg. MECO at 45 km, coast from 18–19 km, lowest point 3.3 / 0.7 km. The
    coast sits on its 3000 s upper bound and gamma_p on its lower bound. SLSQP took +1 725 / +1 665 kg over the swarm
    point and ended at BEST_VISITED.
  - Seeds 1, 3 and 4: 20 972.3 / 21 186.9 / 20 989.0 kg. MECO at 74–77 km, coast from 210–229 km, coast 237–382 s.
  With no drag the objective credits a long coast just above the surface. The same family as `pmp_vacuum` at a
  3500 s bound (4.4 km), which was bounded at 2500 s for that reason (CLAUDE.md). The report's best-of-seeds
  (22 633.5 kg, mean 21 682.0, spread 1 661.1) picks the grazing point. The only guard is the crash event at the
  surface (`_event_crash`, altitude 0), so any coast that clears the ground is accepted. Decide: accept, re-fly D2
  under a lower coast bound, or rank only flights above a minimum altitude (seed 3, 21 186.9 kg, would be D2's best).
  **Decided (user, 2026-12-09): the low flight is the expected physics**: without an atmosphere there is no drag loss
  to trade against flying low. D2 is to be re-flown with a kick range that allows a more horizontal take-off (lower
  bound down, upper bound possibly reduced). Plan, not run: `dev-notes/chapter5-runs/refly-kick-bound-plan-2026-12-09.md`.
  **Decided (user, 2026-12-09): no minimum altitude.** The crash event at 0 m stays the only guard; the clearance
  each seed reaches is reported.
  **Added (user, 2026-12-11): a new case D5 = D2 with a 10 km terrain floor** (`ALTITUDE_FLOOR_KM`, highest terrain
  8.85 km). D2 keeps no floor, so the pair measures what the floor costs. The floor is a constraint of the search
  (swarm penalty, SLSQP inequality), read from each flight's samples after it has first climbed through 10 km. The
  costates carry no state-constraint multiplier, so a binding floor gives the best extremal of the family that
  respects it, not a proven constrained optimum: say so in Chapter 5. Quick test from batch 1's best D2 point: the
  coast bottoms out at 10.000 km, SLSQP converged, 21 969.7 kg.
- **T100. A_apollo inserts 13.6 m low against its 10 m altitude tolerance.** Production batch (b0b3e66), 2026-12-09.
  The swarm ended INFEASIBLE, STILL_IMPROVING: no particle met the 10 m `FEAS_DH_M` set for apollo and peg_new
  (user, 2026-12-06; apollo's altitude moves in ~2 m steps). SLSQP stalled at -16 m (25 iterations, FAILED,
  infeasible), so the harness kept the swarm point: 18 788.4 kg, circular at 279.986 km (e = 2e-6, gamma = 0).
  The harness trim closes the 13.6 m for 0.1 kg (18 788.3 kg left), so the miss does not move the ranking.
  Decide: report the swarm point with the 13.6 m stated, or the trimmed figure.
- **T101. The kick's lower bound, gamma_p = 1.5 rad (85.94 deg), binds in Cases C and D.** Production batch
  (b0b3e66), Case C complete 2026-12-09 (25 of 25). SLSQP exit CONVERGED_ON_BOUND on gamma_p for 19 of the 25 C runs:

  | C law (Stage 1) | Best [kg] | Seeds on the bound | Seed spread [kg] |
  |---|---|---|---|
  | bilinear_tangent | 21 269.3 | 4 of 5 | 10.1 |
  | exp_shooting | 21 268.5 | 5 of 5 | 0.0 |
  | linear_tangent | 21 114.1 | 5 of 5 | 0.0 |
  | gravity_turn | 20 611.1 | 0 of 5 (88.21 deg) | 0.0 |
  | cpr | 19 952.3 | 5 of 5 | 0.0 |

  Also on it: D2's two ground-skimming seeds (T99). No A or B run reaches it (88.2-89.0 deg). Every Ascent Case
  shares the range (1.5, 1.57) rad, so the bound is the same for all. With the optimal-control second stage the four
  steered first-stage laws want a kick of more than 4.06 deg from vertical; gravity_turn, with the kick as its only
  steering, does not.
  How much the bound costs is not known. One datum: C_bilinear_tangent s1 converged inside the range, at
  gamma_p = 88.30 deg, to 21 259.2 kg, 10.1 kg below the bound-limited 21 269.3 kg at 85.94 deg. So bilinear's
  propellant is nearly flat across 2.4 deg of kick. The top three laws are within 155 kg of each other, all on the
  bound, so a wider range could reorder them.
  Decide: report them on the bound (as B_exp_shooting's b, user 2026-12-07), or re-fly the bound-limited cases with
  a wider kick range.
  2026-12-09: the user asked for a re-fly plan (not run): `dev-notes/chapter5-runs/refly-kick-bound-plan-2026-12-09.md`.
  Why the steered laws press on the bound: tangent and exponential laws command their own pitch from the kick on
  (51.8-66.6 deg, alpha -16 to -28 deg right after it), and the instantaneous kick turns the velocity for free. A
  wider range buys part physics, part free rotation (v_k * dgamma, up to ~23 m/s at 39 m/s); the re-fly must report it.
  **Decided (user, 2026-12-09): Case C is not re-flown; Chapter 6 reports the bound and its reason as a finding.**
  The reason, per law: linear_tangent, bilinear_tangent and exp_shooting command their own pitch from the kick on
  (51.8 / 66.6 / 66.3 deg), so the thrust starts 16-28 deg below the velocity and turning the velocity down costs
  steering loss and lift-induced drag; a lower gamma_p would do part of that turn inside the instantaneous kick,
  which costs nothing. cpr starts its pitch at gamma_p (alpha ~ 0) and wants a bigger kick to start its pitch-over
  sooner, again a turn the kick gives for free. gravity_turn, steered by the kick alone, stays inside (88.21 deg).
  **Idea (user, 2026-12-09), not now:** a first stage flown by a guidance law needs no kick at all; it could start
  straight from the law's command, so the law's own pitch makes the turn and pays for it.
  D2 (gravity turn, no atmosphere, T99) keeps its re-fly plan.
- **T102. To do later (user, 2026-12-10): a stall hand-off from the swarm to SQP, tailored to this batch.** The swarm
  would stop as soon as it detects a stall and hand its champion to SLSQP, instead of running every generation. Not
  implemented. Note that a generic stall rule ran in the Chapter 5 suite 2026-12-04 to 2026-12-06 and was removed
  (T89: swarms stopped early); a new one would be set from the stall points this batch measured, per Ascent Case.
  Measured on the 2026-12-10 batch (`hybrid_hist_*` of the 41 swarms that end feasible; the champion's propellant):

  | Group | Generations | Last gain of 1 kg or more | Longest wait between 1 kg gains |
  |---|---|---|---|
  | A (6) | 1000 | 214-393 | 0-179 |
  | B swarms (3) | 1000 | 174-307 | 0-97 |
  | C, 5 laws (22) | 1500 | 637-1384 | 0-547 |
  | D1 (5) | 1500 | 701-1248 | 4-653 |
  | D2 (5) | 1500 | 741-1319 | 78-335 |

  So in A and B the last 1 kg gain came by generation 393: the last 60 % of the generations added under 1 kg. A window of ~200 generations
  without a 1 kg gain would have cut none of them early. In C and D the gains come late and in steps up to 653
  generations apart, so a fixed window that never cuts early would save little there. The criterion should be set
  per Case (or per budget), and SLSQP's gain after an earlier hand-off checked against this batch's finals.
  If implemented, the thesis line that no convergence criterion stops the swarm early (T89) changes with it.

- **T103. Three open-loop C laws fly at 2.5x the dynamic pressure of every other flight.** Production batch (b0b3e66),
  2026-12-10. Measured with the suite's dynamic-pressure and aerodynamic-force plots (Plots/new_metrics; drag polar at
  the flown alpha), from each archive. Shown on deck slide 7 and in the report's "q, drag, lift" section.

  | Flights (best seed for C, D) | Max q [kPa] | Max drag [kN] | Max abs lift [kN] | Drag loss [m/s] |
  |---|---|---|---|---|
  | A (7 laws) | 43.4-54.7 | 91-115 | 0-12 | 18-40 |
  | B (7 laws) | 39.5-44.8 | 83-94 | under 1 | 14-19 |
  | C gravity turn / C cpr | 54.7 / 48.2 | 115 / 104 | 10 / 55 | 39 / 26 |
  | C linear tangent | 142.4 | 527 | 750 | 125 |
  | C bilinear tangent / C exp_shooting | 118.0 / 118.5 | 331 / 334 | 430 / 435 | 98 / 98 |
  | D1 | 57.0 | 120 | 11 | 43 |

  D2 has no atmosphere. Mechanism, measured on the best seeds: at the kick (7.5 s) these laws command alpha = -20 to
  -34 deg (the T101 pitch-down), which flattens the climb. At max q they fly at gamma = 21-22 deg, 11.5-14.1 km and
  950-1010 m/s (C gravity turn: 35 deg, 15.7 km, 752 m/s), with alpha = +10 to +14 deg, so lift is positive and larger
  than drag. They still keep the most propellant in Case C (21 114-21 269 kg against 20 611 kg for C gravity turn)
  despite 2.5-3x its drag loss. The search has no max-q or q-alpha limit, so nothing restrains it. Open (thesis
  coordinator): report as a finding, or add a q or q-alpha constraint and re-fly the three laws. Linked to T101: a
  wider kick range (or no kick, the user's idea there) would change this early turn too.

  **q-alpha against a structural guideline (added 2026-12-10).** Maximum of q times |alpha| over the flight, counting
  only samples with q above 5 kPa, from each best seed's archive. Guideline: q-alpha below about 168 kPa-deg
  (3 500 psf-deg), Edberg and Costa (bib key `Edberg`) section 9.1.6, quoting Falangas.

  | Flight | Max q-alpha [kPa-deg] | At | q there [kPa] | alpha there [deg] | Lift / mass [g] | Against 168 |
  |---|---|---|---|---|---|---|
  | C linear tangent | 2 268 | 62.0 s | 128.2 | 17.7 | 0.22 | 13.5x |
  | C exp_shooting | 1 315 | 64.3 s | 107.1 | 12.3 | 0.13 | 7.8x |
  | C bilinear tangent | 1 259 | 64.6 s | 105.9 | 11.9 | 0.12 | 7.5x |
  | C cpr | 166 | 51.5 s | 42.5 | 3.9 | - | at the limit |
  | A bilinear tangent | 55 | 149 s | 6.5 | 8.5 | - | 0.3x |
  | D1 / C gravity turn | 33 / 30 | - | - | - | - | 0.2x |
  | All other A and B | under 5 | - | - | - | - | - |

  Alpha with q above 5 kPa reaches 24.1 deg (linear tangent) and 16.5-17.2 deg (the other two). These are lower
  estimates of the real loads: the model's lift slope (1.8 /rad) is below the ~2.9 /rad Edberg gives supersonic, and
  the linear polar does not hold at 12-18 deg. No real launcher is built for these three trajectories; the rest of
  the batch is inside the guideline. The nominal no-wind flights carry near-zero lift because the first stage flies
  alpha = 0; real design loads come from wind, which the model leaves out.

  **Added (user, 2026-12-11): a new case D4 = C_bilinear_tangent under q-alpha <= 168 kPa-deg** (`QALPHA_LIMIT_KPA_DEG`),
  one run, seed 4, compared with C_bilinear_tangent. A constraint of the search, not a clamp on alpha: the law flies
  unchanged. Peak q-|alpha| of the powered flight, Stage 1 from the law's own pitch, Stage 2 from the costates (no
  q-floor, unlike the table above). Chosen over the linear tangent, measured with a PEG second stage: the linear
  tangent's closest fit to a gravity turn peaks at 1 638 kPa-deg, and under the limit it must climb almost vertically
  through max q (12.8 t left, against 18.9 t for the gravity turn); the bilinear can follow a gravity turn (0.65 deg
  rms) and under the limit leaves 19.1 t with the limit active. Hanson et al. (1995, p. 319) make the same point on
  the linear tangent. Thesis wording: Edberg and Costa give 168 kPa-deg as "a rule of thumb" (p. 575, from a personal
  communication with Falangas); the simulator has no wind, so the limit bounds the steering alpha alone, a necessary
  condition, not a sufficient one. **Chapter 5 text to change:** `Thesis_Implementation.tex` l.148 says the loads
  "are checked only after the flight, since no path constraint can bound them"; D4 and D5 make that untrue.
  Quick test (re-polish of the batch-2 smoke point, 9x the limit): SLSQP converged to q-alpha = 168.000 kPa-deg,
  280 km circular, 19 117.7 kg.

- **T104. The drag model is realistic in size but low; max q sits above the flown Falcon 9 for a known reason.**
  Production batch (b0b3e66), 2026-12-10. Recomputed from each archive (drag polar at the flown alpha, the simulator's
  exponential atmosphere and ISA speed of sound); the recomputed drag loss equals the archived `dv_drag` in every case.
  Scratch script `aero_check.py` (session scratchpad, not kept).

  **Max q.** The flights other than the three C laws of T103 reach 39.5-57.0 kPa at 60-73 s, 12.2-16.0 km,
  Mach 1.8-2.7, and pass Mach 1 at 42.5-43.7 s (q 30.7-33.1 kPa).

  | Reference | Max q [kPa] | At | Mach |
  |---|---|---|---|
  | Flown Falcon 9 (Intelsat 35e, Inmarsat-5 F4, EchoStar 23; `Reference_Data/falcon9_webcast`, q recomputed with the simulator's atmosphere) | 27.9-31.2 | 80-84 s | 1.78-1.84 (Mach 1 at 59-62 s) |
  | Saturn V (Edberg 9.2.2) | 35.9 | 76 s | - |
  | Shuttle, throttled (Edberg) | ~33 | - | - |
  | Pegasus (Edberg, called "high") | 66.9 | - | - |
  | Edberg's guideline | - | 50-90 s | just past Mach 1 |

  The timing is inside Edberg's band. The level is 1.3-1.9x the flown Falcon 9 because this vehicle carries no
  payload and never throttles (the real flights carried 5.5-6.8 t and throttled through max q), so it is ~100-200 m/s
  faster at the same altitude.

  **Drag coefficient.** C_D0 = 0.2 constant in Mach is Edberg's guideline value (Ch. 3), which he notes is
  "significantly higher in the transonic region where losses are largest"; the thesis already states the constant
  (Thesis_Implementation.tex). Re-integrated along the same archived paths with Edberg's Titan II C_D(M) (Fig. 6.13:
  0.29 below Mach 0.8, M - 0.51 to Mach 1.068, 0.091 + 0.5/M above) plus the model's induced term:

  | Quantity | Model | Titan II C_D(M) |
  |---|---|---|
  | C_D at max q (normal flights) | 0.200 | 0.279-0.374 |
  | Drag at max q (normal flights) | 83-120 kN | 156-171 kN |
  | Drag loss, normal flights | 14.3-43.0 m/s | 23.2-48.0 m/s (x1.12-1.63; A gravity turn 21.5 -> 30.8, B apollo 14.3 -> 23.2, D1 42.9 -> 48.0) |
  | Drag loss, three C laws of T103 | 97.9-125.4 m/s | 104.7-138.8 m/s (x1.08-1.11) |

  At the C laws' max-q Mach (3.2-3.4) the Titan II value (0.24-0.25) is below the model's 0.26-0.32 with induced
  drag, so their gap is smaller. Both columns sit at or below the low end of Edberg's 40-200 m/s typical drag loss,
  as expected for a slender vehicle with a high mass per frontal area. The Titan II column is an estimate on fixed
  paths, not a re-flight: a search with a Mach-dependent C_D would trade differently. Open: state the constant C_D as
  giving a lower estimate of the drag loss (quote the x1.1-1.6), or adopt a Mach table, which changes the aero label
  and stales every archive (re-fly everything).

- **T105. CPR holds one pitch rate for the whole burn: the horizontal clamp is removed (user, 2026-12-10).**
  After the coordinator meeting: with the clamp, B_cpr's rate went to its 1 deg/s bound, the pitch reached the
  horizontal 28.5 s after Stage-2 ignition and was held there for 243 of the 272 s burn, which is not a constant pitch
  rate. Code (uncommitted at the time of writing): `Guidance/cpr_guidance.cpr_alpha(..., clamp_horizontal=False)`,
  switch `CPR_HORIZONTAL_CLAMP` (config default False, `BASELINE_CH5` pins False; True restores the old law), passed by
  `pso_coast_solver`, `rocket_ascent` (apogee check) and `stage1_law` (Case C). Decision vector and bounds unchanged:
  the search still picks the rate, and with the burn length it sets the final pitch. After A's coast the ramp restarts
  from the current gamma at the same rate, as before.
  - **Stale archives, re-fly later (user: "we refly later"):** A_cpr, B_cpr and the five C_cpr seeds of b0b3e66, from
    a new frozen worktree. The clamp acted on B_cpr for 243 s, on C_cpr for the last 3 s of Stage 1, on A_cpr only in
    its 1.4 s final burn. Expected (not measured): B_cpr can now end pitched down, as B_linear_tangent (-12.9 deg) and
    B_bilinear_tangent (-12.3 deg) do, so T91's miss of the 280 km circle should close; A_cpr and C_cpr should move
    little. Batch times for reference: A_cpr 4.4 h, B_cpr 4.2 h, C_cpr 23.5 h, all sharing the machine.
  - **Thesis, to agree before editing:** `Thesis_Guidance.tex` l. 153-162 (`eq:cpr`) has the clamp and the sentence
    "the clamp holding the command at the local horizontal once the ramp reaches it". Proposed:
    "The commanded pitch is ramped linearly from its value at engagement, at one constant rate for the whole burn",
    `\theta_{cmd}(t) = \theta_{init} - \dot\theta (t - t_{start})`, "passing below the local horizontal when the rate
    and the burn duration take it there". Chapter 5/6 text on B_cpr (T91) waits for the re-fly.

- **T106. Tangent laws (§3.4.1) verified against code and sources; four points to agree (2026-12-11, Overleaf `a59106b`).**
  - **Sound:** the derivation (Walter §6.4.6 pp. 160-162; Mahajan & Condon eqs. 16-22; Hull 2011 §1-4), Eq.
    `tangent_openloop` (any bilinear without a pole on the span; eta <-> k bijective on (0,1) <-> (-1, inf); eta = 1/2 is
    the linear law), and the code that flies it (`open_loop_alpha`, both dispatchers, span = first ignition -> planned
    final cutoff, matches the arc timing). 25/25 tests in `test_tangent_open_loop.py` pass.
  - **(1) Bilinear with free downrange.** Theory gives c1' = 0 (the downrange multiplier vanishes), so the bilinear's
    third constant has no job in the derivation. In the simulator it takes one from the continuous-time convention:
    Case B (one burn, no coast) eta* = 0.530, bilinear - linear = +0.6 kg; Case A (coast 2 239-2 558 s) eta* = 0.940,
    +63.4 kg (batch b0b3e66, polished). Linear in Case A flies its first burn at 10.6 -> 8.4 deg, because that burn is
    sigma in [0, 0.105] of a 2 502 s span. Fitted to the references' second stage (Ch 6 s2aero set): first burn alone,
    linear 0.31-0.38 deg rms; continuous linear over both burns 0.77-1.32 deg; continuous bilinear 0.24-0.27 deg with
    eta 0.75-0.81. §3.4.1 never says why the bilinear law is flown when downrange is free.
  - **(2) Continuous time through the coast is unjustified in §3.4.1.** Basis: flat-Earth costates are linear in time
    with the engine on or off (Walter p. 162; Mahajan eq. 16). Over a spherical Earth the gravity gradient (Mahajan
    eq. 14) acts on them through the coast, so it holds only for a coast short beside the ~5 680 s period; Case A
    coasts 40-45 % of it. Ch 5 already says it for the eta bound ("with a long coast almost all the pitch change falls
    in the first burn").
  - **(3) Citations.** Edberg (p. 371) does not state c1' = 0 (T44 remainder); `mahajan2025peg` eq. 21-22 and
    `hull2011optimal_quasiplanar_lunar_ascent` (in the bib, uncited) do. "constant gravitational acceleration" should
    read uniform field / flat Earth. "In many ascent problems" should say this problem: its downrange is free.
  - **(4) Case C flies the tangent laws in Stage 1** (kick -> planned MECO, through the atmosphere), outside the
    derivation; nomenclature `theta_i, theta_f` names only the Stage-2 meaning. Walter p. 162 limits the law to high
    altitudes.
  - **Ch 6 (s2aero set):** "the bilinear form ... finishes 0.55 t ahead of it, as the wider family allows" contradicts
    the next paragraph's "within 0.55 t ..., which a single-seed search does not resolve"; polished Ch 5 data say 63 kg.
  - **Code docs only:** module docstrings of `linear_/bilinear_tangent_steering.py` call theta the "velocity vector
    inclination", cite Etkin/Lu/Hull 1997 (not used), say "Chapter 4"; the mid-span fraction is `mu` in pso_coast and
    `eta` in `stage1_law`/thesis; config default `PSO_COAST_BTS_MID_UB = 0.9` vs 0.97 flown (`run_results_matrix`).
  - **Resolved 2026-12-11 (user):** (1)-(3) applied as agreed, Overleaf `620454c`: flat Earth / uniform gravity,
    c1' = 0 cited to Ulrich + mahajan2025peg + hull2011, and a new paragraph on continuous time and the bilinear law's
    role. (4) goes to the results discussion (user: feasibility of these laws in the first stage). The Ch 6 point is
    dropped: Chapter 6 will be rewritten. Code-doc items done 2026-12-11 (uncommitted): both module
    docstrings rewritten with the checked sources (Walter, Mahajan & Condon, Hull 2011, Perkins; Federici et al.
    corrected to AAS 19-424, five authors, flight-path end angles); mu -> eta everywhere (`pso_tan_eta`,
    extras key `tan_eta`, `run_pso_coast_trajectory(tan_eta=)`, tests, two dev-notes scripts; archives store only
    the decision vector, so nothing archived changes); the 0.9 default is kept, since the Ch 6 BASELINE flies it,
    and documented beside BASELINE_CH5's 0.97. 443 passed, 22 skipped.
