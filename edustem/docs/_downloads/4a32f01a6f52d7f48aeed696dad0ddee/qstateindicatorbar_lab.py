"""Les voyants d'un montage de laboratoire : appareils, capteur, température et alarme."""

import sys

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_state_indicator_bar import QStateIndicatorBar, QStateSet


def build() -> QWidget:
    bar = QStateIndicatorBar()
    bar.addIndicators(["Pompe", "Chauffage"], QStateSet.activity())
    bar.addIndicator("Capteur", QStateSet.connection(), shape=QStateIndicatorBar.Shape.Rectangular)
    temperatures = QStateSet.gradient("#ffe082", "#b71c1c", ["< 20 °C", "20 à 40 °C", "40 à 60 °C", "> 60 °C"])
    bar.addIndicator("Température", temperatures, shape=QStateIndicatorBar.Shape.Diamond)
    bar.addIndicator("Alarme", QStateSet.severity(), shape=QStateIndicatorBar.Shape.TriangleUp)
    bar.setBevel(QStateIndicatorBar.Bevel.Raised)
    bar.setFinish(QStateIndicatorBar.Finish.Glossy)

    bar.setStates([2, 1, 1, 2, 0])
    bar.setState(4, bar.stateIndexOf(4, "Warning"))

    window = QWidget()
    layout = QVBoxLayout(window)
    layout.addWidget(bar)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QStateIndicatorBar")
    window.show()
    sys.exit(app.exec())
