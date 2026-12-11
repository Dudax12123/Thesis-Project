"""
Open-loop first-stage laws (Ascent Case C of thesis Section 5.4.5)

STAGE1_LAW names the law that steers Stage 1 from the kick to MECO. It is flown by
the indirect-PMP architecture only, whose decision vector gains the law's constants
c1 after gamma_p:

    gravity_turn      c1 = []                  (default: run_stage1 untouched)
    cpr               c1 = [theta_dot]         theta = gamma_p - theta_dot*(t - t_k)
    linear_tangent    c1 = [theta_i, theta_f]  tan(theta) linear in time
    bilinear_tangent  c1 = [theta_i, theta_f, eta]
    exp_shooting      c1 = [a, b]              theta = a*exp(b*(t - t_k))

The kick is the same instantaneous jump of gamma to gamma_p for every law, so gamma_p
stays a decision variable. Time runs from the kick t_k = TIME_TO_START_KICK.

STAGE1_STEERED_KICK = False (2026-12-10): the kick belongs to the gravity turn. A steered
law flies no kick -- the vehicle rises vertically to t_k and the law steers from there
with its own command -- so gamma_p is pinned to pi/2 in the search (pso_bounds) and cpr
takes its initial pitch as a constant, c1 = [theta_0, theta_dot]. A gravity-turn first
stage keeps its kick, a jump or a pitch-and-hold (GRAVITY_TURN_KICK). The tangent
span ends at the planned MECO (planned_meco_time), past which theta_f is held. From MECO
to second-stage ignition the engine is off and alpha = 0, as for every other case.

The command reaches the dynamics through ra._SEGMENTED_ALPHA_HOOK, the existing Stage-1
steering override, installed for one run_stage1 call and always removed again.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))

from Input_File import simulation_parameters as sim_params
import Simulation.rocket_ascent as ra
import Guidance.bilinear_tangent_steering as bts
import Guidance.cpr_guidance as cpr
import Guidance.exp_shooting_guidance as exp_pitch
import Guidance.linear_tangent_steering as lts

LAWS = {
    "gravity_turn": (),
    "cpr": ("theta_dot",),
    "linear_tangent": ("theta_i", "theta_f"),
    "bilinear_tangent": ("theta_i", "theta_f", "eta"),
    "exp_shooting": ("a", "b"),
}

# Kick angle of the gravity turn whose MECO time is taken as the planned one
# (gamma_p = 1.55 rad). MECO is set by propellant depletion, and under the pressure
# engine model it moves by under 0.15 s over the usable kicks.
_NOMINAL_KICK = 1.55 - np.pi / 2.0
_MECO_CACHE = {}


# cpr's constants when the law decides its own initial pitch (STAGE1_STEERED_KICK = False).
_CPR_OWN_PITCH = ("theta_0", "theta_dot")


def law():
    """The validated STAGE1_LAW setting."""
    name = getattr(sim_params, "STAGE1_LAW", "gravity_turn")
    if name not in LAWS:
        raise ValueError(f"STAGE1_LAW must be one of {tuple(LAWS)}, got {name!r}")
    return name


def kick_flown():
    """False when a steered first stage flies no kick (STAGE1_STEERED_KICK = False). The
    gravity turn always flies its kick."""
    flag = getattr(sim_params, "STAGE1_STEERED_KICK", True)
    if not isinstance(flag, bool):
        raise ValueError(f"STAGE1_STEERED_KICK must be True or False, got {flag!r}")
    return law() == "gravity_turn" or flag


def constant_names(name=None):
    """The names of a law's constants c1, in decision-vector order."""
    name = law() if name is None else name
    if name == "cpr" and not getattr(sim_params, "STAGE1_STEERED_KICK", True):
        return _CPR_OWN_PITCH
    return LAWS[name]


def n_constants():
    return len(constant_names())


def pso_bounds():
    """(lb, ub) of the indirect solver's 7 base variables, sim_params.PSO_LB/UB, with
    gamma_p (index 6) pinned to pi/2 when no kick is flown (kick_flown())."""
    lb, ub = [float(v) for v in sim_params.PSO_LB], [float(v) for v in sim_params.PSO_UB]
    if not kick_flown():
        lb[6] = ub[6] = float(np.pi / 2.0)
    return lb, ub


def require_gravity_turn(architecture):
    """Refuse an architecture that does not read STAGE1_LAW, rather than fly the
    gravity turn under a setting that says otherwise."""
    if law() != "gravity_turn":
        raise ValueError(f"STAGE1_LAW={law()!r} is flown by GUIDANCE_MODE='indirect_pmp' only; "
                         f"{architecture} flies a gravity-turn first stage")


def bounds():
    """(lb, ub) of c1 [rad, rad/s, 1/s, -]."""
    box = {
        "theta_0": np.deg2rad(sim_params.STAGE1_CPR_THETA_0_BOUNDS_DEG),
        "theta_dot": np.deg2rad(sim_params.STAGE1_CPR_THETA_DOT_BOUNDS_DEG),
        "theta_i": np.deg2rad(sim_params.STAGE1_TAN_THETA_I_BOUNDS_DEG),
        "theta_f": np.deg2rad(sim_params.STAGE1_TAN_THETA_F_BOUNDS_DEG),
        "eta": sim_params.STAGE1_BTS_ETA_BOUNDS,
        "a": sim_params.STAGE1_EXP_A_BOUNDS,
        "b": sim_params.STAGE1_EXP_B_BOUNDS,
    }
    names = constant_names()
    return [float(box[k][0]) for k in names], [float(box[k][1]) for k in names]


def planned_meco_time():
    """Planned MECO time [s], the end of the tangent laws' span: that of the nominal
    gravity turn, flown once per environment and kept."""
    key = (ra._PSEUDO_FORCES_THIS_RUN, sim_params.INCLUDE_DRAG, sim_params.INCLUDE_LIFT,
           sim_params.ENABLE_EARTH_ROTATION, sim_params.INCLUDE_PSEUDO_FORCES,
           sim_params.THRUST_1_MODE, sim_params.ISP_1_MODE, sim_params.TIME_TO_START_KICK,
           sim_params.LAUNCH_LATITUDE, sim_params.FAIRING_JETTISON_MODE)
    if key not in _MECO_CACHE:
        if ra._SEGMENTED_ALPHA_HOOK is not None:
            raise RuntimeError("the planned MECO must be known before a hook is installed")
        _, _, t_meco, _, _, crashed = ra.run_stage1(_NOMINAL_KICK)
        if crashed or t_meco is None:
            raise RuntimeError("the nominal gravity turn did not reach MECO")
        _MECO_CACHE[key] = float(t_meco)
    return _MECO_CACHE[key]


def pitch_command(name, gamma_p, c1, t_meco):
    """theta(t) [rad] of the law, as a pure function of time."""
    t_k = float(sim_params.TIME_TO_START_KICK)
    c1 = [float(v) for v in c1]
    names = constant_names(name)
    if len(c1) != len(names):
        raise ValueError(f"{name} takes {len(names)} constants, got {len(c1)}")
    # The guidance modules return alpha = theta - gamma; gamma = 0 leaves theta.
    if name == "cpr":
        clamp = bool(sim_params.CPR_HORIZONTAL_CLAMP)
        # Its own initial pitch when it flies no kick; else the kick's gamma_p.
        theta_0, theta_dot = (c1 if names == _CPR_OWN_PITCH else (gamma_p, c1[0]))
        return lambda t: cpr.cpr_alpha(t, t_k, theta_0, theta_dot, 0.0, clamp_horizontal=clamp)
    if name == "linear_tangent":
        return lambda t: lts.open_loop_alpha(t, t_k, t_meco, 0.0, *c1)
    if name == "bilinear_tangent":
        return lambda t: bts.open_loop_alpha(t, t_k, t_meco, 0.0, *c1)
    if name == "exp_shooting":
        return lambda t: exp_pitch.exp_pitch_alpha(t - t_k, *c1, 0.0)
    raise ValueError(f"{name} commands no pitch")


def pitch_on_grid(name, gamma_p, c1, t):
    """pitch_command's theta [rad] at every time of the array t: vectorised for the two
    tangent laws (the same formulas as their open_loop_tan_pitch), a loop otherwise."""
    t = np.asarray(t, dtype=float)
    if name in ("linear_tangent", "bilinear_tangent"):
        t_k, t_f = float(sim_params.TIME_TO_START_KICK), planned_meco_time()
        sig = (np.clip((t - t_k) / (t_f - t_k), 0.0, 1.0) if t_f > t_k
               else np.zeros_like(t))
        th0, thf = float(c1[0]), float(c1[1])
        if name == "bilinear_tangent":
            k = bts.midpoint_to_kappa(c1[2])
            sig = (1.0 + k) * sig / (1.0 + k * sig)
        return np.arctan(np.tan(th0) + (np.tan(thf) - np.tan(th0)) * sig)
    theta = pitch_command(name, gamma_p, c1, None)
    return np.array([theta(x) for x in t], dtype=float)


def run_stage1(gamma_p, c1=()):
    """ra.run_stage1 at kick gamma_p - pi/2, steered by STAGE1_LAW with constants c1.
    A steered law under STAGE1_STEERED_KICK = False flies no kick, whatever gamma_p is."""
    name = law()
    kick = gamma_p - np.pi / 2.0 if kick_flown() else 0.0
    if name == "gravity_turn":
        if len(c1):
            raise ValueError("a gravity-turn first stage has no constants")
        return ra.run_stage1(kick)
    tangent = name in ("linear_tangent", "bilinear_tangent")
    theta = pitch_command(name, gamma_p, c1, planned_meco_time() if tangent else None)
    ra._SEGMENTED_ALPHA_HOOK = lambda t, state, F_T, Isp: theta(t) - state[3]
    try:
        out = ra.run_stage1(kick)
    finally:
        ra._SEGMENTED_ALPHA_HOOK = None
    if not out[5] and out[2] is None:
        # Stage 1 ended without depleting (velocity ceiling or time horizon): there
        # is no MECO to stage from, so it is not an ascent.
        return out[:5] + (True,)
    return out
