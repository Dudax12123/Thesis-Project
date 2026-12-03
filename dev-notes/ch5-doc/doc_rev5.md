# Chapter 5 — Implementation

The previous chapters supply the parts from which an ascent is built. Chapter 2 set out the model of the flight: the forces, the atmosphere, the rotating Earth and the equations of motion in a vertical plane. Chapter 3 posed the ascent problem and presented the guidance laws that steer the vehicle to its target, and Chapter 4 the algorithms that optimize an ascent.

This chapter joins these parts and gives each choice made in doing so, with its reason. It first describes the simulator and what it does. It then goes through the variables that a simulation needs, how the simulator handles each one, and the limitations that follow. Finally, it explains how the variables left to define are reduced to a design vector that an optimizer can search, and defines the four ascent cases used in this work.

## 5.1 The Simulator

The simulator is a program written in Python that flies the ascent of a two-stage vehicle from the pad to the target orbit. It treats the vehicle as a point mass in a vertical plane, whose state is the downrange distance, the radius, the speed, the flight-path angle and the mass, and integrates the equations of motion of Chapter 2. A guidance law of Chapter 3 steers the flight, and its only output is the angle of attack.

One flight is a sequence of phases, each integrated with an adaptive Runge–Kutta method. At every event that changes the dynamics, such as main-engine cut-off or the fairing jettison, the integration stops, the vehicle is updated and the integration restarts. A closed-loop law updates its coefficients once per guidance cycle from the current state of the vehicle. Appendix A.3 describes the integration and the detection of events.

A flight returns its trajectory, the propellant left at insertion and the budget of velocity losses. Each flight is stored with its full configuration, so that every result can be traced to the settings that produced it.

A single flight needs every one of its variables to be given. To choose some of them, the simulator flies the ascent many times in two nested loops (Figure 5.1). In the outer loop, an optimizer of Chapter 4 proposes a value for each *design variable*, a variable that it is left to choose. In the inner loop, one ascent is flown with those values, and a cost J computed from its final state is returned to the optimizer, which proposes the next values.

&#91;image: Figure 5.1\]

Figure 5.1: The optimization loop. In the outer loop the optimizer proposes the design variables; in the inner loop one ascent is flown with them, the guidance law steering the vehicle from its state and the dynamics returning the rates that are integrated into the next state. The cost computed from the final state is returned to the optimizer.

The two loops meet only at the design variables and the cost. The optimizer sees nothing else of the flight, and the flight sees nothing of how its variables were chosen. This separation keeps the simulator modular: the optimizer or the guidance law can be changed without touching the other. Every flight also uses the same models, so that a difference between two results does not come from the simulator itself.

## 5.2 Simulator Capabilities

A simulation needs a large number of variables, which fall into three groups: the *model and ambient* variables (the planet, the launch site, the atmosphere and the physical model), the *launcher* variables (the stages, the engines and the aerodynamic data) and the *guidance* variables (the target, the kick, the steering and the burn sequence). Figure 5.2 shows how an ascent flown by the simulator can be defined. It presents the guidance variables that define the trajectory, each at the point or over the phase of the flight where it takes effect in the simulation.

&#91;image: Figure 5.2\]

Figure 5.2: The guidance variables on the phases of the ascent. Durations are not to scale.

Each of the next three subsections takes one group. It first presents the options that a launch simulator could offer, and then a figure that states which variables this simulator has and how it defines each one. Appendix A explains the options that are not described here. The figures mark each variable by its *kind*:

- a *constant* is set by the simulator and cannot be changed by the user; the constants, in some cases, can be limitations of the simulator;
- an *input* is set by the user, either as a number, such as the target altitude, or as a choice between ways in which the simulator acts on a variable: the pitch-over, for example, is either an instantaneous jump of the flight-path angle or a triangular ramp of the angle of attack over a period of time.

### 5.2.1 Model and Ambient Variables

In general, the planet can be any planet or moon and can be modeled at several levels of fidelity. Its shape may be a sphere or an oblate ellipsoid, and its gravity field a point mass, a point mass with the J\_2 term of the oblateness, or a full harmonic expansion \[vallado2013fundamentals\]. The launch site may lie at any latitude, longitude and altitude, and the planet may rotate or not.

The atmosphere may be absent, exponential with a single scale height, or tabulated as in the U.S. Standard Atmosphere \[usstandard1976\]. Winds may be ignored, given as a profile or drawn as dispersions, and the aerodynamic coefficients may depend on the Mach number and the angle of attack. The vehicle may be a point mass in a vertical plane or in three dimensions, or a rigid body with attitude dynamics. The rotating-frame terms, the drag and the lift may each be carried or left out.

This simulator implements part of these options, as Figure 5.3 defines: a spherical Earth with point-mass gravity, an exponential atmosphere without wind, aerodynamic coefficients that depend on the angle of attack but not on the Mach number, and a point mass that moves in the vertical plane and pitches (3DoF). The atmosphere, the lift, the rotation and the Coriolis and centrifugal terms can each be switched off. The launch longitude is not considered: on a spherical Earth and in a planar ascent nothing depends on it, and the rotation enters only through the launch latitude.

Since the vehicle moves in the vertical plane, it has no cross-range motion. With the Earth rotating, the Coriolis acceleration also has a component across that plane. It is not integrated, but computed along the flight as a diagnostic: the lateral force that the attitude control would have to supply to hold the launch azimuth (Section 2.5.3) and reach the required orbit inclination.

&#91;image: Figure 5.3\]

Figure 5.3: Model and ambient variables, and what this simulator implements for each.

### 5.2.2 Launcher Variables

In general, a launcher may have one or more stages in series and parallel boosters that burn beside the core. Each stage is defined by its structural and propellant masses, the thrust and specific impulse of its engines, and the aerodynamic data of the stack; the payload and the fairing complete the mass.

The engine thrust may be held at one value, ramped in time, or computed from the ambient pressure on the nozzle. The engines may be throttled, shut down and restarted, and a stage may keep a propellant reserve. The staging events may be timed or triggered by the state, and the flight may be bounded by limits on the dynamic pressure, the acceleration and the heating.

Figure 5.4 defines which of these options the simulator implements. The launcher is the Falcon 9, and its data are constants of the simulator; only the engine models are chosen by the user. The stage masses, thrusts and specific impulses are compiled from Falcon 9 v1.2 and Block 5 data \[NASA\_Falcon9v12\_Datasheet\_2018, Wevolver\_Falcon9v12\_Block5\_2019, SpaceX\_Falcon9\_2025\], and the fairing mass is taken from the NASA data sheet \[NASA\_Falcon9v12\_Datasheet\_2018\]. The reference area is the cross-section of the vehicle body, and the staging delays are assumed values.

The aerodynamic coefficients follow Eq. (2.10). The zero-lift drag coefficient is held constant in Mach, as is usual in preliminary ascent analysis \[Edberg\], at C\_D0 = 0.2: the value that measured launcher drag coefficients approach over much of the flight envelope, and that ascent studies adopt \[Edberg, tewari2011advanced\]. This removes the need for a Mach-dependent aerodynamic database while keeping the altitude and speed dependence that dominates the drag loss.

The normal-force slope is the slender-body value C\_Nα = 2 rad⁻¹ \[Edberg\], so Eq. (2.11) gives C\_Lα = 1.8 rad⁻¹ and k\_D = 0.62. Supersonic slopes are higher, about 2.9 rad⁻¹ for the nose of the Saturn V at Mach 1.7 \[Edberg\], so the lift is a lower estimate. Both coefficients refer to the body cross-section. The fairing is taken at the body diameter, so the nose is a single smoothly varying shape on that area, and the cylindrical stages add no normal force \[Edberg\].

The engines burn at full thrust, the first stage burns to depletion, and the second stage restarts once at most. No load or heating limit is enforced during the flight; the loads are recorded so that a flight can be checked afterwards.

&#91;image: Figure 5.4\]

Figure 5.4: Launcher variables, and what this simulator implements for each.

### 5.2.3 Guidance Variables

In general, the target may be a circular or an elliptical orbit of any altitude and inclination. The vertical rise may end at a set time, altitude or speed, and the pitch-over that follows may be an instantaneous change of the flight-path angle or a programmed pitch profile, of a set or an optimized size.

One guidance law may steer the whole ascent, or several in sequence, each handing over to the next at an altitude, a time, a speed or a flight event. The command may be the pitch in one plane or the full thrust direction. A law that hands over may aim at orbit insertion, as the last one does, or at a *waypoint*: a point along the ascent defined by an altitude, a velocity and a flight-path angle.

A closed-loop law takes its coefficients from the state at each update, an open-loop law needs its constants c, and the optimal-control law needs its initial costates λ\_0 (Chapter 3). The constants and the costates may be set or optimized.

The second stage may fly one burn or several separated by coasts. Each burn and coast may end at a set time, on a condition of the flight, or on the guidance law's own time-to-go, and the orbit may be closed by a finite burn or by impulsive burns.

This simulator implements part of these options, as Figure 5.5 defines: circular targets, a vertical rise set by time, at most two laws, both commanding the angle of attack and aimed at orbit insertion, and at most one coast in the final stage.

&#91;image: Figure 5.5\]

Figure 5.5: Guidance variables, and what this simulator implements for each.

### 5.2.4 Limitations

Each constant of the three figures limits what the simulator can represent. Together they restrict it to a point mass that moves in the vertical plane and is steered by its angle of attack, a spherical Earth with point-mass gravity, an exponential atmosphere without wind, aerodynamic coefficients constant in Mach, the two-stage Falcon 9, a circular target, a vertical rise set by time and a single coast. The loads and the heating are checked only after the flight, since no path constraint can bound them. As a point mass, the vehicle carries no pitching moment: the moment of the normal force, and the side thrust of the engine gimbal that trims it \[Edberg\], are not modeled, and α is realized without lag (Section 2.5.1).

Most of these limits are kept because removing them would add more complexity to the implementation than this study needs. Five need their own reason:

- The optimal-control law can only be used in the second stage. In the lower stage, its costate equations would have to include the aerodynamic forces, and the costates would have to be matched across the staging, where the mass and the thrust change abruptly. This would add complexity to the implementation and depart from the literature reviewed.
- The first of two guidance laws can only aim at orbit insertion, since no waypoint can be set. A waypoint would need up to three values, depending on the law. These could be obtained in several ways, for example by adding them to the search so that they are optimized, or by taking them from a trajectory computed beforehand. This is possible, but is left as future work.
- The first of two laws cannot be closed-loop. Without a waypoint, such a law plans a burn to the orbit that the second law abandons at the hand-off, so it would not give a realistic, or likely optimal, result. Started before the staging, it would also have to predict across it: the time-to-go of the explicit laws assumes a single stage (Section 3.4), and the drop of mass and thrust at separation breaks it. A closed-loop law is therefore started at second-stage ignition at the earliest.
- The first law is therefore open-loop. It needs no target before the orbit, and it can give an optimal result, within its form, since its constants are optimized in the outer loop with the rest of the flight. It also always flies through the atmospheric arc, where the steering is shaped to limit the aerodynamic loading, with a small, ideally near-zero, angle of attack, and closed-loop guidance is typically employed only once the vehicle has cleared the dense atmosphere (Section 3.2).
- The engines can only burn at full thrust, and no propellant reserve can be kept. A reserve would only subtract the same mass from the propellant left at insertion, the quantity compared.

## 5.3 From Free Variables to a Design Vector

The constants of Section 5.2 are already defined. The inputs are not: any admissible combination of their values and options defines an ascent, and these are the *free* variables. Searching all of them together is beyond the computational budget of this work, so the best trajectory over the whole space is not sought.

The problem is reduced instead. Some free variables are defined, by choice or from the literature, and the rest are left to the optimizer. A set of such decisions is an *ascent case*. The variables that it leaves to the optimizer form its design vector x, which is what the outer loop of Figure 5.1 searches. Figure 5.6 summarizes this reduction.

&#91;image: Figure 5.6\]

Figure 5.6: From the variables of a simulation to the design vector x, and the search method that its size selects.

The guidance law is one of these decisions. A law needs a starting point and a target, which are guidance variables that the ascent case defines or leaves free like any other. It may also add variables of its own. A closed-loop law adds none, since it determines its command from the state of the vehicle and the time-to-go that it estimates. An open-loop law prescribes the form of the pitch history but not its constants, and the optimal-control law needs its initial costates. Table 5.1 lists what each law can add to x.

Table 5.1: Variables added to the design vector x by each guidance law.

| Law | Variables |
| --- | --- |
| Gravity turn | none |
| Constant pitch rate | θ̇ |
| Linear tangent | θ\_i, θ\_f |
| Bilinear tangent | θ\_i, θ\_f, η |
| Exponential pitch | a, b |
| Apollo guidance | none |
| Powered explicit guidance | none |
| Optimal-control law | λ\_0r, λ\_0v, λ\_0γ |

The size of x decides how it is searched. With one or two variables, the grid search with Brent refinement is used. With more, its cost grows exponentially, so the particle swarm is used instead, and its result can then be refined locally (Section 4.2). Defining variables is therefore what makes the optimization affordable, and the choice of what to define is what distinguishes one ascent case from another.

## 5.4 Ascent Cases

Section 5.3 showed how the problem is reduced to a design vector that can be optimized, by defining ascent cases that fix some of its variables. This section sets out the four ascent cases of this work. Ascent Cases A, B and C are ascents flown on one common model and compared with one another; Ascent Case D re-flies one of them on other models, to measure how far the comparison depends on the model chosen. They are not the only ascent cases the simulator can fly: any set of choices that respects the limitations of Section 5.2.4 defines another, and the settings of Appendix A select it.

### 5.4.1 The Common Ascent

All four fly the same typical ascent: a vertical rise, the pitch-over kick, the first-stage burn up to main-engine cut-off, and a second stage that can coast, ended by a final burn that circularizes the orbit. Ascent Cases A to C fly it through the exponential atmosphere over a non-rotating Earth. Table 5.2 gives the variables that every ascent case defines in the same way, and Figure 5.7 places them on the ascent.

The Earth is held still so that the three ascent cases differ only in their guidance and their search. The rotation adds the launch-site speed and the Coriolis and centrifugal terms of Section 2.5.3, which act on every ascent; Ascent Case D measures their effect on its own, and that of the atmosphere.

Each stage is steered by one guidance law, and the hand-off between the two is the stage change: the first law steers from the kick to MECO, the second from second-stage ignition to insertion. The stage change is chosen for two reasons. First, the stage change falls close to the atmospheric exit: the first-stage flight ends in the upper atmosphere \[Edberg\], and three Falcon 9 flights climb through 65 km between 7 and 11 s before MECO \[TelemetryData\_shahar603\]. A hand-off at the exit would therefore change the ascent little, while staging is an event of the vehicle that every trajectory meets at the same mass.

Second, a closed-loop law started before staging would have to predict across it. The time-to-go of the explicit laws assumes a single stage (Section 3.4), and the drop of mass and thrust at separation breaks it; the optimal-control law would need the staging conditions on its costates as well. Starting both at second-stage ignition avoids this.

The first-stage law therefore flies the whole atmospheric arc, and only open-loop laws are flown there. Along the endo-atmospheric arc the steering is shaped to limit aerodynamic loading, with a small, ideally near-zero, angle of attack, and the gravity turn is a common way of flying it \[Ulrich, Edberg, teofilatto2025trajectories\]. Closed-loop guidance is typically employed only once the vehicle has cleared the dense atmosphere (Section 3.2). An open-loop law also needs no target before the orbit, since its constants are set by the optimizer together with the rest of the flight.

&#91;image: Figure 5.7\]

Figure 5.7: The phases and events common to every ascent, with their values (Table 5.2). The second-stage arcs are set by each ascent case. Neither axis is to scale.

Appendix A.3 explains how the events of the table are detected and enforced in the simulation.

Table 5.2: Variables fixed in every ascent, and their values.

| Variable | Value or condition | Role |
| --- | --- | --- |
| Earth rotation | None | Changed only in Ascent Case D |
| Atmosphere | Exponential, no wind | Changed only in Ascent Case D |
| Vertical rise | 7.5 s | Ends in the pitch-over kick |
| Kick profile | Instantaneous jump of γ to γ\_p | The angle γ\_p is searched |
| Atmosphere exit | h = 65 km\* | Fairing jettisoned, instantaneous mass drop |
| Main-engine cut-off | First-stage propellant exhausted | Ends the first powered arc |
| Stage separation | t = t\_MECO + 3 s | Inert-mass drop |
| Second-stage ignition | t = t\_MECO + 8 s | Starts the second-stage arcs |
| Guidance hand-off | Stage change | Open-loop law before MECO, second law from ignition |
| Final orbit | Circular, h = 280 km | Target of the insertion |

*Footnote of Table:* The altitude, the geometric criterion of Section 2.2.4 with its usual value of about 65 km, is adopted as the atmosphere-exit criterion so that the fairing is always jettisoned at the same point of the ascent, whatever the trajectory flown. A load- or heating-based threshold would move the jettison with the variables being optimized and compromise the comparison between results.

At lift-off, a guard against the 1/v singularity of Eq. (2.20) and a hold of γ̇ at zero keep the vehicle vertical during the rise.

### 5.4.2 Variables Left Free

After fixing the ascent variables common to the four ascent cases, the variables of Table 5.3 remain. Each ascent case defines some of them, finds others not needed, and hands the rest to the optimizer's design vector x; a figure for each case shows the three groups.

Table 5.3: Variables left free by Table 5.2.

| Variable | Symbol | Meaning |
| --- | --- | --- |
| Pitch-over angle | γ\_p | Flight-path angle to which the kick drops γ |
| Coast duration | Δt\_c | Length of the unpowered arc between the two second-stage burns |
| Burn fraction | Δt\_r% | Second-stage burn time Δt\_1+Δt\_3, as a percentage of the maximum burn time T\_max,2 |
| Coast start | coast-start% | Onset of the coast: the first burn Δt\_1, as a percentage of Δt\_1+Δt\_3 |
| First-stage law | — | The open-loop law that steers from the kick to MECO |
| First-stage constants | c\_1 | Constants of that law (Table 5.1) |
| Second-stage law | — | The law that steers from ignition to insertion |
| Second-stage constants | c\_2 | Constants of that law (Table 5.1): those of an open-loop law, or the initial costates λ\_0 of the optimal-control law |

The bounds of the constants of Table 5.1 are given with the optimizer settings (Section 6.1.3).

The time of the exponential law restarts at the beginning of each burn, so that the pitch returns to a at the start of the final burn; the tangent laws instead run continuously through the coast (Section 3.4.1).

### 5.4.3 Ascent Case A: Gravity Turn and Coasted Insertion

Ascent Case A flies the first stage as a gravity turn started by the pitch-over and the second stage with one guidance law of choice, following a thrust–coast–thrust profile. The first stage is then the same passive turn for every law, so the case compares the second-stage laws on equal terms.

Figure 5.8 shows which variables of Table 5.3 the ascent case defines and which it leaves to the design vector of Eq. (5.1).

&#91;image: Figure 5.8\]

Figure 5.8: Ascent Case A: variables defined and left free.

Any guidance law can be flown in the second stage, closed-loop or open-loop, since the swarm searches the vector whichever law steers. Figure 5.9 shows the flight, with the swarm placing the coast between the two burns of that law.

&#91;image: Figure 5.9\]

Figure 5.9: Ascent Case A: gravity turn and coasted insertion.

The second stage is a thrust–coast–thrust sequence of three arcs, following an established multi-arc decomposition of the ascending path \[pontani2014particle\]. The coast is a free interval, so the design vector holds the timing of the three arcs and the kick angle, and is searched by PSO \[Morgado2022\_MultistagePrelimDesignTrajectoryOpt\],

```latex
\mathbf{x} = \bigl[\,\Delta t_c,\; \Delta t_{r}\%,\; \text{coast-start}\%,\; \gamma_p,\; \mathbf{c}_2\,\bigr], \tag{5.1}
```

where c\_2 holds the constants of the law and is empty when the law is closed-loop. The vector has four variables for a closed-loop law, and up to seven otherwise. The swarm of Section 4.2.1 searches it, and the objective function to be minimized is the penalized sum J of Section 4.2.3.

Expressing the two timing variables as percentages rather than absolute times keeps the search bounds independent of the vehicle, so that the same bounds remain admissible if the propellant loading changes.

The closed-loop laws fit this ascent case only in part. Each plans a single burn to its target from the current state, with a time-to-go taken from the propellant that remains, and none accounts for a coast, so they are made for a direct insertion. Before the coast, such a law steers the first burn as a direct insertion into the final orbit; the swarm then cuts that burn short and inserts a coast that the law did not plan, and after the coast the law re-targets from the state it finds. The laws remain admissible, but the steering of the first burn is made for a trajectory without a coast.

### 5.4.4 Ascent Case B: Gravity Turn and Direct Insertion

The closed-loop laws are made for a direct insertion (Section 5.4.3), and a low Earth orbit may be reached that way \[Edberg\]. Ascent Case B is Ascent Case A without the coast: the second stage is a single continuous burn of chosen length, so the burn itself must end at the target altitude, speed and flight-path angle. It flies the closed-loop laws as they are designed, and, set against Ascent Case A, shows what the coast is worth for each law.

Figure 5.10 shows which variables of Table 5.3 the ascent case defines and which it leaves to the design vector of Eq. (5.2).

&#91;image: Figure 5.10\]

Figure 5.10: Ascent Case B: variables defined and left free.

With no coast, the coast duration is zero, and the coast start and the initial costates are not needed. Figure 5.11 shows the flight.

&#91;image: Figure 5.11\]

Figure 5.11: Ascent Case B: gravity turn and direct insertion.

The design vector, with the variables of Table 5.3, is

```latex
\mathbf{x} = \bigl[\,\gamma_p,\; \Delta t_{r}\%,\; \mathbf{c}_2\,\bigr], \tag{5.2}
```

the pitch-over angle, the second-stage burn duration as a percentage of the maximum, and the constants c\_2 of an open-loop law, those of Table 5.1, empty for a closed-loop law. The objective is the penalized sum J of Section 4.2.3, with the flight-path-angle weight lowered to w\_γ = 3.

The lower value is set for the gravity turn. With α = 0 the thrust does not act on the flight-path angle (Eq. (2.20)), so for a given vehicle the turn is set by the kick \[culler1957universal\_gravity\_turn, Edberg\], and a steeper turn ends higher and slower \[teofilatto2025trajectories\]. The kick and the burn length are then two variables for three insertion conditions, which cannot in general be met together, and the weights decide which error remains. The lower w\_γ favors the altitude.

The number of variables depends on the law, and so does the optimizer. With an open-loop law the vector has three to five variables and is searched by the swarm of Section 4.2.1. A closed-loop law appends no constants, and is searched by the nested grid of Section 4.2.2, with 500 values of γ\_p over \[1.50, 1.57\] rad and 21 burn lengths over 50–100%. Its design vector is

```latex
\mathbf{x} = \bigl[\,\gamma_p,\; \Delta t_{r}\%\,\bigr], \tag{5.3}
```

or, for a law that ends its burn on its own time-to-go, which fixes the burn length,

```latex
\mathbf{x} = \bigl[\,\gamma_p\,\bigr]. \tag{5.4}
```

### 5.4.5 Ascent Case C: Open-Loop First Stage and Optimal Control

Ascent Cases A and B fix the form of the steering in both stages: a gravity turn, then a law of set form whose constants at most are optimized. Optimal control asks instead for the best second-stage steering the problem allows, whatever its form.

Ascent Case C follows the formulation of \[Morgado2022\_MultistagePrelimDesignTrajectoryOpt\]: the optimal-control law of Section 4.1.5 steers the second stage, thrust–coast–thrust as in Ascent Case A. The first stage may be flown by any open-loop law, so the case also shows how much the first-stage program, held to a gravity turn in Ascent Cases A and B, changes the best ascent. With the gravity turn, Ascent Case C flies the first stage of Ascent Case A, and the two differ only in the second-stage steering.

Figure 5.12 shows which variables of Table 5.3 the ascent case defines and which it leaves to the design vector of Eq. (5.5).

&#91;image: Figure 5.12\]

Figure 5.12: Ascent Case C: variables defined and left free.

The optimal-control law takes over at second-stage ignition. There the reduced state \[s,r,v,γ,m\] is augmented with the adjoints \[λ\_r,λ\_v,λ\_γ\] (Eqs. (4.13)–(4.15) of Section 4.1.5), and the upper stage is flown under the optimal-control law of Eq. (4.17), the costates propagated continuously across the three arcs (Figure 5.13). Their initial values λ\_0 are not known, and they are the second-stage constants c\_2 of this law (Table 5.3), which join the design vector.

&#91;image: Figure 5.13\]

Figure 5.13: Ascent Case C: open-loop first stage and optimal control.

An open-loop first-stage law other than the gravity turn flies a non-zero angle of attack in the atmosphere, so the lift and the induced drag act from the kick. Each particle encodes the vector

```latex
\mathbf{x} = \bigl[\,\underbrace{\lambda_{0r},\;\lambda_{0v},\;\lambda_{0\gamma}}_{\mathbf{c}_2},\; \Delta t_c,\; \Delta t_{r}\%,\; \text{coast-start}\%,\; \gamma_p,\; \mathbf{c}_1\,\bigr], \tag{5.5}
```

the second-stage constants c\_2, here the three initial costates, followed by the timing of Eq. (5.1), the pitch-over angle and the constants c\_1 of the first-stage law: seven variables with the gravity turn, and up to ten otherwise. The costates are searched on \[-1,1\] (Section 4.1.5), and the vector is normalized to unit length at ignition, so that the transversality residual cannot be reduced by shrinking it.

The costates make the optimality conditions part of the problem. Like the terminal constraints, they are not enforced by the swarm, so they enter the cost as a fifth term, the residual of the stationarity conditions of Eq. (4.19), in the objective function of Section 4.2.3, Eq. (4.23). The best vector found by the swarm is then refined by a local refinement algorithm, which solves the optimality conditions from that starting point (Section 4.2.4).

### 5.4.6 Ascent Case D: Model Study

Ascent Cases A to C share the model of the common ascent, so their comparison holds for that model. Ascent Case D measures how far it depends on two of its choices. It takes Ascent Case C with the gravity turn in the first stage and the optimal-control law in the second, and flies it on two other models: once over a rotating Earth (D1), with the launch-site speed and the Coriolis and centrifugal terms of Section 2.5.3, and once without the atmosphere (D2), with no drag or lift.

The optimal-control law suits this study because its steering is not held to a set form: it adapts to each model, so the difference between the ascents comes from the model and not from how well a law fits it. Each run changes one model choice and keeps every other variable of Ascent Case C, the laws of both stages included. Figure 5.14 shows the variables.

&#91;image: Figure 5.14\]

Figure 5.14: Ascent Case D: variables defined and left free.

With the gravity turn the first stage needs no constants, so the design vector is that of Eq. (5.5) with c\_1 empty,

```latex
\mathbf{x} = \bigl[\,\underbrace{\lambda_{0r},\;\lambda_{0v},\;\lambda_{0\gamma}}_{\mathbf{c}_2},\; \Delta t_c,\; \Delta t_{r}\%,\; \text{coast-start}\%,\; \gamma_p\,\bigr], \tag{5.6}
```

seven variables. It is searched again under each model, with the objective and the refinement of Ascent Case C, so that each result is the best ascent of its model and not the ascent of another model flown away from its design.

### 5.4.7 Summary of the Ascent Cases

Figure 5.15 shows every pair of guidance laws that the ascent cases fly, and Table 5.4 sets the cases side by side. The pairs marked “No Case” belong to no ascent case and are not flown in this work, but they respect the limitations of Section 5.2.4, so the user can fly them in the simulator with the settings of Appendix A.

&#91;image: Figure 5.15\]

Figure 5.15: Combinations of first- and second-stage law flown by each ascent case. A, B, C and D are the ascent cases, and the outlined pairs are part of two of them.

Table 5.4: The four ascent cases.

| Case | First stage | Second stage | Coast | Model | Size of x |
| --- | --- | --- | --- | --- | --- |
| A | Gravity turn | Any law | Yes | Common | 4 to 7 |
| B | Gravity turn | Any law | No | Common | 1 to 5 |
| C | Open-loop law | Optimal control | Yes | Common | 7 to 10 |
| D | Gravity turn | Optimal control | Yes | Varied | 7 |

Two groups of pairs are shared. The seven that open with the gravity turn and end with an open- or closed-loop law belong to both Ascent Cases A and B: the laws are the same and the coast is not, so each pair shows what the coast is worth for its law. The gravity turn followed by optimal control belongs to Ascent Cases C and D, which differ in the model, so it shows how far the result depends on the rotation and on the atmosphere.

The other links follow the rows and columns. Along the first column, Ascent Case C keeps the gravity turn and the coast of Ascent Case A, so the two differ only in the second-stage law. Along the last row, the second-stage law is the same and only the first-stage law changes.

Chapter 6 flies these ascents and compares them through the propellant left at insertion.
