"""Un long chemin de fichier, élidé à gauche, au milieu, à droite, puis en gardant son dernier dossier."""

import re
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontMetricsF
from PySide6.QtWidgets import QApplication, QFormLayout, QFrame, QWidget

from edustem.pyside6.widgets.q_text_label import QTextLabel

PATH = "C:/Users/student/Documents/physics/lab/pendulum/2026-11-23/damped_pendulum_with_air_resistance/trial_03.csv"


def build() -> QWidget:
    def keepLastFolder(text: str, metrics: QFontMetricsF, width: float) -> str:
        match = re.search(r"[^/]+/[^/]+$", text)   # the last folder and the file name
        tail = match.group() if match else ""
        room = width - metrics.horizontalAdvance(tail)
        if match is None or room <= 0:
            return QTextLabel.elided(text, metrics, Qt.TextElideMode.ElideMiddle, width)
        return QTextLabel.elided(text[:match.start()], metrics, Qt.TextElideMode.ElideRight, room) + tail

    window = QWidget()
    layout = QFormLayout(window)
    for title, mode, function in (("Left", Qt.TextElideMode.ElideLeft, None),
                                  ("Middle", Qt.TextElideMode.ElideMiddle, None),
                                  ("Right", Qt.TextElideMode.ElideRight, None),
                                  ("Last folder kept", Qt.TextElideMode.ElideRight, keepLastFolder)):
        label = QTextLabel(PATH)
        label.setFrameShape(QFrame.Shape.StyledPanel)
        label.setElideMode(mode)
        label.setElideFunction(function)
        layout.addRow(title, label)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QTextLabel")
    window.show()
    sys.exit(app.exec())
