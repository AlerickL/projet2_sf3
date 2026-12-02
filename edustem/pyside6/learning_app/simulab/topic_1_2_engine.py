"""Notion 1.2 : ce que le moteur fournit à l'interface, sur quatre aiguilles des secondes.

Le moteur (`QSimulationEngine`) reçoit les quatre aiguilles de la notion
1.1 (`MultiClockHand`) et les exécute dans son propre fil. Chaque étape
exécutée s'accompagne d'un diagramme UML du moteur, réduit aux membres
qu'elle emploie ; la synthèse du chapitre le montre en entier.

Étapes couvertes : récapitulatif des aiguilles ; construire le moteur et
lire ses accès ; recevoir les instantanés (`snapshotReady`, règle du
branchement, `lastSnapshot`), les flèches comprises ; l'état, l'état figé
et l'instantané, le trajet des angles ; suivre l'état de marche
(`runStateChanged`) dans un journal ; démarrer (`start`), les autres
commandes et la fin d'une simulation ; le temps réel
(`setTickPeriod`) ; la vitesse (`setSpeed`) ; la configuration du moteur
(`config`, `defaultConfig`, ses trois niveaux) ; une configuration entière
(`setConfig`) ; modifier la simulation
(`modify`). L'étape « À vous » branche trois boutons directement sur les
slots du moteur.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `shutDownEngines` arrête et détruit le
moteur avant chaque rejeu.

Chaque étape est une méthode de `QTopicEngineTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QTextEdit, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import EngineConfig, Simulation, Snapshot
from ...simulab.examples.clock_hand.clock_hand import MultiClockHand, MultiClockHandState
from ..common.doc_urls import edustem_doc_url, numpy_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

_ReplaceUrl = "https://docs.python.org/3/library/dataclasses.html#dataclasses.replace"


class QTopicEngineTab(QWidget):
    """Onglet de la notion 1.2 : le moteur, ses accès, ses signaux, ses commandes et sa configuration.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur des aiguilles, créé par l'étape « Construire le
            moteur », ou None avant elle.
        readout: La lecture sous la zone de contenu (outil présenté en 1.1).
        journal: Le journal des signaux, un `QTextEdit` en lecture seule,
            caché jusqu'à l'étape « Suivre l'état de
            marche ».
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        toggleButton, stepButton, resetButton: Les trois boutons de l'étape
            « À vous ».
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Le moteur : ce qu'il fournit à l'interface"
    TabToolTip = "Le moteur QSimulationEngine : accès, signaux, commandes et configuration, sur quatre aiguilles"
    RecommendedPanelWidth = 680
    Objective = (
        "Confier les aiguilles des secondes au moteur, recevoir ses instantanés, puis le piloter par "
        "ses commandes et sa configuration."
    )
    KeyConcepts = [
        "Le moteur : l'objet qui possède la simulation et l'exécute dans son propre fil "
        "d'exécution, en même temps que le fil de l'interface. Son tic, un réveil régulier, fait "
        "avancer la simulation.",
        "L'état, l'état figé, l'instantané : les grandeurs dans la simulation, leur copie que plus "
        "personne ne modifie, puis cette copie avec l'horloge du moteur, le temps simulé et le "
        "nombre de pas, livrée à l'interface.",
        "Publier, puis livrer : le fil du moteur publie un instantané, le fil de l'interface le "
        "livre par un signal.",
        "La règle du branchement : brancher dans la méthode qui construit le moteur ; sinon, lire "
        "le dernier instantané livré.",
        "L'état de marche du moteur : Arrêté, En marche ou Erreur, annoncé à chaque changement. "
        "Une pause arrête les tics : le moteur revient à Arrêté.",
        "Une commande : une demande au moteur, exécutée dans l'ordre d'envoi.",
        "La fin d'une simulation : le moteur s'arrête au pas qui la termine, et seule une "
        "réinitialisation en sort.",
        "La configuration du moteur : la cadence de ses tics et de ses livraisons. Une période du "
        "tic accorde le temps simulé au temps réel ; la vitesse dit combien de secondes simulées "
        "passent par seconde réelle.",
        "Le défaut du moteur, à trois niveaux : le défaut absolu, la configuration que propose la "
        "simulation, puis la configuration actuelle, changée en un champ ou d'un coup.",
        "Une modification : une fonction exécutée par le fil du moteur, entre deux tics, jamais au "
        "milieu d'un pas.",
        "Une réinitialisation : le retour à l'état initial, annoncé par un signal juste avant "
        "l'instantané de cet état.",
    ]
    KeyApis = [
        "QSimulationEngine", "QSimulationEngine.runState", "QSimulationEngine.isThreaded",
        "QSimulationEngine.lastSnapshot", "QSimulationEngine.snapshotReady", "Snapshot",
        "Simulation.frozenState", "QSimulationEngine.runStateChanged", "QSimulationEngine.RunState",
        "QSimulationEngine.start",
        "QSimulationEngine.togglePause", "QSimulationEngine.stepOnce", "QSimulationEngine.reset",
        "QSimulationEngine.setTickPeriod", "QSimulationEngine.setSpeed", "EngineConfig",
        "QSimulationEngine.config", "QSimulationEngine.defaultConfig", "Simulation.engineConfig",
        "QSimulationEngine.setConfig", "QSimulationEngine.modify",
        "QSimulationEngine.simulationReset",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[MultiClockHand] | None = None

        self.readout = QReadoutLabel()
        self.journal = QTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setVisible(False)
        # The controls of the « À vous » step: created once, hidden, connected by connectControls().
        self.controls = QControlPanel()
        self.toggleButton = self.controls.addButton("Démarrer ou mettre en pause")
        self.stepButton = self.controls.addButton("Un pas")
        self.resetButton = self.controls.addButton("Réinitialiser")

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.journal, 1)
        contentLayout.addWidget(self.controls)
        contentLayout.addStretch(0)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Arrête et détruit le moteur, vide la lecture et le journal, remet les boutons à zéro."""
        self.controls.resetControls()
        shutDownEngines(self)
        self.engine = None
        self.readout.clear()
        self.journal.clear()
        self.journal.setVisible(False)

    # -- Étapes ------------------------------------------------------------------------------------

    def _recapOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def createEngine(self) -> None:
        """Crée le moteur des aiguilles, puis lit deux de ses accès."""
        self.engine = QSimulationEngine(MultiClockHand(), self)
        self.readout.setText(f"self.engine.runState() -> {self.engine.runState()}\n"
                             f"self.engine.isThreaded() -> {self.engine.isThreaded()}")

    def connectSnapshots(self) -> None:
        """Branche la lecture sur la livraison.

        Lit ensuite l'instantané déjà livré, s'il y en a un.
        """
        self.engine.snapshotReady.connect(self.showSnapshot)
        snapshot = self.engine.lastSnapshot()
        if snapshot is not None:
            self.showSnapshot(snapshot)

    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[MultiClockHandState]) -> None:
        """Écrit le temps simulé et le nombre de pas d'un instantané.

        Écrit aussi les angles et les flèches des aiguilles.
        """
        self.readout.setText(
            f"snapshot.time -> {snapshot.time:.2f}\n"
            f"snapshot.stepCount -> {snapshot.stepCount}\n"
            f"snapshot.state.angles -> {snapshot.state.angles.round(1)}\n"
            f"snapshot.state.arrows -> {snapshot.state.arrows}"
        )

    def _journeyOnly(self) -> None:
        """Un plan de classe et un slot déjà vu : rien ne s'exécute."""

    def connectRunStates(self) -> None:
        """Branche le journal sur les changements d'état de marche.

        Écrit ensuite l'état de marche courant dans le journal.
        """
        self.engine.runStateChanged.connect(self.logRunState)
        self.journal.append(f"self.engine.runState() -> {self.engine.runState()}")

    @Slot(QSimulationEngine.RunState)
    def logRunState(self, runState: QSimulationEngine.RunState) -> None:
        """Ajoute au journal l'état de marche que le fil du moteur vient d'atteindre."""
        self.journal.append(f"runStateChanged : {runState}")

    def _connectRunStatesAndShowJournal(self) -> None:
        """Branche le journal, puis le montre."""
        self.connectRunStates()
        self.journal.show()

    def startEngine(self) -> None:
        """Démarre les tics du moteur."""
        self.engine.start()

    def paceHands(self) -> None:
        """Donne au tic une période de 10 ms : cent tics par seconde réelle."""
        self.engine.setTickPeriod(10)

    def speedUpHands(self) -> None:
        """Fait passer une seconde et demie simulée par seconde réelle."""
        self.engine.setSpeed(1.5)

    def logConfig(self) -> None:
        """Écrit dans le journal la configuration du moteur."""
        self.journal.append(f"self.engine.config() -> {self.engine.config()}")

    def logDefaultConfig(self) -> None:
        """Écrit dans le journal le défaut du moteur."""
        default = self.engine.defaultConfig()
        self.journal.append(f"self.engine.defaultConfig() -> {default}")

    def restoreHandsSpeed(self) -> None:
        """Rend la vitesse ×1 par une configuration entière, le reste gardé."""
        config = self.engine.config()
        self.engine.setConfig(replace(config, speed=1.0))
        self.journal.append(f"self.engine.config() -> {self.engine.config()}")

    def reverseHands(self) -> None:
        """Fait tourner les aiguilles à rebours.

        Passe par une modification, exécutée dans le fil du moteur.
        """
        rate = -6.0
        self.engine.modify(lambda simulation: simulation.setRate(rate))

    def connectControls(self) -> None:
        """Branche les boutons sur le moteur, le journal sur ses réinitialisations."""
        self.toggleButton.clicked.connect(self.engine.togglePause)
        self.stepButton.clicked.connect(self.engine.stepOnce)
        self.resetButton.clicked.connect(self.engine.reset)
        self.engine.simulationReset.connect(self.logReset)

    @Slot()
    def logReset(self) -> None:
        """Ajoute au journal la réinitialisation que le moteur vient d'annoncer."""
        self.journal.append("simulationReset")

    def _exploreCommands(self) -> None:
        """Connecte les trois boutons, puis les révèle."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : les quatre aiguilles",
                explanation=(
                    "Rien de nouveau : la simulation de la notion 1.1, présentée à l'étape "
                    "« Copier le tableau : frozenCopy() ». Quatre aiguilles des secondes, à 15 "
                    "secondes d'écart, avancent de 6° par seconde simulée, par pas de 0,01 s. Son "
                    "plan rappelle les quatre membres obligatoires du contrat et son réglage de la "
                    "simulation, "
                    "<code>setRate()</code>. Cette notion la confie au moteur."
                    "<br><br>Cette notion emploie trois mots du moteur. Le fil et l'instantané "
                    "viennent de la notion 1.1 (étape « Les quatre règles du contrat ») ; le tic est "
                    "nouveau :"
                    "<ul>"
                    "<li>un <b>fil</b> d'exécution est une suite d'instructions qui s'exécute en "
                    "même temps que les autres fils du programme : le moteur exécute la simulation "
                    "dans le sien, et les widgets appartiennent au <b>fil de l'interface</b> ;</li>"
                    "<li>le <b>tic</b> est le réveil régulier du moteur : à chaque tic, il calcule "
                    "les pas que demande le temps réel écoulé depuis le tic précédent (étape « Le "
                    "temps réel ») ;</li>"
                    "<li>l'<b>instantané</b> est l'état figé, accompagné de l'<b>horloge du "
                    "moteur</b> : le temps simulé et le nombre de pas. Cette horloge n'a rien d'une "
                    "montre : elle ne donne pas l'heure réelle, et elle n'est pas l'aiguille de "
                    "l'exemple.</li>"
                    "</ul>"
                ),
                run=self._recapOnly,
                codeSource=(Outline(MultiClockHand),),
                references=[("Simulation", edustem_doc_url(Simulation))],
            ),
            QStepWalkthrough.Step(
                title="Construire le moteur ; ce qui se lit sans signal",
                explanation=(
                    "La classe <code>QSimulationEngine</code>, du module "
                    "<code>edustem.pyside6.simulab.core.q_simulation_engine</code>, est le "
                    "moteur ; ses diagrammes sont en rose, la couleur du moteur. Elle dérive de "
                    "<code>QObject</code>, la classe de base des objets de Qt "
                    "qui ont des signaux et un parent. Le moteur a besoin des deux : ses signaux "
                    "parlent à l'interface (étapes suivantes), et son parent le détruit avec lui."
                    "<br><br>Classe de Qt, le moteur suit la convention de nommage de Qt (notion "
                    "1.1, étape « checkSimulation() ») : ses méthodes en <i>camelCase</i>, comme "
                    "<code>runState()</code> ; ses constantes et les membres de ses énumérations "
                    "avec une majuscule initiale, comme <code>RunState.Stopped</code>, plus bas."
                    "<br><br>Ses diagrammes ajoutent deux notations à celles de la notion 1.1. Un "
                    "titre en italique au-dessus d'un groupe de membres le nomme. Il est en "
                    "anglais, comme tout le texte des diagrammes et les noms du code. Une ligne "
                    "<code>...</code> tient la place des membres que l'étape n'emploie pas."
                    + QStepWalkthrough.DiagramMarker +
                    "Le constructeur construit un moteur arrêté, puis demande aussitôt un premier "
                    "instantané, celui de l'état initial : temps simulé 0, aucun pas. Ce guide "
                    "l'appelle l'<b>instantané 0</b>. Le constructeur reçoit trois arguments :"
                    "<ul>"
                    "<li><code>simulation</code> : la simulation à exécuter, ici une "
                    "<code>MultiClockHand</code> neuve. Le moteur la possède : on ne l'appelle plus "
                    "directement ensuite ;</li>"
                    "<li><code>parent</code> : l'objet Qt qui possède le moteur, souvent un "
                    "widget ; ici, la page de cette notion, <code>self</code> ;</li>"
                    "<li><code>threaded</code> : <code>True</code> par défaut, la simulation a "
                    "alors son propre fil ; <code>False</code> la garde dans le fil de "
                    "l'interface (notion 3.7).</li>"
                    "</ul>"
                    "L'étoile <code>*</code> de la signature oblige à nommer les arguments qui la "
                    "suivent : <code>threaded=False</code>, jamais <code>False</code> seul."
                    "<br><br>Le moteur est générique, comme le contrat (notion 1.1) : son paramètre "
                    "de type, <code>Sim</code>, est la classe de la simulation qu'il exécute. Une "
                    "borne le restreint : l'en-tête de la classe s'écrit "
                    "<code>class QSimulationEngine[Sim: Simulation[Any]](QObject)</code>, et le "
                    "diagramme note <code>Sim : Simulation[Any]</code>. Seule une "
                    "<code>Simulation</code> convient, quel que soit le type de son état. Le "
                    "vérificateur de types (notion 1.1, étape « À vous : enfreindre une règle ») "
                    "déduit <code>Sim</code> de l'argument : pour lui, ce moteur est un "
                    "<code>QSimulationEngine[MultiClockHand]</code>. Ce type précis lui servira à "
                    "l'étape « Modifier la simulation ». Python, lui, ne vérifie pas les annotations "
                    "à l'exécution."
                    "<br><br>Deux choses sont à distinguer. Le constructeur démarre le <b>fil</b> "
                    "du moteur : ce fil tourne dès maintenant, prêt à recevoir des commandes. Mais "
                    "les <b>tics</b>, qui font avancer la simulation, ne tournent pas : le moteur "
                    "est arrêté jusqu'à <code>start()</code>. Son <b>état de marche</b>, qui dit si ses "
                    "tics tournent, vaut <code>RunState.Stopped</code>, arrêté. À ne pas confondre avec l'état de "
                    "la simulation, ses grandeurs."
                    "<br><br>Trois accès se lisent sans signal :"
                    "<ul>"
                    "<li>la méthode <code>runState()</code> rend l'état de marche atteint par le fil "
                    "du moteur, un membre de l'énumération <code>QSimulationEngine.RunState</code> (étape « Suivre "
                    "l'état de marche : runStateChanged ») ;</li>"
                    "<li>la méthode <code>lastSnapshot()</code> rend le dernier instantané livré, "
                    "ou <code>None</code> avant le premier (étape suivante) ;</li>"
                    "<li>la méthode <code>isThreaded()</code> rend <code>True</code> si la "
                    "simulation a son propre fil.</li>"
                    "</ul>"
                    "Ce guide, l'application que vous lisez, arrête les tics du moteur quand on "
                    "quitte cette notion, et les relance au retour si le moteur était en marche."
                ),
                run=self.createEngine,
                diagram=uml_diagram("engine-construction"),
                references=[
                    ("QSimulationEngine", edustem_doc_url(QSimulationEngine)),
                    ("QSimulationEngine.runState", edustem_doc_url(QSimulationEngine, "runState")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Recevoir les instantanés : snapshotReady",
                explanation=(
                    "Un instantané va de la simulation à l'interface en deux temps. Dans le fil du moteur, le moteur appelle "
                    "<code>frozenState()</code>, emballe l'état figé dans un <code>Snapshot</code> avec "
                    "l'horloge du moteur, le temps simulé et le nombre de pas, puis le garde : c'est "
                    "la <b>publication</b>. Dans le fil de l'interface, le moteur émet le "
                    "signal <code>snapshotReady(snapshot)</code> avec le dernier instantané publié, "
                    "et chaque slot branché le reçoit : c'est la <b>livraison</b>."
                    "<br><br>Le moteur travaille donc dans deux fils. Un objet de Qt <b>vit</b> dans "
                    "un fil, par défaut celui où il a été créé : c'est là que s'exécutent ses slots "
                    "quand un autre fil les déclenche. L'objet <code>QSimulationEngine</code>, créé "
                    "par la page, vit dans le fil de l'interface : ses méthodes s'y exécutent, et il "
                    "y émet ses signaux. Il possède en plus un second fil, le fil du moteur, qui "
                    "exécute la simulation."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre <code>Snapshot</code> en ocre, la couleur de l'instantané. "
                    "Un signal y paraît comme un attribut de type "
                    "<code>Signal</code>, avec le type de ce qu'il transmet. Le trait plein à flèche "
                    "ouverte est une association : le moteur garde l'instantané qu'il vient de livrer, "
                    "et non le dernier publié, encore en attente ; <code>lastSnapshot()</code> le "
                    "rend. Près de la flèche, <code>0..1</code> est la "
                    "multiplicité : aucun instantané avant la première livraison, un ensuite. "
                    "<code>- lastSnapshot</code> est le rôle : l'attribut privé qui le garde, "
                    "<code>__lastSnapshot</code> dans le code, nommé sans ses deux soulignés et "
                    "marqué <code>-</code>. L'étiquette, <i>delivers</i>, dit ce que fait le "
                    "moteur : il livre. Une "
                    "flèche pointillée, dans d'autres diagrammes, est une dépendance : une classe "
                    "se sert d'une autre sans la garder. La "
                    "classe <code>Snapshot</code>, du module "
                    "<code>edustem.pyside6.simulab.core.simulation_contract</code>, celui de "
                    "<code>Simulation</code>, est une classe de données figée, générique comme le "
                    "contrat. Le diagramme le dit par <code>«dataclass»</code> au-dessus de son nom "
                    "et <code>{frozen=True}</code> sous lui : une classe déclarée par "
                    "<code>@dataclass(frozen=True)</code>, comme les états figés de la notion 1.1, "
                    "dont les champs ne se réaffectent plus après la création. Ses champs :<br>"
                    "<table border='1' cellspacing='0' cellpadding='3'>"
                    "<tr><th>Champ</th><th>Ce qu'il contient</th></tr>"
                    "<tr><td><code>time</code></td><td>le temps simulé depuis la dernière "
                    "réinitialisation, en secondes</td></tr>"
                    "<tr><td><code>stepCount</code></td><td>le nombre de pas calculés depuis</td></tr>"
                    "<tr><td><code>dt</code></td><td>le pas de temps de la simulation, sa propriété "
                    "<code>dt</code>, recopié dans l'instantané : l'interface le connaît ainsi sans "
                    "appeler la simulation</td></tr>"
                    "<tr><td><code>state</code></td><td>l'état figé rendu par <code>frozenState()</code>, ici "
                    "un <code>MultiClockHandState</code> ; d'où l'annotation "
                    "<code>Snapshot[MultiClockHandState]</code></td></tr>"
                    "<tr><td>les autres, omis</td><td>des mesures du moteur, définies à la "
                    "notion 3.5 ; <code>finished</code>, la fin de la simulation (notion 4.4) ; "
                    "<code>parameters</code>, les paramètres en vigueur, <code>None</code> pour les "
                    "aiguilles (notion 3.3)</td></tr>"
                    "</table>"
                    "<br><br>La méthode <code>lastSnapshot()</code> rend un <code>Snapshot[Any]</code>, "
                    "dans le code du moteur comme dans le diagramme. Le moteur connaît "
                    "<code>Sim</code>, ici <code>MultiClockHand</code>. Mais une annotation ne peut "
                    "pas en extraire le type de son état, <code>MultiClockHandState</code> : le "
                    "moteur écrit donc <code>Any</code>. Le vérificateur de types accepte un "
                    "<code>Snapshot[Any]</code> là où un <code>Snapshot[MultiClockHandState]</code> "
                    "est attendu, puisque <code>Any</code> désigne n'importe quel type. En annotant le paramètre du slot, c'est vous qui déclarez le type "
                    "de l'état ; rien ne le vérifie à l'exécution. Le signal et "
                    "<code>@Slot(Snapshot)</code>, eux, ne nomment que la classe : Qt ne se sert "
                    "pas des paramètres de type."
                    "<br><br>Le slot <code>showSnapshot()</code> reçoit l'instantané et écrit quatre "
                    "lignes dans la lecture (notion 1.1) : le temps, le nombre de pas, les angles "
                    "et les flèches des aiguilles (<code>arrows</code>, notion 1.1). Le format "
                    "<code>:.2f</code>, dans une f-string, écrit un nombre avec deux décimales ; la "
                    "méthode <code>round(1)</code> d'un tableau numpy en arrondit chaque élément à "
                    "une décimale. La lecture suit ici chaque instantané, pour qu'on les voie tous "
                    "passer. Dans une application, seule la vue suit chaque instantané ; un nombre "
                    "affiché se lit plutôt quelques fois par seconde, sur un minuteur (notion 2.3)."
                    "<br><br><b>La règle du branchement.</b> Dès sa construction, le moteur demande "
                    "à son fil l'instantané 0. Cet instantané est livré au plus tôt quand le fil de "
                    "l'interface rend la main à sa <b>boucle d'événements</b>, la boucle de Qt qui "
                    "traite un à un les événements et les signaux en attente. Elle reprend la main "
                    "quand le slot ou la méthode en cours se termine, et traite alors cette "
                    "livraison. Dans votre code, le bon geste est donc de brancher dans la même "
                    "méthode que la construction du moteur. La fenêtre du chapitre 2 le fait dans "
                    "son constructeur (notion 2.3). Branché plus tard, un slot a peut-être manqué "
                    "l'instantané 0 : il a pu être livré alors que rien n'était branché. La méthode "
                    "<code>lastSnapshot()</code> le rend alors."
                    "<br><br>Ici, le moteur est construit à l'étape « Construire le moteur », et la "
                    "lecture est branchée à cette étape-ci : entre deux étapes, le fil de l'interface "
                    "revient à sa boucle d'événements. Le code lit donc <code>lastSnapshot()</code> ; s'il rend "
                    "<code>None</code>, l'instantané 0 n'est pas encore livré, et le signal "
                    "l'apportera."
                ),
                run=self.connectSnapshots,
                codeSource=(self.connectSnapshots, self.showSnapshot),
                diagram=uml_diagram("engine-snapshots"),
                references=[
                    ("Snapshot", edustem_doc_url(Snapshot)),
                    ("QSimulationEngine.snapshotReady", edustem_doc_url(QSimulationEngine, "snapshotReady")),
                    ("QSimulationEngine.lastSnapshot", edustem_doc_url(QSimulationEngine, "lastSnapshot")),
                    ("ndarray.round", numpy_doc_url("ndarray.round")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'état, l'état figé, l'instantané",
                explanation=(
                    "La notion 1.1 a nommé trois formes des mêmes grandeurs (étape « Les quatre "
                    "règles du contrat ») : l'état, l'état figé et l'instantané. Cette étape montre "
                    "où se tient chacune, sur les angles des aiguilles. L'état, ce que "
                    "<code>step()</code> fait avancer et que <code>reset()</code> restaure, vit "
                    "dans la simulation. À la publication, le moteur le copie par "
                    "<code>frozenState()</code>, puis range l'état figé dans un instantané neuf, avec "
                    "l'horloge du moteur ; à la livraison, le slot reçoit l'instantané "
                    "(étape « Recevoir les instantanés : snapshotReady »)."
                    "<br><br>Où l'on est, dans quel fil, ce qu'on tient, et ce qu'on y lit :<br>"
                    "<table border='1' cellspacing='0' cellpadding='3'>"
                    "<tr><th>Où l'on est</th><th>Fil</th><th>Ce qu'on tient</th><th>Ce qu'on "
                    "lit</th></tr>"
                    "<tr><td>dans la simulation, <code>step()</code></td><td>du moteur</td>"
                    "<td>l'état</td><td>les angles, <code>self.__angles</code></td></tr>"
                    "<tr><td>au retour de <code>frozenState()</code></td><td>du moteur ; hors du "
                    "moteur, celui de l'appelant</td><td>l'état figé, un "
                    "<code>MultiClockHandState</code></td><td>les angles, <code>frozen = "
                    "simulation.frozenState()</code>, puis <code>frozen.angles</code></td></tr>"
                    "<tr><td>dans un slot branché sur <code>snapshotReady</code></td><td>de "
                    "l'interface</td><td>l'instantané, un <code>Snapshot[MultiClockHandState]"
                    "</code></td><td>les angles, <code>snapshot.state.angles</code> ; le temps "
                    "simulé, <code>snapshot.time</code></td></tr>"
                    "</table>"
                    "<br><br>Le champ <code>state</code> de l'instantané porte l'état figé. Son nom "
                    "anglais est court : dans ce guide, <code>snapshot.state</code> se lit toujours "
                    "« l'état figé de l'instantané »."
                    "<br><br>Avec un moteur, seul son fil appelle <code>frozenState()</code>. Hors "
                    "du moteur, dans un essai, un test ou <code>checkSimulation()</code>, on "
                    "l'appelle soi-même : c'est la deuxième ligne. L'interface, elle, ne tient que "
                    "l'instantané."
                    "<br><br>Le code rapproche les lignes : <code>step()</code> et "
                    "<code>frozenState()</code> de <code>MultiClockHand</code>, déjà vues en 1.1, "
                    "puis le slot <code>showSnapshot()</code>. Rien ne s'exécute à cette étape : la "
                    "lecture garde l'instantané 0."
                ),
                run=self._journeyOnly,
                codeSource=(Outline(MultiClockHand, members=["step", "frozenState"],
                                    complete=["step", "frozenState"]),
                            self.showSnapshot),
                references=[
                    ("Simulation.frozenState", edustem_doc_url(Simulation, "frozenState")),
                    ("Snapshot", edustem_doc_url(Snapshot)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Suivre l'état de marche : runStateChanged",
                explanation=(
                    "Le moteur passe d'un état de marche à l'autre : "
                    "<code>RunState.Stopped</code> (arrêté), <code>RunState.Running</code> (en "
                    "marche), <code>RunState.Error</code> (en erreur, après une exception de la "
                    "simulation, notion 3.6). Le signal <code>runStateChanged(runState)</code> "
                    "annonce chaque changement, et la méthode <code>runState()</code> rend le dernier "
                    "état de marche atteint."
                    + QStepWalkthrough.DiagramMarker +
                    "L'énumération <code>RunState</code> est imbriquée dans "
                    "<code>QSimulationEngine</code> : le diagramme la relie au moteur par un cercle "
                    "marqué d'une croix, du côté de la classe qui la contient. Elle porte la marque "
                    "<code>«enumeration»</code>, et ses membres suivent. Le moteur a d'autres "
                    "signaux, que la synthèse du chapitre situe."
                    "<br><br>Le <b>journal</b> (<code>self.journal</code>) apparaît dans la zone de "
                    "contenu : un <code>QTextEdit</code> en lecture seule, créé avec la page. Sa "
                    "méthode <code>append(texte)</code> y ajoute une ligne. Le slot "
                    "<code>logRunState()</code> y écrit chaque état de marche reçu. Le moteur est "
                    "encore arrêté : le journal n'a que l'état de marche courant."
                ),
                run=self._connectRunStatesAndShowJournal,
                codeSource=(self.connectRunStates, self.logRunState),
                diagram=uml_diagram("engine-states"),
                references=[
                    ("QSimulationEngine.runStateChanged", edustem_doc_url(QSimulationEngine, "runStateChanged")),
                    ("QSimulationEngine.RunState", edustem_doc_url(QSimulationEngine, "RunState")),
                    ("QTextEdit.append", qt_doc_url("QtWidgets", "QTextEdit", "append")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Démarrer : start(), et les autres commandes",
                explanation=(
                    "La commande <code>start()</code> démarre les tics. Le journal reçoit "
                    "<code>RunState.Running</code>, et la lecture défile. Les commandes du moteur "
                    "sont des slots. Six commandes sans argument se présentent ici ; une septième, "
                    "un tic à la demande, vient avec le panneau de commande (notion 1.3) :"
                    + QStepWalkthrough.DiagramMarker +
                    "<ul>"
                    "<li><code>start()</code> démarre les tics, si le moteur est arrêté et la simulation "
                    "n'est pas finie (plus bas) ;</li>"
                    "<li><code>pause()</code> met le moteur en pause, s'il est en marche : elle "
                    "arrête les tics, et le moteur passe à l'état de marche Arrêté. Puis il publie "
                    "un instantané de l'état où la simulation s'est arrêtée ;</li>"
                    "<li><code>togglePause()</code> fait l'un ou l'autre, selon l'état de marche ;</li>"
                    "<li><code>stepOnce()</code> calcule un seul pas, puis publie un instantané, si le moteur "
                    "est arrêté et la simulation n'est pas finie ;</li>"
                    "<li><code>reset()</code> réinitialise la simulation et l'horloge du moteur, arrête "
                    "les tics (Arrêté) et publie un instantané de l'état initial ; c'est la seule commande "
                    "qui fait sortir de l'état de marche Erreur (<code>RunState.Error</code>) : en "
                    "Erreur, le moteur ignore toute modification, même faite avec "
                    "<code>reset=True</code> (étape « Modifier la simulation ») ;</li>"
                    "<li><code>shutdown()</code> arrête le moteur et son fil pour de bon "
                    "(chapitre 2, et notion 3.7).</li>"
                    "</ul>"
                    "Une autre commande reçoit une fonction : elle a son étape, « Modifier la "
                    "simulation »."
                    "<br><br>Le diagramme garde aussi un signal du moteur, "
                    "<code>simulationReset</code>, sans argument. Le moteur l'émet après chaque "
                    "réinitialisation de la simulation : par <code>reset()</code>, ou par une "
                    "modification faite avec <code>reset=True</code> (étape « Modifier la "
                    "simulation »), en marche comme à l'arrêt. Comme <code>reset()</code>, cette "
                    "modification arrête aussi les tics (Arrêté). Le moteur émet le signal juste "
                    "avant le "
                    "<code>snapshotReady</code> de l'instantané de l'état initial, celui que publie "
                    "la réinitialisation : son horloge repart de zéro, comme celle de l'instantané 0 "
                    "de la construction (étape « Construire le moteur »). Aucun instantané livré "
                    "ensuite ne porte un "
                    "état d'avant : une vue ou un graphique qui accumule des valeurs dans le temps "
                    "peut s'y vider, puis repartir de cet instantané (notion 4.3). Si le "
                    "<code>reset()</code> de la simulation lève une exception, la réinitialisation "
                    "échoue et le signal n'est pas émis (notion 3.6). L'étape « À vous » écrit "
                    "<code>simulationReset</code> dans le journal à chaque réinitialisation."
                    "<br><br><b>La fin d'une simulation.</b> Une simulation qui a une fin rend vraie "
                    "sa propriété facultative <code>finished</code> (notion 1.1). Le fil du moteur la "
                    "lit après chaque pas. Au pas qui la rend vraie, il s'arrête comme pour une "
                    "pause : il arrête les tics, passe à l'état de marche Arrêté et publie l'état "
                    "final. Aucun pas n'est calculé ensuite : le temps et le nombre de pas de ce "
                    "dernier instantané sont ceux de la fin. Une simulation finie reste à l'arrêt : "
                    "<code>start()</code>, <code>togglePause()</code> et <code>stepOnce()</code> sont "
                    "ignorées. Seule une réinitialisation en sort, par <code>reset()</code> ou par une "
                    "modification faite avec <code>reset=True</code>. Le moteur annonce la fin par un "
                    "signal, présenté avec un panneau qui lance sa simulation (notion 4.4). Les aiguilles n'ont "
                    "pas de fin : rien de cela ne se voit ici."
                    "<br><br>Les instantanés que publient <code>pause()</code>, "
                    "<code>stepOnce()</code> et <code>reset()</code>, celui de la fin, et celui "
                    "d'une modification faite quand le moteur est Arrêté (étape « Modifier la "
                    "simulation »), "
                    "ne suivent pas "
                    "la cadence de la livraison (étape suivante) : avec le flux par défaut, chacun est "
                    "livré aussitôt, au tour suivant de la boucle d'événements de l'interface."
                    "<br><br>Trois mots se ressemblent. Une <b>pause</b> arrête les tics, et "
                    "<code>start()</code> repart de l'état atteint : il n'y a pas d'état de marche "
                    "« en pause ». L'état de marche <b>Arrêté</b> (<code>RunState.Stopped</code>) "
                    "est celui d'un moteur sans tics ni erreur : en pause, jamais démarré, réinitialisé, à la fin "
                    "de sa simulation, ou arrêté pour de bon. Avant l'arrêt définitif, son fil tourne "
                    "et attend des commandes. L'<b>arrêt "
                    "définitif</b>, <code>shutdown()</code>, arrête aussi le fil : aucune commande ne "
                    "le relance."
                    "<br><br>Les commandes, sauf <code>shutdown()</code>, sont des demandes : elles rendent la main aussitôt, et le "
                    "fil du moteur les exécute dans l'ordre d'envoi. La méthode <code>runState()</code> "
                    "suit avec un peu de retard : le fil du moteur annonce son nouvel état de marche au "
                    "fil de l'interface, qui le note au tour suivant de sa boucle d'événements. La "
                    "commande <code>shutdown()</code>, elle, attend la fin du fil."
                    "<br><br>Le tic n'a pas encore de période : par défaut, il fait un pas par tic, au plus "
                    "vite. Les aiguilles s'emballent : le temps simulé "
                    "file bien plus vite que le temps réel."
                ),
                run=self.startEngine,
                diagram=uml_diagram("engine-commands"),
                references=[
                    ("QSimulationEngine.start", edustem_doc_url(QSimulationEngine, "start")),
                    ("QSimulationEngine.reset", edustem_doc_url(QSimulationEngine, "reset")),
                    ("QSimulationEngine.simulationReset", edustem_doc_url(QSimulationEngine, "simulationReset")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le temps réel : setTickPeriod(), et la configuration du moteur",
                explanation=(
                    "Le mutateur <code>setTickPeriod(10)</code> donne au tic une période de 10 ms : "
                    "cent tics par seconde réelle. La vitesse, elle, vaut 1,0 par défaut : une "
                    "seconde simulée par seconde réelle. À chaque tic, le moteur ajoute à un "
                    "compte le temps réel écoulé depuis le tic précédent, multiplié par la "
                    "vitesse. Il calcule autant de pas entiers que ce compte contient de "
                    "<code>dt</code>, et garde le reste pour le tic suivant : une fraction de pas "
                    "n'est jamais perdue. Ici, <code>dt</code> vaut 0,01 s, soit 10 ms : "
                    "10 ms × 1,0 ÷ 10 ms donne un pas par tic. Les aiguilles suivent le temps réel, un "
                    "tour par minute."
                    "<br><br>La période du tic fait partie de la <b>configuration du moteur</b> : "
                    "les valeurs qui disent à quelle cadence il avance et livre, sans toucher à la "
                    "simulation. À distinguer d'un réglage de la simulation, comme "
                    "<code>setRate()</code>. Chaque valeur de la configuration a un accesseur et un "
                    "mutateur ; le mutateur est un slot. Les chapitres 1 et 2 en emploient trois."
                    + QStepWalkthrough.DiagramMarker +
                    "Les trois valeurs, avec leur défaut :<br>"
                    "<table border='1' cellspacing='0' cellpadding='3'>"
                    "<tr><th>Valeur</th><th>Mutateur</th><th>Par défaut</th></tr>"
                    "<tr><td>la vitesse, en secondes simulées par seconde réelle</td>"
                    "<td><code>setSpeed(factor)</code></td><td>1,0</td></tr>"
                    "<tr><td>la période du tic</td><td><code>setTickPeriod(milliseconds)</code></td>"
                    "<td>0 : un pas par tic, au plus vite, sans tenir compte de la vitesse</td></tr>"
                    "<tr><td>la période de livraison des instantanés</td>"
                    "<td><code>setDeliveryPeriod(milliseconds)</code></td><td>16 ms, la constante "
                    "<code>DefaultDeliveryPeriod</code> : un peu moins que l'intervalle d'un écran "
                    "à 60 Hz (16,7 ms)</td></tr>"
                    "</table>"
                    "<br><br>La constante <code>DefaultDeliveryPeriod</code> est soulignée dans le "
                    "diagramme : elle appartient à la classe, pas à un moteur. Sa mention "
                    "<code>{readOnly}</code> dit qu'on ne la change pas."
                    "<br><br>La période de livraison ne suit pas les pas : la lecture reçoit au plus "
                    "un instantané toutes les 16 ms. Le <b>flux de livraison</b> dit qui déclenche "
                    "la publication. Avec le flux par défaut, en marche, c'est la livraison : une fois par "
                    "période de livraison, le moteur, du côté de l'interface, demande un instantané "
                    "à son fil, qui le publie entre deux tics. Vous n'avez rien à demander : le "
                    "moteur le fait seul. Les pas faits entre deux livraisons sont calculés, mais ni "
                    "copiés ni montrés ; rien ne s'accumule. Seules les commandes qui publient "
                    "d'elles-mêmes livrent hors de cette cadence (étape « Démarrer »). Le flux "
                    "est la quatrième valeur de la configuration du moteur : la notion 3.4 présente "
                    "les autres flux, et ce qu'ils font des instantanés publiés entre deux "
                    "livraisons."
                ),
                run=self.paceHands,
                diagram=uml_diagram("engine-config-fields"),
                references=[
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(QSimulationEngine, "setTickPeriod")),
                    ("QSimulationEngine.setDeliveryPeriod",
                     edustem_doc_url(QSimulationEngine, "setDeliveryPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La vitesse : setSpeed()",
                explanation=(
                    "Le mutateur <code>setSpeed(1.5)</code> fait passer une seconde et demie simulée "
                    "par seconde réelle : les aiguilles font un tour en 40 s au lieu d'une minute. "
                    "Le tic garde sa période de 10 ms. Chaque tic doit maintenant un pas et demi : "
                    "il en calcule un ou deux, et la fraction passe au tic suivant. En moyenne, 150 "
                    "pas par seconde réelle. La vitesse ne compte que si le tic a une période. "
                    "Dans votre code, on revient à la vitesse par défaut par <code>setSpeed(1.0)</code> ; "
                    "cette page y revient autrement, à l'étape « Une configuration entière »."
                ),
                run=self.speedUpHands,
                references=[("QSimulationEngine.setSpeed", edustem_doc_url(QSimulationEngine, "setSpeed"))],
            ),
            QStepWalkthrough.Step(
                title="La configuration en un objet : config()",
                explanation=(
                    "La méthode <code>config()</code> du moteur rend sa configuration en un seul "
                    "objet, un <code>EngineConfig</code>. C'est une classe de données figée du module "
                    "<code>edustem.pyside6.simulab.core.simulation_contract</code>, celui du contrat. "
                    "Ses quatre champs portent le nom des accesseurs de l'étape « Le temps réel » :<br>"
                    "<table border='1' cellspacing='0' cellpadding='3'>"
                    "<tr><th>Champ</th><th>Valeur</th><th>Défaut</th></tr>"
                    "<tr><td><code>speed</code></td><td>la vitesse, un <code>float</code></td>"
                    "<td>1.0</td></tr>"
                    "<tr><td><code>tickPeriod</code></td><td>la période du tic, en millisecondes"
                    "</td><td>0</td></tr>"
                    "<tr><td><code>deliveryPeriod</code></td><td>la période de livraison, en "
                    "millisecondes</td><td>16</td></tr>"
                    "<tr><td><code>deliveryPolicy</code></td><td>le flux de livraison, un membre de "
                    "l'énumération <code>DeliveryPolicy</code> (notion 3.4)</td>"
                    "<td><code>DeliveryPolicy.OnDemand</code></td></tr>"
                    "</table>"
                    "<br><br>La configuration est à jour dès le retour d'un mutateur : la lecture "
                    "<code>config()</code> du journal montre la vitesse 1,5 et le tic de 10 ms des "
                    "deux étapes précédentes. La classe <code>EngineConfig</code> écrit un membre "
                    "d'énumération comme <code>&lt;DeliveryPolicy.OnDemand: 2&gt;</code> : son nom, "
                    "puis sa valeur."
                    "<br><br>La ligne s'écrit dans le journal, et non dans la lecture : chaque "
                    "instantané livré récrit la lecture."
                ),
                run=self.logConfig,
                diagram=uml_diagram("engine-config"),
                references=[
                    ("QSimulationEngine.config", edustem_doc_url(QSimulationEngine, "config")),
                    ("EngineConfig", edustem_doc_url(EngineConfig)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le défaut à trois niveaux : defaultConfig()",
                explanation=(
                    "La méthode <code>defaultConfig()</code> rend le <b>défaut du moteur</b>, "
                    "la configuration de son départ, un <code>EngineConfig</code> lui aussi. Il ne "
                    "change jamais. Le défaut se décide à trois niveaux :"
                    "<ul>"
                    "<li>le <b>défaut absolu</b>, <code>EngineConfig()</code> : chaque champ à la "
                    "valeur du tableau de l'étape précédente ;</li>"
                    "<li>la <b>configuration proposée par la simulation</b>, par sa méthode "
                    "<code>engineConfig()</code>, un membre facultatif du contrat (notion 1.1). Par "
                    "défaut, elle rend <code>EngineConfig()</code>. Une simulation la redéfinit pour "
                    "proposer sa vitesse et la période de son tic, les deux seuls champs que le "
                    "moteur en retient. Le moteur la lit une seule fois, dans son constructeur, et "
                    "en tire son défaut ;</li>"
                    "<li>la <b>configuration actuelle</b>, <code>config()</code> : le défaut du "
                    "moteur, changé ensuite par les mutateurs.</li>"
                    "</ul>"
                    "Les aiguilles ne redéfinissent pas <code>engineConfig()</code> : le défaut de ce "
                    "moteur est le défaut absolu, que le journal montre. D'où le tic au plus vite de "
                    "l'étape « Démarrer ». Les balles du chapitre 2 proposent leur propre tic "
                    "(notion 2.1)."
                ),
                run=self.logDefaultConfig,
                references=[
                    ("QSimulationEngine.defaultConfig", edustem_doc_url(QSimulationEngine, "defaultConfig")),
                    ("Simulation.engineConfig", edustem_doc_url(Simulation, "engineConfig")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une configuration entière : setConfig()",
                explanation=(
                    "Le slot <code>setConfig(config)</code> donne au moteur une configuration "
                    "entière, un <code>EngineConfig</code>. Le moteur l'applique d'un coup, entre deux "
                    "tics : aucun tic ne tourne avec une partie seulement des nouvelles valeurs. Une "
                    "configuration égale à l'actuelle ne change rien."
                    "<br><br>Une classe de données figée ne se modifie pas. Pour changer un seul "
                    "champ, on en fait une copie : la fonction <code>replace(objet, champ=valeur)</code>, "
                    "du module <code>dataclasses</code> de Python, rend une copie de l'objet où les "
                    "champs nommés ont leur nouvelle valeur. Ici, la vitesse revient à 1,0 ; le tic "
                    "garde ses 10 ms, et les aiguilles un tour par minute."
                    "<br><br>Les mutateurs de l'étape « Le temps réel » font la même chose "
                    "pour un seul champ, et un quatrième, celui du flux, vient en notion 3.4 : "
                    "<code>setSpeed(1.0)</code> aurait suffi ici. Le slot "
                    "<code>setConfig()</code> sert quand plusieurs champs changent ensemble, ou pour "
                    "appliquer une configuration gardée. Ainsi, le slot "
                    "<code>restoreDefaultConfig()</code> fait <code>setConfig(defaultConfig())</code> : "
                    "le retour au défaut du moteur. Cette page ne l'appelle pas : le tic reviendrait "
                    "au plus vite."
                ),
                run=self.restoreHandsSpeed,
                diagram=uml_diagram("engine-config"),
                references=[
                    ("QSimulationEngine.setConfig", edustem_doc_url(QSimulationEngine, "setConfig")),
                    ("dataclasses.replace", _ReplaceUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Modifier la simulation : modify()",
                explanation=(
                    "L'interface n'appelle jamais la simulation : le moteur la possède, et seul "
                    "son fil la touche. Pour la changer, la commande "
                    "<code>modify(modification)</code> transmet une fonction au fil du moteur. Il "
                    "l'exécute entre deux tics, jamais pendant les pas d'un tic, donc jamais au "
                    "milieu d'un pas ; quand le moteur est Arrêté, dès que son fil la reçoit, puis il publie un instantané. C'est une demande, comme "
                    "les autres commandes, qui lève <code>TypeError</code> tout de suite si elle ne "
                    "reçoit pas une fonction."
                    + QStepWalkthrough.DiagramMarker +
                    "L'annotation <code>Callable[[Sim], object]</code> désigne une fonction qui "
                    "reçoit un argument, la simulation du moteur, et rend n'importe quoi. Ici, "
                    "<code>Sim</code>, le paramètre de type du moteur (étape « Construire le "
                    "moteur »), vaut <code>MultiClockHand</code>. Le vérificateur de types sait "
                    "donc que la fonction recevra une <code>MultiClockHand</code>, et vérifie "
                    "qu'elle appelle une méthode qui existe, comme <code>setRate()</code>. Le "
                    "paramètre <code>reset</code>, à nommer, réinitialise la simulation et l'horloge "
                    "du moteur juste après la modification, dans la même demande (notion 3.6). Cet "
                    "argument n'a rien à voir avec la métadonnée <code>reset</code> d'un paramètre "
                    "(notion 2.1). "
                    "Comme <code>reset()</code>, il arrête alors les tics : le moteur passe à "
                    "l'état de marche Arrêté, et émet <code>simulationReset</code>."
                    "<br><br>Ici, un <code>lambda</code> appelle <code>setRate()</code>, le "
                    "réglage de la simulation de la notion 1.1 : les aiguilles tournent alors à "
                    "rebours. La fonction s'exécute plus tard, dans le fil du moteur, quand "
                    "<code>reverseHands()</code> est déjà terminée. Elle se sert pourtant de la "
                    "variable locale <code>rate</code> : une fonction garde l'accès aux variables "
                    "de la méthode où elle est écrite, ce qu'on appelle une <b>capture</b>. Elle "
                    "garde la variable, et non sa valeur : elle la lit quand elle s'exécute. Ici, "
                    "<code>rate</code> ne change plus. Le piège d'une variable qui change "
                    "entre-temps vient à la notion 3.3."
                    "<br><br>Deux règles valent pour toute modification. D'abord, elle ne capture "
                    "jamais un widget : elle s'exécute dans le fil du moteur, et seul le fil de "
                    "l'interface touche un widget. Écrire <code>self.rate</code> capturerait "
                    "<code>self</code>, la page, un widget : d'où la variable locale "
                    "<code>rate</code>. Ensuite, elle n'appelle aucune méthode du moteur. L'objet "
                    "<code>QSimulationEngine</code> vit dans le fil de l'interface (étape « Recevoir "
                    "les instantanés ») : seul ce fil appelle ses méthodes. Le fil du moteur, lui, "
                    "n'exécute que la simulation et ses modifications. "
                    "Ce qui se passe quand une modification lève une exception : notion 3.6."
                    "<br><br>Dans votre code, on revient au sens horaire par "
                    "<code>modify(lambda simulation: simulation.setRate(6.0))</code> ; cette page "
                    "ne le fait pas."
                ),
                run=self.reverseHands,
                diagram=uml_diagram("engine-modify"),
                references=[("QSimulationEngine.modify", edustem_doc_url(QSimulationEngine, "modify"))],
            ),
            QStepWalkthrough.Step(
                title="À vous : les commandes",
                explanation=(
                    "Trois boutons (<code>QPushButton</code>) : « Démarrer ou mettre en pause », « Un "
                    "pas » et « Réinitialiser » (<code>self.toggleButton</code>, "
                    "<code>self.stepButton</code>, <code>self.resetButton</code>). La méthode "
                    "<code>connectControls()</code> relie leur signal <code>clicked</code> "
                    "directement aux slots du moteur, <code>togglePause()</code>, "
                    "<code>stepOnce()</code> et <code>reset()</code> : aucun slot intermédiaire "
                    "n'est nécessaire."
                    "<br><br>Mettez le moteur en pause, puis faites quelques pas : le temps avance de "
                    "0,01 s par pas. « Un pas » est ignoré tant que le moteur est en marche. "
                    "Réinitialisez, puis faites un pas : l'horloge du moteur repart de zéro. Les aiguilles "
                    "tournent toujours à rebours, depuis l'étape « Modifier la simulation » : la "
                    "lecture affiche des angles de 359.9, "
                    "89.9, 179.9 et 269.9, juste avant les quatre quarts. Les aiguilles ont reculé d'un pas, car <code>reset()</code> restaure "
                    "l'état, pas le réglage de la simulation. Le journal suit "
                    "chaque changement d'état de marche."
                    "<br><br>La dernière ligne de <code>connectControls()</code> branche aussi le "
                    "journal sur le signal <code>simulationReset</code> (étape « Démarrer »), par le "
                    "slot <code>logReset()</code>. À chaque « Réinitialiser », le journal reçoit "
                    "<code>simulationReset</code>, puis la lecture montre l'état initial : son "
                    "instantané arrive juste après le signal. Si le moteur était en marche, la ligne "
                    "de l'état de marche Arrêté arrive juste avant ou juste après ; s'il était déjà "
                    "arrêté, il n'y en a pas."
                ),
                run=self._exploreCommands,
                codeSource=(self.connectControls, self.logReset),
                references=[
                    ("QSimulationEngine.togglePause", edustem_doc_url(QSimulationEngine, "togglePause")),
                    ("QSimulationEngine.stepOnce", edustem_doc_url(QSimulationEngine, "stepOnce")),
                    ("QPushButton", qt_doc_url("QtWidgets", "QPushButton")),
                ],
            ),
        ]
