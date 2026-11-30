r"""Build the "Extended Abstract Review" page.

python build.py -> ea-review.html (publish), mock.html (local test), items.json (for apply.py)
Format: the Gravity Turn Coast Bound page (session d07cfbf8, gtbound/): same template CSS,
page.js and db fields (reviews/<id>: decision approve/edit/reject/'', edited, note, at).
"""
import difflib
import html
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THESIS = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf"
sys.path.insert(0, HERE)
import content as C  # noqa: E402

SHORT = {"ExtendedAbstract_abstr.tex": "Abstract", "ExtendedAbstract_intro.tex": "§1 Introduction",
         "ExtendedAbstract_backg.tex": "§2 Background", "ExtendedAbstract_imple.tex": "§3 Implementation",
         "ExtendedAbstract_resul.tex": "§4 Results", "ExtendedAbstract_concl.tex": "§5 Conclusions",
         "ExtendedAbstract.tex": "Main file", "ExtendedAbstract_ref_db.bib": "Bibliography"}


def read(f):
    with open(os.path.join(THESIS, f), encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def esc(s):
    return html.escape(s, quote=True)


def diff_html(old, new):
    tok = lambda s: __import__("re").findall(r"\s+|[^\s]+", s)
    a, b = tok(old), tok(new)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(esc("".join(a[i1:i2])))
        else:
            if i2 > i1:
                out.append("<del>" + esc("".join(a[i1:i2])) + "</del>")
            if j2 > j1:
                out.append("<ins>" + esc("".join(b[j1:j2])) + "</ins>")
    return "".join(out)


errors, resolved = [], []


def decide(iid, rec, seed=None):
    return f"""
    <div class="decide">
      <div class="acts" role="group" aria-label="Decision for {iid}">
        <button type="button" class="dec" data-d="approve" aria-pressed="false">Approve</button>
        <button type="button" class="dec" data-d="edit" aria-pressed="false">Edit</button>
        <button type="button" class="dec" data-d="reject" aria-pressed="false">Reject</button>
        <button type="button" class="implement">Implement this item</button>
        <p class="impl-msg" aria-live="polite"></p>
      </div>
      <div class="editbox" hidden>
        <label class="lab" for="ed-{iid}">{"Your version of the proposed text (edit it here)" if seed else "Your version of the recommendation"}</label>
        <textarea id="ed-{iid}" class="ed{' tex' if seed else ''}" data-seed="{esc(seed or rec)}"></textarea>
      </div>
      <label class="lab" for="nt-{iid}">Notes for the implementation</label>
      <textarea id="nt-{iid}" class="nt" placeholder="Anything I should take into account when I implement this item"></textarea>
      <p class="save" aria-live="polite"></p>
    </div>"""


def seed_text(edits):
    """The proposed text, for the Edit box: each edit's new text, headed by its
    place when there are several, so the user edits the text itself."""
    news = [(f, new) for f, _old, new in edits if new]
    if not news:
        return None
    if len(news) == 1:
        return news[0][1]
    head = "% --- edit {} of {} ({}) ---"
    nl = chr(10)
    return (nl * 2).join(head.format(i + 1, len(news), os.path.basename(f)) + nl + new
                         for i, (f, new) in enumerate(news))


def card(it):
    edits = it.get("edits", [])
    blocks = []
    for f, old, new in edits:
        done = it.get("done") and not it.get("rejected")
        n = 1 if it.get("rejected") or it.get("superseded") else read(f).count(new if done else old)
        if n != 1:
            errors.append(f"{it['id']}: {'new' if done else 'old'} text occurs {n} times in {f}")
        name = os.path.basename(f)
        blocks.append(f"""<div class="edit"><p class="eh">{esc(SHORT.get(name, name))} <code>{esc(f)}</code> <span class="legend"><del>removed</del> <ins>added</ins></span></p>
        <pre>{diff_html(old, new)}</pre></div>""")
    body = f'<p class="why">{esc(it["why"])}</p>' + it.get("body", "") + "".join(blocks)
    if it.get("done"):
        body = f'<div class="done"><p><b>{esc(it["done"][0])}</b> {esc(it["done"][1])}</p></div>' + body
    rec = it.get("rec") or ("Apply the edit shown." if len(edits) == 1 else f"Apply the {len(edits)} edits shown.")
    chip, cls = (("Rejected", "mix") if it.get("rejected") else ("Implemented", "ok") if it.get("done") else ("Keep as is", "ok") if it.get("keep") else
                 ("Optional", "mix") if it.get("optional") else ("Text edit", "acc") if edits else ("Proposal", "src"))
    resolved.append(dict(id=it["id"], rec=rec, edits=edits))
    iid = it["id"]
    return f"""
<article class="card" data-doc="{iid}" id="{iid}">
  <header>
    <p class="num"><span class="idt">{iid}</span><span>{esc(it["where"])}</span></p>
    <h3>{esc(it["title"])}</h3>
    <p class="chips"><span class="chip {cls}">{chip}</span></p>
  </header>
  {body}
  <p class="rec"><b>Recommendation.</b> {esc(rec)}</p>
  {decide(iid, rec, seed_text(edits))}
</article>"""


def section(r, items, tag="h2", cls="part"):
    cards = "".join(card(it) for it in items)
    return f"""
  <{tag} class="{cls}" id="{'arch' if tag == 'h3' else 'part'}-{r['id']}">{esc(r['title'])}</{tag}>
  <p class="partnote"><b>Your request:</b> {esc(r['ask'])}</p>
  <div class="list">{cards}
  </div>"""


def is_thesis(it):
    """A recommendation for the thesis rather than the abstract: it edits a file
    outside ExtendedAbstract/, or is marked thesis=True (a flag with no edit)."""
    return it.get("thesis") or any(not f.startswith(C.EA) for f, _o, _n in it.get("edits", []))


# open abstract items first; thesis items in their own section; implemented
# abstract items in the archive at the bottom, closed by default
sections, archived, n_arch = [], [], 0
thesis_live, thesis_done, n_thesis_live, n_thesis_done = [], [], 0, 0
for r in C.REQUESTS:
    abstract = [it for it in r["items"] if not is_thesis(it)]
    thesis = [it for it in r["items"] if is_thesis(it)]
    live = [it for it in abstract if not it.get("done")]
    done = [it for it in abstract if it.get("done")]
    if live:
        sections.append(section(r, live))
    if done:
        archived.append(section(r, done, tag="h3", cls="part arch"))
        n_arch += len(done)
    t_live = [it for it in thesis if not it.get("done")]
    t_done = [it for it in thesis if it.get("done")]
    if t_live:
        thesis_live.append(section(r, t_live, tag="h3", cls="part arch"))
        n_thesis_live += len(t_live)
    if t_done:
        thesis_done.append(section(r, t_done, tag="h3", cls="part arch"))
        n_thesis_done += len(t_done)
if not sections:
    sections.append("""
  <div class="list"><div class="card empty"><h3>Nothing open</h3>
  <p class="why">Every recommendation so far is reviewed and implemented, and is in the archive below. Tell me in the chat what to look at next in the extended abstract; each request becomes a section here, with one card per recommendation.</p></div></div>""")
if thesis_live or thesis_done:
    done_html = (f'<h3 class="part arch">Reviewed</h3><p class="partnote">Thesis recommendations already implemented or rejected.</p>'
                 + "".join(thesis_done)) if thesis_done else ""
    sections.append(f"""
  <details class="archive" id="thesis"{' open' if thesis_live else ''}>
    <summary><span>Thesis</span> <span class="n">{n_thesis_live} open · {n_thesis_done} reviewed</span></summary>
    <p class="partnote">Recommendations for the thesis itself (<code>Thesis_*.tex</code>), raised while reviewing the abstract. Implementing one edits the thesis, not the abstract.</p>
    {''.join(thesis_live)}{done_html}
  </details>""")
if archived:
    sections.append(f"""
  <details class="archive" id="archive">
    <summary><span>Archive</span> <span class="n">{n_arch} reviewed: implemented or rejected</span></summary>
    <p class="partnote">Kept for the record, with your decisions and the commit each one landed in.</p>
    {''.join(archived)}
  </details>""")

WRAP = r"""
<div class="wrap">
  <div class="intro">
    <h1>Extended Abstract Review</h1>
    <p class="lede">Recommendations for the extended abstract, one section per request you make in the chat. Every edit is checked against the source at Overleaf <code>{{HEAD}}</code> (<code>ExtendedAbstract/</code>).</p>
    <div class="note"><ul>
      <li>Every edit shows the current text with <del>removed</del> and <ins>added</ins> words, copied from the files.</li>
      <li><b>Approve</b> accepts the recommendation as written. <b>Edit</b> opens a box holding the recommendation text: change it to what you want done. <b>Reject</b> leaves that text as it is. Clicking a selected decision again clears it.</li>
      <li><b>Notes for the implementation</b> is always open, whatever the decision.</li>
      <li>Every click and keystroke saves on its own, to the page and to this device. Each card shows when it was last saved.</li>
      <li><b>Implement this item</b> sends that one item to Claude, with your decision, version and notes. Nothing is implemented otherwise.</li>
    </ul></div>
  </div>

  <div class="bar">
    <div class="filters" role="group" aria-label="Show items">
      <button type="button" class="filter" data-f="all" aria-pressed="true">All<span class="n" id="n-all"></span></button>
      <button type="button" class="filter" data-f="pending" aria-pressed="false">Not reviewed<span class="n" id="n-pending"></span></button>
      <button type="button" class="filter" data-f="approved" aria-pressed="false">Approved<span class="n" id="n-approved"></span></button>
      <button type="button" class="filter" data-f="edited" aria-pressed="false">Edited<span class="n" id="n-edited"></span></button>
      <button type="button" class="filter" data-f="rejected" aria-pressed="false">Rejected<span class="n" id="n-rejected"></span></button>
    </div>
    <span id="tally"></span>
    <p id="banner">Connecting to the review store…</p>
  </div>
{{SECTIONS}}
</div>
"""

EXTRA_CSS = """
.card.empty{border-style:dashed}
details.archive{margin-top:40px;border-top:1px solid var(--rule);padding-top:12px}
details.archive>summary{cursor:pointer;font:650 1.35rem/1.3 var(--display);list-style-position:outside}
details.archive>summary .n{font:400 .9rem var(--body);color:var(--muted);margin-left:8px}
h3.part.arch{font:650 1.1rem/1.3 var(--display);margin:28px 0 0}
.lt tr.was td{color:var(--muted)}
.lt td.chg{background:var(--ins-bg);color:var(--ins);font-weight:600}
"""

head = subprocess.run(["git", "-C", THESIS, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
tpl = open(os.path.join(HERE, "template.html"), encoding="utf-8").read()
js = open(os.path.join(HERE, "page.js"), encoding="utf-8").read()
js = js.replace("'eaf-pending'", "'ear-pending'").replace("'eaf-sent'", "'ear-sent'")
assert "ear-pending" in js and "ear-sent" in js
tpl = tpl.replace("<title>Extended Abstract Floats</title>", "<title>Extended Abstract Review</title>")
tpl = tpl.replace("</style>", EXTRA_CSS + "</style>")
i, j = tpl.index('<div class="wrap">'), tpl.index("<script>")
out = tpl[:i] + WRAP + "\n" + tpl[j:]
out = out.replace("{{SECTIONS}}", "".join(sections)).replace("{{HEAD}}", head).replace("{{JS}}", js)
assert not any(k in out for k in ("{{SECTIONS}}", "{{HEAD}}", "{{JS}}")), "unfilled placeholder"
open(os.path.join(HERE, "ea-review.html"), "w", encoding="utf-8").write(out)
mock_head = open(os.path.join(HERE, "mock_head.html"), encoding="utf-8").read()
open(os.path.join(HERE, "mock.html"), "w", encoding="utf-8").write(mock_head + out + "\n</body></html>\n")
json.dump(resolved, open(os.path.join(HERE, "items.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("items:", len(resolved), "| errors:", errors or "none", "| head:", head)
