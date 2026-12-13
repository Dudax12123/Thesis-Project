"""Path limits of the indirect_pmp search (QALPHA_LIMIT_KPA_DEG, ALTITUDE_FLOOR_KM;
Chapter 5 Cases D4 and D5, 2026-12-11), the ground as an SLSQP constraint
(SLSQP_GROUND_CONSTRAINT; D2, 2026-12-13), and the D4-D6 cases. Quick: one flight each."""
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
# D2's best flight (batch 3, seed 2, 22 639.0 kg): its coast bottoms out 9.2 m above the ground.
X_SKIM = [-1.7951540989266544e-06, -0.0012300382763975274, -0.999999243501022,
          3111.6168666643384, 75.570313395546, 99.06115985572934, 1.422771235581144]
X_DIP = X_SKIM[:6] + [X_SKIM[6] - 1e-3]          # a slightly larger kick: it hits the ground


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


class TestGroundConstraint:
    """D2's best flight skims the ground, where a crash gives SLSQP no slope."""

    def test_off_by_default_and_d2_alone(self):
        assert sp.SLSQP_GROUND_CONSTRAINT is False
        assert [n for n, cs in CASES.items()
                if cs["overrides"].get("SLSQP_GROUND_CONSTRAINT")] == ["D2_no_atmosphere"]
        assert "SLSQP_GROUND_CONSTRAINT" not in rrm.BASELINE_CH5
        y = np.array([0.0, c.R_EARTH - 1.0, 5e3, 0.0, 1e4])
        assert ips._crash_depth == 0.0 and ips._event_crash(0.0, y) == -1.0

    def test_needs_vacuum_and_slsqp(self, ch5):
        ch5("D2_no_atmosphere")
        assert ips.ground_constrained()
        ch5("D2_no_atmosphere", INCLUDE_DRAG=True)
        with pytest.raises(ValueError, match="INCLUDE_DRAG"):
            ips.ground_constrained()
        ch5("D2_no_atmosphere", SWARM_LOCAL_POLISH="none")
        with pytest.raises(ValueError, match="SWARM_LOCAL_POLISH"):
            ips.ground_constrained()

    def test_a_flight_that_dips_has_a_miss_inside_the_block_only(self, ch5):
        ch5("D2_no_atmosphere")
        assert hy.feasible(ips.pmp_flight_metrics(X_SKIM))
        assert ips.pmp_flight_metrics(X_DIP) is None
        with ips.ground_constraint():
            assert ips.path_limits() == {'floor': sp.FEAS_FLOOR_M}
            skim, dip = ips.pmp_flight_metrics(X_SKIM), ips.pmp_flight_metrics(X_DIP)
        assert hy.feasible(skim) and skim['h_low'] == pytest.approx(9.2, abs=0.5)
        assert dip['h_low'] < -100.0 and dip['ineq'][0] < -1.0 and not hy.feasible(dip)
        assert ips.path_limits() == {} and ips.pmp_flight_metrics(X_DIP) is None

    def test_restored_after_an_error_and_keeps_a_floor_of_its_own(self, ch5):
        ch5("D5_vacuum_floor")
        with pytest.raises(RuntimeError):
            with ips.ground_constraint():
                assert ips.path_limits() == {'floor': 10e3}
                raise RuntimeError
        assert ips._crash_depth == 0.0

    @pytest.mark.parametrize("on", [True, False])
    def test_the_swarm_keeps_the_crash_at_the_ground(self, ch5, monkeypatch, on):
        """run_pso_optimization: only the polish sees the constraint, and a polished point
        that crashes with the ground at 0 m gives the swarm's point back."""
        ch5("D2_no_atmosphere", SLSQP_GROUND_CONSTRAINT=on)
        seen = {}

        def swarm(*args):
            seen['swarm'] = ips._crash_depth
            return list(X_SKIM), 1.0

        def finish(x, *args, **kwargs):
            seen['polish'] = ips._crash_depth
            hy.LAST = {'polish': {'kept': True, 'label': 'CONVERGED'}, 'path': {'h_low': -1.0}}
            return list(X_DIP)
        monkeypatch.setattr(ips, "_run_pso_swarm", swarm)
        monkeypatch.setattr(hy, "finish", finish)
        x, _ = ips.run_pso_optimization(verbose=False)
        assert seen == {'swarm': 0.0, 'polish': ips._GROUND_DEPTH if on else 0.0}
        assert x == (X_SKIM if on else X_DIP)
        if on:
            assert hy.LAST['polish']['label'].startswith("NOT_KEPT") and hy.LAST['path'] == {}
        hy.LAST = None

    def test_slsqp_leaves_a_grazing_start(self, ch5):
        """From 22 614.0 kg (D5's flight, 10 km up), SLSQP reaches the ground and gains 25 kg;
        without the constraint it stalls 37 m off the orbit and gains nothing (2026-12-13)."""
        ch5("D2_no_atmosphere")
        x0 = [-1.84005396e-06, -1.23546661e-03, -9.99999237e-01, 3.07251990e+03,
              7.55972553e+01, 9.90970967e+01, 1.42369895e+00]
        with ips.ground_constraint():
            m0 = ips.pmp_flight_metrics(x0)
            lb, ub = ips.polish_bounds()
            x, m, _flag = hy.slsqp_polish(ips.pmp_flight_metrics, x0, lb, ub, m0, verbose=False,
                                          to_local=ips.costates_to_angles,
                                          to_x=ips.angles_to_costates)
        assert m0['prop'] < 22620.0 and m['prop'] > 22635.0
        assert hy.feasible(ips.pmp_flight_metrics(x))


class TestCases:
    def test_d4_d5_d6(self):
        o = {n: CASES[n]["overrides"] for n in ("D4_load_limit", "D5_vacuum_floor",
                                                "D6_fairing_q", "D6_fairing_flux")}
        assert o["D4_load_limit"]["STAGE1_LAW"] == "bilinear_tangent"
        assert o["D4_load_limit"]["QALPHA_LIMIT_KPA_DEG"] == 168.0
        # D5 is D2 with a floor; D2's ground constraint is the same limit at 0 m. Their kicks
        # end at different upper bounds (batch 3's and batch 2's).
        d2, d5 = CASES["D2_no_atmosphere"]["overrides"], o["D5_vacuum_floor"]
        own = {"ALTITUDE_FLOOR_KM", "SLSQP_GROUND_CONSTRAINT", "PSO_UB"}
        assert d5["PSO_UB"][:6] == d2["PSO_UB"][:6]
        assert {k: v for k, v in d5.items() if k not in own} == {k: v for k, v in d2.items()
                                                                 if k not in own}
        assert o["D5_vacuum_floor"]["ALTITUDE_FLOOR_KM"] == 10.0
        peg = CASES["B_peg_new"]["overrides"]
        for n, method in (("D6_fairing_q", "dynamic_pressure"),
                          ("D6_fairing_flux", "aerothermal_flux")):
            assert o[n]["FAIRING_JETTISON_MODE"] == "atmosphere_exit"
            assert o[n]["ATMOSPHERE_EXIT_METHOD"] == method
            assert all(o[n][k] == v for k, v in peg.items())
