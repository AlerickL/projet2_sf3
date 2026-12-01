"""Lecture de la liste commune des prérequis (`learning_app/assets/prerequis.md`).

Plomberie : le moteur en tire la page « Prérequis » d'une application, et
les tests la liste des classes supposées connues. Le document reste la
seule source : aucune entrée n'est recopiée dans le code.
"""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import NamedTuple

from .annex_style import ANNEX_TABLE_CLASS, SECTION_ROW_CLASS

PREREQUISITES_PATH = Path(__file__).resolve().parents[1] / "assets" / "prerequis.md"


def prerequisite_entries() -> dict[str, str]:
    """Toutes les entrées du document, dans l'ordre : clé → description (Markdown).

    La clé est le texte en gras de la puce, sans accents graves
    (« QSlider », « signaux et slots »).
    """
    return {key: entry.description for key, entry in _entries().items()}


def prerequisites_table_html(chapter_prerequisites: Sequence[tuple[str, Sequence[str]]]) -> str:
    """La grille de la page « Prérequis », en HTML simple ; vide sans aucune clé.

    Une rangée par prérequis : son nom, sa description, et le chapitre qui
    l'emploie en premier. Les rangées sont groupées par catégorie du
    document (Python, Qt : classes…), dans l'ordre du document ; dans une
    catégorie, par chapitre, puis dans l'ordre du document. Le tableau ne
    porte que des classes : sa mise en forme vient de
    `annex_style.annex_style_sheet`.

    Args:
        chapter_prerequisites: Pour chaque chapitre, dans l'ordre : son
            libellé dans la grille, et les clés qu'il déclare.

    Raises:
        KeyError: Une clé n'est pas dans le document.
    """
    entries = _entries()
    key_order = list(entries)
    rows: list[tuple[int, int, str, str]] = []
    for chapter_index, (chapter_label, keys) in enumerate(chapter_prerequisites):
        for key in keys:
            entries[key]  # KeyError on an unknown key
            rows.append((chapter_index, key_order.index(key), key, chapter_label))
    if not rows:
        return ""

    section_order = list(dict.fromkeys(entry.section for entry in entries.values()))
    rows.sort(key=lambda row: (section_order.index(entries[row[2]].section), row[0], row[1]))
    cells: list[str] = []
    current_section = None
    for _chapter_index, _key_index, key, chapter_label in rows:
        entry = entries[key]
        if entry.section != current_section:
            current_section = entry.section
            cells.append(f"<tr class='{SECTION_ROW_CLASS}'><td colspan='3'>{html.escape(current_section)}</td></tr>")
        cells.append(f"<tr><td><b>{_inline_html(entry.written)}</b></td>"
                     f"<td>{_inline_html(entry.description)}</td>"
                     f"<td>{html.escape(chapter_label)}</td></tr>")
    header = "<tr><th>Prérequis</th><th>Ce qu'il faut savoir</th><th>À partir du chapitre</th></tr>"
    return f"<table class='{ANNEX_TABLE_CLASS}' width='100%' cellspacing='0'>{header}{''.join(cells)}</table>"


def check_prerequisite_keys(keys: Sequence[str]) -> None:
    """Vérifie que chaque clé existe dans le document, et n'y figure qu'une fois dans `keys`.

    Raises:
        KeyError: Une clé est inconnue.
        ValueError: Une clé est répétée.
    """
    entries = _entries()
    for key in keys:
        if key not in entries:
            raise KeyError(f"unknown prerequisite {key!r}: add it to {PREREQUISITES_PATH.name}")
    repeated = sorted({key for key in keys if list(keys).count(key) > 1})
    if repeated:
        raise ValueError(f"prerequisites declared twice: {repeated}")


# ====== Private ======

class _Entry(NamedTuple):
    """Une entrée du document : sa clé telle qu'écrite, sa description, sa catégorie."""

    written: str
    description: str
    section: str


_ENTRY_PATTERN = re.compile(r"^- \*\*(.+?)\*\*\s*:\s*(.*)$")
_SECTION_PATTERN = re.compile(r"^## (.+)$")

@cache
def _entries() -> dict[str, _Entry]:
    """Clé → entrée, lues une fois dans le document."""
    entries: dict[str, _Entry] = {}
    current_key = ""
    current_section = ""
    for line in PREREQUISITES_PATH.read_text(encoding="utf-8").splitlines():
        section_match = _SECTION_PATTERN.match(line)
        if section_match:
            current_section = section_match.group(1).strip()
            current_key = ""
            continue
        match = _ENTRY_PATTERN.match(line)
        if match:
            written, description = match.groups()
            current_key = written.replace("`", "")
            if current_key in entries:
                raise ValueError(f"duplicate prerequisite {current_key!r} in {PREREQUISITES_PATH.name}")
            entries[current_key] = _Entry(written, description.strip(), current_section)
        elif current_key and line.startswith("  ") and line.strip():
            entry = entries[current_key]
            entries[current_key] = entry._replace(description=f"{entry.description} {line.strip()}")
        else:
            current_key = ""
    return entries


def _inline_html(markdown: str) -> str:
    """Le Markdown d'une entrée en HTML : les accents graves deviennent `<code>`."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(markdown, quote=False))
