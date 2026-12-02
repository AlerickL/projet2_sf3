"""Une vue minimale dérivée de QSimulationView : le cadran d'une horloge et son aiguille des secondes."""

import sys
from typing import override

from PySide6.QtCore import QLineF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.simulab.core import QSimulationEngine
from edustem.pyside6.simulab.examples.clock_hand.clock_hand import ClockHand, ClockHandState
from edustem.pyside6.simulab.widgets import QSimulationView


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
        # The dial has a radius of 1, in a box of 2.5: it takes 80 % of the smaller side.
        # The y axis keeps the direction of Qt, which points down.
        self._fitInView(painter, QRectF(-1.25, -1.25, 2.5, 2.5), yUp=False)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Cosmetic pens keep their width in pixels, whatever the scale.
        ticks = QPen(QColor("#5d6d7e"), 2.0)
        ticks.setCosmetic(True)
        painter.setPen(ticks)
        for _ in range(12):
            painter.drawLine(QLineF(0.0, -0.85, 0.0, -1.0))
            painter.rotate(30.0)
        painter.rotate(state.angle)
        hand = QPen(QColor("#f5b041"), 4.0)
        hand.setCosmetic(True)
        hand.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(hand)
        painter.drawLine(QLineF(0.0, 0.0, 0.0, -0.9))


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
