"""Présentation commune des tableaux des pages annexes (« Prérequis », « Glossaire »).

Plomberie : les tableaux ne portent que des classes (`ANNEX_TABLE_CLASS`,
`SECTION_ROW_CLASS`) ; la feuille de style qui les met en forme est tirée de
la palette de la fenêtre. Elle suit donc le thème du système, clair ou
sombre, sans couleur propre : un rehaussement modeste, par des nuances du
texte sur le fond.
"""

from __future__ import annotations

from PySide6.QtGui import QColor, QPalette

# The class of an annex table, and of a section row inside it.
ANNEX_TABLE_CLASS = "annex"
SECTION_ROW_CLASS = "section"


def annex_style_sheet(palette: QPalette) -> str:
    """La feuille de style des tableaux annexes, en bloc `<style>`, pour cette palette.

    L'en-tête est en gras, souligné d'un trait marqué ; une rangée de
    section a un fond à peine teinté ; chaque rangée est séparée de la
    suivante par un trait léger. Un espace sépare le tableau du texte qui
    le précède.
    """
    text = palette.color(QPalette.ColorRole.WindowText)
    background = palette.color(QPalette.ColorRole.Window)
    strong_line = _blend(text, background, 0.45).name()
    light_line = _blend(text, background, 0.15).name()
    section_fill = _blend(text, background, 0.07).name()
    return (
        "<style>"
        f"table.{ANNEX_TABLE_CLASS} {{ margin-top: 10px; margin-bottom: 6px; }}"
        f"table.{ANNEX_TABLE_CLASS} th {{ text-align: left; font-weight: bold; padding: 5px; "
        f"border-bottom: 2px solid {strong_line}; }}"
        f"table.{ANNEX_TABLE_CLASS} td {{ padding: 5px; vertical-align: top; "
        f"border-bottom: 1px solid {light_line}; }}"
        f"tr.{SECTION_ROW_CLASS} td {{ background-color: {section_fill}; font-weight: bold; }}"
        "</style>"
    )


# ====== Private ======

def _blend(foreground: QColor, background: QColor, fraction: float) -> QColor:
    """La couleur `foreground` posée sur `background` avec l'opacité `fraction`, de 0 à 1."""
    return QColor(round(background.red() + (foreground.red() - background.red()) * fraction),
                  round(background.green() + (foreground.green() - background.green()) * fraction),
                  round(background.blue() + (foreground.blue() - background.blue()) * fraction))
