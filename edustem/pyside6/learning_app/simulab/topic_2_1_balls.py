"""Notion 2.1 : la simulation des balles qui rebondissent, l'exemple publié avec le moteur.

Le code montré est le source réel de `bouncing_balls.py`, dans l'exemple
`edustem.pyside6.simulab.examples.bouncing_balls` : l'état figé
`BouncingBallsState` et la simulation `BouncingBalls`. Le contrat
`Simulation`, du moteur, paraît seulement en référence. Aucun moteur ni
aucun code Qt dans cette notion : la simulation se lit et se vérifie seule.

Étapes couvertes : récapitulatif du contrat ; l'état figé ; les
paramètres (`BouncingBallsParameters`) et leur validation
(`__post_init__`) ; les constantes, le constructeur et `dt` ; `reset()` et
sa graine ; `step()` et ses rebonds par masque ; `frozenState()` ; la
configuration proposée (`engineConfig`) ; la métadonnée `reset`
(`needsReset`) ; `checkSimulation()`, avec ses changements. Pas d'étape
« À vous » : la notion lit du code.
L'annexe « Vérification explicite, hors du moteur » la ferme : quatre essais, chacun une méthode
de `BouncingBallsTrials`.

`BouncingBallsTrials` est écrite au niveau du module, hors de la page.

Chaque étape est une méthode de `QTopicBallsTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from dataclasses import replace

from ...simulab.core.simulation_check import checkSimulation
from ...simulab.core.simulation_contract import Simulation, needsReset, periodForRate
from ...simulab.examples.bouncing_balls.bouncing_balls import (
    BouncingBalls, BouncingBallsParameters, BouncingBallsState,
)
from ..common.doc_urls import edustem_doc_url, edustem_page_url, numpy_page_url
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .uml_diagrams import uml_diagram

_FieldUrl = "https://docs.python.org/3/library/dataclasses.html#dataclasses.field"
_ClassVarUrl = "https://docs.python.org/3/library/typing.html#typing.ClassVar"
_PostInitUrl = "https://docs.python.org/3/library/dataclasses.html#dataclasses.__post_init__"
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


class BouncingBallsTrials:
    """Des vérifications explicites de l'exemple des balles, hors du moteur.

    Chacune rend ses lignes de lecture. Elles essaient la simulation. Ni la
    simulation ni le contrat n'en ont besoin. La page écrit leurs lignes dans
    la lecture, au format `appel -> valeur`.
    """

    def repeatInitialState(self) -> list[str]:
        """Lit la première balle, fait dix pas, réinitialise, puis la relit."""
        balls = BouncingBalls(BouncingBallsParameters(count=5))
        before = balls.frozenState().positions[0]
        for _ in range(10):
            balls.step()
        moved = balls.frozenState().positions[0]
        balls.reset()
        after = balls.frozenState().positions[0]
        return [f"before -> {before}", f"moved -> {moved}", f"after -> {after}"]

    def stepHundredTimes(self) -> list[str]:
        """Compare la première balle avant et après cent pas.

        Cent pas font un dixième de seconde simulée.
        """
        balls = BouncingBalls(BouncingBallsParameters(count=5))
        first = balls.frozenState()
        for _ in range(100):
            balls.step()
        last = balls.frozenState()
        return [f"first.positions[0] -> {first.positions[0]}",
                f"first.velocities[0] -> {first.velocities[0]}",
                f"last.positions[0] -> {last.positions[0]}",
                f"last.velocities[0] -> {last.velocities[0]}"]

    def readFrozenState(self) -> list[str]:
        """Prend l'état figé, puis lit ce que l'interface en tirera."""
        frozen = BouncingBalls(BouncingBallsParameters(count=5)).frozenState()
        return [
            f"frozen.positions.flags.writeable -> {frozen.positions.flags.writeable}",
            f"frozen.positions.shape -> {frozen.positions.shape}",
            f"frozen.count -> {frozen.count}",
            f"frozen.mechanicalEnergy() -> {frozen.mechanicalEnergy():.3f}",
        ]

    def buildFromParameters(self) -> list[str]:
        """Construit trois balles par leurs paramètres, puis tente un nombre négatif."""
        balls = BouncingBalls(BouncingBallsParameters(count=3))
        lines = [f"balls.parameters() -> {balls.parameters()}",
                 f"balls.frozenState().count -> {balls.frozenState().count}"]
        try:
            BouncingBallsParameters(count=-1)
        except ValueError as error:
            lines.append(f"BouncingBallsParameters(count=-1) -> ValueError: {error}")
        return lines


class QTopicBallsTab(QWidget):
    """Onglet de la notion 2.1 : la simulation des balles, lue dans le source de l'exemple publié.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        readout: La lecture sous la zone de contenu (outil présenté en 1.1).
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "La simulation des balles"
    TabToolTip = "BouncingBalls : le contrat implémenté pour des balles qui tombent et rebondissent"
    RecommendedPanelWidth = 700
    Objective = (
        "Lire une simulation de balles qui implémente le contrat, dans le code d'un exemple publié avec "
        "le moteur de simulation, puis la vérifier."
    )
    KeyConcepts = [
        "<b>Exemple</b> : un paquet publié avec le moteur de simulation, qu'on lit tel quel.",
        "<b>État figé</b> : la copie de l'état que rend <code>frozenState()</code>, une classe de "
        "données figée aux tableaux en lecture seule ; l'interface la lit dans l'instantané.",
        "<b>Paramètres de la simulation</b> : les valeurs qui définissent l'expérience, déclarées "
        "dans une classe de données figée ; ils survivent à la réinitialisation, contrairement à "
        "l'état, et seul le moteur les change.",
        "<b>Un paramètre qui recrée l'état, un paramètre en direct</b> : le premier fait "
        "réinitialiser la simulation, le second s'applique au pas suivant.",
        "<b>La configuration proposée</b> : la vitesse et le tic que la simulation propose au "
        "moteur.",
        "<b>Même tirage à chaque réinitialisation</b> : un générateur neuf, de même graine, à chaque "
        "<code>reset()</code>, comme le veut le contrat.",
        "<b>Euler semi-implicite</b> : la vitesse change d'abord, puis la position avance avec la "
        "nouvelle vitesse.",
        "<b>Vérification du contrat</b> : exercer la simulation sans moteur, avant de la lui confier.",
        "<b>Vérifications explicites</b>, en fin de notion : elles vérifient la simulation sans en faire partie.",
    ]
    KeyApis = [
        "BouncingBallsState", "BouncingBallsState.count", "BouncingBallsState.mechanicalEnergy",
        "BouncingBallsParameters", "dataclasses.field", "typing.ClassVar", "Simulation.parameters",
        "BouncingBalls", "BouncingBalls.dt", "BouncingBalls.reset", "BouncingBalls.step",
        "BouncingBalls.frozenState", "BouncingBalls.engineConfig", "periodForRate", "needsReset",
        "checkSimulation",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.readout = QReadoutLabel()

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.readout)
        contentLayout.addStretch(1)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)

    def _resetState(self) -> None:
        """Vide la lecture."""
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def _contractOnly(self) -> None:
        """Un rappel du contrat : rien ne s'exécute."""

    def _stateOnly(self) -> None:
        """Une classe de données : rien ne s'exécute."""

    def _parametersOnly(self) -> None:
        """Une classe de données : rien ne s'exécute."""

    def _postInitOnly(self) -> None:
        """Une méthode des paramètres : rien ne s'exécute."""

    def _constantsOnly(self) -> None:
        """Un extrait de classe : rien ne s'exécute."""

    def _constructorOnly(self) -> None:
        """Un extrait de classe : rien ne s'exécute."""

    def _resetOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _stepOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _frozenStateOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _engineConfigOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def compareParameters(self) -> None:
        """Dit, pour deux changements, s'ils recréent l'état."""
        default = BouncingBallsParameters()
        moreBalls = replace(default, count=200)
        finerStep = replace(default, dt=0.0005)
        self.readout.setText(
            f"needsReset(default, moreBalls) -> {needsReset(default, moreBalls)}\n"
            f"needsReset(default, finerStep) -> {needsReset(default, finerStep)}")

    def checkBalls(self) -> None:
        """Vérifie les balles contre le contrat, paramètres changés compris."""
        changes = {"count": 10, "dt": 0.002}
        problems = checkSimulation(BouncingBalls(), changes=changes)
        self.readout.setText(f"checkSimulation(BouncingBalls(), changes={changes})\n"
                             f"-> {problems}")

    def tryInitialState(self) -> None:
        """Fait l'essai de reset(), puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().repeatInitialState()
        self.readout.setText("\n".join(lines))

    def tryHundredSteps(self) -> None:
        """Fait l'essai des cent pas, puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().stepHundredTimes()
        self.readout.setText("\n".join(lines))

    def tryFrozenState(self) -> None:
        """Fait l'essai de l'état figé, puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().readFrozenState()
        self.readout.setText("\n".join(lines))

    def tryParameters(self) -> None:
        """Fait l'essai des paramètres, puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().buildFromParameters()
        self.readout.setText("\n".join(lines))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Trials = BouncingBallsTrials
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le contrat",
                explanation=(
                    "Rien de nouveau : le contrat de la notion 1.1. Une simulation fournit au "
                    "moteur quatre membres obligatoires, et respecte une règle pour chacun :<br>"
                    + _RulesTable + QStepWalkthrough.DiagramMarker +
                    "<br>Le membre facultatif, la propriété <code>finished</code> (notion 1.1), garde "
                    "son défaut : les balles n'ont pas de fin. Les balles se servent en revanche des "
                    "deux autres membres facultatifs que la notion 1.1 annonçait : des paramètres "
                    "déclarés, et une configuration proposée au moteur. Cette notion les présente."
                    "<br><br>Le contrat ne l'exige pas, mais c'est une bonne pratique : traiter tous "
                    "les éléments d'un coup avec numpy (notion 3.5). Les balles la suivent."
                    "<br><br>Ce chapitre lit une simulation plus riche que l'aiguille : des balles qui "
                    "tombent et rebondissent dans une boîte. Son code est celui d'un <b>exemple</b> "
                    "publié avec le moteur de simulation, le paquet "
                    "<code>edustem.pyside6.simulab.examples.bouncing_balls</code>. Ce guide le "
                    "montre tel quel : rien n'est recopié ni récrit. Ses docstrings sont en "
                    "français ; ses commentaires et ses textes d'interface sont en anglais, comme "
                    "tout le code du moteur. L'explication reprend ce que disent les "
                    "commentaires utiles."
                    "<br><br>Cette notion lit le module <code>bouncing_balls.py</code>, membre par "
                    "membre : l'état figé, puis la simulation. Une application sur le moteur écrit un "
                    "tel module pour chaque simulation ; le moteur et le panneau, eux, viennent de "
                    "la bibliothèque. Son code paraît sous « Code de cette étape »."
                ),
                run=self._contractOnly,
                codeSource=(),
                diagram=uml_diagram("contract"),
                diagramNote=(
                    "<b>Référence</b> : le contrat, en UML. On ne le recopie "
                    "pas : une simulation en hérite et redéfinit ses quatre membres abstraits."
                ),
                references=[
                    ("Simulation", edustem_doc_url(Simulation)),
                    ("L'exemple des balles", edustem_page_url("bouncing_balls_example")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'état figé : BouncingBallsState",
                explanation=(
                    "La classe <code>BouncingBallsState</code> est le type <code>S</code> du contrat : "
                    "l'état figé que rend <code>frozenState()</code>. C'est une classe de données "
                    "<code>@dataclass(frozen=True)</code>, comme celle de l'aiguille. Ses cinq "
                    "champs sont en unités du système international. Deux copient l'état, ce que "
                    "<code>step()</code> fait avancer :"
                    "<ul>"
                    "<li><code>positions</code> : les centres des balles, en mètres, un tableau "
                    "numpy de forme (n, 2), une rangée par balle, les colonnes x et y ;</li>"
                    "<li><code>velocities</code> : leurs vitesses, en mètres par seconde, de même "
                    "forme.</li>"
                    "</ul>"
                    "Trois l'accompagnent, pour que l'état figé se suffise à lui-même ; "
                    "<code>step()</code> ne les change pas :"
                    "<ul>"
                    "<li><code>radius</code> : le rayon commun des balles ;</li>"
                    "<li><code>boxSize</code> : le côté de la boîte carrée, dont le coin "
                    "inférieur gauche est l'origine ;</li>"
                    "<li><code>gravity</code> : l'accélération de la pesanteur, vers le bas.</li>"
                    "</ul>"
                    "La chaîne sous chaque champ est sa documentation. Deux membres se calculent "
                    "à partir des champs :"
                    "<ul>"
                    "<li><code>count</code>, une propriété, rend le nombre de balles : le nombre "
                    "de rangées de <code>positions</code> ;</li>"
                    "<li><code>mechanicalEnergy()</code> rend l'énergie cinétique et potentielle "
                    "de toutes les balles, en joules, chacune d'une masse d'un kilogramme. "
                    "L'expression <code>positions[:, 1]</code> est la colonne y : toutes les rangées, la "
                    "colonne d'indice 1.</li>"
                    "</ul>"
                    "Ces deux membres s'appellent sur l'état figé, dans le fil de l'interface. "
                    "La méthode <code>frozenState()</code> n'a donc rien à calculer : elle copie. La fenêtre de "
                    "l'exemple s'en sert pour sa barre d'état, qu'elle lit cinq fois par seconde "
                    "(notion 2.3)."
                ),
                run=self._stateOnly,
                codeSource=(BouncingBallsState,),
                references=[("BouncingBallsState", edustem_doc_url(BouncingBallsState))],
            ),
            QStepWalkthrough.Step(
                title="Les paramètres : BouncingBallsParameters",
                explanation=(
                    "Les <b>paramètres</b> d'une simulation sont les valeurs qui définissent "
                    "l'expérience : ici, le nombre de balles, le pas de temps, la graine du hasard et "
                    "le côté de la boîte. Ils ne font pas partie de l'état : <code>reset()</code> les "
                    "garde. Une simulation qui en a les déclare dans une classe de données figée, "
                    "écrite à côté de son état figé : <code>BouncingBallsParameters</code>, pour les "
                    "balles. C'est le premier des deux membres facultatifs du contrat que la notion "
                    "1.1 annonçait. Le code montre la classe en plan ; l'étape suivante montre sa "
                    "méthode. Le plan omet un champ, la graine <code>seed</code>, déclarée comme "
                    "<code>count</code> : un entier, 0 par défaut, qui porte la même marque."
                    "<br><br>Chaque champ a un défaut : <code>BouncingBallsParameters()</code> donne "
                    "les paramètres par défaut, 50 balles, un pas de 0,001 s, la graine 0 et une "
                    "boîte de 5 m. Chaque valeur a exactement le type de son annotation : un réel "
                    "s'écrit <code>5.0</code>, jamais <code>5</code>. Les noms des champs sont en "
                    "<i>camelCase</i>, comme <code>boxSize</code>. La chaîne sous chaque champ le "
                    "documente, avec son unité, celle du système international."
                    "<ul>"
                    "<li>La fonction <code>field(default=…, metadata=…)</code>, du module "
                    "<code>dataclasses</code>, déclare un champ avec son défaut et des données "
                    "attachées. La donnée <code>{\"reset\": True}</code> marque un champ dont le "
                    "changement recrée l'état : le nombre de balles, la graine et la boîte (étape "
                    "« Un paramètre qui recrée l'état »). Le pas <code>dt</code> n'a pas cette "
                    "marque.</li>"
                    "<li>L'annotation <code>ClassVar</code>, du module <code>typing</code>, déclare "
                    "une constante de la classe, et non un champ. <code>BallRadius</code>, le rayon "
                    "d'une balle, 5 cm : le côté de la boîte doit dépasser deux rayons. "
                    "<code>MaxCount</code>, 5000 : le plus grand nombre de balles, qui protège la "
                    "machine d'un calcul trop lourd. <code>MinTimeStep</code> et "
                    "<code>MaxTimeStep</code>, 0,1 ms et 10 ms : les bornes du pas de temps "
                    "(étape suivante).</li>"
                    "</ul>"
                    "Une classe de données figée ne se modifie pas. Pour d'autres paramètres, on "
                    "en construit d'autres : <code>BouncingBallsParameters(count=200)</code>, les "
                    "champs non nommés à leur défaut ; ou une copie, par <code>replace()</code> "
                    "(notion 1.2, étape « Une configuration entière »)."
                ),
                run=self._parametersOnly,
                codeSource=(Outline(BouncingBallsParameters,
                                    members=["BallRadius", "MaxCount", "MinTimeStep", "MaxTimeStep",
                                             "count", "dt", "boxSize", "__post_init__"]),),
                references=[
                    ("BouncingBallsParameters", edustem_doc_url(BouncingBallsParameters)),
                    ("dataclasses.field", _FieldUrl),
                    ("typing.ClassVar", _ClassVarUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Valider les paramètres : __post_init__()",
                explanation=(
                    "La méthode <code>__post_init__()</code> d'une classe de données s'exécute à la "
                    "fin du constructeur que le décorateur écrit, une fois les champs rangés. Les "
                    "paramètres s'en servent pour vérifier le domaine de chaque champ : un nombre "
                    "de balles négatif ou plus grand que <code>MaxCount</code>, un pas hors de "
                    "<code>MinTimeStep</code> à <code>MaxTimeStep</code>, une graine négative, une boîte "
                    "plus petite qu'une balle lèvent <code>ValueError</code>, avec un message qui "
                    "nomme le champ. Des paramètres refusés ne se construisent donc jamais."
                    "<br><br>La vérification se fait à la construction des paramètres, dans le fil "
                    "de l'interface, avant tout moteur : une erreur y remonte à la ligne fautive, au "
                    "lieu de surgir plus tard dans le fil du moteur (notion 3.6)."
                    "<br><br>Les commentaires donnent les raisons des bornes du pas : un pas trop "
                    "petit demande plus de pas qu'un tic n'en peut calculer, et la simulation prend "
                    "du retard (notion 3.5) ; un pas trop grand laisse une balle rapide passer loin "
                    "derrière une paroi en un seul pas, et le rebond perd sa justesse."
                    "<br><br>Écrit en négation, un test refuse aussi NaN, car toute comparaison avec "
                    "NaN est fausse : <code>not MinTimeStep &lt;= dt &lt;= MaxTimeStep</code> est "
                    "vrai pour NaN, et lève donc. Pour la boîte, la fonction "
                    "<code>math.isfinite()</code> refuse en plus l'infini (notion 1.1). Dans un "
                    "message, <code>{self.dt!r}</code> écrit la valeur comme Python l'écrit "
                    "(notion 1.1)."
                ),
                run=self._postInitOnly,
                codeSource=(BouncingBallsParameters.__post_init__,),
                references=[("__post_init__", _PostInitUrl)],
            ),
            QStepWalkthrough.Step(
                title="Le constructeur : Simulation[S, P] et parameters()",
                explanation=(
                    "La classe <code>BouncingBalls</code> hérite de "
                    "<code>Simulation[BouncingBallsState, BouncingBallsParameters]</code>. Le "
                    "second paramètre de type du contrat, <code>P</code>, est le type des "
                    "paramètres. Il est facultatif : sans lui, comme pour l'aiguille, la simulation "
                    "n'en a pas. Le code montre le constructeur, en entier."
                    "<br><br>Le constructeur reçoit les paramètres, <code>parameters</code>, et "
                    "appelle d'abord <code>super().__init__(parameters)</code>. Le constructeur du "
                    "contrat, <code>Simulation.__init__(parameters=None)</code>, les retient. Une "
                    "simulation sans paramètres, comme l'aiguille, n'a pas besoin de l'appeler. La "
                    "méthode <code>parameters()</code>, fournie par le contrat, rend ensuite les "
                    "paramètres retenus, sans copie, puisqu'ils sont figés ; <code>None</code> pour "
                    "une simulation sans paramètres. Puis le constructeur déclare l'<b>état</b>, "
                    "deux tableaux vides de forme (0, 2), zéro rangée et deux colonnes "
                    "(<code>np.empty</code>), et appelle <code>reset()</code>, qui les remplit."
                ),
                run=self._constructorOnly,
                codeSource=(Outline(BouncingBalls, members=["__init__"], complete=["__init__"]),),
                diagram=uml_diagram("contract-parameters"),
                references=[
                    ("BouncingBalls", edustem_doc_url(BouncingBalls)),
                    ("Simulation.parameters", edustem_doc_url(Simulation, "parameters")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les constantes et dt",
                explanation=(
                    "Le code montre les deux constantes de classe de <code>BouncingBalls</code>, puis "
                    "<code>dt</code>, en entier. Les constantes sont le rayon des balles, "
                    "<code>Radius</code>, qui reprend <code>BallRadius</code> des paramètres, et la "
                    "pesanteur, <code>Gravity</code>, 9,81 m/s². Leurs noms s'écrivent comme des noms "
                    "de classe : une simulation suit la convention de Qt, comme le moteur où elle "
                    "s'emboîte et les classes de Qt, et non PEP 8, celle de Python (notion 1.1, "
                    "étape « checkSimulation() »). L'annotation <code>Final</code>, du module "
                    "<code>typing</code>, les déclare constantes."
                    "<br><br>La simulation ne garde aucune copie d'un paramètre : elle les relit par "
                    "<code>self.parameters()</code> là où elle s'en sert. Seul le moteur les change "
                    "(notion 2.3), et une copie deviendrait fausse au changement suivant. Ainsi, la "
                    "propriété <code>dt</code> rend <code>self.parameters().dt</code> : le moteur la "
                    "relit à chaque tic, et un pas changé s'applique au tic suivant. Comme pour "
                    "l'aiguille, <code>@override</code> s'écrit sous <code>@property</code>."
                    "<br><br>Le côté de la boîte se compte en mètres, comme les positions. La vue "
                    "de la notion 2.2 dessine la boîte à la taille de la vue, quel que soit son "
                    "côté : dans une boîte deux fois plus grande, une balle parcourt deux fois "
                    "moins de pixels par seconde, et paraît plus lente."
                ),
                run=self._constantsOnly,
                codeSource=(Outline(BouncingBalls, members=["Radius", "Gravity", "dt"], complete=["dt"]),),
                references=[("BouncingBalls.dt", edustem_doc_url(BouncingBalls, "dt"))],
            ),
            QStepWalkthrough.Step(
                title="reset() : le même tirage à chaque fois",
                explanation=(
                    "La méthode <code>reset()</code> tire les positions et les vitesses initiales au hasard. "
                    "Elle lit d'abord les paramètres en vigueur, <code>p = self.parameters()</code>. "
                    "La fonction <code>np.random.default_rng(p.seed)</code> crée un générateur neuf, "
                    "toujours de la même graine, <code>seed</code> : chaque <code>reset()</code> "
                    "refait le même tirage. Un "
                    "générateur créé une seule fois, dans le constructeur, aurait donné un autre "
                    "tirage à chaque <code>reset()</code>, et la règle du contrat aurait été "
                    "enfreinte."
                    "<br><br>La méthode <code>rng.uniform(low, high, size=(p.count, 2))</code> rend un "
                    "tableau d'une rangée par balle et de deux colonnes, de nombres tirés entre "
                    "<code>low</code> et <code>high</code>. Ces deux bornes gardent les centres à un "
                    "rayon des parois : aucune balle ne commence à cheval sur l'une d'elles. Dans "
                    "la boîte de 5 m, <code>low</code> vaut 0,05 m et <code>high</code>, 4,95 m. Les "
                    "vitesses vont de −2 à 2 m/s sur chaque axe. Comme le dit la règle du contrat, "
                    "<code>reset()</code> ne change pas les paramètres : il les lit."
                ),
                run=self._resetOnly,
                codeSource=(BouncingBalls.reset,),
                references=[
                    ("BouncingBalls.reset", edustem_doc_url(BouncingBalls, "reset")),
                    ("numpy.random.default_rng",
                     numpy_page_url("reference/random/generator", "numpy.random.default_rng")),
                ],
            ),
            QStepWalkthrough.Step(
                title="step() : tomber, avancer, rebondir",
                explanation=(
                    "La méthode <code>step()</code> avance toutes les balles de <code>dt</code>, en trois "
                    "temps, que ses commentaires numérotent. Elle relit les paramètres à chaque pas, "
                    "<code>p = self.parameters()</code> : un pas de temps changé s'applique au pas "
                    "suivant."
                    "<br><br><b>1.</b> La méthode d'Euler semi-implicite : la vitesse change "
                    "d'abord, puis la position avance avec la nouvelle vitesse. Sans frottement, "
                    "l'énergie mécanique devrait rester constante ; calculée par pas finis, elle "
                    "dérive un peu, et cette dérive mesure l'erreur de l'intégration. Cet ordre "
                    "garde l'énergie presque constante. L'ordre inverse, la méthode d'Euler "
                    "explicite, la fait croître sans cesse (une mesure à refaire, en fin d'étape). "
                    "La pesanteur n'agit que sur la colonne y, "
                    "<code>self.__velocities[:, 1]</code>. Chaque ligne traite toutes les balles "
                    "d'un coup."
                    "<br><br><b>2.</b> Les parois. Une comparaison sur un tableau entier, "
                    "<code>self.__positions &lt; low</code>, rend un <b>masque booléen</b> de même "
                    "forme, (n, 2) : <code>True</code> là où une coordonnée a franchi la paroi "
                    "basse. Le masque <code>above</code> marque de même la paroi haute. Chaque coordonnée a "
                    "son élément : x et y se traitent à part."
                    "<br><br><b>3.</b> Les rebonds. Indexer par un masque, "
                    "<code>self.__positions[below]</code>, ne lit ou n'écrit que les éléments "
                    "marqués, sans boucle ni <code>if</code> par balle. "
                    "L'expression <code>2.0 * low - self.__positions[below]</code> ramène chaque coordonnée "
                    "marquée à l'intérieur, par symétrie : une coordonnée qui a dépassé la paroi "
                    "d'une distance d revient à la distance d de son côté intérieur. "
                    "L'expression <code>below | above</code> combine les deux masques élément par élément : "
                    "vrai si l'un des deux l'est. La vitesse s'inverse donc sur l'axe touché "
                    "seulement : une balle qui touche le sol garde sa vitesse en x. Les deux "
                    "masques ont été calculés avant toute symétrie, au point 2 : après elle, les "
                    "coordonnées sont revenues à l'intérieur, et un masque recalculé ne "
                    "marquerait plus rien. Or la dernière ligne en a besoin, pour inverser les "
                    "bonnes vitesses."
                    "<br><br>Un cas, sur la colonne y. Les parois des centres sont à 0,05 m et à "
                    "4,95 m. Une balle descendue à 0,03 m a dépassé la paroi basse de 0,02 m. La "
                    "symétrie la ramène à 2 × 0,05 − 0,03 = 0,07 m, 0,02 m au-dessus de la paroi, "
                    "et sa vitesse en y change de signe. Une balle montée à 4,98 m revient de "
                    "même à 2 × 4,95 − 4,98 = 4,92 m. Une balle à 2,5 m n'est marquée par aucun "
                    "masque : rien ne change pour elle."
                    "<br><br><b>Une mesure à refaire.</b> Écrire un script dans le dossier qui "
                    "contient le paquet <code>edustem</code>, et le lancer depuis ce dossier. Il "
                    "importe <code>BouncingBalls</code> du module "
                    "<code>edustem.pyside6.simulab.examples.bouncing_balls.bouncing_balls</code>, "
                    "crée <code>BouncingBalls(BouncingBallsParameters(count=200))</code>, les autres "
                    "paramètres par défaut, puis lit "
                    "<code>mechanicalEnergy()</code> (étape « L'état figé ») sur l'état figé avant et "
                    "après 60 000 pas, soit 60 s simulées. L'énergie de départ vaut environ 5 317 J ; "
                    "avec cet ordre, l'énergie finale en reste à 0,1 % près."
                    "<br><br>Pour l'ordre inverse, copier le fichier de ce module, "
                    "<code>edustem/pyside6/simulab/examples/bouncing_balls/bouncing_balls.py</code>, "
                    "dans le dossier du script, sous le nom <code>explicit_balls.py</code>. Dans la "
                    "copie, échanger les deux premières instructions de <code>step()</code>, et "
                    "écrire en entier ses imports relatifs : <code>from ...core</code> devient "
                    "<code>from edustem.pyside6.simulab.core</code>, car "
                    "un import relatif, aux points de tête, ne fonctionne qu'à l'intérieur du paquet. "
                    "Le script importe alors <code>BouncingBalls</code> de <code>explicit_balls</code>. "
                    "L'énergie finale atteint environ 6 464 J, 22 % de plus qu'au départ."
                ),
                run=self._stepOnly,
                codeSource=(BouncingBalls.step,),
                references=[
                    ("BouncingBalls.step", edustem_doc_url(BouncingBalls, "step")),
                    ("Indexation par un masque booléen",
                     numpy_page_url("user/basics.indexing", "boolean-array-indexing")),
                ],
            ),
            QStepWalkthrough.Step(
                title="frozenState() : copier, jamais calculer",
                explanation=(
                    "La méthode <code>frozenState()</code> rend un <code>BouncingBallsState</code> neuf, "
                    "l'état figé. Les "
                    "positions et les vitesses passent par <code>frozenCopy()</code> (notion "
                    "1.1) : des copies en lecture seule, que la simulation ne touchera plus. Le "
                    "rayon, le côté de la boîte, lu dans les paramètres, et la pesanteur s'y "
                    "ajoutent, pour que l'état figé se suffise à lui-même : la vue le dessinera sans "
                    "connaître la simulation. Les commentaires le disent : <code>frozenState()</code> copie, "
                    "sans jamais calculer, puis le moteur range l'état figé dans un instantané, "
                    "l'objet que la vue reçoit."
                ),
                run=self._frozenStateOnly,
                codeSource=(BouncingBalls.frozenState,),
                references=[("BouncingBalls.frozenState", edustem_doc_url(BouncingBalls, "frozenState"))],
            ),
            QStepWalkthrough.Step(
                title="La configuration proposée : engineConfig()",
                explanation=(
                    "La méthode <code>engineConfig()</code> est le second membre facultatif du "
                    "contrat : la configuration que la simulation propose au moteur (notion 1.2, "
                    "étape « Le défaut à trois niveaux »). Le moteur la lit une fois, dans son "
                    "constructeur, et en retient la vitesse et la période du tic : ce sera son "
                    "défaut. Les balles la redéfinissent pour suivre l'horloge : un tic de 125 Hz, "
                    "les autres champs à leur défaut absolu, dont la vitesse ×1."
                    "<br><br>La fonction <code>periodForRate(hertz)</code>, du module du contrat, "
                    "rend la période d'une fréquence, en millisecondes entières : "
                    "1000 ÷ f, arrondie. Pour 125 Hz, 8 ms exactement. Le pas valant 1 ms, chaque "
                    "tic calcule huit pas à la vitesse ×1, et les balles tombent comme dans la "
                    "réalité. La méthode ne lit ni l'état ni les paramètres : le tic ne suit pas "
                    "<code>dt</code>, puisque chaque tic calcule autant de pas que le temps écoulé "
                    "en demande (notion 1.2, étape « Le temps réel »)."
                ),
                run=self._engineConfigOnly,
                codeSource=(BouncingBalls.engineConfig,),
                diagram=uml_diagram("period-for-rate"),
                diagramNote="<b>Référence</b> : la fonction, en UML. On l'appelle, sans la recopier.",
                references=[
                    ("Simulation.engineConfig", edustem_doc_url(Simulation, "engineConfig")),
                    ("periodForRate", edustem_doc_url(Simulation, periodForRate)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un paramètre qui recrée l'état : la métadonnée reset",
                explanation=(
                    "La simulation n'a aucune méthode qui change ses paramètres : seul le moteur "
                    "les change, entre deux tics (notion 2.3). Ce qu'il fait ensuite dépend du "
                    "champ changé."
                    "<ul>"
                    "<li>Un champ marqué <code>metadata={\"reset\": True}</code> recrée l'état : un "
                    "autre nombre de balles demande d'autres tableaux, une autre graine ou une autre "
                    "boîte un autre tirage. Le moteur réinitialise alors la simulation, horloge "
                    "comprise.</li>"
                    "<li>Un champ sans la marque est <b>en direct</b> : la simulation le relit à "
                    "chaque pas, et son changement s'applique au pas suivant, sans réinitialiser. "
                    "C'est le cas du pas de temps.</li>"
                    "</ul>"
                    "La fonction <code>needsReset(old, new)</code>, du module du contrat, fait le "
                    "tri. Elle reçoit deux paramètres du même type et rend <code>True</code> si au "
                    "moins un champ marqué diffère entre les deux. Le moteur s'en sert à chaque "
                    "changement ; on l'appelle soi-même pour savoir ce que fera un changement."
                    "<br><br>Le code compare les paramètres par défaut à deux copies, faites par "
                    "<code>replace()</code> (notion 1.2) : 200 balles au lieu de 50, puis un pas de "
                    "0,5 ms. Le premier changement recrée l'état, le second non. Le résultat "
                    "s'écrit dans la lecture (notion 1.1)."
                ),
                run=self.compareParameters,
                references=[("needsReset", edustem_doc_url(Simulation, needsReset))],
            ),
            QStepWalkthrough.Step(
                title="checkSimulation() : la simulation contre le contrat",
                explanation=(
                    "La fonction <code>checkSimulation()</code>, de la notion 1.1, rend son "
                    "verdict sur les balles : la porte à passer avant tout moteur. Elle exerce la "
                    "simulation comme le ferait le moteur et rend la liste des règles enfreintes. "
                    "Pour les balles, la liste est vide : la simulation peut être "
                    "confiée au moteur. Les tests de l'exemple commencent par cet appel "
                    "(notion 3.2)."
                    "<br><br>Les balles ont des paramètres et proposent une configuration : les six "
                    "règles que la notion 1.1 annonçait s'appliquent. La fonction vérifie que :"
                    "<ul>"
                    "<li><code>parameters()</code> rend <code>None</code> ou une classe de données "
                    "figée dont chaque champ a un défaut ;</li>"
                    "<li>chaque paramètre est nommé en <i>camelCase</i>, annoté d'un type permis "
                    "(<code>bool</code>, <code>int</code>, <code>float</code>, <code>str</code>, une "
                    "énumération ou un <code>tuple</code> de ces types), et en a exactement le "
                    "type ;</li>"
                    "<li>les paramètres reviennent identiques d'un aller-retour par un fichier JSON, "
                    "celui que Simulab écrit (notion 4.3) ;</li>"
                    "<li><code>engineConfig()</code> ne propose que la vitesse et la période du "
                    "tic ;</li>"
                    "<li><code>reset()</code> et <code>step()</code> ne changent pas les "
                    "paramètres ;</li>"
                    "<li>après un changement des paramètres, <code>reset()</code> donne l'état "
                    "d'une simulation neuve construite avec eux.</li>"
                    "</ul>"
                    "La dernière règle ne se vérifie qu'avec l'argument nommé <code>changes</code> : "
                    "un dictionnaire de nouvelles valeurs, aux noms des champs. La signature "
                    "complète est donc <code>checkSimulation(simulation, steps=5, changes=None)</code>. "
                    "La fonction applique les nouvelles valeurs comme le moteur, par un moyen réservé "
                    "au moteur et aux vérifications, réinitialise, fait quelques pas, et compare "
                    "l'état à celui d'une "
                    "simulation neuve, construite avec ces paramètres. Une simulation qui garderait "
                    "une copie d'un paramètre, dans son constructeur, échouerait ici : sa copie "
                    "garderait l'ancienne valeur. Ici, dix balles et un pas de 2 ms."
                ),
                run=self.checkBalls,
                diagram=uml_diagram("check-simulation"),
                diagramNote="<b>Référence</b> : la fonction, en UML. On l'appelle, sans la recopier.",
                references=[("checkSimulation", edustem_doc_url(Simulation, checkSimulation))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : reset() refait le même tirage",
                explanation=(
                    "Ces essais exercent la simulation sans moteur. <b>Ils ne font partie ni de "
                    "la simulation ni du contrat</b> : ils montrent ce que fait chaque membre, et "
                    "rien ne les exige."
                    "<br><br>La classe <code>BouncingBallsTrials</code> a été écrite pour ce "
                    "guide, dans le module de cette notion. Chacune de ses méthodes fait un essai "
                    "et rend ses lignes de lecture : une liste de chaînes, au format "
                    "<code>appel -&gt; valeur</code>. La page les réunit par "
                    "<code>\"\\n\".join(lines)</code> (<code>join()</code>, notion 1.1, étape « Plusieurs aiguilles » ; <code>\"\\n\"</code> est le saut de ligne), une ligne par chaîne, puis les écrit dans "
                    "la lecture. Le code montre le plan de la classe, et le premier essai en "
                    "entier."
                    "<br><br>L'essai <code>repeatInitialState()</code> lit la première balle, fait dix "
                    "pas, puis réinitialise : <code>before</code> et <code>after</code> sont "
                    "égaux, et <code>moved</code> en diffère. C'est la règle de "
                    "<code>reset()</code>, tenue grâce à la graine."
                    "<br><br><i>Pour l'exemple</i> : cinq balles, assez pour un tableau de "
                    "plusieurs rangées."
                ),
                run=self.tryInitialState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Outline(Trials, members=["repeatInitialState", "stepHundredTimes",
                                                     "readFrozenState", "buildFromParameters"],
                                    complete=["repeatInitialState"]),
                            self.tryInitialState),
                references=[("BouncingBalls.reset", edustem_doc_url(BouncingBalls, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : cent pas de step()",
                explanation=(
                    "L'essai <code>stepHundredTimes()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme le précédent, fait cent pas de 0,001 s, un dixième de "
                    "seconde simulée, et compare la première balle avant et après. Sa vitesse en "
                    "x ne change pas. Sa vitesse en y perd 0,981 m/s, soit 9,81 × 0,1, sans "
                    "rebond. Sa position en y descend de 1,37 m à 1,12 m, soit 0,25 m. La "
                    "balle partait déjà vers le bas, à −1,99 m/s : cette vitesse initiale compte "
                    "pour 0,20 m en 0,1 s. La pesanteur n'ajoute que ½ × 9,81 × 0,1², soit "
                    "0,05 m environ."
                ),
                run=self.tryHundredSteps,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.stepHundredTimes, self.tryHundredSteps),
                references=[("BouncingBalls.step", edustem_doc_url(BouncingBalls, "step"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : ce que l'interface tire d'un état figé",
                explanation=(
                    "L'essai <code>readFrozenState()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme les précédents, vérifie d'abord que le tableau des "
                    "positions est en lecture seule. Puis il lit ce que l'interface tirera de l'état "
                    "figé : ses dimensions (<code>shape</code>), le nombre de balles et l'énergie "
                    "mécanique, calculés à partir de l'état figé. Dans "
                    "l'interface, cet état figé arrive dans un instantané : on le lit par "
                    "<code>snapshot.state</code> (notion 1.2). "
                    "Le format <code>:.3f</code>, dans une f-string, écrit un nombre avec trois décimales."
                ),
                run=self.tryFrozenState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.readFrozenState, self.tryFrozenState),
                references=[("BouncingBalls.frozenState", edustem_doc_url(BouncingBalls, "frozenState"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : des paramètres neufs, une valeur refusée",
                explanation=(
                    "L'essai <code>buildFromParameters()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme les précédents, construit une simulation "
                    "de trois balles par ses paramètres, puis tente un nombre négatif. Hors du "
                    "moteur, on ne change pas les paramètres d'une simulation : on en construit une "
                    "neuve. La lecture montre ses paramètres, tels que la classe de données les "
                    "écrit, et le nombre de balles de son état figé. Le nombre négatif lève "
                    "<code>ValueError</code> dès la construction des paramètres, par "
                    "<code>__post_init__()</code> ; l'essai l'attrape pour écrire son message."
                ),
                run=self.tryParameters,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.buildFromParameters, self.tryParameters),
                references=[("BouncingBallsParameters", edustem_doc_url(BouncingBallsParameters))],
            ),
        ]
