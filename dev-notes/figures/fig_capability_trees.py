"""Chapter 5, Section 5.1: the variables the simulator defines, as three trees.

fig:cap_model     -> cap_model_tree.png     (Model and Ambient Variables)
fig:cap_rocket    -> cap_launcher_tree.png  (Launcher Variables)
fig:cap_guidance  -> cap_guidance_tree.png  (Guidance Variables)

They replace the three tables tab:cap_model, tab:cap_rocket and tab:cap_guidance (2026-11-25).
Each section is a heading over a rule; its variables hang from a thin tree, a filled dot for an
input (set by the user) and an open dot for a constant (set by the simulator). A dashed link means
the child exists only when its parent is on or present; an italic grey label names the option of
the parent under which its children exist. Sections are spread over two columns of balanced height.
Text at 10 pt for \\linewidth (6.3 in).
"""
import itertools
import re

import matplotlib.pyplot as plt
from matplotlib.patches import Circle

from figstyle import use_thesis_style, save

use_thesis_style()
plt.rcParams["font.size"] = 10
# The page is saved at its drawn size, not cropped: a tight crop adds a margin, so the PNG came out
# 6.36 in wide and printed at \linewidth (16 cm = 6.30 in) the 10 pt text shrank to 9.9 pt.
# Drawn 6.25 in wide, it is enlarged by 6.30/6.25 and every label prints at 10.08 pt.
plt.rcParams["savefig.bbox"] = None

W = 6.25
INK, MUTED, FAINT = "#000000", "#404040", "#404040"   # names black, values and group labels soft black
LINE, BLUE, RULE_LIGHT = "#555555", "#2f5d9a", "#888888"
DASH = (0, (2.2, 1.6))


def N(name, k, val="", sym="", when=False, kids=()):
    """A variable. k: "I" input, "F" constant. when: True if it exists only when the parent is on."""
    return dict(name=name, k=k, val=val, sym=sym, when=when, kids=list(kids))


def G(name, kids):
    """An option of the parent, under which its children exist; no kind."""
    return dict(name=name, k="G", val="", sym="", when=False, kids=list(kids))


MODEL = [
    ("Planet", [N("Central body", "F", "Earth", kids=[
        N("Planet radius", "F", "6378 km", r"$R_E$"),
        N("Gravitational parameter", "F", r"$3.986\times10^{14}$ m$^3$/s$^2$", r"$\mu$", kids=[
            N("Gravity field", "F", "point mass", r"$g=\mu/r^2$")]),
        N("Rotation rate", "F", r"$7.292\times10^{-5}$ rad/s", r"$\omega_E$")])]),
    ("Earth rotation", [N("Rotation", "I", "on/off", kids=[
        N("Coriolis and centrifugal terms", "I", "on/off", when=True, kids=[
            N("Lateral force", "F", "diagnostic only", when=True)])])]),
    ("Launch site", [N("Launch latitude", "I", "any", r"$\phi_0$"),
                     N("Launch longitude", "F", "not considered"),
                     N("Launch altitude", "F", "0 m", r"$h_0$")]),
    ("Atmosphere", [N("Atmosphere", "I", "present/absent", kids=[
        N("Atmosphere constants", "F", r"1.225 kg/m$^3$, 101 325 Pa, 8500 m", r"$\rho_0,\,p_0,\,h_s$", when=True),
        N("Drag", "F", "on", when=True, kids=[N("Lift", "I", "on/off", when=True)]),
        N("Atmosphere exit", "I", r"altitude 65 km, dynamic pressure 1000 Pa or aerothermal flux 1135 W/m$^2$",
          when=True),
        N("Wind", "F", "none", when=True)])]),
    ("Physical model", [N("Degrees of freedom", "F", "three: two translations and the pitch", kids=[
        N("Control variable", "F", "angle of attack", r"$\alpha$"),
        N("Cross-range motion", "F", "none")])]),
]

LAUNCHER = [
    ("Stages and engines", [N("Launcher", "F", "Falcon 9", kids=[
        N("Number of stages", "F", "two", kids=[
            N("Propellant", "F", "LOX/RP-1, both stages"),
            N("Stage masses", "F", "stage 1: 25.6 t + 395.7 t; stage 2: 3.9 t + 92.67 t", r"$m_s,\,m_p$"),
            N("Thrust and specific impulse", "F",
              "stage 1: 7607 kN, 283 s (sea level), 8227 kN, 311 s (vacuum); stage 2: 934 kN, 348 s",
              r"$F_T,\,I_{sp}$", kids=[
                N("Main-engine cut-off", "F", "at propellant depletion"),
                N("First-stage engine model", "I", "sea level, vacuum, mean, ramp, or ambient pressure", kids=[
                    G("Ambient pressure", [N("Nozzle exit area", "F", "6.12 m$^2$, from the two thrusts",
                                             r"$A_e$")])]),
                N("Second-stage engine model", "I", "vacuum or ambient pressure", kids=[
                    G("Ambient pressure", [N("Nozzle exit area", "F", "8.55 m$^2$, assumed", r"$A_e$")])])]),
            N("Staging delays", "F", "separation 3 s, ignition 8 s")])])]),
    ("Fairing", [N("Fairing mass", "F", "1900 kg", r"$m_F$", kids=[
        N("Fairing jettison", "I", r"at 65 km, or when $q$ or $\rho v^3/2$ falls below its threshold")])]),
    ("Aerodynamics", [N("Diameter", "F", "3.7 m", kids=[
        N("Aerodynamic data", "F", r"10.52 m$^2$, 0.2, 2 rad$^{-1}$", r"$A_r,\,C_{D0},\,C_{N\alpha}$")])]),
    ("Engine operation", [N("Throttling", "F", "none", kids=[
        N("Ignition and shut-down", "F", "instantaneous")])]),
    ("Path constraints", [N("Path limit", "I", r"none, a $q\alpha$ limit or an altitude floor, as constraints of the search")]),
]

GUIDANCE = [
    ("Mission target", [N("Target altitude", "I", "any", r"$h_f$"),
                        N("Target orbit", "F", "circular"),
                        N("Payload mass", "I", "any", r"$m_{PL}$"),
                        N("Target inclination", "I", "any", r"$i$", kids=[
                            N("Launch azimuth", "F", r"$\sin\beta=\cos i/\cos\phi_0$", r"$\beta$")])]),
    ("Lift-off and kick", [N("Vertical rise", "I", "a duration", r"$T_k$"),
                           N("Kick profile", "I", r"pitch held until $\gamma$ reaches it, instantaneous jump of $\gamma$, triangular $\alpha$ ramp, or none for a law that steers the first stage", kids=[
                               G("Pitch and hold", [N("Pitch-over angle", "I", "any", r"$\gamma_p$")])])]),
    ("Steering", [N("Guidance law", "I", "eight laws", kids=[
        G("Gravity turn", [N("Second-stage pitch-over", "I", r"none, or a pitch held at $\gamma_{\mathrm{ign}}+\delta_2$", r"$\delta_2$")]),
        G("Closed-loop laws", [N("Update period", "I", "any"),
                               N("Time-to-go estimator", "I",
                                 "the law's own $t_{go}$,\nor the burn fraction $\\Delta t_r\\%$", r"$t_{go}$"),
                               N("Coefficient freeze", "I", "any")]),
        G("Open-loop laws", [N("Pitch rate and initial pitch", "I", "any", r"$\dot\theta,\,\theta_{\mathrm{init}}$"),
                             N("Tangent pitch, start and end", "I", "any", r"$\theta_i,\,\theta_f$"),
                             N("Bilinear mid-span fraction", "I", "any", r"$\eta$"),
                             N("Exponential constants", "I", "any", r"$a,\,b$")]),
        G("Optimal-control law", [N("Initial costates", "I", "any", r"$\lambda_r,\,\lambda_v,\,\lambda_\gamma$")])]),
        N("Control variable", "F", "angle of attack", r"$\alpha$"),
        N("Number of laws", "F", "two", kids=[
            N("Hand-off", "I", "an altitude or a flight event", r"$h_{ho}$"),
            N("Waypoint", "F", "orbit insertion")])]),
    ("Second-stage burns and coast", [N("Burn sequence", "I", "one burn, or burn–coast–burn", kids=[
        G("One burn", [N("Burn fraction", "I", "0–100 %", r"$\Delta t_r\%$")]),
        G("Burn–coast–burn", [N("Number of coasts", "F", "one"),
                              N("Coast start", "I", "any"),
                              N("Coast duration", "I", "up to a set bound", r"$\Delta t_c$"),
                              N("Coast end", "I", "set duration, or target altitude")]),
        N("Orbit closure", "I", "finite final burn, or one or two impulsive burns")]),
        N("Burn end", "I", r"the burn fraction $\Delta t_r\%$, or the law's own $t_{go}$")]),
]


# ---------- text helpers ----------
def vis(s):
    """Approximate printed length of a string with mathtext."""
    return len(re.sub(r"\$([^$]*)\$",
                      lambda m: "x" * max(1, len(re.sub(r"\\[a-zA-Z]+|[{}^_ ]", "", m.group(1)))), s))


def wrap(s, n):
    """Wrap at n characters, keeping mathtext whole; "; " and "\\n" force a break."""
    out = []
    for part in re.split(r"; |\n", s):
        toks, cur, inm = [], "", False
        for ch in part:
            if ch == "$":
                inm = not inm
            if ch == " " and not inm:
                toks.append(cur); cur = ""
            else:
                cur += ch
        toks.append(cur)
        line = ""
        for t in toks:
            cand = f"{line} {t}" if line else t
            if vis(cand) > n and line:
                out.append(line); line = t
            else:
                line = cand
        out.append(line)
    return out or [""]


def label(n):
    return n["name"] + (f" ({n['sym']})" if n["sym"] else "")


def flatten(roots):
    out = []

    def walk(n, lvl, parent):
        e = dict(n=n, lvl=lvl, parent=parent)
        out.append(e)
        for k in n["kids"]:
            walk(k, lvl + 1, e)
    for r in roots:
        walk(r, 0, None)
    return out


def dot(ax, x, y, k, r=0.034):
    if k == "I":
        ax.add_patch(Circle((x, y), r, fc=BLUE, ec=BLUE, lw=0.8, zorder=4))
    else:
        ax.add_patch(Circle((x, y), r, fc="white", ec=FAINT, lw=1.0, zorder=4))


def legend(ax, dashed, y=0.12, x=0.06):
    for k, lab, dx in (("I", "Input, set by the user", 1.75), ("F", "Constant, set by the simulator", 2.25)):
        dot(ax, x, y, k)
        ax.text(x + 0.09, y, lab, va="center", color=INK)
        x += dx
    if dashed:
        ax.plot([x - 0.04, x + 0.30], [y, y], color=FAINT, lw=1.0, ls=DASH)
        ax.text(x + 0.38, y, "Only if the parent is on/present", va="center", color=INK)


# ---------- the figure ----------
def draw(sections, name):
    CG, ROW, IND, HEADH, SG, TOP, WR = 0.30, 0.225, 0.20, 0.32, 0.16, 0.36, 46
    CW = (W - 0.04 - CG) / 2
    blocks = []
    for title, roots in sections:
        es = flatten(roots)
        for e in es:
            nm, val = label(e["n"]), e["n"]["val"]
            room = WR - 3 * e["lvl"]
            if not val:
                e["lines"] = [nm]
            elif "\n" not in val and len(re.sub(r"\$[^$]*\$", "xxxx", nm + val)) + 2 <= room:
                e["lines"] = [nm + " — " + val]
            else:
                e["lines"] = [nm] + wrap(val, room)
        blocks.append(dict(title=title, es=es, h=HEADH + sum(ROW * len(e["lines"]) for e in es) + 0.04))

    # Two columns of balanced height; the first section stays top left, and the order within a
    # column is kept. A contiguous split is preferred unless reordering saves more than 0.3 in.
    colh = lambda bs: sum(b["h"] for b in bs) + SG * (len(bs) - 1)
    best = None
    for mask in itertools.product((0, 1), repeat=len(blocks) - 1):
        L = [blocks[0]] + [b for b, m in zip(blocks[1:], mask) if m == 0]
        R = [b for b, m in zip(blocks[1:], mask) if m == 1]
        if not R:
            continue
        score = max(colh(L), colh(R)) - (0.3 if list(mask) == sorted(mask) else 0)
        if best is None or score < best[0]:
            best = (score, L, R)
    left, right = best[1], best[2]

    H = TOP + max(colh(left), colh(right))
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
    ax.set_xlim(0, W); ax.set_ylim(H, 0)
    legend(ax, dashed=any(e["n"]["when"] for b in blocks for e in b["es"]))
    ax.plot([0.02 + CW + CG / 2] * 2, [TOP, H - 0.04], color=RULE_LIGHT, lw=0.8)

    for ci, col in enumerate((left, right)):
        x0, y = 0.02 + ci * (CW + CG), TOP
        for b in col:
            ax.text(x0, y + HEADH / 2 - 0.03, b["title"], va="center", fontweight="bold", color=INK)
            ax.plot([x0, x0 + CW], [y + HEADH - 0.05] * 2, color=INK, lw=0.6)
            yy = y + HEADH + ROW / 2
            for e in b["es"]:
                n = e["n"]
                x = x0 + 0.06 + e["lvl"] * IND
                e["x"], e["y"] = x, yy
                p = e["parent"]
                if p:
                    dy = 0.10 if p["n"]["k"] == "G" else 0.04
                    ax.plot([p["x"], p["x"], x - 0.04], [p["y"] + dy, yy, yy], color=LINE, lw=0.8,
                            ls=DASH if n["when"] else "-", zorder=2)
                if n["k"] == "G":
                    ax.text(x - 0.02, yy, n["name"], va="center", style="italic", color=FAINT, zorder=3)
                    e["x"] = x + 0.06
                    yy += ROW
                    continue
                dot(ax, x, yy, n["k"])
                for j, l in enumerate(e["lines"]):
                    if j == 0 and " — " in l:
                        nm, val = l.split(" — ", 1)
                        t = ax.text(x + 0.09, yy, nm, va="center", color=INK, zorder=3)
                        fig.canvas.draw()
                        bx = t.get_window_extent().transformed(ax.transData.inverted()).x1
                        ax.text(bx + 0.08, yy, val, va="center", color=MUTED, zorder=3)
                    else:
                        ax.text(x + 0.09, yy + j * ROW, l, va="center", color=MUTED if j else INK, zorder=3)
                yy += ROW * len(e["lines"])
            y += b["h"] + SG
    save(fig, name)


if __name__ == "__main__":
    draw(MODEL, "cap_model_tree.png")
    draw(LAUNCHER, "cap_launcher_tree.png")
    draw(GUIDANCE, "cap_guidance_tree.png")
