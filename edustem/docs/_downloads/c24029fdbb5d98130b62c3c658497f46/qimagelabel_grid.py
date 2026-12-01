"""Une grille de températures de 40 × 30 cellules, agrandie six fois, avec lissage puis sans."""

import math
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QApplication, QGridLayout, QLabel, QWidget

from edustem.pyside6.widgets.q_image_label import QImageLabel


def temperatures(columns: int, rows: int) -> QPixmap:
    """Une plaque chauffée en deux points : rouge où elle est chaude, bleue où elle est froide."""
    image = QImage(columns, rows, QImage.Format.Format_RGB32)
    sources = ((0.3 * columns, 0.4 * rows), (0.75 * columns, 0.7 * rows))
    for y in range(rows):
        for x in range(columns):
            heat = sum(math.exp(-((x - sx) ** 2 + (y - sy) ** 2) / 60.0) for sx, sy in sources)
            level = round(min(1.0, heat) * 5) / 5  # six levels, as on a coarse colour scale
            image.setPixelColor(x, y, QColor.fromRgbF(0.15 + 0.85 * level, 0.25, 1.0 - 0.85 * level))
    return QPixmap.fromImage(image)


def build() -> QWidget:
    grid = temperatures(40, 30)
    window = QWidget()
    layout = QGridLayout(window)
    for column, mode in enumerate((Qt.TransformationMode.SmoothTransformation,
                                   Qt.TransformationMode.FastTransformation)):
        label = QImageLabel(grid)
        label.setScaleMode(QImageLabel.ScaleMode.Fit)
        label.setTransformationMode(mode)
        label.setFixedSize(240, 180)  # six times the grid: every cell is a square of 6 × 6 pixels
        layout.addWidget(label, 0, column)
        layout.addWidget(QLabel(mode.name), 1, column, Qt.AlignmentFlag.AlignHCenter)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QImageLabel")
    window.show()
    sys.exit(app.exec())
