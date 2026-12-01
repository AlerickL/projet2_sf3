"""Les diagrammes UML du guide : l'interface publique du moteur de simulation, dessinée à la main.

Chaque diagramme est décrit ici comme une donnée : ses classes, rangée par
rangée, et leurs relations. Une classe y paraît en extrait, réduite aux
membres que l'étape présente ; un membre ``...`` marque les membres omis.
Le dessin revient au cadre UML de la bibliothèque (``edustem.pyside6.uml``,
skill ``uml-diagrams``) : la mise en page, la mesure du texte, le SVG clair
et sombre, les PNG à l'échelle 1 et 2. Ce module ne garde que les
diagrammes du guide, leurs thèmes et leurs dossiers. `write_all` écrit
chaque diagramme dans `UML_FOLDER` ; l'application affiche ses PNG.

Tous les textes de tous les diagrammes ont la même taille à l'écran : un
diagramme n'est jamais réduit. Un diagramme d'étape tient dans
`STEP_MAX_WIDTH`, un diagramme de synthèse dans `SYNTHESIS_MAX_WIDTH` ; un
diagramme trop large se redessine (piles, extraits, membres sur
plusieurs lignes), le test le vérifie. Un membre plus large que
`MAX_MEMBER_WIDTH`, du cadre, passe à la ligne entre ses paramètres.

La notation suit la norme de codage du cours (annexe 3) : une propriété
est un attribut marqué ``«property»``, ``{readOnly}`` sans mutateur ;
aucun décorateur n'y paraît ; un membre abstrait est en italique, un
membre de classe souligné ; ``{query}`` marque une opération qui ne change
pas l'objet. Une énumération porte ``«enumeration»``, les fonctions d'un
module ``«utility»``. Seule exception à la règle des décorateurs : une classe
de données figée, déclarée par ``@dataclass(frozen=True)``, comme un état figé
ou l'instantané, porte ``«dataclass»`` au-dessus de son nom et ``{frozen=True}``
sous lui (`frozen_data_class`, T-309, T-320). Une classe imbriquée se relie à la classe qui la
contient par un cercle marqué d'une croix, du côté de celle-ci. Un
compartiment peut porter un titre (UML 2).

Chaque classe porte la couleur de son thème (`THEMES`) : le contrat,
l'instantané, le moteur, le panneau de commande, la vue, Simulab. Le code de l'application est
en gris ; une classe de Qt, de Python ou d'une autre partie d'edustem, en
simple contour pointillé.

Un diagramme peut porter une légende de ses couleurs (``legend``), comme
la carte d'une synthèse, dont les boîtes d'une même pile ont la même
largeur (``uniform``).

Les diagrammes de la synthèse du chapitre 1 suivent la référence UML de
l'explainer du moteur (``simulation/explainer/uml.js``, T-208, T-216).
Ils alignent leurs cellules en colonnes (``grid``). La carte se lit en
blocs titrés, de haut en bas (``blocks``) : les classes fondamentales,
chacune sous sa base ; les énumérations imbriquées, chacune sous sa
classe ; les fonctions utilitaires. Les diagrammes détaillés montrent
chaque classe du moteur et de ses exemples dans le cadre de son module,
lui-même dans ceux de ses paquets, comme le chemin d'un import
(``packages``) : ``edustem.pyside6.simulation``, puis ``core``,
``widgets`` ou ``examples``, puis le module. Une classe de Qt, de
Python ou d'une autre partie d'edustem reste hors des cadres. Les
diagrammes des étapes n'ont pas de cadres : à 620 pixels, ils n'auraient
plus la place de leurs membres. Ceux de l'exemple, dans les synthèses des
chapitres 2 et 3, n'en ont pas non plus (T-226). Une classe d'exemple y
serait sous quatre cadres emboîtés, et leurs huit classes, chacune sous
sa base, dépasseraient `SYNTHESIS_MAX_WIDTH` : 930 pixels au moins, même
avec les noms réduits de la carte. Les tenir dans la largeur demanderait
des traits qui se croisent, ou une base à côté de sa classe dérivée.

Outil de maintenance pour le dessin. À l'exécution, l'application ne se
sert que de `uml_diagram`, qui rend le diagramme qu'une étape montre
(ses PNG, sa taille), avec son contenu en texte pour les relecteurs.
Ceux-ci ne voient pas l'image. Le texte des cartes donne donc aussi leur
disposition et la couleur de chaque classe (``layout_text``) : les
synthèses des chapitres 1 et 2, et la page de la documentation qui montre
la carte de la bibliothèque, s'appuient sur elles. Une carte est une grille,
ou une seule rangée de piles, dont chaque pile forme une colonne.

Lancement (depuis new/sf3) :
    python -m edustem.pyside6.learning_app.simulab.uml_diagrams
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

from ...uml.gui import (
    DEFAULT_THEMES, ELLIPSIS, EXTERNAL, SPAN, UmlClass, UmlDiagram, UmlEdge, UmlPackage, UmlTheme, cell_at,
    cell_classes, diagram_classes, enumeration_class, external_class, frames_gap, frozen_data_class, member_marks,
    name_only, svg_size, used_themes,
)
from ...uml.widgets import offscreen_application, png_file, svg_file, write_diagram, write_svg
from ..common.image_assets import IMAGES_ROOT
from ..common.q_step_walkthrough import QStepWalkthrough

UML_FOLDER = IMAGES_ROOT / "simulab" / "uml"

# The generated documentation of edustem (new/docs) shows the diagrams of the chapter 1 synthesis, the
# reference of the library, with the map of the library alone: their SVG files are written there too.
DOCS_UML_FOLDER = Path(__file__).resolve().parents[5] / "docs" / "uml"
DOCS_DIAGRAMS = ("synthesis-library-overview", "synthesis-contract", "synthesis-engine", "synthesis-panel")

# The themes: one colour per main concept of the library, in the light and the dark variant, and what
# each colour stands for, in the legend and in the text for the reviewers, in the order of the legend.
# Simulab (chapter 4, T-312) is the last part of the library, before the code of the example. A class of
# Qt, of Python or of another package of edustem keeps the external theme of the framework, under a
# label of the guide. The explainer shows this palette, colours and order (T-317): its cross test reads
# these entries (uml_engine.test.js).
THEMES: dict[str, UmlTheme] = {
    "contract": UmlTheme("#00796B", "#4DD0C0", "le contrat"),
    "snapshot": UmlTheme("#B26A00", "#F4B02A", "l'instantané"),
    "engine": UmlTheme("#C2185B", "#FF6AAE", "le moteur"),
    "panel": UmlTheme("#1A5FE0", "#6AA6FF", "le panneau de commande"),
    "view": UmlTheme("#6A3FC8", "#B39DFF", "la vue"),
    "simulab": UmlTheme("#6B7D00", "#C5D64A", "Simulab"),
    "application": UmlTheme("#5F6B7A", "#A7B1BF", "le code de l'exemple"),
    EXTERNAL: replace(DEFAULT_THEMES[EXTERNAL], label="une classe de Qt, de Python ou d'un autre paquet d'edustem"),
}

# The colour of each theme in words, for the reviewers, who do not see the image.
COLOR_NAMES = {
    "contract": "vert sarcelle",
    "snapshot": "ocre",
    "engine": "rose",
    "panel": "bleu",
    "view": "violet",
    "simulab": "olive",
    "application": "gris",
    EXTERNAL: "contour pointillé",
}

# The widest a diagram may be, in pixels: it is never scaled down. A step shows its diagram in the
# explanation, 642 pixels wide at the least (topic 1.3, default window); a synthesis, in 899 pixels.
# The base of the panels of Simulab (chapter 4), with its type parameter, needs 622 (T-312).
STEP_MAX_WIDTH = 625
SYNTHESIS_MAX_WIDTH = 860

# ---------------------------------------------------------------- the classes of the library

QOBJECT = external_class("QObject", "PySide6.QtCore")
QWIDGET = external_class("QWidget", "PySide6.QtWidgets")
ABC_CLASS = external_class("ABC", "abc")
QABSTRACT_WIDGET = external_class("QAbstractWidget", "edustem.pyside6.widgets")
QMAIN_WINDOW = external_class("QMainWindow", "PySide6.QtWidgets")

SIMULATION = UmlClass(
    "Simulation", "contract", template="S", abstract=True,
    compartments=(
        ("", ("{abstract} + «property» dt : float {readOnly}",)),
        ("", ("{abstract} + reset()", "{abstract} + step()", "{abstract} + frozen_state() : S {query}")),
    ),
)

SNAPSHOT = frozen_data_class("Snapshot", "snapshot", template="S", compartments=(("", (
    "+ time : float {readOnly}",
    "+ step_count : int {readOnly}",
    "+ dt : float {readOnly}",
    "+ state : S {readOnly}",
    "+ steps_per_second : float = 0.0 {readOnly}",
    "+ lagging : bool = False {readOnly}",
    "+ compute_load : float = 0.0 {readOnly}",
    "+ copy_load : float = 0.0 {readOnly}",
)),))

SNAPSHOT_USED = frozen_data_class("Snapshot", "snapshot", template="S",
                                  compartments=(("", SNAPSHOT.compartments[0][1][:4] + (ELLIPSIS,)),))

# The snapshot, reduced to the measures of the engine thread.
SNAPSHOT_MEASURES = frozen_data_class("Snapshot", "snapshot", template="S",
                                      compartments=(("", (ELLIPSIS,) + SNAPSHOT.compartments[0][1][4:]),))

CONTRACT_UTILITY = UmlClass(
    "simulation_contract", "contract", stereotype="utility",
    compartments=(("", ("{static} + frozen_copy(array : np.ndarray) : np.ndarray",)),),
)

CHECK_UTILITY = UmlClass(
    "simulation_check", "contract", stereotype="utility",
    compartments=(("", ("{static} + check_simulation(simulation : Simulation[Any], steps : int = 5) : list[str]",)),),
)

ENGINE_SIGNALS = (
    "+ snapshotReady : Signal(Snapshot)",
    "+ runStateChanged : Signal(RunState)",
    "+ simulationReset : Signal()",
    "+ errorOccurred : Signal(str)",
    "+ settingsChanged : Signal()",
    "+ shutDownChanged : Signal()",
)
ENGINE_CONSTRUCTION = (
    "+ __init__(simulation : Sim, parent : QObject | None = None, *, threaded : bool = True)",
    "+ runState() : RunState {query}",
    "+ errorMessage() : str {query}",
    "+ lastSnapshot() : Snapshot[Any] | None {query}",
    "+ isThreaded() : bool {query}",
    "+ isShutDown() : bool {query}",
)
ENGINE_COMMANDS = (
    "+ start()", "+ pause()", "+ togglePause()", "+ stepOnce()", "+ reset()",
    "+ modify(modification : Callable[[Sim], object], *, reset : bool = False)",
    "+ shutdown()",
)
ENGINE_SETTINGS = (
    "+ speed() : float {query}",
    "+ setSpeed(factor : float)",
    "+ tickPeriod() : int {query}",
    "+ setTickPeriod(milliseconds : int)",
    "+ deliveryPeriod() : int {query}",
    "+ setDeliveryPeriod(milliseconds : int)",
    "+ deliveryPolicy() : DeliveryPolicy {query}",
    "+ setDeliveryPolicy(policy : DeliveryPolicy)",
)
ENGINE_MEASURES = ("+ deliveryRate() : float {query}", "+ deliveryLoad() : float {query}")
ENGINE_CONSTANTS = ("{static} + DefaultDeliveryPeriod : int = 16 {readOnly}",)


def engine(*compartments: tuple[str, tuple[str, ...]]) -> UmlClass:
    """Le moteur, réduit aux compartiments donnés."""
    return UmlClass("QSimulationEngine", "engine", template="Sim : Simulation[Any]", compartments=compartments)


ENGINE = engine(
    ("constantes", ENGINE_CONSTANTS), ("signaux", ENGINE_SIGNALS), ("construction et état de marche", ENGINE_CONSTRUCTION),
    ("commandes", ENGINE_COMMANDS), ("réglages", ENGINE_SETTINGS), ("mesures", ENGINE_MEASURES),
)
RUN_STATE = UmlClass("RunState", "engine", stereotype="enumeration",
                     compartments=(("", ("Stopped = 0", "Running = 1", "Error = 2")),))
DELIVERY_POLICY = UmlClass("DeliveryPolicy", "engine", stereotype="enumeration",
                           compartments=(("", ("Lockstep = 0", "Latest = 1", "OnDemand = 2")),))
PERIOD_UTILITY = UmlClass(
    "q_simulation_engine", "engine", stereotype="utility",
    compartments=(("", ("{static} + periodForRate(hertz : float) : int",)),),
)

PANEL_CONSTRUCTION = (
    "+ __init__(parent : QWidget | None = None)",
    "+ __init__(engine : QSimulationEngine | None, parent : QWidget | None = None)",
    "+ engine() : QSimulationEngine | None {query}",
    "+ setEngine(engine : QSimulationEngine | None)",
    "+ view() : QSimulationView[Any] | None {query}",
    "+ setView(view : QSimulationView[Any] | None)",
)
PANEL_SETTINGS = (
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
)
PANEL_COMMANDS = ("+ togglePause()", "+ stepOnce()", "+ reset()", "+ applySpeed(factor : float)",
                  "+ applyTickChoice(index : int)", "+ applyDeliveryChoice(index : int)")
PANEL_RECEPTION = ("+ showRunState(runState : QSimulationEngine.RunState)", "+ showSettings()",
                   "+ showSnapshot(snapshot : Snapshot[Any])", "+ showError(message : str)",
                   "+ countFrame(seconds : float)", "+ refreshMeasures()")


def panel(*compartments: tuple[str, tuple[str, ...]]) -> UmlClass:
    """Le panneau de commande, réduit aux compartiments donnés."""
    return UmlClass("QSimulationControlPanel", "panel", compartments=compartments)


PANEL = panel(
    ("constantes", ("{static} + TickRates : tuple[int, ...] = (10, 30, 60, 120) {readOnly}",
                    "{static} + DeliveryRates : tuple[int, ...] = (15, 30, 60) {readOnly}",
                    "{static} + RefreshIntervalMs : int = 250 {readOnly}")),
    ("signaux", ("+ speedEditorChanged : Signal(SpeedEditor)",)),
    ("construction, moteur et vue", PANEL_CONSTRUCTION),
    ("réglages du panneau", PANEL_SETTINGS),
    ("commandes vers le moteur", PANEL_COMMANDS),
    ("réception des signaux du moteur et de la vue", PANEL_RECEPTION),
)


def _enumeration(name: str, literals: tuple[str, ...]) -> UmlClass:
    """Une énumération imbriquée du panneau, par ses littéraux."""
    return enumeration_class(name, literals, "panel")


BLOCK = _enumeration("Block", ("Simulation = 1", "EffectiveSpeed = 2", "Loads = 4", "Rates = 8",
                               "Configuration = 16", "ErrorTrace = 32"))
DETAIL = _enumeration("Detail", ("Minimal = 0", "Partial = 1", "Extended = 2"))
SETTING = _enumeration("Setting", ("Speed = 1", "TickPeriod = 2", "DeliveryPeriod = 4"))
COMPACT_GROUP = _enumeration("CompactGroup", ("Bars = 1", "Details = 2", "Buttons = 4", "Spacing = 8"))
SPEED_EDITOR = _enumeration("SpeedEditor", ("SpinBox = 0", "Slider = 1", "Presets = 2"))
COLOR_ROLE = _enumeration("ColorRole", ("Inactive = 0", "Stopped = 1", "Running = 2", "Lagging = 3", "Error = 4",
                                        "Compute = 5", "Copy = 6", "Slots = 7", "Drawing = 8",
                                        "NormalLoad = 9", "HighLoad = 10", "SaturatedLoad = 11"))
ZONE_STYLE = _enumeration("ZoneStyle", ("Headings = 0", "GroupBoxes = 1"))

_VIEW_OPERATIONS = ("+ __init__(stateType : type[S], parent : QWidget | None = None)",
                    "+ snapshot() : Snapshot[S] | None {query}",
                    "+ showSnapshot(snapshot : Snapshot[Any])",
                    "{abstract} + paintState(painter : QPainter, state : S)")
VIEW = UmlClass(
    "QSimulationView", "view", template="S", abstract=True,
    compartments=(
        ("signaux", ("+ framePainted : Signal(float)",)),
        ("", _VIEW_OPERATIONS + ("+ renderImage(size : QSize | None = None) : QImage",
                                 "# _fitInView(painter : QPainter, rect : QRectF, viewport : QRectF | None = None, "
                                 "margin : float = 0.0, yUp : bool = True) : float",)),
        ("événements", ("+ paintEvent(event : QPaintEvent)",)),
    ),
)
# The view of 2.2, without the protected framing, which the guide leaves for later (T-260).
VIEW_BASE = UmlClass(
    "QSimulationView", "view", template="S", abstract=True,
    compartments=(
        ("signaux", ("+ framePainted : Signal(float)",)),
        ("", _VIEW_OPERATIONS + (ELLIPSIS,)),
        ("événements", ("+ paintEvent(event : QPaintEvent)",)),
    ),
)
# The view, reduced to what a derived view uses or provides.
VIEW_DERIVED = UmlClass(
    "QSimulationView", "view", template="S", abstract=True,
    compartments=(("", ("+ showSnapshot(snapshot : Snapshot[Any])",
                        "{abstract} + paintState(painter : QPainter, state : S)", ELLIPSIS)),),
)
# The base view with its constructor, which receives the type of the state (3.1).
VIEW_DERIVED_INIT = UmlClass(
    "QSimulationView", "view", template="S", abstract=True,
    compartments=(("", ("+ __init__(stateType : type[S], parent : QWidget | None = None)",
                        "+ showSnapshot(snapshot : Snapshot[Any])",
                        "{abstract} + paintState(painter : QPainter, state : S)", ELLIPSIS)),),
)
# The view, reduced to the signal that the panel counts.
VIEW_FRAMES = UmlClass("QSimulationView", "view", template="S", abstract=True,
                       compartments=(("signaux", ("+ framePainted : Signal(float)",)), ("", (ELLIPSIS,))))

# ---------------------------------------------------------------- the classes of the example

CLOCK_HAND_STATE = frozen_data_class("ClockHandState", "application", compartments=(
    ("", ("+ angle : float {readOnly}", "+ «property» / arrow : str {readOnly}")),))
CLOCK_HAND = UmlClass("ClockHand", "application", compartments=(
    ("", ("+ «property» dt : float {readOnly}",)),
    ("", ("+ __init__()", "+ reset()", "+ step()", "+ frozen_state() : ClockHandState {query}",
          "+ set_rate(degrees_per_second : float)")),
))
BOUNCING_BALLS_STATE = frozen_data_class("BouncingBallsState", "application")
BOUNCING_BALLS = UmlClass("BouncingBalls", "application")
BALLS_WINDOW = UmlClass("QBouncingBallsWindow", "application")
BALLS_VIEW = UmlClass("QBouncingBallsView", "application", compartments=(
    ("signaux", ("+ pixelsPerMetreChanged : Signal(float)",)),
    ("constantes", ("{static} + BackgroundColor : QColor {readOnly}", "{static} + BallColor : QColor {readOnly}",
                    "{static} + BoxColor : QColor {readOnly}")),
    ("", ("+ __init__(parent : QWidget | None = None)", "+ pixelsPerMetre() : float {query}",
          "+ showSnapshot(snapshot : Snapshot[Any])", "+ paintState(painter : QPainter, state : BouncingBallsState)",
          "+ sizeHint() : QSize {query}")),
    ("événements", ("+ resizeEvent(event : QResizeEvent)",)),
))
TRAFFIC_VIEW = UmlClass("QTrafficView", "application", compartments=(
    ("constantes", ("{static} + BackgroundColor : QColor {readOnly}", "{static} + RoadColor : QColor {readOnly}",
                    "{static} + SpeedColors : tuple[QColor, ...] {readOnly}")),
    ("", ("+ __init__(parent : QWidget | None = None)", "+ paintState(painter : QPainter, state : TrafficState)",
          "+ sizeHint() : QSize {query}")),
))
TRAFFIC_STATE = frozen_data_class("TrafficState", "application")
TRAFFIC = UmlClass("Traffic", "application")
TRAFFIC_WINDOW = UmlClass("QTrafficWindow", "application")
TRAFFIC_VIEW_DERIVED = UmlClass("QTrafficView", "application", compartments=(
    ("", ("+ paintState(painter : QPainter, state : TrafficState)", ELLIPSIS)),))
SLOW_DIAGRAM_VIEW = UmlClass("QSlowDiagramView", "application", compartments=(
    ("", ("+ paintState(painter : QPainter, state : TrafficState)",)),))
MULTI_STATE = frozen_data_class("MultiClockHandState", "application", compartments=(
    ("", ("+ angles : np.ndarray {readOnly}", "+ «property» / arrows : str {readOnly}")),))
MULTI_HAND = UmlClass("MultiClockHand", "application", compartments=(
    ("", ("+ «property» dt : float {readOnly}",)),
    ("", ("+ __init__(count : int = 4)", "+ reset()", "+ step()", "+ frozen_state() : MultiClockHandState {query}",
          "+ set_rate(degrees_per_second : float)")),
))

# ---------------------------------------------------------------- Simulab (chapter 4)

# The base of the panels, its members in three compartments, one per kind of method: abstract, to
# redefine; redefinable, with a default; provided, never redefined (@final in the code, which the
# diagrams never show as a stereotype).
PANEL_BASE_SIGNALS = ("+ parameterChanged : Signal(str, str)", "+ messageRequested : Signal(str)")
PANEL_BASE_INIT = "+ __init__(simulation : Sim, parent : QWidget | None = None)"
PANEL_BASE_IDENTITY = (
    "{abstract} + shortTitle() : str {query}",
    "{abstract} + longTitle() : str {query}",
    "{abstract} + summary() : str {query}",
    "{abstract} + description() : str {query}",
)
PANEL_BASE_SETTINGS = (
    "{abstract} + view() : QSimulationView[Any] | None {query}",
    "{abstract} + updateSettings(runState : QSimulationEngine.RunState)",
)
PANEL_BASE_EXPORTS = (
    "{abstract} + exportStateTable(state : Any) : dict[str, np.ndarray] | None {query}",
    "{abstract} + exportPlotTables() : dict[str, dict[str, np.ndarray]] | None {query}",
    "{abstract} + exportImages() : dict[str, QImage] | None {query}",
    "{abstract} + exportParameters() : dict[str, object] | None {query}",
    "{abstract} + importParameters(values : dict[str, object])",
)
PANEL_BASE_REDEFINABLE = ("+ icon() : QIcon | None {query}", "+ exportedFilePrefix() : str {query}")
PANEL_BASE_PROVIDED = ("+ engine() : QSimulationEngine[Sim] {query}", "+ checkSimulation() : list[str] {query}",
                       "+ shutdown()")


def panel_base(*compartments: tuple[str, tuple[str, ...]]) -> UmlClass:
    """La base des panneaux de Simulab, réduite aux compartiments donnés."""
    return UmlClass("QSimulationPanel", "simulab", template="Sim : Simulation[Any]", abstract=True,
                    compartments=compartments)


PANEL_BASE = panel_base(
    ("signaux", PANEL_BASE_SIGNALS),
    ("", (PANEL_BASE_INIT,)),
    ("abstraites", PANEL_BASE_IDENTITY + PANEL_BASE_SETTINGS + PANEL_BASE_EXPORTS),
    ("redéfinissables", PANEL_BASE_REDEFINABLE),
    ("fournies", PANEL_BASE_PROVIDED),
)
PANEL_CHECK_UTILITY = UmlClass(
    "panel_check", "simulab", stereotype="utility",
    compartments=(("", ("{static} + check_panel(panel : QSimulationPanel[Any], "
                        "changes : dict[str, object] | None = None) : list[str]",)),),
)


def simulab_window(*compartments: tuple[str, tuple[str, ...]]) -> UmlClass:
    """La fenêtre de Simulab, réduite aux compartiments donnés."""
    return UmlClass("QSimulabWindow", "simulab", compartments=compartments)


SIMULAB_PANELS = (
    "+ __init__(parent : QWidget | None = None)",
    "+ addSimulationPanel(panel : QSimulationPanel[Any])",
    "+ panels() : list[QSimulationPanel[Any]] {query}",
    "+ currentPanel() : QSimulationPanel[Any] | None {query}",
    "+ setCurrentPanel(panel : QSimulationPanel[Any])",
)
SIMULAB_CONTROL = "+ controlPanel() : QSimulationControlPanel {query}"
SIMULAB_EXPORTS = ("+ exportDirectory() : Path {query}", "+ setExportDirectory(directory : Path | str)")
SIMULAB_SETTINGS = ("+ restoreSettings() : bool", "+ saveSettings()")
# The window as the chapter presents it (4.1 to 4.3): what a program uses. The rest of its interface
# (the actions of its menus, the display of the control panel, its dialogs) is left to the documentation,
# behind the ellipsis.
SIMULAB_WINDOW = simulab_window(
    ("panneaux", SIMULAB_PANELS),
    ("panneau de commande", (SIMULAB_CONTROL,)),
    ("exportations et configuration", SIMULAB_EXPORTS + SIMULAB_SETTINGS),
    ("événements", ("+ closeEvent(event : QCloseEvent)",)),
    ("", (ELLIPSIS,)),
)
# The commands of the menus, nested in the window (the map of the library, T-317).
SIMULAB_COMMAND = enumeration_class("Command", (
    "ExportState = 0", "ExportImages = 1", "ImportParameters = 2", "ExportParameters = 3",
    "OpenExportDirectory = 4", "Quit = 5", "CopyImage = 6", "RestoreDefaultParameters = 7", "TogglePause = 8",
    "Step = 9", "Reset = 10", "CheckSimulation = 11", "NextSimulation = 12", "PreviousSimulation = 13",
    "PanelDetails = 14", "KeyboardShortcuts = 15", "About = 16", "ExportPlotData = 17",
), "simulab")
# The test case of a panel (simulation/widgets/panel_test_case.py, T-315), a unittest.TestCase.
TEST_CASE = external_class("TestCase", "unittest")
PANEL_TEST_CASE_SET_UP = ("{static} + setUpClass()", "+ setUp()", "+ tearDown()")
PANEL_TEST_CASE_TRACK = "+ track[P : QSimulationPanel[Any]](panel : P) : P"
PANEL_TEST_CASE_WAIT = "+ wait_until(condition : Callable[[], bool], timeout_ms : int = 5000) : bool"
PANEL_TEST_CASE_ASSERT = ("+ assert_follows_contract(panel : QSimulationPanel[Any], "
                          "changes : dict[str, object] | None = None)")


def panel_test_case(*members: str) -> UmlClass:
    """La base des tests d'un panneau, réduite aux membres donnés."""
    return UmlClass("PanelTestCase", "simulab", compartments=(("", members),))


PANEL_TEST_CASE = panel_test_case(*PANEL_TEST_CASE_SET_UP, PANEL_TEST_CASE_TRACK, PANEL_TEST_CASE_WAIT,
                                  PANEL_TEST_CASE_ASSERT)

# The two panels of the guide (topic_4_2_minimal_panel.py, topic_4_3_complete_panel.py): the code of
# the example, in grey. Their redefinitions in a compartment of their own.
_MINIMAL_REDEFINED = (
    "+ shortTitle() : str {query}", "+ longTitle() : str {query}", "+ summary() : str {query}",
    "+ description() : str {query}", "+ view() : QBouncingBallsView {query}",
    "+ updateSettings(runState : QSimulationEngine.RunState)",
    "+ exportStateTable(state : Any) : dict[str, np.ndarray] | None {query}",
    "+ exportPlotTables() : dict[str, dict[str, np.ndarray]] | None {query}",
    "+ exportImages() : dict[str, QImage] | None {query}",
    "+ exportParameters() : dict[str, object] | None {query}",
    "+ importParameters(values : dict[str, object])",
)
MINIMAL_PANEL = UmlClass("QMinimalBallsPanel", "application", compartments=(
    ("", ("+ __init__(parent : QWidget | None = None)", "+ ballCount() : int {query}",
          "+ setBallCount(count : int)", "- __applyBallCount(count : int)")),
    ("redéfinitions", _MINIMAL_REDEFINED),
))
COMPLETE_PANEL = UmlClass("QCompleteBallsPanel", "application", compartments=(
    ("", ("+ __init__(parent : QWidget | None = None)", "- __recordEnergy(snapshot : Snapshot[Any])",
          "- __clearEnergy()")),
    # Its exports announce their type without None: the complete panel always returns a value.
    ("redéfinitions", ("+ shortTitle() : str {query}", "+ exportedFilePrefix() : str {query}",
                       "+ exportStateTable(state : Any) : dict[str, np.ndarray] {query}",
                       "+ exportPlotTables() : dict[str, dict[str, np.ndarray]] {query}",
                       "+ exportImages() : dict[str, QImage] {query}",
                       "+ exportParameters() : dict[str, object] {query}",
                       "+ importParameters(values : dict[str, object])")),
))

# The tests of the two panels of the guide (4.2, 4.3): the code of the example, in grey.
MINIMAL_PANEL_TESTS = UmlClass("MinimalBallsPanelTests", "application", compartments=(
    ("", ("+ test_follows_the_contract()",)),))
_COMPLETE_PANEL_TESTS_SET_UP = ("+ setUp()", "+ test_follows_the_contract()")
COMPLETE_PANEL_TESTS = UmlClass("CompleteBallsPanelTests", "application", compartments=(
    ("", ("+ panel : QCompleteBallsPanel",)),
    ("", _COMPLETE_PANEL_TESTS_SET_UP + ("+ energy_point_count() : int {query}",
                                         "+ test_energy_table_grows_then_clears()")),))

# Between the base of a panel and a panel derived from it: room for the binding of its type parameter.
_BINDING_GAP = 60.0

# ---------------------------------------------------------------- the diagrams


# The frames of the synthesis of chapter 1, as the paths of the imports (explainer, T-208).
LIBRARY_PACKAGE = "edustem.pyside6.simulation"


def _library(subpackage: str, *modules: tuple[str, tuple[str, ...]]) -> UmlPackage:
    """Le cadre d'un sous-paquet de la bibliothèque, ``core``, ``widgets`` ou ``examples``, et ceux de ses modules."""
    return UmlPackage(subpackage, packages=tuple(UmlPackage(module, classes) for module, classes in modules))


# Between the row of a base, outside the frames, and the row of its derived class, framed three deep:
# the three tabs, then the room of the arrow of the inheritance.
_BASE_GAP = frames_gap(0, 3, 22.0)

# The map of chapter 1: its blocks, each under a short title, and the gaps after its rows.
_MAP_BLOCKS = ((0, "Classes fondamentales"), (2, "Énumérations imbriquées"), (3, "Fonctions utilitaires"))
_MAP_ROW_GAPS = (16.0, 26.0, 26.0, 26.0)
# The gap between the columns of the map of the library, narrower than on another map: with the column
# of Simulab, it keeps to SYNTHESIS_MAX_WIDTH (T-317). The explainer draws its map with the same gap.
_LIBRARY_MAP_COLUMN_GAP = 16.0
# Its blocks and its gaps: two more rows of fundamental classes, the base of the test case of a panel
# and the test case, before the nested enumerations (T-317).
_LIBRARY_MAP_BLOCKS = ((0, "Classes fondamentales"), (4, "Énumérations imbriquées"), (5, "Fonctions utilitaires"))
_LIBRARY_MAP_ROW_GAPS = (16.0, 26.0, 16.0, 26.0, 26.0, 26.0)

# The first column of the panel: wide enough for the line of QWidget to pass clear of the tab of the
# frame edustem.pyside6.simulation, narrow enough for the view to stand over the panel.
_PANEL_BASE_COLUMN = 320.0


def _map_cell(cell: UmlClass | tuple[UmlClass, ...] | None) -> UmlClass | tuple[UmlClass, ...] | None:
    """Une cellule de la carte : ses classes réduites à leur en-tête."""
    if cell is None:
        return None
    if isinstance(cell, tuple):
        return tuple(name_only(uml_class) for uml_class in cell)
    return name_only(cell)


# Between two boxes of a step, one under the other: room for the label of their relation, in the
# middle, and below it the multiplicity and the role of its end.
_LABELLED_ROW_GAP = 90.0

# The engine keeps the last snapshot it delivers (lastSnapshot()): an association, not a dependency.
_KEEPS_LAST_SNAPSHOT = UmlEdge("assoc", "QSimulationEngine", "Snapshot", "livre", target_multiplicity="0..1",
                               role="- lastSnapshot")


def _example_diagram(name: str, simulation: UmlClass, view: UmlClass, window: UmlClass, state: UmlClass) -> UmlDiagram:
    """Les classes d'un exemple et leurs relations, réduites à leur nom, comme le code les construit.

    La fenêtre possède la vue, le moteur et le panneau : elle les crée et
    les garde dans ses attributs privés. Le moteur possède la simulation,
    par son worker. Le panneau garde le moteur et la vue qu'on lui passe ;
    la fenêtre lit l'état figé de chaque instantané. La fenêtre est au
    centre, sous sa base : la vue à sa gauche, le moteur à sa droite, le
    panneau en dessous, l'état figé en haut à gauche. Ainsi, aucun trait
    n'en croise un autre. Les boîtes d'une colonne ont la même largeur : le
    trait de l'héritage de la simulation passe sur sa gauche, et son
    étiquette tient dans la dernière colonne.
    """
    window_name, view_name, simulation_name = window.name, view.name, simulation.name
    binding = f"S = {state.name}"
    return UmlDiagram(name, (
        (state, QMAIN_WINDOW, name_only(SIMULATION)),
        (name_only(VIEW), None, simulation),
        (view, window, name_only(ENGINE)),
        (None, name_only(PANEL), None),
    ), (UmlEdge("inherit", simulation_name, "Simulation", binding, source_at=0.12, target_at=0.12),
        UmlEdge("inherit", view_name, "QSimulationView", binding),
        UmlEdge("inherit", window_name, "QMainWindow"),
        UmlEdge("compose", window_name, view_name, source_multiplicity="1", target_multiplicity="1", role="- view"),
        UmlEdge("compose", window_name, "QSimulationEngine", source_multiplicity="1", target_multiplicity="1",
                role="- engine"),
        UmlEdge("compose", window_name, "QSimulationControlPanel", source_multiplicity="1", target_multiplicity="1",
                role="- panel"),
        UmlEdge("compose", "QSimulationEngine", simulation_name, "exécute", source_multiplicity="1",
                target_multiplicity="1"),
        UmlEdge("assoc", "QSimulationControlPanel", "QSimulationEngine", target_multiplicity="0..1", role="- engine",
                source_at=0.85),
        # No label: beside its first segment, it would cross the composition of the panel. The text says it.
        UmlEdge("assoc", "QSimulationControlPanel", view_name, target_multiplicity="0..1", role="- view",
                source_at=0.15),
        UmlEdge("depend", window_name, state.name, "lit", source_at=0.15)),
        # Under the simulation, room for its two multiplicities; under the window, for those of the panel,
        # clear of the lane of its two associations.
        grid=True, uniform=True, column_gap=96.0, row_gaps=(None, 80.0, 100.0))


def _diagrams() -> dict[str, UmlDiagram]:
    """Tous les diagrammes du guide, par nom."""
    diagrams = [
        # 1.1, 2.1, 3.1: the contract.
        UmlDiagram("contract", ((ABC_CLASS,), (SIMULATION,)), (UmlEdge("inherit", "Simulation", "ABC"),)),
        # 1.1: the two functions of the contract.
        UmlDiagram("frozen-copy", ((CONTRACT_UTILITY,),)),
        UmlDiagram("check-simulation", ((CHECK_UTILITY,),)),
        # 1.2: the engine, one part at a time.
        UmlDiagram("engine-construction", (
            (QOBJECT,),
            (engine(("construction et état de marche", ENGINE_CONSTRUCTION[:1] + (ENGINE_CONSTRUCTION[1],
                                                                        ENGINE_CONSTRUCTION[3],
                                                                        ENGINE_CONSTRUCTION[4], ELLIPSIS))),),
        ), (UmlEdge("inherit", "QSimulationEngine", "QObject"),)),
        UmlDiagram("engine-snapshots", (
            (engine(("signaux", (ENGINE_SIGNALS[0], ELLIPSIS)),
                    ("construction et état de marche", ("+ lastSnapshot() : Snapshot[Any] | None {query}", ELLIPSIS))),),
            (SNAPSHOT_USED,),
        ), (_KEEPS_LAST_SNAPSHOT,), grid=True, row_gaps=(_LABELLED_ROW_GAP,)),
        UmlDiagram("engine-states", (
            (engine(("signaux", (ENGINE_SIGNALS[1], ELLIPSIS)),
                    ("construction et état de marche", ("+ runState() : RunState {query}", ELLIPSIS))),),
            (RUN_STATE,),
        ), (UmlEdge("nest", "RunState", "QSimulationEngine"),)),
        UmlDiagram("engine-commands", (
            (engine(("signaux", (ENGINE_SIGNALS[2], ELLIPSIS)),
                    ("commandes", ENGINE_COMMANDS[:5] + (ENGINE_COMMANDS[6], ELLIPSIS))),),
        )),
        UmlDiagram("engine-rhythms", (
            (engine(("constantes", ENGINE_CONSTANTS),
                    ("réglages", ENGINE_SETTINGS[:6] + (ELLIPSIS,))),),
        )),
        UmlDiagram("engine-modify", (
            (engine(("commandes", (ENGINE_COMMANDS[5], ELLIPSIS))),),
        )),
        # 3.6: the errors; 3.7: the shutdown.
        UmlDiagram("engine-errors", (
            (engine(("signaux", (ENGINE_SIGNALS[1], ENGINE_SIGNALS[2], ELLIPSIS)),
                    ("construction et état de marche", (ENGINE_CONSTRUCTION[1], ENGINE_CONSTRUCTION[2], ELLIPSIS))),),
            (RUN_STATE,),
        ), (UmlEdge("nest", "RunState", "QSimulationEngine"),)),
        UmlDiagram("engine-shutdown", (
            (engine(("signaux", (ENGINE_SIGNALS[4], ELLIPSIS)),
                    ("construction et état de marche", (ENGINE_CONSTRUCTION[0], ENGINE_CONSTRUCTION[4], ENGINE_CONSTRUCTION[5],
                                              ELLIPSIS)),
                    ("commandes", (ENGINE_COMMANDS[6], ELLIPSIS))),),
        )),
        # 3.4: the delivery policy.
        UmlDiagram("engine-delivery-policy", (
            (engine(("réglages", (ENGINE_SETTINGS[6], ENGINE_SETTINGS[7], ELLIPSIS))),),
            (DELIVERY_POLICY,),
        ), (UmlEdge("nest", "DeliveryPolicy", "QSimulationEngine"),)),
        # 1.3: the panel, one part per step.
        UmlDiagram("panel", (
            (QWIDGET,),
            (panel(("construction et moteur", PANEL_CONSTRUCTION[:4] + (ELLIPSIS,))),),
        ), (UmlEdge("inherit", "QSimulationControlPanel", "QWidget"),)),
        UmlDiagram("panel-detail", (
            (panel(("réglages du panneau", PANEL_SETTINGS[:4] + (ELLIPSIS,))),),
            (BLOCK, DETAIL),
        ), (UmlEdge("nest", "Block", "QSimulationControlPanel"),
            UmlEdge("nest", "Detail", "QSimulationControlPanel"))),
        UmlDiagram("panel-settings", (
            (panel(("réglages du panneau", PANEL_SETTINGS[4:6] + (ELLIPSIS,))),),
            (SETTING,),
        ), (UmlEdge("nest", "Setting", "QSimulationControlPanel"),)),
        UmlDiagram("panel-layout", (
            (panel(("réglages du panneau", PANEL_SETTINGS[8:14] + (ELLIPSIS,))),),
            (COMPACT_GROUP,),
        ), (UmlEdge("nest", "CompactGroup", "QSimulationControlPanel"),)),
        # 2.2: the base of the views, then the view of the balls, derived from it.
        UmlDiagram("view-base", ((QWIDGET,), (QABSTRACT_WIDGET,), (VIEW_BASE,)), (
            UmlEdge("inherit", "QAbstractWidget", "QWidget"),
            UmlEdge("inherit", "QSimulationView", "QAbstractWidget"))),
        UmlDiagram("view-balls", ((VIEW_DERIVED,), (BALLS_VIEW,)), (
            UmlEdge("inherit", "QBouncingBallsView", "QSimulationView", "S = BouncingBallsState"),)),
        # 3.1: the view of the traffic, derived from the base.
        UmlDiagram("view-traffic", ((VIEW_DERIVED_INIT,), (TRAFFIC_VIEW,)), (
            UmlEdge("inherit", "QTrafficView", "QSimulationView", "S = TrafficState"),)),
        # 3.5: the measures of a snapshot and of the delivery; the slow view, derived from the view of the example.
        UmlDiagram("snapshot-measures", (
            (engine(("mesures", ENGINE_MEASURES)),),
            (SNAPSHOT_MEASURES,),
        ), (_KEEPS_LAST_SNAPSHOT,), grid=True, row_gaps=(_LABELLED_ROW_GAP,)),
        UmlDiagram("view-slow", ((VIEW_DERIVED,), (TRAFFIC_VIEW_DERIVED,), (SLOW_DIAGRAM_VIEW,)), (
            UmlEdge("inherit", "QTrafficView", "QSimulationView", "S = TrafficState"),
            UmlEdge("inherit", "QSlowDiagramView", "QTrafficView"))),
        # 2.3: the panel counts the frames of a view; the period of a rate.
        UmlDiagram("panel-view", (
            (panel(("construction, moteur et vue", PANEL_CONSTRUCTION[4:6] + (ELLIPSIS,)),
                   ("réception des signaux du moteur et de la vue", (PANEL_RECEPTION[4], ELLIPSIS))),),
            (VIEW_FRAMES,),
        ), (UmlEdge("assoc", "QSimulationControlPanel", "QSimulationView", "compte les images de",
                    target_multiplicity="0..1", role="- view"),), grid=True,
            row_gaps=(_LABELLED_ROW_GAP,)),
        UmlDiagram("period-for-rate", ((PERIOD_UTILITY,),)),
        # The synthesis of chapter 2: a map of the elements the chapter uses, with the legend, then
        # the classes of the example and their relations, reduced to their names. The map is a single
        # row of three stacks, one column each: the contract and the engine, the two widgets, the
        # example. The synthesis relies on these columns and on the colours: its text gives them (T-272).
        UmlDiagram("synthesis-chapter2-overview", (
            tuple(tuple(name_only(c) for c in column) for column in (
                (SIMULATION, SNAPSHOT, CHECK_UTILITY, ENGINE, PERIOD_UTILITY),
                (VIEW, PANEL),
                (BOUNCING_BALLS, BOUNCING_BALLS_STATE, BALLS_VIEW, BALLS_WINDOW),
            )),
        ), legend=True, uniform=True, layout_text=True),
        _example_diagram("synthesis-chapter2-example", BOUNCING_BALLS, name_only(BALLS_VIEW), BALLS_WINDOW,
                         BOUNCING_BALLS_STATE),
        # The synthesis of chapter 3: the classes of the traffic example, laid out as those of the balls.
        _example_diagram("synthesis-chapter3-example", TRAFFIC, name_only(TRAFFIC_VIEW), TRAFFIC_WINDOW, TRAFFIC_STATE),
        # The synthesis of chapter 1: a map of every element the chapter covers, with the legend
        # of the colours, then every class in full, in three diagrams.
        # The map, as the one of the explainer (T-208): one column per part, in blocks from top to
        # bottom. The fundamental classes, each under the class of Qt or Python it derives from;
        # Snapshot, a frozen data class, derives from none. The nested enumerations, each under the
        # class that declares it. The functions of a module, one box «utility» per module. The guide
        # adds a last block, the classes of its example. No relation: the diagrams that follow draw them.
        # The synthesis relies on this layout and on the colours: its text gives them (T-243).
        UmlDiagram("synthesis-overview", tuple(tuple(_map_cell(cell) for cell in row) for row in (
            (ABC_CLASS, None, QOBJECT, QWIDGET),
            (SIMULATION, SNAPSHOT, ENGINE, PANEL),
            (None, None, RUN_STATE, (BLOCK, DETAIL, SETTING, COMPACT_GROUP, ZONE_STYLE)),
            ((CONTRACT_UTILITY, CHECK_UTILITY), None, None, None),
            (CLOCK_HAND, CLOCK_HAND_STATE, MULTI_HAND, MULTI_STATE),
        )), legend=True, uniform=True, grid=True, compact=True, row_gaps=_MAP_ROW_GAPS,
            blocks=_MAP_BLOCKS + ((4, "Classes de l'exemple"),), layout_text=True),
        # The map of the library alone, for the documentation: the map of the explainer, class for
        # class, with the view, Simulab and every member of the library the chapter leaves for later.
        # Its page names its columns and its parts: its text gives them, with the colours (T-272).
        # Simulab has the last column, on the right (T-317). To keep to the width, the snapshot shares
        # the column of the contract, under Simulation: both are declared in core/simulation_contract.py,
        # and the explainer details them in one section. The base of the panels stands under the window
        # of Simulab; its own base, QAbstractWidget, is the one of the view. The test case of a panel,
        # under its base TestCase, takes two more rows of the fundamental classes, in this column only.
        UmlDiagram("synthesis-library-overview", tuple(tuple(_map_cell(cell) for cell in row) for row in (
            (ABC_CLASS, QOBJECT, QWIDGET, QABSTRACT_WIDGET, QMAIN_WINDOW),
            ((SIMULATION, SNAPSHOT), ENGINE, PANEL, VIEW, (SIMULAB_WINDOW, PANEL_BASE)),
            (None, None, None, None, TEST_CASE),
            (None, None, None, None, PANEL_TEST_CASE),
            (None, (RUN_STATE, DELIVERY_POLICY),
             (BLOCK, DETAIL, SETTING, COMPACT_GROUP, SPEED_EDITOR, COLOR_ROLE, ZONE_STYLE), None, SIMULAB_COMMAND),
            ((CONTRACT_UTILITY, CHECK_UTILITY), PERIOD_UTILITY, None, None, PANEL_CHECK_UTILITY),
        )), legend=True, uniform=True, grid=True, compact=True, column_gap=_LIBRARY_MAP_COLUMN_GAP,
            row_gaps=_LIBRARY_MAP_ROW_GAPS, blocks=_LIBRARY_MAP_BLOCKS, layout_text=True),
        # The contract: core/simulation_contract.py holds Simulation, Snapshot and frozen_copy();
        # core/simulation_check.py, check_simulation(), in a frame of its own; the example, in
        # examples/clock_hand/clock_hand.py. The box «utility» of simulation_contract lies under
        # Snapshot, not under Simulation as in the explainer: the column of Simulation stays free for
        # the inheritance of the two simulations of the example, which meet in one line.
        UmlDiagram("synthesis-contract", (
            (ABC_CLASS, None),
            (SIMULATION, (SNAPSHOT, CONTRACT_UTILITY)),
            (None, CHECK_UTILITY),
            (CLOCK_HAND, MULTI_HAND),
            (CLOCK_HAND_STATE, MULTI_STATE),
        ), (UmlEdge("inherit", "Simulation", "ABC"),
            UmlEdge("inherit", "ClockHand", "Simulation", "S = ClockHandState"),
            UmlEdge("inherit", "MultiClockHand", "Simulation", "S = MultiClockHandState"),
            UmlEdge("depend", "ClockHand", "ClockHandState"),
            UmlEdge("depend", "MultiClockHand", "MultiClockHandState")),
            grid=True, row_gaps=(_BASE_GAP, frames_gap(1, 1, 12.0), frames_gap(2, 3, 30.0)),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(
                _library("core", ("simulation_contract", ("Simulation", "Snapshot", "simulation_contract")),
                         ("simulation_check", ("simulation_check",))),
                UmlPackage("examples", packages=(_library("clock_hand", ("clock_hand", (
                    "ClockHand", "MultiClockHand", "ClockHandState", "MultiClockHandState"))),)),
            )),)),
        # The engine: core/q_simulation_engine.py holds the engine, its two nested enumerations
        # and periodForRate().
        UmlDiagram("synthesis-engine", (
            (QOBJECT, None),
            (ENGINE, (RUN_STATE, DELIVERY_POLICY, PERIOD_UTILITY)),
        ), (UmlEdge("inherit", "QSimulationEngine", "QObject"),
            UmlEdge("nest", "RunState", "QSimulationEngine"),
            UmlEdge("nest", "DeliveryPolicy", "QSimulationEngine")),
            grid=True, column_gap=28.0, row_gaps=(_BASE_GAP,),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(_library("core", ("q_simulation_engine", (
                "QSimulationEngine", "RunState", "DeliveryPolicy", "q_simulation_engine"))),)),)),
        # The panel and the view: widgets/q_simulation_view.py above, widgets/q_simulation_control_panel.py
        # below, each class under its base (QAbstractWidget, of edustem, for the view). The view
        # stands over the right part of the panel, so that the diagram keeps to its width; the first
        # column keeps the line of QWidget clear of the tabs of the frames.
        UmlDiagram("synthesis-panel", (
            (QWIDGET, QABSTRACT_WIDGET, SPAN),
            (None, VIEW, SPAN),
            (PANEL, SPAN, (BLOCK, DETAIL, SETTING, COMPACT_GROUP, SPEED_EDITOR, COLOR_ROLE, ZONE_STYLE)),
        ), (UmlEdge("inherit", "QSimulationControlPanel", "QWidget"),
            UmlEdge("inherit", "QAbstractWidget", "QWidget"),
            UmlEdge("inherit", "QSimulationView", "QAbstractWidget"),
            UmlEdge("assoc", "QSimulationControlPanel", "QSimulationView", target_multiplicity="0..1", role="- view"),
            *(UmlEdge("nest", nested, "QSimulationControlPanel")
              for nested in ("Block", "Detail", "Setting", "CompactGroup", "SpeedEditor", "ColorRole",
                             "ZoneStyle"))),
            grid=True, column_widths=(_PANEL_BASE_COLUMN,), row_gaps=(_BASE_GAP, frames_gap(1, 1, 24.0)),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(_library(
                "widgets", ("q_simulation_view", ("QSimulationView",)),
                ("q_simulation_control_panel", ("QSimulationControlPanel", "Block", "Detail", "Setting",
                                                "CompactGroup", "SpeedEditor", "ColorRole", "ZoneStyle"))),)),)),
        # 4.1: Simulab, its window and the base of its panels, one part per step.
        UmlDiagram("simulab-window", (
            (QMAIN_WINDOW,),
            (simulab_window(("panneaux", SIMULAB_PANELS), ("panneau de commande", (SIMULAB_CONTROL, ELLIPSIS))),),
        ), (UmlEdge("inherit", "QSimulabWindow", "QMainWindow"),)),
        UmlDiagram("simulab-panel", ((QABSTRACT_WIDGET,), (PANEL_BASE,)), (
            UmlEdge("inherit", "QSimulationPanel", "QAbstractWidget"),)),
        UmlDiagram("simulab-panels", (
            (simulab_window(("panneaux", SIMULAB_PANELS[1:4] + (ELLIPSIS,))),),
            (name_only(PANEL_BASE),),
        ), (UmlEdge("compose", "QSimulabWindow", "QSimulationPanel", "un onglet par panneau", source_multiplicity="1",
                    target_multiplicity="0..*"),), grid=True, row_gaps=(_LABELLED_ROW_GAP,)),
        UmlDiagram("simulab-panel-identity", (
            (panel_base(("abstraites", PANEL_BASE_IDENTITY + (ELLIPSIS,)),
                        ("redéfinissables", (PANEL_BASE_REDEFINABLE[0], ELLIPSIS))),),
        )),
        UmlDiagram("simulab-panel-engine", (
            (panel_base(("", (PANEL_BASE_INIT,)), ("fournies", PANEL_BASE_PROVIDED), ("", (ELLIPSIS,))),),
            (name_only(ENGINE),),
        ), (UmlEdge("compose", "QSimulationPanel", "QSimulationEngine", source_multiplicity="1",
                    target_multiplicity="1", role="- engine"),), grid=True, row_gaps=(_LABELLED_ROW_GAP,)),
        UmlDiagram("simulab-panel-settings", (
            (panel_base(("abstraites", PANEL_BASE_SETTINGS + (ELLIPSIS,))),),
        )),
        UmlDiagram("simulab-panel-exports", (
            (panel_base(("abstraites", PANEL_BASE_EXPORTS + (ELLIPSIS,)),
                        ("redéfinissables", (PANEL_BASE_REDEFINABLE[1], ELLIPSIS))),),
        )),
        UmlDiagram("simulab-panel-signals", (
            (panel_base(("signaux", PANEL_BASE_SIGNALS), ("", (ELLIPSIS,))),),
        )),
        # 4.2: the minimal panel of the balls, derived from the base; the check of a panel.
        UmlDiagram("minimal-panel", ((name_only(PANEL_BASE),), (MINIMAL_PANEL,)), (
            UmlEdge("inherit", "QMinimalBallsPanel", "QSimulationPanel", "Sim = BouncingBalls"),),
            grid=True, row_gaps=(_BINDING_GAP,)),
        UmlDiagram("check-panel", ((PANEL_CHECK_UTILITY,),)),
        # 4.2: the test case of a panel, under its base of Python, the panels it keeps, and the test of the
        # minimal panel. wait_until(), presented in 4.3, behind the ellipsis.
        UmlDiagram("panel-test-case", (
            (TEST_CASE,),
            (panel_test_case(*PANEL_TEST_CASE_SET_UP, PANEL_TEST_CASE_TRACK, PANEL_TEST_CASE_ASSERT, ELLIPSIS),),
            (MINIMAL_PANEL_TESTS, name_only(PANEL_BASE)),
        ), (UmlEdge("inherit", "PanelTestCase", "TestCase"),
            UmlEdge("inherit", "MinimalBallsPanelTests", "PanelTestCase", target_at=0.317),
            UmlEdge("assoc", "PanelTestCase", "QSimulationPanel", target_multiplicity="0..*", role="- panels",
                    source_at=0.757))),
        # 4.3: the complete panel, derived from the minimal one; what it reads of the engine and of the view.
        UmlDiagram("complete-panel", ((name_only(PANEL_BASE),), (name_only(MINIMAL_PANEL),), (COMPLETE_PANEL,)), (
            UmlEdge("inherit", "QMinimalBallsPanel", "QSimulationPanel", "Sim = BouncingBalls"),
            UmlEdge("inherit", "QCompleteBallsPanel", "QMinimalBallsPanel")),
            grid=True, row_gaps=(_BINDING_GAP, None)),
        UmlDiagram("engine-reset", (
            (engine(("signaux", (ENGINE_SIGNALS[0], ENGINE_SIGNALS[2], ELLIPSIS))),),
        )),
        # 4.3: the tests of the complete panel, in two steps: setUp() and the contract, then wait_until().
        UmlDiagram("complete-panel-set-up", (
            (panel_test_case("+ setUp()", PANEL_TEST_CASE_TRACK, PANEL_TEST_CASE_ASSERT, ELLIPSIS),),
            (UmlClass("CompleteBallsPanelTests", "application", compartments=(
                ("", ("+ panel : QCompleteBallsPanel",)), ("", _COMPLETE_PANEL_TESTS_SET_UP + (ELLIPSIS,)))),),
        ), (UmlEdge("inherit", "CompleteBallsPanelTests", "PanelTestCase"),)),
        UmlDiagram("complete-panel-tests", (
            (panel_test_case("+ setUp()", PANEL_TEST_CASE_TRACK, PANEL_TEST_CASE_WAIT, PANEL_TEST_CASE_ASSERT,
                             ELLIPSIS),),
            (COMPLETE_PANEL_TESTS,),
        ), (UmlEdge("inherit", "CompleteBallsPanelTests", "PanelTestCase"),)),
        UmlDiagram("view-render-image", (
            (UmlClass("QSimulationView", "view", template="S", abstract=True, compartments=(
                ("", ("+ renderImage(size : QSize | None = None) : QImage", ELLIPSIS)),)),),
        )),
        # The synthesis of chapter 4, in five diagrams: the base of the panels and check_panel(), the window
        # and the test case of a panel, each in the frames of its modules; the relations of Simulab and of
        # the panels of the guide and of the test case of a panel, reduced to their names; the two panels of the
        # guide, with their members.
        UmlDiagram("synthesis-chapter4-panel", ((QABSTRACT_WIDGET,), (PANEL_BASE,), (PANEL_CHECK_UTILITY,)), (
            UmlEdge("inherit", "QSimulationPanel", "QAbstractWidget"),),
            grid=True, row_gaps=(_BASE_GAP, frames_gap(1, 1, 12.0)),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(_library(
                "widgets", ("q_simulation_panel", ("QSimulationPanel",)), ("panel_check", ("panel_check",))),)),)),
        UmlDiagram("synthesis-chapter4-window", ((QMAIN_WINDOW,), (SIMULAB_WINDOW,)), (
            UmlEdge("inherit", "QSimulabWindow", "QMainWindow"),),
            grid=True, row_gaps=(_BASE_GAP,),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(_library(
                "widgets", ("q_simulab_window", ("QSimulabWindow",))),)),)),
        UmlDiagram("synthesis-chapter4-tests", ((TEST_CASE,), (PANEL_TEST_CASE,)), (
            UmlEdge("inherit", "PanelTestCase", "TestCase"),),
            grid=True, row_gaps=(_BASE_GAP,),
            packages=(UmlPackage(LIBRARY_PACKAGE, packages=(_library(
                "widgets", ("panel_test_case", ("PanelTestCase",))),)),)),
        UmlDiagram("synthesis-chapter4-relations", (
            (name_only(PANEL), name_only(SIMULAB_WINDOW), None),
            (name_only(PANEL_TEST_CASE), name_only(PANEL_BASE), name_only(ENGINE)),
            (None, name_only(MINIMAL_PANEL), name_only(BALLS_VIEW)),
            (None, name_only(COMPLETE_PANEL), None),
        ), (UmlEdge("compose", "QSimulabWindow", "QSimulationControlPanel", source_multiplicity="1",
                    target_multiplicity="1", role="- control"),
            UmlEdge("compose", "QSimulabWindow", "QSimulationPanel", "un onglet par panneau", source_multiplicity="1",
                    target_multiplicity="0..*"),
            UmlEdge("compose", "QSimulationPanel", "QSimulationEngine", source_multiplicity="1",
                    target_multiplicity="1", role="- engine"),
            UmlEdge("assoc", "PanelTestCase", "QSimulationPanel", target_multiplicity="0..*", role="- panels"),
            UmlEdge("inherit", "QMinimalBallsPanel", "QSimulationPanel", "Sim = BouncingBalls"),
            UmlEdge("compose", "QMinimalBallsPanel", "QBouncingBallsView", source_multiplicity="1",
                    target_multiplicity="1", role="- view"),
            UmlEdge("inherit", "QCompleteBallsPanel", "QMinimalBallsPanel")),
            grid=True, column_gap=96.0, row_gaps=(_LABELLED_ROW_GAP, _BINDING_GAP, None)),
        UmlDiagram("synthesis-chapter4-example", ((name_only(PANEL_BASE),), (MINIMAL_PANEL,), (COMPLETE_PANEL,)), (
            UmlEdge("inherit", "QMinimalBallsPanel", "QSimulationPanel", "Sim = BouncingBalls"),
            UmlEdge("inherit", "QCompleteBallsPanel", "QMinimalBallsPanel")),
            grid=True, row_gaps=(_BINDING_GAP, None)),
    ]
    return {diagram.name: diagram for diagram in diagrams}


DIAGRAMS = _diagrams()

# ---------------------------------------------------------------- text, for the reviewers


def diagram_text(name: str) -> str:
    """Le contenu d'un diagramme en texte : chaque classe, ses membres, puis les relations."""
    diagram = DIAGRAMS[name]
    # The frames go on the first line: the explainer reads the other lines of the copies of new/docs/uml
    # as classes, members, relations or the legend (content.test.js).
    frames = _frames_text(diagram)
    layout = _columns_text(diagram) if diagram.layout_text else ""
    lines = [f"[Diagramme UML : {name}]" + (f" Cadres des modules : {frames}." if frames else "")
             + (f" {layout}" if layout else "")]
    titles = dict(diagram.blocks)
    for index, row in enumerate(diagram.rows):
        if index in titles:
            lines.append(f"[Bloc : {titles[index]}]")
        for column, cell in enumerate(row):
            stack = cell_classes(cell)
            for position, uml_class in enumerate(stack):
                header = uml_class.name + (f"[{uml_class.template}]" if uml_class.template else "")
                if uml_class.properties:
                    header += f" {{{uml_class.properties}}}"
                if uml_class.stereotype:
                    header = f"«{uml_class.stereotype}» {header}"
                if uml_class.abstract:
                    header += " (abstraite)"
                if uml_class.module:
                    header += f" (de {uml_class.module})"
                if diagram.layout_text:
                    header += " : " + _place_text(diagram, index, column, position, len(stack))
                lines.append(header)
                _append_members(lines, uml_class)
    words = {"inherit": "hérite de", "nest": "est imbriquée dans", "depend": "dépend de", "assoc": "est associée à",
             "compose": "possède (composition)", "aggregate": "contient (agrégation)"}
    for edge in diagram.edges:
        details = [edge.label] if edge.label else []
        details += [f"multiplicité {multiplicity} du côté de {name}"
                    for multiplicity, name in ((edge.source_multiplicity, edge.source),
                                               (edge.target_multiplicity, edge.target)) if multiplicity]
        details += [f"rôle {edge.role}"] if edge.role else []
        suffix = f" ({' ; '.join(details)})" if details else ""
        lines.append(f"{edge.source} {words[edge.kind]} {edge.target}{suffix}")
    if diagram.legend:
        lines.append("Légende : " + " ; ".join(f"{COLOR_NAMES[theme]}, {THEMES[theme].label}"
                                              for theme in used_themes(diagram, THEMES)))
    return "\n".join(lines)


def _append_members(lines: list[str], uml_class: UmlClass) -> None:
    """Ajoute à *lines* les membres d'une classe, un par ligne, sous le titre de leur compartiment."""
    for title, members in uml_class.compartments:
        if title:
            lines.append(f"  -- {title} --")
        for member in members:
            text, abstract, static = member_marks(member)
            mark = " (en italique : abstrait)" if abstract else ""
            mark += " (souligné : de classe ou de module)" if static else ""
            lines.append(f"  {text}{mark}")


# The themes that name no part of the library: the code of the example, a class of Qt or Python.
_PARTLESS_THEMES = ("application", EXTERNAL)


def _column_parts(diagram: UmlDiagram, column: int) -> list[str]:
    """Les parties d'une colonne, de haut en bas : les thèmes de la bibliothèque de ses classes.

    Une colonne sans thème de la bibliothèque, dont toutes les classes ont
    un même autre thème (le code de l'exemple), a ce thème pour partie.
    Sinon, elle n'en a aucune.
    """
    themes = [uml_class.theme for row in diagram.rows for uml_class in cell_classes(cell_at(row, column))]
    parts = list(dict.fromkeys(theme for theme in themes if theme not in _PARTLESS_THEMES))
    if not parts and len(set(themes)) == 1 and themes[0] != EXTERNAL:
        parts = themes[:1]
    return parts


def _columns_text(diagram: UmlDiagram) -> str:
    """La disposition d'un diagramme en texte : ses colonnes, de gauche à droite, et les parties de chacune.

    Le diagramme est une grille, ou une seule rangée : une colonne y est
    alors une pile de boîtes. Les rangées d'un autre diagramme sont
    centrées chacune : elles ne forment pas de colonnes.
    """
    if not diagram.grid and len(diagram.rows) > 1:
        raise ValueError(f"{diagram.name}: the layout in words needs a grid or a single row")
    count = max(len(row) for row in diagram.rows)
    columns_parts = [_column_parts(diagram, column) for column in range(count)]
    singles = [parts[0] for parts in columns_parts if len(parts) == 1]
    one_per_part = len(singles) == count and len(set(singles)) == count
    columns: list[str] = []
    for column, parts in enumerate(columns_parts):
        text = f"colonne {column + 1}"
        if len(parts) == 1:
            text += f", {THEMES[parts[0]].label}, en {COLOR_NAMES[parts[0]]}"
        elif parts:
            named = [f"{THEMES[part].label} en {COLOR_NAMES[part]}" for part in parts]
            text += ", " + ", ".join(named[:-1]) + " et " + named[-1]
        columns.append(text)
    stacks = "" if diagram.grid else ", chacune une pile de boîtes, de haut en bas"
    return (f"Disposition : {count} colonnes, de gauche à droite{stacks}"
            + (", une par partie" if one_per_part else "")
            + f" : {' ; '.join(columns)}. Chaque classe est suivie de sa colonne, de sa couleur et de ce qui est "
            "juste au-dessus d'elle dans sa colonne.")


def _place_text(diagram: UmlDiagram, row: int, column: int, position: int, count: int) -> str:
    """La place d'une classe en texte : sa colonne, sa couleur, sa pile, et ce qui est juste au-dessus.

    *position* est son rang dans la pile de sa cellule, à partir de 0 ;
    *count*, le nombre de classes de la pile. Juste au-dessus d'une boîte
    de pile autre que la première, il y a la boîte précédente de la pile.
    """
    stack = cell_classes(diagram.rows[row][column])
    uml_class = stack[position]
    color = COLOR_NAMES[uml_class.theme]
    text = f"colonne {column + 1}, " + (color if uml_class.theme == EXTERNAL else f"en {color}")
    above = cell_classes(cell_at(diagram.rows[row - 1], column)) if row > 0 else ()
    if position > 0:
        relation = f"sous {stack[position - 1].name}"
    elif row == 0:
        relation = "en haut"
    elif above:
        relation = f"sous {above[-1].name}"
    elif any(cell_classes(cell_at(higher, column)) for higher in diagram.rows[:row - 1]):
        relation = "case vide juste au-dessus"
    else:
        relation = "rien au-dessus"
    if count == 1:
        return f"{text}, {relation}"
    rank = "1re" if position == 0 else f"{position + 1}e"
    return f"{text}, {rank} boîte d'une pile de {count}, {relation}"


def _frames_text(diagram: UmlDiagram) -> str:
    """Les cadres d'un diagramme en texte : le chemin de chaque module et ses classes, puis les classes hors cadre."""
    parts: list[str] = []
    framed: set[str] = set()

    def visit(package: UmlPackage, path: tuple[str, ...]) -> None:
        path += (package.name,)
        if package.classes:
            parts.append(" › ".join(path) + " : " + ", ".join(package.classes))
            framed.update(package.classes)
        for inner in package.packages:
            visit(inner, path)

    for package in diagram.packages:
        visit(package, ())
    if not parts:
        return ""
    outside = [uml_class.name for uml_class in diagram_classes(diagram) if uml_class.name not in framed]
    if outside:
        parts.append("hors cadre : " + ", ".join(outside))
    return " ; ".join(parts)


# ---------------------------------------------------------------- files


def diagram_path(name: str, variant: str) -> Path:
    """Le fichier SVG d'un diagramme, dans la variante ``light`` ou ``dark`` : la source de ses PNG."""
    return svg_file(UML_FOLDER, name, variant)


def diagram_png_path(name: str, variant: str, scale: int = 1) -> Path:
    """Un fichier PNG d'un diagramme, dans une variante et à l'échelle *scale* (une clé de `PNG_SCALES`)."""
    return png_file(UML_FOLDER, name, variant, scale)


def diagram_size(name: str) -> tuple[int, int]:
    """La largeur et la hauteur d'un diagramme, en pixels, lues dans son fichier clair."""
    return svg_size(diagram_path(name, "light").read_text(encoding="utf-8"))


def uml_diagram(name: str) -> QStepWalkthrough.Diagram:
    """Le diagramme *name*, tel qu'une étape le montre : ses deux PNG à l'échelle 1, sa taille et son texte."""
    width, height = diagram_size(name)
    return QStepWalkthrough.Diagram(diagram_png_path(name, "light"), diagram_png_path(name, "dark"), width,
                                    height, diagram_text(name))


def write_all() -> list[Path]:
    """Écrit les deux variantes de chaque diagramme dans `UML_FOLDER`, en SVG puis en PNG, et rend les fichiers écrits.

    Les SVG des diagrammes de `DOCS_DIAGRAMS` vont aussi dans
    `DOCS_UML_FOLDER`, pour la documentation générée. Les anciens fichiers
    des deux dossiers qui ne sont pas réécrits sont ensuite effacés : un
    diagramme retiré n'y laisse rien. Un SVG garde les fins de ligne de
    l'ancien fichier du même nom (`write_svg` du cadre) : une régénération
    ne marque ainsi modifiés que les fichiers dont le contenu change.
    """
    UML_FOLDER.mkdir(parents=True, exist_ok=True)
    DOCS_UML_FOLDER.mkdir(parents=True, exist_ok=True)
    old_files = [*UML_FOLDER.glob("*.svg"), *UML_FOLDER.glob("*.png"), *DOCS_UML_FOLDER.glob("*.svg")]
    written: list[Path] = []
    for name, diagram in DIAGRAMS.items():
        files = write_diagram(diagram, UML_FOLDER, THEMES, description=diagram_text(name))
        written += files
        if name in DOCS_DIAGRAMS:
            for path in files:
                if path.suffix == ".svg":
                    docs_path = DOCS_UML_FOLDER / path.name
                    write_svg(docs_path, path.read_text(encoding="utf-8"))
                    written.append(docs_path)
    for old in set(old_files) - set(written):
        old.unlink()
    return written


def main() -> int:
    """Dessine tous les diagrammes, sans affichage."""
    _app = offscreen_application()
    for path in write_all():
        print(path.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
