"""Le modèle d'un diagramme de classes UML : classes, relations, cadres de paquets et thèmes.

Un diagramme se décrit comme une donnée. Ses classes sont rangées en
rangées, de haut en bas ; chaque rangée a ses cellules, de gauche à
droite. Une cellule porte une classe, ou une pile de classes. Les
relations désignent les classes par leur nom. Les cadres de paquets
entourent des classes et d'autres cadres, comme le chemin d'un import.

Une classe y paraît en extrait : seulement les membres que le diagramme
présente. Le membre `ELLIPSIS` marque des membres omis. Un membre est une
ligne de texte, écrite dans la notation de la norme de codage du cours
(annexe 3). Le moteur n'en lit que deux marques, en tête : `ABSTRACT_MARK`
(italique) et `STATIC_MARK` (souligné).

La couleur d'une classe vient de son thème. Le modèle n'impose aucun
thème de sujet : l'appelant donne sa palette, un dictionnaire de
`UmlTheme` par clé. Deux thèmes existent toujours, `NEUTRAL` (gris) et
`EXTERNAL` (contour pointillé, pour une classe d'une autre bibliothèque).
Une palette peut les redéfinir, par exemple pour changer leur libellé.
Comme tout texte d'un diagramme, un libellé est en anglais (T-346).

Dépendances locales : aucune.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

# The theme of a class that names no theme, and the theme of a class of another library.
NEUTRAL = "neutral"
EXTERNAL = "external"

# The member that marks omitted members, and the two marks the drawing reads at the head of a member.
ELLIPSIS = "..."
ABSTRACT_MARK = "{abstract} "
STATIC_MARK = "{static} "

# The stereotype and the properties of a frozen data class (@dataclass(frozen=True)): the only
# decorator the notation shows, by the decision of the teacher (T-309).
DATA_CLASS = "dataclass"
FROZEN = "frozen=True"

# In a diagram laid out in a grid, the cell that extends the cell on its left over one more column.
SPAN = "span"

# The room of a frame: its pad around its content, the height of its tab.
FRAME_PAD = 12
TAB_HEIGHT = 17

# The colours of each variant: page, box, text, secondary text, hairline (the rule of a block title).
VARIANTS = {
    "light": {"page": "#FFFFFF", "box": "#FFFFFF", "text": "#1E2228", "muted": "#5C636E", "line": "#D8DCE0"},
    "dark": {"page": "#1F232A", "box": "#262B33", "text": "#E8EAED", "muted": "#A4ABB6", "line": "#3A414B"},
}


@dataclass(frozen=True)
class UmlTheme:
    """Le thème d'une classe : sa couleur dans chaque variante et son libellé dans la légende.

    Attributs:
        light: La couleur du thème dans la variante claire, en ``#RRGGBB``.
        dark: La couleur du thème dans la variante sombre, en ``#RRGGBB``.
        label: Ce que la couleur représente, dans la légende.
        dashed: Vrai pour un simple contour pointillé, sans teinte : une
            classe qui n'appartient pas au sujet du diagramme.
    """

    light: str
    dark: str
    label: str = ""
    dashed: bool = False

    def color(self, variant: str) -> str:
        """La couleur du thème dans la variante ``light`` ou ``dark``."""
        return self.dark if variant == "dark" else self.light


type UmlPalette = Mapping[str, UmlTheme]

# The themes every palette has, unless it redefines them.
DEFAULT_THEMES: dict[str, UmlTheme] = {
    NEUTRAL: UmlTheme("#5F6B7A", "#A7B1BF", "a class"),
    EXTERNAL: UmlTheme("#7A7F87", "#8D939C", "a class from another library", dashed=True),
}


@dataclass(frozen=True)
class UmlClass:
    """Une classe du diagramme, en extrait.

    Attributs:
        name: Le nom affiché. Il désigne aussi la classe dans les relations
            et les cadres : deux classes d'un même diagramme n'ont jamais
            le même nom.
        theme: La clé de son thème dans la palette.
        compartments: Les compartiments, chacun ``(titre, membres)`` ; un
            titre vide n'est pas affiché. Un membre commence au besoin par
            `ABSTRACT_MARK` (italique) ou `STATIC_MARK` (souligné) ; le
            membre `ELLIPSIS` marque des membres omis.
        stereotype: ``enumeration``, ``utility``, ``dataclass`` (une classe
            de données figée, avec *properties*), ou vide.
        properties: Les propriétés de la classe, affichées entre accolades
            sous son nom (``frozen=True`` donne ``{frozen=True}``), ou vide.
        template: Le paramètre de type, affiché dans le coin, ou vide.
        abstract: Le nom en italique.
        module: Le module, affiché sous le nom ; pour une classe externe.
    """

    name: str
    theme: str = NEUTRAL
    compartments: tuple[tuple[str, tuple[str, ...]], ...] = ()
    stereotype: str = ""
    template: str = ""
    abstract: bool = False
    module: str = ""
    properties: str = ""


@dataclass(frozen=True)
class UmlEdge:
    """Une relation entre deux classes, désignées par leur nom.

    Attributs:
        kind: ``inherit`` (triangle vers *target*), ``nest`` (cercle à
            croix du côté de *target*, la classe qui contient),
            ``depend`` (pointillé, flèche vers *target*), ``assoc``
            (trait plein, flèche vers *target*), ``compose`` (losange
            plein du côté de *source*, le tout qui possède *target*) ou
            ``aggregate`` (losange vide du côté de *source*, le tout qui
            contient *target* sans le posséder).
        source: Le nom de la classe de départ.
        target: Le nom de la classe d'arrivée.
        label: Le texte au milieu du trait, ou vide.
        source_multiplicity: La multiplicité du côté de *source*
            (``"1"``), ou vide.
        target_multiplicity: La multiplicité du côté de *target*
            (``"0..1"``, ``"0..*"``), ou vide.
        role: Le rôle de *target*, de son côté : l'attribut qui la
            désigne dans *source*, avec sa visibilité (``"- engine"``), ou
            vide.
        source_at: La place de l'extrémité sur le côté de *source*, en
            fraction de ce côté, de gauche à droite ou de haut en bas ;
            ``None`` pour la place par défaut. Elle écarte deux traits qui
            partiraient du même point.
        target_at: De même, sur le côté de *target*.
    """

    kind: str
    source: str
    target: str
    label: str = ""
    source_multiplicity: str = ""
    target_multiplicity: str = ""
    role: str = ""
    source_at: float | None = None
    target_at: float | None = None


# The kinds of relation the drawing knows.
EDGE_KINDS = ("inherit", "nest", "depend", "assoc", "compose", "aggregate")


@dataclass(frozen=True)
class UmlPackage:
    """Le cadre d'un paquet ou d'un module, autour de ses classes et des cadres qu'il contient.

    Attributs:
        name: Le nom, dans l'onglet du cadre.
        classes: Les noms des classes qu'il entoure lui-même.
        packages: Les cadres qu'il contient, ceux de ses sous-paquets ou
            de ses modules.
    """

    name: str
    classes: tuple[str, ...] = ()
    packages: tuple[UmlPackage, ...] = ()


type UmlCell = UmlClass | tuple[UmlClass, ...] | str | None


@dataclass(frozen=True)
class UmlDiagram:
    """Un diagramme : ses classes, rangée par rangée, et ses relations.

    Attributs:
        name: Le nom du diagramme, et celui de ses fichiers, sans suffixe.
        rows: Les rangées, de haut en bas ; chacune, ses cellules de
            gauche à droite. Une cellule est une classe, ou un tuple de
            classes empilées de haut en bas. Dans une grille, une cellule
            peut aussi être vide (``None``) ou prolonger d'une colonne la
            cellule de gauche (`SPAN`).
        edges: Les relations.
        legend: Vrai pour dessiner sous le diagramme la légende des
            couleurs de ses classes.
        uniform: Vrai pour donner aux boîtes d'une même pile la largeur
            de la plus large ; dans une grille, à celles d'une même
            colonne.
        grid: Vrai pour aligner les cellules en colonnes, d'une rangée à
            l'autre ; sinon, chaque rangée est centrée.
        compact: Dans une grille, une carte compacte : les noms plus
            petits, les écarts plus étroits.
        column_gap: Dans une grille, l'écart entre deux colonnes, ou
            ``None`` pour l'écart par défaut.
        column_widths: Dans une grille, la largeur minimale de chaque
            colonne, ou ``None`` : celle de son contenu.
        row_gaps: Dans une grille, l'écart après chaque rangée, ou
            ``None`` pour l'écart par défaut ; `frames_gap` donne la
            place des cadres qui se ferment et s'ouvrent entre deux rangées.
        blocks: Dans une grille, les titres de blocs : ``(rangée, titre)``,
            le titre au-dessus de la rangée qui ouvre le bloc.
        packages: Les cadres de paquets, les plus extérieurs.
        layout_text: Une indication pour le texte d'un diagramme, que
            l'appelant écrit : vrai pour qu'il donne aussi la disposition.
            Le dessin ne la lit pas.
    """

    name: str
    rows: tuple[tuple[UmlCell, ...], ...]
    edges: tuple[UmlEdge, ...] = field(default=())
    legend: bool = False
    uniform: bool = False
    grid: bool = False
    compact: bool = False
    column_gap: float | None = None
    column_widths: tuple[float | None, ...] = ()
    row_gaps: tuple[float | None, ...] = ()
    blocks: tuple[tuple[int, str], ...] = ()
    packages: tuple[UmlPackage, ...] = ()
    layout_text: bool = False


# ---------------------------------------------------------------- building classes


def external_class(name: str, module: str) -> UmlClass:
    """Une classe d'une autre bibliothèque (Qt, Python, un autre paquet), par son nom et son module.

    Elle prend le thème `EXTERNAL` et n'a aucun membre.
    """
    return UmlClass(name, EXTERNAL, module=module)


def enumeration_class(name: str, literals: tuple[str, ...], theme: str = NEUTRAL) -> UmlClass:
    """Une énumération, par ses littéraux (``"Running = 1"``), marquée ``«enumeration»``."""
    return UmlClass(name, theme, stereotype="enumeration", compartments=(("", literals),))


def utility_class(module: str, functions: tuple[str, ...], theme: str = NEUTRAL) -> UmlClass:
    """Les fonctions d'un module, dans une boîte marquée ``«utility»`` au nom du module.

    Chaque fonction s'écrit sans sa marque (``"+ periodForRate(hertz :
    float) : int"``) : une fonction de module est soulignée, comme un
    membre de classe, et la marque `STATIC_MARK` lui est ajoutée.
    """
    return UmlClass(module, theme, stereotype="utility",
                    compartments=(("", tuple(STATIC_MARK + function for function in functions)),))


def frozen_data_class(name: str, theme: str = NEUTRAL,
                      compartments: tuple[tuple[str, tuple[str, ...]], ...] = (), template: str = "") -> UmlClass:
    """Une classe de données figée, déclarée par ``@dataclass(frozen=True)``.

    Elle porte ``«dataclass»`` au-dessus de son nom et ``{frozen=True}``
    sous lui : ses instances ne changent plus après leur création. C'est la
    seule exception à la règle de la norme, qui ne fait d'aucun décorateur un
    stéréotype (skill ``uml-diagrams``). *template* est son paramètre de
    type, si elle est générique, comme ``Snapshot[S]``.
    """
    return UmlClass(name, theme, compartments, stereotype=DATA_CLASS, template=template, properties=FROZEN)


def name_only(uml_class: UmlClass) -> UmlClass:
    """La classe réduite à son en-tête : son nom, son stéréotype, ses propriétés, son module ; pour une carte."""
    return UmlClass(uml_class.name, uml_class.theme, stereotype=uml_class.stereotype,
                    abstract=uml_class.abstract, module=uml_class.module, properties=uml_class.properties)


def frames_gap(closing: int, opening: int, lane: float = 0.0) -> float:
    """L'écart entre deux rangées où se ferment *closing* cadres et s'ouvrent *opening* cadres.

    *lane* ajoute la place d'un trait qui passe entre les deux, ou de la
    flèche d'un héritage. L'écart garde aussi la place de la boîte d'un
    paramètre de type, au-dessus de la rangée suivante.
    """
    return closing * FRAME_PAD + opening * (TAB_HEIGHT + FRAME_PAD) + lane + 14.0


# ---------------------------------------------------------------- reading a diagram


def member_marks(member: str) -> tuple[str, bool, bool]:
    """Le texte d'un membre sans ses marques, s'il est abstrait (italique) et s'il est de classe (souligné)."""
    abstract = static = False
    while True:
        if member.startswith(ABSTRACT_MARK):
            abstract, member = True, member.removeprefix(ABSTRACT_MARK)
        elif member.startswith(STATIC_MARK):
            static, member = True, member.removeprefix(STATIC_MARK)
        else:
            return member, abstract, static


def cell_classes(cell: UmlCell) -> tuple[UmlClass, ...]:
    """Les classes d'une cellule, de haut en bas ; aucune pour une cellule vide ou prolongée."""
    if cell is None or cell == SPAN:
        return ()
    return cell if isinstance(cell, tuple) else (cell,)


def row_classes(row: tuple[UmlCell, ...]) -> list[UmlClass]:
    """Les classes d'une rangée, dans l'ordre, piles comprises."""
    return [uml_class for cell in row for uml_class in cell_classes(cell)]


def diagram_classes(diagram: UmlDiagram) -> list[UmlClass]:
    """Les classes d'un diagramme, rangée par rangée, piles comprises."""
    return [uml_class for row in diagram.rows for uml_class in row_classes(row)]


def cell_at(row: tuple[UmlCell, ...], column: int) -> UmlCell:
    """La cellule d'une rangée qui couvre la colonne *column* : la cellule prolongée pour `SPAN`, ``None`` au-delà."""
    if column >= len(row):
        return None
    while column > 0 and row[column] == SPAN:
        column -= 1
    return row[column]


def theme_of(palette: UmlPalette | None, key: str) -> UmlTheme:
    """Le thème *key* de la palette, ou celui de `DEFAULT_THEMES` ; `KeyError` s'il n'existe nulle part."""
    if palette is not None and key in palette:
        return palette[key]
    if key in DEFAULT_THEMES:
        return DEFAULT_THEMES[key]
    raise KeyError(f"unknown UML theme {key!r}: add it to the palette")


def palette_order(palette: UmlPalette | None) -> list[str]:
    """Les clés des thèmes, dans l'ordre de la légende : la palette, puis les thèmes par défaut qu'elle n'a pas."""
    keys = list(palette or {})
    return keys + [key for key in DEFAULT_THEMES if key not in keys]


def used_themes(diagram: UmlDiagram, palette: UmlPalette | None = None) -> list[str]:
    """Les thèmes des classes d'un diagramme, dans l'ordre de la légende (`palette_order`)."""
    used = {uml_class.theme for uml_class in diagram_classes(diagram)}
    return [key for key in palette_order(palette) if key in used]
