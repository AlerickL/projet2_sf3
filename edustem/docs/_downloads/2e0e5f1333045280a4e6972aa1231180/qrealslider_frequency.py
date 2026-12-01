"""Un curseur à échelle logarithmique qui règle une fréquence audible, de 20 Hz à 20 kHz."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QSlider, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_real_slider import QRealSlider


def build() -> QWidget:
    window = QWidget()
    caption = QLabel()
    slider = QRealSlider(Qt.Orientation.Horizontal)
    slider.setRange(20.0, 20000.0)
    slider.setScale(QRealSlider.Scale.Logarithmic)
    slider.setTickPosition(QSlider.TickPosition.TicksBelow)  # one tick per decade

    def show_frequency(f: float) -> None:
        caption.setText(f"Fréquence f = {f:.0f} Hz, période T = {1000 / f:.2f} ms")

    slider.valueChanged.connect(show_frequency)
    slider.setValue(440.0)

    layout = QVBoxLayout(window)
    layout.addWidget(caption)
    layout.addWidget(slider)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealSlider")
    window.show()
    sys.exit(app.exec())
