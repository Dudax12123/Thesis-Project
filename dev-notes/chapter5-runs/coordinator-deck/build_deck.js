// Coordinator deck, 2026-12-10: Chapter 5 batch results and the issues raised.
// Numbers from Output_Plots/chapter5_report_batch1_20261210/deck/deck_data.json (make_figures.py), figures from the
// same folder (drawn through the project plot library). Large type throughout (coordinator's preference):
// body 18 pt, captions 16 pt, slide titles 36 pt.
//   NODE_PATH=<dir with pptxgenjs> PPTX_SKILL=<pptx skill dir> node build_deck.js
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const SKILL = process.env.PPTX_SKILL;
const { applyTheme } = require(path.join(SKILL, "scripts", "apply_theme.js"));

const FIG = "C:/Users/eduar/Desktop/Tese/Code/Thesis-Project/Tese/src/Output_Plots/chapter5_report_batch1_20261210/deck";
const OUT = path.join(__dirname, "Chapter5_batch_results_2026-12-10.pptx");
const D = JSON.parse(fs.readFileSync(path.join(FIG, "deck_data.json"), "utf8"));
const RUN = Object.fromEntries(D.runs.map((r) => [r.key, r]));

const THEME = {
  name: "Ascent",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1B1B", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "3A6EA5", accent2: "C2412D", accent3: "C98A12", accent4: "E36414",
    accent5: "3F7D55", accent6: "6A4C93", hlink: "3A6EA5", folHlink: "6A4C93",
  },
};
const HEX = THEME.colors;
const CHART_TEXT = "404040";
const GRID = "D9DEE5";
const MUTED = "5A6475";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Ascent Cases A-D: results of the Chapter 5 batch";
pres.author = "Eduardo De Almeida Helena";
const C = pres.SchemeColor;
const W = 13.333, M = 0.6, CW = W - 2 * M;
const BODY = 18, SMALL = 16;

// ---------------------------------------------------------------- helpers
const kg = (v) => Math.round(v).toLocaleString("en-US").replace(/,/g, "\u2009");
const kg1 = (v) => v.toFixed(1).replace(/\B(?=(\d{3})+(?!\d))/g, "\u2009");
function png(name) {
  const b = fs.readFileSync(path.join(FIG, name));
  return { path: path.join(FIG, name), w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function image(slide, name, x, y, w, alt) {
  const p = png(name);
  const h = (w * p.h) / p.w;
  slide.addImage({ path: p.path, x, y, w, h, altText: alt, objectName: name });
  return h;
}
function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, valign: "top", fontSize: BODY, color: C.text1 }, o));
}
function bullets(items, o = {}) {
  return items.map((t, i) => ({
    text: t,
    options: Object.assign({ bullet: { indent: 20 }, paraSpaceAfter: 8, breakLine: i < items.length - 1 }, o),
  }));
}
function circle(slide, label, x, y, d, fill, name, size = 20) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: name });
  text(slide, label, { x, y, w: d, h: d, align: "center", valign: "middle", bold: true, color: C.background1,
                       fontSize: size, objectName: name + " label" });
}
function card(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: C.background1 }, line: { color: "D5DBE3", width: 0.75 },
    shadow: { type: "outer", color: "8A94A6", opacity: 0.18, blur: 6, offset: 2, angle: 90 }, objectName: name,
  });
}
function panel(slide, x, y, w, h, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: C.background2 }, objectName: name,
  });
}
// Which laws a plotted case flies: a bold case line, then its First and Second Law.
function lawsHead(slide, x, w, head, laws) {
  text(slide, [
    { text: head, options: { bold: true, color: C.text2, breakLine: true } },
    { text: laws, options: { fontSize: SMALL, color: C.text1 } },
  ], { x, y: 1.25, w, h: 0.75 });
}
// Same text style on every chart in the deck.
const chartText = () => ({
  dataLabelColor: CHART_TEXT, dataLabelFontSize: 16, dataLabelFontFace: "+mn-lt",
  catAxisLabelColor: CHART_TEXT, catAxisLabelFontSize: 16, catAxisLabelFontFace: "+mn-lt",
  valAxisLabelColor: CHART_TEXT, valAxisLabelFontSize: 14, valAxisLabelFontFace: "+mn-lt",
  valAxisTitleColor: CHART_TEXT, valAxisTitleFontSize: 14, valAxisTitleFontFace: "+mn-lt",
  titleColor: CHART_TEXT, titleFontSize: 18, titleFontFace: "+mn-lt",
  valGridLine: { color: GRID, size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
});
// One-series horizontal bar chart, a colour per bar (identity also in the category label).
function barChart(slide, rows, o) {
  const shown = rows.slice().reverse(); // the first row at the top
  slide.addChart(pres.charts.BAR, [{ name: o.series, labels: shown.map((r) => r.label), values: shown.map((r) => r.value) }],
    Object.assign(chartText(), {
      x: o.x, y: o.y, w: o.w, h: o.h, barDir: "bar", objectName: o.name,
      chartColors: shown.map((r) => r.color), barGapWidthPct: 40,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "# ##0",
      valAxisMinVal: o.min, valAxisMaxVal: o.max, valAxisMajorUnit: o.unit, valAxisLabelFormatCode: "# ##0",
      showValAxisTitle: true, valAxisTitle: o.axis, showTitle: true, title: o.title,
    }));
}

// ---------------------------------------------------------------- layouts
const FOOT = "Chapter 5 batch: results and issues \u00b7 10 Dec 2026";
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.05, w: 8.6, h: 1.8, fontFace: THEME.headFontFace,
        fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.05, w: 8.6, h: 1.0, fontFace: THEME.bodyFontFace,
        fontSize: 22, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.4, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: CW, h: 0.85, fontFace: THEME.headFontFace,
        fontSize: 36, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: M, y: 7.0, w: 8, h: 0.3, fontSize: 12, color: "7A8494", margin: 0 } } },
  ],
  slideNumber: { x: 12.05, y: 7.0, w: 0.7, h: 0.3, fontSize: 12, color: "7A8494", align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: CW, h: 0.95, fontFace: THEME.headFontFace,
        fontSize: 40, bold: true, color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 12.05, y: 7.0, w: 0.7, h: 0.3, fontSize: 12, color: "AEB8C8", align: "right" },
});

// ---------------------------------------------------------------- numbers
const A_KEYS = ["A_bilinear_tangent", "A_cpr", "A_linear_tangent", "A_gravity_turn", "A_peg_new", "A_apollo", "A_exp_shooting"];
const LAW = { gravity_turn: "Gravity turn", cpr: "Pitch rate", linear_tangent: "Linear tangent",
  bilinear_tangent: "Bilinear tangent", exp_shooting: "Exponential pitch", apollo: "Apollo", peg_new: "PEG" };
const law = (k) => LAW[k.replace(/^[A-D]\d?_/, "").replace(/_s\d+$/, "")];
const seedRuns = (c) => D.runs.filter((r) => r.case === c);
const gain = (r) => r.prop - r.swarm;
const range = (xs) => [Math.min(...xs), Math.max(...xs)];
const cdGains = ["C_gravity_turn", "C_cpr", "C_linear_tangent", "C_bilinear_tangent", "C_exp_shooting", "D1_rotation"]
  .flatMap((c) => seedRuns(c).map(gain));
const [cdLo, cdHi] = range(cdGains);
const best = (c) => RUN[D.best[c]] || seedRuns(c).reduce((a, b) => (b.prop > a.prop ? b : a));
const d1 = best("D1_rotation"), d2 = best("D2_no_atmosphere"), cgt = best("C_gravity_turn");
const d2level = seedRuns("D2_no_atmosphere").filter((r) => r.h_low >= r.h_meco - 1).reduce((a, b) => (b.prop > a.prop ? b : a));

// ================================================================= slides
pres.addSection({ title: "Opening" });
// 1 -- title
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Opening" });
  // motif: Earth and the target orbit, the vehicle at insertion
  s.addShape(pres.shapes.OVAL, { x: 9.55, y: 3.55, w: 5.0, h: 5.0, fill: { color: "1F3B66" }, line: { color: "1F3B66" }, objectName: "Earth" });
  s.addShape(pres.shapes.OVAL, { x: 8.75, y: 2.75, w: 6.6, h: 6.6, fill: { type: "none" }, line: { color: C.accent4, width: 2 }, objectName: "Target orbit" });
  s.addShape(pres.shapes.OVAL, { x: 9.33, y: 3.73, w: 0.32, h: 0.32, fill: { color: C.accent4 }, line: { color: C.accent4 }, objectName: "Vehicle" });
  text(s, "Thesis meeting \u00b7 10 December 2026", { x: M, y: 1.3, w: 8.6, h: 0.45, fontSize: 20, color: C.accent4, bold: true });
  s.addText("Ascent Cases A\u2013D: results of the Chapter 5 batch", { placeholder: "title" });
  s.addText("Hybrid swarm + SQP search \u00b7 21 flights \u00b7 issues to discuss", { placeholder: "body" });
  text(s, "Eduardo De Almeida Helena", { x: M, y: 5.7, w: 8.6, h: 0.45, fontSize: 20, color: C.background1 });
  s.addNotes("Goal of the meeting: show the results of the full Chapter 5 batch and agree on four open points (last slide).");
}

pres.addSection({ title: "Method" });
// 2 -- the hybrid search
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
  s.addText("The search: a particle swarm, then SQP", { placeholder: "title" });
  const steps = [
    ["Particle swarm", "Global search: explores the whole search box, needs no gradients"],
    ["Hand-over", "The swarm's best point is the starting point of SQP"],
    ["SQP", "Local search: refines that point with gradients and meets the orbit conditions exactly"],
  ];
  const cw = 3.75, gap = (CW - 3 * cw) / 2, y = 1.4, h = 2.75;
  steps.forEach(([head, why], i) => {
    const x = M + i * (cw + gap);
    card(s, x, y, cw, h, `Step ${i + 1} card`);
    circle(s, String(i + 1), x + 0.3, y + 0.3, 0.65, C.accent1, `Step ${i + 1} number`, 24);
    text(s, head, { x: x + 1.15, y: y + 0.3, w: cw - 1.35, h: 0.65, fontSize: 24, bold: true, color: C.text2, valign: "middle" });
    text(s, why, { x: x + 0.35, y: y + 1.2, w: cw - 0.7, h: h - 1.4, fontSize: 20 });
    if (i < 2) s.addShape(pres.shapes.CHEVRON, { x: x + cw + gap / 2 - 0.12, y: y + h / 2 - 0.2, w: 0.24, h: 0.4,
      fill: { color: "9AA6B8" }, line: { color: "9AA6B8" }, objectName: `Arrow ${i + 1}` });
  });
  const py = 4.4, ph = 1.3;
  panel(s, M, py, CW, ph, "Theory panel");
  circle(s, "M", M + 0.45, py + (ph - 0.75) / 2, 0.75, C.accent4, "Theory badge", 26);
  text(s, "Hybrid approach based on Prof. Andr\u00e9 C. Marta's optimization theory",
    { x: M + 1.5, y: py, w: CW - 1.9, h: ph, fontSize: 26, bold: true, color: C.text2, valign: "middle" });
  text(s, [
    { text: "Why hybrid: ", options: { bold: true, color: C.text2 } },
    { text: "the swarm finds the right region but not the exact optimum; " +
            "SQP converges exactly, but only from a good starting point." },
  ], { x: M, y: 5.95, w: CW, h: 0.85, fontSize: 22, objectName: "Why hybrid" });
  s.addNotes("Why hybrid: the swarm handles the orbit conditions only through a penalty, so it stops near the optimum; " +
    "in this batch SQP added up to 1.6 t on top of the swarm's best point. SQP alone would need a good first guess. " +
    "Sources, if asked: A. C. Marta, Aircraft Optimal Design (IST course notes), Sec. 5.4.3 hybrid meta-heuristics " +
    "(a high-level relay hybrid in Talbi's taxonomy), the PSO penalty-weight dilemma, Sec. 3.4.6 SQP; " +
    "Morgado, Marta & Gil (2022), same PSO settings (w 0.7298, c1 = c2 = 2.05). " +
    "Budgets: A, B 250 x 1 000; C, D 750 x 1 500. SLSQP uses central finite differences through the simulator. " +
    "B's gravity turn, Apollo and PEG are 1-2 variable problems searched by grid + Brent instead.");
}

// 3 -- the cases
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Method" });
  s.addText("21 flights in four Ascent Cases", { placeholder: "title" });
  const todo = "Left to do: run more seeds";
  const cases = [
    ["A", C.accent1, "Gravity-turn First Law, guided Second Law, coast", ["7 Second Laws", "1 seed each"], todo],
    ["B", C.accent6, "Same as A, no coast", ["7 laws: 4 by swarm, 3 by grid + Brent", "1 seed each"], todo],
    ["C", C.accent5, "Open-loop First Law, optimal Second Law, coast", ["5 First Laws", "Optimal control", "5 seeds each"], null],
    ["D", C.accent4, "Model study on C gravity turn", ["D1: rotating Earth, 28.5\u00b0", "D2: no atmosphere, no fairing", "5 seeds each"], null],
  ];
  const cw = 2.85, gap = (CW - 4 * cw) / 3, y = 1.35, h = 4.0;
  cases.forEach(([L, col, head, body, red], i) => {
    const x = M + i * (cw + gap);
    card(s, x, y, cw, h, `Case ${L} card`);
    circle(s, L, x + 0.25, y + 0.22, 0.65, col, `Case ${L} badge`, 26);
    text(s, head, { x: x + 0.25, y: y + 1.0, w: cw - 0.45, h: 1.0, fontSize: 20, bold: true, color: C.text2 });
    const by = head.length > 40 ? 2.2 : 2.1;  // three-line headings (A, C) need the extra room
    text(s, bullets(body), { x: x + 0.25, y: y + by, w: cw - 0.4, h: red ? 3.25 - by : 3.9 - by, fontSize: BODY });
    if (red) text(s, red, { x: x + 0.25, y: y + h - 0.75, w: cw - 0.45, h: 0.6, fontSize: BODY, bold: true, color: C.accent2,
      objectName: `Case ${L} to do` });
  });
  const py = 5.55, ph = 1.3;
  panel(s, M, py, 7.6, ph, "Common ascent panel");
  text(s, [
    { text: "Common to every flight", options: { bold: true, fontSize: BODY, color: C.text2, breakLine: true } },
    { text: "Falcon 9-like vehicle \u00b7 7.5 s vertical rise, then a kick \u00b7 280 km circular target \u00b7 figure of merit: propellant left",
      options: { fontSize: SMALL } },
  ], { x: M + 0.3, y: py + 0.15, w: 7.0, h: ph - 0.25 });
  const stats = [["49", "searches"], ["27.4 h", "on 32 threads"], ["0", "failed runs"]];
  const sx = M + 7.8, sw = (CW - 7.8) / 3;
  stats.forEach(([big, small], i) => {
    text(s, big, { x: sx + i * sw, y: py + 0.05, w: sw, h: 0.75, fontSize: 34, bold: true, color: C.accent1, align: "center", fontFace: THEME.headFontFace });
    text(s, small, { x: sx + i * sw, y: py + 0.82, w: sw, h: 0.4, fontSize: SMALL, color: MUTED, align: "center" });
  });
  s.addNotes("A and B differ only in the coast; A and C differ in which of the two laws is the guided one; D changes one model setting of C gravity turn. " +
    "Searches: 14 for A and B (seed 42), 35 for C and D (seeds 1, 2, 3, 4, 42). Common: drag polar, nozzle back-pressure, fairing off at 65 km. " +
    "Batch: 8 Dec 20:49 to 10 Dec 00:12, all jobs at once.");
}

pres.addSection({ title: "Results" });
// 4 -- Case A
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Case A: the long-coast laws lead", { placeholder: "title" });
  const rows = A_KEYS.map((k) => ({ label: law(k) + (k === "A_apollo" ? " (13.6 m low)" : ""), value: RUN[k].prop,
    color: k === "A_apollo" ? HEX.accent3 : HEX.accent1 }));
  barChart(s, rows, { x: M - 0.1, y: 1.3, w: 6.2, h: 5.55, min: 14000, max: 22000, unit: 2000, series: "Propellant left",
    title: "Propellant left at insertion [kg]", axis: "kg (axis from 14 000)", name: "Case A chart" });
  const fx = 6.95, fw = W - M - fx;
  const fh = image(s, "deck_A_trajectory.png", fx, 1.35, fw, "Case A altitude against downrange for the seven laws");
  const long = A_KEYS.filter((k) => RUN[k].coast_s > 1000), short = A_KEYS.filter((k) => RUN[k].coast_s < 100);
  const dlo = Math.min(...long.map((k) => RUN[k].prop)) - Math.max(...short.map((k) => RUN[k].prop));
  const dhi = Math.max(...long.map((k) => RUN[k].prop)) - Math.min(...short.map((k) => RUN[k].prop));
  const ty = 1.35 + fh + 0.25;
  text(s, bullets([
    `A long coast (2 240\u20133 000 s) keeps ${(dlo / 1000).toFixed(1)}\u2013${(dhi / 1000).toFixed(1)} t more than a coast under 60 s`,
    "Gravity turn's coast ends on its 3 000 s upper bound",
  ]), { x: fx, y: ty, w: fw, h: 6.85 - ty });
  s.addNotes(A_KEYS.map((k) => `${law(k)}: ${kg1(RUN[k].prop)} kg, coast ${RUN[k].coast_s} s`).join("; ") +
    ". Short coasts: exponential, Apollo, PEG. Apollo inserts 13.6 m low against its 10 m tolerance (flag T100); fixing it costs 0.1 kg.");
}

// 5 -- Case B
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Case B: 5 of 7 laws reach the target orbit", { placeholder: "title" });
  const B = ["B_gravity_turn", "B_bilinear_tangent", "B_linear_tangent", "B_peg_new", "B_cpr", "B_exp_shooting", "B_apollo"];
  const tag = { B_gravity_turn: " (not an orbit)", B_cpr: " (229 \u00d7 331 km)" };
  barChart(s, B.map((k) => ({ label: law(k) + (tag[k] || ""), value: RUN[k].prop, color: tag[k] ? HEX.accent2 : HEX.accent1 })),
    { x: M - 0.1, y: 1.3, w: 7.0, h: 5.55, min: 14000, max: 22000, unit: 2000, series: "Propellant left",
      title: "Propellant left at insertion [kg]", axis: "kg (axis from 14 000)", name: "Case B chart" });
  const bestA = Math.max(...A_KEYS.map((k) => RUN[k].prop));
  const okB = B.filter((k) => !tag[k]).map((k) => RUN[k].prop);
  const bestB = Math.max(...okB);
  const trio = ["B_linear_tangent", "B_bilinear_tangent", "B_peg_new"].map((k) => RUN[k].prop);
  const x = 7.6, w = W - M - x;
  const stat = (y, big, small, col) => {
    text(s, big, { x, y, w, h: 0.8, fontSize: 40, bold: true, color: col, fontFace: THEME.headFontFace });
    text(s, small, { x, y: y + 0.82, w, h: 0.7, fontSize: BODY });
  };
  stat(1.4, `\u2212${((bestA - bestB) / 1000).toFixed(1)} t`, `without the coast: best B against best A`, C.accent1);
  stat(3.0, `${(Math.max(...trio) - Math.min(...trio)).toFixed(1)} kg`, "between linear tangent, bilinear tangent and PEG", C.accent1);
  stat(4.6, "2 misses", "gravity turn and pitch rate: Issue 1", C.accent2);
  text(s, "Exponential pitch ends on its b \u2264 0.05 bound", { x, y: 6.3, w, h: 0.45, fontSize: SMALL, color: MUTED });
  s.addNotes(`Best B ${kg1(bestB)} kg (bilinear tangent) against best A ${kg1(bestA)} kg (bilinear tangent). ` +
    "B's gravity turn, Apollo and PEG are searched by grid + Brent, with no SQP step. Exponential pitch is reported on its bound (decided 7 Dec).");
}

// 6 -- Cases C and D
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Cases C and D: optimal-control second stage", { placeholder: "title" });
  const Ck = ["C_bilinear_tangent", "C_exp_shooting", "C_linear_tangent", "C_gravity_turn", "C_cpr"];
  barChart(s, Ck.map((c) => { const r = best(c); const onb = r.on_bound.includes("\u03b3p at lower");
    return { label: law(c) + (onb ? " *" : ""), value: r.prop, color: onb ? HEX.accent3 : HEX.accent1 }; }),
    { x: M - 0.1, y: 1.3, w: 6.7, h: 4.25, min: 14000, max: 22000, unit: 2000, series: "Propellant left",
      title: "Case C, best of 5 seeds [kg]", axis: "kg (axis from 14 000)", name: "Case C chart" });
  text(s, "* kick on its lower bound (Issue 2)", { x: M, y: 5.6, w: 6.5, h: 0.35, fontSize: SMALL, color: MUTED });
  const spreadMax = Math.max(...["C_gravity_turn", "C_cpr", "C_linear_tangent", "C_bilinear_tangent", "C_exp_shooting", "D1_rotation"]
    .map((c) => D.seed_stats[c].spread));
  text(s, bullets([
    `Seeds agree: spread \u2264 ${spreadMax.toFixed(0)} kg in C and D1`,
    `C gravity turn = A bilinear tangent (${Math.abs(cgt.prop - RUN.A_bilinear_tangent.prop).toFixed(1)} kg apart)`,
  ]), { x: M, y: 6.0, w: 6.5, h: 0.9 });
  const x = 7.45, w = W - M - x;
  const rowsD = [
    ["C", C.accent5, "C gravity turn (reference)", `${kg(cgt.prop)} kg`, "no rotation, with atmosphere"],
    ["D1", C.accent4, "Rotating Earth, 28.5\u00b0", `${kg(d1.prop)} kg`, `+${kg(d1.prop - cgt.prop)} kg; all 5 seeds agree`],
    ["D2", C.accent4, "No atmosphere", `${kg(d2.prop)} kg`, `skims the ground (Issue 3)`],
  ];
  rowsD.forEach(([L, col, head, big, small], i) => {
    const y = 1.35 + i * 1.85;
    card(s, x, y, w, 1.65, `${L} card`);
    circle(s, L, x + 0.25, y + 0.47, 0.72, col, `${L} badge`, L.length > 1 ? 20 : 24);
    text(s, head, { x: x + 1.2, y: y + 0.12, w: w - 1.4, h: 0.38, fontSize: BODY, color: MUTED });
    text(s, big, { x: x + 1.2, y: y + 0.5, w: w - 1.4, h: 0.6, fontSize: 30, bold: true, color: C.text2, fontFace: THEME.headFontFace });
    text(s, small, { x: x + 1.2, y: y + 1.12, w: w - 1.4, h: 0.4, fontSize: SMALL, color: C.text1 });
  });
  s.addNotes(Ck.map((c) => `${law(c)}: ${kg1(best(c).prop)} kg (seed ${best(c).seed}, spread ${D.seed_stats[c].spread} kg)`).join("; ") +
    `. C gravity turn ${kg1(cgt.prop)} kg against A bilinear tangent ${kg1(RUN.A_bilinear_tangent.prop)} kg: the bilinear tangent law matches the optimal-control second stage. ` +
    `D1 ${kg1(d1.prop)} kg (kick inside its range at ${d1.gamma_p_deg} deg). D2 seeds split into two families: ${kg1(d2.prop)} kg and ${kg1(d2level.prop)} kg for the best that stays high.`);
}

// 6b -- dynamic pressure, drag and lift (suite plots, Plots/new_metrics)
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Loads: three C laws fly at 2.5× the dynamic pressure", { placeholder: "title" });
  const w = 5.95, x2 = W - M - w;
  lawsHead(s, M, w, "Case A (typical of A, B, D1)", "First Law: gravity turn · Second Law: PEG · coast");
  lawsHead(s, x2, w, "Case C (best seed)", "First Law: linear tangent · Second Law: optimal control · coast");
  image(s, "deck_aero_A_peg_new.png", M, 2.05, w, "Drag and lift over time, Case A PEG: drag peaks at 96 kN, lift under 1 kN");
  image(s, "deck_aero_C_linear_tangent.png", x2, 2.05, w, "Drag and lift over time, Case C linear tangent: drag peaks at 527 kN, lift at 750 kN");
  text(s, bullets([
    "Max q: 40–57 kPa in every A, B and D1 flight, C gravity turn and C pitch rate",
    "C linear tangent, bilinear tangent, exponential: 118–142 kPa, drag 331–527 kN, lift 430–750 kN",
    "Same root as Issue 2: the pitch-down at the kick flattens the climb; then α = +10 to +14° at max q",
    "q·α up to 2 270 kPa·deg, 7.5–13.5× the ~168 kPa·deg guideline; every other flight is within it",
  ]), { x: M, y: 5.3, w: CW, h: 1.65 });
  s.addNotes("Plots: the aerodynamic-forces plot of the twenty-plot suite (Plots/new_metrics), from each archive, cut where q falls to 1 % of its peak. " +
    "Max q [kPa] / max drag [kN] / max |lift| [kN] / drag loss [m/s]: " +
    "A 43.4-54.7 / 91-115 / 0-12 / 18-40; B 39.5-44.8 / 83-94 / under 1 / 14-19; " +
    "C gravity turn 54.7 / 115 / 10 / 39; C pitch rate 48.2 / 104 / 55 / 26; " +
    "C linear tangent 142.4 / 527 / 750 / 125; C bilinear tangent 118.0 / 331 / 430 / 98; C exponential 118.5 / 334 / 435 / 98; " +
    "D1 57.0 / 120 / 11 / 43. D2 has no atmosphere. Max q falls at 60-79 s, 12-16 km. " +
    "Mechanism (flag T103): at the kick (7.5 s) the three laws command alpha = -20 to -34 deg, which flattens the climb; at max q they fly at gamma 21-22 deg, " +
    "11.5-14.1 km and 950-1010 m/s (C gravity turn: 35 deg, 15.7 km, 752 m/s) with alpha = +10 to +14 deg, so lift is positive and exceeds drag. " +
    "They still keep the most propellant in Case C. The search has no max-q or q-alpha limit. " +
    "q-alpha (max over q > 5 kPa) against the ~168 kPa-deg (3 500 psf-deg) guideline of Edberg and Costa, section 9.1.6: " +
    "C linear tangent 2 268 kPa-deg at 62 s (q 128 kPa, alpha 17.7 deg, lift 0.22 g), C exponential 1 315, C bilinear tangent 1 259 (alpha about 12 deg, 0.12-0.13 g); " +
    "C pitch rate 166, just under; every other flight under 60. A lower estimate: the model's lift slope 1.8 /rad is below the ~2.9 /rad Edberg gives supersonic. " +
    "Drag check (flag T104): C_D = 0.2 constant is Edberg's guideline value; his Titan II C_D(M) on the same paths raises the drag loss 1.1-1.6x, to 23-48 m/s. " +
    "All plots and the full table are in the HTML report, section 'q, drag, lift'.");
}

// 6c -- rotating Earth: pseudo-forces and lateral loads (suite plots)
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("Rotating Earth (D1): pseudo-forces and lateral forces", { placeholder: "title" });
  const w = 5.95, x2 = W - M - w;
  lawsHead(s, M, CW, "Case D1 (best seed): C gravity turn with Earth rotation",
           "First Law: gravity turn · Second Law: optimal control · coast");
  image(s, "deck_pseudo_D1.png", M, 2.05, w, "Coriolis and centrifugal acceleration over time, D1 best seed");
  image(s, "deck_crossforce_D1.png", x2, 2.05, w, "Lateral forces over time, D1 best seed");
  text(s, bullets([
    "Coriolis up to 0.85 m/s², centrifugal 0.03 m/s²: flown, in the plane of flight",
    "Lateral Forces up to 23 kN (0.53 m/s²): the out-of-plane part the planar model leaves out",
    "Diagnostic only: they do not change the trajectory. All 5 seeds identical",
  ]), { x: M, y: 5.4, w: CW, h: 1.5 });
  s.addNotes("Plots: the pseudo-force and cross-heading counter-force plots of the twenty-plot suite (Plots/new_metrics), D1 best seed (s42), drawn to insertion; the counter force is shown as 'Lateral Forces'. " +
    "The flown pseudo-forces are those of the launch-site model (in-plane, due-east terms). The cross-heading channels are a diagnostic of the flight on its launch azimuth " +
    "(51.6 deg target inclination, 28.5 deg latitude): the out-of-plane pseudo-force acceleration the planar model has no degree of freedom for, and the side force m|a| that would cancel it. " +
    "Peak 23.1 kN near MECO; about 15 kN through the coast. The cross-heading acceleration plot is in the HTML report.");
}

// 7 -- what the SQP step adds
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
  s.addText("SQP adds up to 1.6 t to the swarm's point", { placeholder: "title" });
  const keys = ["A_gravity_turn", "A_cpr", "A_linear_tangent", "A_bilinear_tangent", "A_exp_shooting"]
    .concat(["C_gravity_turn", "C_cpr", "C_linear_tangent", "C_bilinear_tangent", "C_exp_shooting"].map((c) => best(c).key));
  const lab = (k) => (k.startsWith("A_") ? "A " : "C ") + law(k).replace("Exponential pitch", "Exponential");
  s.addChart(pres.charts.BAR, [{ name: "SQP gain", labels: keys.map(lab), values: keys.map((k) => gain(RUN[k])) }],
    Object.assign(chartText(), {
      x: M - 0.1, y: 1.3, w: 6.3, h: 5.6, barDir: "col", objectName: "SQP gain chart", chartColors: [HEX.accent1], barGapWidthPct: 50,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "# ##0", dataLabelFontSize: 14,
      catAxisLabelFontSize: 14, catAxisLabelRotate: -45,
      valAxisMinVal: 0, valAxisMaxVal: 1800, valAxisHidden: true, valGridLine: { style: "none" },
      showTitle: true, title: "Gain of SQP over the swarm's best point [kg]",
    }));
  const x = 6.85, w = W - M - x;
  const fh = image(s, "deck_cost.png", x, 1.4, w,
    "Swarm cost against generation for A linear tangent and the best C gravity-turn seed, with the SQP result of each");
  text(s, "Left to do: hand off to SQP as soon as the swarm stalls, with a stall criterion tailored to each Case",
    { x, y: 1.4 + fh + 0.3, w, h: 0.95, fontSize: BODY, bold: true, color: C.accent2, objectName: "Stall hand-off to do" });
  const bGains = ["B_cpr", "B_linear_tangent", "B_bilinear_tangent", "B_exp_shooting"].map((k) => gain(RUN[k]));
  s.addNotes("Right figure: the swarm's cost J (burn fraction plus the weighted orbit-miss penalties) of its best point, per generation. " +
    "A change of 0.01 in J is 927 kg of propellant. The dot is the last gain of 1 kg or more; after it the swarm runs on with almost no gain " +
    "(A: 600 generations). The arrow and star are SQP, started from the swarm's last point. " +
    `Other SQP gains: +${kg(cdLo)} to +${kg(cdHi)} kg on every C and D1 seed (30 searches); ` +
    `+0 to +${kg(Math.max(...bGains))} kg on the four Case B swarms (fewer variables); 0 kg for Apollo and PEG in Case A. ` +
    "Why the gain is so large: the swarm settles where it first meets the weighted terminal penalties; SQP then moves along the constraint surface " +
    "with the terminal conditions as equalities. Apollo in A: the SQP solve failed (stalled 16 m low); PEG in A: stopped after one iteration with no gain. " +
    "Left to do (flag T102): a stall hand-off to SQP. From this batch: in A and B the last gain of 1 kg or more came by generation 393 of 1000, " +
    "so a window of about 200 generations would have cut none early; in C and D 1 kg gains continue until generation 637-1384 of 1500, " +
    "up to 653 generations apart, so the criterion must be set per Case.");
}

pres.addSection({ title: "Issues" });
// 8 -- Issue 1
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Issues" });
  s.addText("Issue 1: two Case B laws miss the orbit", { placeholder: "title" });
  const gt = RUN.B_gravity_turn, cp = RUN.B_cpr;
  const cards = [
    ["Gravity turn (T95)", `${kg(gt.prop)} kg \u00b7 \u03b3 = +3.05\u00b0 \u00b7 periapsis \u221274 km`,
      "Only the kick and the burn length to meet three conditions"],
    ["Pitch rate (T91)", `${kg(cp.prop)} kg \u00b7 229 \u00d7 331 km \u00b7 \u03b3 = +0.44\u00b0`,
      "Never pitches below the horizon, so it ends still climbing"],
  ];
  const cw = (CW - 0.4) / 2;
  cards.forEach(([head, fact, why], i) => {
    const x = M + i * (cw + 0.4), y = 1.35, h = 2.35;
    card(s, x, y, cw, h, `Miss ${i + 1} card`);
    circle(s, "!", x + 0.3, y + 0.25, 0.6, C.accent2, `Miss ${i + 1} mark`, 24);
    text(s, head, { x: x + 1.1, y: y + 0.25, w: cw - 1.3, h: 0.6, fontSize: 24, bold: true, color: C.text2, valign: "middle" });
    text(s, fact, { x: x + 0.35, y: y + 1.0, w: cw - 0.6, h: 0.45, fontSize: BODY, bold: true });
    text(s, why, { x: x + 0.35, y: y + 1.5, w: cw - 0.6, h: 0.75, fontSize: BODY });
  });
  text(s, "A circularization burn would close both", { x: M, y: 3.9, w: CW, h: 0.45, fontSize: 20, bold: true, color: C.text2 });
  const hdr = { bold: true, color: C.background1, fill: { color: C.text2 }, fontSize: BODY };
  const cell = (t, o = {}) => ({ text: t, options: Object.assign({ fontSize: BODY, color: C.text1 }, o) });
  s.addTable([
    [{ text: "Fix", options: hdr }, { text: "Burn", options: hdr }, { text: "Propellant left", options: hdr }],
    [cell("Gravity turn: one burn at cutoff"), cell("411.9 m/s \u00b7 2 631 kg"), cell("16 609 kg")],
    [cell("Gravity turn: coast to apoapsis, two burns"), cell("105.0 + 99.6 m/s \u00b7 1 347 kg"), cell("17 893 kg")],
    [cell("Pitch rate: trim to the 280 km circle"), cell("192.5 kg"), cell("18 085 kg")],
  ], { x: M, y: 4.45, w: CW, colW: [5.6, 3.9, CW - 9.5], rowH: 0.47, border: { type: "solid", color: "D5DBE3", pt: 0.75 },
       fill: { color: C.background1 }, valign: "middle", margin: [0.04, 0.12, 0.04, 0.12], objectName: "Fix table" });
  text(s, "Decided: reported as findings. Open: add the burn?", { x: M, y: 6.42, w: CW, h: 0.45, fontSize: BODY, italic: true, color: C.accent2 });
  s.addNotes("Gravity turn: with alpha = 0 in Stage 2 it has two variables (kick, burn length) for three conditions (altitude, speed, gamma). " +
    "Pitch rate: the law never commands thrust below the horizon; without a coast the climb can only be removed by thrust below the horizon, so it ends at +0.44 deg with the rate on its 1 deg/s bound. " +
    "The two-burn gravity-turn fix coasts to the 634 km apoapsis, which adds a coast: exactly what separates Case A from Case B.");
}

// 9 -- Issue 2
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Issues" });
  s.addText("Issue 2: Case C kick on its lower bound", { placeholder: "title" });
  const onb = D.runs.filter((r) => r.case.startsWith("C_") && r.on_bound.includes("\u03b3p at lower")).length;
  const fw = 10.2;
  const fh = image(s, "deck_C_kick.png", (W - fw) / 2, 1.25, fw, "Case C first stage: flight-path angle and angle of attack around the kick");
  const y = 1.25 + fh + 0.2;
  text(s, bullets([
    `${onb} of 25 C runs end on \u03b3p = 85.94\u00b0; not gravity turn (88.21\u00b0), and no A or B run`,
    "Why: these laws command their own pitch right after the kick, up to 28\u00b0 below the velocity (panel b). A lower \u03b3p makes more of that turn inside the kick, which is free",
    "Decided: reported as a finding. Later: a guided first stage with no kick",
  ]), { x: M, y, w: CW, h: 6.9 - y });
  s.addNotes("Tangent and exponential laws command 52-67 deg of pitch from the kick on, 16-28 deg below the velocity. " +
    "Pitch rate starts its pitch at the kick angle and gains an earlier pitch-over the same way. " +
    "The free rotation is worth about v_k * delta-gamma: 39 m/s x 0.59 rad = 23 m/s if the linear tangent's kick followed its 51.8 deg pitch. " +
    "The top three C laws are within 155 kg of each other, all on the bound.");
}

// 10 -- Issue 3
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Issues" });
  s.addText("Issue 3: in vacuum the ascent skims the ground", { placeholder: "title" });
  const fw = 6.5;
  image(s, "deck_D2_trajectory.png", M - 0.1, 1.35, fw, "D2 altitude against downrange for the five seeds");
  const x = M + fw + 0.25, w = W - M - x;
  const lows = seedRuns("D2_no_atmosphere").filter((r) => r.h_low < r.h_meco - 1).map((r) => r.h_low).sort((a, b) => a - b);
  const worst = Math.min(...seedRuns("D2_no_atmosphere").map((r) => r.prop));
  text(s, bullets([
    `Best seeds (${kg(d2.prop)} kg) coast ${lows[0].toFixed(1)}\u2013${lows[lows.length - 1].toFixed(1)} km above the ground, then climb to 280 km`,
    "Expected: without drag nothing trades against flying low",
    `The other seeds climb steeply: up to ${((d2.prop - worst) / 1000).toFixed(1)} t worse`,
    "Planned, not run: re-fly with a wider kick range, no minimum altitude (5 searches, ~10\u201313 h)",
  ]), { x, y: 1.45, w, h: 5.4 });
  s.addNotes("Seeds 2 and 42 press on two bounds (kick 1.50 rad, coast 3 000 s). The planned re-fly widens the kick range toward a horizontal take-off, " +
    "sets the top kick bound to 1.50 rad and the coast bound to 4 000 s. The only guard is the crash event at 0 m (decided: no minimum altitude). " +
    "SLSQP did not converge on any D2 seed (it kept the best point it visited).");
}

pres.addSection({ title: "Discussion" });
// 11 -- decisions
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Discussion" });
  s.addText("For discussion today", { placeholder: "title" });
  const q = [
    ["Case B misses (Issue 1)", "Report as findings only, or add a circularization burn?"],
    ["Case C kick bound (Issue 2)", "Report as a finding now; remove the kick later?"],
    ["D2 in vacuum (Issue 3)", "Go ahead with the wider-kick re-fly (~10\u201313 h)?"],
    ["A Apollo, 13.6 m low", "Tolerance 10 m, fix costs 0.1 kg: report as flown, or trimmed?"],
  ];
  q.forEach(([head, body], i) => {
    const y = 1.55 + i * 1.22;
    circle(s, String(i + 1), M, y + 0.1, 0.72, C.accent4, `Question ${i + 1} number`, 24);
    text(s, head, { x: M + 1.0, y, w: CW - 1.0, h: 0.45, fontSize: 24, bold: true, color: C.background1 });
    text(s, body, { x: M + 1.0, y: y + 0.5, w: CW - 1.0, h: 0.45, fontSize: 22, color: C.background2 });
  });
  text(s, "Next: Chapter 6 rewritten from this batch", { x: M, y: 6.45, w: CW, h: 0.45, fontSize: 20, italic: true, color: C.accent4 });
  s.addNotes("All four are recorded as flags T91/T95, T101, T99 and T100 in dev-notes/thesis-flags.md.");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
