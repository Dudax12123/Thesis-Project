import io, contextlib, sys
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    from content import REQUESTS
for r in REQUESTS:
    for it in r["items"]:
        if it["id"].startswith("AT-"):
            print("=====", it["id"], it["where"]); print("TITLE:", it["title"]); print("WHY:", it["why"]); print("REC:", it["rec"])
            for e in it.get("edits", []):
                print("--- FILE", e[0]); print("OLD<<<"+e[1]+">>>"); print("NEW<<<"+e[2]+">>>")
