"""P-2: the PEG figure in §4.3, before fig:segmented, cited from the pitch-down and no-atmosphere sentences; README line."""
import os

E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract"
EDITS = {
    "ExtendedAbstract_resul.tex": [
        (r"""staging at \qty{96}{\km}, and the law pitches the vehicle down through the burn.""",
         r"""staging at \qty{96}{\km}, and the law pitches the vehicle down through the burn (Figure~\ref{fig:peg})."""),
        (r"""so the shortfall grows to \qty{7.43}{\tonne}: the loss lies in the arc structure, not in the environment.

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_segmented.png}""",
         r"""so the shortfall grows to \qty{7.43}{\tonne}: the loss lies in the arc structure, not in the environment.

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_peg.png}
  \caption{Powered explicit guidance aimed at the orbit, against the reference: (a) altitude; (b) angle of attack.}
  \label{fig:peg}
\end{figure}

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_segmented.png}"""),
    ],
    "ExtendedAbstract_README.txt": [
        ("""  Figures/ea_gravity_turn.png                 make_all --abstract (Plots/results_figures/extended_abstract.py)
""",
         """  Figures/ea_gravity_turn.png                 make_all --abstract (Plots/results_figures/extended_abstract.py)
  Figures/ea_peg.png                          make_all --abstract (Plots/results_figures/extended_abstract.py)
"""),
    ],
}
for name, edits in EDITS.items():
    p = os.path.join(E, name)
    raw = open(p, encoding="utf-8", newline="").read()
    crlf = "\r\n" in raw
    for old, new in edits:
        o, n = (old.replace("\n", "\r\n"), new.replace("\n", "\r\n")) if crlf else (old, new)
        assert raw.count(o) == 1, (name, old[:60])
        raw = raw.replace(o, n)
    open(p, "w", encoding="utf-8", newline="").write(raw)
    print(name, "ok, crlf:", crlf)
