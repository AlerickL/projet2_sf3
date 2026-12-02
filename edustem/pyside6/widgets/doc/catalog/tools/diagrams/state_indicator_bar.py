"""L'UML de la fiche ``q_state_indicator_bar.md`` : `QStateIndicatorBar`, ses énumérations et `QStateSet`.

La barre porte toute l'interface et déclare six énumérations, empilées à sa droite. `QStateSet`,
la classe valeur qui décrit les états possibles d'un indicateur, est sous elle, avec sa classe
imbriquée `State` et l'énumération `ImageMode` de celle-ci. Les trois classes sont déclarées
dans le même module.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

_COLOR = "QColor | Qt.GlobalColor | str"

STATE_INDICATOR_BAR = UmlClass("QStateIndicatorBar", "widget", compartments=(
    ("constants", (
        "{static} + NoState : int = -1 {readOnly}",
        "{static} + MinimumBlinkPeriod : int = 334 {readOnly}",
    )),
    ("signals", (
        "+ stateChanged : Signal(int, int)",
        "+ statesChanged : Signal()",
        "+ indicatorClicked : Signal(int)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(orientation : Qt.Orientation = Qt.Orientation.Horizontal, parent : QWidget | None = None)",
    )),
    ("indicators", (
        "+ count() : int {query}",
        "+ addIndicator(name : str, stateSet : QStateSet, state : int = NoState, "
        "shape : Shape = Shape.Circular) : int",
        "+ insertIndicator(index : int, name : str, stateSet : QStateSet, state : int = NoState, "
        "shape : Shape = Shape.Circular) : int",
        "+ addIndicators(names : Sequence[str], stateSet : QStateSet, state : int = NoState, "
        "shape : Shape = Shape.Circular) : list[int]",
        "+ removeIndicator(index : int)",
        "+ clear()",
        "+ indexOf(name : str) : int {query}",
    )),
    ("names and state sets", (
        "+ indicatorName(index : int) : str {query}",
        "+ setIndicatorName(index : int, name : str)",
        "+ indicatorNames() : list[str] {query}",
        "+ setIndicatorNames(names : Sequence[str])",
        "+ indicatorStateSet(index : int) : QStateSet {query}",
        "+ setIndicatorStateSet(index : int, stateSet : QStateSet)",
        "+ indicatorStateSets() : list[QStateSet] {query}",
        "+ setIndicatorStateSets(stateSets : Sequence[QStateSet])",
        "+ setAllIndicatorStateSets(stateSet : QStateSet)",
        "+ indicatorStateNames(index : int) : list[str] {query}",
        "+ stateIndexOf(index : int, stateName : str) : int {query}",
    )),
    ("shapes and enabling", (
        "+ indicatorShape(index : int) : Shape {query}",
        "+ setIndicatorShape(index : int, shape : Shape)",
        "+ indicatorShapes() : list[Shape] {query}",
        "+ setIndicatorShapes(shapes : Sequence[Shape])",
        "+ setAllIndicatorShapes(shape : Shape)",
        "+ isIndicatorEnabled(index : int) : bool {query}",
        "+ setIndicatorEnabled(index : int, enabled : bool)",
        "+ indicatorsEnabled() : list[bool] {query}",
        "+ setIndicatorsEnabled(enabled : Sequence[bool])",
        "+ setAllIndicatorsEnabled(enabled : bool)",
    )),
    ("current state", (
        "+ state(index : int) : int {query}",
        "+ setState(index : int, state : int)",
        "+ states() : list[int] {query}",
        "+ setStates(states : Sequence[int])",
        "+ clearStates()",
        "+ stateName(index : int) : str {query}",
        "+ summaryText() : str {query}",
    )),
    ("layout and text", (
        "+ orientation() : Qt.Orientation {query}",
        "+ setOrientation(orientation : Qt.Orientation)",
        "+ alignment() : Qt.AlignmentFlag {query}",
        "+ setAlignment(alignment : Qt.AlignmentFlag)",
        "+ markerPosition() : MarkerPosition {query}",
        "+ setMarkerPosition(position : MarkerPosition)",
        "+ spacing() : int {query}",
        "+ setSpacing(spacing : int)",
        "+ textSpacing() : int {query}",
        "+ setTextSpacing(spacing : int)",
        "+ textMode() : TextMode {query}",
        "+ setTextMode(mode : TextMode)",
        "+ isTextShown() : bool {query}",
    )),
    ("appearance and blinking", (
        "+ bevel() : Bevel {query}",
        "+ setBevel(bevel : Bevel)",
        "+ finish() : Finish {query}",
        "+ setFinish(finish : Finish)",
        "+ isBlinkEnabled() : bool {query}",
        "+ setBlinkEnabled(enabled : bool)",
        "+ blinkPeriod() : int {query}",
        "+ setBlinkPeriod(period : int)",
        "+ blinkTransition() : BlinkTransition {query}",
        "+ setBlinkTransition(transition : BlinkTransition)",
        "+ blinkDarkening() : int {query}",
        "+ setBlinkDarkening(factor : int)",
    )),
    ("geometry and tooltip", (
        "+ indicatorRect(index : int) : QRect {query}",
        "+ markerRect(index : int) : QRect {query}",
        "+ textRect(index : int) : QRect {query}",
        "+ indicatorAt(position : QPoint) : int {query}",
        "+ toolTipText(index : int) : str {query}",
    )),
))

SHAPE = enumeration_class(
    "Shape", ("Circular = 0", "Rectangular = 1", "Diamond = 2", "TriangleUp = 3", "TriangleDown = 4"), "widget")
BEVEL = enumeration_class("Bevel", ("Flat = 0", "Raised = 1", "Sunken = 2"), "widget")
FINISH = enumeration_class("Finish", ("Matte = 0", "Glossy = 1", "Specular = 2"), "widget")
MARKER_POSITION = enumeration_class(
    "MarkerPosition", ("BeforeText = 0", "AfterText = 1", "AboveText = 2", "BelowText = 3"), "widget")
TEXT_MODE = enumeration_class("TextMode", ("Hidden = 0", "Visible = 1", "Collapsible = 2"), "widget")
BLINK_TRANSITION = enumeration_class("BlinkTransition", ("Step = 0", "Fade = 1"), "widget")

STATE_SET = UmlClass("QStateSet", "support", compartments=(
    ("construction", ("+ __init__(states : Iterable[State] = ())",)),
    ("content", (
        "+ count() : int {query}",
        "+ isEmpty() : bool {query}",
        "+ state(index : int) : State {query}",
        "+ states() : list[State] {query}",
        "+ names() : list[str] {query}",
        "+ colors() : list[QColor] {query}",
        "+ indexOf(name : str) : int {query}",
        "+ append(state : State)",
        "+ insert(index : int, state : State)",
        "+ replace(index : int, state : State)",
        "+ removeAt(index : int)",
        "+ clear()",
        "+ copy() : QStateSet {query}",
    )),
    ("common and computed sets", (
        f"{{static}} + fromColors(colors : Sequence[{_COLOR}], names : Sequence[str]) : QStateSet",
        "{static} + onOff() : QStateSet",
        "{static} + connection() : QStateSet",
        "{static} + trafficLight() : QStateSet",
        "{static} + severity() : QStateSet",
        "{static} + activity() : QStateSet",
        "{static} + passFail() : QStateSet",
        f"{{static}} + gradient(start : {_COLOR}, end : {_COLOR}, names : Sequence[str]) : QStateSet",
        "{static} + categorical(names : Sequence[str], saturation : float = 0.65, "
        "lightness : float = 0.45) : QStateSet",
    )),
))

STATE = UmlClass("State", "support", compartments=(
    ("construction", (
        f"+ __init__(name : str, color : {_COLOR}, blinking : bool = False, "
        f"blinkColor : {_COLOR} | None = None, icon : QIcon | None = None, blinkIcon : QIcon | None = None, "
        "imageMode : ImageMode = ImageMode.Standalone)",
    )),
    ("", (
        "+ name() : str {query}",
        "+ setName(name : str)",
        "+ color() : QColor {query}",
        f"+ setColor(color : {_COLOR})",
        "+ isBlinking() : bool {query}",
        "+ setBlinking(blinking : bool)",
        "+ blinkColor() : QColor {query}",
        f"+ setBlinkColor(color : {_COLOR} | None)",
        "+ icon() : QIcon {query}",
        "+ setIcon(icon : QIcon | None)",
        "+ blinkIcon() : QIcon {query}",
        "+ setBlinkIcon(icon : QIcon | None)",
        "+ imageMode() : ImageMode {query}",
        "+ setImageMode(mode : ImageMode)",
        "+ copy() : State {query}",
    )),
))

IMAGE_MODE = enumeration_class("ImageMode", ("Standalone = 0", "Framed = 1"), "support")

DIAGRAM = UmlDiagram(
    "q_state_indicator_bar",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (STATE_INDICATOR_BAR, (SHAPE, BEVEL, FINISH, MARKER_POSITION, TEXT_MODE, BLINK_TRANSITION)),
        (STATE_SET, None),
        (STATE, IMAGE_MODE),
    ),
    edges=(
        UmlEdge("inherit", "QStateIndicatorBar", "QWidget"),
        UmlEdge("nest", "Shape", "QStateIndicatorBar"),
        UmlEdge("nest", "Bevel", "QStateIndicatorBar"),
        UmlEdge("nest", "Finish", "QStateIndicatorBar"),
        UmlEdge("nest", "MarkerPosition", "QStateIndicatorBar"),
        UmlEdge("nest", "TextMode", "QStateIndicatorBar"),
        UmlEdge("nest", "BlinkTransition", "QStateIndicatorBar"),
        # The bar keeps a copy of the state set of each indicator: a composition (T-310).
        UmlEdge("compose", "QStateIndicatorBar", "QStateSet", source_multiplicity="1", target_multiplicity="0..*"),
        UmlEdge("nest", "State", "QStateSet"),
        UmlEdge("nest", "ImageMode", "State"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_state_indicator_bar", (
            "QStateIndicatorBar", "Shape", "Bevel", "Finish", "MarkerPosition", "TextMode", "BlinkTransition",
            "QStateSet", "State", "ImageMode")),)),
    ),
)

DESCRIPTION = ("QStateIndicatorBar hérite de QWidget et déclare six énumérations : Shape, Bevel, Finish, "
               "MarkerPosition, TextMode et BlinkTransition. Elle possède une copie d'un QStateSet par indicateur, une classe valeur "
               "du même module, qui décrit les états possibles d'un indicateur ; QStateSet déclare la classe State, un "
               "état, et State déclare l'énumération ImageMode.")
