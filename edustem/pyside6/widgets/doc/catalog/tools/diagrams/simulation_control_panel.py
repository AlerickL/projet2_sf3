"""L'UML de la fiche ``q_simulation_control_panel.md`` : `QSimulationControlPanel` et ses sept énumérations.

Le panneau est montré en entier, ses énumérations empilées à sa droite. `Block`, `Setting` et
`CompactGroup` sont des drapeaux, qui se combinent par ``|`` : le diagramme les marque comme les
autres, par leurs littéraux.

Le moteur qu'il pilote, `QSimulationEngine`, n'est que nommé, dans le cadre de son module, sous le
panneau : sa fiche est sur le site documentaire. Il est générique en ``Sim``, la simulation qu'il
exécute.

Les membres sont recopiés du guide ``simulab`` (``learning_app/simulab/uml_diagrams.py``,
``PANEL`` et les énumérations), et non importés : un client du cadre UML n'emprunte rien à un
autre (skill ``uml-diagrams``). Le constructeur a ici ses deux formes (T-251).
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    UmlClass, UmlDiagram, UmlEdge, UmlPackage, enumeration_class, external_class, frames_gap,
)

CONTROL_PANEL = UmlClass("QSimulationControlPanel", "widget", compartments=(
    ("constants", (
        "{static} + TickRates : tuple[int, ...] = (10, 30, 60, 120) {readOnly}",
        "{static} + DeliveryRates : tuple[int, ...] = (15, 30, 60) {readOnly}",
        "{static} + RefreshIntervalMs : int = 250 {readOnly}",
    )),
    ("signals", (
        "+ speedEditorChanged : Signal(SpeedEditor)",
        "+ defaultsRestored : Signal()",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(engine : QSimulationEngine | None = None, parent : QWidget | None = None)",
    )),
    ("engine and view", (
        "+ engine() : QSimulationEngine | None {query}",
        "+ setEngine(engine : QSimulationEngine | None)",
        "+ view() : QSimulationView[Any] | None {query}",
        "+ setView(view : QSimulationView[Any] | None)",
    )),
    ("panel settings", (
        "+ visibleBlocks() : Block {query}",
        "+ setVisibleBlocks(blocks : Block)",
        "+ detail() : Detail | None {query}",
        "+ setDetail(detail : Detail)",
        "+ visibleSettings() : Setting {query}",
        "+ setVisibleSettings(settings : Setting)",
        "+ speedEditor() : SpeedEditor {query}",
        "+ setSpeedEditor(editor : SpeedEditor)",
        "+ orientation() : Qt.Orientation {query}",
        "+ setOrientation(orientation : Qt.Orientation)",
        "+ zoneStyle() : ZoneStyle {query}",
        "+ setZoneStyle(style : ZoneStyle)",
        "+ compactGroups() : CompactGroup {query}",
        "+ setCompactGroups(groups : CompactGroup)",
        "+ isCompact() : bool {query}",
        "+ setCompact(compact : bool)",
        "+ color(role : ColorRole) : QColor {query}",
        "+ setColor(role : ColorRole, color : QColor)",
        "+ highLoadThreshold() : float {query}",
        "+ setHighLoadThreshold(threshold : float)",
        "+ refreshRate() : float {query}",
        "+ setRefreshRate(hertz : float)",
    )),
    ("commands to the engine", (
        "+ togglePause()",
        "+ stepOnce()",
        "+ tickOnce()",
        "+ reset()",
        "+ restoreDefaults()",
        "+ applySpeed(factor : float)",
        "+ applyTickChoice(index : int)",
        "+ applyDeliveryChoice(index : int)",
    )),
    ("display", (
        "+ showRunState(runState : QSimulationEngine.RunState)",
        "+ showConfig(config : EngineConfig)",
        "+ showSnapshot(snapshot : Snapshot[Any])",
        "+ showError(message : str)",
        "+ countFrame(seconds : float)",
        "+ refreshMeasures()",
    )),
))

BLOCK = enumeration_class("Block", ("Simulation = 1", "EffectiveSpeed = 2", "Loads = 4", "Rates = 8",
                                    "Configuration = 16", "ErrorTrace = 32"), "widget")
DETAIL = enumeration_class("Detail", ("Minimal = 0", "Partial = 1", "Extended = 2"), "widget")
SETTING = enumeration_class("Setting", ("Speed = 1", "TickPeriod = 2", "DeliveryPeriod = 4"), "widget")
COMPACT_GROUP = enumeration_class("CompactGroup", ("Bars = 1", "Details = 2", "Buttons = 4", "Spacing = 8"), "widget")
SPEED_EDITOR = enumeration_class("SpeedEditor", ("SpinBox = 0", "Slider = 1", "Presets = 2"), "widget")
COLOR_ROLE = enumeration_class("ColorRole", ("Inactive = 0", "Stopped = 1", "Running = 2", "Lagging = 3", "Error = 4",
                                             "Compute = 5", "Copy = 6", "Slots = 7", "Drawing = 8", "OtherWork = 9",
                                             "NormalLoad = 10", "HighLoad = 11", "SaturatedLoad = 12"), "widget")
ZONE_STYLE = enumeration_class("ZoneStyle", ("Headings = 0", "GroupBoxes = 1"), "widget")

_ENUMERATIONS = (DETAIL, BLOCK, SETTING, SPEED_EDITOR, ZONE_STYLE, COMPACT_GROUP, COLOR_ROLE)

# The engine, by its name: a class of edustem that comes with the panel.
ENGINE = UmlClass("QSimulationEngine", "support", template="Sim : Simulation[Any, Any]")

DIAGRAM = UmlDiagram(
    "q_simulation_control_panel",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (CONTROL_PANEL, _ENUMERATIONS),
        (ENGINE, None),
    ),
    edges=(
        UmlEdge("inherit", "QSimulationControlPanel", "QWidget"),
        *(UmlEdge("nest", enumeration.name, "QSimulationControlPanel") for enumeration in _ENUMERATIONS),
        # The panel keeps the engine passed to setEngine(), without owning it: an association (T-310).
        UmlEdge("assoc", "QSimulationControlPanel", "QSimulationEngine", "drives", target_multiplicity="0..1"),
    ),
    grid=True,
    # The engine as wide as the panel: the line of the association reaches its middle, clear of the tab of its module.
    uniform=True,
    legend=True,
    # Under the base: four tabs open, then the arrow. Under the panel: its module and the layer widgets
    # close, the layer core and the module of the engine open, with the association between them.
    row_gaps=(frames_gap(0, 4, 22.0), frames_gap(2, 2, 22.0)),
    packages=(UmlPackage("edustem.pyside6", packages=(
        UmlPackage("simulab", packages=(
            UmlPackage("widgets", packages=(
                UmlPackage("q_simulation_control_panel", (
                    "QSimulationControlPanel", *(enumeration.name for enumeration in _ENUMERATIONS))),
            )),
            UmlPackage("core", packages=(
                UmlPackage("q_simulation_engine", ("QSimulationEngine",)),
            )),
        )),
    )),),
)

DESCRIPTION = ("QSimulationControlPanel hérite de QWidget et déclare sept énumérations : Detail, Block, Setting, "
               "SpeedEditor, ZoneStyle, CompactGroup et ColorRole. Block, Setting et CompactGroup sont des drapeaux, "
               "qui se combinent. Le panneau pilote un QSimulationEngine qu'il garde sans le posséder, générique "
               "en Sim, nommé seulement, dans le "
               "module q_simulation_engine de la couche core. Il montre la configuration du moteur, par "
               "showConfig, et rétablit ses défauts par restoreDefaults, qu'annonce defaultsRestored.")
