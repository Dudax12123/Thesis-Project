"""The constant-pitch-rate law holds one rate for the whole burn (user, 2026-12-10).

Before, the command was clamped at the local horizontal: B_cpr's rate went to its
1 deg/s bound, the ramp reached the horizon 28.5 s into a 272 s burn and the clamp
held it there for the rest. The clamp survives only behind CPR_HORIZONTAL_CLAMP,
for re-flying archives flown before the change.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from Auxiliary import constants as c                       # noqa: E402
from Auxiliary import rocket_specs as r                    # noqa: E402
from Input_File import simulation_parameters as sim_params  # noqa: E402
import Guidance.cpr_guidance as cpr                        # noqa: E402
from Simulation import pso_coast_solver as pcs             # noqa: E402

GAMMA0 = np.deg2rad(28.0)
RATE = np.deg2rad(0.15)                                    # rad/s
STATE = np.array([600e3, c.R_EARTH + 120e3, 3200.0, GAMMA0, 90000.0])


class TestLaw:

    def test_one_rate_through_the_horizontal(self):
        t0 = 154.0
        for dt in (0.0, 100.0, 270.0):           # 28 deg -> 13 deg -> -12.5 deg
            alpha = cpr.cpr_alpha(t0 + dt, t0, GAMMA0, RATE, 0.0)
            assert alpha == pytest.approx(GAMMA0 - RATE * dt)
        assert cpr.cpr_alpha(t0 + 270.0, t0, GAMMA0, RATE, 0.0) < 0.0

    def test_alpha_is_pitch_minus_gamma(self):
        gamma = np.deg2rad(5.0)
        assert cpr.cpr_alpha(300.0, 154.0, GAMMA0, RATE, gamma) == pytest.approx(
            GAMMA0 - RATE * 146.0 - gamma)

    def test_former_clamp_on_request(self):
        assert cpr.cpr_alpha(154.0 + 270.0, 154.0, GAMMA0, RATE, 0.0,
                             clamp_horizontal=True) == 0.0

    def test_config_default_is_no_clamp(self):
        assert sim_params.CPR_HORIZONTAL_CLAMP is False


class TestStage2Dispatcher:
    """The swarm architectures' Stage 2 (A, B and the segmented laws) reads the switch."""

    def _alpha_after(self, dt, monkeypatch, clamp):
        monkeypatch.setattr(sim_params, "CPR_HORIZONTAL_CLAMP", clamp)
        gs = pcs.GuidanceState()
        gs.mode_override = "cpr"
        gs.pso_cpr_theta_dot = RATE
        t0 = 154.0
        pcs._compute_alpha_stage2(t0, STATE, r.F_THRUST_2, r.ISP_2, gs)   # ignition: init
        return pcs._compute_alpha_stage2(t0 + dt, STATE, r.F_THRUST_2, r.ISP_2, gs)

    def test_pitches_below_the_horizontal(self, monkeypatch):
        alpha = self._alpha_after(270.0, monkeypatch, clamp=False)
        assert alpha + GAMMA0 == pytest.approx(GAMMA0 - RATE * 270.0)

    def test_clamp_switch_restores_the_former_law(self, monkeypatch):
        alpha = self._alpha_after(270.0, monkeypatch, clamp=True)
        assert alpha + GAMMA0 == pytest.approx(0.0)
