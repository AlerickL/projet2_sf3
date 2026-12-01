"""Explorer la pulsation d'une oscillation : valeur par défaut, tirage au hasard et balayage."""

import math
import sys

from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_domain_explorer_box import QDomainExplorerBox, QDoubleSpinBoxDomainBinding


def build() -> QWidget:
    window = QWidget()
    omega = QDoubleSpinBox()
    omega.setRange(0.5, 5.0)
    omega.setSingleStep(0.5)
    omega.setValue(2.0)
    omega.setSuffix(" rad/s")

    # The explorer walks the range of the spin box, one singleStep at a time.
    explorer = QDomainExplorerBox()
    explorer.setBinding(QDoubleSpinBoxDomainBinding(omega, defaultValue=1.0))
    explorer.setPreferredWidth(240)

    period = QLabel()

    def show_period(value: float) -> None:
        period.setText(f"x(t) = sin(ωt), de période T = 2π/ω = {2 * math.pi / value:.2f} s")

    omega.valueChanged.connect(show_period)
    show_period(omega.value())

    row = QHBoxLayout()
    row.addWidget(omega)
    row.addWidget(explorer, 1)
    form = QFormLayout(window)
    form.addRow("Pulsation ω :", row)
    form.addRow(period)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QDomainExplorerBox")
    window.show()
    sys.exit(app.exec())
