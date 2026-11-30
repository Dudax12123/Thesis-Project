import json, glob, io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    from content import REQUESTS
items = {it["id"]: it for r in REQUESTS for it in r["items"]}
st = {}
for f in glob.glob("store/reviews/*.json"):
    d = json.load(open(f, encoding="utf-8"))
    st[f.split("\\")[-1].split("/")[-1][:-5]] = d.get("data", d)
for k, it in items.items():
    s = st.get(k, {})
    flag = "done" if it.get("done") else "rej" if it.get("rejected") else "sup" if it.get("superseded") else "live"
    if flag != "done":
        print("@@", k, flag, s.get("decision"), repr(s.get("edited", ""))[:80], repr(s.get("note", ""))[:80])
