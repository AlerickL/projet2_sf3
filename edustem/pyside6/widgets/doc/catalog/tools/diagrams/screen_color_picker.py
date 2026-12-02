"""L'UML de la fiche ``q_screen_color_picker.md`` : `QScreenColorPicker`, ses énumérations et `EyedropperButton`."""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

SCREEN_COLOR_PICKER = UmlClass("QScreenColorPicker", "widget", compartments=(
    ("signals", (
        "+ currentColorChanged : Signal(QColor)",
        "+ colorSelected : Signal(QColor)",
        "+ canceled : Signal()",
        "+ activeChanged : Signal(bool)",
    )),
    ("construction", (
        "+ __init__(parent : QObject | None = None)",
    )),
    ("picking", (
        "+ start()",
        "+ select()",
        "+ cancel()",
        "+ copy()",
        "+ moveTo(position : QPoint)",
        "+ isActive() : bool {query}",
        "+ currentColor() : QColor {query}",
        "+ pickMode() : PickMode {query}",
    )),
    ("reference and preview", (
        "+ referenceColor() : QColor {query}",
        "+ setReferenceColor(color : QColor)",
        "+ previewWidget() : QWidget | None {query}",
        "+ setPreviewWidget(widget : QWidget | None)",
    )),
    ("magnifier and averaged area", (
        "+ zoom() : int {query}",
        "+ setZoom(zoom : int)",
        "+ loupeSize() : int {query}",
        "+ setLoupeSize(size : int)",
        "+ minimumLoupeSize() : int {query}",
        "+ maximumLoupeSize() : int {query}",
        "+ sampleSize() : int {query}",
        "+ setSampleSize(size : int)",
        "+ sampleShape() : SampleShape {query}",
    )),
    ("history and icon", (
        "{static} + history() : list[QColor]",
        "{static} + clearHistory()",
        "{static} + paintIcon(painter : QPainter, rect : QRectF, color : QColor)",
    )),
))

PICK_MODE = enumeration_class("PickMode", ("Color = 0", "Hue = 1", "Lightness = 2"), "widget")
SAMPLE_SHAPE = enumeration_class("SampleShape", ("Square = 0", "Disc = 1"), "widget")
EYEDROPPER_BUTTON = enumeration_class("EyedropperButton", ("Hidden = 0", "Corner = 1", "Section = 2"), "support")

DIAGRAM = UmlDiagram(
    "q_screen_color_picker",
    rows=(
        (external_class("QObject", "PySide6.QtCore"), None),
        (SCREEN_COLOR_PICKER, (PICK_MODE, SAMPLE_SHAPE, EYEDROPPER_BUTTON)),
    ),
    edges=(
        UmlEdge("inherit", "QScreenColorPicker", "QObject"),
        UmlEdge("nest", "PickMode", "QScreenColorPicker"),
        UmlEdge("nest", "SampleShape", "QScreenColorPicker"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_screen_color_picker", (
            "QScreenColorPicker", "PickMode", "SampleShape", "EyedropperButton",
        )),)),
    ),
)

DESCRIPTION = ("QScreenColorPicker hérite de QObject et déclare les énumérations PickMode et SampleShape. Son "
               "module déclare aussi l'énumération EyedropperButton, la commande de la pipette dans QColorBox "
               "et QColorEdit.")
