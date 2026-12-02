/*
 * The laboratory of the rates, « Laboratoire des cadences » (T-353; renamed by T-677, D12; __work__/explainer/temps/01_evaluation.md): one screen, six
 * sliders, the same ball three times (computed, delivered, shown) and a simplified chronogram on
 * four rails (ticks and steps; snapshots delivered; images drawn; the screen), on one axis of real
 * time that scrolls, "maintenant" at its right edge. Nine situations, « Que se passe-t-il si… »,
 * cards with their rails in small, set the sliders and say what to look at; the ninth, Simulab and
 * a tab left (T-362), asks the reader to click Pause, then Start.
 *
 * It writes no logic of the engine. Its world is the model of the engine (engine_model.js), built
 * and advanced as the live mode of the chronograms does (explainer.js: buildWorld, advance). It
 * only reads the traces of that world, and two logs that it keeps by wrapping the two methods of
 * the view (showSnapshot and paint): the snapshots delivered and the images drawn. The one thing
 * it adds is a model of the screen, which the engine does not know: an ideal screen that shows, at
 * each refresh, the last image drawn before it (screenModel).
 *
 * What it leaves out, on purpose: every flow but the pulled one (OnDemand, the default of the
 * engine), every command but start and pause, and what links two rails (queues, signals, the box,
 * the GIL), which the routes explain.
 *
 * Pure under node (tests/timing.test.js): the sliders, the situations, the model of the rails and
 * of the screen, the balls, the measures, the sentence of the moment, the skeleton of the section,
 * the marks of the vignette of the home screen. The drawing and the controls run in a browser only.
 * Time unit of the model: microseconds of real time (engine_model.js); the settings are in ms.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(null);
  else root.Timing = factory(root);
}(typeof self !== "undefined" ? self : this, function (browser) {
  "use strict";

  const ms = 1000;

  // The modules of the page: its globals in a browser, required under node.
  const need = (name, file) => {
    if (browser) return browser[name] || null;
    try {
      return require(file);
    } catch (error) {
      return null;
    }
  };
  const M = need("EngineModel", "./engine_model.js");
  // The helpers of the page (explainer.js): given by mount() in a browser, required under node.
  let Intro = null;
  const intro = () => Intro || (Intro = need("Intro", "./explainer.js"));

  // A number in French: a decimal comma, at most `digits` decimals, no trailing zero.
  const fr = (value, digits = 2) => String(Math.round(value * 10 ** digits) / 10 ** digits).replace(".", ",");
  // A colon or a semicolon never starts a line: a no-break space before it (doc 59, n° 15).
  const nbsp = (text) => String(text).replace(/ ([:;])/g, "\u00a0$1");
  const esc = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  // ====== The sliders ======

  // The settings of the laboratory when it opens: those of situation 1, « Comme la méthode ». The tick
  // of the method (periodForRate(60), 17 ms), the delivery period and the flow of a new engine, a
  // screen at 60 Hz. With dt = 5 ms, a tick of 17 ms is worth 3.4 steps at ×1: ticks of 3 or 4 steps.
  const Defaults = Object.freeze({ dt: 5, cost: 1, speed: 1, tick: 17, delivery: 16, hz: 60, policy: "OnDemand" });
  // What a new engine does, for the labels « défaut du moteur » (QSimulationEngine: speed() 1.0,
  // tickPeriod() 0, DefaultDeliveryPeriod 16).
  const EngineDefaults = Object.freeze({ speed: 1, tick: 0, delivery: 16 });
  const EngineDefault = " · défaut du moteur";
  // A period and its rate, for the labels of the periods.
  const Rates = { 8: "125 Hz", 17: "≈ 60 Hz", 33: "≈ 30 Hz", 50: "20 Hz", 67: "≈ 15 Hz", 100: "10 Hz", 200: "5 Hz" };

  // The six sliders, from the computation to the eye: the order of the rails, from top to bottom.
  // Discrete positions (values); `name` is the visible word, with its tooltip ({term}); `tip`, the
  // tooltip of the slider, gives the name in the code.
  const Sliders = [
    { key: "dt", group: "simulation", name: "{pas de temps}", aria: "Pas de temps", values: [1, 2, 5, 10, 20, 50],
      label: (v) => `${fr(v)} ms`,
      tip: "Simulation.dt, en secondes : le temps simulé que franchit un pas. Dans le code, une constante, ou un paramètre que le moteur change entre deux tics (changeParameters). Ici, le changer recommence la simulation du laboratoire." },
    { key: "cost", group: "simulation", name: "{coût d'un pas}", aria: "Coût d'un pas", values: [0.5, 1, 2, 5, 10],
      label: (v) => `${fr(v)} ms`,
      tip: "La durée d'un appel à step(), en temps réel. Ici, le changer recommence la simulation du laboratoire." },
    { key: "speed", group: "engine", name: "{vitesse}", aria: "Vitesse", values: [0.25, 0.5, 1, 2, 4, 8],
      label: (v) => `×${fr(v)}${v === EngineDefaults.speed ? EngineDefault : ""}`,
      tip: "setSpeed(factor) : les secondes simulées par seconde réelle. Effet au tic suivant." },
    { key: "tick", group: "engine", name: "période du {tic}", aria: "Période du tic", values: [0, 8, 17, 33, 50, 100],
      label: (v) => (v === 0 ? `0 ms, au plus vite${EngineDefault}` : `${v} ms (${Rates[v]})`),
      tip: "setTickPeriod(milliseconds) : la durée demandée entre deux tics. Son inverse s'appelle parfois la fréquence de calcul. periodForRate(60) donne 17 ms." },
    { key: "delivery", group: "interface", name: "période de {livraison}", aria: "Période de livraison", values: [0, 8, 16, 33, 67, 100, 200],
      label: (v) => (v === 0 ? "0 ms, au plus vite" : v === EngineDefaults.delivery ? `16 ms${EngineDefault}` : `${v} ms (${Rates[v]})`),
      tip: "setDeliveryPeriod(milliseconds) : l'intervalle des réveils de l'interface. À chaque réveil, elle demande un instantané, si aucune demande n'attend déjà. Par défaut 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms)." },
    { key: "hz", group: "screen", name: "{rafraîchissement}", aria: "Fréquence de l'écran", values: [30, 60, 120, 144],
      label: (v) => `${v} Hz (${fr(1000 / v, 1)} ms)`,
      tip: "La fréquence de l'écran, que Qt donne par QScreen.refreshRate(). Le moteur ne la connaît pas : ici, un modèle d'écran idéal." },
  ];
  const sliderOf = (key) => Sliders.find((s) => s.key === key);

  // The groups of the sliders, one bar each, named after who applies them.
  const Groups = [
    { key: "simulation", head: "Simulation", tip: "Des grandeurs de la simulation, pas du moteur. Ici, changer l'une d'elles recommence la simulation du laboratoire." },
    { key: "engine", head: "Moteur", tip: "Des réglages appliqués par le fil du moteur, au tic suivant." },
    { key: "interface", head: "Interface", tip: "Un réglage appliqué par le fil de l'interface." },
    { key: "screen", head: "Écran", tip: "Hors du moteur : un modèle d'écran idéal." },
  ];
  // The speed does not count at the period 0 (QSimulationControlPanel greys it: « Ignored at the
  // fastest tick »).
  const SpeedOff = "Vitesse ignorée au tic le plus rapide : un pas par tic, sans tenir compte de la vitesse.";

  // The settings from the positions of the sliders, and back.
  function settingsOf(positions) {
    const settings = { ...Defaults };
    for (const s of Sliders) if (positions[s.key] !== undefined) settings[s.key] = s.values[positions[s.key]];
    return settings;
  }
  function positionsOf(settings) {
    return Object.fromEntries(Sliders.map((s) => [s.key, Math.max(0, s.values.indexOf(settings[s.key]))]));
  }
  const sameSettings = (a, b) => Sliders.every((s) => a[s.key] === b[s.key]);

  // ====== The situations, « Que se passe-t-il si… » ======

  // Each one sets the six sliders and says what to look at; its numbers are those of the model with
  // these settings (tests/timing.test.js recomputes them). `hook`, the line of its card, repeats one
  // of them. Its links lead to what explains it: a step of a route [route, number], a page of the
  // method [hash], a complement [id]. `script`, the commands of the vignette of its card, in ms from
  // the origin (situation 9: the pause, then the start, that the reader is asked to click).
  const Situations = [
    { n: 1, title: "Comme la méthode", settings: { dt: 5, cost: 1, speed: 1, tick: 17, delivery: 16, hz: 60 },
      hook: "Un tic de 17 ms, 3 ou 4 pas.",
      look: "Un tic toutes les 17 ms : 3 ou 4 pas. Une image neuve presque à chaque rafraîchissement.",
      links: [{ method: "#approche-etape-3" }, { method: "#approche-etape-10" }] },
    { n: 2, title: "Comme Simulab, les balles", settings: { dt: 1, cost: 0.5, speed: 1, tick: 8, delivery: 16, hz: 60 },
      hook: "8 pas par tic, un tic toutes les 8 ms.",
      look: "8 pas par tic, un tic toutes les 8 ms. Une livraison pour deux tics : l'interface voit l'état d'un tic sur deux. Le coût d'un pas, 0,5 ms, est supposé.",
      links: [{ route: "c", step: 21 }, { route: "b", step: 16 }] },
    { n: 3, title: "Deux fois plus vite", settings: { dt: 5, cost: 1, speed: 2, tick: 17, delivery: 16, hz: 60 },
      hook: "6 ou 7 pas par tic, autant d'images.",
      look: "6 ou 7 pas par tic. Le temps simulé avance deux fois plus vite que le temps réel. Autant d'images qu'à ×1.",
      links: [{ route: "c", step: 7 }, { route: "b", step: 5 }] },
    { n: 4, title: "Le calcul ne suit pas", settings: { dt: 2, cost: 5, speed: 4, tick: 17, delivery: 16, hz: 60 },
      hook: "Des pas trop coûteux : le moteur prend du retard.",
      look: "Un tic dure 20 ms, plus que sa période : une quarantaine de pas dus, 4 faits. Le moteur est en retard : la vitesse mesurée tombe vers ×0,4.",
      links: [{ route: "c", step: 8 }, { route: "b", step: 6 }] },
    { n: 5, title: "Livrer moins souvent", settings: { dt: 5, cost: 1, speed: 1, tick: 17, delivery: 100, hz: 60 },
      hook: "Un instantané pour six rafraîchissements.",
      look: "Un instantané livré pour six rafraîchissements : la balle affichée saute. Le calcul, lui, ne change pas.",
      links: [{ route: "c", step: 21 }, { route: "b", step: 16 }] },
    { n: 6, title: "Livrer plus souvent que l'écran", settings: { dt: 5, cost: 1, speed: 1, tick: 8, delivery: 8, hz: 60 },
      hook: "Une image dessinée sur deux, jamais affichée.",
      look: "Le tic passe aussi à 8 ms : une livraison attend un pas neuf. Deux images dessinées par rafraîchissement : une sur deux n'est jamais affichée.",
      links: [{ complement: 18 }] },
    { n: 7, title: "Un tic plus long que la livraison", settings: { dt: 5, cost: 1, speed: 1, tick: 50, delivery: 16, hz: 60 },
      hook: "10 pas d'un coup, la même image trois fois.",
      look: "Un tic toutes les 50 ms : 10 pas d'un coup, un seul instantané livré. À l'écran, le même numéro reste trois rafraîchissements.",
      links: [{ route: "c", step: 21 }, { complement: 18 }] },
    { n: 8, title: "Sans période du tic", settings: { dt: 5, cost: 1, speed: 1, tick: 0, delivery: 16, hz: 60 },
      hook: "Un pas par tic, au plus vite.",
      look: "Un pas par tic, au plus vite : le temps simulé file, sans lien avec le temps réel. C'est le défaut d'un moteur neuf.",
      links: [{ route: "c", step: 6 }, { method: "#approche-mise-en-oeuvre-3" }] },
    // What QSimulationTabWidget does to the panel it leaves: pause() to its engine, never start() to
    // the new one; QSimulationEngine.startRunning() empties the accumulator of the steps owed and takes
    // the clock again, so the pause is not caught up (tests/timing.test.js reads both in the code).
    { n: 9, title: "Simulab, un onglet quitté", settings: { dt: 1, cost: 0.5, speed: 1, tick: 8, delivery: 16, hz: 60 },
      hook: "Pause, puis Démarrer : la pause n'est pas rattrapée.",
      look: "Les réglages des balles. Cliquer Pause : quitter un onglet de Simulab envoie la même commande, pause(), à son moteur. "
        + "Un dernier instantané, l'état atteint, puis plus de tic ni de livraison. L'écran répète le même numéro : l'image retrouvée au retour sur l'onglet. "
        + "Aucun changement d'onglet ne démarre un moteur : cliquer Démarrer. Le temps simulé reprend où il s'était arrêté : la pause n'est pas rattrapée.",
      links: [{ method: "#approche-mise-en-oeuvre-11" }, { route: "c", step: 16 }, { route: "b", step: 12 }, { complement: 16 }],
      script: [[290, "pause"], [350, "start"]] },
  ];
  const situationOf = (n) => Situations.find((s) => s.n === n) || null;

  // The links of « Pour approfondir », under the laboratory.
  const Further = [
    { text: "Le tic, la vitesse, le retard", links: [{ route: "c", step: 6 }, { route: "c", step: 7 }, { route: "c", step: 8 }, { route: "b", step: 4 }, { route: "b", step: 5 }, { route: "b", step: 6 }] },
    { text: "La livraison et sa période", links: [{ route: "c", step: 21 }, { route: "b", step: 16 }, { route: "c", step: 22 }] },
    { text: "L'écran", links: [{ complement: 18 }] },
    { text: "Régler le moteur dans son code", links: [{ method: "#approche-etape-10" }, { method: "#approche-mise-en-oeuvre-10" }] },
    { text: "Les méthodes du moteur, en UML", links: [{ uml: "engine" }] },
  ];

  // A link, resolved: its address, its text, its kind; null when its target does not exist.
  const RouteNames = { c: "parcours par couches", b: "parcours par problèmes" };
  function linkOf(link) {
    if (link.route) {
      const route = need(link.route === "c" ? "RouteC" : "RouteB", link.route === "c" ? "./route_c.js" : "./route_b.js");
      const step = route && route.Steps[link.step - 1];
      if (!step) return null;
      return { kind: "route", href: `#${link.route}-etape-${link.step}`, text: `${RouteNames[link.route]}, étape ${link.step} : ${step.title}`,
               attrs: `data-route="${link.route}" data-step="${link.step - 1}"` };
    }
    if (link.method) {
      const method = need("Method", "./method.js");
      const key = method && method.parseHash(link.method);
      if (!key) return null;
      const title = /^\d+$/.test(key) ? `étape ${key} : ${method.pageTitle(key)}` : method.pageTitle(key).replace(/^Étape/, "étape");
      return { kind: "method", href: link.method, text: `démarche d'intégration, ${title}`,
               attrs: `data-method="${link.method}"` };
    }
    if (link.complement) {
      const list = need("Complements", "./complements.js") || [];
      const c = list.find((o) => o.id === link.complement);
      if (!c) return null;
      return { kind: "complement", id: c.id, text: c.title };
    }
    if (link.uml) {
      const uml = need("UmlDiagrams", "./uml.js");
      const section = uml && uml.Sections.find((s) => s.id === link.uml);
      if (!section) return null;
      return { kind: "uml", href: "#uml", text: `référence UML : ${section.title.toLowerCase()}`, attrs: `data-uml="${link.uml}"` };
    }
    return null;
  }
  // A link in HTML: an anchor (its click opens it in the page), or the button of a complement.
  function linkHtml(link) {
    const target = linkOf(link);
    if (!target) return "";
    if (target.kind === "complement") {
      return `<button type="button" class="more-btn" data-more="${target.id}" aria-expanded="false"><span class="more-sign" aria-hidden="true">+</span>En savoir plus<span class="more-title"> · ${target.text}</span></button>`;
    }
    return `<a class="link" href="${target.href}" ${target.attrs}>${esc(target.text).replace(/&lt;(\/?code)&gt;/g, "<$1>")}</a>`;
  }

  // The address of the laboratory, with a situation or without: #cadences, #cadences-situation-n.
  // The former address, #rythmes (before T-677), still opens it: choose() then rewrites it as the new one
  // (links of the guide and of the documents of the p2).
  const HashPattern = /^#(?:cadences|rythmes)(?:-situation-(\d+))?$/;
  function situationOfHash(hash) {
    const match = HashPattern.exec(hash || "");
    if (!match) return null;
    const n = match[1] ? Number(match[1]) : 1;
    return Situations.some((s) => s.n === n) ? n : 1;
  }
  const hashOf = (n) => (n ? `#cadences-situation-${n}` : "#cadences");

  // ====== The world of the laboratory ======

  // The costs that are not settings: the copy of the state, the slot of snapshotReady, the drawing,
  // the handling of a click. Fixed: they are not settings of the engine.
  const LabCosts = Object.freeze({ copyCost: 300, slotCost: 200, paintCost: 2000, clickCost: 200 });
  // Above this number, the steps of a tick are drawn as one block, labelled with their number.
  const MaxStepBlocks = 12;
  // The margin of the numbers of a rail at its right edge, in px: their ground (2 px) and the frame
  // of the rail (1 px) stay whole (placeNumbers, T-366).
  const NumberEdge = 3;
  // The durations the rails show, from the closest (15 and 30 ms, T-360: a step, a tick, a delivery
  // and a drawing side by side) to the widest; 250 ms by default, 120 ms on a phone. The widest
  // sets what the live world keeps of the past (a little more, as the live mode).
  const Spans = [15, 30, 60, 120, 250, 500, 1000];
  const SpanDefault = Spans.indexOf(250);
  const SpanPhone = Spans.indexOf(120);
  const HorizonUs = Spans[Spans.length - 1] * 1.2 * ms;
  // The slider of the scale goes as that of the chronograms: the widest view at its left (its zoom
  // out icon), the closest at its right (its zoom in icon). A position of the slider and an index of
  // Spans, both ways.
  const spanPosition = (index) => Spans.length - 1 - index;
  const spanIndexAt = (position) => Spans.length - 1 - position;
  // The reset of the animation (T-360): a new world with the same settings, at its origin.
  const ResetTip = "Recommencer l'expérience : un monde neuf aux mêmes réglages, moteur compris. Le temps et les numéros des pas repartent de 0, "
    + "et le code redémarre le moteur à 1 ms. Ce n'est pas reset() du moteur, qui l'arrête.";

  // The pace of the animation: real milliseconds of the model shown per second on screen, from 1 to
  // 1000 (real time), on a log scale; 10 ms by default, as the live mode of the chronograms.
  const rateOf = (position) => Math.round(Math.pow(1000, position / 100));
  const RateDefault = 33;

  // The chrono of the laboratory, for buildWorld: two threads and the GIL, as every figure of the
  // engine; the flow, the tick and the delivery set before the origin; start at 1 ms, from the code.
  function chronoOf(settings) {
    return {
      options: { threaded: true, gil: true, dt: settings.dt / 1000, stepCost: settings.cost * ms, ...LabCosts },
      settings: { tick: settings.tick, delivery: settings.delivery, policy: Defaults.policy, speed: settings.speed },
      actions: [[1, "démarrer", (engine) => engine.start()]],
    };
  }

  // A laboratory: its world and the two logs of the view. The view's slot and its paint event are
  // wrapped, not changed: each one logs what it receives or draws, then runs as before. The state 0,
  // delivered and drawn while the world was built, starts both logs.
  function createLab(settings) {
    const w = intro().buildWorld(M, chronoOf(settings), true);
    const lab = { w, settings: { ...settings }, origin: w.startedAt, deliveries: [], paints: [] };
    const view = w.view;
    const showSnapshot = view.showSnapshot.bind(view);
    const paint = view.paint.bind(view);
    view.showSnapshot = function* (snapshot) {
      lab.deliveries.push({ at: w.now, step: snapshot.stepCount, height: snapshot.state.height });
      yield* showSnapshot(snapshot);
    };
    view.paint = function* () {
      const start = w.now;
      const snapshot = view.received;
      yield* paint();
      lab.paints.push({ start, end: w.now, step: snapshot ? snapshot.stepCount : null, height: snapshot ? snapshot.state.height : null });
    };
    const received = w.facade.lastSnapshot;
    if (received) lab.deliveries.push({ at: 0, step: received.stepCount, height: received.state.height });
    const painted = view.painted;
    if (painted) lab.paints.push({ start: 0, end: 0, step: painted.stepCount, height: painted.state.height });
    return lab;
  }

  // Advances the laboratory to `time`, then forgets what left the widest view; each log keeps its
  // last entry before that, which the balls and the screen still show.
  function advanceLab(lab, time) {
    const w = lab.w;
    intro().advance(w, time);
    // Started once, started for good: a pause before the first step stops an engine that has started.
    if (!lab.started) lab.started = w.runStateLog.some((e) => e.runState === M.RunState.Running);
    const before = w.now - HorizonUs;
    const states = w.runStateLog.slice(-20);
    w.prune(before);
    w.runStateLog = states;
    const trim = (list, key) => {
      let i = 0;
      while (i < list.length - 1 && list[i + 1][key] < before) i += 1;
      if (i > 0) list.splice(0, i);
    };
    trim(lab.deliveries, "at");
    trim(lab.paints, "end");
  }

  // A command of the reader, as a click on the control panel: handled by the thread of the
  // interface, which calls the engine; the engine applies it on the next turn of the thread it targets.
  const Commands = {
    start: ["clic : démarrer", (engine) => engine.start()],
    pause: ["clic : pause", (engine) => engine.pause()],
    speed: (v) => [`clic : vitesse ×${fr(v)}`, (engine) => engine.setSpeed(v)],
    tick: (v) => [`clic : tic ${v} ms`, (engine) => engine.setTickPeriod(v)],
    delivery: (v) => [`clic : livraison ${v} ms`, (engine) => engine.setDeliveryPeriod(v)],
  };
  function send(lab, command) {
    const [label, action] = command;
    lab.w.user(label, action, "user");
  }

  // ====== The model of the screen ======

  // An ideal screen (doc 01, §3.4): a refresh every 1000 / hz ms, from the origin of the world
  // (phase 0); at each refresh, the visible image becomes the last one whose drawing has ended. The
  // composition of the system and the vertical synchronisation are out of Qt as the engine uses it,
  // and out of the engine: nothing of them is modelled. `paints`, sorted by their end (the log of the
  // laboratory): { end, step, height }. Returns the refreshes from `from` to `to`, each with its
  // visible image, and whether that image was already the previous one (repeat).
  function screenModel(paints, hz, from, to) {
    const period = (1000 / hz) * ms;
    const out = [];
    let k = Math.max(0, Math.ceil(from / period) - 1);
    let j = 0;
    let visible = null;
    let previous;
    for (; k * period <= to; k += 1) {
      const at = k * period;
      while (j < paints.length && paints[j].end <= at) {
        visible = paints[j];
        j += 1;
      }
      const step = visible ? visible.step : null;
      if (at >= from) out.push({ at, step, height: visible ? visible.height : null, paint: visible, repeat: previous !== undefined && previous === step });
      previous = step;
    }
    return out;
  }

  // The image the screen shows at `time`: that of the last refresh at or before it.
  function shownAt(paints, hz, time) {
    const period = (1000 / hz) * ms;
    const at = Math.floor(time / period) * period;
    let visible = null;
    for (const p of paints) {
      if (p.end > at) break;
      visible = p;
    }
    return visible;
  }

  // ====== The model of the rails ======

  // The marks of the four rails between `from` and `to` (microseconds of the model), read from the
  // traces of the world and the logs of the laboratory:
  //   ticks, the triangles of the timer of the engine thread (its fires);
  //   groups, per tick: its steps, one block each (the pieces of a step cut by the GIL joined), or a
  //     single block above MaxStepBlocks, and its label (the steps done, the steps owed);
  //   deliveries, the thin blocks of reception: each snapshot delivered to the interface
  //     (snapshotReady), its step;
  //   paints, the hatched blocks: the pieces of each paintEvent();
  //   screen, the comb: each refresh and the number of the step of its visible image.
  function railsModel(lab, hz, from, to) {
    const w = lab.w;
    const now = w.now;
    const ticks = w.timerFires.filter((f) => f.th === "engine" && f.name === "runTick" && f.at >= from && f.at <= to).map((f) => ({ at: f.at }));
    const byStep = new Map();
    for (const b of w.blocks) {
      if (b.th !== "engine" || b.kind !== "step" || b.detail === null) continue;
      const end = Math.min(b.end === null ? now : b.end, now);
      if (b.start > now) continue;
      const s = byStep.get(b.detail);
      if (s) {
        s.start = Math.min(s.start, b.start);
        s.end = Math.max(s.end, end);
      } else {
        byStep.set(b.detail, { step: b.detail, start: b.start, end });
      }
    }
    const steps = [...byStep.values()].sort((a, b) => a.start - b.start);
    // The ticks that ran: those logged, then the one running, not logged yet.
    const logged = w.tickLog.map((t) => ({ at: t.at, end: t.end, done: t.done, owed: t.owed, lagging: t.lagging, mode: t.mode }));
    const last = w.worker.lastTick;
    if (last && last.end === undefined && last.at <= now) logged.push({ at: last.at, end: null, done: null, owed: last.owed, lagging: false, mode: last.mode });
    const groups = [];
    let k = 0;
    for (const tick of logged) {
      const end = tick.end === null ? now : tick.end;
      while (k < steps.length && steps[k].start < tick.at) k += 1;
      const own = [];
      while (k < steps.length && steps[k].start <= end) own.push(steps[k++]);
      if (end < from || tick.at > to) continue;
      const done = tick.done === null ? own.length : tick.done;
      const blocks = own.length > MaxStepBlocks
        ? [{ start: own[0].start, end: own[own.length - 1].end, step: own[own.length - 1].step, count: own.length }]
        : own.map((s) => ({ ...s, count: 1 }));
      groups.push({ at: tick.at, end, done, owed: tick.owed, lagging: tick.lagging, mode: tick.mode, running: tick.end === null, steps: own, blocks });
    }
    const deliveries = lab.deliveries.filter((d) => d.at >= from && d.at <= to);
    const paints = w.blocks.filter((b) => b.th === "gui" && b.kind === "paint" && b.start <= to && (b.end === null ? now : b.end) >= from)
      .map((b) => ({ start: b.start, end: Math.min(b.end === null ? now : b.end, now), step: b.detail, first: b.first }));
    const screen = screenModel(lab.paints, hz, from, to);
    return { ticks, groups, deliveries, paints, screen };
  }

  // The label of a tick: the steps it did, and those it owed when it could not do them all. A tick
  // not finished yet says so: its count is that of the steps begun so far, not of the tick (T-366).
  const tickLabel = (group) => (group.running ? `${group.done} pas, en cours`
    : group.lagging ? `${group.done} pas sur ${group.owed} dus` : `${group.done} pas`);

  // Under this median spacing between two ticks, in px, their triangles merge (the period 0, a short
  // tick on a wide view): one triangle every 12 px at least, and one label for all (doc 59, n° 7).
  const DenseTicks = 8;
  // The short label of a tick, when the long one does not fit before the next triangle: its steps,
  // or, late, the steps done over the steps owed; not finished yet, its steps so far and « … ».
  const shortTickLabel = (group) => (group.running ? `${group.done}…`
    : group.lagging ? `${group.done}/${group.owed}` : String(group.done));
  // The label of the ticks of a dense view: the range of the steps they did.
  function denseLabel(groups) {
    const done = [...new Set(groups.filter((g) => !g.running).map((g) => g.done))].sort((a, b) => a - b);
    if (!done.length) return "";
    const range = done.length === 1 ? `${done[0]}` : done.length === 2 ? `${done[0]} ou ${done[1]}` : `${done[0]} à ${done[done.length - 1]}`;
    return `${range} pas par tic${groups.some((g) => g.lagging) ? ", en retard" : ""}`;
  }
  // The marks of the rail of the ticks, in px (`x` maps a time of the model to px, `measure` gives
  // the width of a text): the triangles to draw, and the labels { text, x, ground }. A label starts
  // 7 px right of its triangle and ends 7 px before the next one: in full, else short, else left
  // out; it never covers a triangle (doc 59, n° 1 and 7). Dense: one label for all at the left, on
  // the ground of the rail, and the triangles after it.
  function tickMarks(model, x, width, measure) {
    const ticks = model.ticks.map((t) => x(t.at));
    const gaps = ticks.slice(1).map((px, i) => px - ticks[i]).sort((a, b) => a - b);
    if (gaps.length && gaps[Math.floor(gaps.length / 2)] < DenseTicks) {
      const text = denseLabel(model.groups);
      const after = text ? 4 + measure(text) + 8 : 2;
      const triangles = [];
      for (const px of ticks) {
        if (px < after || (triangles.length && px - triangles[triangles.length - 1] < 12)) continue;
        triangles.push(px);
      }
      return { triangles, labels: text ? [{ text, x: 4, ground: true }] : [], dense: true };
    }
    const groups = model.groups.filter((group) => !(group.running && group.steps.length === 0));
    const labels = [];
    groups.forEach((group, i) => {
      const tick = x(group.at);
      if (tick < 0) return;
      const start = tick + 7;
      const end = i + 1 < groups.length ? x(groups[i + 1].at) - 7 : width - 2;
      const text = [tickLabel(group), shortTickLabel(group)].find((t) => start + measure(t) <= end);
      if (text) labels.push({ text, x: start, ground: false });
    });
    return { triangles: ticks, labels, dense: false };
  }

  // The places of the numbers of a rail, from left to right: { text, centre, last } (`measure` gives
  // the width of a text). Each one is centred on its place, unless it would pass the right edge: the
  // most recent one is then written against it, « maintenant », and an older one that it would cover
  // is left out (doc 59, n° 2). Two numbers keep `minGap` px between them. The right edge is
  // NumberEdge px inside the canvas: the ground of a number (2 px past its text) never hides the
  // frame of its rail, so a number written against the edge never looks cut (T-366: the « 0 »
  // delivered and that of the screen, just after the reset, on the view of 250 ms).
  function placeNumbers(items, width, minGap, measure) {
    const placed = [];
    const edge = width - NumberEdge;
    for (const item of items) {
      const tw = measure(item.text);
      let centre = item.centre;
      if (centre + tw / 2 > edge) {
        if (!item.last) continue;
        centre = edge - tw / 2;
      }
      if (centre - tw / 2 < 1) continue;
      const left = centre - tw / 2;
      if (item.last) while (placed.length && placed[placed.length - 1].right + minGap > left) placed.pop();
      if (placed.length && placed[placed.length - 1].right + minGap > left) continue;
      placed.push({ ...item, centre, right: centre + tw / 2 });
    }
    return placed;
  }

  // The numbers of the screen, before placeNumbers: one per refresh whose image has a step, centred
  // between its tooth and the next one (`x` maps a time of the model to px; `measure(text, repeat)`
  // gives the width of a number, in the weight of a repeat or of a new one). A segment too narrow
  // for its number is left out, except the most recent, always written (against the right edge).
  function screenNumbers(refreshes, x, width, measure) {
    const segments = [];
    refreshes.forEach((r, i) => {
      if (r.step === null) return;
      const left = Math.max(x(r.at), 0);
      const next = i + 1 < refreshes.length ? x(refreshes[i + 1].at) : width;
      const last = i === refreshes.length - 1;
      const tw = measure(String(r.step), r.repeat);
      if (!last && next - left < Math.max(14, tw + 4)) return;
      segments.push({ text: String(r.step), centre: (left + next) / 2, repeat: r.repeat, last });
    });
    return segments;
  }

  // ====== The balls, the measures, the sentence of the moment ======

  // The same ball three times: computed (the state of the simulation, at each step), delivered (the
  // snapshot the interface received last), shown (the image the screen shows). Its height, its step.
  function ballsOf(lab, hz) {
    const w = lab.w;
    const delivered = w.facade.lastSnapshot;
    const shown = shownAt(lab.paints, hz, w.now);
    return {
      computed: { step: w.worker.stepCount, height: w.simulation.height },
      delivered: delivered ? { step: delivered.stepCount, height: delivered.state.height } : null,
      shown: shown && shown.step !== null ? { step: shown.step, height: shown.height } : null,
    };
  }

  // The measures of the moment, as the control panel shows them: the real time since the origin, the
  // simulated time, the effective speed (stepsPerSecond × dt of the last snapshot, over the last
  // complete window of 0.5 s; null before), the rates of the steps, of the snapshots and of the images.
  function measuresOf(lab) {
    const w = lab.w;
    const snapshot = w.facade.lastSnapshot;
    const balls = ballsOf(lab, lab.settings.hz);
    return {
      real: (w.now - lab.origin) / 1e6,
      simulated: w.worker.time,
      running: w.facade.runState === M.RunState.Running,
      // Not started yet: at the origin, after a reset, before the command start of the code (1 ms).
      // A pause before the first step leaves an engine stopped, not one never started (review, T-365).
      started: Boolean(lab.started) || w.facade.runState === M.RunState.Running || w.worker.stepCount > 0,
      lagging: Boolean(snapshot && snapshot.lagging),
      effective: snapshot && snapshot.stepsPerSecond > 0 ? snapshot.stepsPerSecond * snapshot.dt : null,
      steps: snapshot ? snapshot.stepsPerSecond : 0,
      snapshots: w.facade.deliveryMeter.rate,
      frames: w.view.frameMeter.rate,
      gap: balls.shown ? balls.computed.step - balls.shown.step : null,
      done: w.tickLog.length ? w.tickLog[w.tickLog.length - 1].done : null,
      owed: w.tickLog.length ? w.tickLog[w.tickLog.length - 1].owed : null,
    };
  }

  // The interval between two deliveries, in ms, expected from the settings: a delivery waits for a new step
  // (pulled flow), so at most one per new step; a step comes every tick, or every 1/x ticks when a
  // tick is worth less than a step (x), or one after the other at the period 0.
  function deliveryInterval(settings) {
    const x = settings.speed * settings.tick / settings.dt;
    const newStep = settings.tick === 0 ? settings.cost : settings.tick / Math.min(1, Math.max(x, 1e-9));
    return Math.max(settings.delivery, newStep);
  }

  // The sentence of the moment (doc 01, §5.5), three sentences at most, fifteen words each at most
  // (a word holds a letter: numbers do not count). In order: the steps a tick is worth; the deliveries
  // against the refreshes; the late engine, or the gap between the ball computed and the ball shown.
  function sentence(settings, measures = {}) {
    const out = [];
    const paused = measures.running === false;
    const known = (v) => v !== null && v !== undefined;
    if (paused && measures.started === false) {
      return "Le moteur n'a pas encore démarré : le code appelle start() à 1 ms.";
    }
    if (paused) {
      out.push("Moteur arrêté par la pause : aucun tic, donc aucun pas. La dernière image, celle de la pause, reste à l'écran.");
    } else if (settings.tick === 0) {
      out.push("Tic au plus vite : un pas par tic, sans tenir compte de la vitesse.");
    } else if (measures.lagging && known(measures.done) && known(measures.owed)) {
      // Late: a tick runs past its period (it checks the time after each step), so the next one owes
      // the steps of an interval longer than the period, more than the nominal number (doc 58, n° 5).
      const done = measures.done === 1 ? "1 fait" : `${measures.done} faits`;
      out.push(`En retard, un tic de ${settings.tick} ms déborde sa période : ${measures.owed} pas dus, ${done}.`);
    } else {
      const x = settings.speed * settings.tick / settings.dt;
      const head = `À ×${fr(settings.speed)}, un tic de ${settings.tick} ms vaut ${fr(x)} pas de ${fr(settings.dt)} ms`;
      const whole = Math.abs(x - Math.round(x)) < 1e-9;
      // Less than a step: the remainder accumulates, and about one tick in 1/x makes a step (doc 58, n° 1).
      if (x < 1) out.push(`${head} : un pas tous les ${fr(1 / x, 0)} tics environ.`);
      else out.push(whole ? `${head} : ${Math.round(x)} pas par tic.` : `${head} : ${Math.floor(x)} ou ${Math.floor(x) + 1} pas.`);
    }
    if (!paused) {
      const refresh = 1000 / settings.hz;
      // Late, the ticks last longer than their period, and the deliveries that wait for them space
      // out; at the period 0, the deliveries follow one another as fast as the threads allow: the
      // interval measured then, once there is one.
      const measured = (measures.lagging || settings.delivery === 0) && measures.snapshots > 0;
      const interval = measured ? 1000 / measures.snapshots : deliveryInterval(settings);
      const ratio = refresh / interval;
      const screen = `écran à ${settings.hz} Hz`;
      if (ratio >= 1.5) out.push(`Environ ${Math.round(ratio)} livraisons par rafraîchissement : une seule image s'affiche.`);
      else if (ratio >= 0.75) out.push(`Livraison toutes les ${fr(interval, 1)} ms, ${screen} : une image neuve presque à chaque rafraîchissement.`);
      else out.push(`Livraison toutes les ${fr(interval, 1)} ms, ${screen} : la même image reste ${Math.round(1 / ratio)} rafraîchissements.`);
    }
    if (measures.lagging && !paused) {
      out.push(measures.effective
        ? `Demandé ×${fr(settings.speed)}, mesuré ×${fr(measures.effective, 1)} : les pas abandonnés ne sont jamais rattrapés.`
        : "En retard : les pas abandonnés ne sont jamais rattrapés.");
    } else if (measures.gap !== null && measures.gap !== undefined) {
      out.push(measures.gap > 0 ? `La balle calculée a fait ${measures.gap} pas de plus que la balle affichée.`
        : "La balle affichée montre le dernier pas calculé.");
    }
    return out.join(" ");
  }

  // ====== The skeleton of the section ======

  // The section, as HTML. `markup` renders the tooltips of the words ({term}); without it (under
  // node), they stay as their words.
  const plain = (text) => text.replace(/\{([^{}|]+)(?:\|[^{}]+)?\}/g, "$1");
  const Lead = "Le moteur calcule et livre ses {instantanés|instantané} ; l'interface dessine ; l'écran affiche. Chacun a sa cadence. Les curseurs les règlent ; la figure montre leur effet, ensemble, sur la même balle.";
  const Note = "Le {flux} est tiré, celui d'un moteur neuf. L'écran est un modèle idéal. L'animation est ralentie : par défaut, une seconde à l'écran montre 10 ms de temps réel.";

  function sliderHtml(s, markup) {
    return `<div class="ctl-range t-slider" data-slider="${s.key}" title="${esc(s.tip)}">`
      + `<span class="ctl-name">${markup(s.name)}</span>`
      + `<input type="range" min="0" max="${s.values.length - 1}" step="1" value="0" aria-label="${esc(s.aria)}">`
      + `<span class="ctl-value" aria-hidden="true"></span></div>`;
  }

  function groupHtml(key, head, tip, body, tail = "") {
    return `<div class="ctl-group t-group" data-group="${key}" role="group" aria-label="${esc(head)}" title="${esc(tip)}">`
      + `<div class="ctl-head" aria-hidden="true">${head}</div>${body}${tail}</div>`;
  }

  const resetHtml = (key, tip) => `<button type="button" class="icon-btn ctl-reset ctl-tail" data-reset="${key}" data-icon="reset" title="${esc(tip)}" aria-label="${esc(tip)}"></button>`;

  function panelHtml(markup) {
    const groups = Groups.map((g) => groupHtml(g.key, g.head, g.tip,
      `<div class="ctl-row">${Sliders.filter((s) => s.group === g.key).map((s) => sliderHtml(s, markup)).join("")}</div>`,
      resetHtml(g.key, `${g.head} : revenir aux réglages de la situation 1`)));
    const commands = groupHtml("commands", "Commandes", "Les commandes du moteur, comme sur le panneau de commande.",
      `<div class="ctl-row"><span class="fig-items seg"><button type="button" class="btn small" data-command="start">Démarrer</button>`
      + `<button type="button" class="btn small" data-command="pause">Pause</button></span><span class="t-state fig-hint" aria-live="polite"></span></div>`);
    const animation = groupHtml("animation", "Animation", "L'animation de la figure, pas le moteur. La remise à zéro, elle, recommence aussi le moteur.",
      `<div class="ctl-row"><button type="button" class="icon-btn" data-anim="pause"></button>`
      + `<button type="button" class="icon-btn" data-anim="step" data-icon="stepForward"><span class="ctl-word">1 ms</span></button>`
      + `<label class="ctl-range" title="Ralenti : le temps réel du modèle montré en une seconde à l'écran"><span class="ctl-icon" data-icon="gauge"></span>`
      + `<input type="range" min="0" max="100" step="1" value="${RateDefault}" data-anim="rate" aria-label="Ralenti de l'animation"><span class="ctl-value"></span></label>`
      + `<label class="ctl-range" title="Échelle du temps : la durée visible sur les rails"><span class="ctl-icon" data-icon="zoomOut"></span>`
      + `<input type="range" min="0" max="${Spans.length - 1}" step="1" value="${spanPosition(SpanDefault)}" data-anim="span" aria-label="Échelle du temps"><span class="ctl-icon" data-icon="zoomIn"></span><span class="ctl-value"></span></label></div>`,
      `<button type="button" class="icon-btn ctl-reset ctl-tail" data-anim="reset" data-icon="reset" title="${esc(ResetTip)}" aria-label="${esc(ResetTip)}"></button>`);
    return `<div class="fig-panel v-barre t-panel" role="group" aria-label="Réglages du laboratoire">${groups.join("")}${commands}${animation}</div>`;
  }

  function ballsHtml(markup) {
    const ball = (key, name, tip) => `<figure class="t-ball t-ball-${key}" title="${esc(tip)}"><div class="t-ball-frame"><span class="t-ball-dot"></span></div>`
      + `<figcaption><span class="t-ball-name">${name}</span><span class="t-ball-step" data-ball="${key}"></span></figcaption></figure>`;
    return `<div class="t-balls" role="group" aria-label="La même balle, trois fois">`
      + ball("computed", "calculée", "L'état de la simulation, dans le fil du moteur : il change à chaque pas.")
      + ball("delivered", "livrée", "Le dernier instantané reçu par l'interface : il change à chaque livraison.")
      + ball("shown", "affichée", "L'image que montre l'écran : elle change à un rafraîchissement, après un dessin.")
      + `</div>`
      + `<dl class="t-counters">`
      + `<div><dt>${markup("{temps réel}")}</dt><dd data-measure="real"></dd></div>`
      + `<div><dt>${markup("{temps simulé}")}</dt><dd data-measure="simulated"></dd></div>`
      + `<div><dt>${markup("{vitesse effective|vitesse effective}")}</dt><dd data-measure="effective"></dd></div>`
      + `<div class="t-rates" title="Mesurées sur une fenêtre de 0,5 s, comme sur le panneau de commande : un tiret tant que la première fenêtre n'est pas complète."><dt>cadences</dt><dd data-measure="rates"></dd></div>`
      + `<div class="t-lagging" hidden><dt class="t-sr">état</dt><dd><span aria-hidden="true">⚠</span> en retard</dd></div>`
      + `</dl>`;
  }

  // The legend: one entry per rail, its pictogram drawn by the functions of the canvas (Draw), then
  // two notes on what the laboratory leaves out.
  const LegendEntries = [
    ["tick", "tic, et les pas qu'il fait ; à droite du triangle, leur nombre, et en retard les pas faits sur les pas dus (4/41) ; « en cours » ou « … » tant que le tic n'est pas fini"],
    ["delivery", "instantané livré : sa réception par l'interface (<code>snapshotReady</code>), un bloc mince, avec le numéro de son pas"],
    ["paint", "image dessinée (<code>paintEvent()</code>)"],
    ["comb", "rafraîchissement de l'écran, et le numéro de pas de l'image visible, en gris s'il se répète : un modèle d'écran idéal, hors du moteur"],
  ];
  const LegendNotes = [
    "Flux tiré, le défaut du moteur. Les trois flux : parcours par couches, étapes 18 à 20.",
    "Ce qui relie deux rails (files, signaux, case, GIL) est dans les parcours.",
  ];
  function legendHtml() {
    const items = LegendEntries.map(([key, text]) => `<span class="item"><canvas class="t-glyph" data-glyph="${key}" aria-hidden="true"></canvas><span class="nm">${text}</span></span>`);
    return `<div class="legend t-legend"><div class="legend-col"><div class="legend-head">Les quatre rails</div>${items.join("")}</div>`
      + LegendNotes.map((n) => `<p class="legend-note">${n}</p>`).join("") + `</div>`;
  }

  // The situations, as cards (T-362): each one a button, its number, its title, its hook, and the
  // four rails of the situation in small (filled when the laboratory opens, situationVignettes).
  const SituationsLead = "Un clic règle les six curseurs et dit quoi regarder. Sous chaque titre, ses quatre rails en petit.";
  function situationsHtml() {
    const cards = Situations.map((s) => `<button type="button" class="t-card" data-situation="${s.n}" aria-pressed="false">`
      + `<span class="t-card-head"><span class="t-card-n">${s.n}</span><span class="t-card-title">${esc(s.title)}</span></span>`
      + `<span class="t-card-hook">${esc(nbsp(s.hook))}</span>`
      + `<span class="t-card-rails" data-vignette="${s.n}" aria-hidden="true"></span></button>`);
    return `<div class="t-situations" role="group" aria-labelledby="t-situations-title">`
      + `<div class="t-situations-head"><h2 class="t-h2" id="t-situations-title">Que se passe-t-il si…</h2>`
      + `<p class="t-situations-lead">${SituationsLead}</p></div>`
      + `<div class="t-cards">${cards.join("")}</div>`
      + `<div class="t-look-box"><p class="t-look"></p><p class="t-look-links"></p></div></div>`;
  }

  // The vignettes of the cards, once: drawn by home_figures.js (situationSvg) from the marks of each
  // situation, 150 ms of its rails. Computed when the laboratory first opens, not with the page.
  const CardSpan = 150;
  function situationVignettes() {
    const figures = need("HomeFigures", "./home_figures.js");
    if (!figures || !figures.situationSvg) return {};
    return Object.fromEntries(Situations.map((s) => [s.n, figures.situationSvg(vignetteMarks(240, CardSpan, s.n))]));
  }

  function furtherHtml() {
    const items = Further.map((f) => `<li><b>${f.text}</b> : ${f.links.map(linkHtml).filter(Boolean).join(" · ")}</li>`);
    return `<h2 class="t-h2">Pour approfondir</h2><ul class="t-further">${items.join("")}</ul>`;
  }

  function html(markup = plain) {
    return `<h1>Le laboratoire des cadences</h1>`
      + `<p class="home-lead">${markup(Lead)}</p>`
      + `<p class="home-note">${markup(Note)}</p>`
      + `<div class="t-lab">`
      + panelHtml(markup)
      + `<p class="t-rebuilt" role="status" hidden></p>`
      + `<div class="t-top">${ballsHtml(markup)}</div>`
      + `<canvas class="t-rails" role="img" aria-label="Les quatre rails sur l'axe du temps réel : les tics et leurs pas, les instantanés livrés, les images dessinées, l'écran."></canvas>`
      + `<p class="t-sentence" aria-live="polite"></p>`
      + situationsHtml()
      + legendHtml()
      + `</div>`
      + furtherHtml();
  }

  // ====== The vignette of the home screen ======

  // The four rails of a situation (situation 1 by default), in small (home_figures.js draws them):
  // `width` px for `visible` ms of real time, once the world has run 400 ms, the commands of its
  // `script` sent on the way. Marks in px from the left edge.
  function vignetteMarks(width = 360, visible = 100, n = 1) {
    if (!M || !intro()) return null;
    const situation = situationOf(n) || Situations[0];
    const settings = { ...Defaults, ...situation.settings };
    const lab = createLab(settings);
    for (const [at, command] of situation.script || []) {
      advanceLab(lab, lab.origin + at * ms);
      send(lab, Commands[command]);
    }
    advanceLab(lab, lab.origin + 400 * ms);
    const now = lab.w.now;
    const from = now - visible * ms;
    const x = (t) => Math.round(((t - from) / (visible * ms)) * width * 10) / 10;
    const rails = railsModel(lab, settings.hz, from, now);
    const blocks = [];
    for (const g of rails.groups) for (const b of g.blocks) blocks.push([x(Math.max(b.start, from)), x(b.end)]);
    const screen = rails.screen.map((r, i) => ({ x: x(r.at), next: x(i + 1 < rails.screen.length ? rails.screen[i + 1].at : now), step: r.step, repeat: r.repeat }));
    return {
      width,
      ticks: rails.ticks.map((t) => x(t.at)),
      steps: blocks.filter(([a, b]) => b > 0 && a < width),
      deliveries: rails.deliveries.map((d) => ({ x: x(d.at), step: d.step })),
      paints: rails.paints.filter((p) => p.end > from).map((p) => [x(Math.max(p.start, from)), x(p.end)]),
      screen,
    };
  }

  if (!browser) {
    return { Defaults, EngineDefaults, Sliders, Groups, Situations, Further, SpeedOff, LabCosts, MaxStepBlocks, Spans, HorizonUs,
             settingsOf, positionsOf, sameSettings, chronoOf, createLab, advanceLab, send, Commands, screenModel, shownAt, railsModel,
             tickLabel, shortTickLabel, denseLabel, tickMarks, DenseTicks, placeNumbers, NumberEdge, screenNumbers, rateOf, RateDefault, ballsOf, measuresOf,
             deliveryInterval, sentence, linkOf, linkHtml, situationOfHash, hashOf, html, legendHtml,
             LegendEntries, LegendNotes, Lead, Note, vignetteMarks, fr, situationOf, SituationsLead, situationVignettes, CardSpan,
             SpanDefault, SpanPhone, spanPosition, spanIndexAt, ResetTip };
  }

  // ====== In a browser: the controls, the loop, the drawing ======

  const $ = (selector) => (section ? section.querySelector(selector) : null);

  let section = null;
  let lab = null;
  let positions = positionsOf(Defaults);
  let chosen = 1;
  let spanIndex = SpanDefault;
  let vignettesDrawn = false;
  const live = { paused: false, rate: rateOf(RateDefault), last: null, raf: null };
  let said = { text: "", at: -Infinity, timer: null };
  let rebuiltTimer = null;

  const settingsNow = () => settingsOf(positions);
  const spanMs = () => Spans[spanIndex];

  // The marks of the rails, drawn the same way in the canvas and in the legend: the triangle of a
  // timer, the block of a step, the thin block of a reception and the hatched block of a drawing are
  // the chronograms' own (Mark). A snapshot delivered is the reception of the chronograms
  // (snapshotReady, its slot): a thin plain block in the blue of the reception, 3 px wide, as the
  // thin block of reception of the grammar; the ring keeps its one meaning, the delivery that
  // follows a setting (doc 22; doc 59, n° 5).
  const Draw = {
    tick: (g, c, px, tip) => intro().Mark.trigger(g, px, tip, "timer", c.engine),
    step: (g, c, x0, y, w, h) => intro().Mark.block(g, x0, y, w, h, "step", c, "engine"),
    delivery: (g, c, px, y, h) => intro().Mark.block(g, px, y, 3, h, "slot", c, "gui"),
    // A drawing lasts 2 ms, a few pixels: a contour of 1 px in its colour keeps it visible on its
    // rail, in both themes (doc 59, n° 6).
    paint: (g, c, x0, y, w, h) => {
      intro().Mark.block(g, x0, y, w, h, "paint", c, "gui");
      g.strokeStyle = c.gui;
      g.lineWidth = 1;
      g.strokeRect(x0 + 0.5, y + 0.5, Math.max(w - 1, 0.5), h - 1);
    },
    comb: (g, c, px, y0, y1) => {
      g.strokeStyle = c.annot;
      g.lineWidth = 1;
      g.beginPath();
      g.moveTo(Math.round(px) + 0.5, y0);
      g.lineTo(Math.round(px) + 0.5, y1);
      g.stroke();
    },
    // A text on a ground of its rail, so that no line of the scale crosses it (doc 59, n° 13); the
    // ground is 14 px high, so that a tooth of the comb still shows above and below it.
    label: (g, text, px, y, color, ground) => {
      const tw = g.measureText(text).width;
      const left = g.textAlign === "center" ? px - tw / 2 : g.textAlign === "right" ? px - tw : px;
      if (ground) {
        g.fillStyle = ground;
        g.fillRect(left - 2, y - 7, tw + 4, 14);
      }
      g.fillStyle = color;
      g.fillText(text, px, y);
    },
    // The number of a step: the data of a snapshot, in the teal of the box, legible on its ground;
    // repeated, in grey and in a lighter weight, so that the two differ by more than their hue
    // (doc 59, n° 14).
    number: (g, c, text, px, y, repeat, ground) => {
      g.font = repeat ? NumberFont : NewNumberFont;
      Draw.label(g, text, px, y, repeat ? c.muted : intro().legibleOn(c.box, ground, c.ink), ground);
    },
  };
  const Glyphs = {
    tick: (g, c, W, H) => {
      Draw.tick(g, c, 6, 8);
      Draw.step(g, c, 4, 10, 8, H - 11);
      Draw.step(g, c, 13, 10, 8, H - 11);
      Draw.step(g, c, 22, 10, 8, H - 11);
    },
    delivery: (g, c, W, H) => Draw.delivery(g, c, W / 2 - 1.5, 3, H - 6),
    paint: (g, c, W, H) => Draw.paint(g, c, 2, 4, W - 4, H - 8),
    comb: (g, c, W, H) => {
      Draw.comb(g, c, 2, 1, H - 1);
      Draw.comb(g, c, W - 3, 1, H - 1);
      g.textAlign = "center";
      g.textBaseline = "middle";
      Draw.number(g, c, "52", W / 2, H / 2 + 1, false, c.panel);
    },
  };
  function paintLegend() {
    const c = intro().palette();
    const ratio = window.devicePixelRatio || 1;
    for (const canvas of section.querySelectorAll("canvas.t-glyph")) {
      const W = 32;
      const H = 18;
      canvas.width = Math.round(W * ratio);
      canvas.height = Math.round(H * ratio);
      canvas.style.width = `${W}px`;
      canvas.style.height = `${H}px`;
      const g = canvas.getContext("2d");
      g.setTransform(ratio, 0, 0, ratio, 0, 0);
      g.clearRect(0, 0, W, H);
      Glyphs[canvas.dataset.glyph](g, c, W, H);
    }
  }

  // The rails: their title, their owner (the colour of their tab and ground), their height. The rail
  // of the ticks holds its triangles inside it, in a row of their own above the steps: the tab of its
  // title never hides one (doc 59, n° 1).
  const Rails = [
    { key: "steps", title: (s) => `Tics et pas · pas de temps ${fr(s.dt)} ms`, owner: "engine", h: 38 },
    { key: "deliveries", title: () => "Instantanés livrés", owner: "guiIn", h: 30 },
    { key: "paints", title: () => "Images dessinées", owner: "gui", h: 22 },
    { key: "screen", title: () => "Écran (modèle)", owner: null, h: 26 },
  ];
  const TitleRow = 17;
  const AxisRow = 36;
  const Font = "11px 'IBM Plex Mono', ui-monospace, monospace";
  const NumberFont = "400 11px 'IBM Plex Mono', ui-monospace, monospace";
  const NewNumberFont = "600 11px 'IBM Plex Mono', ui-monospace, monospace";
  const TitleFont = "600 11.5px 'IBM Plex Sans', system-ui, sans-serif";
  const axisStep = (pxPerMs) => [1, 2, 5, 10, 20, 50, 100, 200].find((s) => s * pxPerMs >= 56) || 500;

  function drawRails() {
    const canvas = $("canvas.t-rails");
    if (!canvas || !lab) return;
    const I = intro();
    const settings = lab.settings;
    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    if (!width) return;
    const height = Rails.reduce((sum, r) => sum + TitleRow + r.h, 0) + AxisRow;
    canvas.style.height = `${height}px`;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    const g = canvas.getContext("2d");
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
    const c = I.palette();
    const notch = I.contrast(c.panel, "#ffffff") > 7 ? 1.6 : 1;
    const owner = (rail) => (rail.owner ? c[rail.owner] : null);
    const ground = (rail, share) => (owner(rail) ? I.mixHex(owner(rail), c.panel, share * notch) : c.panel);
    g.fillStyle = c.panel;
    g.fillRect(0, 0, width, height);

    const w = lab.w;
    const now = w.now;
    const span = spanMs() * ms;
    const from = now - span;
    const x = (t) => width - ((now - t) / span) * width;
    const model = railsModel(lab, settings.hz, from, now);

    // The lanes, one under the other.
    const lanes = {};
    let y = 0;
    for (const rail of Rails) {
      y += TitleRow;
      lanes[rail.key] = { y, h: rail.h, rail, ground: ground(rail, 0.06) };
      y += rail.h;
    }
    for (const lane of Object.values(lanes)) {
      g.fillStyle = lane.ground;
      g.fillRect(0, lane.y, width, lane.h);
      g.strokeStyle = owner(lane.rail) ? I.mixHex(owner(lane.rail), c.panel, 0.3) : c.grid;
      g.strokeRect(0.5, lane.y + 0.5, width - 1, lane.h - 1);
    }

    // The axis: milliseconds of real time since the origin, a pale line across the lanes at each mark.
    const origin = lab.origin;
    const every = axisStep(width / (span / ms));
    const axisY = y + 14;
    g.font = Font;
    g.textBaseline = "middle";
    g.textAlign = "center";
    for (let t = Math.ceil((from - origin) / (every * ms)) * every; t * ms + origin <= now; t += every) {
      const px = Math.round(x(t * ms + origin)) + 0.5;
      g.strokeStyle = c.grid;
      for (const lane of Object.values(lanes)) {
        g.beginPath();
        g.moveTo(px, lane.y + 1);
        g.lineTo(px, lane.y + lane.h - 1);
        g.stroke();
      }
      if (t >= 0 && px > 20 && px < width - 24) {
        g.fillStyle = c.muted;
        g.fillText(`${t} ms`, px, axisY);
      }
    }
    g.strokeStyle = c.muted;
    g.beginPath();
    g.moveTo(0, y + 4.5);
    g.lineTo(width - 1, y + 4.5);
    g.stroke();
    g.textAlign = "right";
    g.fillStyle = c.ink;
    g.fillText("maintenant ↑", width - 2, axisY + 14);
    g.textAlign = "left";
    g.fillStyle = c.muted;
    g.fillText("axe du temps réel →", 2, axisY + 14);

    // Rail 1: the blocks of the steps; above them, inside the rail, a triangle at each tick and, at
    // its right, the number of its steps, before the next triangle (tickMarks).
    const steps = lanes.steps;
    const blockTop = steps.y + 14;
    const blockH = steps.h - 17;
    for (const group of model.groups) {
      for (const b of group.blocks) {
        const x0 = x(Math.max(b.start, from));
        const x1 = x(b.end);
        const wide = x1 - x0;
        Draw.step(g, c, x0, blockTop, Math.max(1, wide > 4 && b.count === 1 ? wide - 1 : wide), blockH);
      }
    }
    g.font = Font;
    g.textAlign = "left";
    g.textBaseline = "middle";
    const marks = tickMarks(model, x, width, (text) => g.measureText(text).width);
    for (const px of marks.triangles) Draw.tick(g, c, px, steps.y + 10);
    for (const label of marks.labels) Draw.label(g, label.text, label.x, steps.y + 6.5, c.ink, label.ground ? steps.ground : null);

    // Rail 2: a thin block of reception at each delivery; the number of its step under it.
    const deliveries = lanes.deliveries;
    for (const d of model.deliveries) Draw.delivery(g, c, x(d.at), deliveries.y + 3, 13);
    g.textAlign = "center";
    g.font = NewNumberFont;
    const numbers = model.deliveries.map((d, i) => ({ text: String(d.step), centre: x(d.at) + 1.5, last: i === model.deliveries.length - 1 }));
    for (const n of placeNumbers(numbers, width, 4, (t) => g.measureText(t).width)) Draw.number(g, c, n.text, n.centre, deliveries.y + 22, false, deliveries.ground);

    // Rail 3: a hatched block per drawing, of its duration, 4 px at least.
    const paints = lanes.paints;
    for (const p of model.paints) {
      const x0 = x(Math.max(p.start, from));
      Draw.paint(g, c, x0, paints.y + 4, Math.max(4, x(p.end) - x0), paints.h - 8);
    }

    // Rail 4: the comb of the refreshes; between two teeth, the step of the visible image. The most
    // recent one is always written, against the right edge if its segment is too narrow.
    // From the refresh before the left edge: on a close view (15 ms, less than a refresh), the image
    // the screen shows at the left edge keeps its number (T-360).
    const screen = lanes.screen;
    const refreshes = screenModel(lab.paints, settings.hz, from - (1000 / settings.hz) * ms, now);
    for (const r of refreshes) if (r.at >= from) Draw.comb(g, c, x(r.at), screen.y + 2, screen.y + screen.h - 2);
    const segments = screenNumbers(refreshes, x, width, (text, repeat) => {
      g.font = repeat ? NumberFont : NewNumberFont;
      return g.measureText(text).width;
    });
    g.font = NewNumberFont;
    for (const n of placeNumbers(segments, width, 4, (t) => g.measureText(t).width)) Draw.number(g, c, n.text, n.centre, screen.y + screen.h / 2 + 0.5, n.repeat, screen.ground);

    // The titles, last: a tab tinted in the colour of the owner, in the row above its rail.
    g.font = TitleFont;
    g.textAlign = "left";
    g.textBaseline = "middle";
    for (const lane of Object.values(lanes)) {
      const title = lane.rail.title(settings);
      const tw = g.measureText(title).width;
      const tab = ground(lane.rail, 0.16);
      g.fillStyle = tab;
      g.fillRect(0, lane.y - 15, tw + 12, 16);
      g.strokeStyle = owner(lane.rail) ? I.mixHex(owner(lane.rail), c.panel, 0.3) : c.grid;
      g.beginPath();
      g.moveTo(0.5, lane.y + 1);
      g.lineTo(0.5, lane.y - 14.5);
      g.lineTo(tw + 11.5, lane.y - 14.5);
      g.lineTo(tw + 11.5, lane.y + 0.5);
      g.stroke();
      g.fillStyle = I.legibleOn(owner(lane.rail) || c.ink, tab, c.ink);
      g.fillText(title, 6, lane.y - 7);
    }
  }

  // The balls, the counters, the commands and the sentence.
  // Height 0 to 1.1 from the bottom of the frame to its top, as a share of the frame.
  const share = (ball) => (ball ? Math.max(0, Math.min(1.1, ball.height)) / 1.1 : 0);
  function showBalls() {
    const balls = ballsOf(lab, lab.settings.hz);
    // The height of the computed ball, a dotted line in the two other frames: the gap between the
    // three balls becomes a distance (doc 59, n° 12).
    const row = $(".t-balls");
    if (row) row.style.setProperty("--t-computed", share(balls.computed).toFixed(4));
    for (const key of ["computed", "delivered", "shown"]) {
      const ball = balls[key];
      const figure = $(`.t-ball-${key}`);
      if (!figure) continue;
      const dot = figure.querySelector(".t-ball-dot");
      const h = share(ball);
      dot.style.bottom = `calc((100% - var(--t-ball)) * ${h.toFixed(4)})`;
      dot.style.visibility = ball ? "visible" : "hidden";
      figure.querySelector(".t-ball-step").textContent = ball ? `pas ${ball.step}` : "—";
    }
  }

  function showMeasures(m) {
    const set = (key, text) => {
      const element = $(`[data-measure="${key}"]`);
      if (element && element.textContent !== text) element.textContent = text;
    };
    set("real", `${m.real.toFixed(3).replace(".", ",")} s`);
    set("simulated", `${m.simulated.toFixed(3).replace(".", ",")} s`);
    set("effective", m.effective === null ? "—" : `×${m.effective.toFixed(2).replace(".", ",")}`);
    // Stopped, nothing new: a dash for the three rates (doc 59, n° 19). Each rate on one line
    // (doc 59, n° 16).
    const rate = (v) => (m.running && v > 0 ? String(Math.round(v)) : "—");
    const rates = $('[data-measure="rates"]');
    const pieces = [`${rate(m.steps)} pas/s`, `${rate(m.snapshots)} instantanés/s`, `${rate(m.frames)} images/s`];
    if (rates && rates.textContent !== pieces.join(" · ")) rates.innerHTML = pieces.map((t) => `<span>${t}</span>`).join(" · ");
    const lagging = $(".t-lagging");
    if (lagging) lagging.hidden = !m.lagging;
    const running = m.running;
    const start = $('[data-command="start"]');
    const pause = $('[data-command="pause"]');
    if (start) start.disabled = running;
    if (pause) pause.disabled = !running;
    // The state of the engine in the colour of its state, as in the chronograms (doc 22; doc 59, n° 18).
    const state = $(".t-state");
    const word = running ? "En marche" : "Arrêté";
    if (state && state.textContent !== word) {
      state.textContent = word;
      state.dataset.state = running ? "run" : "stop";
    }
  }

  // The sentence of the moment: at most one change per second, for a screen reader (aria-live).
  function saySentence(m, force = false) {
    const text = sentence(lab.settings, m);
    const element = $(".t-sentence");
    if (!element || text === said.text) return;
    const nowMs = performance.now();
    const wait = said.at + 1000 - nowMs;
    if (wait > 0 && !force) {
      if (said.timer === null) said.timer = setTimeout(() => { said.timer = null; saySentence(measuresOf(lab)); }, wait);
      return;
    }
    said.text = text;
    said.at = nowMs;
    element.textContent = nbsp(text);
  }

  function render() {
    if (!lab) return;
    drawRails();
    showBalls();
    const m = measuresOf(lab);
    showMeasures(m);
    saySentence(m);
  }

  // The values written beside the sliders, the speed greyed at the period 0, the situation pressed.
  function showSliders() {
    const settings = settingsNow();
    for (const s of Sliders) {
      const box = $(`[data-slider="${s.key}"]`);
      if (!box) continue;
      const input = box.querySelector("input");
      input.value = String(positions[s.key]);
      box.querySelector(".ctl-value").textContent = s.label(settings[s.key]);
      input.setAttribute("aria-valuetext", s.label(settings[s.key]));
    }
    const speed = $('[data-slider="speed"]');
    const off = settings.tick === 0;
    speed.querySelector("input").disabled = off;
    speed.classList.toggle("is-off", off);
    speed.title = off ? SpeedOff : sliderOf("speed").tip;
    for (const g of Groups) {
      const reset = $(`[data-reset="${g.key}"]`);
      if (reset) reset.disabled = Sliders.filter((s) => s.group === g.key).every((s) => settings[s.key] === Defaults[s.key]);
    }
    // The situation chosen stays pressed while the sliders keep its settings: situation 9 shares those
    // of situation 2. Otherwise, the first situation with these settings, or none.
    const current = situationOf(chosen);
    const match = current && sameSettings(current.settings, settings) ? current : Situations.find((s) => sameSettings(s.settings, settings));
    chosen = match ? match.n : null;
    for (const b of section.querySelectorAll("[data-situation]")) b.setAttribute("aria-pressed", String(Number(b.dataset.situation) === chosen));
    const look = $(".t-look");
    const links = $(".t-look-links");
    if (match) {
      look.innerHTML = `<b>À regarder.</b> ${nbsp(esc(match.look))}`;
      links.innerHTML = `<span class="t-links-head">Pour comprendre :</span> ${match.links.map(linkHtml).filter(Boolean).join(" ")}`;
    } else {
      look.innerHTML = "<b>Réglages libres.</b> La phrase sous la figure décrit ce qui se passe.";
      links.innerHTML = "";
    }
    try {
      history.replaceState(null, "", hashOf(chosen));
    } catch (error) {
      // The hash is a convenience.
    }
  }

  // A new world with the settings of the sliders. It opens a little later than its origin: its rails
  // already full, its measures already made (a window of 0.5 s).
  const Opening = 700;
  // The notices under the panel: they stay 6 s (doc 59, n° 27).
  const RebuiltNote = "Nouvelle simulation du laboratoire : il repart de zéro à chaque changement du pas de temps ou du coût d'un pas.";
  const FrozenNote = "Animation figée : « Reprendre » ou « + 1 ms » montre l'effet de la commande.";
  function say(text) {
    const note = $(".t-rebuilt");
    if (!note) return;
    note.textContent = text;
    note.hidden = false;
    clearTimeout(rebuiltTimer);
    rebuiltTimer = setTimeout(() => { note.hidden = true; }, 6000);
  }
  function resetLab() {
    lab = createLab(settingsNow());
    advanceLab(lab, lab.origin);
  }
  // The vignettes of the cards, at the first opening of the laboratory.
  function drawVignettes() {
    if (vignettesDrawn) return;
    vignettesDrawn = true;
    const svgs = situationVignettes();
    for (const element of section.querySelectorAll("[data-vignette]")) element.innerHTML = svgs[element.dataset.vignette] || "";
  }
  function rebuild(announce) {
    lab = createLab(settingsNow());
    advanceLab(lab, lab.origin + Math.max(Opening, spanMs()) * ms);
    if (announce) say(RebuiltNote);
  }

  // Applies the settings of the sliders: dt and the cost rebuild the world; the speed, the tick and
  // the delivery are commands, as on the control panel; the screen is the model's own.
  function apply(previous, announce = true) {
    const next = settingsNow();
    if (!lab || next.dt !== previous.dt || next.cost !== previous.cost) {
      rebuild(Boolean(lab) && announce);
    } else {
      if (next.speed !== previous.speed) send(lab, Commands.speed(next.speed));
      if (next.tick !== previous.tick) send(lab, Commands.tick(next.tick));
      if (next.delivery !== previous.delivery) send(lab, Commands.delivery(next.delivery));
      lab.settings = { ...next };
    }
    showSliders();
    render();
  }

  function choose(n, fresh = false) {
    const situation = situationOf(n) || Situations[0];
    chosen = situation.n;
    const previous = lab ? { ...lab.settings } : null;
    positions = positionsOf({ ...Defaults, ...situation.settings });
    if (fresh || !previous) {
      rebuild(false);
      showSliders();
      render();
      return;
    }
    apply(previous);
    // A situation describes a running engine.
    if (lab.w.facade.runState !== M.RunState.Running) send(lab, Commands.start);
    // On a phone, the balls and the rails are far above the buttons: brought into view, so that the
    // click has a visible effect (doc 59, n° 4).
    const top = $(".t-top");
    if (top && section.clientWidth < 640) top.scrollIntoView({ block: "start", behavior: intro().reducedMotion && intro().reducedMotion() ? "auto" : "smooth" });
  }

  function frame(time) {
    if (!section || section.hidden || !lab) {
      live.raf = null;
      return;
    }
    const elapsed = live.last === null ? 0 : Math.min(time - live.last, 100);
    live.last = time;
    if (!live.paused) advanceLab(lab, lab.w.now + elapsed * live.rate);
    render();
    live.raf = requestAnimationFrame(frame);
  }
  function startLoop() {
    live.last = null;
    if (live.raf !== null) cancelAnimationFrame(live.raf);
    live.raf = requestAnimationFrame(frame);
  }

  function showAnimation() {
    const I = intro();
    const pause = $('[data-anim="pause"]');
    const tip = live.paused ? "Reprendre l'animation" : "Figer l'animation";
    pause.innerHTML = (live.paused ? I.Icons.play : I.Icons.pause) + `<span class="ctl-word">${live.paused ? "Reprendre" : "Figer"}</span>`;
    pause.title = tip;
    pause.setAttribute("aria-label", tip);
    const step = $('[data-anim="step"]');
    step.disabled = !live.paused;
    const stepTip = live.paused ? "Avancer de 1 ms" : "Avancer de 1 ms : disponible quand l'animation est suspendue";
    step.title = stepTip;
    step.setAttribute("aria-label", stepTip);
    const rate = $('[data-anim="rate"]');
    rate.nextElementSibling.textContent = live.rate >= 1000 ? "temps réel" : `1 s à l'écran = ${live.rate} ms réelles`;
    const span = $('[data-anim="span"]');
    span.value = String(spanPosition(spanIndex));
    span.parentElement.querySelector(".ctl-value").innerHTML = `${spanMs()} ms<span class="ctl-word"> visibles</span>`;
  }

  // Opens the laboratory on situation n (1 by default): the sliders of that situation, a new world.
  function open(n = 1) {
    if (!section) return;
    const I = intro();
    I.showHome();
    if (I.hideMore) I.hideMore();
    document.getElementById("home").hidden = true;
    section.hidden = false;
    const kicker = document.getElementById("route-name");
    if (kicker) kicker.textContent = "laboratoire des cadences";
    const swap = document.getElementById("switch");
    if (swap) swap.hidden = true;
    // A phone shows fewer milliseconds, so that its marks keep their spacing.
    const canvas = $("canvas.t-rails");
    spanIndex = canvas && canvas.clientWidth && canvas.clientWidth < 600 ? SpanPhone : SpanDefault;
    drawVignettes();
    // Without motion, the figure opens suspended; « Avancer de 1 ms » moves it on.
    live.paused = I.reducedMotion ? I.reducedMotion() : false;
    choose(n, true);
    showAnimation();
    paintLegend();
    I.toTop();
    startLoop();
  }

  function openHash(hash) {
    open(situationOfHash(hash) || 1);
  }

  function mount(helpers) {
    Intro = helpers;
    section = document.getElementById("timing");
    if (!section) return;
    section.innerHTML = html(helpers.markup);
    for (const element of section.querySelectorAll("[data-icon]")) {
      const icon = helpers.Icons[element.dataset.icon];
      if (icon) element.insertAdjacentHTML("afterbegin", icon);
    }
    // The sliders: their value at once; their effect when released (a command, as the panel sends
    // it; dt and the cost recommence the simulation of the laboratory).
    for (const s of Sliders) {
      const input = $(`[data-slider="${s.key}"] input`);
      input.addEventListener("input", () => {
        $(`[data-slider="${s.key}"] .ctl-value`).textContent = s.label(s.values[Number(input.value)]);
        if (s.key === "hz") {
          const previous = { ...lab.settings };
          positions = { ...positions, hz: Number(input.value) };
          lab.settings.hz = s.values[positions.hz];
          apply(previous);
        }
      });
      input.addEventListener("change", () => {
        const previous = { ...lab.settings };
        positions = { ...positions, [s.key]: Number(input.value) };
        apply(previous);
      });
    }
    section.addEventListener("click", (event) => {
      const reset = event.target.closest("[data-reset]");
      if (reset) {
        const previous = { ...lab.settings };
        const back = positionsOf(Defaults);
        for (const s of Sliders) if (s.group === reset.dataset.reset) positions = { ...positions, [s.key]: back[s.key] };
        apply(previous);
        return;
      }
      const situation = event.target.closest("[data-situation]");
      if (situation) {
        choose(Number(situation.dataset.situation));
        return;
      }
      const command = event.target.closest("[data-command]");
      if (command) {
        send(lab, Commands[command.dataset.command]);
        if (live.paused) {
          render();
          // Frozen, a command shows nothing yet: the notice says how to see it (doc 59, n° 9).
          say(FrozenNote);
        }
        return;
      }
      const anim = event.target.closest("button[data-anim]");
      if (anim && anim.dataset.anim === "pause") {
        live.paused = !live.paused;
        live.last = null;
        showAnimation();
      } else if (anim && anim.dataset.anim === "step") {
        advanceLab(lab, lab.w.now + 1 * ms);
        render();
      } else if (anim && anim.dataset.anim === "reset") {
        // A new world with the same settings, at its origin: the real time, the simulated time and
        // the numbers of the steps start from 0; the animation keeps its state, frozen or not.
        resetLab();
        render();
      }
    });
    $('[data-anim="rate"]').addEventListener("input", (event) => {
      live.rate = rateOf(Number(event.target.value));
      showAnimation();
    });
    $('[data-anim="span"]').addEventListener("input", (event) => {
      spanIndex = spanIndexAt(Number(event.target.value));
      showAnimation();
      render();
    });
    // The card of the home screen, and every link to the laboratory (data-lab: the steps of the
    // routes, the method, the complement 18); the links of the laboratory to the method and the UML.
    document.addEventListener("click", (event) => {
      const card = event.target.closest("#timing-link, a[data-lab]");
      if (card) {
        event.preventDefault();
        open(card.dataset.lab ? Number(card.dataset.lab) : 1);
        return;
      }
      if (!section.contains(event.target)) return;
      const method = event.target.closest("a[data-method]");
      if (method && browser.Method) {
        event.preventDefault();
        browser.Method.openHash(method.dataset.method);
        return;
      }
      const uml = event.target.closest("a[data-uml]");
      if (uml) {
        event.preventDefault();
        const umlCard = document.getElementById("uml-link");
        if (umlCard) umlCard.click();
        const target = document.getElementById(`uml-${uml.dataset.uml}`);
        if (target) target.scrollIntoView({ block: "start" });
      }
    });
    let width = 0;
    window.addEventListener("resize", () => {
      if (section.hidden || section.clientWidth === width) return;
      width = section.clientWidth;
      render();
    });
  }

  return { Defaults, Sliders, Situations, mount, open, openHash, situationOfHash, sentence, vignetteMarks };
}));
