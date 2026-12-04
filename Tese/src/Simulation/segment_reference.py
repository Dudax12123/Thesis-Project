"""
Segment Reference — indirect-PMP optimal trajectory as a waypoint source.

Builds (and disk-caches) the indirect-PMP optimal-control reference trajectory and
exposes a helper to read the optimal (radius, speed, flight-path-angle) state at an
arbitrary ascent altitude.  The segmented guidance driver
(``segmented_guidance_solver``) uses these waypoints as the terminal target for each
intermediate guidance segment, so every segment aims at the optimal-control values
rather than at the far-away circular orbit.

This is the ONLY module in the codebase that serialises a trajectory to disk; the
serialisation is deliberately isolated here.  Nothing runs unless
``MULTI_GUIDANCE_ENABLED`` is set and the segmented driver asks for a reference.

PyGMO is required to BUILD the reference (same dependency as the indirect PMP solve),
but only the first time — subsequent runs load the npz cache, so no PyGMO is needed
once a valid cache exists.
"""

import hashlib
import warnings
from pathlib import Path

import numpy as np

import sys
_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE.parent))

from Auxiliary import constants as c
from Auxiliary import rocket_specs as r
from Auxiliary import atmosphere as atm
from Input_File import simulation_parameters as sim_params


# ---------------------------------------------------------------------------
# Waypoint extraction
# ---------------------------------------------------------------------------

def waypoint_at_altitude(data_full, time_full, activation_alt):
    """Interpolate the PMP reference to the optimal state at a given altitude.

    Parameters
    ----------
    data_full   : ndarray (5 x N)  rows [s, r, v, gamma, m]  (SI; r = radius, gamma rad)
    time_full   : ndarray (N,)     time stamps [s]
    activation_alt : float         altitude above the surface [m]

    Returns
    -------
    dict {r, alt, v, gamma, m, t} — the reference state at ``activation_alt``
    (rotating-frame velocity, gamma in rad). ``r`` is the exact target radius
    ``R_EARTH + activation_alt``.
    """
    data_full = np.asarray(data_full, dtype=float)
    time_full = np.asarray(time_full, dtype=float)

    alt_col = data_full[1] - c.R_EARTH
    # Altitude is monotonic-increasing over the ascent; restrict to that prefix so
    # any post-apogee descent cannot break np.interp's required ascending x array.
    i_top = int(np.argmax(alt_col))
    if i_top < 1:
        i_top = len(alt_col) - 1
    x = alt_col[: i_top + 1]

    if activation_alt > x[-1]:
        warnings.warn(
            f"[segment_reference] activation altitude {activation_alt/1e3:.1f} km exceeds "
            f"the PMP reference apogee {x[-1]/1e3:.1f} km; clamping to the endpoint.",
            RuntimeWarning,
        )

    v_wp     = float(np.interp(activation_alt, x, data_full[2, : i_top + 1]))
    gamma_wp = float(np.interp(activation_alt, x, data_full[3, : i_top + 1]))
    m_wp     = float(np.interp(activation_alt, x, data_full[4, : i_top + 1]))
    t_wp     = float(np.interp(activation_alt, x, time_full[: i_top + 1]))

    return {
        "r":     c.R_EARTH + activation_alt,
        "alt":   activation_alt,
        "v":     v_wp,
        "gamma": gamma_wp,
        "m":     m_wp,
        "t":     t_wp,
    }


# ---------------------------------------------------------------------------
# Cache plumbing
# ---------------------------------------------------------------------------

def _project_root():
    # .../Tese/src/Simulation/segment_reference.py -> parents[3] = project root
    return Path(__file__).resolve().parents[3]


def _abs_cache_path():
    p = Path(sim_params.PMP_REFERENCE_CACHE)
    if not p.is_absolute():
        p = _project_root() / p
    return p


def _reference_pso_settings():
    """(particles, generations) for the PMP-reference build: the dedicated
    PMP_REFERENCE_PSO_* knobs when set, else the indirect-PMP PSO defaults."""
    p = getattr(sim_params, "PMP_REFERENCE_PSO_PARTICLES", None)
    g = getattr(sim_params, "PMP_REFERENCE_PSO_GENERATIONS", None)
    p = int(sim_params.PSO_N_PARTICLES if p is None else p)
    g = int(sim_params.PSO_MAX_GENERATIONS if g is None else g)
    return p, g


def _reference_input_key():
    """Hash of every input that changes the PMP reference trajectory."""
    _ref_particles, _ref_generations = _reference_pso_settings()
    payload = (
        # Bump when a change to the PHYSICS invalidates existing caches without
        # changing any of the inputs listed below.
        #   v2: pseudo-forces became all-or-nothing per architecture. The
        #       indirect solver that builds this reference is now pseudo-force-
        #       free end-to-end, where before it carried them through Stage 1.
        #       Caches built before that are stale. Note that INCLUDE_PSEUDO_FORCES
        #       is deliberately NOT a key input: the reference is pseudo-force-free
        #       by construction now, so the flag cannot affect it.
        #   v3: MECO is root-found (df7a781) and the Stage-2 arc is flown in the
        #       inertial frame against the inertial circular speed
        #       (INDIRECT_PMP_STAGE2_FRAME, 2026-09-13). Both move the reference
        #       trajectory, and v2 caches predate both.
        #   v4: Stage 1 of the indirect solver carries the pseudo-forces again
        #       (INDIRECT_PMP_STAGE1_PSEUDO_FORCES, 2026-09-16), so v2's note no
        #       longer holds: INCLUDE_PSEUDO_FORCES is a key input after all, and
        #       every v3 cache predates the change.
        #   2026-09-16, later: INDIRECT_PMP_STAGE2_FRAME defaults to
        #       "rotating_pseudo_forces" (decision 7d, Stage 2 carries the terms
        #       too). The frame is a key input below, so the change re-keys the
        #       cache by itself -- no schema bump needed.
        ("SCHEMA", "v4-stage1-pseudo-forces"),
        # 2026-10-05: latitude held at launch, rotation credited as the launch-site
        # speed in the pseudo-forces too (earth_rotation.planar_pseudoforce_rates).
        # A label in the config, so every earlier cache is keyed without it and
        # refused -- no schema bump needed.
        ("EARTH_ROTATION_MODEL", str(getattr(sim_params, "EARTH_ROTATION_MODEL", None))),
        ("INDIRECT_PMP_STAGE1_PSEUDO_FORCES",
         bool(getattr(sim_params, "INDIRECT_PMP_STAGE1_PSEUDO_FORCES", True))),
        ("INCLUDE_PSEUDO_FORCES", bool(sim_params.INCLUDE_PSEUDO_FORCES)),
        ("INDIRECT_PMP_STAGE2_FRAME",
         str(getattr(sim_params, "INDIRECT_PMP_STAGE2_FRAME", "rotating_pseudo_forces"))),
        ("INDIRECT_PMP_TRANSVERSALITY",
         str(getattr(sim_params, "INDIRECT_PMP_TRANSVERSALITY", "duration_stationarity"))),
        ("TARGET_ORBITAL_ALTITUDE", float(sim_params.TARGET_ORBITAL_ALTITUDE)),
        ("TARGET_ORBIT_INCLINATION", float(sim_params.TARGET_ORBIT_INCLINATION)),
        ("LAUNCH_LATITUDE", float(sim_params.LAUNCH_LATITUDE)),
        ("ENABLE_EARTH_ROTATION", bool(sim_params.ENABLE_EARTH_ROTATION)),
        ("INCLUDE_DRAG", bool(sim_params.INCLUDE_DRAG)),
        ("PSO_SEED", int(getattr(sim_params, "PSO_SEED", 0))),
        # Labels kept as PSO_N_PARTICLES/PSO_MAX_GENERATIONS so a default build
        # (knobs=None ⇒ same values as the indirect PSO) keeps the existing cache
        # valid; raising PMP_REFERENCE_PSO_* changes the value here and rebuilds.
        ("PSO_N_PARTICLES", _ref_particles),
        ("PSO_MAX_GENERATIONS", _ref_generations),
        ("PSO_LB", tuple(float(x) for x in getattr(sim_params, "PSO_LB", ()))),
        ("PSO_UB", tuple(float(x) for x in getattr(sim_params, "PSO_UB", ()))),
        # Vehicle (rocket_specs) — anything that changes the optimal trajectory
        ("M_PAYLOAD", float(r.M_PAYLOAD)), ("M_FAIRING", float(r.M_FAIRING)),
        ("ISP_1_SL", float(r.ISP_1_SL)), ("ISP_1_VAC", float(r.ISP_1_VAC)),
        ("F_THRUST_1_SL", float(r.F_THRUST_1_SL)), ("F_THRUST_1_VAC", float(r.F_THRUST_1_VAC)),
        # The two figures above are the endpoints; the MODE decides which of them
        # Stage 1 actually flies, so it changes the reference trajectory just as
        # much as they do. Keying only the endpoints meant a mode switch silently
        # reused a reference built under a different Stage-1 force history.
        ("ISP_1_MODE", str(sim_params.ISP_1_MODE)),
        ("THRUST_1_MODE", str(sim_params.THRUST_1_MODE)),
        # Read only by THRUST_1_MODE = "pressure"; derived from the two thrusts
        # above, so it is listed for traceability rather than independence.
        ("A_E", float(getattr(r, "A_E", 0.0))),
        ("M_STRUCTURE_1", float(r.M_STRUCTURE_1)), ("M_PROP_1", float(r.M_PROP_1)),
        ("ISP_2", float(r.ISP_2)), ("F_THRUST_2", float(r.F_THRUST_2)),
        ("M_STRUCTURE_2", float(r.M_STRUCTURE_2)), ("M_PROP_2", float(r.M_PROP_2)),
        # The drag polar (2026-11-30) and its lift switch: Stage 1 flies them, so
        # they move the hand-off state. Every cache built before is refused.
        ("AERO_MODEL", atm.aero_model_label()),
        ("INCLUDE_LIFT", bool(sim_params.INCLUDE_LIFT)),
    )
    # The Stage-2 aerodynamics change it too; keyed only when switched on, so the
    # caches built before the switches existed stay valid.
    if getattr(sim_params, "STAGE2_DRAG", False) or \
            getattr(sim_params, "THRUST_2_MODE", "vacuum") != "vacuum":
        payload = payload + (
            ("STAGE2_DRAG", bool(sim_params.STAGE2_DRAG)),
            ("THRUST_2_MODE", str(sim_params.THRUST_2_MODE)),
            ("A_E_2", float(r.A_E_2)),
        )
    # Full-ascent PMP changes the reference trajectory. Only perturb the key when
    # it is enabled, so existing Stage-2-only caches remain valid by default.
    if getattr(sim_params, "INDIRECT_PMP_FULL_ASCENT", False):
        payload = payload + (
            ("INDIRECT_PMP_FULL_ASCENT", True),
            ("INDIRECT_PMP_INCLUDE_DRAG", getattr(sim_params, "INDIRECT_PMP_INCLUDE_DRAG", None)),
            ("INDIRECT_PMP_ALPHA_MAX_DEG", getattr(sim_params, "INDIRECT_PMP_ALPHA_MAX_DEG", None)),
            # The α cap-lift now follows the shared atmosphere-exit criterion, so its
            # knobs change the full-ascent α reference and must key the cache too.
            ("INDIRECT_PMP_ALPHA_CAP_ATMOSPHERE_ONLY",
             getattr(sim_params, "INDIRECT_PMP_ALPHA_CAP_ATMOSPHERE_ONLY", True)),
            ("ATMOSPHERE_EXIT_METHOD", getattr(sim_params, "ATMOSPHERE_EXIT_METHOD", "altitude")),
            ("ALT_NO_ATMOSPHERE", getattr(sim_params, "ALT_NO_ATMOSPHERE", None)),
            ("DYNAMIC_PRESSURE_THRESHOLD", getattr(sim_params, "DYNAMIC_PRESSURE_THRESHOLD", None)),
            ("AEROTHERMAL_FLUX_THRESHOLD", getattr(sim_params, "AEROTHERMAL_FLUX_THRESHOLD", None)),
        )
    return hashlib.sha256(repr(payload).encode("utf-8")).hexdigest()


def _load_cache(path, key):
    """Return (time_full, data_full, alpha_full_or_None) for a matching cache,
    else None. ``alpha_full`` is None for legacy caches written before the
    control history was stored (state-only reuse still works; replaying the
    optimal control needs a rebuild — see ``get_pmp_reference_full``)."""
    if not path.exists():
        return None
    try:
        with np.load(path, allow_pickle=False) as npz:
            if str(npz["key"]) != key:
                return None
            alpha = (np.asarray(npz["alpha_full"]) if "alpha_full" in npz.files
                     else None)
            return np.asarray(npz["time_full"]), np.asarray(npz["data_full"]), alpha
    except Exception as exc:  # corrupt/old cache -> rebuild
        warnings.warn(f"[segment_reference] ignoring unreadable cache {path}: {exc}",
                      RuntimeWarning)
        return None


def _save_cache(path, key, time_full, data_full, alpha_full, source=None,
                decision_vector=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    extra = {} if source is None else {"source": np.array(str(source))}
    if decision_vector is not None:
        extra["decision_vector"] = np.asarray(decision_vector, dtype=float)
    np.savez(path, key=np.array(key), time_full=time_full, data_full=data_full,
             alpha_full=alpha_full, **extra)


def _run_pmp_reference(verbose):
    """Run the indirect-PMP PSO + dense re-run. Requires PyGMO.
    Returns (time_full, data_full, alpha_full, decision_vector)."""
    from Simulation.stage1_law import require_gravity_turn
    require_gravity_turn("the PMP reference cache")
    import Simulation.indirect_pso_solver as ips
    n_particles, n_gen = _reference_pso_settings()
    if verbose:
        print(f"[segment_reference] reference PSO fidelity: "
              f"{n_particles} particles x {n_gen} generations")
    best_x, _J = ips.run_pso_optimization(
        verbose=verbose, n_particles=n_particles, n_gen=n_gen, hybrid_search=False)
    out = ips.run_indirect_full(best_x, verbose=verbose)
    time_full, data_full, alpha_full = out[0], out[1], out[3]
    return (np.asarray(time_full, dtype=float),
            np.asarray(data_full, dtype=float),
            np.asarray(alpha_full, dtype=float),
            np.asarray(best_x, dtype=float))


# ---------------------------------------------------------------------------
# Seeding the cache from an archived run
# ---------------------------------------------------------------------------

# Settings an archived indirect_pmp run must share with the configuration in
# force for its trajectory to be the reference this module would build. They
# mirror the inputs of _reference_input_key that a manifest records; the budget
# pair is compared against the REFERENCE knobs, because that is what the key
# holds. Vehicle constants are code, not configuration, and are not compared.
_ARCHIVE_MUST_MATCH = (
    "PSO_LB", "PSO_UB",
    "INCLUDE_DRAG", "ENABLE_EARTH_ROTATION", "INCLUDE_PSEUDO_FORCES",
    "EARTH_ROTATION_MODEL",
    "INDIRECT_PMP_STAGE2_FRAME", "INDIRECT_PMP_STAGE1_PSEUDO_FORCES",
    "INDIRECT_PMP_TRANSVERSALITY",
    "TARGET_ORBITAL_ALTITUDE", "TARGET_ORBIT_INCLINATION", "LAUNCH_LATITUDE",
    "ISP_1_MODE", "THRUST_1_MODE", "INCLUDE_LIFT",
)
_ARCHIVE_MUST_MATCH_DEFAULTED = (("STAGE2_DRAG", False), ("THRUST_2_MODE", "vacuum"))


def _archive_mismatches(config, check_search=True, vehicle=None):
    """Settings on which an archived run's manifest disagrees with the
    configuration in force, as 'NAME: archive != current' strings.

    ``check_search=False`` leaves out the swarm's seed and budget -- how the
    trajectory was FOUND -- and keeps every setting that decides what problem
    it solves."""
    def norm(v):
        if isinstance(v, (list, tuple)):
            return tuple(float(x) for x in v)
        return v
    out = []
    if config.get("GUIDANCE_MODE") != "indirect_pmp":
        out.append("GUIDANCE_MODE: %r != 'indirect_pmp'" % (config.get("GUIDANCE_MODE"),))
    if check_search:
        ref_p, ref_g = _reference_pso_settings()
        for name, want in (("PSO_N_PARTICLES", ref_p), ("PSO_MAX_GENERATIONS", ref_g)):
            have = config.get(name)
            if have is None or int(have) != int(want):
                out.append("%s: %r != reference %r" % (name, have, want))
        if norm(config.get("PSO_SEED")) != norm(getattr(sim_params, "PSO_SEED", None)):
            out.append("PSO_SEED: %r != %r" % (config.get("PSO_SEED"),
                                              getattr(sim_params, "PSO_SEED", None)))
    for name in _ARCHIVE_MUST_MATCH:
        have, want = norm(config.get(name)), norm(getattr(sim_params, name, None))
        if have != want:
            out.append("%s: %r != %r" % (name, have, want))
    # Settings younger than most archives: one that predates them flew the default.
    for name, default in _ARCHIVE_MUST_MATCH_DEFAULTED:
        have, want = config.get(name, default), getattr(sim_params, name, default)
        if have != want:
            out.append("%s: %r != %r" % (name, have, want))
    # The aerodynamics are vehicle constants, in the manifest's vehicle block.
    have, want = atm.aero_model_label(vehicle or {}), atm.aero_model_label()
    if have != want:
        out.append("aerodynamics: %s != %s" % (have, want))
    return out


def cache_from_archive(npz_path, verbose=True, allow_other_search=False):
    """Write the reference cache from an archived ``indirect_pmp`` run.

    ``_run_pmp_reference`` is the PMP swarm plus the dense re-run, seeded and
    budgeted from the config; a ``pmp_baseline`` case of the results matrix is
    that same call, archived. With PMP_REFERENCE_PSO_* equal to the PMP swarm's
    own budget the two are one deterministic run, so the archive can stand in
    for the ~2 h rebuild (2026-09-16). The archive's ``time``, ``data`` (state
    rows only) and ``alpha`` are stored under the key of the configuration in
    force NOW: the caller applies the configuration the segmented cases will run
    under (run_results_matrix.BASELINE) before calling, and nothing loads the
    cache later unless its own key matches.

    The archive's manifest, when present beside it, must agree with that
    configuration on every setting the key depends on, budget included; any
    disagreement raises rather than caching the trajectory of a different
    problem.

    ``allow_other_search=True`` is for a trajectory that is better than the
    configured swarm's output -- the best polished extremal across several seeds
    (dev-notes/pmp_swarm_polish.py, 2026-09-17). The seed and budget are then not
    compared, because they describe how the trajectory was found, not what
    problem it solves; every other key input still must match. The cache is still
    written under the key of the configuration in force, so its seed and budget
    entries then describe that configuration rather than this trajectory's
    search, and a forced rebuild (PMP_REFERENCE_FORCE_RERUN) replaces it with
    the configured swarm's output. The archive's path, source, label and seed are
    stored in the cache as ``source`` so the substitution stays visible.

    The archive's ``decision_vector`` is cached with the trajectory when the
    archive carries one. It is the reference's PLAN -- kick, burn split and
    coast length -- which COAST_METHOD="reference_track" flies; the trajectory
    alone does not state it (2026-09-23).

    Returns (cache_path, key).
    """
    import json
    npz_path = Path(npz_path)
    manifest_path = npz_path.with_name(npz_path.stem + ".manifest.json")
    if manifest_path.exists():
        with open(manifest_path, encoding="utf-8") as fh:
            man = json.load(fh)
        config = man.get("config", {})
        bad = _archive_mismatches(config, check_search=not allow_other_search,
                                  vehicle=man.get("vehicle"))
        if bad:
            raise ValueError(
                f"{npz_path.name} was not flown under the configuration in force, "
                "so it cannot be the reference: " + "; ".join(bad))
    else:
        man, config = {}, {}
        if verbose:
            print(f"[segment_reference] {npz_path.name} has no manifest beside it; its "
                  "configuration cannot be checked against the cache key")
    with np.load(npz_path, allow_pickle=True) as npz:
        time_full = np.asarray(npz["time"], dtype=float)
        data_full = np.asarray(npz["data"], dtype=float)[:5]
        alpha_full = np.asarray(npz["alpha"], dtype=float)
        decision_vector = (np.asarray(npz["decision_vector"], dtype=float)
                           if "decision_vector" in npz.files else None)
    if not (time_full.ndim == 1 and data_full.shape == (5, time_full.size)
            and alpha_full.shape == time_full.shape):
        raise ValueError(f"{npz_path}: not a trajectory archive (time {time_full.shape}, "
                         f"data {data_full.shape}, alpha {alpha_full.shape})")
    key = _reference_input_key()
    path = _abs_cache_path()
    source = None
    if allow_other_search:
        source = json.dumps({
            "archive": str(npz_path), "source": man.get("source"), "label": man.get("label"),
            "seed": config.get("PSO_SEED"),
            "budget": [config.get("PSO_N_PARTICLES"), config.get("PSO_MAX_GENERATIONS")],
        })
    _save_cache(path, key, time_full, data_full, alpha_full, source=source,
                decision_vector=decision_vector)
    if verbose:
        print(f"[segment_reference] cached PMP reference from {npz_path} to: {path}")
    return path, key


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def get_pmp_reference(verbose=True):
    """Return (time_full, data_full) for the indirect-PMP reference trajectory.

    Loads the npz cache when present, valid (input hash matches) and enabled;
    otherwise runs the PMP solve (PyGMO required) and caches the result.
    """
    time_full, data_full, _alpha = _get_pmp_reference_impl(verbose, need_alpha=False)
    return time_full, data_full


def get_pmp_reference_full(verbose=True):
    """Like ``get_pmp_reference`` but also returns the optimal control history
    ``alpha_full`` (needed to REPLAY indirect_pmp as a segmented-guidance law).

    A legacy cache without the stored control triggers one rebuild so the α
    history exists; afterwards it is cached like the rest.
    """
    return _get_pmp_reference_impl(verbose, need_alpha=True)


def _get_pmp_reference_impl(verbose, need_alpha):
    cache_path = _abs_cache_path()
    key = _reference_input_key()

    if sim_params.PMP_REFERENCE_USE_CACHE and not sim_params.PMP_REFERENCE_FORCE_RERUN:
        cached = _load_cache(cache_path, key)
        if cached is not None and not (need_alpha and cached[2] is None):
            if verbose:
                print(f"[segment_reference] loaded PMP reference from cache: {cache_path}")
            return cached
        if cached is not None and need_alpha and cached[2] is None and verbose:
            print("[segment_reference] cache has no stored control (alpha) — "
                  "rebuilding once so indirect_pmp can be replayed.")

    if verbose:
        print("[segment_reference] building PMP reference (PyGMO PSO) — this is slow; "
              "the result will be cached for reuse.")
    time_full, data_full, alpha_full, decision_vector = _run_pmp_reference(verbose)
    _save_cache(cache_path, key, time_full, data_full, alpha_full,
                decision_vector=decision_vector)
    if verbose:
        print(f"[segment_reference] cached PMP reference to: {cache_path}")
    return time_full, data_full, alpha_full


def get_pmp_reference_plan(verbose=True):
    """The reference trajectory together with the decision vector that flew it.

    Returns ``(time_full, data_full, decision_vector, source)``, with the
    indirect layout ``[lambda0_r, lambda0_v, lambda0_g, delta_tc, delta_tr_pct,
    coast_start_pct, gamma_p]`` and ``source`` the cache's provenance string
    (None for a cache the swarm built itself). COAST_METHOD="reference_track"
    flies this plan.

    Loads, or builds, exactly as ``get_pmp_reference`` does. A cache written
    before the decision vector was stored is handled by where it came from:
    one the swarm built is reproducible from its key, so it is rebuilt once;
    one seeded from an archive (it has a ``source``) is NOT, because a rebuild
    would replace that archive's trajectory -- a polished extremal, say -- with
    the configured swarm's. That case raises and names the archive to re-seed
    from.
    """
    import json
    time_full, data_full, _alpha = _get_pmp_reference_impl(verbose, need_alpha=False)
    path = _abs_cache_path()
    with np.load(path, allow_pickle=False) as npz:
        source = str(npz["source"]) if "source" in npz.files else None
        x = (np.asarray(npz["decision_vector"], dtype=float)
             if "decision_vector" in npz.files else None)
    if x is not None:
        return time_full, data_full, x, source
    if source is not None:
        archive = json.loads(source).get("archive")
        raise RuntimeError(
            f"{path} was seeded from an archive before the cache stored the decision "
            f"vector, so it cannot say which plan flew it. Re-seed it from the same "
            f"archive (the trajectory is unchanged, the plan is added):\n"
            f"    segment_reference.cache_from_archive({archive!r}, "
            f"allow_other_search=True)")
    if verbose:
        print("[segment_reference] cache has no stored decision vector — rebuilding "
              "once (the swarm's output is reproducible from the cache key).")
    time_full, data_full, alpha_full, x = _run_pmp_reference(verbose)
    _save_cache(path, _reference_input_key(), time_full, data_full, alpha_full,
                decision_vector=x)
    return time_full, data_full, x, None


def alpha_at(data_full, alpha_full, alt):
    """Interpolate the reference optimal control α [rad] at an ascent altitude.

    Uses the same monotonic ascent prefix as ``waypoint_at_altitude`` so the
    lookup is single-valued; altitudes outside the ascent range clamp to the
    endpoints (np.interp default)."""
    data_full  = np.asarray(data_full, dtype=float)
    alpha_full = np.asarray(alpha_full, dtype=float)
    alt_col = data_full[1] - c.R_EARTH
    i_top = int(np.argmax(alt_col))
    if i_top < 1:
        i_top = len(alt_col) - 1
    return float(np.interp(alt, alt_col[: i_top + 1], alpha_full[: i_top + 1]))
