#!/bin/bash
# Stage-2 drag + pressure thrust, coast bound 5000 s: every reference seed and the three gt rows.
S="C:/Users/eduar/AppData/Local/Temp/claude/C--Users-eduar--claude-spares-spare-9wmYcP/3c8c507c-88fe-46d5-bd42-353ca7c6ce64/scratchpad/c5000"
PY=C:/Users/eduar/miniforge3/envs/pygmo-env/python.exe
SRC=C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src/Output
O=$SRC/s2aero_c5000_20261025
mkdir -p $O/pmp $O/gt
export PYTHONIOENCODING=utf-8 OPENBLAS_NUM_THREADS=1 S2_DRAG=1 S2_THRUST=pressure
for c in pmp_baseline pmp_vacuum pmp_norot; do for s in 1 2 3 4 42; do
  ST=$SRC/pmp_budget_750x1500/$c/seed_$s/$c/$c.npz
  $PY -u $S/polish_s2aero.py 5000 --case $c --no-swarm --start $ST --archive-out $O/pmp/$c/seed_$s --tag s${s}c5000 > $O/pmp/${c}_s$s.log 2>&1 &
done; done
for c in gt_baseline gt_norot gt_sea_level_engine; do
  $PY -u $S/refine_law_s2aero.py $c 5000 $SRC/results_matrix_launchsite_20261006 $O/gt/$c > $O/gt/$c.log 2>&1 &
done
wait
echo ALLDONE > $O/done.txt
