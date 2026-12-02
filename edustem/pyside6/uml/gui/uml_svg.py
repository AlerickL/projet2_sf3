"""Le dessin d'un diagramme de classes UML en SVG : mesure du texte, mise en page et tracé.

`draw_svg` dessine un `UmlDiagram` dans une variante, claire ou sombre, et
rend le texte du fichier SVG. Le texte est mesuré par `QFontMetricsF`, avec
les polices du poste qui dessine : il faut une application Qt
(`QGuiApplication` au moins). Les mesures portent une marge
(`_SLACK`) pour un poste qui substituerait une police plus large.

Tous les textes de tous les diagrammes ont la même taille : un diagramme
n'est jamais réduit. Un membre plus large que `MAX_MEMBER_WIDTH` passe à la
ligne entre ses paramètres. C'est à l'appelant de tenir un diagramme dans
sa largeur, par des piles, des extraits ou des noms réduits.

Le style, sa justification et la notation sont décrits dans le skill
``uml-diagrams`` du dépôt.

Dépendances locales : le modèle (`uml_model`), ses classes, ses thèmes,
ses variantes et les marges des cadres.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from PySide6.QtGui import QFont, QFontMetricsF

from .uml_model import (
    EDGE_KINDS, ELLIPSIS, FRAME_PAD, SPAN, TAB_HEIGHT, VARIANTS, UmlClass, UmlDiagram, UmlPackage, UmlPalette,
    cell_classes, member_marks, theme_of, used_themes,
)

# A member wider than this, in pixels, goes on several lines, between its parameters.
MAX_MEMBER_WIDTH = 400


def draw_svg(diagram: UmlDiagram, variant: str = "light", palette: UmlPalette | None = None,
             description: str = "") -> str:
    """Dessine un diagramme dans la variante ``light`` ou ``dark`` et rend son SVG.

    *palette* donne les thèmes des classes (voir `UmlTheme`) ; sans
    palette, seuls les thèmes par défaut existent. *description*, le
    contenu du diagramme en texte, va dans l'élément ``<desc>`` du SVG,
    pour qui ne voit pas l'image ; vide, l'élément est omis.

    Lève `KeyError` pour une variante inconnue, un thème absent de la
    palette ou une relation qui nomme une classe absente, et `ValueError`
    pour une sorte de relation inconnue.
    """
    colors = VARIANTS[variant]
    metrics = _Metrics()

    def accent(theme: str) -> str:
        return theme_of(palette, theme).color(variant)

    layout = _place_grid(diagram, metrics) if diagram.grid else _place_rows(diagram, metrics)
    boxes, total_width, total_height = layout.boxes, layout.width, layout.height

    # The frames of the packages; the diagram moves away from its edges to make room for them.
    frames = [_frame(package, boxes, metrics) for package in diagram.packages]
    if frames:
        every = _every_frame(frames)
        shift_x = max(0.0, _FRAME_CLEAR - min(frame.x0 for frame in every))
        shift_y = max(0.0, _FRAME_CLEAR - min(frame.y0 - TAB_HEIGHT for frame in every))
        for box in boxes.values():
            box.x, box.y = box.x + shift_x, box.y + shift_y
            box.row_bottom, box.next_row_top = box.row_bottom + shift_y, box.next_row_top + shift_y
        layout.row_bottoms = [bottom + shift_y for bottom in layout.row_bottoms]
        layout.titles = [(title, y + shift_y) for title, y in layout.titles]
        frames = [_frame(package, boxes, metrics) for package in diagram.packages]
        every = _every_frame(frames)
        total_width = max(total_width + shift_x, max(frame.x1 for frame in every) + _FRAME_CLEAR)
        total_height = max(total_height + shift_y, max(frame.y1 for frame in every) + _FRAME_CLEAR)
    every_frame = _every_frame(frames)
    # The tabs of the frames, as rectangles: a vertical edge passes beside them, never across their names.
    tabs = [(frame.x0, frame.y0 - TAB_HEIGHT, frame.x0 + frame.tab, frame.y0) for frame in every_frame]

    def lane(upper: _Box, lower: _Box) -> float:
        """La hauteur du palier d'un trait coudé, entre deux rangées."""
        if not frames:
            return (upper.row_bottom + upper.next_row_top) / 2
        if upper.row == lower.row:
            # One box under the other in a row, as the last enumeration of a stack under its class: the
            # lane passes under every box of the row that ends above the lower one.
            arrival = _extent(lower, metrics)[1]
            above = max((box.bottom() for box in boxes.values() if box.row == lower.row and box.bottom() <= arrival),
                        default=upper.bottom())
            return (above + arrival) / 2
        # The middle of the widest free band of the gap above the lower box: never on the line of a frame.
        top = layout.row_bottoms[lower.row - 1]
        bottom = min(_extent(box, metrics)[1] for box in boxes.values() if box.row == lower.row)
        levels = sorted({top, bottom, *(level for frame in every_frame
                                         for level in (frame.y0 - TAB_HEIGHT, frame.y0, frame.y1)
                                         if top < level < bottom)})
        start, end = max(zip(levels, levels[1:]), key=lambda band: band[1] - band[0])
        return (start + end) / 2

    # The legend: a square of each colour and what it stands for, on as many lines as needed.
    legend: list[tuple[str, float, float]] = []
    if diagram.legend:
        line_height = max(_LEGEND_SWATCH, metrics.line(_LEGEND_FONT))
        x, y = _MARGIN, total_height + _ROW_GAP / 2
        for theme in used_themes(diagram, palette):
            item = _LEGEND_SWATCH + 6 + metrics.width(theme_of(palette, theme).label, _LEGEND_FONT)
            if x > _MARGIN and x + item > total_width - _MARGIN:
                x, y = _MARGIN, y + line_height + 6
            legend.append((theme, x, y))
            x += item + 22
        total_height = y + line_height + _MARGIN

    svg = _Svg()
    edge_color, page = colors["muted"], colors["page"]
    # The lines and the tabs of the frames, as rectangles, for the labels at the ends of the edges.
    frame_obstacles = [obstacle for frame in every_frame for obstacle in (
        (frame.x0, frame.y0 - 0.5, frame.x1, frame.y0 + 0.5), (frame.x0, frame.y1 - 0.5, frame.x1, frame.y1 + 0.5),
        (frame.x0 - 0.5, frame.y0, frame.x0 + 0.5, frame.y1), (frame.x1 - 0.5, frame.y0, frame.x1 + 0.5, frame.y1),
        (frame.x0, frame.y0 - TAB_HEIGHT, frame.x0 + frame.tab, frame.y0))]

    # The frames first, under everything: the outline with its tab, the name in the tab.
    for frame in every_frame:
        svg.outline(f"M{frame.x0:.1f},{frame.y0 - TAB_HEIGHT:.1f} H{frame.x0 + frame.tab:.1f} V{frame.y0:.1f} "
                    f"H{frame.x1:.1f} V{frame.y1:.1f} H{frame.x0:.1f} Z", colors["muted"])
        svg.text(frame.name, _TAB_FONT, frame.x0 + _TAB_AIR, frame.y0 - 5, colors["muted"])

    # The title of each block: short, at the muted ink, then a hairline to the right edge.
    for title, y in layout.titles:
        svg.text(title, _BLOCK_FONT, _MARGIN, y + 12, colors["muted"])
        start = _MARGIN + metrics.width(title, _BLOCK_FONT) / _SLACK + 8
        svg.line(start, y + 8, total_width - _MARGIN, y + 8, colors["line"], 1.0)

    # The edges, under the boxes.
    for edge in diagram.edges:
        if edge.kind not in EDGE_KINDS:
            raise ValueError(f"unknown kind of UML edge {edge.kind!r}: one of {', '.join(EDGE_KINDS)}")
        source, target = boxes[edge.source], boxes[edge.target]
        start, end, vertical = _anchors(source, target, edge.source_at, edge.target_at)
        upper, lower = (source, target) if source.y < target.y else (target, source)
        level = lane(upper, lower)
        if vertical and tabs:
            start, end = _clear_tabs((source, start, edge.source_at is None), (target, end, edge.target_at is None),
                                     level, tabs)
        points = _route(start, end, vertical, level)
        (bx, by), (lx, ly) = points[-2], points[-1]
        length = max(((lx - bx) ** 2 + (ly - by) ** 2) ** 0.5, 1e-9)
        dx, dy = (lx - bx) / length, (ly - by) / length
        if edge.kind == "inherit":
            # A hollow triangle at the parent; the line stops at its base.
            size = _TRIANGLE_SIZE
            base = (lx - dx * size, ly - dy * size)
            svg.polyline(points[:-1] + [base], edge_color)
            svg.polygon([(lx, ly), (base[0] - dy * size * 0.6, base[1] + dx * size * 0.6),
                         (base[0] + dy * size * 0.6, base[1] - dx * size * 0.6)], edge_color, page)
        elif edge.kind == "nest":
            # The circle with a cross, at the enclosing class.
            cx, cy = lx - dx * _NEST_RADIUS, ly - dy * _NEST_RADIUS
            svg.polyline(points[:-1] + [(cx - dx * _NEST_RADIUS, cy - dy * _NEST_RADIUS)], edge_color)
            svg.circle(cx, cy, _NEST_RADIUS, edge_color, page)
            svg.line(cx - _NEST_RADIUS, cy, cx + _NEST_RADIUS, cy, edge_color, _EDGE_WIDTH)
            svg.line(cx, cy - _NEST_RADIUS, cx, cy + _NEST_RADIUS, edge_color, _EDGE_WIDTH)
        elif edge.kind in ("compose", "aggregate"):
            # The diamond at the whole, the source: filled for a composition, hollow for an aggregation.
            # The line leaves from its far tip; no mark at the part.
            (sx, sy), (nx, ny) = points[0], points[1]
            length = max(((nx - sx) ** 2 + (ny - sy) ** 2) ** 0.5, 1e-9)
            fx, fy = (nx - sx) / length, (ny - sy) / length
            middle, half = _DIAMOND_LENGTH / 2, _DIAMOND_HALF_WIDTH
            tip = (sx + fx * _DIAMOND_LENGTH, sy + fy * _DIAMOND_LENGTH)
            svg.polyline([tip] + points[1:], edge_color)
            svg.polygon([(sx, sy), (sx + fx * middle - fy * half, sy + fy * middle + fx * half), tip,
                         (sx + fx * middle + fy * half, sy + fy * middle - fx * half)],
                        edge_color, edge_color if edge.kind == "compose" else page)
        else:
            svg.polyline(points, edge_color, dashed=edge.kind == "depend")
            size = _ARROW_SIZE
            for sign in (1.0, -1.0):
                svg.line(lx, ly, lx - dx * size + sign * dy * size * 0.5, ly - dy * size - sign * dx * size * 0.5,
                         edge_color, _EDGE_WIDTH)
        if edge.label:
            # Beside the first segment, the one that leaves the source.
            (ax, ay), (cx, cy) = points[0], points[1]
            svg.text(edge.label, _SMALL_FONT, (ax + cx) / 2 + 6, (ay + cy) / 2 + 4, colors["muted"])
        # The multiplicities and the role, beside the ends: a multiplicity on one side of the line, the
        # role on the other, as in the explainer (uml.js, endLabel). The labels of an end keep clear of
        # the lines and the tabs of the frames.
        for end, toward, labels in (
                (points[0], points[1], [(edge.source_multiplicity, True, colors["text"])]),
                (points[-1], points[-2], [(edge.target_multiplicity, True, colors["text"]),
                                          (edge.role, False, colors["muted"])])):
            labels = [(text, first, color) for text, first, color in labels if text]
            if not labels:
                continue
            along = _clear_along([(text, first) for text, first, _color in labels], end, toward, metrics,
                                 frame_obstacles)
            for text, first, color in labels:
                x, baseline = _end_label_place(text, end, toward, first, metrics, along)
                svg.text(text, _END_FONT, x, baseline, color)

    # The boxes.
    for box in boxes.values():
        uml_class = box.uml_class
        border = accent(uml_class.theme)
        if theme_of(palette, uml_class.theme).dashed:
            svg.rect(box.x, box.y, box.width, box.height, page, border, 1.0, _CORNER, dashed=True)
        else:
            svg.rect(box.x, box.y, box.width, box.height, _mix(colors["box"], border, _BODY_TINT), radius=_CORNER)
            # The header, tinted; only its top corners are rounded.
            r, x, y, w, h = float(_CORNER), box.x, box.y, box.width, box.header
            svg.path(f"M{x:.1f},{y + h:.1f} V{y + r:.1f} Q{x:.1f},{y:.1f} {x + r:.1f},{y:.1f} "
                     f"H{x + w - r:.1f} Q{x + w:.1f},{y:.1f} {x + w:.1f},{y + r:.1f} V{y + h:.1f} Z",
                     _mix(colors["box"], border, _HEADER_TINT))
            svg.rect(box.x, box.y, box.width, box.height, "none", border, _BORDER_WIDTH, _CORNER)
        y = box.y + _PAD
        for text, font, muted in _heads(uml_class, box.name_pixels):
            svg.text(text, font, box.center_x() - metrics.width(text, font) / _SLACK / 2,
                     y + metrics.ascent(font), colors["muted"] if muted else colors["text"])
            y += metrics.line(font)
        y = box.y + box.header
        for title, members in uml_class.compartments:
            svg.line(box.left(), y, box.right(), y, border, 1.0)
            y += _PAD / 2
            if title:
                svg.text(title, _SMALL_FONT, box.center_x() - metrics.width(title, _SMALL_FONT) / _SLACK / 2,
                         y + metrics.ascent(_SMALL_FONT), colors["muted"])
                y += metrics.line(_SMALL_FONT)
            for member in members:
                text, font, static = _member_parts(member)
                color = colors["muted"] if member == ELLIPSIS else colors["text"]
                for line in _member_lines(text, font, metrics):
                    baseline = y + metrics.ascent(font)
                    # SVG collapses leading spaces: a continuation line is shifted instead.
                    start = len(line) - len(line.lstrip(" "))
                    left = box.left() + _PAD + metrics.width(line[:start], font) / _SLACK
                    svg.text(line[start:], font, left, baseline, color)
                    if static:
                        svg.line(left, baseline + 3, box.left() + _PAD + metrics.width(line, font) / _SLACK,
                                 baseline + 3, color, 1.0)
                    y += metrics.line(font)
            y += _PAD / 2
        if uml_class.template:
            # The template parameter, in a dashed box over the top right corner.
            width, height = _template_size(uml_class, metrics)
            left, top = box.right() - width - 6, box.top() - height * 0.6
            svg.rect(left, top, width, height, colors["box"], border, 1.0, dashed=True)
            svg.text(uml_class.template, _MEMBER_FONT, left + 5, top + 2 + metrics.ascent(_MEMBER_FONT), colors["text"])

    for theme, x, y in legend:
        border = accent(theme)
        if theme_of(palette, theme).dashed:
            svg.rect(x, y, _LEGEND_SWATCH, _LEGEND_SWATCH, page, border, 1.0, 2, dashed=True)
        else:
            svg.rect(x, y, _LEGEND_SWATCH, _LEGEND_SWATCH, _mix(colors["box"], border, _HEADER_TINT), border,
                     _BORDER_WIDTH, 2)
        svg.text(theme_of(palette, theme).label, _LEGEND_FONT, x + _LEGEND_SWATCH + 6,
                 y + _LEGEND_SWATCH / 2 + metrics.ascent(_LEGEND_FONT) / 2 - 1, colors["text"])

    width, height = round(total_width), round(total_height)
    header = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
              f'viewBox="0 0 {width} {height}">\n<title>UML : {_escape(diagram.name)}</title>\n'
              + (f'<desc>{_escape(description)}</desc>\n' if description else "")
              + f'<rect x="0" y="0" width="{width}" height="{height}" fill="{page}"/>\n')
    return header + "\n".join(svg.parts) + "\n</svg>\n"


def svg_size(svg: str) -> tuple[int, int]:
    """La largeur et la hauteur d'un SVG de `draw_svg`, en pixels, lues dans son ``viewBox``."""
    start = svg.index('viewBox="') + len('viewBox="')
    _x, _y, width, height = svg[start:svg.index('"', start)].split()
    return round(float(width)), round(float(height))


# ---------------------------------------------------------------- the style

_PAD = 10           # inner margin of a box
_LINE_GAP = 3       # space between two lines of members
_ROW_GAP = 46       # vertical gap between two rows of classes
_COLUMN_GAP = 34    # horizontal gap between two classes of a row
_STACK_GAP = 24     # vertical gap between two classes of a stack
_MARGIN = 8         # margin around the diagram
_TEMPLATE_ROOM = 14.0   # the room above a row for the box of a template parameter
_CORNER = 4         # the radius of the corners of a box
_BORDER_WIDTH = 1.6     # the outline of a box, at the colour of its theme
_HEADER_TINT = 0.22     # the share of the colour of the theme in the header of a box
_BODY_TINT = 0.05       # and in its body
_EDGE_WIDTH = 1.3   # the lines of the relations, at the muted ink
_TRIANGLE_SIZE = 11.0   # the length of the triangle of an inheritance; its half base, 0.6 of it
_ARROW_SIZE = 9.0   # the length of an open arrow; its half opening, 0.5 of it
_NEST_RADIUS = 6    # the circle of a nesting
_DIAMOND_LENGTH = 16.0  # the length of the diamond of a composition or an aggregation
_DIAMOND_HALF_WIDTH = 5.0   # and its half width
_END_LABEL_ALONG = 20.0     # a multiplicity or a role: its distance from its end, along the line
_END_LABEL_ASIDE = 5.0      # and its distance from the line, on one side or the other
_DASH = "5 3"       # the dashes of a dependency, of an external class and of a template box
_SLACK = 1.04       # extra width for a fallback font, wider than the measured one
_LEGEND_SWATCH = 14  # the side of a colour square in the legend
_FRAME_CLEAR = 4    # the space between the outer frame and the edge of the diagram
_TAB_AIR = 8        # the space on each side of the name in the tab of a frame
_BLOCK_TITLE_ROOM = 24  # the room of the title of a block, above its first row
# A compact map: its names, the gaps between its columns and between the boxes of a stack.
_COMPACT_NAME_PIXELS = 13
_COMPACT_COLUMN_GAP = 24
_COMPACT_STACK_GAP = 14

# The fonts, one family each: Qt SVG reads a list of families as a single name. Another system
# substitutes its own font, hence the slack on every measured width.
_SANS_FAMILY = "Segoe UI"
_MONO_FAMILY = "Consolas"


@dataclass(frozen=True)
class _Font:
    """Une police du dessin : sa famille mesurée, ses replis, sa taille et son style."""

    family: str
    families: str
    pixels: float
    bold: bool = False
    italic: bool = False


_NAME_FONT = _Font(_SANS_FAMILY, _SANS_FAMILY, 15, bold=True)
# Stereotypes, compartment titles, modules and labels: as large as the members, in italics.
_SMALL_FONT = _Font(_SANS_FAMILY, _SANS_FAMILY, 13, italic=True)
_LEGEND_FONT = _Font(_SANS_FAMILY, _SANS_FAMILY, 13)
# The multiplicities and the roles at the ends of a relation, upright: the multiplicity at the ink of
# the text, the role at the muted ink.
_END_FONT = _Font(_SANS_FAMILY, _SANS_FAMILY, 13)
_MEMBER_FONT = _Font(_MONO_FAMILY, _MONO_FAMILY, 13)
# The name of a frame, in its tab; the title of a block of a map. Both at the muted ink.
_TAB_FONT = _Font(_MONO_FAMILY, _MONO_FAMILY, 11, bold=True)
_BLOCK_FONT = _Font(_SANS_FAMILY, _SANS_FAMILY, 12, bold=True)


# ---------------------------------------------------------------- measures


@dataclass
class _Box:
    """Une classe placée : sa taille, sa position, la hauteur de son en-tête et sa rangée."""

    uml_class: UmlClass
    width: float = 0.0
    height: float = 0.0
    x: float = 0.0
    y: float = 0.0
    header: float = 0.0
    row_bottom: float = 0.0
    next_row_top: float = 0.0
    row: int = 0
    name_pixels: float = 15.0

    def left(self) -> float:
        return self.x

    def right(self) -> float:
        return self.x + self.width

    def top(self) -> float:
        return self.y

    def bottom(self) -> float:
        return self.y + self.height

    def center_x(self) -> float:
        return self.x + self.width / 2


class _Metrics:
    """Les mesures de texte, par les polices du poste qui dessine."""

    def __init__(self) -> None:
        self.__cache: dict[_Font, QFontMetricsF] = {}

    def width(self, text: str, font: _Font) -> float:
        return self.__metrics(font).horizontalAdvance(text) * _SLACK

    def ascent(self, font: _Font) -> float:
        return self.__metrics(font).ascent()

    def line(self, font: _Font) -> float:
        return self.__metrics(font).height() + _LINE_GAP

    def __metrics(self, font: _Font) -> QFontMetricsF:
        if font not in self.__cache:
            qt_font = QFont(font.family)
            qt_font.setPixelSize(round(font.pixels))
            qt_font.setBold(font.bold)
            qt_font.setItalic(font.italic)
            self.__cache[font] = QFontMetricsF(qt_font)
        return self.__cache[font]


def _escape(text: str) -> str:
    """Le texte, ses caractères spéciaux du XML échappés."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _mix(base: str, color: str, amount: float) -> str:
    """La couleur *base* mêlée de *amount* de *color*, en ``#rrggbb``."""
    a = [int(base[index:index + 2], 16) for index in (1, 3, 5)]
    b = [int(color[index:index + 2], 16) for index in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * amount):02x}" for x, y in zip(a, b))


def _member_parts(member: str) -> tuple[str, _Font, bool]:
    """Le texte d'un membre sans ses marques, sa police et s'il est souligné."""
    text, abstract, static = member_marks(member)
    return text, _Font(_MEMBER_FONT.family, _MEMBER_FONT.families, _MEMBER_FONT.pixels, italic=abstract), static


def _split_parameters(text: str) -> list[str]:
    """Les paramètres d'une liste, coupée aux virgules qui ne sont dans aucun crochet, parenthèse ni chaîne.

    Un crochet ou une virgule dans une chaîne, comme le défaut ``"["``, ne compte pas.
    """
    parts, depth, start, quote = [], 0, 0, ""
    for index, character in enumerate(text):
        if quote:
            quote = "" if character == quote else quote
        elif character in "\"'":
            quote = character
        elif character in "([":
            depth += 1
        elif character in ")]":
            depth -= 1
        elif character == "," and depth == 0:
            parts.append(text[start:index].strip())
            start = index + 1
    parts.append(text[start:].strip())
    return parts


def _member_lines(text: str, font: _Font, metrics: _Metrics) -> list[str]:
    """Le texte d'un membre en lignes : une seule s'il tient dans `MAX_MEMBER_WIDTH`.

    Sinon, une opération passe à la ligne entre ses paramètres, chaque
    ligne de suite alignée après la parenthèse ouvrante ; un attribut, avant
    son ``=``.
    """
    if metrics.width(text, font) <= MAX_MEMBER_WIDTH:
        return [text]
    opening, colon = text.find("("), text.find(" : ")
    if opening < 0 or 0 <= colon < opening:  # an attribute: a parenthesis is in its type or its default
        index = text.find(" = ")
        return [text] if index < 0 else [text[:index], "    " + text[index + 1:]]
    depth, closing = 0, len(text) - 1
    for index in range(opening, len(text)):
        depth += {"(": 1, ")": -1}.get(text[index], 0)
        if depth == 0:
            closing = index
            break
    head, tail = text[:opening + 1], text[closing:]
    parameters = _split_parameters(text[opening + 1:closing])
    pieces = [parameter + ("," if index < len(parameters) - 1 else tail) for index, parameter in enumerate(parameters)]
    indent = " " * len(head)
    lines, current = [], head + pieces[0]
    for piece in pieces[1:]:
        if metrics.width(current + " " + piece, font) <= MAX_MEMBER_WIDTH:
            current += " " + piece
        else:
            lines.append(current)
            current = indent + piece
    return lines + [current]


def _heads(uml_class: UmlClass, name_pixels: float = _NAME_FONT.pixels) -> list[tuple[str, _Font, bool]]:
    """Les lignes de l'en-tête : stéréotype, nom, propriétés, module ; chacune dit si elle est secondaire."""
    heads = []
    if uml_class.stereotype:
        heads.append((f"«{uml_class.stereotype}»", _SMALL_FONT, True))
    heads.append((uml_class.name, _Font(_NAME_FONT.family, _NAME_FONT.families, name_pixels, bold=True,
                                        italic=uml_class.abstract), False))
    if uml_class.properties:
        # The properties of the class, under its name, as small as its stereotype (UML 2).
        heads.append((f"{{{uml_class.properties}}}", _SMALL_FONT, True))
    if uml_class.module:
        heads.append((uml_class.module, _SMALL_FONT, True))
    return heads


def _measure(uml_class: UmlClass, metrics: _Metrics, name_pixels: float = _NAME_FONT.pixels) -> _Box:
    """La boîte d'une classe, à sa taille, pas encore placée ; son nom à *name_pixels*."""
    box = _Box(uml_class, name_pixels=name_pixels)
    heads = _heads(uml_class, name_pixels)
    width = max(metrics.width(text, font) for text, font, _muted in heads)
    box.header = 2 * _PAD - _LINE_GAP + sum(metrics.line(font) for _text, font, _muted in heads)
    height = box.header
    for title, members in uml_class.compartments:
        height += _PAD
        if title:
            width = max(width, metrics.width(title, _SMALL_FONT))
            height += metrics.line(_SMALL_FONT)
        for member in members:
            text, font, _static = _member_parts(member)
            for line in _member_lines(text, font, metrics):
                width = max(width, metrics.width(line, font))
                height += metrics.line(font)
    box.width = width + 2 * _PAD
    if uml_class.template:
        # Room for the template box, which overlaps the top right corner.
        box.width += 0.5 * metrics.width(uml_class.template, _MEMBER_FONT)
    box.height = height
    return box


def _end_label_place(text: str, end: tuple[float, float], toward: tuple[float, float], first: bool,
                     metrics: _Metrics, along: float = _END_LABEL_ALONG) -> tuple[float, float]:
    """La gauche et la ligne de base d'une multiplicité ou d'un rôle, près de l'extrémité *end* d'un trait.

    *toward* est le point suivant du trait. Le texte se tient à *along* de
    l'extrémité, le long du trait, et à `_END_LABEL_ASIDE` de lui : la
    multiplicité (*first*) à gauche d'un trait vertical ou au-dessus d'un
    trait horizontal, le rôle de l'autre côté. Le long d'un trait
    horizontal, le texte s'éloigne de la boîte.
    """
    (ex, ey), (tx, ty) = end, toward
    width = metrics.width(text, _END_FONT) / _SLACK
    if abs(tx - ex) < 0.5:  # a vertical line
        y = ey + (along if ty > ey else -along)
        x = ex - _END_LABEL_ASIDE - width if first else ex + _END_LABEL_ASIDE
        return x, y + 5.0
    leftward = tx < ex
    x = ex - along + 8.0 - width if leftward else ex + along - 8.0
    return x, ey - _END_LABEL_ASIDE if first else ey + _END_LABEL_ASIDE + 10.0


# The distances tried for the labels of an end, the first one clear of the frames chosen.
_END_LABEL_ALONGS = (_END_LABEL_ALONG, 26.0, 14.0, 32.0, 38.0, 44.0)


def _clear_along(labels: list[tuple[str, bool]], end: tuple[float, float], toward: tuple[float, float],
                 metrics: _Metrics, obstacles: list[tuple[float, float, float, float]]) -> float:
    """La distance des étiquettes d'une extrémité à celle-ci, le long du trait.

    C'est la première de `_END_LABEL_ALONGS` où aucune ne touche un cadre.
    *labels* donne chaque texte et s'il est une multiplicité ; *obstacles*,
    les traits et les onglets des cadres, en rectangles. Sans distance
    libre, la première.
    """
    for along in _END_LABEL_ALONGS:
        clear = True
        for text, first in labels:
            x, baseline = _end_label_place(text, end, toward, first, metrics, along)
            left, top = x - 1.0, baseline - metrics.ascent(_END_FONT) * 0.75 - 1.0
            right, bottom = x + metrics.width(text, _END_FONT) / _SLACK + 1.0, baseline + 2.0
            if any(left < x1 and x0 < right and top < y1 and y0 < bottom for x0, y0, x1, y1 in obstacles):
                clear = False
                break
        if clear:
            return along
    return _END_LABEL_ALONG


def _template_size(uml_class: UmlClass, metrics: _Metrics) -> tuple[float, float]:
    """La largeur et la hauteur de la boîte du paramètre de type d'une classe."""
    return metrics.width(uml_class.template, _MEMBER_FONT) + 10, metrics.line(_MEMBER_FONT) + 2


def _extent(box: _Box, metrics: _Metrics) -> tuple[float, float, float, float]:
    """Le rectangle d'une boîte, la boîte de son paramètre de type comprise : gauche, haut, droite, bas."""
    top = box.top()
    if box.uml_class.template:
        top -= 0.6 * _template_size(box.uml_class, metrics)[1]
    return box.left(), top, box.right(), box.bottom()


# ---------------------------------------------------------------- the SVG elements


class _Svg:
    """Un document SVG écrit élément par élément."""

    def __init__(self) -> None:
        self.parts: list[str] = []

    def text(self, text: str, font: _Font, x: float, baseline: float, color: str) -> None:
        style = (f"font-family: {font.families}; font-size: {font.pixels:g}px;"
                 + (" font-weight: bold;" if font.bold else "") + (" font-style: italic;" if font.italic else ""))
        self.parts.append(f'<text x="{x:.1f}" y="{baseline:.1f}" fill="{color}" style="{style}">'
                          f'{_escape(text)}</text>')

    def line(self, x1: float, y1: float, x2: float, y2: float, color: str, width: float = 1.0,
             dashed: bool = False) -> None:
        dash = f' stroke-dasharray="{_DASH}"' if dashed else ""
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                          f'stroke-width="{width:g}"{dash}/>')

    def polyline(self, points: list[tuple[float, float]], color: str, dashed: bool = False) -> None:
        dash = f' stroke-dasharray="{_DASH}"' if dashed else ""
        coordinates = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(f'<polyline points="{coordinates}" fill="none" stroke="{color}" '
                          f'stroke-width="{_EDGE_WIDTH:g}"{dash}/>')

    def polygon(self, points: list[tuple[float, float]], color: str, fill: str) -> None:
        coordinates = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(f'<polygon points="{coordinates}" fill="{fill}" stroke="{color}" '
                          f'stroke-width="{_EDGE_WIDTH:g}"/>')

    def rect(self, x: float, y: float, width: float, height: float, fill: str, stroke: str = "none",
             stroke_width: float = 1.0, radius: float = 0.0, dashed: bool = False) -> None:
        dash = f' stroke-dasharray="{_DASH}"' if dashed else ""
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="{radius:g}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width:g}"{dash}/>')

    def path(self, d: str, fill: str) -> None:
        self.parts.append(f'<path d="{d}" fill="{fill}"/>')

    def outline(self, d: str, color: str) -> None:
        self.parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1"/>')

    def circle(self, x: float, y: float, radius: float, color: str, fill: str) -> None:
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:g}" fill="{fill}" stroke="{color}" '
                          f'stroke-width="{_EDGE_WIDTH:g}"/>')


# ---------------------------------------------------------------- layout


@dataclass
class _Frame:
    """Le cadre placé d'un paquet : son rectangle sans l'onglet, la largeur de l'onglet et les cadres qu'il contient."""

    name: str
    x0: float
    y0: float
    x1: float
    y1: float
    tab: float
    frames: list[_Frame]


def _frame(package: UmlPackage, boxes: dict[str, _Box], metrics: _Metrics) -> _Frame:
    """Le cadre d'un paquet, à `FRAME_PAD` de ses classes et des cadres qu'il contient, leurs onglets compris.

    Un onglet ne touche donc jamais le trait du cadre qui l'entoure. Un
    cadre n'est jamais plus étroit que son onglet.
    """
    frames = [_frame(inner, boxes, metrics) for inner in package.packages]
    rects = [_extent(boxes[name], metrics) for name in package.classes]
    rects += [(inner.x0, inner.y0 - TAB_HEIGHT, inner.x1, inner.y1) for inner in frames]
    tab = metrics.width(package.name, _TAB_FONT) + 2 * _TAB_AIR
    x0 = min(rect[0] for rect in rects) - FRAME_PAD
    y0 = min(rect[1] for rect in rects) - FRAME_PAD
    x1 = max(x0 + tab + FRAME_PAD, max(rect[2] for rect in rects) + FRAME_PAD)
    y1 = max(rect[3] for rect in rects) + FRAME_PAD
    return _Frame(package.name, x0, y0, x1, y1, tab, frames)


def _every_frame(frames: list[_Frame]) -> list[_Frame]:
    """Les cadres et tous ceux qu'ils contiennent, l'extérieur d'abord."""
    return [every for frame in frames for every in (frame, *_every_frame(frame.frames))]


def _anchors(source: _Box, target: _Box, source_at: float | None = None,
             target_at: float | None = None) -> tuple[tuple[float, float], tuple[float, float], bool]:
    """Les points de départ et d'arrivée d'un trait entre deux boîtes, et s'il est vertical.

    *source_at* et *target_at*, s'ils sont donnés, placent une extrémité sur
    son côté, en fraction de ce côté.
    """
    if source.bottom() < target.top() or target.bottom() < source.top():
        left, right = max(source.left(), target.left()), min(source.right(), target.right())
        if right - left > 24:
            xa = xb = (left + right) / 2
        else:
            xa, xb = source.center_x(), target.center_x()
        if source_at is not None:
            xa = source.left() + source_at * source.width
        if target_at is not None:
            xb = target.left() + target_at * target.width
        if source.bottom() < target.top():
            return (xa, source.bottom()), (xb, target.top()), True
        return (xa, source.top()), (xb, target.bottom()), True
    ya = yb = (max(source.top(), target.top()) + min(source.bottom(), target.bottom())) / 2
    if source_at is not None:
        ya = source.top() + source_at * source.height
    if target_at is not None:
        yb = target.top() + target_at * target.height
    if source.right() < target.left():
        return (source.right(), ya), (target.left(), yb), False
    return (source.left(), ya), (target.right(), yb), False


# A vertical edge that meets a tab moves to this distance right of it, the air of the name in the tab.
_TAB_CLEAR = 8.0


def _clear_tabs(first: tuple[_Box, tuple[float, float], bool], second: tuple[_Box, tuple[float, float], bool],
                lane: float, tabs: list[tuple[float, float, float, float]]
                ) -> tuple[tuple[float, float], tuple[float, float]]:
    """Les extrémités d'un trait vertical, déplacées pour qu'il ne traverse aucun onglet de cadre.

    *first* et *second* donnent la boîte, l'extrémité et si elle peut
    bouger : une extrémité placée par ``source_at`` ou ``target_at`` reste
    où le client l'a mise. *lane* est la hauteur du palier d'un trait
    coudé ; *tabs*, les onglets des cadres, en rectangles.

    Un onglet est en haut à gauche de son cadre, et le cadre déborde de
    ses classes à gauche : le trait passe donc à droite de l'onglet, à
    `_TAB_CLEAR` de lui, tant qu'il reste dans sa boîte, à `_PAD` de ses
    bords. Un trait droit glisse tout entier s'il reste dans les deux
    boîtes ; sinon, chaque extrémité glisse seule jusqu'au palier, et le
    trait se coude. Une extrémité qui ne peut pas s'écarter reste en place.
    """

    def cleared(x: float, y_from: float, y_to: float) -> float:
        low, high = min(y_from, y_to), max(y_from, y_to)
        while rights := [x1 for x0, y0, x1, y1 in tabs if x0 - 1.0 < x < x1 + 1.0 and y0 < high and low < y1]:
            x = max(rights) + _TAB_CLEAR
        return x

    def inside(x: float, box: _Box) -> bool:
        return x <= box.right() - _PAD

    (box_a, (xa, ya), free_a), (box_b, (xb, yb), free_b) = first, second
    if free_a and free_b and abs(xa - xb) < 0.5:
        x = cleared(xa, ya, yb)
        if inside(x, box_a) and inside(x, box_b):
            return (x, ya), (x, yb)
        if x == xa:
            return (xa, ya), (xb, yb)
    if free_a and inside(x := cleared(xa, ya, lane), box_a):
        xa = x
    if free_b and inside(x := cleared(xb, yb, lane), box_b):
        xb = x
    return (xa, ya), (xb, yb)


def _route(start: tuple[float, float], end: tuple[float, float], vertical: bool,
           lane: float) -> list[tuple[float, float]]:
    """Un trait droit, ou à angles droits quand les deux points ne sont pas alignés.

    Un trait vertical coudé passe à la hauteur *lane*, dans l'espace entre deux rangées.
    """
    (x1, y1), (x2, y2) = start, end
    if vertical and abs(x1 - x2) > 0.5:
        middle = lane
        return [start, (x1, middle), (x2, middle), end]
    if not vertical and abs(y1 - y2) > 0.5:
        middle = (x1 + x2) / 2
        return [start, (middle, y1), (middle, y2), end]
    return [start, end]


@dataclass
class _Layout:
    """Les classes placées d'un diagramme, sa taille, le bas de ses rangées et les titres de ses blocs."""

    boxes: dict[str, _Box]
    width: float
    height: float
    row_bottoms: list[float] = field(default_factory=list)
    titles: list[tuple[str, float]] = field(default_factory=list)


def _place_rows(diagram: UmlDiagram, metrics: _Metrics) -> _Layout:
    """Place les classes rangée par rangée, chaque rangée centrée."""
    # Each cell: a list of boxes, stacked from top to bottom.
    rows = [[[_measure(uml_class, metrics) for uml_class in cell_classes(cell)]
             for cell in row] for row in diagram.rows]
    boxes = {box.uml_class.name: box for row in rows for cell in row for box in cell}
    if diagram.uniform:
        for row in rows:
            for cell in row:
                for box in cell:
                    box.width = max(other.width for other in cell)

    def cell_width(cell: list[_Box]) -> float:
        return max(box.width for box in cell)

    def cell_height(cell: list[_Box]) -> float:
        return sum(box.height for box in cell) + _STACK_GAP * (len(cell) - 1)

    # Place the rows, each one centred; the first row leaves room for a template box.
    template_room = _TEMPLATE_ROOM if any(box.uml_class.template for cell in rows[0] for box in cell) else 0.0
    row_widths = [sum(cell_width(cell) for cell in row) + _COLUMN_GAP * (len(row) - 1) for row in rows]
    total_width = max(row_widths) + 2 * _MARGIN
    y = _MARGIN + template_room
    for row, row_width in zip(rows, row_widths):
        x = (total_width - row_width) / 2
        for cell in row:
            stack_y = y
            for box in cell:
                # Each box of a stack centred in its cell.
                box.x, box.y = x + (cell_width(cell) - box.width) / 2, stack_y
                stack_y += box.height + _STACK_GAP
            x += cell_width(cell) + _COLUMN_GAP
        # The next row leaves room above it for a template box.
        bottom = y + max(cell_height(cell) for cell in row)
        y = bottom + _ROW_GAP + _TEMPLATE_ROOM
        for cell in row:
            for box in cell:
                box.row_bottom, box.next_row_top = bottom, y
    return _Layout(boxes, total_width, y - _ROW_GAP - _TEMPLATE_ROOM + _MARGIN)


def _place_grid(diagram: UmlDiagram, metrics: _Metrics) -> _Layout:
    """Place les classes en grille : les cellules alignées en colonnes, d'une rangée à l'autre.

    Une colonne prend la largeur de ses cellules, et au moins celle que
    donne ``column_widths``. Une cellule prolongée (`SPAN`) s'étend sur
    plusieurs colonnes ; s'il lui manque de la place, la dernière de ses
    colonnes s'élargit, la cellule la plus large d'abord. Les boîtes d'une
    cellule sont centrées dans ses colonnes.
    """
    # A compact map: the names at 13 pixels, the gaps narrower.
    name_pixels, stack_gap = ((_COMPACT_NAME_PIXELS, _COMPACT_STACK_GAP) if diagram.compact
                              else (_NAME_FONT.pixels, _STACK_GAP))
    column_gap = diagram.column_gap or (_COMPACT_COLUMN_GAP if diagram.compact else _COLUMN_GAP)
    # Each cell: its boxes, stacked from top to bottom, its first and its last column.
    rows: list[list[tuple[list[_Box], int, int]]] = []
    for row_index, row in enumerate(diagram.rows):
        cells: list[tuple[list[_Box], int, int]] = []
        for column, cell in enumerate(row):
            if cell == SPAN:
                cells[-1] = (cells[-1][0], cells[-1][1], column)
                continue
            stack = [_measure(uml_class, metrics, name_pixels) for uml_class in cell_classes(cell)]
            for box in stack:
                box.row = row_index
            cells.append((stack, column, column))
        rows.append(cells)
    filled = [cell for row in rows for cell in row if cell[0]]
    boxes = {box.uml_class.name: box for stack, _first, _last in filled for box in stack}

    def cell_width(stack: list[_Box]) -> float:
        return max(box.width for box in stack)

    def cell_height(stack: list[_Box]) -> float:
        return sum(box.height for box in stack) + stack_gap * (len(stack) - 1)

    columns = max(len(row) for row in diagram.rows)
    widths = [minimum or 0.0 for minimum in diagram.column_widths]
    widths += [0.0] * (columns - len(widths))
    for stack, first, last in filled:
        if first == last:
            widths[first] = max(widths[first], cell_width(stack))
    for stack, first, last in sorted((cell for cell in filled if cell[1] != cell[2]),
                                     key=lambda cell: -cell_width(cell[0])):
        room = sum(widths[first:last + 1]) + column_gap * (last - first)
        widths[last] += max(0.0, cell_width(stack) - room)
    if diagram.uniform:
        for stack, first, last in filled:
            if first == last:
                for box in stack:
                    box.width = widths[first]
    lefts = [_MARGIN + sum(widths[:column]) + column_gap * column for column in range(columns)]

    titles = dict(diagram.blocks)
    placed_titles: list[tuple[str, float]] = []
    row_bottoms: list[float] = []
    template_room = _TEMPLATE_ROOM if any(box.uml_class.template for stack, _first, _last in rows[0]
                                          for box in stack) else 0.0
    y = _MARGIN + template_room
    for row_index, row in enumerate(rows):
        if row_index in titles:
            placed_titles.append((titles[row_index], y))
            y += _BLOCK_TITLE_ROOM
        for stack, first, last in row:
            left, right = lefts[first], lefts[last] + widths[last]
            stack_y = y
            for box in stack:
                box.x, box.y = (left + right - box.width) / 2, stack_y
                stack_y += box.height + stack_gap
        bottom = y + max((cell_height(stack) for stack, _first, _last in row if stack), default=0.0)
        gap = diagram.row_gaps[row_index] if row_index < len(diagram.row_gaps) else None
        y = bottom + (_ROW_GAP + _TEMPLATE_ROOM if gap is None else gap)
        row_bottoms.append(bottom)
        for stack, _first, _last in row:
            for box in stack:
                box.row_bottom, box.next_row_top = bottom, y
    return _Layout(boxes, lefts[-1] + widths[-1] + _MARGIN, row_bottoms[-1] + _MARGIN, row_bottoms, placed_titles)
