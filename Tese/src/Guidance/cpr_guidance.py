"""
Constant Pitch Rate (CPR) Guidance

The pitch angle θ is ramped linearly from θ_initial at one constant rate θ_dot
for the whole burn:

    θ_cmd(t) = θ_initial − θ_dot·(t − t_start),    α = θ_cmd − γ

The ramp is not stopped at the local horizontal: the command passes below it
when the rate and the burn length take it there (user, 2026-12-10). Before,
the command was clamped at 0, so a steep rate turned the law into a short
pitch-over followed by a horizontal hold (B_cpr in the Chapter 5 batch: 28.5 s
of ramp, then 243 s held flat, and a burn that could not end pitched down).
``clamp_horizontal=True`` restores that clamp, for re-flying archives flown
before the change (config ``CPR_HORIZONTAL_CLAMP``).

Under the swarm architectures θ_dot is a decision variable; under the legacy
apogee check it is θ_initial / t_go or a manual rate (``CPR_THETA_DOT_MODE``).
"""

import numpy as np


def cpr_alpha(t, t_start, theta_initial, theta_dot, gamma, clamp_horizontal=False):
    """
    Return angle of attack for CPR guidance.

    Parameters
    ----------
    t : float
        Current time [s]
    t_start : float
        Time when CPR guidance began [s]
    theta_initial : float
        Pitch angle at guidance start [rad] (typically π/2)
    theta_dot : float
        Constant pitch rate [rad/s] (positive → decreasing θ)
    gamma : float
        Current flight-path angle from EOM [rad]
    clamp_horizontal : bool
        Hold the command at the local horizontal once the ramp reaches it (the
        law as flown before 2026-12-10). Pass ``sim_params.CPR_HORIZONTAL_CLAMP``.

    Returns
    -------
    float
        Commanded angle of attack α [rad]
    """
    theta_cmd = theta_initial - theta_dot * (t - t_start)
    if clamp_horizontal:
        theta_cmd = max(theta_cmd, 0.0)
    return theta_cmd - gamma
