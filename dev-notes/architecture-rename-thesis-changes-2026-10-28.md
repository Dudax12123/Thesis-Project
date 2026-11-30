# Architecture renaming: changes the thesis still needs (draft, 2026-10-28)

Nothing here is applied. Line numbers are those of Thesis_Overleaf at d0e7548. Chapter 4 (Thesis_Optimization_Background.tex) already uses the new scheme; everything below is outside it, except the items in section 8.

## 0. The scheme, and the rules that make it consistent

| | Name (as in Table `tab:architectures`) | Optimizer | Old names to retire |
|---|---|---|---|
| A | Apogee circularization | grid + Brent | brute force, apogee check, apogee-matching grid search, execution path |
| B | Swarm optimized coast | particle swarm | coast parameter, `pso_coast` in prose, coast-parameter architecture |
| C | Optimal control | particle swarm | indirect architecture, indirect swarm, indirect (as a row label) |
| D | Direct insertion | **grid + Brent** | direct-insertion *swarm*, "population-based" (D left the swarm group) |
| E | Segmented multi-law | particle swarm | segmented mode, segmented schedule (as the name of the architecture) |

Rules:
1. **"Indirect" stays as the name of the method** (Pontryagin, costates, "indirect optimal-control reference"), never as the name of an architecture. The architecture is C.
2. **First mention per chapter carries the letter**, then the name or the letter alone: "swarm optimized coast (B)". Adjectival use ("swarm-optimized-coast flights") is fine after that.
3. **"Population-based" is retired.** It grouped B, C, D and E by a code path that all four share (`ra.run_stage1`, the shared upper-stage routine, `GuidanceState`), and D is no longer a swarm. Say "architectures B to E" when the code path is meant, "the swarm architectures (B, C and E)" when the optimizer is meant.
4. **Counts: five architectures**, never "four architectures and a segmented mode".
5. Case names in Chapter 6 (`gt_apogee`, `peg_direct`, `show_seg_*`) stay; their prose labels follow the table below.

## 1. "Four architectures" → five (7 places)

| File:line | Now | Proposed |
|---|---|---|
| Thesis_Abstract.tex:21 | "under four optimization architectures and a segmented multi-law schedule" | "under five optimization architectures, one of which chains several laws within an ascent" |
| Thesis_Resumo.tex:21–22 | "em quatro arquiteturas de otimização e num escalonamento segmentado de várias leis" | "em cinco arquiteturas de otimização, uma das quais encadeia várias leis numa mesma subida" |
| Thesis_Conclusions.tex:26–28 | "under four optimization architectures, from a one-dimensional grid search to the indirect optimal-control solution, and a segmented multi-law schedule" | "under five optimization architectures, from a one-dimensional grid search (A) to the optimal-control solution (C), one of them a segmented multi-law schedule (E)" |
| ExtendedAbstract_abstr.tex:22 | same as Abstract | same as Abstract |
| ExtendedAbstract_intro.tex:42 | "the guidance laws, four optimization architectures and a segmented multi-law schedule are modules" | "the guidance laws and five optimization architectures are modules" |
| ExtendedAbstract_imple.tex:77 | already "Five architectures, lettered A to E" | none |

## 2. "Population-based" and "execution path" (D is no longer a swarm)

| File:line | Now | Proposed |
|---|---|---|
| Thesis_Methodology.tex:239 | "The three population-based architectures and the segmented mode instead steer from `pso_coast_solver`" | "Architectures B to E instead steer from `pso_coast_solver`" |
| Thesis_Methodology.tex:260 | "all three population-based architectures share a single first-stage routine" | "architectures B to E share a single first-stage routine" |
| Thesis_Methodology.tex:267 | "in the population-based path" | "under architectures B to E" (and "apogee-circularization path" → "architecture A") |
| Thesis_Methodology.tex:277 | "The population-based solvers cannot call the dispatcher… inside a swarm" | "The solvers of architectures B to E cannot call the dispatcher… inside a search" (D's grid runs hundreds of flights, so "swarm" is no longer the whole reason) |
| Thesis_Methodology.tex:365 | "the population-based solvers always applying the instantaneous form" | "architectures B to E always applying the instantaneous form" |
| Thesis_Appendix_Capabilities.tex:217 | "Under the population-based architectures the burn and coast durations are decision variables" | "Under architectures B to E the burn and coast durations are decision variables or are set by the law" |
| ExtendedAbstract_imple.tex:160 | "tolerances of $10^{-9}$ on the population-based paths, whose objective scores the terminal radius directly" | "…on architectures B to E, whose objective scores the terminal radius directly" |
| Appendix table `tab:numerics`, l.94–103 | caption "by execution path", header "Execution path", row "Coast / direct / indirect / segmented" | caption "by architecture", header "Architecture", rows "A, powered arcs", "A, coast to apogee", "B to E" |
| Optimization chapter l.249–250, 258–267 | commented-out copies of the same | update or delete with the comment block (no effect on the PDF) |

## 3. Letters and names where the old names survive

| File:line | Now | Proposed |
|---|---|---|
| Thesis_Methodology.tex:214–217 | "Every architecture of Section…, and the segmented mode, wraps…" | "Every architecture of Section…" (E is one of them) |
| Thesis_Methodology.tex:59 | "Only the segmented architecture can steer before staging" | "Only architecture E (segmented multi-law) can steer before staging" |
| Thesis_Methodology.tex:360–363 | "Enabling the segmented mode overrides both the guidance-law and the mission-architecture selections" | "Selecting architecture E overrides…" Keep the config sense, but name it |
| Thesis_Methodology.tex:287, 558 | "optimal-control architecture", "optimal-control architecture, refined extremal" | "architecture C" / "architecture C, refined extremal" |
| Thesis_Methodology.tex:365–366 | "the direct architecture closes an orbit only for…" | "architecture D closes an orbit only for…" |
| Thesis_Methodology.tex:481 | "It carries direct insertion" | "It carries architecture D (direct insertion)" |
| Thesis_Methodology.tex:606–608 | "\paragraph{Direct insertion.} One case flies the direct-insertion architecture in the law-terminated form of Section…" | "\paragraph{Architecture D.} One case flies direct insertion in the law-terminated form of Section…, which leaves only the outer search over γ_p" |
| Thesis_Appendix_Capabilities.tex:190 | "The second stage of the optimal-control architecture" | "The second stage of architecture C" |
| Thesis_Appendix_Capabilities.tex:276 | "the swarm-optimized-coast architecture takes (a,b) from its swarm" | "architecture B takes (a,b) from its swarm" |
| Thesis_Appendix_Capabilities.tex:299 | "read by the segmented mode and by reference tracking" | "read by architecture E and by reference tracking" |
| Thesis_Conclusions.tex:34, 160 | "The optimal-control architecture" | "Architecture C" at first use, then as is |
| Thesis_Conclusions.tex:158 | "the steering of the segmented architecture" | "the steering of architecture E" |
| Thesis_Guidance.tex:225 | "Architectures that supply no constants fall back on a closed-loop form" | "Architectures that supply no constants (A, D and E) fall back on a closed-loop form" |
| Thesis_Results.tex:306, 317 | "swarm-optimized-coast and direct-insertion architectures" | "architectures B and D" at the first use in the chapter section, caption included |
| Thesis_Results.tex:338, 358, 369, 720 | "a direct insertion", "direct-insertion case" | keep as a noun; add "(architecture D)" once per subsection |
| Thesis_Results.tex:626–649 | architecture names in prose | already follow the scheme; check that the table rows (section 5) match |
| ExtendedAbstract_resul.tex:110, 115 | "by direct insertion", "swarm optimized coast, direct insertion" | add the letters (D, B) in the figure caption |
| ExtendedAbstract_resul.tex:122 | "In the segmented mode (Figure…)" | "In architecture E (Figure…)" |
| Thesis_Nomenclature.tex:66 | "penalized objective of the swarm architectures and of direct insertion" | "penalized objective of architectures B, D and E" |
| Thesis_Nomenclature.tex:68 | "Penalized objective of the indirect swarm" | "Penalized objective of architecture C" |
| Thesis_Introduction.tex:119 | "…and the optimization architecture" | leave; optionally "(five are compared)" |

Mechanical check afterwards: `grep -n -i -E "population-based|execution path|coast-parameter|coast parameter|indirect architecture|four (optimization )?architectures|segmented mode"` over Thesis_*.tex and ExtendedAbstract/*.tex should return only commented lines and config-name mentions.

## 4. A wording fact to fix, not just a name

Methodology l.239–277 explains the two dispatchers as "legacy path vs population-based path". The distinction is the code path, and it is **A against B to E**, not "swarm against not swarm". With D now searched by grid and Brent, a reader who takes "population-based" literally would put D on the legacy path. Rewriting those five sentences as in section 2 fixes that; no other sentence of the section needs to change.

## 5. Generated tables and figures (change the code, regenerate; never edit Tables/ by hand)

| Where | Now | Proposed |
|---|---|---|
| `Plots/results_figures/tables.py` → Tables/architecture_cost.tex | rows "Apogee check (grid)", "Coast parameter (swarm)", "Direct insertion (law-terminated, grid)", "Indirect (swarm and refinement)", "Segmented (swarm)" | "A, apogee circularization (grid and Brent)", "B, swarm optimized coast (swarm)", "D, direct insertion (law-terminated, grid and Brent)", "C, optimal control (swarm and refinement)", "E, segmented multi-law (swarm)", in table order A to E |
| same → Tables/full_results.tex architecture column | "apogee check / direct / indirect / segmented" | "A / D / C / E" with the names in the caption, or the full names |
| `_style.py` `ARCH_LABELS` | "PSO coast", "Apogee check", "Direct", "Indirect PMP", "Segmented" | the five names above |
| `_style.py` `CASE_LABELS` | "Gravity turn, apogee check" | "Gravity turn, apogee circularization" (also Tables/gt_results.tex) |
| `extended_abstract.py` l.305, 421, 564 | "coast-parameter search" in captions | "swarm optimized coast" |
| Tables/ea_architecture_cost.tex, ea_all_cases.tex | "Apogee check", "Coast parameter" | as in the first row |

Re-run `make_all` and `tables` (commands in CLAUDE.md) after the code change.

## 6. Section references that now mean something different (checked, no change needed)

`ssec:grid_search` is now the subsection for architecture A, so Results l.147, 177, 178, 269 and Appendix l.155 still point where they meant to. `ssec:direct` is now D's subsection in the grid-search section; Appendix l.73 and Methodology l.608 still point correctly. `sec:optimization` is the framework section; Methodology l.214 and Appendix l.72 are fine.

## 7. Wording that will read oddly once the letters are used

- "swarm-optimized-coast" (hyphenated) and "swarm optimized coast" both appear; keep the unhyphenated noun form and hyphenate only before a noun.
- Results l.646: "the grid searches cost 1016 flights for apogee circularization and 518 for direct insertion" is right; add "(A, D)" if the table rows carry letters.
- Conclusions l.68: "The modeling factors outweigh the architecture" uses "architecture" in the singular for the A-versus-B comparison; fine, but name them ("the choice between A and B").

## 8. Two inconsistencies inside Chapter 4 that the renaming exposes

1. **§4.5 (l.443):** "Where the design vector has four or more variables, a grid… is no longer affordable, and the search uses the particle swarm… B, C and E follow." Architecture E in its law-terminated form (the form Chapter 6 flies) has a two- or three-variable vector, searched by the swarm. Proposed: "Where the design vector has several variables, or the objective is rough, a grid… is no longer affordable" and drop the number; or state that E's law-terminated vector is the exception.
2. **Table `tab:pso_settings`, E column** ("4+(n−1)") and the vector text of §4.5.3 describe the general segmented mode, not the 2–3 variable law-terminated form that is flown. Either add the law-terminated dimension to the table or say that the table gives the general case.

Also still open from before: §4.5's weights sentence says "w_γ = 3 for architecture D" with no reason. One sentence would do: under a single burn with α = 0 the flight-path angle cannot be controlled, so a high weight makes the search return a lower orbit with a small angle error instead of the target altitude with a large one.

## 9. Order I suggest

1. Section 1 and 3 (counts, letters): quick, text only.
2. Section 2 and 4 (population-based): one Methodology edit, five sentences.
3. Section 5: code edit, regenerate, commit the regenerated Tables/ and Figures/.
4. Section 8 last, because it is a content decision rather than a rename.
