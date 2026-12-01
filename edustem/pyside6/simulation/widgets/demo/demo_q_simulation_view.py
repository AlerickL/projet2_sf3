"""Démo : une vue minimale dérivée de `QSimulationView`, branchée sur un moteur et un panneau de commande.

La vue dessine l'aiguille de l'exemple de l'horloge : un cadran et un
trait. Elle ne fournit que `QSimulationView.paintState` ; la base garde le
dernier instantané, demande les dessins et les mesure. Le panneau compte
ses images par `QSimulationControlPanel.setView` : le bloc des cadences, et
la part du dessin dans la charge du fil de l'interface, le montrent.

La simulation vient de l'exemple de l'horloge
(`edustem.pyside6.simulation.examples.clock_hand`).
"""

from __future__ import annotations

import sys
from typing import Final, override

from PySide6.QtCore import QLineF, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QApplication, QHBoxLayout, QSizePolicy, QWidget

from ...core import QSimulationEngine, periodForRate
from ...examples.clock_hand.clock_hand import ClockHand, ClockHandState
from .. import QSimulationControlPanel, QSimulationView

_TickRate = 100


def main() -> int:
    app = QApplication(sys.argv)
    window = QWidget()

    # The window owns the engine. The engine shuts itself down when the application quits.
    engine = QSimulationEngine(ClockHand(), window)
    view = _QClockFaceView()
    panel = QSimulationControlPanel(engine)
    panel.setDetail(QSimulationControlPanel.Detail.Extended)

    # Two connections: the snapshots go to the view, and the frames of the view to the panel.
    engine.snapshotReady.connect(view.showSnapshot)
    panel.setView(view)

    # The delivery keeps its default period, about one snapshot per screen refresh.
    engine.setTickPeriod(periodForRate(_TickRate))
    engine.setSpeed(10.0)

    layout = QHBoxLayout(window)
    layout.addWidget(view, 1)
    layout.addWidget(panel)

    window.setWindowTitle("QSimulationView Demo")
    window.show()

    return app.exec()


class _QClockFaceView(QSimulationView[ClockHandState]):
    """Draws a dial and the hand of the last snapshot."""

    BackgroundColor: Final[QColor] = QColor("#10141c")
    DialColor = QColor("#5d6d7e")
    HandColor = QColor("#f5b041")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(ClockHandState, parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # The background is the widget's own: it shows before the first snapshot too.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, self.BackgroundColor)
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    @override
    def sizeHint(self) -> QSize:
        return QSize(360, 360)

    @override
    def paintState(self, painter: QPainter, state: ClockHandState) -> None:
        # The painter is already open, and ends after this call: its transformations last one frame.
        radius = 0.4 * min(self.width(), self.height())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(self.width() / 2.0, self.height() / 2.0)
        painter.setPen(QPen(self.DialColor, 2.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(0.0, 0.0), radius, radius)
        # The angle runs clockwise from noon, as rotate() does on the y axis of Qt, which points down.
        painter.rotate(state.angle)
        hand = QPen(self.HandColor, 4.0)
        hand.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(hand)
        painter.drawLine(QLineF(0.0, 0.0, 0.0, -0.9 * radius))


if __name__ == "__main__":
    sys.exit(main())
