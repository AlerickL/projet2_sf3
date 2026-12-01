"""Les couleurs d'un graphique, réglées canal par canal dans des éditeurs couchés."""

import sys

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QFormLayout, QWidget

from edustem.pyside6.widgets.q_color_edit import QColorEdit


def build() -> QWidget:
    window = QWidget()
    form = QFormLayout(window)

    sine = QColorEdit(QColor("#1f77b4"))
    form.addRow("Courbe y = sin x", sine)

    cosine = QColorEdit(QColor("#d62728"))
    cosine.setColorSpace(QColorEdit.ColorSpace.Hsv)
    cosine.setTextVisible(True)
    form.addRow("Courbe y = cos x", cosine)

    band = QColorEdit(QColor(31, 119, 180, 70))  # semi-transparent
    band.setAlphaVisible(True)
    form.addRow("Bande d'incertitude", band)

    grid = QColorEdit(QColor("#b0b0b0"))
    grid.setExpanded(False)  # only the colour, until the toggle unfolds the bands
    form.addRow("Grille", grid)

    # The band follows the sine curve's hue, and keeps its own transparency.
    sine.colorChanged.connect(lambda color: band.setColor(QColor(color.red(), color.green(), color.blue(),
                                                                 band.color().alpha())))
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QColorEdit")
    window.show()
    sys.exit(app.exec())
