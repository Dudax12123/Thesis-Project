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
# Inside the bounds, and every one of them flies to MECO. Under BASELINE_CH5 a steered
# first stage flies no kick, so cpr takes its own initial pitch: [theta_0, theta_dot].
C1 = {"cpr": [np.deg2rad(88.0), np.deg2rad(0.45)],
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
    def test_twenty_six_flights(self):
        n = lambda p: sum(k.startswith(p) for k in CASES)
        assert len(CASES) == 26
        assert (n("A_"), n("B_"), n("C_"), n("D")) == (7, 7, 5, 7)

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

    def test_reflown_ranges(self):
        """The re-flown cases' limits, in the cases and nowhere else: A_gravity_turn's coast and
        B_exp_shooting's constants (batch 3, user, 2026-12-12), A_exp_shooting's coast (user,
        2026-12-13)."""
        b, coast = rrm.BASELINE_CH5, {"A_gravity_turn": (2500.0, 4000.0),
                                      "A_exp_shooting": (1000.0, 4000.0)}
        for name, limits in coast.items():
            o = CASES[name]["overrides"]
            assert (o["PSO_COAST_LB"][0], o["PSO_COAST_UB"][0]) == limits
            assert (o["PSO_COAST_LB"][1:], o["PSO_COAST_UB"][1:]) == (b["PSO_COAST_LB"][1:],
                                                                      b["PSO_COAST_UB"][1:])
        assert {k for k, c in CASES.items()
                if {"PSO_COAST_LB", "PSO_COAST_UB"} & set(c["overrides"])} == set(coast)
        o = CASES["B_exp_shooting"]["overrides"]
        assert (o["PSO_COAST_EXP_A_LB"], o["PSO_COAST_EXP_A_UB"],
                o["PSO_COAST_EXP_B_UB"]) == (-1e-10, 1e-10, 0.10)
        assert [k for k, c in CASES.items()
                if "PSO_COAST_EXP_B_UB" in c["overrides"]] == ["B_exp_shooting"]

    def test_d2_has_its_own_kick_and_coast_ranges(self):
        """D2 (and D5, D2 with a floor) alone widen the kick down to the vacuum crash edge and
        raise the coast bound (2026-12-11). D2's top is batch 3's 1.50 rad, D5's batch 2's
        1.45 rad, with which it was flown."""
        b, o = rrm.BASELINE_CH5, CASES["D2_no_atmosphere"]["overrides"]
        assert (o["PSO_LB"][6], o["PSO_UB"][6], o["PSO_UB"][3]) == (1.35, 1.50, 4000.0)
        assert CASES["D5_vacuum_floor"]["overrides"]["PSO_UB"][6] == 1.45
        assert o["PSO_LB"][:6] == b["PSO_LB"][:6]
        assert o["PSO_UB"][:3] + o["PSO_UB"][4:6] == b["PSO_UB"][:3] + b["PSO_UB"][4:6]
        assert [k for k, c in CASES.items()
                if {"PSO_LB", "PSO_UB"} & set(c["overrides"])] == ["D2_no_atmosphere",
                                                                    "D5_vacuum_floor"]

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

    def test_kick_belongs_to_the_gravity_turn(self):
        """Every gravity turn opens with a pitch-and-hold; a steered first stage flies no
        kick (2026-12-10). A second pitch-over at Stage-2 ignition is D3's alone, so
        B_gravity_turn keeps two variables and its grid + Brent search (2026-12-11)."""
        b = rrm.BASELINE_CH5
        assert b["GRAVITY_TURN_KICK"] == "pitch_hold" and b["STAGE1_STEERED_KICK"] is False
        assert sp.GRAVITY_TURN_KICK == "instantaneous" and sp.STAGE1_STEERED_KICK is True
        assert sp.GT_STAGE2_PITCH_HOLD is False and "GT_STAGE2_PITCH_HOLD" not in b
        assert CASES["B_gravity_turn"]["overrides"]["DIRECT_OPTIMIZER"] == "grid_brent"
        assert [k for k, c in CASES.items()
                if c["overrides"].get("GT_STAGE2_PITCH_HOLD")] == ["D3_stage2_pitchover"]
        o = CASES["D3_stage2_pitchover"]["overrides"]
        assert o["GUIDANCE_MODE"] == "gravity_turn" and o["COAST_METHOD"] == "direct"
        assert o["DIRECT_OPTIMIZER"] == "pso" and o["DIRECT_OPEN_LOOP_CONSTANTS"] is True
        assert o["GT_STAGE2_KICK_BOUNDS_DEG"] == [-45.0, 0.0]
        # D3 differs from B_gravity_turn in the second pitch-over and its search alone.
        ob = CASES["B_gravity_turn"]["overrides"]
        assert {k: v for k, v in o.items() if k in ob} == {
            "GUIDANCE_MODE": "gravity_turn", "COAST_METHOD": "direct",
            "DIRECT_OPTIMIZER": "pso", "DIRECT_OPEN_LOOP_CONSTANTS": True}
        # One gamma_p box in every Case, the grid's included.
        assert (b["PSO_LB"][6] == b["PSO_COAST_LB"][3] == b["PSO_DIRECT_LB"][0]
                == b["DIRECT_GRID_GAMMA_P_BOUNDS"][0])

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
        th0, rate = C1["cpr"]
        # No kick: cpr starts from its own pitch theta_0, whatever gamma_p is.
        th = s1.pitch_command("cpr", gp, C1["cpr"], None)
        assert th(tk) == pytest.approx(th0)
        assert th(tk + 100.0) == pytest.approx(th0 - 100.0 * rate)
        # One rate for the whole stage: the ramp passes below the horizontal (2026-12-10) ...
        assert th(tk + 1e4) == pytest.approx(th0 - 1e4 * rate)
        # ... unless the former clamp is switched back on.
        ch5(CPR_HORIZONTAL_CLAMP=True)
        assert s1.pitch_command("cpr", gp, C1["cpr"], None)(tk + 1e4) == 0.0
        # With the kick (STAGE1_STEERED_KICK = True, the b0b3e66 batch) it starts at gamma_p.
        ch5(STAGE1_STEERED_KICK=True)
        th = s1.pitch_command("cpr", gp, [rate], None)
        assert th(tk) == pytest.approx(gp)
        assert th(tk + 100.0) == pytest.approx(gp - 100.0 * rate)
        ch5()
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
        assert len(lb) == len(ub) == 7 + len(s1.constant_names(law))
        # gamma_p (index 6) is pinned at pi/2 for a steered law: it flies no kick.
        for i, (a, b) in enumerate(zip(lb, ub)):
            if i == 6 and law != "gravity_turn":
                assert a == b == pytest.approx(np.pi / 2)
            else:
                assert a < b
        # The test constants sit inside the box the swarm searches.
        for v, a, b in zip(C1.get(law, []), lb[7:], ub[7:]):
            assert a <= v <= b

    def test_wrong_constant_count_raises(self, ch5):
        ch5(STAGE1_LAW="cpr")
        with pytest.raises(ValueError):
            s1.run_stage1(1.545, [])
        with pytest.raises(ValueError):          # theta_0 missing
            s1.run_stage1(1.545, C1["cpr"][1:])
        ch5(STAGE1_LAW="gravity_turn")
        with pytest.raises(ValueError):
            s1.run_stage1(1.545, [0.1])

    @pytest.mark.parametrize("law", sorted(C1))
    def test_full_matches_search_trajectory(self, ch5, law):
        ch5(STAGE1_LAW=law, GUIDANCE_MODE="indirect_pmp")
        x = [-1e-5, -0.01, -0.99995, 500.0, 75.0, 98.0, np.pi / 2, *C1[law]]
        res = ips.run_indirect_trajectory(*x)
        assert not res["crashed"]
        out = ips.run_indirect_full(x, verbose=False)
        assert np.allclose(out[-1]["state_final_propagated"], res["state_final_propagated"])
        assert ips.IndirectTPBVPProblem().fitness(x)[0] < ips.CRASH_PENALTY

    @pytest.mark.parametrize("law", sorted(C1))
    def test_steered_law_flies_no_kick(self, ch5, law):
        ch5(STAGE1_LAW=law)
        a, b = s1.run_stage1(1.50, C1[law]), s1.run_stage1(np.pi / 2, C1[law])
        assert np.array_equal(a[3], b[3]) and np.array_equal(a[4], b[4])
        t, y = a[3], a[4]
        tk = sp.TIME_TO_START_KICK
        assert np.all(np.abs(y[3][t < tk - 1e-9] - np.pi / 2) < 1e-12)   # vertical to t_k
        lb, ub = s1.pso_bounds()
        assert lb[6] == ub[6] == np.pi / 2
        # The b0b3e66 setting kicks it: gamma_p changes the flight.
        ch5(STAGE1_LAW=law, STAGE1_STEERED_KICK=True)
        c1 = C1[law][1:] if law == "cpr" else C1[law]
        a, b = s1.run_stage1(1.50, c1), s1.run_stage1(1.545, c1)
        assert not np.array_equal(a[4], b[4])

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
        x0 = [1200.0, 79.0, 98.5, 1.51]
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
        # X_LOW was found with the gamma jump; the mechanism does not depend on the kick.
        ch5(GUIDANCE_MODE="linear_tangent", COAST_METHOD="pso_coast",
            GRAVITY_TURN_KICK="instantaneous")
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
