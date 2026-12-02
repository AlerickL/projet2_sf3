"""Notion 4.2 : le panneau minimal des balles, vérifié, testé et ajouté à Simulab.

La page crée la fenêtre de Simulab, présente le panneau minimal des balles,
`QMinimalBallsPanel`, écrit pour ce guide, le vérifie par `checkPanel`, le
teste par `PanelTestCase`, puis l'ajoute à la fenêtre. Le panneau minimal
redéfinit les neuf méthodes abstraites de la base, et `showParameters`, qui
montre les paramètres de la simulation dans son réglage : l'essentiel pour
que Simulab l'accueille. Il rend ``None`` pour chaque exportation.

Étapes couvertes : récapitulatif, la fenêtre de Simulab et la base des
panneaux ; le constructeur du panneau et son réglage ; `showParameters` ;
son identité ; sa vue et la règle du grisage ; ce qu'il n'offre pas ;
`checkPanel`, avec *changes* ; les réglages qu'elle reconnaît et le grisage
qu'elle vérifie ; le test du panneau, `PanelTestCase` et
`assertFollowsContract`, lancé dans le guide ; `addSimulationPanel` ; les
imports et le programme de Simulab (`main`, montrée, jamais appelée).
L'étape « À vous » vérifie quatre panneaux fautifs exprès, chacun dérivé du
panneau minimal. Le nom de ce module ne commence pas par ``test_`` : la
découverte des tests du dépôt ne lance pas `MinimalBallsPanelTests`.

Code propre à la notion, au niveau du module : `QMinimalBallsPanel`, que la
notion 4.3 dérive, ses quatre variantes fautives, `main`, le programme, et
`MinimalBallsPanelTests`, le test du panneau.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met en pause les
moteurs des panneaux quand la page est cachée ; `_resetState` arrête et
détruit ces moteurs, puis retire et détruit la fenêtre de Simulab.

Chaque étape est une méthode de `QTopicMinimalPanelTab` : elle lit et
modifie directement les attributs de la page, sans objet de contexte
intermédiaire (voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import sys
import unittest
from typing import Any, override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QFormLayout, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from ...simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulab.widgets.panel_check import checkPanel, checkPanelCost
from ...simulab.widgets.panel_test_case import PanelTestCase
from ...simulab.widgets.panel_tool_tip import panelToolTip
from ...simulab.widgets.q_simulab_window import QSimulabWindow
from ...simulab.widgets.q_simulation_panel import QSimulationPanel
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, boxHtml, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram


# The import block of the module of the minimal panel, shown as text in the step « Les imports et le
# programme de Simulab ».
_PanelImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n"
    "\n"
    "from typing import Any, override\n"
    "\n"
    "import numpy as np\n"
    "from PySide6.QtCore import Slot\n"
    "from PySide6.QtGui import QImage\n"
    "from PySide6.QtWidgets import QFormLayout, QHBoxLayout, QSpinBox, QWidget\n"
    "\n"
    "from edustem.pyside6.simulab.core import QSimulationEngine\n"
    "from edustem.pyside6.simulab.examples.bouncing_balls.bouncing_balls import (\n"
    "    BouncingBalls, BouncingBallsParameters)\n"
    "from edustem.pyside6.simulab.examples.bouncing_balls.q_bouncing_balls_view import (\n"
    "    QBouncingBallsView)\n"
    "from edustem.pyside6.simulab.widgets import QSimulationPanel, panelToolTip"
    "</pre>"
)

# The import block of __main__.py, the program, shown as text in the same step.
_MainImportsBlock = (
    "<pre>"
    "import sys\n"
    "\n"
    "from PySide6.QtWidgets import QApplication\n"
    "\n"
    "from edustem.pyside6.simulab.widgets import QSimulabWindow\n"
    "\n"
    "from .q_minimal_balls_panel import QMinimalBallsPanel"
    "</pre>"
)

# Python's documentation of unittest: TestCase.setUp() and tearDown(), run before and after each test.
_SetUpUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.setUp"


class QMinimalBallsPanel(QSimulationPanel[BouncingBalls]):
    """Le panneau minimal des balles : ce que Simulab exige, et rien de plus."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation de deux cents balles et son moteur.

        Args:
            parent: Le widget parent ; les onglets de Simulab le remplacent.
        """
        # 1. La simulation, passée à la base, qui crée le moteur et le garde.
        #    Le moteur prend la configuration qu'elle propose : un tic en temps réel.
        super().__init__(BouncingBalls(BouncingBallsParameters(count=200)), parent)

        # 2. La vue, et à sa droite le réglage du nombre de balles, sans valeur :
        #    showParameters() la lui donne, à la fin du constructeur.
        self.__view: QBouncingBallsView = QBouncingBallsView()
        self.__ballCountBox: QSpinBox = QSpinBox()
        self.__ballCountBox.setRange(0, BouncingBallsParameters.MaxCount)
        # Une valeur tapée s'applique à Entrée ou en quittant la boîte,
        # et non à chaque chiffre.
        self.__ballCountBox.setKeyboardTracking(False)
        # L'infobulle, après setRange() : l'aide y écrit les bornes de la boîte.
        self.__ballCountBox.setToolTip(panelToolTip(
            "Nombre de balles", "Le nombre de balles dans la boîte, placées au hasard.",
            self.__ballCountBox, default=self.engine().parameters().count,
            detail="Le changer réinitialise la simulation."))
        self.__form: QFormLayout = QFormLayout()
        self.__form.addRow("Nombre de balles", self.__ballCountBox)
        layout = QHBoxLayout(self)
        layout.addWidget(self.__view, 1)
        layout.addLayout(self.__form)

        # 3. Les branchements, dans le constructeur qui crée le moteur.
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.__ballCountBox.valueChanged.connect(self.__applyBallCount)

        # 4. En dernier : la boîte montre les paramètres de la simulation.
        self.showParameters(self.engine().parameters())

    def _settingsForm(self) -> QFormLayout:
        """Rend le formulaire des réglages, où une classe dérivée ajoute les siens."""
        return self.__form

    @Slot(int)
    def __applyBallCount(self, count: int) -> None:
        """Envoie le nombre de balles au moteur, qui réinitialise la simulation."""
        # Le champ count porte la métadonnée reset : le moteur réinitialise lui-même.
        self.engine().changeParameters(count=count)
        self.parameterChanged.emit("Nombre de balles", str(count))

    @override
    @Slot(object)
    def showParameters(self, parameters: BouncingBallsParameters) -> None:
        """Montre le nombre de balles de parameters dans la boîte, signaux bloqués."""
        # Signaux bloqués : une valeur montrée ne repart pas au moteur.
        self.__ballCountBox.blockSignals(True)
        self.__ballCountBox.setValue(parameters.count)
        self.__ballCountBox.blockSignals(False)

    @override
    def shortTitle(self) -> str:
        return "Balles"

    @override
    def longTitle(self) -> str:
        return "Des balles qui rebondissent dans une boîte"

    @override
    def summary(self) -> str:
        return "Des balles rebondissent dans une boîte, sans perte d'énergie."

    @override
    def description(self) -> str:
        return (
            "# Des balles qui rebondissent\n\n"
            "Des balles tombent sous la pesanteur et rebondissent sur les parois "
            "d'une boîte de 5 m, sans perte d'énergie. Elles ne se touchent pas.\n\n"
            "Le nombre de balles se règle à l'arrêt : il réinitialise la simulation."
        )

    @override
    def view(self) -> QBouncingBallsView:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        """Active le nombre de balles à l'arrêt seulement : il réinitialise."""
        self.__ballCountBox.setEnabled(runState is QSimulationEngine.RunState.Stopped)

    @override
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        return None  # n'exporte pas l'état

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return None  # aucun graphique

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        return None  # aucune image


def main() -> int:
    """Lance Simulab, avec le panneau minimal des balles dans un onglet."""
    # L'application d'abord : Qt refuse de créer un widget sans elle (notion 2.3).
    app = QApplication(sys.argv)
    window = QSimulabWindow()
    window.addSimulationPanel(QMinimalBallsPanel())
    # La configuration de la dernière session ; au premier lancement, une taille.
    if not window.restoreSettings():
        window.resize(1200, 800)
    window.show()
    return app.exec()


class QUngreyedBallsPanel(QMinimalBallsPanel):
    """Fautif exprès : updateSettings() ne grise rien."""

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        pass  # la faute : le nombre de balles reste actif en marche et en erreur


class QUnblockedBallsPanel(QMinimalBallsPanel):
    """Fautif exprès : showParameters() ne bloque pas les signaux de la boîte."""

    @override
    @Slot(object)
    def showParameters(self, parameters: BouncingBallsParameters) -> None:
        # la faute : la valeur montrée repart au moteur, par le slot de la boîte
        self.findChild(QSpinBox).setValue(parameters.count)


class QTwoLineSummaryPanel(QMinimalBallsPanel):
    """Fautif exprès : summary() tient sur deux lignes."""

    @override
    def summary(self) -> str:
        # la faute : un saut de ligne
        return "Des balles tombent et rebondissent.\nSans perte d'énergie."


class QNullImagePanel(QMinimalBallsPanel):
    """Fautif exprès : exportImages() rend une image nulle."""

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        return {"view": QImage()}  # la faute : une image sans pixels


class MinimalBallsPanelTests(PanelTestCase):
    """Les tests du panneau minimal des balles."""

    def testFollowsTheContract(self) -> None:
        """Le panneau respecte le contrat de sa base, paramètres compris."""
        panel = self.track(QMinimalBallsPanel())
        self.assertFollowsContract(panel, changes={"count": 300})


class QTopicMinimalPanelTab(QWidget):
    """Onglet de la notion 4.2 : le panneau minimal des balles, vérifié, testé et ajouté à Simulab.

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
        panel: Le panneau minimal, créé par `checkMinimalPanel`, ou None avant lui.
        readout: La lecture sous la fenêtre (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        variantCombo: La liste des panneaux à vérifier, chaque choix portant
            sa classe.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Le panneau minimal des balles"
    TabToolTip = ("QMinimalBallsPanel : les neuf méthodes abstraites, showParameters(), checkPanel(), "
                  "PanelTestCase et addSimulationPanel()")
    RecommendedPanelWidth = 760
    Objective = (
        "Écrire le panneau minimal d'une simulation, celui des balles : redéfinir les neuf méthodes "
        "abstraites de la base, montrer les paramètres dans le réglage, le vérifier, le tester, puis "
        "l'ajouter à Simulab."
    )
    KeyConcepts = [
        "<b>Constructeur d'un panneau</b> : la simulation passe à la base, qui crée le moteur.",
        "<b>Réglage</b> : un widget qui change un paramètre par le moteur, puis l'annonce.",
        "<b>Paramètres montrés</b> : le moteur annonce chaque changement, et le panneau le montre, "
        "signaux bloqués.",
        "<b>Identité</b> : quatre textes, que Simulab affiche dans l'onglet, l'en-tête et les détails.",
        "<b>Règle du grisage</b> : un réglage qui réinitialise la simulation n'est actif qu'à l'arrêt.",
        "<b>Service non offert</b> : une exportation qui rend <code>None</code>.",
        "<b>Ajout d'un panneau</b> : un nouvel onglet, sous son en-tête.",
        "<b>Vérification d'un panneau</b> : la liste des règles de la base enfreintes.",
        "<b>Test d'un panneau</b> : une classe de test qui prend soin de l'application Qt et du "
        "moteur, et fait échouer le test sur les règles enfreintes.",
        "<b>Programme de Simulab</b> : l'application, la fenêtre, ses panneaux et la configuration "
        "de la dernière session.",
    ]
    KeyApis = [
        "QSimulationPanel", "QSimulationPanel.engine", "QSimulationPanel.parameterChanged",
        "QSimulationPanel.showParameters", "QSimulationEngine.parameters",
        "QSimulationEngine.changeParameters", "BouncingBallsParameters.MaxCount",
        "QSimulationEngine.parametersChanged", "QSimulationPanel.view", "QSimulationPanel.updateSettings",
        "QSimulabWindow.addSimulationPanel", "checkPanel", "PanelTestCase",
        "PanelTestCase.track", "PanelTestCase.assertFollowsContract", "checkPanelCost",
        "PanelTestCase.warnAboutCost", "QSimulabWindow.restoreSettings",
        "QSimulabWindow.saveSettings",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.simulab: QSimulabWindow | None = None
        self.panel: QMinimalBallsPanel | None = None
        self.readout = QReadoutLabel()
        # The controls: created once, hidden, connected by the step that reveals them.
        self.controls = QControlPanel()
        self.variantCombo = self.controls.addComboBox("Panneau", [
            ("Le panneau minimal", QMinimalBallsPanel), ("Grisage oublié", QUngreyedBallsPanel),
            ("Signaux non bloqués", QUnblockedBallsPanel), ("Sommaire sur deux lignes", QTwoLineSummaryPanel),
            ("Image nulle", QNullImagePanel),
        ])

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
        # A panel checked but not added yet has no parent: its engine is not a child of the page.
        if self.panel is not None and self.panel.parent() is None:
            self.panel.shutdown()
            self.panel.deleteLater()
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

    def _constructorOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def _showParametersOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def _identityOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def _settingsOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def _exportsOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def checkMinimalPanel(self) -> None:
        """Crée le panneau minimal, le vérifie, puis écrit les problèmes trouvés."""
        self.panel = QMinimalBallsPanel()
        changes = {"count": 300}
        problems = checkPanel(self.panel, changes=changes)
        self.readout.setText(f"checkPanel(self.panel, changes={changes}) -> {problems}")

    def _settingsCheckOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def runPanelTests(self) -> None:
        """Lance le test du contrat du panneau minimal, puis écrit son verdict."""
        test = MinimalBallsPanelTests("testFollowsTheContract")
        result = unittest.TestResult()
        unittest.TestSuite([test]).run(result)
        failed = result.failures + result.errors
        self.readout.setText(
            f"testFollowsTheContract ... {'FAIL' if failed else 'ok'}"
        )

    def addPanel(self) -> None:
        """Ajoute le panneau minimal, vérifié, à Simulab, dans un nouvel onglet."""
        self.simulab.addSimulationPanel(self.panel)

    def _programOnly(self) -> None:
        """Un bloc d'imports et une fonction : rien ne s'exécute."""

    def connectControls(self) -> None:
        """Relie la liste des panneaux au slot qui vérifie le panneau choisi."""
        self.variantCombo.currentIndexChanged.connect(self.checkVariant)

    @Slot(int)
    def checkVariant(self, index: int) -> None:
        """Crée et vérifie le panneau choisi, puis arrête son moteur.

        Le choix d'indice *index* porte la classe du panneau.
        """
        panelClass = self.variantCombo.itemData(index)
        panel = panelClass()
        problems = checkPanel(panel, changes={"count": 300})
        self.readout.setText(f"checkPanel({panelClass.__name__}(), …) -> {problems}")
        panel.shutdown()
        panel.deleteLater()

    def _exploreVariants(self) -> None:
        """Connecte la liste, puis la révèle."""
        self.connectControls()
        self.controls.reveal(self.variantCombo)

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Panel = QSimulationPanel
        Minimal = QMinimalBallsPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : la fenêtre de Simulab et la base",
                explanation=(
                    "Le code ne montre rien de nouveau : la fenêtre de Simulab, sans panneau, créée et "
                    "rangée dans la page comme en notion 4.1 ; et la base des panneaux, "
                    "<code>QSimulationPanel</code>, dont le diagramme rappelle les trois sortes de "
                    "méthodes (notion 4.1)."
                    + QStepWalkthrough.DiagramMarker +
                    "Un panneau redéfinit les neuf méthodes abstraites. S'il a des réglages, il redéfinit "
                    "aussi <code>showParameters()</code>, qui les montre. Rien de plus : c'est le "
                    "<b>panneau minimal</b>. Cette notion écrit celui des balles de la notion 2.1, avec "
                    "la vue de la notion 2.2. La notion 4.3 en dérive un panneau complet."
                    "<br><br>Le paquet des balles range déjà un panneau de Simulab, "
                    "<code>q_bouncing_balls_panel.py</code> (notion 2.3), entre le minimal et le "
                    "complet ; le guide ne le montre pas, et écrit les siens pour que chaque ligne se "
                    "lise ici. Pour écrire votre panneau, partez du panneau minimal, puis ajoutez les "
                    "exportations du panneau complet dont votre simulation a besoin."
                ),
                run=self.createSimulab,
                diagram=uml_diagram("simulab-panel"),
                references=[("QSimulationPanel", edustem_doc_url(Panel))],
            ),
            QStepWalkthrough.Step(
                title="Le constructeur : la simulation passe à la base",
                explanation=(
                    "La classe <code>QMinimalBallsPanel</code> a été écrite pour ce guide, dans le "
                    "module de cette notion. Elle dérive de <code>QSimulationPanel[BouncingBalls]</code> : "
                    "le paramètre de type <code>Sim</code> de la base vaut "
                    "<code>BouncingBalls</code>. Le code montre son constructeur, une méthode protégée et son "
                    "slot, en plan. "
                    "Son constructeur suit quatre sections numérotées :"
                    "<ul>"
                    "<li><b>1.</b> la simulation, deux cents balles, ses autres paramètres à leur "
                    "défaut (<code>BouncingBallsParameters</code>, notion 2.1). Elle passe à la base par "
                    "<code>super().__init__()</code>, en premier. La base crée le moteur et le garde "
                    "(notion 4.1) : dès la ligne suivante, <code>self.engine()</code> le rend. Le moteur "
                    "prend la configuration que propose la simulation, un tic en temps réel, par "
                    "<code>engineConfig()</code> (notion 2.1) : le panneau ne règle pas le moteur ;</li>"
                    "<li><b>2.</b> la vue, et le réglage. La boîte numérique, un <code>QSpinBox</code>, "
                    "a pour plage, par <code>setRange()</code>, le domaine du champ <code>count</code>. "
                    "Le plancher, 0, vient de la notion 2.1. Le plafond est "
                    "<code>BouncingBallsParameters.MaxCount</code>, une constante de classe des "
                    "paramètres, en <code>ClassVar</code> comme <code>BallRadius</code> (notion 2.1) : "
                    "elle vaut 5000, et <code>__post_init__()</code> refuse un nombre plus grand, comme "
                    "il refuse un nombre négatif. C'est le plafond que la fenêtre des balles nomme "
                    "<code>MaximumBallCount</code> (notion 2.3) : un choix qui protège la machine d'un "
                    "calcul trop lourd, déclaré dans les paramètres pour qu'un fichier ne puisse pas le "
                    "dépasser. Avec la même plage, la boîte peut montrer toute valeur que les paramètres "
                    "acceptent, et n'offre aucune valeur qu'ils refusent. La boîte ne reçoit aucune "
                    "valeur ici : la section 4 la lui donne. "
                    "<code>setKeyboardTracking(False)</code> retient une valeur tapée jusqu'à Entrée "
                    "ou à la sortie de la boîte : chaque chiffre tapé ne réinitialise pas la simulation. "
                    "La fonction <code>panelToolTip()</code> de Simulab, importée comme la base de "
                    "<code>edustem.pyside6.simulab.widgets</code>, écrit le texte de l'infobulle, que "
                    "<code>setToolTip()</code> donne à la boîte. Elle reçoit un titre, une phrase, la "
                    "boîte, puis, par leur nom, une valeur par défaut et un détail. Le défaut est ici "
                    "le nombre de départ, que rend <code>parameters()</code> du moteur (notion 3.3, et "
                    "étape suivante). Elle rend un texte riche : un petit HTML, que Qt coupe à la ligne "
                    "dans l'infobulle. Un texte brut, lui, s'étire sur une seule ligne, aussi large que "
                    "l'écran. L'infobulle montre le titre en gras, la phrase, la ligne des valeurs, "
                    "« Min: 0 · Max: 5000 · Default: 200 · Step: 1 », puis le détail. Ces mots sont "
                    "en anglais, comme Simulab dans cette page. <i>Step</i> y est le pas de la boîte, "
                    "son incrément (<code>singleStep()</code>), et non un pas de simulation. La "
                    "fonction lit les bornes et le pas dans la boîte, au moment de l'appel : d'où "
                    "l'appel après <code>setRange()</code>. "
                    "Un <code>QFormLayout</code>, gardé dans l'attribut privé <code>__form</code>, "
                    "range le libellé et la boîte sur une rangée, par <code>addRow()</code>, à droite "
                    "de la vue ;</li>"
                    "<li><b>3.</b> les branchements, dans le constructeur qui crée le moteur (règle du "
                    "branchement, notion 1.2) : la vue sur la livraison, et la boîte sur le slot "
                    "<code>__applyBallCount()</code> ;</li>"
                    "<li><b>4.</b> en dernier, l'appel de <code>showParameters()</code>, qui montre "
                    "les paramètres de la simulation dans la boîte (étape suivante).</li>"
                    "</ul>"
                    "Le slot <code>__applyBallCount(count)</code>, privé, change le nombre de balles "
                    "comme la fenêtre des balles (notion 2.3) : par <code>changeParameters()</code> du "
                    "moteur. Le champ <code>count</code> porte la métadonnée <code>reset</code> "
                    "(notion 2.1) : le moteur ramène la simulation à son état initial, et s'arrête. Puis "
                    "le slot émet <code>parameterChanged</code> (notion 4.1), que la barre d'état de "
                    "Simulab annonce. La boîte reste dans le domaine du champ : "
                    "<code>changeParameters()</code> ne lève jamais d'exception ici."
                    "<br><br><b>Un membre protégé.</b> La méthode <code>_settingsForm()</code> rend le "
                    "formulaire des réglages. Son nom commence par un seul souligné, comme "
                    "<code>_fitInView()</code> de la vue (notion 2.2) : un membre protégé, qu'une "
                    "classe dérivée appelle. Le panneau minimal garde ses widgets privés, et offre ce "
                    "point d'extension voulu : une classe dérivée y ajoute ses propres réglages "
                    "(notion 4.3)."
                    "<br><br>Le panneau minimal n'affiche aucune mesure. Un panneau qui en affiche "
                    "suit les cadences de la notion 3.4 : la vue sur la livraison, comme ici ; "
                    "chaque mesure dans un <code>QMeasureLabel</code>, lu par un minuteur que "
                    "<code>showEvent()</code> démarre et <code>hideEvent()</code> arrête, comme la "
                    "barre d'état de la fenêtre des balles (notion 2.3)."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre la classe en gris, le code de l'exemple, sous la base. Le "
                    "compartiment <i>overrides</i> réunit ses méthodes redéfinies ; les étapes "
                    "suivantes les montrent. Le signe <code>-</code> marque le slot privé. Sous la "
                    "classe, la boîte «utility» du module <code>panel_tool_tip</code> donne la "
                    "signature de <code>panelToolTip()</code>. Ses autres paramètres servent à d'autres "
                    "widgets. Une boîte écrit son unité par son suffixe (<code>setSuffix()</code>), "
                    "que l'aide lit. Un curseur n'a pas de suffixe : <code>unit</code> lui donne son "
                    "unité, et <code>valueText</code> écrit les valeurs d'un curseur dont les crans ne "
                    "sont pas les valeurs elles-mêmes. Pour une liste déroulante, <code>choices</code> "
                    "écrit ses choix. Sa documentation les détaille."
                ),
                run=self._constructorOnly,
                codeSource=(Outline(Minimal, members=["__init__", "_settingsForm", "__applyBallCount"],
                                    complete=["__init__", "_settingsForm", "__applyBallCount"]),),
                diagram=uml_diagram("minimal-panel"),
                references=[
                    ("QSimulationPanel.engine", edustem_doc_url(Panel, "engine")),
                    ("QSimulationEngine.changeParameters", edustem_doc_url(QSimulationEngine, "changeParameters")),
                    ("BouncingBallsParameters.MaxCount", edustem_doc_url(BouncingBallsParameters, "MaxCount")),
                    ("panelToolTip", edustem_doc_url(Panel, panelToolTip)),
                    ("QSpinBox", qt_doc_url("QtWidgets", "QSpinBox")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Montrer les paramètres : showParameters()",
                explanation=(
                    "Les paramètres de la simulation vivent dans le moteur. Ils changent par la boîte du "
                    "panneau, mais aussi sans elle : par un fichier importé, ou par la commande qui "
                    "rétablit les valeurs par défaut (notion 4.3). La boîte doit alors montrer la valeur "
                    "du moteur."
                    "<br><br><b>Le signal du moteur.</b> Le moteur émet son signal "
                    "<code>parametersChanged(parameters)</code> à chaque changement de ses paramètres, "
                    "quelle qu'en soit la cause. Le signal porte les nouveaux paramètres, ici un "
                    "<code>BouncingBallsParameters</code>. La méthode <code>parameters()</code> du "
                    "moteur rend les mêmes, à tout moment : les paramètres demandés, à jour dès le "
                    "retour de <code>changeParameters()</code> (notion 3.3)."
                    "<br><br><b>La méthode redéfinissable.</b> La base branche "
                    "<code>parametersChanged</code> sur sa méthode <code>showParameters(parameters)</code>, "
                    "dans son constructeur. Par défaut, elle ne fait rien. Un panneau qui a des réglages "
                    "la redéfinit : il y montre chaque paramètre dans son widget. Sa redéfinition porte "
                    "<code>@Slot(object)</code>, comme celle de la base : le signal porte un objet "
                    "Python. Elle annonce le type précis, <code>BouncingBallsParameters</code>, plutôt "
                    "que le <code>Any</code> de la base."
                    "<br><br><b>Les signaux bloqués.</b> La méthode <code>blockSignals(True)</code> d'un "
                    "objet Qt suspend ses signaux, et <code>blockSignals(False)</code> les rétablit. "
                    "Entre les deux, <code>setValue()</code> change la boîte sans émettre "
                    "<code>valueChanged</code>. Sans ce blocage, montrer une valeur la renverrait au "
                    "moteur par le slot <code>__applyBallCount()</code>. Le slot émettrait "
                    "<code>parameterChanged</code>, et la barre d'état annoncerait un réglage que "
                    "personne n'a fait."
                    "<br><br><b>L'appel du constructeur.</b> Le panneau appelle "
                    "<code>showParameters()</code> lui-même, en dernière ligne de son constructeur, "
                    "avec <code>self.engine().parameters()</code> : la boîte part ainsi des paramètres "
                    "de la simulation, deux cents balles. La base ne peut pas le faire à sa place : son "
                    "constructeur finit avant que celui du panneau crée la boîte."
                ),
                run=self._showParametersOnly,
                codeSource=(Outline(Minimal, members=["showParameters"], complete=["showParameters"]),),
                references=[
                    ("QSimulationPanel.showParameters", edustem_doc_url(Panel, "showParameters")),
                    ("QSimulationEngine.parametersChanged",
                     edustem_doc_url(QSimulationEngine, "parametersChanged")),
                    ("QObject.blockSignals", qt_doc_url("QtCore", "QObject", "blockSignals")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'identité : quatre textes",
                explanation=(
                    "Les quatre méthodes d'identité rendent chacune un texte fixe, en français : le "
                    "guide n'a pas de traduction. Le titre court, <code>Balles</code>, nommera "
                    "l'onglet. Le sommaire tient sur une ligne. La description est du Markdown : le "
                    "caractère <code>#</code> en tête d'une ligne en fait un titre, et une ligne vide, "
                    "<code>\\n\\n</code>, sépare deux paragraphes."
                    "<br><br>Simulab et les panneaux de la bibliothèque écrivent leurs textes en "
                    "anglais, chacun marqué par <code>self.tr()</code> (notion 2.3) : une traduction "
                    "les met en français. Les panneaux du guide écrivent les leurs en français, sans "
                    "traduction, pour qu'ils se lisent sans elle. Dans cette page, Simulab reste donc "
                    "en anglais."
                    "<br><br>Le panneau ne redéfinit pas <code>icon()</code>, une méthode "
                    "redéfinissable : son onglet n'aura pas d'icône. Il garde aussi le préfixe par "
                    "défaut des fichiers, <code>balles</code>, tiré du titre court (notion 4.1)."
                ),
                run=self._identityOnly,
                codeSource=(Outline(Minimal, members=["shortTitle", "longTitle", "summary", "description"],
                                    complete=["shortTitle", "longTitle", "summary", "description"]),),
                references=[("QSimulationPanel.shortTitle", edustem_doc_url(Panel, "shortTitle"))],
            ),
            QStepWalkthrough.Step(
                title="La vue et le grisage : view(), updateSettings()",
                explanation=(
                    "La méthode <code>view()</code> rend la vue des balles, que la fenêtre confiera "
                    "au panneau de commande pour compter ses images (notion 4.1). Sa redéfinition "
                    "annonce un type plus précis que la base, <code>QBouncingBallsView</code> plutôt "
                    "que <code>QSimulationView[Any] | None</code>. Un vérificateur de types "
                    "l'accepte : une <code>QBouncingBallsView</code> est une "
                    "<code>QSimulationView</code>. La notion 4.3 s'en sert."
                    "<br><br>Le slot <code>updateSettings(runState)</code> suit la règle du grisage "
                    "(notion 4.1). Le nombre de balles réinitialise la simulation, puisque son champ "
                    "porte la métadonnée <code>reset</code> : il n'est actif qu'à l'arrêt, "
                    "<code>RunState.Stopped</code>. L'opérateur <code>is</code> compare deux membres "
                    "d'énumération. La base relie <code>runStateChanged</code> à cette méthode : c'est "
                    "un slot. La redéfinition porte donc aussi "
                    "<code>@Slot(QSimulationEngine.RunState)</code>, comme tout slot : un décorateur "
                    "ne s'hérite pas, il marque la seule méthode qu'il décore."
                ),
                run=self._settingsOnly,
                codeSource=(Outline(Minimal, members=["view", "updateSettings"], complete=["view", "updateSettings"]),),
                references=[("QSimulationPanel.updateSettings", edustem_doc_url(Panel, "updateSettings"))],
            ),
            QStepWalkthrough.Step(
                title="Ce que le panneau n'offre pas : None",
                explanation=(
                    "Les trois méthodes d'exportation rendent <code>None</code> : le panneau "
                    "minimal n'exporte ni son état, ni de graphique, ni d'image. La redéfinition reste "
                    "obligatoire, puisque ces méthodes sont abstraites ; elle tient en une ligne. Le "
                    "commentaire dit ce qui manque."
                    "<br><br>Les paramètres, eux, ne demandent rien au panneau. Leur exportation et leur "
                    "importation sont fournies par la base (notion 4.1), d'après les paramètres que "
                    "déclare la simulation. Le panneau minimal a donc déjà ses paramètres dans "
                    "Simulab : les quatre champs de <code>BouncingBallsParameters</code> (notion 2.1). "
                    "La notion 4.3 montre ce que la base en fait. Le panneau n'a pas d'options "
                    "d'affichage non plus : il garde le défaut de la base, qui n'en déclare aucune "
                    "(notion 4.3)."
                ),
                run=self._exportsOnly,
                codeSource=(Outline(Minimal, members=["exportStateTable", "exportPlotTables", "exportImages"],
                                    complete=["exportStateTable", "exportPlotTables", "exportImages"]),),
                references=[("QSimulationPanel.exportStateTable", edustem_doc_url(Panel, "exportStateTable"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier le panneau : checkPanel()",
                explanation=(
                    "La fonction <code>checkPanel(panel, changes=None, viewChanges=None)</code>, du "
                    "module <code>edustem.pyside6.simulab.widgets.panel_check</code>, est au panneau ce "
                    "que <code>checkSimulation()</code> est à la simulation (notion 1.1). Elle "
                    "appelle les méthodes du panneau comme Simulab, et rend une phrase en anglais par "
                    "règle enfreinte ; une liste vide si rien n'est détecté. Chaque phrase nomme la "
                    "méthode en cause et ce qui ne va pas : pour une description vide, "
                    "<code>description() must not be empty</code>. Elle vérifie :"
                    "<ul>"
                    "<li>les quatre textes d'identité, non vides, les trois premiers sur une ligne ;</li>"
                    "<li>le préfixe des fichiers : non vide, sans espace ni caractère qu'un nom de "
                    "fichier refuse, comme <code>/</code> ou <code>:</code> ;</li>"
                    "<li>la simulation de départ, par <code>checkSimulation()</code> ;</li>"
                    "<li>la vue, <code>None</code> ou une <code>QSimulationView</code> ;</li>"
                    "<li>chaque réglage du panneau : la règle du grisage, et d'autres règles (étape "
                    "suivante) ;</li>"
                    "<li>les infobulles (plus bas, « Les infobulles ») ;</li>"
                    "<li>chaque exportation : <code>None</code>, ou un contenu de la bonne forme. Une "
                    "table a des champs numpy d'une dimension et de même longueur ; une image n'est "
                    "pas nulle, elle a des pixels ;</li>"
                    "<li>les paramètres et leur affichage, par <code>changes</code> ;</li>"
                    "<li>les options d'affichage, par <code>viewChanges</code> (notion 4.3). Ce panneau "
                    "n'en a pas : <code>viewChanges</code> garde son défaut, <code>None</code>.</li>"
                    "</ul>"
                    "<b>L'argument changes.</b> Un dictionnaire de nouvelles valeurs, une par champ "
                    "des paramètres, sous le nom du champ, ici <code>{'count': 300}</code>. Chaque "
                    "valeur doit différer de la valeur courante, deux cents : une valeur égale ne "
                    "changerait rien. La fonction applique <code>changes</code>, puis vérifie trois "
                    "choses : les paramètres du moteur ont les nouvelles valeurs ; la boîte montre une "
                    "autre valeur qu'avant ; <code>showParameters()</code> n'a rien renvoyé au moteur. "
                    "Au début, elle appelle aussi <code>showParameters()</code> une fois de plus : une "
                    "boîte qui change alors n'était pas à jour, faute de l'appel du constructeur. La "
                    "simulation des balles a des paramètres : sans <code>changes</code>, la fonction "
                    "rapporte qu'il manque."
                    "<br><br><b>Les infobulles.</b> Une boîte numérique ou un curseur doit porter une "
                    "infobulle, qui donne son minimum et son maximum, écrits comme le widget les "
                    "écrit : une boîte sans infobulle est refusée. Les autres widgets, comme une case, "
                    "un bouton ou une étiquette, peuvent s'en passer. Toute infobulle présente doit être "
                    "en texte riche : celle du panneau, de chacun de ses widgets et de chaque élément "
                    "d'une liste déroulante. Pour une case ou un bouton, "
                    "<code>panelToolTip(titre, phrase)</code>, sans widget, l'écrit ainsi. Pour une "
                    "liste déroulante, <code>panelToolTip(titre, phrase, liste, choices=True)</code> "
                    "écrit l'infobulle de la liste, ses choix compris. Un élément de la liste peut "
                    "porter sa propre infobulle, par <code>setItemData(index, texte, "
                    "Qt.ItemDataRole.ToolTipRole)</code> de <code>QComboBox</code> : ce texte aussi "
                    "doit être riche, et <code>panelToolTip(titre, phrase)</code> l'écrit. La règle "
                    "lit aussi les widgets cachés : un widget que le panneau cache, par exemple un "
                    "réglage qui ne sert qu'à l'un des choix d'une liste, peut se montrer plus tard, "
                    "et son infobulle doit déjà être juste. Elle trouve les bornes par "
                    "<code>toolTipBounds(widget)</code>, l'autre fonction de "
                    "<code>panel_tool_tip</code>, qui rend le minimum et le maximum du widget tels que "
                    "<code>panelToolTip()</code> les écrit ; puis elle les cherche dans l'infobulle. "
                    "Une faute s'écrit, par exemple, <code>the tool tip of 'Nombre de balles' (QSpinBox) "
                    "is plain text, which Qt never wraps</code>, suivie du remède."
                    + QStepWalkthrough.DiagramMarker +
                    "À sa création, le moteur livre de lui-même l'état initial, sans être démarré "
                    "(notion 1.2). La fonction fait tourner la boucle d'événements le temps de le "
                    "recevoir, et ne démarre jamais le moteur. Elle change chaque réglage d'un cran (étape "
                    "« Les réglages »), puis remet chaque réglage et les paramètres de départ ; "
                    "mais un réglage qui réinitialise a ramené la simulation à son état initial. Une "
                    "exception levée par le panneau devient une phrase de la liste. Dans "
                    "les tests d'un panneau, on l'appelle rarement soi-même : "
                    "<code>assertFollowsContract()</code> le fait (étape « Tester le panneau »)."
                    "<br><br>La méthode <code>checkMinimalPanel()</code> de la page crée le panneau, puis le "
                    "vérifie "
                    "avant de l'ajouter à Simulab : vérifier un panneau déjà en marche effacerait ce "
                    "qu'il a simulé. Le guide le vérifie ici pour montrer la liste rendue dans la lecture : "
                    "elle est vide, et la boîte passe donc aussi la règle des infobulles. "
                    "Dans un projet, la vérification vit dans les tests du panneau (étape « Tester le "
                    "panneau ») : le programme ne l'appelle pas."
                ),
                run=self.checkMinimalPanel,
                diagram=uml_diagram("check-panel"),
                references=[("checkPanel", edustem_doc_url(Panel, checkPanel))],
            ),
            QStepWalkthrough.Step(
                title="Les réglages : les widgets reconnus et le grisage",
                explanation=(
                    "Pour vérifier ses règles, <code>checkPanel()</code> doit d'abord trouver les "
                    "réglages du panneau. Le code rappelle ce qu'elle en voit ici : la boîte du "
                    "constructeur, le slot qui appelle le moteur, puis <code>updateSettings()</code>."
                    "<br><br><b>Où elle les cherche.</b> Parmi les widgets enfants du panneau, à toute "
                    "profondeur, par <code>findChildren()</code> de Qt : qu'un attribut soit privé n'y "
                    "change rien. Elle écarte un widget caché : <code>isVisibleTo(panel)</code> doit "
                    "être vrai, c'est-à-dire que ni lui ni aucun widget entre lui et le panneau n'a été "
                    "caché par <code>hide()</code>. Le panneau, lui, n'a pas besoin d'être affiché."
                    "<br><br><b>Ce qu'elle reconnaît.</b> Quatre sortes de widgets de saisie, chacune "
                    "changée d'un cran :"
                    "<ul>"
                    "<li>une boîte numérique, <code>QSpinBox</code> ou <code>QDoubleSpinBox</code> : "
                    "un pas de plus, ou un pas de moins si la boîte est déjà à son maximum ;</li>"
                    "<li>une liste déroulante, <code>QComboBox</code>, d'au moins deux choix : le "
                    "choix suivant ;</li>"
                    "<li>un curseur, toute classe dérivée de <code>QAbstractSlider</code>, comme "
                    "<code>QSlider</code> : un pas ;</li>"
                    "<li>un bouton cochable, case à cocher ou bouton radio : l'autre état.</li>"
                    "</ul>"
                    "Un autre widget, comme un <code>QLineEdit</code> ou un widget écrit pour le "
                    "panneau, n'est pas vérifié."
                    "<br><br><b>Comment elle les classe.</b> Pendant le cran, elle note les appels du "
                    "panneau au moteur. Un réglage qui change un champ marqué <code>reset</code>, comme "
                    "<code>count</code> par <code>__applyBallCount()</code>, réinitialise ; un réglage "
                    "qui ne change que des champs sans la métadonnée s'applique en direct. Puis elle "
                    "remet le réglage. Un réglage qui n'appelle pas le moteur, comme le choix d'un "
                    "affichage, n'est pas classé."
                    "<br><br><b>Ce qu'elle vérifie.</b> Le cran d'un réglage qui change les paramètres "
                    "émet <code>parameterChanged</code>, et sa valeur est acceptée par les paramètres. "
                    "Puis vient le grisage : elle appelle <code>updateSettings()</code> avec chaque "
                    "état de marche, et lit <code>isEnabled()</code> de chaque réglage. La règle "
                    "(notion 4.1) : un réglage qui réinitialise n'est actif qu'à l'arrêt ; un réglage "
                    "en direct l'est aussi en marche ; aucun ne l'est en erreur."
                    "<br><br><b>Le nom d'un réglage.</b> Ses phrases nomment un réglage par son nom "
                    "d'objet, celui que fixe <code>setObjectName()</code> de Qt. Sans lui, elles "
                    "prennent le libellé de sa rangée de <code>QFormLayout</code> : la boîte de ce "
                    "panneau s'y nomme <code>'Nombre de balles' (QSpinBox)</code>."
                ),
                run=self._settingsCheckOnly,
                codeSource=(Outline(Minimal, members=["__init__", "__applyBallCount", "updateSettings"],
                                    complete=["__init__", "__applyBallCount", "updateSettings"]),),
                references=[("checkPanel", edustem_doc_url(Panel, checkPanel))],
            ),
            QStepWalkthrough.Step(
                title="Tester le panneau : PanelTestCase",
                explanation=(
                    "Un panneau se vérifie aussi dans ses tests, comme la simulation du trafic "
                    "(notion 3.2). Là, <code>TrafficTests</code> prenait deux soins à la main : "
                    "<code>setUpClass()</code> créait l'application Qt, et "
                    "<code>addCleanup(engine.shutdown)</code> arrêtait le moteur à la fin du test. Un "
                    "panneau demande les mêmes : il ne se crée pas sans application Qt, et son moteur "
                    "tourne dans un fil, qu'il faut arrêter."
                    "<br><br>La classe <code>PanelTestCase</code>, du paquet "
                    "<code>edustem.pyside6.simulab.widgets</code>, dérive de "
                    "<code>unittest.TestCase</code> et prend ces soins pour vous. Une classe de test qui "
                    "en dérive reçoit :"
                    "<ul>"
                    "<li>l'application Qt, créée avant le premier test de la classe si elle n'existe "
                    "pas encore. Aucune fenêtre n'apparaît pendant les tests ;</li>"
                    "<li><code>track(panel)</code>, qui retient le panneau et le rend tel quel, d'où "
                    "l'écriture <code>panel = self.track(QMinimalBallsPanel())</code>. Après chaque "
                    "test, <code>PanelTestCase</code> arrête le moteur de chaque panneau retenu, par "
                    "<code>shutdown()</code>, puis demande sa destruction, par "
                    "<code>deleteLater()</code>. L'appel se lit comme un <code>addCleanup()</code> du "
                    "panneau ;</li>"
                    "<li><code>assertFollowsContract(panel, changes=None, viewChanges=None)</code>, qui "
                    "appelle <code>checkPanel()</code> avec les mêmes arguments et fait échouer le test "
                    "si la liste rendue n'est pas vide. Le contrat d'un panneau, ce sont les règles de "
                    "sa base que vérifie <code>checkPanel()</code>. Le message d'échec commence par une "
                    "ligne comme <code>QMinimalBallsPanel breaks the contract of "
                    "QSimulationPanel:</code>, puis donne chaque phrase de <code>checkPanel()</code> "
                    "sur sa ligne, après un tiret.</li>"
                    "</ul>"
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre <code>PanelTestCase</code> en olive, sous sa base, "
                    "<code>unittest.TestCase</code>, en contour pointillé, et la classe de test du "
                    "guide, en gris, sous elle. Une flèche mène aux panneaux "
                    "retenus, zéro, un ou plusieurs : <code>track()</code> les range dans un attribut "
                    "privé, <code>__panels</code>, noté <code>- panels</code> sur la flèche. Les points de "
                    "suspension marquent un membre présenté en notion 4.3."
                    + boxHtml(
                        "<b>Bonne pratique</b> : <code>PanelTestCase</code> redéfinit "
                        "<code>setUp()</code> et <code>tearDown()</code>, que <code>unittest</code> "
                        "appelle avant et après chaque test. Si votre classe de test les redéfinit à son "
                        "tour, appelez celles de la base, par <code>super()</code> (notion 4.3).") +
                    "<b>Le test.</b> La classe <code>MinimalBallsPanelTests</code> dérive de "
                    "<code>PanelTestCase</code>. Ses méthodes s'écrivent en <i>camelCase</i>, comme "
                    "les tests de la notion 3.2 : une classe de test d'un panneau dérive d'une classe de "
                    "Simulab, et suit donc la même convention que Qt. Son test crée le panneau minimal, "
                    "le confie à <code>track()</code>, puis vérifie le contrat, avec le même "
                    "<code>changes</code> que <code>checkPanel()</code> à l'étape « Vérifier le "
                    "panneau ». Ce panneau n'est pas celui de <code>checkMinimalPanel()</code> : chaque test "
                    "crée le sien. La méthode "
                    "<code>runPanelTests()</code> lance le test comme <code>runTests()</code> à la "
                    "notion 3.2 : le constructeur d'un <code>TestCase</code> reçoit le nom du test à "
                    "lancer. Les listes <code>failures</code> et <code>errors</code> du résultat "
                    "réunissent les tests échoués, par une assertion ou par une autre exception "
                    "(notion 3.2). La méthode écrit ensuite le verdict dans la lecture."
                    "<br><br><b>Le coût d'affichage.</b> Le module <code>panel_check</code> offre une "
                    "seconde fonction, <code>checkPanelCost(panel)</code>. Elle fait tourner le moteur "
                    "du panneau pendant une seconde, hors de l'écran, et rend une liste de phrases "
                    "d'avertissement, en anglais, une par cause de coût d'affichage trouvée :"
                    "<ul>"
                    "<li>une étiquette changée à presque chaque instantané (notion 3.5) ;</li>"
                    "<li>une demande de mise en page qui remonte du panneau jusqu'à la fenêtre, comme "
                    "celle d'un <code>QLabel</code> ordinaire (notion 2.3) ;</li>"
                    "<li>un minuteur encore actif dans un onglet caché, ce qu'évite le patron "
                    "<code>showEvent()</code> et <code>hideEvent()</code> (notion 2.3).</li>"
                    "</ul>"
                    "Une liste vide dit qu'aucune de ces causes n'a été trouvée. Ce sont des "
                    "avertissements : un panneau averti reste valide pour <code>checkPanel()</code>. "
                    "La fonction demande un panneau tel qu'un test le crée : sans parent, caché, moteur "
                    "arrêté. Elle le laisse moteur arrêté, la simulation dans son état initial. Dans un "
                    "test, la méthode <code>warnAboutCost(panel)</code> de <code>PanelTestCase</code> "
                    "l'appelle, puis fait de chaque phrase un avertissement du module "
                    "<code>warnings</code> de Python : <code>unittest</code> l'affiche, sans faire "
                    "échouer le test. Elle rend aussi la liste. Le panneau minimal n'affiche aucune "
                    "mesure : la fonction n'y trouverait rien, et son test ne l'appelle pas. Un "
                    "panneau qui affiche des mesures ajoute un test qui appelle "
                    "<code>self.warnAboutCost(panel)</code>."
                    "<br><br>Hors du guide, la classe va dans un fichier "
                    "<code>test_q_minimal_balls_panel.py</code>, dans le dossier <code>tests/</code> de "
                    "votre paquet, avec son <code>__init__.py</code>, même vide (notion 2.3). Elle "
                    "importe sa base du paquet <code>widgets</code>, et le panneau, du module "
                    "<code>q_minimal_balls_panel.py</code> du paquet, par un chemin relatif (notion "
                    "2.3) :"
                    "<pre>from edustem.pyside6.simulab.widgets import PanelTestCase\n"
                    "\n"
                    "from ..q_minimal_balls_panel import QMinimalBallsPanel</pre>"
                    "Depuis le dossier qui contient <code>edustem</code> et votre paquet, nommé "
                    "<code>mon_simulab</code> par exemple, la ligne de commande lance ses tests comme "
                    "ceux de l'exemple (notion 2.3) :<br><br>"
                    "<code>python -m unittest discover -s mon_simulab -p \"test_*.py\" -t .</code>"
                ),
                run=self.runPanelTests,
                codeSource=(MinimalBallsPanelTests, self.runPanelTests),
                diagram=uml_diagram("panel-test-case"),
                references=[
                    ("PanelTestCase", edustem_doc_url(PanelTestCase)),
                    ("PanelTestCase.track", edustem_doc_url(PanelTestCase, "track")),
                    ("PanelTestCase.assertFollowsContract",
                     edustem_doc_url(PanelTestCase, "assertFollowsContract")),
                    ("unittest.TestCase.setUp", _SetUpUrl),
                    ("checkPanelCost", edustem_doc_url(Panel, checkPanelCost)),
                    ("PanelTestCase.warnAboutCost", edustem_doc_url(PanelTestCase, "warnAboutCost")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Ajouter le panneau : addSimulationPanel()",
                explanation=(
                    "La méthode <code>addPanel()</code> confie à Simulab <code>self.panel</code>, le "
                    "panneau minimal que <code>checkMinimalPanel()</code> a créé et vérifié (étape « Vérifier le "
                    "panneau : checkPanel() »). La méthode <code>addSimulationPanel(panel)</code> de la "
                    "fenêtre l'ajoute dans un nouvel onglet, à la fin. Elle appelle les méthodes du "
                    "panneau que liste la notion 4.1 (étape « Le polymorphisme ») : elle branche ses "
                    "deux signaux à la barre d'état, retient ses options d'affichage (notion 4.3), "
                    "appelle <code>updateSettings()</code>, puis crée l'onglet, son en-tête et son "
                    "entrée du menu <i>View › Simulation</i>. Le premier panneau ajouté devient le "
                    "panneau courant. Ajouter deux fois le même panneau lève <code>ValueError</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Ce qui apparaît : l'onglet <b>Balles</b> ; l'en-tête, avec le sommaire et le "
                    "bouton <i>Details…</i> ; le panneau, sa vue et sa boîte. Sous lui, le panneau de "
                    "commande est branché sur son moteur et sa vue. La barre d'état montre, à droite, le "
                    "temps simulé et le titre court. Seule, la fenêtre prendrait aussi le titre "
                    "« Simulab — Balles » ; dans la page, elle n'a pas de barre de titre."
                    "<br><br><i>Essai</i> : démarrez la simulation par <b>Start</b> ; le nombre de "
                    "balles se grise. Mettez-la en pause par <b>Pause</b> : une pause ramène le moteur "
                    "à l'état Arrêté, <code>RunState.Stopped</code> (notion 1.2), et la boîte redevient "
                    "active. Changez le nombre, puis lisez la barre d'état : la simulation revient à son "
                    "état initial, arrêtée. Ouvrez <i>Details…</i>. Dans le menu <i>File</i>, "
                    "<i>Export state</i> répond que le panneau n'exporte pas son état ; <i>Export "
                    "experiment…</i>, elle, est active : la base exporte les paramètres (notion 4.3)."
                ),
                run=self.addPanel,
                diagram=uml_diagram("simulab-panels"),
                references=[
                    ("QSimulabWindow.addSimulationPanel", edustem_doc_url(QSimulabWindow, "addSimulationPanel")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les imports et le programme de Simulab",
                explanation=(
                    "Hors du guide, une application Simulab tient en un paquet, comme celui des "
                    "balles (notion 2.3) : le panneau dans son module, "
                    "<code>q_minimal_balls_panel.py</code>, et le programme dans "
                    "<code>__main__.py</code>, que lance <code>python -m</code>."
                    "<br><br><b>Les imports du panneau.</b> Le paquet "
                    "<code>edustem.pyside6.simulab.widgets</code> réexporte "
                    "<code>QSimulationPanel</code>, comme le paquet <code>core</code> réexporte le moteur "
                    "(notion 2.3). Le module du panneau importe, à commencer par "
                    "<code>from __future__ import annotations</code> (notion 2.3, étape « Le "
                    "programme ») :" + _PanelImportsBlock +
                    "Dans votre projet, la simulation et la vue sont vos modules : importez-les par un "
                    "chemin relatif (notion 2.3). Le paquet <code>widgets</code> réexporte aussi "
                    "<code>checkPanel</code> et <code>PanelTestCase</code>, réservés aux tests (étape "
                    "« Tester le panneau : PanelTestCase »). Le module du panneau ne les importe pas."
                    "<br><br><b>Le programme.</b> La fonction <code>main()</code>, écrite pour ce "
                    "guide, lance Simulab avec le panneau minimal. Elle va dans "
                    "<code>__main__.py</code>, qui importe la fenêtre de Simulab, et le panneau par un "
                    "chemin relatif :" + _MainImportsBlock +
                    "Dans l'ordre, la fonction crée ou appelle :"
                    "<ul>"
                    "<li>l'application Qt, avant tout widget (notion 2.3) ;</li>"
                    "<li>la fenêtre, puis chaque panneau, par <code>addSimulationPanel()</code> : un "
                    "onglet par panneau, dans l'ordre des appels ;</li>"
                    "<li><code>restoreSettings()</code>, après l'ajout des panneaux et avant "
                    "<code>show()</code>. Elle rétablit la configuration de la dernière session : la "
                    "place du panneau de commande, son niveau de détail, la simulation visible, la "
                    "taille et la place de la fenêtre. Elle rend <code>True</code> si la taille et la "
                    "place ont été rétablies, <code>False</code> au premier lancement : "
                    "<code>resize()</code> donne alors une taille ;</li>"
                    "<li><code>show()</code>, puis la boucle d'événements, <code>app.exec()</code>, "
                    "dont le résultat est le code de sortie du programme.</li>"
                    "</ul>"
                    "Après un <code>restoreSettings()</code>, la fenêtre retient sa configuration à "
                    "chaque fermeture, par <code>saveSettings()</code>. Elle l'écrit dans un fichier de "
                    "réglages de l'utilisateur, qu'elle nomme elle-même : le programme n'a rien à "
                    "nommer. Sans <code>restoreSettings()</code>, elle ne retient rien."
                    "<br><br>La fenêtre arrête aussi le moteur de chaque panneau à sa fermeture : le "
                    "programme n'a rien à écrire pour cela. À la fin de <code>__main__.py</code>, le "
                    "point d'entrée appelle <code>sys.exit(main())</code>, comme celui des balles "
                    "(notion 2.3)."
                ),
                run=self._programOnly,
                codeSource=(main,),
                references=[
                    ("QSimulabWindow.restoreSettings", edustem_doc_url(QSimulabWindow, "restoreSettings")),
                    ("QSimulabWindow.saveSettings", edustem_doc_url(QSimulabWindow, "saveSettings")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : des panneaux fautifs",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Panneau » "
                    "(<code>self.variantCombo</code>), propose cinq panneaux. Chaque choix porte sa "
                    "classe, que <code>itemData(index)</code> rend : <code>QMinimalBallsPanel</code>, "
                    "puis quatre classes fautives exprès, chacune dérivée du panneau minimal et "
                    "redéfinissant une seule méthode, mal :"
                    "<ul>"
                    "<li><code>QUngreyedBallsPanel</code> : <code>updateSettings()</code> ne grise "
                    "rien ;</li>"
                    "<li><code>QUnblockedBallsPanel</code> : <code>showParameters()</code> ne bloque "
                    "pas les signaux de la boîte. Il trouve la boîte par "
                    "<code>findChild(QSpinBox)</code> de Qt, qui rend le premier widget enfant de ce "
                    "type, à toute profondeur, ou <code>None</code>. C'est un moyen d'observer un "
                    "panneau de l'extérieur, celui d'un test (notion 4.4) : le panneau fautif s'en sert "
                    "faute d'accès à l'attribut privé <code>__ballCountBox</code> du minimal. Le code "
                    "d'un panneau correct passe par ses attributs, ou par un membre protégé de sa base, "
                    "comme <code>_settingsForm()</code> ;</li>"
                    "<li><code>QTwoLineSummaryPanel</code> : <code>summary()</code> tient sur deux "
                    "lignes ;</li>"
                    "<li><code>QNullImagePanel</code> : <code>exportImages()</code> rend une "
                    "<code>QImage()</code> nulle, sans pixels.</li>"
                    "</ul>"
                    "Le slot <code>checkVariant(index)</code> crée le panneau choisi, sans l'ajouter "
                    "à Simulab, le vérifie avec le <code>changes</code> de l'étape « Vérifier le "
                    "panneau », écrit le résultat dans la lecture, puis arrête son moteur par "
                    "<code>shutdown()</code> et le détruit par <code>deleteLater()</code>. "
                    "L'attribut <code>__name__</code> d'une classe est son nom."
                    "<br><br>Avant chaque choix, prédisez la règle enfreinte, parmi celles des étapes "
                    "« Vérifier le panneau : checkPanel() » et « Les réglages : les widgets reconnus "
                    "et le grisage ». Puis choisissez le panneau, et comparez avec la lecture. Revenez "
                    "enfin au panneau minimal."
                    "<br><br><b>Corrigé de la première faute, à lire après vos essais.</b> "
                    "La faute se verrait en marche, si le panneau était dans Simulab. "
                    "La base appelle la redéfinition fautive à chaque changement d'état de marche, par "
                    "polymorphisme, et le nombre de balles resterait actif. La fonction la trouve sans "
                    "rien démarrer : elle appelle elle-même <code>updateSettings()</code> avec chaque "
                    "état de marche, puis lit <code>isEnabled()</code> de la boîte. D'où deux phrases : "
                    "en marche, <code>RunState.Running</code>, et en erreur, "
                    "<code>RunState.Error</code> (notion 4.1). Dans un test, "
                    "<code>assertFollowsContract()</code> échouerait sur ces mêmes phrases."
                ),
                run=self._exploreVariants,
                codeSource=(self.connectControls, self.checkVariant, QUngreyedBallsPanel, QUnblockedBallsPanel,
                            QTwoLineSummaryPanel, QNullImagePanel),
                references=[("checkPanel", edustem_doc_url(Panel, checkPanel))],
            ),
        ]
