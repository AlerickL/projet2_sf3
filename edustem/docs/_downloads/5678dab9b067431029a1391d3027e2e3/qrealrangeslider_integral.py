"""L'aire sous une parabole, entre deux bornes choisies au curseur."""

import sys

from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_range_slider import QRealRangeSlider


def build() -> QWidget:
    window = QWidget()
    slider = QRealRangeSlider()
    slider.setLimits(-2.0, 2.0)
    slider.setRange(-1.0, 1.5)
    label = QLabel()

    def show_area(a: float, b: float) -> None:
        area = (b**3 - a**3) / 3                # the integral of x² from a to b
        label.setText(f"∫ x² dx sur {slider.text()} = {slider.locale().toString(area, 'f', 3)}")

    slider.rangeChanged.connect(show_area)
    show_area(*slider.range())

    layout = QVBoxLayout(window)
    layout.addWidget(QLabel("Bornes d'intégration de f(x) = x², dans [-2, 2]"))
    layout.addWidget(slider)
    layout.addWidget(label)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealRangeSlider")
    window.show()
    sys.exit(app.exec())
