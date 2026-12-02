"""La traduction française du panneau du pendule : ses fichiers, à côté de ce module.

Simulab, sa fenêtre et ses panneaux minimaux viennent d'edustem
(`edustem.pyside6.simulab.widgets` et `edustem.pyside6.simulab.examples`), avec leur traduction. Le panneau du
pendule, lui, écrit ses textes d'interface en anglais, par ``tr()``.
`PendulumTranslation` décrit ses fichiers de traduction, rangés à côté de
ce module dans ``translations/`` : ``pendulum_fr.ts`` et ``pendulum_fr.qm``.
Les textes viennent du dossier du panneau, ``gui/pendulum/``, hors de ses
tests.

``projects/p2/__main__.py`` passe `PendulumTranslation` à
`installTranslations` d'edustem, qui charge aussi les traductions de Qt, des
widgets d'edustem et de Simulab. Un panneau qui passe par ``tr()`` range sa
traduction de la même façon, dans le sous-dossier ``translations/`` de son
propre dossier.

Après un changement des textes du panneau, on refait les fichiers, depuis le
dossier ``sf3``, puis on traduit les textes nouveaux du ``.ts`` et on
relance : ::

    python -m projects.p2.gui.pendulum.translations.pendulum_translation

Dépendances locales : `TranslationFile` et `update_and_report` d'edustem.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from edustem.pyside6.core.translation_files import TranslationFile, update_and_report

_TranslationDirectory: Final[Path] = Path(__file__).resolve().parent
_PanelDirectory: Final[Path] = _TranslationDirectory.parent

PendulumTranslation: Final[TranslationFile] = TranslationFile(
    directory=_TranslationDirectory, name="pendulum", sources=(_PanelDirectory,))
"""Les fichiers de traduction du panneau du pendule, en français."""


if __name__ == "__main__":
    update_and_report(PendulumTranslation)
