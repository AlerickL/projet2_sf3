/*
 * The figures of the light method, « Développer une simulation » (T-208, plan_allegement §4; T-231),
 * drawn in SVG strings with the tokens of the page only, so that both themes hold.
 *
 * The diagram of the steps (flowchartSvg), on the presentation page. It follows the order of reading:
 * each step, then its implementation page, a « + », then the next step (T-231: no check, no diamond).
 * The buttons « Suivant » and « Précédent » go from step to step (T-307); the « + » of a step is its
 * card, and the implementation page goes on to the next step. Three rows, from left to right: « L'essentiel » (steps 1 to 5), then
 * « Pour compléter » (steps 6 to 10), then « Dans Simulab » (step 11, T-348) and the technical
 * summary (page 12). A node is a step: its
 * number, its short title, the piece it adds, in the colour of its part (the colours of the UML,
 * --uml-*). The « + » of the last step of a row leads down to the next row. 800 px at a desk; on a phone (narrow), one
 * column of 343 px, drawn at its own width, never scaled down, each « + » under its step and named.
 * A piece may be a list: step 3 adds the engine and the snapshot it delivers (Snapshot, in the gold
 * of the snapshot in the UML).
 * Each element that opens a page carries its tooltip, for the tooltips of the page (#tip,
 * explainer.js): data-tip-title, the title of the page, and data-tip, one or two sentences on what
 * it is for (Method.Pages[n].tip, or what an implementation page gives).
 * Where one is: the current page has a thick border in --fresh; the pages seen are filled; the pages
 * to come have a plain outline. Never the yellow --novelty, which says the new.
 * Each clickable element carries data-page ("0" to "12", "a1" to "a11"), data-kind ("node" or
 * "implementation"), role="button", tabindex="0" and an aria-label, for the readers of the screen.
 * No <title>: its native tooltip would show beside the tooltip of the page (T-208, 2026-11-23). The
 * listeners (click, Enter, Space) are method.js's, by delegation on [data-page].
 * The titles and pieces come from Method.Pages[n].short and .piece when they exist (method.js), read
 * at each call; otherwise from the table of the plan (§2.1). Every text is at 12 px at least.
 *
 * The sketch of the window (windowSketchSvg), on the implementation page of step 4 (T-231): the
 * window as the steps build it, schematic and without subject. The panel of the step, in the colour
 * of the panel in the UML; in dashes, what the next steps add: the view on the left, the settings and
 * the plot under the panel.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(root);
  else root.MethodFigures = factory(root);
}(typeof self !== "undefined" ? self : this, function (root) {
  "use strict";

  // ---------------------------------------------------------------- the pages
  // The table of the plan (§2.1), used when method.js does not give its own: the title, the short
  // title (14 characters at most) and the piece the step adds. A piece: its text, written in mono when
  // it is code, and the part of the library it belongs to (UmlDiagrams.Themes), or none.
  const Fallback = [
    { title: "Développer une simulation", short: "Présentation" },
    { title: "Définir le sujet", short: "Sujet", piece: { text: "huit réponses" } },
    { title: "Écrire la simulation et son test", short: "Simulation", piece: { text: "MySimulation", code: true, theme: "application" } },
    { title: "La faire tourner", short: "Tourner", piece: [{ text: "QSimulationEngine", code: true, theme: "engine" }, { text: "Snapshot", code: true, theme: "snapshot" }] },
    { title: "Une fenêtre et le panneau", short: "Panneau", piece: { text: "QSimulationControlPanel", code: true, theme: "panel" } },
    { title: "Dessiner l'état", short: "Dessin", piece: { text: "QMyView", code: true, theme: "application" } },
    { title: "Régler en marche", short: "Régler", piece: { text: "changeParameters()", code: true, theme: "engine" } },
    { title: "Tracer une courbe", short: "Courbe", piece: { text: "plotSnapshot()", code: true, theme: "application" } },
    { title: "Les erreurs et l'arrêt", short: "Erreurs", piece: { text: "closeEvent()", code: true, theme: "application" } },
    { title: "Vérifier le modèle", short: "Vérifier", piece: { text: "tests du modèle", theme: "application" } },
    { title: "Configurer le moteur", short: "Configurer", piece: { text: "engineConfig()", code: true, theme: "application" } },
    { title: "Un panneau de Simulab", short: "Simulab", piece: { text: "QSimulationPanel", code: true, theme: "simulab" } },
    { title: "Résumé technique", short: "Résumé", piece: { text: "les tableaux" } },
  ];
  const PageCount = Fallback.length; // 13: the presentation, eleven steps, the summary
  const Summary = PageCount - 1; // the summary, the last page
  const LastStep = PageCount - 2; // the last step, in the row of the summary
  const Rows = [[1, 2, 3, 4, 5], [6, 7, 8, 9, 10], [11, 12]];
  const RowNames = ["L'essentiel", "Pour compléter", "Dans Simulab"];
  // What an implementation page gives: the tooltip of every « + ».
  const ImplementationTip = "Le code de l'étape : les pièces, ce qu'il faut écrire, la structure du code, les détails.";
  // The part of a piece named in a string, by its first identifier: the colours of the UML.
  const KnownThemes = {
    MySimulation: "application", MyState: "application", QMyView: "application", QMyWindow: "application",
    MySimulationTests: "application", plotSnapshot: "application", closeEvent: "application", MyParameters: "application", engineConfig: "application",
    Simulation: "contract", checkSimulation: "contract", frozenCopy: "contract", EngineConfig: "contract",
    Snapshot: "snapshot",
    QSimulationEngine: "engine", modify: "engine", changeParameters: "engine", setConfig: "engine", setTickPeriod: "engine", periodForRate: "engine", snapshotReady: "engine",
    QSimulationControlPanel: "panel", QSimulationView: "view",
    QSimulationPanel: "simulab", QSimulabWindow: "simulab", QMyPanel: "application",
  };
  const Themes = ["contract", "snapshot", "engine", "panel", "view", "simulab", "application"];

  // The pages of method.js when they exist: an array, or an object indexed by number.
  function pagesFrom(options) {
    if (options.pages) return options.pages;
    const method = (root && root.Method) || (typeof globalThis !== "undefined" ? globalThis.Method : undefined);
    return method && method.Pages ? method.Pages : null;
  }

  // A piece given by method.js: a string (code in backticks or in <code>, or one identifier), or an
  // object {text | name, code, theme}. Returns {spans, theme} or null.
  function pieceOf(raw) {
    if (!raw) return null;
    let text;
    let code = false;
    let theme = null;
    if (typeof raw === "string") {
      text = raw.replace(/<code>(.*?)<\/code>/g, "`$1`").replace(/<[^>]+>/g, "").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").trim();
      if (!text.includes("`") && /^[A-Za-z_][\w.]*(\(\))?$/.test(text)) code = true;
    } else {
      text = String(raw.text || raw.name || "");
      code = Boolean(raw.code);
      theme = raw.theme || null;
    }
    if (!text) return null;
    if (!theme) {
      const id = /[A-Za-z_]\w*/.exec(text.replace(/`/g, ""));
      theme = id && KnownThemes[id[0]] ? KnownThemes[id[0]] : null;
    }
    if (theme && !Themes.includes(theme)) theme = null;
    const spans = code && !text.includes("`") ? [{ t: text, mono: true }] : spansOf(text);
    return { spans, theme, plain: text.replace(/`/g, "") };
  }

  // The pieces of a step: one piece, or a list of them; [] for none.
  const piecesOf = (raw) => (Array.isArray(raw) ? raw : [raw]).map(pieceOf).filter(Boolean);

  // The content of page n: its title, its short title, its pieces, its tooltip and the subjects of its
  // support page.
  function pageOf(n, options) {
    const given = pagesFrom(options);
    const page = given && given[n] ? given[n] : null;
    const fallback = Fallback[n];
    const short = page && page.short ? String(page.short) : fallback.short;
    const title = page && page.title ? String(page.title).replace(/<[^>]+>/g, "") : fallback.title;
    const pieces = piecesOf(page && "piece" in page ? page.piece : fallback.piece);
    const tip = page && page.tip ? String(page.tip) : "";
    const more = page && Array.isArray(page.more) ? page.more : [];
    return { n, short, title, pieces, piece: pieces[0] || null, tip, more };
  }

  // A page as a key: "0" to "12" for the pages of the thread, "a1" to "a11" for the support pages.
  function pageKey(page) {
    if (page === null || page === undefined || page === "") return null;
    const text = String(page).trim();
    const m = /^(a?)(\d+)$/.exec(text);
    if (!m) return null;
    const n = Number(m[2]);
    if (m[1]) return n >= 1 && n <= LastStep ? `a${n}` : null;
    return n >= 0 && n < PageCount ? String(n) : null;
  }
  function visitedSet(visited) {
    const out = new Set();
    if (!visited) return out;
    for (const page of (typeof visited[Symbol.iterator] === "function" ? visited : Object.keys(visited))) {
      const key = pageKey(page);
      if (key !== null) out.add(key);
    }
    return out;
  }

  // ---------------------------------------------------------------- measures
  const FontSize = 12;
  // IBM Plex Mono advances 0.6 em per character; the fallbacks are narrower.
  const monoWidth = (text) => [...text].length * FontSize * 0.6;
  // IBM Plex Sans, roughly, as approach_figures.js measures it.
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
  // The band names, in mono capitals with a letter spacing of 0.06 em.
  const bandWidth = (text) => [...text].length * FontSize * 0.66;
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const fmt = (x) => String(Math.round(x * 10) / 10);

  // A rich text: spans {t, mono}. A text written with `backticks` sets its code in mono.
  const spansOf = (text) => String(text).split("`").map((t, i) => ({ t, mono: i % 2 === 1 })).filter((s) => s.t);
  const spanWidth = (s, bold) => (s.mono ? monoWidth(s.t) : sansWidth(s.t, bold));
  const widthOf = (spans, bold = false) => spans.reduce((w, s) => w + spanWidth(s, bold), 0);
  const plainOf = (spans) => spans.map((s) => s.t).join("");

  // Greedy wrapping on the spaces, the style of each part kept.
  function wrap(spans, maxWidth, bold = false) {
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
      const w = widthOf(bare, bold);
      if (line.length && width + w > maxWidth) {
        lines.push(line);
        line = [];
        width = 0;
      }
      line.push(...word);
      width += widthOf(word, bold);
    }
    if (line.length) lines.push(line);
    return lines.map((l) => {
      const out = [];
      for (const w of l) {
        const last = out[out.length - 1];
        if (last && last.mono === w.mono) last.t += w.t;
        else out.push({ ...w });
      }
      out[out.length - 1].t = out[out.length - 1].t.trimEnd();
      return out;
    });
  }

  // A piece on two lines when it is too wide: a text on its spaces; one identifier between two of
  // its words (camelCase or snake_case), at the place that balances the two lines.
  function pieceLines(piece, maxWidth) {
    if (!piece) return [];
    if (widthOf(piece.spans) <= maxWidth) return [piece.spans];
    if (piece.spans.length === 1 && piece.spans[0].mono && !/\s/.test(piece.spans[0].t)) {
      const t = piece.spans[0].t;
      let best = null;
      for (let i = 3; i <= t.length - 3; i += 1) {
        if (!(/[A-Z]/.test(t[i]) && /[a-z]/.test(t[i - 1])) && t[i - 1] !== "_") continue;
        const score = Math.max(monoWidth(t.slice(0, i)), monoWidth(t.slice(i)));
        if (!best || score < best.score) best = { i, score };
      }
      return best ? [[{ t: t.slice(0, best.i), mono: true }], [{ t: t.slice(best.i), mono: true }]] : [piece.spans];
    }
    return wrap(piece.spans, maxWidth).slice(0, 2);
  }

  function tspans(spans) {
    return spans.map((s) => (s.mono ? `<tspan class="mf-mono">${esc(s.t)}</tspan>` : esc(s.t))).join("");
  }
  const textEl = (spans, x, y, cls = "", anchor = "start") =>
    `<text x="${fmt(x)}" y="${fmt(y)}"${cls ? ` class="${cls}"` : ""}${anchor !== "start" ? ` text-anchor="${anchor}"` : ""}>${tspans(spans)}</text>`;

  // An arrow head at the end of a path, pointing along its last segment.
  function head(points) {
    const [x2, y2] = points[points.length - 1];
    const [x1, y1] = points[points.length - 2];
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len;
    const uy = (y2 - y1) / len;
    const b = [x2 - ux * 7, y2 - uy * 7];
    const p = [[x2, y2], [b[0] - uy * 3.5, b[1] + ux * 3.5], [b[0] + uy * 3.5, b[1] - ux * 3.5]];
    return `<path class="mf-head" d="M${p.map(([x, y]) => `${fmt(x)} ${fmt(y)}`).join(" L")} Z"/>`;
  }
  const line = (points, cls = "mf-line") => `<path class="${cls}" d="M${points.map(([x, y]) => `${fmt(x)} ${fmt(y)}`).join(" L")}"/>`;
  const arrow = (points) => line(points) + head(points);


  // The styles, scoped by the class of the figure (mf). Colours from the tokens only. A page seen:
  // filled with a tint of the accent; the current page: a thick border of the accent. The ring of the
  // keyboard focus, hidden until :focus-visible.
  const Style = `<style>
.mf text{font-family:var(--font-body);font-size:12px;fill:var(--ink)}
.mf .mf-mono{font-family:var(--font-mono)}
.mf .mf-title{font-weight:600}
.mf .mf-num{font-family:var(--font-mono);font-weight:600}
.mf .mf-band{font-family:var(--font-mono);font-weight:600;letter-spacing:.06em;fill:var(--muted)}
.mf .mf-piece{font-weight:600}
.mf .mf-piece.t-contract{fill:var(--uml-contract)}
.mf .mf-piece.t-snapshot{fill:var(--uml-snapshot)}
.mf .mf-piece.t-engine{fill:var(--uml-engine)}
.mf .mf-piece.t-panel{fill:var(--uml-panel)}
.mf .mf-piece.t-view{fill:var(--uml-view)}
.mf .mf-piece.t-simulab{fill:var(--uml-simulab)}
.mf .mf-piece.t-application{fill:var(--uml-application)}
.mf .mf-piece.t-none{fill:var(--muted);font-weight:400;font-style:italic}
.mf .mf-box,.mf .mf-plus{fill:var(--panel);stroke:var(--muted);stroke-width:1.2}
.mf .is-visited .mf-box,.mf .is-visited .mf-plus,.mf .is-current .mf-box,.mf .is-current .mf-plus{fill:color-mix(in srgb,var(--fresh) 16%,var(--panel));stroke:color-mix(in srgb,var(--fresh) 55%,var(--muted))}
.mf .is-current .mf-box,.mf .is-current .mf-plus{stroke:var(--fresh);stroke-width:3}
.mf .mf-num-dot{fill:none;stroke:var(--muted);stroke-width:1}
.mf .is-current .mf-num-dot{stroke:var(--fresh)}
.mf .mf-plus-text{font-family:var(--font-mono);font-weight:700;font-size:14px}
.mf .mf-plus-label{fill:var(--muted);font-style:italic}
.mf .mf-line{fill:none;stroke:var(--muted);stroke-width:1.3}
.mf .mf-head{fill:var(--muted)}
.mf .mf-legend text{fill:var(--muted)}
.mf .mf-swatch{stroke-width:0}
.mf .mf-swatch.t-contract{fill:var(--uml-contract)}
.mf .mf-swatch.t-snapshot{fill:var(--uml-snapshot)}
.mf .mf-swatch.t-engine{fill:var(--uml-engine)}
.mf .mf-swatch.t-panel{fill:var(--uml-panel)}
.mf .mf-swatch.t-simulab{fill:var(--uml-simulab)}
.mf .mf-swatch.t-application{fill:var(--uml-application)}
.mf [data-page]{cursor:pointer}
.mf [data-page]:focus{outline:none}
.mf .mf-ring{fill:none;stroke:var(--fresh);stroke-width:2;stroke-dasharray:4 2;display:none}
.mf [data-page]:focus-visible .mf-ring{display:inline}
.mf [data-page]:hover .mf-box,.mf [data-page]:hover .mf-plus{stroke-width:2.4}
.mf .is-current[data-page]:hover .mf-box,.mf .is-current[data-page]:hover .mf-plus{stroke-width:3.6}
</style>`;

  // The attributes of a clickable element: its page, its kind, its role, its name, its state.
  // tip: [title, text], the tooltip of the page (#tip); the aria-label names the element for the
  // readers of the screen. No <title>: its native tooltip would double the tooltip of the page.
  function button(key, kind, label, state, tip) {
    const cls = [`mf-${kind}-g`, state ? `is-${state}` : ""].filter(Boolean).join(" ");
    const tipAttrs = tip ? ` data-tip-title="${esc(tip[0])}" data-tip="${esc(tip[1] || "")}"` : "";
    return `<g class="${cls}" data-page="${key}" data-kind="${kind}" role="button" tabindex="0" aria-label="${esc(label)}"` +
      `${state === "current" ? ' aria-current="page"' : ""}${tipAttrs}>`;
  }
  // The tooltip of a node: its number and its title, then what it is for.
  const nodeTip = (page) => [page.n === Summary ? page.title : `${page.n}. ${page.title}`, page.tip];
  const stateOf = (key, current, visited) => (key === current ? "current" : visited.has(key) ? "visited" : "later");
  const stateWord = { current: " (page courante)", visited: " (vue)", later: "" };
  const nodeLabel = (page) => (page.n === 0 ? `Présentation · ${page.title}` : page.n === Summary ? page.title : `Étape ${page.n} · ${page.title}`);

  function svgRoot(cls, width, height, label, body, style = Style) {
    return `<svg class="mf ${cls}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${fmt(width)} ${fmt(height)}" width="${fmt(width)}" height="${fmt(height)}" ` +
      `role="group" aria-label="${esc(label)}">${style}${body}</svg>`;
  }

  // ---------------------------------------------------------------- the diagram: measures
  // unit: the room between two steps, an arrow, the « + » of the first, an arrow.
  const Wide = { width: 800, margin: 8, pad: 10, numR: 10, minW: 84, gap: 12, plusR: 10, stub: 12 };
  const Narrow = { width: 343, margin: 8, pad: 10, numR: 10, plusR: 10, gap: 10 };
  const Sizes = { wide: { width: Wide.width }, narrow: { width: Narrow.width } };
  // The wide form at its own size needs its width; below it, the narrow one, at its own size too.
  const isNarrow = (availableWidth) => availableWidth < Wide.width;

  // The title line of a node: the number in its circle, then the short title.
  const titleWidth = (page, L) => 2 * L.numR + 8 + sansWidth(page.short, true);

  // The node of a page: its box, the number in a circle, the short title, the piece on one or two lines.
  function nodeSvg(page, x, y, w, h, lines, state) {
    const key = String(page.n);
    const out = [button(key, "node", nodeLabel(page) + stateWord[state], state, nodeTip(page))];
    out.push(`<rect class="mf-ring" x="${fmt(x - 4)}" y="${fmt(y - 4)}" width="${fmt(w + 8)}" height="${fmt(h + 8)}" rx="8"/>`);
    out.push(`<rect class="mf-box" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" rx="6"/>`);
    const cy = y + 18;
    const cx = x + Wide.pad + Wide.numR;
    out.push(`<circle class="mf-num-dot" cx="${fmt(cx)}" cy="${fmt(cy - 4)}" r="${Wide.numR}"/>`);
    out.push(textEl([{ t: key, mono: true }], cx, cy, "mf-num", "middle"));
    out.push(textEl([{ t: page.short, mono: false }], cx + Wide.numR + 8, cy, "mf-title"));
    lines.forEach((l, k) => out.push(textEl(l.spans, x + Wide.pad, y + 37 + k * 15, `mf-piece t-${l.theme || "none"}`)));
    out.push("</g>");
    return out.join("");
  }

  // The « + » after a step: its implementation page.
  function plusSvg(n, cx, cy, state) {
    const label = `Étape ${n} · mise en oeuvre${stateWord[state]}`;
    return button(`a${n}`, "implementation", label, state, [`Étape ${n} · mise en oeuvre`, ImplementationTip]) +
      `<circle class="mf-ring" cx="${fmt(cx)}" cy="${fmt(cy)}" r="${Wide.plusR + 4}"/>` +
      `<circle class="mf-plus" cx="${fmt(cx)}" cy="${fmt(cy)}" r="${Wide.plusR}"/>` +
      `<text class="mf-plus-text" x="${fmt(cx)}" y="${fmt(cy + 5)}" text-anchor="middle">+</text></g>`;
  }

  // The legend: the marks of where one is, the implementation page, the colour of the pieces.
  function legendSvg(x0, y0, maxWidth, oneColumn) {
    const entries = [
      ["current", "page courante"],
      ["visited", "page vue"],
      ["later", "à venir"],
      ["plus", "la mise en oeuvre de l'étape : le code à écrire"],
      ["piece", "la pièce ajoutée, colorée selon sa partie de la bibliothèque"],
    ];
    const out = ['<g class="mf-legend">'];
    let x = x0;
    let y = y0;
    for (const [key, text] of entries) {
      const item = 42 + sansWidth(text) + 22;
      if (oneColumn ? x !== x0 : x > x0 && x + item - 22 > x0 + maxWidth) {
        x = x0;
        y += 22;
      }
      const g = [];
      if (key === "current" || key === "visited" || key === "later") g.push(`<g class="is-${key}"><rect class="mf-box" x="${fmt(x + 1)}" y="${fmt(y - 11)}" width="20" height="14" rx="3"/></g>`);
      if (key === "plus") g.push(`<circle class="mf-plus" cx="${fmt(x + 11)}" cy="${fmt(y - 4)}" r="8"/><text class="mf-plus-text" x="${fmt(x + 11)}" y="${fmt(y + 1)}" text-anchor="middle">+</text>`);
      if (key === "piece") ["contract", "snapshot", "engine", "panel", "simulab", "application"].forEach((t, k) => g.push(`<rect class="mf-swatch t-${t}" x="${fmt(x + k * 6)}" y="${fmt(y - 11)}" width="5" height="14" rx="1"/>`));
      // On one column, a text too long goes on two lines.
      const lines = oneColumn ? wrap([{ t: text, mono: false }], maxWidth - 42) : [[{ t: text, mono: false }]];
      lines.forEach((l, k) => g.push(textEl(l, x + 42, y + k * 15)));
      out.push(`<g data-entry="${key}">${g.join("")}</g>`);
      y += (lines.length - 1) * 15;
      x += item;
    }
    out.push("</g>");
    return { svg: out.join(""), bottom: y + 6 };
  }

  // ---------------------------------------------------------------- the diagram, wide
  // Three rows; between two steps, the « + » of the first; after the last step of a row, its « + »,
  // then a turn down to the first step of the next row, by the lane between the rows. A row of two
  // pages (step 11 and the summary) keeps its natural width, on the left.
  function wideSvg(pages, current, visited) {
    const L = Wide;
    const unit = 2 * L.gap + 2 * L.plusR;
    const tail = L.gap + 2 * L.plusR + L.stub + 2;
    const inner = (w) => w - 2 * L.pad;
    const lines = {};
    const widthOfNode = (n) => Math.max(L.minW, Math.ceil(Math.max(titleWidth(pages[n], L), ...lines[n].map((l) => widthOf(l.spans))) + 2 * L.pad));
    for (const row of Rows) for (const n of row) lines[n] = pages[n].pieces.map((p) => ({ spans: p.spans, theme: p.theme }));
    const avail = L.width - 2 * L.margin;
    // A row that ends with a step ends with its « + » and the turn down to the next row.
    const connectors = (row) => (row.length - 1) * unit + (row[row.length - 1] <= LastStep ? tail : 0);
    const rowWidth = (row) => row.reduce((s, n) => s + widthOfNode(n), 0) + connectors(row);
    // Too wide: the widest piece goes on two lines, until the row holds.
    Rows.forEach((row, r) => {
      for (let guard = 0; guard < row.length && rowWidth(row) > avail; guard += 1) {
        const n = row.filter((m) => lines[m].length === 1).sort((a, b) => widthOf(lines[b][0].spans) - widthOf(lines[a][0].spans))[0];
        if (n === undefined) break;
        const target = Math.max(titleWidth(pages[n], L), widthOf(lines[n][0].spans) / 2 + 8);
        lines[n] = pieceLines(pages[n].piece, Math.max(target, inner(L.minW))).map((spans) => ({ spans, theme: pages[n].piece.theme }));
      }
    });
    const h = Object.values(lines).some((l) => l.length > 1) ? 66 : 50;
    const body = [];
    const nodes = {};
    const pluses = {};
    // The top of each row, and the lane under it, where the turn down to the next row runs.
    const tops = [26];
    const lanes = [];
    for (let r = 1; r < Rows.length; r += 1) {
      lanes[r - 1] = tops[r - 1] + h + 18;
      tops[r] = lanes[r - 1] + 34;
    }
    const rowOf = {};
    Rows.forEach((row, r) => row.forEach((n) => { rowOf[n] = r; }));
    // The rows: the space left spreads over the units, so that the long rows span the figure.
    Rows.forEach((row, r) => {
      const share = row.length > 2 ? (avail - rowWidth(row)) / (row.length - 1) : 0;
      let x = L.margin;
      for (const [k, n] of row.entries()) {
        const w = widthOfNode(n);
        nodes[n] = { x, y: tops[r], w, h, mid: tops[r] + h / 2 };
        x += w;
        if (k < row.length - 1) {
          pluses[n] = { cx: x + (unit + share) / 2, cy: tops[r] + h / 2 };
          x += unit + share;
        } else if (n <= LastStep) {
          pluses[n] = { cx: x + L.gap + L.plusR, cy: tops[r] + h / 2 };
        }
      }
    });
    RowNames.forEach((name, r) => body.push(textEl([{ t: name.toUpperCase(), mono: false }], L.margin + 28, r === 0 ? 16 : lanes[r - 1] + 22, "mf-band")));
    // The order of reading: step, its « + », the next step.
    for (let n = 1; n <= LastStep; n += 1) {
      const a = nodes[n];
      const p = pluses[n];
      const b = nodes[n + 1];
      body.push(arrow([[a.x + a.w, p.cy], [p.cx - L.plusR, p.cy]]));
      if (b.y === a.y) body.push(arrow([[p.cx + L.plusR, p.cy], [b.x, p.cy]]));
      else {
        const right = p.cx + L.plusR + L.stub;
        const lane = lanes[rowOf[n]];
        body.push(arrow([[p.cx + L.plusR, p.cy], [right, p.cy], [right, lane], [b.x + 14, lane], [b.x + 14, b.y]]));
      }
    }
    for (const row of Rows) {
      for (const n of row) {
        const a = nodes[n];
        body.push(nodeSvg(pages[n], a.x, a.y, a.w, a.h, lines[n], stateOf(String(n), current, visited)));
        if (pluses[n]) body.push(plusSvg(n, pluses[n].cx, pluses[n].cy, stateOf(`a${n}`, current, visited)));
      }
    }
    const legend = legendSvg(L.margin, tops[tops.length - 1] + h + 30, avail, false);
    body.push(legend.svg);
    return { body: body.join(""), width: L.width, height: Math.ceil(legend.bottom + 8), nodes, pluses };
  }

  // ---------------------------------------------------------------- the diagram, narrow
  // One column, along a spine on the left: each step, then under it its « + », named, then the next
  // step; the name of a row above its first step.
  function narrowSvg(pages, current, visited) {
    const L = Narrow;
    const spine = L.margin + 16;
    const nodeX = L.margin;
    const nodeW = L.width - 2 * L.margin;
    const lines = {};
    for (let n = 1; n < PageCount; n += 1) lines[n] = pages[n].pieces.flatMap((p) => pieceLines(p, nodeW - 2 * L.pad).map((spans) => ({ spans, theme: p.theme })));
    const h = 50 + (Object.values(lines).some((l) => l.length > 1) ? 15 : 0);
    const body = [];
    const deferred = [];
    const nodes = {};
    const pluses = {};
    let y = 0;
    let from = null;
    Rows.forEach((row, r) => {
      if (r > 0) y += 8;
      body.push(textEl([{ t: RowNames[r].toUpperCase(), mono: false }], spine + 14, y + 16, "mf-band"));
      y += 28;
      for (const n of row) {
        if (from !== null) body.push(arrow([[spine, from], [spine, y]]));
        nodes[n] = { x: nodeX, y, w: nodeW, h, mid: y + h / 2 };
        deferred.push(nodeSvg(pages[n], nodeX, y, nodeW, h, lines[n], stateOf(String(n), current, visited)));
        y += h;
        if (n <= LastStep) {
          const cy = y + L.gap + L.plusR;
          body.push(arrow([[spine, y], [spine, cy - L.plusR]]));
          pluses[n] = { cx: spine, cy };
          deferred.push(plusSvg(n, spine, cy, stateOf(`a${n}`, current, visited)));
          body.push(textEl([{ t: "mise en oeuvre", mono: false }], spine + L.plusR + 8, cy + 4, "mf-plus-label"));
          y = cy + L.plusR;
          from = y;
          y += L.gap + 6;
        }
      }
    });
    body.push(...deferred);
    const legend = legendSvg(L.margin, y + 26, L.width - 2 * L.margin, true);
    body.push(legend.svg);
    return { body: body.join(""), width: L.width, height: Math.ceil(legend.bottom + 8), nodes, pluses };
  }

  // ---------------------------------------------------------------- the diagram: the entry point
  // flowchartSvg(page, { narrow, visited, pages }): page, the current page ("0" to "12", "a1" to
  // "a11", or a number); visited, the pages seen (a Set or an array of the same keys); pages, the
  // table of the pages, Method.Pages by default. Returns {svg, width, height, nodes, pluses}, a string
  // by toString().
  function flowchartSvg(page, options = {}) {
    const current = pageKey(page);
    const visited = visitedSet(options.visited);
    const pages = Array.from({ length: PageCount }, (_, n) => pageOf(n, options));
    const fig = options.narrow ? narrowSvg(pages, current, visited) : wideSvg(pages, current, visited);
    const cls = `mf-full${options.narrow ? " is-narrow" : ""}`;
    const label = "Le schéma des étapes de la méthode : l'essentiel, les étapes 1 à 5, puis pour compléter, les étapes 6 à 10, puis dans Simulab, l'étape 11, et le résumé technique. " +
      "Chaque étape est suivie de sa mise en oeuvre, marquée d'un +, qui donne le code à écrire ; puis vient l'étape suivante.";
    const svg = svgRoot(cls, fig.width, fig.height, label, fig.body);
    return { svg, width: fig.width, height: fig.height, nodes: fig.nodes, pluses: fig.pluses, toString: () => svg };
  }

  // ---------------------------------------------------------------- the sketch of the window
  const SketchStyle = `<style>
.mf text{font-family:var(--font-body);font-size:12px;fill:var(--ink)}
.mf .ws-frame{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.mf .ws-bar{fill:color-mix(in srgb,var(--line) 55%,var(--panel))}
.mf .ws-title{font-family:var(--font-mono);fill:var(--muted)}
.mf .ws-panel{fill:color-mix(in srgb,var(--uml-panel) 7%,var(--panel));stroke:var(--uml-panel);stroke-width:2}
.mf .ws-name{font-weight:600;fill:var(--uml-panel)}
.mf .ws-band{fill:color-mix(in srgb,var(--muted) 24%,var(--panel))}
.mf .ws-band-text{font-weight:600}
.mf .ws-button,.mf .ws-field{fill:var(--panel);stroke:var(--muted);stroke-width:1}
.mf .ws-label{fill:var(--muted)}
.mf .ws-value{fill:color-mix(in srgb,var(--muted) 30%,var(--panel))}
.mf .ws-later{fill:none;stroke:var(--muted);stroke-width:1.2;stroke-dasharray:5 4}
.mf .ws-later-text{fill:var(--muted);font-style:italic}
</style>`;

  // windowSketchSvg({ narrow }): the window at step 4, 460 px wide, or 320 px on a phone. Returns
  // {svg, width, height}, a string by toString().
  function windowSketchSvg(options = {}) {
    const W = options.narrow ? 320 : 460;
    const pad = 10;
    const bar = 24;
    const colW = 156;
    const colX = W - pad - colW;
    const viewX = pad;
    const viewW = colX - 10 - viewX;
    const ix = colX + 8;
    const iw = colW - 16;
    const out = [];
    const rect = (cls, x, y, w, h, rx = 3) => `<rect class="${cls}" x="${fmt(x)}" y="${fmt(y)}" width="${fmt(w)}" height="${fmt(h)}" rx="${rx}"/>`;
    const text = (t, x, y, cls = "", anchor = "start") => textEl([{ t, mono: false }], x, y, cls, anchor);
    // The panel of the step, its name above it.
    let y = bar + pad + 14;
    out.push(text("le panneau, étape 4", colX, y, "ws-name"));
    const panelTop = y + 6;
    y = panelTop + 8;
    const band = rect("ws-band", ix, y, iw, 20);
    const bandText = text("Stopped", ix + iw / 2, y + 14, "ws-band-text", "middle");
    y += 26;
    const bw = (iw - 8) / 3;
    const buttons = ["Start", "Step", "Reset"].map((t, k) => rect("ws-button", ix + k * (bw + 4), y, bw, 20) + text(t, ix + k * (bw + 4) + bw / 2, y + 14, "", "middle"));
    y += 30;
    const measures = ["Simulated time", "Steps", "Effective speed"].map((t, k) => text(t, ix, y + 12 + k * 17, "ws-label") + rect("ws-value", ix + iw - 26, y + 4 + k * 17, 26, 9, 2));
    y += 3 * 17 + 8;
    const speed = text("Speed", ix, y + 12, "ws-label") + rect("ws-field", ix + 48, y, iw - 48, 17);
    y += 24;
    const load = text("Load", ix, y + 12, "ws-label") + rect("ws-field", ix + 48, y + 3, iw - 48, 11, 2);
    y += 24;
    const panelH = y - panelTop;
    // What the next steps add, in dashes.
    const settingsY = y + 8;
    const plotY = settingsY + 34;
    const H = plotY + 64 + pad;
    out.unshift(rect("ws-frame", 1, 1, W - 2, H - 2, 6), `<path class="ws-bar" d="M1 7 Q1 1 7 1 L${fmt(W - 7)} 1 Q${fmt(W - 1)} 1 ${fmt(W - 1)} 7 L${fmt(W - 1)} ${bar} L1 ${bar} Z"/>`,
      textEl([{ t: "QMyWindow", mono: false }], pad + 2, 16, "ws-title"));
    out.push(rect("ws-panel", colX, panelTop, colW, panelH, 5), band, bandText, ...buttons, ...measures, speed, load);
    out.push(rect("ws-later", colX, settingsY, colW, 26), text("les réglages, étape 6", colX + colW / 2, settingsY + 17, "ws-later-text", "middle"));
    out.push(rect("ws-later", colX, plotY, colW, 64), text("le graphique, étape 7", colX + colW / 2, plotY + 36, "ws-later-text", "middle"));
    const viewY = bar + pad;
    const viewH = H - pad - viewY;
    out.push(rect("ws-later", viewX, viewY, viewW, viewH), text("la vue,", viewX + viewW / 2, viewY + viewH / 2 - 2, "ws-later-text", "middle"),
      text("étape 5", viewX + viewW / 2, viewY + viewH / 2 + 14, "ws-later-text", "middle"));
    const label = "Maquette de la fenêtre à l'étape 4. À droite, le panneau, moteur arrêté : son bandeau Stopped, les boutons Start, Step et Reset, ses mesures, la vitesse et la charge. "
      + "En pointillé, ce que les étapes suivantes ajoutent : la vue à gauche, à l'étape 5 ; sous le panneau, les réglages, à l'étape 6, et le graphique, à l'étape 7.";
    const svg = `<svg class="mf ws${options.narrow ? " is-narrow" : ""}" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${fmt(H)}" width="${W}" height="${fmt(H)}" role="img" aria-label="${esc(label)}">${SketchStyle}${out.join("")}</svg>`;
    return { svg, width: W, height: H, toString: () => svg };
  }

  return { flowchartSvg, windowSketchSvg, isNarrow, Sizes, Fallback, Rows, pageKey, pageOf, pieceOf, pieceLines, monoWidth, sansWidth };
}));
