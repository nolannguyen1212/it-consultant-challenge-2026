// Builds the Round 1 deck.
// Usage, from this folder:
//   npm install pptxgenjs
//   NODE_PATH=$PWD/node_modules node build.js "../submission/IT Consultant Challenge - Round 1 - Old Men.pptx"
// ONLY=n builds slide n alone (used for previews).
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/Users/nova/.claude/skills/synced/e416634c-0274-43e1-8472-866de7cdcdc7_88289a5d-b1fe-4936-a874-1bec7c5bb208/pptx/scripts/apply_theme.js");

const OUT = process.argv[2] || "deck.pptx";
// ONLY=n builds just slide n (used for per-slide Quick Look previews).
const ONLY = process.env.ONLY ? Number(process.env.ONLY) : null;
const want = (n) => ONLY === null || ONLY === n;

// Navy + burnt orange kept from v2 (team identity); white field instead of beige.
const HEX = {
  navy: "14213D", orange: "B8520F", lightOrange: "F0A35E",
  ink: "1F2533", grey: "5B6475", rule: "D5D8DE", tint: "F2F3F5", white: "FFFFFF",
  slate: "8A94A6", navyLift: "2A3A63", onDark: "C9D1E3",
};
const THEME = {
  name: "Old Men Delivery",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: HEX.ink, lt1: HEX.white, dk2: HEX.navy, lt2: HEX.tint,
    accent1: HEX.navy, accent2: HEX.orange, accent3: HEX.lightOrange,
    accent4: HEX.grey, accent5: HEX.rule, accent6: HEX.slate,
    hlink: HEX.navy, folHlink: HEX.grey,
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Keeping the delivery promise across three markets";
pres.author = "Team Old Men";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const W = 13.333, M = 0.6, CW = W - 2 * M;

// ---------- Layouts ----------
pres.defineSlideMaster({
  title: "Cover",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 1.2, w: CW, h: 0.35, fontSize: 13, bold: true, color: C.accent3, charSpacing: 2, margin: 0, valign: "top" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 1.65, w: 10.5, h: 1.9, fontSize: 44, bold: true, color: C.background1, fontFace: "Cambria", margin: 0, valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 3.6, w: 9.5, h: 0.8, fontSize: 20, color: HEX.onDark, margin: 0, valign: "top", align: "left" }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "Content",
  background: { color: C.background1 },
  margin: [0.5, M, 0.6, M],
  objects: [
    { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.4, w: CW, h: 0.3, fontSize: 11, bold: true, color: C.accent2, charSpacing: 2, margin: 0, valign: "top", align: "left" }, text: "" } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.72, w: CW, h: 0.75, fontSize: 30, bold: true, color: C.text2, fontFace: "Cambria", margin: 0, valign: "top", align: "left" }, text: "" } },
  ],
  slideNumber: { x: W - M - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4, align: "right", margin: 0 },
});

// ---------- helpers ----------
const T = (slide, text, opts) => slide.addText(text, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: C.text1, valign: "top", align: "left" }, opts));
// Rules and bars are thin filled rectangles, not line shapes: macOS Quick Look misplaces zero-height lines.
const box = (slide, x, y, w, h, color, name) => slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color }, line: { type: "none" }, objectName: name });
const rule = (slide, x, y, w, color, weight) => box(slide, x, y, w, weight || 0.014, color || HEX.rule, "Rule");
const arrow = (slide, x, y, w, color) => {
  box(slide, x, y - 0.01, w - 0.14, 0.02, color, "Arrow shaft");
  slide.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + w - 0.16, y: y - 0.07, w: 0.14, h: 0.14, rotate: 90, fill: { color }, line: { type: "none" }, objectName: "Arrow head" });
};
const sections = new Set();
const content = (section, kicker, title) => {
  if (!sections.has(section)) { pres.addSection({ title: section }); sections.add(section); }
  const s = pres.addSlide({ masterName: "Content", sectionTitle: section });
  s.addText(kicker, { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  return s;
};
const NOTES = {"1": "We are Team Old Men. Our answer in one sentence: Company A should first fix the delivery promise, with a control layer on top of the systems each country already has. The next nine slides show why, how, and what it is worth.", "2": "Here is our whole answer on one page, following the six questions in the brief. We prioritise delivery and fulfilment. It hurts construction customers, store staff and management. It matters because it is where all four challenges meet and the only one the customer feels. Our solution is a control layer on top of existing systems. The MVP is a read-only pilot in twenty Swedish stores. And AI is used only where fixed rules fall short. The rest of the deck backs up each line.", "3": "The brief lists four challenges. We looked at how they connect. Each country built its own systems, so order, stock, supplier and transport data sit apart. No one sees the whole order, so staff chase status by phone and in several systems, and each store handles late orders its own way. The chain ends in a broken delivery promise. We estimate about one delivery in ten goes wrong today, which is typical for bulky orders that come from a store, a warehouse and a supplier at once. Three groups pay: construction crews stop work when a part is missing, staff search several systems for every status call, and management cannot compare performance across countries.", "4": "We scored each challenge from one to three on four criteria: business impact, effect on customers, results within about three months, and help to the other challenges. Fragmented systems is the root cause, but replacing systems takes years. Manual processes is a big cost, but the brief does not say which processes, so an MVP would rest on a guess. Fulfilment scores twelve out of twelve: it works on top of existing systems and touches all four challenges. And one solution still serves each market's own priority, which is what the brief asks for.", "5": "The solution is a control layer. Each country keeps its systems. A country adapter reads them and translates the data into one shared format. The shared core is the same everywhere: it joins one timeline per order, checks each part against the promised date, and acts by giving the store a task and the customer an early warning. One strategic solution, but not one identical implementation: only the adapter and local settings differ. We rejected bigger options because they take years or only report problems after the fact.", "6": "Here is one order, promised for Wednesday. It is Monday. The cement is picked, the steel bars are not, and the supplier has confirmed the concrete mixer for Thursday. Each line sits in a different system, so today nobody sees the conflict until the truck arrives without the mixer. With the layer, the coordinator gets a task on Monday, a simple rule suggests splitting the delivery, and the customer re-plans the crew. Two days to act instead of none.", "7": "We use AI only where fixed rules fall short. In the pilot, if we are on track, AI reads supplier emails and PDFs that staff type by hand today. In phase two, an assistant speeds up mapping each new country's data, the slowest part of every rollout. In phase three come delay prediction, smarter fix suggestions and multilingual replies. The principle: rules decide, AI assists. Every alert has a clear reason, a person checks anything AI is unsure about, and AI never invents a delivery date.", "8": "The MVP proves one thing: problem orders are caught early. Sweden, twenty pilot stores, read-only, so no existing system is touched. Four stories are must-haves, two are stretch. Estimates are our own, in two-week sprints. We move to Denmark and Norway only if at least sixty percent of problem deliveries are flagged a day ahead, which is the share we expect to start before dispatch, if staff use the task list every day, and if the data matches the source systems in at least ninety-eight percent of checked orders. If a criterion is missed, we tune and extend the pilot by one or two sprints. Investment is sized in the first sprints, once Company A's systems are mapped.", "9": "Rollout follows one core. Sweden first, because fulfilment hurts most there and the effect is clearest to measure, while early mistakes stay away from Denmark, the largest market. Then Denmark and Norway, and finally AI prediction and write-back everywhere. The order model, risk rules and screens are the same in every country. What differs is the adapter to local systems and local settings such as cut-off times, delivery windows, language and channels. That is exactly the brief's point: one strategic solution, not one identical implementation. For staff, the layer adds no data entry, store staff co-design the screens, and we roll out store by store with a super-user in each store.", "10": "What is it worth? The pilot stores make about forty thousand deliveries a year, roughly eight per store per working day. One in ten goes wrong: four thousand. About sixty percent of those start before the truck leaves, because a delivery can only leave when every part is ready. If half of those can be fixed when flagged a day ahead, that is twelve hundred fewer problem deliveries. At about one hundred euros each, for a second trip, handling and goodwill, that is around one hundred and twenty thousand euros a year. Halving status calls frees about four hundred staff hours. The brief says hundreds of stores. At about three hundred, the same logic gives around one point eight million euros a year. Every figure is an assumption we test in the first sprints and replace with measured data."};
const notes = (slide, n) => slide.addNotes(NOTES[n]);
const plainList = (items, extra) => items.map((t, i, a) => ({ text: t, options: Object.assign({ breakLine: i < a.length - 1 }, extra || {}) }));

// ---------- 1. Cover ----------
if (want(1)) {
  pres.addSection({ title: "Answer and problem" }); sections.add("Answer and problem");
  const s = pres.addSlide({ masterName: "Cover", sectionTitle: "Answer and problem" });
  s.addText("IT CONSULTANT CHALLENGE 2026, ROUND 1", { placeholder: "kicker" });
  s.addText("Keeping the delivery promise across three markets", { placeholder: "title" });
  s.addText("A fulfilment control layer on top of Company A’s existing systems in Denmark, Norway and Sweden", { placeholder: "body" });
  T(s, "Team Old Men", { x: M, y: 4.95, w: 6, h: 0.4, fontSize: 18, bold: true, color: C.background1, objectName: "Team name" });
  T(s, plainList(["Nguyễn Việt Anh", "Vũ Văn Hậu", "Nguyễn Hoàng Anh Dũng"], { paraSpaceAfter: 4 }),
    { x: M, y: 5.4, w: 6, h: 1.2, fontSize: 16, color: HEX.onDark, objectName: "Team members" });
  T(s, "October 2026", { x: W - M - 3, y: 6.6, w: 3, h: 0.3, fontSize: 14, color: HEX.onDark, align: "right", objectName: "Date" });
  notes(s, 1);
}

// ---------- 2. Answer on one page ----------
if (want(2)) {
  const s = content("Answer and problem", "THE ANSWER ON ONE PAGE", "Fix the delivery promise first, on top of today’s systems");
  const rows = [
    ["Problem", "Late or incomplete deliveries are found only when the truck arrives. About 1 in 10 deliveries goes wrong."],
    ["Who", "Construction customers, store and distribution staff, and management."],
    ["Why first", "It is where all four challenges meet, and the only one the customer feels directly."],
    ["Solution", "A control layer that joins every order into one timeline, flags risks and alerts staff and customers early. No system is replaced."],
    ["MVP", "Sweden, 20 pilot stores, read-only. Then Denmark and Norway with their own adapters."],
    ["AI", "Only where fixed rules fall short: reading supplier messages, mapping data, predicting delays."],
    ["Impact", "1,200 fewer problem deliveries a year in the pilot, about EUR 1.8M a year at group scale."],
  ];
  const y0 = 1.75, rh = 0.68, tx = M + 1.9;
  rows.forEach(([k, v], i) => {
    const y = y0 + i * rh;
    rule(s, M, y, CW);
    T(s, k, { x: M, y: y + 0.06, w: 1.7, h: rh - 0.1, fontSize: 15, bold: true, color: i === 3 ? C.accent2 : C.text2, valign: "middle", objectName: `${k} label` });
    T(s, v, { x: tx, y: y + 0.06, w: W - M - tx, h: rh - 0.1, fontSize: 15, color: C.text1, valign: "middle", objectName: `${k} answer` });
  });
  rule(s, M, y0 + rows.length * rh, CW);
  notes(s, 2);
}

// ---------- 3. Problem and who is hurt ----------
if (want(3)) {
  const s = content("Answer and problem", "THE REAL PROBLEM", "All four challenges end in one place: the delivery");
  const steps = [
    ["Fragmented systems", "Order, stock, supplier and transport data live apart"],
    ["No one sees the whole order", "No system can tell if every part will be ready"],
    ["Manual chasing", "Staff check several systems and phone around"],
    ["Inconsistent handling", "Each store deals with late orders its own way"],
    ["Broken delivery promise", "About 1 in 10 deliveries goes wrong"],
  ];
  const colW = CW / 5;
  steps.forEach(([name, line], i) => {
    const x = M + i * colW;
    const last = i === steps.length - 1;
    T(s, String(i + 1).padStart(2, "0"), { x, y: 1.7, w: 1.2, h: 0.6, fontSize: 30, bold: true, fontFace: "Cambria", color: last ? C.accent2 : C.accent6, objectName: `Step ${i + 1} number` });
    T(s, name, { x, y: 2.3, w: colW - 0.3, h: 0.65, fontSize: 15, bold: true, color: last ? C.accent2 : C.text2, objectName: `Step ${i + 1} name` });
    T(s, line, { x, y: 2.95, w: colW - 0.35, h: 0.75, fontSize: 13, color: C.accent4, objectName: `Step ${i + 1} line` });
  });
  T(s, "Fulfilment is where all four challenges meet, and the only one the customer feels directly.", { x: M, y: 3.85, w: CW, h: 0.5, fontSize: 18, bold: true, fontFace: "Cambria", color: C.text2, objectName: "Takeaway" });
  rule(s, M, 4.5, CW);
  T(s, "WHO PAYS FOR IT", { x: M, y: 4.65, w: CW, h: 0.3, fontSize: 11, bold: true, color: C.accent4, charSpacing: 1, objectName: "Who label" });
  const groups = [
    ["Construction customers", "One missing part stops work on site. This is what makes professional customers switch."],
    ["Store and distribution staff", "Every “where is my order?” call means searching several systems."],
    ["Management", "No shared view across stores and countries, so what works in one market is not repeated."],
  ];
  const gw = (CW - 0.6) / 3;
  groups.forEach(([g, t], i) => T(s, [{ text: g, options: { bold: true, color: C.text2, breakLine: true } }, { text: t, options: { color: C.text1 } }],
    { x: M + i * (gw + 0.3), y: 5.0, w: gw, h: 1.5, fontSize: 14, paraSpaceAfter: 4, objectName: `Group ${i + 1}` }));
  notes(s, 3);
}

// ---------- 4. Focus ----------
if (want(4)) {
  const s = content("Answer and problem", "WHERE TO FOCUS FIRST", "Fulfilment scores highest on impact and on speed to results");
  T(s, "Score out of 12, on impact, customer effect, speed to results and help to the other challenges", { x: M, y: 1.8, w: 7.6, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "Scores heading" });
  const scores = [["Fragmented systems", 8], ["Manual processes", 8], ["Inconsistent operations", 6], ["Delivery and fulfilment", 12]];
  const lx = M, lw = 2.5, tx = M + 2.6, tw = 3.9;
  scores.forEach(([name, v], i) => {
    const y = 2.3 + i * 0.75;
    const top = v === 12;
    T(s, name, { x: lx, y, w: lw, h: 0.42, fontSize: 14, bold: top, color: top ? C.accent2 : C.text1, valign: "middle", objectName: `${name} label` });
    box(s, tx, y + 0.09, tw, 0.24, HEX.tint, `${name} track`);
    box(s, tx, y + 0.09, tw * v / 12, 0.24, top ? HEX.orange : HEX.slate, `${name} bar`);
    T(s, `${v} / 12`, { x: tx + tw + 0.15, y, w: 0.9, h: 0.42, fontSize: 14, bold: true, color: top ? C.accent2 : C.text2, valign: "middle", objectName: `${name} score` });
  });
  const rx = 8.6, rw = W - M - rx;
  T(s, "One solution, a benefit for each market’s own priority", { x: rx, y: 1.8, w: rw, h: 0.7, fontSize: 16, bold: true, color: C.text2, objectName: "Markets heading" });
  const mk = [
    ["Sweden", "Delivery and fulfilment", "Fewer late and incomplete deliveries, and customers are warned early."],
    ["Denmark", "Manual processes", "No more searching several systems to answer “where is my order?”."],
    ["Norway", "Store operations", "Every store handles problem orders the same way, from one task list."],
  ];
  mk.forEach(([c, p, b], i) => {
    const y = 2.65 + i * 1.15;
    rule(s, rx, y, rw);
    T(s, [
      { text: c, options: { bold: true, color: C.text2, breakLine: true } },
      { text: `Top priority: ${p.toLowerCase()}`, options: { fontSize: 12, color: C.accent2, breakLine: true } },
      { text: b, options: { color: C.text1 } },
    ], { x: rx, y: y + 0.1, w: rw, h: 1.0, fontSize: 14, objectName: `Market ${c}` });
  });
  notes(s, 4);
}

// ---------- 5. Solution ----------
if (want(5)) {
  const s = content("Solution", "PROPOSED SOLUTION", "A control layer that joins, checks and acts");
  const top = 1.85, h = 3.3;
  T(s, "Existing systems (unchanged)", { x: M, y: top, w: 3.4, h: 0.35, fontSize: 12, bold: true, color: C.accent4, objectName: "Systems heading" });
  ["Order system", "Stock and warehouse", "Purchasing and suppliers", "Transport and carriers"].forEach((t, i) => {
    box(s, M, top + 0.45 + i * 0.7, 3.2, 0.56, HEX.tint, `System ${i + 1}`);
    T(s, t, { x: M + 0.2, y: top + 0.45 + i * 0.7, w: 2.9, h: 0.56, fontSize: 14, valign: "middle", color: C.text1, objectName: `System ${i + 1} label` });
  });
  arrow(s, M + 3.3, top + 1.85, 0.8, HEX.grey);
  const cx = M + 4.2, cw = 4.4;
  box(s, cx, top, cw, h, HEX.navy, "Core panel");
  T(s, [
    { text: "Country adapter", options: { bold: true, color: HEX.lightOrange, breakLine: true } },
    { text: "Reads and translates local data into one shared format. One per country.", options: { color: HEX.onDark, fontSize: 12 } },
  ], { x: cx + 0.3, y: top + 0.25, w: cw - 0.6, h: 0.8, fontSize: 14, objectName: "Adapter text" });
  rule(s, cx + 0.3, top + 1.15, cw - 0.6, HEX.navyLift);
  T(s, "Shared core (same in every country)", { x: cx + 0.3, y: top + 1.3, w: cw - 0.6, h: 0.3, fontSize: 12, bold: true, color: HEX.lightOrange, objectName: "Core heading" });
  T(s, [
    { text: "Join  ", options: { bold: true, color: HEX.white } }, { text: "one timeline per order, across all systems", options: { color: HEX.onDark, breakLine: true } },
    { text: "Check  ", options: { bold: true, color: HEX.white } }, { text: "each part against the promised date", options: { color: HEX.onDark, breakLine: true } },
    { text: "Act  ", options: { bold: true, color: HEX.white } }, { text: "a task for the store, an early warning to the customer", options: { color: HEX.onDark } },
  ], { x: cx + 0.3, y: top + 1.7, w: cw - 0.6, h: 1.5, fontSize: 14, paraSpaceAfter: 8, objectName: "Join check act" });
  arrow(s, cx + cw + 0.1, top + 1.85, 0.8, HEX.grey);
  const ox = cx + cw + 1.0, ow = W - M - ox;
  T(s, "What people get", { x: ox, y: top, w: ow, h: 0.35, fontSize: 12, bold: true, color: C.accent4, objectName: "Outputs heading" });
  ["Task list for each store", "Order lookup for staff", "Early updates to customers", "KPI view for management"].forEach((t, i) => {
    rule(s, ox, top + 0.45 + i * 0.7, ow);
    T(s, t, { x: ox, y: top + 0.45 + i * 0.7, w: ow, h: 0.56, fontSize: 14, valign: "middle", color: C.text2, bold: true, objectName: `Output ${i + 1}` });
  });
  T(s, "Why not something bigger first?", { x: M, y: 5.5, w: CW, h: 0.35, fontSize: 14, bold: true, color: C.accent2, objectName: "Alternatives heading" });
  const alts = [
    ["Replace all systems", "Takes years and conflicts with “time to market is critical”."],
    ["Connect systems to each other", "Connections multiply, and there is still no single view of an order."],
    ["Data warehouse and reports", "Shows problems after they happen, and nobody is told to act."],
  ];
  const aw = CW / 3;
  alts.forEach(([a, b], i) => T(s, [
    { text: a, options: { bold: true, color: C.text2, breakLine: true } }, { text: b, options: { color: C.accent4 } },
  ], { x: M + i * aw, y: 5.9, w: aw - 0.3, h: 0.9, fontSize: 13, objectName: `Alternative ${i + 1}` }));
  notes(s, 5);
}

// ---------- 6. One order ----------
if (want(6)) {
  const s = content("Solution", "HOW IT WORKS: ONE ORDER", "Order 1001: found on Monday, not on Wednesday");
  T(s, [
    { text: "A construction customer’s order is promised for " }, { text: "Wednesday", options: { bold: true } },
    { text: ". Today is " }, { text: "Monday", options: { bold: true } }, { text: ". Each line lives in a different system. Only the joined timeline shows the conflict." },
  ], { x: M, y: 1.6, w: CW, h: 0.4, fontSize: 16, color: C.text1, objectName: "Scenario" });
  const b = (pt, c) => [{ type: "none" }, { type: "none" }, { pt, color: c }, { type: "none" }];
  const h = (t) => ({ text: t, options: { bold: true, fontSize: 12, color: HEX.grey, border: b(1.5, HEX.navy) } });
  const c = (t, o) => ({ text: t, options: Object.assign({ fontSize: 14, color: HEX.ink, border: b(0.75, HEX.rule) }, o || {}) });
  const hl = { fill: { color: HEX.tint } };
  s.addTable([
    [h("LINE"), h("PRODUCT"), h("SOURCE SYSTEM"), h("STATUS"), h("CHECK")],
    [c("A"), c("50 bags of cement"), c("Store stock"), c("Picked"), c("On track", { color: HEX.grey })],
    [c("B"), c("20 steel bars"), c("Central warehouse"), c("Not yet picked"), c("Watch: pick by Tue 14:00", { color: HEX.navy, bold: true })],
    [c("C", hl), c("Concrete mixer", hl), c("Supplier", hl), c("Confirmed for Thursday", hl), c("At risk: 1 day late", Object.assign({ color: HEX.orange, bold: true }, hl))],
  ], { x: M, y: 2.2, w: CW, colW: [0.9, 2.9, 2.6, 2.7, CW - 9.1], rowH: 0.5, valign: "middle", fontFace: "Calibri", margin: [0.05, 0.12, 0.05, 0.12], objectName: "Order lines" });
  const y = 3.95, half = (CW - 0.4) / 2, ph = 2.45;
  const steps = (items, numColor, textColor) => items.flatMap((t, i) => [
    { text: `${i + 1}   `, options: { bold: true, color: numColor } },
    { text: t, options: { color: textColor, breakLine: true } },
  ]);
  // Without: same structure as With, so the two sides compare line by line
  box(s, M, y, half, ph, HEX.tint, "Without panel");
  T(s, "Without the layer: found on Wednesday", { x: M + 0.3, y: y + 0.2, w: half - 0.6, h: 0.35, fontSize: 14, bold: true, color: C.accent4, objectName: "Without heading" });
  T(s, steps(["The truck arrives without the mixer", "The crew waits on site", "Staff search four systems to find out why"], HEX.slate, HEX.ink),
    { x: M + 0.3, y: y + 0.65, w: half - 0.6, h: 1.15, fontSize: 15, paraSpaceAfter: 6, objectName: "Without steps" });
  T(s, "Result: a failed delivery", { x: M + 0.3, y: y + 1.9, w: half - 0.6, h: 0.35, fontSize: 15, bold: true, color: C.text2, objectName: "Without result" });
  const wx = M + half + 0.4;
  box(s, wx, y, half, ph, HEX.navy, "With panel");
  T(s, "With the layer: found on Monday", { x: wx + 0.3, y: y + 0.2, w: half - 0.6, h: 0.35, fontSize: 14, bold: true, color: HEX.lightOrange, objectName: "With heading" });
  T(s, steps(["Coordinator gets a task: “Line C is one day late”", "A rule suggests A and B on Wednesday, C on Thursday", "The customer gets the new plan by text"], HEX.lightOrange, HEX.white),
    { x: wx + 0.3, y: y + 0.65, w: half - 0.6, h: 1.15, fontSize: 15, paraSpaceAfter: 6, objectName: "With steps" });
  T(s, "Result: two days to act, no failed delivery", { x: wx + 0.3, y: y + 1.9, w: half - 0.6, h: 0.35, fontSize: 15, bold: true, color: HEX.white, objectName: "With result" });
  notes(s, 6);
}

// ---------- 7. AI ----------
if (want(7)) {
  const s = content("Solution", "WHERE AI CREATES VALUE", "AI only where fixed rules fall short");
  const rows = [
    ["Read supplier messages", "Pulls confirmed dates from supplier emails and PDFs that staff now type by hand", "MVP stretch"],
    ["Data-mapping assistant", "Connects each new country’s systems faster, the slowest part of a rollout", "Phase 2"],
    ["Delay-risk prediction", "Spots suppliers and products that run late even when status looks fine", "Phase 3"],
    ["Smarter fix suggestions", "Weighs nearby stock, distance and customer priority", "Phase 3"],
    ["Customer replies", "Answers “where is my order?” in Danish, Norwegian and Swedish", "Phase 3"],
  ];
  const tw = 8.5, c2 = M + 2.6, c3 = M + 7.25, y0 = 1.75, rh = 0.78;
  T(s, "AI USE", { x: M, y: y0, w: 2.4, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "Use header" });
  T(s, "WHAT IT DOES", { x: c2, y: y0, w: 4.4, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "What header" });
  T(s, "WHEN", { x: c3, y: y0, w: M + tw - c3, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "When header" });
  rule(s, M, y0 + 0.36, tw, HEX.navy, 0.02);
  rows.forEach(([a, b, c], i) => {
    const y = y0 + 0.42 + i * rh, first = i === 0;
    T(s, a, { x: M, y, w: 2.45, h: rh - 0.08, fontSize: 14, bold: true, color: C.text2, valign: "middle", objectName: `AI use ${i + 1}` });
    T(s, b, { x: c2, y, w: 4.5, h: rh - 0.08, fontSize: 14, color: C.text1, valign: "middle", objectName: `AI what ${i + 1}` });
    T(s, c, { x: c3, y, w: M + tw - c3, h: rh - 0.08, fontSize: 14, bold: first, color: first ? C.accent2 : C.text1, valign: "middle", objectName: `AI when ${i + 1}` });
    rule(s, M, y + rh - 0.04, tw);
  });
  const px = M + tw + 0.4, pw = W - M - px;
  box(s, px, 1.75, pw, 4.4, HEX.navy, "Principle panel");
  T(s, "AI assists, rules decide", { x: px + 0.3, y: 2.0, w: pw - 0.6, h: 0.9, fontSize: 20, bold: true, fontFace: "Cambria", color: C.background1, objectName: "Principle heading" });
  T(s, plainList([
    "Every alert comes from a clear rule, so staff see why.",
    "A person checks anything AI is unsure about.",
    "AI never invents a delivery date.",
    "Models run in the EU under GDPR.",
  ], { paraSpaceAfter: 12 }), { x: px + 0.3, y: 3.05, w: pw - 0.6, h: 3.0, fontSize: 14, color: "E3E7F0", objectName: "Principle points" });
  notes(s, 7);
}

// ---------- 8. MVP ----------
if (want(8)) {
  const s = content("Plan and value", "MVP SCOPE", "Prove one thing first: problem orders are caught early");
  T(s, "Sweden, 20 pilot stores, read-only: the layer reads existing systems and never writes back.", { x: M, y: 1.6, w: CW, h: 0.4, fontSize: 16, color: C.text1, objectName: "MVP framing" });
  // scope table, drawn as fixed rows so every viewer shows it the same way
  const y0 = 2.15, rh = 0.48, pX = M + 7.9, eX = M + 9.7;
  T(s, "KEY STORIES", { x: M, y: y0, w: 7.5, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "Scope header" });
  T(s, "PRIORITY", { x: pX, y: y0, w: 1.6, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "Priority header" });
  T(s, "ESTIMATE (SPRINTS)", { x: eX, y: y0, w: CW - 9.7, h: 0.3, fontSize: 12, bold: true, color: C.accent4, objectName: "Estimate header" });
  rule(s, M, y0 + 0.36, CW, HEX.navy, 0.02);
  const scope = [
    ["Connect Swedish order, stock, purchasing and transport data", "MVP", "2"],
    ["Join every order into one timeline across systems", "MVP", "2"],
    ["Flag order lines at risk against the promised date", "MVP", "2"],
    ["Give store staff a task list and order lookup", "MVP", "2"],
    ["Send delay updates to customers by SMS", "Stretch", "1"],
    ["Read supplier emails and PDF confirmations with AI", "Stretch", "2"],
  ];
  scope.forEach(([item, tag, est], i) => {
    const y = y0 + 0.42 + i * rh, mvp = tag === "MVP";
    T(s, item, { x: M, y, w: 7.6, h: rh - 0.06, fontSize: 15, color: C.text1, valign: "middle", objectName: `Scope ${i + 1}` });
    T(s, tag, { x: pX, y, w: 1.6, h: rh - 0.06, fontSize: 15, bold: true, color: mvp ? C.accent2 : C.text2, valign: "middle", objectName: `Priority ${i + 1}` });
    T(s, est, { x: eX, y, w: CW - 9.7, h: rh - 0.06, fontSize: 15, color: C.text1, valign: "middle", objectName: `Estimate ${i + 1}` });
    rule(s, M, y + rh - 0.03, CW);
  });
  T(s, "Go / no-go to scale", { x: M, y: 5.75, w: CW, h: 0.35, fontSize: 14, bold: true, color: C.accent2, objectName: "Go no-go heading" });
  T(s, plainList([
    "60% of problem deliveries caught a day early",
    "Store staff use the task list every day",
    "Order data is 98% accurate",
  ], { paraSpaceAfter: 2, bullet: { indent: 14 } }), { x: M + 0.2, y: 6.1, w: CW - 0.2, h: 0.85, fontSize: 14, color: C.text1, objectName: "Go no-go criteria" });
  notes(s, 8);
}

// ---------- 9. Rollout ----------
if (want(9)) {
  const s = content("Plan and value", "ROLLOUT ACROSS MARKETS", "One core, adapted to each country");
  const ph = [
    ["Phase 1", "Sweden pilot", "Prove the impact where fulfilment hurts most"],
    ["Phase 2", "Denmark and Norway", "New adapters, built faster with the AI mapping assistant"],
    ["Phase 3", "All markets", "AI delay prediction, smarter fixes, write-back"],
  ];
  const cw = (CW - 0.6) / 3;
  ph.forEach(([p, name, txt], i) => {
    const x = M + i * (cw + 0.3);
    rule(s, x, 1.75, cw, i === 0 ? HEX.orange : HEX.navy, 0.03);
    T(s, [{ text: `${p}  `, options: { bold: true, color: i === 0 ? C.accent2 : C.accent4, fontSize: 13 } }, { text: name, options: { bold: true, color: C.text2, fontSize: 17, fontFace: "Cambria" } }], { x, y: 1.88, w: cw, h: 0.4, objectName: `${p} name` });
    T(s, txt, { x, y: 2.3, w: cw - 0.1, h: 0.45, fontSize: 14, color: C.text1, objectName: `${p} text` });
  });
  // same vs local
  const hw = (CW - 0.4) / 2, y1 = 3.0;
  box(s, M, y1, hw, 1.05, HEX.tint, "Same panel");
  T(s, [{ text: "Same in every country", options: { bold: true, color: C.text2, breakLine: true } }, { text: "Order model, risk rules, staff screens and KPIs", options: { color: C.text1 } }],
    { x: M + 0.25, y: y1 + 0.15, w: hw - 0.5, h: 0.8, fontSize: 15, paraSpaceAfter: 6, objectName: "Same text" });
  box(s, M + hw + 0.4, y1, hw, 1.05, HEX.tint, "Local panel");
  T(s, [{ text: "Set per country", options: { bold: true, color: C.accent2, breakLine: true } }, { text: "Adapter to local systems, cut-off times, delivery windows, language and channels", options: { color: C.text1 } }],
    { x: M + hw + 0.65, y: y1 + 0.15, w: hw - 0.5, h: 0.8, fontSize: 15, paraSpaceAfter: 6, objectName: "Local text" });
  // risks and change
  const b = (pt, c) => [{ type: "none" }, { type: "none" }, { pt, color: c }, { type: "none" }];
  const h = (t) => ({ text: t, options: { bold: true, fontSize: 12, color: HEX.grey, border: b(1.5, HEX.navy) } });
  const c = (t, o) => ({ text: t, options: Object.assign({ fontSize: 13, color: HEX.ink, border: b(0.75, HEX.rule) }, o || {}) });
  s.addTable([
    [h("KEY RISK"), h("HOW WE HANDLE IT")],
    [c("Staff do not adopt it", { bold: true, color: HEX.navy }), c("No extra data entry. Staff co-design the screens, a super-user in every store, rollout store by store.")],
    [c("Poor or inconsistent data", { bold: true, color: HEX.navy }), c("Data checks in every adapter. The pilot validates the order model first.")],
    [c("Old systems without APIs", { bold: true, color: HEX.navy }), c("Hourly or daily file exports instead, still far better than today.")],
    [c("Too many alerts", { bold: true, color: HEX.navy }), c("Start with a few rules and tune thresholds weekly with the pilot stores.")],
  ], { x: M, y: 4.35, w: CW, colW: [3.3, CW - 3.3], rowH: 0.4, valign: "middle", fontFace: "Calibri", margin: [0.03, 0.12, 0.03, 0], objectName: "Risks table" });
  notes(s, 9);
}

// ---------- 10. Impact ----------
if (want(10)) {
  const s = content("Plan and value", "MEASURABLE BUSINESS IMPACT", "Small pilot to prove it, large value at scale");
  T(s, "SWEDEN PILOT, 20 STORES, PER YEAR", { x: M, y: 1.7, w: 7, h: 0.3, fontSize: 11, bold: true, color: C.accent4, charSpacing: 1, objectName: "Pilot label" });
  const chain = [["40,000", "deliveries"], ["4,000", "go wrong"], ["2,400", "start before dispatch"], ["1,200", "fixed a day ahead"]];
  const cw = 1.72;
  chain.forEach(([n, l], i) => {
    const x = M + i * cw, last = i === chain.length - 1;
    T(s, n, { x, y: 2.05, w: cw - 0.1, h: 0.6, fontSize: 28, bold: true, fontFace: "Cambria", color: last ? C.accent2 : C.text2, objectName: `Chain ${i + 1} value` });
    T(s, l, { x, y: 2.65, w: cw - 0.15, h: 0.5, fontSize: 13, color: C.accent4, objectName: `Chain ${i + 1} label` });
    if (!last) arrow(s, x + cw - 0.42, 2.35, 0.3, HEX.slate);
  });
  rule(s, M, 3.3, 6.8);
  T(s, [{ text: "EUR 120k", options: { bold: true, color: C.text2, fontSize: 22, fontFace: "Cambria" } }, { text: "  saved on problem deliveries", options: { color: C.text1 } }], { x: M, y: 3.42, w: 6.8, h: 0.45, fontSize: 14, valign: "middle", objectName: "Saving" });
  T(s, [{ text: "400 h", options: { bold: true, color: C.text2, fontSize: 22, fontFace: "Cambria" } }, { text: "  of staff time freed from status calls", options: { color: C.text1 } }], { x: M, y: 3.9, w: 6.8, h: 0.45, fontSize: 14, valign: "middle", objectName: "Hours" });
  const rx = M + 7.3, rw = W - M - rx;
  box(s, rx, 1.7, rw, 2.65, HEX.navy, "Group panel");
  T(s, "GROUP SCALE, ABOUT 300 STORES", { x: rx + 0.3, y: 1.9, w: rw - 0.6, h: 0.3, fontSize: 11, bold: true, color: HEX.lightOrange, charSpacing: 1, objectName: "Group label" });
  T(s, "EUR 1.8M", { x: rx + 0.3, y: 2.25, w: rw - 0.6, h: 0.9, fontSize: 48, bold: true, fontFace: "Cambria", color: HEX.white, objectName: "Group stat" });
  T(s, "a year, 15 times the pilot. Each new country needs an adapter, not a new project.", { x: rx + 0.3, y: 3.2, w: rw - 0.6, h: 0.9, fontSize: 14, color: "E3E7F0", objectName: "Group note" });
  const b = (pt, c) => [{ type: "none" }, { type: "none" }, { pt, color: c }, { type: "none" }];
  const h = (t, o) => ({ text: t, options: Object.assign({ bold: true, fontSize: 12, color: HEX.grey, border: b(1.5, HEX.navy) }, o || {}) });
  const c = (t, o) => ({ text: t, options: Object.assign({ fontSize: 14, color: HEX.ink, border: b(0.75, HEX.rule) }, o || {}) });
  s.addTable([
    [h("KPI"), h("TODAY", { align: "right" }), h("PILOT TARGET", { align: "right" })],
    [c("On-time and complete delivery rate"), c("90%", { align: "right" }), c("93%", { align: "right", bold: true, color: HEX.orange })],
    [c("Problem deliveries caught a day early"), c("Almost none", { align: "right" }), c("60%", { align: "right", bold: true, color: HEX.orange })],
    [c("“Where is my order?” contacts a year"), c("10,000", { align: "right" }), c("5,000", { align: "right", bold: true, color: HEX.orange })],
  ], { x: M, y: 4.75, w: CW, colW: [7.6, 2.2, CW - 9.8], rowH: 0.45, valign: "middle", fontFace: "Calibri", margin: [0.04, 0.12, 0.04, 0], objectName: "KPI table" });
  T(s, [{ text: "Investment: ", options: { bold: true, color: C.text2 } }, { text: "pilot first, sized once systems are mapped", options: { color: C.text1 } }],
    { x: M, y: 6.45, w: CW, h: 0.4, fontSize: 14, objectName: "Investment" });
  notes(s, 10);
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
