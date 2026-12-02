"""L'UML de la fiche ``q_color_box.md`` : `QColorBox`, sa pipette et la commande de celle-ci."""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    ELLIPSIS, SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap,
)

from . import edustem_frames

COLOR_BOX = UmlClass("QColorBox", "widget", compartments=(
    ("aliases", ("{static} + EyedropperButton : type[EyedropperButton] {readOnly}",)),
    ("signals", (
        "+ colorChanged : Signal(QColor)",
        "+ useAlphaChanged : Signal(bool)",
        "+ eyedropperButtonChanged : Signal(EyedropperButton)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /, *, useAlpha : bool = True, "
        "eyedropperButton : EyedropperButton = EyedropperButton.Corner)",
        "+ __init__(initColor : QColor | None = None, useAlpha : bool = True, parent : QWidget | None = None, *, "
        "eyedropperButton : EyedropperButton = EyedropperButton.Corner)",
    )),
    ("color", (
        "+ color() : QColor {query}",
        "+ setColor(newColor : QColor)",
        "+ useAlpha() : bool {query}",
        "+ setUseAlpha(value : bool)",
    )),
    ("eyedropper", (
        "+ eyedropperButton() : EyedropperButton {query}",
        "+ setEyedropperButton(button : EyedropperButton)",
        "+ screenColorPicker() : QScreenColorPicker",
        "+ pickScreenColor()",
    )),
))

# The picker, in extract: its own sheet shows it whole.
SCREEN_COLOR_PICKER = UmlClass("QScreenColorPicker", "support", compartments=(
    ("signals", (
        "+ colorSelected : Signal(QColor)",
        "+ canceled : Signal()",
        ELLIPSIS,
    )),
    ("", (
        "+ start()",
        "+ setZoom(zoom : int)",
        "+ setSampleSize(size : int)",
        ELLIPSIS,
    )),
))

EYEDROPPER_BUTTON = enumeration_class("EyedropperButton", ("Hidden = 0", "Corner = 1", "Section = 2"), "support")

DIAGRAM = UmlDiagram(
    "q_color_box",
    rows=(
        (external_class("QAbstractButton", "PySide6.QtWidgets"), SPAN),
        (COLOR_BOX, SPAN),
        (SCREEN_COLOR_PICKER, EYEDROPPER_BUTTON),
    ),
    edges=(
        UmlEdge("inherit", "QColorBox", "QAbstractButton"),
        # The box creates its eyedropper at its first use, and keeps it: a composition (T-310).
        UmlEdge("compose", "QColorBox", "QScreenColorPicker", source_multiplicity="1", target_multiplicity="0..1"),
        UmlEdge("depend", "QColorBox", "EyedropperButton"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between the two modules, one frame closes and one opens.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_color_box", ("QColorBox",)),
            ("q_screen_color_picker", ("QScreenColorPicker", "EyedropperButton")),
        )),
    ),
)

DESCRIPTION = ("QColorBox hérite de QAbstractButton ; il possède une pipette, QScreenColorPicker, et choisit sa "
               "commande par l'énumération EyedropperButton, qu'il reprend sous son nom. La pipette et "
               "l'énumération sont déclarées dans le module q_screen_color_picker.")
