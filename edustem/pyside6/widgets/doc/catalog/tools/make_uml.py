"""Produit l'UML des fiches du catalogue des widgets.

Chaque module du paquet `diagrams` décrit le diagramme d'une fiche. Le
script dessine chacun en SVG, en variante claire et sombre, dans le
dossier ``catalog/uml/`` : ``<fiche>-light.svg`` et ``<fiche>-dark.svg``.
Une fiche les affiche par un élément ``<picture>``, qui choisit la
variante selon le thème du lecteur. Aucun PNG : un aperçu Markdown lit
le SVG tel quel.

Le dessin suit le skill ``uml-diagrams`` et le cadre `edustem.pyside6.uml`.
Les largeurs se mesurent par les polices du poste : régénérer sur le
poste de référence (Windows, Segoe UI et Consolas).

Lancement (depuis new/sf3) :
    python -m edustem.pyside6.widgets.doc.catalog.tools.make_uml
    python -m edustem.pyside6.widgets.doc.catalog.tools.make_uml q_text_label
"""

from __future__ import annotations

import importlib
import pkgutil
import sys
from pathlib import Path
from types import ModuleType

from edustem.pyside6.gui.offscreen_font import use_windows_font
from edustem.pyside6.uml.gui import draw_svg, svg_size
from edustem.pyside6.uml.widgets import offscreen_application, write_diagram

from . import diagrams
from .diagrams import MAX_WIDTH, PALETTE

UML_FOLDER = Path(__file__).resolve().parents[1] / "uml"


def sheet_modules() -> dict[str, ModuleType]:
    """Les modules du paquet `diagrams`, par le nom de leur fiche (le nom de leur diagramme)."""
    modules = (importlib.import_module(f"{diagrams.__name__}.{info.name}")
               for info in pkgutil.iter_modules(diagrams.__path__))
    return {module.DIAGRAM.name: module for module in modules}


def sheet_width(module: ModuleType) -> int:
    """La largeur du diagramme d'une fiche, en pixels ; une application Qt doit exister."""
    return svg_size(draw_svg(module.DIAGRAM, "light", PALETTE))[0]


def main(names: list[str]) -> int:
    """Dessine les diagrammes demandés, ou tous si aucun nom n'est donné."""
    modules = sheet_modules()
    unknown = [name for name in names if name not in modules]
    if unknown:
        print(f"Unknown sheets: {', '.join(unknown)}", file=sys.stderr)
        return 1
    offscreen_application()
    use_windows_font()  # the offscreen platform has no system font of its own
    status = 0
    for name in names or sorted(modules):
        module = modules[name]
        for path in write_diagram(module.DIAGRAM, UML_FOLDER, PALETTE, description=module.DESCRIPTION, scales={}):
            print(path.name)
        if (width := sheet_width(module)) > MAX_WIDTH:
            print(f"{name}: {width} px, wider than {MAX_WIDTH} px", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
