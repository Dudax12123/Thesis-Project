# Local Refinement: the detailed text of thesis Section 4.2.4 before it was cut to a generic one (2026-10-30)

Kept for Chapter 5 (how and why) if wanted. LaTeX source, labels as at the time.

```latex
\subsection{Local Refinement}
\label{ssec:pmp_polish}

A particle swarm does not guarantee convergence to an optimum, not even a local one: the original algorithm can stagnate at the best point it has found~\cite{vandenbergh2010convergence}. A solution can then be refined, a local solver taking it as a starting point and carrying it onto the nearest optimum of the problem. Refinement is not a search: it starts near a solution and stays there, so its result is local, and a different starting point can lead to a different optimum~\cite{pontani2014particle}.

Refinement matters most for the architecture C of Section~\ref{ssec:indirect_pmp_impl}, because its best particle is the reference against which every other case is measured, and a reference short of its optimum understates every shortfall read against it. The best particle is therefore refined: a local solver takes it as a starting point and solves the necessary conditions of Section~\ref{ssec:indirect_ascent} directly, carrying it onto an extremal.

The shortfall has a specific cause in the penalized form of Section~\ref{ssec:cost_function}. The burn time and the terminal constraints enter one objective, and near feasibility the reward for a better trajectory is small next to the penalty of a small miss. For the references the better trajectory has a longer coast, and lengthening the coast while keeping the orbit requires the first-burn duration, $\gamma_p$ and the costates to change together in fixed ratios. The update of Eq.~\eqref{eq:pso_update} draws its random weights independently for each variable~\cite{biscani2020pagmo}, so a step rarely moves along that direction, and the swarm settles where it first meets the terminal constraints. Equality constraints narrow the region in which feasible solutions lie~\cite{pontani2014particle}, and in the indirect formulation the terminal residuals are highly sensitive to initial costates that have no direct physical meaning, which leaves the method a small convergence radius~\cite{hecht2023pso}. A local solver that moves all the unknowns together, along the sensitivities of the residuals, is free of these difficulties once it starts near the solution.
%Of the three references' swarm points, two still miss the target altitude, by $5$ and \qty{38}{\km}, and the third meets the terminal constraints on a coast far shorter than the optimal one; the refinement adds \qtyrange{1.7}{2.6}{\tonne} of propellant to them (Chapter~\ref{section:reference_results}). 

The refinement solves the necessary conditions directly instead of minimizing a penalty on
them. With the pitch-over angle $\gamma_p$ held fixed, five unknowns remain. Two fix the
direction of the initial costate vector $\boldsymbol{\lambda}_0 = (\lambda_{0r},\ \lambda_{0v},\
\lambda_{0\gamma})$ of Eq.~\eqref{eq:indirect_vector}, whose length is immaterial because
Eqs.~\eqref{eq:costate_r}--\eqref{eq:costate_gamma} are linear and homogeneous in the costates: its elevation
$\zeta$ out of the $(\lambda_{0v},\lambda_{0\gamma})$ plane and its angle $\kappa$ within that
plane,
\begin{equation}
  \frac{\boldsymbol{\lambda}_0}{\lVert\boldsymbol{\lambda}_0\rVert}
  = \bigl(\sin\zeta,\ \cos\zeta\cos\kappa,\ \cos\zeta\sin\kappa\bigr) \ .
  \label{eq:costate_angles}
\end{equation}
The other three are the arc durations: the first burn $\Delta t_1$, the coast $\Delta t_c$ and
the final burn $\Delta t_3$. Five conditions stand against them: the three terminal
constraints of Eq.~\eqref{eq:indirect_terminal} and the two equalities of
Eq.~\eqref{eq:duration_stationarity}; the inequality is checked on the solution rather than
imposed. The resulting square system is solved by the Levenberg--Marquardt
method~\cite{more1978levenberg, nocedal2006numerical}.
% [verify] nocedal2006numerical: not checked in hand; possible miscitation for this sentence
% (red-note review K6, 2026-10-08). Confirm against the book.
Far from the solution its step is a short step along the
steepest-descent direction, and close to it the step approaches the Gauss--Newton step, with
fast final convergence~\cite{madsen2004methods}; the swarm supplies a starting point close
enough for the second regime to be reached. Should a step carry the coast duration to a bound of
its search interval, the coast is held there and its condition becomes one-sided. The solve is
accepted once the terminal errors fall below \qty{1}{\m} in altitude, \qty{1}{\cm\per\s} in speed and
\qty{e-4}{\degree} in flight-path angle, and the two Hamiltonian conditions below
$5\times10^{-2}$.

Since the result is local, each reference is refined from the swarms of five
seeds (Chapter~\ref{ssec:case_definitions}), and the extremal of every seed is reported
(Table~\ref{tab:reference_seeds}).

The pitch-over angle is treated separately, because no costate condition governs it:
$\gamma_p$ acts through the first-stage trajectory, before any costate is propagated. It is
varied by continuation, which reaches the solution of a difficult problem step by step from an
easier one by deforming a parameter~\cite{zhu2017geometric}. Starting from the swarm's
value, $\gamma_p$ is stepped in small increments in both directions, each solve warm-started
from the extremal found at the previous step, and the extremal with the shortest burn time is
retained. The increments are kept small, so that each solve starts close to the extremal it
converges to.

A gradient-based method is admissible here despite the argument of
Section~\ref{sec:optimization} against such methods. The discontinuities that defeat a
gradient-based optimizer arise from events whose timing moves with the design vector: staging,
cut-off, fairing jettison. Within one solve the sequence of events is fixed: the first stage
changes only through $\gamma_p$, which is held, and the second-stage dynamics are smooth. It is
the continuation, not the solve, that moves the trajectory across events.

The same refinement is applied to the gravity turn flown under architecture B. A guidance law carries no costates, so at fixed $\gamma_p$ the three arc
durations are the only unknowns, and the three terminal constraints of
Eq.~\eqref{eq:indirect_terminal} fix them. When the coast reaches its bound no condition is
left to drop, so $\gamma_p$ is solved in its place and the continuation ends there. The
refinement relies on the durations setting the terminal state. This holds for the gravity turn,
whose steering is fixed, but not for a closed-loop law. Powered explicit guidance steers to the
target orbit itself and ends each burn on its own time-to-go, so its terminal errors barely
respond to the durations, the linearized system is close to singular, and the guidance cycle
makes the errors jump between neighboring durations. Such a law has no nearby root to converge
to, and its cases are reported at the swarm's point.
```
