"""Tests of the French translation of the pendulum panel (`chain_pendulum_translation.py`).

Simulab and its minimal panels come from edustem, with their translation, tested there
(`edustem/pyside6/simulation/widgets/tests/test_simulation_translation.py`). Here: the translation files of the
panel must follow the sources and translate every text, and `install_translations`, given them, turns the
pendulum panel into French.

Run (from new/sf3, with the project venv):
    python -m unittest projects.p2.gui.chain_pendulum.tests.test_chain_pendulum_translation -v
"""

from __future__ import annotations

import unittest
from typing import override

from PySide6.QtCore import QCoreApplication, QLocale

from edustem.pyside6.core.translation_files import tools_available
from edustem.pyside6.simulation.core.simulation_translation import install_translations
from edustem.pyside6.simulation.widgets import PanelTestCase

from ..chain_pendulum_translation import CHAIN_PENDULUM_TRANSLATION
from ..q_chain_pendulum_panel import QChainPendulumPanel

French = QLocale(QLocale.Language.French, QLocale.Country.Canada)
English = QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)


class ChainPendulumTranslationFilesTests(unittest.TestCase):

    @unittest.skipUnless(tools_available(), "the tools of PySide6 are not installed")
    def testFilesFollowTheSourcesAndTranslateEveryText(self) -> None:
        self.assertEqual(CHAIN_PENDULUM_TRANSLATION.problems(), [])

    def testSourcesAreThePendulumPanelOnly(self) -> None:
        names = {path.name for path in CHAIN_PENDULUM_TRANSLATION.source_files()}
        self.assertIn("q_chain_pendulum_panel.py", names)
        self.assertNotIn("q_simulab_window.py", names, "Simulab is translated by edustem")
        self.assertFalse(any(name.startswith("test_") for name in names))


class InstallTranslationsTests(PanelTestCase):
    """install_translations with the files of the panel: each test removes its translators and the default locale."""

    @override
    def setUp(self) -> None:
        super().setUp()
        application = QCoreApplication.instance()
        assert application is not None, "PanelTestCase creates the application"
        self.application = application
        self.previousLocale = QLocale()
        self.addCleanup(QLocale.setDefault, self.previousLocale)

    def install(self, locale: QLocale) -> int:
        translators = install_translations(locale, self.application, CHAIN_PENDULUM_TRANSLATION)
        for translator in translators:
            self.addCleanup(QCoreApplication.removeTranslator, translator)
        return len(translators)

    def pendulumTitle(self) -> str:
        panel = self.track(QChainPendulumPanel())
        return panel.shortTitle()

    def testFrenchTranslatesThePendulumAndSimulab(self) -> None:
        self.assertEqual(self.install(French), 4, "Qt, the widgets, the simulation widgets and the panel")
        self.assertEqual(self.pendulumTitle(), "Pendule à N nœuds")
        self.assertEqual(QCoreApplication.translate("QSimulabWindow", "&File"), "&Fichier")

    def testEnglishKeepsTheTextsOfTheCode(self) -> None:
        self.install(English)
        self.assertEqual(self.pendulumTitle(), "N-node pendulum")


if __name__ == "__main__":
    unittest.main()
