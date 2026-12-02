"""La fenêtre principale de l'exemple : la vue du trafic, le panneau de commande, des menus et une barre d'état.

`QTrafficWindow` assemble les pièces de la bibliothèque. Elle crée la
simulation et le moteur, place la vue et le panneau de commande côte à
côte dans le widget central, puis relie le tout. Elle ne contient aucun
calcul de simulation. Ses réglages changent les paramètres de la simulation
par le moteur, bornés avant l'envoi.

Dépendances locales : le moteur et son contrat (``simulab/core``), le
panneau de commande (``simulab/widgets``), la simulation et la vue de
l'exemple (``traffic``, ``q_traffic_view``), et les étiquettes de la
barre d'état, d'edustem (``q_measure_label``).
"""

from __future__ import annotations

import math
from typing import Final, override

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QAction, QCloseEvent, QHideEvent, QKeySequence, QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QMainWindow, QMessageBox, QWidget

from ....widgets.q_measure_label import QMeasureLabel
from ...core import QSimulationEngine, needsReset
from ...widgets import QSimulationControlPanel
from .q_traffic_view import QTrafficView
from .traffic import Traffic, TrafficParameters, TrafficState


class QTrafficWindow(QMainWindow):
    """Fenêtre principale qui fait rouler des voitures avec le moteur de simulation.

    L'application reprend le patron de l'exemple des balles : une
    simulation sans Qt (`Traffic`), un moteur qui l'exécute dans son fil
    (`QSimulationEngine`), une vue qui dessine les instantanés
    (`QTrafficView`) et un panneau qui pilote le moteur
    (`QSimulationControlPanel`). La fenêtre possède le moteur : il est son
    enfant Qt, et elle l'arrête à sa fermeture.

    Le widget central place la vue et le panneau côte à côte, dans un
    `QHBoxLayout`. La vue prend toute la place libre ; le panneau garde sa
    largeur. Le moteur part du tic que propose `Traffic.engineConfig`, 60
    tics par seconde : à la vitesse ``×1``, un pas par seconde, comme la
    montre.

    .. rubric:: Les deux sens de la communication

    Le moteur parle à l'interface par ses signaux. Chaque instantané arrive
    par `QSimulationEngine.snapshotReady`, et la vue le dessine. La barre
    d'état lit le dernier instantané (`QSimulationEngine.lastSnapshot`), à
    sa propre cadence. L'interface parle au moteur par ses
    commandes (`QSimulationEngine.togglePause`, `QSimulationEngine.stepOnce`,
    `QSimulationEngine.reset`) et par `QSimulationEngine.changeParameters`.
    Elle n'appelle jamais la simulation, qui vit dans un autre fil.

    .. rubric:: Les réglages

    Trois réglages changent un paramètre de `TrafficParameters` par
    `QSimulationEngine.changeParameters`. Chaque slot borne d'abord la
    valeur au domaine du champ : `TrafficParameters` refuserait une valeur
    hors domaine par `ValueError`. La probabilité de ralentir
    (`setSlowdown`) et la vitesse maximale (`setMaxSpeed`) changent en
    marche, au pas suivant. Le nombre de voitures (`setCarCount`) recrée
    l'état : son champ porte la métadonnée ``reset``, et le moteur
    réinitialise alors la simulation, horloge comprise, sans aucun pas entre
    le changement et la réinitialisation. Les trois accesseurs
    (`carCount`, `maxSpeed`, `slowdown`) lisent les paramètres demandés au
    moteur, `QSimulationEngine.parameters` : la fenêtre n'en garde aucune
    copie.

    .. rubric:: Les menus

    Le menu *File* quitte l'application. Le menu *Simulation* reprend les
    commandes du panneau, avec des raccourcis clavier, et ouvre un dialogue
    pour chacun des trois réglages. Le menu *Help* présente l'application.

    .. rubric:: La barre d'état

    Trois informations y restent en permanence, lues dans le dernier
    instantané : le nombre de voitures, leur vitesse moyenne en kilomètres
    par heure (`TrafficState.meanSpeed`) et le nombre de voitures
    arrêtées (`TrafficState.stoppedCount`). Chaque action du menu
    *Simulation* laisse aussi un message éphémère, qui s'efface après
    `MessageDuration` millisecondes (``3000``).

    Les trois informations se lisent sur un minuteur, toutes les
    `MeasurePeriod` millisecondes (``200``), pendant que la fenêtre est
    visible, et non à chaque instantané. Un texte changé coûte un redessin,
    et l'œil ne lit pas un nombre qui change plus vite. À l'arrêt, le
    minuteur montre aussi l'état atteint après un pas ou une
    réinitialisation. Chaque étiquette est un `QMeasureLabel`, de taille
    fixe, réglée sur le plus long texte attendu : un nouveau texte ne
    redessine que l'étiquette, sans nouvelle mise en page de la fenêtre.

    .. rubric:: Le mode sans fil

    Avec *threaded* faux, le moteur garde la simulation dans le fil de
    l'interface (`QSimulationEngine.isThreaded`). Le comportement est le
    même, mais un point d'arrêt posé dans `Traffic.step` arrête alors le
    débogueur. Les tests s'en servent aussi : un `QSimulationEngine.stepOnce`
    s'y traite dès le retour à la boucle d'événements, sans attendre un
    autre fil.

    See Also:
        `Traffic`, `QTrafficView`, `QSimulationEngine`,
        `QSimulationControlPanel`.
    """

    InitialCarCount: Final[int] = 80
    """Le nombre de voitures au lancement de l'application."""
    RoadLength: Final[int] = 400
    """La longueur de la route, en cases : aussi le plus grand nombre de voitures."""
    MessageDuration: Final[int] = 3000
    """La durée d'un message de la barre d'état, en millisecondes."""
    MeasurePeriod: Final[int] = 200
    """La période de lecture des mesures, en millisecondes (5 Hz)."""

    def __init__(self, parent: QWidget | None = None, *, threaded: bool = True) -> None:
        """Construit la fenêtre, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
            threaded: Faux pour garder la simulation dans le fil de
                l'interface, en débogage ou dans un test.
        """
        super().__init__(parent)
        self.setWindowTitle(self.tr("Traffic"))

        # -- 1. The simulation and its engine ------------------------------------------
        # The simulation is handed to the engine and never called directly again.
        # The window owns the engine: the engine is a child of the window and
        # lives in the GUI thread, while the simulation it runs lives in the
        # engine's own thread, unless threaded is false.
        # The other parameters keep the defaults of TrafficParameters.
        parameters = TrafficParameters(count=self.InitialCarCount,
                                       roadLength=self.RoadLength)
        traffic = Traffic(parameters)
        self.__engine: QSimulationEngine[Traffic] = QSimulationEngine(traffic, self, threaded=threaded)
        # The engine starts at the configuration that Traffic proposes (engineConfig):
        # a paced tick at 60 Hz runs the simulation in real time, one step per second
        # at ×1. The delivery keeps its default period, 16 ms.

        # -- 2. The view and the control panel, side by side ---------------------------
        # The panel drives the engine on its own:
        # its buttons and settings need no code here.
        self.__view: QTrafficView = QTrafficView()
        self.__panel: QSimulationControlPanel = QSimulationControlPanel(self.__engine)
        # A QMainWindow takes a single central widget:
        # a plain QWidget holds the layout of both.
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self.__view, 1)  # stretch 1: the view takes all the free space
        layout.addWidget(self.__panel)  # stretch 0: the panel keeps its preferred width
        self.setCentralWidget(central)

        # -- 3. The actions and the menus ----------------------------------------------
        # The actions whose text or state follows the engine are members; __createMenus() sets them up.
        self.__startAction: QAction = QAction(self.tr("&Start"), self)
        self.__stepAction: QAction = QAction(self.tr("S&tep"), self)
        self.__resetAction: QAction = QAction(self.tr("&Reset"), self)
        self.__carCountAction: QAction = QAction(self.tr("&Car count..."), self)
        self.__maxSpeedAction: QAction = QAction(self.tr("&Maximum speed..."), self)
        self.__slowdownAction: QAction = QAction(self.tr("Slo&wdown probability..."), self)
        self.__createMenus()

        # -- 4. The status bar ---------------------------------------------------------
        # Permanent widgets sit on the right and stay;
        # showMessage() writes ephemeral text on the left.
        # Each label takes the size of its template, the longest text expected:
        # a new text repaints the label alone, without a new layout of the window.
        topSpeed = TrafficParameters.SpeedLimit * Traffic.CellLength * 3.6  # km/h
        self.__carCountLabel: QMeasureLabel = QMeasureLabel(self.tr("Cars: {0}").format(self.RoadLength))
        self.__meanSpeedLabel: QMeasureLabel = QMeasureLabel(
            self.tr("Mean speed: {0:.0f} km/h").format(topSpeed)
        )
        self.__stoppedLabel: QMeasureLabel = QMeasureLabel(self.tr("Stopped: {0}").format(self.RoadLength))
        self.statusBar().addPermanentWidget(self.__carCountLabel)
        self.statusBar().addPermanentWidget(self.__meanSpeedLabel)
        self.statusBar().addPermanentWidget(self.__stoppedLabel)
        # A timer reads the measures at a rate the eye can follow: a text changed
        # at every snapshot would cost a repaint each time, for a number nobody
        # has the time to read. showEvent() starts it.
        self.__measureTimer: QTimer = QTimer(self)
        self.__measureTimer.setInterval(self.MeasurePeriod)
        self.__measureTimer.timeout.connect(self.__showMeasures)

        # -- 5. The connections --------------------------------------------------------
        # From the engine to the interface: each snapshot is drawn by the view,
        # and each change of run state updates the actions.
        self.__engine.snapshotReady.connect(self.__view.showSnapshot)
        self.__engine.runStateChanged.connect(self.__showRunState)
        # From the view to the panel: the panel counts the painted frames
        # to measure the GUI thread load.
        self.__panel.setView(self.__view)
        # The actions start from the current run state;
        # runStateChanged only reports the changes that follow.
        self.__showRunState(self.__engine.runState())

    # ====== API parts ======
    # The parts of the window, for the tests and for code that extends the example.

    def engine(self) -> QSimulationEngine[Traffic]:
        """Le moteur qui exécute la simulation, enfant de la fenêtre."""
        return self.__engine

    def view(self) -> QTrafficView:
        """La vue du trafic, à gauche du widget central."""
        return self.__view

    def panel(self) -> QSimulationControlPanel:
        """Le panneau de commande du moteur, à droite de la vue."""
        return self.__panel

    # ====== API simulation ======

    def carCount(self) -> int:
        """Le nombre de voitures demandé à la simulation.

        La simulation l'applique entre deux tics : la barre d'état montre le
        nombre de voitures du dernier instantané reçu. Par défaut :
        `InitialCarCount`, soit ``80``.
        """
        return self.__engine.parameters().count

    @Slot(int)
    def setCarCount(self, count: int) -> None:
        """Change le nombre de voitures et recommence la simulation à l'état initial.

        Le changement passe par `QSimulationEngine.changeParameters`. Le
        champ ``count`` porte la métadonnée ``reset`` : le moteur
        réinitialise la simulation, l'état est recréé, et l'horloge du moteur
        repart de zéro avec lui. Un moteur en marche s'arrête. Un message
        éphémère le confirme dans la barre d'état. Sans réinitialisation, un
        nombre inchangé ou un moteur en erreur, le message dit seulement le
        nombre de voitures.

        Args:
            count: Le nouveau nombre de voitures, ramené entre ``0`` et
                `RoadLength` (``400``).
        """
        # Bounded here: TrafficParameters would refuse a count out of its domain.
        count = max(0, min(count, self.RoadLength))
        old = self.__engine.parameters()
        # The engine sends the new parameters to its thread, between two ticks.
        # count carries the metadata reset: the engine resets the simulation, so
        # the engine clock (time and step count) starts over with the state.
        self.__engine.changeParameters(count=count)
        # No reset for the same count, nor in the Error run state: the engine
        # then only keeps the parameters.
        failed = self.__engine.runState() is QSimulationEngine.RunState.Error
        if needsReset(old, self.__engine.parameters()) and not failed:
            text = self.tr("Simulation restarted with {0} cars.")
        else:
            text = self.tr("Car count set to {0}.")
        self.__showMessage(text.format(count))

    def maxSpeed(self) -> int:
        """La vitesse maximale demandée, en cases par seconde.

        Une case par seconde vaut 27 km/h. Par défaut : ``5``, soit 135 km/h.
        """
        return self.__engine.parameters().maxSpeed

    @Slot(int)
    def setMaxSpeed(self, speed: int) -> None:
        """Change la vitesse maximale, en marche, sans réinitialiser.

        La simulation l'applique au pas suivant : le temps et le nombre de
        pas continuent. Un message éphémère donne la nouvelle vitesse en
        kilomètres par heure.

        Args:
            speed: La nouvelle vitesse maximale, en cases par seconde,
                ramenée entre ``1`` et `TrafficParameters.SpeedLimit` (``9``).
        """
        speed = max(1, min(speed, TrafficParameters.SpeedLimit))
        # A live field: the simulation reads it at the next step, without a reset.
        self.__engine.changeParameters(maxSpeed=speed)
        kilometresPerHour = speed * Traffic.CellLength * 3.6
        self.__showMessage(
            self.tr("Maximum speed set to {0:.0f} km/h.").format(kilometresPerHour)
        )

    def slowdown(self) -> float:
        """La probabilité de ralentir demandée.

        Par défaut : ``0.25``.
        """
        return self.__engine.parameters().slowdown

    @Slot(float)
    def setSlowdown(self, probability: float) -> None:
        """Change la probabilité de ralentir, en marche, sans réinitialiser.

        C'est la probabilité qu'une voiture ralentisse à un pas. La
        simulation l'applique au pas suivant. Un message éphémère le
        confirme dans la barre d'état.

        Args:
            probability: La nouvelle probabilité, ramenée entre ``0`` et
                ``1`` ; une valeur non finie vaut ``0``.
        """
        # Bounded here: TrafficParameters would refuse NaN or a value out of [0, 1].
        if not math.isfinite(probability):
            probability = 0.0
        probability = max(0.0, min(probability, 1.0))
        self.__engine.changeParameters(slowdown=probability)
        self.__showMessage(
            self.tr("Slowdown probability set to {0:.2f}.").format(probability)
        )

    # ====== events ======

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # The engine would also stop when the application quits;
        # stopping it here makes it explicit.
        self.__engine.shutdown()
        super().closeEvent(event)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        # The timer runs only while the window is visible.
        super().showEvent(event)
        self.__measureTimer.start()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        self.__measureTimer.stop()
        super().hideEvent(event)

    # ====== private ======

    def __createMenus(self) -> None:
        # File: quitting closes the window, whose closeEvent() shuts the engine down.
        quitAction = QAction(self.tr("&Quit"), self)
        quitAction.setShortcut(QKeySequence.StandardKey.Quit)
        quitAction.triggered.connect(self.close)
        fileMenu = self.menuBar().addMenu(self.tr("&File"))
        fileMenu.addAction(quitAction)

        # Simulation: each action runs a slot of the window, which sends the command to the engine
        # and leaves an ephemeral message in the status bar.
        self.__startAction.setShortcut(QKeySequence(Qt.Key.Key_Space))
        self.__startAction.triggered.connect(self.__togglePause)
        self.__stepAction.setShortcut(QKeySequence(Qt.Key.Key_S))
        self.__stepAction.triggered.connect(self.__stepOnce)
        self.__resetAction.setShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Key.Key_R))
        self.__resetAction.triggered.connect(self.__resetSimulation)
        self.__carCountAction.triggered.connect(self.__askCarCount)
        self.__maxSpeedAction.triggered.connect(self.__askMaxSpeed)
        self.__slowdownAction.triggered.connect(self.__askSlowdown)
        simulationMenu = self.menuBar().addMenu(self.tr("&Simulation"))
        simulationMenu.addActions([self.__startAction, self.__stepAction, self.__resetAction])
        simulationMenu.addSeparator()
        simulationMenu.addActions([self.__carCountAction, self.__maxSpeedAction, self.__slowdownAction])

        # Help: a short presentation of the application.
        aboutAction = QAction(self.tr("&About"), self)
        aboutAction.triggered.connect(self.__showAbout)
        helpMenu = self.menuBar().addMenu(self.tr("&Help"))
        helpMenu.addAction(aboutAction)

    def __showMessage(self, text: str) -> None:
        # An ephemeral message: it replaces the previous one and clears itself
        # after MessageDuration ms.
        self.statusBar().showMessage(text, self.MessageDuration)

    # -- the commands of the Simulation menu -------------------------------------------
    # A command is a request: the engine handles it in its own thread, a moment later. The message
    # describes the request, from the run state of the engine at the time of the click.

    @Slot()
    def __togglePause(self) -> None:
        running = self.__engine.runState() is QSimulationEngine.RunState.Running
        self.__engine.togglePause()
        self.__showMessage(self.tr("Simulation paused.") if running else self.tr("Simulation started."))

    @Slot()
    def __stepOnce(self) -> None:
        self.__engine.stepOnce()
        self.__showMessage(self.tr("One step forward."))

    @Slot()
    def __resetSimulation(self) -> None:
        self.__engine.reset()
        self.__showMessage(self.tr("Simulation back to its initial state."))

    # -- the dialogs of the settings ---------------------------------------------------
    # A modal dialog returns the chosen value and whether the user accepted it; the public slot does the rest.

    @Slot()
    def __askCarCount(self) -> None:
        count, accepted = QInputDialog.getInt(self, self.tr("Car count"), self.tr("Number of cars:"),
                                              self.carCount(), 0, self.RoadLength)
        if accepted:
            self.setCarCount(count)

    @Slot()
    def __askMaxSpeed(self) -> None:
        speed, accepted = QInputDialog.getInt(self, self.tr("Maximum speed"), self.tr("Cells per second:"),
                                              self.maxSpeed(), 1, TrafficParameters.SpeedLimit)
        if accepted:
            self.setMaxSpeed(speed)

    @Slot()
    def __askSlowdown(self) -> None:
        probability, accepted = QInputDialog.getDouble(self, self.tr("Slowdown probability"),
                                                       self.tr("Probability (0 to 1):"), self.slowdown(),
                                                       0.0, 1.0, 2)
        if accepted:
            self.setSlowdown(probability)

    # -- the other slots ---------------------------------------------------------------

    @Slot()
    def __showAbout(self) -> None:
        QMessageBox.about(self, self.tr("About Traffic"),
                          self.tr("<p>Cars drive around a ring road, following the Nagel-Schreckenberg model: "
                                  "accelerate, brake, slow down at random, move. Jams appear with no cause.</p>"
                                  "<p>The simulation runs in the thread of a <code>QSimulationEngine</code>; "
                                  "the window only draws its snapshots.</p>"
                                  "<p>An example of the <code>edustem</code> simulation library.</p>"))

    @Slot(QSimulationEngine.RunState)
    def __showRunState(self, runState: QSimulationEngine.RunState) -> None:
        # The engine accepts each command in some run states only: the actions follow.
        running = runState is QSimulationEngine.RunState.Running
        self.__startAction.setText(self.tr("&Pause") if running else self.tr("&Start"))
        self.__startAction.setEnabled(runState is not QSimulationEngine.RunState.Error)
        self.__stepAction.setEnabled(runState is QSimulationEngine.RunState.Stopped)

    @Slot()
    def __showMeasures(self) -> None:
        # The measures come from the last snapshot, a frozen copy:
        # the simulation itself is never read. Stopped, the timer still reads it,
        # after a step or a reset; a text equal to the shown one changes nothing.
        # Computing them here, in the GUI thread, keeps frozenState() a plain copy.
        snapshot = self.__engine.lastSnapshot()
        if snapshot is None:
            return
        state = snapshot.state
        if not isinstance(state, TrafficState):
            return
        self.__carCountLabel.setText(self.tr("Cars: {0}").format(state.count))
        self.__meanSpeedLabel.setText(self.tr("Mean speed: {0:.0f} km/h").format(state.meanSpeed() * 3.6))
        self.__stoppedLabel.setText(self.tr("Stopped: {0}").format(state.stoppedCount()))
