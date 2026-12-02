"""Notion 3.2 : tester la simulation du trafic, sans moteur, puis sa vue, sans fil.

La notion écrit les tests du lecteur, la classe `TrafficTests`, un
`unittest.TestCase` dont les méthodes suivent la convention de Qt, comme
la simulation qu'ils éprouvent, et les lance dans le
guide : une `unittest.TestSuite`, un `unittest.TestResult`, un verdict par
test dans la lecture. Le nom de ce module ne commence pas par ``test_`` :
la découverte des tests du dépôt ne lance pas `TrafficTests`.

Étapes couvertes : récapitulatif de `Traffic` ; le contrat
(`checkSimulation()`) dans un test ; les invariants ; un cas connu, sans
hasard ; la trajectoire rejouée ; une valeur refusée (`assertRaises()`) ; la
vue, avec un moteur sans fil. L'étape « À vous » lance tous les tests sur
une variante fautive de la simulation.

Code propre à la notion, au niveau du module : `TrafficTests`, et trois
variantes fautives exprès, `CrashingTraffic`, `SpeedingTraffic` et
`UnseededTraffic`.

Chaque étape est une méthode de `QTopicTestsTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import unittest
from typing import override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_check import checkSimulation
from ...simulab.core.simulation_contract import Simulation
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.traffic import Traffic, TrafficParameters
from ..common.doc_urls import edustem_doc_url, numpy_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout

# Python's documentation of unittest: the TestCase methods, TestSuite and TestResult.
_UnittestUrl = "https://docs.python.org/3/library/unittest.html"
_AssertRaisesUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.assertRaises"
_TestResultUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestResult"
_AddCleanupUrl = "https://docs.python.org/3/library/unittest.html#unittest.TestCase.addCleanup"

# What each faulty variant breaks, and the tests that see it (checked: VERIFICATIONS.md, section 5).
_VariantsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Choix</th><th>La faute</th><th>Les tests qui échouent</th></tr>"
    "<tr><td><code>Traffic</code></td><td>aucune : l'exemple</td><td>aucun</td></tr>"
    "<tr><td><code>CrashingTraffic</code></td><td>oublie la règle 2 : une voiture ne freine plus "
    "devant celle qui la précède</td><td>les invariants, le cas connu</td></tr>"
    "<tr><td><code>SpeedingTraffic</code></td><td>oublie le plafond de la règle 1 : les vitesses "
    "dépassent la vitesse maximale</td><td>les invariants, le cas connu, la circulation "
    "libre</td></tr>"
    "<tr><td><code>UnseededTraffic</code></td><td>tire son hasard d'un générateur créé une seule "
    "fois, que <code>reset()</code> ne recrée pas</td><td>le contrat, par ses changements, et la "
    "trajectoire rejouée</td></tr>"
    "</table>"
)


class TrafficTests(unittest.TestCase):
    """Les tests du lecteur : la simulation sans moteur, puis sa vue sans fil."""

    def __init__(self, methodName: str = "runTest", trafficClass: type[Traffic] = Traffic) -> None:
        """Prépare le test nommé *methodName* pour la classe *trafficClass*."""
        super().__init__(methodName)
        self.trafficClass = trafficClass  # Traffic, ou une variante à éprouver

    @classmethod
    def setUpClass(cls) -> None:
        """Crée l'application Qt si aucune n'existe encore : la vue en a besoin."""
        cls.app = QApplication.instance() or QApplication([])

    def testFollowsTheContract(self) -> None:
        """La simulation respecte le contrat, paramètres changés compris.

        Elle le respecte sans voiture, avec une seule, et sur une route pleine.
        """
        changes = {"maxSpeed": 3, "slowdown": 0.5}
        for count in (0, 1, 80, 400):
            traffic = self.trafficClass(TrafficParameters(count=count))
            self.assertEqual(checkSimulation(traffic, changes=changes), [])

    def testInvariantsHold(self) -> None:
        """À chaque pas : aucune collision, vitesses permises, file dans l'ordre."""
        traffic = self.trafficClass()
        p = traffic.parameters()
        roadLength, count, maxSpeed = p.roadLength, p.count, p.maxSpeed
        for _ in range(500):
            traffic.step()
            state = traffic.frozenState()
            # une voiture par case : autant de cases distinctes que de voitures
            self.assertEqual(len(np.unique(state.positions)), count)
            self.assertTrue(((state.speeds >= 0) & (state.speeds <= maxSpeed)).all())
            # personne ne dépasse : les cases libres, voiture par voiture,
            # font le tour une seule fois
            gaps = (np.roll(state.positions, -1) - state.positions - 1) % roadLength
            self.assertEqual(gaps.sum(), roadLength - count)

    def testKnownSpeeds(self) -> None:
        """Les règles 1 à 3 sur quatre voitures, aux probabilités 0 et 1.

        Les vitesses attendues sont calculées à la main.
        """
        speeds = np.array([0, 4, 5, 3])
        gaps = np.array([3, 1, 9, 0])
        never = np.array([False, False, False, False])
        always = np.array([True, True, True, True])
        # personne ne ralentit au hasard
        steady = self.trafficClass(TrafficParameters(slowdown=0.0))
        self.assertEqual(
            steady.nextSpeeds(speeds, gaps, never).tolist(), [1, 1, 5, 0]
        )
        # chaque voiture qui roule ralentit
        dawdling = self.trafficClass(TrafficParameters(slowdown=1.0))
        self.assertEqual(
            dawdling.nextSpeeds(speeds, gaps, always).tolist(), [0, 0, 4, 0]
        )

    def testFreeFlowWithoutSlowdown(self) -> None:
        """Sans ralentissement, avec de la place : chaque voiture roule au maximum."""
        parameters = TrafficParameters(count=20, slowdown=0.0)
        traffic = self.trafficClass(parameters)
        for _ in range(10):
            traffic.step()
        self.assertEqual(
            traffic.frozenState().speeds.tolist(), [parameters.maxSpeed] * 20
        )

    def testResetReplaysTheTrajectory(self) -> None:
        """Après chaque reset(), cinquante pas mènent au même état."""
        traffic = self.trafficClass()
        runs = []
        for _ in range(2):
            traffic.reset()
            for _ in range(50):
                traffic.step()
            runs.append(traffic.frozenState().positions.tolist())
        self.assertEqual(runs[0], runs[1])

    def testRejectsInvalidParameters(self) -> None:
        """Une probabilité hors de [0, 1] et trop de voitures lèvent ValueError."""
        with self.assertRaises(ValueError):
            TrafficParameters(slowdown=1.5)
        with self.assertRaises(ValueError):
            TrafficParameters(count=401, roadLength=400)

    def testViewReceivesEachStep(self) -> None:
        """Un moteur sans fil livre à la vue l'instantané de chaque pas.

        La livraison se fait sans attente.
        """
        view = QTrafficView()
        engine = QSimulationEngine(self.trafficClass(), threaded=False)
        # le moteur est arrêté à la fin du test, même si une assertion échoue
        self.addCleanup(engine.shutdown)
        engine.snapshotReady.connect(view.showSnapshot)
        engine.stepOnce()
        # traite les événements en attente jusqu'à la livraison du pas 1,
        # dix passages au plus
        for _ in range(10):
            QApplication.processEvents()
            if view.snapshot() is not None and view.snapshot().stepCount == 1:
                break
        self.assertIsNotNone(view.snapshot())
        self.assertEqual(view.snapshot().stepCount, 1)


class CrashingTraffic(Traffic):
    """Fautive exprès : sans la règle 2, une voiture rattrape celle qui la précède."""

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        speeds = np.minimum(speeds + 1, self.parameters().maxSpeed)
        # la faute : aucune règle 2, la vitesse ignore les cases libres devant
        slowed = dawdle & (speeds > 0)
        speeds[slowed] -= 1
        return speeds


class SpeedingTraffic(Traffic):
    """Fautive exprès : oublie le plafond de la règle 1.

    Les vitesses dépassent alors la vitesse maximale.
    """

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        speeds = speeds + 1  # la faute : aucun plafond
        speeds = np.minimum(speeds, gaps)
        slowed = dawdle & (speeds > 0)
        speeds[slowed] -= 1
        return speeds


class UnseededTraffic(Traffic):
    """Fautive exprès : tire son hasard d'un générateur créé une seule fois.

    La méthode reset() ne le recrée pas.
    """

    def __init__(self, parameters: TrafficParameters = TrafficParameters()) -> None:
        super().__init__(parameters)
        # la faute : créé ici, jamais dans reset()
        self.__rng = np.random.default_rng(parameters.seed)

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        # le masque reçu est remplacé par un tirage du générateur jamais recréé
        dawdle = self.__rng.random(len(speeds)) < self.parameters().slowdown
        return super().nextSpeeds(speeds, gaps, dawdle)


class QTopicTestsTab(QWidget):
    """Onglet de la notion 3.2 : tester la simulation du trafic, puis sa vue, dans un unittest.TestCase.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        readout: La lecture sous la zone de contenu (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        variantCombo: La liste des simulations à éprouver, chaque choix
            portant une classe.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Tester la simulation"
    TabToolTip = "unittest.TestCase : le contrat, des invariants, un cas connu, la trajectoire rejouée, la vue sans fil"
    RecommendedPanelWidth = 740
    Objective = (
        "Vérifier la simulation sans moteur, dans un unittest.TestCase : contre le contrat, des "
        "invariants, un cas connu, la trajectoire rejouée et une valeur refusée, puis tester la vue "
        "avec un moteur sans fil."
    )
    KeyConcepts = [
        "Le premier test vérifie le contrat, sans en recopier les règles.",
        "Un invariant se vérifie à chaque pas, sur une longue marche.",
        "Une méthode de règles se teste seule, sur un cas calculé à la main, sans hasard.",
        "La vérification du contrat ne compare que l'état initial : la trajectoire rejouée demande "
        "son propre test.",
        "Une valeur refusée se teste aussi.",
        "Un moteur sans fil rend le test de la vue sûr : aucune attente, aucune course entre les "
        "fils.",
    ]
    KeyApis = [
        "checkSimulation", "Traffic.nextSpeeds", "Traffic.reset", "TrafficParameters",
        "QSimulationEngine.isThreaded", "QSimulationEngine.stepOnce",
        "QSimulationView.snapshot", "unittest.TestCase", "unittest.TestCase.assertRaises",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.readout = QReadoutLabel()
        # The control of the « À vous » step: created once, hidden, connected by connectControls().
        self.controls = QControlPanel()
        self.variantCombo = self.controls.addComboBox("Simulation", [
            ("Traffic", Traffic), ("CrashingTraffic", CrashingTraffic),
            ("SpeedingTraffic", SpeedingTraffic), ("UnseededTraffic", UnseededTraffic),
        ])

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)
        contentLayout.addStretch(1)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)

    def _resetState(self) -> None:
        """Remet la liste à son choix de départ, sans connexion, et vide la lecture."""
        self.controls.resetControls()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def _trafficOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def runTests(self, trafficClass: type[Traffic], testNames: list[str]) -> None:
        """Lance les tests nommés de TrafficTests sur une classe de simulation.

        Écrit ensuite un verdict par test.
        """
        tests = [TrafficTests(testName, trafficClass) for testName in testNames]
        result = unittest.TestResult()
        unittest.TestSuite(tests).run(result)
        failed = [test for test, _ in result.failures + result.errors]
        self.readout.setText(
            "\n".join(
                f"{testName} ... {'FAIL' if test in failed else 'ok'}"
                for testName, test in zip(testNames, tests)
            )
        )

    def runContractTest(self) -> None:
        """Lance le test du contrat sur Traffic."""
        self.runTests(Traffic, ["testFollowsTheContract"])

    def runInvariantTest(self) -> None:
        """Lance le test des invariants sur Traffic."""
        self.runTests(Traffic, ["testInvariantsHold"])

    def runKnownCaseTest(self) -> None:
        """Lance les deux tests des cas connus sur Traffic."""
        self.runTests(Traffic, ["testKnownSpeeds", "testFreeFlowWithoutSlowdown"])

    def runTrajectoryTest(self) -> None:
        """Lance le test de la trajectoire rejouée sur Traffic."""
        self.runTests(Traffic, ["testResetReplaysTheTrajectory"])

    def runRejectionTest(self) -> None:
        """Lance le test des valeurs refusées sur Traffic."""
        self.runTests(Traffic, ["testRejectsInvalidParameters"])

    def runViewTest(self) -> None:
        """Lance le test de la vue sur Traffic."""
        self.runTests(Traffic, ["testViewReceivesEachStep"])

    def connectControls(self) -> None:
        """Relie la liste au slot qui lance tous les tests sur la simulation choisie."""
        self.variantCombo.currentIndexChanged.connect(self.testChosenVariant)

    @Slot()
    def testChosenVariant(self) -> None:
        """Lance tous les tests de TrafficTests sur la simulation choisie."""
        self.runTests(self.variantCombo.currentData(), [
            "testFollowsTheContract", "testInvariantsHold", "testKnownSpeeds",
            "testFreeFlowWithoutSlowdown", "testResetReplaysTheTrajectory",
            "testRejectsInvalidParameters", "testViewReceivesEachStep",
        ])

    def _exploreBrokenTraffic(self) -> None:
        """Connecte la liste, la révèle, puis lance les tests sur le choix de départ."""
        self.connectControls()
        self.controls.reveal()
        self.testChosenVariant()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Tests = TrafficTests
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : la simulation du trafic",
                explanation=(
                    "Rien de nouveau : la simulation de la notion 3.1. Son plan rappelle le contrat, "
                    "implémenté (<code>dt</code>, <code>reset()</code>, <code>step()</code>, "
                    "<code>frozenState()</code>), la méthode de règles <code>nextSpeeds()</code>, et "
                    "la configuration qu'elle propose. Ses paramètres sont déclarés dans "
                    "<code>TrafficParameters</code> (notion 3.1)."
                    "<br><br>Cette notion la vérifie sans moteur, par des tests : du code qui "
                    "appelle la simulation et compare ce qu'elle rend à ce qui est attendu. Les "
                    "tests s'écrivent avec le module <code>unittest</code> de Python. Le guide les "
                    "lance lui-même, et écrit le verdict de chacun dans la lecture."
                ),
                run=self._trafficOnly,
                codeSource=(Outline(Traffic),),
                references=[("Traffic", edustem_doc_url(Traffic))],
            ),
            QStepWalkthrough.Step(
                title="Le contrat d'abord : checkSimulation() dans un test",
                explanation=(
                    "La classe <code>TrafficTests</code> hérite de <code>unittest.TestCase</code>. Son plan "
                    "montre ses tests : chaque méthode dont le nom commence par <code>test</code> "
                    "en est un. Ses noms suivent la convention de Qt, en <i>camelCase</i>, comme le "
                    "code de la simulation qu'elle éprouve : <code>testFollowsTheContract()</code>. "
                    "La classe hérite pourtant de <code>unittest.TestCase</code>, qui n'est pas de "
                    "Qt : un test qui éprouve un code du moteur suit la convention de ce code (notion "
                    "1.1, étape « checkSimulation() »). Un test "
                    "réussit s'il se termine sans exception ; une assertion fausse le fait "
                    "échouer. La méthode <code>setUpClass()</code> prépare l'application Qt dont la vue a "
                    "besoin (étape « Tester la vue sans fil »)."
                    "<br><br><b>Une commodité du guide.</b> Le constructeur reçoit le nom du test "
                    "à lancer, comme celui de <code>TestCase</code> (<code>\"runTest\"</code> est "
                    "le nom par défaut de <code>unittest</code>), plus la classe de simulation à "
                    "éprouver, <code>Traffic</code> par défaut. Chaque test crée sa simulation par "
                    "<code>self.trafficClass(…)</code>, qui reçoit des paramètres comme "
                    "<code>Traffic</code>. L'étape « À vous » s'en sert pour éprouver "
                    "des variantes fautives avec les mêmes tests. Hors du guide, ce constructeur "
                    "est inutile : la classe ne redéfinit pas <code>__init__</code>, et chaque test "
                    "crée directement <code>Traffic(…)</code>."
                    "<br><br>Le premier test vérifie le contrat par "
                    "<code>checkSimulation()</code> (notion 1.1), sans en recopier les règles, "
                    "dans quatre cas : aucune voiture, une seule, la route par défaut, et la route "
                    "pleine. Il passe aussi des changements, <code>changes</code> (notion 2.1) : "
                    "une vitesse maximale de 3 et une probabilité de 0,5. La fonction vérifie alors "
                    "qu'après ces changements, <code>reset()</code> donne l'état d'une simulation "
                    "neuve construite avec eux, puis qu'après quelques pas les deux états restent "
                    "égaux. La méthode <code>assertEqual(a, b)</code> échoue si les deux valeurs diffèrent. "
                    "Sur la route pleine, aucune voiture ne bouge ; la fonction "
                    "<code>checkSimulation()</code> exige pourtant que l'état change en cinq pas. Il change : l'historique gagne "
                    "un rang par pas, et <code>head</code> et <code>filled</code> avancent."
                    "<br><br><b>Lancer des tests.</b> La méthode <code>runTests()</code> crée un test par nom, "
                    "les réunit dans une <code>unittest.TestSuite</code>, une suite de tests, et "
                    "la lance. Un <code>unittest.TestResult</code> recueille le résultat : ses "
                    "listes <code>failures</code> et <code>errors</code> donnent des couples (test, "
                    "trace), pour un test qui a échoué par une assertion, ou par une autre "
                    "exception. La lecture donne un verdict par test, <code>ok</code> ou "
                    "<code>FAIL</code>, comme la sortie de <code>unittest</code>."
                    "<br><br>Hors du guide, les tests vont dans un fichier "
                    "<code>test_traffic.py</code>, et la ligne de commande les lance, comme ceux "
                    "de l'exemple : <code>python -m unittest</code> (notion 2.3)."
                ),
                run=self.runContractTest,
                codeSource=(Outline(Tests, complete=["__init__", "testFollowsTheContract"]), self.runTests,
                            self.runContractTest),
                references=[
                    ("checkSimulation", edustem_doc_url(Simulation, checkSimulation)),
                    ("unittest.TestResult", _TestResultUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les invariants",
                explanation=(
                    "Un <b>invariant</b> est une propriété qui doit rester vraie à chaque pas, "
                    "quoi que fasse le hasard. Le test fait cinq cents pas, plus que les 300 rangs "
                    "de l'historique, et en vérifie trois après chacun :"
                    "<ul>"
                    "<li>aucune collision : une voiture par case. La fonction <code>np.unique(a)</code> rend "
                    "les valeurs distinctes d'un tableau ; il y en a autant que de voitures ;</li>"
                    "<li>des vitesses permises, entre 0 et la vitesse maximale. "
                    "La méthode <code>all()</code> rend vrai si tous les éléments du masque le sont ;</li>"
                    "<li>l'ordre de la file gardé. Les cases libres devant chaque voiture se "
                    "calculent comme dans <code>step()</code> (notion 3.1). Si personne ne "
                    "dépasse, elles font ensemble un seul tour de l'anneau : leur somme vaut le "
                    "nombre de cases moins le nombre de voitures. Une voiture qui en dépasse une "
                    "autre ajouterait un tour.</li>"
                    "</ul>"
                    "La méthode <code>assertTrue(x)</code> échoue si <code>x</code> est faux. Le nombre de "
                    "voitures conservé se vérifie avec le premier invariant."
                ),
                run=self.runInvariantTest,
                codeSource=(Tests.testInvariantsHold, self.runInvariantTest),
                references=[("numpy.unique", numpy_doc_url("unique"))],
            ),
            QStepWalkthrough.Step(
                title="Un cas connu, sans hasard",
                explanation=(
                    "La méthode <code>nextSpeeds()</code> reçoit le masque du hasard en argument : elle se "
                    "teste donc sans hasard, sur quatre voitures calculées à la main. "
                    "Les variables <code>never</code> et <code>always</code> sont des masques, faux ou vrais "
                    "partout. Chacun va avec la probabilité qui lui correspond, 0 ou 1 : le masque "
                    "et la probabilité disent la même chose. L'étape « À vous » montre une "
                    "variante qui tire son propre hasard, et pour laquelle ce choix compte."
                    "<br><br>Sans ralentissement, chaque vitesse suit les règles 1 et 2 :"
                    "<ul>"
                    "<li>0 accélère à 1, et 3 cases libres le permettent : 1 ;</li>"
                    "<li>4 accélère à 5, mais une seule case est libre : 1 ;</li>"
                    "<li>5 reste à 5, la vitesse maximale, et 9 cases le permettent : 5 ;</li>"
                    "<li>3 accélère à 4, mais aucune case n'est libre : 0.</li>"
                    "</ul>"
                    "Avec le ralentissement partout, la règle 3 retire une case à chaque voiture "
                    "qui roule : [0, 0, 4, 0]. À cette probabilité, une voiture arrêtée le reste."
                    "<br><br>Le second test vérifie un comportement d'ensemble : sans "
                    "ralentissement, vingt voitures espacées de 20 cases atteignent toutes la "
                    "vitesse maximale en dix pas."
                ),
                run=self.runKnownCaseTest,
                codeSource=(Tests.testKnownSpeeds, Tests.testFreeFlowWithoutSlowdown,
                            self.runKnownCaseTest),
                references=[("Traffic.nextSpeeds", edustem_doc_url(Traffic, "nextSpeeds"))],
            ),
            QStepWalkthrough.Step(
                title="La trajectoire rejouée après reset()",
                explanation=(
                    "Sans changements, la fonction <code>checkSimulation()</code> compare l'état "
                    "juste après <code>reset()</code>, pas ce qui suit. Or, dans le trafic, le hasard "
                    "ne sert que dans <code>step()</code> (notion 3.1). Un générateur créé une seule "
                    "fois passerait donc cette vérification, et seule la trajectoire changerait "
                    "d'une réinitialisation à l'autre. Avec <code>changes</code>, la fonction fait "
                    "quelques pas et pourrait le voir (étape « À vous ») ; un test dédié le dit "
                    "clairement, sans dépendre des changements choisis."
                    "<br><br>Ce test la vérifie : deux fois de suite, <code>reset()</code>, "
                    "cinquante pas, puis les positions. Les deux listes doivent être égales. Le "
                    "contrat demande que <code>reset()</code> restaure tout l'état initial : le "
                    "générateur du hasard en fait partie."
                ),
                run=self.runTrajectoryTest,
                codeSource=(Tests.testResetReplaysTheTrajectory, self.runTrajectoryTest),
                references=[("Traffic.reset", edustem_doc_url(Traffic, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Une valeur refusée : assertRaises()",
                explanation=(
                    "Les paramètres refusent une valeur invalide par <code>ValueError</code>, dès "
                    "leur construction, par <code>__post_init__()</code> (notion 3.1). Ce refus se "
                    "teste aussi. "
                    "L'instruction <code>with self.assertRaises(ValueError):</code> ouvre un bloc qui doit lever "
                    "cette exception : le test échoue si le bloc se termine sans elle. Deux cas : "
                    "une probabilité de 1,5, et une voiture de plus que de cases. Le test n'a pas "
                    "besoin de simulation : il éprouve la classe des paramètres."
                ),
                run=self.runRejectionTest,
                codeSource=(Tests.testRejectsInvalidParameters, self.runRejectionTest),
                references=[("unittest.TestCase.assertRaises", _AssertRaisesUrl)],
            ),
            QStepWalkthrough.Step(
                title="Tester la vue sans fil : threaded=False",
                explanation=(
                    "La vue se teste avec un vrai moteur. Avec un fil, le test devrait attendre "
                    "la livraison sans savoir combien de temps, et le résultat dépendrait d'une "
                    "course entre les deux fils. Le mode sans fil, <code>threaded=False</code> "
                    "(notion 1.2), garde la simulation dans le fil de l'interface : chaque "
                    "commande s'exécute à un passage dans la boucle d'événements de ce fil."
                    "<br><br><b>L'application Qt.</b> Une vue ne se crée pas sans application Qt. "
                    "La méthode <code>setUpClass()</code>, que <code>unittest</code> appelle une fois avant "
                    "les tests de la classe, en crée une si aucune n'existe : "
                    "<code>QApplication.instance()</code> rend l'application existante, ou "
                    "<code>None</code>, et <code>or</code> prend alors <code>QApplication([])</code>. "
                    "Le décorateur <code>@classmethod</code> fait recevoir la classe, <code>cls</code>, et non "
                    "une instance : l'application, rangée dans <code>cls.app</code>, vit aussi "
                    "longtemps que la classe. Dans le guide, elle existe déjà."
                    "<br><br><b>Le test.</b> Le moteur n'a pas de parent : "
                    "<code>self.addCleanup(engine.shutdown)</code> fait appeler "
                    "<code>shutdown()</code> à la fin du test, même si une assertion échoue. Le "
                    "test branche la vue, puis demande un pas par <code>stepOnce()</code>. "
                    "La méthode <code>QApplication.processEvents()</code> traite les événements en attente, "
                    "puis rend la main. La demande de pas, la publication de l'instantané, puis sa "
                    "livraison passent chacune par la boucle d'événements : le nombre d'appels "
                    "nécessaires dépend du moteur. Le test boucle donc jusqu'à la condition "
                    "attendue, la vue qui a reçu l'instantané du pas 1, que rend "
                    "<code>view.snapshot()</code>, une méthode de la base des vues (notion 2.2). "
                    "Une borne de dix "
                    "passages l'empêche de tourner sans fin. Sur la machine de mise au point, deux "
                    "suffisent. La méthode <code>assertIsNotNone()</code> échoue proprement si rien n'est arrivé, au "
                    "lieu d'une erreur sur <code>None</code>."
                    "<br><br>Les tests de l'exemple font de même pour sa fenêtre, "
                    "<code>QTrafficWindow(threaded=False)</code>, qui transmet <code>threaded</code> "
                    "à son moteur. La notion 3.3 lit cette fenêtre."
                ),
                run=self.runViewTest,
                codeSource=(Tests.setUpClass, Tests.testViewReceivesEachStep, self.runViewTest),
                references=[
                    ("QSimulationEngine.isThreaded", edustem_doc_url(QSimulationEngine, "isThreaded")),
                    ("unittest.TestCase.addCleanup", _AddCleanupUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : un défaut dans la simulation",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Simulation » "
                    "(<code>self.variantCombo</code>), propose quatre classes : "
                    "<code>currentData()</code> rend la classe choisie. La première, "
                    "<code>Traffic</code>, est le choix de départ. À chaque choix, le slot "
                    "<code>testChosenVariant()</code> lance tous les tests de "
                    "<code>TrafficTests</code> sur cette classe."
                    "<br><br>Les trois autres sont des variantes fautives exprès. Chacune hérite "
                    "de <code>Traffic</code> et redéfinit <code>nextSpeeds()</code>, le point "
                    "d'extension de la notion 3.1 :<br>" + _VariantsTable +
                    "<br><br>La variante <code>UnseededTraffic</code> remplace le masque reçu par "
                    "le tirage d'un générateur privé, créé dans son constructeur : "
                    "<code>reset()</code> ne le recrée jamais. Sans changements, "
                    "<code>checkSimulation()</code> ne la verrait pas. Avec les changements du "
                    "test du contrat, elle compare l'état après cinq pas à celui d'une simulation "
                    "neuve, et le générateur jamais recréé la trahit. La lecture n'en dit que "
                    "<code>FAIL</code>. Appelée seule, la fonction rendrait une phrase qui suppose une "
                    "copie d'un paramètre, la cause la plus fréquente de cet écart ; ici, la cause est "
                    "le générateur. Le test de la trajectoire nomme la faute directement : on écrit "
                    "les deux."
                    "<br><br>Choisissez chaque variante, lisez quels tests échouent, puis "
                    "revenez à <code>Traffic</code>."
                ),
                run=self._exploreBrokenTraffic,
                codeSource=(self.connectControls, self.testChosenVariant, CrashingTraffic, SpeedingTraffic,
                            UnseededTraffic),
                references=[("Comment unittest organise les tests", _UnittestUrl)],
            ),
        ]
