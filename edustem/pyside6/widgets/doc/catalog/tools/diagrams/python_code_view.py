"""L'UML de la fiche ``q_python_code_view.md`` : `QPythonCodeView` et `QPythonSyntaxHighlighter`."""

from __future__ import annotations

from edustem.pyside6.uml.gui import UmlClass, UmlDiagram, UmlEdge, external_class, frames_gap

from . import edustem_frames

CODE_VIEW = UmlClass("QPythonCodeView", "widget", compartments=(
    ("", ("+ __init__(parent : QWidget | None = None, *, showLineNumbers : bool = True)",)),
))

HIGHLIGHTER = UmlClass("QPythonSyntaxHighlighter", "support", compartments=(
    ("", ("+ __init__(document : QTextDocument)",)),
))

DIAGRAM = UmlDiagram(
    "q_python_code_view",
    rows=(
        (external_class("QPlainTextEdit", "PySide6.QtWidgets"), external_class("QSyntaxHighlighter", "PySide6.QtGui")),
        (CODE_VIEW, HIGHLIGHTER),
    ),
    edges=(
        UmlEdge("inherit", "QPythonCodeView", "QPlainTextEdit"),
        UmlEdge("inherit", "QPythonSyntaxHighlighter", "QSyntaxHighlighter"),
        # The view creates its highlighter and keeps it: a composition (T-310).
        UmlEdge("compose", "QPythonCodeView", "QPythonSyntaxHighlighter", source_multiplicity="1",
                target_multiplicity="1"),
    ),
    grid=True,
    # Room for the two multiplicities of the composition, between the two classes.
    column_gap=64.0,
    legend=True,
    # Under the bases: three tabs open, then the arrows.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_python_code_view", ("QPythonCodeView", "QPythonSyntaxHighlighter")),)),
    ),
)

DESCRIPTION = ("QPythonCodeView hérite de QPlainTextEdit ; il crée, pour son document, "
               "un QPythonSyntaxHighlighter, qui hérite de QSyntaxHighlighter.")
