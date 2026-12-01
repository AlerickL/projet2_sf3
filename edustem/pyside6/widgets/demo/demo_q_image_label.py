"""Démo : un QImageLabel dans un séparateur, avec ses réglages.

Deux images générées par le programme. La carte du potentiel électrique d'un dipôle, lisse,
montre la mise à l'échelle lissée. Une grille de températures de 16 × 12 cellules, comme celle
d'une simulation de diffusion, montre l'agrandissement rapide, qui garde les cellules nettes.
On déplace la poignée du séparateur pour voir l'image suivre le rectangle du label ; la ligne
du bas donne le rectangle où l'image est peinte et les tailles annoncées au layout.
"""

from __future__ import annotations

import math
import sys

from PySide6.QtCore import QTimer, Qt, Slot
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFormLayout, QGroupBox, QLabel, QSpinBox, QSplitter, QVBoxLayout,
    QWidget,
)

from ..q_image_label import QImageLabel

_Alignments = {
    "Center": Qt.AlignmentFlag.AlignCenter,
    "Top left": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
    "Top": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter,
    "Right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
    "Bottom right": Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight,
}
_Transformations = {
    "Smooth": Qt.TransformationMode.SmoothTransformation,
    "Fast": Qt.TransformationMode.FastTransformation,
}
_RefreshInterval = 200  # ms, for the geometry readout


def _dipolePotential(width: int, height: int) -> QPixmap:
    """Le potentiel de deux charges opposées : rouge où il est positif, bleu où il est négatif."""
    image = QImage(width, height, QImage.Format.Format_RGB32)
    charges = ((0.35 * width, 0.5 * height, 1.0), (0.65 * width, 0.5 * height, -1.0))
    for y in range(height):
        for x in range(width):
            potential = sum(q / max(math.hypot(x - cx, y - cy), 2.0) for cx, cy, q in charges)
            level = max(-1.0, min(1.0, 25.0 * potential * width / 240.0))
            fade = 1.0 - abs(level)
            if 0.1 < abs(level) < 1.0 and (5.0 * abs(level)) % 1.0 < 0.06:
                fade *= 0.6  # an equipotential line
            red, blue = (1.0, fade) if level > 0 else (fade, 1.0)
            image.setPixelColor(x, y, QColor.fromRgbF(red, fade, blue))
    return QPixmap.fromImage(image)


def _temperatureGrid(columns: int, rows: int) -> QPixmap:
    """Une grille de températures : une source chaude au centre, refroidie par les bords."""
    image = QImage(columns, rows, QImage.Format.Format_RGB32)
    for row in range(rows):
        for column in range(columns):
            distance = math.hypot((column + 0.5) / columns - 0.5, (row + 0.5) / rows - 0.5)
            heat = max(0.0, 1.0 - 2.0 * distance)
            image.setPixelColor(column, row, QColor.fromHsvF(0.66 * (1.0 - heat), 0.85, 0.95))
    return QPixmap.fromImage(image)


def _buildWindow() -> QWidget:
    images = {
        "Dipole potential (480 × 320)": _dipolePotential(480, 320),
        "Temperature grid (16 × 12)": _temperatureGrid(16, 12),
    }
    label = QImageLabel(next(iter(images.values())))
    label.setFrameShape(QImageLabel.Shape.StyledPanel)

    imageBox = QComboBox()
    imageBox.addItems(list(images))
    modeBox = QComboBox()
    modeBox.addItems([mode.name for mode in QImageLabel.ScaleMode])
    modeBox.setCurrentIndex(int(label.scaleMode()))
    alignmentBox = QComboBox()
    alignmentBox.addItems(list(_Alignments))
    transformationBox = QComboBox()
    transformationBox.addItems(list(_Transformations))
    marginBox = QSpinBox()
    marginBox.setRange(0, 40)
    marginBox.setSuffix(" px")
    frameBox = QCheckBox("Frame")
    frameBox.setChecked(True)
    readout = QLabel()

    @Slot(int)
    def showImage(index: int) -> None:
        label.setPixmap(list(images.values())[index])

    @Slot(int)
    def applyMode(index: int) -> None:
        label.setScaleMode(QImageLabel.ScaleMode(index))

    @Slot(str)
    def applyAlignment(name: str) -> None:
        label.setAlignment(_Alignments[name])

    @Slot(str)
    def applyTransformation(name: str) -> None:
        label.setTransformationMode(_Transformations[name])

    @Slot(int)
    def applyMargin(margin: int) -> None:
        label.setContentsMargins(margin, margin, margin, margin)

    @Slot(bool)
    def applyFrame(shown: bool) -> None:
        label.setFrameShape(QImageLabel.Shape.StyledPanel if shown else QImageLabel.Shape.NoFrame)

    @Slot()
    def refreshReadout() -> None:
        rect = label.imageRect()
        hint, minimum = label.sizeHint(), label.minimumSizeHint()
        readout.setText(f"Image rect: {rect.x():.1f}, {rect.y():.1f}, {rect.width():.1f} × {rect.height():.1f}"
                        f"   ·   sizeHint {hint.width()} × {hint.height()}"
                        f"   ·   minimumSizeHint {minimum.width()} × {minimum.height()}")

    imageBox.currentIndexChanged.connect(showImage)
    modeBox.currentIndexChanged.connect(applyMode)
    alignmentBox.currentTextChanged.connect(applyAlignment)
    transformationBox.currentTextChanged.connect(applyTransformation)
    marginBox.valueChanged.connect(applyMargin)
    frameBox.toggled.connect(applyFrame)

    settings = QGroupBox("Settings")
    form = QFormLayout(settings)
    form.addRow("Image", imageBox)
    form.addRow("Scale mode", modeBox)
    form.addRow("Alignment", alignmentBox)
    form.addRow("Transformation", transformationBox)
    form.addRow("Margins", marginBox)
    form.addRow(frameBox)

    splitter = QSplitter(Qt.Orientation.Horizontal)
    splitter.addWidget(label)
    splitter.addWidget(settings)
    splitter.setStretchFactor(0, 1)

    window = QWidget()
    layout = QVBoxLayout(window)
    layout.addWidget(splitter, 1)
    layout.addWidget(QLabel("Drag the splitter handle: the image follows the rectangle of the label."))
    layout.addWidget(readout)
    timer = QTimer(window)
    timer.timeout.connect(refreshReadout)
    timer.start(_RefreshInterval)
    refreshReadout()
    window.setWindowTitle("QImageLabel Demo")
    return window


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = _buildWindow()
    window.resize(900, 520)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())


# -----------------------------------------------------------------------------
# Execution (from new/sf3/, the root of the edustem package):
#   python -m edustem.pyside6.widgets.demo.demo_q_image_label
# -----------------------------------------------------------------------------
