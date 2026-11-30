// One slide: where the local refinement sits in the optimization sequence (thesis Section ssec:pmp_polish).
const path = require("path");
const pptxgen = require("pptxgenjs");
const SKILL = "C:/Users/eduar/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/5c26bba5-6d34-40a4-a25a-7272480ab8ff/0498f2fd-e89f-47ac-a071-6d1426706328/skills/pptx";
const { applyTheme } = require(SKILL + "/scripts/apply_theme.js");
const OUT = path.join(__dirname, "Refinement_Framework.pptx");

const THEME = {
  name: "Segmented Guidance", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B1F2A", lt1: "FFFFFF", dk2: "4A5163", lt2: "F1F2F5",
    accent1: "B23A2E", accent2: "3F7D55", accent3: "C98A12", accent4: "6A4C93",
    accent5: "2F4B7C", accent6: "8C8C8C", hlink: "2F4B7C", folHlink: "6A4C93" },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "Local refinement of swarm solutions";
pres.author = "Eduardo De Almeida Helena";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const W = 13.333, M = 0.6;

pres.defineSlideMaster({
  title: "CONTENT", background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: W - 2 * M, h: 0.75,
        fontSize: 30, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Local refinement of swarm solutions", options: { x: M, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } } },
  ],
});

// "Δt_{c}" -> runs with a real subscript; each line becomes its own paragraph
function rich(lines, base = {}) {
  const runs = [];
  const { bullet, paraSpaceAfter, ...font } = base;   // paragraph options go on the first run only
  lines.forEach((line, i) => {
    let first = true;
    line.split(/_\{([^}]*)\}/).forEach((p, k) => {
      if (!p) return;
      const o = Object.assign({}, font, k % 2 ? { subscript: true } : {});
      if (first && bullet) Object.assign(o, { bullet, paraSpaceAfter });
      first = false;
      runs.push({ text: p, options: o });
    });
    if (i < lines.length - 1) runs[runs.length - 1].options.breakLine = true;
  });
  return runs;
}
const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, margin: 0, color: C.text1, fontSize: 14, valign: "top" }, o));


const s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Refinement: polishing the swarm's best answer", { placeholder: "title" });

// ---- the pipeline ----------------------------------------------------------
const BW = 2.62, GAP = (W - 2 * M - 4 * BW) / 3, BY = 1.75, BH = 2.6;
const bx = i => M + i * (BW + GAP);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: bx(1) - 0.14, y: BY - 0.42, w: 2 * BW + GAP + 0.28, h: BH + 0.56,
  rectRadius: 0.1, fill: { color: HEX.lt1 }, line: { color: HEX.accent4, width: 1.5, dashType: "dash" }, objectName: "refine-frame" });
T(s, "REFINEMENT", { x: bx(1), y: BY - 0.37, w: 2 * BW + GAP, h: 0.3, fontSize: 12, bold: true, color: C.accent4, charSpacing: 2, align: "center" });
T(s, "SEARCH", { x: bx(0), y: BY - 0.37, w: BW, h: 0.3, fontSize: 12, bold: true, color: C.accent5, charSpacing: 2, align: "center" });
T(s, "USE", { x: bx(3), y: BY - 0.37, w: BW, h: 0.3, fontSize: 12, bold: true, color: C.accent2, charSpacing: 2, align: "center" });

const stages = [
  { n: "1", c: HEX.accent5, nc: C.accent5, h: "Swarm",
    body: ["Searches the whole space", "Gets close to the optimum, but not onto it"] },
  { n: "2", c: HEX.accent4, nc: C.accent4, h: "Local solve",
    body: ["Starts from the swarm's best point", "Hits the target orbit exactly, using the optimality conditions"] },
  { n: "3", c: HEX.accent4, nc: C.accent4, h: "Adjust the kick",
    body: ["Nudges the kick angle step by step", "Re-solves each time and keeps the best"] },
  { n: "4", c: HEX.accent2, nc: C.accent2, h: "Reference",
    body: ["The optimal trajectory", "Every other case is measured against it"] },
];
stages.forEach((st, i) => {
  const x = bx(i);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: BY, w: BW, h: BH, rectRadius: 0.08, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, objectName: "stage-" + st.n });
  s.addShape(pres.shapes.RECTANGLE, { x, y: BY, w: BW, h: 0.62, fill: { color: st.c }, line: { color: st.c }, objectName: "head-" + st.n });
  s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: BY + 0.13, w: 0.36, h: 0.36, fill: { color: HEX.lt1 }, line: { color: HEX.lt1 }, objectName: "num-" + st.n });
  T(s, st.n, { x: x + 0.12, y: BY + 0.13, w: 0.36, h: 0.36, align: "center", valign: "middle", bold: true, fontSize: 14, color: st.nc });
  T(s, st.h, { x: x + 0.6, y: BY, w: BW - 0.7, h: 0.62, bold: true, color: C.background1, fontSize: 18, valign: "middle" });
  T(s, rich(st.body, { bullet: { indent: 12 }, paraSpaceAfter: 8 }), { x: x + 0.15, y: BY + 0.85, w: BW - 0.3, h: BH - 1.0, fontSize: 15, color: C.text1 });
});
for (let i = 0; i < 3; i++) {
  s.addShape(pres.shapes.LINE, { x: bx(i) + BW + 0.06, y: BY + 1.2, w: GAP - 0.12, h: 0, line: { color: HEX.dk1, width: 2, endArrowType: "triangle" } });
}
s.addShape(pres.shapes.LINE, { x: bx(1) + BW + 0.06, y: BY + 1.8, w: GAP - 0.12, h: 0, line: { color: HEX.accent4, width: 2, beginArrowType: "triangle" } });

// ---- two plain-language cards ---------------------------------------------
const CY = 4.85, CH = 1.85, CW = (W - 2 * M - 0.3) / 2;
const cards = [
  { h: "Why refine?", c: HEX.accent4,
    lines: ["A swarm stops near the best answer, not on it.",
            "The reference is the yardstick for every case, so it must be as good as possible."] },
  { h: "Where it is used", c: HEX.accent5,
    lines: ["The optimal references, from five swarm runs each.",
            "The gravity turn. Not the closed-loop laws, which steer themselves."] },
];
cards.forEach((cd, i) => {
  const x = M + i * (CW + 0.3);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: CY, w: CW, h: CH, rectRadius: 0.08, fill: { color: HEX.lt1 }, line: { color: cd.c, width: 1.25 }, objectName: "card-" + i });
  s.addShape(pres.shapes.RECTANGLE, { x, y: CY + 0.14, w: 0.07, h: 0.38, fill: { color: cd.c }, line: { color: cd.c }, objectName: "tick-" + i });
  T(s, cd.h, { x: x + 0.22, y: CY + 0.12, w: CW - 0.35, h: 0.42, fontSize: 18, bold: true, valign: "middle" });
  T(s, rich(cd.lines, { bullet: { indent: 14 }, paraSpaceAfter: 6 }), { x: x + 0.22, y: CY + 0.66, w: CW - 0.4, h: CH - 0.75, fontSize: 15, color: C.text2 });
});

s.addNotes([
  "The swarm is a global search: it finds the right region but does not land exactly on the optimum.",
  "The refinement starts from the swarm's best point and solves the optimality conditions directly (Levenberg-Marquardt), so the orbit is hit exactly. The kick angle is then adjusted in small steps, re-solving each time.",
  "This matters because the optimal reference is what every other case is compared with.",
].join("\n\n"));
(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();