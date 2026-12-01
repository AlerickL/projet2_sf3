"""La fenêtre principale de l'exemple : la vue des balles, le panneau de commande, des menus et une barre d'état.

`QBouncingBallsWindow` assemble les pièces de la bibliothèque. Elle crée la
simulation et le moteur, place la vue et le panneau de commande côte à
côte dans le widget central, puis relie le tout. Elle ne contient aucun
calcul de simulation.

Dépendances locales : le moteur et son contrat (``simulation/core``), le
panneau de commande (``simulation/widgets``), la simulation et la vue de
l'exemple (``bouncing_balls``, ``q_bouncing_balls_view``).
"""

from __future__ import annotations

from typing import Any, Final, override

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QLabel, QMainWindow, QMessageBox, QWidget

from ...core import QSimulationEngine, Snapshot, periodForRate
from ...widgets import QSimulationControlPanel
from .bouncing_balls import BouncingBalls, BouncingBallsState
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
    par `QSimulationEngine.snapshotReady` : la vue le dessine, et la barre
    d'état en tire ses informations. L'interface parle au moteur par ses
    commandes (`QSimulationEngine.togglePause`, `QSimulationEngine.stepOnce`,
    `QSimulationEngine.reset`) et par `QSimulationEngine.modify`. Elle
    n'appelle jamais la simulation, qui vit dans un autre fil.

    .. rubric:: Les menus

    Le menu *File* quitte l'application. Le menu *Simulation* reprend les
    commandes du panneau, avec des raccourcis clavier, et change le nombre
    de balles (`setBallCount`). Le menu *Help* présente l'application.

    .. rubric:: La barre d'état

    Trois informations y restent en permanence. Les deux premières sont lues
    dans le dernier instantané : le nombre de balles et l'énergie mécanique
    totale (`BouncingBallsState.mechanical_energy`). Sans frottement,
    l'énergie devrait rester constante : sa lente dérive montre l'erreur du
    calcul pas à pas, la méthode d'Euler de `BouncingBalls`. La troisième est l'échelle du dessin, en pixels
    par mètre, que la vue annonce par
    `QBouncingBallsView.pixelsPerMetreChanged` : elle relie les mètres de la
    simulation à ce que l'écran montre.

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
    MaximumBallCount: Final[int] = 5000
    """Le plus grand nombre de balles : `setBallCount` y ramène un nombre plus grand."""
    TickRate: Final[float] = 125.0
    """La fréquence du tic du moteur, en hertz : 8 ms par tic, sans arrondi."""
    MessageDuration: Final[int] = 3000
    """La durée d'un message de la barre d'état, en millisecondes."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        # tr() marks a text shown to the user for translation; without a
        # translation file, the text stays as is.
        self.setWindowTitle(self.tr("Bouncing balls"))
        self.__ballCount: int = self.InitialBallCount

        # -- 1. The simulation and its engine ------------------------------------------
        # The simulation is handed to the engine and never called directly again.
        # The window owns the engine: the engine is a child of the window and
        # lives in the GUI thread, while the simulation it runs lives in the
        # engine's own thread.
        # The type parameter is the simulation class, not its state: modify()
        # then expects a function of a BouncingBalls.
        self.__engine: QSimulationEngine[BouncingBalls] = QSimulationEngine(
            BouncingBalls(self.__ballCount), self
        )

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
        self.__ballCountLabel: QLabel = QLabel()
        self.__energyLabel: QLabel = QLabel()
        self.__scaleLabel: QLabel = QLabel()
        self.statusBar().addPermanentWidget(self.__ballCountLabel)
        self.statusBar().addPermanentWidget(self.__energyLabel)
        self.statusBar().addPermanentWidget(self.__scaleLabel)

        # -- 5. The connections --------------------------------------------------------
        # From the engine to the interface: each snapshot is drawn by the view
        # and summed up in the status bar, and each change of run state updates
        # the actions.
        self.__engine.snapshotReady.connect(self.__view.showSnapshot)
        self.__engine.snapshotReady.connect(self.__showMeasures)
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

        # -- 6. The rhythm of the engine -----------------------------------------------
        # By default, the engine ticks as fast as possible, one step per tick,
        # and ignores the real time.
        # With a tick period, each tick computes the steps due to the time
        # elapsed since the previous one (here 8 steps of 1 ms per tick, on
        # average): the simulation then runs in real time, at speed 1.
        # periodForRate() rounds to whole milliseconds: 125 Hz gives 8 ms without
        # rounding. 120 Hz would also round to 8 ms, which ticks at 125 Hz: 125
        # states the actual rate.
        # The delivery, the sending of a snapshot to the interface, keeps its own
        # default period, 16 ms, a little less than the interval of a 60 Hz screen.
        self.__engine.setTickPeriod(periodForRate(self.TickRate))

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
        """Le nombre de balles demandé à la simulation.

        La simulation l'applique entre deux tics : la barre d'état montre le
        nombre de balles du dernier instantané reçu. Par défaut :
        `InitialBallCount`, soit ``200``.
        """
        return self.__ballCount

    @Slot(int)
    def setBallCount(self, count: int) -> None:
        """Change le nombre de balles et recommence la simulation à l'état initial.

        La modification passe par `QSimulationEngine.modify`, avec sa
        réinitialisation : l'état est recréé, et l'horloge du moteur repart
        de zéro avec lui. La réinitialisation remet le moteur à l'arrêt : un
        moteur en marche s'arrête. Un message éphémère
        le confirme dans la barre d'état.

        Args:
            count: Le nouveau nombre de balles, ramené entre ``0`` et
                `MaximumBallCount` (``5000``).
        """
        count = max(0, min(count, self.MaximumBallCount))
        self.__ballCount = count
        # The modification runs later, in the engine thread: it captures the
        # local count, never reassigned, never a widget, and the simulation it
        # receives is the engine's, never touched from this thread.
        # reset=True: the state is recreated, so the engine clock (time and step
        # count) starts over with it.
        # The engine's reset also calls reset() on the simulation: the state is
        # drawn twice, from the same seed, so the result is the same. The engine
        # clock is the reason for reset=True.
        self.__engine.modify(lambda simulation: simulation.set_count(count), reset=True)
        self.__showMessage(
            self.tr("Simulation restarted with {0} balls.").format(count)
        )

    # ====== events ======

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # The engine would also stop when the application quits;
        # stopping it here makes it explicit.
        self.__engine.shutdown()
        super().closeEvent(event)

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
                                              self.__ballCount, 0, self.MaximumBallCount)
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

    @Slot(Snapshot)
    def __showMeasures(self, snapshot: Snapshot[Any]) -> None:
        # The measures come from the frozen state the snapshot carries:
        # the simulation itself is never read.
        # Computing the energy here, in the GUI thread, keeps the frozen_state()
        # of the simulation a plain copy.
        # The signal carries a Snapshot of any state: isinstance() checks the
        # type before the state is read, and tells the type checker which state
        # it is.
        state = snapshot.state
        if not isinstance(state, BouncingBallsState):
            return
        self.__ballCountLabel.setText(self.tr("Balls: {0}").format(state.count))
        self.__energyLabel.setText(self.tr("Energy: {0:.2f} J").format(state.mechanical_energy()))

    @Slot(float)
    def __showScale(self, pixelsPerMetre: float) -> None:
        self.__scaleLabel.setText(self.tr("Scale: {0:.0f} px/m").format(pixelsPerMetre))
