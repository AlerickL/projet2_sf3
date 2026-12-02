/*
 * The vignettes of the home screen (T-241): one small SVG per tool, drawn with the tokens of the page
 * only, so that both themes hold. Each one is taken from the real figures of its tool, simplified to
 * its size, never invented:
 *   - methodSvg, the method: the diagram of the steps (method_figures.js, flowchartSvg) in small, three
 *     rows, « L'essentiel » (steps 1 to 5), « Pour compléter » (6 to 10), then « Dans Simulab » (11,
 *     T-348); a node is a step, its
 *     number, its short title, a stripe in the colour of the part of the piece it adds (the colours of
 *     the UML, as the diagram's legend says). The « + » of the implementation pages and the summary
 *     are left out at this size.
 *   - umlSvg, the reference: the class Simulation in full under ABC, drawn by uml.js itself
 *     (sectionSvg), as in its section « Le contrat et l'instantané ».
 *   - problemsSvg, the route by problems: the chronogram of its step 3, « La fenêtre gèle », in small:
 *     the lane of the interface thread taken by the steps of the naive loop, in the colour of the
 *     steps, and three clicks that wait in the queue without end.
 *   - layersSvg, the route by layers: its five layers stacked, the first at the bottom, since each
 *     one depends only on the previous ones; their two groups on the right, as in the map of the
 *     route (RouteC.Layers).
 *   - cadencesSvg, the laboratory of the rates (T-353): its four rails in small, 100 ms of its
 *     situation 1 computed by the model (timing.js, vignetteMarks): the ticks and their steps, the
 *     snapshots delivered (a thin block of reception, as in the chronograms), the images drawn
 *     (hatched), the refreshes of the screen and the step of the image each one shows, in grey when
 *     it repeats. The triangles of the ticks sit inside their rail, never under a tab.
 *   - situationSvg, the cards of « Que se passe-t-il si… » in the laboratory (T-362): the same four
 *     rails, smaller, without texts, for the marks of each situation (timing.js, vignetteMarks).
 * The texts come from the tools when they are loaded (Method.Pages, RouteC.Layers); otherwise from
 * the tables below. Every text is at 11 px at least. The vignettes are decorative (aria-hidden): the
 * card that holds one says what the tool is.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(null);
  else root.HomeFigures = factory(root);
}(typeof self !== "undefined" ? self : this, function (browser) {
  "use strict";

  // The modules of the tools: the globals of the page, or required under node.
  const need = (name, file) => {
    if (browser) return browser[name] || null;
    try {
      return require(file);
    } catch (error) {
      return null;
    }
  };

  const esc = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const fmt = (n) => String(Math.round(n * 10) / 10);

  // The common frame of a vignette: its width, its height, its own style, its body.
  function svgRoot(kind, width, height, body) {
    return `<svg class="hf hf-${kind}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${fmt(width)} ${fmt(height)}" width="${fmt(width)}" ` +
      `height="${fmt(height)}" aria-hidden="true" focusable="false">${Style}${body}</svg>`;
  }

  const Style = `<style>
.hf text{font-family:var(--font-body);font-size:12px;fill:var(--ink)}
.hf .hf-mono{font-family:var(--font-mono)}
.hf .hf-band{font-family:var(--font-mono);font-size:11px;font-weight:600;letter-spacing:.06em;fill:var(--muted)}
.hf .hf-num{font-family:var(--font-mono);font-size:11px;font-weight:600}
.hf .hf-num-wide{letter-spacing:-.08em}
.hf .hf-box{fill:var(--panel);stroke:var(--muted);stroke-width:1.2}
.hf .hf-dot{fill:none;stroke:var(--muted);stroke-width:1}
.hf .hf-line{fill:none;stroke:var(--muted);stroke-width:1.2}
.hf .hf-head{fill:var(--muted)}
.hf .t-contract{fill:var(--uml-contract)}
.hf .t-snapshot{fill:var(--uml-snapshot)}
.hf .t-engine{fill:var(--uml-engine)}
.hf .t-panel{fill:var(--uml-panel)}
.hf .t-simulab{fill:var(--uml-simulab)}
.hf .t-view{fill:var(--uml-view)}
.hf .t-application{fill:var(--uml-application)}
.hf .t-none{fill:var(--line)}
.hf .hf-lane{fill:color-mix(in srgb,var(--gui) 8%,var(--panel));stroke:color-mix(in srgb,var(--gui) 35%,var(--line));stroke-width:1}
.hf .hf-lane-title{fill:var(--gui);font-size:11px;font-weight:600}
.hf .hf-lane-tab{fill:color-mix(in srgb,var(--gui) 14%,var(--panel))}
.hf .hf-step{fill:var(--engine)}
.hf .hf-step-num{font-family:var(--font-mono);font-size:11px;fill:var(--panel)}
.hf .hf-click{fill:var(--panel);stroke:var(--gui-act);stroke-width:1.4}
.hf .hf-wait{fill:none;stroke:var(--gui-act);stroke-width:1.4;stroke-dasharray:3 2}
.hf .hf-axis{fill:none;stroke:var(--muted);stroke-width:1}
.hf .hf-note{font-family:var(--font-mono);font-size:11px;fill:var(--muted)}
.hf .hf-layer{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.hf .hf-layer-title{font-weight:600}
.hf .hf-rail{fill:var(--panel);stroke:var(--line);stroke-width:1}
.hf .hf-rail-engine{fill:color-mix(in srgb,var(--engine) 6%,var(--panel));stroke:color-mix(in srgb,var(--engine) 30%,var(--panel))}
.hf .hf-rail-gui-in{fill:color-mix(in srgb,var(--gui-in) 6%,var(--panel));stroke:color-mix(in srgb,var(--gui-in) 30%,var(--panel))}
.hf .hf-rail-gui{fill:color-mix(in srgb,var(--gui) 6%,var(--panel));stroke:color-mix(in srgb,var(--gui) 30%,var(--panel))}
.hf .hf-tab{fill:var(--bg)}
.hf .hf-tick{fill:var(--engine)}
.hf .hf-slot{fill:var(--gui-in)}
.hf .hf-paint{fill:var(--gui-soft);stroke:var(--gui);stroke-width:1}
.hf .hf-hatch{fill:none;stroke:var(--gui);stroke-width:1;opacity:.55}
.hf .hf-comb{fill:none;stroke:var(--annot);stroke-width:1}
.hf .hf-shown{font-family:var(--font-mono);font-size:11px;fill:color-mix(in srgb,var(--box) 70%,var(--ink))}
.hf .hf-shown-repeat{fill:var(--muted)}
.hf .hf-new{fill:color-mix(in srgb,var(--box) 70%,var(--ink))}
.hf .hf-repeat{fill:none;stroke:var(--muted);stroke-width:1}
</style>`;

  // A small arrow head at (x, y), pointing right or down.
  const head = (x, y, dir = "r") => (dir === "r"
    ? `<path class="hf-head" d="M${fmt(x)} ${fmt(y)} l-6 -3.5 v7 Z"/>`
    : `<path class="hf-head" d="M${fmt(x)} ${fmt(y)} l-3.5 -6 h7 Z"/>`);

  // ---------------------------------------------------------------- the method
  // The steps when method.js is not loaded: the short title and the part of the piece of each step
  // (method_figures.js, Fallback).
  const MethodFallback = [
    null,
    ["Sujet", null], ["Simulation", "application"], ["Tourner", "engine"], ["Panneau", "panel"], ["Dessin", "application"],
    ["Régler", "engine"], ["Courbe", "application"], ["Erreurs", "application"], ["Vérifier", "application"], ["Configurer", "application"],
    ["Simulab", "simulab"],
  ];
  const MethodRows = [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11]];
  const MethodRowNames = ["L'ESSENTIEL", "POUR COMPLÉTER", "DANS SIMULAB"];

  // Step n: its short title and the part of the first piece it adds, from method_figures.js when it
  // is loaded (it reads Method.Pages), else from the table above.
  function methodStep(n) {
    const figures = need("MethodFigures", "./method_figures.js");
    if (figures && figures.pageOf) {
      const method = need("Method", "./method.js");
      const page = figures.pageOf(n, method && method.Pages ? { pages: method.Pages } : {});
      return { short: page.short, theme: page.piece ? page.piece.theme : null };
    }
    const [short, theme] = MethodFallback[n];
    return { short, theme };
  }

  function methodSvg() {
    const W = 380;
    const nodeW = 68;
    const gap = (W - 5 * nodeW) / 4;
    const nodeH = 42;
    const rowGap = 26;
    const out = [];
    let y = 12;
    MethodRows.forEach((row, r) => {
      // The name of the row, right of the line that comes down to it, as in the diagram.
      out.push(`<text class="hf-band" x="${fmt(nodeW / 2 + 8)}" y="${y}">${MethodRowNames[r]}</text>`);
      const top = y + 8;
      row.forEach((n, k) => {
        const x = k * (nodeW + gap);
        const { short, theme } = methodStep(n);
        out.push(`<rect class="hf-box" x="${fmt(x + 0.6)}" y="${fmt(top)}" width="${nodeW - 1.2}" height="${nodeH}" rx="4"/>`);
        out.push(`<rect class="t-${theme || "none"}" x="${fmt(x + 0.6)}" y="${fmt(top + nodeH - 4)}" width="${nodeW - 1.2}" height="4"/>`);
        out.push(`<circle class="hf-dot" cx="${fmt(x + 13)}" cy="${fmt(top + 12)}" r="9"/>`);
        out.push(`<text class="hf-num${n > 9 ? " hf-num-wide" : ""}" x="${fmt(x + 13)}" y="${fmt(top + 15.8)}" text-anchor="middle">${n}</text>`);
        out.push(`<text x="${fmt(x + nodeW / 2)}" y="${fmt(top + 31)}" text-anchor="middle">${esc(short)}</text>`);
        if (k < row.length - 1) {
          const a = x + nodeW;
          out.push(`<path class="hf-line" d="M${fmt(a + 1)} ${fmt(top + nodeH / 2)} H${fmt(a + gap - 2)}"/>`, head(a + gap - 1, top + nodeH / 2));
        }
      });
      // From the last step of a row down to the first step of the next, as in the diagram.
      if (r < MethodRows.length - 1) {
        const mid = top + nodeH / 2;
        const below = top + nodeH + 9;
        const next = top + nodeH + rowGap + 8;
        out.push(`<path class="hf-line" d="M${fmt(W - 1)} ${fmt(mid)} V${fmt(below)} H${fmt(nodeW / 2)} V${fmt(next - 5)}"/>`, head(nodeW / 2, next, "d"));
      }
      y = top + nodeH + rowGap;
    });
    return svgRoot("method", W, y - rowGap + 2, out.join(""));
  }

  // ---------------------------------------------------------------- the reference in UML
  // The class Simulation in full under ABC, as in the section « Le contrat et l'instantané »; the
  // drawing is uml.js's own.
  function umlSvg() {
    const uml = need("UmlDiagrams", "./uml.js");
    if (!uml || !uml.sectionSvg) return "";
    const view = {
      grid: [["ABC"], ["Simulation"]], detail: ["Simulation"], rowGaps: [36], margin: 4, topRoom: 2,
      edges: [["inherit", "Simulation", "t", 0.5, "ABC", "b", 0.5]],
    };
    const drawn = uml.sectionSvg({ title: "le contrat", view });
    // Decorative here: the role and the label of a diagram give way to aria-hidden.
    return drawn.svg.replace(/ role="img" aria-label="[^"]*"/, ' aria-hidden="true" focusable="false"').replace('class="uml-svg"', 'class="uml-svg hf hf-uml"');
  }

  // ---------------------------------------------------------------- the route by problems
  // Step 3 of the route, « La fenêtre gèle »: the naive loop holds the interface thread; its steps
  // follow one another without end, and the clicks wait in the queue.
  function problemsSvg() {
    const W = 380;
    const laneTop = 58;
    const laneH = 30;
    const stepW = 30;
    const first = 5;
    const out = [];
    // The lane and its title, on a tab above its left end.
    out.push(`<rect class="hf-lane-tab" x="0" y="${laneTop - 16}" width="104" height="16" rx="2"/>`);
    out.push(`<text class="hf-lane-title" x="5" y="${laneTop - 4}">Fil de l'interface</text>`);
    out.push(`<rect class="hf-lane" x="0" y="${laneTop}" width="${W}" height="${laneH}"/>`);
    // The steps of the loop, numbered; the last one goes past the right edge, as it never ends.
    const count = Math.ceil(W / stepW);
    for (let k = 0; k < count; k += 1) {
      const x = k * stepW;
      out.push(`<rect class="hf-step" x="${fmt(x + 1)}" y="${laneTop + 3}" width="${Math.min(stepW - 2, W - x - 1)}" height="${laneH - 6}"/>`);
      if (x + stepW <= W) out.push(`<text class="hf-step-num" x="${fmt(x + stepW / 2)}" y="${laneTop + laneH / 2 + 4}" text-anchor="middle">${first + k}</text>`);
    }
    // Three clicks: a triangle where each one arrives, then its wait, dashed, until now.
    [[3.5, 0], [7.5, 1], [10.5, 2]].forEach(([at, row]) => {
      const x = at * stepW;
      const y = laneTop - 22 - row * 7;
      out.push(`<path class="hf-wait" d="M${fmt(x)} ${y} H${W}"/>`);
      out.push(`<path class="hf-click" d="M${fmt(x - 5)} ${y - 4} h10 l-5 8 Z"/>`);
    });
    // The axis of the real time, and « maintenant » at its right end.
    const axis = laneTop + laneH + 12;
    out.push(`<path class="hf-axis" d="M0 ${axis} H${W - 6}"/>`, `<path class="hf-head" d="M${W} ${axis} l-6 -3 v6 Z"/>`);
    out.push(`<text class="hf-note" x="${W}" y="${axis + 16}" text-anchor="end">maintenant</text>`);    return svgRoot("problems", W, axis + 20, out.join(""));
  }

  // ---------------------------------------------------------------- the route by layers
  const LayersFallback = [
    { title: "Le système et son évolution", group: "Comprendre" },
    { title: "L'exécution dans une application Qt" },
    { title: "Le moteur à deux fils" },
    { title: "Piloter le moteur", group: "S'en servir" },
    { title: "Brancher sa simulation" },
  ];

  function layersSvg() {
    const route = need("RouteC", "./route_c.js");
    const layers = route && route.Layers ? route.Layers : LayersFallback;
    const W = 380;
    const bandW = 262;
    const bandH = 22;
    const gap = 5;
    const H = layers.length * bandH + (layers.length - 1) * gap;
    const out = [];
    // The groups: a layer that names one starts it; it holds the layers up to the next one.
    const groups = [];
    layers.forEach((layer, i) => {
      if (layer.group || !groups.length) groups.push({ name: layer.group || "", from: i, to: i });
      else groups[groups.length - 1].to = i;
    });
    // The first layer at the bottom: each one rests on those it depends on.
    const top = (i) => H - (i + 1) * bandH - i * gap;
    layers.forEach((layer, i) => {
      const y = top(i);
      out.push(`<rect class="hf-layer" x="0.6" y="${fmt(y + 0.6)}" width="${bandW}" height="${bandH - 1.2}" rx="3"/>`);
      out.push(`<text x="10" y="${fmt(y + 15.5)}"><tspan class="hf-num">${i + 1}</tspan><tspan dx="8" class="hf-layer-title">${esc(layer.title)}</tspan></text>`);
    });
    for (const group of groups) {
      const y0 = top(group.to) + 3;
      const y1 = top(group.from) + bandH - 3;
      const x = bandW + 12;
      out.push(`<path class="hf-line" d="M${x} ${fmt(y0)} h5 V${fmt(y1)} h-5"/>`);
      out.push(`<text class="hf-band" x="${x + 12}" y="${fmt((y0 + y1) / 2 + 4)}">${esc(group.name.toUpperCase())}</text>`);
    }
    return svgRoot("layers", W, H + 1, out.join(""));
  }

  // ---------------------------------------------------------------- the laboratory of the rates
  // The marks of the vignette when timing.js is not loaded: the same 100 ms of situation 1, in px.
  const CadencesFallback = {
    width: 360,
    ticks: [26, 87, 148, 210, 271, 332],
    steps: [[26, 30], [30, 33], [33, 37], [37, 40], [87, 91], [91, 94], [94, 98], [148, 152], [152, 156], [156, 159], [159, 163],
            [210, 213], [213, 217], [217, 220], [271, 274], [274, 278], [278, 282], [332, 336], [336, 339], [339, 343], [343, 346]],
    deliveries: [41, 99, 164, 221, 283, 347].map((x) => ({ x })),
    paints: [[42, 49], [100, 107], [165, 172], [222, 229], [283, 291], [348, 355]],
    screen: [[49, 109, 57, true], [109, 169, 64, false], [169, 229, 64, true], [229, 289, 68, false], [289, 349, 71, false], [349, 360, 74, false]]
      .map(([x, next, step, repeat]) => ({ x, next, step, repeat })),
  };
  const CadencesRails = [["TICS ET PAS", "engine"], ["INSTANTANÉS LIVRÉS", "gui-in"], ["IMAGES DESSINÉES", "gui"], ["ÉCRAN (MODÈLE)", null]];

  // The hatching of a drawing, as hatch() in explainer.js: lines rising to the right, 5 px apart,
  // cut to the block (no pattern: a vignette has no id, which could clash with the page's).
  function hatchPath(x, y, w, h) {
    const out = [];
    for (let i = -h; i < w; i += 5) {
      const t0 = Math.max(0, -i);
      const t1 = Math.min(h, w - i);
      if (t0 < t1) out.push(`M${fmt(x + i + t0)} ${fmt(y + h - t0)} L${fmt(x + i + t1)} ${fmt(y + h - t1)}`);
    }
    return out.join(" ");
  }

  function cadencesSvg() {
    const timing = need("Timing", "./timing.js");
    const marks = (timing && timing.vignetteMarks && timing.vignetteMarks(360, 100)) || CadencesFallback;
    const W = marks.width;
    const titleH = 15;
    // The rail of the ticks is taller: its triangles inside it, under the row of its title, so that
    // no tab hides one (doc 59, n° 1 and 21); its steps under them.
    const laneHs = [26, 18, 18, 18];
    const laneY = (i) => laneHs.slice(0, i).reduce((sum, h) => sum + titleH + h, 0) + titleH;
    const out = [];
    CadencesRails.forEach(([, owner], i) => {
      out.push(`<rect class="hf-rail${owner ? ` hf-rail-${owner}` : ""}" x="0.5" y="${laneY(i) + 0.5}" width="${W - 1}" height="${laneHs[i] - 1}"/>`);
    });
    // Rail 1: a triangle at each tick, inside the rail; its steps under it.
    const y1 = laneY(0);
    for (const [a, b] of marks.steps) out.push(`<rect class="hf-step" x="${fmt(a)}" y="${y1 + 12}" width="${fmt(Math.max(1, b - a - 0.6))}" height="${laneHs[0] - 15}"/>`);
    for (const x of marks.ticks) out.push(`<path class="hf-tick" d="M${fmt(x - 5)} ${y1 + 2} h10 l-5 8 Z"/>`);
    // Rail 2: a thin block of reception at each delivery, as the reception of the chronograms.
    for (const d of marks.deliveries) out.push(`<rect class="hf-slot" x="${fmt(d.x)}" y="${laneY(1) + 3}" width="3" height="${laneHs[1] - 6}"/>`);
    // Rail 3: a hatched block at each drawing, as in the laboratory.
    for (const [a, b] of marks.paints) {
      const box = `x="${fmt(a)}" y="${laneY(2) + 4}" width="${fmt(Math.max(4, b - a))}" height="${laneHs[2] - 8}"`;
      out.push(`<rect class="hf-paint" ${box}/>`, `<path class="hf-hatch" d="${hatchPath(a, laneY(2) + 4, Math.max(4, b - a), laneHs[2] - 8)}"/>`);
    }
    // Rail 4: the comb of the refreshes, the step of the image each one shows.
    const y4 = laneY(3);
    for (const r of marks.screen) {
      out.push(`<path class="hf-comb" d="M${fmt(Math.round(r.x) + 0.5)} ${y4 + 2} V${y4 + laneHs[3] - 2}"/>`);
      if (r.step !== null && r.next - r.x >= 22) {
        out.push(`<text class="hf-shown${r.repeat ? " hf-shown-repeat" : ""}" x="${fmt((r.x + r.next) / 2)}" y="${y4 + 13}" text-anchor="middle">${r.step}</text>`);
      }
    }
    // The titles last, on a tab of the background, in the row above their rail.
    CadencesRails.forEach(([title], i) => {
      const y = laneY(i);
      out.push(`<rect class="hf-tab" x="0" y="${y - titleH}" width="${fmt(title.length * 7.4 + 6)}" height="${titleH - 1}"/>`);
      out.push(`<text class="hf-band" x="2" y="${y - 4}">${esc(title)}</text>`);
    });
    // The axis of the real time, and « maintenant » at its right end.
    const axis = laneY(3) + laneHs[3] + 8;
    out.push(`<path class="hf-axis" d="M0 ${axis} H${W - 6}"/>`, `<path class="hf-head" d="M${W} ${axis} l-6 -3 v6 Z"/>`);
    out.push(`<text class="hf-note" x="${W}" y="${axis + 16}" text-anchor="end">maintenant</text>`);
    return svgRoot("cadences", W, axis + 20, out.join(""));
  }

  // The vignette of a card of « Que se passe-t-il si… » in the laboratory (T-362): the four rails of
  // its situation, the marks of cadencesSvg without their titles, their numbers or their axis, at a
  // size that a card scales down. A triangle at least 6 px after the previous one (a tick at the
  // period 0 fires every step). Under each refresh, a dot: full in the teal of the data when the
  // image is new, hollow and grey when it repeats, as the numbers of the screen rail.
  function situationSvg(marks) {
    if (!marks) return "";
    const W = marks.width;
    const gap = 3;
    const laneHs = [20, 10, 11, 12];
    const laneY = (i) => laneHs.slice(0, i).reduce((sum, h) => sum + h + gap, 0) + 0.5;
    const out = [];
    CadencesRails.forEach(([, owner], i) => {
      out.push(`<rect class="hf-rail${owner ? ` hf-rail-${owner}` : ""}" x="0.5" y="${fmt(laneY(i))}" width="${W - 1}" height="${laneHs[i] - 1}"/>`);
    });
    const y1 = laneY(0);
    for (const [a, b] of marks.steps) out.push(`<rect class="hf-step" x="${fmt(a)}" y="${fmt(y1 + 9)}" width="${fmt(Math.max(1, b - a - 0.6))}" height="${laneHs[0] - 11}"/>`);
    let last = -Infinity;
    for (const x of marks.ticks) {
      if (x - last < 6) continue;
      last = x;
      out.push(`<path class="hf-tick" d="M${fmt(x - 3.5)} ${fmt(y1 + 1.5)} h7 l-3.5 6 Z"/>`);
    }
    for (const d of marks.deliveries) out.push(`<rect class="hf-slot" x="${fmt(d.x)}" y="${fmt(laneY(1) + 2)}" width="3" height="${laneHs[1] - 4}"/>`);
    for (const [a, b] of marks.paints) {
      const y = laneY(2) + 2.5;
      const h = laneHs[2] - 5;
      out.push(`<rect class="hf-paint" x="${fmt(a)}" y="${fmt(y)}" width="${fmt(Math.max(4, b - a))}" height="${fmt(h)}"/>`, `<path class="hf-hatch" d="${hatchPath(a, y, Math.max(4, b - a), h)}"/>`);
    }
    const y4 = laneY(3);
    for (const r of marks.screen) {
      out.push(`<path class="hf-comb" d="M${fmt(Math.round(r.x) + 0.5)} ${fmt(y4 + 1.5)} V${fmt(y4 + laneHs[3] - 1.5)}"/>`);
      const centre = (r.x + r.next) / 2;
      if (r.step !== null && r.next - r.x >= 6 && centre > 3 && centre < W - 3) {
        out.push(`<circle class="${r.repeat ? "hf-repeat" : "hf-new"}" cx="${fmt(centre)}" cy="${fmt(y4 + laneHs[3] / 2 - 0.5)}" r="2.4"/>`);
      }
    }
    return svgRoot("situation", W, laneY(3) + laneHs[3] + 0.5, out.join(""));
  }

  // The vignette of each tool, by the key of its card (data-figure).
  const Figures = { method: methodSvg, uml: umlSvg, problems: problemsSvg, layers: layersSvg, cadences: cadencesSvg };

  function figureSvg(key) {
    return Figures[key] ? Figures[key]() : "";
  }

  return { Figures, figureSvg, methodSvg, umlSvg, problemsSvg, layersSvg, cadencesSvg, situationSvg, MethodFallback, LayersFallback, CadencesFallback };
}));
