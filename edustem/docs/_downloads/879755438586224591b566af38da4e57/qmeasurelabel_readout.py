"""Les mesures d'un pendule simple, dans des labels de taille fixe, la dernière élidée."""

import math
import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QWidget

from edustem.pyside6.widgets.q_measure_label import QMeasureLabel


def build() -> QWidget:
    # A pendulum 0.5 m long, released at 20°, read 12.4 s after its release.
    seconds = 12.4
    angle = 20.0 * math.cos(math.sqrt(9.81 / 0.5) * seconds)

    time = QMeasureLabel("-0000.000 s")
    time.setText(f"{seconds:.3f} s")
    position = QMeasureLabel("-000.0°")
    position.setText(f"{angle:.1f}°")
    energy = QMeasureLabel("000.0 mJ")
    energy.setText("1234.5 mJ")  # longer than its template: elided, the full text in the tooltip

    window = QWidget()
    form = QFormLayout(window)
    form.addRow("Time", time)
    form.addRow("Angle", position)
    form.addRow("Energy", energy)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QMeasureLabel")
    window.show()
    sys.exit(app.exec())
