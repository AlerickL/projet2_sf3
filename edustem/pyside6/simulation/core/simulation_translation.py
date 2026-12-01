"""La traduction des widgets du moteur de simulation et de Simulab, et le choix de la langue d'une application.

Les widgets de `edustem.pyside6.simulation.widgets` écrivent leurs textes en anglais, par
``tr()`` : le panneau de commande, et Simulab (sa fenêtre, ses onglets et la base de ses
panneaux). Les panneaux de Simulab rangés à côté de leur exemple, celui des balles et celui du
trafic, en font autant. `SIMULATION_TRANSLATION` décrit leurs fichiers de traduction, dans
``simulation/translations`` : ``simulation_fr.ts`` et ``simulation_fr.qm``. Les fenêtres des
exemples, elles, restent en anglais.

`install_translations` met une application dans une langue. Elle charge la traduction de Qt,
celle des widgets d'edustem, celle des widgets du moteur, puis celles qu'on lui donne, comme
celle de chaque panneau d'un projet. Une application l'appelle au démarrage, après avoir créé son `QApplication` et avant
sa fenêtre : ::

    app = QApplication(sys.argv)
    install_translations(QLocale(QLocale.Language.French), app)

Après un changement des textes des widgets, on refait les fichiers, depuis le dossier
``new/sf3``, puis on traduit les textes nouveaux du ``.ts`` et on relance : ::

    python -m edustem.pyside6.simulation.core.simulation_translation

Dépendances locales : `core/translation_files.py` (`TranslationFile`, `update_and_report`) et
`core/widgets_translation.py` (`WIDGETS_TRANSLATION`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QObject, QTranslator

from ...core.translation_files import TranslationFile, update_and_report
from ...core.widgets_translation import WIDGETS_TRANSLATION

_SIMULATION_ROOT: Final[Path] = Path(__file__).resolve().parents[1]
_EXAMPLES: Final[Path] = _SIMULATION_ROOT / "examples"

SIMULATION_TRANSLATION: Final[TranslationFile] = TranslationFile(
    directory=_SIMULATION_ROOT / "translations", name="simulation",
    sources=(_SIMULATION_ROOT / "widgets",
             _EXAMPLES / "bouncing_balls" / "q_bouncing_balls_panel.py",
             _EXAMPLES / "traffic" / "q_traffic_panel.py"))
"""Les fichiers de traduction des widgets du moteur et de Simulab, en français."""


def install_translations(locale: QLocale, application: QObject,
                         *projects: TranslationFile) -> list[QTranslator]:
    """Met l'interface dans la langue de *locale* : textes et écriture des nombres.

    *locale* devient la langue par défaut des widgets (`QLocale.setDefault`) : les boîtes
    numériques écrivent alors « 1,20 » en français. Puis la fonction charge les traductions de Qt
    (les boutons des dialogues), des widgets d'edustem, des widgets du moteur et de Simulab, et
    enfin celles de *projects*, dans l'ordre, chacune si elle existe pour cette langue. Pour
    l'anglais, aucune ne s'applique : les textes restent ceux du code.

    À appeler après la création de l'application, avant celle de la fenêtre : un widget lit ses
    textes traduits à sa construction.

    Args:
        locale: La langue de l'interface, comme ``QLocale(QLocale.Language.French)``, ou
            ``QLocale.system()`` pour suivre le système.
        application: L'application, qui garde les traducteurs en vie.
        *projects: Les fichiers de traduction propres à l'application, comme ceux de chacun de
            ses panneaux. Aucun par défaut.

    Returns:
        Les traducteurs installés : de zéro à trois, plus un par fichier de *projects* chargé.
    """
    QLocale.setDefault(locale)
    translators: list[QTranslator] = []
    qt = QTranslator(application)
    if qt.load(locale, "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        QCoreApplication.installTranslator(qt)
        translators.append(qt)
    else:
        qt.deleteLater()
    files = (WIDGETS_TRANSLATION, SIMULATION_TRANSLATION) + projects
    for file in files:
        translator = file.install(locale, application)
        if translator is not None:
            translators.append(translator)
    return translators


if __name__ == "__main__":
    update_and_report(SIMULATION_TRANSLATION)
