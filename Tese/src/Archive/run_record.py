"""What one flown trajectory is reduced to: a scalar row, a channel set, a manifest.

This is the single implementation of collection, shared by ``main.py`` and
``run_results_matrix.py``. It used to live inside the harness, where the row
builder read ``case['section']`` and ``case['factor']`` directly and so could not
be called by anything that was not a matrix case; those two are now the optional
``tags`` argument and everything else is unchanged.

Three products, in increasing order of how much they know:

``channels``   the arrays a figure needs and the row cannot hold.
``collect_row`` the scalars the results table is built from.
``manifest``   what produced them -- every configuration value, the vehicle, the
               git commit, the wall clock. A trajectory with no record of its
               configuration cannot be compared against another six months later,
               which is the whole point of keeping it.
"""

import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

# Bumped when the meaning of a stored key changes, not when a key is added --
# the loaders all treat an absent key as absent rather than as an error, so
# additions are backward compatible by construction.
SCHEMA = 1

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


# =========================================================================
#  Identity
# =========================================================================

def architecture(sim_params):
    """The dispatch level actually in force, in main.py's precedence order."""
    if sim_params.MULTI_GUIDANCE_ENABLED:
        return "segmented"
    if sim_params.GUIDANCE_MODE == "indirect_pmp":
        return "indirect_pmp"
    return sim_params.COAST_METHOD


def powered_arc_ends_in_rotating_frame(arch, sim_params=None):
    """Whether the delta-v budget window closes on a rotating-frame sample.

    ``dv_achieved`` is ``v[-1] - v[0]`` over the powered arc, so which FRAME
    that endpoint sits in decides what the number means. Every architecture
    that propagates a post-SECO coast has had its state converted to the
    inertial frame by then, and the budget window --
    ``searchsorted(t_seco, 'right')`` -- lands on a converted sample, so their
    dv_achieved is already inertial and must be left alone.

    ``indirect_pmp`` carries no post-SECO arc -- its ``t_seco`` is the end of
    its planned sequence, i.e. the last integrated sample -- so its window ends
    on that sample, still rotating. Its dv_achieved
    came out 440.77 m/s short -- the whole of omega*r*cos(lat_launch) at the
    insertion radius -- and the residual absorbed it, reporting +312 m/s where
    every other case sits near -128. That number was being read as evidence
    about the missing pseudo-forces rather than as the frame bookkeeping it is.

    Keyed on the architecture rather than sniffed from the data: the obvious
    test -- "is v[-1] near circular speed?" -- would silently flip on any case
    that inserts off-target, which is exactly when the budget matters most.

    ``apogee_check`` under APOGEE_CHECK_COAST_FRAME = "rotating" is the same:
    its coast is never converted, so the window ends on a rotating sample -- the
    insertion state after the impulse at apoapsis (``apogee_impulse_index``).
    """
    if arch == "apogee_check" and sim_params is not None:
        return getattr(sim_params, "APOGEE_CHECK_COAST_FRAME", "inertial") == "rotating"
    return arch == "indirect_pmp"


def apogee_impulse_index(arch, time_a):
    """Index of the apogee check's apoapsis sample before its impulse, or None.

    The "rotating" coast archives the impulse as one instant held twice: the
    coast's apoapsis state, then the insertion state after the burn
    (``ra._finish_single_burn_rotating``). Its budget window runs to that pair
    so that the coast to apogee, a coast like every other architecture's, falls
    inside it; ending at SECO left out the coast's gravity loss (1 180 against
    about 1 580 m/s) and evaluated the gain at a radius the window never reached
    (T27, C16). None for any other architecture, and for the "inertial" coast,
    whose budget still ends at SECO.
    """
    from Simulation import rocket_ascent as ra

    if arch != "apogee_check" or ra.TIME_CIRCULARISATION is None or ra.FINAL_STATE_INERTIAL:
        return None
    i = int(np.searchsorted(time_a, ra.TIME_CIRCULARISATION))
    if i + 1 >= len(time_a) or time_a[i + 1] != time_a[i]:
        return None
    return i


def _add_apogee_impulse(budget, data, i):
    """Add the impulse between samples ``i`` and ``i + 1`` to a budget, in place.

    An impulse has no gravity, drag or pressure loss. Its ideal delta-v is its
    magnitude; a retro-burn points the thrust against the velocity, alpha = 180
    deg, so it also pays twice its magnitude as steering loss, as the steering
    integral T/m (1 - cos alpha) would.
    """
    dv = float(data[2, i + 1] - data[2, i])
    retro = abs(dv) - dv
    budget['dv_ideal'] += abs(dv)
    budget['dv_steering'] += retro
    budget['dv_losses'] += retro
    budget['dv_achieved'] += dv
    budget['residual'] = (budget['dv_ideal'] - budget['dv_losses'] + budget['dv_gain']
                          - budget['dv_achieved'])


def _correct_dv_achieved_frame(row, sim_params, data, idx):
    """Put ``dv_achieved`` in the inertial frame where the budget left it rotating.

    Applied in place, and idempotent: it fires only while the recorded
    dv_achieved still matches the raw rotating-frame difference, so re-running
    it over an already-corrected archive is a no-op. ``residual`` absorbs the
    same shift with the opposite sign, keeping the budget identity closed.
    """
    from Simulation import rocket_ascent as ra

    if not powered_arc_ends_in_rotating_frame(row.get('architecture'), sim_params):
        return
    # With the rotation off there is no rotating/inertial distinction to fix.
    if not sim_params.ENABLE_EARTH_ROTATION:
        return
    if row.get('dv_achieved') is None or row.get('residual') is None:
        return

    v_start, v_end = float(data[2, 0]), float(data[2, idx - 1])
    if abs(row['dv_achieved'] - (v_end - v_start)) > 1e-3:
        return                                    # already corrected

    v_inertial, _gamma = ra.get_inertial_state_components(
        float(data[1, idx - 1]), v_end, float(data[3, idx - 1]),
        np.deg2rad(sim_params.LAUNCH_LATITUDE))
    corrected = v_inertial - v_start
    row['residual'] = round(row['residual'] + row['dv_achieved'] - corrected, 3)
    row['dv_achieved'] = round(corrected, 3)


def guidance_label(sim_params, extra):
    """What actually flew, which is not always GUIDANCE_MODE.

    Under MULTI_GUIDANCE_ENABLED the dispatcher ignores GUIDANCE_MODE outright,
    so recording it would label the segmented cases with whatever happens to be
    left in simulation_parameters.py -- indirect_pmp, as it stands -- in exactly
    the table Section 6.7 is built from.
    """
    if not sim_params.MULTI_GUIDANCE_ENABLED:
        return sim_params.GUIDANCE_MODE
    laws = (extra or {}).get('segment_laws')
    return " -> ".join(laws) if laws else "segmented"


# PSO budget attribute names per architecture, so the cost table of Section 6.7
# reports the evaluations spent and not only the wall clock. apogee_check runs
# no swarm and therefore has none.
_PSO_BUDGET_ATTRS = {
    'indirect_pmp': ('PSO_N_PARTICLES', 'PSO_MAX_GENERATIONS'),
    'pso_coast': ('PSO_COAST_N_PARTICLES', 'PSO_COAST_MAX_GENERATIONS'),
    'direct': ('PSO_DIRECT_N_PARTICLES', 'PSO_DIRECT_MAX_GENERATIONS'),
    'segmented': ('PSO_MG_N_PARTICLES', 'PSO_MG_MAX_GENERATIONS'),
}


def n_evaluations(sim_params, extra=None):
    """The trajectories this run's search evaluated: the swarm budget the
    architecture was given, as function evaluations.

    The direct architecture's grid_brent optimiser has no budget to multiply out;
    it reports the trajectories it actually flew, and so does the apogee check's
    brute grid. A dispatcher that knows better says so in
    ``extra['n_evaluations']``: a stored extremal re-flown is one flight,
    whatever budget the configuration names."""
    if extra and extra.get('n_evaluations') is not None:
        return int(extra['n_evaluations'])
    if architecture(sim_params) == 'apogee_check':
        from Simulation import solver
        return (solver.LAST_N_EVALUATIONS if solver.LAST_N_EVALUATIONS is not None
                else solver.BRUTE_GRID_POINTS)
    if (architecture(sim_params) == 'direct'
            and getattr(sim_params, 'DIRECT_OPTIMIZER', 'pso') == 'grid_brent'):
        from Simulation import direct_pso_solver as dps
        return dps.LAST_DIRECT_N_EVALUATIONS
    attrs = _PSO_BUDGET_ATTRS.get(architecture(sim_params))
    if attrs is None:
        return None
    return int(getattr(sim_params, attrs[0]) * getattr(sim_params, attrs[1]))


def as_float(value):
    """None-preserving float, for event times that may never have been set."""
    return None if value is None else float(value)


def nan(value):
    """npz has no None, so an event that never happened is stored as NaN."""
    return float('nan') if value is None else float(value)


# =========================================================================
#  Channels -- the arrays a figure needs and the row cannot hold
# =========================================================================

# The plot-suite channels, as ``main.py`` names them when it calls _emit_plots,
# mapped to the npz keys they are stored under. These are kept on whatever grid
# the architecture produced them on -- ODE-call cadence on the legacy path, the
# dense state grid on the PSO paths -- because that is what makes the twenty-plot
# suite replayable from an archive rather than only redrawable in approximation.
SUITE_KEYS = {
    'thrust_data': 'suite_thrust',
    'time_thrust': 'suite_time_thrust',
    'alpha_data': 'suite_alpha',
    'alpha_time_data': 'suite_alpha_time',
    'coriolis_mag_data': 'suite_coriolis',
    'centrifugal_mag_data': 'suite_centrifugal',
    'tgo_data': 'suite_tgo',
    'tgo_time_data': 'suite_tgo_time',
    'theta_data': 'suite_theta',
    'theta_time_data': 'suite_theta_time',
    'cross_heading_counter_force_data': 'suite_cross_force',
    'cross_heading_accel_data': 'suite_cross_accel',
}

# The reverse map, for replay: npz key -> the keyword run_new_plot_suite expects.
REPLAY_KEYS = {v: k for k, v in SUITE_KEYS.items()}

# Which time axis the suite plots each channel against. FIVE channels share
# ``time_thrust``, which is the trap: a channel and its axis can arrive from
# different grids and nothing notices until a replay months later dies on
# "x and y must have same first dimension". The archive reconciles them at write
# time instead, because that is the only moment both grids are still in hand.
SUITE_AXIS = {
    'thrust_data': 'time_thrust',
    'coriolis_mag_data': 'time_thrust',
    'centrifugal_mag_data': 'time_thrust',
    'cross_heading_counter_force_data': 'time_thrust',
    'cross_heading_accel_data': 'time_thrust',
    'alpha_data': 'alpha_time_data',
    'theta_data': 'theta_time_data',
    'tgo_data': 'tgo_time_data',
}


def _list_or_none(seq):
    """A history global as an array, or None when the run never appended to it."""
    if seq is None:
        return None
    arr = np.asarray(seq)
    return arr if arr.size else None


def _default_suite(sim_params, time_a, thrust, alpha, coriolis=None,
                   centrifugal=None):
    """The replay set as the architecture left it in the rocket_ascent globals.

    Every solver writes the full-flight theta / t_go / cross-heading channels
    back into those globals for main.py's plot block, so reading them here gives
    one collection path for all five architectures instead of five. A caller
    that has already massaged a channel onto the output grid passes it in and
    overrides what is found here.

    The results matrix passes nothing, so this is also what makes a batch case
    replayable: without a default the pseudo-force panel of the twenty-plot
    suite would simply be missing from every archive the harness writes.
    """
    from Simulation import rocket_ascent as ra

    suite = {
        'thrust_data': None if thrust is None else np.asarray(thrust, dtype=float),
        'time_thrust': None if thrust is None else np.asarray(time_a, dtype=float),
        'alpha_data': None if alpha is None else np.asarray(alpha, dtype=float),
        'alpha_time_data': None if alpha is None else np.asarray(time_a, dtype=float),
        'coriolis_mag_data': coriolis,
        'centrifugal_mag_data': centrifugal,
        'theta_data': _list_or_none(ra.theta_history),
        'theta_time_data': _list_or_none(ra.theta_time_history),
        'tgo_data': _list_or_none(ra.tgo_history),
        'tgo_time_data': _list_or_none(ra.tgo_time_history),
    }
    if sim_params.COMPUTE_CROSS_HEADING_COUNTER_FORCE:
        suite['cross_heading_counter_force_data'] = _list_or_none(
            ra.cross_heading_counter_force_history)
        suite['cross_heading_accel_data'] = _list_or_none(
            ra.cross_heading_accel_history)
    return suite


def _reconcile_suite(merged, time_a, grid_fallbacks):
    """Make every replay channel agree in length with the axis it is plotted on.

    The legacy suite plots thrust, both pseudo-force magnitudes and both
    cross-heading channels against one shared ``time_thrust``. Nothing upstream
    guarantees they came from the same grid: the results-matrix worker hands
    back thrust already interpolated onto the state grid while the cross-heading
    history is still at ODE-call cadence, so an apogee_check archive used to
    store a 2528-sample channel against a 40686-sample axis. It wrote and loaded
    perfectly and only failed at replay, which is the worst possible time to
    find out -- the run is long gone by then.

    Write time is the one moment both grids are in hand, so the fix belongs
    here. A mismatched channel is replaced by its state-grid equivalent where
    one exists, and dropped with a note where it does not. Dropping loses a
    panel; keeping would lose the whole replay.
    """
    for channel, axis_name in SUITE_AXIS.items():
        values = merged.get(channel)
        axis = merged.get(axis_name)
        if values is None or axis is None:
            continue
        if len(np.asarray(values)) == len(np.asarray(axis)):
            continue
        fallback = grid_fallbacks.get(channel)
        if (fallback is not None
                and len(np.asarray(fallback)) == len(np.asarray(axis))):
            merged[channel] = fallback
        else:
            merged[channel] = None
            print("  [archive] %s (%d samples) does not fit %s (%d); not stored"
                  % (channel, len(np.asarray(values)), axis_name,
                     len(np.asarray(axis))))


def channels(sim_params, time_a, data, extra, history,
             thrust=None, alpha=None, suite=None):
    """The per-run arrays the chapter figures need and the scalar row cannot hold.

    Everything here is either a solver global that dies with this subprocess or
    a quantity recomputable only under an exactly reconstructed configuration.
    A compressed archive runs from under 1 MB to about 15 MB, the spread being
    the trajectory length rather than the channel count -- an apogee_check run
    sampled at TIME_STEP over a 3000 s propagation is 300k samples on its own.
    Against a run measured in tens of minutes that is not a trade worth
    offering: not saving it costs the run again.
    """
    from Simulation import rocket_ascent as ra

    data = np.asarray(data)
    time_a = np.asarray(time_a, dtype=float)

    # Pseudo-force diagnostics, recomputed on the output grid rather than
    # spliced from ODE-call history, which is on no particular grid. The helper
    # gates on the same predicate the EOM uses, so an architecture that flew
    # without these terms -- indirect_pmp -- gets zeros rather than values that
    # were never applied. PROPAGATING_IN_INERTIAL_FRAME is left set by the final
    # ballistic coast and would zero the whole grid, so it is cleared for the
    # recomputation exactly as pso_coast_solver does.
    saved_frame_flag = ra.PROPAGATING_IN_INERTIAL_FRAME
    ra.PROPAGATING_IN_INERTIAL_FRAME = False
    try:
        cross_force, cross_accel, coriolis, centrifugal = \
            ra.pseudo_force_channels_on_grid(time_a, data[:5])
    finally:
        ra.PROPAGATING_IN_INERTIAL_FRAME = saved_frame_flag

    out = {
        'coriolis': coriolis,
        'centrifugal': centrifugal,
        'cross_heading_accel': cross_accel,
        # Arc boundaries, for the stage and coast markers on every time-axis
        # figure in the chapter.
        't_meco': np.array(nan(ra.time_main_engine_cutoff)),
        't_seco': np.array(nan(ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL)),
        't_coast_start': np.array(nan(ra.PSO_COAST_ARC2_START_TIME)),
        't_guidance_start': np.array(nan(ra.time_guidance_start)),
        # Two more the harness never captured and main.py prints in its event
        # timeline, so an archived run can reproduce that timeline as well.
        't_kick_start': np.array(nan(ra.time_kick_start)),
        't_atmosphere_exit': np.array(nan(ra.time_atmosphere_exit)),
    }

    # The convergence history, which the row reduces to three scalars. The full
    # curve is what shows a solve converged rather than merely stopped, and it
    # is discarded the moment this interpreter exits.
    if isinstance(history, dict) and len(history.get('gbest', [])):
        out['pso_gen'] = np.asarray(history['gen'], dtype=float)
        out['pso_gbest'] = np.asarray(history['gbest'], dtype=float)

    # The replay set, on its native grids -- minus whatever is bit-identical to
    # an array already being stored. On the PSO architectures the solvers hand
    # back thrust, alpha and the pseudo-force channels already on the state
    # grid, so six of the twelve would otherwise be exact duplicates and a
    # gravity-turn archive would be twice the size for nothing. What is dropped
    # is recorded in suite_aliases, so replay substitutes the original rather
    # than guessing, and an archive stays self-describing.
    merged = _default_suite(sim_params, time_a, thrust, alpha,
                            coriolis=coriolis, centrifugal=centrifugal)
    merged.update({k: v for k, v in (suite or {}).items() if v is not None})
    _reconcile_suite(merged, time_a, grid_fallbacks={
        'cross_heading_counter_force_data': cross_force,
        'cross_heading_accel_data': cross_accel,
        'coriolis_mag_data': coriolis,
        'centrifugal_mag_data': centrifugal,
    })
    duplicate_of = {
        'suite_thrust': ('thrust', None if thrust is None else np.asarray(thrust)),
        'suite_time_thrust': ('time', time_a),
        'suite_alpha': ('alpha', None if alpha is None else np.asarray(alpha)),
        'suite_alpha_time': ('time', time_a),
        'suite_coriolis': ('coriolis', coriolis),
        'suite_centrifugal': ('centrifugal', centrifugal),
        'suite_cross_accel': ('cross_heading_accel', cross_accel),
        'suite_theta_time': ('time', time_a),
        'suite_tgo_time': ('time', time_a),
    }
    aliases = []
    for kwarg, key in SUITE_KEYS.items():
        value = merged.get(kwarg)
        if value is None:
            continue
        value = np.asarray(value)
        target, reference = duplicate_of.get(key, (None, None))
        if reference is not None and np.array_equal(value, reference):
            aliases.append("%s=%s" % (key, target))
            continue
        out[key] = value
    if aliases:
        out['suite_aliases'] = np.array(sorted(aliases))
    freeze = (suite or {}).get('apollo_freeze_threshold')
    if freeze is None and sim_params.GUIDANCE_MODE == "apollo":
        freeze = getattr(sim_params, "APOLLO_FREEZE_THRESHOLD", None)
    if freeze is not None:
        out['apollo_freeze_threshold'] = np.array(float(freeze))

    out.update({k: np.asarray(v) for k, v in (extra or {}).items()})
    return out


# =========================================================================
#  The scalar row
# =========================================================================

def objective_terms(sim_params, result):
    """The solver's own decomposition of J' into its weighted terms.

    J' on its own cannot say whether a case is reporting COST or CONSTRAINT
    VIOLATION, and the two are not comparable. Measured on the Section 6.2 set:
    gt_baseline's 0.783 is 100% burn time with all three miss terms at zero,
    while gt_direct's 64.836 is 98.9% altitude miss over a burn-time term of
    0.736 -- a SHORTER burn than gt_baseline's. Ranking those two by J' would
    rank a cost against a penalty and call the cheaper trajectory 83x worse.

    Each architecture's own breakdown function is called rather than the weights
    being re-applied here, so this cannot drift from what the swarm actually
    minimised. Returns None where there is no J' to decompose: apogee_check runs
    no swarm, and the result dict synthesised for it carries none of the timing
    keys the breakdowns read.
    """
    if result is None or result.get('crashed') or result.get('state_final') is None:
        return None
    arch = architecture(sim_params)
    try:
        if arch in ("pso_coast", "segmented"):
            # segmented minimises compute_coast_objective and builds a result
            # dict with the t_f / t_cf the coast breakdown reads.
            from Simulation.pso_coast_solver import breakdown_coast_objective as fn
        elif arch == "direct":
            from Simulation.direct_pso_solver import breakdown_direct_objective as fn
        elif arch == "indirect_pmp":
            from Simulation.indirect_pso_solver import breakdown_objective as fn
        else:
            return None
        return {k: float(v) for k, v in fn(result).items()}
    except Exception:                     # noqa: BLE001 -- optional detail, never fatal
        return None


def _trim_columns(sim_params, sf, v_in, g_in, prop_remaining):
    """``trim_*`` columns: the two apsidal burns that would circularise the orbit.

    Priced only when the insertion altitude and flight-path angle are inside the
    DIRECT_INSERTION_* tolerances, since a burn at an apsis can fix the speed but
    not a miss in position. The burns fly the Stage-2 engine from the insertion
    mass, which is the state's own (state_final[4]).
    """
    from Auxiliary import constants as c
    from Auxiliary import orbit_trim
    from Auxiliary import rocket_specs as r_specs

    r_target = c.R_EARTH + float(sim_params.TARGET_ORBITAL_ALTITUDE)
    ok = orbit_trim.in_position(
        float(sf[1]), g_in, r_target,
        float(sim_params.DIRECT_INSERTION_ALTITUDE_TOL_KM) * 1e3,
        np.deg2rad(float(sim_params.DIRECT_INSERTION_FPA_TOL_DEG)))
    cols = {'trim_in_position': ok}
    if not ok:
        return cols
    trim = orbit_trim.apsidal_trim(float(sf[1]), v_in, g_in, float(sf[4]),
                                   r_target, r_specs.ISP_2, r_specs.F_THRUST_2)
    cols.update({'trim_' + k: v for k, v in trim.items()})
    if trim['status'] == 'ok':
        cols['trim_prop_remaining_after_kg'] = prop_remaining - trim['prop_total_kg']
        cols['trim_prop_sufficient'] = bool(cols['trim_prop_remaining_after_kg'] >= 0.0)
    return cols


def collect_row(name, sim_params, time_a, data, thrust, alpha, result, J,
                history, wall_clock, extra, tags=None):
    """Reduce one trajectory to the scalars the results table needs.

    ``tags`` is whatever the caller wants recorded alongside the run and cannot
    be derived from the configuration -- the results matrix passes its section
    and factor there. It used to be read straight off the matrix case, which is
    what stopped anything but the harness from calling this.
    """
    from Auxiliary import constants as c
    from Auxiliary import losses as loss_mod
    from Auxiliary import rocket_specs as r_specs
    from Simulation import rocket_ascent as ra

    row = {'case': name}
    row.update(tags or {})
    row.update({
        'architecture': architecture(sim_params),
        'guidance_mode': guidance_label(sim_params, extra),
        'include_drag': bool(sim_params.INCLUDE_DRAG),
        'earth_rotation': bool(sim_params.ENABLE_EARTH_ROTATION),
        # Both halves of the nozzle model, recorded because the pressure loss is
        # only defined under "pressure" and the figures must be able to say so
        # rather than plotting a zero that looks like a measurement.
        'kick_profile_mode': str(sim_params.KICK_PROFILE_MODE),
        'isp_1_mode': str(sim_params.ISP_1_MODE),
        'thrust_1_mode': str(sim_params.THRUST_1_MODE),
        # The mission the case was aiming at, so a figure can draw the target
        # without importing the configuration the run was flown under.
        'target_alt_km': float(sim_params.TARGET_ORBITAL_ALTITUDE) / 1e3,
        'pseudo_forces_requested': bool(sim_params.INCLUDE_PSEUDO_FORCES),
        # What the trajectory actually flew, which is not the same thing:
        # indirect_pmp is exempt and flies pseudo-force-free whatever the config
        # says, and a case with the rotation switched off carries no pseudo-
        # forces however willing its architecture was. The budget residual is
        # only interpretable against this column.
        #
        # This must mirror ra._pseudo_forces_active(), which is the gate the EOM
        # actually consults -- MINUS its PROPAGATING_IN_INERTIAL_FRAME term.
        # That term is a transient phase state (true only on the final ballistic
        # coast, once the state has been converted to the inertial frame), so
        # reading it here would report whichever phase happened to be current
        # when the run ended rather than a property of the run. Reading only
        # _PSEUDO_FORCES_THIS_RUN, as this line used to, reported the
        # architecture's willingness and labelled gt_norot -- the one case whose
        # entire purpose is having the rotation off -- as having flown them.
        # Under indirect_pmp True means Stage 1 carried them
        # (INDIRECT_PMP_STAGE1_PSEUDO_FORCES) and, under the default
        # INDIRECT_PMP_STAGE2_FRAME = "rotating_pseudo_forces", so did Stage 2 --
        # the same force model as a pso_coast case. Under the "inertial" form
        # Stage 2 was propagated in the inertial frame, where the terms do not
        # exist, with the rotation credit of the frame transform; the manifest's
        # config records which, and force_model_note in Plots/results_figures/
        # _data.py reads it to say what is left different from a pso_coast case.
        'pseudo_forces_flown': bool(sim_params.ENABLE_EARTH_ROTATION
                                    and sim_params.INCLUDE_PSEUDO_FORCES
                                    and ra._PSEUDO_FORCES_THIS_RUN),
        # apogee_check inserts with an impulsive circularisation burn that is not
        # part of the integrated trajectory, so its dv_achieved excludes it and
        # its residual cannot be compared with the direct-insertion paths.
        'circularisation_dv': float(result.get('circularisation_dv', 0.0)),
        'wall_clock_s': round(wall_clock, 1),
        'n_evaluations': n_evaluations(sim_params, extra),
        't_meco': as_float(ra.time_main_engine_cutoff),
        't_seco': as_float(ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL),
        'J_prime': None if J is None else float(J),
        'crashed': bool(result.get('crashed', False)),
    })
    # The cost of a search that ran outside this run -- a stored extremal's
    # swarm and refinement -- beside the cost of the run itself.
    row.update({k: v for k, v in (extra or {}).items() if k.startswith('search_')})

    if row['crashed'] or result.get('state_final') is None:
        return row

    sf = np.asarray(result['state_final'], dtype=float)
    data = np.asarray(data)
    time_a = np.asarray(time_a, dtype=float)

    row['insertion_alt_km'] = float((sf[1] - c.R_EARTH) / 1e3)
    row['insertion_v_ms'] = float(sf[2])
    row['insertion_fpa_deg'] = float(np.rad2deg(sf[3]))

    try:
        if result.get('state_final_inertial'):
            # Already inertial -- converting again compounds the rotation term.
            # apogee_check's full simulation is the case that needs this:
            # rocket_ascent converts the state before propagating the post-SECO
            # coast, so the trajectory's last column is in the inertial frame.
            # Double-converting a circular 499 km orbit reports a=7807 km,
            # e=0.119, apoapsis 2359 km.
            #
            # The flag is set by the CALLER and never inferred here. The obvious
            # inference -- "the trajectory runs past t_seco, so the state must be
            # post-coast" -- is wrong on every PSO path, where state_final is the
            # solver's own burn-end state in the rotating frame while the
            # archived trajectory carries on past it for the plots.
            v_in, g_in = float(sf[2]), float(sf[3])
        else:
            v_in, g_in = ra.get_inertial_state_components(
                sf[1], sf[2], sf[3], np.deg2rad(sim_params.LAUNCH_LATITUDE))
        a, e, r_apo, r_peri, period = ra.get_orbital_elements(sf[1], v_in, g_in)
        row.update({
            'sma_km': float(a / 1e3),
            'eccentricity': float(e),
            'apoapsis_km': float((r_apo - c.R_EARTH) / 1e3),
            'periapsis_km': float((r_peri - c.R_EARTH) / 1e3),
            'period_min': float(period / 60.0),
        })
    except Exception as exc:                      # noqa: BLE001 — recorded, not raised
        row['orbit_error'] = str(exc)

    m_final = float(data[4, -1])
    row['prop_remaining_kg'] = max(
        0.0, m_final - (r_specs.M_STRUCTURE_2 + r_specs.M_PAYLOAD))

    # The cost of trimming an insertion that is in position but not circular
    # into the target orbit (Auxiliary/orbit_trim.py). Report only.
    if 'orbit_error' not in row:
        row.update(_trim_columns(sim_params, sf, v_in, g_in, row['prop_remaining_kg']))

    # --- delta-v budget, over the powered ascent only ---------------------
    # The apogee check's coast to apoapsis is part of its ascent, as every
    # other architecture's coast is: its window runs to the impulse.
    t_seco = ra.TIME_TO_STOP_BURNING_SINGLE_BURN_FINAL
    idx = len(time_a) if t_seco is None else int(np.searchsorted(time_a, t_seco, 'right'))
    idx = max(idx, 2)
    i_apo = apogee_impulse_index(row['architecture'], time_a)
    if i_apo is not None:
        idx = i_apo + 1
    alt = data[1, :idx] - c.R_EARTH
    thrust_w = np.asarray(thrust, dtype=float)[:idx]
    budget = loss_mod.delta_v_budget(
        time_a[:idx], alt, data[2, :idx], data[3, :idx], data[4, :idx], thrust_w,
        loss_mod.alpha_flown(time_a[:idx], np.asarray(alpha, dtype=float)[:idx], thrust_w,
                             row['architecture'], ra.time_main_engine_cutoff),
        t_meco=ra.time_main_engine_cutoff,
        include_drag=sim_params.INCLUDE_DRAG,
        thrust_mode=sim_params.THRUST_1_MODE,
        include_lift=sim_params.INCLUDE_LIFT,
    )
    if i_apo is not None:
        _add_apogee_impulse(budget, data, i_apo)
        idx = i_apo + 2                         # the frame check reads the insertion state
    row.update({k: (v if isinstance(v, bool) else round(float(v), 3))
                for k, v in budget.items()})
    _correct_dv_achieved_frame(row, sim_params, data, idx)

    # Convergence history, the evidence that the budget was adequate. The
    # solvers record it as {'gen': array, 'gbest': array}; apogee_check has none.
    if isinstance(history, dict) and len(history.get('gbest', [])):
        gbest = np.asarray(history['gbest'], dtype=float)
        gens = np.asarray(history['gen'], dtype=float)
        row['pso_generations'] = int(gens[-1])
        row['pso_gbest_first'] = float(gbest[0])
        row['pso_gbest_last'] = float(gbest[-1])
        # Fraction of the total improvement still being made over the final
        # quarter of the run: near zero means converged, large means the budget
        # ran out before the swarm did.
        tail = max(1, len(gbest) // 4)
        span = gbest[0] - gbest[-1]
        row['pso_tail_improvement_frac'] = (
            float((gbest[-tail] - gbest[-1]) / span) if span > 0 else 0.0)

    # The terms J' is the sum of, so a reader can tell cost from miss distance
    # without reconstructing them from the insertion state.
    #
    # For an archive written before this existed: the three MISS terms are a
    # pure function of the insertion state and the weights, so they back-fill
    # exactly (verified against gt_baseline and peg_direct). The burn-time term
    # is not -- it needs the solver's own t_burn / t_f / t_cf, which the archive
    # keeps only as arc times -- but it is recoverable by subtraction, since
    # J_prime is stored: obj_J = J_prime - (obj_alt + obj_vel + obj_fpa).
    terms = objective_terms(sim_params, result)
    if terms:
        row.update({'obj_' + k: v for k, v in terms.items()})

    # The PMP's transversality residual, unweighted. obj_transv is this times
    # PENALTY_W_TRANSVERS, so with the weight at zero it would drop out of the
    # row -- and it is still the diagnostic of whether the swarm's burn/coast/
    # burn durations are stationary. For an older archive: obj_transv / weight.
    if row['architecture'] == "indirect_pmp":
        try:
            from Simulation.indirect_pso_solver import transversality_residual_nd
            row['pmp_transversality_nd'] = float(transversality_residual_nd(result))
        except Exception:                 # noqa: BLE001 -- optional detail, never fatal
            pass

    return row


# =========================================================================
#  The manifest -- what produced the trajectory
# =========================================================================

def _jsonable(value):
    """Convert a configuration value to JSON, or report that it will not go.

    Returns ``(ok, converted)``. Anything that is not a plain scalar, a
    container of plain scalars, or a numpy equivalent is refused rather than
    stringified: a manifest entry that reads ``"<function foo at 0x...>"`` is
    worse than an absent one, because a diff would show two identical runs
    disagreeing on the address.
    """
    if value is None or isinstance(value, (bool, int, float, str)):
        return True, value
    if isinstance(value, np.generic):
        return True, value.item()
    if isinstance(value, np.ndarray):
        return _jsonable(value.tolist())
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            ok, converted = _jsonable(item)
            if not ok:
                return False, None
            out.append(converted)
        return True, out
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            if not isinstance(key, str):
                return False, None
            ok, converted = _jsonable(item)
            if not ok:
                return False, None
            out[key] = converted
        return True, out
    return False, None


def module_snapshot(module):
    """Every UPPERCASE module-level value, as JSON.

    Taken by iterating the module rather than from a hand-written list, so a
    setting added to simulation_parameters.py next month is archived without
    anyone remembering to add it here. The names are the interface; anything
    lowercase is an import or a helper.
    """
    snapshot = {}
    for name, value in vars(module).items():
        if not name or not name[0].isupper():
            continue
        if not all(ch.isupper() or ch.isdigit() or ch == "_" for ch in name):
            continue
        ok, converted = _jsonable(value)
        if ok:
            snapshot[name] = converted
    return dict(sorted(snapshot.items()))


def git_info():
    """The commit the run was flown at, and whether the tree was dirty.

    A dirty tree is recorded rather than refused: the whole point of archiving
    is that runs happen while the code is being worked on. Any git failure --
    no git on PATH, not a repository -- leaves the fields None instead of
    stopping the archive.
    """
    def _git(*args):
        try:
            proc = subprocess.run(["git"] + list(args), cwd=str(_PROJECT_ROOT),
                                  capture_output=True, text=True, timeout=10)
        except Exception:                          # noqa: BLE001 — best effort
            return None
        return proc.stdout.strip() if proc.returncode == 0 else None

    status = _git("status", "--porcelain")
    return {
        'commit': _git("rev-parse", "HEAD"),
        'branch': _git("rev-parse", "--abbrev-ref", "HEAD"),
        'describe': _git("describe", "--always", "--dirty"),
        'dirty': None if status is None else bool(status),
    }


def env_info():
    """Interpreter and library versions, because results move with them."""
    versions = {'python': sys.version.split()[0], 'platform': platform.platform()}
    for name in ("numpy", "scipy", "matplotlib", "pygmo"):
        try:
            versions[name] = __import__(name).__version__
        except Exception:                          # noqa: BLE001 — absent is a fact
            versions[name] = None
    return versions


def manifest(sim_params, run_id, wall_clock=None, source=None, label=None,
             extra=None):
    """Everything needed to know what this trajectory is, without the process.

    The configuration snapshot is the reason an archive is comparable at all: a
    trajectory with no record of the settings it was flown under can be plotted
    but not interpreted, and two of them cannot be told apart except by looking
    at the curves and guessing.
    """
    from Auxiliary import constants as c
    from Auxiliary import rocket_specs as r_specs

    now = datetime.now()
    return {
        'schema': SCHEMA,
        'run_id': run_id,
        'created_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'created_local': now.isoformat(timespec='seconds'),
        'wall_clock_s': None if wall_clock is None else round(float(wall_clock), 1),
        'source': source,
        'label': label or "",
        'architecture': architecture(sim_params),
        'guidance_mode': guidance_label(sim_params, extra),
        'n_evaluations': n_evaluations(sim_params, extra),
        'git': git_info(),
        'env': env_info(),
        'config': module_snapshot(sim_params),
        'vehicle': module_snapshot(r_specs),
        'constants': module_snapshot(c),
    }
