"""L'UML de la fiche ``q_simulation_panel.md`` : `QSimulationPanel`, sa base, son moteur et `checkPanel`.

Le panneau est une classe abstraite, générique en ``Sim``, la simulation qu'il exécute. Ses
méthodes sont rangées par sorte, un compartiment par sorte : ``abstract`` (abstraites),
``overridable`` (redéfinissables), ``provided`` (fournies). Les fournies sont déclarées
``@final`` dans le code ; le diagramme ne montre aucun stéréotype de décorateur (skill ``uml-diagrams``), le titre du compartiment en tient lieu.

Sa base, `QAbstractWidget`, n'est que nommée, dans le cadre de son module, sous `QWidget`. Le
moteur, `QSimulationEngine`, aussi : le panneau le crée et le garde, une composition. La
fonction `checkPanel`, qui vérifie un panneau dans ses tests, est dans le cadre de son module,
``panel_check``, sous le panneau. L'aide des infobulles d'un panneau, `panelToolTip`, est dans le cadre
de son module, ``panel_tool_tip``, sous elle : `checkPanel` y lit les bornes qu'elle écrit
(`toolTipBounds`).

Le moteur est au-dessus du panneau, à droite, dans la seconde colonne de la grille ; le panneau
et la fonction occupent les deux colonnes. Ainsi, le cadre de la couche ``core`` se ferme avant
que s'ouvre celui de ``widgets`` : aucun ne couvre l'autre, et le diagramme tient dans la largeur
d'une fiche.

Les membres sont recopiés du guide ``simulab`` (``learning_app/simulab/uml_diagrams.py``,
``PANEL_BASE``, ``PANEL_CHECK_UTILITY`` et ``PANEL_TOOL_TIP_UTILITY``), et non importés : un client du cadre UML n'emprunte
rien à un autre (skill ``uml-diagrams``).
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, UmlPackage, external_class, frames_gap, utility_class,
)

SIMULATION_PANEL = UmlClass("QSimulationPanel", "widget", template="Sim : Simulation[Any, Any]", abstract=True,
                            compartments=(
    ("constants", (
        '{static} + ExperimentFormat : str = "simulab-experiment" {readOnly}',
        "{static} + ExperimentVersion : int = 1 {readOnly}",
    )),
    ("signals", (
        "+ parameterChanged : Signal(str, str)",
        "+ messageRequested : Signal(str)",
    )),
    ("construction", (
        "+ __init__(simulation : Sim, parent : QWidget | None = None)",
    )),
    ("abstract", (
        "{abstract} + shortTitle() : str {query}",
        "{abstract} + longTitle() : str {query}",
        "{abstract} + summary() : str {query}",
        "{abstract} + description() : str {query}",
        "{abstract} + view() : QSimulationView[Any] | None {query}",
        "{abstract} + updateSettings(runState : QSimulationEngine.RunState)",
        "{abstract} + exportStateTable(state : Any) : dict[str, np.ndarray] | None {query}",
        "{abstract} + exportPlotTables() : dict[str, dict[str, np.ndarray]] | None {query}",
        "{abstract} + exportImages() : dict[str, QImage] | None {query}",
    )),
    ("overridable", (
        "+ icon() : QIcon | None {query}",
        "+ exportedFilePrefix() : str {query}",
        "+ showParameters(parameters : Any)",
        "+ exportView() : dict[str, object] | None {query}",
        "+ importView(values : dict[str, object])",
    )),
    ("provided", (
        "+ engine() : QSimulationEngine[Sim] {query}",
        "+ checkSimulation() : list[str] {query}",
        "+ shutdown()",
        "+ exportParameters() : dict[str, object] | None {query}",
        "+ importParameters(values : dict[str, object])",
        "+ exportExperiment() : dict[str, object] {query}",
        "+ importExperiment(document : object)",
    )),
))

PANEL_CHECK = utility_class("panel_check", (
    "+ checkPanel(panel : QSimulationPanel[Any], changes : dict[str, object] | None = None, "
    "viewChanges : dict[str, object] | None = None) : list[str]",
), "support")

PANEL_TOOL_TIP = utility_class("panel_tool_tip", (
    "+ panelToolTip(title : str, summary : str, widget : QWidget | None = None, *, "
    "default : float | str | None = None, unit : str = \"\", valueText : Callable[[float], str] | None = None, "
    "choices : bool = False, detail : str = \"\") : str",
    "+ toolTipBounds(widget : QWidget) : tuple[str, str] | None",
), "support")

# The base and the engine, by their names: classes of edustem that come with the panel.
ABSTRACT_WIDGET = UmlClass("QAbstractWidget", "support", abstract=True)
ENGINE = UmlClass("QSimulationEngine", "support", template="Sim : Simulation[Any, Any]")

DIAGRAM = UmlDiagram(
    "q_simulation_panel",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (ABSTRACT_WIDGET, None),
        (None, ENGINE),
        (SIMULATION_PANEL, SPAN),
        (PANEL_CHECK, SPAN),
        (PANEL_TOOL_TIP, SPAN),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QSimulationPanel", "QAbstractWidget"),
        UmlEdge("depend", "panel_check", "QSimulationPanel", "checks"),
        UmlEdge("depend", "panel_check", "panel_tool_tip", "reads"),
        # The panel creates its engine and keeps it, alone: a composition (T-310).
        UmlEdge("compose", "QSimulationPanel", "QSimulationEngine", source_multiplicity="1",
                target_multiplicity="1", role="- engine"),
    ),
    grid=True,
    legend=True,
    # Under QWidget: three tabs open, then the arrow. Under QAbstractWidget: its module and the layer widgets
    # close, the frames simulation, core and the module of the engine open, then the arrow. Under the engine:
    # its module and the layer core close, the layer widgets and the module of the panel open, with the
    # composition and its labels. Under the panel: its module closes, that of panel_check opens, then the arrow.
    # Under panel_check: its module closes, that of panel_tool_tip opens, then the arrow and its label.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(2, 3, 22.0), frames_gap(2, 2, 40.0), frames_gap(1, 1, 22.0),
              frames_gap(1, 1, 22.0)),
    packages=(UmlPackage("edustem.pyside6", packages=(
        UmlPackage("widgets", packages=(
            UmlPackage("q_abstract_widget", ("QAbstractWidget",)),
        )),
        UmlPackage("simulab", packages=(
            UmlPackage("widgets", packages=(
                UmlPackage("q_simulation_panel", ("QSimulationPanel",)),
                UmlPackage("panel_check", ("panel_check",)),
                UmlPackage("panel_tool_tip", ("panel_tool_tip",)),
            )),
            UmlPackage("core", packages=(
                UmlPackage("q_simulation_engine", ("QSimulationEngine",)),
            )),
        )),
    )),),
)

DESCRIPTION = ("QSimulationPanel, classe abstraite et générique en Sim, la simulation qu'elle exécute, hérite de "
               "QAbstractWidget, une classe d'edustem nommée seulement, qui hérite de QWidget. Ses méthodes sont "
               "rangées par sorte : neuf abstraites, que le panneau dérivé redéfinit ; cinq redéfinissables, qui ont "
               "un défaut, dont showParameters et les options d'affichage ; sept fournies, que le panneau appelle "
               "sans les redéfinir, dont les paramètres et le fichier de l'expérience. Deux constantes, "
               "ExperimentFormat et ExperimentVersion, identifient ce fichier. Elle émet parameterChanged et "
               "messageRequested. Le panneau crée et possède son QSimulationEngine, de la couche core. La fonction "
               "checkPanel, du module panel_check, vérifie un panneau dans ses tests. Elle lit les bornes "
               "qu'écrit panelToolTip, du module panel_tool_tip, l'aide des infobulles d'un panneau : "
               "toolTipBounds les rend.")
