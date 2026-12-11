"""
Gravity Turn Guidance

Traditional gravity turn guidance with minimal active control.
The rocket naturally follows a trajectory shaped primarily by gravitational forces
after an initial pitch maneuver.

This is the simplest guidance mode - the thrust vector is aligned with the velocity
vector (zero angle of attack), allowing gravity to naturally curve the trajectory.
"""

import numpy as np


def gravity_turn_guidance(t, state, params=None):
    """
    Gravity turn guidance - zero angle of attack.
    
    In gravity turn mode, the rocket maintains zero angle of attack,
    meaning the thrust vector is aligned with the velocity vector.
    The trajectory curves naturally due to gravitational forces.
    
    Parameters:
    -----------
    t : float
        Current time [s]
    state : array
        Current state [s, r, v, gamma, m]
        - s: downtrack [m]
        - r: radius from Earth's center [m]
        - v: velocity magnitude [m/s]
        - gamma: flight path angle [rad]
        - m: current mass [kg]
    params : dict, optional
        Additional parameters (not used in gravity turn)
        
    Returns:
    --------
    alpha : float
        Commanded angle of attack [rad] - always 0.0 for gravity turn
    """
    # Zero angle of attack - thrust aligned with velocity
    alpha = 0.0
    
    return alpha


def gravity_turn_initialization(initial_state, target_altitude):
    """
    Initialize gravity turn guidance parameters.
    
    Gravity turn requires minimal initialization since it's passive guidance.
    This function is provided for consistency with other guidance modes.
    
    Parameters:
    -----------
    initial_state : array
        Initial state when guidance begins [s, r, v, gamma, m]
    target_altitude : float
        Target orbital altitude [m]
        
    Returns:
    --------
    params : dict
        Empty dictionary (no parameters needed for gravity turn)
    """
    return {}


# Earth's gravitational parameter [m^3/s^2], as Auxiliary/constants.MU_EARTH. Kept local so
# this module stays a pure function of its arguments.
_MU_EARTH = 3.986004418e14


def pitch_hold_alpha(theta_hold, gamma, v, r, mu=_MU_EARTH):
    """Angle of attack of the pitch-and-hold kick [rad] (GRAVITY_TURN_KICK = "pitch_hold").

    The thrust is held at pitch ``theta_hold`` while the velocity is above it; once the
    flight-path angle has turned down onto it, alpha = 0 and the gravity turn flies on:

        alpha = min(theta_hold - gamma, 0)      while v < sqrt(mu / r)
        alpha = 0                               otherwise

    The form is stateless, so the release needs no event and nothing is latched out of
    the ODE right-hand side. It equals "hold, then release for good" because, with
    alpha = 0, gamma keeps falling below circular speed: gamma_dot = -(g/v - v/r) cos(gamma)
    < 0 (the planar Coriolis term is two orders smaller at the speeds of a kick). At or
    above circular speed gamma can rise again, and the hold must not come back: hence
    the speed condition. A hold above the velocity (theta_hold > gamma) never releases,
    so only a pitch-down is a kick: the command is then 0.

    Parameters: theta_hold, gamma [rad]; v [m/s]; r [m] from the Earth's centre.
    """
    if v >= np.sqrt(mu / r):
        return 0.0
    return min(float(theta_hold) - float(gamma), 0.0)
