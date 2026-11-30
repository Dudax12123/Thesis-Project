# Plan: Figure 5.2 with model, launcher and guidance variables

Source script: `dev-notes/figures/fig_ascent_variables_b.py`. Nothing is drawn yet.

## Layout: one time axis, three layers

    | Rise | Kick | Stage-1 burn | Staging | Burn 1 | Coast | Burn 2 |
    |  altitude curve with the GUIDANCE variables, as today          |
    |  [law 1          ][law 2                                     ] |
    LAUNCHER
       lift-off mass at pad; fairing at 65 km; MECO; separation, ignition delays (points)
    |  [stage-1 thrust, Isp, engine model][  ][ stage-2 thrust, Isp ][  ][ ... ] |
    MODEL AND AMBIENT
       launch latitude, altitude (point at the pad)
    |  [atmosphere: density, pressure, drag, lift -> up to 65 km ]  |
    |  [gravity, planet, rotation, Coriolis and centrifugal: whole flight       ]|

- Position says **where**: a marker on the shared axis for a variable that acts at one instant, a bar for one that
  acts over an interval.
- Colour says **which group** (three colours, one per subsection of 5.2).
- Kind (input or constant) and values stay in the three trees, so the figure does not repeat them.

## Placement

| Group | At one point | Over an interval |
|---|---|---|
| Launcher | stage and payload masses (pad); fairing mass (jettison); main-engine cut-off at depletion; stage-1 dry mass (separation); staging delays | F_T, Isp and engine model of stage 1; nozzle exit area (stage-1 burn); F_T, Isp of stage 2 (both burns); A, C_D (with the atmosphere) |
| Model and ambient | launch latitude and altitude (pad); atmosphere-exit criterion | atmosphere (density, pressure, wind: none), drag, lift; planet, gravity; rotation, Coriolis and centrifugal terms |
| Guidance (as today) | t_k, kick and gamma_p, hand-off, burn end, coast end, orbit closure | Δt_r%, coast start, Δt_c, laws 1 and 2 |

Not tied to the flight (point mass, vertical plane, control variable alpha): leave to the trees.

## To settle before drawing

1. **Atmosphere bar.** The 65 km crossing jettisons the fairing. Density and drag are not switched off there in
   every run (stage 2 flies with or without drag, `STAGE2_DRAG`). Check what each run does, then end the bar
   accordingly (solid to 65 km, faded beyond if drag continues).
2. **Order of MECO and 65 km.** The figure must place the crossing inside the stage-1 burn, as in the flown runs.
3. **Lift.** The trees show it as an input; the thesis says it is not simulated. Settle before drawing it.
4. **Target variables** (h_f, inclination, azimuth, payload): shown at insertion; only h_f is there today.

## Constraints and steps

- 10 pt text at full width. The figure grows from about 3.5 in to about 5.5–6 in tall, still one figure on a page.
- Short labels (symbol or two words); the trees carry names and values.
1. Settle points 1–4.
2. Extend the script into a new output file, so the current figure is kept.
3. Check the print size, then review the draft figure.
4. Update the caption, the lead-in sentence and the PDF.
