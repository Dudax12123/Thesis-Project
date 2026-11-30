r"""Ref / label / cite sweep of the thesis repo (no LaTeX toolchain here)."""
import glob, os, re
from collections import Counter

T = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
strip = lambda s: re.sub(r"(?<!\\)%.*", "", s)          # drop comments
files = glob.glob(os.path.join(T, "*.tex"))
tex = {f: strip(open(f, encoding="utf8").read()) for f in files}
alltex = "".join(tex.values())
labels = Counter(re.findall(r"\\label\{([^}]*)\}", alltex))
bib = set(re.findall(r"@\w+\{([^,\s]+),", open(os.path.join(T, "Thesis_Bibliography_DB.bib"), encoding="utf8").read()))
refs, cites = set(), set()
for g in re.findall(r"\\(?:eq|auto|page)?ref\{([^}]*)\}", alltex):
    refs.update(k.strip() for k in g.split(","))
for g in re.findall(r"\\cite[pt]?\{([^}]*)\}", alltex):
    cites.update(k.strip() for k in g.split(","))
print("missing refs:", sorted(refs - set(labels)))
print("missing cites:", sorted(cites - bib))
print("duplicate labels:", [k for k, v in labels.items() if v > 1])
