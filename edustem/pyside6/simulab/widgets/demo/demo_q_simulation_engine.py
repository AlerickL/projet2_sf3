"""Démo : le branchement minimal d'un `QSimulationEngine`, sans panneau de commande.

Une vue dessine le dernier instantané reçu. Un bouton démarre ou arrête le
moteur, un autre le remet à zéro. La simulation propose un tic de 125 Hz
(`Simulation.engineConfig`) ; la démo le règle ensuite à une autre
fréquence, par `periodForRate`, pour montrer l'API. La livraison garde sa
période par défaut,
`QSimulationEngine.DefaultDeliveryPeriod` : un peu moins que l'intervalle
d'un écran à 60 Hz.

Un troisième bouton arrête le moteur définitivement. Le moteur l'annonce
par `QSimulationEngine.shutDownChanged`, même s'il était déjà arrêté : la
démo grise alors ses boutons et affiche l'arrêt.

La simulation et sa vue viennent de l'exemple des balles
(`edustem.pyside6.simulab.examples.bouncing_balls`).
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ...core import QSimulationEngine, periodForRate
from ...examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from ...examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView

_TickRate = 120


def main() -> int:
    app = QApplication(sys.argv)
    window = QWidget()

    # The window owns the engine. The engine shuts itself down when the application quits.
    engine = QSimulationEngine(BouncingBalls(BouncingBallsParameters(count=200)), window)
    view = QBouncingBallsView()
    engine.snapshotReady.connect(view.showSnapshot)

    # The engine starts at the tick the balls propose; an explicit setting replaces it. A paced tick runs in
    # real time. The delivery keeps its default period, about one snapshot per screen refresh.
    engine.setTickPeriod(periodForRate(_TickRate))

    runButton = QPushButton("Start")
    runButton.clicked.connect(engine.togglePause)
    resetButton = QPushButton("Reset")
    resetButton.clicked.connect(engine.reset)
    shutDownButton = QPushButton("Shut down")
    shutDownButton.clicked.connect(engine.shutdown)
    runStateLabel = QLabel("Stopped")

    def showRunState(runState: QSimulationEngine.RunState) -> None:
        running = runState is QSimulationEngine.RunState.Running
        runButton.setText("Pause" if running else "Start")
        runStateLabel.setText(runState.name)

    # Shutting down a stopped engine changes no run state: only this signal tells.
    def showShutDown() -> None:
        for button in (runButton, resetButton, shutDownButton):
            button.setEnabled(False)
        runStateLabel.setText("Shut down")

    engine.runStateChanged.connect(showRunState)
    engine.shutDownChanged.connect(showShutDown)

    buttons = QHBoxLayout()
    buttons.addWidget(runButton)
    buttons.addWidget(resetButton)
    buttons.addWidget(shutDownButton)
    buttons.addStretch()
    buttons.addWidget(runStateLabel)
    layout = QVBoxLayout(window)
    layout.addLayout(buttons)
    layout.addWidget(view, 1)

    window.setWindowTitle("QSimulationEngine Demo")
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
