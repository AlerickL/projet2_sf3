"""Simulab avec deux panneaux, les balles et le trafic : un onglet par simulation, un seul panneau de commande."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_panel import QBouncingBallsPanel
from edustem.pyside6.simulation.examples.traffic.q_traffic_panel import QTrafficPanel
from edustem.pyside6.simulation.widgets.q_simulab_window import QSimulabWindow


def build() -> QWidget:
    window = QSimulabWindow()
    balls = QBouncingBallsPanel()
    window.addSimulationPanel(balls)
    window.addSimulationPanel(QTrafficPanel())
    # A stopped engine computes one step per command: the balls fall for a moment.
    for _ in range(300):
        balls.engine().stepOnce()
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.resize(1100, 700)
    window.show()
    sys.exit(app.exec())
