"""Les couleurs d'un graphique, choisies chacune dans une boîte de couleur."""

import sys

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QFormLayout, QHBoxLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_color_box import QColorBox


def build() -> QWidget:
    window = QWidget()
    form = QFormLayout(window)
    curves = [
        ("Courbe y = sin x", QColor("#1f77b4"), False),
        ("Courbe y = cos x", QColor("#d62728"), False),
        ("Bande d'incertitude", QColor(31, 119, 180, 70), True),  # semi-transparent
    ]
    for name, color, use_alpha in curves:
        box = QColorBox(color, use_alpha)
        name_format = QColor.NameFormat.HexArgb if use_alpha else QColor.NameFormat.HexRgb
        code = QLabel(color.name(name_format))
        box.colorChanged.connect(lambda new_color, code=code, name_format=name_format:
                                 code.setText(new_color.name(name_format)))

        row = QHBoxLayout()
        row.addWidget(box)
        row.addWidget(code)
        row.addStretch(1)
        form.addRow(name, row)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QColorBox")
    window.show()
    sys.exit(app.exec())
