"""
The PMP reference can be seeded from an archived indirect_pmp run (2026-09-16).

With PMP_REFERENCE_PSO_* equal to the PMP swarm's own budget and seed, the reference
build and a pmp_baseline case of the results matrix are one deterministic run, so the
archive stands in for the ~2 h rebuild. The cache is written under the key of the
configuration in force, is refused when the archive's manifest disagrees with that
configuration on any key input, and is ignored by the loader as soon as the
configuration moves.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from Auxiliary import rocket_specs as r
from Input_File import simulation_parameters as sim_params
import Simulation.segment_reference as segref

_NAMES = ("PSO_SEED", "PSO_LB", "PSO_UB", "INCLUDE_DRAG", "ENABLE_EARTH_ROTATION",
          "INCLUDE_PSEUDO_FORCES", "EARTH_ROTATION_MODEL", "INDIRECT_PMP_STAGE2_FRAME",
          "INDIRECT_PMP_STAGE1_PSEUDO_FORCES", "INDIRECT_PMP_TRANSVERSALITY",
          "TARGET_ORBITAL_ALTITUDE", "TARGET_ORBIT_INCLINATION", "LAUNCH_LATITUDE",
          "ISP_1_MODE", "THRUST_1_MODE", "INCLUDE_LIFT")


def _write_archive(folder, n=50, manifest=True, vehicle=None, **config_overrides):
    """A small archive shaped like the harness writes one: six-row data (state plus
    the appended latitude), a dense time grid and the control history."""
    t = np.linspace(0.0, 600.0, n)
    data = np.vstack([t * 7e3, 6.45e6 + t * 100.0, 3000.0 + t, np.deg2rad(20.0) - t * 1e-4,
                      1e5 - t * 10.0, np.full(n, 0.5)])
    alpha = 0.01 * np.sin(t / 100.0)
    npz = folder / "pmp_baseline.npz"
    np.savez(npz, time=t, data=data, alpha=alpha, thrust=np.zeros(n))
    if manifest:
        config = {name: getattr(sim_params, name) for name in _NAMES}
        p, g = segref._reference_pso_settings()
        config.update({"GUIDANCE_MODE": "indirect_pmp",
                       "PSO_N_PARTICLES": p, "PSO_MAX_GENERATIONS": g})
        config.update(config_overrides)
        (folder / "pmp_baseline.manifest.json").write_text(
            json.dumps({"config": config,
                        "vehicle": vehicle if vehicle is not None
                        else {"C_D0": r.C_D0, "C_N_ALPHA": r.C_N_ALPHA}}),
            encoding="utf-8")
    return npz, t, data, alpha


@pytest.fixture
def cache_in_tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(sim_params, "PMP_REFERENCE_CACHE", str(tmp_path / "ref.npz"))
    monkeypatch.setattr(sim_params, "PMP_REFERENCE_USE_CACHE", True)
    monkeypatch.setattr(sim_params, "PMP_REFERENCE_FORCE_RERUN", False)

    def _no_rebuild(verbose):
        raise AssertionError("the loader tried to REBUILD the reference")
    monkeypatch.setattr(segref, "_run_pmp_reference", _no_rebuild)
    return tmp_path


def test_archive_seeds_a_cache_the_reference_loader_accepts(cache_in_tmp):
    npz, t, data, alpha = _write_archive(cache_in_tmp)
    path, _key = segref.cache_from_archive(npz, verbose=False)
    assert path == cache_in_tmp / "ref.npz" and path.exists()
    t2, d2, a2 = segref.get_pmp_reference_full(verbose=False)
    np.testing.assert_array_equal(t2, t)
    np.testing.assert_array_equal(d2, data[:5])          # state rows only, no latitude
    np.testing.assert_array_equal(a2, alpha)


def test_seeded_cache_is_ignored_once_the_configuration_moves(cache_in_tmp, monkeypatch):
    npz, *_ = _write_archive(cache_in_tmp)
    segref.cache_from_archive(npz, verbose=False)
    monkeypatch.setattr(sim_params, "TARGET_ORBITAL_ALTITUDE",
                        sim_params.TARGET_ORBITAL_ALTITUDE + 1e3)
    assert segref._load_cache(segref._abs_cache_path(), segref._reference_input_key()) is None


@pytest.mark.parametrize("override, named", [
    ({"INCLUDE_DRAG": not sim_params.INCLUDE_DRAG}, "INCLUDE_DRAG"),
    ({"PSO_MAX_GENERATIONS": 4}, "PSO_MAX_GENERATIONS"),
    ({"GUIDANCE_MODE": "gravity_turn"}, "GUIDANCE_MODE"),
    ({"INDIRECT_PMP_STAGE2_FRAME": "inertial"}, "INDIRECT_PMP_STAGE2_FRAME"),
    ({"PSO_UB": [1.0, 1.0, 1.0, 1000.0, 100.0, 100.0, 1.57]}, "PSO_UB"),
    # An archive flown before 2026-10-05 has no rotation-model label at all.
    ({"EARTH_ROTATION_MODEL": None}, "EARTH_ROTATION_MODEL"),
])
def test_an_archive_of_a_different_problem_is_refused(cache_in_tmp, override, named):
    npz, *_ = _write_archive(cache_in_tmp, **override)
    with pytest.raises(ValueError, match=named):
        segref.cache_from_archive(npz, verbose=False)
    assert not (cache_in_tmp / "ref.npz").exists()


def test_the_rotation_model_is_part_of_the_cache_key(monkeypatch):
    """A cache built under another rotation model (or before the label existed) is
    keyed differently, so the loader rebuilds rather than reusing it."""
    key_now = segref._reference_input_key()
    monkeypatch.setattr(sim_params, "EARTH_ROTATION_MODEL", None)
    assert segref._reference_input_key() != key_now


def test_an_archive_flown_before_the_drag_polar_is_refused(cache_in_tmp):
    npz, *_ = _write_archive(cache_in_tmp, vehicle={"C_D": 0.3, "C_L": 0.1})
    with pytest.raises(ValueError, match="aerodynamics"):
        segref.cache_from_archive(npz, verbose=False)


@pytest.mark.parametrize("module, name, value", [("specs", "C_D0", 0.3),
                                                  ("specs", "C_N_ALPHA", 2.9),
                                                  ("config", "INCLUDE_LIFT", False)])
def test_the_aerodynamics_are_part_of_the_cache_key(monkeypatch, module, name, value):
    key_now = segref._reference_input_key()
    monkeypatch.setattr(r if module == "specs" else sim_params, name, value)
    assert segref._reference_input_key() != key_now


def test_an_archive_without_a_manifest_is_still_cached(cache_in_tmp, capsys):
    npz, t, *_ = _write_archive(cache_in_tmp, manifest=False)
    segref.cache_from_archive(npz, verbose=True)
    assert "cannot be checked" in capsys.readouterr().out
    t2, _d, _a = segref.get_pmp_reference_full(verbose=False)
    np.testing.assert_array_equal(t2, t)


def test_a_different_seed_is_refused_by_default(cache_in_tmp):
    npz, *_ = _write_archive(cache_in_tmp, PSO_SEED=sim_params.PSO_SEED + 1)
    with pytest.raises(ValueError, match="PSO_SEED"):
        segref.cache_from_archive(npz, verbose=False)


def test_a_polished_extremal_of_another_seed_and_budget_is_accepted_with_its_provenance(
        cache_in_tmp):
    npz, t, _data, _alpha = _write_archive(cache_in_tmp, PSO_SEED=sim_params.PSO_SEED + 1,
                                           PSO_MAX_GENERATIONS=4)
    segref.cache_from_archive(npz, verbose=False, allow_other_search=True)
    t2, _d, _a = segref.get_pmp_reference_full(verbose=False)
    np.testing.assert_array_equal(t2, t)
    with np.load(cache_in_tmp / "ref.npz") as z:
        source = json.loads(str(z["source"]))
    assert source["seed"] == sim_params.PSO_SEED + 1
    assert source["budget"][1] == 4
    assert source["archive"].endswith("pmp_baseline.npz")


def test_allowing_another_search_does_not_admit_another_problem(cache_in_tmp):
    npz, *_ = _write_archive(cache_in_tmp, PSO_SEED=sim_params.PSO_SEED + 1,
                             INCLUDE_DRAG=not sim_params.INCLUDE_DRAG)
    with pytest.raises(ValueError, match="INCLUDE_DRAG"):
        segref.cache_from_archive(npz, verbose=False, allow_other_search=True)
    assert not (cache_in_tmp / "ref.npz").exists()
