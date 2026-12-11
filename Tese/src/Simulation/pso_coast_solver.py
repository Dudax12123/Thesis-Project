"""
PSO Coast Solver

4-variable PSO for all guidance modes except ``indirect_pmp``.

Optimises jointly:
    x = [delta_tc,          coast phase duration [s]
         delta_tr_pct,      Stage-2 burn as % of T_MAX_2 [%]
         coast_start_pct,   coast start as % of Stage-2 burn time [%]
         gamma_p]           pitch maneuver (kick) angle [rad]

Trajectory structure — Thrust → Coast → Thrust with direct orbit insertion
(no separate circularisation burn), identical to the indirect_pmp arc layout
but without PMP costates.

During thrust arcs the steering angle alpha is computed by the guidance mode
selected in simulation_parameters.GUIDANCE_MODE.  All guidance state that
would normally live in rocket_ascent module-level globals is carried in a
``GuidanceState`` dataclass created fresh per particle evaluation so that
PSO particle evaluations do not interfere with each other.

Objective (4 terms, no transversality):
    J' = w_J * J_nd  +  w_alt * |Δh_nd|  +  w_vel * |ΔV_nd|  +  w_fpa * |Δγ_nd|
    + CRASH_PENALTY  (if trajectory crashed)

PyGMO is required (same as indirect_pso_solver).
"""

import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import numpy as np
from functools import partial

from scipy.integrate import solve_ivp

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE.parent))

from Auxiliary import constants as c
from Auxiliary import earth_rotation as earth_rot
from Auxiliary import gravity as grav
from Auxiliary import rocket_specs as r
from Input_File import simulation_parameters as sim_params
import Simulation.rocket_ascent as ra
import Simulation.penalty_schedule as penalty_schedule
import Simulation.hybrid_search as hybrid
from Simulation.penalty_schedule import penalty as _penalty
import Guidance.apollo_guidance as apollo_guidance_module
import Guidance.linear_tangent_steering as lts_guidance
import Guidance.bilinear_tangent_steering as bts_guidance
import Guidance.cpr_guidance as cpr_guidance_module
import Guidance.peg_guidance as peg_guidance_mod
import Guidance.peg_guidance_new as peg_new_mod
import Guidance.exp_shooting_guidance as exp_shoot_mod
import Guidance.gravity_turn as gravity_turn_mod

# ---------------------------------------------------------------------------
# State-strip helper (mirrors indirect_pso_solver._strip_to_pmp_state)
# ---------------------------------------------------------------------------

def _strip_to_pmp_state(state, lat_fallback_rad):
    """Return [s, r, v, γ, m]; velocity stays in the rotating (ground-relative)
    frame.

    Earth rotation is accounted for ONCE — in the objective velocity target
    (``v_circular = √(μ/r) − v_rot``).  No ECEF→ECI conversion is applied here,
    so the trajectory velocity and the objective target are both rotating-frame
    and the rotation credit is not double-counted.  (``lat_fallback_rad`` is
    retained for call-site compatibility.)
    """
    return np.array(state[:5], dtype=float)


def _state_with_lat(state):
    """Append launch latitude as ``state[5]`` for guidance laws that apply the
    Earth-rotation velocity credit.

    The pso_coast physical state is 5-element ``[s, r, v, γ, m]``, but
    ``apollo_guidance.compute_apollo_coefficients`` only credits Earth's surface
    rotation speed (``vx_target = √(μ/r) − Ω·r·cos(lat)``, matching the
    rotating-frame objective) when ``len(state) > 5``.  Use the launch latitude
    only — no azimuth — consistent with the rest of the rotating-frame
    convention.  Returns the plain 5-element state when rotation is disabled
    (then inertial target == rotating target).
    """
    lat_rad = np.deg2rad(sim_params.LAUNCH_LATITUDE)
    return earth_rot.append_latitude(state, lat_rad, sim_params.ENABLE_EARTH_ROTATION)


# ---------------------------------------------------------------------------
# Derived Stage-2 constants (computed once at import time, same as indirect_pso_solver)
# ---------------------------------------------------------------------------
_MDOT_2 = r.F_THRUST_2 / (r.ISP_2 * c.G_0)
_T_MAX_2 = r.M_PROP_2 / _MDOT_2
_T_IGNITION_DELAY = r.TIME_SECOND_ENGINE_IGNITION - r.TIME_First_STAGE_SEPARATION

# Dry mass threshold: thrust is cut when mass drops at or below this.
_DRY_MASS_2 = r.M_STRUCTURE_2 + r.M_PAYLOAD

# ---------------------------------------------------------------------------
# Integration tolerances (same as indirect_pso_solver for consistency)
# ---------------------------------------------------------------------------
_RTOL = 1e-9
_ATOL = 1e-9
_MAX_STEP = 10.0

# Per-generation PSO convergence history (same format as LAST_PSO_HISTORY).
LAST_PSO_COAST_HISTORY = None
# COAST_REFINE only: swarm vs refined J and point of the last run (None otherwise).
LAST_COAST_REFINE = None

CRASH_PENALTY = 1e20


# ===========================================================================
# GuidanceState — per-particle mutable guidance state
# ===========================================================================

@dataclass
class GuidanceState:
    """
    Carries guidance state for one trajectory evaluation.

    Created fresh per PSO particle so evaluations do not share module globals.
    The same instance is passed through Arc 1, coast, and Arc 3, so guidance
    coefficients computed before the coast are available after it.
    """
    # Common
    guidance_phase_active: bool = False
    time_guidance_start: float = 0.0
    last_guidance_update_time: float = 0.0
    guidance_coefficients: List[float] = field(
        default_factory=lambda: [0.0, 0.0, 0.0, 0.0])

    # Apollo
    apollo_coefficients_frozen: bool = False
    apollo_freeze_time: Optional[float] = None
    apollo_previous_tgo: Optional[float] = None
    # True: the CALLER refreshes apollo's coefficients at guidance-cycle boundaries
    # on accepted states and sets guidance_coefficients / apollo_freeze_time;
    # _compute_alpha_stage2 only evaluates them. Set by reference_track_solver. The
    # in-RHS refresh fires on solve_ivp's speculative trial points too, and dates
    # the coefficients from a time the integrator then steps back from (measured
    # 2026-09-23: apollo's arc 1 ended 966 m/s short). False everywhere else
    # (unchanged).
    apollo_external: bool = False

    # LTS / bilinear
    lts_previous_tgo: Optional[float] = None

    # PEG
    peg_A: float = 0.0
    peg_B: float = 0.0
    peg_T: Optional[float] = None
    peg_t_epoch: Optional[float] = None
    peg_frozen: bool = False

    # PEG_new
    peg_new_vgo_r: float = 0.0
    peg_new_vgo_theta: float = 0.0
    peg_new_L0: float = 1.0
    peg_new_tgo: Optional[float] = None
    peg_new_t_lambda: float = 0.0
    peg_new_lambda_r: float = 0.0
    peg_new_t_epoch: Optional[float] = None
    peg_new_frozen: bool = False
    # True: the CALLER runs peg_new's major loop at guidance-cycle boundaries on
    # accepted states and sets the coefficients above; _compute_alpha_stage2 only
    # reads them. Set by direct_pso_solver under DIRECT_LAW_TERMINATED_CUTOFF so the
    # law, not the optimiser, ends the burn. False everywhere else (unchanged).
    peg_new_external: bool = False

    # GUIDANCE_REFRESH_MODE="cycle" (set only by solve_guided_arc): refresh_force opens
    # the refresh gate for the one RHS call made on the accepted state at a cycle
    # boundary; refresh_hold keeps it -- and apollo's freeze latch -- shut while the
    # cycle is integrated. Both False otherwise, which leaves every gate as it was.
    refresh_force: bool = False
    refresh_hold: bool = False

    # exp_shooting
    exp_shoot_a: Optional[float] = None
    exp_shoot_b: Optional[float] = None
    exp_shoot_epoch: Optional[float] = None

    # CPR
    cpr_theta_initial: Optional[float] = None
    cpr_theta_dot: Optional[float] = None
    cpr_t_start: Optional[float] = None

    # PSO-provided extra decision variables (pso_coast). When set (not None) they
    # override the per-mode default: cpr uses pso_cpr_theta_dot (the PSO-optimised
    # constant pitch rate) instead of CPR_THETA_DOT/tgo; exp_shooting uses
    # (pso_exp_a, pso_exp_b) instead of the per-arc fsolve shooting solve. These
    # are constant for the whole trajectory and are NOT reset by
    # restart_for_new_burn (only the working copies are).
    pso_cpr_theta_dot: Optional[float] = None
    pso_exp_a: Optional[float] = None
    pso_exp_b: Optional[float] = None

    # linear_tangent / bilinear_tangent open-loop constants (pso_coast). When
    # pso_tan_theta0 is set the law is flown open-loop from them instead of the
    # closed-loop t_go form. tan_t0 / tan_tf are the first ignition and the
    # PLANNED final cutoff: the law runs in continuous time between them, through
    # the coast, so none of these is touched by restart_for_new_burn.
    pso_tan_theta0: Optional[float] = None
    pso_tan_thetaf: Optional[float] = None
    pso_tan_eta: Optional[float] = None
    tan_t0: Optional[float] = None
    tan_tf: Optional[float] = None

    # gravity_turn's Stage-2 pitch-and-hold (GT_STAGE2_PITCH_HOLD): the held
    # pitch gamma_ign + delta2 [rad], set by the solver at the first Stage-2 ignition
    # (outside the ODE). Cleared by restart_for_new_burn: a burn after a coast opens
    # with no kick. None leaves the gravity turn at alpha = 0, as before.
    gt_hold_theta: Optional[float] = None

    # Alpha / time log for dense-output post-processing
    alpha_log: List[float] = field(default_factory=list)
    time_log: List[float] = field(default_factory=list)

    # t_go log (apollo / linear_tangent / bilinear_tangent modes)
    tgo_log: List[float] = field(default_factory=list)
    tgo_time_log: List[float] = field(default_factory=list)

    # PSO-planned t_go override (set by run_pso_*_trajectory/_full before
    # solve_ivp; absolute time at which the current/next thrust arc is
    # planned to reach the target). Used by _tgo_for_guidance when
    # sim_params.GUIDANCE_TGO_USE_PSO_PLAN is True.
    tgo_deadline: Optional[float] = None

    # --- Segmented (multi-law) guidance — all default-inert ---------------
    # Set per-segment by segmented_guidance_solver. The single-law path leaves
    # these unset, so behaviour is byte-identical to before:
    #   target            : SegmentTarget aiming this segment at a PMP waypoint
    #                       (None ⇒ original circular-orbit terminal target)
    #   mode_override     : guidance law for this segment
    #                       (None ⇒ sim_params.GUIDANCE_MODE)
    #   force_planned_tgo : use the planned-deadline countdown (tgo_deadline − t)
    #                       regardless of GUIDANCE_TGO_USE_PSO_PLAN (False ⇒ unchanged)
    target: Optional[object] = None
    mode_override: Optional[str] = None
    force_planned_tgo: bool = False

    def restart_for_new_burn(self):
        """Re-baseline guidance at the start of a new thrust arc (post-coast).

        The coast is dead time, so every time-epoch reference the guidance laws
        carry (``exp_shoot_epoch``, ``cpr_t_start``, ``peg_t_epoch``/``peg_T``,
        ``apollo_freeze_time``) must restart at the second-burn ignition rather
        than the first.  Clearing the ``guidance_phase_active`` latch makes
        ``_compute_alpha_stage2`` re-run its one-time init block from the current
        (post-coast) state; the per-mode "frozen" flags and the exp-shooting
        coefficients are reset so that re-init actually recomputes them.
        """
        self.guidance_phase_active = False
        self.peg_frozen = False
        self.peg_new_frozen = False
        self.apollo_coefficients_frozen = False
        self.exp_shoot_a = None
        self.exp_shoot_b = None
        self.gt_hold_theta = None

    def discard_logs_after(self, t_cut):
        """Drop the output logs' entries later than *t_cut*.

        solve_ivp evaluates the right-hand side at trial times beyond the step
        it goes on to accept, and every evaluation appends to these logs. When
        an event ends an integration and the next one flies a different law
        from the same instant -- the segmented schedule's hand-off -- the
        entries the ended integration made past the event interleave with the
        new law's once the log is sorted by time, and the recorded alpha dips
        to the old law's value for single samples (show_seg_fixed_alt: the
        gravity turn's alpha = 0 logged up to 9 s past the 120 km hand-off,
        found 2026-09-30). Call it at the event, before the next law flies.
        The logs are output-only, so no flight and no objective value changes.
        """
        for times, values in ((self.time_log, self.alpha_log),
                              (self.tgo_time_log, self.tgo_log)):
            kept = [(t, v) for t, v in zip(times, values) if t <= t_cut]
            times[:] = [t for t, _v in kept]
            values[:] = [v for _t, v in kept]


@dataclass
class SegmentTarget:
    """Terminal target for one guidance segment (rotating, ground-relative frame).

    Built by the segmented driver from a PMP-reference waypoint so an intermediate
    segment can aim at an (altitude, speed, flight-path-angle) point with a
    possibly NON-ZERO terminal gamma — unlike the circular-orbit target
    (gamma_T = 0) used by the single-law path. ``v`` is already in the rotating
    frame (it comes straight from the PMP reference), so no Earth-rotation credit
    is applied to it.
    """
    r: float                              # target radius from Earth centre [m]
    alt: float                            # target altitude [m]
    v: float                              # target speed (rotating frame) [m/s]
    gamma: float                          # target flight-path angle [rad]
    freeze_threshold: Optional[float] = None   # per-segment APOLLO_FREEZE_THRESHOLD override

    @property
    def v_theta_T(self):
        return self.v * np.cos(self.gamma)

    @property
    def v_r_T(self):
        return self.v * np.sin(self.gamma)

    @classmethod
    def from_waypoint(cls, wp, freeze_threshold=None):
        """Build from a waypoint dict {r, v, gamma, ...} (see segment_reference)."""
        return cls(r=float(wp["r"]), alt=float(wp["r"]) - c.R_EARTH,
                   v=float(wp["v"]), gamma=float(wp["gamma"]),
                   freeze_threshold=freeze_threshold)


# ===========================================================================
# t_go helpers (Stage-2 context — main_engine_cutoff = True always here)
# ===========================================================================

def _v_circular_rotating(r_target):
    """Rotating-frame circular velocity ``√(μ/r) − v_rot`` (launch-latitude
    v_rot), matching the pso_coast objective and apollo's coefficient target so
    the guidance velocity/t_go targets stay consistent with the rotating-frame
    trajectory.  Returns the inertial value when Earth rotation is disabled."""
    lat_rad = np.deg2rad(sim_params.LAUNCH_LATITUDE)
    return earth_rot.v_circular_rotating(r_target, lat_rad, sim_params.ENABLE_EARTH_ROTATION)


def _compute_tgo_stage2(state, F_T, Isp, previous_tgo=None):
    """
    Stage-2 t_go. Default = rocket-equation estimate; if TGO_ESTIMATOR=="peg_new",
    use peg_new's gravity-aware estimate instead (same rotating-frame target).
    Mirrors the Stage-2 branch of rocket_ascent._compute_apollo_tgo.
    """
    if getattr(sim_params, "TGO_ESTIMATOR", "rocket_equation") == "peg_new" and F_T > 0.0:
        r_target = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
        return max(peg_new_mod.peg_new_tgo(
            state, r_target, c.MU_EARTH, Isp * c.G_0, F_T,
            v_theta_T=_v_circular_rotating(r_target)), 0.1)

    r_val, v, gamma, m = state[1], state[2], state[3], state[4]
    remaining_prop = m - _DRY_MASS_2
    if remaining_prop <= 0.0:
        return 0.0
    Ve = Isp * c.G_0
    if F_T <= 0.0 or Ve <= 0.0:
        return float(previous_tgo) if previous_tgo is not None else 0.0

    mdot  = F_T / Ve
    T_BUP = remaining_prop / mdot

    r_target   = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    vx_current = v * np.cos(gamma)
    vy_current = v * np.sin(gamma)
    vx_target  = _v_circular_rotating(r_target)   # rotating-frame circular target
    VG = np.sqrt((vx_target - vx_current) ** 2 + vy_current ** 2)

    if VG > 0.0:
        tgo = T_BUP * (1.0 - np.exp(-VG / Ve))
    else:
        tgo = float(previous_tgo) if previous_tgo is not None else 0.0

    return float(np.clip(tgo, 0.1, T_BUP))


def _tgo_for_guidance(t, state, F_T, Isp, gs, previous_tgo=None):
    """t_go fed to apollo/linear_tangent/bilinear_tangent/cpr/peg.

    Returns the PSO-planned burn-arc countdown (``gs.tgo_deadline - t``) when
    ``sim_params.GUIDANCE_TGO_USE_PSO_PLAN`` is enabled and a deadline has been
    set, else the rocket-equation estimate from ``_compute_tgo_stage2``.

    In segmented mode the driver sets ``gs.force_planned_tgo`` so the
    planned-deadline countdown is used unconditionally (this is the anti-collapse
    fix: a wall-clock countdown never saturates across the stage boundary).
    """
    if getattr(gs, "force_planned_tgo", False) and gs.tgo_deadline is not None:
        return max(gs.tgo_deadline - t, 0.1)
    if sim_params.GUIDANCE_TGO_USE_PSO_PLAN and gs.tgo_deadline is not None:
        return max(gs.tgo_deadline - t, 0.1)
    return _compute_tgo_stage2(state, F_T, Isp, previous_tgo)


# ===========================================================================
# Per-step guidance alpha dispatch (Stage 2 only)
# ===========================================================================

def _compute_alpha_stage2(t, state, F_T, Isp, gs):
    """
    Compute steering angle alpha for Stage 2 and update gs.

    Called at every ODE evaluation during thrust arcs.  The GuidanceState gs
    is mutated in place (initialization and per-step updates).  (t, alpha) are
    appended to gs.time_log / gs.alpha_log for later interpolation.

    Returns alpha [rad].
    """
    s, r_val, v, gamma, m = state[:5]
    mode  = (gs.mode_override if getattr(gs, "mode_override", None) is not None
             else sim_params.GUIDANCE_MODE)

    # Replayed indirect-PMP segment: command the stored optimal control α at the
    # current altitude (set by the segmented driver). This branch is reached ONLY
    # when a segment's law is the new "indirect_pmp" mode, so every other guidance
    # path is unaffected.
    if mode == "indirect_pmp":
        replay = getattr(gs, "replay_alpha", None)
        alpha = float(replay(state)) if replay is not None else 0.0
        gs.time_log.append(t)
        gs.alpha_log.append(alpha)
        return alpha

    r_tgt = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    Ve    = Isp * c.G_0

    # Open-loop tangent law with swarm-chosen constants (pso_coast). No t_go,
    # no coefficient refresh: see Guidance/linear_tangent_steering.py.
    open_loop_tan = (mode in ("linear_tangent", "bilinear_tangent")
                     and gs.pso_tan_theta0 is not None)

    # --- Resolve the per-segment terminal target ---------------------------
    # The segmented driver sets gs.target (a SegmentTarget) to aim this segment at
    # a PMP-reference waypoint with a possibly non-zero terminal flight-path angle.
    # When gs.target is None (single-law path) every resolved value below
    # reproduces the original circular-orbit targeting exactly.
    target = getattr(gs, "target", None)
    if target is not None:
        r_tgt          = target.r
        seg_alt        = target.alt
        seg_v_theta_T  = target.v_theta_T
        seg_v_r_T      = target.v_r_T
        seg_term_gamma = target.gamma
        seg_term_v     = target.v
        freeze_thr     = (target.freeze_threshold if target.freeze_threshold is not None
                          else sim_params.APOLLO_FREEZE_THRESHOLD)
    else:
        seg_alt        = sim_params.TARGET_ORBITAL_ALTITUDE
        seg_v_theta_T  = _v_circular_rotating(r_tgt)
        seg_v_r_T      = 0.0
        seg_term_gamma = None
        seg_term_v     = None
        freeze_thr     = sim_params.APOLLO_FREEZE_THRESHOLD

    def _lts_coeffs(st, tg):
        if seg_term_gamma is None:
            return lts_guidance.compute_lts_coefficients(st, seg_alt, tg)
        return lts_guidance.compute_lts_coefficients_advanced(
            st, seg_alt, tg, terminal_gamma=seg_term_gamma)

    def _apollo_coeffs(st, tg):
        return apollo_guidance_module.compute_apollo_coefficients(
            _state_with_lat(st), seg_alt, tg, use_downrange_constraint=False,
            terminal_velocity=seg_term_v, terminal_gamma=seg_term_gamma,
            terminal_altitude=(seg_alt if target is not None else None))

    # -----------------------------------------------------------------------
    # Initialization — runs once when guidance becomes active (Stage-2 ignition)
    # -----------------------------------------------------------------------
    if not gs.guidance_phase_active and F_T > 0:
        gs.guidance_phase_active     = True
        gs.time_guidance_start       = t
        gs.last_guidance_update_time = t

        if mode == "cpr":
            # Initial pitch = current FPA (set by the PSO gamma_p kick), so alpha
            # is continuous (0) at ignition. The constant pitch rate is the PSO
            # decision variable pso_cpr_theta_dot; CPR_THETA_DOT/MODE are only the
            # fallback used by the apogee_check path (not reached here).
            gs.cpr_theta_initial = gamma
            if gs.pso_cpr_theta_dot is not None:
                gs.cpr_theta_dot = gs.pso_cpr_theta_dot
            elif sim_params.CPR_THETA_DOT_MODE == "manual":
                gs.cpr_theta_dot = np.deg2rad(sim_params.CPR_THETA_DOT)
            else:
                tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, None)
                gs.cpr_theta_dot = gs.cpr_theta_initial / max(tgo, 0.1)
            gs.cpr_t_start = t

        elif (mode in ("linear_tangent", "bilinear_tangent", "apollo")
                and not open_loop_tan
                and not (mode == "apollo" and gs.apollo_external)):
            tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, None)
            if mode == "apollo":
                gs.apollo_previous_tgo = tgo
            else:
                gs.lts_previous_tgo = tgo

            if mode == "linear_tangent":
                gs.guidance_coefficients = _lts_coeffs(state, tgo)
            elif mode == "bilinear_tangent":
                gs.guidance_coefficients = bts_guidance.compute_bilinear_coefficients(
                    state, seg_alt, tgo, terminal_gamma=seg_term_gamma)
            elif mode == "apollo":
                gs.guidance_coefficients = _apollo_coeffs(state, tgo)
                gs.apollo_freeze_time        = t
                gs.apollo_coefficients_frozen = False

        elif mode == "peg":
            if sim_params.GUIDANCE_TGO_USE_PSO_PLAN and gs.tgo_deadline is not None:
                gs.peg_T = max(gs.tgo_deadline - t, 0.1)
                gs.peg_A, gs.peg_B = peg_guidance_mod.compute_peg_AB(
                    state[:5], gs.peg_T, Ve, F_T, r_tgt)
            else:
                dry    = _DRY_MASS_2
                T_seed = max(m - dry, 0.1) / (F_T / Ve)
                _damp  = (sim_params.PEG_CONVERGENCE_DAMPING
                          if sim_params.PEG_CONVERGENCE_MODE == "damped" else 1.0)
                _tol   = (sim_params.PEG_CONVERGENCE_TOL
                          if sim_params.PEG_CONVERGENCE_MODE == "damped" else 0.0)
                gs.peg_A, gs.peg_B, gs.peg_T = peg_guidance_mod.converge_peg(
                    state[:5], T_seed, Ve, F_T, r_tgt, c.MU_EARTH,
                    max_iter=sim_params.PEG_CONVERGENCE_MAX_ITER,
                    tol=_tol, damping=_damp,
                    v_theta_T=_v_circular_rotating(r_tgt))
            gs.peg_t_epoch = t
            gs.peg_frozen  = False

        elif mode == "peg_new" and not gs.peg_new_external:
            (gs.peg_new_vgo_r, gs.peg_new_vgo_theta,
             gs.peg_new_L0,    gs.peg_new_tgo,
             gs.peg_new_t_lambda, gs.peg_new_lambda_r) = peg_new_mod.peg_new_major_loop(
                 state[:5], r_tgt, c.MU_EARTH, Ve, F_T,
                 v_theta_T=seg_v_theta_T, v_r_T=seg_v_r_T)
            gs.peg_new_t_epoch = t
            gs.peg_new_frozen  = False

        elif mode == "exp_shooting":
            # Under pso_coast the (a, b) pitch-law coefficients are PSO decision
            # variables (pso_exp_a/pso_exp_b), so the open-loop law θ = a·exp(b·t_rel)
            # is re-epoched at each thrust arc (restart_for_new_burn nulls the
            # working copies) but uses the same PSO-optimised (a, b) — the coast is
            # handled like the feedback laws (epoch reset), not via a per-arc
            # shooting solve. Falls back to the fsolve shooting solve only if no PSO
            # values were supplied (e.g. a direct apogee_check-style call).
            if gs.pso_exp_a is not None:
                gs.exp_shoot_a, gs.exp_shoot_b = gs.pso_exp_a, gs.pso_exp_b
            else:
                gs.exp_shoot_a, gs.exp_shoot_b = exp_shoot_mod.optimize_exp_pitch(
                    state[:5], r_tgt, c.MU_EARTH, F_T, Isp, r.M_STRUCTURE_2, c.G_0)
            gs.exp_shoot_epoch = t

    # -----------------------------------------------------------------------
    # Per-step alpha computation
    # -----------------------------------------------------------------------
    alpha = 0.0

    if gs.guidance_phase_active and F_T > 0:

        if open_loop_tan:
            if mode == "linear_tangent":
                alpha = lts_guidance.open_loop_alpha(
                    t, gs.tan_t0, gs.tan_tf, gamma,
                    gs.pso_tan_theta0, gs.pso_tan_thetaf)
            else:
                alpha = bts_guidance.open_loop_alpha(
                    t, gs.tan_t0, gs.tan_tf, gamma,
                    gs.pso_tan_theta0, gs.pso_tan_thetaf, gs.pso_tan_eta)

        elif mode == "gravity_turn":
            alpha = (0.0 if gs.gt_hold_theta is None else
                     gravity_turn_mod.pitch_hold_alpha(gs.gt_hold_theta, gamma, v, r_val))

        elif mode == "cpr":
            alpha = cpr_guidance_module.cpr_alpha(
                t, gs.cpr_t_start, gs.cpr_theta_initial,
                gs.cpr_theta_dot, gamma,
                clamp_horizontal=sim_params.CPR_HORIZONTAL_CLAMP)

        elif mode == "linear_tangent":
            if (not sim_params.GUIDANCE_COEFFICIENTS_FIXED
                    and (gs.refresh_force or (not gs.refresh_hold and
                         (t - gs.last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE))):
                tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, gs.lts_previous_tgo)
                gs.lts_previous_tgo = tgo
                gs.guidance_coefficients = _lts_coeffs(state, tgo)
                gs.last_guidance_update_time = t
            tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, gs.lts_previous_tgo)
            gs.lts_previous_tgo = tgo
            gs.tgo_log.append(tgo)
            gs.tgo_time_log.append(t)
            alpha = lts_guidance.linear_tangent_steering(
                t, tgo, state, gs.guidance_coefficients)

        elif mode == "bilinear_tangent":
            if (not sim_params.GUIDANCE_COEFFICIENTS_FIXED
                    and (gs.refresh_force or (not gs.refresh_hold and
                         (t - gs.last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE))):
                tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, gs.lts_previous_tgo)
                gs.lts_previous_tgo = tgo
                gs.guidance_coefficients = bts_guidance.compute_bilinear_coefficients(
                    state, seg_alt, tgo, terminal_gamma=seg_term_gamma)
                gs.last_guidance_update_time = t
            tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, gs.lts_previous_tgo)
            gs.lts_previous_tgo = tgo
            gs.tgo_log.append(tgo)
            gs.tgo_time_log.append(t)
            alpha = bts_guidance.bilinear_tangent_steering(
                t, tgo, state, gs.guidance_coefficients)

        elif mode == "apollo" and gs.apollo_external:
            # The caller owns t_go, the refresh and the freeze; only evaluate.
            alpha, _ = apollo_guidance_module.apollo_guidance(
                t, gs.apollo_freeze_time, state, gs.guidance_coefficients,
                a_thrust_available=F_T / m)

        elif mode == "apollo":
            tgo = _tgo_for_guidance(t, state, F_T, Isp, gs, gs.apollo_previous_tgo)
            gs.apollo_previous_tgo = tgo
            gs.tgo_log.append(tgo)
            gs.tgo_time_log.append(t)

            if tgo < freeze_thr and not gs.apollo_coefficients_frozen and not gs.refresh_hold:
                gs.apollo_coefficients_frozen = True
                gs.apollo_freeze_time         = t

            if (not gs.apollo_coefficients_frozen
                    and (gs.refresh_force or (not gs.refresh_hold and
                         (t - gs.last_guidance_update_time) >= sim_params.GUIDANCE_UPDATE_RATE))):
                gs.guidance_coefficients = _apollo_coeffs(state, tgo)
                gs.apollo_freeze_time        = t
                gs.last_guidance_update_time = t

            alpha, _ = apollo_guidance_module.apollo_guidance(
                t, gs.apollo_freeze_time, state, gs.guidance_coefficients,
                a_thrust_available=F_T / m)

        elif mode == "peg":
            _use_pso_plan = (sim_params.GUIDANCE_TGO_USE_PSO_PLAN
                              and gs.tgo_deadline is not None)
            if (not gs.peg_frozen
                    and (gs.refresh_force or (not gs.refresh_hold and
                         (t - gs.last_guidance_update_time) >= sim_params.PEG_MAJOR_LOOP_RATE))):
                if _use_pso_plan:
                    gs.peg_T = max(gs.tgo_deadline - t, 0.1)
                else:
                    dt       = t - gs.last_guidance_update_time
                    gs.peg_T = max(gs.peg_T - dt, 0.1)
                if gs.peg_T < sim_params.APOLLO_FREEZE_THRESHOLD:
                    gs.peg_frozen = True
                else:
                    if _use_pso_plan:
                        gs.peg_A, gs.peg_B = peg_guidance_mod.compute_peg_AB(
                            state[:5], gs.peg_T, Ve, F_T, r_tgt)
                    else:
                        _damp = (sim_params.PEG_CONVERGENCE_DAMPING
                                 if sim_params.PEG_CONVERGENCE_MODE == "damped" else 1.0)
                        _tol  = (sim_params.PEG_CONVERGENCE_TOL
                                 if sim_params.PEG_CONVERGENCE_MODE == "damped" else 0.0)
                        gs.peg_A, gs.peg_B, gs.peg_T = peg_guidance_mod.converge_peg(
                            state[:5], gs.peg_T, Ve, F_T, r_tgt, c.MU_EARTH,
                            max_iter=sim_params.PEG_CONVERGENCE_MAX_ITER,
                            tol=_tol, damping=_damp,
                            v_theta_T=_v_circular_rotating(r_tgt))
                    gs.peg_t_epoch = t
                gs.last_guidance_update_time = t
            t_since = t - gs.peg_t_epoch if gs.peg_t_epoch is not None else 0.0
            # C at the current state on every call — the reference's
            # "sin(pitch) at current time", see peg_guidance.peg_alpha.
            alpha   = peg_guidance_mod.peg_alpha(
                t_since, gs.peg_A, gs.peg_B, gamma,
                peg_guidance_mod.compute_gravity_term(state[:5], F_T, c.MU_EARTH))

        elif mode == "peg_new":
            if (not gs.peg_new_frozen and not gs.peg_new_external
                    and (gs.refresh_force or (not gs.refresh_hold and
                         (t - gs.last_guidance_update_time) >= sim_params.PEG_MAJOR_LOOP_RATE))):
                if (gs.peg_new_tgo is not None
                        and gs.peg_new_tgo < freeze_thr):
                    gs.peg_new_frozen = True
                else:
                    (gs.peg_new_vgo_r, gs.peg_new_vgo_theta,
                     gs.peg_new_L0,    gs.peg_new_tgo,
                     gs.peg_new_t_lambda, gs.peg_new_lambda_r
                     ) = peg_new_mod.peg_new_major_loop(
                         state[:5], r_tgt, c.MU_EARTH, Ve, F_T,
                         v_theta_T=seg_v_theta_T, v_r_T=seg_v_r_T)
                    gs.peg_new_t_epoch = t
                gs.last_guidance_update_time = t
            t_since = t - gs.peg_new_t_epoch if gs.peg_new_t_epoch is not None else 0.0
            alpha   = peg_new_mod.peg_new_alpha(
                t_since,
                gs.peg_new_vgo_r, gs.peg_new_vgo_theta,
                gs.peg_new_L0,    gs.peg_new_lambda_r,
                gs.peg_new_t_lambda, gamma)

        elif mode == "exp_shooting":
            if gs.exp_shoot_a is None:
                if gs.pso_exp_a is not None:
                    gs.exp_shoot_a, gs.exp_shoot_b = gs.pso_exp_a, gs.pso_exp_b
                else:
                    gs.exp_shoot_a, gs.exp_shoot_b = exp_shoot_mod.optimize_exp_pitch(
                        state[:5], r_tgt, c.MU_EARTH, F_T, Isp,
                        r.M_STRUCTURE_2, c.G_0)
                gs.exp_shoot_epoch = t
            alpha = exp_shoot_mod.exp_pitch_alpha(
                t - gs.exp_shoot_epoch,
                gs.exp_shoot_a, gs.exp_shoot_b, gamma)

    gs.time_log.append(t)
    gs.alpha_log.append(alpha)
    return alpha


# ===========================================================================
# Stage-2 ODE (vacuum dynamics unless STAGE2_DRAG)
# ===========================================================================

def _stage2_ode_guidance(t, y, thrust, Isp, gs):
    """
    Stage-2 ODE with guidance steering. Aerodynamically vacuum (F_L = F_D = 0)
    unless STAGE2_DRAG adds the lift and drag of the polar (ra.stage2_aero), with the flown thrust of
    THRUST_2_MODE (ra.stage2_thrust_isp); still integrated in the ROTATING frame — so the Coriolis and centrifugal
    terms belong here even though drag and lift do not. They are not aerodynamic
    forces that vanish above the atmosphere; they are frame terms that vanish
    only when the propagation becomes inertial.

    This RHS is shared by pso_coast, direct and segmented. Whether the terms are
    applied is decided entirely by ra._pseudo_forces_active(), i.e. by the
    architecture switch the driving solver sets — indirect_pmp is the one
    architecture that turns them off, and it does not use this function anyway.

    gs = None  →  ballistic (pre-ignition or pure coast).
    """
    s, r_val, v, gamma, m = y[:5]

    # Auto-cutoff when propellant is depleted (prevents F_T/m blow-up)
    F_T = thrust if m > _DRY_MASS_2 + 0.1 else 0.0
    F_T, Isp = ra.stage2_thrust_isp(F_T, Isp, r_val - c.R_EARTH)

    if gs is not None and F_T > 0:
        alpha = _compute_alpha_stage2(t, y, F_T, Isp, gs)
    else:
        alpha = 0.0

    a_grav = grav.gravitational_acceleration(r_val)
    F_L, F_D = ra.stage2_aero(r_val, v, alpha)    # (0, 0) unless STAGE2_DRAG
    d = ra.diff_eom_base(s, r_val, v, gamma, m, F_L, F_D, F_T, a_grav, alpha, Isp)

    if ra._pseudo_forces_active():
        # Latitude held at launch; rotation credited as the launch-site speed.
        delta_dvdt, delta_dgammadt, _, _, _, _ = earth_rot.planar_pseudoforce_rates(
            v, gamma, ra.LAUNCH_LATITUDE_RAD, r_val)
        d[2] += delta_dvdt
        d[3] += delta_dgammadt

    return d


# Crash event (terminal; identical to indirect_pso_solver): the ground, or a stall.
# A stall is the speed falling below STALL_SPEED. At v = 0 the flight-path angle is
# undefined (its rate divides by v), so a law that brakes the vehicle to a halt --
# apollo commanding alpha ~ 180 deg after a steep kick, 2026-12-04 -- leaves the
# speed chattering about zero and the integrator crawling at ~1e-10 s steps for
# ever, with the ground never reached. The min of two signed margins is continuous
# and changes sign only when one of them does, so a flight that does neither is
# integrated exactly as before.
STALL_SPEED = 10.0   # [m/s]


def _event_crash(t, y, *args):
    return min(y[1] - c.R_EARTH, 1e3 * (y[2] - STALL_SPEED))

_event_crash.terminal  = True
_event_crash.direction = -1


# ===========================================================================
# Guided thrust arcs: where the coefficient refresh happens (GUIDANCE_REFRESH_MODE)
# ===========================================================================

def _refresh_period(gs):
    """Refresh period [s] of a law that refreshes its coefficients inside the RHS
    (the gates in _compute_alpha_stage2), or None for one with nothing to refresh
    there: open-loop, fixed-coefficient, or refreshed by its caller already."""
    if gs is None or gs.peg_new_external or gs.apollo_external:
        return None
    mode = gs.mode_override if gs.mode_override is not None else sim_params.GUIDANCE_MODE
    if mode in ("peg", "peg_new"):
        return float(sim_params.PEG_MAJOR_LOOP_RATE)
    if mode == "apollo":
        return float(sim_params.GUIDANCE_UPDATE_RATE)
    if (mode in ("linear_tangent", "bilinear_tangent") and gs.pso_tan_theta0 is None
            and not sim_params.GUIDANCE_COEFFICIENTS_FIXED):
        return float(sim_params.GUIDANCE_UPDATE_RATE)
    return None


def _refresh_frozen(gs):
    mode = gs.mode_override if gs.mode_override is not None else sim_params.GUIDANCE_MODE
    return {"peg": gs.peg_frozen, "peg_new": gs.peg_new_frozen,
            "apollo": gs.apollo_coefficients_frozen}.get(mode, False)


def solve_guided_arc(fun, gs, t_span, y0, t_eval=None, **kwargs):
    """solve_ivp for a thrust arc steered by ``gs`` (the RHS ``fun`` closes over it).

    GUIDANCE_REFRESH_MODE = "in_rhs": exactly ``solve_ivp`` -- the law refreshes inside
    the right-hand side, on whatever point the integrator evaluates.

    GUIDANCE_REFRESH_MODE = "cycle": the arc is integrated one guidance cycle at a
    time. At each boundary the RHS is called once on the ACCEPTED state, with the
    refresh forced if a cycle has elapsed, so the law's own init, freeze and refresh
    code runs there; the cycle is then integrated with the refresh and apollo's freeze
    latch held shut. Once the law is frozen the rest of the arc is one piece. Requested
    ``t_eval`` points are read from each piece's dense output (the interpolant
    solve_ivp's own t_eval uses), a terminal event ends the arc and truncates t_eval at
    its root as solve_ivp does, and the result carries ``t``, ``y``, ``t_events``,
    ``y_events``, ``nfev`` and ``status``.
    """
    refresh_mode = getattr(sim_params, "GUIDANCE_REFRESH_MODE", "in_rhs")
    if refresh_mode not in ("in_rhs", "cycle"):
        raise ValueError(f"GUIDANCE_REFRESH_MODE must be 'in_rhs' or 'cycle', "
                         f"not {refresh_mode!r}")
    period = _refresh_period(gs) if refresh_mode == "cycle" else None
    if period is None:
        return solve_ivp(fun, t_span, y0, t_eval=t_eval, **kwargs)

    from scipy.optimize import OptimizeResult
    kwargs.pop("dense_output", None)
    events = kwargs.get("events")
    n_ev = (0 if events is None
            else len(events) if isinstance(events, (list, tuple)) else 1)
    te = None if t_eval is None else np.asarray(t_eval, dtype=float)
    t_end = float(t_span[1])
    t, y = float(t_span[0]), np.asarray(y0, dtype=float).copy()
    ts, ys = [], []
    tev, yev = [[] for _ in range(n_ev)], [[] for _ in range(n_ev)]
    nfev, status, message, first = 0, 0, "integrated one guidance cycle at a time", True
    while t < t_end:
        # The guidance cycle, on the accepted state. The tolerance absorbs the
        # rounding of (last + period) - last.
        gs.refresh_force = (gs.guidance_phase_active
                            and (t - gs.last_guidance_update_time) >= period - 1e-9)
        try:
            fun(t, y)
        finally:
            gs.refresh_force = False
        t_next = (t_end if _refresh_frozen(gs)
                  else min(gs.last_guidance_update_time + period, t_end))
        if t_next <= t:
            t_next = min(t + period, t_end)
        gs.refresh_hold = True
        try:
            sol = solve_ivp(fun, (t, t_next), y, dense_output=te is not None, **kwargs)
        finally:
            gs.refresh_hold = False
        nfev += sol.nfev
        t_hi = float(sol.t[-1])
        if te is None:
            ts.append(sol.t if first else sol.t[1:])
            ys.append(sol.y if first else sol.y[:, 1:])
        else:
            m = ((te >= t) if first else (te > t)) & (te <= t_hi)
            ts.append(te[m])
            ys.append(sol.sol(te[m]) if m.any() else np.empty((len(y), 0)))
        for i in range(n_ev):
            tev[i].extend(np.atleast_1d(sol.t_events[i]).tolist())
            yev[i].extend(list(sol.y_events[i]))
        first = False
        t, y = t_hi, sol.y[:, -1].copy()
        if sol.status != 0:                  # terminal event (1) or failure (-1)
            status, message = sol.status, sol.message
            break
    return OptimizeResult(
        t=np.concatenate(ts), y=np.concatenate(ys, axis=1), sol=None,
        t_events=([np.asarray(a, dtype=float) for a in tev] if n_ev else None),
        y_events=([np.asarray(a, dtype=float).reshape(-1, len(y)) for a in yev]
                  if n_ev else None),
        nfev=nfev, njev=0, nlu=0, status=status, message=message, success=status >= 0)


# ===========================================================================
# Full Stage-1 → Stage-2 trajectory runner (PSO inner loop)
# ===========================================================================

def _gt_hold_pitch(state_at_ign, gt_kick2):
    """The Stage-2 hold pitch gamma_ign + delta2 [rad] of a gravity turn, or None.

    Refuses a gravity-turn flight under GT_STAGE2_PITCH_HOLD that was handed no delta2
    (a decision vector without it would silently fly the plain law), and a delta2 under
    any other setting."""
    is_gt = sim_params.GUIDANCE_MODE == "gravity_turn"
    if gt_kick2 is None:
        if is_gt and gt_stage2_hold():
            raise ValueError("GT_STAGE2_PITCH_HOLD: the gravity turn's Stage-2 kick "
                             "delta2 is missing from the decision vector")
        return None
    if not (is_gt and gt_stage2_hold()):
        raise ValueError("a Stage-2 kick delta2 is flown only by the gravity turn under "
                         "GT_STAGE2_PITCH_HOLD = True")
    return float(state_at_ign[3]) + float(gt_kick2)


def run_pso_coast_trajectory(delta_tc, delta_tr_pct, coast_start_pct, gamma_p,
                              cpr_theta_dot=None, exp_a=None, exp_b=None,
                              tan_theta0=None, tan_thetaf=None, tan_eta=None,
                              gt_kick2=None, verbose=False):
    """
    Simulate a thrust–coast–thrust Stage-2 trajectory for one PSO particle.

    Parameters
    ----------
    delta_tc        : float  Coast duration [s]
    delta_tr_pct    : float  Stage-2 burn as % of T_MAX_2 [%]
    coast_start_pct : float  Coast start as % of Stage-2 burn time [%]
    gamma_p         : float  Pitch maneuver angle [rad]  (kick_angle = gamma_p - pi/2)
    verbose         : bool

    Returns
    -------
    result : dict with keys
        crashed, state_final, t_f, t_cf,
        t_stage2_start, t_ignition, t_arc2_start, t_arc3_end,
        t_stage1, y_stage1
    """
    ra.set_pseudo_forces_for_run(True)   # carried for the whole ascent
    kick_angle = gamma_p - np.pi / 2.0

    # ---- Stage 1 ----
    t2_start, state2_init, _, t_stage1, y_stage1, crashed = ra.run_stage1(kick_angle)
    if crashed:
        return {
            'crashed': True, 'state_final': None,
            't_f': 0.0, 't_cf': 0.0,
            't_stage2_start': 0.0, 't_ignition': 0.0,
            't_arc2_start': 0.0, 't_arc3_end': 0.0,
            't_stage1': t_stage1, 'y_stage1': y_stage1,
        }

    # Strip to 5-element physical state (handles INCLUDE_PSEUDO_FORCES)
    state2_init = _strip_to_pmp_state(
        state2_init, np.deg2rad(sim_params.LAUNCH_LATITUDE))
    # run_stage1 hands Stage 2 a state that still carries the fairing;
    # shed it here if the jettison criterion is already met.
    state2_init = ra.shed_fairing_if_due(t2_start, state2_init)

    if verbose:
        h2 = state2_init[1] - c.R_EARTH
        print(f"  Stage 1 end: t={t2_start:.1f}s, h={h2/1e3:.1f}km, "
              f"v={state2_init[2]:.0f}m/s, gam={np.rad2deg(state2_init[3]):.2f}deg")

    # ---- Timing ----
    T_burn_total  = (delta_tr_pct   / 100.0) * _T_MAX_2
    t_coast_start = (coast_start_pct / 100.0) * T_burn_total
    t_arc3_burn   = T_burn_total - t_coast_start
    t_ignition    = t2_start + _T_IGNITION_DELAY

    # ---- Pre-ignition ballistic coast (stage sep → ignition) ----
    sol_pre = solve_ivp(
        lambda t, y: _stage2_ode_guidance(t, y, 0.0, r.ISP_2, None),
        t_span=(t2_start, t_ignition),
        y0=state2_init[:5],
        rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
        events=_event_crash,
    )
    if len(sol_pre.t_events[0]) > 0:
        return {'crashed': True, 'state_final': None,
                't_f': 0.0, 't_cf': 0.0,
                't_stage2_start': t2_start, 't_ignition': t_ignition,
                't_arc2_start': 0.0, 't_arc3_end': 0.0,
                't_stage1': t_stage1, 'y_stage1': y_stage1}
    state_at_ign = sol_pre.y[:5, -1].copy()
    # Second chance, for a trajectory that staged below the criterion:
    # the pre-ignition coast climbs fast, so the crossing lands here.
    state_at_ign = ra.shed_fairing_if_due(t_ignition, state_at_ign)

    # Fresh GuidanceState: persists across Arc 1 → coast → Arc 3
    gs = GuidanceState()
    gs.tgo_deadline = t_ignition + T_burn_total
    gs.pso_cpr_theta_dot = cpr_theta_dot   # cpr: PSO-optimised pitch rate
    gs.pso_exp_a = exp_a                    # exp_shooting: PSO-optimised coeffs
    gs.pso_exp_b = exp_b
    # linear/bilinear tangent: open-loop constants over first ignition ->
    # planned final cutoff (coast included when the arcs below include one).
    gs.pso_tan_theta0, gs.pso_tan_thetaf, gs.pso_tan_eta = tan_theta0, tan_thetaf, tan_eta
    gs.tan_t0 = t_ignition
    gs.tan_tf = t_ignition + T_burn_total + (delta_tc if delta_tc > 0.01 else 0.0)
    gs.gt_hold_theta = _gt_hold_pitch(state_at_ign, gt_kick2)

    # ---- Arc 1: Thrust (t_ignition → t_ignition + t_coast_start) ----
    #
    # KNOWN SOURCE OF ERROR, documented rather than fixed (decision 2026-09-10).
    # Every closed-loop law steers this arc, and all of them aim at the FINAL
    # orbit (r_T, v_circ, gamma = 0) at their own t_go from ignition -- a
    # direct-insertion plan -- while the swarm then inserts a coast of
    # 100-540 s and a second burn that the law never planned for. The arc-1
    # command is therefore made for a trajectory that is not flown: peg_new
    # opens at pitch 0 deg (alpha -34 deg) to bend a 34 deg state into a
    # single-burn insertion, and after the coast Arc 3 re-targets from
    # scratch. Nothing in the law knows the coast exists; only exp_shooting's
    # documentation says so, but it holds for peg, peg_new and apollo alike.
    # Under this architecture a passive gravity turn can therefore beat a
    # closed-loop law on propellant (stale batch: peg_new 18.79 t vs gt
    # 20.29 t). Arc 1 gets an intermediate target of its own (a PMP waypoint,
    # see SegmentTarget) only under COAST_METHOD="reference_track" and the
    # segmented SEGMENTED_LAW_TERMINATED_ARCS, both of which let peg_new end the
    # burn there; a plain segmented schedule aims its final law at the orbit too.
    t_arc1_end = t_ignition + t_coast_start
    if t_coast_start > 0.01:
        sol_arc1 = ra.solve_shedding_fairing(
            partial(solve_guided_arc, lambda t, y: _stage2_ode_guidance(t, y, r.F_THRUST_2, r.ISP_2, gs), gs),
            t_span=(t_ignition, t_arc1_end),
            y0=state_at_ign,
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        if len(sol_arc1.t_events[0]) > 0:
            return {'crashed': True, 'state_final': None,
                    't_f': 0.0, 't_cf': 0.0,
                    't_stage2_start': t2_start, 't_ignition': t_ignition,
                    't_arc2_start': 0.0, 't_arc3_end': 0.0,
                    't_stage1': t_stage1, 'y_stage1': y_stage1}
        state_arc2   = sol_arc1.y[:5, -1].copy()
        t_arc2_start = float(sol_arc1.t[-1])
    else:
        state_arc2   = state_at_ign.copy()
        t_arc2_start = t_ignition

    # Planned values avoid ODE endpoint overshoot (same approach as indirect_pso_solver)
    t_f_result  = T_burn_total + delta_tc
    t_cf_result = delta_tc

    # ---- Arc 2: Coast (t_arc2_start → t_arc2_start + delta_tc) ----
    t_arc2_end = t_arc2_start + delta_tc
    if delta_tc > 0.01:
        sol_arc2 = ra.solve_shedding_fairing(
            partial(solve_ivp, lambda t, y: _stage2_ode_guidance(t, y, 0.0, r.ISP_2, None)),
            t_span=(t_arc2_start, t_arc2_end),
            y0=state_arc2,
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        if len(sol_arc2.t_events[0]) > 0:
            return {'crashed': True, 'state_final': None,
                    't_f': 0.0, 't_cf': 0.0,
                    't_stage2_start': t2_start, 't_ignition': t_ignition,
                    't_arc2_start': t_arc2_start, 't_arc3_end': 0.0,
                    't_stage1': t_stage1, 'y_stage1': y_stage1}
        state_arc3   = sol_arc2.y[:5, -1].copy()
        t_arc3_start = float(sol_arc2.t[-1])
    else:
        state_arc3   = state_arc2.copy()
        t_arc3_start = t_arc2_start

    # ---- Arc 3: Thrust (t_arc3_start → t_arc3_start + t_arc3_burn) ----
    # After a real coast, re-baseline guidance so its time-epoch references start
    # at Arc-3 ignition (the coast is dead time). Skipped when delta_tc ≈ 0, where
    # Arc 1 and Arc 3 are contiguous and the burn is effectively continuous.
    if delta_tc > 0.01:
        gs.restart_for_new_burn()
    t_arc3_end = t_arc3_start + t_arc3_burn
    if delta_tc > 0.01:
        gs.tgo_deadline = t_arc3_end
    if t_arc3_burn > 0.01:
        sol_arc3 = ra.solve_shedding_fairing(
            partial(solve_guided_arc, lambda t, y: _stage2_ode_guidance(t, y, r.F_THRUST_2, r.ISP_2, gs), gs),
            t_span=(t_arc3_start, t_arc3_end),
            y0=state_arc3,
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        if len(sol_arc3.t_events[0]) > 0:
            return {'crashed': True, 'state_final': None,
                    't_f': 0.0, 't_cf': 0.0,
                    't_stage2_start': t2_start, 't_ignition': t_ignition,
                    't_arc2_start': t_arc2_start, 't_arc3_end': 0.0,
                    't_stage1': t_stage1, 'y_stage1': y_stage1}
        state_final = sol_arc3.y[:5, -1].copy()
    else:
        state_final = state_arc3.copy()

    if verbose:
        h_f = state_final[1] - c.R_EARTH
        print(f"  Stage 2 end: t={t_ignition + t_f_result:.1f}s, h={h_f/1e3:.1f}km, "
              f"v={state_final[2]:.0f}m/s, gam={np.rad2deg(state_final[3]):.2f}deg")

    return {
        'crashed':       False,
        'state_final':   state_final,
        't_f':           t_f_result,
        't_cf':          t_cf_result,
        't_stage2_start': t2_start,
        't_ignition':    t_ignition,
        't_arc2_start':  t_arc2_start,
        't_arc3_end':    t_arc3_end,
        't_stage1':      t_stage1,
        'y_stage1':      y_stage1,
    }


# ===========================================================================
# Objective function (no transversality term)
# ===========================================================================

def _coast_objective_terms(result):
    """
    4-term non-dimensional objective.  Same normalisation as indirect_pso_solver
    _objective_terms, minus the transversality term.
    """
    state = result['state_final']
    r_val, v_f, g_f = state[1], state[2], state[3]

    r_target   = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    # Rotating-frame circular target (ground-relative). The same helper feeds the
    # guidance velocity/t_go targets, keeping objective and guidance in lock-step.
    v_circular = _v_circular_rotating(r_target)
    gamma_ref  = np.deg2rad(sim_params.PSO_COAST_GAMMA_REF_DEG)

    J_nd  = (result['t_f'] - result['t_cf']) / _T_MAX_2
    dh_nd = (r_val - r_target) / sim_params.TARGET_ORBITAL_ALTITUDE
    dv_nd = (v_f - v_circular) / v_circular
    dg_nd = g_f / gamma_ref

    return {
        'J'  : sim_params.PSO_COAST_W_J        * J_nd,
        'alt': _penalty(sim_params.PSO_COAST_W_ALTITUDE, dh_nd),
        'vel': _penalty(sim_params.PSO_COAST_W_VELOCITY, dv_nd),
        'fpa': _penalty(sim_params.PSO_COAST_W_FPA, dg_nd),
    }


def compute_coast_objective(result):
    """Augmented objective value J' for PSO minimisation."""
    if result['crashed'] or result['state_final'] is None:
        return CRASH_PENALTY
    state = result['state_final']
    C = 0.0
    if (state[1] - c.R_EARTH) < 0 or state[2] < 0:
        C = CRASH_PENALTY
    return float(sum(_coast_objective_terms(result).values()) + C)


def coast_metrics(result):
    """The swarm point's flight for hybrid_search: burn fraction, orbit miss in m, m/s
    and deg, propellant left [kg]; None for a crashed or unphysical flight."""
    if result is None or result['crashed'] or result['state_final'] is None:
        return None
    state = result['state_final']
    if (state[1] - c.R_EARTH) < 0 or state[2] < 0:
        return None
    r_target = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    return {'J_nd': float((result['t_f'] - result['t_cf']) / _T_MAX_2),
            'dh': float(state[1] - r_target),
            'dv': float(state[2] - _v_circular_rotating(r_target)),
            'dg': float(np.rad2deg(state[3])),
            'prop': float(state[4] - _DRY_MASS_2)}


def _fly_coast_x(x):
    """run_pso_coast_trajectory for a decision vector."""
    dtc, dtr, cs, gp, extras = _unpack_coast_x(x)
    return run_pso_coast_trajectory(
        dtc, dtr, cs, gp,
        cpr_theta_dot=extras.get("cpr_theta_dot"),
        exp_a=extras.get("exp_a"), exp_b=extras.get("exp_b"),
        tan_theta0=extras.get("tan_theta0"),
        tan_thetaf=extras.get("tan_thetaf"),
        tan_eta=extras.get("tan_eta"),
        gt_kick2=extras.get("gt_kick2"))


def coast_flight_metrics(x):
    """coast_metrics of a decision vector; None when the flight raises."""
    try:
        return coast_metrics(_fly_coast_x(x))
    except Exception:
        return None


def breakdown_coast_objective(result):
    """Decompose J' into individual (weighted, non-dimensional) terms."""
    if result['crashed'] or result['state_final'] is None:
        return {'J': 1e20, 'alt': 1e20, 'vel': 1e20, 'fpa': 1e20}
    return _coast_objective_terms(result)


# ===========================================================================
# Decision-vector helpers (mode-dependent length)
# ===========================================================================
# Base decision vector (all modes): [delta_tc, delta_tr_pct, coast_start_pct,
# gamma_p]. cpr appends [theta_dot]; exp_shooting appends [a, b].

def gt_stage2_hold():
    """True when a gravity-turn second stage opens with the pitch-and-hold kick
    (GT_STAGE2_PITCH_HOLD): its delta2 is then in the decision vector. Only beside the
    first stage's (GRAVITY_TURN_KICK = "pitch_hold")."""
    mode = getattr(sim_params, "GRAVITY_TURN_KICK", "instantaneous")
    if mode not in ("instantaneous", "pitch_hold"):
        raise ValueError(f"GRAVITY_TURN_KICK must be 'instantaneous' or 'pitch_hold', got {mode!r}")
    on = getattr(sim_params, "GT_STAGE2_PITCH_HOLD", False)
    if not isinstance(on, (bool, np.bool_)):
        raise ValueError(f"GT_STAGE2_PITCH_HOLD must be True or False, got {on!r}")
    if on and mode != "pitch_hold":
        raise ValueError("GT_STAGE2_PITCH_HOLD needs GRAVITY_TURN_KICK='pitch_hold': the "
                         "second pitch-over is flown only after the first stage's")
    return bool(on)


def _coast_bounds():
    """(lb, ub) for the current guidance mode's pso_coast decision vector."""
    lb = list(sim_params.PSO_COAST_LB)
    ub = list(sim_params.PSO_COAST_UB)
    mode = sim_params.GUIDANCE_MODE
    if mode == "gravity_turn" and gt_stage2_hold():
        lb.append(np.deg2rad(sim_params.GT_STAGE2_KICK_BOUNDS_DEG[0]))
        ub.append(np.deg2rad(sim_params.GT_STAGE2_KICK_BOUNDS_DEG[1]))
    elif mode == "cpr":
        lb.append(np.deg2rad(sim_params.PSO_COAST_CPR_THETA_DOT_LB_DEG))
        ub.append(np.deg2rad(sim_params.PSO_COAST_CPR_THETA_DOT_UB_DEG))
    elif mode == "exp_shooting":
        lb += [sim_params.PSO_COAST_EXP_A_LB, sim_params.PSO_COAST_EXP_B_LB]
        ub += [sim_params.PSO_COAST_EXP_A_UB, sim_params.PSO_COAST_EXP_B_UB]
    elif mode in ("linear_tangent", "bilinear_tangent"):
        lb += [np.deg2rad(sim_params.PSO_COAST_TAN_THETA0_LB_DEG),
               np.deg2rad(sim_params.PSO_COAST_TAN_THETAF_LB_DEG)]
        ub += [np.deg2rad(sim_params.PSO_COAST_TAN_THETA0_UB_DEG),
               np.deg2rad(sim_params.PSO_COAST_TAN_THETAF_UB_DEG)]
        if mode == "bilinear_tangent":
            lb.append(sim_params.PSO_COAST_BTS_MID_LB)
            ub.append(sim_params.PSO_COAST_BTS_MID_UB)
    return lb, ub


def _unpack_coast_x(x):
    """Split a decision vector into the 4 base vars + a dict of mode extras."""
    delta_tc, delta_tr_pct, coast_start_pct, gamma_p = x[:4]
    extras = {}
    mode = sim_params.GUIDANCE_MODE
    if mode == "gravity_turn" and gt_stage2_hold() and len(x) >= 5:
        extras["gt_kick2"] = float(x[4])
    elif mode == "cpr" and len(x) >= 5:
        extras["cpr_theta_dot"] = float(x[4])
    elif mode == "exp_shooting" and len(x) >= 6:
        extras["exp_a"] = float(x[4])
        extras["exp_b"] = float(x[5])
    elif mode in ("linear_tangent", "bilinear_tangent") and len(x) >= 6:
        extras["tan_theta0"] = float(x[4])
        extras["tan_thetaf"] = float(x[5])
        if mode == "bilinear_tangent" and len(x) >= 7:
            extras["tan_eta"] = float(x[6])
    return delta_tc, delta_tr_pct, coast_start_pct, gamma_p, extras


# ===========================================================================
# PyGMO-compatible problem class
# ===========================================================================

class CoastPSOProblem:
    """
    UDP for PyGMO's PSO algorithm.
    Decision vector: [delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
    (+ [theta_dot] for cpr, + [a, b] for exp_shooting).
    """

    def fitness(self, x):
        # A raised exception (e.g. a Stage-1 brentq event-bracketing failure for
        # an unlucky particle) must penalise only THAT particle, not abort the
        # whole swarm — so any failure maps to CRASH_PENALTY.
        result = None
        try:
            result = _fly_coast_x(x)
            f = compute_coast_objective(result)
        except Exception:
            result, f = None, CRASH_PENALTY
        # Outside the try: a stall hand-off must not become a crash penalty.
        hybrid.record(x, f, coast_metrics, result)
        return [f]

    def get_bounds(self):
        return tuple(_coast_bounds())

    def get_nobj(self):
        return 1


# ===========================================================================
# Local refinement of the swarm's point (COAST_REFINE)
# ===========================================================================

_OPEN_LOOP_MODES = ("gravity_turn", "linear_tangent", "bilinear_tangent", "cpr",
                    "exp_shooting")


def _refine_local(x0, f0, lb, ub, verbose=True):
    """Nelder-Mead on the swarm's objective from its best point, inside the box. The
    variables are scaled to [0, 1] (they span seconds, percent and radians) and the
    swarm point is kept unless the refined one beats it."""
    from scipy.optimize import minimize
    global LAST_COAST_REFINE
    lo, span = np.asarray(lb, dtype=float), np.asarray(ub, dtype=float) - np.asarray(lb, dtype=float)
    prob, n_eval = CoastPSOProblem(), [0]

    def f(z):
        n_eval[0] += 1
        return prob.fitness(np.clip(lo + span * z, lo, lo + span))[0]

    t0, z0 = time.time(), (np.asarray(x0, dtype=float) - lo) / span
    n = len(z0)
    # A small simplex: the swarm point sits in a narrow valley, and the default one
    # (5 % of each coordinate) starts far outside it.
    simplex = np.vstack([z0] + [z0 + (1e-3 if z0[i] < 0.5 else -1e-3) * np.eye(n)[i]
                                for i in range(n)])
    res = minimize(f, z0, method="Nelder-Mead", bounds=[(0.0, 1.0)] * n,
                   options={"maxfev": int(sim_params.COAST_REFINE_MAX_EVALS),
                            "initial_simplex": simplex, "adaptive": True,
                            "xatol": 1e-10, "fatol": 1e-10})
    x = np.clip(lo + span * res.x, lo, lo + span)
    kept = bool(res.fun < f0)
    LAST_COAST_REFINE = {'J_swarm': float(f0), 'J_refined': float(res.fun),
                         'x_swarm': [float(v) for v in x0], 'n_evaluations': n_eval[0],
                         'kept': kept}
    if verbose:
        print(f"\n[coast refine] Nelder-Mead, {n_eval[0]} ascents, {time.time() - t0:.1f}s: "
              f"J' {f0:.6f} -> {res.fun:.6f} "
              f"({'refined point kept' if kept else 'swarm point kept'})")
    return ([float(v) for v in x], float(res.fun)) if kept else (list(x0), float(f0))


# ===========================================================================
# PSO runner
# ===========================================================================

def run_pso_coast_optimization(verbose=True):
    """
    Run the PSO coast optimisation (Sect. 4.2.2 of the paper, adapted for
    guidance-based modes without costates).

    Returns
    -------
    optimal_params : list  [delta_tc, delta_tr_pct, coast_start_pct, gamma_p]
    J_optimal      : float  Best augmented objective value
    """
    global LAST_PSO_COAST_HISTORY, LAST_COAST_REFINE
    LAST_COAST_REFINE = None
    hybrid.LAST = None
    from Simulation.stage1_law import require_gravity_turn
    require_gravity_turn("pso_coast")

    n_particles = sim_params.PSO_COAST_N_PARTICLES
    n_gen       = sim_params.PSO_COAST_MAX_GENERATIONS
    lb, ub      = _coast_bounds()
    _extra_desc = {"cpr": " + θ_dot",
                   "exp_shooting": " + a, b"}.get(sim_params.GUIDANCE_MODE, "")
    if sim_params.GUIDANCE_MODE == "gravity_turn" and gt_stage2_hold():
        _extra_desc = " + δ2 (Stage-2 pitch-and-hold)"

    if verbose:
        print("\n" + "=" * 60)
        print(f"PSO COAST OPTIMISATION — {sim_params.GUIDANCE_MODE.upper()}")
        print("=" * 60)
        print(f"  Optimising {len(lb)} variables: "
              f"Δt_c, Δt_r%, coast_start%, γ_p{_extra_desc}")
        print(f"  Particles : {n_particles}")
        print(f"  Max gen.  : {n_gen}")
        print(f"  Bounds    : {list(zip(lb, ub))}")
        print("=" * 60 + "\n")

    t_start = time.time()

    try:
        import pygmo as pg

        prob = pg.problem(CoastPSOProblem())
        algo = pg.algorithm(pg.pso(
            gen     = n_gen,
            omega   = sim_params.PSO_COAST_OMEGA,
            eta1    = sim_params.PSO_COAST_C1,
            eta2    = sim_params.PSO_COAST_C2,
            max_vel = sim_params.PSO_COAST_VMAX,
            variant = sim_params.PSO_COAST_VARIANT,
            neighb_type  = sim_params.PSO_COAST_NEIGHB_TYPE,
            neighb_param = sim_params.PSO_COAST_NEIGHB_PARAM,
            seed    = sim_params.PSO_COAST_SEED,
        ))
        if verbose:
            algo.set_verbosity(25)

        mon = hybrid.take_replay(n_particles)
        replayed = mon is not None
        if replayed:                        # --repolish: the archived swarm, not flown
            log = []
            if verbose:
                print(f"[PSO coast] swarm replayed from {hybrid.REPLAYED_FROM}")
        else:
            mon = hybrid.start(n_particles)
            try:
                pop = pg.population(prob, size=n_particles, seed=sim_params.PSO_COAST_SEED)
                if penalty_schedule.scheduled():
                    def make_algo(gen, max_vel, stage):
                        return pg.algorithm(pg.pso(
                            gen=gen, omega=sim_params.PSO_COAST_OMEGA, eta1=sim_params.PSO_COAST_C1,
                            eta2=sim_params.PSO_COAST_C2, max_vel=max_vel,
                            variant=sim_params.PSO_COAST_VARIANT,
                            neighb_type=sim_params.PSO_COAST_NEIGHB_TYPE,
                            neighb_param=sim_params.PSO_COAST_NEIGHB_PARAM,
                            seed=sim_params.PSO_COAST_SEED + stage))
                    pop, LAST_PSO_COAST_HISTORY = penalty_schedule.evolve(
                        pg, prob, pop, n_gen, make_algo, sim_params.PSO_COAST_VMAX, verbose)
                    log = None
                else:
                    pop = algo.evolve(pop)          # every generation: no early stop
                    uda = algo.extract(pg.pso)
                    log = uda.get_log() if uda is not None else []
            finally:
                hybrid.stop()

        if replayed:
            best_x, best_f = list(mon.best_x), float(mon.best_f)
        else:
            best_x = list(pop.champion_x)
            best_f = float(pop.champion_f[0])

        if replayed:
            LAST_PSO_COAST_HISTORY = mon.history()
        elif log is None:
            pass
        elif log:
            gens  = [row[0] for row in log]
            gbest = [row[2] for row in log]
            if gens[-1] != n_gen:
                gens.append(n_gen)
                gbest.append(best_f)
            LAST_PSO_COAST_HISTORY = {
                'gen': np.array(gens), 'gbest': np.array(gbest)}
        else:
            LAST_PSO_COAST_HISTORY = None

        if verbose:
            print(f"\n[PSO coast] Finished in {time.time() - t_start:.1f}s")
            print(f"  Best J' = {best_f:.4f}")
            _print_coast_solution(best_x, best_f)

        x_swarm = list(best_x)
        best_x = hybrid.finish(x_swarm, coast_flight_metrics(x_swarm), lb, ub, mon,
                               coast_flight_metrics, verbose=verbose)
        if best_x != x_swarm:
            best_f = float(CoastPSOProblem().fitness(best_x)[0])
        if hybrid.polish_method() != "none":
            if verbose and getattr(sim_params, "COAST_REFINE", False):
                print("[coast refine] skipped: SWARM_LOCAL_POLISH replaces the Nelder-Mead")
        elif (getattr(sim_params, "COAST_REFINE", False)
                and sim_params.GUIDANCE_MODE in _OPEN_LOOP_MODES):
            best_x, best_f = _refine_local(best_x, best_f, lb, ub, verbose)

        return best_x, best_f

    except ImportError:
        raise ImportError(
            "pygmo is required for PSO coast optimisation. "
            "Install it with: conda install -c conda-forge pygmo"
        )


# ===========================================================================
# Full trajectory re-run for plotting
# ===========================================================================

def run_pso_coast_full(optimal_params, verbose=True):
    """
    Re-run the optimal PSO coast trajectory with dense output for plotting.

    Sets ``rocket_ascent.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL`` to the Arc-3
    end time and ``rocket_ascent.PSO_COAST_ARC2_START_TIME`` to the coast start
    so that event-marker code in plot_state_utils picks them up.

    Returns
    -------
    time_full            : ndarray  Combined time array [s]
    data_full            : ndarray  State data (5 or 6 × N; row 5 = latitude
                                     when Earth rotation is enabled)
    thrust_full          : ndarray  Thrust [N] at each time step
    alpha_full           : ndarray  Angle of attack [rad] at each time step
    t_ignition           : float    Stage-2 engine ignition time [s]
    result               : dict     Same keys as run_pso_coast_trajectory
    coriolis_mag_data    : ndarray  Coriolis accel magnitude [m/s²] (Stage-1
                                     real + Stage-2 zeros)
    centrifugal_mag_data : ndarray  Centrifugal accel magnitude [m/s²]

    Also writes ra.theta_*_history, ra.tgo_*_history, ra.cross_heading_*_history
    so the shared plot block in main.py renders guidance/Earth-rotation plots.
    """
    ra.set_pseudo_forces_for_run(True)   # carried for the whole ascent
    (delta_tc, delta_tr_pct, coast_start_pct, gamma_p,
     _extras) = _unpack_coast_x(optimal_params)
    kick_angle = gamma_p - np.pi / 2.0

    # ---- Stage 1 ----
    t2_start, state2_init, _, t_stage1, y_stage1, crashed = ra.run_stage1(kick_angle)
    if crashed:
        raise RuntimeError("Stage 1 crashed during PSO coast full-trajectory run.")

    t_ignition  = t2_start + _T_IGNITION_DELAY
    state2_init = _strip_to_pmp_state(
        state2_init, np.deg2rad(sim_params.LAUNCH_LATITUDE))
    # run_stage1 hands Stage 2 a state that still carries the fairing;
    # shed it here if the jettison criterion is already met.
    state2_init = ra.shed_fairing_if_due(t2_start, state2_init)

    T_burn_total  = (delta_tr_pct   / 100.0) * _T_MAX_2
    t_coast_start = (coast_start_pct / 100.0) * T_burn_total
    t_arc3_burn   = T_burn_total - t_coast_start

    _dt = 0.5

    def _make_teval(t0, t1):
        pts = np.arange(t0, t1, _dt)
        if len(pts) == 0 or pts[-1] < t1:
            pts = np.append(pts, t1)
        return pts

    # ---- Pre-ignition coast (dense) ----
    sol_pre = solve_ivp(
        lambda t, y: _stage2_ode_guidance(t, y, 0.0, r.ISP_2, None),
        t_span=(t2_start, t_ignition),
        y0=state2_init[:5],
        t_eval=_make_teval(t2_start, t_ignition),
        rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
        events=_event_crash,
    )
    state_at_ign = sol_pre.y[:5, -1].copy()
    # Second chance, for a trajectory that staged below the criterion:
    # the pre-ignition coast climbs fast, so the crossing lands here.
    state_at_ign = ra.shed_fairing_if_due(t_ignition, state_at_ign)

    # Single GuidanceState persists through Arc 1 → coast → Arc 3
    gs_full = GuidanceState()
    gs_full.tgo_deadline = t_ignition + T_burn_total
    gs_full.pso_cpr_theta_dot = _extras.get("cpr_theta_dot")
    gs_full.pso_exp_a = _extras.get("exp_a")
    gs_full.pso_exp_b = _extras.get("exp_b")
    # Same planned span as run_pso_coast_trajectory, so the replay flies the
    # law the swarm scored.
    gs_full.pso_tan_theta0 = _extras.get("tan_theta0")
    gs_full.pso_tan_thetaf = _extras.get("tan_thetaf")
    gs_full.pso_tan_eta    = _extras.get("tan_eta")
    gs_full.tan_t0 = t_ignition
    gs_full.tan_tf = t_ignition + T_burn_total + (delta_tc if delta_tc > 0.01 else 0.0)
    gs_full.gt_hold_theta = _gt_hold_pitch(state_at_ign, _extras.get("gt_kick2"))

    # ---- Arc 1 (thrust, dense) ----
    t_arc1_end = t_ignition + t_coast_start
    if t_coast_start > 0.01:
        sol1 = ra.solve_shedding_fairing(
            partial(solve_guided_arc, lambda t, y: _stage2_ode_guidance(t, y, r.F_THRUST_2, r.ISP_2, gs_full), gs_full),
            t_span=(t_ignition, t_arc1_end),
            y0=state_at_ign,
            t_eval=_make_teval(t_ignition, t_arc1_end),
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        state_arc2   = sol1.y[:5, -1].copy()
        t_arc2_start = float(sol1.t[-1])
    else:
        sol1         = None
        state_arc2   = state_at_ign.copy()
        t_arc2_start = t_ignition

    # ---- Arc 2 (coast, dense) ----
    t_arc2_end = t_arc2_start + delta_tc
    if delta_tc > 0.01:
        sol2 = ra.solve_shedding_fairing(
            partial(solve_ivp, lambda t, y: _stage2_ode_guidance(t, y, 0.0, r.ISP_2, None)),
            t_span=(t_arc2_start, t_arc2_end),
            y0=state_arc2,
            t_eval=_make_teval(t_arc2_start, t_arc2_end),
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        state_arc3   = sol2.y[:5, -1].copy()
        t_arc3_start = float(sol2.t[-1])
    else:
        sol2         = None
        state_arc3   = state_arc2.copy()
        t_arc3_start = t_arc2_start

    # ---- Arc 3 (thrust, dense) ----
    # Mirror run_pso_coast_trajectory: re-baseline guidance after a real coast so
    # the plotting re-run reproduces the optimised trajectory exactly.
    if delta_tc > 0.01:
        gs_full.restart_for_new_burn()
    t_arc3_end = t_arc3_start + t_arc3_burn
    if delta_tc > 0.01:
        gs_full.tgo_deadline = t_arc3_end
    if t_arc3_burn > 0.01:
        sol3 = ra.solve_shedding_fairing(
            partial(solve_guided_arc, lambda t, y: _stage2_ode_guidance(t, y, r.F_THRUST_2, r.ISP_2, gs_full), gs_full),
            t_span=(t_arc3_start, t_arc3_end),
            y0=state_arc3,
            t_eval=_make_teval(t_arc3_start, t_arc3_end),
            rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
            events=_event_crash,
        )
        state_insertion = sol3.y[:5, -1].copy()
    else:
        sol3 = None
        state_insertion = state_arc3.copy()

    # ---- Post-insertion orbit coast (thrust off) ----
    # Propagate the achieved orbit so altitude/trajectory plots show the full
    # orbit and Final Orbital Elements are meaningful (mirrors apogee_check).
    # The trajectory velocity is rotating-frame, but orbital propagation needs
    # the INERTIAL velocity, so convert the insertion state to inertial here
    # (diagnostic only — keeps the plotted orbit near-circular for a good
    # solution). Expect a small ~v_rot step in the velocity-vs-time plot at
    # insertion; altitude stays continuous.
    post_init = state_insertion.copy()
    if sim_params.ENABLE_EARTH_ROTATION==True:
        lat_ins = np.deg2rad(sim_params.LAUNCH_LATITUDE)
        v_in, g_in = ra.get_inertial_state_components(
            state_insertion[1], state_insertion[2], state_insertion[3],
            lat_ins)
        post_init[2], post_init[3] = v_in, g_in

    # The state above is now INERTIAL, so the rotating-frame pseudo-forces must
    # not be applied to the propagation that follows. Same mechanism run() uses
    # for its final ballistic coast; reset to False by run_stage1() at the start
    # of the next trajectory, so it cannot leak between particles.
    ra.PROPAGATING_IN_INERTIAL_FRAME = True

    t_post_start = t_arc3_end
    t_post_end   = t_post_start + sim_params.DURATION_AFTER_SIMULATION
    sol_post = solve_ivp(
        lambda t, y: _stage2_ode_guidance(t, y, 0.0, r.ISP_2, None),
        t_span=(t_post_start, t_post_end),
        y0=post_init,
        t_eval=_make_teval(t_post_start, t_post_end),
        rtol=_RTOL, atol=_ATOL, max_step=_MAX_STEP,
        events=_event_crash,
    )

    # ---- Assemble Stage-2 arrays ----
    sols2_list  = [sol_pre]
    thrusts2    = [0.0]
    if sol1 is not None: sols2_list.append(sol1); thrusts2.append(r.F_THRUST_2)
    if sol2 is not None: sols2_list.append(sol2); thrusts2.append(0.0)
    if sol3 is not None: sols2_list.append(sol3); thrusts2.append(r.F_THRUST_2)
    if sol_post is not None and len(sol_post.t) > 0:
        sols2_list.append(sol_post); thrusts2.append(0.0)

    t_s2_parts, y_s2_parts, th_s2_parts = [], [], []
    for sol, F in zip(sols2_list, thrusts2):
        if sol is None or len(sol.t) == 0:
            continue
        t_s2_parts.append(sol.t)
        y_s2_parts.append(sol.y[:5, :])
        th_s2_parts.append(np.full(len(sol.t), F))

    t_stage2_full = np.concatenate(t_s2_parts)
    y_stage2_full = np.concatenate(y_s2_parts, axis=1)
    thrust_stage2 = np.concatenate(th_s2_parts)

    # Alpha: interpolate gs_full log onto the Stage-2 output grid
    from Plots.plot_state_utils import interpolate_to_time
    if gs_full.time_log:
        alpha_stage2 = interpolate_to_time(
            gs_full.time_log, gs_full.alpha_log, t_stage2_full)
    else:
        alpha_stage2 = np.zeros(len(t_stage2_full))

    # ---- Combine Stage 1 + Stage 2 ----
    y1         = y_stage1[:5, :]
    time_full  = np.concatenate([t_stage1, t_stage2_full])
    data_full  = np.concatenate([y1, y_stage2_full], axis=1)

    thrust_stage1 = ra.thrust_on_grid(t_stage1)
    alpha_stage1  = interpolate_to_time(
        ra.alpha_time_history, ra.alpha_history, t_stage1)

    thrust_full = np.concatenate([thrust_stage1, thrust_stage2])
    alpha_full  = np.concatenate([alpha_stage1,  alpha_stage2])

    n_stage1 = len(t_stage1)
    n_stage2 = len(t_stage2_full)

    # ---- Latitude row (6th state row): the launch latitude, held (Earth rotation only) ----
    data_full = ra.append_latitude_row(data_full)   # rows: s, r, v, γ, m, lat

    # ---- Assemble full-trajectory history channels for the plot suite ----
    # The shared plot block in main.py reads these from ra.*_history globals.
    theta_full = alpha_full + data_full[3]            # pitch θ = α + γ
    ra.theta_history      = list(theta_full)
    ra.theta_time_history = list(time_full)

    # t_go: guidance runs in Stage 2 only for pso_coast, so report the Stage-2
    # guidance log directly (apollo / linear_tangent / bilinear_tangent modes).
    if gs_full.tgo_time_log:
        ra.tgo_time_history = list(gs_full.tgo_time_log)
        ra.tgo_history      = list(gs_full.tgo_log)

    # Pseudo-force / cross-heading channels. Stage 2 now carries the same terms
    # as Stage 1 (they are frame terms, not aerodynamic ones), so recompute all
    # four channels on the full dense grid rather than splicing Stage-1 history
    # onto Stage-2 zeros.
    #
    # PROPAGATING_IN_INERTIAL_FRAME is True at this point (set before sol_post),
    # which would zero the whole grid — so clear it for the recomputation and
    # instead zero exactly the post-insertion tail, which genuinely is inertial.
    _n_post = len(sol_post.t) if (sol_post is not None and len(sol_post.t) > 0) else 0
    _saved_inertial_flag = ra.PROPAGATING_IN_INERTIAL_FRAME
    ra.PROPAGATING_IN_INERTIAL_FRAME = False
    try:
        chf_grid, cha_grid, coriolis_mag_data, centrifugal_mag_data = \
            ra.pseudo_force_channels_on_grid(time_full, data_full[:5])
    finally:
        ra.PROPAGATING_IN_INERTIAL_FRAME = _saved_inertial_flag
    if _n_post:
        for _ch in (chf_grid, cha_grid, coriolis_mag_data, centrifugal_mag_data):
            _ch[-_n_post:] = 0.0

    if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE:
        ra.cross_heading_counter_force_history = list(chf_grid)
        ra.cross_heading_accel_history         = list(cha_grid)

    # ---- Set event markers used by plot_state_utils ----
    ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = t_arc3_end
    ra.PSO_COAST_ARC2_START_TIME              = t_arc2_start

    if verbose:
        sf = data_full[:, -1]
        print(f"\n[PSO coast full run] t_end={time_full[-1]:.1f}s, "
              f"h={(sf[1]-c.R_EARTH)/1e3:.1f}km, "
              f"v={sf[2]:.0f}m/s, gam={np.rad2deg(sf[3]):.2f}deg")

    # ---- Build result dict from the dense run (no extra re-integration) ----
    result = {
        'crashed':        False,
        'state_final':    state_insertion,   # state at orbit insertion (Arc-3 end)
        't_f':            T_burn_total + delta_tc,
        't_cf':           delta_tc,
        't_stage2_start': t2_start,
        't_ignition':     t_ignition,
        't_arc2_start':   t_arc2_start,
        't_arc3_end':     t_arc3_end,
        't_stage1':       t_stage1,
        'y_stage1':       y_stage1,
    }

    return (time_full, data_full, thrust_full, alpha_full, t_ignition, result,
            coriolis_mag_data, centrifugal_mag_data)


# ===========================================================================
# Diagnostic helper
# ===========================================================================

def _print_coast_solution(x, J_prime):
    """Pretty-print the optimal PSO coast parameters (compact).

    The full final-state / J' breakdown is printed once by main.py's results
    block, so this helper intentionally does NOT re-run the trajectory.
    """
    delta_tc, delta_tr_pct, coast_start_pct, gamma_p, extras = _unpack_coast_x(x)
    kick_angle    = gamma_p - np.pi / 2.0
    T_burn_total  = (delta_tr_pct   / 100.0) * _T_MAX_2
    t_coast_start = (coast_start_pct / 100.0) * T_burn_total

    print("\nOptimal PSO coast parameters:")
    print(f"  Coast duration   = {delta_tc:.2f} s")
    print(f"  Burn fraction    = {delta_tr_pct:.2f} %  (T_max = {_T_MAX_2:.1f} s)")
    print(f"  Coast start      = {coast_start_pct:.2f} %  (= {t_coast_start:.1f} s into burn)")
    print(f"  Pitch angle γ_p  = {np.rad2deg(gamma_p):.4f}°  ({gamma_p:.6f} rad)")
    print(f"  Kick angle       = {np.rad2deg(kick_angle):.4f}°")
    if "gt_kick2" in extras:
        print(f"  Stage-2 kick δ2  = {np.rad2deg(extras['gt_kick2']):+.4f}°  (pitch-and-hold)")
    if "cpr_theta_dot" in extras:
        print(f"  CPR pitch rate   = {np.rad2deg(extras['cpr_theta_dot']):.4f}°/s")
    if "exp_a" in extras:
        print(f"  exp-shoot a, b   = {extras['exp_a']:.4f}, {extras['exp_b']:.6f}")
    if "tan_theta0" in extras:
        print(f"  tangent θ0, θf   = {np.rad2deg(extras['tan_theta0']):+.3f}°, "
              f"{np.rad2deg(extras['tan_thetaf']):+.3f}°  (pitch from local horizontal)")
        if "tan_eta" in extras:
            print(f"  bilinear mid-span fraction η = {extras['tan_eta']:.4f}  (0.5 = linear)")
    print(f"  J'               = {J_prime:.4f}")
