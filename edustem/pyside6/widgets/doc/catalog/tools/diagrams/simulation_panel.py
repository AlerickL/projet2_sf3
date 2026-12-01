"""L'UML de la fiche ``q_simulation_panel.md`` : `QSimulationPanel`, sa base, son moteur et `check_panel`.

Le panneau est une classe abstraite, générique en ``Sim``, la simulation qu'il exécute. Ses
méthodes sont rangées par sorte, un compartiment par sorte : abstraites, redéfinissables,
fournies. Les fournies sont déclarées ``@final`` dans le code ; le diagramme ne montre aucun
stéréotype de décorateur (skill ``uml-diagrams``), le titre du compartiment en tient lieu.

Sa base, `QAbstractWidget`, n'est que nommée, dans le cadre de son module, sous `QWidget`. Le
moteur, `QSimulationEngine`, aussi : le panneau le crée et le garde, une composition. La
fonction `check_panel`, qui vérifie un panneau dans ses tests, est dans le cadre de son module,
``panel_check``, sous le panneau.

Le moteur est au-dessus du panneau, à droite, dans la seconde colonne de la grille ; le panneau
et la fonction occupent les deux colonnes. Ainsi, le cadre de la couche ``core`` se ferme avant
que s'ouvre celui de ``widgets`` : aucun ne couvre l'autre, et le diagramme tient dans la largeur
d'une fiche.

Les membres sont recopiés du guide ``simulab`` (``learning_app/simulab/uml_diagrams.py``,
``PANEL_BASE`` et ``PANEL_CHECK_UTILITY``), et non importés : un client du cadre UML n'emprunte
rien à un autre (skill ``uml-diagrams``).
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, UmlPackage, external_class, frames_gap, utility_class,
)

SIMULATION_PANEL = UmlClass("QSimulationPanel", "widget", template="Sim : Simulation[Any]", abstract=True,
                            compartments=(
    ("signaux", (
        "+ parameterChanged : Signal(str, str)",
        "+ messageRequested : Signal(str)",
    )),
    ("construction", (
        "+ __init__(simulation : Sim, parent : QWidget | None = None)",
    )),
    ("abstraites", (
        "{abstract} + shortTitle() : str {query}",
        "{abstract} + longTitle() : str {query}",
        "{abstract} + summary() : str {query}",
        "{abstract} + description() : str {query}",
        "{abstract} + view() : QSimulationView[Any] | None {query}",
        "{abstract} + updateSettings(runState : QSimulationEngine.RunState)",
        "{abstract} + exportStateTable(state : Any) : dict[str, np.ndarray] | None {query}",
        "{abstract} + exportPlotTables() : dict[str, dict[str, np.ndarray]] | None {query}",
        "{abstract} + exportImages() : dict[str, QImage] | None {query}",
        "{abstract} + exportParameters() : dict[str, object] | None {query}",
        "{abstract} + importParameters(values : dict[str, object])",
    )),
    ("redéfinissables", (
        "+ icon() : QIcon | None {query}",
        "+ exportedFilePrefix() : str {query}",
    )),
    ("fournies", (
        "+ engine() : QSimulationEngine[Sim] {query}",
        "+ checkSimulation() : list[str] {query}",
        "+ shutdown()",
    )),
))

PANEL_CHECK = utility_class("panel_check", (
    "+ check_panel(panel : QSimulationPanel[Any], changes : dict[str, object] | None = None) : list[str]",
), "support")

# The base and the engine, by their names: classes of edustem that come with the panel.
ABSTRACT_WIDGET = UmlClass("QAbstractWidget", "support", abstract=True)
ENGINE = UmlClass("QSimulationEngine", "support", template="Sim : Simulation[Any]")

DIAGRAM = UmlDiagram(
    "q_simulation_panel",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (ABSTRACT_WIDGET, None),
        (None, ENGINE),
        (SIMULATION_PANEL, SPAN),
        (PANEL_CHECK, SPAN),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QSimulationPanel", "QAbstractWidget"),
        UmlEdge("depend", "panel_check", "QSimulationPanel", "vérifie"),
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
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(2, 3, 22.0), frames_gap(2, 2, 40.0), frames_gap(1, 1, 22.0)),
    packages=(UmlPackage("edustem.pyside6", packages=(
        UmlPackage("widgets", packages=(
            UmlPackage("q_abstract_widget", ("QAbstractWidget",)),
        )),
        UmlPackage("simulation", packages=(
            UmlPackage("widgets", packages=(
                UmlPackage("q_simulation_panel", ("QSimulationPanel",)),
                UmlPackage("panel_check", ("panel_check",)),
            )),
            UmlPackage("core", packages=(
                UmlPackage("q_simulation_engine", ("QSimulationEngine",)),
            )),
        )),
    )),),
)

DESCRIPTION = ("QSimulationPanel, classe abstraite et générique en Sim, la simulation qu'elle exécute, hérite de "
               "QAbstractWidget, une classe d'edustem nommée seulement, qui hérite de QWidget. Ses méthodes sont "
               "rangées par sorte : onze abstraites, que le panneau dérivé redéfinit ; deux redéfinissables, qui ont "
               "un défaut ; trois fournies, que le panneau appelle sans les redéfinir. Elle émet parameterChanged et "
               "messageRequested. Le panneau crée et possède son QSimulationEngine, de la couche core. La fonction "
               "check_panel, du module panel_check, vérifie un panneau dans ses tests.")
