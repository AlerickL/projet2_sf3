"""Les trois couleurs d'une carte de potentiel électrique, réglées dans des éditeurs debout."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_color_edit import QColorEdit


def build() -> QWidget:
    window = QWidget()
    grid = QGridLayout(window)
    stops = [("Négatif", QColor("#2166ac")), ("Nul", QColor("#f7f7f7")), ("Positif", QColor("#b2182b"))]
    edits: list[QColorEdit] = []
    for column, (name, color) in enumerate(stops):
        edit = QColorEdit(color, Qt.Orientation.Vertical)
        edit.setColorSpace(QColorEdit.ColorSpace.Hsl)
        grid.addWidget(edit, 0, column, Qt.AlignmentFlag.AlignHCenter)
        grid.addWidget(QLabel(name), 1, column, Qt.AlignmentFlag.AlignHCenter)
        edits.append(edit)

    # The scale of the map, from the positive potential at the top to the negative one at the bottom.
    scale = QFrame()
    scale.setFrameShape(QFrame.Shape.Box)
    grid.addWidget(scale, 0, len(stops))
    grid.addWidget(QLabel("Échelle"), 1, len(stops), Qt.AlignmentFlag.AlignHCenter)
    grid.setColumnStretch(len(stops), 1)  # the map takes the remaining width

    def paint_scale() -> None:
        negative, zero, positive = (edit.color().name() for edit in edits)
        scale.setStyleSheet("background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                            f"stop:0 {positive}, stop:0.5 {zero}, stop:1 {negative});")

    for edit in edits:
        edit.colorChanged.connect(paint_scale)
    paint_scale()
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QColorEdit")
    window.show()
    sys.exit(app.exec())
