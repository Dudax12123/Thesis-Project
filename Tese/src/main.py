""" ===============================================
    MAIN SCRIPT - COASTING SINGLE BURN OPTIMIZATION
    
    This script executes the coasting single burn trajectory
    optimization to find the optimal gravity turn kick angle
    that minimizes propellant usage.
=============================================== """

import sys
from pathlib import Path
from time import perf_counter as _perf_counter

# Add current directory to path to enable imports
sys.path.insert(0, str(Path(__file__).parent))

# Many print statements throughout this codebase use Greek letters (gamma,
# alpha, Delta, ...) and the degree sign. On Windows the console defaults to
# a legacy codepage (e.g. cp1252) that cannot encode those characters, which
# crashes any print() that includes them. Force UTF-8 stdout/stderr so those
# prints work regardless of the host console's codepage.
if sys.stdout.encoding is not None and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

import numpy as np
import matplotlib.pyplot as plt
from Simulation import solver
from Simulation import rocket_ascent as ra
from Input_File import simulation_parameters as sim_params
from Auxiliary import constants as c
from Auxiliary import earth_rotation as earth_rot
from Auxiliary import rocket_specs as r_specs
import Plots.new_plot_runner as new_plot_runner


# ---------------------------------------------------------------------------
# Plot dispatch
# ---------------------------------------------------------------------------

def _emit_plots(time, data, thrust_data, time_thrust, alpha_data,
                alpha_time_data, guidance_label=None, run_id=None, **kwargs):
    """Draw whichever plot suite PLOT_SUITE asks for.

    Both suites take the same trajectory; they differ in what they do with it.
    The legacy suite draws one quantity per figure over twenty figures, which is
    what to look at when a run did something unexpected. The new suite draws the
    four-panel run card the results chapter uses.

    Only the card is available from a single run. The other fifteen chapter
    figures are comparisons between cases -- a baseline overlaid with the one
    case that differs from it -- and one run has nothing to compare against;
    those come from a results-matrix batch through
    Plots.results_figures.make_all.

    Unknown values fall back to the legacy suite rather than silently drawing
    nothing, a typo in the setting being much more likely than a deliberate
    request for no output.
    """
    mode = str(getattr(sim_params, "PLOT_SUITE", "legacy")).lower()
    if mode not in ("legacy", "new", "both", "none"):
        print("  [plots] PLOT_SUITE=%r is not a known option; using 'legacy'."
              % mode)
        mode = "legacy"

    if mode == "none":
        print("  [plots] PLOT_SUITE='none' — no figures drawn.")
        return

    # Figures for one run go under that run's own id, beside no data at all:
    # Output/ holds trajectories, Output_Plots/ holds pictures. The id is the
    # archive's, so Output/runs/<id>.npz and Output_Plots/<id>/ are visibly the
    # same run.
    run_dir = _run_plots_dir(run_id)

    if mode in ("legacy", "both"):
        new_plot_runner.run_new_plot_suite(
            time, data, thrust_data, time_thrust, alpha_data, alpha_time_data,
            output_dir=(str(run_dir) if sim_params.SAVE_PLOTS else None),
            show=False, close_after=False, **kwargs)

    if mode in ("new", "both"):
        _emit_run_card(time, data, thrust_data, time_thrust, alpha_data,
                       alpha_time_data, guidance_label, kwargs, run_dir)


def _emit_run_card(time, data, thrust_data, time_thrust, alpha_data,
                   alpha_time_data, guidance_label, kwargs, run_dir):
    """Build the results-chapter run card for the trajectory just flown.

    The card is built from an in-memory Case rather than from a saved file, so
    it costs nothing beyond the drawing. Persisting the run is not done here:
    _archive_run writes every run regardless of PLOT_SUITE and SAVE_PLOTS, and
    the card can be redrawn from that archive at any time.
    """
    from pathlib import Path

    import numpy as _np
    from Plots.plot_state_utils import interpolate_to_time
    from Plots.results_figures import _data as rf_data
    from Plots.results_figures import _style as rf_style
    from Plots.results_figures import run_card

    time = _np.asarray(time, dtype=float)
    # The suites take thrust and alpha on their own grids; the card needs them
    # on the state grid, which is what the harness stores.
    thrust = ra.thrust_on_grid(time, time_thrust, thrust_data)
    alpha = interpolate_to_time(alpha_time_data, alpha_data, time)

    label = guidance_label or sim_params.GUIDANCE_MODE
    row = {
        "guidance_mode": label,
        "include_drag": bool(sim_params.INCLUDE_DRAG),
        "target_alt_km": float(sim_params.TARGET_ORBITAL_ALTITUDE) / 1e3,
        "thrust_1_mode": str(sim_params.THRUST_1_MODE),
    }
    case = rf_data.Case.from_arrays(
        label, time, data, thrust, alpha, row=row,
        coriolis=kwargs.get("coriolis_mag_data"),
        centrifugal=kwargs.get("centrifugal_mag_data"),
        t_meco=_card_event(ra.time_main_engine_cutoff),
        t_seco=_card_event(ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL),
        t_coast_start=_card_event(ra.PSO_COAST_ARC2_START_TIME),
        t_guidance_start=_card_event(ra.time_guidance_start),
    )

    # The card is named for the panel, not for the law: the run id is already on
    # the folder, so repeating it in the filename only makes the path longer.
    rf_style.OUT_DIR = str(run_dir)
    rf_style.use_thesis_style()
    run_card.draw(case, "run_card.png",
                  title="%s  |  %s" % (label, _architecture_label()))


def _card_event(value):
    """npz and the Case loader use NaN for an event that never happened."""
    import numpy as _np
    return _np.array(float("nan") if value is None else float(value))


def _architecture_label():
    """The dispatch level in force, in the precedence order of execute()."""
    if sim_params.MULTI_GUIDANCE_ENABLED:
        return "segmented"
    if sim_params.GUIDANCE_MODE == "indirect_pmp":
        return "indirect_pmp"
    return sim_params.COAST_METHOD


# ---------------------------------------------------------------------------
# Run archiving
# ---------------------------------------------------------------------------

def _suite_channels(thrust_data, time_thrust, alpha_data, alpha_time_data,
                    coriolis_mag_data, centrifugal_mag_data, pso_history,
                    gate_on_guidance_mode=True):
    """The channel set the plot suite takes, read from the rocket_ascent globals.

    Every architecture writes the full-flight theta / t_go / cross-heading
    histories back into those globals before returning, so gathering them in one
    place lets the plot suite and the archive be handed the same set instead of
    each assembling its own and drifting.

    The t_go and Apollo-freeze gates are the plot suite's, not the archive's:
    only three laws produce a meaningful t_go, and the suite would otherwise
    draw a panel for a quantity that was never computed. Under segmented
    guidance GUIDANCE_MODE is ignored entirely, so there is nothing to gate on
    and gate_on_guidance_mode is False -- whatever the schedule recorded is
    what flew. The archive keeps whatever it finds either way, because a channel
    is cheaper to ignore than to re-fly.
    """
    _tgo_modes = {"apollo", "linear_tangent", "bilinear_tangent"}
    _tgo_wanted = (not gate_on_guidance_mode
                   or sim_params.GUIDANCE_MODE in _tgo_modes)
    _tgo_time = (np.array(ra.tgo_time_history)
                 if _tgo_wanted and len(ra.tgo_time_history) > 0 else None)
    _tgo = (np.array(ra.tgo_history)
            if _tgo_wanted and len(ra.tgo_history) > 0 else None)
    _freeze_threshold = (
        getattr(sim_params, "APOLLO_FREEZE_THRESHOLD", None)
        if (not gate_on_guidance_mode or sim_params.GUIDANCE_MODE == "apollo")
        else None)

    _theta_time = (np.array(ra.theta_time_history)
                   if len(ra.theta_time_history) > 0 else None)
    _theta = (np.array(ra.theta_history)
              if len(ra.theta_history) > 0 else None)

    _cross_force = (
        np.array(ra.cross_heading_counter_force_history)
        if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE
           and len(ra.cross_heading_counter_force_history) > 0
        else None
    )
    _cross_accel = (
        np.array(ra.cross_heading_accel_history)
        if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE
           and len(ra.cross_heading_accel_history) > 0
        else None
    )
    return dict(
        thrust_data=thrust_data,
        time_thrust=time_thrust,
        alpha_data=alpha_data,
        alpha_time_data=alpha_time_data,
        coriolis_mag_data=coriolis_mag_data,
        centrifugal_mag_data=centrifugal_mag_data,
        tgo_time_data=_tgo_time,
        tgo_data=_tgo,
        apollo_freeze_threshold=_freeze_threshold,
        theta_data=_theta,
        theta_time_data=_theta_time,
        cross_heading_counter_force_data=_cross_force,
        cross_heading_accel_data=_cross_accel,
        pso_history=pso_history,
    )


def _run_plots_dir(run_id):
    """Where this run's figures go: Output_Plots/<run_id>/.

    With ARCHIVE_RUNS off there is no id to borrow, so one is minted exactly as
    the archive would have. Figures still land in a folder named after what
    flew, instead of piling into a shared directory where the next run
    overwrites them.
    """
    from Archive import store

    if not run_id:
        try:
            run_id = store.make_run_id(sim_params,
                                       root=store.plots_root(sim_params))
        except Exception:                          # noqa: BLE001 — naming, not physics
            run_id = _architecture_label()
    return store.plots_root(sim_params) / str(run_id)


def _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                 alpha_time_data, result, J=None, history=None, extra=None,
                 suite=None, wall_clock=None):
    """Persist the run just flown, whatever the plot settings say.

    Storing a run and drawing it are different concerns, and until now they were
    the same switch: an archive appeared only under PLOT_SUITE in {new, both}
    AND SAVE_PLOTS, so the shipped defaults threw away every trajectory the
    moment the figure windows were closed. A production solve is tens of
    minutes and the channels captured here -- the convergence curve, the arc
    times, the theta and t_go histories -- exist nowhere but this process, so
    the only way to get them back is to fly the run again.

    Failure to archive must never destroy a completed solve, so everything here
    is inside one try: a broken archiver costs the archive, not the run.
    """
    if not getattr(sim_params, "ARCHIVE_RUNS", True):
        return None
    try:
        from Archive import store
        from Plots.plot_state_utils import interpolate_to_time

        t = np.asarray(time, dtype=float)
        # The Case layer wants thrust and alpha on the state grid; the raw
        # channels go into the archive too, on whatever grid they were produced
        # on, so the twenty-plot suite can be replayed exactly.
        thrust = ra.thrust_on_grid(t, time_thrust, thrust_data)
        alpha = interpolate_to_time(alpha_time_data, alpha_data, t)
        saved = store.save_run(
            sim_params, t, data, thrust, alpha, result or {},
            J=J, history=history, extra=extra, suite=suite,
            wall_clock=wall_clock, source="main.py",
            label=getattr(sim_params, "ARCHIVE_LABEL", ""))
        _print_orbit_trim(saved['row'])
        # The id is handed on to the plot dispatch so this run's figures land in
        # Output_Plots/<id>/ -- same name as the archive, different root.
        return saved['name']
    except Exception as exc:                       # noqa: BLE001 — never fatal
        import traceback
        print("\n  [archive] FAILED to write the archive: %s" % exc)
        traceback.print_exc()
        print("  [archive] this run now exists only in this process.\n")
        return None


# ---------------------------------------------------------------------------
# Back-pressure thrust loss lookup
# ---------------------------------------------------------------------------
# Digitised from the Ka (ft/s) vs Isp_SL/Isp_VAC chart.
# Source curve starts at (1.0, 0) and rises as the ratio decreases.
# Points are (Isp_SL/Isp_VAC, Ka [ft/s]).
#
# PROVENANCE. Reproduced in Edberg & Costa, "Design of Rockets and Space Launch
# Vehicles" (2nd ed., AIAA, 2022), from the original:
#   Dergarabedian, P., and Ten Dyke, R. P., "Estimating Performance Capabilities
#   of Boost Rockets", STL TR-59-00792, Space Technology Labs, Los Angeles, 1959.
# Cited in the thesis as \cite{Edberg, DergarabedianTenDyke1959}. The ft/s units
# are the 1959 original's.
#
# Since 2026-08-19 there is a second, independent estimate of the same quantity:
# Auxiliary/losses.py integrates the actual deficit along the flown trajectory
# when THRUST_1_MODE = "pressure". The two are worth keeping side by side —
# this chart is generic in the Isp ratio alone, whereas the integral knows the
# altitude history the vehicle actually flew, so agreement between them is a
# real check on the new engine model rather than a restatement of it.
# For the baseline vehicle (Isp ratio 0.910) the chart gives 252 ft/s = 76.8 m/s.
_KA_RATIO = np.array([1.00, 0.95, 0.90, 0.85, 0.80, 0.75, 0.70, 0.65, 0.60, 0.55])
_KA_FT_S  = np.array([   0,  120,  285,  490,  730,  960, 1130, 1400, 1620, 1900])
_FT_S_TO_KM_S = 0.0003048   # 1 ft/s = 0.0003048 km/s

def _back_pressure_thrust_loss_kms(isp_sl: float, isp_vac: float) -> float:
    """
    Return the back-pressure thrust loss Ka [km/s] by interpolating the
    Ka vs (Isp_SL / Isp_VAC) reference chart.

    The curve represents the integrated velocity loss suffered by a rocket
    ascending through the atmosphere when its nozzle is not optimally expanded
    at every altitude — i.e. the difference between vacuum-Isp performance and
    the actual performance at ambient pressure.

    Parameters
    ----------
    isp_sl  : sea-level specific impulse [s]
    isp_vac : vacuum specific impulse [s]

    Returns
    -------
    Ka [km/s]
    """
    ratio = isp_sl / isp_vac
    ka_ft_s = float(np.interp(ratio, _KA_RATIO[::-1], _KA_FT_S[::-1]))
    return ka_ft_s * _FT_S_TO_KM_S


def _iterative_azimuth_sweep(kick_angle_optimal, beta_formula):
    """
    Sweep launch azimuth ±AZIMUTH_ITER_RANGE_DEG around the formula value in
    AZIMUTH_ITER_STEP_DEG steps to find the azimuth that best achieves the
    target inclination.  The kick angle is held fixed from the initial
    optimisation run.

    Returns the best azimuth [rad], or beta_formula if no solution is found
    within AZIMUTH_ITER_TOL_DEG degrees of the target.
    """
    step_rad  = np.deg2rad(sim_params.AZIMUTH_ITER_STEP_DEG)
    range_rad = np.deg2rad(sim_params.AZIMUTH_ITER_RANGE_DEG)
    tol_deg   = sim_params.AZIMUTH_ITER_TOL_DEG

    azimuths = np.arange(
        beta_formula - range_rad,
        beta_formula + range_rad + step_rad * 0.5,
        step_rad,
    )

    print("\n" + "="*60)
    print("ITERATIVE AZIMUTH SWEEP")
    print("="*60)
    print(f"Sweeping {len(azimuths)} azimuths:  "
          f"{np.rad2deg(azimuths[0]):.3f}\u00b0 \u2192 {np.rad2deg(azimuths[-1]):.3f}\u00b0  "
          f"(step {sim_params.AZIMUTH_ITER_STEP_DEG:.3f}\u00b0)")

    best_az      = beta_formula
    best_err     = np.inf
    best_inc_deg = np.nan

    _events_saved     = sim_params.EVENTS_PRINT
    _interrupts_saved = sim_params.INTERRUPTS_PRINT
    sim_params.EVENTS_PRINT     = False
    sim_params.INTERRUPTS_PRINT = False

    ra.SINGLE_BURN_FULL_SIMULATION = False
    for az in azimuths:
        ra.run(kick_angle_optimal, azimuth_override=az)
        i_achieved = ra.LAST_ACHIEVED_INCLINATION_DEG
        if not np.isfinite(i_achieved):
            continue
        err = abs(i_achieved - sim_params.TARGET_ORBIT_INCLINATION)
        if err < best_err:
            best_err     = err
            best_az      = az
            best_inc_deg = i_achieved

    sim_params.EVENTS_PRINT     = _events_saved
    sim_params.INTERRUPTS_PRINT = _interrupts_saved

    print(f"Best azimuth:         {np.rad2deg(best_az):.4f}\u00b0  "
          f"(\u0394 = {np.rad2deg(best_az - beta_formula):+.4f}\u00b0 from formula)")
    print(f"Achieved inclination: {best_inc_deg:.4f}\u00b0  "
          f"(\u0394 = {best_inc_deg - sim_params.TARGET_ORBIT_INCLINATION:+.4f}\u00b0 from target)")

    if best_err > tol_deg:
        print(f"\nWARNING: Closest inclination ({best_inc_deg:.4f}\u00b0) is {best_err:.4f}\u00b0 from target "
              f"\u2014 exceeds tolerance of {tol_deg:.3f}\u00b0.")
        print(f"         Falling back to formula azimuth ({np.rad2deg(beta_formula):.4f}\u00b0).")
        return beta_formula

    return best_az


def _print_inclination_analysis(i_achieved, beta_formula, best_azimuth_override, sp):
    """Print the INCLINATION ANALYSIS block for all AZIMUTH_INCLINATION_MODE options."""
    print("\n" + "="*60)
    print("INCLINATION ANALYSIS")
    print("="*60)
    i_target = sp.TARGET_ORBIT_INCLINATION
    mode     = sp.AZIMUTH_INCLINATION_MODE

    print(f"\t* Target inclination:\t\t\t{i_target:.4f} deg")
    print(f"\t* Formula azimuth (\u03b2_formula):\t\t{np.rad2deg(beta_formula):.4f} deg")

    if np.isfinite(i_achieved):
        print(f"\t* Achieved inclination:\t\t\t{i_achieved:.4f} deg")
        print(f"\t* Inclination drift (achieved\u2212target):\t{i_achieved - i_target:+.4f} deg")

        if mode == "formula_back_compare":
            beta_back = earth_rot.geometric_azimuth(i_achieved, sp.LAUNCH_LATITUDE)
            print(f"\t* Back-derived azimuth (\u03b2_back):\t\t{np.rad2deg(beta_back):.4f} deg")
            print(f"\t* Azimuth shift (\u03b2_back \u2212 \u03b2_formula):\t{np.rad2deg(beta_back - beta_formula):+.4f} deg")

        if mode == "iterative":
            az_used = best_azimuth_override if best_azimuth_override is not None else beta_formula
            print(f"\t* Azimuth used in final run:\t\t{np.rad2deg(az_used):.4f} deg")
            print(f"\t* Azimuth shift from formula:\t\t{np.rad2deg(az_used - beta_formula):+.4f} deg")
    else:
        print("\t* Achieved inclination:\t\t\t(not available)")


def _print_final_orbital_elements(a, e, r_apo, r_peri, T, data):
    """Print the FINAL ORBITAL ELEMENTS block (shared by all coast methods)."""
    print("\n" + "="*60)
    print("FINAL ORBITAL ELEMENTS")
    print("="*60)
    print(f"\t* Semi-major axis:\t\t\t{a/1000:.2f} km")
    print(f"\t* Eccentricity:\t\t\t\t{e:.6f}")
    print(f"\t* Apoapsis altitude:\t\t\t{((r_apo - c.R_EARTH)/1000):.2f} km")
    print(f"\t* Periapsis altitude:\t\t\t{((r_peri - c.R_EARTH)/1000):.2f} km")
    print(f"\t* Orbital period:\t\t\t{T/60:.2f} minutes")
    if sim_params.ENABLE_EARTH_ROTATION:
        print(f"\t* Azimuth/inclination mode:\t\t{sim_params.AZIMUTH_INCLINATION_MODE}")
        print(f"\t* Cross-heading counter-force:\t\t{'ON' if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE else 'OFF'}")


def _print_orbit_trim(row):
    """Print the ORBIT TRIM block from the archive row's trim_* columns (shared)."""
    if 'trim_in_position' not in row:
        return
    print("\n" + "="*60)
    print("ORBIT TRIM (two impulsive apsidal burns to the target circle)")
    print("="*60)
    if not row['trim_in_position']:
        print("\t* Not priced: insertion altitude or FPA outside the DIRECT_INSERTION_* tolerances")
        return
    if row['trim_status'] != 'ok':
        print(f"\t* Not priced: orbit is {row['trim_status']}")
        return
    print(f"\t* Burn 1 at {row['trim_burn1_at']} ({row['trim_burn1_alt_km']:.2f} km), "
          f"after {row['trim_coast_to_burn1_s']:.1f} s coast:")
    print(f"\t\tdv {row['trim_dv1_ms']:+.3f} m/s, propellant {row['trim_prop1_kg']:.2f} kg, "
          f"burn {row['trim_burn1_s']:.3f} s "
          f"({row['trim_burn2_at']} {row['trim_moved_apsis_alt_km']:.2f} -> {row['trim_burn2_alt_km']:.2f} km)")
    print(f"\t* Burn 2 at {row['trim_burn2_at']} ({row['trim_burn2_alt_km']:.2f} km), "
          f"{row['trim_coast_between_burns_s']:.1f} s later:")
    print(f"\t\tdv {row['trim_dv2_ms']:+.3f} m/s, propellant {row['trim_prop2_kg']:.2f} kg, "
          f"burn {row['trim_burn2_s']:.3f} s (circularises)")
    print(f"\t* Total:\t\t\t\t|dv| {row['trim_dv_total_ms']:.3f} m/s, "
          f"{row['trim_prop_total_kg']:.2f} kg, {row['trim_burn_total_s']:.3f} s")
    print(f"\t* Propellant left after trim:\t\t{row['trim_prop_remaining_after_kg']:.1f} kg"
          + ("" if row['trim_prop_sufficient'] else "  (INSUFFICIENT)"))


def _print_propellant_losses():
    """Print the Stage-1 Isp ratio and back-pressure thrust-loss lines (shared)."""
    ka_kms = _back_pressure_thrust_loss_kms(r_specs.ISP_1_SL, r_specs.ISP_1_VAC)
    isp_ratio = r_specs.ISP_1_SL / r_specs.ISP_1_VAC
    print(f"\n\t* Stage 1 Isp ratio (SL/VAC):\t\t{isp_ratio:.4f}")
    print(f"\t* Back-pressure thrust loss (Ka):\t{ka_kms:.4f} km/s  ({ka_kms*1000:.1f} m/s)")


def _report_segmented(result, segs, best_x, best_f, data_full, optimized_altitudes=None):
    """Print the segmented-guidance results: insertion state, per-segment waypoint
    tracking (achieved vs PMP reference) and the achieved orbit."""
    print("\n" + "=" * 60)
    print("SEGMENTED GUIDANCE — RESULTS")
    print("=" * 60)
    if result['crashed'] or result['state_final'] is None:
        print("  TRAJECTORY CRASHED — no insertion state.")
        print("=" * 60)
        return
    sf = result['state_final']
    h_f = (sf[1] - c.R_EARTH) / 1e3
    v_f = sf[2]
    g_f = np.rad2deg(sf[3])
    r_t = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
    v_c = np.sqrt(c.MU_EARTH / r_t)
    v_rot = (c.OMEGA_EARTH * r_t * np.cos(np.deg2rad(sim_params.LAUNCH_LATITUDE))
             if sim_params.ENABLE_EARTH_ROTATION else 0.0)

    print(f"  Best J':            {best_f:.4f}")
    if segs.coast_start is not None:
        # SEGMENTED_LAW_TERMINATED_ARCS: x = [dtc, gamma_p], the burns are outputs
        print(f"  Kick angle (gamma_p-pi/2): {np.rad2deg(best_x[1] - np.pi/2.0):.4f} deg")
        print(f"  PSO [dtc, gamma_p]: [{best_x[0]:.2f}, {np.rad2deg(best_x[1]):.3f}deg]"
              f"   (both burns ended by {segs.mode(segs.n - 1)}'s own t_go)")
        cs, y1 = segs.coast_start, result['y_arc1_end']
        print(f"  Arc 1 end vs reference coast start: "
              f"dh {(y1[1] - cs.r)/1e3:+.3f} km, dv {y1[2] - cs.v:+.3f} m/s, "
              f"dgamma {np.rad2deg(y1[3] - cs.gamma):+.4f} deg")
        print(f"  Burns: arc 1 {result['t_arc2_start'] - result['t_ignition']:.2f} s, "
              f"coast {result['t_cf']:.2f} s, "
              f"arc 3 {result['t_arc3_end'] - result['t_arc3_start']:.2f} s")
    else:
        print(f"  Kick angle (gamma_p-pi/2): {np.rad2deg(best_x[3] - np.pi/2.0):.4f} deg")
        print(f"  PSO [dtc, dtr%, cs%, gamma_p]: "
              f"[{best_x[0]:.2f}, {best_x[1]:.2f}, {best_x[2]:.2f}, {np.rad2deg(best_x[3]):.3f}deg]")
    for _idx, _p in sorted(segs.law_params.items()):
        _txt = ", ".join(
            f"{k}={np.rad2deg(v):.4f} deg/s" if k == "cpr_theta_dot" else f"{k}={v:.5f}"
            for k, v in _p.items())
        print(f"  {segs.mode(_idx)} constants (segment {_idx}): {_txt}")
    if optimized_altitudes:
        print(f"  Optimised activation altitudes: " +
              ", ".join(f"{a/1e3:.1f} km" for a in optimized_altitudes))
    print(f"  Insertion altitude: {h_f:.2f} km  (target {sim_params.TARGET_ORBITAL_ALTITUDE/1e3:.0f} km)")
    print(f"  Insertion velocity: {v_f:.2f} m/s  (target {v_c - v_rot:.2f} m/s)")
    print(f"  Insertion FPA:      {g_f:.4f} deg  (target 0)")

    alt_row = data_full[1] - c.R_EARTH
    itop = int(np.argmax(alt_row))
    x = alt_row[: itop + 1]
    print("\n  Per-segment waypoint tracking (achieved vs PMP reference):")
    for i in range(segs.n - 1):
        tgt = segs.target[i]
        a = segs.target_alt[i]
        if tgt is None or a > x[-1]:
            continue
        v_ach = np.interp(a, x, data_full[2, : itop + 1])
        g_ach = np.interp(a, x, data_full[3, : itop + 1])
        t_obj = segs.t_ref(a)   # PMP-reference time the objective altitude occurs
        print(f"   @ {a/1e3:6.1f} km ({segs.mode(i)}->{segs.mode(i+1)}): "
              f"v {v_ach:7.1f} vs {tgt.v:7.1f} m/s | "
              f"gamma {np.rad2deg(g_ach):6.2f} vs {np.rad2deg(tgt.gamma):6.2f} deg | "
              f"t_obj {t_obj:6.1f} s")

    try:
        v_in, g_in = ra.get_inertial_state_components(
            sf[1], sf[2], sf[3], np.deg2rad(sim_params.LAUNCH_LATITUDE))
        a, e, r_apo, r_peri, T = ra.get_orbital_elements(sf[1], v_in, g_in)
        print(f"\n  Achieved orbit: a={a/1e3:.1f} km, e={e:.4f}, "
              f"apoapsis={(r_apo - c.R_EARTH)/1e3:.1f} km, "
              f"periapsis={(r_peri - c.R_EARTH)/1e3:.1f} km")
    except Exception as exc:
        print(f"  (orbital elements unavailable: {exc})")
    print("=" * 60)


def execute():
    """
    Main execution function for coasting single burn optimization.
    
    This function:
    1. Finds the optimal kick angle that minimizes propellant usage
    2. Runs a full simulation with the optimal parameters
    3. Prints the results including final orbital elements
    4. Returns the time history, state data, and optimal kick angle
    """
    
    _wall_started = _perf_counter()

    print("="*60)
    print("COASTING SINGLE BURN TRAJECTORY OPTIMIZATION")
    print("="*60)

    # Validate the guidance mode early: an unknown mode otherwise falls through
    # to alpha = 0 (silently flying as gravity_turn). "simple_poly" was removed.
    _VALID_GUIDANCE_MODES = {
        "gravity_turn", "linear_tangent", "bilinear_tangent", "apollo",
        "cpr", "peg", "peg_new", "exp_shooting", "indirect_pmp",
    }
    if sim_params.GUIDANCE_MODE not in _VALID_GUIDANCE_MODES:
        raise ValueError(
            f"Unsupported GUIDANCE_MODE {sim_params.GUIDANCE_MODE!r}. "
            f"Valid options: {sorted(_VALID_GUIDANCE_MODES)}")

    # NOTE: exp_shooting + pso_coast is now supported — under pso_coast the (a, b)
    # pitch-law coefficients are PSO decision variables (re-epoched per arc), so
    # the open-loop law is fitted by the swarm rather than a single burn-to-
    # depletion shooting solve. (apogee_check still uses the fsolve shooting law.)

    # Display guidance mode
    guidance_mode_names = {
        "gravity_turn": "Pure Gravity Turn",
        "linear_tangent": "Linear Tangent Steering",
        "bilinear_tangent": "Bilinear Tangent Steering",
        "apollo": "Apollo Polynomial Guidance"
    }
    
    mode_name = guidance_mode_names.get(sim_params.GUIDANCE_MODE, "Unknown")
    print(f"Guidance Mode: {mode_name}")
    
    if sim_params.GUIDANCE_MODE == "gravity_turn":
        print("  - Traditional gravity turn throughout flight")
        print("  - Zero angle of attack after initial kick")
    elif sim_params.GUIDANCE_MODE == "linear_tangent":
        print("  - Gravity turn until atmosphere exit (65 km)")
        print("  - Classical linear tangent steering law")
        print("  - tan(alpha + gamma) varies linearly with time-to-go")
    elif sim_params.GUIDANCE_MODE == "bilinear_tangent":
        print("  - Gravity turn until atmosphere exit (65 km)")
        print("  - Bilinear tangent steering law")
        print("  - tan(alpha + gamma) = ratio of two linear functions of t-to-go")
        print("  - Controls both value and derivative at boundaries")
    elif sim_params.GUIDANCE_MODE == "apollo":
        print("  - Gravity turn until atmosphere exit (65 km)")
        print("  - Apollo-style acceleration command profiles")
        print("  - Enforces position & velocity terminal constraints")
        print("  - Coefficient freezing at t_go < 10s for stability")

    beta_formula = None
    if sim_params.ENABLE_EARTH_ROTATION:
        _, beta_formula, v_rot_surface = earth_rot.select_launch_azimuth(
            sim_params.TARGET_ORBIT_INCLINATION,
            sim_params.LAUNCH_LATITUDE,
            sim_params.TARGET_ORBITAL_ALTITUDE,
        )
        implied_inclination = earth_rot.orbit_inclination(sim_params.LAUNCH_LATITUDE, beta_formula)
        # The launch-site speed at the target radius, not resolved on the azimuth:
        # the one rotation credit of the model (losses.launch_site_gain).
        expected_gain = earth_rot.surface_rotation_velocity(
            sim_params.LAUNCH_LATITUDE,
            radius=c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE,
        )

        print("\n" + "="*60)
        print("EARTH ROTATION CONFIGURATION")
        print("="*60)
        print(f"Azimuth/inclination mode: {sim_params.AZIMUTH_INCLINATION_MODE}")
        # Pseudo-forces are all-or-nothing per architecture: carried for the whole
        # ascent, or not at all. indirect_pmp follows INDIRECT_PMP_STAGE2_FRAME in
        # Stage 2 (see indirect_pso_solver): the default carries the same terms as
        # every other architecture in its state equations, the inertial form has
        # no such term, the legacy rotating form is pseudo-force-free; its Stage 1
        # follows INDIRECT_PMP_STAGE1_PSEUDO_FORCES (see
        # rocket_ascent.set_pseudo_forces_for_run). Report what is actually flown.
        _pf_requested = sim_params.INCLUDE_PSEUDO_FORCES
        _pf_pmp = (sim_params.GUIDANCE_MODE == "indirect_pmp"
                   and not sim_params.MULTI_GUIDANCE_ENABLED)
        if _pf_requested and _pf_pmp:
            _pf_stage1 = bool(getattr(sim_params, "INDIRECT_PMP_STAGE1_PSEUDO_FORCES", True))
            _pf_frame = getattr(sim_params, "INDIRECT_PMP_STAGE2_FRAME", "rotating_pseudo_forces")
            _pf_stage2 = {
                "rotating_pseudo_forces": "True (rotating frame, the terms of every other "
                                          "architecture; costate equations omit their partials)",
                "inertial": "none (inertial frame: no pseudo-force term exists there)",
                "rotating": "none (legacy pseudo-force-free rotating-frame form)",
            }.get(_pf_frame, "unknown form %r" % (_pf_frame,))
            print("Pseudo-forces in EOM:     Stage 1 %s; Stage 2 %s" % (_pf_stage1, _pf_stage2))
        else:
            print(f"Pseudo-forces in EOM:     {_pf_requested}")
        print(f"Launch site latitude:     {sim_params.LAUNCH_LATITUDE:.4f} deg")
        print(f"Launch site longitude:    {sim_params.LAUNCH_LONGITUDE:.4f} deg")
        print(f"Target inclination:       {sim_params.TARGET_ORBIT_INCLINATION:.4f} deg")
        print(f"Formula azimuth:          {np.rad2deg(beta_formula):.4f} deg")
        print(f"Surface rotation speed:   {v_rot_surface:.2f} m/s")
        print(f"Rotation credit at target:{expected_gain:.2f} m/s  (launch-site speed, not azimuth-resolved)")
        print(f"Implied inclination (formula azimuth): {implied_inclination:.4f} deg")
        if sim_params.AZIMUTH_INCLINATION_MODE == "iterative":
            print(f"Iterative sweep range:    \u00b1{sim_params.AZIMUTH_ITER_RANGE_DEG:.2f} deg")
            print(f"Iterative sweep step:     {sim_params.AZIMUTH_ITER_STEP_DEG:.3f} deg")
            print(f"Inclination tolerance:    {sim_params.AZIMUTH_ITER_TOL_DEG:.3f} deg")

    print("="*60)
    
    # Set to optimization mode
    ra.SINGLE_BURN_FULL_SIMULATION = False
    ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL = None

    pso_history = None   # set only in indirect_pmp mode; passed to the plot suite
    _pf_note = None      # title note for the pseudo-force plots; indirect_pmp only
    # Carried to the archive at the end of the run. Each PSO branch sets its
    # own; apogee_check has no solver result dict and synthesises one from the
    # final state, exactly as run_results_matrix._dispatch does, so that one
    # collector serves every architecture.
    result_opt = None
    J_optimal = None

    # =========================================================================
    # SEGMENTED (multi-law, altitude-triggered) GUIDANCE
    # Flies GUIDANCE_SEGMENTS instead of the single GUIDANCE_MODE. Only entered
    # when MULTI_GUIDANCE_ENABLED — every existing path is untouched otherwise.
    # =========================================================================
    if getattr(sim_params, "MULTI_GUIDANCE_ENABLED", False):
        from Simulation import segmented_guidance_solver as seg

        print("\n" + "=" * 60)
        print("SEGMENTED (MULTI-LAW) GUIDANCE — altitude-triggered schedule")
        print("=" * 60)
        _sched = " -> ".join(f"{m}@{a/1e3:.0f}km" for m, a in sim_params.GUIDANCE_SEGMENTS)
        print(f"  {_sched} -> orbit")
        if getattr(sim_params, "SEGMENTED_LAW_TERMINATED_ARCS", False):
            print("  Stage-2 method: thrust-coast-thrust, both burns ended by the final "
                  "law's own t_go (arc 1 -> PMP coast start, arc 3 -> orbit)")
        else:
            print("  Stage-2 method: pso_coast (direct insertion); planned-deadline t_go")
        print("=" * 60)

        # Suppress noisy per-step prints during the swarm evaluation
        _ev_saved, _iv_saved = sim_params.EVENTS_PRINT, sim_params.INTERRUPTS_PRINT
        sim_params.EVENTS_PRINT = False
        sim_params.INTERRUPTS_PRINT = False
        try:
            seg_out = seg.run_segmented(verbose=True)
        finally:
            sim_params.EVENTS_PRINT = _ev_saved
            sim_params.INTERRUPTS_PRINT = _iv_saved

        time       = seg_out['time']
        data       = seg_out['data']
        result_seg = seg_out['result']
        best_x     = seg_out['best_x']
        best_f     = seg_out['best_f']
        segs       = seg_out['segs']
        # gamma_p is x[1] when the final law ends the burns ([dtc, gamma_p]), else x[3]
        kick_angle_optimal = best_x[1 if segs.coast_start is not None else 3] - np.pi / 2.0
        _report_segmented(result_seg, segs, best_x, best_f, data,
                          optimized_altitudes=seg_out.get('optimized_altitudes'))

        # ---- Channels for the archive and the plot suite ------------------
        # run_segmented_full already populated ra.theta_*/tgo_* histories and the
        # full-flight thrust/alpha/pseudo-force channels; collect them once and
        # hand the same set to both consumers. GUIDANCE_MODE is ignored under a
        # schedule, so there is nothing to gate the t_go channel on.
        _suite = _suite_channels(seg_out['thrust'], time,
                                 seg_out['alpha'], time,
                                 seg_out['coriolis'], seg_out['centrifugal'],
                                 pso_history=None,
                                 gate_on_guidance_mode=False)

        # The schedule is the identity of a segmented run and exists nowhere
        # else once this process exits: GUIDANCE_MODE is ignored entirely under
        # MULTI_GUIDANCE_ENABLED, so the config cannot be read back to recover
        # which laws actually flew.
        _sched = list(segs.schedule)
        _opt_alts = seg_out.get('optimized_altitudes')
        _seg_extra = {
            'segment_laws': [str(m) for m, _a in _sched],
            'segment_altitudes': [float(a) for _m, a in _sched],
            'optimized_altitudes': ([float(a) for a in _opt_alts] if _opt_alts else []),
        }

        # Archived before the figures and regardless of the crash flag: a
        # segmented run that failed is the one hardest to reason about later,
        # and re-flying it to look again costs the full swarm.
        _run_id = _archive_run(
            time, data, seg_out['thrust'], time,
            seg_out['alpha'], time,
            result=result_seg, J=best_f,
            history=seg.LAST_PSO_MG_HISTORY, extra=_seg_extra,
            suite=_suite, wall_clock=_perf_counter() - _wall_started)

        if not result_seg['crashed']:
            print("\nGenerating new plot suite (segmented)...")
            _emit_plots(
                time, data,
                seg_out['thrust'], time,        # thrust_data, time_thrust (on `time` grid)
                seg_out['alpha'],  time,        # alpha_data, alpha_time_data
                guidance_label=" -> ".join(m for m, _a in seg_out['segs'].schedule),
                run_id=_run_id,
                **{k: v for k, v in _suite.items()
                   if k not in ('thrust_data', 'time_thrust',
                                'alpha_data', 'alpha_time_data')}
            )
            print("All plots generated.")

        print("\n" + "=" * 60)
        print("SEGMENTED SIMULATION COMPLETE")
        print("=" * 60 + "\n")
        return time, data, kick_angle_optimal

    # =========================================================================
    # INDIRECT PMP MODE — PSO optimisation replaces brute-force kick-angle search
    # =========================================================================
    if sim_params.GUIDANCE_MODE == "indirect_pmp":
        from Simulation.indirect_pso_solver import (
            run_pso_optimization,
            run_indirect_full,
            breakdown_objective,
        )
        import Simulation.indirect_pso_solver as ips

        print("\n" + "="*60)
        print("INDIRECT PMP — PSO TRAJECTORY OPTIMISATION")
        print("="*60)
        from Simulation import stage1_law
        _n_c1 = stage1_law.n_constants()
        print(f"  Optimising {7 + _n_c1} variables: λ₀_r, λ₀_v, λ₀_γ, Δt_c,")
        print("  Δt_r%, coast_start%, γ_p  (see Table 6 of paper)"
              + (f" + c1 of {stage1_law.law()}" if _n_c1 else ""))
        print("="*60)

        # Suppress event prints during PSO (thousands of trajectory evals)
        _events_print_saved     = sim_params.EVENTS_PRINT
        _interrupts_print_saved = sim_params.INTERRUPTS_PRINT
        sim_params.EVENTS_PRINT     = False
        sim_params.INTERRUPTS_PRINT = False

        optimal_params, J_optimal = run_pso_optimization(verbose=True)
        pso_history = ips.LAST_PSO_HISTORY   # per-generation convergence log

        sim_params.EVENTS_PRINT     = _events_print_saved
        sim_params.INTERRUPTS_PRINT = _interrupts_print_saved

        # --- Full-resolution re-run for plotting ---
        print("\n" + "="*60)
        print("RUNNING FULL TRAJECTORY SIMULATION (optimal params)")
        print("="*60 + "\n")
        sim_params.EVENTS_PRINT = True

        (time, data, thrust_full, alpha_full,
         _, result_opt) = run_indirect_full(optimal_params, verbose=True)

        # Pack into variables expected by the display/plotting code below.
        # (No circularization delta-v computed for indirect PMP — set sentinel.)
        thrust_data      = thrust_full
        time_thrust      = time
        alpha_data       = alpha_full
        alpha_time_data  = time
        delta_v          = 0.0

        # Pseudo-force diagnostics on the dense grid, pure functions of the
        # ground-relative state (rocket_ascent.pseudo_force_channels_on_grid; the
        # RHS-cadence histories would not match `time` and would crash the plot).
        # The gate is the architecture switch, so with the Stage-1 pseudo-forces
        # on the channels are evaluated along the WHOLE trajectory. Under the
        # default "rotating_pseudo_forces" form they were applied in both stages,
        # like every other architecture, and no caveat is needed. Under the
        # "inertial" form Stage 2 was propagated inertially, where the terms do
        # not exist, and the channels there are what a rotating-frame observer
        # would have to add: the plot titles say so. With
        # INDIRECT_PMP_STAGE1_PSEUDO_FORCES=False the gate is closed and every
        # channel is zero, as it always was.
        (_cf_grid, _ca_grid,
         coriolis_mag_data, centrifugal_mag_data) = ra.pseudo_force_channels_on_grid(time, data)
        if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE:
            ra.cross_heading_counter_force_history = _cf_grid
            ra.cross_heading_accel_history         = _ca_grid
        if (ra._pseudo_forces_active()
                and getattr(sim_params, "INDIRECT_PMP_STAGE2_FRAME",
                            "rotating_pseudo_forces") == "inertial"):
            _pf_note = ("indirect_pmp: applied in Stage 1; Stage 2 propagated inertially "
                        "— evaluated along the ground-relative trajectory, not applied")

        kick_angle_optimal     = optimal_params[6] - np.pi / 2.0   # gamma_p → kick angle
        best_azimuth_override  = None
        _simulation_failed     = result_opt['crashed']

        if _simulation_failed:
            print("\n" + "!"*60)
            print("INDIRECT PMP SIMULATION FAILED — trajectory crashed")
            print("!"*60 + "\n")

        # Print PSO results summary
        if not _simulation_failed:
            sf  = data[:, -1]
            h_f = (sf[1] - c.R_EARTH) / 1e3
            v_f = sf[2]
            g_f = np.rad2deg(sf[3])
            r_t = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
            v_c = np.sqrt(c.MU_EARTH / r_t)
            # The objective targets v_circular MINUS the Earth-rotation surface
            # speed credit (the same v_rot used in _objective_terms), so report
            # against that target rather than the unadjusted circular velocity.
            v_rot = (c.OMEGA_EARTH * r_t * np.cos(np.deg2rad(sim_params.LAUNCH_LATITUDE))
                     if sim_params.ENABLE_EARTH_ROTATION else 0.0)
            v_target = v_c - v_rot
            print("\n" + "="*60)
            print("INDIRECT PMP OPTIMISATION RESULTS")
            print("="*60)
            print(f"\t* Augmented objective J':\t\t{J_optimal:.4f}")
            print(f"\t* Final altitude:\t\t\t{h_f:.2f} km  "
                  f"(target {sim_params.TARGET_ORBITAL_ALTITUDE/1e3:.0f} km)")
            print(f"\t* Final velocity:\t\t\t{v_f:.2f} m/s  "
                  f"(target {v_target:.2f} m/s; circular {v_c:.2f}, "
                  f"Earth-rot credit {v_rot:.2f})")
            print(f"\t* Final FPA:\t\t\t\t{g_f:.4f}°  (target 0°)")
            H_tv = ips.transversality_residual(result_opt)
            print(f"\t* Transversality residual:\t\t{H_tv:.6f}  (target 0; "
                  f"{getattr(sim_params, 'INDIRECT_PMP_TRANSVERSALITY', 'duration_stationarity')})")
            bd = breakdown_objective(result_opt)
            burn_s = result_opt['t_f'] - result_opt['t_cf']
            print(f"\n\t  J' breakdown:")
            print(f"\t  J term (burn frac):     {bd['J']:.4f}  (burn {burn_s:.1f} s)")
            print(f"\t  Altitude penalty:       {bd['alt']:.4f}")
            print(f"\t  Velocity penalty:       {bd['vel']:.4f}")
            print(f"\t  FPA penalty:            {bd['fpa']:.4f}")
            print(f"\t  Transversality:         {bd['transv']:.4f}")

            # Propellant summary. data[4] is the mass channel; Stage-2 numbers
            # are exact from the final mass, total assumes Stage 1 burns to
            # depletion at staging (standard here).
            mf = data[4, -1]                                  # Stage-2 mass at end
            p2_remaining = max(0.0, mf - (r_specs.M_STRUCTURE_2 + r_specs.M_PAYLOAD))
            p2_used      = r_specs.M_PROP_2 - p2_remaining
            total_used   = r_specs.M_PROP_1 + p2_used
            print(f"\n\t  PROPELLANT USAGE:")
            print(f"\t  Total propellant used (S1+S2):  {total_used:.1f} kg")
            print(f"\t  Stage-2 propellant used:        {p2_used:.1f} kg "
                  f"({100.0 * p2_used / r_specs.M_PROP_2:.1f}% of {r_specs.M_PROP_2:.0f} kg)")
            print(f"\t  Stage-2 propellant remaining:   {p2_remaining:.1f} kg")

        # Skip the rest of the normal execute() flow if crashed -- but archive
        # it first. A crashed solve is the one it hurts most to lose: it cannot
        # be diagnosed from the console log alone, and re-flying it to look
        # again costs the full swarm.
        if _simulation_failed:
            _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                         alpha_time_data, result=result_opt, J=J_optimal,
                         history=pso_history,
                         suite=_suite_channels(thrust_data, time_thrust,
                                               alpha_data, alpha_time_data,
                                               coriolis_mag_data,
                                               centrifugal_mag_data,
                                               pso_history),
                         wall_clock=_perf_counter() - _wall_started)
            return time, data, kick_angle_optimal

        # Fall through to the shared plotting block (lines further below).

    # =========================================================================
    # ALL OTHER GUIDANCE MODES — existing brute-force kick-angle optimisation
    # =========================================================================
    if sim_params.GUIDANCE_MODE != "indirect_pmp":

        _coast_method = getattr(sim_params, 'COAST_METHOD', 'apogee_check')

        # =====================================================================
        # PSO COAST PATH — PSO finds [delta_tc, delta_tr_pct, coast_start%, γ_p]
        # and executes a thrust-coast-thrust trajectory with direct insertion.
        # The selected guidance mode steers during both thrust arcs.
        # =====================================================================
        if _coast_method == 'pso_coast':

            # Warn if iterative azimuth sweep was requested (incompatible)
            if (sim_params.ENABLE_EARTH_ROTATION
                    and sim_params.AZIMUTH_INCLINATION_MODE == "iterative"):
                print("\nWARNING: AZIMUTH_INCLINATION_MODE='iterative' is not supported "
                      "with COAST_METHOD='pso_coast' (re-running the full PSO per azimuth "
                      "is prohibitively expensive). Falling back to 'formula_compare'.")
                sim_params.AZIMUTH_INCLINATION_MODE = "formula_compare"

            from Simulation.pso_coast_solver import (
                run_pso_coast_optimization,
                run_pso_coast_full,
                breakdown_coast_objective,
            )
            import Simulation.pso_coast_solver as pcs

            print("\n" + "="*60)
            print("PSO COAST — TRAJECTORY OPTIMISATION")
            print("="*60)
            print(f"  Guidance mode: {sim_params.GUIDANCE_MODE}")
            _extra = {"cpr": " + θ_dot (pitch rate)",
                      "exp_shooting": " + a, b (pitch-law coeffs)"}.get(
                          sim_params.GUIDANCE_MODE, "")
            print(f"  Base PSO variables: Δt_c, Δt_r%, coast_start%, γ_p{_extra}")
            print("  (kick-angle sweep is replaced by γ_p in the PSO)")
            print("="*60)

            # Suppress noisy event/interrupt prints during the PSO swarm evaluation
            _events_print_saved     = sim_params.EVENTS_PRINT
            _interrupts_print_saved = sim_params.INTERRUPTS_PRINT
            sim_params.EVENTS_PRINT     = False
            sim_params.INTERRUPTS_PRINT = False

            optimal_params, J_optimal = run_pso_coast_optimization(verbose=True)
            pso_history = pcs.LAST_PSO_COAST_HISTORY

            sim_params.EVENTS_PRINT     = _events_print_saved
            sim_params.INTERRUPTS_PRINT = _interrupts_print_saved

            # Full-resolution re-run for plotting
            print("\n" + "="*60)
            print("RUNNING FULL TRAJECTORY SIMULATION (optimal PSO params)")
            print("="*60 + "\n")
            sim_params.EVENTS_PRINT = True

            (time, data, thrust_full, alpha_full,
             _, result_opt,
             coriolis_mag_data, centrifugal_mag_data) = run_pso_coast_full(
                optimal_params, verbose=True)

            # Unpack for the shared display / plotting block below (cpr, exp_shooting
            # and the two tangent laws append extra decision variables after the
            # base 4 — slice defensively).
            delta_tc_opt, delta_tr_pct_opt, coast_start_pct_opt, gamma_p_opt = optimal_params[:4]
            kick_angle_optimal     = gamma_p_opt - np.pi / 2.0
            best_azimuth_override  = None
            delta_v                = 0.0   # no separate circularisation burn
            _simulation_failed     = result_opt['crashed']

            thrust_data          = thrust_full
            time_thrust          = time
            alpha_data           = alpha_full
            alpha_time_data      = time

            if _simulation_failed:
                print("\n" + "!"*60)
                print("PSO COAST SIMULATION FAILED — trajectory crashed")
                print("!"*60 + "\n")

            # Print PSO coast results summary
            if not _simulation_failed:
                # Report the orbit-INSERTION state (what the PSO targeted), not
                # the end of the post-insertion coast that data[:, -1] now holds.
                sf  = result_opt['state_final']
                h_f = (sf[1] - c.R_EARTH) / 1e3
                v_f = sf[2]
                g_f = np.rad2deg(sf[3])
                r_t = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
                v_c = np.sqrt(c.MU_EARTH / r_t)
                # v_f is rotating-frame (ground-relative); the matching circular
                # target credits Earth's surface rotation speed once.
                v_rot = (c.OMEGA_EARTH * r_t
                         * np.cos(np.deg2rad(sim_params.LAUNCH_LATITUDE))
                         if sim_params.ENABLE_EARTH_ROTATION else 0.0)
                v_target = v_c - v_rot

                print("\n" + "="*60)
                print("PSO COAST OPTIMISATION RESULTS")
                print("="*60)
                print(f"\t* Augmented objective J':\t\t{J_optimal:.4f}")
                print(f"\t* Final altitude:\t\t\t{h_f:.2f} km  "
                      f"(target {sim_params.TARGET_ORBITAL_ALTITUDE/1e3:.0f} km)")
                print(f"\t* Final velocity:\t\t\t{v_f:.2f} m/s  "
                      f"(target {v_target:.2f} m/s; circular {v_c:.2f}, "
                      f"Earth-rot credit {v_rot:.2f})")
                print(f"\t* Final FPA:\t\t\t\t{g_f:.4f}°  (target 0°)")

                bd     = breakdown_coast_objective(result_opt)
                burn_s = result_opt['t_f'] - result_opt['t_cf']
                T_max  = r_specs.M_PROP_2 / (r_specs.F_THRUST_2
                                              / (r_specs.ISP_2 * 9.80665))
                print(f"\n\t  J' breakdown:")
                print(f"\t  J term (burn frac):     {bd['J']:.4f}  (burn {burn_s:.1f} s)")
                print(f"\t  Altitude penalty:       {bd['alt']:.4f}")
                print(f"\t  Velocity penalty:       {bd['vel']:.4f}")
                print(f"\t  FPA penalty:            {bd['fpa']:.4f}")

                print(f"\n\t  PSO optimal parameters:")
                print(f"\t  Coast duration:         {delta_tc_opt:.2f} s")
                print(f"\t  Burn fraction:          {delta_tr_pct_opt:.2f} %  of {T_max:.1f} s max")
                print(f"\t  Coast start:            {coast_start_pct_opt:.2f} %")
                print(f"\t  Kick angle (γ_p-π/2):   {np.rad2deg(kick_angle_optimal):.4f}°")

                mf = data[4, -1]
                p2_remaining = max(0.0, mf - (r_specs.M_STRUCTURE_2 + r_specs.M_PAYLOAD))
                p2_used      = r_specs.M_PROP_2 - p2_remaining
                total_used   = r_specs.M_PROP_1 + p2_used
                print(f"\n\t  PROPELLANT USAGE:")
                print(f"\t  Total propellant used (S1+S2):  {total_used:.1f} kg")
                print(f"\t  Stage-2 propellant used:        {p2_used:.1f} kg "
                      f"({100.0 * p2_used / r_specs.M_PROP_2:.1f}% "
                      f"of {r_specs.M_PROP_2:.0f} kg)")
                print(f"\t  Stage-2 propellant remaining:   {p2_remaining:.1f} kg")

                # Mission event timeline for PSO coast
                print("\n" + "="*60)
                print("MISSION EVENT TIMELINE")
                print("="*60)
                print(f"\t* T+{0.0:.2f}s\t\t\tLiftoff")
                if ra.time_kick_start is not None:
                    print(f"\t* T+{ra.time_kick_start:.2f}s\t\tInstantaneous pitch-over "
                          f"({np.rad2deg(kick_angle_optimal):.4f}°)")
                if ra.time_atmosphere_exit is not None:
                    print(f"\t* T+{ra.time_atmosphere_exit:.2f}s\t\tAtmosphere exit (65 km)")
                if ra.time_main_engine_cutoff is not None:
                    print(f"\t* T+{ra.time_main_engine_cutoff:.2f}s\t\tStage 1 engine cutoff (MECO)")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 3.0:.2f}s\t\tStage separation")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 8.0:.2f}s\t\tStage 2 ignition")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 8.0:.2f}s\t\t{sim_params.GUIDANCE_MODE} guidance active (Arc 1)")
                if ra.PSO_COAST_ARC2_START_TIME is not None:
                    print(f"\t* T+{ra.PSO_COAST_ARC2_START_TIME:.2f}s\t\tCoast phase start")
                    print(f"\t* T+{ra.PSO_COAST_ARC2_START_TIME + delta_tc_opt:.2f}s"
                          f"\t\tCoast phase end / Arc-3 ignition")
                if ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL is not None:
                    print(f"\t* T+{ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL:.2f}s"
                          f"\t\tStage 2 cutoff / orbit insertion (Arc-3 end)")
                print(f"\t* T+{time[-1]:.2f}s\t\t\tSimulation end (stable orbit)")

                # Final orbital elements: the insertion state velocity is
                # rotating-frame (ground-relative), but orbital elements are
                # inertial quantities, so convert here (diagnostic only —
                # mirrors apogee_check). This keeps a good orbit near-circular.
                v_in, g_in = ra.get_inertial_state_components(
                    sf[1], sf[2], sf[3], np.deg2rad(sim_params.LAUNCH_LATITUDE))
                a, e, r_apo, r_peri, T = ra.get_orbital_elements(sf[1], v_in, g_in)
                _print_final_orbital_elements(a, e, r_apo, r_peri, T, data)

                print("\n" + "="*60)
                print("PROPELLANT USAGE")
                print("="*60)
                print(f"\t* Optimal kick angle:\t\t\t{np.rad2deg(kick_angle_optimal):.4f} degrees")
                print(f"\t* Total propellant consumed:\t\t{total_used:.2f} kg")
                print(f"\t* Total delta-v:\t\t\t{delta_v:.2f} m/s  (direct insertion, no circularisation burn)")
                _print_propellant_losses()

                if sim_params.ENABLE_EARTH_ROTATION:
                    _print_inclination_analysis(
                        ra.LAST_ACHIEVED_INCLINATION_DEG,
                        beta_formula,
                        best_azimuth_override,
                        sim_params,
                    )

                print("\n" + "="*60)
                print("SIMULATION COMPLETE")
                print("="*60 + "\n")

            # Archived even on a crash: see the indirect branch above.
            if _simulation_failed:
                _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                             alpha_time_data, result=result_opt, J=J_optimal,
                             history=pso_history,
                             suite=_suite_channels(thrust_data, time_thrust,
                                                   alpha_data, alpha_time_data,
                                                   coriolis_mag_data,
                                                   centrifugal_mag_data,
                                                   pso_history),
                             wall_clock=_perf_counter() - _wall_started)
                return time, data, kick_angle_optimal

            # Fall through to the shared plotting block below.

        # =====================================================================
        # PSO DIRECT-INSERTION PATH — PSO finds [gamma_p, t_burn_pct] for a
        # single continuous Stage-2 burn targeting the DIRECT_INSERTION_* box.
        # =====================================================================
        elif _coast_method == 'direct':

            from Simulation.direct_pso_solver import (
                run_direct_optimization,
                run_pso_direct_full,
                breakdown_direct_objective,
            )
            import Simulation.direct_pso_solver as dps

            print("\n" + "="*60)
            print("DIRECT-INSERTION — TRAJECTORY OPTIMISATION")
            print("="*60)
            print(f"  Guidance mode: {sim_params.GUIDANCE_MODE}")
            print(f"  Optimiser:     {sim_params.DIRECT_OPTIMIZER}")
            print("  Optimising 1 variable: gamma_p (peg_new ends the burn)" if dps.law_terminated()
                  else "  Optimising 2 variables: gamma_p, t_burn%")
            print("="*60)

            # Suppress noisy event/interrupt prints during the PSO swarm evaluation
            _events_print_saved     = sim_params.EVENTS_PRINT
            _interrupts_print_saved = sim_params.INTERRUPTS_PRINT
            sim_params.EVENTS_PRINT     = False
            sim_params.INTERRUPTS_PRINT = False

            optimal_params, J_optimal = run_direct_optimization(verbose=True)
            pso_history = dps.LAST_PSO_DIRECT_HISTORY

            sim_params.EVENTS_PRINT     = _events_print_saved
            sim_params.INTERRUPTS_PRINT = _interrupts_print_saved

            # Full-resolution re-run for plotting
            print("\n" + "="*60)
            print("RUNNING FULL TRAJECTORY SIMULATION (optimal PSO params)")
            print("="*60 + "\n")
            sim_params.EVENTS_PRINT = True

            (time, data, thrust_full, alpha_full,
             _, result_opt,
             coriolis_mag_data, centrifugal_mag_data) = run_pso_direct_full(
                optimal_params, verbose=True)

            # Unpack for the shared display / plotting block below
            gamma_p_opt = optimal_params[0]
            # Under a law-terminated burn the burn time is an output, not a variable.
            t_burn_pct_opt = 100.0 * result_opt['t_burn'] / dps._T_MAX_2
            kick_angle_optimal    = gamma_p_opt - np.pi / 2.0
            best_azimuth_override = None
            delta_v               = 0.0   # direct insertion, no circularisation burn
            _simulation_failed    = result_opt['crashed']

            thrust_data     = thrust_full
            time_thrust     = time
            alpha_data      = alpha_full
            alpha_time_data = time

            if _simulation_failed:
                print("\n" + "!"*60)
                print("PSO DIRECT-INSERTION SIMULATION FAILED — trajectory crashed")
                print("!"*60 + "\n")

            # Print PSO direct results summary
            if not _simulation_failed:
                sf  = result_opt['state_final']
                h_f = (sf[1] - c.R_EARTH) / 1e3
                v_in, g_in = ra.get_inertial_state_components(
                    sf[1], sf[2], sf[3], np.deg2rad(sim_params.LAUNCH_LATITUDE))
                r_t = c.R_EARTH + sim_params.TARGET_ORBITAL_ALTITUDE
                v_c = np.sqrt(c.MU_EARTH / r_t)

                bd = breakdown_direct_objective(result_opt)

                print("\n" + "="*60)
                print("PSO DIRECT-INSERTION OPTIMISATION RESULTS")
                print("="*60)
                print(f"\t* Objective J:\t\t\t\t{J_optimal:.6f}")
                print(f"\t* Insertion altitude:\t\t\t{h_f:.2f} km  "
                      f"(target {sim_params.TARGET_ORBITAL_ALTITUDE/1e3:.0f} km)")
                print(f"\t* Insertion velocity (inertial):\t{v_in:.2f} m/s  "
                      f"(circular {v_c:.2f})")
                print(f"\t* Insertion FPA (inertial):\t\t{np.rad2deg(g_in):.4f} deg  "
                      f"(target 0 deg)")
                print(f"\t* Reached circular velocity (MECO):\t{ra.LAST_DIRECT_MECO}")
                print(f"\t* Clean insertion (v,gamma,alt within tol):\t"
                      f"{ra.LAST_DIRECT_INSERTION_REACHED}")
                print(f"\n\t  J breakdown:")
                print(f"\t  J term (burn frac):     {bd['J']:.4f}  (burn {result_opt['t_burn']:.1f} s)")
                print(f"\t  Altitude penalty:       {bd['alt']:.4f}")
                print(f"\t  Velocity penalty:       {bd['vel']:.4f}")
                print(f"\t  FPA penalty:            {bd['fpa']:.4f}")

                print(f"\n\t  PSO optimal parameters:")
                print(f"\t  Pitch angle gamma_p:    {np.rad2deg(gamma_p_opt):.4f} deg")
                print(f"\t  Kick angle (γ_p-π/2):   {np.rad2deg(kick_angle_optimal):.4f}°")
                print(f"\t  Burn duration:          {result_opt['t_burn']:.2f} s "
                      f"({t_burn_pct_opt:.2f} % of T_max)")

                mf = data[4, -1]
                p2_remaining = max(0.0, mf - (r_specs.M_STRUCTURE_2 + r_specs.M_PAYLOAD))
                p2_used      = r_specs.M_PROP_2 - p2_remaining
                total_used   = r_specs.M_PROP_1 + p2_used
                print(f"\n\t  PROPELLANT USAGE:")
                print(f"\t  Total propellant used (S1+S2):  {total_used:.1f} kg")
                print(f"\t  Stage-2 propellant used:        {p2_used:.1f} kg "
                      f"({100.0 * p2_used / r_specs.M_PROP_2:.1f}% "
                      f"of {r_specs.M_PROP_2:.0f} kg)")
                print(f"\t  Stage-2 propellant remaining:   {p2_remaining:.1f} kg")

                # Mission event timeline for PSO direct insertion
                print("\n" + "="*60)
                print("MISSION EVENT TIMELINE")
                print("="*60)
                print(f"\t* T+{0.0:.2f}s\t\t\tLiftoff")
                if ra.time_kick_start is not None:
                    print(f"\t* T+{ra.time_kick_start:.2f}s\t\tInstantaneous pitch-over "
                          f"({np.rad2deg(kick_angle_optimal):.4f}°)")
                if ra.time_atmosphere_exit is not None:
                    print(f"\t* T+{ra.time_atmosphere_exit:.2f}s\t\tAtmosphere exit (65 km)")
                if ra.time_main_engine_cutoff is not None:
                    print(f"\t* T+{ra.time_main_engine_cutoff:.2f}s\t\tStage 1 engine cutoff (MECO)")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 3.0:.2f}s\t\tStage separation")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 8.0:.2f}s\t\tStage 2 ignition")
                    print(f"\t* T+{ra.time_main_engine_cutoff + 8.0:.2f}s\t\t{sim_params.GUIDANCE_MODE} guidance active")
                if ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL is not None:
                    print(f"\t* T+{ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL:.2f}s"
                          f"\t\tStage 2 cutoff / orbit insertion")
                print(f"\t* T+{time[-1]:.2f}s\t\t\tSimulation end (stable orbit)")

                a, e, r_apo, r_peri, T = ra.get_orbital_elements(sf[1], v_in, g_in)
                _print_final_orbital_elements(a, e, r_apo, r_peri, T, data)

                print("\n" + "="*60)
                print("PROPELLANT USAGE")
                print("="*60)
                print(f"\t* Optimal kick angle:\t\t\t{np.rad2deg(kick_angle_optimal):.4f} degrees")
                print(f"\t* Total propellant consumed:\t\t{total_used:.2f} kg")
                print(f"\t* Total delta-v:\t\t\t{delta_v:.2f} m/s  (direct insertion, no circularisation burn)")
                _print_propellant_losses()

                if sim_params.ENABLE_EARTH_ROTATION:
                    _print_inclination_analysis(
                        ra.LAST_ACHIEVED_INCLINATION_DEG,
                        beta_formula,
                        best_azimuth_override,
                        sim_params,
                    )

                print("\n" + "="*60)
                print("SIMULATION COMPLETE")
                print("="*60 + "\n")

            # Archived even on a crash: see the indirect branch above.
            if _simulation_failed:
                _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                             alpha_time_data, result=result_opt, J=J_optimal,
                             history=pso_history,
                             suite=_suite_channels(thrust_data, time_thrust,
                                                   alpha_data, alpha_time_data,
                                                   coriolis_mag_data,
                                                   centrifugal_mag_data,
                                                   pso_history),
                             wall_clock=_perf_counter() - _wall_started)
                return time, data, kick_angle_optimal

            # Fall through to the shared plotting block below.

        # =====================================================================
        # REFERENCE-TRACK PATH — no optimiser: peg_new or apollo flies the PMP
        # reference's plan (kick, arc-1 end state, coast length); see
        # reference_track_solver for each law's cutoff rule. Its branch must
        # exist: the else below catches every other value and would run the
        # apogee_check brute search instead.
        # =====================================================================
        elif _coast_method == 'reference_track':

            from Simulation.reference_track_solver import run_reference_track
            import Simulation.reference_track_solver as rts
            from Simulation.pso_coast_solver import (compute_coast_objective,
                                                     breakdown_coast_objective)

            (time, data, thrust_full, alpha_full, _t_ign, result_opt,
             coriolis_mag_data, centrifugal_mag_data) = run_reference_track(verbose=True)
            J_optimal = compute_coast_objective(result_opt)
            pso_history = None          # nothing is searched
            gamma_p_opt = rts.LAST_REFERENCE_TRACK["plan"]["gamma_p"]
            kick_angle_optimal = gamma_p_opt - np.pi / 2.0
            best_azimuth_override = None
            delta_v = 0.0               # direct insertion, no circularisation burn
            _simulation_failed = result_opt['crashed']

            thrust_data     = thrust_full
            time_thrust     = time
            alpha_data      = alpha_full
            alpha_time_data = time

            if not _simulation_failed:
                sf = result_opt['state_final']
                bd = breakdown_coast_objective(result_opt)
                schedule = rts.LAST_REFERENCE_TRACK["realised_schedule"]
                p2_remaining = max(0.0, sf[4] - (r_specs.M_STRUCTURE_2 + r_specs.M_PAYLOAD))
                print("\n" + "="*60)
                print("REFERENCE-TRACK RESULTS")
                print("="*60)
                print(f"\t* Objective J' (pso_coast's):\t\t{J_optimal:.4f}  "
                      f"[J {bd['J']:.4f}, alt {bd['alt']:.4f}, vel {bd['vel']:.4f}, "
                      f"fpa {bd['fpa']:.4f}]")
                print(f"\t* Realised schedule:\t\t\tcoast {schedule[0]:.2f} s, burn "
                      f"{schedule[1]:.2f} % of T_max, coast start {schedule[2]:.2f} %")
                print(f"\t* Stage-2 propellant remaining:\t\t{p2_remaining:.1f} kg")
                v_in, g_in = ra.get_inertial_state_components(
                    sf[1], sf[2], sf[3], np.deg2rad(sim_params.LAUNCH_LATITUDE))
                a, e, r_apo, r_peri, T = ra.get_orbital_elements(sf[1], v_in, g_in)
                _print_final_orbital_elements(a, e, r_apo, r_peri, T, data)
                _print_propellant_losses()
                print("\n" + "="*60)
                print("SIMULATION COMPLETE")
                print("="*60 + "\n")
            else:
                print("\n" + "!"*60)
                print("REFERENCE-TRACK SIMULATION CRASHED in "
                      + str(rts.LAST_REFERENCE_TRACK["crashed_in"]))
                print("!"*60 + "\n")
                # Archived even on a crash: see the indirect branch above.
                _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                             alpha_time_data, result=result_opt, J=J_optimal,
                             history=pso_history,
                             suite=_suite_channels(thrust_data, time_thrust,
                                                   alpha_data, alpha_time_data,
                                                   coriolis_mag_data,
                                                   centrifugal_mag_data,
                                                   pso_history),
                             wall_clock=_perf_counter() - _wall_started)
                return time, data, kick_angle_optimal

            # Fall through to the shared plotting block below.

        # =====================================================================
        # APOGEE-CHECK / BRUTE-FORCE DIRECT PATH — runs for every COAST_METHOD
        # except 'pso_coast', 'direct' and 'reference_track', handled above.
        # =====================================================================
        else:

            # apollo enforces vy=0 AND altitude=target AT burnout (t_go->0, a full
            # orbit-insertion endpoint); apogee_check instead cuts the burn at the
            # osculating apogee mid-ascent while vy is still large, so no kick angle
            # produces a valid apogee match (every grid point returns the propellant
            # sentinel). Fail fast with guidance instead of a doomed 1000-pt search.
            if sim_params.GUIDANCE_MODE == "apollo":
                raise ValueError(
                    "GUIDANCE_MODE='apollo' is incompatible with COAST_METHOD="
                    "'apogee_check': apollo enforces vy=0 and altitude=target at "
                    "burnout (full orbit insertion), but apogee_check cuts the burn "
                    "at the osculating apogee mid-ascent. Use COAST_METHOD='direct' "
                    "or 'pso_coast' with apollo, or GUIDANCE_MODE='peg_new' with "
                    "apogee_check.")

            # Determine kick angle (either from optimization or pre-set optimal value)
            if sim_params.GUIDANCE_MODE == "cpr":
                # CPR has no kick maneuver — no optimisation needed
                kick_angle_optimal = 0.0
                print("\n" + "="*60)
                print("CPR GUIDANCE — NO KICK ANGLE OPTIMISATION")
                print("="*60)
            elif sim_params.RUN_FAST:
                print("\n" + "="*60)
                print("FAST RUN MODE")
                print("="*60)
                kick_angle_optimal = sim_params.OPTIMAL_KICK_ANGLES.get(sim_params.GUIDANCE_MODE, sim_params.INITIAL_KICK_ANGLE)
                print(f"\nUsing pre-determined optimal kick angle: {np.rad2deg(kick_angle_optimal):.4f} degrees")
                print("(Skipping optimization)")
            else:
                # Suppress event prints during optimization to reduce noise
                _events_print_saved = sim_params.EVENTS_PRINT
                sim_params.EVENTS_PRINT = False

                # Find optimal kick angle through optimization
                kick_angle_optimal = solver.find_initial_kick_angle_coast_single_burn()

                # Restore event prints for the full simulation
                sim_params.EVENTS_PRINT = _events_print_saved

                print("\n" + "="*60)
                print("OPTIMIZATION RESULTS")
                print("="*60)
                print(f"\nOptimal kick angle: {np.rad2deg(kick_angle_optimal):.4f} degrees")

            # ---- Iterative azimuth sweep (Option 3) ----
            best_azimuth_override = None
            if sim_params.ENABLE_EARTH_ROTATION and sim_params.AZIMUTH_INCLINATION_MODE == "iterative":
                best_azimuth_override = _iterative_azimuth_sweep(kick_angle_optimal, beta_formula)

            # Run full simulation with optimal parameters
            print("\n" + "="*60)
            print("RUNNING FULL TRAJECTORY SIMULATION")
            print("="*60 + "\n")

            ra.SINGLE_BURN_FULL_SIMULATION = True
            time, data, alt_stopped, delta_v, m_propellant_total, thrust_data, time_thrust, alpha_data, alpha_time_data, coriolis_mag_data, centrifugal_mag_data = ra.run(kick_angle_optimal, azimuth_override=best_azimuth_override)

            # Latitude is derived, not integrated: add the row the plot suite
            # reads (data[5]), exactly as the PSO solvers do for their own output.
            data = ra.append_latitude_row(data)

            _simulation_failed = False

            if ra.CRASH_DETECTED:
                print("\n" + "!"*60)
                print("SIMULATION FAILED — GROUND IMPACT")
                print("!"*60)
                print(f"\t* Ground impact at:\t\t\tT+{ra.CRASH_TIME:.2f} s")
                print(f"\t* Earth Rotation: {'ON' if sim_params.ENABLE_EARTH_ROTATION else 'OFF'}"
                      f",  Pseudo-forces: {'ON' if sim_params.INCLUDE_PSEUDO_FORCES else 'OFF'}")
                print("!"*60 + "\n")
                _simulation_failed = True

            # Check for failed simulation (sentinel value means no valid trajectory was found).
            if (not _simulation_failed
                    and m_propellant_total is not None and m_propellant_total >= 9999999.0):
                print("\n" + "!"*60)
                print("OPTIMISATION FAILED — NO VALID TRAJECTORY FOUND")
                print("!"*60)
                print("No kick angle in the search range produces a valid orbit.")
                print(f"  ALPHA_LOWEST  = {np.rad2deg(sim_params.ALPHA_LOWEST):.2f}°")
                print(f"  ALPHA_HIGHEST = {np.rad2deg(sim_params.ALPHA_HIGHEST):.2f}°")
                print("Expand the kick-angle range or check guidance mode / target altitude.")
                print("!"*60 + "\n")
                _simulation_failed = True

            # apogee_check runs no swarm and so returns no solver result dict.
            # Synthesise the same shape the PSO paths produce, from the final
            # state, so that one collector serves every architecture -- exactly
            # what run_results_matrix._dispatch does for this branch. delta_v
            # here is the impulsive circularisation burn, which is NOT part of
            # the integrated trajectory and so has to be recorded separately for
            # the budget residual to mean anything.
            # state_final_inertial mirrors the state_already_inertial guard a
            # few lines below, which has always protected the PRINTED orbit but
            # not the ARCHIVED one: SINGLE_BURN_FULL_SIMULATION is True on this
            # branch, so data[:, -1] is post-circularisation and already in the
            # inertial frame, and Archive/run_record converted it a second time.
            # The "rotating" coast hands back its insertion state: its last
            # sample, 1000 s on, is a rotating-frame state far downrange.
            state_insertion = (np.asarray(data)[:, -1] if ra.STATE_INSERTION is None
                               else np.asarray(ra.STATE_INSERTION))
            result_opt = {
                'crashed': bool(_simulation_failed),
                'state_final': state_insertion,
                'circularisation_dv': float(delta_v),
                'state_final_inertial': bool(ra.FINAL_STATE_INERTIAL),
            }

            if not _simulation_failed:
                # Calculate final orbital elements
                r_final = state_insertion[1]
                v_final = state_insertion[2]
                gamma_final = state_insertion[3]
                # The "inertial" apogee-check coast converts at SECO, so its final
                # state is already inertial; the "rotating" one is not. run() says which.
                state_already_inertial = bool(ra.FINAL_STATE_INERTIAL)

                if not state_already_inertial:
                    v_final, gamma_final = ra.get_inertial_state_components(r_final, v_final, gamma_final, np.deg2rad(sim_params.LAUNCH_LATITUDE))

                a, e, r_apo, r_peri, T = ra.get_orbital_elements(r_final, v_final, gamma_final)

                print("\n" + "="*60)
                print("MISSION EVENT TIMELINE")
                print("="*60)

                print(f"\t* T+{0.0:.2f}s\t\t\tLiftoff")

                if ra.time_kick_start is not None:
                    print(f"\t* T+{ra.time_kick_start:.2f}s\t\tInstantaneous pitch-over "
                          f"({np.rad2deg(kick_angle_optimal):.4f}°)")

                if ra.time_atmosphere_exit is not None:
                    print(f"\t* T+{ra.time_atmosphere_exit:.2f}s\t\tAtmosphere exit (65 km)")
                if ra.time_guidance_start is not None and sim_params.GUIDANCE_MODE != "gravity_turn":
                    guidance_activation_msg = {
                        "linear_tangent": "Linear tangent steering",
                        "bilinear_tangent": "Bilinear tangent steering",
                        "apollo": "Apollo polynomial guidance"
                    }.get(sim_params.GUIDANCE_MODE, "Guidance")
                    print(f"\t* T+{ra.time_guidance_start:.2f}s\t\t{guidance_activation_msg} activation")

                if ra.time_main_engine_cutoff is not None:
                    print(f"\t* T+{ra.time_main_engine_cutoff:.2f}s\t\tStage 1 engine cutoff (MECO)")
                    stage_sep_time = ra.time_main_engine_cutoff + 3.0
                    print(f"\t* T+{stage_sep_time:.2f}s\t\tStage separation")
                    stage2_ignition_time = ra.time_main_engine_cutoff + 8.0
                    print(f"\t* T+{stage2_ignition_time:.2f}s\t\tStage 2 ignition")

                if ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL is not None:
                    print(f"\t* T+{ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL:.2f}s\t\tStage 2 cutoff (SECO)")
                    print(f"\t* T+{ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL:.2f}s\t\tCoast phase to apogee begins")

                    time_insertion = None
                    velocity_full = data[2]
                    for i in range(1, len(velocity_full)):
                        if time[i] > ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL:
                            velocity_jump = velocity_full[i] - velocity_full[i-1]
                            time_diff = time[i] - time[i-1]
                            if time_diff > 0:
                                accel = velocity_jump / time_diff
                                if accel > 100.0:
                                    time_insertion = time[i]
                                    break

                    if time_insertion is not None:
                        print(f"\t* T+{time_insertion:.2f}s\t\t\tOrbit insertion (circularization burn)")

                print(f"\t* T+{time[-1]:.2f}s\t\t\tSimulation end (stable orbit)")

                _print_final_orbital_elements(a, e, r_apo, r_peri, T, data)

                print("\n" + "="*60)
                print("PROPELLANT USAGE")
                print("="*60)
                print(f"\t* Optimal kick angle:\t\t\t{np.rad2deg(kick_angle_optimal):.4f} degrees")
                print(f"\t* Total propellant consumed:\t\t{m_propellant_total:.2f} kg")
                print(f"\t* Total delta-v:\t\t\t{delta_v:.2f} m/s")
                _print_propellant_losses()

                if sim_params.ENABLE_EARTH_ROTATION:
                    _print_inclination_analysis(
                        ra.LAST_ACHIEVED_INCLINATION_DEG,
                        beta_formula,
                        best_azimuth_override,
                        sim_params,
                    )

                print("\n" + "="*60)
                print("SIMULATION COMPLETE")
                print("="*60 + "\n")
    
    _suite = _suite_channels(thrust_data, time_thrust, alpha_data,
                             alpha_time_data, coriolis_mag_data,
                             centrifugal_mag_data, pso_history)

    # Archive first, and independently of PLOT_SUITE: the run is worth more than
    # the figures drawn from it, and PLOT_SUITE='none' -- what a long solve
    # should be run under -- used to mean nothing was kept at all.
    _run_id = _archive_run(time, data, thrust_data, time_thrust, alpha_data,
                           alpha_time_data, result=result_opt, J=J_optimal,
                           history=pso_history, extra=None, suite=_suite,
                           wall_clock=_perf_counter() - _wall_started)

    # Plot the results
    print("Generating new plot suite...")

    _emit_plots(
        time,
        data,
        thrust_data,
        time_thrust,
        alpha_data,
        alpha_time_data,
        run_id=_run_id,
        pseudo_forces_note=_pf_note,
        **{k: v for k, v in _suite.items()
           if k not in ('thrust_data', 'time_thrust',
                        'alpha_data', 'alpha_time_data')}
    )

    print("\nAll plots generated.")
    return time, data, kick_angle_optimal


if __name__ == "__main__":
    execute()
    # Single blocking call: shows all generated figures at once and keeps them
    # open until the user closes them, without the busy-redraw flicker that a
    # plt.pause() keep-alive loop produces.
    plt.show()
