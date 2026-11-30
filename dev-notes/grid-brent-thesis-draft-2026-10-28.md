# Grid + Brent in the thesis — draft for discussion (2026-10-28)

Nothing here is applied. Code: `22dfc9a`. Archives: `Output/results_matrix_chapter6_20261007/`
(gt_apogee and gt_direct re-flown; README section "Grid + Brent ... 2026-10-28").

## 1. Bibliography (two new entries)

```bibtex
@book{forsythe1977computer,
  author    = {Forsythe, George E. and Malcolm, Michael A. and Moler, Cleve B.},
  title     = {Computer Methods for Mathematical Computations},
  publisher = {Prentice-Hall}, address = {Englewood Cliffs, NJ}, year = {1977}
}
@book{press2007numerical,
  author    = {Press, William H. and Teukolsky, Saul A. and Vetterling, William T. and Flannery, Brian P.},
  title     = {Numerical Recipes: The Art of Scientific Computing}, edition = {3rd},
  publisher = {Cambridge University Press}, address = {Cambridge}, year = {2007}
}
```

- `brent1973algorithms` (in the bib): Ch. 5, golden section + successive parabolic interpolation,
  guaranteed convergence. Already cited for the method.
- `forsythe1977computer`: the bounded routine (`fmin`) that SciPy's `minimize_scalar(method="bounded")`
  implements; SciPy's documentation cites it.
- `press2007numerical`: the bracketing triplet (a < b < c, f(b) < f(a), f(c)) and Brent's method,
  Ch. 10. Section numbers of the 3rd edition not checked in hand: cite the chapter only.

## 2. Ch 3, architecture overview (`Thesis_Optimization_Background.tex`, line ~326)

Now: "Architecture A, apogee circularization (...), has a single design variable. Architectures B,
swarm optimized coast, C, optimal control, and D, direct insertion, share a particle swarm (...)."

Draft:
> Architectures A, apogee circularization, and D, direct insertion, have one or two design
> variables and are searched by a grid refined by Brent's method (Sections~\ref{ssec:grid_search}
> and \ref{ssec:direct}). Architectures B, swarm optimized coast, and C, optimal control, have
> four and seven and share a particle swarm (Sections~\ref{ssec:pso_coast} and
> \ref{ssec:indirect_pmp_impl}).

## 3. Ch 3, §ssec:grid_search, after the first paragraph

> The grid is refined around its best point. That point and its two neighbours bracket a
> minimum: the middle value lies below both ends~\cite{press2007numerical}. Within that bracket
> Brent's method, which combines golden-section search with parabolic
> interpolation~\cite{brent1973algorithms}, in its bounded form~\cite{forsythe1977computer},
> locates the minimum to \qty{1e-7}{\radian}; its point is kept only if it improves on the
> grid's. The grid thus selects the basin and Brent resolves it, for about twenty additional
> flights. The grid has \num{1000} points over the interval of $\gamma_p$ that the swarms
> also search.

(Open point: the A optimum lies on the edge of the feasible set — one kick shallower and no
apogee match exists. Brent's guarantee assumes one minimum within the bracket; there it works
because the edge is approached from the feasible side and the point is kept only if better.
Say so in one sentence, or leave it?)

## 4. Ch 3, §ssec:direct, replacing "A law that ends its burn ... interpolation~\cite{brent1973algorithms}."

> Both variables are searched as architecture A searches its one
> (Section~\ref{ssec:grid_search}), one inside the other: for each value of $\gamma_p$ on a
> \num{500}-point grid, the burn length minimizing Eq.~\eqref{eq:direct_objective} is found by
> a \num{21}-point grid over \qtyrange{50}{100}{\percent} refined by Brent's method, and the
> outer grid and refinement act on that minimum. A law that ends its burn on its own
> time-to-go is flown with the burn length taken from the law, leaving only the outer search
> over $\gamma_p$.

Also line ~564: "It is a two-variable search over" — fine as it stands.

## 5. Ch 5 (`Thesis_Methodology.tex`, ¶ Direct insertion, line ~606)

Unchanged in substance — only peg_direct is reported (gt_direct is archived, not reported). The
phrase "rather than by the swarm" stays true. Only if gt_direct's cost is quoted (below) does
Ch 5 need to say that it was flown.

## 6. Ch 6 cost (`Thesis_Results.tex`, §ssec:architecture_cost, line ~642)

Now: "the grid searches cost \num{1000} flights for apogee circularization and $518$ for direct
insertion, about two minutes each."

Draft:
> the grid searches cost \num{1016} flights for apogee circularization and $518$ for direct
> insertion, under a minute and about two minutes. With the burn length free, the same search
> over both variables reaches the point a $250\times1\,000$ swarm finds, its objective
> \num{3e-6} higher, with a tenth of the flights (\num{26067} against \num{250000}) and a
> twentieth of the wall-clock time (\qty{717}{\s} against \qty{4.3}{\hour}).

(Caveat: the swarm's 4.3 h was measured inside the batch, the 717 s on a lone run.)

Line ~652 "a grid search varies one parameter to meet one terminal condition" stays true for
the reported cases (A and law-terminated D).

## 7. Generated tables (regenerate with `tables --root`, not by hand)

Diff against `Thesis_Overleaf/Tables/` today:
- `architecture_cost`: apogee row 1000 -> 1016 flights, 0.035 -> 0.011 h.
- `caption_values`: `\circDvApogee` 92.9 -> 93.1.
- `full_results`, `gt_results`, `loss_budget`: gt_apogee 22 316 -> 22 319 kg (+246 -> +249 kg vs
  baseline; shortfall 333 -> 330 kg). "0.25 t" in §6.2 and Ch 7 stays 0.25 t.
- Prose to recheck after regenerating: §6.2 "its burn ends 0.18 t heavier" and "costs 0.72 t".
- Figures: re-run `make_all` (gt_apogee's trajectory moves by 1.3e-5 rad of kick).
