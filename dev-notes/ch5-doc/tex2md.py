"""Chapter 5 LaTeX -> the markdown of the editable doc (baseline that the user's edits are compared with).

    python -X utf8 tex2md.py   -> chapter5_baseline.md beside this file
"""
import os
import re

H = os.path.dirname(os.path.abspath(__file__))
R = "C:/Users/eduar/Desktop/Tese/Thesis_Overleaf/"
read = lambda f: re.sub(r"(?<!\\)%.*", "", open(R + f + ".tex", encoding="utf8").read().replace("\r\n", "\n"))

# (Chapters 6 and 7 are commented out in Thesis.tex; they are read here so that references to them resolve)
# ---- numbers of every label, from the order of the included files
num = {}
kind = {}
chap = 0
for f in re.findall(r"\\input\{(Thesis_\w+)\}|(\\appendix)", re.sub(r"(?m)^\s*%(?!\\input\{Thesis_(?:Results|Conclusions)).*", "", open(R + "Thesis.tex", encoding="utf8").read())):
    if f[1]:
        chap = 0; app = True
        continue
    t = read(f[0])
    if "\\chapter{" not in t:
        continue
    app = "Appendix" in f[0]
    c = dict(s=0, ss=0, sss=0, figure=0, table=0, equation=0)
    cur, env = "", []
    pat = re.compile(r"\\(chapter|section|subsection|subsubsection)(\*?)\{|\\begin\{(figure|table|equation|align|gather|subequations)\*?\}"
                     r"|\\end\{(figure|table|equation|align|gather|subequations)\*?\}|\\caption\b|\\label\{([^}]*)\}|(\\\\)|\\(?:nonumber|notag)")
    sub = None
    for m in pat.finditer(t):
        if m[1] and not m[2]:
            if m[1] == "chapter":
                chap += 1; ch = chr(64 + chap) if app else str(chap); cur = ch
                c = dict.fromkeys(c, 0)
            elif m[1] == "section":
                c["s"] += 1; c["ss"] = c["sss"] = 0; cur = f"{ch}.{c['s']}"
            elif m[1] == "subsection":
                c["ss"] += 1; c["sss"] = 0; cur = f"{ch}.{c['s']}.{c['ss']}"
            else:
                c["sss"] += 1; cur = f"{ch}.{c['s']}.{c['ss']}.{c['sss']}"
        elif m[3]:
            env.append([m[3], cur])
            if m[3] == "subequations":
                c["equation"] += 1; sub = [c["equation"], 0]; cur = f"{ch}.{sub[0]}"
            elif m[3] in ("equation", "align", "gather"):
                if sub: sub[1] += 1; cur = f"{ch}.{sub[0]}{chr(96 + sub[1])}"
                else: c["equation"] += 1; cur = f"{ch}.{c['equation']}"
        elif m[6] and env and env[-1][0] in ("align", "gather"):
            if sub: sub[1] += 1; cur = f"{ch}.{sub[0]}{chr(96 + sub[1])}"
            else: c["equation"] += 1; cur = f"{ch}.{c['equation']}"
        elif m[4]:
            e = env.pop(); cur = e[1]
            if m[4] == "subequations": sub = None
        elif m[0].startswith("\\caption") and env and env[-1][0] in ("figure", "table"):
            c[env[-1][0]] += 1; cur = f"{ch}.{c[env[-1][0]]}"
        elif m[5]:
            num[m[5]] = cur

# ---- inline maths to plain symbols
G = dict(alpha="α", gamma="γ", Delta="Δ", theta="θ", lambda_="λ", eta="η", eta_="η")
def math(s):
    s = re.sub(r"\\mathbf\{(\w)\}", r"\1", s)
    s = s.replace("\\boldsymbol{\\lambda}", "λ").replace("\\dot\\theta", "θ̇").replace("\\dot\\gamma", "γ̇")
    s = re.sub(r"\\mathrm\{(\w+)\}", r"\1", s)
    s = re.sub(r"\\qty\{([^}]*)\}\{([^}]*)\}", lambda m: qty(m[1], m[2]), s)
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    for a, b in dict(alpha="α", gamma="γ", Delta="Δ", theta="θ", lambda_="λ", eta="η").items():
        s = s.replace("\\" + a.rstrip("_"), b)
    s = re.sub(r"[_]\{([^}]*)\}", r"_\1", s)
    return s.replace("\\%", "%").replace("\\,", " ").replace("\\;", " ").replace("\\ ", " ").replace("$", "").strip()
def unit(u):
    return {"\\km": "km", "\\s": "s", "\\per\\radian": "rad⁻¹", "\\radian": "rad", "\\percent": "%"}[u.strip()]
def qty(a, u):
    return f"{a}{'' if u.strip() == chr(92)+'percent' else ' '}{unit(u)}"
bib = lambda ks: "[" + ", ".join(k.strip() for k in ks.split(",")) + "]"
def inl(s):
    s = re.sub(r"\\footnotemark", "*", s)
    s = re.sub(r"\\qtyrange\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}", lambda m: f"{m[1]}–{qty(m[2], m[3])}", s)
    s = re.sub(r"\$([^$]*)\$", lambda m: math(m[1]), s)
    s = re.sub(r"\\qty\{([^}]*)\}\{([^}]*)\}", lambda m: qty(m[1], m[2]), s)
    s = re.sub(r"\\unit\{([^}]*)\}", lambda m: unit(m[1]), s)
    s = re.sub(r"~?\\cite\{([^}]*)\}", lambda m: " " + bib(m[1]), s)
    s = re.sub(r"\\eqref\{([^}]*)\}", lambda m: f"({num[m[1]]})", s)
    s = re.sub(r"\\ref\{([^}]*)\}", lambda m: num[m[1]], s)
    s = re.sub(r"\\emph\{([^}]*)\}", r"*\1*", s)
    s = re.sub(r"\\textbf\{([^}]*)\}", r"\1", s)
    s = s.replace("``", "“").replace("''", "”").replace("--", "–").replace("–-", "—").replace("~", " ")
    return re.sub(r"\s+", " ", re.sub(r" ,", ",", s)).strip()

t = read("Thesis_Implementation")
out = []
def fig(m):
    b = m[0]; l = re.search(r"\\label\{([^}]*)\}", b)[1]
    cap = re.search(r"\\caption\{(.*)\}\s*\\label", b, re.S)[1]
    return f"\n\n@@FIG {re.search(r'Figures/([^}]*)', b)[1]}\n\nFigure {num[l]}: {inl(cap)}\n\n"
def tab(m):
    b = m[0]; l = re.search(r"\\label\{([^}]*)\}", b)[1]
    cap = re.search(r"\\caption\{(.*)\}\s*\\label", b, re.S)[1]
    body = re.search(r"\\begin\{tabular\}(?:\{(?:[^{}]|\{[^}]*\})*\})(.*)\\end\{tabular\}", b, re.S)[1]
    body = re.sub(r"\\(top|mid|bottom)rule", "", body)
    rows = [[inl(x) for x in r.split("&")] for r in body.split("\\\\") if r.strip()]
    md = ["| " + " | ".join(r) + " |" for r in rows]
    md.insert(1, "|" + "---|" * len(rows[0]))
    return f"\n\nTable {num[l]}: {inl(cap)}\n\n" + "\n".join(md) + "\n\n"
EQ = []
def eq(m):
    l = re.search(r"\\label\{([^}]*)\}", m[0])[1]
    EQ.append("```latex\n" + re.sub(r"\s+", " ", re.sub(r"\\label\{[^}]*\}", "", m[1])).strip() + f" \\tag{{{num[l]}}}\n```")
    return f"\n\n@@EQ{len(EQ)-1}\n\n"
t = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", eq, t, flags=re.S)
parts = re.split(r"(\\begin\{figure\}.*?\\end\{figure\}|\\begin\{table\}.*?\\end\{table\})", t, flags=re.S)
t = ""
for p in parts:
    t += fig([p]) if p.startswith("\\begin{figure") else tab([p]) if p.startswith("\\begin{table") else p
s = ss = 0
for para in re.split(r"\n\s*\n", re.sub(r"(\\(?:sub)?section\{[^}]*\}(?:\s*\\label\{[^}]*\})*|\\begin\{itemize\}|\\end\{itemize\}|\\chapter\{.*)", r"\n\n\1\n\n", t)):
    para = para.strip()
    if not para or para.startswith("\\chapter") or para in ("\\begin{itemize}", "\\end{itemize}"):
        continue
    m = re.match(r"\\(sub)?section\{([^}]*)\}", para)
    if m:
        if m[1]: ss += 1
        else: s += 1; ss = 0
        out.append(("### " if m[1] else "## ") + f"5.{s}{'.' + str(ss) if m[1] else ''} {inl(m[2])}")
    elif para.startswith("\\item"):
        out.append("\n".join("- " + inl(x) for x in para.split("\\item") if x.strip()))
    elif para.startswith("@@EQ"):
        out.append(EQ[int(para[4:])])
    elif para.startswith(("@@", "| ")):
        out.append(para)
    elif para.startswith("\\footnotetext{"):
        fn, rest = para.rsplit("}", 1)
        out.append("*Footnote of Table:* " + inl(fn[14:]))
    elif re.fullmatch(r"(\\label\{[^}]*\}\s*)+", para):
        continue
    else:
        out.append(inl(para))
md = "\n\n".join(out) + "\n"
md = "".join(p if p.startswith("```latex") else p.replace("Δ t_", "Δt_").replace("T_\\max", "T_max")
             for p in re.split(r"(```latex.*?```)", md, flags=re.S))
open(os.path.join(H, "chapter5_baseline.md"), "w", encoding="utf8", newline="\n").write(md)
print(md)
print("LEFT:", sorted(set(re.findall(r"\\[a-zA-Z]+", re.sub(r"```.*?```", "", md, flags=re.S)))))
