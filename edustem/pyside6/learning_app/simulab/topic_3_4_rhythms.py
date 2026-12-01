"""Notion 3.4 : les rythmes et les flux du moteur, choisis sur l'application du trafic.

La page assemble l'application du trafic (notion 3.1), puis change ses
rythmes : la période du tic et la vitesse, la période de livraison, et le
flux de livraison. Un journal suit chaque changement de réglage du moteur
(`settingsChanged`), et la lecture compte les voitures arrêtées à chaque pas
reçu, en flux synchrone.

Étapes couvertes : récapitulatif, l'application du trafic ; les trois
rythmes et un tic long ; `settingsChanged` ; la livraison au rythme de
l'écran, un choix, et le piège de l'écran inconnu ; le flux tiré, le
défaut ; une livraison trop lente, en flux tiré ; un pas lourd en flux
tiré ; le flux poussé, sur ce pas lourd ; le flux synchrone, de retour au
trafic de la notion, et les trois flux côte à côte. L'étape « À vous »
offre les trois réglages du moteur dans le panneau, et une liste des flux.

Code propre à la notion, au niveau du module : `HeavyTraffic`, un trafic au
pas lourd exprès.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, lui
rend son réglage offert et son contenu par défaut, arrête et détruit les
moteurs, puis remplace la vue par une vue neuve, créée par la méthode
montrée `createView()`.

Chaque étape est une méthode de `QTopicRhythmsTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import time
from typing import override

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QTextEdit, QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine, periodForRate
from ...simulation.core.simulation_contract import Snapshot
from ...simulation.examples.traffic.q_traffic_view import QTrafficView
from ...simulation.examples.traffic.traffic import Traffic, TrafficState
from ...simulation.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The three rhythms of the engine (checked in q_simulation_engine.py: setSpeed, runTick, __restartDelivery).
_RhythmsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Réglage, unité</th><th>Fil qui l'applique</th><th>Ce qu'il change</th>"
    "<th>Par défaut</th><th>Quand le changer</th></tr>"
    "<tr><td>période du tic, en millisecondes, <code>setTickPeriod()</code></td><td>le fil "
    "du moteur</td><td>la fréquence des tics ; chaque tic calcule les pas dus au temps écoulé fois la "
    "vitesse</td><td>0 ms : un pas par tic, au plus vite ; sans période, aucun temps écoulé ne "
    "règle les pas, et la vitesse ne compte pas</td>"
    "<td>pour suivre la montre</td></tr>"
    "<tr><td>vitesse, en secondes simulées par seconde réelle, <code>setSpeed()</code></td><td>le "
    "fil du moteur</td><td>le rythme du temps simulé ; à 0, un moteur en marche reste en marche sans "
    "avancer</td><td>1,0 : le temps réel, si le tic est réglé</td><td>pour accélérer ou ralentir le phénomène</td></tr>"
    "<tr><td>période de livraison, en millisecondes, <code>setDeliveryPeriod()</code></td>"
    "<td>le fil de l'interface</td><td>la fréquence des livraisons ; ce qu'elle règle exactement "
    "dépend du flux (étape « Le flux tiré »)</td><td>16 ms : environ 60 "
    "livraisons par seconde</td><td>pour suivre un écran plus rapide (étape « La livraison au "
    "rythme de l'écran »)</td></tr>"
    "</table>"
)

# The three flows side by side (checked in q_simulation_engine.py: runTick, deliverOnDemand, __publish,
# __restartDelivery, __pollDelivery, __deliverNotifiedSnapshot).
_FlowsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Terme</th><th>Nom</th><th>Qui déclenche la copie</th><th>Rôle de la période de "
    "livraison</th><th>Quand le choisir</th></tr>"
    "<tr><td>tiré</td><td><code>DeliveryPolicy.OnDemand</code> (défaut)</td><td>l'interface, par "
    "une demande à chaque période ; le moteur copie entre deux tics</td><td>le rythme des demandes ; "
    "0 : une demande dès la livraison précédente</td><td>presque toujours : on ne copie que ce qui "
    "sera livré</td></tr>"
    "<tr><td>poussé</td><td><code>DeliveryPolicy.Latest</code></td><td>le moteur, après chaque tic "
    "qui a fait un pas</td><td>le rythme auquel l'interface prend la dernière copie ; 0 : la "
    "dernière copie dès que l'interface est libre</td><td>un pas lourd et un état léger : la livraison n'attend pas la fin du "
    "tic en cours</td></tr>"
    "<tr><td>synchrone</td><td><code>DeliveryPolicy.Lockstep</code></td><td>le moteur, après "
    "chaque pas, puis l'attente de l'accusé de réception</td><td>aucun : le tic dicte la "
    "livraison</td><td>l'interface doit recevoir chaque pas : une statistique, un "
    "enregistrement</td></tr>"
    "</table>"
)


class HeavyTraffic(Traffic):
    """Lourd exprès : le trafic dont chaque pas dure au moins 150 ms."""

    @override
    def step(self) -> None:
        """Attend 150 ms, au lieu d'un calcul lourd, puis fait le pas de l'exemple."""
        time.sleep(0.150)
        super().step()


class QTopicRhythmsTab(QWidget):
    """Onglet de la notion 3.4 : choisir les rythmes et le flux du moteur, sur l'application du trafic.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur du trafic, créé par le récapitulatif et remplacé
            par `useSimulation`, ou None avant lui.
        receivedSteps, stoppedTotal: Les pas reçus et la somme de leurs
            voitures arrêtées, depuis l'étape du flux synchrone, ou None
            avant elle.
        view: La vue du trafic, créée par `createView` ; remplacée par une
            vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        journal: Le journal des réglages, un `QTextEdit` en lecture seule,
            caché jusqu'à l'étape « Suivre un réglage ».
        readout: La lecture sous la vue (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        policyCombo: La liste des flux, chaque choix portant un membre de
            `QSimulationEngine.DeliveryPolicy`.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Rythmes et flux"
    TabToolTip = "setTickPeriod, setSpeed, setDeliveryPeriod, setDeliveryPolicy et settingsChanged, sur le trafic"
    RecommendedPanelWidth = 740
    Objective = (
        "Choisir la période du tic, la vitesse, la période de livraison et le flux selon ce que "
        "l'application doit montrer, et suivre leurs changements."
    )
    KeyConcepts = [
        "Trois rythmes : le tic et la vitesse font les pas, la livraison les montre.",
        "Un tic long calcule les mêmes pas d'un coup : le mouvement avance par sauts.",
        "Un réglage du moteur s'annonce tout de suite, dans le fil de l'interface.",
        "Suivre l'écran est un choix ; un écran de fréquence inconnue garde la livraison par défaut.",
        "Une livraison plus lente que l'écran fait saccader la vue, sans ralentir le calcul.",
        "Le flux dit qui déclenche la copie : l'interface en flux tiré, le défaut ; le moteur en flux poussé.",
        "La période de livraison rythme les demandes en flux tiré, et la prise de la dernière copie en flux poussé.",
        "Avec un pas lourd, le flux tiré livre à la fin des pas, à intervalles irréguliers ; le flux poussé "
        "livre à sa période.",
        "Les flux tiré et poussé livrent le dernier état et peuvent sauter des pas ; le flux synchrone livre chaque pas.",
    ]
    KeyApis = [
        "QSimulationEngine.speed", "QSimulationEngine.setSpeed", "QSimulationEngine.tickPeriod",
        "QSimulationEngine.setTickPeriod", "QSimulationEngine.deliveryPeriod",
        "QSimulationEngine.setDeliveryPeriod", "QSimulationEngine.settingsChanged",
        "QSimulationEngine.DeliveryPolicy", "QSimulationEngine.deliveryPolicy",
        "QSimulationEngine.setDeliveryPolicy", "TrafficState.stopped_count",
        "QSimulationControlPanel.setVisibleSettings", "QSimulationControlPanel.refreshRate",
        "QSimulationEngine.DefaultDeliveryPeriod",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None
        self.receivedSteps: int | None = None
        self.stoppedTotal: int | None = None

        self.createView()
        self.createPanel()
        self.journal = QTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setVisible(False)
        self.readout = QReadoutLabel()
        # The control of the « À vous » step: created once, hidden, connected by connectControls().
        # Its start value is the flow the earlier steps leave: synchronous.
        Policy = QSimulationEngine.DeliveryPolicy
        self.controls = QControlPanel()
        self.policyCombo = self.controls.addComboBox("Flux", [
            ("tiré : OnDemand", Policy.OnDemand), ("poussé : Latest", Policy.Latest),
            ("synchrone : Lockstep", Policy.Lockstep),
        ], currentIndex=2)

        # The view on top, over the whole width: the diagram needs it. Below, the panel, then the
        # journal, the readout and the control.
        contentColumn = QWidget()
        self.contentLayout = QVBoxLayout(contentColumn)
        self.contentLayout.addWidget(self.view, 1)
        bottomRow = QHBoxLayout()
        bottomRow.addWidget(self.panel)
        rightColumn = QVBoxLayout()
        rightColumn.addWidget(self.journal, 1)
        rightColumn.addWidget(self.readout)
        rightColumn.addWidget(self.controls)
        rightColumn.addStretch(0)
        bottomRow.addLayout(rightColumn, 1)
        self.contentLayout.addLayout(bottomRow)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Remet la liste et le panneau à leur défaut, arrête les moteurs, remplace la vue, vide le reste."""
        self.controls.resetControls()
        self.panel.setEngine(None)
        self.panel.setView(None)
        self.panel.setVisibleSettings(QSimulationControlPanel.Setting.Speed)
        self.panel.setDetail(QSimulationControlPanel.Detail.Partial)
        shutDownEngines(self)
        self.engine = None
        self.receivedSteps = None
        self.stoppedTotal = None
        oldView = self.view
        self.createView()
        self.contentLayout.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.journal.clear()
        self.journal.setVisible(False)
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createView(self) -> None:
        """Crée la vue du trafic, vide (notion 3.1)."""
        self.view = QTrafficView()

    def createPanel(self) -> None:
        """Crée le panneau de commande, sans moteur : il reste inactif (notion 1.3)."""
        self.panel = QSimulationControlPanel()

    def setUpTraffic(self) -> None:
        """Crée le moteur du trafic, puis branche la vue et le panneau.

        Fait ensuite compter les images, puis règle le tic.
        """
        self.engine = QSimulationEngine(Traffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)
        self.engine.setTickPeriod(periodForRate(60.0))

    def stretchTicks(self) -> None:
        """Passe à vingt secondes simulées par seconde, avec un tic d'une seconde.

        Démarre ensuite le moteur.
        """
        self.engine.setSpeed(20.0)
        self.engine.setTickPeriod(1000)
        self.engine.start()

    def connectSettings(self) -> None:
        """Branche le journal sur les changements de réglage du moteur.

        Y écrit ensuite les réglages courants.
        """
        self.engine.settingsChanged.connect(self.logSettings)
        self.logSettings()

    @Slot()
    def logSettings(self) -> None:
        """Ajoute au journal les quatre réglages demandés au moteur."""
        self.journal.append(f"speed() -> {self.engine.speed()} ; "
                            f"tickPeriod() -> {self.engine.tickPeriod()} ; "
                            f"deliveryPeriod() -> {self.engine.deliveryPeriod()} ; "
                            f"deliveryPolicy() -> {self.engine.deliveryPolicy()}")

    def _connectSettingsAndShowJournal(self) -> None:
        """Branche le journal, puis le montre."""
        self.connectSettings()
        self.journal.show()

    def matchScreen(self) -> None:
        """Livre au rythme de l'écran, s'il est plus rapide que le défaut.

        Sinon, rend à la livraison sa période par défaut.
        """
        period = periodForRate(self.panel.refreshRate())
        if 0 < period < QSimulationEngine.DefaultDeliveryPeriod:
            self.engine.setDeliveryPeriod(period)
        else:
            self.engine.setDeliveryPeriod(QSimulationEngine.DefaultDeliveryPeriod)

    def pullOnDemand(self) -> None:
        """Demande le flux tiré, celui par défaut.

        L'interface demande une copie à chaque période de livraison.
        """
        self.engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.OnDemand)

    def deliverSlowly(self) -> None:
        """Rend au tic la période de la fenêtre.

        Ne livre ensuite plus que cinq instantanés par seconde.
        """
        self.engine.setTickPeriod(periodForRate(60.0))
        self.engine.setDeliveryPeriod(200)

    def useSimulation(self, simulation: Traffic) -> None:
        """Arrête et détruit le moteur, puis en crée un neuf sur *simulation*.

        Le moteur neuf est branché comme avant, journal compris.
        """
        self.engine.shutdown()
        self.engine.deleteLater()
        self.engine = QSimulationEngine(simulation, self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.connectSettings()

    def runHeavyTraffic(self) -> None:
        """Montre les cadences, puis fait tourner le trafic lourd à ×6.

        Le tic reprend la période de la fenêtre. La livraison a lieu toutes les 200 ms.
        """
        Block = QSimulationControlPanel.Block
        self.panel.setVisibleBlocks(
            Block.Simulation | Block.EffectiveSpeed | Block.Loads | Block.Rates
        )
        self.useSimulation(HeavyTraffic())
        self.engine.setSpeed(6.0)
        self.engine.setTickPeriod(periodForRate(60.0))
        self.engine.setDeliveryPeriod(200)
        self.engine.start()

    def pushLatest(self) -> None:
        """Passe au flux poussé : une copie après chaque tic qui a fait un pas."""
        self.engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Latest)

    def followEveryStep(self) -> None:
        """Rend le trafic de la notion, à ×20, en flux synchrone.

        Fait un pas par seconde, et compte les voitures arrêtées.
        """
        self.useSimulation(Traffic())
        self.engine.setSpeed(20.0)
        self.receivedSteps = 0
        self.stoppedTotal = 0
        self.engine.snapshotReady.connect(self.countStoppedCars)
        self.engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Lockstep)
        self.engine.setTickPeriod(1000)
        self.engine.start()

    @Slot(Snapshot)
    def countStoppedCars(self, snapshot: Snapshot[TrafficState]) -> None:
        """Ajoute les voitures arrêtées du pas, puis écrit leur moyenne par pas reçu."""
        self.receivedSteps += 1
        self.stoppedTotal += snapshot.state.stopped_count()
        self.readout.setText(f"snapshot.step_count -> {snapshot.step_count}\n"
                             f"self.receivedSteps -> {self.receivedSteps}\n"
                             f"self.stoppedTotal / self.receivedSteps -> "
                             f"{self.stoppedTotal / self.receivedSteps:.1f}")

    def connectControls(self) -> None:
        """Offre les trois réglages du moteur dans le panneau.

        Relie ensuite la liste des flux à son slot.
        """
        Setting = QSimulationControlPanel.Setting
        self.panel.setVisibleSettings(
            Setting.Speed | Setting.TickPeriod | Setting.DeliveryPeriod
        )
        self.policyCombo.currentIndexChanged.connect(self.applyPolicy)

    @Slot()
    def applyPolicy(self) -> None:
        """Applique au moteur le flux choisi dans la liste."""
        self.engine.setDeliveryPolicy(self.policyCombo.currentData())

    def _exploreRhythms(self) -> None:
        """Offre les réglages et connecte la liste, puis la révèle."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Engine = QSimulationEngine
        Panel = QSimulationControlPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : l'application du trafic",
                explanation=(
                    "Rien de nouveau : l'application du trafic, assemblée comme en notion 3.1."
                    "<ul>"
                    "<li>La vue, créée avec la page par <code>createView()</code>, et le panneau "
                    "de commande, par <code>createPanel()</code>, sans moteur ;</li>"
                    "<li>la méthode <code>setUpTraffic()</code> : le moteur, la vue branchée dans la même "
                    "méthode, le panneau, <code>setView()</code> pour compter les images, puis le "
                    "tic à 60 Hz ; la livraison "
                    "garde son défaut, 16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Cette notion change les trois rythmes du moteur, la période du tic, la vitesse "
                    "et la période de livraison, puis le flux. Le moteur est arrêté."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QSimulationEngine", edustem_doc_url(Engine))],
            ),
            QStepWalkthrough.Step(
                title="Les trois rythmes ; un tic long",
                explanation=(
                    "Trois réglages du moteur font ses rythmes. Chacun a un accesseur, qui rend la "
                    "valeur demandée, et un mutateur, qui est un slot." + QStepWalkthrough.DiagramMarker +
                    "Ce que chacun change, et quand le changer :<br>" + _RhythmsTable +
                    "<br><br>Le code passe à ×20, allonge le tic à 1000 ms, puis démarre le moteur. "
                    "Un pas du trafic vaut une seconde simulée (<code>dt</code>, notion 3.1). "
                    "Chaque tic calcule alors les vingt pas d'une seconde réelle d'un coup : le "
                    "diagramme avance par sauts de vingt rangs, une fois par seconde, et les "
                    "voitures de l'anneau sautent d'autant. Au tic de 17 ms, les mêmes vingt pas "
                    "s'étalent sur la seconde : un tic ne couvre que 0,34 s simulée, moins d'un "
                    "pas, et le moteur reporte ce reste au tic suivant. Il fait ainsi un pas tous "
                    "les trois tics environ. Un tic court ne calcule pas plus : il répartit le "
                    "calcul."
                    "<br><br>Revenir : le code de l'étape « Une livraison trop lente » rend au tic sa "
                    "période, <code>setTickPeriod(periodForRate(60.0))</code>."
                ),
                run=self.stretchTicks,
                diagram=uml_diagram("engine-rhythms"),
                references=[
                    ("QSimulationEngine.tickPeriod", edustem_doc_url(Engine, "tickPeriod")),
                    ("QSimulationEngine.speed", edustem_doc_url(Engine, "speed")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Suivre un réglage : settingsChanged",
                explanation=(
                    "Le signal <code>settingsChanged</code> du moteur, sans argument, annonce "
                    "chaque réglage du moteur demandé : la vitesse, une période, ou le flux, qui "
                    "décide qui déclenche la copie de l'état (étape « Le flux tiré »). Il est "
                    "émis tout de suite, dans le fil de l'interface, pendant l'appel du mutateur. Un "
                    "réglage qui touche le fil du moteur, comme la vitesse, le tic ou le flux, s'y "
                    "applique ensuite, au tour suivant de sa boucle d'événements. La période de "
                    "livraison, qui règle le fil de l'interface, est déjà appliquée quand le signal "
                    "part. Dès l'appel, les accesseurs rendent la valeur demandée. Seul <code>settingsChanged</code> part pendant l'appel "
                    "d'un mutateur : aucune livraison n'arrive pendant l'appel d'un réglage. Un "
                    "slot connecté à <code>settingsChanged</code> lit les accesseurs, jamais un "
                    "instantané : un instantané ne porte pas les réglages du moteur, et leur effet "
                    "ne se voit qu'aux instantanés suivants. Le "
                    "panneau se sert de ce signal pour suivre les réglages faits par programme."
                    "<br><br>Le <b>journal</b> (<code>self.journal</code>, notion 1.2) réapparaît "
                    "sous la vue. Le slot <code>logSettings()</code> y ajoute une ligne par "
                    "annonce, avec les quatre réglages. Le quatrième, <code>deliveryPolicy()</code>, "
                    "rend le flux demandé : <code>DeliveryPolicy.OnDemand</code>, le flux tiré, le "
                    "défaut (étape « Le flux tiré »). "
                    "La méthode <code>connectSettings()</code> écrit aussi la ligne des réglages "
                    "courants : le signal n'annonce que les changements qui suivent."
                    "<br><br><i>Essai</i> : changez la vitesse dans le panneau. Chaque valeur "
                    "ajoute une ligne : le panneau passe, lui aussi, par "
                    "<code>setSpeed()</code>. L'étape suivante rejoue tout depuis le début : elle "
                    "repart de ×20."
                ),
                run=self._connectSettingsAndShowJournal,
                codeSource=(self.connectSettings, self.logSettings),
                references=[
                    ("QSimulationEngine.settingsChanged", edustem_doc_url(Engine, "settingsChanged")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La livraison au rythme de l'écran : un choix",
                explanation=(
                    "La livraison a une période par défaut de 16 ms, la constante "
                    "<code>DefaultDeliveryPeriod</code> du moteur (notion 1.2) : un peu moins que "
                    "l'intervalle d'un écran à 60 Hz, 16,7 ms. L'écran ne montre qu'une image par "
                    "rafraîchissement : une livraison plus fréquente ne se verrait pas, et un état "
                    "lourd en paierait la copie. Ce défaut convient donc aux écrans à 60 Hz, les plus courants. "
                    "Un écran plus rapide, à 120 ou 144 Hz, peut montrer plus d'images : la "
                    "livraison peut alors suivre sa fréquence. C'est un choix, et non une "
                    "obligation."
                    "<br><br>La méthode <code>refreshRate()</code> du panneau rend la fréquence de "
                    "l'écran de sa fenêtre, en hertz, ou 0 si elle est inconnue. Le panneau la relit "
                    "à son premier affichage, puis chaque fois que la fenêtre passe sur un autre "
                    "écran. La fonction "
                    "<code>periodForRate()</code> (notion 2.3), dont le code est rappelé, la "
                    "convertit en période : 1000 divisé par la fréquence, arrondi au plus proche "
                    "par <code>round()</code>. Elle rend 8 ms à 120 Hz, 7 ms à 144 Hz, "
                    "mais 17 ms à 60 Hz : la livraison serait alors un peu plus lente que l'écran, "
                    "qui montrerait de temps en temps deux fois la même image. Le code ne suit donc "
                    "l'écran que si sa période est plus courte que le défaut : au-delà d'environ "
                    "64,5 Hz, comme 75, 120 ou 144 Hz. La ligne <code>&gt;&gt;&gt;</code> de la "
                    "docstring montre trois appels, réunis dans un tuple, puis les trois valeurs "
                    "rendues."
                    "<br><br>Qui agit ? Le panneau connaît l'écran, le moteur non. Le panneau ne "
                    "change jamais de lui-même la période du moteur. Seule la méthode "
                    "<code>matchScreen()</code> de cette page le fait, et le code l'appelle une seule "
                    "fois, à cette étape. Si la fenêtre passe ensuite sur un autre écran, "
                    "<code>refreshRate()</code> rend la nouvelle fréquence, mais la livraison garde "
                    "sa période. Cette page ne suit pas ce changement. Une application qui veut le "
                    "suivre rappelle <code>matchScreen()</code> chaque fois que sa fenêtre change "
                    "d'écran."
                    "<br><br><b>Le piège de l'écran inconnu.</b> L'appel <code>periodForRate(0)</code> "
                    "rend 0, et une période de livraison nulle livre aussi souvent que possible : le "
                    "moteur pourrait copier l'état bien plus souvent que l'écran ne le montre. La "
                    "condition <code>0 &lt; period</code> écarte ce cas : la livraison garde son "
                    "défaut. Le journal montre la période retenue."
                ),
                run=self.matchScreen,
                codeSource=(periodForRate, self.matchScreen),
                references=[
                    ("QSimulationControlPanel.refreshRate", edustem_doc_url(Panel, "refreshRate")),
                    ("QSimulationEngine.setDeliveryPeriod", edustem_doc_url(Engine, "setDeliveryPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le flux tiré : OnDemand",
                explanation=(
                    "Le <b>flux</b> de livraison dit qui déclenche la copie de l'état. L'énumération "
                    "<code>DeliveryPolicy</code> est imbriquée dans <code>QSimulationEngine</code>, "
                    "comme <code>State</code> (notion 1.2) : son plan la montre seule, avec ses trois "
                    "membres, un par flux. La méthode <code>deliveryPolicy()</code> rend le flux "
                    "demandé. La méthode <code>setDeliveryPolicy(policy)</code> le change ; elle "
                    "lève <code>TypeError</code> si <code>policy</code> n'est pas un membre de "
                    "<code>DeliveryPolicy</code>." + QStepWalkthrough.DiagramMarker +
                    "Le flux par défaut est le <b>flux tiré</b>, <code>DeliveryPolicy.OnDemand</code> : "
                    "l'interface tire les instantanés vers elle, en trois temps."
                    "<ol>"
                    "<li>À chaque période de livraison, le fil de l'interface envoie une demande au "
                    "fil du moteur, s'il n'en attend pas déjà une.</li>"
                    "<li>Le fil du moteur la sert entre deux tics. S'il a fait un pas depuis la "
                    "dernière copie, il copie l'état aussitôt ; sinon, à la fin du prochain tic qui "
                    "fait un pas. L'instantané est alors prêt.</li>"
                    "<li>Le fil de l'interface le livre au tour suivant de sa boucle d'événements : "
                    "<code>snapshotReady</code> est émis.</li>"
                    "</ol>"
                    "En flux tiré, la période de livraison règle donc le rythme des demandes. Chaque "
                    "copie est livrée, aucune n'est perdue. L'instantané livré porte l'état figé du "
                    "dernier pas calculé au moment de la copie. Une période de 0 envoie une nouvelle "
                    "demande dès la livraison précédente : au plus vite, une copie à la fois."
                    "<br><br>Le code demande ce flux, bien qu'il soit le défaut : le journal reçoit "
                    "une ligne, et rien ne change à l'écran."
                ),
                run=self.pullOnDemand,
                diagram=uml_diagram("engine-delivery-policy"),
                references=[
                    ("QSimulationEngine.DeliveryPolicy", edustem_doc_url(Engine, "DeliveryPolicy")),
                    ("QSimulationEngine.setDeliveryPolicy", edustem_doc_url(Engine, "setDeliveryPolicy")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une livraison trop lente",
                explanation=(
                    "Le tic reprend la période de la fenêtre du trafic (notion 3.1), 17 ms : les vingt pas "
                    "de chaque seconde s'étalent de nouveau. La livraison passe ensuite à 200 ms. Le "
                    "journal reçoit une ligne par réglage."
                    "<br><br>En flux tiré, l'interface envoie donc cinq demandes par seconde. Le fil "
                    "du moteur sert chacune dès qu'il est libre, entre deux tics : sur cette route, où "
                    "un pas coûte peu, presque aussitôt. L'instantané est prêt juste après la "
                    "demande, et livré dans la foulée. Le fil du moteur ne copie l'état que cinq fois "
                    "par seconde, mais il fait vingt pas : la vue n'en voit qu'un sur quatre, le plus "
                    "récent au moment de chaque demande. Aucune copie n'est perdue, mais trois pas "
                    "sur quatre ne sont jamais copiés : ce sont des pas sautés."
                    "<br><br>Le diagramme avance par sauts de quatre rangs, cinq fois par seconde, et "
                    "l'anneau saccade. Le calcul garde son rythme : la livraison ne règle que ce que "
                    "l'interface reçoit. Une livraison nettement plus lente que l'écran se voit. Plus "
                    "rapide que l'écran, elle ne se verrait pas (étape « La livraison au rythme de "
                    "l'écran »)."
                    "<br><br>Revenir : <code>setDeliveryPeriod(QSimulationEngine."
                    "DefaultDeliveryPeriod)</code>. La page ne le fait pas : l'étape suivante part "
                    "de ces 200 ms."
                ),
                run=self.deliverSlowly,
                references=[
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(Engine, "setTickPeriod")),
                    ("QSimulationEngine.setDeliveryPeriod", edustem_doc_url(Engine, "setDeliveryPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un pas lourd en flux tiré",
                explanation=(
                    "Sur la route de la notion, un pas coûte peu : le fil du moteur sert chaque "
                    "demande presque aussitôt. Un pas lourd change cela. Le fil du moteur ne fait "
                    "qu'une chose à la fois : une demande qui arrive pendant un pas attend au moins "
                    "la fin de ce pas. En flux tiré, une copie ne se fait donc qu'à la fin d'un pas, "
                    "et l'instantané n'est prêt qu'à ce moment. Avec un pas lourd, les livraisons "
                    "suivent le rythme des pas, et non plus la période de livraison."
                    "<br><br>Le code fait tourner un trafic lourd, dont chaque pas dure 150 ms, à "
                    "×6, au tic de la fenêtre, 17 ms, avec la livraison à 200 ms. Il démarre le "
                    "moteur neuf, en flux tiré. Six pas de 150 ms par seconde : le fil du moteur "
                    "calcule 900 ms sur 1000. La part <b>Compute</b> de la barre <b>Load</b> (notion "
                    "1.3), le calcul du fil du moteur, approche donc 90 %. La pastille ronde, à côté "
                    "de la barre, passe à l'orange : elle signale une charge élevée, au-dessus de "
                    "70 %, et c'est voulu ici (notion 3.5). "
                    "Le moteur suit encore la vitesse demandée, puisque des pas de 150 ms en "
                    "permettent jusqu'à 6,7 par seconde."
                    "<br><br>Un tic dû pendant un pas attend la fin de ce pas. À ×6, ce tic ne doit que "
                    "0,9 s simulée, moins d'un pas : il ne fait rien, et le pas suivant "
                    "attend le tic d'après. Un pas finit donc environ toutes les 170 ms : le pas "
                    "lui-même, puis l'attente de ce tic. L'interface envoie une demande toutes les 200 ms, et "
                    "presque toutes arrivent pendant un pas : chacune est servie à la fin de ce pas. "
                    "Six fins de pas par seconde pour cinq demandes : une fin de pas sur six ne "
                    "trouve aucune demande en attente, et ne livre rien. Mesuré sur la machine de "
                    "mise au point : d'une livraison à la suivante, 170 ms, parfois 340, jamais 200. "
                    "Les livraisons sont irrégulières."
                    "<br><br>Pour le voir, le code ajoute d'abord le bloc des cadences, "
                    "<code>Block.Rates</code>, par <code>setVisibleBlocks()</code> (notion 1.3) ; "
                    "les trois autres blocs sont ceux du niveau par défaut, "
                    "<code>Detail.Partial</code>. Suivez la ligne <b>Snapshots/s</b> pendant "
                    "quelques secondes. Elle divise le nombre d'instantanés livrés par le temps "
                    "qu'ils couvrent, une demi-seconde au moins : selon les intervalles qui y "
                    "tombent, elle lit 4, 5 ou 6, au lieu de tenir 5. La ligne <b>Steps/s</b> donne 6, et, entre "
                    "parenthèses (<b>expected</b>), les pas attendus de la vitesse demandée : 6 "
                    "aussi. Les lignes <b>Frames/s</b>, les images dessinées par seconde, et "
                    "<b>Steps per snapshot</b>, les pas par instantané livré, ne servent pas ici. Les cadences restent affichées jusqu'à la fin de la notion. Revenir au "
                    "niveau par défaut : <code>setDetail(QSimulationControlPanel.Detail.Partial)</code>. "
                    "Revenir au trafic de la notion : l'étape « Le flux synchrone » le fait, par "
                    "<code>useSimulation(Traffic())</code>."
                    "<br><br><i>Pour l'exemple</i> : la classe <code>HeavyTraffic</code> est lourde "
                    "exprès. Elle hérite de <code>Traffic</code> et redéfinit <code>step()</code>, "
                    "la méthode du contrat qui fait un pas (notion 1.1). Elle attend 150 ms, puis fait "
                    "le pas de l'exemple par <code>super().step()</code>. La fonction "
                    "<code>time.sleep(seconds)</code>, du module <code>time</code>, suspend le fil "
                    "qui l'appelle pendant <code>seconds</code> secondes, et ne rend rien. Elle "
                    "tient lieu d'un calcul de 150 ms, de même durée sur toute machine. Un vrai "
                    "calcul en Python occuperait en plus le verrou global de Python, que la notion "
                    "3.5 présente. Changer de simulation demande un moteur neuf : la méthode "
                    "<code>useSimulation(simulation)</code> arrête l'ancien par <code>shutdown()</code> "
                    "(notion 2.3, détails en 3.7), le détruit par <code>deleteLater()</code>, comme "
                    "<code>applyWiring()</code> en 2.3, puis en crée un neuf, rebranché comme au "
                    "récapitulatif, journal compris. Le moteur neuf part de ses réglages par "
                    "défaut, que le journal écrit, dont le flux tiré. Le compte des images reste "
                    "branché, par <code>setView()</code> : il relie la vue au panneau, sans passer "
                    "par le moteur."
                ),
                run=self.runHeavyTraffic,
                codeSource=(HeavyTraffic, self.useSimulation, self.runHeavyTraffic),
                references=[
                    ("QSimulationEngine.shutdown", edustem_doc_url(Engine, "shutdown")),
                    ("QSimulationControlPanel.setVisibleBlocks", edustem_doc_url(Panel, "setVisibleBlocks")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le flux poussé : Latest",
                explanation=(
                    "Dans le <b>flux poussé</b>, <code>DeliveryPolicy.Latest</code>, le fil du moteur "
                    "pousse les copies vers l'interface, sans attendre de demande. Les deux fils y "
                    "travaillent chacun à son rythme."
                    "<ol>"
                    "<li>Après chaque tic qui a fait au moins un pas, le fil du moteur copie l'état. "
                    "L'instantané est prêt dès la fin du tic, et attend sa livraison. Il remplace "
                    "celui qui attendait encore : le moteur ne garde qu'un instantané en attente.</li>"
                    "<li>À chaque période de livraison, le fil de l'interface prend l'instantané en "
                    "attente, s'il y en a un, et le livre.</li>"
                    "</ol>"
                    "En flux poussé, la période de livraison ne règle donc plus le nombre de copies, "
                    "mais le rythme auquel l'interface les prend. Une période de 0 livre la dernière "
                    "copie dès que le fil de l'interface est libre ; les copies faites entre-temps "
                    "sont remplacées."
                    "<br><br><b>Ce qu'on gagne au flux poussé : la régularité.</b> En flux tiré, "
                    "l'étape précédente l'a montré, une demande qui arrive pendant un pas attend sa "
                    "fin. L'interface n'est pas bloquée, mais l'instantané arrive après sa "
                    "période, et les livraisons deviennent irrégulières quand un pas calcule "
                    "longtemps. "
                    "En flux poussé, la copie du dernier tic est déjà faite : chaque période livre "
                    "aussitôt, pourvu qu'un pas ait fini depuis la livraison précédente, comme ici. "
                    "Les livraisons arrivent à intervalles réguliers. C'est utile pour un pas lourd, qui occupe "
                    "le fil du moteur presque tout le temps, quand l'interface doit suivre "
                    "l'écran sans à-coups. Le prix est double. Pendant un tic qui calcule "
                    "longtemps, l'instantané "
                    "livré est celui du tic précédent, un peu moins récent. Et le fil du moteur "
                    "copie l'état à chaque tic, même s'il ne sera pas vu : le flux poussé convient "
                    "à un état léger."
                    "<br><br>Le code passe au flux poussé, sur le trafic lourd de l'étape "
                    "précédente, avec sa livraison à 200 ms. Ici, un tic fait au plus un pas : le "
                    "fil du moteur copie l'état après chaque tic qui en a fait un, donc à la fin de "
                    "chaque pas, six fois par seconde. L'interface prend la dernière copie toutes "
                    "les 200 ms, sans attendre. Mesuré sur la machine de mise au point : 200 ms "
                    "d'une livraison à la suivante, à une milliseconde près. La ligne "
                    "<b>Snapshots/s</b> du panneau tient 5. Six copies par seconde pour cinq "
                    "livraisons : une copie sur six est remplacée sans être vue, et le diagramme "
                    "avance parfois de deux rangs. Mais il avance au même rythme, cinq fois par "
                    "seconde."
                    "<br><br>Sur cette route, une copie coûte quelques dizaines de microsecondes : "
                    "la part <b>Copy</b> de la barre <b>Load</b>, la part du temps passée à copier, "
                    "reste presque nulle dans les deux flux. La notion 3.5 lit cette barre en "
                    "détail."
                    "<br><br>Revenir : <code>setDeliveryPolicy(QSimulationEngine.DeliveryPolicy."
                    "OnDemand)</code>."
                ),
                run=self.pushLatest,
                references=[
                    ("QSimulationEngine.DeliveryPolicy.Latest", edustem_doc_url(Engine, "DeliveryPolicy.Latest")),
                    ("QSimulationEngine.setDeliveryPolicy", edustem_doc_url(Engine, "setDeliveryPolicy")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le flux synchrone : Lockstep",
                explanation=(
                    "Les flux tiré et poussé livrent le dernier état, sans garantir chaque pas : à "
                    "200 ms, sur le trafic à ×20, la vue ne reçoit qu'un pas sur quatre (étape « Une "
                    "livraison trop lente ») ; sur le trafic lourd, en flux poussé, une copie sur six "
                    "était remplacée. Pour un dessin, c'est sans importance, "
                    "puisque l'écran ne montre qu'une image à la fois. Mais un slot qui calcule sur "
                    "chaque pas, une statistique ou un enregistrement, manquerait les pas sautés. Le "
                    "<b>flux synchrone</b>, <code>DeliveryPolicy.Lockstep</code>, est fait pour lui."
                    "<br><br>En flux synchrone, chaque pas est publié, c'est-à-dire copié par le fil "
                    "du moteur (notion 1.2), puis livré. Une fois les slots de "
                    "<code>snapshotReady</code> exécutés, le moteur envoie lui-même l'accusé de "
                    "réception, du fil de l'interface au fil du moteur : le slot n'a rien à faire. Le pas suivant attend cet accusé. Aucun pas n'est "
                    "sauté. La période de livraison est sans effet : chaque pas est livré dès qu'il "
                    "est prêt, et le tic dicte le rythme."
                    "<br><br>Ici, le slot <code>countStoppedCars()</code> additionne les voitures "
                    "arrêtées de chaque pas reçu, et écrit leur moyenne par pas dans la lecture, "
                    "<code>self.readout</code> (outil présenté en 1.1). "
                    "Le champ <code>step_count</code> de l'instantané avance de 1 à chaque "
                    "livraison : aucun pas manqué. Les lectures <code>snapshot.step_count</code> "
                    "et <code>self.receivedSteps</code> avancent ensemble, mais la seconde a un de "
                    "plus. L'instantané compte les pas depuis la création du moteur. Le slot, lui, "
                    "compte aussi l'état initial, au pas 0, que le moteur neuf publie dès sa "
                    "construction (notion 1.2, la règle du branchement)."
                    "<br><br>Chaque pas est reçu, mais pas forcément dessiné : "
                    "<code>update()</code> regroupe les demandes de dessin (notion 2.2). Pour voir "
                    "chaque pas, le tic doit durer au moins une image de l'écran. Ici, 1000 ms."
                    "<br><br>En synchrone, la période du tic part de l'accusé : après chaque pas, "
                    "le fil du moteur attend l'accusé, puis une période complète. Dans les autres "
                    "flux, les tics reviennent à intervalles fixes, tant qu'un pas tient dans sa "
                    "période ; un pas plus long retarde le tic suivant jusqu'à sa fin (étape « Un "
                    "pas lourd en flux tiré »). Un pas prend donc ici 1000 ms, "
                    "plus l'aller et retour de l'accusé : à peu près un pas d'une seconde par "
                    "seconde, presque le temps réel."
                    "<br><br>Ce que le synchrone change encore :"
                    "<ul>"
                    "<li>chaque tic fait un seul pas : la vitesse ne compte plus. Le panneau la "
                    "grise, et il grise aussi la période de livraison, quand il l'offre (étape "
                    "« À vous ») ;</li>"
                    "<li>le tic rythme encore les pas ;</li>"
                    "<li>un slot lent freine la simulation, puisque le pas suivant attend "
                    "l'accusé.</li>"
                    "</ul>"
                    "Les trois flux, côte à côte :<br>" + _FlowsTable +
                    "<br><br><i>Pour l'exemple</i> : le code rend d'abord le trafic de la notion, "
                    "par <code>useSimulation(Traffic())</code>, celui de l'étape « Une livraison "
                    "trop lente ». Il le règle à ×20 : la vitesse ne compte pas en synchrone, mais "
                    "elle servira à l'étape « À vous », en flux tiré ou poussé. Il démarre ensuite le "
                    "moteur neuf."
                ),
                run=self.followEveryStep,
                codeSource=(self.followEveryStep, self.countStoppedCars),
                references=[
                    ("QSimulationEngine.DeliveryPolicy.Lockstep",
                     edustem_doc_url(Engine, "DeliveryPolicy.Lockstep")),
                    ("TrafficState.stopped_count", edustem_doc_url(TrafficState, "stopped_count")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : rythmes et flux",
                explanation=(
                    "La méthode <code>connectControls()</code> offre d'abord les trois réglages du moteur dans "
                    "le panneau, par <code>setVisibleSettings()</code> (notion 1.3) : la vitesse "
                    "(<b>Speed</b>), le tic (<b>Tick</b>) et la livraison (<b>Delivery</b>)."
                    "<br><br>Une liste déroulante (<code>QComboBox</code>), « Flux » "
                    "(<code>self.policyCombo</code>), propose les trois flux. Chaque choix porte "
                    "son membre de <code>DeliveryPolicy</code>, que <code>currentData()</code> "
                    "rend, et <code>applyPolicy()</code> l'applique au moteur. La liste part du "
                    "flux synchrone, celui que l'étape précédente a laissé."
                    "<br><br>Moteur en marche, comparez les trois flux. En flux tiré ou poussé, "
                    "le tic garde ses 1000 ms : vingt pas d'un coup, une fois par seconde. "
                    "Cherchez dans le panneau le tic et la livraison qui donnent un mouvement "
                    "fluide. Le journal suit chaque réglage. Revenez ensuite au flux synchrone : "
                    "avec un tic court, le moteur fait un pas par tic, et la vitesse ne compte "
                    "plus. Mesuré sur la machine de mise au point, au tic de 60 Hz : une quarantaine "
                    "de pas par seconde, et non 59. Après chaque pas, le fil du moteur attend "
                    "l'accusé, qui fait l'aller et retour avec le fil de l'interface. Puis il attend "
                    "une période complète avant le pas suivant. Le temps "
                    "simulé ne suit plus la montre : quarante secondes de route par seconde. Hors du "
                    "flux synchrone, la moyenne de la lecture ne compte que les pas livrés : elle "
                    "n'est exacte qu'en synchrone."
                ),
                run=self._exploreRhythms,
                codeSource=(self.connectControls, self.applyPolicy),
                references=[
                    ("QSimulationControlPanel.setVisibleSettings", edustem_doc_url(Panel, "setVisibleSettings")),
                    ("QSimulationEngine.setDeliveryPolicy", edustem_doc_url(Engine, "setDeliveryPolicy")),
                ],
            ),
        ]
