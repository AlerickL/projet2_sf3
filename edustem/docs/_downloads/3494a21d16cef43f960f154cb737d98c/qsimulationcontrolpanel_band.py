"""Un panneau de commande en bande, sous la vue d'une simulation de balles qui rebondissent."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFormLayout, QSpinBox, QVBoxLayout, QWidget

from edustem.pyside6.simulation.core import QSimulationEngine, periodForRate
from edustem.pyside6.simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls
from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from edustem.pyside6.simulation.widgets import QSimulationControlPanel


def build() -> QWidget:
    window = QWidget()
    view = QBouncingBallsView()
    panel = QSimulationControlPanel()
    # A low band: the essential content, buttons as icons, two settings.
    panel.setOrientation(Qt.Orientation.Horizontal)
    panel.setDetail(QSimulationControlPanel.Detail.Minimal)
    panel.setCompactGroups(QSimulationControlPanel.CompactGroup.Buttons)
    panel.setVisibleSettings(QSimulationControlPanel.Setting.Speed | QSimulationControlPanel.Setting.TickPeriod)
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

    # The band takes the width under the view, and masks what does not fit.
    layout = QVBoxLayout(window)
    layout.addWidget(view, 1)
    layout.addWidget(panel)
    layout.addLayout(parameters)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QSimulationControlPanel")
    window.show()
    sys.exit(app.exec())
