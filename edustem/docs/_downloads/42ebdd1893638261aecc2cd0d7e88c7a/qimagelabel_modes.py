"""Le potentiel électrique d'un dipôle, en petite et en grande image, dans les cinq modes de mise à l'échelle."""

import math
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_image_label import QImageLabel


def dipolePotential(width: int, height: int) -> QPixmap:
    """Le potentiel de deux charges opposées : rouge où il est positif, bleu où il est négatif."""
    image = QImage(width, height, QImage.Format.Format_RGB32)
    charges = ((0.35 * width, 0.5 * height, 1.0), (0.65 * width, 0.5 * height, -1.0))
    for y in range(height):
        for x in range(width):
            # Distances in widths of the image: the small and the large image show the same field.
            potential = sum(q / max(math.hypot(x - cx, y - cy) / width, 0.01) for cx, cy, q in charges)
            level = max(-1.0, min(1.0, potential / 10.0))
            fade = 1.0 - abs(level)
            red, blue = (1.0, fade) if level > 0 else (fade, 1.0)
            image.setPixelColor(x, y, QColor.fromRgbF(red, fade, blue))
    return QPixmap.fromImage(image)


def build() -> QWidget:
    window = QWidget()
    layout = QGridLayout(window)
    images = (("Small image, 60 × 40", dipolePotential(60, 40)), ("Large image, 240 × 160", dipolePotential(240, 160)))
    for row, (title, image) in enumerate(images):
        layout.addWidget(QLabel(title), 2 * row, 0, 1, 5)
        for column, mode in enumerate(QImageLabel.ScaleMode):
            label = QImageLabel(image)
            label.setScaleMode(mode)
            label.setFixedSize(96, 80)
            label.setFrameShape(QFrame.Shape.Box)
            layout.addWidget(label, 2 * row + 1, column)
    for column, mode in enumerate(QImageLabel.ScaleMode):
        layout.addWidget(QLabel(mode.name), 4, column, Qt.AlignmentFlag.AlignHCenter)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QImageLabel")
    window.show()
    sys.exit(app.exec())
