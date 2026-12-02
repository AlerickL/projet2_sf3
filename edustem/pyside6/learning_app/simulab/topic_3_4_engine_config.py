"""Notion 3.4 : la configuration du moteur et ses flux, choisis sur l'application du trafic.

La page assemble l'application du trafic (notion 3.1), puis change la
configuration du moteur : la période du tic et la vitesse, la période de
livraison, et le flux de livraison. Un journal suit chaque changement de la
configuration (`configChanged`), et la lecture compte les voitures arrêtées
à chaque pas reçu, en flux synchrone.

Étapes couvertes : récapitulatif, l'application du trafic ; les trois
cadences et un tic long ; `configChanged` ; la livraison à la cadence de
l'écran, un choix, et le piège de l'écran inconnu ; le flux tiré, le
défaut ; une livraison trop lente, en flux tiré ; un pas lourd, qui charge
le fil du moteur ; le tic qui attend la fin du pas, lu dans le bloc des
cadences ; le flux tiré sur ce pas lourd, à 200 ms ; le flux poussé, sur ce
pas lourd ; le flux synchrone, sur ce pas lourd, et son tic qui part de
l'accusé ; compter chaque pas, de retour au trafic de la notion ; les trois
flux côte à côte, un tableau ; les cadences de l'interface, un second
tableau. L'étape « À vous » offre les trois réglages de la
configuration dans le panneau, et une liste des flux.

Code propre à la notion, au niveau du module : `HeavyTraffic`, un trafic au
pas lourd exprès.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, lui
rend son réglage offert et son contenu par défaut, arrête et détruit les
moteurs, puis remplace la vue par une vue neuve, créée par la méthode
montrée `createView()`.

Chaque étape est une méthode de `QTopicEngineConfigTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import time
from typing import override

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QTextEdit, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import EngineConfig, Snapshot, periodForRate
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.traffic import Traffic, TrafficState
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url, edustem_page_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, boxHtml, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The enumeration of the flows, published on the page of the module of the contract.
_DeliveryPolicyUrl = edustem_page_url("simulation_contract",
                                      "edustem.pyside6.simulab.core.simulation_contract.DeliveryPolicy")

# The three rates of the engine (checked in q_simulation_engine.py: setSpeed, runTick, __restartDelivery).
_RatesTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Valeur, unité</th><th>Fil qui l'applique</th><th>Ce qu'elle change</th>"
    "<th>Par défaut</th><th>Quand le changer</th></tr>"
    "<tr><td>période du tic, en millisecondes, <code>setTickPeriod()</code></td><td>le fil "
    "du moteur</td><td>la fréquence des tics ; chaque tic calcule les pas dus au temps écoulé fois la "
    "vitesse</td><td>celle que propose la simulation, ici 17 ms ; à défaut, celle du défaut "
    "absolu, 0 ms : un pas par tic, au plus vite, sans tenir compte du temps écoulé ni de la "
    "vitesse</td>"
    "<td>pour répartir le calcul, ou pour suivre la montre si la simulation ne propose rien</td></tr>"
    "<tr><td>vitesse, en secondes simulées par seconde réelle, <code>setSpeed()</code></td><td>le "
    "fil du moteur</td><td>la cadence du temps simulé ; à 0, un moteur en marche reste en marche sans "
    "avancer</td><td>1,0 : le temps réel, si le tic est réglé</td><td>pour accélérer ou ralentir le phénomène</td></tr>"
    "<tr><td>période de livraison, en millisecondes, <code>setDeliveryPeriod()</code></td>"
    "<td>le fil de l'interface</td><td>la fréquence des livraisons ; ce qu'elle règle exactement "
    "dépend du flux (étape « Le flux tiré »)</td><td>16 ms : environ 60 "
    "livraisons par seconde</td><td>pour suivre un écran plus rapide (étape « La livraison à la "
    "cadence de l'écran »)</td></tr>"
    "</table>"
)

# The three flows side by side (checked in q_simulation_engine.py: runTick, deliverOnDemand, __publish,
# __restartDelivery, __pollDelivery, __deliverNotifiedSnapshot).
_FlowsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Terme</th><th>Nom</th><th>Qui déclenche la copie</th><th>Rôle de la période de "
    "livraison</th><th>Quand le choisir</th></tr>"
    "<tr><td>tiré</td><td><code>DeliveryPolicy.OnDemand</code> (défaut)</td><td>l'interface, par "
    "une demande à chaque période ; le moteur copie entre deux tics</td><td>la cadence des demandes ; "
    "0 : une demande dès la livraison précédente</td><td>presque toujours : on ne copie que ce qui "
    "sera livré</td></tr>"
    "<tr><td>poussé</td><td><code>DeliveryPolicy.Latest</code></td><td>le moteur, après chaque tic "
    "qui a fait au moins un pas</td><td>la cadence à laquelle l'interface prend la dernière copie ; 0 : la "
    "dernière copie dès que l'interface est libre</td><td>un pas lourd et un état léger : la livraison n'attend pas la fin du "
    "pas en cours</td></tr>"
    "<tr><td>synchrone</td><td><code>DeliveryPolicy.Lockstep</code></td><td>le moteur, après "
    "chaque pas</td><td>aucun : chaque pas est livré dès "
    "qu'il est prêt ; le tic suivant attend l'accusé de réception</td><td>l'interface doit recevoir chaque pas : une statistique, un "
    "enregistrement</td></tr>"
    "</table>"
)

# The rates of the interface (checked in the docstring of QSimulationPanel, rubric « Les cadences »,
# and in the example windows: MeasurePeriod, showEvent, hideEvent).
_InterfaceRatesTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Élément</th><th>Mis à jour</th><th>Raison</th></tr>"
    "<tr><td>la vue</td><td>à chaque instantané, par <code>snapshotReady</code></td><td>elle montre "
    "le mouvement ; chaque image coûte le temps de son dessin</td></tr>"
    "<tr><td>une étiquette de mesure, un <code>QMeasureLabel</code> (notion 2.3)</td><td>par un "
    "minuteur, de quatre à dix fois par seconde, qui lit <code>lastSnapshot()</code></td><td>un texte "
    "changé coûte un redessin, et l'œil ne lit pas un nombre qui change plus vite</td></tr>"
    "<tr><td>un graphique</td><td>à chaque instantané, le slot ajoute la valeur à une liste, sans "
    "toucher au graphique ; un minuteur à lui, vers quinze fois par seconde, donne la liste au "
    "graphique, qui se redessine</td><td>un graphique redessine toute sa courbe quand ses données "
    "changent</td></tr>"
    "<tr><td>une statistique de chaque pas, en flux synchrone</td><td>calculée dans le slot, à chaque "
    "pas, dans des attributs ; affichée par un minuteur qui lit ces attributs</td><td>le calcul doit "
    "voir chaque pas ; l'affichage, non</td></tr>"
    "</table>"
)


class HeavyTraffic(Traffic):
    """Lourd exprès : le trafic dont chaque pas dure au moins 150 ms."""

    @override
    def step(self) -> None:
        """Attend 150 ms, au lieu d'un calcul lourd, puis fait le pas de l'exemple."""
        time.sleep(0.150)
        super().step()


class QTopicEngineConfigTab(QWidget):
    """Onglet de la notion 3.4 : choisir la configuration du moteur et son flux, sur le trafic.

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
            voitures arrêtées, depuis l'étape « Compter chaque pas », ou
            None avant elle.
        view: La vue du trafic, créée par `createView` ; remplacée par une
            vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        journal: Le journal de la configuration, un `QTextEdit` en lecture
            seule, caché jusqu'à l'étape « Suivre la configuration ».
        readout: La lecture sous la vue (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        policyCombo: La liste des flux, chaque choix portant un membre de
            `QSimulationEngine.DeliveryPolicy`.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "La configuration du moteur"
    TabToolTip = "setTickPeriod, setSpeed, setDeliveryPeriod, setDeliveryPolicy et configChanged, sur le trafic"
    RecommendedPanelWidth = 740
    Objective = (
        "Choisir la période du tic, la vitesse, la période de livraison et le flux selon ce que "
        "l'application doit montrer, et suivre leurs changements."
    )
    KeyConcepts = [
        "Trois valeurs de la configuration font les cadences : le tic et la vitesse font les pas, la "
        "livraison les montre.",
        "Un tic long calcule les mêmes pas d'un coup : le mouvement avance par sauts.",
        "Un changement de la configuration s'annonce tout de suite, dans le fil de l'interface.",
        "Suivre l'écran est un choix ; un écran de fréquence inconnue garde la livraison par défaut.",
        "Une livraison plus lente que l'écran fait saccader la vue, sans ralentir le calcul.",
        "Le flux dit qui déclenche la copie : l'interface en flux tiré, le défaut ; le moteur en flux poussé.",
        "La période de livraison règle la cadence des demandes en flux tiré, et celle de la prise de la "
        "dernière copie en flux poussé.",
        "Avec un pas lourd, le flux tiré livre à la fin des pas, à intervalles irréguliers ; le flux poussé "
        "livre à sa période.",
        "Les flux tiré et poussé livrent le dernier état et peuvent sauter des pas ; le flux synchrone livre chaque pas.",
        "En flux synchrone, le tic part de l'accusé : chaque pas attend l'accusé, puis une période complète.",
        "L'interface a ses propres cadences : la vue suit chaque instantané, une mesure affichée se lit sur un "
        "minuteur, quelques fois par seconde.",
    ]
    KeyApis = [
        "QSimulationEngine.speed", "QSimulationEngine.setSpeed", "QSimulationEngine.tickPeriod",
        "QSimulationEngine.setTickPeriod", "QSimulationEngine.deliveryPeriod",
        "QSimulationEngine.setDeliveryPeriod", "QSimulationEngine.configChanged",
        "QSimulationEngine.DeliveryPolicy", "QSimulationEngine.deliveryPolicy",
        "QSimulationEngine.setDeliveryPolicy", "TrafficState.stoppedCount",
        "QSimulationControlPanel.setVisibleSettings", "QSimulationControlPanel.refreshRate",
        "QSimulationControlPanel.setVisibleBlocks", "QSimulationControlPanel.Block.Rates",
        "QSimulationControlPanel.setDetail", "QSimulationEngine.DefaultDeliveryPeriod",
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

        Fait ensuite compter les images. Le tic est celui que propose le trafic.
        """
        self.engine = QSimulationEngine(Traffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)

    def stretchTicks(self) -> None:
        """Passe à vingt secondes simulées par seconde, avec un tic d'une seconde.

        Démarre ensuite le moteur.
        """
        self.engine.setSpeed(20.0)
        self.engine.setTickPeriod(1000)
        self.engine.start()

    def connectConfig(self) -> None:
        """Branche le journal sur les changements de la configuration du moteur.

        Y écrit ensuite la configuration courante.
        """
        self.engine.configChanged.connect(self.logConfig)
        self.logConfig(self.engine.config())

    @Slot(EngineConfig)
    def logConfig(self, config: EngineConfig) -> None:
        """Ajoute au journal les quatre valeurs d'une configuration du moteur."""
        self.journal.append(f"config.speed -> {config.speed} ; "
                            f"config.tickPeriod -> {config.tickPeriod} ; "
                            f"config.deliveryPeriod -> {config.deliveryPeriod} ; "
                            f"config.deliveryPolicy -> {config.deliveryPolicy}")

    def _connectConfigAndShowJournal(self) -> None:
        """Branche le journal, puis le montre."""
        self.connectConfig()
        self.journal.show()

    def matchScreen(self) -> None:
        """Livre à la cadence de l'écran, s'il est plus rapide que le défaut.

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
        """Rend au tic son défaut, 17 ms.

        Ne livre ensuite plus que cinq instantanés par seconde.
        """
        self.engine.setTickPeriod(self.engine.defaultConfig().tickPeriod)
        self.engine.setDeliveryPeriod(200)

    def useSimulation(self, simulation: Traffic) -> None:
        """Arrête et détruit le moteur, puis en crée un neuf sur *simulation*.

        Branche le moteur neuf à la vue, au panneau, puis au journal.
        """
        self.engine.shutdown()
        self.engine.deleteLater()
        self.engine = QSimulationEngine(simulation, self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.connectConfig()

    def runHeavyTraffic(self) -> None:
        """Fait tourner le trafic lourd à ×6.

        Le tic est celui que propose le trafic, 17 ms.
        La livraison garde son défaut, 16 ms.
        """
        self.useSimulation(HeavyTraffic())
        self.engine.setSpeed(6.0)
        self.engine.start()

    def showRates(self) -> None:
        """Ajoute le bloc des cadences aux blocs du niveau par défaut du panneau."""
        Block = QSimulationControlPanel.Block
        self.panel.setVisibleBlocks(
            Block.Simulation | Block.EffectiveSpeed | Block.Loads | Block.Rates
        )

    def slowDownDelivery(self) -> None:
        """Ne livre plus que cinq instantanés par seconde, sur le trafic lourd."""
        self.engine.setDeliveryPeriod(200)

    def pushLatest(self) -> None:
        """Passe au flux poussé : une copie après chaque tic qui a fait un pas."""
        self.engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Latest)

    def deliverEveryStep(self) -> None:
        """Passe au flux synchrone, sur le trafic lourd : chaque pas est livré."""
        self.engine.setDeliveryPolicy(QSimulationEngine.DeliveryPolicy.Lockstep)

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
        self.stoppedTotal += snapshot.state.stoppedCount()
        self.readout.setText(f"snapshot.stepCount -> {snapshot.stepCount}\n"
                             f"self.receivedSteps -> {self.receivedSteps}\n"
                             f"self.stoppedTotal / self.receivedSteps -> "
                             f"{self.stoppedTotal / self.receivedSteps:.1f}")

    def _flowsTableOnly(self) -> None:
        """Le tableau des trois flux : rien ne s'exécute."""

    def _interfaceRatesOnly(self) -> None:
        """Le tableau des cadences de l'interface : rien ne s'exécute."""

    def connectControls(self) -> None:
        """Offre dans le panneau les trois réglages de la configuration du moteur.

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

    def _exploreConfig(self) -> None:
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
                    "méthode, le panneau, et <code>setView()</code> pour compter les images ; la "
                    "livraison garde son défaut, 16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Le tic est celui que propose le trafic, par sa méthode "
                    "<code>engineConfig()</code> (notion 3.1) : <code>periodForRate(60.0)</code> rend "
                    "17 ms, environ 59 tics par seconde. La notion le nomme ensuite « le tic de "
                    "17 ms ». Cette notion change la configuration du moteur (notion 1.2) : ses trois "
                    "cadences, la période du tic, la vitesse et la période de livraison, puis le "
                    "flux. Le moteur est arrêté."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QSimulationEngine", edustem_doc_url(Engine))],
            ),
            QStepWalkthrough.Step(
                title="Les trois cadences ; un tic long",
                explanation=(
                    "Trois valeurs de la configuration font les cadences du moteur. Chacune a un "
                    "accesseur, qui rend la valeur demandée, et un mutateur, qui est un slot. Le "
                    "slot <code>setConfig()</code> les change toutes d'un coup (notion 1.2)."
                    + QStepWalkthrough.DiagramMarker +
                    "Ce que chacune change, et quand la changer :<br>" + _RatesTable +
                    "<br><br>Le code passe à ×20, allonge le tic à 1000 ms, puis démarre le moteur. "
                    "Un pas du trafic vaut une seconde simulée (<code>dt</code>, notion 3.1). "
                    "Chaque tic calcule alors les vingt pas d'une seconde réelle d'un coup : le "
                    "diagramme avance par sauts de vingt rangs, une fois par seconde, et les "
                    "voitures de l'anneau sautent d'autant. Au tic de 17 ms, les mêmes vingt pas "
                    "s'étalent sur la seconde : un tic ne couvre que 0,34 s simulée, moins d'un "
                    "pas, et le moteur reporte ce reste au tic suivant. Il fait ainsi un pas tous "
                    "les trois tics environ. Un tic court ne calcule pas plus : il répartit le "
                    "calcul."
                    "<br><br>Revenir : le code de l'étape « Une livraison trop lente » rend au tic son "
                    "défaut, 17 ms, par <code>setTickPeriod(self.engine.defaultConfig().tickPeriod)</code>."
                ),
                run=self.stretchTicks,
                diagram=uml_diagram("engine-config-fields"),
                references=[
                    ("QSimulationEngine.tickPeriod", edustem_doc_url(Engine, "tickPeriod")),
                    ("QSimulationEngine.speed", edustem_doc_url(Engine, "speed")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Suivre la configuration : configChanged",
                explanation=(
                    "Le signal <code>configChanged(config)</code> du moteur annonce chaque changement "
                    "de sa configuration : la vitesse, une période ou le flux. Il transmet la "
                    "configuration entière, un <code>EngineConfig</code> (notion 1.2). Le flux "
                    "décide qui déclenche la copie de l'état (étape « Le flux tiré »)."
                    "<br><br><b>Quand il part.</b> Tout de suite, dans le fil de l'interface, pendant "
                    "l'appel du mutateur ou de <code>setConfig()</code>, une seule fois par appel, et "
                    "seulement si la configuration change : demander la valeur courante ne l'émet "
                    "pas. La méthode <code>config()</code> rend déjà la nouvelle configuration. Le fil "
                    "du moteur, lui, applique la vitesse, le tic et le flux au tour suivant de sa "
                    "propre boucle d'événements, celle qui reçoit les commandes : leur effet ne se "
                    "voit qu'aux instantanés suivants."
                    "<br><br><b>Ce que lit son slot.</b> Un slot connecté à "
                    "<code>configChanged</code> lit la configuration reçue, et non un instantané : un "
                    "instantané ne porte pas la configuration du moteur. Le panneau de commande se "
                    "sert de ce signal pour suivre les changements faits par programme."
                    "<br><br>Le <b>journal</b> (<code>self.journal</code>, notion 1.2) réapparaît "
                    "sous la vue. Le slot <code>logConfig()</code> y ajoute une ligne par "
                    "annonce, avec les quatre valeurs. La quatrième, <code>deliveryPolicy</code>, "
                    "est le flux demandé : ici <code>DeliveryPolicy.OnDemand</code>, le flux tiré, "
                    "le défaut, présenté à l'étape « Le flux tiré ». Elle s'écrit avec sa valeur, "
                    "<code>&lt;DeliveryPolicy.OnDemand: 2&gt;</code> (notion 1.2). La méthode "
                    "<code>connectConfig()</code> écrit aussi la ligne de la configuration courante : "
                    "le signal n'annonce que les changements qui suivent."
                    "<br><br><i>Essai</i> : changez la vitesse dans le panneau. Chaque valeur "
                    "ajoute une ligne : le panneau passe, lui aussi, par le moteur. "
                    "Comme toute étape, l'étape suivante rejoue les précédentes depuis un état vierge "
                    "(« Comment se servir du guide ») : elle repart de ×20."
                ),
                run=self._connectConfigAndShowJournal,
                diagram=uml_diagram("engine-config"),
                codeSource=(self.connectConfig, self.logConfig),
                references=[
                    ("QSimulationEngine.configChanged", edustem_doc_url(Engine, "configChanged")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La livraison à la cadence de l'écran : un choix",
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
                    "<code>periodForRate()</code> (notion 2.1), dont le code est rappelé, la "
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
                    "<code>DeliveryPolicy</code> est déclarée dans le module du contrat, à côté de "
                    "<code>EngineConfig</code> (notion 1.2). Le moteur la porte aussi sous un second "
                    "nom, <code>QSimulationEngine.DeliveryPolicy</code>, que le code de cette page "
                    "emploie, comme il écrit <code>QSimulationEngine.RunState</code> (notion 1.2). Le "
                    "diagramme la dessine sous ce second nom, rattachée au moteur, avec ses trois "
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
                    "En flux tiré, la période de livraison règle donc la cadence des demandes. Le fil "
                    "de l'interface n'envoie pas de nouvelle demande tant que la copie précédente "
                    "n'est pas livrée : aucune copie demandée n'en remplace une autre. Une exception, "
                    "commune à tous les flux : le moteur ne garde qu'un instantané en attente. Celui "
                    "que publie une commande d'elle-même, comme <code>reset()</code>, "
                    "<code>pause()</code> ou <code>stepOnce()</code> (notion 1.2), remplace la copie "
                    "qui attendait encore sa livraison. L'instantané livré porte l'état figé du "
                    "dernier pas calculé au moment de la copie. Une période de 0 envoie une nouvelle "
                    "demande dès la livraison précédente : au plus vite, une copie à la fois."
                    "<br><br>Le code demande ce flux, bien qu'il soit le défaut : la configuration ne "
                    "change pas, le journal ne reçoit rien, et rien ne change à l'écran."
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
                    "Le tic revient à son défaut, 17 ms, celui que propose le trafic : la méthode "
                    "<code>defaultConfig()</code> (notion 1.2) le rend. Les vingt pas "
                    "de chaque seconde s'étalent de nouveau. La livraison passe ensuite à 200 ms. Le "
                    "journal reçoit une ligne par changement."
                    "<br><br>En flux tiré, l'interface envoie donc cinq demandes par seconde. Le fil "
                    "du moteur sert chacune dès qu'il est libre, entre deux tics : sur cette route, où "
                    "un pas coûte peu, presque aussitôt. L'instantané est prêt juste après la "
                    "demande, et livré dans la foulée. Le fil du moteur ne copie l'état que cinq fois "
                    "par seconde, mais il fait vingt pas : la vue n'en voit qu'un sur quatre, le plus "
                    "récent au moment de chaque demande. Aucune copie n'est perdue, mais trois pas "
                    "sur quatre ne sont jamais copiés : ce sont des pas sautés."
                    "<br><br>Le diagramme avance par sauts de quatre rangs, cinq fois par seconde, et "
                    "l'anneau saccade. Le calcul garde sa cadence : la livraison ne règle que ce que "
                    "l'interface reçoit. Une livraison nettement plus lente que l'écran se voit. Plus "
                    "rapide que l'écran, elle ne se verrait pas (étape « La livraison à la cadence de "
                    "l'écran »)."
                    "<br><br>Revenir : <code>setDeliveryPeriod(QSimulationEngine."
                    "DefaultDeliveryPeriod)</code>. La page ne le fait pas : l'étape suivante "
                    "remplace le moteur, et le moteur neuf repart du défaut, 16 ms."
                ),
                run=self.deliverSlowly,
                references=[
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(Engine, "setTickPeriod")),
                    ("QSimulationEngine.setDeliveryPeriod", edustem_doc_url(Engine, "setDeliveryPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un pas lourd : le fil du moteur chargé",
                explanation=(
                    "Sur la route de la notion, un pas coûte peu. Cette étape fait tourner un trafic "
                    "dont chaque pas dure 150 ms : le fil du moteur calcule alors presque tout le "
                    "temps. Les deux étapes suivantes en tirent les conséquences, pour le tic, puis "
                    "pour le flux tiré."
                    "<br><br>Changer de simulation demande un moteur neuf. La méthode "
                    "<code>useSimulation(simulation)</code> arrête l'ancien par <code>shutdown()</code> "
                    "(notion 2.3), le détruit par <code>deleteLater()</code>, puis en crée un neuf. "
                    "Elle le branche à la vue et au panneau, comme au récapitulatif, puis au journal, "
                    "par <code>connectConfig()</code> (étape « Suivre la configuration »). Le moteur "
                    "neuf part de son défaut (notion 1.2) : le tic que propose la simulation, ici "
                    "celui du trafic, 17 ms, car <code>HeavyTraffic</code> hérite de son "
                    "<code>engineConfig()</code> ; la vitesse ×1 ; la livraison à 16 ms, en flux "
                    "tiré. Le compte des images "
                    "reste branché : <code>setView()</code> relie la vue au panneau, sans passer par "
                    "le moteur."
                    "<br><br>La méthode <code>runHeavyTraffic()</code> règle le trafic lourd à ×6, au "
                    "tic de 17 ms qu'il a reçu, puis démarre le moteur neuf. Six pas de 150 ms par seconde : le "
                    "fil du moteur calcule 900 ms sur 1000. "
                    "La part <b>Compute</b> de la barre <b>Load</b> (notion 1.3), le calcul du fil du "
                    "moteur, approche donc 90 % : elle compte le temps écoulé dans "
                    "<code>step()</code>, attente comprise (notion 3.5). Avec les parts du fil de "
                    "l'interface, <b>Slots</b>, <b>Drawing</b> et <b>Other</b>, le total frôle "
                    "100 % : de 90 à 99 % sur la machine de mise au point. "
                    "La pastille ronde, à côté de la barre, passe "
                    "à l'orange, et par moments au rouge : elle signale une charge élevée, dès "
                    "70 %, ou saturée, dès 95 %, et c'est voulu ici (notion 3.5)."
                    "<br><br><i>Pour l'exemple</i> : la classe <code>HeavyTraffic</code> est lourde "
                    "exprès. Elle hérite de <code>Traffic</code> et redéfinit <code>step()</code>, "
                    "la méthode du contrat qui fait un pas (notion 1.1). Elle attend 150 ms, puis fait "
                    "le pas de l'exemple par <code>super().step()</code>. La fonction "
                    "<code>time.sleep(seconds)</code>, du module <code>time</code>, suspend le fil "
                    "qui l'appelle pendant <code>seconds</code> secondes, et ne rend rien. Elle "
                    "tient lieu d'un calcul de 150 ms, de même durée sur toute machine. Un vrai "
                    "calcul en Python ralentirait en plus le fil de l'interface : la notion 3.5 en "
                    "donne la cause, le verrou global de Python. Un fil suspendu par "
                    "<code>time.sleep()</code> n'exécute rien, et ne gêne pas l'autre fil."
                ),
                run=self.runHeavyTraffic,
                codeSource=(HeavyTraffic, self.useSimulation, self.runHeavyTraffic),
                references=[
                    ("QSimulationEngine.shutdown", edustem_doc_url(Engine, "shutdown")),
                    ("QSimulationEngine.defaultConfig", edustem_doc_url(Engine, "defaultConfig")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le tic pendant un pas lourd",
                explanation=(
                    "Le fil du moteur ne fait qu'une chose à la fois. Pendant un pas de 150 ms, il "
                    "s'écoule 150 / 17 ≈ 8,8 périodes du tic : le tic devient dû huit fois, une fois "
                    "par période complète. Ces tics dus ne s'accumulent pas : un seul part, à la fin "
                    "du pas, et les autres sont perdus. Rien ne se perd du temps simulé pour autant : "
                    "le tic qui part compte tout le temps réel écoulé depuis le tic précédent, comme "
                    "tout tic."
                    "<br><br>Ici, ce tic compte environ 150 ms, depuis le tic qui a lancé le pas. À "
                    "×6, cela fait 150 ms × 6 = 0,9 s simulée, moins d'un pas d'une seconde : ce tic "
                    "ne doit aucun pas, et reporte ces 0,9 s. Le tic d'après, une période plus tard, "
                    "ajoute 17 ms × 6, environ 0,1 s : le reste atteint une seconde, et ce tic fait "
                    "le pas. Un pas finit donc environ toutes les 170 ms : 150 ms de pas, puis "
                    "l'attente de ce second tic. Le moteur n'est pas en retard : chaque tic fait tous "
                    "ses pas dus, zéro ou un."
                    "<br><br>Pour le vérifier, le code ajoute le bloc des cadences, "
                    "<code>Block.Rates</code>, par <code>setVisibleBlocks()</code> (notion 1.3) ; "
                    "les trois autres blocs sont ceux du niveau par défaut, "
                    "<code>Detail.Partial</code>. La ligne <b>Steps/s</b> donne 6, et, entre "
                    "parenthèses (<b>expected</b>), les pas attendus de la vitesse demandée : 6 aussi. "
                    "Le moteur tient la vitesse. La ligne <b>Snapshots/s</b>, les instantanés livrés "
                    "par seconde, sert à l'étape suivante."
                    "<br><br>Les cadences restent affichées jusqu'à la fin de la notion. Revenir au "
                    "niveau par défaut : la méthode <code>setDetail()</code> du panneau (notion 1.3), "
                    "<code>setDetail(QSimulationControlPanel.Detail.Partial)</code>."
                ),
                run=self.showRates,
                references=[
                    ("QSimulationControlPanel.setVisibleBlocks", edustem_doc_url(Panel, "setVisibleBlocks")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le flux tiré sur un pas lourd",
                explanation=(
                    "En flux tiré, une demande qui arrive pendant un pas attend au moins la fin de ce "
                    "pas : le fil du moteur ne la sert qu'entre deux tics. Avec un pas lourd, le fil du "
                    "moteur calcule presque tout le temps : presque toutes les demandes arrivent "
                    "pendant un pas, et la copie se fait à la fin de ce pas. Les livraisons suivent "
                    "alors la cadence des pas, et non plus la période de livraison."
                    "<br><br>Jusqu'ici, la livraison gardait son défaut, 16 ms : une demande attendait "
                    "la fin d'un pas, et presque chaque fin de pas en servait une. La ligne "
                    "<b>Snapshots/s</b> donnait 6, à peu près une livraison par pas."
                    "<br><br>Le code passe la livraison à 200 ms, comme à l'étape « Une livraison "
                    "trop lente ». Un pas finit environ toutes les 170 ms, et l'interface envoie une "
                    "demande toutes les 200 ms. Six fins de pas par seconde pour cinq "
                    "demandes : une fin de pas sur six ne trouve aucune demande en attente, et ne "
                    "livre rien. Mesuré sur la machine de mise au point : d'une livraison à la "
                    "suivante, autour de 170 ms, parfois plus de 300, jamais 200. Les livraisons sont "
                    "irrégulières."
                    "<br><br>Suivez la ligne <b>Snapshots/s</b> pendant quelques secondes. Elle divise "
                    "le nombre d'instantanés livrés par le temps qu'ils couvrent, une demi-seconde au "
                    "moins : selon les intervalles qui y tombent, elle lit 4, 5 ou 6, au lieu de "
                    "tenir 5."
                    "<br><br>Revenir au trafic de la notion : l'étape « Compter chaque pas » le fait, "
                    "par <code>useSimulation(Traffic())</code>."
                ),
                run=self.slowDownDelivery,
                references=[
                    ("QSimulationEngine.setDeliveryPeriod", edustem_doc_url(Engine, "setDeliveryPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le flux poussé : Latest",
                explanation=(
                    "Dans le <b>flux poussé</b>, <code>DeliveryPolicy.Latest</code>, le fil du moteur "
                    "pousse les copies vers l'interface, sans attendre de demande. Les deux fils y "
                    "travaillent chacun à sa cadence."
                    "<ol>"
                    "<li>Après chaque tic qui a fait au moins un pas, le fil du moteur copie l'état. "
                    "L'instantané est prêt dès la fin du tic, et attend sa livraison. Il remplace "
                    "celui qui attendait encore : le moteur ne garde qu'un instantané en attente.</li>"
                    "<li>À chaque période de livraison, le fil de l'interface prend l'instantané en "
                    "attente, s'il y en a un, et le livre.</li>"
                    "</ol>"
                    "En flux poussé, la période de livraison ne règle donc plus le nombre de copies, "
                    "mais la cadence à laquelle l'interface les prend. Une période de 0 livre la dernière "
                    "copie dès que le fil de l'interface est libre ; les copies faites entre-temps "
                    "sont remplacées."
                    "<br><br><b>Ce qu'on gagne : la régularité.</b> En flux poussé, quand la période "
                    "de livraison arrive, la copie du dernier pas calculé est déjà faite : chaque "
                    "période livre aussitôt, pourvu qu'un pas ait fini depuis la livraison "
                    "précédente. Les livraisons arrivent à intervalles réguliers, même quand un pas "
                    "lourd occupe le fil du moteur presque tout le temps : l'interface suit l'écran "
                    "sans à-coups dans la cadence. En flux tiré, au contraire, une demande qui arrive pendant un pas "
                    "attend sa fin (étape précédente). L'interface n'est pas bloquée, mais "
                    "l'instantané arrive après sa période, et les livraisons deviennent irrégulières."
                    "<br><br><b>Ce qu'on paie.</b> Deux choses. D'abord, pendant un pas long, la "
                    "copie en attente est celle du pas précédent : l'instantané livré est un peu "
                    "moins récent qu'en flux tiré, qui attend la fin du pas en cours. Ensuite, le fil "
                    "du moteur copie l'état à chaque tic qui a fait un pas, même si la copie ne sera "
                    "pas vue : le flux poussé convient à un état léger."
                    "<br><br>Le code passe au flux poussé, sur le trafic lourd à ×6, au tic de "
                    "17 ms, avec la livraison à 200 ms de l'étape précédente. Ici, un tic fait au plus un pas : le "
                    "fil du moteur copie l'état après chaque tic qui en a fait un, donc à la fin de "
                    "chaque pas, six fois par seconde. L'interface prend la dernière copie toutes "
                    "les 200 ms, sans attendre. Mesuré sur la machine de mise au point : 200 ms "
                    "d'une livraison à la suivante, à une milliseconde près. La ligne "
                    "<b>Snapshots/s</b> du panneau tient 5. Six copies par seconde pour cinq "
                    "livraisons : une copie sur six est remplacée sans être vue, et le diagramme "
                    "avance parfois de deux rangs. Mais il avance à la même cadence, cinq fois par "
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
                    ("DeliveryPolicy.Latest", _DeliveryPolicyUrl + ".Latest"),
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
                    "réception, du fil de l'interface au fil du moteur : le slot n'a rien à faire. Le "
                    "pas suivant attend cet accusé : aucun pas n'est sauté. La période de livraison est "
                    "sans effet : chaque pas est livré dès qu'il est prêt."
                    "<br><br><b>Le tic part de l'accusé.</b> Chaque tic fait un seul pas : la vitesse ne "
                    "compte plus. Après chaque pas, le fil du moteur arrête son tic. À l'accusé, il le "
                    "relance pour une période complète : le pas suivant part une période après "
                    "l'accusé, et non une période après le tic précédent. D'un pas au suivant, il "
                    "s'écoule donc une période, plus le calcul, la livraison et l'aller et retour de "
                    "l'accusé. Dans les "
                    "autres flux, les tics reviennent à intervalles fixes, tant qu'un pas tient dans sa "
                    "période. En flux synchrone, le temps simulé ne suit plus le rapport fixé par la "
                    "vitesse : il avance d'un pas par tic, et un slot lent freine la simulation."
                    "<br><br><b>Ce qu'on voit.</b> Le code passe au flux synchrone, sur le trafic "
                    "lourd de l'étape précédente, la livraison toujours à 200 ms. Un pas dure "
                    "150 ms ; après l'accusé, le tic attend encore une période, 17 ms. Mesuré sur la "
                    "machine de mise au point : un pas livré toutes les 169 ms, sans exception, et "
                    "chaque livraison avance le diagramme d'un seul rang. La ligne "
                    "<b>Snapshots/s</b> passe de 5, en flux poussé à l'étape précédente, à 6, comme "
                    "<b>Steps/s</b> : la période de 200 ms "
                    "ne compte plus. <b>Steps/s</b> lit encore 6, mais la vitesse ×6 n'y est pour "
                    "rien : 150 ms de pas et 17 ms de tic font environ 170 ms. Les pas attendus, "
                    "entre parenthèses, deviennent un tiret. Le panneau grise la vitesse, et aussi la "
                    "période de livraison, quand il l'offre (étape « À vous »)."
                ),
                run=self.deliverEveryStep,
                references=[
                    ("DeliveryPolicy.Lockstep", _DeliveryPolicyUrl + ".Lockstep"),
                ],
            ),
            QStepWalkthrough.Step(
                title="Compter chaque pas",
                explanation=(
                    "Voici maintenant un slot qui calcule sur chaque pas. Le slot "
                    "<code>countStoppedCars()</code> reçoit chaque instantané. La méthode "
                    "<code>stoppedCount()</code> de son état rend le nombre de voitures arrêtées "
                    "(notion 3.1, étape « L'état et son historique circulaire »). Le slot l'ajoute à "
                    "<code>self.stoppedTotal</code>, compte le pas dans "
                    "<code>self.receivedSteps</code>, puis écrit la moyenne par pas reçu dans la "
                    "lecture, <code>self.readout</code> (outil présenté en 1.1)."
                    "<br><br>Le champ <code>stepCount</code> de l'instantané avance de 1 à chaque "
                    "livraison : aucun pas manqué. La lecture <code>self.receivedSteps</code> a un de "
                    "plus que <code>snapshot.stepCount</code> : le slot reçoit aussi l'état initial, "
                    "au pas 0."
                    "<br><br><b>Un moteur neuf, pour compter dès le pas 0.</b> Le code rend d'abord "
                    "le trafic de la notion, celui de l'étape « Une livraison trop lente », par "
                    "<code>useSimulation(Traffic())</code>, qui construit un moteur neuf. Il règle "
                    "ensuite ×20 : la vitesse ne compte pas en synchrone, mais elle servira à l'étape "
                    "« À vous », en flux tiré ou poussé. <code>followEveryStep()</code> branche le "
                    "slot dans la même méthode que la construction du moteur, sans rendre la main à la "
                    "boucle d'événements entre les deux : c'est la règle du branchement (notion 1.2). "
                    "Le moteur neuf part du flux tiré : le code redemande le flux synchrone, puis "
                    "règle le tic et démarre le moteur neuf."
                    "<br><br><b>Le tic de 1000 ms.</b> En synchrone, le compte est exact quel que "
                    "soit le tic : chaque pas est livré, et le slot les reçoit tous. Le tic de "
                    "1000 ms ne sert qu'à lire la lecture. Il donne un pas par seconde, environ, "
                    "puisque le tic part de l'accusé : le temps de lire la lecture à chaque pas, "
                    "avant que le pas suivant la change. Le dessin, lui, ne montre pas forcément "
                    "chaque pas reçu : <code>update()</code> regroupe les demandes de dessin (notion "
                    "2.2). Pour voir chaque pas, le tic doit durer au moins une image de l'écran, "
                    "16,7 ms à 60 Hz : ce n'est qu'une borne minimale."
                    "<br><br>Le slot écrit la lecture à chaque pas : un pas par seconde, cela ne coûte "
                    "rien. À une cadence rapide, le calcul reste dans le slot, à chaque pas, mais "
                    "l'affichage passe sur un minuteur, qui lit <code>self.stoppedTotal</code> et "
                    "<code>self.receivedSteps</code> quelques fois par seconde (étape « Les "
                    "cadences de l'interface »). La page garde l'écriture à chaque pas, même à "
                    "l'étape « À vous » où le tic peut passer à 60 Hz, pour que le code reste court. "
                    "Elle y coûte, à chaque pas, une mise en page et un redessin : la lecture est une "
                    "étiquette ordinaire, dont le texte change de longueur (notion 3.5). Ce coût "
                    "vient après le slot, dans la boucle d'événements : il n'est pas dans le slot, "
                    "et ne retarde pas l'accusé, mais il occupe le fil de l'interface."
                ),
                run=self.followEveryStep,
                codeSource=(self.followEveryStep, self.countStoppedCars),
                references=[
                    ("TrafficState.stoppedCount", edustem_doc_url(TrafficState, "stoppedCount")),
                    ("DeliveryPolicy.Lockstep", _DeliveryPolicyUrl + ".Lockstep"),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les trois flux, côte à côte",
                explanation=(
                    "Le tableau réunit les trois flux des étapes précédentes : qui déclenche la "
                    "copie, ce que règle la période de livraison, et quand choisir chacun."
                    "<br>" + _FlowsTable +
                    "<br><br>Rien ne s'exécute : le trafic tourne toujours en flux synchrone. L'étape "
                    "suivante offre les trois flux dans une liste."
                ),
                run=self._flowsTableOnly,
                codeSource=(),
                references=[
                    ("QSimulationEngine.DeliveryPolicy", edustem_doc_url(Engine, "DeliveryPolicy")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les cadences de l'interface",
                explanation=(
                    "Le tic et la livraison sont les cadences du moteur. Ce que l'interface fait des "
                    "instantanés suit d'autres cadences, une par élément. Le fil de l'interface fait "
                    "tout ce travail, avec la mise en page et le dessin de la fenêtre : ce qui se "
                    "fait à chaque instantané s'y répète des dizaines de fois par seconde. La "
                    "documentation de Simulab, l'application à onglets du chapitre 4, fixe ces "
                    "cadences pour ses panneaux ; le tableau les reprend, avec la statistique de "
                    "l'étape « Compter chaque pas » :<br>" + _InterfaceRatesTable +
                    "<br><br>Un minuteur ne s'arrête pas de lui-même quand son widget est caché. "
                    "Il ne doit pourtant tourner que pendant que ce widget est visible : "
                    "<code>showEvent()</code> le démarre, <code>hideEvent()</code> l'arrête, comme "
                    "dans la fenêtre des balles (notion 2.3) ; le minuteur d'un graphique suit le "
                    "même patron. La notion 3.5 mesure ce que coûte une étiquette "
                    "changée à chaque instantané, et ce que gagne la taille fixe."
                    "<br><br>Rien ne s'exécute : le trafic tourne toujours en flux synchrone."
                ),
                run=self._interfaceRatesOnly,
                codeSource=(),
                references=[
                    ("QSimulationEngine.lastSnapshot", edustem_doc_url(Engine, "lastSnapshot")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : la configuration et les flux",
                explanation=(
                    "Jusqu'ici, le panneau ne montrait qu'un réglage de la configuration, la vitesse. La "
                    "méthode <code>connectControls()</code> y montre maintenant les trois, par "
                    "<code>setVisibleSettings()</code> (notion 1.3). Chacun part de la valeur "
                    "courante du moteur :"
                    "<ul>"
                    "<li>la vitesse (<b>Speed</b>), une boîte numérique de ×0,01 à ×1000 ; elle part de ×20 ;</li>"
                    "<li>le tic (<b>Tick</b>), une liste : <b>Fastest</b> (0 ms), 10, 30, 60 ou "
                    "120 Hz ; elle part de <b>1 Hz</b>, le tic de 1000 ms, une valeur hors "
                    "liste ;</li>"
                    "<li>la livraison (<b>Delivery</b>), une liste : la fréquence de l'écran "
                    "(<b>Screen</b>) si elle est connue, <b>Fastest</b>, 15, 30 ou 60 Hz ; elle part "
                    "du défaut, <b>62,5 Hz</b>, la période de 16 ms, une valeur hors liste elle "
                    "aussi.</li>"
                    "</ul>"
                    "Un élément des listes affiche la fréquence voulue, et règle la période que rend "
                    "<code>periodForRate()</code> (étape « La livraison à la cadence de l'écran ») : "
                    "<b>60 Hz</b> règle 17 ms, le tic de 17 ms vu plus haut dans cette notion. Une "
                    "valeur hors liste, comme ces deux départs, s'affiche par la fréquence de sa "
                    "période : 16 ms en <b>62,5 Hz</b> et 1000 ms en <b>1 Hz</b>. Le panneau l'ajoute à la liste, puis "
                    "la retire dès qu'on choisit un autre élément."
                    + boxHtml(
                        "<b>Un peu plus</b> : les règles d'affichage des deux listes, cas par cas."
                        "<table border='1' cellspacing='0' cellpadding='3' style='margin-top: 6px;'>"
                        "<tr><th>Cas</th><th>Ce que le panneau affiche</th><th>Exemple</th></tr>"
                        "<tr><td>un élément de la liste</td><td>la fréquence ronde voulue, et non "
                        "celle de sa période</td><td><b>60 Hz</b> règle 17 ms ; 1000 divisé par 17 "
                        "ferait 58,8</td></tr>"
                        "<tr><td><b>Screen</b></td><td>la fréquence de l'écran, pas forcément ronde, "
                        "arrondie à l'entier ; il règle la période que rend "
                        "<code>periodForRate()</code> de cette fréquence</td><td>59,94 Hz s'affiche "
                        "60</td></tr>"
                        "<tr><td>une période hors liste</td><td>1000 divisé par la période, à une "
                        "décimale, sans zéro final ; s'il le faut, plus de décimales, jusqu'à ce que "
                        "<code>periodForRate()</code> retrouve la période</td><td>16 ms : <b>62,5 Hz</b> ; "
                        "20 ms : <b>50 Hz</b>, et non 50,0 ; 150 ms : <b>6,67 Hz</b>, et non 6,7, qui "
                        "reviendrait à 149 ms ; 1000 ms : <b>1 Hz</b></td></tr>"
                        "<tr><td>le séparateur décimal</td><td>il suit la langue du système</td>"
                        "<td><b>62,5 Hz</b> en français, <b>62.5 Hz</b> en anglais</td></tr>"
                        "<tr><td><b>Fastest</b></td><td>son nom, et non une fréquence : il règle "
                        "0 ms</td><td>au tic, un pas par tic, au plus vite, la vitesse ignorée et "
                        "sa boîte grisée (étape « Les trois cadences ; un tic long ») ; à la "
                        "livraison, au plus vite, selon le flux (étape « Les trois flux, côte à "
                        "côte »)</td></tr>"
                        "</table>"
                        "Pourquoi une décimale suffit jusqu'à 100 ms. Arrondie au dixième, une "
                        "fréquence s'écarte d'au plus 0,05 Hz de la vraie. Ce même écart en hertz "
                        "déplace davantage une longue période : une période de T ms bouge d'environ "
                        "T² / 20 000 ms. Une période de 100 ms (10 Hz) bouge donc d'au plus 0,5 ms, une "
                        "période plus courte de moins encore. Comme la fonction "
                        "<code>periodForRate()</code> arrondit à la milliseconde, elle retrouve toute "
                        "période de moins de 100 ms. "
                        "Pour 100 ms, la fréquence, 10 Hz, est exacte. Au-delà, l'écart peut dépasser "
                        "la demi-milliseconde : au pire 1,1 ms à 150 ms. Ici, l'écart réel est de "
                        "0,75 ms : arrondie à 6,7 Hz, la fréquence de 150 ms en donne 149,25 ms "
                        "(1000 / 6,7), que <code>periodForRate()</code> arrondit à 149 ms, d'où les deux "
                        "décimales de <b>6,67 Hz</b>.") +
                    "Une liste déroulante (<code>QComboBox</code>), « Flux » "
                    "(<code>self.policyCombo</code>), propose les trois flux : « tiré : OnDemand », "
                    "« poussé : Latest » et « synchrone : Lockstep ». Chaque choix porte "
                    "son membre de <code>DeliveryPolicy</code>, que <code>currentData()</code> "
                    "rend, et <code>applyPolicy()</code> l'applique au moteur. Le signal "
                    "<code>currentIndexChanged</code> porte l'index du choix ; le slot n'en a pas "
                    "besoin, puisque <code>currentData()</code> lui suffit. Il ne prend donc aucun "
                    "paramètre, et <code>@Slot()</code> reste vide, comme en notion 1.1. La liste "
                    "part du flux synchrone, celui que l'étape précédente a laissé."
                    "<br><br>Moteur en marche, comparez les flux. Le tic part de 1000 ms, le réglage "
                    "laissé par l'étape « Compter chaque pas » ; la liste <b>Tick</b> le change. En flux tiré ou poussé, à ×20, un pas valant une "
                    "seconde simulée, chaque tic calcule alors vingt pas d'un coup, une fois par "
                    "seconde (étape « Les trois cadences ; un tic long »). Cherchez dans le panneau "
                    "le tic et la livraison qui montrent chaque pas. Avec un tic non nul, en flux "
                    "tiré ou poussé, le moteur fait au plus vingt pas par seconde à ×20, quel que "
                    "soit le tic : un tic plus "
                    "court les répartit, deux par tic à 10 Hz, un ou aucun dès 30 Hz. Au mieux, "
                    "avec une livraison de 30 Hz ou plus, chaque pas est donc livré, vingt fois par "
                    "seconde, et chacun avance les voitures d'une seconde de route. Plus de pas "
                    "demande une autre vitesse. Le tic <b>Fastest</b> en fait bien davantage, "
                    "puisqu'il ignore la vitesse : des milliers par seconde sur la machine de mise au "
                    "point, et le temps simulé ne suit plus ×20. Le journal suit chaque changement. Sur cette route, les flux tiré et poussé se ressemblent, quel "
                    "que soit le réglage : un pas coûte peu, une demande est servie presque aussitôt, "
                    "et les deux flux livrent à la même cadence. Mesuré sur la machine de mise au point, "
                    "au tic de 60 Hz et à la livraison de 15 Hz : une livraison toutes les 67 ms dans "
                    "les deux flux, avec les mêmes sauts d'un ou deux pas. Leur différence, des "
                    "livraisons irrégulières en flux tiré, ne paraît qu'avec un pas lourd (étape « Le "
                    "flux tiré sur un pas lourd »)."
                    "<br><br>Revenez ensuite au flux synchrone, qui se distingue, lui. En synchrone, "
                    "le moteur fait toujours un pas par tic, et la vitesse ne compte plus (étape « Le "
                    "flux synchrone : Lockstep »). Avec un tic court, les pas se suivent donc de près. "
                    "Mesuré sur la machine de mise au point, au tic de 17 ms (<b>60 Hz</b> dans la "
                    "liste) : une quarantaine de pas "
                    "par seconde, un toutes les 25 ms environ, et non un toutes les 17 ms. Le tic "
                    "suivant part en effet une période après l'accusé de réception (même étape). Aux "
                    "17 ms de la période s'ajoutent donc le calcul du pas, sa livraison, le slot "
                    "<code>countStoppedCars()</code> et l'aller et "
                    "retour de l'accusé. Le temps "
                    "simulé ne suit plus le rapport fixé par la vitesse, ×20, mais la cadence des pas : "
                    "quarante pas, donc quarante secondes de route, par seconde, deux fois plus vite "
                    "qu'à ×20."
                    "<br><br>La lecture de l'étape « Compter chaque pas » change aussi de sens. Son "
                    "slot, <code>countStoppedCars()</code>, ne reçoit que les instantanés livrés. En "
                    "flux tiré ou poussé, ce n'est qu'une partie des pas : au tic de 1000 ms, environ "
                    "un sur vingt. La moyenne qu'il écrit dans la lecture ne porte alors que sur ces pas-là. "
                    "En synchrone, il reçoit chaque pas, et la moyenne porte sur tous."
                ),
                run=self._exploreConfig,
                codeSource=(self.connectControls, self.applyPolicy),
                references=[
                    ("QSimulationControlPanel.setVisibleSettings", edustem_doc_url(Panel, "setVisibleSettings")),
                    ("QSimulationEngine.setDeliveryPolicy", edustem_doc_url(Engine, "setDeliveryPolicy")),
                ],
            ),
        ]
