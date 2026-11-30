def ea_reference_profile(cases):
    """The atmospheric reference in one column: (a) the profile, (b) the steering
    of its first second-stage burn (review F-2, second pass; Q-1, 2026-10-23;
    T-1, 2026-10-24).

    (a) Altitude, flight-path angle, thrust acceleration and dynamic pressure on
    four parallel y-axes over one compressed time axis. To fit one column at
    10 pt the y-axes carry tick values only, each spine in its quantity's
    colour, and the quantities are named in a colour legend below the plots.
    The coast is shaded, MECO and both cut-offs dotted, and the waypoint
    marked on the altitude.
    (b) The steering angles over the first second-stage burn, where the law is
    fitted: the angle of attack, the pitch, and the linear-tangent law fitted to
    the pitch (sec63._tangent_fit, as in fig:reference_tangent_fit) dashed.
    """
    from Auxiliary import constants as const

    if "pmp_baseline" not in cases:
        return _skip("ea reference profile", ["pmp_baseline"])
    case = cases["pmp_baseline"]
    end = case.insertion_index()
    t = case.time[:end]
    alt_exit = float((case.manifest.get("config") or {}).get("ALT_NO_ATMOSPHERE", 65e3)) / 1e3
    crossed = np.where(case.alt_km[:end] >= alt_exit)[0]
    in_atm = t <= (t[crossed[0]] if crossed.size else t[-1])
    burns = pn.burn_intervals(case, stage2_only=True)
    series = {
        "alt": case.alt_km[:end],
        "gamma": case.gamma_deg[:end],
        "accel": case.thrust[:end] / case.mass[:end] / const.G_0,
        "q": np.where(in_atm, case.q[:end] / 1e3, np.nan),
    }
    spec = {k: (c, lim) for k, _l, c, lim in sec63.PROFILE_AXES}
    # Every axis starts at zero on the same baseline, and the top ticks of
    # altitude, flight-path angle and dynamic pressure sit at one height.
    spec["gamma"] = (spec["gamma"][0], (0.0, 90.0 * 540.0 / 500.0))
    spec["q"] = (spec["q"][0], (0.0, 60.0 * 540.0 / 500.0))
    names = {"alt": "Altitude [km]", "gamma": r"Flight-path angle $\gamma$ [deg]",
             "accel": r"Thrust accel. $T/(m g_0)$ [g]", "q": "Dynamic pressure [kPa]"}
    # Two ticks per axis, its zero and its top, so the axes can sit close.
    ticks = {"alt": [0, 500], "gamma": [0, 90], "accel": [0, 6], "q": [0, 60]}
    # Spine positions in axes fractions: two on the left, two on the right.
    spines = {"gamma": ("left", -0.135), "accel": ("right", 1.0), "q": ("right", 1.085)}

    # Axes boxes in inches from the foot: legend (two columns), (b), then (a).
    height = 4.87
    fig = plt.figure(figsize=(COLUMN_IN, height))
    ax = fig.add_axes([0.150, 2.90 / height, 0.700, 1.86 / height])
    ax_b = fig.add_axes([0.150, 1.27 / height, 0.795, 1.03 / height])
    hosts = {"alt": ax}
    for key in ("gamma", "accel", "q"):
        side, off = spines[key]
        tw = ax.twinx()
        tw.spines["right" if side == "left" else "left"].set_visible(False)
        tw.spines["top"].set_visible(False)
        tw.spines[side].set_visible(True)
        tw.spines[side].set_position(("axes", off))
        tw.yaxis.set_ticks_position(side)
        hosts[key] = tw
    legend = []
    for key, host in hosts.items():
        colour, lim = spec[key]
        tt, yy = st.thin(t, series[key])
        host.plot(tt, yy, color=colour, linewidth=1.15)
        host.set_ylim(*lim)
        host.set_yticks(ticks[key])
        host.tick_params(axis="y", colors=colour, labelcolor=colour, labelsize=FS, pad=1.0, length=2)
        side = "left" if key in ("alt", "gamma") else "right"
        host.spines[side].set_color(colour)
        host.spines[side].set_linewidth(1.2)
        legend.append(Line2D([], [], color=colour, linewidth=1.6, label=names[key]))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    coasts = case.coast_intervals()
    for s0, s1 in coasts:
        ax.axvspan(s0, s1, color=st.FAINT, alpha=0.45, linewidth=0)
    events = [(case.t_meco, "MECO")] + [(b[1], "SECO %d" % (i + 1)) for i, b in enumerate(burns)]
    for t_evt, text in events:
        if t_evt is None:
            continue
        ax.axvline(t_evt, color=st.INK, linestyle=":", linewidth=0.8)
        ax.annotate(text, xy=(t_evt, 1.0), xycoords=("data", "axes fraction"),
                    xytext=(-2, -3), textcoords="offset points", fontsize=FS,
                    color=st.INK, rotation=90, ha="right", va="top")
    wp = pn.waypoint(case)
    if wp is not None:
        pn.mark_waypoint(ax, wp, label="Coast-start waypoint")

    t_end = float(t[-1])
    c0, c1 = max(coasts, key=lambda s: s[1] - s[0])
    cut0, cut1 = c0 + sec63._COAST_MARGIN_S[0], c1 - sec63._COAST_MARGIN_S[1]
    ax.set_xlim(0.0, t_end + 10.0)
    ax.set_xscale("function", functions=pn.compressed_time(cut0, cut1, sec63._COAST_WIDTH_S))
    xt = list(np.arange(0.0, cut0, 200.0))
    xt.append(max(np.round(t_end / 10.0) * 10.0, np.ceil(cut1 / 10.0) * 10.0))
    ax.set_xticks(xt)
    ax.set_xticklabels(["%.0f" % v for v in xt])
    ax.tick_params(axis="x", labelsize=FS)
    ax.set_xlabel("Time [s]", fontsize=FS, labelpad=2)
    for cut in (cut0, cut1):
        ax.annotate("//", xy=(cut, 0.0), xycoords=("data", "axes fraction"),
                    ha="center", va="center", fontsize=FS, color=st.INK,
                    bbox={"boxstyle": "square,pad=0.05", "fc": "white", "ec": "none"})
    ax.grid(True, color=st.FAINT, linewidth=0.5, alpha=0.8)
    ax.set_axisbelow(True)
    ax.set_title("(a)", loc="left", color=st.INK, fontweight="bold", fontsize=FS, pad=2)

    # (b) The steering of the first second-stage burn, where the law is fitted.
    long_burns = [b for b in burns if b[1] - b[0] >= sec63.MIN_FIT_S]
    b0, b1 = long_burns[0]
    sel = (case.time >= b0) & (case.time <= b1)
    tb = case.time[sel]
    keep = np.ones(tb.size, dtype=bool)
    keep[1:] = np.diff(tb) > 0.0
    tb = tb[keep]
    # Colours of their own, so neither is read as a quantity of panel (a).
    steer = (("theta", r"Pitch $\theta$", sec63.OVERLAY_COLOURS["mach"]),
             ("alpha", r"Angle of attack $\alpha$", sec63.OVERLAY_COLOURS["thrust"]))
    for key, label, colour in steer:
        values = (case.theta_deg if key == "theta" else case.alpha_deg)[sel][keep]
        ax_b.plot(*st.thin(tb, values), color=colour, linewidth=1.15, label=label)
    tf, fitted, _rms = sec63._tangent_fit(case, b0, b1)
    ax_b.plot(tf, fitted, color=st.INK, linestyle="--", linewidth=1.0,
              label="Linear tangent fit")
    ax_b.set_xlim(b0 - 5.0, b1 + 5.0)
    ax_b.set_ylim(0.0, 16.0)
    ax_b.set_yticks([0, 5, 10, 15])
    ax_b.set_xlabel("Time [s]", fontsize=FS, labelpad=2)
    ax_b.set_ylabel("Angle [deg]", fontsize=FS, labelpad=2)
    ax_b.tick_params(labelsize=FS)
    ax_b.set_title("(b)", loc="left", color=st.INK, fontweight="bold", fontsize=FS, pad=2)
    st.tidy(ax_b, legend=False)

    legend += [Patch(color=st.FAINT, alpha=0.45, label="Coast (%.0f s)" % (c1 - c0)),
               ax.get_legend_handles_labels()[0][-1]]
    legend += ax_b.get_legend_handles_labels()[0]
    fig.legend(handles=legend, loc="lower center", ncol=2, fontsize=FS, frameon=False,
               bbox_to_anchor=(0.486, -0.005), handlelength=1.0, handletextpad=0.35,
               columnspacing=0.6, labelspacing=0.2, borderaxespad=0.1, borderpad=0.1)
    return st.save(fig, "ea_reference_profile.png")
