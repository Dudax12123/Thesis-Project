"""Penalty shape and penalty-weight schedule shared by the swarm objectives (2026-10-29).

Both swarm objectives (``pso_coast_solver._coast_objective_terms`` and
``indirect_pso_solver._objective_terms``) write each constraint term as
``penalty(w, d)``, d the non-dimensional error:

    PENALTY_FORM = "abs"       : w·|d|                       (every run before 2026-10-29)
    PENALTY_FORM = "quadratic" : w·d²/PENALTY_QUAD_REF        equal to "abs" at |d| = REF,
                                                              flat near d = 0

and multiply it by ``SCALE``, a run-time factor on the constraint weights only (the propellant
term is left alone). ``SCALE`` is 1 except while ``evolve`` flies a schedule
(PENALTY_SCHEDULE_STAGES > 1): the generation budget is split into that many stages, the factor
grows geometrically from PENALTY_SCHEDULE_START to 1 over them, and between stages the
population (pagmo keeps each particle's personal best in it) is re-scored at the new factor and
flown on with max_vel PENALTY_SCHEDULE_VMAX. The champion is returned scored at factor 1.
"""
import numpy as np

from Input_File import simulation_parameters as sim_params

SCALE = 1.0


def penalty(w, d):
    if sim_params.PENALTY_FORM == "abs":
        return SCALE * w * abs(d)
    if sim_params.PENALTY_FORM == "quadratic":
        return SCALE * w * d * d / sim_params.PENALTY_QUAD_REF
    raise ValueError(f"PENALTY_FORM must be 'abs' or 'quadratic', got {sim_params.PENALTY_FORM!r}")


def scheduled():
    return int(sim_params.PENALTY_SCHEDULE_STAGES) > 1


def evolve(pg, prob, pop, n_gen, make_algo, vmax0, verbose):
    """Fly n_gen generations in PENALTY_SCHEDULE_STAGES stages of growing penalty weight.

    make_algo(gen, max_vel, stage) returns a pagmo algorithm. Returns (pop, history).
    """
    global SCALE
    n_st = int(sim_params.PENALTY_SCHEDULE_STAGES)
    f0 = float(sim_params.PENALTY_SCHEDULE_START)
    factors = [f0 ** (1.0 - k / (n_st - 1)) for k in range(n_st)]
    cuts = np.linspace(0, n_gen, n_st + 1).round().astype(int)
    gens, gbest = [], []
    try:
        for k, fac in enumerate(factors):
            SCALE = fac
            if k > 0:                      # re-score every particle's personal best
                xs = pop.get_x()
                pop = pg.population(prob, size=0, seed=k)
                for x in xs:
                    pop.push_back(x)
            g = int(cuts[k + 1] - cuts[k])
            vmax = vmax0 if k == 0 else float(sim_params.PENALTY_SCHEDULE_VMAX)
            pop = make_algo(g, vmax, k).evolve(pop)
            gens.append(int(cuts[k + 1]))
            gbest.append(float(pop.champion_f[0]))
            if verbose:
                print(f"  stage {k}  gen {cuts[k + 1]:5d}  weight factor {fac:.3g}  "
                      f"max_vel {vmax:g}  J' {gbest[-1]:.6f}", flush=True)
    finally:
        SCALE = 1.0
    x0 = np.asarray(pop.champion_x, dtype=float)
    pop = pg.population(prob, size=0, seed=n_st)
    pop.push_back(x0)
    return pop, {'gen': np.array(gens), 'gbest': np.array(gbest)}
