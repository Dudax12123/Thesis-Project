"""Compare the latest markdown export of the doc (found in the session transcript) with chapter5_baseline.md.

    python -X utf8 check.py <transcript.jsonl> <out.md>
"""
import base64, difflib, html, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
b = re.findall(r'bytes_b64\\*":\\*"([A-Za-z0-9+/=]{2000,})', open(sys.argv[1], encoding="utf8").read())[-1]
d = base64.b64decode(b).decode("utf8")
open(sys.argv[2], "w", encoding="utf8", newline="\n").write(d)
def norm(t):
    t = html.unescape(t)
    t = re.sub(r"@@FIG \S+|\[image: Figure [\d.]+\\?\]", "@@FIG", t)
    t = re.sub(r"\|(---\|)+|\| (--- \| ?)+", "|-|", t)
    t = "".join(p if p.startswith("```") else re.sub(r"\\([_*\[\]])", r"\1", p) for p in re.split(r"(```.*?```)", t, flags=re.S))
    return [x.strip() for x in t.split("\n") if x.strip() and not x.startswith("# ")]
a = norm(open(os.path.join(H, "chapter5_baseline.md"), encoding="utf8").read())
n = list(difflib.unified_diff(a, norm(d), lineterm="", n=0))
print("\n".join(n) if n else f"IDENTICAL: {len(a)} lines")
