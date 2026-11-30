"""Preview PDF of the Chapter 5 draft without LaTeX: draft .tex -> HTML -> headless Edge.

Not a LaTeX build: layout and page breaks differ from Overleaf. Numbers of sections, figures, tables and equations
are counted from the thesis sources; citation numbers are local to this preview.
"""
import base64, html, io, os, re, subprocess, sys, tempfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import mathtext
from matplotlib.font_manager import FontProperties

HERE = os.path.dirname(os.path.abspath(__file__))
THESIS = "C:/Users/eduar/Desktop/Tese/Thesis_Overleaf/"
OUT = os.path.join(HERE, "Chapter5_draft.pdf")
plt.rcParams.update({"mathtext.fontset": "stix", "svg.fonttype": "path"})


def nocomment(s):
    s = re.sub(r"\\begin\{comment\}.*?\\end\{comment\}", "", s, flags=re.S)
    return "\n".join(re.sub(r"(?<!\\)%.*", "", l) for l in s.split("\n"))


raw = open(os.path.join(HERE, "Thesis_Implementation_draft.tex"), encoding="utf-8").read()

# ---------------------------------------------------------------- label numbers
CHAPTERS = [("1", "Thesis_Introduction"), ("2", "Thesis_Ascent_Background"), ("3", "Thesis_Guidance"),
            ("4", "Thesis_Optimization_Background"), ("5", None), ("6", "Thesis_Results"),
            ("A", "Thesis_Appendix_Capabilities")]
TOK = re.compile(r"\\(chapter|section|subsection|subsubsection)(\*?)\{|\\(begin|end)\{(equation|align|subequations|figure|table)\}"
                 r"|\\label\{([^}]*)\}|\\caption|\\\\")
LABELS = {}
for ch, name in CHAPTERS:
    s = nocomment(raw if name is None else open(THESIS + name + ".tex", encoding="utf-8").read())
    sec = [0, 0, 0]
    n = {"equation": 0, "figure": 0, "table": 0}
    cur, env, sub, letter = ch, [], False, 0
    for m in TOK.finditer(s):
        if m.group(1):
            if m.group(1) == "chapter":
                cur = ch
            elif not m.group(2):
                d = ["section", "subsection", "subsubsection"].index(m.group(1))
                sec[d] += 1
                sec[d + 1:] = [0] * (2 - d)
                cur = ".".join([ch] + [str(v) for v in sec[:d + 1]])
        elif m.group(3):
            b, e = m.group(3) == "begin", m.group(4)
            if e == "subequations":
                sub, letter = b, 0
                if b:
                    n["equation"] += 1
                    cur = "%s.%d" % (ch, n["equation"])
            elif e in ("equation", "align"):
                if b:
                    env.append(e)
                    if sub:
                        letter += 1
                        cur = "%s.%d%s" % (ch, n["equation"], chr(96 + letter))
                    else:
                        n["equation"] += 1
                        cur = "%s.%d" % (ch, n["equation"])
                else:
                    env.pop()
            elif b:
                env.append(e)
            else:
                env.pop()
        elif m.group(0) == "\\caption":
            kind = env[-1] if env else "figure"
            n[kind] += 1
            cur = "%s.%d" % (ch, n[kind])
        elif m.group(0) == "\\\\":
            if env and env[-1] == "align":
                if sub:
                    letter += 1
                    cur = "%s.%d%s" % (ch, n["equation"], chr(96 + letter))
                else:
                    n["equation"] += 1
                    cur = "%s.%d" % (ch, n["equation"])
        else:
            LABELS[m.group(5)] = cur


def refnum(label):
    return LABELS.get(label, "??")


# ---------------------------------------------------------------- math
_cache = {}


def msvg(tex, size=11.0):
    t = tex.strip()
    for a, b in ((r"\bigl", ""), (r"\bigr", ""), (r"\,", r"\ "), (r"\;", r"\ \ "), (r"\!", ""),
                 (r"\boldsymbol", r"\mathbf"), (r"\text{", r"\mathrm{"), (r"\mathbf{\lambda}", r"\lambda"),
                 (r"\emph", r"\mathit"), (r"\%", r"\%")):
        t = t.replace(a, b)
    t = " ".join(t.split())
    key = (t, size)
    if key not in _cache:
        prop = FontProperties(size=size)
        parser = mathtext.MathTextParser("path")
        w, h, depth = parser.parse("$%s$" % t, dpi=72, prop=prop)[:3]
        fig = plt.figure(figsize=(w / 72, h / 72))
        fig.text(0, depth / h, "$%s$" % t, fontproperties=prop)
        buf = io.StringIO()
        fig.savefig(buf, format="svg", transparent=True)
        plt.close(fig)
        svg = buf.getvalue()
        svg = svg[svg.index("<svg"):]
        svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
        # ids must be unique across the page
        pre = "m%d_" % len(_cache)
        svg = re.sub(r'id="', 'id="' + pre, svg)
        svg = svg.replace('href="#', 'href="#' + pre).replace("url(#", "url(#" + pre)
        svg = svg.replace("<svg ", '<svg style="vertical-align:%.2fpt" ' % -depth, 1)
        _cache[key] = svg
    return _cache[key]


UNITS = {r"\s": "s", r"\km": "km", r"\kg": "kg", r"\radian": "rad", r"\percent": "%"}
cites = []


def inline(s):
    keep = []

    def hold(x):
        keep.append(x)
        return "\x00%d\x00" % (len(keep) - 1)

    def unit(u):
        for a, b in UNITS.items():
            u = u.replace(a, b)
        return u

    # a \qty inside math stays part of the formula
    s = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", lambda m: "$%s$" % re.sub(
        r"\\qty\{([^}]*)\}\{([^}]*)\}", lambda q: "%s\\ \\mathrm{%s}" % (q[1], unit(q[2])), m[1]), s, flags=re.S)
    s = re.sub(r"\\qtyrange\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}",
               lambda m: hold("%s–%s&#8239;%s" % (m[1], m[2], unit(m[3]))), s)
    s = re.sub(r"\\qty\{([^}]*)\}\{([^}]*)\}", lambda m: hold("%s&#8239;%s" % (m[1], unit(m[2]))), s)
    s = re.sub(r"~?\\unit\{([^}]*)\}", lambda m: hold("&#8239;" + unit(m[1])), s)
    s = re.sub(r"(?<!\\)\$(.+?)(?<!\\)\$", lambda m: hold(msvg(m[1])), s, flags=re.S)
    s = re.sub(r"\\eqref\{([^}]*)\}", lambda m: hold("(%s)" % refnum(m[1])), s)
    s = re.sub(r"\\ref\{([^}]*)\}", lambda m: hold(refnum(m[1])), s)

    def cite(m):
        nums = []
        for k in (x.strip() for x in m[1].split(",")):
            if k not in cites:
                cites.append(k)
            nums.append(cites.index(k) + 1)
        return hold("[%s]" % ", ".join(map(str, sorted(nums))))

    s = re.sub(r"~?\\cite\{([^}]*)\}", lambda m: " " + cite(m), s)
    s = html.escape(s, quote=False)
    s = s.replace("---", "—").replace("--", "–").replace("~", "&nbsp;").replace("\\%", "%")
    for _ in range(2):
        s = re.sub(r"\\emph\{([^{}]*)\}", r"<em>\1</em>", s)
        s = re.sub(r"\\textbf\{([^{}]*)\}", r"<b>\1</b>", s)
        s = re.sub(r"\\texttt\{([^{}]*)\}", r"<code>\1</code>", s)
    s = re.sub(r"\\textcolor\{red\}\{(.*)\}", r'<span class="red">\1</span>', s, flags=re.S)
    while "\x00" in s:
        s = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m[1])], s)
    return s


def braced(s, start):
    depth, i = 1, start
    while depth:
        depth += {"{": 1, "}": -1}.get(s[i], 0) if s[i - 1] != "\\" else 0
        i += 1
    return s[start:i - 1], i


# ---------------------------------------------------------------- body
# keep %CHECK comments as visible notes
def checks(text):
    out, note = [], []
    for line in text.split("\n"):
        st = line.strip()
        if st.startswith("% CHECK"):
            note = [st[len("% CHECK:"):].strip()]
        elif note and st.startswith("%"):
            note.append(st.lstrip("% "))
        else:
            if note:
                out += ["", "@@CHECK " + " ".join(note), ""]
                note = []
            out.append(line)
    return "\n".join(out)


body = nocomment(checks(raw))
body = body[body.index("\\chapter"):]
foot = []
m = re.search(r"\\footnotetext\{", body)
if m:
    txt, end = braced(body, m.end())
    foot.append(txt)
    body = body[:m.start()] + body[end:]
body = re.sub(r"(\\(?:chapter|section|subsection)\{[^\n]*\})", r"\n\n\1\n\n", body)
body = re.sub(r"(\\begin\{(figure|table|equation|itemize)\})", r"\n\n\1", body)
body = re.sub(r"(\\end\{(figure|table|equation|itemize)\})", r"\1\n\n", body)

parts, buf, depth = [], [], 0
for line in body.split("\n"):
    depth += len(re.findall(r"\\begin\{(?:figure|table|equation|itemize)\}", line))
    depth -= len(re.findall(r"\\end\{(?:figure|table|equation|itemize)\}", line))
    if not line.strip() and depth == 0:
        if buf:
            parts.append("\n".join(buf).strip())
            buf = []
    else:
        buf.append(line)
if buf:
    parts.append("\n".join(buf).strip())

H = []
for p in parts:
    p = re.sub(r"^(\\label\{[^}]*\}\s*)+", "", p).strip()
    if not p:
        continue
    lab = re.search(r"\\label\{([^}]*)\}", p)
    if p.startswith("@@CHECK"):
        H.append('<div class="check"><b>Open point.</b> %s</div>' % html.escape(p[8:]))
    elif p.startswith("\\chapter"):
        H.append('<h1><span>Chapter 5</span>%s</h1>' % re.search(r"\{(.*)\}", p)[1])
    elif p.startswith(("\\section", "\\subsection")):
        tag = "h3" if p.startswith("\\subsection") else "h2"
        title = re.search(r"section\{(.*)\}", p)[1]
        # the label follows the heading in the source
        pos = raw.index("section{%s}" % title)
        num = refnum(re.search(r"\\label\{([^}]*)\}", raw[pos:])[1])
        H.append("<%s>%s&emsp;%s</%s>" % (tag, num, inline(title), tag))
    elif p.startswith("\\begin{figure}"):
        g = re.search(r"\\includegraphics\[width=([0-9.]*)\\linewidth\]\{Figures/([^}]*)\}", p)
        width = float(g[1] or 1) * 100
        path = os.path.join(HERE, "figures", g[2])
        new = os.path.exists(path)
        if not new:
            path = THESIS + "Figures/" + g[2]
        cap, _ = braced(p, p.index("\\caption{") + 9)
        data = base64.b64encode(open(path, "rb").read()).decode()
        H.append('<figure><img style="width:%.0f%%" src="data:image/png;base64,%s"><figcaption><b>Figure %s:</b> %s%s</figcaption></figure>'
                 % (width, data, refnum(lab[1]), inline(cap),
                    ' <span class="new">new figure</span>' if new else ""))
    elif p.startswith("\\begin{table}"):
        cap, _ = braced(p, p.index("\\caption{") + 9)
        tab = re.search(r"\\toprule(.*)\\bottomrule", p, flags=re.S)[1]
        rows = []
        for i, chunk in enumerate(tab.split("\\midrule")):
            for r in [r for r in chunk.split("\\\\") if r.strip()]:
                r = r.replace("\\footnotemark", "@@FN")
                cells = [inline(c.strip()).replace("@@FN", "<sup>1</sup>") for c in re.split(r"(?<!\\)&", r)]
                t = "th" if i == 0 else "td"
                rows.append("<tr>%s</tr>" % "".join("<%s>%s</%s>" % (t, c, t) for c in cells))
        note = ""
        if "footnotemark" in p and foot:
            note = '<div class="foot"><sup>1</sup> %s</div>' % inline(foot[0])
        H.append('<div class="tab"><div class="cap"><b>Table %s:</b> %s</div><table>%s</table>%s</div>'
                 % (refnum(lab[1]), inline(cap), "".join(rows), note))
    elif p.startswith("\\begin{equation}"):
        eq = p.replace("\\begin{equation}", "").replace("\\end{equation}", "")
        eq = re.sub(r"\\label\{[^}]*\}", "", eq)
        um = re.search(r"~?\\unit\{([^}]*)\}", eq)
        eq = re.sub(r"~?\\unit\{[^}]*\}", "", eq)
        H.append('<div class="eq"><div>%s</div><span>(%s)</span></div>' % (msvg(eq, 11.5), refnum(lab[1])))
    elif p.startswith("\\begin{itemize}"):
        items = p.replace("\\begin{itemize}", "").replace("\\end{itemize}", "").split("\\item")[1:]
        # a blank line inside an item starts a new paragraph, as in LaTeX
        H.append("<ul>%s</ul>" % "".join("<li>%s</li>" % "".join(
            "<p>%s</p>" % inline(par.strip()) for par in re.split(r"\n\s*\n", i.strip())) for i in items))
    else:
        p = re.sub(r"\\label\{[^}]*\}", "", p)
        H.append("<p>%s</p>" % inline(p))

# ---------------------------------------------------------------- references
bib = open(THESIS + "Thesis_Bibliography_DB.bib", encoding="utf-8").read()


def field(entry, name):
    m = re.search(r"\b%s\s*=\s*[{\"]" % name, entry, flags=re.I)
    if not m:
        return ""
    i, d = m.end(), 1
    while i < len(entry):
        if entry[i] == "{":
            d += 1
        elif entry[i] in '}"':
            if entry[i] == "}" or d == 1:
                d -= 1
        if d == 0:
            break
        i += 1
    return re.sub(r"[{}\\]", "", entry[m.end():i]).strip()


refs = []
for k in cites:
    m = re.search(r"@\w+\s*\{\s*%s\s*,(.*?)(?=\n@|\Z)" % re.escape(k), bib, flags=re.S)
    e = m[1] if m else ""
    refs.append("<li>%s</li>" % html.escape(". ".join(v for v in (field(e, "author"), field(e, "title"), field(e, "year")) if v)))

CSS = """
@page { size: A4; margin: 25mm 25mm 22mm; @bottom-center { content: counter(page); font: 10pt Cambria, serif; } }
body { font: 11pt/1.45 Cambria, 'STIXGeneral', serif; color: #111; margin: 0; }
h1 { font-size: 20pt; margin: 0 0 14pt; } h1 span { display: block; font-size: 15pt; margin-bottom: 6pt; }
h2 { font-size: 14pt; margin: 18pt 0 8pt; break-after: avoid; } h3 { font-size: 12pt; margin: 14pt 0 6pt; break-after: avoid; }
p { text-align: justify; margin: 0 0 8pt; orphans: 2; widows: 2; } li { margin-bottom: 4pt; text-align: justify; }
figure { margin: 10pt 0; text-align: center; break-inside: avoid; } img { max-height: 215mm; object-fit: contain; }
figcaption, .cap { font-size: 10pt; text-align: center; margin: 5pt 0; }
.tab { break-inside: avoid; margin: 10pt 0; }
table { border-collapse: collapse; margin: 0 auto; font-size: 10pt; border-top: 1.2pt solid #000; border-bottom: 1.2pt solid #000; }
th { border-bottom: .7pt solid #000; text-align: left; } th, td { padding: 2pt 7pt; vertical-align: top; text-align: left; }
.foot { font-size: 10pt; margin-top: 6pt; border-top: .5pt solid #999; padding-top: 3pt; }
.eq { display: flex; align-items: center; margin: 9pt 0; break-inside: avoid; } .eq div { flex: 1; text-align: center; }
.red { color: #c00; }
.check { background: #fff4c2; border-left: 3pt solid #d9a400; padding: 4pt 8pt; margin: 8pt 0; font: 10pt/1.35 Arial, sans-serif; }
.new { background: #d9ecff; font: 10pt Arial, sans-serif; padding: 0 4pt; }
.banner { font: 10pt Arial, sans-serif; color: #555; border-bottom: .5pt solid #999; margin-bottom: 14pt; padding-bottom: 5pt; }
"""
banner = ('<div class="banner">Draft preview, not a LaTeX build: page breaks and fonts differ from Overleaf. Reference numbers '
          '[n] are local to this file. Yellow boxes are open points and are not part of the text.</div>')
page = ('<!doctype html><meta charset="utf-8"><title>Chapter 5 draft</title><style>%s</style>%s%s'
        '<h2>References cited in this draft</h2><ol>%s</ol>' % (CSS, banner, "\n".join(H), "".join(refs)))
htm = os.path.join(HERE, "Chapter5_draft.html")
open(htm, "w", encoding="utf-8").write(page)

visible = re.sub(r"<svg.*?</svg>", "", page, flags=re.S)
visible = re.sub(r"<style>.*?</style>", "", visible, flags=re.S)
visible = re.sub(r"<[^>]+>", " ", visible)
print("leftover LaTeX:", sorted(set(re.findall(r"\\[A-Za-z]+", visible))), "| unresolved:", visible.count("??"))
subprocess.run(["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "--headless", "--disable-gpu",
                "--user-data-dir=" + tempfile.mkdtemp(prefix="ch5pdf_"),
                "--no-pdf-header-footer", "--allow-file-access-from-files", "--print-to-pdf=" + OUT,
                "file:///" + htm.replace("\\", "/")], check=True, capture_output=True, timeout=180)
import pypdf
print(OUT, len(pypdf.PdfReader(OUT).pages), "pages")
