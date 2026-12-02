/*
 * The step-by-step introduction: one notion per step, one element added to
 * the figure per step. The chronograms are drawn from the engine model
 * (engine_model.js), frozen at a chosen instant; only the layers already
 * introduced are drawn, the new one underlined, the others faded.
 *
 * The content of a route lives in its own module (route_b.js, route_c.js),
 * the words explained in place in terms.js. This module lays a step out in
 * two columns: a standard mark in the margin (Marks), its block on the right;
 * the figure spans both columns. A home screen presents the five tools (T-241; the laboratory of the
 * rates since T-353, timing.js).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(null);
  else root.Intro = factory(root);
}(typeof self !== "undefined" ? self : this, function (browser) {
  "use strict";

  const ms = 1000;

  // The two routes, and the words explained in place.
  const RouteC = browser ? browser.RouteC : require("./route_c.js");
  const RouteB = browser ? browser.RouteB : require("./route_b.js");
  const Terms = browser ? browser.Terms : require("./terms.js");
  const Complements = browser ? browser.Complements : require("./complements.js");
  const Routes = {
    b: { key: "b", ...RouteB, name: "par problèmes", kicker: "présentation par problèmes",
         switchTo: "Basculer vers la présentation par problèmes ⇄" },
    c: { key: "c", ...RouteC, name: "par couches", kicker: "présentation par couches",
         switchTo: "Basculer vers la présentation par couches ⇄" },
  };
  // The route shown; its steps and its layers (parts, in route b).
  let route = Routes.c;
  let { Layers, Steps } = route;

  // The marks of the margin: a closed list, in the order of the blocks of a step.
  const Marks = [
    ["layer", "Couche"],
    ["problem", "Problème"],
    ["def", "Définition"],
    ["notation", "Notation"],
    ["text", "Explication"],
    ["example", "Exemple"],
    ["code", "Dans le code"],
    ["uml", "En UML"],
    ["figure", "Dans la figure"],
    ["passage", "Reste ouvert"],
  ];

  // The legend, in columns by theme (doc 22, the visual grammar): each element, its name, its
  // column, and the layer that introduces it when it is not the element itself. Its pictogram is
  // drawn by the same function as in the figure (Glyphs). A column lists only what the figure draws.
  const LegendColumns = [
    ["work", "Travail des fils"],
    ["triggers", "Déclencheurs"],
    ["queue", "Files et signaux"],
    ["box", "La case"],
    ["states", "États de marche et repères"],
  ];
  const Legend = [
    ["step", "pas, avec son numéro", "work"],
    ["copy", "copie : l'état figé, emballé dans un instantané", "work"],
    ["slot", "réception de ce qui vient du moteur : un avis, un état de marche", "work"],
    ["paint", "dessin, avec le numéro du pas dessiné", "work"],
    ["action", "traitement d'une action, son nom dedans, ou au-dessus s'il n'y tient pas", "work", "click"],
    ["gil", "prêt, attend le GIL", "work"],
    ["numpy", "partie numpy d'un pas : elle rend le GIL", "work", "gil"],
    ["wait", "bloqué dans un appel : attend la fin du fil du moteur", "work"],
    ["written", "méthode écrite : son nom sous un bloc de son genre", "work", "methods"],
    ["provided", "méthode fournie par la bibliothèque, au traitement", "work", "methods"],
    ["tick", "réveil du tic : une minuterie", "triggers"],
    ["poll", "réveil de la minuterie de l'interface : la période de livraison", "triggers"],
    ["click", "utilisateur : un clic", "triggers"],
    ["code", "code de l'application : son exécution n'est pas dessinée", "triggers", "click"],
    ["signal", "signal en file, d'un fil à l'autre, de la couleur du travail qui l'émet", "queue", "arrowUp"],
    ["paintRequest", "demande de dessin : le fil se la poste", "queue"],
    ["drain", "livraison : l'interface se la poste à un réglage du flux ou de la période ; elle prend ce qui attend dans la case", "queue"],
    ["direct", "signal émis en appel direct, sans file : ses slots s'exécutent aussitôt ; son nom en italique après le losange, ou relié à lui par un trait", "queue"],
    ["ignored", "avis ignoré : traité après shutdown()", "queue", "finished"],
    ["clickWait", "attente dans la file, jusqu'au traitement", "queue"],
    ["box", "instantané, avec le numéro de son pas", "box"],
    ["lost", "remplacé sans avoir été pris", "box", "box"],
    ["queued", "une file qui garderait tout, jamais dans le moteur : ×n, le nombre d'instantanés en attente", "box", "box"],
    ["boxEmpty", "case vide, son instantané pris par l'interface", "box", "box"],
    ["put", "dépôt : le moteur écrit, sous verrou", "box", "box"],
    ["take", "prise : l'interface lit et vide, sous verrou", "box", "box"],
    ["states", "état de marche du moteur : En marche, Arrêté, Erreur", "states"],
    ["timerOff", "minuterie du moteur arrêtée, jusqu'à l'accusé", "states"],
    ["finished", "fil du moteur terminé", "states"],
    ["exception", "exception levée, à la fin de la méthode qui la lève", "states", "states"],
    ["owed", "pas faits par un tic, dus selon la vitesse", "states"],
    ["deadline", "limite du tic", "states"],
  ];
  // The layers of the signals in a queue, one drawing for all (doc 22), and the names they add.
  const SignalLayers = ["arrowUp", "arrowDown", "request", "ack"];
  // The elements that have a pictogram (Glyphs, in the drawing part): those of the legend, and the
  // signals one by one, for the chips of the texts.
  const GlyphKeys = new Set([...Legend.map(([key]) => key), ...SignalLayers, "signalBoth", "waitBoth", "waitEngine"]);

  // The configuration of the engine goes in one command, _configRequested, whatever the field changed
  // (T-670); the parameters, in _parametersRequested.
  const UserCommands = new Set(["_startRequested", "_pauseRequested", "_togglePauseRequested", "_stepRequested", "_tickRequested",
                                "_resetRequested", "_modificationRequested", "_configRequested", "_parametersRequested"]);
  // The signals of the interface that the flows add: drawn as the commands, each on its own layer,
  // so that a figure can introduce it; and the change of flow, a command.
  const FlowLayers = { _snapshotRequested: "request", _acknowledgeRequested: "ack" };
  const DrawnCommands = new Set([...UserCommands, ...Object.keys(FlowLayers)]);
  // The signals of the engine thread to the interface, all drawn, and their label in the figure.
  const SignalNames = { deliveryReady: "avis", runStateChanged: "état de marche", errorOccurred: "erreur" };
  // The commands of the interface to the engine, and their label in the figure.
  const CommandNames = { _startRequested: "démarrer", _pauseRequested: "pause", _togglePauseRequested: "pause ou reprise",
                         _stepRequested: "un pas", _tickRequested: "un tic", _resetRequested: "réinitialiser", _modificationRequested: "modifier",
                         _configRequested: "configuration", _parametersRequested: "paramètres",
                         _snapshotRequested: "demande d'instantané", _acknowledgeRequested: "accusé" };
  // A change of the configuration is named by its field, when it changes only one (the model of the
  // engine gives them, in `changed`).
  const ConfigFieldNames = { speed: "vitesse", tickPeriod: "tic", deliveryPeriod: "livraison", deliveryPolicy: "flux" };
  const commandName = (m) => (m.name === "_configRequested" && m.changed && m.changed.length === 1
    ? ConfigFieldNames[m.changed[0]] || CommandNames[m.name] : CommandNames[m.name]);
  // The least gap between two vertical arrows or accesses of a chronogram, in pixels (the legend
  // says that they are moved apart, without the number).
  const MinArrowGap = 7;
  // The dots of the commands on the queue line of the engine, 12 px apart (commandArrivals).
  const ArrivalGap = 12;
  // The farthest a name of a signal may stand from its arrow, in pixels (doc 44, n° 1).
  const FarName = 40;
  // Every arrow of a chronogram has the same head and the same line; every dot, the same radius.
  const ArrowHead = 9;
  const ArrowLine = 2.5;
  const Dot = 4.5;
  // The drop of the diamond of a direct call under the bottom of its block (doc 44, n° 7); the name
  // of its signal within DirectNear px of it needs no leader; further, a square leader runs
  // DirectLeaderDrop px under the bottom of the block, under the row of the names (doc 45, n° 4).
  const DirectDrop = 4;
  const DirectNear = 12;
  const DirectLeaderDrop = 16;
  // The second row of names, under the first (C 27, task 15, n° 1).
  const SecondNameRow = 13;
  // The font of the titles of the lanes, and the room a title takes from the left edge: its plate,
  // its tab or its frame, and half a triangle (doc 40, n° 1).
  const TitleFont = "600 11.5px 'IBM Plex Sans', system-ui, sans-serif";
  const TitleRoom = 20;
  const Names = { step: "pas", copy: "copie", slot: "réception", paint: "dessin", click: "clic", reset: "réinit.", modify: "modif.", gil: "", wait: "attend" };

  // ====== Worlds ======

  // The trigger of an action of a scenario, from its label: "clic…" comes from the user; any other
  // label (démarrer, at the start of a figure) from the code of the application. The block that
  // handles it is named after the action, never after its trigger.
  const sourceOf = (label) => (label.startsWith("clic") ? "user" : "code");
  const actionName = (label) => label.replace(/^clic : /, "");

  // A live world keeps only the start of the scenario: its later events come from the reader,
  // or from the simulated events of the live mode.
  function buildWorld(M, chrono, isLive = false) {
    const settings = Object.assign({ tick: 16, speed: 1, delivery: 16, policy: "OnDemand" }, chrono.settings);
    const w = new M.World(chrono.construct ? { ...chrono.options, construction: true } : chrono.options);
    // The settings before the origin serve their drain in the setting itself (Facade.drainAtOnce):
    // the box is still empty there, and the event of a drain that delivers nothing would shift every
    // instant of the figure by its dispatch. The settings of the live mode post it, drawn.
    const setup = function* (engine) {
      engine.drainAtOnce = true;
      yield* engine.setTickPeriod(settings.tick);
      yield* engine.setSpeed(settings.speed);
      yield* engine.setDeliveryPolicy(settings.policy);
      yield* engine.setDeliveryPeriod(settings.delivery);
      engine.drainAtOnce = false;
    };
    if (chrono.construct) {
      // The construction of the engine is the origin (layer 5): nothing is pruned; the block of the
      // construction, its request and the delivery of state 0 are drawn. The settings given are
      // lines of main(), right after the constructor: without cost, and only those given (the flow
      // and the period of delivery keep the defaults of the engine).
      const given = function* (engine) {
        if ("tick" in chrono.settings) yield* engine.setTickPeriod(chrono.settings.tick);
        if ("speed" in chrono.settings) yield* engine.setSpeed(chrono.settings.speed);
      };
      w.advanceTo(w.options.clickCost);
      const cost = w.options.clickCost;
      w.options.clickCost = 0;
      w.user("réglages", given, "code");
      w.advanceTo(w.now + 0.05 * ms);
      w.options.clickCost = cost;
      w.startedAt = 0;
      for (const [at, label, action, cost] of chrono.actions || []) {
        if (!isLive || label === "démarrer") w.at(at * ms, label, action, sourceOf(label), cost === undefined ? null : cost);
      }
      w.pendingEffects = isLive ? [] : (chrono.effects || []).map(([at, effect]) => ({ at: at * ms, effect }));
      return w;
    }
    if (isLive) {
      // The live window opens on its origin: the settings take no time, and the origin waits until
      // both threads rest, after the delivery of state 0. Otherwise the commands of the settings,
      // the first delivery and the first start would pile up in the first milliseconds, pushed
      // apart by MinArrowGap far from their true instants. A frozen figure opens later and does
      // not see them.
      const cost = w.options.clickCost;
      w.options.clickCost = 0;
      w.user("réglages", setup, "code");
      w.advanceTo(1 * ms);
      w.options.clickCost = cost;
      const rests = () => w.threads().every((th) => th.gen === null && th.queue.length === 0 && th.batch.length === 0);
      while (!rests() && w.now < 80 * ms) w.advanceTo(w.now + 0.5 * ms);
    } else {
      w.user("réglages", setup, "code");
      w.advanceTo(1 * ms);
    }
    w.prune(Infinity);
    w.startedAt = w.now;
    // An action may carry its own cost, a fourth element in microseconds (task 11, n° 6).
    for (const [at, label, action, cost] of chrono.actions || []) {
      if (!isLive || label === "démarrer") w.at(w.startedAt + at * ms, label, action, sourceOf(label), cost === undefined ? null : cost);
    }
    w.pendingEffects = isLive ? [] : (chrono.effects || []).map(([at, effect]) => ({ at: w.startedAt + at * ms, effect }));
    return w;
  }

  function advance(w, time) {
    while (w.now < time) {
      const next = w.pendingEffects.length ? Math.min(time, w.pendingEffects[0].at) : time;
      w.advanceTo(next);
      while (w.pendingEffects.length && w.now >= w.pendingEffects[0].at) w.pendingEffects.shift().effect(w);
      if (next === time) break;
    }
  }

  // ====== Markup of the texts ======

  // A small formula language, rendered in MathML:
  //   a single letter is a variable (italic); a longer word is text; Δt and Δτ are one symbol;
  //   x_k, x_{k+1}, x^T (an upright T: the transpose); {…} groups;
  //   \bold{s} a vector (bold italic); \frac{a}{b}; \vec{a; b} a column vector in brackets.
  const Letter = /[A-Za-zα-ωΑ-Ω]/;

  function mathml(source) {
    let i = 0;
    const skip = () => {
      while (source[i] === " ") i += 1;
    };
    const expect = (c) => {
      if (source[i] !== c) throw new Error(`formula "${source}": "${c}" expected at ${i}`);
      i += 1;
    };
    const group = () => {
      skip();
      if (source[i] !== "{") return atom();
      i += 1;
      const body = sequence("}");
      expect("}");
      return `<mrow>${body}</mrow>`;
    };
    const atom = () => {
      skip();
      const c = source[i];
      if (c === "\\") {
        const name = /^\\([a-z]+)/.exec(source.slice(i))[1];
        i += name.length + 1;
        if (name === "bold") {
          expect("{");
          const letter = source[i];
          i += 1;
          expect("}");
          return `<mi>${String.fromCodePoint(0x1d482 + letter.charCodeAt(0) - 97)}</mi>`;
        }
        if (name === "frac") return `<mfrac>${group()}${group()}</mfrac>`;
        if (name === "vec") {
          expect("{");
          const rows = [];
          for (;;) {
            rows.push(sequence(";}"));
            if (source[i] === ";") i += 1;
            else break;
          }
          expect("}");
          const table = rows.map((row) => `<mtr><mtd>${row}</mtd></mtr>`).join("");
          return `<mrow><mo>[</mo><mtable>${table}</mtable><mo>]</mo></mrow>`;
        }
        throw new Error(`formula "${source}": unknown command \\${name}`);
      }
      if (c === "{") return group();
      if (c === "Δ") {
        i += 2;
        return `<mrow><mi mathvariant="normal">Δ</mi><mi>${source[i - 1]}</mi></mrow>`;
      }
      if (Letter.test(c)) {
        let word = "";
        while (i < source.length && Letter.test(source[i])) word += source[i++];
        return word.length === 1 ? `<mi>${word}</mi>` : `<mtext>&nbsp;${word}&nbsp;</mtext>`;
      }
      if (/[0-9]/.test(c)) {
        let number = "";
        while (i < source.length && /[0-9]/.test(source[i])) number += source[i++];
        return `<mn>${number}</mn>`;
      }
      i += 1;
      // Parentheses and brackets of a formula keep their size and hug their content;
      // only the brackets of a column vector (\vec) stretch.
      if ("()[]".includes(c)) return `<mo stretchy="false" lspace="0" rspace="0">${c}</mo>`;
      return `<mo>${{ "-": "−", "*": "·" }[c] || c}</mo>`;
    };
    const item = () => {
      let base = atom();
      for (;;) {
        skip();
        if (source[i] === "_") {
          i += 1;
          base = `<msub>${base}${group()}</msub>`;
        } else if (source[i] === "^") {
          i += 1;
          skip();
          const exponent = source[i] === "T" ? (i += 1, `<mi mathvariant="normal">T</mi>`) : group();
          base = `<msup>${base}${exponent}</msup>`;
        } else {
          return base;
        }
      }
    };
    function sequence(stops) {
      let out = "";
      for (skip(); i < source.length && !stops.includes(source[i]); skip()) out += item();
      return out;
    }
    const body = sequence("");
    // A fraction keeps its full size inside a sentence.
    return body.includes("<mfrac>") ? `<math displaystyle="true">${body}</math>` : `<math>${body}</math>`;
  }

  // A known element is faded (--faded-alpha, --faded-filter); the new element of a step keeps its
  // colour and is underlined in the colour of the new (--novelty), in the figure, the legend and the
  // texts.
  const faded = () => ({ alpha: Number(css("--faded-alpha")) || 0.55, filter: css("--faded-filter") || "none" });

  // How a layer looks in the figure of a step: new, faded (already known), or as in the legend.
  function lookOf(chrono, element) {
    const entry = Legend.find(([key]) => key === element);
    const layer = (entry && entry[3]) || element;
    if (!chrono || chrono.fresh === null || chrono.fresh === undefined) return "plain";
    const fresh = Array.isArray(chrono.fresh) ? chrono.fresh : [chrono.fresh];
    return fresh.includes(layer) ? "fresh" : "faded";
  }

  // A pictogram of the grammar, painted later by the drawing functions of the figure (paintGlyphs):
  // faded for a known element, in its own colour otherwise.
  const glyphHtml = (glyph, look) => `<canvas class="glyph" data-glyph="${glyph}" data-look="${look}" aria-hidden="true"></canvas>`;

  // The figure whose colours the chips of the texts follow (set while a step is laid out).
  let chipChrono = null;

  // @layer{text}: the label of a figure element, as a chip with its pictogram, drawn as in the
  // figure; when the element is new, the chip is marked.
  function chip(layer, text) {
    const look = lookOf(chipChrono, layer);
    const glyph = GlyphKeys.has(layer) ? glyphHtml(layer, look) : "";
    return `<span class="chip${look === "fresh" ? " is-fresh" : ""}">${glyph}<span class="nm">${text}</span></span>`;
  }

  // Formulas first, then chips, then the tooltips: each pass leaves no braces for the next.
  function markup(source) {
    return source
      .replace(/\[\[(.+?)\]\]/g, (_, body) => mathml(body))
      // A chip and the punctuation after it stay on one line (doc 40, n° 26).
      .replace(/@(\w+)\{([^{}]*)\}( [;:!?])?/g, (_, layer, text, after) => (after
        ? `<span class="tie">${chip(layer, text)}\u00a0${after.trim()}</span>` : chip(layer, text)))
      // An elided article before a term stays with it on one line (« l'interpréteur », doc 37, n° 15).
      .replace(/(\b(?:[lLdDjJ]|qu|Qu)')?\{([^{}|]+)(?:\|([^{}]+))?\}/g, (_, elided, shown, key) => {
        const term = (key || shown).toLowerCase();
        if (!Terms[term]) return (elided || "") + shown;
        const button = `<button type="button" class="term" data-term="${term}">${shown}</button>`;
        return elided ? `<span class="tie">${elided}${button}</span>` : button;
      })
      // A colon or a semicolon never starts a line: a no-break space before it, in the text only,
      // never in an attribute (doc 59, n° 15).
      .replace(/(^|>)([^<]*)/g, (_, edge, text) => edge + text.replace(/ ([:;])(?=\s|$)/g, "\u00a0$1"));
  }

  // The actions a step offers, and the order in which the simulated events replay them
  // (`order`, indices of the buttons; all of them in turn by default). A button is
  // [text, action, enabled]: `enabled(w)`, when given, reads the state the interface knows
  // (`w.facade.runState`, set by runStateChanged), as the control panel of the engine does; a fourth
  // element, `pressed(w)`, keeps the button of the current choice pressed (the flow).
  // `labels` names the groups of buttons: [[index of the first button, text]].
  const known = (state) => (w) => w.facade.runState === state;
  const clickButton = ["Cliquer", (w) => w.at(w.now, "clic", () => {})];
  // A change of speed: a click whose command carries the factor. The live mode shows one slider for
  // all of them (doc 18, task 8, n° 1); the simulated events replay these buttons and move it.
  const speedText = (factor) => `×${String(factor).replace(".", ",")}`;
  const speedButton = (factor) => Object.assign(
    [speedText(factor), (w) => w.at(w.now, `clic : vitesse ${speedText(factor)}`, (e) => e.setSpeed(factor))], { speed: factor });
  const speedButtons = [1, 2, 3].map(speedButton);
  const halfSpeedButton = speedButton(0.5);
  const startButton = ["Démarrer", (w) => w.at(w.now, "clic : démarrer", (e) => e.start()), known("Stopped")];
  const pauseButton = ["Pause", (w) => w.at(w.now, "clic : pause", (e) => e.pause()), known("Running")];
  const resetButton = ["Réinitialiser", (w) => w.at(w.now, "clic : réinitialiser", (e) => e.reset())];
  // Not a command: the next step of the simulation raises an exception.
  const failButton = ["Lever une exception", (w) => { w.simulation.failNext = true; }, known("Running")];
  const Commands = "Commandes du moteur :";
  // A flow: the button of the current one stays pressed. The change is a command: a queued signal
  // to the worker, then the interface restarts its own delivery.
  const policyButton = (text, policy) => [text, (w) => w.at(w.now, `clic : flux ${text.toLowerCase()}`, (e) => e.setDeliveryPolicy(policy)),
                                          undefined, (w) => w.facade.policy === policy];
  const pushedButton = policyButton("Poussé", "Latest");
  const pulledButton = policyButton("Tiré", "OnDemand");
  const lockstepButton = policyButton("Synchrone", "Lockstep");
  // A delivery period: 0 delivers as fast as possible; the button of the current one stays pressed.
  const periodButton = (text, period) => [text, (w) => w.at(w.now, `clic : livraison ${text}`, (e) => e.setDeliveryPeriod(period)),
                                          undefined, (w) => w.facade.deliveryPeriodMs === period];
  const periodButtons = [periodButton("au plus vite", 0), periodButton("16 ms", 16), periodButton("40 ms", 40)];
  const LiveKinds = {
    click: { every: 23, buttons: [clickButton] },
    // A speed under x1 too (C 7): one step, then two, the remainder alternating.
    speed: { every: 90, labels: [[1, "Vitesse :"]], buttons: [clickButton, halfSpeedButton, ...speedButtons], order: [1, 3, 2] },
    overview: {
      every: 30,
      labels: [[1, "Vitesse :"], [4, "Flux :"], [7, "Livraison :"], [10, Commands], [13, "Dans step() :"]],
      buttons: [clickButton, ...speedButtons, pushedButton, pulledButton, lockstepButton, ...periodButtons,
                startButton, pauseButton, resetButton, failButton],
      // Clicks and speeds while running, a pause and a start, then an exception and its reset; then a
      // tour of the flows and periods, back to the pulled flow at 16 ms.
      order: [0, 2, 0, 11, 0, 10, 0, 3, 0, 13, 12, 10, 0, 1, 4, 0, 7, 0, 6, 0, 5, 9, 0, 8],
    },
    commands: { every: 60, labels: [[0, Commands]], buttons: [startButton, pauseButton], order: [1, 0] },
    // The engine stopped at the origin (layer 5, a click starts it): started first.
    stopped: { every: 60, labels: [[0, Commands]], buttons: [startButton, pauseButton], order: [0, 1] },
    // The commands, spaced out for drawings of 30 ms: the interface learns the state later.
    pushed: { every: 90, labels: [[0, Commands]], buttons: [startButton, pauseButton], order: [1, 0] },
    // Pushed, then pulled again: the copies of every tick, then the copies on request.
    pulled: { every: 90, labels: [[0, "Flux :"], [2, Commands]], buttons: [pushedButton, pulledButton, startButton, pauseButton], order: [0, 1] },
    // The periods, then the pushed flow, whose notices are ignored with a period, then back.
    delivery: { every: 90, labels: [[0, "Livraison :"], [3, "Flux :"], [6, Commands]],
                buttons: [...periodButtons, pushedButton, pulledButton, lockstepButton, startButton, pauseButton], order: [0, 2, 1, 3, 4] },
    // The three flows in turn, back to the synchronous one.
    lockstep: { every: 90, labels: [[0, "Flux :"], [3, Commands]], buttons: [pushedButton, pulledButton, lockstepButton, startButton, pauseButton], order: [1, 0, 2] },
    states: {
      every: 40,
      labels: [[0, Commands], [3, "Dans step() :"]],
      buttons: [startButton, pauseButton, resetButton, failButton],
      // A pause and a start, then an exception and its reset, and a start again.
      order: [1, 0, 3, 2, 0],
    },
  };
  // The tooltip of each button of the reader (task 12, n° 9: every interactive button has one), by
  // its text; the speed has its slider (speedSlider).
  const ActionTips = {
    "Cliquer": "Un clic de l'utilisateur : un événement de plus dans la file de l'interface",
    "Démarrer": "La commande démarrer, en file vers le fil du moteur ; offerte quand l'interface sait le moteur Arrêté",
    "Pause": "La commande pause, en file vers le fil du moteur ; offerte quand l'interface sait le moteur En marche",
    "Réinitialiser": "La commande réinitialiser, en file vers le fil du moteur : la simulation revient à son état initial ; ses paramètres restent",
    "Lever une exception": "Le prochain step() lève une exception ; offert quand l'interface sait le moteur En marche",
    "Poussé": "Flux poussé : le moteur copie l'état après chaque tic qui a fait au moins un pas",
    "Tiré": "Flux tiré : le moteur copie l'état pour répondre à une demande de l'interface",
    "Synchrone": "Flux synchrone : un pas par tic, puis le moteur attend l'accusé de l'interface",
    "au plus vite": "Période de livraison nulle : la livraison au plus vite",
    "16 ms": "Période de livraison de 16 ms, le défaut du moteur",
    "40 ms": "Période de livraison de 40 ms",
    "simulés": "Les événements se rejouent seuls, en cycle ; vos boutons restent inactifs",
    "les miens": "Vos événements : chaque bouton envoie le sien, quand vous le choisissez",
  };

  // A snippet of code: one line per row; a line starting with "+" is new in the step, its text
  // marked: the code and its comment, not the indentation nor the spaces that align the comment.
  // In a line already seen, {+...+} marks its new part only.
  function codeHtml(source) {
    const escape = (text) => text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const parts = (text) => text.split(/\{\+(.*?)\+\}/)
      .map((part, i) => (i % 2 ? `<span class="u">${escape(part)}</span>` : escape(part))).join("");
    return source.split("\n").map((line) => {
      const isNew = line.startsWith("+");
      const text = isNew ? line.slice(1) : line;
      if (!isNew && text.includes("{+")) return `<span class="ln new">${parts(text)}</span>`;
      if (!isNew || !text.trim()) return `<span class="ln">${escape(text) || " "}</span>`;
      const indent = text.length - text.trimStart().length;
      const marked = text.slice(indent).split(/(\s{2,}(?=#))/)
        .map((part, i) => (i % 2 ? part : `{+${part}+}`)).join("");
      return `<span class="ln new">${text.slice(0, indent)}${parts(marked)}</span>`;
    }).join("");
  }

  // The button replayed by the simulated event number `cursor`.
  function simulatedButton(kind, cursor) {
    const order = kind.order || kind.buttons.map((_, i) => i);
    return kind.buttons[order[cursor % order.length]];
  }

  // Layer 5 (doc 22, §2: on a block, the name of its method): what each piece of work runs. A
  // written method (the simulation, the view) in bold, under one block of its kind; a method that
  // the engine provides, in italics, at the handling of its command or of its tick; a signal
  // emitted in a direct call, with a diamond, at its instant. One name per kind and per thread:
  // the most recent one that has room, in this order of priority (the signals of chrono.signals,
  // the rare written methods, the others, the signals, the provided methods, the tick); never two
  // names that overlap.
  // `x(t)` places an instant, `measure(font, text)` gives the width of a text, `directX(t)` the
  // place of a diamond (directPx).
  // The view derives from QSimulationView (T-160, V2b): it writes paintState() only; showSnapshot(),
  // the slot of the reception, is provided by the base.
  const WrittenMethods = { step: "step()", copy: "frozenState()", reset: "reset()", modify: "modification(simulation)",
                           paint: "paintState()" };
  const ProvidedBlocks = { slot: "showSnapshot()" };
  // The configuration of the engine reaches its thread in one signal, whatever the field changed: the
  // worker applies it by applyConfig() (T-670, SPEC_configuration §2.4); the parameters, by applyParameters().
  const ProvidedSlots = { _startRequested: "startRunning()", _pauseRequested: "pauseRunning()", _togglePauseRequested: "togglePause()",
                          _stepRequested: "stepOnce()", _tickRequested: "tickOnce()", _configRequested: "applyConfig()", _parametersRequested: "applyParameters()",
                          _snapshotRequested: "deliverOnDemand()", _acknowledgeRequested: "acknowledgeSnapshot()",
                          _resetRequested: "resetSimulation()", _modificationRequested: "modifySimulation()" };
  const NameFonts = { written: "700 10px 'IBM Plex Mono', ui-monospace, monospace", provided: "italic 10px 'IBM Plex Mono', ui-monospace, monospace",
                      signal: "italic 10px 'IBM Plex Mono', ui-monospace, monospace" };
  // The methods that an action of the application runs, under its block: written in bold,
  // provided in italics; `wait` puts a name at the start of the blocking wait of the same handler
  // (shutdown() waits there).
  const ActionMethods = {
    construire: [{ text: "QSimulationEngine()", written: false }],
    fermer: [{ text: "closeEvent()", written: true }, { text: "shutdown()", written: false, at: "wait" }],
  };
  // The three blues of the interface (doc 18, task 12, n° 31; doc 22): its own work (the drawing,
  // its request, the take, the timer of the delivery), the reception of what comes from the engine
  // (a notice, a state), the handling of an action (of the user or of the code). The work of a block
  // of the interface, from its kind; of a handler, from the message that started it.
  const GuiWork = { slot: "in", click: "act", wait: "act", paint: "own" };
  const guiTone = (c, work) => ({ in: c.guiIn, act: c.guiAct }[work] || c.gui);
  function workOfSpan(w, spanId) {
    const span = spanId === null || spanId === undefined ? null : w.spans.find((s) => s.id === spanId);
    const cause = span ? span.cause : null;
    return cause === "click" ? "act" : cause === "notification" ? "in" : "own";
  }

  // The receptions of the state and of the error by QSimulationEngine (layer 5): a few
  // microseconds of work, drawn as a thin block of reception, after the arrow of their notice. A
  // notice ignored after shutdown() has no reception.
  const ThinReception = 3;
  const ThinNotices = new Set(["runStateChanged", "errorOccurred"]);
  function thinReceptions(w, chrono, now, arrows, x) {
    if (!chrono.methods || !chrono.layers.includes("slot") || !chrono.layers.includes("direct")) return [];
    const from = now - chrono.window * ms;
    const out = [];
    for (const s of w.spans) {
      if (s.th !== "gui" || !ThinNotices.has(s.name) || s.message === null || s.start > now || s.start < from) continue;
      const message = w.messages.find((m) => m.id === s.message);
      if (!message || message.ignored) continue;
      const arrow = arrows.find((a) => a.op === "signal" && a.m.id === s.message);
      out.push({ span: s, px: Math.max(x(s.start), arrow ? arrow.px : -Infinity) });
    }
    return out;
  }
  // The place of each diamond (a signal emitted in a direct call): under the thin reception that
  // emits it, or after the take at its instant; two diamonds emitted together side by side, in
  // their order.
  const DirectGap = 9;
  function directPlaces(w, now, arrows, x, thin) {
    const places = new Map();
    let last = -Infinity;
    for (const m of w.marks) {
      if (m.kind !== "direct" || m.at > now) continue;
      const r = thin.find((t) => t.span.start <= m.at && (t.span.end === null || m.at <= t.span.end));
      let px = r ? r.px + ThinReception / 2 : directPx(arrows, m.at, x);
      if (px - last < DirectGap) px = last + DirectGap;
      places.set(m, px);
      last = px;
    }
    return places;
  }

  function methodNames(w, chrono, now, x, measure, directX = (m) => x(m.at)) {
    const has = (layer) => chrono.layers.includes(layer);
    const from = now - chrono.window * ms;
    const width = x(now);
    const candidates = [];
    if (has("direct")) {
      for (const m of w.marks) {
        // A signal that the figure is about (chrono.signals) is named first; the others after the
        // written methods, which the layer is about.
        // A signal named after the methods of the actions (chrono.signalsAfter) may go further from
        // its diamond: at C 27, shutDownChanged after closeEvent() and shutdown() (doc 44, n° 13).
        const first = (chrono.signals || []).includes(m.name);
        const after = (chrono.signalsAfter || []).includes(m.name);
        // A signal named on a second row of names (chrono.secondNames), joined to its diamond by a
        // square leader: at C 27, errorOccurred, whose diamond is followed by three others too close
        // for its name (doc 46, n° 4; task 15, n° 1).
        const second = (chrono.secondNames || []).includes(m.name);
        if (m.kind === "direct" && m.at >= from && m.at <= now) {
          candidates.push({ th: "gui", at: m.at, mark: m, text: m.name, direct: true, rank: first || second ? 0 : after ? 0.95 : 1.75, far: after, second, work: workOfSpan(w, m.span) });
        }
      }
    }
    for (const b of w.blocks) {
      // A figure may name a written method after its own code (chrono.names: the function given
      // to modify(), for instance).
      const text = (chrono.names || {})[b.kind] || WrittenMethods[b.kind] || ProvidedBlocks[b.kind];
      if (!text || !b.first || !has(layerOf(b)) || b.start < from || b.end === null || b.end > now) continue;
      // A rare method (one block in the window) comes before the frequent ones; a provided one after.
      const written = !ProvidedBlocks[b.kind] || Boolean((chrono.names || {})[b.kind]);
      candidates.push({ th: b.th, at: b.start, end: b.end, text, written, rank: !written ? 2 : b.kind === "reset" || b.kind === "modify" ? 1 : 1.5, work: GuiWork[b.kind] || "own" });
    }
    for (const b of w.blocks) {
      const methods = b.kind === "click" && b.first ? ActionMethods[actionName(b.label || "")] : null;
      if (!methods || !has("methods") || b.start < from || b.start > now) continue;
      for (const method of methods) {
        const wait = method.at === "wait" ? w.blocks.find((o) => o.kind === "wait" && o.span === b.span) : null;
        if (method.at === "wait" && (!wait || wait.start > now)) continue;
        candidates.push({ th: b.th, at: wait ? wait.start : b.start, text: method.text, written: method.written,
                          rank: 0.9 + methods.indexOf(method) * 0.01, chain: true, work: "act" });
      }
    }
    for (const m of w.messages) {
      const text = ProvidedSlots[m.name];
      if (!text || m.from === m.to || m.handled === null || m.handled < from || m.handled > now) continue;
      if (!has(FlowLayers[m.name] || "arrowDown") || !DrawnCommands.has(m.name)) continue;
      candidates.push({ th: "engine", at: m.handled, text, rank: 2 });
    }
    if (has("tick")) {
      for (const f of w.timerFires) if (f.name === "runTick" && f.at >= from && f.at <= now) candidates.push({ th: "engine", at: f.at, text: "runTick()", rank: 3 });
    }
    candidates.sort((a, b) => a.rank - b.rank || b.at - a.at);
    const named = new Set();
    const taken = { gui: [], engine: [] };
    const placed = [];
    // The diamonds hang under the blocks of the interface, into the row of the names (DirectDrop,
    // doc 44, n° 7): a name there starts after the diamond it would meet.
    const diamonds = has("direct") ? w.marks.filter((m) => m.kind === "direct" && m.at >= from && m.at <= now).map(directX) : [];
    // The band of the finished engine thread covers its lane: a name of that thread ends before it
    // (doc 44, n° 13).
    const ended = has("finished") ? w.marks.find((m) => m.th === "engine" && m.kind === "finished" && m.at <= now) : null;
    const bandX = ended ? x(ended.at) : Infinity;
    const clearOf = (lx, tw) => {
      for (let k = 0; k < 4; k += 1) {
        const hit = diamonds.filter((d) => lx - 2 < d + 5 && lx + tw + 2 > d - 5);
        if (!hit.length) break;
        lx = Math.max(...hit) + 7;
      }
      return lx;
    };
    const second = [];
    for (const n of candidates) {
      const key = `${n.th}:${n.text}`;
      if (named.has(key) || !taken[n.th]) continue;
      const px = n.direct ? directX(n.mark) : x(n.at);
      const font = n.written ? NameFonts.written : n.direct ? NameFonts.signal : NameFonts.provided;
      let text = n.text;
      let tw = measure(font, text);
      // The second row: no diamond hangs there; the name starts 6 px after its leader. Its leader
      // goes down through the first row: no name of that row crosses it.
      // A name of the first row over the leader: the leader starts under that row (short). Too close
      // to the right edge, the name goes to the left of its leader.
      const onSecond = () => {
        const sx = px + 6 + tw <= width - 2 ? px + 6 : px - 6 - tw;
        const short = taken.gui.some(([a, b]) => px > a - 2 && px < b + 2);
        const lo = Math.min(px, sx);
        const hi = Math.max(px, sx + tw);
        if (px < 2 || sx < 2 || !second.every(([a, b]) => hi + 6 < a || lo - 6 > b)) return false;
        second.push([lo, hi]);
        if (!short) taken.gui.push([px - 1, px + 1]);
        named.add(key);
        placed.push({ ...n, text, px, lx: sx, tw, font, written: false, direct: true, onDiamond: false, joined: false, second: true, short });
        return true;
      };
      if (n.second) {
        onSecond();
        continue;
      }
      let lx = px + 3;
      // A method of a chain that would overlap the previous one is written right after it, with
      // its leader line still at its own instant.
      if (n.chain) {
        const before = taken[n.th].filter(([a, b]) => a <= px + 6 && b + 6 > px);
        if (before.length) lx = Math.max(...before.map(([, b]) => b)) + 8;
      }
      // A name moved past a diamond, or written after the previous method of its chain, may go
      // further from its instant than the others.
      if (n.th === "gui") lx = clearOf(lx, tw);
      if (n.th === "engine" && lx < bandX && lx + tw > bandX - 3) lx = bandX - 3 - tw;
      // The name of a method moved before the start of its block would name the block before it: an
      // older block of its kind is tried (doc 45, n° 6). Moved past its end, it is joined to it.
      if (n.end !== undefined && n.end !== null && lx < px - 2) continue;
      // A signal named after the methods of the actions goes after the names it would overlap.
      if (n.far) {
        for (let k = 0; k < 4; k += 1) {
          const hit = taken[n.th].filter(([a, b]) => !(lx + tw + 6 < a || lx - 6 > b));
          if (!hit.length) break;
          lx = Math.max(...hit.map(([, b]) => b)) + 8;
        }
      }
      const fits = (at) => !(px < 2 || at < 2 || at + tw > width - 2 || at - px > (n.far ? 200 : n.chain ? 140 : 90))
        && taken[n.th].every(([a, b]) => at + tw + 6 < a || at - 6 > b);
      // A signal named after the methods of its action that finds no room (C 27 on a phone): the
      // provided method of the chain, already named by the text, gives it its place (doc 46, n° 5;
      // task 15, n° 2).
      // With a second row (C 27), it goes there first (doc 46, n° 5, its first option).
      if (!fits(lx) && n.far && chrono.secondNames && onSecond()) continue;
      if (!fits(lx) && n.far) {
        const yielding = placed.filter((o) => o.chain && !o.written && o.th === n.th);
        const kept = taken[n.th].filter(([a, b]) => !yielding.some((o) => a === Math.min(o.px, o.lx) && b === o.lx + o.tw));
        const saved = taken[n.th];
        taken[n.th] = kept;
        lx = clearOf(px + 3, tw);
        for (let k = 0; k < 4; k += 1) {
          const hit = taken[n.th].filter(([a, b]) => !(lx + tw + 6 < a || lx - 6 > b));
          if (!hit.length) break;
          lx = Math.max(...hit.map(([, b]) => b)) + 8;
        }
        if (yielding.length && fits(lx)) {
          for (const o of yielding) {
            placed.splice(placed.indexOf(o), 1);
            named.delete(`${o.th}:${o.text}`);
          }
        } else {
          taken[n.th] = saved;
          continue;
        }
      }
      if (!fits(lx)) continue;
      taken[n.th].push([Math.min(px, lx), lx + tw]);
      named.add(key);
      // A name whose instant carries a diamond hangs from it: no leader line through the diamond.
      const onDiamond = n.th === "gui" && diamonds.some((d) => Math.abs(d - px) < 5);
      // The name of a signal right after its diamond needs nothing more (doc 44, n° 12); further, a
      // square leader under the row of the names joins it to its own diamond (doc 45, n° 4 and 5).
      // So for the name of a method moved past the end of its block (doc 45, n° 6), but not for
      // the methods of a chain, which follow each other under their action.
      const joined = n.th === "gui" && !n.chain && (n.direct ? lx - px > DirectNear : n.end !== undefined && n.end !== null && lx > x(n.end) + 2);
      placed.push({ ...n, text, px, lx, tw, font, written: Boolean(n.written), direct: Boolean(n.direct), onDiamond, joined });
    }
    return placed;
  }

  // The events that the thread of the interface posts to itself, a dot on its queue line: the paint
  // request, and the drain of a flow setting (doc 42). Their layer, or null.
  const OwnEventLayers = { paintRequest: "paintRequest", drain: "drain" };
  const ownLayer = (m) => OwnEventLayers[m.kind] || null;

  // The triggers of the queue of the interface that arrive at nearly the same instant: moved apart,
  // in their real order, as the arrows are (doc 44, n° 9). Otherwise the dot of a paint request
  // hides the triangle of a wake-up, and two triangles read as one. The triangles (clicks, wake-ups
  // of the delivery period, ticks when the steps run on the interface) and the dots of the lowest
  // row (`rows`: queueTracks; a raised dot does not meet a triangle). The earlier one keeps its
  // instant; each next one stays clear of it by its shape, with 3 px of white at least (doc 46,
  // n° 1): 14 px between two triangles, 13 between a triangle and a dot, 12 between two dots.
  // At equal instants, the order of the model (engine_model.js, the queue of a thread): an event
  // posted by the code (a drain, a click of the code), then a timer, then a paint request, then a
  // click of the user (doc 45, n° 9).
  // A mark never passes the start of its handling, nor the right edge: the group then moves to the
  // left, so that a trigger may come a little before its instant, never after the work it causes
  // (doc 45, n° 1 and 2). Returns a Map, mark -> x.
  const TriggerGap = { tri: { tri: 14, dot: 13 }, dot: { tri: 13, dot: 12 } };
  function triggerSpread(w, chrono, now, x, stepsOnGui, rows, width) {
    const has = (layer) => chrono.layers.includes(layer);
    const items = [];
    const handledAt = (m) => (m.handled === null || m.handled > now ? Infinity : x(m.handled));
    for (const m of w.messages) {
      if (m.posted > now) continue;
      if (m.kind === "click" && has("click") && m.name !== "réglages") {
        items.push({ key: m, at: m.posted, rank: m.source === "code" ? 0 : 2, shape: "tri", bound: handledAt(m) });
      }
      const layer = ownLayer(m);
      if (layer && has(layer) && !(rows.get(m) > 0)) items.push({ key: m, at: m.posted, rank: layer === "drain" ? 0 : 1, shape: "dot", bound: handledAt(m) });
    }
    for (const f of w.timerFires) {
      if (f.at > now) continue;
      if ((f.name === "runTick" && has("tick") && stepsOnGui) || (f.name === "__pollDelivery" && has("poll"))) items.push({ key: f, at: f.due, rank: 0.5, shape: "tri", bound: x(f.at) });
    }
    items.sort((a, b) => a.at - b.at || a.rank - b.rank);
    // A group: marks closer than their gaps. Laid out from the instant of its first mark, then moved
    // to the left as much as its bounds ask. A group so moved that meets the previous one merges with it.
    const gapOf = (a, b) => TriggerGap[a.shape][b.shape];
    const lay = (group) => {
      group.forEach((item, k) => { item.px = k ? Math.max(x(item.at), group[k - 1].px + gapOf(group[k - 1], item)) : x(item.at); });
      const over = Math.max(0, ...group.map((item) => item.px - Math.min(item.bound, width - 6)));
      for (const item of group) item.px -= over;
    };
    const groups = [];
    for (const item of items) {
      const group = groups[groups.length - 1];
      const last = group && group[group.length - 1];
      if (last && x(item.at) < last.px + gapOf(last, item)) group.push(item);
      else groups.push([item]);
      lay(groups[groups.length - 1]);
      while (groups.length > 1) {
        const [before, after] = groups.slice(-2);
        const tail = before[before.length - 1];
        if (after[0].px >= tail.px + gapOf(tail, after[0])) break;
        groups.splice(-2, 2, [...before, ...after]);
        lay(groups[groups.length - 1]);
      }
    }
    const out = new Map();
    for (const group of groups) if (group.length > 1) for (const item of group) out.set(item.key, item.px);
    return out;
  }

  // The marks of the row above the lane of the interface, where the names of the actions go
  // (drawChrono): [from, to] in pixels, the triangles and dots with a margin, and the waits; a dot
  // carries its message as a third item, so that an action may pass the dot it posts itself.
  // `spread`: the triggers moved apart (triggerSpread), at their drawn place.
  function flagObstacles(w, chrono, now, x, stepsOnGui, spread = new Map()) {
    const has = (layer) => chrono.layers.includes(layer);
    const from = now - chrono.window * ms;
    const row = [];
    const end = (m) => (m.handled === null || m.handled > now ? now : m.handled);
    const at = (mark, t) => (spread.has(mark) ? spread.get(mark) : x(t));
    for (const m of w.messages) {
      if (m.posted > now || end(m) < from) continue;
      const px = at(m, m.posted);
      if (m.kind === "click" && has("click") && m.name !== "réglages") {
        row.push([px - 6, px + 6]);
        if (has("clickWait") && end(m) - m.posted > 1 * ms) row.push([px, x(end(m))]);
      }
      if (ownLayer(m) && has(ownLayer(m))) row.push([px - 6, Math.max(px + 6, end(m) - m.posted > 1 * ms ? x(end(m)) : 0), m]);
    }
    for (const f of w.timerFires) {
      if (f.at > now || f.at < from) continue;
      if ((f.name === "runTick" && has("tick") && stepsOnGui) || (f.name === "__pollDelivery" && has("poll"))) {
        const px = at(f, f.due);
        row.push([px - 6, px + 6]);
        if (f.name === "runTick" && has("clickWait") && f.at - f.due > 1 * ms) row.push([px, x(f.at)]);
      }
    }
    return row;
  }

  // The names of the signals of a chronogram (doc 22; doc 40, n° 6). Each label: its name, the dot
  // of its arrival (`px`), its arrow (`arrowPx`), its queue line, `up` for a signal of the engine.
  // `verticals`: the x of every vertical mark (signals, accesses). Returns {l, text, lx, ly, tw}.
  //   A signal of the engine: on a row under its dot, on the left of its arrow, the side of the work
  //     that emits it (task 12, n° 26); on the right when a vertical passes on the left or the title
  //     is there; when both sides are crossed, the side crossed the least (its plate hides them).
  //   A command, on the queue line of the engine: on the left of its dot, or on its right; never
  //     over another dot or another name. Clear of the verticals when it can, the whole name first,
  //     then its short form; else over a vertical, which passes behind its plate; else left out:
  //     the dot stays, and the same signal is named nearby.
  //   A name identical to the one written just before, too close to it, is left out ("avis avis").
  //   Every name stays NameEdge clear of the right edge, where the line of "maintenant" runs.
  const ShortSignalNames = { "demande d'instantané": "demande", "réinitialiser": "réinit." };
  const NameEdge = 6;
  // Before the name of a signal whose arrow has left the view by the left (doc 44, n° 15).
  const ClippedMark = "← ";
  // The shortest wait cut at the left edge that is drawn: room for "←" (placeSignalNames).
  const ClippedMin = 20;
  function placeSignalNames(labels, verticals, width, titleEnd, measure) {
    const out = [];
    const rows = [];
    const downSpans = [];
    const crossing = (a, b, own) => verticals.filter((p) => p !== own && p > a - 2 && p < b + 2).length;
    // Too close: their dots, or their names, less than a name and 24 px apart.
    const twin = (l, text, lx, tw) => out.some((o) => o.text === text && o.l.up === l.up
      && (Math.abs(o.l.px - l.px) < Math.max(tw, o.tw) + 24 || (lx < o.lx + o.tw + 24 && o.lx < lx + tw + 24)));
    for (const l of labels) {
      if (l.up) {
        let text = l.name;
        let tw = measure(text);
        let lx;
        if (l.clipped) {
          // A name kept on a wait whose arrow has left the view: at the left edge, on its wait (the
          // name itself, as before; the arrow may pass its end), after "←": the signal comes from
          // before the view (doc 44, n° 15). A wait too short for its name keeps the arrow alone.
          const fits = (t) => 4 + measure(t) <= l.clipped - 2;
          text = fits(l.name) ? ClippedMark + l.name : fits(ClippedMark.trim()) ? ClippedMark.trim() : null;
          if (!text) continue;
          tw = measure(text);
          lx = 4;
        } else {
          const left = Math.min(l.px, l.arrowPx) - 6 - tw;
          const right = Math.max(l.px, l.arrowPx) + 6;
          const options = [left, right].filter((at) => at >= titleEnd && at + tw <= width - NameEdge);
          // No room on either side (an arrow under the title of a lane): right after the title, or
          // no name at all when that is far from the arrow (doc 44, n° 1).
          if (!options.length) {
            const at = Math.min(Math.max(titleEnd, right), width - NameEdge - tw);
            if (at - Math.max(l.px, l.arrowPx) > FarName) continue;
            options.push(at);
          }
          lx = options.find((at) => crossing(at, at + tw, l.arrowPx) === 0);
          if (lx === undefined) lx = options.reduce((p, q) => (crossing(q, q + tw, l.arrowPx) < crossing(p, p + tw, l.arrowPx) ? q : p));
        }
        if (twin(l, text, lx, tw)) continue;
        let row = rows.findIndex((spans) => spans.every(([a, b]) => lx + tw + 3 < a || lx - 3 > b));
        if (row < 0) row = rows.push([]) - 1;
        rows[row].push([lx, lx + tw]);
        out.push({ l, text, lx, ly: l.queueY + 11 + row * 11, tw });
      } else {
        const dots = labels.filter((o) => !o.up && o !== l && !o.clipped).map((o) => o.px);
        // `slack`: the arrow of a clipped name may pass the end of its wait.
        const free = (at, tw, clear, slack = 0) => at >= titleEnd && at + tw <= width - NameEdge
          && downSpans.every(([p, q]) => at + tw + 8 < p || at - 8 > q)
          && (!clear || crossing(at, at + tw, l.arrowPx) === 0) && dots.every((d) => d < at - 6 || d > at + tw + 6)
          && !(l.clipped && at + tw - slack > l.clipped - 2);
        let placed = null;
        const texts = [l.name, ShortSignalNames[l.name]].filter(Boolean).map((t) => (l.clipped ? ClippedMark + t : t));
        if (l.clipped) texts.push(ClippedMark.trim());
        for (const [text, clear] of [...texts.map((t) => [t, true]), ...texts.map((t) => [t, false])]) {
          const tw = measure(text);
          const slack = l.clipped && text.length > ClippedMark.length && text.startsWith(ClippedMark) ? measure(ClippedMark) : 0;
          const lx = (l.clipped ? [titleEnd] : [l.px - 7 - tw, l.px + 7]).find((at) => free(at, tw, clear, slack));
          if (lx !== undefined) {
            placed = { text, lx, tw };
            break;
          }
        }
        if (!placed || twin(l, placed.text, placed.lx, placed.tw)) continue;
        downSpans.push([placed.lx, placed.lx + placed.tw]);
        // Two pixels above the queue line: its underline stays clear of the ticks below (n° 14).
        out.push({ l, ...placed, ly: l.queueY - 2 });
      }
    }
    return out;
  }

  // The real events of the row right above each lane, where its title sits (doc 40, n° 1): the
  // triggers (clicks, actions of the code, the timers), the paint requests, and the arrivals of the
  // commands on the queue line of the engine. Each {lane, at}, within the window of the figure.
  function titleRowEvents(w, chrono, now) {
    const has = (layer) => chrono.layers.includes(layer);
    const from = now - chrono.window * ms;
    const engine = chrono.lanes.some(([id]) => id === "engine");
    const out = [];
    const keep = (lane, at) => { if (at >= from && at <= now) out.push({ lane, at }); };
    for (const m of w.messages) {
      if (m.kind === "click" && has("click") && m.name !== "réglages") keep("gui", m.posted);
      if (ownLayer(m) && has(ownLayer(m))) keep("gui", m.posted);
      if (engine && m.from === "gui" && m.to === "engine" && DrawnCommands.has(m.name) && has(FlowLayers[m.name] || "arrowDown")) keep("engine", m.posted);
    }
    for (const f of w.timerFires) {
      if (f.name === "runTick" && has("tick")) keep(engine ? "engine" : "gui", f.due);
      if (f.name === "__pollDelivery" && has("poll")) keep("gui", f.due);
    }
    return out;
  }
  // The triggers of the actions posted before the window whose block still shows from `start` on:
  // each {lane: "gui", at}, never before the origin of the figure (task 15, n° 4).
  function shownActionTriggers(w, chrono, now, start) {
    if (!chrono.layers.includes("click")) return [];
    const from = now - chrono.window * ms;
    const out = [];
    for (const m of w.messages) {
      if (m.kind !== "click" || m.name === "réglages" || m.posted >= from || m.posted < w.startedAt || m.handled === null) continue;
      const span = w.spans.find((s) => s.message === m.id);
      if (span && (span.end === null || span.end > start)) out.push({ lane: "gui", at: m.posted });
    }
    return out;
  }
  // The field of a frozen figure: titleField over the events of its window, and the triggers of
  // the actions whose block shows (task 15, n° 4), never before the origin.
  function frozenField(w, chrono, now, width, roomOf) {
    const events = titleRowEvents(w, chrono, now);
    const base = titleField(events, now, chrono.window * ms, width, roomOf);
    // One pass, and a quarter of the window more at most: a trigger that would ask more stays
    // under the title, as before (a phone, whose short view would otherwise widen in cascade).
    const most = Math.max(base, chrono.window * ms * 1.25);
    let field = base;
    for (const e of shownActionTriggers(w, chrono, now, now - base)) {
      const need = titleField([e], now, chrono.window * ms, width, roomOf);
      if (need <= most) field = Math.max(field, need);
    }
    return field;
  }
  // The duration a frozen figure draws, in model time (doc 40, n° 1). The title of a lane sits right
  // above it, on a ground that hides what passes behind; a real event of the window must never be
  // hidden. So the field widens to the left, just enough for each such event to fall right of the
  // title of its lane (`roomOf(lane)`, in pixels): the window stays whole, right of the titles, and
  // the time before it passes under them. Before the origin of time nothing happens: a window that
  // starts early enough needs no margin. At most the widest title.
  function titleField(events, now, span, width, roomOf) {
    let field = span;
    for (const e of events) {
      const room = Math.min(roomOf(e.lane), width / 2);
      if (width - ((now - e.at) / span) * width < room) field = Math.max(field, ((now - e.at) * width) / (width - room));
    }
    return field;
  }

  // The rows of the waits in the queue of the interface, above its lane (doc 18, task 10, n° 14):
  // a wait never overlaps another one. The clicks, the paint requests (their dot and their wait)
  // and the late ticks of a single thread each take the lowest row free along their length, in
  // the order of their arrival; the first row is the one against the lane. Returns the row of
  // each message or timer fire, and the number of rows used (at most QueueRows: four waits at once in B 3, the frozen window).
  const QueueRows = 4;
  const QueueRowGap = 10;
  function queueTracks(w, chrono, now, x, stepsOnGui) {
    const has = (layer) => chrono.layers.includes(layer);
    const end = (m) => (m.handled === null || m.handled > now ? now : m.handled);
    const items = [];
    for (const m of w.messages) {
      if (m.posted > now) continue;
      if (m.kind === "click" && has("click") && has("clickWait") && m.name !== "réglages" && end(m) - m.posted > 1 * ms) {
        if (x(end(m)) >= 0) items.push({ key: m, x0: Math.max(x(m.posted) + 5, 0), x1: x(end(m)) });
      }
      if (ownLayer(m) && has(ownLayer(m)) && x(end(m)) >= 0) {
        const waits = end(m) - m.posted > 1 * ms;
        items.push({ key: m, x0: x(m.posted) - 5, x1: waits ? x(end(m)) : x(m.posted) + 5 });
      }
    }
    if (has("tick") && has("clickWait") && stepsOnGui) {
      for (const f of w.timerFires) {
        if (f.name !== "runTick" || f.at > now || f.at - f.due <= 1 * ms || x(f.at) < 0) continue;
        items.push({ key: f, x0: Math.max(x(f.due) + 5, 0), x1: x(f.at) });
      }
    }
    items.sort((a, b) => a.x0 - b.x0);
    const ends = [];
    const rows = new Map();
    for (const item of items) {
      let row = ends.findIndex((e) => item.x0 > e + 3);
      if (row < 0) row = ends.length < QueueRows ? ends.length : ends.indexOf(Math.min(...ends));
      ends[row] = Math.max(ends[row] === undefined ? -Infinity : ends[row], item.x1);
      rows.set(item.key, row);
    }
    return { rows, count: ends.length };
  }

  // What the figure of world `w` draws at `now`, for the legend (doc 22, §3: a column lists only
  // what the figure draws): the keys of the legend whose marks fall in the window, the owners of
  // the waits drawn ("gui", "engine"), and the names of the signals drawn, each with its layer.
  // It follows the conditions of drawChrono, mark by mark; a change there is made here too.
  function drawnElements(w, chrono, now) {
    const has = (layer) => chrono.layers.includes(layer);
    const from = now - chrono.window * ms;
    const lanes = new Set(chrono.lanes.map(([id]) => id));
    const keys = new Set();
    const waits = new Set();
    const signals = new Map();
    const end = (m) => (m.handled === null || m.handled > now ? now : m.handled);
    for (const b of w.blocks) {
      const layer = layerOf(b);
      // As drawChrono: no block begun before the origin (review 49, n° 6).
      if (!has(layer) || b.start > now || (w.startedAt !== undefined && b.start < w.startedAt) || (b.end === null ? now : Math.min(b.end, now)) < from) continue;
      keys.add(layer === "click" ? "action" : layer);
      if (layer === "step" && b.numpy && has("gil")) keys.add("numpy");
    }
    // A composite mark is in view as soon as one of its parts is (task 12, n° 25): a late tick by its
    // triangle or by its wait.
    for (const f of w.timerFires) {
      if (f.at > now || f.at < from) continue;
      if (f.name === "runTick" && has("tick")) {
        if (f.due >= from) keys.add("tick");
        if (has("clickWait") && f.at - f.due > 1 * ms) waits.add("engine");
      }
      if (f.name === "__pollDelivery" && has("poll") && f.due >= from) keys.add("poll");
    }
    if (has("timerOff")) {
      const marks = w.marks.filter((m) => m.th === "engine" && (m.kind === "timerStop" || m.kind === "timerStart") && m.at <= now);
      marks.forEach((m, i) => {
        const next = marks.slice(i + 1).find((o) => o.kind === "timerStart");
        if (m.kind === "timerStop" && (next ? next.at : now) > from) keys.add("timerOff");
      });
    }
    if (has("states")) keys.add("states");
    if (has("finished") && w.marks.some((m) => m.th === "engine" && m.kind === "finished" && m.at <= now)) keys.add("finished");
    if (has("states") && w.marks.some((m) => m.kind === "exception" && m.at >= from && m.at <= now)) keys.add("exception");
    // The thin receptions of the state and of the error (thinReceptions), and the notices ignored.
    if (chrono.methods && has("slot") && has("direct") && w.spans.some((s) => s.th === "gui" && ThinNotices.has(s.name)
      && s.message !== null && s.start >= from && s.start <= now)) keys.add("slot");
    if (lanes.has("engine") && has("arrowUp") && w.messages.some((m) => m.ignored && m.handled !== null && m.handled >= from && m.handled <= now)) keys.add("ignored");
    for (const tick of w.tickLog) {
      if (has("owed") && tick.end <= now && tick.done >= 1 && tick.end >= from) keys.add("owed");
      if (has("deadline") && tick.mode === "paced" && tick.at <= now && tick.deadline >= from && tick.deadline <= now) keys.add("deadline");
      if (has("deadline") && (tick.lagging || tick.unbounded) && tick.end <= now && tick.end >= from) keys.add("owed");
    }
    for (const m of w.messages) {
      if (m.posted > now) continue;
      if (m.kind === "click" && has("click") && m.name !== "réglages" && end(m) >= from) {
        if (m.posted >= from) keys.add(m.source === "code" ? "code" : "click");
        if (has("clickWait") && end(m) - m.posted > 1 * ms) waits.add("act");
      }
      if (ownLayer(m) && has(ownLayer(m)) && end(m) >= from) {
        if (m.posted >= from) keys.add(ownLayer(m));
        if (end(m) - m.posted > 1 * ms) waits.add("own");
      }
      if (m.kind === "click" || m.from === m.to || !lanes.has("engine")) continue;
      const up = m.from === "engine";
      const layer = up ? "arrowUp" : FlowLayers[m.name] || "arrowDown";
      if (!has(layer) || (up && !(m.name in SignalNames)) || (!up && !DrawnCommands.has(m.name)) || end(m) < from) continue;
      if (m.posted >= from || end(m) - from > 0.5 * ms) signals.set(up ? SignalNames[m.name] : layer === "arrowDown" ? "commandes" : commandName(m), layer);
      if (end(m) - Math.max(m.posted, from) > 0.5 * ms) waits.add(up ? "engine" : workOfSpan(w, m.span));
    }
    if (has("box") && lanes.has("box")) {
      let open = { start: -Infinity, step: null, overwritten: false };
      const segments = [];
      const queue = isQueue(w);
      for (const e of w.mailboxLog) {
        if (e.at > now) break;
        if (e.op === "put" && open.step !== null && !queue) open.overwritten = true;
        segments.push({ ...open, end: e.at });
        open = { start: e.at, step: queue ? (e.queued > 0 ? e.queued : null) : e.op === "put" ? e.step : null, overwritten: false };
        if (e.at >= from && e.step !== null && lanes.has("engine")) keys.add(e.op);
      }
      segments.push({ ...open, end: now });
      for (const s of segments) {
        // A snapshot taken at the very instant of its deposit is drawn too (task 12, n° 28).
        if (s.end < from || s.end < s.start || (s.end === s.start && s.step === null)) continue;
        keys.add(s.step === null ? "boxEmpty" : queue ? "queued" : s.overwritten ? "lost" : "box");
      }
    }
    // The names of layer 5, placed on a figure of a usual width.
    if (chrono.methods) {
      const x = (t) => 936 - ((now - t) / (chrono.window * ms)) * 936;
      for (const n of methodNames(w, chrono, now, x, (font, text) => text.length * 6.1)) keys.add(n.direct ? "direct" : n.written ? "written" : "provided");
    }
    return { keys, waits, signals };
  }

  // The intervals of the box at `now`, on the field `x` (drawChrono draws them), from one access to
  // the next: full, with the step of its snapshot ("lost" when it was replaced before being taken),
  // or empty. A snapshot taken almost at once, or at the very instant of its deposit, would be
  // invisible: its interval keeps BoxMin px, the width of its two edges, and the empty interval that
  // follows starts right after it (doc 18, task 12, n° 28).
  const BoxMin = 3;
  // The counterfactual box that keeps every snapshot (option queueAll, B 9): its log counts the
  // snapshots waiting after each access.
  const isQueue = (w) => w.mailboxLog.some((e) => e.queued !== undefined);
  // In that box, an interval holds `count` snapshots: none is ever replaced, and the label is their
  // number, "×n", never the number of a step.
  function boxIntervals(w, now, span, x) {
    let open = { start: -Infinity, step: null, end: null };
    const segments = [];
    const queue = isQueue(w);
    for (const e of w.mailboxLog) {
      if (e.at > now) break;
      open.end = e.at;
      if (e.op === "put" && open.step !== null && !queue) open.overwritten = true;
      segments.push(open);
      open = queue ? { start: e.at, step: e.queued > 0 ? e.step : null, count: e.queued, end: null }
        : { start: e.at, step: e.op === "put" ? e.step : null, end: null };
    }
    segments.push(open);
    const out = [];
    let widened = -Infinity;
    // Nothing before the origin of the figure: its history is pruned there, the field stays bare
    // (doc 36, n° 18; task 13, n° 12).
    const origin = w.startedAt === undefined ? -Infinity : w.startedAt;
    for (const s of segments) {
      const end = s.end === null ? now : s.end;
      if (end < now - span || end < s.start || end <= origin || (end === s.start && (s.step === null || s.end === null))) continue;
      const x0 = Math.max(x(Math.max(s.start, origin)), widened);
      const empty = s.step === null;
      const x1 = !empty && s.end !== null && x(end) - x0 < BoxMin ? x0 + BoxMin : x(end);
      widened = x1 > x(end) ? x1 : -Infinity;
      if (x1 <= x0) continue;
      out.push({ ...s, x0, x1, kind: empty ? "empty" : s.overwritten ? "lost" : "full" });
    }
    return out;
  }

  // The vertical marks of the box and of the signals between the threads (drawChrono draws them),
  // in the order of their instants: a deposit or a take of the box ({at, op}), a signal ({at, op:
  // "signal", m, up, layer, end}). `lanes` is the set of the lanes of the figure.
  function arrowMarks(w, chrono, now, lanes) {
    const has = (layer) => chrono.layers.includes(layer);
    const from = now - chrono.window * ms;
    const arrows = [];
    if (has("box") && lanes.has("box") && lanes.has("engine")) {
      for (const e of w.mailboxLog) {
        if (e.at > now || e.at < from || e.step === null) continue;
        arrows.push({ at: e.at, op: e.op });
      }
    }
    if (lanes.has("engine")) {
      for (const m of w.messages) {
        // Nor a signal emitted before the origin (review 49, n° 6: the state 0 of C 11).
        if (m.posted > now || m.from === m.to || m.kind === "click" || (w.startedAt !== undefined && m.posted < w.startedAt)) continue;
        const up = m.from === "engine";
        const layer = up ? "arrowUp" : FlowLayers[m.name] || "arrowDown";
        if (!has(layer)) continue;
        if (up && !(m.name in SignalNames)) continue;
        if (!up && !DrawnCommands.has(m.name)) continue;
        const end = m.handled === null || m.handled > now ? now : m.handled;
        if (end < from) continue;
        arrows.push({ at: m.posted, op: "signal", m, up, layer, end });
      }
    }
    // At the same instant of the model, the causal order (E l. 587-608): the deposit, then the
    // notice it emits, then the take of the reception that the notice starts, then a command
    // emitted at the end of that reception (the next request, the acknowledgement).
    // A signal handled at once whose handling posts another one comes before it: a command to a free
    // engine, then the state that it changes (C 26, the start).
    const rank = (a) => (a.op === "put" ? 0 : a.op === "take" ? 2 : a.up ? 1 : 3);
    const causes = (a, b) => a.op === "signal" && b.op === "signal" && a.m.to === b.m.from && a.m.handled !== null
      && a.m.handled <= b.m.posted && a.m.posted <= b.m.posted;
    return arrows.sort((a, b) => a.at - b.at || (causes(a, b) ? -1 : causes(b, a) ? 1 : rank(a) - rank(b)));
  }

  // Moves the marks of `list` (in their order) apart by `gap` at least, as little as possible, from
  // their field px: a weighted isotonic regression (with q = px - i·gap, the q are nondecreasing and
  // the pooled blocks sit at the weighted mean of their wishes).
  function isotonic(list, gap, weightOf) {
    const pools = [];
    list.forEach((a, i) => {
      const weight = weightOf(a);
      pools.push({ sum: (a.px - i * gap) * weight, weight, from: i, to: i });
      while (pools.length > 1) {
        const last = pools[pools.length - 1];
        const before = pools[pools.length - 2];
        if (before.sum / before.weight <= last.sum / last.weight) break;
        before.sum += last.sum;
        before.weight += last.weight;
        before.to = last.to;
        pools.pop();
      }
    });
    for (const p of pools) {
      for (let i = p.from; i <= p.to; i += 1) list[i].px = p.sum / p.weight + i * gap;
    }
  }

  // Places the marks of arrowMarks (field px), when vertical marks compete for the same place (doc
  // 18, task 12, n° 27). The short ones, the accesses of the box, keep their exact instant: a deposit
  // and a take never overlap, one under the box, the other above it. The long ones, the signals that
  // cross the box, move aside: those that fall on a cluster of accesses go around it, the earliest to
  // the left; an odd number puts one more on the left. Their oblique ends join their exact instant
  // (bentPath). Then the signals, in their real order, stay MinArrowGap apart and off the accesses.
  // A mark already out of the window moves none of the others; the last ones stay inside the right
  // edge, `width`.
  function spreadMarks(arrows, x, width) {
    const gap = MinArrowGap;
    const shown = [];
    for (const a of arrows) {
      a.px = x(a.at);
      a.zoned = false;
      if (a.px >= 0) shown.push(a);
    }
    const long = shown.filter((a) => a.op === "signal");
    const short = shown.filter((a) => a.op !== "signal");
    // Two accesses of the same kind too close (two deposits) overlap: apart, in their order.
    for (const op of ["put", "take"]) isotonic(short.filter((a) => a.op === op), gap, () => 1);
    // The clusters of accesses, each a run of accesses less than two gaps apart (no signal fits
    // between them), and the signals that fall on one of them.
    const zones = [];
    for (const s of [...short].sort((a, b) => a.px - b.px)) {
      const z = zones[zones.length - 1];
      if (z && s.px - z.to < 2 * gap) z.to = Math.max(z.to, s.px);
      else zones.push({ from: s.px, to: s.px, crossing: [] });
    }
    for (const a of long) {
      const z = zones.find((o) => a.px > o.from - gap && a.px < o.to + gap);
      if (z) z.crossing.push(a);
    }
    for (const z of zones) {
      const left = Math.ceil(z.crossing.length / 2);
      z.crossing.forEach((a, i) => {
        a.px = i < left ? z.from - gap * (left - i) : z.to + gap * (i - left + 1);
        a.zoned = i < left ? "left" : "right";
      });
    }
    // Then, in their real order, each signal at least `gap` after the previous one, and never on an
    // access: pushed to the right of the access it would fall on.
    const forbidden = short.map((s) => [s.px - gap, s.px + gap]);
    const blocked = (p) => forbidden.some(([lo, hi]) => p > lo + 1e-6 && p < hi - 1e-6);
    let previous = -Infinity;
    long.forEach((a, i) => {
      let p = Math.max(a.px, previous + gap);
      // A signal sent to the left of a cluster, too close to the previous signals: those move to the
      // left, when they can, rather than this one to the other side.
      if (a.zoned === "left" && p > a.px + 1e-6) {
        const trial = long.slice(0, i).map((b) => b.px);
        let next = a.px;
        let fits = true;
        for (let j = i - 1; j >= 0 && trial[j] > next - gap; j -= 1) {
          trial[j] = next - gap;
          if (trial[j] < 0 || blocked(trial[j])) fits = false;
          next = trial[j];
        }
        if (fits) {
          trial.forEach((v, j) => { long[j].px = v; });
          p = a.px;
        }
      }
      for (let moved = true; moved;) {
        moved = false;
        for (const [lo, hi] of forbidden) {
          if (p > lo + 1e-6 && p < hi - 1e-6) {
            p = hi;
            moved = true;
          }
        }
      }
      a.px = p;
      previous = p;
    });
    for (let i = long.length - 1; i >= 0 && long[i].px > width - 2; i -= 1) {
      long[i].px = Math.min(width - 2, i + 1 < long.length ? long[i + 1].px - gap : width - 2);
    }
    for (const a of short) a.px = Math.min(a.px, width - 2);
    return arrows;
  }

  // The place of a diamond (a signal emitted in a direct call, at `at`): at its instant, or after
  // the take of the same instant, which comes first in the reception (E l. 588, 593).
  const directPx = (arrows, at, x) => Math.max(x(at), ...arrows.filter((a) => a.op === "take" && Math.abs(a.at - at) < 1).map((a) => a.px + 5));

  // The time scale of the chronograms (doc 18, task 5): a zoom factor on the window of each
  // figure, chosen by the reader. The figure keeps "maintenant" on its right edge; zooming in
  // stretches the rest from it, and the oldest instants leave by the left. The course is
  // logarithmic: at position 0 the visible duration is the window × 1.5, at 100 the window ÷ 5;
  // the window of the figure, factor 1, at position 20, a fifth of the course from the widest end.
  const ZoomDefault = 20;
  const zoomOf = (position) => Math.pow(5, (position - ZoomDefault) / (100 - ZoomDefault));
  // The chrono of a figure seen at the zoom `zoom`: its window becomes the visible duration.
  // The position that ends the view at the key instant of a step, chrono.phoneEnd (ms after the
  // origin), when the view is shorter than the window: on a phone, the passage the text describes
  // (doc 40, n° 13; task 13, n° 6). 1 ("maintenant") without it.
  function keyPosition(chrono, scaled) {
    const room = chrono.window - scaled.window;
    if (!chrono.phoneEnd || room <= 0) return 1;
    const offset = Math.min(room, Math.max(0, chrono.freeze - chrono.phoneEnd));
    return 1 - offset / room;
  }
  const scaledChrono = (chrono, zoom) => (zoom === 1 ? chrono : { ...chrono, window: chrono.window / zoom });
  // What a live figure keeps of its past, in model time: the widest visible duration, and a margin
  // for the waits that started before it.
  const liveHorizon = (chrono) => (chrono.window / zoomOf(0)) * 1.2 * ms;
  // The step of the graduation of the time axis, in ms, at `pxPerMs` pixels per millisecond: the
  // finest of 1, 2, 5, 10, 20, 50 ms whose labels stand at least 56 px apart.
  const axisStep = (pxPerMs) => [1, 2, 5, 10, 20, 50].find((s) => s * pxPerMs >= 56) || 100;

  // The dimension line above the lane of the steps (chrono.cote), at `now`, on the field `x` of
  // width `width`. "period": the period T between the last two due times of the timer; with the
  // limits drawn, from the start of the last whole tick to its limit (the limit is defined so).
  // "elapsed": Δτ, the real time elapsed between the starts of the last two ticks, the one the
  // formula of the steps owed reads (C 7), as the model measured it. Null when no span fits: its
  // left end 40 px inside the figure, its right end inside the right edge.
  function coteSpan(w, chrono, now, x, width) {
    if (chrono.cote === "period") {
      if (chrono.layers.includes("deadline")) {
        const t = [...w.tickLog].reverse().find((e) => e.mode === "paced" && e.deadline <= now && x(e.at) > 40);
        return t ? { from: t.at, to: t.deadline, symbol: "T", ms: chrono.settings.tick } : null;
      }
      // With the steps of a tick under it (stepsCote), the line ends on a tick that has ended: its
      // steps catch up the period under the line (revue 33, n° 3).
      const ended = (due) => {
        const t = w.tickLog.find((e) => e.mode === "paced" && e.at >= due);
        return !chrono.stepsCote || (t !== undefined && t.end <= now);
      };
      const dues = w.timerFires.filter((f) => f.name === "runTick" && f.due <= now).map((f) => f.due);
      for (let i = dues.length - 1; i > 0; i -= 1) {
        if (x(dues[i - 1]) > 40 && x(dues[i]) < width - 4 && ended(dues[i])) return { from: dues[i - 1], to: dues[i], symbol: "T", ms: chrono.settings.tick };
      }
      return null;
    }
    if (chrono.cote === "elapsed") {
      // With chrono.coteSteps (C 7), the last tick that made that many steps, when one fits: its Δτ
      // above it, its Δt below, the real time and the simulated time of one tick (task 10, n° 10).
      const fits = (e) => e.mode === "paced" && e.end <= now && x(e.at - e.elapsedNs / 1000) > 40 && x(e.at) < width - 4;
      const ticks = [...w.tickLog].reverse();
      const t = (chrono.coteSteps && ticks.find((e) => fits(e) && e.done === chrono.coteSteps)) || ticks.find(fits);
      return t ? { from: t.at - t.elapsedNs / 1000, to: t.at, symbol: "Δτ", ms: Math.round(t.elapsedNs / 1e6), tick: t } : null;
    }
    return null;
  }

  // The simulated time covered by the steps of one tick (chrono.stepsCote, C 6): the tick that the
  // dimension line `span` ends, whose steps catch up the period under the line; its step blocks,
  // their number and that number times Δt, in ms, as the model computed them. Null when the tick
  // has not ended at `now`.
  function stepsCote(w, now, span) {
    if (!span) return null;
    const tick = w.tickLog.find((t) => t.mode === "paced" && t.at >= span.to);
    if (!tick || tick.done < 1 || tick.end > now) return null;
    const steps = w.blocks.filter((b) => b.kind === "step" && b.start >= tick.at && b.end !== null && b.end <= tick.end);
    return { tick, steps, count: tick.done, simulatedMs: (tick.done * tick.dtNs) / 1e6 };
  }

  // A duration in ms, written in French: 5 ms, 5,5 ms; 0 alone.
  const msText = (value) => {
    const rounded = Math.round(value * 10) / 10;
    return rounded === 0 ? "0" : `${String(rounded).replace(".", ",")} ms`;
  };
  // The label of the steps owed of a tick: the steps made; with `remainder` (C 7), what it carries
  // to the next tick, as the model kept it. Not "r =": r is the remainder a tick receives (the
  // notation), this one is the remainder it leaves (revue 33, n° 2).
  const owedLabel = (tick, remainder) => (remainder ? `${tick.done} pas, reporte ${msText(tick.accumulatorAfterNs / 1e6)}` : `${tick.done} pas`);

  // The union of two records of drawnElements, in place in the first: the legend of a live figure
  // keeps what it has drawn since the start.
  function mergeDrawn(into, more) {
    for (const k of more.keys) into.keys.add(k);
    for (const k of more.waits) into.waits.add(k);
    for (const [name, layer] of more.signals) into.signals.set(name, layer);
    return into;
  }

  // The scenarios of a figure (doc 18, task 10, n° 18): `chrono.scenarios`, a list of variants of the
  // figure that the reader chooses, the simplest first. Each has a `label`, a `note` (one sentence
  // under the choice: what this scenario shows) and what it changes of the figure: `options`,
  // `settings` (merged), `actions`, `freeze`. A variant without changes is the figure itself. The
  // figure opens on the first scenario.
  function scenarioChrono(chrono, k) {
    const sc = chrono.scenarios && chrono.scenarios[k];
    if (!sc) return chrono;
    const variant = { ...chrono, options: { ...chrono.options, ...(sc.options || {}) }, settings: { ...chrono.settings, ...(sc.settings || {}) } };
    if (sc.actions) variant.actions = sc.actions;
    if (sc.freeze !== undefined) variant.freeze = sc.freeze;
    return variant;
  }
  const scenariosOf = (chrono) => (chrono.scenarios ? chrono.scenarios.map((_, k) => scenarioChrono(chrono, k)) : [chrono]);

  // The load of the works (task 12, n° 11): the reader may change the real time that some works
  // take, in ms; the model recomputes the figure. Offered on the chronograms of layers 2 to 4 where
  // a cost explains the step, named by the title of the step of route c (route b through its twin).
  // The step always; the drawing where the figure draws it; the copy where it is the subject. The
  // default is the value of the scenario shown.
  const LoadSteps = new Set([
    "Le tic", "La vitesse et les pas dus", "Quand le calcul ne suit pas", "Le fil de l'interface",
    "Un calcul long dans le fil de l'interface", "Un deuxième fil : le fil du moteur", "L'instantané", "La case",
    "La livraison et le dessin", "Le GIL", "Les commandes", "Le flux poussé", "Le flux tiré", "Le flux synchrone",
    "La période de livraison", "Vue d'ensemble",
  ]);
  const LoadCosts = {
    stepCost: { name: "pas", tip: "La durée d'un pas, step(), en temps réel" },
    paintCost: { name: "dessin", tip: "La durée d'un dessin, paintEvent(), en temps réel" },
    copyCost: { name: "copie", tip: "La durée d'une copie de l'état, frozenState(), en temps réel" },
  };
  // The positions of a slider of the load, in ms; the default of the figure is added to them.
  const LoadValues = [0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50];
  const ModelDefaults = (browser ? browser.EngineModel : require("./engine_model.js")).Defaults;
  // The costs that the reader may change in a step of a route, in this order; none off the list.
  function loadKeysOf(routeKey, step) {
    const chrono = step.chrono;
    if (!chrono) return [];
    const twin = routeKey === "b" && step.twin ? RouteC.Steps[step.twin - 1] : null;
    const title = routeKey === "b" ? (twin ? twin.title : "") : step.title;
    if (!LoadSteps.has(title)) return [];
    return ["stepCost", ...(chrono.layers.includes("paint") ? ["paintCost"] : []), ...(title === "L'instantané" ? ["copyCost"] : [])];
  }
  // The default of a cost in a chrono (a scenario), in ms: its options, or those of the model.
  const loadDefault = (chrono, key) => ((chrono.options && chrono.options[key] !== undefined ? chrono.options[key] : ModelDefaults[key]) / ms);
  const loadValuesOf = (chrono, key) => [...new Set([...LoadValues, loadDefault(chrono, key)])].sort((a, b) => a - b);
  // The chrono with the costs chosen by the reader (`loads`, in ms, by key): the same object when
  // every cost is at its default, so that the figure stays exactly the one the texts describe.
  function loadedChrono(chrono, loads) {
    const changed = Object.entries(loads || {}).filter(([key, value]) => value !== loadDefault(chrono, key));
    if (!changed.length) return chrono;
    return { ...chrono, options: { ...chrono.options, ...Object.fromEntries(changed.map(([key, value]) => [key, value * ms])) } };
  }

  // The layout of the controls of a chronogram (task 12, n° 9; task 13, n° 2): one bar per group,
  // its title on the left, its reset at the right end. Chosen by the teacher among three trials.
  const ControlVariants = { barre: "barre" };
  const ControlDefault = "barre";

  // The inventory of the marks of a figure (doc 18, task 10, n° 4; doc 22, §3): what its frozen
  // world draws at the widest visible duration, and what one cycle of the simulated events of its
  // live mode draws. The legend lists it whatever the view shows: it stays still when the reader
  // changes the scale or the position, and it announces what the figure can show; an entry absent
  // from the view is set back (legendHtml). `chronos`: the scenarios of the figure, or the figure.
  function inventoryOf(M, chrono, chronos = [chrono]) {
    const inventory = { keys: new Set(), waits: new Set(), signals: new Map() };
    for (const c of chronos) {
      const w = buildWorld(M, c);
      const end = w.startedAt + c.freeze * ms;
      advance(w, end);
      mergeDrawn(inventory, drawnElements(w, scaledChrono(c, zoomOf(0)), end));
    }
    const kind = LiveKinds[chrono.live];
    if (!kind) return inventory;
    const w = buildWorld(M, chrono, true);
    const count = (kind.order || kind.buttons).length;
    const half = (chrono.window * ms) / 2;
    const stop = w.now + count * kind.every * ms + chrono.window * ms;
    let next = w.now + kind.every * ms;
    let sample = w.now + half;
    for (let cursor = 0; w.now < stop;) {
      advance(w, Math.min(next, sample, stop));
      if (w.now >= next && cursor < count) {
        simulatedButton(kind, cursor)[1](w);
        cursor += 1;
        next += kind.every * ms;
      } else if (cursor >= count) next = Infinity;
      if (w.now >= sample) {
        mergeDrawn(inventory, drawnElements(w, chrono, w.now));
        sample += half;
      }
    }
    return inventory;
  }

  // The lanes, under trial (doc 18, task 12, n° 1): three ways to show a lane, its marks and its
  // title. Each tints the lane with 6 % of the colour of its owner (`fill`, the share of that colour
  // mixed with the panel), and sets the title right above its lane, on a ground that hides the marks
  // passing behind it.
  //   filets: the zone of the lane (its queue, its triggers, its title) tinted at `zone`, a thin line
  //     above it (`top`), a thick one at the bottom of the lane (`bottom`), at those shares;
  //   onglet: the title in a tab attached to the top of the lane (`tab`), the lane bordered (`border`);
  //   cadre: the lane framed (`border`), its title set on the top edge, as the legend of a fieldset.
  // The reader chooses under the figure (Couloirs, essai); kept for the reader when the browser
  // allows it.
  const LaneTints = {
    filets: { label: "filets", fill: 0.06, zone: 0.025, top: 0.5, bottom: 0.55 },
    onglet: { label: "onglet", fill: 0.06, border: 0.3, tab: 0.16 },
    cadre: { label: "cadre", fill: 0.06, border: 0.45, legend: true },
  };
  // Chosen by the teacher among the three trials (task 13, n° 1); the others are kept, unused.
  const LaneTintDefault = "onglet";

  // The map at the top of a route, and of the light method (method.js): one segment per page, all
  // of the same width, side by side; each part spans its segments, its name above them; a group of
  // parts above their names, on a rule that turns down at its end. Pure, for both: { columns, html },
  // the template of the columns of the grid .map and its content.
  //   parts: [{ name, title, current, segments: [{ title, label, attrs, current, seen, plus }] }];
  //     attrs, the attributes that say what a segment opens (data-index in a route, data-page in the
  //     method); plus, a small « + » over the segment (the method, on an implementation page, T-231);
  //   groups: [{ name, from, to }], the parts from..to; a part outside every group has no group above.
  const attrText = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  function mapHtml(parts, groups = []) {
    const columns = [];
    const starts = [];
    let column = 1;
    parts.forEach((part, p) => {
      if (p > 0) columns.push("var(--part-gap)");
      columns.push(`repeat(${part.segments.length}, minmax(0, 1fr))`);
      starts.push(column);
      column += part.segments.length + 1;
    });
    const html = [];
    for (const group of groups) {
      let span = -1;
      for (let p = group.from; p <= group.to; p += 1) span += parts[p].segments.length + 1;
      const last = group.to === parts.length - 1 ? " is-last" : "";
      html.push(`<span class="group-name${last}" style="grid-column: ${starts[group.from]} / span ${span}"><span>${group.name}</span></span>`);
    }
    parts.forEach((part, p) => {
      html.push(`<span class="part-name${part.current ? " is-current" : ""}" data-part="${p}" title="${attrText(part.title)}" style="grid-column: ${starts[p]} / span ${part.segments.length}"><span>${part.name}</span></span>`);
      part.segments.forEach((segment, k) => {
        const seen = `${segment.seen ? " seen" : ""}${segment.plus ? " plus" : ""}`;
        const current = segment.current === undefined ? "" : ` aria-current="${segment.current ? "step" : "false"}"`;
        html.push(`<button type="button" class="dot${seen}" data-part="${p}"${segment.attrs ? ` ${segment.attrs}` : ""} title="${attrText(segment.title)}" aria-label="${attrText(segment.label)}"${current} style="grid-column: ${starts[p] + k}"></button>`);
      });
    });
    return { columns: columns.join(" "), html: html.join("") };
  }

  // The name of the current or hovered part runs over its right neighbour (explainer.css): the name
  // of that neighbour then hides whole, rather than showing its end (« 11 · Simulab sumé », T-359).
  // Its tooltip still gives it. Measured in the page: a map not shown covers nothing. A neighbour
  // run over by CoverTolerance px at most keeps its name (T-366: « 6 · Régler » under « 5 · Dessin »,
  // at 1280 px): only the margin of the name ahead reaches it, its letters end before; the neighbour
  // then passes above that margin (is-grazed), so that none of its letters is hidden, and the name
  // ahead is still never cut (doc 40, n° 12).
  const CoverTolerance = 3;
  function coverNeighbours(map) {
    const names = [...map.querySelectorAll(".part-name")];
    const ahead = (name) => name.classList.contains("is-current") || name.classList.contains("is-hover");
    names.forEach((name, i) => {
      const next = names[i + 1];
      if (!next) return;
      const text = name.firstElementChild;
      const over = ahead(name) && !ahead(next) && text !== null
        ? text.getBoundingClientRect().right - next.getBoundingClientRect().left : 0;
      next.classList.toggle("is-covered", over > CoverTolerance);
      next.classList.toggle("is-grazed", over > 0 && over <= CoverTolerance);
    });
  }

  if (!browser) {
    return { inventoryOf, scenarioChrono, scenariosOf, Complements, complementsOf, Steps, Layers, Routes, AllSteps: [...RouteC.Steps, ...RouteB.Steps], Terms, markup, mathml, buildWorld, advance, marksHtml, Marks,
             LiveKinds, simulatedButton, codeHtml, SignalNames, UserCommands, DrawnCommands, FlowLayers,
             Legend, LegendColumns, sourceOf, drawnElements, methodNames, arrowMarks, spreadMarks, MinArrowGap,
             ZoomDefault, zoomOf, scaledChrono, keyPosition, axisStep, liveHorizon, directPx, thinReceptions, directPlaces,
             coteSpan, stepsCote, owedLabel, msText, queueTracks, QueueRows, triggerSpread, TriggerGap, titleRowEvents, titleField, frozenField, commandArrivals, ArrivalGap, shownActionTriggers, TitleFont, legibleOn, mixHex, contrast, placeSignalNames, ShortSignalNames, NameEdge, ClippedMark, DirectNear,
             boxIntervals, BoxMin, GuiWork, workOfSpan, LaneTints, LaneTintDefault,
             ActionTips, LoadSteps, LoadCosts, loadKeysOf, loadDefault, loadValuesOf, loadedChrono, ControlVariants, ControlDefault, mapHtml, coverNeighbours, CoverTolerance };
  }

  const M = browser.EngineModel;
  const $ = (id) => document.getElementById(id);

  // ====== Drawing ======

  // A token of the style sheet; none outside a browser (the tests), where the defaults apply.
  function css(name) {
    if (typeof getComputedStyle !== "function") return "";
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function layerOf(block) {
    if (block.kind === "gil") return "gil";
    // A blocking call (shutdown() waits for the end of the engine thread), drawn as a wait.
    if (block.kind === "wait") return "wait";
    if (block.kind === "reset" || block.kind === "modify") return "step";
    return block.kind;
  }

  // The colours of the figures, read from the style sheet.
  function palette() {
    return {
      ink: css("--ink"), muted: css("--muted"), grid: css("--grid"), line: css("--line"), panel: css("--panel"), fresh: css("--fresh"),
      gui: css("--gui"), guiSoft: css("--gui-soft"), guiIn: css("--gui-in"), guiAct: css("--gui-act"),
      engine: css("--engine"), engineSoft: css("--engine-soft"),
      box: css("--box"), boxSoft: css("--box-soft"), boxOff: css("--box-off"), boxOffLine: css("--box-off-line"), error: css("--error"),
      novelty: css("--novelty"), annot: css("--annot"),
      stStop: css("--st-stop"), stRun: css("--st-run"), stErr: css("--st-err"),
      // The names of the provided methods: a grey halfway between the muted grey and the ink, more
      // contrasted than the muted grey (doc 31, n° 11).
      provided: css("--ink") && css("--muted") ? mixHex(css("--ink"), css("--muted"), 0.5) : css("--muted"),
      // The grey of the absence (the engine thread finished, Arrêté): the empty box has its own tint.
      off: css("--muted") && css("--panel") ? mixHex(css("--muted"), css("--panel"), 0.16) : css("--grid"),
    };
  }


  // ====== The marks of the grammar (doc 22) ======
  // Every mark of a chronogram is drawn by one of these functions, in the figure as in the legend
  // and the chips of the texts: one source, so that the three never differ. Colour: who owns the
  // element; shape: what it is; hatching: work on a snapshot; dashes: a wait.
  const Mark = {
    // A trigger from outside the mechanism, above the lane whose queue it reaches, its tip at
    // `tip`. Filled: a timer; outlined: the user; half filled: the code of the application.
    // `halo`: a contour of the panel around it, over a wait that passes under it (doc 46, n° 2).
    trigger(g, px, tip, kind, color, halo = null) {
      g.beginPath();
      g.moveTo(px - 5, tip - 8);
      g.lineTo(px + 5, tip - 8);
      g.lineTo(px, tip);
      g.closePath();
      if (halo) {
        g.strokeStyle = halo;
        g.lineWidth = 4;
        g.lineJoin = "round";
        g.stroke();
        g.lineWidth = 1;
      }
      if (kind === "timer") {
        g.fillStyle = color;
        g.fill();
        return;
      }
      g.fillStyle = css("--panel");
      g.fill();
      g.strokeStyle = color;
      g.lineWidth = 1.7;
      g.lineJoin = "round";
      g.stroke();
      g.lineWidth = 1;
      if (kind === "code") {
        g.fillStyle = color;
        g.beginPath();
        g.moveTo(px - 5, tip - 8);
        g.lineTo(px, tip - 8);
        g.lineTo(px, tip);
        g.closePath();
        g.fill();
      }
    },
    // A signal emitted in a direct call, within its thread: a diamond, no queue. `outline`: a
    // contour of 1.5 px in that colour, the panel in a figure, which parts it from the block above
    // it (doc 44, n° 7).
    direct(g, px, y, color, outline = null) {
      g.beginPath();
      g.moveTo(px, y - 4);
      g.lineTo(px + 4, y);
      g.lineTo(px, y + 4);
      g.lineTo(px - 4, y);
      g.closePath();
      if (outline) {
        g.strokeStyle = outline;
        g.lineWidth = 3;
        g.lineJoin = "round";
        g.stroke();
        g.lineWidth = 1;
      }
      g.fillStyle = color;
      g.fill();
    },
    // The arrival of an event posted by a thread of the program, in a queue.
    dot(g, px, y, color) {
      g.fillStyle = color;
      g.beginPath();
      g.arc(px, y, Dot, 0, Math.PI * 2);
      g.fill();
    },
    // The delivery the interface posts itself at a setting of the flow (doc 42): a ring, so that it
    // never reads as the paint request, the plain dot that often follows it (doc 44, n° 6). Filled
    // with the panel: a wait behind it does not show through.
    ring(g, px, y, color, panel) {
      g.fillStyle = panel;
      g.strokeStyle = color;
      g.lineWidth = 2;
      g.beginPath();
      g.arc(px, y, Dot - 1, 0, Math.PI * 2);
      g.fill();
      g.stroke();
      g.lineWidth = 1;
    },
    // A wait in a queue, until the handling. Raised above the row of the triggers (queueTracks), it
    // starts with a thin vertical from the trigger at `from`, whose tip is at `tip`.
    wait(g, x0, x1, y, color, from = null, tip = null) {
      if (from !== null && tip !== null && tip - 8 > y + 1) {
        g.strokeStyle = color;
        g.lineWidth = 1.2;
        g.beginPath();
        g.moveTo(from, tip - 8);
        g.lineTo(from, y);
        g.lineTo(x0, y);
        g.stroke();
      }
      g.strokeStyle = color;
      g.lineWidth = 2;
      g.setLineDash([4, 3]);
      g.beginPath();
      g.moveTo(x0, y);
      g.lineTo(x1, y);
      g.stroke();
      g.setLineDash([]);
      g.lineWidth = 1;
    },
    // The work of a thread. Plain: code; hatched: work on a snapshot (copy, drawing); a dashed
    // outline: ready, but waiting for the GIL.
    // `work`: the work of the interface that waits for the GIL (GuiWork), for the colour of its outline.
    block(g, x0, y, w, h, layer, c, th, work = null) {
      if (layer === "gil" || layer === "wait") {
        g.strokeStyle = th === "engine" ? c.engine : guiTone(c, layer === "wait" ? "act" : work);
        g.lineWidth = 1.5;
        g.setLineDash([3, 2]);
        g.strokeRect(x0 + 0.75, y + 0.75, Math.max(w - 1.5, 0.5), h - 1.5);
        g.setLineDash([]);
        g.lineWidth = 1;
        return;
      }
      if (layer === "numpy") {
        // The part of a step spent in numpy, which releases the GIL (figures with the GIL only): the
        // step lightened, its edges kept, so that it still reads as the same step (task 12, n° 30).
        g.fillStyle = c.panel && c.engine ? mixHex(c.engine, c.panel, 0.42) : c.engineSoft;
        g.fillRect(x0, y, w, h);
        g.fillStyle = c.engine;
        g.fillRect(x0, y, w, 2.5);
        g.fillRect(x0, y + h - 2.5, w, 2.5);
        return;
      }
      g.fillStyle = Mark.fill(layer, c);
      g.fillRect(x0, y, w, h);
      if (layer === "copy" || layer === "paint") hatch(g, x0, y, w, h, layer === "copy" ? c.engine : c.gui);
    },
    fill: (layer, c) => ({ step: c.engine, copy: c.engineSoft, slot: c.guiIn, paint: c.guiSoft, click: c.guiAct }[layer] || c.muted),
    // A signal in a queue, from one thread to the other: a thin arrow, in the colour of the thread
    // that emits it, from y0 to its head at y1. It passes behind the box: a signal does not go
    // through it. A signal moved apart from a close one (spreadMarks) keeps its vertical at `px`,
    // and a short oblique at each end joins its exact instant `exact` (doc 18, task 10, n° 17).
    signal(g, px, y0, y1, color, exact = px) {
      g.strokeStyle = color;
      g.lineWidth = ArrowLine;
      const [ax, ay] = bentPath(g, px, y0, y1, exact);
      g.stroke();
      g.fillStyle = color;
      g.lineWidth = 1;
      arrowHead(g, ax, ay, exact, y1, ArrowHead);
    },
    // An access to the box, under its lock: a short thick line from the thread that acts, in its
    // colour, ending on a square at the edge of the box (y1). No head: it is not a signal. Moved
    // apart, it joins its exact instant at both ends, as a signal does.
    access(g, px, y0, y1, color, exact = px) {
      g.strokeStyle = color;
      // As thick as a signal (task 12, n° 27).
      g.lineWidth = ArrowLine;
      bentPath(g, px, y0, y1, exact);
      g.stroke();
      g.lineWidth = 1;
      g.fillStyle = color;
      g.fillRect(exact - 4.5, y1 - 4.5, 9, 9);
    },
    // An interval of the box: "full" (a snapshot), "empty", or "lost" (replaced without having been
    // taken: struck through). `open` lists the edges to draw: [left, right].
    // `outline`: the opacity of the outline, when the fill is veiled (the lane of the box, drawn over
    // the signals that pass behind it).
    boxSegment(g, x0, x1, yTop, yBottom, kind, c, [left, right] = [true, true], outline = null) {
      const empty = kind === "empty";
      g.fillStyle = empty ? c.boxOff : c.boxSoft;
      g.fillRect(x0, yTop, x1 - x0, yBottom - yTop);
      const veiled = g.globalAlpha;
      if (outline !== null) g.globalAlpha = outline;
      g.strokeStyle = empty ? c.boxOffLine : c.box;
      g.lineWidth = empty ? 1 : 1.5;
      g.beginPath();
      g.moveTo(x0, yTop);
      g.lineTo(x1, yTop);
      if (right) g.lineTo(x1, yBottom);
      else g.moveTo(x1, yBottom);
      g.lineTo(x0, yBottom);
      if (left) g.lineTo(x0, yTop);
      g.stroke();
      if (kind === "lost") {
        g.lineWidth = 2;
        g.beginPath();
        g.moveTo(x0 + 1, yBottom - 1);
        g.lineTo(x1 - 1, yTop + 1);
        g.stroke();
      }
      g.lineWidth = 1;
      g.globalAlpha = veiled;
    },
    // The state of the engine: a thin line in the colour of its state (task 13, n° 3), as the node
    // of the diagram.
    // Matched to the diagram of the states (task 12, n° 34): the colour of its node.
    stateLine(g, x0, x1, y, state, c) {
      g.fillStyle = { Stopped: c.stStop, Running: c.stRun, Error: c.stErr }[state];
      const h = state === "Stopped" ? 3 : 3.5;
      g.fillRect(x0, y + (3 - h) / 2, Math.max(x1 - x0, 1), h);
    },
    // The timer of the engine stopped: a thick dotted line on the row of its wake-ups.
    timerOff(g, x0, x1, y, color) {
      g.strokeStyle = color;
      g.lineWidth = 3;
      g.setLineDash([2, 3]);
      g.beginPath();
      g.moveTo(x0, y);
      g.lineTo(x1, y);
      g.stroke();
      g.setLineDash([]);
      g.lineWidth = 1;
    },
    // The engine thread finished: its lane in the grey of the absence, from its end on.
    finished(g, x0, x1, y, h, c) {
      g.fillStyle = c.off;
      g.fillRect(x0, y, Math.max(x1 - x0, 1), h);
      g.fillStyle = c.muted;
      g.fillRect(x0, y, 2, h);
    },
    // The steps owed: a bracket under the lane, in ink.
    owed(g, x0, x1, yb, color) {
      g.lineWidth = 2;
      g.strokeStyle = color;
      g.beginPath();
      g.moveTo(x0, yb - 3);
      g.lineTo(x0, yb);
      g.lineTo(x1, yb);
      g.lineTo(x1, yb - 3);
      g.stroke();
      g.lineWidth = 1;
    },
    // An exception raised: a vermilion bar across the block, a little higher and lower, at the end
    // of the method that raises it.
    exception(g, px, y, h, color) {
      g.fillStyle = color;
      g.fillRect(px - 1.5, y - 3, 3, h + 6);
    },
    // A signal ignored at its handling: a small cross.
    ignored(g, px, y, color) {
      g.strokeStyle = color;
      g.lineWidth = 2;
      g.beginPath();
      g.moveTo(px - 4, y - 4);
      g.lineTo(px + 4, y + 4);
      g.moveTo(px + 4, y - 4);
      g.lineTo(px - 4, y + 4);
      g.stroke();
      g.lineWidth = 1;
    },
    // The limit of a paced tick: a vertical line, in ink.
    deadline(g, px, y0, y1, color) {
      g.lineWidth = 2;
      g.strokeStyle = color;
      g.beginPath();
      g.moveTo(px, y0);
      g.lineTo(px, y1);
      g.stroke();
      g.lineWidth = 1;
    },
  };

  // The path of a vertical mark from y0 to y1 at its exact instant `exact`, or, moved apart to
  // `px`, a vertical at px with an oblique of Bend px at each end, which joins the exact instant:
  // the mark touches its lanes where the event happens. Returns the point before the end, for the
  // direction of a head.
  const Bend = 8;
  // The opacity of the lane of the box over the signals that pass behind it.
  const BoxVeil = 0.65;
  // The dots of the commands on the queue line of the engine, moved apart when they arrive at nearly
  // the same instant (doc 46, n° 10; task 15, n° 5): in their real order, 12 px apart (3 px of white
  // between two dots, as the triggers of the interface), never past the end of their wait, of
  // which 3 px stay visible (review 49, n° 11). Returns a Map, arrow -> x of its dot, for the moved
  // ones only.
  function commandArrivals(arrows, x) {
    const out = new Map();
    let last = -Infinity;
    const down = arrows.filter((a) => a.op === "signal" && !a.up).sort((p, q) => p.at - q.at);
    for (const a of down) {
      const exact = x(a.at);
      let px = exact;
      // 3 px of its wait stay visible (review 49, n° 11).
      if (exact >= 0 && px < last + ArrivalGap) px = Math.min(last + ArrivalGap, Math.max(exact, x(a.end) - 3));
      if (px !== exact) out.set(a, px);
      if (exact >= 0) last = px;
    }
    return out;
  }

  function bentPath(g, px, y0, y1, exact) {
    const dir = Math.sign(y1 - y0);
    g.beginPath();
    g.moveTo(exact, y0);
    if (Math.abs(px - exact) < 0.75) {
      g.lineTo(exact, y1);
      return [exact, y0];
    }
    g.lineTo(px, y0 + dir * Bend);
    g.lineTo(px, y1 - dir * Bend);
    g.lineTo(exact, y1);
    return [px, y1 - dir * Bend];
  }

  // The pictograms of the legend and of the chips, on a small canvas of W × H: the marks above.
  const GlyphSize = [26, 18];
  const Glyphs = {
    step: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "step", c, "engine"),
    copy: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "copy", c, "engine"),
    slot: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "slot", c, "gui"),
    paint: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "paint", c, "gui"),
    // The handling of an action: its name in a frame above a narrow block, as in the figure, where
    // the frame sits above the lane (task 10, n° 5).
    action: (g, c, W, H) => {
      g.fillStyle = c.panel;
      g.fillRect(3, 0, W - 6, 9);
      g.strokeStyle = c.guiAct;
      g.strokeRect(3.5, 0.5, W - 7, 8);
      g.fillStyle = c.guiAct;
      g.font = "600 7px 'IBM Plex Sans', system-ui, sans-serif";
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText("nom", W / 2, 5);
      Mark.block(g, 4, 11, 5, H - 12, "click", c, "gui");
    },
    gil: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "gil", c, "engine"),
    wait: (g, c, W, H) => Mark.block(g, 2, 4, W - 4, H - 8, "wait", c, "gui"),
    finished: (g, c, W, H) => Mark.finished(g, 2, W - 2, 3, H - 6, c),
    tick: (g, c, W, H) => Mark.trigger(g, W / 2, H - 4, "timer", c.engine),
    poll: (g, c, W, H) => Mark.trigger(g, W / 2, H - 4, "timer", c.gui),
    click: (g, c, W, H) => Mark.trigger(g, W / 2, H - 4, "user", c.guiAct),
    code: (g, c, W, H) => Mark.trigger(g, W / 2, H - 4, "code", c.guiAct),
    paintRequest: (g, c, W, H) => Mark.dot(g, W / 2, H / 2, c.gui),
    drain: (g, c, W, H) => Mark.ring(g, W / 2, H / 2, c.gui, c.panel),
    direct: (g, c, W, H) => Mark.direct(g, W / 2, H / 2, c.guiIn),
    written: (g, c, W, H) => { g.font = NameFonts.written; g.fillStyle = c.ink; g.textBaseline = "middle"; g.fillText("f()", 2, H / 2 + 1); },
    provided: (g, c, W, H) => { g.font = NameFonts.provided; g.fillStyle = c.provided; g.textBaseline = "middle"; g.fillText("f()", 2, H / 2 + 1); },
    clickWait: (g, c, W, H) => Mark.wait(g, 2, W - 2, H / 2, c.guiAct),
    waitEngine: (g, c, W, H) => Mark.wait(g, 2, W - 2, H / 2, c.engine),
    // A wait has the colour of the work that posted the event: both, one above the other.
    waitBoth: (g, c, W, H) => { Mark.wait(g, 2, W - 2, H / 2 - 3, c.guiAct); Mark.wait(g, 2, W - 2, H / 2 + 3, c.engine); },
    arrowUp: (g, c, W, H) => { Mark.signal(g, W / 2, H - 1, 4 + Dot, c.engine); Mark.dot(g, W / 2, 4, c.engine); },
    arrowDown: (g, c, W, H) => { Mark.signal(g, W / 2, 1, H - 4 - Dot, c.guiAct); Mark.dot(g, W / 2, H - 4, c.guiAct); },
    // The request and the acknowledgement leave at the end of a reception: in its colour.
    request: (g, c, W, H) => { Mark.signal(g, W / 2, 1, H - 4 - Dot, c.guiIn); Mark.dot(g, W / 2, H - 4, c.guiIn); },
    signalBoth: (g, c, W, H) => {
      Mark.signal(g, W / 2 - 5, H - 1, 4 + Dot, c.engine);
      Mark.dot(g, W / 2 - 5, 4, c.engine);
      Mark.signal(g, W / 2 + 5, 1, H - 4 - Dot, c.guiAct);
      Mark.dot(g, W / 2 + 5, H - 4, c.guiAct);
    },
    // The part of a step that runs in numpy, without the GIL (task 12, n° 30).
    numpy: (g, c, W, H) => { Mark.block(g, 2, 4, (W - 4) / 3, H - 8, "step", c, "engine"); Mark.block(g, 2 + (W - 4) / 3, 4, ((W - 4) * 2) / 3, H - 8, "numpy", c, "engine"); },
    box: (g, c, W, H) => Mark.boxSegment(g, 2, W - 2, 4, H - 4, "full", c),
    boxEmpty: (g, c, W, H) => Mark.boxSegment(g, 2, W - 2, 4, H - 4, "empty", c),
    lost: (g, c, W, H) => Mark.boxSegment(g, 2, W - 2, 4, H - 4, "lost", c),
    queued: (g, c, W, H) => {
      Mark.boxSegment(g, 2, W - 2, 4, H - 4, "full", c);
      g.fillStyle = c.ink;
      g.font = "600 8px 'IBM Plex Mono', ui-monospace, monospace";
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText("×3", W / 2, H / 2 + 0.5);
    },
    // An access ends on the edge of the box, which a signal never touches: the edge is drawn.
    put: (g, c, W, H) => { Mark.boxSegment(g, 2, W - 2, -4, 5, "empty", c); Mark.access(g, W / 2, H - 1, 5, c.engine); },
    take: (g, c, W, H) => { Mark.boxSegment(g, 2, W - 2, H - 5, H + 4, "empty", c); Mark.access(g, W / 2, 1, H - 5, c.gui); },
    states: (g, c, W, H) => {
      Mark.stateLine(g, 1, W / 3, H / 2 - 1.5, "Running", c);
      Mark.stateLine(g, W / 3, (2 * W) / 3, H / 2 - 1.5, "Stopped", c);
      Mark.stateLine(g, (2 * W) / 3, W - 1, H / 2 - 1.5, "Error", c);
    },
    timerOff: (g, c, W, H) => Mark.timerOff(g, 2, W - 2, H / 2, c.engine),
    owed: (g, c, W, H) => Mark.owed(g, 3, W - 3, H - 5, c.annot),
    deadline: (g, c, W, H) => Mark.deadline(g, W / 2, 2, H - 2, c.annot),
    exception: (g, c, W, H) => { Mark.block(g, 2, 4, W / 2 - 2, H - 8, "step", c, "engine"); Mark.exception(g, W / 2 + 1, 4, H - 8, c.error); },
    ignored: (g, c, W, H) => { Mark.wait(g, 2, W / 2, H / 2, c.engine); Mark.ignored(g, W / 2 + 4, H / 2, c.ink); },
  };
  Glyphs.ack = Glyphs.request;
  Glyphs.signal = Glyphs.signalBoth;

  // The waits of a legend, "waits:act+engine": one dashed line per colour of emitter, one above the
  // other (act, own, in: the three blues of the interface; engine).
  const waitsGlyph = (name) => (!name || !name.startsWith("waits:") ? null : (g, c, W, H) => {
    const tones = name.slice(6).split("+");
    const colour = (t) => (t === "engine" ? c.engine : guiTone(c, t));
    tones.forEach((t, i) => Mark.wait(g, 2, W - 2, H / 2 + (i - (tones.length - 1) / 2) * 5, colour(t)));
  });

  // Paints the pictograms of a part of the page (the legend, the texts of a step).
  // A content that scrolls sideways in its own frame says so (doc 40, n° 2 to 4): a fade at the
  // edge where more lies, and a line under it while it can scroll. The code of a step, the table of
  // the threads, the figures of layer 1 (their frame scrolls to the new element, Layer1Figures),
  // an excerpt in UML.
  const ScrollerSelector = "pre.code, .map-scroll, .l1-scroll, .uml-excerpt, .uml-frame";
  function scrollHints(root) {
    for (const scroller of root.querySelectorAll(ScrollerSelector)) {
      if (scroller.parentElement.classList.contains("scroll-frame")) continue;
      const frame = document.createElement("div");
      frame.className = "scroll-frame";
      scroller.before(frame);
      frame.append(scroller);
      const note = document.createElement("div");
      note.className = "scroll-note";
      note.setAttribute("aria-hidden", "true");
      note.textContent = "faire défiler de côté →";
      // An excerpt in UML is tall: its hint above it, where the eye starts (doc 44, n° 5).
      if (scroller.classList.contains("uml-excerpt")) frame.before(note);
      else frame.after(note);
      frame.noteEl = note;
      scroller.addEventListener("scroll", () => scrollState(frame), { passive: true });
      scrollState(frame);
    }
  }
  function scrollState(frame) {
    const scroller = frame.firstElementChild;
    const more = scroller.scrollWidth - scroller.clientWidth > 2;
    frame.classList.toggle("can-left", more && scroller.scrollLeft > 2);
    frame.classList.toggle("can-right", more && scroller.scrollLeft < scroller.scrollWidth - scroller.clientWidth - 2);
    const note = frame.noteEl || frame.nextElementSibling;
    if (note) {
      note.hidden = !more;
      const left = frame.classList.contains("can-left");
      const right = frame.classList.contains("can-right");
      note.textContent = `${left ? "← " : ""}faire défiler de côté${right ? " →" : ""}`;
    }
  }
  // The cells of the table of the threads (C 28, B 23) carry the name of their column: on a phone,
  // each row becomes a card, its method as its title (doc 40, n° 4).
  function labelCells(root) {
    for (const table of root.querySelectorAll(".map-table")) {
      const heads = [...table.querySelectorAll("thead th")].map((th) => th.textContent);
      for (const row of table.querySelectorAll("tbody tr")) {
        [...row.children].forEach((td, i) => td.setAttribute("data-label", i === 0 ? "" : heads[i] || ""));
      }
    }
  }

  function paintGlyphs(root) {
    const c = palette();
    const { alpha, filter } = faded();
    const ratio = window.devicePixelRatio || 1;
    const [W, H] = GlyphSize;
    for (const canvas of root.querySelectorAll("canvas.glyph")) {
      const draw = Glyphs[canvas.dataset.glyph] || waitsGlyph(canvas.dataset.glyph);
      if (!draw) continue;
      canvas.width = Math.round(W * ratio);
      canvas.height = Math.round(H * ratio);
      const g = canvas.getContext("2d");
      g.setTransform(ratio, 0, 0, ratio, 0, 0);
      g.clearRect(0, 0, W, H);
      g.globalAlpha = canvas.dataset.look === "faded" ? alpha : 1;
      g.filter = canvas.dataset.look === "faded" ? filter : "none";
      draw(g, c, W, H);
    }
  }

  const laneTint = LaneTintDefault;

  function drawChrono(canvas, w, chrono, now, live = false) {
    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    // A frozen figure widens its field to the left, so that no title hides a real event of its
    // window (titleField). A live figure keeps its scale: its marks pass behind the titles on their
    // way out of the view.
    if (!live) {
      const measure = canvas.getContext("2d");
      measure.font = TitleFont;
      const titles = Object.fromEntries(chrono.lanes.map(([id, title]) => [id, measure.measureText(title).width + TitleRoom]));
      const field = frozenField(w, chrono, now, width, (lane) => titles[lane] || 0);
      if (field > chrono.window * ms) chrono = { ...chrono, window: field / ms };
    }
    const has = (layer) => chrono.layers.includes(layer);
    const laneH = 38;
    const boxH = 36;
    const gap = 26;
    // The titles of the lanes of the threads have a row of their own, above the row of the triggers
    // of their queue: no mark ever passes under a title (doc 26, n° 10; doc 31, n° 15).
    const TitleRow = 14;
    const span = chrono.window * ms;
    const x = (t) => width - ((now - t) / span) * width;
    // The rows of the waits of the queue of the interface: a third row raises the lane, so that it
    // passes under neither the title nor the names of the actions.
    const waitRows = queueTracks(w, chrono, now, x, !chrono.lanes.some(([id]) => id === "engine"));
    const waitRise = Math.max(0, waitRows.count - 2) * QueueRowGap;
    // The triggers of the queue of the interface, moved apart when simultaneous (doc 44, n° 9).
    const spread = triggerSpread(w, chrono, now, x, !chrono.lanes.some(([id]) => id === "engine"), waitRows.rows, width);
    const tx = (mark, t) => (spread.has(mark) ? spread.get(mark) : x(t));
    // The triangles of the interface lane, drawn after the waits and the dots of their row.
    const lateTriggers = [];
    const rowY = (lane, row) => lane.y - 6 - row * QueueRowGap;
    const top = (chrono.cote ? 44 : 28) + TitleRow + waitRise;
    const lanes = {};
    let y = top;
    // Layer 5: under the blocks of a thread, a row for the names of the methods.
    const blockH = laneH - 10;
    const nameRow = chrono.methods ? 14 : 0;
    // A second row of names under the interface (chrono.secondNames, C 27; task 15, n° 1).
    const secondRow = chrono.methods && chrono.secondNames ? SecondNameRow : 0;
    for (const [id, title] of chrono.lanes) {
      const h = id === "box" ? boxH : laneH + nameRow + (id === "gui" ? secondRow : 0);
      // Above the box, room for the queue line of the interface and the names of the signals;
      // above the engine lane, the row of its title.
      if (id === "box") y += 14;
      if (id === "engine") y += TitleRow;
      lanes[id] = { y, h, title };
      y += h + gap;
    }
    // The middle of the title of a lane: on its own row for a thread, above the dimension line of
    // the period when the figure has one; the box keeps its title on the row of its accesses.
    // Since task 12, n° 1: right above the lane, whatever the lane; on its top edge in the variant
    // cadre (LaneTints).
    const titleY = (id, lane) => (LaneTints[laneTint] && LaneTints[laneTint].legend && !(chrono.lanes.length === 1 && chrono.lanes[0][1] === "Un fil") ? lane.y - 0.5 : lane.y - 8);
    // A line under the engine lane for its labels (retard, states), then the axis.
    // With the steps owed, the simulated time of the tick coted goes on a second row (C 7: Δt under
    // Δτ, so that the two are told apart, doc 18, task 10, n° 10).
    const labelRow = has("owed") && chrono.stepsCote ? (chrono.remainder ? 50 : 34) : has("deadline") || has("states") || has("owed") || chrono.stepsCote ? 16 : 0;
    const height = y - gap + labelRow + 46;
    if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) {
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.height = `${height}px`;
    }
    const g = canvas.getContext("2d");
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    g.clearRect(0, 0, width, height);
    const isFresh = (layer) => (Array.isArray(chrono.fresh) ? chrono.fresh.includes(layer) : chrono.fresh === layer);
    const { alpha: fadedAlpha, filter: fadedFilter } = faded();
    const alpha = (layer) => (chrono.fresh === null || isFresh(layer) ? 1 : fadedAlpha);
    // The opacity of what follows; a faded element also goes through the faded filter.
    const fade = (a) => {
      g.globalAlpha = a;
      g.filter = a === fadedAlpha ? fadedFilter : "none";
    };
    const c = palette();
    // A new element keeps its colour and is underlined in the colour of the new, at full opacity:
    // under a block, beside a mark, under a label. Nothing else is drawn in that colour.
    const underline = (x0, x1, y) => {
      // The reader may hide the marks of the new (the box Nouveauté, task 7, n° 1).
      if (chrono.hideNovelty) return;
      g.save();
      fade(1);
      g.strokeStyle = c.novelty;
      g.lineWidth = 3;
      g.beginPath();
      g.moveTo(x0, y);
      g.lineTo(x1, y);
      g.stroke();
      g.restore();
    };
    // Text written on a block of colour `fill` drawn at opacity `a`: the ink or the panel colour,
    // whichever reads better on the colour actually seen.
    const textOn = (fill, a) => {
      const seen = mixHex(fill, c.panel, a);
      return contrast(c.ink, seen) >= contrast(c.panel, seen) ? c.ink : c.panel;
    };
    const laneOf = (th) => (th === "engine" && lanes.engine ? lanes.engine : lanes.gui);
    // The vertical marks of the box and of the signals, placed once: the diamonds come after the takes.
    const arrows = spreadMarks(arrowMarks(w, chrono, now, new Set(Object.keys(lanes))), x, width);
    const thin = thinReceptions(w, chrono, now, arrows, x);
    const directs = directPlaces(w, now, arrows, x, thin);
    const axisY = height - 26;
    g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
    g.textBaseline = "middle";

    // Time axis: milliseconds of real time since the start.
    const origin = w.startedAt;
    const every = axisStep(width / (span / ms));
    g.strokeStyle = c.grid;
    g.fillStyle = c.muted;
    g.textAlign = "center";
    const gridXs = [];
    for (let t = Math.max(0, Math.ceil((now - span - origin) / (every * ms)) * every); t * ms + origin <= now; t += every) {
      const px = Math.round(x(t * ms + origin)) + 0.5;
      gridXs.push(px);
      g.beginPath();
      g.moveTo(px, top - 8);
      g.lineTo(px, axisY - 12);
      g.stroke();
      if (px > 18 && px < width - 18) g.fillText(`${t} ms`, px, axisY);
    }
    // The time axis itself: a line with its arrow to the right, under the lanes.
    const axisLineY = axisY - 12;
    g.strokeStyle = c.muted;
    g.fillStyle = c.muted;
    g.lineWidth = 1.3;
    g.beginPath();
    g.moveTo(0, axisLineY);
    g.lineTo(width - 1, axisLineY);
    g.stroke();
    g.lineWidth = 1;
    arrowHead(g, 0, axisLineY, width - 1, axisLineY, ArrowHead);
    g.textAlign = "right";
    g.fillStyle = c.ink;
    // A view slid into the past (the position of the view): its right edge is not "maintenant".
    g.fillText(chrono.offset ? "plus tard →" : "maintenant ↑", width - 2, height - 8);
    g.textAlign = "left";
    g.fillStyle = c.muted;
    g.font = "italic 13px 'Cambria Math', 'STIX Two Math', serif";
    g.fillText("τ", 2, height - 8);
    g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
    // On a narrow figure, the short label leaves room for "maintenant".
    const axisLabel = " : axe du temps réel, en millisecondes →";
    const room = width - g.measureText(chrono.offset ? "plus tard →" : "maintenant ↑").width - 24;
    g.fillText(g.measureText(axisLabel).width + 9 < room ? axisLabel : " : temps réel (ms) →", 9, height - 8);

    // Lanes. A new lane has its title underlined (drawn last).
    const isNewLane = (id) => (id === "engine" && isFresh("engineLane")) || (id === "box" && isFresh("box"));
    // Under trial (doc 18, task 12, n° 1): the ground of a lane, of the colour of its owner (LaneTints).
    const tint = LaneTints[laneTint] || LaneTints.filets;
    const owner = (id) => (chrono.lanes.length === 1 && chrono.lanes[0][1] === "Un fil" ? null : { gui: c.gui, box: c.box, engine: c.engine }[id]);
    // In the dark theme, every share one notch stronger: the ground of a lane stands out from the
    // panel, and the top of a lane shows (doc 40, n° 20).
    const notch = contrast(c.panel, "#ffffff") > 7 ? 1.6 : 1;
    const ground = (id, share) => (owner(id) && share ? mixHex(owner(id), c.panel, share * notch) : c.panel);
    const laneFill = (id) => ground(id, tint.fill);
    // The zone of a lane, above it: its title, its triggers, the queue line of the engine.
    // Above the interface, 4 px over the frames of the names of the actions on the upper row (doc 40, n° 22).
    const zoneTop = (id, lane) => lane.y - (id === "box" ? 16 : id === "engine" ? 25 : 32 + waitRise);
    for (const [id, lane] of Object.entries(lanes)) {
      const zt = zoneTop(id, lane);
      if (owner(id) && tint.zone) {
        g.fillStyle = ground(id, tint.zone);
        g.fillRect(0, zt, width, lane.y - zt);
      }
      g.fillStyle = laneFill(id);
      g.fillRect(0, lane.y, width, lane.h);
      if (!owner(id)) {
        g.strokeStyle = c.grid;
        g.strokeRect(0.5, lane.y + 0.5, width - 1, lane.h - 1);
        continue;
      }
      if (tint.border) {
        g.strokeStyle = mixHex(owner(id), c.panel, tint.border);
        g.strokeRect(0.5, lane.y + 0.5, width - 1, lane.h - 1);
      }
      if (tint.top) {
        g.fillStyle = mixHex(owner(id), c.panel, Math.min(1, tint.top * notch));
        g.fillRect(0, zt, width, 1);
      }
      if (tint.bottom) {
        g.fillStyle = mixHex(owner(id), c.panel, tint.bottom);
        g.fillRect(0, lane.y + lane.h - 2.5, width, 2.5);
      }
    }

    // The same time marks, very pale, across the lanes: the blocks line up with the axis below.
    g.strokeStyle = c.grid;
    fade(0.8);
    for (const px of gridXs) {
      for (const lane of Object.values(lanes)) {
        g.beginPath();
        g.moveTo(px, lane.y + 1);
        g.lineTo(px, lane.y + lane.h - 1);
        g.stroke();
      }
    }
    fade(1);

    // The lane that runs the steps: the engine thread, or the only thread before it exists.
    const stepLane = lanes.engine || lanes.gui;
    const labelY = stepLane ? stepLane.y + stepLane.h + 10 : 0;

    // States band, under the engine lane.
    if (has("states") && stepLane) {
      fade(alpha("states"));
      const lane = stepLane;
      const log = w.runStateLog.filter((e) => e.who === "worker" && e.at <= now);
      let state = "Stopped";
      // Before the construction of the engine (layer 5), no engine, no state; before the origin of
      // any figure, nothing (task 13, n° 12).
      let from = Math.max(now - span, w.startedAt);
      const names = { Stopped: "Arrêté", Running: "En marche", Error: "Erreur" };
      const segments = [];
      for (const e of log) {
        if (e.at > from) segments.push([from, e.at, state]);
        state = e.runState;
        from = Math.max(from, e.at);
      }
      // After the end of the engine thread (shutdown()), no state of that thread any more.
      const ended = w.marks.find((m) => m.th === "engine" && m.kind === "finished" && m.at <= now);
      segments.push([from, ended ? Math.max(ended.at, from) : now, state]);
      for (const [a, b, s] of segments) {
        if (b <= a) continue;
        const x0 = Math.max(x(a), 0);
        const x1 = x(b);
        Mark.stateLine(g, x0, x1, lane.y + lane.h + 2, s, c);
        // The name in the colour of its state, as the node of the diagram (task 12, n° 34).
        g.fillStyle = { Stopped: c.stStop, Running: c.stRun, Error: c.stErr }[s];
        g.textAlign = "left";
        g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
        const label = names[s];
        if (x1 - x0 > g.measureText(label).width + 8) {
          g.fillText(label, x0 + 3, labelY + 4);
          if (isFresh("states")) underline(x0 + 3, x0 + 3 + g.measureText(label).width, labelY + 11);
        }
        g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
      }
      fade(1);
    }

    // Tick wake-ups: a triangle at the due time; once the wait is introduced, a late tick also has
    // its wait in the queue, until its handling, in the colour of its timer. On the lane of the
    // interface, the wait takes its own row (queueTracks); on the engine lane, the row of the ticks.
    if (has("tick") && stepLane) {
      for (const fire of w.timerFires) {
        if (fire.name !== "runTick" || fire.at > now) continue;
        const px = tx(fire, fire.due);
        // Drawn while any part of it is in view: its triangle, or its wait (task 12, n° 25).
        if (px < -6 && !(has("clickWait") && fire.at - fire.due > 1 * ms && x(fire.at) > 0)) continue;
        const lane = stepLane;
        if (has("clickWait") && fire.at - fire.due > 1 * ms) {
          const y = waitRows.rows.has(fire) ? rowY(lane, waitRows.rows.get(fire)) : lane.y - 6;
          fade(alpha("clickWait"));
          if (isFresh("clickWait")) underline(Math.max(px + 5, 0), x(fire.at), y - 5);
          Mark.wait(g, Math.max(px + 5, 0), x(fire.at), y, c.engine, px, lane.y - 2);
        }
        fade(alpha("tick"));
        if (isFresh("tick")) underline(px - 6, px + 6, lane.y - 14);
        if (lane === lanes.gui) {
          const a = alpha("tick");
          lateTriggers.push(() => { fade(a); Mark.trigger(g, px, lane.y - 2, "timer", c.engine, c.panel); });
        } else Mark.trigger(g, px, lane.y - 2, "timer", c.engine);
      }
      fade(1);
    }
    // The timer of the interface (the delivery period): its wake-ups, on the interface lane, as
    // the wake-ups of the tick on the lane of the steps.
    if (has("poll") && lanes.gui) {
      fade(alpha("poll"));
      for (const fire of w.timerFires) {
        if (fire.name !== "__pollDelivery" || fire.at > now) continue;
        const px = tx(fire, fire.due);
        if (px < -4) continue;
        const lane = lanes.gui;
        if (isFresh("poll")) underline(px - 6, px + 6, lane.y - 14);
        const a = alpha("poll");
        lateTriggers.push(() => { fade(a); Mark.trigger(g, px, lane.y - 2, "timer", c.gui, c.panel); });
      }
      fade(1);
    }
    // The synchronous flow: from a deposit to its acknowledgement, the timer of the engine is
    // stopped; a dotted line on the row of its wake-ups, where none comes.
    if (has("timerOff") && stepLane) {
      fade(alpha("timerOff"));
      const marks = w.marks.filter((m) => m.th === "engine" && (m.kind === "timerStop" || m.kind === "timerStart") && m.at <= now);
      const y = stepLane.y - 6;
      marks.forEach((m, i) => {
        if (m.kind !== "timerStop") return;
        const next = marks.slice(i + 1).find((o) => o.kind === "timerStart");
        const x0 = Math.max(x(m.at), 0);
        const x1 = x(next ? next.at : now);
        if (x1 <= 0) return;
        if (isFresh("timerOff")) underline(x0, x1, y + 5);
        Mark.timerOff(g, x0, x1, y, c.engine);
      });
      fade(1);
    }

    // The end of the engine thread (layer 5, shutdown()): nothing more runs on its lane.
    if (has("finished") && lanes.engine) {
      const end = w.marks.find((m) => m.th === "engine" && m.kind === "finished" && m.at <= now);
      if (end) {
        fade(alpha("finished"));
        const x0 = Math.max(x(end.at), 0);
        Mark.finished(g, x0, width - 1, lanes.engine.y + 1, lanes.engine.h - 2, c);
        if (isFresh("finished")) underline(x0, width - 1, lanes.engine.y + lanes.engine.h - 2.5);
        g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
        g.fillStyle = c.muted;
        g.textAlign = "left";
        if (width - x0 > 70) g.fillText("fil terminé", x0 + 6, lanes.engine.y + lanes.engine.h / 2);
        g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
        fade(1);
      }
    }

    // Blocks.
    const actionFlags = [];
    const stepNumbers = [];
    // A block begun before the origin is not drawn: its cause is pruned there (review 49, n° 6: the
    // wait for the GIL left by the settings).
    const blockOrigin = w.startedAt === undefined ? -Infinity : w.startedAt;
    for (const block of w.blocks) {
      const layer = layerOf(block);
      if (!has(layer) || block.start > now || block.start < blockOrigin) continue;
      const end = block.end === null ? now : Math.min(block.end, now);
      if (end < now - span) continue;
      const lane = laneOf(block.th);
      const x0 = Math.max(x(block.start), 0);
      const x1 = x(end);
      const a = alpha(layer);
      // The part of a step spent in numpy releases the GIL: drawn apart where the GIL is (n° 30).
      const look = layer === "step" && block.numpy && has("gil") ? "numpy" : layer;
      // A faded block lets nothing show through: the time marks of the lane stay behind it (task 12,
      // n° 30). A piece that continues the previous one (the numpy part of a step) overlaps it a
      // little, so that no seam shows between them.
      const from = !block.first && layer === "step" && look === "step" && x0 > 0 ? x0 - 0.75 : x0;
      if (layer !== "gil" && layer !== "wait") {
        fade(1);
        g.fillStyle = laneFill(lane === lanes.engine ? "engine" : "gui");
        g.fillRect(from, lane.y + 5, Math.max(x1 - from, 1), blockH);
      }
      fade(a);
      const fill = Mark.fill(layer, c);
      Mark.block(g, from, lane.y + 5, Math.max(x1 - from, 1), blockH, look, c, block.th, GuiWork[block.waitingFor] || null);
      if (block.first && x0 > 0 && layer !== "gil" && layer !== "wait") {
        g.fillStyle = c.panel;
        g.fillRect(x0, lane.y + 5, 1, blockH);
      }
      // The numpy part of a step is new with the GIL that it releases (doc 40, n° 16).
      if (isFresh(layer) || (look === "numpy" && isFresh("gil"))) underline(x0, Math.max(x1, x0 + 2), lane.y + 5 + blockH + 2.5);
      // A step shows its number; a drawing, the number of the step whose state it shows: the
      // same number as in the box. A number that does not fit is left out, never cut. The numbers
      // are never faded: they must read on a faded block too.
      const numbered = (layer === "step" || layer === "paint") && Number.isInteger(block.detail);
      // The block of an action is named after the action, never after its trigger.
      const label = numbered ? String(block.detail) : layer === "click" ? actionName(block.label || "clic") : Names[layer] || "";
      let room = numbered ? 4 : 6;
      if (numbered) g.font = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
      // A number too wide for its block tries two smaller sizes before being left out: at 8 px, it
      // may fill its block from edge to edge (doc 40, n° 7: the steps 10 to 12 of a phone).
      const smaller = (w0) => {
        if (w0 <= g.measureText(label).width + room) g.font = "600 9.5px 'IBM Plex Mono', ui-monospace, monospace";
        if (w0 <= g.measureText(label).width + room) {
          g.font = "600 8px 'IBM Plex Mono', ui-monospace, monospace";
          room = 0;
        }
      };
      if (numbered) smaller(x1 - x0);
      // A step cut in pieces (its numpy part): its number over the whole step, written once all
      // the blocks are drawn (task 12, n° 30).
      let whole = block;
      if (numbered && layer === "step" && block.first) {
        for (let next; (next = w.blocks.find((o) => o.span === whole.span && o.kind === "step" && o.detail === block.detail && !o.first && Math.abs(o.start - whole.end) < 1e-6));) whole = next;
      }
      if (whole !== block) {
        const wx1 = x(whole.end === null ? now : Math.min(whole.end, now));
        g.font = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
        room = 4;
        smaller(wx1 - x0);
        const cx = (x0 + wx1) / 2;
        if (wx1 - x0 > g.measureText(label).width + room) {
          stepNumbers.push({ label, cx, cy: lane.y + 5 + blockH / 2, font: g.font, ink: cx <= x1 || !has("gil") ? textOn(fill, a) : c.ink });
        }
      } else if (label && block.first && x1 - x0 > g.measureText(label).width + room) {
        const cx = (x0 + x1) / 2;
        const cy = lane.y + 5 + blockH / 2;
        let ink = layer === "step" || layer === "slot" || layer === "click" ? textOn(fill, a) : c.ink;
        if (numbered) fade(1);
        if (layer === "paint" && numbered) {
          // On the hatching, the number sits on a plate of the colour of the panel.
          const tw = g.measureText(label).width;
          g.fillStyle = c.panel;
          g.fillRect(cx - tw / 2 - 3, cy - 7, tw + 6, 14);
          ink = c.ink;
        }
        g.fillStyle = ink;
        g.textAlign = "center";
        g.fillText(label, cx, cy);
      } else if (layer === "click" && block.first && x1 > 0) {
        // The block of an action too narrow for its name: the name in a frame, in the margin above
        // the lane, after its trigger (actionFlags, below). A reception is never named so: the name
        // is what tells the handling of an action from a reception, both plain blocks of the
        // interface.
        const span = w.spans.find((o) => o.id === block.span);
        const message = span && span.message !== null ? w.messages.find((m) => m.id === span.message) : null;
        actionFlags.push({ label, x0, trigger: message ? tx(message, message.posted) : x0, span: block.span, a, fresh: isFresh(layer) });
      }
      g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
      fade(1);
    }
    g.font = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
    g.textAlign = "center";
    for (const n of stepNumbers) {
      g.font = n.font;
      g.fillStyle = n.ink;
      g.fillText(n.label, n.cx, n.cy);
    }
    g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
    // The thin receptions of the state and of the error (layer 5).
    for (const r of thin) {
      if (r.px < 0) continue;
      const lane = lanes.gui;
      fade(alpha("slot"));
      Mark.block(g, r.px, lane.y + 5, ThinReception, blockH, "slot", c, "gui");
      if (isFresh("slot")) underline(r.px, r.px + ThinReception, lane.y + 5 + blockH + 2.5);
      fade(1);
    }
    // The exception, at the end of the method that raises it (the vermilion says nothing else).
    if (has("states")) {
      for (const m of w.marks) {
        if (m.kind !== "exception" || m.at > now || x(m.at) < 0) continue;
        const lane = laneOf(m.th);
        fade(alpha("states"));
        Mark.exception(g, x(m.at), lane.y + 5, blockH, c.error);
        if (isFresh("states")) underline(x(m.at) - 4, x(m.at) + 4, lane.y + 5 + blockH + 6);
        fade(1);
      }
    }
    // The names of the actions: in a frame, in the margin above the lane of the interface, right
    // of their trigger, never over a block (doc 31, n° 8). The row also holds the triangles, the
    // dots and the waits of that queue: a name that would reach the next of them is shortened.
    g.font = "600 10px 'IBM Plex Sans', system-ui, sans-serif";
    const flagRow = flagObstacles(w, chrono, now, x, lanes.gui === stepLane, spread);
    // The title of the interface lane sits on the row of the triggers, at its left (task 12, n° 1):
    // a name goes after it. The upper row, free: a name that does not fit on the row of the
    // triggers goes there, whole. Shortened only if both rows are taken.
    g.font = TitleFont;
    const guiTitleEnd = lanes.gui ? g.measureText(lanes.gui.title).width + 14 : 0;
    g.font = "600 10px 'IBM Plex Sans', system-ui, sans-serif";
    flagRow.push([0, guiTitleEnd]);
    // A dimension line over the lane of the interface takes that row along its length only.
    const upperRow = [];
    const coteTick = chrono.cote && stepLane === lanes.gui ? coteSpan(w, chrono, now, x, width) : null;
    if (coteTick) upperRow.push([x(coteTick.from) - 8, x(coteTick.to) + 8]);
    for (const f of actionFlags.sort((p, q) => p.x0 - q.x0)) {
      // The dot the action posts itself (a drain, a paint request), moved apart from its trigger
      // (triggerSpread), is passed: the frame starts after it. Never another trigger, which the
      // frame would seem to name; nothing when the trigger is hidden under the title (doc 45, n° 3;
      // doc 46, n° 6).
      let start = Math.max(f.x0, f.trigger + 7, 1);
      if (f.trigger >= guiTitleEnd) {
        for (const [a, b, m] of [...flagRow].sort((p, q) => p[0] - q[0])) {
          if (m && m.span === f.span && a >= f.trigger - 1 && a < start + 4 && b > start && b - a < 30) start = b + 2;
        }
      }
      // 4 px of white at least between two frames (doc 18, task 9, n° 3).
      const fits = (row, lx, tw) => lx >= 1 && lx + tw + 4 < width - 2 && row.every(([a, b]) => lx + tw + 7 < a || lx > b + 3);
      let text = f.label;
      const whole = g.measureText(text).width;
      // Before an obstacle or the right edge, a name moves to the left rather than being cut, while
      // its frame still reaches its trigger (doc 18, task 8, n° 7).
      const before = (row) => Math.min(start, width - 7 - whole, ...row.filter(([a]) => a > start).map(([a]) => a - whole - 5));
      const lowest = f.trigger - whole - 4;
      // A short name that fits nowhere on the right of its trigger goes to its left, whole.
      const leftOf = f.trigger - whole - 10;
      const high = 21 + waitRise;
      const choice = [[flagRow, start, 7], [upperRow, start, high], [upperRow, before(upperRow), high], [flagRow, before(flagRow), 7]]
        .find(([row, lx]) => lx >= lowest && fits(row, lx, whole))
        || (f.label.length <= 8 ? [[upperRow, leftOf, high], [flagRow, leftOf, 7]].find(([row, lx]) => fits(row, lx, whole)) : undefined);
      const [row, lx, rise] = choice || [flagRow, start, 7];
      const flagY = lanes.gui.y - rise;
      if (!choice) {
        const next = Math.min(width - 2, ...flagRow.filter(([a]) => a > lx + 1).map(([a]) => a));
        for (let k = text.length - 1; g.measureText(text).width + 4 > next - lx && k >= 3; k -= 1) text = `${f.label.slice(0, k)}.`;
      }
      const tw = g.measureText(text).width;
      row.push([lx - 1, lx + tw + 4]);
      fade(f.a);
      g.fillStyle = c.panel;
      g.fillRect(lx - 1, flagY - 6, tw + 4, 12);
      g.strokeStyle = c.guiAct;
      g.lineWidth = 1;
      g.strokeRect(lx - 0.5, flagY - 5.5, tw + 3, 11);
      g.fillStyle = c.guiAct;
      g.textAlign = "left";
      g.fillText(text, lx + 1.5, flagY + 0.5);
      if (f.fresh) underline(lx, lx + tw + 3, flagY + 8);
      fade(1);
    }
    g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";

    // Layer 5: the method each piece of work runs, in the row of names under the blocks of its
    // thread (methodNames).
    if (chrono.methods) {
      // Every signal emitted in a direct call: a diamond under the block that emits it, its top on
      // the bottom edge, outlined in the panel; it no longer melts into the block (doc 44, n° 7).
      if (has("direct") && lanes.gui) {
        fade(alpha("direct"));
        for (const m of w.marks) {
          if (m.kind !== "direct" || m.at > now || x(m.at) < 0) continue;
          const px = directs.get(m);
          if (isFresh("direct")) underline(px - 5, px + 5, lanes.gui.y + 5 + blockH + DirectDrop + 7);
          Mark.direct(g, px, lanes.gui.y + 5 + blockH + DirectDrop, guiTone(c, workOfSpan(w, m.span)), c.panel);
        }
      }
      const measure = (font, text) => { g.font = font; return g.measureText(text).width; };
      for (const n of methodNames(w, chrono, now, x, measure, (m) => directs.get(m))) {
        const lane = laneOf(n.th);
        const yb = lane.y + 5 + blockH;
        const y = yb + 8;
        // A written method, or a signal, in the colour of its thread; a provided method in grey.
        const color = n.written || n.direct ? (n.th === "engine" ? c.engine : guiTone(c, n.work)) : c.provided;
        fade(alpha(n.direct ? "direct" : "methods"));
        // The leader from the block, or from the diamond, down to the name, when there is room.
        const lead = yb + (n.direct ? DirectDrop + 4 : 0);
        g.strokeStyle = color;
        g.lineWidth = 1;
        if (lead < y - 4 && !n.onDiamond && !n.joined) {
          g.beginPath();
          g.moveTo(n.px + 0.5, lead);
          g.lineTo(n.px + 0.5, y - 4);
          g.stroke();
        }
        if (n.second) {
          // A square leader from the diamond down to the second row, then to the start of the name.
          const low = y + SecondNameRow - 3;
          g.beginPath();
          g.moveTo(n.px + 0.5, n.short ? y + 4 : yb + DirectDrop + 5);
          g.lineTo(n.px + 0.5, low + 0.5);
          g.lineTo(n.lx > n.px ? n.lx - 2.5 : n.lx + n.tw + 2.5, low + 0.5);
          g.stroke();
        }
        if (n.joined) {
          // Down from the diamond, or the block, under the row of the names, then up to the start of
          // the name.
          const low = yb + DirectLeaderDrop;
          g.beginPath();
          g.moveTo(n.px + 0.5, n.direct || n.onDiamond ? yb + DirectDrop + 5 : yb);
          g.lineTo(n.px + 0.5, low + 0.5);
          g.lineTo(n.lx - 2.5, low + 0.5);
          g.lineTo(n.lx - 2.5, y + 3);
          g.stroke();
        }
        g.font = n.font;
        g.fillStyle = color;
        g.textAlign = "left";
        const ny = n.second ? y + SecondNameRow : y;
        g.fillText(n.text, n.lx, ny + 1);
        // At the step that introduces the names (C 23), the provided methods are new as well as the
        // written ones (task 12, n° 40).
        if ((isFresh("methods") && !n.direct) || (isFresh("direct") && n.direct)) underline(n.lx, n.lx + n.tw, ny + 8);
      }
      fade(1);
      g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
    }

    // The steps owed of each tick: a bracket under its steps, the number made; with
    // chrono.remainder (C 7), the remainder r carried to the next tick. A label that would overlap
    // the previous one keeps the number only.
    if (has("owed") && stepLane) {
      fade(alpha("owed"));
      const owedColor = c.annot;
      g.lineWidth = 2;
      let owedEnd = -Infinity;
      for (const tick of w.tickLog) {
        // With the remainder shown, a tick that owes no step is labelled too (x0.25: "0 pas, reporte 7,5 ms").
        if (tick.end > now || (tick.done < 1 && !chrono.remainder)) continue;
        const x0 = Math.max(x(tick.at), 0);
        const x1 = x(tick.end);
        if (x1 < 0) continue;
        const yb = stepLane.y + stepLane.h + 3;
        g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
        const full = owedLabel(tick, chrono.remainder);
        const next = w.tickLog.find((t) => t.at > tick.at);
        const room = next ? x(next.at) - 6 : width - 2;
        const text = x0 + 1 + g.measureText(full).width <= room ? full : owedLabel(tick, false);
        Mark.owed(g, x0, x1, yb, owedColor);
        // At the right edge, the label moves to the left rather than being cut.
        const lx = Math.min(x0 + 1, width - 2 - g.measureText(text).width);
        if (lx >= owedEnd + 4) {
          owedEnd = lx + g.measureText(text).width;
          if (isFresh("owed")) underline(lx, owedEnd, labelY + 11);
          g.fillStyle = owedColor;
          g.textAlign = "left";
          g.fillText(text, lx, labelY + 4);
        }
        g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
      }
      g.lineWidth = 1;
      fade(1);
    }

    // Limits of the paced ticks.
    if (has("deadline") && stepLane) {
      fade(alpha("deadline"));
      let lagEnd = -Infinity;
      const limitColor = c.annot;
      // A tick without limit (B 6, its first scenario; option noDeadline) is in the log once it ends:
      // the one under way is the last tick of the worker.
      const last = w.worker && w.worker.lastTick;
      const ticks = last && last.unbounded && !w.tickLog.includes(last) ? [...w.tickLog, last] : w.tickLog;
      for (const tick of ticks) {
        if (tick.mode !== "paced" || tick.at > now) continue;
        // Without limit, the steps of a tick, under them, from its start and while it runs, with the
        // steps owed: each tick owes more than the one before. No limit is drawn.
        if (tick.unbounded) {
          const x0 = Math.max(x(tick.at), 0) + 2;
          const x1 = (tick.end !== undefined && tick.end <= now ? x(tick.end) : x(now)) - 2;
          if (x1 <= x0) continue;
          fade(alpha("owed"));
          Mark.owed(g, x0, x1, stepLane.y + stepLane.h + 3, c.annot);
          g.fillStyle = limitColor;
          g.textAlign = "left";
          g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
          const text = `${tick.owed} pas dus`;
          if (x0 + g.measureText(text).width <= x1 + 2 && x0 > lagEnd + 6) {
            g.fillText(text, x0, labelY + 4);
            lagEnd = x0 + g.measureText(text).width;
          }
          g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
          fade(alpha("deadline"));
          continue;
        }
        const px = x(tick.deadline);
        if (px < 0 || px > width) continue;
        if (isFresh("deadline")) underline(px - 6, px + 6, stepLane.y + stepLane.h + 5);
        Mark.deadline(g, px, stepLane.y - 2, stepLane.y + stepLane.h + 2, limitColor);
        // The steps that a late tick made, under them, as the steps owed of C 7 (task 12, n° 23):
        // the label says how many of the steps owed they are.
        if (tick.lagging && tick.end <= now && !has("owed") && x(tick.end) > 0) {
          fade(alpha("owed"));
          // Inset a little: the ticks follow one another without a gap, their brackets keep one.
          Mark.owed(g, Math.max(x(tick.at), 0) + 2, x(tick.end) - 2, stepLane.y + stepLane.h + 3, c.annot);
          fade(alpha("deadline"));
        }
        if (tick.lagging && tick.end <= now) {
          g.fillStyle = limitColor;
          g.textAlign = "left";
          g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
          // The steps made and the steps owed, said in full when the label fits before the next tick
          // (doc 18, task 10, n° 11); else the short form. A label that would overlap the previous
          // one is left out: the bracket of the limit stays.
          const lx = Math.max(x(tick.at), 0) + 2;
          const following = w.tickLog.find((t) => t.at > tick.at);
          const room = following ? x(following.at) - 4 : width - 2;
          const full = `${tick.done} faits sur ${tick.owed} dus : retard`;
          const text = lx + g.measureText(full).width <= room ? full : `${tick.done} sur ${tick.owed} : retard`;
          if (lx > lagEnd + 6) {
            g.fillText(text, lx, labelY + 4);
            lagEnd = lx + g.measureText(text).width;
          }
          g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
        }
      }
      g.lineWidth = 1;
      fade(1);
    }

    // The dimension line of the period T, or of the real time Δτ elapsed between two ticks
    // (coteSpan). The period separates two due times, whatever delays the handling.
    if (chrono.cote && stepLane) {
      const tick = coteSpan(w, chrono, now, x, width);
      if (tick) {
        const x0 = x(tick.from);
        const x1 = x(tick.to);
        const yc = stepLane.y - 22;
        // An annotation: in ink, never underlined; the new ticks or limits it measures are.
        const color = c.annot;
        g.strokeStyle = color;
        g.fillStyle = color;
        g.lineWidth = 1.2;
        g.setLineDash([2, 3]);
        for (const px of [x0, x1]) {
          g.beginPath();
          g.moveTo(px, yc - 5);
          g.lineTo(px, stepLane.y - 1);
          g.stroke();
        }
        g.setLineDash([]);
        g.beginPath();
        g.moveTo(x0, yc);
        g.lineTo(x1, yc);
        g.stroke();
        for (const [px, dir] of [[x0, 1], [x1, -1]]) {
          g.beginPath();
          const [dx, dy] = [ArrowHead * Math.cos(0.45), ArrowHead * Math.sin(0.45)];
          g.moveTo(px + dir * dx, yc - dy);
          g.lineTo(px, yc);
          g.lineTo(px + dir * dx, yc + dy);
          g.stroke();
        }
        g.lineWidth = 1;
        const label = ` = ${tick.ms} ms`;
        g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
        const labelWidth = g.measureText(label).width;
        g.font = "italic 14px 'Cambria Math', 'STIX Two Math', serif";
        const symbolWidth = g.measureText(tick.symbol).width;
        // Centred on the line, but never past the right edge (doc 18, task 8, n° 7).
        const left = Math.max(2, Math.min((x0 + x1) / 2 - (symbolWidth + labelWidth) / 2, width - 2 - symbolWidth - labelWidth));
        g.textAlign = "left";
        g.fillText(tick.symbol, left, yc - 9);
        g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
        g.fillText(label, left + symbolWidth, yc - 9);
        // Under the steps of the tick that the line ends, the simulated time they cover (C 6):
        // a Δt under each step that has the room, then their sum. In ink, like the dimension line:
        // the width of a block is its real time, Δt the simulated time it advances.
        const covered = chrono.stepsCote ? stepsCote(w, now, tick) : null;
        if (covered) {
          const ty = labelY + 4 + (has("owed") ? 18 : 0);
          g.font = "italic 13px 'Cambria Math', 'STIX Two Math', serif";
          const dtWidth = g.measureText("Δt").width;
          // One step: its Δt and the sum make one label. Several: a Δt under each, when they fit.
          // Under the steps owed (C 7), the sum alone, on its own row: a Δt under each step would run
          // into it (doc 37, n° 8).
          const each = !has("owed") && covered.count > 1 && covered.steps.every((b) => x(b.end) - x(b.start) >= dtWidth + 2);
          g.textAlign = "center";
          if (each) for (const b of covered.steps) g.fillText("Δt", (x(b.start) + x(b.end)) / 2, ty);
          let sum = ` = ${covered.simulatedMs} ms simulées`;
          const lead = covered.count > 1 ? `${covered.count} ` : "";
          g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
          const leadWidth = g.measureText(lead).width;
          // A narrow figure (a phone): the short sum, so that it stays under its period.
          if (!each && leadWidth + dtWidth + g.measureText(sum).width > x(tick.to) - x(tick.from)) sum = ` = ${covered.simulatedMs} ms`;
          const total = leadWidth + dtWidth + g.measureText(sum).width;
          // After the last step; else before the first one; else against the right edge.
          const first = x(covered.steps[0].start);
          const last = x(covered.steps[covered.steps.length - 1].end);
          let sx = each ? last + 6 : has("owed") ? Math.max(2, (x(covered.tick.at) + x(covered.tick.end)) / 2 - total / 2) : first;
          if (sx + total > width - 4) sx = (each ? first - 6 : last) - total;
          if (sx < 2) sx = width - 4 - total;
          g.textAlign = "left";
          g.fillText(lead, sx, ty);
          g.font = "italic 13px 'Cambria Math', 'STIX Two Math', serif";
          g.fillText("Δt", sx + leadWidth, ty);
          g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
          g.fillText(sum, sx + leadWidth + dtWidth, ty);
          // With the remainder (C 7), the terms of the formula for this tick, as the model computed
          // them, under the sum: r received, n steps owed, r' carried (task 12, n° 21).
          if (chrono.remainder && covered.tick.accumulatorBeforeNs !== undefined) {
            const t = covered.tick;
            const runs = [["r", true], [` = ${msText(t.accumulatorBeforeNs / 1e6)}, `, false], ["n", true], [` = ${t.owed}, `, false],
                          ["r′", true], [` = ${msText(t.accumulatorAfterNs / 1e6)}`, false]];
            const fontOf = (math) => (math ? "italic 13px 'Cambria Math', 'STIX Two Math', serif" : "11px 'IBM Plex Mono', ui-monospace, monospace");
            const widthOf = ([text, math]) => { g.font = fontOf(math); return g.measureText(text).width; };
            const all = runs.reduce((sum, run) => sum + widthOf(run), 0);
            let rx = Math.max(2, Math.min((x(t.at) + x(t.end)) / 2 - all / 2, width - 4 - all));
            for (const run of runs) {
              g.font = fontOf(run[1]);
              g.fillText(run[0], rx, ty + 16);
              rx += g.measureText(run[0]).width;
            }
            g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
          }
        }
      }
    }

    // Signals. A signal from one thread to the other is a thin arrow in the colour of the thread that
    // emits it, at the instant of the emission, to the queue of the receiving thread: a dot marks
    // its arrival, a dashed line its wait until it is handled. Drawn before the box, which veils
    // it: a signal passes behind the box, it does not go through it (doc 18, task 10, n° 8). A new
    // kind of signal has its name underlined. Two marks closer than MinArrowGap are moved apart, in
    // their real order (a deposit before the notice that follows it); the legend says so. A mark
    // moved apart keeps its vertical, and joins its exact instant by an oblique at each end: its dot
    // and its wait start at that instant (n° 17).
    // (The arrows, placed above, before the diamonds that follow the takes.)
    const labels = [];
    // The first signals of a new kind may be left without the mark of the new (chrono.freshSkip):
    // at C 19, the first request leaves among four other arrows, unreadable; the second is clear
    // (doc 44, n° 11).
    // Counted in the whole figure, by order of emission, not in the view (doc 45, n° 7).
    const signalLayer = (m) => (m.from === "engine" ? "arrowUp" : FlowLayers[m.name] || "arrowDown");
    const notYetFresh = new Set(w.messages.filter((m) => m.from !== m.to && m.kind !== "click" && isFresh(signalLayer(m)))
      .sort((p, q) => p.posted - q.posted).slice(0, chrono.freshSkip || 0));
    const arrivals = commandArrivals(arrows, x);
    for (const a of arrows) {
      if (a.op !== "signal") continue;
      const { m, up, layer, end, px } = a;
      const exact = arrivals.has(a) ? arrivals.get(a) : x(a.at);
      const fresh = isFresh(layer) && !notYetFresh.has(m);
      // A signal of the interface has the colour of the work that emits it (task 12, n° 31).
      const color = up ? c.engine : guiTone(c, workOfSpan(w, m.span));
      // The queue line of the receiving thread: under the interface lane, over the engine lane.
      const queueY = up ? lanes.gui.y + lanes.gui.h + 6 : lanes.engine.y - 16;
      fade(alpha(layer));
      const wait = x(end) - Math.max(exact, 0) > 2;
      if (px >= 0 && exact >= 0) {
        const from = up ? lanes.engine.y : lanes.gui.y + lanes.gui.h;
        Mark.signal(g, px, from, up ? queueY + Dot : queueY - Dot, color, exact);
        Mark.dot(g, exact, queueY, color);
        // Every signal is named: under the dot for a signal of the engine, to the left of the dot
        // for a command, whose wait goes to the right. The names are written after all the arrows,
        // on the side where no other arrow passes when there is one, on rows that do not overlap.
        const name = up ? SignalNames[m.name] : commandName(m);
        if (name) labels.push({ name, px: exact, arrowPx: px, queueY, up, color, alpha: g.globalAlpha, fresh });
      } else if (wait && x(end) > 24) {
        // Its arrow has left the view, its wait has not: the name stays, at the left edge, on the
        // wait (task 12, n° 25).
        const name = up ? SignalNames[m.name] : commandName(m);
        if (name) labels.push({ name, px: 0, arrowPx: 0, queueY, up, color, alpha: g.globalAlpha, fresh, clipped: x(end) });
      }
      // A wait cut at the left edge, too short even for "←", is left out: two dashes without an
      // origin (doc 46, n° 8).
      if (wait && !(exact < 0 && x(end) < ClippedMin)) Mark.wait(g, Math.max(exact, 0), x(end), queueY, color);
      // A notice ignored after shutdown(): a cross where it is handled, in ink (doc 31, n° 16).
      if (up && m.ignored && m.handled !== null && m.handled <= now && x(end) >= 0) {
        fade(alpha("finished"));
        Mark.ignored(g, x(end), queueY, c.ink);
        if (isFresh("finished")) underline(x(end) - 5, x(end) + 5, queueY + 8);
      }
      fade(1);
    }

    // The box, drawn as a bus: one rectangle per interval, from one access to the next. Full: from a
    // deposit to its take (or to the deposit that replaces it), with the number of the step that
    // produced it. Empty: from a take to the next deposit, a rectangle in a disabled tint, without a
    // number; the box exists and holds nothing (take() sets its content to None). The straight
    // edges mark the exact instants. A content replaced without having been taken is struck
    // through. A take empties the box: the snapshot goes on to the interface, whose drawing shows
    // the same number.
    if (has("box") && lanes.box) {
      const a = alpha("box");
      const lane = lanes.box;
      // The lane of the box veils the signals drawn behind it: they show through, subdued.
      g.globalAlpha = BoxVeil;
      g.filter = "none";
      g.fillStyle = laneFill("box");
      g.fillRect(1, lane.y + 1, width - 2, lane.h - 2);
      fade(a * BoxVeil);
      const mid = lane.y + lane.h / 2;
      const yTop = lane.y + 6;
      const yBottom = lane.y + lane.h - 6;
      g.font = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
      for (const s of boxIntervals(w, now, span, x)) {
        const { x0, x1 } = s;
        const empty = s.kind === "empty";
        const left = x0 < 0 ? 0 : x0;
        // The edges that lie outside the window, or the right edge of the interval still open,
        // are not drawn: the interval goes on beyond them.
        Mark.boxSegment(g, left, x1, yTop, yBottom, s.kind, c, [x0 >= 0, s.end !== null], a);
        if (empty) continue;
        const label = s.count !== undefined ? `×${s.count}` : String(s.step);
        if (g.measureText(label).width < x1 - left - 4) {
          fade(1);
          g.fillStyle = c.ink;
          g.textAlign = "center";
          g.fillText(label, (left + x1) / 2, mid);
          fade(a * BoxVeil);
        }
      }
      g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";
      fade(1);
    }

    // Accesses. A deposit and a take are accesses to the box, under its lock: a short thick line
    // from the thread that acts to the edge of the box, ending on a square, in the colour of that
    // thread (the engine deposits, the interface takes). The box is passive: the data go in with the
    // deposit and out with the take, as the numbers show (step, box, drawing). Moved apart, an
    // access joins its exact instant at both ends: the end of the copy, the edge of the interval of
    // the box, the reception that takes.
    for (const a of arrows) {
      if (a.op === "signal" || a.px < 0) continue;
      const exact = x(a.at);
      fade(alpha("box"));
      if (a.op === "put") Mark.access(g, a.px, lanes.engine.y, lanes.box.y + lanes.box.h - 6, c.engine, exact);
      else Mark.access(g, a.px, lanes.gui.y + lanes.gui.h, lanes.box.y + 6, c.gui, exact);
      fade(1);
    }

    g.font = TitleFont;
    // A name never covers the title of a lane, on the left: it goes to the right of its dot.
    const titleEnd = Math.max(...chrono.lanes.map(([, title]) => g.measureText(title).width)) + 12;
    g.font = "600 10.5px 'IBM Plex Sans', system-ui, sans-serif";
    const verticals = arrows.map((o) => o.px);
    for (const p of placeSignalNames(labels, verticals, width, titleEnd, (text) => g.measureText(text).width)) {
      // The plate at full opacity: an arrow that passes behind a name never strikes it through
      // (doc 40, n° 6).
      fade(1);
      g.fillStyle = c.panel;
      g.fillRect(p.lx - 1, p.ly - 6, p.tw + 2, 12);
      fade(p.l.alpha);
      g.fillStyle = p.l.color;
      g.textAlign = "left";
      g.fillText(p.text, p.lx, p.ly);
      // Under a command, the underline stays clear of the triangles of the ticks below (n° 14).
      if (p.l.fresh) underline(p.lx, p.lx + p.tw, p.ly + (p.l.up ? 7 : 6));
    }
    fade(1);
    g.font = "11px 'IBM Plex Mono', ui-monospace, monospace";

    // Actions: their trigger, a triangle above the lane of the interface (outlined: the user; with
    // a dot: the code of the application), and the wait until their handling.
    if (has("click")) {
      for (const m of w.messages) {
        if (m.kind !== "click" || m.posted > now || m.name === "réglages") continue;
        const lane = lanes.gui;
        const px = tx(m, m.posted);
        const handled = m.handled === null || m.handled > now ? now : m.handled;
        // Drawn while any part of it is in view: its triangle, or its wait (task 12, n° 25).
        if (px < -6 && !(has("clickWait") && handled - m.posted > 1 * ms && x(handled) > 0)) continue;
        if (has("clickWait") && handled - m.posted > 1 * ms) {
          const y = rowY(lane, waitRows.rows.get(m) || 0);
          fade(alpha("clickWait"));
          if (isFresh("clickWait")) underline(Math.max(px + 5, 0), x(handled), y - 5);
          Mark.wait(g, Math.max(px + 5, 0), x(handled), y, c.guiAct, px, lane.y - 2);
          fade(1);
        }
        fade(alpha("click"));
        if (isFresh("click")) underline(px - 6, px + 6, lane.y - 14);
        const a = alpha("click");
        lateTriggers.push(() => { fade(a); Mark.trigger(g, px, lane.y - 2, m.source === "code" ? "code" : "user", c.guiAct, c.panel); });
        fade(1);
      }
    }

    // Paint requests: update() posts one in the queue of the interface, merged with the one that
    // already waits; a dot at its arrival, in the colour of the interface that posts it, then its
    // wait until the drawing that handles it, on the line of the queue, as for a click; on its own
    // row, so that no two waits overlap (queueTracks).
    // The drain of a flow setting is drawn the same way, on its own layer (doc 22, §2; doc 42).
    if (has("paintRequest") || has("drain")) {
      const lane = lanes.gui;
      const end = (m) => (m.handled === null || m.handled > now ? now : m.handled);
      for (const m of w.messages) {
        const layer = ownLayer(m);
        if (!layer || !has(layer) || m.posted > now) continue;
        const px = tx(m, m.posted);
        const handled = end(m);
        if (x(handled) < 0) continue;
        const y = rowY(lane, waitRows.rows.get(m) || 0);
        // The wait belongs to the layer of the waits when the figure has it (step 10): faded and fresh
        // with the other waits of the queue.
        const waitLayer = has("clickWait") ? "clickWait" : layer;
        if (handled - m.posted > 1 * ms) {
          fade(alpha(waitLayer));
          if (isFresh(waitLayer)) underline(Math.max(px, 0) + 5, x(handled), y - 7);
          Mark.wait(g, Math.max(px, 0), x(handled), y, c.gui);
        }
        fade(alpha(layer));
        if (px >= 0) {
          if (isFresh(layer)) underline(px - 6, px + 6, y - 9);
          if (layer === "drain") Mark.ring(g, px, y, c.gui, c.panel);
          else Mark.dot(g, px, y, c.gui);
        }
        fade(1);
      }
    }
    // The triangles of the queue of the interface, last, over the waits of their row (doc 46, n° 2).
    for (const draw of lateTriggers) draw();
    fade(1);

    // The line of "maintenant", at the right edge, unless the view is slid into the past.
    if (!chrono.offset) {
      g.strokeStyle = c.ink;
      g.beginPath();
      g.moveTo(width - 0.5, top - 12);
      g.lineTo(width - 0.5, axisY - 12);
      g.stroke();
    }

    // The titles of the lanes last, right above their lane, on the ground of the lane: the marks that
    // pass behind a title are hidden, the title never (task 12, n° 1).
    g.font = TitleFont;
    g.textAlign = "left";
    for (const [id, lane] of Object.entries(lanes)) {
      const ty = titleY(id, lane);
      const tw = g.measureText(lane.title).width;
      // The ground under the title, and the title in the colour of its owner, darkened (or lightened,
      // in the dark theme) toward the ink until it reads at 4.5:1 at least (doc 40, n° 19).
      const legend = Boolean(owner(id) && tint.legend);
      const under = owner(id) && tint.tab ? ground(id, tint.tab) : legend ? c.panel : owner(id) && tint.zone ? ground(id, tint.zone) : c.panel;
      const colour = legibleOn(owner(id) || c.ink, under, c.ink);
      if (owner(id) && tint.tab) {
        // A tab attached to the top of the lane, open on it.
        g.fillStyle = under;
        g.fillRect(0, lane.y - 15, tw + 12, 16);
        g.strokeStyle = mixHex(owner(id), c.panel, tint.border);
        g.beginPath();
        g.moveTo(0.5, lane.y + 1);
        g.lineTo(0.5, lane.y - 14.5);
        g.lineTo(tw + 11.5, lane.y - 14.5);
        g.lineTo(tw + 11.5, lane.y + 0.5);
        g.stroke();
        g.fillStyle = colour;
        g.fillText(lane.title, 6, ty);
        if (isNewLane(id)) underline(6, 6 + tw, ty + 7);
        continue;
      }
      // On the top edge of its frame (cadre), or right above the lane, on the ground of its zone.
      g.fillStyle = under;
      g.fillRect(legend ? 5 : 0, ty - 7, tw + (legend ? 8 : 7), 13.5);
      const tx = legend ? 9 : 3;
      g.fillStyle = colour;
      g.fillText(lane.title, tx, ty);
      if (isNewLane(id)) underline(tx, tx + tw, ty + 7);
    }
  }

  function hatch(g, x, y, w, h, color) {
    g.save();
    g.beginPath();
    g.rect(x, y, w, h);
    g.clip();
    g.strokeStyle = color;
    g.globalAlpha *= 0.55;
    for (let i = -h; i < w; i += 5) {
      g.beginPath();
      g.moveTo(x + i, y + h);
      g.lineTo(x + i + h, y);
      g.stroke();
    }
    g.restore();
  }

  // The colour seen when `fg` (#rrggbb) is drawn at opacity `a` over `bg`, as #rrggbb.
  function mixHex(fg, bg, a) {
    const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
    const [f, b] = [rgb(fg), rgb(bg)];
    return `#${f.map((v, i) => Math.round(v * a + b[i] * (1 - a)).toString(16).padStart(2, "0")).join("")}`;
  }

  // A text colour `fg` that reads on `bg` at `ratio` at least: `fg` itself, or `fg` mixed toward
  // `ink` by steps of 5 %, the least mix that reaches the ratio (doc 40, n° 19).
  function legibleOn(fg, bg, ink, ratio = 4.5) {
    for (let k = 0; k <= 1.0001; k += 0.05) {
      const t = mixHex(ink, fg, Math.min(k, 1));
      if (contrast(t, bg) >= ratio) return t;
    }
    return ink;
  }

  // The contrast ratio of two colours (#rrggbb), from 1 to 21, as WCAG defines it.
  function contrast(one, two) {
    const luminance = (hex) => {
      const [r, g, b] = [1, 3, 5].map((i) => {
        const v = parseInt(hex.slice(i, i + 2), 16) / 255;
        return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const [l1, l2] = [luminance(one), luminance(two)].sort((p, q) => q - p);
    return (l1 + 0.05) / (l2 + 0.05);
  }

  function arrowHead(g, x0, y0, x1, y1, size = 6) {
    const angle = Math.atan2(y1 - y0, x1 - x0);
    g.beginPath();
    g.moveTo(x1, y1);
    g.lineTo(x1 - size * Math.cos(angle - 0.45), y1 - size * Math.sin(angle - 0.45));
    g.lineTo(x1 - size * Math.cos(angle + 0.45), y1 - size * Math.sin(angle + 0.45));
    g.closePath();
    g.fill();
  }

  // The new element keeps its usual colour in the legend, the one of the next steps, its name
  // underlined; a known element is faded as in the figure.
  // The legend of what the figure draws (drawnElements): a column lists only those elements, a
  // column without any disappears.
  // `drawn`: the inventory of the figure (inventoryOf); `present`: what the view draws now. An entry
  // of the inventory absent from the view is set back, never removed (task 10, n° 4).
  function legendHtml(chrono, drawn, present = drawn) {
    const has = (layer) => chrono.layers.includes(layer);
    const here = ([key]) => {
      if (key === "signal") return present.signals.size > 0;
      if (key === "clickWait") return present.waits.size > 0;
      return present.keys.has(key);
    };
    // The signals drawn, in the order of the steps that introduce them; their layers.
    const order = ["avis", "état de marche", "erreur", "commandes", "demande d'instantané", "accusé"];
    const signals = [...drawn.signals].sort((a, b) => order.indexOf(a[0]) - order.indexOf(b[0]));
    const signalLayers = signals.map(([, layer]) => layer);
    const shown = ([key]) => {
      if (key === "signal") return signals.length > 0;
      if (key === "clickWait") return drawn.waits.size > 0;
      return drawn.keys.has(key);
    };
    const item = ([key, name, , layer]) => {
      let glyph = key;
      let look = lookOf(chrono, layer || key);
      let text = name;
      if (key === "signal") {
        const up = signalLayers.includes("arrowUp");
        const down = signalLayers.some((s) => s !== "arrowUp");
        glyph = up && down ? "signalBoth" : up ? "arrowUp" : "arrowDown";
        // The entry is new only when every kind of signal in it is; a new name in a known entry is
        // marked alone (doc 18, task 9, n° 4).
        const known = signalLayers.find((s) => lookOf(chrono, s) !== "fresh");
        look = known === undefined ? lookOf(chrono, signalLayers[0]) : lookOf(chrono, known);
        const names = signals.map(([n, l]) => {
          const classes = [lookOf(chrono, l) === "fresh" ? "is-fresh" : "", present.signals.has(n) ? "" : "is-absent"].filter(Boolean);
          return classes.length ? `<span class="sub ${classes.join(" ")}">${n}</span>` : n;
        });
        text = `${name} ; son nom au bout : ${names.join(", ")} ; « ← » devant un nom : sa flèche est sortie de la vue, à gauche`;
      }
      if (key === "clickWait") {
        if (!has("clickWait")) look = lookOf(chrono, signalLayers[0] || "paintRequest");
        // One dashed line per colour of emitter (task 12, n° 31): the actions, the own work and the
        // reception of the interface, the engine.
        const tones = ["act", "own", "in", "engine"].filter((t) => drawn.waits.has(t));
        glyph = tones.length === 1 && tones[0] === "act" ? "clickWait" : tones.length === 1 && tones[0] === "engine" ? "waitEngine" : `waits:${tones.join("+")}`;
        if (tones.length > 1) text = `${name}, de la couleur de l'émetteur`;
      }
      const absent = !here([key]);
      const tip = absent ? ` title="Absent de la vue actuelle : apparaît à une autre échelle, dans un autre scénario ou en mode animé"` : "";
      // A legend text never breaks before « ; », « : » or « » », nor after « « » (doc 37, n° 16).
      const tied = text.replace(/ ([;:!?»])/g, " $1").replace(/« /g, "« ");
      return `<span class="item${look === "fresh" ? " is-fresh" : ""}${absent ? " is-absent" : ""}"${tip}>${glyphHtml(glyph, look)}<span class="nm">${tied}</span></span>`;
    };
    const columns = LegendColumns.map(([column, title]) => {
      const items = Legend.filter((entry) => entry[2] === column && shown(entry)).map(item);
      return items.length ? `<div class="legend-col"><div class="legend-head">${title}</div>${items.join("")}</div>` : "";
    });
    // The drawing convention of the vertical marks, said wherever there are some: only the arrows
    // and the accesses are moved apart; the triangles and the dots stay at their exact instant.
    if (drawn.keys.has("put") || drawn.keys.has("take") || signals.length) {
      columns.push(`<p class="legend-note">Deux flèches ou accès presque simultanés sont un peu écartés, pour rester lisibles, dans leur ordre réel.</p>`);
    }
    return columns.join("");
  }

  // ====== Figures without a chronogram ======

  // The diagram of the three states (task 12, n° 34): compact, drawn at its own size (its text the
  // size of the legend), arrows at right angles, each node in the colour of its state on the band
  // under the lane of the engine (framboise: En marche; the grey of the absence: Arrêté; vermilion,
  // the exception: Erreur). With `closing` (a step that closes the engine, layer 5), shutdown() is
  // on the arcs to Arrêté: from En marche and from Erreur, it leads there for good. The label of the
  // arc to Arrêté sits clear of its arrow, and, longer when it closes, of the arc up from Erreur
  // (doc 44, n° 14).
  //
  // Closing, the labels of the two arcs to Arrêté read as one when stacked (doc 46, n° 11; task 15,
  // n° 6): the diagram grows 24 px, Erreur moves right and down, and the label of Erreur → Arrêté
  // goes under its horizontal arc, clear of its vertical. The arc Arrêté → Erreur runs 8 px lower,
  // under a taller Erreur, so that this label reads with its own arc only (review 49, n° 5).
  function figureStates(closing = false) {
    if (closing) return figureStatesClosing();
    const close = closing ? ", fermer" : "";
    return `<svg viewBox="0 0 320 128" width="320" height="128" class="fig states" role="img" aria-label="Diagramme des trois états de marche du moteur">
      <defs><marker id="i-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" class="head"/></marker></defs>
      <path class="edge" d="M90 32 H228" marker-end="url(#i-arrow)"/><text class="edge-label" x="160" y="27" text-anchor="middle">démarrer</text>
      <path class="edge" d="M230 46 H92" marker-end="url(#i-arrow)"/><text class="edge-label" x="${closing ? 166 : 160}" y="63" text-anchor="middle">pause, réinitialiser${close}</text>
      <path class="edge" d="M270 52 V105 H202" marker-end="url(#i-arrow)"/><text class="edge-label" x="236" y="118" text-anchor="middle">exception</text>
      <path class="edge" d="M34 52 V112 H118" marker-end="url(#i-arrow)"/><text class="edge-label" x="78" y="124" text-anchor="middle">exception</text>
      <path class="edge" d="M120 98 H62 V54" marker-end="url(#i-arrow)"/><text class="edge-label" x="67" y="86" text-anchor="start">réinitialiser${close}</text>
      <g class="st" data-state="Stopped"><rect x="10" y="26" width="80" height="26" rx="5"/><text x="50" y="43.5" text-anchor="middle">Arrêté</text></g>
      <g class="st run" data-state="Running"><rect x="230" y="26" width="80" height="26" rx="5"/><text x="270" y="43.5" text-anchor="middle">En marche</text></g>
      <g class="st err" data-state="Error"><rect x="120" y="92" width="80" height="26" rx="5"/><text x="160" y="109.5" text-anchor="middle">Erreur</text></g>
    </svg>`;
  }

  function figureStatesClosing() {
    return `<svg viewBox="0 0 320 152" width="320" height="152" class="fig states" role="img" aria-label="Diagramme des trois états de marche du moteur">
      <defs><marker id="i-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" class="head"/></marker></defs>
      <path class="edge" d="M90 32 H228" marker-end="url(#i-arrow)"/><text class="edge-label" x="160" y="27" text-anchor="middle">démarrer</text>
      <path class="edge" d="M230 46 H92" marker-end="url(#i-arrow)"/><text class="edge-label" x="160" y="63" text-anchor="middle">pause, réinitialiser, fermer</text>
      <path class="edge" d="M290 52 V102" marker-end="url(#i-arrow)"/><text class="edge-label" x="285" y="84" text-anchor="end">exception</text>
      <path class="edge" d="M34 52 V134 H198" marker-end="url(#i-arrow)"/><text class="edge-label" x="116" y="146" text-anchor="middle">exception</text>
      <path class="edge" d="M200 110 H62 V54" marker-end="url(#i-arrow)"/><text class="edge-label" x="196" y="122" text-anchor="end">réinitialiser, fermer</text>
      <g class="st" data-state="Stopped"><rect x="10" y="26" width="80" height="26" rx="5"/><text x="50" y="43.5" text-anchor="middle">Arrêté</text></g>
      <g class="st run" data-state="Running"><rect x="230" y="26" width="80" height="26" rx="5"/><text x="270" y="43.5" text-anchor="middle">En marche</text></g>
      <g class="st err" data-state="Error"><rect x="200" y="104" width="100" height="36" rx="5"/><text x="250" y="126.5" text-anchor="middle">Erreur</text></g>
    </svg>`;
  }

  // ====== Navigation ======

  let index = 0;
  let current = null;
  let animation = null;
  let layerOne = null;   // the controller of a figure of the first layer (layer1_figures.js)

  // An excerpt in UML ({ excerpt, lead }, uml.js, Excerpts): its sentence, then the diagram at its
  // own size, never scaled down; a narrow screen scrolls it.
  function umlExcerptHtml({ excerpt, lead }) {
    if (typeof UmlDiagrams === "undefined") return "";
    return `${lead ? `<p>${markup(lead)}</p>` : ""}<figure class="uml-excerpt">${UmlDiagrams.excerptSvg(excerpt).svg}</figure>`;
  }

  // The blocks of a step, each under its mark of the margin; a block absent from the step has no row.
  function blocksHtml(step, opensLayer) {
    const paragraphs = (list) => list.map((p) => `<p>${markup(p)}</p>`).join("");
    const layer = Layers[step.layer];
    const content = {
      // The step that opens a layer (a part, in route b) names it in full, with its question; the
      // map may shorten it. In route b, the problem of the step asks the question.
      layer: !opensLayer ? "" : layer.question
        ? `<p><b>${step.layer + 1} · ${layer.title}.</b> ${markup(layer.question)}</p>`
        : `<p><b>${step.layer + 1} · ${layer.title}</b></p>`,
      problem: step.problem ? `<p>${markup(step.problem)}</p>` : "",
      // A definition: one paragraph, or a list of them (C 23, task 13, n° 9).
      def: !step.def ? "" : Array.isArray(step.def) ? paragraphs(step.def) : `<p>${markup(step.def)}</p>`,
      notation: step.notation
        ? `<dl class="notation">${step.notation.map(([symbol, meaning]) => `<dt>${mathml(symbol)}</dt><dd>${markup(meaning)}</dd>`).join("")}</dl>`
        : "",
      text: paragraphs(step.text || []),
      example: paragraphs(step.example || []),
      // A string is a sentence; an object { code } a snippet, shown as is.
      code: (step.code || []).map((part) => (typeof part === "string" ? `<p>${markup(part)}</p>` : `<pre class="code">${codeHtml(part.code)}</pre>`)).join(""),
      // The excerpt in UML of the classes of the step, in a block of its own (uml.js, Excerpts).
      uml: step.uml ? umlExcerptHtml(step.uml) : "",
      // Nothing new (« aucun… »): no yellow mark (doc 18, task 9, n° 5).
      figure: `<p class="fresh">${/^aucun/.test(step.fresh) ? "<span class=\"fresh-none\">Nouveau :</span>" : "<b>Nouveau :</b>"} ${markup(step.fresh)}</p>${paragraphs(step.notes || [])}`,
    };
    // The complements of the step (doc 18, task 10, n° 7): a button at the end of the block each one
    // completes, all of the same look.
    for (const [key, more] of Object.entries(complementsOf(route.key, step.title))) {
      const block = key === "notes" ? "figure" : key;
      if (!content[block]) continue;
      content[block] += `<p class="more-row">${more.map((c) => `<button type="button" class="more-btn" data-more="${c.id}" aria-expanded="false"><span class="more-sign" aria-hidden="true">+</span>En savoir plus<span class="more-title"> · ${c.title}</span></button>`).join("")}</p>`;
    }
    const labelOf = (key, label) => (key === "layer" && route.key === "b" ? "Partie" : label);
    return marksHtml(content, labelOf);
  }

  // The complements of a step of a route, by block: { def: [complement, …], … }.
  function complementsOf(routeKey, title) {
    const byBlock = {};
    for (const c of Complements) {
      for (const [r, t, block] of c.places) {
        if (r === routeKey && t === title) (byBlock[block] = byBlock[block] || []).push(c);
      }
    }
    return byBlock;
  }

  function marksHtml(content, labelOf = (key, label) => label) {
    return Marks.filter(([key]) => content[key])
      .map(([key, label]) => `<div class="mark mark-${key}">${labelOf(key, label)}</div><div class="block block-${key}">${content[key]}</div>`)
      .join("");
  }

  // ====== The two routes ======

  let cameFrom = null;   // { route, index }: the step left for the other angle, to come back to
  const lastIndex = { b: 0, c: 0 };   // the place reached in each route, kept when switching

  // The same notion in the other route, and the way back to the step left.
  function twinOf(routeKey, i) {
    return routeKey === "b" ? Routes.b.Steps[i].twin - 1 : Routes.b.TwinsOfC[i] - 1;
  }

  // Beside the title: the same notion in the other route, and the way back to the step left.
  function angleHtml() {
    const other = route.key === "b" ? Routes.c : Routes.b;
    const target = twinOf(route.key, index);
    const step = other.Steps[target];
    let html = `<button type="button" class="link" data-route="${other.key}" data-step="${target}" title="${target + 1}. ${step.title}">Même notion ${other.name} : étape ${target + 1} →</button>`;
    // The way back, only when the link to the same notion does not already lead back: several
    // steps of route c share one step of route b, whose link names one of them.
    if (cameFrom && cameFrom.route !== route.key && target !== cameFrom.index) {
      const back = Routes[cameFrom.route];
      html += `<button type="button" class="link back" data-route="${back.key}" data-step="${cameFrom.index}" title="${cameFrom.index + 1}. ${back.Steps[cameFrom.index].title}">← Revenir à l'étape ${cameFrom.index + 1}, ${back.name}</button>`;
    }
    return html;
  }

  function useRoute(key) {
    if (route.key === key && $("map").childElementCount) return;
    route = Routes[key];
    ({ Layers, Steps } = route);
    $("route-name").textContent = route.kicker;
    const other = key === "b" ? Routes.c : Routes.b;
    $("switch").textContent = other.switchTo;
    $("switch").hidden = false;
    buildMap();
  }

  // The map: one segment per step, all of the same width and side by side; each part of the
  // route spans its segments, its name above them (mapHtml). Hovering a segment or a name brings the
  // part forward; a click on a segment opens its step (bound once, by delegation, at the start).
  function buildMap() {
    const map = $("map");
    // The groups of layers (the groups of route c): understanding the engine, then using it.
    const groups = [];
    Routes.c.Layers.forEach((layer, l) => {
      if (l >= Layers.length) return;
      if (layer.group) groups.push({ name: layer.group, from: l, to: l });
      else if (groups.length) groups[groups.length - 1].to = l;
    });
    const parts = Layers.map((layer, l) => ({
      name: `${l + 1} · ${layer.short}`,
      title: layer.title,
      segments: Steps.map((step, i) => [step, i]).filter(([step]) => step.layer === l)
        .map(([step, i]) => ({ title: `${i + 1}. ${step.title}`, label: `Étape ${i + 1} : ${step.title}`, attrs: `data-index="${i}"` })),
    }));
    const { columns, html } = mapHtml(parts, groups);
    map.style.gridTemplateColumns = columns;
    map.innerHTML = html;
    coverNeighbours(map);
  }

  // The part hovered, brought forward in its map: the map of a route, or the method's (method.js).
  function highlightPart(part, map = $("map")) {
    for (const element of map.querySelectorAll("[data-part]")) {
      element.classList.toggle("is-hover", element.dataset.part === part);
    }
    coverNeighbours(map);
  }

  // Every map of the page, the route's and the method's, measured again (fonts loaded, resize).
  function coverAllNeighbours() {
    for (const map of document.querySelectorAll("#map, .m-map")) coverNeighbours(map);
  }

  function showHome() {
    stopAnimation();
    hideTip();
    if (layerOne) layerOne.destroy();
    layerOne = null;
    current = null;
    $("home").hidden = false;
    for (const id of ["sheet", "uml", "approach", "method", "timing"]) if ($(id)) $(id).hidden = true;
    $("route-name").textContent = "cinq outils";
    $("switch").hidden = true;
    try {
      history.replaceState(null, "", "#accueil");
    } catch (error) {
      // The hash is a convenience.
    }
  }

  // Opens a step of a route; `remember` keeps the step left, for the way back.
  // The top of the page, at a change of step. In a frame as tall as the page (an artifact), the
  // window of the frame does not scroll: scrollIntoView scrolls the page that holds it.
  function toTop() {
    window.scrollTo(0, 0);
    const page = document.querySelector(".page");
    if (page && page.getBoundingClientRect().top < 0) page.scrollIntoView({ block: "start" });
  }

  function openStep(key, i, remember = false) {
    cameFrom = remember ? { route: route.key, index } : cameFrom && cameFrom.route !== key ? cameFrom : null;
    useRoute(key);
    $("home").hidden = true;
    $("uml").hidden = true;
    $("approach").hidden = true;
    if ($("method")) $("method").hidden = true;
    if ($("timing")) $("timing").hidden = true;
    $("sheet").hidden = false;
    show(i);
    toTop();
  }

  function show(next) {
    index = Math.max(0, Math.min(Steps.length - 1, next));
    const step = Steps[index];
    stopAnimation();
    hideTip();
    hideMore();
    const opensLayer = index === 0 || Steps[index - 1].layer !== step.layer;
    lastIndex[route.key] = index;
    $("step-num").textContent = String(index + 1);
    $("angle").innerHTML = angleHtml();
    $("step-title").textContent = step.title;
    chipChrono = step.chrono || null;
    $("rows").innerHTML = blocksHtml(step, opensLayer);
    // After the figure of the last step of a layer: what the layer leaves open, the same in both
    // routes (the passages of route c).
    const closesLayer = index < Steps.length - 1 && Steps[index + 1].layer !== step.layer || index === Steps.length - 1;
    const passage = closesLayer ? Routes.c.Layers[step.layer].passage : "";
    $("rows-end").innerHTML = passage ? marksHtml({ passage: `<p>${markup(passage)}</p>` }) : "";
    const figure = $("step-figure");
    figure.innerHTML = "";
    // The corner of the figure: the marks of the new, the image, the live mode.
    markNovelty();
    figure.append(cornerBar(step));
    current = null;
    if (layerOne) layerOne.destroy();
    layerOne = step.figure ? browser.Layer1Figures.create(step.figure, figure, () => setAnim(false)) : null;
    if (step.chrono) {
      const canvas = document.createElement("canvas");
      canvas.className = "chrono";
      canvas.setAttribute("role", "img");
      canvas.setAttribute("aria-label", `Chronogramme : ${markup(step.fresh).replace(/<[^>]+>/g, "")}`);
      figure.append(canvas);
      if (step.chrono.layers.includes("queue")) {
        const queue = document.createElement("div");
        queue.className = "queue side";
        queue.id = "queue";
        figure.append(queue);
      }
      // The scenarios of the figure, the first one shown (task 10, n° 18); the inventory of the
      // legend covers them all. The costs at the defaults of the scenario (task 12, n° 11).
      const shownChrono = scenarioChrono(step.chrono, 0);
      current = { base: step, step: { ...step, chrono: shownChrono }, canvas, scenario: 0, loads: {}, loadKeys: loadKeysOf(route.key, step) };
      current.world = frozenWorld();
      current.inventory = inventoryOf(M, shownChrono, scenariosOf(step.chrono));
      current.legendKey = null;
      // Above the chronogram: the choice of the scenario, and the mention of a changed load. Under
      // it: every control, grouped by theme (task 12, n° 9), then the legend, last of all.
      if (step.chrono.scenarios) canvas.before(scenarioBar(step.chrono));
      canvas.before(loadNote());
      figure.append(controlPanel(step));
      const legend = document.createElement("div");
      legend.className = "legend";
      figure.append(legend);
      render();
      // A step about a rate leads to the laboratory, on the situation that shows it (T-353).
      if (step.lab) {
        const lab = document.createElement("p");
        lab.className = "lab-row";
        lab.innerHTML = `<a class="link" href="#cadences-situation-${step.lab}" data-lab="${step.lab}">Manipuler ces cadences dans le laboratoire →</a>`;
        // Right under the chronogram, before its controls: the link reads as a part of the figure,
        // away from the links « Précédent » and « Suivant » (doc 59, n° 23).
        canvas.after(lab);
      }
    }
    paintGlyphs(document);
    tipButtons(figure);
    labelCells($("rows"));
    scrollHints($("rows"));
    scrollHints(figure);
    animButton.hidden = !step.chrono && !layerOne;
    figure.hidden = !step.chrono && !layerOne;
    // A figure of layer 1 wider than the page opens on its new element (doc 40, n° 2).
    if (layerOne) layerOne.focus();
    // The two arrows at the end of the map: the title of the step they lead to, in a tooltip and
    // for a screen reader.
    for (const [id, i, word] of [["prev", index - 1, "Étape précédente"], ["next", index + 1, "Étape suivante"]]) {
      const target = Steps[i];
      $(id).disabled = !target;
      $(id).title = target ? `${word} : ${i + 1}. ${target.title} (touche ${id === "prev" ? "←" : "→"})` : word;
      $(id).setAttribute("aria-label", $(id).title);
    }
    for (const [i, dot] of [...document.querySelectorAll(".dot")].entries()) {
      dot.setAttribute("aria-current", i === index ? "step" : "false");
      dot.classList.toggle("seen", i < index);
    }
    // The map of the route only (the method's has its own current page); its overlap measured again,
    // since the name ahead has changed (T-366: a name made current while still covered was hidden).
    for (const name of $("map").querySelectorAll(".part-name")) name.classList.toggle("is-current", name.dataset.part === String(step.layer));
    coverNeighbours($("map"));
    // On a phone, the map names the current part on a line of its own (doc 18, task 8, n° 5).
    // With the group of the part, when the route has groups: "Comprendre · partie 1/5 · Le système" (doc 40, n° 29).
    const group = Layers.slice(0, step.layer + 1).reverse().find((layer) => layer.group);
    $("map-part").textContent = `${group ? `${group.group} · partie` : "Partie"} ${step.layer + 1}/${Layers.length} · ${Layers[step.layer].short}`;
    // At the end of the step, after the figure, discreet links to the previous step, on the left,
    // and to the next one, on the right (task 8, n° 4; task 10, n° 2).
    const previous = Steps[index - 1];
    const following = Steps[index + 1];
    // At the ends of the route, a greyed text says that nothing comes before or after (task 12, n° 7).
    $("next-step").hidden = false;
    $("next-step").innerHTML = (previous ? `<button type="button" class="link prev" data-go="-1">← Précédent : ${index}. ${previous.title}</button>`
      : `<span class="link prev is-off" aria-disabled="true">← Début du parcours</span>`)
      + (following ? `<button type="button" class="link next" data-go="1">Suivant : ${index + 2}. ${following.title} →</button>`
        : `<span class="link next is-off" aria-disabled="true">Fin du parcours →</span>`);
    try {
      history.replaceState(null, "", `#${route.key}-etape-${index + 1}`);
    } catch (error) {
      // The hash is a convenience.
    }
    if (step.chrono && step.chrono.animate && !reducedMotion()) startAnimation();
  }

  function render() {
    if (!current) return;
    drawChrono(current.canvas, current.world, view(current.step.chrono), viewEnd(current.step.chrono), animation !== null);
    refreshLegend();
    // The diagram marks the state of the engine thread, the one of the band under its lane.
    const states = document.querySelector(".states-box");
    if (states) {
      // Once the engine thread has finished (shutdown()), the state that the interface knows.
      const now = current.world.now;
      const ended = current.world.marks.some((m) => m.th === "engine" && m.kind === "finished" && m.at <= now);
      const log = current.world.runStateLog.filter((e) => e.who === (ended ? "facade" : "worker") && e.at <= now);
      const state = log.length ? log[log.length - 1].runState : current.world.worker.runState;
      for (const node of states.querySelectorAll(".st")) node.classList.toggle("is-current", node.dataset.state === state);
    }
    enableActions();
    const queue = $("queue");
    if (queue) {
      // The events drawn in the figure, in the order of the queue; a fixed number of rows.
      const chrono = current.step.chrono;
      const names = { click: "clic", ...(chrono.layers.includes("paintRequest") ? { paintRequest: "demande de dessin" } : {}),
                      ...(chrono.layers.includes("drain") ? { drain: "livraison" } : {}) };
      const waiting = current.world.gui.batch.concat(current.world.gui.queue)
        .filter((e) => e.message && e.message.name !== "réglages" && e.message.kind in names);
      const rows = chrono.layers.includes("paintRequest") ? 4 : 3;
      queue.innerHTML = `<span class="queue-title">En attente dans la file</span>` +
        (waiting.length ? waiting.slice(0, rows).map((e) => `<span class="item">${e.message.source === "code" ? actionName(e.message.name) : names[e.message.kind]}</span>`).join("") : `<span class="item empty">aucun événement</span>`) +
        Array(Math.max(0, rows - Math.max(waiting.length, 1))).fill(`<span class="item" style="visibility:hidden">clic</span>`).join("") +
        `<span class="more${waiting.length > rows ? "" : " none"}">et ${Math.max(waiting.length - rows, 0)} de plus</span>`;
    }
  }

  // The legend of the figure: its inventory, the entries absent from the view set back. Redrawn only
  // when what the view shows changes. A live figure adds to the inventory what the reader's own
  // events bring, which the simulated cycle did not.
  function refreshLegend() {
    const legend = document.querySelector(".legend");
    if (!current || !current.inventory || !legend) return;
    const chrono = current.step.chrono;
    const present = drawnElements(current.world, view(chrono), viewEnd(chrono));
    mergeDrawn(current.inventory, present);
    const sig = (d) => [[...d.keys].sort(), [...d.waits].sort(), [...d.signals.keys()].sort()].join("|");
    const key = `${sig(current.inventory)}#${sig(present)}#${noveltyShown}`;
    if (key === current.legendKey) return;
    current.legendKey = key;
    current.drawn = present;
    legend.innerHTML = legendHtml(chrono, current.inventory, present);
    paintGlyphs(legend);
  }

  function reducedMotion() {
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  // The choice of the scenario, above the chronogram: one button per scenario, the one shown
  // pressed, and the note of that scenario. A choice stops the live mode and opens the frozen figure
  // of that scenario.
  // The scenarios are tabs (task 12, n° 9): above what they choose, a segmented control.
  function scenarioBar(chrono) {
    const bar = document.createElement("div");
    bar.className = "fig-scenarios";
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", "Scénario de la figure");
    const note = document.createElement("p");
    note.className = "scenario-note";
    const buttons = chrono.scenarios.map((sc, k) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn small";
      b.dataset.scenario = String(k);
      b.textContent = `${k + 1}. ${sc.label}`;
      b.title = `Scénario ${k + 1}, ${sc.label} : sa figure figée et sa note`;
      b.addEventListener("click", () => openScenario(k));
      return b;
    });
    const label = document.createElement("span");
    label.className = "fig-label";
    label.textContent = "Scénario :";
    const tabs = document.createElement("span");
    tabs.className = "seg";
    tabs.append(...buttons);
    bar.append(label, tabs, note);
    const mark = (running = false) => {
      for (const b of buttons) b.setAttribute("aria-pressed", String(!running && Number(b.dataset.scenario) === current.scenario));
      note.innerHTML = running
        ? `Mode animé : les durées du scénario ${current.scenario + 1}, sans ses événements. <i>Retour au scénario</i> rouvre sa figure figée, celle que décrit la note.`
        : markup(chrono.scenarios[current.scenario].note);
      paintGlyphs(note);
    };
    bar.refresh = mark;
    setTimeout(mark);
    return bar;
  }

  function openScenario(k) {
    if (!current || !current.base.chrono.scenarios) return;
    stopAnimation();
    current.scenario = k;
    current.step = { ...current.base, chrono: scenarioChrono(current.base.chrono, k) };
    // A scenario opens on its own costs: the load returns to its defaults.
    current.loads = {};
    current.world = frozenWorld();
    current.legendKey = null;
    const bar = document.querySelector(".fig-scenarios");
    if (bar) bar.refresh();
    loadRefresh();
    render();
  }

  // The frozen world of the figure shown: its scenario, with the costs the reader chose.
  function frozenWorld() {
    const chrono = loadedChrono(current.step.chrono, current.loads);
    const w = buildWorld(M, chrono);
    advance(w, w.startedAt + chrono.freeze * ms);
    return w;
  }

  // ====== The corner of a figure: the marks of the new, a copy, the live mode ======

  // Whether the yellow marks of the new are drawn in the figures and their legends (task 7, n° 1);
  // the texts keep theirs. Kept for the reader when the browser allows it (never required).
  const NoveltyKey = "introduction-moteur.nouveaute";
  let noveltyShown = true;
  try {
    noveltyShown = localStorage.getItem(NoveltyKey) !== "0";
  } catch (error) {
    // The storage is a convenience.
  }
  // The button of the live mode (#anim), moved into the corner of each figure.
  let animButton = null;
  const Icons = {
    play: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.8 10.2 6 3 10.2z" fill="currentColor"/></svg>`,
    pause: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.6 2h2.4v8H2.6zM7 2h2.4v8H7z" fill="currentColor"/></svg>`,
    back: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4.2 2.2 1.4 5l2.8 2.8M1.8 5h5.4a3 3 0 0 1 0 6H5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    copy: `<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="3.6" y="3.6" width="6.8" height="6.8" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M8 2.4V2.2A1 1 0 0 0 7 1.2H2.4a1.2 1.2 0 0 0-1.2 1.2V7a1 1 0 0 0 1 1h.2" fill="none" stroke="currentColor" stroke-width="1.3"/></svg>`,
    // The classic icons of the controls (task 12, n° 9): an image, a step forward, a reset, the
    // two magnifiers of the zoom, a gauge for the slow motion, a diagram, the sliders of settings.
    image: `<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="1.2" y="2" width="9.6" height="8" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.2"/><path d="M2.4 8.8 5 6l1.8 1.8 1.2-1.2 1.6 2.2z" fill="currentColor"/><circle cx="8.2" cy="4.4" r="0.9" fill="currentColor"/></svg>`,
    stepForward: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.4 2 7.6 6 2.4 10z" fill="currentColor"/><rect x="8.4" y="2" width="1.6" height="8" fill="currentColor"/></svg>`,
    reset: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M2.3 6.6A3.8 3.8 0 1 0 3.4 3.3" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><path d="M2 1.4v2.8h2.8" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
    zoomOut: `<svg viewBox="0 0 12 12" aria-hidden="true"><circle cx="5" cy="5" r="3.5" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M7.6 7.6 10.8 10.8M3.2 5h3.6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>`,
    zoomIn: `<svg viewBox="0 0 12 12" aria-hidden="true"><circle cx="5" cy="5" r="3.5" fill="none" stroke="currentColor" stroke-width="1.3"/><path d="M7.6 7.6 10.8 10.8M3.2 5h3.6M5 3.2v3.6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/></svg>`,
    gauge: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M1.5 9A4.5 4.5 0 1 1 10.5 9" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/><path d="M6 8.6 4 5.2" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/><circle cx="6" cy="8.6" r="1" fill="currentColor"/></svg>`,
    diagram: `<svg viewBox="0 0 12 12" aria-hidden="true"><rect x="0.8" y="1.4" width="4" height="3" rx="0.8" fill="none" stroke="currentColor" stroke-width="1.1"/><rect x="7.2" y="1.4" width="4" height="3" rx="0.8" fill="none" stroke="currentColor" stroke-width="1.1"/><rect x="4" y="7.6" width="4" height="3" rx="0.8" fill="none" stroke="currentColor" stroke-width="1.1"/><path d="M4.8 2.9h2.4M2.8 4.4 4.6 7.6M9.2 4.4 7.4 7.6" stroke="currentColor" stroke-width="1"/></svg>`,
    settings: `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M1.2 3h9.6M1.2 6h9.6M1.2 9h9.6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/><circle cx="4" cy="3" r="1.4" fill="var(--panel)" stroke="currentColor" stroke-width="1.2"/><circle cx="8" cy="6" r="1.4" fill="var(--panel)" stroke="currentColor" stroke-width="1.2"/><circle cx="5" cy="9" r="1.4" fill="var(--panel)" stroke="currentColor" stroke-width="1.2"/></svg>`,
  };
  // A button with an icon only: its name in a tooltip and for a screen reader; `word`, a short text
  // beside the icon (a value, as "1 ms").
  function iconButton(icon, tip, action, word = "") {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "icon-btn";
    b.innerHTML = `${icon}${word ? `<span class="ctl-word">${word}</span>` : ""}`;
    setTip(b, tip);
    if (action) b.addEventListener("click", action);
    return b;
  }
  // The tooltip of a control; an icon alone also gives it its name (aria-label). A button with a
  // text keeps that text as its name, the tooltip as its description.
  function setTip(element, tip) {
    element.title = tip;
    if (element.classList.contains("icon-btn") || element.classList.contains("corner-icon")) element.setAttribute("aria-label", tip);
  }
  // Every button of a figure without a tooltip receives one: the buttons of the figures of layer 1
  // (layer1_figures.js), by their text.
  const FigureTips = {
    "Appliquer f": "Faire un pas : appliquer f à l'état courant",
    "Recommencer": "Revenir à l'état initial",
  };
  function tipButtons(root) {
    for (const b of root.querySelectorAll("button:not([title])")) {
      const text = b.textContent.trim();
      const tip = FigureTips[text] || ActionTips[text];
      if (tip) b.title = tip;
    }
  }
  // The button says what it does: Animer on a frozen figure; on a live one, where it leads back,
  // the frozen scenario that the text describes (doc 18, task 10, n° 1: the intent, rather than an
  // action on the animation, which Suspendre l'animation pauses). Its label changes, so it is not a
  // toggle for a screen reader (no aria-pressed); the class gives the live look. A figure of
  // layer 1 has no scenario: it pauses.
  function setAnim(live) {
    const back = live && !layerOne;
    animButton.innerHTML = `${back ? Icons.back : live ? Icons.pause : Icons.play}<span>${back ? "Retour au scénario" : live ? "Pause" : "Animer"}</span>`;
    animButton.title = back ? "Revenir à la figure figée du scénario, celle que décrit le texte"
      : live ? "Suspendre l'animation de la figure" : "Animer la figure : le temps avance, et les événements se rejouent";
    animButton.removeAttribute("aria-pressed");
    animButton.classList.toggle("is-live", live);
  }

  // The marks of the new shown or not: the yellow of the whole page, its texts as its figures and
  // their legends (doc 18, task 8, n° 2).
  // The button at the top of the step (task 10, n° 9) says the same as the box of the corner: an
  // underlined letter, no text; its name in a tooltip and for a screen reader.
  const NoveltyIcon = `<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3.2 9.6 6.4 2.4h1.2l3.2 7.2M4.5 6.9h5" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/><rect class="bar" x="1.5" y="11" width="11" height="2.2" rx="0.6"/></svg>`;
  // Every button of the kind (.novelty-btn: the routes, and the head of the method, in both of its
  // versions) shows the one state, noveltyShown.
  const markNovelty = () => {
    document.documentElement.classList.toggle("no-novelty", !noveltyShown);
    const title = noveltyShown ? "Masquer le jaune de la nouveauté, dans toute la page" : "Afficher le jaune de la nouveauté, dans toute la page";
    for (const button of document.querySelectorAll(".novelty-btn")) {
      if (!button.firstChild) button.innerHTML = NoveltyIcon;
      button.setAttribute("aria-pressed", String(noveltyShown));
      button.title = title;
      button.setAttribute("aria-label", title);
    }
    const corner = document.querySelector(".corner-novelty");
    if (corner) {
      corner.setAttribute("aria-pressed", String(noveltyShown));
      setTip(corner, title);
    }
  };
  // The button of the method (approach.js, method.js): the same state as the rest of the page.
  const toggleNovelty = () => setNovelty(!noveltyShown);
  function setNovelty(shown) {
    noveltyShown = shown;
    try {
      localStorage.setItem(NoveltyKey, noveltyShown ? "1" : "0");
    } catch (error) {
      // The storage is a convenience.
    }
    markNovelty();
    render();
  }

  function cornerBar(step) {
    const bar = document.createElement("div");
    bar.className = "fig-corner";
    // The marks of the new: the same icon as at the top of the step, a toggle (task 12, n° 9).
    const toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "corner-btn corner-icon corner-novelty";
    toggle.innerHTML = NoveltyIcon;
    toggle.addEventListener("click", () => setNovelty(!noveltyShown));
    bar.append(toggle, imageMenu(Boolean(step.chrono)), animButton);
    setAnim(animation !== null);
    // The state of the toggle, once it is in the page.
    setTimeout(markNovelty);
    return bar;
  }

  // The menu of the image (doc 18, task 8, n° 3): copy or save the figure as shown, with or without
  // its legend. A button that opens a list; Échap, a click outside or a choice closes it.
  function imageMenu(hasLegend) {
    const box = document.createElement("div");
    box.className = "corner-menu";
    const opener = document.createElement("button");
    opener.type = "button";
    opener.className = "corner-btn corner-icon";
    setTip(opener, "Image : copier ou enregistrer la figure telle qu'elle est affichée, avec ou sans sa légende");
    opener.setAttribute("aria-haspopup", "menu");
    opener.setAttribute("aria-expanded", "false");
    // An icon; the outcome of a copy shows beside it for a moment (say).
    opener.innerHTML = `${Icons.image}<span class="say" aria-live="polite"></span><span class="caret" aria-hidden="true">▾</span>`;
    const list = document.createElement("div");
    list.className = "corner-list";
    list.setAttribute("role", "menu");
    list.hidden = true;
    const say = (text) => {
      const label = opener.querySelector(".say");
      label.textContent = text;
      setTimeout(() => {
        label.textContent = "";
      }, 1800);
    };
    const choices = [["copy", false, "Copier l'image"], ["copy", true, "Copier l'image et sa légende"],
                     ["save", false, "Enregistrer l'image (PNG)"], ["save", true, "Enregistrer l'image et sa légende (PNG)"]]
      .filter(([, legend]) => hasLegend || !legend);
    const close = (focus) => {
      list.hidden = true;
      opener.setAttribute("aria-expanded", "false");
      document.removeEventListener("pointerdown", outside, true);
      window.removeEventListener("scroll", away, true);
      window.removeEventListener("resize", away);
      if (focus) opener.focus();
    };
    const away = () => close(false);
    const outside = (event) => {
      if (!box.contains(event.target)) close(false);
    };
    for (const [how, legend, text] of choices) {
      const item = document.createElement("button");
      item.type = "button";
      item.setAttribute("role", "menuitem");
      item.textContent = text;
      item.title = `${how === "copy" ? "Dans le presse-papiers ; sinon, un fichier PNG" : "Un fichier PNG"}${legend ? ", la légende sous la figure" : ""}`;
      item.addEventListener("click", () => {
        close(true);
        exportFigure(how, legend, say);
      });
      list.append(item);
    }
    opener.addEventListener("click", () => {
      if (!list.hidden) return close(false);
      // Fixed to the window, under its button: the frame of a chronogram scrolls sideways and would
      // clip a list placed in it.
      const at = opener.getBoundingClientRect();
      list.style.top = `${at.bottom + 4}px`;
      list.style.right = `${Math.max(8, document.documentElement.clientWidth - at.right)}px`;
      list.hidden = false;
      opener.setAttribute("aria-expanded", "true");
      document.addEventListener("pointerdown", outside, true);
      window.addEventListener("scroll", away, true);
      window.addEventListener("resize", away);
      list.querySelector("button").focus();
    });
    list.addEventListener("keydown", (event) => {
      const items = [...list.querySelectorAll("button")];
      const at = items.indexOf(document.activeElement);
      if (event.key === "Escape") close(true);
      else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        items[(at + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
      } else return;
      event.preventDefault();
      event.stopPropagation();
    });
    box.append(opener, list);
    return box;
  }

  // The image of the figure as shown, on the colour of its frame, at the resolution of the screen:
  // the chronogram (its canvas), or the drawing of a figure of the first layer (its svg, whose
  // styles are written into it); with `withLegend`, its legend under it, as laid out on the screen.
  // A promise of a PNG blob.
  async function figureImage(withLegend) {
    const figure = $("step-figure");
    const ratio = window.devicePixelRatio || 1;
    let source = figure.querySelector("canvas.chrono");
    if (!source) {
      const svg = figure.querySelector("svg.fig");
      if (!svg) throw new Error("no figure");
      source = await svgImage(svg, ratio);
    }
    const legend = withLegend ? figure.querySelector(".legend") : null;
    const below = legend && legend.childElementCount ? legendImage(legend, ratio) : null;
    // A changed load is said under the image, as above the figure on the screen (task 13, n° 5).
    const load = loadLine();
    const lineHeight = load ? Math.round(22 * ratio) : 0;
    const pad = Math.round(12 * ratio);
    const gap = below ? Math.round(16 * ratio) : 0;
    const out = document.createElement("canvas");
    out.width = Math.max(source.width, below ? below.width : 0) + 2 * pad;
    out.height = source.height + (below ? gap + below.height : 0) + lineHeight + 2 * pad;
    const g = out.getContext("2d");
    g.fillStyle = getComputedStyle(figure).backgroundColor;
    g.fillRect(0, 0, out.width, out.height);
    g.drawImage(source, pad, pad);
    if (below) g.drawImage(below, pad, pad + source.height + gap);
    if (load) {
      g.font = `italic ${13 * ratio}px 'IBM Plex Sans', system-ui, sans-serif`;
      g.fillStyle = css("--ink");
      g.textBaseline = "bottom";
      g.fillText(load, pad, out.height - pad);
    }
    return new Promise((resolve, reject) => out.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("no image"))), "image/png"));
  }

  // The legend drawn on a canvas, as laid out on the screen: each pictogram (a canvas of its own)
  // and each word at its place, in its computed font and colour; the yellow of the new if shown.
  function legendImage(legend, ratio) {
    const box = legend.getBoundingClientRect();
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(box.width * ratio);
    canvas.height = Math.round(box.height * ratio);
    const g = canvas.getContext("2d");
    g.scale(ratio, ratio);
    const at = (r) => [r.left - box.left, r.top - box.top, r.width, r.height];
    if (noveltyShown) {
      g.fillStyle = css("--novelty");
      for (const mark of legend.querySelectorAll(".is-fresh")) {
        const [x, y, w, h] = at(mark.getBoundingClientRect());
        g.globalAlpha = 0.22;
        g.fillRect(x, y, w, h);
        g.globalAlpha = 1;
        g.fillRect(x, y + h - 3, w, 3);
      }
    }
    for (const glyph of legend.querySelectorAll("canvas.glyph")) {
      const [x, y, w, h] = at(glyph.getBoundingClientRect());
      g.drawImage(glyph, x, y, w, h);
    }
    const walker = document.createTreeWalker(legend, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    g.textBaseline = "middle";
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const style = getComputedStyle(node.parentElement);
      g.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      if ("letterSpacing" in g) g.letterSpacing = style.letterSpacing === "normal" ? "0px" : style.letterSpacing;
      g.fillStyle = style.color;
      const upper = style.textTransform === "uppercase";
      // Word by word: a word keeps its place on its line, wherever the text wraps.
      for (const word of node.textContent.matchAll(/\S+/g)) {
        range.setStart(node, word.index);
        range.setEnd(node, word.index + word[0].length);
        const r = range.getBoundingClientRect();
        if (!r.width) continue;
        const [x, y, , h] = at(r);
        g.fillText(upper ? word[0].toUpperCase() : word[0], x, y + h / 2);
      }
    }
    return canvas;
  }

  // An svg drawn on a canvas: a copy whose elements carry their computed styles, since the
  // stylesheet of the page does not follow the image.
  function svgImage(svg, ratio) {
    const box = svg.getBoundingClientRect();
    const copy = svg.cloneNode(true);
    const props = ["fill", "stroke", "stroke-width", "stroke-dasharray", "opacity", "fill-opacity", "stroke-opacity",
                   "font-family", "font-size", "font-style", "font-weight", "visibility", "display"];
    const originals = [svg, ...svg.querySelectorAll("*")];
    const copies = [copy, ...copy.querySelectorAll("*")];
    originals.forEach((element, i) => {
      const style = getComputedStyle(element);
      copies[i].setAttribute("style", props.map((p) => `${p}:${style.getPropertyValue(p)}`).join(";"));
    });
    copy.setAttribute("width", String(box.width));
    copy.setAttribute("height", String(box.height));
    copy.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)], { type: "image/svg+xml" }));
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = Math.round(box.width * ratio);
        canvas.height = Math.round(box.height * ratio);
        canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
        URL.revokeObjectURL(url);
        resolve(canvas);
      };
      image.onerror = () => reject(new Error("svg"));
      image.src = url;
    });
  }

  // Copies the image of the figure into the clipboard, or saves it as a PNG file; a copy that the
  // page may not make (a frame without the permission) falls back to the file. `say` tells the
  // outcome on the button.
  function exportFigure(how, withLegend, say) {
    const image = figureImage(withLegend);
    const save = (done) => image.then((blob) => {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `${route.key}-etape-${index + 1}${withLegend ? "-legende" : ""}.png`;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 4000);
      say(done);
    }, () => say("Image impossible"));
    if (how === "save") {
      save("Enregistrée");
      return;
    }
    try {
      // The promise itself goes into the item: the copy stays within the click (Safari).
      navigator.clipboard.write([new ClipboardItem({ "image/png": image })]).then(() => say("Copiée"), () => save("Enregistrée"));
    } catch (error) {
      save("Enregistrée");
    }
  }

  // ====== The time scale of the chronograms ======

  // The position of the time scale, the same for every figure, kept for the reader when the
  // browser allows it (never required).
  const ScaleKey = "introduction-moteur.echelle";
  let scalePosition = ZoomDefault;
  try {
    const kept = Number(localStorage.getItem(ScaleKey));
    if (localStorage.getItem(ScaleKey) !== null && kept >= 0 && kept <= 100) scalePosition = kept;
  } catch (error) {
    // The storage is a convenience.
  }
  // The position of the view (doc 31, n° 10): when the scale shows less than the window of the
  // figure, the view slides in it, from its start (0) to "maintenant" (1, the default). A frozen
  // figure only; each step opens on "maintenant", or on its start (chrono.openAtStart).
  // Null: the view opens on the key passage of the step (chrono.phoneEnd; keyPosition).
  let viewPosition = 1;
  // The chrono of a figure as the reader sees it, at the chosen time scale and position: `offset`,
  // in ms, between "maintenant" and the right edge of the view.
  const view = (chrono) => {
    // A narrow figure (a phone) shows fewer milliseconds at the same scale position, so that its
    // marks keep the spacing of a desktop figure: at most 2.5 times fewer (doc 37, n° 2).
    const width = current && current.canvas ? current.canvas.clientWidth : 0;
    const narrow = width > 0 ? Math.min(2.5, Math.max(1, 936 / width)) : 1;
    const scaled = scaledChrono(chrono, zoomOf(scalePosition) * narrow);
    const position = viewPosition === null ? keyPosition(chrono, scaled) : viewPosition;
    const offset = animation === null ? (1 - position) * Math.max(0, chrono.window - scaled.window) : 0;
    const seen = noveltyShown ? scaled : { ...scaled, hideNovelty: true };
    return offset > 0 ? { ...seen, offset } : seen;
  };
  // The instant at the right edge of the view: "maintenant", or earlier.
  const viewEnd = (chrono) => current.world.now - (view(chrono).offset || 0) * ms;

  // ====== The controls of a chronogram (task 12, n° 9) ======

  // Under the chronogram, before the legend, every control, grouped by theme as the legend is: the
  // animation (its pause, a step of 1 ms, the slow motion), the view (scale and position), the load
  // of the works, the trials; on a line of their own, the events of the reader and the state of the
  // engine, side by side, since the commands change that state. The same groups in three layouts
  // in one layout (ControlVariants).
  const controlVariant = ControlDefault;

  // A group of controls: its head names the theme. A group with nothing to offer is hidden (the
  // animation and the events, on a frozen figure).
  function controlGroup(key, head) {
    const box = document.createElement("div");
    box.className = `ctl-group ctl-${key}`;
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", head);
    const title = document.createElement("div");
    title.className = "ctl-head";
    title.setAttribute("aria-hidden", "true");
    title.textContent = head;
    box.append(title);
    return box;
  }
  const controlRow = (...children) => {
    const row = document.createElement("div");
    row.className = "ctl-row";
    row.append(...children);
    return row;
  };
  // Empties a group, its head kept.
  const clearGroup = (group) => {
    while (group.children.length > 1) group.lastChild.remove();
  };

  function controlPanel(step) {
    const panel = document.createElement("div");
    panel.className = `fig-panel v-${controlVariant}`;
    panel.setAttribute("role", "group");
    panel.setAttribute("aria-label", "Contrôles de la figure");
    const main = document.createElement("div");
    main.className = "ctl-line ctl-main";
    const anim = controlGroup("anim", "Animation");
    anim.hidden = true;
    loadRefresh = () => {};
    main.append(anim, viewGroup());
    if (current.loadKeys.length) main.append(loadGroup());
    const engine = document.createElement("div");
    engine.className = "ctl-line ctl-engine";
    const events = controlGroup("events", "Événements");
    events.hidden = true;
    engine.append(events);
    if (step.states) engine.append(stateGroup(step));
    panel.append(main, engine);
    return panel;
  }

  // The view: the time scale, its reset, and the position of the view, active when the scale shows
  // less than the window of the figure. A control off says why, in its tooltip.
  function viewGroup() {
    const box = controlGroup("view", "Vue");
    // The classes of the former bar of the scale: the page of the captures reads them.
    box.classList.add("fig-controls", "scale");
    const zoom = document.createElement("label");
    zoom.className = "ctl-range";
    zoom.title = "Échelle du temps : de toute la figure, et plus, au détail";
    zoom.innerHTML = `<span class="ctl-icon">${Icons.zoomOut}</span><input type="range" min="0" max="100" value="${scalePosition}" aria-label="Échelle du temps">`
      + `<span class="ctl-icon">${Icons.zoomIn}</span><span class="ctl-value"></span>`;
    const input = zoom.querySelector("input");
    const value = zoom.querySelector(".ctl-value");
    const reset = iconButton(Icons.reset, "Échelle d'origine : la fenêtre de la figure", () => {
      input.value = String(ZoomDefault);
      input.dispatchEvent(new Event("input"));
    });
    const place = document.createElement("label");
    place.className = "ctl-range ctl-place";
    place.innerHTML = `<span class="ctl-end">début</span><input type="range" min="0" max="100" value="100" aria-label="Position de la vue"><span class="ctl-end">maintenant</span>`;
    const slider = place.querySelector("input");
    // Each step opens on "maintenant"; a step about the origin, on its start (doc 44, n° 10).
    // A step with a key passage (chrono.phoneEnd) opens on it when the view is shorter (task 13, n° 6).
    const opening = current && current.step.chrono;
    viewPosition = opening && opening.openAtStart ? 0 : opening && opening.phoneEnd ? null : 1;
    slider.value = String(viewPosition === null ? 100 : viewPosition * 100);
    const show = () => {
      reset.disabled = scalePosition === ZoomDefault;
      setTip(reset, reset.disabled ? "Échelle d'origine : l'échelle est déjà celle de la figure" : "Échelle d'origine : la fenêtre de la figure");
      const visible = current ? view(current.step.chrono).window : null;
      const text = visible === null ? "" : visible >= 10 ? String(Math.round(visible)) : visible.toFixed(1).replace(".", ",");
      value.innerHTML = `${text} ms<span class="ctl-word"> visibles</span>`;
      const movable = Boolean(current) && animation === null && visible !== null && visible < current.step.chrono.window - 0.01;
      if (viewPosition === null && current) slider.value = String(Math.round(keyPosition(current.step.chrono, view(current.step.chrono)) * 100));
      slider.disabled = !movable;
      place.classList.toggle("is-off", !movable);
      place.title = movable ? "Position de la vue : vers le début de la figure, ou jusqu'à maintenant"
        : animation !== null ? "Position de la vue : disponible sur la figure figée"
          : "Position de la vue : disponible quand l'échelle montre moins que la figure entière";
    };
    // A frozen figure lists what its view shows; a live one keeps growing its list.
    const redraw = () => {
      show();
      if (!current) return;
      render();
    };
    input.addEventListener("input", () => {
      scalePosition = Number(input.value);
      try {
        localStorage.setItem(ScaleKey, String(scalePosition));
      } catch (error) {
        // The storage is a convenience.
      }
      redraw();
    });
    slider.addEventListener("input", () => {
      viewPosition = Number(slider.value) / 100;
      redraw();
    });
    scaleRefresh = show;
    // The value once the figure is known.
    requestAnimationFrame(show);
    reset.classList.add("ctl-reset", "ctl-tail");
    box.append(controlRow(zoom, place), reset);
    return box;
  }
  // Refreshes the state of the scale controls (the live mode disables the position).
  let scaleRefresh = () => {};

  // The state of the engine (the steps with states): a line of three states, the current one framed
  // as in the diagram; the diagram of the transitions on demand, shown by default where it is new
  // (its step, or the closing of layer 5, which adds its arcs). render() frames the current state,
  // in the line as in the diagram (.st).
  const StateNames = [["Stopped", "Arrêté"], ["Running", "En marche"], ["Error", "Erreur"]];
  function stateGroup(step) {
    const box = controlGroup("state", "État de marche");
    const closing = step.chrono.layers.includes("finished");
    const states = document.createElement("div");
    states.className = "states-box";
    const line = document.createElement("div");
    line.className = "state-pills";
    line.innerHTML = StateNames.map(([state, name]) => `<span class="st pill${state === "Error" ? " err" : state === "Running" ? " run" : ""}" data-state="${state}">${name}</span>`).join("");
    const diagram = document.createElement("div");
    diagram.className = "states-diagram";
    diagram.innerHTML = figureStates(closing);
    const toggle = iconButton(Icons.diagram, "Diagramme des états de marche : ses transitions, à afficher ou masquer", () => showDiagram(diagram.hidden));
    const showDiagram = (shown) => {
      diagram.hidden = !shown;
      line.hidden = shown;
      toggle.setAttribute("aria-pressed", String(shown));
    };
    showDiagram(lookOf(step.chrono, "states") === "fresh" || (closing && lookOf(step.chrono, "finished") === "fresh"));
    // The toggle of the diagram at the right end of the bar, as a reset (task 13, n° 2).
    toggle.classList.add("ctl-tail");
    states.append(line, diagram);
    box.append(states, toggle);
    return box;
  }

  // The load of the works (task 12, n° 11): one slider per cost, in ms, over values that include the
  // default of the scenario, and a reset; frozen as live. Frozen, the model recomputes the figure;
  // live, the costs change from now on, in the running world.
  let loadRefresh = () => {};
  function loadGroup() {
    const box = controlGroup("load", "Charge");
    const sliders = current.loadKeys.map((key) => {
      const label = document.createElement("label");
      label.className = "ctl-range ctl-cost";
      label.title = `${LoadCosts[key].tip} ; par défaut, celle du scénario`;
      label.innerHTML = `<span class="ctl-name">${LoadCosts[key].name}</span><input type="range" min="0" step="1" data-load="${key}" aria-label="Durée : ${LoadCosts[key].name}"><span class="ctl-value"></span>`;
      const input = label.querySelector("input");
      const value = label.querySelector(".ctl-value");
      input.addEventListener("input", () => {
        current.loads[key] = loadValuesOf(current.step.chrono, key)[Number(input.value)];
        value.textContent = msText(current.loads[key]);
        applyLoads();
      });
      return { key, label, input, value };
    });
    const reset = iconButton(Icons.reset, "Charge du scénario : les durées par défaut", () => {
      current.loads = {};
      applyLoads();
    });
    loadRefresh = () => {
      const chrono = current.step.chrono;
      for (const s of sliders) {
        const values = loadValuesOf(chrono, s.key);
        const chosen = current.loads[s.key] !== undefined ? current.loads[s.key] : loadDefault(chrono, s.key);
        s.input.max = String(values.length - 1);
        s.input.value = String(values.indexOf(chosen));
        s.input.dataset.values = values.join(" ");
        s.value.textContent = msText(chosen);
        s.label.classList.toggle("is-changed", chosen !== loadDefault(chrono, s.key));
      }
      const changed = loadedChrono(chrono, current.loads) !== chrono;
      reset.disabled = !changed;
      const note = document.querySelector(".load-note");
      if (note) note.hidden = !changed;
    };
    reset.classList.add("ctl-reset", "ctl-tail");
    box.append(controlRow(...sliders.map((s) => s.label)), reset);
    loadRefresh();
    return box;
  }

  // The changed load in one line, for an exported image (task 13, n° 5): « charge modifiée : pas 12
  // ms, dessin 3 ms », every load of the step; null when the load is the scenario's.
  function loadLine() {
    if (!current || !current.loadKeys.length) return null;
    const chrono = current.step.chrono;
    if (loadedChrono(chrono, current.loads) === chrono) return null;
    const parts = current.loadKeys.map((key) => {
      const value = current.loads[key] !== undefined ? current.loads[key] : loadDefault(chrono, key);
      return `${LoadCosts[key].name} ${msText(value)}`;
    });
    return `Charge modifiée : ${parts.join(", ")}.`;
  }

  // The mention of a changed load, above the chronogram: the texts describe the figure by default.
  function loadNote() {
    const note = document.createElement("p");
    note.className = "load-note";
    note.hidden = true;
    note.innerHTML = `<b>Charge modifiée</b> : le texte de l'étape décrit la figure par défaut. <button type="button" class="link">Rétablir la charge du scénario</button>`;
    const back = note.querySelector("button");
    back.title = "Les durées par défaut du scénario";
    back.addEventListener("click", () => {
      current.loads = {};
      applyLoads();
    });
    return note;
  }

  function applyLoads() {
    if (!current) return;
    if (animation !== null) {
      // Live: the running world takes the new costs from now on (the simulation keeps its own).
      const options = loadedChrono(current.step.chrono, current.loads).options || {};
      for (const key of current.loadKeys) {
        const cost = options[key] !== undefined ? options[key] : ModelDefaults[key];
        current.world.options[key] = cost;
        if (key in current.world.simulation) current.world.simulation[key] = cost;
      }
    } else {
      current.world = frozenWorld();
    }
    loadRefresh();
    render();
  }

  // ====== Live mode: the chronogram runs on, at a chosen pace ======

  // The pace: real milliseconds shown per second on screen, from 1 to 50 (×1/1000 to ×1/20),
  // on a log scale; 10 ms by default.
  const rateOf = (position) => Math.round(Math.pow(50, position / 100));
  const DefaultPosition = 59;
  let live = null;

  function startAnimation() {
    if (!current) return;
    const step = current.step;
    current.world = buildWorld(M, loadedChrono(step.chrono, current.loads), true);
    const kind = LiveKinds[step.chrono.live] || null;
    live = { kind, rate: rateOf(DefaultPosition), paused: false, simulated: true, cursor: 0, last: null, origin: current.world.now,
             next: kind ? current.world.now + kind.every * ms : Infinity };
    // The scenario chosen describes a frozen figure: while the figure runs, no scenario is pressed,
    // and the note says what the live figure keeps of it (doc 37, n° 1).
    const scenarios = document.querySelector(".fig-scenarios");
    if (scenarios) scenarios.refresh(true);
    // The groups of the live mode, in the panel of the controls: the animation, the events.
    liveControls(kind);
    // The block "Dans la figure" describes the frozen scenario: hidden while the figure runs on.
    $("sheet").classList.add("is-live");
    const frame = (time) => {
      if (animation === null) return;
      const elapsed = live.last === null ? 0 : Math.min(time - live.last, 100);
      live.last = time;
      if (!live.paused) advanceLive(elapsed * live.rate);
      animation = requestAnimationFrame(frame);
    };
    animation = requestAnimationFrame(frame);
    setAnim(true);
    scaleRefresh();
  }

  // Advances the live world by `delta` model microseconds, replaying the simulated events on the way.
  function advanceLive(delta) {
    const w = current.world;
    const target = w.now + delta;
    while (live.simulated && live.kind && live.next <= target) {
      advance(w, live.next);
      const simulated = simulatedButton(live.kind, live.cursor);
      simulated[1](w);
      if (simulated.speed !== undefined && live.speed) live.speed.show(simulated.speed);
      live.cursor += 1;
      live.next += live.kind.every * ms;
    }
    advance(w, target);
    // Forget what left the widest visible duration (the time scale may widen the window at any
    // moment); keep the recent states, so that the band of states stays right.
    const states = w.runStateLog.slice(-20);
    w.prune(w.now - liveHorizon(current.step.chrono));
    w.runStateLog = states;
    render();
  }

  // Fills the groups of the live mode: the animation's own controls, icons named apart from the
  // engine's commands (Pause, Démarrer, which keep their words); the events of the reader.
  function liveControls(kind) {
    const panel = document.querySelector(".fig-panel");
    if (!panel) return;
    const anim = panel.querySelector(".ctl-anim");
    const events = panel.querySelector(".ctl-events");
    const button = (text, action) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn small";
      b.textContent = text;
      if (ActionTips[text]) b.title = ActionTips[text];
      b.addEventListener("click", action);
      return b;
    };
    const pause = iconButton(Icons.pause, "Suspendre l'animation", () => {
      live.paused = !live.paused;
      live.last = null;
      showPause();
    });
    const stepButton = iconButton(Icons.stepForward, "Avancer de 1 ms", () => advanceLive(1 * ms), "1 ms");
    const showPause = () => {
      pause.innerHTML = live.paused ? Icons.play : Icons.pause;
      setTip(pause, live.paused ? "Reprendre l'animation" : "Suspendre l'animation");
      stepButton.disabled = !live.paused;
      setTip(stepButton, live.paused ? "Avancer de 1 ms" : "Avancer de 1 ms : disponible quand l'animation est suspendue");
    };
    showPause();
    const rate = document.createElement("label");
    rate.className = "ctl-range";
    rate.title = "Ralenti : la durée du modèle montrée en une seconde à l'écran";
    rate.innerHTML = `<span class="ctl-icon">${Icons.gauge}</span><input type="range" min="0" max="100" value="${DefaultPosition}" aria-label="Ralenti de l'animation"><span class="ctl-value"></span>`;
    const value = rate.querySelector(".ctl-value");
    const showRate = () => {
      value.textContent = `1 s = ${live.rate} ms`;
    };
    rate.querySelector("input").addEventListener("input", (event) => {
      live.rate = rateOf(Number(event.target.value));
      showRate();
    });
    showRate();
    clearGroup(anim);
    anim.append(controlRow(pause, stepButton, rate));
    anim.hidden = false;
    if (!kind) return;
    // The changes of speed share one slider, at the place of the first of them.
    const speedAt = kind.buttons.findIndex((b) => b.speed !== undefined);
    live.speed = speedAt < 0 ? null : speedSlider(current.step.chrono);
    const actions = kind.buttons.map(([text, run], i) => (kind.buttons[i].speed !== undefined ? null : button(text, () => {
      run(current.world);
      if (live.paused) advanceLive(0);
    })));
    const shown = (at, end) => actions.slice(at, end)
      .map((b, j) => b || (at + j === speedAt ? live.speed.label : null)).filter(Boolean);
    // The source of the events: a choice of two, as a segmented control.
    const simulated = button("simulés", () => choose(true));
    const mine = button("les miens", () => choose(false));
    const source = document.createElement("span");
    source.className = "fig-items seg";
    source.append(simulated, mine);
    // While the events are simulated, the buttons of the reader are off; a line says how to act
    // (doc 40, n° 5). Their settings in force stay at full ink (explainer.css).
    const hint = document.createElement("span");
    hint.className = "fig-hint";
    hint.textContent = "Choisir « les miens » pour agir.";
    const choose = (chosen) => {
      live.simulated = chosen;
      // The grid of the simulated events stays the one of the start: each falls at the same place
      // of the period, whatever the reader did meanwhile (revue 34, n° 1).
      const every = kind.every * ms;
      live.next = live.origin + (Math.floor((current.world.now - live.origin) / every) + 1) * every;
      simulated.setAttribute("aria-pressed", String(chosen));
      mine.setAttribute("aria-pressed", String(!chosen));
      hint.hidden = !chosen;
      enableActions();
    };
    live.actions = actions;
    choose(true);
    // The reader's buttons, in groups that wrap as a whole; a label names each group that starts at
    // an index of `labels`. A group of exclusive choices (the flows, the periods: each button has
    // its `pressed`) is a segmented control.
    const row = document.createElement("div");
    row.className = "ctl-row ctl-actions";
    const labels = new Map(kind.labels || []);
    const starts = [...new Set([0, ...labels.keys()])].sort((a, b) => a - b);
    starts.forEach((at, i) => {
      const group = document.createElement("span");
      group.className = "fig-group";
      if (labels.has(at)) {
        const name = document.createElement("span");
        name.className = "fig-label";
        name.textContent = labels.get(at);
        group.append(name);
      }
      const end = starts[i + 1];
      const items = document.createElement("span");
      items.append(...shown(at, end));
      const exclusive = kind.buttons.slice(at, end).every((b) => b[3] !== undefined);
      items.className = exclusive && items.childElementCount > 1 ? "fig-items seg" : "fig-items";
      group.append(items);
      row.append(group);
    });
    // The source first, on the same row: the events, then the buttons that send them.
    const from = document.createElement("span");
    from.className = "fig-group";
    from.append(source, hint);
    row.prepend(from);
    clearGroup(events);
    events.append(row);
    events.hidden = false;
  }

  // The speed of the live mode: one slider from ×0,25 to the maximum of the example (`speedMax` of
  // the chrono, ×3 by default), by steps of 0,25. Released, it sends the command, as a click would;
  // the simulated changes of speed move it.
  const SpeedStep = 0.25;
  function speedSlider(chrono) {
    const max = chrono.speedMax || 3;
    const start = (chrono.settings && chrono.settings.speed) || 1;
    const label = document.createElement("label");
    label.className = "fig-label speed";
    label.innerHTML = `<input type="range" min="${SpeedStep}" max="${max}" step="${SpeedStep}" value="${start}" aria-label="Vitesse"> <span class="value">${speedText(start)}</span>`;
    const input = label.querySelector("input");
    const value = label.querySelector(".value");
    const show = (factor) => {
      input.value = String(factor);
      value.textContent = speedText(factor);
    };
    input.addEventListener("input", () => {
      value.textContent = speedText(Number(input.value));
    });
    input.addEventListener("change", () => {
      speedButton(Number(input.value))[1](current.world);
      if (live.paused) advanceLive(0);
    });
    return { label, input, show };
  }

  // The reader's buttons: off while the events are simulated; otherwise, as in the control
  // panel, a command is offered only in the state the interface knows (runStateChanged received).
  // The tooltip says why a button is off.
  const SpeedTip = "La commande vitesse, en file vers le fil du moteur, envoyée quand le curseur est relâché";
  const SimulatedOff = " ; inactif : les événements sont simulés, choisir « les miens »";
  function enableActions() {
    if (!live || !live.actions) return;
    if (live.speed) {
      live.speed.input.disabled = live.simulated;
      const tip = `${SpeedTip}${live.simulated ? SimulatedOff : ""}`;
      if (live.speed.label.title !== tip) live.speed.label.title = tip;
    }
    live.actions.forEach((b, i) => {
      if (!b) return;
      const [text, , enabled, pressed] = live.kind.buttons[i];
      if (pressed) b.setAttribute("aria-pressed", String(pressed(current.world)));
      b.disabled = live.simulated || (enabled !== undefined && !enabled(current.world));
      const tip = `${ActionTips[text] || text}${live.simulated ? SimulatedOff : ""}`;
      if (b.title !== tip) b.title = tip;
    });
  }

  function stopAnimation() {
    if (animation !== null) cancelAnimationFrame(animation);
    animation = null;
    live = null;
    for (const group of document.querySelectorAll(".fig-panel .ctl-anim, .fig-panel .ctl-events")) {
      clearGroup(group);
      group.hidden = true;
    }
    $("sheet").classList.remove("is-live");
    if (layerOne) layerOne.pause();
    setAnim(false);
    scaleRefresh();
  }

  function toggleAnimation() {
    if (layerOne) {
      const playing = layerOne.playing();
      if (playing) layerOne.pause();
      else layerOne.play();
      setAnim(!playing);
      return;
    }
    if (animation !== null) {
      stopAnimation();
      current.world = frozenWorld();
      const scenarios = document.querySelector(".fig-scenarios");
      if (scenarios) scenarios.refresh();
      render();
    } else {
      startAnimation();
    }
  }

  // ====== Tooltips of the explained words ======

  let tipFor = null;

  // A tooltip: a word explained (.term, its text in terms.js), or an element that carries its own
  // tooltip (data-tip-title, then data-tip on a line of its own: the nodes of the flowchart of the
  // method, method_figures.js).
  const TipTarget = ".term, [data-tip]";
  function showTip(term) {
    const tip = $("tip");
    tip.innerHTML = term.dataset.term ? `<b>${term.textContent}</b> : ${markup(Terms[term.dataset.term])}`
      : `<b>${term.dataset.tipTitle || ""}</b>${term.dataset.tip ? `<br>${markup(term.dataset.tip)}` : ""}`;
    tip.hidden = false;
    const box = term.getBoundingClientRect();
    const width = Math.min(300, document.documentElement.clientWidth - 32);
    tip.style.width = `${width}px`;
    const left = Math.max(16, Math.min(box.left + box.width / 2 - width / 2, document.documentElement.clientWidth - width - 16));
    tip.style.left = `${left + window.scrollX}px`;
    tip.style.top = `${box.bottom + window.scrollY + 6}px`;
    term.setAttribute("aria-describedby", "tip");
    tipFor = term;
  }

  function hideTip() {
    const tip = $("tip");
    if (tip) tip.hidden = true;
    if (tipFor) tipFor.removeAttribute("aria-describedby");
    tipFor = null;
  }

  function bindTips() {
    const page = document.querySelector(".page");
    page.addEventListener("pointerover", (event) => {
      const term = event.target.closest(TipTarget);
      if (term && event.pointerType === "mouse" && term !== tipFor) showTip(term);
    });
    page.addEventListener("pointerout", (event) => {
      const term = event.target.closest(TipTarget);
      if (term && event.pointerType === "mouse" && term === tipFor && !term.contains(event.relatedTarget)) hideTip();
    });
    page.addEventListener("click", (event) => {
      const term = event.target.closest(".term");
      if (term) {
        // A mouse already shows the tip on hover; a touch toggles it.
        if (term === tipFor && event.pointerType !== "mouse") hideTip();
        else showTip(term);
      } else {
        hideTip();
      }
    });
    page.addEventListener("focusin", (event) => {
      if (event.target.matches(TipTarget) && event.target.matches(":focus-visible")) showTip(event.target);
    });
    page.addEventListener("focusout", (event) => {
      if (event.target === tipFor) hideTip();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") hideTip();
    });
  }

  // ====== The complements, "En savoir plus" ======

  // A window anchored under its button, in the page (an artifact may be a frame as tall as the page,
  // where a fixed window would open far from the reader): its title, its text, a close button.
  // Échap, a click outside or the button again closes it; the focus goes back to the button. A
  // tooltip shows above it.
  let moreFor = null;
  function showMore(button) {
    hideMore();
    const c = Complements.find((o) => String(o.id) === button.dataset.more);
    if (!c) return;
    const pop = $("more");
    pop.innerHTML = `<div class="more-head"><span class="more-kicker">En savoir plus</span><b id="more-title">${c.title}</b><button type="button" class="more-close" aria-label="Fermer">×</button></div><div class="more-body">${markup(c.body)}</div>`;
    pop.hidden = false;
    const box = button.getBoundingClientRect();
    const width = Math.min(580, document.documentElement.clientWidth - 32);
    pop.style.width = `${width}px`;
    const left = Math.max(16, Math.min(box.left, document.documentElement.clientWidth - width - 16));
    pop.style.left = `${left + window.scrollX}px`;
    pop.style.top = `${box.bottom + window.scrollY + 6}px`;
    button.setAttribute("aria-expanded", "true");
    moreFor = button;
    pop.focus({ preventScroll: true });
  }
  function hideMore(refocus = false) {
    const pop = $("more");
    if (!moreFor) return;
    pop.hidden = true;
    moreFor.setAttribute("aria-expanded", "false");
    if (refocus) moreFor.focus({ preventScroll: true });
    moreFor = null;
  }
  function bindMore() {
    document.addEventListener("click", (event) => {
      const button = event.target.closest(".more-btn");
      if (button) {
        if (button === moreFor) hideMore(true);
        else showMore(button);
        return;
      }
      if (event.target.closest(".more-close")) hideMore(true);
      else if (moreFor && !event.target.closest("#more") && !event.target.closest("#tip")) hideMore();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && moreFor && $("tip").hidden) hideMore(true);
    });
  }

  // The reference in UML (uml.js), on the plan of the synthesis of chapter 1 of the guide: the map,
  // the four parts in full (Simulab last, T-317) with the notes of their classes, the integrator, the internal structure
  // with its notes; drawn once.
  let umlDrawn = false;
  // A note names its class (or its group of classes) first: [id, label, text] or [id, text].
  const umlNotes = (notes) => notes.map((note) => {
    const [id, label, text] = note.length === 3 ? note : [note[0], note[0], note[1]];
    return `<li id="uml-note-${id}"><b>${label}.</b> ${text}</li>`;
  }).join("");
  function drawUml() {
    if (umlDrawn || typeof UmlDiagrams === "undefined") return;
    umlDrawn = true;
    $("uml-map").innerHTML = UmlDiagrams.mapSvg().svg;
    $("uml-library").innerHTML = UmlDiagrams.Sections.map((section) => `<h2 class="uml-h2">${section.title}</h2>`
      + `<div class="uml-frame" id="uml-${section.id}">${UmlDiagrams.sectionSvg(section).svg}</div>`
      + `<ul class="uml-notes">${umlNotes(section.notes)}</ul>`).join("");
    $("uml-integrator").innerHTML = UmlDiagrams.integratorSvg().svg;
    $("uml-overview").innerHTML = UmlDiagrams.overviewSvg().svg;
    $("uml-internal-notes").innerHTML = umlNotes(UmlDiagrams.InternalNotes);
    $("uml-relations").innerHTML = UmlDiagrams.legendSvg();
    scrollHints($("uml"));
  }

  // A class of the map, of the integrator's view or of the overview leads to the diagram that details
  // it, or to its note, briefly framed.
  function openUmlTarget(box) {
    const target = box && document.getElementById(box.dataset.target);
    if (!target) return;
    target.scrollIntoView({ behavior: "smooth", block: target.tagName === "LI" ? "center" : "start" });
    target.classList.add("is-target");
    setTimeout(() => target.classList.remove("is-target"), 1600);
  }

  function showUml() {
    showHome();
    $("home").hidden = true;
    $("uml").hidden = false;
    drawUml();
    $("route-name").textContent = "référence";
    try {
      history.replaceState(null, "", "#uml");
    } catch (error) {
      // The hash is a convenience.
    }
    toTop();
  }

  // The address: #b-etape-n, #c-etape-n (#etape-n: route c), #uml, or the home screen.
  function routeFromHash() {
    const match = /^#(?:([bc])-)?etape-(\d+)$/.exec(window.location.hash);
    if (match) openStep(match[1] || "c", Number(match[2]) - 1);
    // The detailed method first: its address starts as the light one's (plan_allegement, §1.2).
    else if (/^#approche-detaillee(-etape-\d+)?$/.test(window.location.hash) && browser.Approach) browser.Approach.openHash(window.location.hash);
    else if (/^#approche(-etape-\d+|-mise-en-oeuvre-\d+|-appoint-\d+|-resume)?$/.test(window.location.hash) && browser.Method) browser.Method.openHash(window.location.hash);
    else if (window.location.hash === "#uml") showUml();
    // The laboratory of the rates (T-353), with a situation or without; its former address, #rythmes
    // (before T-677), still opens it, and the laboratory rewrites it as #cadences.
    else if (/^#(?:cadences|rythmes)(-situation-\d+)?$/.test(window.location.hash) && browser.Timing) browser.Timing.openHash(window.location.hash);
    else showHome();
  }

  // The home screen (T-241): the counts of the cards (the steps of each route, the parts of the
  // reference in UML drawn in full), and the vignette of each tool (home_figures.js).
  function fillHome() {
    const uml = browser.UmlDiagrams;
    for (const element of document.querySelectorAll("[data-count]")) {
      const key = element.dataset.count;
      if (key === "uml") element.textContent = uml ? `${uml.Sections.length} parties en détail` : "ses parties en détail";
      else if (key === "timing") element.textContent = browser.Timing ? `${browser.Timing.Sliders.length} curseurs` : "six curseurs";
      else element.textContent = `${Routes[key].Steps.length} étapes`;
    }
    const figures = browser.HomeFigures;
    if (!figures) return;
    for (const element of document.querySelectorAll("#home [data-figure]")) element.innerHTML = figures.figureSvg(element.dataset.figure);
  }

  document.addEventListener("DOMContentLoaded", () => {
    animButton = $("anim");
    animButton.hidden = false;
    bindTips();
    fillHome();
    // The links between routes: the other angle, the way back, the cards of the home screen.
    document.addEventListener("click", (event) => {
      const link = event.target.closest("[data-route]");
      if (!link) return;
      event.preventDefault();
      openStep(link.dataset.route, Number(link.dataset.step || 0), !link.classList.contains("back") && !link.closest("#home, #approach, #method, #timing"));
    });
    // Switching keeps the place reached in each route.
    $("switch").addEventListener("click", () => {
      const other = route.key === "b" ? "c" : "b";
      openStep(other, lastIndex[other]);
    });
    $("map").addEventListener("pointerover", (event) => {
      const element = event.target.closest("[data-part]");
      if (element) highlightPart(element.dataset.part);
    });
    $("map").addEventListener("pointerleave", () => highlightPart(null));
    $("map").addEventListener("click", (event) => {
      const dot = event.target.closest(".dot[data-index]");
      if (!dot) return;
      show(Number(dot.dataset.index));
      toTop();
    });
    $("home-link").addEventListener("click", (event) => {
      event.preventDefault();
      showHome();
    });
    $("uml-link").addEventListener("click", (event) => {
      event.preventDefault();
      showUml();
    });
    // The map and the two overviews: a class opens its diagram or its note; pointing at a class brings
    // out its relations.
    for (const frame of document.querySelectorAll(".uml-click")) {
      frame.addEventListener("click", (event) => openUmlTarget(event.target.closest(".uml-link")));
      frame.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          openUmlTarget(event.target.closest(".uml-link"));
        }
      });
      frame.addEventListener("pointerover", (event) => {
        const svg = frame.querySelector("svg");
        const box = event.target.closest(".uml-box");
        if (!svg) return;
        svg.classList.toggle("is-focus", Boolean(box));
        for (const edge of svg.querySelectorAll(".uml-edge")) {
          edge.classList.toggle("is-on", Boolean(box) && (edge.dataset.a === box.dataset.id || edge.dataset.b === box.dataset.id));
        }
      });
      frame.addEventListener("pointerleave", () => {
        const svg = frame.querySelector("svg");
        if (svg) svg.classList.remove("is-focus");
      });
    }
    // The arrows at the end of the map, the links at the end of the step, the keyboard: every
    // change of step opens at the top of the page (doc 18, task 10, n° 3).
    const go = (i) => {
      show(i);
      toTop();
    };
    $("prev").addEventListener("click", () => go(index - 1));
    $("next").addEventListener("click", () => go(index + 1));
    $("next-step").addEventListener("click", (event) => {
      const link = event.target.closest("button[data-go]");
      if (link) go(index + Number(link.dataset.go));
    });
    $("novelty-top").addEventListener("click", () => setNovelty(!noveltyShown));
    animButton.addEventListener("click", toggleAnimation);
    document.addEventListener("keydown", (event) => {
      if (event.target.closest("input, select, textarea, [role=menu]") || !$("home").hidden || !$("uml").hidden || !$("approach").hidden || ($("method") && !$("method").hidden) || ($("timing") && !$("timing").hidden)) return;
      if (event.key === "ArrowRight") go(index + 1);
      if (event.key === "ArrowLeft") go(index - 1);
    });
    window.addEventListener("resize", () => {
      hideTip();
      render();
      if (layerOne) layerOne.render();
      for (const frame of document.querySelectorAll(".scroll-frame")) scrollState(frame);
      coverAllNeighbours();
    });
    // The overlap of the names depends on the fonts: measured again once they are loaded (T-366,
    // a measure taken before them was wrong), as after a resize just above.
    // A second wave of fonts can come after ready resolves: each wave measures again too.
    if (document.fonts) {
      document.fonts.ready.then(coverAllNeighbours);
      document.fonts.addEventListener("loadingdone", coverAllNeighbours);
    }
    bindMore();
    if (browser.Approach) browser.Approach.mount(browser.Intro);
    if (browser.Method) browser.Method.mount(browser.Intro);
    if (browser.Timing) browser.Timing.mount(browser.Intro);
    routeFromHash();
  });

  // The laboratory of the rates (timing.js, T-353) also builds and advances a world of the model,
  // and draws with the marks, the colours and the icons of the chronograms.
  return { Steps, showHome, markup, mathml, codeHtml, marksHtml, scrollHints, toTop, markNovelty, toggleNovelty, mapHtml, highlightPart, coverNeighbours,
           buildWorld, advance, Mark, palette, mixHex, legibleOn, contrast, Icons, reducedMotion, hideMore, hideTip };
}));
