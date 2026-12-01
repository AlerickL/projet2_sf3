"""Une pression, dans une case étroite puis dans une case large, avec les trois ajustements de la police."""

import sys

from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QWidget

from edustem.pyside6.core.q_number_format import QNumberFormat
from edustem.pyside6.widgets.q_text_label import QTextLabel


def build() -> QWidget:
    window = QWidget()
    window.setLocale(QLocale(QLocale.Language.French, QLocale.Country.Canada))
    pressure = QNumberFormat(QNumberFormat.Notation.Fixed, 0, suffix=" Pa", groupSeparatorShown=True)
    layout = QGridLayout(window)
    for column, scaling in enumerate(QTextLabel.FontScaling):
        for row, (width, height) in enumerate(((56, 28), (160, 64))):
            label = QTextLabel()
            label.setNumberFormat(pressure)
            label.setNum(101325.0)
            label.setFontScaling(scaling)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setFixedSize(width, height)
            label.setFrameShape(QFrame.Shape.Box)
            layout.addWidget(label, row, column, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(QLabel(scaling.name), 2, column, Qt.AlignmentFlag.AlignHCenter)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QTextLabel")
    window.show()
    sys.exit(app.exec())
