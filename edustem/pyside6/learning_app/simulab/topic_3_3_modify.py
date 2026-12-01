"""Notion 3.3 : modifier la simulation du trafic pendant la marche, par modify().

La page assemble l'application du trafic (notion 3.1), puis transmet des
réglages de la simulation au fil du moteur par `modify()` : en marche, avec
une valeur capturée au bon moment, validée dans le fil de l'interface, et
avec `reset=True` quand le réglage recrée l'état. Le code de l'exemple
montré est celui des slots de réglage de `QTrafficWindow`.

Étapes couvertes : récapitulatif, l'application du trafic ; une
modification en marche ; le piège de la capture d'une variable ; son
remède, une valeur par appel ; valider avant `modify()` ; `set_count()`
par `modify(…, reset=True)`. L'étape « À vous » relie trois contrôles à
ces réglages.

Code propre à la notion, au niveau du module : `slowdown_modification()`,
une fonction qui rend une modification.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, arrête
et détruit les moteurs, puis remplace la vue par une vue neuve, créée par
la méthode montrée `createView()`.

Chaque étape est une méthode de `QTopicModifyTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import math
from collections.abc import Callable

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine, periodForRate
from ...simulation.examples.traffic.q_traffic_view import QTrafficView
from ...simulation.examples.traffic.q_traffic_window import QTrafficWindow
from ...simulation.examples.traffic.traffic import Traffic
from ...simulation.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# Python's documentation: when a lambda reads the variables it uses (late binding).
_LateBindingUrl = "https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result"

# The effect of modify() in each run state of the engine, from the docstring of QSimulationEngine.
_ModifyTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>État de marche du moteur</th><th>Effet de <code>modify()</code></th></tr>"
    "<tr><td>Arrêté (<code>RunState.Stopped</code>)</td><td>la fonction s'exécute, puis un instantané "
    "est publié ; il est livré au tour suivant de la boucle d'événements, jamais pendant l'appel de "
    "<code>modify()</code></td></tr>"
    "<tr><td>En marche (<code>RunState.Running</code>)</td><td>la fonction s'exécute entre deux tics, "
    "jamais au milieu d'un pas ; l'instantané suivant en montre l'effet</td></tr>"
    "<tr><td>Erreur (<code>RunState.Error</code>)</td><td>ignorée (notion 3.6)</td></tr>"
    "</table>"
)


def slowdown_modification(slowdown: float) -> Callable[[Traffic], None]:
    """Rend une modification qui applique la probabilité *slowdown*.

    La valeur est capturée à cet appel.
    """
    return lambda traffic: traffic.set_slowdown(slowdown)


class QTopicModifyTab(QWidget):
    """Onglet de la notion 3.3 : modifier la simulation du trafic pendant la marche.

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
        requestedSlowdown: La probabilité que l'interface garde, dans les
            étapes du piège et du remède, ou None avant elles.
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

    TabTitle = "Modifier pendant la marche : modify()"
    TabToolTip = "modify() : une valeur capturée, validée dans le fil de l'interface, et reset=True si l'état est recréé"
    RecommendedPanelWidth = 720
    Objective = (
        "Transmettre les gestes de l'utilisateur à la simulation par une modification, avec des "
        "valeurs validées et capturées dans le fil de l'interface, et réinitialiser le moteur dans la "
        "même commande quand un réglage recrée l'état."
    )
    KeyConcepts = [
        "Une modification est une fonction, exécutée par le fil du moteur entre deux tics, jamais au "
        "milieu d'un pas.",
        "Une fonction lit ses variables quand elle s'exécute : elle doit capturer une valeur, jamais "
        "une variable réaffectée après sa création, ni un attribut, ni un widget.",
        "Une fonction neuve par appel, ou une variable locale du slot, capture la bonne valeur.",
        "L'interface valide la valeur avant de l'envoyer : une exception dans le fil du moteur "
        "mènerait à l'état Erreur.",
        "Un réglage qui recrée l'état demande reset=True : le moteur se réinitialise juste après la "
        "modification, sans aucun pas entre les deux.",
    ]
    KeyApis = [
        "QSimulationEngine.modify", "QSimulationEngine.reset", "Traffic.set_slowdown",
        "Traffic.set_max_speed", "Traffic.set_count", "QTrafficWindow", "QTrafficWindow.setMaxSpeed",
        "QTrafficWindow.setSlowdown", "QTrafficWindow.setCarCount",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None
        self.requestedSlowdown: float | None = None

        self.createView()
        self.createPanel()
        self.readout = QReadoutLabel()
        # The controls of the « À vous » step: created once, hidden, connected by connectControls().
        # Their start values are those the earlier steps leave: probability 1, maximum speed 5, 40 cars.
        self.controls = QControlPanel()
        # Short captions, so that the sliders keep their width; the detail is in each tooltip.
        self.slowdownSlider = self.controls.addSlider(
            "Ralentir", 0, 100, 100, suffix=" %",
            toolTip="La probabilité qu'une voiture ralentisse d'une case par pas, à chaque pas (règle 3)")
        self.maxSpeedSlider = self.controls.addSlider(
            "Vitesse max.", 1, 9, 5, toolTip="La vitesse maximale, en cases par pas, de 1 à 9")
        self.carCountCombo = self.controls.addComboBox(
            "Voitures", [(str(count), count) for count in (20, 40, 80, 160, 240, 320, 400)], currentIndex=1,
            toolTip="Le nombre de voitures ; le changer recrée l'état de la route et arrête le moteur")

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
        self.requestedSlowdown = None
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
        """Crée le moteur du trafic, puis branche la vue et le panneau.

        Fait ensuite compter les images, puis règle le tic.
        """
        self.engine = QSimulationEngine(Traffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)
        self.engine.setTickPeriod(periodForRate(60.0))

    def raiseSlowdown(self) -> None:
        """Démarre le moteur, puis double la probabilité de ralentir.

        Le changement passe par une modification.
        """
        self.engine.start()
        slowdown = 0.5
        self.engine.modify(lambda traffic: traffic.set_slowdown(slowdown))

    def captureTooLate(self) -> None:
        """Crée des modifications qui lisent une variable, puis un attribut.

        La variable et l'attribut changent avant l'exécution des modifications.
        """
        traffic = Traffic()
        # 1. Une variable de boucle, réaffectée après la création de chaque fonction.
        modifications = []
        for slowdown in (0.1, 0.2, 0.3):
            modifications.append(lambda simulation: simulation.set_slowdown(slowdown))
        applied = []
        for modification in modifications:
            modification(traffic)
            applied.append(traffic.slowdown)
        # 2. Un attribut, que l'interface change avant que la fonction ne s'exécute.
        self.requestedSlowdown = 0.5
        fromAttribute = (
            lambda simulation: simulation.set_slowdown(self.requestedSlowdown)
        )
        self.requestedSlowdown = 0.9
        fromAttribute(traffic)
        self.readout.setText(f"applied -> {applied}\n"
                             f"traffic.slowdown -> {traffic.slowdown}")

    def captureEachValue(self) -> None:
        """Refait les deux cas du piège.

        D'abord une fonction neuve par valeur, puis une copie locale de l'attribut.
        """
        traffic = Traffic()
        # 1. Une fonction neuve par appel de slowdown_modification(),
        #    chacune avec sa valeur.
        modifications = []
        for slowdown in (0.1, 0.2, 0.3):
            modifications.append(slowdown_modification(slowdown))
        applied = []
        for modification in modifications:
            modification(traffic)
            applied.append(traffic.slowdown)
        # 2. L'attribut copié dans une variable locale, lue dans ce fil,
        #    puis jamais réaffectée.
        self.requestedSlowdown = 0.5
        requested = self.requestedSlowdown
        fromLocal = lambda simulation: simulation.set_slowdown(requested)
        self.requestedSlowdown = 0.9
        fromLocal(traffic)
        self.readout.setText(f"applied -> {applied}\n"
                             f"traffic.slowdown -> {traffic.slowdown}")

    @Slot(float)
    def requestSlowdown(self, probability: float) -> None:
        """Borne la probabilité de ralentir dans le fil de l'interface.

        L'envoie ensuite au fil du moteur.
        """
        if not math.isfinite(probability):
            probability = 0.0
        probability = max(0.0, min(probability, 1.0))
        self.engine.modify(lambda traffic: traffic.set_slowdown(probability))
        self.readout.setText(f"probability -> {probability}")

    def validateBeforeModify(self) -> None:
        """Demande une probabilité hors de l'intervalle permis."""
        self.requestSlowdown(1.5)

    @Slot(int)
    def requestCarCount(self, count: int) -> None:
        """Borne le nombre de voitures, puis l'envoie au fil du moteur.

        Le moteur se réinitialise juste après.
        """
        count = max(0, min(count, 400))  # 400 : la longueur de la route de Traffic()
        self.engine.modify(lambda traffic: traffic.set_count(count), reset=True)
        self.readout.setText(f"count -> {count}")

    def rebuildTraffic(self) -> None:
        """Passe à quarante voitures : l'état est recréé.

        L'horloge du moteur repart de zéro.
        """
        self.requestCarCount(40)

    def connectControls(self) -> None:
        """Relie les trois contrôles aux slots des réglages."""
        self.slowdownSlider.valueChanged.connect(self.applySlowdownPercent)
        self.maxSpeedSlider.valueChanged.connect(self.requestMaxSpeed)
        self.carCountCombo.currentIndexChanged.connect(self.applyCarCount)

    @Slot(int)
    def applySlowdownPercent(self, percent: int) -> None:
        """Convertit le pourcentage du curseur en probabilité, puis la demande."""
        self.requestSlowdown(percent / 100.0)

    @Slot(int)
    def requestMaxSpeed(self, speed: int) -> None:
        """Borne la vitesse maximale, puis l'envoie au fil du moteur.

        Le moteur ne se réinitialise pas.
        """
        speed = max(1, min(speed, Traffic.SPEED_LIMIT))
        self.engine.modify(lambda traffic: traffic.set_max_speed(speed))
        self.readout.setText(f"speed -> {speed}")

    @Slot()
    def applyCarCount(self) -> None:
        """Demande le nombre de voitures choisi dans la liste."""
        self.requestCarCount(self.carCountCombo.currentData())

    def _exploreSettings(self) -> None:
        """Connecte les trois contrôles, puis les révèle."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Window = QTrafficWindow
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : l'application du trafic",
                explanation=(
                    "Rien de nouveau : l'application du trafic, assemblée comme en notion 3.1."
                    "<ul>"
                    "<li>La vue, créée avec la page par <code>createView()</code>, et le panneau "
                    "de commande, par <code>createPanel()</code>, sans moteur ;</li>"
                    "<li><code>setUpTraffic()</code> : le moteur, la vue branchée dans la même "
                    "méthode, le panneau, <code>setView()</code> pour compter les images, puis le "
                    "tic à 60 Hz ; la livraison "
                    "garde son défaut, 16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Le moteur est arrêté."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QTrafficWindow", edustem_doc_url(Window))],
            ),
            QStepWalkthrough.Step(
                title="Une modification en marche : la probabilité de ralentir",
                explanation=(
                    "L'interface n'appelle jamais la simulation : le moteur la possède, et seul son "
                    "fil la touche (notion 1.2). Pour la changer, "
                    "<code>modify(modification)</code> transmet une fonction au fil du moteur. "
                    "Cette fonction reçoit la simulation, ici nommée <code>traffic</code> : la "
                    "<code>Traffic</code> du moteur. L'effet de <code>modify()</code> dépend de "
                    "l'état de marche du moteur, comme le dit la documentation de la classe :<br>"
                    + _ModifyTable +
                    "<br><br>Le code démarre le moteur (notion 1.2), puis double la probabilité de "
                    "ralentir, de 0,25 à 0,5. La modification s'exécute entre deux tics, donc "
                    "jamais au milieu d'un pas, et <code>set_slowdown()</code> agit au pas suivant "
                    "(notion 3.1). Plus de "
                    "ralentissements font plus de bouchons. Mesuré sur la machine de mise au point, "
                    "après cent pas : 23 voitures arrêtées au lieu de 11, et une vitesse moyenne de 46 km/h au lieu de 78."
                    "<br><br><i>Essai</i> : passez à ×10 dans le panneau, et suivez les bandes "
                    "rouges du diagramme."
                ),
                run=self.raiseSlowdown,
                references=[
                    ("QSimulationEngine.modify", edustem_doc_url(QSimulationEngine, "modify")),
                    ("Traffic.set_slowdown", edustem_doc_url(Traffic, "set_slowdown")),
                ],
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
                    "<li><b>1.</b> Une variable de boucle. Trois modifications, une par "
                    "probabilité, puis appliquées une à une : toutes appliquent 0,3. Quand elles "
                    "s'exécutent, la boucle est finie, et <code>slowdown</code> vaut sa dernière "
                    "valeur ;</li>"
                    "<li><b>2.</b> Un attribut, la forme qu'on écrit le plus souvent dans un slot : "
                    "<code>lambda simulation: simulation.set_slowdown(self.requestedSlowdown)</code>. "
                    "La fonction lit <code>self.requestedSlowdown</code> quand elle s'exécute. "
                    "L'interface l'a changé entre-temps, de 0,5 à 0,9 : la fonction applique "
                    "0,9.</li>"
                    "</ul>"
                    "Avec le moteur, la fonction s'exécute plus tard, dans le fil du moteur. Si "
                    "l'interface change l'attribut après <code>modify()</code>, la valeur appliquée "
                    "dépend du moment où le fil du moteur exécute la fonction : une course entre "
                    "les fils, et l'attribut est lu depuis un autre fil que le sien. Sans "
                    "changement après <code>modify()</code>, la valeur est la bonne, mais par "
                    "chance. Pour la même raison, une modification ne lit jamais un widget, comme la "
                    "valeur d'un curseur : un widget ne se touche que dans le fil de "
                    "l'interface."
                    "<br><br><i>Pour l'exemple</i> : les fonctions s'appliquent à un "
                    "<code>Traffic()</code> local, sans moteur, et l'attribut change entre la "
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
                    "<li><b>1.</b> La fonction <code>slowdown_modification(slowdown)</code>, écrite "
                    "pour ce guide, rend une modification. À chaque appel, elle crée une fonction "
                    "neuve, qui garde <code>slowdown</code>, le paramètre de cet appel-là. Aucune "
                    "instruction ne le réaffecte ensuite : chaque fonction applique sa propre "
                    "valeur, 0,1, 0,2 et 0,3. L'annotation <code>Callable[[Traffic], None]</code> "
                    "désigne une fonction qui reçoit une <code>Traffic</code> et ne rend rien. Le "
                    "type <code>Callable</code> vient du module <code>collections.abc</code>. C'est ce "
                    "qu'attend <code>modify()</code> d'un moteur du trafic, un "
                    "<code>QSimulationEngine[Traffic]</code>. Son paramètre de type "
                    "<code>Sim</code> y vaut <code>Traffic</code> (notion 1.2). Le retour attendu "
                    "est un <code>object</code> : une fonction qui ne rend rien convient ;</li>"
                    "<li><b>2.</b> L'attribut est copié dans une variable locale, "
                    "<code>requested</code>, dans le fil de l'interface, au moment de "
                    "<code>modify()</code>. La fonction capture cette variable, que rien ne "
                    "réaffecte : elle applique 0,5, même si l'attribut passe ensuite à 0,9.</li>"
                    "</ul>"
                    "Un slot fait comme le second cas. La classe <code>QTrafficWindow</code>, du "
                    "module <code>q_traffic_window.py</code>, est la fenêtre de l'exemple, "
                    "construite comme <code>QBouncingBallsWindow</code> (notion 2.3). Ses dialogues "
                    "(<code>QInputDialog</code>) demandent un réglage à l'utilisateur, en partant "
                    "de la valeur courante : la fenêtre garde donc chaque valeur demandée dans un "
                    "attribut. Sa méthode <code>setMaxSpeed()</code> borne la vitesse demandée dans "
                    "<code>speed</code>, une variable locale, et la range aussi dans l'attribut "
                    "<code>self.__maxSpeed</code>, pour ses dialogues. La fonction passée à <code>modify()</code> capture la variable "
                    "locale, jamais l'attribut : chaque appel du slot crée la sienne. Son "
                    "commentaire le dit. La vitesse change en marche, sans réinitialiser : le temps "
                    "continue."
                    "<br><br>La docstring de la fenêtre compte la vitesse en cases par seconde, et "
                    "la simulation en cases par pas : c'est la même chose, puisque "
                    "<code>dt</code> vaut 1 s. Le message de la barre d'état la donne en km/h : "
                    "1 case par seconde vaut 7,5 × 3,6 = 27 km/h."
                ),
                run=self.captureEachValue,
                codeSource=(slowdown_modification, self.captureEachValue, Window.setMaxSpeed),
                references=[("QTrafficWindow.setMaxSpeed", edustem_doc_url(Window, "setMaxSpeed"))],
            ),
            QStepWalkthrough.Step(
                title="Valider avant modify()",
                explanation=(
                    "L'appel <code>set_slowdown(1.5)</code> lèverait <code>ValueError</code> (notion "
                    "3.1). "
                    "Dans une modification, l'exception serait levée dans le fil du moteur, qui "
                    "passerait à l'état Erreur. Seule une réinitialisation en sort, et elle efface "
                    "l'état (notion 3.6)."
                    "<br><br>Le slot <code>requestSlowdown()</code> valide donc la valeur dans le "
                    "fil de l'interface, avant <code>modify()</code>. Une valeur infinie ou NaN vaut "
                    "0 : <code>math.isfinite()</code> rend faux pour elles. Puis la valeur est ramenée "
                    "entre 0 et 1. Le slot l'envoie au fil du moteur, puis écrit dans la lecture "
                    "la valeur envoyée. Ici, 1,5 devient 1,0. La méthode <code>setSlowdown()</code> "
                    "de la fenêtre de l'exemple fait de même ; elle range aussi la valeur, pour ses "
                    "dialogues, et écrit un message dans la barre d'état. Son commentaire donne la "
                    "raison de la validation."
                    "<br><br>Borner en silence est un choix : la valeur la plus proche est "
                    "envoyée, sans rien dire. L'autre voie refuse la valeur et le dit à "
                    "l'utilisateur, par un message, sans appeler <code>modify()</code>. Dans les "
                    "deux cas, la simulation ne reçoit jamais de valeur invalide."
                    "<br><br>À la probabilité 1, une voiture qui roule n'accélère plus : la règle 1 "
                    "lui ajoute une case, la règle 3 la retire. À la vitesse maximale, la règle 1 "
                    "n'ajoute rien, et la voiture ralentit. Une voiture arrêtée ne repart jamais : "
                    "elle accélère à 1, puis retombe aussitôt à 0. Comme toute étape, celle-ci "
                    "rejoue les précédentes depuis un état vierge (« Comment se servir du "
                    "guide ») : le moteur repart de l'état initial, voitures arrêtées, et les "
                    "deux modifications, 0,5 puis 1, s'exécutent avant son premier pas. Aucune "
                    "voiture ne démarre : le diagramme ne trace que des lignes verticales rouges."
                ),
                run=self.validateBeforeModify,
                codeSource=(self.requestSlowdown, self.validateBeforeModify, Window.setSlowdown),
                references=[("QTrafficWindow.setSlowdown", edustem_doc_url(Window, "setSlowdown"))],
            ),
            QStepWalkthrough.Step(
                title="Un réglage qui recrée l'état : modify(…, reset=True)",
                explanation=(
                    "La méthode <code>set_count()</code> recrée l'état elle-même (notion 3.1) : la "
                    "simulation reste cohérente seule, sans moteur, comme dans un test. Mais le "
                    "moteur a sa propre horloge : le temps simulé et le nombre de pas, qu'il compte "
                    "à chaque pas. Le slot <code>requestCarCount()</code> borne le nombre de "
                    "voitures, puis l'envoie par <code>modify(…, reset=True)</code>. Il écrit "
                    "enfin le nombre envoyé dans la lecture."
                    + QStepWalkthrough.DiagramMarker +
                    "Avec <code>reset=True</code>, le moteur exécute la modification, puis se "
                    "réinitialise juste après, comme par <code>reset()</code> (notion 1.2). Les "
                    "deux gestes forment une seule commande : aucun pas ne s'insère entre eux, "
                    "même moteur en marche. La réinitialisation du moteur rappelle "
                    "<code>reset()</code> de la simulation, qui recrée une seconde fois le même "
                    "état : c'est inoffensif. Elle remet surtout l'horloge à zéro, avec l'état "
                    "neuf. Sans <code>reset=True</code>, l'horloge continuerait. Mesuré sur la "
                    "machine de mise au point, moteur en marche : 29 s et 29 pas, pour un "
                    "historique de 11 rangs seulement. L'état a été recréé il y a 10 pas, avec "
                    "son rang initial, mais l'horloge compte depuis le démarrage."
                    "<br><br>La réinitialisation arrête aussi le moteur (notion 1.2) : le panneau "
                    "affiche Stopped, 0 s et 0 pas. Pour relancer un moteur qui tournait, le slot "
                    "lirait <code>runState()</code> avant <code>modify()</code>, puis enverrait "
                    "<code>start()</code> après. L'exemple ne le fait pas : un autre nombre de "
                    "voitures recommence la simulation, arrêtée."
                    "<br><br>Les 40 voitures restent immobiles. La probabilité vaut toujours 1 : un "
                    "réglage de la simulation survit à la réinitialisation. La méthode "
                    "<code>setCarCount()</code> de la fenêtre de l'exemple fait le même geste, "
                    "avec un message. Elle borne par <code>self.RoadLength</code>, une constante de "
                    "classe de la fenêtre : la longueur de sa route, 400 cases."
                ),
                run=self.rebuildTraffic,
                codeSource=(self.requestCarCount, self.rebuildTraffic, Window.setCarCount),
                diagram=uml_diagram("engine-modify"),
                references=[
                    ("QTrafficWindow.setCarCount", edustem_doc_url(Window, "setCarCount")),
                    ("QSimulationEngine.modify", edustem_doc_url(QSimulationEngine, "modify")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : les réglages du trafic",
                explanation=(
                    "Trois contrôles, sous la vue, aux libellés courts ; l'infobulle de chacun en "
                    "donne le détail :"
                    "<ul>"
                    "<li>un curseur (<code>QSlider</code>), « Ralentir » "
                    "(<code>self.slowdownSlider</code>), de 0 à 100 %, qui part de 100 %. "
                    "Le slot <code>applySlowdownPercent()</code> convertit le pourcentage en "
                    "probabilité, puis appelle <code>requestSlowdown()</code> ;</li>"
                    "<li>un second curseur, « Vitesse max. », la vitesse maximale "
                    "(<code>self.maxSpeedSlider</code>), de 1 à 9 cases par pas, qui part de 5. "
                    "Le slot <code>requestMaxSpeed()</code> la borne et l'envoie, comme "
                    "<code>setMaxSpeed()</code> de la fenêtre, sans réinitialiser. La borne "
                    "supérieure est <code>Traffic.SPEED_LIMIT</code>, 9 (notion 3.1) ;</li>"
                    "<li>une liste déroulante (<code>QComboBox</code>), « Voitures » "
                    "(<code>self.carCountCombo</code>), de 20 à 400 voitures, qui part de 40. "
                    "Chaque choix porte son nombre, que <code>currentData()</code> rend, et "
                    "<code>applyCarCount()</code> le demande à <code>requestCarCount()</code>.</li>"
                    "</ul>"
                    "Chaque contrôle part de la valeur que les étapes précédentes ont laissée : la "
                    "probabilité 1 de l'étape « Valider avant modify() », la vitesse maximale par "
                    "défaut, et les 40 voitures de l'étape précédente. Chaque slot écrit dans la "
                    "lecture la valeur qu'il envoie."
                    "<br><br>Démarrez le moteur (<b>Start</b>), puis baissez « Ralentir » à 25 % : "
                    "les voitures repartent. Changez la vitesse maximale en marche : le temps "
                    "continue. Changez le nombre de voitures : le moteur s'arrête, son horloge "
                    "repart de zéro, et il faut le redémarrer. À 240 voitures et plus, la plupart "
                    "des voitures restent arrêtées : la route est saturée."
                ),
                run=self._exploreSettings,
                codeSource=(self.connectControls, self.applySlowdownPercent, self.requestMaxSpeed,
                            self.applyCarCount),
                references=[("QSimulationEngine.modify", edustem_doc_url(QSimulationEngine, "modify"))],
            ),
        ]
