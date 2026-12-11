"""A Stage 1 that ends below the surface is a crash (rocket_ascent._fly_stage1).

Stage 1's ground event fires 1 km below the surface and Stage 2's on a downward
crossing of it, so a separation between the two went uncaught: under the
exponential atmosphere Stage 2 braked to v = 0 underground and the integrator
crawled for ever (2026-12-04, A_apollo at gamma_p = 1.517 rad).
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
import Simulation.rocket_ascent as ra
import Simulation.pso_coast_solver as pcs
import Simulation.indirect_pso_solver as ips

GAMMA_P = 1.51675586        # separates at h = -629 m under BASELINE_CH5, with the gamma jump


@pytest.fixture
def ch5(monkeypatch):
    case = [k for k in rrm.build_chapter5() if k["name"] == "A_apollo"][0]
    # GAMMA_P was found with the gamma jump (the b0b3e66 batch); the crash test does not
    # depend on the kick model.
    for k, v in {**rrm.BASELINE_CH5, **case["overrides"], "EVENTS_PRINT": False,
                 "INTERRUPTS_PRINT": False, "GRAVITY_TURN_KICK": "instantaneous"}.items():
        assert hasattr(sp, k), k
        monkeypatch.setattr(sp, k, v)
    ra.set_pseudo_forces_for_run(False)


def test_underground_separation_is_a_crash(ch5):
    *_, t_stage1, y_stage1, crashed = ra.run_stage1(GAMMA_P - np.pi / 2)
    assert crashed
    assert y_stage1[1].min() < c.R_EARTH


def test_the_flight_ends_at_once(ch5):
    t = time.perf_counter()
    res = pcs.run_pso_coast_trajectory(168.03068716, 83.26441477, 78.70983075, GAMMA_P)
    assert res["crashed"]
    assert time.perf_counter() - t < 10.0


def test_a_normal_kick_still_separates_above_ground(ch5):
    *_, y_stage1, crashed = ra.run_stage1(1.546 - np.pi / 2)
    assert not crashed
    assert y_stage1[1].min() >= c.R_EARTH


def test_stall_speeds_agree():
    assert pcs.STALL_SPEED == ips._STALL_SPEED
    y = np.array([0.0, c.R_EARTH + 1e5, 5.0, 0.0, 1e4])
    assert pcs._event_crash(0.0, y) < 0 and ips._event_crash(0.0, y) < 0
