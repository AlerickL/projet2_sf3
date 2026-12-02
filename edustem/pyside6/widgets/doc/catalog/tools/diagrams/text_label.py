"""L'UML de la fiche ``q_text_label.md`` : `QTextLabel`, son énumération et `QNumberFormat`."""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

TEXT_LABEL = UmlClass("QTextLabel", "widget", compartments=(
    ("constants", ("{static} + DefaultMinimumFontPointSize : float = 6.0 {readOnly}",)),
    ("signals", (
        "+ textChanged : Signal(str)",
        "+ numberFormatChanged : Signal(QNumberFormat)",
        "+ elideModeChanged : Signal(Qt.TextElideMode)",
        "+ wrapModeChanged : Signal(QTextOption.WrapMode)",
        "+ maximumLineCountChanged : Signal(int)",
        "+ fontScalingChanged : Signal(FontScaling)",
        "+ minimumFontPointSizeChanged : Signal(float)",
        "+ maximumFontPointSizeChanged : Signal(float)",
        "+ alignmentChanged : Signal(Qt.AlignmentFlag)",
        "+ elisionChanged : Signal(bool)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(text : str = \"\", parent : QWidget | None = None)",
    )),
    ("content", (
        "+ text() : str {query}",
        "+ setText(text : str)",
        "+ number() : SupportsFloat | None {query}",
        "+ setNum(number : SupportsFloat)",
        "+ clear()",
        "+ numberFormat() : QNumberFormat {query}",
        "+ setNumberFormat(numberFormat : QNumberFormat)",
    )),
    ("text layout", (
        "+ elideMode() : Qt.TextElideMode {query}",
        "+ setElideMode(mode : Qt.TextElideMode)",
        "+ elideFunction() : Callable[[str, QFontMetricsF, float], str] | None {query}",
        "+ setElideFunction(function : Callable[[str, QFontMetricsF, float], str] | None)",
        "{static} + elided(text : str, metrics : QFontMetricsF, mode : Qt.TextElideMode, width : float) : str",
        "+ wrapMode() : QTextOption.WrapMode {query}",
        "+ setWrapMode(mode : QTextOption.WrapMode)",
        "+ maximumLineCount() : int {query}",
        "+ setMaximumLineCount(count : int)",
        "+ alignment() : Qt.AlignmentFlag {query}",
        "+ setAlignment(alignment : Qt.AlignmentFlag)",
    )),
    ("font", (
        "+ fontScaling() : FontScaling {query}",
        "+ setFontScaling(scaling : FontScaling)",
        "+ minimumFontPointSize() : float {query}",
        "+ setMinimumFontPointSize(pointSize : float)",
        "+ maximumFontPointSize() : float {query}",
        "+ setMaximumFontPointSize(pointSize : float)",
    )),
    ("display", (
        "+ displayedText() : str {query}",
        "+ isElided() : bool {query}",
        "+ effectiveFont() : QFont {query}",
    )),
))

FONT_SCALING = enumeration_class("FontScaling", ("Natural = 0", "ShrinkToFit = 1", "Fit = 2"), "widget")

NUMBER_FORMAT = UmlClass("QNumberFormat", "support", compartments=(
    ("constants", (
        "{static} + ShortestPrecision : int {readOnly}",
        "{static} + DefaultPrecision : int = 6 {readOnly}",
    )),
    ("", (
        "+ __init__(notation : Notation = Notation.Auto, precision : int = DefaultPrecision, *, "
        "prefix : str = \"\", suffix : str = \"\", groupSeparatorShown : bool = False)",
        "+ notation() : Notation {query}",
        "+ setNotation(notation : Notation)",
        "+ precision() : int {query}",
        "+ setPrecision(precision : int)",
        "+ prefix() : str {query}",
        "+ setPrefix(prefix : str)",
        "+ suffix() : str {query}",
        "+ setSuffix(suffix : str)",
        "+ isGroupSeparatorShown() : bool {query}",
        "+ setGroupSeparatorShown(shown : bool)",
        "+ toString(value : SupportsFloat, locale : QLocale) : str {query}",
    )),
))

NOTATION = enumeration_class("Notation", ("Fixed = 0", "Scientific = 1", "Auto = 2"), "support")

DIAGRAM = UmlDiagram(
    "q_text_label",
    rows=(
        (external_class("QFrame", "PySide6.QtWidgets"), None),
        (TEXT_LABEL, FONT_SCALING),
        (NUMBER_FORMAT, NOTATION),
    ),
    edges=(
        UmlEdge("inherit", "QTextLabel", "QFrame"),
        UmlEdge("nest", "FontScaling", "QTextLabel"),
        # The label keeps its own copy of the format: a composition (T-310).
        UmlEdge("compose", "QTextLabel", "QNumberFormat", source_multiplicity="1", target_multiplicity="1"),
        UmlEdge("nest", "Notation", "QNumberFormat"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow; between the two modules, two frames close and two open.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(2, 2, 22.0)),
    packages=edustem_frames(
        ("widgets", (("q_text_label", ("QTextLabel", "FontScaling")),)),
        ("core", (("q_number_format", ("QNumberFormat", "Notation")),)),
    ),
)

DESCRIPTION = ("QTextLabel hérite de QFrame et déclare l'énumération FontScaling ; "
               "il possède sa copie d'un QNumberFormat, de edustem.pyside6.core, pour écrire ses nombres.")
