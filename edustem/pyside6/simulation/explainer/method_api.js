/*
 * The tables of methods of the lighter method (T-208, plan_allegement.md §7): one row per member of
 * the library that the method uses, the pages of the steps and their implementation pages included, at the end of the page that
 * introduces it; the technical summary gathers them all, by class (§7.2). Data only: method.js
 * renders them.
 *
 *   cls      "Simulation", "Snapshot", "QSimulationEngine", "QSimulationControlPanel",
 *            "QSimulationView", or null for a free function (check_simulation, frozen_copy,
 *            periodForRate)
 *   member   the name with its parameters as in the code: setTickPeriod(milliseconds); a property,
 *            a field or a constant without parentheses (dt, time, DefaultDeliveryPeriod); a nested
 *            enumeration by its name (RunState), one of its members by its path (Detail.Extended); a
 *            constructor by the name of its class, as it is called: QSimulationEngine(simulation, ...)
 *   text     one short sentence of 15 words at most, read in the docstrings, an important
 *            restriction at its end (plan §12); HTML, identifiers in <code>; a signal starts with
 *            "Signal : ". A sentence names only members of its page or of a page before it
 *   unit     one of Units, "" when none applies
 *   page     the page that introduces the member: "2" to "10" for a step, "a2" to "a10" for its
 *            implementation page. A member appears once, on the first page that uses it, in the order of
 *            PageOrder (1, a1, 2, a2, ..., 10, a10). Pages 1 and a1 have no row: no code of the
 *            library, only names (plan §2.1)
 *
 * The members written by the reader (MyState, MySimulation...) are not rows, except the four of the
 * contract of Simulation. label(row) gives "Classe.membre", or the call alone for a constructor or a
 * free function. Tests: tests/method_api.test.js (every member exists in the Python code).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.MethodApi = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // The pages in the order of reading: each step, then its implementation page (Method.Order).
  const PageOrder = ["1", "a1", "2", "a2", "3", "a3", "4", "a4", "5", "a5", "6", "a6", "7", "a7", "8", "a8", "9", "a9", "10", "a10"];

  // The closed list of units (plan §7.1).
  const Units = ["", "s", "ms", "Hz → ms", "pas/s", "s simulée par s réelle", "fraction de 0 à 1"];

  const Rows = [
    // ---- Page 2: the simulation and its test (MyState, MySimulation, check_simulation)
    { cls: "Simulation", member: "dt", page: "2", again: ["a2"], unit: "s",
      text: "À écrire : le pas de temps d'un pas, en secondes, strictement positif." },
    { cls: "Simulation", member: "reset()", page: "2", again: ["a2", "9", "a9"], unit: "",
      text: "À écrire : remet l'état à son point de départ, sans toucher aux réglages." },
    { cls: "Simulation", member: "step()", page: "2", again: ["a2", "9"], unit: "",
      text: "À écrire : avance l'état d'un pas, sans print ni fichier ; se termine toujours." },
    { cls: "Simulation", member: "frozen_state()", page: "2", again: ["a2", "9"], unit: "",
      text: "À écrire : rend l'état figé, une copie que l'interface lit pendant que la simulation avance." },
    { cls: null, member: "frozen_copy(array)", page: "2", unit: "",
      text: "Rend une copie d'un tableau numpy, en lecture seule, pour <code>frozen_state()</code>." },
    { cls: null, member: "check_simulation(simulation, steps=5)", page: "2", again: ["a2", "a9"], unit: "",
      text: "Le test fondamental : exerce la simulation comme le moteur, rend une phrase par règle enfreinte." },

    // ---- Page 3: the minimum that runs (main.py)
    { cls: "QSimulationEngine", member: "QSimulationEngine(simulation, parent=None, *, threaded=True)", page: "3", unit: "",
      text: "Construit un moteur arrêté : son fil démarre et attend ; l'état initial sera livré." },
    { cls: "QSimulationEngine", member: "snapshotReady(snapshot)", page: "3", again: ["7"], unit: "",
      text: "Signal : émis dans le fil de l'interface avec chaque instantané livré." },
    { cls: "QSimulationEngine", member: "setTickPeriod(milliseconds)", page: "3", again: ["a3"], unit: "ms",
      text: "Règle la période du tic ; à 0, par défaut, il ignore le temps réel." },
    { cls: null, member: "periodForRate(hertz)", page: "3", unit: "Hz → ms",
      text: "Rend la période d'une fréquence, en ms arrondies : <code>periodForRate(60)</code> rend 17." },
    { cls: "QSimulationEngine", member: "start()", page: "3", unit: "",
      text: "Démarre les tics d'un moteur arrêté ; l'appel rend la main aussitôt." },
    { cls: "Snapshot", member: "time", page: "3", again: ["7"], unit: "s",
      text: "Le temps simulé depuis la dernière réinitialisation." },
    { cls: "Snapshot", member: "step_count", page: "3", again: ["7"], unit: "",
      text: "Le nombre de pas calculés depuis la dernière réinitialisation." },
    { cls: "Snapshot", member: "state", page: "3", again: ["a3"], unit: "",
      text: "L'état figé rendu par <code>frozen_state()</code>, emballé avec l'horloge du moteur." },

    // ---- Page 4: the window and the panel (Start, Pause, Step, Reset)
    { cls: "QSimulationControlPanel", member: "QSimulationControlPanel(engine=None, parent=None)", page: "4", unit: "",
      text: "Construit le panneau qui pilote <code>engine</code> ; il se branche lui-même au moteur." },
    { cls: "QSimulationEngine", member: "togglePause()", page: "4", unit: "",
      text: "Le bouton Start, puis Pause : démarre un moteur arrêté, arrête un moteur en marche." },
    { cls: "QSimulationEngine", member: "stepOnce()", page: "4", unit: "",
      text: "Le bouton Step : calcule un seul pas d'un moteur arrêté, puis livre son instantané." },
    { cls: "QSimulationEngine", member: "reset()", page: "4", unit: "",
      text: "Le bouton Reset : réinitialise simulation et horloge, arrête le moteur, livre l'état initial." },

    // ---- Support page 4: what the panel shows, its settings by program, the symptoms
    { cls: "QSimulationEngine", member: "runStateChanged(runState)", page: "a4", unit: "",
      text: "Signal : émis quand l'état de marche change ; le bandeau du panneau le suit." },
    { cls: "Snapshot", member: "steps_per_second", page: "a4", unit: "pas/s",
      text: "Les pas calculés par seconde ; multipliés par <code>dt</code>, la vitesse effective (Effective speed)." },
    { cls: "Snapshot", member: "compute_load", page: "a4", unit: "fraction de 0 à 1",
      text: "Part du temps du fil du moteur passée à calculer : une part de Load." },
    { cls: "Snapshot", member: "copy_load", page: "a4", unit: "fraction de 0 à 1",
      text: "Part du temps du fil du moteur passée à copier : une autre part de Load." },
    { cls: "QSimulationControlPanel", member: "setDetail(detail)", page: "a4", unit: "",
      text: "Choisit un niveau : les blocs montrés et les réglages offerts ; par défaut, Partial." },
    { cls: "QSimulationControlPanel", member: "setVisibleSettings(settings)", page: "a4", unit: "",
      text: "Retouche les réglages offerts : vitesse, périodes du tic et de livraison ; par défaut, la vitesse." },
    { cls: "QSimulationControlPanel", member: "setOrientation(orientation)", page: "a4", unit: "",
      text: "Dispose le panneau en colonne, par défaut, ou en bande sous la vue : <code>Qt.Orientation.Horizontal</code>." },

    // ---- Page 5: the view
    { cls: "QSimulationView", member: "QSimulationView(stateType, parent=None)", page: "5", unit: "",
      text: "Construit une vue vide ; le type de l'état passe aussi en argument, pour l'exécution." },
    { cls: "QSimulationView", member: "paintState(painter, state)", page: "5", unit: "",
      text: "À écrire : dessine l'état figé <code>state</code> avec <code>painter</code>, prêt à dessiner." },
    { cls: "QSimulationView", member: "showSnapshot(snapshot)", page: "5", unit: "",
      text: "Slot fourni pour <code>snapshotReady</code> : garde l'instantané de son type, puis demande un dessin." },
    { cls: "QSimulationControlPanel", member: "setView(view)", page: "5", unit: "",
      text: "Fait compter au panneau les images de la vue et leur durée, sans la posséder." },
    { cls: "QSimulationView", member: "framePainted(seconds)", page: "5", unit: "s",
      text: "Signal : émis après chaque image dessinée, avec la durée du dessin." },

    // ---- Support page 5: paintEvent() not to redefine
    { cls: "QSimulationView", member: "snapshot()", page: "a5", unit: "",
      text: "Rend le dernier instantané gardé par la vue, ou <code>None</code> avant le premier." },
    { cls: "QSimulationView", member: "paintEvent(event)", page: "a5", unit: "",
      text: "Fourni, à ne pas redéfinir : ouvre le <code>QPainter</code>, appelle <code>paintState()</code>, émet <code>framePainted</code>." },

    // ---- Page 6: a setting in motion
    { cls: "QSimulationEngine", member: "modify(modification, *, reset=False)", page: "6", again: ["a6"], unit: "",
      text: "Fait exécuter <code>modification(simulation)</code> par le fil du moteur, entre deux tics ; <code>reset=True</code> réinitialise ensuite." },

    // ---- Page 7: a curve (the comment of the connect: at the rhythm of the delivery, 16 ms by default)
    { cls: "QSimulationEngine", member: "DefaultDeliveryPeriod", page: "7", unit: "ms",
      text: "Période de livraison d'un moteur neuf : 16 ms, sous l'intervalle d'un écran à 60 Hz." },
    { cls: "QSimulationEngine", member: "simulationReset()", page: "7", unit: "",
      text: "Signal : émis juste avant le premier instantané livré après une réinitialisation, un seul par livraison." },

    // ---- Support page 7: a view of another kind
    { cls: "QSimulationControlPanel", member: "countFrame(seconds)", page: "a7", unit: "s",
      text: "Slot : compte une image d'une vue d'une autre nature, avec la durée de son dessin." },

    // ---- Page 8: the errors and the shutdown
    { cls: "QSimulationEngine", member: "RunState", page: "8", unit: "",
      text: "Énumération : l'état de marche, <code>Stopped</code>, <code>Running</code> ou <code>Error</code> ; le bandeau l'affiche." },
    { cls: "QSimulationEngine", member: "errorOccurred(message)", page: "8", unit: "",
      text: "Signal : émis avec la trace d'une exception de la simulation ; le moteur passe en Error." },
    { cls: "QSimulationEngine", member: "shutdown()", page: "8", unit: "",
      text: "Arrête le moteur et son fil, en bloquant ; appelé aussi à la fin de l'application." },

    // ---- Support page 8: Detail.Extended, the error kept, the shutdown checked
    { cls: "QSimulationControlPanel", member: "Detail.Extended", page: "a8", unit: "",
      text: "Tous les blocs, dont la trace complète d'une erreur, et les trois réglages modifiables." },
    { cls: "QSimulationEngine", member: "runState()", page: "a8", unit: "",
      text: "Rend l'état de marche atteint par le fil du moteur : <code>RunState</code>." },
    { cls: "QSimulationEngine", member: "errorMessage()", page: "a8", unit: "",
      text: "Rend la trace de la dernière erreur, ou une chaîne vide après réinitialisation." },
    { cls: "QSimulationEngine", member: "isShutDown()", page: "a8", unit: "",
      text: "Vrai après <code>shutdown()</code> : le moteur ignore toute commande et ne livre plus rien." },

    // ---- Page 9: the tests of the model use only members already introduced (page 2)

    // ---- Page 10: the rhythm
    { cls: "QSimulationEngine", member: "setSpeed(factor)", page: "10", unit: "s simulée par s réelle",
      text: "Règle la vitesse, 1 par défaut ; sans effet en flux Lockstep (mise en oeuvre 10)." },
    { cls: "Snapshot", member: "lagging", page: "10", unit: "",
      text: "Vrai si le dernier tic a manqué des pas dus : le bandeau dit Lagging." },

    // ---- Support page 10: the delivery and its flows
    { cls: "QSimulationEngine", member: "setDeliveryPeriod(milliseconds)", page: "a10", unit: "ms",
      text: "Règle l'intervalle entre deux livraisons ; 0 livre au plus vite ; sans effet en flux synchrone." },
    { cls: "QSimulationEngine", member: "setDeliveryPolicy(policy)", page: "a10", unit: "",
      text: "Choisit le flux de livraison : comment l'interface obtient ses instantanés." },
    { cls: "QSimulationEngine", member: "DeliveryPolicy", page: "a10", unit: "",
      text: "Énumération des trois flux : <code>OnDemand</code>, par défaut, <code>Latest</code> et <code>Lockstep</code>." },
  ];

  // The groups of the technical summary (plan §7.2), in the order of the thread; the engine in five
  // parts. names: the members by nameOf(row), in the order of the summary.
  const Groups = [
    { cls: "Simulation", title: "Simulation : ce qui s'écrit", parts: [
      { title: null, names: ["dt", "reset", "step", "frozen_state"] },
    ] },
    { cls: "Snapshot", title: "Snapshot : l'instantané", parts: [
      { title: null, names: ["time", "step_count", "state", "steps_per_second", "compute_load", "copy_load", "lagging"] },
    ] },
    { cls: null, title: "Les fonctions", parts: [
      { title: null, names: ["check_simulation", "frozen_copy", "periodForRate"] },
    ] },
    { cls: "QSimulationEngine", title: "QSimulationEngine : le moteur", parts: [
      { title: "construction", names: ["QSimulationEngine"] },
      { title: "signaux", names: ["snapshotReady", "simulationReset", "runStateChanged", "errorOccurred"] },
      { title: "commandes", names: ["start", "togglePause", "stepOnce", "reset", "modify", "shutdown"] },
      { title: "réglages", names: ["setTickPeriod", "setSpeed", "DefaultDeliveryPeriod", "setDeliveryPeriod", "setDeliveryPolicy", "DeliveryPolicy"] },
      { title: "état", names: ["RunState", "runState", "errorMessage", "isShutDown"] },
    ] },
    { cls: "QSimulationControlPanel", title: "QSimulationControlPanel : le panneau", parts: [
      { title: null, names: ["QSimulationControlPanel", "setView", "countFrame", "setDetail", "Detail.Extended", "setVisibleSettings", "setOrientation"] },
    ] },
    { cls: "QSimulationView", title: "QSimulationView : la base des vues", parts: [
      { title: null, names: ["QSimulationView", "paintState", "showSnapshot", "framePainted", "paintEvent", "snapshot"] },
    ] },
  ];

  // The name of a member, without its parameters: "setTickPeriod", "dt", "Detail.Extended"; a
  // constructor gives the name of its class.
  function nameOf(row) {
    return row.member.replace(/\(.*$/, "");
  }

  // True for a constructor: its member is named after its class.
  function isConstructor(row) {
    return row.cls !== null && nameOf(row) === row.cls;
  }

  // The first column: "Classe.membre"; the call alone for a constructor or a free function.
  function label(row) {
    return row.cls === null || isConstructor(row) ? row.member : `${row.cls}.${row.member}`;
  }

  // The rows of a page: first those it introduces (fresh: true, marked as new), then those it uses
  // again (an optional `again: ["9", "a2"]` on a row: fresh: false), so that no page ends without
  // its table. Copies: the rows themselves stay as written.
  function rowsFor(page) {
    const key = String(page);
    return [
      ...Rows.filter((row) => row.page === key).map((row) => ({ ...row, fresh: true })),
      ...Rows.filter((row) => (row.again || []).includes(key)).map((row) => ({ ...row, fresh: false })),
    ];
  }

  // The summary: [{ cls, title, parts: [{ title, rows }] }], in the order of Groups.
  function groupedRows() {
    return Groups.map((group) => ({
      cls: group.cls,
      title: group.title,
      parts: group.parts.map((part) => ({
        title: part.title,
        rows: part.names.map((name) => Rows.find((row) => row.cls === group.cls && nameOf(row) === name)).filter(Boolean),
      })),
    }));
  }

  return { PageOrder, Units, Rows, Groups, rowsFor, groupedRows, label, nameOf, isConstructor };
}));
