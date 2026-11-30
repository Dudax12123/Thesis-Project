"""P-2 (edited): Chapter 6's description and caption of fig:peg_atmosphere panel (c)."""
p = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Results.tex"
EDITS = [
    (r"""(b) the cumulative gravity and drag losses and (c) the drag and the dynamic pressure of the flight with
the atmosphere, which peak together. Both flights""",
     r"""(b) the cumulative gravity and drag losses and (c) the dynamic pressure of the flight with
the atmosphere, beside that of the flown Intelsat~35e ascent, which throttled its first stage down
from $48$ to \qty{67}{\s}~\cite{TelemetryData_shahar603}; the flight's dynamic pressure is
recomputed from its webcast speed and altitude with the simulator's atmosphere. Both flights"""),
    (r"""    (b) cumulative losses; (c) drag and dynamic pressure with the atmosphere.}""",
     r"""    (b) cumulative losses; (c) dynamic pressure with the atmosphere, and that of the flown
    Intelsat~35e ascent, throttled down through maximum dynamic pressure.}"""),
]
raw = open(p, encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
for old, new in EDITS:
    o, n = (old.replace("\n", "\r\n"), new.replace("\n", "\r\n")) if crlf else (old, new)
    assert raw.count(o) == 1, old[:60]
    raw = raw.replace(o, n)
open(p, "w", encoding="utf-8", newline="").write(raw)
print("applied, crlf:", crlf)
