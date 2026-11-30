import json, subprocess, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import content as C
import pre_content as P

tex = open(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\literature-review-2026-11-22\proposed_litreview.tex", encoding="utf8").read()
commit = subprocess.run(["git", "-C", r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf", "rev-parse", "--short", "HEAD"],
                        capture_output=True, text=True).stdout.strip()
data = {"audit": C.AUDIT, "cand": C.CANDIDATES, "q": C.QUESTIONS, "pre": P.PRE, "preGrey": P.PRE_GREY_NOTES, "prePat": P.PRE_PATTERN}
page = open(os.path.join(here, "template.html"), encoding="utf8").read()
safe = lambda s: s.replace("</", "<\\/")
page = page.replace("__DATA__", safe(json.dumps(data, ensure_ascii=False)))
page = page.replace("__LATEX__", safe(json.dumps(tex, ensure_ascii=False)))
tex2 = open(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\literature-review-2026-11-22\proposed_prelim_review.tex", encoding="utf8").read()
page = page.replace("__LATEX2__", safe(json.dumps(tex2, ensure_ascii=False)))
tex3 = open(r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\dev-notes\literature-review-2026-11-22\proposed_bridge.tex", encoding="utf8").read()
page = page.replace("__LATEX3__", safe(json.dumps(tex3, ensure_ascii=False)))
page = page.replace("__COMMIT__", commit)
open(os.path.join(here, "chapter1_literature_audit.html"), "w", encoding="utf8").write(page)
print("built", len(page), "bytes at", commit, "| audit", len(C.AUDIT), "| cand", len(C.CANDIDATES), "| q", len(C.QUESTIONS), "| pre", len(P.PRE))
