"""The gravity turn's kick (GRAVITY_TURN_KICK) and the steered first stage without one
(STAGE1_STEERED_KICK), added 2026-12-10.

"pitch_hold": the gravity turn opens with a pitch-over in which the thrust is held at the
pitch theta_k until the velocity has turned onto it, then flies alpha = 0. Stage 1 holds at
gamma_p (so gamma_p keeps its meaning: the flight-path angle at the end of the pitch-over).
"instantaneous" is the gamma jump every archive before 2026-12-10 flew.

GT_STAGE2_PITCH_HOLD (2026-12-11, Chapter 5's D3 only): a gravity-turn second stage
(pso_coast, direct) also holds, at gamma_ign + delta2, delta2 in the decision vector.
"""

import sys
import time
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import run_results_matrix as rrm
from Auxiliary import constants as c
from Input_File import simulation_parameters as sp
import Guidance.gravity_turn as gt
import Simulation.rocket_ascent as ra
import Simulation.pso_coast_solver as pcs
import Simulation.direct_pso_solver as dps

CASES = {k["name"]: k for k in rrm.build_chapter5()}
# B_gravity_turn's level insertion at circular speed (2026-12-10): the same flight from the
# end of the pitch-over, jumped and held.
GP_JUMP, GP_HOLD = 1.5447175, 1.5134723
# B_gravity_turn's archived optimum (b0b3e66, gamma jump): re-flies to 280.0 km, +3.05 deg.
X_B_ARCHIVED = (1.5467491821, 79.2380826456)
# D3's level insertion at 280 km (2026-12-11): the Stage-2 hold at -30.546 deg is never
# released, so the second stage flies a pitch of -0.6 deg throughout.
X_D3_LEVEL = (1.526758, 80.643887, np.deg2rad(-30.546))


@pytest.fixture
def ch5(monkeypatch):
    def apply(case, **kw):
        monkeypatch.undo()          # each call starts from the defaults: no setting leaks
        over = {**rrm.BASELINE_CH5, **CASES[case]["overrides"], "EVENTS_PRINT": False,
                "INTERRUPTS_PRINT": False, **kw}
        for k, v in over.items():
            assert hasattr(sp, k), k
            monkeypatch.setattr(sp, k, v)
        ra.set_pseudo_forces_for_run(False)
    return apply


def _alt_km(state):
    return (state[1] - c.R_EARTH) / 1e3


class TestLaw:
    def test_holds_then_releases(self):
        r, v_slow = c.R_EARTH + 1e5, 100.0
        assert gt.pitch_hold_alpha(1.50, 1.55, v_slow, r) == pytest.approx(-0.05)
        assert gt.pitch_hold_alpha(1.50, 1.50, v_slow, r) == 0.0       # released
        assert gt.pitch_hold_alpha(1.50, 1.45, v_slow, r) == 0.0       # never pitches up
        v_circ = np.sqrt(3.986004418e14 / r)
        assert gt.pitch_hold_alpha(1.50, 1.55, v_circ, r) == 0.0       # orbital: off

    def test_defaults_are_the_old_paths(self):
        assert sp.GRAVITY_TURN_KICK == "instantaneous"
        assert sp.STAGE1_STEERED_KICK is True
        assert ra._STAGE1_HOLD_PITCH is None

    def test_bad_setting_raises(self, ch5):
        ch5("B_gravity_turn", GRAVITY_TURN_KICK="hold")
        with pytest.raises(ValueError, match="GRAVITY_TURN_KICK"):
            ra.run_stage1(GP_HOLD - np.pi / 2)
        with pytest.raises(ValueError, match="GRAVITY_TURN_KICK"):
            pcs.gt_stage2_hold()

    def test_second_pitch_over_needs_the_first(self, ch5):
        ch5("D3_stage2_pitchover", GRAVITY_TURN_KICK="instantaneous")
        with pytest.raises(ValueError, match="GT_STAGE2_PITCH_HOLD"):
            pcs.gt_stage2_hold()
        ch5("D3_stage2_pitchover", GT_STAGE2_PITCH_HOLD=1)
        with pytest.raises(ValueError, match="GT_STAGE2_PITCH_HOLD"):
            pcs.gt_stage2_hold()


class TestStage1:
    def test_jump_unchanged(self, ch5):
        """Switched off, B_gravity_turn's archived optimum re-flies as archived."""
        ch5("B_gravity_turn", GRAVITY_TURN_KICK="instantaneous", STAGE1_STEERED_KICK=True,
            DIRECT_OPTIMIZER="grid_brent", DIRECT_OPEN_LOOP_CONSTANTS=False)
        s = dps.run_pso_direct_trajectory(*X_B_ARCHIVED)["state_final"]
        assert _alt_km(s) == pytest.approx(279.9996, abs=1e-3)
        assert np.degrees(s[3]) == pytest.approx(3.0502, abs=1e-4)
        assert s[4] == pytest.approx(23140.07, abs=0.05)

    def test_hold_is_the_jump_from_its_end(self, ch5):
        ch5("B_gravity_turn", GRAVITY_TURN_KICK="instantaneous")
        *_, tj, yj, _ = ra.run_stage1(GP_JUMP - np.pi / 2)
        ch5("B_gravity_turn")
        *_, th, yh, crashed = ra.run_stage1(GP_HOLD - np.pi / 2)
        assert not crashed
        for t in (30.0, 60.0, 120.0):
            assert np.degrees(abs(np.interp(t, th, yh[3]) - np.interp(t, tj, yj[3]))) < 0.02

    def test_no_jump_then_release(self, ch5):
        ch5("B_gravity_turn")
        *_, t, y, _ = ra.run_stage1(GP_HOLD - np.pi / 2)
        tk = sp.TIME_TO_START_KICK
        g = y[3]
        assert np.interp(tk + 0.1, t, g) > np.pi / 2 - 5e-3        # no jump: 0.13 deg turned
        assert np.all(np.diff(g[(t > tk) & (t < 60.0)]) <= 1e-12)   # turns down throughout
        assert np.interp(10.0, t, g) > GP_HOLD                      # still holding
        assert np.interp(13.0, t, g) < GP_HOLD                      # released by ~11.5 s

    def test_stage1_crash_edge(self, ch5):
        """Held, Stage 1 separates underground below ~1.46 rad (jumped: ~1.517), and the
        flight ends at once."""
        ch5("B_gravity_turn")
        t0 = time.perf_counter()
        assert ra.run_stage1(1.45 - np.pi / 2)[5]
        assert not ra.run_stage1(1.47 - np.pi / 2)[5]
        assert time.perf_counter() - t0 < 5.0

    def test_vacuum_crash_edge(self, ch5):
        """Without drag the held kick can start flatter: Stage 1 separates underground
        below ~1.358 rad. D2's lower bound (1.35) sits just under that edge."""
        ch5("D2_no_atmosphere")
        assert ra.run_stage1(1.355 - np.pi / 2)[5]
        assert not ra.run_stage1(1.360 - np.pi / 2)[5]
        lb = CASES["D2_no_atmosphere"]["overrides"]["PSO_LB"][6]
        assert ra.run_stage1(lb - np.pi / 2)[5]

    def test_legacy_run_refuses(self, ch5):
        ch5("B_gravity_turn", GUIDANCE_MODE="cpr", COAST_METHOD="apogee_check")
        with pytest.raises(ValueError, match="pitch_hold"):
            ra.run(GP_HOLD - np.pi / 2)
        ch5("D3_stage2_pitchover", COAST_METHOD="apogee_check")
        with pytest.raises(ValueError, match="GT_STAGE2_PITCH_HOLD"):
            ra.run(GP_HOLD - np.pi / 2)

    def test_segmented_refuses(self, ch5):
        from Simulation import segmented_guidance_solver as sgs
        ch5("B_gravity_turn", MULTI_GUIDANCE_ENABLED=True)
        with pytest.raises(ValueError, match="pitch_hold"):
            sgs.run_segmented(False)


class TestStage2:
    def test_vector_layouts(self, ch5):
        ch5("A_gravity_turn")                       # one pitch-over: no delta2
        assert len(pcs._coast_bounds()[0]) == 4
        ch5("A_gravity_turn", GT_STAGE2_PITCH_HOLD=True)
        lb, ub = pcs._coast_bounds()
        assert len(lb) == len(ub) == 5
        assert (lb[4], ub[4]) == pytest.approx(tuple(np.deg2rad(sp.GT_STAGE2_KICK_BOUNDS_DEG)))
        assert pcs._unpack_coast_x([1.0, 2.0, 3.0, 1.5, -0.1])[4] == {"gt_kick2": -0.1}
        ch5("B_gravity_turn")
        assert len(dps._decision_bounds()[0]) == 2
        ch5("D3_stage2_pitchover")
        lb, ub = dps._decision_bounds()
        assert len(lb) == 3 and (lb[2], ub[2]) == pytest.approx((np.deg2rad(-45.0), 0.0))
        ch5("B_linear_tangent")                     # other laws: no delta2
        n_lt = len(dps._decision_bounds()[0])
        ch5("B_linear_tangent", GT_STAGE2_PITCH_HOLD=True)
        assert len(dps._decision_bounds()[0]) == n_lt

    def test_missing_or_misplaced_delta2_raises(self, ch5):
        ch5("D3_stage2_pitchover")
        with pytest.raises(ValueError, match="delta2"):
            dps.run_pso_direct_trajectory(GP_HOLD, 79.0)
        ch5("D3_stage2_pitchover", DIRECT_OPTIMIZER="grid_brent",
            DIRECT_OPEN_LOOP_CONSTANTS=False)
        with pytest.raises(ValueError, match="delta2"):
            dps.run_direct_optimization(verbose=False)
        ch5("B_gravity_turn")
        with pytest.raises(ValueError, match="delta2"):
            pcs._gt_hold_pitch(np.zeros(5), -0.05)
        ch5("B_apollo")
        with pytest.raises(ValueError, match="delta2"):
            pcs._gt_hold_pitch(np.zeros(5), -0.05)
        assert pcs._gt_hold_pitch(np.zeros(5), None) is None

    def test_no_hold_after_a_coast(self):
        gs = pcs.GuidanceState()
        gs.gt_hold_theta = 0.2
        gs.restart_for_new_burn()
        assert gs.gt_hold_theta is None

    def test_the_hold_steers(self, ch5):
        """delta2 = 0 is the plain gravity turn (B's level insertion at ~200 km); a
        pitch-down changes the flight."""
        ch5("D3_stage2_pitchover")
        s0 = dps.run_pso_direct_trajectory(GP_HOLD, 79.0, 0.0)["state_final"]
        s6 = dps.run_pso_direct_trajectory(GP_HOLD, 79.0, np.deg2rad(-6.0))["state_final"]
        assert _alt_km(s0) == pytest.approx(199.83, abs=0.05)
        assert abs(np.degrees(s0[3])) < 0.01
        assert _alt_km(s6) < _alt_km(s0) - 5.0

    def test_level_at_280_km(self, ch5):
        """D3's finding (2026-12-11): delta2 = -30.5 deg levels the gravity turn at 280 km,
        with the hold never released (a constant pitch of -0.6 deg)."""
        ch5("D3_stage2_pitchover")
        s = dps.run_pso_direct_trajectory(*X_D3_LEVEL)["state_final"]
        assert _alt_km(s) == pytest.approx(280.0, abs=0.05)
        assert abs(np.degrees(s[3])) < 0.01
        assert s[2] == pytest.approx(np.sqrt(c.MU_EARTH / s[1]), abs=0.5)
        assert s[4] == pytest.approx(21837.3, abs=1.0)
