"""Cas de test des panneaux de Simulab : l'application Qt, l'arrêt des panneaux et la vérification de leur contrat.

`PanelTestCase` remplace `unittest.TestCase` dans les tests d'un panneau
dérivé de `QSimulationPanel`. Il crée l'application Qt, arrête les moteurs
après chaque test, attend sur la boucle d'événements, vérifie le panneau
par `checkPanel` et signale son coût d'affichage par `checkPanelCost`.

Dépendances locales : `panel_check` (les vérifications) et
`q_simulation_panel` (la base des panneaux).
"""

from __future__ import annotations

import os
import sys
import time
import unittest
import warnings
from collections.abc import Callable
from typing import Any, override

from PySide6.QtCore import QCoreApplication, QEventLoop
from PySide6.QtWidgets import QApplication

from .panel_check import checkPanel, checkPanelCost
from .q_simulation_panel import QSimulationPanel

class PanelTestCase(unittest.TestCase):
    """Cas de test d'un panneau de Simulab.

    Un panneau demande trois soins qu'un `unittest.TestCase` ne prend pas.
    Sa construction exige une `QApplication`. Son moteur tourne dans un fil,
    qu'il faut arrêter à la fin du test. Ce moteur livre ses instantanés par
    la boucle d'événements, qu'il faut faire tourner pour les recevoir. Une
    classe de test qui dérive de `PanelTestCase` plutôt que de
    `unittest.TestCase` reçoit ces trois soins, et une assertion qui
    vérifie le panneau contre le contrat de sa base : ::

        class PendulumPanelTest(PanelTestCase):

            def testFollowsTheContract(self) -> None:
                panel = self.track(QPendulumPanel())
                self.assertFollowsContract(panel, changes={"gravity": 3.7}, viewChanges={"showTrace": False})

            def testFirstSnapshot(self) -> None:
                panel = self.track(QPendulumPanel())
                self.assertTrue(self.waitUntil(lambda: panel.engine().lastSnapshot() is not None))

    .. rubric:: L'application

    Avant le premier test de chaque classe, `PanelTestCase` crée la
    `QApplication` si elle n'existe pas encore. Qt n'en admet qu'une par
    processus : elle sert ensuite à tous les tests et n'est jamais détruite.
    Elle utilise la plateforme ``offscreen``, sauf si la variable
    d'environnement ``QT_QPA_PLATFORM`` en nomme une autre. Aucune fenêtre
    n'apparaît donc à l'écran pendant les tests.

    .. rubric:: L'arrêt des panneaux

    Chaque panneau construit dans un test passe par `track`. Après le test,
    son moteur est arrêté par `QSimulationPanel.shutdown`, puis sa
    destruction est demandée, par `QObject.deleteLater`. Sans cet arrêt, le
    fil du moteur survit au test. Une classe
    de test qui redéfinit `~unittest.TestCase.setUp` ou
    `~unittest.TestCase.tearDown` appelle celle de la base, par
    ``super()``.

    .. rubric:: L'attente

    Le moteur calcule dans son fil et livre ses instantanés dans le fil de
    l'interface, par la boucle d'événements. Un test qui attend un
    instantané, ou l'effet d'une commande, appelle `waitUntil`, qui fait
    tourner cette boucle jusqu'à ce qu'une condition soit vraie. Il n'attend
    jamais un délai fixe : trop court sur une machine chargée, trop long
    partout ailleurs.

    .. rubric:: Le contrat

    `assertFollowsContract` appelle `checkPanel` et fait échouer le test
    si une règle est enfreinte. Le message d'échec liste chaque règle, une
    par ligne. Comme pour `checkPanel`, *changes* donne des paramètres
    différents de ceux de départ, si la simulation en a, et *viewChanges*
    des options d'affichage différentes, si le panneau en a.

    .. rubric:: Le coût

    `warnAboutCost` appelle `checkPanelCost`, qui compte pendant une
    marche d'une seconde les causes connues du coût d'affichage : une
    étiquette changée à chaque instantané, une mise en page qui sort du
    panneau, un minuteur qui tourne onglet caché. Elle émet une phrase par
    cause, comme un avertissement, sans faire échouer le test : un panneau
    coûteux reste un panneau valide. ::

        def testCost(self) -> None:
            self.warnAboutCost(self.track(QPendulumPanel()))

    See Also:
        `checkPanel`, `checkPanelCost`, `QSimulationPanel`,
        `~edustem.pyside6.simulab.core.simulation_check.checkSimulation`.
    """

    @classmethod
    @override
    def setUpClass(cls) -> None:
        if QApplication.instance() is None:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            QApplication(sys.argv)

    @override
    def setUp(self) -> None:
        self.__panels: list[QSimulationPanel[Any]] = []

    @override
    def tearDown(self) -> None:
        for panel in self.__panels:
            panel.shutdown()
            panel.deleteLater()
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)

    def track[P: QSimulationPanel[Any]](self, panel: P) -> P:
        """Retient *panel* pour l'arrêter et demander sa destruction après le test.

        Args:
            panel: le panneau, tout juste construit.

        Returns:
            Le même panneau, pour l'écrire ``panel = self.track(QPendulumPanel())``.
        """
        self.__panels.append(panel)
        return panel

    def waitUntil(self, condition: Callable[[], bool], timeoutMs: int = 5000) -> bool:
        """Fait tourner la boucle d'événements jusqu'à ce que *condition* soit vraie.

        Le résultat se passe à `~unittest.TestCase.assertTrue`, pour que le
        test échoue si le délai expire.

        Les événements de l'utilisateur, clavier et souris, restent en file
        pendant l'attente : ils sont traités après elle. Un clic pendant un
        test lancé depuis une interface ne change donc pas cette interface
        sous le test.

        Args:
            condition: une fonction sans argument, appelée entre deux tours
                de la boucle.
            timeoutMs: le délai au bout duquel l'attente cesse, en
                millisecondes. Cinq secondes laissent de la marge à une
                machine chargée.

        Returns:
            La dernière valeur de *condition*, donc ``False`` si le délai
            a expiré avant qu'elle soit vraie.
        """
        deadline = time.monotonic() + timeoutMs / 1000.0
        while not condition():
            if time.monotonic() > deadline:
                return condition()
            QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents, 20)
            time.sleep(0.001)
        return True

    def assertFollowsContract(self, panel: QSimulationPanel[Any], changes: dict[str, object] | None = None,
                              viewChanges: dict[str, object] | None = None) -> None:
        """Vérifie *panel* par `checkPanel` et fait échouer le test si une règle est enfreinte.

        Args:
            panel: le panneau à vérifier.
            changes: des paramètres partiels, aux noms des champs et en
                unités du modèle, dont chaque valeur diffère de la valeur
                courante ; ``None`` si la simulation n'a pas de paramètres.
            viewChanges: des options d'affichage partielles, dont chaque
                valeur diffère de la valeur courante ; ``None`` si le
                panneau n'en a pas.

        Raises:
            AssertionError: une règle au moins est enfreinte. Le message
                les liste, une par ligne.
        """
        problems = checkPanel(panel, changes=changes, viewChanges=viewChanges)
        if problems:
            rules = "\n".join(f"- {problem}" for problem in problems)
            self.fail(f"{type(panel).__name__} breaks the contract of QSimulationPanel:\n{rules}")

    def warnAboutCost(self, panel: QSimulationPanel[Any]) -> list[str]:
        """Vérifie *panel* par `checkPanelCost` et émet un avertissement par cause de coût trouvée.

        Chaque phrase devient un `UserWarning`, émis par `warnings.warn` et
        précédé du nom de la classe du panneau. Le test continue et ne
        dépend pas de ces avertissements : `unittest` les affiche dans sa
        sortie, une fois chacun. Pour en faire des échecs, on vérifie plutôt le
        résultat : ``self.assertEqual(self.warnAboutCost(panel), [])``.

        La vérification fait tourner le moteur pendant une seconde. Elle
        demande un panneau sans parent et caché, dont le moteur est arrêté.

        Args:
            panel: le panneau à vérifier.

        Returns:
            Les avertissements de `checkPanelCost`, sans le nom de la
            classe ; une liste vide si aucun.
        """
        found = checkPanelCost(panel)
        for warning in found:
            warnings.warn(f"{type(panel).__name__}: {warning}", UserWarning, stacklevel=2)
        return found
