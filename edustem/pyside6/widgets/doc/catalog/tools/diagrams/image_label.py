"""L'UML de la fiche ``q_image_label.md`` : `QImageLabel` et son énumération."""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

IMAGE_LABEL = UmlClass("QImageLabel", "widget", compartments=(
    ("signals", (
        "+ pixmapChanged : Signal()",
        "+ scaleModeChanged : Signal(ScaleMode)",
        "+ transformationModeChanged : Signal(Qt.TransformationMode)",
        "+ alignmentChanged : Signal(Qt.AlignmentFlag)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(pixmap : QPixmap | None = None, parent : QWidget | None = None)",
    )),
    ("image", (
        "+ pixmap() : QPixmap {query}",
        "+ setPixmap(pixmap : QPixmap)",
        "+ clear()",
        "+ hasPixmap() : bool {query}",
    )),
    ("scaling", (
        "+ scaleMode() : ScaleMode {query}",
        "+ setScaleMode(mode : ScaleMode)",
        "+ transformationMode() : Qt.TransformationMode {query}",
        "+ setTransformationMode(mode : Qt.TransformationMode)",
        "+ alignment() : Qt.AlignmentFlag {query}",
        "+ setAlignment(alignment : Qt.AlignmentFlag)",
    )),
    ("display", (
        "+ imageRect() : QRectF {query}",
    )),
))

SCALE_MODE = enumeration_class(
    "ScaleMode", ("Natural = 0", "ShrinkToFit = 1", "Fit = 2", "Fill = 3", "Stretch = 4"), "widget")

DIAGRAM = UmlDiagram(
    "q_image_label",
    rows=(
        (external_class("QFrame", "PySide6.QtWidgets"), None),
        (IMAGE_LABEL, SCALE_MODE),
    ),
    edges=(
        UmlEdge("inherit", "QImageLabel", "QFrame"),
        UmlEdge("nest", "ScaleMode", "QImageLabel"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_image_label", ("QImageLabel", "ScaleMode")),)),
    ),
)

DESCRIPTION = "QImageLabel hérite de QFrame et déclare l'énumération ScaleMode."
