"""L'UML de la fiche ``q_range_slider.md`` : `QRangeSlider`, `QRealRangeSlider` et leur base abstraite.

La base générique porte toute l'interface, avec le type ``T`` des nombres, et ses deux
énumérations. Elle déclare ses cinq signaux typés comme des membres abstraits. Les deux classes
concrètes fixent ``T`` et déclarent ces signaux ; la variante réelle ajoute les décimales.
`QRangeSlider` garde le constructeur de la base. Le diagramme omet `textFromValue` dans les
classes concrètes : la base le montre, abstrait. La notation `QIntervalFormat` a son diagramme
dans la fiche ``q_range_spin_box.md``.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap, name_only,
)

from . import edustem_frames

ABSTRACT_WIDGET = name_only(UmlClass("QAbstractWidget", "support", abstract=True))

BASE = UmlClass("QAbstractRangeSlider", "widget", abstract=True, template="T : (int, float)", compartments=(
    ("signaux", (
        "+ sliderPressed : Signal(Handle)",
        "+ sliderReleased : Signal(Handle)",
        "{abstract} + lowerValueChanged : Signal(T)",
        "{abstract} + upperValueChanged : Signal(T)",
        "{abstract} + rangeChanged : Signal(T, T)",
        "{abstract} + limitsChanged : Signal(T, T)",
        "{abstract} + sliderMoved : Signal(T, T)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None)",
        "+ __init__(orientation : Qt.Orientation, parent : QWidget | None = None)",
    )),
    ("limites", (
        "+ minimum() : T {query}",
        "+ setMinimum(minimum : T)",
        "+ maximum() : T {query}",
        "+ setMaximum(maximum : T)",
        "+ limits() : tuple[T, T] {query}",
        "+ setLimits(minimum : T, maximum : T)",
    )),
    ("intervalle choisi", (
        "+ lowerValue() : T {query}",
        "+ setLowerValue(lower : T)",
        "+ upperValue() : T {query}",
        "+ setUpperValue(upper : T)",
        "+ range() : tuple[T, T] {query}",
        "+ setRange(lower : T, upper : T)",
    )),
    ("tout l'intervalle", (
        "+ length() : T {query}",
        "+ setLength(length : T)",
        "+ widenBy(steps : int)",
        "+ center() : float {query}",
        "+ moveCenter(center : float)",
        "+ moveLowerValue(lower : T)",
        "+ moveUpperValue(upper : T)",
        "+ shiftBy(steps : int)",
    )),
    ("poignées et suivi", (
        "+ lowerSliderPosition() : T {query}",
        "+ upperSliderPosition() : T {query}",
        "+ isSliderDown() : bool {query}",
        "+ pressedHandle() : Handle {query}",
        "+ currentHandle() : Handle {query}",
        "+ setCurrentHandle(handle : Handle)",
        "+ hasTracking() : bool {query}",
        "+ setTracking(enable : bool)",
    )),
    ("rencontre des poignées", (
        "+ overlapAllowed() : bool {query}",
        "+ setOverlapAllowed(allowed : bool)",
        "+ collisionMode() : CollisionMode {query}",
        "+ setCollisionMode(mode : CollisionMode)",
    )),
    ("pas", (
        "+ resolution() : T {query}",
        "+ stepCount() : int {query}",
        "+ singleStep() : T {query}",
        "+ setSingleStep(step : T)",
        "+ pageStep() : T {query}",
        "+ setPageStep(step : T)",
    )),
    ("apparence", (
        "+ orientation() : Qt.Orientation {query}",
        "+ setOrientation(orientation : Qt.Orientation)",
        "+ tickPosition() : QSlider.TickPosition {query}",
        "+ setTickPosition(position : QSlider.TickPosition)",
        "+ tickInterval() : T {query}",
        "+ setTickInterval(interval : T)",
        "+ invertedAppearance() : bool {query}",
        "+ setInvertedAppearance(inverted : bool)",
        "+ invertedControls() : bool {query}",
        "+ setInvertedControls(inverted : bool)",
    )),
    ("texte", (
        "+ text() : str {query}",
        "+ textFromRange(lower : T, upper : T) : str {query}",
        "{abstract} + textFromValue(value : T) : str {query}",
        "+ intervalFormat() : QIntervalFormat {query}",
        "+ setIntervalFormat(intervalFormat : QIntervalFormat)",
    )),
))

HANDLE = enumeration_class("Handle", ("NoHandle = 0", "Lower = 1", "Upper = 2", "Both = 3"), "widget")
COLLISION_MODE = enumeration_class("CollisionMode", ("Blocking = 0", "Pushing = 1"), "widget")

RANGE_SLIDER = UmlClass("QRangeSlider", "widget", compartments=(
    ("signaux", (
        "+ lowerValueChanged : Signal(int)",
        "+ upperValueChanged : Signal(int)",
        "+ rangeChanged : Signal(int, int)",
        "+ limitsChanged : Signal(int, int)",
        "+ sliderMoved : Signal(int, int)",
    )),
))

REAL_RANGE_SLIDER = UmlClass("QRealRangeSlider", "widget", compartments=(
    ("signaux", (
        "+ lowerValueChanged : Signal(float)",
        "+ upperValueChanged : Signal(float)",
        "+ rangeChanged : Signal(float, float)",
        "+ limitsChanged : Signal(float, float)",
        "+ sliderMoved : Signal(float, float)",
        "+ decimalsChanged : Signal(int)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None)",
        "+ __init__(orientation : Qt.Orientation, parent : QWidget | None = None)",
    )),
    ("décimales", (
        "+ decimals() : int {query}",
        "+ setDecimals(digits : int)",
    )),
))

DIAGRAM = UmlDiagram(
    "q_range_slider",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None, None),
        (ABSTRACT_WIDGET, None, None),
        (BASE, SPAN, (HANDLE, COLLISION_MODE)),
        (RANGE_SLIDER, REAL_RANGE_SLIDER, None),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QAbstractRangeSlider", "QAbstractWidget"),
        UmlEdge("nest", "Handle", "QAbstractRangeSlider"),
        UmlEdge("nest", "CollisionMode", "QAbstractRangeSlider"),
        UmlEdge("inherit", "QRangeSlider", "QAbstractRangeSlider", "T = int"),
        UmlEdge("inherit", "QRealRangeSlider", "QAbstractRangeSlider", "T = float"),
    ),
    grid=True,
    column_gap=30.0,  # a little narrower than the default 34: three columns within the width of a sheet
    # QAbstractWidget as wide as its column: the arrows meet it clear of the tab of its frame.
    uniform=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between two modules, one frame closes and one opens.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_abstract_widget", ("QAbstractWidget",)),
            ("q_range_slider", ("QAbstractRangeSlider", "Handle", "CollisionMode", "QRangeSlider", "QRealRangeSlider")),
        )),
    ),
)

DESCRIPTION = ("QAbstractRangeSlider, générique en T, hérite de QAbstractWidget, un QWidget abstrait ; elle porte "
               "toute l'interface et déclare les énumérations Handle et CollisionMode. QRangeSlider fixe T à int, "
               "QRealRangeSlider à float ; chacune déclare les signaux de ses nombres, et la variante réelle ajoute "
               "les décimales.")
