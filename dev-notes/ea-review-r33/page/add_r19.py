import os, re, html
H = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(H, "content.py")
s = open(p, encoding="utf-8").read()
E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
src = open(E, encoding="utf-8", newline="").read().replace("\r\n", "\n")

def once(t):
    assert src.count(t) == 1, t[:70]
    return t

# --- AA-1: the cost sentence leaves §4.5; a Computing Cost subsection precedes Validation.
a = src.index("\n%\nA swarm solve costs")
b = src.index("computed once.", a) + len("computed once.")
COST_OLD = once(src[a:b])
VAL_HEAD = once("%" * 70 + "\n\\subsection{Validation}")
COST_SECTION = r"""%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
\subsection{Computing Cost}
\label{ssec:res_cost}

The architectures differ in what their searches cost as well as in what they find.
%
Table~\ref{tab:cost} gives, for each, the flights evaluated per case and the wall-clock time, as a range over its cases.
%
The grid searches vary one design variable: the apogee check flies \num{1000} kick angles, and direct insertion \num{518}, a grid refined by Brent's method (Section~\ref{ssec:architectures}), about two minutes each.
%
Every swarm flies 250 particles over 1000 generations, \num{250000} flights per case, and takes hours rather than minutes.
%
Each reference adds a larger swarm, 750 particles over 1500 generations, and the refinement of Section~\ref{ssec:refinement}, and is computed once; the segmented cases reuse the atmospheric one, and the three refined gravity-turn cases add \numrange{648}{693} flights and \qtyrange{19}{32}{\s} of refinement to their swarm.
%
Every swarm had settled when it stopped, its last quarter of generations improving the objective by less than \qty{0.004}{\percent}, but settled is not optimal (Section~\ref{ssec:res_comparison}).
%
The costs compare only roughly: a grid search varies one parameter to meet one terminal condition, while a swarm minimizes the penalized objective of Eq.~\eqref{eq:objective} over up to seven, and each architecture integrates its flights to its own tolerance, so a flight does not cost the same in each.

\begin{table}[!htbp]
  \centering
  \setlength{\tabcolsep}{4pt}
  \caption{Search cost per case of each architecture.}
  \label{tab:cost}
  \input{Tables/ea_architecture_cost.tex}
\end{table}

"""
VAL_NEW_HEAD = COST_SECTION + VAL_HEAD

# --- AA-2: the event-time table in Validation, cited, with the Starlink-mission row explained.
LBL_OLD = once("\\label{ssec:res_validation}\n\n")
LBL_NEW = r"""\label{ssec:res_validation}

\begin{table*}[!htbp]
  \centering
  \caption{Event times, flight data~\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018} against the reference. The guide and Starlink rows are planned times. The coast of the Starlink-mission reference is limited by its \qty{2500}{\s} bound.}
  \label{tab:validation}
  \input{Tables/ea_validation_timeline.tex}
\end{table*}

"""
CITE_OLD = once("~\\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018}.\n")
CITE_NEW = "~\\cite{SpaceX_FalconUsersGuide_2025, SpaceX_StarlinkPressKit_2019, NSF_Paz_2018} (Table~\\ref{tab:validation}).\n"
ORB_OLD = once("and a different target orbit.\n")
ORB_NEW = ("and a different target orbit.\n%\n"
           "Flown to the Starlink mission, a \\qty{280}{\\km} circular orbit with a \\qty{15.6}{\\tonne} payload, "
           "the reference ends its first burn \\qty{71}{\\s} before that flight instead of \\qty{123}{\\s}, "
           "so the payload and the orbit account for \\qty{52}{\\s} of the gap.\n")


def table_html(path):
    """The draft .tex table as an HTML table for the card."""
    body = open(path, encoding="utf-8").read()
    rows = []
    for line in body.splitlines():
        line = line.strip()
        if not line.endswith(r"\\") or line.startswith("%"):
            continue
        cells = [c.strip() for c in line[:-2].split("&")]
        out = []
        for c in cells:
            c = re.sub(r"~?\\cite\{[^}]*\}", "", c)
            c = re.sub(r"\\textbf\{([^}]*)\}", r"\1", c)
            c = re.sub(r"\\num\{([^}]*)\}", r"\1", c)
            c = re.sub(r"\\unit\{\\hour\}", "h", c)
            c = re.sub(r"\\unit\{\\s\}", "s", c)
            c = c.replace("--", "–").replace("~", " ").replace("---", "—")
            out.append(html.escape(c))
        rows.append(out)
    head, units, data = rows[0], rows[1], rows[2:]
    th = "".join("<th>%s<br><small>%s</small></th>" % (h, u) for h, u in zip(head, units))
    tr = "".join("<tr>%s</tr>" % "".join(
        "<td%s>%s</td>" % ("" if i == 0 else ' style="text-align:right"', c)
        for i, c in enumerate(r)) for r in data)
    return ('<div style="overflow-x:auto;margin:10px 0"><table style="border-collapse:collapse;font-size:.9rem">'
            '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, tr))


T_COST = table_html(os.path.join(H, "tab", "ea_architecture_cost.tex"))
T_VAL = table_html(os.path.join(H, "tab", "ea_validation_timeline.tex"))

WHY_AA1 = ("A new subsection, §4.6 Computing Cost, between the comparison and the validation, which becomes §4.7. "
           "Its table is the thesis's tab:architecture_cost (§6.6 Cost of the Architectures), "
           "drawn by a new ea_architecture_cost() in Plots/results_figures/tables.py from the same data, so no number is typed by hand. "
           "To fit one column, it drops the tail-improvement column, which the text states instead (below 0.004 %), and shortens the labels. "
           "The text comes from the thesis's §6.6, with pointers to the abstract's own method sections in place of citations: "
           "the grid and Brent search (§3 Architectures, which cites Brent), the swarm settings, the reference's larger swarm and refinement (§3 Local Refinement, which cites Levenberg–Marquardt), "
           "the refinement of the gravity-turn cases (648–693 flights, 19–32 s, from the thesis's caption values), "
           "and the thesis's reason the costs compare only roughly. "
           "§4.5 loses its cost sentence, now in the table. Z-1 is updated to match, so the two apply in either order. "
           "Width: at 10 pt with 4 pt column padding, my estimate is about 3.0 in against the 3.07 in column. With no LaTeX here I cannot confirm it; if Overleaf reports an overfull box, the labels shorten further. "
           "Flags for the thesis (T58, T59 in dev-notes/thesis-flags.md): the thesis does not say what machine the wall-clock times were measured on, "
           "nor why the coast-parameter swarms range from 2.6 to 11.1 h at one budget. "
           "Cost: about a third of a column.")
WHY_AA2 = ("The thesis's tab:validation_timeline, unchanged, as a two-column-wide table (eight columns do not fit one): "
           "the event times of the guide's sample mission, the Starlink flight and Paz, against the reference and the reference flown to the Starlink mission. "
           "It is drawn by a new ea_validation_timeline() in tables.py, which returns the thesis table. The caption is the thesis's, citing the same three sources, which the abstract's bib already has. "
           "Text: the first sentence of §4.6 cites the table. One sentence, from thesis §6.8 and its Sources of Difference, explains the table's last row: "
           "flown to the Starlink mission, the reference ends its first burn 71 s before that flight instead of 123 s, so payload and orbit account for 52 s of the gap. "
           "The rest of the subsection already quotes the table's times and is unchanged. "
           "Cost: a strip across the page, about 1.4 in tall.")

R19 = dict(
    id="R19", title="19. A computing-cost subsection and a validation table",
    ask=("There should be a new subsection on the computing cost, with a table and some introductory and explanatory text, instead of the values in the text as §4.5 has them. "
         "§4.6 should also have a table like the one in the thesis's validation section, comparing the ascents."),
    items=[
        dict(id="AA-1", where="New §4.6 Computing Cost before Validation; §4.5's last sentence; new Tables/ea_architecture_cost.tex; tables.py",
             title="Computing Cost: one table of flights and wall clock, with the thesis's explanation",
             why=WHY_AA1, body=T_COST, rec="Add the subsection and its table, and drop the cost sentence from §4.5.",
             edits=[("EAPLACEHOLDER", COST_OLD, ""), ("EAPLACEHOLDER", VAL_HEAD, VAL_NEW_HEAD)]),
        dict(id="AA-2", where="§4.6 Validation (becomes §4.7); new Tables/ea_validation_timeline.tex; tables.py",
             title="Validation: the thesis's event-time table, cited from the text",
             why=WHY_AA2, body=T_VAL, rec="Add the table, its citation and the Starlink-mission sentence.",
             edits=[("EAPLACEHOLDER", LBL_OLD, LBL_NEW), ("EAPLACEHOLDER", CITE_OLD, CITE_NEW),
                    ("EAPLACEHOLDER", ORB_OLD, ORB_NEW)]),
    ])

# Z-1's rewrite drops the cost sentence too, so Z-1 and AA-1 apply in either order.
z_new_start = s.index("Z1_NEW = ")
z_line_end = s.index("\n", z_new_start)
z_new = eval(s[z_new_start + len("Z1_NEW = "):z_line_end])
cut = z_new.index("\n%\nA swarm solve costs")
z_new2 = z_new[:cut]
s = s[:z_new_start] + "Z1_NEW = " + repr(z_new2) + s[z_line_end:]
s = s.replace("Cost: about eight lines of the column.",
              "Its cost sentence is dropped, now in AA-1's table. Cost: about seven lines of the column.")

block = ("\nR19 = " + repr(R19).replace("'EAPLACEHOLDER'", "ER") + "\n"
         + "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19]\n")
o = "\nREQUESTS = [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, R12, R13, R14, R15, R16, R17, R18]\n"
assert s.count(o) == 1
open(p, "w", encoding="utf-8").write(s.replace(o, block))
print("added R19")
