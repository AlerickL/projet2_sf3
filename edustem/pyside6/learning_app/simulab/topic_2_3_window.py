"""Notion 2.3 : la fenêtre des balles et le programme, assemblés pas à pas puis lus dans l'exemple publié.

La page assemble elle-même le moteur, la vue et le panneau de commande,
fait compter les images de la vue par le panneau, puis règle le tic. Le code montré
ensuite est le source réel de `q_bouncing_balls_window.py`
(`QBouncingBallsWindow`) et de `__main__.py` (`main()`), dans l'exemple
`edustem.pyside6.simulation.examples.bouncing_balls` : la fenêtre refait
les mêmes lignes, dans le même ordre.

Étapes couvertes : récapitulatif, moteur, vue et panneau ; le compte des
images (`setView`) ; le tic (`setTickPeriod`, `periodForRate`) ; le
constructeur de la fenêtre ; un réglage depuis l'interface
(`setBallCount`, `modify(..., reset=True)`) ; `closeEvent()` ; la fenêtre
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

from typing import Final, override

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine, periodForRate
from ...simulation.core.simulation_check import check_simulation
from ...simulation.core.simulation_contract import Simulation
from ...simulation.examples.bouncing_balls import __main__ as ballsMainModule
from ...simulation.examples.bouncing_balls.__main__ import main
from ...simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsState
from ...simulation.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulation.examples.bouncing_balls.q_bouncing_balls_window import QBouncingBallsWindow
from ...simulation.widgets.q_simulation_control_panel import QSimulationControlPanel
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
    "dessin : la charge de l'interface paraît bien plus faible qu'elle n'est</td></tr>"
    "<tr><td>Tic non réglé</td><td><code>setTickPeriod(…)</code></td><td>la vitesse effective "
    "s'écarte de ×1.00, et change d'un essai à l'autre ; la vitesse (<b>Speed</b>) est grisée, et "
    "son infobulle dit « Ignored at the fastest tick »</td></tr>"
    "<tr><td>Panneau sans moteur</td><td><code>self.panel.setEngine(self.engine)</code></td><td>bandeau "
    "gris « No engine », commandes grisées : rien ne démarre le moteur, et la vue reste "
    "immobile</td></tr>"
    "<tr><td>frozen_state() sans frozen_copy()</td><td>la copie figée : la simulation devient "
    "<code>LeakyBouncingBalls</code></td><td>tout semble marcher ; seule la lecture le dit, par "
    "une phrase de <code>check_simulation()</code> pour chacun des deux tableaux</td></tr>"
    "</table>"
)


class LeakyBouncingBalls(BouncingBalls):
    """Fautive exprès : `frozen_state()` rend des copies inscriptibles.

    Les copies sont faites sans `frozen_copy()`.
    """

    @override
    def frozen_state(self) -> BouncingBallsState:
        state = super().frozen_state()
        # la faute : copy() rend une copie que l'on peut encore modifier
        return BouncingBallsState(state.positions.copy(), state.velocities.copy(),
                                  state.radius, state.box_size, state.gravity)


class QMinimalBallsWindow(QMainWindow):
    """Le minimum à recopier : une fenêtre qui réunit moteur, vue et panneau.

    Elle n'a ni menus ni barre d'état.
    """

    # La fréquence du tic, en hertz, pour le temps réel :
    # 125, soit 8 ms sans arrondi, comme l'exemple.
    TickRate: Final[float] = 125.0

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, son moteur, sa vue et son panneau, moteur à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        self.setWindowTitle("Des balles qui rebondissent")

        # 1. Le moteur : il reçoit la simulation, que plus personne n'appelle ensuite.
        self.__engine: QSimulationEngine[BouncingBalls] = QSimulationEngine(
            BouncingBalls(200), self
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

        # 4. Le rythme : le tic en temps réel ; la livraison garde son défaut, 16 ms.
        self.__engine.setTickPeriod(periodForRate(self.TickRate))

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # Le moteur s'arrête avec la fenêtre.
        self.__engine.shutdown()
        super().closeEvent(event)


# The import block of the minimal window, shown as text in the step « Le minimum à recopier ».
_MinimalImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n\n"
    "from typing import Final, override\n\n"
    "from PySide6.QtGui import QCloseEvent\n"
    "from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QWidget\n\n"
    "from edustem.pyside6.simulation.core import QSimulationEngine, periodForRate\n"
    "from edustem.pyside6.simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls\n"
    "from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView\n"
    "from edustem.pyside6.simulation.widgets import QSimulationControlPanel"
    "</pre>"
)

# The import block of an application on the engine, shown as text in the step « Le projet entier ».
_ImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n\n"
    "import sys\n"
    "from dataclasses import dataclass\n"
    "from typing import Any, Final, override\n\n"
    "import numpy as np\n"
    "from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal, Slot\n"
    "from PySide6.QtGui import (QAction, QCloseEvent, QColor, QKeySequence, QPainter, QPalette, QPen,\n"
    "                           QResizeEvent)\n"
    "from PySide6.QtWidgets import (QApplication, QHBoxLayout, QInputDialog, QLabel, QMainWindow,\n"
    "                               QMessageBox, QSizePolicy, QWidget)\n\n"
    "from edustem.pyside6.simulation.core import (QSimulationEngine, Simulation, Snapshot, check_simulation,\n"
    "                                             frozen_copy, periodForRate)\n"
    "from edustem.pyside6.simulation.widgets import QSimulationControlPanel, QSimulationView"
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
    TabToolTip = "QBouncingBallsWindow et main() : réunir moteur, vue et panneau, régler les rythmes, lancer"
    RecommendedPanelWidth = 720
    Objective = (
        "Réunir le moteur, la vue et le panneau de commande dans une fenêtre, régler ses deux rythmes, "
        "puis lancer l'application hors du guide."
    )
    KeyConcepts = [
        "<b>Compte des images</b> : la vue annonce chaque image dessinée, et le panneau, à qui on "
        "la confie, en tire la charge du dessin.",
        "<b>Tic</b> : le réveil régulier du moteur ; sa période donne le temps réel.",
        "<b>Livraison</b> : l'envoi des instantanés à l'interface ; sa période par défaut, 16 ms, "
        "suffit.",
        "<b>Réglage depuis l'interface</b> : une modification de la simulation et la "
        "réinitialisation du moteur, en une seule commande.",
        "<b>Fenêtre minimale</b> : le minimum à recopier, du moteur jusqu'à son arrêt.",
        "<b>Programme</b> : l'application Qt existe avant la fenêtre et son moteur.",
        "<b>Branchement cassé</b> : une ligne oubliée, au symptôme reconnaissable.",
    ]
    KeyApis = [
        "QSimulationControlPanel.setView", "QSimulationControlPanel.countFrame",
        "QBouncingBallsView.pixelsPerMetreChanged",
        "QSimulationEngine.setTickPeriod", "periodForRate",
        "QBouncingBallsWindow", "QBouncingBallsWindow.setBallCount", "QSimulationEngine.modify",
        "QBouncingBallsWindow.closeEvent", "QSimulationEngine.shutdown", "check_simulation",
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
            ("Tic non réglé", "noTick"), ("Panneau sans moteur", "noPanel"),
            ("frozen_state() sans frozen_copy()", "leaky"),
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
        """Crée le moteur de deux cents balles (notion 1.2)."""
        self.engine = QSimulationEngine(BouncingBalls(200), self)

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

    def paceTicks(self) -> None:
        """Donne au tic la période de cent vingt tics par seconde.

        Arrondie à 8 ms, cette période en donne environ 125.
        """
        self.engine.setTickPeriod(periodForRate(120.0))

    def _windowOnly(self) -> None:
        """Un plan et un constructeur : rien ne s'exécute."""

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
        if wiring == "leaky":
            simulation = LeakyBouncingBalls(200)
        else:
            simulation = BouncingBalls(200)
        self.readout.setText(
            f"check_simulation(simulation) -> {check_simulation(simulation)}"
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
        if wiring != "noTick":
            self.engine.setTickPeriod(periodForRate(120.0))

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
                    "dessinées par seconde, et la part de son temps passée à dessiner, qui s'ajoute "
                    "à la charge de l'interface : la part <b>Drawing</b> de la barre de charge <b>Load</b> "
                    "(bloc <code>Block.Loads</code>, "
                    "notion 1.3). Sans ce branchement, le panneau ignore le dessin : il ne voit que "
                    "le moteur."
                    "<br><br>Une vue qui ne dérive pas de <code>QSimulationView</code>, comme un "
                    "graphique d'une autre bibliothèque, se relie à la main : un signal de durée à "
                    "elle, connecté à <code>countFrame()</code>."
                    "<br><br><i>Essai</i> : Start, puis Pause. En marche, regardez la barre "
                    "<b>Load</b>, et survolez-la pour lire sa légende : sa part <b>Drawing</b> compte "
                    "maintenant le temps passé à dessiner. Le moteur n'a pas encore de rythme : un pas par tic, au rythme "
                    "de la machine (notion 1.2)."
                ),
                run=self.countFrames,
                diagram=uml_diagram("panel-view"),
                references=[
                    ("QSimulationControlPanel.setView", edustem_doc_url(Panel, "setView")),
                    ("QSimulationControlPanel.countFrame", edustem_doc_url(Panel, "countFrame")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le temps réel : setTickPeriod() et periodForRate()",
                explanation=(
                    "Le tic quitte son défaut, un pas par tic au plus vite. La fonction "
                    "<code>periodForRate(hertz)</code>, du module du moteur, convertit une "
                    "fréquence en période : <code>round(1000.0 / hertz)</code> millisecondes, 0 "
                    "pour une fréquence nulle ou négative. Pour 120 tics par seconde, elle rend "
                    "8 ms, l'arrondi de 8,33 : le tic bat en fait environ 125 fois par seconde. Le "
                    "temps simulé reste juste : à chaque tic, le moteur calcule les pas dus au "
                    "temps réel écoulé, et non un nombre fixe de pas."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre la fonction dans une boîte <code>«utility»</code>, au nom "
                    "de son module, <code>q_simulation_engine</code> : la notation des fonctions d'un "
                    "module (notion 1.1). "
                    "Le temps réel écoulé est multiplié par la vitesse (notion 1.2) : les balles "
                    "tombent maintenant comme dans la réalité. La vitesse (<b>Speed</b>) du "
                    "panneau, grisée tant que le tic n'avait pas de période, devient active."
                    "<br><br>La livraison, elle, garde sa période par défaut, 16 ms (notion 1.2) : "
                    "environ soixante instantanés par seconde, assez pour l'écran. La suivre à la "
                    "fréquence réelle de l'écran est un choix, que présente la notion 3.4."
                    "<br><br><i>Essai</i> : Start. Puis changez la vitesse dans le panneau."
                ),
                run=self.paceTicks,
                diagram=uml_diagram("period-for-rate"),
                references=[
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(QSimulationEngine, "setTickPeriod")),
                    ("periodForRate", edustem_doc_url(QSimulationEngine, periodForRate)),
                ],
            ),
            QStepWalkthrough.Step(
                title="La fenêtre : le constructeur de QBouncingBallsWindow",
                explanation=(
                    "La classe <code>QBouncingBallsWindow</code>, du module "
                    "<code>q_bouncing_balls_window.py</code>, est la fenêtre de l'exemple : une "
                    "<code>QMainWindow</code>. La page ne la construit pas : on la lance hors du "
                    "guide (étape « Lancer hors du guide »). Ses quatre constantes de classe sont "
                    "des choix de l'application : le nombre de balles de départ, "
                    "<code>InitialBallCount</code> (200), et maximal, <code>MaximumBallCount</code> "
                    "(5000) ; la fréquence du tic, <code>TickRate</code> (125 Hz, soit 8 ms sans "
                    "arrondi, la même période que <code>periodForRate(120.0)</code> dans cette "
                    "page) ; "
                    "la durée d'un "
                    "message de la barre d'état, <code>MessageDuration</code> (3000 ms). Certaines "
                    "fixent ensuite un réglage : <code>InitialBallCount</code> donne le nombre de "
                    "balles de la simulation, <code>TickRate</code> la période du tic du moteur. Un "
                    "tic fréquent calcule peu de pas à la fois : le calcul suit un rythme plus "
                    "régulier. Comme dans la vue (notion 2.2), ces constantes suivent la norme "
                    "de Qt."
                    "<br><br>Son constructeur refait les gestes de cette page, en six sections "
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
                    "<li><b>3.</b> et <b>4.</b> les actions, les menus et la barre d'état, avec "
                    "ses trois étiquettes permanentes (étape suivante) ;</li>"
                    "<li><b>5.</b> les branchements : la vue, la barre d'état, les actions, le "
                    "compte des images par <code>setView()</code>, et l'échelle de la vue vers la "
                    "barre d'état ;</li>"
                    "<li><b>6.</b> le rythme : le tic à <code>TickRate</code> ; la livraison garde "
                    "son défaut.</li>"
                    "</ul>"
                    "L'annotation de <code>self.__engine</code>, "
                    "<code>QSimulationEngine[BouncingBalls]</code>, donne le type de sa "
                    "simulation : le moteur est générique (notion 1.2). Un éditeur sait alors que "
                    "la méthode <code>modify()</code> reçoit une fonction qui reçoit une "
                    "<code>BouncingBalls</code>, et signale un nom de méthode mal écrit."
                    "<br><br>"
                    "L'appel <code>self.tr(\"…\")</code> marque chaque texte d'interface comme "
                    "traduisible. Ces textes sont en anglais, comme ceux du panneau. Dans le "
                    "texte d'une action, le caractère <code>&amp;</code> souligne la lettre qui suit : "
                    "Alt et cette lettre choisissent l'action au clavier, dans son menu."
                ),
                run=self._windowOnly,
                codeSource=(Outline(Window, members=["InitialBallCount", "MaximumBallCount", "TickRate",
                                                     "MessageDuration", "__init__"], complete=["__init__"]),),
                references=[("QBouncingBallsWindow", edustem_doc_url(Window))],
            ),
            QStepWalkthrough.Step(
                title="Un réglage depuis l'interface : setBallCount()",
                explanation=(
                    "La nouveauté de cette étape est la méthode <code>setBallCount(count)</code> : changer "
                    "un réglage de la simulation depuis l'interface. L'extrait montre aussi les "
                    "accès de la fenêtre et sa barre d'état :"
                    "<ul>"
                    "<li><code>engine()</code>, <code>view()</code> et <code>panel()</code> "
                    "rendent ses trois pièces, pour les tests et pour qui étend l'exemple ; "
                    "<code>ballCount()</code> rend le nombre de balles demandé ;</li>"
                    "<li><code>__showMeasures()</code>, branché sur la livraison, écrit dans les "
                    "deux premières étiquettes de la barre d'état le nombre de balles et "
                    "l'énergie mécanique de l'instantané (notion 2.1) ;</li>"
                    "<li><code>__showScale(pixelsPerMetre)</code>, branché sur "
                    "<code>pixelsPerMetreChanged</code> de la vue (notion 2.2), écrit l'échelle "
                    "dans la troisième : « Scale: 92 px/m » à la taille préférée de la vue. C'est "
                    "le slot <code>showScale()</code> de la notion 2.2, vers la barre d'état "
                    "plutôt que vers la lecture. Le format <code>{0:.0f}</code> écrit le nombre "
                    "sans décimale. L'échelle relie les mètres de la simulation à l'écran : la boîte "
                    "mesure 5 m de côté, une balle 5 cm de rayon.</li>"
                    "</ul>"
                    "Les autres membres, non montrés, sont du Qt ordinaire : les menus "
                    "<i>File</i>, <i>Simulation</i> et <i>Help</i>, leurs raccourcis, les slots de "
                    "leurs commandes et les messages éphémères de la barre d'état. Chaque commande "
                    "passe par un slot de la fenêtre, et non directement au moteur comme en notion "
                    "1.2 : ce slot laisse aussi un message dans la barre d'état."
                    "<br><br>La méthode <code>setBallCount()</code> change un réglage de la simulation comme "
                    "le veut la notion 1.2 : par <code>modify()</code>, jamais directement. Elle "
                    "borne d'abord la valeur, dans le fil de l'interface. Le plancher, 0, est "
                    "imposé par la simulation : la méthode <code>set_count()</code> refuse un "
                    "nombre négatif et lèverait <code>ValueError</code> dans le fil du moteur, loin "
                    "de l'appel (notion 3.6). Le plafond, <code>MaximumBallCount</code>, est un "
                    "choix de l'application, qui protège la machine d'un calcul trop lourd. "
                    "Elle envoie ensuite <code>set_count()</code> au "
                    "fil du moteur par <code>modify()</code> : la fonction capture la variable "
                    "locale <code>count</code>, que rien ne réaffecte ensuite, et jamais un widget "
                    "(notion 1.2). Avec <code>reset=True</code>, le moteur "
                    "réinitialise aussi la simulation juste après la modification, dans la même "
                    "commande : aucun pas ne s'insère entre les deux. L'horloge repart alors de "
                    "zéro avec l'état recréé, et un moteur en marche s'arrête. La notion 3.3 "
                    "détaille cette règle."
                    + QStepWalkthrough.DiagramMarker +
                    "<br><br>Le message se compose par <code>self.tr(\"… {0} …\").format(count)"
                    "</code>, et non par une f-string. Le texte à traduire garde sa marque "
                    "<code>{0}</code>, que <code>str.format()</code> remplace après la "
                    "traduction. Une f-string la remplacerait avant : le traducteur ne "
                    "retrouverait plus le texte."
                ),
                run=self._menusOnly,
                diagram=uml_diagram("engine-modify"),
                codeSource=(Outline(Window, members=[
                    "engine", "view", "panel", "ballCount", "setBallCount", "__showMeasures", "__showScale"],
                    complete=["setBallCount", "__showScale"]),),
                references=[("QBouncingBallsWindow.setBallCount", edustem_doc_url(Window, "setBallCount"))],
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
                    "toute application sur le moteur devrait avoir, en quatre sections "
                    "numérotées, puis l'arrêt :"
                    "<ul>"
                    "<li><b>1.</b> le moteur, enfant Qt de la fenêtre ;</li>"
                    "<li><b>2.</b> la vue et le panneau, côte à côte dans le widget central. La vue "
                    "prend toute la place que le panneau lui laisse : sa politique "
                    "<code>Expanding</code> (notion 2.2) et son étirement de 1, le second argument "
                    "d'<code>addWidget()</code> ;</li>"
                    "<li><b>3.</b> les branchements : la vue sur la livraison, le panneau sur les "
                    "images de la vue, par <code>setView()</code>. La vue est branchée dans le "
                    "constructeur qui crée le moteur : selon la règle du branchement (notion 1.2), "
                    "elle n'a pas besoin de <code>lastSnapshot()</code> ;</li>"
                    "<li><b>4.</b> le rythme : le tic, à la fréquence de la constante "
                    "<code>TickRate</code>, 125 Hz et non 120 : la fréquence écrite est celle que "
                    "le tic bat vraiment. Cette page garde <code>periodForRate(120.0)</code> pour "
                    "montrer l'arrondi (étape « Le temps réel : setTickPeriod() et periodForRate() ») ; "
                    "une application écrit la fréquence réelle. La "
                    "livraison garde son défaut ;</li>"
                    "<li><code>closeEvent()</code>, qui arrête le moteur avec la fenêtre.</li>"
                    "</ul>"
                    "Ce que <code>QBouncingBallsWindow</code> ajoute, et que le moteur n'exige "
                    "pas : trois autres constantes d'application ; les accès <code>engine()</code>, "
                    "<code>view()</code>, <code>panel()</code> et <code>ballCount()</code> ; le "
                    "réglage <code>setBallCount()</code> ; trois menus et leurs raccourcis ; la "
                    "barre d'état, ses trois étiquettes et ses messages ; les textes traduisibles "
                    "par <code>self.tr()</code>."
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
                    "<code>python -m edustem.pyside6.simulation.examples.bouncing_balls</code>"
                    "<br><br>Ses tests se lancent depuis le même dossier :<br><br>"
                    "<code>python -m unittest discover -s "
                    "edustem/pyside6/simulation/examples/bouncing_balls -p \"test_*.py\" "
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
                    "<br><br><b>Le bloc d'imports.</b> La bibliothèque s'importe en deux lignes. "
                    "Le paquet <code>edustem.pyside6.simulation.core</code> réexporte le contrat et le "
                    "moteur : <code>Simulation</code>, <code>Snapshot</code>, "
                    "<code>frozen_copy</code>, <code>check_simulation</code> (pour les tests), "
                    "<code>QSimulationEngine</code> et <code>periodForRate</code>. "
                    "Le paquet <code>edustem.pyside6.simulation.widgets</code> réexporte les widgets : "
                    "<code>QSimulationControlPanel</code> et <code>QSimulationView</code>. Un "
                    "module qui réexporte des noms les importe de ses propres modules, pour qu'on "
                    "les importe de lui.<br><br><b>Relatif ou absolu.</b> Entre les modules d'un même "
                    "paquet, l'exemple importe par un chemin relatif, comme <code>from "
                    ".q_bouncing_balls_view import …</code>. Un projet hors du paquet de la "
                    "bibliothèque écrit le chemin absolu, comme ici ; entre ses propres modules, "
                    "il importe par un chemin relatif, comme l'exemple. Les lignes vont en tête du "
                    "fichier, après sa docstring et "
                    "<code>from __future__ import annotations</code> (étape « Le programme »). "
                    "Chaque module n'importe que ce qu'il emploie ; le bloc réunit ici les "
                    "besoins des quatre modules de l'exemple et de ses tests, comme "
                    "<code>check_simulation</code> :" + _ImportsBlock +
                    "<b>Les plans</b> des quatre classes de l'exemple rappellent ce que "
                    "chacune fournit, et ce que fait <code>main()</code>. Rien de nouveau dans le "
                    "plan de <code>BouncingBalls</code> : le contrat de la notion 1.1, "
                    "implémenté, et un réglage de la simulation."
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
                title="À vous : des branchements cassés",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Branchement » "
                    "(<code>self.wiringCombo</code>), propose sept choix. Chaque choix porte un "
                    "nom court, que <code>currentData()</code> rend : <code>\"complete\"</code>, "
                    "<code>\"noView\"</code>, <code>\"late\"</code>, <code>\"noFrames\"</code>, "
                    "<code>\"noTick\"</code>, <code>\"noPanel\"</code> et "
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
                    "lecture. La fonction <code>check_simulation()</code> finit par un <code>reset()</code> : "
                    "la même instance passe ensuite au moteur, à son état initial. Le moteur ne "
                    "la réinitialise pas à sa construction (notion 1.1) ;</li>"
                    "<li><b>3.</b> il refait le branchement de cette page avec un moteur neuf, "
                    "sans la ligne que le choix omet.</li>"
                    "</ul>"
                    "Ce que chaque choix retire, et le symptôme à guetter :<br>" + _WiringTable +
                    "<br><br>Dans une vraie application, le branchement tardif vient d'un branchement "
                    "fait dans une autre méthode, appelée après le retour du fil de l'interface à "
                    "sa boucle d'événements : l'instantané 0 a déjà été livré, alors que rien "
                    "n'était branché."
                    "<br><br>Le dernier choix n'est pas un branchement : il compare une faute de "
                    "branchement à une faute du contrat. La classe <code>LeakyBouncingBalls</code> "
                    "est fautive exprès : elle hérite de <code>BouncingBalls</code> et redéfinit "
                    "<code>frozen_state()</code>, qui copie les tableaux par la méthode "
                    "<code>copy()</code> de numpy, sans <code>frozen_copy()</code>. Sa copie est "
                    "encore modifiable."
                    "<br><br>Pour chaque choix, regardez la vue, le moteur arrêté, puis démarrez le "
                    "moteur par le panneau (<b>Start</b>), et retrouvez le symptôme. Le dernier "
                    "ne se voit pas à l'écran : c'est la raison d'appeler "
                    "<code>check_simulation()</code> avant de confier une simulation au moteur. "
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
                    ("check_simulation", edustem_doc_url(Simulation, check_simulation)),
                    ("QTimer.singleShot", qt_doc_url("QtCore", "QTimer", "singleShot")),
                ],
            ),
        ]
