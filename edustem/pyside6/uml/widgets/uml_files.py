"""Les fichiers d'un diagramme UML : son SVG clair et sombre, et leurs PNG à l'échelle 1 et 2.

`write_diagram` dessine un diagramme dans ses deux variantes et écrit, dans
un dossier donné, un fichier SVG par variante, puis deux PNG par variante,
à l'échelle 1 et 2 (``@2x``). Une application Qt affiche les PNG : un
`QLabel` rastérise un SVG à l'échelle 1, puis l'agrandit sur un écran à
haute densité, et son texte devient flou. Avec ``@2x``, Qt choisit lui-même
la version qui convient à l'écran.

Les fichiers se nomment ``<nom>-<variante>.svg`` et
``<nom>-<variante><suffixe>.png``, le suffixe venant de `PNG_SCALES`.

Un SVG garde les fins de ligne de l'ancien fichier du même nom (`write_svg`).
Sous Windows, git extrait les SVG en CRLF (``core.autocrlf``). Réécrit en
LF, un fichier au contenu inchangé serait marqué modifié.

Le rendu des PNG passe par `QSvgRenderer`, du module ``QtSvg`` : c'est ce
qui place ce module dans la couche ``widgets``.

Dépendances locales : le modèle (`uml_model`, pour `UmlDiagram`, la palette
et les variantes) et le dessin (`uml_svg`, pour `draw_svg` et
`svg_size`).
"""

from __future__ import annotations

import os
import sys
from collections.abc import Mapping
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from ..gui.uml_model import VARIANTS, UmlDiagram, UmlPalette
from ..gui.uml_svg import draw_svg, svg_size

# The scales of the PNG files of a diagram, and their suffix: Qt picks "@2x" for a screen above 1.
PNG_SCALES: dict[int, str] = {1: "", 2: "@2x"}


def svg_file(folder: Path, name: str, variant: str) -> Path:
    """Le fichier SVG d'un diagramme dans *folder*, dans la variante ``light`` ou ``dark``."""
    return folder / f"{name}-{variant}.svg"


def png_file(folder: Path, name: str, variant: str, scale: int = 1) -> Path:
    """Un fichier PNG d'un diagramme dans *folder*, dans une variante, à l'échelle *scale* (clé de `PNG_SCALES`)."""
    return folder / f"{name}-{variant}{PNG_SCALES[scale]}.png"


def render_png(svg: str, scale: int = 1) -> QImage:
    """L'image d'un SVG de `draw_svg`, à l'échelle *scale* : sa taille multipliée par *scale*."""
    width, height = svg_size(svg)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    image = QImage(width * scale, height * scale, QImage.Format.Format_RGB32)
    image.fill(0xFFFFFFFF)  # covered by the page of the SVG
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    renderer.render(painter, QRectF(0, 0, width * scale, height * scale))
    painter.end()
    return image


def write_svg(path: Path, svg: str) -> None:
    """Écrit le texte *svg* dans *path*, en UTF-8, avec les fins de ligne de l'ancien fichier du même nom.

    Les lignes de *svg* finissent par ``\\n``, comme celles de `draw_svg`.
    Elles s'écrivent en ``\\r\\n`` si l'ancien fichier en contient, en
    ``\\n`` sinon, un fichier neuf compris. Une régénération ne marque ainsi
    modifiés que les fichiers dont le contenu change, que git les ait
    extraits en CRLF ou en LF.
    """
    newline = "\r\n" if path.is_file() and b"\r\n" in path.read_bytes() else "\n"
    path.write_text(svg, encoding="utf-8", newline=newline)


def write_diagram(diagram: UmlDiagram, folder: Path, palette: UmlPalette | None = None, *,
                  description: str = "", scales: Mapping[int, str] = PNG_SCALES) -> list[Path]:
    """Écrit les deux variantes d'un diagramme dans *folder*, en SVG puis en PNG, et rend les fichiers écrits.

    *palette* et *description* vont à `draw_svg`. *scales* choisit les
    échelles des PNG, parmi celles de `PNG_SCALES` ; vide, aucun PNG n'est
    écrit. Le dossier est créé au besoin ; un fichier du même nom est
    remplacé, et aucun autre n'est touché. Les SVG s'écrivent par
    `write_svg` : en UTF-8, avec les fins de ligne de l'ancien fichier.
    """
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for variant in VARIANTS:
        svg = draw_svg(diagram, variant, palette, description)
        path = svg_file(folder, diagram.name, variant)
        write_svg(path, svg)
        written.append(path)
        for scale in scales:
            png = png_file(folder, diagram.name, variant, scale)
            render_png(svg, scale).save(str(png), "PNG", 0)  # 0: the strongest compression
            written.append(png)
    return written


def offscreen_application() -> QApplication:
    """L'application Qt du processus, créée sans affichage au besoin, pour dessiner hors de toute fenêtre.

    Sans application, `QFontMetricsF` ne mesure rien. La plateforme
    ``offscreen`` est choisie, sauf si l'environnement en nomme une autre.
    Sous Windows, elle reçoit aussi le dossier des polices du système :
    sans lui, elle dessine des carrés.

    Une application qui existe déjà est rendue telle quelle, et
    l'environnement n'est pas touché : la base des polices se charge au
    premier texte mesuré, et un ``QT_QPA_FONTDIR`` posé après coup
    changerait les polices des autres widgets du processus, comme ceux
    d'une suite de tests.
    """
    application = QApplication.instance()
    if isinstance(application, QApplication):
        return application
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if Path(r"C:\Windows\Fonts").is_dir():
        os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
    return QApplication(sys.argv)
