"""La traduction française du panneau du pendule à N nœuds : ses fichiers, à côté de ce module.

Simulab, sa fenêtre et ses panneaux minimaux viennent d'edustem
(`edustem.pyside6.simulation.widgets`), avec leur traduction. Le panneau du
pendule, lui, écrit ses textes d'interface en anglais, par ``tr()``.
`CHAIN_PENDULUM_TRANSLATION` décrit ses fichiers de traduction, rangés à côté
de ce module : ``chain_pendulum_fr.ts`` et ``chain_pendulum_fr.qm``. Les
textes viennent de ce dossier, hors de ses tests.

``projects/p2/__main__.py`` passe `CHAIN_PENDULUM_TRANSLATION` à
`install_translations` d'edustem, qui charge aussi les traductions de Qt, des
widgets d'edustem et de Simulab. Un panneau qui passe par ``tr()`` range sa
traduction de la même façon, dans son propre dossier.

Après un changement des textes du panneau, on refait les fichiers, depuis le
dossier ``new/sf3``, puis on traduit les textes nouveaux du ``.ts`` et on
relance : ::

    python -m projects.p2.gui.chain_pendulum.chain_pendulum_translation

Dépendances locales : `TranslationFile` et `update_and_report` d'edustem.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from edustem.pyside6.core.translation_files import TranslationFile, update_and_report

_PANEL_DIRECTORY: Final[Path] = Path(__file__).resolve().parent

CHAIN_PENDULUM_TRANSLATION: Final[TranslationFile] = TranslationFile(
    directory=_PANEL_DIRECTORY, name="chain_pendulum", sources=(_PANEL_DIRECTORY,))
"""Les fichiers de traduction du panneau du pendule, en français."""


if __name__ == "__main__":
    update_and_report(CHAIN_PENDULUM_TRANSLATION)
