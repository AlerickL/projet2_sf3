"""La fenêtre du trafic après deux minutes de route, avancées pas à pas : la vue, le panneau de commande, les menus et la barre d'état."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.examples.traffic.q_traffic_window import QTrafficWindow


def build() -> QWidget:
    window = QTrafficWindow()
    # A stopped engine computes one step per command: 120 steps, two minutes of traffic.
    for _ in range(120):
        window.engine().stepOnce()
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.resize(1100, 600)
    window.show()
    sys.exit(app.exec())
