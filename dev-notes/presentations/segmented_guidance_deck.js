// Segmented multi-law guidance: a 12-slide explainer for the supervisor.
// Method only (no results, user 2026-10-28); content from thesis Section 4.5.3.
const path = require("path");
const pptxgen = require("pptxgenjs");
const SKILL = "C:/Users/eduar/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/5c26bba5-6d34-40a4-a25a-7272480ab8ff/0498f2fd-e89f-47ac-a071-6d1426706328/skills/pptx";
const { applyTheme } = require(SKILL + "/scripts/apply_theme.js");
const HERE = __dirname;
const OUT = path.join(HERE, "Segmented_Guidance.pptx");

// Palette taken from the thesis figures: law 1 green, law 2 amber, law 3 / PEG red, waypoint violet.
const THEME = {
  name: "Segmented Guidance",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F2A", lt1: "FFFFFF", dk2: "4A5163", lt2: "F1F2F5",
    accent1: "B23A2E", accent2: "3F7D55", accent3: "C98A12", accent4: "6A4C93",
    accent5: "2F4B7C", accent6: "8C8C8C", hlink: "2F4B7C", folHlink: "6A4C93",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Segmented multi-law guidance";
pres.author = "Eduardo De Almeida Helena";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;

// ---- layouts -----------------------------------------------------------
pres.defineSlideMaster({
  title: "DARK",
  background: { color: HEX.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: W - 2 * M, h: 1.5,
        fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.9, w: W - 2 * M, h: 1.6,
        fontSize: 20, color: C.background2, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.85,
        fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Segmented multi-law guidance", options: { x: M, y: 7.0, w: 6, h: 0.3,
        fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---- helpers -----------------------------------------------------------
const T = (slide, text, o) => slide.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 16, valign: "top" }, o));
const sub = (base, s, o = {}) => [{ text: base, options: o }, { text: s, options: Object.assign({ subscript: true }, o) }];
function badge(slide, x, y, label, fill, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.5, h: 0.5, fill: { color: fill }, line: { color: fill }, objectName: name });
  T(slide, label, { x, y, w: 0.5, h: 0.5, align: "center", valign: "middle", bold: true, color: C.background1, fontSize: 16 });
}
function card(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, objectName: name });
}
function arrow(slide, x1, y1, x2, y2, color) {
  slide.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color, width: 2, endArrowType: "triangle" } });
}

// ---- 1. title ------------------------------------------------------------
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
s.addText("Segmented multi-law guidance", { placeholder: "title" });
s.addText("How architecture E works, and where it can go next", { placeholder: "body" });
[["law 1", HEX.accent2], ["law 2", HEX.accent3], ["law 3", HEX.accent1], ["waypoint", HEX.accent4]].forEach(([l, c], i) => {
  s.addShape(pres.shapes.OVAL, { x: M + i * 1.9, y: 5.75, w: 0.28, h: 0.28, fill: { color: c }, line: { color: c }, objectName: "motif-" + l });
  T(s, l, { x: M + i * 1.9 + 0.38, y: 5.72, w: 1.4, h: 0.34, color: C.background2, fontSize: 14, valign: "middle" });
});
T(s, "Eduardo De Almeida Helena  ·  thesis progress meeting", { x: M, y: 6.6, w: 8, h: 0.35, color: C.accent6, fontSize: 14 });
s.addNotes("Goal of the talk: explain the segmented mode (architecture E, thesis Section 4.5.3), and agree on which extensions are worth pursuing.");

// ---- 2. the problem ------------------------------------------------------
pres.addSection({ title: "Method" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("The burn before the coast needs its own target", { placeholder: "title" });
// two arc rows: what each burn aims at
const rows = [
  { name: "One law (architecture B)", y: 1.55, t1: "aims at the orbit", c1: HEX.accent6 },
  { name: "Segmented (architecture E)", y: 3.55, t1: "aims at a waypoint", c1: HEX.accent4 },
];
const x0 = M, xs = 2.6, xb = 6.4, xc = 9.9, xe = W - M;
rows.forEach((r, k) => {
  T(s, r.name, { x: x0, y: r.y, w: 6, h: 0.4, fontSize: 18, bold: true });
  const y = r.y + 0.5, h = 0.6;
  s.addShape(pres.shapes.RECTANGLE, { x: x0, y, w: xs - x0, h, fill: { color: "ECECEC" }, line: { color: HEX.dk1, width: 0.75 }, objectName: "s1-" + k });
  T(s, "stage 1", { x: x0, y, w: xs - x0, h, align: "center", valign: "middle", fontSize: 14 });
  s.addShape(pres.shapes.RECTANGLE, { x: xs, y, w: xb - xs, h, fill: { color: HEX.accent5 }, line: { color: HEX.dk1, width: 0.75 }, objectName: "b1-" + k });
  T(s, "burn", { x: xs, y, w: xb - xs, h, align: "center", valign: "middle", fontSize: 14, color: C.background1, bold: true });
  s.addShape(pres.shapes.RECTANGLE, { x: xb, y, w: xc - xb, h, fill: { color: HEX.lt2 }, line: { color: HEX.dk1, width: 0.75 }, objectName: "c-" + k });
  T(s, "coast", { x: xb, y, w: xc - xb, h, align: "center", valign: "middle", fontSize: 14, color: C.text2 });
  s.addShape(pres.shapes.RECTANGLE, { x: xc, y, w: xe - xc, h, fill: { color: HEX.accent5 }, line: { color: HEX.dk1, width: 0.75 }, objectName: "b2-" + k });
  T(s, "burn", { x: xc, y, w: xe - xc, h, align: "center", valign: "middle", fontSize: 14, color: C.background1, bold: true });
  // targets under each burn
  const tag = (x, w, t, c) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + h + 0.15, w, h: 0.4, rectRadius: 0.2, fill: { color: c }, line: { color: c }, objectName: "tg-" + k + t });
    T(s, t, { x, y: y + h + 0.15, w, h: 0.4, align: "center", valign: "middle", fontSize: 14, bold: true, color: C.background1 });
  };
  tag(xs + 0.4, xb - xs - 0.8, r.t1, r.c1);
  tag(xc + 0.1, xe - xc - 0.2, "aims at the orbit", HEX.accent1);
});
card(s, M, 5.55, W - 2 * M, 1.05, "problem-note");
T(s, "With one law, the burn before the coast steers for an insertion the coast then interrupts: its plan is discarded. The segmented mode gives that burn an intermediate target.",
  { x: M + 0.3, y: 5.6, w: W - 2 * M - 0.6, h: 0.95, fontSize: 16, color: C.text2, valign: "middle" });
s.addNotes("Under the swarm-optimized-coast architecture every closed-loop law steers the pre-coast burn towards the final orbit as if it were a direct insertion; the swarm cuts that burn short and the coast discards its plan. The segmented mode replaces that target with a waypoint taken from the indirect reference.");

// ---- 3. the idea in one picture -----------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("Split the ascent among laws, each with its own target", { placeholder: "title" });
s.addImage({ path: path.join(HERE, "segmented_waypoints.png"), x: M, y: 1.45, w: 7.6, h: 7.6 / 1.683,
  altText: "Three-law schedule: law 1 to waypoint 2, law 2 to waypoint 3, law 3 after the coast to the orbit" });
const idea = [
  [HEX.accent2, "Schedule", "An ordered list of laws, each taking over when the vehicle climbs through its hand-off altitude hₖ."],
  [HEX.accent4, "Waypoint", "Each law aims at the reference's (h, v, γ) at the next hand-off; the last aims at the orbit."],
  [HEX.accent3, "Deadline", "Its time-to-go counts down to the reference's time at that waypoint."],
];
idea.forEach(([c, h, t], i) => {
  s.addShape(pres.shapes.OVAL, { x: 8.65, y: 1.6 + i * 1.75, w: 0.36, h: 0.36, fill: { color: c }, line: { color: c }, objectName: "idea-" + h });
  T(s, h, { x: 9.2, y: 1.55 + i * 1.75, w: 3.5, h: 0.45, fontSize: 20, bold: true });
  T(s, t, { x: 9.2, y: 2.0 + i * 1.75, w: 3.5, h: 1.15, fontSize: 15, color: C.text2 });
});
s.addNotes("Figure 4.4 of the thesis. The reference is the indirect (PMP) extremal; it is computed once, offline, and cached. A hand-off is an altitude crossing, so it can fall before staging or during the coast.");

// ---- 4. how a schedule runs ----------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("How a schedule runs", { placeholder: "title" });
const steps = [
  ["Kick", "swarm picks γₚ"],
  ["Law 1", "steers from lift-off"],
  ["Hand-off", "vehicle climbs through hₖ₊₁"],
  ["Next law", "aims at the next waypoint"],
  ["Final law", "aims at the orbit"],
];
const sw = 2.2, sg = 0.27;
steps.forEach(([h, t], i) => {
  const x = M + i * (sw + sg);
  s.addShape(pres.shapes.CHEVRON, { x, y: 1.6, w: sw, h: 1.25, fill: { color: i === 4 ? HEX.accent1 : HEX.accent5 }, line: { color: HEX.lt1 }, objectName: "step-" + i });
  T(s, h, { x: x + 0.5, y: 1.65, w: sw - 0.85, h: 1.15, align: "center", valign: "middle", bold: true, fontSize: 17, color: C.background1 });
  T(s, t, { x, y: 3.0, w: sw, h: 0.7, align: "center", fontSize: 14, color: C.text2 });
});
card(s, M, 4.05, 6.1, 2.6, "eq-card");
T(s, "Planned-deadline time-to-go", { x: M + 0.3, y: 4.25, w: 5.5, h: 0.4, bold: true, fontSize: 18 });
T(s, [
  ...sub("t", "go"), { text: " = " }, ...sub("t", "deadline"), { text: " − t", options: { breakLine: true } },
  ...sub("t", "deadline"), { text: " = " }, ...sub("t", "0"), { text: " + " }, ...sub("t", "ref"), { text: "(hₖ₊₁) − " }, ...sub("t", "ref"), { text: "(h(t₀))" },
], { x: M + 0.3, y: 4.8, w: 5.5, h: 0.95, fontSize: 18, fontFace: "Cambria", paraSpaceAfter: 6 });
T(s, "The rocket-equation estimate collapses at staging; the deadline keeps every law counting down across MECO.", { x: M + 0.3, y: 5.75, w: 5.5, h: 0.8, fontSize: 14, color: C.text2 });
card(s, 7.0, 4.05, 5.73, 2.6, "rule-card");
T(s, "Hand-offs are altitudes, not events", { x: 7.3, y: 4.25, w: 5.2, h: 0.4, bold: true, fontSize: 18 });
T(s, [
  { text: "A law can take over before staging, inside a burn, or during the coast.", options: { bullet: true, breakLine: true } },
  { text: "Stage 1 is steered through a hook in the equations of motion; Stage 2 reuses the coast architecture's integrator.", options: { bullet: true } },
], { x: 7.3, y: 4.8, w: 5.2, h: 1.7, fontSize: 15, color: C.text2, paraSpaceAfter: 6 });
s.addNotes("t0 is the instant law k takes over or a burn restarts; t_ref(h) is the reference's time at altitude h on its ascent. Without the deadline, t_go-dependent laws such as Apollo pin at a constant across the stage boundary.");

// ---- 5. the laws ---------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("Any law can sit anywhere; each has a weak spot", { placeholder: "title" });
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk1 }, fontSize: 14 } });
const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontSize: 14, color: HEX.dk1 }, o) });
const lawRow = (law, col, to, ends, inter, fin) => [cell(law, { bold: true, color: col }), cell(to), cell(ends, { align: "center", bold: ends === "yes" }), cell(inter), cell(fin)];
s.addTable([
  [hdr("Law"), hdr("Steers to"), hdr("Ends its burn"), hdr("As an intermediate law"), hdr("As the final law")],
  lawRow("Gravity turn", HEX.accent2, "no target, α = 0", "no", "cannot reach its waypoint; the next law inherits the miss", "insertion set by kick and burn timing alone"),
  lawRow("Apollo", HEX.accent3, "full state at a set time", "no", "–", "–"),
  lawRow("Vector PEG", HEX.accent1, "full state", "yes", "needs a coefficient freeze of at least 10 s", "a final burn shorter than the freeze flies open loop"),
  lawRow("Tangent laws", HEX.accent5, "flight-path angle", "no", "altitude and speed at the waypoint uncontrolled", "radius and speed set by burn timing alone"),
], { x: M, y: 1.5, w: W - 2 * M, colW: [1.7, 2.2, 1.35, 3.45, 3.43], border: { type: "solid", pt: 0.75, color: HEX.lt2 },
  fill: { color: HEX.lt1 }, valign: "middle", rowH: 0.75, autoPage: false });
card(s, M, 5.75, W - 2 * M, 0.85, "note-card");
T(s, "Also available: the indirect law, which replays the reference's α by altitude (open loop). A law that steers before staging does so at high dynamic pressure, where lift is neglected.",
  { x: M + 0.3, y: 5.85, w: W - 2 * M - 0.6, h: 0.65, fontSize: 14, color: C.text2, valign: "middle" });
s.addNotes("Table 4.x of the thesis. Only vector PEG ends its own burns, which is why it is the only possible final law of the law-terminated form on the next slide.");

// ---- 6. two forms --------------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("Two ways to end the second-stage burns", { placeholder: "title" });
const forms = [
  { x: M, head: "Swarm-timed", col: HEX.accent5, tag: "implemented",
    vec: [{ text: "x = [Δt" }, { text: "c", options: { subscript: true } }, { text: ", Δt" }, { text: "r", options: { subscript: true } }, { text: "%, coast-start%, γ" }, { text: "p", options: { subscript: true } }, { text: ", f₂ … fₙ]" }],
    pts: ["The swarm sets both burn lengths", "The final law aims at the orbit in every burn it flies", "Any law can be last; hand-offs anywhere below the orbit, the coast included"] },
  { x: 6.87, head: "Law-terminated", col: HEX.accent1, tag: "used in the thesis",
    vec: [{ text: "x = [Δt" }, { text: "c", options: { subscript: true } }, { text: ", γ" }, { text: "p", options: { subscript: true } }, { text: ", f₂ … fₙ]" }],
    pts: ["The final law ends each burn on its own time-to-go", "First burn aims at the coast-start waypoint, the second at the orbit", "Final law must end its own burn (vector PEG); hand-offs precede the waypoint"] },
];
forms.forEach((f) => {
  card(s, f.x, 1.5, 5.86, 3.75, "form-" + f.head);
  T(s, f.head, { x: f.x + 0.35, y: 1.75, w: 3.2, h: 0.5, fontSize: 24, bold: true, color: f.col === HEX.accent1 ? C.accent1 : C.accent5 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: f.x + 3.45, y: 1.8, w: 2.15, h: 0.42, rectRadius: 0.2, fill: { color: f.col }, line: { color: f.col }, objectName: "tag-" + f.head });
  T(s, f.tag, { x: f.x + 3.45, y: 1.8, w: 2.15, h: 0.42, align: "center", valign: "middle", fontSize: 12, bold: true, color: C.background1 });
  T(s, f.vec, { x: f.x + 0.35, y: 2.5, w: 5.2, h: 0.55, fontSize: 18, fontFace: "Cambria" });
  T(s, f.pts.map((p, i) => ({ text: p, options: { bullet: true, breakLine: i < f.pts.length - 1 } })),
    { x: f.x + 0.35, y: 3.2, w: 5.2, h: 1.95, fontSize: 16, color: C.text2, paraSpaceAfter: 8 });
});
badge(s, M, 5.6, "→", HEX.accent1, "forms-note-badge");
T(s, "In this form the burn lengths become outputs of PEG, so the swarm searches two or three variables instead of four or five.", { x: M + 0.75, y: 5.5, w: W - 2 * M - 0.75, h: 0.75, fontSize: 18, valign: "middle" });
s.addNotes("The law-terminated form removes the two burn-timing variables: the burn lengths become outputs of the law. The swarm keeps only the kick, the coast and the hand-off altitudes.");

// ---- 7. hand-off search --------------------------------------------------
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
s.addText("A mapping keeps the hand-offs in order", { placeholder: "title" });
T(s, [
  ...sub("h", "2"), { text: " = " }, ...sub("h", "lb"), { text: " + f₂ (" }, ...sub("h", "ub"), { text: " − " }, ...sub("h", "lb"), { text: ")", options: { breakLine: true } },
  ...sub("h", "k"), { text: " = " }, ...sub("h", "k−1"), { text: " + fₖ (" }, ...sub("h", "ub"), { text: " − " }, ...sub("h", "k−1"), { text: "),   fₖ ∈ [0, 1]" },
], { x: M, y: 1.55, w: 7.5, h: 1.1, fontSize: 22, fontFace: "Cambria", paraSpaceAfter: 6 });
// the mapping drawn on an altitude axis
const ax0 = M + 0.3, ax1 = 11.9, ay = 4.3, span = ax1 - ax0;
s.addShape(pres.shapes.LINE, { x: ax0, y: ay, w: span, h: 0, line: { color: HEX.dk1, width: 2 } });
[[0, "h lb"], [1, "h ub"]].forEach(([f, l]) => {
  s.addShape(pres.shapes.LINE, { x: ax0 + f * span, y: ay - 0.15, w: 0, h: 0.3, line: { color: HEX.dk1, width: 2 } });
  T(s, sub("h", l.split(" ")[1]), { x: ax0 + f * span - 0.5, y: ay + 0.25, w: 1.0, h: 0.4, align: "center", fontSize: 18, fontFace: "Cambria" });
});
const f2 = 0.35, h2x = ax0 + f2 * span, f3 = 0.55, h3x = h2x + f3 * (ax1 - h2x);
[[h2x, "h₂", HEX.accent3], [h3x, "h₃", HEX.accent1]].forEach(([x, l, c]) => {
  s.addShape(pres.shapes.OVAL, { x: x - 0.14, y: ay - 0.14, w: 0.28, h: 0.28, fill: { color: c }, line: { color: c }, objectName: "mark-" + l });
  T(s, l, { x: x - 0.5, y: ay + 0.25, w: 1.0, h: 0.4, align: "center", fontSize: 18, fontFace: "Cambria", color: c === HEX.accent1 ? C.accent1 : C.accent3 });
});
s.addShape(pres.shapes.LINE, { x: ax0, y: ay - 0.55, w: h2x - ax0, h: 0, line: { color: HEX.accent3, width: 2, beginArrowType: "triangle", endArrowType: "triangle" } });
T(s, "f₂ of the whole range", { x: ax0, y: ay - 1.05, w: h2x - ax0, h: 0.4, align: "center", fontSize: 15, color: C.accent3 });
s.addShape(pres.shapes.LINE, { x: h2x, y: ay - 0.55, w: h3x - h2x, h: 0, line: { color: HEX.accent1, width: 2, beginArrowType: "triangle", endArrowType: "triangle" } });
T(s, "f₃ of what is left above h₂", { x: h2x, y: ay - 1.05, w: h3x - h2x, h: 0.4, align: "center", fontSize: 15, color: C.accent1 });
card(s, M, 5.3, W - 2 * M, 1.3, "map-card");
T(s, [
  { text: "Every particle yields a strictly increasing schedule, so none is rejected for ordering laws out of sequence.", options: { bullet: true, breakLine: true } },
  { text: "Thesis cases: bounds from 10 km to 0.98 of the coast-start waypoint's altitude, so the hand-off always precedes the waypoint.", options: { bullet: true } },
], { x: M + 0.3, y: 5.45, w: W - 2 * M - 0.6, h: 1.05, fontSize: 15, color: C.text2, paraSpaceAfter: 6, valign: "middle" });
s.addNotes("The first law has no variable: it is anchored at the kick. An n-law schedule appends n − 1 fractions to the design vector. The objective is unchanged: the penalized burn-time sum J of the swarm architectures.");

// ---- 11. extensions ------------------------------------------------------
pres.addSection({ title: "Extensions" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Extensions" });
s.addText("Possible extensions", { placeholder: "title" });
const ideas = [
  ["A law after the coast", "A hand-off crossed during the coast gives the final burn a law of its own.", "ready to fly", HEX.accent2],
  ["Open-loop insertion (CPR)", [{ text: "Constant pitch rate for the last burn, ended by a velocity cut-off.", options: { breakLine: true } }, { text: "x = [Δt" }, { text: "c", options: { subscript: true } }, { text: ", γ" }, { text: "p", options: { subscript: true } }, { text: ", dθ/dt]" }], "needs code", HEX.accent3],
  ["Arc-keyed schedule", "Laws tied to arcs, not altitudes: gravity turn in the atmosphere, PEG to the waypoint, any law to insert.", "needs code", HEX.accent3],
  ["Follow the reference", "Pin the kick and the coast to the reference; search only the last law's constants.", "needs code", HEX.accent3],
  ["Other first-burn targets", "A transfer-orbit shape parameter, or a fixed aim point, instead of the reference's state.", "proposal", HEX.accent6],
  ["Smoother endgame", "Cap PEG's turn angle, or drop its rate term inside the coefficient freeze, for short final burns.", "proposal", HEX.accent6],
];
const gw = 3.85, gh = 2.4, gx = 0.39, gy = 0.3;
ideas.forEach(([h, t, tag, c], i) => {
  const x = M + (i % 3) * (gw + gx), y = 1.5 + Math.floor(i / 3) * (gh + gy);
  card(s, x, y, gw, gh, "idea-card-" + i);
  T(s, h, { x: x + 0.3, y: y + 0.25, w: gw - 0.6, h: 0.45, fontSize: 18, bold: true });
  T(s, t, { x: x + 0.3, y: y + 0.75, w: gw - 0.6, h: 1.05, fontSize: 14, color: C.text2 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.3, y: y + gh - 0.6, w: 1.9, h: 0.36, rectRadius: 0.18, fill: { color: c }, line: { color: c }, objectName: "tag-" + i });
  T(s, tag, { x: x + 0.3, y: y + gh - 0.6, w: 1.9, h: 0.36, align: "center", valign: "middle", fontSize: 12, bold: true, color: C.background1 });
});
s.addNotes("Ready to fly: the swarm-timed form already switches law when a hand-off is crossed during the coast. Needs code: CPR is not yet a segment law, and an arc-keyed hand-off would replace the altitude trigger by staging and coast events.");

// ---- 12. summary ---------------------------------------------------------
pres.addSection({ title: "Summary" });
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Summary" });
T(s, "Takeaways", { x: M, y: 0.6, w: 6, h: 0.7, fontSize: 32, bold: true, color: C.background1, fontFace: THEME.headFontFace });
T(s, [
  { text: "A schedule chains laws by altitude; each aims at the reference's state where the next one takes over.", options: { bullet: true, breakLine: true } },
  { text: "A deadline time-to-go lets any law steer across staging.", options: { bullet: true, breakLine: true } },
  { text: "The burns are timed by the swarm or ended by the final law, and the hand-offs are searched without ordering constraints.", options: { bullet: true } },
], { x: M, y: 1.5, w: 6.0, h: 4.6, fontSize: 18, color: C.background2, paraSpaceAfter: 14 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.2, y: 1.45, w: 5.53, h: 3.55, rectRadius: 0.08, fill: { color: "2A3040" }, line: { color: "2A3040" }, objectName: "questions-card" });
T(s, "For discussion", { x: 7.55, y: 1.7, w: 4.9, h: 0.5, fontSize: 22, bold: true, color: C.background1, fontFace: THEME.headFontFace });
T(s, [
  { text: "Is an offline reference waypoint acceptable as the input of a guidance law?", options: { bullet: true, breakLine: true } },
  { text: "Which extension is worth flying for the thesis: the law after the coast, or open-loop insertion?", options: { bullet: true, breakLine: true } },
  { text: "Should the hand-off altitudes stay search variables, or be fixed by design?", options: { bullet: true } },
], { x: 7.55, y: 2.3, w: 4.9, h: 2.55, fontSize: 16, color: C.background2, paraSpaceAfter: 12 });
s.addNotes("Close by asking which of the extensions to pursue.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote " + OUT);
})();
