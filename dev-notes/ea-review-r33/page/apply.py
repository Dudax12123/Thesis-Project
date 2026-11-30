"""Apply one text item's edits to the abstract: python apply.py T-1 [--dry]. Keeps each file's line endings."""
import json
import os
import sys

THESIS = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
HERE = os.path.dirname(os.path.abspath(__file__))
iid, dry = sys.argv[1], "--dry" in sys.argv
item = next(i for i in json.load(open(os.path.join(HERE, "items.json"), encoding="utf-8")) if i["id"] == iid)
for f, old, new in item["edits"]:
    p = os.path.join(THESIS, f)
    raw = open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    o, n = (old.replace("\n", "\r\n"), new.replace("\n", "\r\n")) if crlf else (old, new)
    c = raw.count(o)
    print(f, "occurrences:", c, "crlf:", crlf)
    if c != 1:
        sys.exit("abort: old text not unique")
    if not dry:
        open(p, "w", encoding="utf-8", newline="").write(raw.replace(o, n))
print("dry run" if dry else "applied")
