"""Une vitesse écrite en français avec son unité, et une note limitée à deux lignes."""

import sys

from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QTextOption
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from edustem.pyside6.core.q_number_format import QNumberFormat
from edustem.pyside6.widgets.q_real_slider import QRealSlider
from edustem.pyside6.widgets.q_text_label import QTextLabel


def build() -> QWidget:
    window = QWidget()
    window.setLocale(QLocale(QLocale.Language.French, QLocale.Country.Canada))
    slider = QRealSlider(Qt.Orientation.Horizontal)
    slider.setRange(0.0, 30.0)

    speed = QTextLabel()
    speed.setNumberFormat(QNumberFormat(QNumberFormat.Notation.Fixed, 2, suffix=" m/s"))
    slider.valueChanged.connect(speed.setNum)
    slider.setValue(12.3456)

    note = QTextLabel("The speed is measured between two photogates placed one metre apart; the "
                      "uncertainty comes mostly from the reaction time of the timer, about two milliseconds, "
                      "and from the position of each gate, known to the nearest millimetre.")
    note.setWrapMode(QTextOption.WrapMode.WordWrap)
    note.setMaximumLineCount(2)

    layout = QVBoxLayout(window)
    layout.addWidget(slider)
    layout.addWidget(speed)
    layout.addWidget(note)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QTextLabel")
    window.show()
    sys.exit(app.exec())
