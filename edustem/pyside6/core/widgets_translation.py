"""La traduction des widgets d'edustem, comme la barre segmentée.

Les widgets de `edustem.pyside6.widgets` écrivent leurs textes en anglais, par ``tr()``.
`WIDGETS_TRANSLATION` décrit leurs fichiers de traduction, dans ``widgets/translations`` :
``widgets_fr.ts`` et ``widgets_fr.qm``. Seuls les widgets nommés dans ses sources sont traduits,
pour l'instant `QSegmentedBar` seule. Un widget s'y ajoute par son module, dans
``_TRANSLATED_WIDGETS``, quand tous ses textes ont leur traduction.

Une application charge la traduction au démarrage, après avoir créé son `QApplication` : ::

    app = QApplication(sys.argv)
    WIDGETS_TRANSLATION.install(QLocale(QLocale.Language.French), app)

Après un changement des textes des widgets, on refait les fichiers, depuis le dossier
``new/sf3``, puis on traduit les textes nouveaux du ``.ts`` et on relance : ::

    python -m edustem.pyside6.core.widgets_translation

Dépendances locales : `translation_files` (`TranslationFile`, `update_and_report`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from .translation_files import TranslationFile, update_and_report

_WIDGETS_ROOT: Final[Path] = Path(__file__).resolve().parents[1] / "widgets"

# The modules whose texts are translated, each one with every text translated.
_TRANSLATED_WIDGETS: Final[tuple[str, ...]] = ("q_segmented_bar.py",)

WIDGETS_TRANSLATION: Final[TranslationFile] = TranslationFile(
    directory=_WIDGETS_ROOT / "translations", name="widgets",
    sources=tuple(_WIDGETS_ROOT / module for module in _TRANSLATED_WIDGETS))
"""Les fichiers de traduction des widgets d'edustem, en français."""


if __name__ == "__main__":
    update_and_report(WIDGETS_TRANSLATION)
