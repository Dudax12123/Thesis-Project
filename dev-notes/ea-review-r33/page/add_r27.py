"""Request 27 (2026-10-24): Table 5 transposed to fit one column."""
import html
import os

H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
T = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract"
src = open(os.path.join(T, "ExtendedAbstract_resul.tex"), encoding="utf-8", newline="").read().replace("\r\n", "\n")
body = open(os.path.join(T, "Tables", "ea_validation_timeline.tex"), encoding="utf-8").read()

# The draft transposition, as tables.py would write it.
rows = [r.strip().rstrip("\\").strip() for r in body.split("\n")
        if "&" in r]
head = [c.strip() for c in rows[0].split("&")][1:]
data = [[c.strip() for c in r.split("&")] for r in rows[1:]]
cols = ["Guide", "Starlink", "Reference"]
assert len(data) == 3
lines = [r"\begin{tabular}{@{}l r r r@{}}", r"  \toprule",
         "  " + r"\textbf{Event} & " + " & ".join(r"\textbf{%s}" % c for c in cols) + r" \\",
         r"  \midrule"]
for i, name in enumerate(head):
    lines.append("  " + name.replace(r"\textbf{", "").rstrip("}") + " & "
                 + " & ".join(d[i + 1] for d in data) + r" \\")
lines += [r"  \bottomrule", r"\end{tabular}"]
NEW_BODY = "\n".join(lines)

a = src.index("\\begin{table*}[!htbp]", src.index("\\subsection{Validation}"))
b = src.index("\\end{table*}", a) + len("\\end{table*}")
OLD = src[a:b]
NEW = (r"""\begin{table}[!htbp]
  \centering
  \caption{Planned event times of the sample mission of the user's guide~\cite{SpaceX_FalconUsersGuide_2025} (Guide) and of the Starlink flight of November 2019~\cite{SpaceX_StarlinkPressKit_2019} (Starlink), against the reference flown to the Starlink mission with its coast bounded at \qty{2500}{\s} (Reference). All times in seconds.}
  \label{tab:validation}
  \input{Tables/ea_validation_timeline.tex}
\end{table}""")
assert src.count(OLD) == 1

R27 = dict(
    id="R27", title="27. Table 5 in one column",
    ask="Make the validation table vertical, missions on top and variables on the side, so it fits in a column.",
    items=[dict(id="AK-1", where="Table 5 tab:validation (ExtendedAbstract_resul.tex), Tables/ea_validation_timeline.tex, tables.py",
                title="Table 5 transposed: events down the side, three sources across, one column",
                why=("The table becomes a one-column float (table, not table*) with the events as rows and the three sources as columns. "
                     "The headers are short (Guide, Starlink, Reference), and the caption says which is which and carries both citations, which were in the row names. "
                     "Width, estimated at 10 pt: about 190 pt against the 220 pt column, the bold headers being the widest cells. "
                     "Height: about 40 mm in one column. The full-width table uses about 30 mm across both, which is about 60 mm of column space, and must sit at the top of a page. "
                     "So it saves about 20 mm and can be placed beside §4.7. "
                     "Numbers, units and the text of §4.7 are unchanged. "
                     "Code: ea_validation_timeline() in tables.py writes the transposed body below; the thesis's own table is untouched. "
                     "Not compile-checked: if Overleaf reports the table too wide, \\setlength{\\tabcolsep}{4pt} in the float fixes it."),
                body=('<p class="tcap">Table body the code will write (Tables/ea_validation_timeline.tex):</p>'
                      '<pre style="white-space:pre-wrap;font-size:.8rem">' + html.escape(NEW_BODY) + "</pre>"),
                rec="Apply the float and caption, and change the code to write the transposed body.",
                edits=[("@@ER@@", OLD, NEW)])])

block = "\nR27 = " + repr(R27).replace("'@@ER@@'", "ER") + "\n"
old = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24, R25, R26]\n"
assert s.count(old) == 1
s = s.replace(old, block + old.replace("R26]", "R26, R27]"))
open(p, "w", encoding="utf-8").write(s)
open(os.path.join(H, "ak1_body.tex"), "w", encoding="utf-8").write(NEW_BODY + "\n")
print(NEW_BODY)
