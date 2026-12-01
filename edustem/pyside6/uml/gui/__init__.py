"""Couche ``gui`` du cadre UML : le modèle d'un diagramme et son dessin en SVG.

Réexporte ce qu'un appelant importe, pour un seul import court. Les
modules de cette couche n'importent que ``QtCore`` et ``QtGui``.
"""

from .uml_model import (
    ABSTRACT_MARK, DATA_CLASS, DEFAULT_THEMES, EDGE_KINDS, ELLIPSIS, EXTERNAL, FRAME_PAD, FROZEN, NEUTRAL, SPAN,
    STATIC_MARK, TAB_HEIGHT, VARIANTS, UmlCell, UmlClass, UmlDiagram, UmlEdge, UmlPackage, UmlPalette, UmlTheme,
    cell_at, cell_classes, diagram_classes, enumeration_class, external_class, frames_gap, frozen_data_class,
    member_marks, name_only, palette_order, row_classes, theme_of, used_themes, utility_class,
)
from .uml_svg import MAX_MEMBER_WIDTH, draw_svg, svg_size

__all__ = [
    "ABSTRACT_MARK", "DATA_CLASS", "DEFAULT_THEMES", "EDGE_KINDS", "ELLIPSIS", "EXTERNAL", "FRAME_PAD", "FROZEN",
    "MAX_MEMBER_WIDTH", "NEUTRAL", "SPAN", "STATIC_MARK", "TAB_HEIGHT", "VARIANTS", "UmlCell", "UmlClass", "UmlDiagram",
    "UmlEdge", "UmlPackage", "UmlPalette", "UmlTheme", "cell_at", "cell_classes", "diagram_classes", "draw_svg",
    "enumeration_class", "external_class", "frames_gap", "frozen_data_class", "member_marks", "name_only",
    "palette_order", "row_classes", "svg_size", "theme_of", "used_themes", "utility_class",
]
