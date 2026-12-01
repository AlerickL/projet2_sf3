/*
 * The vignettes of the home screen (T-241): one small SVG per tool, drawn with the tokens of the page
 * only, so that both themes hold. Each one is taken from the real figures of its tool, simplified to
 * its size, never invented:
 *   - methodSvg, the method: the diagram of the steps (method_figures.js, flowchartSvg) in small, two
 *     rows, « L'essentiel » (steps 1 to 5) then « Pour compléter » (6 to 10); a node is a step, its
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
    ["Régler", "engine"], ["Courbe", "application"], ["Erreurs", "application"], ["Vérifier", "application"], ["Rythme", "engine"],
  ];
  const MethodRows = [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10]];
  const MethodRowNames = ["L'ESSENTIEL", "POUR COMPLÉTER"];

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
      // From the last step of the first row down to the first step of the second, as in the diagram.
      if (r === 0) {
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

  // The vignette of each tool, by the key of its card (data-figure).
  const Figures = { method: methodSvg, uml: umlSvg, problems: problemsSvg, layers: layersSvg };

  function figureSvg(key) {
    return Figures[key] ? Figures[key]() : "";
  }

  return { Figures, figureSvg, methodSvg, umlSvg, problemsSvg, layersSvg, MethodFallback, LayersFallback };
}));
