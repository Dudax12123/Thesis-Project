"""Swarm monitoring and the SLSQP polish, shared by the three swarm solvers
(2026-12-04; one swarm and one polish since 2026-12-06).

Two pieces, each used by ``pso_coast_solver``, ``direct_pso_solver`` and
``indirect_pso_solver``:

* ``Monitor`` -- records the swarm from inside its fitness call, one row per generation:
  the champion's J', its propellant and orbit miss, and the crashes of that generation.
  It reads the evaluations and changes none of them, so a monitored swarm is
  bit-identical to an unmonitored one. (Evolving pygmo's ``pso`` in chunks would also
  give a per-generation record, but it is not bit-identical to one call, even with
  ``memory=True``: measured 2026-12-04.) The swarm always runs all its generations.

* ``slsqp_polish`` (``SWARM_LOCAL_POLISH = "slsqp"``) -- one SLSQP run from the swarm's
  champion: minimise the burn-time fraction subject to the three orbit conditions as
  equality constraints, variables scaled to [0, 1], central-difference gradients. It
  stops on SLSQP's own test, set in physical units (``stop_rule``): an iteration that
  changes the propellant by less than ``SLSQP_STOP_KG`` with the orbit miss inside
  ``SLSQP_STOP_MISS`` of the feasibility tolerances (CONVERGED). Where the orbit cannot
  be met, it stops after ``SLSQP_STALL_ITER`` iterations without progress (STALLED).
  ``SLSQP_MAX_ITER`` is only a cap.

Removed 2026-12-06 (user): the stall hand-off (``SWARM_STALL_HANDOFF``, which ended the
swarm when its champion stopped gaining) and the polish rounds (``SLSQP_ROUNDS``, which
restarted SLSQP from its own point). The rounds made up for a stopping test that could
not be met: with ``SLSQP_FTOL = 1e-12`` SLSQP needed the orbit miss below a nanometre,
so it stopped on a crash (mode 6), the line search (mode 8) or the iteration cap
(mode 9), or passed the test by chance after hundreds of iterations at the noise floor.

Exit flags (``pso_exit`` and the polish's ``flag``) are computed from the flights, not
taken from the solvers: pygmo's PSO has none, and a non-zero SLSQP status does not mean
the point is unusable: a feasible point that improves on the swarm's is kept whatever
the mode, and labelled ``IMPROVED (mode n)``.

Feasible = |dh| < FEAS_DH_M and |dv| < FEAS_DV_MS and |dgamma| < FEAS_DG_DEG.
"""
import time

import numpy as np

from Auxiliary import rocket_specs
from Input_File import simulation_parameters as sim_params


# ---------------------------------------------------------------------------
# Feasibility
# ---------------------------------------------------------------------------

def tolerances():
    return (float(sim_params.FEAS_DH_M), float(sim_params.FEAS_DV_MS),
            float(sim_params.FEAS_DG_DEG))


def feasible(m):
    """m: a metrics dict (J_nd, dh [m], dv [m/s], dg [deg], prop [kg]) or None (crash).
    A path limit (indirect_pmp under QALPHA_LIMIT_KPA_DEG / ALTITUDE_FLOOR_KM, 2026-12-11)
    adds 'ineq', each g >= 0 in units of its own tolerance: feasible while g > -1."""
    if m is None:
        return False
    th, tv, tg = tolerances()
    return (abs(m['dh']) < th and abs(m['dv']) < tv and abs(m['dg']) < tg
            and all(g > -1.0 for g in m.get('ineq', ())))


def polish_method():
    method = getattr(sim_params, "SWARM_LOCAL_POLISH", "none")
    if method not in ("none", "slsqp"):
        raise ValueError(f"SWARM_LOCAL_POLISH must be 'none' or 'slsqp', got {method!r}")
    return method


# ---------------------------------------------------------------------------
# The monitor
# ---------------------------------------------------------------------------

class Monitor:
    """One row per generation of the swarm. Generation 0 is the initial population.

    n_particles : evaluations per generation (pagmo's pso flies each particle once).
    stopped_at  : None for every swarm flown here; a replayed archive (--repolish) of a
                  swarm the old stall hand-off ended carries its generation.
    """

    def __init__(self, n_particles):
        self.n = int(n_particles)
        self.window = int(sim_params.SWARM_STALL_WINDOW)
        self.tol_kg = float(sim_params.SWARM_STALL_KG)
        self.n_eval = 0
        self.best_f = np.inf
        self.best_x = None
        self.best_m = None
        self.crashes = 0
        self.stopped_at = None
        self.rows = []          # (gen, best_f, prop, dh, dv, dg, feasible, crash fraction)

    def record(self, x, f, metrics):
        """Call once per fitness evaluation, after the value is final."""
        self.n_eval += 1
        if metrics is None:
            self.crashes += 1
        if f < self.best_f:
            self.best_f = float(f)
            self.best_x = [float(v) for v in x]
            self.best_m = metrics
        if self.n_eval % self.n == 0:
            self._close_generation()

    def _close_generation(self):
        gen = self.n_eval // self.n - 1
        m = self.best_m
        self.rows.append((gen, self.best_f,
                          m['prop'] if m else np.nan, m['dh'] if m else np.nan,
                          m['dv'] if m else np.nan, m['dg'] if m else np.nan,
                          feasible(m), self.crashes / self.n))
        self.crashes = 0

    def stalled(self):
        """Champion feasible over the last `window` generations, its propellant up by
        less than tol_kg over them. A diagnostic of the last generation (the exit
        flag's STALLED / STILL_IMPROVING); it stops nothing. None when the champion missed
        the orbit somewhere in the window: the test is on propellant, which says nothing
        about an infeasible swarm (2026-12-11: B_gravity_turn, its champion missing the
        orbit and unchanged over 500 generations, was labelled STILL_IMPROVING)."""
        tail = self.rows[-(self.window + 1):]
        if not tail or not all(r[6] for r in tail):
            return None
        if len(self.rows) <= self.window:
            return False
        return (tail[-1][2] - tail[0][2]) < self.tol_kg

    def history(self):
        """{'gen', 'gbest'} in the solvers' LAST_*_HISTORY layout, plus the monitor's
        own channels."""
        if not self.rows:
            return None
        a = np.array([r[:6] + (float(r[6]), r[7]) for r in self.rows], dtype=float)
        return {'gen': a[:, 0].astype(int), 'gbest': a[:, 1], 'prop': a[:, 2],
                'dh': a[:, 3], 'dv': a[:, 4], 'dg': a[:, 5], 'feasible': a[:, 6] > 0.5,
                'crash_frac': a[:, 7]}


# The monitor of the swarm in progress (None outside a swarm). The fitness calls
# reach it here because pagmo flies a deep copy of the problem object.
ACTIVE = None


def start(n_particles):
    """Install a monitor for the swarm about to be created; returns it."""
    global ACTIVE, REPLAYED_FROM
    ACTIVE = Monitor(n_particles)
    REPLAYED_FROM = None
    return ACTIVE


def stop():
    global ACTIVE
    mon, ACTIVE = ACTIVE, None
    return mon


def record(x, f, metrics_fn, result):
    """Fitness-side hook: a no-op when no swarm is monitored. metrics_fn(result) is
    evaluated only when a monitor is active."""
    if ACTIVE is None:
        return
    m = None
    if result is not None:
        try:
            m = metrics_fn(result)
        except Exception:       # the record must never cost the swarm a particle
            m = None
    ACTIVE.record(x, f, m)


# ---------------------------------------------------------------------------
# A swarm replayed from an archive (run_results_matrix --repolish)
# ---------------------------------------------------------------------------

# Set by load_replay, taken (and cleared) by the solver, which then skips its swarm and
# polishes the archived champion. pso_coast and indirect_pmp take it.
REPLAY = None


def load_replay(npz_path):
    """Read a swarm's champion and record from a hybrid run's archive into REPLAY."""
    global REPLAY
    z = np.load(npz_path, allow_pickle=True)
    for k in ('hybrid_x_swarm', 'hybrid_hist_gen', 'search_local_n_evaluations'):
        if k not in z.files:
            raise ValueError(f"{npz_path} holds no swarm record ({k} missing)")
    stopped = int(z['search_pso_stopped_at']) if 'search_pso_stopped_at' in z.files else -1
    REPLAY = {'source': str(npz_path), 'x': [float(v) for v in z['hybrid_x_swarm']],
              'n_eval': int(z['n_evaluations']) - int(z['search_local_n_evaluations']),
              'stopped_at': None if stopped < 0 else stopped,
              'rows': list(zip(*(np.asarray(z['hybrid_hist_' + k]).tolist() for k in
                                 ('gen', 'gbest', 'prop', 'dh', 'dv', 'dg', 'feasible',
                                  'crash_frac'))))}
    return REPLAY


def take_replay(n_particles):
    """The archived swarm as a finished Monitor (None when nothing is replayed)."""
    global REPLAY, REPLAYED_FROM
    if REPLAY is None:
        return None
    r, REPLAY = REPLAY, None
    REPLAYED_FROM = r['source']
    mon = Monitor(n_particles)
    mon.rows = [(int(g), float(f), p, h, v, d, bool(ok), cf)
                for g, f, p, h, v, d, ok, cf in r['rows']]
    mon.n_eval, mon.stopped_at = r['n_eval'], r['stopped_at']
    mon.best_x, mon.best_f = list(r['x']), float(mon.rows[-1][1])
    return mon


REPLAYED_FROM = None


# ---------------------------------------------------------------------------
# Exit flags
# ---------------------------------------------------------------------------

def _on_bound(x, lb, ub, rel=1e-3):
    """Indices of x on a bound of its box. A pinned variable (lb == ub, e.g. a steered
    first stage's gamma_p under STAGE1_STEERED_KICK = False) is never reported."""
    lb, ub = np.asarray(lb, dtype=float), np.asarray(ub, dtype=float)
    span = ub - lb
    free = span > 0
    z = (np.asarray(x, dtype=float) - lb) / np.where(free, span, 1.0)
    return [int(i) for i in np.flatnonzero(((z < rel) | (z > 1.0 - rel)) & free)]


def pso_exit(x, metrics, lb, ub, mon=None):
    """The swarm's exit flag, from its champion's flight and the monitor's record."""
    flag = {'feasible': feasible(metrics), 'on_bound': _on_bound(x, lb, ub),
            'stalled': None, 'stopped_at': None, 'generations': None,
            'crash_frac_last': None}
    if mon is not None and mon.rows:
        flag['generations'] = int(mon.rows[-1][0])
        flag['stopped_at'] = mon.stopped_at
        flag['crash_frac_last'] = float(mon.rows[-1][7])
        stalled = mon.stalled()
        flag['stalled'] = None if stalled is None else bool(stalled)
    words = ["FEASIBLE" if flag['feasible'] else "INFEASIBLE"]
    if flag['stalled'] is not None:
        words.append("STALLED" if flag['stalled'] else "STILL_IMPROVING")
    if flag['stopped_at'] is not None:
        words.append(f"HANDED_OFF_AT_GEN_{flag['stopped_at']}")
    if flag['on_bound']:
        words.append("ON_BOUND" + str(flag['on_bound']))
    flag['label'] = ",".join(words)
    return flag


# ---------------------------------------------------------------------------
# SLSQP polish
# ---------------------------------------------------------------------------

# Every solver's J_nd is the Stage-2 burn time over T_MAX_2 = M_PROP_2 / mdot_2, and the
# propellant left is M_PROP_2 - mdot_2 * t_burn, so a change dJ in the objective is
# dJ * M_PROP_2 kg of propellant (pinned for the three solvers in test_hybrid_search).
KG_PER_J = float(rocket_specs.M_PROP_2)

# What SLSQP sees when a flight crashes: the worst burn fraction and a miss larger than
# any flight that ends can have (10 000 km, 10 km/s, 180 deg), so that the L1 merit
# function of its line search never prefers a crash to a flown point. Until 2026-12-06 a
# crash read as 10 km / 10 km/s / 10 deg, less than the 100 km misses SLSQP's own
# iterates reach far from the orbit, and the line search accepted crashes; the next
# Jacobian was then zero and SLSQP stopped on mode 6.
CRASH_J = 1.0
CRASH_MISS = (1e7, 1e4, 180.0)            # [m, m/s, deg]
CRASH_INEQ = -1e7                         # a path limit's g, in units of its tolerance


def stop_rule():
    """(ftol, constraint scale) for SLSQP.

    SLSQP has one tolerance, ftol, and declares convergence (mode 0) when the last
    iteration changed the objective by less than ftol (or its step was shorter than
    ftol) AND the sum of the constraint violations is below ftol. The objective is
    J_nd, so ftol = SLSQP_STOP_KG / KG_PER_J. The constraints are the three misses in
    units of their feasibility tolerances, times ftol / SLSQP_STOP_MISS, so the second
    half of the test reads |dh|/FEAS_DH_M + |dv|/FEAS_DV_MS + |dg|/FEAS_DG_DEG <
    SLSQP_STOP_MISS. Scaling an equality constraint changes neither the QP step nor the
    L1 merit function (its multiplier scales inversely), only this test.
    """
    stop_kg = float(sim_params.SLSQP_STOP_KG)
    stop_miss = float(sim_params.SLSQP_STOP_MISS)
    if stop_kg <= 0 or stop_miss <= 0:
        raise ValueError("SLSQP_STOP_KG and SLSQP_STOP_MISS must be positive")
    ftol = stop_kg / KG_PER_J
    return ftol, ftol / stop_miss


def slsqp_polish(flight, x0, lb, ub, m0, to_local=None, to_x=None, verbose=True):
    """One SLSQP run from the swarm's point.

    flight(x) -> metrics dict or None, x in the solver's own decision vector.
    to_local / to_x map that vector to the polish's variables and back (the PMP polishes
    its costate direction as two angles; None = identity); lb, ub bound the polish's
    variables. m0 is the swarm point's metrics.

    Minimises J_nd (the burn-time fraction the swarms minimise) subject to
    dh = dv = dgamma = 0 and stops on stop_rule(). Returns (x, metrics, flag); x is the
    swarm's point unless the polish is kept.
    """
    from scipy.optimize import minimize
    to_local = to_local or (lambda x: [float(v) for v in x])
    to_x = to_x or (lambda y: [float(v) for v in y])
    lb, ub = np.asarray(lb, dtype=float), np.asarray(ub, dtype=float)
    span = ub - lb
    # A pinned variable (lb == ub) stays at lb: its scaled coordinate is boxed to [0, 0],
    # takes no derivative probes, and lb + span*z maps every z back to lb.
    free = span > 0
    tol = np.array(tolerances())
    ftol, c_scale = stop_rule()
    eps = float(sim_params.SLSQP_EPS)
    cache, n_eval = {}, [0]
    best = {'J': np.inf, 'z': None}         # the best feasible ascent SLSQP flew

    def key(z):
        return tuple(np.round(np.asarray(z, dtype=float), 15))

    def fly(z):
        k = key(z)
        if k not in cache:
            n_eval[0] += 1
            m = flight(to_x(lb + span * np.clip(np.asarray(k), 0.0, 1.0)))
            cache[k] = m
            if feasible(m) and m['J_nd'] < best['J']:
                best.update(J=float(m['J_nd']), z=np.array(k))
        return cache[k]

    def obj(z):
        m = fly(z)
        return CRASH_J if m is None else float(m['J_nd'])

    def ceq(z):
        m = fly(z)
        miss = CRASH_MISS if m is None else (m['dh'], m['dv'], m['dg'])
        return np.asarray(miss, dtype=float) / tol * c_scale

    # Path limits (D4/D5): inequalities g >= 0 in units of their tolerances, scaled as the
    # orbit conditions are, so SLSQP's own test reads them the same way. None when off:
    # the problem is then exactly the orbit-only one.
    n_ineq = len((m0 or {}).get('ineq', ()))

    def cin(z):
        m = fly(z)
        g = [CRASH_INEQ] * n_ineq if m is None else m['ineq']
        return np.asarray(g, dtype=float) * c_scale

    # The accepted iterates, one row each: SLSQP asks for derivatives only at the point
    # its line search accepted (and at the start), so jacobians() records them. The
    # callback's point is not one: scipy calls it with the first trial point of the next
    # line search.
    hist, z_hist = [], []
    seen = {'rows': 0, 'idle': 0, 'calls': 0}   # the callback's count of SLSQP iterations
    n_stall = int(sim_params.SLSQP_STALL_ITER)
    stop_kg, stop_miss = float(sim_params.SLSQP_STOP_KG), float(sim_params.SLSQP_STOP_MISS)
    stall = {'at': None}

    def miss_units(m):
        return float(np.sum(np.abs([m['dh'], m['dv'], m['dg']]) / tol))

    def note_iterate(k):
        m = cache[k]
        z_hist.append(np.asarray(k))
        it = seen['calls']                  # the SLSQP iteration that accepted it
        hist.append((it, n_eval[0], np.nan, np.nan, np.nan, np.nan, np.nan, False)
                    if m is None else
                    (it, n_eval[0], m['prop'], m['dh'], m['dv'], m['dg'],
                     miss_units(m), feasible(m)))
        # No progress: each of the last n_stall iterations changed the propellant by less
        # than SLSQP_STOP_KG (SLSQP's own objective test, n_stall times running), and
        # over them the orbit miss came down by less than SLSQP_STOP_MISS. The miss is
        # judged over the window, not per iteration: a miss falling 13 % an iteration
        # (A_bilinear_tangent, 2026-12-06) moves less than 0.1 in each step near 0.5 and
        # still reaches SLSQP's own test a few iterations later. (A crashed iterate
        # compares as NaN: never a stall.)
        if stall['at'] is None and len(hist) > n_stall:
            prop = np.array([r[2] for r in hist[-n_stall - 1:]])
            miss = np.array([r[6] for r in hist[-n_stall - 1:]])
            if (np.all(np.abs(np.diff(prop)) < stop_kg)
                    and miss[0] - miss[-1] < stop_miss):
                stall['at'] = len(hist) - 1

    # Central differences with the step SLSQP_EPS (2026-12-06). The misses curve too much
    # for a forward difference: on C_gravity_turn's costate angles one of step 1e-6 was
    # 19 % off, against 0.04 % central, and SLSQP crawled 3-4 m short of the orbit
    # until its stall test stopped it. One-sided where the box ends within the step or a
    # probe crashes (a difference across a crash is not a derivative); a zero column when
    # both do. One set of probes serves the objective and the constraints.
    jac_cache = {}

    def jacobians(z):
        k = key(z)
        if k not in jac_cache:
            fly(k)
            note_iterate(k)
            z = np.asarray(k)
            f0, c0 = obj(z), ceq(z)
            g, a = np.zeros(len(z)), np.zeros((3, len(z)))
            b, b0 = np.zeros((n_ineq, len(z))), (cin(z) if n_ineq else None)
            for i in range(len(z)):
                if not free[i]:
                    continue                # pinned: a zero column
                probes = []
                for step in (eps, -eps):
                    zs = z.copy()
                    zs[i] = z[i] + step
                    if 0.0 <= zs[i] <= 1.0 and fly(zs) is not None:
                        probes.append(np.asarray(key(zs)))
                if len(probes) == 2:
                    zp, zm = probes
                    dz = zp[i] - zm[i]
                    g[i] = (obj(zp) - obj(zm)) / dz
                    a[:, i] = (ceq(zp) - ceq(zm)) / dz
                    if n_ineq:
                        b[:, i] = (cin(zp) - cin(zm)) / dz
                elif probes:
                    dz = probes[0][i] - z[i]
                    g[i] = (obj(probes[0]) - f0) / dz
                    a[:, i] = (ceq(probes[0]) - c0) / dz
                    if n_ineq:
                        b[:, i] = (cin(probes[0]) - b0) / dz
            jac_cache[k] = (g, a, b)
        return jac_cache[k]

    printed = [0]

    def callback(intermediate_result):
        seen['calls'] += 1
        # An iteration that accepted no new point (scipy then asks for no derivatives)
        # is an iteration without progress too.
        seen['idle'] = seen['idle'] + 1 if len(hist) == seen['rows'] else 0
        seen['rows'] = len(hist)
        if stall['at'] is None and seen['idle'] >= n_stall:
            stall['at'] = len(hist) - 1
        if verbose and hist and hist[-1][0] >= printed[0] + 10:
            r = hist[-1]
            printed[0] = r[0]
            print(f"  [SLSQP] iteration {r[0]:4d}, {r[1]:5d} ascents: "
                  + ("crashed" if np.isnan(r[2]) else
                     f"propellant {r[2]:.3f} kg, miss {r[3]:.3g} m {r[4]:.3g} m/s "
                     f"{r[5]:.3g} deg"), flush=True)
        if stall['at'] is not None:
            raise StopIteration     # scipy ends the run with status 99

    t0 = time.time()
    z0 = np.clip((np.asarray(to_local(x0), dtype=float) - lb) / np.where(free, span, 1.0),
                 0.0, 1.0) * free
    constraints = [{'type': 'eq', 'fun': ceq, 'jac': lambda z: jacobians(z)[1]}]
    if n_ineq:
        constraints.append({'type': 'ineq', 'fun': cin, 'jac': lambda z: jacobians(z)[2]})
    res = minimize(obj, z0, method="SLSQP", jac=lambda z: jacobians(z)[0],
                   bounds=[(0.0, 1.0) if f else (0.0, 0.0) for f in free],
                   constraints=constraints,
                   callback=callback,
                   options={'maxiter': int(sim_params.SLSQP_MAX_ITER), 'ftol': ftol})
    mode = int(res.status)
    # A stall ends the run from the callback (status 99), at the trial point of the next
    # line search: the result is the last accepted iterate. Otherwise SLSQP's own x is an
    # accepted iterate; on mode 0 after a line search it asked for no derivatives there,
    # so it is recorded here.
    stalled = mode == 99 and stall['at'] is not None
    if stalled:
        z1 = z_hist[-1]
    else:
        z1 = np.asarray(key(res.x))         # the point flown, to the last bit
        fly(z1)
        if not z_hist or not np.array_equal(z_hist[-1], z1):
            note_iterate(key(z1))
    m1 = fly(z1)
    z_last = z1
    # The last iterate can be worse than a point SLSQP flew on the way, or crash. When it
    # is not feasible, keep the best feasible ascent it flew; the label says so. A
    # feasible last iterate always stands: a probe at the edge of the tolerances scores
    # better and would bias every polish.
    from_visit = best['z'] is not None and not feasible(m1)
    if from_visit:
        z1 = best['z']
        m1 = fly(z1)
    x1 = to_x(lb + span * np.clip(z1, 0.0, 1.0))
    ok_feas = feasible(m1)
    # Not worse than the swarm: by burn time when the swarm point was feasible; any
    # feasible point beats an infeasible swarm point.
    kept = ok_feas and (not feasible(m0) or m1['J_nd'] <= m0['J_nd'] + 1e-12)
    bound = _on_bound(z1, np.zeros(len(z0)), free.astype(float), rel=1e-6)
    on_b = "_ON_BOUND" + str(bound) if bound else ""
    # SLSQP's iterations; the history has a row per accepted point, the swarm's first.
    n_iter = int(getattr(res, 'nit', max(len(hist) - 1, 0)))
    if stalled:
        why = (f"stalled: {n_stall} iterations each under {stop_kg:g} kg, the miss down "
               f"by under {stop_miss:g} of its tolerances over them")
    else:
        why = f"mode {mode}: {res.message}"
    # How SLSQP ended: CONVERGED (its own test, in the units of stop_rule), STALLED (the
    # same test without the orbit, n_stall times running) or the mode. The point is kept
    # whenever it is feasible and not worse, whatever the ending (2026-12-05): mode 8
    # ("positive directional derivative") is what an optimum on a bound can return; such
    # a point is IMPROVED, not CONVERGED.
    if kept and not from_visit and (mode == 0 or stalled):
        label = ("CONVERGED" if mode == 0 else "STALLED") + on_b
    elif kept and from_visit:
        label = (f"BEST_VISITED{on_b} ({why}; its last iterate "
                 + ("crashed" if fly(z_last) is None else "was infeasible") + ")")
    elif kept:
        label = f"IMPROVED{on_b} ({why})"
    elif ok_feas:
        label = (f"NOT_KEPT ({why}; {m0['prop'] - m1['prop']:.3f} kg less propellant "
                 "than the swarm point)")
    else:
        label = f"FAILED ({why}; infeasible)"
    hist_a = np.array(hist, dtype=float).reshape(-1, 8)
    flag = {'label': label, 'kept': kept, 'mode': mode, 'stalled': stalled,
            'from_visit': from_visit, 'message': why, 'iterations': n_iter,
            'n_evaluations': n_eval[0], 'wall_clock_s': time.time() - t0,
            'on_bound': bound, 'stop_kg': stop_kg, 'stop_miss': stop_miss,
            'x_swarm': [float(v) for v in x0], 'x_polished': [float(v) for v in x1],
            'prop_swarm': (m0 or {}).get('prop', np.nan),
            'prop_polished': (m1 or {}).get('prop', np.nan),
            'history': {'iter': hist_a[:, 0].astype(int), 'n_eval': hist_a[:, 1].astype(int),
                        'prop': hist_a[:, 2], 'dh': hist_a[:, 3], 'dv': hist_a[:, 4],
                        'dg': hist_a[:, 5], 'miss': hist_a[:, 6],
                        'feasible': hist_a[:, 7] > 0.5}}
    if verbose:
        print(f"\n[SLSQP polish] {n_iter} iterations, {n_eval[0]} ascents, "
              f"{flag['wall_clock_s']:.1f}s: {label}; propellant {flag['prop_swarm']:.1f} -> "
              f"{flag['prop_polished']:.1f} kg "
              f"({'polished point kept' if kept else 'swarm point kept'})", flush=True)
    return (x1, m1, flag) if kept else ([float(v) for v in x0], m0, flag)


# ---------------------------------------------------------------------------
# The record a solver leaves for the archive
# ---------------------------------------------------------------------------

LAST = None


def finish(x_swarm, m_swarm, lb, ub, mon, flight, to_local=None, to_x=None, verbose=True):
    """After a swarm: its exit flag, then the polish if one is configured. Sets LAST and
    returns the decision vector to use.

    x_swarm is in the solver's decision vector; lb, ub bound the polish's variables,
    to_local(x_swarm) (identity when None), and the ON_BOUND test reads them too."""
    global LAST
    loc = (to_local or (lambda x: [float(v) for v in x]))(x_swarm)
    pflag = pso_exit(loc, m_swarm, lb, ub, mon)
    if verbose:
        print(f"\n[swarm exit] {pflag['label']}", flush=True)
    LAST = {'pso': pflag, 'polish': None,
            'n_swarm_evaluations': None if mon is None else int(mon.n_eval),
            'history': None if mon is None else mon.history()}
    x, m = list(x_swarm), m_swarm
    if polish_method() == "slsqp":
        x, m, LAST['polish'] = slsqp_polish(flight, x_swarm, lb, ub, m_swarm,
                                            to_local=to_local, to_x=to_x, verbose=verbose)
    # The path limits' values at the point kept (D4/D5), for the archive and the report.
    LAST['path'] = {k: float(m[k]) for k in ('qalpha_max', 'h_low') if m and k in m}
    if verbose and LAST['path']:
        text = {'qalpha_max': "peak q*alpha {:.2f} kPa deg", 'h_low': "lowest point {:.1f} m"}
        print("[path limits] " + ", ".join(
            text[k].format(v) for k, v in LAST['path'].items())
            + ("" if feasible(m) else "  (NOT met: the point kept is infeasible)"), flush=True)
    return x


def active():
    """True when the run asks for anything beyond the plain swarm."""
    return polish_method() != "none"


def archive_extra():
    """Flat fields for the archive; 'search_' ones also reach the results CSV."""
    if LAST is None:
        return {}
    p, q = LAST['pso'], LAST['polish']
    names = {'qalpha_max': 'search_qalpha_max_kpa_deg', 'h_low': 'search_h_low_m'}
    path = {names[k]: v for k, v in (LAST.get('path') or {}).items()}
    out = {**path, 'search_pso_exit': p['label'],
           'search_repolished_from': REPLAYED_FROM or '',
           'search_pso_generations': -1 if p['generations'] is None else p['generations'],
           'search_pso_stopped_at': -1 if p['stopped_at'] is None else p['stopped_at']}
    n = LAST['n_swarm_evaluations']
    for k, v in (LAST['history'] or {}).items():
        out['hybrid_hist_' + k] = v
    if q is not None:
        out.update({'search_local_method': 'slsqp', 'search_local_exit': q['label'],
                    'search_local_mode': int(q['mode']),
                    'search_local_iterations': int(q['iterations']),
                    'search_local_n_evaluations': int(q['n_evaluations']),
                    'search_local_stop_kg': float(q['stop_kg']),
                    'search_local_stop_miss': float(q['stop_miss']),
                    'search_local_prop_swarm': float(q['prop_swarm']),
                    'search_local_prop_polished': float(q['prop_polished']),
                    'hybrid_x_swarm': q['x_swarm'], 'hybrid_x_polished': q['x_polished']})
        for k, v in q['history'].items():
            out['hybrid_polish_hist_' + k] = v
    if active() and n is not None:
        out['n_evaluations'] = n + (0 if q is None else int(q['n_evaluations']))
    return out
