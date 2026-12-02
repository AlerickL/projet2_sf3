/*
 * The route "c": the fundamentals by layers of abstraction. The system and
 * its evolution, its execution in a Qt application, the engine with two
 * threads. Each layer opens with the problem it solves.
 *
 * A step is a set of blocks, each shown under a standard mark of the margin
 * (explainer.js, Marks): def, notation, text (what holds for any system),
 * example (what holds for the ball only), fresh and notes (how to read the
 * figure). In the texts:
 *   [[...]]     a formula, rendered in MathML (explainer.js, mathml);
 *   @layer{...} the label of a figure element, as a chip of its legend colour;
 *   {term}      a word explained by a tooltip (terms.js); {shown|term} too.
 *
 * chrono: { options, settings, actions: [[atMs, label, action]], effects: [[atMs, fn]], live (the action
 *           offered by the live mode: click, speed, commands, states, overview; explainer.js, LiveKinds),
 *           freeze (ms), window (ms), lanes, layers, fresh (the new layer),
 *           freshSkip (the first signals of the new kind left unmarked, when they are unreadable),
 *           openAtStart (a view shorter than the window, a phone's, opens on its start: the step is
 *           about the origin; doc 44, n° 10),
 *           phoneEnd (ms: a view shorter than the window opens ending there, on the passage the
 *           text describes; task 13, n° 6) }
 * lab: n, on a step about a rate: a link under its figure to situation n of the laboratory of the
 *      rates (timing.js, T-353).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.RouteC = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const ms = 1000;
  const start = (e) => e.start();
  const click = () => {};   // a click handled by the interface alone: no command to the engine
  // Whole blocks and visible clicks. A layer not drawn yet must cost less than 1 ms, so that no
  // hidden work makes a lane look free; the reception becomes visible (2 ms) once it is introduced.
  const quiet = { numpyShare: 0, clickCost: 2 * ms, slotCost: 0.2 * ms, copyCost: 0.6 * ms };
  const shown = { ...quiet, slotCost: 2 * ms };
  // The flows compared on one scenario: a short tick, a long drawing. Many ticks per image: the
  // pushed flow copies at each of them, the pulled flow only on request, the synchronous flow
  // makes one step per tick and waits for each acknowledgement.
  const flows = { ...shown, gil: false, dt: 0.010, stepCost: 2 * ms, copyCost: 2 * ms, paintCost: 30 * ms };
  const flowLayers = ["step", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp", "click", "clickWait", "arrowDown", "states"];

  // Each layer answers a question that the previous one leaves open (`question`, shown when the
  // layer opens), and closes on what it leaves open (`passage`, after the figure of its last
  // step). Route b closes its parts on the same passages. `group` opens a group of layers in the
  // map: understanding the engine, then using it.
  const Layers = [
    { title: "Le système et son évolution", short: "Le système", group: "Comprendre",
      question: "Qu'est-ce qui évolue, et selon quelle règle ?",
      passage: "Un programme doit exécuter ces pas. Dans une fenêtre, à quelle cadence, et sans l'empêcher de répondre ?" },
    { title: "L'exécution dans une application Qt", short: "L'exécution",
      question: "Comment exécuter ces pas dans une fenêtre qui répond ?",
      passage: "Un pas long occupe tout le fil de l'interface, et rien ne l'interrompt. Le calcul doit en sortir." },
    { title: "Le moteur à deux fils", short: "Le moteur",
      question: "Comment confier le calcul à un autre fil, et comment son état revient-il à l'interface ?",
      passage: "L'interface reçoit des instantanés, mais ne décide encore de rien : ni du départ, ni de l'arrêt, ni du moment d'une copie." },
    { title: "Piloter le moteur", short: "Le pilotage", group: "S'en servir",
      question: "Comment piloter le moteur, et qui décide du moment d'une livraison ?",
      passage: "Tout ceci est fourni. Que reste-t-il à écrire, et dans quel fil chaque méthode écrite s'exécute-t-elle ?" },
    { title: "Brancher sa simulation", short: "Le branchement",
      question: "Que reste-t-il à écrire, et dans quel fil, à quel moment, chaque méthode s'exécute-t-elle ?",
      passage: "Chaque méthode écrite a désormais son fil et son moment. Le guide interactif du moteur prend le relais : on y écrit une simulation, et on la branche." },
  ];

  const Steps = [
    {
      layer: 0,
      title: "L'état",
      def: "L'<b>état</b> d'un {système dynamique} à l'instant [[t]] est l'ensemble des grandeurs qui suffisent à déterminer son évolution. Rangées en colonne, elles forment le vecteur d'état.",
      notation: [
        ["\\bold{s}(t)", "{vecteur d'état} à l'instant [[t]]"],
        ["t", "instant, en secondes (s)"],
        ["x^T", "{transposée} : un vecteur écrit à l'horizontale"],
      ],
      text: [
        "<i>Suffisent</i> est le mot essentiel : connaître [[\\bold{s}(t)]] permet de calculer toute la suite de l'évolution, sans rien savoir du passé.",
        "Dans une phrase, un vecteur s'écrit à l'horizontale, marqué de la transposée.",
      ],
      example: [
        "Une balle tombe et rebondit sur le sol. Deux grandeurs suffisent : sa hauteur [[h]], en mètres (m), et sa vitesse verticale [[v]], en mètres par seconde (m/s).",
        "Son vecteur d'état est [[\\bold{s}(t) = \\vec{h(t); v(t)}]], soit [[\\bold{s}(t) = [h(t), v(t)]^T]] à l'horizontale.",
      ],
      fresh: "le vecteur d'état, la cote [[h]] et la flèche de la vitesse [[v]]",
      figure: "state",
    },
    {
      layer: 0,
      title: "Le pas",
      def: "Un <b>pas</b> calcule l'état suivant à partir de l'état courant, pour une durée fixe, le pas de temps. La règle de ce calcul est la fonction de transition. Les états calculés forment une suite : [[\\bold{s}_{k+1} = f(\\bold{s}_k, Δt)]].",
      notation: [
        ["\\bold{s}_k", "état calculé après [[k]] pas"],
        ["k", "nombre de pas depuis l'état initial [[\\bold{s}_0]]"],
        ["f", "{fonction de transition}"],
        ["Δt", "{pas de temps}, en secondes (s)"],
      ],
      text: [
        "Chaque pas fait avancer le temps simulé de la même durée, [[Δt]].",
        "L'indice [[k]] distingue les états calculés, [[\\bold{s}_k]], de l'état exact du système, [[\\bold{s}(t)]]. L'étape suivante montre pourquoi les deux diffèrent.",
      ],
      example: [
        "Pour la balle, [[f]] applique les lois de la chute et du rebond pendant [[Δt]] : la hauteur et la vitesse changent ensemble.",
      ],
      fresh: "la fonction [[f]], appliquée deux fois ; la cote [[Δt]]",
      figure: "steps",
    },
    {
      layer: 0,
      title: "Le temps simulé",
      def: "Le <b>temps simulé</b> est le temps propre du système. Après [[k]] pas, il vaut [[t_k = k·Δt]], et l'état calculé approche l'état exact : [[\\bold{s}_k ≈ \\bold{s}(t_k)]].",
      notation: [
        ["t_k", "instant atteint après [[k]] pas, en secondes (s)"],
        ["≈", "approche : valeur calculée, proche de la valeur exacte"],
      ],
      text: [
        "Le temps simulé avance par sauts de [[Δt]]. Entre deux pas, aucun état n'est calculé : le programme ne connaît que des échantillons de l'évolution. Ce découpage s'appelle la {discrétisation}.",
        "L'approximation vient de là : un pas résume en un seul calcul tout ce qui se passe pendant [[Δt]]. Plus [[Δt]] est petit, plus l'écart est faible, et plus il faut de pas.",
        "Ni [[k]] ni [[t_k]] ne disent combien de temps l'ordinateur a mis à calculer. C'est l'affaire du {temps réel}, dans la couche suivante.",
      ],
      example: [
        "La trajectoire exacte de la balle est une courbe continue ; le programme n'en connaît que les points calculés.",
        "Avec un grand [[Δt]], la balle calculée perd de la hauteur à chaque rebond : l'écart s'accumule pas après pas.",
      ],
      fresh: "les états calculés [[\\bold{s}_k]], échantillons de la trajectoire",
      figure: "time",
    },
    {
      layer: 1,
      title: "Le fil d'exécution et le chronogramme",
      def: "Un <b>fil d'exécution</b> exécute une suite d'instructions, une à la fois. Un <b>chronogramme</b> représente l'activité des fils en fonction du temps réel.",
      notation: [
        ["τ", "{temps réel} : la durée écoulée pendant l'exécution, en millisecondes (ms)"],
      ],
      text: [
        "Le temps réel est la durée qui s'écoule pendant l'exécution du programme, celle que mesurerait une montre.",
        "Il est distinct du temps simulé : un pas fait avancer le temps simulé de [[Δt]], et dure, en temps réel, le temps de son calcul. Les deux n'avancent pas forcément à la même cadence.",
        "Ses durées se comptent en millisecondes (ms), des millièmes de seconde. Un écran se redessine environ toutes les 16 ms ; la plupart des chronogrammes de cette page couvrent environ 120 ms, à peine la durée d'un clignement d'yeux.",
      ],
      code: [
        "Le pas et le pas de temps, dans le programme :",
        { code: "+simulation.step()  # un pas : s ← f(s, Δt)\n+simulation.dt      # le pas de temps Δt, en secondes" },
      ],
      notes: [
        "<span class=\"list\">l'<b>axe</b> : le temps réel, de gauche à droite ; @label{maintenant ↑} marque le bord droit ;<br>un <b>couloir</b> : un fil ;<br>un <b>bloc</b> : un travail du fil, aussi large que sa durée. Un couloir vide signifie que le fil attend.</span>",
        "Ici, le fil calcule un @step{pas} toutes les 10 ms. Pour l'instant, un seul fil fait tout ; l'étape 11 en ajoute un second.",
        "Chaque pas porte son numéro [[k]] : après lui, l'état calculé est [[\\bold{s}_k]].",
        "Dans chaque chronogramme, l'élément nouveau de l'étape est souligné en jaune, dans la figure comme dans la légende ; il garde sa couleur, celle des étapes suivantes. Les éléments déjà vus sont estompés.",
        "Sous chaque chronogramme, le curseur <b>Échelle du temps</b> règle la durée visible : vers <i>détail</i>, moins de millisecondes, des marques plus écartées. Le curseur <b>Position</b> fait alors glisser la vue vers le début de la figure ; il revient à <i>maintenant</i> à chaque étape.",
      ],
      fresh: "un couloir, des blocs @step{pas}, l'axe du temps réel",
      chrono: {
        options: { ...quiet, threaded: false, program: "steps", gil: false, dt: 0.010, stepCost: 6 * ms, paintCost: 0.5 * ms },
        settings: { tick: 10, delivery: 1000 },
        actions: [[1, "démarrer", start]],
        freeze: 128, window: 120,
        lanes: [["gui", "Un fil"]],
        layers: ["step"], fresh: "step",
      },
    },
    {
      layer: 1,
      title: "La boucle d'événements et sa file",
      def: "Un <b>événement</b> est un avis qu'un fil doit traiter : un clic, une touche pressée, l'échéance d'une {minuterie}, une demande de dessin. La <b>boucle d'événements</b> retire les événements de leur <b>file</b> un à un et les traite, en général dans l'ordre d'arrivée ; l'étape 10 précise cet ordre.",
      text: [
        "Une application Qt passe l'essentiel de son temps à attendre des événements. Pendant le traitement d'un événement, aucun autre ne commence dans ce fil : les nouveaux venus attendent dans la file.",
      ],
      notes: [
        "Ici, deux @click{clics} sont arrivés pendant un @step{pas} : ils attendent dans la file.",
        "Un triangle marque un déclencheur venu de l'extérieur de la boucle ; en contour, un clic de l'utilisateur. Les pas viennent d'une minuterie, que l'étape suivante dessine.",
      ],
      fresh: "la file ; un triangle marque l'arrivée d'un @click{clic}, un @action{bloc} son traitement",
      chrono: {
        options: { ...quiet, threaded: false, program: "steps", gil: false, dt: 0.010, stepCost: 6 * ms, paintCost: 0.5 * ms },
        settings: { tick: 10, delivery: 1000 },
        actions: [[3, "démarrer", start], [36, "clic", click], [46, "clic", click], [46.5, "clic", click]],
        live: "click",
        freeze: 48, window: 40,
        lanes: [["gui", "Un fil"]],
        layers: ["step", "click", "queue"], fresh: "click",
      },
    },
    {
      layer: 1,
      title: "Le tic",
      lab: 1,
      def: "Une {minuterie} produit un événement d'échéance à intervalles réguliers. Chaque échéance est un <b>tic</b> ; l'intervalle entre deux tics est la <b>période</b> [[T]].",
      notation: [
        ["T", "période du tic, en temps réel, en millisecondes (ms)"],
      ],
      text: [
        "Un programme qui avance par pas ne tourne pas dans une boucle sans fin : il règle une minuterie. Sa boucle d'événements traite chaque tic comme un événement parmi d'autres, et le fil reste libre entre deux tics.",
        "À chaque tic, le programme rattrape le temps réel écoulé depuis le tic précédent : il fait les pas qu'il faut pour que le temps simulé avance d'autant. Ce sont les pas dus.",
      ],
      notes: [
        "Ici, [[T]] = 30 ms et [[Δt]] = 10 ms. Un tic arrive 30 ms après le précédent : le temps simulé doit avancer de 30 ms, soit trois pas de 10 ms.",
        "Sous les pas d'un tic, [[Δt]] rappelle le temps simulé qu'un pas fait avancer, et leur somme celui du tic. La largeur du bloc, elle, est la durée de son calcul : environ 3 ms de temps réel. L'étape suivante dit comment le nombre de pas se calcule, et ce qu'il devient à une autre vitesse.",
      ],
      fresh: "le @tick{réveil du tic}, un triangle plein comme toute échéance de minuterie, la cote [[T]] et, sous les pas d'un tic, le temps simulé qu'ils couvrent : trois [[Δt]]",
      chrono: {
        options: { ...quiet, threaded: false, program: "steps", gil: false, dt: 0.010, stepCost: 3 * ms, paintCost: 0.5 * ms },
        settings: { tick: 30, delivery: 1000 },
        actions: [[1, "démarrer", start]],
        freeze: 128, window: 120,
        lanes: [["gui", "Un fil"]],
        layers: ["step", "click", "tick"], fresh: "tick", cote: "period", stepsCote: true,
      },
    },
    {
      layer: 1,
      title: "La vitesse et les pas dus",
      lab: 3,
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
        "À ×1, le système suit le temps réel ; à ×2, deux fois plus vite ; à ×0,5, deux fois moins vite. La partie entière ne garde que les pas complets : la fraction restante devient le reste [[r]] et attend le tic suivant. Une minuterie de période nulle fait exception : un pas par tic, au plus vite, sans tenir compte de la vitesse.",
      ],
      notes: [
        "Ici, [[Δτ]] = 30 ms et [[Δt]] = 10 ms. À ×1, un tic couvre 30 ms simulées : trois pas, sans reste. Dans la figure, chaque tic part pile à son échéance. Un vrai tic part une fraction de milliseconde plus tard : [[r]] n'est presque jamais nul, et un tic fait parfois un pas de plus ou de moins, que le suivant compense.",
        "Un @click{clic} passe ensuite la vitesse à ×0,5. Le tic ne lit la vitesse qu'à son début : la nouvelle vaut pour tout son [[Δτ]], même pour les 15 ms écoulées avant le clic. Ce tic ne couvre donc que 15 ms simulées, un pas et demi. Il fait un pas et reporte [[r]] = 5 ms. Le tic suivant couvre 5 + 15 = 20 ms : deux pas, sans reste. Les tics alternent ainsi un et deux pas, un pas et demi en moyenne. En mode animé, le curseur de vitesse la change à tout instant. Les événements simulés arrivent environ 3 ms avant un tic, et la vitesse change avant lui : ce tic applique déjà la nouvelle vitesse à tout son [[Δτ]].",
        "Sous le tic coté, chaque [[Δt]] rappelle le temps simulé d'un pas, et leur somme celui du tic : deux pas, 20 ms simulées, pour [[Δτ]] = 30 ms de temps réel. Les deux symboles se ressemblent, les deux grandeurs diffèrent : [[Δτ]] se mesure à la montre, [[Δt]] dans la simulation.",
      ],
      fresh: "les @owed{pas dus} de chaque tic, et le reste [[r]] qu'il reporte au tic suivant ; la cote [[Δτ]]",
      chrono: {
        options: { ...quiet, threaded: false, program: "steps", gil: false, dt: 0.010, stepCost: 2 * ms, paintCost: 0.5 * ms },
        settings: { tick: 30, delivery: 1000 },
        // The click falls between two ticks, far from both: Δτ stays 30 ms, and r alternates 5 ms, 0.
        actions: [[1, "démarrer", start], [48, "clic : vitesse ×0,5", (e) => e.setSpeed(0.5)]],
        live: "speed",
        freeze: 136, window: 120, phoneEnd: 99,   // on a phone: the tick of one step, then the coted one, its Δτ and its Δt (task 13, n° 6)
        lanes: [["gui", "Un fil"]],
        layers: ["step", "click", "tick", "owed"], fresh: "owed", cote: "elapsed", coteSteps: 2, remainder: true, stepsCote: true,
      },
    },
    {
      layer: 1,
      title: "Quand le calcul ne suit pas",
      lab: 4,
      def: "Un programme cadencé est <b>en retard</b> quand un tic n'a pas pu calculer tous ses pas dus avant sa <b>limite</b>, son début plus [[T]]. Les pas manquants sont abandonnés, jamais rattrapés.",
      text: [
        "Le tic vérifie l'heure après chaque pas : dès qu'un pas est dû, il en fait au moins un, et il peut dépasser sa limite d'un pas.",
        "En retard, le temps simulé avance moins vite que la vitesse multipliée par le temps réel, mais sans jamais sauter : chaque pas reste un pas de [[Δt]].",
      ],
      notes: [
        "L'exemple qui suit demande plus que le fil ne peut donner. La période du tic est [[T]] = 30 ms, le pas de temps [[Δt]] = 2 ms, et chaque pas coûte 8,5 ms de calcul. Un pas fait donc avancer le temps simulé de 2 ms, mais il dure 8,5 ms de temps réel.",
        "Le premier tic part 30 ms après le démarrage : son [[Δτ]] vaut 30 ms. À ×1, il doit donc 30 / 2 = 15 pas dus. Sa limite tombe 30 ms après son début. Il vérifie l'heure après chaque pas. Après le troisième, 3 × 8,5 = 25,5 ms se sont écoulées : il reste sous la limite et continue. Après le quatrième, 4 × 8,5 = 34 ms : la limite est passée, il s'arrête. Il a fait 4 pas, en 34 ms, et dépasse sa limite de 4 ms. Les 11 autres pas dus sont abandonnés.",
        "Le tic suivant est échu pendant ce temps, 30 ms après le premier. Il attend dans la file la fin du premier tic, puis part aussitôt, 34 ms après le début du premier : son [[Δτ]] vaut 34 ms, soit 34 / 2 = 17 pas dus. Il en fait encore 4, en 34 ms, et abandonne les 13 autres. Chaque tic suivant fait de même, d'où l'étiquette <i>4 faits sur 17 dus</i>.",
        "Les 4 pas faits sont toujours les premiers des pas dus, numérotés à la suite : les pas 1 à 4 au premier tic, 5 à 8 au deuxième, 9 à 12 au troisième. Chaque tic fait avancer le temps simulé de 4 × 2 = 8 ms, pour 34 ms de temps réel : la simulation avance environ quatre fois moins vite que demandé.",
      ],
      fresh: "la @deadline{limite du tic} : son début plus la cote [[T]]",
      chrono: {
        options: { ...quiet, threaded: false, program: "steps", gil: false, dt: 0.002, stepCost: 8.5 * ms, paintCost: 0.5 * ms },
        settings: { tick: 30, delivery: 1000 },
        actions: [[1, "démarrer", start]],
        freeze: 160, window: 120,
        lanes: [["gui", "Un fil"]],
        layers: ["step", "click", "tick", "deadline"], fresh: "deadline", cote: "period",
      },
    },
    {
      layer: 1,
      title: "Le fil de l'interface",
      def: "Le <b>fil de l'interface</b> est le fil principal d'une application Qt. Lui seul traite les événements de la fenêtre et la dessine.",
      text: [
        "Dessiner est un travail comme un autre pour ce fil : un @paint{dessin} recalcule l'image de la fenêtre et occupe le fil pendant toute sa durée.",
        "Le programme ne dessine pas lui-même. Après ses pas, le tic appelle <code>update()</code>, qui dépose une @paintRequest{demande de dessin} dans la file. Le dessin a lieu quand la boucle d'événements retire cette demande de la file.",
        "Qt fusionne les demandes : tant qu'une demande attend dans la file, un nouvel appel à <code>update()</code> n'en ajoute pas une seconde. Une fenêtre ne se dessine donc jamais deux fois de suite pour rien.",
        "Des clics rapprochés ne passent pas tous au même moment par rapport au tic. À chaque tour, la boucle prend tout ce qui attend : le tic échu et la demande de dessin d'abord, les clics ensuite. Un tic qui échoit pendant ce tour attend le tour suivant, même derrière un clic. Selon son instant d'arrivée, un clic passe donc avant le tic ou après lui. Des clics très rapprochés passent même à plusieurs entre deux tics ; le tic retardé fait ensuite parfois deux pas : il rattrape le temps simulé. L'étape suivante détaille l'ordre de la file.",
      ],
      code: [
        "Le tic, dans le programme :",
        { code: "+@Slot()\n+def runTick(self) -> None:   # un tic, à chaque échéance de la minuterie\n    ...                      # les pas dus\n+    self.update()            # une demande de dessin, dans la file" },
        "<code>@Slot()</code>, de PySide6, déclare que la méthode est un <i>slot</i> : une méthode que Qt appelle en réponse à un {signal}, ici l'échéance de la minuterie. Le décorateur rend l'intention visible ; PySide6 enregistre aussi le slot auprès de Qt. Sans lui, la connexion marche aussi : toute méthode peut recevoir un signal.",
      ],
      fresh: "les blocs @paint{dessin} du fil de l'interface et la @paintRequest{demande de dessin} qui précède chacun : un point seul, car le fil se la poste à lui-même",
      chrono: {
        options: { ...quiet, threaded: false, program: "paint", gil: false, dt: 0.010, stepCost: 6 * ms, paintCost: 3 * ms },
        settings: { tick: 10, delivery: 16 },
        actions: [[1, "démarrer", start], [70, "clic", click]],
        live: "click",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"]],
        layers: ["step", "click", "tick", "paint", "paintRequest"], fresh: ["paint", "paintRequest"],
      },
    },
    {
      layer: 1,
      title: "Un calcul long dans le fil de l'interface",
      def: "Une fenêtre est <b>gelée</b> quand son fil est occupé par un long travail : elle ne traite plus ses événements et ne se redessine plus.",
      text: [
        "Si les pas s'exécutent dans le fil de l'interface, un pas long l'occupe tout entier. Un clic arrivé pendant ce pas attend dans la file au moins la fin du pas : sa {latence} vaut au moins ce qui reste du pas.",
        "Le tic dû pendant ce pas attend lui aussi : il ne part qu'à la fin du pas, une seule fois ; les échéances manquées ne s'accumulent pas.",
        "Qt sert d'abord les événements qu'il dépose lui-même dans la file : les tics échus, les signaux en file, la demande de dessin. Les clics et les touches passent ensuite. Un clic arrivé pendant un pas passe donc après tout ce qui attend à la fin du pas, même ce qui est arrivé après lui.",
      ],
      notes: [
        "Ici, le clic arrive à 85 ms. À la fin du pas en cours attendent une @paintRequest{demande de dessin} et le tic dû à 67 ms : le clic attend la fin de deux pas.",
      ],
      fresh: "l'attente dans la file, un pointillé de l'arrivée au traitement : un @clickWait{clic en attente}, une @paintRequest{demande de dessin} en attente, et le tic en retard, de la couleur de sa minuterie",
      chrono: {
        options: { ...quiet, threaded: false, program: "paint", gil: false, dt: 0.010, stepCost: 40 * ms, paintCost: 3 * ms },
        settings: { tick: 16, delivery: 16 },
        actions: [[1, "démarrer", start], [85, "clic", click]],
        live: "click",
        freeze: 160, window: 120, phoneEnd: 110,   // on a phone: the tick due at 67 ms and the click at 85 ms
        lanes: [["gui", "Fil de l'interface"]],
        layers: ["step", "click", "tick", "paint", "paintRequest", "clickWait"], fresh: "clickWait",
      },
    },
    {
      layer: 2,
      title: "Un deuxième fil : le fil du moteur",
      def: "Le <b>moteur de simulation</b> est le composant qui exécute les pas et transmet les résultats à la fenêtre. Il exécute les pas dans un second fil, le <b>fil du moteur</b>, doté de sa propre boucle d'événements et de sa propre file ; la réception, elle, reste dans le fil de l'interface.",
      text: [
        "Le fil de l'interface reste libre : le même clic, au même moment, est traité aussitôt, et la fenêtre peut continuer à se dessiner. Le calcul n'est pas plus rapide pour autant : il a seulement lieu ailleurs.",
        "Le fil du moteur a sa propre minuterie : les tics, les pas dus et le retard de la couche précédente s'y appliquent tels quels. La cadence ne dépend pas du nombre de fils.",
      ],
      notes: [
        "Le fil de l'interface ne fait plus de pas. Chacun de ses blocs de @slot{réception} répond à un @arrowUp{avis du moteur}, un {signal} qui annonce un nouvel état à montrer ; l'étape 14 le détaille. La réception appelle <code>update()</code> : une @paintRequest{demande de dessin}, puis le @paint{dessin}.",
        "Pour livrer l'état, le moteur en fait une copie et la dépose dans une case : les étapes 12 et 13 les dessinent.",
      ],
      fresh: "un deuxième couloir : le fil du moteur",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 40 * ms, paintCost: 3 * ms },
        settings: { tick: 16, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start], [85, "clic", click]],
        live: "click",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["engine", "Fil du moteur"]],
        layers: ["step", "click", "tick", "paint", "paintRequest", "clickWait", "engineLane", "slot", "arrowUp"], fresh: "engineLane",
      },
    },
    {
      layer: 2,
      title: "L'instantané",
      def: "Un <b>instantané</b> réunit, après les pas du moteur, une copie {figée} de l'état et l'horloge du moteur : le temps simulé et le nombre de pas atteints. Une fois créé, il ne change plus.",
      text: [
        "L'interface ne lit jamais l'état de la simulation : le moteur continue de le modifier pendant qu'elle dessine. Elle lit un instantané.",
      ],
      notes: [
        "À partir d'ici, dans les figures, le moteur fait une @copy{copie} après chaque tic. Il peut aussi n'en faire une que sur demande de l'interface : c'est le flux tiré, présenté à la couche 4.",
        "Le moteur dépose chaque instantané dans une case, dessinée à l'étape suivante ; l'interface l'y prend à chaque @slot{réception}.",
      ],
      fresh: "les blocs @copy{copie} : la fabrication d'un instantané",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 2 * ms, paintCost: 3 * ms },
        settings: { tick: 30, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start]],
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["engine", "Fil du moteur"]],
        layers: ["step", "click", "clickWait", "paint", "paintRequest", "engineLane", "tick", "copy", "slot", "arrowUp"], fresh: "copy",
      },
    },
    {
      layer: 2,
      title: "La case",
      def: "La <b>case</b> est le seul chemin des instantanés d'un fil à l'autre. Elle contient au plus un instantané. Un {verrou} la protège : un dépôt et une prise ne se chevauchent jamais.",
      text: [
        "Le fil du moteur <b>dépose</b> chaque instantané dans la case. Un dépôt remplace l'instantané présent, même s'il n'a pas été pris. Rien ne s'accumule : au plus un instantané attend l'interface, le plus récent.",
        "Le fil de l'interface <b>prend</b> l'instantané, ce qui vide la case. Il le lit ensuite sans verrou : une fois créé, un instantané ne change plus.",
      ],
      notes: [
        "Un même numéro suit l'instantané : dans le pas qui l'a produit, dans la case, puis dans le dessin qui l'affiche. La case ne fait rien d'elle-même : chaque fil y accède à son tour, sous le verrou. Après une prise, elle est vide ; l'instantané n'est pas détruit, il est passé à l'interface.",
        "La case garde sa valeur d'une opération à l'autre : un rectangle va d'un accès au suivant. Chaque prise a lieu dans une réception, en réponse à un avis du moteur, tous deux dessinés depuis l'étape 11 ; l'étape suivante détaille cet échange.",
      ],
      fresh: "le couloir de la case : l'instantané qu'elle contient, avec le numéro de son pas ; le @put{dépôt} par le moteur et la @take{prise} par l'interface, un trait épais terminé par un carré au bord de la case : un accès sous le verrou, de la couleur du fil qui agit ; un rectangle en teinte désactivée, sans numéro, quand elle est @boxEmpty{vide} ; un instantané @lost{remplacé sans avoir été pris}, barré",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 2 * ms, copyCost: 1 * ms, paintCost: 22 * ms },
        settings: { tick: 10, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start]],
        // From the simplest to the figure itself (doc 18, task 10, n° 18): a free interface, one
        // that a click keeps busy for a moment, then a drawing longer than the tick.
        scenarios: [
          { label: "interface libre", options: { paintCost: 3 * ms },
            note: "Le dessin dure 3 ms : l'interface est libre à chaque dépôt et prend l'instantané aussitôt. Dépôt et prise ont lieu au même instant ; la case est vide presque tout le temps." },
          { label: "interface occupée", options: { paintCost: 3 * ms }, actions: [[1, "démarrer", start], [56, "clic", click, 9 * ms]],
            note: "Ici, un @click{clic} occupe l'interface 9 ms, de 56 à 65 ms. L'instantané du pas 5, déposé à 58 ms, attend dans la case la fin du clic ; l'interface le prend ensuite. Celui du pas 6 attend à son tour la fin du dessin qui suit." },
          { label: "dessin long",
            note: "Le dessin dure 22 ms, plus que la période du tic, 10 ms. Pendant un dessin, le moteur dépose souvent un second instantané : il remplace le premier, qui n'a pas été pris, et la case le barre." },
        ],
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: ["step", "click", "clickWait", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp"], fresh: "box",
      },
    },
    {
      layer: 2,
      title: "La livraison et le dessin",
      def: "La <b>livraison</b> se fait en deux temps. Après un dépôt, le fil du moteur émet un <b>avis</b>, un {signal} qui ne porte aucune donnée. Le fil de l'interface traite l'avis : il prend l'instantané dans la case.",
      text: [
        "Un signal émis vers un objet d'un autre fil ne s'exécute pas tout de suite. Qt dépose un événement dans la file du fil destinataire, qui le traite à son tour, comme un clic : c'est une {connexion en file}.",
        "Les figures montrent le <b>flux poussé</b> : le moteur dépose un instantané après chaque tic qui a fait un pas. Dans ce flux, le moteur n'émet un avis que si la case était vide avant son dépôt. Si elle était pleine, un avis attend déjà dans la file : un second serait inutile. À période de livraison nulle, comme ici, l'interface prend la case à chaque avis : sa file contient donc au plus un avis.",
        "La prise lit le contenu de la case au moment de la prise. Il peut venir d'un dépôt plus récent que celui qui a envoyé l'avis : l'interface prend toujours le plus récent instantané présent au moment de la prise. Pendant qu'elle le dessine, le moteur en dépose souvent d'autres. Entre deux images, la simulation a souvent fait plusieurs pas.",
        "Le flux poussé est l'un des trois flux de livraison que le moteur offre. Les deux autres, le flux tiré et le flux synchrone, sont présentés à la couche 4, avec ce qui les distingue. Par défaut, le moteur part en flux tiré, avec une période de livraison de 16 ms, présentée à l'étape 21. Les figures de la couche 3 et du début de la couche 4 gardent pourtant le flux poussé, au plus vite : le plus simple des trois.",
      ],
      notes: [
        "La flèche de l'avis traverse la case sans y entrer : un signal et des données ne passent pas par le même chemin. La file de l'interface est dessinée sur deux lignes : au-dessus de son couloir, ce qui vient de l'extérieur ou du fil lui-même (clics, demandes de dessin) ; au-dessous, les signaux du moteur. C'est une seule file : la boucle en retire les événements un à un, quelle que soit leur ligne.",
        "La réception passe l'instantané à la vue, qui appelle <code>update()</code> : une @paintRequest{demande de dessin}, comme à l'étape 9. Le dessin suit quand la boucle la retire de la file.",
      ],
      fresh: "l'@arrowUp{avis du moteur} : une flèche à l'instant de l'émission, un point à son arrivée dans la file de l'interface, puis son attente ; la @slot{réception}, qui fait la prise",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 1 * ms, paintCost: 36 * ms },
        settings: { tick: 20, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start]],
        scenarios: [
          { label: "dessin court", options: { paintCost: 6 * ms },
            note: "Le dessin dure 6 ms, moins que la période du tic, 20 ms. Chaque avis est traité aussitôt : sa réception prend l'instantané du dépôt qui l'a émis." },
          { label: "dessin long",
            note: "Le dessin dure 36 ms, plus que la période du tic : un avis attend la fin du dessin en cours. Les pas 6 et 10 déposent sans émettre d'avis : la case n'était pas vide, et l'avis du dépôt précédent attendait encore dans la file. Sa réception prend le plus récent instantané, celui du pas 6 ou du pas 10 : un second avis serait inutile." },
        ],
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: ["step", "click", "clickWait", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp"], fresh: ["arrowUp", "slot"],
      },
    },
    {
      layer: 2,
      title: "Le GIL",
      def: "Le <b>GIL</b> (<i lang=\"en\">Global Interpreter Lock</i>) est le {verrou} de l'{interpréteur} Python : dans {CPython}, l'interpréteur de référence, un seul fil exécute du code Python à la fois. Une version sans GIL existe depuis Python 3.13, à installer exprès ; la version ordinaire le garde.",
      text: [
        "Jusqu'ici, les deux fils avançaient sans se gêner. En Python, ce n'est pas tout à fait vrai.",
        "Un fil qui attend son tour obtient le verrou quand l'autre le relâche. Après 5 ms d'attente, il le réclame, et l'autre le rend entre deux instructions Python ; un long appel en C qui garde le verrou n'est pas interrompu. {numpy} relâche le verrou pendant ses calculs, quand les tableaux sont assez grands.",
        "Le deuxième fil garde donc la fenêtre réactive, tant que le pas rend souvent le verrou, mais il ne rend pas le calcul plus rapide, parfois même plus lent. Un dessin long en Python ralentit aussi le moteur.",
      ],
      notes: [
        "Dans la figure, trois quarts de chaque pas se passent dans numpy, sans le verrou.",
        "La partie numpy d'un pas est éclaircie. Pendant elle, le moteur ne tient pas le verrou : le dessin avance à côté d'elle, et les deux fils travaillent ensemble. Un tic qui arrive pendant un dessin attend le verrou, puis le réclame au bout de 5 ms, de 94 à 99 ms par exemple. Le dessin s'interrompt alors pendant la partie Python du pas, et reprend dès sa partie numpy. Un dessin qui finit avant les 5 ms rend le verrou de lui-même. La figure suppose un dessin écrit en Python. Mesuré sous PySide6 : les appels de <code>QPainter</code> qui tracent une ligne, une ellipse, un texte ou un rectangle relâchent le verrou ; ceux qui tracent un chemin (<code>drawPath()</code>, <code>fillPath()</code>) ou une image (<code>drawImage()</code>) le gardent. Pendant un dessin fait des premiers, le moteur prend le verrou au prochain appel, sans attendre 5 ms, et c'est le dessin qui attend.",
      ],
      fresh: "un contour pointillé : un fil prêt qui @gil{attend le GIL} ; la @numpy{partie numpy d'un pas}, éclaircie, qui rend le GIL",
      chrono: {
        options: { gil: true, clickCost: 2 * ms, slotCost: 2 * ms, dt: 0.010, stepCost: 6 * ms, copyCost: 1 * ms, paintCost: 12 * ms },
        settings: { tick: 30, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start]],
        freeze: 140, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: ["step", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp", "click", "clickWait", "arrowDown", "gil"], fresh: "gil",
      },
    },
    {
      layer: 3,
      title: "Les commandes",
      def: "Une <b>commande</b> est un {signal} que le fil de l'interface émet vers le fil du moteur, par une {connexion en file} : démarrer, mettre en pause, avancer d'un pas, réinitialiser, modifier la simulation.",
      text: [
        "C'est le mécanisme de l'avis, dans l'autre sens. Une commande peut porter une valeur, une vitesse par exemple : la valeur voyage avec l'événement, sans passer par la case.",
        "Le moteur lit ses commandes entre deux tics, jamais au milieu d'un tic : une commande prend effet un instant plus tard. Quand son état de marche change, il le signale à l'interface ; l'étape suivante détaille ses états de marche.",
      ],
      notes: [
        "Le bloc de l'interface porte le nom de l'action, dans un cadre à côté de lui s'il est trop étroit ; une réception n'a pas ce cadre. La commande <i>démarrer</i> vient du @code{code de l'application}, la <i>pause</i> d'un @click{clic} : le moteur ne voit que l'appel de méthode, quel qu'en soit le déclencheur.",
        "La commande <i>démarrer</i>, au début, est traitée aussitôt : le fil du moteur était libre. Le moteur répond par un @arrowUp{signal d'état de marche}. Le @click{clic} de pause attend d'abord, dans la file de l'interface, la fin d'un dessin, puis celle de la réception d'un avis arrivé avant lui. La <i>pause</i> attend ensuite dans la file du moteur la fin du tic en cours. Le moteur dépose alors un dernier instantané, que l'interface prend ensuite : plus aucun tic, plus aucun dépôt.",
        "La file du moteur aussi a deux lignes : les commandes arrivent une ligne au-dessus de son couloir ; juste au-dessus, l'attente d'un tic en retard, comme à l'étape 11. C'est une seule file.",
      ],
      fresh: "les @arrowDown{commandes} : une flèche à l'instant de l'émission, un point à leur arrivée dans la file du moteur, puis leur attente",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 4 * ms, copyCost: 1 * ms, paintCost: 26 * ms },
        settings: { tick: 20, delivery: 0, policy: "Latest" },
        // After the first drawing of the window (state 0), which ends before the window opens.
        actions: [[46, "démarrer", start], [104, "clic : pause", (e) => e.pause()]],
        live: "commands",
        freeze: 152, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: ["step", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp", "click", "clickWait", "arrowDown"], fresh: "arrowDown",
      },
    },
    {
      layer: 3,
      title: "Les trois états de marche",
      def: "Le moteur est toujours dans un de trois <b>états de marche</b> : Arrêté, En marche, Erreur. Une <b>transition</b> le fait passer de l'un à l'autre, en réponse à une commande ou à une {exception}.",
      text: [
        "Si la simulation lève une exception, le moteur passe à Erreur et s'arrête ; cela peut aussi arriver à l'arrêt, pendant une réinitialisation par exemple. Seule la réinitialisation sort de l'erreur.",
      ],
      notes: [
        "Dans la figure : <i>démarrer</i>, une exception, puis <i>réinitialiser</i>. Chaque transition part du fil du moteur par un @arrowUp{signal d'état de marche} ; l'exception, aussi par un @arrowUp{signal d'erreur}, qui porte son message.",
      ],
      fresh: "la @states{bande des états de marche}, un trait sous le couloir du moteur, et le diagramme des états de marche, où l'état de marche du fil du moteur est encadré d'un trait épais",
      states: true,
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 1 * ms, paintCost: 3 * ms },
        settings: { tick: 20, delivery: 0, policy: "Latest" },
        actions: [[24, "démarrer", start], [118, "clic : réinitialiser", (e) => e.reset()]],
        effects: [[4, (w) => { w.simulation.failAtStep = 7; }]],
        live: "states",
        // Démarrer clear of the title of the engine lane, at the left of the window.
        freeze: 146, window: 140,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: ["step", "paint", "paintRequest", "engineLane", "tick", "copy", "box", "slot", "arrowUp", "click", "clickWait", "arrowDown", "states"], fresh: "states",
      },
    },
    {
      layer: 3,
      title: "Le flux poussé",
      def: "Le <b>flux</b> est la règle qui décide quand le moteur copie l'état pour l'interface. Dans le <b>flux poussé</b>, le moteur décide seul : après chaque tic qui a fait au moins un pas, il copie l'état et le dépose dans la case.",
      text: [
        "C'est le flux de toutes les figures depuis l'étape 11, au début de la couche 3, où le fil du moteur paraît. Le moteur n'émet un avis que si la case était vide ; un dépôt dans une case pleine remplace l'instantané qui attendait.",
        "Le moteur offre trois flux, et l'application choisit le sien. Le flux poussé convient quand une copie coûte peu : l'interface prend toujours le plus récent instantané, mais chaque copie remplacée a coûté pour rien.",
      ],
      notes: [
        "Le tic dure 10 ms, un dessin 30 ms. Le moteur copie à chaque tic ; l'interface ne dessine qu'un instantané sur trois ou quatre. Chaque @lost{instantané remplacé sans avoir été pris} est une copie perdue.",
      ],
      fresh: "aucun élément : la figure nomme le flux des figures précédentes, avec un tic plus court qu'un dessin",
      chrono: {
        options: flows,
        settings: { tick: 10, delivery: 0, policy: "Latest" },
        actions: [[1, "démarrer", start]],
        live: "pushed",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: flowLayers, fresh: [],
      },
    },
    {
      layer: 3,
      title: "Le flux tiré",
      def: "Dans le <b>flux tiré</b>, l'interface décide : elle émet une <b>demande</b>, un {signal} vers le fil du moteur. Au plus vite, comme dans la figure, elle l'émet à la fin de chaque réception. En marche, le moteur ne copie l'état que pour répondre à une demande.",
      text: [
        "Le moteur traite la demande entre deux tics, comme une commande. S'il a fait un pas depuis sa dernière copie, il copie aussitôt ; sinon, il copie après son prochain pas.",
        "En marche, une seule demande est en route à la fois : l'interface n'en émet pas tant que la précédente attend sa réponse. La case ne contient donc jamais deux instantanés de suite, et aucun n'est remplacé : chaque dépôt envoie un avis. Une pause, un pas ou une réinitialisation publient aussi, dans tous les flux.",
        "C'est le flux par défaut du moteur. Avec la période de livraison par défaut, présentée à l'étape 21, l'interface demande à chaque réveil d'une minuterie, plutôt qu'à la fin de chaque réception. À réglages égaux, tant que le moteur tient sa cadence, il fait autant de pas que le flux poussé, mais une copie par réception seulement.",
      ],
      notes: [
        "Mêmes réglages qu'à l'étape précédente : tic de 10 ms, dessin de 30 ms, période de livraison nulle. Les @copy{copies} ne suivent plus les tics, mais les @request{demandes}.",
        "Chaque @request{demande} part de la fin d'une @slot{réception}. Ici, le fil du moteur est presque toujours libre : il la traite aussitôt, copie, dépose et avertit, avant son tic suivant.",
      ],
      fresh: "la @request{demande d'instantané} : une flèche de l'interface vers le moteur, un point à son arrivée dans la file du moteur, puis son attente",
      chrono: {
        options: flows,
        settings: { tick: 10, delivery: 0, policy: "OnDemand" },
        actions: [[1, "démarrer", start]],
        live: "pulled",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        // The first request leaves at the start, among four arrows: the new is marked from the second.
        layers: [...flowLayers, "request", "drain"], fresh: "request", freshSkip: 1,
      },
    },
    {
      layer: 3,
      title: "Le flux synchrone",
      def: "Dans le <b>flux synchrone</b>, le moteur fait un seul pas par tic, puis il copie, arrête sa minuterie et dépose. Après sa réception, l'interface émet un <b>accusé de réception</b>, un {signal} vers le fil du moteur. L'accusé relance la minuterie.",
      text: [
        "Chaque pas est livré, dans l'ordre, et aucun n'est sauté : les numéros dessinés se suivent.",
        "La simulation avance à la cadence de l'interface : chaque tic attend une réception. La vitesse et les pas dus ne comptent plus, et le temps simulé ne suit plus la montre.",
        "Ce flux sert à suivre un calcul pas à pas, ou à le déboguer.",
      ],
      notes: [
        "Mêmes réglages qu'aux deux étapes précédentes. Le moteur ne fait que trois ou quatre pas en 120 ms, contre une douzaine dans les deux autres flux.",
        "Après chaque dépôt, la @timerOff{minuterie arrêtée} n'envoie aucun réveil. L'@ack{accusé} part à la fin de la @slot{réception} ; le tic suivant vient une période après son traitement.",
      ],
      fresh: "l'@ack{accusé de réception}, une flèche de l'interface vers le moteur, et la @timerOff{minuterie arrêtée}, en pointillé sur la ligne des réveils",
      chrono: {
        options: flows,
        settings: { tick: 10, delivery: 0, policy: "Lockstep" },
        actions: [[1, "démarrer", start]],
        live: "lockstep",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "ack", "timerOff", "drain"], fresh: ["ack", "timerOff"],
      },
    },
    {
      layer: 3,
      title: "La période de livraison",
      lab: 6,
      def: "La <b>période de livraison</b> est l'intervalle d'une minuterie du fil de l'interface. À chaque réveil, en flux tiré, l'interface émet une demande, si aucune n'attend déjà sa réponse ; en flux poussé, elle prend elle-même la case. Une période nulle livre au plus vite : en flux tiré, une demande à la fin de chaque réception.",
      text: [
        "Un écran ne montre pas plus d'images que sa fréquence de rafraîchissement, souvent 60 par seconde, une toutes les 16,7 ms. Des réceptions plus fréquentes occupent le fil de l'interface sans rien montrer de plus.",
        "C'est pourquoi le moteur part avec une période de livraison de 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms). L'application n'a rien à écrire pour l'avoir. Une période nulle, celle des figures précédentes, reste un choix : elle livre au plus vite.",
        "En flux poussé avec une période, l'interface ignore les avis : elle ne prend la case qu'à ses réveils. En flux synchrone, la période n'a aucun effet : l'accusé et la période du tic règlent la cadence.",
        "Pour un autre écran, le panneau de commande propose sa fréquence parmi ses choix. La fonction <code>periodForRate()</code>, de <code>edustem.pyside6.simulab.core</code>, convertit une fréquence en période, en millisecondes arrondies : <code>engine.setDeliveryPeriod(periodForRate(panel.refreshRate()))</code> règle la livraison sur l'écran du panneau.",
      ],
      notes: [
        "Flux tiré, tic de 10 ms, dessin de 4 ms, période de 16 ms. Le moteur fait un pas par tic ; l'interface ne demande qu'à chaque @poll{réveil de sa minuterie}. Chaque demande reçoit sa réponse aussitôt si le moteur a un pas neuf, sinon après son prochain pas. Au plus vite, elle recevrait un instantané par tic : en mode animé, le bouton <i>au plus vite</i> le montre.",
        "Un réglage du flux ou de la période de livraison ne livre rien pendant son appel. L'interface se poste une @drain{livraison}, traitée au tour de boucle suivant : elle prend ce qui attend dans la case et le livre. Si la case est vide, elle ne fait rien. En mode animé, un clic sur <i>Flux</i> ou <i>Livraison</i> la montre.",
      ],
      fresh: "le @poll{réveil de la minuterie de l'interface}, un triangle bleu sur son couloir, comme le réveil du tic sur celui du moteur",
      chrono: {
        options: { ...flows, paintCost: 4 * ms },
        settings: { tick: 10, delivery: 16, policy: "OnDemand" },
        actions: [[1, "démarrer", start]],
        live: "delivery",
        // After the start: the first request, made when the engine is built, waits for the first step.
        freeze: 168, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "ack", "timerOff", "poll", "drain"], fresh: "poll",
      },
    },
    {
      layer: 3,
      title: "Vue d'ensemble",
      lab: 1,
      text: [
        "Tous les éléments ensemble, en mouvement, au ralenti : le fil de l'interface en haut, la case au milieu, le fil du moteur en bas.",
        "Pour suivre une livraison du flux tiré, de gauche à droite : le @poll{réveil de la minuterie de l'interface}, la @request{demande d'instantané}, la @copy{copie}, le @put{dépôt}, l'@arrowUp{avis}, la @slot{réception} et sa @take{prise}, puis le @paint{dessin}.",
        "Le moteur y garde ses réglages par défaut : flux tiré, période de livraison de 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms). En mode animé, les boutons <i>Flux</i> et <i>Livraison</i> changent ces réglages en direct.",
      ],
      fresh: "aucun : tout est là",
      states: true,
      chrono: {
        options: { gil: true, clickCost: 2 * ms, slotCost: 2 * ms, dt: 0.010, stepCost: 3 * ms, copyCost: 1 * ms, paintCost: 4 * ms },
        settings: { tick: 30, delivery: 16, policy: "OnDemand" },
        actions: [[1, "démarrer", start]],
        live: "overview",
        freeze: 128, window: 120,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "gil", "request", "ack", "timerOff", "poll", "drain"], fresh: null,
        animate: true,
      },
    },
    {
      layer: 4,
      title: "Ce qui s'écrit et ce qui est fourni",
      // Two ideas, two paragraphs (task 13, n° 9): a definition may be a list of paragraphs.
      def: [
        "Un <b>contrat</b> est la liste des membres qu'une classe doit offrir pour qu'un autre code s'en serve. Le contrat d'une <b>simulation</b> compte quatre membres obligatoires : la propriété <code>dt</code> et trois méthodes, <code>reset()</code>, <code>step()</code> et <code>frozenState()</code>. Un cinquième, la propriété <code>finished</code>, est facultatif : fausse par défaut, elle signale une simulation arrivée à sa fin. Deux autres membres servent une seule fois, à la construction du moteur : <code>engineConfig()</code>, facultative, la configuration du moteur que propose la simulation ; <code>parameters()</code>, fournie, ses paramètres, ou <code>None</code> si elle n'en déclare pas. Le moteur ne connaît la simulation que par eux.",
        "Brancher une simulation au moteur demande d'écrire trois choses : la simulation, qui respecte ce contrat ; le dessin de la vue ; le branchement, qui construit le moteur et le relie à la vue. Tout le reste est <b>fourni</b> : le moteur, son fil, la case, la classe de base des vues, le panneau de commande.",
      ],
      text: [
        "Les étapes précédentes montraient le moteur de l'intérieur. Celle-ci et les suivantes montrent le code qu'une application écrit pour lui confier sa simulation : trois classes ici, l'état figé, la simulation et la vue, puis quelques lignes de branchement, à l'étape suivante.",
        "La première classe, <code>Ball</code>, est la simulation. Elle garde l'état de la balle et fait les pas. La seconde, <code>QBallView</code>, est la vue : un widget, un élément de la fenêtre. Elle dérive de <code>QSimulationView</code>, une classe de base fournie, qui reçoit chaque instantané par sa méthode <code>showSnapshot()</code> et demande un dessin. <code>QBallView</code> n'écrit que le dessin de l'état, dans sa méthode <code>paintState()</code>.",
        "Les deux classes ne s'exécutent pas dans le même fil. Avec deux fils, le cas par défaut, les membres du contrat s'exécutent dans le fil du moteur, jamais dans celui de l'interface. Le moteur relit <code>dt</code> à chaque tic, à chaque pas commandé et à chaque copie. Les méthodes de la vue, écrites ou fournies, s'exécutent dans le fil de l'interface.",
        "<code>showSnapshot()</code> reçoit un objet <code>Snapshot</code>, fourni par le moteur. Son champ <code>state</code> porte l'<b>état figé</b> rendu par <code>frozenState()</code> : une copie de l'état qui ne change plus, ici un <code>BallState</code>. Ses champs <code>time</code> et <code>stepCount</code> portent l'horloge du moteur ; <code>dt</code>, le pas de temps lu à la copie ; les autres, ses mesures. La base garde l'instantané si son état figé est un <code>BallState</code>, le type que <code>QBallView</code> passe à son constructeur. Au dessin, elle passe cet état figé à <code>paintState()</code>.",
        "La simulation se construit dans le fil de l'interface, avec ses paramètres, avant d'être remise au moteur. Ensuite, le code de l'interface ne l'appelle plus directement. Pour la changer, il passe par une commande du moteur : <code>changeParameters()</code> pour ses paramètres, <code>modify()</code> pour une action ponctuelle (étape 26).",
        "<code>checkSimulation(simulation)</code> vérifie le contrat sans Qt, dans le fil du test. Elle réinitialise la simulation au début et, si aucune exception ne l'arrête, à la fin. Elle s'appelle donc avant la remise au moteur, jamais après.",
      ],
      code: [
        "Les imports de cette étape et des suivantes, puis ce qui s'écrit : la classe de l'état figé, la simulation et la vue. Le commentaire de chaque méthode dit le fil qui l'exécute.",
        { code: "+import sys\n+from dataclasses import dataclass\n+from typing import override\n\n+from PySide6.QtGui import QCloseEvent, QPainter\n+from PySide6.QtWidgets import QApplication, QWidget\n\n+from edustem.pyside6.simulab.core import QSimulationEngine, Simulation, checkSimulation\n+from edustem.pyside6.simulab.widgets import QSimulationControlPanel, QSimulationView\n\n+@dataclass(frozen=True)\n+class BallState:                           # l'état figé de la balle, une copie qui ne change plus\n+    h: float                               # la hauteur, en m\n+    v: float                               # la vitesse verticale, en m/s\n\n+class Ball(Simulation[BallState]):         # une simulation dont l'état figé est un BallState\n+    @property\n+    @override\n+    def dt(self) -> float: ...             # fil du moteur : tic, pas commandé, copie\n+    @override\n+    def reset(self) -> None: ...           # fil du moteur, à la réinitialisation\n+    @override\n+    def step(self) -> None: ...            # fil du moteur, un pas\n+    @override\n+    def frozenState(self) -> BallState: ...  # fil du moteur, une copie figée\n\n+class QBallView(QSimulationView[BallState]):   # la vue : un widget qui dessine un BallState\n+    def __init__(self, parent: QWidget | None = None) -> None:\n+        super().__init__(BallState, parent)    # la base ne garde que les instantanés d'un BallState\n+    @override\n+    def paintState(self, painter: QPainter, state: BallState) -> None: ...   # fil de l'interface" },
        "<code>@override</code>, du module <code>typing</code> depuis Python 3.12, marque une méthode qui redéfinit celle d'une classe de base : ici, les membres du contrat, et <code>paintState()</code> de <code>QSimulationView</code>. Un vérificateur de types signale un <code>@override</code> qui ne redéfinit rien, une faute de frappe dans le nom par exemple. <code>QSimulationView[BallState]</code> dit le type de l'état figé que la vue dessine ; le constructeur le reçoit aussi, <code>BallState</code>, parce qu'un paramètre de type n'existe pas à l'exécution.",
      ],
      uml: {
        excerpt: "c23",
        lead: "Les mêmes classes en diagramme, réduites aux membres de l'étape. <code>...</code> marque les membres omis. En haut, ce qui est fourni : le contrat <code>Simulation</code> et la base des vues, <code>QSimulationView</code>. En bas, ce qui s'écrit. Les deux classes écrites ont la même forme : une base fournie, la liaison <code>S = BallState</code>, quelques méthodes. La couleur de l'en-tête dit le fil : le fil du moteur pour la simulation, celui de l'interface pour la vue, la case pour l'instantané, échangé entre les deux. <code>BallState</code> et <code>Snapshot</code> portent <code>«dataclass»</code> au-dessus de leur nom et <code>&#123;frozen=True&#125;</code> sous lui : chacune est une classe de données de Python, dont les champs ne se réaffectent plus après la création.",
      },
      notes: [
        "Flux tiré, période de livraison de 16 ms, tic de 20 ms. Sous les blocs du fil du moteur, <code>step()</code> et <code>frozenState()</code> ; sous ceux du fil de l'interface, <code>paintState()</code>. Un nom vaut pour tous les blocs de son genre : chaque pas exécute <code>step()</code>. Le clic sur Réinitialiser fait exécuter <code>reset()</code> dans le fil du moteur, qui publie aussitôt l'état 0 et reste arrêté.",
        "Les noms en italique sont des méthodes fournies par la bibliothèque. Chacune s'exécute dans le fil de son couloir. Dans le fil du moteur, <i>runTick()</i> traite un tic : il appelle <code>step()</code> pour chaque pas dû, puis <code>frozenState()</code> si une demande attend. <i>deliverOnDemand()</i> traite une demande d'instantané : il appelle <code>frozenState()</code> si l'état atteint n'a pas encore été copié, après un pas neuf ou à la première demande. <i>startRunning()</i>, visible quand l'échelle du temps montre le début de la figure, traite la commande démarrer : il lance la minuterie du tic. Dans le fil de l'interface, <i>showSnapshot()</i>, de la base de la vue, garde l'instantané reçu ; son dessin, plus tard, appelle <code>paintState()</code>.",
      ],
      fresh: "sous les blocs de chaque fil, une rangée de noms : en gras, une @written{méthode écrite}, sous le plus récent bloc de son genre qui a la place ; en italique, une @provided{méthode fournie}, à l'instant où le moteur la traite",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 2 * ms, paintCost: 6 * ms },
        settings: { tick: 20 },
        actions: [[1, "démarrer", start], [96, "clic : réinitialiser", (e) => e.reset()]],
        live: "commands",
        freeze: 128, window: 120, methods: true,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "poll", "methods"], fresh: "methods",
      },
    },
    {
      layer: 4,
      title: "La construction du moteur",
      def: "La <b>construction</b> du moteur, <code>QSimulationEngine(simulation, parent)</code>, a lieu dans le fil de l'interface. Elle lit une fois ce que propose la simulation, sa configuration du moteur et ses paramètres, puis démarre le fil du moteur, lance la minuterie de livraison et demande aussitôt un premier instantané : l'interface reçoit l'état initial sans rien démarrer.",
      text: [
        "L'objet <code>QSimulationEngine</code> reste dans le fil de l'interface. Il pilote un second objet, dans le fil du moteur, qui exécute la simulation.",
        "Le moteur répond à cette demande sans attendre un pas. Il copie l'état initial, le dépose et émet l'avis. L'interface le prend dans une réception, puis le dessine : c'est l'état 0 des figures précédentes.",
        "Toute livraison passe par la file de l'interface, jamais pendant l'appel d'une méthode du moteur. Dans une application, la première attend donc que <code>main()</code> lance la boucle d'événements par <code>app.exec()</code>. Brancher <code>snapshotReady</code> avant cette ligne suffit, avant ou après les réglages. Ici, l'interface est libre dès la construction.",
        "Le moteur part de la configuration que propose la simulation, par <code>engineConfig()</code> : sa vitesse et la période de son tic, lues une fois, à la construction. Il part toujours en flux tiré, avec une période de livraison de 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms). La minuterie de livraison réveille l'interface toutes les 16 ms. À son premier réveil, l'interface demande un instantané. Le moteur, arrêté, n'a rien de neuf à copier : il garde la demande jusqu'à la fin de son premier tic. Jusqu'à cette réponse, les réveils suivants n'envoient rien, puisqu'une demande attend déjà.",
      ],
      code: [
        "Le branchement, dans la fonction <code>main()</code> de l'application. Chaque ligne s'y exécute dans le fil de l'interface :",
        { code: "+app = QApplication(sys.argv)                     # l'application Qt, une seule par programme\n+window = QWidget()                               # la fenêtre principale\n+view = QBallView(window)                         # la vue de l'étape précédente, dans la fenêtre\n\n+# La simulation se construit, avec ses paramètres, avant d'être remise au moteur.\n+simulation = Ball()\n+engine = QSimulationEngine(simulation, window)   # enfant de la fenêtre ; démarre son fil\n+window.engine = engine                           # gardé par la fenêtre, pour l'arrêt (étape 27)\n\n+# Rien n'est livré avant app.exec() : ces lignes se suivent dans n'importe quel ordre.\n+engine.snapshotReady.connect(view.showSnapshot)  # chaque instantané reçu va à la vue\n+engine.setTickPeriod(20)                         # la période du tic du moteur, en ms ; sinon, celle que propose Ball\n\n+window.show()                                    # affiche la fenêtre\n+sys.exit(app.exec())                             # la boucle d'événements, jusqu'à la fin" },
      ],
      uml: {
        excerpt: "c24",
        lead: "Les classes que la construction touche. Le moteur reçoit la simulation, une <code>Ball</code>, et la possède : le losange plein, de son côté. Sa constante <code>DefaultDeliveryPeriod</code>, soulignée parce qu'elle appartient à la classe, donne la période de livraison par défaut. <code>snapshotReady</code> se branche sur <code>showSnapshot()</code>, que <code>QBallView</code> hérite de sa base. <code>...</code> marque les membres omis.",
      },
      notes: [
        "L'axe part de la construction, à 0 ms. Le fil du moteur traite aussitôt la demande du constructeur : une copie de l'état 0, sans aucun pas. Le fil de l'interface la reçoit, puis la dessine. Les noms se posent sous les blocs les plus récents de leur genre dans la vue : à <i>maintenant</i>, ceux du premier tic ; au début de l'axe, ceux de la construction.",
        "Aucun tic avant le clic sur Démarrer, à 60 ms. La demande suivante part du premier @poll{réveil de la minuterie de l'interface}, 16 ms après la fin de la construction. Le moteur la traite aussitôt, mais n'y répond qu'à la fin de son premier tic, après ses deux pas, à 90 ms. Jusque-là, les réveils suivants restent sans flèche : une demande attend déjà. Après elle, chaque réveil en envoie une nouvelle ; ceux de 98 et 114 ms partent à la fin du dessin en cours.",
      ],
      fresh: "aucun élément nouveau : l'origine de l'axe est la construction du moteur",
      chrono: {
        construct: true,
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 2 * ms, paintCost: 8 * ms },
        settings: { tick: 20 },
        actions: [[60, "clic : démarrer", start]],
        live: "stopped",
        // The construction at 14 ms of the window: its request clear of the title of the engine lane.
        // On a phone, the view opens on the construction, the subject of the step (doc 44, n° 10).
        freeze: 126, window: 140, methods: true, openAtStart: true,
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "poll", "methods"], fresh: [],
      },
    },
    {
      layer: 4,
      title: "Un tic, de bout en bout",
      def: "Un <b>appel direct</b> exécute les slots d'un signal tout de suite, dans le fil qui l'émet, avant de rendre la main. C'est ce que fait la connexion par défaut quand le récepteur vit dans le fil qui émet le signal. <code>QSimulationEngine</code>, dans le fil de l'interface, émet <code>snapshotReady</code> ainsi, dans la réception.",
      text: [
        "En flux tiré, avec la période de livraison par défaut, une livraison suit ce chemin. Dans le fil de l'interface, la minuterie de livraison se réveille, et l'interface émet une demande. Le fil du moteur la traite entre deux tics. Si l'état atteint n'a pas encore été copié, après un pas neuf ou à la première demande, <i>deliverOnDemand()</i> le copie aussitôt. Sinon, la demande attend le tic suivant : la minuterie du moteur réveille <i>runTick()</i>, qui relit <code>dt</code>, appelle <code>step()</code> pour chaque pas dû, puis copie l'état par <code>frozenState()</code>. Le moteur emballe la copie dans un instantané, le dépose, et l'avis part.",
        "Dans le fil de l'interface, la réception prend l'instantané et émet <code>snapshotReady</code>. Le slot branché, <code>showSnapshot()</code> de la base, s'exécute aussitôt, dans la réception : il garde l'instantané et appelle <code>update()</code>. Le dessin vient plus tard, quand la boucle retire la demande de dessin : <code>paintEvent()</code> de la base ouvre un peintre et appelle <code>paintState()</code>, la méthode écrite.",
        "La demande suivante part du réveil suivant de la minuterie, et non de la fin de la réception. Un réveil qui tombe pendant une réception ou un dessin attend sa fin : la minuterie attend que son fil soit libre. Dans la figure, le réveil prévu à 33 ms part à 37 ms, à la fin d'une réception. À période nulle, la demande partirait de la fin de la réception, et un slot lent espacerait les copies. En flux synchrone, l'accusé part lui aussi après les slots : un slot lent y retarde aussi le moteur.",
        "<span class=\"fresh\"><b>L'état figé et l'instantané.</b></span> Une livraison porte l'état de la simulation jusqu'au dessin, sous trois formes. L'<b>état</b> vit dans la simulation, dans le fil du moteur : chaque pas le modifie. <code>frozenState()</code> en rend l'<b>état figé</b>, un <code>BallState</code> : une copie qui ne change plus. Le moteur l'emballe dans un <b>instantané</b>, un <code>Snapshot</code>, avec son horloge, <code>time</code>, le temps simulé, et <code>stepCount</code>, le nombre de pas ; avec aussi <code>dt</code>, le pas de temps, et les mesures du moteur. L'instantané passe par la case, puis par <code>snapshotReady</code>. La base de la vue le garde, et ne passe à <code>paintState()</code> que l'état figé qu'il porte. Le tableau dit, à chaque endroit du code, ce qu'on tient et comment y lire la hauteur [[h]].",
        "<div class=\"map-scroll\"><table class=\"map-table hold-table\"><thead><tr><th>Où l'on est</th><th>Ce qu'on tient</th><th>Comment lire la hauteur</th></tr></thead><tbody><tr><td data-label=\"Où l'on est\">dans la simulation, <code>Ball</code> : <code>step()</code>, <code>reset()</code> ; fil du moteur</td><td data-label=\"Ce qu'on tient\">l'état, que chaque pas modifie</td><td data-label=\"Comment lire la hauteur\"><code>self.h</code>, l'attribut où <code>Ball</code> garde la hauteur</td></tr><tr><td data-label=\"Où l'on est\">à la sortie de <code>frozenState()</code> : dans le moteur, qui l'appelle ; dans un test, avant la remise au moteur</td><td data-label=\"Ce qu'on tient\">l'état figé, un <code>BallState</code></td><td data-label=\"Comment lire la hauteur\"><code>simulation.frozenState().h</code>, dans un test</td></tr><tr><td data-label=\"Où l'on est\">dans un slot de <code>snapshotReady</code>, comme <code>showSnapshot()</code> ; fil de l'interface</td><td data-label=\"Ce qu'on tient\">l'instantané, un <code>Snapshot</code> : l'état figé, l'horloge et les mesures du moteur</td><td data-label=\"Comment lire la hauteur\"><code>snapshot.state.h</code> ; le temps simulé : <code>snapshot.time</code></td></tr><tr><td data-label=\"Où l'on est\">dans <code>paintState(painter, state)</code> de la vue ; fil de l'interface</td><td data-label=\"Ce qu'on tient\">l'état figé du dernier instantané gardé</td><td data-label=\"Comment lire la hauteur\"><code>state.h</code> ; le temps simulé : <code>self.snapshot().time</code>, jamais <code>None</code> pendant <code>paintState()</code></td></tr></tbody></table></div>",
      ],
      code: [
        "Le code de la base de la vue, fourni, abrégé : la réception, par un slot marqué <code>@Slot(Snapshot)</code>, et le dessin. <code>QBallView</code> n'en écrit que <code>paintState()</code>.",
        { code: "+# La base, fournie. QAbstractWidget : un QWidget qui accepte des méthodes abstraites.\n+class QSimulationView[S](QAbstractWidget):\n+    @Slot(Snapshot)\n+    def showSnapshot(self, snapshot: Snapshot[Any]) -> None:       # dans la réception\n+        if isinstance(snapshot.state, self.__stateType):   # un BallState, pour QBallView\n+            self.__snapshot = snapshot     # garde l'instantané reçu\n+            self.update()                  # demande un dessin, qui vient plus tard\n\n    @override\n+    def paintEvent(self, event: QPaintEvent) -> None:              # quand la boucle retire la demande\n+        with QPainter(self) as painter:    # le peintre, fermé à la fin du bloc\n+            if self.__snapshot is not None:\n+                self.paintState(painter, self.__snapshot.state)   # le dessin écrit par QBallView" },
      ],
      uml: {
        excerpt: "c25",
        lead: "Le chemin d'une livraison en diagramme. Le moteur livre le <code>Snapshot</code> par <code>snapshotReady</code>, et <code>showSnapshot()</code> de la base le reçoit ; chacun garde le dernier, dans un attribut privé. <code>paintEvent()</code> de la base appelle <code>paintState()</code>, abstraite dans la base, écrite dans <code>QBallView</code>. <code>...</code> marque les membres omis.",
      },
      notes: [
        "Tic de 20 ms, deux pas par tic, période de livraison de 16 ms, slots de <code>snapshotReady</code> de 6 ms. Un @direct{losange} marque l'émission de <code>snapshotReady</code>, au début de la réception : sans file, son slot s'exécute aussitôt. La fenêtre s'ouvre après le démarrage : le premier losange est celui de <code>snapshotReady</code>.",
        "Pour suivre une livraison, de gauche à droite : le @poll{réveil de la minuterie de l'interface}, la @request{demande d'instantané}, le @tick{réveil du tic}, les @step{pas}, la @copy{copie}, le @put{dépôt}, l'@arrowUp{avis}, la @take{prise}, <code>snapshotReady</code> et <code>showSnapshot()</code> dans la @slot{réception}, puis le @paint{dessin}, qui exécute <code>paintState()</code>.",
      ],
      fresh: "le @direct{losange} d'un signal émis en appel direct, sans file, avec son nom",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 3 * ms, copyCost: 2 * ms, slotCost: 6 * ms, paintCost: 8 * ms },
        settings: { tick: 20 },
        actions: [[1, "démarrer", start]],
        live: "commands",
        // The window opens after the reception of the state of the start (9 ms): its first diamond
        // is snapshotReady, the notion of the step (doc 31, n° 9).
        freeze: 138, window: 120, phoneEnd: 66, methods: true,   // phoneEnd: the wake-up due at 33 ms, gone at 37 ms
        signals: ["snapshotReady"],
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "poll", "methods", "direct"], fresh: "direct",
      },
    },
    {
      layer: 4,
      title: "Une commande, de bout en bout",
      def: "Côté code, une commande est un appel de méthode du moteur, comme <code>engine.start()</code>, dans le fil de l'interface. La méthode émet un signal en file vers le fil du moteur et rend la main aussitôt : l'appel n'attend pas son effet.",
      text: [
        "Le fil du moteur traite la commande entre deux de ses événements : après le tic en cours, et après un tic déjà dû à son arrivée, si le moteur est en retard. Il exécute alors <i>startRunning()</i>, <i>pauseRunning()</i> ou <i>applyConfig()</i>. Si son état de marche change, il émet <code>runStateChanged</code>, en file. <code>QSimulationEngine</code>, qui vit dans le fil de l'interface, le reçoit, met à jour <code>engine.runState()</code>, puis réémet <code>runStateChanged</code> en appel direct, vers le panneau par exemple. <code>engine.runState()</code> est donc en retard d'un tour de boucle sur la commande.",
        "La configuration du moteur, la vitesse par exemple, émet en plus <code>configChanged</code>, tout de suite, dans le fil de l'interface, sans attendre que le fil du moteur ait lu la valeur. Le signal porte la configuration demandée, un <code>EngineConfig</code> : le panneau l'affiche ; le moteur applique une vitesse au tic suivant.",
        "Les paramètres de la simulation, la gravité par exemple, changent aussi par une commande : <code>changeParameters(gravity=1.62)</code>. Le moteur retient la demande, une classe de données figée, et émet <code>parametersChanged</code> tout de suite. Le fil du moteur la remet à la simulation entre deux tics, par <i>applyParameters()</i> ; la simulation la relit au pas suivant.",
        "<code>modify(fonction)</code> sert à une action ponctuelle, qui ne définit pas l'expérience, comme une frappe sur la balle. Il passe une fonction au fil du moteur, qui l'appelle avec la simulation, entre deux tics. Elle capture donc des valeurs, jamais un widget. Le moteur connaît la classe de sa simulation : construit avec un <code>Ball</code>, <code>engine</code> est un <code>QSimulationEngine[Ball]</code>. Un vérificateur de types contrôle donc que <code>kick</code> reçoit un <code>Ball</code>.",
        "Le moteur publie aussi après les commandes qui changent la simulation ou l'arrêtent : la pause, un pas, une réinitialisation, et une modification ou un changement de paramètres faits à l'arrêt. L'interface reçoit alors un instantané sans tic.",
        "Un paramètre qui change l'état de départ, la hauteur initiale par exemple, porte la métadonnée <code>reset</code> dans sa déclaration. Son changement fait réinitialiser la simulation dans le même traitement du fil du moteur : aucun pas ne s'insère entre les deux, et une seule publication suit. En marche, le moteur s'arrête, comme pour <code>reset()</code>. Une modification qui change l'état de départ le demande elle-même : <code>modify(fonction, reset=True)</code>.",
      ],
      code: [
        "Les commandes de la figure, appelées par les slots des boutons :",
        { code: "+engine.start()                 # rend la main ; startRunning() suit, fil du moteur\n+engine.setSpeed(2.0)           # configChanged tout de suite ; effet au tic suivant\n+engine.pause()                 # après le tic en cours ; publie l'état atteint\n+engine.changeParameters(gravity=1.62)   # celle de la Lune, en m/s² ; parametersChanged tout de suite\n\n+def kick(simulation: Ball) -> None:     # une action ; dans le fil du moteur, entre deux tics\n+    simulation.v += 2.0                 # une vitesse vers le haut, en m/s : une valeur, jamais un widget\n\n+engine.modify(kick)            # à l'arrêt : publie aussitôt après" },
        "Les paramètres déclarés, puis un changement suivi d'une réinitialisation. <code>Ball</code> dérive alors de <code>Simulation[BallState, BallParameters]</code> et lit ses paramètres par <code>self.parameters()</code> :",
        { code: "@dataclass(frozen=True)\n+class BallParameters:                    # les paramètres de Ball, figés ; un défaut par champ\n+    gravity: float = 9.81                 # en m/s² ; en direct : relue à chaque pas\n+    startHeight: float = field(default=1.0, metadata={\"reset\": True})   # en m, lue par reset()\n\n+engine.changeParameters(startHeight=2.0)   # un champ reset : reset() suit, sans pas entre les deux" },
      ],
      uml: {
        excerpt: "c26",
        lead: "Le moteur réduit aux membres de l'étape. <code>...</code> marque les membres omis. <code>Sim</code> est le type de la simulation reçue à la construction, ici <code>Ball</code> : la fonction passée à <code>modify()</code> reçoit donc une <code>Ball</code>.",
      },
      notes: [
        "Clics sur Démarrer, ×2, Pause, puis Modifier, à l'arrêt : une frappe sur la balle, <code>kick()</code>. Chaque clic émet sa commande à la fin de son bloc et rend la main.",
        "Le @direct{losange} <code>configChanged</code> suit le clic ×2. Le moteur lit la vitesse après son tic ; le tic suivant fait quatre pas au lieu de deux. La pause attend la fin du tic ; <code>runStateChanged</code> part alors du fil du moteur, et l'interface l'apprend plus tard. La modification, à l'arrêt, est suivie d'une copie et d'une livraison.",
      ],
      fresh: "aucun élément nouveau : les commandes, leurs méthodes et leurs signaux, tous déjà vus",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 4 * ms, copyCost: 1 * ms, paintCost: 6 * ms, modifyCost: 2 * ms },
        settings: { tick: 20 },
        actions: [[24, "clic : démarrer", start], [50, "clic : ×2", function* (e) { yield* e.setSpeed(2); }],
                  [74, "clic : pause", (e) => e.pause()], [100, "clic : modifier", (e) => e.modify(() => {})]],
        live: "stopped",
        freeze: 128, window: 120, methods: true, names: { modify: "kick()" }, signals: ["configChanged"],
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "poll", "methods", "direct"], fresh: [],
      },
    },
    {
      layer: 4,
      title: "L'erreur et l'arrêt",
      def: "Un <b>appel bloquant</b> ne rend la main qu'une fois son attente finie : pendant ce temps, son fil ne traite aucun événement. <code>shutdown()</code> en est un. Il arrête le moteur, puis attend la fin de son fil.",
      text: [
        "Une exception levée par la simulation, dans <code>step()</code> ou une autre méthode du contrat, arrête la minuterie du moteur. Le fil du moteur émet <code>errorOccurred</code>, qui porte le message, puis <code>runStateChanged</code> vers Erreur, en file et dans cet ordre : l'interface connaît le message avant l'état de marche. Seule la réinitialisation sort de l'erreur pour reprendre ; <code>shutdown()</code> en sort aussi, mais vers l'arrêt définitif. En Erreur, le moteur ignore une fonction passée à <code>modify()</code> ; une exception qu'elle lève y mène, comme une exception de <code>step()</code>.",
        "<code>shutdown()</code>, dans le fil de l'interface, demande au fil du moteur de s'interrompre. Le tic en cours le lit entre deux pas : il finit son pas, publie si le flux le demande, et rend la main. Un tic déjà dû à l'appel de <code>shutdown()</code> part encore, mais lit d'abord la demande : il rend la main sans pas ni publication. L'interface attend la fin du fil. Puis elle passe à Arrêté et émet, en appel direct, <code>runStateChanged</code> si elle connaissait un autre état de marche, puis toujours <code>shutDownChanged</code>, même pour un moteur déjà arrêté. Les signaux du moteur encore en file sont ignorés : l'avis du dernier tic part encore, mais n'est plus traité, et son instantané reste dans la case.",
        "Le moteur ne peut pas interrompre un pas : un <code>step()</code> qui ne rend jamais la main bloque la fermeture, avec un avertissement chaque seconde.",
        "<code>shutdown()</code> s'appelle de lui-même à la fin de l'application, par <code>aboutToQuit</code>, si l'application existait à la construction du moteur. L'appeler dans le <code>closeEvent()</code> de la fenêtre rend l'arrêt explicite. À la destruction du moteur, seul son fil est arrêté, sans signal.",
      ],
      code: [
        "Le panneau, fourni, et ce qui s'écrit pour l'arrêt :",
        { code: "+panel = QSimulationControlPanel(engine)   # le panneau, fourni : il se branche lui-même au moteur\n+panel.setView(view)                       # il compte les images que la vue dessine\n\n+# Pour l'arrêt, la fenêtre principale devient une classe : main() crée window = QBallWindow(),\n+# à la place de QWidget(). Elle garde le moteur dans self.engine, que main() range (étape 24).\n+class QBallWindow(QWidget):\n    @override\n+    def closeEvent(self, event: QCloseEvent) -> None:   # appelée à la fermeture de la fenêtre\n+        self.engine.shutdown()                          # bloquant : attend la fin du fil du moteur\n+        super().closeEvent(event)                       # puis la fermeture ordinaire de QWidget" },
      ],
      uml: {
        excerpt: "c27",
        lead: "Les classes de l'erreur et de l'arrêt. Le moteur émet <code>errorOccurred</code>, puis <code>runStateChanged</code>. <code>reset()</code> sort de l'erreur ; <code>shutdown()</code> arrête le fil du moteur. Le panneau connaît le moteur et, par <code>setView()</code>, la vue : il compte les images que signale <code>framePainted</code>. La fenêtre possède le moteur et la vue, et arrête le moteur dans <code>closeEvent()</code>. <code>...</code> marque les membres omis.",
      },
      notes: [
        "Une exception au pas 3, puis Réinitialiser, Démarrer, et la fermeture de la fenêtre. L'erreur, puis l'état de marche, partent du fil du moteur au même instant. Aucun tic ensuite : la réinitialisation publie l'état 0 et laisse le moteur arrêté, jusqu'au clic sur Démarrer.",
        "À la fermeture, l'interface reste @wait{bloquée} jusqu'à la fin du fil du moteur, qui finit d'abord le pas en cours. Après elle, le couloir du moteur est @finished{terminé} : sa bande des états de marche s'arrête, et le diagramme encadre l'état de marche que connaît l'interface, Arrêté.",
      ],
      fresh: "l'@wait{attente bloquante} de l'interface, en contour pointillé comme celle du GIL, et le fil du moteur @finished{terminé}, en gris",
      chrono: {
        options: { ...shown, gil: false, dt: 0.010, stepCost: 6 * ms, copyCost: 1 * ms, paintCost: 5 * ms },
        settings: { tick: 20 },
        actions: [[1, "démarrer", start], [60, "clic : réinitialiser", (e) => e.reset()], [70, "clic : démarrer", start],
                  [94, "clic : fermer", (e) => e.shutdown()]],
        effects: [[4, (w) => { w.simulation.failAtStep = 3; }]],
        live: "states",
        // 12 ms more than before, on 132 ms: shutDownChanged named after shutdown() (doc 44, n° 13).
        freeze: 140, window: 132, methods: true, signalsAfter: ["shutDownChanged"], secondNames: ["errorOccurred"],
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "request", "poll", "methods", "direct", "wait", "finished"], fresh: ["wait", "finished"],
      },
      states: true,
    },
    {
      layer: 4,
      title: "La carte complète",
      def: "La <b>carte des fils</b> d'une application branchée au moteur dit, pour chaque méthode écrite ou fournie qui la touche, le fil qui l'exécute, ce qui la déclenche, et à quel moment.",
      text: [
        "<div class=\"map-scroll\"><table class=\"map-table\"><thead><tr><th>Méthode</th><th>Fil</th><th>Déclencheur</th><th>Moment</th></tr></thead><tbody><tr><td><code>Ball()</code> et ses paramètres</td><td>interface</td><td><code>main()</code></td><td>avant la remise au moteur</td></tr><tr><td><code>checkSimulation(simulation)</code></td><td>celui qui l'appelle : un test, ou <code>main()</code></td><td>l'appel</td><td>avant la remise, jamais après</td></tr><tr><td><code>QSimulationEngine(simulation, window)</code>, puis les <code>connect</code> et <code>panel.setView(view)</code></td><td>interface</td><td><code>main()</code></td><td>une fois, avant <code>app.exec()</code> ; après la construction, les <code>connect</code> et les réglages dans n'importe quel ordre</td></tr><tr><td><code>engine.start()</code>, <code>pause()</code>, <code>setSpeed()</code>, <code>changeParameters()</code>, <code>modify()</code>…</td><td>interface</td><td>un slot de bouton, ou le code</td><td>rendent la main aussitôt ; l'effet suit dans le fil du moteur</td></tr><tr><td><code>dt</code></td><td>moteur</td><td>un tic, un pas commandé, une copie</td><td>relu à chacun</td></tr><tr><td><code>step()</code></td><td>moteur</td><td>un tic ; la commande d'un pas</td><td>pour chaque pas dû</td></tr><tr><td><code>frozenState()</code></td><td>moteur</td><td>une demande, en flux tiré ; chaque tic qui calcule, en flux poussé ou synchrone ; la pause, un pas, une réinitialisation, une modification à l'arrêt</td><td>après les pas éventuels</td></tr><tr><td><code>reset()</code></td><td>moteur</td><td>la commande <code>reset()</code>, <code>modify(fonction, reset=True)</code>, ou le changement d'un paramètre marqué <code>reset</code></td><td>entre deux tics, puis une publication ; les paramètres restent</td></tr><tr><td>le changement des paramètres (fourni)</td><td>moteur</td><td>la commande <code>setParameters()</code> ou <code>changeParameters()</code></td><td>entre deux tics ; un paramètre marqué <code>reset</code> fait suivre <code>reset()</code> dans le même traitement</td></tr><tr><td>la fonction de <code>modify()</code></td><td>moteur</td><td>la commande <code>modify()</code></td><td>entre deux tics ; avec <code>reset=True</code>, <code>reset()</code> suit dans le même traitement</td></tr><tr><td>le réveil de la minuterie de livraison (fourni)</td><td>interface</td><td>sa minuterie, toutes les 16 ms par défaut</td><td>une demande, en flux tiré, si aucune n'attend</td></tr><tr><td><code>showSnapshot()</code> de la base (fournie)</td><td>interface</td><td><code>snapshotReady</code>, en appel direct : un avis, la minuterie de livraison en flux poussé, ou la livraison qui suit un réglage du flux ou de la période</td><td>dans la réception</td></tr><tr><td><code>paintEvent()</code> de la base (fournie), puis <code>paintState()</code></td><td>interface</td><td>la demande de dessin que poste <code>update()</code></td><td>plus tard, quand la boucle la retire</td></tr><tr><td>les slots du panneau (fourni) : <code>showRunState()</code>, <code>showConfig()</code>, <code>showError()</code></td><td>interface</td><td><code>runStateChanged</code>, <code>configChanged</code>, <code>errorOccurred</code>, en appel direct</td><td>aussitôt après le signal</td></tr><tr><td>le compteur d'images du panneau (fourni)</td><td>interface</td><td><code>framePainted</code> de la vue, en appel direct, relié par <code>setView()</code></td><td>à la fin de chaque dessin</td></tr><tr><td><code>closeEvent()</code>, puis <code>shutdown()</code></td><td>interface</td><td>la fermeture de la fenêtre</td><td>bloque jusqu'à la fin du fil du moteur</td></tr><tr><td><code>refreshMeasures()</code> du panneau (fourni)</td><td>interface</td><td>sa propre minuterie, toutes les 250 ms</td><td>lit le moteur côté interface, sans lien avec son fil</td></tr></tbody></table></div>",
        "Tout ce qui s'écrit pour la simulation s'exécute dans le fil du moteur ; tout ce qui s'écrit pour la vue, et tout le panneau, dans le fil de l'interface. D'un fil à l'autre, rien ne passe que par des signaux en file, avec leurs valeurs, et par la case, qui porte les instantanés. Seul l'arrêt y ajoute la demande d'interruption, que le tic lit avant son premier pas, puis entre deux pas.",
      ],
      notes: [
        "La vue d'ensemble, avec les noms, sur la livraison par défaut du moteur : flux tiré, période de 16 ms. Une modification, une frappe sur la balle, puis une pause et une réinitialisation. La réinitialisation efface l'effet de la frappe : <code>reset()</code> remet l'état à son point de départ, avec les paramètres en vigueur. La figure n'a pas de panneau : sa minuterie n'y est pas dessinée.",
        "Un @poll{réveil de la minuterie de l'interface} sans flèche : une demande attend déjà la réponse du moteur, il n'en envoie pas d'autre.",
      ],
      fresh: "aucun : tout est là",
      states: true,
      chrono: {
        options: { gil: true, clickCost: 2 * ms, slotCost: 2 * ms, dt: 0.010, stepCost: 3 * ms, copyCost: 1 * ms, paintCost: 4 * ms, modifyCost: 2 * ms },
        settings: { tick: 30, delivery: 16, policy: "OnDemand" },
        actions: [[1, "démarrer", start], [52, "clic : modifier", (e) => e.modify(() => {})], [80, "clic : pause", (e) => e.pause()],
                  [100, "clic : réinitialiser", (e) => e.reset()]],
        live: "overview",
        freeze: 128, window: 120, methods: true, names: { modify: "kick()" },
        lanes: [["gui", "Fil de l'interface"], ["box", "La case"], ["engine", "Fil du moteur"]],
        layers: [...flowLayers, "gil", "request", "ack", "timerOff", "poll", "methods", "direct", "drain"], fresh: null,
      },
    },
  ];

  return { Layers, Steps };
}));
