import os
p = os.path.join(os.environ["T1_DIR"], "ea_ref_two_panel.py")
s = open(p, encoding="utf-8").read()
old1 = '''    fig = plt.figure(figsize=(COLUMN_IN, 5.55))
    # Axes boxes in figure fractions: (a) on top, (b) below it, legend at the foot.
    ax = fig.add_axes([0.150, 0.645, 0.700, 0.335])
    ax_b = fig.add_axes([0.150, 0.355, 0.795, 0.185])'''
new1 = '''    # Axes boxes in inches from the foot: legend (two columns), (b), then (a).
    height = 4.97
    fig = plt.figure(figsize=(COLUMN_IN, height))
    ax = fig.add_axes([0.150, 3.00 / height, 0.700, 1.86 / height])
    ax_b = fig.add_axes([0.150, 1.37 / height, 0.795, 1.03 / height])'''
old2 = '''    fig.legend(handles=legend, loc="lower center", ncol=1, fontsize=FS, frameon=False,
               bbox_to_anchor=(0.5, -0.005), handlelength=1.6, labelspacing=0.2,
               borderaxespad=0.1)'''
new2 = '''    fig.legend(handles=legend, loc="lower center", ncol=2, fontsize=FS, frameon=False,
               bbox_to_anchor=(0.5, -0.005), handlelength=1.2, handletextpad=0.4,
               columnspacing=0.8, labelspacing=0.2, borderaxespad=0.1)'''
for o, n in ((old1, new1), (old2, new2)):
    assert s.count(o) == 1
    s = s.replace(o, n)
open(p, "w", encoding="utf-8").write(s)
print("patched")
