"""Notion 3.1 : la simulation du trafic, le second exemple publié avec le moteur.

Le code montré est le source réel de `traffic.py` et de
`q_traffic_view.py`, dans l'exemple `edustem.pyside6.simulation.examples.traffic` :
l'état figé `TrafficState` et la simulation `Traffic`, puis la vue
`QTrafficView`, son plan et ses méthodes de dessin. La notion
ne montre que ce qui change par rapport à l'exemple des balles (notion
2.1) : un modèle à hasard rejoué, un historique circulaire dans l'état, un
pas confié à une méthode de règles, des réglages en marche ou par
réinitialisation.

Étapes couvertes : récapitulatif du contrat ; le modèle, ses unités et le
constructeur ; l'état et son historique ; `reset()` ; `step()` et
`next_speeds()` ; les réglages ; la vue de l'exemple, dérivée de
`QSimulationView`, et ses deux zones ; le diagramme, une `QImage` sur
l'historique, et sa table de couleurs ; l'anneau, son image et le centre
des voitures, puis les disques écrits par diffusion ; l'application
branchée au moteur. Pas d'étape « À vous » : la notion
lit du code. Une annexe « Vérification explicite, hors du moteur » essaie la simulation hors du
moteur.

Code propre à la notion, au niveau du module : `TrafficTrials`, les essais
de l'annexe.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, arrête
et détruit les moteurs, puis remplace la vue par une vue neuve, créée par
la méthode montrée `createView()`. La vue et le panneau restent cachés
jusqu'à la dernière étape.

Chaque étape est une méthode de `QTopicTrafficTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine, periodForRate
from ...simulation.core.simulation_contract import Simulation
from ...simulation.examples.traffic.q_traffic_view import QTrafficView
from ...simulation.examples.traffic.traffic import Traffic, TrafficState
from ...simulation.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url, edustem_page_url, numpy_doc_url, qt_doc_url
from ..common.private_members import private_member
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The rules of the contract, from the docstring of Simulation: repeated wherever the contract is.
_RulesTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Membre</th><th>Règle du contrat</th></tr>"
    "<tr><td><code>dt</code></td><td>Le pas de temps, en secondes, strictement positif, fini et "
    "constant : il ne change jamais.</td></tr>"
    "<tr><td><code>reset()</code></td><td>Restaure tout l'état initial, même après une "
    "modification. Les réglages de la simulation, eux, restent.</td></tr>"
    "<tr><td><code>step()</code></td><td>Avance l'état de <code>dt</code>. Aucune entrée ni sortie "
    "(ni fichier, ni affichage). Se termine toujours : le moteur ne peut pas interrompre un pas en "
    "cours.</td></tr>"
    "<tr><td><code>frozen_state()</code></td><td>Copie l'état et ne calcule pas. Rend l'état figé, "
    "une classe de données <code>@dataclass(frozen=True)</code>, dont les tableaux passent par "
    "<code>frozen_copy()</code>.</td></tr>"
    "</table>"
)

# The article on the model, in French (checked on 2026-11-21).
_NagelSchreckenbergUrl = "https://fr.wikipedia.org/wiki/Mod%C3%A8le_de_Nagel-Schreckenberg"

# The four rules of the Nagel-Schreckenberg model, from the docstring of Traffic.
_ModelTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Règle</th><th>Effet</th></tr>"
    "<tr><td>1. Accélérer</td><td>La vitesse augmente d'une case par pas, jusqu'à la vitesse "
    "maximale.</td></tr>"
    "<tr><td>2. Freiner</td><td>La vitesse ne dépasse pas le nombre de cases libres devant : aucune "
    "voiture ne touche celle qui la précède.</td></tr>"
    "<tr><td>3. Ralentir au hasard</td><td>Avec une probabilité fixée, une voiture qui roule perd "
    "une case par pas.</td></tr>"
    "<tr><td>4. Avancer</td><td>La voiture avance d'autant de cases que sa vitesse, en faisant le "
    "tour de l'anneau.</td></tr>"
    "</table>"
)


class TrafficTrials:
    """Des vérifications explicites de l'exemple du trafic, hors du moteur.

    Chacune rend ses lignes de lecture. Elles essaient la simulation. Ni la
    simulation ni le contrat n'en ont besoin. La page écrit leurs lignes dans
    la lecture, au format `appel -> valeur`.
    """

    def read_initial_state(self) -> list[str]:
        """Crée le trafic, puis lit son état initial.

        Lit aussi le premier rang de son historique.
        """
        state = Traffic().frozen_state()
        return [f"state.positions[:5] -> {state.positions[:5]}",
                f"state.speeds[:5] -> {state.speeds[:5]}",
                f"state.head -> {state.head}",
                f"state.filled -> {state.filled}",
                f"state.ordered_history()[0, :12] -> {state.ordered_history()[0, :12]}"]

    def step_ten_times(self) -> list[str]:
        """Fait dix pas, puis lit les cinq premières voitures.

        Lit aussi les compteurs de l'historique.
        """
        traffic = Traffic()
        for _ in range(10):
            traffic.step()
        state = traffic.frozen_state()
        return [f"state.positions[:5] -> {state.positions[:5]}",
                f"state.speeds[:5] -> {state.speeds[:5]}",
                f"state.head -> {state.head}",
                f"state.filled -> {state.filled}"]

    def change_settings(self) -> list[str]:
        """Change la vitesse maximale en marche, puis le nombre de voitures.

        Tente ensuite une probabilité invalide.
        """
        traffic = Traffic()
        for _ in range(10):
            traffic.step()
        traffic.set_max_speed(2)
        traffic.step()
        state = traffic.frozen_state()
        lines = [f"state.speeds.max() -> {state.speeds.max()}",
                 f"state.filled -> {state.filled}"]
        traffic.set_count(40)
        state = traffic.frozen_state()
        lines += [f"state.count -> {state.count}",
                  f"state.filled -> {state.filled}",
                  f"traffic.max_speed -> {traffic.max_speed}"]
        try:
            traffic.set_slowdown(1.5)
        except ValueError as error:
            lines.append(f"traffic.set_slowdown(1.5) -> ValueError: {error}")
        return lines


class QTopicTrafficTab(QWidget):
    """Onglet de la notion 3.1 : la simulation du trafic, lue dans le source de l'exemple publié.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur du trafic, créé par la dernière étape, ou None
            avant elle.
        view: La vue du trafic, créée par `createView` ; remplacée par une
            vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        readout: La lecture sous la zone de contenu (outil présenté en 1.1).
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "La simulation du trafic"
    TabToolTip = "Traffic : un modèle de trafic à hasard rejoué, un historique circulaire, des réglages en marche"
    RecommendedPanelWidth = 720
    Objective = (
        "Lire ce que le second exemple change au patron du chapitre 2 : un modèle à hasard rejoué, un "
        "historique circulaire dans l'état, un pas vectorisé par une méthode de règles, des "
        "réglages qui agissent en marche ou par la réinitialisation, et une vue qui dessine par "
        "images."
    )
    KeyConcepts = [
        "Le second exemple suit le patron du premier : seul ce qui change se lit.",
        "Quatre règles simples, appliquées à toutes les voitures à la fois, font naître des bouchons "
        "sans cause.",
        "L'historique est un tableau écrit en rond : un pas écrit un seul rang, sans rien décaler.",
        "La réinitialisation recrée le générateur du hasard : la même trajectoire se rejoue.",
        "Une méthode publique de règles, qui reçoit et rend des tableaux, se redéfinit et se teste "
        "seule.",
        "Certains réglages agissent au pas suivant ; un autre recrée l'état.",
        "La vue dessine par images : numpy écrit des octets, une QImage les lit sans copie, et une "
        "table de couleurs les colore.",
    ]
    KeyApis = [
        "TrafficState", "TrafficState.ordered_history", "TrafficState.mean_speed",
        "TrafficState.stopped_count", "Traffic", "Traffic.dt", "Traffic.reset", "Traffic.step",
        "Traffic.next_speeds", "Traffic.frozen_state", "Traffic.set_slowdown", "Traffic.set_max_speed",
        "Traffic.set_count", "QTrafficView", "QTrafficView.paintState", "QImage.setColorTable",
        "QPainter.drawImage",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None

        self.createView()
        self.createPanel()
        self.readout = QReadoutLabel()
        # The view and the panel stay hidden until the last step.
        self.view.setVisible(False)
        self.panel.setVisible(False)

        # The view on top, over the whole width: the diagram needs it. The panel and the readout below.
        contentColumn = QWidget()
        self.contentLayout = QVBoxLayout(contentColumn)
        self.contentLayout.addWidget(self.view, 1)
        bottomRow = QHBoxLayout()
        bottomRow.addWidget(self.panel)
        bottomRow.addWidget(self.readout, 1, Qt.AlignmentFlag.AlignTop)
        self.contentLayout.addLayout(bottomRow)
        self.contentLayout.addStretch(0)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Débranche le panneau, arrête et détruit les moteurs, remplace la vue, cache la vue et le panneau, vide la lecture."""
        self.panel.setEngine(None)
        self.panel.setView(None)
        shutDownEngines(self)
        self.engine = None
        oldView = self.view
        self.createView()
        self.view.setVisible(False)
        self.contentLayout.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.panel.setVisible(False)
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def _patternOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def _modelOnly(self) -> None:
        """Un plan, un constructeur et une propriété : rien ne s'exécute."""

    def _stateOnly(self) -> None:
        """Une classe de données et une méthode : rien ne s'exécute."""

    def _resetOnly(self) -> None:
        """Deux méthodes de la simulation : rien ne s'exécute."""

    def _stepOnly(self) -> None:
        """Deux méthodes de la simulation : rien ne s'exécute."""

    def _settingsOnly(self) -> None:
        """Un plan : rien ne s'exécute."""

    def _viewOnly(self) -> None:
        """Le plan de la vue : rien ne s'exécute."""

    def _drawingOnly(self) -> None:
        """Des méthodes de dessin de la vue : rien ne s'exécute."""

    def createView(self) -> None:
        """Crée la vue du trafic, vide (notion 2.2)."""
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

    def _watchTraffic(self) -> None:
        """Assemble l'application du trafic, puis montre la vue et le panneau."""
        self.setUpTraffic()
        self.view.show()
        self.panel.show()

    def readInitialState(self) -> None:
        """Fait l'essai de l'état initial, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().read_initial_state()
        self.readout.setText("\n".join(lines))

    def stepTenTimes(self) -> None:
        """Fait l'essai des dix pas, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().step_ten_times()
        self.readout.setText("\n".join(lines))

    def changeSettings(self) -> None:
        """Fait l'essai des réglages, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().change_settings()
        self.readout.setText("\n".join(lines))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le patron du chapitre 2",
                explanation=(
                    "Rien de nouveau : le contrat de la notion 1.1, que la simulation des balles "
                    "implémente (notion 2.1). Une simulation fournit au moteur quatre membres, et "
                    "respecte une règle pour chacun :<br>" + _RulesTable + QStepWalkthrough.DiagramMarker +
                    "<br>Le contrat ne l'exige pas, mais c'est une bonne pratique : traiter tous "
                    "les éléments d'un coup avec numpy (notion 3.5). Le trafic la suit."
                    "<br><br>Ce chapitre lit un second exemple publié avec la bibliothèque, le paquet "
                    "<code>edustem.pyside6.simulation.examples.traffic</code> : des voitures sur une "
                    "route circulaire. Il suit le patron de l'exemple des balles : une simulation "
                    "sans Qt, une vue, une fenêtre et <code>main()</code>, avec les mêmes "
                    "conventions. Ses docstrings sont en français ; ses commentaires et ses textes "
                    "d'interface sont en anglais."
                    "<br><br>Cette notion lit les modules <code>traffic.py</code> et "
                    "<code>q_traffic_view.py</code>, et ne montre que ce qui change : un modèle où le "
                    "hasard se rejoue, un historique dans l'état, un pas confié à une méthode de "
                    "règles, des réglages qui agissent en marche, une vue qui dessine par images. Ce "
                    "récapitulatif ne crée rien : la notion ouvre un nouvel exemple, et repart de "
                    "zéro."
                ),
                run=self._patternOnly,
                codeSource=(),
                diagram=uml_diagram("contract"),
                diagramNote=(
                    "<b>Référence</b> : le contrat, en UML. On ne le recopie pas : "
                    "une simulation en hérite et redéfinit ses quatre membres abstraits."
                ),
                references=[
                    ("Simulation", edustem_doc_url(Simulation)),
                    ("L'exemple du trafic", edustem_page_url("traffic_example")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le modèle : quatre règles sur un anneau",
                explanation=(
                    "Le modèle de Nagel et Schreckenberg décrit une route à une seule voie, à sens "
                    "unique, découpée en cases. Les voitures roulent donc toutes dans le même sens, "
                    "en file. La route est un anneau : une voiture qui en sort par la fin revient au "
                    "début. Une case contient au plus une voiture. Le temps avance par pas, et à "
                    "chaque pas, toutes les voitures appliquent en même temps quatre règles :"
                    "<br>" + _ModelTable +
                    "<br><br>Personne ne dépasse : l'ordre de la file se garde. La règle 3 suffit à "
                    "faire naître des bouchons sans aucune cause extérieure. Une voiture ralentit, "
                    "celle de derrière doit freiner, puis la suivante. Le bouchon remonte ainsi la "
                    "file, à contre-sens des voitures. L'<a href='" + _NagelSchreckenbergUrl + "'>"
                    "article de Wikipédia sur le modèle</a> en donne l'origine, en physique, et le "
                    "présente comme un automate cellulaire : l'espace et le temps découpés en cases "
                    "et en pas, et les mêmes règles appliquées partout."
                    "<br><br><b>Les unités.</b> La classe <code>Traffic</code> hérite de "
                    "<code>Simulation[TrafficState]</code> (étape suivante). Ses constantes de classe : une case "
                    "mesure <code>CELL_LENGTH</code>, 7,5 m ; l'historique garde "
                    "<code>HISTORY_LENGTH</code> pas, 300 (étape suivante) ; la vitesse maximale ne "
                    "dépasse jamais <code>SPEED_LIMIT</code>, 9 cases par pas. La propriété "
                    "<code>dt</code> vaut 1,0 : un pas dure une seconde, et la vitesse ×1 du moteur suit la "
                    "montre. Une vitesse se compte en cases par pas : 1 case par pas vaut 7,5 m/s, "
                    "soit 27 km/h ; la vitesse maximale par défaut, 5, vaut 135 km/h."
                    "<br><br><b>Le constructeur</b> suit le patron de <code>BouncingBalls</code> "
                    "(notion 2.1). Il vérifie ses arguments dans le fil de l'appelant et lève "
                    "<code>ValueError</code>. Le constructeur range ensuite les réglages de la simulation :"
                    "<ul>"
                    "<li><code>count</code>, le nombre de voitures, 80 par défaut ;</li>"
                    "<li><code>road_length</code>, le nombre de cases de l'anneau, 400 par défaut, "
                    "soit 3 km ;</li>"
                    "<li><code>max_speed</code>, la vitesse maximale, 5 cases par pas ;</li>"
                    "<li><code>slowdown</code>, la probabilité de ralentir de la règle 3, "
                    "0,25 ;</li>"
                    "<li><code>seed</code>, la graine du hasard.</li>"
                    "</ul>"
                    "Il déclare enfin l'état, que <code>reset()</code> remplit : un générateur du "
                    "hasard (son type, <code>np.random.Generator</code>), deux tableaux vides "
                    "d'entiers sur 64 bits, l'historique et ses deux compteurs."
                ),
                run=self._modelOnly,
                codeSource=(Outline(Traffic, members=["CELL_LENGTH", "HISTORY_LENGTH", "SPEED_LIMIT", "__init__", "dt"],
                                    complete=["__init__", "dt"]),),
                references=[
                    ("Traffic", edustem_doc_url(Traffic)),
                    ("Traffic.dt", edustem_doc_url(Traffic, "dt")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'état et son historique circulaire : TrafficState",
                explanation=(
                    "La classe <code>TrafficState</code> est l'état figé, le type <code>S</code> du contrat. "
                    "Ses champs :"
                    "<ul>"
                    "<li><code>positions</code> : les cases des voitures, un tableau d'entiers de "
                    "forme (n,). La voiture <code>i + 1</code> est devant la voiture "
                    "<code>i</code> ; la dernière a la première devant elle, un tour plus "
                    "loin ;</li>"
                    "<li><code>speeds</code> : leurs vitesses, en cases par pas, de même forme ;</li>"
                    "<li><code>history</code> : l'historique, un tableau de forme (300, 400) "
                    "d'entiers sur 8 bits (<code>np.int8</code>). Un rang par pas, une colonne par "
                    "case : chaque case porte la vitesse de sa voiture, ou −1 si elle est "
                    "vide ;</li>"
                    "<li><code>head</code> et <code>filled</code> : le rang où s'écrira le prochain "
                    "pas, et le nombre de rangs déjà écrits ;</li>"
                    "<li><code>road_length</code>, <code>max_speed</code> et "
                    "<code>cell_length</code> : copiés de la simulation, pour que l'état figé se "
                    "suffise à lui-même.</li>"
                    "</ul>"
                    "<b>Un historique circulaire.</b> Le tableau s'écrit en rond. Chaque pas écrit "
                    "le rang <code>head</code>, puis <code>head</code> avance d'un rang. Après le "
                    "dernier rang, il revient au rang 0, et le pas suivant écrase le plus ancien. "
                    "Un pas n'écrit donc qu'un rang, sans rien copier ni décaler. "
                    "La méthode <code>ordered_history()</code> remet les rangs écrits dans l'ordre du "
                    "temps, du plus ancien au plus récent. La fonction <code>np.arange(a, b)</code> rend les entiers "
                    "de a à b − 1, et le modulo ramène un rang négatif à la fin du tableau. "
                    "Indexer par un tableau d'entiers rend une copie."
                    "<br><br>Pourquoi un tableau numpy, et non une liste de rangs ? Une liste reste "
                    "modifiable, même dans une classe de données figée, et "
                    "<code>check_simulation()</code> ne le signale pas : elle ne vérifie que les "
                    "tableaux numpy. Et décaler tout l'historique à chaque pas, par "
                    "<code>np.roll</code>, une fonction qui décale un tableau en rond (étape "
                    "« step() : les règles, vectorisées »), en copierait tout le contenu : 120 000 cases par pas, "
                    "au lieu des 400 d'un seul rang."
                    "<br><br>Trois autres membres se calculent sur l'état figé, dans le fil de "
                    "l'interface : <code>count</code>, le nombre de voitures ; "
                    "<code>mean_speed()</code>, leur vitesse moyenne en mètres par seconde ; "
                    "<code>stopped_count()</code>, le nombre de voitures arrêtées. "
                    "L'expression <code>(self.speeds == 0).sum()</code> compte les éléments vrais d'un masque. "
                    "La fenêtre de l'exemple en tire sa barre d'état."
                    "<br><br>La méthode <code>frozen_state()</code> copie les trois tableaux par "
                    "<code>frozen_copy()</code>, historique compris, et ne calcule rien. Copier "
                    "l'historique de 120 ko coûte quelques dizaines de microsecondes ; la notion "
                    "3.5 mesure cette charge."
                ),
                run=self._stateOnly,
                codeSource=(TrafficState, Traffic.frozen_state),
                references=[
                    ("TrafficState", edustem_doc_url(TrafficState)),
                    ("TrafficState.ordered_history", edustem_doc_url(TrafficState, "ordered_history")),
                ],
            ),
            QStepWalkthrough.Step(
                title="reset() : le générateur recréé",
                explanation=(
                    "La méthode <code>reset()</code> remplit l'état en trois temps, que ses commentaires "
                    "annoncent :"
                    "<ul>"
                    "<li>un générateur neuf, de même graine : la suite des nombres tirés repart "
                    "du début ;</li>"
                    "<li>les voitures, également espacées et à l'arrêt. "
                    "L'expression <code>np.arange(count) * road_length // max(count, 1)</code> place la voiture "
                    "i à la case i × 400 ÷ 80 = 5i ; <code>max(count, 1)</code> évite une "
                    "division par zéro sans voiture ;</li>"
                    "<li>un historique vide, −1 partout (<code>np.full</code>), puis son premier "
                    "rang, l'état initial.</li>"
                    "</ul>"
                    "La méthode privée <code>__record()</code> écrit un rang. La variable "
                    "<code>row</code> désigne le rang <code>head</code> de l'historique, sans le copier : écrire dans "
                    "<code>row</code> écrit dans l'historique. Un indice entier seul rend ainsi une "
                    "vue sur le tableau ; un tableau d'indices, lui, rend une copie (étape précédente). L'affectation <code>row[:] = -1</code> "
                    "vide le rang. L'affectation <code>row[self.__positions] = self.__speeds</code> écrit, dans la case de "
                    "chaque voiture, sa vitesse : indexer par un tableau d'entiers écrit un élément "
                    "par voiture. numpy convertit les vitesses au type du rang, <code>int8</code>. Puis <code>head</code> avance, modulo "
                    "<code>HISTORY_LENGTH</code>, et <code>filled</code> s'arrête à "
                    "<code>HISTORY_LENGTH</code>."
                    "<br><br><b>Le hasard ne sert que dans <code>step()</code></b> : l'état initial "
                    "n'en dépend pas. Un générateur créé dans le constructeur, et jamais "
                    "recréé dans <code>reset()</code>, passerait donc encore <code>check_simulation()</code>, qui ne compare que "
                    "l'état juste après <code>reset()</code>. Seule la trajectoire changerait "
                    "d'une réinitialisation à l'autre. La notion 3.2 écrit le test qui le voit."
                ),
                run=self._resetOnly,
                codeSource=(Traffic.reset, private_member(Traffic, "record")),
                references=[
                    ("Traffic.reset", edustem_doc_url(Traffic, "reset")),
                    ("numpy.full", numpy_doc_url("full")),
                ],
            ),
            QStepWalkthrough.Step(
                title="step() : les règles, vectorisées",
                explanation=(
                    "La méthode <code>step()</code> avance toutes les voitures d'un pas, sans boucle Python. "
                    "Ses commentaires suivent les règles du modèle :"
                    "<ul>"
                    "<li><b>0.</b> Les cases libres devant chaque voiture. "
                    "La fonction <code>np.roll(positions, -1)</code> décale le tableau d'un rang vers la "
                    "gauche, en rond : son élément i est la position de la voiture i + 1, celle "
                    "de devant. On retire la position de la voiture, puis 1 : il reste les cases "
                    "libres entre les deux. Le modulo referme l'anneau. La dernière voiture, en "
                    "case 395, voit la première en case 0 : (0 − 395 − 1) % 400 = 4 cases "
                    "libres ;</li>"
                    "<li><b>1 à 3.</b> Un tirage par voiture. "
                    "L'appel <code>self.__rng.random(count)</code> rend <code>count</code> nombres entre 0 "
                    "et 1, et la comparaison avec <code>slowdown</code> marque, en moyenne, une "
                    "voiture sur quatre. La méthode <code>next_speeds()</code> applique les trois règles ;</li>"
                    "<li><b>4.</b> Chaque voiture avance de sa vitesse, modulo la longueur de "
                    "l'anneau ; puis <code>__record()</code> écrit le rang du pas.</li>"
                    "</ul>"
                    "La méthode <code>next_speeds(speeds, gaps, dawdle)</code> reçoit trois tableaux de forme "
                    "(n,) : les vitesses, les cases libres, et un masque, vrai pour chaque voiture "
                    "qui ralentit au hasard. Elle rend les vitesses du pas suivant, dans un "
                    "tableau neuf. La règle 1 prend le plus petit de <code>speeds + 1</code> et de "
                    "la vitesse maximale, élément par élément (<code>np.minimum</code> ; un nombre en "
                    "second argument vaut pour chaque élément) ; "
                    "<code>speeds + 1</code> crée un tableau neuf, et l'argument reste intact. La "
                    "règle 2 prend le plus petit de cette vitesse et des cases libres. La règle 3 "
                    "combine deux masques : <code>&amp;</code> est vrai là où les deux le sont. "
                    "La condition <code>speeds &gt; 0</code> garde une vitesse nulle à zéro : une "
                    "vitesse ne devient jamais négative. Une voiture que la règle 2 arrête "
                    "repartira au pas suivant, si la place se libère devant elle."
                    "<br><br>Cette méthode est publique : une sous-classe la redéfinit pour "
                    "changer les règles, et un test l'appelle seule, sans hasard (notion 3.2)."
                ),
                run=self._stepOnly,
                codeSource=(Traffic.step, Traffic.next_speeds),
                references=[
                    ("Traffic.next_speeds", edustem_doc_url(Traffic, "next_speeds")),
                    ("numpy.roll", numpy_doc_url("roll")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les réglages : en marche ou par reset()",
                explanation=(
                    "Quatre propriétés rendent les réglages de la simulation : "
                    "<code>count</code>, <code>road_length</code>, <code>max_speed</code> et "
                    "<code>slowdown</code>. Trois méthodes en changent un. Dans une application, "
                    "on ne les appelle que par <code>modify()</code>, dans le fil du moteur "
                    "(notion 3.3). Deux sortes de réglages :"
                    "<ul>"
                    "<li><code>set_slowdown()</code> et <code>set_max_speed()</code> agissent au "
                    "pas suivant, sans réinitialiser : le temps continue ;</li>"
                    "<li><code>set_count()</code> recrée l'état : d'autres voitures demandent "
                    "d'autres tableaux. Il appelle lui-même <code>self.reset()</code>, comme "
                    "<code>set_count()</code> des balles (notion 2.1).</li>"
                    "</ul>"
                    "Un réglage survit à la réinitialisation, comme le veut le contrat : après "
                    "<code>set_count()</code>, la vitesse maximale et la probabilité de ralentir "
                    "restent celles d'avant."
                    "<br><br>Chaque réglage refuse une valeur invalide par <code>ValueError</code>. "
                    "C'est un garde-fou, pas la validation. Dans le moteur, cette exception serait "
                    "levée dans son fil, et le mènerait à l'état Erreur (notion 3.6). L'interface "
                    "valide donc la valeur avant de l'envoyer (notion 3.3)."
                ),
                run=self._settingsOnly,
                codeSource=(Outline(Traffic, members=["count", "road_length", "max_speed", "slowdown", "set_max_speed",
                                                      "set_slowdown", "set_count"],
                                    complete=["set_max_speed", "set_slowdown", "set_count"]),),
                references=[
                    ("Traffic.set_max_speed", edustem_doc_url(Traffic, "set_max_speed")),
                    ("Traffic.set_count", edustem_doc_url(Traffic, "set_count")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La vue de l'exemple : QTrafficView",
                explanation=(
                    "La classe <code>QTrafficView</code>, du module <code>q_traffic_view.py</code>, "
                    "est la vue de l'exemple. La vue des balles dérive de "
                    "<code>QSimulationView[BouncingBallsState]</code> (notion 2.2) ; celle-ci dérive de "
                    "<code>QSimulationView[TrafficState]</code> : la base garde le dernier "
                    "instantané, demande un dessin, mesure chaque image et émet "
                    "<code>framePainted</code>. La vue n'écrit que ce qui lui est propre."
                    + QStepWalkthrough.DiagramMarker +
                    "Le code montre son plan ; le constructeur, <code>paintState()</code>, "
                    "<code>sizeHint()</code> et <code>__areas()</code> y sont en entier :"
                    "<ul>"
                    "<li>quatre constantes de classe, que <code>Final</code> déclare constantes "
                    "(notion 2.1) : le fond, <code>BackgroundColor</code> ; la route, "
                    "<code>RoadColor</code> ; <code>SpeedColors</code>, cinq couleurs du rouge (à "
                    "l'arrêt) au vert (à la vitesse maximale) ; et <code>_Margin</code>, l'espace "
                    "laissé autour et entre les deux dessins, en pixels. L'annotation "
                    "<code>tuple[QColor, ...]</code> désigne un tuple d'un nombre quelconque de "
                    "<code>QColor</code> : ici, les trois points font partie du type ;</li>"
                    "<li><code>__init__(parent=None)</code> passe <code>TrafficState</code> au "
                    "constructeur de la base, puis règle la politique de taille et le fond, comme "
                    "la vue des balles ;</li>"
                    "<li><code>paintState(painter, state)</code> partage la vue en deux zones, puis "
                    "fait deux dessins, chacun dans sa méthode privée : le diagramme espace-temps, "
                    "une colonne par case et un rang par pas, et l'anneau (étapes suivantes) ;</li>"
                    "<li><code>sizeHint()</code> rend la taille préférée de la vue, 800 × 400 "
                    "pixels. Son commentaire le dit : un choix arbitraire, qui ne fixe que la taille "
                    "demandée à l'ouverture.</li>"
                    "</ul>"
                    "<b>Pourquoi passer le type de l'état.</b> La notion 2.2 l'a dit en une phrase ; "
                    "voici la raison. Le premier argument du constructeur de la base, "
                    "<code>stateType</code>, est la classe de l'état figé que la vue sait dessiner : ici, "
                    "<code>TrafficState</code>. L'en-tête <code>QSimulationView[TrafficState]</code> "
                    "ne suffit pas. Un paramètre de type sert aux vérificateurs de types : à "
                    "l'exécution, la base n'a pas de moyen simple de lire <code>S</code>. Elle "
                    "reçoit donc la classe elle-même, comme une valeur. Son slot "
                    "<code>showSnapshot()</code> s'en sert à chaque instantané, par "
                    "<code>isinstance(snapshot.state, stateType)</code>. Un instantané dont l'état figé est d'un autre "
                    "type, venu d'un moteur mal branché, est ignoré : la vue garde le précédent. La "
                    "méthode <code>paintState()</code> ne reçoit ainsi jamais un état figé qu'elle ne "
                    "saurait pas dessiner."
                    "<br><br><i>Pour l'exemple</i> : la méthode privée <code>__areas()</code> rend "
                    "deux rectangles <code>QRectF</code>, un carré à gauche pour l'anneau, centré en "
                    "hauteur, et le reste à droite pour le diagramme. Le côté du carré est le plus "
                    "petit de deux longueurs : la hauteur moins deux marges, et (largeur − 3 marges) "
                    "÷ 2. Le carré tient ainsi dans la hauteur, et le diagramme garde au moins la "
                    "largeur du carré. Les appels <code>max(…, 1)</code> gardent un pixel au moins "
                    "dans un widget minuscule."
                ),
                run=self._viewOnly,
                codeSource=(Outline(QTrafficView, complete=["__init__", "paintState", "sizeHint", "__areas"]),),
                diagram=uml_diagram("view-traffic"),
                references=[
                    ("QTrafficView", edustem_doc_url(QTrafficView)),
                    ("QTrafficView.paintState", edustem_doc_url(QTrafficView, "paintState")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le diagramme : une QImage sur l'historique",
                explanation=(
                    "La méthode <code>__paintDiagram()</code> dessine tout l'historique en un seul "
                    "appel. Elle ne calcule aucune couleur case par case, ni en Python ni avec "
                    "numpy : l'historique est déjà une image, un octet par case, la vitesse de la "
                    "voiture ou -1. Ses commentaires numérotent quatre temps :"
                    "<ul>"
                    "<li><b>1.</b> La méthode <code>ordered_history()</code> (étape « L'état et "
                    "son historique ») rend les rangs du plus ancien au plus récent, en "
                    "<code>int8</code>. La méthode <code>view(np.uint8)</code> d'un tableau numpy "
                    "relit les mêmes octets comme des entiers positifs, sans les copier : une "
                    "vitesse reste elle-même, -1 devient 255. En <code>int8</code>, -1 s'écrit "
                    "11111111 en binaire : lus sans signe, ces huit bits valent 255 ;</li>"
                    "<li><b>2.</b> Le constructeur <code>QImage(data, width, height, bytesPerLine, "
                    "format)</code> construit une image sur le tampon du tableau, "
                    "<code>cells.data</code>, sans le copier. L'attribut <code>strides</code> d'un "
                    "tableau numpy donne, pour chaque axe, les octets à sauter pour passer à "
                    "l'élément suivant : son premier élément, ici, est la longueur d'un rang en "
                    "octets, <code>width</code>, puisqu'un octet fait une case. Le tableau doit vivre tant que l'image "
                    "sert, ici jusqu'à <code>drawImage()</code>. Au format "
                    "<code>Format_Indexed8</code>, chaque octet est un indice dans une table de 256 "
                    "couleurs, que <code>setColorTable()</code> reçoit ;</li>"
                    "<li><b>3.</b> La méthode <code>drawImage(target, image)</code> du peintre "
                    "dessine l'image étirée sur le rectangle <code>target</code>. Qt traduit les "
                    "octets en couleurs pendant le dessin, en C++. La hauteur de "
                    "<code>target</code> suit les rangs remplis : le diagramme descend à mesure "
                    "que l'historique se remplit. La fonction <code>len()</code> d'un tableau 2D "
                    "rend son nombre de rangs : <code>len(state.history)</code> vaut 300 ;</li>"
                    "<li><b>4.</b> Le cadre se dessine en dernier, par-dessus les bords de "
                    "l'image.</li>"
                    "</ul>"
                    "<b>La table de couleurs.</b> La méthode privée <code>__colorTable(maxSpeed)</code> "
                    "rend une liste de 256 entiers, une couleur par valeur d'un octet. Elle part de "
                    "<code>[transparent] * 256</code>, la même valeur répétée 256 fois. Un octet de 0 "
                    "à <code>SPEED_LIMIT</code>, 9, est une vitesse ; la vue lit cette constante de "
                    "la classe <code>Traffic</code>, jamais une simulation. Tout autre octet, 255 "
                    "compris, reste transparent, <code>Qt.GlobalColor.transparent</code>, et laisse "
                    "voir le fond. Les méthodes <code>rgb()</code> et <code>rgba()</code> de "
                    "<code>QColor</code> rendent une couleur sous la forme d'un entier : "
                    "<code>rgb()</code> la rend opaque, <code>rgba()</code> garde sa transparence, "
                    "totale pour <code>transparent</code>."
                    "<br><br>La vitesse v reçoit la couleur d'indice v × 4 // <code>maxSpeed</code>, "
                    "où 4 est le dernier indice de <code>SpeedColors</code>. À la vitesse maximale "
                    "par défaut, 5, les vitesses 0 et 1 sont rouges ; 2, 3 et 4 passent à l'orange, "
                    "au jaune et au vert clair ; 5 est verte. La table suit le réglage courant, pour "
                    "tout l'historique : après une baisse de la vitesse maximale, les rangs anciens se "
                    "recolorent, et une vitesse restée plus haute que <code>maxSpeed</code> est "
                    "verte, car <code>np.minimum</code> borne son indice à 4. Les indices se "
                    "calculent d'un coup avec numpy ; la boucle remplit ensuite la liste, dix "
                    "éléments."
                    "<br><br>Le coût du dessin dépend ainsi de la taille du widget, et presque pas du "
                    "nombre de voitures. La notion 3.5 le mesure, contre un dessin case par case."
                ),
                run=self._drawingOnly,
                codeSource=(private_member(QTrafficView, "paintDiagram"), private_member(QTrafficView, "colorTable")),
                references=[
                    ("QImage.setColorTable", qt_doc_url("QtGui", "QImage", "setColorTable")),
                    ("QPainter.drawImage", qt_doc_url("QtGui", "QPainter", "drawImage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'anneau, 1 : une image et le centre de chaque voiture",
                explanation=(
                    "La méthode <code>__paintRing()</code> suit la voie du diagramme : numpy écrit "
                    "des octets dans une image, puis l'image se dessine d'un coup. Ses commentaires "
                    "numérotent cinq temps ; cette étape lit les trois premiers, la suivante les "
                    "deux derniers :"
                    "<ul>"
                    "<li><b>1.</b> La route : un cercle sans remplissage, de rayon 0,42 fois le "
                    "côté du carré, d'un trait de 3 % du côté, 2 pixels au moins ;</li>"
                    "<li><b>2.</b> Une image carrée, <code>pixels</code>, remplie de 255, "
                    "transparent, un octet par pixel de l'écran. La méthode "
                    "<code>devicePixelRatioF()</code> du widget rend le nombre de pixels de "
                    "l'écran par pixel du widget : 1,5 sous une mise à l'échelle de 150 %, par "
                    "exemple. Les disques restent ainsi nets : <code>drawImage()</code> ramène "
                    "ensuite les <code>size</code> pixels de l'image sur le carré, mesuré en pixels "
                    "du widget ;</li>"
                    "<li><b>3.</b> Le centre de chaque voiture, pour toutes à la fois. Une case "
                    "devient un angle, compté depuis midi dans le sens des aiguilles ; "
                    "<code>np.sin</code> et <code>np.cos</code> s'appliquent élément par élément. "
                    "L'axe y de Qt pointe vers le bas, d'où le signe moins. Le rayon "
                    "<code>radius</code> est en pixels du widget : multiplié par <code>ratio</code>, "
                    "il passe en pixels de l'image. La fonction <code>np.rint</code> arrondit à l'entier le plus proche, et "
                    "<code>astype(np.intp)</code> donne des entiers du type qui sert d'indice. "
                    "Les tableaux <code>xs</code> et <code>ys</code> ont la forme (n,), une valeur par "
                    "voiture.</li>"
                    "</ul>"
                ),
                run=self._drawingOnly,
                codeSource=(private_member(QTrafficView, "paintRing"),),
                references=[
                    ("QPaintDevice.devicePixelRatioF", qt_doc_url("QtGui", "QPaintDevice", "devicePixelRatioF")),
                    ("numpy.rint", numpy_doc_url("rint")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'anneau, 2 : des disques écrits par diffusion",
                explanation=(
                    "Les deux derniers temps de <code>__paintRing()</code> écrivent un disque "
                    "autour de chaque centre, en une seule affectation, puis dessinent l'image :"
                    "<ul>"
                    "<li><b>4.</b> Le rayon d'un disque, <code>carRadius</code>, vaut r pixels : "
                    "1,2 % du côté, 2 au moins. L'expression "
                    "<code>np.mgrid[-carRadius:carRadius + 1, …]</code> rend deux tableaux de forme "
                    "(2r + 1, 2r + 1) : les décalages en y, puis en x, des pixels d'un carré. Pour "
                    "illustrer, avec r = 1 (le code prend au moins 2), <code>dy</code> vaut [[-1, -1, -1], [0, 0, 0], [1, 1, 1]], et "
                    "<code>dx</code>, sa transposée. Le masque <code>inside</code> garde ceux du "
                    "disque : <code>dy</code> et <code>dx</code> deviennent deux tableaux de forme "
                    "(m,), un élément par pixel du disque.</li>"
                    "<li>Vient ensuite la diffusion (<i>broadcasting</i>). Indexer par "
                    "<code>None</code> ajoute un axe de longueur 1 : <code>ys[:, None]</code> a la "
                    "forme (n, 1). Dans une opération, numpy aligne les formes par la droite, et "
                    "complète la plus courte par des axes de longueur 1 devant : (m,) se lit "
                    "(1, m). Puis il étire chaque axe de longueur 1 pour l'accorder à l'autre "
                    "tableau : (n, 1) + (1, m) donne (n, m). Ainsi, "
                    "<code>ys[:, None] + dy</code> a un rang par voiture et un élément par pixel de "
                    "son disque. La fonction <code>np.clip</code> borne chaque indice dans "
                    "l'image.</li>"
                    "<li>Enfin, indexé par deux tableaux de même forme, "
                    "<code>pixels[rows, columns]</code> prend leurs éléments par couples (rang, "
                    "colonne) : un pixel par couple. La valeur <code>state.speeds[:, None]</code>, "
                    "de forme (n, 1), est étirée de même : chaque voiture écrit sa vitesse, l'octet "
                    "de sa couleur, dans ses m pixels ;</li>"
                    "<li><b>5.</b> L'image lit ce tampon sans le copier, reçoit la table de "
                    "couleurs, puis se dessine sur le carré, comme le diagramme.</li>"
                    "</ul>"
                    "Un appel de dessin par voiture coûterait des millisecondes sur une longue "
                    "route. Ici, le coût dépend surtout de la taille du carré."
                ),
                run=self._drawingOnly,
                codeSource=(private_member(QTrafficView, "paintRing"),),
                references=[
                    ("numpy.mgrid", numpy_doc_url("mgrid")),
                    ("numpy.clip", numpy_doc_url("clip")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le trafic à l'œuvre",
                explanation=(
                    "La méthode <code>setUpTraffic()</code> assemble l'application comme en notion "
                    "2.3 : le moteur, la vue branchée "
                    "dans la même méthode (la règle du branchement), le panneau, "
                    "<code>setView()</code> pour compter les images, puis le tic ; la livraison "
                    "garde son défaut, 16 ms. Le tic vise 60 tics par seconde, comme la fenêtre "
                    "de l'exemple, <code>QTrafficWindow</code> (notion 3.3) : "
                    "<code>periodForRate(60.0)</code> rend 17 ms, soit environ 59 tics par seconde. "
                    "Avec <code>dt</code> = 1 s, à ×1, un tic sur soixante environ fait un pas. Un "
                    "tic fréquent sert quand la vitesse monte : à ×10, un pas tous les six tics, "
                    "réparti sur la seconde plutôt que dix pas d'un coup (notion 3.4). Ces lignes "
                    "sont connues ; la nouveauté est ce que montre la vue."
                    "<br><br><b>Lire la vue.</b> À gauche, l'anneau : chaque voiture est un disque, "
                    "et sa couleur dit sa vitesse. À droite, le diagramme espace-temps : une "
                    "colonne par case, un rang par pas, le temps qui descend. Une voiture y trace "
                    "une ligne qui descend vers la droite. Un bouchon est une bande rouge, qui "
                    "remonte vers la gauche à mesure que le temps passe."
                    "<br><br>Le moteur est arrêté. Ce guide, l'application que vous lisez, met le "
                    "moteur en pause quand on quitte cette notion, et le relance au retour s'il "
                    "tournait."
                    "<br><br><i>Essai</i> : Start. À ×1, un pas par seconde : la route suit la "
                    "montre. Passez ensuite à ×10 dans le panneau, et attendez qu'un bouchon "
                    "naisse."
                ),
                run=self._watchTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[
                    ("QSimulationEngine.setTickPeriod", edustem_doc_url(QSimulationEngine, "setTickPeriod")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : l'état initial et le premier rang",
                explanation=(
                    "Ces essais exercent la simulation sans moteur. <b>Ils ne font partie ni de "
                    "la simulation ni du contrat</b> : ils montrent ce que fait chaque membre, et "
                    "rien ne les exige."
                    "<br><br>La classe <code>TrafficTrials</code> a été écrite pour ce guide, dans "
                    "le module de cette notion, comme les essais des balles (notion 2.1). Chacune "
                    "de ses méthodes fait un essai et rend ses lignes de lecture, au format "
                    "<code>appel -&gt; valeur</code>. La page les réunit par "
                    "<code>\"\\n\".join(lines)</code> (notion 1.1), puis les écrit dans la "
                    "lecture. Le code montre le plan de la classe, et le premier essai en entier."
                    "<br><br>L'essai <code>read_initial_state()</code> crée le trafic et lit son "
                    "état figé. La lecture confirme <code>reset()</code> : les voitures en cases "
                    "0, 5, 10…, à l'arrêt ; un seul rang écrit, <code>head</code> et "
                    "<code>filled</code> à 1 ; dans ce rang, 0, la vitesse d'une voiture arrêtée, "
                    "toutes les cinq cases, et −1 ailleurs."
                ),
                run=self.readInitialState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Outline(TrafficTrials, members=["read_initial_state", "step_ten_times", "change_settings"],
                                    complete=["read_initial_state"]),
                            self.readInitialState),
                references=[("Traffic.reset", edustem_doc_url(Traffic, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : dix pas de step()",
                explanation=(
                    "Comme chaque essai de ces annexes, c'est une méthode de "
                    "<code>TrafficTrials</code>, écrite pour ce guide : elle rend ses lignes de "
                    "lecture, que la page réunit par <code>join()</code>. L'essai "
                    "<code>step_ten_times()</code> fait dix pas, puis lit les cinq premières "
                    "voitures. Les vitesses diffèrent déjà : le hasard a joué. "
                    "Les champs <code>head</code> et <code>filled</code> valent 11 : le rang de l'état "
                    "initial, plus un par pas."
                ),
                run=self.stepTenTimes,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(TrafficTrials.step_ten_times, self.stepTenTimes),
                references=[("Traffic.step", edustem_doc_url(Traffic, "step"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : un réglage en marche, un autre par reset()",
                explanation=(
                    "Comme chaque essai de ces annexes, c'est une méthode de "
                    "<code>TrafficTrials</code>, écrite pour ce guide. L'essai "
                    "<code>change_settings()</code> fait dix pas, abaisse la vitesse maximale à 2, "
                    "puis fait un pas : la plus grande vitesse tombe à 2, et l'historique continue, "
                    "12 rangs. Il passe ensuite à 40 voitures : un seul rang, l'état est neuf. La "
                    "vitesse maximale reste 2 : le réglage a survécu à la réinitialisation. La "
                    "probabilité 1,5 lève enfin <code>ValueError</code>, que l'essai attrape pour "
                    "écrire son message."
                ),
                run=self.changeSettings,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(TrafficTrials.change_settings, self.changeSettings),
                references=[("Traffic.set_count", edustem_doc_url(Traffic, "set_count"))],
            ),
        ]
