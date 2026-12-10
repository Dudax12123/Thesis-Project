"""The Chapter 5 run set (Section 5.4) and the first-stage laws of Ascent Case C."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_results_matrix as rrm
from Input_File import simulation_parameters as sp
import Simulation.indirect_pso_solver as ips
import Simulation.rocket_ascent as ra
import Simulation.stage1_law as s1

CASES = {c["name"]: c for c in rrm.build_chapter5()}
# Inside the bounds, and every one of them flies to MECO.
C1 = {"cpr": [np.deg2rad(0.45)],
      "linear_tangent": [np.deg2rad(70.0), np.deg2rad(20.0)],
      "bilinear_tangent": [np.deg2rad(88.0), np.deg2rad(25.0), 0.98],
      "exp_shooting": [1.6, -0.01]}


@pytest.fixture
def ch5(monkeypatch):
    def apply(**kw):
        for k, v in {**rrm.BASELINE_CH5, "EVENTS_PRINT": False, "INTERRUPTS_PRINT": False,
                     **kw}.items():
            assert hasattr(sp, k), k
            monkeypatch.setattr(sp, k, v)
        ra.set_pseudo_forces_for_run(False)
    return apply


class TestSuite:
    def test_twenty_one_flights(self):
        n = lambda p: sum(k.startswith(p) for k in CASES)
        assert len(CASES) == 21
        assert (n("A_"), n("B_"), n("C_"), n("D")) == (7, 7, 5, 2)

    @pytest.mark.parametrize("name", sorted(CASES))
    def test_settings_exist(self, name):
        for key in {**rrm.BASELINE_CH5, **CASES[name]["overrides"]}:
            assert hasattr(sp, key), key

    def test_old_matrix_untouched(self):
        assert len(rrm.build_matrix()) == 22
        assert rrm.SUITE == "results_matrix"
        assert "STAGE1_LAW" not in rrm.BASELINE

    def test_only_d1_rotates(self):
        rotating = [k for k, c in CASES.items()
                    if {**rrm.BASELINE_CH5, **c["overrides"]}["ENABLE_EARTH_ROTATION"]]
        assert rotating == ["D1_rotation"]

    def test_a_and_c_share_the_coast_bound(self):
        b = rrm.BASELINE_CH5
        assert b["PSO_UB"][3] == b["PSO_COAST_UB"][0]
        assert b["PSO_LB"][3] == b["PSO_COAST_LB"][0] == 10.0      # no zero coast
        assert b["PSO_LB"][5] == b["PSO_COAST_LB"][2] == 5.0       # nor one at ignition
        assert (b["PSO_LB"][6], b["PSO_UB"][6]) == (b["PSO_COAST_LB"][3], b["PSO_COAST_UB"][3])

    def test_closed_loop_altitude_tolerance(self):
        """10 m for A's closed-loop laws only; every other flight keeps the config's 1 m."""
        loose = sorted(k for k, c in CASES.items() if "FEAS_DH_M" in c["overrides"])
        assert loose == ["A_apollo", "A_peg_new"]
        assert all(CASES[k]["overrides"]["FEAS_DH_M"] == 10.0 for k in loose)
        assert "FEAS_DH_M" not in rrm.BASELINE_CH5 and sp.FEAS_DH_M == 1.0
        assert not any(k in c["overrides"] for c in CASES.values()
                       for k in ("FEAS_DV_MS", "FEAS_DG_DEG"))

    def test_cpr_rate_bound(self):
        """The suite's own lower bound; the matrix keeps the config's 0.02 deg/s."""
        assert rrm.BASELINE_CH5["PSO_COAST_CPR_THETA_DOT_LB_DEG"] == 0.001
        assert "PSO_COAST_CPR_THETA_DOT_LB_DEG" not in rrm.BASELINE
        assert sp.PSO_COAST_CPR_THETA_DOT_LB_DEG == 0.02

    def test_set_suite(self, monkeypatch):
        monkeypatch.setattr(rrm, "SUITE", rrm.SUITE)
        monkeypatch.setattr(rrm, "OUTPUT_DIR", rrm.OUTPUT_DIR)
        rrm.set_suite("chapter5")
        assert rrm.OUTPUT_DIR.name == "chapter5"
        assert rrm._select_case("C_cpr")["overrides"]["STAGE1_LAW"] == "cpr"
        with pytest.raises(SystemExit):
            rrm.set_suite("nope")


class TestStage1Law:
    def test_gravity_turn_is_run_stage1(self, ch5):
        ch5()
        a, b = s1.run_stage1(1.545), ra.run_stage1(1.545 - np.pi / 2)
        assert a[0] == b[0] and np.array_equal(a[1], b[1]) and a[2] == b[2]

    @pytest.mark.parametrize("law", sorted(C1))
    def test_flies_its_command(self, ch5, law):
        ch5(STAGE1_LAW=law)
        _, _, t_meco, t, y, crashed = s1.run_stage1(1.545, C1[law])
        assert not crashed
        assert ra._SEGMENTED_ALPHA_HOOK is None
        # The flown gamma is not the gravity turn's: the law steers.
        _, _, _, tg, yg, _ = ra.run_stage1(1.545 - np.pi / 2)
        assert abs(np.interp(100.0, t, y[3]) - np.interp(100.0, tg, yg[3])) > 1e-3
        # Depletion fixes MECO, so the planned span holds for every law.
        assert abs(t_meco - s1.planned_meco_time()) < 1.0

    @pytest.mark.parametrize("law", sorted(C1))
    def test_hook_removed_on_failure(self, ch5, monkeypatch, law):
        ch5(STAGE1_LAW=law)
        s1.planned_meco_time()
        def boom(_kick):
            raise RuntimeError("boom")
        monkeypatch.setattr(ra, "run_stage1", boom)
        with pytest.raises(RuntimeError):
            s1.run_stage1(1.545, C1[law])
        assert ra._SEGMENTED_ALPHA_HOOK is None

    def test_pitch_commands(self, ch5):
        ch5()
        tk, tm, gp = sp.TIME_TO_START_KICK, 146.0, 1.545
        th = s1.pitch_command("cpr", gp, C1["cpr"], None)
        assert th(tk) == pytest.approx(gp)
        assert th(tk + 100.0) == pytest.approx(gp - 100.0 * C1["cpr"][0])
        # One rate for the whole stage: the ramp passes below the horizontal (2026-12-10) ...
        assert th(tk + 1e4) == pytest.approx(gp - 1e4 * C1["cpr"][0])
        # ... unless the former clamp is switched back on.
        ch5(CPR_HORIZONTAL_CLAMP=True)
        assert s1.pitch_command("cpr", gp, C1["cpr"], None)(tk + 1e4) == 0.0
        for law in ("linear_tangent", "bilinear_tangent"):
            th = s1.pitch_command(law, gp, C1[law], tm)
            assert th(tk) == pytest.approx(C1[law][0])
            assert th(tm) == pytest.approx(C1[law][1])
            assert th(tm + 50) == pytest.approx(C1[law][1])
        lin = s1.pitch_command("linear_tangent", gp, C1["linear_tangent"], tm)
        assert np.tan(lin((tk + tm) / 2)) == pytest.approx(
            np.mean(np.tan(C1["linear_tangent"])))
        th = s1.pitch_command("exp_shooting", gp, C1["exp_shooting"], None)
        assert th(tk + 60) == pytest.approx(1.6 * np.exp(-0.6))

    @pytest.mark.parametrize("law", sorted(s1.LAWS))
    def test_problem_dimension(self, ch5, law):
        ch5(STAGE1_LAW=law)
        lb, ub = ips.IndirectTPBVPProblem().get_bounds()
        assert len(lb) == len(ub) == 7 + len(s1.LAWS[law])
        assert all(a < b for a, b in zip(lb, ub))
        # The test constants sit inside the box the swarm searches.
        for v, a, b in zip(C1.get(law, []), lb[7:], ub[7:]):
            assert a <= v <= b

    def test_wrong_constant_count_raises(self, ch5):
        ch5(STAGE1_LAW="cpr")
        with pytest.raises(ValueError):
            s1.run_stage1(1.545, [])
        ch5(STAGE1_LAW="gravity_turn")
        with pytest.raises(ValueError):
            s1.run_stage1(1.545, [0.1])

    @pytest.mark.parametrize("law", sorted(C1))
    def test_full_matches_search_trajectory(self, ch5, law):
        ch5(STAGE1_LAW=law, GUIDANCE_MODE="indirect_pmp")
        x = [-1e-5, -0.01, -0.99995, 500.0, 75.0, 98.0, 1.545, *C1[law]]
        res = ips.run_indirect_trajectory(*x)
        assert not res["crashed"]
        out = ips.run_indirect_full(x, verbose=False)
        assert np.allclose(out[-1]["state_final_propagated"], res["state_final_propagated"])
        assert ips.IndirectTPBVPProblem().fitness(x)[0] < ips.CRASH_PENALTY

    def test_overflow_costs_the_particle(self, ch5, monkeypatch):
        ch5(GUIDANCE_MODE="indirect_pmp")
        def boom(*_a, **_k):
            raise OverflowError(34, "Result too large")
        monkeypatch.setattr(ips, "run_indirect_trajectory", boom)
        x = [-1e-5, -0.01, -1.0, 500.0, 75.0, 98.0, 1.545]
        assert ips.IndirectTPBVPProblem().fitness(x) == [ips.CRASH_PENALTY]

    def test_every_other_architecture_refuses(self, ch5):
        ch5(STAGE1_LAW="cpr", GUIDANCE_MODE="gravity_turn")
        from Simulation import (direct_pso_solver, pso_coast_solver, reference_track_solver,
                                segment_reference, segmented_guidance_solver, solver)
        for fn in (lambda: pso_coast_solver.run_pso_coast_optimization(False),
                   lambda: direct_pso_solver.run_direct_optimization(False),
                   lambda: segmented_guidance_solver.run_segmented(False),
                   lambda: reference_track_solver.run_reference_track(False),
                   lambda: segment_reference._run_pmp_reference(False),
                   solver.find_initial_kick_angle_coast_single_burn):
            with pytest.raises(ValueError, match="STAGE1_LAW"):
                fn()


class TestCoastRefine:
    def test_never_worse_than_the_swarm_point(self, ch5):
        pcs = pytest.importorskip("Simulation.pso_coast_solver")
        ch5(GUIDANCE_MODE="gravity_turn", COAST_REFINE_MAX_EVALS=40)
        lb, ub = pcs.CoastPSOProblem().get_bounds()
        x0 = [1200.0, 79.0, 98.5, 1.54]
        f0 = pcs.CoastPSOProblem().fitness(x0)[0]
        x, f = pcs._refine_local(x0, f0, lb, ub, verbose=False)
        assert f <= f0
        assert all(a <= v <= b for v, a, b in zip(x, lb, ub))
        assert pcs.CoastPSOProblem().fitness(x)[0] == pytest.approx(f, rel=1e-12)


class TestFairingInStage2:
    """A trajectory still below the jettison criterion at Stage-2 ignition sheds the
    fairing where it crosses it, inside the arc (2026-12-06: it used to carry it to
    orbit and report the 1900 kg as propellant left)."""

    X_LOW = [2250.0, 79.3981, 99.4336, 1.53998, 0.190658, -0.189545]   # stages at 61 km

    def test_low_staging_sheds_at_the_crossing(self, ch5):
        pcs = pytest.importorskip("Simulation.pso_coast_solver")
        ch5(GUIDANCE_MODE="linear_tangent", COAST_METHOD="pso_coast")
        res = pcs._fly_coast_x(self.X_LOW)
        assert not res["crashed"]
        assert ra.fairing_jettisoned
        assert res["t_ignition"] < ra.time_fairing_jettison
        assert res["t_ignition"] + 30.0 > ra.time_fairing_jettison

    def test_helper_splits_the_arc_once(self, ch5):
        from scipy.integrate import solve_ivp
        ch5()
        ra.fairing_jettisoned = False
        R = ra.c.R_EARTH
        y0 = np.array([0.0, R + sp.ALT_NO_ATMOSPHERE - 450.0, 2000.0, 0.5, 1.0e5])
        rhs = lambda t, y: [0.0, 100.0, 0.0, 0.0, -10.0]          # climbs 100 m/s
        te = np.linspace(0.0, 10.0, 11)
        sol = ra.solve_shedding_fairing(lambda ts, y, **kw: solve_ivp(rhs, ts, y, **kw),
                                        (0.0, 10.0), y0, t_eval=te, rtol=1e-10, atol=1e-8)
        assert ra.time_fairing_jettison == pytest.approx(4.5, abs=1e-6)
        assert np.array_equal(sol.t, te)
        assert sol.y[4, -1] == pytest.approx(1.0e5 - 100.0 - ra.r.M_FAIRING)
        assert sol.y[4, 4] == pytest.approx(1.0e5 - 40.0)          # last sample before the root
        assert sol.y[4, 5] == pytest.approx(1.0e5 - 50.0 - ra.r.M_FAIRING)
