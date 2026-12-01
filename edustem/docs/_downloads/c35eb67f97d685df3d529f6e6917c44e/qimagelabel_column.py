"""Une figure qui suit la largeur de sa colonne, entre son titre et sa légende."""

import math
import sys

from PySide6.QtGui import QColor, QFont, QImage, QPixmap, QTextOption
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_image_label import QImageLabel
from edustem.pyside6.widgets.q_text_label import QTextLabel


def dipolePotential(width: int, height: int) -> QPixmap:
    """Le potentiel de deux charges opposées : rouge où il est positif, bleu où il est négatif."""
    image = QImage(width, height, QImage.Format.Format_RGB32)
    charges = ((0.35 * width, 0.5 * height, 1.0), (0.65 * width, 0.5 * height, -1.0))
    for y in range(height):
        for x in range(width):
            potential = sum(q / max(math.hypot(x - cx, y - cy), 2.0) for cx, cy, q in charges)
            level = max(-1.0, min(1.0, 25.0 * potential))
            fade = 1.0 - abs(level)
            red, blue = (1.0, fade) if level > 0 else (fade, 1.0)
            image.setPixelColor(x, y, QColor.fromRgbF(red, fade, blue))
    return QPixmap.fromImage(image)


def build() -> QWidget:
    window = QWidget()
    column = QVBoxLayout(window)

    title = QTextLabel("Electric potential of a dipole")
    font = QFont(title.font())
    font.setBold(True)
    title.setFont(font)

    figure = QImageLabel(dipolePotential(240, 120))
    figure.setScaleMode(QImageLabel.ScaleMode.Fit)  # the height follows the width of the column

    caption = QTextLabel("Two charges of opposite signs. The potential is positive near the "
                         "left charge (red) and negative near the right one (blue); it vanishes on "
                         "the plane halfway between them, where the colour fades to white.")
    caption.setWrapMode(QTextOption.WrapMode.WordWrap)
    caption.setMaximumLineCount(2)

    column.addWidget(title)
    column.addWidget(figure)
    column.addWidget(caption)
    column.addStretch(1)  # without it, the column gives its free height to the figure
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QImageLabel")
    window.show()
    sys.exit(app.exec())
