"""Un panneau de commande qui pilote une simulation de balles qui rebondissent."""

import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from edustem.pyside6.simulation.core import QSimulationEngine, periodForRate
from edustem.pyside6.simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls
from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from edustem.pyside6.simulation.widgets import QSimulationControlPanel


def build() -> QWidget:
    window = QWidget()
    view = QBouncingBallsView()
    panel = QSimulationControlPanel()
    engine = QSimulationEngine(BouncingBalls(count=50), window)
    panel.setEngine(engine)
    panel.setView(view)  # the panel counts the frames of the view
    engine.snapshotReady.connect(view.showSnapshot)
    engine.setTickPeriod(periodForRate(60))

    count_spin = QSpinBox()
    count_spin.setRange(1, 1000)
    count_spin.setValue(50)
    parameters = QFormLayout()
    parameters.addRow("Balls", count_spin)

    def apply_count(count: int) -> None:
        # The value is captured: the modification runs in the engine thread.
        # The state is recreated: reset=True starts the clock over.
        engine.modify(lambda simulation: simulation.set_count(count), reset=True)

    count_spin.valueChanged.connect(apply_count)

    column = QVBoxLayout()
    column.addWidget(panel, 1)
    column.addLayout(parameters)
    layout = QHBoxLayout(window)
    layout.addLayout(column)
    layout.addWidget(view, 1)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QSimulationControlPanel")
    window.show()
    sys.exit(app.exec())
