"""Notion 3.3 : changer les paramètres du trafic pendant la marche, puis ce qui reste à modify().

La page assemble l'application du trafic (notion 3.1), puis change ses
paramètres par le moteur : un champ en direct par `changeParameters()`,
la lecture des paramètres demandés, une valeur refusée pendant l'appel, un
champ qui recrée l'état (métadonnée `reset`), des paramètres entiers par
`setParameters()`. Elle finit par ce qui reste à `modify()` : une action,
qui n'est pas un paramètre, et le piège de la capture d'une variable. Le
code de l'exemple montré est celui des slots de `QTrafficWindow`.

Étapes couvertes : récapitulatif, l'application du trafic ; un paramètre en
direct ; les paramètres demandés (`parameters()`, `defaultParameters()`,
`parametersChanged`) ; une valeur refusée ; un paramètre qui recrée l'état ;
des paramètres entiers (`setParameters()`, `restoreDefaultParameters()`,
`restoreDefaults()`) ; une action par `modify()` ; le piège de la capture
d'une variable ; son remède, une valeur par appel. L'étape « À vous »
relie trois contrôles aux paramètres.

Code propre à la notion, au niveau du module : `BrakingTraffic`, le trafic
avec une action, et `brakeModification()`, une fonction qui rend une
modification.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, arrête
et détruit les moteurs, puis remplace la vue par une vue neuve, créée par
la méthode montrée `createView()`.

Chaque étape est une méthode de `QTopicModifyTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.q_traffic_window import QTrafficWindow
from ...simulab.examples.traffic.traffic import Traffic
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# Python's documentation: when a lambda reads the variables it uses (late binding).
_LateBindingUrl = "https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result"

# What the engine does with new parameters, in each run state, from the docstring of QSimulationEngine.
_ParametersTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>État de marche du moteur</th><th>Seuls des champs en direct changent</th>"
    "<th>Un champ <code>reset</code> change</th></tr>"
    "<tr><td>Arrêté</td><td>il les retient, puis publie un instantané</td><td>il les retient, "
    "puis réinitialise : il publie l'état initial et émet <code>simulationReset</code></td></tr>"
    "<tr><td>En marche</td><td>il les retient ; ils agissent au pas suivant</td><td>il les "
    "retient, puis réinitialise : le moteur passe à l'arrêt</td></tr>"
    "<tr><td>Erreur</td><td colspan='2'>il les retient seulement : le prochain "
    "<code>reset()</code> part de ces paramètres (notion 3.6)</td></tr>"
    "</table>"
)


class BrakingTraffic(Traffic):
    """Le trafic, et une action : un coup de frein qui arrête net une voiture."""

    def brake(self, car: int) -> None:
        """Fait freiner la voiture *car* au prochain pas : sa vitesse tombe à 0."""
        if car < 0:
            raise ValueError(f"car must be non-negative, got {car}")
        self.__braking = car

    def brakingCar(self) -> int:
        """Rend la voiture qui freinera au prochain pas, ou -1."""
        return self.__braking

    @override
    def reset(self) -> None:
        super().reset()
        self.__braking = -1  # un coup de frein en attente fait partie de l'état

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        speeds = super().nextSpeeds(speeds, gaps, dawdle)
        if 0 <= self.__braking < len(speeds):
            speeds[self.__braking] = 0
        self.__braking = -1
        return speeds


def brakeModification(car: int) -> Callable[[BrakingTraffic], None]:
    """Rend une modification qui fait freiner la voiture *car*.

    La valeur est capturée à cet appel.
    """
    return lambda traffic: traffic.brake(car)


class QTopicModifyTab(QWidget):
    """Onglet de la notion 3.3 : changer les paramètres du trafic pendant la marche.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur du trafic, créé par le récapitulatif, ou None
            avant lui.
        requestedCar: La voiture que l'interface garde, dans les étapes du
            piège et du remède, ou None avant elles.
        view: La vue du trafic, créée par `createView` ; remplacée par une
            vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        readout: La lecture sous la vue (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        slowdownSlider, maxSpeedSlider, carCountCombo: Les trois contrôles
            de l'étape « À vous ».
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Changer un paramètre en marche"
    TabToolTip = "changeParameters(), la métadonnée reset, setParameters(), et ce qui reste à modify()"
    RecommendedPanelWidth = 720
    Objective = (
        "Changer les paramètres de la simulation depuis l'interface, par le moteur : un champ en "
        "direct, une valeur refusée, un champ qui recrée l'état, des paramètres entiers ; puis "
        "réserver la modification aux actions qui ne sont pas des paramètres."
    )
    KeyConcepts = [
        "Seul le moteur change les paramètres : il les valide pendant l'appel, dans le fil de "
        "l'interface, puis les applique entre deux tics, dans son fil.",
        "Un champ en direct agit au pas suivant ; un champ marqué reset fait réinitialiser la "
        "simulation.",
        "Les paramètres demandés se lisent aussitôt ; les paramètres appliqués arrivent avec "
        "l'instantané.",
        "Une valeur refusée lève une exception pendant l'appel, sans rien changer.",
        "Une action ponctuelle, sans trace dans les paramètres, reste une modification : une "
        "fonction exécutée par le fil du moteur.",
        "Une fonction lit ses variables quand elle s'exécute : elle doit capturer une valeur, jamais "
        "une variable réaffectée après sa création, ni un attribut, ni un widget.",
    ]
    KeyApis = [
        "QSimulationEngine.changeParameters", "QSimulationEngine.parameters",
        "QSimulationEngine.defaultParameters", "QSimulationEngine.parametersChanged",
        "QSimulationEngine.setParameters", "QSimulationEngine.restoreDefaultParameters",
        "QSimulationEngine.restoreDefaults", "QSimulationEngine.modify", "QTrafficWindow",
        "QTrafficWindow.setMaxSpeed", "QTrafficWindow.setSlowdown", "QTrafficWindow.setCarCount",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[BrakingTraffic] | None = None
        self.requestedCar: int | None = None

        self.createView()
        self.createPanel()
        self.readout = QReadoutLabel()
        # The controls of the « À vous » step: created once, hidden, connected by connectControls().
        # Their start values are the default parameters, which the step before them restores.
        self.controls = QControlPanel()
        # Short captions, so that the sliders keep their width; the detail is in each tooltip.
        self.slowdownSlider = self.controls.addSlider(
            "Ralentir", 0, 100, 25, suffix=" %",
            toolTip="La probabilité qu'une voiture ralentisse d'une case par pas, à chaque pas (règle 3)")
        self.maxSpeedSlider = self.controls.addSlider(
            "Vitesse max.", 1, 9, 5, toolTip="La vitesse maximale, en cases par pas, de 1 à 9")
        self.carCountCombo = self.controls.addComboBox(
            "Voitures", [(str(count), count) for count in (20, 40, 80, 160, 240, 320, 400)], currentIndex=2,
            toolTip="Le nombre de voitures ; le changer recrée l'état de la route et arrête le moteur")
        self.brakeButton = self.controls.addButton("Freiner la voiture 0")

        # The view on top, over the whole width: the diagram needs it. Below, the panel, then the
        # readout and the controls.
        contentColumn = QWidget()
        self.contentLayout = QVBoxLayout(contentColumn)
        self.contentLayout.addWidget(self.view, 1)
        bottomRow = QHBoxLayout()
        bottomRow.addWidget(self.panel)
        rightColumn = QVBoxLayout()
        rightColumn.addWidget(self.readout)
        rightColumn.addWidget(self.controls)
        rightColumn.addStretch(1)
        bottomRow.addLayout(rightColumn, 1)
        self.contentLayout.addLayout(bottomRow)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Remet les contrôles, débranche le panneau, arrête les moteurs, remplace la vue, vide la lecture."""
        self.controls.resetControls()
        self.panel.setEngine(None)
        self.panel.setView(None)
        shutDownEngines(self)
        self.engine = None
        self.requestedCar = None
        oldView = self.view
        self.createView()
        self.contentLayout.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createView(self) -> None:
        """Crée la vue du trafic, vide (notion 3.1)."""
        self.view = QTrafficView()

    def createPanel(self) -> None:
        """Crée le panneau de commande, sans moteur : il reste inactif (notion 1.3)."""
        self.panel = QSimulationControlPanel()

    def setUpTraffic(self) -> None:
        """Crée le moteur du trafic à coup de frein, puis branche la vue et le panneau.

        Fait ensuite compter les images. Le tic est celui que propose le trafic.
        """
        self.engine = QSimulationEngine(BrakingTraffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)

    def raiseSlowdown(self) -> None:
        """Démarre le moteur, puis double la probabilité de ralentir, en direct."""
        self.engine.start()
        self.engine.changeParameters(slowdown=0.5)

    def readParameters(self) -> None:
        """Écrit les paramètres demandés au moteur, puis ses paramètres par défaut."""
        requested, default = self.engine.parameters(), self.engine.defaultParameters()
        self.readout.setText(f"self.engine.parameters() -> {requested}\n"
                             f"self.engine.defaultParameters() -> {default}")

    @Slot(float)
    def requestSlowdown(self, probability: float) -> None:
        """Demande la probabilité au moteur, ou écrit pourquoi il la refuse."""
        try:
            self.engine.changeParameters(slowdown=probability)
        except ValueError as error:
            self.readout.setText(f"refusée -> {error}")
            return
        self.readout.setText(f"slowdown -> {self.engine.parameters().slowdown}")

    def refuseSlowdown(self) -> None:
        """Demande une probabilité hors de l'intervalle permis."""
        self.requestSlowdown(1.5)

    @Slot(int)
    def requestCarCount(self, count: int) -> None:
        """Demande le nombre de voitures au moteur : l'état est recréé."""
        self.engine.changeParameters(count=count)
        self.readout.setText(f"count -> {self.engine.parameters().count}")

    def rebuildTraffic(self) -> None:
        """Passe à quarante voitures : l'horloge du moteur repart de zéro."""
        self.requestCarCount(40)

    def restoreTrafficDefaults(self) -> None:
        """Rend au moteur les paramètres par défaut du trafic, en un seul appel."""
        self.engine.setParameters(self.engine.defaultParameters())
        self.readout.setText(f"self.engine.parameters() -> {self.engine.parameters()}")

    def _actionOnly(self) -> None:
        """Une classe : rien ne s'exécute."""

    def captureTooLate(self) -> None:
        """Crée des modifications qui lisent une variable, puis un attribut.

        La variable et l'attribut changent avant l'exécution des modifications.
        """
        traffic = BrakingTraffic()
        # 1. Une variable de boucle, réaffectée après la création de chaque fonction.
        modifications = []
        for car in (3, 7, 11):
            modifications.append(lambda simulation: simulation.brake(car))
        applied = []
        for modification in modifications:
            modification(traffic)
            applied.append(traffic.brakingCar())
        # 2. Un attribut, que l'interface change avant que la fonction ne s'exécute.
        self.requestedCar = 5
        fromAttribute = lambda simulation: simulation.brake(self.requestedCar)
        self.requestedCar = 9
        fromAttribute(traffic)
        self.readout.setText(f"applied -> {applied}\n"
                             f"traffic.brakingCar() -> {traffic.brakingCar()}")

    def captureEachValue(self) -> None:
        """Refait les deux cas du piège.

        D'abord une fonction neuve par valeur, puis une copie locale de l'attribut.
        """
        traffic = BrakingTraffic()
        # 1. Une fonction neuve par appel de brakeModification(),
        #    chacune avec sa valeur.
        modifications = []
        for car in (3, 7, 11):
            modifications.append(brakeModification(car))
        applied = []
        for modification in modifications:
            modification(traffic)
            applied.append(traffic.brakingCar())
        # 2. L'attribut copié dans une variable locale, lue dans ce fil,
        #    puis jamais réaffectée.
        self.requestedCar = 5
        requested = self.requestedCar
        fromLocal = lambda simulation: simulation.brake(requested)
        self.requestedCar = 9
        fromLocal(traffic)
        self.readout.setText(f"applied -> {applied}\n"
                             f"traffic.brakingCar() -> {traffic.brakingCar()}")

    def connectControls(self) -> None:
        """Relie trois contrôles aux paramètres, et le bouton à l'action."""
        self.slowdownSlider.valueChanged.connect(self.applySlowdownPercent)
        self.maxSpeedSlider.valueChanged.connect(self.requestMaxSpeed)
        self.carCountCombo.currentIndexChanged.connect(self.applyCarCount)
        self.brakeButton.clicked.connect(self.brakeFirstCar)

    @Slot(int)
    def applySlowdownPercent(self, percent: int) -> None:
        """Convertit le pourcentage du curseur en probabilité, puis la demande."""
        self.requestSlowdown(percent / 100.0)

    @Slot(int)
    def requestMaxSpeed(self, speed: int) -> None:
        """Demande la vitesse maximale au moteur, un champ en direct."""
        self.engine.changeParameters(maxSpeed=speed)
        self.readout.setText(f"maxSpeed -> {self.engine.parameters().maxSpeed}")

    @Slot()
    def applyCarCount(self) -> None:
        """Demande le nombre de voitures choisi dans la liste."""
        self.requestCarCount(self.carCountCombo.currentData())

    @Slot()
    def brakeFirstCar(self) -> None:
        """Fait freiner la voiture 0 par une modification : une action."""
        self.engine.modify(brakeModification(0))
        self.readout.setText("brake -> 0")

    def _exploreParameters(self) -> None:
        """Connecte les quatre contrôles, puis les révèle."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Window = QTrafficWindow
        Engine = QSimulationEngine
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : l'application du trafic",
                explanation=(
                    "Rien de nouveau : l'application du trafic, assemblée comme en notion 3.1."
                    "<ul>"
                    "<li>La vue, créée avec la page par <code>createView()</code>, et le panneau "
                    "de commande, par <code>createPanel()</code>, sans moteur ;</li>"
                    "<li><code>setUpTraffic()</code> : le moteur, au tic que propose le trafic, la "
                    "vue branchée dans la même méthode, le panneau, et <code>setView()</code> pour "
                    "compter les images ; la livraison garde son défaut, 16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Le moteur exécute une <code>BrakingTraffic</code> : le trafic de la notion 3.1, "
                    "avec une action de plus, un coup de frein, présentée à l'étape « Ce qui reste à "
                    "modify() ». Jusque-là, elle se comporte exactement comme <code>Traffic</code>. "
                    "Le moteur est arrêté. Ce guide, l'application que vous lisez, met le moteur en "
                    "pause quand on quitte cette notion, et le relance au retour s'il tournait."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QTrafficWindow", edustem_doc_url(Window))],
            ),
            QStepWalkthrough.Step(
                title="Un paramètre en direct : changeParameters()",
                explanation=(
                    "L'interface n'appelle jamais la simulation : le moteur la possède, et seul son "
                    "fil la touche (notion 1.2). La simulation n'a d'ailleurs aucune méthode pour "
                    "changer ses paramètres : seul le moteur les change (notion 2.1). La méthode "
                    "<code>changeParameters()</code> du moteur, présentée avec la fenêtre des balles "
                    "(notion 2.3), reçoit un argument nommé par champ changé. Elle construit les "
                    "nouveaux paramètres à partir des paramètres demandés jusque-là, les valide "
                    "pendant l'appel, dans le fil de l'interface, puis les envoie au fil du moteur. "
                    "Celui-ci les applique entre deux tics, jamais au milieu d'un pas. Ce qu'il fait "
                    "ensuite dépend de son état de marche et des champs changés :<br>"
                    + _ParametersTable +
                    "<br><br>Le code démarre le moteur (notion 1.2), puis double la probabilité de "
                    "ralentir, de 0,25 à 0,5. Le champ <code>slowdown</code> est en direct (notion "
                    "3.1) : il agit au pas suivant, et le temps continue. Plus de ralentissements "
                    "font plus de bouchons. Mesuré sur la machine de mise au point, après cent pas : "
                    "23 voitures arrêtées au lieu de 11, et une vitesse moyenne de 46 km/h au lieu "
                    "de 78."
                    "<br><br>La méthode <code>setMaxSpeed()</code> de la fenêtre de l'exemple, "
                    "<code>QTrafficWindow</code>, change de même un autre champ en direct, la "
                    "vitesse maximale. Cette fenêtre, du module <code>q_traffic_window.py</code>, "
                    "est construite comme <code>QBouncingBallsWindow</code> (notion 2.3). Elle borne "
                    "d'abord la vitesse entre 1 et <code>TrafficParameters.SpeedLimit</code> (notion "
                    "3.1), puis écrit un message dans sa barre d'état, en km/h : 1 case par seconde "
                    "vaut 7,5 × 3,6 = 27 km/h. Sa docstring compte la vitesse en cases par seconde, "
                    "et la simulation en cases par pas : c'est la même chose, puisque "
                    "<code>dt</code> vaut 1 s."
                    "<br><br><i>Essai</i> : passez à ×10 dans le panneau, et suivez les bandes "
                    "rouges du diagramme."
                ),
                run=self.raiseSlowdown,
                diagram=uml_diagram("engine-parameters"),
                codeSource=(self.raiseSlowdown, Window.setMaxSpeed),
                references=[
                    ("QSimulationEngine.changeParameters", edustem_doc_url(Engine, "changeParameters")),
                    ("QTrafficWindow.setMaxSpeed", edustem_doc_url(Window, "setMaxSpeed")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les paramètres demandés : parameters()",
                explanation=(
                    "La méthode <code>parameters()</code> du moteur rend les paramètres "
                    "<b>demandés</b>, un <code>TrafficParameters</code> : ils sont à jour dès le "
                    "retour de <code>changeParameters()</code>, comme <code>config()</code> pour la "
                    "configuration (notion 1.2). La lecture montre la probabilité 0,5 de l'étape "
                    "précédente. La méthode <code>defaultParameters()</code> rend les paramètres "
                    "par défaut du moteur : ceux de la simulation reçue à sa construction. Ils ne "
                    "changent jamais."
                    "<br><br>Les paramètres demandés ne sont pas encore forcément appliqués : le "
                    "fil du moteur les reçoit entre deux tics. Les paramètres <b>appliqués</b> "
                    "arrivent avec l'instantané, dans son champ <code>parameters</code> : ceux avec "
                    "lesquels se calcule le pas suivant. Une vue qui dessine selon un paramètre le "
                    "lit donc dans <code>snapshot.parameters</code>."
                    "<br><br>Le moteur émet aussi le signal <code>parametersChanged(parameters)</code> "
                    "à chaque changement des paramètres demandés, dans le fil de l'interface. Un "
                    "widget qui montre un paramètre s'y branche pour suivre les changements faits "
                    "ailleurs. Les panneaux de Simulab s'en servent (chapitre 4)."
                ),
                run=self.readParameters,
                diagram=uml_diagram("engine-parameters"),
                references=[
                    ("QSimulationEngine.parameters", edustem_doc_url(Engine, "parameters")),
                    ("QSimulationEngine.parametersChanged", edustem_doc_url(Engine, "parametersChanged")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une valeur refusée : ValueError pendant l'appel",
                explanation=(
                    "Une probabilité de 1,5 est hors du domaine du champ : "
                    "<code>__post_init__()</code> la refuse (notion 3.1). La méthode "
                    "<code>changeParameters()</code> lève alors <code>ValueError</code> pendant "
                    "l'appel, dans le fil de l'interface, et rien ne change : ni les paramètres "
                    "demandés, ni la simulation. Le message commence par le nom du champ. Un nom de "
                    "champ mal écrit est refusé de même : le moteur ne connaît pas le type des "
                    "paramètres, et un vérificateur de types ne voit pas la faute."
                    "<br><br>Deux voies. Le slot <code>requestSlowdown()</code> de la page attrape "
                    "l'exception, par <code>try</code> et <code>except</code>, et écrit le refus "
                    "dans la lecture : l'utilisateur sait pourquoi rien n'a changé. La méthode "
                    "<code>setSlowdown()</code> de la fenêtre de l'exemple prend l'autre voie : "
                    "elle borne la valeur avant de l'envoyer. Une valeur infinie ou NaN vaut 0, car "
                    "<code>math.isfinite()</code> rend faux pour elles ; puis la valeur est ramenée "
                    "entre 0 et 1. Son commentaire en donne la raison. Dans les deux cas, la "
                    "simulation ne reçoit jamais de valeur invalide."
                    "<br><br>La probabilité reste donc 0,5."
                ),
                run=self.refuseSlowdown,
                codeSource=(self.requestSlowdown, self.refuseSlowdown, Window.setSlowdown),
                references=[("QTrafficWindow.setSlowdown", edustem_doc_url(Window, "setSlowdown"))],
            ),
            QStepWalkthrough.Step(
                title="Un paramètre qui recrée l'état : la métadonnée reset",
                explanation=(
                    "Le champ <code>count</code> porte la métadonnée <code>reset</code> (notion "
                    "3.1) : d'autres voitures demandent un autre état. Le slot "
                    "<code>requestCarCount()</code> l'envoie par <code>changeParameters()</code>, "
                    "comme un champ en direct. Le moteur fait le tri lui-même, par "
                    "<code>needsReset()</code> (notion 2.1) : il retient les paramètres, puis "
                    "réinitialise la simulation, comme par <code>reset()</code> (notion 1.2)."
                    "<br><br>Les deux gestes forment une seule commande : aucun pas ne s'insère "
                    "entre eux, même moteur en marche. La réinitialisation remet l'horloge du moteur "
                    "à zéro avec l'état neuf, émet <code>simulationReset</code> et arrête le moteur : "
                    "le panneau affiche Stopped, 0 s et 0 pas. Pour relancer un moteur qui tournait, "
                    "le slot lirait <code>runState()</code> avant l'appel, puis enverrait "
                    "<code>start()</code> après. L'exemple ne le fait pas : un autre nombre de "
                    "voitures recommence la simulation, arrêtée."
                    "<br><br>Les 40 voitures roulent à la probabilité 0,5 : un paramètre survit à la "
                    "réinitialisation. La méthode <code>setCarCount()</code> de la fenêtre de "
                    "l'exemple fait le même geste, avec un message : « Simulation restarted… » si "
                    "<code>needsReset()</code> voit le nombre changer, moteur hors d'Erreur, et "
                    "« Car count set to… » sinon, comme <code>setBallCount()</code> (notion 2.3). "
                    "Elle borne d'abord par "
                    "<code>self.RoadLength</code>, une constante de classe de la fenêtre : la "
                    "longueur de sa route, 400 cases. Un nombre plus grand serait refusé, puisque "
                    "les voitures ne dépassent pas le nombre de cases."
                ),
                run=self.rebuildTraffic,
                codeSource=(self.requestCarCount, self.rebuildTraffic, Window.setCarCount),
                references=[("QTrafficWindow.setCarCount", edustem_doc_url(Window, "setCarCount"))],
            ),
            QStepWalkthrough.Step(
                title="Des paramètres entiers : setParameters()",
                explanation=(
                    "Le slot <code>setParameters(parameters)</code> du moteur reçoit des paramètres "
                    "entiers, un <code>TrafficParameters</code>, au lieu de champs nommés. Le "
                    "vérificateur de types en connaît le type : un champ mal écrit se voit dans "
                    "l'éditeur. Des paramètres égaux aux paramètres demandés ne changent rien. "
                    "Le moteur les applique comme <code>changeParameters()</code>, qui passe "
                    "d'ailleurs par lui."
                    "<br><br>Ici, le code rend au moteur ses paramètres par défaut, "
                    "<code>defaultParameters()</code> : 80 voitures, la probabilité 0,25. Le nombre "
                    "de voitures change, et le moteur réinitialise. Le raccourci "
                    "<code>restoreDefaultParameters()</code> fait le même geste. Le slot "
                    "<code>restoreDefaults()</code> va plus loin : la configuration par défaut "
                    "(notion 1.2), les paramètres par défaut, puis <code>reset()</code>. C'est la "
                    "commande <b>Restore defaults</b> du panneau de commande (notion 1.3)."
                ),
                run=self.restoreTrafficDefaults,
                references=[
                    ("QSimulationEngine.setParameters", edustem_doc_url(Engine, "setParameters")),
                    ("QSimulationEngine.restoreDefaults", edustem_doc_url(Engine, "restoreDefaults")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Ce qui reste à modify() : une action",
                explanation=(
                    "Une valeur qui définit l'expérience est un paramètre : on la retrouve dans un "
                    "fichier d'expérience (chapitre 4), et <b>Restore defaults</b> la rétablit. Une "
                    "<b>action</b> ponctuelle, faite en cours de marche et sans trace dans les "
                    "paramètres, reste une modification, par <code>modify()</code> (notion 1.2) : "
                    "frapper une balle au clic, ajouter un élément, provoquer une perturbation. "
                    "Une simulation sans paramètres déclarés, comme l'aiguille, passe aussi par "
                    "<code>modify()</code> (notion 1.2)."
                    "<br><br>La classe <code>BrakingTraffic</code>, écrite pour ce guide, dans le "
                    "module de cette notion, ajoute une action au trafic : un coup de frein. Elle "
                    "hérite de <code>Traffic</code>. Sa méthode <code>brake(car)</code> retient la "
                    "voiture qui freinera ; elle refuse un numéro négatif par "
                    "<code>ValueError</code> (notion 3.6). La méthode <code>brakingCar()</code> rend "
                    "la voiture retenue. La redéfinition de "
                    "<code>nextSpeeds()</code>, le point d'extension de la notion 3.1, met la "
                    "vitesse de cette voiture à 0 au pas suivant, puis oublie le coup de frein. "
                    "La redéfinition de <code>reset()</code> l'oublie aussi : un coup de frein en "
                    "attente fait partie de l'état. Elle lui donne la valeur -1, aucune voiture ; le "
                    "constructeur de <code>Traffic</code> appelle <code>reset()</code>, et l'attribut "
                    "existe donc dès la construction."
                    "<br><br>Le moteur de cette page exécute une <code>BrakingTraffic</code> depuis le "
                    "récapitulatif. Un bouton enverra <code>modify(lambda traffic: "
                    "traffic.brake(car))</code> (étape « À vous ») : une voiture arrêtée net fait "
                    "naître un bouchon, qui remonte la file. Les deux étapes suivantes montrent "
                    "d'abord le piège d'une telle fonction, hors du moteur."
                ),
                run=self._actionOnly,
                codeSource=(BrakingTraffic,),
                references=[("QSimulationEngine.modify", edustem_doc_url(Engine, "modify"))],
            ),
            QStepWalkthrough.Step(
                title="Le piège : une fonction capture une variable",
                explanation=(
                    "Une fonction créée par <code>lambda</code> ne garde pas la valeur d'une "
                    "variable : elle garde la variable elle-même, et lit sa valeur quand elle "
                    "s'exécute. Le piège ne joue que si la variable change entre la création de la "
                    "fonction et son exécution. Le code en montre deux cas, numérotés par ses "
                    "commentaires :"
                    "<ul>"
                    "<li><b>1.</b> Une variable de boucle. Trois modifications, une par voiture, "
                    "puis appliquées une à une : toutes font freiner la voiture 11. Quand elles "
                    "s'exécutent, la boucle est finie, et <code>car</code> vaut sa dernière "
                    "valeur ;</li>"
                    "<li><b>2.</b> Un attribut, la forme qu'on écrit le plus souvent dans un slot : "
                    "<code>lambda simulation: simulation.brake(self.requestedCar)</code>. "
                    "La fonction lit <code>self.requestedCar</code> quand elle s'exécute. "
                    "L'interface l'a changé entre-temps, de 5 à 9 : la fonction fait freiner la "
                    "voiture 9.</li>"
                    "</ul>"
                    "Avec le moteur, la fonction s'exécute plus tard, dans le fil du moteur. Si "
                    "l'interface change l'attribut après <code>modify()</code>, la valeur appliquée "
                    "dépend du moment où le fil du moteur exécute la fonction : une course entre "
                    "les fils, et l'attribut est lu depuis un autre fil que le sien. Sans "
                    "changement après <code>modify()</code>, la valeur est la bonne, mais par "
                    "chance. Pour la même raison, une modification ne lit jamais un widget, comme la "
                    "valeur d'un curseur : un widget ne se touche que dans le fil de "
                    "l'interface."
                    "<br><br><i>Pour l'exemple</i> : les fonctions s'appliquent à une "
                    "<code>BrakingTraffic()</code> locale, sans moteur, et l'attribut change entre la "
                    "création et l'exécution, comme pourrait le faire un second clic. Le résultat ne "
                    "dépend d'aucune course, et la lecture le montre tel quel. Ranger une "
                    "<code>lambda</code> dans une variable, <code>fromAttribute</code>, ne sert qu'à "
                    "l'appeler plus tard ici."
                ),
                run=self.captureTooLate,
                references=[("Les fonctions créées dans une boucle (FAQ de Python)", _LateBindingUrl)],
            ),
            QStepWalkthrough.Step(
                title="Le remède : une valeur par appel",
                explanation=(
                    "Le remède : capturer une valeur que rien ne réaffecte. Les deux cas du piège, "
                    "corrigés :"
                    "<ul>"
                    "<li><b>1.</b> La fonction <code>brakeModification(car)</code>, écrite "
                    "pour ce guide, rend une modification. À chaque appel, elle crée une fonction "
                    "neuve, qui garde <code>car</code>, le paramètre de cet appel-là. Aucune "
                    "instruction ne le réaffecte ensuite : chaque fonction applique sa propre "
                    "valeur, 3, 7 et 11. L'annotation <code>Callable[[BrakingTraffic], None]</code> "
                    "désigne une fonction qui reçoit une <code>BrakingTraffic</code> et ne rend "
                    "rien. Le type <code>Callable</code> vient du module "
                    "<code>collections.abc</code>. C'est ce qu'attend <code>modify()</code> d'un "
                    "moteur qui exécute une <code>BrakingTraffic</code> : son paramètre de type "
                    "<code>Sim</code> y vaut <code>BrakingTraffic</code> (notion 1.2). Le retour "
                    "attendu est un <code>object</code> : une fonction qui ne rend rien "
                    "convient ;</li>"
                    "<li><b>2.</b> L'attribut est copié dans une variable locale, "
                    "<code>requested</code>, dans le fil de l'interface, au moment de "
                    "<code>modify()</code>. La fonction capture cette variable, que rien ne "
                    "réaffecte : elle fait freiner la voiture 5, même si l'attribut passe ensuite "
                    "à 9.</li>"
                    "</ul>"
                    "Un slot fait comme le second cas : il lit ce qu'il envoie dans une variable "
                    "locale, et la fonction capture cette variable, jamais un attribut ni un "
                    "widget."
                ),
                run=self.captureEachValue,
                codeSource=(brakeModification, self.captureEachValue),
                references=[("QSimulationEngine.modify", edustem_doc_url(Engine, "modify"))],
            ),
            QStepWalkthrough.Step(
                title="À vous : les paramètres du trafic",
                explanation=(
                    "Quatre contrôles, sous la vue, aux libellés courts ; l'infobulle de chacun en "
                    "donne le détail :"
                    "<ul>"
                    "<li>un curseur (<code>QSlider</code>), « Ralentir » "
                    "(<code>self.slowdownSlider</code>), de 0 à 100 %, qui part de 25 %. "
                    "Le slot <code>applySlowdownPercent()</code> convertit le pourcentage en "
                    "probabilité, puis appelle <code>requestSlowdown()</code> ;</li>"
                    "<li>un second curseur, « Vitesse max. », la vitesse maximale "
                    "(<code>self.maxSpeedSlider</code>), de 1 à 9 cases par pas, qui part de 5. "
                    "Le slot <code>requestMaxSpeed()</code> l'envoie par "
                    "<code>changeParameters()</code>, sans réinitialiser. Ses bornes sont le "
                    "domaine du champ, de 1 à <code>TrafficParameters.SpeedLimit</code> (notion "
                    "3.1) : le moteur n'a rien à refuser ;</li>"
                    "<li>une liste déroulante (<code>QComboBox</code>), « Voitures » "
                    "(<code>self.carCountCombo</code>), de 20 à 400 voitures, qui part de 80. "
                    "Chaque choix porte son nombre, que <code>currentData()</code> rend, et "
                    "<code>applyCarCount()</code> le demande à <code>requestCarCount()</code> ;</li>"
                    "<li>un bouton (<code>QPushButton</code>), « Freiner la voiture 0 » "
                    "(<code>self.brakeButton</code>). Son slot, <code>brakeFirstCar()</code>, n'est "
                    "pas un paramètre : il envoie une action, par <code>modify()</code> et "
                    "<code>brakeModification()</code> (étape « Le remède »).</li>"
                    "</ul>"
                    "Chaque contrôle part du paramètre par défaut, que l'étape « Des paramètres "
                    "entiers » vient de rétablir. Chaque slot écrit dans la lecture la valeur "
                    "demandée."
                    "<br><br>Démarrez le moteur (<b>Start</b>), puis montez « Ralentir » à 60 % : "
                    "les bouchons se multiplient. Changez la vitesse maximale en marche : le temps "
                    "continue. Changez le nombre de voitures : le moteur s'arrête, son horloge "
                    "repart de zéro, et il faut le redémarrer. À 240 voitures et plus, la plupart "
                    "des voitures restent arrêtées : la route est saturée. Moteur en marche, à "
                    "« Ralentir » 0 %, cliquez sur « Freiner la voiture 0 » : la voiture s'arrête "
                    "net le temps d'un pas, et un bouchon rouge remonte la file dans le diagramme. "
                    "Le coup de frein ne laisse aucune trace dans les paramètres."
                ),
                run=self._exploreParameters,
                codeSource=(self.connectControls, self.applySlowdownPercent, self.requestMaxSpeed,
                            self.applyCarCount, self.brakeFirstCar),
                references=[("QSimulationEngine.changeParameters", edustem_doc_url(Engine, "changeParameters"))],
            ),
        ]
