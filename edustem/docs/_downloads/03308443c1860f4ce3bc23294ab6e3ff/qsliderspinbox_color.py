"""Une couleur composée de ses trois composantes : rouge, vert et bleu."""

import sys

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QFormLayout, QFrame, QLabel, QWidget

from edustem.pyside6.widgets.q_slider_spin_box import QSliderSpinBox


def build() -> QWidget:
    window = QWidget()
    layout = QFormLayout(window)
    boxes = []
    for name, component in (("Rouge", 52), ("Vert", 101), ("Bleu", 164)):
        box = QSliderSpinBox()
        box.setRange(0, 255)
        box.setValue(component)
        layout.addRow(name, box)
        boxes.append(box)

    swatch = QFrame()
    swatch.setMinimumHeight(40)
    code = QLabel()
    layout.addRow(code, swatch)

    def show_color() -> None:
        color = QColor(*(box.value() for box in boxes))
        swatch.setStyleSheet(f"background: {color.name()}; border: 1px solid gray;")
        code.setText(color.name())

    for box in boxes:
        box.valueChanged.connect(show_color)
    show_color()
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QSliderSpinBox")
    window.show()
    sys.exit(app.exec())
