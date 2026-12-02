"""Fenêtre principale de Simulab : les onglets des panneaux, le contrôle du moteur, les menus et la barre d'état.

`QSimulabWindow` est la fenêtre de l'application. Elle range les panneaux de
simulation (`QSimulationPanel`) dans un `QSimulationTabWidget`, branche un
seul `QSimulationControlPanel` sur le panneau courant, et porte tout ce qui
est unique : les menus, la barre d'état, les exportations. Elle ne connaît
aucune simulation particulière.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), le
mesureur de la charge du fil de l'interface (`core/q_thread_load_meter.py`), la liste
des règles du contrat (`core/simulation_check.py`), l'instantané
(`core/simulation_contract.py`), le contrôle
(`q_simulation_control_panel`), la base des panneaux (`q_simulation_panel`), les onglets
(`q_simulation_tab_widget`) et l'étiquette de taille fixe du temps simulé
(`edustem.pyside6.widgets.q_measure_label`), un widget partagé.
"""

from __future__ import annotations

import copy
import csv
import html
import json
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QT_TRANSLATE_NOOP, QByteArray, QEvent, QSettings, QStandardPaths, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import (QAction, QActionGroup, QCloseEvent, QDesktopServices, QGuiApplication, QIcon, QImage,
                           QKeySequence, QPalette)
from PySide6.QtWidgets import (QBoxLayout, QFileDialog, QLabel, QMainWindow, QMenu, QMessageBox,
                               QSizePolicy, QStackedWidget, QWidget)

from ..core.q_simulation_engine import QSimulationEngine
from ..core.q_thread_load_meter import QThreadLoadMeter
from ..core.simulation_check import SimulationRules
from ..core.simulation_contract import Snapshot
from .q_simulation_control_panel import QSimulationControlPanel
from .q_simulation_panel import QSimulationPanel
from .q_simulation_tab_widget import QSimulationTabWidget
from ...widgets.q_measure_label import QMeasureLabel


class QSimulabWindow(QMainWindow):
    """La fenêtre principale de Simulab : un onglet par panneau de simulation, un seul contrôle du moteur.

    Simulab montre plusieurs simulations, une par onglet. Chaque onglet est
    un `QSimulationPanel`, écrit pour sa simulation. La fenêtre fournit ce qui est
    commun à tous : le contrôle du moteur, les menus, la barre d'état et les
    exportations. Elle n'a ni dock ni barre d'outils. Les onglets occupent le
    widget central, leur barre toujours en haut, sous les menus. Le contrôle
    se place sur un bord de la page courante, sous la barre d'onglets : en
    bande en bas, le défaut, ou en haut, en colonne à gauche ou à droite
    (voir *L'affichage du contrôle*).

    Les panneaux s'ajoutent au démarrage, par `addSimulationPanel`, un appel
    par panneau. Sans panneau, la fenêtre s'ouvre quand même : un texte
    d'accueil remplace les onglets, le contrôle est inactif, et seules les
    commandes *Quit*, *Keyboard shortcuts* et *About Simulab* restent
    actives.

    .. rubric:: Le panneau courant

    Un seul contrôle, `controlPanel`, pilote le moteur du panneau courant.
    Quand l'onglet courant change, `QSimulationTabWidget` suspend le panneau
    quitté, puis la fenêtre branche le contrôle sur le nouveau moteur et sur
    sa vue. Elle met aussi à jour le titre, la barre d'état et les commandes.
    Le nouveau panneau ne démarre pas de lui-même. Le sous-menu
    *View › Simulation* propose une entrée cochable par panneau
    (`panelActions`), dans l'ordre des onglets. `setCurrentPanel` change le
    panneau courant par programmation.

    .. rubric:: Les commandes

    Chaque commande des menus est une `QAction` de la fenêtre, avec son
    raccourci, et agit sur le panneau courant. Chaque menu et sous-menu montre
    les infobulles de ses entrées : elles complètent le texte de l'entrée,
    sans le répéter (ce sur quoi la commande agit, où elle écrit). `action` rend celle d'une
    `Command`, `detailAction` celle d'un niveau de détail du contrôle.
    *Import experiment…* et *Export experiment…* sont grisées pour un
    panneau sans paramètres ni options d'affichage
    (`QSimulationPanel.exportParameters` et `QSimulationPanel.exportView`
    rendent ``None``). *Import experiment…* l'est aussi hors de
    `QSimulationEngine.RunState.Stopped` : un paramètre peut réinitialiser
    la simulation, ce qu'un panneau n'accepte qu'à l'arrêt. *Restore
    defaults* est grisée en marche seulement : elle finit par une
    réinitialisation, la seule sortie d'une erreur. *Open export folder*
    reste active sans panneau. *Start* devient *Pause* quand le moteur
    tourne. *Step* calcule un pas, *Tick* les pas d'un tic, comme en marche
    (`QSimulationEngine.tickOnce`) : en ralenti, un tic peut n'en calculer
    aucun. Les deux sont grisés hors de l'arrêt. Après la fin d'une
    simulation, *Start*, *Step* et *Tick* sont grisés jusqu'à la
    réinitialisation : leurs raccourcis, Espace, S et T, sont alors sans
    effet. *Help › Keyboard shortcuts* liste les raccourcis
    par thème, chaque thème sous son intertitre (`shortcutSections`).

    .. rubric:: L'affichage du contrôle

    Une seule entrée de *View*, *Control panel*, règle le contrôle, par trois
    sous-menus, une entrée cochée par sous-menu. *Position* le place sur un bord de la page courante,
    un `Qt.Edge` : en bande en bas (`Qt.Edge.BottomEdge`, le défaut) ou en
    haut, en colonne à gauche ou à droite. Son orientation suit. La barre
    d'onglets reste en haut dans tous les cas : le contrôle est le widget de
    bord des onglets (`QSimulationTabWidget.setEdgeWidget`), qui passe d'une
    page à l'autre avec l'onglet courant. Sans panneau, il reste sous le
    texte d'accueil. *Zones* choisit comment ses
    zones se démarquent, par des cadres ou par des titres
    (`QSimulationControlPanel.ZoneStyle`). *Detail* règle la
    quantité d'information. `setControlPosition` change la position par
    programmation ; `positionAction`, `zoneStyleAction` et `detailAction`
    rendent les entrées.

    .. rubric:: La configuration retenue

    `restoreSettings` rétablit la configuration de la dernière session : la
    taille et la place de la fenêtre, la position, les zones, le détail et
    l'éditeur de vitesse du contrôle, et la simulation visible. Le point
    d'entrée de l'application l'appelle après avoir ajouté les panneaux. Dès lors, la fenêtre retient sa
    configuration à la fermeture (`saveSettings`). Une fenêtre qui n'appelle
    jamais `restoreSettings`, comme celles des tests, ne touche pas aux
    réglages de l'utilisateur. Une simulation se reconnaît au nom de la
    classe de son panneau, qui ne change pas avec la langue : si elle n'existe
    plus, le premier onglet reste visible. Une valeur illisible est ignorée.
    Les réglages vivent dans un fichier INI de l'utilisateur (`_settings`).

    .. rubric:: Les exportations

    Le panneau rend le contenu, la fenêtre écrit le fichier. Les tables de
    l'état et des graphiques partent en CSV, un champ par colonne, les
    images en PNG, sans dialogue, dans `exportDirectory`. Un fichier se nomme
    ``<préfixe>_<AAAA-MM-JJ>_<HH-MM-SS>_<suffixe>.<ext>``, où le préfixe est
    celui de `QSimulationPanel.exportedFilePrefix`. Tous les fichiers d'une
    même commande portent la même heure. Une
    exportation n'écrase jamais un fichier. Si l'un des noms existe déjà,
    par deux commandes dans la même seconde, l'heure de tous les fichiers de
    la commande reçoit un compteur : ``<HH-MM-SS>_02``, puis ``_03``, et
    ainsi de suite. Un tri alphabétique garde ainsi l'ordre des fichiers.
    L'expérience, les paramètres et les options d'affichage, s'échange en
    JSON, par un dialogue de fichier qui propose un nom dans ce dossier.
    Le fichier suit le format de `QSimulationPanel.exportExperiment`, et
    `QSimulationPanel.importExperiment` le relit. Quand le panneau n'offre
    pas un contenu, un message le dit.

    *Restore defaults* remet la simulation telle qu'au départ. La commande
    passe par le contrôle, comme l'entrée *Restore defaults* de son menu :
    le moteur rétablit sa configuration et ses paramètres par défaut, puis
    réinitialise la simulation (`QSimulationEngine.restoreDefaults`). La
    fenêtre rétablit ensuite les options d'affichage du panneau, telles que
    les rendait `QSimulationPanel.exportView` à son ajout
    (`addSimulationPanel`).

    Le CSV de l'état commence par trois lignes de commentaire, le temps, le
    nombre de pas et ``dt`` du dernier instantané, puis une ligne d'en-tête
    avec les noms des champs. pandas le lit par
    ``read_csv(path, comment="#")``.

    .. rubric:: La barre d'état

    À gauche, un message temporaire, pendant `MessageTimeout` millisecondes,
    annonce chaque action : démarrage, suspension, réinitialisation,
    changement de paramètre, exportation. La réinitialisation est annoncée
    par `QSimulationEngine.simulationReset`, quelle qu'en soit la source :
    le menu, le bouton du contrôle ou un réglage du panneau qui réinitialise la
    simulation. Après le message d'un panneau, elle s'y ajoute au lieu de
    le remplacer : « Count: 4 · Simulation reset ». La fin d'une simulation
    est annoncée de même par `QSimulationEngine.simulationFinished` :
    « Simulation finished », à la place de la suspension que montre le même
    passage à l'arrêt ; après l'issue annoncée par le panneau, elle s'y
    ajoute : « Target hit · Simulation finished ». Une erreur du moteur ou d'un fichier s'y affiche en rouge,
    jusqu'à la reprise ; son texte complet est dans l'infobulle. À droite, en
    permanence, la charge du fil de l'interface en marche, le temps simulé
    du panneau courant, puis son titre court.

    Le temps simulé, « t = 12.90 s », se lit quatre fois par seconde pendant
    la marche du moteur courant, sur un minuteur, et non à chaque
    instantané. Hors de la marche, il se lit dès l'instantané reçu : après
    un pas, une pause, une réinitialisation ou la fin, il est celui de
    l'état atteint. Son étiquette, un `QMeasureLabel`, a une taille fixe,
    réglée sur le plus long temps attendu : son changement ne relance pas
    la mise en page de la fenêtre.

    La charge, « GUI 47% », est la part d'un cœur que le fil de
    l'interface a prise sur les dernières secondes, tout son travail
    compris. La fenêtre la lit deux fois par seconde au mesureur partagé du
    fil (`QThreadLoadMeter`), celui que lit aussi le contrôle, et seulement
    pendant la marche du moteur courant : hors de la marche, l'étiquette
    est vide et la fenêtre cesse de le lire : faute d'autre lecteur, le
    mesureur se met au repos 4 s plus tard. Son infobulle dit aussi la
    réactivité de l'interface. L'étiquette n'a pas de couleur : le niveau
    de la charge est celui de la barre « Load » du contrôle.

    .. rubric:: Les dialogues

    Les dialogues passent par trois fonctions protégées, qu'une classe
    dérivée redéfinit, par exemple dans un test : `_chooseFileToOpen` et
    `_chooseFileToSave` pour les fichiers d'expérience, `_showModal` pour
    les boîtes de message. `_openDirectory` ouvre le dossier d'exportation
    dans l'explorateur de fichiers.

    .. rubric:: La fermeture

    À la fermeture, la fenêtre arrête le moteur de chaque panneau, par
    `QSimulationTabWidget.shutdownAll`.

    See Also:
        `QSimulationPanel`, `QSimulationTabWidget`, `QSimulationControlPanel`,
        `QSimulationEngine`.
    """

    class Command(Enum):
        """Les commandes des menus, chacune une `QAction` de la fenêtre. Voir `action`."""

        ExportState = 0
        """*File › Export state* : l'état du dernier instantané, en CSV."""
        ExportImages = 1
        """*File › Export images* : les images du panneau, en PNG."""
        ImportParameters = 2
        """*File › Import experiment…* : une expérience, paramètres et options d'affichage, lue d'un fichier JSON."""
        ExportParameters = 3
        """*File › Export experiment…* : l'expérience courante, paramètres et options d'affichage, en JSON."""
        OpenExportDirectory = 4
        """*File › Open export folder* : le dossier d'exportation, dans l'explorateur."""
        Quit = 5
        """*File › Quit* : ferme la fenêtre."""
        CopyImage = 6
        """*Edit › Copy image* : la première image du panneau, dans le presse-papiers."""
        RestoreDefaults = 7
        """*Edit › Restore defaults* : la configuration et les paramètres par défaut, les options de départ."""
        TogglePause = 8
        """*Simulation › Start* ou *Pause* : démarre ou suspend le moteur."""
        Step = 9
        """*Simulation › Step* : un pas, moteur arrêté."""
        Reset = 10
        """*Simulation › Reset* : revient à l'état initial."""
        CheckSimulation = 11
        """*Simulation › Check simulation…* : vérifie la simulation de départ contre le contrat du moteur."""
        NextSimulation = 12
        """*View › Next simulation* : l'onglet suivant, le premier après le dernier."""
        PreviousSimulation = 13
        """*View › Previous simulation* : l'onglet précédent, le dernier avant le premier."""
        PanelDetails = 14
        """*Help › Panel details…* : la description du panneau courant."""
        KeyboardShortcuts = 15
        """*Help › Keyboard shortcuts* : la liste des raccourcis."""
        About = 16
        """*Help › About Simulab* : présente l'application."""
        ExportPlotData = 17
        """*File › Export plot data* : les données des graphiques du panneau, un CSV par graphique."""
        Tick = 18
        """*Simulation › Tick* : un tic, comme en marche, moteur arrêté (`QSimulationEngine.tickOnce`)."""

    MessageTimeout: Final[int] = 4000
    """La durée d'un message temporaire de la barre d'état, en millisecondes."""

    ExportDirectoryName: Final[str] = "Simulab"
    """Le nom du dossier d'exportation par défaut, dans le dossier Documents de l'utilisateur."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, sans panneau.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        Command = QSimulabWindow.Command
        # First, the status labels: changeEvent() reads the error label. Left, the error stays between two
        # temporary messages; right, the permanent labels are never hidden.
        self.__errorLabel: QLabel = QLabel()
        self.__errorLabel.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.__errorLabel.setTextFormat(Qt.TextFormat.PlainText)
        # The simulated time, of a fixed size, read on a timer while the current engine runs, at once otherwise.
        self.__timeLabel: QMeasureLabel = QMeasureLabel(self.__timeText(_TimeTemplate))
        self.__timeSnapshot: Snapshot[Any] | None = None
        self.__timeTimer: QTimer = QTimer(self)
        self.__timeTimer.setInterval(_TimeRefreshMs)
        self.__timeTimer.timeout.connect(self.__refreshTime)
        # The load of the GUI thread, read at the shared meter of the thread while the current engine runs.
        self.__loadLabel: QLabel = QLabel()
        self.__loadLabel.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.__loadLabel.setMinimumWidth(self.__loadLabel.fontMetrics().horizontalAdvance(self.__loadText(1.0)))
        self.__loadTimer: QTimer = QTimer(self)
        self.__loadTimer.setInterval(_LoadRefreshMs)
        self.__loadTimer.timeout.connect(self.__showLoad)
        self.__panelLabel: QLabel = QLabel()
        self.__engineError: str = ""
        self.__fileError: str = ""
        self.setWindowIcon(QIcon(str(_IconPath)))
        self.__exportDirectory: Path = _defaultExportDirectory()
        # The display options of each panel at its addition, which Restore defaults brings back.
        self.__defaultViews: dict[QSimulationPanel[Any], dict[str, object] | None] = {}
        self.__statusEngine: QSimulationEngine[Any] | None = None
        # True once restoreSettings() has run: only then does closing save the configuration.
        self.__keepsSettings: bool = False
        self.__runState: QSimulationEngine.RunState = QSimulationEngine.RunState.Stopped
        # True from simulationReset until the end of the run it may stop: its Stopped state then repeats nothing.
        self.__resetAnnounced: bool = False
        # True from simulationFinished until the next reset: the end may be delivered before the Running and Stopped
        # states of its run, which then announce nothing.
        self.__finishAnnounced: bool = False
        # The last message of a panel, which a reset completes instead of replacing.
        self.__panelMessage: str = ""
        # The last pause announced, and the message it replaced: a reset may turn out to be that pause.
        self.__pauseMessage: str = ""
        self.__hiddenByPause: str = ""

        self.__tabs: QSimulationTabWidget = QSimulationTabWidget()
        self.__control: QSimulationControlPanel = QSimulationControlPanel(None)
        self.__welcome: QLabel = QLabel(self.tr(
            "<h2>Simulab</h2>"
            "<p>No simulation panel yet.</p>"
            "<p>In the main, after <code>window</code> is created, add each panel with "
            "<code>window.addSimulationPanel(...)</code>.</p>"))
        self.__welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.__welcome.setWordWrap(True)
        self.__stack: QStackedWidget = QStackedWidget()
        self.__stack.addWidget(self.__welcome)
        self.__stack.addWidget(self.__tabs)
        central = QWidget()
        # The direction follows the position of the control: setControlPosition() sets it.
        self.__centralLayout: QBoxLayout = QBoxLayout(QBoxLayout.Direction.TopToBottom, central)
        self.__centralLayout.setContentsMargins(0, 0, 0, 0)
        self.__centralLayout.setSpacing(0)
        self.__centralLayout.addWidget(self.__stack, 1)
        self.__centralLayout.addWidget(self.__control)
        self.setCentralWidget(central)

        self.__actions: dict[QSimulabWindow.Command, QAction] = {
            command: QAction(self) for command in Command}
        self.__panelGroup: QActionGroup = QActionGroup(self)
        self.__panelGroup.setExclusive(True)
        self.__panelActions: list[QAction] = []
        self.__detailGroup: QActionGroup = QActionGroup(self)
        self.__detailGroup.setExclusive(True)
        self.__detailActions: dict[QSimulationControlPanel.Detail, QAction] = {}
        self.__positionGroup: QActionGroup = QActionGroup(self)
        self.__positionGroup.setExclusive(True)
        self.__positionActions: dict[Qt.Edge, QAction] = {}
        self.__controlPosition: Qt.Edge = Qt.Edge.BottomEdge
        self.__zoneGroup: QActionGroup = QActionGroup(self)
        self.__zoneGroup.setExclusive(True)
        self.__zoneActions: dict[QSimulationControlPanel.ZoneStyle, QAction] = {}
        self.__simulationMenu: QMenu | None = None
        self.__createActions()
        self.__createMenus()
        # Restore defaults of the control, by its menu or by the command of the window: the view follows.
        self.__control.defaultsRestored.connect(self.__restorePanelDefaults)

        # The status bar draws its own rule beside each permanent widget: a separator widget would add an empty item.
        self.statusBar().addWidget(self.__errorLabel, 1)
        self.statusBar().addPermanentWidget(self.__loadLabel)
        self.statusBar().addPermanentWidget(self.__timeLabel)
        self.statusBar().addPermanentWidget(self.__panelLabel)

        self.__tabs.currentPanelChanged.connect(self.__showPanel)
        self.__tabs.panelPaused.connect(self.__announcePause)
        self.__panelGroup.triggered.connect(self.__selectPanel)
        self.__detailGroup.triggered.connect(self.__applyDetail)
        self.__positionGroup.triggered.connect(self.__applyPosition)
        self.__zoneGroup.triggered.connect(self.__applyZoneStyle)
        self.setControlPosition(Qt.Edge.BottomEdge)
        self.__showPanel(None)

    # ====== API panneaux ======

    @Slot(QSimulationPanel)
    def addSimulationPanel(self, panel: QSimulationPanel[Any]) -> None:
        """Ajoute *panel* dans un nouvel onglet, à la fin, et l'entrée qui le choisit dans *View › Simulation*.

        La fenêtre relie `QSimulationPanel.parameterChanged` et
        `QSimulationPanel.messageRequested` à la barre d'état. Elle retient,
        pour *Restore defaults*, les options d'affichage que rend
        `QSimulationPanel.exportView`, telles que les laisse le constructeur
        du panneau. Elle appelle
        une première fois `QSimulationPanel.updateSettings` avec l'état de
        marche du moteur. Le premier panneau ajouté devient le panneau
        courant et active les commandes. Les entrées des neuf premiers
        panneaux ont les raccourcis Ctrl+1 à Ctrl+9.

        Args:
            panel: Le panneau à ajouter. Les onglets en deviennent les parents.

        Raises:
            ValueError: *panel* est déjà dans la fenêtre.
        """
        if panel in self.__tabs.panels():
            raise ValueError(f"panel {panel.shortTitle()!r} is already in the window")
        panel.parameterChanged.connect(self.__announceParameter)
        panel.messageRequested.connect(self.__announceMessage)
        self.__defaultViews[panel] = copy.deepcopy(panel.exportView())
        panel.updateSettings(panel.engine().runState())

        index = len(self.__panelActions)
        icon = panel.icon()
        action = QAction(icon if icon is not None else QIcon(), panel.shortTitle(), self)
        action.setCheckable(True)
        action.setToolTip(panel.longTitle())
        if index < 9:
            action.setShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Key(Qt.Key.Key_1.value + index)))
        self.__panelGroup.addAction(action)
        self.__panelActions.append(action)
        assert self.__simulationMenu is not None
        self.__simulationMenu.addAction(action)
        self.__simulationMenu.setEnabled(True)

        self.__stack.setCurrentWidget(self.__tabs)
        # Last: the first panel becomes current inside addPanel, and currentPanelChanged then runs
        # __showPanel, which needs the defaults and the View entry of the panel.
        self.__tabs.addPanel(panel)
        if self.__tabs.edgeWidget() is not self.__control:
            self.__placeControl()

    def panels(self) -> list[QSimulationPanel[Any]]:
        """Rend les panneaux, dans l'ordre des onglets."""
        return self.__tabs.panels()

    def currentPanel(self) -> QSimulationPanel[Any] | None:
        """Le panneau de l'onglet courant, ou ``None`` sans panneau.

        Par défaut : le premier panneau ajouté, ou ``None`` tant qu'il n'y en a aucun.
        """
        return self.__tabs.currentPanel()

    @Slot(QSimulationPanel)
    def setCurrentPanel(self, panel: QSimulationPanel[Any]) -> None:
        """Fait de *panel* le panneau courant, comme un clic sur son onglet.

        Args:
            panel: Un panneau de la fenêtre.

        Raises:
            ValueError: *panel* n'est pas dans la fenêtre.
        """
        self.__tabs.setCurrentPanel(panel)

    # ====== API parties ======

    def tabWidget(self) -> QSimulationTabWidget:
        """Les onglets des panneaux, qui portent le contrôle sur un bord de leur page courante."""
        return self.__tabs

    def controlPanel(self) -> QSimulationControlPanel:
        """Le contrôle du moteur, sur un bord de la page courante (`controlPosition`), branché sur le panneau courant."""
        return self.__control

    def action(self, command: QSimulabWindow.Command) -> QAction:
        """Rend l'action de la commande *command*, celle des menus et de son raccourci.

        Args:
            command: La commande.

        Returns:
            L'action, enfant de la fenêtre.
        """
        return self.__actions[command]

    def panelActions(self) -> list[QAction]:
        """Rend les entrées de *View › Simulation*, qui choisissent le panneau courant, dans l'ordre des onglets."""
        return list(self.__panelActions)

    def detailAction(self, detail: QSimulationControlPanel.Detail) -> QAction:
        """Rend l'entrée du sous-menu *View › Control panel › Detail* qui règle le niveau *detail*.

        Args:
            detail: Le niveau de contenu du contrôle.

        Returns:
            L'action, cochée quand le contrôle affiche ce niveau.
        """
        return self.__detailActions[detail]

    def positionAction(self, edge: Qt.Edge) -> QAction:
        """Rend l'entrée du sous-menu *View › Control panel › Position* qui place le contrôle sur le bord *edge*.

        Args:
            edge: Le bord de la page où va le contrôle.

        Returns:
            L'action, cochée quand le contrôle est sur ce bord.
        """
        return self.__positionActions[edge]

    def zoneStyleAction(self, style: QSimulationControlPanel.ZoneStyle) -> QAction:
        """Rend l'entrée du sous-menu *View › Control panel › Zones* qui démarque les zones du contrôle par *style*.

        Args:
            style: Des cadres titrés ou des titres.

        Returns:
            L'action, cochée quand le contrôle a ce style.
        """
        return self.__zoneActions[style]

    def shortcutSections(self) -> list[tuple[str, list[QAction]]]:
        """Rend les thèmes de la fenêtre des raccourcis, dans leur ordre, chacun avec ses actions à raccourci.

        Chaque action qui a un raccourci paraît dans un seul thème, entrées
        des panneaux comprises. Un thème sans action est omis.

        Returns:
            Des paires (titre du thème, actions), dans l'ordre d'affichage.
        """
        Command = QSimulabWindow.Command
        actions = self.__actions
        sections = [
            (self.tr("Run the simulation"),
             [actions[Command.TogglePause], actions[Command.Step], actions[Command.Tick], actions[Command.Reset],
              actions[Command.CheckSimulation]]),
            (self.tr("Change simulation"),
             self.__panelActions + [actions[Command.NextSimulation], actions[Command.PreviousSimulation]]),
            (self.tr("Export and import"),
             [actions[Command.ExportState], actions[Command.ExportImages], actions[Command.ExportPlotData],
              actions[Command.CopyImage],
              actions[Command.ImportParameters], actions[Command.ExportParameters],
              actions[Command.RestoreDefaults]]),
            (self.tr("Help and application"), [actions[Command.PanelDetails], actions[Command.Quit]]),
        ]
        shown = [(title, [action for action in group if not action.shortcut().isEmpty()])
                 for title, group in sections]
        return [(title, group) for title, group in shown if group]

    # ====== API affichage du contrôle ======

    def controlPosition(self) -> Qt.Edge:
        """Le bord de la page courante où se trouve le contrôle.

        Par défaut : `Qt.Edge.BottomEdge`, en bande sous le panneau.
        """
        return self.__controlPosition

    @Slot(Qt.Edge)
    def setControlPosition(self, edge: Qt.Edge) -> None:
        """Place le contrôle sur le bord *edge* de la page courante, sous la barre d'onglets.

        En haut ou en bas, le contrôle est une bande
        (`Qt.Orientation.Horizontal`) ; à gauche ou à droite, une colonne
        (`Qt.Orientation.Vertical`). L'entrée du sous-menu
        *View › Control panel › Position* suit.

        Args:
            edge: Le nouveau bord.
        """
        self.__controlPosition = edge
        band = edge in (Qt.Edge.TopEdge, Qt.Edge.BottomEdge)
        self.__control.setOrientation(Qt.Orientation.Horizontal if band else Qt.Orientation.Vertical)
        self.__placeControl()
        self.__positionActions[edge].setChecked(True)

    # ====== API exportations ======

    def exportDirectory(self) -> Path:
        """Le dossier des fichiers exportés, créé à la première exportation.

        Par défaut : ``Simulab`` dans le dossier Documents de l'utilisateur
        (`QStandardPaths.StandardLocation.DocumentsLocation`).
        """
        return self.__exportDirectory

    def setExportDirectory(self, directory: Path | str) -> None:
        self.__exportDirectory = Path(directory)
        self.__actions[QSimulabWindow.Command.OpenExportDirectory].setToolTip(str(self.__exportDirectory))

    # ====== API configuration retenue ======

    def restoreSettings(self) -> bool:
        """Rétablit la configuration de la dernière session, puis la retient à chaque fermeture.

        Elle rétablit la position, les zones, le détail et l'éditeur de vitesse
        du contrôle, la simulation visible, puis la taille et la place de la
        fenêtre. On l'appelle après avoir ajouté les panneaux, avant
        d'afficher la fenêtre. Ce qui manque ou ne se lit pas garde sa valeur
        actuelle ; une simulation qui n'existe plus laisse le premier onglet.

        Returns:
            ``True`` si la taille et la place de la fenêtre ont été rétablies ;
            ``False`` au premier démarrage, où l'appelant choisit une taille.
        """
        self.__keepsSettings = True
        settings = self._settings()
        Panel = QSimulationControlPanel
        edge = _member(Qt.Edge, settings.value(_PositionKey))
        if edge is not None:
            self.positionAction(edge).trigger()
        style = _member(Panel.ZoneStyle, settings.value(_ZonesKey))
        if style is not None:
            self.zoneStyleAction(style).trigger()
        detail = _member(Panel.Detail, settings.value(_DetailKey))
        if detail is not None:
            self.detailAction(detail).trigger()
        editor = _member(Panel.SpeedEditor, settings.value(_SpeedEditorKey))
        if editor is not None:
            self.__control.setSpeedEditor(editor)
        shown = settings.value(_SimulationKey)
        for panel in self.panels():
            if _panelKey(panel) == shown:
                self.setCurrentPanel(panel)
        geometry = settings.value(_GeometryKey)
        return isinstance(geometry, QByteArray) and self.restoreGeometry(geometry)

    def saveSettings(self) -> None:
        """Retient la configuration actuelle, que `restoreSettings` rétablira.

        La fenêtre l'appelle à sa fermeture, après un `restoreSettings`.
        """
        settings = self._settings()
        settings.setValue(_GeometryKey, self.saveGeometry())
        settings.setValue(_PositionKey, self.__controlPosition.name)
        settings.setValue(_ZonesKey, self.__control.zoneStyle().name)
        detail = self.__control.detail()
        if detail is not None:
            settings.setValue(_DetailKey, detail.name)
        settings.setValue(_SpeedEditorKey, self.__control.speedEditor().name)
        panel = self.currentPanel()
        if panel is not None:
            settings.setValue(_SimulationKey, _panelKey(panel))
        settings.sync()

    # ====== événements ======

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        if self.__keepsSettings:
            self.saveSettings()
        self.__tabs.shutdownAll()
        super().closeEvent(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.__showError()
        elif event.type() == QEvent.Type.LocaleChange:
            # The template and the time follow the separators of the locale.
            self.__timeLabel.setTemplate(self.__timeText(_TimeTemplate))
            self.__refreshTime()

    # ====== fonctions protégées ======

    def _chooseFileToOpen(self, directory: Path) -> Path | None:
        """Demande le fichier d'expérience à importer, par un `QFileDialog` modal.

        Args:
            directory: Le dossier où le dialogue s'ouvre.

        Returns:
            Le fichier choisi, ou ``None`` si l'utilisateur annule.
        """
        name, _ = QFileDialog.getOpenFileName(self, self.tr("Import experiment"), str(directory),
                                              self.tr("JSON files (*.json);;All files (*)"))
        return Path(name) if name else None

    def _chooseFileToSave(self, proposed: Path) -> Path | None:
        """Demande où exporter l'expérience, par un `QFileDialog` modal.

        Args:
            proposed: Le fichier proposé, dans le dossier d'exportation.

        Returns:
            Le fichier choisi, ou ``None`` si l'utilisateur annule.
        """
        name, _ = QFileDialog.getSaveFileName(self, self.tr("Export experiment"), str(proposed),
                                              self.tr("JSON files (*.json);;All files (*)"))
        return Path(name) if name else None

    def _showModal(self, box: QMessageBox) -> None:
        """Montre *box*, modale, et attend qu'elle se ferme.

        Toutes les boîtes de message de la fenêtre passent par ici : la
        vérification de la simulation, les raccourcis et la présentation.

        Args:
            box: La boîte de message, enfant de la fenêtre.
        """
        box.exec()

    def _settings(self) -> QSettings:
        """Les réglages où la fenêtre retient sa configuration.

        Par défaut, un fichier INI de l'utilisateur, ``edustem/Simulab.ini``
        dans le dossier de configuration du système (``%APPDATA%`` sous
        Windows). Un test le redirige par `QSettings.setPath`, ou redéfinit
        cette fonction.
        """
        return QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope, "edustem", "Simulab")

    def _openDirectory(self, directory: Path) -> bool:
        """Ouvre *directory* dans l'explorateur de fichiers du système.

        Args:
            directory: Le dossier à ouvrir, qui existe.

        Returns:
            ``True`` si le système a pu l'ouvrir.
        """
        return QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))

    # ====== privé ======

    def __placeControl(self) -> None:
        # With panels, the control goes into the page of the current tab, under the tab bar: the tabs stay at the
        # top whatever the edge. Without panel, it stays beside the welcome text, in the central layout.
        edge = self.__controlPosition
        if self.__tabs.panels():
            self.__centralLayout.removeWidget(self.__control)
            self.__tabs.setEdgeWidget(self.__control, edge)
            return
        Direction = QBoxLayout.Direction
        # The stack comes first in the layout and the control second: the direction puts the control on its edge.
        directions = {Qt.Edge.TopEdge: Direction.BottomToTop, Qt.Edge.BottomEdge: Direction.TopToBottom,
                      Qt.Edge.LeftEdge: Direction.RightToLeft, Qt.Edge.RightEdge: Direction.LeftToRight}
        self.__centralLayout.setDirection(directions[edge])

    def __createActions(self) -> None:
        Command = QSimulabWindow.Command
        texts: dict[QSimulabWindow.Command, str] = {
            Command.ExportState: self.tr("Export &state"),
            Command.ExportImages: self.tr("Export &images"),
            Command.ExportPlotData: self.tr("Export &plot data"),
            Command.ImportParameters: self.tr("&Import experiment…"),
            Command.ExportParameters: self.tr("E&xport experiment…"),
            Command.OpenExportDirectory: self.tr("&Open export folder"),
            Command.Quit: self.tr("&Quit"),
            Command.CopyImage: self.tr("&Copy image"),
            Command.RestoreDefaults: self.tr("&Restore defaults"),
            Command.TogglePause: self.tr("&Start"),
            Command.Step: self.tr("S&tep"),
            Command.Tick: self.tr("T&ick"),
            Command.Reset: self.tr("&Reset"),
            Command.CheckSimulation: self.tr("&Check simulation…"),
            Command.NextSimulation: self.tr("&Next simulation"),
            Command.PreviousSimulation: self.tr("&Previous simulation"),
            Command.PanelDetails: self.tr("Panel &details…"),
            Command.KeyboardShortcuts: self.tr("&Keyboard shortcuts"),
            Command.About: self.tr("&About Simulab"),
        }
        # Each tooltip completes the text of its entry, never repeats it: what the command acts on, or where it writes.
        self.__toolTips: dict[QSimulabWindow.Command, str] = {
            Command.ExportState: self.tr("The last snapshot, as CSV, in the export folder"),
            Command.ExportImages: self.tr("One PNG per image of the panel, in the export folder"),
            Command.ExportPlotData: self.tr("One CSV per plot of the panel, in the export folder"),
            Command.ImportParameters: self.tr("A JSON file of parameters and display options; the simulation "
                                              "restarts if a parameter calls for it"),
            Command.ExportParameters: self.tr("The parameters and the display options, as JSON"),
            Command.Quit: self.tr("Stops every simulation"),
            Command.CopyImage: self.tr("The first image of the panel, to the clipboard"),
            Command.RestoreDefaults: self.tr("The default configuration of the engine, the default parameters "
                                             "and the display options the panel had at startup; the simulation "
                                             "restarts"),
            Command.TogglePause: self.tr("Pausing keeps the state of the simulation"),
            Command.Step: self.tr("One step of the engine, while paused"),
            Command.Tick: self.tr("One tick, as when running, while paused: the steps that the speed and the tick "
                                  "period call for; in slow motion, it may compute none"),
            Command.Reset: self.tr("Back to the initial state, with the current settings"),
            Command.CheckSimulation: self.tr("The starting simulation, on a copy, against the contract of the engine"),
            Command.NextSimulation: self.tr("The next tab; after the last, the first"),
            Command.PreviousSimulation: self.tr("The previous tab; before the first, the last"),
            Command.PanelDetails: self.tr("The description of the current simulation"),
            Command.KeyboardShortcuts: self.tr("Every shortcut, by theme"),
            Command.About: self.tr("What Simulab is and what it is built with"),
        }
        ctrl, shift = Qt.Modifier.CTRL, Qt.Modifier.SHIFT
        shortcuts: dict[QSimulabWindow.Command, list[QKeySequence]] = {
            Command.ExportState: [QKeySequence(ctrl | Qt.Key.Key_E)],
            Command.ExportImages: [QKeySequence(ctrl | shift | Qt.Key.Key_E)],
            Command.ExportPlotData: [QKeySequence(ctrl | shift | Qt.Key.Key_G)],
            Command.ImportParameters: [QKeySequence(ctrl | Qt.Key.Key_O)],
            Command.ExportParameters: [QKeySequence(ctrl | Qt.Key.Key_S)],
            Command.Quit: [QKeySequence(ctrl | Qt.Key.Key_Q)],
            Command.CopyImage: [QKeySequence(ctrl | shift | Qt.Key.Key_C)],
            Command.RestoreDefaults: [QKeySequence(ctrl | shift | Qt.Key.Key_D)],
            Command.TogglePause: [QKeySequence(Qt.Key.Key_Space)],
            Command.Step: [QKeySequence(Qt.Key.Key_S)],
            Command.Tick: [QKeySequence(Qt.Key.Key_T)],
            Command.Reset: [QKeySequence(ctrl | Qt.Key.Key_R)],
            Command.CheckSimulation: [QKeySequence(ctrl | shift | Qt.Key.Key_V)],
            Command.NextSimulation: [QKeySequence(ctrl | Qt.Key.Key_Tab)],
            # Shift+Tab arrives as Backtab on some platforms: both sequences are bound.
            Command.PreviousSimulation: [QKeySequence(ctrl | shift | Qt.Key.Key_Tab),
                                         QKeySequence(ctrl | shift | Qt.Key.Key_Backtab)],
            Command.PanelDetails: [QKeySequence(Qt.Key.Key_F1)],
        }
        slots = {
            Command.ExportState: self.__exportState,
            Command.ExportImages: self.__exportImages,
            Command.ExportPlotData: self.__exportPlotData,
            Command.ImportParameters: self.__importParameters,
            Command.ExportParameters: self.__exportParameters,
            Command.OpenExportDirectory: self.__openExportDirectory,
            Command.Quit: self.close,
            Command.CopyImage: self.__copyImage,
            Command.RestoreDefaults: self.__restoreDefaults,
            Command.TogglePause: self.__togglePause,
            Command.Step: self.__stepOnce,
            Command.Tick: self.__tickOnce,
            Command.Reset: self.__resetSimulation,
            Command.CheckSimulation: self.__checkSimulation,
            Command.NextSimulation: self.__showNextPanel,
            Command.PreviousSimulation: self.__showPreviousPanel,
            Command.PanelDetails: self.__tabs.showDetails,
            Command.KeyboardShortcuts: self.__showKeyboardShortcuts,
            Command.About: self.__showAbout,
        }
        for command, action in self.__actions.items():
            action.setText(texts[command])
            action.setToolTip(self.__toolTips.get(command, ""))
            action.setShortcuts(shortcuts.get(command, []))
            action.triggered.connect(slots[command])
        # The folder itself: where the files go.
        self.__actions[Command.OpenExportDirectory].setToolTip(str(self.__exportDirectory))

        Detail = QSimulationControlPanel.Detail
        detailTexts = {
            Detail.Minimal: (self.tr("&Minimal"), self.tr("Time, steps and speed")),
            Detail.Partial: (self.tr("&Partial"), self.tr("Adds the effective speed and the load")),
            Detail.Extended: (self.tr("&Extended"), self.tr("Adds the rates, the configuration, the tick and the "
                                                            "delivery")),
        }
        for detail in Detail:
            text, toolTip = detailTexts[detail]
            action = QAction(text, self)
            action.setToolTip(toolTip)
            action.setCheckable(True)
            action.setChecked(self.__control.detail() is detail)
            self.__detailGroup.addAction(action)
            self.__detailActions[detail] = action

        positionTexts = {
            Qt.Edge.TopEdge: (self.tr("&Top"), self.tr("A band above the panel")),
            Qt.Edge.BottomEdge: (self.tr("&Bottom"), self.tr("A band under the panel")),
            Qt.Edge.LeftEdge: (self.tr("&Left"), self.tr("A column left of the panel")),
            Qt.Edge.RightEdge: (self.tr("&Right"), self.tr("A column right of the panel")),
        }
        for edge, (text, toolTip) in positionTexts.items():
            action = QAction(text, self)
            action.setToolTip(toolTip)
            action.setCheckable(True)
            self.__positionGroup.addAction(action)
            self.__positionActions[edge] = action

        zoneTexts = {
            QSimulationControlPanel.ZoneStyle.GroupBoxes: (self.tr("&Group boxes"),
                                                           self.tr("Each zone in a titled frame")),
            QSimulationControlPanel.ZoneStyle.Headings: (self.tr("&Headings"),
                                                         self.tr("Each zone under its heading, without frame")),
        }
        for style, (text, toolTip) in zoneTexts.items():
            action = QAction(text, self)
            action.setToolTip(toolTip)
            action.setCheckable(True)
            action.setChecked(self.__control.zoneStyle() is style)
            self.__zoneGroup.addAction(action)
            self.__zoneActions[style] = action

    def __createMenus(self) -> None:
        Command = QSimulabWindow.Command
        actions = self.__actions
        menus: list[QMenu] = []
        fileMenu = self.menuBar().addMenu(self.tr("&File"))
        fileMenu.addActions([actions[Command.ExportState], actions[Command.ExportImages],
                             actions[Command.ExportPlotData]])
        fileMenu.addSeparator()
        fileMenu.addActions([actions[Command.ImportParameters], actions[Command.ExportParameters]])
        fileMenu.addSeparator()
        fileMenu.addAction(actions[Command.OpenExportDirectory])
        fileMenu.addSeparator()
        fileMenu.addAction(actions[Command.Quit])
        menus.append(fileMenu)

        editMenu = self.menuBar().addMenu(self.tr("&Edit"))
        editMenu.addActions([actions[Command.CopyImage], actions[Command.RestoreDefaults]])
        menus.append(editMenu)

        simulationMenu = self.menuBar().addMenu(self.tr("&Simulation"))
        simulationMenu.addActions([actions[Command.TogglePause], actions[Command.Step], actions[Command.Tick],
                                   actions[Command.Reset]])
        simulationMenu.addSeparator()
        simulationMenu.addAction(actions[Command.CheckSimulation])
        menus.append(simulationMenu)

        viewMenu = self.menuBar().addMenu(self.tr("&View"))
        # One entry per panel, added with the panel; empty and disabled without panel. Each entry shows the long
        # title of its panel, like the tab.
        self.__simulationMenu = viewMenu.addMenu(self.tr("&Simulation"))
        self.__simulationMenu.menuAction().setToolTip(self.tr("The simulation shown; the one left is paused"))
        self.__simulationMenu.setEnabled(False)
        viewMenu.addActions([actions[Command.NextSimulation], actions[Command.PreviousSimulation]])
        viewMenu.addSeparator()
        # A single entry for the control, its three settings in submenus.
        controlMenu = viewMenu.addMenu(self.tr("&Control panel"))
        controlMenu.menuAction().setToolTip(self.tr("Its edge, its zones and what it shows"))
        positionMenu = controlMenu.addMenu(self.tr("&Position"))
        positionMenu.menuAction().setToolTip(self.tr("The edge of the panel where the control goes"))
        positionMenu.addActions(list(self.__positionActions.values()))
        zoneMenu = controlMenu.addMenu(self.tr("&Zones"))
        zoneMenu.menuAction().setToolTip(self.tr("How the zones of the control stand apart"))
        zoneMenu.addActions(list(self.__zoneActions.values()))
        detailMenu = controlMenu.addMenu(self.tr("&Detail"))
        detailMenu.menuAction().setToolTip(self.tr("How much the control shows"))
        detailMenu.addActions(list(self.__detailActions.values()))
        menus += [viewMenu, self.__simulationMenu, controlMenu, positionMenu, zoneMenu, detailMenu]

        helpMenu = self.menuBar().addMenu(self.tr("&Help"))
        helpMenu.addActions([actions[Command.PanelDetails], actions[Command.KeyboardShortcuts],
                             actions[Command.About]])
        menus.append(helpMenu)
        # Each menu shows the tooltips of its entries: they complete the text of the entry.
        for menu in menus:
            menu.setToolTipsVisible(True)

    @Slot(QSimulationPanel)
    def __showPanel(self, panel: QSimulationPanel[Any] | None) -> None:
        engine = panel.engine() if panel is not None else None
        self.__control.setEngine(engine)
        self.__control.setView(panel.view() if panel is not None else None)
        self.__connectStatusEngine(engine)
        self.__fileError = ""
        self.__engineError = engine.errorMessage() if engine is not None else ""
        self.__showError()
        if panel is None:
            self.setWindowTitle("Simulab")
            self.__panelLabel.setText(self.tr("No simulation"))
        else:
            self.setWindowTitle(self.tr("Simulab — {0}").format(panel.shortTitle()))
            self.__panelLabel.setText(panel.shortTitle())
            index = self.__tabs.panels().index(panel)
            if index < len(self.__panelActions):
                self.__panelActions[index].setChecked(True)
        self.__updateCommands()

    def __connectStatusEngine(self, engine: QSimulationEngine[Any] | None) -> None:
        if engine is self.__statusEngine:
            return
        previous = self.__statusEngine
        if previous is not None:
            try:
                previous.snapshotReady.disconnect(self.__showTime)
                previous.runStateChanged.disconnect(self.__followRunState)
                previous.errorOccurred.disconnect(self.__showEngineError)
                previous.simulationReset.disconnect(self.__announceReset)
                previous.simulationFinished.disconnect(self.__announceFinish)
            except RuntimeError:
                # A destroyed engine has already lost its connections.
                pass
        self.__statusEngine = engine
        self.__resetAnnounced = False
        self.__finishAnnounced = False
        self.__runState = engine.runState() if engine is not None else QSimulationEngine.RunState.Stopped
        self.__timeSnapshot = engine.lastSnapshot() if engine is not None else None
        self.__refreshTime()
        if engine is not None:
            engine.snapshotReady.connect(self.__showTime)
            engine.runStateChanged.connect(self.__followRunState)
            engine.errorOccurred.connect(self.__showEngineError)
            engine.simulationReset.connect(self.__announceReset)
            engine.simulationFinished.connect(self.__announceFinish)

    def __updateCommands(self) -> None:
        Command = QSimulabWindow.Command
        panel = self.__tabs.currentPanel()
        alwaysActive = {Command.Quit, Command.OpenExportDirectory, Command.KeyboardShortcuts, Command.About}
        exchangeable = panel is not None and _hasExperiment(panel)
        # Restore defaults also restores the configuration of the engine: it stays for a panel without parameters.
        parameterCommands = {Command.ImportParameters, Command.ExportParameters}
        for command, action in self.__actions.items():
            if command in alwaysActive:
                action.setEnabled(True)
            elif command in parameterCommands:
                action.setEnabled(exchangeable)
            else:
                action.setEnabled(panel is not None)
        if panel is not None:
            self.__showRunState(self.__runState)
        else:
            self.__followLoad(False)
            self.__followTime(False)

    def __showRunState(self, runState: QSimulationEngine.RunState) -> None:
        # The engine ignores Start in Error, Step and Tick outside Stopped, and all three once the simulation is
        # finished: the actions follow.
        Command = QSimulabWindow.Command
        running = runState is QSimulationEngine.RunState.Running
        engine = self.__statusEngine
        finished = engine is not None and engine.isFinished()
        toggle = self.__actions[Command.TogglePause]
        toggle.setText(self.tr("&Pause") if running else self.tr("&Start"))
        toggle.setEnabled(runState is not QSimulationEngine.RunState.Error and not finished)
        stopped = runState is QSimulationEngine.RunState.Stopped
        self.__actions[Command.Step].setEnabled(stopped and not finished)
        self.__actions[Command.Tick].setEnabled(stopped and not finished)
        # An import may restart the simulation: like the settings that restart it, only when stopped. Restore
        # defaults ends with a reset, the way out of an error: greyed while running only.
        panel = self.__tabs.currentPanel()
        exchangeable = panel is not None and _hasExperiment(panel)
        reason = self.tr("Pause the simulation first: the new parameters restart it")
        importAction = self.__actions[Command.ImportParameters]
        importAction.setEnabled(exchangeable and stopped)
        importAction.setToolTip(reason if exchangeable and not stopped else self.__toolTips[Command.ImportParameters])
        restoreAction = self.__actions[Command.RestoreDefaults]
        restoreAction.setEnabled(panel is not None and not running)
        restoreAction.setToolTip(reason if running else self.__toolTips[Command.RestoreDefaults])
        self.__followLoad(running)
        self.__followTime(running)

    def __followLoad(self, running: bool) -> None:
        # The meter probes only while it is read: out of a run, the window stops reading it.
        if running and not self.__loadTimer.isActive():
            self.__loadTimer.start()
            self.__showLoad()
        elif not running:
            self.__loadTimer.stop()
            self.__loadLabel.clear()
            self.__loadLabel.setToolTip("")

    def __followTime(self, running: bool) -> None:
        # While running, the time changes at every snapshot: a timer reads it at a human rate. Out of a run, the
        # time shown is that of the state reached, at once.
        if running and not self.__timeTimer.isActive():
            self.__timeTimer.start()
        elif not running:
            self.__timeTimer.stop()
        self.__refreshTime()

    @Slot()
    def __refreshTime(self) -> None:
        snapshot = self.__timeSnapshot
        self.__timeLabel.setText("" if snapshot is None else self.__timeText(snapshot.time))

    @Slot()
    def __showLoad(self) -> None:
        meter = QThreadLoadMeter.forCurrentThread()
        if not meter.hasMeasure():
            self.__loadLabel.setText(self.tr("GUI …"))
            self.__loadLabel.setToolTip(self.tr("GUI thread: measuring…"))
            return
        self.__loadLabel.setText(self.__loadText(meter.load()))
        self.__loadLabel.setToolTip(
            self.tr("GUI thread: {0}% of a core over the last {1} s. The GUI did not respond {2}% of the time, "
                    "at most {3} ms in a row.")
            .format(round(meter.load() * 100), self.locale().toString(QThreadLoadMeter.Window, "g"),
                    round(meter.blockedRatio() * 100), round(meter.longestBlock() * 1000)))

    def __loadText(self, load: float) -> str:
        return self.tr("GUI {0}%").format(round(load * 100))

    def __showMessage(self, text: str) -> None:
        self.statusBar().showMessage(text, self.MessageTimeout)

    def __showError(self) -> None:
        # A file error is the most recent one: it hides an engine error until it is cleared.
        # The status bar hides this label during a temporary message and shows it again afterwards:
        # only its text changes here, empty without error.
        text = self.__fileError or self.__engineError
        if not text:
            self.__errorLabel.clear()
            self.__errorLabel.setToolTip("")
            return
        lines = [line for line in text.strip().splitlines() if line.strip()]
        self.__errorLabel.setText(self.tr("Error: {0}").format(lines[-1].strip() if lines else text))
        self.__errorLabel.setToolTip(text)
        palette = self.__errorLabel.palette()
        palette.setColor(QPalette.ColorRole.WindowText,
                         self.__control.color(QSimulationControlPanel.ColorRole.Error))
        self.__errorLabel.setPalette(palette)

    def __setFileError(self, text: str) -> None:
        self.__fileError = text
        self.__showError()

    def __timeText(self, time: float) -> str:
        # The decimal separator of the locale: "t = 12,90 s" in French.
        return self.tr("t = {0} s").format(self.locale().toString(time, "f", 2))

    def __exportedFilePaths(self, panel: QSimulationPanel[Any], suffixes: list[str], extension: str) -> list[Path]:
        # One time stamp for every file of a command. If one of the names exists, a counter joins the time,
        # the same for every file: the files of a command stay together and nothing is overwritten.
        stamp = _timeStamp()
        counter = 1
        while True:
            moment = stamp if counter == 1 else f"{stamp}_{counter:02d}"
            paths = [self.__exportDirectory / f"{panel.exportedFilePrefix()}_{moment}_{suffix}.{extension}"
                     for suffix in suffixes]
            if not any(path.exists() for path in paths):
                return paths
            counter += 1

    def __prepareExportDirectory(self) -> bool:
        try:
            self.__exportDirectory.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            self.__setFileError(self.tr("cannot create the export folder {0}: {1}").format(
                self.__exportDirectory, error))
            return False
        return True

    def __problemsText(self, problems: list[str]) -> str:
        items = "".join(f"<li>{html.escape(problem)}</li>" for problem in problems)
        return f"<ul>{items}</ul>"

    # -- the commands of the File and Edit menus ---------------------------------------------------

    @Slot()
    def __exportState(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        snapshot = panel.engine().lastSnapshot()
        if snapshot is None:
            self.__showMessage(self.tr("No state to export yet"))
            return
        try:
            table = panel.exportStateTable(snapshot.state)
        except Exception as error:
            self.__setFileError(self.tr("state export failed: {0}").format(error))
            return
        if table is None:
            self.__showMessage(self.tr("This panel does not export its state"))
            return
        if not self.__prepareExportDirectory():
            return
        path, = self.__exportedFilePaths(panel, ["state"], "csv")
        try:
            _writeCsv(path, snapshot, table)
        except (OSError, ValueError, TypeError) as error:
            self.__setFileError(self.tr("state export failed: {0}").format(error))
            return
        self.__setFileError("")
        self.__showMessage(self.tr("Exported: {0}").format(path.name))

    @Slot()
    def __exportImages(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        images = self.__exportedImages(panel)
        if images is None:
            return
        if not self.__prepareExportDirectory():
            return
        names: list[str] = []
        paths = self.__exportedFilePaths(panel, list(images), "png")
        for path, image in zip(paths, images.values()):
            if not image.save(str(path), "PNG"):
                self.__setFileError(self.tr("cannot write the image {0}").format(path))
                return
            names.append(path.name)
        self.__setFileError("")
        self.__showMessage(self.tr("Exported: {0}").format(", ".join(names)))

    @Slot()
    def __exportPlotData(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        try:
            tables = panel.exportPlotTables()
        except Exception as error:
            self.__setFileError(self.tr("plot data export failed: {0}").format(error))
            return
        if not tables:
            self.__showMessage(self.tr("This panel has no plot data to export"))
            return
        if not self.__prepareExportDirectory():
            return
        snapshot = panel.engine().lastSnapshot()
        names: list[str] = []
        for path, table in zip(self.__exportedFilePaths(panel, list(tables), "csv"), tables.values()):
            try:
                _writeCsv(path, snapshot, table)
            except (OSError, ValueError, TypeError) as error:
                self.__setFileError(self.tr("plot data export failed: {0}").format(error))
                return
            names.append(path.name)
        self.__setFileError("")
        self.__showMessage(self.tr("Exported: {0}").format(", ".join(names)))

    @Slot()
    def __copyImage(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        images = self.__exportedImages(panel)
        if images is None:
            return
        key, image = next(iter(images.items()))
        QGuiApplication.clipboard().setImage(image)
        self.__showMessage(self.tr("Image copied: {0}").format(key))

    def __exportedImages(self, panel: QSimulationPanel[Any]) -> dict[str, QImage] | None:
        # The images of the panel, or None after a message: no image, or an error.
        try:
            images = panel.exportImages()
        except Exception as error:
            self.__setFileError(self.tr("image export failed: {0}").format(error))
            return None
        if not images:
            self.__showMessage(self.tr("This panel does not export images"))
            return None
        return images

    @Slot()
    def __exportParameters(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        if not _hasExperiment(panel):
            return
        if not self.__prepareExportDirectory():
            return
        proposed, = self.__exportedFilePaths(panel, ["experiment"], "json")
        path = self._chooseFileToSave(proposed)
        if path is None:
            return
        try:
            text = json.dumps(panel.exportExperiment(), indent=2, ensure_ascii=False, allow_nan=False)
            path.write_text(text + "\n", encoding="utf-8")
        except (OSError, TypeError, ValueError) as error:
            self.__setFileError(self.tr("experiment export failed: {0}").format(error))
            return
        self.__setFileError("")
        self.__showMessage(self.tr("Exported: {0}").format(path.name))

    @Slot()
    def __importParameters(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None or not _hasExperiment(panel):
            return
        directory = self.__exportDirectory if self.__exportDirectory.is_dir() else Path.home()
        path = self._chooseFileToOpen(directory)
        if path is None:
            return
        try:
            panel.importExperiment(json.loads(path.read_text(encoding="utf-8")))
        except Exception as error:
            self.__setFileError(self.tr("experiment import from {0} failed: {1}").format(path.name, error))
            return
        self.__setFileError("")
        self.__showMessage(self.tr("Experiment imported from {0}").format(path.name))

    @Slot()
    def __restoreDefaults(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        # The same path as the entry of the menu of the control: its defaultsRestored brings back the view.
        self.__control.restoreDefaults()

    @Slot()
    def __restorePanelDefaults(self) -> None:
        # After the engine restored its defaults: the display options the panel had at its addition.
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        try:
            view = self.__defaultViews.get(panel)
            if view is not None:
                panel.importView(copy.deepcopy(view))
        except Exception as error:
            self.__setFileError(self.tr("restoring the defaults failed: {0}").format(error))
            return
        self.__setFileError("")
        # Announced like a message of the panel: the reset that follows completes it instead of hiding it.
        self.__announceMessage(self.tr("Defaults restored"))

    @Slot()
    def __openExportDirectory(self) -> None:
        if not self.__prepareExportDirectory():
            return
        if not self._openDirectory(self.__exportDirectory):
            self.__setFileError(self.tr("cannot open the export folder {0}").format(self.__exportDirectory))

    # -- the commands of the Simulation menu -------------------------------------------------------

    @Slot()
    def __togglePause(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is not None:
            panel.engine().togglePause()

    @Slot()
    def __stepOnce(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is not None:
            panel.engine().stepOnce()
            self.__showMessage(self.tr("One step"))

    @Slot()
    def __tickOnce(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is not None:
            panel.engine().tickOnce()
            self.__showMessage(self.tr("One tick"))

    @Slot()
    def __resetSimulation(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        # The engine announces the reset by simulationReset, as for the button of the control.
        panel.engine().reset()

    @Slot()
    def __checkSimulation(self) -> None:
        panel = self.__tabs.currentPanel()
        if panel is None:
            return
        problems = panel.checkSimulation()
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("Check simulation — {0}").format(panel.shortTitle()))
        box.setTextFormat(Qt.TextFormat.RichText)
        if problems:
            box.setIcon(QMessageBox.Icon.Critical)
            color = self.__control.color(QSimulationControlPanel.ColorRole.Error).name()
            verdict = self.tr("✗ The simulation breaks {0} rule(s) of the engine contract.").format(len(problems))
            details = self.__problemsText(problems)
        else:
            box.setIcon(QMessageBox.Icon.Information)
            color = self.__control.color(QSimulationControlPanel.ColorRole.Running).name()
            verdict = self.tr("✓ The simulation follows the engine contract.")
            details = self.__problemsText(self.__checkedRules())
        note = self.tr("The check runs on a fresh copy of the starting simulation, with the parameters chosen "
                       "by the panel's constructor, not the current settings. The running simulation is "
                       "neither touched nor paused.")
        box.setText(f'<p style="color: {color}; font-weight: bold;">{html.escape(verdict)}</p>'
                    f"<p>{html.escape(note)}</p>")
        heading = self.tr("Problems found:") if problems else self.tr("Rules checked:")
        box.setInformativeText(f"<p>{html.escape(heading)}</p>{details}")
        self._showModal(box)
        box.deleteLater()

    def __checkedRules(self) -> list[str]:
        # The rules of checkSimulation, as edustem gives them, in its order; their translation comes from the
        # texts of _CheckedRuleTexts.
        return [self.tr(rule) for rule in SimulationRules]

    # -- the commands of the View and Help menus ---------------------------------------------------

    @Slot()
    def __showNextPanel(self) -> None:
        self.__moveCurrentTab(1)

    @Slot()
    def __showPreviousPanel(self) -> None:
        self.__moveCurrentTab(-1)

    def __moveCurrentTab(self, offset: int) -> None:
        count = self.__tabs.count()
        if count > 0:
            self.__tabs.setCurrentIndex((self.__tabs.currentIndex() + offset) % count)

    @Slot(QAction)
    def __selectPanel(self, action: QAction) -> None:
        self.__tabs.setCurrentIndex(self.__panelActions.index(action))

    @Slot(QAction)
    def __applyDetail(self, action: QAction) -> None:
        for detail, detailAction in self.__detailActions.items():
            if detailAction is action:
                self.__control.setDetail(detail)

    @Slot(QAction)
    def __applyPosition(self, action: QAction) -> None:
        for edge, positionAction in self.__positionActions.items():
            if positionAction is action:
                self.setControlPosition(edge)

    @Slot(QAction)
    def __applyZoneStyle(self, action: QAction) -> None:
        for style, zoneAction in self.__zoneActions.items():
            if zoneAction is action:
                self.__control.setZoneStyle(style)

    @Slot()
    def __showKeyboardShortcuts(self) -> None:
        rows: list[str] = []
        for index, (title, group) in enumerate(self.shortcutSections()):
            # Each theme opens with its heading over a rule, set apart from the previous theme by a space.
            space = "" if index == 0 else "padding-top: 12px; "
            rows.append(f'<tr><td colspan="2" style="{space}border-bottom: 1px solid gray;">'
                        f"<b>{html.escape(title)}</b></td></tr>")
            for action in group:
                if action is self.__actions[QSimulabWindow.Command.TogglePause]:
                    text = self.tr("Start / Pause")
                else:
                    text = action.text().replace("&", "").removesuffix("…")
                keys = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
                rows.append(f'<tr><td style="padding-left: 12px;">{html.escape(text)}</td>'
                            f"<td>&nbsp;&nbsp;<b>{html.escape(keys)}</b></td></tr>")
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("Keyboard shortcuts"))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(f'<table cellspacing="2">{"".join(rows)}</table>')
        self._showModal(box)
        box.deleteLater()

    @Slot()
    def __showAbout(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("About Simulab"))
        box.setIconPixmap(self.windowIcon().pixmap(64, 64))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(self.tr(
            "<h3>Simulab</h3>"
            "<p>Several physics simulations, one per tab. Each simulation runs in its own engine thread; "
            "only one runs at a time.</p>"
            "<p>Built with PySide6 and the simulation engine of <code>edustem</code>.</p>"))
        self._showModal(box)
        box.deleteLater()

    # -- the status bar ------------------------------------------------------------------------------

    @Slot(str, str)
    def __announceParameter(self, label: str, value: str) -> None:
        self.__announceMessage(self.tr("{0}: {1}").format(label, value))

    @Slot(str)
    def __announceMessage(self, text: str) -> None:
        self.__panelMessage = text
        self.__showMessage(text)

    @Slot()
    def __announceReset(self) -> None:
        # It may arrive before or after the runStateChanged of the reset: the flag keeps that Stopped state
        # from announcing a pause. A reset that follows the message of a panel, a setting that restarts the
        # simulation for instance, completes that message instead of hiding it.
        self.__resetAnnounced = True
        # The reset ends a finished run: Start and Step come back.
        self.__finishAnnounced = False
        self.__showRunState(self.__runState)
        text = self.tr("Simulation reset")
        current = self.statusBar().currentMessage()
        recovered = self.tr("Recovered: simulation reset")
        if self.__runState is QSimulationEngine.RunState.Error or current == recovered:
            # A reset out of an error: the recovery says it, whichever of the two signals comes first.
            self.__showMessage(recovered)
            return
        if current and current == self.__pauseMessage:
            # The Stopped state of this reset came first and announced a pause: that pause was the reset.
            current = self.__hiddenByPause
        if current and self.__panelMessage and current == self.tr("{0} · {1}").format(self.__panelMessage, text):
            # A second reset of the same change, a field that restarts then Restore defaults' own reset: once.
            current = self.__panelMessage
        if current and current == self.__panelMessage:
            text = self.tr("{0} · {1}").format(current, text)
        self.__showMessage(text)

    @Slot()
    def __announceFinish(self) -> None:
        # It may arrive before the runStateChanged of its run, even that of its start: the flag keeps those states
        # from announcing a start or a pause, and a pause already announced was that end.
        self.__finishAnnounced = True
        self.__showRunState(self.__runState)
        # The panel may have announced the outcome first: the end completes that message instead of hiding it.
        text = self.tr("Simulation finished")
        current = self.statusBar().currentMessage()
        if current and current == self.__panelMessage:
            text = self.tr("{0} · {1}").format(current, text)
        self.__showMessage(text)

    @Slot(QSimulationPanel)
    def __announcePause(self, panel: QSimulationPanel[Any]) -> None:
        self.__showMessage(self.tr("{0} paused").format(panel.shortTitle()))

    @Slot(Snapshot)
    def __showTime(self, snapshot: Snapshot[Any]) -> None:
        # While running, the timer shows it (__followTime); out of a run and at the end, at once.
        self.__timeSnapshot = snapshot
        if self.__runState is not QSimulationEngine.RunState.Running or snapshot.finished:
            self.__refreshTime()

    @Slot(QSimulationEngine.RunState)
    def __followRunState(self, runState: QSimulationEngine.RunState) -> None:
        previous = self.__runState
        self.__runState = runState
        RunState = QSimulationEngine.RunState
        if previous is RunState.Error and runState is not RunState.Error:
            self.__engineError = ""
            self.__showError()
            self.__showMessage(self.tr("Recovered: simulation reset"))
        elif runState is RunState.Running and not self.__finishAnnounced:
            self.__showMessage(self.tr("Simulation started"))
        elif (runState is RunState.Stopped and previous is RunState.Running and not self.__resetAnnounced
              and not self.__finishAnnounced):
            self.__hiddenByPause = self.statusBar().currentMessage()
            self.__pauseMessage = self.tr("Simulation paused")
            self.__showMessage(self.__pauseMessage)
        # A reset already announced covers the Stopped state it causes, and nothing after it; an end covers its run.
        self.__resetAnnounced = False
        self.__showRunState(runState)

    @Slot(str)
    def __showEngineError(self, message: str) -> None:
        self.__engineError = message
        self.__showError()


# The rules of checkSimulation (SimulationRules), marked for the translation files of Simulab: tr() then finds
# them under the context of the window. A test checks that they are the same texts.
_CheckedRuleTexts: Final[tuple[str, ...]] = (
    QT_TRANSLATE_NOOP("QSimulabWindow", "dt is a finite number of seconds, strictly positive"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "frozenState() does not change the simulation"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "the frozen state is really frozen: a frozen dataclass whose numpy arrays "
                      "are read-only and share no memory with the simulation"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "the frozen state does not change when the simulation steps"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "step() changes the state, without raising an exception"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "reset() restores the initial state"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "finished is a boolean, false after reset()"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "parameters() returns None or a frozen dataclass whose fields all have a "
                      "default"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "each parameter is named in camelCase, annotated as a bool, an int, a float, "
                      "a str, an Enum or a tuple of them, and holds exactly that type"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "the parameters survive a round trip through a JSON file"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "engineConfig() returns an EngineConfig that sets only speed and tickPeriod"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "reset() and step() keep the parameters: only the engine changes them"),
    QT_TRANSLATE_NOOP("QSimulabWindow", "after a change of parameters, reset() gives the state of a new simulation "
                      "built with them"),
)

_IconPath: Final[Path] = Path(__file__).resolve().parent / "assets" / "simulab.svg"

# The interval between two readings of the load of the GUI thread in the status bar, in milliseconds: the meter
# changes its measures every half second.
_LoadRefreshMs: Final[int] = 500

# The interval between two readings of the simulated time in the status bar while running, in milliseconds: 4 Hz.
_TimeRefreshMs: Final[int] = 250

# The longest time the status bar expects, sign included: it sets the fixed size of its label.
_TimeTemplate: Final[float] = -888888.88


_GeometryKey: Final[str] = "window/geometry"
_PositionKey: Final[str] = "control/position"
_ZonesKey: Final[str] = "control/zones"
_DetailKey: Final[str] = "control/detail"
_SpeedEditorKey: Final[str] = "control/speedEditor"
_SimulationKey: Final[str] = "simulation/shown"


def _hasExperiment(panel: QSimulationPanel[Any]) -> bool:
    """Vrai si *panel* a quelque chose à ranger dans un fichier d'expérience : des paramètres ou des options."""
    return panel.exportParameters() is not None or panel.exportView() is not None


def _member[E: Enum](enumeration: type[E], name: object) -> E | None:
    """Le membre de *enumeration* nommé *name*, ou ``None`` si *name* n'en nomme aucun."""
    if isinstance(name, str) and name in enumeration.__members__:
        return enumeration[name]
    return None


def _panelKey(panel: QSimulationPanel[Any]) -> str:
    """Le nom qui reconnaît la simulation de *panel* d'une session à l'autre : celui de la classe du panneau."""
    return f"{type(panel).__module__}.{type(panel).__qualname__}"


def _defaultExportDirectory() -> Path:
    """Le dossier ``Simulab`` dans le dossier Documents de l'utilisateur."""
    documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    return Path(documents or Path.home()) / QSimulabWindow.ExportDirectoryName


def _timeStamp() -> str:
    """L'heure courante, ``AAAA-MM-JJ_HH-MM-SS`` : l'ordre alphabétique suit l'ordre chronologique."""
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def _writeCsv(path: Path, snapshot: Snapshot[Any] | None, table: dict[str, np.ndarray]) -> None:
    """Écrit *table* en CSV, un champ par colonne.

    Le fichier commence par trois lignes de commentaire : le temps, le nombre
    de pas et ``dt`` de *snapshot*. Sans instantané, il n'a pas ces
    commentaires.

    Args:
        path: Le fichier à écrire.
        snapshot: L'instantané dont le fichier rappelle l'horloge, ou ``None``.
        table: La table, un tableau numpy à une dimension par champ.

    Raises:
        ValueError: Un champ n'a pas une dimension, ou les champs n'ont pas la même longueur.
    """
    arrays = {name: np.asarray(values) for name, values in table.items()}
    lengths = {len(array) if array.ndim == 1 else -1 for array in arrays.values()}
    if -1 in lengths:
        raise ValueError("each field must be a one-dimensional array")
    if len(lengths) > 1:
        raise ValueError(f"the fields have different lengths: {sorted(lengths)}")
    rows = zip(*(array.tolist() for array in arrays.values()))
    with path.open("w", newline="", encoding="utf-8") as file:
        if snapshot is not None:
            file.write(f"# time = {float(snapshot.time)!r}\n")
            file.write(f"# stepCount = {int(snapshot.stepCount)}\n")
            file.write(f"# dt = {float(snapshot.dt)!r}\n")
        writer = csv.writer(file)
        writer.writerow(arrays.keys())
        writer.writerows(rows)
