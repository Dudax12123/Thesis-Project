import os, numpy as np
os.chdir(r"C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src")
from Plots.results_figures import _data, validation_falcon9 as vf
c = _data.load_many(["peg_baseline", "peg_vacuum", "pmp_baseline"], root=os.path.join("Output", "results_matrix_chapter6_20261007"))
for n in ("peg_baseline", "peg_vacuum"):
    k = c[n]; h = k.loss_histories(); i = k.cutoff_index()
    print(n, "grav %.0f drag %.1f" % (h["gravity"][-1], h["drag"][-1]), "meco", k.t_meco, "len", len(h["gravity"]), i)
k = c["peg_baseline"]; q = np.asarray(k.q) / 1e3; j = int(np.nanargmax(q)); print("PEG qmax %.1f kPa at %.1f s alt %.1f" % (q[j], k.time[j], k.alt_km[j]))
f = [f for f in vf.load_flights() if f.name == "intelsat_35e"][0]
t, qf = vf._q(f.time, f.v, f.alt_km); j = int(np.nanargmax(qf)); print("I35e qmax %.1f at %.1f" % (qf[j], t[j]), f.event("throttle_down_start"), f.event("throttle_down_end"), f.label)
