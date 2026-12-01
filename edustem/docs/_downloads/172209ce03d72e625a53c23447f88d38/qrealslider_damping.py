"""Un curseur qui règle le taux d'amortissement d'un oscillateur."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QSlider, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_real_slider import QRealSlider


def build() -> QWidget:
    window = QWidget()
    caption = QLabel()
    slider = QRealSlider(Qt.Orientation.Horizontal)
    slider.setRange(0.0, 2.0)
    slider.setTickPosition(QSlider.TickPosition.TicksBelow)
    slider.setTickInterval(0.25)

    def show_regime(zeta: float) -> None:
        regime = "sous-amorti" if zeta < 1 else "critique" if zeta == 1 else "sur-amorti"
        caption.setText(f"Taux d'amortissement ζ = {zeta:.2f} : régime {regime}")

    slider.valueChanged.connect(show_regime)
    slider.setValue(0.7)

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
