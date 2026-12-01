"""Une bande de longueurs d'onde choisie dans le spectre visible."""

import sys

from PySide6.QtWidgets import QApplication, QLabel, QSlider, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_range_slider import QRangeSlider


def build() -> QWidget:
    window = QWidget()
    slider = QRangeSlider()
    slider.setLimits(380, 750)                  # the visible spectrum, in nanometres
    slider.setRange(495, 570)                   # the green band
    slider.setTickPosition(QSlider.TickPosition.TicksBelow)
    slider.setTickInterval(50)
    label = QLabel()

    def show_band(lower: int, upper: int) -> None:
        label.setText(f"Bande choisie : {slider.text()} nm, soit {upper - lower} nm de large")

    slider.rangeChanged.connect(show_band)
    show_band(*slider.range())

    layout = QVBoxLayout(window)
    layout.addWidget(QLabel("Longueur d'onde de la lumière visible, de 380 à 750 nm"))
    layout.addWidget(slider)
    layout.addWidget(label)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRangeSlider")
    window.show()
    sys.exit(app.exec())
