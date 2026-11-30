"""P-1 (edited): the two-panel gravity-turn figure in §4.2, cited from its two sentences, and the README line."""
import os

E = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\ExtendedAbstract"
EDITS = {
    "ExtendedAbstract_resul.tex": [
        (r"""and its coast to apogee, \qty{2721}{\s}, is free of the \qty{2000}{\s} bound.""",
         r"""and its coast to apogee, \qty{2721}{\s}, is free of the \qty{2000}{\s} bound (Figure~\ref{fig:gt_factors}a)."""),
        (r"""Without the rotation the gravity turn keeps \qty{3.36}{\tonne} less, close to the reference's \qty{3.30}{\tonne}, so its shortfall barely moves;""",
         r"""Without the rotation the gravity turn keeps \qty{3.36}{\tonne} less, close to the reference's \qty{3.30}{\tonne}, so its shortfall barely moves (Figure~\ref{fig:gt_factors}b);"""),
        (r"""Both factors act on the first stage that every law shares, so they set the absolute values more than the comparison between laws.
""",
         r"""Both factors act on the first stage that every law shares, so they set the absolute values more than the comparison between laws.

\begin{figure}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{Figures/ea_gravity_turn.png}
  \caption{Gravity turn, altitude: (a) coast-parameter search and apogee check, each coast shaded; (b) with and without Earth rotation.}
  \label{fig:gt_factors}
\end{figure}
"""),
    ],
    "ExtendedAbstract_README.txt": [
        ("""  Figures/ea_reference_profile.png            make_all --abstract (Plots/results_figures/extended_abstract.py)
""",
         """  Figures/ea_reference_profile.png            make_all --abstract (Plots/results_figures/extended_abstract.py)
  Figures/ea_gravity_turn.png                 make_all --abstract (Plots/results_figures/extended_abstract.py)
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
