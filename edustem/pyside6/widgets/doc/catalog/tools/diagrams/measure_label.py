"""L'UML de la fiche ``q_measure_label.md`` : `QMeasureLabel`, un `QLabel` de taille fixe.

Le diagramme montre le gabarit, et les fonctions de `QLabel` que le label redéfinit pour élider son
texte (``text``, ``setText``, ``setNum``, ``clear``). ``setMargin`` et ``setIndent``, redéfinies
seulement pour recalculer la taille, gardent leur sens de `QLabel` : le site les documente.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, external_class, frames_gap

from . import edustem_frames

MEASURE_LABEL = UmlClass("QMeasureLabel", "widget", compartments=(
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /)",
        "+ __init__(template : str = \"\", parent : QWidget | None = None)",
    )),
    ("template", (
        "+ template() : str {query}",
        "+ setTemplate(template : str)",
    )),
    ("content", (
        "+ text() : str {query}",
        "+ setText(text : str)",
        "+ setNum(number : float)",
        "+ clear()",
    )),
    ("display", (
        "+ displayedText() : str {query}",
        "+ isElided() : bool {query}",
    )),
))

DIAGRAM = UmlDiagram(
    "q_measure_label",
    rows=(
        (external_class("QLabel", "PySide6.QtWidgets"),),
        (MEASURE_LABEL,),
    ),
    edges=(
        UmlEdge("inherit", "QMeasureLabel", "QLabel"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_measure_label", ("QMeasureLabel",)),)),
    ),
)

DESCRIPTION = ("QMeasureLabel hérite de QLabel ; sa taille fixe vient de son gabarit, et il redéfinit text, "
               "setText, setNum et clear pour élider un texte plus long que le gabarit.")
