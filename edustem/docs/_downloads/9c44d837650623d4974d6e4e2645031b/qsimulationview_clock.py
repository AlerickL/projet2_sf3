"""Une vue minimale dérivée de QSimulationView : le cadran d'une horloge et son aiguille des secondes."""

import sys
from typing import override

from PySide6.QtCore import QLineF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulation.core import QSimulationEngine
from edustem.pyside6.simulation.examples.clock_hand.clock_hand import ClockHand, ClockHandState
from edustem.pyside6.simulation.widgets import QSimulationView


class QClockFaceView(QSimulationView[ClockHandState]):
    """Dessine un cadran et l'aiguille du dernier instantané reçu."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(ClockHandState, parent)
        # A plain background is the widget's own: it shows before the first snapshot too.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor("#10141c"))
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    @override
    def sizeHint(self) -> QSize:
        return QSize(320, 320)

    @override
    def paintState(self, painter: QPainter, state: ClockHandState) -> None:
        # The painter is already open on the widget, and ends after this call.
        radius = 0.4 * min(self.width(), self.height())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.setPen(QPen(QColor("#5d6d7e"), 2.0))
        for _ in range(12):
            painter.drawLine(QLineF(0.0, -0.85 * radius, 0.0, -radius))
            painter.rotate(30.0)
        painter.rotate(state.angle)
        hand = QPen(QColor("#f5b041"), 4.0)
        hand.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(hand)
        painter.drawLine(QLineF(0.0, 0.0, 0.0, -0.9 * radius))


def build() -> QWidget:
    view = QClockFaceView()
    # The view owns the engine. The initial state arrives at the next turn of the event loop.
    engine = QSimulationEngine(ClockHand(), view)
    engine.snapshotReady.connect(view.showSnapshot)
    return view


if __name__ == "__main__":
    app = QApplication(sys.argv)
    view = build()
    view.setWindowTitle("QSimulationView")
    view.show()
    sys.exit(app.exec())
