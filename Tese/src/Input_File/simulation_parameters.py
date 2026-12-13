"""
================================================================================
 SIMULATION PARAMETERS  —  ascent-trajectory simulator control panel
================================================================================

Single hand-edited control panel for the whole ascent simulator. Every constant
here is read by the consumers via
``from Input_File import simulation_parameters as sim_params`` and accessed by
name (``sim_params.NAME``); definition order is irrelevant to every consumer, so
the sections below are grouped purely for readability. Frequently-edited knobs
(mission, engine modes, guidance/coast selection) come first; fine-tuning
constants (PSO settings, penalty weights) are grouped near the end.

Table of contents
------------------
  1.  MISSION & TARGET ORBIT
  2.  LAUNCH SITE & EARTH ROTATION
  3.  AERODYNAMICS / PHYSICS TOGGLES
  4.  AZIMUTH / INCLINATION TARGETING
  5.  STAGE-1 ENGINE MODEL          (Isp / thrust modes)
  6.  ATMOSPHERE-EXIT MARKER        (fairing rule, reference-cache key)
  7.  KICK MANEUVER & ASCENT PROFILE
  8.  GUIDANCE MODE SELECTION
        8a. shared guidance parameters
        8b. Apollo / polynomial guidance
        8c. linear & bilinear tangent steering
        8d. constant pitch rate (CPR)
        8e. PEG / PEG-new
  9.  COAST METHOD SELECTION        (+ direct-insertion tolerances)
  10. OPTIMIZATION                  (apogee_check brute search)
  11. PSO OPTIMIZERS
        11a. indirect-PMP PSO       (GUIDANCE_MODE   = "indirect_pmp")
        11b. coast PSO              (COAST_METHOD    = "pso_coast")
        11c. direct PSO             (COAST_METHOD    = "direct")
        11d. swarm exit, stall hand-off and SLSQP polish (all three swarms)
  12. FAST-RUN MODE
  13. SIMULATION OUTPUT & TIMING
  14. DEBUGGING FLAGS
================================================================================
"""

import numpy as np


# ===================================================================
# 1. MISSION & TARGET ORBIT
# ===================================================================
# The orbit being targeted. Inclination pairs with the launch-site latitude
# (§2) to set the launch azimuth — see §4 Azimuth / Inclination targeting.
TARGET_ORBITAL_ALTITUDE = 500e3                 # altitude of desired orbit; [m]
TARGET_ORBIT_INCLINATION = 51.6                 # desired final orbit inclination; [deg]


# ===================================================================
# 2. LAUNCH SITE & EARTH ROTATION
# ===================================================================
ENABLE_EARTH_ROTATION = True                    # if True, include Earth rotation effects in azimuth/ECI calculations
LAUNCH_LATITUDE = 28.5                           # launch site latitude; [deg]
LAUNCH_LONGITUDE = -80.5                          # launch site longitude; [deg] (reserved for future launch window modeling)

# -------------- Earth rotation model (a label, not a switch) --------------
# The ascent is planar. The latitude is held at LAUNCH_LATITUDE for the whole
# flight, and the rotation is credited as the launch-site speed omega*r*cos(lat),
# along-track in full and never resolved on the launch azimuth -- in the target
# sqrt(mu/r) - omega*r*cos(lat), the inertial conversion, the delta-v budget gain
# and the pseudo-force terms alike (earth_rotation.planar_pseudoforce_rates), so the
# target is exactly level flight. Adopted 2026-10-05; until then the latitude
# followed a great circle and the pseudo-forces and the budget gain were resolved
# on the azimuth while the target was not. Recorded in every manifest and in the
# PMP reference cache key, so runs flown before are refused, not reused. Any value
# other than "launch_site" raises.
EARTH_ROTATION_MODEL = "launch_site"

# -------------- Rotating-frame pseudo-forces (require Earth rotation) --------------
INCLUDE_PSEUDO_FORCES = True                     # if True, include Coriolis and centrifugal accelerations in rotating-frame EOM
# Cross-heading actuator counter-force. The model has no cross-range degree of
# freedom — we assume the launcher's actuator cancels the lateral (cross-heading)
# pseudo-force rather than letting it turn the vehicle — so this has no effect on the
# in-plane trajectory. When True, the per-step counter-force the actuator must supply,
# m*|a_cross| [N], is computed, stored and plotted (as kN vs time). It and the
# Coriolis/centrifugal magnitude diagnostics are evaluated on the launch azimuth,
# the vehicle's actual heading, while the in-plane terms flown are those of a
# due-east flight (decision 2026-10-08). Requires ENABLE_EARTH_ROTATION and
# INCLUDE_PSEUDO_FORCES.
COMPUTE_CROSS_HEADING_COUNTER_FORCE = True


# ===================================================================
# 3. AERODYNAMICS / PHYSICS TOGGLES
# ===================================================================
INCLUDE_DRAG = True                              # if True, include aerodynamic drag force in the EOM (F_D = q*C_D*A, C_D = C_D0 + K_D*C_L^2).
                                                 # Setting this False is the master NO-ATMOSPHERE switch: lift is also
                                                 # forced off, the fairing is not carried (launched without it), and the
                                                 # atmosphere-exit marker uses the altitude method.
INCLUDE_LIFT = True                              # if True, include aerodynamic lift force in the EOM (F_L = q*C_L*A, C_L = C_L_ALPHA*alpha); off also drops the induced drag (C_D = C_D0).
                                                 # Only effective while INCLUDE_DRAG is True (no lift without atmosphere).
STAGE2_DRAG = False                              # if True, the Stage-2 kernels of the population architectures
                                                 # (pso_coast_solver._stage2_ode_guidance, shared by pso_coast, direct,
                                                 # segmented and reference_track; indirect_pso_solver._stage2_state_rates)
                                                 # carry drag on every Stage-2 arc, coasts included. Without it they are
                                                 # aerodynamically vacuum, so a long coast may dip into the atmosphere for
                                                 # free. The PMP costates stay as published (drag partials omitted).
                                                 # The legacy apogee_check path always carries drag. No lift is added.
                                                 # Only effective while INCLUDE_DRAG is True. Default False: byte-identical.


# ===================================================================
# 4. AZIMUTH / INCLINATION TARGETING
# ===================================================================
# All three modes derive the initial launch azimuth from the spherical-geometry formula:
#   sin(beta) = cos(i_target) / cos(phi_launch)
# (i_target = TARGET_ORBIT_INCLINATION [§1], phi_launch = LAUNCH_LATITUDE [§2].)
# They differ in how they analyse the gap between that formula and the real achieved inclination.
# Since 2026-10-05 the azimuth enters no equation of motion (EARTH_ROTATION_MODEL, §2):
# it moves only the achieved-inclination diagnostic of the apogee_check path, so
# "iterative" sweeps a diagnostic, not a trajectory.
#
#   "formula_compare":      Fly with the formula azimuth.
#                           Report the achieved inclination and its deviation from the target.
#
#   "formula_back_compare": Same as "formula_compare", but also back-derives an azimuth from
#                           the achieved inclination via the same formula and reports the
#                           difference between the formula azimuth and that back-derived azimuth.
#
#   "iterative":            Sweeps the launch azimuth over
#                           [beta_formula - RANGE, beta_formula + RANGE] in steps of
#                           AZIMUTH_ITER_STEP_DEG to find the azimuth that best achieves
#                           the target inclination.  The kick angle is fixed from the
#                           initial optimisation run (re-optimising per azimuth is too costly).
AZIMUTH_INCLINATION_MODE = "formula_compare"  # Options: "formula_compare", "formula_back_compare", "iterative"
AZIMUTH_ITER_STEP_DEG  = 0.1                  # [deg] azimuth step size for iterative sweep (only used when mode = "iterative")
AZIMUTH_ITER_RANGE_DEG = 10.0                 # [deg] sweep half-width around formula azimuth (only used when mode = "iterative")
AZIMUTH_ITER_TOL_DEG   = 0.05                 # [deg] inclination tolerance — warns and falls back if no solution found within this bound


# ===================================================================
# 5. STAGE-1 ENGINE MODEL  (Isp / thrust modes)
# ===================================================================
# Isp and thrust feed the shared Stage-1 EOM (rocket_ascent._get_stage1_isp /
# _get_stage1_thrust), so these knobs are honored identically by every backend.

# -------------- Stage 1 Specific Impulse Mode --------------
# Select which Isp value to use for the first stage engine:
#   "sea_level":  Use sea-level Isp (ISP_1_SL) throughout stage 1 — most conservative
#   "vacuum":     Use vacuum Isp (ISP_1_VAC) throughout stage 1 — best-case efficiency
#   "average":    Use the mean of sea-level and vacuum Isp — simple middle ground
#   "linear":     Linearly ramp from ISP_1_SL at ignition to ISP_1_VAC at stage-1 burnout,
#                 updating every ISP_1_LINEAR_UPDATE_RATE seconds (discrete steps)
#   "pressure":   Isp(h) = ISP_1_VAC - p_a(h)/p_0 * (ISP_1_VAC - ISP_1_SL) — the altitude twin
#                 of THRUST_1_MODE = "pressure", reproducing both published endpoints exactly.
#                 PAIR THE TWO: scaling thrust up with altitude while holding Isp at sea level
#                 inflates the implied mass flow F/(Isp*g0) and burns stage 1 too fast.
ISP_1_MODE = "pressure"                        # Options: "sea_level", "vacuum", "average", "linear", "pressure"
ISP_1_LINEAR_UPDATE_RATE = 5.0                  # [s] step interval for linear ramp (only used when ISP_1_MODE = "linear")

# -------------- Stage 1 Thrust Mode --------------
# Select which thrust value to use for the first stage engine:
#   "sea_level":  Use sea-level thrust (F_THRUST_1_SL) throughout stage 1 — most conservative
#   "vacuum":     Use vacuum thrust (F_THRUST_1_VAC) throughout stage 1 — best-case performance
#   "average":    Use the mean of sea-level and vacuum thrust — simple middle ground
#   "linear":     Linearly ramp from F_THRUST_1_SL at ignition to F_THRUST_1_VAC at stage-1 burnout,
#                 updating every THRUST_1_LINEAR_UPDATE_RATE seconds (discrete steps)
#   "pressure":   F(h) = F_THRUST_1_VAC - p_a(h)*A_E, the ambient-pressure thrust deficit of a
#                 fixed-geometry nozzle (rocket_specs.A_E, derived from the two thrusts above).
#                 A function of ALTITUDE, not of time, unlike "linear" — so it holds no ramp
#                 state and reproduces F_THRUST_1_SL at h=0 and F_THRUST_1_VAC at altitude by
#                 construction. REQUIRED for the pressure loss of Auxiliary/losses.py to mean
#                 anything: under the other four modes the flown thrust does not depend on
#                 ambient pressure, so there is no deficit to integrate and the term is
#                 reported as not applicable.
# CAVEAT: "vacuum" over-performs Stage 1 so much that COAST_METHOD="apogee_check"
# can no longer land the apogee on target for any kick — the kick search raises a
# ValueError (use COAST_METHOD="pso_coast"/"direct", or "sea_level"/"average" here).
# "pressure" sits between "sea_level" and "vacuum" and does not trip that.
THRUST_1_MODE = "pressure"                     # Options: "sea_level", "vacuum", "average", "linear", "pressure"
THRUST_1_LINEAR_UPDATE_RATE = 5.0               # [s] step interval for linear ramp (only used when THRUST_1_MODE = "linear")

# -------------- Stage 2 Thrust Mode --------------
#   "vacuum":     F_THRUST_2 and ISP_2 throughout (default; byte-identical to before the switch)
#   "pressure":   F(h) = F_THRUST_2 - p_a(h)*A_E_2, the Stage-1 nozzle deficit applied to the
#                 vacuum engine, with the mass flow held at F_THRUST_2/(ISP_2*g0), so Isp falls
#                 in proportion and every burn duration is unchanged (rocket_ascent.stage2_thrust_isp).
#                 Negligible at a nominal ignition (~15 Pa at 75 km); it matters only on an arc
#                 that dips back into the atmosphere. With INCLUDE_DRAG=False it is "vacuum".
#                 rocket_specs.A_E_2 is an assumed, uncited figure (see there).
THRUST_2_MODE = "vacuum"                       # Options: "vacuum", "pressure"


# ===================================================================
# 6. ATMOSPHERE-EXIT MARKER  (fairing rule, reference-cache key)
# ===================================================================
# How "the atmosphere has been left" is detected. It starts no guidance: every law
# engages at Stage-2 ignition. Only FAIRING_JETTISON_MODE = "atmosphere_exit" and
# the PMP reference-cache key read it.
#   "altitude":         Use altitude threshold (traditional method)
#   "dynamic_pressure": Use dynamic pressure threshold (more physically meaningful)
#   "aerothermal_flux": Use aerothermal flux threshold (Phi = 0.5*rho*v^3)
ATMOSPHERE_EXIT_METHOD = "dynamic_pressure"     # Options: "altitude", "dynamic_pressure", "aerothermal_flux"
ALT_NO_ATMOSPHERE = 65e3                        # altitude threshold for atmosphere exit; [m]
                                                #   (used if ATMOSPHERE_EXIT_METHOD = "altitude",
                                                #    and by FAIRING_JETTISON_MODE = "altitude")

# --- Payload fairing jettison ------------------------------------------------
# WHEN the 1900 kg fairing (rocket_specs.M_FAIRING) is dropped.
#
#   "altitude":        drop it crossing ALT_NO_ATMOSPHERE (65 km) on the way up.
#                      A planned event, exactly as a real vehicle flies it: the
#                      same altitude for every architecture and every particle,
#                      so it cannot move with the trajectory.
#   "atmosphere_exit": follow ATMOSPHERE_EXIT_METHOD, i.e. drop it wherever that
#                      criterion happens to be met. The old
#                      behaviour, kept so the choice can be shown to matter.
#
# Why the default changed to "altitude". Under "atmosphere_exit" with the
# dynamic-pressure criterion the jettison lands 12-34 s before MECO and, for
# some trajectories, AFTER it -- gt_apogee crossed 3.7 s late and gt_direct never
# crossed at all. That put a 1900 kg step inside the PSO search space, keyed on a
# variable the swarm is actively optimising, and left the architectures of
# Section 6.2 differing in fairing mass as well as in optimiser. An altitude
# marker is crossed once, monotonically, well before staging in every case.
FAIRING_JETTISON_MODE = "altitude"              # Options: "altitude", "atmosphere_exit"
DYNAMIC_PRESSURE_THRESHOLD = 1000.0             # dynamic pressure threshold [Pa]
                                                #   (only used if ATMOSPHERE_EXIT_METHOD = "dynamic_pressure")
                                                #   Typical value: 1000 Pa (fairly low, indicating thin atmosphere)
AEROTHERMAL_FLUX_THRESHOLD = 1135.0             # aerothermal flux threshold [W/m^2]
                                                #   (only used if ATMOSPHERE_EXIT_METHOD = "aerothermal_flux")
                                                #   Phi = 0.5*rho*v^3; negligible heating below this value


# ===================================================================
# 7. KICK MANEUVER & ASCENT PROFILE
# ===================================================================
TIME_TO_START_KICK = 7.5                        # time at which the kick maneuver begins; [s]
DURATION_INITIAL_KICK = 45.                     # duration of the triangular alpha kick profile [s]
                                                # (only used when KICK_PROFILE_MODE == "triangular")

# Kick-maneuver PROFILE for run()'s Stage-1A:
#   "triangular"    : ramped alpha-kick via pitch_program_linear over
#                      DURATION_INITIAL_KICK seconds. Kick angle is searched
#                      directly over [ALPHA_LOWEST, ALPHA_HIGHEST] rad.
#   "instantaneous" : discontinuous gamma jump via _run_stage1a_with_kick
#                      (same mechanism as pso_coast/indirect_pmp). Kick angle
#                      convention becomes gamma_p in [1.50, 1.57] rad (PSO_COAST_LB/UB[3]), with
#                      kick_angle = gamma_p - pi/2 computed internally.
KICK_PROFILE_MODE = "triangular"   # Options: "triangular", "instantaneous"

# The gravity turn's kick (2026-12-10). The kick belongs to the gravity turn: it is
# flown wherever the gravity turn steers, and only there (a steered first stage: see
# STAGE1_STEERED_KICK).
#   "instantaneous" : the gamma jump to gamma_p at TIME_TO_START_KICK (as before).
#   "pitch_hold"    : from TIME_TO_START_KICK the thrust is held at pitch gamma_p until
#                     the velocity turns onto it, then alpha = 0 (Guidance/gravity_turn.py,
#                     pitch_hold_alpha). gamma_p keeps its meaning, the flight-path angle
#                     at the end of the pitch-over, but is reached ~4 s later and faster,
#                     so the same flight needs a value ~1.8 deg lower (B_gravity_turn:
#                     hold at 86.72 deg = jump to 88.51 deg). The pitch-over is paid
#                     through alpha; the jump rotates the velocity for free (1 m/s at
#                     1.5 deg and 39 m/s, 30 m/s at 45 deg).
# Stage 1: every architecture through ra.run_stage1, and run() (any KICK_PROFILE_MODE).
# The segmented solver and run()'s legacy CPR, which fly no gravity-turn kick, raise.
GRAVITY_TURN_KICK = "instantaneous"   # Options: "instantaneous", "pitch_hold"
# A second pitch-over at Stage-2 ignition (2026-12-11; Chapter 5's Case D3 only, user). With
# GRAVITY_TURN_KICK = "pitch_hold", a gravity-turn second stage (pso_coast, direct) opens
# with a pitch-and-hold at gamma_ign + delta2: delta2 joins the decision vector after the
# law's other variables, in GT_STAGE2_KICK_BOUNDS_DEG. Never at a burn after a coast. No
# instantaneous form: at 3.3 km/s the jump would be worth 57 m/s per degree. At ~1 g and
# 3.2 km/s the velocity turns onto the held pitch with a time constant v/a_T of 185-330 s,
# longer than the burn, so any delta2 that matters is never released: the second stage
# flies a constant pitch (B_gravity_turn, measured 2026-12-11: level at 280 km needs
# delta2 = -30.5 deg, a pitch of -0.6 deg held for the whole 273 s burn).
GT_STAGE2_PITCH_HOLD = False
GT_STAGE2_KICK_BOUNDS_DEG = [-45.0, 0.0]   # delta2: Stage-2 hold pitch minus gamma at ignition [deg]

# Initial kick angle used for single (non-optimised) runs. The apogee_check
# brute search over the kick angle uses ALPHA_LOWEST/ALPHA_HIGHEST — see §10.
INITIAL_KICK_ANGLE = - np.deg2rad(3.0)          # Initial kick angle [rad]


# ===================================================================
# 8. GUIDANCE MODE SELECTION
# ===================================================================
# Choose the guidance strategy for the trajectory:
#   "gravity_turn": Pure gravity turn all the way (traditional method)
#                   - Initial kick maneuver, then zero angle of attack throughout
#                   - No active guidance after kick
#   "linear_tangent": Linear tangent steering law (classical guidance)
#                   - Initial kick until atmosphere exit
#                   - tan(α + γ) varies linearly with time-to-go
#                   - Classic ascent guidance method
#   "bilinear_tangent": Bilinear tangent steering law (advanced guidance)
#                   - Initial kick until atmosphere exit
#                   - tan(α + γ) = ratio of two linear functions of time-to-go
#                   - More flexible than linear tangent, controls value and derivative
#   "apollo":       Apollo polynomial guidance (classical explicit guidance)
#                   - Initial kick until atmosphere exit
#                   - Polynomial acceleration profiles in x and y directions
#                   - Enforces position and velocity terminal constraints
#                   - Used in Apollo missions; enforces full terminal constraints
#                   - The k3/k4 (vertical) coefficients target vy=0, y=y_target
#                     AT t_go — i.e. a full orbit-insertion endpoint. Use with
#                     COAST_METHOD="direct" (which checks for that same
#                     endpoint). COAST_METHOD="apogee_check" cuts the burn on a
#                     totally different mid-flight condition (osculating apogee
#                     reaching y_target while vy is still large) and is NOT a
#                     workable pairing with apollo — use "peg_new" for that.
#                     (main.py raises ValueError for apollo + apogee_check.)
#   "cpr":          Constant Pitch Rate guidance
#                   - No kick maneuver — flies vertical, then CPR takes over immediately
#                   - Linearly ramps pitch angle θ from 90° (vertical) to 0° (horizontal)
#                   - θ_dot = (90° − 0°) / t_go; α = θ_cmd − γ at each step
#                   - t_go estimated with Apollo propellant-based formula at guidance start
#                   - No kick angle optimisation required
#   "peg":          Powered Explicit Guidance (PEG)
#                   - Same kick + gravity-turn Stage 1 as other modes
#                   - Activates in Stage 2 after atmosphere exit only
#                   - Solves for linear pitch program sin(pitch) = A + B*t each major cycle
#                   - Explicitly targets r_T, ṙ_T = 0, v_θ_T = √(μ/r_T) for circular orbit
#   "peg_new":      Analytical Predictor-Corrector PEG (from first principles)
#                   - Derived from Pontryagin's minimum principle (Jaggers 1977, McHenry et al. 1979)
#                   - Primary variable: v_go (2D velocity-to-be-gained vector)
#                   - t_go from rocket equation: t_go = τ·(1−exp(−‖v_go‖/c))
#                   - Position costate λ'_r from analytical formula (paper eq 71)
#                   - Steering: û = v_go/‖v_go‖ + λ'_r·(t−t_λ)·r̂  (normalised, eq 72)
#                   - Gravity handled naturally through v_go iteration (no ad-hoc C correction)
#                   - Stage 2 only, after atmosphere exit
#   "exp_shooting": Exponential pitch-law guidance with single-shot shooting optimization
#                   - Pitch angle: θ(t_rel) = a·exp(b·t_rel), α = θ − γ
#                   - (a, b) solved once at guidance start via scipy.optimize.fsolve
#                   - Terminal constraints: r(T_burnout) = r_T, γ(T_burnout) = 0
#                   - Fixed coefficients for the entire burn (open-loop after initialization)
#   "indirect_pmp": Indirect method via Pontryagin's Minimum Principle (PMP)
#                   - PSO (PyGMO or scipy.differential_evolution) optimises initial
#                     costate values plus coast/burn timing and kick angle jointly
#                   - Stage 1: standard gravity turn (PSO-chosen kick angle)
#                   - Stage 2: costates [λ_r, λ_v, λ_γ] propagated alongside the
#                     state with drag-free EOM (free-flight phase after fairing jettison)
#                   - Control α = atan2(−λ_γ/V, −λ_V) at every timestep (Eq. 34)
#                   - Coast phase timing fully controlled by PSO (apogee trigger NOT used)
#                   - Objective: burn time + terminal constraint penalties (Eq. 39)
#                   - See indirect_pso_solver.py and indirect_pmp_guidance.py
#                   - PSO tuning for this mode lives in §11a (PSO_* constants).
GUIDANCE_MODE = "peg_new"  # Options: "gravity_turn", "linear_tangent", "bilinear_tangent", "apollo", "cpr", "peg", "peg_new", "exp_shooting", "indirect_pmp"

# -------------- 8a. Shared guidance parameters --------------
# (GUIDANCE_UPDATE_RATE is used by apollo and linear_tangent/bilinear_tangent;
#  see §8b/§8c. TGO_ESTIMATOR / GUIDANCE_TGO_USE_PSO_PLAN feed the scalar-t_go modes.)
GUIDANCE_UPDATE_RATE = 2                       # How often to recompute guidance coefficients [s]

# -------------- Where the closed-loop laws refresh (PSO solvers) --------------
# apollo, peg_new, peg and the closed-loop tangent laws recompute their coefficients
# every GUIDANCE_UPDATE_RATE / PEG_MAJOR_LOOP_RATE seconds. Under pso_coast, direct
# and the segmented Stage 2 that happens:
#   "in_rhs": inside the ODE right-hand side, whenever the rate has passed at the
#             point solve_ivp evaluates -- RK stages and rejected steps up to
#             _MAX_STEP (10 s) ahead included, and apollo's freeze latch likewise.
#             The historic behaviour: every archive before 2026-09-24 flew it.
#   "cycle":  once per guidance cycle, on the state the integrator ACCEPTED. Each
#             thrust arc is integrated one cycle at a time with the coefficients held
#             (a major/minor loop, as a flight computer runs it), and apollo's freeze
#             is decided at the cycle boundaries. Measured 2026-09-24 on the seven
#             affected matrix cases (dev-notes/refresh_ab.py): 96-99 % of in_rhs
#             refreshes land on trial points; "cycle" takes J's noise from 1e-8..3 to
#             ~1e-12 and needs 28-54 % fewer RHS evaluations. It changes those cases'
#             results. Not covered: a law steering Stage 1 through the segmented hook,
#             which still refreshes in the RHS. reference_track and direct's
#             law-terminated burn already refresh outside the ODE either way.
GUIDANCE_REFRESH_MODE = "in_rhs"   # Options: "in_rhs", "cycle"

# -------------- Time-to-go estimator (apollo / linear_tangent / bilinear_tangent / cpr-"tgo") --------------
# Selects how t_go is estimated for the modes that consume it as a scalar:
#   "rocket_equation": gravity-blind  T_BUP·(1−exp(−VG/Ve))   (the results matrix flies this)
#   "peg_new":         peg_new's gravity-aware estimate  τ·(1−exp(−‖v_go‖/Ve))
#                      with the radial gravity loss folded in (predictor-corrector).
# Affects apollo / linear_tangent / bilinear_tangent and cpr in "tgo" mode (cpr
# under pso_coast uses the PSO-optimised θ_dot, so it is unaffected there). peg has
# its own internal T solver and is NOT affected; peg_new is the source.
TGO_ESTIMATOR = "peg_new"   # Options: "rocket_equation", "peg_new"

# -------------- PSO-Planned t_go Override (PSO solvers only) --------------
GUIDANCE_TGO_USE_PSO_PLAN = False              # If True, t_go for apollo/linear_tangent/bilinear_tangent/
                                              # cpr/peg is the PSO-planned burn-time countdown
                                              # (planned burn-arc end time - t) instead of the
                                              # rocket-equation estimate (_compute_tgo_stage2).
                                              # peg_new is unaffected. Only has an effect inside
                                              # pso_coast_solver / direct_pso_solver (no effect on
                                              # rocket_ascent.run()).

# ===================================================================
# 8a-bis. SEGMENTED (multi-law, altitude-triggered) GUIDANCE
# ===================================================================
# When MULTI_GUIDANCE_ENABLED is True the single GUIDANCE_MODE law is ignored and
# the rocket flies the ordered GUIDANCE_SEGMENTS schedule instead: the FIRST entry's
# law takes over right after the kick maneuver (gravity turn is no longer forced —
# it is just one selectable law), then each subsequent law at its activation
# altitude. Each non-final segment aims at the indirect-PMP optimal (alt, v, γ)
# waypoint at the NEXT entry's altitude; the LAST entry aims at orbit insertion.
# t_go is the planned-deadline countdown (deadline − t), NOT the rocket-equation
# estimate, so it never collapses across the stage boundary.
#
# NOTE: When MULTI_GUIDANCE_ENABLED is False (default) NONE of this has any effect
# — every existing mode/path behaves exactly as before.
MULTI_GUIDANCE_ENABLED = False

# Ordered list of (guidance_law, activation_altitude_m). Altitudes MUST be strictly
# increasing. Supported laws:
#   "gravity_turn", "apollo", "peg_new", "linear_tangent", "bilinear_tangent",
#   "indirect_pmp", "cpr", "exp_shooting".
# cpr and exp_shooting steer by constants the swarm chooses (theta_dot; a, b), appended
# to the decision vector per segment in schedule order, with the PSO_COAST_* bounds.
# Both are re-initialised at every restart (hand-off, Stage-2 ignition, end of coast).
# The FIRST entry flies right after the kick (its altitude is treated as 0 / the
# floor): pick "gravity_turn" here for a passive turn straight after the kick, or an
# active law to steer from launch. The LAST entry always inserts to orbit.
# (linear_tangent / bilinear_tangent are angle-only: they match the waypoint's
#  flight-path angle but not its altitude/velocity, so their tracking is weaker.
#  An "indirect_pmp" segment replays the stored PMP-optimal α from the reference.)
#
# NOTE: the indirect-PMP reference is STAGE-2-ONLY (full-ascent was reverted), so its
# Stage-1 / atmospheric portion is a plain gravity turn — a segment flying below
# Stage-2 ignition aims at gravity-turn waypoints, not an optimised atmospheric arc.
GUIDANCE_SEGMENTS = [
    ("gravity_turn",   0.0),   # passive; flies right after the kick.
                               #   -> drop this line to make an ACTIVE law fly
                               #      straight after the kick instead.
    ("apollo",     40_000.0),  # takes over at 40 km, aims at PMP(120 km)
    ("peg_new",   120_000.0),  # takes over at 120 km, aims at orbit insertion
]

# --- Optional PSO optimisation of the activation altitudes -------------------
# The segmented PSO can also choose the activation altitudes (all segments except
# the first, which stays right after the kick). Those knobs
# (MULTI_GUIDANCE_OPTIMIZE_ALTITUDES, MULTI_GUIDANCE_ALT_LB/UB) live with the rest
# of the multi-guidance PSO settings in §11d below.

# Per-segment coefficient-freeze time-to-go [s] for the intermediate (non-final)
# segments. Smaller than APOLLO_FREEZE_THRESHOLD so short shaping segments are not
# frozen the instant they start. The final segment uses APOLLO_FREEZE_THRESHOLD.
SEGMENT_INTERMEDIATE_FREEZE_THRESHOLD = 2.0

# Who ends the two Stage-2 burns (2026-09-25).
#   False (default): the swarm, as pso_coast does. x = [delta_tc, delta_tr_pct,
#          coast_start_pct, gamma_p]; the final law aims at the orbit in BOTH burns,
#          so its first burn is a direct insertion cut short by the swarm's timing.
#   True:  the final law. Its first burn aims at the PMP reference's state where the
#          reference's first burn ends (the start of its coast) and ends on the law's
#          own t_go; the swarm's coast follows; the last burn aims at the orbit and
#          ends on the law's own t_go. x = [delta_tc, gamma_p]. The final law must be
#          peg_new, every activation altitude must lie below that coast start, and
#          the optimised ones are capped at 0.98x its altitude. Same cutoff rule as
#          COAST_METHOD="reference_track" and DIRECT_LAW_TERMINATED_CUTOFF.
SEGMENTED_LAW_TERMINATED_ARCS = False

# --- Indirect-PMP reference trajectory (supplies the segment waypoints) ---
# Also the plan COAST_METHOD = "reference_track" flies (§9): the cache stores the
# reference's decision vector beside its trajectory since 2026-09-23.
SEGMENT_TARGET_SOURCE     = "pmp"   # "pmp" (interpolate the PMP reference) — only option for now
PMP_REFERENCE_CACHE       = "Tese/src/Output/pmp_reference.npz"  # cache file path
PMP_REFERENCE_USE_CACHE   = True    # load the cache if present and inputs unchanged
PMP_REFERENCE_FORCE_RERUN = False   # recompute the PMP reference even if a valid cache exists

# Reference-build fidelity — the PSO budget used ONLY to build the PMP reference
# (independent of the indirect_pmp guidance MODE's PSO settings). None = use the
# indirect-PMP defaults (PSO_N_PARTICLES / PSO_MAX_GENERATIONS, §11a). To rebuild
# the reference at HIGHER FIDELITY: raise these (or set PMP_REFERENCE_FORCE_RERUN
# = True) and run once — the cache auto-rebuilds when the value changes, then is
# reused on later runs.
PMP_REFERENCE_PSO_PARTICLES   = 250    # = PSO_N_PARTICLES (2026-09-16): same budget and
PMP_REFERENCE_PSO_GENERATIONS = 1000   # = PSO_MAX_GENERATIONS, same seed, so the reference
                                       # IS the pmp_baseline trajectory of Chapter 6

# -------------- 8b. Apollo / polynomial guidance --------------
# (Only used if GUIDANCE_MODE is "apollo". APOLLO_FREEZE_THRESHOLD is also the
#  freeze threshold for peg/peg_new — see §8e.)
APOLLO_FREEZE_THRESHOLD = 10.0                  # Time-to-go threshold to freeze Apollo coefficients [s]
                                                 # (prevents numerical instability as tgo->0)
APOLLO_THRUST_MAGNITUDE_CONTROL = False          # Enable thrust magnitude control for Apollo guidance
                                                 # If True: Apollo commands both thrust angle AND magnitude
                                                 # If False: Apollo only commands angle (fixed thrust)

# -------------- 8c. Linear / bilinear tangent steering --------------
# (Only used if GUIDANCE_MODE is "linear_tangent" or "bilinear_tangent")
GUIDANCE_COEFFICIENTS_FIXED = True           # If True, coefficients are computed once at guidance
                                              # start and held constant; only t_go varies each step
                                              # (t_go is always recomputed each step).
                                              # If False (default), recomputed every GUIDANCE_UPDATE_RATE s.

# -------------- 8d. Constant Pitch Rate (CPR) guidance --------------
# Every architecture: CPR holds one pitch rate for the whole burn and may pitch
# below the local horizontal (user, 2026-12-10). True restores the former clamp
# at the horizontal, the law every CPR archive flown before that date used
# (Chapter 5 batch b0b3e66, Chapter 6 matrix).
CPR_HORIZONTAL_CLAMP = False
# (Only used by COAST_METHOD="apogee_check". Under "pso_coast" the constant
#  pitch rate is a PSO decision variable — see PSO_COAST_CPR_THETA_DOT_* in §11b —
#  so these two are ignored there.)
CPR_THETA_DOT_MODE = "manual"       # How to determine the constant pitch rate:
                                  #   "tgo":    θ_dot = (90°) / t_go  where t_go is from the
                                  #             Apollo propellant-based rocket-equation estimate
                                  #   "manual": use CPR_THETA_DOT directly (duration derived)
CPR_THETA_DOT = 0.4              # Between {0.1, 0.5}[deg/s] manual pitch rate (only used when CPR_THETA_DOT_MODE = "manual")
                                  # Guidance duration = 90° / CPR_THETA_DOT

# -------------- 8e. PEG / PEG-new guidance --------------
# (Only used if GUIDANCE_MODE is "peg")
PEG_MAJOR_LOOP_RATE = 2.0           # Major-loop update period [s] — how often A, B, T are recomputed

PEG_CONVERGENCE_MODE = "damped"     # Guide+Estimate convergence method:
                                     #   "damped":     damped fixed-point iteration (recommended)
                                     #                 T_next = PEG_CONVERGENCE_DAMPING * T_est
                                     #                        + (1 - PEG_CONVERGENCE_DAMPING) * T_current
                                     #                 stops when |ΔT| < PEG_CONVERGENCE_TOL
                                     #   "fixed_iter": N undamped iterations — may oscillate at Stage-2 start
PEG_CONVERGENCE_DAMPING = 0.5       # Damping factor ∈ (0, 1] (only used when mode = "damped")
                                     # Lower = more damping, slower but safer. 0.5 recommended.
PEG_CONVERGENCE_TOL = 0.5           # Convergence tolerance [s] (only used when mode = "damped")
PEG_CONVERGENCE_MAX_ITER = 30       # Max iterations for both modes
                                     # "fixed_iter": runs exactly this many iterations
                                     # "damped":     upper bound (usually converges in < 10)


# ===================================================================
# 9. COAST METHOD SELECTION
# (applies to all guidance modes except "indirect_pmp")
# ===================================================================
# Choose how the coast start is determined during Stage 2:
#   "apogee_check" : current method (unchanged).
#                    interrupt_single_burn_traj fires when the rocket's
#                    instantaneous apogee equals the target altitude.
#                    The rocket then coasts ballistically to apogee and an
#                    impulsive circularisation burn is applied.
#   "pso_coast"    : PSO simultaneously optimises kick angle (gamma_p),
#                    total Stage-2 burn fraction (delta_tr_pct), coast-start
#                    fraction (coast_start_pct), and coast duration (delta_tc).
#                    The trajectory is Thrust → Coast → Thrust with direct
#                    orbit insertion — no separate circularisation burn.
#                    The selected guidance law (apollo, peg, …) steers the
#                    rocket during both thrust arcs.
#                    Has no effect when GUIDANCE_MODE = "indirect_pmp" (that
#                    mode always uses its own PSO with costates).
#                    CAVEAT: "exp_shooting" is a weak fit with "pso_coast" — its
#                    BVP assumes one continuous burn to propellant depletion,
#                    which the thrust-coast-thrust split forbids. Prefer a
#                    feedback law (linear_tangent, apollo, peg, peg_new) here.
#                    PSO tuning for this method lives in §11b (PSO_COAST_*).
#   "direct"       : Continuous single Stage-2 burn to DIRECT orbit insertion —
#                    no coast, no circularisation burn. Always PSO: a 2-variable
#                    PSO (direct_pso_solver) optimises gamma_p (kick angle) AND the
#                    Stage-2 burn duration so the insertion lands in the
#                    DIRECT_INSERTION_* box — inertial velocity = circular
#                    √(μ/r_target), flight-path angle ≈ 0, altitude ≈ target.
#                    The achieved orbit (eccentricity, apo/peri) and whether the
#                    insertion was "clean" (all three within tolerance) are
#                    reported. Requires PyGMO. Has no effect when
#                    GUIDANCE_MODE = "indirect_pmp" (that mode runs its own PSO).
#                    Intended for the direct-insertion laws (peg, peg_new, apollo).
#                    CAVEAT: a single continuous burn (no coast) is delta-v-marginal,
#                    so ONLY {apollo, peg, peg_new} reach the target circular orbit.
#                    gravity_turn/linear_tangent/bilinear_tangent/cpr/exp_shooting
#                    converge (budget-independently) to a SUBORBITAL insertion here —
#                    use "pso_coast"/"apogee_check" (which have a coast) for those.
#                    direct_pso_solver prints a warning for those pairings.
#                    PSO tuning for this method lives in §11c (PSO_DIRECT_*).
#   "reference_track": NO optimiser. peg_new or apollo flies the indirect-PMP
#                    reference's plan (reference_track_solver): the reference
#                    cache (PMP_REFERENCE_CACHE, §8) supplies the kick gamma_p,
#                    the state where the reference's first Stage-2 burn ends (the
#                    arc-1 target: h, v, gamma), and the coast duration. Arc 3
#                    aims at the objective orbit. peg_new ends both burns on its
#                    own t_go; apollo, a fixed-time law, ends arc 1 at the
#                    reference's arc-1 cutoff instant and arc 3 on its own t_go
#                    (TGO_ESTIMATOR), its coefficients refreshed outside the ODE.
#                    Both freeze at APOLLO_FREEZE_THRESHOLD; the burn durations
#                    and the mass delivered are outputs. GUIDANCE_MODE must be
#                    "peg_new" or "apollo" (raises otherwise). Measures the
#                    tracking loss of a closed-loop law handed the optimum's plan:
#                    compare it with the reference (pmp_baseline), not with a
#                    pso_coast case.
#                    Stage 1 must reproduce the reference's ignition state to
#                    round-off or the run raises. No PyGMO needed while the cache
#                    holds a valid reference.
COAST_METHOD = "pso_coast"   # Options: "apogee_check", "pso_coast", "direct", "reference_track"

# How COAST_METHOD = "reference_track" ends its coast (2026-10-07).
#   "duration":        the reference's delta_tc, from wherever arc 1 ended (default;
#                      byte-identical to before the option existed).
#   "target_altitude": where the flight first climbs through TARGET_ORBITAL_ALTITUDE,
#                      or at its apoapsis if that is lower. On a long, low coast an
#                      arc-1 miss of ~0.06 deg moves the apoapsis by ~6 km, and a
#                      fixed-length coast then ignites arc 3 above the target: peg_new
#                      burned 24.3 s instead of 4.0 s (show_ref_track, 2026-10-07).
#                      Both matrix reference-track cases fly this mode.
REFERENCE_TRACK_COAST_MODE = "duration"   # Options: "duration", "target_altitude"

# -------------- Direct-insertion REPORTING tolerances --------------
# Diagnostic only (COAST_METHOD == "direct"): these do NOT affect the PSO solve, the
# optimization objective, or the engine cutoff. MECO fires at circular velocity
# (interrupt_velocity_exceeded); the PSO drives insertion accuracy through the
# PSO_DIRECT_W_* weights in §11c, not through these thresholds.
# After the solve, the achieved insertion is graded "clean" only if the velocity,
# flight-path-angle AND altitude errors are ALL within the tolerances below; this sets
# the printed "Clean insertion (within tol)" verdict (see interrupt_direct_insertion
# in rocket_ascent.py and the report in main.py). Otherwise the achieved orbit is
# reported as-is.
# The ALTITUDE and FPA tolerances are also the gate of the orbit trim, for EVERY
# architecture: inside them, the archive row and the console report price the two
# impulsive apsidal burns that would circularise the achieved orbit at the target
# (Auxiliary/orbit_trim.py, trim_* columns). Report only; the velocity error does not gate it.
DIRECT_INSERTION_VELOCITY_TOL_MS  = 10.0   # |v_inertial − √(μ/r_target)| [m/s]
DIRECT_INSERTION_FPA_TOL_DEG      = 0.5    # |flight-path angle|          [deg]
DIRECT_INSERTION_ALTITUDE_TOL_KM  = 5.0    # |altitude − target|         [km]


# ===================================================================
# 10. OPTIMIZATION  (apogee_check brute search)
# ===================================================================
# ALPHA_LOWEST/ALPHA_HIGHEST are the kick-angle brute-search bounds used by the
# apogee_check solver (solver.find_initial_kick_angle_coast_single_burn). The
# single-run kick angle is INITIAL_KICK_ANGLE (§7).
ALPHA_LOWEST = -np.deg2rad(5.5)                  # lowest possible kick angle to be tested; [rad]
ALPHA_HIGHEST = -np.deg2rad(2.5)                 # highest possible kick angle to be tested; [rad]
MAX_ACCEPTED_BURN_TIME = 100.                    # maximum accepted burn time of delta-v; [s]
# apogee_check: a kick angle is accepted only if its achieved apogee is within this
# fraction of the target radius. Tight (0.0002 ≈ 1.4 km) now that the apogee
# interrupt and the SECO conversion use the same (launch) latitude.
APOGEE_MATCH_TOL_FRAC = 0.0002                   # apogee match tolerance (fraction of r_target)
# apogee_check: the physics of the coast from SECO to apogee.
# - "inertial" (byte-identical to the path as it was): at SECO the state
#   is converted with the full w*r*cos(lat) and the coast is flown without the
#   pseudo-forces. No other architecture ever converts before insertion. Until
#   2026-10-05 the pseudo-forces credited less than that conversion off a
#   due-east heading (measured 2026-09-30 on gt_apogee: a 137.6 m/s shortfall at
#   SECO); under EARTH_ROTATION_MODEL = "launch_site" they credit the same speed,
#   and the two coasts differ only by ecef_to_eci_velocity keeping gamma.
# - "rotating": the coast is flown in the rotating frame with the pseudo-forces,
#   on pso_coast_solver's own coast ODE. SECO is the apogee event, converted with the exact
#   planar transform (ra._apogee_check_inertial_state), so that coast's
#   apoapsis is the target altitude. The impulsive burn there goes to the target
#   every coast case inserts at: v_circular_rotating (the launch-site credit), gamma 0.
#   It may be a retro-burn; its cost is |dv|. The default since 2026-10-03, and what
#   the results matrix and the thesis fly.
APOGEE_CHECK_COAST_FRAME = "rotating"            # "inertial" | "rotating"
# apogee_check, instantaneous kick: refine the brute grid's best gamma_p with
# Brent's bounded method between its two neighbours, as DIRECT_OPTIMIZER =
# "grid_brent" does (~20 more ascents; kept only if it beats the grid point).
# False is the plain grid, byte-identical to the search as it was.
APOGEE_CHECK_BRENT_REFINE = False
APOGEE_CHECK_BRENT_XATOL  = 1e-7                 # rad


# ===================================================================
# 11. PSO OPTIMIZERS
# ===================================================================

# -------------------------------------------------------------------
# 11a. Indirect-PMP PSO   (only used when GUIDANCE_MODE = "indirect_pmp")
# -------------------------------------------------------------------

# -------------- PSO algorithm settings (from paper Sect. 4.2.2) --------------
PSO_N_PARTICLES     = 250      # swarm size (paper default; full-ascent needs the budget)
PSO_MAX_GENERATIONS = 1000     # maximum number of generations (paper default 500;
                               # 1000 since 2026-09-16: below ~250x1000 the swarm does
                               # not reach orbit -- see dev-notes/handoff-2026-09-16.md)
PSO_C1              = 2.05      # cognitive parameter (paper default)
PSO_C2              = 2.05      # social parameter   (paper default)
PSO_OMEGA           = 0.7298    # inertia weight      (paper default)
PSO_VMAX            = 0.5       # maximum particle velocity (normalised)
PSO_SEED            = 42        # RNG seed for reproducible PSO runs
# pagmo pso variant and neighbourhood. Defaults = pagmo's own (variant 5 = canonical
# with constriction; topology 2 = lbest ring, neighb_param 4 = two neighbours per side),
# which every run before 2026-10-28 flew. Topology 1 = gbest, 3 = von Neumann,
# 4 = adaptive random; variant 6 = FIPS.
PSO_VARIANT         = 5
PSO_NEIGHB_TYPE     = 2
PSO_NEIGHB_PARAM    = 4

# -------------- Decision-variable bounds (Table 6 of paper) ------------------
# x = [lambda0_r, lambda0_v, lambda0_g, delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
PSO_LB = [-1.0,  -1.0,  -1.0,   0.0,   0.0,   0.0,  1.50]   # lower bounds
PSO_UB = [ 1.0,   1.0,   1.0, 3500.0, 100.0, 100.0,  1.57]   # upper bounds
# -------------- First-stage law of the indirect-PMP architecture --------------
# STAGE1_LAW (Ascent Case C): the open-loop law that steers Stage 1 from the kick to
# MECO, its constants c1 appended to x after gamma_p (Simulation/stage1_law.py):
#   "gravity_turn" (none) | "cpr" [theta_dot] | "linear_tangent" [theta_i, theta_f] |
#   "bilinear_tangent" [theta_i, theta_f, eta] | "exp_shooting" [a, b]
# Read by GUIDANCE_MODE = "indirect_pmp" only; every other architecture RAISES.
# The tangent bounds are not the second stage's (PSO_COAST_TAN_*): after the kick the
# vehicle is at 87-89.5 deg. Fitted to the Stage-1 pitch of gravity turns with
# gamma_p = 1.53-1.56 (2026-12-03): cpr 0.29-0.78 deg/s; linear theta_i 58-78, theta_f
# -16..46 deg; bilinear with theta_i <= 89 deg: theta_f 11-39 deg, eta 0.986-0.992;
# exponential a 1.57-1.73, b -0.022..-0.004.
STAGE1_LAW = "gravity_turn"
# A steered first stage and the kick (2026-12-10). True: the gamma_p jump, as before.
# False: no kick -- the vehicle rises vertically to TIME_TO_START_KICK and the law steers
# from there with its own command, so each law decides its initial pitch. gamma_p is
# pinned to pi/2 in the search, and cpr gains its initial pitch theta_0 as a constant
# (c1 = [theta_0, theta_dot]; the tangent laws' theta_i and exponential's a already are).
# A gravity-turn first stage keeps its kick (GRAVITY_TURN_KICK).
STAGE1_STEERED_KICK = True
STAGE1_CPR_THETA_0_BOUNDS_DEG = [45.0, 89.0]     # cpr pitch at TIME_TO_START_KICK [deg]
STAGE1_CPR_THETA_DOT_BOUNDS_DEG = [0.02, 1.0]     # [deg/s]
STAGE1_TAN_THETA_I_BOUNDS_DEG   = [45.0, 89.0]    # pitch at the kick [deg]
STAGE1_TAN_THETA_F_BOUNDS_DEG   = [-20.0, 70.0]   # pitch at the planned MECO [deg]
STAGE1_BTS_ETA_BOUNDS           = [0.1, 0.995]    # 0.5 = linear tangent
STAGE1_EXP_A_BOUNDS             = [0.8, 1.8]      # [rad]
STAGE1_EXP_B_BOUNDS             = [-0.05, 0.005]  # [1/s]
# lambda0_{r,v,g}   : initial costate values for Stage 2     [−1, 1]
# delta_tc          : coast phase duration                    [0, 3500] s
#                     3500 s since 2026-10-06, for the PMP references only (user
#                     decision): the refined extremals coast 1.7-2.4 ks. pmp_vacuum sets
#                     2500 s in its own case (run_results_matrix), because without drag
#                     its family runs on to a coast grazing the surface. The law swarms
#                     keep 2000 s (PSO_COAST_UB, PSO_MG_UB), which none approaches.
# delta_tr_pct      : Stage-2 burn as % of max propellant time [0, 100] %
# coast_start_pct   : coast start as % of Stage-2 burn time   [0, 100] %
# gamma_p           : pitch maneuver angle                    [1.50, 1.57] rad

# -------------- Penalty weight factors for augmented objective (Eq. 39) ------
# All terms are now NON-DIMENSIONAL (see indirect_pso_solver._objective_terms),
# so these weights are unitless and directly comparable. Tuned so that near
# feasibility (<1% terminal errors) the penalties are O(1) — comparable to the
# normalised burn-time term J_nd ∈ [0, 1] — while a few-percent miss makes the
# constraints dominate, forcing PSO to hit the target orbit before shaving burn
# time. Lower the constraint weights later if feasibility becomes reliable.
PENALTY_W_J         = 1.0       # burn-time term (J normalised by T_MAX_2)
PENALTY_W_ALTITUDE  = 100.0     # s1: relative altitude error (1% error -> 1.0)
PENALTY_W_VELOCITY  = 100.0     # s2: relative velocity error (1% error -> 1.0)
PENALTY_W_FPA       = 10.0      # s3: FPA error in deg        (1 deg  -> 10.0)
PENALTY_W_TRANSVERS = 10.0       # s4: transversality (meaningful after ‖λ₀‖=1)

# -------------- Penalty shape and weight schedule (2026-10-29) ----------------
# Shared by both swarm objectives (indirect_pmp and pso_coast); Simulation/penalty_schedule.py.
# PENALTY_FORM "abs" : w·|d| (every run before 2026-10-29). "quadratic" : w·d²/PENALTY_QUAD_REF,
#   equal to "abs" at |d| = PENALTY_QUAD_REF and flat near d = 0.
# PENALTY_SCHEDULE_STAGES 1 : weights fixed (every run before 2026-10-29). N > 1 : the
#   generations are split into N stages and the constraint weights (not the propellant term)
#   grow geometrically from PENALTY_SCHEDULE_START x to 1 x; between stages the particles'
#   personal bests are re-scored and flown on with max_vel PENALTY_SCHEDULE_VMAX.
PENALTY_FORM            = "abs"
PENALTY_QUAD_REF        = 0.01
PENALTY_SCHEDULE_STAGES = 1
PENALTY_SCHEDULE_START  = 0.01
PENALTY_SCHEDULE_VMAX   = 0.1
GAMMA_REF_DEG       = 1.0       # FPA non-dimensionalisation reference [deg]

# -------------- Frame and force model of the Stage-2 PMP arc ----------------
# The PMP costate equations are derived from the drag-free, rotation-free EOM.
#   "rotating_pseudo_forces" : DEFAULT since 2026-09-16 (decision 7d). The
#                ground-relative state is propagated in the rotating frame WITH the
#                same Coriolis/centrifugal terms every other architecture carries,
#                against the laws' own target sqrt(mu/r) - v_rot. The costate
#                equations stay as published and omit the partials of those terms:
#                at most 0.3 % of the retained partials along the arc, 2.4e-5 in norm,
#                and lambda_s identically zero since the latitude is held
#                (tests/test_pmp_stage1_pseudo_forces.py, 2026-10-05). One force
#                model and one credit convention for all five architectures.
#   "inertial" : 2026-09-13 to 2026-09-16. At stage separation the ground-relative
#                (v, gamma) is converted to inertial -- exact planar transform,
#                rotation credit omega*r*cos(LAUNCH_LATITUDE) added along-track --
#                and the terminal speed target is sqrt(mu/r). The published
#                formulation to the letter. Until 2026-10-05 its credit was 121 m/s
#                (~944 kg) more than the azimuth-resolved pseudo-force terms gave at
#                the baseline site; under EARTH_ROTATION_MODEL = "launch_site" the
#                terms credit the same launch-site speed, and the two forms are exact
#                counterparts (tests/test_pmp_frame.py).
#   "rotating" : the formulation flown until 2026-09-13: the ground-relative state
#                propagated with the rotation-free equations against
#                sqrt(mu/r) - v_rot. In them that target is the APOAPSIS of an ellipse
#                whose periapsis is ~-890 km, reachable with no circularisation burn.
#                Kept only to reproduce archived rows.
# Dense output and the reported state_final are ground-relative in every form.
# Inert when ENABLE_EARTH_ROTATION is False. Part of the PMP reference cache key.
INDIRECT_PMP_STAGE2_FRAME = "rotating_pseudo_forces"

# -------------- Stage-1 pseudo-forces under indirect_pmp ----------------------
# Stage 1 is run_stage1's fixed gravity turn, flown before any costate exists, so
# the rotating-frame Coriolis/centrifugal terms can be carried there without
# touching the PMP formulation. Until 2026-09-16 the PMP was exempt for the whole
# ascent and handed Stage 2 a state 9.1 km lower, 44 m/s faster and 4.5 deg
# shallower than the identical Stage 1 every other architecture flies.
#   True  : Stage 1 carries the pseudo-forces like every other architecture. Pairs
#           with INDIRECT_PMP_STAGE2_FRAME = "rotating_pseudo_forces" (Stage 2 carries
#           them too) or "inertial" (no such term exists there); raises with the
#           legacy pseudo-force-free "rotating" form (two force models in one ascent).
#   False : the exemption flown until 2026-09-16; kept to reproduce archived rows.
#           Raises with "rotating_pseudo_forces" for the same reason.
# Inert when ENABLE_EARTH_ROTATION or INCLUDE_PSEUDO_FORCES is False. Part of the
# PMP reference cache key.
INDIRECT_PMP_STAGE1_PSEUDO_FORCES = True

# -------------- Transversality condition penalised (weight PENALTY_W_TRANSVERS)
#   "duration_stationarity" : the conditions for this solver's own decision variables
#       (burn D1 - coast Dc - burn D3), written with the reduced Hamiltonian:
#       H_coast_end = 0 (one-sided at a coast bound), H_burn1_end = H_last_burn_start
#       (engine on), H_burn_end < 0. Finite-difference verified and satisfiable
#       (dev-notes/pmp_duration_conditions.py, 2026-09-13).
#   "pontani_eq38" : |H_burn_end + H_coast_end - H_burn_start|, flown until 2026-09-13.
#       H_burn_start is taken at Stage-2 ignition, which no condition involves; it cannot
#       be satisfied together with the orbit constraints. Kept only to reproduce archived
#       rows (bit-identical). Part of the PMP reference cache key.
INDIRECT_PMP_TRANSVERSALITY = "duration_stationarity"

# -------------- Costate parameterisation of the swarm (2026-10-28) ------------
# "box"    : x[0:3] = (lambda_r, lambda_v, lambda_gamma) in PSO_LB/UB, normalised inside the
#            trajectory, so their scale is a dimension with no effect (every run before
#            2026-10-28).
# "angles" : x[0:2] = (a, b) in [-pi, pi] x [-pi/2, pi/2], lambda = (sin b, cos b cos a,
#            cos b sin a); 6 variables. The swarm still returns the 7-variable box form.
INDIRECT_PMP_COSTATE_PARAM = "box"
# "si"        : the swarm's costates are per m, per m/s, per rad (every run before 2026-10-29).
# "canonical" : they are (lambda_r*R_E, lambda_v*sqrt(mu/R_E), lambda_gamma), Pontani 2014's
#               canonical units; PSO_LB/UB[0:3] then bound these. Archives stay in SI.
INDIRECT_PMP_COSTATE_UNITS = "si"

# -------------- Seeded initial swarm (2026-10-29) ------------------------------
# None : the population is drawn uniformly over PSO_LB/UB (every run before 2026-10-29).
# A list of 7-variable box-form decision vectors: the population is spread round them,
# particle i about centre i mod N, each centre itself kept as one particle, the rest
# perturbed by a normal with sd INDIRECT_PMP_INIT_SPREAD x (PSO_UB - PSO_LB), clipped
# to the box. Box form only.
# -------------- Constraint handling of the swarm (2026-10-29) -----------------
# "penalty"       : the orbit conditions are penalties in J' (every run before 2026-10-29).
# "self_adaptive" : they are three equality constraints (dh_nd, dv_nd, dg_nd, tolerance
#                   INDIRECT_PMP_CONSTRAINT_TOL each), handled by pagmo's cstrs_self_adaptive
#                   (Farmani & Wright) around a generational PSO (pso_gen, the PSO_* settings,
#                   one generation per iteration). The objective keeps the burn time and the
#                   transversality penalty. The returned J' is the standard penalised one.
INDIRECT_PMP_CONSTRAINT_HANDLING = "penalty"
INDIRECT_PMP_CONSTRAINT_TOL      = 1e-4

INDIRECT_PMP_INIT_CENTERS = None
INDIRECT_PMP_INIT_SPREAD  = 1e-3

# -------------- Settle-and-restart swarm (2026-10-29) --------------------------
# 0 : one uninterrupted pagmo run (every run before 2026-10-29).
# N > 0 : evolve in chunks of INDIRECT_PMP_SETTLE_CHUNK generations; when a chunk improves
# the champion by less than INDIRECT_PMP_SETTLE_TOL (absolute J'), rebuild the population
# round the champion (normal, sd INDIRECT_PMP_RESTART_SPREAD x box width) and fly it with
# max_vel INDIRECT_PMP_RESTART_VMAX. At most N restarts, within the same generation total.
INDIRECT_PMP_RESTARTS       = 0
INDIRECT_PMP_SETTLE_CHUNK   = 25
INDIRECT_PMP_SETTLE_TOL     = 1e-4
INDIRECT_PMP_RESTART_SPREAD = 1e-3
INDIRECT_PMP_RESTART_VMAX   = 1e-2
INDIRECT_PMP_RESTART_W_J    = None   # PENALTY_W_J from the first restart on (None: unchanged)

# -------------- indirect_pmp is STAGE-2-ONLY ---------------------------------
# The full-ascent PMP extension (INDIRECT_PMP_FULL_ASCENT + drag/alpha-clamp/mass-
# costate/warm-start knobs) was WOUND BACK to the pre-full-ascent solver: the
# indirect_pmp law steers STAGE 2 ONLY (costates born at Stage-2 ignition; Stage 1
# is the fixed gravity turn via run_stage1). The full-ascent arc engine was removed
# because its Stage-1 arc did not reproduce the validated run_stage1 gravity turn —
# even at alpha=0 it reached MECO ~15-19 deg too steep and lofted (never inserted).
# The Stage-2-only mode is the validated one (J' ~ 0.85, v ~ 7172 m/s at 500 km).

# -------------------------------------------------------------------
# 11b. Coast PSO   (only used when COAST_METHOD == "pso_coast")
# -------------------------------------------------------------------

# -------------- PSO COAST algorithm settings --------------
PSO_COAST_N_PARTICLES     = 100      # swarm size
PSO_COAST_MAX_GENERATIONS = 250      # maximum number of generations
PSO_COAST_C1              = 2.05    # cognitive parameter
PSO_COAST_C2              = 2.05    # social parameter
PSO_COAST_OMEGA           = 0.7298  # inertia weight
PSO_COAST_VMAX            = 0.5     # maximum particle velocity (normalised)
PSO_COAST_SEED            = 42      # RNG seed for reproducible runs
PSO_COAST_VARIANT         = 5       # pagmo variant / topology: see PSO_VARIANT (§11a)
PSO_COAST_NEIGHB_TYPE     = 2
PSO_COAST_NEIGHB_PARAM    = 4

# Decision-variable bounds for the 4-variable coast PSO:
# x = [delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
# gamma_p is bounded to [1.50, 1.57] rad (~85.9°–89.9°). The lower end was 1.54
# until it was measured to be BINDING: six of the twenty results-matrix cases
# converged to it exactly, and every one of them was a vacuum case
# (INCLUDE_DRAG=False also zeroes ambient pressure, so Stage 1 flies vacuum
# thrust -- higher T/W, so the vehicle wants to pitch over harder and sooner).
# The bound refused, the trajectory flew too steep, and the cost appeared as
# gravity loss. gt_vacuum at full budget, 1.54 -> 1.50: gravity loss
# 2376 -> 1749 m/s, propellant remaining 17758 -> 22025 kg (+4267), J' 0.808 ->
# 0.770, and the optimum moved to 1.5220 -- interior, 0.022 clear of the new
# bound. It also fixed an ordering that had been backwards: the vacuum case now
# finishes CHEAPER than the atmospheric one, as it must.
#
# Keep the four LB lists and Simulation/solver.py in step -- solver.py reads
# this same value now, so the apogee_check brute grid cannot drift from the
# swarms again. A narrow near-vertical
# pitch-over band — standalone constants (not derived from ALPHA_LOWEST/HIGHEST).
PSO_COAST_LB = [  0.0,    0.0,   0.0,  1.50]
PSO_COAST_UB = [2000.0, 100.0, 100.0,  1.57]
# delta_tc          : coast phase duration                    [0, 2000] s
#                     (2026-09-16: raised from 1000 s to equal the indirect-PMP
#                     swarm's PSO_UB[3], so every swarm searches the same coast span)
# delta_tr_pct      : Stage-2 burn as % of max propellant time [0, 100] %
#                     (2026-09-16: floor lowered from 50 % to equal the indirect-PMP
#                     swarm's PSO_LB[4]; a zero burn skips both arcs cleanly and is
#                     simply a miss the objective rejects)
# coast_start_pct   : coast start as % of Stage-2 burn time   [0, 100] %
# gamma_p           : pitch maneuver angle                    [1.50, 1.57] rad

# -------------- Penalty weights for coast PSO objective --------------
# No transversality term (no costates in this solver).
PSO_COAST_W_J         = 1.0     # burn-time term (J normalised by T_MAX_2)
PSO_COAST_W_ALTITUDE  = 100.0   # relative altitude error  (1% error → 1.0)
PSO_COAST_W_VELOCITY  = 100.0   # relative velocity error  (1% error → 1.0)
PSO_COAST_W_FPA       = 10.0    # FPA error in deg         (1 deg  → 10.0)
PSO_COAST_GAMMA_REF_DEG = 1.0   # FPA non-dimensionalisation reference [deg]

# -------------- Per-guidance EXTRA pso_coast decision variables --------------
# Under COAST_METHOD="pso_coast", cpr and exp_shooting expose extra decision
# variables appended after the 4 base vars [delta_tc, delta_tr_pct,
# coast_start_pct, gamma_p]:
#   cpr          -> + theta_dot  (constant pitch rate, rad/s, optimised by PSO;
#                                  initial pitch is set by gamma_p via the kick)
#   exp_shooting -> + a, b        (open-loop pitch law θ = a·exp(b·t_rel),
#                                  α = θ − γ; coefficients optimised by the PSO
#                                  instead of the per-arc fsolve shooting solve)
PSO_COAST_CPR_THETA_DOT_LB_DEG = 0.02   # [deg/s] lower bound for cpr pitch rate
PSO_COAST_CPR_THETA_DOT_UB_DEG = 1.0    # [deg/s] upper bound for cpr pitch rate
PSO_COAST_EXP_A_LB = 0.0     # exp_shooting a (initial commanded pitch ≈ [rad])
PSO_COAST_EXP_A_UB = 1.6
PSO_COAST_EXP_B_LB = -0.05   # exp_shooting b (pitch decay rate [1/s])
PSO_COAST_EXP_B_UB = 0.005
#   linear_tangent   -> + theta0, thetaf       (open-loop tangent law, tan θ linear
#   bilinear_tangent -> + theta0, thetaf, eta   in time; bilinear adds curvature)
# θ = α + γ is the commanded pitch from the local horizontal at the first
# Stage-2 ignition (theta0) and at the planned final cutoff (thetaf); the law
# runs in continuous time between them, THROUGH the coast, and is not re-epoched
# per arc. eta is the fraction of the change in tan θ completed at mid-span
# (0.5 = linear; thesis Eq. tangent_openloop). See
# Guidance/linear_tangent_steering.py for the derivation and the measurements
# behind both conventions. Under pso_coast these replace the closed-loop t_go
# form entirely, so GUIDANCE_COEFFICIENTS_FIXED, GUIDANCE_UPDATE_RATE,
# TGO_ESTIMATOR and GUIDANCE_TGO_USE_PSO_PLAN no longer reach either tangent law
# there (they still do under apogee_check / segmented, and under direct unless
# DIRECT_OPEN_LOOP_CONSTANTS, which keep the closed-loop fallback).
# Bounds from the archived batch, pitch from the local horizontal: at ignition
# +0.2..+26.3 deg (steep kicks reach ~63 deg), at cutoff -14.9..+6.9 deg; the
# PMP optimum runs +26.3 -> -14.9 deg. Margins of ~20 deg either side.
PSO_COAST_TAN_THETA0_LB_DEG = -20.0   # [deg] pitch at first Stage-2 ignition
PSO_COAST_TAN_THETA0_UB_DEG = 70.0
PSO_COAST_TAN_THETAF_LB_DEG = -40.0   # [deg] pitch at planned final cutoff
PSO_COAST_TAN_THETAF_UB_DEG = 30.0
PSO_COAST_BTS_MID_LB = 0.1            # bilinear mid-span fraction eta (0.5 = linear)
PSO_COAST_BTS_MID_UB = 0.9            # The Chapter 6 matrix (BASELINE) flies this default.
                                      # The Chapter 5 suite (BASELINE_CH5) and thesis Table
                                      # search_bounds use 0.97 (k = 31, 2026-12-05): with
                                      # a long coast arc 1 makes nearly the whole pitch
                                      # change (A_bilinear_tangent: eta = 0.94).

# -------------- Local refinement of a pso_coast result --------------
# COAST_REFINE -- after the swarm, a Nelder-Mead on the same objective from the swarm's
#   best point, inside the same bounds (thesis Section 4.3.4). The swarm point is kept if
#   the refinement does not beat it. Open-loop laws only (gravity_turn included); inert
#   for a closed-loop law.
COAST_REFINE = False
COAST_REFINE_MAX_EVALS = 4000


# -------------------------------------------------------------------
# 11c. Direct PSO   (only used when COAST_METHOD == "direct")
# -------------------------------------------------------------------

# -------------- PSO DIRECT algorithm settings --------------
PSO_DIRECT_N_PARTICLES     = 50
PSO_DIRECT_MAX_GENERATIONS = 100
PSO_DIRECT_C1              = 2.05
PSO_DIRECT_C2              = 2.05
PSO_DIRECT_OMEGA           = 0.7298
PSO_DIRECT_VMAX            = 0.5
PSO_DIRECT_SEED            = 42

# x = [gamma_p (rad), t_burn_pct (% of T_MAX_2)]
PSO_DIRECT_LB = [1.50,  50.0]
PSO_DIRECT_UB = [1.57, 100.0]

# -------------- Penalty weights for direct PSO objective --------------
# Same 4-term structure as PSO_COAST_W_* (no transversality term, no costates).
PSO_DIRECT_W_J           = 1.0     # burn-time term (J normalised by T_MAX_2)
PSO_DIRECT_W_ALTITUDE    = 100.0   # relative altitude error  (1% error -> 1.0)
PSO_DIRECT_W_VELOCITY    = 100.0   # relative velocity error  (1% error -> 1.0)
# Deliberately LOWER than PSO_COAST_W_FPA (10.0), and the asymmetry is the
# point. Under a single continuous burn the terminal altitude and flight-path
# angle are not independently reachable: with alpha == 0 the only term through
# which thrust touches gammadot is (F_T/m)*sin(alpha) (see diff_eom_base), so
# gamma is an uncontrolled state and its floor rises with altitude -- 0.33 deg
# at 190 km, 13.2 deg at 502 km. The weight therefore does not tune a solution,
# it CHOOSES WHICH MISS TO REPORT. At 10.0 the swarm returned 190 km at
# 0.37 deg; at <= 4.0 it returns 502 km at 13.2 deg, and that branch is flat all
# the way to 0.0 (measured on a 651-point grid over the whole decision box), so
# 3.0 sits inside the plateau rather than on its edge. Neither result is an
# orbit -- the 502 km one is a ballistic arc through 2371 km apoapsis with
# periapsis 899 km below the surface -- and the altitude is what Section 6.2
# compares, which is why this is set to prefer it.
PSO_DIRECT_W_FPA         = 3.0     # FPA error in deg         (1 deg  ->  3.0)
PSO_DIRECT_GAMMA_REF_DEG = 1.0     # FPA non-dimensionalisation reference [deg]

# -------------- Direct optimiser and burn cutoff (2026-09-19) --------------
# Both default to the behaviour every archived direct row was flown with.
#
# DIRECT_OPTIMIZER -- what searches the (same) objective above:
#   "pso"        : the swarm of this section.
#   "grid_brent" : exhaustive grid over gamma_p, then Brent's bounded minimisation
#                  (scipy minimize_scalar) on the bracket around the best grid point
#                  (brent1973algorithms). Where the burn time is still a decision
#                  variable it is found per gamma_p by the same grid + Brent, nested,
#                  so the method is one-dimensional throughout. Deterministic: no seed.
#                  Its bounds and resolution are the DIRECT_GRID_* below, not
#                  PSO_DIRECT_LB/UB, so the swarm's box stays as flown.
DIRECT_OPTIMIZER = "pso"
# DIRECT_LAW_TERMINATED_CUTOFF -- who ends the single burn:
#   False : the optimiser's t_burn_pct, for every law.
#   True  : under GUIDANCE_MODE = "peg_new", peg_new itself, at its own t_go; t_burn_pct
#           leaves the decision vector (x = [gamma_p]). The solver runs the major loop at
#           guidance-cycle boundaries (PEG_MAJOR_LOOP_RATE) on accepted states -- never
#           inside the ODE right-hand side -- and flies the last cycle, once t_go <=
#           max(APOLLO_FREEZE_THRESHOLD, PEG_MAJOR_LOOP_RATE), to exactly t_go with the
#           coefficients frozen. Propellant exhaustion still ends the burn.
#           INERT for every other law (no cutoff of their own), and direct only: the
#           pso_coast arcs still end on the swarm's times.
DIRECT_LAW_TERMINATED_CUTOFF = False
# DIRECT_OPEN_LOOP_CONSTANTS (2026-10-30) -- the open-loop laws under "direct":
#   False : x = [gamma_p, t_burn_pct]; the laws fly their closed-loop fallbacks.
#   True  : for linear_tangent, bilinear_tangent, cpr and exp_shooting the law's own
#           constants join the decision vector, exactly as under pso_coast (same
#           PSO_COAST_* bounds): linear_tangent [theta0, thetaf], bilinear_tangent
#           [theta0, thetaf, eta], cpr [theta_dot], exp_shooting [a, b]. The tangent
#           span runs from ignition to the burn end. Needs DIRECT_OPTIMIZER = "pso"
#           (a grid cannot carry 3-5 variables). INERT for every other law.
DIRECT_OPEN_LOOP_CONSTANTS = False
# DIRECT_REFINE -- after the swarm, a local Nelder-Mead on the same objective from the
#   swarm's best point, inside the same bounds. The swarm point is kept if the
#   refinement does not beat it. Applies to the open-loop cases only.
DIRECT_REFINE = False
DIRECT_REFINE_MAX_EVALS = 400
DIRECT_GRID_GAMMA_P_BOUNDS   = (1.50, 1.57)    # rad, = PSO_DIRECT_LB/UB[0]
DIRECT_GRID_GAMMA_P_POINTS    = 500
DIRECT_GRID_T_BURN_PCT_BOUNDS = (50.0, 100.0)   # % of T_MAX_2, = PSO_DIRECT_LB/UB[1]
# 21, not fewer: at fixed gamma_p the gravity turn's J(t_burn) has two branches
# (the 190 km and 502 km misses of the W_FPA note above), so the inner search needs
# a grid to pick the branch before Brent refines it.
DIRECT_GRID_T_BURN_PCT_POINTS = 21
DIRECT_BRENT_XATOL_GAMMA_P    = 1e-7            # rad
DIRECT_BRENT_XATOL_T_BURN_PCT = 1e-7            # % of T_MAX_2 (~3e-7 s); the gravity
                                                # turn's J moves ~3.7 per % here


# -------------------------------------------------------------------
# 11d. Multi-guidance (segmented) PSO   (only when MULTI_GUIDANCE_ENABLED)
# -------------------------------------------------------------------
# Dedicated PSO knobs for the segmented multi-law solver
# (Simulation/segmented_guidance_solver.py). It optimises the 4 base coast vars
#   x = [delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
# and, when MULTI_GUIDANCE_OPTIMIZE_ALTITUDES is True, appends the (n-1)
# activation-altitude variables of the schedule (segment 0 stays "after the kick").
# This block decouples the segmented solver from PSO_COAST_* (§11b), which it used
# to reuse. The OBJECTIVE WEIGHTS are still shared with PSO_COAST_W_* (§11b) — the
# segmented solver scores with the same coast objective.
PSO_MG_N_PARTICLES     = 100     # swarm size
PSO_MG_MAX_GENERATIONS = 250     # maximum number of generations
PSO_MG_C1              = 2.05    # cognitive parameter
PSO_MG_C2              = 2.05    # social parameter
PSO_MG_OMEGA           = 0.7298  # inertia weight
PSO_MG_VMAX            = 0.5     # maximum particle velocity (normalised)
PSO_MG_SEED            = 42      # RNG seed for reproducible runs

# Bounds for the 4 base decision vars [delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
# (same meaning/units as PSO_COAST_LB/UB, §11b). Under SEGMENTED_LAW_TERMINATED_ARCS
# (§8a-bis) the law ends both burns, x = [delta_tc, gamma_p], and only entries 0
# and 3 are read.
PSO_MG_LB = [  0.0,    0.0,   0.0,  1.50]   # burn floor = PSO_COAST_LB[1] = PSO_LB[4] (2026-09-16)
PSO_MG_UB = [2000.0, 100.0, 100.0,  1.57]   # coast bound = PSO_COAST_UB[0] (2026-09-16); the PMP's PSO_UB[3] is 3500 s since 2026-10-06

# --- Activation-altitude optimisation (segmented mode only) -----------------
# When True the segmented PSO also chooses the activation altitudes of every
# segment EXCEPT the first (which stays right after the kick), to minimise Stage-2
# burn time (same objective as pso_coast, subject to a clean orbit insertion). For
# the 3-entry default schedule (§8a-bis) that is the 2nd and 3rd laws' altitudes =
# 2 extra decision variables appended to the 4 base coast vars. False => the
# GUIDANCE_SEGMENTS altitudes are used as-is.
MULTI_GUIDANCE_OPTIMIZE_ALTITUDES = True
MULTI_GUIDANCE_ALT_LB = 10_000.0    # lower bound for optimised activation altitudes [m]
MULTI_GUIDANCE_ALT_UB = TARGET_ORBITAL_ALTITUDE   # upper bound [m]: cap at the objective orbit
                                    # altitude; still clamped at runtime to 0.98x the reference
                                    # apogee (a hand-off must sit below apogee) => effective ~490 km.


# -------------------------------------------------------------------
# 11d. Swarm exit flag and SLSQP polish  (2026-12-04; one swarm, one polish 2026-12-06)
# -------------------------------------------------------------------
# Read by pso_coast, direct (PSO only) and indirect_pmp; Simulation/hybrid_search.py.
# The swarm always runs all its *_MAX_GENERATIONS: nothing stops it early. It is
# monitored from its fitness call, one row per generation (champion J', propellant,
# orbit miss, crash fraction), without changing a single evaluation, and archived as
# hybrid_hist_*. After the swarm an exit flag is written to the archive and the CSV
# (search_pso_exit): FEASIBLE/INFEASIBLE, STALLED/STILL_IMPROVING, ON_BOUND[i].
# With SWARM_LOCAL_POLISH = "none" the search and its result are the plain swarm's.
#
# Feasible: the champion's orbit miss is inside all three tolerances.
FEAS_DH_M   = 1.0          # |altitude miss| [m]
FEAS_DV_MS  = 0.01         # |speed miss| [m/s]
FEAS_DG_DEG = 1e-3         # |flight-path angle| [deg]
#
# Path limits of the indirect_pmp search (Chapter 5 Cases D4 and D5, 2026-12-11). None = off,
# and the search is unchanged. When set, each flight's value is read after it from the flown
# samples (never in the ODE right-hand side; indirect_pso_solver.path_metrics), the swarm adds
# PENALTY_W_PATH times the relative violation to J', and the SLSQP polish takes the limit as
# an inequality constraint; feasible() requires it, within the tolerance below.
# - QALPHA_LIMIT_KPA_DEG: peak q*|alpha| of the powered flight. Stage 1 from the law's own
#   pitch on its 0.01 s grid (a steered STAGE1_LAW only), Stage 2 on the PMP's thrust arcs.
#   168 kPa deg: the rule of thumb quoted in Edberg and Costa (2022), p. 575.
# - ALTITUDE_FLOOR_KM: once the flight has climbed through it, it never comes back below.
#   Each arc's lowest point is refined between samples (cubic Hermite, r' = v sin gamma).
QALPHA_LIMIT_KPA_DEG = None
ALTITUDE_FLOOR_KM    = None
PENALTY_W_PATH       = 100.0     # 1 % over the limit -> 1.0, as the orbit terms
FEAS_QALPHA_REL      = 1e-3      # q*alpha above the limit by at most this fraction
FEAS_FLOOR_M         = 10.0      # lowest point below the floor by at most this [m]
#
# The ground as an SLSQP constraint (indirect_pmp without an atmosphere; Chapter 5 Case D2,
# 2026-12-13). A flight that hits the ground is a crash: it has no miss and no slope, so
# SLSQP cannot follow an optimum that skims the surface, and D2's does. When True, and only
# while SLSQP runs: the lowest altitude is an inequality, as ALTITUDE_FLOOR_KM's (a floor of
# FEAS_FLOOR_M, so the point kept stays above 0 m; ALTITUDE_FLOOR_KM's own when it is set),
# and the crash event sits 200 km underground, so a trial flight that dips has a value.
# The swarm, the J' and the flight archived keep the crash at 0 m. Needs INCLUDE_DRAG = False
# (the equations of motion hold underground only without an atmosphere) and
# SWARM_LOCAL_POLISH = "slsqp"; raises otherwise. No other GUIDANCE_MODE reads it.
SLSQP_GROUND_CONSTRAINT = False
#
# STALLED / STILL_IMPROVING in the exit flag: was the champion feasible over the last
# SWARM_STALL_WINDOW generations with its propellant up by less than SWARM_STALL_KG?
# Neither word when the champion missed the orbit in that window (2026-12-11).
# A diagnostic only. (The stall hand-off that ended the swarm on it, SWARM_STALL_HANDOFF,
# was removed 2026-12-06.)
SWARM_STALL_WINDOW  = 200        # [generations]
SWARM_STALL_KG      = 1.0        # [kg]
#
# SWARM_LOCAL_POLISH -- "none" | "slsqp". "slsqp": one SLSQP run from the swarm's
# champion, minimising the burn-time fraction subject to the three orbit conditions as
# equality constraints (variables scaled to [0, 1]; the PMP's costate direction as two
# angles; central differences of step SLSQP_EPS, one-sided at a bound or where a probe
# crashes). It stops on SLSQP's own convergence test (mode 0, label CONVERGED), set in
# physical units: an iteration changes the propellant by less than SLSQP_STOP_KG, and
# the orbit miss |dh|/FEAS_DH_M + |dv|/FEAS_DV_MS + |dg|/FEAS_DG_DEG is below
# SLSQP_STOP_MISS. A run that cannot meet the orbit (an infeasible swarm point against a
# bound, a law whose miss moves in steps) stops after SLSQP_STALL_ITER iterations
# without progress: each changed the propellant by less than SLSQP_STOP_KG, and over
# them the miss came down by less than SLSQP_STOP_MISS (label STALLED; FAILED when the
# point is not feasible). SLSQP_MAX_ITER is only a cap. The polished point is
# kept whenever it is feasible and not a longer burn than the swarm point's, whatever
# the ending; the label says how SLSQP ended (search_local_exit) and every accepted
# iterate is archived (hybrid_polish_hist_*).
# It replaces COAST_REFINE's and DIRECT_REFINE's Nelder-Mead, which are then skipped.
# Not the PMP's dev-notes/pmp_swarm_polish.py: no transversality condition is imposed,
# so the polished PMP point is the optimum of the parameterised problem, not a certified
# extremal. (SLSQP_FTOL = 1e-12 and the restart rounds SLSQP_ROUNDS were removed
# 2026-12-06: that test needed a nanometre orbit miss and was met only by chance.)
SWARM_LOCAL_POLISH = "none"
SLSQP_STOP_KG   = 0.01       # [kg] propellant gained by one iteration, below which ...
SLSQP_STOP_MISS = 0.1        # ... and with the orbit miss below this fraction, it stops
SLSQP_STALL_ITER = 10        # iterations running without progress that end a run (STALLED)
SLSQP_MAX_ITER  = 1000       # cap only (the Chapter 5 polishes end in 2 to 177)
SLSQP_EPS       = 1e-6       # central-difference step on the [0, 1]-scaled variables
                             # (forward differences of this step were 19 % off on the PMP)


# ===================================================================
# 12. FAST-RUN MODE
# ===================================================================
# If True, skips optimization and uses pre-determined optimal kick angles
RUN_FAST = False

# Optimal kick angles for each guidance mode (in radians)
# These values should be updated after running optimization for each mode
OPTIMAL_KICK_ANGLES = {
    "gravity_turn": -np.deg2rad(3.0),           # Update after optimization
    "linear_tangent": -np.deg2rad(3.0),         # Update after optimization
    "bilinear_tangent": -np.deg2rad(3.0),       # Update after optimization
    "apollo": -np.deg2rad(4.5),                  # Update after optimization
    "peg": -np.deg2rad(3.0),                     # Update after optimization
    "peg_new": -np.deg2rad(3.0),                 # Update after optimization
    "exp_shooting": -np.deg2rad(3.0),            # Update after optimization
}


# ===================================================================
# 13. SIMULATION OUTPUT & TIMING
# ===================================================================
TIME_STEP = 0.01                              # output sampling interval for t_eval; [s]
                                              # (integration itself is adaptive, max_step=1)
DURATION_AFTER_SIMULATION = 1000.               # duration of simulation after reaching desired orbit; [s]

# -------------- Plot output --------------
# By default the twenty-plot suite only DISPLAYS its figures (a single plt.show()
# at the end of main.py) and writes no PNGs. Set SAVE_PLOTS=True to also save
# them. Applies to every guidance mode (single-law + segmented). It says nothing
# about whether the run itself is kept -- that is ARCHIVE_RUNS, further down, and
# it is on by default.
SAVE_PLOTS = False                            # False = display only, no PNGs

# The root for EVERY figure the simulator writes -- the twenty-plot suite, the
# run card, the comparison overlays and the Chapter 6 figure set. Data goes to
# ARCHIVE_DIR, pictures go here, and the two never mix: an archive directory can
# then be copied, compared or cleared without dragging PNGs behind it.
#
#   Output_Plots/<run_id>/            every figure drawn for one run
#   Output_Plots/comparisons/         run_archive.py compare
#   Output_Plots/chapter_figures/     Plots/results_figures/make_all.py
#
# A RELATIVE path is resolved against Tese/src, not the working directory. It
# used to be cwd-relative, which is how the nested Tese/src/Tese/src/Output/plots
# tree in this repository came to exist.
SAVE_PLOTS_DIR = "Output_Plots"

# Which plotting suite main.py runs at the end of a single run.
#
#   "legacy"  Plots/new_metrics — the twenty per-run diagnostic plots. One
#             quantity per figure, one trajectory, everything the model
#             computes. The right tool for finding out why a run did something.
#   "new"     Plots/results_figures — the four-panel run card in the style of
#             the Chapter 6 figures: trajectory, altitude and speed, the three
#             angles together, dynamic pressure and Mach. One page instead of
#             twenty, and it is what the thesis prints.
#   "both"    both of the above.
#   "none"    no figures at all. A long solve otherwise ends by building twenty
#             windows before it will let go of the console.
#
# Only the run card is available here, not the full sixteen: the rest of the
# chapter set are comparisons ACROSS cases -- a baseline overlaid with the one
# case that differs from it -- and a single run has nothing to compare against.
# Those are built from a results-matrix batch by
#   python -m Plots.results_figures.make_all
# see Plots/results_figures/make_all.py.
#
# SAVE_PLOTS applies to both suites. Neither setting has anything to do with
# whether the RUN is kept -- see ARCHIVE_RUNS below.
PLOT_SUITE = "legacy"     # Options: "legacy", "new", "both", "none"

# -------------- Run archiving --------------
# Every run writes a complete, self-describing archive of itself: the trajectory,
# every diagnostic channel, the PSO convergence curve, the arc times, and a
# manifest holding every value in this file, the vehicle constants, and the git
# commit. Three files sharing a stem, under ARCHIVE_DIR:
#
#   <run_id>.npz   <run_id>.json   <run_id>.manifest.json
#
# INDEPENDENT of SAVE_PLOTS and PLOT_SUITE, deliberately. Those two are named for
# images; whether tens of minutes of solving survive the process is a different
# question, and archiving works under PLOT_SUITE = "none" like any other value.
#
# The run id is <architecture>_<law>_<date>_<time>, so a second run of the same
# configuration never overwrites the first. Browse them with
#   python Tese/src/run_archive.py list
# and overlay any two (or five) with
#   python Tese/src/run_archive.py compare <run_id> <run_id> ...
#
# A few hundred kB per run against a solve measured in tens of minutes; turn it
# off only if you genuinely do not want the run back.
ARCHIVE_RUNS = True
# Where archives are written -- DATA only; figures go to SAVE_PLOTS_DIR. As
# there, a RELATIVE path is resolved against Tese/src rather than the working
# directory, so running main.py from inside Tese/src cannot produce a second
# output tree the way it once produced a nested Tese/src/Tese/src/Output/plots.
ARCHIVE_DIR = "Output/runs"
# Free text stored in the manifest and shown by `run_archive.py list`. Use it to
# say why a run was flown; nothing else records that.
ARCHIVE_LABEL = ""

# ===================================================================
# 14. DEBUGGING FLAGS
# ===================================================================
INTERRUPTS_PRINT = False
EVENTS_PRINT = True
