# Ligne de commande (depuis new/sf3) :
#   python -m edustem.pyside6.learning_app.simulab

"""Application d'apprentissage interactif : Simulab et le moteur de simulation d'edustem.

Quatre chapitres : le moteur de simulation en un coup d'œil, sur une aiguille
des secondes ; le strict minimum, sur l'exemple des balles qui rebondissent ;
les notions avancées, sur l'exemple du trafic ; Simulab, l'application à
onglets du moteur, et la base de ses panneaux. Le lecteur a déjà lu
la page Simulab, déclarée comme lecture préalable : le guide l'ouvre dans
sa copie locale, distribuée avec le paquet du moteur, et cite la page en
ligne en second, comme la version la plus récente.

L'assemblage de la fenêtre est entièrement délégué à `QWalkthroughWindow`
(voir `common/q_walkthrough_app.py`) : ce fichier ne fait que déclarer son
introduction, son glossaire et ses chapitres, dans l'ordre, avec leurs
prérequis.
"""

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QImage

from ... import simulab as simulab_package
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ...simulab.widgets.q_simulation_panel import QSimulationPanel
from ..common.doc_urls import edustem_doc_url, edustem_page_url, edustem_site_root
from ..common.glossary import glossary_html
from ..common.image_assets import image_assets
from ..common.q_step_walkthrough import QImageCaption, diagramHtml
from ..common.q_walkthrough_app import QWalkthroughWindow, runWalkthroughApplication
from .topic_1_1_contract import QTopicContractTab
from .topic_1_2_engine import QTopicEngineTab
from .topic_1_3_panel import QTopicPanelTab
from .topic_2_1_balls import QTopicBallsTab
from .topic_2_2_view import QTopicViewTab
from .topic_2_3_window import QTopicWindowTab
from .topic_3_1_traffic import QTopicTrafficTab
from .topic_3_2_tests import QTopicTestsTab
from .topic_3_3_modify import QTopicModifyTab
from .topic_3_4_engine_config import QTopicEngineConfigTab
from .topic_3_5_measures import QTopicMeasuresTab
from .topic_3_6_errors import QTopicErrorsTab
from .topic_3_7_delivery import QTopicDeliveryTab
from .topic_4_1_simulab import QTopicSimulabTab
from .topic_4_2_minimal_panel import QTopicMinimalPanelTab
from .topic_4_3_complete_panel import QTopicCompletePanelTab
from .topic_4_4_throw_panel import QTopicThrowPanelTab
from .uml_diagrams import uml_diagram

# La bibliothèque du sujet, nommée par « Comment se servir du guide » et par le glossaire.
_Library = "la bibliothèque d'edustem"
# Les images d'illustration et leurs légendes : assets/images/simulab/images.json.
_Images = image_assets("simulab")

# La lecture préalable, hors des documentations de doc_urls : la page Simulab, la page interactive qui
# définit les notions du moteur, ouverte à son accueil. Sa version en ligne, publiée sur claude.ai, est
# la plus récente ; le guide la cite en second, après la copie locale (_simulabPageUrl).
_SimulabPageOnlineUrl = "https://claude.ai/artifact/BdHkwZQNE3c3PTN6W8zshL#accueil"


def _simulabPageUrl() -> str:
    """L'adresse de la copie locale de la page Simulab, ouverte à son accueil.

    La page accompagne le paquet du moteur, dans `simulab/explainer`, dans le
    dépôt comme dans le kit du projet 2. Elle s'ouvre telle quelle dans un
    navigateur, sans serveur.
    """
    path = Path(simulab_package.__file__).parent / "explainer" / "explainer.html"
    url = QUrl.fromLocalFile(str(path))
    url.setFragment("accueil")
    return url.toString(QUrl.ComponentFormattingOption.FullyEncoded)

# La page « Introduction » : des champs nommés, mis en forme par QWalkthroughWindow.
_IntroductionHook = (
    "Une aiguille qui suit la montre, des balles qui rebondissent, des voitures qui forment des "
    "bouchons : trois simulations, un même moteur. Ce guide vous apprend à brancher votre "
    "simulation au moteur de simulation d'edustem, à distribuer l'application, puis à l'ajouter à "
    "Simulab, l'application à onglets du moteur."
)
_IntroductionMotivation = (
    "Une simulation fait avancer un état pas à pas. Dans une application, ce calcul ne doit "
    "jamais geler l'interface. Le moteur de simulation d'edustem l'exécute dans son propre fil, "
    "la fait avancer à la cadence demandée et livre ses instantanés à l'interface. Il vient avec un "
    "panneau de commande prêt à l'emploi. On s'en sert pour toute évolution qu'on veut voir "
    "pendant qu'elle se calcule : un système physique, un modèle de trafic, une population."
)
_IntroductionAudience = (
    "Ce guide s'adresse à qui doit brancher une simulation au moteur, par exemple pour un projet. "
    "Il suppose que vous programmez en Python et que vous connaissez les bases de numpy, les "
    "widgets, les signaux et les slots de Qt, ainsi que les classes de la page « Prérequis »."
    "<br><br><b>Lecture préalable.</b> La "
    f'<a href="{_simulabPageUrl()}">page Simulab</a>, une page interactive distribuée avec la '
    "bibliothèque, définit "
    "les notions du moteur : l'état, le pas, le temps simulé, le tic, les deux fils, "
    "l'état figé, l'instantané, la livraison et ses flux, les états de marche du moteur. Ce guide "
    "ne les réexplique pas. "
    "Il rappelle chacune d'une phrase à son premier emploi, avec le même mot, puis passe à "
    "l'usage. Une lecture sommaire de cette page suffit. Le lien ouvre la copie locale, dans votre "
    f'navigateur ; la version la plus récente de la page est <a href="{_SimulabPageOnlineUrl}">en '
    "ligne</a>."
    "<br><br>Simulab est le nom du projet entier : le moteur, son panneau de commande, la page "
    "Simulab et l'application Simulab, l'application à onglets du chapitre 4."
)
_IntroductionOutcomes = [
    "écrire une simulation qui respecte le contrat du moteur, et la vérifier sans interface ;",
    "confier une simulation au moteur, le piloter et recevoir ses instantanés ;",
    "assembler une application complète, la simulation, sa vue, le panneau de commande et la "
    "fenêtre, puis la lancer hors du guide ;",
    "changer les paramètres d'une simulation pendant sa marche, choisir la configuration du "
    "moteur et sa livraison, mesurer sa charge ;",
    "tester une simulation, traiter ses erreurs et arrêter le moteur proprement ;",
    "écrire le panneau d'une simulation pour Simulab, ses exportations comprises, et le vérifier.",
]
_IntroductionFurtherReading = [
    f'<a href="{edustem_page_url("simulation_overview")}">La documentation du moteur de '
    "simulation</a>, avec ses exemples complets.",
]

# Les termes employés par l'application.
_Glossary = glossary_html(
    "le moteur de simulation d'edustem",
    [("La simulation", [
        ("simulation, contrat", "<code>Simulation</code>", "ce que vous écrivez : "
         "<code>dt</code>, <code>reset()</code>, <code>step()</code> et <code>frozenState()</code>, "
         "puis <code>finished</code> si la simulation a une fin ; le contrat est l'ensemble de ces "
         "membres, quatre obligatoires et un facultatif, de deux autres membres facultatifs, les "
         "paramètres déclarés et la configuration proposée au moteur, et de leurs règles (notions 1.1 "
         "et 2.1)"),
        ("état", "", "les grandeurs qui suffisent à décrire la simulation à un instant"),
        ("pas, pas de temps Δt", "<code>step()</code>, <code>dt</code>", "un pas avance l'état de "
         "Δt secondes de temps simulé"),
        ("temps simulé", "<code>Snapshot.time</code>", "le temps écoulé dans la simulation depuis "
         "la dernière réinitialisation"),
        ("paramètres", "<code>Simulation.parameters()</code>", "les valeurs qui définissent "
         "l'expérience, déclarées dans une classe de données figée ; ils survivent à "
         "<code>reset()</code>, et seul le moteur les change (notion 2.1)"),
        ("en direct, métadonnée <code>reset</code>", "<code>field(metadata={\"reset\": True})</code>, "
         "<code>needsReset()</code>", "un paramètre en direct agit au pas suivant ; un paramètre "
         "marqué <code>reset</code> fait réinitialiser la simulation (notions 2.1 et 3.3)"),
        ("réglage de la simulation", "<code>setRate()</code>", "une méthode d'une simulation sans "
         "paramètres déclarés, comme l'aiguille, appelée par <code>modify()</code> ; il survit à "
         "<code>reset()</code> (notion 1.1)"),
        ("état figé", "<code>frozenState()</code>", "la copie de l'état que rend la simulation, "
         "qu'on ne peut plus modifier (notion 1.1)"),
        ("instantané", "<code>Snapshot</code>", "ce que le moteur livre : l'état figé, l'horloge "
         "(le temps simulé, le nombre de pas) et les mesures du moteur (notion 1.2)"),
        ("copie figée", "<code>frozenCopy()</code>", "une copie en lecture seule d'un tableau "
         "numpy"),
        ("vérification du contrat", "<code>checkSimulation()</code>", "rend la liste des règles "
         "du contrat qu'une simulation enfreint"),
        ("aiguille des secondes", "<code>ClockHand</code>", "la simulation de l'exemple du chapitre "
         "1, la plus petite qui soit, publiée avec la bibliothèque (notion 1.1)"),
    ]),
     ("Le moteur", [
        ("moteur", "<code>QSimulationEngine</code>", "exécute la simulation dans son propre fil et "
         "livre ses instantanés à l'interface (notion 1.2)"),
        ("fil d'exécution ; fil du moteur, fil de l'interface", "", "une suite d'instructions qui "
         "s'exécute en même temps que les autres fils du programme ; le fil où s'exécute la "
         "simulation ; celui où vivent les widgets"),
        ("horloge du moteur", "<code>Snapshot.time</code>, <code>Snapshot.stepCount</code>", "le "
         "temps simulé et le nombre de pas, que porte chaque instantané, et non l'heure réelle ; "
         "<code>reset()</code> la remet à zéro (notion 1.2)"),
        ("tic, période du tic", "<code>setTickPeriod()</code>", "le réveil régulier du moteur ; à "
         "chaque tic, il calcule les pas que demande le temps réel écoulé depuis le précédent"),
        ("vitesse", "<code>setSpeed()</code>", "les secondes simulées par seconde réelle"),
        ("configuration du moteur", "<code>EngineConfig</code>, <code>config()</code>, "
         "<code>setConfig()</code>", "la cadence du moteur et sa livraison, sans toucher à la "
         "simulation : vitesse, période du tic, période et flux de livraison ; son défaut vient de "
         "la configuration que propose la simulation, <code>engineConfig()</code> (notion 1.2)"),
        ("changer les paramètres", "<code>changeParameters()</code>, <code>setParameters()</code>",
         "le moteur valide les nouveaux paramètres pendant l'appel, puis les applique entre deux "
         "tics, dans son fil (notions 2.3 et 3.3)"),
        ("publier", "", "dans le fil du moteur : copier l'état par <code>frozenState()</code>, "
         "ranger l'état figé dans un instantané neuf et le déposer, prêt à partir (notion 1.2)"),
        ("livraison, période de livraison", "<code>snapshotReady</code>, "
         "<code>setDeliveryPeriod()</code>", "dans le fil de l'interface : l'émission du signal qui "
         "remet un instantané publié aux slots branchés ; et sa cadence"),
        ("flux poussé, tiré, synchrone", "<code>QSimulationEngine.DeliveryPolicy</code>", "qui "
         "déclenche la copie de l'état : chaque tic, l'interface, ou chaque pas avec l'attente de "
         "l'accusé de réception"),
        ("commandes", "<code>start()</code>, <code>pause()</code>…", "les demandes faites au "
         "moteur, exécutées dans son fil, dans l'ordre d'envoi ; le panneau de commande les envoie, "
         "un panneau de Simulab aussi (notion 4.1)"),
        ("modification", "<code>modify()</code>", "une fonction exécutée par le fil du moteur, "
         "entre deux tics, jamais au milieu d'un pas, pour une action qui n'est pas un paramètre ; "
         "avec <code>reset=True</code>, suivie de la réinitialisation, dans la même commande "
         "(notions 1.2 et 3.3)"),
        ("état de marche : Arrêté, En marche, Erreur", "<code>QSimulationEngine.RunState</code>",
         "dit si les tics du moteur tournent, annoncé par <code>runStateChanged</code> ; une pause "
         "ramène à Arrêté, sans arrêter le fil du moteur, comme la fin d'une simulation (notion 1.2)"),
        ("fin d'une simulation", "<code>Simulation.finished</code>, <code>simulationFinished</code>, "
         "<code>isFinished()</code>", "la simulation rend <code>finished</code> vraie au pas de sa fin ; "
         "le moteur s'arrête à ce pas, l'annonce, et ignore <code>start()</code>, "
         "<code>togglePause()</code> et <code>stepOnce()</code> jusqu'à une réinitialisation (notions "
         "1.1, 1.2, 4.1 et 4.4)"),
        ("retard", "<code>Snapshot.lagging</code>, <code>droppedTime()</code>", "le moteur n'a pas pu "
         "calculer tous les pas dus ; <code>droppedTime()</code> cumule le temps simulé de ces pas "
         "depuis la réinitialisation"),
        ("charge", "<code>computeLoad</code>, <code>copyLoad</code>, <code>deliveryLoad()</code>",
         "la part du temps d'un fil "
         "passée à travailler : calculer et copier, dans le fil du moteur ; recevoir les "
         "instantanés, dessiner et tout le reste, dans le fil de l'interface ; la barre <b>Load</b> "
         "du panneau en montre les cinq parts"),
        ("arrêt", "<code>shutdown()</code>", "l'arrêt définitif du moteur et de son fil"),
        ("mode sans fil", "<code>threaded=False</code>", "la simulation reste dans le fil de "
         "l'interface, pour le débogage"),
    ]),
     ("Le panneau et les exemples", [
        ("panneau de commande", "<code>QSimulationControlPanel</code>", "pilote un moteur et "
         "montre son état de marche, sa configuration et ses mesures (notion 1.3)"),
        ("vue", "<code>QSimulationView</code>", "la base des vues : elle garde le dernier "
         "instantané reçu, demande un dessin et mesure chaque image ; une vue dérivée fournit "
         "son dessin, <code>paintState()</code> (notion 2.2)"),
        ("l'exemple des balles", "<code>BouncingBalls</code>", "des balles qui rebondissent dans "
         "une boîte (chapitre 2)"),
        ("l'exemple du trafic", "<code>Traffic</code>", "des voitures sur une route circulaire "
         "(chapitre 3)"),
    ]),
     ("Simulab", [
        ("Simulab, l'application Simulab", "<code>QSimulabWindow</code>", "l'application à onglets du "
         "moteur : une fenêtre, une simulation par onglet, un seul panneau de commande, branché sur "
         "l'onglet courant (notion 4.1) ; Simulab est aussi le nom du projet entier, moteur compris"),
        ("la page Simulab", "", "la page interactive qui explique le moteur, distribuée avec la "
         "bibliothèque : la lecture préalable de ce guide (Introduction)"),
        ("panneau de Simulab, base des panneaux", "<code>QSimulationPanel</code>", "un onglet : une "
         "simulation, son moteur et son interface ; chaque panneau dérive de cette classe abstraite, la seule "
         "que la fenêtre connaisse (notion 4.1)"),
        ("méthode abstraite, redéfinissable, fournie", "<code>@abstractmethod</code>, un corps par défaut, "
         "<code>@final</code>", "ce qu'un panneau doit, peut, ne doit pas redéfinir (notion 4.1)"),
        ("polymorphisme", "", "un appel écrit pour la base exécute la redéfinition de la classe réelle de "
         "l'objet : la fenêtre appelle, chaque panneau répond à sa façon (notion 4.1)"),
        ("en-tête", "<code>summary()</code>, <i>Details…</i>", "le bandeau qu'ajoute Simulab au-dessus d'un "
         "panneau : son sommaire et le bouton qui ouvre sa description (notion 4.1)"),
        ("règle du grisage", "<code>updateSettings()</code>", "un réglage qui réinitialise la simulation n'est "
         "actif qu'à l'arrêt ; en erreur, tous les réglages sont grisés (notion 4.1)"),
        ("table, champ", "<code>dict[str, np.ndarray]</code>", "un dictionnaire de tableaux à une dimension de "
         "même longueur ; un champ est une de ses clés et son tableau, une colonne du fichier CSV "
         "(notion 4.1)"),
        ("panneau minimal, panneau complet", "", "le panneau qui ne redéfinit que les méthodes abstraites, "
         "ses exportations rendant <code>None</code> (notion 4.2) ; celui dont chaque exportation rend une "
         "valeur (notion 4.3)"),
        ("vérification d'un panneau", "<code>checkPanel()</code>", "rend la liste des règles de la base "
         "qu'un panneau enfreint (notion 4.2)"),
        ("infobulle d'un panneau", "<code>panelToolTip()</code>", "le texte riche, de largeur bornée, que "
         "montre un widget du panneau au survol : un titre, une phrase, puis les bornes, le défaut et le pas "
         "lus du widget ; <code>checkPanel()</code> refuse une infobulle en texte brut ou sans ses bornes "
         "(notion 4.2)"),
        ("test d'un panneau", "<code>PanelTestCase</code>, <code>assertFollowsContract()</code>", "la base "
         "des tests d'un panneau : elle crée l'application Qt, arrête les panneaux confiés à "
         "<code>track()</code> après chaque test, et fait échouer le test sur les règles que "
         "<code>checkPanel()</code> trouve enfreintes (notion 4.2)"),
    ])],
    [
        ("lecture", "<code>self.readout</code>", "le texte, d'une ou de plusieurs lignes, sous la "
         "zone de contenu, rempli par <code>setText()</code> (notion 1.1)"),
    ],
    ["widget, fenêtre", "parent, enfant", "signal, slot", "accesseur, mutateur", "contrôle",
     "liste déroulante", "bouton", "boîte numérique", "sélecteur numérique"],
    [
        ("boucle d'événements", "<code>exec()</code>", "traite un à un les événements d'un fil : "
         "clics, demandes de dessin, signaux reçus d'un autre fil"),
        ("journal", "<code>QTextEdit</code>", "une zone de texte en lecture seule, où s'ajoute une "
         "ligne à chaque signal reçu (notion 1.2)"),
    ],
    library=_Library,
)

# Objectifs de chaque chapitre, sans aucun détail technique.
_Chapter1Introduction = (
    "Ce chapitre fait le tour du moteur de simulation, sur la plus petite simulation possible : "
    "une aiguille des secondes. Trois éléments le composent, et chacun fournit quelque chose. La "
    "<b>simulation</b>, que vous écrivez, fournit au moteur ce que demande un <b>contrat</b>. Le "
    "<b>moteur</b> fournit à l'interface : il exécute la simulation dans son propre fil et livre "
    "ses <b>instantanés</b>. Le <b>panneau de commande</b> fournit des commandes et des mesures : "
    "il pilote le moteur et montre ce qu'il fait. Le chapitre présente chaque élément, son rôle et le moment où il sert, "
    "sans entrer dans les choix : les chapitres suivants s'en chargent. L'objectif est de savoir "
    "à quoi sert chaque pièce avant de les assembler."
)
_Chapter2Introduction = (
    "Ce chapitre lit une application complète construite sur le moteur, puis en tire la version minimale : des balles "
    "qui rebondissent dans une boîte. Elle tient en trois classes et une fonction de lancement. "
    "La simulation fait tomber et rebondir les balles. La vue dessine le dernier instantané reçu. "
    "La fenêtre réunit le moteur, la vue et le panneau de commande. Le chapitre assemble ces "
    "pièces une à une, change un paramètre depuis l'interface, puis la lance hors du guide. "
    "L'objectif est de savoir écrire et lancer une application minimale, mais complète et "
    "correcte."
)
_Chapter3Introduction = (
    "Ce chapitre lit un second exemple : des voitures sur une route circulaire, où des bouchons "
    "naissent sans cause. Il va au-delà du strict minimum. Il teste la simulation, change ses "
    "paramètres pendant qu'elle tourne, choisit la configuration du moteur et sa livraison, mesure sa charge, traite ses "
    "erreurs, puis arrête le moteur et distribue l'application. L'objectif est de savoir faire les "
    "choix d'une application qu'on distribue, et de reconnaître une panne à son symptôme."
)
_Chapter4Introduction = (
    "Ce chapitre présente Simulab, l'application à onglets du moteur : une fenêtre qui réunit "
    "plusieurs simulations, une par onglet. Pour le projet 2, c'est le tableau d'intégration : un "
    "tableau de bord où les simulations des équipes se réunissent, côte à côte. La fenêtre "
    "fournit ce qui est commun : les menus, le panneau de commande, la barre d'état, les exportations. "
    "Chaque onglet est un panneau, écrit pour sa simulation. Le chapitre présente la base de ces "
    "panneaux en entier, puis écrit le panneau des balles en deux temps : l'essentiel pour que "
    "Simulab l'accueille, puis un panneau complet, qui exporte son état, son énergie au fil du "
    "temps, une image, et a une option d'affichage ; la base lui fournit ses paramètres. Il finit par un "
    "panneau qui lance lui-même sa simulation, un tir "
    "qui a une fin, et qui réagit à cette fin. L'objectif est de savoir écrire le panneau de sa propre "
    "simulation, et de "
    "comprendre comment une fenêtre qui ne connaît aucun panneau les fait tous fonctionner."
)


def _chapter1Synthesis() -> str:
    """La synthèse du chapitre 1, avec l'UML complet : construite avec la fenêtre, pour suivre le thème."""
    return _Chapter1Synthesis.format(
        overview=diagramHtml(uml_diagram("synthesis-overview")),
        contract=diagramHtml(uml_diagram("synthesis-contract")),
        engine=diagramHtml(uml_diagram("synthesis-engine")),
        panel=diagramHtml(uml_diagram("synthesis-panel")),
    )


# Synthèse de chaque chapitre (skill, §6) : chaque notion en une ou deux phrases, du recul, une ouverture.
# Celle du chapitre 1 garde quatre champs, {overview}, {contract}, {engine} et {panel}, remplis par
# _chapter1Synthesis().
_Chapter1Synthesis = (
    "<ul>"
    "<li><b>1.1</b> Une simulation implémente le contrat <code>Simulation</code> : "
    "<code>dt</code>, <code>reset()</code>, <code>step()</code> et <code>frozenState()</code>, puis, "
    "si elle a une fin, la propriété facultative <code>finished</code>. Deux autres membres "
    "facultatifs se présentent là où ils servent : les paramètres déclarés et la configuration "
    "proposée au moteur. Son "
    "état figé, que rend <code>frozenState()</code>, est une classe de données figée ; ses tableaux "
    "passent par la fonction "
    "<code>frozenCopy()</code>, et la fonction <code>checkSimulation()</code> la vérifie sans moteur "
    "ni interface.</li>"
    "<li><b>1.2</b> Le moteur, <code>QSimulationEngine</code>, possède la simulation et l'exécute "
    "dans son fil. Il range l'état figé de la simulation dans un instantané, qu'il livre par "
    "<code>snapshotReady</code>. Il annonce son état de marche par <code>runStateChanged</code>, "
    "obéit à ses commandes et à sa configuration, <code>config()</code> et <code>setConfig()</code>, "
    "dont le défaut vient de la simulation, et transmet les "
    "modifications par <code>modify()</code>. Il s'arrête de lui-même au pas qui finit une "
    "simulation, et seule une réinitialisation en sort.</li>"
    "<li><b>1.3</b> Le panneau de commande, <code>QSimulationControlPanel</code>, pilote le moteur "
    "qu'on lui branche par <code>setEngine()</code>. Son contenu, les réglages de la configuration "
    "qu'il offre et sa présentation se choisissent ; <b>Restore defaults</b> rend au moteur son "
    "défaut.</li>"
    "</ul>"
    "La carte du moteur de simulation tient en un tableau :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Élément</th><th>Rôle</th><th>Fil</th><th>Moment</th></tr>"
    "<tr><td><code>Simulation</code>, que vous écrivez</td><td>fait avancer l'état</td><td>le fil "
    "du moteur</td><td>à chaque pas, réinitialisation, état figé ou modification</td></tr>"
    "<tr><td><code>frozenCopy()</code></td><td>copie un tableau en lecture seule</td><td>le fil "
    "du moteur</td><td>dans <code>frozenState()</code></td></tr>"
    "<tr><td><code>checkSimulation()</code></td><td>vérifie le contrat</td><td>celui de "
    "l'appelant, sans moteur</td><td>avant de confier la simulation au moteur, et dans ses "
    "tests</td></tr>"
    "<tr><td><code>Snapshot</code></td><td>porte l'état figé, l'horloge et les mesures</td><td>créé "
    "dans le fil du moteur, lu dans celui de l'interface</td><td>créé à chaque publication, reçu à chaque livraison</td></tr>"
    "<tr><td><code>QSimulationEngine</code></td><td>exécute, livre, obéit aux commandes</td><td>vit "
    "dans le fil de l'interface, calcule dans le sien</td><td>de sa construction à son arrêt "
    "définitif</td></tr>"
    "<tr><td><code>QSimulationControlPanel</code></td><td>pilote un moteur et montre ce qu'il "
    "fait</td><td>le fil de l'interface</td><td>dès son branchement</td></tr>"
    "</table>"
    "<br><br>Les diagrammes de la notion 1.2 ne gardaient que les membres du moteur que les chapitres 1 "
    "et 2 emploient. Les autres, et la notion qui les présente :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Membres</th><th>Rôle</th><th>Notion</th></tr>"
    "<tr><td><code>deliveryPolicy()</code>, <code>setDeliveryPolicy()</code>, "
    "<code>configChanged</code></td><td>choisir le flux, être prévenu d'un changement de la "
    "configuration</td><td>3.4</td></tr>"
    "<tr><td><code>tickOnce()</code></td><td>calculer un tic, moteur arrêté</td><td>1.3</td></tr>"
    "<tr><td><code>parameters()</code>, <code>changeParameters()</code>, <code>setParameters()</code>, "
    "<code>parametersChanged</code>, <code>defaultParameters()</code>, "
    "<code>restoreDefaultParameters()</code>, <code>restoreDefaults()</code></td><td>changer les paramètres "
    "de la simulation, être prévenu de leur changement, revenir aux défauts</td><td>2.3, "
    "3.3</td></tr>"
    "<tr><td><code>deliveryRate()</code>, <code>deliveryLoad()</code>, <code>droppedTime()</code></td>"
    "<td>mesurer la livraison, du côté de l'interface, et le temps simulé que le moteur n'a pas pu "
    "calculer</td><td>3.5</td></tr>"
    "<tr><td><code>errorOccurred</code>, <code>errorMessage()</code></td><td>recevoir et relire la "
    "trace d'une erreur de la simulation</td><td>3.6</td></tr>"
    "<tr><td><code>shutDownChanged</code>, <code>isShutDown()</code></td><td>être prévenu de l'arrêt "
    "définitif, le constater</td><td>3.7</td></tr>"
    "<tr><td><code>simulationFinished</code>, <code>isFinished()</code></td><td>être prévenu de la fin "
    "d'une simulation, la constater</td><td>4.1 et 4.4</td></tr>"
    "</table>"
    "<br><br><b>Les éléments du chapitre.</b> Le graphique suivant réunit chaque élément présenté, une "
    "colonne par partie. La couleur désigne la partie, et la légende, sous le graphique, la nomme. "
    "Il se lit en quatre blocs, de haut en bas. D'abord les classes fondamentales : la classe "
    "principale de chaque partie du moteur, sous la classe de Qt ou de Python dont elle dérive, en "
    "pointillé. "
    "<code>Snapshot</code> n'a rien au-dessus d'elle. Puis les énumérations imbriquées, chacune sous "
    "la classe qui la déclare. Puis les fonctions utilitaires, une boîte par module. Enfin les "
    "classes de l'exemple. <code>Snapshot</code> et les deux états figés de l'exemple portent "
    "<code>«dataclass»</code> au-dessus de leur nom et <code>{{frozen=True}}</code> sous lui : chacun "
    "est une classe de données de Python, déclarée par <code>@dataclass(frozen=True)</code>, dont les "
    "champs ne se réaffectent plus après la création (notions 1.1 et 1.2). C'est le seul décorateur que "
    "montrent les diagrammes. Les relations "
    "sont dans les trois diagrammes qui suivent.<br><br>{overview}"
    "<b>L'interface publique, en UML.</b> Les trois diagrammes suivants montrent les membres "
    "publics des classes du chapitre, avec les notations présentées en 1.1 et 1.2, et deux de plus. "
    "La marque <code>#</code> désigne un membre protégé : réservé à la classe et à ses classes "
    "dérivées (notion 2.2). La marque <code>/</code> devant un attribut le dit dérivé : calculé à "
    "partir des autres, comme la flèche <code>arrow</code> de l'aiguille. Les redéfinitions de "
    "méthodes de Qt du panneau manquent, dites plus bas. Chaque élément y paraît dans le "
    "cadre de son module : ses classes, ses énumérations et la boîte <code>«utility»</code> de ses "
    "fonctions. Un module est un fichier <code>.py</code> ; un paquet est un dossier de modules. "
    "Les cadres s'emboîtent comme le chemin d'un import. Le cadre extérieur porte le chemin du "
    "paquet du moteur, <code>edustem.pyside6.simulab</code>. Il contient "
    "<code>core</code>, <code>widgets</code> ou <code>examples</code>, puis le module. L'exemple de "
    "l'aiguille a un paquet de plus, <code>clock_hand</code>, qui contient le module du même nom. "
    "Le nom d'un cadre est dans son onglet, en haut à gauche. Une énumération imbriquée s'atteint "
    "par sa classe, comme <code>QSimulationEngine.RunState</code>, et non par son module. Une "
    "classe de Qt, de Python ou d'un autre paquet d'edustem reste hors des cadres, en pointillé. "
    "D'abord le module du contrat. À droite, le contrat, sous <code>ABC</code> ; à gauche, "
    "l'instantané, la configuration du moteur (<code>EngineConfig</code>, notion 1.2) et "
    "l'énumération de ses flux (<code>DeliveryPolicy</code>, notion 3.4). Sous les deux colonnes, "
    "les fonctions du module, dont <code>periodForRate()</code> (notion 2.1), puis la "
    "vérification. Enfin les simulations de l'exemple :<br><br>{contract}"
    "Le moteur et son énumération imbriquée, <code>RunState</code>, l'état de marche (notion "
    "1.2). Le tableau plus haut dit où se présentent les membres que la notion 1.2 n'a pas "
    "montrés :<br><br>{engine}"
    "Le panneau, ses énumérations et <code>QSimulationView</code>, la classe dont dérive toute vue, "
    "présentée au chapitre 2 (notion 2.2). Les redéfinitions de méthodes de Qt du panneau, comme "
    "<code>sizeHint()</code>, sont omises : Qt les appelle, le programme ne les appelle pas. Celle de "
    "<code>QSimulationView</code>, <code>paintEvent()</code>, reste : c'est elle qui appelle "
    "<code>paintState()</code>, le dessin que fournit toute vue dérivée (notion 2.2)."
    "<br><br>Deux paquets d'edustem portent le nom <code>widgets</code>. Le cadre "
    "<code>widgets</code> est celui du moteur, <code>edustem.pyside6.simulab.widgets</code> : "
    "il réunit la vue et le panneau. L'autre, <code>edustem.pyside6.widgets</code>, est hors du "
    "moteur : il réunit les widgets généraux d'edustem, dont la classe mère de "
    "<code>QSimulationView</code>, présentée en 2.2. Malgré son nom en Q, cette classe mère est "
    "d'edustem, et non de Qt : son module le dit. Sa boîte reste donc hors des cadres, en "
    "pointillé, avec sa flèche d'héritage vers <code>QWidget</code> :<br><br>"
    "{panel}"
    "Le guide ne présente qu'une partie du panneau. Le tableau suivant dit où, et renvoie le reste "
    "à sa documentation :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Membres</th><th>Rôle</th><th>Où</th></tr>"
    "<tr><td><code>engine()</code>, <code>setEngine()</code> ; <code>Block</code>, <code>Detail</code>, "
    "<code>Setting</code>, <code>CompactGroup</code> et leurs mutateurs ; <code>detail()</code>, "
    "<code>setOrientation()</code>, <code>isCompact()</code>, <code>setCompact()</code></td>"
    "<td>brancher le moteur, choisir le contenu et la présentation</td><td>notion 1.3</td></tr>"
    "<tr><td><code>view()</code>, <code>setView()</code>, <code>countFrame()</code></td><td>relire "
    "la vue, compter ses images</td><td>notion 2.3</td></tr>"
    "<tr><td><code>refreshRate()</code></td><td>lire la fréquence de rafraîchissement de "
    "l'écran</td><td>notion 3.4</td></tr>"
    "<tr><td><code>SpeedEditor</code>, <code>ColorRole</code>, <code>ZoneStyle</code>, leurs "
    "accesseurs et leurs mutateurs, <code>speedEditorChanged</code> ; les autres accesseurs, le "
    "seuil de charge, <code>setRefreshRate()</code>, les constantes, les commandes et les slots "
    "de réception</td><td>choisir l'éditeur de la vitesse, les couleurs et le style des zones ; "
    "relire un réglage ; ce que le panneau fait de lui-même</td><td>la documentation du panneau, "
    "hors du guide</td></tr>"
    "</table>"
    "<br><br>"
    "Une frontière traverse le moteur de simulation. La simulation ne connaît ni Qt ni le moteur : elle se "
    "teste seule, comme en 1.1. L'interface n'appelle jamais la simulation : elle lit des "
    "instantanés et demande des modifications. Le moteur se tient sur la frontière, et le panneau "
    "ne connaît que lui. Chaque pièce se remplace donc sans toucher aux autres : une autre "
    "simulation dans le même moteur, un autre panneau sur le même moteur."
    "<br><br>Le chapitre a présenté chaque pièce sans faire de choix : le tic, la livraison et le "
    "flux sont restés près de leurs défauts. Le chapitre 2 les règle pour une vraie application, "
    "et le chapitre 3 apprend à les choisir."
    "<br><br>Pour aller plus loin, la "
    f'<a href="{edustem_doc_url(QSimulationControlPanel)}">documentation du panneau</a> présente ce '
    "que le guide laisse de côté (dernière ligne du tableau du panneau). Ses couleurs se "
    "changent rôle par rôle (<code>ColorRole</code>, <code>setColor()</code>), comme une palette "
    "de Qt ; la vitesse se règle par l'un de trois éditeurs (<code>SpeedEditor</code>)."
)


def _chapter1SynthesisImagePath() -> Path:
    """L'image de la synthèse du chapitre 1 : une capture du site d'edustem, absente tant qu'il n'est pas construit.

    L'UML du chapitre est dans le texte de la synthèse (`_chapter1Synthesis`).
    """
    return edustem_site_root() / "_images" / "qsimulationcontrolpanel_balls.png"


_Chapter1SynthesisCaption = QImageCaption(
    "Le panneau de commande, branché sur un moteur en marche",
    "edustem",
    "Documentation de la bibliothèque d'edustem, capture d'un exemple",
    "La simulation est celle des balles qui rebondissent, l'exemple du chapitre 2.",
)
def _chapter2Synthesis() -> str:
    """La synthèse du chapitre 2, avec sa carte et l'UML de l'exemple : construite avec la fenêtre, pour suivre le thème."""
    return _Chapter2Synthesis.format(
        overview=diagramHtml(uml_diagram("synthesis-chapter2-overview")),
        example=diagramHtml(uml_diagram("synthesis-chapter2-example")),
    )


# Deux champs, {overview} et {example}, remplis par _chapter2Synthesis().
_Chapter2Synthesis = (
    "<ul>"
    "<li><b>2.1</b> La classe <code>BouncingBalls</code> implémente le contrat pour des balles qui tombent "
    "et rebondissent. Son état figé, <code>BouncingBallsState</code>, porte des tableaux copiés par "
    "<code>frozenCopy()</code>. Son pas traite toutes les balles d'un coup, par des masques "
    "booléens. Ses paramètres sont déclarés dans <code>BouncingBallsParameters</code>, une classe de données "
    "figée : un champ marqué <code>reset</code> recrée l'état, un champ en direct agit au pas "
    "suivant. Elle propose au moteur un tic de 125 Hz, par <code>engineConfig()</code>, et "
    "<code>checkSimulation()</code> la vérifie avant tout moteur.</li>"
    "<li><b>2.2</b> La base des vues, <code>QSimulationView</code>, garde le dernier instantané reçu "
    "par son slot <code>showSnapshot()</code>, demande un dessin, puis mesure chaque image dans "
    "<code>paintEvent()</code>. La vue des balles, <code>QBouncingBallsView</code>, en dérive et "
    "fournit le dessin, <code>paintState()</code>. Elle dessine en mètres : la méthode protégée "
    "<code>_fitInView()</code> de la base règle le peintre, qui passe des mètres de la simulation "
    "aux pixels, et l'échelle, en pixels par mètre, s'annonce par un signal. La vue se branche sur <code>snapshotReady</code>, en "
    "rattrapant au besoin <code>lastSnapshot()</code> ; en annexe, elle se vérifie sans moteur, avec "
    "un instantané construit dans le code.</li>"
    "<li><b>2.3</b> La fenêtre, <code>QBouncingBallsWindow</code>, réunit le moteur, la vue et le "
    "panneau de commande. Le panneau compte les images de la vue, reçue par <code>setView()</code>, "
    "et le tic suit la montre : le moteur prend celui que propose la simulation, dont "
    "<code>periodForRate()</code> calcule la période ; <code>setTickPeriod()</code> le changerait. "
    "Un paramètre se change par le moteur, <code>changeParameters()</code>, qui "
    "réinitialise si le champ recrée l'état. La fenêtre arrête son moteur dans "
    "<code>closeEvent()</code>. Sa barre d'état lit ses mesures dans le dernier instantané, sur un "
    "minuteur, et les écrit dans des étiquettes de taille fixe. "
    "Réduite au minimum, sans menus ni barre d'état, elle tient en une "
    "trentaine de lignes, à recopier. La fonction <code>main()</code> crée l'application Qt avant la fenêtre, "
    "et <code>python -m</code> lance le paquet hors du guide.</li>"
    "</ul>"
    "Le chapitre se résume en une liste de contrôle. Une application minimale sur le moteur, "
    "correcte, la remplit en entier :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Pièce</th><th>Ce qu'elle doit faire</th></tr>"
    "<tr><td>la simulation</td><td>respecter le contrat, et le vérifier : "
    "<code>checkSimulation()</code> rend une liste vide, changements compris</td></tr>"
    "<tr><td>les paramètres</td><td>une classe de données figée, un défaut par champ, "
    "<code>__post_init__()</code> qui valide ; la métadonnée <code>reset</code> sur un champ qui "
    "recrée l'état ; aucune copie dans la simulation</td></tr>"
    "<tr><td>l'état figé</td><td>être une classe de données figée, rendue par "
    "<code>frozenState()</code>, ses tableaux passés par <code>frozenCopy()</code> ; ce qui "
    "s'en déduit se calcule dans l'interface</td></tr>"
    "<tr><td>la vue</td><td>dériver de <code>QSimulationView</code> et fournir au moins "
    "<code>paintState()</code> ; ne jamais lire la simulation ; dessiner dans les unités de la "
    "simulation, par une transformation du peintre</td></tr>"
    "<tr><td>les branchements</td><td>se faire dans la méthode qui construit le moteur ; un "
    "branchement tardif lit <code>lastSnapshot()</code></td></tr>"
    "<tr><td>le panneau</td><td>recevoir le moteur, puis la vue par <code>setView()</code></td></tr>"
    "<tr><td>la configuration</td><td>un tic en temps réel, proposé par "
    "<code>engineConfig()</code> ; la livraison garde son défaut, 16 ms</td></tr>"
    "<tr><td>un paramètre changé</td><td>passer par <code>changeParameters()</code> du "
    "moteur</td></tr>"
    "<tr><td>une mesure affichée, s'il y en a</td><td>se lire dans <code>lastSnapshot()</code> sur "
    "un minuteur, quelques fois par seconde, et s'écrire dans une étiquette de taille fixe</td></tr>"
    "<tr><td>la fenêtre</td><td>arrêter le moteur dans <code>closeEvent()</code></td></tr>"
    "<tr><td>le programme</td><td>créer l'application Qt avant la fenêtre et son moteur</td></tr>"
    "</table>"
    "<br><br>Le bloc d'imports de la bibliothèque tient en deux instructions : "
    "<code>edustem.pyside6.simulab.core</code> pour le contrat et le moteur, "
    "<code>edustem.pyside6.simulab.widgets</code> pour la base des vues et le panneau. "
    "L'étiquette de taille fixe s'importe de son propre module (notion 2.3)."
    "<br><br><b>Les éléments du chapitre.</b> Le graphique suivant réunit les éléments dont le "
    "chapitre se sert : une boîte par classe, et une boîte <code>«utility»</code> pour les "
    "fonctions d'un module. Il les range en six parties, une par couleur, que la légende, sous le "
    "graphique, nomme. Une partie peut compter plusieurs boîtes : le contrat a sa classe et ses "
    "fonctions, le moteur aussi. Les six parties se groupent en trois colonnes. La première, une "
    "pile de six boîtes, réunit les trois parties présentées au chapitre 1 : le contrat, avec sa "
    "vérification et la fonction <code>periodForRate()</code> (notion 2.1), l'instantané, et le "
    "moteur, avec sa configuration, <code>EngineConfig</code> (notion 1.2). La "
    "deuxième réunit les deux widgets de la bibliothèque, une partie chacun : la vue et le "
    "panneau. La troisième porte la dernière partie, le code de l'exemple, en cinq boîtes : la "
    "simulation, ses paramètres, <code>BouncingBallsParameters</code>, son état figé, sa vue et sa "
    "fenêtre. Son état figé et ses paramètres portent <code>«dataclass»</code> au-dessus de leur "
    "nom et <code>{{frozen=True}}</code> sous lui, comme <code>Snapshot</code> : des classes de "
    "données de Python, dont les champs ne se réaffectent plus après la création.<br><br>{overview}"
    "<b>L'exemple, en UML.</b> Les classes de l'exemple et leurs relations, réduites à leur nom : "
    "leurs membres sont dans les étapes. Deux classes génériques de la bibliothèque y reçoivent "
    "le type de l'état figé des balles pour paramètre. L'héritage du contrat lie aussi son second "
    "paramètre de type : <code>S = BouncingBallsState, P = BouncingBallsParameters</code>. Un "
    "losange plein marque une composition : la "
    "classe de son côté possède l'autre. Elle la crée et la garde, seule ; l'autre disparaît avec elle. "
    "La fenêtre possède ainsi la vue, le moteur et le panneau, dans ses attributs privés. Le moteur "
    "possède la simulation et l'exécute. Le panneau garde le moteur et la vue qu'on lui passe, sans "
    "les posséder : deux associations, en trait plein à flèche ouverte (notion 1.2). La fenêtre lit "
    "l'état figé du dernier instantané pour sa barre d'état, sans le garder : une dépendance, en "
    "pointillé. Les nombres aux extrémités sont les multiplicités : <code>1</code>, exactement un ; "
    "<code>0..1</code>, aucun ou un. Le nom près d'une extrémité est le rôle : l'attribut qui la "
    "désigne, <code>-</code> pour privé.<br><br>{example}"
    "Les trois pièces de l'application ne se connaissent presque pas. La simulation ignore Qt, et "
    "se teste seule. La vue ignore la simulation : elle ne lit que des instantanés. La fenêtre ne "
    "calcule rien de la simulation : elle branche et demande. Une autre simulation demande donc une "
    "autre vue, dérivée de la même base, et quelques lignes de fenêtre, sans toucher au moteur ni "
    "au panneau."
    "<br><br>Ce minimum s'en remet aux défauts pour certains choix. La livraison garde son flux "
    "et sa période par défaut, 16 ms (notion 3.4). L'arrêt du moteur est écrit dans <code>closeEvent()</code>, sans "
    "se demander quand l'arrêt automatique suffirait. Les mesures du panneau sont lues, sans être "
    "interprétées. Le chapitre 3 apprend à faire ces choix, sur une simulation plus exigeante."
)
def _chapter3Synthesis() -> str:
    """La synthèse du chapitre 3, avec l'UML de l'exemple : construite avec la fenêtre, pour suivre le thème."""
    return _Chapter3Synthesis.format(example=diagramHtml(uml_diagram("synthesis-chapter3-example")))


# Un champ, {example}, rempli par _chapter3Synthesis().
_Chapter3Synthesis = (
    "<ul>"
    "<li><b>3.1</b> La classe <code>Traffic</code> reprend le patron des balles et y ajoute un hasard rejoué, "
    "par un générateur recréé dans <code>reset()</code>, un historique circulaire dans l'état figé, "
    "et un pas vectorisé dont les règles tiennent dans <code>nextSpeeds()</code>. Sa vue, "
    "<code>QTrafficView</code>, dérive de <code>QSimulationView</code> et ne fournit que son "
    "dessin.</li>"
    "<li><b>3.2</b> Un <code>unittest.TestCase</code> vérifie la simulation sans moteur : le contrat "
    "par <code>checkSimulation()</code>, des invariants, un cas connu, une valeur refusée, et la "
    "trajectoire rejouée après <code>reset()</code>, que <code>checkSimulation()</code> ne voit "
    "pas. Un moteur sans fil teste la vue.</li>"
    "<li><b>3.3</b> Le moteur change les paramètres : <code>changeParameters()</code> les valide "
    "pendant l'appel, puis son fil les applique entre deux tics ; un champ en direct agit au pas "
    "suivant, un champ marqué <code>reset</code> fait réinitialiser, sans aucun pas entre les "
    "deux. La méthode <code>modify()</code> reste pour une action, qui n'est pas un paramètre, "
    "et sa fonction capture une valeur, jamais une variable réaffectée.</li>"
    "<li><b>3.4</b> La configuration du moteur, la période du tic, la vitesse, la période de "
    "livraison et le flux, se choisit selon ce que l'application doit montrer ; "
    "<code>configChanged</code> suit ses changements. L'interface a ses propres cadences : la vue "
    "suit chaque instantané, une mesure affichée se lit sur un minuteur.</li>"
    "<li><b>3.5</b> Les mesures de l'instantané et la barre <b>Load</b> du panneau montrent le "
    "retard et la charge des deux fils. Une étiquette changée à chaque instantané fait refaire "
    "la mise en page et le dessin : une taille fixe et un minuteur l'évitent. Un pas en Python pur coûte cher, et le verrou global de Python fait payer ce coût "
    "à l'interface ; numpy raccourcit le pas, et une <code>QImage</code> construite depuis un "
    "tableau allège le dessin.</li>"
    "<li><b>3.6</b> Une exception de la simulation mène à l'état de marche Erreur, annoncé par "
    "<code>errorOccurred</code> avec sa trace. Seul <code>reset()</code> en sort, et seulement si "
    "la réinitialisation réussit ; une modification, même avec <code>reset=True</code>, y est "
    "ignorée, mais de nouveaux paramètres y sont retenus pour la prochaine réinitialisation. Un "
    "paramètre que <code>reset()</code> refuse la fait échouer à chaque fois : "
    "<code>restoreDefaults()</code>, <i>Restore defaults</i>, en sort. Une exception d'un slot de "
    "l'interface, elle, ne passe pas par cet état de marche.</li>"
    "<li><b>3.7</b> La méthode <code>shutdown()</code> arrête le moteur pour de bon. L'arrêt automatique suffit "
    "à une fenêtre unique ; <code>closeEvent()</code> couvre les autres cas. Le mode sans fil sert au "
    "débogage, et une panne se reconnaît à son symptôme.</li>"
    "</ul>"
    "Ce chapitre ferme les trois chapitres du moteur. Les capacités qu'ils annoncent sont toutes là : écrire "
    "et vérifier une simulation (1.1, 2.1, 3.1, 3.2), la confier au moteur et la piloter (1.2, "
    "1.3), assembler et lancer l'application (chapitre 2), changer ses paramètres en marche, "
    "choisir la configuration du moteur et mesurer sa charge (3.3 à 3.5), traiter ses erreurs et arrêter le moteur (3.6, "
    "3.7)."
    "<br><br>Elles se résument en une seule liste de contrôle, celle du chapitre 2 complétée par "
    "ce chapitre. Une application qu'on distribue la remplit en entier :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Pièce</th><th>Ce qu'elle doit faire</th><th>Notions</th></tr>"
    "<tr><td>la simulation</td><td>respecter le contrat : <code>checkSimulation()</code> rend une "
    "liste vide ; son <code>reset()</code> ne lève jamais</td><td>1.1, 2.1, 3.6</td></tr>"
    "<tr><td>l'état figé</td><td>être une classe de données figée, rendue par "
    "<code>frozenState()</code>, ses tableaux passés par <code>frozenCopy()</code> ; ce qui "
    "s'en déduit se calcule dans l'interface</td><td>1.1, 2.1</td></tr>"
    "<tr><td>le hasard</td><td>venir d'un générateur recréé dans <code>reset()</code>, avec sa "
    "graine</td><td>2.1, 3.1</td></tr>"
    "<tr><td>les tests</td><td>vérifier le contrat, des invariants, un cas connu et la trajectoire "
    "rejouée après <code>reset()</code> ; tester la vue avec un moteur sans fil</td><td>3.2</td></tr>"
    "<tr><td>la vue</td><td>dériver de <code>QSimulationView</code> et fournir au moins "
    "<code>paintState()</code> ; ne jamais lire la simulation ; dessiner groupé, un seul appel de "
    "dessin pour beaucoup d'éléments, par une <code>QImage</code> construite depuis numpy quand "
    "les éléments se comptent par milliers. Une boucle d'appels de dessin reste acceptable pour "
    "quelques centaines d'éléments</td><td>2.2, 3.1, 3.5</td></tr>"
    "<tr><td>les branchements</td><td>se faire dans la méthode qui construit le moteur, dans "
    "n'importe quel ordre ; un branchement tardif lit <code>lastSnapshot()</code></td><td>1.2, "
    "2.2</td></tr>"
    "<tr><td>le panneau</td><td>recevoir le moteur, puis la vue par <code>setView()</code> ; une "
    "vue d'une autre bibliothèque relie elle-même un signal de durée à <code>countFrame()</code>"
    "</td><td>1.3, 2.3</td></tr>"
    "<tr><td>la configuration</td><td>un tic en temps réel, proposé par la simulation ; la "
    "livraison garde son défaut, 16 ms, ou suit un écran plus rapide ; un flux choisi "
    "(ci-dessous)</td><td>1.2, 2.1, 3.4</td></tr>"
    "<tr><td>les paramètres</td><td>se changer par <code>changeParameters()</code> ou "
    "<code>setParameters()</code> ; une valeur refusée lève <code>ValueError</code> pendant "
    "l'appel ; un champ marqué <code>reset</code> fait réinitialiser ; en Erreur, ils sont "
    "retenus pour le prochain <code>reset()</code></td><td>2.1, 3.3, 3.6</td></tr>"
    "<tr><td>les modifications</td><td>une action seulement, qui n'est pas un paramètre ; capturer "
    "la valeur par une variable locale, puis appeler <code>modify()</code></td><td>3.3, "
    "3.6</td></tr>"
    "<tr><td>le pas</td><td>vectorisé avec numpy, sans boucle Python sur les éléments</td><td>2.1, "
    "3.5</td></tr>"
    "<tr><td>la charge</td><td>mesurée dans la barre <b>Load</b> du panneau, "
    "<code>Detail.Extended</code> au besoin, sur "
    "la machine où l'application tournera : les valeurs changent d'une machine à "
    "l'autre</td><td>3.5</td></tr>"
    "<tr><td>les erreurs</td><td>affichées avec leur trace, par le panneau ou par "
    "<code>errorOccurred</code> vers la console ; la sortie par <code>reset()</code>, ou par "
    "<i>Restore defaults</i> ; toute limite d'un paramètre déclarée dans "
    "<code>__post_init__()</code> ; dans un slot, valider avant d'agir</td><td>3.6</td></tr>"
    "<tr><td>la fenêtre</td><td>arrêter le moteur dans <code>closeEvent()</code></td><td>2.3, "
    "3.7</td></tr>"
    "<tr><td>le programme</td><td>créer l'application Qt avant la fenêtre et son moteur</td><td>2.3, "
    "3.7</td></tr>"
    "</table>"
    "<br><br>Le bloc d'imports de la bibliothèque reste celui du chapitre 2 : deux instructions, par les "
    "réexports de <code>edustem.pyside6.simulab.core</code> et de "
    "<code>edustem.pyside6.simulab.widgets</code>. Le trafic y ajoute <code>QImage</code>, et ses "
    "tests <code>unittest</code>."
    "<br><br><b>L'exemple, en UML.</b> Les classes de l'exemple du trafic et leurs relations, "
    "réduites à leur nom, comme au chapitre 2 : le même dessin, d'autres noms. Le contrat et la "
    "base des vues y reçoivent le type de l'état figé du trafic pour paramètre ; le contrat, aussi "
    "celui de ses paramètres, <code>P = TrafficParameters</code>. Comme celui des "
    "balles, <code>TrafficState</code> porte <code>«dataclass»</code> et <code>{{frozen=True}}</code> : "
    "une classe de données dont les champs ne se réaffectent plus après la création. Comme celle "
    "des balles, la fenêtre possède la vue, le moteur et le panneau ; le moteur possède la "
    "simulation.<br><br>{example}"
    "<br><br>Le choix du flux tient en une ligne par flux :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Flux</th><th>Qui déclenche la copie</th><th>Quand le choisir</th></tr>"
    "<tr><td>tiré, <code>DeliveryPolicy.OnDemand</code> (défaut)</td><td>l'interface, à chaque "
    "période de livraison</td><td>presque toujours : on ne copie que ce qui sera vu</td></tr>"
    "<tr><td>poussé, <code>DeliveryPolicy.Latest</code></td><td>chaque tic qui a fait un "
    "pas</td><td>un pas lourd et un état léger : l'interface prend le dernier instantané sans "
    "attendre la fin du tic en cours</td></tr>"
    "<tr><td>synchrone, <code>DeliveryPolicy.Lockstep</code></td><td>chaque pas, puis l'attente de "
    "l'accusé de réception</td><td>l'interface doit recevoir chaque pas : une statistique, un "
    "enregistrement</td></tr>"
    "</table>"
    "<br><br>Quand l'application se comporte mal, le tableau des pannes de la notion 3.7 part du "
    "symptôme et mène à la cause, à la correction et à la notion qui la montre."
    "<br><br>Un même fil conducteur relie ces choix : savoir quel fil fait quel travail, et à quel "
    "prix. Le fil du moteur calcule et copie ; le fil de l'interface reçoit, dessine et valide. Une "
    "erreur dans le premier passe par l'état de marche Erreur ; dans le second, elle lève une exception "
    "ordinaire. Et les deux fils se partagent le verrou global de Python : le temps que l'un passe "
    "en Python pur, l'autre en perd une part. D'où l'ordre de travail : mesurer d'abord, dans le "
    "panneau, puis alléger ce qui pèse."
    "<br><br>Pour aller plus loin : le projet 2 demande de brancher votre propre simulation au "
    "moteur. Le chemin est celui de ce guide : le contrat et ses tests d'abord, la vue et la "
    "fenêtre ensuite, puis les choix de ce chapitre, mesures à l'appui. La "
    f'<a href="{edustem_page_url("simulation_overview")}">documentation du moteur</a> réunit '
    "l'ensemble, avec les deux exemples. Le chapitre 4 ajoute la dernière pièce : Simulab, où chaque "
    "simulation devient un onglet."
)


def _chapter4Synthesis() -> str:
    """La synthèse du chapitre 4, avec l'UML de Simulab et des panneaux : construite avec la fenêtre, pour suivre le thème."""
    return _Chapter4Synthesis.format(
        panel=diagramHtml(uml_diagram("synthesis-chapter4-panel")),
        window=diagramHtml(uml_diagram("synthesis-chapter4-window")),
        tests=diagramHtml(uml_diagram("synthesis-chapter4-tests")),
        relations=diagramHtml(uml_diagram("synthesis-chapter4-relations")),
        example=diagramHtml(uml_diagram("synthesis-chapter4-example")),
    )


# Cinq champs, {panel}, {window}, {tests}, {relations} et {example}, remplis par _chapter4Synthesis().
_Chapter4Synthesis = (
    "<ul>"
    "<li><b>4.1</b> Simulab, <code>QSimulabWindow</code>, range ses panneaux dans des onglets et ne "
    "connaît que leur base, <code>QSimulationPanel</code>. La base crée le moteur ; ses méthodes sont "
    "abstraites, redéfinissables ou fournies. La base fournit les paramètres, qu'elle exporte et importe "
    "d'après ceux que déclare la simulation, et le fichier de l'expérience ; le panneau redéfinit au "
    "besoin leur affichage (<code>showParameters()</code>) et ses options d'affichage "
    "(<code>exportView()</code>, <code>importView()</code>). <i>Restore defaults</i> rend la "
    "configuration, les paramètres et les options de départ. Python refuse de créer un panneau à qui il reste une méthode "
    "abstraite, et nomme les méthodes manquantes. Un panneau peut démarrer, suspendre ou réinitialiser "
    "son moteur ; une simulation qui a une fin l'arrête d'elle-même, et le moteur l'annonce par "
    "<code>simulationFinished</code>.</li>"
    "<li><b>4.2</b> Le panneau minimal des balles passe sa simulation à la base, redéfinit les neuf "
    "méthodes abstraites, change le nombre de balles par <code>changeParameters()</code> et le montre "
    "par <code>showParameters()</code>, signaux bloqués, suit la règle du grisage et rend "
    "<code>None</code> pour chaque exportation. Sa boîte reçoit son infobulle de "
    "<code>panelToolTip()</code>, bornes comprises. <code>checkPanel()</code> le vérifie, avec "
    "<code>changes</code>. Son test dérive de <code>PanelTestCase</code>, qui crée "
    "l'application Qt et arrête les panneaux confiés à <code>track()</code> ; son "
    "<code>assertFollowsContract()</code> appelle <code>checkPanel()</code>. Puis "
    "<code>addSimulationPanel()</code> l'ajoute à Simulab, dans un programme qui rétablit la configuration "
    "de la dernière session.</li>"
    "<li><b>4.3</b> Le panneau complet dérive du minimal, redéfinit les exportations, une table de "
    "l'état, une table de l'énergie au fil du temps, une image rendue par <code>renderImage()</code>, et "
    "ajoute une option d'affichage, le fond blanc, par <code>exportView()</code> et "
    "<code>importView()</code>. La base lui fournit ses paramètres et le fichier de l'expérience, en "
    "JSON. Simulab en fait des fichiers CSV, PNG et JSON. Son test crée un panneau neuf par test dans <code>setUp()</code>, "
    "et attend les instantanés livrés par <code>waitUntil()</code>.</li>"
    "<li><b>4.4</b> Une simulation qui a une fin, un tir, déclare ses paramètres en unités du modèle, "
    "l'angle en radians, et rend <code>finished</code> vraie par un drapeau que met son pas de la fin. "
    "Son panneau la lance sur un bouton : <code>changeParameters()</code> du tir, <code>reset()</code> "
    "toujours, puis <code>start()</code>, bouton grisé en marche. Il réagit à "
    "<code>simulationFinished</code> en lisant l'instantané final. Ses tests attendent la fin d'un tir par <code>isFinished()</code>, "
    "puis celle d'un second par ses messages : <code>isFinished()</code> reste vraie jusqu'à la "
    "livraison qui suit la réinitialisation.</li>"
    "</ul>"
    "Le chapitre répète, à l'échelle de l'interface, le patron du chapitre 1. Deux contrats, et deux "
    "classes qui ne connaissent chacune que le sien :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th></th><th>Le contrat de la simulation</th><th>La base des panneaux</th></tr>"
    "<tr><td>la base</td><td><code>Simulation</code>, abstraite</td><td><code>QSimulationPanel</code>, "
    "abstraite</td></tr>"
    "<tr><td>qui l'appelle</td><td>le moteur</td><td>la fenêtre de Simulab</td></tr>"
    "<tr><td>ce qu'on écrit</td><td>une simulation</td><td>un panneau</td></tr>"
    "<tr><td>la vérification</td><td><code>checkSimulation()</code></td><td><code>checkPanel()</code>"
    "</td></tr>"
    "<tr><td>notions</td><td>1.1, 1.2</td><td>4.1, 4.2</td></tr>"
    "</table>"
    "<br><br>Chaque méthode de la base, ce qu'en font les deux panneaux des balles, et ce qu'en fait "
    "Simulab :<br>"
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Méthode</th><th>Sorte</th><th>Panneau minimal</th><th>Panneau complet</th><th>Ce qu'en fait "
    "Simulab</th></tr>"
    "<tr><td><code>shortTitle()</code>, <code>longTitle()</code>, <code>summary()</code>, "
    "<code>description()</code></td><td>abstraites</td><td>quatre textes</td><td>hérités ; le titre court "
    "complété par <code>super()</code></td><td><code>shortTitle()</code> : l'onglet et la barre d'état ; "
    "<code>longTitle()</code> : l'infobulle de l'onglet ; <code>summary()</code> : l'en-tête ; "
    "<code>description()</code> : la fenêtre des détails</td></tr>"
    "<tr><td><code>icon()</code></td><td>redéfinissable</td><td>le défaut, <code>None</code></td><td>hérité"
    "</td><td>l'icône de l'onglet</td></tr>"
    "<tr><td><code>view()</code></td><td>abstraite</td><td>la vue des balles</td><td>hérité</td><td>le "
    "panneau de commande compte ses images</td></tr>"
    "<tr><td><code>updateSettings()</code></td><td>abstraite</td><td>la règle du grisage</td><td>hérité"
    "</td><td>appelée à l'ajout, puis à chaque état de marche</td></tr>"
    "<tr><td><code>exportStateTable()</code></td><td>abstraite</td><td><code>None</code></td><td>quatre "
    "champs, une ligne par balle</td><td>un CSV, suffixe <code>state</code></td></tr>"
    "<tr><td><code>exportPlotTables()</code></td><td>abstraite</td><td><code>None</code></td><td>l'énergie "
    "au fil du temps, clé <code>energy</code></td><td>un CSV par table</td></tr>"
    "<tr><td><code>exportImages()</code></td><td>abstraite</td><td><code>None</code></td><td>la vue, "
    "800 × 600</td><td>un PNG par image ; la première au presse-papiers</td></tr>"
    "<tr><td><code>exportParameters()</code>, <code>importParameters()</code></td><td>fournies</td>"
    "<td>jamais redéfinies</td><td>jamais redéfinies</td><td>le fichier de l'expérience "
    "(<code>exportExperiment()</code>, <code>importExperiment()</code>) ; <i>Restore "
    "defaults</i></td></tr>"
    "<tr><td><code>showParameters()</code></td><td>redéfinissable</td><td>la boîte du nombre de "
    "balles</td><td>hérité</td><td>appelée par la base à chaque changement des paramètres</td></tr>"
    "<tr><td><code>exportView()</code>, <code>importView()</code></td><td>redéfinissables</td><td>le "
    "défaut, <code>None</code></td><td>le fond blanc</td><td>la section des options d'affichage du "
    "fichier ; <i>Restore defaults</i> les rétablit</td></tr>"
    "<tr><td><code>exportedFilePrefix()</code></td><td>redéfinissable</td><td>le défaut, "
    "<code>balles</code></td><td>le défaut et le nombre de balles</td><td>le début du nom des "
    "fichiers</td></tr>"
    "<tr><td><code>engine()</code>, <code>checkSimulation()</code>, <code>shutdown()</code></td><td>fournies"
    "</td><td>jamais redéfinies</td><td>jamais redéfinies</td><td>le panneau de commande ; <i>Check "
    "simulation…</i> ; la fermeture</td></tr>"
    "</table>"
    "<br><br><b>L'interface publique, en UML.</b> Comme au chapitre 1, chaque élément de la bibliothèque "
    "paraît dans le cadre de son module. D'abord la base des panneaux et les deux fonctions de "
    "vérification, dans leur module à elles, <code>panel_check</code>. La première est "
    "<code>checkPanel()</code>. La seconde, <code>checkPanelCost(panel)</code>, présentée en 4.2, "
    "fait tourner le moteur du panneau une seconde, hors de l'écran, et rend une phrase "
    "d'avertissement par cause de coût d'affichage trouvée : une étiquette changée à chaque "
    "instantané, une mise en page qui remonte jusqu'à la fenêtre, un minuteur actif dans un onglet "
    "caché. Un panneau "
    "averti reste valide pour <code>checkPanel()</code>. Sous elles, l'aide des infobulles, dans son "
    "module, <code>panel_tool_tip</code> : <code>panelToolTip()</code>, et <code>toolTipBounds()</code>, "
    "les bornes d'un widget telles que l'aide les écrit, que <code>checkPanel()</code> cherche dans "
    "chaque infobulle (notion 4.2). Les compartiments de la base sont ses trois sortes de méthodes :<br><br>{panel}"
    "Puis la fenêtre de Simulab, réduite à ce que le chapitre présente : ses panneaux (notion 4.1), "
    "son panneau de commande, son dossier d'exportation (notion 4.3) et la configuration retenue d'une "
    "session à l'autre (notion 4.2). <code>closeEvent()</code> arrête le moteur de chaque panneau. Le "
    "reste de son interface, les commandes de ses menus, l'affichage du panneau de commande et ses "
    "dialogues, est derrière <code>...</code> : sa documentation le présente.<br><br>{window}"
    "Puis la base des tests d'un panneau, <code>PanelTestCase</code>, dérivée de "
    "<code>unittest.TestCase</code>. Elle crée l'application Qt dans <code>setUpClass()</code>, prépare la "
    "liste des panneaux retenus par <code>track()</code> dans <code>setUp()</code> (notion 4.3), et les "
    "arrête dans <code>tearDown()</code> (notion 4.2). Elle attend dans <code>waitUntil()</code> (notion 4.3), et "
    "vérifie le contrat dans <code>assertFollowsContract()</code> (notion 4.2) :"
    "<br><br>{tests}"
    "Les relations, réduites aux noms des classes. La fenêtre possède son panneau de commande, dans "
    "son attribut privé <code>__control</code> (le rôle <code>- control</code>), que rend "
    "<code>controlPanel()</code>. Elle possède aussi ses panneaux, zéro, un ou plusieurs, par ses "
    "onglets, qui en sont les parents Qt : aucun attribut de la fenêtre ne les désigne, d'où l'absence "
    "de rôle. Chaque panneau possède son moteur. <code>PanelTestCase</code> connaît les panneaux retenus "
    "par <code>track()</code>, zéro, un ou plusieurs, dans son attribut privé <code>__panels</code> (le "
    "rôle <code>- panels</code>) : il les reçoit du test, qui les a créés, et les arrête après lui. Le "
    "panneau minimal dérive de la base, avec <code>BouncingBalls</code> pour paramètre de type, et possède "
    "sa vue ; le panneau complet dérive du minimal :<br><br>{relations}"
    "Enfin les deux panneaux des balles, avec leurs membres. Le compartiment <i>overrides</i> de chacun "
    "dit, d'un coup d'œil, ce qu'il redéfinit : neuf méthodes et <code>showParameters()</code> pour le "
    "minimal, sept pour le complet. Le "
    "reste, le complet l'hérite :<br><br>{example}"
    "Ajouter une simulation à Simulab ne touche ni à la fenêtre ni aux autres panneaux : on écrit un "
    "panneau, on le vérifie, puis on l'ajoute. C'est l'effet du polymorphisme : un code écrit une fois "
    "pour la base sert tous les panneaux, présents et futurs. Le prix est la discipline du contrat : "
    "chaque méthode abstraite redéfinie, la règle du grisage suivie, <code>parameterChanged</code> émis "
    "après chaque changement de paramètre, chaque infobulle en texte riche, bornes comprises. D'où les tests de chaque panneau, dans une classe dérivée de "
    "<code>PanelTestCase</code>. Le test du contrat le vérifie par <code>assertFollowsContract()</code>, "
    "qui appelle <code>checkPanel()</code>, sans démarrer le moteur. Un test moteur en marche vérifie ce que "
    "<code>checkPanel()</code> ne voit pas, comme la table de l'énergie au fil des instantanés, ou la fin "
    "d'un tir (notion 4.4) : il les attend par <code>waitUntil()</code>."
    "<br><br>Pour écrire votre panneau, partez du panneau minimal de la notion 4.2, puis ajoutez les "
    "exportations du panneau complet de la notion 4.3 dont votre simulation a besoin. Si votre simulation "
    "a une fin, ajoutez le bouton qui la lance et le slot de la fin du panneau du tir (notion 4.4)."
    "<br><br>Pour aller plus loin : le projet 2 réunit dans Simulab les panneaux des équipes, à côté de "
    "ceux des balles et du trafic. La "
    f'<a href="{edustem_doc_url(QSimulationPanel)}">documentation de la base des panneaux</a> en donne '
    "le détail."
)


def _chapter4SynthesisImagePath() -> Path:
    """L'image de la synthèse du chapitre 4 : une capture du site d'edustem, absente tant qu'il n'est pas construit."""
    return edustem_site_root() / "_images" / "qsimulabwindow_tabs.png"


_Chapter4SynthesisCaption = QImageCaption(
    "Simulab, deux panneaux dans leurs onglets",
    "edustem",
    "Documentation de la bibliothèque d'edustem, capture d'un exemple",
    "Les balles et le trafic, chacun dans son onglet, sous son en-tête ; le panneau de commande en bande, "
    "en bas. Le panneau des balles de la bibliothèque exporte son état, une image et ses paramètres, mais "
    "aucune table de graphique : il se situe entre le panneau minimal et le panneau complet de ce "
    "chapitre (notion 4.2).",
)


# Prérequis et résumé de chaque chapitre.
_Chapter1Prerequisites = [
    "classes et méthodes", "héritage", "boucles", "f-strings", "annotations de type", "lambda",
    "décorateurs", "modules et imports", "module math", "énumérations", "exceptions", "@dataclass",
    "@property", "classes abstraites", "classes génériques", "numpy de base", "application et widget",
    "signaux et slots", "constantes Qt", "drapeaux combinés", "Slot", "QTextEdit", "QPushButton",
    "QComboBox", "typing.Any", "parent et enfant", "déclarer un signal", "QWidget", "QFont", "QLabel",
]
_Chapter2Prerequisites = [
    "from __future__ import annotations", "isinstance", "point d'entrée d'un module", "typing.Final",
    "annotation type[...]", "compréhensions de liste", "dictionnaires",
    "str.format()", "bloc with", "module time", "numpy, hasard", "masques booléens",
    "numpy, types et indexation", "layouts courants", "événements d'un widget",
    "menus et barre d'état", "traduction", "taille préférée",
    "attributs d'un widget", "boucle d'événements", "QHBoxLayout", "QMainWindow",
    "QAction", "QPointF", "QRectF", "QSize", "QPainter", "QPen", "QColor", "QPaintEvent", "QCloseEvent",
    "QSizePolicy", "QKeySequence", "QInputDialog", "QMessageBox", "QTimer",
]
_Chapter3Prerequisites = [
    "module unittest", "numpy, fonctions élément par élément", "QImage",
    "QSlider", "QCheckBox",
]
_Chapter4Prerequisites = [
    "listes et tuples", "QSpinBox", "QFormLayout",
    "QDoubleSpinBox",
]
_Chapter1Summary = "la simulation, le moteur et le panneau de commande, sur une aiguille des secondes"
_Chapter2Summary = "une application complète et minimale : des balles qui rebondissent"
_Chapter3Summary = ("tests, paramètres changés en marche, configuration du moteur et flux, mesures, erreurs et "
                    "arrêt, sur des "
                    "voitures qui forment des bouchons")
_Chapter4Summary = ("Simulab, l'application à onglets du moteur, le panneau des balles, minimal puis complet, et "
                    "un panneau qui lance sa simulation")


def buildWindow() -> QWalkthroughWindow:
    """Construit la fenêtre complète, ses chapitres déclarés dans l'ordre.

    Utilisée aussi telle quelle par les tests (voir `learning_app/tests`).
    """
    window = QWalkthroughWindow("Simulab et le moteur de simulation d'edustem — Guide d'apprentissage")
    window.addIntroduction(
        hook=_IntroductionHook, motivation=_IntroductionMotivation, audience=_IntroductionAudience,
        outcomes=_IntroductionOutcomes, furtherReading=_IntroductionFurtherReading,
        imageUrl=_Images["introduction"].path, imageCaption=_Images["introduction"].caption, library=_Library)
    window.addGlossary(_Glossary)
    # Without a built site (a fresh worktree, a student without the export), the chapter 1 synthesis
    # shows no image (T-206): an empty QImage takes the place of the capture, and the caption stays, as
    # after a failed download. No message about the site reaches the reader.
    panelCapture = _chapter1SynthesisImagePath()
    panelImage = None if panelCapture.is_file() else QImage()
    window.addChapter("Chapitre 1 — Le moteur de simulation en un coup d'œil", _Chapter1Introduction,
                      [QTopicContractTab, QTopicEngineTab, QTopicPanelTab],
                      prerequisites=_Chapter1Prerequisites, summary=_Chapter1Summary,
                      synthesis=_chapter1Synthesis(), synthesisImage=panelImage,
                      synthesisImageUrl=str(panelCapture),
                      synthesisImageCaption=_Chapter1SynthesisCaption)
    window.addChapter("Chapitre 2 — Le strict minimum : l'exemple des balles", _Chapter2Introduction,
                      [QTopicBallsTab, QTopicViewTab, QTopicWindowTab],
                      prerequisites=_Chapter2Prerequisites, summary=_Chapter2Summary,
                      synthesis=_chapter2Synthesis(), synthesisImageUrl=_Images["chapter2-synthesis"].path,
                      synthesisImageCaption=_Images["chapter2-synthesis"].caption)
    window.addChapter("Chapitre 3 — L'exemple du trafic : les notions avancées", _Chapter3Introduction,
                      [QTopicTrafficTab, QTopicTestsTab, QTopicModifyTab, QTopicEngineConfigTab, QTopicMeasuresTab,
                       QTopicErrorsTab, QTopicDeliveryTab],
                      prerequisites=_Chapter3Prerequisites, summary=_Chapter3Summary,
                      synthesis=_chapter3Synthesis(), synthesisImageUrl=_Images["chapter3-synthesis"].path,
                      synthesisImageCaption=_Images["chapter3-synthesis"].caption)
    # As for chapter 1: without a built site, an empty QImage takes the place of the capture (T-206).
    simulabCapture = _chapter4SynthesisImagePath()
    simulabImage = None if simulabCapture.is_file() else QImage()
    window.addChapter("Chapitre 4 — Simulab : le tableau d'intégration", _Chapter4Introduction,
                      [QTopicSimulabTab, QTopicMinimalPanelTab, QTopicCompletePanelTab, QTopicThrowPanelTab],
                      prerequisites=_Chapter4Prerequisites, summary=_Chapter4Summary,
                      synthesis=_chapter4Synthesis(), synthesisImage=simulabImage,
                      synthesisImageUrl=str(simulabCapture),
                      synthesisImageCaption=_Chapter4SynthesisCaption)
    return window


def main() -> int:
    return runWalkthroughApplication(buildWindow)
