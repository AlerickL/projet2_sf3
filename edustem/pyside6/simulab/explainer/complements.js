/*
 * The complements of the steps, "En savoir plus" (doc 18, task 10, n° 7): a short window that
 * deepens or clarifies a subject, opened by a button at the end of the block it completes. Written
 * by a context-free agent over the whole page (doc 35), its doubts settled by softer wordings.
 * One source for both routes: each complement lists its places, [route, title of the step,
 * block]. The texts use the markup of the routes ([[...]], {term}); `sources` is never shown.
 * In `sources`, the Python code of the simulation is cited by name, never by line (T-319): the
 * module, then the declaration, as `q_simulation_engine._QSimulationWorker.runTick`. A rubric of a
 * docstring ("rubrique « ... »") belongs to the module of the name cited before it.
 * tests/complements_sources.test.js checks that each name is still declared.
 * Generated from doc 35 (make_complements.py, in the scratchpad of the session); edit here.
 * A class of Qt named in a complement links, at its first mention, to its page in the documentation
 * of Qt for Python, in a new tab (doc 18, task 12, n° 20).
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Complements = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const qtDoc = (path, text) => `<a href="https://doc.qt.io/qtforpython-6/PySide6/${path}.html" target="_blank" rel="noopener">${text}</a>`;

  return [
    {
      "id": 1,
      "title": "Pourquoi deux grandeurs suffisent",
      "body": "<p>La hauteur seule ne suffit pas. Deux balles à la même hauteur, l'une qui monte, l'autre qui descend, n'ont pas le même avenir. La hauteur et la vitesse, ensemble, suffisent. La loi de la chute donne l'accélération ; l'accélération fait évoluer la vitesse ; la vitesse fait évoluer la hauteur. Rien d'autre n'intervient.</p><p>La règle générale : l'état contient une grandeur par condition initiale que la loi d'évolution exige. Une loi qui porte sur l'accélération, comme la gravité, en demande deux par axe, la position et la vitesse. Un pendule : son angle et sa vitesse angulaire. Une population dont la croissance ne dépend que de l'effectif : l'effectif seul.</p><p>L'état ne contient pas les constantes : la gravité, la masse, le coefficient de rebond. Elles ne changent pas d'un pas à l'autre. Ce sont des paramètres de la {fonction de transition} [[f]], pas des grandeurs qui évoluent. Dans le moteur, un paramètre se change par une modification de la simulation ; l'état, lui, n'avance que par les pas.</p>",
      "sources": "la définition de l'état d'un système dynamique (ordre d'une équation différentielle et nombre de conditions initiales) ; `q_simulation_engine.QSimulationEngine.modify`.",
      "places": [
        [
          "c",
          "L'état",
          "example"
        ],
        [
          "b",
          "L'état et le pas",
          "example"
        ]
      ]
    },
    {
      "id": 2,
      "title": "La boucle, dans le code",
      "body": "<p>La boucle d'événements n'apparaît pas dans le code d'une application. Elle tient dans un seul appel, <code>app.exec()</code>, à la fin de <code>main()</code>. L'objet <code>app</code> est l'application, une instance de " + qtDoc("QtWidgets/QApplication", "<code>QApplication</code>") + ". Cet appel ne rend la main qu'à la fermeture de l'application. Tout ce qui s'exécute ensuite, un slot, un dessin, un tic, est appelé par cette boucle, puis lui rend la main.</p><p>« Rendre la main » veut dire : la fonction appelée se termine, et la boucle reprend. Elle retire alors l'événement suivant de la file. Un slot qui ne se termine pas, comme une boucle <code>while True</code>, empêche la boucle de reprendre : la file ne se vide plus.</p><p>D'où viennent les événements ? De trois sources. Le système d'exploitation envoie les clics, les touches, les redimensionnements. Les {minuteries|minuterie} produisent leurs échéances. Qt lui-même dépose des événements dans la file, par " + qtDoc("QtCore/QCoreApplication", "<code>QCoreApplication.postEvent()</code>") + " : une demande de dessin, ou un {signal} émis dans un autre fil vers un objet de ce fil.</p><p>La file n'est pas une structure que le programme manipule. Qt la possède, et seule la boucle en retire les événements.</p>",
      "sources": "Qt, « The Event System » ; `QCoreApplication::exec()` ; `QCoreApplication::postEvent()`.",
      "places": [
        [
          "c",
          "La boucle d'événements et sa file",
          "def"
        ],
        [
          "b",
          "La fenêtre gèle",
          "def"
        ]
      ]
    },
    {
      "id": 3,
      "title": "La précision d'une minuterie",
      "body": "<p>Une minuterie ne réveille pas pile à l'échéance. Le système d'exploitation décide quand le fil reprend, et Qt regroupe parfois des échéances voisines pour économiser des réveils. Qt offre trois niveaux de précision, " + qtDoc("QtCore/Qt", "<code>Qt.TimerType</code>") + ".</p><ul><li><code>CoarseTimer</code>, le défaut d'un " + qtDoc("QtCore/QTimer", "<code>QTimer</code>") + " : Qt vise un écart de 5 % de la période au plus, sans le garantir. Pour 20 ms, environ 1 ms.</li><li><code>PreciseTimer</code> : Qt vise la milliseconde et ne regroupe pas les échéances.</li><li><code>VeryCoarseTimer</code> : à la seconde près, pour des tâches de fond.</li></ul><p>Ces précisions sont celles d'Unix ; sous Windows, une minuterie grossière suit les minuteries ordinaires du système, plus lâches.</p><p>Le moteur règle ses deux minuteries, le tic et la livraison, en <code>PreciseTimer</code>. Un tic en retard d'une milliseconde n'est pas grave en soi, quand le tic a une période : le calcul des pas dus mesure le temps réel écoulé, et compense. Mais un tic régulier donne des pas réguliers, et un mouvement plus régulier à l'écran.</p><p>Même précise, une minuterie ne garantit rien si le fil est occupé. Un réveil tombé pendant un pas attend la fin du pas. La précision porte sur l'échéance, pas sur le traitement.</p>",
      "sources": "Qt, `Qt::TimerType` (« Coarse timers try to keep accuracy within 5% of the desired interval » ; « Precise timers try to keep millisecond accuracy ») ; `QTimer::timerType`, défaut `Qt::CoarseTimer` ; moteur, les deux minuteries en `Qt::PreciseTimer`, la livraison dans `q_simulation_engine.QSimulationEngine.__init__` et le tic dans `q_simulation_engine._QSimulationWorker.__init__` ; les pas dus mesurés sur le temps réel écoulé, `q_simulation_engine._QSimulationWorker.runTick`.",
      "places": [
        [
          "c",
          "Le tic",
          "def"
        ],
        [
          "b",
          "La minuterie : le tic",
          "code"
        ]
      ]
    },
    {
      "id": 4,
      "title": "L'horloge du moteur",
      "body": "<p>Le calcul des pas dus mesure [[Δτ]], le temps réel écoulé depuis le tic précédent. Quelle horloge lire ? Pas <code>time.time()</code>. Elle donne l'heure civile, que le système peut ajuster, en avant comme en arrière, lors d'une synchronisation réseau par exemple. Un [[Δτ]] négatif gèlerait la simulation jusqu'à ce que la montre rattrape son recul.</p><p>Python offre une horloge monotone de haute résolution, qui ne recule jamais, en deux formes : <code>time.perf_counter()</code>, en secondes à virgule flottante, et <code>time.perf_counter_ns()</code>, en nanosecondes entières. <code>time.monotonic()</code> existe aussi, souvent moins fine. Ce sont les plus fines que le système offre. Leur origine n'a aucun sens ; seules les différences comptent. Qt offre l'équivalent, " + qtDoc("QtCore/QElapsedTimer", "<code>QElapsedTimer</code>") + " : une horloge monotone, lue en millisecondes par <code>elapsed()</code> ou en nanosecondes par <code>nsecsElapsed()</code>.</p><p>Le moteur lit <code>time.perf_counter_ns()</code>. Son travailleur reçoit l'horloge en paramètre, <code>clock</code> : une simple fonction qui rend des nanosecondes entières, <code>time.perf_counter_ns</code> par défaut. Ce paramètre rend l'horloge remplaçable : les tests du moteur passent une horloge factice, qu'ils avancent à la main, et un essai ne dépend plus de la vitesse de la machine. Le code ne dit pas pourquoi l'horloge par défaut est celle de Python plutôt que <code>QElapsedTimer</code>.</p><p>Le moteur garde aussi le reste [[r]] en nanosecondes entières. Avec des nombres à virgule flottante, chaque soustraction <code>owed -= dt</code> introduit une erreur d'arrondi minuscule. Sur des milliers de tics, ces erreurs s'additionnent, et le {temps simulé} dérive du {temps réel}. En entiers, la soustraction est exacte : le reste ne dérive pas. Deux arrondis seulement, une fois par tic, à la nanoseconde près : le pas de temps, <code>round(dt * 1e9)</code>, et le temps écoulé multiplié par la vitesse, exact à la vitesse ×1. Le nombre de pas dus est une division entière.</p>",
      "sources": "Python, module `time` (`time.time`, `time.perf_counter`, `time.perf_counter_ns`) ; Qt, `QElapsedTimer` (`elapsed`, `nsecsElapsed`) ; moteur, `q_simulation_engine._QSimulationWorker.__init__` (le paramètre `clock`, `time.perf_counter_ns` par défaut) et la docstring de `q_simulation_engine._QSimulationWorker` (les tests, une horloge factice) ; le reste en nanosecondes entières, `round(dt * 1e9)` et la division entière, `q_simulation_engine._QSimulationWorker.runTick` ; `support.FakeClock`.",
      "places": [
        [
          "c",
          "La vitesse et les pas dus",
          "notation"
        ],
        [
          "b",
          "Le temps réel et les pas dus",
          "code"
        ]
      ]
    },
    {
      "id": 5,
      "title": "Abandonner plutôt que rattraper",
      "body": "<p>Pourquoi ne pas rattraper les pas manquants au tic suivant ? Parce que le tic suivant serait encore plus chargé. Si un tic ne tient pas ses pas dans sa période, il finit en retard. Le temps réel écoulé jusqu'au tic suivant est alors plus long : encore plus de pas dus. Chaque tic doit davantage que le précédent, et la fenêtre ne répond plus du tout. Les programmeurs de jeux appellent cela la spirale de la mort.</p><p>La limite coupe cette spirale. Un tic arrête ses pas dès que sa période est écoulée : il la dépasse au plus d'un pas, plus la copie qui suit. Le prix : la simulation ralentit, et le temps simulé prend du retard sur la montre. Le moteur fait ce choix, et il le signale. Chaque instantané porte un drapeau, <code>lagging</code>, vrai quand le dernier tic n'a pas fait tous ses pas dus. Le panneau de commande l'affiche dans son bandeau. Le moteur tient aussi le compte du temps simulé abandonné depuis la dernière réinitialisation, <code>droppedTime()</code> : à ×1, c'est le retard pris sur la montre. L'infobulle de la charge du panneau le donne.</p><p>La règle « au moins un pas » a sa raison aussi. Sans elle, un pas plus long que la période bloquerait la simulation sur place. Avec elle, la simulation avance, lentement, et le dépassement vaut au plus un pas.</p>",
      "sources": "Glenn Fiedler, « Fix Your Timestep! », gafferongames.com, 2004 (l'accumulateur et le plafond du temps de trame) ; moteur, `q_simulation_engine._QSimulationWorker.runTick` (le budget d'un tic, sa période ; le reste abandonné en retard) et `q_simulation_engine._QSimulationWorker.__advance` (au moins un pas, puis l'échéance) ; `simulation_contract.Snapshot.lagging` ; `q_simulation_engine.QSimulationEngine.droppedTime` ; panneau, « Lagging », `q_simulation_control_panel.QSimulationControlPanel.ColorRole.Lagging` et la rubrique « Les zones et les blocs ».",
      "places": [
        [
          "c",
          "Quand le calcul ne suit pas",
          "def"
        ],
        [
          "b",
          "Le retard",
          "def"
        ]
      ]
    },
    {
      "id": 6,
      "title": "<code>update()</code> ou <code>repaint()</code>",
      "body": "<p><code>update()</code>, une méthode de " + qtDoc("QtWidgets/QWidget", "<code>QWidget</code>") + ", ne dessine pas. Il dépose une demande de dessin dans la file, et rend la main aussitôt. Le dessin, <code>paintEvent()</code>, vient quand la boucle d'événements retire cette demande. Qt fusionne les demandes : plusieurs appels à <code>update()</code> avant le retour à la boucle donnent un seul dessin.</p><p>Qt offre aussi <code>repaint()</code>, qui appelle <code>paintEvent()</code> tout de suite, sans passer par la file. C'est rarement un bon choix. Dix <code>repaint()</code> font dix dessins, dont neuf pour rien. Et un <code>repaint()</code> dans une boucle de calcul ne rend pas la fenêtre réactive : les clics attendent toujours dans la file, seul le dessin est forcé.</p><p>Les cas où <code>repaint()</code> se justifie sont rares. Ils ont un point commun : le dessin doit avoir lieu avant que la fonction en cours rende la main. Un écran de démarrage, " + qtDoc("QtWidgets/QSplashScreen", "<code>QSplashScreen</code>") + ", affiche ainsi sa progression pendant un chargement qui occupe le fil de l'interface : sa méthode <code>showMessage()</code> redessine le message tout de suite. Un test qui mesure la durée d'un dessin en est un autre : le dessin doit commencer et finir dans l'appel mesuré. Même alors, un seul <code>repaint()</code> par changement, jamais dans une boucle serrée.</p><p>Une règle simple en découle. Le code qui change ce qu'il faut montrer appelle <code>update()</code>, et ne dessine jamais lui-même. Le dessin ne se fait que dans <code>paintEvent()</code>, à partir de l'état gardé. La vue d'une simulation suit cette règle : <code>showSnapshot()</code>, de sa classe de base, garde l'instantané et appelle <code>update()</code> ; <code>paintEvent()</code>, de la même base, dessine l'instantané gardé en appelant <code>paintState()</code>.</p>",
      "sources": "Qt, `QWidget::update()` (« does not cause an immediate repaint; instead it schedules a paint event […] Calling update() several times normally results in just one paintEvent() call ») ; `QWidget::repaint()` (« We suggest only using repaint() if you need an immediate repaint ») ; `QSplashScreen::showMessage()` (« the message is repainted immediately »).",
      "places": [
        [
          "c",
          "Le fil de l'interface",
          "text"
        ],
        [
          "b",
          "La minuterie : le tic",
          "notes"
        ]
      ]
    },
    {
      "id": 7,
      "title": "Pourquoi ne pas interrompre le pas ?",
      "body": "<p>Qt offre un moyen de traiter les événements au milieu d'un long travail : " + qtDoc("QtCore/QCoreApplication", "<code>QCoreApplication.processEvents()</code>") + ". Appelé entre deux pas, il vide la file, traite les clics, dessine, puis rend la main au calcul. La fenêtre semble répondre. Pourquoi le moteur ne fait-il pas cela ?</p><p>Trois raisons.</p><ul><li>Un pas ne s'interrompt pas. <code>processEvents()</code> ne peut s'appeler qu'entre deux pas. Un seul pas long gèle toujours la fenêtre.</li><li>Le calcul et l'interface s'imbriquent. Pendant <code>processEvents()</code>, un clic peut réinitialiser la simulation, ou la modifier, au milieu du calcul qui l'a appelé. Chaque méthode doit alors supporter d'être appelée pendant qu'une autre s'exécute à moitié.</li><li>Le dessin ralentit le calcul, et le calcul ralentit le dessin : ils se partagent le même fil.</li></ul><p>Un second fil règle ces trois points. Le calcul n'a plus besoin de s'interrompre, le fil de l'interface traite ses événements à sa propre cadence, et les deux fils ne s'appellent jamais l'un l'autre. C'est la réponse du moteur : le fil du moteur.</p>",
      "sources": "Qt, `QCoreApplication::processEvents()` (« You can call this function occasionally when your program is busy performing a long operation ») ; Qt, « Threading Basics », section « When to use alternatives to threads ».",
      "places": [
        [
          "c",
          "Un calcul long dans le fil de l'interface",
          "def"
        ],
        [
          "b",
          "Un pas long gèle encore la fenêtre",
          "problem"
        ]
      ]
    },
    {
      "id": 8,
      "title": "Fils, processus, cœurs : le vocabulaire",
      "body": "<p>Un {processus} (<i lang=\"en\">process</i>) est un programme en cours d'exécution, avec sa mémoire propre. Une application Qt est un processus. Un {fil d'exécution} (<i lang=\"en\">thread</i>) est une suite d'instructions à l'intérieur d'un processus. Tous les fils d'un processus partagent sa mémoire. C'est ce qui rend la case possible, et ce qui rend le verrou nécessaire. Un programme à plusieurs fils est multifil (<i lang=\"en\">multithreaded</i>).</p><p>Un cœur (<i lang=\"en\">core</i>) est une unité de calcul du processeur. Un ordinateur courant en a plusieurs. Le système d'exploitation répartit les fils de tous les processus sur les cœurs, et les fait alterner : un cœur passe d'un fil à l'autre quand un fil attend, ou au bout de sa tranche de temps, de quelques millisecondes à quelques dizaines.</p><p>Deux mots se distinguent. La concurrence (<i lang=\"en\">concurrency</i>) : plusieurs fils progressent pendant la même période, en alternance ou non. Le parallélisme (<i lang=\"en\">parallelism</i>) : plusieurs fils s'exécutent au même instant, sur des cœurs différents.</p><p>Ici, les deux fils sont de vrais fils du système, créés par " + qtDoc("QtCore/QThread", "<code>QThread</code>") + ". Le système peut les placer sur deux cœurs. Mais dans {CPython}, l'interpréteur ordinaire, un verrou fait qu'un seul fil exécute du code Python à la fois : de la concurrence, rarement du parallélisme. C'est le GIL, présenté quelques étapes plus loin. Le but du second fil n'est pas la vitesse. C'est de rendre la main à l'interface.</p>",
      "sources": "Python, module `threading` (fils du système d'exploitation) ; Qt, `QThread` (« A QThread object manages one thread of control within the program ») ; Python, glossaire, « global interpreter lock ».",
      "places": [
        [
          "c",
          "Un deuxième fil : le fil du moteur",
          "def"
        ],
        [
          "b",
          "Un pas long gèle encore la fenêtre",
          "def"
        ]
      ]
    },
    {
      "id": 9,
      "title": "Un objet déplacé dans un fil",
      "body": "<p>" + qtDoc("QtCore/QThread", "<code>QThread</code>") + " ne fait pas le calcul lui-même. Il fournit un fil, avec sa boucle d'événements, et c'est tout. Le travail revient à un objet ordinaire, dérivé de " + qtDoc("QtCore/QObject", "<code>QObject</code>") + ", déplacé dans ce fil par <code>moveToThread()</code>. La documentation de Qt nomme cette façon de faire l'approche par objet travailleur (<i lang=\"en\">worker object</i>).</p><p>Chaque <code>QObject</code> appartient à un fil : c'est son affinité. Ses slots, quand un signal en file les appelle, s'exécutent dans ce fil. Ses minuteries aussi : une minuterie ne se démarre que depuis le fil de son objet. <code>moveToThread()</code> déplace l'objet et tous ses enfants. La minuterie, enfant du travailleur, change de fil avec lui. Elle se démarre ensuite dans un slot du travailleur, jamais depuis l'interface.</p><p>L'autre façon, dériver <code>QThread</code> et redéfinir <code>run()</code>, convient à un calcul unique, sans boucle d'événements. Pour un travailleur qui attend des commandes et des tics, l'objet déplacé convient mieux : il garde une boucle d'événements et des signaux.</p><p>Dans le moteur, l'objet <code>QSimulationEngine</code> reste dans le fil de l'interface. Un travailleur privé vit dans le fil du moteur, et lui seul touche la simulation.</p>",
      "sources": "Qt, `QThread` (l'exemple « worker object » de la documentation de classe) ; `QObject::moveToThread()` (« The object and its children ») ; `QTimer` (« timers cannot be started from another thread ») ; moteur, `q_simulation_engine.QSimulationEngine.__init__` (le travailleur déplacé par `moveToThread`) ; `q_simulation_engine._QSimulationWorker` et sa docstring (seul objet qui touche la simulation) ; `q_simulation_engine._QSimulationWorker.__init__` (la minuterie du tic, enfant du travailleur) et `q_simulation_engine._QSimulationWorker.startRunning` (démarrée dans un slot du travailleur).",
      "places": [
        [
          "b",
          "Un pas long gèle encore la fenêtre",
          "code"
        ],
        [
          "c",
          "La construction du moteur",
          "text"
        ],
        [
          "b",
          "La construction du moteur",
          "text"
        ]
      ]
    },
    {
      "id": 10,
      "title": "Figé : pourquoi, et comment",
      "body": "<p>Deux fils peuvent lire la même donnée sans danger, tant qu'aucun des deux ne l'écrit. Le danger vient d'une écriture pendant une lecture : l'interface dessinerait une hauteur déjà mise à jour avec une vitesse pas encore mise à jour. Une donnée que personne n'écrit plus se lit donc sans {verrou}, depuis n'importe quel fil. C'est tout l'intérêt de l'instantané.</p><p>Figer, c'est garantir qu'aucune écriture ne viendra. En Python, deux outils.</p><ul><li><code>@dataclass(frozen=True)</code> : toute affectation à un champ lève <code>FrozenInstanceError</code>. L'objet est créé d'un coup, avec toutes ses valeurs, puis il ne bouge plus.</li><li><code>frozenCopy()</code>, fournie avec le contrat du moteur, pour les tableaux {numpy} : une copie du tableau, en lecture seule. Un tableau partagé sans copie serait modifié par le pas suivant, classe de données figée ou non. Figer l'objet ne fige pas ce qu'il référence.</li></ul><p>La copie coûte du temps dans le fil du moteur, proportionnel à la taille de l'état. Le flux tiré, présenté plus loin, ne copie que quand l'interface le demande.</p>",
      "sources": "Python, module `dataclasses`, paramètre `frozen` ; `simulation_contract.frozenCopy` ; `simulation_check.checkSimulation`, qui vérifie que l'état figé est une classe de données figée (`simulation_check._frozenProblems`) et que ses tableaux numpy, à toute profondeur, sont en lecture seule et copiés (`simulation_check._arrays`, et sa docstring).",
      "places": [
        [
          "c",
          "L'instantané",
          "def"
        ],
        [
          "b",
          "L'instantané",
          "def"
        ]
      ]
    },
    {
      "id": 11,
      "title": "Ce que le verrou protège",
      "body": "<p>Un {verrou} (<code>threading.Lock</code>) garantit qu'un seul fil à la fois exécute le code placé sous lui, le bloc <code>with self.__lock:</code>. Un second fil qui arrive attend la sortie du premier. Ce bloc s'appelle une section critique.</p><p>Pourquoi un verrou pour si peu ? La case tient en trois champs : l'instantané, un drapeau qui dit si un avis attend déjà, et la marque d'une réinitialisation. Un dépôt et une prise écrivent les trois. Sans verrou, une prise pourrait lire l'instantané, puis être interrompue avant d'abaisser le drapeau. Pendant ce temps, un dépôt écrirait un nouvel instantané et lirait le drapeau encore levé : pas d'avis. Le nouvel instantané attendrait sans que personne ne le sache. Le verrou rend ces écritures indivisibles. Il garde aussi la marque avec son instantané : une prise rend toujours les deux ensemble.</p><p>Le verrou tient très peu de temps : quelques affectations, jamais une copie ni un dessin. C'est la règle : sous un verrou, le moins de travail possible. L'instantané, lui, se lit hors du verrou, parce qu'il est figé.</p><p>Le GIL de Python, présenté plus loin, est aussi un verrou. Il ne donne pas cette garantie : il peut changer de fil entre deux affectations.</p>",
      "sources": "Python, module `threading`, `Lock` et l'instruction `with` ; `snapshot_mailbox.SnapshotMailbox.put` et `snapshot_mailbox.SnapshotMailbox.takeWithReset`, les trois champs sous `snapshot_mailbox.SnapshotMailbox.__lock` ; Python, `sys.setswitchinterval` (la bascule se fait entre deux instructions de l'interpréteur).",
      "places": [
        [
          "c",
          "La case",
          "def"
        ],
        [
          "b",
          "La case",
          "def"
        ]
      ]
    },
    {
      "id": 12,
      "title": "Comment Qt choisit la connexion",
      "body": "<p><code>connect()</code> accepte un type de connexion. Par défaut, " + qtDoc("QtCore/Qt", "<code>Qt.AutoConnection</code>") + " : Qt décide à chaque émission, selon le fil du récepteur.</p><ul><li>Le récepteur vit dans le fil qui émet : connexion directe. Le slot s'exécute tout de suite, comme un appel de fonction, et <code>emit()</code> ne rend la main qu'après lui.</li><li>Le récepteur vit dans un autre fil : {connexion en file}. Qt crée un événement qui porte le slot à appeler et une copie de chaque argument, et le dépose dans la file du fil du récepteur. Le slot s'exécute quand la boucle de ce fil retire l'événement.</li></ul><p>Pour un objet Python, la copie est celle de la référence : les deux fils partagent le même objet. C'est pourquoi l'avis ne porte aucune donnée, et une modification capture des valeurs, jamais un widget.</p><p>Qt compare le fil de l'objet récepteur au fil qui émet, quel que soit le fil de l'objet émetteur. Un slot d'un objet de l'interface, connecté à un signal émis dans le fil du moteur, s'exécute dans le fil de l'interface. C'est exactement ce que fait l'avis.</p><p>Un événement et un {signal} ne sont donc pas la même chose. L'événement est l'unité que la boucle retire de la file. Le signal est un mécanisme d'appel ; entre deux fils, il passe par un événement.</p><p>Le moteur demande <code>Qt.QueuedConnection</code> explicitement pour ses commandes et ses avis, pour ne rien laisser au hasard. Les signaux qu'il réémet vers l'interface, comme <code>snapshotReady</code>, partent en appel direct : les étapes du branchement le détaillent.</p>",
      "sources": "Qt, `Qt::ConnectionType` (« If the receiver lives in the thread that emits the signal, Qt::DirectConnection is used. Otherwise, Qt::QueuedConnection is used. The connection type is determined when the signal is emitted. ») ; Qt, « Signals and Slots Across Threads » (la copie des arguments) ; moteur, `q_simulation_engine.QSimulationEngine.__init__` (chaque commande et chaque avis connecté en `Qt::QueuedConnection`) ; l'avis sans argument, `q_simulation_engine._QSimulationWorker.deliveryReady` ; une modification qui capture des valeurs, `q_simulation_engine.QSimulationEngine.modify` ; `q_simulation_engine.QSimulationEngine.snapshotReady`, émis dans le fil de l'interface par `q_simulation_engine.QSimulationEngine.__forwardSnapshot`.",
      "places": [
        [
          "c",
          "La livraison et le dessin",
          "text"
        ],
        [
          "b",
          "La livraison",
          "text"
        ]
      ]
    },
    {
      "id": 13,
      "title": "Deux fils, un seul interpréteur",
      "body": "<p>Les deux fils sont de vrais fils du système, qui peuvent occuper deux cœurs. Le GIL ne les empêche pas d'exister. Il les empêche d'exécuter du code Python au même instant. Un fil qui veut exécuter du code Python doit tenir le verrou. L'autre attend, prêt, même si un cœur est libre.</p><p>Un fil qui attend un événement dans sa boucle Qt ne fait rien en Python. Il est bloqué dans un appel de Qt, en C++, et PySide6 relâche le verrou pendant les appels bloquants de Qt. Le fil du moteur calcule alors sans concurrent. De même, {numpy} relâche le verrou pendant un calcul sur un grand tableau, et le reprend avant de rendre la main à Python.</p><p>Le partage se fait par tranches. Un fil qui attend le verrou le réclame après l'intervalle de bascule, 5 ms par défaut (<code>sys.getswitchinterval()</code>). Le fil qui le tient le rend au prochain point de bascule de l'{interpréteur}, entre deux instructions, puis le redemande à son tour. Dans la figure, c'est le contour pointillé : un fil prêt, qui attend son tour.</p><p>Les appels à Qt ne relâchent pas tous le verrou. Mesuré avec PySide6 6.11 et Python 3.14 : <code>drawLine()</code>, <code>drawEllipse()</code>, <code>drawText()</code> et <code>fillRect()</code> de " + qtDoc("QtGui/QPainter", "<code>QPainter</code>") + " le relâchent pendant l'appel ; <code>drawPath()</code>, <code>fillPath()</code> et <code>drawImage()</code> le gardent. Un dessin fait des premiers laisse donc le fil du moteur calculer pendant ses appels.</p><p>La conséquence : deux fils Python avancent en concurrence, mais rarement en parallèle. Le second fil apporte la réactivité, pas la vitesse. Pour du parallélisme en Python, il faut plusieurs {processus}, du code qui relâche le verrou, comme numpy, ou la version de CPython sans GIL.</p>",
      "sources": "Python, `sys.setswitchinterval` et `sys.getswitchinterval` (défaut 0,005 s) ; Python, glossaire, « global interpreter lock » ; numpy, « Thread safety » et la libération du GIL dans les ufuncs ; PySide6, typesystem de QtCore (`allow-thread` sur `QCoreApplication::exec`, `QThread::exec`, `QThread::wait`) ; modèle de la page, `engine_model.js`, `SwitchInterval` et le relâchement au retour dans la boucle (`Thread.closeSpan`) ; une mesure faite pour cette page : un second fil Python compte pendant que le fil principal enchaîne des appels de `QPainter`, comparés à une boucle de pur Python (GIL gardé) et à `time.sleep` (GIL rendu).",
      "places": [
        [
          "c",
          "Le GIL",
          "text"
        ],
        [
          "b",
          "Le GIL",
          "text"
        ]
      ]
    },
    {
      "id": 14,
      "title": "Python sans GIL",
      "body": "<p>Le GIL n'est pas une propriété du langage Python. C'est un choix d'implémentation de {CPython}, l'interpréteur de référence, celui que distribue python.org et que presque toutes les installations utilisent. D'autres interpréteurs font autrement : Jython et IronPython n'ont jamais eu de GIL.</p><p>CPython lui-même change. La PEP 703, acceptée en 2023, décrit une version de CPython sans GIL, dite <i lang=\"en\">free-threaded</i>. Python 3.13 l'a livrée à titre expérimental, sous la forme d'une version séparée, à installer exprès. Python 3.14 l'a déclarée officiellement prise en charge (PEP 779). Elle reste une version à part : la version ordinaire garde le GIL, et c'est elle que la plupart des installations utilisent.</p><p>Sans GIL, deux fils exécutent du code Python en parallèle, sur deux cœurs. Le code du moteur ne compte pas sur le GIL : la case a son propre verrou, et les instantanés sont figés. Il faut encore que PySide6 et numpy existent pour cette version ; sinon, CPython réactive le GIL à leur import. Ce qui dépend du GIL sans le dire peut cesser de marcher : une suite d'opérations qu'aucun verrou ne protège, comme un compteur partagé <code>n += 1</code>, se brise plus souvent. La règle du moteur ne change pas : rien ne passe d'un fil à l'autre sans verrou ni signal.</p>",
      "sources": "PEP 703, « Making the Global Interpreter Lock Optional in CPython » (acceptée par le Steering Council en juillet 2023, déploiement en phases) ; PEP 779, « Criteria for supported status for free-threaded Python » ; « What's New in Python 3.13 », « Free-threaded CPython » (expérimental, binaire `python3.13t`) ; « What's New in Python 3.14 », « PEP 779: Free-threaded Python is officially supported ».",
      "places": [
        [
          "c",
          "Le GIL",
          "def"
        ],
        [
          "b",
          "Le GIL",
          "def"
        ]
      ]
    },
    {
      "id": 15,
      "title": "Un appel de méthode ne change pas de fil",
      "body": "<p>Pourquoi une commande est-elle un {signal}, et non un simple appel à une méthode du travailleur ? Parce qu'un appel de méthode s'exécute dans le fil qui l'appelle. Appeler une méthode du travailleur depuis un slot de bouton l'exécute dans le fil de l'interface, même si le travailleur appartient au fil du moteur. La méthode démarrerait la minuterie depuis le mauvais fil, ce que Qt refuse, et toucherait la simulation pendant qu'un pas la modifie.</p><p>Le fil d'un objet Qt ne dit pas où s'exécutent ses méthodes. Il dit où s'exécutent ses slots quand un signal en file les appelle, et depuis quel fil ses minuteries se démarrent. Pour faire exécuter du code dans un autre fil, il faut passer par la file de ce fil : une {connexion en file}, ou " + qtDoc("QtCore/QMetaObject", "<code>QMetaObject.invokeMethod()</code>") + " avec <code>Qt.QueuedConnection</code>.</p><p>C'est pourquoi les commandes sont des signaux. La méthode publique, <code>engine.start()</code>, s'exécute dans le fil de l'interface. Elle émet un signal connecté en file à un slot du travailleur. Ce slot s'exécute dans le fil du moteur, entre deux tics. Le fil du moteur ne traite ainsi qu'une chose à la fois : un tic, ou une commande, jamais les deux.</p>",
      "sources": "Qt, « Threads and QObjects » (« Calling a slot directly from another thread […] runs in the calling thread ») ; `QMetaObject::invokeMethod()` ; moteur, `q_simulation_engine.QSimulationEngine.start` (émet `q_simulation_engine.QSimulationEngine.__startRequested`) ; les signaux internes, de `q_simulation_engine.QSimulationEngine.__startRequested` à `q_simulation_engine.QSimulationEngine.__snapshotRequested`, tous connectés en file dans `q_simulation_engine.QSimulationEngine.__init__` ; `q_simulation_engine._stopEngineThread` (`invokeMethod` pour `q_simulation_engine._QSimulationWorker.halt`).",
      "places": [
        [
          "c",
          "Les commandes",
          "def"
        ],
        [
          "b",
          "Les commandes",
          "def"
        ]
      ]
    },
    {
      "id": 16,
      "title": "L'effet de chaque commande selon l'état de marche",
      "body": "<p>Une commande n'a pas toujours un effet. Le fil du moteur la traite selon l'état de marche qu'il a atteint, et ignore ce qui n'a pas de sens. Dans le tableau, chaque rangée est une commande : son nom, l'appel fait dans le fil de l'interface, puis, en italique, la méthode fournie qui la traite dans le fil du moteur. Chaque colonne est l'état de marche du moteur quand cette méthode s'exécute ; une colonne à part distingue l'arrêt d'une simulation arrivée à sa fin. Les termes propres au moteur employés dans le tableau, comme « publie » ou « flux synchrone », sont expliqués sous le tableau.</p><table><thead><tr><th>Commande ↓ · État de marche →</th><th>Arrêté</th><th>Arrêté, simulation finie</th><th>En marche</th><th>Erreur</th></tr></thead><tbody><tr><td data-label=\"Commande\">démarrer<br><code>start()</code> → <i>startRunning()</i></td><td data-label=\"Arrêté\">passe à En marche (<code>runStateChanged</code>), démarre la minuterie du tic, vide les pas dus et reprend l'horloge : le temps passé à l'arrêt n'est pas rattrapé ; en flux synchrone, seulement à l'accusé du dernier instantané, s'il est attendu</td><td data-label=\"Arrêté, simulation finie\">ignorée</td><td data-label=\"En marche\">ignorée</td><td data-label=\"Erreur\">ignorée</td></tr><tr><td data-label=\"Commande\">pause<br><code>pause()</code> → <i>pauseRunning()</i></td><td data-label=\"Arrêté\">ignorée</td><td data-label=\"Arrêté, simulation finie\">ignorée</td><td data-label=\"En marche\">arrête la minuterie du tic, passe à Arrêté (<code>runStateChanged</code>), publie</td><td data-label=\"Erreur\">ignorée</td></tr><tr><td data-label=\"Commande\">un pas<br><code>stepOnce()</code> → <i>stepOnce()</i></td><td data-label=\"Arrêté\"><code>step()</code>, publie</td><td data-label=\"Arrêté, simulation finie\">ignorée</td><td data-label=\"En marche\">ignorée</td><td data-label=\"Erreur\">ignorée</td></tr><tr><td data-label=\"Commande\">un tic<br><code>tickOnce()</code> → <i>tickOnce()</i></td><td data-label=\"Arrêté\">comme un tic en marche, la période du tic tenant lieu de temps écoulé : fait les {pas dus}, garde le reste pour le tic suivant, publie, même sans pas ; sans échéance, n'abandonne aucun pas dû ; en ralenti, peut n'en faire aucun. Au tic le plus rapide et en flux synchrone, un seul <code>step()</code></td><td data-label=\"Arrêté, simulation finie\">ignorée</td><td data-label=\"En marche\">ignorée</td><td data-label=\"Erreur\">ignorée</td></tr><tr><td data-label=\"Commande\">réinitialiser<br><code>reset()</code> → <i>resetSimulation()</i></td><td data-label=\"Arrêté\"><code>reset()</code>, publie</td><td data-label=\"Arrêté, simulation finie\"><code>reset()</code>, publie ; la simulation n'est plus finie</td><td data-label=\"En marche\">arrête la minuterie du tic, <code>reset()</code>, passe à Arrêté (<code>runStateChanged</code>), publie</td><td data-label=\"Erreur\"><code>reset()</code> ; s'il réussit, passe à Arrêté (<code>runStateChanged</code>) et publie ; sinon, reste en Erreur (<code>errorOccurred</code>)</td></tr><tr><td data-label=\"Commande\">modifier<br><code>modify(f)</code> → <i>modifySimulation()</i></td><td data-label=\"Arrêté\"><code>f(simulation)</code>, publie</td><td data-label=\"Arrêté, simulation finie\"><code>f(simulation)</code>, publie</td><td data-label=\"En marche\"><code>f(simulation)</code>, entre deux tics de la minuterie du fil du moteur ; sans publication, sauf si la simulation devient finie : alors, comme à la fin, passe à Arrêté (<code>runStateChanged</code>) et publie</td><td data-label=\"Erreur\">ignorée</td></tr><tr><td data-label=\"Commande\">modifier, puis réinitialiser<br><code>modify(f, reset=True)</code> → <i>modifySimulation()</i></td><td data-label=\"Arrêté\"><code>f(simulation)</code>, puis <code>reset()</code>, publie une seule fois</td><td data-label=\"Arrêté, simulation finie\"><code>f(simulation)</code>, puis <code>reset()</code>, publie une seule fois ; la simulation n'est plus finie</td><td data-label=\"En marche\"><code>f(simulation)</code>, entre deux tics ; puis arrête la minuterie du tic, <code>reset()</code>, passe à Arrêté (<code>runStateChanged</code>), publie une seule fois</td><td data-label=\"Erreur\">ignorée en entier, sans <code>reset()</code></td></tr><tr><td data-label=\"Commande\">changer les paramètres<br><code>setParameters(p)</code>, <code>changeParameters(…)</code> → <i>applyParameters()</i></td><td data-label=\"Arrêté\">retient <code>p</code> ; si un champ marqué <code>reset</code> change, <code>reset()</code> ; publie</td><td data-label=\"Arrêté, simulation finie\">retient <code>p</code> ; si un champ marqué <code>reset</code> change, <code>reset()</code>, publie, et la simulation n'est plus finie ; sinon, publie, et la simulation reste finie</td><td data-label=\"En marche\">retient <code>p</code>, entre deux tics ; si un champ marqué <code>reset</code> change, arrête la minuterie du tic, <code>reset()</code>, passe à Arrêté (<code>runStateChanged</code>), publie ; sinon, effet au pas suivant, sans publication, sauf si la simulation devient finie : alors, comme à la fin, passe à Arrêté et publie</td><td data-label=\"Erreur\">retient <code>p</code>, sans <code>reset()</code> ni publication : la prochaine réinitialisation part de ces paramètres</td></tr></tbody></table><p>Les paramètres d'une simulation se demandent dans le fil de l'interface : <code>parameters()</code> rend la demande dès le retour de l'appel, et <code>parametersChanged</code> l'annonce pendant l'appel. Le fil du moteur les applique ensuite, dans l'ordre des commandes. Un champ marqué <code>reset</code>, comme un nombre d'éléments, recrée l'état ; un champ sans cette marque s'applique en direct, au pas suivant. Une action ponctuelle, qui ne définit pas l'expérience, comme une frappe sur une balle, passe par une modification.</p><p>Une dernière commande n'a pas sa rangée, car elle combine les deux premières : <code>togglePause()</code> → <i>togglePause()</i>, qui démarre ou met en pause. À l'arrêt, elle fait tout ce que fait démarrer ; en marche, ce que fait pause ; en erreur, ou si la simulation est finie, elle est ignorée. Le fil du moteur choisit selon l'état de marche qu'il a atteint quand la méthode s'exécute. L'interface, elle, apprend cet état par <code>runStateChanged</code>, avec un temps de retard : deux clics rapides donnent donc bien démarrer, puis pause. Un bouton qui sert à la fois à démarrer et à mettre en pause l'emploie, comme celui de <code>QSimulationControlPanel</code>.</p><p>Une simulation peut avoir une fin, comme un projectile qui touche sa cible. Elle le dit par la propriété <code>finished</code> du contrat, facultative et fausse par défaut. Le travailleur la lit après chaque pas, après <code>reset()</code> et après une modification. Au pas qui la rend vraie, il ne calcule plus aucun pas : il arrête la minuterie du tic, passe à Arrêté (<code>runStateChanged</code>) et publie l'état final, quel que soit le flux. Le temps et le nombre de pas de cet instantané sont ceux de la fin, et son champ <code>finished</code> est vrai. Dans le fil de l'interface, <code>QSimulationEngine</code> compare ce champ à celui de l'instantané livré avant lui : il émet <code>simulationFinished</code>, un signal sans donnée, juste après le <code>snapshotReady</code> de l'état final, et <code>isFinished()</code> rend alors vrai. Rien ne passe par une marque de la case : une fin effacée par une réinitialisation avant sa livraison n'est pas annoncée. Une simulation finie reste à l'arrêt jusqu'à une réinitialisation, par <code>reset()</code>, par <code>modify(f, reset=True)</code> ou par un changement d'un champ marqué <code>reset</code>, comme le montre la colonne de la fin.</p><p>« Publie » : dans le fil du moteur, un objet privé, le travailleur, appelle <code>frozenState()</code> et emballe l'{état figé} dans un {instantané}. Il le dépose dans la case, le seul passage des instantanés d'un fil à l'autre. La case en garde un seul : un dépôt remplace celui qui attendait. Le travailleur émet ensuite l'avis, <code>deliveryReady</code>, un {signal} sans donnée. Dans le fil de l'interface, <code>QSimulationEngine</code> prend l'instantané dans la case et le transmet par <code>snapshotReady</code> ; le flux dit à quel moment.</p><p>Le flux décide quand le travailleur publie pendant la marche, et quand <code>QSimulationEngine</code> prend la case ; <code>setDeliveryPolicy()</code> le choisit. Par défaut, <code>QSimulationEngine</code> se réveille toutes les 16 ms dans le fil de l'interface : c'est la période de livraison.</p><p>En flux tiré, le défaut, <code>QSimulationEngine</code> demande un instantané à chaque réveil, si aucune demande n'attend déjà. Le travailleur publie aussitôt s'il a fait un pas depuis sa dernière publication ; sinon, après son prochain pas. L'avis déclenche la prise.</p><p>En flux poussé, le travailleur publie après chaque tic qui a fait au moins un pas. <code>QSimulationEngine</code> prend la case à chaque réveil, sans attendre l'avis.</p><p>En flux synchrone, ces réveils cessent. Le travailleur fait un seul pas par tic ; en publiant, il arrête la minuterie du tic. L'avis déclenche la prise. Ensuite, <code>QSimulationEngine</code> émet l'accusé de réception, un signal vers le travailleur, dès que les slots connectés à <code>snapshotReady</code> ont fini ; l'application n'a pas à l'émettre. L'accusé relance la minuterie du tic.</p><p>Les signaux <code>runStateChanged</code> et <code>errorOccurred</code> partent aussi du travailleur. Comme l'avis, ils passent par une {connexion en file} vers <code>QSimulationEngine</code>, dans le fil de l'interface. Celui-ci émet alors ses propres signaux du même nom ; l'application se connecte à ceux-là.</p><p>Une réinitialisation, par <code>reset()</code>, par <code>modify(f, reset=True)</code> ou par le changement d'un champ marqué <code>reset</code>, s'annonce par un autre signal sans donnée, <code>simulationReset</code>. Il ne part pas du travailleur : sa marque passe par la case. Le travailleur dépose le premier instantané publié après la réinitialisation avec une marque. Si un dépôt plus récent le remplace avant la prise, le nouvel instantané garde la marque. La prise rend l'instantané et la marque ensemble. <code>QSimulationEngine</code> émet alors <code>simulationReset</code>, puis <code>snapshotReady</code> avec cet instantané ; aucun instantané d'avant la réinitialisation ne suit.</p><p>Une vue ou un graphique qui accumule des valeurs dans le temps, comme une trace ou une courbe, se vide sur ce signal, puis repart de l'instantané qui suit. Sans lui, la courbe relierait la fin de l'ancienne série au début de la nouvelle, comme si le temps avait sauté en arrière. Les autres signaux ne disent pas la cause : en marche, <code>runStateChanged</code> annonce le même passage à Arrêté pour une pause, une réinitialisation et une fin ; à l'arrêt, il n'annonce rien. <code>simulationFinished</code> dit, de même, la cause d'une fin. Le temps simulé ne la dit pas non plus : une réinitialisation au temps 0 ne le fait pas reculer. Plusieurs réinitialisations entre deux livraisons n'émettent qu'un <code>simulationReset</code> ; une réinitialisation qui lève une exception n'en émet aucun. Une réserve : si <code>reset()</code> réussit mais que la publication lève, dans <code>frozenState()</code> ou à la lecture de <code>dt</code>, rien n'est déposé. La marque reste chez le travailleur et le moteur passe en erreur. Un instantané d'avant la réinitialisation, resté dans la case, peut encore être livré, sans <code>simulationReset</code>.</p><p><code>reset()</code> remet l'état de la simulation à son point de départ, selon les paramètres en vigueur ; les paramètres restent, comme ce qu'une modification a changé. La réinitialisation est la seule commande qui sort de l'erreur : même <code>modify(f, reset=True)</code> y est ignorée, et un changement de paramètres n'y fait que retenir les nouveaux. Si <code>reset()</code> lève une {exception}, le moteur passe ou reste en erreur, avec le nouveau message. En flux synchrone, un pas ou un tic demandé avant l'accusé de l'instantané précédent est ignoré.</p><p>Une exception peut venir de toute méthode du contrat : <code>step()</code>, mais aussi <code>reset()</code>, <code>frozenState()</code>, la lecture de <code>dt</code> ou de <code>finished</code>, ou la fonction d'une modification. Si cette fonction lève, la réinitialisation demandée par <code>reset=True</code> n'a pas lieu. Toutes mènent à Erreur par le même chemin : la minuterie s'arrête, le message part par <code>errorOccurred</code>, puis l'état de marche par <code>runStateChanged</code>.</p>",
      "sources": "docstring de `q_simulation_engine.QSimulationEngine`, rubriques « Les commandes et l'état de marche » et « La fin de la simulation » ; la fin, `simulation_contract.Simulation.finished` et `simulation_contract.Snapshot.finished`, lue par `q_simulation_engine._QSimulationWorker.__advance` après chaque pas, par `q_simulation_engine._QSimulationWorker.resetSimulation` et par `q_simulation_engine._QSimulationWorker.modifySimulation`, gardée dans `q_simulation_engine._QSimulationWorker.__finished` (qui fait ignorer `startRunning`, `stepOnce` et `tickOnce`), l'arrêt par `q_simulation_engine._QSimulationWorker.__stopAtEnd` ; `q_simulation_engine.QSimulationEngine.simulationFinished`, émis par `q_simulation_engine.QSimulationEngine.__forwardSnapshot` d'après le champ `finished` de l'instantané livré et du précédent, et `q_simulation_engine.QSimulationEngine.isFinished` ; `q_simulation_engine._QSimulationWorker.startRunning`, `q_simulation_engine._QSimulationWorker.pauseRunning`, `q_simulation_engine._QSimulationWorker.stepOnce`, `q_simulation_engine._QSimulationWorker.tickOnce` (le tic de `q_simulation_engine._QSimulationWorker.runTick`, la période du tic pour temps écoulé, sans échéance), `q_simulation_engine._QSimulationWorker.resetSimulation` (appelle `reset()` dans tous les états), `q_simulation_engine._QSimulationWorker.modifySimulation` (publie seulement à l'arrêt ; avec `reset`, appelle `resetSimulation` dans le même appel, et pas après une exception) ; `q_simulation_engine.QSimulationEngine.modify`, un seul signal pour les deux ; `simulation_contract.Simulation.reset` (« `reset` ne change pas les paramètres ») ; les paramètres, `q_simulation_engine.QSimulationEngine.setParameters`, `q_simulation_engine.QSimulationEngine.changeParameters`, `q_simulation_engine.QSimulationEngine.parametersChanged`, appliqués par `q_simulation_engine._QSimulationWorker.applyParameters` (retient en erreur ; réinitialise si `simulation_contract.needsReset` ; à l'arrêt, une simulation finie le reste sans réinitialisation) ; `q_simulation_engine._QSimulationWorker.__publish` ; `q_simulation_engine._QSimulationWorker.__fail` et `q_simulation_engine._QSimulationWorker.__setRunState` ; la façade réémet `runStateChanged` et `errorOccurred`, `q_simulation_engine.QSimulationEngine.__recordRunState` et `q_simulation_engine.QSimulationEngine.__recordError` ; `q_simulation_engine.QSimulationEngine.simulationReset` et sa docstring, émis par `q_simulation_engine.QSimulationEngine.__forwardSnapshot` d'après la marque de `snapshot_mailbox.SnapshotMailbox.takeWithReset` ; la marque, `q_simulation_engine._QSimulationWorker.__resetPending`, posée par `q_simulation_engine._QSimulationWorker.resetSimulation` et déposée par `q_simulation_engine._QSimulationWorker.__publish` ; si `__publish` lève avant le dépôt (lecture de `dt` par `q_simulation_engine._QSimulationWorker.__readDt`, `frozenState()`), `resetSimulation` passe en erreur et `__resetPending` reste vrai ; `snapshot_mailbox.SnapshotMailbox.put` (la marque survit à l'écrasement) et `snapshot_mailbox.SnapshotMailbox.takeWithReset`.",
      "places": [
        [
          "c",
          "Les trois états de marche",
          "def"
        ],
        [
          "b",
          "Les trois états de marche",
          "def"
        ]
      ]
    },
    {
      "id": 17,
      "title": "Les trois flux côte à côte",
      "body": "<p>Les trois flux répondent à une seule question : qui décide du moment d'une copie ?</p><table><thead><tr><th></th><th>poussé</th><th>tiré</th><th>synchrone</th></tr></thead><tbody><tr><td data-label=\"\">qui décide de la copie</td><td data-label=\"poussé\">le moteur</td><td data-label=\"tiré\">l'interface</td><td data-label=\"synchrone\">les deux, à tour de rôle</td></tr><tr><td data-label=\"\">quand le moteur copie</td><td data-label=\"poussé\">après chaque tic qui a fait un pas</td><td data-label=\"tiré\">sur demande, après un pas neuf</td><td data-label=\"synchrone\">après chaque pas, un pas par tic</td></tr><tr><td data-label=\"\">instantanés remplacés dans la case</td><td data-label=\"poussé\">oui, si l'interface est plus lente</td><td data-label=\"tiré\">jamais en marche</td><td data-label=\"synchrone\">jamais en marche</td></tr><tr><td data-label=\"\">pas sautés à l'écran</td><td data-label=\"poussé\">oui</td><td data-label=\"tiré\">oui</td><td data-label=\"synchrone\">non</td></tr><tr><td data-label=\"\">vitesse et pas dus</td><td data-label=\"poussé\">s'appliquent</td><td data-label=\"tiré\">s'appliquent</td><td data-label=\"synchrone\">sans effet : un pas par tic</td></tr><tr><td data-label=\"\">période de livraison</td><td data-label=\"poussé\">l'interface prend la case à chaque réveil et ignore les avis</td><td data-label=\"tiré\">au plus une demande par réveil</td><td data-label=\"synchrone\">sans effet</td></tr><tr><td data-label=\"\">usage</td><td data-label=\"poussé\">copie peu coûteuse, interface rapide</td><td data-label=\"tiré\">le défaut</td><td data-label=\"synchrone\">suivre un calcul pas à pas, déboguer</td></tr><tr><td data-label=\"\">réglage</td><td data-label=\"poussé\"><code>DeliveryPolicy.Latest</code></td><td data-label=\"tiré\"><code>DeliveryPolicy.OnDemand</code></td><td data-label=\"synchrone\"><code>DeliveryPolicy.Lockstep</code></td></tr></tbody></table><p>Dans tous les flux, une pause, un pas ou un tic commandé, une réinitialisation et une modification à l'arrêt publient un instantané.</p><p>Une différence cachée : en flux poussé, un dépôt dans une case pleine n'envoie pas d'avis. En flux tiré et en flux synchrone, chaque dépôt en envoie un, même si la case était pleine. Une case laissée pleine par le flux poussé ne peut donc pas bloquer le flux suivant au changement de réglage.</p>",
      "sources": "`simulation_contract.DeliveryPolicy`, que `q_simulation_engine.QSimulationEngine` nomme aussi ; `q_simulation_engine._QSimulationWorker.runTick` (un pas par tic en flux synchrone ; la publication selon le flux) ; `q_simulation_engine._QSimulationWorker.__publish` et `snapshot_mailbox.SnapshotMailbox.put` (l'avis d'un dépôt dans une case pleine, selon le flux) ; les commandes qui publient dans tous les flux, `q_simulation_engine._QSimulationWorker.pauseRunning`, `q_simulation_engine._QSimulationWorker.stepOnce`, `q_simulation_engine._QSimulationWorker.tickOnce`, `q_simulation_engine._QSimulationWorker.resetSimulation`, `q_simulation_engine._QSimulationWorker.modifySimulation` ; `q_simulation_engine.QSimulationEngine.__deliverNotifiedSnapshot`, `q_simulation_engine.QSimulationEngine.__pollDelivery` et `q_simulation_engine.QSimulationEngine.__requestSnapshot` ; la période sans effet en flux synchrone, `q_simulation_engine.QSimulationEngine.__restartDelivery`.",
      "places": [
        [
          "c",
          "Le flux synchrone",
          "text"
        ],
        [
          "b",
          "Le flux synchrone",
          "text"
        ]
      ]
    },
    {
      "id": 18,
      "title": "La fréquence de l'écran",
      "body": "<p>Un écran affiche des images à une fréquence fixe, sa fréquence de rafraîchissement : 60 Hz pour la plupart, 120 ou 144 Hz pour certains, soit une image toutes les 16,7, 8,3 ou 6,9 ms. Entre deux images, rien de ce que la fenêtre dessine n'est visible. Deux dessins dans le même intervalle : en général, le premier n'est jamais affiché.</p><p>Dessiner plus souvent que l'écran gaspille donc le fil de l'interface. Dessiner moins souvent se voit : à 30 images par seconde, un mouvement saccade. La période de livraison vise l'intervalle de l'écran, ni plus ni moins.</p><p>Qt donne cette fréquence : " + qtDoc("QtGui/QScreen", "<code>QScreen.refreshRate()</code>") + ", en hertz. Le panneau de commande la lit à sa construction, puis la relit à son premier affichage et chaque fois que sa fenêtre passe sur un autre écran, tant qu'aucune fréquence ne lui est imposée (<code>setRefreshRate()</code>). Il s'en sert pour proposer l'élément « Screen » de sa liste de livraison. Il ne règle jamais le moteur de lui-même : un changement d'écran ne change donc pas la période de livraison. C'est l'application qui la règle. La fonction <code>periodForRate()</code>, du contrat et réexportée avec le moteur, convertit la fréquence en millisecondes arrondies, <code>round(1000 / hertz)</code> : 17 ms pour 60 Hz. Le moteur part avec 16 ms, un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms) : chaque réveil demande un instantané, et l'écran en reçoit au moins un par image dès que le tic produit un pas neuf assez souvent ; environ deux livraisons et demie par seconde ne se voient jamais. Sur un tel écran, une livraison plus fréquente ne se verrait pas. Sur un écran à 120 ou 144 Hz, elle se verrait : 16 ms y limite la vue à environ 62 images par seconde, et une période plus courte, comme 8 ms, s'y verrait, si le tic produit un pas neuf aussi souvent. Les figures prennent ce défaut à partir de l'étape de la période de livraison.</p><p>Le tic, lui, n'a pas de raison de suivre l'écran. Un tic plus court que la livraison répartit les pas en petits groupes ; l'interface ne voit que le dernier instantané de chaque intervalle. Un tic plus long que la livraison laisse des réveils sans instantané neuf : la même image reste deux fois. Les deux périodes se règlent séparément.</p><p>Le laboratoire des cadences montre ces cas sur un écran modèle : <a class=\"link\" href=\"#cadences-situation-6\" data-lab=\"6\">deux livraisons par rafraîchissement</a>, <a class=\"link\" href=\"#cadences-situation-7\" data-lab=\"7\">un tic plus long que la livraison</a>.</p>",
      "sources": "Qt, `QScreen::refreshRate()` ; `simulation_contract.periodForRate` ; `q_simulation_engine.QSimulationEngine.DefaultDeliveryPeriod` et sa raison (« Sur un écran à 120 ou 144 Hz, cette période limite la vue à environ 62 images par seconde »), docstring de `q_simulation_engine.QSimulationEngine.deliveryPeriod` (« sur un tel écran, une livraison plus fréquente ne se verrait pas. Sur un écran à 120 ou 144 Hz, elle se verrait ») ; panneau, `q_simulation_control_panel.QSimulationControlPanel.refreshRate` et `q_simulation_control_panel.QSimulationControlPanel.setRefreshRate`, rubrique « La fréquence de l'écran » (lue à la construction, relue au premier affichage et à chaque changement d'écran).",
      "places": [
        [
          "c",
          "La période de livraison",
          "text"
        ],
        [
          "b",
          "La période de livraison",
          "text"
        ]
      ]
    },
    {
      "id": 19,
      "title": "Un contrat en Python : la classe abstraite",
      "body": "<p><code>Simulation</code> est une classe abstraite. Elle déclare des méthodes sans les écrire, et une classe dérivée doit toutes les fournir. Python l'exprime avec le module <code>abc</code> : la classe dérive de <code>ABC</code>, et chaque méthode du contrat porte <code>@abstractmethod</code>. Tant qu'une méthode manque, instancier la classe dérivée lève <code>TypeError</code>, avec le nom des méthodes manquantes. L'oubli se voit à la construction, dans le fil de l'interface, pas au premier tic dans l'autre fil. <code>QSimulationView</code> est abstraite elle aussi, par une autre voie : un widget ne peut pas dériver de <code>ABC</code>, et elle dérive d'une classe de base d'edustem qui le permet. Le résultat est le même : une vue qui n'écrit pas <code>paintState()</code> ne se construit pas.</p><p><code>dt</code> est une propriété abstraite : <code>@property</code> au-dessus de <code>@abstractmethod</code>. Elle se lit comme un attribut, <code>simulation.dt</code>, et le moteur la relit à chaque tic.</p><p><code>Simulation[BallState]</code> est une classe générique. Le paramètre <code>S</code> est le type de l'état figé que rend <code>frozenState()</code>. Il ne change rien à l'exécution. Il permet à un vérificateur de types de contrôler que <code>frozenState()</code> rend bien un <code>BallState</code>. Deux classes fournies sont génériques elles aussi. <code>QSimulationEngine[Ball]</code> porte la classe de la simulation, déduite de l'argument du constructeur : <code>modify()</code> attend alors une fonction qui reçoit un <code>Ball</code>. <code>QSimulationView[BallState]</code> porte le type de l'état : <code>paintState()</code> reçoit un <code>BallState</code>. Le signal <code>snapshotReady</code>, lui, porte un <code>Snapshot</code> sans paramètre. Un paramètre de type n'existe pas à l'exécution : la vue reçoit donc aussi <code>BallState</code> par son constructeur, et ignore un instantané d'un autre type.</p><p>Le contrat a un second paramètre de type, <code>P</code>, le type des paramètres de la simulation : une classe de données figée, comme <code>Simulation[BallState, BallParameters]</code>. Il a un défaut, <code>None</code> : <code>Simulation[BallState]</code> déclare une simulation sans paramètres, dont <code>parameters()</code> rend <code>None</code>. La syntaxe <code>class Simulation[S, P = None](ABC)</code> date de Python 3.13 ; sans le défaut, de Python 3.12.</p><p>La classe abstraite vérifie la présence des méthodes, pas leur conduite. Que <code>frozenState()</code> rende un objet figé et ne modifie rien, que <code>reset()</code> restaure l'état initial, que <code>dt</code> soit un nombre positif : <code>checkSimulation()</code> l'éprouve en exécutant quelques pas. Elle vérifie aussi les paramètres : leur forme, leur aller-retour par un fichier JSON, et que <code>reset()</code> et <code>step()</code> les gardent. Avec des changements de paramètres, passés par son argument <code>changes</code>, elle vérifie qu'après un changement de paramètres, <code>reset()</code> donne l'état d'une simulation neuve construite avec eux.</p>",
      "sources": "Python, module `abc` (`ABC`, `abstractmethod`) ; PEP 695, « Type Parameter Syntax » (Python 3.12) ; PEP 696, « Type Defaults for Type Parameters » (Python 3.13) ; `simulation_contract.Simulation`, déclarée `Simulation[S, P = None]`, sa propriété abstraite `simulation_contract.Simulation.dt`, `simulation_contract.Simulation.reset` (« `reset` ne change pas les paramètres ») et `simulation_contract.Simulation.parameters` ; `simulation_check.checkSimulation` et `simulation_check.SimulationRules` (les règles 8 à 13, les paramètres) ; `q_simulation_engine.QSimulationEngine`, déclarée `QSimulationEngine[Sim: Simulation[Any, Any]]`, et `q_simulation_engine.QSimulationEngine.modify` ; `q_simulation_engine.QSimulationEngine.snapshotReady`, `Signal(Snapshot)` ; `q_simulation_engine._QSimulationWorker.__readDt`, relu à chaque tic ; `q_simulation_view.QSimulationView`, déclarée `QSimulationView[S]`, `q_simulation_view.QSimulationView.paintState`, `q_simulation_view.QSimulationView.__init__` (le paramètre `stateType`) et `q_simulation_view.QSimulationView.showSnapshot` (ignore un état d'un autre type).",
      "places": [
        [
          "c",
          "Ce qui s'écrit et ce qui est fourni",
          "code"
        ],
        [
          "b",
          "Ce qui s'écrit et ce qui est fourni",
          "code"
        ]
      ]
    },
    {
      "id": 20,
      "title": "Réduire l'écart autrement",
      "body": "<p>Réduire [[Δt]] réduit l'écart, mais multiplie les pas. Deux stratégies courantes réduisent l'écart sans multiplier les pas.</p><ul><li>Une {méthode d'intégration} d'ordre plus élevé, comme celle de Verlet ou celle de Runge-Kutta d'ordre 4, atteint la même précision avec moins de pas.</li><li>La {détection d'événement} calcule l'instant exact d'un choc à l'intérieur d'un pas, et coupe le pas à cet instant.</li></ul><p>Pour la balle, les deux se combinent. Sous une gravité constante, la méthode de Verlet aux vitesses suit exactement la parabole entre deux rebonds : la hauteur et la vitesse calculées sont celles de la trajectoire exacte. Avec la détection du contact avec le sol, le rebond tombe lui aussi à son instant exact. Le calcul devient alors exact, quel que soit [[Δt]].</p><p>Les figures de cette couche emploient la méthode d'Euler semi-implicite, d'ordre 1. Au sol, elles réfléchissent la balle à la fin du pas, sans chercher l'instant du contact.</p>",
      "sources": "méthode de Verlet aux vitesses (exacte pour une accélération constante : x + v·Δt + a·Δt²/2, v + a·Δt) ; méthode de Runge-Kutta d'ordre 4 ; l'ancien texte et l'ancien exemple de C 3 (doc 18, tâche 12, n° 17) ; `layer1_figures.js`, la transition (Euler semi-implicite) ; l'infobulle de la méthode d'intégration (`terms.js`).",
      "places": [
        [
          "c",
          "Le temps simulé",
          "example"
        ]
      ]
    },
    {
      "id": 21,
      "title": "Une vue sans <code>QSimulationView</code>",
      "body": "<p><code>QSimulationView</code> convient à un widget qui dessine lui-même avec un " + qtDoc("QtGui/QPainter", "<code>QPainter</code>") + ". Une vue d'une autre nature dessine autrement, sans écrire de <code>paintState()</code> : une " + qtDoc("QtWidgets/QGraphicsView", "<code>QGraphicsView</code>") + ", qui montre une scène d'objets graphiques, ou un graphique de la bibliothèque PyQtGraph. Elle se branche alors à la main, en deux liens.</p><p>Le premier lien livre les instantanés. La vue écrit son propre slot, <code>showSnapshot()</code>, marqué <code>@Slot(Snapshot)</code>, et le branche à <code>snapshotReady</code>. Le slot garde l'instantané, puis met à jour la scène. Il ne dessine pas lui-même : la scène demande son dessin à Qt, comme <code>update()</code>.</p><p>Un graphique suit une autre cadence. Chaque nouvelle série redessine toute sa courbe : donnée à chaque instantané, elle coûterait un dessin par livraison, sans rien de plus à lire. Son slot ajoute donc la valeur à la série, sans rien dessiner. La courbe ne reçoit ses données que sur son propre minuteur, vers 15 Hz ; elle demande alors son dessin à Qt, comme la scène.</p><p>Le second lien compte les images. La vue émet un signal après chaque dessin, avec sa durée en secondes, et ce signal se relie à <code>countFrame()</code> du panneau de commande. Sans lui, le panneau affiche 0 image par seconde et une part de dessin nulle.</p><p>Le mécanisme reste celui de la base : garder l'instantané, demander un dessin, mesurer. Seul son code change de place.</p>",
      "sources": "docstring de `q_simulation_view.QSimulationView`, rubrique « Les autres vues » ; docstring de `q_simulation_panel.QSimulationPanel`, rubrique « Les cadences » (« Un graphique accumule ses valeurs à chaque instantané, sans rien dessiner, et ne reçoit ses données que sur son minuteur ») ; `q_simulation_control_panel.QSimulationControlPanel.setView` (« Une vue d'une autre nature se relie à la main à countFrame ») et `q_simulation_control_panel.QSimulationControlPanel.countFrame` ; SPEC T-160, §1 (le protocole manuel reste valide).",
      "places": [
        [
          "c",
          "Ce qui s'écrit et ce qui est fourni",
          "code"
        ],
        [
          "b",
          "Ce qui s'écrit et ce qui est fourni",
          "code"
        ]
      ]
    },
    {
      "id": 22,
      "title": "La part Other et le coût d'une étiquette",
      "body": "<p>Le panneau de commande montre la charge dans sa barre Load, en cinq parts. Le calcul et la copie sont le travail du fil du moteur. Les slots des instantanés, le dessin de la vue et Other sont celui du fil de l'interface. Other est le reste de ce fil : son temps de processeur, lu par <code>QThreadLoadMeter</code>, moins les parts déjà comptées. Il ne compte ni le fil du moteur, ni les autres programmes.</p><p>Ce reste mêle surtout trois sortes de travail. D'abord, ce que les slots laissent derrière eux. Un slot qui change le texte d'une étiquette ne fait que poster du travail : la mise en page et le redessin viennent plus tard, dans la boucle d'événements, comme le dessin après <code>update()</code>. Ensuite, le cycle de dessin de Qt autour de la vue : peindre son fond, puis envoyer l'image à l'écran. Ce coût ne dépend pas du contenu, mais de la surface de la fenêtre : de l'ordre de 20 % d'un cœur pour une vue seule en plein écran, à 60 images par seconde. Enfin, les minuteurs et les slots du reste de l'application (mesures, graphiques, un autre moteur), les autres widgets et l'outillage de Simulab lui-même. Une part Other élevée se cherche donc d'abord hors de la vue et du modèle.</p><p>Une étiquette, un " + qtDoc("QtWidgets/QLabel", "<code>QLabel</code>") + ", prend la taille de son texte. Quand ce texte change, elle annonce que sa taille conseillée a pu changer. Elle demande alors une nouvelle mise en page à son parent, par un événement <code>LayoutRequest</code>, et la demande remonte de parent en parent. Dans Simulab, elle atteint les onglets. Un " + qtDoc("QtWidgets/QTabWidget", "<code>QTabWidget</code>") + " ordinaire y répond toujours de la même façon, par sa méthode <code>setUpLayout()</code> : il replace sa barre et ses pages, puis redessine l'onglet entier, et l'image repart à l'écran. Seule l'étiquette a changé, mais tout l'onglet se redessine. Sans la barrière décrite plus bas, l'étiquette d'énergie du panneau des balles coûtait ainsi environ 7 ms par changement, en plein écran. À chaque instantané, une soixantaine de fois par seconde, c'était près de 40 % d'un cœur.</p><p>Une taille fixe dans les deux sens arrête cette cascade. Qt ne transmet la demande au parent que si la taille du widget peut changer. Avec une taille minimale égale à la taille maximale, en largeur comme en hauteur, la demande s'arrête à l'étiquette : seule sa zone se redessine. Une largeur minimale ne suffit pas, ni une politique de taille <code>Fixed</code> : la demande remonte encore. Un banc change le texte d'une étiquette 60 fois par seconde, dans un onglet en plein écran :</p><table><thead><tr><th>L'étiquette</th><th>Fil de l'interface</th></tr></thead><tbody><tr><td data-label=\"L'étiquette\">un <code>QLabel</code></td><td data-label=\"Fil de l'interface\">environ 87 %</td></tr><tr><td data-label=\"L'étiquette\">avec une largeur minimale</td><td data-label=\"Fil de l'interface\">environ 89 %</td></tr><tr><td data-label=\"L'étiquette\">avec la politique <code>Fixed</code></td><td data-label=\"Fil de l'interface\">environ 79 %</td></tr><tr><td data-label=\"L'étiquette\">de taille fixe dans les deux sens, un <code>QMeasureLabel</code></td><td data-label=\"Fil de l'interface\">environ 9 %</td></tr></tbody></table><p><code>QMeasureLabel</code>, d'edustem (<code>edustem.pyside6.widgets.q_measure_label</code>), est une étiquette de taille fixe. Sa taille se règle sur un gabarit, le plus long texte attendu, comme <code>\"-0000.000 s\"</code>. Elle se recalcule quand la police, le style, la langue ou l'écran change : des changements rares. Un texte plus long que le gabarit n'agrandit jamais l'étiquette. Il est élidé par trois points, et l'infobulle montre le texte complet. Un nombre élidé trompe le lecteur : le gabarit est trop court, on l'allonge.</p><p>Même de taille fixe, une étiquette dont le texte change se redessine. À chaque instantané, ce sont des dizaines de dessins par seconde, pour un nombre que l'œil ne lit pas. Un minuteur lit donc les mesures dans le dernier instantané, <code>lastSnapshot()</code>, 4 à 10 fois par seconde. La taille fixe règle le coût d'un changement ; le minuteur, leur nombre. Simulab le fait pour lui-même : en marche, le temps et le nombre de pas du panneau de commande, et le temps de la barre d'état, sont des <code>QMeasureLabel</code> relus quatre fois par seconde.</p><p>Les onglets de Simulab, <code>QSimulationTabWidget</code>, ajoutent une barrière. Une demande de mise en page ne passe au <code>QTabWidget</code> que si une taille dont dépendent les onglets a changé : celle des pages, de la barre d'onglets ou des widgets de coin. Sinon, elle s'arrête là, et l'onglet ne se redessine plus en entier. Un panneau qui grandit vraiment passe toujours. La barrière limite le dégât d'une étiquette ordinaire, sans le supprimer : la mise en page remonte encore jusqu'aux onglets, et l'étiquette se redessine à chaque changement. Avec 2 balles et la vue désactivée, une étiquette d'énergie changée à chaque instantané, en plein écran, occupe le fil de l'interface à environ 80 % sans la barrière, 33 % avec elle (des essais entre 24 et 52 %), et 13 % quand elle ne change pas. La règle vaut donc pour tout panneau.</p><p>Toutes ces mesures viennent d'un même poste, sous Windows 11, avec un écran à 150 % : les rapports comptent plus que les valeurs.</p>",
      "sources": "docstring de `q_simulation_control_panel.QSimulationControlPanel`, rubriques « Les mesures » et « La charge des fils » ; `q_simulation_control_panel.QSimulationControlPanel.refreshMeasures`, `q_simulation_control_panel.QSimulationControlPanel.RefreshIntervalMs` ; docstring de `q_simulab_window.QSimulabWindow`, rubrique « La barre d'état » ; docstring de `q_simulation_tab_widget.QSimulationTabWidget`, rubrique « La barrière de mise en page » ; docstring de `q_simulation_panel.QSimulationPanel`, rubrique « Les cadences » ; `q_simulation_engine.QSimulationEngine.lastSnapshot` ; `widgets/q_measure_label.py`, docstring de QMeasureLabel (gabarit, taille fixe dans les deux sens, élision) ; Qt 6.11, `QWidgetPrivate::updateGeometry_helper` (la demande ne passe au parent que si la taille minimale diffère de la taille maximale) et `QTabWidget::setUpLayout()` ; mesures : `simulab/__work__/performance/PERFORMANCE.md`, faits S-01, S-04, S-10, S-11 et S-12 (T-561, T-571, T-572, T-573), et `resume_performance.md`.",
      "places": [
        [
          "c",
          "Un tic, de bout en bout",
          "text"
        ],
        [
          "b",
          "Un tic, de bout en bout",
          "text"
        ]
      ]
    }
  ];
}));
