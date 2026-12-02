"""Notion 2.3 : la fenêtre des balles et le programme, assemblés pas à pas puis lus dans l'exemple publié.

La page assemble elle-même le moteur, la vue et le panneau de commande,
fait compter les images de la vue par le panneau, puis lit le tic que
proposent les balles. Le code montré
ensuite est le source réel de `q_bouncing_balls_window.py`
(`QBouncingBallsWindow`) et de `__main__.py` (`main()`), dans l'exemple
`edustem.pyside6.simulab.examples.bouncing_balls` : la fenêtre refait
les mêmes lignes, dans le même ordre.

Étapes couvertes : récapitulatif, moteur, vue et panneau ; le compte des
images (`setView`) ; le tic proposé par la simulation (`config`) ; le
constructeur de la fenêtre ; un paramètre changé depuis l'interface
(`setBallCount`, `changeParameters`) ; `closeEvent()` ; la fenêtre
minimale à recopier, et son essai dans sa propre fenêtre ; le fichier
`__main__.py` ; le lancement hors du guide ; le bloc d'imports et les
plans du projet. L'étape « À vous » refait le branchement sans l'une de ses lignes,
pour en observer le symptôme.

Code propre à la notion, au niveau du module : `LeakyBouncingBalls`, une
simulation fautive exprès, et `QMinimalBallsWindow`, la fenêtre minimale.
Le bloc d'imports d'une application paraît en texte, dans l'explication
(`_ImportsBlock`).

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` ferme les fenêtres minimales
ouvertes, débranche le panneau du moteur et de la vue, arrête et détruit les moteurs, puis remplace
la vue par une vue neuve, créée par la méthode montrée `createView()`.

Chaque étape est une méthode de `QTopicWindowTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from typing import override

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_check import checkSimulation
from ...simulab.core.simulation_contract import Simulation
from ...simulab.examples.bouncing_balls import __main__ as ballsMainModule
from ...simulab.examples.bouncing_balls.__main__ import main
from ...simulab.examples.bouncing_balls.bouncing_balls import (
    BouncingBalls, BouncingBallsParameters, BouncingBallsState,
)
from ...simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulab.examples.bouncing_balls.q_bouncing_balls_window import QBouncingBallsWindow
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ...widgets.q_measure_label import QMeasureLabel
from ..common.doc_urls import edustem_doc_url, edustem_page_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The five files of the example, in reading order: from the docstring of its __init__.py.
_FilesTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Fichier</th><th>Rôle</th><th>Notion</th></tr>"
    "<tr><td><code>bouncing_balls.py</code></td><td>la simulation, sans aucun code Qt : "
    "<code>BouncingBallsState</code> et <code>BouncingBalls</code></td><td>2.1</td></tr>"
    "<tr><td><code>q_bouncing_balls_view.py</code></td><td>la vue, qui dessine le dernier "
    "instantané reçu</td><td>2.2</td></tr>"
    "<tr><td><code>q_bouncing_balls_window.py</code></td><td>la fenêtre principale : le moteur, la "
    "vue, le panneau, les menus et la barre d'état</td><td>2.3</td></tr>"
    "<tr><td><code>__main__.py</code></td><td>le point d'entrée : l'application Qt et la "
    "fenêtre</td><td>2.3</td></tr>"
    "<tr><td><code>tests/</code></td><td>les tests : la simulation contre le contrat, puis la vue et "
    "la fenêtre</td><td>3.2, pour écrire les siens</td></tr>"
    "</table>"
)

# The wirings of the « À vous » step: what applyWiring() leaves out, and the symptom to look for.
_WiringTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Choix</th><th>Ce qui manque</th><th>Le symptôme</th></tr>"
    "<tr><td>Tout est branché</td><td>rien : la référence</td><td>en marche, la vitesse effective "
    "(<b>Effective speed</b>) reste près de ×1.00</td></tr>"
    "<tr><td>Vue non branchée</td><td><code>snapshotReady.connect(self.view.showSnapshot)</code></td>"
    "<td>la vue reste vide, même en marche ; le panneau, lui, avance : temps simulé, pas</td></tr>"
    "<tr><td>Branchement tardif</td><td>le branchement à l'heure : la vue se branche une seconde "
    "plus tard, sans <code>lastSnapshot()</code></td><td>moteur arrêté, la vue reste vide : "
    "l'instantané 0 a déjà été livré, alors que rien n'était branché ; Start ou Step la "
    "remplit</td></tr>"
    "<tr><td>Images non comptées</td><td><code>self.panel.setView(self.view)</code></td>"
    "<td>en marche, la barre de charge <b>Load</b> du panneau perd sa part <b>Drawing</b>, le "
    "dessin : il passe dans la part <b>Other</b>, le reste du travail de l'interface, et ne se "
    "distingue plus</td></tr>"
    "<tr><td>Tic au plus vite</td><td>le tic que proposent les balles : la page ajoute "
    "<code>setTickPeriod(0)</code></td><td>la vitesse effective s'écarte de ×1.00, et change d'un "
    "essai à l'autre ; la vitesse (<b>Speed</b>) est grisée, et son infobulle dit « Ignored at the "
    "fastest tick »</td></tr>"
    "<tr><td>Panneau sans moteur</td><td><code>self.panel.setEngine(self.engine)</code></td><td>bandeau "
    "gris « No engine », commandes grisées : rien ne démarre le moteur, et la vue reste "
    "immobile</td></tr>"
    "<tr><td>frozenState() sans frozenCopy()</td><td>la copie figée : la simulation devient "
    "<code>LeakyBouncingBalls</code></td><td>tout semble marcher ; seule la lecture le dit, par "
    "une phrase de <code>checkSimulation()</code> pour chacun des deux tableaux</td></tr>"
    "</table>"
)


class LeakyBouncingBalls(BouncingBalls):
    """Fautive exprès : `frozenState()` rend des copies inscriptibles.

    Les copies sont faites sans `frozenCopy()`.
    """

    @override
    def frozenState(self) -> BouncingBallsState:
        state = super().frozenState()
        # la faute : copy() rend une copie que l'on peut encore modifier
        return BouncingBallsState(state.positions.copy(), state.velocities.copy(),
                                  state.radius, state.boxSize, state.gravity)


class QMinimalBallsWindow(QMainWindow):
    """Le minimum à recopier : une fenêtre qui réunit moteur, vue et panneau.

    Elle n'a ni menus ni barre d'état.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, son moteur, sa vue et son panneau, moteur à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        self.setWindowTitle("Des balles qui rebondissent")

        # 1. Le moteur : il reçoit la simulation, que plus personne n'appelle ensuite.
        #    Il prend la configuration qu'elle propose : un tic en temps réel.
        parameters = BouncingBallsParameters(count=200)
        self.__engine: QSimulationEngine[BouncingBalls] = QSimulationEngine(
            BouncingBalls(parameters), self
        )

        # 2. La vue et le panneau, côte à côte dans le widget central.
        self.__view: QBouncingBallsView = QBouncingBallsView()
        self.__panel: QSimulationControlPanel = QSimulationControlPanel(self.__engine)
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self.__view, 1)  # étirement 1 : la vue prend la place libre
        layout.addWidget(self.__panel)  # étirement 0 : le panneau garde sa largeur
        self.setCentralWidget(central)

        # 3. Les branchements, dans le constructeur qui crée le moteur :
        #    l'instantané 0 n'est pas encore livré, et la vue le recevra
        #    (règle du branchement). Le panneau compte les images de la vue.
        self.__engine.snapshotReady.connect(self.__view.showSnapshot)
        self.__panel.setView(self.__view)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # Le moteur s'arrête avec la fenêtre.
        self.__engine.shutdown()
        super().closeEvent(event)


# The import block of the minimal window, shown as text in the step « Le minimum à recopier ».
_MinimalImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n\n"
    "from typing import override\n\n"
    "from PySide6.QtGui import QCloseEvent\n"
    "from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QWidget\n\n"
    "from edustem.pyside6.simulab.core import QSimulationEngine\n"
    "from edustem.pyside6.simulab.examples.bouncing_balls.bouncing_balls import (\n"
    "    BouncingBalls, BouncingBallsParameters)\n"
    "from edustem.pyside6.simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView\n"
    "from edustem.pyside6.simulab.widgets import QSimulationControlPanel"
    "</pre>"
)

# The import block of an application on the engine, shown as text in the step « Le projet entier ».
_ImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n\n"
    "import math\n"
    "import sys\n"
    "from dataclasses import dataclass, field\n"
    "from typing import Any, ClassVar, Final, override\n\n"
    "import numpy as np\n"
    "from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal, Slot\n"
    "from PySide6.QtGui import (QAction, QCloseEvent, QColor, QHideEvent, QKeySequence, QPainter,\n"
    "                           QPalette, QPen, QResizeEvent, QShowEvent)\n"
    "from PySide6.QtWidgets import (QApplication, QHBoxLayout, QInputDialog, QMainWindow, QMessageBox,\n"
    "                               QSizePolicy, QWidget)\n\n"
    "from edustem.pyside6.simulab.core import (EngineConfig, QSimulationEngine, Simulation, Snapshot,\n"
    "                                             checkSimulation, frozenCopy, needsReset, periodForRate)\n"
    "from edustem.pyside6.simulab.widgets import QSimulationControlPanel, QSimulationView\n"
    "from edustem.pyside6.widgets.q_measure_label import QMeasureLabel"
    "</pre>"
)


class QTopicWindowTab(QWidget):
    """Onglet de la notion 2.3 : la fenêtre des balles et le programme, assemblés puis lus.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur des balles, créé par le récapitulatif et
            remplacé par l'étape « À vous », ou None avant lui.
        view: La vue des balles, créée par `createView` ; remplacée par une
            vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        readout: La lecture sous la vue (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        openButton: Le bouton qui ouvre une fenêtre minimale, révélé par
            l'étape « Le minimum à recopier ».
        wiringCombo: La liste des branchements, chaque choix portant un nom
            court.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "La fenêtre et le programme"
    TabToolTip = "QBouncingBallsWindow et main() : réunir moteur, vue et panneau, changer un paramètre, lancer"
    RecommendedPanelWidth = 720
    Objective = (
        "Réunir le moteur, la vue et le panneau de commande dans une fenêtre, changer un paramètre "
        "depuis l'interface, puis lancer l'application hors du guide."
    )
    KeyConcepts = [
        "<b>Compte des images</b> : la vue annonce chaque image dessinée, et le panneau, à qui on "
        "la confie, en tire la charge du dessin.",
        "<b>Tic</b> : le réveil régulier du moteur ; sa période donne le temps réel. La simulation "
        "le propose, et la fenêtre peut le fixer elle-même.",
        "<b>Livraison</b> : l'envoi des instantanés à l'interface ; sa période par défaut, 16 ms, "
        "suffit.",
        "<b>Mesures sur un minuteur</b> : la barre d'état lit le dernier instantané cinq fois par "
        "seconde, fenêtre visible, et l'écrit dans des étiquettes de taille fixe ; la vue seule "
        "suit chaque "
        "livraison.",
        "<b>Paramètre changé depuis l'interface</b> : le moteur change les paramètres lui-même, "
        "et réinitialise la simulation si le champ changé recrée l'état.",
        "<b>Fenêtre minimale</b> : le minimum à recopier, du moteur jusqu'à son arrêt.",
        "<b>Programme</b> : l'application Qt existe avant la fenêtre et son moteur.",
        "<b>Branchement cassé</b> : une ligne oubliée, au symptôme reconnaissable.",
    ]
    KeyApis = [
        "QSimulationControlPanel.setView", "QSimulationControlPanel.countFrame",
        "QBouncingBallsView.pixelsPerMetreChanged",
        "QSimulationEngine.config", "QSimulationEngine.setTickPeriod", "periodForRate", "QMeasureLabel",
        "QBouncingBallsWindow", "QBouncingBallsWindow.setBallCount",
        "QSimulationEngine.changeParameters",
        "QBouncingBallsWindow.closeEvent", "QSimulationEngine.shutdown", "checkSimulation",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[BouncingBalls] | None = None

        self.createView()
        self.createPanel()
        self.readout = QReadoutLabel()
        # The controls: created once, hidden, connected by the step that reveals them.
        self.controls = QControlPanel()
        self.openButton = self.controls.addButton("Ouvrir la fenêtre minimale")
        self.wiringCombo = self.controls.addComboBox("Branchement", [
            ("Tout est branché", "complete"), ("Vue non branchée", "noView"),
            ("Branchement tardif", "late"), ("Images non comptées", "noFrames"),
            ("Tic au plus vite", "fastest"), ("Panneau sans moteur", "noPanel"),
            ("frozenState() sans frozenCopy()", "leaky"),
        ])

        # Side by side, as in the window of the example: the view takes the free space.
        self.applicationRow = QHBoxLayout()
        self.applicationRow.addWidget(self.view, 1)
        self.applicationRow.addWidget(self.panel)
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.applicationRow, 1)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Ferme les fenêtres minimales, débranche le panneau, arrête et détruit les moteurs, remplace la vue."""
        self.controls.resetControls()
        for window in self.findChildren(QMinimalBallsWindow):
            window.close()
        self.panel.setEngine(None)
        self.panel.setView(None)
        shutDownEngines(self)
        self.engine = None
        oldView = self.view
        self.createView()
        self.applicationRow.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createView(self) -> None:
        """Crée la vue des balles, vide (notion 2.2)."""
        self.view = QBouncingBallsView()

    def createPanel(self) -> None:
        """Crée le panneau de commande, sans moteur : il reste inactif (notion 1.3)."""
        self.panel = QSimulationControlPanel()

    def createEngine(self) -> None:
        """Crée le moteur de deux cents balles (notions 1.2 et 2.1)."""
        parameters = BouncingBallsParameters(count=200)
        self.engine = QSimulationEngine(BouncingBalls(parameters), self)

    def connectView(self) -> None:
        """Branche la vue sur la livraison (notion 2.2).

        Lui donne ensuite l'instantané déjà livré, s'il y en a un.
        """
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        snapshot = self.engine.lastSnapshot()
        if snapshot is not None:
            self.view.showSnapshot(snapshot)

    def attachPanel(self) -> None:
        """Branche le panneau sur le moteur (notion 1.3)."""
        self.panel.setEngine(self.engine)

    def setUpEngineViewAndPanel(self) -> None:
        """Crée le moteur, puis branche la vue et le panneau."""
        self.createEngine()
        self.connectView()
        self.attachPanel()

    def countFrames(self) -> None:
        """Fait compter au panneau chaque image que la vue dessine."""
        self.panel.setView(self.view)

    def readTick(self) -> None:
        """Écrit la période du tic et la vitesse que le moteur tient des balles."""
        config = self.engine.config()
        self.readout.setText(f"config.tickPeriod -> {config.tickPeriod}\n"
                             f"config.speed -> {config.speed}")

    def _windowOnly(self) -> None:
        """Un plan et un constructeur : rien ne s'exécute."""

    def _statusBarOnly(self) -> None:
        """Un plan et quatre méthodes : rien ne s'exécute."""

    def _menusOnly(self) -> None:
        """Un plan et une méthode : rien ne s'exécute."""

    def _closeEventOnly(self) -> None:
        """Une redéfinition : rien ne s'exécute."""

    def connectOpenButton(self) -> None:
        """Relie le bouton au slot qui ouvre une fenêtre minimale."""
        self.openButton.clicked.connect(self.openMinimalWindow)

    @Slot()
    def openMinimalWindow(self) -> None:
        """Ouvre une fenêtre minimale, à part ; Qt la détruit à sa fermeture."""
        window = QMinimalBallsWindow(self)
        window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        window.resize(900, 560)
        window.show()

    def _offerMinimalWindow(self) -> None:
        """Connecte le bouton, puis le révèle."""
        self.connectOpenButton()
        self.controls.reveal(self.openButton)

    def _mainOnly(self) -> None:
        """Un fichier : rien ne s'exécute."""

    def _launchOnly(self) -> None:
        """Des commandes à taper hors du guide : rien ne s'exécute."""

    def _projectOnly(self) -> None:
        """Quatre plans et une fonction : rien ne s'exécute."""

    def connectControls(self) -> None:
        """Relie la liste des branchements au slot qui refait le branchement choisi."""
        self.wiringCombo.currentIndexChanged.connect(self.applyWiring)

    @Slot(int)
    def applyWiring(self, index: int) -> None:
        """Défait le branchement de la page, puis le refait sans une ligne.

        Le choix d'indice *index* dit quelle ligne du branchement omettre.
        """
        wiring = self.wiringCombo.itemData(index)

        # 1. Défaire : débrancher le panneau, arrêter puis détruire le moteur,
        #    remplacer la vue.
        self.panel.setEngine(None)
        self.panel.setView(None)
        self.engine.shutdown()
        self.engine.deleteLater()
        oldView = self.view
        self.createView()
        self.applicationRow.replaceWidget(oldView, self.view)
        oldView.deleteLater()

        # 2. La simulation, vérifiée avant d'être confiée au moteur.
        parameters = BouncingBallsParameters(count=200)
        if wiring == "leaky":
            simulation = LeakyBouncingBalls(parameters)
        else:
            simulation = BouncingBalls(parameters)
        self.readout.setText(
            f"checkSimulation(simulation) -> {checkSimulation(simulation)}"
        )

        # 3. Refaire, sans la ligne que le choix omet.
        self.engine = QSimulationEngine(simulation, self)
        if wiring == "late":
            # la faute : la vue se branche une seconde plus tard,
            # sans lire lastSnapshot()
            engine, view = self.engine, self.view
            QTimer.singleShot(
                1000, engine, lambda: engine.snapshotReady.connect(view.showSnapshot)
            )
        elif wiring != "noView":
            self.engine.snapshotReady.connect(self.view.showSnapshot)
        if wiring != "noPanel":
            self.panel.setEngine(self.engine)
        if wiring != "noFrames":
            self.panel.setView(self.view)
        if wiring == "fastest":
            # la faute : le tic que proposent les balles est remplacé
            # par un pas par tic, au plus vite
            self.engine.setTickPeriod(0)

    def _exploreWiring(self) -> None:
        """Connecte la liste, puis la révèle."""
        self.connectControls()
        self.controls.reveal(self.wiringCombo)

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Window = QBouncingBallsWindow
        Panel = QSimulationControlPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : moteur, vue et panneau",
                explanation=(
                    "Rien de nouveau : les trois pièces, créées et branchées comme dans les "
                    "notions précédentes."
                    "<ul>"
                    "<li>La vue, créée avec la page par <code>createView()</code>, et le panneau "
                    "de commande, par <code>createPanel()</code>, sans moteur (notions 2.2 et "
                    "1.3) ;</li>"
                    "<li>le moteur, sur deux cents balles (notion 1.2) ;</li>"
                    "<li>la vue, branchée sur la livraison selon la règle du branchement (notion "
                    "1.2) ;</li>"
                    "<li>le panneau, branché sur le moteur (notion 1.3).</li>"
                    "</ul>"
                    "Comme dans la fenêtre de l'exemple, la vue et le panneau sont côte à côte : "
                    "la vue prend la place libre, le panneau garde sa largeur. Le moteur est "
                    "arrêté. Ce guide, l'application que vous lisez, met le moteur en pause quand "
                    "on quitte cette notion, et le relance au retour s'il tournait."
                ),
                run=self.setUpEngineViewAndPanel,
                codeSource=(self.createView, self.createPanel, self.createEngine, self.connectView,
                            self.attachPanel, self.setUpEngineViewAndPanel),
                references=[("QSimulationControlPanel.setEngine", edustem_doc_url(Panel, "setEngine"))],
            ),
            QStepWalkthrough.Step(
                title="Compter les images : setView()",
                explanation=(
                    "La vue émet <code>framePainted(seconds)</code> après chaque image, avec la "
                    "durée de son dessin (notion 2.2). La méthode <code>setView(view)</code> du "
                    "panneau fait compter ces images : elle relie ce signal de la vue au slot "
                    "<code>countFrame(seconds)</code> du panneau, et défait le lien d'une vue "
                    "précédente. Le panneau ne possède pas la vue. Son contraire est "
                    "<code>setView(None)</code> : le panneau ne compte plus aucune image. Le "
                    "diagramme le montre par une association, comme celle du moteur vers "
                    "l'instantané (notion 1.2) : le panneau garde la vue dans un attribut privé, "
                    "<code>- view</code>, et en a <code>0..1</code>, aucune ou une."
                    + QStepWalkthrough.DiagramMarker +
                    "Le panneau tire des images deux mesures du fil de l'interface : les images "
                    "dessinées par seconde, et la part de son temps passée à dessiner : la part "
                    "<b>Drawing</b> de la barre de charge <b>Load</b> "
                    "(bloc <code>Block.Loads</code>, "
                    "notion 1.3). Sans ce branchement, le panneau ne distingue pas le dessin : il le "
                    "compte avec le reste du travail de l'interface, dans la part <b>Other</b>."
                    "<br><br>Une vue qui ne dérive pas de <code>QSimulationView</code>, comme un "
                    "graphique d'une autre bibliothèque, se relie à la main : un signal de durée à "
                    "elle, connecté à <code>countFrame()</code>."
                    "<br><br><i>Essai</i> : Start, puis Pause. En marche, regardez la barre "
                    "<b>Load</b>, et survolez-la pour lire sa légende : sa part <b>Drawing</b> compte "
                    "maintenant le temps passé à dessiner, que la part <b>Other</b> comptait "
                    "jusque-là."
                ),
                run=self.countFrames,
                diagram=uml_diagram("panel-view"),
                references=[
                    ("QSimulationControlPanel.setView", edustem_doc_url(Panel, "setView")),
                    ("QSimulationControlPanel.countFrame", edustem_doc_url(Panel, "countFrame")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le temps réel : le tic que propose la simulation",
                explanation=(
                    "Le moteur bat déjà en temps réel : à sa construction, il a pris pour défaut la "
                    "configuration que proposent les balles, par leur méthode "
                    "<code>engineConfig()</code> (notion 2.1). La méthode <code>config()</code> du "
                    "moteur (notion 1.2) le montre : un tic de 8 ms, la période de 125 Hz, et la "
                    "vitesse ×1. À chaque tic, le moteur calcule les pas dus au temps réel écoulé, "
                    "multiplié par la vitesse : les balles tombent comme dans la réalité. La vitesse "
                    "(<b>Speed</b>) du panneau est active, puisque le tic a une période."
                    "<br><br>Une application peut fixer le tic elle-même, par "
                    "<code>setTickPeriod()</code> (notion 1.2), avec la fonction "
                    "<code>periodForRate(hertz)</code> du module du contrat (notion 2.1). Elle rend "
                    "<code>round(1000.0 / hertz)</code> millisecondes, 0 pour une fréquence nulle ou "
                    "négative. L'arrondi compte : pour 120 tics par seconde, elle rend 8 ms, "
                    "l'arrondi de 8,33, et le tic bat en fait environ 125 fois par seconde. Le temps "
                    "simulé reste juste, car chaque tic calcule les pas dus au temps écoulé, et non "
                    "un nombre fixe de pas. La fenêtre de l'exemple, elle, ne règle pas le tic : "
                    "elle garde celui que proposent les balles, comme cette page."
                    "<br><br>La livraison, elle, garde sa période par défaut, 16 ms (notion 1.2) : "
                    "environ soixante instantanés par seconde, assez pour l'écran. La suivre à la "
                    "fréquence réelle de l'écran est un choix, que présente la notion 3.4."
                    "<br><br><i>Essai</i> : Start. Puis changez la vitesse dans le panneau."
                ),
                run=self.readTick,
                references=[
                    ("QSimulationEngine.config", edustem_doc_url(QSimulationEngine, "config")),
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(QSimulationEngine, "setTickPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La fenêtre : le constructeur de QBouncingBallsWindow",
                explanation=(
                    "La classe <code>QBouncingBallsWindow</code>, du module "
                    "<code>q_bouncing_balls_window.py</code>, est la fenêtre de l'exemple : une "
                    "<code>QMainWindow</code>. La page ne la construit pas : on la lance hors du "
                    "guide (étape « Lancer hors du guide »). Ses constantes de classe : le nombre de "
                    "balles de départ, <code>InitialBallCount</code> (200), un choix de "
                    "l'application ; le nombre maximal, <code>MaximumBallCount</code>, qui reprend "
                    "<code>BouncingBallsParameters.MaxCount</code>, 5000, la borne du champ "
                    "<code>count</code> (notion 2.1) ; la durée d'un "
                    "message de la barre d'état, <code>MessageDuration</code> (3000 ms) ; la "
                    "période de lecture des mesures, <code>MeasurePeriod</code> (200 ms, étape "
                    "suivante). Comme dans la vue (notion 2.2), ces constantes suivent la norme "
                    "de Qt."
                    "<br><br>Son constructeur refait les gestes de cette page, en sections "
                    "numérotées :"
                    "<ul>"
                    "<li><b>1.</b> le moteur, sur une simulation qu'on n'appelle plus ensuite ; "
                    "la fenêtre est son parent Qt ;</li>"
                    "<li><b>2.</b> la vue et le panneau, côte à côte dans le "
                    "<code>QHBoxLayout</code> du widget central. Une <code>QMainWindow</code> ne "
                    "reçoit qu'un widget central (<code>setCentralWidget()</code>) : un "
                    "<code>QWidget</code> ordinaire porte le layout des deux. Le moteur est "
                    "passé au constructeur du panneau, la forme courte de "
                    "<code>setEngine()</code> (notion 1.3) ;</li>"
                    "<li><b>3.</b> et <b>4.</b> les actions, les menus et la barre d'état : ses trois "
                    "étiquettes permanentes, des <code>QMeasureLabel</code> de taille fixe, et le "
                    "minuteur qui lit les mesures (étape suivante) ;</li>"
                    "<li><b>5.</b> les branchements : la vue, les actions, le compte des images par "
                    "<code>setView()</code>, et l'échelle de la vue vers la barre d'état.</li>"
                    "</ul>"
                    "Il ne règle pas le moteur : le moteur garde la configuration que proposent les "
                    "balles, un tic de 8 ms, et la livraison son défaut (étape « Le temps réel »). "
                    "L'annotation de <code>self.__engine</code>, "
                    "<code>QSimulationEngine[BouncingBalls]</code>, donne le type de sa "
                    "simulation : le moteur est générique (notion 1.2). Un éditeur sait alors que "
                    "la méthode <code>modify()</code> (notion 1.2) reçoit une fonction qui reçoit une "
                    "<code>BouncingBalls</code>, et signale un nom de méthode mal écrit."
                    "<br><br>"
                    "L'appel <code>self.tr(\"…\")</code> marque chaque texte d'interface comme "
                    "traduisible. Ces textes sont en anglais, comme ceux du panneau. Dans le "
                    "texte d'une action, le caractère <code>&amp;</code> souligne la lettre qui suit : "
                    "Alt et cette lettre choisissent l'action au clavier, dans son menu."
                ),
                run=self._windowOnly,
                codeSource=(Outline(Window, members=["InitialBallCount", "MaximumBallCount",
                                                     "MessageDuration", "MeasurePeriod", "__init__"],
                                    complete=["__init__"]),),
                references=[("QBouncingBallsWindow", edustem_doc_url(Window))],
            ),
            QStepWalkthrough.Step(
                title="La barre d'état : des mesures lues sur un minuteur",
                explanation=(
                    "La barre d'état garde trois étiquettes permanentes, ajoutées par sa méthode "
                    "<code>addPermanentWidget()</code> (section 4 du constructeur) : le nombre de "
                    "balles et l'énergie mécanique, lus dans le dernier instantané, puis l'échelle "
                    "de la vue."
                    "<br><br><b>Une étiquette de taille fixe.</b> Chaque étiquette est un "
                    "<code>QMeasureLabel</code>, une classe d'edustem, la bibliothèque du moteur, "
                    "rangée dans le module <code>edustem.pyside6.widgets.q_measure_label</code>. "
                    "C'est un <code>QLabel</code> dont la taille est fixe dans les deux sens. Son "
                    "constructeur reçoit un gabarit, le plus long texte attendu : ici "
                    "<code>self.tr(\"Balls: {0}\").format(self.MaximumBallCount)</code>, soit "
                    "« Balls: 5000 ». L'étiquette prend la taille qu'aurait un <code>QLabel</code> "
                    "qui afficherait ce gabarit, mais reste vide jusqu'au premier texte qu'on lui "
                    "donne. Sa méthode <code>setText(text)</code> change le "
                    "texte, comme celle d'un <code>QLabel</code>, sans jamais changer sa taille ; un "
                    "texte plus long que le gabarit est coupé par trois points. Un "
                    "<code>QLabel</code> ordinaire, lui, prend la taille de son texte : chaque "
                    "nouveau texte demande une nouvelle mise en page de la fenêtre. Répété à chaque "
                    "instantané, ce travail coûte cher ; la notion 3.5 le mesure."
                    "<br><br><b>Un minuteur.</b> Les mesures ne suivent pas la livraison. Le "
                    "minuteur <code>self.__measureTimer</code>, un <code>QTimer</code> enfant de la "
                    "fenêtre, émet son signal <code>timeout</code> toutes les "
                    "<code>MeasurePeriod</code> millisecondes, cinq fois par seconde. Le slot "
                    "<code>__showMeasures()</code>, sans argument, y est branché. Son corps fait "
                    "quatre gestes :"
                    "<ul>"
                    "<li><code>snapshot = self.__engine.lastSnapshot()</code>, le dernier instantané "
                    "(notion 1.2) ; s'il vaut <code>None</code>, avant la première livraison, le slot "
                    "s'arrête là ;</li>"
                    "<li><code>state = snapshot.state</code>, son état figé. Le paramètre de type du "
                    "moteur est la classe de la simulation, et non son état (étape précédente) : "
                    "l'instantané ne garde donc pas le type de l'état. La méthode "
                    "<code>lastSnapshot()</code> rend un instantané dont l'état est de type "
                    "quelconque. L'appel <code>isinstance(state, BouncingBallsState)</code> arrête le slot si "
                    "l'état n'est pas celui des balles. Ce moteur exécute une "
                    "<code>BouncingBalls</code> : ce second <code>return</code> n'arrive jamais "
                    "dans cette fenêtre. Le test sert au vérificateur de types (notion 1.1) : il lui "
                    "dit que, dans les lignes suivantes, <code>state</code> est un "
                    "<code>BouncingBallsState</code> ;</li>"
                    "<li>le nombre de balles, <code>state.count</code>, écrit par <code>setText()</code> "
                    "dans <code>self.__ballCountLabel</code>, au format "
                    "<code>self.tr(\"Balls: {0}\")</code> ;</li>"
                    "<li>l'énergie, <code>energy = state.mechanicalEnergy()</code> (notion 2.1), "
                    "écrite de même dans <code>self.__energyLabel</code>, au format "
                    "<code>self.tr(\"Energy: {0:.2f} J\")</code>. Elle est calculée ici, dans le fil "
                    "de l'interface, et non dans <code>frozenState()</code>, qui reste une simple "
                    "copie (notion 1.1) : le pas du moteur ne paie que la copie, et l'interface ne "
                    "calcule l'énergie qu'à la cadence du minuteur, cinq fois par seconde.</li>"
                    "</ul>La vue, elle, suit chaque "
                    "instantané, puisqu'elle montre le mouvement. Une mesure n'a pas besoin de cette "
                    "cadence : l'œil ne lit pas un nombre qui change soixante fois par seconde."
                    "<br><br><b>Visible seulement.</b> Qt appelle <code>showEvent(event)</code> "
                    "quand la fenêtre est montrée, et <code>hideEvent(event)</code> quand elle est "
                    "cachée ; l'événement reçu est un <code>QShowEvent</code> ou un "
                    "<code>QHideEvent</code>. Les deux redéfinitions démarrent et arrêtent le "
                    "minuteur, par <code>start()</code> et <code>stop()</code> : comme "
                    "<code>hideEvent()</code> l'arrête, une fenêtre cachée ne lit rien. Elles "
                    "appellent aussi "
                    "la méthode qu'elles redéfinissent, par <code>super()</code>. L'ordre est en "
                    "miroir : <code>super()</code> puis <code>start()</code> dans "
                    "<code>showEvent()</code>, <code>stop()</code> puis <code>super()</code> dans "
                    "<code>hideEvent()</code>. C'est l'usage : ce qu'on ajoute vient après la base, "
                    "et se défait avant elle. Ici, l'ordre ne change rien : <code>start()</code> ne "
                    "lit rien tout de suite, la première lecture vient une période plus tard. "
                    "Le minuteur ne suit pas la marche du moteur : "
                    "moteur arrêté, un pas ou une réinitialisation livrent encore un instantané, que "
                    "les étiquettes doivent montrer. Entre deux livraisons, le texte reste le même, "
                    "et <code>setText()</code> d'un texte inchangé ne fait rien."
                    "<br><br><b>L'échelle.</b> Elle n'a pas besoin du minuteur : elle ne change "
                    "qu'avec la taille de la vue. Le slot <code>__showScale(pixelsPerMetre)</code>, "
                    "branché sur <code>pixelsPerMetreChanged</code> de la vue (notion 2.2), l'écrit "
                    "dans la troisième étiquette : « Scale: 92 px/m » à la taille préférée de la "
                    "vue. C'est le slot <code>showScale()</code> de la notion 2.2, vers la barre "
                    "d'état plutôt que vers la lecture. Le format <code>{0:.0f}</code> écrit le "
                    "nombre sans décimale. L'échelle relie les mètres de la simulation à l'écran : "
                    "la boîte mesure 5 m de côté, une balle 5 cm de rayon."
                ),
                run=self._statusBarOnly,
                codeSource=(Outline(Window, members=["MeasurePeriod", "showEvent", "hideEvent", "__showMeasures",
                                                     "__showScale"],
                                    complete=["showEvent", "hideEvent", "__showMeasures", "__showScale"]),),
                references=[
                    ("QMeasureLabel", edustem_doc_url(QMeasureLabel)),
                    ("QTimer", qt_doc_url("QtCore", "QTimer")),
                    ("QWidget.showEvent", qt_doc_url("QtWidgets", "QWidget", "showEvent")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Changer un paramètre : changeParameters()",
                explanation=(
                    "La nouveauté de cette étape est la méthode <code>changeParameters()</code> du moteur, que "
                    "la méthode <code>setBallCount(count)</code> de la fenêtre appelle : changer "
                    "un paramètre de la simulation depuis l'interface. L'extrait montre aussi les "
                    "accès de la fenêtre : <code>engine()</code>, <code>view()</code> et "
                    "<code>panel()</code> rendent ses trois pièces, pour les tests et pour qui "
                    "étend l'exemple ; <code>ballCount()</code> rend le nombre de balles demandé."
                    "<br><br>Les autres membres, non montrés, sont du Qt ordinaire : les menus "
                    "<i>File</i>, <i>Simulation</i> et <i>Help</i>, leurs raccourcis, les slots de "
                    "leurs commandes et les messages éphémères de la barre d'état. Chaque commande "
                    "passe par un slot de la fenêtre, et non directement au moteur comme en notion "
                    "1.2 : ce slot laisse aussi un message dans la barre d'état."
                    "<br><br>La simulation n'a aucune méthode pour changer ses paramètres : seul le "
                    "moteur les change (notion 2.1). La méthode <code>setBallCount()</code> les lui "
                    "demande par <code>changeParameters()</code>, une méthode du moteur qui reçoit un "
                    "argument nommé par champ changé, ici <code>count=count</code>. Le moteur "
                    "construit les nouveaux paramètres à partir des siens, les champs non nommés "
                    "gardés, comme <code>replace()</code> (notion 1.2). La validation se fait "
                    "pendant l'appel, dans le fil de l'interface : une valeur refusée par "
                    "<code>__post_init__()</code> (notion 2.1) lève <code>ValueError</code> tout de "
                    "suite, et rien ne change. Sinon, le moteur envoie les nouveaux paramètres à son "
                    "fil, qui les applique entre deux tics."
                    "<br><br>La méthode borne d'abord la valeur, dans le fil de l'interface, pour "
                    "ne jamais provoquer ce refus : entre 0 et <code>MaximumBallCount</code>, qui "
                    "reprend <code>BouncingBallsParameters.MaxCount</code>. C'est le domaine du champ "
                    "<code>count</code> (notion 2.1)."
                    "<br><br>Le champ <code>count</code> porte la métadonnée <code>reset</code> "
                    "(notion 2.1) : le moteur réinitialise donc la simulation, horloge comprise. "
                    "L'état est recréé avec le nouveau nombre de balles, et un moteur en marche "
                    "s'arrête. Un champ en direct, lui, s'appliquerait au pas suivant, sans "
                    "réinitialiser. La notion 3.3 détaille ces règles."
                    "<br><br>Le message de la barre d'état dit ce qui s'est passé. La méthode garde "
                    "les paramètres d'avant, <code>old</code>, et les compare aux nouveaux par "
                    "<code>needsReset()</code>, une fonction du module du contrat (notion 2.1) : elle "
                    "rend <code>True</code> si un champ marqué <code>reset</code> a changé. Si le "
                    "nombre a changé et que le moteur n'est pas en Erreur "
                    "(<code>RunState.Error</code>, notion 1.2), le message dit « Simulation "
                    "restarted with … balls. ». Sinon, rien n'a été réinitialisé : le même nombre, "
                    "ou un moteur en Erreur, qui retient les paramètres sans réinitialiser (notion "
                    "3.6). Le message dit alors « Ball count set to …. »."
                    "<br><br>Le message se compose par <code>self.tr(\"… {0} …\").format(count)"
                    "</code>, et non par une f-string. Le texte à traduire garde sa marque "
                    "<code>{0}</code>, que <code>str.format()</code> remplace après la "
                    "traduction. Une f-string la remplacerait avant : le traducteur ne "
                    "retrouverait plus le texte."
                ),
                run=self._menusOnly,
                diagram=uml_diagram("engine-parameters"),
                codeSource=(Outline(Window, members=["engine", "view", "panel", "ballCount", "setBallCount"],
                                    complete=["setBallCount"]),),
                references=[
                    ("QBouncingBallsWindow.setBallCount", edustem_doc_url(Window, "setBallCount")),
                    ("QSimulationEngine.changeParameters",
                     edustem_doc_url(QSimulationEngine, "changeParameters")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Fermer : closeEvent()",
                explanation=(
                    "Qt appelle <code>closeEvent(event)</code> quand la fenêtre se ferme : par sa "
                    "case de fermeture, ou par <i>File</i>, <i>Quit</i>. La fenêtre y arrête son "
                    "moteur par <code>shutdown()</code>, qui arrête le moteur et attend la fin de "
                    "son fil (notion 1.2). Un tic en cours s'arrête à la fin de son pas en cours, "
                    "sans faire les pas suivants. Elle appelle ensuite la méthode "
                    "qu'elle redéfinit, par <code>super()</code>, qui accepte la fermeture."
                    "<br><br>Le commentaire le dit : le moteur s'arrêterait aussi de lui-même à "
                    "la sortie de l'application. L'arrêt écrit ici le rend explicite. Quand "
                    "l'arrêt automatique suffit : notion 3.7."
                ),
                run=self._closeEventOnly,
                codeSource=(Window.closeEvent,),
                references=[
                    ("QBouncingBallsWindow.closeEvent", edustem_doc_url(Window, "closeEvent")),
                    ("QSimulationEngine.shutdown", edustem_doc_url(QSimulationEngine, "shutdown")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le minimum à recopier : une fenêtre sans menus",
                explanation=(
                    "La classe <code>QMinimalBallsWindow</code> est la fenêtre de l'exemple réduite "
                    "au minimum. Elle a été écrite pour ce guide, dans le module de cette notion, "
                    "pour être recopiée : ses commentaires sont en français. Elle garde ce que "
                    "toute application sur le moteur devrait avoir, en trois sections "
                    "numérotées, puis l'arrêt :"
                    "<ul>"
                    "<li><b>1.</b> le moteur, enfant Qt de la fenêtre, sur deux cents balles. Il "
                    "prend la configuration que proposent les balles : un tic en temps réel, et la "
                    "livraison à son défaut. La fenêtre n'a donc rien à régler ;</li>"
                    "<li><b>2.</b> la vue et le panneau, côte à côte dans le widget central. La vue "
                    "prend toute la place que le panneau lui laisse : sa politique "
                    "<code>Expanding</code> (notion 2.2) et son étirement de 1, le second argument "
                    "d'<code>addWidget()</code> ;</li>"
                    "<li><b>3.</b> les branchements : la vue sur la livraison, le panneau sur les "
                    "images de la vue, par <code>setView()</code>. La vue est branchée dans le "
                    "constructeur qui crée le moteur : selon la règle du branchement (notion 1.2), "
                    "elle n'a pas besoin de <code>lastSnapshot()</code> ;</li>"
                    "<li><code>closeEvent()</code>, qui arrête le moteur avec la fenêtre.</li>"
                    "</ul>"
                    "Ce que <code>QBouncingBallsWindow</code> ajoute, et que le moteur n'exige "
                    "pas : quatre constantes d'application ; les "
                    "accès <code>engine()</code>, <code>view()</code>, <code>panel()</code> et "
                    "<code>ballCount()</code> ; le changement de paramètre "
                    "<code>setBallCount()</code> ; trois menus et leurs raccourcis ; la "
                    "barre d'état, ses trois étiquettes, le minuteur qui les lit, avec "
                    "<code>showEvent()</code> et <code>hideEvent()</code>, et ses messages ; les "
                    "textes traduisibles par <code>self.tr()</code>. Pour afficher une mesure dans "
                    "votre fenêtre, ajoutez le patron de l'étape « La barre d'état : des mesures "
                    "lues sur un minuteur » : un <code>QMeasureLabel</code>, un minuteur qui lit "
                    "<code>lastSnapshot()</code>, <code>showEvent()</code> et "
                    "<code>hideEvent()</code>."
                    "<br><br><b>Les imports</b> de la fenêtre minimale, dans un module de votre "
                    "projet qui se sert de la simulation et de la vue de l'exemple :" + _MinimalImportsBlock +
                    "Dans votre propre projet, la simulation et la vue sont vos modules : "
                    "importez-les par un chemin relatif (étape « Le projet entier »)."
                    "<br><br><i>Essai</i> : ouvrez la fenêtre minimale par le bouton « Ouvrir la "
                    "fenêtre minimale », démarrez-la par <b>Start</b>, puis fermez-la."
                    "<br><br><i>Pour l'exemple</i> : la mise en scène de cette page, et non du "
                    "paquet des balles. Le bouton est un <code>QPushButton</code>, "
                    "<code>self.openButton</code>. La méthode <code>connectOpenButton()</code> relie son "
                    "signal <code>clicked</code> au slot <code>openMinimalWindow()</code>. La page "
                    "est le parent Qt de la fenêtre : une <code>QMainWindow</code> reste une "
                    "fenêtre à part, même avec un parent. La méthode <code>resize(900, 560)</code> "
                    "donne sa taille à la fenêtre ; la vue s'y étire, au-delà de sa taille "
                    "préférée (<code>sizeHint()</code>, notion 2.2). L'attribut "
                    "<code>WA_DeleteOnClose</code> demande "
                    "à Qt de détruire la fenêtre à sa fermeture, après <code>closeEvent()</code>, "
                    "qui arrête son moteur. Ce guide ferme aussi les fenêtres encore ouvertes à "
                    "chaque changement d'étape."
                ),
                run=self._offerMinimalWindow,
                codeSource=(QMinimalBallsWindow, self.connectOpenButton, self.openMinimalWindow),
                references=[
                    ("QMainWindow", qt_doc_url("QtWidgets", "QMainWindow")),
                    ("Qt.WidgetAttribute", qt_doc_url("QtCore", "Qt", "WidgetAttribute")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le programme : __main__.py",
                explanation=(
                    "Le fichier <code>__main__.py</code> de l'exemple, en entier. Python "
                    "l'exécute quand on lance le paquet par <code>python -m</code> (étape "
                    "suivante). Dans l'ordre :"
                    "<ul>"
                    "<li>la docstring, avec la commande de lancement ;</li>"
                    "<li>la ligne <code>from __future__ import annotations</code>, en tête de chaque "
                    "module de l'exemple, par convention ;</li>"
                    "<li>les imports : <code>sys</code>, <code>QApplication</code>, et la "
                    "fenêtre, par un chemin relatif : le point désigne le paquet même (étape "
                    "« Le projet entier ») ;</li>"
                    "<li>la fonction <code>main()</code> crée l'application Qt, puis la fenêtre, lui donne "
                    "une taille et la montre. L'appel <code>app.exec()</code> lance la boucle "
                    "d'événements jusqu'à la fermeture de la dernière fenêtre ; son résultat est "
                    "le code de sortie du programme ;</li>"
                    "<li>le point d'entrée du module, <code>if __name__ == \"__main__\":</code> : "
                    "l'appel <code>sys.exit(main())</code> rend le code de sortie au système.</li>"
                    "</ul>"
                    "L'application Qt vient en premier, pour deux raisons. Qt refuse de créer un "
                    "widget tant qu'elle n'existe pas : le programme s'arrête sur une erreur. Et "
                    "le moteur, à sa construction, se branche sur la sortie de l'application pour "
                    "s'arrêter de lui-même ; sans application, il ne le peut pas (notion 3.7)."
                ),
                run=self._mainOnly,
                codeSource=(ballsMainModule,),
                references=[("L'exemple des balles", edustem_page_url("bouncing_balls_example"))],
            ),
            QStepWalkthrough.Step(
                title="Lancer hors du guide",
                explanation=(
                    "L'exemple tient en sept fichiers et un dossier de tests. Le fichier "
                    "<code>__init__.py</code> fait du dossier un paquet ; sa docstring donne "
                    "l'ordre de lecture des autres :<br>" + _FilesTable +
                    "<br>Les deux fichiers qui restent servent Simulab, l'application à onglets du chapitre 4 : "
                    "<code>q_bouncing_balls_panel.py</code>, un onglet de Simulab pour les balles, que "
                    "le chapitre 4 appelle un panneau de Simulab, à ne pas confondre avec le panneau de "
                    "commande ; et <code>description.md</code>, sa description, un texte en Markdown. "
                    "L'application de l'exemple ne s'en sert pas." +
                    "<br><br><b>Lancer l'exemple.</b> Depuis le dossier qui contient le dossier "
                    "<code>edustem</code>, la racine du projet fourni :<br><br>"
                    "<code>python -m edustem.pyside6.simulab.examples.bouncing_balls</code>"
                    "<br><br>Ses tests se lancent depuis le même dossier :<br><br>"
                    "<code>python -m unittest discover -s "
                    "edustem/pyside6/simulab/examples/bouncing_balls -p \"test_*.py\" "
                    "-t .</code>"
                    "<br><br><b>Lancer votre application.</b> Placez votre paquet à côté du "
                    "dossier <code>edustem</code>, par exemple <code>mes_balles</code>, avec un "
                    "fichier <code>__init__.py</code>, même vide, et un "
                    "<code>__main__.py</code> sur le modèle de l'étape précédente :"
                    "<pre>projet/\n    edustem/\n    mes_balles/\n        __init__.py\n"
                    "        __main__.py\n        ...</pre>"
                    "Depuis le dossier <code>projet</code>, la commande <code>python -m "
                    "mes_balles</code> exécute <code>mes_balles/__main__.py</code>. Python cherche "
                    "les imports à partir du dossier courant : la ligne <code>from "
                    "edustem.pyside6…</code> y trouve la "
                    "bibliothèque, sans installation."
                ),
                run=self._launchOnly,
                codeSource=(),
                references=[("L'exemple des balles", edustem_page_url("bouncing_balls_example"))],
            ),
            QStepWalkthrough.Step(
                title="Le projet entier : imports et plans",
                explanation=(
                    "Une application sur le moteur, vue d'en haut : un bloc d'imports, quatre "
                    "classes et <code>main()</code>. Le code à recopier, lui, est celui de "
                    "l'étape « Le minimum à recopier » et de <code>__main__.py</code>."
                    "<br><br><b>Le bloc d'imports.</b> Le moteur et ses widgets s'importent en deux lignes. "
                    "Le paquet <code>edustem.pyside6.simulab.core</code> réexporte le contrat et le "
                    "moteur : <code>Simulation</code>, <code>Snapshot</code>, "
                    "<code>frozenCopy</code>, <code>checkSimulation</code> (pour les tests), "
                    "<code>EngineConfig</code>, <code>needsReset</code>, "
                    "<code>QSimulationEngine</code> et <code>periodForRate</code>. "
                    "Le paquet <code>edustem.pyside6.simulab.widgets</code> réexporte les widgets : "
                    "<code>QSimulationControlPanel</code> et <code>QSimulationView</code>. Un "
                    "module qui réexporte des noms les importe de ses propres modules, pour qu'on "
                    "les importe de lui. Une troisième ligne importe l'étiquette de la barre "
                    "d'état, <code>QMeasureLabel</code>, de son propre module : le paquet "
                    "<code>edustem.pyside6.widgets</code> ne réexporte rien."
                    "<br><br><b>Relatif ou absolu.</b> Entre les modules d'un même "
                    "paquet, l'exemple importe par un chemin relatif, comme <code>from "
                    ".q_bouncing_balls_view import …</code>. Un projet hors du paquet de la "
                    "bibliothèque écrit le chemin absolu, comme ici ; entre ses propres modules, "
                    "il importe par un chemin relatif, comme l'exemple. Les lignes vont en tête du "
                    "fichier, après sa docstring et "
                    "<code>from __future__ import annotations</code> (étape « Le programme »). "
                    "Chaque module n'importe que ce qu'il emploie ; le bloc réunit ici les "
                    "besoins des quatre modules de l'exemple et de ses tests, comme "
                    "<code>checkSimulation</code> :" + _ImportsBlock +
                    "<b>Les plans</b> des quatre classes de l'exemple rappellent ce que "
                    "chacune fournit, et ce que fait <code>main()</code>. Rien de nouveau dans le "
                    "plan de <code>BouncingBalls</code> : le contrat de la notion 1.1, "
                    "implémenté, avec ses paramètres, <code>BouncingBallsParameters</code>, et sa "
                    "configuration proposée (notion 2.1)."
                ),
                run=self._projectOnly,
                codeSource=(Outline(BouncingBallsState), Outline(BouncingBalls),
                            Outline(QBouncingBallsView), Outline(Window), main),
                references=[
                    ("Simulation", edustem_doc_url(Simulation)),
                    ("QSimulationControlPanel", edustem_doc_url(Panel)),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : des branchements cassés, et un tic forcé",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Branchement » "
                    "(<code>self.wiringCombo</code>), propose sept choix. Chaque choix porte un "
                    "nom court, que <code>currentData()</code> rend : <code>\"complete\"</code>, "
                    "<code>\"noView\"</code>, <code>\"late\"</code>, <code>\"noFrames\"</code>, "
                    "<code>\"fastest\"</code>, <code>\"noPanel\"</code> et "
                    "<code>\"leaky\"</code>. Le premier est le choix de départ, et le "
                    "branchement que la page vient de faire."
                    "<br><br>À chaque choix, la liste émet <code>currentIndexChanged(index)</code> "
                    "avec l'indice du choix. Le slot <code>applyWiring(index)</code> le reçoit, "
                    "le décorateur <code>@Slot(int)</code> en déclare le type, et la méthode "
                    "<code>itemData(index)</code> rend le nom court de ce choix, comme "
                    "<code>currentData()</code> pour le choix courant. Le slot travaille en trois "
                    "temps, que ses commentaires numérotent :"
                    "<ul>"
                    "<li><b>1.</b> il défait le branchement précédent ;</li>"
                    "<li><b>2.</b> il vérifie la simulation, et écrit le résultat dans la "
                    "lecture. La fonction <code>checkSimulation()</code> finit par un <code>reset()</code> : "
                    "la même instance passe ensuite au moteur, à son état initial. Le moteur ne "
                    "la réinitialise pas à sa construction (notion 1.1) ;</li>"
                    "<li><b>3.</b> il refait le branchement de cette page avec un moteur neuf, "
                    "sans la ligne que le choix omet. Le choix « Tic au plus vite » ajoute au "
                    "contraire une ligne : <code>setTickPeriod(0)</code> remplace le tic que "
                    "proposent les balles par un pas par tic, au plus vite (notion 1.2).</li>"
                    "</ul>"
                    "Ce que chaque choix retire, et le symptôme à guetter :<br>" + _WiringTable +
                    "<br><br>Dans une vraie application, le branchement tardif vient d'un branchement "
                    "fait dans une autre méthode, appelée après le retour du fil de l'interface à "
                    "sa boucle d'événements : l'instantané 0 a déjà été livré, alors que rien "
                    "n'était branché."
                    "<br><br>Le dernier choix n'est pas un branchement : il compare une faute de "
                    "branchement à une faute du contrat. La classe <code>LeakyBouncingBalls</code> "
                    "est fautive exprès : elle hérite de <code>BouncingBalls</code> et redéfinit "
                    "<code>frozenState()</code>, qui copie les tableaux par la méthode "
                    "<code>copy()</code> de numpy, sans <code>frozenCopy()</code>. Sa copie est "
                    "encore modifiable."
                    "<br><br>Pour chaque choix, regardez la vue, le moteur arrêté, puis démarrez le "
                    "moteur par le panneau (<b>Start</b>), et retrouvez le symptôme. Le dernier "
                    "ne se voit pas à l'écran : c'est la raison d'appeler "
                    "<code>checkSimulation()</code> avant de confier une simulation au moteur. "
                    "Puis revenez à « Tout est branché »."
                    "<br><br><i>Pour l'exemple</i> : la mise en scène de cette page, et non du "
                    "paquet des balles. Le point 1 débranche le panneau du moteur et de la vue, "
                    "arrête l'ancien moteur par <code>shutdown()</code> (étape « Fermer ») et le "
                    "détruit par <code>deleteLater()</code>, au prochain tour de la boucle "
                    "d'événements. Il crée une vue neuve, vide, par <code>createView()</code>. "
                    "L'attribut <code>self.applicationRow</code> est le <code>QHBoxLayout</code> de "
                    "la page qui range la vue et le panneau côte à côte ; sa méthode "
                    "<code>replaceWidget(ancienne, neuve)</code> y met la vue neuve à la place de "
                    "l'ancienne, et l'ancienne est détruite de même. Le branchement tardif se "
                    "simule par <code>QTimer.singleShot(1000, engine, fonction)</code> : Qt appelle "
                    "la fonction, un <code>lambda</code> qui branche la vue, une seconde plus tard, "
                    "sauf si <code>engine</code> est détruit avant. La ligne <code>engine, view = "
                    "self.engine, self.view</code> range le moteur et la vue de cet essai dans "
                    "deux variables locales, que le <code>lambda</code> capture : les attributs "
                    "changeront au choix suivant. Le <code>lambda</code> s'exécute dans le fil de "
                    "l'interface : il peut toucher la vue, ce qu'une modification ne fait jamais."
                ),
                run=self._exploreWiring,
                codeSource=(self.connectControls, self.applyWiring, LeakyBouncingBalls),
                references=[
                    ("checkSimulation", edustem_doc_url(Simulation, checkSimulation)),
                    ("QTimer.singleShot", qt_doc_url("QtCore", "QTimer", "singleShot")),
                ],
            ),
        ]
