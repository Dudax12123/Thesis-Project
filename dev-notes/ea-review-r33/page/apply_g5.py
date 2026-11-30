r"""G-5 (user: "Fix this in the thesis"): Eq. (dv_gain) credits the launch-site speed at the target
radius, as the model does (Section ssec:frames, and the 441 m/s quoted in Chapter 6)."""
p = r"C:\Users\eduar\Desktop\Tese\Thesis_Overleaf\Thesis_Ascent_Background.tex"
raw = open(p, encoding="utf-8", newline="").read()
assert "\r\n" not in raw
old = r"""\Delta V_{\text{gain}} = \Delta V_{\text{launch site}} + \Delta V_{\text{shaping}}
                       = V_{\text{equator}}\cos\phi + \Delta V_{\text{shaping}} \ .
\end{equation}
"""
new = r"""\Delta V_{\text{gain}} = \Delta V_{\text{launch site}} + \Delta V_{\text{shaping}}
                       = \omega_E\,(R_E + h')\cos\phi + \Delta V_{\text{shaping}} \ ,
\end{equation}
where the launch-site speed is taken at the target altitude $h'$, the same speed
$\omega_E r\cos\phi$ that the target and the frame conversion of Section~\ref{ssec:frames} use.
"""
assert raw.count(old) == 1
open(p, "w", encoding="utf-8", newline="").write(raw.replace(old, new))
print("applied")
