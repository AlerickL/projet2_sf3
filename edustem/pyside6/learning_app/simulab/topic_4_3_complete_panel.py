"""Notion 4.3 : le panneau complet des balles, dérivé du panneau minimal, et ce que Simulab fait de chaque exportation.

La page crée la fenêtre de Simulab et y ajoute le panneau minimal de la
notion 4.2, puis le panneau complet, `QCompleteBallsPanel`, écrit pour ce
guide. Il dérive du panneau minimal et redéfinit chaque exportation et
l'importation : chacune rend maintenant une valeur. Les deux panneaux,
côte à côte dans deux onglets, répondent chacun à sa façon aux mêmes
commandes de la fenêtre.

Étapes couvertes : récapitulatif, Simulab et le panneau minimal ; le panneau
complet, dérivé du minimal, dans un second onglet ; le préfixe des fichiers ;
la table de l'état ; les tables des graphiques et l'énergie au fil des
instantanés ; les images et `renderImage` ; les paramètres exportés ; les
paramètres appliqués ; `check_panel` avec *changes* ; le test du panneau,
lancé dans le guide, en deux étapes : un panneau par test, par `setUp`,
et le test du contrat ; puis l'attente des instantanés, par `wait_until`,
et le test de la table de l'énergie. L'étape « À vous » fait un
même appel sur le panneau courant, minimal ou complet. Le nom de ce module
ne commence pas par ``test_`` : la découverte des tests du dépôt ne lance
pas `CompleteBallsPanelTests`.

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
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine
from ...simulation.core.simulation_contract import Snapshot
from ...simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls
from ...simulation.widgets.panel_check import check_panel
from ...simulation.widgets.panel_test_case import PanelTestCase
from ...simulation.widgets.q_simulab_window import QSimulabWindow
from ...simulation.widgets.q_simulation_panel import QSimulationPanel
from ...simulation.widgets.q_simulation_view import QSimulationView
from ..common.doc_urls import edustem_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .topic_4_2_minimal_panel import QMinimalBallsPanel
from .uml_diagrams import uml_diagram

_PandasReadCsvUrl = "https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html"
# Python's documentation of unittest: TestCase.setUp(), run before each test.
_SetUpUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.setUp"
# Python's documentation of time.sleep(), which suspends the calling thread.
_SleepUrl = "https://docs.python.org/3/library/time.html#time.sleep"


class QCompleteBallsPanel(QMinimalBallsPanel):
    """Le panneau complet des balles : le panneau minimal, et chaque exportation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau minimal, puis suit l'énergie des balles.

        Args:
            parent: Le widget parent ; les onglets de Simulab le remplacent.
        """
        super().__init__(parent)
        # L'énergie au fil du temps : un temps et une énergie par instantané reçu.
        self.__times: list[float] = []
        self.__energies: list[float] = []
        self.engine().snapshotReady.connect(self.__recordEnergy)
        self.engine().simulationReset.connect(self.__clearEnergy)

    @Slot(Snapshot)
    def __recordEnergy(self, snapshot: Snapshot[Any]) -> None:
        """Ajoute le temps simulé et l'énergie mécanique de l'instantané."""
        self.__times.append(snapshot.time)
        self.__energies.append(snapshot.state.mechanical_energy())

    @Slot()
    def __clearEnergy(self) -> None:
        """Vide l'énergie suivie : la simulation est revenue à son état initial."""
        self.__times.clear()
        self.__energies.clear()

    @override
    def shortTitle(self) -> str:
        return super().shortTitle() + " (complet)"

    @override
    def exportedFilePrefix(self) -> str:
        """Le préfixe par défaut, suivi du nombre de balles : balles-complet-200."""
        return f"{super().exportedFilePrefix()}-{self.ballCount()}"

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
    def exportParameters(self) -> dict[str, object]:
        """Le nombre de balles, sous la clé ballCount."""
        return {"ballCount": self.ballCount()}

    @override
    def importParameters(self, values: dict[str, object]) -> None:
        """Applique le nombre de balles, clé ballCount, après avoir tout vérifié.

        Raises:
            ValueError: Une clé est inconnue, ou le nombre de balles n'est
                pas un entier de 0 à 5000.
        """
        # 1. Tout vérifier d'abord : une valeur refusée n'applique rien.
        unknown = [key for key in values if key != "ballCount"]
        if unknown:
            raise ValueError(f"paramètres inconnus : {unknown!r}")
        count = values.get("ballCount", self.ballCount())
        # bool dérive de int : True passerait pour 1.
        if (not isinstance(count, int) or isinstance(count, bool)
                or not 0 <= count <= 5000):
            raise ValueError(f"ballCount : un entier de 0 à 5000, pas {count!r}")
        # 2. Appliquer, comme un changement fait dans la boîte (notion 4.2).
        self.setBallCount(count)


class CompleteBallsPanelTests(PanelTestCase):
    """Les tests du panneau complet des balles."""

    @override
    def setUp(self) -> None:
        """Crée le panneau complet de chaque test, après la préparation de la base."""
        super().setUp()
        self.panel = self.track(QCompleteBallsPanel())

    def test_follows_the_contract(self) -> None:
        """Le panneau respecte le contrat de sa base, paramètres compris."""
        self.assert_follows_contract(self.panel, changes={"ballCount": 300})

    def energy_point_count(self) -> int:
        """Rend le nombre de points de la table de l'énergie."""
        return len(self.panel.exportPlotTables()["energy"]["time"])

    def test_energy_table_grows_then_clears(self) -> None:
        """La table de l'énergie grandit en marche, puis se vide à la remise à zéro."""
        self.panel.engine().start()
        self.assertTrue(self.wait_until(lambda: self.energy_point_count() >= 10),
                        "moins de dix points d'énergie après 5 s de marche")
        # Exprès en marche : la réinitialisation survient pendant la course.
        self.panel.setBallCount(100)
        self.assertTrue(self.wait_until(lambda: self.energy_point_count() == 1),
                        "la table de l'énergie ne s'est pas vidée")


def summarize(value: object) -> object:
    """Rend ce que rend une exportation, ses tableaux et ses images décrits en bref."""
    if isinstance(value, dict):
        return {key: summarize(item) for key, item in value.items()}
    if isinstance(value, np.ndarray):
        if len(value) == 0:
            return "aucune valeur"
        first, last = value[0], value[-1]
        return f"{len(value)} valeurs, première {first:.2f}, dernière {last:.2f}"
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
    TabToolTip = "QCompleteBallsPanel : chaque exportation rend une valeur, et ce que Simulab en fait"
    RecommendedPanelWidth = 760
    Objective = (
        "Dériver du panneau minimal un panneau complet, dont chaque exportation et l'importation rendent "
        "une valeur, savoir ce que Simulab en fait, fichiers CSV, PNG et JSON, puis le tester moteur en "
        "marche."
    )
    KeyConcepts = [
        "<b>Panneau dérivé</b> : il hérite du panneau minimal et ne redéfinit que ce qui change.",
        "<b>Nom des fichiers</b> : un préfixe, la date, l'heure et un suffixe.",
        "<b>Table de l'état</b> : un champ par grandeur, une ligne par balle, en CSV.",
        "<b>Table d'un graphique</b> : une grandeur suivie dans le temps, vidée à chaque réinitialisation.",
        "<b>Image exportée</b> : un rendu à une taille fixe, indépendant de l'écran.",
        "<b>Paramètres</b> : un dictionnaire écrit en JSON, vérifié en entier avant d'être appliqué.",
        "<b>Polymorphisme</b> : le même appel, deux panneaux, deux réponses.",
        "<b>Un panneau par test</b> : chaque test part d'un panneau neuf, créé avant lui.",
        "<b>Attente bornée</b> : faire tourner la boucle d'événements jusqu'à une condition, sans dépasser "
        "un délai.",
    ]
    KeyApis = [
        "QSimulationPanel.exportedFilePrefix", "QSimulationPanel.exportStateTable",
        "QSimulationPanel.exportPlotTables", "QSimulationPanel.exportImages",
        "QSimulationPanel.exportParameters", "QSimulationPanel.importParameters",
        "QSimulationEngine.simulationReset", "QSimulationView.renderImage", "QSimulabWindow.setCurrentPanel",
        "QSimulabWindow.panels", "check_panel", "PanelTestCase.wait_until",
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
            ("exportParameters()", "exportParameters"),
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
        state = BouncingBalls(200).frozen_state()
        table = self.completePanel.exportStateTable(state)
        self.readout.setText(f"exportStateTable(state) -> {summarize(table)!r}")

    def _plotTablesOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def showImages(self) -> None:
        """Demande au panneau complet ses images, puis les décrit dans la lecture."""
        images = self.completePanel.exportImages()
        self.readout.setText(f"exportImages() -> {summarize(images)!r}")

    def showParameters(self) -> None:
        """Écrit dans la lecture les paramètres de chaque panneau de Simulab."""
        lines = []
        for panel in self.simulab.panels():
            parameters = panel.exportParameters()
            lines.append(f"{panel.shortTitle()} : exportParameters() -> {parameters!r}")
        self.readout.setText("\n".join(lines))

    def applyParameters(self) -> None:
        """Applique cinquante balles, puis une valeur refusée, et écrit le résultat."""
        self.completePanel.importParameters({"ballCount": 50})
        lines = [f"importParameters({{'ballCount': 50}}) -> exportParameters() -> "
                 f"{self.completePanel.exportParameters()!r}"]
        try:
            self.completePanel.importParameters({"ballCount": -3})
        except ValueError as error:
            lines.append(
                f"importParameters({{'ballCount': -3}}) -> ValueError : {error}"
            )
        self.readout.setText("\n".join(lines))

    def checkCompletePanel(self) -> None:
        """Vérifie le panneau complet, avec un changement de paramètres."""
        changes = {"ballCount": 300}
        problems = check_panel(self.completePanel, changes=changes)
        self.readout.setText(
            f"check_panel(self.completePanel, changes={changes}) -> {problems}"
        )

    def runContractTest(self) -> None:
        """Lance le test du contrat du panneau complet, puis écrit son verdict."""
        test = CompleteBallsPanelTests("test_follows_the_contract")
        result = unittest.TestResult()
        unittest.TestSuite([test]).run(result)
        failed = result.failures + result.errors
        self.readout.setText(
            f"test_follows_the_contract ... {'FAIL' if failed else 'ok'}"
        )

    def runPanelTests(self) -> None:
        """Lance chaque test du panneau complet, un à la fois, et écrit son verdict."""
        testNames = ["test_follows_the_contract", "test_energy_table_grows_then_clears"]
        lines = []
        for testName in testNames:
            test = CompleteBallsPanelTests(testName)
            result = unittest.TestResult()
            unittest.TestSuite([test]).run(result)
            failed = result.failures + result.errors
            lines.append(f"{testName} ... {'FAIL' if failed else 'ok'}")
        self.readout.setText("\n".join(lines))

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
            result = panel.exportParameters()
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
                    "chaque exportation et l'importation rendent une valeur. Il dérive du panneau "
                    "minimal : il en hérite tout, et ne redéfinit que ce qui change."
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
                    "réglage. Il y ajoute le suivi de l'énergie, présenté avec "
                    "<code>exportPlotTables()</code> (étape « Les graphiques en tables »). Le code "
                    "montre le constructeur et <code>shortTitle()</code> ; le reste, en plan, vient "
                    "aux étapes suivantes."
                    "<br><br>La redéfinition de <code>shortTitle()</code> appelle celle du panneau "
                    "minimal par <code>super()</code>, puis ajoute « (complet) » : l'onglet se nomme "
                    "<b>Balles (complet)</b>. Les autres textes d'identité sont hérités, tels quels."
                    "<br><br>Son module importe, en plus des imports du panneau minimal (notion "
                    "4.2) : <code>QMinimalBallsPanel</code>, de son module ; <code>QSize</code>, de "
                    "<code>PySide6.QtCore</code> ; <code>Snapshot</code>, de "
                    "<code>edustem.pyside6.simulation.core</code>, pour annoter le slot qui reçoit "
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
                    "<br><br><i>Essai</i> : passez d'un onglet à l'autre, et comparez le menu "
                    "<i>File</i>. Les commandes des paramètres sont grisées pour le panneau minimal, "
                    "actives pour le complet."
                ),
                run=self.addCompletePanel,
                codeSource=(Outline(Complete, members=["__init__", "shortTitle", "exportedFilePrefix",
                                                       "exportStateTable", "exportPlotTables", "exportImages",
                                                       "exportParameters", "importParameters"],
                                    complete=["__init__", "shortTitle"], bodyComment="étapes suivantes"),
                            self.addCompletePanel),
                diagram=uml_diagram("complete-panel"),
                references=[("QSimulabWindow.setCurrentPanel", edustem_doc_url(QSimulabWindow, "setCurrentPanel"))],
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
                    "<code>super()</code>, puis ajoute le nombre de balles. Le nom d'un fichier dit "
                    "alors sa simulation et son réglage."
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
                    "celui de l'instantané 0, tiré d'une simulation neuve : le résultat ne dépend pas "
                    "du moment. La fonction <code>summarize()</code>, écrite pour cette notion, "
                    "remplace chaque tableau par son nombre de valeurs, la première et la dernière ; "
                    "chaque image, par sa taille. Le format <code>!r</code> écrit la valeur comme "
                    "Python l'écrit (notion 4.2)."
                    "<br><br><i>Essai</i> : <b>Start</b>, puis <b>Pause</b>, et <i>File › Export "
                    "state</i>. La barre d'état nomme le fichier ; <i>File › Open export folder</i> "
                    "ouvre le dossier."
                ),
                run=self.showStateTable,
                codeSource=(Outline(Complete, members=["exportStateTable"], complete=["exportStateTable"]),
                            self.showStateTable, summarize),
                references=[
                    ("QSimulationPanel.exportStateTable", edustem_doc_url(Panel, "exportStateTable")),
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
                    "<code>mechanical_energy()</code> (notion 2.1). Sans frottement, elle devrait rester "
                    "constante ; ses écarts mesurent l'erreur du calcul pas à pas, rebonds compris "
                    "(notion 2.1). Il rend la "
                    "table qu'un graphique de cette énergie montrerait, sous la clé "
                    "<code>energy</code> : deux champs, <code>time</code> et <code>energy</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Le constructeur prépare deux listes, puis branche deux slots privés :"
                    "<ul>"
                    "<li><code>__recordEnergy(snapshot)</code>, sur <code>snapshotReady</code>, ajoute "
                    "le temps simulé et l'énergie de chaque instantané livré : un point par livraison, "
                    "environ soixante par seconde, et non un par pas. Les listes grandissent tant "
                    "qu'aucune réinitialisation ne les vide ;</li>"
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
                    "fond, puis l'état du dernier instantané, par <code>paintState()</code> (notion "
                    "2.2). Avec <code>None</code>, l'image prend la taille de la vue. Une taille fixe "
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
                title="Les paramètres : exportParameters()",
                explanation=(
                    "La méthode <code>exportParameters()</code> rend les paramètres courants : un "
                    "dictionnaire qui s'écrit en JSON, des clés textuelles et des valeurs faites de "
                    "nombres, de textes, de booléens, de listes ou de dictionnaires. Le panneau "
                    "complet a un paramètre, le nombre de balles, sous la clé "
                    "<code>ballCount</code>. Il le lit par <code>ballCount()</code>, l'accesseur du "
                    "panneau minimal."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Export parameters…</i> ouvre une "
                    "boîte de dialogue qui propose un nom de suffixe <code>parameters</code>, puis "
                    "écrit le dictionnaire en JSON. À l'ajout du panneau, la fenêtre a aussi retenu "
                    "ce dictionnaire : ce sont les valeurs que rétablit <i>Edit › Restore default "
                    "parameters</i>, avec les rythmes du moteur. Pour un panneau qui rend "
                    "<code>None</code>, la fenêtre grise l'importation et l'exportation des "
                    "paramètres."
                    "<br><br>La méthode <code>showParameters()</code> appelle "
                    "<code>exportParameters()</code> sur chaque panneau : <code>None</code> pour le "
                    "minimal, un dictionnaire pour le complet."
                ),
                run=self.showParameters,
                codeSource=(Outline(Complete, members=["exportParameters"], complete=["exportParameters"]),
                            self.showParameters),
                references=[("QSimulationPanel.exportParameters", edustem_doc_url(Panel, "exportParameters"))],
            ),
            QStepWalkthrough.Step(
                title="Appliquer des paramètres : importParameters()",
                explanation=(
                    "La méthode <code>importParameters(values)</code> applique des paramètres, tels "
                    "que les rend <code>exportParameters()</code>. Elle travaille en deux temps, que "
                    "ses commentaires numérotent :"
                    "<ul>"
                    "<li><b>1.</b> tout vérifier d'abord. Une clé inconnue lève "
                    "<code>ValueError</code>. La méthode <code>get(clé, défaut)</code> d'un "
                    "dictionnaire rend la valeur de la clé, ou le défaut si elle manque : un "
                    "dictionnaire partiel ne change que ses clés. Le nombre doit être un entier de 0 "
                    "à 5000. Un booléen est refusé à part : la classe <code>bool</code> dérive de "
                    "<code>int</code>, et <code>True</code> passerait pour 1 ;</li>"
                    "<li><b>2.</b> appliquer, par <code>setBallCount()</code>, comme un changement "
                    "fait dans la boîte. Si la valeur change, la boîte émet <code>valueChanged</code>, "
                    "et le slot du panneau minimal passe par <code>modify(…, reset=True)</code> puis "
                    "émet <code>parameterChanged</code> (notion 4.2).</li>"
                    "</ul>"
                    "Vérifier avant d'appliquer évite un panneau à moitié changé, quand une valeur "
                    "est refusée après qu'une autre a été appliquée."
                    "<br><br><b>Ce que fait Simulab.</b> <i>File › Import parameters…</i> lit un "
                    "fichier JSON choisi dans une boîte de dialogue, puis appelle "
                    "<code>importParameters()</code>. Une exception s'affiche en rouge dans la barre "
                    "d'état. La fenêtre ne sait pas quels paramètres réinitialisent la simulation : "
                    "pour tout panneau, elle n'active <i>Import parameters…</i> et <i>Restore default "
                    "parameters</i> qu'à l'arrêt. Pour un panneau sans paramètres, la seconde reste "
                    "active à l'arrêt, et ne rétablit que les rythmes du moteur (notion 4.1)."
                    "<br><br>La méthode <code>applyParameters()</code> applique cinquante balles, puis "
                    "essaie -3, à cette étape, moteur arrêté. La barre d'état annonce le paramètre, "
                    "par <code>parameterChanged</code>, puis la réinitialisation, par "
                    "<code>simulationReset</code> du moteur, que la fenêtre écoute ; la boîte du "
                    "panneau montre 50. En marche, l'appel passerait quand même : "
                    "<code>setValue()</code> change une boîte grisée et émet "
                    "<code>valueChanged</code>. C'est pourquoi Simulab ne l'appelle qu'à l'arrêt. Dans une f-string, <code>{{</code> et "
                    "<code>}}</code> écrivent une accolade."
                ),
                run=self.applyParameters,
                codeSource=(Outline(Complete, members=["importParameters"], complete=["importParameters"]),
                            self.applyParameters),
                references=[("QSimulationPanel.importParameters", edustem_doc_url(Panel, "importParameters"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier le panneau complet : check_panel(…, changes=…)",
                explanation=(
                    "Le panneau complet a des paramètres : <code>check_panel()</code> (notion 4.2) "
                    "demande alors <code>changes</code>, des paramètres dont chaque valeur diffère "
                    "de la valeur courante. Elle les applique par <code>importParameters()</code>, puis "
                    "vérifie que le panneau a émis <code>parameterChanged</code>, appelé "
                    "<code>modify()</code>, et qu'<code>exportParameters()</code> rend les nouvelles "
                    "valeurs. Elle vérifie aussi l'aller-retour en JSON, la table de l'état, les tables "
                    "des graphiques et les images, puis rétablit les paramètres de départ, ceux "
                    "qu'elle a trouvés. Le panneau a cinquante balles depuis l'étape précédente : "
                    "<code>changes</code> en demande trois cents."
                    "<br><br>Sans <code>changes</code>, elle rapporte qu'il manque. Si le panneau n'a "
                    "pas de widget parent et n'a jamais été affiché, comme dans un test, et que ses "
                    "images sont valides, elle vérifie en plus qu'elles ne dépendent pas de "
                    "l'affichage : elle place un moment le panneau dans un onglet jamais visité. "
                    "<code>renderImage()</code> passe cette règle ; <code>grab()</code> y échouerait."
                    "<br><br>La notion 4.2 vérifiait le panneau minimal avant de l'ajouter à Simulab : "
                    "vérifier un panneau en marche effacerait sa course. Le panneau complet, lui, est "
                    "déjà dans Simulab. Mais son moteur est arrêté, et l'étape précédente vient de "
                    "réinitialiser sa simulation : il n'a aucune course à perdre. La vérification la "
                    "réinitialise encore, par le nombre de balles qu'elle change puis remet."
                    "<br><br>Dans le test du panneau complet, aux étapes suivantes, le même argument "
                    "passe à <code>assert_follows_contract(panel, changes=…)</code> de "
                    "<code>PanelTestCase</code> (notion 4.2)."
                ),
                run=self.checkCompletePanel,
                references=[("check_panel", edustem_doc_url(Panel, check_panel))],
            ),
            QStepWalkthrough.Step(
                title="Un panneau par test : setUp()",
                explanation=(
                    "La classe <code>CompleteBallsPanelTests</code>, écrite pour ce guide, teste le "
                    "panneau complet. Elle dérive de <code>PanelTestCase</code> (notion 4.2). Le code "
                    "montre sa méthode <code>setUp()</code> et son premier test ; l'étape suivante "
                    "ajoute le second."
                    "<br><br>Chaque test part d'un panneau neuf. Un test ne dépend jamais d'un autre : "
                    "<code>unittest</code> les lance dans l'ordre alphabétique de leur nom, et non dans "
                    "l'ordre du code, et chacun doit pouvoir se lancer seul."
                    "<br><br><b>La méthode setUp().</b> <code>unittest</code> l'appelle avant chaque "
                    "test. Celle-ci redéfinit celle de <code>PanelTestCase</code>, et l'appelle "
                    "d'abord, par <code>super().setUp()</code> : la base y prépare la liste des "
                    "panneaux que remplit <code>track()</code>. Sans cet appel, <code>track()</code> "
                    "lèverait <code>AttributeError</code>. Puis elle confie le panneau à "
                    "<code>track()</code>, et le range dans <code>self.panel</code>, que chaque test "
                    "lit. Elle ne redéfinit pas <code>tearDown()</code> : celle de la base arrête le "
                    "moteur du panneau après chaque test."
                    "<br><br><b>Le premier test.</b> Il vérifie le contrat, paramètres compris. Le "
                    "panneau neuf a deux cents balles, et <code>changes</code> en demande 300, qui en "
                    "diffère."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre la classe de test, en gris, sous <code>PanelTestCase</code> ; "
                    "son attribut <code>panel</code> désigne le panneau du test en cours. Les points de "
                    "suspension marquent les membres présentés à l'étape suivante."
                    "<br><br>La méthode <code>runContractTest()</code> lance ce test comme "
                    "<code>runPanelTests()</code> à la notion 4.2 : le constructeur reçoit le nom du "
                    "test, et la liste <code>result.failures + result.errors</code> est vide si le "
                    "test réussit."
                    "<br><br>Hors du guide, la classe va dans un fichier "
                    "<code>test_q_complete_balls_panel.py</code>, dans le dossier <code>tests/</code> "
                    "de votre paquet, à côté du test du panneau minimal (notion 4.2). Le décorateur "
                    "<code>@override</code> de <code>setUp()</code> vient de <code>typing</code>, "
                    "comme dans le module du panneau. Le module importe :"
                    "<pre>from typing import override\n"
                    "\n"
                    "from edustem.pyside6.simulation.widgets import PanelTestCase\n"
                    "\n"
                    "from ..q_complete_balls_panel import QCompleteBallsPanel</pre>"
                ),
                run=self.runContractTest,
                codeSource=(Outline(CompleteBallsPanelTests, members=["setUp", "test_follows_the_contract"],
                                    complete=["setUp", "test_follows_the_contract"]),
                            self.runContractTest),
                diagram=uml_diagram("complete-panel-set-up"),
                references=[("unittest.TestCase.setUp", _SetUpUrl)],
            ),
            QStepWalkthrough.Step(
                title="Attendre des instantanés : wait_until()",
                explanation=(
                    "Le second test, <code>test_energy_table_grows_then_clears()</code>, vérifie la "
                    "table de l'énergie, moteur en marche. <code>check_panel()</code> ne démarre jamais "
                    "le moteur (notion 4.2) : il ne voit ni la table de l'énergie grandir, ni sa remise "
                    "à zéro. Seul un test qui fait tourner le moteur le vérifie."
                    "<br><br><b>Pourquoi attendre.</b> Le test démarre le moteur, puis attend des "
                    "points d'énergie, un par instantané livré (étape « Les graphiques en tables »). Le "
                    "moteur calcule dans son fil. Il livre ses instantanés dans le fil de l'interface, "
                    "par la boucle d'événements (notion 1.2). Or le test tourne dans ce fil : tant "
                    "qu'il ne rend pas la main, rien n'est livré."
                    "<br><br><b>La méthode wait_until().</b> La méthode "
                    "<code>wait_until(condition, timeout_ms=5000)</code> de <code>PanelTestCase</code> "
                    "fait tourner la boucle d'événements jusqu'à ce que <code>condition()</code>, une "
                    "fonction sans argument, rende vrai. Elle rend <code>True</code>, ou "
                    "<code>False</code> si le délai, en millisecondes, expire avant. Son résultat se "
                    "passe à <code>assertTrue()</code> : le test échoue si le délai expire. Le second "
                    "argument de <code>assertTrue()</code> est le message d'échec : il dit ce qui a "
                    "manqué."
                    "<br><br>La fonction <code>time.sleep(secondes)</code>, du module <code>time</code>, "
                    "suspend le fil qui l'appelle. Elle ne livrerait rien : la boucle ne tournerait "
                    "pas. Et une attente de durée fixe, même en faisant tourner la boucle, serait trop "
                    "courte sur une machine chargée, et trop longue partout ailleurs."
                    "<br><br><b>Le test.</b> Chaque condition est une <code>lambda</code> qui appelle "
                    "<code>energy_point_count()</code>, une méthode de la classe de test qui compte les "
                    "points de la table de l'énergie. Elle indexe le résultat de "
                    "<code>exportPlotTables()</code> sans garde : la redéfinition du panneau complet "
                    "annonce un type sans <code>None</code> (étape « L'état en table »). Le test attend "
                    "d'abord dix points. Puis il change le nombre de balles, par "
                    "<code>setBallCount()</code>, ce qui réinitialise la simulation et arrête le "
                    "moteur. Il l'appelle exprès en marche : <code>setValue()</code> change même une "
                    "boîte grisée (étape « Appliquer des paramètres »), et la réinitialisation survient "
                    "pendant la course. Il attend alors que la table n'ait plus qu'un point. Passer "
                    "d'au moins dix points à un seul montre que la table a été vidée, puis a reçu "
                    "l'état initial."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme complète celui de l'étape précédente : <code>wait_until()</code> "
                    "dans <code>PanelTestCase</code>, <code>energy_point_count()</code> et le second "
                    "test dans la classe de test."
                    "<br><br>La méthode <code>runPanelTests()</code> lance les deux tests, un à la "
                    "fois, comme <code>runContractTest()</code> à l'étape précédente : pour chaque nom, "
                    "un test et son <code>TestResult</code>, puis une ligne de verdict."
                ),
                run=self.runPanelTests,
                codeSource=(Outline(CompleteBallsPanelTests,
                                    members=["energy_point_count", "test_energy_table_grows_then_clears"],
                                    complete=["energy_point_count", "test_energy_table_grows_then_clears"]),
                            self.runPanelTests),
                diagram=uml_diagram("complete-panel-tests"),
                references=[
                    ("PanelTestCase.wait_until", edustem_doc_url(PanelTestCase, "wait_until")),
                    ("time.sleep", _SleepUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : un appel, deux panneaux",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Méthode » "
                    "(<code>self.callCombo</code>), propose quatre méthodes d'exportation et "
                    "<code>exportedFilePrefix()</code>. Chaque choix "
                    "porte le nom de sa méthode, que <code>currentData()</code> rend. Un bouton "
                    "(<code>QPushButton</code>), « Appeler sur le panneau courant » "
                    "(<code>self.callButton</code>), émet <code>clicked</code>."
                    "<br><br>Le slot <code>callCurrentPanel()</code> lit le panneau courant de "
                    "Simulab, <code>currentPanel()</code>, appelle sur lui la méthode choisie, comme le "
                    "ferait la fenêtre, puis décrit le résultat par <code>summarize()</code>. La table "
                    "de l'état reçoit, comme dans Simulab, l'état figé du dernier instantané ; avant le "
                    "premier, <code>lastSnapshot()</code> rend <code>None</code>, et il n'y a rien à "
                    "exporter. Le code "
                    "du slot ne sait pas quel panneau il appelle : c'est le polymorphisme."
                    "<br><br>Pour chaque méthode, appelez-la sur un onglet, changez d'onglet, puis "
                    "appelez-la encore. Démarrez le panneau complet quelques secondes, puis appelez "
                    "<code>exportPlotTables()</code> : le nombre de valeurs grandit, et l'énergie "
                    "change à peine."
                ),
                run=self._exploreCalls,
                codeSource=(self.connectControls, self.callCurrentPanel),
                references=[("QSimulabWindow.currentPanel", edustem_doc_url(QSimulabWindow, "currentPanel"))],
            ),
        ]
