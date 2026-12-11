"""The four suite plots on deck slides 7 and 8, at slide-size fonts.

Draws them through report.draw_suite (the Plots/new_metrics plots, read from each
archive) into a scratch folder, then copies them next to the other deck figures:

    pygmo-env python make_suite_figures.py <scratch_dir>
"""
import os
import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIG = Path(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Output_Plots\chapter5_report_batch1_20261210\deck")

os.environ["CH5_BATCH"] = "1"                 # the deck is about the first batch (2026-12-10)
spec = importlib.util.spec_from_file_location("report", HERE.parent / "report.py")
rep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rep)
rep.OUT = Path(sys.argv[1])
rep.SUITE_RC = {"font.size": 24, "axes.titlesize": 26, "axes.labelsize": 24, "legend.fontsize": 21,
                "xtick.labelsize": 22, "ytick.labelsize": 22}

runs = {r.key: r for r in rep.finished_runs()}
for key, name, dst in (("C_linear_tangent_s42", "aero", "deck_aero_C_linear_tangent.png"),
                       ("A_peg_new", "aero", "deck_aero_A_peg_new.png"),
                       ("D1_rotation_s42", "pseudo", "deck_pseudo_D1.png"),
                       ("D1_rotation_s42", "cross_force", "deck_crossforce_D1.png")):
    paths, _ = rep.draw_suite(runs[key])
    shutil.copy(paths[name], FIG / dst)
    print(dst)
