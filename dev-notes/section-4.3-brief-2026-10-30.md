# Section 4.3 brief (user's prompt of 2026-10-30, verbatim)

Source of the cards TF-01 to TF-10 on the Supervisor Annotation Review page. Later amendments are listed below the prompt.

> In the new section 4.3 I will tell you what to do in a crude manner which you will help me improve.
> Remember to make the bridge between the previous section.
> When explaining each architecture you can use the already writen explanation about each one. Remember to state the design vectors and penalty functions taking into account the new organization of the sections.
> So I want to start with a good introduction pointing to the background definition of a typical ascent with the vertical phase, kick maneuver, first stage, MECO, second stage with a coast in the middle and in the end there can be one or two circularization burns which will be explained in section 2.6.1 (to which you can point). Here we can also show table 4.1 and the second paragraph.The first paragraph will have to go because it already defines a limitation that we will enforce to the trajectory.
> Then we start a subsection for the segmented guidance (better title TBD)
> Based on this generic trajectory we can present the segmented law which doesnt enforce any law in the first stage and another only on the second stage. The segmented lets us choose whichever 2 laws we like wherever we want them to be used.
> Here we will also present all the information including the design vector, about this architecture. There is already an artifact with a draft for a subsection like this named "Segmented Guidance Draft" - use it.
> Then we start a subsection about the Direct Insertion
> There we can say that as was talked in chapter 3 (where it was said that in the endoatmospheric arc we should use open loop with no steering laws to limit the loads) and based on the literature (use the best refs we already have to support this) we enforce the first stage to be a gravity turn and then proceed to explain the direct insertion. Here we say that we can use PSO to optimize and we can use table 4.4 to explain that for some laws there are more variables but for the closed loop laws there are only 2 variables or 1 if instead of optimizing the time of burn we just let the laws use their own time to go and in this cases (1 or 2 variables) we can use a grid search.
> After that we start subsection about the pso coast
> We start by saying that, while maintaining the "new rules" which is for the first stage to be flown with a gravity turn and only apply the guidance law to the second stage, we wanted to add a coast to the second stage and then we can explain the pso coast method using the explanation already available. Here we can use any law by using PSO. We can also make a disclaimer that the closed loop laws are not made for coast architectures because they define their input based on the state and the remaining time of burn and dont have into account the possibility of coast (verify and correct this claims before implementing them). The open loop laws are all optimized by the PSO and refined
> Start a subsection for the optimal control case
> State that from the last architecture we can extract a special case in which we use optimal control to get the optimized trajectory.
>
> Previous architecture A will be moved to the appendix (which we are yet to organize). The reason is that we already have implemented a final circularization burn or burns for every architecture so we dont need that architecture A which isnt even realistic.
>
> Please make the drafts needed to better convey the changes you will need to make and so I can approve one by one.

## Amendments, same day

- SUPERSEDED order (see the last amendment): A segmented, B direct insertion, C swarm coast, D optimal control.
- Events table (Table 4.1) and its lead-in belong in §4.3, not §4.2.
- Figure 4.2 and Table 4.2 only at the end of the chapter, as a summary of all architectures; each architecture section gets its own trajectory figure (TF-10).
- The segmented architecture flies only 2 laws (one hand-off altitude).
- Each subsection starts by telling the story of why the reader is seeing that architecture.
- Pressing Implement on a card means apply, commit and push.
- The "Segmented Guidance Draft" artifact is NOT to be used (the brief's instruction to read it was a mistake). The segmented architecture is: two laws, a chosen hand-off altitude, both aimed at insertion; no waypoint, no reference, no coast-start waypoint, no second design vector. A PSO optimizes the kick angle and the second-stage coast, plus the constants of any open-loop law of the schedule. Aim is not a topic of this section.
- No \paragraph run-in headings in the subsections; Table 4.2 dropped; the coast-start waypoint results of Chapters 5-6 and the Extended Abstract are to be handled later.
- ORDER (latest, 2026-10-30): A segmented, B swarm coast, C optimal control, D direct insertion last. Direct insertion is presented at the end, explaining that some laws (the closed-loop ones) are made for a direct insertion and some missions are flown like this. The gravity-turn rule and the table of law constants therefore sit with the swarm coast. Letters B, C, D keep their old meaning; only the segmented architecture (was E) becomes A and the apogee architecture leaves.
