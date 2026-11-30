# Lift and drag as functions of α: compiled recommendation (2026-11-30, rev. 4)

Rendered version: `lift-alpha-proposal-2026-11-30.pdf` (from the `.html` beside it).
Nothing in the thesis or the code has been changed. Pages are PDF pages of the files in
`Desktop/Tese/References/`.

## Decisions so far

- Constant zero-lift drag coefficient C_D0 = 0.2 (user, 2026-11-30: a Mach curve adds complexity; 0.2 confirmed). The Titan II
  curve chosen earlier the same day is withdrawn.
- PMP: lift and induced drag in the state equations only; costates as published (as drag).
- Not yet applied to the thesis (user: "don't apply for now").

## Constants

| Constant | Value | Basis |
|---|---|---|
| C_D0 | 0.2, constant in Mach | Edberg p. 382 (C_D may be held constant in Mach for ascent analysis); Edberg p. 394 (minimum launcher C_D "around 0.2 for much of the flight envelope"); Edberg p. 439 (ascent problem flies C_D = 0.2); Tewari Example 4.3, p. 239 (rocket ascent with constant C_D0 = 0.2) |
| C_Nα | 2 rad⁻¹ | Edberg Table 9.7, p. 613 (subsonic slender nose; cylinders negligible). Saturn V nose 2.9 rad⁻¹ at M 1.7, p. 625 |
| C_Lα = C_Nα − C_D0 | 1.8 rad⁻¹ | derived, Eq. aero_polar_coeffs |
| k_D = C_Nα / C_Lα² | 0.62 | derived, Eq. aero_polar_coeffs |
| A_r | 10.52 m², unchanged | body cross-section |

Today's 0.3 has no source that says 0.3. Changing to 0.2 lowers the drag by a third at α = 0.

## Sources (all already in the bib)

- `teofilatto2025trajectories` §1.8 "Rocket Aerodynamics", PDF p. 48: lift linear in α because α is
  limited in atmospheric flight, `L = ½ρV²S C_Lα α`; drag polar `C_D = C_D0 + k_D (C_Lα α)²`
  (Eq. 1.23); Scout data.
- `BollinoNavalOptim` (NPS dissertation, 2006), Eqs. 3.85 and 3.87, PDF p. 135:
  `C_D = C_A cos α + C_N sin α`, `C_L = C_N cos α − C_A sin α`. Replaces the unverified Anderson.
  Its bib entry is typed `@article` with journal "Naval Postgraduate School"; `@phdthesis` would be right.
- `Edberg`: pp. 55, 382, 394, 439, 608, 611, 613, 625.
- `tewari2011advanced` Example 4.3, PDF p. 239.
- `Ulrich`: lift needs α ≠ 0 (existing citation).
- Jorgensen and Anderson are no longer needed.

## Chapter 2, §Aerodynamic Forces (`Thesis_Ascent_Background.tex` l. 148–176)

```latex
The atmosphere acts on the vehicle through a single resultant force. For an axisymmetric launcher
it is resolved either in body axes, into an axial force $F_A$ along the longitudinal axis and a
normal force $F_N$ perpendicular to it, or in wind axes, into the drag $F_D$, opposite to the
velocity, and the lift $F_L$, normal to it (Figure~\ref{fig:Aerodynamic_Forces})~\cite{Edberg, Turner}.
Both depend strongly on the speed and on the local density, and they bear on the achievable
velocity and on the structural loads alike~\cite{Turner}.

% figure unchanged

Each force is written through a non-dimensional coefficient referred to a reference area $A_r$,
usually the maximum cross-section~\cite{Edberg, Turner}:
\begin{equation}
\begin{aligned}
C_A &= \frac{F_A}{qA_r} \ , & C_N &= \frac{F_N}{qA_r} \ , &
C_L &= \frac{F_L}{qA_r} \ , & C_D &= \frac{F_D}{qA_r} \ ,
\end{aligned}
\label{eq:cd}
\end{equation}
with the dynamic pressure
\begin{equation}
q = \frac{1}{2}\rho v^2 \ ,
\label{eq:q_dyn_press}
\end{equation}
which peaks (max-q) at intermediate altitude, where it drives both the drag losses and the
structural loads, and falls as the density decays further up~\cite{Ulrich}.

Launcher aerodynamic data are given in body axes, as $C_A$ and $C_N$ against $\alpha$ and the Mach
number~\cite{Edberg}, and are turned into wind axes by a rotation through the angle of
attack~\cite{BollinoNavalOptim}:
\begin{equation}
\begin{aligned}
C_L &= C_N\cos\alpha - C_A\sin\alpha \ , &
C_D &= C_N\sin\alpha + C_A\cos\alpha \ .
\end{aligned}
\label{eq:aero_rotation}
\end{equation}

Since the angle of attack stays small during atmospheric flight, the lift is taken linear in
$\alpha$ and the drag follows a polar~\cite{teofilatto2025trajectories}:
\begin{equation}
\begin{aligned}
C_L &= C_{L\alpha}\,\alpha \ , &
C_D &= C_{D0} + k_D\,C_L^{2} \ .
\end{aligned}
\label{eq:aero_polar}
\end{equation}
Lift thus requires $\alpha \neq 0$, whereas drag acts at any angle of attack~\cite{Ulrich}:
$C_{D0}$ is its value at zero incidence, and incidence adds a term quadratic in $\alpha$, as
measured launcher drag curves show~\cite{Edberg}.

For a slender body at small $\alpha$ the normal force grows as $C_N = C_{N\alpha}\,\alpha$, while
the axial force, even in $\alpha$, keeps its value at zero incidence, $C_A \simeq C_{D0}$~\cite{Edberg}.
In subsonic flow, slender-body theory gives $C_{N\alpha} = \qty{2}{\per\radian}$ for any smoothly
varying nose, referred to its base area, and a cylindrical body of constant diameter adds a
negligible normal force; supersonic values are higher~\cite{Edberg}. To first order in $\alpha$,
Eq.~\eqref{eq:aero_rotation} then gives the coefficients of Eq.~\eqref{eq:aero_polar}:
\begin{equation}
\begin{aligned}
C_{L\alpha} &= C_{N\alpha} - C_{D0} \ , &
k_D &= \frac{C_{N\alpha}}{C_{L\alpha}^{2}} \ .
\end{aligned}
\label{eq:aero_polar_coeffs}
\end{equation}
```

## Chapter 5, vehicle section (`Thesis_Results.tex`, `sec:vehicle`)

Table `tab:stage_params` l. 56: "Drag Coefficient 0.3" → "Zero-lift drag coefficient $C_{D0}$: 0.2",
"Normal-force slope $C_{N\alpha}$: \qty{2}{\per\radian}".

l. 71–75 replaced:

```latex
The aerodynamic coefficients follow Eq.~\eqref{eq:aero_polar}. The zero-lift drag coefficient is
held constant in Mach, as is usual in preliminary ascent analysis~\cite{Edberg}, at
$C_{D0} = 0.2$: the value that measured launcher drag coefficients approach over much of the flight
envelope, and that ascent studies adopt~\cite{Edberg, tewari2011advanced}. This removes the need for
a Mach-dependent aerodynamic database while keeping the altitude and speed dependence that dominates
the drag loss.

The normal-force slope is the slender-body value $C_{N\alpha} = \qty{2}{\per\radian}$~\cite{Edberg},
so Eq.~\eqref{eq:aero_polar_coeffs} gives $C_{L\alpha} = \qty{1.8}{\per\radian}$ and $k_D = 0.62$.
Supersonic slopes are higher, about \qty{2.9}{\per\radian} for the nose of the Saturn V at
Mach 1.7~\cite{Edberg}, so the lift is a lower estimate.

Both coefficients refer to the body cross-section of Table~\ref{tab:stage_params}. The fairing is
taken at the body diameter, so the nose is a single smoothly varying shape on that area, and the
cylindrical stages add no normal force~\cite{Edberg}.

Stage 1 flies at $\alpha = 0$, where the lift vanishes and the drag reduces to $C_{D0}$. Lift and
the induced drag act only on the Stage-2 arcs flown with drag.

The vehicle is a point mass, as is usual in ascent analysis~\cite{Edberg}. The pitching moment of
the normal force, and the side thrust of the engine gimbal that trims it~\cite{Edberg}, are not
modelled; $\alpha$ is realised without lag, as in Section~\ref{ssec:eom_state}.
```

The Mach sentence (l. 82–83, "never enters the motion") stays as it is.

## Appendix A (l. 129–130)

```latex
\paragraph{Lift --} The lift and induced drag of Eq.~\eqref{eq:aero_polar} can be switched off,
leaving the drag at $C_{D0}$. Removing drag gives the no-atmosphere mode of
Section~\ref{ssec:case_design}.
```

## Bibliography

No new entries. Optional: retype `BollinoNavalOptim` as `@phdthesis` with `school`.

## Code, after the text is agreed (not started)

- `rocket_specs`: `C_D0 = 0.2`, `C_N_ALPHA = 2.0`; derived `C_L_ALPHA`, `K_D` per Eq. aero_polar_coeffs;
  drop `C_D = 0.3` and `C_L = 0.1`.
- One `aero_forces(q, alpha) → (F_L, F_D)` from Eq. aero_polar, called by `rocket_dynamics`, the Stage-2
  kernels (`ra.stage2_drag` → `stage2_aero`) and the PMP `_stage2_state_rates`.
- PMP: DECIDED 2026-11-30, lift and induced drag in the state equations only; costates as published (as drag).
- `losses.py`: drag loss from α.
- Tests: α = 0 gives zero lift and C_D0 drag; lift sign; polar coefficients.
- Every Chapter 6 case is re-flown (~26 h + references), then `make_all` and `tables`.

## Falcon 9 values: searched 2026-11-30, none citable

- No peer-reviewed source gives Falcon 9 ascent C_D(M), C_A or C_Nα; SpaceX publishes none.
- Found only: a high-school telemetry estimate (Mapes, Society for Science abstract, average
  C_D 0.237–0.447); an ITB undergraduate thesis (Suarjaya, full text not online); a BTech CFD report
  on the nose cone only, Mach 0.3–1 (Gupta & Mathew 2022); an IMECE 2026 abstract (no values);
  retropropulsion/descent studies (C_D ≈ 1.6, engines-first); benchmarks that assume C_D = 0.75.

## Placement plan (2026-11-30, against Thesis_Overleaf origin/main e69f3c4)

Compiled chapters: 1 Introduction, 2 Ascent Flight Mechanics, 3 Ascent Guidance Laws,
4 Trajectory Optimization, 5 Implementation; App. A Simulator Settings and Options, App. B.
`Thesis_Results` (Ch 6) and `Thesis_Conclusions` (Ch 7) are commented out in Thesis.tex, so
`sec:vehicle` is not compiled. Values therefore go to Ch 5 §5.2.2, not to the Results vehicle section.

1. Ch 2 §2.2.3 Aerodynamic Forces, Thesis_Ascent_Background.tex l. 148–176: replace the body
   (text in the Chapter 2 block above). Removes the two-coefficient eq:cd and the closing
   sentences that cite the uncompiled sec:vehicle. Labels eq:cd, eq:q_dyn_press kept; adds
   eq:aero_rotation, eq:aero_polar, eq:aero_polar_coeffs.
2. Ch 4 §4.1.5 The Indirect Approach › Hamiltonian and Costate Equations,
   Thesis_Optimization_Background.tex l. 176: "with the derivatives of the drag and of the
   pseudo-forces left out" → "with the derivatives of the drag, the lift and the pseudo-forces left out".
3. Ch 5 §5.2.1 Model and Ambient Variables, Thesis_Implementation.tex l. 65: implemented list gains
   "aerodynamic coefficients that depend on the angle of attack but not on the Mach number";
   switch list gains "the lift".
4. Ch 5 §5.2.2 Launcher Variables, l. 83: remove "and the aerodynamic coefficients and the staging
   delays are assumed values" → "and the staging delays are assumed values"; insert the values
   paragraphs (C_D0 = 0.2; C_Nα = 2, C_Lα = 1.8, k_D = 0.62; fairing at body diameter) between l. 83
   and l. 85.
5. Ch 5 §5.2.4 Limitations, l. 116: append the pitching-moment / gimbal-trim sentence; add
   "aerodynamic coefficients constant in Mach" to the list.
6. Ch 5 §5.4 Ascent Cases, end of the paragraph at l. 287 (Cases B–D fly a Stage-1 gravity turn):
   add the α = 0 ⇒ no lift, drag C_D0 sentence, and that Case A carries both if a law steers before staging.
7. Figures cap_model_tree.png and cap_launcher_tree.png (dev-notes/figures/fig_capability_trees.py
   l. 59 and l. 84–85): "Lift on/off" stays; aero data "10.52 m², 0.3, 0.1 / A, C_D, C_L" →
   "10.52 m², 0.2, 2 rad⁻¹ / A_r, C_D0, C_Nα".
8. App. A §A.4 Environment and Vehicle Options, Thesis_Appendix_Capabilities.tex l. 129–131:
   replace the Lift paragraph (removes the uncompiled sec:vehicle reference).
9. Nomenclature, Thesis_Nomenclature.tex l. 45–52: add C_A, C_N, C_D0, C_Lα, C_Nα, k_D, F_A, F_N.
10. Deferred, not compiled: Thesis_Results.tex l. 33, 56, 71–75, 1035 and Thesis_Conclusions.tex
    l. 157, when Ch 6 is rebuilt from the re-flown set.
11. Extended Abstract (separate document): ExtendedAbstract_backg.tex l. 38, ExtendedAbstract_imple.tex l. 22–24.
