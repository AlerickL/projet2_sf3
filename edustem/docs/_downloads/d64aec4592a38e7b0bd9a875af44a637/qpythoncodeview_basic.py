"""Un court programme de calcul numérique, coloré et numéroté."""

import sys

from PySide6.QtWidgets import QApplication, QWidget

from edustem.pyside6.widgets.q_python_code_view import QPythonCodeView


def build() -> QWidget:
    view = QPythonCodeView()
    view.setPlainText('''\
from math import cos, sin


def newton(f, df, x: float, tolerance: float = 0.000001) -> float:
    """Approche une racine de f par la méthode de Newton."""
    for _ in range(50):
        step = f(x) / df(x)
        x -= step
        if abs(step) < tolerance:  # convergence atteinte
            return x
    raise ValueError("pas de convergence")


# La solution de cos(x) = x, en partant de x = 1
root = newton(lambda x: cos(x) - x, lambda x: -sin(x) - 1, 1.0)
print(f"x = {root:.6f}")''')
    view.setMinimumHeight(264)
    return view


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QPythonCodeView")
    window.show()
    sys.exit(app.exec())
