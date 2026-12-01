"""La période d'une onde, calculée à partir de sa fréquence."""

import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QLabel, QSlider, QWidget

from edustem.pyside6.widgets.q_slider_spin_box import QRealSliderSpinBox


def build() -> QWidget:
    window = QWidget()
    frequency = QRealSliderSpinBox()
    frequency.setDecimals(1)
    frequency.setRange(0.5, 20.0)
    frequency.setSingleStep(0.5)
    frequency.setValue(2.5)
    frequency.setSuffix(" Hz")
    frequency.setTickPosition(QSlider.TickPosition.TicksBelow)
    frequency.setTickInterval(2.5)

    period = QLabel()
    frequency.valueChanged.connect(
        lambda f: period.setText(frequency.locale().toString(1 / f, "f", 3) + " s"))
    period.setText(frequency.locale().toString(1 / frequency.value(), "f", 3) + " s")

    layout = QFormLayout(window)
    layout.addRow("Fréquence", frequency)
    layout.addRow("Période", period)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealSliderSpinBox")
    window.show()
    sys.exit(app.exec())
