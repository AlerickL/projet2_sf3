/*
 * The tables of methods of the lighter method (T-208, plan_allegement.md §7): one row per member of
 * the library that the method uses, the pages of the steps and their implementation pages included, at the end of the page that
 * introduces it; the technical summary gathers them all, by class (§7.2). Data only: method.js
 * renders them.
 *
 *   cls      "Simulation", "Snapshot", "QSimulationEngine", "QSimulationControlPanel",
 *            "QSimulationView", "QSimulationPanel", "QSimulabWindow", "PanelTestCase" (step 11,
 *            T-348), or null for a free function (checkSimulation, frozenCopy, periodForRate)
 *   member   the name with its parameters as in the code: setTickPeriod(milliseconds); a property,
 *            a field or a constant without parentheses (dt, time, DefaultDeliveryPeriod); a nested
 *            enumeration by its name (RunState), one of its members by its path (Detail.Extended); a
 *            constructor by the name of its class, as it is called: QSimulationEngine(simulation, ...)
 *   text     one short sentence of 15 words at most, read in the docstrings, an important
 *            restriction at its end (plan §12); HTML, identifiers in <code>; a signal starts with
 *            "Signal : ". A sentence names only members of its page or of a page before it
 *   unit     one of Units, "" when none applies
 *   page     the page that introduces the member: "2" to "11" for a step, "a2" to "a11" for its
 *            implementation page. A member appears once, on the first page that uses it, in the order of
 *            PageOrder (1, a1, 2, a2, ..., 11, a11). Pages 1 and a1 have no row: no code of the
 *            library, only names (plan §2.1)
 *
 * The members written by the reader (MyState, MySimulation...) are not rows, except those of the
 * contract of Simulation: its four abstract members, the optional property finished (T-380), parameters(), provided,
 * and engineConfig(), redefinable (T-670). label(row) gives "Classe.membre", or the call alone for a constructor or a
 * free function. Tests: tests/method_api.test.js (every member exists in the Python code).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.MethodApi = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // The pages in the order of reading: each step, then its implementation page (Method.Order).
  const PageOrder = ["1", "a1", "2", "a2", "3", "a3", "4", "a4", "5", "a5", "6", "a6", "7", "a7", "8", "a8", "9", "a9", "10", "a10", "11", "a11"];

  // The closed list of units (plan §7.1).
  const Units = ["", "s", "ms", "Hz → ms", "pas/s", "s simulée par s réelle", "fraction de 0 à 1"];

  const Rows = [
    // ---- Page 2: the simulation and its test (MyState, MySimulation, checkSimulation)
    { cls: "Simulation", member: "dt", page: "2", again: ["a2"], unit: "s",
      text: "À écrire : le pas de temps d'un pas, en secondes, strictement positif." },
    { cls: "Simulation", member: "reset()", page: "2", again: ["a2", "9", "a9"], unit: "",
      text: "À écrire : remet l'état à son point de départ, selon les paramètres en vigueur." },
    { cls: "Simulation", member: "step()", page: "2", again: ["a2", "9"], unit: "",
      text: "À écrire : avance l'état d'un pas, sans print ni fichier ; se termine toujours." },
    { cls: "Simulation", member: "frozenState()", page: "2", again: ["a2", "9"], unit: "",
      text: "À écrire : rend l'état figé, une copie que l'interface lit pendant que la simulation avance." },
    { cls: null, member: "frozenCopy(array)", page: "2", unit: "",
      text: "Rend une copie d'un tableau numpy, en lecture seule, pour <code>frozenState()</code>." },
    { cls: null, member: "checkSimulation(simulation, steps=5, changes=None)", page: "2", again: ["a2", "a9"], unit: "",
      text: "Le test fondamental : exerce la simulation comme le moteur, rend une phrase par règle enfreinte." },

    // ---- Support page 2: the optional member of the contract, which the skeleton does not write (T-380)
    { cls: "Simulation", member: "finished", page: "a2", unit: "",
      text: "Facultative, fausse par défaut : vraie au pas de la fin, où le moteur s'arrête." },

    // ---- Page 3: the minimum that runs (main.py)
    { cls: "QSimulationEngine", member: "QSimulationEngine(simulation, parent=None, *, threaded=True)", page: "3", unit: "",
      text: "Construit un moteur arrêté : son fil démarre et attend ; l'état initial sera livré." },
    { cls: "QSimulationEngine", member: "snapshotReady(snapshot)", page: "3", again: ["7"], unit: "",
      text: "Signal : émis dans le fil de l'interface avec chaque instantané livré." },
    { cls: "QSimulationEngine", member: "setTickPeriod(milliseconds)", page: "3", again: ["a3"], unit: "ms",
      text: "Règle la période du tic ; à 0, un pas par tic, au plus vite." },
    { cls: null, member: "periodForRate(hertz)", page: "3", unit: "Hz → ms",
      text: "Rend la période d'une fréquence, en ms arrondies : <code>periodForRate(60)</code> rend 17." },
    { cls: "QSimulationEngine", member: "start()", page: "3", unit: "",
      text: "Démarre les tics d'un moteur arrêté, avant la fin ; l'appel rend la main aussitôt." },
    { cls: "Snapshot", member: "time", page: "3", again: ["7"], unit: "s",
      text: "Le temps simulé depuis la dernière réinitialisation." },
    { cls: "Snapshot", member: "stepCount", page: "3", again: ["7"], unit: "",
      text: "Le nombre de pas calculés depuis la dernière réinitialisation." },
    { cls: "Snapshot", member: "state", page: "3", again: ["a3"], unit: "",
      text: "L'état figé rendu par <code>frozenState()</code>, emballé avec l'horloge du moteur." },

    // ---- Page 4: the window and the panel (Start, Pause, Step, Reset)
    { cls: "QSimulationControlPanel", member: "QSimulationControlPanel(engine=None, parent=None)", page: "4", unit: "",
      text: "Construit le panneau qui pilote <code>engine</code> ; il se branche lui-même au moteur." },
    { cls: "QSimulationEngine", member: "togglePause()", page: "4", unit: "",
      text: "Le bouton Start, puis Pause : démarre ou arrête le moteur ; rien après la fin." },
    { cls: "QSimulationEngine", member: "stepOnce()", page: "4", unit: "",
      text: "Le bouton Step : calcule un pas d'un moteur arrêté, avant la fin, et le livre." },
    // The menu of Step (T-716, D33): a tick at rest, as a tick of the running engine.
    { cls: "QSimulationEngine", member: "tickOnce()", page: "4", unit: "",
      text: "L'entrée Tick de Step : les pas qu'un tic ferait en marche ; en ralenti, parfois aucun." },
    { cls: "QSimulationEngine", member: "reset()", page: "4", unit: "",
      text: "Le bouton Reset : réinitialise simulation et horloge, arrête le moteur, livre l'état initial." },
    // The end of a simulation (T-380): the banner Finished, Start and Step greyed until Reset.
    { cls: "QSimulationEngine", member: "simulationFinished()", page: "4", unit: "",
      text: "Signal : émis juste après le <code>snapshotReady</code> de l'état final d'une simulation finie." },
    { cls: "QSimulationEngine", member: "isFinished()", page: "4", unit: "",
      text: "Vrai si le dernier instantané livré est d'une simulation finie ; <code>reset()</code> en sort." },
    { cls: "Snapshot", member: "finished", page: "4", unit: "",
      text: "Vrai si la simulation était finie à la publication : le bandeau dit Finished." },

    // ---- Support page 4: what the panel shows, its settings by program, the symptoms
    { cls: "QSimulationEngine", member: "runStateChanged(runState)", page: "a4", unit: "",
      text: "Signal : émis quand l'état de marche change ; le bandeau du panneau le suit." },
    { cls: "Snapshot", member: "stepsPerSecond", page: "a4", unit: "pas/s",
      text: "Les pas calculés par seconde ; multipliés par <code>dt</code>, la vitesse effective (Effective speed)." },
    { cls: "Snapshot", member: "computeLoad", page: "a4", unit: "fraction de 0 à 1",
      text: "Part du temps du fil du moteur passée à calculer : une part de Load." },
    { cls: "Snapshot", member: "copyLoad", page: "a4", unit: "fraction de 0 à 1",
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

    // ---- Page 6: a setting in motion: a parameter declared, changed by its name (T-670), or an action
    // passed to modify()
    { cls: "QSimulationEngine", member: "modify(modification, *, reset=False)", page: "6", again: ["a6"], unit: "",
      text: "Fait exécuter <code>modification(simulation)</code> par le fil du moteur, entre deux tics ; <code>reset=True</code> réinitialise ensuite." },
    { cls: "Simulation", member: "parameters()", page: "6", again: ["a6"], unit: "",
      text: "Fournie : rend les paramètres en vigueur, une classe de données figée, ou <code>None</code>." },
    { cls: "QSimulationEngine", member: "changeParameters(**changes)", page: "6", again: ["a6"], unit: "",
      text: "Change des paramètres par leur nom, entre deux tics ; <code>ValueError</code> pour une valeur refusée." },

    // ---- Page 7: a curve (a point at each delivery, 16 ms by default; the curve itself on
    // its own timer, near 15 Hz, T-577)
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

    // ---- Page 10: the configuration of the engine (T-670)
    { cls: "Simulation", member: "engineConfig()", page: "10", unit: "",
      text: "Redéfinissable : propose au moteur sa vitesse et son tic, lus une fois à sa construction." },
    { cls: "QSimulationEngine", member: "setConfig(config)", page: "10", unit: "",
      text: "Remplace la configuration entière du moteur ; chaque champ a aussi son propre réglage." },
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

    // ---- Page 11: a panel of Simulab (T-348; widgets/q_simulation_panel.py, q_simulab_window.py)
    { cls: "QSimulationPanel", member: "QSimulationPanel(simulation, parent=None)", page: "11", unit: "",
      text: "Construit le panneau : crée le moteur, qui reçoit <code>simulation</code>, et le garde." },
    { cls: "QSimulationPanel", member: "engine()", page: "11", unit: "",
      text: "Fournie : rend le moteur du panneau, seul chemin vers la simulation." },
    { cls: "QSimulationPanel", member: "view()", page: "11", unit: "",
      text: "À écrire : rend la vue, dont Simulab compte les dessins, ou <code>None</code>." },
    { cls: "QSimulationPanel", member: "updateSettings(runState)", page: "11", unit: "",
      text: "À écrire : active ou grise les réglages selon l'état de marche du moteur." },
    { cls: "QSimulationPanel", member: "showParameters(parameters)", page: "11", unit: "",
      text: "Redéfinissable : montre les paramètres dans les widgets, sans les renvoyer au moteur." },
    { cls: "QSimulationPanel", member: "parameterChanged(label, value)", page: "11", unit: "",
      text: "Signal : émis par le panneau après chaque <code>changeParameters()</code> ; la barre d'état l'affiche." },
    { cls: "QSimulabWindow", member: "QSimulabWindow(parent=None)", page: "11", unit: "",
      text: "Construit la fenêtre de Simulab, sans onglet." },
    { cls: "QSimulabWindow", member: "addSimulationPanel(panel)", page: "11", unit: "",
      text: "Ajoute le panneau dans un nouvel onglet, à la fin." },

    // ---- Support page 11: the identity, the exports, the parameters, the test of the panel
    { cls: "QSimulationPanel", member: "shortTitle()", page: "a11", unit: "",
      text: "À écrire : le titre de l'onglet, de quelques mots, jamais vide." },
    { cls: "QSimulationPanel", member: "exportStateTable(state)", page: "a11", unit: "",
      text: "À écrire : l'état figé en une table, un champ par colonne, ou <code>None</code>." },
    { cls: "QSimulationPanel", member: "exportImages()", page: "a11", unit: "",
      text: "À écrire : les images du panneau, une par fichier PNG, ou <code>None</code>." },
    { cls: "QSimulationPanel", member: "exportParameters()", page: "a11", unit: "",
      text: "Fournie : les paramètres du moteur, en un dictionnaire qui s'écrit en JSON, ou <code>None</code>." },
    { cls: "QSimulationPanel", member: "importParameters(values)", page: "a11", unit: "",
      text: "Fournie : applique des paramètres au moteur, tout ou rien ; <code>ValueError</code> sinon." },
    { cls: "QSimulationEngine", member: "lastSnapshot()", page: "a11", unit: "",
      text: "Rend le dernier instantané livré, ou <code>None</code> avant le premier." },
    { cls: "QSimulationView", member: "renderImage(size=None)", page: "a11", unit: "",
      text: "Rend le dessin de la vue dans une image de taille fixée, hors de l'écran." },
    { cls: "PanelTestCase", member: "assertFollowsContract(panel, changes=None, viewChanges=None)", page: "a11", unit: "",
      text: "Vérifie le panneau par <code>checkPanel()</code> ; le test échoue si une règle est enfreinte." },
  ];

  // The groups of the technical summary (plan §7.2), in the order of the thread; the engine in five
  // parts. names: the members by nameOf(row), in the order of the summary.
  const Groups = [
    { cls: "Simulation", title: "Simulation : ce qui s'écrit", parts: [
      { title: null, names: ["dt", "reset", "step", "frozenState", "finished", "parameters", "engineConfig"] },
    ] },
    { cls: "Snapshot", title: "Snapshot : l'instantané", parts: [
      { title: null, names: ["time", "stepCount", "state", "stepsPerSecond", "computeLoad", "copyLoad", "lagging", "finished"] },
    ] },
    { cls: null, title: "Les fonctions", parts: [
      { title: null, names: ["checkSimulation", "frozenCopy", "periodForRate"] },
    ] },
    { cls: "QSimulationEngine", title: "QSimulationEngine : le moteur", parts: [
      { title: "construction", names: ["QSimulationEngine"] },
      { title: "signaux", names: ["snapshotReady", "simulationReset", "simulationFinished", "runStateChanged", "errorOccurred"] },
      { title: "commandes", names: ["start", "togglePause", "stepOnce", "tickOnce", "reset", "modify", "shutdown"] },
      { title: "configuration", names: ["setTickPeriod", "setConfig", "setSpeed", "DefaultDeliveryPeriod", "setDeliveryPeriod", "setDeliveryPolicy", "DeliveryPolicy"] },
      { title: "paramètres", names: ["changeParameters"] },
      { title: "état", names: ["RunState", "runState", "errorMessage", "isFinished", "isShutDown", "lastSnapshot"] },
    ] },
    { cls: "QSimulationControlPanel", title: "QSimulationControlPanel : le panneau", parts: [
      { title: null, names: ["QSimulationControlPanel", "setView", "countFrame", "setDetail", "Detail.Extended", "setVisibleSettings", "setOrientation"] },
    ] },
    { cls: "QSimulationView", title: "QSimulationView : la base des vues", parts: [
      { title: null, names: ["QSimulationView", "paintState", "showSnapshot", "framePainted", "paintEvent", "snapshot", "renderImage"] },
    ] },
    { cls: "QSimulationPanel", title: "QSimulationPanel : le panneau de simulation", parts: [
      { title: null, names: ["QSimulationPanel", "engine", "view", "updateSettings", "showParameters", "parameterChanged", "shortTitle", "exportStateTable", "exportImages", "exportParameters", "importParameters"] },
    ] },
    { cls: "QSimulabWindow", title: "QSimulabWindow : l'application à onglets", parts: [
      { title: null, names: ["QSimulabWindow", "addSimulationPanel"] },
    ] },
    { cls: "PanelTestCase", title: "PanelTestCase : le test d'un panneau", parts: [
      { title: null, names: ["assertFollowsContract"] },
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
