""" ===============================================
    ROCKET ASCENT SIMULATION - COASTING SINGLE BURN
    
    This module simulates rocket trajectory optimization using a
    single-burn coasting strategy for orbital insertion.
=============================================== """

import sys
from pathlib import Path

# Add parent directory to path to enable imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from Auxiliary import atmosphere as atm
from Auxiliary import gravity as grav
from Auxiliary import constants as c
from Auxiliary import earth_rotation as earth_rot
from Input_File import simulation_parameters as sim_params
from Auxiliary import rocket_specs as r
import Guidance.gravity_turn as gravity_turn_guidance
import Guidance.linear_tangent_steering as lts_guidance
import Guidance.bilinear_tangent_steering as bts_guidance
import Guidance.apollo_guidance as apollo_guidance_module
import Guidance.cpr_guidance as cpr_guidance_module
import Guidance.peg_guidance as peg_guidance_mod
import Guidance.peg_guidance_new as peg_new_mod
import Guidance.exp_shooting_guidance as exp_shoot_mod
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

#===================================================
# Global Variables
#===================================================
time_kick_start = None
kick_performed = False
# Set by _run_stage1a_with_kick while it is managing the instantaneous gamma
# jump, so the ODE alpha dispatch (KICK_PROFILE_MODE check) doesn't ALSO
# apply a triangular alpha kick during that window.
_stage1_kick_handled_by_gamma_jump = False
# True while run_stage1() (the PSO-solver Stage-1 runner: pso_coast / direct /
# indirect_pmp) is integrating. CPR's legacy Stage-1 behaviour (no kick, fly
# vertical, then self-activate guidance) is suppressed in this context so CPR
# flies the normal gamma_p kick in Stage 1 and is steered only by the solver in
# Stage 2. Leaving it active here drives a pitch-down during Stage 1 that fights
# the gamma-jump kick and crashes solve_ivp's event bracketing (brentq).
_IN_PSO_STAGE1 = False
# Whether this architecture carries the rotating-frame pseudo-forces, for the
# WHOLE ascent. Set via set_pseudo_forces_for_run() by the driving solver — see
# that function for why it must never be inferred from sim_params.
_PSEUDO_FORCES_THIS_RUN = True
# Optional Stage-1 guidance override for segmented (multi-law) guidance. When the
# segmented_guidance_solver sets this to a callable f(t, state, F_T, Isp) -> alpha
# [rad], rocket_dynamics uses it for the steering angle once the kick is complete
# (so a chosen guidance law can fly DURING Stage 1). None for every existing run,
# so single-law / non-segmented behaviour is completely unchanged.
_SEGMENTED_ALPHA_HOOK = None
# Pitch held by the gravity turn's pitch-and-hold kick (GRAVITY_TURN_KICK = "pitch_hold")
# [rad]: gamma_p, set by _run_stage1a_with_kick at the kick (outside the ODE) and read by
# rocket_dynamics. None when the kick is the gamma jump, before the kick, and for a steered
# Stage 1. Reset by run() and run_stage1().
_STAGE1_HOLD_PITCH = None
main_engine_cutoff = False
second_engine_ignition = False
stage_2_burnt = False
time_main_engine_cutoff = None
second_stage_cutoff = False
flag_falling_single_burn = False
current_kick_angle = 0.0  # Store current kick angle for interrupt functions
time_raise = sim_params.DURATION_INITIAL_KICK / 2.0  # Half-duration for triangular pitch ramp [s]

# For single burn optimization
SINGLE_BURN_FULL_SIMULATION = False
TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = None
# Set by run(): whether its final state is inertial (the "inertial" apogee-check
# coast converts at SECO) or rotating, like every other architecture's. Callers
# read this rather than inferring the frame from the configuration.
FINAL_STATE_INERTIAL = False
# Set by run() in full simulation: the instant of the impulsive circularisation
# at apogee [s], or None.
TIME_CIRCULARISATION = None
# Set by run() under the "rotating" apogee-check coast: the state just after the
# circularisation, which is the insertion. The trajectory runs 1000 s past it,
# and a rotating-frame state that far downrange does not convert to the orbit
# the way the "inertial" coast's last sample does. None otherwise.
STATE_INSERTION = None

# PSO coast mode markers — written by pso_coast_solver.run_pso_coast_full()
# so that event-marker code (plot_state_utils.event_times) can pick them up.
PSO_COAST_ARC2_START_TIME = None   # absolute time when coast arc begins [s]

# Inertial-frame flag: set True after ECEF→ECI transition at SECO
# so that pseudo-forces are no longer applied during coast/orbit phases.
PROPAGATING_IN_INERTIAL_FRAME = False

# Guidance phase flags
atmosphere_exited = False
guidance_phase_active = False
time_atmosphere_exit = None
time_guidance_start = None
last_guidance_update_time = 0.0
guidance_coefficients = [0.0, 0.0, 0.0, 0.0]  # For apollo: [k1, k2, k3, k4]
cpr_theta_dot = None    # [rad/s] constant pitch rate, computed at CPR guidance start
cpr_t_start = None      # [s] time when CPR guidance began
apollo_coefficients_frozen = False  # Flag to indicate if Apollo coefficients are frozen

# Thrust history for plotting
thrust_history = []  # Store thrust values during integration
time_history = []    # Store corresponding time values
apollo_freeze_time = None  # Time when coefficients were frozen (tepoch)
apollo_previous_tgo = None  # Previous Apollo t_go estimate, used as fallback
lts_previous_tgo = None     # Previous t_go for linear/bilinear propellant method (fallback)

# Steering angle history for plotting (guidance phase)
alpha_history = []  # Store steering angles during guidance phase
alpha_time_history = []  # Store corresponding time values for steering angles
theta_history = []       # pitch angle θ = α + γ, recorded every ODE call
theta_time_history = []  # corresponding time values for theta
tgo_history = []    # Store Apollo t_go estimates during guidance phase
tgo_time_history = []  # Store corresponding time values for t_go

# Crash detection
CRASH_DETECTED = False
CRASH_TIME = None

# Pseudo-force acceleration history for plotting
coriolis_mag_history = []      # Store Coriolis acceleration magnitude
centrifugal_mag_history = []   # Store centrifugal acceleration magnitude
cross_heading_counter_force_history = []  # Store lateral counter-force [N]
cross_heading_accel_history = []          # Store cross-heading acceleration [m/s²]

# Fairing jettison state
fairing_jettisoned = False
time_fairing_jettison = None

# PEG guidance state
peg_A       = 0.0
peg_B       = 0.0
peg_T       = None   # burn-time estimate [s]
peg_t_epoch = None   # time of last major-loop update [s]
peg_frozen  = False

# Exponential-shooting guidance state
exp_shoot_a     = None   # coefficient a in θ(t) = a·exp(b·t_rel)
exp_shoot_b     = None   # coefficient b
exp_shoot_epoch = None   # absolute t when (a, b) were computed

# PEG_new guidance state (analytical predictor-corrector)
peg_new_vgo_r     = 0.0
peg_new_vgo_theta = 0.0
peg_new_L0        = 1.0
peg_new_tgo       = None
peg_new_t_lambda  = 0.0
peg_new_lambda_r  = 0.0
peg_new_t_epoch   = None
peg_new_frozen    = False

# Stage 1 Isp linear-ramp state (only active when ISP_1_MODE = "linear")
_isp1_last_update_time = 0.0   # Last time Isp was stepped
_isp1_current = r.ISP_1_SL    # Current Isp value used by the ramp

# Stage 1 Thrust linear-ramp state (only active when THRUST_1_MODE = "linear")
_thrust1_last_update_time = 0.0   # Last time thrust was stepped
_thrust1_current = r.F_THRUST_1_SL  # Current thrust value used by the ramp


def reset_stage1_ramp_state():
    """Reset the Stage-1 linear-ramp state to ignition (sea-level) values.

    Must run at the start of every trajectory. The ramp caches its progress in
    module globals; without this reset they persist across trajectories (PSO
    particle evals, the apogee_check kick search) so the ramp sticks at the
    previous run's near-vacuum end value instead of restarting from sea level.
    Only affects ISP_1_MODE / THRUST_1_MODE == "linear"."""
    global _isp1_last_update_time, _isp1_current
    global _thrust1_last_update_time, _thrust1_current
    _isp1_last_update_time = 0.0
    _isp1_current = r.ISP_1_SL
    _thrust1_last_update_time = 0.0
    _thrust1_current = r.F_THRUST_1_SL

# Earth rotation launch geometry (set in run() and run_stage1()). The ascent is
# planar: the latitude stays LAUNCH_LATITUDE_RAD for the whole flight, and the
# azimuth enters no equation of motion (earth_rot.planar_pseudoforce_rates) -- it
# is reported, and read by the achieved-inclination diagnostic only.
LAUNCH_AZIMUTH = np.deg2rad(90.0)   # Launch azimuth (reporting/diagnostic) [rad]
LAUNCH_AZIMUTH_INERTIAL = np.deg2rad(90.0)  # Geometric azimuth in inertial frame [rad]
LAUNCH_LATITUDE_RAD = 0.0           # Launch-site latitude, held for the whole ascent [rad]
LAUNCH_ROTATION_SPEED = 0.0         # Surface rotation speed at launch latitude [m/s]
AZIMUTH_MODE_USED = "corrected"     # Active azimuth mode used during current run

# The one rotation model the code implements. EARTH_ROTATION_MODEL in
# simulation_parameters is a LABEL, recorded in every manifest and in the PMP
# reference cache key so that runs flown under an earlier model are refused
# rather than reused; it is not a switch, and any other value raises.
_EARTH_ROTATION_MODEL = "launch_site"


def _check_earth_rotation_model():
    model = getattr(sim_params, "EARTH_ROTATION_MODEL", None)
    if model != _EARTH_ROTATION_MODEL:
        raise ValueError(
            "EARTH_ROTATION_MODEL = %r: this code implements only %r (latitude held "
            "at launch, rotation credited as the launch-site speed, never resolved on "
            "the azimuth). Earlier models are reproducible from the git commit their "
            "manifests record." % (model, _EARTH_ROTATION_MODEL))

# Final inclination metrics from the latest run
LAST_ACHIEVED_INCLINATION_DEG = np.nan
LAST_INCLINATION_DRIFT_DEG = np.nan

# Direct-insertion outcome flags, set by direct_pso_solver (COAST_METHOD=="direct", PSO)
LAST_DIRECT_MECO = False              # reached circular velocity (MECO fired)
LAST_DIRECT_INSERTION_REACHED = False # clean insertion (v, γ, alt all within tolerance)

#===================================================
# Interrupt functions for simulation
#===================================================

def interrupt_radius_check(t, y):
    """
    Returns zero if the current radius exceeds the radius of the desired orbit.
    
    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector
        
    Returns:
    --------
    int : 0 if interrupt triggered, 1 otherwise
    """
    margin = 50e3
    r = y[1]
    if r > (sim_params.TARGET_ORBITAL_ALTITUDE + c.R_EARTH + margin):
        if sim_params.INTERRUPTS_PRINT: 
            print("Interrupt Radius Check happened at time ", t)
        return 0
    return 1


def _stage1_burnout_mass():
    """Vehicle mass at which the Stage-1 tank is empty -- the MECO criterion.

    A single expression of it, shared by the event below and by anything that
    reports against it, exactly as _fairing_margin() is shared, so the two
    cannot drift. For the shipped vehicle this is 120270.0 kg once the fairing
    has gone.

    ``fairing_jettisoned`` is read here, but it only ever changes at a segment
    boundary and never inside an ODE right-hand side, so within any one
    solve_ivp call this is a constant -- which is what keeps
    interrupt_main_engine_cutoff a pure function of the state passed in.
    """
    stage1_dry = r.M_STRUCTURE_1 - (r.M_FAIRING if fairing_jettisoned else 0.0)
    return stage1_dry + r.M_STRUCTURE_2 + r.M_PROP_2 + r.M_PAYLOAD


def interrupt_main_engine_cutoff(t, y):
    """Signed Stage-1 propellant remaining, for solve_ivp to root-find.

    Positive while the first stage still has propellant, negative once it is
    dry, computed from the state passed in and setting nothing. Registered with
    direction=-1 so only the downward crossing counts.

    This replaces event_main_engine_cutoff(), which was called from INSIDE
    rocket_dynamics and latched main_engine_cutoff / time_main_engine_cutoff as
    a side effect -- the exact anti-pattern that had already been repaired for
    the payload fairing (see the long note on interrupt_fairing_jettison). MECO
    was simply left behind.

    solve_ivp evaluates the right-hand side at speculative times up to max_step
    (1 s here) beyond the step it goes on to accept, so the latch fired at
    whichever trial sample first showed a dry tank, and thrust then stayed off
    for every later evaluation -- including ones the integrator did accept. At
    mdot_1 ~ 2740 kg/s a sub-step sampling lead is hundreds of kilograms of
    mass. Measured burnout masses scattered from -701 to +235 kg around the
    120270.0 kg they should all share: pmp_baseline burned 459 kg more Stage-1
    propellant than its tank holds, while gt_baseline cut off 179 kg early and
    was handed the difference as free Stage-2 propellant. That is ~936 kg of
    spread across the results matrix, on a quantity no guidance law controls.
    """
    return y[4] - _stage1_burnout_mass()


def interrupt_fairing_jettison(t, y):
    """Signed distance to atmosphere exit, for solve_ivp to root-find.

    Computed from the state passed in, NOT from a module flag, and registered
    with direction=-1 so that only a DOWNWARD crossing counts. Both properties
    are load-bearing, and each fixes a separate bug.

    This used to return 0.0 the moment ``atmosphere_exited`` -- a global that
    rocket_dynamics latched as a side effect -- became True.

    1. solve_ivp calls the RHS at speculative times well beyond the step it
       eventually accepts, so that latch was being thrown from trial evaluations
       at times the trajectory had not yet reached. The instantaneous kick then
       splits Stage 1A into two solve_ivp calls (see _run_stage1a_with_kick), so
       by the time the second one began at T+7.5 s the flag was already True and
       the event fired on its very first evaluation.
    2. "q below threshold" is true TWICE in a flight: briefly after lift-off
       while the vehicle is still slow, and again for good once it has climbed
       out of the air. Only the second is atmosphere exit.

    Together those jettisoned the payload fairing at T+7.5 s at 144 m altitude,
    with q at 923 Pa against a 1000 Pa threshold -- 8% of margin was all that
    separated the two cases, which is why it survived so long. The vehicle then
    flew its entire max-q phase, peaking 38-52x the threshold, without a fairing.

    A pure function of state fixes (1): no ordering, no side effects, and
    solve_ivp brackets the true crossing itself. direction=-1 fixes (2): the
    early upward crossing is ignored and only the fall-off at the top of the
    atmosphere fires.
    """
    if fairing_jettisoned:
        return 1.0
    return _fairing_margin(y)


def _fairing_criterion():
    """Which quantity decides the jettison, after both switches are applied.

    FAIRING_JETTISON_MODE picks the rule; INCLUDE_DRAG=False overrides it to the
    altitude marker, because the q and aerothermal criteria are meaningless
    without air. (That path never actually jettisons -- a no-atmosphere run
    launches without the fairing at all -- but the criterion must still be
    well defined for anything that asks.)
    """
    if not sim_params.INCLUDE_DRAG:
        return "altitude"
    if getattr(sim_params, "FAIRING_JETTISON_MODE", "altitude") == "altitude":
        return "altitude"
    return sim_params.ATMOSPHERE_EXIT_METHOD


def _fairing_margin(y):
    """Signed distance to jettison: positive before, negative after.

    A single expression of the criterion, shared by the solve_ivp event on the
    legacy path and by shed_fairing_if_due() on the PSO paths, so the two cannot
    drift. Sign convention is "positive while the fairing is still needed", so
    the event crosses DOWNWARD through zero exactly once.
    """
    alt = y[1] - c.R_EARTH
    criterion = _fairing_criterion()
    if criterion == "altitude":
        return sim_params.ALT_NO_ATMOSPHERE - alt
    if criterion == "aerothermal_flux":
        return atm.aerothermal_flux(y[2], alt) - sim_params.AEROTHERMAL_FLUX_THRESHOLD
    return atm.dynamic_pressure(y[2], alt) - sim_params.DYNAMIC_PRESSURE_THRESHOLD


def shed_fairing_if_due(t, state):
    """Drop the fairing at a Stage-2 arc boundary if it is due and still attached.

    The PSO architectures need this and the legacy path does not. run_stage1()
    hands Stage 2 a state that still INCLUDES the fairing (only
    M_STRUCTURE_1 - M_FAIRING comes off at separation, see the note there), and
    the PSO Stage-2 propagations carry no jettison event of their own -- their
    inner loop runs thousands of trajectories, so a root-found event on every
    arc would be paid tens of millions of times for a discontinuity that, under
    the default altitude criterion, has already happened during Stage 1. Before
    this existed, a trajectory that staged below the criterion simply carried
    1900 kg of dead mass to orbit for ever.

    Called only at arc boundaries, never from an ODE right-hand side: solve_ivp
    evaluates the RHS at speculative times, and latching a discontinuity there is
    the exact bug that jettisoned the fairing at T+7.5 s.

    Accuracy: exact whenever the criterion was met before staging. Under
    ALT_NO_ATMOSPHERE = 65 km that is not every trajectory: six reported cases of
    the results matrix reach MECO at 60.6-66.3 km. A trajectory that stages lower
    sheds at ignition if the pre-ignition coast has crossed by then, and otherwise
    at the crossing itself, inside the arc: the pso_coast, direct and indirect
    solvers fly every post-ignition arc through solve_shedding_fairing() (below).
    The segmented and reference_track solvers still shed at their two boundaries
    only.

    Returns the state, with M_FAIRING removed from element 4 if it fired. Works
    on the 5-element physical state and on the indirect solver's 8-element
    augmented state alike, since mass is element 4 in both.
    """
    global fairing_jettisoned, time_fairing_jettison
    global atmosphere_exited, time_atmosphere_exit

    if fairing_jettisoned or _fairing_margin(state) > 0.0:
        return state
    state = np.asarray(state, dtype=float).copy()
    state[4] -= r.M_FAIRING
    fairing_jettisoned = True
    time_fairing_jettison = float(t)
    atmosphere_exited = True
    time_atmosphere_exit = float(t)
    if sim_params.EVENTS_PRINT:
        print(f"Fairing jettisoned at t = {float(t):.1f} s (Stage-2 arc boundary)")
    return state


def _fairing_crossing(t, y, *args):
    return _fairing_margin(y)


_fairing_crossing.terminal = True
_fairing_crossing.direction = -1


def solve_shedding_fairing(solve, t_span, y0, t_eval=None, events=None, **kwargs):
    """``solve(t_span, y0, t_eval=..., events=..., **kwargs)`` for one Stage-2 arc,
    with the fairing dropped where the arc crosses the jettison criterion.

    shed_fairing_if_due() alone sheds only at the boundaries its callers name, and
    the PSO solvers named Stage-2 start and ignition only: a trajectory still below
    the criterion at ignition carried the fairing to orbit, and its final mass,
    read as propellant left, was 1900 kg too high (found 2026-12-06). Here the
    crossing is a root-found terminal event (signed function of the state, as for
    every event), the fairing comes off at the root, and the arc goes on from there.

    The event is added only while the fairing is still attached, so every
    trajectory that shed it in Stage 1 integrates exactly as before. ``solve`` is
    solve_ivp or a wrapper with its signature (solve_guided_arc's ``fun`` and ``gs``
    bound). The result carries ``t``, ``y``, the caller's ``t_events``/``y_events``
    (the crossing is not one of them), ``status``, ``message`` and ``nfev``.
    """
    y0 = shed_fairing_if_due(t_span[0], y0)
    if fairing_jettisoned:
        return solve(t_span, y0, t_eval=t_eval, events=events, **kwargs)

    from scipy.optimize import OptimizeResult
    own = [] if events is None else list(events) if isinstance(events, (list, tuple)) \
        else [events]
    n = len(own)
    sol1 = solve(t_span, y0, t_eval=t_eval, events=own + [_fairing_crossing], **kwargs)
    crossed = len(sol1.t_events[n]) > 0 and not any(len(e) for e in sol1.t_events[:n])
    if not crossed:
        sol1.t_events, sol1.y_events = list(sol1.t_events[:n]), list(sol1.y_events[:n])
        return sol1
    tc = float(sol1.t_events[n][0])
    yc = shed_fairing_if_due(tc, np.asarray(sol1.y_events[n][0], dtype=float))
    if not fairing_jettisoned:          # the root sat a hair short of the criterion
        yc = np.asarray(yc, dtype=float).copy()
        yc[4] -= r.M_FAIRING
        _mark_fairing_jettisoned(tc)
    te2 = None if t_eval is None else np.asarray(t_eval, dtype=float)[
        np.asarray(t_eval, dtype=float) > tc]
    sol2 = solve((tc, t_span[1]), yc, t_eval=te2, events=events, **kwargs)
    t1 = sol1.t if t_eval is not None else sol1.t[:-1]      # no doubled root sample
    y1 = sol1.y if t_eval is not None else sol1.y[:, :-1]
    return OptimizeResult(
        t=np.concatenate([t1, sol2.t]), y=np.concatenate([y1, sol2.y], axis=1),
        t_events=list(sol2.t_events) if sol2.t_events is not None else [],
        y_events=list(sol2.y_events) if sol2.y_events is not None else [],
        status=sol2.status, message=sol2.message, success=sol2.success,
        nfev=int(sol1.nfev) + int(sol2.nfev))


def _mark_fairing_jettisoned(t):
    global fairing_jettisoned, time_fairing_jettison
    global atmosphere_exited, time_atmosphere_exit
    fairing_jettisoned = True
    time_fairing_jettison = float(t)
    atmosphere_exited = True
    time_atmosphere_exit = float(t)


def interrupt_stage_2_burnt(t, y):
    """
    Returns zero if the second stage is fully burnt.

    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector

    Returns:
    --------
    int : 0 if interrupt triggered, 1 otherwise
    """
    m = y[4]
    fairing_correction = r.M_FAIRING if not fairing_jettisoned else 0.0
    if m <= (r.M_PAYLOAD + r.M_STRUCTURE_2 + fairing_correction):
        if sim_params.INTERRUPTS_PRINT:
            print("Interrupt Stage 2 Burnt happened at time ", t)
        return 0
    return 1


def interrupt_ground_collision(t, y):
    """
    Returns zero if the current radius is below Earth's radius.
    
    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector
        
    Returns:
    --------
    int : 0 if interrupt triggered, 1 otherwise
    """
    r_val = y[1]
    if r_val < c.R_EARTH - 1e3:
        if sim_params.INTERRUPTS_PRINT:
            print("Interrupt Earth Collision happened at time ", t)
        return 0
    return 1


def interrupt_velocity_exceeded(t, y):
    """
    Returns zero if the current velocity exceeds the velocity of the desired orbit.
    
    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector
        
    Returns:
    --------
    float : Difference between current and desired velocity
    """
    r_val = y[1]
    v = y[2]
    gamma = y[3]
    r_desired = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    v_desired = np.sqrt(c.MU_EARTH / r_desired)

    if sim_params.ENABLE_EARTH_ROTATION:
        v_inertial, _ = earth_rot.ecef_to_eci_velocity(v, gamma, LAUNCH_LATITUDE_RAD, r_val)
        return v_inertial - v_desired

    return v - v_desired


def interrupt_kick_time(t, y):
    """Terminal event that fires the instant t reaches TIME_TO_START_KICK.

    Triggers the instantaneous pitch-over (γ jump) outside the ODE RHS.
    Once `kick_performed` is True, this event becomes inactive so it never
    fires twice during a single trajectory.
    """
    if kick_performed:
        return 1.0
    return t - sim_params.TIME_TO_START_KICK


def _apogee_check_inertial_state(v, gamma, lat, r_val):
    """Inertial (v, gamma) of a ground-relative state, for apogee_check's apogee.

    Under APOGEE_CHECK_COAST_FRAME = "rotating" the angle is rotated with the vector
    (earth_rot.rotating_to_inertial_planar), so the Kepler apogee of the state is the
    apoapsis the rotating-frame coast reaches, to the integrator's tolerance
    (dev-notes/exact_conversion_check.py: 0.0 m at every sampled instant).
    Under "inertial" it is ecef_to_eci_velocity, which keeps gamma, unchanged.
    """
    if not sim_params.ENABLE_EARTH_ROTATION:
        return v, gamma
    if getattr(sim_params, "APOGEE_CHECK_COAST_FRAME", "inertial") == "rotating":
        return earth_rot.rotating_to_inertial_planar(v, gamma, lat, r_val)
    return earth_rot.ecef_to_eci_velocity(v, gamma, lat, r_val)


def interrupt_single_burn_traj(t, y):
    """
    Checks if the current apogee matches the desired altitude if the rocket 
    would stop burning at the current time stamp.
    Only performed once above the atmosphere.
    
    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector
        
    Returns:
    --------
    float : Difference between apogee and target altitude
    """
    r_val = y[1]
    v = y[2]
    gamma = y[3]
    lat = LAUNCH_LATITUDE_RAD   # launch-latitude convention, consistent with the SECO conversion
    alt = r_val - c.R_EARTH

    if alt < sim_params.ALT_NO_ATMOSPHERE:
        return 1
    else:
        v, gamma = _apogee_check_inertial_state(v, gamma, lat, r_val)

        # Compute current orbital elements
        a, e, r_apo, r_peri, _ = get_orbital_elements(r_val, v, gamma)

        diff = r_apo - (sim_params.TARGET_ORBITAL_ALTITUDE + c.R_EARTH)
        
        return diff
    

def interrupt_horizontal_check(t, y):
    """
    Checks if the rocket reached horizontal flight direction.
    
    Parameters:
    -----------
    t : float
        Current time since launch [s]
    y : array
        Current state vector
        
    Returns:
    --------
    int : 0 if interrupt triggered, 1 otherwise
    """
    gamma = y[3]
    r_val = y[1]
    alt = r_val - c.R_EARTH
    epsilon = np.deg2rad(0.01)
    
    # Only trigger near the target altitude to prevent false firing during the
    # coast between stage-1 separation and stage-2 ignition (where gamma
    # naturally crosses zero on the parabolic arc at low altitude).
    if gamma < epsilon:
        if sim_params.INTERRUPTS_PRINT:
            print("Interrupt Horizontal Flight Direction happened at time ", t)
        return 0
    return 1


def interrupt_direct_insertion(t, y):
    """
    Direct-insertion clean-insertion check (COAST_METHOD == "direct").

    NOT a terminal trigger — MECO is fired by interrupt_velocity_exceeded the
    instant inertial velocity reaches circular √(μ/r_target).  This function is
    evaluated once in run() at that cutoff state to grade insertion quality:
    it returns max of the three signed margins (inertial velocity vs circular,
    |flight-path angle|, |alt − target|), which is ≤ 0 iff all three are within
    tolerance — i.e. a clean insertion.  With the velocity-MECO trigger the
    velocity margin is satisfied by construction, so this effectively gates on
    the flight-path-angle and altitude errors.  Earth rotation is accounted for
    by converting the velocity to inertial (launch-latitude convention, SECO).
    """
    r_val = y[1]
    v = y[2]
    gamma = y[3]
    alt = r_val - c.R_EARTH
    r_target = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    v_circular = np.sqrt(c.MU_EARTH / r_target)

    if sim_params.ENABLE_EARTH_ROTATION:
        v_inertial, gamma_inertial = earth_rot.ecef_to_eci_velocity(
            v, gamma, LAUNCH_LATITUDE_RAD, r_val)
    else:
        v_inertial, gamma_inertial = v, gamma

    # Normalised errors (in units of their tolerance) so the three are comparable
    # and the returned margin grades insertion quality smoothly: ≤ 0 ⇔ all three
    # within tolerance (clean insertion); > 0 grows with the worst-violated term,
    # giving the kick optimiser a gradient toward the best achievable insertion.
    v_err = abs(v_inertial - v_circular) / sim_params.DIRECT_INSERTION_VELOCITY_TOL_MS
    g_err = abs(gamma_inertial) / np.deg2rad(sim_params.DIRECT_INSERTION_FPA_TOL_DEG)
    a_err = abs(alt - sim_params.TARGET_ORBITAL_ALTITUDE) / (sim_params.DIRECT_INSERTION_ALTITUDE_TOL_KM * 1e3)

    return max(v_err, g_err, a_err) - 1.0

    
#===================================================
# Event functions
#===================================================

# event_main_engine_cutoff() used to live here. It was called from inside
# rocket_dynamics and latched main_engine_cutoff/time_main_engine_cutoff from
# whatever time solve_ivp happened to sample. It is now
# interrupt_main_engine_cutoff, root-found as a terminal event on the Stage-1
# burn and assigned at the segment boundary in _fly_stage1().


def event_second_engine_ignition(t):
    """
    Triggers second stage engine ignition.

    STILL LATCHED FROM THE ODE RIGHT-HAND SIDE, and so still able to light the
    second stage up to max_step (1 s) early -- the same defect
    interrupt_main_engine_cutoff was written to remove. It is left in place
    because its blast radius is far smaller: this is a comparison against a
    planned time rather than against an integrated state, and it is reached
    only on the legacy apogee_check path. Every PSO architecture ignites at an
    explicit _T_IGNITION_DELAY offset computed in Python, never here. Fixing it
    means splitting the Stage-2 propagation at t_meco + TIME_SECOND_ENGINE_IGNITION
    the way _fly_stage1() splits Stage 1 at MECO.

    Parameters:
    -----------
    t : float
        Current time since launch [s]
    """
    global time_main_engine_cutoff, second_engine_ignition
    
    if t >= (r.TIME_SECOND_ENGINE_IGNITION + time_main_engine_cutoff):
        if not second_engine_ignition:
            second_engine_ignition = True
            
            if sim_params.EVENTS_PRINT:
                print("Second engine ignited at t = ", t)
        
    return

#---------------------------------------------------
# Stage-1 burn event list.
#
# Shared by every Stage-1 burn segment -- Stage 1A, the post-fairing Stage 1B,
# and the kick-split halves inside _run_stage1a_with_kick -- so t_events
# indexing is identical everywhere and no segment can silently be flown with a
# different set of terminal conditions from its neighbour.
#---------------------------------------------------
STAGE1_BURN_EVENTS = [interrupt_fairing_jettison, interrupt_ground_collision,
                      interrupt_velocity_exceeded, interrupt_main_engine_cutoff]
EV_FAIRING, EV_CRASH, EV_VELOCITY, EV_MECO = range(4)


#===================================================
# Utility Functions
#===================================================

def cartesian_coordinates(h, s):
    """
    Convert altitude and downtrack to Cartesian coordinates.
    
    Parameters:
    -----------
    h : float
        Altitude above Earth's surface [m]
    s : float
        Downtrack distance [m]
        
    Returns:
    --------
    x, y : float
        Cartesian coordinates [m]
    """
    theta = s / c.R_EARTH
    y = (h + c.R_EARTH) * np.cos(theta)
    x = (h + c.R_EARTH) * np.sin(theta)
    
    return x, y


def set_pseudo_forces_for_run(enabled):
    """Declare whether this architecture carries the rotating-frame pseudo-forces.

    Pseudo-forces are all-or-nothing per architecture: a trajectory must not be
    integrated under one force model before staging and a different one after
    it. One switch therefore governs the WHOLE ascent, Stage 1 and Stage 2
    alike, and the driving solver sets it:

        run()                       -> True   (apogee_check)
        pso_coast_solver            -> True
        direct_pso_solver           -> True
        segmented_guidance_solver   -> True   (set per trajectory, see below)
        indirect_pso_solver         -> INDIRECT_PMP_STAGE1_PSEUDO_FORCES (True):
                                       Stage 1 carries them, and so does Stage 2
                                       under the default INDIRECT_PMP_STAGE2_FRAME
                                       = "rotating_pseudo_forces" (its own ODE adds
                                       the same terms); the "inertial" form has no
                                       such term; the legacy "rotating" form is
                                       pseudo-force-free and refuses the mix

    ``indirect_pmp``'s costate ODEs are -(dH/dx)^T of the drag-free, rotation-
    free EOM. Since 2026-09-16 its Stage-2 STATE equations carry the terms like
    every other architecture while the costate equations stay as published: the
    omitted partials are at most 0.3 % of the retained ones along the arc, and
    dH/ds, which would make lambda_s a fourth costate, is identically zero since the
    latitude is held at launch (tests/test_pmp_stage1_pseudo_forces.py measures
    both). The inertial form flown between 2026-09-13 and 2026-09-16 is the
    published formulation to the letter; since 2026-10-05 the terms credit the same
    launch-site speed it does, and the two are exact counterparts.
    indirect_pso_solver._stage1_pseudo_forces() refuses any pairing that would
    integrate one force model before staging and another after it.

    MUST be set explicitly by the caller and NEVER inferred from sim_params:
    building the segmented PMP reference runs the *indirect* solver
    (segment_reference.py -> ips.run_pso_optimization), so a config-derived gate
    would mislabel the reference build as segmented. For the same reason the
    segmented solver sets the flag per trajectory rather than once at entry —
    its reference build runs first and legitimately leaves the flag False.
    """
    global _PSEUDO_FORCES_THIS_RUN
    _PSEUDO_FORCES_THIS_RUN = bool(enabled)


def _pseudo_forces_active():
    """True when Coriolis/centrifugal should be added to the rotating-frame EOM.

    Combines the architecture switch above with the config gates and with
    PROPAGATING_IN_INERTIAL_FRAME, which correctly suppresses the terms on the
    final ballistic coast once the state has been converted to the inertial
    frame.
    """
    return (sim_params.ENABLE_EARTH_ROTATION
            and sim_params.INCLUDE_PSEUDO_FORCES
            and _PSEUDO_FORCES_THIS_RUN
            and not PROPAGATING_IN_INERTIAL_FRAME)


def append_latitude_row(data):
    """Append a latitude row to a [5, N] trajectory array, for plotting only.

    The ascent is planar and the latitude is held at its launch value for the
    whole flight (see rocket_dynamics), so the row is LAUNCH_LATITUDE_RAD
    throughout. It is kept because the plot suite and the archive read
    ``data[5]`` (Plots/plot_state_utils.py). Returns the array unchanged when a
    sixth row is already present or Earth rotation is disabled.
    """
    data = np.asarray(data, dtype=float)
    if data.ndim != 2 or data.shape[0] != 5 or not sim_params.ENABLE_EARTH_ROTATION:
        return data
    return np.vstack([data, np.full(data.shape[1], LAUNCH_LATITUDE_RAD)])


def pseudo_force_diagnostics(v, gamma, r_val):
    """Cross-plane acceleration and the Coriolis and centrifugal magnitudes [m/s^2],
    at the launch azimuth.

    The flown in-plane terms are those of a due-east flight
    (earth_rot.planar_pseudoforce_rates), which is what the launch-site credit
    agrees with. The diagnostics describe the vehicle on its actual heading, the
    launch azimuth, as every reported heading does (decision 2026-10-08): the
    cross-plane component there is what the planar model omits and an actuator
    would have to cancel.
    """
    _, _, _, a_cross, coriolis, centrifugal = earth_rot.rotating_frame_pseudoforce_rates(
        v, gamma, LAUNCH_AZIMUTH, LAUNCH_LATITUDE_RAD, r_val)
    return a_cross, coriolis, centrifugal


def cross_heading_channels_on_grid(time, data):
    """Recompute the cross-heading counter-force / acceleration on the output grid.

    ``cross_heading_counter_force_history`` and ``cross_heading_accel_history`` are
    appended INSIDE the EOM derivative (at ODE right-hand-side cadence), so their
    length never matches the dense plotting grid ``time`` — plotting them together
    crashes (x/y first-dimension mismatch). The counter-force is a pure function of
    state (``m*|a_cross|``), so recompute it on the ``(time, data)`` grid instead:
    length ``len(time)`` by construction, mirroring the EOM's own convention
    (``earth_rot.planar_pseudoforce_rates`` at ``LAUNCH_LATITUDE_RAD``).

    Parameters
    ----------
    time : ndarray            Output time grid (only its length matters here).
    data : ndarray (5 x N)    State rows ``[s, r, v, gamma, m]``.

    Returns
    -------
    force_grid : ndarray (N,)  Counter-force ``m*|a_cross|`` [N].
    accel_grid : ndarray (N,)  ``|a_cross|`` [m/s^2].
    """
    force_grid, accel_grid, _, _ = pseudo_force_channels_on_grid(time, data)
    return force_grid, accel_grid


def pseudo_force_channels_on_grid(time, data):
    """All four pseudo-force diagnostic channels, on the output grid.

    Same rationale as :func:`cross_heading_channels_on_grid`: these quantities are
    pure functions of state, so recomputing them on the dense ``(time, data)`` grid
    is both cheaper and safer than appending from the ODE right-hand side — the
    latter would grow per-particle history inside the PSO inner loop and would not
    match the plotting grid anyway.

    Returns
    -------
    force_grid, accel_grid : ndarray (N,)  cross-heading counter-force / accel.
    coriolis_grid          : ndarray (N,)  |a_Coriolis| [m/s^2].
    centrifugal_grid       : ndarray (N,)  |a_centrifugal| [m/s^2].
    """
    n = data.shape[1]
    force_grid = np.zeros(n)
    accel_grid = np.zeros(n)
    coriolis_grid = np.zeros(n)
    centrifugal_grid = np.zeros(n)

    # Same gate the EOM uses, so the diagnostics are zero exactly where the terms
    # are not applied (notably the whole of an indirect_pmp run).
    if not _pseudo_forces_active():
        return force_grid, accel_grid, coriolis_grid, centrifugal_grid

    for i in range(n):
        s_i, r_i, v_i, g_i, m_i = (data[0, i], data[1, i], data[2, i],
                                   data[3, i], data[4, i])
        a_cross_i, cor_i, cen_i = pseudo_force_diagnostics(v_i, g_i, r_i)
        accel_grid[i] = abs(a_cross_i)
        force_grid[i] = m_i * abs(a_cross_i)
        coriolis_grid[i] = cor_i
        centrifugal_grid[i] = cen_i

    return force_grid, accel_grid, coriolis_grid, centrifugal_grid


def get_orbital_elements(r_val, v_inertial, gamma_inertial, mu=c.MU_EARTH):
    """
    Computes the orbital parameters given the input state.
    
    Note: Velocity and gamma should be relative to the inertial (ECI) 
    reference frame, not the ECEF frame.
    
    Parameters:
    -----------
    r_val : float
        Radial distance to Earth's center [m]
    v_inertial : float
        Velocity relative to ECI frame [m/s]
    gamma_inertial : float
        Flight path angle relative to ECI frame [rad]
    mu : float, optional
        Gravitational parameter [m^3/s^2]
    
    Returns:
    --------
    a : float
        Semi-major axis [m]
    e : float
        Eccentricity [-]
    r_apo : float
        Apoapsis radius [m]
    r_peri : float
        Periapsis radius [m]
    orbit_period : float
        Period of the orbit [s]
    """
    a = (mu * r_val) / ((2 * mu) - (r_val * v_inertial**2))
    # The radicand is exactly zero for a circular orbit, so for a near-circular one
    # it is ~1e-16 of either sign and rounding decides which. Negative gave e = NaN,
    # which propagated into the periapsis and made the Chapter 6 loader read the case
    # as suborbital (gt_sea_level_engine, 2026-09-18, inserting at 500.00 km with a
    # true e ~ 1e-8). Clamping changes no physics: it only stops a negative zero.
    e = max(0.0, 1 - (r_val * v_inertial * np.cos(gamma_inertial))**2 / (mu * a))**0.5
    r_apo = a * (1 + e)
    r_peri = a * (1 - e)
    orbit_period = 2 * np.pi * (np.pow(a, 1.5)) / (np.pow(mu, 0.5))
    
    return a, e, r_apo, r_peri, orbit_period


def get_inertial_state_components(r_val, v_ecef, gamma_ecef, lat_rad):
    """
    Return velocity and flight-path angle in ECI frame.

    Parameters:
    -----------
    r_val : float
        Radial distance to Earth's center [m]
    v_ecef : float
        Velocity in rotating frame [m/s]
    gamma_ecef : float
        Flight-path angle in rotating frame [rad]
    lat_rad : float
        Current latitude [rad]
    

    Returns:
    --------
    v_eci : float
        Inertial velocity [m/s]
    gamma_eci : float
        Inertial flight-path angle [rad]
    """
    if sim_params.ENABLE_EARTH_ROTATION==True:

        return earth_rot.ecef_to_eci_velocity(v_ecef, gamma_ecef, lat_rad, r_val)
    return v_ecef, gamma_ecef


def _v_circular_rotating(r_target):
    """Rotating-frame circular target velocity (Tactic B), matching
    pso_coast_solver._v_circular_rotating so apollo/peg/peg_new guidance laws
    target the same rotating-frame velocity in both run paths."""
    return earth_rot.v_circular_rotating(r_target, LAUNCH_LATITUDE_RAD, sim_params.ENABLE_EARTH_ROTATION)


def _state_with_lat(state):
    """Append launch latitude as state[5] for apollo's rotating-frame target
    velocity, matching pso_coast_solver._state_with_lat."""
    return earth_rot.append_latitude(state, LAUNCH_LATITUDE_RAD, sim_params.ENABLE_EARTH_ROTATION)


def _ambient_pressure_for_run(alt):
    """Ambient pressure the vehicle is actually flying through [Pa].

    INCLUDE_DRAG is the master no-atmosphere switch: when it is False there is no
    air, so there is no back-pressure on the nozzle either. Evaluating
    p_0*exp(-h/H) regardless would make Stage 1 pay an over-expansion penalty to
    an atmosphere the configuration has removed, and would have
    Auxiliary/losses.py report a pressure loss in a declared vacuum.

    With no atmosphere the two "pressure" modes therefore collapse onto the
    vacuum thrust and vacuum Isp, which is the physically correct limit.
    """
    if not sim_params.INCLUDE_DRAG:
        return 0.0
    return atm.ambient_pressure(alt)


def _get_stage1_isp(t, alt=None):
    """
    Returns the effective stage-1 Isp based on the ISP_1_MODE setting in simulation_parameters.

    Modes
    -----
    "sea_level"  : constant ISP_1_SL throughout stage 1
    "vacuum"     : constant ISP_1_VAC throughout stage 1
    "average"    : constant average of ISP_1_SL and ISP_1_VAC
    "linear"     : ramps from ISP_1_SL at t=0 to ISP_1_VAC at estimated stage-1 burnout,
                   updated in discrete steps of ISP_1_LINEAR_UPDATE_RATE seconds
    "pressure"   : Isp(h) = ISP_1_VAC - p_a(h)/p_0 * (ISP_1_VAC - ISP_1_SL), the altitude
                   twin of THRUST_1_MODE = "pressure". It reproduces both published
                   endpoints exactly and, like the thrust mode, is a function of altitude
                   rather than of time, so it holds no ramp state. With INCLUDE_DRAG=False
                   it collapses onto ISP_1_VAC — see _ambient_pressure_for_run.

    Pair it with THRUST_1_MODE = "pressure": the two describe the same nozzle. Scaling the
    thrust up with altitude while holding Isp at its sea-level value would raise the implied
    mass flow F/(Isp*g0) above the physical one, burning stage-1 propellant too quickly.

    ``alt`` is required by "pressure" only, and is deliberately not defaulted — see
    _get_stage1_thrust for why a silent sea-level fallback is the wrong failure mode.
    """
    global _isp1_last_update_time, _isp1_current

    mode = sim_params.ISP_1_MODE

    if mode == "pressure":
        if alt is None:
            raise ValueError(
                'ISP_1_MODE="pressure" needs the current altitude, but this call site '
                'did not supply one. Pass alt through thrust_Isp(t, alt).')
        p_ratio = _ambient_pressure_for_run(alt) / c.P_0
        return r.ISP_1_VAC - p_ratio * (r.ISP_1_VAC - r.ISP_1_SL)

    if mode == "sea_level":
        return r.ISP_1_SL

    if mode == "vacuum":
        return r.ISP_1_VAC

    if mode == "average":
        return (r.ISP_1_SL + r.ISP_1_VAC) / 2.0

    if mode == "linear":
        # Estimated stage-1 burnout time (using sea-level mdot as reference)
        mdot_sl = r.F_THRUST_1_SL / (r.ISP_1_SL * c.G_0)
        t_burnout = r.M_PROP_1 / mdot_sl

        # Only update Isp at the requested step interval
        if t - _isp1_last_update_time >= sim_params.ISP_1_LINEAR_UPDATE_RATE:
            frac = min(t / t_burnout, 1.0)
            _isp1_current = r.ISP_1_SL + frac * (r.ISP_1_VAC - r.ISP_1_SL)
            _isp1_last_update_time = t

        return _isp1_current

    # Fallback
    return r.ISP_1_SL


def _get_stage1_thrust(t, alt=None):
    """
    Returns the effective stage-1 thrust based on the THRUST_1_MODE setting in simulation_parameters.

    Modes
    -----
    "sea_level"  : constant F_THRUST_1_SL throughout stage 1
    "vacuum"     : constant F_THRUST_1_VAC throughout stage 1
    "average"    : constant average of F_THRUST_1_SL and F_THRUST_1_VAC
    "linear"     : ramps from F_THRUST_1_SL at t=0 to F_THRUST_1_VAC at estimated stage-1 burnout,
                   updated in discrete steps of THRUST_1_LINEAR_UPDATE_RATE seconds
    "pressure"   : F(h) = F_VAC - p_a(h)*A_E, the ambient-pressure thrust deficit of a
                   fixed-geometry nozzle. Unlike "linear" this is a function of altitude, not
                   of time, so it holds no ramp state and needs no per-trajectory reset. It is
                   also the only mode for which the pressure loss of Auxiliary/losses.py is
                   meaningful: the other four fly a thrust history that does not depend on the
                   ambient pressure, so there is no deficit to integrate.
                   With INCLUDE_DRAG=False it collapses onto F_VAC — see
                   _ambient_pressure_for_run.

    ``alt`` is required by "pressure" only. It is deliberately not defaulted to sea level:
    a missed call site would then silently fly the wrong thrust for the whole atmospheric arc,
    which is exactly the class of bug the shared-force-model rule exists to prevent.
    """
    global _thrust1_last_update_time, _thrust1_current

    mode = sim_params.THRUST_1_MODE

    if mode == "pressure":
        if alt is None:
            raise ValueError(
                'THRUST_1_MODE="pressure" needs the current altitude, but this call site '
                'did not supply one. Pass alt through thrust_Isp(t, alt).')
        return r.F_THRUST_1_VAC - _ambient_pressure_for_run(alt) * r.A_E

    if mode == "sea_level":
        return r.F_THRUST_1_SL

    if mode == "vacuum":
        return r.F_THRUST_1_VAC

    if mode == "average":
        return (r.F_THRUST_1_SL + r.F_THRUST_1_VAC) / 2.0

    if mode == "linear":
        # Estimated stage-1 burnout time (using sea-level mdot as reference)
        mdot_sl = r.F_THRUST_1_SL / (r.ISP_1_SL * c.G_0)
        t_burnout = r.M_PROP_1 / mdot_sl

        # Only update thrust at the requested step interval
        if t - _thrust1_last_update_time >= sim_params.THRUST_1_LINEAR_UPDATE_RATE:
            frac = min(t / t_burnout, 1.0)
            _thrust1_current = r.F_THRUST_1_SL + frac * (r.F_THRUST_1_VAC - r.F_THRUST_1_SL)
            _thrust1_last_update_time = t

        return _thrust1_current

    # Fallback
    return r.F_THRUST_1_SL


def stage2_thrust_isp(thrust, Isp, alt):
    """Flown Stage-2 (F_T, Isp) for an engine rated ``thrust`` (0 when off) in vacuum.

    THRUST_2_MODE = "vacuum" returns the two unchanged. "pressure" applies the
    nozzle deficit of THRUST_1_MODE = "pressure", F = F_VAC - p_a(h)*A_E_2, with the
    mass flow held at its vacuum value: Isp falls by the same factor as the thrust,
    so the propellant, and every burn duration computed from it, is unchanged.
    Shared by every Stage-2 kernel (legacy, pso_coast, indirect PMP)."""
    mode = sim_params.THRUST_2_MODE
    if mode == "vacuum" or thrust <= 0.0:
        return thrust, Isp
    if mode != "pressure":
        raise ValueError(f'THRUST_2_MODE must be "vacuum" or "pressure", not {mode!r}')
    F = thrust - _ambient_pressure_for_run(alt) * r.A_E_2
    return F, Isp * F / thrust


def aero_forces_at(q, alpha):
    """(F_L, F_D) [N] of the drag polar (atm.aero_forces) under the config's
    switches: both 0 without INCLUDE_DRAG (no atmosphere), no lift and no induced
    drag without INCLUDE_LIFT. The one gate every kernel goes through."""
    if not sim_params.INCLUDE_DRAG:
        return 0.0, 0.0
    return atm.aero_forces(q, alpha, include_lift=sim_params.INCLUDE_LIFT)


def stage2_aero(r_val, v, alpha):
    """Stage-2 (F_L, F_D) [N] at a ground-relative state and angle of attack, or
    (0, 0) unless STAGE2_DRAG is on. The same polar rocket_dynamics flies."""
    if not sim_params.STAGE2_DRAG:
        return 0.0, 0.0
    return aero_forces_at(atm.dynamic_pressure(v, r_val - c.R_EARTH), alpha)


def thrust_Isp(t, alt=None):
    """
    Returns the current thrust and specific impulse based on engine status.

    Parameters:
    -----------
    t : float
        Current time [s]
    alt : float, optional
        Current altitude above the surface [m]. Required only by
        THRUST_1_MODE = "pressure"; every other mode ignores it.

    Returns:
    --------
    F_T : float
        Current thrust [N]
    Isp : float
        Current specific impulse [s]
    """
    global main_engine_cutoff, second_engine_ignition, second_stage_cutoff
    
    if not main_engine_cutoff:
        F_T = _get_stage1_thrust(t, alt)
        Isp = _get_stage1_isp(t, alt)
    elif main_engine_cutoff and not second_engine_ignition:
        F_T = 0
        Isp = _get_stage1_isp(t, alt)
    elif main_engine_cutoff and second_stage_cutoff:
        F_T = 0
        Isp = r.ISP_2
    elif main_engine_cutoff and second_engine_ignition:
        F_T = r.F_THRUST_2
        Isp = r.ISP_2
        if sim_params.THRUST_2_MODE != "vacuum":
            if alt is None:
                raise ValueError(
                    'THRUST_2_MODE="pressure" needs the current altitude, but this call site '
                    'did not supply one. Pass alt through thrust_Isp(t, alt).')
            F_T, Isp = stage2_thrust_isp(F_T, Isp, alt)
    else:
        print("Warning: Both first stage and second stage engines are running at the same time.")
        F_T = _get_stage1_thrust(t, alt)
        Isp = _get_stage1_isp(t, alt)
        
    return F_T, Isp


def _compute_apollo_tgo(state, F_T, Isp, target_altitude, previous_tgo):
    """
    Compute Apollo-style time-to-go for the Apollo guidance mode.

    Returns a tuple ``(guidance_tgo, display_tgo)``:

    * ``guidance_tgo`` — t_go passed to the guidance law (compute_apollo_coefficients
      and apollo_guidance).  During **stage 1** this is the *total* remaining
      ascent time: stage-1 remaining burn + coast + full stage-2 insertion burn.
      This ensures the polynomial plans the full remaining trajectory, not just
      the few seconds left on stage 1.  During **stage 2** it equals the
      propellant-derived stage-2 t_go directly.

    * ``display_tgo`` — identical to ``guidance_tgo``; kept as a separate return
      value for clarity and to avoid changing call-site signatures.

    Only called when GUIDANCE_MODE == "apollo".
    """
    s, r_val, v, gamma, m = state[:5]

    # Dry mass depends on which stage is currently burning
    if not main_engine_cutoff:
        stage1_dry = r.M_STRUCTURE_1 - (r.M_FAIRING if fairing_jettisoned else 0.0)
        dry_mass = stage1_dry + r.M_STRUCTURE_2 + r.M_PROP_2 + r.M_PAYLOAD
    else:
        fairing_correction = r.M_FAIRING if not fairing_jettisoned else 0.0
        dry_mass = r.M_STRUCTURE_2 + r.M_PAYLOAD + fairing_correction

    remaining_prop = m - dry_mass
    if remaining_prop <= 0.0:
        return 0.0, 0.0

    if F_T <= 0.0 or Isp <= 0.0:
        fallback = float(previous_tgo) if previous_tgo is not None else 0.0
        return fallback, fallback

    Ve = Isp * c.G_0
    mdot = F_T / Ve
    T_BUP = remaining_prop / mdot

    # Velocity-to-be-gained in the (downrange, altitude) 2-D frame
    # — same frame used by compute_apollo_coefficients.  The rotating-frame
    # circular target already credits Earth's surface rotation once, so
    # vx_current/vy_current stay in the rotating (ECEF) frame -- no
    # ECEF->ECI conversion needed here.
    vx_current = v * np.cos(gamma)
    vy_current = v * np.sin(gamma)
    r_target = c.R_EARTH + target_altitude
    vx_target = _v_circular_rotating(r_target)
    vy_target = 0.0
    VG_vec = np.array([vx_target - vx_current, vy_target - vy_current])

    # TODO: Add gravity compensation once sign convention is verified:
    #   VG_vec -= g_eff_vector * previous_tgo

    VG = float(np.linalg.norm(VG_vec))

    if not main_engine_cutoff:
        # ---------------------------------------------------------------
        # STAGE 1: guidance_tgo = total remaining ascent time
        #   T_BUP_1_remaining + coast + stage-2 insertion burn
        #
        # The truncated rocket equation (used in estimate_apollo_time_to_go)
        # is only accurate when VG/Ve << 1.  At guidance activation, VG is
        # typically ~5000-6000 m/s while Ve_2 = 3413 m/s, so VG/Ve ≈ 1.5-1.7.
        # The truncated formula always clamps to 0.5 * T_BUP and produces a
        # constant t_go that never declines.
        #
        # Instead, use the exact rocket-equation burn-time formula:
        #   t_burn = T_BUP * (1 - exp(-VG/Ve))
        # which is valid for any VG/Ve ratio.
        # ---------------------------------------------------------------
        Ve_2 = r.ISP_2 * c.G_0
        mdot_2 = r.F_THRUST_2 / Ve_2
        T_BUP_2_full = r.M_PROP_2 / mdot_2          # max stage-2 burn budget [s]
        coast_time = float(r.TIME_SECOND_ENGINE_IGNITION)

        if VG > 0.0 and Ve_2 > 0.0:
            stage2_tgo = T_BUP_2_full * (1.0 - np.exp(-VG / Ve_2))
        else:
            stage2_tgo = 0.0

        # Total remaining time: stage-1 remaining burn + coast + stage-2 insertion
        guidance_tgo = T_BUP + coast_time + stage2_tgo
        guidance_tgo = max(guidance_tgo, 0.1)

    else:
        # Optional: peg_new's gravity-aware estimate instead of the rocket-equation
        # one (same rotating-frame target). Stage-2 only; the Stage-1 branch above
        # keeps the legacy total-remaining-time estimate.
        if getattr(sim_params, "TGO_ESTIMATOR", "rocket_equation") == "peg_new":
            tgo_pn = max(peg_new_mod.peg_new_tgo(
                state, r_target, c.MU_EARTH, Isp * c.G_0, F_T,
                v_theta_T=_v_circular_rotating(r_target)), 0.1)
            return tgo_pn, tgo_pn
        # ---------------------------------------------------------------
        # STAGE 2: use exact rocket-equation burn time for remaining VG.
        # ---------------------------------------------------------------
        if VG > 0.0 and Ve > 0.0:
            guidance_tgo = T_BUP * (1.0 - np.exp(-VG / Ve))
        else:
            guidance_tgo = float(previous_tgo) if previous_tgo is not None else 0.0
        guidance_tgo = max(guidance_tgo, 0.1)
        guidance_tgo = min(guidance_tgo, T_BUP)  # can't exceed remaining prop time

    display_tgo = guidance_tgo
    return guidance_tgo, display_tgo


def calculate_burn_time(mass_initial, delta_v):
    """
    Calculate the burn time required for a given delta-v maneuver.
    
    Parameters:
    -----------
    mass_initial : float
        Initial mass before burn [kg]
    delta_v : float
        Required velocity change [m/s]
        
    Returns:
    --------
    burn_time : float
        Time required for the burn [s]
    """
    # Using rocket equation: m_final = m_initial * exp(-delta_v / (g0 * Isp))
    mass_final = mass_initial * np.exp(-delta_v / (c.G_0 * r.ISP_2))
    mass_propellant = mass_initial - mass_final
    
    # Burn time = mass_propellant / mass_flow_rate
    mass_flow_rate = r.F_THRUST_2 / (c.G_0 * r.ISP_2)
    burn_time = mass_propellant / mass_flow_rate
    
    return burn_time


def get_time_until_apogee(e, gamma, v, T, a, r_current):
    """
    Calculate time until the spacecraft reaches apogee.
    
    Parameters:
    -----------
    e : float
        Eccentricity [-]
    gamma : float
        Flight path angle [rad]
    v : float
        Velocity [m/s]
    T : float
        Orbital period [s]
    a : float
        Semi-major axis [m]
    r_current : float
        Current radius [m]
        
    Returns:
    --------
    time_until_apogee : float
        Time until apogee [s]
    """
    # For a nearly circular orbit (e ≈ 0) the formula divides by e*r_current ≈ 0
    # producing NaN. A circular orbit has no preferred apogee; any point is
    # equivalent, so returning 0 (circularise immediately) is correct.
    if e < 1e-6:
        return 0.0

    theta = np.arccos((a * (1 - e**2) - r_current) / (e * r_current))
    ecc_anomaly = 2 * np.arctan2(np.sqrt((1 - e) / (1 + e)) * (1 - np.cos(theta)), 
                                   np.sin(theta))
    mean_anomaly = ecc_anomaly - e * np.sin(ecc_anomaly)
    time_until_apogee = T / (2 * np.pi) * mean_anomaly
    time_until_apogee = (T / 2.) - time_until_apogee

    # arccos maps theta to [0, π] (ascending arc only). When gamma < 0 the
    # rocket is on the descending arc and must coast through perigee before
    # reaching apogee. By orbital symmetry the correct time is T minus the
    # ascending-arc estimate.
    if gamma < 0:
        time_until_apogee = T - time_until_apogee

    return time_until_apogee


#===================================================
# Dynamics Functions
#===================================================

def rocket_dynamics(t, state):
    """
    Simulates the dynamics of the rocket. This function will be integrated 
    by the scipy.solve_ivp function.
    
    Parameters:
    -----------
    t : float
        Time variable (necessary for solve_ivp function)
    state : array
        Current state vector of the rocket
        [s, r, v, gamma, m], [s, r, v, gamma, m, lat], or
        [s, r, v, gamma, m, lat, heading]
        - s: downtrack [m]
        - r: radius from Earth's center [m]
        - v: velocity norm [m/s]
        - gamma: flight path angle [rad]
        - m: current mass [kg]
        - lat: current latitude [rad] (only when Earth rotation is enabled)
        - heading: current heading [rad] (optional when heading tracking is enabled)

    Returns:
    --------
    list : Derivatives of the state vector
    """
    global time_kick_start, kick_performed, main_engine_cutoff, flag_falling_single_burn
    global current_kick_angle
    global atmosphere_exited, guidance_phase_active, time_atmosphere_exit, time_guidance_start
    global last_guidance_update_time, guidance_coefficients
    global apollo_coefficients_frozen, apollo_freeze_time, apollo_previous_tgo, lts_previous_tgo
    global cpr_theta_dot, cpr_t_start
    global peg_A, peg_B, peg_T, peg_t_epoch, peg_frozen
    global peg_new_vgo_r, peg_new_vgo_theta, peg_new_L0, peg_new_tgo
    global peg_new_t_lambda, peg_new_lambda_r, peg_new_t_epoch, peg_new_frozen
    global exp_shoot_a, exp_shoot_b, exp_shoot_epoch
    global thrust_history, time_history
    global alpha_history, alpha_time_history, theta_history, theta_time_history
    global tgo_history, tgo_time_history
    global cross_heading_counter_force_history, cross_heading_accel_history
    global LAUNCH_LATITUDE_RAD

    # Get state components
    s, r_val, v, gamma, m = state[:5]

    # Compute altitude above Earth's surface
    alt = r_val - c.R_EARTH

    # --- MECO is recorded by the EVENT, not from here ---
    # This used to call event_main_engine_cutoff(t, state), which latched
    # main_engine_cutoff/time_main_engine_cutoff straight out of the RHS at
    # whatever time solve_ivp happened to sample -- speculative times included.
    # The criterion now lives entirely in interrupt_main_engine_cutoff, where
    # solve_ivp brackets the real crossing, and the globals are assigned from
    # that event at the segment boundary in _fly_stage1(). Keeping a second,
    # weaker copy of the test here is what let the two disagree.
    if main_engine_cutoff:
        event_second_engine_ignition(t)
    
    # --- Get current thrust, Isp ---
    # alt is computed just above and is required by THRUST_1_MODE = "pressure".
    F_T, Isp = thrust_Isp(t, alt)

    # --- Calculate dynamic pressure (needed for atmosphere exit check and drag) ---
    q = atm.dynamic_pressure(v, alt)


    # --- Atmosphere exit is recorded by the EVENT, not from here ---
    # This block used to latch atmosphere_exited/time_atmosphere_exit straight
    # out of the RHS. It cannot: solve_ivp evaluates the RHS at speculative times
    # well beyond the step it goes on to accept, so the latch was thrown at times
    # the trajectory had not reached and recorded one of them as the exit. The
    # criterion now lives entirely in interrupt_fairing_jettison, where solve_ivp
    # brackets the real crossing, and the two globals are assigned from that
    # event's time at the jettison sites in run() and run_stage1(). Keeping a
    # second, weaker copy of the test here is what let the two disagree.

    # --- Get current angle of attack (GUIDANCE LOGIC) ---
    # Three-mode guidance system based on simulation_parameters.GUIDANCE_MODE
    
    if t >= sim_params.TIME_TO_START_KICK and (not kick_performed):
        if sim_params.GUIDANCE_MODE == "cpr" and not _IN_PSO_STAGE1:
            # CPR has no kick maneuver — vertical phase ends immediately.
            # Set time_kick_start to release the dgammadt=0 guard (line ~1285).
            # (apogee_check path only; under run_stage1/pso_coast CPR flies the
            #  normal gamma_p kick like every other mode.)
            kick_performed = True
            time_kick_start = t
            alpha = 0.0
        elif (not _stage1_kick_handled_by_gamma_jump
              and getattr(sim_params, 'KICK_PROFILE_MODE', 'triangular') == 'triangular'):
            # triangular: alpha ramp over DURATION_INITIAL_KICK seconds.
            alpha = pitch_program_linear(t, current_kick_angle)
        else:
            # instantaneous: γ jump handled outside the ODE by
            # _run_stage1a_with_kick; α stays zero here.
            alpha = 0.0

    elif (_SEGMENTED_ALPHA_HOOK is not None and kick_performed and F_T > 0):
        # Segmented (multi-law) guidance — Stage-1 steering override. Set only by
        # segmented_guidance_solver while MULTI_GUIDANCE_ENABLED; None (skipped)
        # for every existing run, so single-law behaviour is byte-identical.
        alpha = _SEGMENTED_ALPHA_HOOK(t, state, F_T, Isp)

    elif (_STAGE1_HOLD_PITCH is not None and kick_performed and F_T > 0
          and not second_engine_ignition):
        # The gravity turn's pitch-and-hold kick (GRAVITY_TURN_KICK = "pitch_hold"):
        # stateless, it releases itself when gamma reaches the held pitch.
        alpha = gravity_turn_guidance.pitch_hold_alpha(_STAGE1_HOLD_PITCH, gamma,
                                                        state[2], state[1])

    elif (kick_performed and sim_params.GUIDANCE_MODE == "cpr"
          and not _IN_PSO_STAGE1
          and not guidance_phase_active and F_T > 0):
        # CPR guidance initialisation (apogee_check path only — under pso_coast
        # the solver drives CPR in Stage 2; activating it here in Stage 1 fights
        # the gamma-jump kick and crashes brentq event bracketing).
        guidance_phase_active = True
        cpr_t_start = t
        time_guidance_start = t
        cpr_theta_initial = np.pi / 2.0                            # 90° — vertical
        if sim_params.CPR_THETA_DOT_MODE == "manual":
            cpr_theta_dot = np.deg2rad(sim_params.CPR_THETA_DOT)   # user-defined [rad/s]
            t_go = cpr_theta_initial / cpr_theta_dot                # derived duration [s]
        else:  # "tgo"
            t_go, _ = _compute_apollo_tgo(state, F_T, Isp,
                                           sim_params.TARGET_ORBITAL_ALTITUDE, None)
            cpr_theta_dot = cpr_theta_initial / max(t_go, 0.1)     # rad/s
        alpha = cpr_guidance_module.cpr_alpha(t, cpr_t_start,
                                               cpr_theta_initial, cpr_theta_dot, gamma,
                                               clamp_horizontal=sim_params.CPR_HORIZONTAL_CLAMP)
        if sim_params.EVENTS_PRINT:
            print(f"\nCPR guidance start at t = {t:.2f} s")
            print(f"  mode = {sim_params.CPR_THETA_DOT_MODE}")
            print(f"  duration = {t_go:.2f} s,  θ_dot = {np.rad2deg(cpr_theta_dot):.4f} deg/s")

    elif (kick_performed and sim_params.GUIDANCE_MODE in ["linear_tangent", "bilinear_tangent", "apollo"] and
          second_engine_ignition and (not guidance_phase_active) and F_T > 0):
        # Initialize guidance (only if engines burning)
        guidance_phase_active = True
        time_guidance_start = t
        last_guidance_update_time = t

        # Initialize t_go with the propellant rocket-equation estimate
        t_go, _ = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, lts_previous_tgo)
        lts_previous_tgo = t_go

        if sim_params.GUIDANCE_MODE == "linear_tangent":
            # Linear tangent steering: tan(α + γ) varies linearly with time
            guidance_coefficients = lts_guidance.compute_lts_coefficients(state,
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go)
            alpha = lts_guidance.linear_tangent_steering(t, t_go, state, guidance_coefficients)
            
            if sim_params.EVENTS_PRINT:
                print(f"\nGuidance start at t = {t:.2f} s, alt = {alt/1000:.2f} km, q = {q:.2f} Pa")
                print(f"  Switching to LINEAR TANGENT STEERING guidance mode")
                print(f"  Initial t_go = {t_go:.2f} s")
                print(f"  LTS coefficients: a={guidance_coefficients[0]:.6f}, b={guidance_coefficients[1]:.6f}")
                print(f"  Initial alpha command: {np.rad2deg(alpha):.2f} deg")
                
        elif sim_params.GUIDANCE_MODE == "bilinear_tangent":
            # Bilinear tangent steering: tan(α + γ) = ratio of two linear functions
            guidance_coefficients = bts_guidance.compute_bilinear_coefficients(state,
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go)
            alpha = bts_guidance.bilinear_tangent_steering(t, t_go, state, guidance_coefficients)
            
            if sim_params.EVENTS_PRINT:
                print(f"\nGuidance start at t = {t:.2f} s, alt = {alt/1000:.2f} km, q = {q:.2f} Pa")
                print(f"  Switching to BILINEAR TANGENT STEERING guidance mode")
                print(f"  Initial t_go = {t_go:.2f} s")
                print(f"  BTS coefficients: c1={guidance_coefficients[0]:.6f}, c2={guidance_coefficients[1]:.6f}, c1'={guidance_coefficients[2]:.6f}, c2'={guidance_coefficients[3]:.6f}")
                print(f"  Initial alpha command: {np.rad2deg(alpha):.2f} deg")
                
        elif sim_params.GUIDANCE_MODE == "apollo":
            # Compute t_go (propellant rocket-equation estimate)
            t_go, t_go_display = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, apollo_previous_tgo)
            apollo_previous_tgo = t_go
            # Apollo polynomial: acceleration profiles with terminal constraints
            # t_go already reflects the full remaining ascent timeline (stage 1 +
            # coast + stage 2), so the polynomial plans the complete trajectory.
            guidance_coefficients = apollo_guidance_module.compute_apollo_coefficients(_state_with_lat(state),
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go,
                                                               use_downrange_constraint=False)
            apollo_freeze_time = t  # Initialize freeze time
            apollo_coefficients_frozen = False
            alpha, a_thrust_cmd = apollo_guidance_module.apollo_guidance(
                t, apollo_freeze_time, state, guidance_coefficients,
                a_thrust_available=F_T / m)
            
            if sim_params.EVENTS_PRINT:
                print(f"\nGuidance start at t = {t:.2f} s, alt = {alt/1000:.2f} km, q = {q:.2f} Pa")
                print(f"  Switching to APOLLO POLYNOMIAL guidance mode")
                print(f"  Thrust magnitude control: {sim_params.APOLLO_THRUST_MAGNITUDE_CONTROL}")
                print(f"  Current downrange: {s/1000:.2f} km")
                print(f"  Initial t_go = {t_go:.2f} s")
                print(f"  Apollo coefficients: k1={guidance_coefficients[0]:.6f}, k2={guidance_coefficients[1]:.6f}, k3={guidance_coefficients[2]:.6f}, k4={guidance_coefficients[3]:.6f}")
                print(f"  Initial alpha command: {np.rad2deg(alpha):.2f} deg")
                thrust_angle_inertial_dbg = alpha + gamma
                ax_thrust_dbg = a_thrust_cmd * np.cos(thrust_angle_inertial_dbg)
                ay_thrust_dbg = a_thrust_cmd * np.sin(thrust_angle_inertial_dbg)
                print(f"  Commanded thrust accel: {a_thrust_cmd:.2f} m/s^2 (ax={ax_thrust_dbg:.2f}, ay={ay_thrust_dbg:.2f})")
                print(f"  Current v = {v:.2f} m/s, gamma = {np.rad2deg(gamma):.2f} deg")
        
    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "linear_tangent" and F_T > 0:
        # Phase 2b: Linear tangent steering guidance (only while engines burning)

        # Update guidance coefficients periodically (skip if coefficients are fixed)
        if not sim_params.GUIDANCE_COEFFICIENTS_FIXED and \
                (t - last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE:
            t_go, _ = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, lts_previous_tgo)
            lts_previous_tgo = t_go
            guidance_coefficients = lts_guidance.compute_lts_coefficients(state,
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go)
            last_guidance_update_time = t

        # Compute guidance angle
        t_go, _ = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, lts_previous_tgo)
        lts_previous_tgo = t_go
        tgo_history.append(t_go)
        tgo_time_history.append(t)
        alpha = lts_guidance.linear_tangent_steering(t, t_go, state, guidance_coefficients)

    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "bilinear_tangent" and F_T > 0:
        # Phase 2c: Bilinear tangent steering guidance (only while engines burning)

        # Update guidance coefficients periodically (skip if coefficients are fixed)
        if not sim_params.GUIDANCE_COEFFICIENTS_FIXED and \
                (t - last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE:
            t_go, _ = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, lts_previous_tgo)
            lts_previous_tgo = t_go
            guidance_coefficients = bts_guidance.compute_bilinear_coefficients(state,
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go)
            last_guidance_update_time = t

        # Compute guidance angle
        t_go, _ = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, lts_previous_tgo)
        lts_previous_tgo = t_go
        tgo_history.append(t_go)
        tgo_time_history.append(t)
        alpha = bts_guidance.bilinear_tangent_steering(t, t_go, state, guidance_coefficients)
        
    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "apollo" and F_T > 0:
        # Phase 2b: Apollo polynomial guidance (only while engines burning)

        t_go, t_go_display = _compute_apollo_tgo(state, F_T, Isp, sim_params.TARGET_ORBITAL_ALTITUDE, apollo_previous_tgo)
        apollo_previous_tgo = t_go

        # Check if we should freeze coefficients (t_go below threshold).
        # During stage 1, t_go now reflects the full remaining timeline
        # (coast + stage-2 burn), so it will not be small until near orbit
        # insertion — the freeze threshold is safe to apply in both stages.
        if t_go < sim_params.APOLLO_FREEZE_THRESHOLD and not apollo_coefficients_frozen:
            # Freeze coefficients to prevent numerical instability
            # Justification: As t_go->0, denominators in k1,k2,k3,k4 cause unbounded growth
            apollo_coefficients_frozen = True
            apollo_freeze_time = t

            if sim_params.EVENTS_PRINT:
                print(f"\n  Apollo coefficients FROZEN at t = {t:.2f} s (t_go = {t_go:.2f} s)")
        
        # Update coefficients if not frozen and update interval reached
        apollo_coeffs_just_updated = False
        if (not apollo_coefficients_frozen) and (t - last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE:
            guidance_coefficients = apollo_guidance_module.compute_apollo_coefficients(_state_with_lat(state),
                                                               sim_params.TARGET_ORBITAL_ALTITUDE,
                                                               t_go,
                                                               use_downrange_constraint=False)
            apollo_freeze_time = t  # Update epoch time
            last_guidance_update_time = t
            # Record t_go once per guidance update cycle (not every ODE sub-step)
            tgo_history.append(t_go_display)
            tgo_time_history.append(t)
            apollo_coeffs_just_updated = True

        # Compute guidance angle using current or frozen coefficients. The
        # available acceleration lets the law resolve the thrust-magnitude
        # constraint the Apollo way (vertical channel first, downrange takes
        # the remainder) instead of flying the direction of an infeasible vector.
        alpha, a_thrust_cmd = apollo_guidance_module.apollo_guidance(
            t, apollo_freeze_time, state, guidance_coefficients,
            a_thrust_available=F_T / m)

        if apollo_coeffs_just_updated and sim_params.EVENTS_PRINT:
            thrust_angle_inertial_dbg = alpha + gamma
            ax_thrust_dbg = a_thrust_cmd * np.cos(thrust_angle_inertial_dbg)
            ay_thrust_dbg = a_thrust_cmd * np.sin(thrust_angle_inertial_dbg)
            print(f"\n  Apollo update at t = {t:.2f} s, alt = {alt/1000:.2f} km")
            print(f"    t_go = {t_go:.2f} s, k1={guidance_coefficients[0]:.6f}, k2={guidance_coefficients[1]:.6f}, k3={guidance_coefficients[2]:.6f}, k4={guidance_coefficients[3]:.6f}")
            print(f"    alpha = {np.rad2deg(alpha):.2f} deg, a_thrust = {a_thrust_cmd:.2f} m/s^2 (ax={ax_thrust_dbg:.2f}, ay={ay_thrust_dbg:.2f})")
            print(f"    v = {v:.2f} m/s, gamma = {np.rad2deg(gamma):.2f} deg")

        # Apply thrust magnitude control if enabled.
        # The commanded thrust is capped at the nominal (maximum) available,
        # so stage 1 effectively always runs at full thrust when the guidance
        # commands more acceleration than the engine can provide.
        if sim_params.APOLLO_THRUST_MAGNITUDE_CONTROL:
            # Override thrust with commanded magnitude
            # Convert acceleration command to force
            F_T_commanded = m * a_thrust_cmd
            # Get the nominal (maximum) thrust available
            F_T_nominal, _ = thrust_Isp(t, alt)
            # Use commanded thrust but limit to maximum available
            F_T = min(F_T_commanded, F_T_nominal)
        
    # --- PEG initialisation ---
    elif (kick_performed and sim_params.GUIDANCE_MODE == "peg"
          and second_engine_ignition
          and not guidance_phase_active and F_T > 0):
        guidance_phase_active     = True
        time_guidance_start       = t
        last_guidance_update_time = t
        peg_t_epoch               = t
        peg_frozen                = False

        Ve    = r.ISP_2 * c.G_0
        r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
        fairing_corr = r.M_FAIRING if not fairing_jettisoned else 0.0
        dry  = r.M_STRUCTURE_2 + r.M_PAYLOAD + fairing_corr
        T_seed = max(m - dry, 0.1) / (F_T / Ve)  # propellant-based seed
        _peg_damping = (sim_params.PEG_CONVERGENCE_DAMPING
                        if sim_params.PEG_CONVERGENCE_MODE == "damped" else 1.0)
        _peg_tol     = (sim_params.PEG_CONVERGENCE_TOL
                        if sim_params.PEG_CONVERGENCE_MODE == "damped" else 0.0)
        peg_A, peg_B, peg_T = peg_guidance_mod.converge_peg(
            state[:5], T_seed, Ve, F_T, r_tgt, c.MU_EARTH,
            max_iter=sim_params.PEG_CONVERGENCE_MAX_ITER,
            tol=_peg_tol, damping=_peg_damping,
            v_theta_T=_v_circular_rotating(r_tgt))

        alpha = peg_guidance_mod.peg_alpha(
            0.0, peg_A, peg_B, gamma,
            peg_guidance_mod.compute_gravity_term(state[:5], F_T, c.MU_EARTH))

    # --- PEG per-step ---
    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "peg" and F_T > 0:
        Ve    = r.ISP_2 * c.G_0
        r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE

        if (not peg_frozen
                and (t - last_guidance_update_time) >= sim_params.PEG_MAJOR_LOOP_RATE):
            dt    = t - last_guidance_update_time
            peg_T = max(peg_T - dt, 0.1)

            if peg_T < sim_params.APOLLO_FREEZE_THRESHOLD:
                peg_frozen = True
                if sim_params.EVENTS_PRINT:
                    print(f"PEG coefficients frozen at t = {t:.1f} s, T = {peg_T:.1f} s")
            else:
                _peg_damping = (sim_params.PEG_CONVERGENCE_DAMPING
                                if sim_params.PEG_CONVERGENCE_MODE == "damped" else 1.0)
                _peg_tol     = (sim_params.PEG_CONVERGENCE_TOL
                                if sim_params.PEG_CONVERGENCE_MODE == "damped" else 0.0)
                peg_A, peg_B, peg_T = peg_guidance_mod.converge_peg(
                    state[:5], peg_T, Ve, F_T, r_tgt, c.MU_EARTH,
                    max_iter=sim_params.PEG_CONVERGENCE_MAX_ITER,
                    tol=_peg_tol, damping=_peg_damping,
                    v_theta_T=_v_circular_rotating(r_tgt))
                peg_t_epoch = t
            last_guidance_update_time = t

        t_since = t - peg_t_epoch
        # C at the current state on every call (reference: "sin(pitch) at
        # current time"), see peg_guidance.peg_alpha.
        alpha   = peg_guidance_mod.peg_alpha(
            t_since, peg_A, peg_B, gamma,
            peg_guidance_mod.compute_gravity_term(state[:5], F_T, c.MU_EARTH))

    # --- PEG_NEW initialisation ---
    elif (kick_performed and sim_params.GUIDANCE_MODE == "peg_new"
          and second_engine_ignition
          and not guidance_phase_active and F_T > 0):
        guidance_phase_active     = True
        time_guidance_start       = t
        last_guidance_update_time = t
        peg_new_t_epoch           = t
        peg_new_frozen            = False

        Ve    = r.ISP_2 * c.G_0
        r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
        (peg_new_vgo_r, peg_new_vgo_theta,
         peg_new_L0, peg_new_tgo,
         peg_new_t_lambda, peg_new_lambda_r) = peg_new_mod.peg_new_major_loop(
             state[:5], r_tgt, c.MU_EARTH, Ve, F_T,
             v_theta_T=_v_circular_rotating(r_tgt))

        alpha = peg_new_mod.peg_new_alpha(
            0.0, peg_new_vgo_r, peg_new_vgo_theta,
            peg_new_L0, peg_new_lambda_r, peg_new_t_lambda, gamma)

    # --- PEG_NEW per-step ---
    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "peg_new" and F_T > 0:
        Ve    = r.ISP_2 * c.G_0
        r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE

        if (not peg_new_frozen
                and (t - last_guidance_update_time) >= sim_params.PEG_MAJOR_LOOP_RATE):
            if peg_new_tgo is not None and peg_new_tgo < sim_params.APOLLO_FREEZE_THRESHOLD:
                peg_new_frozen = True
                if sim_params.EVENTS_PRINT:
                    print(f"PEG_new frozen at t = {t:.1f} s, tgo = {peg_new_tgo:.1f} s")
            else:
                (peg_new_vgo_r, peg_new_vgo_theta,
                 peg_new_L0, peg_new_tgo,
                 peg_new_t_lambda, peg_new_lambda_r) = peg_new_mod.peg_new_major_loop(
                     state[:5], r_tgt, c.MU_EARTH, Ve, F_T,
                     v_theta_T=_v_circular_rotating(r_tgt))
                peg_new_t_epoch = t
            last_guidance_update_time = t

        t_since = t - peg_new_t_epoch
        alpha   = peg_new_mod.peg_new_alpha(
            t_since, peg_new_vgo_r, peg_new_vgo_theta,
            peg_new_L0, peg_new_lambda_r, peg_new_t_lambda, gamma)

    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "cpr" and F_T > 0:
        # CPR per-step: command pitch angle ramp, derive alpha
        alpha = cpr_guidance_module.cpr_alpha(t, cpr_t_start,
                                               np.pi / 2.0, cpr_theta_dot, gamma,
                                               clamp_horizontal=sim_params.CPR_HORIZONTAL_CLAMP)

    elif guidance_phase_active and sim_params.GUIDANCE_MODE == "exp_shooting" and F_T > 0:
        # Exponential pitch law: θ(t_rel) = a·exp(b·t_rel), α = θ − γ
        # Optimize (a, b) once at guidance start, then hold fixed.
        if exp_shoot_a is None:
            isp_active = Isp  # already computed by thrust_Isp(t, alt) for current stage
            if second_engine_ignition:
                m_dry_active = r.M_STRUCTURE_2
            elif fairing_jettisoned:
                m_dry_active = r.M_STRUCTURE_1 - r.M_FAIRING
            else:
                m_dry_active = r.M_STRUCTURE_1
            r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
            exp_shoot_a, exp_shoot_b = exp_shoot_mod.optimize_exp_pitch(
                state[:5], r_tgt, c.MU_EARTH, F_T, isp_active, m_dry_active, c.G_0
            )
            exp_shoot_epoch = t
            if sim_params.EVENTS_PRINT:
                print(f"[exp_shooting] initialized at t={t:.1f}s: a={exp_shoot_a:.4f} rad, b={exp_shoot_b:.6f} 1/s")
        alpha = exp_shoot_mod.exp_pitch_alpha(t - exp_shoot_epoch,
                                               exp_shoot_a, exp_shoot_b, gamma)

    else:
        # Default: zero angle of attack (gravity turn mode or coasting)
        alpha = 0.

    # Store steering angle and pitch angle throughout the entire flight (for plotting)
    alpha_history.append(alpha)
    alpha_time_history.append(t)
    theta_history.append(alpha + gamma)
    theta_time_history.append(t)

    # --- Determine current accelerations and forces ---
    a_grav = grav.gravitational_acceleration(r_val)
    
    # Lift and drag of the drag polar at this alpha (INCLUDE_DRAG=False ⇒ no
    # atmosphere ⇒ both off; INCLUDE_LIFT=False ⇒ no lift and no induced drag).
    F_L, F_D = aero_forces_at(q, alpha)

    state_differentiated = diff_eom_base(s, r_val, v, gamma, m, F_L, F_D, F_T, 
                                         a_grav, alpha, Isp)

    a_cross_heading_pseudo = 0.0
    coriolis_mag_val = 0.0
    centrifugal_mag_val = 0.0
    if _pseudo_forces_active():
        # The ascent is planar: latitude held at its launch value, rotation credited
        # as the launch-site speed and never resolved on the azimuth
        # (earth_rot.planar_pseudoforce_rates). The latitude row the plot suite
        # reads is synthesised at output-assembly time (append_latitude_row).
        delta_dvdt, delta_dgammadt, _, a_cross_heading_pseudo, coriolis_mag_val, centrifugal_mag_val = earth_rot.planar_pseudoforce_rates(
            v,
            gamma,
            LAUNCH_LATITUDE_RAD,
            r_val,
        )
        state_differentiated[2] += delta_dvdt
        state_differentiated[3] += delta_dgammadt

    # Cross-heading actuator counter-force (no cross-range degree of freedom, so
    # no trajectory effect — see COMPUTE_CROSS_HEADING_COUNTER_FORCE). The logged
    # diagnostics are those of the flight on the launch azimuth, not of the
    # due-east terms flown above (pseudo_force_diagnostics).
    if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE:
        if _pseudo_forces_active():
            (a_cross_heading_pseudo, coriolis_mag_val,
             centrifugal_mag_val) = pseudo_force_diagnostics(v, gamma, r_val)
        cross_heading_counter_force_history.append(m * abs(a_cross_heading_pseudo))
        cross_heading_accel_history.append(abs(a_cross_heading_pseudo))

    if time_kick_start == None:
        state_differentiated[3] = 0.0

    if state_differentiated[2] < 0:
        flag_falling_single_burn = True

    # Store thrust, pseudo-force and time for later retrieval
    thrust_history.append(F_T)
    coriolis_mag_history.append(coriolis_mag_val)
    centrifugal_mag_history.append(centrifugal_mag_val)
    time_history.append(t)

    return state_differentiated


def diff_eom_base(s, r_val, v, gamma, m, F_L, F_D, F_T, a_grav, alpha, Isp):
    """
    Differential equations of motion for the rocket WITHOUT Earth rotation.
    
    Parameters:
    -----------
    s : float
        Downtrack [m]
    r_val : float
        Radius from Earth's center [m]
    v : float
        Velocity norm [m/s]
    gamma : float
        Flight path angle [rad]
    m : float
        Current mass [kg]
    F_L : float
        Lift force [N]
    F_D : float
        Drag force [N]
    F_T : float
        Thrust force [N]
    a_grav : float
        Gravity acceleration [m/s^2]
    alpha : float
        Angle of attack [rad]
    Isp : float
        Specific impulse [s]

    Returns:
    --------
    list : Derivatives of the state vector [dsdt, drdt, dvdt, dgammadt, dmdt]
    """
    # --- Get trigonometric operations of gamma and alpha ---
    c_gamma = np.cos(gamma)
    s_gamma = np.sin(gamma)
    c_alpha = np.cos(alpha)
    s_alpha = np.sin(alpha)

    # --- Compute the derivatives ---
    dsdt = (c.R_EARTH / r_val) * v * c_gamma

    # Radial velocity
    drdt = v * np.sin(gamma)

    # Velocity magnitude change
    dvdt = (F_T / m) * c_alpha - (F_D / m) - a_grav * s_gamma

    # Catch the case of zero velocity to avoid division by zero
    epsilon = 1e-6
    if v < epsilon:
        dgammadt = 0.
    else:
        # Flight path angle change
        dgammadt = (1. / v) * ((F_T / m) * s_alpha + F_L / m - 
                               (a_grav - (v**2 / r_val)) * c_gamma)
    
    # Derivative of mass
    dmdt = -F_T / (Isp * c.G_0)

    return [dsdt, drdt, dvdt, dgammadt, dmdt]


#===================================================
# Simulation Functions
#===================================================

def simulate_trajectory(init_time, time_stamp, state_init, stage_1_flag,
                       stage_2_flag, override_events=None):
    """
    Simulates the trajectory of the rocket until a given time stamp or
    until a certain interrupt function is called.

    Parameters:
    -----------
    init_time : float
        Initial time [s]
    time_stamp : float
        Time stamp until the simulation should be performed [s]
    state_init : array
        Initial state vector of the rocket
    stage_1_flag : bool
        True if simulating stage 1
    stage_2_flag : bool
        True if simulating stage 2
    override_events : list or None
        If provided, use this event list instead of the default for the given stage flags.

    Returns:
    --------
    solution : OdeResult
        Solution object from scipy.solve_ivp
    """
    t_span = (init_time, init_time + time_stamp + 1)
    t_eval = np.arange(init_time, init_time + time_stamp + sim_params.TIME_STEP,
                       sim_params.TIME_STEP)

    if override_events is not None:
        interrupt_list = override_events

    elif stage_1_flag:
        interrupt_list = list(STAGE1_BURN_EVENTS)

    elif stage_2_flag:
        # Coasting single burn trajectory
        interrupt_list = [interrupt_radius_check, interrupt_stage_2_burnt,
                         interrupt_ground_collision, interrupt_single_burn_traj,
                         interrupt_horizontal_check]
    else:
        interrupt_list = [interrupt_ground_collision]

    for interrupt in interrupt_list:
        interrupt.terminal = True
        interrupt.direction = 0

    # Only fire SECO when apogee is crossing upward through the target (negative→positive).
    # This prevents spurious re-triggers caused by numerical fluctuations once the orbit
    # already exceeds the target apogee (direction=0 would fire on the downward crossing too).
    if stage_2_flag:
        interrupt_single_burn_traj.direction = 1

    # Fairing jettison is a DOWNWARD crossing of the atmosphere-exit criterion.
    # Dynamic pressure and aerothermal flux are both below their thresholds early
    # in flight as well as late, so direction=0 would fire on the way up -- which
    # is precisely the bug documented on interrupt_fairing_jettison.
    interrupt_fairing_jettison.direction = -1

    # MECO is likewise a DOWNWARD crossing -- of zero Stage-1 propellant. The
    # margin is positive for the whole burn and negative after, so direction=-1
    # is belt-and-braces here; it is set for the same reason as above, to say
    # which crossing is meant.
    interrupt_main_engine_cutoff.direction = -1

    return solve_ivp(rocket_dynamics, y0=state_init, t_span=t_span, t_eval=t_eval,
                    max_step=1, events=interrupt_list, atol=1e-8)


class _MergedSol:
    """Lightweight stand-in for a scipy.OdeResult, used by the Stage-1A kick split."""
    __slots__ = ("t", "y", "t_events", "y_events")
    def __init__(self, t, y, t_events, y_events=None):
        self.t = t
        self.y = y
        self.t_events = t_events
        # y_events holds the interpolated state AT each root. The Stage-1
        # hand-offs read it rather than y[:, -1], which is only the last t_eval
        # grid point at or before the root -- see the note in _fly_stage1().
        self.y_events = y_events


def pitch_program_linear(t, initial_kick_angle):
    """Triangular angle-of-attack kick profile.

    Alpha ramps linearly from 0 to ``initial_kick_angle`` over the first half
    of ``DURATION_INITIAL_KICK``, then ramps back to 0 over the second half.
    The resulting profile is triangular when plotted against time.  Used only
    when ``KICK_PROFILE_MODE == "triangular"``; the ``"instantaneous"`` mode
    uses the discontinuous γ jump via ``_run_stage1a_with_kick`` instead.
    """
    global time_kick_start, kick_performed, time_raise

    if time_kick_start is None:
        time_kick_start = t
        if sim_params.EVENTS_PRINT:
            print(f"\nTriangular kick started at t = {t:.4f}s")
        return 0.0

    elif t > (time_kick_start + sim_params.DURATION_INITIAL_KICK):
        kick_performed = True
        if sim_params.EVENTS_PRINT:
            print(f"\nTriangular kick ended at t = {t:.4f}s  "
                  f"(Δγ_total ≈ {np.rad2deg(initial_kick_angle):+.4f}° amplitude)")
        return 0.0

    else:
        if t < (time_kick_start + time_raise):
            angle_rate = (t - time_kick_start) / time_raise
            return initial_kick_angle * angle_rate
        else:
            angle_rate = (t - (time_kick_start + time_raise)) / time_raise
            return initial_kick_angle * (1.0 - angle_rate)


def _gravity_turn_pitch_hold():
    """True when this Stage-1 kick is the gravity turn's pitch-and-hold: GRAVITY_TURN_KICK
    is "pitch_hold" and no steering hook flies Stage 1 (a steered first stage keeps the
    gamma jump it is handed; stage1_law hands it 0 under STAGE1_STEERED_KICK = False)."""
    mode = getattr(sim_params, "GRAVITY_TURN_KICK", "instantaneous")
    if mode not in ("instantaneous", "pitch_hold"):
        raise ValueError(f"GRAVITY_TURN_KICK must be 'instantaneous' or 'pitch_hold', got {mode!r}")
    return mode == "pitch_hold" and _SEGMENTED_ALPHA_HOOK is None


def _run_stage1a_with_kick(init_time, time_horizon, state_init, base_events):
    """Run Stage 1A in two ODE segments around the instantaneous kick.

    The kick is implemented as a discontinuous γ jump applied at exactly
    `TIME_TO_START_KICK`. A terminal `interrupt_kick_time` event is appended
    to `base_events` to stop integration at that instant; control then
    re-enters Python, γ is incremented by `current_kick_angle`, and a second
    `simulate_trajectory` call resumes from the modified state with α ≡ 0.

    The merged solution has the same `t_events` shape (and indexing) as a
    plain `simulate_trajectory(..., override_events=base_events)` call —
    the kick channel is consumed inside this helper.
    """
    global time_kick_start, kick_performed, _stage1_kick_handled_by_gamma_jump
    global _STAGE1_HOLD_PITCH

    extended_events = list(base_events) + [interrupt_kick_time]
    kick_idx = len(extended_events) - 1

    _stage1_kick_handled_by_gamma_jump = True
    try:
        sol_seg1 = simulate_trajectory(init_time, time_horizon, state_init,
                                       False, False,
                                       override_events=extended_events)

        if len(sol_seg1.t_events[kick_idx]) == 0:
            # Some other terminal event fired first (crash, fairing, separation, ...).
            # Drop the unused kick channel so downstream indexing matches base_events.
            sol_seg1.t_events = sol_seg1.t_events[:kick_idx]
            sol_seg1.y_events = sol_seg1.y_events[:kick_idx]
            return sol_seg1

        # --- Apply the instantaneous γ jump, or start the pitch-and-hold ---
        t_kick = float(sol_seg1.t[-1])
        state_post = sol_seg1.y[:, -1].copy()
        if _gravity_turn_pitch_hold():
            # No jump: rocket_dynamics holds the thrust at gamma_p until the velocity
            # turns onto it (Guidance/gravity_turn.pitch_hold_alpha).
            _STAGE1_HOLD_PITCH = state_post[3] + current_kick_angle
        else:
            state_post[3] += current_kick_angle  # state[3] = γ (flight-path angle)

        time_kick_start = t_kick
        kick_performed = True
        if sim_params.EVENTS_PRINT:
            if _STAGE1_HOLD_PITCH is not None:
                print(f"\nPitch-and-hold kick at t = {t_kick:.4f}s "
                      f"(pitch {np.rad2deg(_STAGE1_HOLD_PITCH):.4f}°)")
            else:
                print(f"\nInstantaneous pitch-over at t = {t_kick:.4f}s "
                      f"(Δγ = {np.rad2deg(current_kick_angle):+.4f}°)")

        # --- Resume Stage 1A from the post-kick state ---
        remaining = time_horizon - (t_kick - init_time)
        sol_seg2 = simulate_trajectory(t_kick, remaining, state_post,
                                       False, False,
                                       override_events=list(base_events))
    finally:
        _stage1_kick_handled_by_gamma_jump = False

    # Keep BOTH boundary samples at t_kick: sol_seg1[-1] holds the pre-kick state
    # (γ = π/2) and sol_seg2[0] holds the post-kick state (γ = π/2 + kick_angle).
    # The duplicate timestamp is what materialises the γ discontinuity in plots.
    t_merged = np.concatenate([sol_seg1.t, sol_seg2.t])
    y_merged = np.concatenate([sol_seg1.y, sol_seg2.y], axis=1)
    return _MergedSol(t_merged, y_merged, sol_seg2.t_events, sol_seg2.y_events)


class _Stage1Flight:
    """What Stage 1 produced: the merged trajectory and where it ended."""
    __slots__ = ("t", "y", "t_meco", "t_separation", "crashed", "crash_time")

    def __init__(self, t, y, t_meco, t_separation, crashed, crash_time):
        self.t = t
        self.y = y
        self.t_meco = t_meco
        self.t_separation = t_separation
        self.crashed = crashed
        self.crash_time = crash_time


def _coast_to_stage_separation(t_meco, state_meco):
    """Unpowered coast from MECO to stage separation.

    Separation is a planned interval after MECO (TIME_First_STAGE_SEPARATION),
    so once MECO itself is known exactly there is nothing left to root-find:
    the segment is integrated to that instant and t_eval is closed on it. That
    is why interrupt_stage_separation -- a 1/0 step function that read the
    latched MECO global -- is gone rather than merely rewritten.

    thrust_Isp() returns F_T = 0 for the whole segment (main_engine_cutoff is
    set and the second engine has not lit), so nothing is burned here and the
    mass at separation is the mass at MECO.
    """
    t0 = float(t_meco)
    t_sep = t0 + r.TIME_First_STAGE_SEPARATION
    t_eval = np.arange(t0, t_sep, sim_params.TIME_STEP)
    if t_eval.size and t_eval[-1] >= t_sep - 1e-12:
        t_eval = t_eval[:-1]
    t_eval = np.append(t_eval, t_sep)      # close the grid exactly on separation

    interrupt_ground_collision.terminal = True
    interrupt_ground_collision.direction = 0
    return solve_ivp(rocket_dynamics,
                     y0=np.asarray(state_meco, dtype=float).copy(),
                     t_span=(t0, t_sep), t_eval=t_eval, max_step=1,
                     events=[interrupt_ground_collision], atol=1e-8)


def _close_logged_burn(t_cut):
    """End the right-hand-side log at a root-found cutoff, as a step.

    rocket_dynamics appends F_T, the pseudo-force magnitudes and t on every
    call, and solve_ivp calls it at trial times beyond the step it accepts --
    past a terminal event's root too, with the engine still on. Interpolated
    onto the output grid, those samples read as up to ~0.9 s of full thrust
    after MECO, and the coast's zero logged at the cutoff instant pulled the
    last samples before it into a ramp. Every results-matrix archive flown
    before 2026-09-26 carries both; they put 5-22 m/s into dv_ideal.

    Drops every entry later than ``t_cut`` -- none belongs to the trajectory
    flown -- and closes the burn with one sample just before the cutoff that
    repeats the last entry at or before it, so the next phase's samples, which
    start at t_cut, make the record a step. Call it at each cutoff before the
    following phase starts logging. The four logs are appended together, so
    they are trimmed together.
    """
    logs = (thrust_history, coriolis_mag_history, centrifugal_mag_history)
    if not all(len(log) == len(time_history) for log in logs):
        raise RuntimeError("right-hand-side logs out of step: "
                           + ", ".join(str(len(log)) for log in logs + (time_history,)))
    keep = [i for i, t in enumerate(time_history) if t <= t_cut]
    if not keep:
        return
    # The latest entry at or before the cutoff; among equal times the one
    # written last, which is the one prepare_monotonic_series keeps.
    last = max(keep, key=lambda i: (time_history[i], i))
    closing = [log[last] for log in logs]
    for log in logs + (time_history,):
        log[:] = [log[i] for i in keep]
    for log, value in zip(logs, closing):
        log.append(value)
    time_history.append(float(np.nextafter(float(t_cut), -np.inf)))


def thrust_on_grid(t_grid, time_log=None, thrust_log=None):
    """The logged thrust interpolated onto an output grid.

    The log (by default this module's time_history / thrust_history) is
    sorted, and the sample written last at an instant wins, as in
    interpolate_to_time: that is the phase starting there. A grid that holds an
    instant twice -- one phase's last point and the next phase's first -- reads
    its first copy just before the instant, so a burn that ends there keeps its
    thrust on the burn side of the step instead of losing half a grid step of
    it to the trapezoid.
    """
    from Plots.plot_state_utils import interpolate_to_time

    tq = np.array(t_grid, dtype=float)
    if tq.size > 1:
        first_copy = np.zeros(tq.size, dtype=bool)
        first_copy[:-1] = tq[1:] == tq[:-1]
        tq[first_copy] = np.nextafter(tq[first_copy], -np.inf)
    return interpolate_to_time(time_history if time_log is None else time_log,
                               thrust_history if thrust_log is None else thrust_log,
                               tq)


def _fly_stage1(initial_state, time_horizon=500.0, use_kick_helper=True):
    """Fly Stage 1 from lift-off to stage separation, in root-found segments.

    Three phases, each its own solve_ivp call, because each ends at a
    discontinuity that must not be latched out of the ODE right-hand side:

        burn    lift-off -> fairing jettison       (STAGE1_BURN_EVENTS)
        burn    fairing jettison -> MECO           (STAGE1_BURN_EVENTS)
        coast   MECO -> MECO + TIME_First_STAGE_SEPARATION, unpowered

    Both hand-offs are read from ``t_events``/``y_events``, NOT from
    ``sol.t[-1]`` / ``sol.y[:, -1]``. With a terminal event scipy truncates
    t_eval at the last grid point at or before the root and does not append the
    root itself, so the grid endpoint would quantise the cutoff to TIME_STEP --
    0.01 s, about 27 kg at mdot_1 -- even with the event working perfectly. The
    y_events state is the interpolated crossing and lands on
    _stage1_burnout_mass() to solver tolerance.

    Shared by run() and run_stage1() so the legacy (apogee_check) and PSO
    architectures cannot stage differently. They previously held two copies of
    this sequence, which is exactly the arrangement CLAUDE.md warns about: a
    fix applied to one dispatcher and not the other.

    Returns a _Stage1Flight. On a crash the trajectory flown so far is still
    returned, so callers can report it.
    """
    global fairing_jettisoned, time_fairing_jettison
    global atmosphere_exited, time_atmosphere_exit
    global main_engine_cutoff, time_main_engine_cutoff

    events = list(STAGE1_BURN_EVENTS)
    segments = []

    def merged(t_meco, t_separation, crashed, crash_time):
        return _Stage1Flight(
            np.concatenate([s.t for s in segments]),
            np.concatenate([s.y for s in segments], axis=1),
            t_meco, t_separation, crashed, crash_time)

    # --- Burn segment A: lift-off ------------------------------------------
    if use_kick_helper:
        sol = _run_stage1a_with_kick(0, time_horizon, initial_state,
                                     base_events=events)
    else:
        sol = simulate_trajectory(0, time_horizon, initial_state, False, False,
                                  override_events=events)
    segments.append(sol)
    if len(sol.t_events[EV_CRASH]) > 0:
        return merged(None, None, True, float(sol.t_events[EV_CRASH][0]))

    # --- Burn segment B: after fairing jettison ----------------------------
    if len(sol.t_events[EV_FAIRING]) > 0:
        t_fair = float(sol.t_events[EV_FAIRING][0])
        state_fair = np.asarray(sol.y_events[EV_FAIRING][0], dtype=float).copy()
        state_fair[4] -= r.M_FAIRING
        fairing_jettisoned = True
        time_fairing_jettison = t_fair
        # The jettison IS the atmosphere exit, and this event time is the only
        # trustworthy record of it -- see the note in rocket_dynamics.
        atmosphere_exited = True
        time_atmosphere_exit = t_fair
        if sim_params.EVENTS_PRINT:
            print(f"Fairing jettisoned at t = {t_fair:.2f} s, "
                  f"alt = {(state_fair[1] - c.R_EARTH)/1e3:.1f} km")

        sol = simulate_trajectory(t_fair, time_horizon - t_fair, state_fair,
                                  False, False, override_events=events)
        segments.append(sol)
        if len(sol.t_events[EV_CRASH]) > 0:
            return merged(None, None, True, float(sol.t_events[EV_CRASH][0]))

    # --- MECO ---------------------------------------------------------------
    if len(sol.t_events[EV_MECO]) == 0:
        # The velocity ceiling or the time horizon ended Stage 1 before the tank
        # ran dry, so there is no cutoff to coast from. Hand back what was flown.
        return merged(None, float(sol.t[-1]), False, None)

    t_meco = float(sol.t_events[EV_MECO][0])
    state_meco = np.asarray(sol.y_events[EV_MECO][0], dtype=float)
    main_engine_cutoff = True
    time_main_engine_cutoff = t_meco
    if sim_params.EVENTS_PRINT:
        print(f"Main engine cutoff at t = {t_meco:.4f} s "
              f"(m = {state_meco[4]:.3f} kg, target {_stage1_burnout_mass():.3f} kg)")
    _close_logged_burn(t_meco)

    # --- Coast to stage separation -----------------------------------------
    sol_coast = _coast_to_stage_separation(t_meco, state_meco)
    segments.append(sol_coast)
    if len(sol_coast.t_events[0]) > 0:
        return merged(t_meco, None, True, float(sol_coast.t_events[0][0]))
    # interrupt_ground_collision fires only 1 km below the surface (the margin keeps
    # lift-off, at h = 0, clear of it), and Stage 2's crash event fires only on a
    # downward crossing of the surface. A Stage 1 that ends between the two used to
    # hand Stage 2 a state underground, which neither caught: under the exponential
    # atmosphere the vehicle braked to v = 0 there and the integrator crawled for
    # ever (2026-12-04, A_apollo at gamma_p = 1.517 rad: separation at h = -629 m).
    below = np.nonzero(sol_coast.y[1] < c.R_EARTH)[0]
    if below.size:
        return merged(t_meco, None, True, float(sol_coast.t[below[0]]))

    return merged(t_meco, float(sol_coast.t[-1]), False, None)


# ===========================================================================
# apogee_check with APOGEE_CHECK_COAST_FRAME = "rotating"
# ===========================================================================

# Longest coast searched for the next apoapsis [s]: more than one orbit, so a
# state just past apoapsis still finds the next one.
_APOAPSIS_COAST_HORIZON_S = 8000.0


def _coast_rates(t, y):
    """The coast every population-based architecture flies: pso_coast_solver's
    Stage-2 ODE with the engine off -- no drag, pseudo-forces per
    _pseudo_forces_active(). Imported here because that module imports this one."""
    from Simulation import pso_coast_solver as pcs
    return pcs._stage2_ode_guidance(t, y, 0.0, r.ISP_2, None)


def _coast_to_apoapsis(t0, y0, t_eval_step=None, horizon=_APOAPSIS_COAST_HORIZON_S,
                       stop_at_apoapsis=True):
    """Ballistic coast from (t0, y0) in the rotating frame, to the next apoapsis
    (gamma crossing zero downwards) or to ``horizon``.

    The step sequence does not depend on ``t_eval``, so the cutoff search (no
    output grid) and the flown coast (TIME_STEP grid) reach the same apoapsis
    to the last bit. Tolerances are pso_coast_solver's.
    """
    from Simulation import pso_coast_solver as pcs

    def apoapsis(t, y):
        return y[3]
    apoapsis.terminal, apoapsis.direction = True, -1

    def crash(t, y):
        return y[1] - c.R_EARTH
    crash.terminal, crash.direction = True, -1

    t_eval = None
    if t_eval_step is not None:
        t_eval = np.arange(t0 + t_eval_step, t0 + horizon, t_eval_step)
        # arange can round its last point past t0 + horizon, which solve_ivp refuses.
        t_eval = t_eval[t_eval <= t0 + horizon]
    events = [crash, apoapsis] if stop_at_apoapsis else [crash]
    return solve_ivp(_coast_rates, (t0, t0 + horizon), np.asarray(y0, dtype=float)[:5],
                     t_eval=t_eval, events=events, rtol=pcs._RTOL, atol=pcs._ATOL,
                     max_step=pcs._MAX_STEP)


def _apoapsis_radius_miss(t0, y0, r_target):
    """Radius of the rotating-frame coast's next apoapsis minus r_target [m];
    -r_target when the coast crashes or finds no apoapsis within the horizon."""
    sol = _coast_to_apoapsis(t0, y0)
    if len(sol.t_events[1]) == 0:
        return -r_target
    return float(sol.y_events[1][0][1]) - r_target


# Position of interrupt_single_burn_traj in simulate_trajectory's Stage-2 event list.
_SINGLE_BURN_EVENT = 3


def _finish_single_burn_rotating(sol_1, sol_2, fairing_in_mass):
    """Cutoff, coast and circularisation of apogee_check in the rotating frame.

    ``sol_2`` ended at the event of interrupt_single_burn_traj, whose Kepler apogee is
    computed from the state converted with the exact planar transform
    (_apogee_check_inertial_state: the launch-site speed w*r*cos(lat) added along-track
    and the flight-path angle rotated with the vector), the same credit the
    rotating-frame pseudo-forces carry. That apogee is therefore the apoapsis the
    rotating-frame coast reaches, and the event is SECO. Until 2026-10-28 the angle was
    kept (gamma_eci = gamma), the event fired early while the vehicle climbed, and SECO
    was root-found on the coast's apoapsis; the two agree to metres at the optimum
    kick (dev-notes/exact_conversion_check.py).
    The coast to the apoapsis is flown on the other architectures' coast ODE,
    and the impulsive burn there goes to their insertion target:
    v_circular_rotating at the apoapsis radius, gamma 0.

    Returns run()'s 11-tuple.
    """
    global TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL, second_stage_cutoff
    global CRASH_DETECTED, CRASH_TIME, TIME_CIRCULARISATION, FINAL_STATE_INERTIAL
    global STATE_INSERTION

    def logs():
        return (np.array(thrust_history), np.array(time_history), np.array(alpha_history),
                np.array(alpha_time_history), np.array(coriolis_mag_history),
                np.array(centrifugal_mag_history))

    def infeasible(t_out, y_out):
        return (t_out, y_out, None, 9999999.0, 9999999.0) + logs()

    r_target = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    t_a = float(sol_2.t[-1])
    y_a = np.asarray(sol_2.y[:, -1], dtype=float)
    t_asc = np.concatenate((sol_1.t, sol_2.t))
    y_asc = np.concatenate((sol_1.y, sol_2.y), axis=1)

    # The event is the cut-off: the exact conversion makes its Kepler apogee the apoapsis
    # the coast reaches. Read the crossing from t_events/y_events, not from sol_2.t[-1]:
    # with a terminal event scipy truncates t_eval at the last grid point at or before
    # the root, up to TIME_STEP early (0.2-0.9 km of apoapsis here).
    if len(sol_2.t_events[_SINGLE_BURN_EVENT]) > 0:
        t_seco = float(sol_2.t_events[_SINGLE_BURN_EVENT][0])
        y_seco = np.asarray(sol_2.y_events[_SINGLE_BURN_EVENT][0], dtype=float)
        if t_seco > t_a:
            t_asc = np.concatenate((t_asc, [t_seco]))
            y_asc = np.concatenate((y_asc, y_seco[:, None]), axis=1)
    else:
        t_seco, y_seco = t_a, y_a

    # --- coast to the apoapsis and the impulsive burn to the target
    coast = _coast_to_apoapsis(t_seco, y_seco,
                               t_eval_step=sim_params.TIME_STEP if SINGLE_BURN_FULL_SIMULATION
                               else None)
    if len(coast.t_events[0]) > 0 or len(coast.t_events[1]) == 0:
        return infeasible(t_asc, y_asc)
    t_apo = float(coast.t_events[1][0])
    y_apo = np.asarray(coast.y_events[1][0], dtype=float)

    v_target = earth_rot.v_circular_rotating(y_apo[1], LAUNCH_LATITUDE_RAD,
                                             sim_params.ENABLE_EARTH_ROTATION)
    dv_signed = v_target - y_apo[2]
    delta_v = abs(dv_signed)

    m_propellant_left = y_seco[4] - (r.M_STRUCTURE_2 + r.M_PAYLOAD + fairing_in_mass)
    m_propellant_used = r.M_PROP_2 - m_propellant_left
    m_propellant_required = y_apo[4] * (1 - np.exp(-delta_v / (c.G_0 * r.ISP_2)))
    if m_propellant_required < m_propellant_left:
        m_propellant_total_used_2nd_stage = m_propellant_used + m_propellant_required
    else:
        m_propellant_total_used_2nd_stage = 999999999.
    if calculate_burn_time(y_apo[4], delta_v) > sim_params.MAX_ACCEPTED_BURN_TIME:
        m_propellant_total_used_2nd_stage = 999999999.
    alt_stop = y_seco[1] - c.R_EARTH

    if sim_params.EVENTS_PRINT:
        print(f"    [rotating coast] SECO T+{t_seco:.3f} s, "
              f"apoapsis {(y_apo[1] - c.R_EARTH)/1e3:.3f} km at T+{t_apo:.1f} s, "
              f"dv {dv_signed:+.2f} m/s -> objective {m_propellant_total_used_2nd_stage}")

    if not SINGLE_BURN_FULL_SIMULATION:
        return (t_asc, y_asc, alt_stop, delta_v, m_propellant_total_used_2nd_stage) + logs()

    TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = t_seco
    TIME_CIRCULARISATION = t_apo
    FINAL_STATE_INERTIAL = False
    second_stage_cutoff = True
    _close_logged_burn(t_seco)
    # The coast is flown by _coast_to_apoapsis, which logs nothing, so no later
    # sample opens the step _close_logged_burn leaves: the record held the
    # burn's last 934 kN through the whole coast. Log the coast's start here.
    # The pseudo-force magnitudes keep their last value, as before.
    thrust_history.append(0.0)
    coriolis_mag_history.append(coriolis_mag_history[-1] if coriolis_mag_history else 0.0)
    centrifugal_mag_history.append(centrifugal_mag_history[-1] if centrifugal_mag_history
                                   else 0.0)
    time_history.append(float(t_seco))

    print("\t* Optimal altitude to stop burning: \t\t", alt_stop / 1000, "km")
    print("\t* Optimal time to stop burning: \t\t", t_seco, "s")
    print("\t* Coast to apoapsis (rotating frame): \t\t", t_apo - t_seco, "s")
    print("\t* Circularisation delta-v (signed): \t\t", dv_signed, "m/s")
    print("\t* Propellant required by circularization:\t", m_propellant_required, "kg")
    print("\t* Total propellant used: \t\t\t", m_propellant_total_used_2nd_stage, "kg")

    state_4 = y_apo.copy()
    state_4[2] = v_target
    state_4[4] -= m_propellant_required
    STATE_INSERTION = state_4.copy()
    after = _coast_to_apoapsis(t_apo, state_4, t_eval_step=sim_params.TIME_STEP,
                               horizon=sim_params.DURATION_AFTER_SIMULATION,
                               stop_at_apoapsis=False)
    t_out = np.concatenate((t_asc, coast.t, [t_apo, t_apo], after.t))
    y_out = np.concatenate((y_asc, coast.y, y_apo[:, None], state_4[:, None], after.y), axis=1)
    if len(after.t_events[0]) > 0:
        CRASH_DETECTED = True
        CRASH_TIME = float(after.t_events[0][0])
        return (t_out, y_out, None, None, None) + logs()
    return (t_out, y_out, alt_stop, delta_v, m_propellant_total_used_2nd_stage) + logs()


def run(initial_kick_angle, azimuth_override=None):
    """
    Main function to run the rocket trajectory simulation with coasting single burn.
    
    Parameters:
    -----------
    initial_kick_angle : float
        Initial kick angle for gravity turn [rad]
        
    Returns:
    --------
    time_steps_simulation : array
        Time steps of the simulation [s]
    data : array
        State data over time
    alt_stopped : float or None
        Altitude where engine stopped [m]
    delta_v : float
        Delta-v required for circularization [m/s]
    m_propellant_total_used_2nd_stage : float
        Total propellant used in 2nd stage [kg]
    """
    global time_kick_start, kick_performed, _stage1_kick_handled_by_gamma_jump
    global _STAGE1_HOLD_PITCH
    global main_engine_cutoff
    global second_engine_ignition, stage_2_burnt, time_main_engine_cutoff
    global second_stage_cutoff, flag_falling_single_burn, current_kick_angle
    global atmosphere_exited, guidance_phase_active, time_atmosphere_exit
    global last_guidance_update_time, guidance_coefficients
    global apollo_coefficients_frozen, apollo_freeze_time, apollo_previous_tgo, lts_previous_tgo
    global cpr_theta_dot, cpr_t_start
    global thrust_history, time_history
    global alpha_history, alpha_time_history, theta_history, theta_time_history
    global tgo_history, tgo_time_history
    global coriolis_mag_history, centrifugal_mag_history
    global cross_heading_counter_force_history, cross_heading_accel_history
    global fairing_jettisoned, time_fairing_jettison
    global peg_A, peg_B, peg_T, peg_t_epoch, peg_frozen
    global peg_new_vgo_r, peg_new_vgo_theta, peg_new_L0, peg_new_tgo
    global peg_new_t_lambda, peg_new_lambda_r, peg_new_t_epoch, peg_new_frozen
    global exp_shoot_a, exp_shoot_b, exp_shoot_epoch
    global CRASH_DETECTED, CRASH_TIME
    global LAUNCH_AZIMUTH, LAUNCH_AZIMUTH_INERTIAL, LAUNCH_LATITUDE_RAD, LAUNCH_ROTATION_SPEED
    global AZIMUTH_MODE_USED
    global LAST_ACHIEVED_INCLINATION_DEG, LAST_INCLINATION_DRIFT_DEG
    global LAST_DIRECT_MECO, LAST_DIRECT_INSERTION_REACHED
    global PROPAGATING_IN_INERTIAL_FRAME, TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL
    global FINAL_STATE_INERTIAL, TIME_CIRCULARISATION, STATE_INSERTION
    global _isp1_last_update_time, _isp1_current
    global _thrust1_last_update_time, _thrust1_current
    global time_raise
    global _IN_PSO_STAGE1

    #===================================================
    # Reset global variables
    #===================================================
    reset_stage1_ramp_state()   # restart the Stage-1 Isp/thrust ramp from sea level
    FINAL_STATE_INERTIAL = False
    TIME_CIRCULARISATION = None
    STATE_INSERTION = None
    _IN_PSO_STAGE1 = False   # legacy run() path: CPR Stage-1 behaviour is active
    # apogee_check integrates both stages through rocket_dynamics, so it can carry
    # the pseudo-forces for the whole ascent.
    set_pseudo_forces_for_run(True)
    time_kick_start = None
    kick_performed = False
    _stage1_kick_handled_by_gamma_jump = False
    _STAGE1_HOLD_PITCH = None
    main_engine_cutoff = False
    second_engine_ignition = False
    stage_2_burnt = False
    time_main_engine_cutoff = None
    second_stage_cutoff = False
    flag_falling_single_burn = False
    PROPAGATING_IN_INERTIAL_FRAME = False
    current_kick_angle = initial_kick_angle  # Store for use in dynamics
    time_raise = sim_params.DURATION_INITIAL_KICK / 2.0  # Re-derive in case param changed

    _check_earth_rotation_model()
    LAUNCH_AZIMUTH = np.deg2rad(90.0)
    LAUNCH_AZIMUTH_INERTIAL = np.deg2rad(90.0)
    LAUNCH_LATITUDE_RAD = np.deg2rad(sim_params.LAUNCH_LATITUDE)
    LAUNCH_ROTATION_SPEED = 0.0
    AZIMUTH_MODE_USED = "corrected"

    LAST_ACHIEVED_INCLINATION_DEG = np.nan
    LAST_INCLINATION_DRIFT_DEG = np.nan

    if sim_params.ENABLE_EARTH_ROTATION:
        (LAUNCH_AZIMUTH,
         LAUNCH_AZIMUTH_INERTIAL,
         LAUNCH_ROTATION_SPEED) = earth_rot.select_launch_azimuth(
            sim_params.TARGET_ORBIT_INCLINATION,
            sim_params.LAUNCH_LATITUDE,
            sim_params.TARGET_ORBITAL_ALTITUDE,
        )
        if azimuth_override is not None:
            LAUNCH_AZIMUTH = azimuth_override
            LAUNCH_AZIMUTH_INERTIAL = azimuth_override
        AZIMUTH_MODE_USED = getattr(sim_params, "AZIMUTH_INCLINATION_MODE", "formula_compare")
    
    # Reset guidance phase variables
    atmosphere_exited = False
    guidance_phase_active = False
    time_atmosphere_exit = None
    time_guidance_start = None
    last_guidance_update_time = 0.0
    guidance_coefficients = [0.0, 0.0, 0.0, 0.0]
    apollo_coefficients_frozen = False
    apollo_freeze_time = None
    apollo_previous_tgo = None
    lts_previous_tgo = None
    cpr_theta_dot = None
    cpr_t_start = None

    # Reset fairing state
    fairing_jettisoned = False
    time_fairing_jettison = None

    # Reset PEG state
    peg_A = peg_B = 0.0
    peg_T = peg_t_epoch = None
    peg_frozen = False

    # Reset PEG_new state
    peg_new_vgo_r = peg_new_vgo_theta = 0.0
    peg_new_L0 = 1.0
    peg_new_tgo = peg_new_t_epoch = None
    peg_new_t_lambda = peg_new_lambda_r = 0.0
    peg_new_frozen = False

    # Reset exponential-shooting state
    exp_shoot_a = exp_shoot_b = exp_shoot_epoch = None

    # Reset thrust, pseudo-force, and time history
    thrust_history = []
    coriolis_mag_history = []
    centrifugal_mag_history = []
    cross_heading_counter_force_history = []
    cross_heading_accel_history = []
    time_history = []
    
    # Reset steering angle and pitch angle history
    alpha_history = []
    alpha_time_history = []
    theta_history = []
    theta_time_history = []

    # Reset Apollo t_go history
    tgo_history = []
    tgo_time_history = []

    # Reset crash detection flags
    CRASH_DETECTED = False
    CRASH_TIME = None

    # Reset stage-1 Isp linear-ramp state
    _isp1_last_update_time = 0.0
    _isp1_current = r.ISP_1_SL

    # Reset stage-1 thrust linear-ramp state
    _thrust1_last_update_time = 0.0
    _thrust1_current = r.F_THRUST_1_SL

    #===================================================
    # Simulation until stage separation
    #===================================================

    # Define initial state
    initial_mass = (r.M_STRUCTURE_1 + r.M_PROP_1 + r.M_STRUCTURE_2 +
                   r.M_PROP_2 + r.M_PAYLOAD)
    if not sim_params.INCLUDE_DRAG:
        # No atmosphere ⇒ launch without the fairing (it is never carried). Pre-
        # jettison it and drop M_FAIRING (a subset of M_STRUCTURE_1) from launch mass.
        fairing_jettisoned = True
        initial_mass -= r.M_FAIRING
    initial_state_1 = [0., c.R_EARTH, 0., np.deg2rad(90.), initial_mass]

    # Define time of simulation 1
    time_1 = 500.

    # === Stage 1: lift-off to stage separation ===
    # Flown by the shared helper, so this path and run_stage1() cannot diverge.
    # KICK_PROFILE_MODE is honoured here and only here -- run_stage1() is always
    # the instantaneous gamma jump.
    _instantaneous_kick = (
        getattr(sim_params, 'KICK_PROFILE_MODE', 'triangular') != 'triangular')
    # GRAVITY_TURN_KICK = "pitch_hold" replaces the kick profile: the helper flies it.
    # Legacy CPR flies no gravity-turn kick (it starts its ramp at the kick time).
    _hold_kick = _gravity_turn_pitch_hold()
    if _hold_kick and sim_params.GUIDANCE_MODE == "cpr":
        raise ValueError("GRAVITY_TURN_KICK='pitch_hold' with the legacy CPR of run(): "
                         "that law flies no gravity-turn kick")
    if (sim_params.GUIDANCE_MODE == "gravity_turn"
            and getattr(sim_params, "GT_STAGE2_PITCH_HOLD", False)):
        raise ValueError("GT_STAGE2_PITCH_HOLD: run()'s gravity-turn second stage has no "
                         "Stage-2 pitch-and-hold (pso_coast and direct do)")
    stage1 = _fly_stage1(initial_state_1, time_1,
                         use_kick_helper=_instantaneous_kick or _hold_kick)

    if stage1.crashed:
        CRASH_DETECTED = True
        CRASH_TIME = stage1.crash_time
        thrust_data = np.array(thrust_history)
        time_thrust = np.array(time_history)
        alpha_data = np.array(alpha_history)
        alpha_time_data = np.array(alpha_time_history)
        coriolis_mag_data = np.array(coriolis_mag_history)
        centrifugal_mag_data = np.array(centrifugal_mag_history)
        return stage1.t, stage1.y, None, None, 9999999.0, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

    # Kept under the old name: everything below reads only .t and .y.
    sol_1 = stage1

    #===================================================
    # Simulation after stage separation
    #===================================================
    
    # Define new initial state
    initial_state_2 = sol_1.y[:, -1]

    # Adjust mass -> perform stage separation.
    # Always drop only the actual Stage-1 structure (M_STRUCTURE_1 - M_FAIRING).
    # If the fairing was already jettisoned in Stage 1, it is not in the mass at this
    # point, so the result is correct. If the fairing is still on (atmosphere exit in
    # Stage 2), Stage 2 starts with M_FAIRING included and drops it later.
    initial_state_2[4] = initial_state_2[4] - (r.M_STRUCTURE_1 - r.M_FAIRING)
    
    # Define time of simulation 2
    init_time_2 = sol_1.t[-1]
    time_2 = 4000.
    
    if not fairing_jettisoned:
        # === Stage 2A: burn with fairing until jettison (atmosphere exit) or normal end ===
        # Fairing interrupt fires when atmosphere_exited becomes True in Stage 2.
        # Event indices: fairing=0, radius=1, burnt=2, crash=3, single=4, horiz=5
        sol_2a = simulate_trajectory(init_time_2, time_2, initial_state_2, False, False,
            override_events=[interrupt_fairing_jettison, interrupt_radius_check,
                             interrupt_stage_2_burnt, interrupt_ground_collision,
                             interrupt_single_burn_traj, interrupt_horizontal_check])

        if len(sol_2a.t_events[3]) > 0:  # crash in Stage 2A (index 3 = ground collision)
            CRASH_DETECTED = True
            CRASH_TIME = sol_2a.t_events[3][0]
            data = np.concatenate((sol_1.y, sol_2a.y), axis=1)
            time_steps_simulation = np.concatenate((sol_1.t, sol_2a.t))
            thrust_data = np.array(thrust_history)
            time_thrust = np.array(time_history)
            alpha_data = np.array(alpha_history)
            alpha_time_data = np.array(alpha_time_history)
            coriolis_mag_data = np.array(coriolis_mag_history)
            centrifugal_mag_data = np.array(centrifugal_mag_history)
            return time_steps_simulation, data, None, None, 9999999.0, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

        if len(sol_2a.t_events[0]) > 0:  # fairing jettison fired in Stage 2A
            fairing_jettisoned = True
            time_fairing_jettison = sol_2a.t[-1]
            atmosphere_exited = True
            time_atmosphere_exit = time_fairing_jettison
            initial_state_2b = sol_2a.y[:, -1].copy()
            initial_state_2b[4] -= r.M_FAIRING
            if sim_params.EVENTS_PRINT:
                print(f"Fairing jettisoned in Stage 2 at t = {time_fairing_jettison:.1f} s, "
                      f"alt = {(initial_state_2b[1] - c.R_EARTH)/1e3:.1f} km")

            # === Stage 2B: continue burn without fairing until normal end ===
            sol_2b = simulate_trajectory(time_fairing_jettison, time_2,
                                          initial_state_2b, False, True)

            if len(sol_2b.t_events[2]) > 0:  # crash in Stage 2B (index 2 = ground collision)
                CRASH_DETECTED = True
                CRASH_TIME = sol_2b.t_events[2][0]
                t_combined = np.concatenate([sol_1.t, sol_2a.t, sol_2b.t])
                y_combined = np.concatenate([sol_1.y, sol_2a.y, sol_2b.y], axis=1)
                thrust_data = np.array(thrust_history)
                time_thrust = np.array(time_history)
                alpha_data = np.array(alpha_history)
                alpha_time_data = np.array(alpha_time_history)
                coriolis_mag_data = np.array(coriolis_mag_history)
                centrifugal_mag_data = np.array(centrifugal_mag_history)
                return t_combined, y_combined, None, None, 9999999.0, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

            # Merge Stage 2A and 2B; downstream crash check at t_events[2] still works
            class _Sol2:
                t = np.concatenate([sol_2a.t, sol_2b.t])
                y = np.concatenate([sol_2a.y, sol_2b.y], axis=1)
                t_events = sol_2b.t_events
                y_events = sol_2b.y_events

            sol_2 = _Sol2()

        else:
            # Orbit/burnout reached before atmosphere exit — fairing never dropped.
            # Crash already handled above; patch t_events for the downstream check.
            sol_2a.t_events = [[], [], [], [], []]
            sol_2 = sol_2a

    else:
        # === Normal Stage 2: fairing already dropped in Stage 1 ===
        sol_2 = simulate_trajectory(init_time_2, time_2, initial_state_2, False, True)

        if len(sol_2.t_events[2]) > 0:  # interrupt_ground_collision fired in stage 2
            CRASH_DETECTED = True
            CRASH_TIME = sol_2.t_events[2][0]
            data = np.concatenate((sol_1.y, sol_2.y), axis=1)
            time_steps_simulation = np.concatenate((sol_1.t, sol_2.t))
            thrust_data = np.array(thrust_history)
            time_thrust = np.array(time_history)
            alpha_data = np.array(alpha_history)
            alpha_time_data = np.array(alpha_time_history)
            coriolis_mag_data = np.array(coriolis_mag_history)
            centrifugal_mag_data = np.array(centrifugal_mag_history)
            return time_steps_simulation, data, None, None, 9999999.0, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

    data = np.concatenate((sol_1.y, sol_2.y), axis=1)
    time_steps_simulation = np.concatenate((sol_1.t, sol_2.t))

    # --- Process results for coasting single burn ---
    r_stop = sol_2.y[1, -1]
    v_stop = sol_2.y[2, -1]
    gamma_stop = sol_2.y[3, -1]
    # Diagnostic only: resolves the state on the launch azimuth at the launch
    # latitude, which the dynamics never do (planar_pseudoforce_rates).
    lat_stop = LAUNCH_LATITUDE_RAD
    heading_stop = LAUNCH_AZIMUTH

    # Calculate altitude to stop burning
    alt_stop = r_stop - c.R_EARTH

    if sim_params.ENABLE_EARTH_ROTATION:
        LAST_ACHIEVED_INCLINATION_DEG = earth_rot.achieved_inclination_from_local_state(
            v_stop,
            gamma_stop,
            heading_stop,
            lat_stop,
            r_stop,
        )
        LAST_INCLINATION_DRIFT_DEG = LAST_ACHIEVED_INCLINATION_DEG - sim_params.TARGET_ORBIT_INCLINATION

    # Convert from rotating frame to inertial frame for orbital mechanics.
    v_stop, gamma_stop = _apogee_check_inertial_state(v_stop, gamma_stop, LAUNCH_LATITUDE_RAD, r_stop)
    
    # Calculate orbital elements at stop
    a_stop, e_stop, r_apo_stop, r_peri_stop, orbit_period_stop = get_orbital_elements(
        r_stop, v_stop, gamma_stop)

    if sim_params.EVENTS_PRINT:
        print(f"\n  [ORBIT @ MECO] alt={alt_stop/1000:.2f} km, v_inertial={v_stop:.2f} m/s, "
              f"gamma_inertial={np.rad2deg(gamma_stop):.2f} deg")
        print(f"    a={a_stop/1000:.2f} km, e={e_stop:.4f}, "
              f"apo={(r_apo_stop-c.R_EARTH)/1000:.2f} km, peri={(r_peri_stop-c.R_EARTH)/1000:.2f} km")

    epsilon = (c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE) * sim_params.APOGEE_MATCH_TOL_FRAC
    diff = abs(r_apo_stop - (c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE))

    if sim_params.EVENTS_PRINT:
        print(f"    apogee target diff = {diff/1000:.2f} km (tol = {epsilon/1000:.2f} km)")

    coast_frame = getattr(sim_params, "APOGEE_CHECK_COAST_FRAME", "inertial")
    if coast_frame not in ("inertial", "rotating"):
        raise ValueError("APOGEE_CHECK_COAST_FRAME must be 'inertial' or 'rotating', got %r"
                         % (coast_frame,))
    if diff < epsilon and coast_frame == "rotating":
        # The conversion-based cutoff above only brackets SECO from below here.
        return _finish_single_burn_rotating(
            sol_1, sol_2, r.M_FAIRING if not fairing_jettisoned else 0.0)

    if diff < epsilon:
        # ----- Calculate delta v -----
        # Circularise at the ACHIEVED apogee radius so the post-burn orbit is
        # exactly circular at whatever apogee was reached (not the nominal target).
        v_desired = np.sqrt(c.MU_EARTH / r_apo_stop)

        # Get velocity at apogee
        v_apo = np.sqrt(c.MU_EARTH * a_stop * (1 - e_stop**2)) / r_apo_stop

        delta_v = np.abs(v_apo - v_desired)

        # ----- Calculate total propellant required -----
        fairing_in_mass = r.M_FAIRING if not fairing_jettisoned else 0.0
        m_propellant_left = sol_2.y[4, -1] - (r.M_STRUCTURE_2 + r.M_PAYLOAD + fairing_in_mass)
        m_propellant_used = r.M_PROP_2 - m_propellant_left
        m_propellant_required = sol_2.y[4, -1] * (1 - np.exp(-delta_v / 
                                                    (c.G_0 * r.ISP_2)))

        # Check if the propellant required is less than the propellant left
        if m_propellant_required < m_propellant_left:
            m_propellant_total_used_2nd_stage = m_propellant_used + m_propellant_required
        else:
            m_propellant_total_used_2nd_stage = 999999999.

        # Calculate burn time for that delta_v
        burn_time_delta_v = calculate_burn_time(sol_2.y[4, -1], delta_v)
        if burn_time_delta_v > sim_params.MAX_ACCEPTED_BURN_TIME:
            m_propellant_total_used_2nd_stage = 999999999.

        if sim_params.EVENTS_PRINT:
            print(f"    delta_v={delta_v:.2f} m/s, m_prop_required={m_propellant_required:.1f} kg, "
                  f"m_prop_left={m_propellant_left:.1f} kg, burn_time={burn_time_delta_v:.1f} s "
                  f"(max={sim_params.MAX_ACCEPTED_BURN_TIME:.1f} s)")
            print(f"    -> objective = {m_propellant_total_used_2nd_stage}")

        if not SINGLE_BURN_FULL_SIMULATION:
            # Penalise kick angles whose coast phase would crash before reaching
            # apogee: rocket heading toward perigee (gamma < 0) that is inside Earth.
            if gamma_stop < 0 and r_peri_stop < c.R_EARTH:
                m_propellant_total_used_2nd_stage = 9999999.0
                if sim_params.EVENTS_PRINT:
                    print(f"    -> overridden to 9999999.0 (gamma_stop<0 and r_peri_stop<R_EARTH)")
            thrust_data = np.array(thrust_history)
            time_thrust = np.array(time_history)
            alpha_data = np.array(alpha_history)
            alpha_time_data = np.array(alpha_time_history)
            coriolis_mag_data = np.array(coriolis_mag_history)
            centrifugal_mag_data = np.array(centrifugal_mag_history)
            return time_steps_simulation, data, alt_stop, delta_v, m_propellant_total_used_2nd_stage, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data
        else:
            TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = sol_2.t[-1]
            # No `r.C_D = 0.` here any more (removed 2026-09-30). It never
            # reached the flight -- atm.drag_force bound C_D=0.3 as a default
            # when it was imported -- but Auxiliary.losses, imported lazily
            # after the flight, bound 0 instead, and every archived apogee_check
            # budget recorded no drag loss (gt_apogee: 34.9 m/s).
            FINAL_STATE_INERTIAL = bool(sim_params.ENABLE_EARTH_ROTATION)

            # Print result of masses
            print("\t* Optimal altitude to stop burning: \t\t", alt_stop / 1000, "km")
            print("\t* Optimal time to stop burning: \t\t", 
                  TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL, "s")
            print("\t* Optimal delta-v: \t\t\t\t", delta_v, "m/s")
            print("\nPropellant Overview of 2nd Stage:")
            print("\t* Propellant left: \t\t\t\t", m_propellant_left, "kg")
            print("\t* Propellant used: \t\t\t\t", m_propellant_used, "kg")
            print("\t* Propellant required by circularization:\t", 
                  m_propellant_required, "kg")
            print("\t* Total propellant used: \t\t\t", 
                  m_propellant_total_used_2nd_stage, "kg")
            print("\t* Possible Payload: \t\t\t\t", 
                  (r.M_PROP_2 - m_propellant_total_used_2nd_stage), "kg")

            # ----- Simulate the rest of the trajectory -----
            # 1. Coasting
            second_stage_cutoff = True
            # .copy() -- NOT a view. The frame conversion just below writes v and
            # gamma back through this array, and sol_2.y is concatenated into the
            # returned trajectory, so a view silently rewrote the ASCENT's own
            # last sample into the inertial frame: v stepped 7457 -> 7878 m/s at
            # SECO (the ECEF->ECI term at 28.5 deg latitude) and the delta-v
            # budget, which integrates up to t_seco, read the converted value as
            # the achieved velocity.
            initial_state_3 = sol_2.y[:, -1].copy()

            # If Earth rotation is enabled, the ascent state is in rotating-frame
            # speed/flight-path-angle. Convert to inertial components before coast
            # propagation and circularization so post-SECO dynamics are consistent
            # with the orbital-element and delta-v calculations above.
            if sim_params.ENABLE_EARTH_ROTATION:
                v_eci_3, gamma_eci_3 = get_inertial_state_components(
                    initial_state_3[1],
                    initial_state_3[2],
                    initial_state_3[3],
                    LAUNCH_LATITUDE_RAD,
                )
                initial_state_3[2] = v_eci_3
                initial_state_3[3] = gamma_eci_3
            
            init_time_3 = sol_2.t[-1]
            time_3 = get_time_until_apogee(e_stop, initial_state_3[3],
                                           initial_state_3[2], orbit_period_stop,
                                           a_stop, initial_state_3[1])

            print("\n[COAST DIAGNOSTICS]")
            print(f"  SECO time         : T+{init_time_3:.2f} s")
            print(f"  SECO altitude     : {(initial_state_3[1] - c.R_EARTH)/1000:.2f} km")
            print(f"  gamma_stop        : {np.rad2deg(initial_state_3[3]):.4f} deg")
            print(f"  e_stop            : {e_stop:.6f}")
            print(f"  r_peri_stop       : {(r_peri_stop - c.R_EARTH)/1000:.2f} km (above Earth surface)")
            print(f"  r_apo_stop        : {(r_apo_stop - c.R_EARTH)/1000:.2f} km")
            print(f"  orbit_period      : {orbit_period_stop:.2f} s ({orbit_period_stop/60:.2f} min)")
            print(f"  time_3 (coast)    : {time_3:.2f} s ({time_3/60:.2f} min)")
            print(f"  Expected T/2      : {orbit_period_stop/2:.2f} s")
            
            # The state has been converted to the inertial frame above.
            # Mark that we are now propagating in the inertial frame so
            # pseudo-forces (Coriolis / centrifugal) are automatically
            # skipped by rocket_dynamics().
            PROPAGATING_IN_INERTIAL_FRAME = True

            # The coast is flown from sol_2's last grid point, so that is the
            # cutoff; sol_2's trial samples past it had the engine on.
            _close_logged_burn(init_time_3)
            sol_3 = simulate_trajectory(init_time_3, time_3, initial_state_3,
                                       False, False)

            if len(sol_3.t_events[0]) > 0:  # interrupt_ground_collision in coast
                CRASH_DETECTED = True
                CRASH_TIME = sol_3.t_events[0][0]
                data = np.concatenate((sol_1.y, sol_2.y, sol_3.y), axis=1)
                time_steps_simulation = np.concatenate((sol_1.t, sol_2.t, sol_3.t))
                thrust_data = np.array(thrust_history)
                time_thrust = np.array(time_history)
                alpha_data = np.array(alpha_history)
                alpha_time_data = np.array(alpha_time_history)
                coriolis_mag_data = np.array(coriolis_mag_history)
                centrifugal_mag_data = np.array(centrifugal_mag_history)
                return time_steps_simulation, data, None, None, None, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

            print(f"  Sol_3 ended at    : T+{sol_3.t[-1]:.2f} s  "
                  f"alt={( sol_3.y[1,-1] - c.R_EARTH)/1000:.2f} km  "
                  f"gamma={np.rad2deg(sol_3.y[3,-1]):.3f} deg")

            # 2. Circularization burn (instantaneous delta-v)
            # .copy() for the same reason: the impulsive burn and the propellant
            # debit below would otherwise be written onto the COAST's last
            # sample, which is a point the vehicle passes through before the
            # burn, not after it.
            initial_state_4 = sol_3.y[:, -1].copy()
            initial_state_4[2] += delta_v

            burn_time_delta_v = calculate_burn_time(initial_state_4[4], delta_v)
            print("\nBurn times:")
            print("\t* Time for delta-v:\t\t\t\t", burn_time_delta_v, "s\n")

            initial_state_4[4] -= m_propellant_required

            # 3. Simulation after circularization burn
            init_time_4 = sol_3.t[-1]
            TIME_CIRCULARISATION = float(init_time_4)
            time_4 = sim_params.DURATION_AFTER_SIMULATION

            sol_4 = simulate_trajectory(init_time_4, time_4, initial_state_4,
                                       False, False)

            if len(sol_4.t_events[0]) > 0:  # interrupt_ground_collision post-circ
                CRASH_DETECTED = True
                CRASH_TIME = sol_4.t_events[0][0]
                data = np.concatenate((sol_1.y, sol_2.y, sol_3.y, sol_4.y), axis=1)
                time_steps_simulation = np.concatenate((sol_1.t, sol_2.t, sol_3.t, sol_4.t))
                thrust_data = np.array(thrust_history)
                time_thrust = np.array(time_history)
                alpha_data = np.array(alpha_history)
                alpha_time_data = np.array(alpha_time_history)
                coriolis_mag_data = np.array(coriolis_mag_history)
                centrifugal_mag_data = np.array(centrifugal_mag_history)
                return time_steps_simulation, data, None, None, None, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data

            # Collect data and time steps
            data = np.concatenate((sol_1.y, sol_2.y, sol_3.y, sol_4.y), axis=1)
            time_steps_simulation = np.concatenate((sol_1.t, sol_2.t, sol_3.t, 
                                                   sol_4.t))
    
            # Convert thrust history to numpy array for easier handling
            thrust_data = np.array(thrust_history)
            coriolis_mag_data = np.array(coriolis_mag_history)
            centrifugal_mag_data = np.array(centrifugal_mag_history)
            time_thrust = np.array(time_history)
            alpha_data = np.array(alpha_history)
            alpha_time_data = np.array(alpha_time_history)
    
            return time_steps_simulation, data, alt_stop, delta_v, m_propellant_total_used_2nd_stage, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data
    
    else:
        thrust_data = np.array(thrust_history)
        coriolis_mag_data = np.array(coriolis_mag_history)
        centrifugal_mag_data = np.array(centrifugal_mag_history)
        time_thrust = np.array(time_history)
        alpha_data = np.array(alpha_history)
        alpha_time_data = np.array(alpha_time_history)
        return time_steps_simulation, data, None, 9999999.0, 9999999.0, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data


# ===========================================================================
# Stage-1-only simulation helper  (used by indirect PMP PSO solver)
# ===========================================================================

def run_stage1(initial_kick_angle):
    """
    Runs Stage 1 (gravity turn) only and returns the initial conditions for
    Stage 2 at the moment of stage separation.

    Intended for the indirect PMP PSO solver.  Stage 2 is then handled by
    ``indirect_pso_solver.run_indirect_trajectory()``, which propagates the
    augmented state  [s, r, v, γ, m, λ_r, λ_v, λ_γ]  with the PMP ODE.

    Parameters
    ----------
    initial_kick_angle : float
        Gravity-turn kick angle [rad]  (same meaning as in ``run()``)

    Returns
    -------
    t2_start : float or None
        Time at stage separation [s].  None if crashed.
    state2_init : ndarray or None
        State vector at stage separation after mass adjustment [5 or 6 elements].
        None if crashed.
    t_meco : float or None
        Time of main-engine cut-off [s] (= Stage-1 propellant depletion).
        None if crashed.
    t_stage1 : ndarray
        Time array for the Stage-1 trajectory.
    y_stage1 : ndarray
        State data for the Stage-1 trajectory (shape: n_states × n_steps).
    crashed : bool
        True if a ground collision was detected during Stage 1.
    """
    global time_kick_start, kick_performed, _stage1_kick_handled_by_gamma_jump
    global _STAGE1_HOLD_PITCH
    global main_engine_cutoff
    global second_engine_ignition, stage_2_burnt, time_main_engine_cutoff
    global second_stage_cutoff, flag_falling_single_burn, current_kick_angle
    global atmosphere_exited, guidance_phase_active, time_atmosphere_exit, time_guidance_start
    global last_guidance_update_time, guidance_coefficients
    global apollo_coefficients_frozen, apollo_freeze_time, apollo_previous_tgo, lts_previous_tgo
    global cpr_theta_dot, cpr_t_start
    global thrust_history, time_history
    global alpha_history, alpha_time_history, theta_history, theta_time_history
    global tgo_history, tgo_time_history
    global coriolis_mag_history, centrifugal_mag_history
    global cross_heading_counter_force_history, cross_heading_accel_history
    global fairing_jettisoned, time_fairing_jettison
    global peg_A, peg_B, peg_T, peg_t_epoch, peg_frozen
    global peg_new_vgo_r, peg_new_vgo_theta, peg_new_L0, peg_new_tgo
    global peg_new_t_lambda, peg_new_lambda_r, peg_new_t_epoch, peg_new_frozen
    global exp_shoot_a, exp_shoot_b, exp_shoot_epoch
    global CRASH_DETECTED, CRASH_TIME
    global LAUNCH_AZIMUTH, LAUNCH_AZIMUTH_INERTIAL, LAUNCH_LATITUDE_RAD, LAUNCH_ROTATION_SPEED
    global AZIMUTH_MODE_USED, LAST_ACHIEVED_INCLINATION_DEG, LAST_INCLINATION_DRIFT_DEG
    global PROPAGATING_IN_INERTIAL_FRAME, TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL
    global FINAL_STATE_INERTIAL, TIME_CIRCULARISATION, STATE_INSERTION
    global _isp1_last_update_time, _isp1_current
    global _thrust1_last_update_time, _thrust1_current
    global time_raise
    global _IN_PSO_STAGE1

    # --- Reset globals (identical to the reset block in run()) ---------------
    reset_stage1_ramp_state()   # restart the Stage-1 Isp/thrust ramp from sea level
    FINAL_STATE_INERTIAL = False
    TIME_CIRCULARISATION = None
    STATE_INSERTION = None
    _IN_PSO_STAGE1 = True   # suppress legacy CPR Stage-1 behaviour (see flag def)
    time_kick_start = None
    kick_performed = False
    _stage1_kick_handled_by_gamma_jump = False
    _STAGE1_HOLD_PITCH = None
    main_engine_cutoff = False
    second_engine_ignition = False
    stage_2_burnt = False
    time_main_engine_cutoff = None
    second_stage_cutoff = False
    flag_falling_single_burn = False
    PROPAGATING_IN_INERTIAL_FRAME = False
    current_kick_angle = initial_kick_angle
    time_raise = sim_params.DURATION_INITIAL_KICK / 2.0

    _check_earth_rotation_model()
    LAUNCH_AZIMUTH = np.deg2rad(90.0)
    LAUNCH_AZIMUTH_INERTIAL = np.deg2rad(90.0)
    LAUNCH_LATITUDE_RAD = np.deg2rad(sim_params.LAUNCH_LATITUDE)
    LAUNCH_ROTATION_SPEED = 0.0
    AZIMUTH_MODE_USED = "corrected"
    LAST_ACHIEVED_INCLINATION_DEG = np.nan
    LAST_INCLINATION_DRIFT_DEG = np.nan

    if sim_params.ENABLE_EARTH_ROTATION:
        (LAUNCH_AZIMUTH,
         LAUNCH_AZIMUTH_INERTIAL,
         LAUNCH_ROTATION_SPEED) = earth_rot.select_launch_azimuth(
            sim_params.TARGET_ORBIT_INCLINATION,
            sim_params.LAUNCH_LATITUDE,
            sim_params.TARGET_ORBITAL_ALTITUDE,
        )

    atmosphere_exited = False
    guidance_phase_active = False
    time_atmosphere_exit = None
    time_guidance_start = None
    last_guidance_update_time = 0.0
    guidance_coefficients = [0.0, 0.0, 0.0, 0.0]
    apollo_coefficients_frozen = False
    apollo_freeze_time = None
    apollo_previous_tgo = None
    lts_previous_tgo = None
    cpr_theta_dot = None
    cpr_t_start = None

    fairing_jettisoned = False
    time_fairing_jettison = None

    peg_A = peg_B = 0.0
    peg_T = peg_t_epoch = None
    peg_frozen = False
    peg_new_vgo_r = peg_new_vgo_theta = 0.0
    peg_new_L0 = 1.0
    peg_new_tgo = peg_new_t_epoch = None
    peg_new_t_lambda = peg_new_lambda_r = 0.0
    peg_new_frozen = False
    exp_shoot_a = exp_shoot_b = exp_shoot_epoch = None

    thrust_history = []
    coriolis_mag_history = []
    centrifugal_mag_history = []
    cross_heading_counter_force_history = []
    cross_heading_accel_history = []
    time_history = []
    alpha_history = []
    alpha_time_history = []
    theta_history = []
    theta_time_history = []
    tgo_history = []
    tgo_time_history = []

    CRASH_DETECTED = False
    CRASH_TIME = None
    _isp1_last_update_time = 0.0
    _isp1_current = r.ISP_1_SL
    _thrust1_last_update_time = 0.0
    _thrust1_current = r.F_THRUST_1_SL

    # --- Initial conditions ---------------------------------------------------
    initial_mass = (r.M_STRUCTURE_1 + r.M_PROP_1 + r.M_STRUCTURE_2 +
                    r.M_PROP_2 + r.M_PAYLOAD)
    if not sim_params.INCLUDE_DRAG:
        # No atmosphere ⇒ launch without the fairing (see run()).
        fairing_jettisoned = True
        initial_mass -= r.M_FAIRING
    initial_state_1 = [0., c.R_EARTH, 0., np.deg2rad(90.), initial_mass]

    time_1 = 500.

    # --- Stage 1: lift-off to stage separation -------------------------------
    # Same helper as run(); always the instantaneous gamma-jump kick here.
    stage1 = _fly_stage1(initial_state_1, time_1, use_kick_helper=True)

    if stage1.crashed:
        CRASH_DETECTED = True
        CRASH_TIME = stage1.crash_time
        return None, None, None, stage1.t, stage1.y, True

    # --- Build Stage-2 initial state (mass-adjusted for staging) ------------
    state2_init = stage1.y[:, -1].copy()
    state2_init[4] -= (r.M_STRUCTURE_1 - r.M_FAIRING)
    t2_start = float(stage1.t[-1])
    t_meco = stage1.t_meco       # root-found by interrupt_main_engine_cutoff

    return t2_start, state2_init, t_meco, stage1.t, stage1.y, False

