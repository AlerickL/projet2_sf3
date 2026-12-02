"""Une vue qui dessine l'état initial de cent balles, livré par le moteur de simulation."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulab.core import QSimulationEngine
from edustem.pyside6.simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from edustem.pyside6.simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView


def build() -> QWidget:
    view = QBouncingBallsView()
    # The view owns the engine. A stopped engine still delivers the initial state, at the first turn of the event loop.
    engine = QSimulationEngine(BouncingBalls(BouncingBallsParameters(count=100)), view)
    engine.snapshotReady.connect(view.showSnapshot)
    return view


if __name__ == "__main__":
    app = QApplication(sys.argv)
    view = build()
    view.setWindowTitle("QBouncingBallsView")
    view.show()
    sys.exit(app.exec())
