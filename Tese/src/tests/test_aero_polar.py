"""
The drag polar (thesis Eqs. aero_rotation, aero_polar, aero_polar_coeffs):

    C_L = C_L_ALPHA * alpha,   C_D = C_D0 + K_D * C_L**2,

with C_D0 = 0.2 and C_N_ALPHA = 2 /rad, so C_L_ALPHA = C_N_ALPHA - C_D0 and
K_D = C_N_ALPHA / C_L_ALPHA**2. Pinned here: the constants, the small-alpha
agreement with the body-to-wind rotation it is derived from, the config switches,
and that every kernel flies the same forces (rocket_dynamics via diff_eom_base,
the pso_coast Stage-2 ODE, and the PMP's own state rates and Hamiltonian).
"""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from Auxiliary import atmosphere as atm
from Auxiliary import constants as c
from Auxiliary import gravity as grav
from Auxiliary import rocket_specs as r
from Input_File import simulation_parameters as sim_params
from Simulation import rocket_ascent as ra
import Simulation.indirect_pso_solver as ips
import Simulation.pso_coast_solver as pcs


# A Stage-2 state low enough for the aerodynamics to matter.
R_VAL = c.R_EARTH + 70e3
V = 2600.0
GAMMA = np.deg2rad(20.0)
MASS = 90e3


@pytest.fixture
def stage2_aero(monkeypatch):
    monkeypatch.setattr(sim_params, "INCLUDE_DRAG", True)
    monkeypatch.setattr(sim_params, "INCLUDE_LIFT", True)
    monkeypatch.setattr(sim_params, "STAGE2_DRAG", True)
    monkeypatch.setattr(sim_params, "THRUST_2_MODE", "vacuum")
    monkeypatch.setattr(sim_params, "INDIRECT_PMP_STAGE2_FRAME", "rotating_pseudo_forces")


class TestConstants:

    def test_cited_values(self):
        assert r.C_D0 == 0.2
        assert r.C_N_ALPHA == 2.0

    def test_derived_values(self):
        assert r.C_L_ALPHA == pytest.approx(1.8)
        assert r.K_D == pytest.approx(0.617, abs=5e-4)


class TestCoefficients:

    def test_zero_alpha_is_zero_lift_drag(self):
        C_L, C_D = atm.aero_coefficients(0.0)
        assert C_L == 0.0
        assert C_D == r.C_D0

    def test_lift_is_odd_and_drag_even_in_alpha(self):
        a = np.deg2rad(3.0)
        (L_p, D_p), (L_m, D_m) = atm.aero_coefficients(a), atm.aero_coefficients(-a)
        assert L_m == pytest.approx(-L_p)
        assert D_m == pytest.approx(D_p)

    @pytest.mark.parametrize("deg", [0.5, 1.0, 2.0, 4.0])
    def test_small_alpha_matches_the_body_to_wind_rotation(self, deg):
        # Bollino Eqs. 3.85/3.87 with C_N = C_N_ALPHA*alpha and C_A = C_D0.
        a = np.deg2rad(deg)
        C_N, C_A = r.C_N_ALPHA * a, r.C_D0
        C_L_exact = C_N * np.cos(a) - C_A * np.sin(a)
        C_D_exact = C_N * np.sin(a) + C_A * np.cos(a)
        C_L, C_D = atm.aero_coefficients(a)
        # Lift agrees to O(alpha^3). Drag: the polar takes C_A*cos(alpha) = C_A,
        # so it exceeds the rotation by C_D0*alpha^2/2 (5 % of the induced term).
        assert C_L == pytest.approx(C_L_exact, abs=2.0 * a ** 3)
        assert C_D - C_D_exact == pytest.approx(0.5 * r.C_D0 * a ** 2, abs=2.0 * a ** 4)

    def test_without_lift_the_drag_is_the_zero_lift_drag(self):
        C_L, C_D = atm.aero_coefficients(np.deg2rad(5.0), include_lift=False)
        assert C_L == 0.0
        assert C_D == r.C_D0

    def test_arrays(self):
        a = np.deg2rad(np.array([0.0, 1.0, -2.0]))
        C_L, C_D = atm.aero_coefficients(a)
        assert C_L.shape == C_D.shape == (3,)
        assert C_D[0] == r.C_D0


class TestSwitches:

    def test_no_atmosphere_removes_both(self, monkeypatch):
        monkeypatch.setattr(sim_params, "INCLUDE_DRAG", False)
        assert ra.aero_forces_at(1e4, 0.1) == (0.0, 0.0)

    def test_lift_off_leaves_the_zero_lift_drag(self, monkeypatch):
        monkeypatch.setattr(sim_params, "INCLUDE_DRAG", True)
        monkeypatch.setattr(sim_params, "INCLUDE_LIFT", False)
        F_L, F_D = ra.aero_forces_at(1e4, 0.1)
        assert F_L == 0.0
        assert F_D == pytest.approx(1e4 * r.C_D0 * r.A)

    def test_stage2_vacuum_without_stage2_drag(self, monkeypatch):
        monkeypatch.setattr(sim_params, "STAGE2_DRAG", False)
        assert ra.stage2_aero(R_VAL, V, 0.1) == (0.0, 0.0)


class TestKernelsAgree:
    """Every Stage-2 kernel flies the forces of ra.stage2_aero through the
    diff_eom_base equations (pseudo-forces left out to isolate the aerodynamics)."""

    def _base_rates(self, alpha, thrust):
        F_L, F_D = ra.stage2_aero(R_VAL, V, alpha)
        return ra.diff_eom_base(0.0, R_VAL, V, GAMMA, MASS, F_L, F_D, thrust,
                                grav.gravitational_acceleration(R_VAL), alpha, r.ISP_2)

    @pytest.mark.parametrize("deg", [-3.0, 0.0, 5.0])
    def test_pmp_state_rates(self, stage2_aero, deg):
        alpha = np.deg2rad(deg)
        got = ips._stage2_state_rates(0.0, R_VAL, V, GAMMA, MASS, r.F_THRUST_2,
                                      r.ISP_2, alpha, pseudo_forces=False)
        assert np.allclose(got, self._base_rates(alpha, r.F_THRUST_2), rtol=1e-12, atol=1e-15)

    def test_pso_coast_ode_on_a_coast(self, stage2_aero, monkeypatch):
        monkeypatch.setattr(ra, "_pseudo_forces_active", lambda: False)
        got = pcs._stage2_ode_guidance(0.0, [0.0, R_VAL, V, GAMMA, MASS], 0.0, r.ISP_2, None)
        assert np.allclose(got, self._base_rates(0.0, 0.0), rtol=1e-12, atol=1e-15)

    def test_positive_alpha_lifts_the_flight_path(self, stage2_aero, monkeypatch):
        alpha = np.deg2rad(4.0)
        with_lift = ips._stage2_state_rates(0.0, R_VAL, V, GAMMA, MASS, r.F_THRUST_2,
                                            r.ISP_2, alpha, pseudo_forces=False)
        monkeypatch.setattr(sim_params, "INCLUDE_LIFT", False)
        without = ips._stage2_state_rates(0.0, R_VAL, V, GAMMA, MASS, r.F_THRUST_2,
                                          r.ISP_2, alpha, pseudo_forces=False)
        assert with_lift[3] > without[3]          # lift raises gamma-dot
        assert with_lift[2] < without[2]          # induced drag lowers v-dot

    def test_pmp_hamiltonian_is_lambda_dot_the_flown_rates(self, stage2_aero):
        state = [0.0, R_VAL, V, GAMMA, MASS]
        lams = (-0.3, -1.0, 0.4)
        alpha = ips.pmp_control_law(lams[1], lams[2], V)
        f = ips._stage2_state_rates(*state, r.F_THRUST_2, r.ISP_2, alpha, pseudo_forces=False)
        H = ips._hamiltonian_at(state, lams, r.F_THRUST_2, pseudo_forces=False)
        assert H == pytest.approx(lams[0] * f[1] + lams[1] * f[2] + lams[2] * f[3], rel=1e-12)


class TestArchiveGuards:
    """Figures, tables and the drag loss read each archive's own aerodynamics."""

    @staticmethod
    def _case(name, vehicle, include_drag=True):
        from Plots.results_figures import _data
        t = np.linspace(0.0, 1.0, 3)
        return _data.Case.from_arrays(name, t, np.zeros((5, 3)), np.zeros(3), np.zeros(3),
                                      row={"include_drag": include_drag},
                                      manifest={"config": {}, "vehicle": vehicle})

    POLAR = {"C_D0": 0.2, "C_N_ALPHA": 2.0, "C_L_ALPHA": 1.8, "K_D": 2.0 / 1.8 ** 2, "A": 10.52}
    CONSTANT = {"C_D": 0.3, "C_L": 0.1, "A": 10.52}

    def test_mixed_models_are_refused(self):
        from Plots.results_figures import _data
        with pytest.raises(ValueError, match="aerodynamic models"):
            _data.check_one_aero_model({"a": self._case("a", self.POLAR),
                                        "b": self._case("b", self.CONSTANT)})

    def test_a_no_atmosphere_row_is_exempt(self):
        from Plots.results_figures import _data
        _data.check_one_aero_model({"a": self._case("a", self.POLAR),
                                    "b": self._case("b", self.CONSTANT, include_drag=False)})

    def test_a_pre_polar_archive_keeps_its_constant_drag(self):
        k = self._case("b", self.CONSTANT).aero_constants()
        assert (k["C_D0"], k["C_L_ALPHA"], k["K_D"]) == (0.3, 0.0, 0.0)

    def test_a_polar_archive_reads_its_own_constants(self):
        k = self._case("a", self.POLAR).aero_constants()
        assert k["C_D0"] == 0.2 and k["C_L_ALPHA"] == 1.8
