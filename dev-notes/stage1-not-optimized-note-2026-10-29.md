# Note to write: why Stage 1 is not optimized and guidance starts at Stage-2 ignition

Status: DRAFT for discussion, 2026-10-29. Nothing is in the thesis yet. Likely home: Chapter 5
(how and why), near the description of the flight phases; the future-work sentence goes in Chapter 7.

Points marked **[verify]** are claims I have not checked against the code or the bibliography.

---

## Draft text

### Why Stage 1 is not steered by the guidance laws

The atmospheric phase of an ascent is conventionally flown open loop. Aerodynamic loads
dominate the dynamics there, and the pitch history is shaped to keep the angle of attack small
and the dynamic pressure within structural limits, not to hit a terminal condition
**[cite: the literature reason already in Chapter 2/3; point to it]**. The closed-loop laws
compared in this work (PEG, Apollo, CPR and the others) are in contrast derived for a vacuum,
or for drag small enough to treat as a disturbance. Applying them inside the atmosphere would
use them outside the regime they were designed for. The simulator therefore flies Stage 1 as a
fixed, shared prefix: a vertical rise followed by a single pitch-over kick, then the
gravity-turn flight to Stage-1 burnout.

### Why guidance starts at Stage-2 ignition and not at atmospheric exit

Leaving the atmosphere does not, by itself, make the vehicle ready for a closed-loop law. At the
atmosphere exit (65 km) the vehicle is still on Stage 1, and three things still stand between it
and a guided burn:

1. **The burn is not a free choice.** Stage 1 burns until its propellant is exhausted. There is
   no cutoff time to choose, so the one decision a terminal-targeting law makes best, when to
   stop thrusting, does not exist yet. Stage 2 is where the cutoff, and with it the choice of
   final burn time, becomes a degree of freedom.
2. **The time-to-go estimate breaks at the stage boundary.** The laws estimate the remaining
   burn from the rocket equation of the stage that is currently burning. Stage 1 ends in a
   discontinuity in mass, thrust and exhaust velocity, followed by an unpowered coast to
   separation and an ignition delay. An estimate made before it cannot see it. The segmented
   mode had to replace the estimate with planned deadlines taken from the optimal reference for
   exactly this reason.
3. **Fair comparison needs one common starting state.** Starting every law at Stage-2 ignition
   means all of them, and every optimizer architecture, inherit an identical Stage-1 flight and
   differ only in what they do afterwards. A hand-over at atmospheric exit would make the
   hand-over altitude a further variable, and the results would then mix the effect of the law
   with the effect of where it was switched on.

The segmented-guidance case (Section 4.5.3 / 6.4) is the exception that confirms the point: it
does steer during Stage 1, but only by aiming at waypoints from the indirect-PMP reference and
using planned deadlines, i.e. by importing the very information a Stage-2 law does not need.

### Why Stage 1 is not optimized

Optimizing Stage 1 would need an objective for Stage 1 itself, and the objective used for the
rest of the thesis does not transfer. Orbit insertion is a terminal condition of the whole
ascent. It cannot be handed to a stage that ends well short of it, in time, altitude
and speed:

- **The obvious proxy is not obviously right.** Stage-1 burnout is not a goal in itself. Maximizing
  burnout energy, or altitude, or velocity, each rewards a different pitch history, and a state
  that is best for the burnout may be worse for the stage that follows. The best Stage-1
  objective depends on what Stage 2 will do with the state, so it cannot be fixed beforehand
  without the coupling it is meant to replace.
- **Optimizing the whole ascent is a different problem.** Choosing Stage-1 steering for the
  orbit-insertion objective means a joint, full-ascent optimization: through the atmosphere,
  with drag and structural constraints (dynamic pressure, angle of attack), and with the
  stage-separation discontinuity inside it. That is a separate study with its own models and
  constraints. A previous attempt in this project, a full-ascent indirect PMP, was wound back
  to Stage 2 only (2026-07-08) **[verify the reason before citing it; do not cite from memory]**.
- **What is searched, and what is not.** The pitch-over kick angle is a decision variable of the
  searches, so the Stage-1 trajectory is not entirely untouched. What is held fixed is its
  *form*, a single kick followed by a gravity turn, not the kick value.
  **[verify: the kick is a variable in apogee_check, pso_coast and direct; in the PMP it is the
  7th variable. Say so precisely, or the sentence "Stage 1 is not optimized" will be read as
  stronger than what the code does.]**

### Future work (Chapter 7)

A natural extension is to define a Stage-1 objective and optimize the atmospheric phase against
it, for instance with the Stage-2 value of the resulting burnout state as the cost, or with a
joint optimization of both stages. Defining that objective, and the load and
angle-of-attack constraints that go with it, is a study in its own right and was left out of
this work.

---

## Points to decide before it goes in

- **Wording of the claim.** "Stage 1 is not optimized" versus "Stage 1 is not guided and its
  form is fixed; only the kick angle is searched". The second is accurate; the first is shorter.
- **Where it goes.** Chapter 5 as a short "Scope of the guided phase" paragraph, with one
  sentence in Chapter 7. Chapter 6 should only point back to it (chapter-roles rule).
- **Numbers.** The text above has none on purpose. If wanted: the 65 km exit altitude, the
  Stage-1 burnout altitude and time, and the separation and ignition-delay durations come from
  the stored archives, not from memory.
- **Point 1 under "ignition, not exit"** (no free cutoff in Stage 1) is the strongest and the
  least likely to be attacked. Point 2 depends on how the laws' t_go is described in Chapter 4.
