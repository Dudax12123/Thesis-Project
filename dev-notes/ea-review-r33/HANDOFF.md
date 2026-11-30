# Handoff: Extended Abstract review, request 33 (2026-10-26)

Stage-2 drag and pressure thrust, coast bound 5000 s: the references and gravity-turn rows replaced,
the segmented cases re-flown, every dependent abstract number redrafted. **Nothing is applied to the
abstract yet.** The user answers the cards on the review page, then asks for implementation.

## The review page

- Link: https://claude.ai/artifact/KniUtVDJudb9UxT6yz34bk ("Extended Abstract Review", version 4).
- **Also published 2026-10-26 to the main account's own page**, https://claude.ai/artifact/7bvybMEdY2V2B4nT3ds2KB
  (version 65, same `page/ea-review.html`, `c5k_*`/`cur_*` figures added). Answers given there land in
  that page's own `reviews` store; read the one the user actually answered on.
- Owned by the account that published it (the spare account). Another account can update it only if
  the owner shares it with **edit** access; otherwise publish `page/ea-review.html` as a new artifact
  (answers saved on the old page do not follow).
- Answers: collection `reviews`, one doc per card id, fields `decision` (approve/edit/reject/''),
  `edited`, `note`, `at`. Read with ArtifactData `list` before implementing. As of 2026-10-26 the
  store holds only an empty AV-0 doc.
- Implement semantics (standing rule): act on the one card named, nothing else; fetch Overleaf first.

## Rebuilding the page (this folder)

- `page/content.py`: every card of every request. Request 33 = cards AV-0 … AV-17, built by
  `page/add_r33.py` on top of `page/content_before_r33.py`. To change request 33:
  edit `add_r33.py`, then `cp content_before_r33.py content.py && python add_r33.py`.
- `python page/build.py` → `page/ea-review.html` (publish), `page/mock.html`, `page/items.json`.
  It checks every edit's old text occurs once in `C:\Users\eduar\Desktop\Tese\Thesis_Overleaf`.
- `python page/apply.py AV-10 [--dry]` applies one card's edits to the abstract (keeps line endings).
- Publish: Artifact tool, `file_path = page/ea-review.html`, `root = page/`, new figures via `files`
  (`fig/c5k_*.png` = drafts, `fig/cur_*.png` = current abstract figures). Capabilities: `db`, `comments`.
- Verified 2026-10-26: this copy rebuilds byte-identical to the published version 4; Overleaf at
  0f0fca5 (= origin/main); all 12 edit cards apply together in 100 random orders.

## Decisions (user, in chat)

- **Seed 3 for every reference** (2026-10-25). Seed 4 would give the atmospheric reference 22 783.1 kg.
- **Every reference at the 5000 s coast bound**, the drag-free one included (2026-10-25). Its
  extremal coasts down to 13 km above the surface; card AV-16 recommends one caveat sentence.
- **Segmented cases re-flown against the seed-3 reference** (done 2026-10-26).
- Remove abstract §4.1 ll. 72–87 (coast-bound paragraph + fig:coast_bound): card AV-9.

## Data (all untracked, under `Tese/src/Output/`)

| What | Where |
|---|---|
| Scratch results set (20 cases, what the drafts read) | `results_matrix_s2aero_c5000_20261025/` |
| Reference refinements, 5 seeds × 3 refs, logs | `s2aero_c5000_20261025/pmp/` |
| Seed-3 replays through the harness | `s2aero_c5000_20261025/replay/` (seed 4: `replay_s4/`) |
| Gravity-turn refinements | `s2aero_c5000_20261025/gt/` (swarm rows backed up in `results_matrix_s2aero_c5000_20261025_pre_gt_refine/`) |
| Segmented re-flights + logs | `results_matrix_s2aero_c5000_seg_20261025/` (launcher: `launch_20261025_seg/`) |
| Reference cache they flew | `pmp_reference_s2aero_c5000_seed3_20261025.npz` (tracked `pmp_reference.npz` untouched) |

Scratch set contents: pmp_baseline / pmp_vacuum / pmp_norot = seed-3 5000 s replays (22 633.9 /
25 206.5 / 19 553.9 kg); gt_baseline / gt_norot / gt_sea_level_engine refined at 5000 s (22 473.7 /
19 112.7 / 19 510.2 kg); show_seg_opt_alt / show_seg_fixed_alt re-flown (21 928.1 / 21 821.6 kg);
gt_apogee and the other laws = the Chapter 6 rows (re-flown with the switches they move < 1 kg).

Render the abstract floats from it (from `Tese/src`, `PYTHONPATH=.`):

    FIG_OUT=<dir> python -m Plots.results_figures.make_all --abstract --root Output/results_matrix_s2aero_c5000_20261025
    TAB_OUT=<dir> python -m Plots.results_figures.tables   --abstract --root Output/results_matrix_s2aero_c5000_20261025

`scripts/render_v6/` holds the last render (= what the cards show). On implementation of AV-4/AV-5,
render straight into `Thesis_Overleaf/ExtendedAbstract/Figures` and `/Tables`; AV-9 also removes
`ea_vacuum_coast_bound` from `extended_abstract.FIGURES` and its PNG/README line.

## Scripts (`scripts/`)

- `ea_numbers.py <set>`: every §4 number from a set (`numbers_v6.json` = current, `numbers_old.json` = Chapter 6).
- `polish_s2aero.py`, `refine_law_s2aero.py`, `run_c5000.sh`: the refinements (run_c5000.sh still points at the old scratchpad paths).
- `replay_references_c5000.py`: re-flies refined extremals as matrix rows; `SEED = {}` = seed 3 everywhere.
- `adopt_refined_gt_c5000.py`, `build_reference_s2aero.py`, `measure_s2drag.py`.

## Code state (main repo)

- Uncommitted: `Tese/src/Simulation/rocket_ascent.py`, `_coast_to_apoapsis` trims its `t_eval` grid
  to the span (np.arange rounding crashed the apogee check with the switches on). Changes no run
  that worked before. Commit when the user asks.
- Untracked: this folder, `.claude/`, `Tese/src/rp/` (stray, not ours).

## Next

1. User answers AV cards on the page → implement card by card (`apply.py`, renders for AV-4/AV-5/AV-9).
2. Then the same changes in the thesis (Chapter 3/5/6/7 and the five-seed table): not drafted yet.
3. Optional: re-run the Starlink validation reference at 5000 s with the switches (AV-3).
