"""Un bouton rotatif qui règle une consigne de température au demi-degré."""

import sys

from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_real_slider import QRealDial


def build() -> QWidget:
    window = QWidget()
    caption = QLabel()
    dial = QRealDial()
    dial.setDecimals(1)
    dial.setRange(15.0, 30.0)
    dial.setSingleStep(0.5)
    dial.setPageStep(2.0)
    dial.setNotchesVisible(True)
    dial.setFixedSize(100, 100)

    def show_setpoint(celsius: float) -> None:
        caption.setText(f"Consigne : {celsius:.1f} °C ({celsius + 273.15:.2f} K)")

    dial.valueChanged.connect(show_setpoint)
    dial.setValue(21.5)

    layout = QHBoxLayout(window)
    layout.addWidget(dial)
    layout.addWidget(caption, 1)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QRealDial")
    window.show()
    sys.exit(app.exec())
