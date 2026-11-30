"""Draft T-1: run ea_peg_three.py's function in extended_abstract's namespace; extended_abstract.py untouched."""
import os

from Plots.results_figures import _data, extended_abstract as ea, _style as st

st.use_thesis_style()
cases = _data.load_many(["pmp_baseline", "peg_baseline", "peg_direct", "peg_vacuum"], root=os.path.join("Output", "results_matrix_chapter6_20261007"))
H = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.environ["T1_DIR"]
src = open(os.path.join(os.environ["T1_DIR"], "ea_peg_three.py"), encoding="utf-8").read()
ns = dict(vars(ea))
exec(src, ns)
ns["ea_peg"](cases)
