"""L'UML de la fiche ``q_real_slider.md`` : `QRealSlider`, `QRealScrollBar`, `QRealDial` et leur mixin.

Le mixin porte toute l'interface réelle. Il ne déclare pas les cinq signaux réels : chaque
classe concrète doit les redéclarer, sous peine de `TypeError` à la création de la classe. Le
diagramme les montre donc dans le mixin, comme des membres abstraits. Les trois classes
concrètes n'ajoutent que ce qui est propre à leur base Qt. Leur constructeur est celui de Qt,
que le mixin transmet tel quel.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import SPAN, UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

MIXIN = UmlClass("QRealSliderMixin", "widget", compartments=(
    ("signaux, redéclarés par chaque classe", (
        "{abstract} + valueChanged : Signal(float)",
        "{abstract} + sliderMoved : Signal(float)",
        "{abstract} + rangeChanged : Signal(float, float)",
        "{abstract} + decimalsChanged : Signal(int)",
        "{abstract} + scaleChanged : Signal(Scale)",
    )),
    ("construction", ("+ __init__(*args : object, **kwargs : object)",)),
    ("valeur et intervalle", (
        "+ value() : float {query}",
        "+ setValue(v : float)",
        "+ minimum() : float {query}",
        "+ setMinimum(lo : float)",
        "+ maximum() : float {query}",
        "+ setMaximum(hi : float)",
        "+ setRange(lo : float, hi : float)",
        "+ sliderPosition() : float {query}",
        "+ setSliderPosition(v : float)",
    )),
    ("pas", (
        "+ singleStep() : float {query}",
        "+ setSingleStep(s : float)",
        "+ pageStep() : float {query}",
        "+ setPageStep(p : float)",
    )),
    ("décimales et échelle", (
        "+ decimals() : int {query}",
        "+ setDecimals(digits : int)",
        "+ resolution() : float {query}",
        "+ stepCount() : int {query}",
        "+ scale() : Scale {query}",
        "+ setScale(scale : Scale)",
    )),
    ("position entière de Qt", (
        "+ baseFromValue(v : float) : int {query}",
        "+ valueFromBase(i : int) : float {query}",
    )),
))

SCALE = enumeration_class("Scale", ("Linear = 0", "Logarithmic = 1"), "widget")

REAL_SLIDER = UmlClass("QRealSlider", "widget", compartments=(
    ("", (
        "+ tickInterval() : float {query}",
        "+ setTickInterval(t : float)",
    )),
))
REAL_SCROLL_BAR = UmlClass("QRealScrollBar", "widget")
REAL_DIAL = UmlClass("QRealDial", "widget", compartments=(("", ("+ notchSize() : float {query}",)),))

DIAGRAM = UmlDiagram(
    "q_real_slider",
    rows=(
        (external_class("QSlider", "PySide6.QtWidgets"), external_class("QScrollBar", "PySide6.QtWidgets"),
         external_class("QDial", "PySide6.QtWidgets")),
        (REAL_SLIDER, REAL_SCROLL_BAR, REAL_DIAL),
        # The mixin under the three classes, its enumeration under it: four straight lines.
        ((MIXIN, SCALE), SPAN, SPAN),
    ),
    edges=(
        UmlEdge("inherit", "QRealSlider", "QSlider"),
        UmlEdge("inherit", "QRealScrollBar", "QScrollBar"),
        UmlEdge("inherit", "QRealDial", "QDial"),
        UmlEdge("inherit", "QRealSlider", "QRealSliderMixin"),
        UmlEdge("inherit", "QRealScrollBar", "QRealSliderMixin"),
        UmlEdge("inherit", "QRealDial", "QRealSliderMixin"),
        UmlEdge("nest", "Scale", "QRealSliderMixin"),
    ),
    grid=True,
    legend=True,
    # Under the bases: three tabs open, then the arrows.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_real_slider", ("QRealSlider", "QRealScrollBar", "QRealDial", "QRealSliderMixin", "Scale")),)),
    ),
)

DESCRIPTION = ("QRealSlider, QRealScrollBar et QRealDial héritent chacun de leur classe de Qt, QSlider, QScrollBar "
               "et QDial, et du mixin QRealSliderMixin, qui porte la valeur, l'intervalle, les pas, les décimales "
               "et l'échelle en nombres réels. Le mixin déclare l'énumération Scale ; chaque classe redéclare ses "
               "cinq signaux réels. QRealSlider ajoute l'intervalle des graduations, QRealDial l'écart des crans.")
