/*
 * The figures of the part "Développer une simulation, pas à pas" (T-208, plan §4 and §3.3), drawn in
 * SVG strings with the tokens of the page only, so that both themes hold:
 *   - the overview, redrawn at each step: the eleven pieces around the minimum that runs. A piece
 *     already added is drawn in full; the piece of the step is underlined in yellow (the new, doc 22:
 *     the underline only in the figures); a piece still to come keeps a dashed outline, faded. Two
 *     frames: "le minimum qui tourne" (dashed while it is the target, steps 1 and 2) and the window.
 *     An arrow appears with its two pieces only;
 *   - the route of checkSimulation() (step 2): its entries in the order it runs them
 *     (core/simulation_check.py), the thirteen rules of its docstring, and under each rule the exact
 *     messages it returns, so that a failure can be read in the figure.
 * The colours are those of the reference in UML (--uml-*): the colour says the part of the library,
 * the grey what the integrator writes. The text is never under 12 px: the narrow variant (a phone)
 * is drawn at its own width, never scaled down.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.ApproachFigures = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // ---------------------------------------------------------------- the pieces
  // step: the step (1 to 10) that adds the piece; until: the step that removes it. theme: the part
  // of the library (UmlDiagrams.Themes), "application" for what the integrator writes. code: the
  // name is an identifier, set in the monospaced font. kind "frame": drawn around other pieces.
  const Pieces = [
    { id: "check", name: "checkSimulation()", code: true, role: "le test fondamental", step: 2, theme: "contract",
      tip: "checkSimulation(), fournie : exerce la simulation comme le moteur et rend une phrase par règle du contrat enfreinte." },
    { id: "modelTests", name: "tests du modèle", role: "la justesse", step: 9, theme: "application",
      tip: "Les tests du modèle, écrits : un cas connu, un invariant, la trajectoire rejouée, une valeur refusée." },
    { id: "simulation", name: "MySimulation", code: true, role: "le modèle, sans code Qt", step: 2, theme: "application",
      tip: "MySimulation, écrite : le contrat de Simulation, dt, reset(), step(), frozenState()." },
    { id: "state", name: "MyState", code: true, role: "l'état figé", step: 2, theme: "application",
      tip: "MyState, écrit : l'état figé, @dataclass(frozen=True), que frozenState() rend." },
    { id: "engine", name: "QSimulationEngine", code: true, role: "le fil du moteur", step: 3, theme: "engine",
      tip: "QSimulationEngine, fourni : sa façade vit dans le fil de l'interface ; il exécute la simulation dans son propre fil." },
    { id: "console", name: "console", role: "un slot qui imprime", step: 3, until: 5, theme: "application",
      tip: "La console, écrite : un slot qui imprime chaque instantané ; la vue la remplace à l'étape 5." },
    { id: "window", name: "QMyWindow", code: true, role: "la fenêtre", step: 4, theme: "application", kind: "frame",
      tip: "QMyWindow, écrite : la fenêtre, qui possède le moteur ; elle grandit à chaque étape." },
    { id: "panel", name: "QSimulationControlPanel", code: true, role: "Start, Pause, Step, Reset", step: 4, theme: "panel",
      tip: "QSimulationControlPanel, fourni : il se branche lui-même au moteur." },
    { id: "view", name: "QMyView", code: true, role: "sur `QSimulationView`", step: 5, theme: "application", base: "view",
      tip: "QMyView, écrite, sur QSimulationView, fournie : paintState() dessine l'état." },
    { id: "settings", name: "réglages", role: "deux contrôles", step: 6, theme: "application",
      tip: "Les réglages, écrits : deux contrôles, qui passent par changeParameters()." },
    { id: "plot", name: "graphique", role: "facultatif", step: 7, theme: "application",
      tip: "Le graphique, écrit : une vue d'une autre nature, branchée à la main sur snapshotReady." },
  ];
  const PieceOf = Object.fromEntries(Pieces.map((p) => [p.id, p]));

  // The arrows: from a piece to one or more pieces. bus: one line, named once, that branches to
  // each receiver present. via: changeParameters() goes to the engine, then the engine hands the
  // parameters to the simulation. step: an arrow that comes later than its two pieces.
  const Arrows = [
    { id: "check", from: "check", to: ["simulation"] },
    { id: "modelTests", from: "modelTests", to: ["simulation"] },
    // The central call of the thread of the engine: the engine calls the simulation, never the
    // interface (revue_justesse_finale, n° 3).
    { id: "calls", from: "engine", to: ["simulation"], label: "step()…",
      tip: "Le fil du moteur appelle reset(), step() et frozenState() ; l'interface ne l'appelle jamais." },
    { id: "snapshotReady", from: "engine", to: ["console", "panel", "view", "plot"], label: "snapshotReady", bus: true,
      tip: "snapshotReady : chaque instantané livré, vers chaque pièce qui le reçoit." },
    { id: "commands", from: "panel", to: ["engine"], label: "togglePause()…",
      tip: "Les commandes du panneau : togglePause() (Start et Pause), stepOnce() (Step), tickOnce() (Tick), reset(), restoreDefaults() (Restore defaults), et la configuration du moteur : setSpeed(), setTickPeriod(), setDeliveryPeriod()." },
    { id: "parameters", from: "settings", to: ["engine", "simulation"], label: "changeParameters",
      tip: "changeParameters() : le moteur retient les nouveaux paramètres, puis les remet à la simulation, dans son fil, entre deux tics." },
    { id: "framePainted", from: "view", to: ["panel"], label: "framePainted",
      tip: "framePainted : la vue dit au panneau la durée de chaque dessin." },
    { id: "shutdown", from: "window", to: ["engine"], label: "shutdown()", step: 8,
      tip: "shutdown(), dans closeEvent() : l'arrêt explicite, bloquant, du fil du moteur." },
  ];

  // ---------------------------------------------------------------- measures
  const FontSize = 12;
  // IBM Plex Mono advances 0.6 em per character; the fallbacks are narrower.
  const monoWidth = (text) => [...text].length * FontSize * 0.6;
  // IBM Plex Sans, roughly: enough to place an underline or a halo.
  function sansWidth(text, bold = false) {
    let em = 0;
    for (const ch of text) {
      if (" .,:;'’!|ilj".includes(ch)) em += 0.27;
      else if ("ftr()[]I".includes(ch)) em += 0.37;
      else if ("mwMW".includes(ch)) em += 0.86;
      else if (/[A-ZÀ-Ý]/.test(ch)) em += 0.64;
      else em += 0.54;
    }
    return em * FontSize * (bold ? 1.05 : 1);
  }
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const fmt = (x) => String(Math.round(x * 10) / 10);

  // A rich text: spans {t, mono, ph}. A text written with `backticks` sets its code in mono.
  const spansOf = (text, mono = false) => String(text).split("`").map((t, i) => ({ t, mono: mono !== (i % 2 === 1) })).filter((s) => s.t);
  const spanWidth = (s, bold) => (s.mono ? monoWidth(s.t) : sansWidth(s.t, bold));
  const widthOf = (spans, bold = false) => spans.reduce((w, s) => w + spanWidth(s, bold), 0);

  // Greedy wrapping on the spaces, the style of each part kept. A word may run over several spans
  // ("‹exception›:"): it breaks only after a space.
  function wrap(spans, maxWidth) {
    const words = [[]];
    for (const s of spans) {
      for (const piece of s.t.split(/(?<=\s)/)) {
        words[words.length - 1].push({ ...s, t: piece });
        if (/\s$/.test(piece)) words.push([]);
      }
    }
    const lines = [];
    let line = [];
    let width = 0;
    for (const word of words.filter((w) => w.length)) {
      const bare = word.map((s, k) => (k === word.length - 1 ? { ...s, t: s.t.trimEnd() } : s));
      const w = widthOf(bare);
      if (line.length && width + w > maxWidth) {
        lines.push(line);
        line = [];
        width = 0;
      }
      line.push(...word);
      width += widthOf(word);
    }
    if (line.length) lines.push(line);
    // Adjacent parts of one style are joined; the trailing space of a line goes.
    return lines.map((l) => {
      const out = [];
      for (const w of l) {
        const last = out[out.length - 1];
        if (last && last.mono === w.mono && last.ph === w.ph) last.t += w.t;
        else out.push({ ...w });
      }
      out[out.length - 1].t = out[out.length - 1].t.trimEnd();
      return out;
    });
  }

  function tspans(spans) {
    return spans.map((s) => {
      const cls = [s.mono ? "apf-mono" : "", s.ph ? "apf-ph" : "", s.cls || ""].filter(Boolean).join(" ");
      return cls ? `<tspan class="${cls}">${esc(s.t)}</tspan>` : esc(s.t);
    }).join("");
  }
  const textEl = (spans, x, y, cls = "", anchor = "start") =>
    `<text x="${fmt(x)}" y="${fmt(y)}"${cls ? ` class="${cls}"` : ""}${anchor !== "start" ? ` text-anchor="${anchor}"` : ""}>${tspans(spans)}</text>`;

  // The yellow underline of the new, under a text of the given width (doc 22: the underline only).
  const underline = (x, y, width) => `<rect class="apf-novelty" x="${fmt(x)}" y="${fmt(y + 3)}" width="${fmt(width)}" height="3"/>`;

  // An arrow head at the end of a path, pointing along its last segment.
  function head(points) {
    const [x2, y2] = points[points.length - 1];
    const [x1, y1] = points[points.length - 2];
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len;
    const uy = (y2 - y1) / len;
    const b = [x2 - ux * 7, y2 - uy * 7];
    const p = [[x2, y2], [b[0] - uy * 3.5, b[1] + ux * 3.5], [b[0] + uy * 3.5, b[1] - ux * 3.5]];
    return `<path class="apf-head" d="M${p.map(([x, y]) => `${fmt(x)} ${fmt(y)}`).join(" L")} Z"/>`;
  }
  const line = (points) => `<path class="apf-line" d="M${points.map(([x, y]) => `${fmt(x)} ${fmt(y)}`).join(" L")}"/>`;

  // The styles of both figures, scoped by the class of the figure (apf). Colours from the tokens
  // only; the yellow of the new disappears with the box Nouveauté of the page (.no-novelty).
  const Style = `<style>
.apf text{font-family:var(--font-body);font-size:12px;fill:var(--ink)}
.apf .apf-mono{font-family:var(--font-mono)}
.apf .apf-name{font-weight:600}
.apf .apf-role,.apf .apf-ph{fill:var(--muted)}
.apf .apf-ph{font-style:italic}
.apf .apf-view{fill:var(--uml-view)}
.apf .t-contract{--apf-accent:var(--uml-contract)}
.apf .t-snapshot{--apf-accent:var(--uml-snapshot)}
.apf .t-engine{--apf-accent:var(--uml-engine)}
.apf .t-panel{--apf-accent:var(--uml-panel)}
.apf .t-view{--apf-accent:var(--uml-view)}
.apf .t-application{--apf-accent:var(--uml-application)}
.apf .apf-box{fill:color-mix(in srgb,var(--apf-accent) 10%,var(--panel));stroke:var(--apf-accent);stroke-width:1.6}
.apf .apf-frame-box{fill:color-mix(in srgb,var(--apf-accent) 4%,var(--panel));stroke:var(--apf-accent);stroke-width:1.6}
.apf .is-later .apf-box,.apf .is-later .apf-frame-box{fill:var(--panel);stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 3;opacity:var(--faded-alpha)}
.apf .is-later text,.apf .is-later tspan{fill:var(--muted)}
.apf .is-later .apf-name{font-weight:400}
.apf .apf-piece{cursor:pointer}
.apf .apf-piece:focus{outline:none}
.apf .apf-piece:hover>.apf-box,.apf .apf-piece:focus-visible>.apf-box,.apf .apf-piece:hover>.apf-frame-box,.apf .apf-piece:focus-visible>.apf-frame-box{stroke-width:3}
.apf .apf-novelty{fill:var(--novelty)}
.no-novelty .apf .apf-novelty,.no-novelty .apf .apf-novelty-entry{display:none}
.apf .apf-line{fill:none;stroke:var(--muted);stroke-width:1.3}
.apf .apf-head{fill:var(--muted)}
.apf .apf-label{font-family:var(--font-mono);font-style:italic;paint-order:stroke;stroke:var(--panel);stroke-width:4px;stroke-linejoin:round}
.apf .apf-band{font-family:var(--font-mono);font-weight:600;letter-spacing:.06em;fill:var(--muted)}
.apf .apf-divider{stroke:var(--line);stroke-width:1.2;stroke-dasharray:2 4}
.apf .apf-minimum{pointer-events:none}
.apf .apf-minimum path{fill:none;stroke:var(--ink);stroke-width:1.3;stroke-linejoin:round}
.apf .apf-minimum.is-target path{stroke:var(--muted);stroke-dasharray:6 4}
.apf .apf-minimum text{font-style:italic;paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}
.apf .apf-minimum.is-target text{fill:var(--muted)}
.apf .apf-legend text{fill:var(--muted)}
.apf .apf-swatch-later{fill:var(--panel);stroke:var(--muted);stroke-width:1.2;stroke-dasharray:4 3}
.apf .apf-call{fill:color-mix(in srgb,var(--uml-contract) 12%,var(--panel));stroke:var(--uml-contract);stroke-width:1.6}
.apf .apf-deck{fill:var(--panel);stroke:var(--uml-contract);stroke-width:1.2}
.apf .apf-bracket{fill:none;stroke:var(--muted);stroke-width:1.2}
.apf .apf-bar{fill:var(--uml-contract)}
.apf .apf-head-text{font-weight:600}
.apf .apf-raised{fill:var(--muted);font-style:italic}
</style>`;

  // ---------------------------------------------------------------- the overview: layouts
  // A rect: [x, y, width, height]. The bus of snapshotReady: its trunk from the engine, then one
  // vertical line at x = at, and a branch to each receiver at its y, ending at x = to.
  // A label: [x, y, anchor] or {rotate: true, x, y}: along a vertical lane, read from bottom to top.
  const Wide = {
    width: 800, height: 344,
    bands: [["tests, sans Qt", 8, 18], ["fil du moteur", 180, 18], ["fil de l'interface", 420, 18]],
    dividers: [[166, 28, 166, 312], [412, 28, 412, 312]],
    rects: {
      check: [8, 52, 144, 38], modelTests: [8, 98, 144, 38],
      simulation: [180, 52, 144, 84], state: [180, 148, 144, 38],
      engine: [344, 36, 136, 200],
      window: [602, 30, 190, 220],
      settings: [608, 54, 178, 38], panel: [608, 100, 178, 38], view: [608, 158, 178, 38], plot: [608, 204, 178, 38],
      console: [608, 264, 178, 38],
    },
    minimum: { x0: 172, x1: 492, top: 28, bottom: 248, tab: { top: 256, x1: 796, bottom: 310 }, label: [184, 32] },
    arrows: {
      check: { path: [[152, 71], [180, 71]] },
      modelTests: { path: [[152, 117], [180, 117]] },
      // In the gap between the engine and the simulation: its name along the lane, read upwards.
      calls: { path: [[344, 133], [324, 133]], label: { rotate: true, x: 339, y: 103 } },
      commands: { path: [[608, 112], [480, 112]], label: [486, 108] },
      parameters: { path: [[608, 73], [480, 73]], then: [[344, 73], [324, 73]], label: [486, 69] },
      framePainted: { path: [[764, 158], [764, 138]], label: [758, 152, "end"] },
      shutdown: { path: [[602, 44], [480, 44]], label: [486, 40] },
    },
    bus: { trunk: [[480, 177], [588, 177]], label: [486, 173], at: 588, to: 608, branches: { panel: 128, view: 177, plot: 223, console: 283 } },
    legend: { rows: [[8, 334]], gap: 26 },
  };
  const Narrow = {
    width: 312, height: 660,
    bands: [["tests, sans Qt", 8, 14], ["fil du moteur", 8, 90], ["fil de l'interface", 8, 223]],
    dividers: [[8, 74, 304, 74], [8, 207, 304, 207]],
    rects: {
      check: [8, 22, 144, 38], modelTests: [160, 22, 144, 38],
      state: [8, 112, 110, 38], simulation: [126, 112, 178, 38],
      engine: [154, 188, 150, 38],
      console: [40, 262, 178, 38],
      window: [8, 354, 296, 222],
      settings: [40, 378, 178, 38], panel: [40, 424, 178, 38], view: [40, 482, 178, 38], plot: [40, 528, 178, 38],
    },
    minimum: { x0: 3, x1: 309, top: 100, bottom: 238, tab: { top: 238, x1: 309, bottom: 310 }, label: [12, 104] },
    arrows: {
      check: { path: [[146, 60], [146, 112]] },
      modelTests: { path: [[232, 60], [232, 112]] },
      calls: { path: [[200, 188], [200, 150]], label: [206, 173] },
      commands: { path: [[218, 434], [262, 434], [262, 226]], label: { rotate: true, x: 275, y: 290 } },
      parameters: { path: [[218, 397], [240, 397], [240, 226]], then: [[290, 188], [290, 150]], label: { rotate: true, x: 253, y: 290 } },
      framePainted: { path: [[200, 482], [200, 462]], label: [194, 476, "end"] },
      shutdown: { path: [[284, 354], [284, 226]], label: { rotate: true, x: 297, y: 290 } },
    },
    bus: { trunk: [[166, 226], [166, 250], [18, 250]], label: [40, 246], at: 18, to: 40, branches: { console: 281, panel: 452, view: 501, plot: 547 } },
    legend: { rows: [[8, 600], [8, 618], [8, 636], [8, 654]] },
  };
  const Sizes = { wide: { width: Wide.width, height: Wide.height }, narrow: { width: Narrow.width, height: Narrow.height } };
  // The wide figure at its own size needs its width; below it, the narrow one, at its own size too.
  const isNarrow = (availableWidth) => availableWidth < Wide.width;

  // ---------------------------------------------------------------- the overview: the states
  // The status of a piece at a step (1 to 10): "new" (added at this step), "added", "later", or
  // null once removed (the console, from step 5).
  function statusOf(piece, step) {
    if (piece.until && step >= piece.until) return null;
    if (piece.step === step) return "new";
    return piece.step < step ? "added" : "later";
  }
  const isIn = (status) => status === "new" || status === "added";
  // The receivers of an arrow present at a step; an arrow is drawn when its source and at least one
  // receiver are in (all of them, but for the bus), and its own step has come.
  function arrowAt(arrow, step) {
    if (arrow.step && step < arrow.step) return null;
    if (!isIn(statusOf(PieceOf[arrow.from], step))) return null;
    const to = arrow.to.filter((id) => isIn(statusOf(PieceOf[id], step)));
    if (arrow.bus ? !to.length : to.length !== arrow.to.length) return null;
    return to;
  }
  // The first step at which an arrow is drawn.
  const firstStepOf = (arrow) => [...Array(10).keys()].map((i) => i + 1).find((s) => arrowAt(arrow, s));

  // ---------------------------------------------------------------- the overview: the drawing
  function pieceSvg(piece, status, L, step) {
    const [x, y, w, h] = L.rects[piece.id];
    const cls = `apf-piece t-${piece.theme} ${status === "later" ? "is-later" : status === "new" ? "is-added is-new" : "is-added"}`;
    const when = piece.until ? `Ajoutée à l'étape ${piece.step}, retirée à l'étape ${piece.until}.` : `Ajoutée à l'étape ${piece.step}.`;
    const label = `${piece.name}, ${piece.role.replace(/`/g, "")}. ${when}`;
    const out = [`<g class="${cls}" data-piece="${piece.id}" data-step="${piece.step}" role="button" tabindex="0" aria-label="${esc(label)}">`,
      `<title>${esc(`${piece.tip} ${when}`)}</title>`];
    const name = spansOf(piece.name, piece.code);
    const nameW = widthOf(name, true);
    if (piece.kind === "frame") {
      out.push(`<rect class="apf-frame-box" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/>`);
      const ty = y + 17;
      // One text: the name, then its role, so that the space between them holds.
      out.push(textEl([...name.map((s) => ({ ...s, cls: "apf-name" })), { t: ` · ${piece.role}`, mono: false, cls: "apf-role" }], x + 10, ty));
      if (status === "new") out.push(underline(x + 10, ty, nameW));
    } else {
      out.push(`<rect class="apf-box" x="${x}" y="${y}" width="${w}" height="${h}" rx="5"/>`);
      const cx = x + w / 2;
      const ny = y + h / 2 - 4;
      out.push(textEl(name, cx, ny, "apf-name", "middle"));
      const role = spansOf(piece.role).map((s) => (piece.base && s.mono && status !== "later" ? { ...s, cls: "apf-view" } : s));
      out.push(textEl(role, cx, ny + 17, "apf-role", "middle"));
      if (status === "new") out.push(underline(cx - nameW / 2, ny, nameW));
    }
    out.push("</g>");
    return out.join("");
  }

  function labelSvg(spec, text, isNew) {
    const spans = spansOf(text, true);
    const w = widthOf(spans);
    if (!Array.isArray(spec)) {
      // Along a vertical lane, read upwards: the text centred on (x, y), its baseline at x.
      const inner = textEl(spans, 0, 0, "apf-label", "middle") + (isNew ? underline(-w / 2, 0, w) : "");
      return `<g transform="translate(${fmt(spec.x)} ${fmt(spec.y)}) rotate(-90)">${inner}</g>`;
    }
    const [x, y, anchor = "start"] = spec;
    const left = anchor === "end" ? x - w : anchor === "middle" ? x - w / 2 : x;
    return textEl(spans, x, y, "apf-label", anchor) + (isNew ? underline(left, y, w) : "");
  }

  function arrowSvg(arrow, to, L, step) {
    const isNew = firstStepOf(arrow) === step;
    const attrs = `class="apf-arrow${isNew ? " is-new" : ""}" data-arrow="${arrow.id}" data-from="${arrow.from}" data-to="${to.join(" ")}"`;
    const out = [`<g ${attrs}>`];
    if (arrow.tip) out.push(`<title>${esc(arrow.tip)}</title>`);
    if (arrow.bus) {
      const B = L.bus;
      const end = B.trunk[B.trunk.length - 1];
      const ys = [end[1], ...to.map((id) => B.branches[id])];
      out.push(line(B.trunk));
      out.push(line([[B.at, Math.min(...ys)], [B.at, Math.max(...ys)]]));
      for (const id of to) {
        const branch = [[B.at, B.branches[id]], [B.to, B.branches[id]]];
        out.push(line(branch), head(branch));
      }
      out.push(labelSvg(B.label, arrow.label, isNew));
    } else {
      const A = L.arrows[arrow.id];
      out.push(line(A.path), head(A.path));
      if (A.then) out.push(line(A.then), head(A.then));
      if (arrow.label) out.push(labelSvg(A.label, arrow.label, isNew));
    }
    out.push("</g>");
    return out.join("");
  }

  // The frame of the minimum that runs: the simulation, the engine and the console. The target,
  // dashed, at steps 1 and 2; drawn in full from step 3, when the minimum runs.
  function minimumSvg(L, step) {
    const M = L.minimum;
    const withConsole = statusOf(PieceOf.console, step) !== null;
    const d = withConsole
      ? `M${M.x0} ${M.top} H${M.x1} V${M.tab.top} H${M.tab.x1} V${M.tab.bottom} H${M.x0} Z`
      : `M${M.x0} ${M.top} H${M.x1} V${M.bottom} H${M.x0} Z`;
    const status = step < 3 ? "is-target" : step === 3 ? "is-added is-new" : "is-added";
    const text = "le minimum qui tourne";
    const [lx, ly] = M.label;
    return `<g class="apf-minimum ${status}" data-frame="minimum"><path d="${d}"/>` +
      textEl(spansOf(text), lx, ly) + (step === 3 ? underline(lx, ly, sansWidth(text)) : "") + "</g>";
  }

  function legendSvg(L) {
    const entries = [
      ["written", "ce qui s'écrit"],
      ["provided", "ce qui est fourni, dans la couleur de sa partie"],
      ["later", "à venir"],
      ["new", "ajouté à cette étape"],
    ];
    const out = ['<g class="apf-legend">'];
    let [x, y] = L.legend.rows[0];
    entries.forEach(([key, text], i) => {
      if (L.legend.rows.length > 1) [x, y] = L.legend.rows[i];
      const sy = y - 10;
      const g = [];
      if (key === "written") g.push(`<rect class="apf-box t-application" x="${x}" y="${sy}" width="18" height="12" rx="2"/>`);
      if (key === "provided") {
        ["contract", "engine", "panel"].forEach((t, k) => g.push(`<rect class="apf-box t-${t}" x="${x + k * 7}" y="${sy}" width="6" height="12" rx="1"/>`));
      }
      if (key === "later") g.push(`<rect class="apf-swatch-later" x="${x}" y="${sy}" width="18" height="12" rx="2"/>`);
      if (key === "new") g.push(`<rect class="apf-novelty" x="${x}" y="${y}" width="18" height="3"/>`);
      g.push(textEl(spansOf(text), x + 26, y));
      out.push(`<g class="apf-legend-entry${key === "new" ? " apf-novelty-entry" : ""}" data-entry="${key}">${g.join("")}</g>`);
      x += 26 + sansWidth(text) + (L.legend.gap || 0);
    });
    out.push("</g>");
    return out.join("");
  }

  function svgRoot(cls, width, height, label, body, role = "img") {
    const svg = `<svg class="apf ${cls}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" ` +
      `style="max-width:100%;height:auto" role="${role}" aria-label="${esc(label)}">${Style}${body}</svg>`;
    return { svg, width, height, toString: () => svg };
  }

  // The overview at a step (stepIndex from 0 to 9). Returns {svg, width, height}, a string by
  // toString(). Each piece is a button: data-step is the step, from 1, that adds it.
  function overviewSvg(stepIndex, options = {}) {
    const L = options.narrow ? Narrow : Wide;
    const step = Math.max(0, Math.min(9, stepIndex | 0)) + 1;
    const body = [];
    for (const [text, x, y] of L.bands) body.push(textEl([{ t: text.toUpperCase(), mono: false }], x, y, "apf-band"));
    for (const [x1, y1, x2, y2] of L.dividers) body.push(`<line class="apf-divider" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`);
    body.push(minimumSvg(L, step));
    const status = Object.fromEntries(Pieces.map((p) => [p.id, statusOf(p, step)]));
    body.push(pieceSvg(PieceOf.window, status.window, L, step));
    for (const arrow of Arrows) {
      const to = arrowAt(arrow, step);
      if (to) body.push(arrowSvg(arrow, to, L, step));
    }
    for (const piece of Pieces) if (piece.kind !== "frame" && status[piece.id]) body.push(pieceSvg(piece, status[piece.id], L, step));
    body.push(legendSvg(L));
    return svgRoot(`apf-overview${options.narrow ? " is-narrow" : ""}`, L.width, L.height,
      `Vue d'ensemble à l'étape ${step} : les pièces ajoutées, la pièce de l'étape soulignée, les pièces à venir en pointillé.`,
      body.join(""), "group");
  }

  // ---------------------------------------------------------------- the route of checkSimulation()
  // The entries, in the order checkSimulation runs them (core/simulation_check.py): its helpers
  // inlined, in the order of their calls. `dt` and `finished` are properties, read; the other entries
  // are calls. `finished` is read after the first reset() (C) and after the second (E), by
  // _finishedProblem(); the loop of step(), _advance(), reads it too, before each turn, and stops if
  // it is true (T-380): those reads are not drawn. steps=5 by default. G runs only for a simulation
  // with parameters whose steps went through; H only with `changes`. After an exception in B to E,
  // a simulation with parameters gets them back by _restore(), parameters() then reset(): that branch
  // is not drawn (T-677).
  const CheckCalls = [
    { name: "parameters()", count: 1, group: "A" },
    { name: "dt", count: 1, group: "B" },
    { name: "reset()", count: 1, group: "C" },
    { name: "frozenState()", count: 1, group: "C" },
    { name: "frozenState()", count: 1, group: "C" },
    { name: "finished", count: 1, group: "C" },
    { name: "step()", count: 5, group: "D" },
    { name: "frozenState()", count: 1, group: "D" },
    { name: "reset()", count: 1, group: "E" },
    { name: "frozenState()", count: 1, group: "E" },
    { name: "finished", count: 1, group: "E" },
    { name: "engineConfig()", count: 1, group: "F" },
    { name: "reset()", count: 1, group: "G" },
    { name: "parameters()", count: 1, group: "G" },
    { name: "step()", count: 5, group: "G" },
    { name: "parameters()", count: 1, group: "G" },
    { name: "parameters()", count: 1, group: "G" },
    { name: "reset()", count: 1, group: "G" },
    { name: "reset()", count: 1, group: "H" },
    { name: "step()", count: 5, group: "H" },
    { name: "frozenState()", count: 1, group: "H" },
    { name: "parameters()", count: 1, group: "H" },
    { name: "reset()", count: 1, group: "H" },
  ];
  // The thirteen rules of the docstring of checkSimulation, in its order.
  const CheckRules = [
    { n: 1, text: "`dt` est un nombre réel fini, strictement positif" },
    { n: 2, text: "`frozenState()` ne modifie pas la simulation : deux appels de suite donnent le même état" },
    { n: 3, text: "l'état figé l'est vraiment : `@dataclass(frozen=True)`, ses tableaux en lecture seule, copiés" },
    { n: 4, text: "l'état figé ne change pas quand la simulation avance" },
    { n: 5, text: "`step()` fait évoluer l'état" },
    { n: 6, text: "`reset()` restaure l'état initial" },
    { n: 7, text: "`finished` est un booléen, faux après `reset()`" },
    { n: 8, text: "`parameters()` rend `None` ou une classe de données figée, dont chaque champ a un défaut" },
    { n: 9, text: "chaque paramètre a un nom en camelCase, une annotation permise et une valeur de ce type exact ; sa seule métadonnée, `\"reset\"`, vaut `True`" },
    { n: 10, text: "les paramètres reviennent égaux d'un aller-retour par un fichier JSON" },
    { n: 11, text: "`engineConfig()` rend un `EngineConfig` qui ne règle que la vitesse et le tic" },
    { n: 12, text: "`reset()` et `step()` gardent les paramètres" },
    { n: 13, text: "après un changement des paramètres, `reset()` donne l'état d'une simulation neuve construite avec eux" },
  ];
  // The messages, written as in the source (the f-strings without their prefix, the pieces of a
  // string split over several lines joined); the fields are shown as ‹…›, but for {done}, the steps
  // done (5 by default, for a simulation that does not finish), and for {prefix}, the text it holds.
  const Fields = {
    "{type(error).__name__}": "‹exception›", "{error}": "‹message›", "{dt!r}": "‹valeur de dt›",
    "{type(frozen).__name__}": "‹classe›", "{name}": "‹tableau›", "{done}": "5", "{finished!r}": "‹valeur de finished›",
    "{type(parameters).__name__}": "‹classe›", "{name!r}": "‹champ›", "{annotation}": "‹annotation›",
    "{key!r}": "‹clé›", "{value!r}": "‹valeur›", "{type(value).__name__}": "‹type›", "{_annotationName(hint)}": "‹annotation›",
    "{prefix}": "the parameters do not survive a round trip through a JSON file", "{parameters!r}": "‹paramètres›",
    "{back!r}": "‹paramètres relus›", "{type(config).__name__}": "‹classe›", "{' and '.join(ignored)}": "‹champs ignorés›",
    "{changes!r}": "‹changements›", "{simulationType.__name__}": "‹classe›",
  };
  // The fields that are not placeholders: their text is that of the code.
  const Literal = new Set(["{done}", "{prefix}"]);
  // The message of a value that does not hold the type of its annotation: written in
  // simulation_contract._parameterTypeProblems, which checkSimulation calls (rule 9); a float given
  // as an int adds ": write ‹valeur›.0".
  const TypeProblem = "parameter {name!r} holds {value!r}, a {type(value).__name__}, but is annotated {_annotationName(hint)}";
  // A row without messages (again: true) says that its rule is checked once more, with the messages
  // given above; in C, a problem of rule 7 stops the checks that need steps, as an exception does.
  // fields: the fields of the row that mean something else ({name}, a class of parameters in A).
  // raised: the text of the exception that stops a part of the check, by group (Stops).
  const Stops = {
    A: "une exception levée : ce message ; les règles 8 à 10, 12 et 13 s'arrêtent là, les autres continuent",
    B: "une exception levée : ce message ; les règles qui demandent des pas s'arrêtent là",
    C: "une exception levée : ce message ; les règles qui demandent des pas s'arrêtent là",
    D: "une exception levée : ce message ; les règles qui demandent des pas s'arrêtent là",
    E: "une exception levée : ce message ; les règles qui demandent des pas s'arrêtent là",
    F: "une exception levée : ce message ; les autres règles continuent",
    G: "une exception levée : ce message ; les paramètres de départ sont rétablis, la vérification continue",
    H: "une exception levée : ce message ; les paramètres de départ sont rétablis",
  };
  const CheckGroups = [
    { key: "A", title: "au début, la lecture de `parameters()` ; ses messages suivent, dans la liste rendue, ceux de B à E", rows: [
      { rule: 8, fields: { "{name}": "‹classe›" }, messages: [
        "parameters() must return None or a frozen dataclass, got {type(parameters).__name__}",
        "{name} must be declared with @dataclass(frozen=True)",
        "{name}() raised {type(error).__name__}: {error}: every parameter needs a default, accepted by __post_init__",
      ] },
      { rule: 9, fields: { "{name}": "‹classe›" }, messages: [
        "the annotations of {name} cannot be read: {type(error).__name__}: {error}",
        "parameter {name!r} looks like a constant: declare it as ClassVar, or name it in camelCase",
        "parameter {name!r} must be named in camelCase, like maxSpeed",
        "parameter {name!r} is annotated {annotation}: a parameter is a bool, an int, a float, a str, an Enum or a tuple of them",
        "parameter {name!r}: unknown metadata key {key!r}, the only key is \\\"reset\\\"",
        "parameter {name!r}: the metadata \\\"reset\\\" must be True, got {value!r}",
        TypeProblem,
      ] },
      { rule: 10, messages: [
        "{prefix}: {type(error).__name__}: {error}",
        "{prefix}: {parameters!r} came back as {back!r}",
      ] },
      { raised: true, messages: ["parameters() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "B", title: "après la lecture de `dt`", rows: [
      { rule: 1, messages: ["dt must be a positive finite number of seconds, got {dt!r}"] },
      { raised: true, messages: ["reading dt raised {type(error).__name__}: {error}"] },
    ] },
    { key: "C", title: "après `reset()`, deux `frozenState()` et la lecture de `finished`", rows: [
      { rule: 2, messages: ["two frozenState() calls in a row differ: frozenState() must not change the simulation"] },
      { rule: 3, messages: [
        "frozenState() should return a frozen dataclass, got {type(frozen).__name__}",
        "{type(frozen).__name__} must be declared with @dataclass(frozen=True)",
        "array {name} of the frozen state is writable: use frozenCopy()",
      ] },
      { rule: 7, stops: true, messages: [
        "reading finished raised {type(error).__name__}: {error}",
        "finished must be a boolean, got {finished!r}",
        "finished is true after reset(): reset() must make the simulation unfinished",
      ] },
      { raised: true, messages: ["reset() or frozenState() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "D", title: "après cinq `step()`, moins si `finished` devient vraie, et un `frozenState()`", rows: [
      { rule: 4, messages: ["a frozen state changed after step(): it must be a copy, not a view of the live state"] },
      { rule: 5, messages: ["the frozen state did not change after {done} steps: does step() update the state?"] },
      { rule: 3, more: "chaque `frozenState()` copie ses tableaux", messages: ["two frozen states share memory: each frozenState() must copy its arrays"] },
      { raised: true, messages: ["step() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "E", title: "après `reset()`, un `frozenState()` et la lecture de `finished`", rows: [
      { rule: 6, messages: ["reset() did not restore the initial state"] },
      { rule: 7, again: true, messages: [] },
      { raised: true, messages: ["reset() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "F", title: "après `engineConfig()`", rows: [
      { rule: 11, messages: [
        "engineConfig() must return an EngineConfig, got {type(config).__name__}",
        "engineConfig() sets {' and '.join(ignored)}, which the engine ignores: a simulation proposes only speed and tickPeriod",
      ] },
      { raised: true, messages: ["engineConfig() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "G", title: "avec des paramètres, si les pas de D ont pu se faire : `reset()`, `parameters()`, cinq `step()`, `parameters()` ; puis les paramètres de départ rétablis et `reset()`", rows: [
      { rule: 12, messages: ["parameters() changed during reset() or step(): only the engine changes the parameters"] },
      { raised: true, messages: ["reset() or step() raised {type(error).__name__}: {error}"] },
    ] },
    { key: "H", title: "avec `changes` seulement : les changements appliqués comme le moteur, `reset()`, cinq `step()` et un `frozenState()` ; les paramètres de départ rétablis ; puis une simulation neuve, construite avec les changements et avancée d'autant de pas", rows: [
      { rule: 13, messages: [
        "changes were given, but the simulation declares no parameters",
        "changes {changes!r} are refused: {error}",
        "a new {simulationType.__name__} cannot be built from its parameters alone: {type(error).__name__}: {error}",
        "a new {simulationType.__name__} built with the changes {changes!r} raised {type(error).__name__}: {error}",
        "after the changes {changes!r}, reset() and {done} steps do not give the state of a new {simulationType.__name__} built with these parameters: does the simulation keep a copy of a parameter?",
      ] },
      { raised: true, messages: ["after the changes {changes!r}, reset() or step() raised {type(error).__name__}: {error}"] },
    ] },
  ];
  // The order of the list returned: the rules of the state (B to E), then those of the parameters
  // (A), then F, G and H.
  const ListOrder = ["B", "C", "D", "E", "A", "F", "G", "H"];
  const CheckMessages = CheckGroups.flatMap((g) => g.rows.flatMap((r) => r.messages));
  // The fields of each message: those of its row over the common ones.
  const FieldsOf = new Map(CheckGroups.flatMap((g) => g.rows.flatMap((r) => r.messages.map((m) => [m, { ...Fields, ...(r.fields || {}) }]))));
  // A message as the reader sees it: the fields replaced, as spans; \" read as ".
  function messageSpans(template) {
    const fields = FieldsOf.get(template) || Fields;
    return template.replace(/\\"/g, "\"").split(/(\{[^}]+\})/).filter(Boolean)
      .map((t) => (fields[t] ? { t: fields[t], mono: true, ph: !Literal.has(t) } : { t, mono: true }));
  }
  const displayed = (template) => messageSpans(template).map((s) => s.t).join("");
  const ruleText = (group, row) => (row.raised ? Stops[group.key]
    : row.more ? `règle 3, suite · ${row.more}`
      : row.again ? `règle ${row.rule}, de nouveau · les mêmes messages qu'en C, ajoutés à la liste`
        : `règle ${row.rule} · ${CheckRules[row.rule - 1].text}${row.stops ? " ; un écart arrête ici les règles qui demandent des pas" : ""}`);

  // The entries on three rows at a desk, nine on a phone; a group may run over two rows (T-677).
  const CheckWide = { width: 800, pad: 8, box: 4, gap: 20, rows: [[0, 8], [8, 16], [16, 23]], ruleX: 24, ruleW: 196, msgX: 236, msgW: 556 };
  const CheckNarrow = { width: 312, pad: 6, box: 5, gap: 7, rows: [[0, 2], [2, 5], [5, 8], [8, 11], [11, 12], [12, 15], [15, 18], [18, 21], [21, 23]], ruleX: 8, ruleW: 296, msgX: 18, msgW: 290 };
  const LineH = 16;

  // The route of checkSimulation(): the entries in a band, each group of entries bracketed and named
  // by a letter, then, group by group, the rules checked there and the exact messages. Returns {svg,
  // width, height}, a string by toString().
  function checkSvg(options = {}) {
    const C = options.narrow ? CheckNarrow : CheckWide;
    const body = [];
    let y = 18;
    const title = "checkSimulation(simulation, steps=5, changes=None) -> list[str]";
    if (options.narrow) {
      const indent = C.pad + monoWidth("checkSimulation(");
      body.push(textEl(spansOf("checkSimulation(simulation,", true), C.pad, y, "apf-name"));
      y += LineH;
      body.push(textEl(spansOf("steps=5, changes=None)", true), indent, y, "apf-name"));
      y += LineH;
      body.push(textEl(spansOf("-> list[str]", true), indent, y, "apf-name"));
    } else body.push(textEl(spansOf(title, true), C.pad, y, "apf-name"));
    y += 12;
    // The band: one box per entry; step() five times, as a deck of cards. A group may run over two
    // rows: each row brackets its own part of it, under the letter of the group.
    for (const [first, last] of C.rows) {
      const groupSpan = {};
      const top = y + 18;
      let x = C.pad;
      for (let i = first; i < last; i += 1) {
        const call = CheckCalls[i];
        const w = Math.max(32, monoWidth(call.name) + 2 * C.box);
        const deck = call.count > 1 ? 6 : 0;
        if (deck) {
          body.push(`<rect class="apf-deck" x="${fmt(x + 6)}" y="${top - 6}" width="${fmt(w)}" height="32" rx="4"/>`);
          body.push(`<rect class="apf-deck" x="${fmt(x + 3)}" y="${top - 3}" width="${fmt(w)}" height="32" rx="4"/>`);
          body.push(textEl(spansOf(`× ${call.count}`, true), x + 6 + w, top - 10, "apf-role", "end"));
        }
        body.push(`<g class="apf-call-entry" data-call="${i + 1}" data-name="${esc(call.name)}" data-count="${call.count}" data-group="${call.group}">` +
          `<rect class="apf-call" x="${fmt(x)}" y="${top}" width="${fmt(w)}" height="32" rx="4"/>` +
          textEl(spansOf(call.name, true), x + w / 2, top + 20, "", "middle") + "</g>");
        const span = groupSpan[call.group] || (groupSpan[call.group] = { x0: x, x1: x + w, top });
        span.x1 = x + w + deck;
        if (!options.narrow && i < last - 1) {
          const arrow = [[x + w + deck + 4, top + 16], [x + w + C.gap - 3, top + 16]];
          body.push(line(arrow), head(arrow));
        }
        x += w + deck + C.gap;
      }
      // The brackets under the band, a letter under each.
      const by = top + 38;
      for (const [key, s] of Object.entries(groupSpan)) {
        body.push(`<path class="apf-bracket" d="M${fmt(s.x0)} ${by} V${by + 6} H${fmt(s.x1)} V${by}"/>`);
        body.push(textEl([{ t: key, mono: false }], (s.x0 + s.x1) / 2, by + 22, "apf-head-text", "middle"));
      }
      y = by + 30 + (options.narrow && first === 0 ? 10 : 0);
    }
    y += options.narrow ? 16 : 8;
    // The groups: what is checked after each one, and the messages it returns.
    for (const g of CheckGroups) {
      // The title of a group, on as many lines as the width needs.
      const head = wrap(spansOf(`${g.key} · ${g.title}`), C.width - 2 * C.pad - 16);
      head.forEach((l, k) => body.push(textEl(l, C.pad, y + k * LineH, "apf-head-text")));
      y += head.length * LineH + 4;
      for (const row of g.rows) {
        const rule = wrap(spansOf(ruleText(g, row)), C.ruleW);
        const msgs = row.messages.map((m) => wrap(messageSpans(m), C.msgW));
        const ruleCls = row.raised ? "apf-raised" : "";
        const start = y;
        rule.forEach((l, k) => body.push(textEl(l, C.ruleX, start + k * LineH, ruleCls)));
        let my = options.narrow ? start + rule.length * LineH + 2 : start;
        const msgTop = my;
        for (const m of msgs) {
          m.forEach((l, k) => body.push(textEl(l, C.msgX, my + k * LineH)));
          my += m.length * LineH;
        }
        if (msgs.length) body.push(`<rect class="apf-bar" x="${C.msgX - 7}" y="${msgTop - 11}" width="2" height="${my - msgTop}"/>`);
        y = Math.max(start + rule.length * LineH, my) + 6;
      }
      y += 8;
    }
    const result = wrap(spansOf("Rendu : la liste de ces messages, ceux de B à E, puis ceux de A, F, G et H, chacun dans l'ordre de son groupe ; `[]` si aucune règle n'est enfreinte. ‹…› : la valeur ou le nom réels. Un réel donné comme un entier ajoute au message de la règle 9 « : write ‹valeur›.0 »."), C.width - 2 * C.pad);
    result.forEach((l, k) => body.push(textEl(l, C.pad, y + k * LineH)));
    y += (result.length - 1) * LineH + 10;
    return svgRoot(`apf-check${options.narrow ? " is-narrow" : ""}`, C.width, Math.ceil(y),
      "Le parcours de checkSimulation() : ses appels dans l'ordre, les règles vérifiées après chaque groupe, et les messages exacts qu'elle rend.",
      body.join(""));
  }

  return {
    Pieces, Arrows, Sizes, isNarrow, statusOf, arrowAt, firstStepOf, overviewSvg,
    CheckCalls, CheckRules, CheckGroups, CheckMessages, Fields, TypeProblem, ListOrder, displayed, checkSvg,
    Layouts: { Wide, Narrow }, monoWidth, sansWidth,
  };
}));
