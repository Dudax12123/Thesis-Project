# Literature candidates: preliminary ascent trajectory evaluation

**Verified 2026-11-22.** The checked list (19 entries, with corrected metadata) is on the review page, tab "Preliminary evaluation", ids P-01..P-19, and in `page/pre_content.py`. It supersedes the tables below. Corrections found in verification:
- Castellini 2014 is "Quantitative assessment of multidisciplinary design models for expendable launch vehicles", JSR 51(1), 343–359.
- The DLR framework (2020) is by Briese, Acquatella & Schnepper, Acta Astronaut. 170, 652–664.
- Federici et al. is JSR 58(3) 2021, the same paper as `federici2021integrated`. It is not a second 2023 paper.
- The 2021 UQ paper is by Brevault & Balesdent (Acta Astronaut. 187).
- The AAS 14-038 authors are Orr, Wall, VanZwieten & Hall.
- The TOSCA/ASTOS note is da Silveira, DLR SART TN-007/2020.
- The 2026 *Aerospace* paper is by Zolla, Zavoli, Migliorino & Bianchi.
- The 2025 review's authors (Oliveira & Cerqueira) come only from a citing paper.

Searched 2026-11-22. Framing (user, 2026-11-22): the thesis proposes a tool for preliminary
ascent-trajectory evaluation, not a new guidance or optimization method. This list is for a
second review strand, to be merged later with the guidance review (proposed §1.3).

**Status column**
- **bib**: already in `Thesis_Bibliography_DB.bib`.
- **V**: the title, venue and year were confirmed in this search.
- **M**: the details are from my memory or are partial, and must be checked before citing.
- **grey**: a thesis, report or presentation. Cite only if nothing peer-reviewed covers the point.

Ordered by year within each theme. Scope rule kept: optimization *methods* stay in §4.1. These
entries are about *evaluating ascent performance at the design stage*.

## A. Trajectory tools used in industry (the classics)

| Year | Reference | Status | What it gives the thesis |
|---|---|---|---|
| 1977 | Brauer, Cornick & Stevenson, *Capabilities and Applications of the Program to Optimize Simulated Trajectories (POST)*, NASA CR-2770 (NTRS 19770012832) | M | POST is the industry-standard point-mass ascent simulator and optimizer, built for the Shuttle |
| 1987 | Hargraves & Paris, "Direct Trajectory Optimization Using Nonlinear Programming and Collocation", *JGCD* 10(4), 338–343 | V | The method behind OTIS, the other standard conceptual-design tool |
| 1995 | Hanson, Shrader & Cruzen, "Ascent Guidance Comparisons" (NASA MSFC) | bib | Sets criteria for judging ascent schemes (performance, load constraints, operations cost) and compares them on common vehicles |
| 2017 | NASA, POST2 v5.0 (LAR-20549-1 / LAR-20550-1) | V, grey | POST2 is restricted to US government users and contractors, so a reduced tool fills a real access gap |

Sources note that POST is "difficult to use" (NASA MSFC) and needs an expert analyst. A 1995
NPS thesis built a GUI for it for that reason.

## B. Reduced-order trajectory models inside conceptual design / MDO

| Year | Reference | Status | What it gives the thesis |
|---|---|---|---|
| 2001 | Hammond, *Design Methodologies for Space Transportation Systems*, AIAA | V (year M) | Textbook source for the design loop that wraps a trajectory evaluation |
| 2012 | Balesdent, Bérend, Dépincé & Chriette, "A survey of multidisciplinary design optimization methods in launch vehicle design", *Struct. Multidisc. Optim.* 45, 619–642 | V | Most-cited survey here (~96 citations in one index). The trajectory is the costly discipline in launch-vehicle MDO |
| 2012 | Castellini, *Multidisciplinary design optimization for expendable launch vehicles*, PhD, Politecnico di Milano | grey | About 80 % of life-cycle cost is fixed in conceptual design. A fast, robust nested ascent optimizer |
| 2014 | Castellini, Lavagna, Riccardi & Büskens, *J. Spacecraft Rockets* (MDO model accuracy for ELVs) | M (title) | **Key paper.** First systematic accuracy check of engineering-level models: payload within ~12 % (1σ), under 2 s per design cycle |
| 2018 | Maddock et al., "Conceptual design analysis for a two-stage-to-orbit semi-reusable launch system for small satellites", *Acta Astronaut.* 152, 782– | V | Ascent evaluated by PSO inside the sizing loop and checked against an existing rocket |
| 2020 | Acquatella et al.(?), "Multidisciplinary modeling and simulation framework for launch vehicle system dynamics and control", *Acta Astronaut.* (DLR) | M (authors) | Trajectory optimization plus a 6-DOF model for preliminary GNC studies |
| 2021 | Dresia et al.(?), "Multidisciplinary Design Optimization of Reusable Launch Vehicles for Different Propellants and Objectives", *J. Spacecraft Rockets*, doi 10.2514/1.A34944 | V (authors M) | A 2-D ascent simulation inside a GA. First-stage Isp computed along the trajectory |
| 2022 | Morgado, Marta et al., "Multistage rocket preliminary design and trajectory optimization using a multidisciplinary approach", *SMO* | bib | Heuristic, multilevel design-plus-trajectory loop (Técnico) |
| 2023 | Federici et al., "Integrated Optimization of First-Stage SRM and Ascent Trajectory of Multistage Launch Vehicles", *J. Spacecraft Rockets* 60(4), doi 10.2514/1.A34930 | V (likely = `federici2021integrated` in new_entries.bib) | Concurrent motor-grain and full-ascent design |
| 2025 | Goldyn, Marwege, Riehmer, Klevanski & Gülhan, "Preliminary Design of Expendable and Reusable Mixed-Staged Launch Vehicles", *J. Spacecraft Rockets* 62(3), 955–978, doi 10.2514/1.A36174 | V | Recent DLR sizing method validated on several existing launchers |
| 2025 | "A systematic review of MDO methods applied to launch vehicle design and their contributions to concurrent engineering", *Discover Mech. Eng.* 4 | V (authors M) | Newest survey (Scopus to Jan 2025). The field centres on performance metrics |

## C. Fast performance estimates: analytic and surrogate

| Year | Reference | Status | What it gives the thesis |
|---|---|---|---|
| — | Schilling, *Launch Vehicle Performance Estimation* (methodology note) | grey | Classic shortcut: Δv penalty as a function of ascent time |
| 2016 | NASA MSFC, design of experiments and surrogate modeling in the Advanced Concepts Office (NTRS 20160012092), and multiPOST (NTRS 20160012115) | grey | POST automated over large trade sets. The solution space is multimodal, and runs often stop at local optima |
| 2017 | Thomas, Polsgrove & Holt, POST2 surrogate models for Mars Ascent Vehicle trades, NASA/TM-2017-219842 | V, grey | Surrogates replace POST2 in trade studies, with stated error |
| 2021 | "Uncertainty quantification for multidisciplinary launch vehicle design using model order reduction and spectral methods", *Acta Astronaut.* (S0094576521003374) | V (authors M) | Low-fidelity early-phase models leave performance uncertain; quantifies that uncertainty |
| 2022 | Teofilatto, Carletta & Pontani, "Analytic Derivation of Ascent Trajectories and Performance of Launch Vehicles", *Appl. Sci.* 12, 5685 | bib | Two-parameter analytic ascent (γ at the end of the gravity turn, coast length). Payload within 10 %, worst below 600 km. **Same parameters as this thesis's gravity-turn case** |
| 2022 | Zavoli et al., "Surrogate neural network for rapid flight performance evaluation of hybrid rocket engines", *J. Spacecraft Rockets* 59(6) | M | A neural-network surrogate inside an ascent MDO |
| 2026 | "Neural Network-Based Optimization of Hybrid Rocket Design for Modular Multistage Launch Vehicle", *Aerospace* 13(4), 374 | V (authors M) | Newest surrogate-in-the-loop work |

## D. Evaluation of guidance within design studies (bridge to §1.3)

| Year | Reference | Status | What it gives the thesis |
|---|---|---|---|
| 1995 | Hanson et al., Ascent Guidance Comparisons | bib | See A |
| 2014 | IGM vs PEG comparison (= `SONG2015463`) | bib | Two laws, one vehicle |
| 2014 | Orr et al., "Space Launch System Ascent Flight Control Design", AAS 14-038 | grey | MSFC's MAVERIC: 3-DOF trajectory and guidance design tool used for SLS |
| 2023 | Toso, *Preliminary design of reusable future space access vehicles*, PhD, Strathclyde | grey | Survey of trajectory programs (ASTOS, TOSCA, …) |
| — | DLR, comparison of TOSCA/RTS and ASTOS on a small-launcher LEO ascent (elib 144134) | grey, authors M | Two tools compared on one case |

## Pattern across the strand (for the merged review)

1. **Standard tools** (POST/POST2, OTIS, ASTOS) are accurate but restricted, expert-driven and slow
   for broad trades. NASA's own answer was automation (multiPOST) plus surrogates.
2. **Conceptual-design and MDO frameworks** nest a reduced-order (2-D/3-DOF) ascent model inside a
   sizing loop. Engineering-level accuracy of ~10–12 % payload is accepted (Castellini 2014,
   Teofilatto 2022).
3. **Common blind spot:** in all of A–C the ascent steering is fixed, usually an optimized open-loop
   pitch program or a gravity turn. The guidance law is never a design variable, and no framework
   compares laws on one vehicle against an optimal reference. That is the thesis tool's niche, and
   it joins this strand to the guidance gap already stated in the proposed §1.3 ¶5.

## Not yet found / weak spots

- I found no peer-reviewed 2023–2025 paper on a *rapid ascent assessment tool* as such. The recent
  work is MDO or surrogate based.
- Citation counts were not available beyond Balesdent 2012. "Highly cited" is claimed only there and
  for Hargraves & Paris.
- Every **M** entry needs its authors, title or year checked before it goes into the bib.
