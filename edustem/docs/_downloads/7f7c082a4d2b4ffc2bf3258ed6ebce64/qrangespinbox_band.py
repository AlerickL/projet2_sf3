"""Une bande de fréquences en hertz, et sa largeur."""

import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_range_spin_box import QRangeSpinBox


def build() -> QWidget:
    window = QWidget()
    band = QRangeSpinBox()
    band.setLimits(20, 20000)           # the audible frequencies
    band.setRange(300, 3400)            # the voice band of a telephone line
    band.setSingleStep(10)
    band.setSuffix(" Hz")
    width = QLabel()

    def show_width(lower: int, upper: int) -> None:
        width.setText(f"{upper - lower} Hz")

    band.rangeChanged.connect(show_width)
    show_width(*band.range())

    layout = QFormLayout(window)
    layout.addRow("Bande passante :", band)
    layout.addRow("Largeur :", width)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRangeSpinBox")
    window.show()
    sys.exit(app.exec())
