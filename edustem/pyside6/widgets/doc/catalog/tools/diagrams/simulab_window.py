"""L'UML de la fiche ``q_simulab_window.md`` : `QSimulabWindow`, son énumération et ce qu'elle possède.

La fenêtre est montrée avec son interface publique, sans les surcharges de Qt (``closeEvent``,
``changeEvent``) ni ses fonctions protégées, que redéfinit un test. Son énumération imbriquée,
`Command`, est sous elle, reliée par le cercle à croix.

Ce qu'elle possède n'est que nommé, chacun dans le cadre de son module : les panneaux,
`QSimulationPanel`, un par onglet, et le panneau de commande, `QSimulationControlPanel`, qu'elle
crée. Deux compositions, comme dans le guide ``simulab``.

La fenêtre occupe les trois colonnes de la grille, et sa base les deux premières. `Command` prend
la dernière, les deux classes possédées les deux autres, une rangée plus bas : les traits des
compositions passent à gauche de l'énumération, et le cadre du module de la fenêtre ne couvre pas
ceux des deux autres modules. Chaque trait entre dans une boîte à droite de l'onglet de son module
(T-328). La colonne de droite s'élargit pour la fenêtre : une boîte étroite n'y aurait pas cette
place, et l'étiquette d'une composition sortirait des cadres.

Les membres suivent le guide ``simulab`` (``learning_app/simulab/uml_diagrams.py``,
``SIMULAB_WINDOW``), complétés par ce qu'il laisse derrière son ellipse, et sont recopiés, non
importés : un client du cadre UML n'emprunte rien à un autre (skill ``uml-diagrams``).
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    SPAN, UmlClass, UmlDiagram, UmlEdge, UmlPackage, enumeration_class, external_class, frames_gap,
)

SIMULAB_WINDOW = UmlClass("QSimulabWindow", "widget", compartments=(
    ("constants", (
        "{static} + MessageTimeout : int = 4000 {readOnly}",
        "{static} + ExportDirectoryName : str = \"Simulab\" {readOnly}",
    )),
    ("construction", ("+ __init__(parent : QWidget | None = None)",)),
    ("panels", (
        "+ addSimulationPanel(panel : QSimulationPanel[Any])",
        "+ panels() : list[QSimulationPanel[Any]] {query}",
        "+ currentPanel() : QSimulationPanel[Any] | None {query}",
        "+ setCurrentPanel(panel : QSimulationPanel[Any])",
    )),
    ("parts", (
        "+ tabWidget() : QSimulationTabWidget {query}",
        "+ controlPanel() : QSimulationControlPanel {query}",
        "+ action(command : Command) : QAction {query}",
        "+ panelActions() : list[QAction] {query}",
        "+ detailAction(detail : QSimulationControlPanel.Detail) : QAction {query}",
        "+ positionAction(edge : Qt.Edge) : QAction {query}",
        "+ zoneStyleAction(style : QSimulationControlPanel.ZoneStyle) : QAction {query}",
        "+ shortcutSections() : list[tuple[str, list[QAction]]] {query}",
    )),
    ("control display", (
        "+ controlPosition() : Qt.Edge {query}",
        "+ setControlPosition(edge : Qt.Edge)",
    )),
    ("exports and configuration", (
        "+ exportDirectory() : Path {query}",
        "+ setExportDirectory(directory : Path | str)",
        "+ restoreSettings() : bool",
        "+ saveSettings()",
    )),
))

COMMAND = enumeration_class("Command", (
    "ExportState = 0", "ExportImages = 1", "ImportParameters = 2", "ExportParameters = 3",
    "OpenExportDirectory = 4", "Quit = 5", "CopyImage = 6", "RestoreDefaults = 7", "TogglePause = 8",
    "Step = 9", "Reset = 10", "CheckSimulation = 11", "NextSimulation = 12", "PreviousSimulation = 13",
    "PanelDetails = 14", "KeyboardShortcuts = 15", "About = 16", "ExportPlotData = 17", "Tick = 18",
), "widget")

# What the window owns, by their names: classes of edustem that come with it.
SIMULATION_PANEL = UmlClass("QSimulationPanel", "support", abstract=True)
CONTROL_PANEL = UmlClass("QSimulationControlPanel", "support")

DIAGRAM = UmlDiagram(
    "q_simulab_window",
    rows=(
        (external_class("QMainWindow", "PySide6.QtWidgets"), SPAN, None),
        (SIMULAB_WINDOW, SPAN, SPAN),
        (None, None, COMMAND),
        (SIMULATION_PANEL, CONTROL_PANEL, None),
    ),
    edges=(
        UmlEdge("inherit", "QSimulabWindow", "QMainWindow"),
        UmlEdge("nest", "Command", "QSimulabWindow"),
        # The window keeps each panel passed to addSimulationPanel in its tabs, and creates its control panel:
        # two compositions, as in the guide (T-310).
        UmlEdge("compose", "QSimulabWindow", "QSimulationPanel", "one tab per panel", source_multiplicity="1",
                target_multiplicity="0..*"),
        UmlEdge("compose", "QSimulabWindow", "QSimulationControlPanel", source_multiplicity="1",
                target_multiplicity="1", role="- control"),
    ),
    grid=True,
    legend=True,
    # Under the base: four tabs open, then the arrow. Under the window: the circle of the nesting and the
    # multiplicities of the compositions. Under Command: the module of the window closes, those of the panel
    # and of the control panel open, with the ends of the compositions.
    row_gaps=(frames_gap(0, 4, 22.0), frames_gap(0, 0, 36.0), frames_gap(1, 1, 40.0)),
    packages=(UmlPackage("edustem.pyside6", packages=(
        UmlPackage("simulab", packages=(
            UmlPackage("widgets", packages=(
                UmlPackage("q_simulab_window", ("QSimulabWindow", "Command")),
                UmlPackage("q_simulation_panel", ("QSimulationPanel",)),
                UmlPackage("q_simulation_control_panel", ("QSimulationControlPanel",)),
            )),
        )),
    )),),
)

DESCRIPTION = ("QSimulabWindow hérite de QMainWindow et déclare une énumération, Command, les dix-neuf commandes de "
               "ses menus. Elle ajoute ses panneaux par addSimulationPanel, rend ses parties et les entrées de ses "
               "menus, place le contrôle sur un bord, choisit le dossier d'exportation et retient sa configuration "
               "par restoreSettings et saveSettings. Elle possède ses panneaux, des QSimulationPanel, un par onglet, "
               "et son QSimulationControlPanel, deux classes d'edustem nommées seulement.")
