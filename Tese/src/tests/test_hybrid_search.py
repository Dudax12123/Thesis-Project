"""Swarm monitor, stall hand-off, exit flags and SLSQP polish (Simulation/hybrid_search.py)."""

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
        assert sp.SWARM_STALL_HANDOFF is False
        assert sp.SWARM_LOCAL_POLISH == "none"
        assert not hy.active()


class TestMonitor:
    def test_feasibility_tolerances(self):
        assert hy.feasible(_m(100.0, dh=0.9, dv=0.009, dg=9e-4))
        assert not hy.feasible(_m(100.0, dh=1.1))
        assert not hy.feasible(None)

    def test_one_row_per_generation_and_stall(self, cfg):
        cfg(SWARM_STALL_WINDOW=3, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(2, handoff=False)
        for gen, prop in enumerate([100.0, 200.0, 200.5, 200.6, 200.7]):
            mon.record([gen], 1.0 - gen * 1e-3, _m(prop))
            mon.record([gen], 5.0, None)                 # a crash, not the champion
        h = mon.history()
        assert list(h['gen']) == [0, 1, 2, 3, 4]
        assert np.allclose(h['crash_frac'], 0.5)
        assert mon.stalled()                              # 200.0 -> 200.7 over 3 generations

    def test_infeasible_window_never_stalls(self, cfg):
        cfg(SWARM_STALL_WINDOW=2, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(1, handoff=True)
        for gen in range(6):
            mon.record([gen], 1.0, _m(100.0, dh=50.0))    # flat but missing the orbit
        assert not mon.stalled() and mon.stopped_at is None

    def test_handoff_raises_at_the_stall(self, cfg):
        cfg(SWARM_STALL_WINDOW=2, SWARM_STALL_KG=1.0)
        mon = hy.Monitor(1, handoff=True)
        mon.record([0], 1.0, _m(100.0))
        mon.record([1], 0.9, _m(100.2))
        with pytest.raises(hy.StopSwarm):
            mon.record([2], 0.8, _m(100.4))
        assert mon.stopped_at == 2 and mon.best_x == [2.0]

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
        cfg(SLSQP_MAX_ITER=100, SLSQP_FTOL=1e-12, SLSQP_EPS=1e-7)
        flight = self._toy()
        x0 = [0.25, 1.0, 0.5, 0.5]
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, flight(x0),
                                     verbose=False)
        assert flag['label'] == "CONVERGED" and flag['kept']
        assert np.allclose(x, [0.5, 0.5, 0.3, 0.7], atol=1e-4)

    def test_polish_worse_than_swarm_keeps_the_swarm(self, cfg):
        cfg(SLSQP_MAX_ITER=100, SLSQP_FTOL=1e-12, SLSQP_EPS=1e-7)
        flight = self._toy()
        x0 = [0.5, 0.5, 0.3, 0.7]
        m_swarm = {**flight(x0), 'J_nd': 1.0}             # a swarm point that scores better
        x, m, flag = hy.slsqp_polish(flight, x0, [0.0] * 4, [2.0] * 4, m_swarm, verbose=False)
        assert flag['label'] == "FAILED (worse than the swarm)" and not flag['kept']
        assert x == x0 and m is m_swarm

    def test_feasible_better_point_is_kept_whatever_the_mode(self, cfg, monkeypatch):
        # SLSQP stops with mode 8 at the optimum: the point is kept, as IMPROVED.
        import scipy.optimize as so
        from types import SimpleNamespace
        cfg(SLSQP_MAX_ITER=100, SLSQP_FTOL=1e-12, SLSQP_EPS=1e-7)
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
        cfg(SLSQP_MAX_ITER=100, SLSQP_FTOL=1e-12, SLSQP_EPS=1e-7)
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

    def test_handoff_needs_the_plain_swarm(self, ch5):
        ch5("A_gravity_turn", 4, 2, SWARM_STALL_HANDOFF=True, PENALTY_SCHEDULE_STAGES=2)
        from Simulation.pso_coast_solver import run_pso_coast_optimization
        with pytest.raises(ValueError, match="SWARM_STALL_HANDOFF"):
            run_pso_coast_optimization(verbose=False)


def test_replay_round_trip(tmp_path, monkeypatch):
    # --repolish: an archived swarm comes back as the Monitor that flew it.
    monkeypatch.setattr(sp, "SWARM_STALL_HANDOFF", True)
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


def test_polish_rounds_restart_while_they_gain(monkeypatch):
    # Rounds gain 100, 10, 0.5 kg: the third gains under SLSQP_ROUND_KG and ends it.
    gains = iter([100.0, 10.0, 0.5, 50.0])
    calls = []

    def fake(flight, x0, lb, ub, m0, **k):
        calls.append(x0)
        m = {'prop': m0['prop'] + next(gains)}
        return [x0[0] + 1], m, {'label': "CONVERGED", 'kept': True, 'n_evaluations': 10,
                                'wall_clock_s': 1.0, 'x_swarm': x0, 'x_polished': [x0[0] + 1],
                                'prop_swarm': m0['prop'], 'prop_polished': m['prop']}
    monkeypatch.setattr(hy, "slsqp_polish", fake)
    monkeypatch.setattr(sp, "SLSQP_ROUNDS", 10)
    monkeypatch.setattr(sp, "SLSQP_ROUND_KG", 1.0)
    x, f = hy.polish_rounds(None, [0], None, None, {'prop': 1000.0}, verbose=False)
    assert len(calls) == 3 and x == [3] and f['rounds'] == 3
    assert f['prop_swarm'] == 1000.0 and f['prop_polished'] == 1110.5
    assert f['n_evaluations'] == 30 and f['x_swarm'] == [0]
    assert f['label'] == "CONVERGED [round 3 of 3]"
    monkeypatch.setattr(sp, "SLSQP_ROUNDS", 1)
    gains = iter([5.0])
    x, f = hy.polish_rounds(None, [0], None, None, {'prop': 1000.0}, verbose=False)
    assert f['rounds'] == 1 and f['label'] == "CONVERGED"
