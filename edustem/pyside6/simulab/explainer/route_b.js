/*
 * The route "b": the engine by problems. A naive program, then each of its
 * faults in turn, each fault answered by a notion; the code grows with the
 * notions, from the naive loop to the engine.
 *
 * Same conventions as route_c.js (blocks, [[...]], @layer{...}, {term}),
 * plus:
 *   problem     the fault that the step answers, under the mark Problème;
 *   code        { code } whose lines starting with "+" are new in the step; in a
 *               line already seen, {+...+} marks its new part only;
 *   twin        the number of the step of route c that shows the same notion.
 * The figures come from the common base: the chronograms of route c, reused
 * as they are, and the first layer's figures. Two chronograms are proper to
 * this route: the naive loop, in a script and in a window.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./route_c.js"));
  else root.RouteB = factory(root.RouteC);
}(typeof self !== "undefined" ? self : this, function (RouteC) {
  "use strict";

  const ms = 1000;
  const start = (e) => e.start();
  const click = () => {};
  const quiet = { numpyShare: 0, clickCost: 2 * ms, slotCost: 0.2 * ms, copyCost: 0.6 * ms };

  // A step of route c is named by its title, never by its number, which changes when a step is
  // added: its number, and its chronogram.
  const ofC = (title) => {
    const i = RouteC.Steps.findIndex((step) => step.title === title);
    if (i < 0) throw new Error(`route c has no step "${title}"`);
    return i + 1;
  };
  const chronoOfC = (title) => RouteC.Steps[ofC(title) - 1].chrono;
  // The same, for a step of route c with one thread whose program only makes steps: here, the tick
  // also calls update(), as the code of this route does; its paint requests and drawings are drawn,
  // and the waits, which this route introduces earlier (step 3).
  const paintedOfC = (title) => {
    const c = chronoOfC(title);
    return { ...c, options: { ...c.options, program: "paint", paintCost: 3 * ms }, lanes: [["gui", "Fil de l'interface"]],
             layers: [...c.layers, "paint", "paintRequest", "clickWait"] };
  };

  // The naive loop: a step, then a drawing, forever; in a window, a paint request instead of the
  // drawing (update()), which waits in the queue, merged with the one already there. Started by
  // the first action, it never returns to the event loop of its thread.
  const naiveLoop = (paints) => function* (engine) {
    // The steps are numbered as in the engine: a drawing shows the state of the last step made.
    for (let n = 1; ; n += 1) {
      yield { busy: 6 * ms, kind: "step", label: "step()", detail: n };
      if (paints) yield { busy: 4 * ms, kind: "paint", label: "draw()", detail: n };
      else engine.world.view.requestPaint(n);
    }
  };

  const Layers = [
    { title: "Le programme naïf", short: "Naïf", problem: "" },
    { title: "La cadence dans une application Qt", short: "La cadence", problem: "" },
    { title: "Le moteur à deux fils", short: "Le moteur", problem: "" },
    { title: "Piloter le moteur", short: "Le pilotage", problem: "" },
    { title: "Brancher sa simulation", short: "Le branchement", problem: "" },
  ];

  const Steps = [
    {
      layer: 0,
      title: "L'état et le pas",
      twin: ofC("Le pas"),
      def: "L'<b>état</b> d'un {système dynamique} est l'ensemble des grandeurs qui suffisent à déterminer son évolution : rangées en colonne, elles forment son vecteur d'état. Un <b>pas</b> calcule l'état suivant à partir de l'état courant, pour une durée fixe, le pas de temps. La règle de ce calcul est la fonction de transition : [[\\bold{s}_{k+1} = f(\\bold{s}_k, Δt)]].",
      notation: [
        ["\\bold{s}", "{vecteur d'état}"],
        ["\\bold{s}_k", "état calculé après [[k]] pas"],
        ["f", "{fonction de transition}"],
        ["Δt", "{pas de temps} : la durée simulée que franchit un pas, en secondes (s)"],
      ],
      example: [
        "Une balle tombe et rebondit. Son état : sa hauteur [[h]], en mètres (m), et sa vitesse verticale [[v]], en mètres par seconde (m/s). Un pas applique les lois de la chute pendant [[Δt]].",
      ],
      code: [
        "Une classe garde l'état ; sa méthode <code>step()</code> fait un pas. La figure prend un pas plus grand, [[Δt]] = 0,05 s, pour que les pas se distinguent.",
        { code: "+class Ball:\n+    def __init__(self) -> None:\n+        self.h, self.v = 1.0, 0.0     # l'état s = [h, v]ᵀ : h en m, v en m/s\n+        self.dt = 0.010               # le pas de temps Δt, en secondes\n\n+    def step(self) -> None:           # un pas : s ← f(s, Δt)\n+        self.v -= 9.81 * self.dt      # la gravité : 9,81 m/s²\n+        self.h += self.v * self.dt\n+        if self.h < 0:                # sous le sol\n+            ...                       # le rebond, sans gain ni perte d'énergie" },
      ],
      fresh: "la fonction [[f]], appliquée pas à pas",
      figure: "steps",
    },
    {
      layer: 0,
      title: "La boucle naïve",
      twin: ofC("Le fil d'exécution et le chronogramme"),
      problem: "Faire avancer la simulation et la montrer : un pas, une image, et recommencer.",
      def: "Une <b>boucle de simulation</b> répète deux actions : un pas, puis le dessin de l'état obtenu.",
      text: [
        "Dans un script, cette boucle tourne sans rien bloquer : le programme ne fait rien d'autre. La balle y avance pourtant à la cadence du calcul, pas à celle de la montre ; l'étape 5 y revient.",
        "Le chronogramme montre l'activité d'un {fil d'exécution} en fonction du {temps réel} [[τ]], la durée que mesurerait une montre.",
      ],
      code: [
        { code: "+ball = Ball()\n+while True:\n+    ball.step()                   # un pas\n+    draw(ball)                    # une image de l'état" },
      ],
      notes: [
        "<span class=\"list\">l'<b>axe</b> : le temps réel, de gauche à droite ; @label{maintenant ↑} marque le bord droit ;<br>un <b>couloir</b> : un fil ;<br>un <b>bloc</b> : un travail du fil, aussi large que sa durée.</span>",
        "Le fil enchaîne les @step{pas} et les @paint{dessins} sans jamais s'arrêter.",
        "Sous chaque chronogramme, le curseur <b>Échelle du temps</b> règle la durée visible : vers <i>détail</i>, moins de millisecondes, des marques plus écartées. Le curseur <b>Position</b> fait alors glisser la vue vers le début de la figure ; il revient à <i>maintenant</i> à chaque étape.",
      ],
      fresh: "les blocs @step{pas} et @paint{dessin}, sans interruption",
      chrono: {
        options: { ...quiet, threaded: false, gil: false, dt: 0.010, stepCost: 6 * ms, paintCost: 4 * ms },
        settings: { tick: 10, delivery: 1000 },
        actions: [[1, "démarrer", naiveLoop(true)]],
        freeze: 128, window: 120,
        lanes: [["gui", "Le programme"]],
        layers: ["step", "paint"], fresh: ["step", "paint"],
      },
    },
    {
      layer: 1,
      title: "La fenêtre gèle",
      twin: ofC("La boucle d'événements et sa file"),
      problem: "Dans une application Qt, la même boucle, lancée par un clic sur Démarrer, gèle la fenêtre : elle ne répond plus et ne se redessine plus.",
      def: "Une application Qt confie tout à sa <b>boucle d'événements</b> : elle retire les <b>événements</b> de leur <b>file</b> un à un (un clic, une touche, l'échéance d'une {minuterie}, une demande de dessin) et les traite dans le <b>fil de l'interface</b>.",
      text: [
        "Le clic sur Démarrer est un événement. Son traitement lance la boucle naïve, qui ne rend jamais la main : la boucle d'événements ne retire plus rien de la file.",
        "Les clics suivants s'accumulent dans la file. La demande de dessin de <code>update()</code> y attend aussi : la fenêtre ne se redessine plus.",
      ],
      code: [
        { code: "+class QBallWindow(QWidget):              # la fenêtre de l'application\n+    @Slot()\n+    def startSimulation(self) -> None:    # le slot du bouton Démarrer\n+        while True:\n+            self.ball.step()\n+            self.update()                 # une demande de dessin, qui attend dans la file" },
        "<code>@Slot()</code>, de PySide6, déclare que la méthode est un <i>slot</i> : une méthode que Qt appelle en réponse à un {signal}, ici le clic sur le bouton Démarrer. Le décorateur rend l'intention visible ; PySide6 enregistre aussi le slot auprès de Qt. Sans lui, la connexion marche aussi : toute méthode peut recevoir un signal.",
      ],
      notes: [
        "Ici, trois @click{clics} attendent : leur pointillé s'allonge sans fin. La @paintRequest{demande de dessin}, déposée après le premier pas, attend comme eux ; les appels suivants à <code>update()</code> s'y fusionnent.",
      ],
      fresh: "la file ; un @click{clic}, un triangle, car il vient de l'extérieur, et son @clickWait{attente}, qui ne finit pas ; la @paintRequest{demande de dessin}, un point, que le fil se poste à lui-même, qui attend aussi",
      chrono: {
        options: { ...quiet, threaded: false, program: "paint", gil: false, dt: 0.010, stepCost: 6 * ms, paintCost: 3 * ms },
        settings: { tick: 10, delivery: 1000 },
        actions: [[1, "démarrer", naiveLoop(false)], [40, "clic", click], [72, "clic", click], [101, "clic", click]],
        live: "click",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"]],
        layers: ["step", "click", "clickWait", "queue", "paintRequest"], fresh: ["click", "clickWait", "paintRequest"],
      },
    },
    {
      layer: 1,
      title: "La minuterie : le tic",
      twin: ofC("Le tic"),
      problem: "Faire des pas sans boucle qui garde la main.",
      def: "Une {minuterie} produit un événement d'échéance à intervalles réguliers. Chaque échéance est un <b>tic</b> ; l'intervalle entre deux tics est la <b>période</b> [[T]].",
      notation: [
        ["T", "période du tic, en temps réel, en millisecondes (ms)"],
      ],
      text: [
        "Le traitement d'un tic fait un pas, puis rend la main à la boucle d'événements. Entre deux tics, le fil traite les clics et dessine la fenêtre.",
        "Des clics rapprochés ne passent pas tous au même moment par rapport au tic. À chaque tour, la boucle prend tout ce qui attend : le tic échu et la demande de dessin d'abord, les clics ensuite. Un tic qui échoit pendant ce tour attend le tour suivant, même derrière un clic. Selon son instant d'arrivée, un clic passe donc avant le tic ou après lui. Des clics très rapprochés passent même à plusieurs entre deux tics.",
      ],
      code: [
        { code: "class QBallWindow(QWidget):\n+    def __init__(self) -> None:\n        ...\n+        self.timer = QTimer(self)\n+        self.timer.setTimerType(Qt.TimerType.PreciseTimer)   # précise, comme celle du moteur\n+        self.timer.timeout.connect(self.runTick)              # chaque échéance appelle runTick()\n\n    @Slot()\n    def startSimulation(self) -> None:\n+        self.timer.start(10)              # un tic toutes les T = 10 ms\n\n    @Slot()\n+    def runTick(self) -> None:            # un tic : un pas, puis la main rendue\n+        self.ball.step()\n+        self.update()" },
      ],
      notes: [
        "Ici, [[T]] = [[Δt]] = 10 ms : chaque tic fait un pas. Ce pas fait avancer le temps simulé de [[Δt]] = 10 ms, autant que le temps réel écoulé depuis le tic précédent, tant que les tics arrivent à l'heure. La largeur du bloc, elle, est la durée de son calcul : environ 4 ms de temps réel. Après son pas, le tic dépose une @paintRequest{demande de dessin} ; le @paint{dessin} suit, dès que la boucle la retire de la file. Un @click{clic} arrivé pendant un pas attend la fin du pas, puis celle du dessin qui le suit.",
      ],
      fresh: "le @tick{réveil du tic}, un triangle plein comme toute échéance de minuterie, la cote [[T]] et, sous le pas d'un tic, le {temps simulé} qu'il couvre : [[Δt]]",
      chrono: {
        options: { ...quiet, threaded: false, program: "paint", stepPerTick: true, gil: false, dt: 0.010, stepCost: 4 * ms, paintCost: 3 * ms },
        settings: { tick: 10, delivery: 16 },
        // The click arrives during a step, as the note says (review 49, n° 7).
        actions: [[1, "démarrer", start], [65, "clic", click]],
        live: "click",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"]],
        layers: ["step", "click", "clickWait", "paint", "paintRequest", "tick"], fresh: "tick", cote: "period", stepsCote: true,
      },
    },
    {
      layer: 1,
      title: "Le temps réel et les pas dus",
      lab: 3,
      twin: ofC("La vitesse et les pas dus"),
      problem: "Un pas par tic : la balle avance à la cadence des tics, pas à celle de la montre. Qu'un tic arrive en retard, et la balle ralentit.",
      def: "La <b>vitesse</b> est le rapport demandé du temps simulé au temps réel. À chaque tic, les <b>pas dus</b> sont [[n = ⌊\\frac{r + vitesse·Δτ}{Δt}⌋]], et le reste reporté au tic suivant est [[r^{′} = r + vitesse·Δτ − n·Δt]].",
      notation: [
        ["n", "nombre de pas dus à un tic"],
        ["Δτ", "temps réel écoulé depuis le tic précédent, en millisecondes (ms)"],
        ["r", "reste : la fraction de [[Δt]] reportée du tic précédent, en millisecondes (ms) de temps simulé"],
        ["r^{′}", "reste reporté au tic suivant, en millisecondes (ms) : il y devient [[r]]"],
        ["⌊x⌋", "{partie entière} de [[x]]"],
        ["Δt", "durée d'un pas, ici en millisecondes (ms) : dans la formule, [[Δτ]], [[r]] et [[Δt]] se comptent dans la même unité"],
      ],
      text: [
        "Le tic mesure le temps réel écoulé et fait autant de pas que ce temps en demande. À ×1, tant que le calcul suit, le système suit la montre, quelle que soit la période du tic. Le moteur complet traite à part la période nulle : un pas par tic, au plus vite, sans tenir compte de la vitesse ; le code ci-dessous ne montre pas ce cas.",
      ],
      code: [
        "Ce code, comme celui des étapes suivantes, simplifie celui du moteur pour en montrer le principe. Le moteur complet, <code>QSimulationEngine</code>, apparaît à l'étape 12.",
        { code: "    @Slot()\n    def startSimulation(self) -> None:\n+        self.owed, self.last = 0.0, time.perf_counter()   # r = 0 ; Δτ compté dès le départ\n        self.timer.start({+30+})                              {+# T = 30 ms+}\n\n    @Slot()\n    def runTick(self) -> None:\n+        now = time.perf_counter()\n+        self.owed += self.speed * (now - self.last)       # r + vitesse·Δτ\n+        self.last = now\n+        for _ in range(int(self.owed // self.ball.dt)):   # n pas dus\n            self.ball.step()\n+            self.owed -= self.ball.dt                     # il reste r\n        self.update()" },
      ],
      notes: [
        "Ici, la minuterie a une période de 30 ms, au lieu des 10 ms de l'étape 4, pour que les pas d'un tic se distinguent : [[Δτ]] = 30 ms et [[Δt]] = 10 ms. À ×1, un tic doit faire avancer la balle de 30 ms simulées : trois pas, sans reste. Dans la figure, chaque tic part pile à son échéance. Un vrai tic part une fraction de milliseconde plus tard : [[r]] n'est presque jamais nul, et un tic fait parfois un pas de plus ou de moins, que le suivant compense.",
        "Un @click{clic} passe ensuite la vitesse à ×0,5. Le code ne lit <code>self.speed</code> qu'au tic : la nouvelle vitesse vaut pour tout le [[Δτ]] de ce tic, même pour les 15 ms écoulées avant le clic. Ce tic ne couvre donc que 15 ms simulées, un pas et demi : il fait un pas et garde un reste [[r]] = 5 ms. Le tic suivant couvre 5 + 15 = 20 ms : deux pas, sans reste. Les tics alternent un et deux pas. En mode animé, le curseur de vitesse la change à tout instant. Les événements simulés arrivent environ 3 ms avant un tic, et la vitesse change avant lui : ce tic applique déjà la nouvelle vitesse à tout son [[Δτ]].",
        "Sous le tic coté, chaque [[Δt]] rappelle le temps simulé d'un pas, et leur somme celui du tic : deux pas, 20 ms simulées, pour [[Δτ]] = 30 ms de temps réel. Les deux symboles se ressemblent, les deux grandeurs diffèrent : [[Δτ]] se mesure à la montre, [[Δt]] dans la simulation.",
      ],
      fresh: "les @owed{pas dus} de chaque tic, et le reste [[r]] qu'il reporte au tic suivant ; la cote [[Δτ]]",
      chrono: paintedOfC("La vitesse et les pas dus"),
    },
    {
      layer: 1,
      title: "Le retard",
      lab: 4,
      twin: ofC("Quand le calcul ne suit pas"),
      problem: "Si un pas coûte plus que sa part du tic, les pas dus s'accumulent : chaque tic en doit davantage, et la fenêtre répond de plus en plus tard. Le premier scénario de la figure, <i>sans limite</i>, le montre.",
      def: "Un tic a une <b>limite</b> : son début plus [[T]]. Passée la limite, le tic s'arrête. S'il reste des pas dus, le programme est <b>en retard</b> : les pas manquants sont abandonnés, jamais rattrapés.",
      text: [
        "Le temps simulé avance alors moins vite que la vitesse demandée, mais chaque pas reste un pas de [[Δt]].",
      ],
      code: [
        { code: "    @Slot()\n    def runTick(self) -> None:\n        now = time.perf_counter()\n+        limit = now + self.timer.interval() / 1000        # la limite du tic\n        self.owed += self.speed * (now - self.last)\n        self.last = now\n        for _ in range(int(self.owed // self.ball.dt)):\n            self.ball.step()\n            self.owed -= self.ball.dt\n+            if time.perf_counter() >= limit:              # en retard\n+                self.owed %= self.ball.dt                 # les pas manquants sont abandonnés\n+                break\n        self.update()" },
      ],
      notes: [
        "Le second scénario, <i>avec la limite</i>, prend des coûts plus lourds : [[Δt]] = 2 ms, mais un pas coûte 8,5 ms de calcul. Le premier tic couvre [[Δτ]] = 30 ms : 30 / 2 = 15 pas dus. Il vérifie l'heure après chaque pas. Après le quatrième, 4 × 8,5 = 34 ms se sont écoulées, au-delà de sa limite de 30 ms : il s'arrête. Il a fait 4 pas, les pas 1 à 4, et dépasse sa limite de 4 ms. Le tic suivant part dès la fin du premier : [[Δτ]] = 34 ms, 17 pas dus, et encore 4 faits, les pas 5 à 8. Le dessin passé entre le deuxième et le troisième allonge le [[Δτ]] du troisième : 37 ms, 18 pas dus. Le deuxième tic était dû à la limite du premier. Les suivants restent sur la grille de la minuterie, toutes les 30 ms : le troisième est dû à 93 ms, 4 ms avant la limite du deuxième. Chaque tic attend dans la file la fin du travail en cours : son pointillé va de son échéance à son traitement.",
        "Ce tic passe avant la @paintRequest{demande de dessin}, déposée après son échéance. Le dessin passe ensuite, avant le tic dû pendant ce tic. La fenêtre ne se dessine donc qu'un tic sur deux.",
      ],
      fresh: "la @deadline{limite du tic}",
      // First the fault, with the code of step 5 (option noDeadline), then the figure (doc 60, §4).
      chrono: { ...paintedOfC("Quand le calcul ne suit pas"), scenarios: [
        { label: "sans limite", options: { noDeadline: true, dt: 0.010, stepCost: 15 * ms }, freeze: 165,
          actions: [[1, "démarrer", start], [50, "clic", click], [120, "clic", click]],
          note: "Le code de l'étape 5, sans limite : [[Δt]] = 10 ms, un pas de 15 ms, un tic toutes les 30 ms. Le premier tic doit 3 pas et dure 45 ms ; le deuxième, dû pendant le premier, part à sa fin, doit 4 pas et dure 60 ms ; le troisième en doit 7. Un @click{clic} à 50 ms attend 91 ms ; celui de 120 ms attend encore au bord droit." },
        { label: "avec la limite",
          note: "Le code ci-dessus, avec la limite du tic, aux coûts que décrivent les notes : chaque tic s'arrête à sa limite, abandonne les pas qui restent, et la fenêtre se dessine." },
      ] },
    },
    {
      layer: 2,
      title: "Un pas long gèle encore la fenêtre",
      twin: ofC("Un deuxième fil : le fil du moteur"),
      problem: "Un seul pas de 40 ms suffit : pendant ce pas, le fil de l'interface ne traite aucun clic. La limite du tic n'y peut rien, un pas ne s'interrompt pas.",
      def: "Le <b>moteur de simulation</b> exécute les pas dans un second fil, le <b>fil du moteur</b>, doté de sa propre boucle d'événements et de sa propre file.",
      text: [
        "Le fil de l'interface reste libre : un clic est traité aussitôt, et la fenêtre continue de se dessiner. Le calcul n'est pas plus rapide pour autant : il a seulement lieu ailleurs.",
      ],
      code: [
        "Le tic quitte la fenêtre pour un objet du fil du moteur, avec sa minuterie, démarrée dans ce fil : ses lignes, vues à l'étape 4, changent de classe sans changer. Le calcul des pas dus ne change pas. L'appel à <code>update()</code> disparaît : un objet du fil du moteur ne touche jamais la fenêtre. L'étape 10 dit comment l'état revient.",
        { code: "+class QWorker(QObject):                      # le travailleur, qui vivra dans le fil du moteur\n+    def __init__(self, ball: Ball) -> None:\n+        super().__init__()\n+        self.ball = ball\n        self.timer = QTimer(self)            {+# enfant du travailleur : elle change de fil avec lui+}\n        self.timer.setTimerType(Qt.TimerType.PreciseTimer)\n        self.timer.timeout.connect(self.runTick)\n\n    @Slot()\n+    def startTicks(self) -> None:            # s'exécute dans le fil du moteur\n        self.timer.start({+16+})                 {+# T = 16 ms, la période de la figure+}\n\n    @Slot()\n    def runTick(self) -> None:               {+# les pas dus, comme avant, sans update()+}\n        ...\n\n+thread = QThread()                           # le fil du moteur, avec sa boucle d'événements\n+worker = QWorker(ball)\n+worker.moveToThread(thread)                  # ses événements vont dans la file de ce fil\n+thread.started.connect(worker.startTicks)    # au démarrage du fil, startTicks() s'y exécute\n+thread.start()                               # démarre le fil" },
      ],
      notes: [
        "Le fil de l'interface ne fait plus de pas. Chacun de ses blocs de @slot{réception} répond à un @arrowUp{avis du moteur}, un {signal} qui annonce un nouvel état à montrer ; l'étape 10 le détaille. La réception appelle <code>update()</code> : une @paintRequest{demande de dessin}, puis le @paint{dessin}.",
        "Pour livrer l'état, le moteur en fait une copie et la dépose dans une case : les étapes 8 et 9 les dessinent.",
      ],
      fresh: "un deuxième couloir : le fil du moteur",
      chrono: chronoOfC("Un deuxième fil : le fil du moteur"),
    },
    {
      layer: 2,
      title: "L'instantané",
      twin: ofC("L'instantané"),
      problem: "L'interface dessinerait la balle pendant que le moteur la modifie : une image faite de deux états.",
      def: "Un <b>instantané</b> réunit, après les pas du moteur, une copie {figée} de l'état et l'horloge du moteur : le temps simulé et le nombre de pas atteints. Une fois créé, il ne change plus.",
      text: [
        "L'interface ne lit jamais l'état de la simulation, seulement des instantanés.",
        "Cette copie est l'<b>état figé</b>, que la simulation rend par sa méthode <code>frozenState()</code> : <code>return BallState(self.h, self.v)</code>, une copie qui ne calcule rien. Le travailleur l'emballe dans l'instantané, avec le temps simulé et le nombre de pas qu'il compte ; l'étape suivante montre où.",
      ],
      code: [
        { code: "+@dataclass(frozen=True)\n+class BallState:                           # l'état figé de la balle, une copie qui ne change plus\n+    h: float                               # la hauteur, en m\n+    v: float                               # la vitesse verticale, en m/s\n\n+@dataclass(frozen=True)\n+class Snapshot:                            # l'instantané : l'état figé, avec l'horloge du moteur\n+    time: float                            # le temps simulé, en s\n+    stepCount: int                        # le nombre de pas depuis le départ\n+    dt: float                              # le pas de temps, en s\n+    state: BallState                       # l'état figé" },
      ],
      notes: [
        "Le moteur dépose chaque instantané dans une case, dessinée à l'étape suivante ; l'interface l'y prend à chaque @slot{réception}.",
      ],
      fresh: "les blocs @copy{copie} : la fabrication d'un instantané",
      chrono: chronoOfC("L'instantané"),
    },
    {
      layer: 2,
      title: "La case",
      twin: ofC("La case"),
      problem: "Le moteur produit un instantané à chaque tic. S'il les envoyait tous, un à un, l'interface devrait les recevoir tous : dès que le moteur les produit plus vite qu'elle ne les reçoit, ils s'accumulent dans sa file, et l'image montre un état de plus en plus vieux. Le dernier scénario de la figure, <i>une case qui garde tout</i>, le montre.",
      def: "La <b>case</b> est le seul chemin des instantanés d'un fil à l'autre. Elle contient au plus un instantané. Un {verrou} la protège : un dépôt et une prise ne se chevauchent jamais.",
      text: [
        "Un dépôt remplace l'instantané présent, même s'il n'a pas été pris. Rien ne s'accumule : au plus un instantané attend l'interface, le plus récent. La prise vide la case ; l'instantané se lit ensuite sans verrou, car il ne change plus.",
      ],
      code: [
        { code: "+class SnapshotMailbox:                    # la case\n+    def put(self, snapshot) -> None:       # fil du moteur\n+        with self.__lock:\n+            self.__snapshot = snapshot     # remplace le précédent, pris ou non\n\n+    def take(self):                        # fil de l'interface\n+        with self.__lock:\n+            snapshot, self.__snapshot = self.__snapshot, None\n+            return snapshot\n\nclass QWorker(QObject):\n    @Slot()\n    def runTick(self) -> None:\n        ...                               # les pas dus ; self.stepCount et self.time les comptent\n+        snapshot = Snapshot(self.time, self.stepCount, self.ball.dt, self.ball.frozenState())   # l'instantané\n+        self.mailbox.put(snapshot)        # le dépôt, après les pas du tic" },
      ],
      notes: [
        "Un même numéro suit l'instantané : dans le pas qui l'a produit, dans la case, puis dans le dessin qui l'affiche. La case ne fait rien d'elle-même : chaque fil y accède à son tour, sous le verrou. Après une prise, elle est vide ; l'instantané n'est pas détruit, il est passé à l'interface.",
        "Chaque prise a lieu dans une réception, en réponse à un avis du moteur, tous deux déjà dessinés ; l'étape suivante détaille cet échange.",
      ],
      fresh: "le couloir de la case : l'instantané qu'elle contient, avec le numéro de son pas ; le @put{dépôt} par le moteur et la @take{prise} par l'interface, un trait épais terminé par un carré au bord de la case : un accès sous le verrou, de la couleur du fil qui agit ; un rectangle en teinte désactivée, sans numéro, quand elle est @boxEmpty{vide} ; un instantané @lost{remplacé sans avoir été pris}, barré ; dans le dernier scénario, ×n : le nombre d'instantanés d'une file qui garderait tout",
      // The scenarios of route c, then two of this route (doc 60, §4): a reception slower than the
      // tick, with the real box, then with a box that would keep every snapshot (option queueAll,
      // never in the engine): the counterfactual that justifies a box of one place.
      chrono: { ...chronoOfC("La case"), scenarios: [...chronoOfC("La case").scenarios,
        { label: "réception lente", options: { slotCost: 15 * ms }, freeze: 200,
          note: "Chaque @slot{réception} dure ici 15 ms, plus que la période du tic, 10 ms : une interface qui met à jour une courbe à chaque instantané, par exemple. Le dessin dure toujours 22 ms. La case remplace ce que l'interface n'a pas eu le temps de prendre, et chaque réception prend le plus récent. La fenêtre se dessine toutes les 52 ms, deux réceptions et un dessin ; chaque dessin commence une vingtaine de millisecondes après le dépôt de son instantané." },
        { label: "une case qui garde tout", options: { slotCost: 15 * ms, queueAll: true }, freeze: 200,
          note: "Une case qui n'existe pas dans le moteur : une file qui garde chaque instantané et envoie un avis pour chacun, aux réglages du scénario précédent. La case porte ×n, le nombre d'instantanés qui attendent ; chaque réception prend le plus ancien. Le moteur en dépose un toutes les 10 ms, l'interface en prend un toutes les 15 ms : la file s'allonge jusqu'à 8. Les réceptions prennent les pas dans l'ordre, un à un : la dernière, au bord droit, prend le pas 10, quand le moteur en est au pas 17. La @paintRequest{demande de dessin} passe après les avis déjà en file : après le dessin du pas 3, à 85 ms, la fenêtre ne se dessine plus jusqu'au bord droit. Chaque dessin attend tout l'arriéré, de plus en plus long." },
      ] },
    },
    {
      layer: 2,
      title: "La livraison",
      twin: ofC("La livraison et le dessin"),
      problem: "L'interface ne sait pas quand un instantané l'attend dans la case.",
      def: "La <b>livraison</b> se fait en deux temps. Après un dépôt, le fil du moteur émet un <b>avis</b>, un {signal} qui ne porte aucune donnée. Le fil de l'interface traite l'avis : il prend l'instantané dans la case.",
      text: [
        "Entre deux fils, Qt établit une {connexion en file} : l'émission dépose un événement dans la file de l'interface, traité à son tour, comme un clic.",
        "Ces figures montrent le <b>flux poussé</b> : le moteur dépose après chaque tic qui a fait un pas. Dans ce flux, il n'émet un avis que si la case était vide avant son dépôt : un avis attend au plus dans la file, tant que l'interface prend la case à chaque avis. La prise lit le contenu présent, peut-être plus récent que celui qui a envoyé l'avis. Entre deux images, la simulation a souvent fait plusieurs pas.",
        "Le flux poussé est l'un des trois flux de livraison que le moteur offre. Les deux autres, le flux tiré et le flux synchrone, sont présentés à la partie 4, avec ce qui les distingue. Par défaut, le moteur part en flux tiré, avec une période de livraison de 16 ms, présentée à l'étape 16. Les figures de la partie 3 et du début de la partie 4 gardent pourtant le flux poussé, au plus vite : le plus simple des trois.",
      ],
      code: [
        { code: "class SnapshotMailbox:\n    def put(self, snapshot) -> {+bool+}:       {+# vrai : il faut un avis+}\n        with self.__lock:\n            self.__snapshot = snapshot\n+            notify, self.__pending = not self.__pending, True   # flux poussé\n+        return notify\n\n    def take(self):\n        with self.__lock:\n            snapshot, self.__snapshot = self.__snapshot, None\n+            self.__pending = False         # le prochain dépôt avertira\n            return snapshot\n\nclass QWorker(QObject):\n+    deliveryReady = Signal()              # l'avis du moteur, sans donnée\n\n    @Slot()\n    def runTick(self) -> None:\n        ...                               # les pas dus, puis l'instantané\n        {+if+} self.mailbox.put(snapshot){+:+}\n+            self.deliveryReady.emit()\n\nclass QBallWindow(QWidget):\n    @Slot()\n+    def deliverSnapshot(self) -> None:    # fil de l'interface\n+        snapshot = self.mailbox.take()\n+        if snapshot is not None:\n+            self.view.showSnapshot(snapshot)\n\n+worker.deliveryReady.connect(window.deliverSnapshot)   # deux fils : connexion en file" },
      ],
      notes: [
        "La réception passe l'instantané à la vue, qui appelle <code>update()</code> : une @paintRequest{demande de dessin}, comme à l'étape 4. Le dessin suit quand la boucle la retire de la file. La file de l'interface est dessinée sur deux lignes : au-dessus de son couloir, ce qui vient de l'extérieur ou du fil lui-même (clics, demandes de dessin) ; au-dessous, les signaux du moteur. C'est une seule file : la boucle en retire les événements un à un, quelle que soit leur ligne.",
      ],
      fresh: "l'@arrowUp{avis du moteur} : une flèche à l'instant de l'émission, un point à son arrivée dans la file de l'interface, puis son attente ; la @slot{réception}, qui fait la prise",
      chrono: chronoOfC("La livraison et le dessin"),
    },
    {
      layer: 2,
      title: "Le GIL",
      twin: ofC("Le GIL"),
      problem: "Deux fils, et pourtant le calcul n'est pas plus rapide, parfois même plus lent.",
      def: "Le <b>GIL</b> (<i lang=\"en\">Global Interpreter Lock</i>) est le {verrou} de l'{interpréteur} Python : dans {CPython}, l'interpréteur de référence, un seul fil exécute du code Python à la fois. Une version sans GIL existe depuis Python 3.13, à installer exprès ; la version ordinaire le garde.",
      text: [
        "Un fil qui attend son tour obtient le verrou quand l'autre le relâche. Après 5 ms d'attente, il le réclame, et l'autre le rend entre deux instructions Python ; un long appel en C qui garde le verrou n'est pas interrompu. {numpy} relâche le verrou pendant ses calculs, quand les tableaux sont assez grands.",
      ],
      code: [
        "Avec plusieurs balles, les grandeurs deviennent des tableaux : le pas se calcule dans numpy.",
        { code: "    def step(self) -> None:\n+        # numpy calcule sur tout le tableau, sans le verrou si le tableau est assez grand.\n        self.v -= 9.81 * self.dt\n        self.h += self.v * self.dt\n+        ...                               # le rebond par np.where : un if ne s'applique pas à un tableau" },
      ],
      notes: [
        "Dans la figure, trois quarts de chaque pas se passent dans numpy, sans le verrou.",
        "La partie numpy d'un pas est éclaircie. Pendant elle, le moteur ne tient pas le verrou : le dessin avance à côté d'elle, et les deux fils travaillent ensemble. Un tic qui arrive pendant un dessin attend le verrou, puis le réclame au bout de 5 ms, de 94 à 99 ms par exemple. Le dessin s'interrompt alors pendant la partie Python du pas, et reprend dès sa partie numpy. Un dessin qui finit avant les 5 ms rend le verrou de lui-même. La figure suppose un dessin écrit en Python. Mesuré sous PySide6 : les appels de <code>QPainter</code> qui tracent une ligne, une ellipse, un texte ou un rectangle relâchent le verrou ; ceux qui tracent un chemin (<code>drawPath()</code>, <code>fillPath()</code>) ou une image (<code>drawImage()</code>) le gardent. Pendant un dessin fait des premiers, le moteur prend le verrou au prochain appel, sans attendre 5 ms, et c'est le dessin qui attend.",
      ],
      fresh: "un contour pointillé : un fil prêt qui @gil{attend le GIL} ; la @numpy{partie numpy d'un pas}, éclaircie, qui rend le GIL",
      chrono: chronoOfC("Le GIL"),
    },
    {
      layer: 3,
      title: "Les commandes",
      twin: ofC("Les commandes"),
      problem: "L'interface ne doit jamais appeler la simulation : elle vit dans l'autre fil. Comment démarrer, mettre en pause, réinitialiser ?",
      def: "Une <b>commande</b> est un {signal} que le fil de l'interface émet vers le fil du moteur, par une {connexion en file} : le mécanisme de l'avis, dans l'autre sens.",
      text: [
        "Le moteur, <code>QSimulationEngine</code>, réunit tout ce qui précède. Ses commandes sont la seule façon de le piloter ; il les lit entre deux tics, jamais au milieu d'un tic.",
      ],
      code: [
        { code: "+engine = QSimulationEngine(Ball(), window)   # le moteur : tout ce qui précède, fourni\n+engine.snapshotReady.connect(view.showSnapshot)   # chaque instantané reçu va à la vue\n\n+# Chaque commande attend dans la file du moteur.\n+engine.start()                               # démarrer\n+engine.pause()                               # mettre en pause\n+engine.stepOnce()                            # un pas, à l'arrêt\n+engine.reset()                               # réinitialiser" },
      ],
      notes: [
        "Le bloc de l'interface porte le nom de l'action, dans un cadre à côté de lui s'il est trop étroit ; une réception n'a pas ce cadre. La commande <i>démarrer</i> vient du @code{code de l'application}, la <i>pause</i> d'un @click{clic} : le moteur ne voit que l'appel de méthode, quel qu'en soit le déclencheur.",
        "La commande <i>démarrer</i>, au début, est traitée aussitôt : le fil du moteur était libre. Le moteur répond par un @arrowUp{signal d'état de marche}. Le @click{clic} de pause attend d'abord, dans la file de l'interface, la fin d'un dessin, puis celle de la réception d'un avis arrivé avant lui. La <i>pause</i> attend ensuite dans la file du moteur la fin du tic en cours. Le moteur dépose alors un dernier instantané, que l'interface prend ensuite : plus aucun tic, plus aucun dépôt.",
        "La file du moteur aussi a deux lignes : les commandes arrivent une ligne au-dessus de son couloir ; juste au-dessus, l'attente d'un tic en retard, comme à l'étape 7. C'est une seule file.",
      ],
      fresh: "les @arrowDown{commandes} : une flèche à l'instant de l'émission, un point à leur arrivée dans la file du moteur, puis leur attente",
      chrono: chronoOfC("Les commandes"),
    },
    {
      layer: 3,
      title: "Les trois états de marche",
      twin: ofC("Les trois états de marche"),
      problem: "Une {exception} dans <code>step()</code> : le moteur ne doit ni planter, ni continuer comme si de rien n'était.",
      def: "Le moteur est toujours dans un de trois <b>états de marche</b> : Arrêté, En marche, Erreur. Une <b>transition</b> le fait passer de l'un à l'autre, en réponse à une commande ou à une exception.",
      text: [
        "Après une exception, le moteur passe à Erreur et s'arrête. Seule la réinitialisation sort de l'erreur.",
      ],
      code: [
        { code: "+# Le panneau de commande, fourni, fait lui-même ces branchements à sa construction.\n+engine.runStateChanged.connect(panel.showRunState)   # l'état de marche : Arrêté, En marche, Erreur\n+engine.errorOccurred.connect(panel.showError)        # le message de l'exception" },
      ],
      notes: [
        "Dans la figure : <i>démarrer</i>, une exception, puis <i>réinitialiser</i>. Chaque transition part du fil du moteur par un @arrowUp{signal d'état de marche} ; l'exception, aussi par un @arrowUp{signal d'erreur}, qui porte son message.",
      ],
      fresh: "la @states{bande des états de marche}, un trait sous le couloir du moteur, et le diagramme des états de marche, où l'état de marche du fil du moteur est encadré d'un trait épais",
      states: true,
      chrono: chronoOfC("Les trois états de marche"),
    },
    {
      layer: 3,
      title: "Le flux tiré",
      twin: ofC("Le flux tiré"),
      problem: "Dans le flux poussé des étapes 9 et 10, le moteur copie l'état à chaque tic. Avec un tic plus court qu'un dessin, l'écran n'en montre qu'une copie sur trois ou quatre : les autres ont coûté pour rien, et la case a remplacé la plupart d'entre elles. Le premier scénario de la figure, <i>flux poussé</i>, le montre.",
      def: "Dans le <b>flux tiré</b>, l'interface décide : elle émet une <b>demande</b>, un {signal} vers le fil du moteur. Au plus vite, comme dans la figure, elle l'émet à la fin de chaque réception. En marche, le moteur ne copie l'état que pour répondre à une demande.",
      text: [
        "Le moteur traite la demande entre deux tics. S'il a fait un pas depuis sa dernière copie, il copie aussitôt ; sinon, il copie après son prochain pas. En marche, une seule demande est en route à la fois : chaque dépôt envoie un avis, et aucun instantané n'est remplacé. Une pause, un pas ou une réinitialisation publient aussi, dans tous les flux.",
        "C'est le flux par défaut du moteur : l'application n'a rien à écrire pour l'avoir. Avec la période de livraison par défaut, présentée à l'étape 16, l'interface demande à chaque réveil d'une minuterie, plutôt qu'à la fin de chaque réception.",
      ],
      code: [
        { code: "class QBallWindow(QWidget):\n    @Slot()\n    def deliverSnapshot(self) -> None:    # fil de l'interface\n        snapshot = self.mailbox.take()\n        if snapshot is not None:\n            self.view.showSnapshot(snapshot)\n+        self.snapshotRequested.emit()      # flux tiré : la demande suivante\n\nclass QWorker(QObject):\n    @Slot()\n    def runTick(self) -> None:\n        ...                               # les pas dus, sans copie\n+        if self.requested:                 # flux tiré : la demande en attente\n+            self.publish()\n\n    @Slot()\n+    def deliverOnDemand(self) -> None:    # fil du moteur, entre deux tics\n+        if self.stepCount == self.publishedStep:\n+            self.requested = True          # rien de neuf : après le prochain pas\n+        else:\n+            self.publish()                 # copie, dépôt, avis\n\n+engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.OnDemand)   # le flux tiré, le défaut" },
      ],
      notes: [
        "Les deux scénarios ont les mêmes réglages : tic de 10 ms, dessin de 30 ms. En flux tiré, les @copy{copies} ne suivent plus les tics, mais les @request{demandes}. En mode animé, le bouton Poussé rend les copies de chaque tic.",
      ],
      fresh: "la @request{demande d'instantané} : une flèche de l'interface vers le moteur, un point à son arrivée dans la file du moteur, puis son attente",
      // First the fault, the pushed flow at the same settings, then the figure (doc 60, §4).
      chrono: { ...chronoOfC("Le flux tiré"), scenarios: [
        { label: "flux poussé", settings: { policy: "Latest" },
          note: "Le flux poussé des étapes 9 et 10 : une @copy{copie} après chaque tic, douze dans la fenêtre. L'interface n'en dessine que trois, les pas 3, 6 et 9. Les autres ne sont jamais dessinées : la case en remplace sept sans qu'elles soient prises ; celle du pas 2, prise, est supplantée par celle du pas 3 avant le dessin ; celle du pas 12 attend au bord droit." },
        { label: "flux tiré",
          note: "Le flux tiré : quatre copies dans la fenêtre, une par @request{demande}, et aucune remplacée. L'interface dessine les pas 1, 3 et 6 ; le dépôt du dernier attend sa réception au bord droit." },
      ] },
    },
    {
      layer: 3,
      title: "Le flux synchrone",
      twin: ofC("Le flux synchrone"),
      problem: "Pour suivre un calcul pas à pas, ou le déboguer, il faut voir chaque pas, sans en sauter un seul. Les deux flux précédents en sautent : en poussé, la case remplace ; en tiré, le moteur ne copie que sur demande.",
      def: "Dans le <b>flux synchrone</b>, le moteur fait un seul pas par tic, puis il copie, arrête sa minuterie et dépose. Après sa réception, l'interface émet un <b>accusé de réception</b>, un {signal} vers le fil du moteur. L'accusé relance la minuterie.",
      text: [
        "Chaque pas est livré, dans l'ordre : les numéros dessinés se suivent. En échange, la simulation avance à la cadence de l'interface, et le temps simulé ne suit plus la montre.",
      ],
      code: [
        { code: "class QWorker(QObject):\n    @Slot()\n    def runTick(self) -> None:\n+        self.ball.step()                   # flux synchrone : un seul pas\n+        self.publish()                     # copie, arrêt de la minuterie, dépôt, avis\n\n    @Slot(int)\n+    def acknowledgeSnapshot(self, stepCount: int) -> None:   # fil du moteur\n+        if stepCount == self.publishedStep:\n+            self.timer.start(self.tickPeriodMs)   # le tic suivant, une période plus tard\n\nclass QBallWindow(QWidget):\n    @Slot()\n    def deliverSnapshot(self) -> None:    # fil de l'interface\n        snapshot = self.mailbox.take()\n        if snapshot is not None:\n            self.view.showSnapshot(snapshot)\n+            self.acknowledgeRequested.emit(snapshot.stepCount)   # l'accusé\n\nengine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.{+Lockstep+})" },
      ],
      notes: [
        "Dans la figure, mêmes réglages qu'à l'étape précédente : trois ou quatre pas en 120 ms, au lieu d'une douzaine. Après chaque dépôt, la @timerOff{minuterie arrêtée} n'envoie aucun réveil jusqu'à l'@ack{accusé}.",
      ],
      fresh: "l'@ack{accusé de réception}, une flèche de l'interface vers le moteur, et la @timerOff{minuterie arrêtée}, en pointillé sur la ligne des réveils",
      chrono: chronoOfC("Le flux synchrone"),
    },
    {
      layer: 3,
      title: "La période de livraison",
      lab: 6,
      twin: ofC("La période de livraison"),
      problem: "Au plus vite, l'interface reçoit jusqu'à un instantané par tic, en flux poussé comme en flux tiré. Un écran à 60 Hz ne se redessine pourtant que toutes les 16,7 ms : les réceptions en trop occupent le fil de l'interface pour rien.",
      def: "La <b>période de livraison</b> est l'intervalle d'une minuterie du fil de l'interface. À chaque réveil, en flux tiré, l'interface émet une demande, si aucune n'attend déjà sa réponse ; en flux poussé, elle prend elle-même la case.",
      text: [
        "En flux poussé avec une période, l'interface ignore les avis. En flux synchrone, la période n'a aucun effet. Le moteur part avec une période de 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms) : l'application n'a rien à écrire pour l'avoir. Pour un autre écran, la fonction <code>periodForRate()</code>, de <code>edustem.pyside6.simulab.core</code>, convertit la fréquence que lit le panneau de commande.",
      ],
      code: [
        { code: "class QBallWindow(QWidget):\n    @Slot()\n    def deliverSnapshot(self) -> None:    # fil de l'interface\n        ...\n        self.view.showSnapshot(snapshot)\n+        if self.deliveryPeriodMs == 0:       # au plus vite seulement\n            self.snapshotRequested.emit()\n\n    @Slot()\n+    def pollDelivery(self) -> None:       # réveil de la minuterie, fil de l'interface\n+        if not self.requestPending:        # flux tiré : une demande à la fois\n+            self.snapshotRequested.emit()\n\n+window.deliveryTimer.timeout.connect(window.pollDelivery)\n+window.deliveryTimer.start(16)       # la période de livraison, en millisecondes\n\n+# avec le moteur, facultatif : la période réglée sur l'écran du panneau\n+engine.setDeliveryPeriod(periodForRate(panel.refreshRate()))" },
      ],
      notes: [
        "Dans la figure, flux tiré, tic de 10 ms, période de 16 ms : l'interface ne demande qu'à chaque @poll{réveil de sa minuterie}. En mode animé, le bouton <i>au plus vite</i> rend une réception par tic.",
        "Un réglage du flux ou de la période de livraison ne livre rien pendant son appel. L'interface se poste une @drain{livraison}, traitée au tour de boucle suivant : elle prend ce qui attend dans la case et le livre, ou ne fait rien si la case est vide.",
      ],
      fresh: "le @poll{réveil de la minuterie de l'interface}, un triangle bleu sur son couloir, comme le réveil du tic sur celui du moteur",
      chrono: chronoOfC("La période de livraison"),
    },
    {
      layer: 3,
      title: "Vue d'ensemble",
      lab: 1,
      twin: ofC("Vue d'ensemble"),
      text: [
        "Du programme naïf au moteur : la simulation garde son état et ses pas ; le moteur fournit le reste. Il part en flux tiré, avec une période de livraison de 16 ms : l'application n'a rien à régler pour ce comportement. En mode animé, les boutons <i>Flux</i> et <i>Livraison</i> changent ces réglages en direct.",
        "Pour suivre une livraison du flux tiré, de gauche à droite : le @poll{réveil de la minuterie de l'interface}, la @request{demande d'instantané}, la @copy{copie}, le @put{dépôt}, l'@arrowUp{avis}, la @slot{réception} et sa @take{prise}, puis le @paint{dessin}.",
      ],
      code: [
        { code: "+class Ball(Simulation[BallState]):         # ce qui s'écrit : dt, reset(), step(), frozenState()\n    ...\n\nengine = QSimulationEngine(Ball(), window)   # le moteur : tout ce qui précède, fourni\nengine.snapshotReady.connect(view.showSnapshot)   # chaque instantané reçu va à la vue\n+panel = QSimulationControlPanel(engine)    # le panneau de commande, fourni\n+# Flux tiré et période de livraison de 16 ms : les réglages par défaut, rien à écrire." },
      ],
      fresh: "aucun : tout est là",
      states: true,
      chrono: chronoOfC("Vue d'ensemble"),
    },
  ];

  // Part 5, "Brancher sa simulation": the steps of layer 5 of route c, the same content in both
  // routes (decision of the teacher, doc 18, task 4). Only the opening differs: this route states
  // the problem in one sentence, before the definition that route c opens with.
  // A concrete problem (doc 31, n° 17): two lines that everyone writes, whose order is not obvious.
  const Opening = "Un <code>print()</code> dans <code>step()</code> de la simulation, un autre dans <code>paintState()</code> de la vue : lequel s'affiche d'abord, et depuis quel fil ? Le moteur est fourni, avec une classe de base pour la vue ; il reste à écrire la simulation, le dessin de la vue et leur branchement, et à savoir où et quand chacune de leurs méthodes s'exécute.";
  // The code of these steps marks what is new in route c (doc 18, task 12, n° 12). This route has
  // already shown some of it: those lines lose their mark, or keep it on their new part only. Each
  // entry is [line of route c, line of this route]; a line not found is an error, so that the two
  // routes never drift apart in silence.
  const SeenInB = {
    "Ce qui s'écrit et ce qui est fourni": [
      ["+@dataclass(frozen=True)", "@dataclass(frozen=True)"],
      ["+class BallState:                           # l'état figé de la balle, une copie qui ne change plus", "class BallState:                           # l'état figé de la balle, une copie qui ne change plus"],
      ["+    h: float                               # la hauteur, en m", "    h: float                               # la hauteur, en m"],
      ["+    v: float                               # la vitesse verticale, en m/s", "    v: float                               # la vitesse verticale, en m/s"],
      ["+class Ball(Simulation[BallState]):         # une simulation dont l'état figé est un BallState", "class Ball(Simulation[BallState]):         {+# une simulation dont l'état figé est un BallState+}"],
      ["+    def step(self) -> None: ...            # fil du moteur, un pas", "    def step(self) -> None: ...            {+# fil du moteur, un pas+}"],
      ["+    def frozenState(self) -> BallState: ...  # fil du moteur, une copie figée", "    def frozenState(self) -> BallState: ...  {+# fil du moteur, une copie figée+}"],
    ],
    "La construction du moteur": [
      // The main window of this route is a class since step 3.
      ["+window = QWidget()                               # la fenêtre principale", "+window = QBallWindow()                           # la fenêtre principale, celle des étapes précédentes\n+# Sa balle et sa minuterie (étapes 3 à 6) ont passé au travailleur à l'étape 7 ; le moteur fait les pas, la vue dessine."],
      // The step of the shutdown is 22 in this route (27 in route c).
      ["+window.engine = engine                           # gardé par la fenêtre, pour l'arrêt (étape 27)", "+window.engine = engine                           # gardé par la fenêtre, pour l'arrêt (étape 22)"],
      ["+engine = QSimulationEngine(simulation, window)   # enfant de la fenêtre ; démarre son fil", "engine = QSimulationEngine({+simulation+}, window)   {+# enfant de la fenêtre ; démarre son fil+}"],
      ["+engine.snapshotReady.connect(view.showSnapshot)  # chaque instantané reçu va à la vue", "engine.snapshotReady.connect(view.showSnapshot)  # chaque instantané reçu va à la vue"],
    ],
    "Une commande, de bout en bout": [
      ["+engine.start()                 # rend la main ; startRunning() suit, fil du moteur", "engine.start()                 {+# rend la main ; startRunning() suit, fil du moteur+}"],
      ["+engine.pause()                 # après le tic en cours ; publie l'état atteint", "engine.pause()                 {+# après le tic en cours ; publie l'état atteint+}"],
    ],
    "L'erreur et l'arrêt": [
      ["+panel = QSimulationControlPanel(engine)   # le panneau, fourni : il se branche lui-même au moteur", "panel = QSimulationControlPanel(engine)   {+# le panneau, fourni : il se branche lui-même au moteur+}"],
      ["+# Pour l'arrêt, la fenêtre principale devient une classe : main() crée window = QBallWindow(),", "+# La fenêtre principale, la classe des étapes précédentes, reçoit la méthode de l'arrêt."],
      ["+# à la place de QWidget(). Elle garde le moteur dans self.engine, que main() range (étape 24).", "+# Elle garde le moteur dans self.engine, que main() range (étape 19)."],
      ["+class QBallWindow(QWidget):", "class QBallWindow(QWidget):"],
    ],
  };
  // A step may have several blocks of code: each line is looked for in all of them.
  const codeInB = (step) => {
    if (!step.code) return step.code;
    const parts = step.code.map((part) => (typeof part === "string" ? part : { lines: part.code.split("\n") }));
    for (const [ofRouteC, ofRouteB] of SeenInB[step.title] || []) {
      const part = parts.find((part) => typeof part !== "string" && part.lines.includes(ofRouteC));
      if (!part) throw new Error(`route b, "${step.title}": no line "${ofRouteC}" in the code of route c`);
      part.lines[part.lines.indexOf(ofRouteC)] = ofRouteB;
    }
    return parts.map((part) => (typeof part === "string" ? part : { code: part.lines.join("\n") }));
  };
  for (const [i, step] of RouteC.Steps.filter((s) => s.layer === 4).entries()) {
    Steps.push({ ...step, code: codeInB(step), twin: ofC(step.title), ...(i === 0 ? { problem: Opening } : {}) });
  }

  // For each step of route c, the step of this route that shows the same notion, by their titles;
  // TwinsOfC gives their numbers, in the order of route c.
  const TwinTitles = new Map([
    ["L'état", "L'état et le pas"],
    ["Le pas", "L'état et le pas"],
    ["Le temps simulé", "Le temps réel et les pas dus"],
    ["Le fil d'exécution et le chronogramme", "La boucle naïve"],
    ["La boucle d'événements et sa file", "La fenêtre gèle"],
    ["Le tic", "La minuterie : le tic"],
    ["La vitesse et les pas dus", "Le temps réel et les pas dus"],
    ["Quand le calcul ne suit pas", "Le retard"],
    ["Le fil de l'interface", "La minuterie : le tic"],
    ["Un calcul long dans le fil de l'interface", "Un pas long gèle encore la fenêtre"],
    ["Un deuxième fil : le fil du moteur", "Un pas long gèle encore la fenêtre"],
    ["L'instantané", "L'instantané"],
    ["La case", "La case"],
    ["La livraison et le dessin", "La livraison"],
    ["Les commandes", "Les commandes"],
    ["Les trois états de marche", "Les trois états de marche"],
    ["Le flux poussé", "La livraison"],
    ["Le flux tiré", "Le flux tiré"],
    ["Le flux synchrone", "Le flux synchrone"],
    ["La période de livraison", "La période de livraison"],
    ["Le GIL", "Le GIL"],
    ["Vue d'ensemble", "Vue d'ensemble"],
    ...RouteC.Steps.filter((s) => s.layer === 4).map((s) => [s.title, s.title]),
  ]);
  const TwinsOfC = RouteC.Steps.map((step) => {
    const twin = Steps.findIndex((own) => own.title === TwinTitles.get(step.title));
    if (twin < 0) throw new Error(`no twin in route b for "${step.title}"`);
    return twin + 1;
  });

  return { Layers, Steps, TwinsOfC };
}));
