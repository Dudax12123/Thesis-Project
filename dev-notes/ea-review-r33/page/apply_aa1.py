"""AA-1 (edited, with the note "check it does not repeat the implementation section"):
the Computing Cost subsection, trimmed to pointers into §3, its table, and the cost
sentence removed from §4.5. tables.py gains ea_architecture_cost in EA_TABLES."""
import os
H = os.path.dirname(os.path.abspath(__file__))

# --- code --------------------------------------------------------------------
P = r"C:\Users\eduar\Desktop\Tese\Code\Thesis-Project\Tese\src\Plots\results_figures\tables.py"
raw = open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
src = raw.replace("\r\n", "\n")
draft = open(os.path.join(H, "ea_tables_draft.py"), encoding="utf-8").read()
func = draft[:draft.index("\n\n\ndef ea_validation_timeline")] + "\n"
func = func.replace("(Extended Abstract, review AA-1)", "(Extended Abstract, review AA-1, 2026-10-24)")
old = "\n\nEA_TABLES = [ea_all_cases]\n"
assert src.count(old) == 1
src = src.replace(old, "\n\n" + func + "\n\nEA_TABLES = [ea_all_cases, ea_architecture_cost]\n")
open(P, "w", encoding="utf-8", newline="").write(src.replace("\n", "\r\n") if crlf else src)

# --- text --------------------------------------------------------------------
T = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract\ExtendedAbstract_resul.tex"
raw = open(T, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
tex = raw.replace("\r\n", "\n")
a = tex.index("\n%\nA swarm solve costs")
b = tex.index("computed once.", a) + len("computed once.")
tex = tex[:a] + tex[b:]
head = "%" * 70 + "\n\\subsection{Validation}"
assert tex.count(head) == 1
section = r"""%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
\subsection{Computing Cost}
\label{ssec:res_cost}

The architectures differ in what their searches cost as well as in what they find.
%
Table~\ref{tab:cost} gives, for each, the flights evaluated per case and the wall-clock time, as a range over its cases.
%
The flights follow from the search settings of Section~\ref{ssec:architectures}, so the grid searches take about two minutes and the swarms hours.
%
Each reference is computed once, and the segmented cases reuse the atmospheric one; refining the three gravity-turn cases (Section~\ref{ssec:refinement}) adds \numrange{648}{693} flights and \qtyrange{19}{32}{\s} to their swarm.
%
Every swarm had settled when it stopped, its last quarter of generations improving the objective by less than \qty{0.004}{\percent}, but settled is not optimal (Section~\ref{ssec:res_comparison}).
%
The costs compare only roughly: a grid search varies one parameter to meet one terminal condition, while a swarm minimizes the penalized objective of Eq.~\eqref{eq:objective} over up to seven, and each architecture integrates its flights to its own tolerance (Section~\ref{ssec:numerics}), so a flight does not cost the same in each.

\begin{table}[!htbp]
  \centering
  \setlength{\tabcolsep}{4pt}
  \caption{Search cost per case of each architecture.}
  \label{tab:cost}
  \input{Tables/ea_architecture_cost.tex}
\end{table}

"""
tex = tex.replace(head, section + head)
open(T, "w", encoding="utf-8", newline="").write(tex.replace("\n", "\r\n") if crlf else tex)
print("code and text patched")
