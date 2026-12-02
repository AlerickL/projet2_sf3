"""Notion 4.4 : un panneau qui lance sa simulation, la laisse finir, puis réagit à la fin.

La page crée la fenêtre de Simulab, présente une simulation qui a une fin,
`BallThrow`, un tir d'une balle qui finit au sol, avec ses paramètres,
`BallThrowParameters`, puis le panneau qui la lance, `QBallThrowPanel`,
écrit pour ce guide : un bouton « Lancer » change le tir par un paramètre
qui réinitialise, réinitialise toujours, puis démarre le moteur ; le
panneau réagit à `simulationFinished` en lisant l'instantané final. Ses
tests, `BallThrowPanelTests`, attendent la fin d'un tir, puis d'un second.

Étapes couvertes : récapitulatif, la fin d'une simulation et le panneau ;
les paramètres du tir, en unités du modèle ; la simulation du tir et sa
propriété `finished` ; le constructeur du panneau, un bouton et non un
réglage, et `showParameters` ; le grisage du bouton, `updateSettings` ; la
réaction à la fin ; le lancer ; ce que `checkPanel` ne voit pas ; le test
de la fin, par `waitUntil` ; le test d'un second tir. L'étape « À vous »
relance, prédit la portée, rétablit les valeurs par défaut, et envoie
`start()` au moteur d'une simulation finie. Le nom de ce module ne commence
pas par ``test_`` : la découverte des tests du dépôt ne lance pas
`BallThrowPanelTests`.

Code propre à la notion, au niveau du module : `BallThrowParameters`,
`BallThrow`, la simulation du tir, `QBallThrowPanel`, son panneau, et
`BallThrowPanelTests`, les tests du panneau.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met en pause les
moteurs des panneaux quand la page est cachée ; `_resetState` arrête et
détruit ces moteurs, puis retire et détruit la fenêtre de Simulab.

Chaque étape est une méthode de `QTopicThrowPanelTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import math
import unittest
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final, override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_check import checkSimulation
from ...simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy, periodForRate
from ...simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsState
from ...simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulab.widgets.panel_check import checkPanel
from ...simulab.widgets.panel_test_case import PanelTestCase
from ...simulab.widgets.panel_tool_tip import panelToolTip
from ...simulab.widgets.q_simulab_window import QSimulabWindow
from ...simulab.widgets.q_simulation_panel import QSimulationPanel
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# Python's documentation of unittest: assertAlmostEqual(), with its delta.
_AssertAlmostEqualUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.assertAlmostEqual"
# Python's documentation of str.replace().
_StrReplaceUrl = "https://docs.python.org/3/library/stdtypes.html#str.replace"
# Python's documentation of math.radians() and math.degrees().
_RadiansUrl = "https://docs.python.org/3/library/math.html#math.radians"


@dataclass(frozen=True)
class BallThrowParameters:
    """Les paramètres du tir, en unités du SI : l'angle en radians."""

    MinSpeed: ClassVar[float] = 1.0
    """La plus petite vitesse de lancement, en m/s."""
    MaxSpeed: ClassVar[float] = 6.5
    """La plus grande vitesse de lancement, en m/s."""
    MinAngle: ClassVar[float] = math.radians(5.0)
    """Le plus petit angle, en radians : 5°."""
    MaxAngle: ClassVar[float] = math.radians(85.0)
    """Le plus grand angle, en radians : 85°."""

    speed: float = field(default=6.0, metadata={"reset": True})
    """La vitesse de lancement, en m/s. La changer réinitialise."""
    angle: float = field(default=math.radians(30.0), metadata={"reset": True})
    """L'angle au-dessus de l'horizontale, en radians. Le changer réinitialise."""

    def __post_init__(self) -> None:
        # Écrit ainsi, le test refuse aussi NaN : toute comparaison avec NaN est fausse.
        if not self.MinSpeed <= self.speed <= self.MaxSpeed:
            raise ValueError(f"speed doit aller de 1 à 6,5 m/s, pas {self.speed!r}")
        if not self.MinAngle <= self.angle <= self.MaxAngle:
            raise ValueError(
                f"angle doit aller de 5° à 85°, en radians, pas {self.angle!r}"
            )


class BallThrow(Simulation[BouncingBallsState, BallThrowParameters]):
    """Une balle lancée depuis le sol, qui vole jusqu'à retomber au sol."""

    TimeStep: Final[float] = 0.001
    """Le pas de temps, en secondes : 1 ms, comme les balles."""
    BoxSize: Final[float] = 5.0
    """Le côté de la boîte de la vue des balles, en mètres."""

    def __init__(self, parameters: BallThrowParameters = BallThrowParameters()) -> None:
        """Construit le tir avec ses paramètres, la balle au départ."""
        super().__init__(parameters)
        # L'état : une rangée, la balle ; ses colonnes, x et y. reset() le remplit.
        self.__positions: np.ndarray = np.empty((1, 2))
        self.__velocities: np.ndarray = np.empty((1, 2))
        self.__landed: bool = False
        self.reset()

    @property
    @override
    def dt(self) -> float:
        return self.TimeStep

    @override
    def engineConfig(self) -> EngineConfig:
        # Un tic en temps réel, à 125 Hz, comme les balles : le vol dure ce qu'il dure.
        return EngineConfig(tickPeriod=periodForRate(125.0))

    @override
    def reset(self) -> None:
        # La balle au sol, contre le mur gauche : son centre à un rayon de chacun.
        p = self.parameters()
        radius = BouncingBalls.Radius
        self.__positions = np.array([[radius, radius]])
        velocity = (p.speed * math.cos(p.angle), p.speed * math.sin(p.angle))
        self.__velocities = np.array([velocity])
        self.__landed = False

    @override
    def step(self) -> None:
        # Euler semi-implicite, comme les balles : la vitesse, puis la position.
        self.__velocities[:, 1] -= BouncingBalls.Gravity * self.TimeStep
        self.__positions += self.__velocities * self.TimeStep
        # La fin : le centre passe sous un rayon du sol, la balle le touche.
        if self.__positions[0, 1] < BouncingBalls.Radius:
            self.__landed = True

    @property
    @override
    def finished(self) -> bool:
        return self.__landed

    @override
    def frozenState(self) -> BouncingBallsState:
        return BouncingBallsState(frozenCopy(self.__positions),
                                  frozenCopy(self.__velocities),
                                  BouncingBalls.Radius, self.BoxSize,
                                  BouncingBalls.Gravity)


class QBallThrowPanel(QSimulationPanel[BallThrow]):
    """Le panneau du tir : préparer le tir, lancer, lire où la balle retombe."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation, sa vue, le tir et l'issue.

        Args:
            parent: Le widget parent ; les onglets de Simulab le remplacent.
        """
        # 1. La simulation, au tir par défaut, passée à la base, qui crée le moteur.
        #    Le moteur prend la configuration qu'elle propose : un tic en temps réel.
        super().__init__(BallThrow(), parent)

        # 2. La vue ; à sa droite, deux boîtes sans valeur, le bouton, l'issue.
        self.__view: QBouncingBallsView = QBouncingBallsView()
        self.__speedBox: QDoubleSpinBox = QDoubleSpinBox()
        self.__speedBox.setDecimals(1)
        self.__speedBox.setRange(BallThrowParameters.MinSpeed,
                                 BallThrowParameters.MaxSpeed)
        self.__angleBox: QDoubleSpinBox = QDoubleSpinBox()
        self.__angleBox.setDecimals(0)
        # L'écran montre des degrés ; les paramètres gardent des radians.
        self.__angleBox.setRange(math.degrees(BallThrowParameters.MinAngle),
                                 math.degrees(BallThrowParameters.MaxAngle))
        # Les infobulles, après setRange() : l'aide y écrit les bornes des boîtes.
        # Leur défaut : le tir de départ, celui de la simulation passée à la base.
        defaults = self.engine().parameters()
        self.__speedBox.setToolTip(panelToolTip(
            "Vitesse", "La vitesse de lancement de la balle, en m/s.",
            self.__speedBox, default=defaults.speed))
        self.__angleBox.setToolTip(panelToolTip(
            "Angle", "L'angle du tir au-dessus de l'horizontale, en degrés.",
            self.__angleBox, default=math.degrees(defaults.angle)))
        self.__launchButton: QPushButton = QPushButton("Lancer")
        self.__outcomeLabel: QLabel = QLabel()
        form = QFormLayout()
        form.addRow("Vitesse (m/s)", self.__speedBox)
        form.addRow("Angle (°)", self.__angleBox)
        form.addRow(self.__launchButton)
        form.addRow(self.__outcomeLabel)
        layout = QHBoxLayout(self)
        layout.addWidget(self.__view, 1)
        layout.addLayout(form)

        # 3. Les branchements, dans le constructeur qui crée le moteur.
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.__launchButton.clicked.connect(self.launch)
        self.engine().simulationFinished.connect(self.__announceLanding)
        self.engine().simulationReset.connect(self.__outcomeLabel.clear)

        # 4. En dernier : les boîtes montrent le tir de la simulation.
        self.showParameters(self.engine().parameters())

    @override
    @Slot(object)
    def showParameters(self, parameters: BallThrowParameters) -> None:
        """Montre le tir de parameters dans les deux boîtes, l'angle en degrés."""
        # Les boîtes n'envoient rien au moteur : rien à bloquer.
        self.__speedBox.setValue(parameters.speed)
        self.__angleBox.setValue(math.degrees(parameters.angle))

    @Slot()
    def launch(self) -> None:
        """Change le tir pour celui des boîtes, réinitialise, puis démarre."""
        speed = self.__speedBox.value()
        degrees = self.__angleBox.value()
        engine = self.engine()
        # 1. Le tir : ses deux champs portent la métadonnée reset.
        engine.changeParameters(speed=speed, angle=math.radians(degrees))
        value = f"{speed:.1f} m/s à {degrees:.0f}°".replace(".", ",")
        self.parameterChanged.emit("Tir", value)
        # 2. Toujours réinitialiser : un tir inchangé ne réinitialise pas,
        #    et une simulation finie ignore start().
        engine.reset()
        # 3. Démarrer.
        engine.start()

    @Slot()
    def __announceLanding(self) -> None:
        """Écrit où et quand la balle a touché le sol, puis l'annonce."""
        # L'instantané final, déjà livré : la balle au sol, au pas de la fin.
        snapshot = self.engine().lastSnapshot()
        state = snapshot.state
        distance = state.positions[0, 0] - state.radius  # le départ : x = R
        text = f"Au sol à {distance:.2f} m, après {snapshot.time:.2f} s"
        text = text.replace(".", ",")
        self.__outcomeLabel.setText(text)
        self.messageRequested.emit(text)

    @override
    def shortTitle(self) -> str:
        return "Tir"

    @override
    def longTitle(self) -> str:
        return "Le tir d'une balle, jusqu'au sol"

    @override
    def summary(self) -> str:
        return "Une balle lancée depuis le sol vole, puis retombe."

    @override
    def description(self) -> str:
        return (
            "# Le tir d'une balle\n\n"
            "Une balle part du sol avec une vitesse et un angle, vole sous la "
            "pesanteur, sans frottement, puis retombe. La simulation finit "
            "quand elle touche le sol.\n\n"
            "Le bouton Lancer change le tir pour celui des boîtes, puis démarre."
        )

    @override
    def view(self) -> QBouncingBallsView:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        """Active Lancer à l'arrêt seulement : un lancer réinitialise."""
        stopped = runState is QSimulationEngine.RunState.Stopped
        self.__launchButton.setEnabled(stopped)

    @override
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        return None  # n'exporte pas l'état

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return None  # aucun graphique

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        return None  # aucune image


class BallThrowPanelTests(PanelTestCase):
    """Les tests du panneau du tir."""

    @override
    def setUp(self) -> None:
        """Crée le panneau du tir de chaque test, après la préparation de la base."""
        super().setUp()
        self.panel = self.track(QBallThrowPanel())

    def testFollowsTheContract(self) -> None:
        """Le panneau respecte le contrat, paramètres compris."""
        self.assertFollowsContract(self.panel, changes={"speed": 5.0})

    def testLaunchFollowsRunState(self) -> None:
        """Lancer n'est actif qu'à l'arrêt, sans démarrer le moteur."""
        button = self.panel.findChild(QPushButton)
        self.panel.updateSettings(QSimulationEngine.RunState.Stopped)
        self.assertTrue(button.isEnabled())
        self.panel.updateSettings(QSimulationEngine.RunState.Running)
        self.assertFalse(button.isEnabled())
        self.panel.updateSettings(QSimulationEngine.RunState.Error)
        self.assertFalse(button.isEnabled())

    def testLaunchLands(self) -> None:
        """Un tir finit au sol, à la portée attendue, et annonce sa fin."""
        messages: list[str] = []
        self.panel.messageRequested.connect(messages.append)
        self.panel.launch()
        self.assertTrue(self.waitUntil(self.panel.engine().isFinished),
                        "la balle n'a pas touché le sol en 5 s")
        state = self.panel.engine().lastSnapshot().state
        # La portée sans frottement, v² sin 2θ / g, au tir par défaut.
        parameters = BallThrowParameters()
        speed, angle = parameters.speed, parameters.angle
        expected = speed ** 2 * math.sin(2.0 * angle) / state.gravity
        distance = state.positions[0, 0] - state.radius
        self.assertAlmostEqual(distance, expected, delta=0.05)
        self.assertLessEqual(state.positions[0, 1], state.radius)
        self.assertEqual(len(messages), 1)

    def testRelaunchAnnouncesAgain(self) -> None:
        """Un second tir, après la fin du premier, annonce sa fin à son tour."""
        messages: list[str] = []
        self.panel.messageRequested.connect(messages.append)
        self.panel.launch()
        self.assertTrue(self.waitUntil(lambda: len(messages) == 1),
                        "le premier tir n'annonce pas sa fin")
        self.panel.launch()
        self.assertTrue(self.waitUntil(lambda: len(messages) == 2),
                        "le second tir n'annonce pas sa fin")


class QTopicThrowPanelTab(QWidget):
    """Onglet de la notion 4.4 : un panneau qui lance sa simulation et réagit à sa fin.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        simulab: La fenêtre de Simulab, créée par `createSimulab`, ou None
            avant elle.
        simulabLayout: Le layout de la zone de gauche qui reçoit la fenêtre.
        panel: Le panneau du tir, créé par `addThrowPanel`, ou None avant lui.
        readout: La lecture sous la fenêtre (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        startButton: Le bouton qui envoie start() au moteur du panneau.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Un panneau qui lance sa simulation"
    TabToolTip = ("QBallThrowPanel : un bouton qui change le tir et lance, simulationFinished, et des tests qui "
                  "attendent la fin")
    RecommendedPanelWidth = 760
    Objective = (
        "Écrire une simulation qui a une fin, avec ses paramètres, puis un panneau qui la lance lui-même sur "
        "un bouton et réagit à sa fin ; tester ce panneau jusqu'à la fin d'un tir, puis d'un second."
    )
    KeyConcepts = [
        "<b>Unités du modèle</b> : les paramètres en unités du SI et en radians, l'écran en degrés.",
        "<b>Simulation qui a une fin</b> : un drapeau mis par le pas de la fin, effacé par la "
        "réinitialisation.",
        "<b>Bouton qui lance</b> : un paramètre qui réinitialise, une réinitialisation, puis un démarrage, "
        "dans cet ordre.",
        "<b>Grisage d'un bouton</b> : actif à l'arrêt seulement, comme un réglage qui réinitialise.",
        "<b>Réaction à la fin</b> : lire l'issue dans l'instantané final, l'afficher, l'annoncer.",
        "<b>Ce que la vérification ne voit pas</b> : la marche du moteur, un bouton poussoir.",
        "<b>Attendre la fin</b> : un tir, puis un second, dont la fin se compte par ses messages.",
    ]
    KeyApis = [
        "Simulation.finished", "Simulation.parameters", "EngineConfig", "QSimulationEngine.changeParameters",
        "QSimulationEngine.reset",
        "QSimulationEngine.start", "QSimulationEngine.simulationFinished", "QSimulationEngine.lastSnapshot",
        "QSimulationEngine.isFinished", "QSimulationEngine.simulationReset",
        "QSimulationPanel.showParameters", "QSimulationPanel.updateSettings",
        "QSimulationPanel.messageRequested", "checkPanel", "PanelTestCase.waitUntil",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.simulab: QSimulabWindow | None = None
        self.panel: QBallThrowPanel | None = None
        self.readout = QReadoutLabel()
        # The controls: created once, hidden, connected by the step that reveals them.
        self.controls = QControlPanel()
        self.startButton = self.controls.addButton("start() au moteur")

        self.simulabLayout = QVBoxLayout()
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.simulabLayout, 1)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Arrête et détruit les moteurs des panneaux, puis retire et détruit la fenêtre de Simulab."""
        self.controls.resetControls()
        shutDownEngines(self)
        if self.simulab is not None:
            self.simulab.setParent(None)
            self.simulab.deleteLater()
        self.simulab = None
        self.panel = None
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createSimulab(self) -> None:
        """Crée la fenêtre de Simulab, vide, et la range dans la page (notion 4.1)."""
        self.simulab = QSimulabWindow()
        self.simulabLayout.addWidget(self.simulab)

    def _parametersOnly(self) -> None:
        """Une classe de paramètres : rien ne s'exécute."""

    def checkThrow(self) -> None:
        """Vérifie un tir neuf, avec un autre tir, puis écrit les problèmes trouvés."""
        changes = {"speed": 5.0}
        problems = checkSimulation(BallThrow(), changes=changes)
        self.readout.setText(
            f"checkSimulation(BallThrow(), changes={changes}) -> {problems}"
        )

    def _constructorOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def addThrowPanel(self) -> None:
        """Crée le panneau du tir et l'ajoute à Simulab, dans un nouvel onglet."""
        self.panel = QBallThrowPanel()
        self.simulab.addSimulationPanel(self.panel)

    def _reactionOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def launchThrow(self) -> None:
        """Lance le tir, comme un clic sur Lancer."""
        self.panel.launch()

    def runButtonTests(self) -> None:
        """Lance les deux premiers tests, un à la fois, et écrit leur verdict."""
        testNames = ["testFollowsTheContract", "testLaunchFollowsRunState"]
        lines = []
        for testName in testNames:
            test = BallThrowPanelTests(testName)
            result = unittest.TestResult()
            unittest.TestSuite([test]).run(result)
            failed = result.failures + result.errors
            lines.append(f"{testName} ... {'FAIL' if failed else 'ok'}")
        self.readout.setText("\n".join(lines))

    def runLandingTest(self) -> None:
        """Lance le test de l'atterrissage, puis écrit son verdict."""
        test = BallThrowPanelTests("testLaunchLands")
        result = unittest.TestResult()
        unittest.TestSuite([test]).run(result)
        failed = result.failures + result.errors
        self.readout.setText(f"testLaunchLands ... {'FAIL' if failed else 'ok'}")

    def runEachTest(self) -> None:
        """Lance les quatre tests du panneau, un à la fois, et écrit leur verdict."""
        testNames = ["testFollowsTheContract", "testLaunchFollowsRunState",
                     "testLaunchLands", "testRelaunchAnnouncesAgain"]
        lines = []
        for testName in testNames:
            test = BallThrowPanelTests(testName)
            result = unittest.TestResult()
            unittest.TestSuite([test]).run(result)
            failed = result.failures + result.errors
            lines.append(f"{testName} ... {'FAIL' if failed else 'ok'}")
        self.readout.setText("\n".join(lines))

    def connectControls(self) -> None:
        """Relie le bouton au slot qui envoie start() au moteur du panneau."""
        self.startButton.clicked.connect(self.startEngine)

    @Slot()
    def startEngine(self) -> None:
        """Envoie start() au moteur du panneau, puis écrit s'il est fini."""
        engine = self.panel.engine()
        engine.start()
        self.readout.setText(f"isFinished() -> {engine.isFinished()}")

    def _exploreThrow(self) -> None:
        """Connecte le bouton, puis le révèle."""
        self.connectControls()
        self.controls.reveal(self.startButton)

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Engine = QSimulationEngine
        Panel = QSimulationPanel
        Throw = QBallThrowPanel
        Tests = BallThrowPanelTests
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : la fin d'une simulation et le panneau",
                explanation=(
                    "Le code ne montre rien de nouveau : la fenêtre de Simulab, sans panneau, créée et "
                    "rangée dans la page comme en notion 4.1. Cette notion réunit des gestes déjà "
                    "présentés, la plupart en mots seulement :"
                    "<ul>"
                    "<li>la propriété facultative <code>finished</code> du contrat. Une simulation qui a "
                    "une fin la redéfinit : <code>step()</code> la rend vraie au pas qui termine la "
                    "simulation, <code>reset()</code> la rend de nouveau fausse (notion 1.1) ;</li>"
                    "<li>le moteur lit <code>finished</code> après chaque pas, et s'arrête au pas exact "
                    "de la fin. Une simulation finie ignore <code>start()</code> jusqu'à une "
                    "réinitialisation (notion 1.2) ;</li>"
                    "<li>un panneau peut démarrer lui-même son moteur, par "
                    "<code>engine().start()</code> (notion 4.1, étape « Le moteur : créé par la base, "
                    "et les méthodes fournies ») ; le moteur annonce la fin par le signal "
                    "<code>simulationFinished</code>, que cette notion présente ;</li>"
                    "<li>les paramètres d'une simulation, une dataclass figée, et la métadonnée "
                    "<code>reset</code> d'un champ dont le changement réinitialise la simulation "
                    "(notion 2.1) ; <code>changeParameters()</code> du moteur, qui les change (notion "
                    "2.3) ; <code>showParameters()</code> du panneau, qui les montre (notion 4.2) ;</li>"
                    "<li><code>waitUntil()</code>, dans un test, fait tourner la boucle d'événements "
                    "jusqu'à une condition (notion 4.3).</li>"
                    "</ul>"
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme rappelle le contrat, réduit aux trois membres de la fin : "
                    "<code>finished</code>, que <code>step()</code> rend vraie et que "
                    "<code>reset()</code> rend fausse. La propriété <code>finished</code> n'est pas en "
                    "italique : elle n'est pas abstraite, et son corps rend <code>False</code>."
                    "<br><br>Aucune simulation du guide n'avait encore de fin : l'aiguille, les balles "
                    "et le trafic tournent sans fin. Cette notion en écrit une : un tir, une balle "
                    "lancée depuis le sol, qui vole jusqu'à retomber. Puis un panneau qui la lance "
                    "lui-même, sur un bouton, et qui lit où elle est retombée. Le même patron sert à un "
                    "jeu, comme une fronde gravitationnelle, où un projectile lancé près d'une planète "
                    "finit sur sa cible."
                ),
                run=self.createSimulab,
                diagram=uml_diagram("contract-finished"),
                references=[
                    ("Simulation.finished", edustem_doc_url(Simulation, "finished")),
                    ("QSimulationEngine.simulationFinished", edustem_doc_url(Engine, "simulationFinished")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les paramètres du tir : BallThrowParameters",
                explanation=(
                    "La classe <code>BallThrowParameters</code>, écrite pour ce guide dans le module de "
                    "cette notion, déclare les paramètres du tir, comme "
                    "<code>BouncingBallsParameters</code> ceux des balles (notion 2.1) : une dataclass "
                    "figée, un champ par grandeur, chacun avec son défaut. Les deux champs définissent "
                    "le tir :"
                    "<ul>"
                    "<li><code>speed</code>, la vitesse de lancement, en mètres par seconde : 6 m/s par "
                    "défaut ;</li>"
                    "<li><code>angle</code>, l'angle au-dessus de l'horizontale, <b>en radians</b> : "
                    "<code>math.radians(30.0)</code> par défaut.</li>"
                    "</ul>"
                    "Les deux portent la métadonnée <code>reset</code> : ils donnent la vitesse de "
                    "départ, et les changer recrée l'état initial. Les bornes sont des constantes de "
                    "classe, <code>ClassVar</code>, que <code>__post_init__()</code> vérifie et lève "
                    "<code>ValueError</code> au-delà (notion 2.1)."
                    "<br><br><b>Les unités du modèle.</b> Un paramètre s'écrit dans l'unité du modèle : "
                    "le SI, et les angles en radians, l'unité de <code>math.cos()</code> et "
                    "<code>math.sin()</code>. Le fichier de l'expérience et les tests écrivent ces "
                    "unités. L'écran, lui, peut montrer une autre unité, plus parlante : le panneau "
                    "montre des degrés, et convertit (étape « Le panneau du tir »). La fonction "
                    "<code>math.radians()</code> convertit des degrés en radians ; "
                    "<code>math.degrees()</code>, l'inverse."
                    "<br><br><b>Les bornes.</b> De 1 à 6,5 m/s, et de 5° à 85°. Avec elles, la balle "
                    "retombe toujours dans la boîte de 5 m de la vue des balles : la plus grande "
                    "portée, à 6,5 m/s et 45°, est de 4,31 m, comptée depuis le départ, sous la "
                    "pesanteur des balles, g = 9,81 m/s² (notion 2.1)."
                    "<br><br>Rien ne s'exécute : l'étape suivante présente la simulation qui lit ces "
                    "paramètres."
                ),
                run=self._parametersOnly,
                codeSource=(BallThrowParameters,),
                references=[("math.radians", _RadiansUrl)],
            ),
            QStepWalkthrough.Step(
                title="Une simulation qui a une fin : finished",
                explanation=(
                    "La classe <code>BallThrow</code>, écrite pour ce guide dans le module de cette "
                    "notion, implémente le contrat <code>Simulation</code> (notion 1.1). Elle déclare "
                    "ses paramètres par son second paramètre de type, "
                    "<code>Simulation[BouncingBallsState, BallThrowParameters]</code>, comme les balles "
                    "(notion 2.1). Une balle part du sol, dans le coin inférieur gauche de la boîte, "
                    "avec la vitesse et l'angle de ses paramètres. Elle vole sous la pesanteur, sans "
                    "frottement, puis retombe."
                    "<ul>"
                    "<li><b>Les constantes</b> : le pas de temps, <code>TimeStep</code>, 1 ms, comme "
                    "les balles (notion 2.1), et la boîte de 5 m, <code>BoxSize</code> ;</li>"
                    "<li><b>Le constructeur</b> reçoit les paramètres, par défaut "
                    "<code>BallThrowParameters()</code>, et les passe à la base, en premier, par "
                    "<code>super().__init__(parameters)</code> (notion 2.1). Puis il prépare l'état, une "
                    "rangée de deux colonnes, et appelle <code>reset()</code> ;</li>"
                    "<li><b>engineConfig()</b> propose un tic en temps réel, à 125 Hz, comme les balles "
                    "(notion 2.1) ;</li>"
                    "<li><b>reset()</b> lit les paramètres par <code>self.parameters()</code>, dans une "
                    "variable courte, <code>p</code>. Il pose la balle au départ, son centre en (R, R), "
                    "R étant le rayon des balles, <code>BouncingBalls.Radius</code>, 0,05 m (notion "
                    "2.1) : la balle touche le sol et le mur gauche. Les fonctions "
                    "<code>math.cos()</code> et <code>math.sin()</code> de l'angle donnent les deux "
                    "composantes de la vitesse. Puis <code>reset()</code> efface le drapeau "
                    "<code>__landed</code> ;</li>"
                    "<li><b>step()</b> suit la méthode d'Euler semi-implicite des balles (notion 2.1) : "
                    "la vitesse d'abord, sous la pesanteur <code>BouncingBalls.Gravity</code>, puis la "
                    "position. Il n'y a ni mur ni rebond. Quand le centre passe sous R, la balle a "
                    "touché le sol : <code>step()</code> met le drapeau. L'indexation "
                    "<code>[0, 1]</code> lit la rangée 0, la balle, et la colonne 1, son <i>y</i> ; "
                    "<code>[:, 1]</code>, la colonne <i>y</i> de toutes les rangées, ici une seule ;</li>"
                    "<li><b>finished</b> rend le drapeau. Sa redéfinition porte "
                    "<code>@property</code> puis <code>@override</code>, comme celle de "
                    "<code>dt</code> ;</li>"
                    "<li><b>frozenState()</b> rend un état figé des balles, un "
                    "<code>BouncingBallsState</code> (notion 2.1), à une seule balle. La fonction "
                    "<code>frozenCopy()</code> en copie les deux tableaux, en lecture seule (notion "
                    "1.1).</li>"
                    "</ul>"
                    "<b>Pourquoi un drapeau.</b> Le contrat n'en impose pas. Il veut que "
                    "<code>step()</code> rende <code>finished</code> vraie au pas de la fin, qu'elle "
                    "reste vraie jusqu'au <code>reset()</code>, et qu'elle lise l'état sans rien "
                    "calculer (notion 1.1). Une propriété qui rendrait <code>y &lt; R</code> "
                    "marcherait aussi : fausse au départ, où <code>reset()</code> pose y = R, et vraie "
                    "au pas qui passe sous R ; le moteur ne calcule plus de pas ensuite. Le drapeau est "
                    "un choix : il garde la règle de la fin dans <code>step()</code>, là où se calcule "
                    "le mouvement, et <code>finished</code> le rend sans refaire le test. Le piège "
                    "serait <code>y &lt;= R</code> : vraie dès le départ, puisque la balle part au "
                    "sol."
                    "<br><br><b>Pourquoi l'état des balles.</b> Le tir rend l'état figé de la notion "
                    "2.1, à une balle, pour que la vue des balles, <code>QBouncingBallsView</code> "
                    "(notion 2.2), le dessine tel quel : une balle dans la boîte de 5 m."
                    "<br><br>La méthode <code>checkThrow()</code> vérifie un tir neuf par "
                    "<code>checkSimulation()</code> (notion 1.1), avec un autre tir, "
                    "<code>changes</code>, comme pour les balles (notion 2.1). La liste vide dit "
                    "qu'aucune règle n'est enfreinte, celle de <code>finished</code> comprise : un "
                    "booléen, faux après <code>reset()</code>. Appelée sans <code>steps</code>, comme "
                    "ici, la fonction ne calcule que cinq pas (notion 1.1). Cinq pas ne suffisent pas "
                    "au vol : la vérification ne voit pas la fin. La base des panneaux copie aussi la "
                    "simulation par <code>copy.deepcopy()</code> (notion 4.1) : <code>BallThrow</code>, "
                    "faite de nombres, de tableaux numpy et de paramètres figés, se copie sans rien de "
                    "plus."
                ),
                run=self.checkThrow,
                codeSource=(BallThrow, self.checkThrow),
                references=[
                    ("Simulation.finished", edustem_doc_url(Simulation, "finished")),
                    ("checkSimulation", edustem_doc_url(Simulation, checkSimulation)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le panneau du tir : un bouton, pas un réglage",
                explanation=(
                    "La classe <code>QBallThrowPanel</code>, écrite pour ce guide, dérive de "
                    "<code>QSimulationPanel[BallThrow]</code> : le paramètre de type <code>Sim</code> "
                    "de la base vaut <code>BallThrow</code>. Elle dérive de la base, et non du panneau "
                    "minimal : celui-ci crée deux cents balles, et sa boîte du nombre de balles "
                    "n'aurait pas de sens ici. Son constructeur suit les quatre sections du panneau "
                    "minimal (notion 4.2) :"
                    "<ul>"
                    "<li><b>1.</b> la simulation, au tir par défaut, passée à la base, qui crée le "
                    "moteur. Le moteur prend le tic que propose la simulation ;</li>"
                    "<li><b>2.</b> la vue des balles, puis, à sa droite, le tir : deux boîtes numériques "
                    "décimales, des <code>QDoubleSpinBox</code>, pour la vitesse et l'angle ; un "
                    "bouton, un <code>QPushButton</code>, « Lancer » ; une étiquette, un "
                    "<code>QLabel</code>, vide, pour l'issue du tir. La méthode <code>setDecimals(n)</code> "
                    "d'une boîte décimale fixe le nombre de décimales qu'elle affiche et retient : une "
                    "pour la vitesse, aucune pour l'angle. Les bornes des boîtes, par "
                    "<code>setRange()</code>, sont celles de <code>BallThrowParameters</code> ; celles "
                    "de l'angle, converties en degrés par <code>math.degrees()</code>. Puis chaque "
                    "boîte reçoit son infobulle de <code>panelToolTip()</code> (notion 4.2), avec pour "
                    "défaut le tir de départ, que rend <code>parameters()</code> du moteur. L'infobulle "
                    "écrit chaque valeur comme la boîte l'écrit, avec ses décimales : le défaut de "
                    "l'angle, <code>math.degrees()</code> de 30° en radians, s'y lit 30. Les unités sont "
                    "dans la phrase, comme dans le libellé : ces boîtes n'ont pas de suffixe. La méthode "
                    "<code>addRow()</code> d'un <code>QFormLayout</code>, avec un seul widget, l'étend "
                    "sur toute la rangée ;</li>"
                    "<li><b>3.</b> les branchements : la vue sur la livraison ; le signal "
                    "<code>clicked</code> du bouton sur le slot <code>launch()</code> (étape "
                    "« Lancer »), public : un test l'appelle comme un clic (étape « Tester la fin ») ; <code>simulationFinished</code> sur le slot de la fin (étape "
                    "« Réagir à la fin ») ; <code>simulationReset</code> sur <code>clear()</code> de "
                    "l'étiquette ;</li>"
                    "<li><b>4.</b> en dernier, <code>showParameters()</code>, avec les paramètres du "
                    "moteur : les boîtes partent du tir de la simulation.</li>"
                    "</ul>"
                    "<b>Un bouton, pas un réglage.</b> Les deux boîtes ne sont branchées sur rien : les "
                    "changer ne touche pas la simulation. Elles préparent le tir suivant. Seul un clic "
                    "sur Lancer lit leurs valeurs et change le tir."
                    "<br><br><b>Les boîtes montrent les paramètres.</b> Le tir change aussi sans le "
                    "bouton : par un fichier, ou par <i>Restore defaults</i> (notion 4.3). La "
                    "redéfinition de <code>showParameters()</code> montre alors le tir dans les boîtes, "
                    "l'angle converti en degrés. Elle ne bloque aucun signal : les boîtes n'envoient "
                    "rien au moteur. La boîte de l'angle arrondit au degré : un fichier qui donne un "
                    "angle plus fin le montre arrondi, et un clic sur Lancer enverrait l'angle arrondi."
                    "<br><br><b>L'étiquette vidée.</b> Le slot <code>clear()</code> de "
                    "<code>QLabel</code> efface son texte. Le moteur émet "
                    "<code>simulationReset</code> à chaque réinitialisation, juste avant l'instantané "
                    "de l'état initial (notion 4.3) : l'issue du tir précédent disparaît quand la balle "
                    "revient au départ. Un <code>QLabel</code> ordinaire convient : son texte change "
                    "une fois par tir, et non à chaque instantané. Une mesure suivie pendant le vol, "
                    "comme la hauteur, irait dans un <code>QMeasureLabel</code> lu par un minuteur "
                    "(notion 3.4)."
                    "<br><br>Les neuf méthodes abstraites de la base sont redéfinies comme dans le "
                    "panneau minimal (notion 4.2), chacune en quelques lignes : quatre textes "
                    "d'identité, la vue, et trois exportations qui rendent <code>None</code>. Seule "
                    "<code>updateSettings()</code> diffère : elle vient à l'étape suivante. Le slot "
                    "<code>launch()</code> et le slot de la fin, en plan, viennent ensuite."
                    "<br><br>Rien ne s'exécute : à gauche, Simulab reste sans panneau. L'étape "
                    "suivante crée le panneau du tir et l'y ajoute."
                ),
                run=self._constructorOnly,
                codeSource=(Outline(Throw, complete=["__init__", "showParameters", "shortTitle", "longTitle",
                                                     "summary", "description", "view", "exportStateTable",
                                                     "exportPlotTables", "exportImages"],
                                    bodyComment="étapes suivantes"),),
                references=[
                    ("QDoubleSpinBox", qt_doc_url("QtWidgets", "QDoubleSpinBox")),
                    ("QPushButton", qt_doc_url("QtWidgets", "QPushButton")),
                    ("QLabel.clear", qt_doc_url("QtWidgets", "QLabel", "clear")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le grisage d'un bouton : updateSettings()",
                explanation=(
                    "Un clic sur Lancer réinitialise la simulation. Le bouton suit donc la ligne des "
                    "réglages qui réinitialisent, dans la règle du grisage (notion 4.1) :"
                    "<ul>"
                    "<li>actif à l'arrêt, <code>RunState.Stopped</code>. Une simulation finie est à "
                    "l'arrêt : Lancer y est actif, et c'est par lui qu'on relance ;</li>"
                    "<li>grisé en marche, <code>RunState.Running</code> : un clic effacerait le vol "
                    "en cours ;</li>"
                    "<li>grisé en erreur, <code>RunState.Error</code> : la simulation ne calcule plus, "
                    "et seul <i>Reset</i> en sort.</li>"
                    "</ul>"
                    "Le slot <code>updateSettings(runState)</code> range la comparaison dans "
                    "<code>stopped</code>, un booléen, puis le passe à <code>setEnabled()</code>."
                    "<br><br>Une pause ramène aussi le moteur à l'arrêt (notion 1.2) : après "
                    "<i>Pause</i>, Lancer redevient actif, et un clic recommence le tir depuis le "
                    "départ."
                    "<br><br>Les deux boîtes, elles, ne sont jamais grisées : elles ne touchent la "
                    "simulation qu'au clic de Lancer, lui-même grisé en marche. Préparer le tir suivant "
                    "pendant un vol ne change rien au vol."
                    "<br><br>La méthode <code>addThrowPanel()</code> crée le panneau du tir et l'ajoute "
                    "à Simulab par <code>addSimulationPanel()</code> (notion 4.2). La fenêtre appelle "
                    "<code>updateSettings()</code> à l'ajout : Lancer est actif. L'onglet "
                    "<b>Tir</b> montre la balle au sol, dans le coin inférieur gauche de la boîte, et "
                    "les boîtes, 6,0 m/s et 30°. Lancer marche déjà : son slot est branché depuis le "
                    "constructeur, et son code vient à l'étape « Lancer ». Les deux étapes suivantes "
                    "présentent la réaction à la fin, puis le lancer."
                ),
                run=self.addThrowPanel,
                codeSource=(Outline(Throw, members=["updateSettings"], complete=["updateSettings"]),
                            self.addThrowPanel),
                references=[("QSimulationPanel.updateSettings", edustem_doc_url(Panel, "updateSettings"))],
            ),
            QStepWalkthrough.Step(
                title="Réagir à la fin : simulationFinished",
                explanation=(
                    "Le slot privé <code>__announceLanding()</code> est branché sur "
                    "<code>simulationFinished</code> dans le constructeur. Le moteur émet ce signal une "
                    "fois par vol, sans argument, juste après le <code>snapshotReady</code> de "
                    "l'instantané final, dans la même livraison. La méthode "
                    "<code>lastSnapshot()</code> rend déjà cet instantané : dans ce slot, elle ne rend "
                    "jamais <code>None</code>. La vue l'a déjà dessiné : la balle au sol. Le code lit "
                    "donc <code>snapshot.state</code> sans garde. Un vérificateur de types, lui, "
                    "signale le <code>None</code> possible de <code>lastSnapshot()</code>, comme il "
                    "signalerait celui de <code>view()</code> avec le type de la base (notion 4.3, "
                    "étape « Les images : exportImages() et renderImage() ») ; mais ce slot ne "
                    "s'exécute qu'après une livraison."
                    "<br><br>Le panneau ne guette pas la balle au sol dans les instantanés pour "
                    "appeler alors <code>pause()</code> : à la livraison de cet instantané, le moteur "
                    "aurait déjà calculé d'autres pas. Avec <code>finished</code>, le moteur s'arrête "
                    "lui-même au pas exact de la fin, et le panneau n'a qu'à réagir au signal."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre le moteur réduit à la fin : trois de ses signaux, "
                    "<code>lastSnapshot()</code> et <code>isFinished()</code>. Puis l'instantané, dont "
                    "le champ <code>finished</code> recopie la propriété de la simulation au moment de "
                    "la publication."
                    "<br><br>Le slot lit l'issue dans l'instantané final :"
                    "<ul>"
                    "<li>la portée, la distance horizontale parcourue : "
                    "<code>positions[0, 0] - radius</code>, puisque le centre part à x = R ;</li>"
                    "<li>la durée du vol : <code>snapshot.time</code>, le temps simulé au pas de la "
                    "fin, puisque le moteur s'est arrêté à ce pas exact (notion 1.2).</li>"
                    "</ul>"
                    "Il écrit l'issue dans l'étiquette, puis l'annonce par "
                    "<code>messageRequested</code> (notion 4.1) : la fin d'un tir n'est pas un "
                    "changement de réglage. Simulab suit aussi la fin : il ajoute son propre texte au "
                    "message que la barre d'état affiche déjà, d'où « … · Simulation finished ». Le "
                    "slot du panneau passe le premier, car les slots d'un même signal s'exécutent dans "
                    "l'ordre de leurs branchements : le panneau branche le sien dans son "
                    "constructeur, Simulab le sien plus tard, quand le panneau devient courant."
                    "<br><br><b>La virgule décimale.</b> Le slot met la virgule comme "
                    "<code>summarize()</code> en notion 4.3 (étape « L'état en table : "
                    "exportStateTable() ») : <code>replace(\".\", \",\")</code> change chaque point du "
                    "texte en virgule, et le texte ne contient aucun autre point."
                    "<br><br>Rien ne s'exécute : l'étape suivante lance le tir."
                ),
                run=self._reactionOnly,
                codeSource=(Outline(Throw, members=["__announceLanding"], complete=["__announceLanding"]),),
                diagram=uml_diagram("engine-finish"),
                references=[
                    ("QSimulationEngine.simulationFinished", edustem_doc_url(Engine, "simulationFinished")),
                    ("QSimulationEngine.lastSnapshot", edustem_doc_url(Engine, "lastSnapshot")),
                    ("QSimulationPanel.messageRequested", edustem_doc_url(Panel, "messageRequested")),
                    ("str.replace", _StrReplaceUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Lancer : changer le tir, réinitialiser, puis start()",
                explanation=(
                    "Le slot public <code>launch()</code>, branché sur le bouton Lancer, lit les deux "
                    "boîtes, puis envoie trois commandes au moteur, dans l'ordre que numérotent ses "
                    "commentaires :"
                    "<ul>"
                    "<li><b>1.</b> <code>changeParameters(speed=…, angle=…)</code> (notion 2.3) : le "
                    "tir des boîtes, l'angle converti en radians par <code>math.radians()</code>. Le "
                    "panneau l'annonce aussitôt par <code>parameterChanged</code>, comme tout changement de "
                    "paramètre "
                    "(notion 4.2), avec la virgule décimale de l'étape précédente ;</li>"
                    "<li><b>2.</b> <code>reset()</code>, toujours ;</li>"
                    "<li><b>3.</b> <code>start()</code> : le moteur démarre.</li>"
                    "</ul>"
                    "Le fil du moteur traite les commandes dans l'ordre d'envoi (notion 1.2) : le "
                    "nouveau tir, puis la réinitialisation, puis le démarrage."
                    "<br><br><b>Pourquoi réinitialiser toujours.</b> Les deux champs du tir portent la "
                    "métadonnée <code>reset</code> : un tir changé réinitialise déjà la simulation. "
                    "Mais un tir identique au précédent ne change rien, et ne réinitialise pas. Or, "
                    "après un premier vol, la simulation est finie, et une simulation finie ignore "
                    "<code>start()</code> jusqu'à une réinitialisation (notion 1.2). Sans le "
                    "<code>reset()</code>, relancer le même tir ne ferait rien. Quand le tir change, "
                    "la simulation est réinitialisée deux fois : la seconde la laisse dans son état "
                    "initial, sans rien changer à ce qu'on voit."
                    "<br><br><b>Aucune valeur refusée.</b> Les boîtes ont les bornes des paramètres : "
                    "<code>changeParameters()</code> ne lève jamais d'exception ici. Les paramètres "
                    "vivent dans le moteur : le tir lancé se retrouve dans le fichier de l'expérience "
                    "(notion 4.3), et <i>Restore defaults</i> le rétablit."
                    "<br><br>La méthode <code>launchThrow()</code> appelle <code>launch()</code>, comme "
                    "un clic sur Lancer. Ce qu'on voit : la barre d'état annonce le tir, par "
                    "<code>parameterChanged</code>, puis la réinitialisation, par "
                    "<code>simulationReset</code>, comme en notion 4.3 : « Tir: 6,0 m/s à 30° · "
                    "Simulation reset ». Le démarrage remplace aussitôt ce message par « Simulation "
                    "started », trop vite pour qu'il se voie. La balle vole et se pose ; Lancer est "
                    "grisé pendant le vol. À la fin, le panneau de commande dit « Finished » et grise "
                    "<i>Start</i> et <i>Step</i>, avec <i>Tick</i>, l'entrée du menu de Step. "
                    "L'étiquette donne l'issue, « Au sol à 3,17 m, après "
                    "0,61 s », et la barre d'état l'annonce à son tour, complétée par « · Simulation "
                    "finished »."
                ),
                run=self.launchThrow,
                codeSource=(Outline(Throw, members=["launch"], complete=["launch"]), self.launchThrow),
                references=[
                    ("QSimulationEngine.changeParameters", edustem_doc_url(Engine, "changeParameters")),
                    ("QSimulationEngine.reset", edustem_doc_url(Engine, "reset")),
                    ("QSimulationEngine.start", edustem_doc_url(Engine, "start")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Ce que checkPanel() ne voit pas",
                explanation=(
                    "La classe <code>BallThrowPanelTests</code>, écrite pour ce guide, dérive de "
                    "<code>PanelTestCase</code> (notion 4.2). Comme le test du panneau complet (notion "
                    "4.3), sa méthode <code>setUp()</code> crée un panneau neuf avant chaque test. Le "
                    "code montre ses deux premiers tests."
                    "<br><br><b>Le contrat.</b> Le premier test vérifie le contrat par "
                    "<code>assertFollowsContract()</code>, avec <code>changes</code>, un autre tir : la "
                    "simulation a des paramètres. Le panneau n'a pas d'options d'affichage : "
                    "<code>viewChanges</code> garde son défaut. Il réussit. Mais "
                    "<code>checkPanel()</code> ne voit pas l'essentiel de ce panneau :"
                    "<ul>"
                    "<li>elle ne démarre jamais le moteur (notion 4.2) : ni le vol, ni la fin, ni "
                    "l'issue ;</li>"
                    "<li>elle ignore le bouton : un bouton poussoir n'est pas un réglage pour elle, "
                    "seul un bouton cochable l'est (notion 4.2, étape « Les réglages ») ;</li>"
                    "<li>elle n'apprend rien des deux boîtes. Elle les change d'un cran, mais elles "
                    "n'appellent pas le moteur : elle ne les classe pas, et n'en vérifie pas le "
                    "grisage.</li>"
                    "</ul>"
                    "<b>Le grisage du bouton.</b> Le second test vérifie donc lui-même la règle du "
                    "bouton, comme <code>checkPanel()</code> le fait pour un réglage : il appelle "
                    "<code>updateSettings()</code> avec chaque état de marche, puis lit "
                    "<code>isEnabled()</code>, sans démarrer le moteur. Le bouton est privé. La méthode "
                    "<code>findChild(type)</code> de Qt (notion 4.2, étape « À vous ») rend le premier "
                    "widget enfant de ce type, à toute profondeur, ou <code>None</code> : ici, le seul "
                    "bouton du panneau. Un test cherche ainsi un widget privé, de l'extérieur ; le code "
                    "d'un panneau, lui, passe par ses attributs, ou par un membre protégé de sa base, "
                    "comme <code>_settingsForm()</code> (notion 4.3). Les méthodes "
                    "<code>assertTrue()</code> et "
                    "<code>assertFalse()</code> de <code>unittest</code> font échouer le test si leur "
                    "argument n'est pas vrai, ou pas faux."
                    "<br><br>La méthode <code>runButtonTests()</code> lance les deux tests, un à la "
                    "fois, comme <code>runEachTest()</code> à la notion 4.3."
                ),
                run=self.runButtonTests,
                codeSource=(Outline(Tests, members=["setUp", "testFollowsTheContract",
                                                    "testLaunchFollowsRunState"],
                                    complete=["setUp", "testFollowsTheContract", "testLaunchFollowsRunState"]),
                            self.runButtonTests),
                references=[
                    ("checkPanel", edustem_doc_url(Panel, checkPanel)),
                    ("QObject.findChild", qt_doc_url("QtCore", "QObject", "findChild")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Tester la fin : waitUntil(engine().isFinished)",
                explanation=(
                    "Le troisième test lance le tir, puis attend sa fin. La condition passée à "
                    "<code>waitUntil()</code> (notion 4.3) est la méthode <code>isFinished</code> du "
                    "moteur, sans parenthèses : une fonction sans argument qui rend un booléen, ce "
                    "qu'attend <code>waitUntil()</code>. Elle devient vraie à la livraison de "
                    "l'instantané final, et redevient fausse à la livraison qui suit une "
                    "réinitialisation. Le moteur émet <code>simulationFinished</code> "
                    "juste après, dans la même livraison : quand l'attente finit, le slot de la fin a "
                    "déjà émis <code>messageRequested</code>. La méthode <code>waitUntil()</code> "
                    "évalue en effet sa condition entre deux tours de la boucle (notion 4.3), et les "
                    "deux signaux partent l'un après l'autre dans un même tour : aucune évaluation ne "
                    "tombe entre eux."
                    "<br><br>Avant de lancer, le test relie <code>messageRequested</code> à "
                    "<code>messages.append</code> : la méthode <code>append</code> de la liste, passée "
                    "comme slot, y ajoute chaque message reçu. Après l'attente, il vérifie trois "
                    "choses : deux sur l'état du dernier instantané, puis les messages :"
                    "<ul>"
                    "<li>la portée, à 5 cm de la formule v² sin 2θ / g (plus bas), au tir par "
                    "défaut, <code>BallThrowParameters()</code>. La méthode "
                    "<code>assertAlmostEqual(premier, second, delta=…)</code> de <code>unittest</code> "
                    "échoue si l'écart dépasse <code>delta</code> ;</li>"
                    "<li>la balle au sol, son centre à R ou dessous, par "
                    "<code>assertLessEqual()</code>, qui échoue si le premier argument dépasse le "
                    "second ;</li>"
                    "<li>un seul message reçu.</li>"
                    "</ul>"
                    "<b>La portée simulée et la formule.</b> Sans frottement, un tir depuis le sol "
                    "porte à v² sin 2θ / g, où v est la vitesse, θ l'angle et g la pesanteur : 3,18 m "
                    "au tir par défaut. La simulation donne 3,17 m, en 611 pas : 3 mm de moins. Deux "
                    "effets se compensent en partie :"
                    "<ul>"
                    "<li>la méthode d'Euler semi-implicite fait toucher le sol environ un pas plus "
                    "tôt, soit environ 5 mm plus près. À chaque pas, la position avance avec la "
                    "vitesse déjà réduite par la pesanteur : la trajectoire reste un peu sous la "
                    "parabole de la formule. La balle monte un peu moins, puis descend un peu plus "
                    "vite ;</li>"
                    "<li>la fin tombe sur le premier pas qui passe sous le sol, un peu après le "
                    "contact : au plus un pas plus loin, 2 mm au tir par défaut.</li>"
                    "</ul>"
                    "Le test tolère 5 cm : bien plus que ces quelques millimètres."
                    "<br><br>La méthode <code>runLandingTest()</code> lance ce test seul. Le vol dure "
                    "0,61 s : <code>waitUntil()</code> fait tourner la boucle d'événements pendant ce "
                    "temps, et la page reste active. Attendez la lecture avant de changer d'étape."
                ),
                run=self.runLandingTest,
                codeSource=(Outline(Tests, members=["testLaunchLands"], complete=["testLaunchLands"]),
                            self.runLandingTest),
                references=[
                    ("PanelTestCase.waitUntil", edustem_doc_url(PanelTestCase, "waitUntil")),
                    ("QSimulationEngine.isFinished", edustem_doc_url(Engine, "isFinished")),
                    ("unittest.TestCase.assertAlmostEqual", _AssertAlmostEqualUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un deuxième tir : attendre le message",
                explanation=(
                    "Le quatrième test lance deux fois. Après le premier vol, "
                    "<code>isFinished()</code> reste vraie jusqu'à la livraison qui suit la "
                    "réinitialisation (étape précédente). Juste après le second <code>launch()</code>, "
                    "cette livraison n'a pas encore eu lieu : une attente sur <code>isFinished()</code> "
                    "rendrait vrai tout de suite, sur la fin du premier vol."
                    "<br><br>Le test compte donc les messages du slot de la fin, un par vol. Ce "
                    "message, « Au sol à … m, après … s », part à la fin du vol, du slot branché sur "
                    "<code>simulationFinished</code> (étape « Réagir à la fin : simulationFinished ») ; "
                    "aucun ne part au lancement. Le test attend le premier avant de relancer : relancer "
                    "en plein vol effacerait ce vol, et sa fin ne viendrait jamais. Puis il relance, le "
                    "même tir, et attend le deuxième. Ce second vol n'a lieu que grâce au "
                    "<code>reset()</code> de <code>launch()</code> (étape « Lancer ») : le tir n'a pas "
                    "changé. Chaque condition est une <code>lambda</code> sans argument, comme à la "
                    "notion 4.3."
                    "<br><br>La méthode <code>runEachTest()</code> lance les quatre tests, un à la "
                    "fois, comme <code>runButtonTests()</code> (étape « Ce que checkPanel() ne voit "
                    "pas »). Les deux derniers font en tout trois vols d'environ 0,6 s, au tic en "
                    "temps réel de la simulation : attendez la lecture avant de changer d'étape."
                ),
                run=self.runEachTest,
                codeSource=(Outline(Tests, members=["testRelaunchAnnouncesAgain"],
                                    complete=["testRelaunchAnnouncesAgain"]),
                            self.runEachTest),
                references=[
                    ("QSimulationEngine.isFinished", edustem_doc_url(Engine, "isFinished")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : prédire, lancer, relancer",
                explanation=(
                    "Les deux boîtes et le bouton Lancer du panneau sont déjà branchés, depuis son "
                    "constructeur. Un seul contrôle s'ajoute, sous la lecture : un bouton "
                    "(<code>QPushButton</code>), « start() au moteur » (<code>self.startButton</code>), "
                    "qui émet <code>clicked</code>. Le slot <code>startEngine()</code> envoie "
                    "<code>start()</code> au moteur du panneau, comme <i>Start</i> de Simulab, puis "
                    "écrit <code>isFinished()</code> dans la lecture."
                    "<ul>"
                    "<li>Réglez l'angle, prédisez la portée, puis cliquez Lancer et lisez l'étiquette. "
                    "Cherchez l'angle de la plus grande portée.</li>"
                    "<li>Après la fin, <i>Start</i> de Simulab est grisé. Cliquez « start() au "
                    "moteur » : rien ne bouge, et la lecture donne <code>isFinished() -&gt; "
                    "True</code>. Le moteur ignore <code>start()</code> d'une simulation finie.</li>"
                    "<li>Cliquez <i>Reset</i> dans Simulab, puis « start() au moteur » : le même tir "
                    "repart. Les paramètres ont survécu à <code>reset()</code>.</li>"
                    "<li>Choisissez <i>Restore defaults</i> dans le menu du bouton <i>Reset</i> "
                    "(notion 4.3) : les boîtes reviennent à 6,0 m/s et 30°, par "
                    "<code>showParameters()</code>, et la balle au départ.</li>"
                    "<li>Pendant un vol, Lancer est grisé : un clic ne peut pas effacer le vol.</li>"
                    "</ul>"
                    "<b>Réponse, à lire après vos essais.</b> La plus grande portée vient à 45°, comme "
                    "pour la formule, où sin 2θ vaut alors 1."
                ),
                run=self._exploreThrow,
                codeSource=(self.connectControls, self.startEngine),
                references=[("QSimulationEngine.isFinished", edustem_doc_url(Engine, "isFinished"))],
            ),
        ]
