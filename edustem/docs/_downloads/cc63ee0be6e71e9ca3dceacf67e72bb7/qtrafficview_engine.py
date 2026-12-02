"""Une vue qui dessine la route et cinq minutes de son diagramme espace-temps, livrées par le moteur de simulation."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulab.core import QSimulationEngine
from edustem.pyside6.simulab.examples.traffic.q_traffic_view import QTrafficView
from edustem.pyside6.simulab.examples.traffic.traffic import Traffic, TrafficParameters


def build() -> QWidget:
    view = QTrafficView()
    # Five minutes of traffic, computed before the simulation is handed to the engine.
    traffic = Traffic(TrafficParameters(count=100))
    for _ in range(Traffic.HistoryLength):
        traffic.step()
    # The view owns the engine. A stopped engine still delivers the current state, at the first turn of the event loop.
    engine = QSimulationEngine(traffic, view)
    engine.snapshotReady.connect(view.showSnapshot)
    return view


if __name__ == "__main__":
    app = QApplication(sys.argv)
    view = build()
    view.setWindowTitle("QTrafficView")
    view.show()
    sys.exit(app.exec())
