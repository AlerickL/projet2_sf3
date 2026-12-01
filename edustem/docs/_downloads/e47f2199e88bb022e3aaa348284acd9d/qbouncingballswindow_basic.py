"""La fenêtre des balles, à l'arrêt : la vue, le panneau de commande, les menus et la barre d'état."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_window import QBouncingBallsWindow


def build() -> QWidget:
    # The window creates its simulation and its engine; Simulation > Start (Space) runs it.
    return QBouncingBallsWindow()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.resize(1000, 640)
    window.show()
    sys.exit(app.exec())
