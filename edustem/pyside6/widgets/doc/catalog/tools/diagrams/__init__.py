"""Les diagrammes UML des fiches du catalogue, un module par fiche.

Chaque module de ce paquet décrit l'UML d'une fiche par deux noms :
``DIAGRAM``, un `UmlDiagram` dont le nom est celui de la fiche
(``q_text_label`` pour ``q_text_label.md``), et ``DESCRIPTION``, une
phrase pour les lecteurs d'écran. `make_uml` les trouve tous seuls.

Le diagramme montre l'interface publique que le widget ajoute à sa base
Qt, selon le skill ``uml-diagrams`` :

- les constructeurs, une ligne ``__init__`` par forme (T-251) ;
- les constantes, les signaux, puis les opérations publiques, en
  compartiments titrés quand ils sont nombreux ;
- les énumérations imbriquées, reliées par le cercle à croix ;
- les classes utilitaires d'edustem que la fiche présente, dans le cadre
  de leur propre module.

Il omet les surcharges des méthodes virtuelles de Qt (``sizeHint``,
``paintEvent``…), les ``Property`` de Qt, qui doublent les accesseurs, et
tout membre protégé ou privé. Le site documentaire garde ce détail.

Ce paquet donne aussi ce que les modules partagent : la palette, la
largeur maximale et les cadres de paquets.
"""

from __future__ import annotations

from edustem.pyside6.uml.gui import EXTERNAL, DEFAULT_THEMES, UmlPackage, UmlTheme

# The widget of the sheet, and the classes of edustem that come with it; Qt and Python stay dashed.
PALETTE = {
    "widget": UmlTheme("#1A5FE0", "#6AA6FF", "la classe de la fiche"),
    "support": UmlTheme("#00796B", "#4DD0C0", "une classe d'edustem qui l'accompagne"),
    EXTERNAL: UmlTheme(DEFAULT_THEMES[EXTERNAL].light, DEFAULT_THEMES[EXTERNAL].dark,
                       "une classe de Qt ou de Python", dashed=True),
}

# The widest a sheet may be, in pixels: the width of a Markdown preview, as the synthesis of the guide.
MAX_WIDTH = 860


def edustem_frames(*layers: tuple[str, tuple[tuple[str, tuple[str, ...]], ...]]) -> tuple[UmlPackage, ...]:
    """Les cadres ``edustem.pyside6`` › couche › module, autour des classes de chaque module.

    Args:
        layers: Pour chaque couche (``widgets``, ``core``…), ses modules,
            chacun ``(nom du module, noms des classes qu'il déclare)``.
    """
    return (UmlPackage("edustem.pyside6", packages=tuple(
        UmlPackage(layer, packages=tuple(UmlPackage(module, classes) for module, classes in modules))
        for layer, modules in layers)),)
