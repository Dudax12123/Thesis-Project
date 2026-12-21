"""The 26 flights of Chapter 6: which archive is final for each, and what is read from it.

Chapter 6 reports the Ascent Cases of Chapter 5 (Section 5.3): seven flights of Ascent Case A, seven
of B, five of C and seven of D, 26 in all. Each swarm flight was searched from seeds 1, 2, 3, 4 and
42; the grid flights (B with the gravity turn, Apollo guidance and powered explicit guidance, and the
two D5 flights) once. ARCHIVES names the archive that is final for every flight and seed, relative
to Tese/src/Output/ (untracked, read only). The selection is that of the results page's builder,
Output/chapter5_seeds_20261213/_launch/report_seeds.py (finished_runs), frozen here on 2026-12-20 so
the chapter's figures and tables can be rebuilt from the repository:

    batch 2               Output/chapter5/
    batch 3 re-flights    Output/chapter5_batch3/ (A_gravity_turn, B_exp_shooting; D2 with the
                          ground as an SQP constraint in _d2_ground_constraint/)
    A_exp_shooting        Output/chapter5_a_exp_coast1000/
    added seeds           Output/chapter5_seeds_20261213/_swarms/
    D5's repeated SQP     Output/chapter5_seeds_20261213/_d5_repeat_sqp/

Archive names keep the number each run was flown under. Card X-2 of the Chapter 6 Organisation
Review (2026-12-20, thesis commit 3683fd6) renumbered Ascent Case D in the thesis, so THESIS_LABEL maps
them: D5_vacuum_floor is D2.1, D4_load_limit is D3, D3_stage2_pitchover is D4 and the two D6 flights
are D5.

Every value is read again from the archives through the plot library's loader (_data.Case); nothing
here writes under Output/. ch6_figures and ch6_tables draw from this module.
"""

import json
import math
import sys
from functools import cached_property
from pathlib import Path

import numpy as np

_SRC = Path(__file__).resolve().parent.parent.parent
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from Plots.results_figures import _data  # noqa: E402

OUTPUT = _SRC / "Output"
SEEDS = (1, 2, 3, 4, 42)
TARGET_ALT_KM = 280.0

# The laws in the order and under the names of Chapter 5 (Table law_constants).
LAWS = ["gravity_turn", "cpr", "linear_tangent", "bilinear_tangent", "exp_shooting", "apollo", "peg_new"]
LAW_NAME = {"gravity_turn": "Gravity turn", "cpr": "Constant pitch rate", "linear_tangent": "Linear tangent",
            "bilinear_tangent": "Bilinear tangent", "exp_shooting": "Exponential pitch",
            "apollo": "Apollo guidance", "peg_new": "Powered explicit guidance"}

CASE_A = ["A_" + law for law in LAWS]
CASE_B = ["B_" + law for law in LAWS]
CASE_C = ["C_" + law for law in LAWS[:5]]
# Ascent Case D in the thesis order (card X-2): the model, path constraints, the gravity turn's second
# stage, the fairing rule.
CASE_D = ["D1_rotation", "D2_no_atmosphere", "D5_vacuum_floor", "D4_load_limit", "D3_stage2_pitchover",
          "D6_fairing_q", "D6_fairing_flux"]
FLIGHTS = CASE_A + CASE_B + CASE_C + CASE_D

THESIS_LABEL = {"D1_rotation": "D1", "D2_no_atmosphere": "D2", "D5_vacuum_floor": "D2.1",
                "D4_load_limit": "D3", "D3_stage2_pitchover": "D4", "D6_fairing_q": "D5",
                "D6_fairing_flux": "D5"}
VARIANT_CHANGE = {"D1_rotation": "Rotating Earth", "D2_no_atmosphere": "No atmosphere",
                  "D5_vacuum_floor": r"Altitude floor, \qty{10}{\km}", "D4_load_limit": "Load limit",
                  "D3_stage2_pitchover": "Second pitch-over", "D6_fairing_q": "Fairing on $q$",
                  "D6_fairing_flux": r"Fairing on $\tfrac{1}{2}\rho v^{3}$"}
# The flight each variant changes (Chapter 5, Table case_d).
CHANGES = {"D1_rotation": "C_gravity_turn", "D2_no_atmosphere": "C_gravity_turn",
           "D5_vacuum_floor": "D2_no_atmosphere", "D4_load_limit": "C_bilinear_tangent",
           "D3_stage2_pitchover": "B_gravity_turn", "D6_fairing_q": "B_peg_new",
           "D6_fairing_flux": "B_peg_new"}

ARCHIVES = {
    "A_gravity_turn": {
        1: "chapter5_batch3/_swarms/A_gravity_turn/seed_1",
        2: "chapter5_batch3/_swarms/A_gravity_turn/seed_2",
        3: "chapter5_batch3/_swarms/A_gravity_turn/seed_3",
        4: "chapter5_batch3/_swarms/A_gravity_turn/seed_4",
        42: "chapter5_batch3/_swarms/A_gravity_turn/seed_42",
    },
    "A_cpr": {
        1: "chapter5_seeds_20261213/_swarms/A_cpr/seed_1",
        2: "chapter5_seeds_20261213/_swarms/A_cpr/seed_2",
        3: "chapter5_seeds_20261213/_swarms/A_cpr/seed_3",
        4: "chapter5_seeds_20261213/_swarms/A_cpr/seed_4",
        42: "chapter5",
    },
    "A_linear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/A_linear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/A_linear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/A_linear_tangent/seed_3",
        4: "chapter5_seeds_20261213/_swarms/A_linear_tangent/seed_4",
        42: "chapter5",
    },
    "A_bilinear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/A_bilinear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/A_bilinear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/A_bilinear_tangent/seed_3",
        4: "chapter5_seeds_20261213/_swarms/A_bilinear_tangent/seed_4",
        42: "chapter5",
    },
    "A_exp_shooting": {
        1: "chapter5_a_exp_coast1000/_swarms/A_exp_shooting/seed_1",
        2: "chapter5_a_exp_coast1000/_swarms/A_exp_shooting/seed_2",
        3: "chapter5_a_exp_coast1000/_swarms/A_exp_shooting/seed_3",
        4: "chapter5_a_exp_coast1000/_swarms/A_exp_shooting/seed_4",
        42: "chapter5_a_exp_coast1000/_swarms/A_exp_shooting/seed_42",
    },
    "A_apollo": {
        1: "chapter5_seeds_20261213/_swarms/A_apollo/seed_1",
        2: "chapter5_seeds_20261213/_swarms/A_apollo/seed_2",
        3: "chapter5_seeds_20261213/_swarms/A_apollo/seed_3",
        4: "chapter5_seeds_20261213/_swarms/A_apollo/seed_4",
        42: "chapter5",
    },
    "A_peg_new": {
        1: "chapter5_seeds_20261213/_swarms/A_peg_new/seed_1",
        2: "chapter5_seeds_20261213/_swarms/A_peg_new/seed_2",
        3: "chapter5_seeds_20261213/_swarms/A_peg_new/seed_3",
        4: "chapter5_seeds_20261213/_swarms/A_peg_new/seed_4",
        42: "chapter5",
    },
    "B_gravity_turn": {None: "chapter5"},
    "B_cpr": {
        1: "chapter5_seeds_20261213/_swarms/B_cpr/seed_1",
        2: "chapter5_seeds_20261213/_swarms/B_cpr/seed_2",
        3: "chapter5_seeds_20261213/_swarms/B_cpr/seed_3",
        4: "chapter5_seeds_20261213/_swarms/B_cpr/seed_4",
        42: "chapter5",
    },
    "B_linear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/B_linear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/B_linear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/B_linear_tangent/seed_3",
        4: "chapter5_seeds_20261213/_swarms/B_linear_tangent/seed_4",
        42: "chapter5",
    },
    "B_bilinear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/B_bilinear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/B_bilinear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/B_bilinear_tangent/seed_3",
        4: "chapter5_seeds_20261213/_swarms/B_bilinear_tangent/seed_4",
        42: "chapter5",
    },
    "B_exp_shooting": {
        1: "chapter5_batch3/_swarms/B_exp_shooting/seed_1",
        2: "chapter5_batch3/_swarms/B_exp_shooting/seed_2",
        3: "chapter5_batch3/_swarms/B_exp_shooting/seed_3",
        4: "chapter5_batch3/_swarms/B_exp_shooting/seed_4",
        42: "chapter5_batch3/_swarms/B_exp_shooting/seed_42",
    },
    "B_apollo": {None: "chapter5"},
    "B_peg_new": {None: "chapter5"},
    "D6_fairing_q": {None: "chapter5"},
    "D6_fairing_flux": {None: "chapter5"},
    "C_gravity_turn": {
        1: "chapter5/_swarms/C_gravity_turn/seed_1",
        2: "chapter5_seeds_20261213/_swarms/C_gravity_turn/seed_2",
        3: "chapter5_seeds_20261213/_swarms/C_gravity_turn/seed_3",
        4: "chapter5_seeds_20261213/_swarms/C_gravity_turn/seed_4",
        42: "chapter5_seeds_20261213/_swarms/C_gravity_turn/seed_42",
    },
    "C_cpr": {
        1: "chapter5_seeds_20261213/_swarms/C_cpr/seed_1",
        2: "chapter5_seeds_20261213/_swarms/C_cpr/seed_2",
        3: "chapter5_seeds_20261213/_swarms/C_cpr/seed_3",
        4: "chapter5/_swarms/C_cpr/seed_4",
        42: "chapter5_seeds_20261213/_swarms/C_cpr/seed_42",
    },
    "C_linear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/C_linear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/C_linear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/C_linear_tangent/seed_3",
        4: "chapter5_seeds_20261213/_swarms/C_linear_tangent/seed_4",
        42: "chapter5/_swarms/C_linear_tangent/seed_42",
    },
    "C_bilinear_tangent": {
        1: "chapter5_seeds_20261213/_swarms/C_bilinear_tangent/seed_1",
        2: "chapter5_seeds_20261213/_swarms/C_bilinear_tangent/seed_2",
        3: "chapter5_seeds_20261213/_swarms/C_bilinear_tangent/seed_3",
        4: "chapter5/_swarms/C_bilinear_tangent/seed_4",
        42: "chapter5_seeds_20261213/_swarms/C_bilinear_tangent/seed_42",
    },
    "C_exp_shooting": {
        1: "chapter5/_swarms/C_exp_shooting/seed_1",
        2: "chapter5_seeds_20261213/_swarms/C_exp_shooting/seed_2",
        3: "chapter5_seeds_20261213/_swarms/C_exp_shooting/seed_3",
        4: "chapter5_seeds_20261213/_swarms/C_exp_shooting/seed_4",
        42: "chapter5_seeds_20261213/_swarms/C_exp_shooting/seed_42",
    },
    "D1_rotation": {
        1: "chapter5_seeds_20261213/_swarms/D1_rotation/seed_1",
        2: "chapter5_seeds_20261213/_swarms/D1_rotation/seed_2",
        3: "chapter5_seeds_20261213/_swarms/D1_rotation/seed_3",
        4: "chapter5_seeds_20261213/_swarms/D1_rotation/seed_4",
        42: "chapter5/_swarms/D1_rotation/seed_42",
    },
    "D2_no_atmosphere": {
        1: "chapter5_batch3/_d2_ground_constraint/_swarms/D2_no_atmosphere/seed_1",
        2: "chapter5_batch3/_d2_ground_constraint/_swarms/D2_no_atmosphere/seed_2",
        3: "chapter5_batch3/_d2_ground_constraint/_swarms/D2_no_atmosphere/seed_3",
        4: "chapter5_batch3/_d2_ground_constraint/_swarms/D2_no_atmosphere/seed_4",
        42: "chapter5_batch3/_d2_ground_constraint/_swarms/D2_no_atmosphere/seed_42",
    },
    "D3_stage2_pitchover": {
        1: "chapter5_seeds_20261213/_swarms/D3_stage2_pitchover/seed_1",
        2: "chapter5_seeds_20261213/_swarms/D3_stage2_pitchover/seed_2",
        3: "chapter5_seeds_20261213/_swarms/D3_stage2_pitchover/seed_3",
        4: "chapter5_seeds_20261213/_swarms/D3_stage2_pitchover/seed_4",
        42: "chapter5/_swarms/D3_stage2_pitchover/seed_42",
    },
    "D4_load_limit": {
        1: "chapter5_seeds_20261213/_swarms/D4_load_limit/seed_1",
        2: "chapter5_seeds_20261213/_swarms/D4_load_limit/seed_2",
        3: "chapter5_seeds_20261213/_swarms/D4_load_limit/seed_3",
        4: "chapter5/_swarms/D4_load_limit/seed_4",
        42: "chapter5_seeds_20261213/_swarms/D4_load_limit/seed_42",
    },
    "D5_vacuum_floor": {
        1: "chapter5_seeds_20261213/_d5_repeat_sqp/_swarms/D5_vacuum_floor/seed_1",
        2: "chapter5_seeds_20261213/_d5_repeat_sqp/_swarms/D5_vacuum_floor/seed_2",
        3: "chapter5_seeds_20261213/_d5_repeat_sqp/_swarms/D5_vacuum_floor/seed_3",
        4: "chapter5_seeds_20261213/_d5_repeat_sqp/_swarms/D5_vacuum_floor/seed_4",
        42: "chapter5_seeds_20261213/_d5_repeat_sqp/_swarms/D5_vacuum_floor/seed_42",
    },
}

# A ground-constrained D2 seed replays its swarm, and a D2.1 seed's repeated SQP starts from the
# swarm's archive: the swarm's own row, with its run time, is in these files.
SWARM_ROW = {
    **{("D2_no_atmosphere", s): "chapter5_batch3/_swarms/D2_no_atmosphere/seed_%d/D2_no_atmosphere/"
                                "D2_no_atmosphere.json" % s for s in SEEDS},
    **{("D5_vacuum_floor", s): "chapter5_seeds_20261213/_swarms/D5_vacuum_floor/seed_%d/D5_vacuum_floor/"
                               "D5_vacuum_floor.json" % s for s in (1, 2, 3, 4)},
    ("D5_vacuum_floor", 42): "chapter5/_swarms/D5_vacuum_floor/seed_42/D5_vacuum_floor/D5_vacuum_floor.json",
}

# Variables that end on a bound of the search, from the bounds each swarm printed in its launch log
# (report_seeds.Run.on_bound, read 2026-12-20). The logs are not part of the archives.
ON_BOUND = {("A_exp_shooting", 42): "coast at its lower bound", ("A_apollo", 42): "coast at its lower bound",
            **{("D4_load_limit", s): r"$\theta_i$ at its upper bound" for s in SEEDS}}

NO_ATMOSPHERE = {"D2_no_atmosphere", "D5_vacuum_floor"}
AGREE_KG = 6.0                                        # seeds this close to the best are said to agree
SWARM_MISS = {"dv": 0.1, "dh": 10.0, "dg": 0.01}      # a swarm point further than this misses the orbit


class Run:
    """One archived flight of one seed (seed None: a grid flight, searched once)."""

    def __init__(self, case, seed, rel_root):
        self.case, self.seed = case, seed
        self.root = OUTPUT / rel_root
        from Archive.store import case_dir
        self.holder = case_dir(self.root, case)
        self.row = json.loads((self.holder / f"{case}.json").read_text(encoding="utf-8"))
        rel = SWARM_ROW.get((case, seed))
        self.swarm_row = (json.loads((OUTPUT / rel).read_text(encoding="utf-8")) if rel else self.row)

    def __repr__(self):
        return f"<Run {self.case} seed {self.seed}>"

    @cached_property
    def flight(self):
        """The archive as a plot-library Case."""
        c = _data.load(self.case, root=self.root)
        assert c is not None, (self.case, self.seed, self.root)
        return c

    # --- the row ----------------------------------------------------------------------------
    @property
    def prop(self):
        return float(self.row.get("prop_remaining_kg") or float("nan"))

    @property
    def orbit_ok(self):
        r = self.row
        return (not r.get("crashed") and (r.get("periapsis_km") or -1) > 0
                and abs(r["insertion_alt_km"] - TARGET_ALT_KM) * 1e3 < 10.0
                and abs(r["insertion_fpa_deg"]) < 1e-3)

    @property
    def swarm_prop(self):
        """Propellant left at the swarm's best point, before the SQP solve [kg]."""
        return self.row.get("search_local_prop_swarm")

    @cached_property
    def swarm_miss(self):
        """True when the swarm's best point misses the orbit by more than SWARM_MISS."""
        z = self.flight._z
        if "hybrid_hist_dv" not in z.files or not len(z["hybrid_hist_dv"]):
            return False
        dv, dh, dg = (float(z["hybrid_hist_" + k][-1]) for k in ("dv", "dh", "dg"))
        return abs(dv) > SWARM_MISS["dv"] or abs(dh) > SWARM_MISS["dh"] or abs(dg) > SWARM_MISS["dg"]

    @property
    def wall_h(self):
        return (self.swarm_row.get("wall_clock_s") or 0.0) / 3600.0

    @property
    def n_eval(self):
        return self.row.get("n_evaluations")

    @property
    def x(self):
        return self.flight.decision_vector

    @property
    def on_bound(self):
        return ON_BOUND.get((self.case, self.seed))

    def get(self, key):
        return self.row.get(key)

    # --- derived from the trajectory ----------------------------------------------------
    @cached_property
    def metrics(self):
        c = self.flight
        t, th = c.time, c.thrust
        end = c.insertion_index()
        powered = th[:end] > 0.0
        out = {"q_max_kpa": None, "t_qmax": None, "qa_max": None}
        if self.case not in NO_ATMOSPHERE:
            q = c.q[:end]
            a = np.abs(c.alpha_deg[:end])
            out["q_max_kpa"] = float(q.max() / 1e3)
            out["t_qmax"] = float(t[int(np.argmax(q))])
            out["qa_max"] = float(np.where(powered, q / 1e3 * a, 0.0).max())
        out["coast_s"] = float(sum(b - a for a, b in c.coast_intervals()))
        out["t_meco"], out["t_seco"] = c.t_meco, c.t_seco
        out["h_meco_km"] = float(np.interp(c.t_meco, t, c.alt_km))
        i0 = int(np.searchsorted(t, c.t_meco))
        out["h_low_km"] = float(c.alt_km[:end][i0:].min())
        gp = c.gamma_p
        out["gamma_p_deg"] = None if gp is None else math.degrees(gp)
        return out

    @property
    def budget(self):
        return self.flight.budget()


_RUNS = None


def runs():
    """Every final archive, 110 in all: five seeds for each of the 21 swarm flights, one for each grid flight."""
    global _RUNS
    if _RUNS is None:
        _RUNS = [Run(case, seed, rel) for case in FLIGHTS for seed, rel in ARCHIVES[case].items()]
    return _RUNS


def seeds_of(case):
    return [r for r in runs() if r.case == case]


def is_swarm(case):
    return None not in ARCHIVES[case]


def best(case):
    """The flight's result: its best seed among those that reach the orbit, else its one run."""
    rs = seeds_of(case)
    ok = [r for r in rs if r.orbit_ok]
    return max(ok, key=lambda r: r.prop) if ok else rs[0]


def spread(case):
    """Best minus worst seed [kg], or None for a grid flight."""
    if not is_swarm(case):
        return None
    ok = [r.prop for r in seeds_of(case) if r.orbit_ok]
    return max(ok) - min(ok)


def below_best(run):
    """How far a seed ends below its flight's best seed [kg]."""
    return best(run.case).prop - run.prop


def label(case, short=False):
    """The flight's name in the thesis: 'A, linear tangent', 'D2.1'; short: the law or the variant alone."""
    if case in THESIS_LABEL:
        lab = THESIS_LABEL[case]
        if case.startswith("D6"):
            lab += ", " + ("$q$" if case.endswith("_q") else r"$\tfrac{1}{2}\rho v^{3}$")
        return lab
    law = LAW_NAME[case[2:]]
    if short:
        return law
    return f"{case[0]}, " + (law if law.startswith("Apollo") else law[0].lower() + law[1:])
