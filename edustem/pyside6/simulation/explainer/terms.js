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
    "contrat": "La liste des membres qu'une classe doit offrir pour qu'un autre code s'en serve, comme dt, reset(), step() et frozen_state() pour une simulation.",
    "paramètre": "Une grandeur de la règle d'évolution, constante d'un pas à l'autre ; elle n'est pas dans l'état. Un réglage peut la changer entre deux pas.",
    "réglage": "Une méthode de la simulation qui change un paramètre : elle valide la valeur, puis l'applique, et son effet survit à la réinitialisation.",
    "graine": "Le nombre qui fixe la suite des tirages d'un générateur aléatoire : la même graine redonne les mêmes tirages.",
    // The words of the light method (method.js, plan_allegement, §3.5), and those of T-204.
    "sujet": "Ce que la simulation représente : un système, son état et la règle qui le fait évoluer.",
    "état": "Les grandeurs qui suffisent à prévoir la suite de l'évolution ; la simulation les modifie à chaque pas.",
    "moteur": "L'objet qui fait avancer la simulation dans son propre fil d'exécution et livre ses instantanés à l'interface : la classe QSimulationEngine.",
    "état figé": "Une copie de l'état, qui ne changera plus, rendue par frozen_state() ; l'interface la lit pendant que le moteur calcule la suite.",
    "instantané": "L'objet Snapshot que le moteur livre à l'interface : l'état figé, emballé avec l'horloge du moteur (le temps simulé, le nombre de pas).",
    "livraison": "Le passage d'un instantané du fil du moteur au fil de l'interface, par le signal snapshotReady. Elle ne suit pas chaque pas : au plus une toutes les 16 ms par défaut, et seulement après un pas neuf.",
    "fil": "Un fil d'exécution (thread) : une suite d'instructions exécutées une à la fois. Le moteur calcule dans son propre fil ; l'interface vit dans le sien.",
    "tic": "Le battement régulier du moteur, réglé par setTickPeriod() : à chaque tic, il fait les pas dus au temps réel écoulé. À la période 0, par défaut, il fait un seul pas par tic, au plus vite.",
    "bandeau": "La ligne d'état en haut du panneau : Stopped, Running, Lagging (en retard) ou Error.",
    "état de marche": "Où en est le moteur : arrêté (Stopped), en marche (Running) ou en erreur (Error) ; runState() le donne, runStateChanged l'annonce.",
    "classe de données": "Une classe qui porte surtout des valeurs, ses champs ; le décorateur @dataclass écrit pour elle le constructeur. Avec frozen=True, ses champs ne se modifient plus.",
    "invariant": "Une propriété qui reste vraie à chaque pas : une grandeur conservée, ou une borne jamais franchie.",
    "slot": "Fonction ou méthode branchée à un signal : elle s'exécute à chaque émission du signal.",
    // The words of the implementation pages (T-231, relectures 51 and 52).
    "générique": "Une classe qui reçoit un type entre crochets : Simulation[MyState] est une simulation dont l'état figé est un MyState. Les crochets servent au vérificateur de types ; Python les ignore à l'exécution.",
    "vérificateur de types": "Un outil qui lit le code sans l'exécuter et signale les erreurs de types et de noms, comme pyright ou mypy. Il s'installe à part, par pip ; il est facultatif.",
    "trace": "Le rapport d'une exception (traceback) : la suite des appels qui y ont mené, du plus ancien à la ligne fautive, puis le message.",
    "flux": "La façon dont l'interface obtient ses instantanés du moteur : tiré, par défaut, poussé ou synchrone.",
  };
}));
