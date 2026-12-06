"""Swarm monitoring, stall hand-off and SLSQP polish, shared by the three swarm solvers
(2026-12-04).

Three pieces, each used by ``pso_coast_solver``, ``direct_pso_solver`` and
``indirect_pso_solver``:

* ``Monitor`` -- records the swarm from inside its fitness call, one row per generation:
  the champion's J', its propellant and orbit miss, and the crashes of that generation.
  It reads the evaluations and changes none of them, so a monitored swarm is
  bit-identical to an unmonitored one. (Evolving pygmo's ``pso`` in chunks would also
  give a per-generation record, but it is not bit-identical to one call, even with
  ``memory=True``: measured 2026-12-04.)

* the stall hand-off (``SWARM_STALL_HANDOFF``) -- at a generation boundary the monitor
  stops the swarm when its champion has been feasible for the last ``SWARM_STALL_WINDOW``
  generations and its propellant rose by less than ``SWARM_STALL_KG`` over them. It
  stops by raising ``StopSwarm`` out of the fitness call; the solver catches it and
  takes the champion from the monitor (pagmo's population is lost with the call, and
  its champion is the best fitness evaluated, which is the monitor's too). Up to that
  generation the swarm is the unmonitored one.

* ``slsqp_polish`` (``SWARM_LOCAL_POLISH = "slsqp"``) -- from the swarm's champion,
  minimise the burn-time fraction subject to the three orbit conditions as equality
  constraints, variables scaled to [0, 1], finite-difference gradients.

Exit flags (``pso_exit`` and the polish's ``flag``) are computed from the flights, not
taken from the solvers: pygmo's PSO has none, and SLSQP's ``status == 0`` means only
that its KKT test passed, not that the orbit was reached or the swarm point improved on.
Nor does a non-zero status mean failure: a feasible point that improves on the swarm's is
kept whatever the mode, and labelled ``IMPROVED (mode n)``.

Feasible = |dh| < FEAS_DH_M and |dv| < FEAS_DV_MS and |dgamma| < FEAS_DG_DEG.
"""
import time

import numpy as np

from Input_File import simulation_parameters as sim_params


class StopSwarm(Exception):
    """Raised out of a fitness call to end the swarm at a stall."""


# ---------------------------------------------------------------------------
# Feasibility
# ---------------------------------------------------------------------------

def tolerances():
    return (float(sim_params.FEAS_DH_M), float(sim_params.FEAS_DV_MS),
            float(sim_params.FEAS_DG_DEG))


def feasible(m):
    """m: a metrics dict (J_nd, dh [m], dv [m/s], dg [deg], prop [kg]) or None (crash)."""
    if m is None:
        return False
    th, tv, tg = tolerances()
    return abs(m['dh']) < th and abs(m['dv']) < tv and abs(m['dg']) < tg


def handoff_on():
    return bool(getattr(sim_params, "SWARM_STALL_HANDOFF", False))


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
    handoff     : stop the swarm at a stall (raise StopSwarm at a generation boundary).
    """

    def __init__(self, n_particles, handoff=False):
        self.n = int(n_particles)
        self.handoff = bool(handoff)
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
        """Call once per fitness evaluation, AFTER the value is final and outside any
        try that would turn StopSwarm into a crash penalty."""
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
        if self.handoff and self.stalled():
            self.stopped_at = gen
            raise StopSwarm(f"swarm stalled at generation {gen}")

    def stalled(self):
        """Champion feasible over the last `window` generations, its propellant up by
        less than tol_kg over them."""
        if len(self.rows) <= self.window:
            return False
        tail = self.rows[-(self.window + 1):]
        if not all(r[6] for r in tail):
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
    ACTIVE = Monitor(n_particles, handoff=handoff_on())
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


def evolve(algo, pop, mon):
    """algo.evolve(pop), ended early by a stall. Returns (pop or None, stopped).
    On a stop the population is lost; take the champion from the monitor."""
    try:
        return algo.evolve(pop), False
    except Exception as exc:          # pagmo may re-wrap the exception it was handed
        if mon is not None and mon.stopped_at is not None:
            return None, True
        if isinstance(exc, StopSwarm):
            raise RuntimeError("StopSwarm raised with no monitor stop recorded") from exc
        raise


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
    stopped = int(z['search_pso_stopped_at'])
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
    mon = Monitor(n_particles, handoff=handoff_on())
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
    lb, ub = np.asarray(lb, dtype=float), np.asarray(ub, dtype=float)
    z = (np.asarray(x, dtype=float) - lb) / (ub - lb)
    return [int(i) for i in np.flatnonzero((z < rel) | (z > 1.0 - rel))]


def pso_exit(x, metrics, lb, ub, mon=None):
    """The swarm's exit flag, from its champion's flight and the monitor's record."""
    flag = {'feasible': feasible(metrics), 'on_bound': _on_bound(x, lb, ub),
            'stalled': None, 'stopped_at': None, 'generations': None,
            'crash_frac_last': None}
    if mon is not None and mon.rows:
        flag['generations'] = int(mon.rows[-1][0])
        flag['stopped_at'] = mon.stopped_at
        flag['crash_frac_last'] = float(mon.rows[-1][7])
        flag['stalled'] = bool(mon.stalled())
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

def slsqp_polish(flight, x0, lb, ub, m0, to_local=None, to_x=None, verbose=True):
    """SLSQP from the swarm's point.

    flight(x) -> metrics dict or None, x in the solver's own decision vector.
    to_local / to_x map that vector to the polish's variables and back (the PMP polishes
    its costate direction as two angles; None = identity); lb, ub bound the polish's
    variables. m0 is the swarm point's metrics.

    Minimises J_nd (the burn-time fraction the swarms minimise) subject to
    dh [km] = dv [km/s] = dgamma [deg] = 0. Returns (x, metrics, flag); x is the
    swarm's point unless the polish is kept.
    """
    from scipy.optimize import minimize
    to_local = to_local or (lambda x: [float(v) for v in x])
    to_x = to_x or (lambda y: [float(v) for v in y])
    lb, ub = np.asarray(lb, dtype=float), np.asarray(ub, dtype=float)
    span = ub - lb
    cache, n_eval = {}, [0]
    best = {'J': np.inf, 'z': None}         # the best feasible ascent SLSQP flew

    def fly(z):
        key = tuple(np.round(np.asarray(z, dtype=float), 15))
        if key not in cache:
            n_eval[0] += 1
            m = flight(to_x(lb + span * np.clip(z, 0.0, 1.0)))
            cache[key] = m
            if feasible(m) and m['J_nd'] < best['J']:
                best.update(J=float(m['J_nd']), z=np.array(key))
        return cache[key]

    def obj(z):
        m = fly(z)
        return 1.0 if m is None else float(m['J_nd'])

    def ceq(z):
        m = fly(z)
        if m is None:
            return np.array([10.0, 10.0, 10.0])
        return np.array([m['dh'] / 1e3, m['dv'] / 1e3, m['dg']])

    t0 = time.time()
    z0 = np.clip((np.asarray(to_local(x0), dtype=float) - lb) / span, 0.0, 1.0)
    res = minimize(obj, z0, method="SLSQP", bounds=[(0.0, 1.0)] * len(z0),
                   constraints=[{'type': 'eq', 'fun': ceq}],
                   options={'maxiter': int(sim_params.SLSQP_MAX_ITER),
                            'ftol': float(sim_params.SLSQP_FTOL),
                            'eps': float(sim_params.SLSQP_EPS)})
    z1 = res.x
    m1 = fly(z1)
    # SLSQP's last iterate can be worse than a point it flew on the way, or crash: a
    # step into a crashing region gives it a zero finite-difference Jacobian and it
    # stops on mode 6 ("singular matrix"). The first Chapter 5 A_linear_tangent polish
    # ended on a crash beside a feasible 20 480 kg point it had flown (2026-12-05).
    # When the last iterate is not feasible, keep the best feasible ascent it flew; the
    # label says so. A feasible last iterate always stands: a probe at the edge of the
    # tolerances (gamma 0.01 deg off) scores better and would bias every polish.
    from_visit = best['z'] is not None and not feasible(m1)
    if from_visit:
        z1 = best['z']
        m1 = fly(z1)
    x1 = to_x(lb + span * np.clip(z1, 0.0, 1.0))
    ok_mode = int(res.status) == 0 and not from_visit
    ok_feas = feasible(m1)
    # Not worse than the swarm: by burn time when the swarm point was feasible; any
    # feasible point beats an infeasible swarm point.
    ok_better = ok_feas and (not feasible(m0) or m1['J_nd'] <= m0['J_nd'] + 1e-12)
    bound = _on_bound(z1, np.zeros(len(z0)), np.ones(len(z0)), rel=1e-6)
    # The point is kept whenever it is feasible and not worse, whatever SLSQP's exit
    # mode (2026-12-05): mode 8 ("positive directional derivative") is what an optimum
    # on a bound often returns, and the first Chapter 5 batch rejected feasible points
    # 469 kg (A_gravity_turn) and 1 905 kg (A_cpr) better than the swarm's on it.
    # Such a point is IMPROVED, not CONVERGED: the mode stays in the label.
    on_b = "_ON_BOUND" + str(bound) if bound else ""
    if ok_better and ok_mode:
        label = "CONVERGED" + on_b
    elif ok_better and from_visit:
        label = (f"BEST_VISITED{on_b} (mode {int(res.status)}: {res.message}; "
                 "its last iterate " + ("crashed" if fly(res.x) is None else
                                        "was infeasible") + ")")
    elif ok_better:
        label = f"IMPROVED{on_b} (mode {int(res.status)}: {res.message})"
    else:
        why = (f"mode {int(res.status)}: {res.message}" if not ok_mode
               else "infeasible" if not ok_feas else "worse than the swarm")
        label = "FAILED (" + why + ")"
    kept = ok_better
    flag = {'label': label, 'kept': kept, 'mode': int(res.status), 'from_visit': from_visit,
            'message': str(res.message), 'n_evaluations': n_eval[0],
            'wall_clock_s': time.time() - t0, 'on_bound': bound,
            'x_swarm': [float(v) for v in x0], 'x_polished': [float(v) for v in x1],
            'prop_swarm': (m0 or {}).get('prop', np.nan),
            'prop_polished': (m1 or {}).get('prop', np.nan)}
    if verbose:
        print(f"\n[SLSQP polish] {n_eval[0]} ascents, {flag['wall_clock_s']:.1f}s: "
              f"{label}; propellant {flag['prop_swarm']:.1f} -> {flag['prop_polished']:.1f} kg "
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
    x = list(x_swarm)
    if polish_method() == "slsqp":
        x, LAST['polish'] = polish_rounds(flight, x_swarm, lb, ub, m_swarm, to_local=to_local,
                                          to_x=to_x, verbose=verbose)
    return x


def polish_rounds(flight, x_swarm, lb, ub, m_swarm, to_local=None, to_x=None, verbose=True):
    """SLSQP, restarted from its own kept point while a round gains at least SLSQP_ROUND_KG
    of propellant, at most SLSQP_ROUNDS rounds (1 = a single polish). Each restart
    rebuilds SLSQP's quasi-Newton model: on C_gravity_turn (2026-12-05) one polish
    stopped at 20 565 kg on a crash, the next converged at 20 598.9 kg.
    Returns (x, flag): the flag of the last kept round, with the swarm's point and
    propellant, the evaluations and wall clock of all rounds, and their labels."""
    n_max = max(1, int(getattr(sim_params, "SLSQP_ROUNDS", 1)))
    tol = float(getattr(sim_params, "SLSQP_ROUND_KG", 1.0))
    x, m, flag = slsqp_polish(flight, x_swarm, lb, ub, m_swarm, to_local=to_local,
                              to_x=to_x, verbose=verbose)
    rounds = [flag]
    while flag['kept'] and len(rounds) < n_max:
        x2, m2, f2 = slsqp_polish(flight, x, lb, ub, m, to_local=to_local, to_x=to_x,
                                  verbose=verbose)
        rounds.append(f2)
        if not f2['kept']:
            break
        gain = m2['prop'] - m['prop']
        x, m, flag = x2, m2, f2
        if gain < tol:
            break
    if len(rounds) == 1:
        return x, {**flag, 'rounds': 1, 'round_labels': [flag['label']]}
    out = {**flag,
           'label': f"{flag['label']} [round {rounds.index(flag) + 1} of {len(rounds)}]",
           'rounds': len(rounds), 'round_labels': [r['label'] for r in rounds],
           'n_evaluations': sum(int(r['n_evaluations']) for r in rounds),
           'wall_clock_s': sum(float(r['wall_clock_s']) for r in rounds),
           'x_swarm': rounds[0]['x_swarm'], 'prop_swarm': rounds[0]['prop_swarm']}
    if verbose:
        print(f"[SLSQP polish] {len(rounds)} rounds: propellant {out['prop_swarm']:.1f} -> "
              f"{out['prop_polished']:.1f} kg", flush=True)
    return x, out


def active():
    """True when the run asks for anything beyond the plain swarm."""
    return handoff_on() or polish_method() != "none"


def archive_extra():
    """Flat fields for the archive; 'search_' ones also reach the results CSV."""
    if LAST is None:
        return {}
    p, q = LAST['pso'], LAST['polish']
    out = {'search_pso_exit': p['label'],
           'search_repolished_from': REPLAYED_FROM or '',
           'search_pso_generations': -1 if p['generations'] is None else p['generations'],
           'search_pso_stopped_at': -1 if p['stopped_at'] is None else p['stopped_at']}
    n = LAST['n_swarm_evaluations']
    for k, v in (LAST['history'] or {}).items():
        out['hybrid_hist_' + k] = v
    if q is not None:
        out.update({'search_local_method': 'slsqp', 'search_local_exit': q['label'],
                    'search_local_rounds': int(q.get('rounds', 1)),
                    'search_local_n_evaluations': int(q['n_evaluations']),
                    'search_local_prop_swarm': float(q['prop_swarm']),
                    'search_local_prop_polished': float(q['prop_polished']),
                    'hybrid_x_swarm': q['x_swarm'], 'hybrid_x_polished': q['x_polished']})
    if active() and n is not None:
        out['n_evaluations'] = n + (0 if q is None else int(q['n_evaluations']))
    return out
