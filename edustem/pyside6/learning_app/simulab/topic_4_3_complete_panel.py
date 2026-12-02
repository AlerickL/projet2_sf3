"""Notion 4.3 : le panneau complet des balles, dérivé du panneau minimal, et ce que Simulab fait de chaque exportation.

La page crée la fenêtre de Simulab et y ajoute le panneau minimal de la
notion 4.2, puis le panneau complet, `QCompleteBallsPanel`, écrit pour ce
guide. Il dérive du panneau minimal, redéfinit chaque exportation, et ajoute
une option d'affichage, le fond de la vue, par `exportView` et `importView`.
La base fournit le reste : les paramètres exportés et importés, le fichier
de l'expérience. Les deux panneaux, côte à côte dans deux onglets,
répondent chacun à sa façon aux mêmes commandes de la fenêtre.

Étapes couvertes : récapitulatif, Simulab et le panneau minimal ; le panneau
complet, dérivé du minimal, dans un second onglet ; le préfixe des fichiers ;
la table de l'état ; les tables des graphiques et l'énergie au fil des
instantanés ; les images et `renderImage` ; ce que la base fournit, les
paramètres et le fichier de l'expérience ; les paramètres appliqués,
`importParameters` ; les options d'affichage, `exportView` et `importView` ;
le retour aux valeurs par défaut ; `checkPanel` avec *changes* et
*viewChanges* ; le test du panneau, lancé dans le guide, en cinq étapes : un
panneau par test, par `setUp` ; le test du contrat ; l'attente des
instantanés, par `waitUntil` ; le test de la table de l'énergie, moteur en
marche ; ce que ce test peut attraper, où rien ne s'exécute. L'étape « À
vous » fait un même appel sur le panneau courant, minimal ou complet. Le
nom de ce module ne commence pas par ``test_`` : la découverte des tests du
dépôt ne lance pas `CompleteBallsPanelTests`.

Code propre à la notion, au niveau du module : `QCompleteBallsPanel`,
`CompleteBallsPanelTests`, le test du panneau, et `summarize`, qui décrit
dans la lecture ce que rend une exportation.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met en pause les
moteurs des panneaux quand la page est cachée ; `_resetState` arrête et
détruit ces moteurs, puis retire et détruit la fenêtre de Simulab.

Chaque étape est une méthode de `QTopicCompletePanelTab` : elle lit et
modifie directement les attributs de la page, sans objet de contexte
intermédiaire (voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import unittest
from typing import Any, override

import numpy as np
from PySide6.QtCore import QSize, Slot
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import QCheckBox, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Snapshot
from ...simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from ...simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulab.widgets.panel_check import checkPanel
from ...simulab.widgets.panel_test_case import PanelTestCase
from ...simulab.widgets.q_simulab_window import QSimulabWindow
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ...simulab.widgets.q_simulation_panel import QSimulationPanel
from ...simulab.widgets.q_simulation_view import QSimulationView
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, boxHtml, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .topic_4_2_minimal_panel import QMinimalBallsPanel
from .uml_diagrams import uml_diagram

_PandasReadCsvUrl = "https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html"
# Python's documentation of unittest: TestCase.setUp(), run before each test.
_SetUpUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.setUp"
# Python's documentation of time.sleep(), which suspends the calling thread.
_SleepUrl = "https://docs.python.org/3/library/time.html#time.sleep"
# Python's documentation of str.replace().
_StrReplaceUrl = "https://docs.python.org/3/library/stdtypes.html#str.replace"

# The experiment file, key by key, as QSimulationPanel.exportExperiment() writes it.
_ExperimentTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Clé</th><th>Présente</th><th>Valeur</th></tr>"
    "<tr><td><code>format</code></td><td>toujours</td><td><code>\"simulab-experiment\"</code> : le fichier "
    "est une expérience de Simulab</td></tr>"
    "<tr><td><code>version</code></td><td>toujours</td><td>l'entier <code>1</code>, la version du "
    "format</td></tr>"
    "<tr><td><code>simulation</code></td><td>toujours</td><td>le nom de la classe de la simulation, ici "
    "<code>\"BouncingBalls\"</code></td></tr>"
    "<tr><td><code>parameters</code></td><td>si la simulation a des paramètres</td><td>ce que rend "
    "<code>exportParameters()</code> : un champ par clé, en unités du modèle</td></tr>"
    "<tr><td><code>view</code></td><td>si le panneau a des options d'affichage</td><td>ce que rend "
    "<code>exportView()</code> (étape « Les options d'affichage »)</td></tr>"
    "</table>"
)


class QCompleteBallsPanel(QMinimalBallsPanel):
    """Le panneau complet : le minimal, ses exportations et une option d'affichage."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le minimal, puis suit l'énergie et ajoute l'option du fond.

        Args:
            parent: Le widget parent ; les onglets de Simulab le remplacent.
        """
        super().__init__(parent)
        # L'énergie au fil du temps : un temps et une énergie par instantané reçu.
        self.__times: list[float] = []
        self.__energies: list[float] = []
        self.engine().snapshotReady.connect(self.__recordEnergy)
        self.engine().simulationReset.connect(self.__clearEnergy)
        # Une option d'affichage, sous le réglage du minimal : le fond de la vue.
        self.__whiteBackgroundBox: QCheckBox = QCheckBox("Fond blanc")
        self._settingsForm().addRow(self.__whiteBackgroundBox)
        self.__whiteBackgroundBox.toggled.connect(self.__applyWhiteBackground)

    @Slot(Snapshot)
    def __recordEnergy(self, snapshot: Snapshot[Any]) -> None:
        """Ajoute le temps simulé et l'énergie mécanique de l'instantané."""
        self.__times.append(snapshot.time)
        self.__energies.append(snapshot.state.mechanicalEnergy())

    @Slot()
    def __clearEnergy(self) -> None:
        """Vide l'énergie suivie : la simulation est revenue à son état initial."""
        self.__times.clear()
        self.__energies.clear()

    @Slot(bool)
    def __applyWhiteBackground(self, white: bool) -> None:
        """Peint le fond de la vue en blanc, ou de sa couleur d'origine."""
        color = QColor("white") if white else QBouncingBallsView.BackgroundColor
        palette = self.view().palette()
        palette.setColor(QPalette.ColorRole.Window, color)
        self.view().setPalette(palette)

    @override
    def shortTitle(self) -> str:
        return super().shortTitle() + " (complet)"

    @override
    def exportedFilePrefix(self) -> str:
        """Le préfixe par défaut, suivi du nombre de balles : balles-complet-200."""
        return f"{super().exportedFilePrefix()}-{self.engine().parameters().count}"

    @override
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray]:
        """L'état, une ligne par balle : sa position x, y et sa vitesse vx, vy.

        Args:
            state: L'état figé du dernier instantané, un BouncingBallsState.

        Returns:
            Quatre champs, des tableaux de forme (n,) de float64, n le nombre
            de balles : en mètres, puis en mètres par seconde.
        """
        return {"x": state.positions[:, 0], "y": state.positions[:, 1],
                "vx": state.velocities[:, 0], "vy": state.velocities[:, 1]}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]]:
        """L'énergie au fil du temps, la table d'un graphique, sous la clé energy.

        Returns:
            Une table, deux champs de forme (k,) de float64, k le nombre
            d'instantanés reçus depuis la dernière réinitialisation : time, en
            secondes, et energy, en joules.
        """
        times = np.array(self.__times)
        energies = np.array(self.__energies)
        return {"energy": {"time": times, "energy": energies}}

    @override
    def exportImages(self) -> dict[str, QImage]:
        """La vue, sous la clé view, à 800 × 600 pixels, même jamais affichée."""
        return {"view": self.view().renderImage(QSize(800, 600))}

    @override
    def exportView(self) -> dict[str, object]:
        """L'option d'affichage, sous la clé whiteBackground."""
        return {"whiteBackground": self.__whiteBackgroundBox.isChecked()}

    @override
    def importView(self, values: dict[str, object]) -> None:
        """Applique l'option whiteBackground, après l'avoir vérifiée.

        Raises:
            ValueError: Une clé est inconnue, ou la valeur n'est pas un booléen.
        """
        # 1. Tout vérifier d'abord : une valeur refusée n'applique rien.
        unknown = [key for key in values if key != "whiteBackground"]
        if unknown:
            raise ValueError(f"options inconnues : {unknown!r}")
        white = values.get("whiteBackground", self.__whiteBackgroundBox.isChecked())
        if not isinstance(white, bool):
            raise ValueError(f"whiteBackground : true ou false, pas {white!r}")
        # 2. Appliquer, comme un clic sur la case.
        self.__whiteBackgroundBox.setChecked(white)


class CompleteBallsPanelTests(PanelTestCase):
    """Les tests du panneau complet des balles."""

    @override
    def setUp(self) -> None:
        """Crée le panneau complet de chaque test, après la préparation de la base."""
        super().setUp()
        self.panel = self.track(QCompleteBallsPanel())

    def testFollowsTheContract(self) -> None:
        """Le panneau respecte le contrat, paramètres et options d'affichage compris."""
        self.assertFollowsContract(self.panel, changes={"count": 300},
                                   viewChanges={"whiteBackground": True})

    def energyTimes(self) -> list[float]:
        """Rend les temps de la table de l'énergie, en secondes, un par point."""
        return self.panel.exportPlotTables()["energy"]["time"].tolist()

    def testEnergyTableGrowsThenClears(self) -> None:
        """La table de l'énergie grandit, puis ne garde que l'état initial."""
        self.panel.engine().start()
        self.assertTrue(self.waitUntil(lambda: len(self.energyTimes()) >= 10),
                        "moins de dix points d'énergie après 5 s de marche")
        # Exprès : la réinitialisation est demandée pendant la marche du moteur.
        self.panel.engine().changeParameters(count=100)
        # Un seul point, celui de l'état initial : son temps vaut 0 exactement.
        self.assertTrue(self.waitUntil(lambda: self.energyTimes() == [0.0]),
                        "la table ne garde pas le seul état initial, au temps 0")


def summarize(value: object) -> object:
    """Rend ce que rend une exportation, ses tableaux et ses images décrits en bref."""
    if isinstance(value, dict):
        return {key: summarize(item) for key, item in value.items()}
    if isinstance(value, np.ndarray):
        if len(value) == 0:
            return "aucune valeur"
        first, last = value[0], value[-1]
        # Une phrase : la virgule décimale, et des points-virgules entre ses parties.
        text = f"{len(value)} valeurs ; première {first:.2f} ; dernière {last:.2f}"
        return text.replace(".", ",")
    if isinstance(value, QImage):
        return f"image de {value.width()} × {value.height()}"
    return value


class QTopicCompletePanelTab(QWidget):
    """Onglet de la notion 4.3 : le panneau complet des balles, dérivé du panneau minimal.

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
        minimalPanel: Le panneau minimal, créé par `addMinimalPanel`, ou None.
        completePanel: Le panneau complet, créé par `addCompletePanel`, ou None.
        readout: La lecture sous la fenêtre (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        callCombo: La liste des méthodes à appeler, chaque choix portant le
            nom de sa méthode.
        callButton: Le bouton qui appelle la méthode choisie.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Le panneau complet des balles"
    TabToolTip = ("QCompleteBallsPanel : chaque exportation rend une valeur, une option d'affichage, et ce que "
                  "Simulab en fait")
    RecommendedPanelWidth = 760
    Objective = (
        "Dériver du panneau minimal un panneau complet, dont chaque exportation rend une valeur, avec une "
        "option d'affichage ; savoir ce que la base fournit et ce que Simulab en fait, fichiers CSV, PNG et "
        "JSON ; puis le tester moteur en marche."
    )
    KeyConcepts = [
        "<b>Panneau dérivé</b> : il hérite du panneau minimal et ne redéfinit que ce qui change.",
        "<b>Nom des fichiers</b> : un préfixe, la date, l'heure et un suffixe.",
        "<b>Table de l'état</b> : un champ par grandeur, une ligne par balle, en CSV.",
        "<b>Table d'un graphique</b> : une grandeur suivie dans le temps, vidée à chaque réinitialisation.",
        "<b>Image exportée</b> : un rendu à une taille fixe, indépendant de l'écran.",
        "<b>Fichier de l'expérience</b> : les paramètres et les options d'affichage, en JSON, écrits et lus "
        "par la base.",
        "<b>Option d'affichage</b> : un choix qui change ce qu'on voit, jamais la simulation.",
        "<b>Valeurs par défaut</b> : la configuration du moteur, les paramètres et les options d'affichage "
        "de départ, rétablis d'un coup.",
        "<b>Polymorphisme</b> : le même appel, deux panneaux, deux réponses.",
        "<b>Un panneau par test</b> : chaque test part d'un panneau neuf, créé avant lui.",
        "<b>Attente bornée</b> : faire tourner la boucle d'événements jusqu'à une condition, sans dépasser "
        "un délai.",
    ]
    KeyApis = [
        "QSimulationPanel.exportedFilePrefix", "QSimulationPanel.exportStateTable",
        "QSimulationPanel.exportPlotTables", "QSimulationPanel.exportImages",
        "QSimulationPanel.exportParameters", "QSimulationPanel.importParameters",
        "QSimulationPanel.exportExperiment", "QSimulationPanel.exportView", "QSimulationPanel.importView",
        "QSimulationControlPanel.restoreDefaults", "QSimulationEngine.simulationReset",
        "QSimulationView.renderImage", "QSimulabWindow.setCurrentPanel", "QSimulabWindow.panels",
        "checkPanel", "PanelTestCase.waitUntil",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.simulab: QSimulabWindow | None = None
        self.minimalPanel: QMinimalBallsPanel | None = None
        self.completePanel: QCompleteBallsPanel | None = None
        self.readout = QReadoutLabel()
        # The controls: created once, hidden, connected by the step that reveals them.
        self.controls = QControlPanel()
        self.callCombo = self.controls.addComboBox("Méthode", [
            ("exportedFilePrefix()", "exportedFilePrefix"), ("exportStateTable(state)", "exportStateTable"),
            ("exportPlotTables()", "exportPlotTables"), ("exportImages()", "exportImages"),
            ("exportView()", "exportView"),
        ])
        self.callButton = self.controls.addButton("Appeler sur le panneau courant")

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
        self.minimalPanel = None
        self.completePanel = None
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createSimulab(self) -> None:
        """Crée la fenêtre de Simulab, vide, et la range dans la page (notion 4.1)."""
        self.simulab = QSimulabWindow()
        self.simulabLayout.addWidget(self.simulab)

    def addMinimalPanel(self) -> None:
        """Crée le panneau minimal des balles et l'ajoute à Simulab (notion 4.2)."""
        self.minimalPanel = QMinimalBallsPanel()
        self.simulab.addSimulationPanel(self.minimalPanel)

    def setUpSimulab(self) -> None:
        """Crée la fenêtre de Simulab, puis lui ajoute le panneau minimal."""
        self.createSimulab()
        self.addMinimalPanel()

    def addCompletePanel(self) -> None:
        """Crée le panneau complet, l'ajoute à Simulab, puis rend son onglet courant."""
        self.completePanel = QCompleteBallsPanel()
        self.simulab.addSimulationPanel(self.completePanel)
        self.simulab.setCurrentPanel(self.completePanel)

    def showFilePrefixes(self) -> None:
        """Écrit dans la lecture le préfixe des fichiers de chaque panneau."""
        lines = []
        for panel in self.simulab.panels():
            prefix = panel.exportedFilePrefix()
            lines.append(f"{panel.shortTitle()} : exportedFilePrefix() -> {prefix!r}")
        self.readout.setText("\n".join(lines))

    def showStateTable(self) -> None:
        """Demande au panneau complet la table d'un état figé, puis la décrit."""
        # L'état figé de départ, celui de l'instantané 0, tiré d'une simulation neuve.
        state = BouncingBalls(BouncingBallsParameters(count=200)).frozenState()
        table = self.completePanel.exportStateTable(state)
        self.readout.setText(f"exportStateTable(state) -> {summarize(table)!r}")

    def _plotTablesOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def showImages(self) -> None:
        """Demande au panneau complet ses images, puis les décrit dans la lecture."""
        images = self.completePanel.exportImages()
        self.readout.setText(f"exportImages() -> {summarize(images)!r}")

    def showExperiments(self) -> None:
        """Écrit dans la lecture le fichier de l'expérience de chaque panneau."""
        lines = []
        for panel in self.simulab.panels():
            experiment = panel.exportExperiment()
            lines.append(f"{panel.shortTitle()} : exportExperiment() -> {experiment!r}")
        self.readout.setText("\n".join(lines))

    def applyParameters(self) -> None:
        """Applique cinquante balles, puis une valeur refusée, et écrit le résultat."""
        self.completePanel.importParameters({"count": 50})
        count = self.completePanel.exportParameters()["count"]
        lines = [f"importParameters({{'count': 50}}) -> "
                 f"exportParameters()['count'] -> {count!r}"]
        try:
            self.completePanel.importParameters({"count": -3})
        except ValueError as error:
            lines.append(f"importParameters({{'count': -3}}) -> ValueError : {error}")
        self.readout.setText("\n".join(lines))

    def applyView(self) -> None:
        """Applique le fond blanc, puis une valeur refusée, et écrit le résultat."""
        self.completePanel.importView({"whiteBackground": True})
        view = self.completePanel.exportView()
        lines = [f"importView({{'whiteBackground': True}}) -> exportView() -> {view!r}"]
        try:
            self.completePanel.importView({"whiteBackground": "oui"})
        except ValueError as error:
            lines.append(
                f"importView({{'whiteBackground': 'oui'}}) -> ValueError : {error}"
            )
        self.readout.setText("\n".join(lines))

    def restoreDefaults(self) -> None:
        """Rétablit les valeurs par défaut, comme le menu de Reset, puis les écrit."""
        self.simulab.controlPanel().restoreDefaults()
        count = self.completePanel.exportParameters()["count"]
        view = self.completePanel.exportView()
        self.readout.setText(
            f"exportParameters()['count'] -> {count!r}\nexportView() -> {view!r}"
        )

    def checkCompletePanel(self) -> None:
        """Vérifie le panneau complet, avec des changements, et écrit les problèmes."""
        changes = {"count": 300}
        viewChanges = {"whiteBackground": True}
        problems = checkPanel(self.completePanel, changes=changes,
                              viewChanges=viewChanges)
        self.readout.setText(
            f"checkPanel(self.completePanel, changes={changes}, "
            f"viewChanges={viewChanges}) -> {problems}"
        )

    def runContractTest(self) -> None:
        """Lance le test du contrat du panneau complet, puis écrit son verdict."""
        test = CompleteBallsPanelTests("testFollowsTheContract")
        result = unittest.TestResult()
        unittest.TestSuite([test]).run(result)
        failed = result.failures + result.errors
        self.readout.setText(
            f"testFollowsTheContract ... {'FAIL' if failed else 'ok'}"
        )

    def _setUpOnly(self) -> None:
        """La préparation des tests : rien ne s'exécute."""

    def _waitUntilOnly(self) -> None:
        """La signature de waitUntil() : rien ne s'exécute."""

    def runEachTest(self) -> None:
        """Lance chaque test du panneau complet, un à la fois, et écrit son verdict."""
        testNames = ["testFollowsTheContract", "testEnergyTableGrowsThenClears"]
        lines = []
        for testName in testNames:
            test = CompleteBallsPanelTests(testName)
            result = unittest.TestResult()
            unittest.TestSuite([test]).run(result)
            failed = result.failures + result.errors
            lines.append(f"{testName} ... {'FAIL' if failed else 'ok'}")
        self.readout.setText("\n".join(lines))

    def _catchOnly(self) -> None:
        """Ce que le second test peut attraper : rien ne s'exécute."""

    def connectControls(self) -> None:
        """Relie le bouton au slot qui appelle la méthode choisie."""
        self.callButton.clicked.connect(self.callCurrentPanel)

    @Slot()
    def callCurrentPanel(self) -> None:
        """Appelle la méthode choisie sur le panneau courant, et décrit son résultat."""
        panel = self.simulab.currentPanel()
        method = self.callCombo.currentData()
        if method == "exportedFilePrefix":
            result = panel.exportedFilePrefix()
        elif method == "exportStateTable":
            # Comme Simulab : aucun état à exporter avant le premier instantané.
            snapshot = panel.engine().lastSnapshot()
            result = None
            if snapshot is not None:
                result = panel.exportStateTable(snapshot.state)
        elif method == "exportPlotTables":
            result = panel.exportPlotTables()
        elif method == "exportImages":
            result = panel.exportImages()
        else:
            result = panel.exportView()
        self.readout.setText(
            f"{panel.shortTitle()} : {method}() -> {summarize(result)!r}"
        )

    def _exploreCalls(self) -> None:
        """Connecte le bouton, puis révèle la liste et le bouton."""
        self.connectControls()
        self.controls.reveal(self.callCombo, self.callButton)

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Panel = QSimulationPanel
        Complete = QCompleteBallsPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : Simulab et le panneau minimal",
                explanation=(
                    "Rien de nouveau : la fenêtre de Simulab, créée et rangée dans la page (notion "
                    "4.1), et le panneau minimal des balles, ajouté par "
                    "<code>addSimulationPanel()</code> (notion 4.2). Le code rappelle le panneau "
                    "minimal en plan. Chacune de ses exportations rend <code>None</code>."
                    "<br><br>Ce que cette notion ajoute : un second panneau des balles, complet, dont "
                    "chaque exportation rend une valeur, avec une option d'affichage. Il dérive du "
                    "panneau minimal : il en hérite tout, et ne redéfinit que ce qui change. Elle montre "
                    "aussi ce que la base fournit aux deux panneaux sans qu'ils écrivent rien : leurs "
                    "paramètres et le fichier de l'expérience."
                ),
                run=self.setUpSimulab,
                codeSource=(self.createSimulab, self.addMinimalPanel, self.setUpSimulab,
                            Outline(QMinimalBallsPanel, bodyComment="notion 4.2")),
                references=[("QSimulationPanel", edustem_doc_url(Panel))],
            ),
            QStepWalkthrough.Step(
                title="Un panneau dérivé : QCompleteBallsPanel",
                explanation=(
                    "La classe <code>QCompleteBallsPanel</code>, écrite pour ce guide, dérive de "
                    "<code>QMinimalBallsPanel</code> (notion 4.2). Son constructeur appelle celui du "
                    "panneau minimal, qui construit tout : la simulation, le moteur, la vue et le "
                    "réglage. Il y ajoute deux choses :"
                    "<ul>"
                    "<li>le suivi de l'énergie, présenté avec <code>exportPlotTables()</code> (étape "
                    "« Les graphiques en tables ») ;</li>"
                    "<li>une case à cocher, un <code>QCheckBox</code>, « Fond blanc », une option "
                    "d'affichage présentée à l'étape « Les options d'affichage ». La case va sous le "
                    "réglage du panneau minimal, dans son formulaire, que rend sa méthode protégée "
                    "<code>_settingsForm()</code> (notion 4.2) : le point d'extension que le minimal "
                    "offre à ses classes dérivées. La méthode <code>addRow()</code>, avec un seul "
                    "widget, l'étend sur toute la rangée. Le slot de la case, "
                    "<code>__applyWhiteBackground()</code>, vient à l'étape « Les options "
                    "d'affichage » : cochée dès maintenant, la case blanchit déjà le fond.</li>"
                    "</ul>"
                    "Le code montre le constructeur et <code>shortTitle()</code> ; le reste, en plan, "
                    "vient aux étapes suivantes."
                    "<br><br>La redéfinition de <code>shortTitle()</code> appelle celle du panneau "
                    "minimal par <code>super()</code>, puis ajoute « (complet) » : l'onglet se nomme "
                    "<b>Balles (complet)</b>. Les autres textes d'identité sont hérités, tels quels."
                    "<br><br>Son module importe, en plus des imports du panneau minimal (notion "
                    "4.2) : <code>QMinimalBallsPanel</code>, de son module ; <code>QSize</code>, de "
                    "<code>PySide6.QtCore</code> ; <code>QColor</code> et <code>QPalette</code>, de "
                    "<code>PySide6.QtGui</code> ; <code>QCheckBox</code>, de "
                    "<code>PySide6.QtWidgets</code> ; <code>Snapshot</code>, de "
                    "<code>edustem.pyside6.simulab.core</code>, pour annoter le slot qui reçoit "
                    "les instantanés."
                    + QStepWalkthrough.DiagramMarker +
                    "Le polymorphisme joue maintenant sur deux niveaux. Quand la fenêtre appelle "
                    "<code>panel.shortTitle()</code>, Python cherche la méthode dans la classe du "
                    "panneau, puis dans ses classes de base, et exécute la première trouvée. Pour le "
                    "panneau complet, c'est sa redéfinition ; pour <code>summary()</code>, celle du "
                    "panneau minimal."
                    "<br><br>La méthode <code>addCompletePanel()</code> l'ajoute dans un second "
                    "onglet, puis le rend courant par <code>setCurrentPanel()</code>, comme un clic "
                    "sur son onglet. Changer d'onglet met en pause le moteur du panneau quitté : une "
                    "seule simulation tourne à la fois."
                    "<br><br><i>Essai</i> : passez d'un onglet à l'autre, et comparez les deux "
                    "panneaux : le complet a une case de plus, sous le nombre de balles."
                ),
                run=self.addCompletePanel,
                codeSource=(Outline(Complete, members=["__init__", "shortTitle", "exportedFilePrefix",
                                                       "exportStateTable", "exportPlotTables", "exportImages",
                                                       "exportView", "importView"],
                                    complete=["__init__", "shortTitle"], bodyComment="étapes suivantes"),
                            self.addCompletePanel),
                diagram=uml_diagram("complete-panel"),
                references=[
                    ("QSimulabWindow.setCurrentPanel", edustem_doc_url(QSimulabWindow, "setCurrentPanel")),
                    ("QCheckBox", qt_doc_url("QtWidgets", "QCheckBox")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le nom des fichiers : exportedFilePrefix()",
                explanation=(
                    "Simulab nomme chaque fichier exporté <code>&lt;préfixe&gt;_&lt;AAAA-MM-JJ&gt;_"
                    "&lt;HH-MM-SS&gt;_&lt;suffixe&gt;.&lt;extension&gt;</code>, dans son dossier "
                    "d'exportation : <code>Simulab</code>, dans le dossier Documents de l'utilisateur. "
                    "Le préfixe vient de <code>exportedFilePrefix()</code> ; le suffixe, de la "
                    "commande ou de la clé d'une table ou d'une image. Tous les fichiers d'une même "
                    "commande portent la même heure. À préfixe égal, l'écriture "
                    "<code>AAAA-MM-JJ_HH-MM-SS</code> trie les fichiers par date. Un nom qui existe "
                    "déjà reçoit un compteur après l'heure, <code>_02</code> : une exportation "
                    "n'écrase jamais un fichier. La méthode <code>exportDirectory()</code> de la "
                    "fenêtre rend le dossier, un <code>Path</code>, la classe des chemins de fichier "
                    "du module <code>pathlib</code> de Python ; <code>setExportDirectory(dossier)</code> "
                    "le change."
                    "<br><br>La méthode <code>exportedFilePrefix()</code> est redéfinissable (notion "
                    "4.1). Le panneau minimal garde le défaut, tiré du titre court : "
                    "<code>balles</code>. Le panneau complet le redéfinit : il appelle le défaut par "
                    "<code>super()</code>, puis ajoute le nombre de balles, qu'il lit dans les "
                    "paramètres du moteur, <code>self.engine().parameters()</code> (notion 4.2). Le "
                    "nom d'un fichier dit alors sa simulation et son réglage."
                    "<br><br>Le défaut montre le polymorphisme de la base (notion 4.1). Son code "
                    "appelle <code>self.shortTitle()</code>. Pour le panneau complet, "
                    "<code>self</code> est un <code>QCompleteBallsPanel</code> : Python exécute sa "
                    "redéfinition, qui appelle celle du panneau minimal par <code>super()</code>. La "
                    "chaîne d'appels : <code>exportedFilePrefix()</code> du complet, puis celle de la "
                    "base, puis <code>shortTitle()</code> du complet, puis celle du minimal. Le "
                    "titre « Balles (complet) » donne <code>balles-complet</code>, puis "
                    "<code>balles-complet-200</code>."
                    "<br><br>La méthode <code>showFilePrefixes()</code> appelle "
                    "<code>exportedFilePrefix()</code> sur chaque panneau de Simulab, dans l'ordre "
                    "des onglets, comme le fait la fenêtre : le même appel, deux réponses."
                ),
                run=self.showFilePrefixes,
                codeSource=(Outline(Complete, members=["exportedFilePrefix"], complete=["exportedFilePrefix"]),
                            self.showFilePrefixes),
                references=[
                    ("QSimulationPanel.exportedFilePrefix", edustem_doc_url(Panel, "exportedFilePrefix")),
                    ("QSimulabWindow.panels", edustem_doc_url(QSimulabWindow, "panels")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'état en table : exportStateTable()",
                explanation=(
                    "La méthode <code>exportStateTable(state)</code> reçoit un état figé des balles, "
                    "un <code>BouncingBallsState</code> (notion 2.1), et rend une table de quatre "
                    "champs, une ligne par balle. L'indexation <code>positions[:, 0]</code> prend la "
                    "première colonne du tableau <code>(n, 2)</code> des positions : les <i>x</i>. "
                    "Les tableaux de l'état figé sont en lecture seule (notion 1.1) : la table les "
                    "partage sans les copier, et rien ne peut les modifier."
                    "<br><br>La redéfinition annonce <code>dict[str, np.ndarray]</code>, sans le "
                    "<code>| None</code> de la base : le panneau complet rend toujours une table. Un "
                    "vérificateur de types accepte ce type plus précis, comme celui de "
                    "<code>view()</code> du panneau minimal (notion 4.2, étape « La vue et le "
                    "grisage »). Les autres exportations du panneau complet font de même : leur "
                    "résultat se lit sans vérifier d'abord qu'il n'est pas <code>None</code>."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Export state</i> passe l'état "
                    "figé du dernier instantané, <code>lastSnapshot().state</code>, puis écrit un "
                    "fichier CSV de suffixe <code>state</code>. Le fichier commence par trois lignes "
                    "de commentaire, le temps, le nombre de pas et <code>dt</code> de l'instantané, "
                    "chacune ouverte par <code>#</code>. Puis une ligne d'en-tête nomme les champs, "
                    "<code>x,y,vx,vy</code>, et chaque ligne suivante donne une balle. Avant le "
                    "premier instantané, la fenêtre n'exporte rien et le dit."
                    "<br><br>La méthode <code>showStateTable()</code> passe l'état figé de départ, "
                    "celui de l'instantané 0, tiré d'une simulation neuve de deux cents balles : le "
                    "résultat ne dépend pas du moment. La fonction <code>summarize()</code>, écrite "
                    "pour cette notion, remplace chaque tableau par une phrase : son nombre de valeurs, "
                    "la première et la dernière. Elle remplace chaque image par sa taille."
                    "<br><br><b>La virgule décimale.</b> Un texte d'interface écrit les nombres "
                    "décimaux avec une virgule, comme la prose ; le format <code>.2f</code> d'une "
                    "f-string, lui, met un point. La méthode <code>replace(ancien, nouveau)</code> de "
                    "<code>str</code> rend une copie du texte où chaque <code>ancien</code> devient "
                    "<code>nouveau</code> : ici, chaque point devient une virgule. La phrase ne "
                    "contient aucun autre point. Ses parties se séparent par des points-virgules : "
                    "une virgule de liste se confondrait avec la virgule décimale. Le format "
                    "<code>!r</code> d'une f-string écrit ensuite la valeur comme Python l'écrit, "
                    "guillemets et crochets compris : la phrase entre guillemets, et tout nombre rendu "
                    "tel quel avec son point, comme dans toute lecture <code>appel -> valeur</code> "
                    "(notion 1.1)."
                    "<br><br><i>Essai</i> : <b>Start</b>, puis <b>Pause</b>, et <i>File › Export "
                    "state</i>. La barre d'état nomme le fichier ; <i>File › Open export folder</i> "
                    "ouvre le dossier."
                ),
                run=self.showStateTable,
                codeSource=(Outline(Complete, members=["exportStateTable"], complete=["exportStateTable"]),
                            self.showStateTable, summarize),
                references=[
                    ("QSimulationPanel.exportStateTable", edustem_doc_url(Panel, "exportStateTable")),
                    ("str.replace", _StrReplaceUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les graphiques en tables : exportPlotTables()",
                explanation=(
                    "La méthode <code>exportPlotTables()</code> rend une table par graphique, chacune "
                    "sous une clé, le suffixe de son fichier. Une table de graphique contient les "
                    "données que le graphique montre, d'ordinaire une grandeur au fil du temps."
                    "<br><br>Les balles n'ont pas de graphique. Le panneau complet suit pourtant une "
                    "grandeur dans le temps : l'énergie mécanique totale des balles, "
                    "<code>mechanicalEnergy()</code> (notion 2.1). Sans frottement, elle devrait rester "
                    "constante ; ses écarts mesurent l'erreur du calcul pas à pas, rebonds compris "
                    "(notion 2.1). Il rend la table qu'un graphique de cette énergie montrerait, sous "
                    "la clé <code>energy</code> : deux champs, <code>time</code> et "
                    "<code>energy</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Le constructeur prépare deux listes, puis branche deux slots privés :"
                    "<ul>"
                    "<li><code>__recordEnergy(snapshot)</code>, sur <code>snapshotReady</code>, ajoute "
                    "le temps simulé et l'énergie de chaque instantané livré : un point par livraison, "
                    "environ soixante par seconde, et non un par pas. Les listes grandissent tant "
                    "qu'aucune réinitialisation ne les vide. Le slot ne dessine rien : un graphique "
                    "accumulerait ses valeurs de même, puis se redessinerait sur son propre minuteur "
                    "(notion 3.4) ;</li>"
                    "<li><code>__clearEnergy()</code>, sur <code>simulationReset</code>, vide les deux "
                    "listes. Le moteur émet ce signal après chaque réinitialisation, juste avant le "
                    "<code>snapshotReady</code> de l'instantané de l'état initial (notion 1.2) : la "
                    "courbe repart de cet état, et aucun point d'avant ne s'y mêle.</li>"
                    "</ul>"
                    "La fonction <code>np.array()</code> fait, de chaque liste, un tableau à une "
                    "dimension, au moment de l'exportation."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Export plot data</i> écrit un "
                    "fichier CSV par table, la clé pour suffixe. Ses trois lignes de commentaire, "
                    "comme celles de l'état, donnent le temps, le nombre de pas et <code>dt</code> "
                    "du dernier instantané, celui où la table s'arrête. pandas lit un tel fichier par "
                    "<code>read_csv(chemin, comment=\"#\")</code>."
                    "<br><br><i>Essai</i> : <b>Start</b> quelques secondes, <b>Pause</b>, puis "
                    "<i>File › Export plot data</i>. Changez ensuite le nombre de balles : la "
                    "simulation est réinitialisée, et l'énergie suivie se vide, puis repart du nouvel "
                    "état initial."
                ),
                run=self._plotTablesOnly,
                codeSource=(Outline(Complete, members=["__init__", "__recordEnergy", "__clearEnergy",
                                                       "exportPlotTables"],
                                    complete=["__recordEnergy", "__clearEnergy", "exportPlotTables"]),),
                diagram=uml_diagram("engine-reset"),
                references=[
                    ("QSimulationPanel.exportPlotTables", edustem_doc_url(Panel, "exportPlotTables")),
                    ("QSimulationEngine.simulationReset", edustem_doc_url(QSimulationEngine, "simulationReset")),
                    ("pandas.read_csv", _PandasReadCsvUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les images : exportImages() et renderImage()",
                explanation=(
                    "La méthode <code>exportImages()</code> rend des <code>QImage</code>, chacune sous "
                    "une clé, le suffixe de son fichier. Le panneau complet rend sa vue, sous la clé "
                    "<code>view</code>. Il l'obtient par <code>self.view()</code>, héritée du panneau "
                    "minimal, dont la redéfinition annonce le type <code>QBouncingBallsView</code> "
                    "(notion 4.2, étape « La vue et le grisage »). Avec le type de la base, "
                    "<code>QSimulationView[Any] | None</code>, le vérificateur de types signalerait "
                    "que <code>self.view()</code> peut rendre <code>None</code>, qui n'a pas de "
                    "<code>renderImage()</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "La méthode <code>renderImage(size)</code> de <code>QSimulationView</code> dessine "
                    "la vue dans une image de taille <code>size</code>, sans passer par l'écran : le "
                    "fond, de la couleur du rôle <code>Window</code> de sa palette (notion 2.2), puis "
                    "l'état du dernier instantané, par <code>paintState()</code> (notion 2.2). Avec "
                    "<code>None</code>, l'image prend la taille de la vue. Une taille fixe "
                    "donne la même image sur tout écran, et dans un onglet jamais visité. La méthode "
                    "<code>grab()</code> d'un widget, elle, y échoue : la page d'un onglet jamais "
                    "affiché n'est pas encore mise en page. Pour une vue, elle rend une image nulle, "
                    "de 0 × 0 pixel ; pour un autre widget, une image à une taille provisoire, sans "
                    "rapport avec l'écran."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Export images</i> écrit un "
                    "fichier PNG par image. <i>Edit › Copy image</i> copie la première dans le "
                    "presse-papiers."
                    "<br><br><i>Essai</i> : <i>Edit › Copy image</i>, puis collez l'image dans un "
                    "logiciel de dessin."
                ),
                run=self.showImages,
                codeSource=(Outline(Complete, members=["exportImages"], complete=["exportImages"]),
                            self.showImages),
                diagram=uml_diagram("view-render-image"),
                references=[
                    ("QSimulationPanel.exportImages", edustem_doc_url(Panel, "exportImages")),
                    ("QSimulationView.renderImage", edustem_doc_url(QSimulationView, "renderImage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Ce que la base fournit : les paramètres et le fichier",
                explanation=(
                    "Aucun des deux panneaux n'écrit de code pour ses paramètres. La simulation les "
                    "déclare, dans <code>BouncingBallsParameters</code> (notion 2.1), et le moteur les "
                    "garde : la base sait donc les écrire et les lire. Deux de ses méthodes fournies le "
                    "font :"
                    "<ul>"
                    "<li><code>exportParameters()</code> rend les paramètres du moteur en dictionnaire, "
                    "une clé par champ, dans l'ordre des champs, en unités du modèle : "
                    "<code>{'count': 200, 'dt': 0.001, 'seed': 0, 'boxSize': 5.0}</code>. Tous les "
                    "champs y sont, même ceux qui n'ont pas de réglage. Elle rend <code>None</code> "
                    "pour une simulation sans paramètres ;</li>"
                    "<li><code>exportExperiment()</code> rend le contenu du <b>fichier de "
                    "l'expérience</b>, un dictionnaire prêt pour le format JSON :</li>"
                    "</ul>"
                    + _ExperimentTable +
                    "<br>La configuration du moteur, sa vitesse et son tic (notion 1.2), n'y va pas : "
                    "elle change l'allure de la simulation, pas son résultat. Le fichier décrit "
                    "l'expérience, et elle seule."
                    "<br><br>La méthode <code>showExperiments()</code> appelle "
                    "<code>exportExperiment()</code> sur chaque panneau, dans l'ordre des onglets. "
                    "Les deux ont la même section <code>parameters</code> : la même simulation, "
                    "aux mêmes paramètres. Seul le complet a une section <code>view</code>."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Export experiment…</i> ouvre une "
                    "boîte de dialogue qui propose un nom de suffixe <code>experiment</code>, puis "
                    "écrit ce dictionnaire en JSON, un fichier texte lisible. La commande est active "
                    "pour un panneau qui a des paramètres ou des options d'affichage."
                ),
                run=self.showExperiments,
                codeSource=(self.showExperiments,),
                references=[
                    ("QSimulationPanel.exportParameters", edustem_doc_url(Panel, "exportParameters")),
                    ("QSimulationPanel.exportExperiment", edustem_doc_url(Panel, "exportExperiment")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Appliquer des paramètres : importParameters()",
                explanation=(
                    "La méthode fournie <code>importParameters(values)</code> applique des paramètres, "
                    "tels que les rend <code>exportParameters()</code>. Un dictionnaire partiel ne "
                    "change que ses clés : les autres champs gardent leur valeur. Elle travaille en "
                    "deux temps :"
                    "<ul>"
                    "<li>tout vérifier d'abord. Elle construit les nouveaux paramètres, un "
                    "<code>BouncingBallsParameters</code>, à partir de ceux du moteur. Une clé qui "
                    "n'est pas un champ, une valeur d'un autre type, ou une valeur que "
                    "<code>__post_init__()</code> refuse (notion 2.1) lève <code>ValueError</code>, et "
                    "rien ne change. Le message commence par le nom du champ ;</li>"
                    "<li>appliquer, d'un coup, par le moteur. Le moteur émet "
                    "<code>parametersChanged</code>, et la base appelle <code>showParameters()</code> "
                    "du panneau (notion 4.2) : la boîte montre la nouvelle valeur. Le champ "
                    "<code>count</code> porte la métadonnée <code>reset</code> : le moteur "
                    "réinitialise la simulation.</li>"
                    "</ul>"
                    "Vérifier avant d'appliquer évite des paramètres à moitié changés, quand une valeur "
                    "est refusée après qu'une autre a été acceptée."
                    "<br><br>La méthode <code>applyParameters()</code> applique cinquante balles, puis "
                    "essaie -3, moteur arrêté. La boîte du panneau complet montre 50, et la barre "
                    "d'état annonce ensuite la réinitialisation, par <code>simulationReset</code> du "
                    "moteur, que la fenêtre écoute. Elle n'annonce pas de paramètre : "
                    "<code>parameterChanged</code> vient du slot de la boîte, et la boîte, montrée "
                    "signaux bloqués, n'a rien émis. La valeur -3 est refusée dès la vérification : la "
                    "lecture donne le message de <code>ValueError</code>, et la boîte garde 50. Dans "
                    "une f-string, <code>{{</code> et <code>}}</code> écrivent une accolade."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Import experiment…</i> lit un "
                    "fichier JSON choisi dans une boîte de dialogue, puis le passe à "
                    "<code>importExperiment()</code>, la méthode fournie qui lit le fichier de "
                    "l'expérience. Elle vérifie <code>format</code> et <code>version</code>, puis que "
                    "<code>simulation</code> nomme la simulation du panneau : un fichier du trafic ne "
                    "s'applique pas aux balles. Elle vérifie ensuite chaque section, et n'applique "
                    "rien si l'une est refusée. Une exception s'affiche en rouge dans la barre d'état. "
                    "La fenêtre n'active la commande qu'à l'arrêt : un paramètre peut réinitialiser la "
                    "simulation, et le grisage de la boîte n'arrête pas un appel fait par le code."
                ),
                run=self.applyParameters,
                codeSource=(self.applyParameters,),
                references=[
                    ("QSimulationPanel.importParameters", edustem_doc_url(Panel, "importParameters")),
                    ("QSimulationPanel.importExperiment", edustem_doc_url(Panel, "importExperiment")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les options d'affichage : exportView(), importView()",
                explanation=(
                    "Une <b>option d'affichage</b> change ce qu'on voit, jamais la simulation : une "
                    "trace, des flèches, une échelle, un fond. Elle reste au panneau, hors du moteur. "
                    "La case « Fond blanc » du panneau complet en est une : un fond clair pour une "
                    "image destinée à l'impression."
                    "<br><br><b>Le slot de la case.</b> Le slot privé "
                    "<code>__applyWhiteBackground(white)</code>, branché sur <code>toggled</code> de la "
                    "case, qui porte son nouvel état, change la palette de la vue comme son "
                    "constructeur (notion 2.2) : une copie par <code>palette()</code>, la couleur du "
                    "rôle <code>Window</code>, puis <code>setPalette()</code>. Le blanc, ou la "
                    "couleur d'origine, <code>BackgroundColor</code> de la vue (notion 2.2). Le slot "
                    "n'appelle pas le moteur, et n'émet pas <code>parameterChanged</code> : aucun "
                    "paramètre ne change. La case reste active dans tous les états de marche."
                    "<br><br><b>Deux méthodes redéfinissables.</b> Comme pour les paramètres, une "
                    "option se range dans le fichier de l'expérience, sous la clé "
                    "<code>view</code>. Mais seul le panneau connaît ses options : la base ne peut pas "
                    "les deviner. Il redéfinit donc deux méthodes, qui rendent <code>None</code> et ne "
                    "font rien par défaut :"
                    "<ul>"
                    "<li><code>exportView()</code> rend les options en dictionnaire, des clés en "
                    "<i>camelCase</i> et des valeurs que JSON écrit : ici, "
                    "<code>{'whiteBackground': False}</code> ;</li>"
                    "<li><code>importView(values)</code> applique un tel dictionnaire, en tout ou en "
                    "partie, en deux temps, comme <code>importParameters()</code> : tout vérifier, "
                    "puis appliquer. La méthode <code>get(clé, défaut)</code> d'un dictionnaire rend la "
                    "valeur de la clé, ou le défaut si elle manque : un dictionnaire partiel ne change "
                    "que ses clés. Un booléen se vérifie par <code>isinstance()</code>. Appliquer passe "
                    "par la case : <code>setChecked()</code> émet <code>toggled</code> si l'état "
                    "change, et le slot repeint le fond.</li>"
                    "</ul>"
                    "La méthode <code>applyView()</code> applique le fond blanc : la vue blanchit. Puis "
                    "elle essaie la valeur <code>'oui'</code>, un texte, que la vérification refuse."
                    "<br><br><b>Ce que fait Simulab.</b> L'option suit le fichier de l'expérience, "
                    "dans les deux sens. L'image exportée la suit aussi : <code>renderImage()</code> "
                    "peint le fond de la couleur de la palette (étape « Les images »)."
                ),
                run=self.applyView,
                codeSource=(Outline(Complete, members=["__applyWhiteBackground", "exportView", "importView"],
                                    complete=["__applyWhiteBackground", "exportView", "importView"]),
                            self.applyView),
                references=[
                    ("QSimulationPanel.exportView", edustem_doc_url(Panel, "exportView")),
                    ("QSimulationPanel.importView", edustem_doc_url(Panel, "importView")),
                    ("QAbstractButton.toggled", qt_doc_url("QtWidgets", "QAbstractButton", "toggled")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Rétablir les valeurs par défaut : restoreDefaults()",
                explanation=(
                    "Le panneau complet a maintenant cinquante balles et un fond blanc. Simulab offre "
                    "une commande qui ramène tout à l'état de départ : <b>Restore defaults</b>. On la "
                    "trouve à deux endroits, au même effet :"
                    "<ul>"
                    "<li>dans le menu <i>Edit › Restore defaults</i> de la fenêtre ;</li>"
                    "<li>dans le panneau de commande (notion 1.3) : la petite flèche du bouton "
                    "<b>Reset</b> ouvre un menu de deux entrées, <i>Reset</i> et <i>Restore "
                    "defaults</i>. Un clic sur le bouton lui-même fait <i>Reset</i>.</li>"
                    "</ul>"
                    "La méthode <code>restoreDefaults()</code> du panneau de commande, que rend "
                    "<code>controlPanel()</code> de la fenêtre (notion 4.1), fait ce que fait l'entrée "
                    "du menu. Dans l'ordre :"
                    "<ul>"
                    "<li>le moteur reprend sa configuration par défaut, celle que propose la simulation "
                    "(notion 2.1), et ses paramètres par défaut, ceux de la simulation reçue par la "
                    "base. Il émet <code>parametersChanged</code> : la boîte montre de nouveau deux "
                    "cents balles ;</li>"
                    "<li>le moteur réinitialise la simulation, même si aucun champ "
                    "<code>reset</code> n'a changé : on retrouve la simulation telle qu'au départ ;</li>"
                    "<li>le panneau de commande émet son signal <code>defaultsRestored</code>. Simulab "
                    "y répond en appelant <code>importView()</code> du panneau courant, avec les "
                    "options qu'avait rendues <code>exportView()</code> à l'ajout du panneau : le fond "
                    "redevient sombre.</li>"
                    "</ul>"
                    "La commande est active à l'arrêt, fin comprise, et en erreur : elle finit par une "
                    "réinitialisation, qui fait sortir de l'erreur. Elle est grisée en marche, comme "
                    "un réglage qui réinitialise. <i>Reset</i>, lui, ne rétablit rien : il ramène la "
                    "simulation à son état initial, avec les paramètres actuels."
                    "<br><br>La méthode <code>restoreDefaults()</code> de la page appelle la commande, "
                    "puis lit le nombre de balles et les options du panneau complet. La barre d'état "
                    "annonce « Defaults restored · Simulation reset »."
                    "<br><br><i>Essai</i> : changez le nombre de balles, cochez « Fond blanc », puis "
                    "choisissez <i>Restore defaults</i> dans le menu du bouton <b>Reset</b>."
                ),
                run=self.restoreDefaults,
                codeSource=(self.restoreDefaults,),
                references=[
                    ("QSimulationControlPanel.restoreDefaults",
                     edustem_doc_url(QSimulationControlPanel, "restoreDefaults")),
                    ("QSimulationControlPanel.defaultsRestored",
                     edustem_doc_url(QSimulationControlPanel, "defaultsRestored")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Vérifier le panneau complet : checkPanel(…, viewChanges=…)",
                explanation=(
                    "Le panneau complet a des options d'affichage : <code>checkPanel()</code> (notion "
                    "4.2) demande alors <code>viewChanges</code>, des options à appliquer, sous forme de "
                    "dictionnaire. Ses clés sont celles que rend <code>exportView()</code>, ici "
                    "<code>whiteBackground</code>, et chaque valeur doit différer de la valeur "
                    "courante. Pour les options, elle vérifie que :"
                    "<ul>"
                    "<li><code>exportView()</code> rend un dictionnaire aux clés en <i>camelCase</i>, "
                    "qui revient identique d'un aller-retour en JSON ;</li>"
                    "<li><code>importView()</code> de ce même dictionnaire ne change rien ;</li>"
                    "<li>après <code>importView(viewChanges)</code>, <code>exportView()</code> rend les "
                    "nouvelles valeurs ;</li>"
                    "<li><code>importView()</code> n'appelle jamais le moteur.</li>"
                    "</ul>"
                    "Sans <code>viewChanges</code>, elle rapporte qu'il manque. Pour les paramètres, "
                    "<code>changes</code> reste celui de la notion 4.2. Elle vérifie encore la table "
                    "de l'état, les tables des graphiques et les images, puis rétablit les paramètres "
                    "et les options de départ, ceux qu'elle a trouvés."
                    "<br><br>Une dernière règle porte sur les images : elles ne doivent pas dépendre de "
                    "l'affichage, et gardent les mêmes clés et les mêmes tailles avant et après le "
                    "premier affichage du panneau. Elle ne vaut que pour un panneau sans widget parent, "
                    "jamais affiché, et ne s'applique donc pas ici. Elle sert au test du panneau (étape "
                    "« Le test du contrat »)."
                    "<br><br>La notion 4.2 vérifiait le panneau minimal avant de l'ajouter à Simulab : "
                    "vérifier un panneau en marche le ramènerait à l'état initial, et effacerait ce "
                    "qu'il a simulé. Le panneau complet, lui, est déjà dans Simulab. Mais son moteur "
                    "est arrêté, et l'étape précédente vient de réinitialiser sa simulation : il n'a "
                    "rien simulé depuis, rien à perdre. La vérification la réinitialise encore, par le "
                    "nombre de balles qu'elle change puis remet. Le fond, lui, blanchit puis revient."
                    "<br><br>Dans le test du panneau complet, aux étapes suivantes, les mêmes "
                    "arguments passent à <code>assertFollowsContract()</code> de "
                    "<code>PanelTestCase</code> (notion 4.2)."
                ),
                run=self.checkCompletePanel,
                references=[("checkPanel", edustem_doc_url(Panel, checkPanel))],
            ),
            QStepWalkthrough.Step(
                title="Un panneau par test : setUp()",
                explanation=(
                    "La classe <code>CompleteBallsPanelTests</code>, écrite pour ce guide, teste le "
                    "panneau complet. Elle dérive de <code>PanelTestCase</code> (notion 4.2). Le code "
                    "montre sa méthode <code>setUp()</code> ; les étapes suivantes ajoutent ses deux "
                    "tests."
                    "<br><br>Chaque test part d'un panneau neuf. Un test ne dépend jamais d'un autre : "
                    "<code>unittest</code> les lance dans l'ordre alphabétique de leur nom, et non dans "
                    "l'ordre du code, et chacun doit pouvoir se lancer seul."
                    "<br><br><b>La méthode setUp().</b> <code>unittest</code> l'appelle avant chaque "
                    "test. Celle-ci redéfinit celle de <code>PanelTestCase</code>, et l'appelle "
                    "d'abord, par <code>super().setUp()</code> : la base y prépare la liste des "
                    "panneaux que remplit <code>track()</code>. Sans cet appel, <code>track()</code> "
                    "lèverait <code>AttributeError</code>. Puis elle confie le panneau à "
                    "<code>track()</code> (notion 4.2), qui le retient et le rend tel quel, et le "
                    "range dans <code>self.panel</code>, que chaque test lit. Elle ne redéfinit pas "
                    "<code>tearDown()</code> : après chaque test, celle de la base arrête le moteur de "
                    "chaque panneau retenu par <code>track()</code>, puis demande sa destruction. "
                    "Sans <code>track()</code>, rien n'arrêterait le moteur du panneau à la fin du "
                    "test."
                    "<br><br>Hors du guide, la classe va dans un fichier "
                    "<code>test_q_complete_balls_panel.py</code>, dans le dossier <code>tests/</code> "
                    "de votre paquet, à côté du test du panneau minimal (notion 4.2). Le décorateur "
                    "<code>@override</code> de <code>setUp()</code> vient de <code>typing</code>, "
                    "comme dans le module du panneau. Le module importe :"
                    "<pre>from typing import override\n"
                    "\n"
                    "from edustem.pyside6.simulab.widgets import PanelTestCase\n"
                    "\n"
                    "from ..q_complete_balls_panel import QCompleteBallsPanel</pre>"
                    "Rien ne s'exécute : l'étape suivante lance le premier test."
                ),
                run=self._setUpOnly,
                codeSource=(Outline(CompleteBallsPanelTests, members=["setUp"], complete=["setUp"]),),
                references=[("unittest.TestCase.setUp", _SetUpUrl)],
            ),
            QStepWalkthrough.Step(
                title="Le test du contrat : testFollowsTheContract()",
                explanation=(
                    "Le premier test vérifie le contrat, paramètres et options d'affichage compris, par "
                    "<code>assertFollowsContract(self.panel, changes=…, viewChanges=…)</code>, qui "
                    "reçoit les mêmes arguments que <code>checkPanel()</code> (étape « Vérifier le "
                    "panneau complet »). Les valeurs doivent différer des valeurs courantes, pour que le "
                    "changement ait lieu : le panneau neuf de chaque test a deux cents balles et le "
                    "fond sombre."
                    "<br><br>Le panneau neuf d'un test n'a pas de widget parent et n'a jamais été "
                    "affiché. Pour un tel panneau, si ses images sont toutes des <code>QImage</code> "
                    "non nulles, d'au moins un pixel (étape « Les images »), "
                    "<code>checkPanel()</code> vérifie en plus qu'elles ne dépendent pas de "
                    "l'affichage. Elle place un moment le panneau dans un onglet jamais visité, puis "
                    "le visite. Elle compare les deux séries d'images : mêmes clés, images non "
                    "nulles, et mêmes tailles. "
                    "<code>renderImage()</code> passe cette règle ; <code>grab()</code> y échouerait "
                    "(étape « Les images »). À l'étape « Vérifier le panneau complet », le panneau était "
                    "dans Simulab, avec un parent : la règle ne s'y appliquait pas."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre la classe de test, en gris, sous <code>PanelTestCase</code> ; "
                    "son attribut <code>panel</code> désigne le panneau du test en cours. Les points de "
                    "suspension marquent les membres présentés aux étapes suivantes."
                    "<br><br>La méthode <code>runContractTest()</code> lance ce test comme "
                    "<code>runPanelTests()</code> à la notion 4.2 : le constructeur reçoit le nom du "
                    "test, et la liste <code>result.failures + result.errors</code> est vide si le "
                    "test réussit."
                ),
                run=self.runContractTest,
                codeSource=(Outline(CompleteBallsPanelTests, members=["setUp", "testFollowsTheContract"],
                                    complete=["testFollowsTheContract"]),
                            self.runContractTest),
                diagram=uml_diagram("complete-panel-set-up"),
                references=[
                    ("PanelTestCase.assertFollowsContract",
                     edustem_doc_url(PanelTestCase, "assertFollowsContract")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Attendre des instantanés : waitUntil()",
                explanation=(
                    "Le second test vérifie la table de l'énergie, moteur en marche. "
                    "<code>checkPanel()</code> ne démarre jamais le moteur (notion 4.2). Moteur "
                    "arrêté, la table de l'énergie ne grandit pas : elle tient au plus le point de "
                    "l'état initial, et une réinitialisation n'a rien d'autre à vider. La vérification "
                    "ne voit donc ni la table grandir, ni la table se vider à la réinitialisation. "
                    "Seul un test qui fait tourner le moteur le vérifie. Il lui faut une méthode de "
                    "<code>PanelTestCase</code>, <code>waitUntil()</code> ; l'étape suivante montre le "
                    "test."
                    "<br><br><b>Pourquoi attendre.</b> Le test démarre le moteur, puis attend des "
                    "points d'énergie, un par instantané livré (étape « Les graphiques en tables »). Le "
                    "moteur calcule dans son fil. Il livre ses instantanés dans le fil de l'interface, "
                    "par la boucle d'événements (notion 1.2). Or le test tourne dans ce fil : tant "
                    "qu'il ne rend pas la main, rien n'est livré."
                    "<br><br><b>La méthode waitUntil().</b> La méthode "
                    "<code>waitUntil(condition, timeoutMs=5000)</code> de <code>PanelTestCase</code> "
                    "fait tourner la boucle d'événements jusqu'à ce que <code>condition()</code>, une "
                    "fonction sans argument, rende vrai : son annotation, "
                    "<code>Callable[[], bool]</code>, dit une fonction sans argument qui rend un "
                    "booléen. La méthode rend <code>True</code>, ou "
                    "<code>False</code> si le délai, en millisecondes, expire avant. Le code montre sa "
                    "signature ; son corps reste dans la bibliothèque, et sa documentation le décrit "
                    "(lien ci-dessous)."
                    "<br><br>La fonction <code>time.sleep(secondes)</code>, du module <code>time</code>, "
                    "suspend le fil qui l'appelle. Elle ne livrerait rien : la boucle ne tournerait "
                    "pas. Et une attente de durée fixe, même en faisant tourner la boucle, serait trop "
                    "courte sur une machine chargée, et trop longue partout ailleurs."
                    "<br><br>Rien ne s'exécute : l'étape suivante se sert de <code>waitUntil()</code>."
                ),
                run=self._waitUntilOnly,
                codeSource=(Outline(PanelTestCase, ["waitUntil"], bodyComment="corps non montré : sa documentation"),),
                references=[
                    ("PanelTestCase.waitUntil", edustem_doc_url(PanelTestCase, "waitUntil")),
                    ("time.sleep", _SleepUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le second test : la table de l'énergie en marche",
                explanation=(
                    "<b>Le test.</b> Le second test, <code>testEnergyTableGrowsThenClears()</code>, "
                    "démarre le moteur, puis attend dix points d'énergie, par <code>len()</code>. Il "
                    "change ensuite le nombre de balles par le moteur, "
                    "<code>changeParameters(count=100)</code> (notion 2.3), ce qui réinitialise la "
                    "simulation et arrête le moteur, puis attend la table réduite à l'état initial. La "
                    "réinitialisation n'a lieu que si la valeur change : le panneau neuf du test part "
                    "de deux cents balles. La boîte est grisée en marche, mais le test passe par le "
                    "moteur, sans elle."
                    "<br><br><b>Les attentes.</b> Chaque attente passe par <code>waitUntil()</code>, "
                    "dont le résultat va à "
                    "<code>assertTrue()</code> : le test échoue si le délai expire. Le second argument "
                    "de <code>assertTrue()</code> est le message d'échec : il dit ce qui a manqué. "
                    "Chaque condition est une <code>lambda</code> qui appelle "
                    "<code>energyTimes()</code>, une méthode de la classe de test. Elle rend les "
                    "temps de la table de l'énergie, un par point, en liste : <code>tolist()</code> "
                    "(notion 2.2) change le tableau en liste de nombres de Python. Elle indexe le "
                    "résultat de <code>exportPlotTables()</code> sans garde : la redéfinition du "
                    "panneau complet annonce un type sans <code>None</code> (étape « L'état en "
                    "table »)."
                    "<br><br><b>La seconde attente.</b> La réinitialisation arrête aussi le moteur, "
                    "comme <code>reset()</code> (notion 1.2). Après l'instantané de l'état initial, "
                    "plus rien n'est livré. Le panneau a vidé sa table sur <code>simulationReset</code>, "
                    "juste avant cet instantané (étape « Les graphiques en tables »). La table finit "
                    "donc à un seul point, celui de l'état initial, au temps 0, et la condition "
                    "<code>energyTimes() == [0.0]</code> demande exactement cela. Le moteur remet le "
                    "temps à 0.0, sans calcul : la comparaison exacte d'un nombre à virgule ne risque "
                    "rien ici."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme complète celui de l'étape « Le test du contrat » : "
                    "<code>waitUntil()</code> dans <code>PanelTestCase</code>, "
                    "<code>energyTimes()</code> et le second test dans la classe de test."
                    "<br><br>La méthode <code>runEachTest()</code> lance les deux tests, un à la "
                    "fois, comme <code>runContractTest()</code> (étape « Le test du contrat ») : pour "
                    "chaque nom, un test et son <code>TestResult</code>, puis une ligne de verdict. "
                    "L'étape suivante dit ce que le second test peut attraper."
                ),
                run=self.runEachTest,
                codeSource=(Outline(CompleteBallsPanelTests,
                                    members=["energyTimes", "testEnergyTableGrowsThenClears"],
                                    complete=["energyTimes", "testEnergyTableGrowsThenClears"]),
                            self.runEachTest),
                diagram=uml_diagram("complete-panel-tests"),
                references=[
                    ("PanelTestCase.waitUntil", edustem_doc_url(PanelTestCase, "waitUntil")),
                    ("QSimulationEngine.changeParameters", edustem_doc_url(QSimulationEngine, "changeParameters")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Ce que le test peut attraper",
                explanation=(
                    "Le second test vérifie que la table ne garde, après la réinitialisation, que "
                    "l'état initial. Aucun point ne suit cet état : la réinitialisation arrête le "
                    "moteur (étape « Le second test : la table de l'énergie en marche »). Un panneau "
                    "qui ne vide jamais sa table échoue à ce test à chaque fois : les points d'avant y "
                    "restent, et la condition ne devient jamais vraie. Cette étape dit aussi quelle "
                    "faute plus fine le test n'attrape que par hasard, et quand. Le code rappelle le "
                    "test."
                    "<br><br><b>Entre la demande et la réinitialisation.</b> "
                    "<code>changeParameters(count=100)</code> ne fait que demander le changement : le "
                    "fil du moteur l'applique plus tard, entre deux tics, puis réinitialise (notion "
                    "2.3). En marche, il continue entre-temps de calculer l'ancienne simulation, et "
                    "l'interface peut en recevoir encore des instantanés. Le panneau vide donc sa "
                    "table sur <code>simulationReset</code>. L'objet <code>QSimulationEngine</code>, "
                    "qui vit dans le fil de l'interface, émet ce signal juste avant l'instantané de "
                    "l'état initial ; aucun instantané d'avant n'est livré ensuite (étape « Les "
                    "graphiques en tables »)."
                    "<br><br><b>Un panneau fautif.</b> Prenons un panneau qui vide sa table au moment "
                    "de la demande. Si un instantané d'avant arrive ensuite, sa table finit à deux "
                    "points, <code>[t, 0.0]</code>, où <code>t</code> est le temps de cet "
                    "instantané d'avant, et la condition <code>energyTimes() == [0.0]</code> "
                    "échoue. Il n'en arrive jamais plus d'un : en flux tiré, l'interface n'a qu'une "
                    "demande d'instantané en cours à la fois, et une demande partie après celle de "
                    "la réinitialisation n'est servie qu'après elle. Compter les points, "
                    "<code>len(self.energyTimes()) == 1</code>, ne suffirait pas : cette table passe "
                    "un instant par un seul point, celui d'avant, et <code>waitUntil()</code> rendrait "
                    "vrai s'il évaluait sa condition à ce moment. La condition du test est donc la "
                    "bonne."
                    "<br><br><b>Quand il l'attrape.</b> Un point d'avant n'arrive que si un instantané "
                    "est en route quand la demande de réinitialisation part. Or le panneau livre en "
                    "flux tiré, le flux par défaut : le fil du moteur ne copie l'état que sur une "
                    "demande de l'interface, et l'interface n'en fait qu'une par période de livraison, "
                    "toutes les 16 ms (notion 3.4). Un instantané n'est en route que de cette demande à "
                    "sa livraison : le fil du moteur copie l'état, puis l'instantané passe au fil de "
                    "l'interface. Cette fenêtre est courte devant la période : la faute est donc rare."
                    "<br><br>Le test demande la réinitialisation juste après une livraison, celle du "
                    "dixième point. <code>waitUntil()</code> évalue sa condition ; tant qu'elle est "
                    "fausse, il fait un tour de la boucle, une pause d'une milliseconde, puis "
                    "l'évalue de nouveau. Elle est donc vraie à l'évaluation qui suit le tour qui "
                    "livre le dixième point. Le test appelle alors "
                    "<code>changeParameters(count=100)</code>, dans le même fil, avant que la boucle "
                    "tourne de nouveau. Entre la livraison et cet appel, il n'y a que la fin de ce "
                    "tour, puis cette pause d'une milliseconde. La demande d'instantané suivante n'est "
                    "donc d'ordinaire pas encore partie, et aucun instantané n'est en route. Mesuré sur "
                    "la machine de mise au point : tel quel, le test n'a jamais attrapé le panneau "
                    "fautif, en 80 essais. Dans un essai où la demande de réinitialisation part au "
                    "hasard de 0 à 16 ms après la livraison, le panneau fautif a reçu un point d'avant "
                    "5 fois sur 60 : chaque fois, ce test aurait échoué. Ces 5 fois sur 60, environ un "
                    "douzième, donnent une estimation : un instantané serait en route environ 1,3 ms "
                    "sur 16. Ce chiffre est déduit de la mesure ; le code ne fixe pas cette durée. Un "
                    "test qui compte les points aurait pu réussir même dans ces 5 cas : il suffisait "
                    "que <code>waitUntil()</code> évalue sa condition entre la livraison du point "
                    "d'avant et celle de l'état initial."
                    "<br><br><b>Une course critique.</b> Cette faute ouvre une <b>course critique</b> : "
                    "deux fils agissent sans ordre imposé ; le résultat dépend de celui qui passe le "
                    "premier, et cet ordre varie d'une exécution à l'autre. Avec le panneau fautif, le "
                    "fil de l'interface vide la table à la demande, et le fil du moteur publie encore "
                    "des instantanés d'avant, jusqu'à ce qu'il applique le changement : un point d'avant "
                    "ne reste que si l'un d'eux est livré après le vidage. La course du panneau fautif "
                    "est rare, et ce test ne la provoque pas. Un test n'attrape une course critique que "
                    "si elle se produit pendant qu'il tourne."
                    + boxHtml(
                        "<b>Un peu plus</b> : le terme reconnu est <i>situation de concurrence</i>, ou "
                        "<i>course critique</i> ; en anglais, <i>race condition</i>. Un test l'attrape "
                        "mal, car elle dépend du moment où chaque fil agit : un test réussi ne prouve "
                        "pas qu'elle est absente. On l'évite plutôt en imposant l'ordre, comme le fait le "
                        "panneau complet, qui vide sa table sur <code>simulationReset</code>. Le fil du "
                        "moteur réinitialise la simulation, puis copie l'état initial, marqué comme le "
                        "premier instantané d'après la réinitialisation. L'objet "
                        "<code>QSimulationEngine</code>, qui vit dans le fil de l'interface, émet le "
                        "signal au moment où il livre cet instantané, juste avant son "
                        "<code>snapshotReady</code>. Le slot s'exécute aussitôt, dans ce même fil. Les "
                        "instantanés d'avant sont alors déjà livrés, ou remplacés sans être livrés. Dans "
                        "tous les flux, le moteur garde au plus un instantané en attente de livraison : "
                        "un instantané publié remplace celui qui attendait encore. En flux tiré, le fil "
                        "du moteur ne publie d'ordinaire que sur demande, et chaque copie demandée est "
                        "livrée (notion 3.4). Une réinitialisation fait exception : elle publie l'état "
                        "initial sans attendre de demande, et cet instantané remplace la copie demandée "
                        "qui attendait encore. Le vidage suit donc toujours le dernier point d'avant, "
                        "quel que soit le moment où chaque fil agit.") +
                    "Rien ne s'exécute : la lecture garde les verdicts de l'étape précédente."
                ),
                run=self._catchOnly,
                codeSource=(Outline(CompleteBallsPanelTests, members=["testEnergyTableGrowsThenClears"],
                                    complete=["testEnergyTableGrowsThenClears"]),),
                references=[
                    ("QSimulationEngine.simulationReset", edustem_doc_url(QSimulationEngine, "simulationReset")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : un appel, deux panneaux",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Méthode » "
                    "(<code>self.callCombo</code>), propose cinq méthodes : trois exportations, "
                    "<code>exportedFilePrefix()</code> et <code>exportView()</code>. Chaque choix "
                    "porte le nom de sa méthode, que <code>currentData()</code> rend. Un bouton "
                    "(<code>QPushButton</code>), « Appeler sur le panneau courant » "
                    "(<code>self.callButton</code>), émet <code>clicked</code>."
                    "<br><br>Le slot <code>callCurrentPanel()</code> lit le panneau courant de "
                    "Simulab, <code>currentPanel()</code>, appelle sur lui la méthode choisie, comme le "
                    "ferait la fenêtre, puis décrit le résultat par <code>summarize()</code>. La table "
                    "de l'état reçoit, comme dans Simulab, l'état figé du dernier instantané ; avant le "
                    "premier, <code>lastSnapshot()</code> rend <code>None</code>, et il n'y a rien à "
                    "exporter. Le code du slot ne sait pas quel panneau il appelle : c'est le "
                    "polymorphisme. Chaque méthode proposée est abstraite ou redéfinissable : les deux "
                    "panneaux y répondent chacun à sa façon."
                    "<br><br>Pour chaque méthode, appelez-la sur un onglet, changez d'onglet, puis "
                    "appelez-la encore. Démarrez le panneau complet quelques secondes, puis appelez "
                    "<code>exportPlotTables()</code> : le nombre de valeurs grandit, et l'énergie "
                    "change à peine. Cochez « Fond blanc », puis appelez <code>exportView()</code>."
                ),
                run=self._exploreCalls,
                codeSource=(self.connectControls, self.callCurrentPanel),
                references=[("QSimulabWindow.currentPanel", edustem_doc_url(QSimulabWindow, "currentPanel"))],
            ),
        ]
