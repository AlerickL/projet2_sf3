/*
 * The words explained in place by a tooltip, shared by every route of the
 * introduction. One source, so that a word means the same everywhere.
 * A definition may hold formulas, [[...]], as the texts of a route do.
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Terms = factory();
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  return {
    "système dynamique": "Système dont l'état évolue dans le temps selon une règle connue.",
    "vecteur d'état": "Les grandeurs d'état rangées en colonne ; noté en gras, 𝒔.",
    "transposée": "Le même vecteur écrit à l'horizontale ; marquée d'un T en exposant.",
    "fonction de transition": "La règle qui donne l'état suivant à partir de l'état courant et de la durée du pas. En symboles : [[\\bold{s}_{k+1} = f(\\bold{s}_k, Δt)]]. Elle ne dépend d'aucun état passé. Appliquée à son propre résultat, encore et encore, elle produit toute la suite des états.",
    "pas de temps": "La durée simulée que franchit un pas, en secondes ; notée [[Δt]]. Elle est fixe ici : le temps simulé avance par sauts égaux.",
    "méthode d'intégration": "Façon de calculer un pas à partir des lois d'évolution. Son ordre dit comment l'écart diminue avec [[Δt]] : à l'ordre 1, l'écart est à peu près proportionnel à [[Δt]] ; à l'ordre 2 (Verlet), à [[Δt^2]] ; à l'ordre 4 (Runge-Kutta), à [[Δt^4]]. La méthode des figures est celle d'Euler semi-implicite, d'ordre 1.",
    "détection d'événement": "Calcul de l'instant exact où une condition devient vraie entre deux pas, comme un contact avec le sol. Le pas est coupé à cet instant, l'événement est traité, puis le pas se termine.",
    "discrétisation":"Découpage d'une grandeur continue, ici le temps, en valeurs séparées.",
    "temps simulé": "Le temps propre du système simulé. Il avance de [[Δt]] à chaque pas : après [[k]] pas, il vaut [[t_k = k·Δt]].",
    "temps réel": "La durée qui s'écoule pendant l'exécution du programme, celle que mesurerait une montre.",
    "fil d'exécution": "Suite d'instructions exécutées une à la fois. Un programme peut avoir plusieurs fils, qui avancent en même temps.",
    "latence": "Délai entre l'arrivée d'un événement et le début de son traitement.",
    "minuterie": "Objet qui produit un événement, l'échéance, quand un délai est écoulé : une seule fois, ou à intervalles réguliers. En Qt, QTimer. QTimer.singleShot(délai, f) produit une seule échéance, après le délai en millisecondes ; son traitement appelle f.",
    "partie entière": "Le plus grand entier inférieur ou égal à un nombre ; notée ⌊x⌋.",
    "exception": "Objet d'erreur levé pendant l'exécution ; il interrompt le calcul en cours.",
    "verrou": "Mécanisme qui réserve une ressource à un seul fil à la fois.",
    "processus": "Programme en cours d'exécution, avec sa propre mémoire. Ses fils d'exécution partagent cette mémoire ; deux processus ne partagent rien sans le demander.",
    "cpython": "L'interpréteur Python de référence, écrit en C, celui que distribue python.org. D'autres interpréteurs existent, comme PyPy.",
    "figée": "Qui ne change plus une fois créée : aucune opération ne la modifie. En informatique, on dit <i>immuable</i>, ou en lecture seule ; en anglais, <i>immutable</i>, <i>read-only</i>.",
    "signal": "Annonce émise par un objet Qt ; chaque slot qui lui est connecté est alors exécuté. Un signal peut porter des valeurs, ou aucune.",
    "connexion en file": "Connexion d'un signal à un slot d'un objet rattaché à un autre fil que celui qui émet. Un objet est rattaché au fil qui traite ses événements. L'émission dépose un événement dans la file de ce fil ; ce fil exécute le slot quand vient son tour. Qt la choisit d'office entre deux fils (<code>Qt.QueuedConnection</code>).",
    "numpy": "Bibliothèque Python de calcul sur des tableaux de nombres, écrite en C.",
    "interpréteur": "Programme qui exécute le code Python instruction par instruction.",
    "contrat": "La liste des membres qu'une classe doit offrir pour qu'un autre code s'en serve, comme dt, reset(), step() et frozenState() pour une simulation ; finished, facultative, signale sa fin.",
    // The parameters declared and the configuration of the engine (T-670, SPEC_configuration.md §10).
    "paramètre": "Une grandeur qui définit l'expérience : une constante de la règle d'évolution, un nombre d'éléments, une graine. Elle n'est pas dans l'état. La simulation déclare ses paramètres dans une classe de données figée ; seul le moteur les change, entre deux pas.",
    "réglage": "Un widget d'un panneau qui change un paramètre de la simulation ou la configuration du moteur : une boîte, un curseur, une case. Un réglage qui recrée l'état est grisé en marche.",
    "en direct": "Se dit d'un paramètre dont le changement s'applique au pas suivant, sans réinitialiser : la simulation le lit à chaque pas. Un paramètre marqué reset recrée l'état quand il change.",
    "configuration du moteur": "Ce qui règle le moteur, sans toucher la simulation : la vitesse, la période du tic, la période de livraison et le flux. Une classe de données figée, EngineConfig, la réunit ; la simulation en propose la vitesse et le tic, par engineConfig().",
    "cadence": "Le nombre de fois qu'un élément se répète par seconde, en hertz : les tics, les livraisons, les images dessinées. Sa période est l'intervalle entre deux.",
    "fil de l'interface": "Le fil principal de Qt, où vivent les widgets et la façade du moteur, QSimulationEngine.",
    "fil du moteur": "Le fil secondaire où vit la simulation ; seul le moteur y entre.",
    "graine": "Le nombre qui fixe la suite des tirages d'un générateur aléatoire : la même graine redonne les mêmes tirages.",
    // The words of the light method (method.js, plan_allegement, §3.5), and those of T-204.
    "sujet": "Ce que la simulation représente : un système, son état et la règle qui le fait évoluer.",
    "état": "Les grandeurs qui suffisent à prévoir la suite de l'évolution ; la simulation les modifie à chaque pas.",
    "moteur": "L'objet qui fait avancer la simulation dans son propre fil d'exécution et livre ses instantanés à l'interface : la classe QSimulationEngine.",
    "état figé": "Une copie de l'état, qui ne changera plus, rendue par frozenState() ; l'interface la lit pendant que le moteur calcule la suite.",
    "instantané": "L'objet Snapshot que le moteur livre à l'interface : l'état figé, emballé avec l'horloge du moteur (le temps simulé, le nombre de pas).",
    "livraison": "Le passage d'un instantané du fil du moteur au fil de l'interface, par le signal snapshotReady. Elle ne suit pas chaque pas : au plus une toutes les 16 ms par défaut, et seulement après un pas neuf.",
    "fil": "Un fil d'exécution (thread) : une suite d'instructions exécutées une à la fois. Le moteur calcule dans son propre fil ; l'interface vit dans le sien.",
    "tic": "Le battement régulier du moteur : à chaque tic, il fait les pas dus au temps réel écoulé. Sa période fait partie de la configuration du moteur : la simulation la propose par engineConfig(), setTickPeriod() la change. À la période 0, le défaut d'EngineConfig, il fait un seul pas par tic, au plus vite.",
    "bandeau": "La ligne d'état en haut du panneau : Stopped, Running, Lagging (en retard), Error, ou Finished pour une simulation arrivée à sa fin.",
    "état de marche": "Où en est le moteur : arrêté (Stopped), en marche (Running) ou en erreur (Error) ; runState() le donne, runStateChanged l'annonce. Une simulation finie laisse le moteur arrêté.",
    "classe de données": "Une classe qui porte surtout des valeurs, ses champs ; le décorateur @dataclass écrit pour elle le constructeur. Avec frozen=True, ses champs ne se modifient plus.",
    "invariant": "Une propriété qui reste vraie à chaque pas : une grandeur conservée, ou une borne jamais franchie.",
    "slot": "Fonction ou méthode branchée à un signal : elle s'exécute à chaque émission du signal.",
    // The words of the implementation pages (T-231, relectures 51 and 52).
    "générique": "Une classe qui reçoit un type entre crochets : Simulation[MyState] est une simulation dont l'état figé est un MyState. Un second type, facultatif, est celui de ses paramètres. Les crochets servent au vérificateur de types ; Python les ignore à l'exécution.",
    "vérificateur de types": "Un outil qui lit le code sans l'exécuter et signale les erreurs de types et de noms, comme pyright ou mypy. Il s'installe à part, par pip ; il est facultatif.",
    "trace": "Le rapport d'une exception (traceback) : la suite des appels qui y ont mené, du plus ancien à la ligne fautive, puis le message.",
    "flux": "La façon dont l'interface obtient ses instantanés du moteur : tiré, par défaut, poussé ou synchrone.",
    // The words of the laboratory of the rates (timing.js, T-353).
    "vitesse": "Le nombre de secondes simulées par seconde réelle, un champ de la configuration du moteur, que setSpeed() change ; 1 par défaut. Elle ne compte que si le tic a une période.",
    "vitesse effective": "La vitesse mesurée : les pas faits par seconde réelle, fois le pas de temps, sur la dernière fenêtre complète de 0,5 s. En retard, elle descend sous la vitesse demandée.",
    "coût d'un pas": "Le temps réel que prend un pas, step(). Il dépend de la simulation, pas du moteur.",
    "pas dus": "Les pas qu'un tic doit faire : le reste du tic précédent plus le temps réel écoulé fois la vitesse, divisé par le pas de temps, en pas entiers. Le reste passe au tic suivant. Ceux qui ne tiennent pas dans la période du tic sont abandonnés : le moteur est en retard.",
    "image dessinée": "Le dessin d'un instantané par la vue : elle le garde et demande un dessin, que Qt fait au tour suivant de la boucle d'événements. Des demandes rapprochées sont fusionnées.",
    "image affichée": "L'image que montre l'écran : la dernière dessinée avant son rafraîchissement, dans un modèle d'écran idéal.",
    "rafraîchissement": "Le moment où l'écran reprend l'image à montrer, à sa fréquence : à 60 Hz, toutes les 16,7 ms. Sans dessin neuf, il remontre la même. Qt donne la fréquence par QScreen.refreshRate() ; le moteur ne la connaît pas.",
  };
}));
