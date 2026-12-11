"""Swarm monitor, exit flags and the SLSQP polish (Simulation/hybrid_search.py)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_results_matrix as rrm
from Input_File import simulation_parameters as sp
import Simulation.hybrid_search as hy
import Simulation.indirect_pso_solver as ips
import Simulation.rocket_ascent as ra

pg = pytest.importorskip("pygmo")
CASES = {c["name"]: c for c in rrm.build_chapter5()}


def _m(prop, dh=0.0, dv=0.0, dg=0.0):
    return {'J_nd': 1.0 - prop / 1e5, 'dh': dh, 'dv': dv, 'dg': dg, 'prop': prop}


@pytest.fixture
def cfg(monkeypatch):
    def apply(**kw):
        for k, v in kw.items():
            assert hasattr(sp, k), k
            monkeypatch.setattr(sp, k, v)
    return apply


@pytest.fixture
def ch5(monkeypatch):
    def apply(case, n, g, **kw):
        over = {**rrm.BASELINE_CH5, **CASES[case]["overrides"], "EVENTS_PRINT": False,
                "INTERRUPTS_PRINT": False, "COAST_REFINE": False, "DIRECT_REFINE": False,
                "PSO_COAST_N_PARTICLES": n, "PSO_COAST_MAX_GENERATIONS": g,
                "PSO_DIRECT_N_PARTICLES": n, "PSO_DIRECT_MAX_GENERATIONS": g, **kw}
        for k, v in over.items():
            assert hasattr(sp, k), k
            monkeypatch.setattr(sp, k, v)
        ra.set_pseudo_forces_for_run(False)
    return apply


class TestDefaults:
    def test_off_by_default(self):
        assert sp.SWARM_LOCAL_POLISH == "none"
        assert not hy.active()

    def test_removed_settings_stay_removed(self):
        # One swarm to its last generation, one SLSQP run (user, 2026-12-06): the stall
        # hand-off, the restart rounds and the 1e-12 ftol are gone, and an override that
        # names one is refused by the harness instead of silently doing nothing.
        for name in ("SWARM_STALL_HANDOFF", "SLSQP_ROUNDS", "SLSQP_ROUND_KG", "SLSQP_FTOL"):
            assert not hasattr(sp, name), name
            assert name not in rrm.BASELINE_CH5, name
        for name in ("StopSwarm", "evolve", "handoff_on", "polish_rounds"):
            assert not hasattr(hy, name), name

    def test_chapter5_baseline(self):
        b = rrm.BASELINE_CH5
        assert b["SWARM_LOCAL_POLISH"] == "slsqp"
        assert (b["SLSQP_STOP_KG"], b["SLSQP_STOP_MISS"], b["SLSQP_STALL_ITER"]) == (0.01, 0.1, 10)
        assert b["COAST_REFINE"] is False and b["DIRECT_REFINE"] is False


class TestMonitor:
    def test_feasibility_tolerances(self):
        assert hy.feasible(_m(100.0, dh=0.9, dv=0.009, dg=9e-4))
        assert not hy.feasible(_m(100.0, dh=1.1))
        assert not hy.feasible(None)

    def test_one_row_per_generation_and_stall(self, cfg):
        cfg(SWARM_STALL_WINDOW=3, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(2)
        for gen, prop in enumerate([100.0, 200.0, 200.5, 200.6, 200.7]):
            mon.record([gen], 1.0 - gen * 1e-3, _m(prop))
            mon.record([gen], 5.0, None)                 # a crash, not the champion
        h = mon.history()
        assert list(h['gen']) == [0, 1, 2, 3, 4]
        assert np.allclose(h['crash_frac'], 0.5)
        assert mon.stalled()                              # 200.0 -> 200.7 over 3 generations

    def test_infeasible_window_never_stalls(self, cfg):
        cfg(SWARM_STALL_WINDOW=2, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(1)
        for gen in range(6):
            mon.record([gen], 1.0, _m(100.0, dh=50.0))    # flat but missing the orbit
        assert mon.stalled() is None and mon.stopped_at is None
        flag = hy.pso_exit([0.5], _m(100.0, dh=50.0), [0.0], [1.0], mon)
        assert flag['stalled'] is None and flag['label'] == "INFEASIBLE", flag['label']

    def test_a_stall_stops_nothing(self, cfg):
        # The stall is a label: the monitor records every generation past it.
        cfg(SWARM_STALL_WINDOW=2, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(1)
        for gen in range(8):
            mon.record([gen], 1.0 - gen * 1e-3, _m(100.0 + 0.1 * gen))
        assert mon.stalled() and mon.stopped_at is None and len(mon.rows) == 8

    def test_record_is_a_noop_without_a_monitor(self):
        assert hy.ACTIVE is None
        hy.record([0.0], 1.0, lambda r: 1 / 0, {'crashed': False})


class TestExitFlags:
    def test_pso_label(self):
        f = hy.pso_exit([0.0, 0.5], _m(1.0), [0.0, 0.0], [1.0, 1.0])
        assert f['label'] == "FEASIBLE,ON_BOUND[0]"
        assert hy.pso_exit([0.5], None, [0.0], [1.0])['label'] == "INFEASIBLE"

    def _toy(self):
        # Burn fraction J = x0 + x1 + x2 + x3; the orbit is reached when x0 * x1 = 0.25,
        # x2 = 0.3 and x3 = 0.7: optimum (0.5, 0.5, 0.3, 0.7).
        def flight(x):
            return {'J_nd': sum(x), 'dh': (x[0] * x[1] - 0.25) * 1e3, 'dv': (x[2] - 0.3) * 1e3,
                    'dg': x[3] - 0.7, 'prop': 1e3 * (4 - sum(x))}
        return flight

    def test_polish_converges_and_is_kept(self, cfg):
        cfg(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7)
        flight = self._toy()
        x0 = [0.25, 1.0, 0.5, 0.5]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert flag['label'] == "CONVERGED" and flag['kept'] and flag['mode'] == 0
        assert np.allclose(x, [0.5, 0.5, 0.3, 0.7], atol=1e-4)
        # A pinned variable (lb == ub: a steered first stage's gamma_p) stays put and is
        # never reported on its bound.
        def flight5(x):
            assert x[4] == 0.9
            return flight(x[:4])
        x, m, flag = hy.slsqp_polish(flight5, x0 + [0.9], [0.0] * 4 + [0.9],
                                     [2.0] * 4 + [0.9], flight5(x0 + [0.9]), verbose=False)
        assert flag['label'] == "CONVERGED" and flag['kept']
        assert np.allclose(x[:4], [0.5, 0.5, 0.3, 0.7], atol=1e-4) and x[4] == 0.9
        assert hy._on_bound([1.0, 0.9], [0.0, 0.9], [2.0, 0.9]) == []
        h = flag['history']             # the accepted iterates, the swarm point first
        assert h['iter'][0] == 0 and h['prop'][0] == pytest.approx(flight(x0)['prop'])
        assert h['iter'][-1] <= flag['iterations'] and np.all(np.diff(h['iter']) > 0)
        assert h['miss'][-1] < 1e-3

    def test_stop_rule_is_in_kilograms_and_tolerances(self, cfg):
        cfg(SLSQP_STOP_KG=0.01, SLSQP_STOP_MISS=0.1)
        ftol, scale = hy.stop_rule()
        assert ftol * hy.KG_PER_J == pytest.approx(0.01)
        # SLSQP's constraint test, sum |c| < ftol, is the summed miss in tolerance units
        # below SLSQP_STOP_MISS.
        tol = np.array(hy.tolerances())
        for miss, inside in (([0.05, 0.0002, 1e-5], True),        # 0.08 [m, m/s, deg]
                             ([0.05, 0.0006, 1e-5], False)):      # 0.12
            c = np.abs(np.array(miss)) / tol * scale
            assert bool(np.sum(c) < ftol) == inside
        cfg(SLSQP_STOP_KG=0.0)
        with pytest.raises(ValueError):
            hy.stop_rule()

    def test_a_crash_never_beats_a_flown_point(self, cfg):
        # The line search's L1 merit must never prefer a crash: its burn fraction is the
        # worst and each of its misses exceeds any flight's (10 000 km, 10 km/s, 180 deg).
        assert hy.CRASH_J >= 1.0
        assert hy.CRASH_MISS[0] > 6.5e6 and hy.CRASH_MISS[1] > 8e3 and hy.CRASH_MISS[2] > 90

    def test_finite_differences_step_around_a_crash(self, cfg):
        # The forward probe of x0 crashes at the optimum's edge; the backward one is used
        # and SLSQP still converges.
        cfg(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7)
        toy = self._toy()
        crashed = []

        def flight(x):
            if x[3] > 0.7 + 1e-9 and x[3] < 0.7 + 5e-7:
                crashed.append(x)
                return None
            return toy(x)
        x0 = [0.25, 1.0, 0.5, 0.5]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert flag['label'] == "CONVERGED"
        assert np.allclose(x, [0.5, 0.5, 0.3, 0.7], atol=1e-4)

    def test_no_progress_stalls_instead_of_running_to_the_cap(self, cfg):
        # The orbit lies outside the box (dv needs x2 = 3 with x2 <= 2): SLSQP cannot
        # converge, and stops when the accepted iterate has stopped moving.
        cfg(SLSQP_MAX_ITER=500, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7,
            SLSQP_STALL_ITER=5)
        toy = self._toy()
        flight = lambda x: {**toy(x), 'dv': (x[2] - 3.0) * 1e3}
        x0 = [0.5, 0.5, 1.9, 0.7]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert not flag['kept'] and flag['iterations'] < 500
        assert flag['mode'] != 9, flag['label']

    def test_stall_ends_the_run_from_the_callback(self, cfg, monkeypatch):
        # Ten accepted iterates that each move the propellant by 1e-4 kg and the miss by
        # far less than 0.1 tolerance: the callback raises StopIteration (scipy's status
        # 99) and the result is the last accepted iterate, not the trial point.
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_STOP_KG=0.01, SLSQP_STOP_MISS=0.1, SLSQP_STALL_ITER=10, SLSQP_EPS=1e-7)
        flight = lambda x: {'J_nd': 0.5 - x[0] * 1e-9, 'dh': 50.0, 'dv': 0.0, 'dg': 0.0,
                            'prop': 1e4 + x[0] * 1e-4 * 1e4}

        def fake(fun, z0, jac=None, callback=None, constraints=None, **k):
            z = np.array(z0, dtype=float)
            for i in range(40):
                jac(z)
                constraints[0]['jac'](z)
                try:
                    callback(intermediate_result=SimpleNamespace(x=z + 0.3))
                except StopIteration:
                    return SimpleNamespace(x=z + 0.3, status=99, message="stopped")
                z = z + 1e-4
            return SimpleNamespace(x=z, status=9, message="Iteration limit reached")
        monkeypatch.setattr(so, "minimize", fake)
        x, m, flag = hy.slsqp_polish(flight, [0.0], [0.0], [1.0], flight([0.0]),
                                     verbose=False)
        assert flag['stalled'] and flag['mode'] == 99
        assert flag['label'].startswith("FAILED (stalled: 10 iterations")
        assert flag['iterations'] == 10
        assert flag['x_polished'][0] == pytest.approx(1e-3)

    def test_a_steadily_falling_miss_is_not_a_stall(self, cfg, monkeypatch):
        # The miss falls 13 % an iteration from 0.9 tolerance (A_bilinear_tangent's
        # polish, 2026-12-06): under 0.1 in each step from the third on, but 0.6 over the
        # first ten and 0.15 over the last ten. The old per-iteration test stopped it at
        # iteration 12; judged over the window it runs on to SLSQP's own test.
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_STOP_KG=0.01, SLSQP_STOP_MISS=0.1, SLSQP_STALL_ITER=10, SLSQP_EPS=1e-7)
        flight = lambda x: {'J_nd': 0.5 - x[0] * 1e-9, 'dv': 0.0, 'dg': 0.0,
                            'dh': 0.9 * 0.87 ** round(x[0] / 1e-4),
                            'prop': 1e4 + x[0] * 1e-4 * 1e4}

        def fake(fun, z0, jac=None, callback=None, constraints=None, **k):
            z = np.array(z0, dtype=float)
            for i in range(20):
                jac(z)
                constraints[0]['jac'](z)
                try:
                    callback(intermediate_result=SimpleNamespace(x=z + 1e-4))
                except StopIteration:
                    return SimpleNamespace(x=z + 1e-4, status=99, message="stopped")
                z = z + 1e-4
            return SimpleNamespace(x=z, status=0, message="Optimization terminated successfully")
        monkeypatch.setattr(so, "minimize", fake)
        x, m, flag = hy.slsqp_polish(flight, [0.0], [0.0], [1.0], flight([0.0]),
                                     verbose=False)
        assert not flag['stalled'] and flag['label'] == "CONVERGED", flag['label']
        assert flag['history']['miss'][-1] == pytest.approx(0.9 * 0.87 ** 20)

    def test_central_differences(self, cfg, monkeypatch):
        # dh = 1e3 x^2 m on x in [0, 2], so dh = 4e3 z^2 and d(dh)/dz = 8e3 z. A central
        # difference is exact for a quadratic (2000 at z = 0.25; a forward one of the same
        # step gives 2004). At the upper bound it is one-sided, backward (7996, not 8000).
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_EPS=1e-3)
        flight = lambda x: {'J_nd': 0.5, 'dh': 1e3 * x[0] ** 2, 'dv': 0.0, 'dg': 0.0,
                            'prop': 1e4}
        got = {}

        def fake(fun, z0, constraints=None, **k):
            for z in (0.25, 1.0):
                got[z] = constraints[0]['jac'](np.array([z]))[0, 0]
            return SimpleNamespace(x=np.array([0.25]), status=0, message="ok")
        monkeypatch.setattr(so, "minimize", fake)
        x, m, flag = hy.slsqp_polish(flight, [0.5], [0.0], [2.0], flight([0.5]),
                                     verbose=False)
        ftol, scale = hy.stop_rule()
        per_metre = scale / hy.tolerances()[0]
        assert got[0.25] / per_metre == pytest.approx(2000.0, rel=1e-9)
        assert got[1.0] / per_metre == pytest.approx(7996.0, rel=1e-9)
        # z = 0.25 and its two probes, z = 1 and its one: 5 ascents.
        assert flag['n_evaluations'] == 5

    def test_polish_worse_than_swarm_keeps_the_swarm(self, cfg):
        cfg(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7)
        flight = self._toy()
        x0 = [0.5, 0.5, 0.3, 0.7]
        m_swarm = {**flight(x0), 'J_nd': 1.0}             # a swarm point that scores better
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, m_swarm, verbose=False)
        assert flag['label'].startswith("NOT_KEPT (mode 0") and not flag['kept']
        assert x == x0 and m is m_swarm

    def test_feasible_better_point_is_kept_whatever_the_mode(self, cfg, monkeypatch):
        # SLSQP stops with mode 8 at the optimum: the point is kept, as IMPROVED.
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7)
        flight = self._toy()
        opt = np.array([0.5, 0.5, 0.3, 0.7]) / 2.0          # scaled to [0, 1] on [0, 2]
        monkeypatch.setattr(so, "minimize", lambda *a, **k: SimpleNamespace(
            x=opt, status=8, message="Positive directional derivative for linesearch"))
        x0 = [0.25, 1.0, 0.5, 0.5]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert flag['kept'] and flag['label'].startswith("IMPROVED (mode 8")
        assert np.allclose(x, [0.5, 0.5, 0.3, 0.7])

    def test_best_feasible_visited_is_kept_when_the_last_iterate_crashes(self, cfg,
                                                                         monkeypatch):
        # SLSQP flies the optimum, then steps into a crash and stops on mode 6.
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3, SLSQP_EPS=1e-7)
        toy = self._toy()
        flight = lambda x: None if x[0] > 1.5 else toy(x)
        opt = np.array([0.5, 0.5, 0.3, 0.7]) / 2.0
        crash = np.array([0.9, 0.5, 0.3, 0.7])

        def fake(fun, z0, **k):
            fun(opt)
            return SimpleNamespace(x=crash, status=6,
                                   message="Singular matrix C in LSQ subproblem")
        monkeypatch.setattr(so, "minimize", fake)
        x0 = [0.25, 1.0, 0.5, 0.5]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert flag['kept'] and flag['from_visit']
        assert flag['label'].startswith("BEST_VISITED (mode 6") and "crashed" in flag['label']
        assert np.allclose(x, [0.5, 0.5, 0.3, 0.7])


class TestCostateAngles:
    def test_round_trip_keeps_the_direction(self):
        x = [3e-7, -2e-4, 0.8, 1500.0, 40.0, 60.0, 1.55]
        y = ips.angles_to_costates(ips.costates_to_angles(x))
        lam = np.array(x[:3]) / np.linalg.norm(x[:3])
        assert np.allclose(y[:3], lam, rtol=1e-12, atol=1e-18)
        assert y[3:] == x[3:]


class TestSwarmUnchanged:
    """The monitor reads evaluations and changes none: a monitored swarm is the
    unmonitored one, to the last bit."""

    @pytest.mark.parametrize("case", ["A_gravity_turn", "B_linear_tangent"])
    def test_monitor_is_bit_identical(self, ch5, monkeypatch, case):
        ch5(case, 6, 3)
        run = (__import__("Simulation.pso_coast_solver", fromlist=["x"]).run_pso_coast_optimization
               if case.startswith("A_") else
               __import__("Simulation.direct_pso_solver", fromlist=["x"]).run_direct_optimization)
        x1, f1 = run(verbose=False)
        assert hy.LAST['history'] is not None and len(hy.LAST['history']['gen']) == 4
        monkeypatch.setattr(hy, "record", lambda *a, **k: None)
        x2, f2 = run(verbose=False)
        assert f1 == f2 and list(x1) == list(x2)

    def test_every_generation_is_flown_and_polished_once(self, ch5, monkeypatch):
        # The Chapter 5 baseline: the swarm runs all its generations, then one polish.
        ch5("A_gravity_turn", 6, 3)
        calls = []
        real = hy.slsqp_polish
        monkeypatch.setattr(hy, "slsqp_polish",
                            lambda *a, **k: calls.append(1) or real(*a, **k))
        from Simulation.pso_coast_solver import run_pso_coast_optimization
        run_pso_coast_optimization(verbose=False)
        assert len(calls) == 1
        assert list(hy.LAST['history']['gen']) == [0, 1, 2, 3]
        assert hy.LAST['n_swarm_evaluations'] == 6 * 4
        extra = hy.archive_extra()
        assert extra['search_pso_stopped_at'] == -1
        assert extra['n_evaluations'] == 24 + extra['search_local_n_evaluations']
        assert extra['hybrid_polish_hist_iter'][0] == 0
        assert extra['hybrid_polish_hist_iter'][-1] <= extra['search_local_iterations']


# Decision vectors archived by the 2026-12-05 Chapter 5 runs; any flight that ends will do.
X_FLOWN = {"A_gravity_turn": [2999.999999999998, 78.5410934293258, 99.75548587698107,
                              1.5446237880323226],
           "B_linear_tangent": [1.5467528609350163, 79.59117099349572, 0.46983856554124687,
                                -0.22439118403563418],
           "C_gravity_turn": [-5.969481023588188e-06, -0.003881297045485499,
                              -0.9999924677204374, 2701.6851780380443, 77.7718123855206,
                              99.49576386639666, 1.540097184231896]}


@pytest.mark.parametrize("case", sorted(X_FLOWN))
def test_kilograms_per_unit_burn_fraction(ch5, case):
    # stop_rule converts SLSQP_STOP_KG with KG_PER_J = M_PROP_2: the propellant left is
    # M_PROP_2 * (1 - J_nd) in all three solvers. X_FLOWN was flown with the gamma jump.
    ch5(case, 4, 1, GRAVITY_TURN_KICK="instantaneous", STAGE1_STEERED_KICK=True)
    import Simulation.pso_coast_solver as pcs
    import Simulation.direct_pso_solver as dps
    flight = {"A": pcs.coast_flight_metrics, "B": dps.direct_flight_metrics,
              "C": ips.pmp_flight_metrics}[case[0]]
    m = flight(X_FLOWN[case])
    assert m is not None and hy.feasible(m)
    assert m['prop'] == pytest.approx(hy.KG_PER_J * (1.0 - m['J_nd']), abs=1e-6)


def test_replay_round_trip(tmp_path, monkeypatch):
    # --repolish: an archived swarm comes back as the Monitor that flew it.
    mon = hy.Monitor(2)
    for f, m in [(3.0, None), (2.0, _m(1.0)), (1.5, _m(0.9)), (1.4, _m(0.8))]:
        mon.record([f, 0.5], f, m)
    rec = {'hybrid_hist_' + k: v for k, v in mon.history().items()}
    np.savez(tmp_path / "a.npz", hybrid_x_swarm=[1.4, 0.5], n_evaluations=104,
             search_local_n_evaluations=100, search_pso_stopped_at=-1, **rec)
    hy.load_replay(tmp_path / "a.npz")
    back = hy.take_replay(2)
    assert hy.REPLAY is None and hy.REPLAYED_FROM.endswith("a.npz")
    assert back.n_eval == 4 and back.best_x == [1.4, 0.5] and back.stopped_at is None
    for k, v in mon.history().items():
        assert np.array_equal(v, back.history()[k]), k
    hy.start(2); hy.stop()
    assert hy.REPLAYED_FROM is None


def test_replay_of_an_archive_without_a_stop_record(tmp_path):
    # Archives written after the hand-off was removed still carry search_pso_stopped_at
    # (-1); one without the key replays as a swarm that ran to its end.
    mon = hy.Monitor(1)
    for f in (2.0, 1.0):
        mon.record([f], f, _m(1.0))
    rec = {'hybrid_hist_' + k: v for k, v in mon.history().items()}
    np.savez(tmp_path / "b.npz", hybrid_x_swarm=[1.0], n_evaluations=12,
             search_local_n_evaluations=10, **rec)
    hy.load_replay(tmp_path / "b.npz")
    back = hy.take_replay(1)
    assert back.stopped_at is None and back.n_eval == 2
