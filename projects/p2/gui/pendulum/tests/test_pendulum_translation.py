"""Tests de la traduction française du panneau du pendule (``translations/pendulum_translation.py``).

Simulab et ses panneaux minimaux viennent d'edustem, avec leur traduction,
testée là-bas
(``edustem/pyside6/simulab/widgets/tests/test_simulab_translation.py``).
Ici : les fichiers de traduction du panneau suivent les sources et
traduisent chaque texte, et `installTranslations`, qui les reçoit, met le
panneau du pendule en français.

Lancement, depuis sf3, avec le venv du projet :
    python -m unittest projects.p2.gui.pendulum.tests.test_pendulum_translation -v
"""

from __future__ import annotations

import unittest
from typing import override

from PySide6.QtCore import QCoreApplication, QLocale

from edustem.pyside6.core.translation_files import tools_available
from edustem.pyside6.simulab.core.simulab_translation import installTranslations
from edustem.pyside6.simulab.widgets import PanelTestCase

from ..translations.pendulum_translation import PendulumTranslation
from ..q_pendulum_panel import QPendulumPanel

French = QLocale(QLocale.Language.French, QLocale.Country.Canada)
English = QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)


class PendulumTranslationFilesTests(unittest.TestCase):

    @unittest.skipUnless(tools_available(), "the tools of PySide6 are not installed")
    def testFilesFollowTheSourcesAndTranslateEveryText(self) -> None:
        self.assertEqual(PendulumTranslation.problems(), [])

    def testSourcesAreThePendulumPanelOnly(self) -> None:
        names = {path.name for path in PendulumTranslation.source_files()}
        self.assertIn("q_pendulum_panel.py", names)
        self.assertNotIn("q_simulab_window.py", names, "Simulab is translated by edustem")
        self.assertFalse(any(name.startswith("test_") for name in names))


class InstallTranslationsTests(PanelTestCase):
    """`installTranslations` avec les fichiers du panneau ; chaque test retire ses traducteurs et sa locale."""

    @override
    def setUp(self) -> None:
        super().setUp()
        application = QCoreApplication.instance()
        assert application is not None, "PanelTestCase creates the application"
        self.application = application
        self.previousLocale = QLocale()
        self.addCleanup(QLocale.setDefault, self.previousLocale)

    def install(self, locale: QLocale) -> int:
        translators = installTranslations(locale, self.application, PendulumTranslation)
        for translator in translators:
            self.addCleanup(QCoreApplication.removeTranslator, translator)
        return len(translators)

    def pendulumTitle(self) -> str:
        panel = self.track(QPendulumPanel())
        return panel.shortTitle()

    def testFrenchTranslatesThePendulumAndSimulab(self) -> None:
        self.assertEqual(self.install(French), 4, "Qt, the widgets, the simulation widgets and the panel")
        self.assertEqual(self.pendulumTitle(), "Pendule")
        self.assertEqual(QCoreApplication.translate("QSimulabWindow", "&File"), "&Fichier")

    def testEnglishKeepsTheTextsOfTheCode(self) -> None:
        self.install(English)
        self.assertEqual(self.pendulumTitle(), "Pendulum")


if __name__ == "__main__":
    unittest.main()
