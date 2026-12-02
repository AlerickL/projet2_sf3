"""Notion 3.1 : la simulation du trafic, le second exemple publié avec le moteur.

Le code montré est le source réel de `traffic.py` et de
`q_traffic_view.py`, dans l'exemple `edustem.pyside6.simulab.examples.traffic` :
l'état figé `TrafficState` et la simulation `Traffic`, puis la vue
`QTrafficView`, son plan et ses méthodes de dessin. La notion
ne montre que ce qui change par rapport à l'exemple des balles (notion
2.1) : un modèle à hasard rejoué, un historique circulaire dans l'état, un
pas confié à une méthode de règles, des paramètres en direct ou par
réinitialisation.

Étapes couvertes : récapitulatif du contrat ; le modèle, ses unités et le
constructeur ; l'état et son historique ; `reset()` ; `step()` et
`nextSpeeds()` ; les paramètres (`TrafficParameters`), en direct ou par
réinitialisation, et la configuration proposée ; la vue de l'exemple, dérivée de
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

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Simulation
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.traffic import Traffic, TrafficParameters, TrafficState
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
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
    "<tr><td><code>dt</code></td><td>Le pas de temps, en secondes, strictement positif et fini. Il ne "
    "change jamais pendant un pas : le moteur le relit entre deux séries de pas (notion 1.2)."
    "</td></tr>"
    "<tr><td><code>reset()</code></td><td>Restaure tout l'état initial, même après une "
    "modification. Les paramètres de la simulation, eux, restent.</td></tr>"
    "<tr><td><code>step()</code></td><td>Avance l'état de <code>dt</code>. Aucune entrée ni sortie "
    "(ni fichier, ni affichage). Se termine toujours : le moteur ne peut pas interrompre un pas en "
    "cours.</td></tr>"
    "<tr><td><code>frozenState()</code></td><td>Copie l'état et ne calcule pas. Rend l'état figé, "
    "une classe de données <code>@dataclass(frozen=True)</code>, dont les tableaux passent par "
    "<code>frozenCopy()</code>.</td></tr>"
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

    def readInitialState(self) -> list[str]:
        """Crée le trafic, puis lit son état initial.

        Lit aussi le premier rang de son historique.
        """
        state = Traffic().frozenState()
        return [f"state.positions[:5] -> {state.positions[:5]}",
                f"state.speeds[:5] -> {state.speeds[:5]}",
                f"state.head -> {state.head}",
                f"state.filled -> {state.filled}",
                f"state.orderedHistory()[0, :12] -> {state.orderedHistory()[0, :12]}"]

    def stepTenTimes(self) -> list[str]:
        """Fait dix pas, puis lit les cinq premières voitures.

        Lit aussi les compteurs de l'historique.
        """
        traffic = Traffic()
        for _ in range(10):
            traffic.step()
        state = traffic.frozenState()
        return [f"state.positions[:5] -> {state.positions[:5]}",
                f"state.speeds[:5] -> {state.speeds[:5]}",
                f"state.head -> {state.head}",
                f"state.filled -> {state.filled}"]

    def tryOtherParameters(self) -> list[str]:
        """Construit deux trafics à d'autres paramètres, puis tente une probabilité."""
        slower = Traffic(TrafficParameters(maxSpeed=2))
        for _ in range(10):
            slower.step()
        lines = [f"slower.frozenState().speeds.max() -> "
                 f"{slower.frozenState().speeds.max()}"]
        fewer = Traffic(TrafficParameters(count=40))
        lines.append(f"fewer.frozenState().count -> {fewer.frozenState().count}")
        try:
            TrafficParameters(slowdown=1.5)
        except ValueError as error:
            lines.append(f"TrafficParameters(slowdown=1.5) -> ValueError: {error}")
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
    TabToolTip = "Traffic : un modèle de trafic à hasard rejoué, un historique circulaire, des paramètres en direct"
    RecommendedPanelWidth = 720
    Objective = (
        "Lire ce que le second exemple change au patron du chapitre 2 : un modèle à hasard rejoué, un "
        "historique circulaire dans l'état, un pas vectorisé par une méthode de règles, des "
        "paramètres qui agissent en direct ou par la réinitialisation, et une vue qui dessine par "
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
        "Certains paramètres agissent au pas suivant ; d'autres recréent l'état.",
        "La vue dessine par images : numpy écrit des octets, une QImage les lit sans copie, et une "
        "table de couleurs les colore.",
    ]
    KeyApis = [
        "TrafficState", "TrafficState.orderedHistory", "TrafficState.meanSpeed",
        "TrafficState.stoppedCount", "Traffic", "Traffic.dt", "Traffic.reset", "Traffic.step",
        "Traffic.nextSpeeds", "Traffic.frozenState", "TrafficParameters", "Traffic.engineConfig",
        "QTrafficView", "QTrafficView.paintState", "QImage.setColorTable",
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

    def _parametersOnly(self) -> None:
        """Un plan et une méthode : rien ne s'exécute."""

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

        Fait ensuite compter les images. Le tic est celui que propose le trafic.
        """
        self.engine = QSimulationEngine(Traffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)

    def _watchTraffic(self) -> None:
        """Assemble l'application du trafic, puis montre la vue et le panneau."""
        self.setUpTraffic()
        self.view.show()
        self.panel.show()

    def tryInitialState(self) -> None:
        """Fait l'essai de l'état initial, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().readInitialState()
        self.readout.setText("\n".join(lines))

    def tryTenSteps(self) -> None:
        """Fait l'essai des dix pas, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().stepTenTimes()
        self.readout.setText("\n".join(lines))

    def tryParameters(self) -> None:
        """Fait l'essai des paramètres, puis écrit ses lignes dans la lecture."""
        lines = TrafficTrials().tryOtherParameters()
        self.readout.setText("\n".join(lines))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le patron du chapitre 2",
                explanation=(
                    "Rien de nouveau : le contrat de la notion 1.1, que la simulation des balles "
                    "implémente (notion 2.1). Une simulation fournit au moteur quatre membres "
                    "obligatoires, et respecte une règle pour chacun :<br>" + _RulesTable
                    + QStepWalkthrough.DiagramMarker +
                    "<br>Le membre facultatif, la propriété <code>finished</code> (notion 1.1), garde "
                    "son défaut : le trafic n'a pas de fin. Comme les balles, le trafic déclare ses "
                    "paramètres et propose sa configuration au moteur (notion 2.1). Ses paramètres "
                    "sont déclarés dans <code>TrafficParameters</code>, sur le patron de "
                    "<code>BouncingBallsParameters</code>, et détaillés à l'étape « Les paramètres » ; "
                    "le code les lit dès l'étape suivante, par <code>self.parameters()</code>."
                    "<br><br>Le contrat ne l'exige pas, mais c'est une bonne pratique : traiter tous "
                    "les éléments d'un coup avec numpy (notion 3.5). Le trafic la suit."
                    "<br><br>Ce chapitre lit un second exemple publié avec la bibliothèque, le paquet "
                    "<code>edustem.pyside6.simulab.examples.traffic</code> : des voitures sur une "
                    "route circulaire. Il suit le patron de l'exemple des balles : une simulation "
                    "sans Qt, une vue, une fenêtre et <code>main()</code>, avec les mêmes "
                    "conventions. Ses docstrings sont en français ; ses commentaires et ses textes "
                    "d'interface sont en anglais."
                    "<br><br>Cette notion lit les modules <code>traffic.py</code> et "
                    "<code>q_traffic_view.py</code>, et ne montre que ce qui change : un modèle où le "
                    "hasard se rejoue, un historique dans l'état, un pas confié à une méthode de "
                    "règles, des paramètres qui agissent en direct, une vue qui dessine par images. Ce "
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
                    "<code>Simulation[TrafficState, TrafficParameters]</code> : son état figé "
                    "(étape suivante) et ses paramètres (étape « Les paramètres »). Ses constantes "
                    "de classe : une case mesure <code>CellLength</code>, 7,5 m ; l'historique garde "
                    "<code>HistoryLength</code> pas, 300 (étape suivante). La propriété "
                    "<code>dt</code> vaut 1,0 : un pas dure une seconde, et la vitesse ×1 du moteur suit la "
                    "montre. Une vitesse se compte en cases par pas : 1 case par pas vaut 7,5 m/s, "
                    "soit 27 km/h ; la vitesse maximale par défaut, 5, vaut 135 km/h."
                    "<br><br><b>Le constructeur</b> suit le patron de <code>BouncingBalls</code> "
                    "(notion 2.1). Il reçoit ses paramètres, un <code>TrafficParameters</code>, et "
                    "les passe d'abord au contrat, par <code>super().__init__(parameters)</code>. "
                    "Les paramètres par défaut : 80 voitures sur un anneau de 400 cases, soit 3 km, "
                    "une vitesse maximale de 5 cases par pas, une probabilité de ralentir de 0,25 "
                    "et la graine 0. "
                    "Il déclare enfin l'état, que <code>reset()</code> remplit : un générateur du "
                    "hasard (son type, <code>np.random.Generator</code>), deux tableaux vides "
                    "d'entiers sur 64 bits, l'historique et ses deux compteurs."
                ),
                run=self._modelOnly,
                codeSource=(Outline(Traffic, members=["CellLength", "HistoryLength", "__init__", "dt"],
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
                    "<li><code>roadLength</code>, <code>maxSpeed</code> et "
                    "<code>cellLength</code> : copiés des paramètres et de la simulation, pour que "
                    "l'état figé se suffise à lui-même.</li>"
                    "</ul>"
                    "<b>Un historique circulaire.</b> Le tableau s'écrit en rond. Chaque pas écrit "
                    "le rang <code>head</code>, puis <code>head</code> avance d'un rang. Après le "
                    "dernier rang, il revient au rang 0, et le pas suivant écrase le plus ancien. "
                    "Un pas n'écrit donc qu'un rang, sans rien copier ni décaler. "
                    "La méthode <code>orderedHistory()</code> remet les rangs écrits dans l'ordre du "
                    "temps, du plus ancien au plus récent. La fonction <code>np.arange(a, b)</code> rend les entiers "
                    "de a à b − 1, et le modulo ramène un rang négatif à la fin du tableau. "
                    "Indexer par un tableau d'entiers rend une copie."
                    "<br><br>Pourquoi un tableau numpy, et non une liste de rangs ? Une liste reste "
                    "modifiable, même dans une classe de données figée, et "
                    "<code>checkSimulation()</code> ne le signale pas : elle ne vérifie que les "
                    "tableaux numpy. Et décaler tout l'historique à chaque pas, par "
                    "<code>np.roll</code>, une fonction qui décale un tableau en rond (étape "
                    "« step() : les règles, vectorisées »), en copierait tout le contenu : 120 000 cases par pas, "
                    "au lieu des 400 d'un seul rang."
                    "<br><br>Trois autres membres se calculent sur l'état figé, dans le fil de "
                    "l'interface : <code>count</code>, le nombre de voitures ; "
                    "<code>meanSpeed()</code>, leur vitesse moyenne en mètres par seconde ; "
                    "<code>stoppedCount()</code>, le nombre de voitures arrêtées. "
                    "L'expression <code>(self.speeds == 0).sum()</code> compte les éléments vrais d'un masque. "
                    "La fenêtre de l'exemple en tire sa barre d'état, cinq fois par seconde, comme "
                    "celle des balles (notion 2.3)."
                    "<br><br>La méthode <code>frozenState()</code> copie les trois tableaux par "
                    "<code>frozenCopy()</code>, historique compris, et ne calcule rien. Copier "
                    "l'historique de 120 ko coûte quelques dizaines de microsecondes ; la notion "
                    "3.5 mesure cette charge."
                ),
                run=self._stateOnly,
                codeSource=(TrafficState, Traffic.frozenState),
                references=[
                    ("TrafficState", edustem_doc_url(TrafficState)),
                    ("TrafficState.orderedHistory", edustem_doc_url(TrafficState, "orderedHistory")),
                ],
            ),
            QStepWalkthrough.Step(
                title="reset() : le générateur recréé",
                explanation=(
                    "La méthode <code>reset()</code> lit les paramètres en vigueur, "
                    "<code>p = self.parameters()</code> (notion 2.1), puis remplit l'état en trois "
                    "temps, que ses commentaires annoncent :"
                    "<ul>"
                    "<li>un générateur neuf, de même graine : la suite des nombres tirés repart "
                    "du début ;</li>"
                    "<li>les voitures, également espacées et à l'arrêt. "
                    "L'expression <code>np.arange(p.count) * p.roadLength // max(p.count, 1)</code> place la voiture "
                    "i à la case i × 400 ÷ 80 = 5i ; <code>max(p.count, 1)</code> évite une "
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
                    "<code>HistoryLength</code>, et <code>filled</code> s'arrête à "
                    "<code>HistoryLength</code>."
                    "<br><br><b>Le hasard ne sert que dans <code>step()</code></b> : l'état initial "
                    "n'en dépend pas. Un générateur créé dans le constructeur, et jamais "
                    "recréé dans <code>reset()</code>, passerait donc encore <code>checkSimulation()</code>, qui ne compare que "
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
                    "Elle relit les paramètres à chaque pas, <code>p = self.parameters()</code> : une "
                    "nouvelle vitesse maximale ou une nouvelle probabilité de ralentir s'applique au "
                    "pas suivant. Ses commentaires suivent les règles du modèle :"
                    "<ul>"
                    "<li><b>0.</b> Les cases libres devant chaque voiture. "
                    "La fonction <code>np.roll(positions, -1)</code> décale le tableau d'un rang vers la "
                    "gauche, en rond : son élément i est la position de la voiture i + 1, celle "
                    "de devant. On retire la position de la voiture, puis 1 : il reste les cases "
                    "libres entre les deux. Le modulo referme l'anneau. La dernière voiture, en "
                    "case 395, voit la première en case 0 : (0 − 395 − 1) % 400 = 4 cases "
                    "libres ;</li>"
                    "<li><b>1 à 3.</b> Un tirage par voiture. "
                    "L'appel <code>self.__rng.random(len(self.__positions))</code> rend un nombre "
                    "entre 0 et 1 par voiture, et la comparaison avec <code>p.slowdown</code> marque, "
                    "en moyenne, une voiture sur quatre. Le commentaire le dit : le compte vient du "
                    "tableau des positions, et non de <code>p.count</code> : le nombre de tirages "
                    "suit ainsi l'état lui-même, sans dépendre de ce que valent les paramètres à ce "
                    "moment. La méthode <code>nextSpeeds()</code> applique "
                    "les trois règles ;</li>"
                    "<li><b>4.</b> Chaque voiture avance de sa vitesse, modulo la longueur de "
                    "l'anneau ; puis <code>__record()</code> écrit le rang du pas.</li>"
                    "</ul>"
                    "La méthode <code>nextSpeeds(speeds, gaps, dawdle)</code> reçoit trois tableaux de forme "
                    "(n,) : les vitesses, les cases libres, et un masque, vrai pour chaque voiture "
                    "qui ralentit au hasard. Elle rend les vitesses du pas suivant, dans un "
                    "tableau neuf. La règle 1 prend le plus petit de <code>speeds + 1</code> et de "
                    "la vitesse maximale des paramètres en vigueur, élément par élément "
                    "(<code>np.minimum</code> ; un nombre en "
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
                codeSource=(Traffic.step, Traffic.nextSpeeds),
                references=[
                    ("Traffic.nextSpeeds", edustem_doc_url(Traffic, "nextSpeeds")),
                    ("numpy.roll", numpy_doc_url("roll")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les paramètres : en direct ou par reset()",
                explanation=(
                    "La classe <code>TrafficParameters</code> déclare les paramètres du trafic, sur "
                    "le patron de ceux des balles (notion 2.1) : une classe de données figée, un "
                    "défaut par champ, <code>__post_init__()</code> qui refuse une valeur hors de son "
                    "domaine par <code>ValueError</code>. Seul le moteur les change (notion 3.3). Le "
                    "code montre la classe en plan, sa validation en entier, puis la configuration "
                    "que propose le trafic. Deux sortes de champs :"
                    "<ul>"
                    "<li><b>en direct</b> : <code>maxSpeed</code> et <code>slowdown</code>, sans la "
                    "métadonnée <code>reset</code>. La simulation les relit à chaque pas : un "
                    "changement agit au pas suivant, et le temps continue ;</li>"
                    "<li><b>par réinitialisation</b> : <code>count</code>, <code>roadLength</code> et "
                    "<code>seed</code>, marqués <code>metadata={\"reset\": True}</code>. D'autres "
                    "voitures, un autre anneau ou une autre graine demandent un autre état : le "
                    "moteur réinitialise la simulation.</li>"
                    "</ul>"
                    "Un paramètre survit à la réinitialisation, comme le veut le contrat : après un "
                    "changement du nombre de voitures, la vitesse maximale et la probabilité de "
                    "ralentir restent celles d'avant."
                    "<br><br>La constante <code>SpeedLimit</code>, 9 cases par pas, borne la vitesse "
                    "maximale. C'est une <code>ClassVar</code> des paramètres (notion 2.1), et non "
                    "une constante de la simulation : <code>__post_init__()</code> la lit, et la "
                    "classe des paramètres doit se suffire à elle-même. Le commentaire en donne la "
                    "raison : l'historique range les vitesses sur un octet signé, et 9 en reste "
                    "loin. Le lien entre deux champs se vérifie aussi : le nombre de voitures ne "
                    "dépasse pas le nombre de cases."
                    "<br><br>La méthode <code>engineConfig()</code> propose un tic de 60 Hz, par "
                    "<code>periodForRate(60.0)</code> (notion 2.1) : 17 ms. Un pas dure une seconde ; "
                    "à la vitesse ×1, un tic sur soixante environ fait un pas, et la route suit la "
                    "montre."
                ),
                run=self._parametersOnly,
                codeSource=(Outline(TrafficParameters, complete=["__post_init__"]), Traffic.engineConfig),
                references=[
                    ("TrafficParameters", edustem_doc_url(TrafficParameters)),
                    ("Traffic.engineConfig", edustem_doc_url(Traffic, "engineConfig")),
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
                    "<li><b>1.</b> La méthode <code>orderedHistory()</code> (étape « L'état et "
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
                    "à <code>SpeedLimit</code>, 9, est une vitesse ; la vue lit cette constante de "
                    "la classe des paramètres, <code>TrafficParameters</code>, jamais une "
                    "simulation. Tout autre octet, 255 "
                    "compris, reste transparent, <code>Qt.GlobalColor.transparent</code>, et laisse "
                    "voir le fond. Les méthodes <code>rgb()</code> et <code>rgba()</code> de "
                    "<code>QColor</code> rendent une couleur sous la forme d'un entier : "
                    "<code>rgb()</code> la rend opaque, <code>rgba()</code> garde sa transparence, "
                    "totale pour <code>transparent</code>."
                    "<br><br>La vitesse v reçoit la couleur d'indice v × 4 // <code>maxSpeed</code>, "
                    "où 4 est le dernier indice de <code>SpeedColors</code>. À la vitesse maximale "
                    "par défaut, 5, les vitesses 0 et 1 sont rouges ; 2, 3 et 4 passent à l'orange, "
                    "au jaune et au vert clair ; 5 est verte. La table suit la vitesse maximale en "
                    "vigueur, que porte l'état figé, pour "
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
                    "<code>setView()</code> pour compter les images. Le tic n'a rien à régler : le "
                    "moteur prend celui que propose le trafic (étape « Les paramètres »), 17 ms, soit "
                    "environ 59 tics par seconde ; la livraison garde son défaut, 16 ms. "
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
                    ("QSimulationEngine.config", edustem_doc_url(QSimulationEngine, "config")),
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
                    "<br><br>L'essai <code>readInitialState()</code> crée le trafic et lit son "
                    "état figé. La lecture confirme <code>reset()</code> : les voitures en cases "
                    "0, 5, 10…, à l'arrêt ; un seul rang écrit, <code>head</code> et "
                    "<code>filled</code> à 1 ; dans ce rang, 0, la vitesse d'une voiture arrêtée, "
                    "toutes les cinq cases, et −1 ailleurs."
                ),
                run=self.tryInitialState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Outline(TrafficTrials, members=["readInitialState", "stepTenTimes",
                                                            "tryOtherParameters"],
                                    complete=["readInitialState"]),
                            self.tryInitialState),
                references=[("Traffic.reset", edustem_doc_url(Traffic, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : dix pas de step()",
                explanation=(
                    "Comme chaque essai de ces annexes, c'est une méthode de "
                    "<code>TrafficTrials</code>, écrite pour ce guide : elle rend ses lignes de "
                    "lecture, que la page réunit par <code>join()</code>. L'essai "
                    "<code>stepTenTimes()</code> fait dix pas, puis lit les cinq premières "
                    "voitures. Les vitesses diffèrent déjà : le hasard a joué. "
                    "Les champs <code>head</code> et <code>filled</code> valent 11 : le rang de l'état "
                    "initial, plus un par pas."
                ),
                run=self.tryTenSteps,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(TrafficTrials.stepTenTimes, self.tryTenSteps),
                references=[("Traffic.step", edustem_doc_url(Traffic, "step"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : d'autres paramètres, une valeur refusée",
                explanation=(
                    "Comme chaque essai de ces annexes, c'est une méthode de "
                    "<code>TrafficTrials</code>, écrite pour ce guide. Hors du moteur, on ne change "
                    "pas les paramètres d'une simulation : on en construit une neuve (notion 2.1). "
                    "L'essai <code>tryOtherParameters()</code> construit un trafic de vitesse "
                    "maximale 2 et lui fait faire dix pas : aucune voiture ne dépasse 2. Il "
                    "construit ensuite un trafic de 40 voitures : son état figé en compte 40. La "
                    "probabilité 1,5 lève enfin <code>ValueError</code> dès la construction des "
                    "paramètres ; l'essai l'attrape pour écrire son message. Le changement en "
                    "marche, par le moteur, vient à la notion 3.3."
                ),
                run=self.tryParameters,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(TrafficTrials.tryOtherParameters, self.tryParameters),
                references=[("TrafficParameters", edustem_doc_url(TrafficParameters))],
            ),
        ]
