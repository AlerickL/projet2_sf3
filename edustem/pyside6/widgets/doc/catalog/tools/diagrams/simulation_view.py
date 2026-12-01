"""L'UML de la fiche ``q_simulation_view.md`` : `QSimulationView`, sa base et son paramètre de type.

La vue est une classe abstraite, générique en ``S``, le type de l'état qu'elle dessine. Sa base,
`QAbstractWidget`, est une classe d'edustem : elle est nommée dans le cadre de son module, sous
`QWidget`, dont elle hérite.

Le diagramme montre une méthode protégée, `_fitInView`, que les fiches omettent d'habitude : elle
est écrite pour les classes dérivées, qui s'en servent dans `paintState` pour dessiner en unités
de la simulation. Il omet `paintEvent`, une surcharge de Qt qu'une classe dérivée ne redéfinit
pas.

Les membres sont recopiés du guide ``simulab`` (``learning_app/simulab/uml_diagrams.py``,
``VIEW``), et non importés : un client du cadre UML n'emprunte rien à un autre (skill
``uml-diagrams``).
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, UmlPackage, external_class, frames_gap

SIMULATION_VIEW = UmlClass("QSimulationView", "widget", template="S", abstract=True, compartments=(
    ("signaux", (
        "+ framePainted : Signal(float)",
    )),
    ("construction", (
        "+ __init__(stateType : type[S], parent : QWidget | None = None)",
    )),
    ("instantanés", (
        "+ snapshot() : Snapshot[S] | None {query}",
        "+ showSnapshot(snapshot : Snapshot[Any])",
    )),
    ("dessin", (
        "{abstract} + paintState(painter : QPainter, state : S)",
        "+ renderImage(size : QSize | None = None) : QImage",
        "# _fitInView(painter : QPainter, rect : QRectF, viewport : QRectF | None = None, margin : float = 0.0, "
        "yUp : bool = True) : float",
    )),
))

# The base, by its name: a class of edustem that comes with the view.
ABSTRACT_WIDGET = UmlClass("QAbstractWidget", "support", abstract=True)

DIAGRAM = UmlDiagram(
    "q_simulation_view",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"),),
        (ABSTRACT_WIDGET,),
        (SIMULATION_VIEW,),
    ),
    edges=(
        UmlEdge("inherit", "QAbstractWidget", "QWidget"),
        UmlEdge("inherit", "QSimulationView", "QAbstractWidget"),
    ),
    grid=True,
    # The base as wide as the view: the arrows pass clear of the tabs, which start at the left.
    uniform=True,
    legend=True,
    # Under QWidget: three tabs open, then the arrow. Under QAbstractWidget: its module and the layer
    # widgets close, the frames simulation, widgets and the module of the view open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0), frames_gap(2, 3, 22.0)),
    packages=(UmlPackage("edustem.pyside6", packages=(
        UmlPackage("widgets", packages=(
            UmlPackage("q_abstract_widget", ("QAbstractWidget",)),
        )),
        UmlPackage("simulation", packages=(
            UmlPackage("widgets", packages=(
                UmlPackage("q_simulation_view", ("QSimulationView",)),
            )),
        )),
    )),),
)

DESCRIPTION = ("QSimulationView, classe abstraite et générique en S, le type de l'état qu'elle dessine, hérite de "
               "QAbstractWidget, une classe d'edustem nommée seulement, qui hérite de QWidget. Sa seule méthode "
               "abstraite, paintState, est celle qu'une classe dérivée fournit ; la méthode protégée _fitInView "
               "l'aide à dessiner en unités de la simulation ; renderImage rend le dessin dans une image de la taille "
               "choisie, quel que soit l'affichage.")
