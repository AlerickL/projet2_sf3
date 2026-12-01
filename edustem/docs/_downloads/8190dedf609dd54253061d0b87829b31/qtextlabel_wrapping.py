"""Une adresse sans espace, dans une colonne étroite, avec quatre modes de retour à la ligne."""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextOption
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_text_label import QTextLabel

ADDRESS = "https://doi.org/10.1103/PhysRevLett.116.061102"


def build() -> QWidget:
    window = QWidget()
    layout = QGridLayout(window)
    modes = QTextOption.WrapMode
    for column, mode in enumerate((modes.NoWrap, modes.WordWrap, modes.WrapAtWordBoundaryOrAnywhere,
                                   modes.WrapAnywhere)):
        label = QTextLabel(ADDRESS)
        label.setWrapMode(mode)
        label.setFixedWidth(118)
        label.setFrameShape(QFrame.Shape.Box)
        layout.addWidget(label, 0, column, Qt.AlignmentFlag.AlignTop)
        name = QLabel(mode.name.replace("WrapAtWordBoundaryOrAnywhere", "WrapAtWordBoundary\nOrAnywhere"))
        name.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(name, 1, column)
    layout.setRowStretch(0, 1)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QTextLabel")
    window.show()
    sys.exit(app.exec())
