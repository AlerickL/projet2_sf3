"""Une formule qui suit, en direct, la source tapée dans un champ."""

import sys

from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_latex_label import QLatexLabel


def build() -> QWidget:
    window = QWidget()
    editor = QLineEdit(r"\int_a^b f(x)\,dx \approx \sum_{i=0}^{n-1} f(x_i)\,\Delta x")
    label = QLatexLabel(editor.text())
    editor.textChanged.connect(label.setLatex)

    layout = QVBoxLayout(window)
    layout.addWidget(editor)
    layout.addWidget(label)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QLatexLabel")
    window.show()
    sys.exit(app.exec())
