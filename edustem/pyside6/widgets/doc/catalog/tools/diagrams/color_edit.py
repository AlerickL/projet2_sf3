"""L'UML de la fiche ``q_color_edit.md`` : `QColorEdit`, ses énumérations, sa pipette et la commande de celle-ci."""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    ELLIPSIS, SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap,
)

from . import edustem_frames

COLOR_EDIT = UmlClass("QColorEdit", "widget", compartments=(
    ("aliases", ("{static} + EyedropperButton : type[EyedropperButton] {readOnly}",)),
    ("signals", (
        "+ colorChanged : Signal(QColor)",
        "+ colorSpaceChanged : Signal(ColorSpace)",
        "+ valueNotationChanged : Signal(ValueNotation)",
        "+ useAlphaChanged : Signal(bool)",
        "+ expandedChanged : Signal(bool)",
        "+ alphaVisibleChanged : Signal(bool)",
        "+ planeVisibleChanged : Signal(bool)",
        "+ planeChanged : Signal(int, int)",
        "+ textVisibleChanged : Signal(bool)",
        "+ textWidthChanged : Signal(int)",
        "+ eyedropperButtonChanged : Signal(EyedropperButton)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /, *, orientation : Qt.Orientation = Qt.Orientation.Horizontal, "
        "eyedropperButton : EyedropperButton = EyedropperButton.Corner)",
        "+ __init__(color : QColor | None = None, orientation : Qt.Orientation = Qt.Orientation.Horizontal, "
        "parent : QWidget | None = None, *, eyedropperButton : EyedropperButton = EyedropperButton.Corner)",
    )),
    ("color and channels", (
        "+ color() : QColor {query}",
        "+ setColor(color : QColor)",
        "+ channelCount() : int {query}",
        "+ channelValues() : tuple[float, ...] {query}",
        "+ setChannelValue(channel : int, value : float)",
        "+ currentChannel() : int {query}",
        "+ setCurrentChannel(channel : int)",
        "+ useAlpha() : bool {query}",
        "+ setUseAlpha(use : bool)",
        "+ hasTracking() : bool {query}",
        "+ setTracking(enable : bool)",
        "+ isDialogEnabled() : bool {query}",
        "+ setDialogEnabled(enable : bool)",
    )),
    ("color space and notation", (
        "+ colorSpace() : ColorSpace {query}",
        "+ setColorSpace(space : ColorSpace)",
        "+ availableColorSpaces() : list[ColorSpace] {query}",
        "+ setAvailableColorSpaces(spaces : Iterable[ColorSpace])",
        "+ valueNotation() : ValueNotation {query}",
        "+ setValueNotation(notation : ValueNotation)",
    )),
    ("bands", (
        "+ isExpanded() : bool {query}",
        "+ setExpanded(expanded : bool)",
        "+ isAlphaVisible() : bool {query}",
        "+ setAlphaVisible(visible : bool)",
    )),
    ("plane", (
        "+ isPlaneVisible() : bool {query}",
        "+ setPlaneVisible(visible : bool)",
        "+ planes() : list[tuple[int, int]] {query}",
        "+ plane() : tuple[int, int] {query}",
        "+ setPlane(first : int, second : int)",
        "+ planePopupSize() : int {query}",
        "+ setPlanePopupSize(size : int)",
        "+ minimumPlanePopupSize() : int {query}",
        "+ maximumPlanePopupSize() : int {query}",
        "+ showPlanePopup()",
        "+ isPlanePopupVisible() : bool {query}",
    )),
    ("value entry", (
        "+ isTextVisible() : bool {query}",
        "+ setTextVisible(visible : bool)",
        "+ textWidth() : int {query}",
        "+ setTextWidth(width : int)",
        "+ naturalTextWidth() : int {query}",
        "+ editAsText()",
    )),
    ("eyedropper", (
        "+ eyedropperButton() : EyedropperButton {query}",
        "+ setEyedropperButton(button : EyedropperButton)",
        "+ screenColorPicker() : QScreenColorPicker",
        "+ pickScreenColor()",
    )),
    ("presentation", (
        "+ orientation() : Qt.Orientation {query}",
        "+ setOrientation(orientation : Qt.Orientation)",
        "+ textDirection() : TextDirection {query}",
        "+ setTextDirection(direction : TextDirection)",
        "+ invertedAppearance() : bool {query}",
        "+ setInvertedAppearance(inverted : bool)",
        "+ swatchLength() : int {query}",
        "+ setSwatchLength(length : int)",
        "+ hasFrame() : bool {query}",
        "+ setFrame(frame : bool)",
    )),
    ("offered parts", (
        "+ isExpandToggleVisible() : bool {query}",
        "+ setExpandToggleVisible(visible : bool)",
        "+ isAlphaToggleVisible() : bool {query}",
        "+ setAlphaToggleVisible(visible : bool)",
        "+ isColorSpaceLabelVisible() : bool {query}",
        "+ setColorSpaceLabelVisible(visible : bool)",
        "+ isNotationToggleVisible() : bool {query}",
        "+ setNotationToggleVisible(visible : bool)",
        "+ isPlaneToggleVisible() : bool {query}",
        "+ setPlaneToggleVisible(visible : bool)",
        "+ isSwatchHandleVisible() : bool {query}",
        "+ setSwatchHandleVisible(visible : bool)",
        "+ isTextHandleVisible() : bool {query}",
        "+ setTextHandleVisible(visible : bool)",
    )),
))

COLOR_SPACE = enumeration_class("ColorSpace", ("Rgb = 0", "Hsv = 1", "Hsl = 2", "Cmyk = 3"), "widget")
VALUE_NOTATION = enumeration_class("ValueNotation", ("Integer = 0", "Real = 1", "Hexadecimal = 2"), "widget")
TEXT_DIRECTION = enumeration_class("TextDirection", ("Perpendicular = 0", "Aligned = 1", "Horizontal = 2"), "widget")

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
    "q_color_edit",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), SPAN, None),
        (COLOR_EDIT, SPAN, (COLOR_SPACE, VALUE_NOTATION, TEXT_DIRECTION)),
        # Under the widget, the picker on the left and its command on the right: two straight arrows.
        (SCREEN_COLOR_PICKER, EYEDROPPER_BUTTON, None),
    ),
    edges=(
        UmlEdge("inherit", "QColorEdit", "QWidget"),
        UmlEdge("nest", "ColorSpace", "QColorEdit"),
        UmlEdge("nest", "ValueNotation", "QColorEdit"),
        UmlEdge("nest", "TextDirection", "QColorEdit"),
        # The editor creates its eyedropper at its first use, and keeps it: a composition (T-310).
        UmlEdge("compose", "QColorEdit", "QScreenColorPicker", source_multiplicity="1", target_multiplicity="0..1"),
        UmlEdge("depend", "QColorEdit", "EyedropperButton"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between the two modules, one frame closes and one opens.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_color_edit", ("QColorEdit", "ColorSpace", "ValueNotation", "TextDirection")),
            ("q_screen_color_picker", ("QScreenColorPicker", "EyedropperButton")),
        )),
    ),
)

DESCRIPTION = ("QColorEdit hérite de QWidget et déclare les énumérations ColorSpace, ValueNotation et "
               "TextDirection ; il possède une pipette, QScreenColorPicker, et choisit sa commande par "
               "l'énumération EyedropperButton, qu'il reprend sous son nom. La pipette et l'énumération sont "
               "déclarées dans le module q_screen_color_picker.")
