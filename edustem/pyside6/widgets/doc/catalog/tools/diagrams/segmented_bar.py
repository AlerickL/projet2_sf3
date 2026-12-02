"""L'UML de la fiche ``q_segmented_bar.md`` : `QSegmentedBar` et ses sept énumérations.

La barre est la seule classe publique de son module. Elle porte toute l'interface et déclare ses
énumérations, empilées à sa droite. `ThresholdMark` et `TextContent` sont des drapeaux, qui se
combinent par ``|`` : le diagramme les marque comme les autres, par leurs littéraux.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap

from . import edustem_frames

_COLOR = "QColor | Qt.GlobalColor | str"

SEGMENTED_BAR = UmlClass("QSegmentedBar", "widget", compartments=(
    ("signals", ("+ levelChanged : Signal(Level)",)),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(title : str = \"\", parent : QWidget | None = None)",
    )),
    ("segments", (
        "+ count() : int {query}",
        f"+ addSegment(name : str, color : {_COLOR}) : int",
        f"+ insertSegment(index : int, name : str, color : {_COLOR}) : int",
        "+ removeSegment(index : int)",
        "+ clear()",
        "+ indexOf(name : str) : int {query}",
        "+ segmentName(index : int) : str {query}",
        "+ setSegmentName(index : int, name : str)",
        "+ segmentColor(index : int) : QColor {query}",
        f"+ setSegmentColor(index : int, color : {_COLOR})",
        "+ segmentPrefix(index : int) : str | None {query}",
        "+ setSegmentPrefix(index : int, prefix : str | None)",
        "+ segmentSuffix(index : int) : str | None {query}",
        "+ setSegmentSuffix(index : int, suffix : str | None)",
        "+ segmentText(index : int) : str {query}",
    )),
    ("values and scale", (
        "+ values() : list[float] {query}",
        "+ setValues(values : Sequence[float])",
        "+ value(index : int) : float {query}",
        "+ setValue(index : int, value : float)",
        "+ clearValues()",
        "+ hasValues() : bool {query}",
        "+ total() : float {query}",
        "+ maximum() : float {query}",
        "+ setMaximum(maximum : float)",
    )),
    ("level", (
        "+ level() : Level {query}",
        "+ warningThreshold() : float {query}",
        "+ setWarningThreshold(threshold : float)",
        "+ criticalThreshold() : float {query}",
        "+ setCriticalThreshold(threshold : float)",
        "+ levelOverride() : Level | None {query}",
        "+ setLevelOverride(level : Level | None)",
        "+ levelColor(level : Level) : QColor {query}",
        f"+ setLevelColor(level : Level, color : {_COLOR})",
        "+ levelText(level : Level) : str {query}",
        "+ setLevelText(level : Level, text : str)",
        "+ levelIndication() : LevelIndication {query}",
        "+ setLevelIndication(indication : LevelIndication)",
        "+ hasLevelShapes() : bool {query}",
        "+ setLevelShapes(shapes : bool)",
        "+ thresholdMarks() : ThresholdMark {query}",
        "+ setThresholdMarks(marks : ThresholdMark)",
    )),
    ("text", (
        "+ title() : str {query}",
        "+ setTitle(title : str)",
        "+ decimals() : int {query}",
        "+ setDecimals(decimals : int)",
        "+ textFromValue(value : float) : str {query}",
        "+ prefix() : str {query}",
        "+ setPrefix(prefix : str)",
        "+ suffix() : str {query}",
        "+ setSuffix(suffix : str)",
        "+ totalContent() : TextContent {query}",
        "+ setTotalContent(content : TextContent)",
        "+ summaryText() : str {query}",
        "+ toolTipText() : str {query}",
    )),
    ("layout", (
        "+ displayMode() : DisplayMode {query}",
        "+ setDisplayMode(mode : DisplayMode)",
        "+ legendContent() : TextContent {query}",
        "+ setLegendContent(content : TextContent)",
        "+ legendOverflow() : LegendOverflow {query}",
        "+ setLegendOverflow(overflow : LegendOverflow)",
        "+ legendSpacing() : int {query}",
        "+ setLegendSpacing(spacing : int)",
        "+ legendAlignment() : Qt.AlignmentFlag {query}",
        "+ setLegendAlignment(alignment : Qt.AlignmentFlag)",
        "+ trackStyle() : TrackStyle {query}",
        "+ setTrackStyle(style : TrackStyle)",
    )),
))

LEVEL = enumeration_class("Level", ("Normal = 0", "Warning = 1", "Critical = 2"), "widget")
LEVEL_INDICATION = enumeration_class("LevelIndication", ("Hidden = 0", "Dot = 1", "DotAndTrack = 2"), "widget")
THRESHOLD_MARK = enumeration_class("ThresholdMark", ("Warning = 1", "Critical = 2"), "widget")
DISPLAY_MODE = enumeration_class("DisplayMode", ("Detailed = 0", "Compact = 1"), "widget")
TRACK_STYLE = enumeration_class("TrackStyle", ("Native = 0", "Block = 1"), "widget")
TEXT_CONTENT = enumeration_class(
    "TextContent", ("Name = 1", "Value = 2", "Affixes = 4", "PercentOfMaximum = 8", "PercentOfTotal = 16"), "widget")
LEGEND_OVERFLOW = enumeration_class("LegendOverflow", ("Collapse = 0", "Wrap = 1", "Elide = 2"), "widget")

_ENUMERATIONS = (LEVEL, LEVEL_INDICATION, THRESHOLD_MARK, TEXT_CONTENT, DISPLAY_MODE, LEGEND_OVERFLOW, TRACK_STYLE)

DIAGRAM = UmlDiagram(
    "q_segmented_bar",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (SEGMENTED_BAR, _ENUMERATIONS),
    ),
    edges=(
        UmlEdge("inherit", "QSegmentedBar", "QWidget"),
        *(UmlEdge("nest", enumeration.name, "QSegmentedBar") for enumeration in _ENUMERATIONS),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_segmented_bar", ("QSegmentedBar", *(enumeration.name for enumeration in _ENUMERATIONS))),)),
    ),
)

DESCRIPTION = ("QSegmentedBar hérite de QWidget et déclare sept énumérations : Level, LevelIndication, "
               "ThresholdMark, TextContent, DisplayMode, LegendOverflow et TrackStyle. ThresholdMark et TextContent "
               "sont des drapeaux, qui se combinent.")
