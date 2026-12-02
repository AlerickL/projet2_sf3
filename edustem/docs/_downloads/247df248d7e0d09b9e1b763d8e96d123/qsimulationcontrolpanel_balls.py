"""Un panneau de commande qui pilote une simulation de balles qui rebondissent."""

import sys

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QApplication, QFormLayout, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from edustem.pyside6.simulab.core import QSimulationEngine
from edustem.pyside6.simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from edustem.pyside6.simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from edustem.pyside6.simulab.widgets import QSimulationControlPanel


def build() -> QWidget:
    window = QWidget()
    view = QBouncingBallsView()
    panel = QSimulationControlPanel()
    # The balls propose their own tick, at 125 Hz: the engine starts with it.
    engine = QSimulationEngine(BouncingBalls(BouncingBallsParameters(count=50)), window)
    panel.setEngine(engine)
    panel.setView(view)  # the panel counts the frames of the view
    engine.snapshotReady.connect(view.showSnapshot)

    count_spin = QSpinBox()
    count_spin.setRange(1, BouncingBallsParameters.MaxCount)
    count_spin.setKeyboardTracking(False)  # a typed count applies on Enter, not at each digit
    count_spin.setValue(engine.parameters().count)
    parameters = QFormLayout()
    parameters.addRow("Balls", count_spin)
    # The field count is marked reset: the engine restarts the simulation with the new count.
    count_spin.valueChanged.connect(lambda count: engine.changeParameters(count=count))

    def show_count(changed: BouncingBallsParameters) -> None:
        # Restore defaults, in the menu of Reset, changes the count too: the box shows it, without sending it back.
        with QSignalBlocker(count_spin):
            count_spin.setValue(changed.count)

    engine.parametersChanged.connect(show_count)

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
