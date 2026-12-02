"""La fenêtre principale de l'exemple : la vue des balles, le panneau de commande, des menus et une barre d'état.

`QBouncingBallsWindow` assemble les pièces de la bibliothèque. Elle crée la
simulation et le moteur, place la vue et le panneau de commande côte à
côte dans le widget central, puis relie le tout. Elle ne contient aucun
calcul de simulation.

Dépendances locales : le moteur et son contrat (``simulab/core``), le
panneau de commande (``simulab/widgets``), la simulation et la vue de
l'exemple (``bouncing_balls``, ``q_bouncing_balls_view``), et les
étiquettes de la barre d'état, d'edustem (``q_measure_label``).
"""

from __future__ import annotations

from typing import Final, override

from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QAction, QCloseEvent, QHideEvent, QKeySequence, QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QMainWindow, QMessageBox, QWidget

from ....widgets.q_measure_label import QMeasureLabel
from ...core import QSimulationEngine, needsReset
from ...widgets import QSimulationControlPanel
from .bouncing_balls import BouncingBalls, BouncingBallsParameters, BouncingBallsState
from .q_bouncing_balls_view import QBouncingBallsView


class QBouncingBallsWindow(QMainWindow):
    """Fenêtre principale qui fait rebondir des balles avec le moteur de simulation.

    C'est l'usage minimal et complet de la bibliothèque : une simulation
    sans Qt (`BouncingBalls`), un moteur qui l'exécute dans son fil
    (`QSimulationEngine`), une vue qui dessine les instantanés
    (`QBouncingBallsView`) et un panneau qui pilote le moteur
    (`QSimulationControlPanel`). Le panneau est prêt à l'emploi : ses
    boutons démarrent, avancent d'un pas ou réinitialisent le moteur, et il
    montre le temps simulé, la vitesse effective et la charge des fils,
    sans code dans la fenêtre. La fenêtre possède le moteur : il est son enfant Qt,
    et elle l'arrête à sa fermeture.

    Le widget central place la vue et le panneau côte à côte, dans un
    `QHBoxLayout`. La vue prend toute la place libre ; le panneau garde sa
    largeur.

    .. rubric:: Les deux sens de la communication

    Le moteur parle à l'interface par ses signaux. Chaque instantané arrive
    par `QSimulationEngine.snapshotReady`, et la vue le dessine. La barre
    d'état lit le dernier instantané (`QSimulationEngine.lastSnapshot`), à
    sa propre cadence. L'interface parle au moteur par ses
    commandes (`QSimulationEngine.togglePause`, `QSimulationEngine.stepOnce`,
    `QSimulationEngine.reset`) et par `QSimulationEngine.changeParameters`.
    Elle n'appelle jamais la simulation, qui vit dans un autre fil.

    .. rubric:: Les menus

    Le menu *File* quitte l'application. Le menu *Simulation* reprend les
    commandes du panneau, avec des raccourcis clavier, et change le nombre
    de balles (`setBallCount`). Le menu *Help* présente l'application.

    .. rubric:: La barre d'état

    Trois informations y restent en permanence. Les deux premières sont lues
    dans le dernier instantané : le nombre de balles et l'énergie mécanique
    totale (`BouncingBallsState.mechanicalEnergy`). Sans frottement,
    l'énergie devrait rester constante : sa lente dérive montre l'erreur du
    calcul pas à pas, la méthode d'Euler de `BouncingBalls`. La troisième est l'échelle du dessin, en pixels
    par mètre, que la vue annonce par
    `QBouncingBallsView.pixelsPerMetreChanged` : elle relie les mètres de la
    simulation à ce que l'écran montre.

    Le nombre de balles et l'énergie se lisent sur un minuteur, toutes les
    `MeasurePeriod` millisecondes (``200``), pendant que la fenêtre est
    visible, et non à chaque instantané. Un texte changé coûte un redessin,
    et l'œil ne lit pas un nombre qui change plus vite. À l'arrêt, le
    minuteur montre aussi l'état atteint après un pas ou une
    réinitialisation. Chaque étiquette est un `QMeasureLabel`, de taille
    fixe, réglée sur le plus long texte attendu : un nouveau texte ne
    redessine que l'étiquette, sans nouvelle mise en page de la fenêtre.

    Chaque action du menu *Simulation* laisse aussi un message éphémère,
    qui s'efface après `MessageDuration` millisecondes (``3000``) : la simulation
    démarre, se met en pause, avance d'un pas, revient à son état initial
    ou change de nombre de balles.

    See Also:
        `BouncingBalls`, `QBouncingBallsView`, `QSimulationEngine`,
        `QSimulationControlPanel`.
    """

    InitialBallCount: Final[int] = 200
    """Le nombre de balles au lancement de l'application."""
    MaximumBallCount: Final[int] = BouncingBallsParameters.MaxCount
    """Le plus grand nombre de balles : `setBallCount` y ramène un nombre plus grand.

    Il vaut `BouncingBallsParameters.MaxCount`, la borne du champ ``count``.
    """
    MessageDuration: Final[int] = 3000
    """La durée d'un message de la barre d'état, en millisecondes."""
    MeasurePeriod: Final[int] = 200
    """La période de lecture des mesures, en millisecondes (5 Hz)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        # tr() marks a text shown to the user for translation; without a
        # translation file, the text stays as is.
        self.setWindowTitle(self.tr("Bouncing balls"))

        # -- 1. The simulation and its engine ------------------------------------------
        # The simulation is handed to the engine and never called directly again.
        # The window owns the engine: the engine is a child of the window and
        # lives in the GUI thread, while the simulation it runs lives in the
        # engine's own thread.
        # The parameters of the simulation: InitialBallCount balls, the other
        # fields at their defaults.
        # The type parameter is the simulation class, not its state: modify()
        # then expects a function of a BouncingBalls.
        parameters = BouncingBallsParameters(count=self.InitialBallCount)
        self.__engine: QSimulationEngine[BouncingBalls] = QSimulationEngine(
            BouncingBalls(parameters), self
        )
        # The engine starts at the configuration that the simulation proposes
        # (engineConfig): a tick at 125 Hz, 8 ms. Each tick computes the steps
        # due to the time elapsed since the previous one (here 8 steps of 1 ms,
        # on average): the simulation runs in real time, at speed 1. The
        # delivery of the snapshots keeps its default period, 16 ms.

        # -- 2. The view and the control panel, side by side ---------------------------
        # The panel drives the engine on its own:
        # its buttons and settings need no code here.
        self.__view: QBouncingBallsView = QBouncingBallsView()
        self.__panel: QSimulationControlPanel = QSimulationControlPanel(self.__engine)
        # A QMainWindow takes a single central widget:
        # a plain QWidget holds the layout of both.
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self.__view, 1)  # stretch 1: the view takes all the free space
        layout.addWidget(self.__panel)  # stretch 0: the panel keeps its preferred width
        self.setCentralWidget(central)

        # -- 3. The actions and the menus ----------------------------------------------
        # The three engine commands of the Simulation menu are members;
        # __createMenus() sets them up.
        # __showRunState() later changes the text of Start and enables or
        # disables Start and Step.
        # The other actions never change after their creation: they stay local
        # to __createMenus().
        self.__startAction: QAction = QAction(self.tr("&Start"), self)
        self.__stepAction: QAction = QAction(self.tr("S&tep"), self)
        self.__resetAction: QAction = QAction(self.tr("&Reset"), self)
        self.__createMenus()

        # -- 4. The status bar ---------------------------------------------------------
        # Permanent widgets sit on the right and stay;
        # showMessage() writes ephemeral text on the left.
        # Each label takes the size of its template, the longest text expected:
        # a new text repaints the label alone, without a new layout of the window.
        self.__ballCountLabel: QMeasureLabel = QMeasureLabel(
            self.tr("Balls: {0}").format(self.MaximumBallCount)
        )
        self.__energyLabel: QMeasureLabel = QMeasureLabel(
            self.tr("Energy: {0:.2f} J").format(999999.99)
        )
        self.__scaleLabel: QMeasureLabel = QMeasureLabel(
            self.tr("Scale: {0:.0f} px/m").format(9999)
        )
        self.statusBar().addPermanentWidget(self.__ballCountLabel)
        self.statusBar().addPermanentWidget(self.__energyLabel)
        self.statusBar().addPermanentWidget(self.__scaleLabel)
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
        # From the view to the status bar: the scale of the drawing,
        # which follows the size of the view.
        self.__view.pixelsPerMetreChanged.connect(self.__showScale)
        # The actions start from the current run state;
        # runStateChanged only reports the changes that follow.
        self.__showRunState(self.__engine.runState())

    # ====== API parts ======
    # The parts of the window, for the tests and for code that extends the example.

    def engine(self) -> QSimulationEngine[BouncingBalls]:
        """Le moteur qui exécute la simulation, enfant de la fenêtre."""
        return self.__engine

    def view(self) -> QBouncingBallsView:
        """La vue des balles, à gauche du widget central."""
        return self.__view

    def panel(self) -> QSimulationControlPanel:
        """Le panneau de commande du moteur, à droite de la vue."""
        return self.__panel

    # ====== API simulation ======

    def ballCount(self) -> int:
        """Le nombre de balles demandé, lu dans les paramètres du moteur.

        La simulation l'applique entre deux tics : la barre d'état montre le
        nombre de balles du dernier instantané reçu. Par défaut :
        `InitialBallCount`, soit ``200``.
        """
        return self.__engine.parameters().count

    @Slot(int)
    def setBallCount(self, count: int) -> None:
        """Change le nombre de balles et recommence la simulation à l'état initial.

        Le changement passe par `QSimulationEngine.changeParameters`. Le
        champ ``count`` porte la métadonnée ``reset`` : le moteur recrée
        l'état, et son horloge repart de zéro avec lui. La réinitialisation
        remet le moteur à l'arrêt : un moteur en marche s'arrête. Un message
        éphémère le confirme dans la barre d'état. Sans réinitialisation, un
        nombre inchangé ou un moteur en erreur, le message dit seulement le
        nombre de balles.

        Args:
            count: Le nouveau nombre de balles, ramené entre ``0`` et
                `MaximumBallCount` (``5000``).
        """
        # Bounded here: BouncingBallsParameters refuses a negative count, and the
        # maximum protects the machine from a computation too heavy.
        count = max(0, min(count, self.MaximumBallCount))
        old = self.__engine.parameters()
        # The engine sends the new parameters to its thread, between two ticks.
        # count carries the metadata reset: the engine resets the simulation, so
        # the engine clock (time and step count) starts over with the state.
        self.__engine.changeParameters(count=count)
        # No reset for the same count, nor in the Error run state: the engine
        # then only keeps the parameters.
        failed = self.__engine.runState() is QSimulationEngine.RunState.Error
        if needsReset(old, self.__engine.parameters()) and not failed:
            text = self.tr("Simulation restarted with {0} balls.")
        else:
            text = self.tr("Ball count set to {0}.")
        self.__showMessage(text.format(count))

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
        ballCountAction = QAction(self.tr("&Ball count..."), self)
        ballCountAction.triggered.connect(self.__askBallCount)
        simulationMenu = self.menuBar().addMenu(self.tr("&Simulation"))
        simulationMenu.addActions([self.__startAction, self.__stepAction, self.__resetAction])
        simulationMenu.addSeparator()
        simulationMenu.addAction(ballCountAction)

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

    @Slot()
    def __askBallCount(self) -> None:
        # A modal dialog: it returns the chosen value and whether the user accepted it.
        # Its arguments: parent, title, label, initial value, minimum, maximum.
        count, accepted = QInputDialog.getInt(self, self.tr("Ball count"), self.tr("Number of balls:"),
                                              self.ballCount(), 0, self.MaximumBallCount)
        if accepted:
            self.setBallCount(count)

    # -- the other slots ---------------------------------------------------------------

    @Slot()
    def __showAbout(self) -> None:
        QMessageBox.about(self, self.tr("About Bouncing balls"),
                          self.tr("<p>Balls fall and bounce in a box. The simulation runs in the thread "
                                  "of a <code>QSimulationEngine</code>; the window only draws its snapshots.</p>"
                                  "<p>A minimal example of the <code>edustem</code> simulation library.</p>"))

    @Slot(QSimulationEngine.RunState)
    def __showRunState(self, runState: QSimulationEngine.RunState) -> None:
        # The engine accepts each command in some run states only: the actions follow.
        running = runState is QSimulationEngine.RunState.Running
        self.__startAction.setText(self.tr("&Pause") if running else self.tr("&Start"))
        self.__startAction.setEnabled(runState is not QSimulationEngine.RunState.Error)
        self.__stepAction.setEnabled(runState is QSimulationEngine.RunState.Stopped)

    @Slot()
    def __showMeasures(self) -> None:
        # The measures come from the frozen state of the last snapshot:
        # the simulation itself is never read. While the engine is stopped, the
        # timer still reads it: a step or a reset delivers a snapshot. A text equal
        # to the shown one changes nothing.
        # Computing the energy here, in the GUI thread, keeps the frozenState()
        # of the simulation a plain copy: the engine step pays for the copy only,
        # and the energy is computed at the rate of the timer.
        # There is no snapshot before the first delivery. A snapshot carries a
        # state of any type: isinstance() checks the type before the state is
        # read, and tells the type checker that state is a BouncingBallsState.
        # This engine runs a BouncingBalls: the second return never happens here.
        snapshot = self.__engine.lastSnapshot()
        if snapshot is None:
            return
        state = snapshot.state
        if not isinstance(state, BouncingBallsState):
            return
        self.__ballCountLabel.setText(self.tr("Balls: {0}").format(state.count))
        energy = state.mechanicalEnergy()
        self.__energyLabel.setText(self.tr("Energy: {0:.2f} J").format(energy))

    @Slot(float)
    def __showScale(self, pixelsPerMetre: float) -> None:
        self.__scaleLabel.setText(self.tr("Scale: {0:.0f} px/m").format(pixelsPerMetre))
