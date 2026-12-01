"""Une fenêtre de 2 s qui parcourt un enregistrement de 60 s."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_real_slider import QRealScrollBar

DURATION = 60.0  # length of the recording, in seconds
WINDOW = 2.0  # width of the visible window, in seconds


def build() -> QWidget:
    window = QWidget()
    caption = QLabel()
    bar = QRealScrollBar(Qt.Orientation.Horizontal)
    bar.setRange(0.0, DURATION - WINDOW)
    bar.setPageStep(WINDOW)  # the handle stands for the visible window
    bar.setSingleStep(0.1)

    def show_window(start: float) -> None:
        caption.setText(f"Signal affiché de t = {start:.2f} s à t = {start + WINDOW:.2f} s, sur {DURATION:.0f} s")

    bar.valueChanged.connect(show_window)
    bar.setValue(12.5)

    layout = QVBoxLayout(window)
    layout.addWidget(caption)
    layout.addWidget(bar)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealScrollBar")
    window.show()
    sys.exit(app.exec())
