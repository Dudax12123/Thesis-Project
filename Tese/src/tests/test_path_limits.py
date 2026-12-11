"""Path limits of the indirect_pmp search (QALPHA_LIMIT_KPA_DEG, ALTITUDE_FLOOR_KM;
Chapter 5 Cases D4 and D5, 2026-12-11), and the D4-D6 cases. Quick: one flight each."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_results_matrix as rrm
from Auxiliary import atmosphere as atm, constants as c
from Input_File import simulation_parameters as sp
import Simulation.hybrid_search as hy
import Simulation.indirect_pso_solver as ips
import Simulation.rocket_ascent as ra
import Simulation.stage1_law as s1

CASES = {cs["name"]: cs for cs in rrm.build_chapter5()}
# Two flights from the 2026-12-11 smoke of batch 2 (C_bilinear_tangent and D2_no_atmosphere),
# rounded, so they miss the orbit: a no-kick bilinear first stage at 1 477 kPa deg, and a
# vacuum ascent whose coast bottoms out 3.5 m above 10 km.
X_BTS = [1e-06, -3.2e-05, 1.0, 260.262447, 85.589439, 100.0, np.pi / 2,
         1.026018, 0.927411, 0.1]
X_VAC = [-6e-06, -0.005176, 0.999987, 3000.0, 76.396025, 99.49537, 1.45]


@pytest.fixture
def ch5(monkeypatch):
    def apply(case, **kw):
        monkeypatch.undo()
        over = {**rrm.BASELINE_CH5, **CASES[case]["overrides"], "EVENTS_PRINT": False,
                "INTERRUPTS_PRINT": False, **kw}
        for k, v in over.items():
            assert hasattr(sp, k), k
            monkeypatch.setattr(sp, k, v)
        ra.set_pseudo_forces_for_run(False)
    return apply


class TestPieces:
    def test_off_by_default(self):
        assert sp.QALPHA_LIMIT_KPA_DEG is None and sp.ALTITUDE_FLOOR_KM is None
        assert ips.path_limits() == {}

    @pytest.mark.parametrize("law,c1", [("linear_tangent", [1.4, 0.2]),
                                        ("bilinear_tangent", [1.5, 0.3, 0.95]),
                                        ("cpr", [1.4, 0.004])])
    def test_pitch_on_grid_is_pitch_command(self, ch5, law, c1):
        ch5("C_" + law)
        t = np.linspace(0.0, 200.0, 401)
        th = s1.pitch_on_grid(law, 1.5, c1, t)
        ref = s1.pitch_command(law, 1.5, c1, s1.planned_meco_time()
                               if "tangent" in law else None)
        assert np.allclose(th, [ref(x) for x in t], atol=1e-12)

    def test_hermite_min_is_exact_on_a_cubic(self):
        f = lambda t: (t - 0.3) ** 2 * (t + 2.0) + 5.0
        df = lambda t: 2 * (t - 0.3) * (t + 2.0) + (t - 0.3) ** 2
        lo = ips._hermite_min(0.0, 1.0, f(0.0), f(1.0), df(0.0), df(1.0))
        assert lo == pytest.approx(5.0, abs=1e-12)

    def test_feasible_reads_the_inequalities(self):
        m = {'J_nd': 0.5, 'dh': 0.0, 'dv': 0.0, 'dg': 0.0, 'prop': 1.0}
        assert hy.feasible(m)
        assert hy.feasible({**m, 'ineq': [3.0, -0.5]})
        assert not hy.feasible({**m, 'ineq': [3.0, -1.5]})

    def test_gravity_turn_first_stage_refuses_the_load_limit(self, ch5):
        ch5("C_gravity_turn", QALPHA_LIMIT_KPA_DEG=168.0)
        with pytest.raises(ValueError, match="steered first stage"):
            ips.path_limits()


class TestPolish:
    def test_inequality_holds_in_slsqp(self, monkeypatch):
        """Toy: the burn fraction falls as x1 grows, the orbit needs x0 = 0.5, and x1 <= 0.3
        is a path limit. Without the limit x1 runs to its bound."""
        for k, v in dict(SLSQP_MAX_ITER=100, SLSQP_STOP_KG=1e-6, SLSQP_STOP_MISS=1e-3,
                         SLSQP_EPS=1e-7).items():
            monkeypatch.setattr(sp, k, v)

        def flight(x, limit=True):
            m = {'J_nd': 1.0 - x[1], 'dh': (x[0] - 0.5) * 1e3, 'dv': (x[2] - 0.3) * 1e3,
                 'dg': x[3] - 0.7, 'prop': 1e3 * x[1]}
            if limit:
                m['ineq'] = [(0.3 - x[1]) / 1e-4]
            return m
        x0, lb, ub = [0.4, 0.1, 0.2, 0.6], [0.0] * 4, [1.0] * 4
        x, m, flag = hy.slsqp_polish(flight, x0, lb, ub, flight(x0), verbose=False)
        assert flag['kept'] and hy.feasible(m)
        assert np.allclose(x, [0.5, 0.3, 0.3, 0.7], atol=1e-4)
        free = lambda x: flight(x, limit=False)
        x, m, flag = hy.slsqp_polish(free, x0, lb, ub, free(x0), verbose=False)
        assert x[1] == pytest.approx(1.0, abs=1e-6)

    def test_an_infeasible_point_kept_is_labelled(self):
        hy.LAST = None
        m = {'J_nd': 0.5, 'dh': 0.0, 'dv': 0.0, 'dg': 0.0, 'prop': 1.0, 'ineq': [-5.0],
             'qalpha_max': 170.0}
        assert hy.pso_exit([0.5], m, [0.0], [1.0])['label'].startswith("INFEASIBLE")


class TestFlights:
    def test_off_leaves_the_flight_and_its_score_alone(self, ch5):
        ch5("C_bilinear_tangent")
        res = ips.run_indirect_trajectory(*X_BTS)
        assert 'qalpha_max' not in res and 'h_low' not in res
        assert set(ips._objective_terms(res)) == {'J', 'alt', 'vel', 'fpa', 'transv'}
        assert 'ineq' not in ips.pmp_metrics(res)

    def test_load_limit_measures_the_flown_peak(self, ch5):
        ch5("D4_load_limit")
        assert ips.path_limits() == {'qalpha': 168.0}
        res = ips.run_indirect_trajectory(*X_BTS)
        # Stage 1 by brute force, one sample at a time with the law's own command.
        t, y = res['t_stage1'], res['y_stage1']
        theta = s1.pitch_command("bilinear_tangent", X_BTS[6], X_BTS[7:],
                                 s1.planned_meco_time())
        m = y[4]
        t_meco = t[int(np.argmax(m <= m[-1] + 1e-6))]
        brute = max(atm.dynamic_pressure(y[2][i], y[1][i] - c.R_EARTH) / 1e3
                    * abs(np.degrees(theta(t[i]) - y[3][i]))
                    for i in range(len(t)) if sp.TIME_TO_START_KICK <= t[i] <= t_meco)
        assert res['qalpha_max'] >= brute - 1e-9
        assert res['qalpha_max'] == pytest.approx(1476.5, abs=1.0)   # Stage 1 sets it
        terms = ips._objective_terms(res)
        assert terms['qalpha'] == pytest.approx(
            sp.PENALTY_W_PATH * max(0.0, res['qalpha_max'] / 168.0 - 1.0))
        g = ips.pmp_metrics(res)['ineq']
        assert g[0] == pytest.approx((168.0 - res['qalpha_max']) / (168.0 * 1e-3))

    def test_floor_reads_the_lowest_point_after_passing_it(self, ch5):
        """Batch 1's best D2 flight coasted down to 0.66 km; D5's floor sees it."""
        ch5("D5_vacuum_floor")
        assert ips.path_limits() == {'floor': 10e3}
        res = ips.run_indirect_trajectory(*X_VAC)
        assert res['h_low'] == pytest.approx(10003.5, abs=1.0)
        assert ips.pmp_metrics(res)['ineq'][0] == pytest.approx((res['h_low'] - 10e3) / 10.0)
        y1 = res['y_stage1']
        k = int(np.argmax(y1[1] >= c.R_EARTH + 10e3))
        assert res['h_low'] <= float(np.min(y1[1][k:]) - c.R_EARTH) + 1e-9
        term = ips._objective_terms(res)['floor']
        assert term == pytest.approx(sp.PENALTY_W_PATH
                                     * max(0.0, (10e3 - res['h_low']) / 10e3))


class TestCases:
    def test_d4_d5_d6(self):
        o = {n: CASES[n]["overrides"] for n in ("D4_load_limit", "D5_vacuum_floor",
                                                "D6_fairing_q", "D6_fairing_flux")}
        assert o["D4_load_limit"]["STAGE1_LAW"] == "bilinear_tangent"
        assert o["D4_load_limit"]["QALPHA_LIMIT_KPA_DEG"] == 168.0
        d2 = CASES["D2_no_atmosphere"]["overrides"]
        assert {k: v for k, v in o["D5_vacuum_floor"].items() if k != "ALTITUDE_FLOOR_KM"} == d2
        assert o["D5_vacuum_floor"]["ALTITUDE_FLOOR_KM"] == 10.0
        peg = CASES["B_peg_new"]["overrides"]
        for n, method in (("D6_fairing_q", "dynamic_pressure"),
                          ("D6_fairing_flux", "aerothermal_flux")):
            assert o[n]["FAIRING_JETTISON_MODE"] == "atmosphere_exit"
            assert o[n]["ATMOSPHERE_EXIT_METHOD"] == method
            assert all(o[n][k] == v for k, v in peg.items())
