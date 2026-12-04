# Sources for the hybrid PSO → SQP method (2026-12-04)

The plan being drafted in the "PSO coast time optimization" session: the swarm searches as now; its best point
starts SLSQP, which keeps the swarm's variables. The terminal altitude, speed and flight-path angle become
**equality constraints**, and the coast limit and the other bounds stay as bounds. This one local
step replaces the several refinement methods in use now.

Main source: A. C. Marta, *Aircraft Optimal Design*, MSc course notes, IST, 2024/25 (`AOD_main (1).pdf`).
Page numbers below are the book's printed ones. The PDF page is about +33.

## 1. What the book gives, mapped to the method

| Thesis point | Book location | What it supports | Book's own citation |
|---|---|---|---|
| Classify the method | §5.4.3 Hybrid Meta-Heuristics, p. 431 | Its last sentence takes hybrid heuristics further, to a meta-heuristic **combined with a gradient-based method**, which is exactly PSO followed by SQP | — |
| Name it | §5.4.3.1, pp. 435–437 (Talbi's taxonomy) | PSO → SLSQP is a **high-level relay hybrid**: two self-contained algorithms run in sequence. In the flat scheme it is **heterogeneous** (two different methods), **global** (both search the same space) and **general** (both solve the same problem) | Talbi 2002 |
| Why two stages | Population methods, p. 339 | The search splits into exploration and then exploitation. Here the swarm explores and SQP exploits | — |
| Why the swarm alone is not enough | Properties of heuristics, p. 344 | Heuristics give "stochastic approximations", not exact solutions, and need many evaluations | Gilli & Winker 2008 |
| Cost evidence | Griewank example, p. 438 | PSO needs 12 001 evaluations (pop 40) even on a test function | — |
| Precedent for "global gives the start, classical method finishes" | §7.7 Multi-fidelity, p. 533 | A heuristic stage provides "good initial designs for classical optimization techniques" | — |
| PSO update and coefficients | §5.4.1.4, pp. 380–397, Eq. 5.21 | Inertia/cognitive/social form; stability needs 0 < c₁+c₂ < 4 and (c₁+c₂)/2 − 1 < w < 1 (p. 394). The thesis's Clerc constriction (χ = 0.7298, c = 2.05) is the inertia form w = 0.7298, c₁ = c₂ ≈ 1.496: sum 2.99, inside both bounds. **One sentence in §ssec:pso can say so with this citation** | Eberhart & Kennedy 1995; Perez & Behdinan 2007a |
| Why the penalty hurts the swarm | PSO constraint handling, pp. 400–402; constrained SBAO, p. 527 | PSO is unconstrained by design and takes constraints through a penalty or an augmented Lagrangian. The multipliers and penalty factors are "unknown and problem dependent". Too low a weight gives infeasible points; too high a weight swamps the objective and slows convergence. **This is the same argument as the thesis's refinement section (the swarm settles where it first meets the terminal constraints)**, and SQP removes it by treating the terminal conditions as true equalities | Perez & Behdinan 2007b |
| What SLSQP is | §3.4.6 SQP, pp. 217–225 | SQP is Newton's method on the KKT conditions (p. 217). The Hessian of the Lagrangian comes from a **damped BFGS** update (p. 221), the step from an **L1 merit-function** line search (p. 222), and inequalities from an **active set** (p. 224). These are SLSQP's ingredients, so the thesis can describe the solver with the book's equations | Nocedal & Wright 2006 |
| When SQP stops | §3.4.1 KKT, p. 176 | The KKT conditions are the stopping test; the multipliers come out of the solve | Karush 1939; Kuhn & Tucker 1951 |
| Gradients | §4.3 Finite differences, pp. 256–258 | SLSQP's gradients are finite differences through the simulator. Each forward-difference gradient costs n + 1 flights. The step-size dilemma applies: truncation error against subtractive cancellation, and here also the integrator's tolerance and the staging events. The complex step (§4.4) is not available through `solve_ivp` events, so FD is the honest choice | — |
| Software precedent | Appendix A.2, pp. 833–835; DAKOTA, p. 532 | MATLAB `MultiStart`/`GlobalSearch` run `fmincon` SQP from many starts. DAKOTA lists "hybrid optimization" as a strategy. Useful as context, but there is no need to cite them | — |

General textbook the book cites in both Ch. 3 and Ch. 5: Kochenderfer & Wheeler 2019. It covers PSO, hybridisation and SQP in one place.

## 2. The professor's own work (checked 2026-12-04, full texts read)

### Morgado, Marta & Gil 2022 (SMO 65:192), already in the bib as `Morgado2022_MultistagePrelimDesignTrajectoryOpt`
- **PSO is the final trajectory solver. There is no gradient or local refinement after it.**
  - The swarm searches the costates (λ_h, λ_V, λ_γ), the coast time, the last-stage duration, the coast start and
    the pitch angle (p. 13). This is the thesis's own indirect-heuristic set-up.
  - The terminal conditions and the transversality condition enter through a **static penalty**, with weights
    s_c, plus a crash penalty C = 10²⁰ (Eqs. 39–40, p. 11).
  - p. 12 calls the scheme "hybrid direct/indirect": a direct NLP solution initialises the indirect method.
    In practice that NLP is itself solved by the PSO over the costates (p. 13). Nothing then solves the
    necessary conditions by a Newton-type method.
  - The GA at the vehicle level is penalised when "the PSO algorithm is not able to find a sub-optimal
    trajectory" (p. 12).
- **PSO settings are identical to the thesis's:** PyGMO, c₁ = c₂ = 2.05, w = 0.7298, maximum velocity 0.5 of the range,
  250 particles × 1000 iterations (pp. 17–18, citing Shi & Eberhart 1999). The thesis already follows the professor's choices.
- **Introduction, p. 2:** gradient-based methods "offer much better convergence rate" but need smooth functions of
  class C¹, and "converge to the nearest local optimum". Heuristics are the usual fix. This is the exact
  premise of PSO → SQP: the heuristic finds the basin and the gradient method converges in it.
- **Framing, neutral as the gap-tone rule requires:** *"As in [Morgado2022], a particle swarm searches the costates
  and phase durations; here its best point is then taken as the start of a sequential quadratic programming solve,
  which enforces the terminal conditions as equalities rather than through penalty weights."*
  This adds to the professor's method and criticises nothing in it.

### Palaio 2024, MSc thesis supervised by Marta (and Gil): "Sounding Rocket Multidisciplinary Preliminary Design and Trajectory Optimisation"
Also published as Palaio, Marta & Gil, AeroBest 2025, pp. 775–798. The PDF is on the MDO-lab site.
- **It uses SLSQP** as its optimiser (XDSM Fig. 4.3), with **finite-difference gradients**. §3.3, pp. 47–48, describes
  SLSQP after Kraft 1988.
- **§5.2, pp. 58–60: a parametric study of the SLSQP tolerance (10⁻¹ … 10⁻⁵) and of the FD step size (10⁻², 10⁻³).**
  Best: tolerance 10⁻⁵ with step 10⁻³. At tolerance 10⁻¹ the constraint violation averages ~13 %; at 10⁻² and
  below it is under 0.5 %. **Precedent from the professor's own group for the step-size/tolerance study our SLSQP
  stage needs** (Martins & Ning Tip 6.2 says the same: "always perform a step-size study").
- p. 47: gradient methods are effective only "by making a good initial guess for the solution". Global searches
  need no initial guess but many evaluations. Together this is the hybrid's rationale, stated in his group.
- p. 7, the literature it cites, which belongs in the thesis too:
  - **Dupont, Tromba & Missonnier 2019** (Acta Astronautica 158:103–110, doi 10.1016/j.actaastro.2018.04.013).
    A launcher MDO run as **GA global search, then gradient-based final refinement**; the abstract confirms
    this. **A second launcher precedent for the relay hybrid**, next to Riccardi 2011.
  - **Ebrahimi, Farmani & Roshanian 2011** (SMO 44:773–784, doi 10.1007/s00158-011-0662-7): PSO for small-launcher MDO.

### Other Marta publications (MDO-lab list, https://mdo.tecnico.ulisboa.pt/?p=54)
Almost everything else is adjoint/gradient-based aerodynamics, structures and turbomachinery. None of it is
relevant to the hybrid itself. Two exceptions:
- **Matos & Marta 2022**, Aerospace 9(7):378, doi 10.3390/aerospace9070378. Concurrent aircraft design and trajectory
  optimal control by collocation, solved with a gradient-based method. Useful only in the literature review, as
  the direct, gradient-based alternative.
- Marta's adjoint work (e.g. Marta et al. 2007, IJCFD 21:307) is the reason he will expect the gradient question to be
  answered. Section 4.4 of the notes (complex step) and the adjoint chapters do not apply through `solve_ivp` event
  detection, so the thesis should say in one sentence why FD is used.

## 3. Launcher precedents outside the book (web)

- **Riccardi, Büskens, Castellini & Lavagna 2011**, IAC-11.C1.9 (and Univ. Bremen ZeTeM reports 11-07/11-09). PSO, GA and ACO
  global search, then WORHP (SQP/interior point) for local refinement of the launch-vehicle ascent: Ariane 5, VEGA,
  DNEPR. **This is the closest precedent for PSO → SQP on a launcher.**
- **hecht2023pso**, already cited: PSO costates refined by a gradient solver (the indirect version).
- A 2013 Tongji paper on an RLV ascent with hybrid PSO + SQP under collocation. Only metadata was found and it is
  in Chinese, so **do not cite it unread**.

## 3b. The course's recommended bibliography (the list the user supplied)

| Reference | In bib? | Use for the hybrid |
|---|---|---|
| Marta, *Aircraft Optimal Design* (2025 MSc notes) / *MDO of aircrafts* (2015 PhD notes) | no | Unpublished. Prefer the published sources they cite. |
| **Martins & Ning 2022**, *Engineering Design Optimization*, CUP, doi 10.1017/9781108980647 | **no, add it** | **Best single textbook citation.** It is free online, and Palaio cites it as [21]. Verbatim (HTML edition, sections only): §7.1, gradient-based methods "are often combined with global search strategies"; §7.1, a global gradient-free method is not necessarily better than "a multistart gradient-based method"; §7.2, heuristics "lack a first-order mathematical optimality criterion" and converge poorly; §7.7, PSO Eqs. 7.27–7.30; §7.8, "A global search does not guarantee convergence to the global optimum"; **Exercise 7.3(4) asks the reader to "develop a hybrid approach" that starts gradient-free and switches to gradient-based**; §5.4, penalty methods are "no longer used directly in gradient-based optimization algorithms" but remain useful for gradient-free ones (this justifies penalty in the PSO and equalities in the SQP); §5.5, SQP (5.5.3 merit/filter, 5.5.4 quasi-Newton SQP; not read); §6.4.2, the step-size dilemma; Tip 6.1, iterative solvers introduce numerical noise; Tip 6.2, "always perform a step-size study". Get page numbers from the PDF before citing. |
| **Martins & Lambe 2013**, AIAA J 51(9):2049, doi 10.2514/1.J051895 | no | About MDO architectures, not hybrids. Its only use is Morgado's "multilevel" framing. Skip it unless the thesis discusses MDO. |
| **Nocedal & Wright 2006** | yes (`nocedal2006numerical`) | Ch. 18 (SQP) and Ch. 17 (penalty/augmented Lagrangian): the SQP stage can cite it. |
| Raymer 2012, *Aircraft Design* | no | Aircraft conceptual design. Not relevant. |

Note: Martins & Ning give the PSO inertia as α ∈ [0.8, 1.2]. The thesis's 0.7298 is the constriction value (Clerc & Kennedy),
which the notes' stability bounds (p. 394) cover. Cite the bounds, not Martins & Ning's range, for that sentence.

## 4. Bib entries not yet in `Thesis_Bibliography_DB.bib` (DOIs checked on the web)

```bibtex
@article{talbi2002taxonomy,
  author  = {Talbi, E.-G.},
  title   = {A taxonomy of hybrid metaheuristics},
  journal = {Journal of Heuristics}, year = {2002}, volume = {8}, number = {5}, pages = {541--564},
  doi     = {10.1023/A:1016540724870}
}
@article{perez2007particle,
  author  = {Perez, R. E. and Behdinan, K.},
  title   = {Particle swarm approach for structural design optimization},
  journal = {Computers \& Structures}, year = {2007}, volume = {85}, number = {19--20}, pages = {1579--1588},
  doi     = {10.1016/j.compstruc.2006.10.013}
}
@techreport{kraft1988software,
  author      = {Kraft, D.},
  title       = {A software package for sequential quadratic programming},
  institution = {DFVLR, Institut f{\"u}r Dynamik der Flugsysteme}, address = {Oberpfaffenhofen},
  number      = {DFVLR-FB 88-28}, year = {1988}
}
@techreport{gilli2008review,
  author      = {Gilli, M. and Winker, P.},
  title       = {A review of heuristic optimization methods in econometrics},
  institution = {Swiss Finance Institute}, type = {Research Paper}, number = {08-12}, year = {2008}
}
@book{kochenderfer2019algorithms,
  author    = {Kochenderfer, M. J. and Wheeler, T. A.},
  title     = {Algorithms for Optimization}, publisher = {MIT Press}, year = {2019}, isbn = {9780262039420}
}
@inproceedings{riccardi2011launcher,
  author    = {Riccardi, A. and B{\"u}skens, C. and Castellini, F. and Lavagna, M.},
  title     = {Launch vehicle ascent trajectory design in a multidisciplinary optimization framework},
  booktitle = {62nd International Astronautical Congress}, note = {IAC-11.C1.9}, year = {2011}
}
@book{martins2022engineering,
  author    = {Martins, J. R. R. A. and Ning, A.},
  title     = {Engineering Design Optimization}, publisher = {Cambridge University Press}, year = {2022},
  isbn      = {9781108833417}, doi = {10.1017/9781108980647}
}
@article{dupont2019new,
  author  = {Dupont, C. and Tromba, A. and Missonnier, S.},
  title   = {New strategy to preliminary design space launch vehicle based on a dedicated {MDO} platform},
  journal = {Acta Astronautica}, year = {2019}, volume = {158}, pages = {103--110},
  doi     = {10.1016/j.actaastro.2018.04.013}
}
@mastersthesis{palaio2024sounding,
  author = {Palaio, A. M.},
  title  = {Sounding Rocket Multidisciplinary Preliminary Design and Trajectory Optimisation},
  school = {Instituto Superior T{\'e}cnico, Universidade de Lisboa}, year = {2024}
}
@misc{marta2025aod,
  author = {Marta, A. C.},
  title  = {Aircraft Optimal Design},
  note   = {MSc course notes, Instituto Superior T{\'e}cnico, Universidade de Lisboa}, year = {2025}
}
```

`riccardi2011launcher`'s exact title must be confirmed from the IAF archive page before use.
Citing the course notes themselves (`marta2025aod`) is the user's call: they are unpublished. The safer route is to cite
the published sources the notes cite (Talbi, Perez & Behdinan, Nocedal & Wright) and Morgado 2022.

## 5. Suggested thesis placement (not applied; thesis edits are discussed first)

- Ch. "Trajectory Optimization", §refinement (`Thesis_Optimization_Background.tex` ~l. 325). Call the method a high-level
  relay hybrid in Talbi's sense, and state the exploration/exploitation split. Use the penalty-weight dilemma
  (Perez & Behdinan) as the reason SQP takes the terminal conditions as equalities.
- §SQP subsection (new, short): Newton on KKT, damped BFGS, L1 merit function, active set, all as in Nocedal & Wright,
  with SLSQP as Kraft's implementation. Add the finite-difference gradient cost (n + 1 flights).
- §ssec:pso: one sentence that the constriction coefficients satisfy the stability bounds (Perez & Behdinan 2007a).
