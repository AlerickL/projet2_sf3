"""L'UML de la fiche ``q_slider_spin_box.md`` : `QSliderSpinBox`, `QRealSliderSpinBox` et leur base abstraite.

La base générique porte toute l'interface, avec le type ``T`` de la valeur. Les deux classes
concrètes fixent ``T`` et déclarent leurs signaux ; la variante réelle ajoute les décimales et
l'échelle. Les protocoles imbriqués de la base, `ValueControl` et `ValueSlider`, ne servent
qu'à écrire une autre combinaison : le diagramme les omet, la fiche renvoie à leurs pages.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap, name_only,
)

from . import edustem_frames

ABSTRACT_WIDGET = name_only(UmlClass("QAbstractWidget", "support", abstract=True))

BASE = UmlClass("QAbstractSliderSpinBox", "widget", abstract=True, template="T : (int, float)", compartments=(
    ("signals", (
        "+ editingFinished : Signal()",
        "{abstract} + valueChanged : Signal(T)",
        "{abstract} + rangeChanged : Signal(T, T)",
    )),
    ("construction", (
        "+ __init__(slider : ValueSlider[T], spinBox : ValueControl[T], "
        "orientation : Qt.Orientation = Qt.Orientation.Horizontal, parent : QWidget | None = None)",
    )),
    ("value and range", (
        "+ value() : T {query}",
        "+ setValue(value : T)",
        "+ minimum() : T {query}",
        "+ setMinimum(minimum : T)",
        "+ maximum() : T {query}",
        "+ setMaximum(maximum : T)",
        "+ setRange(minimum : T, maximum : T)",
    )),
    ("steps and tracking", (
        "+ singleStep() : T {query}",
        "+ setSingleStep(step : T)",
        "+ pageStep() : T {query}",
        "+ setPageStep(step : T)",
        "+ hasTracking() : bool {query}",
        "+ setTracking(enable : bool)",
    )),
    ("spin box", (
        "+ prefix() : str {query}",
        "+ setPrefix(text : str)",
        "+ suffix() : str {query}",
        "+ setSuffix(text : str)",
        "+ specialValueText() : str {query}",
        "+ setSpecialValueText(text : str)",
        "+ wrapping() : bool {query}",
        "+ setWrapping(enable : bool)",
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

SLIDER_SPIN_BOX = UmlClass("QSliderSpinBox", "widget", compartments=(
    ("signals", (
        "+ valueChanged : Signal(int)",
        "+ rangeChanged : Signal(int, int)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        # The default, Qt.Orientation.Horizontal as in the base, elided: with it, two such boxes
        # side by side would exceed the width of a sheet.
        "+ __init__(orientation : Qt.Orientation = …, parent : QWidget | None = None)",
    )),
))

REAL_SLIDER_SPIN_BOX = UmlClass("QRealSliderSpinBox", "widget", compartments=(
    ("aliases", ("{static} + Scale : type[Scale] {readOnly}",)),
    ("signals", (
        "+ valueChanged : Signal(float)",
        "+ rangeChanged : Signal(float, float)",
        "+ decimalsChanged : Signal(int)",
        "+ scaleChanged : Signal(Scale)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        # The default, Qt.Orientation.Horizontal as in the base, elided: with it, two such boxes
        # side by side would exceed the width of a sheet.
        "+ __init__(orientation : Qt.Orientation = …, parent : QWidget | None = None)",
    )),
    ("decimals and scale", (
        "+ decimals() : int {query}",
        "+ setDecimals(decimals : int)",
        "+ resolution() : float {query}",
        "+ scale() : Scale {query}",
        "+ setScale(scale : Scale)",
    )),
))

SCALE = enumeration_class("Scale", ("Linear = 0", "Logarithmic = 1"), "support")

DIAGRAM = UmlDiagram(
    "q_slider_spin_box",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), SPAN),
        (ABSTRACT_WIDGET, None),
        (BASE, SPAN),
        (SLIDER_SPIN_BOX, REAL_SLIDER_SPIN_BOX),
        (None, SCALE),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QAbstractSliderSpinBox", "QAbstractWidget"),
        UmlEdge("inherit", "QSliderSpinBox", "QAbstractSliderSpinBox", "T = int"),
        UmlEdge("inherit", "QRealSliderSpinBox", "QAbstractSliderSpinBox", "T = float"),
        UmlEdge("depend", "QRealSliderSpinBox", "Scale"),
    ),
    grid=True,
    # QAbstractWidget and the enumeration as wide as their column: the arrows meet them clear of their tabs.
    uniform=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between two modules, one frame closes and one opens.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(1, 1, 22.0), None, frames_gap(1, 1, 22.0)),
    packages=edustem_frames(
        ("widgets", (
            ("q_abstract_widget", ("QAbstractWidget",)),
            ("q_slider_spin_box", ("QAbstractSliderSpinBox", "QSliderSpinBox", "QRealSliderSpinBox")),
            ("q_real_slider", ("Scale",)),
        )),
    ),
)

DESCRIPTION = ("QAbstractSliderSpinBox, générique en T, hérite de QAbstractWidget, un QWidget abstrait ; elle "
               "porte toute l'interface. QSliderSpinBox fixe T à int, QRealSliderSpinBox à float ; la variante réelle "
               "ajoute les décimales et l'échelle, l'énumération Scale de QRealSlider, qu'elle reprend sous "
               "son nom.")
