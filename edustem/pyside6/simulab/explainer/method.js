/*
 * The light method, "Développer une simulation" (T-208, refonte; T-231): a direct tutorial, little to
 * read. Plan: simulab/__work__/explainer/approche/plan_allegement.md; the redesign of the
 * implementation pages: edustem/__work__/pilotage/orchestration_5.md, §4. The detailed method of
 * before (approach.js) stays served as it was, at #approche-detaillee; each implementation page links
 * to its step there, and the technical summary to its start. This module never changes it.
 *
 * The pages, in the order of reading (Order): the presentation (0), then each step n followed by its
 * implementation page (« Étape n · mise en oeuvre », key "an"), then the technical summary (12). The
 * buttons « Précédent » and « Suivant », the arrows of the head and the arrow keys follow the steps
 * (T-307): 0, 1, 2, ..., 11, 12; the card of a step opens its implementation page, whose « Précédent »
 * leads back to its step and « Suivant » on to the next step. Steps 1 to 5 are the essentials; 6 to 10
 * complete them, recommended but not required; 11 (T-348) turns the window into a panel of Simulab,
 * a tab of QSimulabWindow, a group apart (« Dans Simulab »). The addresses: #approche, #approche-etape-n, #approche-mise-en-oeuvre-n (the former
 * #approche-appoint-n still answers, and is rewritten), #approche-resume. The key of a page, as in
 * method_api.js: "0" to "12", "a1" to "a11". Step 11 has no twin in the detailed method (approach.js,
 * ten steps): its implementation page links to no detailed step, and shows, instead of the overview
 * of the detailed method, the table of what moves from the window to the panel (moves).
 *
 * A step says its goal and its intention, in few words; the UML says the rest (second refonte,
 * 2026-11-22). Its template, without margin column, without code and without example:
 *   intent    Intention: one or two sentences (markup)
 *   steps     Démarche: two to four short items, in the imperative
 *   image     the excerpt in UML ({ uml, caption, key }), or at step 1 the table of the record
 *   design    Pourquoi cette conception: one or two sentences
 *   more      the three subjects of the details of its implementation page, named on its card
 *   then the table of the methods of the page (method_api.js, MethodApi.rowsFor(key)).
 * short and piece name the node of the diagram of the steps (method_figures.js,
 * MethodFigures.flowchartSvg): the piece the step adds, { text, code, theme } or a list of them (theme:
 * the part of the library, the colours of the UML); tip, the tooltip of its node.
 *
 * An implementation page (Implementations[n - 1], T-231), in this order:
 *   the opening   its title, its subtitle (the title of the step), the overview « Où en est
 *                 l'application » (approach_figures.js)
 *   parts         « Fourni, écrit, branché »: three rows, what the library provides, what is written,
 *                 how it is wired
 *   write         « À écrire »: a concise list, what and why, each item with its subject in bold;
 *                 result, the expected result, its last item, on one line; at step 4, the sketch of
 *                 the window (MethodFigures.windowSketchSvg)
 *   code          « La structure du code »: snippets { file, code } of structure only (inheritance,
 *                 decorators, signatures, wiring, short comments; "..." stands for a body); numbered
 *                 from 1, each one; a line that starts with "+" is added at this step, in the yellow
 *                 of the new, and its decorator in bold
 *   details       « Détails et considérations »: a compact list; a string, or [symptom, cause], or a
 *                 table { head, rows }
 *   references    grouped by theme: the step of the detailed method, the steps of the routes and the
 *                 sections of the reference (Links), the complements (more)
 *   then the table of its methods. Never a complete program, never a screenshot.
 *
 * In the texts, the markup of the routes: [[...]] a formula, {term} a tooltip (terms.js).
 *
 * The head of every page is the map of the routes (explainer.js, mapHtml): two groups, « L'essentiel »
 * and « Pour compléter », one segment per step, and the technical summary, a part apart. On an
 * implementation page, the segment of its step is current and carries a small « + ».
 *
 * Every helper is optional: without method_figures.js, a discreet slot for the diagram and the
 * sketch; without method_api.js, a discreet slot for the tables; without an excerpt of uml.js, a
 * discreet frame with its caption. Under node, everything that renders HTML is pure.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(null);
  else root.Method = factory(root);
}(typeof self !== "undefined" ? self : this, function (browser) {
  "use strict";

  const Title = "Développer une simulation";
  // The central message (plan, §6.1), then the two pages of a step and the two groups (T-231).
  const Lead = [
    "Une simulation part d'un minimum qui tourne, sans fenêtre, puis grandit pièce à pièce.",
    "Chaque étape a deux pages : son intention, puis sa mise en oeuvre. « Suivant » mène à l'étape suivante.",
    "Les étapes 1 à 5 sont l'essentiel. Les étapes 6 à 10 complètent : recommandées, pas obligatoires ; une première version fonctionne sans elles.",
    "L'étape 11 range la simulation dans Simulab, l'application à onglets.",
  ];
  // What to have before step 1 (the presentation, under the lead): counted with the lead.
  const Before = "Prérequis : Python ≥ 3.13 ; <code>pip install PySide6 numpy pyqtgraph</code>. <code>edustem</code> ne s'installe pas : c'est un dossier de l'archive du projet. Les fichiers écrits vont dans le dossier qui le contient, d'où se lancent les commandes.";

  // ====== The eight questions of the record (step 1; T-308) ======

  // Each question of the record: where its answer goes (the table of step 1), and « un peu plus »,
  // its directions and considerations, on the implementation page of step 1 (QuestionsLead, then one
  // section per question, anchored at fiche-question-n): what is expected, and the traps. Stated in
  // general, without any example, like the rest of the method (T-321).
  const QuestionsLead = "Chaque réponse est une définition formelle : des mots et des équations, avec leurs unités ; jamais du code. Le code de l'étape 2 traduit ces réponses.";
  const Questions = [
    {
      question: "Quel système ?",
      where: "la classe de la simulation, <code>MySimulation</code> (étape 2)",
      expect: "Une ou deux phrases qui nomment le système et ses limites : ce qui est simulé, ce qui reste dehors. Les sept autres réponses décrivent ce système, et lui seul.",
      traps: [
        "Un sujet trop vaste : son état ne tiendrait pas en quelques grandeurs, ni en quelques tableaux.",
        "Un phénomène sans règle connue : sans règle écrite en équations, il n'y a rien à calculer.",
      ],
    },
    {
      question: "Quel {état} ?",
      where: "l'état, dans <code>MySimulation</code> ; sa copie figée, <code>MyState</code> (étape 2)",
      expect: "Les grandeurs qui suffisent à prévoir la suite. Pour chacune : son symbole, son unité et sa forme, un nombre ou un tableau de [[n]] valeurs. Rangées en colonne, elles forment le vecteur d'état, [[\\bold{s}]].",
      traps: [
        "Une grandeur oubliée : quand la règle porte sur une accélération, la position seule ne suffit pas ; la vitesse fait aussi partie de l'état.",
        "Une grandeur qui se déduit des autres, comme une énergie : elle reste hors de l'état ; l'interface la calcule (étape 5).",
        "Une constante : c'est un paramètre (question 4).",
      ],
    },
    {
      question: "Quel état initial ?",
      where: "la remise au départ, <code>reset()</code> (étape 2)",
      expect: "La valeur de chaque grandeur au départ, [[\\bold{s}_0]] : une valeur fixe, ou un tirage, avec sa loi, son intervalle et sa {graine}. L'état initial respecte les contraintes du système.",
      traps: [
        "Un départ impossible, qui enfreint une contrainte du système : écrire la contrainte, puis la respecter.",
        "Un tirage sans graine fixe, ou un générateur qui n'est pas recréé à chaque remise au départ : deux départs diffèrent, et le test fondamental échoue (étape 2).",
      ],
    },
    {
      question: "Quels {paramètres|paramètre} ?",
      where: "un argument du constructeur de la simulation (étape 2), puis un champ de <code>MyParameters</code>, la classe de données figée des paramètres, que le moteur change en marche (étape 6)",
      expect: "Les grandeurs de la règle qui restent constantes d'un pas à l'autre. Pour chacune : son symbole, sa valeur par défaut, son unité et l'intervalle des valeurs acceptées. Cet intervalle deviendra la validation de <code>MyParameters</code> et les bornes de son contrôle (étape 6).",
      traps: [
        "Un paramètre rangé dans l'état : aucune règle ne le fait évoluer. La copie figée de l'état peut toutefois porter sa valeur, quand le dessin en a besoin.",
        "Un paramètre qui fixe la taille de l'état, comme un nombre d'éléments : le changer recrée l'état ; son champ porte la marque <code>reset</code> (étape 6).",
        "La vitesse du panneau, Speed, n'est pas un paramètre du sujet : elle fait partie de la configuration du moteur, et ne touche pas la règle (étape 10).",
      ],
    },
    {
      question: "Quel {pas de temps} ?",
      where: "le pas de temps de la simulation, <code>dt</code> (étape 2)",
      expect: "La valeur de [[Δt]], en secondes, et sa raison. On le choisit constant : après [[k]] pas, [[t_k = k·Δt]]. Devenu un paramètre (étape 6), il peut changer entre deux tics ; [[t_k = k·Δt]] ne vaut alors plus. Assez petit pour la justesse, assez grand pour que le calcul suive le temps réel. Pour le juger : refaire le calcul avec [[Δt/2]] ; si le résultat change peu, [[Δt]] convient.",
      traps: [
        "Un [[Δt]] trop grand : l'erreur de chaque pas s'accumule ; une énergie qui devrait se conserver dérive.",
        "Un [[Δt]] trop petit : il faut beaucoup de pas par seconde simulée ; quand le calcul ne suit plus, le moteur prend du retard, et le panneau affiche Lagging (étape 10).",
      ],
    },
    {
      question: "Quelle règle ?",
      where: "le calcul d'un pas, <code>step()</code> (étape 2)",
      expect: "La {fonction de transition} : l'état suivant, calculé à partir de l'état courant, des paramètres et de [[Δt]], [[\\bold{s}_{k+1} = f(\\bold{s}_k, Δt)]]. Une équation par grandeur, dans l'ordre du calcul. Pour une loi continue, la {méthode d'intégration} employée. Puis les simplifications : ce que la règle néglige.",
      traps: [
        "Une règle qui lit autre chose que l'état, les paramètres et [[Δt]], comme l'heure de l'ordinateur : une grandeur manque à l'état ou aux paramètres.",
        "L'ordre des équations : la vitesse avant la position, ou l'inverse, ne donne pas la même méthode, ni le même résultat.",
        "Une règle écrite élément par élément : l'écrire pour tous les éléments à la fois, en vecteurs ; le code la calculera ainsi, avec numpy.",
      ],
    },
    {
      question: "Que voir et régler ?",
      where: "le dessin, <code>QMyView</code> (étape 5) ; un contrôle (étape 6)",
      expect: "Trois listes. Le dessin : ce que la vue montre, et à quelle échelle, en pixels par unité. Les courbes : chaque grandeur tracée contre le temps simulé, avec son unité. Les contrôles : un par paramètre réglable en marche, avec les bornes de la question 4.",
      traps: [
        "Montrer une grandeur que la copie figée de l'état ne porte pas, et qui ne s'en déduit pas : la vue et le graphique ne lisent qu'elle.",
        "Un contrôle sans bornes : une valeur que <code>MyParameters</code> refuse lève <code>ValueError</code> dans le slot du contrôle, et le paramètre ne change pas (étape 6).",
        "Une vue qui doit montrer chaque pas : par défaut, l'interface reçoit au plus une copie toutes les 16 ms, et des pas peuvent passer entre deux (étape 3). La simulation garde alors elle-même ce qu'il faut montrer.",
      ],
    },
    {
      question: "Comment savoir que c'est juste ?",
      where: "les tests (étape 9)",
      expect: "Des résultats connus d'avance, chacun écrit comme une égalité ou une inégalité, avec sa tolérance : un cas calculé à la main ; un {invariant}, une grandeur conservée ou une borne jamais franchie ; la même trajectoire, rejouée avec la même graine. Chacun deviendra un test du modèle (étape 9).",
      traps: [
        "Juger à l'œil : une dérive de 1 % ne se voit pas à l'écran.",
        "Une tolérance plus serrée que l'erreur de la méthode : le test échoue sans qu'il y ait de faute. Estimer cette erreur avec [[Δt/2]] (question 5).",
        "Un résultat attendu calculé par la même formule que la règle : le test recopie l'erreur au lieu de la trouver.",
      ],
    },
  ];
  // The link « un peu plus » of question n, in the table of step 1: it opens the implementation page
  // of step 1 at the section of the question (data-anchor, mount).
  const plainText = (text) => text.replace(/\{([^{}|]+)(?:\|[^{}]+)?\}/g, "$1").replace(/<[^>]+>/g, "");
  const questionId = (n) => `fiche-question-${n}`;
  const questionLink = (q, n) => `<button type="button" class="link m-question-link" data-page="a1" data-anchor="${questionId(n)}" aria-label="Un peu plus sur la question ${n} : ${plainText(q.question)}">un peu plus →</button>`;

  // ====== The pages of the steps: the presentation, ten steps, the summary ======

  const Pages = [
    {
      key: "0", level: "presentation", title: Title, short: "Présentation", piece: null,
    },
    {
      key: "1", n: 1, level: "essential", title: "Définir le sujet", short: "Sujet", piece: { text: "huit réponses" },
      tip: "Dire ce que la simulation représente, avant tout code. À la fin : les huit réponses de la fiche, écrites.",
      intent: "Dire le {sujet} de la simulation, avant tout code. Chaque réponse de la fiche deviendra une pièce du code.",
      steps: [
        "Répondre aux huit questions de la fiche par une définition formelle : en mots et en équations, pas en code.",
        "Donner son unité à chaque grandeur de l'état.",
        "Écrire la fiche en tête de <code>my_simulation.py</code>, dans sa docstring.",
        "Les noms en <code>My</code> sont des gabarits : les garder, ou les renommer d'après le sujet.",
      ],
      image: [{
        title: "La fiche",
        table: {
          head: ["Question", "Où ira la réponse", "Détails"],
          rows: Questions.map((q, i) => [q.question, q.where, questionLink(q, i + 1)]),
        },
      }],
      design: "La fiche sépare le modèle du code. L'état, les paramètres et la règle se décident une fois, sur papier ; le code ne fait que les traduire.",
      more: ["les huit questions et le gabarit", "les cinq fichiers", "les deux règles"],
    },
    {
      key: "2", n: 2, level: "essential", title: "Écrire la simulation et son test", short: "Simulation", piece: { text: "MySimulation", code: true, theme: "application" },
      tip: "L'état et la simulation, sans code Qt, puis leur test. À la fin : <code>checkSimulation()</code> rend <code>[]</code>.",
      intent: "Écrire l'état et la simulation, sans code Qt. Un test vérifie ensuite qu'elle respecte le {contrat} du moteur.",
      steps: [
        "Écrire <code>MyState</code>, l'{état figé} : une {classe de données} figée, aux champs non modifiables.",
        "Écrire <code>MySimulation</code> et les quatre membres du contrat.",
        "D'abord un squelette, sans phénomène ; le sujet le remplace après la dernière étape faite.",
        "Écrire le test fondamental, puis le lancer : <code>checkSimulation()</code> doit rendre <code>[]</code>.",
      ],
      image: [{
        uml: "a2l", caption: "<code>MySimulation</code> suit le contrat <code>Simulation</code> et rend un <code>MyState</code> : <code>S = MyState</code>. Les membres montrés se redéfinissent ; « ... » : ce qui reste à écrire, propre au sujet.",
        key: "Une boîte : une classe, son nom, puis ses membres. <code>S</code> : le type de l'état, ici <code>MyState</code>. Flèche pleine à pointe creuse : l'héritage. Trait pointillé : une dépendance, sa nature entre « ». <code>«property»</code> : une propriété ; <code>&#123;readOnly&#125;</code> : en lecture seule ; <code>&#123;query&#125;</code> : ne modifie rien. <code>«utility»</code> : un module de fonctions. <code>«dataclass»</code> au-dessus du nom et <code>&#123;frozen=True&#125;</code> sous lui : une classe de données de Python, dont les champs ne se réaffectent plus après la création ; c'est l'état figé. <code>...</code> : des membres à écrire, ou non montrés.",
      }],
      design: "La simulation ne connaît ni Qt ni le moteur : elle se teste seule, en quelques millisecondes. Le moteur ne lit que l'état figé, une copie qui ne change plus.",
      more: ["le squelette", "les quatre membres du contrat", "la graine"],
    },
    {
      key: "3", n: 3, level: "essential", title: "La faire tourner", short: "Tourner",
      // The engine, and the snapshot it delivers: the code of this step names Snapshot first (the
      // slot printSnapshot() receives a Snapshot[MyState]).
      piece: [{ text: "QSimulationEngine", code: true, theme: "engine" }, { text: "Snapshot", code: true, theme: "snapshot" }],
      tip: "La simulation tourne dans le moteur, sans fenêtre ; le moteur livre des instantanés, des <code>Snapshot</code>. À la fin : la console imprime le temps simulé.",
      intent: "Faire tourner la simulation dans le {moteur}, sans fenêtre. Le moteur l'exécute dans son propre {fil}, à chaque {tic}.",
      steps: [
        "Créer l'application Qt, puis le moteur, qui reçoit la simulation.",
        "Brancher un {slot} au {signal} <code>snapshotReady</code> : il reçoit chaque {instantané}.",
        "Régler le tic, puis lancer le moteur et la boucle d'événements.",
      ],
      image: [{
        uml: "a3", caption: "Le moteur possède la simulation et l'exécute ; il livre des <code>Snapshot</code> et garde le dernier. Chaque <code>Snapshot</code> possède son <code>MyState</code>, créé pour lui. <code>Snapshot</code> porte aussi <code>«dataclass»</code> et <code>&#123;frozen=True&#125;</code> : l'instantané est lui aussi une classe de données figée, qui emballe l'état figé. « ... » : ce qui reste à écrire, propre au sujet.",
        key: "Losange plein : la composition ; le tout, du côté du losange, possède la partie : il la crée, et elle disparaît avec lui. Trait plein à pointe ouverte : une association ; la classe garde une référence à l'autre. Les nombres aux extrémités, les multiplicités : <code>1</code>, exactement un ; <code>0..1</code>, aucun ou un. Le nom près d'une extrémité, le rôle : l'attribut qui désigne cette classe, <code>-</code> s'il est privé, <code>+</code> s'il est public. Le mot au milieu du trait dit ce que fait la relation.",
      }],
      design: "Dès sa construction, le moteur est le seul appelant de la simulation. Le fil principal, celui de l'interface, ne lit que les instantanés que lui porte la {livraison}, jamais l'état en cours de calcul.",
      more: ["l'état, l'état figé, l'instantané", "le tic et la livraison", "le départ et l'arrêt"],
    },
    {
      key: "4", n: 4, level: "essential", title: "Une fenêtre et le panneau", short: "Panneau", piece: { text: "QSimulationControlPanel", code: true, theme: "panel" },
      tip: "Une fenêtre qui possède le moteur, et le panneau fourni. À la fin : Start, Pause, Step et Reset agissent.",
      intent: "Ajouter une fenêtre et le panneau de commande fourni. Ses boutons Start, Pause, Step et Reset commandent le moteur ; son {bandeau} dit s'il tourne.",
      steps: [
        "Écrire <code>QMyWindow</code> : elle crée le moteur et le panneau.",
        "Passer le moteur au panneau : il s'y branche lui-même.",
        "Dans <code>main()</code>, créer la fenêtre, puis l'afficher.",
      ],
      image: [{ uml: "a4", caption: "La fenêtre possède le moteur et le panneau ; le panneau commande le moteur. « ... » : les contrôles de la fenêtre, aux étapes suivantes." }],
      design: "La fenêtre possède le moteur : il vit et disparaît avec elle. Le panneau est fourni : ses boutons et ses mesures ne s'écrivent pas.",
      more: ["ce que le panneau montre", "ses réglages par programmation", "les deux normes de nommage"],
    },
    {
      key: "5", n: 5, level: "essential", title: "Dessiner l'état", short: "Dessin", piece: { text: "QMyView", code: true, theme: "application" },
      tip: "Une vue qui dessine l'état figé, branchée au moteur et au panneau. À la fin : le dessin bouge au fil des pas.",
      intent: "Dessiner l'état dans une vue, branchée au moteur et au panneau.",
      steps: [
        "Écrire <code>QMyView</code>, dérivée de <code>QSimulationView</code> : seule <code>paintState()</code> dessine.",
        "Brancher <code>snapshotReady</code> à <code>showSnapshot()</code> de la vue.",
        "Passer la vue au panneau : il mesure ses dessins, dans sa barre Load.",
      ],
      image: [{ uml: "a5l", caption: "<code>QMyView</code> hérite de <code>QSimulationView</code> ; elle écrit son constructeur et <code>paintState()</code>. « ... » : ce que le dessin du sujet demande de plus." }],
      design: "La base fournit le reste : elle garde le dernier instantané, demande le dessin et prépare le <code>QPainter</code>. Ce qui se déduit de l'état se calcule ici, dans le fil de l'interface.",
      more: ["le <code>QPainter</code>", "<code>paintEvent()</code>, à ne pas redéfinir", "dessiner le sujet"],
    },
    {
      key: "6", n: 6, level: "contact", title: "Régler en marche", short: "Régler", piece: { text: "changeParameters()", code: true, theme: "engine" },
      tip: "Un contrôle qui change un paramètre pendant que la simulation tourne. À la fin : la simulation suit le contrôle.",
      intent: "Changer un {paramètre} pendant que la simulation tourne.",
      steps: [
        "Déclarer les paramètres dans <code>MyParameters</code>, une classe de données figée, un défaut par champ, validée par <code>__post_init__()</code>.",
        "Marquer <code>reset</code> un champ dont le changement recrée l'état.",
        "Ajouter un contrôle borné par <code>setRange()</code> ; son slot appelle <code>engine.changeParameters()</code>.",
        "Relier <code>parametersChanged</code> à un slot qui remet les contrôles.",
      ],
      image: [{ uml: "a6", caption: "La fenêtre appelle <code>changeParameters()</code> ; le moteur retient les nouveaux paramètres, puis les remet à la simulation dans son fil, entre deux tics. <code>MySimulation</code> les relit par <code>parameters()</code> ; <code>MyParameters</code> est figée." }],
      design: "L'interface demande des paramètres neufs au moteur, qui les applique entre deux tics. Figés, ils passent d'un fil à l'autre sans risque ; la simulation les relit, sans copie.",
      more: ["les paramètres déclarés", "en direct ou par réinitialisation", "ce qui reste à <code>modify()</code>"],
    },
    {
      key: "7", n: 7, level: "contact", title: "Tracer une courbe", short: "Courbe", piece: { text: "plotSnapshot()", code: true, theme: "application" },
      tip: "Un graphique d'une grandeur contre le temps simulé. À la fin : la courbe suit la simulation.",
      intent: "Tracer une grandeur contre le temps simulé.",
      steps: [
        "Ajouter un graphique à la fenêtre, ici PyQtGraph.",
        "Brancher un slot à <code>snapshotReady</code> : il ajoute un point par instantané, sans dessiner.",
        "Donner les points à la courbe sur un minuteur, environ 15 fois par seconde.",
        "Borner la série ; la vider sur <code>simulationReset</code>, émis juste avant le premier instantané livré après une réinitialisation.",
      ],
      image: [{ uml: "a7l", caption: "Le moteur livre les instantanés ; un slot de la fenêtre les reçoit et allonge la série. Un minuteur la donne au graphique, un <code>PlotWidget</code> de PyQtGraph. Un autre slot vide la courbe sur <code>simulationReset</code>." }],
      design: "Un graphique n'est pas une <code>QSimulationView</code> : il se branche à la main. Chaque nouvelle série redessine toute la courbe : elle se redessine donc à sa propre cadence, vers 15 Hz, et non à chaque instantané.",
      more: ["le tampon borné", "la cadence du graphique", "une vue d'une autre nature"],
    },
    {
      key: "8", n: 8, level: "contact", title: "Les erreurs et l'arrêt", short: "Erreurs", piece: { text: "closeEvent()", code: true, theme: "application" },
      tip: "Une erreur de la simulation, lue dans le panneau ; la fermeture de la fenêtre, qui arrête le moteur.",
      intent: "Une {exception} levée par la simulation fait passer le moteur à l'{état de marche} Error. La fermeture de la fenêtre l'arrête.",
      steps: [
        "Pour voir l'erreur une fois, lever une exception dans <code>step()</code>, puis retirer la ligne.",
        "Lire, sous le bandeau, la dernière ligne de la {trace} : le message de l'exception. Reset en sort.",
        "Redéfinir <code>closeEvent()</code> : elle arrête le moteur à la fermeture.",
      ],
      image: [{ uml: "a8l", caption: "Le moteur émet <code>errorOccurred</code> ; <code>reset()</code> sort de l'erreur ; <code>shutdown()</code> arrête son fil." }],
      design: "Le moteur garde l'erreur au lieu de faire tomber l'application : la fenêtre reste ouverte et la montre. <code>shutdown()</code> rend l'arrêt explicite dans le code.",
      more: ["la trace dans le panneau", "les commandes ignorées en Error", "l'arrêt, et le mode de débogage"],
    },
    {
      key: "9", n: 9, level: "contact", title: "Vérifier le modèle", short: "Vérifier", piece: { text: "tests du modèle", theme: "application" },
      tip: "Des tests qui comparent le modèle à des réponses connues, possibles dès l'étape 2.",
      intent: "Vérifier que le modèle est juste, pas seulement sa forme.",
      steps: [
        "Pour chaque résultat connu, dernière question de la fiche, écrire un test du modèle.",
        "Un cas calculé à la main ; un {invariant} ; la trajectoire rejouée avec la même {graine}.",
        "Comparer avec une tolérance quand le modèle approche la solution exacte.",
      ],
      image: [{ uml: "a9", caption: "Les tests exercent la simulation seule, sans moteur. « ... » : les tests du modèle, un par réponse connue." }],
      design: "Sans moteur ni Qt, un test est rapide et reproductible. Le test fondamental vérifie la forme ; les tests du modèle vérifient le sens.",
      more: ["les quatre tests du modèle", "la tolérance", "le test avec le moteur"],
    },
    {
      key: "10", n: 10, level: "contact", title: "Configurer le moteur", short: "Configurer", piece: { text: "engineConfig()", code: true, theme: "application" },
      tip: "La configuration du moteur : le tic, la vitesse et la livraison. La simulation propose son tic ; le reste se règle devant un symptôme.",
      intent: "Choisir la configuration du moteur : le tic, la vitesse, la livraison. La simulation propose la sienne ; l'interface la change en marche.",
      steps: [
        "Proposer le tic dans la simulation, par <code>engineConfig()</code> ; la ligne <code>setTickPeriod()</code> de la fenêtre part.",
        "Garder le reste par défaut ; devant un symptôme, choisir le réglage qui y répond.",
        "Pour essayer, régler Speed à 0.5 dans le panneau.",
        "Pour voir chaque réglage agir : <a class=\"link\" href=\"#cadences-situation-1\" data-lab=\"1\">le laboratoire des cadences</a>.",
      ],
      image: [{ uml: "a10l", caption: "La configuration du moteur, un <code>EngineConfig</code> figé. <code>MySimulation</code> propose la sienne par <code>engineConfig()</code> ; le moteur la change par <code>setConfig()</code>, ou un champ à la fois. <code>periodForRate()</code> donne la période d'un tic pour une fréquence." }],
      design: "La configuration se règle sans toucher la règle de la simulation. La simulation propose le tic qu'il lui faut ; le moteur part de cette configuration, et y revient par Restore defaults.",
      more: ["les trois façons de livrer", "les symptômes et leurs réglages", "la période de livraison"],
    },
    {
      // T-348: from the window of the method to a panel of Simulab, a tab of QSimulabWindow.
      key: "11", n: 11, level: "simulab", title: "Un panneau de Simulab", short: "Simulab", piece: { text: "QSimulationPanel", code: true, theme: "simulab" },
      tip: "La fenêtre devient un panneau de simulation, un onglet de Simulab. À la fin : la simulation tourne dans Simulab.",
      intent: "Ranger la simulation dans un onglet de Simulab, l'application à onglets. Un panneau de simulation, <code>QMyPanel</code>, y remplace la fenêtre <code>QMyWindow</code>.",
      steps: [
        "Écrire <code>QMyPanel</code>, dérivé de <code>QSimulationPanel[MySimulation]</code>, à partir de <code>QMyWindow</code>.",
        "Passer la simulation à la base : elle crée le moteur, que rend <code>engine()</code>.",
        "Écrire les méthodes abstraites : textes, vue, grisage des réglages, exportations.",
        "Dans <code>main()</code>, ajouter le panneau à <code>QSimulabWindow</code> par <code>addSimulationPanel()</code>.",
      ],
      image: [{
        uml: "a11", caption: "<code>QMyPanel</code> hérite de <code>QSimulationPanel</code> et écrit ses méthodes abstraites ; la base crée le moteur et le garde. <code>QSimulabWindow</code> reçoit les panneaux, un par onglet. « ... » : les autres membres ; dans <code>QMyPanel</code>, les autres méthodes abstraites (vue, grisage, exportations) et ce qui est propre au sujet.",
        key: "En italique : une classe ou une méthode abstraite ; une méthode abstraite se redéfinit obligatoirement. Les titres des compartiments disent la sorte : <i>abstract</i>, à écrire ; <i>overridable</i>, à redéfinir au besoin ; <i>provided</i>, à appeler seulement. <code>0..*</code> : aucun, un ou plusieurs. <code>Sim</code> : le type de la simulation, ici <code>MySimulation</code>.",
      }],
      design: "Simulab fournit ce qui est commun à ses onglets : le panneau de commande, les menus, la barre d'état, les exportations. Le panneau ne porte que ce qui est propre à sa simulation.",
      more: ["les deux panneaux", "les cadences et les mesures", "les paramètres, les exportations et le test du panneau"],
    },
    {
      key: "12", level: "summary", title: "Résumé technique", short: "Résumé", piece: null,
      tip: "Les éléments techniques en tableaux : les fichiers, les mots du moteur, toutes les méthodes, la liste de contrôle.",
    },
  ];

  const Essential = Pages.filter((p) => p.level === "essential");
  // The groups of the map, as in the diagram of the steps: the steps by their part; the summary, apart.
  const Groups = [{ name: "L'essentiel", level: "essential" }, { name: "Pour compléter", level: "contact" }, { name: "Dans Simulab", level: "simulab" }];
  const StepsOf = Pages.filter((p) => p.n);
  const Last = Pages.length - 1;
  // The order of reading (T-231): the presentation, each step then its implementation page, the
  // summary; the order of the tables of methods (MethodApi.PageOrder).
  const Order = ["0", ...StepsOf.flatMap((p) => [String(p.n), `a${p.n}`]), String(Last)];
  // The chain of the buttons « Précédent » and « Suivant », of the arrows of the head and of the
  // arrow keys (T-307): the presentation, the steps, the summary. An implementation page is off the
  // chain: back to its step, on to the next step.
  const Chain = ["0", ...StepsOf.map((p) => String(p.n)), String(Last)];

  // ====== The implementation pages (T-231) ======

  // The checklist, before handing the simulation to someone else: the technical summary only.
  const Checklist = { head: ["Pièce", "Ce qu'elle doit faire", "Étape"], rows: [
    ["la fiche", "huit réponses écrites, dont l'état initial, les simplifications de la règle et la façon de juger le résultat", "1"],
    ["<code>MyState</code>", "figée ; ses tableaux passés par <code>frozenCopy()</code> ; aucune grandeur qui se déduit d'une autre", "2"],
    ["<code>MySimulation</code>", "aucun code Qt ; ses paramètres relus par <code>parameters()</code>, jamais copiés dans un attribut ; <code>step()</code> se termine toujours ; un générateur, s'il y en a un, recréé dans <code>reset()</code> avec sa graine", "2, 6"],
    ["le test fondamental", "<code>checkSimulation()</code> rend <code>[]</code>", "2"],
    ["<code>main()</code>", "l'application créée avant le moteur ; <code>app.exec()</code> à la fin", "3, 4"],
    ["<code>QMyWindow</code>", "possède le moteur ; recommandé : l'arrête dans <code>closeEvent()</code>", "4 ; 8, recommandée"],
    ["<code>QMyView</code>", "<code>paintState()</code> seule ; ce qui se déduit de l'état se calcule ici", "5"],
    ["le graphique", "sa série bornée, vidée sur <code>simulationReset</code> ; donnée à la courbe par un minuteur, vers 15 Hz, jamais à chaque instantané", "7, recommandée"],
    ["<code>MyParameters</code>", "figée ; un défaut par champ ; <code>__post_init__()</code> refuse toute valeur hors du domaine ; <code>reset</code> sur chaque champ qui recrée l'état", "6, recommandée"],
    ["les réglages", "par <code>changeParameters()</code> seulement ; <code>setRange()</code> sur chaque contrôle, aux bornes de <code>MyParameters</code>", "6, recommandée"],
    ["les erreurs", "la ligne temporaire retirée", "8, recommandée"],
    ["les tests du modèle", "un cas connu, un invariant, la trajectoire rejouée, une valeur refusée ; ceux de la fiche, avec le sujet", "9, recommandée"],
    ["<code>QMyPanel</code>", "ses méthodes abstraites écrites ; <code>engine()</code> et <code>view()</code> jamais cachées par un attribut ; aucun réglage du moteur ; <code>parameterChanged</code> émis après chaque <code>changeParameters()</code> ; <code>showParameters()</code> redéfinie, appelée en dernière ligne du constructeur ; ses mesures dans des <code>QMeasureLabel</code>, lues par un minuteur 4 à 10 fois par seconde ; ses minuteurs démarrés dans <code>showEvent()</code>, arrêtés dans <code>hideEvent()</code> ; <code>assertFollowsContract()</code> passe", "11, dans Simulab"],
  ] };

  // The one rule for the skeleton and the subject (relecture 54): implementation pages 2 and 3 say it
  // in the same words; the summary says how.
  const SKELETON_RULE = "Le squelette reste jusqu'à la dernière étape faite, la 5 au moins, la 11 au plus : les résultats attendus de chaque page en dépendent. Le modèle du sujet peut s'écrire avant, à part, avec son propre test ; il ne remplace le squelette qu'ensuite : résumé technique, « Remplacer le squelette ».";

  const Implementations = [
    {
      n: 1,
      parts: [
        ["Fourni", "rien encore : aucune pièce de la bibliothèque à cette étape"],
        ["À écrire", "la fiche, dans la docstring de <code>my_simulation.py</code> ; les cinq fichiers, vides"],
        ["Branchement", "aucun : rien ne tourne encore"],
      ],
      write: [
        "<b>Créer les cinq fichiers</b>, vides, dans le dossier qui contient <code>edustem</code> : <code>my_simulation.py</code>, <code>test_my_simulation.py</code>, <code>q_my_view.py</code>, <code>q_my_window.py</code>, <code>main.py</code>.",
        "<b>Répondre aux huit questions de la fiche</b>, dans le gabarit : une définition formelle, en mots et en équations, avec ses unités ; pas de code. Chaque réponse deviendra une pièce du code.",
        "<b>Donner son unité à chaque grandeur</b> : une grandeur sans unité ne se vérifie pas.",
        "<b>Relire la règle</b> : elle n'emploie que l'état, les paramètres et [[Δt]] ; sinon, une grandeur manque à l'état ou aux paramètres.",
      ],
      result: "la fiche écrite, en tête de <code>my_simulation.py</code> ; rien ne tourne encore.",
      code: [
        { file: "my_simulation.py", code: `+"""<Le système> : ce qu'on simule, en une phrase.
+
+État : <grandeur> (<unité>), <grandeur> (<unité>), ...
+État initial : <la valeur de départ de chaque grandeur, ou son tirage et sa graine>
+Paramètres : <nom> = <valeur> (<unité>), ...
+Pas de temps : Δt = <valeur> s ; <la raison de cette valeur>
+Règle : <grandeur> au pas suivant = <expression de l'état, des paramètres et de Δt>
+Simplifications : <ce que la règle néglige>
+Voir et régler : <le dessin> ; <la grandeur tracée> ; <les contrôles>
+Juste si : <un cas dont on connaît la réponse> ; <une grandeur conservée, ou bornée>
+"""` },
      ],
      details: [
        "Le gabarit suit les huit questions ; la règle reçoit en plus ses simplifications, ce qu'elle néglige. Chaque trou, entre <code>&lt;</code> et <code>&gt;</code>, est à remplacer.",
        { head: ["Fichier", "Contenu"], rows: [
          ["<code>my_simulation.py</code>", "<code>MyState</code> et <code>MySimulation</code> ; aucun import de Qt"],
          ["<code>test_my_simulation.py</code>", "les tests de la simulation, sans Qt"],
          ["<code>q_my_view.py</code>", "<code>QMyView</code>, la vue"],
          ["<code>q_my_window.py</code>", "<code>QMyWindow</code>, la fenêtre"],
          ["<code>main.py</code>", "la fonction <code>main()</code>, qui crée l'application et la fenêtre"],
        ] },
        "Python trouve <code>edustem</code> parce que les commandes se lancent depuis ce dossier : il cherche les modules dans le dossier du script lancé et dans le dossier courant.",
        "Les noms en <code>My</code> sont des gabarits : les garder, ou les renommer d'après le sujet, partout à la fois. Une classe dérivée de Qt commence par <code>Q</code>, son module par <code>q_</code>.",
        "L'{état} : les grandeurs qui suffisent à prévoir la suite. Une grandeur qui se déduit d'une autre n'en fait pas partie : l'interface la calculera, à l'étape 5.",
        "Un {paramètre} reste hors de l'état. Il est constant d'un pas à l'autre ; un réglage le change entre deux pas, à l'étape 6.",
        "Le {pas de temps} : assez petit pour la justesse, assez grand pour la vitesse. La fiche dit la raison de sa valeur.",
        "Deux règles valent pour toute la suite. Aucun code Qt dans la simulation. Une fois la simulation confiée au moteur, à l'étape 3, l'interface ne l'appelle plus jamais directement. L'interface, c'est la fenêtre et ce qu'elle montre.",
      ],
      more: [1],
      // « Un peu plus » for each question of the record (T-308): a section after the details. The
      // question without its tooltips, given once on this page, in its details.
      questions: Questions.map((q) => ({ ...q, question: plainText(q.question) })),
      // The key of the overview, under it, the first time it shows (relecture 54).
      overviewKey: "La vue d'ensemble, en tête des mises en oeuvre 1 à 10 : une pièce pleine est en place ; soulignée en jaune, elle s'ajoute à l'étape ; en pointillé, elle viendra plus tard. Un clic sur une pièce ouvre l'étape qui l'ajoute.",
    },
    {
      n: 2,
      parts: [
        ["Fourni", "<code>Simulation[S]</code>, le contrat ; <code>frozenCopy()</code> ; <code>checkSimulation()</code>, le test fondamental ; de <code>edustem.pyside6.simulab.core</code>"],
        ["À écrire", "<code>MyState</code> et <code>MySimulation</code>, dans <code>my_simulation.py</code> ; la classe de test, dans <code>test_my_simulation.py</code>"],
        ["Branchement", "aucun : la simulation se teste seule, sans moteur ni Qt"],
      ],
      write: [
        "<b><code>MyState</code></b>, l'état figé : une {classe de données} figée, au champ <code>values</code>, un tableau numpy. C'est la copie que l'interface lira.",
        "<b><code>MySimulation</code></b>, dérivée de <code>Simulation[MyState]</code> : le {contrat} du moteur, pour un état <code>MyState</code>.",
        "<b>Les quatre membres du contrat</b>, obligatoires : <code>dt</code>, <code>reset()</code>, <code>step()</code> et <code>frozenState()</code>, chacun marqué <code>@override</code>. Le moteur n'appelle qu'eux, et la propriété facultative <code>finished</code>, fausse par défaut : le squelette, sans fin, ne la redéfinit pas.",
        "<b>Le squelette</b>, une simulation minimale, sans phénomène : trois grandeurs tirées dans [[[0, 1[]] ; chaque pas les avance de [[Δt]], modulo 1 : à 1, une grandeur perd 1. Ses résultats sont connus d'avance.",
        "<b>Le test fondamental</b> : <code>checkSimulation()</code> exerce la simulation comme le moteur le fera ; il doit rendre <code>[]</code>, la liste vide.",
      ],
      result: "<code>python -m unittest test_my_simulation</code> se termine par <code>OK</code>.",
      code: [
        { file: "my_simulation.py", code: `+from dataclasses import dataclass
+from typing import override
+
+import numpy as np
+
+from edustem.pyside6.simulab.core import Simulation, frozenCopy
+
+
+@dataclass(frozen=True)
+class MyState:                                   # l'état figé
+    values: np.ndarray                           # les grandeurs, en lecture seule
+
+
+class MySimulation(Simulation[MyState]):         # le contrat, pour un MyState
+    def __init__(self, dt: float = 0.01, size: int = 3, seed: int = 0) -> None:
+        ...                                      # self.__dt, self.__size, self.__seed
+        self.reset()                             # l'état initial, dès la construction
+
+    @property
+    @override
+    def dt(self) -> float:
+        ...                                      # le pas de temps, en s
+
+    @override
+    def reset(self) -> None:
+        ...                                      # recréer default_rng(seed), tirer l'état
+
+    @override
+    def step(self) -> None:
+        ...                                      # un pas : s ← f(s, Δt), en numpy
+
+    @override
+    def frozenState(self) -> MyState:
+        ...                                      # une copie, par frozenCopy()` },
        { file: "test_my_simulation.py", code: `+import unittest
+
+from edustem.pyside6.simulab.core import checkSimulation
+
+from my_simulation import MySimulation
+
+
+class MySimulationTests(unittest.TestCase):
+    def testFollowsTheContract(self) -> None:   # le test fondamental
+        self.assertEqual(checkSimulation(MySimulation()), [])` },
      ],
      details: [
        "<code>Simulation[MyState]</code> : entre crochets, le type de l'état ; <code>Simulation</code> est une classe {générique}. Python ignore les crochets à l'exécution.",
        "Les valeurs se gardent dans des attributs privés, <code>self.__dt</code>, <code>self.__values</code> : le nom <code>dt</code> est pris par la propriété, en lecture seule. <code>Simulation</code> n'a pas de constructeur à appeler : <code>super().__init__()</code> est inutile.",
        "<code>@override</code>, importé de <code>typing</code>, marque un membre redéfini. Un {vérificateur de types} signale alors un nom mal écrit, avant l'exécution ; Python seul ne le vérifie pas.",
        "Une règle par membre. <code>dt</code> ne change qu'entre deux tics, par une modification (étape 6) ; le squelette le garde constant. <code>step()</code> ne fait ni <code>print</code> ni fichier, et se termine toujours. <code>frozenState()</code> copie, sans calculer. <code>reset()</code> remet l'état au départ, pas les réglages.",
        "Un tableau numpy entre dans l'état figé par <code>frozenCopy()</code>, une copie en lecture seule ; un <code>float</code> y passe tel quel.",
        "La {graine} : le générateur aléatoire, <code>np.random.default_rng(seed)</code>, se recrée dans <code>reset()</code>, avec sa graine. Créé une seule fois, dans <code>__init__</code>, il poursuivrait sa suite : le second <code>reset()</code> tirerait d'autres valeurs, et le test échouerait.",
        "La liste vide dit que la forme est respectée, pas que le modèle est juste : les tests du modèle viennent à l'étape 9.",
        SKELETON_RULE,
        ["la liste du test contient <code>reset() did not restore the initial state</code>", "le générateur créé dans <code>__init__</code>, et non recréé dans <code>reset()</code>"],
        ["<code>… must be declared with @dataclass(frozen=True)</code>", "<code>frozen=True</code> oublié sur <code>MyState</code>"],
        ["<code>array values of the frozen state is writable: use frozenCopy()</code>", "le tableau rendu tel quel, sans <code>frozenCopy()</code>"],
        ["un autre message", "chercher son message, mot pour mot, dans la figure du parcours de <code>checkSimulation()</code>, méthode détaillée, étape 2"],
        ["<code>TypeError</code> à la construction de <code>MySimulation</code>", "un membre du contrat manque, ou son nom est mal écrit"],
        ["<code>ModuleNotFoundError: No module named 'edustem'</code>", "la commande lancée hors du dossier qui contient <code>edustem</code>"],
      ],
    },
    {
      n: 3,
      parts: [
        ["Fourni", "<code>QSimulationEngine</code>, le moteur ; <code>Snapshot</code>, l'instantané ; <code>periodForRate()</code> ; de <code>edustem.pyside6.simulab.core</code>"],
        ["À écrire", "<code>main.py</code> : la fonction <code>main()</code> et le slot <code>printSnapshot()</code>"],
        ["Branchement", "<code>engine.snapshotReady.connect(printSnapshot)</code>"],
      ],
      write: [
        "<b>L'application Qt, d'abord</b>, un <code>QCoreApplication</code> : sans elle, le moteur ne tourne pas.",
        "<b>Le moteur</b>, qui reçoit la simulation : dès sa construction, il en est le seul appelant. Son {fil} démarre et attend.",
        "<b>Le slot <code>printSnapshot()</code></b>, branché à <code>snapshotReady</code> : il imprime le temps simulé, le nombre de pas et l'état de chaque {instantané}.",
        "<b>Le tic</b> : <code>setTickPeriod(periodForRate(60))</code>, 17 ms. Le temps simulé suit alors le temps réel.",
        "<b>Le départ</b> : <code>start()</code> ; une minuterie, <code>QTimer.singleShot(2000, app.quit)</code>, qui quitte l'application après deux secondes ; puis <code>app.exec()</code>, la boucle d'événements.",
      ],
      result: "<code>python main.py</code> imprime <code>t = 0.000 s, pas 0, état [...]</code>, puis environ 58 lignes par seconde, et se termine après deux secondes.",
      code: [
        { file: "main.py", code: `+import sys
+
+from PySide6.QtCore import QCoreApplication, QTimer, Slot
+
+from edustem.pyside6.simulab.core import QSimulationEngine, Snapshot, periodForRate
+
+from my_simulation import MySimulation, MyState
+
+
+@Slot(Snapshot)
+def printSnapshot(snapshot: Snapshot[MyState]) -> None:
+    ...                                          # imprime time, stepCount, state.values
+
+
+def main() -> int:
+    app = QCoreApplication(sys.argv)             # d'abord : le moteur en a besoin
+    engine = QSimulationEngine(MySimulation())   # le moteur, seul appelant de la simulation
+    engine.snapshotReady.connect(printSnapshot)
+    ...                                          # le tic, start(), singleShot(2000, app.quit)
+    return app.exec()                            # la boucle d'événements
+
+
+if __name__ == "__main__":
+    sys.exit(main())` },
      ],
      details: [
        "Trois mots, trois objets. L'<b>état</b> vit dans la simulation, et chaque pas le modifie. L'<b>état figé</b>, un <code>MyState</code>, est sa copie. L'<b>instantané</b>, un <code>Snapshot</code>, emballe l'état figé avec l'horloge du moteur.",
        { head: ["Où l'on est", "Ce qu'on tient", "Comment lire les valeurs"], rows: [
          ["dans <code>step()</code> ou <code>reset()</code> ; fil du moteur", "l'état", "<code>self.__values</code>"],
          ["dans un test, sans moteur", "l'état figé, un <code>MyState</code>", "<code>simulation.frozenState().values</code>"],
          ["dans un slot de <code>snapshotReady</code> ; fil de l'interface", "l'instantané, un <code>Snapshot[MyState]</code>", "<code>snapshot.state.values</code> ; <code>snapshot.time</code>"],
        ] },
        "« État » seul désigne toujours les grandeurs de la simulation. L'état initial est leur valeur au départ ; l'{état de marche} est celui du moteur.",
        "<code>@Slot(Snapshot)</code> déclare la fonction comme slot, branché à un signal.",
        "Le tic : à chaque tic, le moteur fait autant de pas que le temps réel écoulé en demande. Sans <code>setTickPeriod()</code>, la période vaut celle que propose la simulation, 0 pour le squelette : un pas par tic, au plus vite, et le temps simulé file.",
        "La {livraison} : au plus une toutes les 16 ms, et seulement après un pas neuf ; ici, une par tic de 17 ms.",
        "<code>start()</code> rend la main aussitôt ; rien n'est livré avant <code>app.exec()</code>. La minuterie ne se déclenche qu'une fois ; à la fin de l'application, le moteur s'arrête de lui-même.",
        SKELETON_RULE,
        ["la console reste muette", "<code>app.exec()</code> absent"],
        ["l'état initial seul, ou rien", "l'application créée après le moteur"],
        ["le temps simulé file, bien plus vite que le temps réel", "<code>setTickPeriod()</code> absent"],
        ["le programme ne se termine pas", "un <code>step()</code> qui ne se termine pas"],
      ],
    },
    {
      n: 4,
      parts: [
        ["Fourni", "<code>QSimulationControlPanel</code>, le panneau ; de <code>edustem.pyside6.simulab.widgets</code>"],
        ["À écrire", "<code>QMyWindow</code>, dans <code>q_my_window.py</code> ; <code>main.py</code>, réduit"],
        ["Branchement", "<code>QSimulationControlPanel(self.engine, self)</code> : le panneau se branche lui-même au moteur"],
      ],
      write: [
        "<b><code>QMyWindow</code></b>, un <code>QWidget</code> : elle reçoit ce que faisait <code>main()</code> : le moteur, l'impression des instantanés et le tic.",
        "<b>Le moteur, enfant de la fenêtre</b> : <code>QSimulationEngine(MySimulation(), self)</code>. Il disparaît avec elle.",
        "<b>Le panneau</b>, qui reçoit le moteur : ses boutons et ses mesures ne s'écrivent pas.",
        "<b>La disposition</b> : un <code>QHBoxLayout</code> ; à droite, une colonne, un <code>QVBoxLayout</code>, pour le panneau et les réglages à venir.",
        "<b><code>main.py</code>, réduit</b> : <code>QApplication</code> remplace <code>QCoreApplication</code>, car il y a des widgets. Retirer la fonction <code>printSnapshot()</code>, le moteur, son branchement, le tic, <code>start()</code>, la minuterie et leurs imports ; <code>window.show()</code> les remplace.",
      ],
      result: "la fenêtre s'ouvre, le {bandeau} à Stopped ; Start, Pause, Step et Reset agissent.",
      sketch: "La fenêtre, schématique. À droite, le panneau fourni, moteur arrêté. En pointillé, ce que les étapes suivantes ajoutent : la vue à gauche, les réglages et le graphique sous le panneau.",
      code: [
        { file: "q_my_window.py", code: `+from PySide6.QtCore import Slot
+from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
+
+from edustem.pyside6.simulab.core import QSimulationEngine, Snapshot, periodForRate
+from edustem.pyside6.simulab.widgets import QSimulationControlPanel
+
+from my_simulation import MySimulation, MyState
+
+
+class QMyWindow(QWidget):                        # la fenêtre ; elle grandit à chaque étape
+    def __init__(self) -> None:
+        super().__init__()
+        self.engine = QSimulationEngine(MySimulation(), self)    # enfant de la fenêtre
+        self.panel = QSimulationControlPanel(self.engine, self)  # se branche au moteur
+        layout = QHBoxLayout(self)
+        self.column = QVBoxLayout()               # la colonne de droite
+        self.column.addWidget(self.panel)
+        layout.addLayout(self.column)
+        self.engine.snapshotReady.connect(self.printSnapshot)
+        self.engine.setTickPeriod(periodForRate(60))
+
+    @Slot(Snapshot)
+    def printSnapshot(self, snapshot: Snapshot[MyState]) -> None:
+        ...                                       # printSnapshot(), devenue une méthode` },
        { file: "main.py", code: `import sys

+from PySide6.QtWidgets import QApplication
+
+from q_my_window import QMyWindow


def main() -> int:
+    app = QApplication(sys.argv)                 # des widgets : QApplication
+    window = QMyWindow()                         # le moteur, le panneau, l'impression
+    window.show()                                # Start, dans le panneau, lance le moteur
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())` },
      ],
      details: [
        "Le panneau a trois boutons : Start, qui devient Pause en marche, Step et Reset. La flèche de Step ouvre un menu, avec Tick ; celle de Reset, avec Restore defaults. Il règle la vitesse, Speed. Il affiche le temps simulé, le nombre de pas, la vitesse effective et la charge, Load.",
        "Tick fait, moteur arrêté, le travail d'un {tic} en marche : la période du tic, ici 17 ms, fois la vitesse, donne le temps simulé à calculer. Avec un pas de 10 ms, un pas, parfois deux ; le reste attend le Tick suivant. En ralenti, parfois aucun.",
        "La barre Load montre la charge en cinq parts. Le calcul et la copie sont le travail du fil du moteur ; les slots, le dessin de la vue et Other, celui du fil de l'interface.",
        "Other est tout le reste de ce fil : la mise en page, le dessin des autres widgets et des graphiques, l'envoi de l'image à l'écran. En marche, le panneau relit ses valeurs quatre fois par seconde : il pèse peu, quelques points, comptés dans Other.",
        "Le bandeau montre l'état de marche, Stopped, Running ou Error ; et Lagging : en marche, mais en retard sur le temps réel (étape 10).",
        "Le panneau se règle aussi par programmation : <code>setDetail()</code>, un niveau de détail ; <code>setOrientation()</code>, sa disposition. Le niveau fixe ce que le panneau montre et les réglages qu'il offre : la vitesse ; en Extended, aussi les périodes du tic et de livraison.",
        "<code>setVisibleSettings()</code> retouche ensuite les réglages offerts ; <code>detail()</code> rend alors <code>None</code> si aucun niveau ne correspond.",
        "Les noms suivent la norme de Qt, en camelCase : dans une classe Qt, dans une simulation de Simulab, un cadre qui suit Qt, et dans une fonction branchée au moteur, comme <code>printSnapshot()</code>. Le reste du programme suit la norme de Python, PEP 8.",
        ["le panneau reste grisé, sans commande", "le moteur n'a pas été passé à son constructeur"],
        ["<code>AttributeError: … has no attribute 'runStateChanged'</code>", "la fenêtre passée à la place du moteur"],
        ["en marche, la vitesse effective reste sous la vitesse réglée", "<code>step()</code> trop lent : numpy sur des tableaux entiers plutôt qu'une boucle Python"],
        ["en marche, la part Other de Load reste haute", "un travail hors de la vue : une étiquette changée à chaque instantané, un graphique redessiné à chaque instantané (étapes 7 et 11)"],
      ],
      more: [22],
    },
    {
      n: 5,
      parts: [
        ["Fourni", "<code>QSimulationView[S]</code>, la base des vues : elle garde le dernier instantané, demande le dessin et prépare le <code>QPainter</code> ; de <code>edustem.pyside6.simulab.widgets</code>"],
        ["À écrire", "<code>QMyView</code>, dans <code>q_my_view.py</code> : son constructeur et <code>paintState()</code>"],
        ["Branchement", "<code>snapshotReady</code> vers <code>showSnapshot()</code> de la vue ; <code>panel.setView(view)</code>"],
      ],
      write: [
        "<b><code>QMyView</code></b>, dérivée de <code>QSimulationView[MyState]</code> : son constructeur passe <code>MyState</code> à la base, qui ne garde que les instantanés de ce type.",
        "<b><code>paintState(painter, state)</code></b>, marquée <code>@override</code> : la seule méthode qui dessine. Le squelette y dessine une barre par grandeur, haute en proportion de sa valeur.",
        "<b>La vue dans la fenêtre</b> : <code>layout.addWidget(self.view, 1)</code>, avant la colonne. Elle va à gauche ; le facteur 1 lui donne toute la place libre.",
        "<b>Les deux branchements</b> : les instantanés vers <code>showSnapshot()</code> ; la vue au panneau, qui mesure ses dessins.",
        "<b>La console part</b> : retirer <code>printSnapshot()</code>, son <code>@Slot</code> et son <code>connect</code> ; la vue la remplace.",
      ],
      result: "en marche, trois barres montent pas à pas, puis retombent à 0.",
      code: [
        { file: "q_my_view.py", code: `+from typing import override
+
+from PySide6.QtGui import QPainter
+from PySide6.QtWidgets import QWidget
+
+from edustem.pyside6.simulab.widgets import QSimulationView
+
+from my_simulation import MyState
+
+
+class QMyView(QSimulationView[MyState]):         # dessine un MyState ; le reste est fourni
+    def __init__(self, parent: QWidget | None = None) -> None:
+        super().__init__(MyState, parent)         # la vue ne garde que les MyState
+
+    @override
+    def paintState(self, painter: QPainter, state: MyState) -> None:
+        ...                                       # dessiner state ; le QPainter est prêt` },
        { file: "q_my_window.py", code: `...
+from q_my_view import QMyView


class QMyWindow(QWidget):
    def __init__(self) -> None:
        ...
+        self.view = QMyView(self)                 # le dessin de l'état
        layout = QHBoxLayout(self)
+        layout.addWidget(self.view, 1)            # à gauche ; 1 : toute la place libre
        ...
+        self.engine.snapshotReady.connect(self.view.showSnapshot)
+        self.panel.setView(self.view)             # le panneau mesure ses dessins` },
      ],
      details: [
        "Un <code>QPainter</code> dessine dans un widget : formes, textes, couleurs. Il arrive prêt dans <code>paintState()</code>, et se ferme après l'appel.",
        "<code>paintEvent()</code> est fourni et ne se redéfinit pas : il ouvre le <code>QPainter</code>, puis appelle <code>paintState()</code>.",
        "Ce qui se déduit de l'état se calcule ici, dans le fil de l'interface, à partir de l'état reçu. Le temps simulé : <code>self.snapshot().time</code>, jamais <code>None</code> pendant le dessin.",
        "Dessiner le sujet : une échelle, en pixels par unité du sujet ; l'axe y retourné, car les pixels descendent ; puis une forme, <code>drawRect()</code>, <code>drawEllipse()</code>, <code>drawLine()</code> ou <code>drawPolygon()</code>.",
        "<code>panel.setView(view)</code> relie le signal <code>framePainted</code> de la vue au panneau : il compte chaque dessin et sa durée, la part du dessin dans Load.",
        ["la partie gauche de la fenêtre reste vide", "le <code>connect</code> vers <code>showSnapshot()</code> oublié"],
        ["<code>TypeError</code> à la construction de la vue", "<code>paintState()</code> absente ou mal nommée : la base l'exige"],
      ],
    },
    {
      n: 6,
      parts: [
        ["Fourni", "<code>engine.changeParameters(champ=valeur)</code> : le moteur retient les nouveaux paramètres et les remet à la simulation, entre deux tics ; <code>parameters()</code>, de la base <code>Simulation</code>, qui les rend"],
        ["À écrire", "<code>MyParameters</code>, dans <code>my_simulation.py</code> ; <code>MySimulation</code>, qui les reçoit et les relit ; un contrôle et son slot, dans <code>QMyWindow</code>"],
        ["Branchement", "<code>valueChanged</code> du contrôle vers le slot <code>applyRate()</code>, qui appelle <code>changeParameters()</code> ; <code>parametersChanged</code> du moteur vers <code>showParameters()</code>, qui remet les contrôles"],
      ],
      write: [
        "<b><code>MyParameters</code></b>, une classe de données figée : les arguments du constructeur, <code>dt</code>, <code>size</code> et <code>seed</code>, y deviennent des champs. Un {paramètre} neuf s'y ajoute, <code>rate</code>, le taux d'avance, en 1/s. Les bornes du domaine : des <code>ClassVar</code>.",
        "<b>La marque <code>reset</code></b> sur <code>size</code> et <code>seed</code> : leur changement recrée l'état. <code>dt</code> et <code>rate</code>, sans elle, s'appliquent en direct, au pas suivant.",
        "<b><code>__post_init__()</code></b> refuse toute valeur hors du domaine, par <code>ValueError</code> : un <code>dt</code> non positif ou infini, un <code>rate</code> hors de [[[MinRate, MaxRate]]], un <code>size</code> hors de [[[1, MaxSize]]], une <code>seed</code> négative.",
        "<b><code>MySimulation</code></b> dérive de <code>Simulation[MyState, MyParameters]</code>. Son constructeur reçoit les paramètres et les passe à la base, en premier. <code>dt</code>, <code>reset()</code> et <code>step()</code> les relisent par <code>self.parameters()</code> : chaque pas avance chaque grandeur de <code>rate</code> × <code>dt</code>.",
        "<b>Un contrôle</b>, un <code>QDoubleSpinBox</code>, libellé Rate, borné par les constantes de <code>MyParameters</code>. Son slot, <code>applyRate()</code>, appelle <code>engine.changeParameters(rate=value)</code>. <code>showParameters()</code>, slot de <code>parametersChanged</code>, le remet, signaux bloqués.",
      ],
      result: "en marche, Rate passé de 1 à 5 rend les barres cinq fois plus rapides.",
      code: [
        { file: "my_simulation.py", code: `+import math
+from dataclasses import dataclass, field
+from typing import ClassVar, override
...


+@dataclass(frozen=True)
+class MyParameters:                              # figée ; un défaut par champ
+    MinRate: ClassVar[float] = 0.1               # les bornes du domaine, aussi celles des contrôles
+    MaxRate: ClassVar[float] = 10.0
+    MaxSize: ClassVar[int] = 20
+
+    dt: float = 0.01                             # le pas de temps, en s ; en direct
+    size: int = field(default=3, metadata={"reset": True})   # le nombre de grandeurs
+    seed: int = field(default=0, metadata={"reset": True})   # la graine
+    rate: float = 1.0                            # le taux d'avance, en 1/s ; en direct
+
+    def __post_init__(self) -> None:
+        ...                                      # ValueError hors du domaine de chaque champ


+class MySimulation(Simulation[MyState, MyParameters]):
+    def __init__(self, parameters: MyParameters = MyParameters()) -> None:
+        super().__init__(parameters)            # en premier : la base les retient
        ...

    @property
    @override
    def dt(self) -> float:
+        return self.parameters().dt

    @override
    def step(self) -> None:
+        ...                                      # avance de rate × dt, lus dans self.parameters()` },
        { file: "q_my_window.py", code: `+from PySide6.QtWidgets import QDoubleSpinBox, QFormLayout, QHBoxLayout, QVBoxLayout, QWidget
...
+from my_simulation import MyParameters, MySimulation, MyState


class QMyWindow(QWidget):
    def __init__(self) -> None:
        ...
+        self.rateSpin = QDoubleSpinBox(self)
+        self.rateSpin.setRange(MyParameters.MinRate, MyParameters.MaxRate)
+        ...                                       # QFormLayout, le libellé Rate
+        self.rateSpin.valueChanged.connect(self.applyRate)
+        self.engine.parametersChanged.connect(self.showParameters)   # un fichier, Restore defaults
+        self.showParameters(self.engine.parameters())   # en dernier : les valeurs de départ
+
+    @Slot(object)
+    def showParameters(self, parameters: MyParameters) -> None:
+        ...                                       # chaque contrôle, ses signaux bloqués
+
+    @Slot(float)
+    def applyRate(self, value: float) -> None:
+        self.engine.changeParameters(rate=value)  # le moteur la remet à la simulation` },
        { file: "test_my_simulation.py", code: `        ...
+        self.assertEqual(checkSimulation(MySimulation(), changes={"size": 5, "rate": 2.0}), [])` },
      ],
      details: [
        "Le paramètre n'est pas la vitesse du moteur, Speed : celle-ci fait partie de la configuration du moteur, et dit combien de secondes simulées passent par seconde réelle (étape 10).",
        "Figée, une instance de <code>MyParameters</code> ne change jamais : un changement en crée une autre. <code>changeParameters(rate=2.0)</code> la construit à partir des paramètres demandés, la valide par <code>__post_init__()</code>, puis l'envoie au fil du moteur. La simulation n'en garde aucune copie : elle les relit.",
        "En direct ou par réinitialisation. Un champ sans la marque <code>reset</code> s'applique au pas suivant. Un champ marqué, comme <code>size</code>, fait réinitialiser la simulation par le moteur, dans le même traitement ; en marche, le moteur s'arrête. Un changement qui ne change aucune valeur ne fait rien.",
        "Deux gardes : <code>setRange()</code> n'offre jamais une valeur refusée ; <code>__post_init__()</code> refuse une valeur hors du domaine, pendant l'appel de <code>changeParameters()</code>, et rien ne change. Elle se teste à l'étape 9.",
        "Le test fondamental vérifie aussi les paramètres : leur forme, leur aller-retour en JSON, leur constance pendant <code>reset()</code> et <code>step()</code>. Avec <code>changes</code>, il compare l'état atteint après un changement à celui d'une simulation neuve construite avec eux : une copie gardée échoue.",
        "Ce qui reste à <code>modify()</code> : une action ponctuelle, qui ne définit pas l'expérience, comme un coup donné à une grandeur. <code>engine.modify(fonction)</code> fait exécuter la fonction par le fil du moteur, entre deux tics.",
        "Le piège de la capture : la fonction de <code>modify()</code> emporte une valeur, jamais un widget. Une <code>lambda</code> lit ses variables à son exécution, pas à sa création : le paramètre <code>value</code> d'un slot est sûr ; une variable de boucle ne l'est pas.",
        "Un <code>QFormLayout</code> range chaque contrôle à droite de son libellé ; il prend place dans la colonne, sous le panneau.",
        ["<code>ValueError</code> dans le slot du contrôle", "une borne du contrôle qui n'est pas celle de <code>MyParameters</code> : reprendre ses constantes"],
        ["après Restore defaults, le contrôle montre l'ancienne valeur", "<code>parametersChanged</code> n'est pas relié à <code>showParameters()</code>"],
        ["<code>RuntimeError: MySimulation declares parameters of type MyParameters, but none were given …</code>", "<code>super().__init__(parameters)</code> absent, ou appelé après <code>self.reset()</code>"],
        ["Rate n'agit qu'au prochain Reset", "une copie du paramètre gardée dans un attribut : relire <code>self.parameters()</code>"],
      ],
    },
    {
      n: 7,
      parts: [
        ["Fourni", "rien de la bibliothèque du moteur ; PyQtGraph, une bibliothèque de graphiques, installée avec les prérequis"],
        ["À écrire", "le graphique, son minuteur et les slots <code>plotSnapshot()</code>, <code>refreshPlot()</code> et <code>clearPlot()</code>, dans <code>QMyWindow</code>"],
        ["Branchement", "<code>snapshotReady</code> vers <code>plotSnapshot()</code>, <code>simulationReset</code> vers <code>clearPlot()</code>, à la main : un graphique n'est pas une <code>QSimulationView</code> ; le minuteur vers <code>refreshPlot()</code>"],
      ],
      write: [
        "<b>Le graphique</b> : <code>pg.PlotWidget()</code>, puis une courbe vide, <code>plot()</code>, dans la colonne de droite.",
        "<b>Deux tableaux numpy</b>, vides au départ, <code>np.empty(0)</code> : le temps simulé de chaque point, et la grandeur tracée.",
        "<b>Deux slots, deux cadences</b>. <code>plotSnapshot()</code> ajoute un point par instantané, sans dessiner. Un <code>QTimer</code> de 67 ms appelle <code>refreshPlot()</code>, environ 15 fois par seconde : <code>setData()</code> donne les points à la courbe, si un point est venu.",
        "<b>Un tampon borné</b>, <code>MaxPoints</code> : après chaque ajout, <code>np.append()</code>, la tranche <code>[-MaxPoints:]</code> ne garde que les derniers points ; sinon, l'application ralentit.",
        "<b>La série repart</b> à chaque réinitialisation : Reset, ou un champ marqué <code>reset</code> changé. Le moteur l'annonce par le signal <code>simulationReset</code>, juste avant de livrer le premier instantané qui la suit. Le slot <code>clearPlot()</code> y vide les deux tableaux.",
      ],
      result: "en marche, une courbe en dents de scie : la première grandeur monte, puis retombe à 0 ; Reset la vide.",
      code: [
        { file: "q_my_window.py", code: `+from typing import Final
+
+import numpy as np
+import pyqtgraph as pg
+from PySide6.QtCore import QTimer, Slot
...


class QMyWindow(QWidget):
+    MaxPoints: Final[int] = 2000                 # une constante : la taille du tampon
+    PlotPeriod: Final[int] = 67                  # en ms : environ 15 Hz
+
    def __init__(self) -> None:
        ...
+        self.plot = pg.PlotWidget(self)
+        self.curve = self.plot.plot()             # la courbe, vide au départ
+        ...                                       # deux tableaux vides ; le graphique à droite
+        self.plotChanged = False                  # un point venu depuis le dernier setData()
+        self.plotTimer = QTimer(self)             # la cadence du graphique
+        self.plotTimer.timeout.connect(self.refreshPlot)
+        self.plotTimer.start(self.PlotPeriod)
+        self.engine.snapshotReady.connect(self.plotSnapshot)
+        self.engine.simulationReset.connect(self.clearPlot)
+
+    @Slot()
+    def clearPlot(self) -> None:
+        ...                                       # vider les deux tableaux : la série repart
+
+    @Slot(Snapshot)
+    def plotSnapshot(self, snapshot: Snapshot[MyState]) -> None:
+        ...                                       # ajouter ; borner ; sans dessiner
+
+    @Slot()
+    def refreshPlot(self) -> None:
+        ...                                       # setData(), si un point est venu` },
      ],
      details: [
        "La bibliothèque de graphiques est au choix ; celle-ci tient en trois appels, <code>PlotWidget()</code>, <code>plot()</code> et <code>setData()</code>.",
        "Chaque <code>setData()</code> redessine toute la courbe. À chaque livraison, jusqu'à 62 fois par seconde, ce coût se répéterait pour rien : la courbe n'en devient pas plus lisible. Le minuteur borne ce coût à environ 15 dessins par seconde. À l'arrêt, sans point nouveau, il ne dessine rien.",
        "<code>Final</code>, de <code>typing</code>, marque une constante : <code>MaxPoints</code> et <code>PlotPeriod</code> ne changent plus. Leur nom suit la norme de Qt pour les constantes, en PascalCase.",
        "Une vue d'une autre nature, un widget qui ne dérive pas de <code>QSimulationView</code>, se branche ainsi. Facultatif : pour que le panneau compte ses dessins, elle passe leur durée à <code>countFrame()</code>, mesurée par <code>time.perf_counter()</code>.",
        "<code>simulationReset</code> est plus sûr qu'un test sur l'instantané. Le temps ne recule pas après une réinitialisation au temps 0. Et entre deux livraisons, le moteur ne garde que le dernier instantané publié : l'instantané livré après une réinitialisation n'est pas toujours au pas 0.",
        "Avec le sujet, la grandeur tracée devient un champ de <code>MyState</code>, ou une grandeur calculée à partir de l'état.",
        ["l'application ralentit à mesure que la courbe s'allonge", "le tampon n'est pas borné"],
        ["après Reset, un trait relie la fin de l'ancienne courbe au début de la nouvelle", "<code>simulationReset</code> n'est pas branché à <code>clearPlot()</code>"],
        ["la courbe reste vide, ou ne suit plus", "le minuteur n'est pas démarré, ou <code>plotSnapshot()</code> et <code>clearPlot()</code> ne notent pas le changement"],
      ],
      more: [21],
    },
    {
      n: 8,
      parts: [
        ["Fourni", "le moteur garde l'erreur : <code>errorOccurred</code>, <code>errorMessage()</code> ; le panneau la montre ; <code>shutdown()</code> arrête le moteur"],
        ["À écrire", "une ligne temporaire dans <code>step()</code>, pour l'essai ; <code>closeEvent()</code>, dans <code>QMyWindow</code>"],
        ["Branchement", "aucun nouveau : le panneau écoute déjà le moteur"],
      ],
      write: [
        "<b>Une ligne temporaire</b>, au début de <code>step()</code>, lève une {exception} : pour voir une fois le chemin d'une erreur.",
        "<b>Start</b> : le bandeau passe à Error, et la fenêtre reste ouverte. Sous le bandeau, la dernière ligne de la {trace} : le message.",
        "<b>Reset</b> sort de l'erreur. Retirer ensuite la ligne temporaire.",
        "<b><code>closeEvent()</code></b>, marquée <code>@override</code> : elle appelle <code>engine.shutdown()</code>, puis la fermeture ordinaire du widget. L'arrêt devient explicite dans le code.",
      ],
      result: "Error, puis Reset ; sans la ligne temporaire, tout repart ; fermer la fenêtre arrête le fil du moteur.",
      code: [
        { file: "my_simulation.py", code: `class MySimulation(Simulation[MyState]):
    ...
    @override
    def step(self) -> None:
+        raise RuntimeError("checking the error path")   # temporaire : à retirer
        ...` },
        { file: "q_my_window.py", code: `+from typing import Final, override
...
+from PySide6.QtGui import QCloseEvent
...


class QMyWindow(QWidget):
    ...
+    @override
+    def closeEvent(self, event: QCloseEvent) -> None:
+        self.engine.shutdown()                   # attend la fin du fil du moteur
+        super().closeEvent(event)                # puis la fermeture ordinaire` },
      ],
      details: [
        "Toute exception levée par la simulation, dans <code>step()</code> ou dans une fonction de <code>modify()</code>, fait passer le moteur à l'état de marche Error, <code>RunState.Error</code>.",
        "La trace du signal <code>errorOccurred</code> omet les lignes du moteur. Comme toute trace Python, elle finit par la ligne fautive, puis le message ; <code>errorMessage()</code> la garde.",
        "Le panneau montre toute la trace en infobulle ; réglé par <code>setDetail(QSimulationControlPanel.Detail.Extended)</code>, il l'affiche entière.",
        "En Error, le moteur ignore les commandes, <code>modify()</code> compris ; un changement de paramètres y est seulement retenu. Seul <code>reset()</code> en sort : l'état revient au départ, avec les paramètres en vigueur, moteur arrêté.",
        "<code>shutdown()</code> est bloquant : il attend la fin du tic en cours, puis celle du fil du moteur. Sans lui, le moteur s'arrête quand même, à la fin de l'application.",
        "Le débogage : <code>threaded=False</code>, à la construction, garde la simulation dans le fil de l'interface, où un débogueur pose ses points d'arrêt. Un pas long y gèle l'interface : ce mode sert au débogage seulement.",
        ["la fermeture attend sans fin, avec un avertissement chaque seconde", "un <code>step()</code> qui ne se termine pas"],
      ],
      more: [16],
    },
    {
      n: 9,
      parts: [
        ["Fourni", "<code>checkSimulation()</code>, déjà en place ; <code>unittest</code>, de Python ; <code>numpy.testing</code>, de numpy"],
        ["À écrire", "quatre tests du modèle, dans <code>MySimulationTests</code> ; trois sans l'étape 6"],
        ["Branchement", "aucun : les tests exercent la simulation seule, sans moteur ni Qt"],
      ],
      write: [
        "<b>Un cas connu</b> : après un pas de [[Δt]] = 0.25 s, chaque grandeur a avancé de 0.25, modulo 1. L'état initial tiré n'y change rien. Il attrape une règle mal écrite.",
        "<b>Un {invariant}</b> : après cent pas, à la fin, toutes les grandeurs sont dans [[[0, 1[]]. Il attrape une borne franchie.",
        "<b>La trajectoire rejouée</b> : dix pas, <code>reset()</code>, dix pas ; les mêmes états. Il attrape un tirage hors de la {graine}.",
        "<b>Une valeur refusée</b>, si l'étape 6 est faite : <code>MyParameters(rate=-1.0)</code> lève <code>ValueError</code>. Il attrape une garde absente.",
      ],
      result: "<code>python -m unittest test_my_simulation</code> : cinq tests, quatre sans l'étape 6, <code>OK</code>.",
      code: [
        { file: "test_my_simulation.py", code: `...
+import numpy as np
...


+def trajectory(simulation: MySimulation, steps: int = 10) -> list[np.ndarray]:
+    ...                                          # les valeurs, après chaque pas
+
+
class MySimulationTests(unittest.TestCase):
    def testFollowsTheContract(self) -> None:
        ...
+    def testEachStepAdvancesByDt(self) -> None:
+        ...                                      # un cas connu, modulo 1
+
+    def testValuesStayInTheUnitInterval(self) -> None:
+        ...                                      # un invariant
+
+    def testResetReplaysTheTrajectory(self) -> None:
+        ...                                      # la graine
+
+    def testRefusesABadParameter(self) -> None:
+        ...                                      # une valeur refusée ; étape 6` },
      ],
      details: [
        "Le premier test vaut avec ou sans l'étape 6 : <code>rate</code> vaut 1 au départ. Après l'étape 6, la simulation se construit par ses paramètres : <code>MySimulation(MyParameters(dt=0.25))</code>.",
        "Le test fondamental vérifie la forme ; les tests du modèle, le sens. Avec le sujet, les tests du squelette font place à ceux de la dernière question de la fiche ; le test fondamental reste.",
        "Les calculs en virgule flottante arrondissent : <code>0.1 + 0.2</code> ne vaut pas exactement <code>0.3</code>. <code>np.testing.assert_allclose()</code> compare donc avec une petite tolérance.",
        "La tolérance d'un vrai modèle se choisit plus large que son erreur. Pour estimer celle-ci, refaire le calcul avec un pas [[Δt/2]] : l'écart entre les deux résultats en donne l'ordre de grandeur.",
        "<code>np.testing.assert_array_equal()</code> compare exactement : la même graine redonne exactement les mêmes tirages.",
        "Un test avec le moteur existe aussi : il attend une condition, jamais un délai fixe. Le guide interactif du moteur le montre : <code>python -m edustem.pyside6.learning_app.simulab</code>.",
        ["la trajectoire rejouée diffère", "un tirage qui ne passe pas par le générateur recréé dans <code>reset()</code>"],
      ],
    },
    {
      n: 10,
      parts: [
        ["Fourni", "<code>EngineConfig</code>, la configuration du moteur, figée ; sur le moteur, <code>config()</code>, <code>setConfig()</code> et un réglage par champ : <code>setSpeed()</code>, <code>setTickPeriod()</code>, <code>setDeliveryPeriod()</code>, <code>setDeliveryPolicy()</code>"],
        ["À écrire", "<code>engineConfig()</code>, dans <code>MySimulation</code> : le tic qu'elle propose ; la ligne <code>setTickPeriod()</code> de <code>QMyWindow</code> part"],
        ["Branchement", "aucun : le moteur lit <code>engineConfig()</code> une fois, à sa construction"],
      ],
      write: [
        "<b>Le tic, proposé par la simulation</b> : <code>engineConfig()</code> rend <code>EngineConfig(tickPeriod=periodForRate(60.0))</code>, 17 ms, pour que le temps simulé suive le temps réel. Seuls la vitesse et le tic y comptent.",
        "<b>La fenêtre ne règle plus le tic</b> : sa ligne <code>setTickPeriod()</code> part. Le moteur part de la configuration que propose la simulation, et y revient par Restore defaults, dans le menu du bouton Reset du panneau.",
        "<b>Essayer la vitesse</b> : Speed à 0.5, dans le panneau ; par le code, <code>engine.setSpeed(0.5)</code>.",
        "<b>Devant un symptôme seulement</b>, choisir le réglage qui y répond : liste ci-dessous.",
        "<b>Avant de confier la simulation</b> à quelqu'un d'autre : la liste de contrôle du résumé technique.",
      ],
      result: "Effective speed indique près de ×0.50 : le temps simulé avance deux fois moins vite que le temps réel ; Restore defaults le ramène à ×1.",
      code: [
        { file: "my_simulation.py", code: `+from edustem.pyside6.simulab.core import EngineConfig, Simulation, frozenCopy, periodForRate
...


class MySimulation(Simulation[MyState, MyParameters]):
    ...
+    @override
+    def engineConfig(self) -> EngineConfig:      # lue une fois, par le constructeur du moteur
+        return EngineConfig(tickPeriod=periodForRate(60.0))   # 17 ms : suit le temps réel` },
      ],
      details: [
        "Un <code>EngineConfig</code> a quatre champs : <code>speed</code>, la vitesse ; <code>tickPeriod</code>, la période du tic ; <code>deliveryPeriod</code>, la période de livraison ; <code>deliveryPolicy</code>, le flux. Le moteur la rend par <code>config()</code> et la change par <code>setConfig()</code> ; <code>configChanged</code> annonce chaque changement, et le panneau le suit.",
        "Trois niveaux. <code>EngineConfig()</code>, le défaut absolu : un pas par tic, au plus vite. <code>engineConfig()</code> de la simulation, son défaut : le moteur n'en garde que la vitesse et le tic, rendus ensuite par <code>defaultConfig()</code>. <code>config()</code>, la configuration actuelle.",
        "La vitesse dit combien de secondes simulées passent par seconde réelle. Ce n'est pas le paramètre de l'étape 6 : la règle de la simulation ne change pas.",
        "Le {flux} : la façon dont l'interface obtient ses instantanés. Tiré, <code>OnDemand</code>, par défaut : à chaque période de livraison, le moteur demande une copie à son fil, qui la fait entre deux tics. Aucun code à écrire.",
        "Poussé, <code>Latest</code> : le fil du moteur copie l'état après chaque tic qui a fait un pas, au prix d'une copie par tic ; rarement utile.",
        "Synchrone, <code>Lockstep</code> : un pas par tic, puis le moteur attend que l'interface ait reçu l'instantané. Aucun pas n'est sauté ; la vitesse et la période de livraison y sont sans effet.",
        "La période de livraison, 16 ms par défaut : un peu moins que l'intervalle d'un écran à 60 Hz, 16,7 ms.",
        ["le mouvement saccade", "un tic plus court, <code>periodForRate(120.0)</code> dans <code>engineConfig()</code> : les pas se répartissent plus également entre deux livraisons ; <a class=\"link\" href=\"#cadences-situation-2\" data-lab=\"2\">laboratoire</a>"],
        ["la simulation va trop vite, ou trop lentement, pour l'œil", "la vitesse : <code>setSpeed(0.5)</code>, ou <code>EngineConfig(speed=0.5, …)</code> dans <code>engineConfig()</code> ; <a class=\"link\" href=\"#cadences-situation-3\" data-lab=\"3\">laboratoire</a>"],
        ["il faut voir chaque pas, aucun sauté", "le flux synchrone : <code>setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Lockstep)</code>, au prix de la vitesse"],
        ["il faut une autre cadence de livraison", "<code>setDeliveryPeriod(33)</code> : environ trente livraisons par seconde ; <code>engineConfig()</code> ne la propose pas"],
        ["le bandeau dit Lagging, en retard", "<code>step()</code> trop lent, ou [[Δt]] trop petit pour la vitesse : vectoriser avec numpy, ou agrandir [[Δt]]"],
      ],
    },
    {
      // T-348: the window becomes a panel of Simulab. No twin in the detailed method (detailed: false);
      // instead of its overview, what moves from the window to the panel (moves). Every name read in
      // simulab/widgets (q_simulation_panel.py, q_simulab_window.py, panel_check.py, panel_test_case.py).
      n: 11,
      detailed: false,
      movesLead: "Toutes les pièces sont en place. Elles passent de la fenêtre à un panneau de simulation, un onglet de Simulab :",
      moves: { head: ["Dans <code>QMyWindow</code>, étapes 4 à 10", "Dans <code>QMyPanel</code>, étape 11"], rows: [
        ["<code>QSimulationEngine(MySimulation(), self)</code>", "<code>super().__init__(MySimulation(), parent)</code> : la base crée le moteur et le garde"],
        ["<code>self.engine</code>, un attribut", "<code>self.engine()</code>, une méthode fournie"],
        ["<code>QSimulationControlPanel</code>, créé par la fenêtre", "aucun : Simulab a son propre panneau de commande, branché sur l'onglet courant"],
        ["<code>self.view</code> ; <code>panel.setView(view)</code>", "<code>self.__view</code>, rendue par <code>view()</code> ; Simulab la passe à son panneau de commande"],
        ["les réglages, le graphique et leurs slots", "les mêmes ; chaque réglage émet aussi <code>parameterChanged</code>"],
        ["<code>showParameters()</code>, un slot relié par la fenêtre à <code>parametersChanged</code>", "la même, redéfinie : la base la relie elle-même à <code>parametersChanged</code> ; le constructeur l'appelle toujours en dernier"],
        ["le minuteur du graphique, démarré par le constructeur", "démarré par <code>showEvent()</code>, arrêté par <code>hideEvent()</code> : un onglet caché ne fait tourner aucun minuteur"],
        ["<code>closeEvent()</code>, qui arrête le moteur", "aucun : Simulab arrête le moteur de chaque panneau à sa fermeture"],
        ["<code>main()</code> crée <code>QMyWindow</code>", "<code>main()</code> crée <code>QSimulabWindow</code>, puis lui ajoute le panneau"],
      ] },
      parts: [
        ["Fourni", "<code>QSimulationPanel[Sim]</code>, la base des panneaux de simulation ; <code>QSimulabWindow</code>, l'application à onglets ; <code>PanelTestCase</code>, le cas de test d'un panneau ; de <code>edustem.pyside6.simulab.widgets</code>. <code>QMeasureLabel</code>, l'étiquette d'une mesure, de taille fixe ; de <code>edustem.pyside6.widgets.q_measure_label</code>"],
        ["À écrire", "<code>QMyPanel</code>, dans <code>q_my_panel.py</code>, à partir de <code>QMyWindow</code> ; son test, dans <code>test_my_panel.py</code> ; <code>main.py</code>, modifié"],
        ["Branchement", "<code>window.addSimulationPanel(QMyPanel())</code> : Simulab branche son panneau de commande sur le moteur et la vue de l'onglet courant"],
      ],
      write: [
        "<b><code>QMyPanel</code>, une copie de <code>QMyWindow</code></b>, dérivée de <code>QSimulationPanel[MySimulation]</code> : entre crochets, la classe de la simulation. Le constructeur passe <code>MySimulation()</code> à la base, qui crée le moteur.",
        "<b>Le moteur, par <code>self.engine()</code></b> : une méthode fournie remplace l'attribut. La vue devient privée, <code>self.__view</code>, rendue par <code>view()</code>. Le panneau de commande et <code>closeEvent()</code> partent : Simulab les fournit.",
        "<b>Les méthodes abstraites</b>, chacune marquée <code>@override</code> : les quatre textes d'identité, <code>view()</code>, <code>updateSettings()</code> et trois exportations ; une exportation sans contenu rend <code>None</code>. Puis <code>showParameters()</code>, redéfinie : elle montre les paramètres dans les contrôles.",
        "<b>Chaque chose à sa cadence</b>. La vue suit chaque instantané. Une mesure, ici la première grandeur, va dans un <code>QMeasureLabel</code>, lu cinq fois par seconde par un minuteur. Les deux minuteurs démarrent dans <code>showEvent()</code>, s'arrêtent dans <code>hideEvent()</code>.",
        "<b><code>main.py</code> et le test</b> : <code>QSimulabWindow()</code> remplace <code>QMyWindow()</code> et reçoit le panneau par <code>addSimulationPanel()</code>. <code>MyPanelTests</code>, dérivée de <code>PanelTestCase</code>, vérifie le panneau.",
      ],
      result: "<code>python main.py</code> ouvre Simulab, la simulation dans un onglet, que Start lance ; <code>python -m unittest test_my_panel</code> se termine par <code>OK</code>.",
      code: [
        { file: "q_my_panel.py", code: `+from typing import Any, Final, override
+
+import numpy as np
+from PySide6.QtCore import QTimer, Slot
+from PySide6.QtGui import QHideEvent, QImage, QShowEvent
+from PySide6.QtWidgets import QWidget
+
+from edustem.pyside6.simulab.core import QSimulationEngine
+from edustem.pyside6.simulab.widgets import QSimulationPanel, QSimulationView, panelToolTip
+from edustem.pyside6.widgets.q_measure_label import QMeasureLabel
+
+from my_simulation import MyParameters, MySimulation
+from q_my_view import QMyView
+
+
+class QMyPanel(QSimulationPanel[MySimulation]):   # un onglet de Simulab
+    MeasurePeriod: Final[int] = 200              # en ms : cinq lectures par seconde
+
+    def __init__(self, parent: QWidget | None = None) -> None:
+        super().__init__(MySimulation(), parent)  # la base crée le moteur
+        self.__view = QMyView(self)               # privée : view() la rend
+        self.__valueLabel = QMeasureLabel("0.000")   # le gabarit : le plus long texte
+        self.__measureTimer = QTimer(self)        # les mesures suivent le minuteur
+        self.__measureTimer.timeout.connect(self.__showMeasures)
+        ...                                       # le reste de QMyWindow, sans panneau de commande
+        self.rateSpin.setToolTip(panelToolTip(    # après setRange() : l'aide lit les bornes
+            "Rate", "Rate of advance of each quantity, in 1/s.", self.rateSpin, default=MyParameters.rate))
+        self.engine().snapshotReady.connect(self.__view.showSnapshot)   # chaque instantané
+        self.showParameters(self.engine().parameters())   # en dernier : les contrôles partent des paramètres` },
        { file: "q_my_panel.py", code: `class QMyPanel(QSimulationPanel[MySimulation]):
    ...
+    @override
+    def view(self) -> QSimulationView[Any] | None:
+        return self.__view                        # Simulab compte ses dessins
+
+    @override
+    @Slot(QSimulationEngine.RunState)
+    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
+        ...                                       # activer ou griser chaque réglage
+
+    @override
+    def showEvent(self, event: QShowEvent) -> None:
+        super().showEvent(event)
+        self.__measureTimer.start(self.MeasurePeriod)
+        self.plotTimer.start(self.PlotPeriod)     # plus dans le constructeur
+
+    @override
+    def hideEvent(self, event: QHideEvent) -> None:
+        self.__measureTimer.stop()                # un onglet caché : aucun minuteur
+        self.plotTimer.stop()
+        super().hideEvent(event)
+
+    @Slot()
+    def __showMeasures(self) -> None:
+        ...                                       # engine().lastSnapshot(), puis setText()` },
        { file: "q_my_panel.py", code: `class QMyPanel(QSimulationPanel[MySimulation]):
    ...
+    @override
+    @Slot(object)
+    def showParameters(self, parameters: MyParameters) -> None:
+        ...                                       # chaque contrôle, ses signaux bloqués
+
+    @Slot(float)
+    def applyRate(self, value: float) -> None:
+        self.engine().changeParameters(rate=value)   # ValueError si refusée : voir les détails
+        self.parameterChanged.emit(...)           # le nom et la valeur, pour la barre d'état` },
        { file: "q_my_panel.py", code: `class QMyPanel(QSimulationPanel[MySimulation]):
    ...
+    @override
+    def shortTitle(self) -> str: ...              # l'onglet : quelques mots
+    @override
+    def longTitle(self) -> str: ...               # l'infobulle de l'onglet : une ligne
+    @override
+    def summary(self) -> str: ...                 # l'en-tête : une phrase
+    @override
+    def description(self) -> str: ...             # le bouton Détails : du Markdown
+
+    @override
+    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None: ...
+    @override
+    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None: ...
+    @override
+    def exportImages(self) -> dict[str, QImage] | None: ...` },
        { file: "main.py", code: `import sys

from PySide6.QtWidgets import QApplication

+from edustem.pyside6.simulab.widgets import QSimulabWindow
+
+from q_my_panel import QMyPanel


def main() -> int:
    app = QApplication(sys.argv)
+    window = QSimulabWindow()                    # Simulab, sans onglet
+    window.addSimulationPanel(QMyPanel())        # un onglet par appel, dans l'ordre
    window.show()
    return app.exec()` },
        { file: "test_my_panel.py", code: `+from edustem.pyside6.simulab.widgets import PanelTestCase
+
+from q_my_panel import QMyPanel
+
+
+class MyPanelTests(PanelTestCase):               # l'application Qt, l'arrêt du moteur
+    def testFollowsTheContract(self) -> None:
+        panel = self.track(QMyPanel())            # son moteur s'arrête après le test
+        self.assertFollowsContract(panel, changes={"rate": 2.0})` },
      ],
      details: [
        "Deux panneaux, deux rôles. Le panneau de commande, <code>QSimulationControlPanel</code>, celui des étapes 4 à 10 : Simulab en a un seul, branché sur l'onglet courant. Le panneau de simulation, <code>QMyPanel</code> : un onglet, qui porte la simulation, sa vue, ses réglages et ses graphiques.",
        "Chaque réglage annonce sa valeur : après <code>changeParameters()</code>, son slot émet <code>parameterChanged</code>, que la barre d'état de Simulab affiche. Une valeur refusée lève <code>ValueError</code> : le slot l'attrape, remontre les paramètres, <code>showParameters(engine().parameters())</code>, et annonce la raison par <code>messageRequested</code>, sans <code>parameterChanged</code>.",
        "Les paramètres changent aussi sans les contrôles : par un fichier, par Restore defaults. La base relie donc <code>parametersChanged</code> du moteur à <code>showParameters()</code>. Celle-ci, écrite par le panneau, bloque les signaux de chaque contrôle : une valeur montrée ne repart pas au moteur.",
        "Le fil de l'interface fait tout le travail du panneau. Ce que le panneau fait à chaque instantané s'y répète des dizaines de fois par seconde. Chaque élément suit donc sa cadence, celle de la docstring de <code>QSimulationPanel</code> :",
        { head: ["Élément", "Mis à jour", "Pourquoi"], rows: [
          ["la vue", "à chaque instantané, par <code>snapshotReady</code>", "elle montre le mouvement"],
          ["les mesures, des <code>QMeasureLabel</code>", "par un minuteur, 4 à 10 fois par seconde, qui lit <code>engine().lastSnapshot()</code>", "un texte changé coûte un redessin, et l'œil ne lit pas un nombre qui change plus vite"],
          ["le graphique", "par son propre minuteur, vers 15 Hz", "chaque nouvelle série redessine toute la courbe"],
        ] },
        "Un <code>QLabel</code> prend la taille de son texte : à chaque changement, il demande une mise en page, qui remonte jusqu'aux onglets ; un <code>QTabWidget</code> ordinaire redessine alors l'onglet entier. Un <code>QMeasureLabel</code> a une taille fixe dans les deux sens, réglée sur un gabarit : seule sa zone se redessine.",
        "Les onglets de Simulab ont en plus une barrière : une mise en page qui ne change aucune de leurs tailles s'arrête à eux. Elle limite le dégât d'une étiquette ordinaire, sans le supprimer : la règle vaut quand même.",
        "Un minuteur qui suivrait seulement la marche, <code>runStateChanged</code>, ne suffirait pas : une réinitialisation, un pas ou une modification livrent encore un instantané à l'arrêt, que la mesure doit montrer. À l'arrêt, le minuteur ne coûte presque rien : <code>setText()</code> d'un texte inchangé ne fait rien.",
        "<code>engine()</code> et <code>view()</code> sont des méthodes de la base. Un attribut du même nom les cacherait : Simulab appellerait l'objet rangé au lieu de la méthode. Les attributs du panneau prennent d'autres noms, privés : <code>self.__view</code>.",
        "Les trois sortes de méthodes de la base, que dit leur docstring. Abstraite : à écrire, sinon Python refuse de créer le panneau. Redéfinissable, comme <code>icon()</code> : un défaut existe. Fournie, comme <code>engine()</code> : à appeler seulement.",
        "La base garde une copie de la simulation de départ, par <code>copy.deepcopy</code>, pour <code>checkSimulation()</code> : la simulation doit se copier ainsi. Le panneau ne garde aucune référence à la simulation qu'il passe.",
        "<code>updateSettings()</code> active ou grise chaque réglage selon l'état de marche. La base l'appelle à chaque changement d'état, Simulab une première fois à l'ajout du panneau. Un réglage qui réinitialise, celui d'un champ marqué <code>reset</code>, est grisé en marche : un clic effacerait la course en cours.",
        { head: ["État de marche", "Réglage qui réinitialise", "Réglage en direct"], rows: [
          ["Stopped, en pause ou à la fin de la simulation", "actif", "actif"],
          ["Running", "grisé", "actif"],
          ["Error", "grisé", "grisé"],
        ] },
        "Les exportations : le panneau rend le contenu, Simulab écrit le fichier. Une table : des tableaux numpy numériques à une dimension, de même longueur, un par colonne du CSV. Les images se rendent à une taille fixée, sans l'affichage : <code>renderImage()</code> pour la vue.",
        "Fournies par la base : <code>exportParameters()</code> rend les paramètres du moteur en un dictionnaire qui s'écrit en JSON ; <code>importParameters()</code> les applique au moteur. Restore defaults, dans Simulab, rétablit la configuration et les paramètres par défaut, puis l'état initial.",
        "Quitter un onglet suspend son moteur ; le nouvel onglet ne démarre pas de lui-même. À la fermeture, Simulab arrête le moteur de chaque panneau : <code>closeEvent()</code> ne s'écrit plus.",
        "Chaque réglage porte une infobulle, écrite par <code>panelToolTip()</code> après <code>setRange()</code> : le titre en gras, une phrase, puis les bornes et le défaut, lus du widget. <code>checkPanel()</code> refuse une infobulle en texte brut, que Qt ne coupe qu'à la largeur de l'écran, ou sans les bornes de son réglage.",
        "<code>assertFollowsContract()</code> exerce le panneau comme Simulab, par <code>checkPanel()</code> : les textes, la simulation de départ, le grisage, les tables, les images, les paramètres montrés et changés, les infobulles. <code>changes</code> donne des champs de <code>MyParameters</code>, avec des valeurs différentes de celles de départ.",
        "<code>q_my_window.py</code> ne sert plus à <code>main.py</code> : le garder, pour lancer la simulation seule, ou le retirer.",
        ["<code>TypeError: Cannot instantiate abstract class QMyPanel …</code>", "une méthode abstraite manque, ou son nom est mal écrit : le message la nomme"],
        ["<code>TypeError: 'QMyView' object is not callable</code>", "un attribut <code>self.view</code> cache la méthode <code>view()</code>"],
        ["<code>setting … changes the parameters without emitting parameterChanged …</code>", "un slot de réglage qui n'émet pas <code>parameterChanged</code> après <code>changeParameters()</code>"],
        ["<code>setting … showed … at startup: end the constructor with self.showParameters(self.engine().parameters())</code>", "<code>showParameters()</code> n'est pas appelée en dernière ligne du constructeur"],
        ["<code>exportImages() image 'view' depends on the display …</code>", "une image prise par <code>grab()</code>, dont la taille suit l'affichage : la rendre à une taille fixée, par <code>renderImage()</code>"],
        ["en marche, la part Other de Load monte, et l'interface traîne", "une étiquette changée à chaque instantané : un <code>QMeasureLabel</code>, lu par le minuteur"],
        ["une mesure finit par trois points", "un texte plus long que le gabarit, élidé : allonger le gabarit"],
        ["une mesure reste figée après Reset, moteur arrêté", "le minuteur suit <code>runStateChanged</code> au lieu de <code>showEvent()</code> et <code>hideEvent()</code>"],
      ],
      more: [22],
    },
  ];

  // The links of each step to the routes and to the reference: [["c" | "b", step number], ["uml",
  // section id]]; a third element "same" says "the same piece". The same as the detailed method's.
  const Links = {
    1: [["c", 1], ["c", 2], ["c", 3], ["uml", "integrator"]],
    2: [["c", 12], ["c", 23, "same"], ["uml", "contract"]],
    3: [["c", 24, "same"], ["c", 25], ["c", 11]],
    4: [["c", 16], ["c", 17], ["c", 27, "same"], ["uml", "panel"]],
    5: [["c", 23, "same"], ["c", 25], ["c", 9], ["uml", "panel"]],
    6: [["c", 26, "same"], ["c", 28]],
    7: [["c", 21], ["c", 14]],
    8: [["c", 27, "same"], ["c", 17], ["uml", "engine"]],
    9: [["c", 3], ["c", 23, "same"]],
    10: [["c", 18], ["c", 19], ["c", 20], ["c", 21], ["c", 22], ["b", 16], ["uml", "engine"]],
    // Step 11 (T-348): the routes never write a panel of Simulab; the reference shows it.
    11: [["uml", "simulab"], ["uml", "integrator"]],
  };

  // ====== The technical summary (page 12): tables only ======

  const Summary = {
    lead: "Les éléments techniques de la méthode, en tableaux.",
    files: { head: ["Fichier", "Classe", "Rôle", "Fil", "Étape"], rows: [
      ["<code>my_simulation.py</code>", "<code>MyState</code>", "l'état figé, copié pour l'interface", "créé dans le fil du moteur, lu dans celui de l'interface", "2"],
      ["<code>my_simulation.py</code>", "<code>MySimulation</code>", "la simulation : le contrat, sans code Qt", "moteur", "2"],
      ["<code>test_my_simulation.py</code>", "<code>MySimulationTests</code>", "le test fondamental et les tests du modèle, sans Qt", "celui du test", "2, 9"],
      ["<code>main.py</code>", "<code>main()</code>", "crée l'application, puis la fenêtre", "interface", "3, 4"],
      ["<code>q_my_window.py</code>", "<code>QMyWindow</code>", "la fenêtre : elle possède le moteur et range le reste", "interface", "4"],
      ["<code>q_my_view.py</code>", "<code>QMyView</code>", "le dessin de l'état", "interface", "5"],
      ["<code>my_simulation.py</code>", "<code>MyParameters</code>", "les paramètres : une classe de données figée, un champ par paramètre", "créés dans le fil de l'interface, lus dans celui du moteur", "6"],
      ["<code>q_my_panel.py</code>", "<code>QMyPanel</code>", "le panneau de simulation : un onglet de Simulab, à la place de la fenêtre", "interface", "11"],
      ["<code>test_my_panel.py</code>", "<code>MyPanelTests</code>", "le test du panneau de simulation", "celui du test", "11"],
      ["fournies", "<code>Simulation[S]</code>, <code>Snapshot[S]</code>", "le contrat ; l'instantané", "moteur, puis interface", "2, 3"],
      ["fournie", "<code>QSimulationEngine</code>", "le moteur : il exécute la simulation dans son propre fil", "interface pour l'objet, moteur pour le calcul", "3"],
      ["fournie", "<code>QSimulationControlPanel</code>", "le panneau de commande", "interface", "4"],
      ["fournie", "<code>QSimulationView[S]</code>", "la base des vues", "interface", "5"],
      ["fournies", "<code>checkSimulation()</code>, <code>frozenCopy()</code>, <code>periodForRate()</code>", "le test fondamental ; la copie figée d'un tableau ; la période d'une fréquence", "celui qui les appelle", "2, 3"],
      ["fournie", "<code>EngineConfig</code>", "la configuration du moteur, figée : vitesse, tic, livraison", "interface", "10"],
      ["fournies", "<code>QSimulationPanel[Sim]</code>, <code>QSimulabWindow</code>, <code>PanelTestCase</code>", "la base des panneaux de simulation ; l'application à onglets ; le cas de test d'un panneau", "interface ; celui du test", "11"],
      ["fournie, d'edustem", "<code>QMeasureLabel</code>", "l'étiquette d'une mesure, de taille fixe, réglée sur un gabarit", "interface", "11"],
    ] },
    words: { head: ["Mot", "Ce que c'est", "Le membre qui le porte"], rows: [
      ["l'état", "les grandeurs de la simulation, que chaque pas modifie, dans le fil du moteur", "<code>MySimulation.step()</code>"],
      ["l'état initial", "la valeur de ces grandeurs au départ", "<code>MySimulation.reset()</code>"],
      ["l'état figé", "la copie de l'état qui ne change plus, un <code>MyState</code>", "<code>Simulation.frozenState()</code>"],
      ["l'instantané", "l'état figé emballé avec l'horloge du moteur, un <code>Snapshot</code>", "<code>Snapshot.state</code>, <code>Snapshot.time</code>"],
      ["la livraison", "le passage d'un instantané au fil de l'interface", "<code>QSimulationEngine.snapshotReady</code>"],
      ["l'état de marche", "celui du moteur : Stopped, Running ou Error", "<code>QSimulationEngine.runState()</code>, <code>runStateChanged</code>"],
      ["les paramètres", "les grandeurs constantes de la règle, figées dans une classe de données ; le moteur seul les change", "<code>Simulation.parameters()</code>, <code>QSimulationEngine.changeParameters()</code>"],
      ["la configuration du moteur", "ce qui règle sa marche : vitesse, tic, livraison", "<code>Simulation.engineConfig()</code>, <code>QSimulationEngine.config()</code>"],    ] },
    rules: [
      "Aucun code Qt dans la simulation.",
      "Une fois la simulation remise au moteur, l'interface ne l'appelle plus jamais directement : elle passe par le moteur, <code>changeParameters()</code> pour un paramètre, <code>modify()</code> pour une action ponctuelle.",
    ],
    imports: `from edustem.pyside6.simulab.core import EngineConfig, QSimulationEngine, Simulation, Snapshot, checkSimulation, frozenCopy, periodForRate
from edustem.pyside6.simulab.widgets import PanelTestCase, QSimulabWindow, QSimulationControlPanel, QSimulationPanel, QSimulationView
from edustem.pyside6.widgets.q_measure_label import QMeasureLabel`,
    checklist: Checklist,
    // The switch from the skeleton to the subject (relectures 51 and 52): at the end, where every
    // place it names has been seen.
    switching: [
      "Le squelette a servi de modèle : chaque résultat attendu en dépendait. Le sujet le remplace après la dernière étape faite, la 5 au moins, la 11 au plus, sous le même test fondamental.",
      "Le modèle du sujet s'écrit dans une copie, <code>my_subject.py</code>, aux mêmes noms de classes. Son test, <code>test_my_subject.py</code>, est une copie du test fondamental seul, dont l'import devient <code>from my_subject import MySimulation</code> ; les tests du modèle du squelette n'y vont pas, ceux du sujet viennent de sa fiche. Quand ce test passe, la copie remplace le contenu de <code>my_simulation.py</code>.",
      { head: ["Où", "Ce qui change"], rows: [
        ["<code>MyState</code>, <code>reset()</code>, <code>step()</code> ; étape 2", "les grandeurs, l'état initial et la règle de la fiche ; <code>size</code>, <code>seed</code> et <code>rate</code> partent ; le générateur ne reste que si l'état initial est tiré au hasard, recréé dans <code>reset()</code> avec sa graine"],
        ["<code>paintState()</code> ; étape 5", "le dessin de l'état du sujet"],
        ["<code>MyParameters</code> ; étape 6", "les paramètres du sujet, leur domaine et leur marque <code>reset</code> ; leurs contrôles"],
        ["<code>plotSnapshot()</code> ; étape 7", "la grandeur tracée : un champ de <code>MyState</code>, ou une grandeur calculée à partir de l'état"],
        ["les tests du modèle ; étape 9", "ceux de la dernière question de la fiche ; le test fondamental reste"],
        ["la mesure de <code>QMyPanel</code> ; étape 11", "les mesures du sujet, chacune dans un <code>QMeasureLabel</code> au gabarit de son plus long texte"],
        ["les exportations et <code>showParameters()</code> de <code>QMyPanel</code> ; étape 11", "les tables, les images et les contrôles du sujet ; <code>changes</code>, dans le test du panneau"],
      ] },
    ],
    next: "La méthode s'arrête ici. Le guide interactif du moteur reprend ces pièces une à une, dans une fenêtre qui les montre en marche. Il se lance depuis le dossier qui contient <code>edustem</code> : <code>python -m edustem.pyside6.learning_app.simulab</code>.",
    detailed: "Les étapes 1 à 10 de la même méthode, avec tout le code : ",
  };

  // The order of the classes in the table of all the methods (plan, §7.2); a row without a class is a
  // function of the library.
  const ClassOrder = ["Simulation", "Snapshot", "", "QSimulationEngine", "QSimulationControlPanel", "QSimulationView", "QSimulationPanel", "QSimulabWindow", "PanelTestCase"];

  // ====== Addresses ======

  const KeyRe = /^(?:a([1-9]|1[01])|([0-9]|1[0-2]))$/;
  // The address of the light method: the key of its page, or null for any other (the detailed method
  // answers #approche-detaillee, approach.js). An implementation page answers its address and the
  // former one, #approche-appoint-n (T-231), which show() rewrites.
  function parseHash(hash) {
    const h = hash || "";
    if (h === "#approche") return "0";
    if (h === "#approche-resume") return String(Last);
    let match = /^#approche-etape-(\d+)$/.exec(h);
    if (match) {
      const n = Number(match[1]);
      return n >= 1 && n <= StepsOf.length ? String(n) : null;
    }
    match = /^#approche-(?:mise-en-oeuvre|appoint)-(\d+)$/.exec(h);
    if (match) {
      const n = Number(match[1]);
      return n >= 1 && n <= Implementations.length ? `a${n}` : null;
    }
    return null;
  }

  function hashOf(key) {
    if (key === "0") return "#approche";
    if (key === String(Last)) return "#approche-resume";
    if (key.startsWith("a")) return `#approche-mise-en-oeuvre-${key.slice(1)}`;
    return `#approche-etape-${key}`;
  }

  // A key read from a data-page attribute (the diagram, the tables, the buttons): "3", "a3", and also
  // "resume" or "presentation"; null when it names no page.
  function keyOf(value) {
    const text = String(value === undefined || value === null ? "" : value).trim();
    if (text === "resume" || text === "résumé") return String(Last);
    if (text === "presentation" || text === "présentation") return "0";
    return KeyRe.test(text) ? String(text).replace(/^0+(?=\d)/, "") : null;
  }

  const isImplementation = (key) => key.startsWith("a");
  const stepOf = (key) => (isImplementation(key) ? Number(key.slice(1)) : Number(key));
  const pageTitle = (key) => (isImplementation(key) ? `Étape ${key.slice(1)} · mise en oeuvre` : Pages[Number(key)].title);
  // A page named in a button: a step by its number and its title, an implementation page by its title.
  const pageLabel = (key) => {
    if (isImplementation(key)) return pageTitle(key);
    const page = Pages[Number(key)];
    return page.n ? `${page.n}. ${page.title}` : page.title;
  };

  // The neighbour of a page in Chain, for the buttons and the arrow keys; null at an end. An
  // implementation page: its step before it, the step after its step next.
  function neighbour(key, delta) {
    if (typeof key === "string" && isImplementation(key)) {
      const step = key.slice(1);
      if (!StepsOf.some((p) => String(p.n) === step)) return null;
      return delta < 0 ? step : neighbour(step, delta);
    }
    const i = Chain.indexOf(key);
    const j = i + delta;
    return i >= 0 && j >= 0 && j < Chain.length ? Chain[j] : null;
  }

  // ====== The rendering, pure ======

  const esc = (text) => String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function tableHtml(table, markup, options = {}) {
    const { head, rows } = table;
    const cls = options.cls ? ` ${options.cls}` : "";
    const cell = (text, i) => `<td data-label="${esc(head[i])}">${markup(text)}</td>`;
    return `<div class="map-scroll"><table class="m-table${cls}"><thead><tr>${head.map((h) => `<th>${markup(h)}</th>`).join("")}</tr></thead>`
      + `<tbody>${rows.map((row) => `<tr>${row.map(cell).join("")}</tr>`).join("")}</tbody></table></div>`;
  }

  // A comment at the end of a line too long for its column would hide beyond the scroll: it moves to
  // its own line, above the code it explains, with the same indentation and the same mark of the new.
  // maxChars: the characters the column shows (0: every comment moves, on one line). A comment still
  // too long for the column is cut into lines at its spaces, each one a comment.
  const TrailingComment = /^(\+?)(\s*)([^\s#+].*?)\s{2,}(#\s.*)$/;
  const shownLength = (line) => line.replace(/^\+/, "").length;
  function wrapComment(comment, room) {
    if (!room || comment.length <= room) return [comment];
    const lines = [];
    let current = "#";
    for (const word of comment.replace(/^#\s*/, "").split(" ")) {
      if (current.length > 1 && current.length + 1 + word.length > room) {
        lines.push(current);
        current = "#";
      }
      current += ` ${word}`;
    }
    return [...lines, current];
  }
  function commentsAbove(code, maxChars = 0) {
    return code.split("\n").flatMap((line) => {
      const match = TrailingComment.exec(line);
      if (!match || shownLength(line) <= maxChars) return [line];
      const [, plus, indent, statement, comment] = match;
      const room = maxChars ? Math.max(maxChars - indent.length, 24) : 0;
      return [...wrapComment(comment, room).map((part) => `${plus}${indent}${part}`), `${plus}${indent}${statement}`];
    }).join("\n");
  }

  // A line of a block of structure: its code, then its comment in the muted ink. In a line added at
  // this step, a decorator is in bold as well (T-231: the yellow says the line, the bold the decorator).
  function structureLine(text, added) {
    const at = text.search(/(?:^|\s)#(?:\s|$)/);
    const start = at < 0 ? text.length : text[at] === "#" ? at : at + 1;
    const code = text.slice(0, start);
    const comment = text.slice(start);
    const indent = code.length - code.trimStart().length;
    const body = code.slice(indent);
    const shown = added && body.startsWith("@") ? `<b class="m-deco">${esc(body.trimEnd())}</b>${esc(body.slice(body.trimEnd().length))}` : esc(body);
    const html = `${esc(code.slice(0, indent))}${shown}${comment ? `<span class="m-comment">${esc(comment)}</span>` : ""}`;
    return html || " ";
  }

  // A block of structure (T-231): its file, then its lines, numbered from 1 by the style sheet; a line
  // added at this step ("+") in the yellow of the new (.ln.new, explainer.css). The room of a narrow
  // column, less the numbers, moves a trailing comment above its line.
  function structureHtml(part, helpers) {
    const room = helpers.codeChars ? Math.max(helpers.codeChars - 4, 24) : 0;
    const code = room ? commentsAbove(part.code, room) : part.code;
    const lines = code.split("\n").map((line) => {
      const added = line.startsWith("+");
      return `<span class="ln${added ? " new" : ""}">${structureLine(added ? line.slice(1) : line, added)}</span>`;
    }).join("");
    return `<p class="code-file"><code>${esc(part.file)}</code></p><pre class="code m-struct">${lines}</pre>`;
  }

  const block = (key, title, html) => `<section class="m-block m-${key}"><h2 class="m-label">${title}</h2>${html}</section>`;

  // A discreet slot, for a figure that is not there yet: its frame and its caption.
  const slotHtml = (kind, caption, markup) => `<figure class="m-slot" data-slot="${kind}"><figcaption>${caption ? markup(caption) : ""}</figcaption></figure>`;

  // The image block of a step: the excerpts in UML, or a table.
  function imageHtml(page, helpers) {
    const { markup } = helpers;
    const uml = helpers.Uml;
    return (page.image || []).map((item) => {
      if (item.uml) {
        const has = Boolean(uml && uml.Excerpts && uml.Excerpts[item.uml] && typeof uml.excerptSvg === "function");
        if (!has) return slotHtml(`uml-${item.uml}`, item.caption, markup);
        let svg = "";
        try {
          const out = uml.excerptSvg(item.uml);
          svg = typeof out === "string" ? out : (out && out.svg) || "";
        } catch (error) {
          svg = "";
        }
        if (!svg) return slotHtml(`uml-${item.uml}`, item.caption, markup);
        // The key of the notation, folded: the first excerpt of the thread carries it.
        const key = item.key ? `<details class="m-uml-key"><summary>Lire ce schéma</summary><p>${markup(item.key)}</p></details>` : "";
        return `<figure class="m-figure"><div class="uml-excerpt">${svg}</div><figcaption>${markup(item.caption)}</figcaption>${key}</figure>`;
      }
      if (item.table) return tableHtml(item.table, markup, { cls: "m-image-table" });
      return "";
    }).join("");
  }

  // The rows of the methods a page introduces (method_api.js): null without MethodApi.
  function rowsOf(key, helpers) {
    const api = helpers.Api;
    if (!api || typeof api.rowsFor !== "function") return null;
    try {
      return api.rowsFor(key) || [];
    } catch (error) {
      return null;
    }
  }

  // The name of a member with its class: Class.member; a constructor (the member starts with the
  // name of its class) and a function (no class) by their name alone. MethodApi.label when it is
  // there.
  const memberName = (row, helpers = {}) => (helpers.Api && typeof helpers.Api.label === "function" ? helpers.Api.label(row)
    : !row.cls || String(row.member).startsWith(`${row.cls}(`) ? row.member : `${row.cls}.${row.member}`);

  function apiTableHtml(rows, helpers, options = {}) {
    const { markup } = helpers;
    const head = ["Classe.membre", "Ce qu'il fait", "Unités", ...(options.page ? ["Page"] : [])];
    const where = (key) => (isImplementation(key) ? `mise en oeuvre ${key.slice(1)}` : `étape ${key}`);
    const seenAt = (key) => (isImplementation(key) ? `la mise en oeuvre de l'étape ${key.slice(1)}` : `la page de l'étape ${key}`);
    const pageCell = (row) => {
      const key = keyOf(row.page);
      if (key === null) return "";
      return `<button type="button" class="link" data-page="${key}">${where(key)}</button>`;
    };
    // A row the page introduces is new (fresh, the yellow of the new); a row it uses again is in the
    // muted ink, with the page that introduced it.
    const seen = (row) => {
      const key = keyOf(row.page);
      return row.fresh === false && key !== null ? ` <span class="m-again">Vu à ${seenAt(key)}.</span>` : "";
    };
    const cls = (row) => (row.fresh ? " class=\"is-fresh\"" : row.fresh === false ? " class=\"is-again\"" : "");
    const body = rows.map((row) => `<tr${cls(row)}><td data-label="${head[0]}"><code>${esc(memberName(row, helpers))}</code></td><td data-label="${head[1]}">${markup(row.text || "")}${seen(row)}</td><td data-label="${head[2]}">${esc(row.unit || "")}</td>${options.page ? `<td data-label="${head[3]}">${pageCell(row)}</td>` : ""}</tr>`).join("");
    return `<div class="map-scroll"><table class="m-table m-api-table"><thead><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
  }

  // The last block of a page: the methods it introduces, then those it uses again; nothing when it
  // has none (never an empty table).
  function methodsHtml(key, helpers) {
    const rows = rowsOf(key, helpers);
    if (rows !== null && !rows.length) return "";
    const html = rows === null ? `<p class="m-slot-note" data-slot="api">Le tableau des méthodes de la page paraît ici.</p>` : apiTableHtml(rows, helpers);
    return block("api", "Les méthodes de cette page", html);
  }

  // The references of an implementation page (T-231), grouped by theme: the same step in the detailed
  // method, the steps of the routes (the handler of explainer.js opens them), the sections of the
  // reference in UML, the complements.
  const RouteNames = { c: "Par couches", b: "Par problèmes" };
  const RefsLead = "Facultatif. La méthode détaillée est la même méthode, avec tout le code et chaque explication. Les parcours expliquent le moteur de l'intérieur, chacun sur son propre exemple et avec ses propres numéros d'étape. Les encadrés « En savoir plus » viennent des parcours et en reprennent les mots.";
  const UmlTargets = {
    integrator: "les classes qu'une application écrit et manipule, avec la voie de Simulab, hors de la méthode",
    contract: "le contrat, et l'instantané de l'étape 3",
    engine: "le moteur",
    panel: "le panneau et la vue",
    simulab: "Simulab : la fenêtre, le panneau de simulation et son test",
  };
  function linkHtml([kind, target, same], helpers) {
    if (kind === "uml") {
      return `<button type="button" class="link" data-uml="${target}">${UmlTargets[target] || target} →</button>`;
    }
    const routes = helpers.Routes || {};
    const steps = (routes[kind] && routes[kind].Steps) || [];
    const title = (steps[target - 1] && steps[target - 1].title) || "";
    return `<button type="button" class="link" data-route="${kind}" data-step="${target - 1}">${RouteNames[kind]}, étape ${target}, « ${title} »${same ? ", la même pièce" : ""} →</button>`;
  }

  function moreButtons(ids, helpers) {
    const complements = helpers.Complements || [];
    return ids.map((id) => complements.find((c) => c.id === id)).filter(Boolean)
      .map((c) => `<button type="button" class="more-btn" data-more="${c.id}" aria-expanded="false"><span class="more-sign" aria-hidden="true">+</span>En savoir plus<span class="more-title"> · ${c.title}</span></button>`).join("");
  }

  function refsHtml(impl, helpers) {
    const n = impl.n;
    const approach = helpers.Approach;
    const step = approach && approach.Steps && approach.Steps[n - 1];
    const links = Links[n] || [];
    const routes = links.filter(([kind]) => kind !== "uml").map((link) => linkHtml(link, helpers)).join("");
    const uml = links.filter(([kind]) => kind === "uml").map((link) => linkHtml(link, helpers)).join("");
    const more = moreButtons(impl.more || [], helpers);
    // A step without a twin in the detailed method (detailed: false, step 11) links to none.
    const detailed = impl.detailed === false ? "" : `<a class="m-detailed-link" href="#approche-detaillee-etape-${n}">Étape ${n}${step ? `, « ${step.title} »` : ""} →</a>`;
    const groups = [
      ["La méthode détaillée", detailed],
      ["Les parcours", routes],
      ["La référence UML", uml],
      ["En savoir plus", more],
    ].filter(([, html]) => html);
    return `<p>${helpers.markup(RefsLead)}</p><dl class="m-ref-list">${groups.map(([title, html]) => `<div><dt>${title}</dt><dd>${html}</dd></div>`).join("")}</dl>`;
  }

  // The head of a page: where it is in the method, then its title.
  function headHtml(key) {
    if (isImplementation(key)) {
      const n = Number(key.slice(1));
      return `<header class="m-head"><button type="button" class="link back" data-page="${n}">← Retour à l'étape ${n}</button>`
        + `<h1 class="m-title">${pageTitle(key)}</h1><p class="m-subtitle">${Pages[n].title}</p></header>`;
    }
    const page = Pages[Number(key)];
    if (page.n) {
      const part = Groups.find((g) => g.level === page.level).name;
      return `<header class="m-head"><p class="m-where">Étape ${page.n} sur ${StepsOf.length} · ${part}</p>`
        + `<h1 class="m-title"><span class="step-num">${page.n}</span> ${page.title}</h1></header>`;
    }
    return `<header class="m-head"><h1 class="m-title">${page.title}</h1></header>`;
  }

  // The foot of a page: previous and next, by neighbour (T-307: from step to step). The presentation
  // has its button « Commencer »: no second way to the same page.
  function footHtml(key) {
    const nav = (prev, next) => `<nav class="next-step m-foot" aria-label="Pages voisines">${prev}${next}</nav>`;
    const off = (cls, text) => `<span class="link ${cls} is-off" aria-disabled="true">${text}</span>`;
    const previous = neighbour(key, -1);
    const following = neighbour(key, 1);
    const next = key === "0" ? "" : following ? `<button type="button" class="link next" data-page="${following}">Suivant : ${pageLabel(following)} →</button>` : off("next", "Fin de la méthode →");
    return nav(
      previous ? `<button type="button" class="link prev" data-page="${previous}">← Précédent : ${pageLabel(previous)}</button>` : off("prev", "← Début de la méthode"),
      next);
  }

  // The diagram of the steps (method_figures.js) at the size asked, with the pages of this module and
  // the pages seen; an empty string without it.
  function stepsDiagram(key, helpers, options) {
    const figures = helpers.Figures;
    if (!figures || typeof figures.flowchartSvg !== "function") return "";
    try {
      const out = figures.flowchartSvg(key, { ...options, visited: helpers.visited || [], pages: Pages });
      return typeof out === "string" ? out : (out && out.svg) || "";
    } catch (error) {
      return "";
    }
  }

  // The map at the top of every page, as in the routes (explainer.js, mapHtml; T-231): the two groups
  // of steps, one segment per step, named by its number and its short title; the summary, a part
  // apart, outside the groups. On a step or its implementation page, the segment of the step and its
  // part are current; on the implementation page, the segment carries a « + » (plus). A segment of a
  // step seen is filled. On the presentation, no part is current.
  // Returns { columns, html, where } (where: the line that names the current part on a phone), or
  // null without explainer.js.
  function mapOf(key, helpers) {
    if (!helpers || typeof helpers.mapHtml !== "function") return null;
    const seen = new Set(helpers.visited || []);
    const parts = StepsOf.map((p) => {
      const step = String(p.n);
      const current = key === step || key === `a${p.n}`;
      const plus = key === `a${p.n}`;
      return {
        name: `${p.n} · ${p.short}`,
        title: `Étape ${p.n} : ${p.title}`,
        current,
        segments: [{ title: `${p.n}. ${p.title}`, label: `Étape ${p.n} : ${p.title}${plus ? " ; page courante : sa mise en oeuvre" : ""}`,
          attrs: `data-page="${step}"`, current, plus, seen: !current && seen.has(step) }],
      };
    });
    const summary = Pages[Last];
    const last = String(Last);
    parts.push({ name: summary.short, title: summary.title, current: key === last,
      segments: [{ title: summary.title, label: summary.title, attrs: `data-page="${last}"`, current: key === last, seen: key !== last && seen.has(last) }] });
    // The last group, « Dans Simulab », one step only, spans the summary too, as the row of the
    // diagram of the steps does (T-348): its name would not hold above one segment.
    const groups = Groups.map((g, k) => {
      const indexes = StepsOf.map((p, i) => (p.level === g.level ? i : -1)).filter((i) => i >= 0);
      return { name: g.name, from: indexes[0], to: k === Groups.length - 1 ? StepsOf.length : indexes[indexes.length - 1] };
    });
    const { columns, html } = helpers.mapHtml(parts, groups);
    let where = "Présentation";
    if (key === last) where = summary.title;
    else if (key !== "0") {
      const page = Pages[stepOf(key)];
      const group = Groups.find((g) => g.level === page.level);
      where = `${group.name} · étape ${page.n}/${StepsOf.length} · ${page.short}${isImplementation(key) ? " · mise en oeuvre" : ""}`;
    }
    return { columns, html, where };
  }

  function presentationHtml(helpers) {
    const { markup } = helpers;
    const svg = stepsDiagram("0", helpers, { narrow: Boolean(helpers.narrow) });
    const chart = svg ? `<figure class="m-flow">${svg}</figure>` : slotHtml("steps", "Le schéma des étapes : un clic sur une étape ouvre sa page.", markup);
    return `<div class="m-lead">${Lead.map((p) => `<p>${markup(p)}</p>`).join("")}<p class="m-before">${markup(Before)}</p></div>`
      + chart
      + `<p class="m-start"><button type="button" class="m-start-btn" data-page="1">Commencer : 1. ${Pages[1].title} →</button></p>`
      + methodsHtml("0", helpers);
  }

  // The card of the implementation page: what it gives, then the three subjects of its details.
  function moreCardHtml(page, helpers) {
    const topics = ["le code à écrire et sa structure", ...page.more];
    return `<button type="button" class="m-more-btn" data-page="a${page.n}"><span class="m-more-head">Mise en oeuvre →</span>`
      + `<span class="m-more-topics">${topics.map((t) => helpers.markup(t)).join(" · ")}</span></button>`;
  }

  function stepPageHtml(page, helpers) {
    const { markup } = helpers;
    const titled = page.image.find((i) => i.title);
    const imageTitle = titled ? titled.title : page.image.some((i) => i.uml) ? "En UML" : "En image";
    return block("intent", "Intention", `<p>${markup(page.intent)}</p>`)
      + block("steps", "Démarche", `<ul class="m-step-list">${page.steps.map((item) => `<li>${markup(item)}</li>`).join("")}</ul>`)
      + block("image", imageTitle, imageHtml(page, helpers))
      + block("design", "Pourquoi cette conception", `<p>${markup(page.design)}</p>`)
      + block("more", "La suite : la mise en oeuvre", moreCardHtml(page, helpers))
      + (page.n === 1 ? "" : methodsHtml(page.key, helpers));
  }

  // Sentences and tables of a body: a string is a paragraph, an object { head, rows } a table.
  function bodyHtml(list, helpers) {
    return (list || []).map((part) => (typeof part === "string" ? `<p>${helpers.markup(part)}</p>` : part.rows ? tableHtml(part, helpers.markup) : "")).join("");
  }

  function summaryHtml(helpers) {
    const { markup } = helpers;
    const api = helpers.Api;
    const rows = (api && Array.isArray(api.Rows)) ? api.Rows : null;
    let all;
    if (!rows) all = `<p class="m-slot-note" data-slot="api">Le tableau de toutes les méthodes paraît ici.</p>`;
    else if (typeof api.groupedRows === "function") {
      // By class, in the order of the thread (MethodApi.groupedRows); a part of a class titled.
      all = api.groupedRows().map((group) => `<h3 class="m-group-title">${markup(group.title)}</h3>`
        + group.parts.map((part) => (part.title ? `<p class="m-part-title">${markup(part.title)}</p>` : "")
          + apiTableHtml(part.rows, helpers, { page: true })).join("")).join("");
    } else {
      // Grouped by class, in the order of the thread; then any other class, in its order of appearance.
      const order = [...ClassOrder];
      for (const row of rows) if (!order.includes(row.cls || "")) order.push(row.cls || "");
      const sorted = order.flatMap((cls) => rows.filter((row) => (row.cls || "") === cls));
      all = apiTableHtml(sorted, helpers, { page: true });
    }
    return `<p class="m-lead-one">${markup(Summary.lead)}</p>`
      + block("files", "Les fichiers et les pièces", tableHtml(Summary.files, markup))
      + block("words", "Les mots du moteur", tableHtml(Summary.words, markup))
      + block("rules", "Les deux règles", `<ol class="m-rule-list">${Summary.rules.map((r) => `<li>${markup(r)}</li>`).join("")}</ol>`)
      + block("api", "Toutes les méthodes", `<p class="code-file"><code>les imports</code></p><pre class="code">${helpers.codeHtml(Summary.imports)}</pre>${all}`)
      + block("checklist", "La liste de contrôle", tableHtml(Summary.checklist, markup))
      + block("switch", "Remplacer le squelette", bodyHtml(Summary.switching, helpers))
      + block("next", "Et ensuite", `<p>${markup(Summary.next)}</p>`)
      + `<p class="m-detailed">${Summary.detailed}<a class="m-detailed-link" href="#approche-detaillee">version détaillée →</a></p>`;
  }

  // The figure of "Où en est l'application": the overview of the detailed method at step n
  // (ApproachFigures.overviewSvg). "" without it.
  const svgOf = (out) => (typeof out === "string" ? out : out && out.svg) || "";
  function overviewHtml(n, helpers) {
    const figures = helpers.Overview;
    if (!figures || typeof figures.overviewSvg !== "function") return "";
    try {
      return `<div class="approach-overview">${svgOf(figures.overviewSvg(n - 1, { narrow: Boolean(helpers.overviewNarrow) }))}</div>`;
    } catch (error) {
      return "";
    }
  }

  // The sketch of the window, at step 4 (MethodFigures.windowSketchSvg): a slot without it.
  function sketchHtml(impl, helpers) {
    if (!impl.sketch) return "";
    const figures = helpers.Figures;
    let svg = "";
    if (figures && typeof figures.windowSketchSvg === "function") {
      try {
        svg = svgOf(figures.windowSketchSvg({ narrow: Boolean(helpers.narrow) }));
      } catch (error) {
        svg = "";
      }
    }
    if (!svg) return slotHtml("sketch", impl.sketch, helpers.markup);
    return `<figure class="m-sketch">${svg}<figcaption>${helpers.markup(impl.sketch)}</figcaption></figure>`;
  }

  // An item of « Détails et considérations »: a sentence, a symptom and its cause, or a table.
  function detailHtml(item, helpers) {
    const { markup } = helpers;
    if (typeof item === "string") return `<li>${markup(item)}</li>`;
    if (Array.isArray(item)) return `<li class="m-symptom"><span class="m-tag">Symptôme :</span> ${markup(item[0])} → ${markup(item[1])}</li>`;
    if (item.rows) return `<li class="m-detail-table">${tableHtml(item, markup)}</li>`;
    return "";
  }

  // « Un peu plus » for the questions of the record (T-308), on the implementation page of step 1: the
  // lead, then one section per question, anchored (questionId) for the links of the table of step 1:
  // its number and its question, what is expected, the traps.
  function questionsHtml(questions, helpers) {
    const { markup } = helpers;
    const part = (tag, html) => `<p class="m-question-part"><span class="m-tag">${tag}</span> ${html}</p>`;
    const items = questions.map((q, i) => `<section class="m-question" id="${questionId(i + 1)}">`
      + `<h3 class="m-question-title"><span class="m-question-num">${i + 1}</span> ${esc(q.question)}</h3>`
      + part("Ce qu'on attend", markup(q.expect))
      + part("Pièges", "") + `<ul class="m-question-traps">${q.traps.map((t) => `<li>${markup(t)}</li>`).join("")}</ul>`
      + `</section>`).join("");
    return `<p class="m-questions-lead">${markup(QuestionsLead)}</p><div class="m-question-list">${items}</div>`;
  }

  // An implementation page (T-231): the opening, the pieces, what to write and the result, the
  // structure of the code, the details, at step 1 the eight questions (T-308), the references, the
  // table of its methods.
  function implementationHtml(impl, helpers) {
    const { markup } = helpers;
    const n = impl.n;
    const todo = [...impl.write.map((item) => `<li>${markup(item)}</li>`), `<li class="m-expected"><b>Résultat attendu</b> : ${markup(impl.result)}</li>`];
    // The overview of the detailed method, or, at a step it does not have (11), what moves (moves).
    let app;
    if (impl.moves) app = `<p>${markup(impl.movesLead)}</p>${tableHtml(impl.moves, markup, { cls: "m-moves-table" })}`;
    else {
      const overview = overviewHtml(n, helpers);
      app = `<figure class="figure m-overview${overview ? "" : " is-empty"}" data-step-index="${n - 1}">${overview}</figure>`
        + (impl.overviewKey ? `<p class="m-overview-key">${markup(impl.overviewKey)}</p>` : "");
    }
    return block("app", "Où en est l'application", app)
      + block("parts", "Fourni, écrit, branché", tableHtml({ head: ["", "À cette étape"], rows: impl.parts }, markup, { cls: "m-parts-table" }))
      + block("todo", "À écrire", `<ol class="m-todo-list">${todo.join("")}</ol>${sketchHtml(impl, helpers)}`)
      + block("code", "La structure du code", impl.code.map((part) => structureHtml(part, helpers)).join(""))
      + block("details", "Détails et considérations", `<ul class="m-detail-list">${impl.details.map((item) => detailHtml(item, helpers)).join("")}</ul>`)
      + (impl.questions ? block("questions", "Les huit questions, un peu plus", questionsHtml(impl.questions, helpers)) : "")
      + block("refs", "Références", refsHtml(impl, helpers))
      + methodsHtml(`a${n}`, helpers);
  }

  // A whole page, without the band: its head, its blocks, its foot. Pure, testable under node.
  // `helpers` gives markup and codeHtml (explainer.js), and optionally Uml (uml.js), Figures
  // (method_figures.js), Api (method_api.js), Overview (approach_figures.js), Approach (approach.js),
  // Complements, Routes, narrow, overviewNarrow and codeChars.
  function pageHtml(key, helpers) {
    let inner;
    if (isImplementation(key)) inner = implementationHtml(Implementations[Number(key.slice(1)) - 1], helpers);
    else if (key === "0") inner = presentationHtml(helpers);
    else if (key === String(Last)) inner = summaryHtml(helpers);
    else inner = stepPageHtml(Pages[Number(key)], helpers);
    const kind = isImplementation(key) ? "implementation" : Pages[Number(key)].level;
    return `<div class="m-page m-${kind}" data-key="${key}">${headHtml(key)}${inner}${footHtml(key)}</div>`;
  }

  // ====== The section, in the browser ======

  let Intro = null;
  let section = null;
  let current = "0";
  const visited = new Set();   // the pages seen in this visit, for the diagram and the map
  // Under this room, the diagram and the overview are drawn in a column, never scaled down.
  const Narrow = 800;
  // The characters a block of code shows: the page (968 px at most, as .page) less the padding of a line, in
  // characters of the code (0.8rem of a monospaced font, 0.6 em each).
  const PageWidth = 968;
  const CodePadding = 24;
  const CodeChar = 7.7;
  const FramePadding = 28;

  function helpersNow() {
    const width = section ? section.clientWidth : 0;
    const room = width - FramePadding;
    const figures = browser.MethodFigures;
    const overview = browser.ApproachFigures;
    const narrowFor = (f) => width > 0 && (f && typeof f.isNarrow === "function" ? f.isNarrow(room) : room < Narrow);
    return {
      ...Intro,
      Uml: browser.UmlDiagrams,
      Figures: figures,
      Api: browser.MethodApi,
      Overview: overview,
      Approach: browser.Approach,
      Complements: browser.Complements,
      Routes: { c: browser.RouteC, b: browser.RouteB },
      narrow: Boolean(narrowFor(figures)),
      codeChars: width > 0 ? Math.floor((Math.min(width, PageWidth) - CodePadding) / CodeChar) : 0,
      visited: [...visited],
      overviewNarrow: Boolean(narrowFor(overview)),
    };
  }

  // The head of the section, as the head of a route: the map, then the button of the new and the
  // arrows; on a phone, the line that names the current part.
  function frameHtml() {
    return `<header class="m-top"><div class="head-row"><nav class="map m-map" aria-label="Les pages de la méthode"></nav>`
      + `<div class="stepper" role="group" aria-label="Navigation entre les pages">`
      + `<button type="button" class="step-btn novelty-btn" id="method-novelty" aria-pressed="true" title="Masquer le jaune de la nouveauté, dans toute la page"></button>`
      + `<button type="button" class="step-btn" id="method-prev">←</button><button type="button" class="step-btn" id="method-next">→</button></div></div>`
      + `<p class="map-part m-map-part"></p></header>`
      + `<article class="m-sheet" aria-live="polite"></article>`;
  }

  function show(key) {
    if (!section) return;
    const next = keyOf(key);
    current = next === null ? "0" : next;
    visited.add(current);
    const helpers = helpersNow();
    const sheet = section.querySelector(".m-sheet");
    sheet.innerHTML = pageHtml(current, helpers);
    const map = section.querySelector(".m-map");
    const top = mapOf(current, helpers);
    map.style.gridTemplateColumns = top ? top.columns : "";
    map.innerHTML = top ? top.html : "";
    if (Intro.coverNeighbours) Intro.coverNeighbours(map);
    section.querySelector(".m-map-part").textContent = top ? top.where : "";
    Intro.markNovelty();
    for (const [id, delta, word] of [["method-prev", -1, "Page précédente"], ["method-next", 1, "Page suivante"]]) {
      const button = document.getElementById(id);
      const target = neighbour(current, delta);
      button.disabled = target === null;
      button.title = target === null ? word : `${word} : ${pageTitle(target)} (touche ${delta < 0 ? "←" : "→"})`;
      button.setAttribute("aria-label", button.title);
    }
    Intro.scrollHints(section);
    const kicker = document.getElementById("route-name");
    if (kicker) kicker.textContent = "méthode";
    const swap = document.getElementById("switch");
    if (swap) swap.hidden = true;
    try {
      history.replaceState(null, "", hashOf(current));
    } catch (error) {
      // The hash is a convenience.
    }
  }

  function open(key) {
    Intro.showHome();
    document.getElementById("home").hidden = true;
    section.hidden = false;
    show(key);
    Intro.toTop();
  }

  function openHash(hash) {
    open(parseHash(hash) || "0");
  }

  function go(key) {
    if (key === null) return;
    show(key);
    Intro.toTop();
  }

  // A section of the page shown (data-anchor, T-308): brought to the top, briefly framed.
  function reveal(id) {
    const target = section && section.querySelector(`[id="${id}"]`);
    if (!target) return;
    target.scrollIntoView({ block: "start" });
    target.classList.add("is-target");
    setTimeout(() => target.classList.remove("is-target"), 1600);
  }

  function openUml(id) {
    const card = document.getElementById("uml-link");
    if (!card) return;
    card.click();
    const target = document.getElementById(`uml-${id}`);
    if (!target) return;
    target.scrollIntoView({ block: "start" });
    target.classList.add("is-target");
    setTimeout(() => target.classList.remove("is-target"), 1600);
  }

  // The element of a page that opens another: data-page (the diagram, the tables, the buttons), or
  // a piece of the overview (data-step, the step that adds it, from 1).
  function targetOf(element) {
    const page = element.closest("[data-page]:not([data-route])");
    if (page && section.contains(page)) return keyOf(page.dataset.page);
    const piece = element.closest(".m-overview [data-step]:not([data-route])");
    if (piece) return keyOf(piece.dataset.step);
    return null;
  }

  function mount(helpers) {
    Intro = helpers;
    section = document.getElementById("method");
    if (!section) return;
    section.innerHTML = frameHtml();
    const card = document.getElementById("method-link");
    if (card) {
      card.addEventListener("click", (event) => {
        event.preventDefault();
        open("0");
      });
    }
    section.addEventListener("click", (event) => {
      if (event.target.closest("#method-novelty")) return Intro.toggleNovelty && Intro.toggleNovelty();
      if (event.target.closest("#method-prev")) return go(neighbour(current, -1));
      if (event.target.closest("#method-next")) return go(neighbour(current, 1));
      // The detailed method: its start, from the summary, or the step of an implementation page.
      const detailed = event.target.closest(".m-detailed-link");
      if (detailed) {
        event.preventDefault();
        return browser.Approach && browser.Approach.openHash(detailed.getAttribute("href"));
      }
      const uml = event.target.closest("[data-uml]");
      if (uml) return openUml(uml.dataset.uml);
      const key = targetOf(event.target);
      if (key !== null) {
        event.preventDefault();
        go(key);
        const anchor = event.target.closest("[data-anchor]");
        return anchor ? reveal(anchor.dataset.anchor) : undefined;
      }
      return undefined;
    });
    // The map: hovering a segment or a name brings its part forward, as in the routes.
    const map = section.querySelector(".m-map");
    if (Intro.highlightPart) {
      map.addEventListener("pointerover", (event) => {
        const element = event.target.closest("[data-part]");
        if (element) Intro.highlightPart(element.dataset.part, map);
      });
      map.addEventListener("pointerleave", () => Intro.highlightPart(null, map));
    }
    section.addEventListener("keydown", (event) => {
      if (event.key !== "Enter" && event.key !== " ") return;
      if (event.target.closest("button, a")) return;
      const key = targetOf(event.target);
      if (key !== null) {
        event.preventDefault();
        go(key);
      }
    });
    document.addEventListener("keydown", (event) => {
      if (section.hidden || event.target.closest("input, select, textarea, [role=menu]")) return;
      if (event.key === "ArrowRight") go(neighbour(current, 1));
      if (event.key === "ArrowLeft") go(neighbour(current, -1));
    });
    let width = section.clientWidth;
    window.addEventListener("resize", () => {
      if (section.hidden || section.clientWidth === width) return;
      width = section.clientWidth;
      show(current);
    });
  }

  return { Title, Lead, Before, Pages, Implementations, Links, Summary, Checklist, Essential, Groups, Order, Chain, Questions, QuestionsLead, parseHash, hashOf, keyOf, neighbour, pageTitle, pageHtml, mapOf, apiTableHtml, commentsAbove, structureHtml, mount, openHash, show };
}));
