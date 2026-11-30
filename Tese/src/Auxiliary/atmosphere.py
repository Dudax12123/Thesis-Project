"""
ATMOSPHERE MODULE

This module contains functions for calculating atmospheric properties and
aerodynamic forces acting on the rocket during flight.

Functions:
- atmospheric_density: Calculate air density at a given altitude
- ambient_pressure: Calculate ambient static pressure at a given altitude
- speed_of_sound: Calculate speed of sound at a given altitude
- dynamic_pressure: Calculate dynamic pressure at given velocity and altitude
- aero_coefficients: (C_L, C_D) of the drag polar at an angle of attack
- aero_forces: lift and drag forces at a dynamic pressure and angle of attack
"""
import sys
from pathlib import Path

# Add parent directory to path to enable imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
from Auxiliary import rocket_specs as r
from Auxiliary import constants as c


def atmospheric_density(altitude, RHO_0=c.RHO_0, H=c.H):
    """
    Calculate atmospheric density at a given altitude using exponential model.
    
    Parameters:
    -----------
    altitude : float
        Altitude above sea level [m]
    
    Returns:
    --------
    rho : float
        Air density at given altitude [kg/m^3]
    
    Notes:
    ------
    Uses exponential atmospheric model: rho = rho_0 * exp(-h/H)
    where H is the scale height
    """
    rho = RHO_0 * np.exp(-altitude / H)
    return rho

def ambient_pressure(altitude, P_0=c.P_0, H=c.H):
    """
    Calculate ambient static pressure at a given altitude using the same
    exponential model as the density.

    Parameters:
    -----------
    altitude : float
        Altitude above sea level [m]

    Returns:
    --------
    p_a : float
        Ambient static pressure at given altitude [Pa]

    Notes:
    ------
    Uses p = p_0 * exp(-h/H) with the same scale height H as
    atmospheric_density, which is what makes the two mutually consistent: an
    isothermal exponential atmosphere has p and rho decaying identically.
    Supplying a different H here would silently break that consistency.
    """
    p_a = P_0 * np.exp(-altitude / H)
    return p_a

def speed_of_sound(altitude):
    """
    Calculate speed of sound at a given altitude using standard atmosphere model.
    
    Parameters:
    -----------
    altitude : float
        Altitude above sea level [m]
    
    Returns:
    --------
    a : float
        Speed of sound [m/s]
    
    Notes:
    ------
    Uses simplified standard atmosphere model:
    - Below 11 km (troposphere): T = T0 - L*h, where L = 6.5 K/km
    - Above 11 km (lower stratosphere): T = constant = 216.65 K
    - Speed of sound: a = sqrt(gamma * R * T)
    - gamma = 1.4 (specific heat ratio for air)
    - R = 287.05 J/(kg·K) (specific gas constant for air)
    """
    # Constants
    T0 = 288.15  # Sea level temperature [K]
    L = 0.0065   # Temperature lapse rate [K/m]
    gamma = 1.4  # Specific heat ratio for air
    R = 287.05   # Specific gas constant for air [J/(kg·K)]
    h_tropopause = 11000.0  # Tropopause altitude [m]
    T_tropopause = 216.65   # Tropopause temperature [K]
    
    # Calculate temperature based on altitude
    if altitude <= h_tropopause:
        # Troposphere: temperature decreases linearly
        T = T0 - L * altitude
    else:
        # Lower stratosphere: constant temperature
        T = T_tropopause
    
    # Calculate speed of sound
    a = np.sqrt(gamma * R * T)
    
    return a

def dynamic_pressure(velocity, altitude):
    """
    Calculate dynamic pressure (q) at given velocity and altitude.
    
    Parameters:
    -----------
    velocity : float
        Rocket velocity magnitude [m/s]
    altitude : float
        Altitude above sea level [m]
    
    Returns:
    --------
    q : float
        Dynamic pressure [Pa or N/m^2]
    
    Notes:
    ------
    Dynamic pressure: q = 0.5 * rho * v^2
    This is often called "max-q" when at its maximum value during ascent.
    """
    rho = atmospheric_density(altitude)
    q = 0.5 * rho * velocity**2
    return q

def aerothermal_flux(velocity, altitude):
    """
    Calculate aerothermal flux (Phi) at given velocity and altitude.

    Parameters:
    -----------
    velocity : float
        Rocket velocity magnitude [m/s]
    altitude : float
        Altitude above sea level [m]

    Returns:
    --------
    phi : float
        Aerothermal flux [W/m^2]

    Notes:
    ------
    Aerothermal flux: Phi = 0.5 * rho * v^3
    """
    rho = atmospheric_density(altitude)
    phi = 0.5 * rho * velocity**3
    return phi


def aero_coefficients(alpha, include_lift=True, C_D0=None, C_L_ALPHA=None, K_D=None):
    """(C_L, C_D) of the drag polar, thesis Eq. (aero_polar):

        C_L = C_L_ALPHA * alpha,    C_D = C_D0 + K_D * C_L**2,

    alpha [rad] being the angle between thrust and velocity (the guidance
    output). ``include_lift=False`` (INCLUDE_LIFT off) removes the lift and the
    induced drag with it, leaving C_D = C_D0. Constants default to rocket_specs,
    read at call time (never bound as defaults: see CLAUDE.md). Works on scalars
    and arrays."""
    C_D0 = r.C_D0 if C_D0 is None else C_D0
    C_L_ALPHA = r.C_L_ALPHA if C_L_ALPHA is None else C_L_ALPHA
    K_D = r.K_D if K_D is None else K_D
    if not include_lift:
        C_L_ALPHA = 0.0
    C_L = C_L_ALPHA * alpha
    return C_L, C_D0 + K_D * C_L * C_L


def aero_model_label(vehicle=None):
    """The aerodynamic model a vehicle snapshot flies, as a comparable string.

    ``vehicle`` is a manifest's ``vehicle`` block (rocket_specs as JSON); None
    reads rocket_specs now. A snapshot without C_D0 predates the drag polar
    (2026-11-30): it flew a constant C_D and a constant lift that added no drag.
    """
    if vehicle is None:
        vehicle = {"C_D0": r.C_D0, "C_N_ALPHA": r.C_N_ALPHA}
    if "C_D0" in vehicle:
        return "polar C_D0=%r C_N_ALPHA=%r" % (float(vehicle["C_D0"]),
                                                float(vehicle["C_N_ALPHA"]))
    return "constant C_D=%r C_L=%r" % (vehicle.get("C_D"), vehicle.get("C_L"))


def aero_forces(q, alpha, include_lift=True):
    """(F_L, F_D) [N] at dynamic pressure q [Pa] and angle of attack alpha [rad]:
    F = q * C * A, with (C_L, C_D) from aero_coefficients. F_L is signed with
    alpha (positive alpha lifts the velocity vector); F_D is always >= 0."""
    C_L, C_D = aero_coefficients(alpha, include_lift)
    return q * C_L * r.A, q * C_D * r.A



