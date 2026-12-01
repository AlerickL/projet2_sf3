"""Un panneau de simulation, celui des balles : sa vue, son réglage et ses mesures, sans la fenêtre qui l'accueille."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_panel import QBouncingBallsPanel


def build() -> QWidget:
    panel = QBouncingBallsPanel()
    # A stopped engine computes one step per command: the balls fall for a moment.
    for _ in range(300):
        panel.engine().stepOnce()
    return panel


if __name__ == "__main__":
    app = QApplication(sys.argv)
    panel = build()
    panel.resize(900, 600)
    panel.show()
    sys.exit(app.exec())
