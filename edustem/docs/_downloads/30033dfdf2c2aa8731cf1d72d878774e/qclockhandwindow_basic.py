"""La fenêtre de l'aiguille, à l'arrêt : les quatre aiguilles dessinées par des flèches, et le panneau de commande."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.examples.clock_hand.q_clock_hand_window import QClockHandWindow


def build() -> QWidget:
    # The window creates its simulation and its engine; the Start button of the panel runs it.
    return QClockHandWindow()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.show()
    sys.exit(app.exec())
