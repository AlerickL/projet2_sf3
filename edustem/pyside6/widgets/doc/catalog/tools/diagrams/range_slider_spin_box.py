"""L'UML de la fiche ``q_range_slider_spin_box.md`` : `QRangeSliderSpinBox`, `QRealRangeSliderSpinBox` et leur base.

La base générique porte toute l'interface, avec le type ``T`` des nombres. Elle déclare ses
quatre signaux typés comme des membres abstraits, et reprend sous son nom l'énumération
`CollisionMode` des curseurs à intervalle, que montre la fiche ``q_range_slider.md``. Ses deux
widgets internes, un curseur à intervalle et une boîte à intervalle, ne sont pas exposés : seul
son constructeur les nomme. Les deux classes concrètes fixent ``T`` et déclarent ces signaux ;
la variante réelle ajoute les décimales.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import SPAN, UmlClass, UmlDiagram, UmlEdge, external_class, frames_gap, name_only

from . import edustem_frames

ABSTRACT_WIDGET = name_only(UmlClass("QAbstractWidget", "support", abstract=True))

BASE = UmlClass("QAbstractRangeSliderSpinBox", "widget", abstract=True, template="T : (int, float)", compartments=(
    ("aliases", ("{static} + CollisionMode : type[CollisionMode] = QAbstractRangeSlider.CollisionMode {readOnly}",)),
    ("signals", (
        "+ editingFinished : Signal()",
        "{abstract} + lowerValueChanged : Signal(T)",
        "{abstract} + upperValueChanged : Signal(T)",
        "{abstract} + rangeChanged : Signal(T, T)",
        "{abstract} + limitsChanged : Signal(T, T)",
    )),
    ("construction", (
        "+ __init__(slider : QAbstractRangeSlider[T], spinBox : QAbstractRangeSpinBox[T], "
        "orientation : Qt.Orientation = Qt.Orientation.Horizontal, parent : QWidget | None = None)",
    )),
    ("limits", (
        "+ minimum() : T {query}",
        "+ setMinimum(minimum : T)",
        "+ maximum() : T {query}",
        "+ setMaximum(maximum : T)",
        "+ limits() : tuple[T, T] {query}",
        "+ setLimits(minimum : T, maximum : T)",
    )),
    ("selected range", (
        "+ lowerValue() : T {query}",
        "+ setLowerValue(lower : T)",
        "+ upperValue() : T {query}",
        "+ setUpperValue(upper : T)",
        "+ range() : tuple[T, T] {query}",
        "+ setRange(lower : T, upper : T)",
    )),
    ("whole range", (
        "+ length() : T {query}",
        "+ setLength(length : T)",
        "+ widenBy(steps : int)",
        "+ center() : float {query}",
        "+ moveCenter(center : float)",
        "+ moveLowerValue(lower : T)",
        "+ moveUpperValue(upper : T)",
        "+ shiftBy(steps : int)",
    )),
    ("steps and tracking", (
        "+ resolution() : T {query}",
        "+ singleStep() : T {query}",
        "+ setSingleStep(step : T)",
        "+ pageStep() : T {query}",
        "+ setPageStep(step : T)",
        "+ hasTracking() : bool {query}",
        "+ setTracking(enable : bool)",
    )),
    ("bound collisions", (
        "+ overlapAllowed() : bool {query}",
        "+ setOverlapAllowed(allowed : bool)",
        "+ collisionMode() : CollisionMode {query}",
        "+ setCollisionMode(mode : CollisionMode)",
    )),
    ("text and box", (
        "+ text() : str {query}",
        "+ textFromRange(lower : T, upper : T) : str {query}",
        "+ intervalFormat() : QIntervalFormat {query}",
        "+ setIntervalFormat(intervalFormat : QIntervalFormat)",
        "+ prefix() : str {query}",
        "+ setPrefix(prefix : str)",
        "+ suffix() : str {query}",
        "+ setSuffix(suffix : str)",
        "+ isFreeEntryEnabled() : bool {query}",
        "+ setFreeEntryEnabled(enabled : bool)",
    )),
    ("slider and layout", (
        "+ orientation() : Qt.Orientation {query}",
        "+ setOrientation(orientation : Qt.Orientation)",
        "+ tickPosition() : QSlider.TickPosition {query}",
        "+ setTickPosition(position : QSlider.TickPosition)",
        "+ tickInterval() : T {query}",
        "+ setTickInterval(interval : T)",
    )),
))

RANGE_SLIDER_SPIN_BOX = UmlClass("QRangeSliderSpinBox", "widget", compartments=(
    ("signals", (
        "+ lowerValueChanged : Signal(int)",
        "+ upperValueChanged : Signal(int)",
        "+ rangeChanged : Signal(int, int)",
        "+ limitsChanged : Signal(int, int)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        # The default, Qt.Orientation.Horizontal as in the base, elided: with it, two such boxes
        # side by side would exceed the width of a sheet.
        "+ __init__(orientation : Qt.Orientation = …, parent : QWidget | None = None)",
    )),
))

REAL_RANGE_SLIDER_SPIN_BOX = UmlClass("QRealRangeSliderSpinBox", "widget", compartments=(
    ("signals", (
        "+ lowerValueChanged : Signal(float)",
        "+ upperValueChanged : Signal(float)",
        "+ rangeChanged : Signal(float, float)",
        "+ limitsChanged : Signal(float, float)",
        "+ decimalsChanged : Signal(int)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        # The default, Qt.Orientation.Horizontal as in the base, elided: with it, two such boxes
        # side by side would exceed the width of a sheet.
        "+ __init__(orientation : Qt.Orientation = …, parent : QWidget | None = None)",
    )),
    ("decimals", (
        "+ decimals() : int {query}",
        "+ setDecimals(decimals : int)",
    )),
))

DIAGRAM = UmlDiagram(
    "q_range_slider_spin_box",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), SPAN),
        (ABSTRACT_WIDGET, None),
        (BASE, SPAN),
        (RANGE_SLIDER_SPIN_BOX, REAL_RANGE_SLIDER_SPIN_BOX),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QAbstractRangeSliderSpinBox", "QAbstractWidget"),
        UmlEdge("inherit", "QRangeSliderSpinBox", "QAbstractRangeSliderSpinBox", "T = int"),
        UmlEdge("inherit", "QRealRangeSliderSpinBox", "QAbstractRangeSliderSpinBox", "T = float"),
    ),
    grid=True,
    # QAbstractWidget as wide as its column: the arrows meet it clear of the tab of its frame.
    uniform=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between two modules, one frame closes and one opens.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_abstract_widget", ("QAbstractWidget",)),
            ("q_range_slider_spin_box", ("QAbstractRangeSliderSpinBox", "QRangeSliderSpinBox",
                                         "QRealRangeSliderSpinBox")),
        )),
    ),
)

DESCRIPTION = ("QAbstractRangeSliderSpinBox, générique en T, hérite de QAbstractWidget, un QWidget abstrait ; elle "
               "porte toute l'interface et reprend sous son nom l'énumération CollisionMode des curseurs à "
               "intervalle. Son constructeur reçoit un QAbstractRangeSlider et un QAbstractRangeSpinBox, qu'elle "
               "n'expose pas. QRangeSliderSpinBox fixe T à int, QRealRangeSliderSpinBox à float ; chacune déclare "
               "les signaux de ses nombres, et la variante réelle ajoute les décimales.")
