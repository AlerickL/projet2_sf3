"""Le domaine d'une fonction, avec son centre et sa longueur."""

import math
import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_range_spin_box import QRealRangeSpinBox


def build() -> QWidget:
    window = QWidget()
    domain = QRealRangeSpinBox()
    domain.setPrefix("x ∈ ")
    domain.setLimits(-10.0, 10.0)
    domain.setRange(-math.pi, math.pi)  # rounded to two decimals: [-3.14, 3.14]
    domain.setSingleStep(0.25)
    center = QLabel()
    length = QLabel()

    def show_measures() -> None:
        center.setText(domain.textFromValue(domain.center()))
        length.setText(domain.textFromValue(domain.length()))

    domain.rangeChanged.connect(show_measures)
    show_measures()

    layout = QFormLayout(window)
    layout.addRow("Domaine de sin(x) :", domain)
    layout.addRow("Centre :", center)
    layout.addRow("Longueur :", length)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealRangeSpinBox")
    window.show()
    sys.exit(app.exec())
