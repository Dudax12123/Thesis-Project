"""Cite / ref / label sweep over the thesis chapters."""
import glob
import os
import re

d = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
tex = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(d, "Thesis*.tex")))
bib = open(os.path.join(d, "Thesis_Bibliography_DB.bib"), encoding="utf-8").read()
keys = {k.strip() for g in re.findall(r"\\cite[pt]?\{([^}]*)\}", tex) for k in g.split(",")}
bk = re.findall(r"@\w+\{([^,\s]+),", bib)
print("cites", len(keys), "| missing", sorted(k for k in keys if k not in bk))
labels = re.findall(r"\\label\{([^}]*)\}", tex)
refs = {r for g in re.findall(r"\\(?:eq|auto)?ref\{([^}]*)\}", tex) for r in g.split(",")}
print("unresolved refs", sorted(r for r in refs - set(labels) if "#" not in r),
      "| dup labels", sorted({l for l in labels if labels.count(l) > 1}))
