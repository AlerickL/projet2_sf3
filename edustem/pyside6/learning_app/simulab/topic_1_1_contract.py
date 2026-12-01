"""Notion 1.1 : le contrat qu'une simulation fournit au moteur, sur des aiguilles des secondes.

Deux simulations de l'exemple publié
`edustem.pyside6.simulation.examples.clock_hand` implémentent le contrat
`Simulation` : `ClockHand`, une aiguille, puis `MultiClockHand`, quatre
aiguilles dont l'état est un tableau numpy. Aucun moteur ni aucun code Qt
dans cette notion : une simulation se construit, s'appelle et se vérifie
seule.

Étapes couvertes : le contrat, en diagramme UML, et ses règles ; l'état
figé (`@dataclass(frozen=True)`) ; l'implémentation, chaque membre marqué
`@override` ; le réglage de la simulation (`set_rate`) ; un tableau dans
l'état ; sa copie par `frozen_copy` ; la vérification
(`check_simulation`), où se présentent la page et la lecture. L'étape
« À vous » vérifie cinq variantes fautives, chacune la sienne. L'annexe
« Vérification explicite, hors du moteur », en fin de notion, réunit trois
essais (`ClockHandTrials`) : le contrat appelé directement, le réglage, la
copie figée d'un tableau.

Les variantes fautives et la classe d'essais sont écrites au niveau du
module : les variantes sont fautives exprès, et leur docstring le dit.

Chaque étape est une méthode de `QTopicContractTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulation.core.simulation_check import check_simulation
from ...simulation.core.simulation_contract import Simulation, frozen_copy
from ...simulation.examples.clock_hand.clock_hand import (
    ClockHand, ClockHandState, MultiClockHand, MultiClockHandState,
)
from ..common.doc_urls import edustem_doc_url, edustem_page_url, numpy_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, boxHtml, createSplitterLayout
from .uml_diagrams import uml_diagram

_DataclassUrl = "https://docs.python.org/3/library/dataclasses.html#dataclasses.dataclass"
_OverrideUrl = "https://docs.python.org/3/library/typing.html#typing.override"
_GenericsUrl = "https://docs.python.org/3/reference/compound_stmts.html#generic-classes"
_AbstractMethodUrl = "https://docs.python.org/3/library/abc.html#abc.abstractmethod"
_IsFiniteUrl = "https://docs.python.org/3/library/math.html#math.isfinite"

# The rules of the contract, from the docstring of Simulation: repeated wherever the contract is.
_RulesTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Membre</th><th>Règle du contrat</th></tr>"
    "<tr><td><code>dt</code></td><td>Le pas de temps, en secondes, strictement positif, fini et "
    "constant : il ne change jamais.</td></tr>"
    "<tr><td><code>reset()</code></td><td>Restaure tout l'état initial, même après une "
    "modification. Une <b>modification</b> est une fonction que l'interface fait exécuter sur la "
    "simulation, dans le fil du moteur (notion 1.2). Elle peut changer l'état ou un réglage : "
    "<code>reset()</code> défait ce qu'elle a fait à l'état, pas à un réglage. Un <b>réglage</b> "
    "de la simulation, comme la vitesse de l'aiguille, ne fait pas partie de l'état : il ne "
    "décrit pas la simulation à un instant, il dit comment elle avance. Il reste donc (étape "
    "« Un réglage de la simulation »).</td></tr>"
    "<tr><td><code>step()</code></td><td>Avance l'état de <code>dt</code>. Aucune entrée ni sortie "
    "(ni fichier, ni affichage). Se termine toujours : le moteur ne peut pas interrompre un pas "
    "en cours.</td></tr>"
    "<tr><td><code>frozen_state()</code></td><td>Copie l'état et ne calcule pas. Rend l'état figé, "
    "une classe de données <code>@dataclass(frozen=True)</code>, dont les tableaux sont copiés en lecture seule par "
    "<code>frozen_copy()</code> (étape « Copier le tableau : frozen_copy() »).</td></tr>"
    "</table>"
)

# The note above the diagram of the contract: one inherits from it, unlike the other references.
_ContractDiagramNote = (
    "<b>Référence</b> : le contrat, en UML. On ne le recopie pas : une simulation en hérite et "
    "redéfinit ses quatre membres abstraits."
)

# The note above the diagram of a function: one calls it.
_FunctionDiagramNote = "<b>Référence</b> : la fonction, en UML. On l'appelle, sans la recopier."


@dataclass
class LooseClockHandState:
    """Fautif exprès : une copie modifiable de l'état, sans `frozen=True`."""

    angle: float


class LooseStateHand(ClockHand):
    """Fautive exprès : `frozen_state()` rend une copie modifiable."""

    @override
    def frozen_state(self) -> LooseClockHandState:
        return LooseClockHandState(super().frozen_state().angle)


class SelfAdvancingHand(ClockHand):
    """Fautive exprès : `frozen_state()` fait avancer la simulation."""

    @override
    def frozen_state(self) -> ClockHandState:
        self.step()
        return super().frozen_state()


class ForgetfulHand(ClockHand):
    """Fautive exprès : `reset()` ne restaure pas l'état initial."""

    @override
    def reset(self) -> None:
        pass  # la faute : l'angle n'est pas remis à zéro


class NegativeDtHand(ClockHand):
    """Fautive exprès : `dt` est négatif."""

    @property
    @override
    def dt(self) -> float:
        return -0.01


class WritableHands(MultiClockHand):
    """Fautive exprès : `frozen_state()` range une copie modifiable du tableau.

    La copie est faite sans `frozen_copy()`.
    """

    @override
    def frozen_state(self) -> MultiClockHandState:
        # la faute : une copie modifiable
        return MultiClockHandState(super().frozen_state().angles.copy())


class ClockHandTrials:
    """Des vérifications explicites des aiguilles, hors du moteur.

    Chacune rend ses lignes, au format de la lecture.
    """

    def call_contract(self) -> list[str]:
        """Appelle le contrat directement, comme le fera le moteur.

        Fait cent pas, lit un état figé, puis appelle reset().
        """
        hand = ClockHand()
        for _ in range(100):
            hand.step()
        lines = [f"après 100 pas : hand.frozen_state() -> {hand.frozen_state()}"]
        hand.reset()
        lines.append(f"après reset() : hand.frozen_state() -> {hand.frozen_state()}")
        return lines

    def change_rate(self) -> list[str]:
        """Règle la vitesse, réinitialise, puis fait cent pas.

        Tente ensuite une vitesse invalide, puis fait un pas de plus.
        """
        hand = ClockHand()
        hand.set_rate(60.0)
        hand.reset()
        for _ in range(100):
            hand.step()
        lines = [f"après 100 pas : hand.frozen_state().angle -> "
                 f"{hand.frozen_state().angle:.1f}"]
        try:
            hand.set_rate(math.nan)
            lines.append("hand.set_rate(math.nan) -> aucune exception")
        except ValueError as error:
            lines.append(f"hand.set_rate(math.nan) -> ValueError: {error}")
        hand.step()
        lines.append(f"un pas de plus : hand.frozen_state().angle -> "
                     f"{hand.frozen_state().angle:.1f}")
        return lines

    def freeze_array(self) -> list[str]:
        """Range un tableau dans deux états figés, tel quel puis copié.

        Fait ensuite avancer le tableau en place.
        """
        angles = np.array([0.0, 90.0, 180.0, 270.0])  # le tableau de la simulation
        shared = MultiClockHandState(angles)  # partagé : le tableau même
        frozen = MultiClockHandState(frozen_copy(angles))  # copié, en lecture seule
        angles += 45.0  # la simulation avance son tableau, en place
        return [f"shared.angles -> {shared.angles}",
                f"shared.arrows -> {shared.arrows}",
                f"shared.angles.flags.writeable -> {shared.angles.flags.writeable}",
                f"frozen.angles -> {frozen.angles}",
                f"frozen.arrows -> {frozen.arrows}",
                f"frozen.angles.flags.writeable -> {frozen.angles.flags.writeable}"]


class QTopicContractTab(QWidget):
    """Onglet de la notion 1.1 : le contrat d'une simulation, sur des aiguilles des secondes.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        readout: La lecture sous la zone de contenu (outil présenté à
            l'étape « check_simulation() : la simulation contre le contrat »).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        handCombo: La liste des aiguilles à vérifier, chaque choix portant
            sa classe.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Le contrat : ce que la simulation fournit au moteur"
    TabToolTip = "Le contrat Simulation, implémenté sur des aiguilles des secondes, puis vérifié sans Qt"
    RecommendedPanelWidth = 680
    Objective = (
        "Implémenter, sur des aiguilles des secondes, le contrat qu'une simulation fournit au "
        "moteur, puis le vérifier sans moteur ni interface."
    )
    KeyConcepts = [
        "Le contrat : quatre membres que toute simulation fournit au moteur, chacun avec sa règle.",
        "La classe abstraite : une classe de base dont les membres abstraits doivent être redéfinis.",
        "L'état figé : la copie de l'état que rend la simulation, une classe de données qu'on ne "
        "peut plus modifier une fois créée.",
        "La redéfinition déclarée : une marque sur chaque membre redéfini.",
        "Le réglage de la simulation : une méthode hors du contrat, qui change un paramètre.",
        "La copie figée : la copie en lecture seule d'un tableau de l'état.",
        "La vérification : un appel qui exerce la simulation et nomme chaque règle enfreinte.",
    ]
    KeyApis = [
        "Simulation", "Simulation.dt", "Simulation.reset", "Simulation.step", "Simulation.frozen_state",
        "@dataclass(frozen=True)", "@override", "frozen_copy", "check_simulation",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.readout = QReadoutLabel()
        # The controls of the « À vous » step: created once, hidden, connected by connectControls().
        self.controls = QControlPanel()
        self.handCombo = self.controls.addComboBox("Aiguille", [
            ("ClockHand", ClockHand), ("LooseStateHand", LooseStateHand),
            ("SelfAdvancingHand", SelfAdvancingHand), ("ForgetfulHand", ForgetfulHand),
            ("NegativeDtHand", NegativeDtHand), ("MultiClockHand", MultiClockHand),
            ("WritableHands", WritableHands),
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
        """Vide la lecture et remet la liste à son état de départ, cachée et sans connexion."""
        self.controls.resetControls()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def _contractOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _rulesOnly(self) -> None:
        """Un tableau : rien ne s'exécute."""

    def _stateOnly(self) -> None:
        """Une classe de données : rien ne s'exécute."""

    def _setRateOnly(self) -> None:
        """Une méthode de l'aiguille : rien ne s'exécute."""

    def _clockHandOnly(self) -> None:
        """Une classe : rien ne s'exécute."""

    def _arrayStateOnly(self) -> None:
        """Une classe de données : rien ne s'exécute."""

    def _multiClockHandOnly(self) -> None:
        """Une classe et le diagramme d'une fonction : rien ne s'exécute."""

    def checkHands(self) -> None:
        """Vérifie les deux simulations de l'exemple contre le contrat."""
        handProblems = check_simulation(ClockHand())
        handsProblems = check_simulation(MultiClockHand())
        self.readout.setText(f"check_simulation(ClockHand()) -> {handProblems}\n"
                             f"check_simulation(MultiClockHand()) -> {handsProblems}")

    def connectControls(self) -> None:
        """Relie la liste des aiguilles au slot qui vérifie l'aiguille choisie.

        Vérifie ensuite le choix de départ.
        """
        self.handCombo.currentIndexChanged.connect(self.checkChosenHand)
        self.checkChosenHand()  # le choix de départ, que le signal n'annonce pas

    @Slot()
    def checkChosenHand(self) -> None:
        """Vérifie l'aiguille choisie, puis écrit la liste de ses problèmes."""
        handClass = self.handCombo.currentData()
        problems = check_simulation(handClass())
        self.readout.setText(f"check_simulation({self.handCombo.currentText()}()) -> "
                             f"{problems}")

    def _exploreRules(self) -> None:
        """Connecte la liste, qui vérifie l'aiguille de départ, puis la révèle."""
        self.connectControls()
        self.controls.reveal()

    def tryContract(self) -> None:
        """Essaie le contrat, hors du moteur, puis écrit ses lignes dans la lecture."""
        self.readout.setText("\n".join(ClockHandTrials().call_contract()))

    def _tryContractAlone(self) -> None:
        """Cache la liste de l'étape « À vous », puis fait l'essai du contrat, hors du moteur."""
        self.controls.setVisible(False)
        self.tryContract()

    def tryRate(self) -> None:
        """Essaie le réglage de la vitesse, puis écrit ses lignes dans la lecture."""
        self.readout.setText("\n".join(ClockHandTrials().change_rate()))

    def _tryRateAlone(self) -> None:
        """Cache la liste de l'étape « À vous », puis fait l'essai du réglage."""
        self.controls.setVisible(False)
        self.tryRate()

    def tryFrozenCopy(self) -> None:
        """Essaie la copie figée d'un tableau, puis écrit ses lignes dans la lecture."""
        self.readout.setText("\n".join(ClockHandTrials().freeze_array()))

    def _tryFrozenCopyAlone(self) -> None:
        """Cache la liste de l'étape « À vous », puis fait l'essai de la copie figée."""
        self.controls.setVisible(False)
        self.tryFrozenCopy()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        # The optional appendix that closes the topic, announced by the walkthrough above each title.
        trials = "Vérification explicite, hors du moteur"
        return [
            QStepWalkthrough.Step(
                title="Le contrat en UML : Simulation",
                explanation=(
                    "Cette notion ouvre le guide : elle n'a pas de récapitulatif, et elle définit "
                    "chaque mot du moteur dont elle se sert. La page « Le moteur de simulation "
                    "expliqué », la lecture préalable que nomme l'introduction du guide, les "
                    "développe : elle aide, sans être nécessaire pour suivre. L'exemple est une "
                    "aiguille des secondes, présentée après le contrat."
                    "<br><br>Le <b>moteur</b> de simulation d'edustem exécute une simulation pas à "
                    "pas et en transmet l'état à l'interface ; la notion 1.2 le présente. "
                    "Pour le moteur, une simulation est un objet qui respecte un "
                    "<b>contrat</b>. Ce contrat est la <b>classe abstraite</b> <code>Simulation</code>, "
                    "du module <code>edustem.pyside6.simulation.core.simulation_contract</code>. Le "
                    "nom du module commence par edustem, la bibliothèque dont le moteur de "
                    "simulation fait partie. La classe hérite de <code>ABC</code>, du module "
                    "<code>abc</code> de Python. Ses quatre "
                    "membres sont abstraits, marqués <code>@abstractmethod</code> : trois <b>méthodes "
                    "abstraites</b>, <code>reset()</code>, <code>step()</code> et "
                    "<code>frozen_state()</code>, et une propriété, <code>dt</code>. Une sous-classe doit "
                    "les redéfinir tous : créer une instance d'une classe qui en a oublié un lève "
                    "<code>TypeError</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "<b>Lire un diagramme de classes.</b> Ce guide présente la bibliothèque par des "
                    "diagrammes UML de son interface publique. La zone « Code de cette étape », plus "
                    "bas, ne montre que le code qu'on écrit ; ici, il n'y en a pas. Chaque boîte est "
                    "une classe : son nom en tête, puis ses membres, par compartiments."
                    "<ul>"
                    "<li>Un nom en italique est abstrait, celui d'une classe comme celui d'un "
                    "membre.</li>"
                    "<li>Le signe <code>+</code> marque un membre public. Le type d'un attribut ou "
                    "d'un résultat suit le deux-points ; une méthode sans type de résultat ne rend "
                    "rien.</li>"
                    "<li>La marque <code>«property»</code> désigne une propriété "
                    "(<code>@property</code>), et <code>{readOnly}</code> dit qu'elle n'a pas de "
                    "mutateur. La marque "
                    "<code>{query}</code> désigne une méthode qui ne change pas l'objet.</li>"
                    "<li>La petite case pointillée du coin, ici <code>S</code>, est le paramètre de "
                    "type d'une classe générique (plus bas).</li>"
                    "<li>Le triangle vide marque l'héritage, pointé vers la classe de base. Une boîte "
                    "pointillée est une classe hors du moteur, de Python, de Qt ou d'une autre partie "
                    "d'edustem, avec son module.</li>"
                    "<li>Chaque partie du moteur a sa couleur : le contrat en vert. Les autres "
                    "couleurs se présentent avec leur premier diagramme.</li>"
                    "</ul>"
                    "Les autres notations se présentent à leur premier emploi.<br><br>"
                    "La notation <code>Simulation[S]</code> désigne une classe générique : "
                    "<code>S</code> est le type de l'état figé que rend <code>frozen_state()</code>. "
                    "Une sous-classe le fixe : <code>Simulation[ClockHandState]</code> dira que "
                    "<code>frozen_state()</code> rend un <code>ClockHandState</code>, l'état figé de "
                    "l'aiguille (étape « L'état figé : @dataclass(frozen=True) »)."
                ),
                run=self._contractOnly,
                codeSource=(),
                diagram=uml_diagram("contract"),
                diagramNote=_ContractDiagramNote,
                references=[
                    ("Simulation", edustem_doc_url(Simulation)),
                    ("abc.abstractmethod", _AbstractMethodUrl),
                    ("Classes génériques", _GenericsUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les quatre règles du contrat",
                explanation=(
                    "Le diagramme de l'étape « Le contrat en UML : Simulation » nomme les quatre "
                    "membres du contrat. Chacun a sa règle. Ces règles emploient quelques mots du "
                    "moteur, définis ici en une phrase chacun ; la page « Le moteur de simulation "
                    "expliqué » les développe :"
                    "<ul>"
                    "<li>l'<b>état</b> est l'ensemble des grandeurs qui suffisent à décrire la "
                    "simulation à un instant ;</li>"
                    "<li>un <b>pas</b> avance l'état d'une durée fixe, le <b>pas de temps</b> "
                    "Δt (<code>dt</code>) ; le <b>temps simulé</b> est la somme des pas faits ;</li>"
                    "<li>un <b>fil</b> d'exécution (<i>thread</i>) est une suite d'instructions qui "
                    "s'exécute en même temps que les autres fils du programme ; le <b>moteur</b> "
                    "exécute la simulation dans son propre fil, pour que l'interface reste fluide "
                    "dans le sien ;</li>"
                    "<li>l'<b>état figé</b> est une copie de l'état qu'on ne peut plus modifier : "
                    "la simulation le rend, et l'interface le lit pendant que la simulation "
                    "avance ;</li>"
                    "<li>l'<b>instantané</b> est l'état figé, accompagné de l'<b>horloge du "
                    "moteur</b> : le temps simulé et le nombre de pas, et non l'heure réelle. Le "
                    "moteur le livre à l'interface (notion 1.2).</li>"
                    "</ul>"
                    "Chaque membre, et sa règle :<br>" + _RulesTable +
                    "<br><br>La fonction <code>check_simulation()</code> vérifie plusieurs de ces règles "
                    "sur une simulation (étape « check_simulation() : la simulation contre le contrat »)."
                ),
                run=self._rulesOnly,
                codeSource=(),
                references=[("Simulation", edustem_doc_url(Simulation))],
            ),
            QStepWalkthrough.Step(
                title="L'état figé : @dataclass(frozen=True)",
                explanation=(
                    "Une simulation s'écrit en deux classes : la classe de son état figé, puis la "
                    "simulation elle-même. La première vient d'abord, car la simulation la nomme : c'est le type "
                    "<code>S</code>, que rendra <code>frozen_state()</code>. Une classe de "
                    "données déclarée avec <code>@dataclass(frozen=True)</code> ne se modifie plus "
                    "une fois créée : une affectation à l'un de ses champs lève "
                    "<code>dataclasses.FrozenInstanceError</code>. C'est ce que demande la règle "
                    "de <code>frozen_state()</code> : l'interface lit l'état figé dans son fil, "
                    "pendant que la simulation avance dans le sien, et personne ne peut le "
                    "modifier. Pour un champ nombre, <code>frozen=True</code> suffit ; un tableau "
                    "demande plus (étape « Plusieurs aiguilles : un tableau dans l'état »). Le "
                    "décorateur écrit aussi, de lui-même, un constructeur qui reçoit "
                    "les champs, <code>ClockHandState(45.0)</code>, et une écriture lisible de "
                    "l'objet, <code>ClockHandState(angle=45.0)</code>."
                    "<br><br>L'exemple est une aiguille des secondes, la plus petite simulation qui "
                    "respecte le contrat. Il est publié avec le moteur de simulation, dans le paquet "
                    "<code>edustem.pyside6.simulation.examples.clock_hand</code> ; "
                    f'<a href="{edustem_page_url("clock_hand_example")}">sa page</a>, dans la '
                    "documentation du moteur, le montre en entier. Le code montre la classe "
                    "<code>ClockHandState</code> en <b>plan</b> : ses membres, sa docstring réduite à "
                    "sa première "
                    "ligne. Elle a un champ, <code>angle</code> : l'angle de l'aiguille en degrés, "
                    "compté dans le sens horaire depuis midi. La chaîne sous le champ le documente."
                    "<br><br><i>Pour l'exemple</i> : la propriété <code>arrow</code> dessine "
                    "l'aiguille. Elle ne reçoit rien et rend la flèche de la plus proche de huit "
                    "directions : ↑ à 0°, → à 90°, ↓ à 180°, ← à 270°, une diagonale entre deux. La "
                    "fonction <code>math.floor(x + 0.5)</code> arrondit au rang le plus proche, un "
                    "cas à mi-chemin allant au rang suivant ; <code>round()</code>, lui, irait au "
                    "rang pair. L'opérateur <code>% 8</code> ramène le rang entre 0 et 7. Le "
                    "commentaire de la propriété est en anglais, comme tous les commentaires de la "
                    "bibliothèque et de ses exemples ; leurs docstrings sont en français."
                ),
                run=self._stateOnly,
                codeSource=(QStepWalkthrough.ClassOutline(ClockHandState, complete=["arrow"]),),
                references=[("dataclass", _DataclassUrl), ("ClockHandState", edustem_doc_url(ClockHandState))],
            ),
            QStepWalkthrough.Step(
                title="Implémenter le contrat : @override",
                explanation=(
                    "La classe <code>ClockHand</code> hérite de la classe abstraite "
                    "<code>Simulation[ClockHandState]</code> et redéfinit ses quatre membres "
                    "abstraits. Le code montre la classe telle que l'exemple la publie, sa "
                    "docstring réduite à sa première ligne, sans son réglage "
                    "<code>set_rate()</code> (étape suivante)."
                    "<br><br>Le décorateur <code>@override</code>, du module <code>typing</code>, "
                    "marque chaque membre du contrat. Il déclare qu'une méthode en redéfinit une de "
                    "la classe de base : le code se lit sans deviner, et un nom mal orthographié est "
                    "signalé par un éditeur de code au lieu de créer une méthode que "
                    "personne n'appelle. Pour la propriété <code>dt</code>, il s'écrit sous "
                    "<code>@property</code>."
                    "<ul>"
                    "<li>Le constructeur, <code>__init__()</code>, déclare deux attributs : la "
                    "vitesse angulaire, de 6° par seconde simulée, et l'angle. Les deux soulignés "
                    "de <code>self.__rate</code> rendent l'attribut privé : seules les méthodes de "
                    "<code>ClockHand</code> y accèdent par ce nom. Le constructeur appelle ensuite "
                    "<code>reset()</code>, qui fixe l'état initial. Le moteur n'appelle pas "
                    "<code>reset()</code> à sa construction : la simulation doit donc être prête "
                    "dès son propre constructeur.</li>"
                    "<li>La propriété <code>dt</code> rend 0,01 : un pas vaut un centième de "
                    "seconde simulée.</li>"
                    "<li>La méthode <code>reset()</code> remet l'angle à 0, midi. La vitesse, un "
                    "réglage de la simulation, ne change pas.</li>"
                    "<li>La méthode <code>step()</code> avance l'angle de la vitesse fois "
                    "<code>dt</code>, soit 0,06° par pas. L'opérateur <code>% 360.0</code> le ramène "
                    "entre 0 et 360. L'expression <code>self.dt</code> se lit sans parenthèses, car "
                    "<code>dt</code> est une propriété.</li>"
                    "<li>La méthode <code>frozen_state()</code> rend un <code>ClockHandState</code> "
                    "neuf, l'état figé : une copie, sans aucun calcul.</li>"
                    "</ul>"
                ),
                run=self._clockHandOnly,
                codeSource=(QStepWalkthrough.ClassOutline(
                    ClockHand, members=["__init__", "dt", "reset", "step", "frozen_state"],
                    complete=["__init__", "dt", "reset", "step", "frozen_state"]),),
                references=[
                    ("typing.override", _OverrideUrl),
                    ("ClockHand", edustem_doc_url(ClockHand)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un réglage de la simulation : set_rate()",
                explanation=(
                    "La méthode <code>set_rate()</code> de <code>ClockHand</code> est hors "
                    "du contrat : le moteur ne l'appelle jamais de lui-même. Elle change un "
                    "paramètre, la vitesse, qui survit à <code>reset()</code>, car "
                    "<code>reset()</code> ne restaure que l'état. L'interface ne l'appelle pas non "
                    "plus directement : elle la fait exécuter dans le fil du moteur, par "
                    "<code>modify()</code>, une méthode du moteur qui transmet une fonction à son fil "
                    "(notion 1.2). C'est ainsi qu'on rend une simulation réglable."
                    "<br><br>La méthode <code>set_rate()</code> refuse une valeur infinie ou NaN "
                    "(<i>not a number</i>) par <code>ValueError</code>, et garde alors la vitesse "
                    "précédente. La fonction <code>math.isfinite()</code> fait le test. Dans le "
                    "message, <code>!r</code> écrit la valeur comme Python l'écrit."
                ),
                run=self._setRateOnly,
                codeSource=(ClockHand.set_rate,),
                references=[
                    ("ClockHand.set_rate", edustem_doc_url(ClockHand, "set_rate")),
                    ("math.isfinite", _IsFiniteUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Plusieurs aiguilles : un tableau dans l'état",
                explanation=(
                    "L'aiguille n'a qu'un nombre. Un état plus riche porte un tableau numpy : ici, "
                    "les angles de plusieurs aiguilles. La classe <code>MultiClockHandState</code>, "
                    "de l'exemple, en est l'état figé, avec un champ, <code>angles</code>, de forme "
                    "(n,)."
                    "<br><br>La déclaration <code>frozen=True</code> ne suffit plus. Elle empêche de "
                    "remplacer le champ, mais pas d'écrire dans le tableau qu'il désigne. Rangé tel "
                    "quel, le tableau de l'état figé serait celui de la simulation, qui continue "
                    "d'avancer dans son fil pendant que l'interface le lit. La règle de "
                    "<code>frozen_state()</code> demande donc d'y ranger une copie indépendante, en "
                    "lecture seule : l'étape suivante la fait."
                    "<br><br><i>Pour l'exemple</i> : la propriété <code>arrows</code> rend les "
                    "flèches de toutes les aiguilles, séparées par une espace. Elle construit, pour "
                    "chaque angle, un <code>ClockHandState</code> et lit sa flèche "
                    "(<code>arrow</code>, étape « L'état figé : @dataclass(frozen=True) ») ; "
                    "<code>float(angle)</code> convertit un nombre de numpy en nombre de Python. "
                    "L'expression génératrice <code>(… for angle in self.angles)</code> produit ces "
                    "flèches une à une, et la méthode <code>join()</code> de la chaîne d'une espace "
                    "les réunit, une espace entre deux."
                ),
                run=self._arrayStateOnly,
                codeSource=(MultiClockHandState,),
                references=[("MultiClockHandState", edustem_doc_url(MultiClockHandState))],
            ),
            QStepWalkthrough.Step(
                title="Copier le tableau : frozen_copy()",
                explanation=(
                    "La fonction <code>frozen_copy(tableau)</code>, du même module que "
                    "<code>Simulation</code>, fait la copie que demande la règle de "
                    "<code>frozen_state()</code>. Elle rend une copie indépendante du tableau, que la "
                    "simulation ne touche plus, et la met en lecture seule : une affectation dans la "
                    "copie lèverait <code>ValueError</code>. L'attribut <code>flags.writeable</code> "
                    "d'un tableau dit s'il accepte l'écriture ; celui de la copie est faux."
                    + QStepWalkthrough.DiagramMarker +
                    "Une fonction d'un module, hors de toute classe, paraît dans une boîte marquée "
                    "<code>«utility»</code>, au nom du module ; soulignée, car elle ne s'applique à "
                    "aucun objet."
                    "<br><br>La classe <code>MultiClockHand</code>, de l'exemple, s'en sert. Sa "
                    "méthode <code>frozen_state()</code> tient en une ligne : elle copie le tableau des "
                    "angles, protège la copie, puis la range dans un état figé neuf. La copie est "
                    "nécessaire, car <code>step()</code> avance les angles <b>en place</b>, dans le "
                    "même tableau : <code>+=</code> et <code>%=</code> écrivent leur résultat dans "
                    "le tableau, sans en créer un autre."
                    "<ul>"
                    "<li>Le constructeur reçoit le nombre d'aiguilles, <code>count</code>, 4 par "
                    "défaut, et refuse moins d'une aiguille par <code>ValueError</code>.</li>"
                    "<li>La méthode <code>reset()</code> répartit les aiguilles sur le cadran : "
                    "<code>np.arange(count)</code> rend 0, 1, …, count − 1, et la multiplication "
                    "par 360 / count donne 0°, 90°, 180° et 270° pour quatre aiguilles, soit 15 "
                    "secondes d'écart sur le cadran.</li>"
                    "<li>La propriété <code>dt</code> et la méthode <code>set_rate()</code> "
                    "s'écrivent comme dans <code>ClockHand</code>, sans en hériter : le plan les "
                    "réduit à leur signature.</li>"
                    "</ul>"
                    "L'essai « Vérifier : partagé ou copié », en annexe de la notion, montre ce "
                    "qui arrive à un tableau rangé tel quel."
                ),
                run=self._multiClockHandOnly,
                codeSource=(QStepWalkthrough.ClassOutline(
                    MultiClockHand, complete=["__init__", "reset", "step", "frozen_state"]),),
                diagram=uml_diagram("frozen-copy"),
                diagramNote=_FunctionDiagramNote,
                references=[
                    ("frozen_copy", edustem_doc_url(Simulation, frozen_copy)),
                    ("MultiClockHand", edustem_doc_url(MultiClockHand)),
                    ("ndarray.flags", numpy_doc_url("ndarray.flags")),
                ],
            ),
            QStepWalkthrough.Step(
                title="check_simulation() : la simulation contre le contrat",
                explanation=(
                    "La fonction <code>check_simulation(simulation, steps=5)</code>, du module "
                    "<code>edustem.pyside6.simulation.core.simulation_check</code>, exerce une "
                    "simulation comme le ferait le moteur, sans moteur ni Qt. Elle lit "
                    "<code>dt</code>, réinitialise, prend des états figés, calcule cinq pas, puis "
                    "réinitialise encore. Elle rend la liste des règles enfreintes, une phrase par "
                    "règle ; une liste vide veut dire que rien n'a été détecté. Pour les deux "
                    "simulations de l'exemple, la liste est vide. Dans le diagramme, "
                    "<code>Simulation[Any]</code> accepte une simulation dont l'état figé est de "
                    "n'importe quel type : <code>Any</code>, du module <code>typing</code>, désigne "
                    "n'importe quel type. Le signe <code>=</code> donne la valeur par défaut d'un "
                    "paramètre : ici, cinq pas."
                    + QStepWalkthrough.DiagramMarker +
                    "La fonction vérifie cinq choses :"
                    "<ul>"
                    "<li><code>dt</code> est positif et fini ;</li>"
                    "<li><code>frozen_state()</code> ne change pas la simulation ;</li>"
                    "<li><code>frozen_state()</code> rend une copie qu'on ne peut plus modifier, aux "
                    "tableaux en lecture seule ;</li>"
                    "<li>l'état figé ne bouge plus quand la simulation avance ;</li>"
                    "<li><code>step()</code> fait évoluer l'état, et <code>reset()</code> le "
                    "restaure.</li>"
                    "</ul>"
                    "Elle ne voit que ce que cinq pas révèlent, en partant de l'état "
                    "initial : une simulation immobile à son départ, à l'équilibre par exemple, "
                    "reçoit à tort la phrase d'un <code>step()</code> qui ne ferait rien. On la "
                    "vérifie donc dans un état qui bouge dès le départ, en choisissant au besoin "
                    "les arguments de son constructeur."
                    + boxHtml(
                        "<b>Bonne pratique</b> : appelez <code>check_simulation()</code> dans les tests "
                        "de votre simulation (notion 3.2), et de nouveau à chaque changement de l'un "
                        "des quatre membres du contrat. Le moteur ne l'appelle pas : c'est à vous de "
                        "le faire.") +
                    "La méthode <code>checkHands()</code> appartient à la page de cette notion. La "
                    "page est un widget, <code>QTopicContractTab</code>, écrit pour ce guide : "
                    "chaque étape du guide en est une méthode, et <code>self</code> est cette page. "
                    "Le code montre chaque méthode sous l'en-tête de sa classe, "
                    "<code>class QTopicContractTab(QWidget):</code>, suivi de la ligne "
                    "<code>...</code> : les autres membres de la page sont omis. Il en ira de "
                    "même dans tout le guide."
                    "<br><br>Deux conventions de nommage se côtoient. Dans une classe de Qt, comme "
                    "la page, les noms suivent celle de Qt, en <i>camelCase</i> : les mots collés, "
                    "chacun après le premier avec une majuscule, <code>checkHands()</code>, "
                    "<code>handProblems</code>. Un module d'edustem dont le nom commence par "
                    "<code>q_</code> la suit aussi en entier, fonctions comprises : c'est un module "
                    "de Qt. Ailleurs, les noms suivent celle de Python, en "
                    "<i>snake_case</i> : les mots en minuscules, séparés par un souligné, "
                    "<code>check_simulation()</code>."
                    "<br><br>Le résultat s'écrit sous la zone de contenu, dans la <b>lecture</b> "
                    "(<code>self.readout</code>). C'est un outil écrit pour ce guide, qui ne fait "
                    "partie ni du moteur de simulation ni de Qt. Une seule de ses méthodes paraît "
                    "dans le code : <code>setText(texte)</code>, qui y affiche un texte, d'une ou "
                    "de plusieurs lignes. Une ligne de la lecture s'écrit <code>appel -> "
                    "valeur</code>, la valeur telle que Python l'écrit : c'est du code, avec un "
                    "point décimal, et non la virgule de la prose."
                ),
                run=self.checkHands,
                diagram=uml_diagram("check-simulation"),
                diagramNote=_FunctionDiagramNote,
                references=[("check_simulation", edustem_doc_url(Simulation, check_simulation))],
            ),
            QStepWalkthrough.Step(
                title="À vous : enfreindre une règle",
                explanation=(
                    "Une liste déroulante (<code>QComboBox</code>), « Aiguille » "
                    "(<code>self.handCombo</code>), propose sept classes. Elle range chaque "
                    "simulation de l'exemple avant les variantes fautives qui en héritent :"
                    "<ul>"
                    "<li><code>ClockHand</code>, le choix de départ, puis ses quatre variantes "
                    "fautives ;</li>"
                    "<li><code>MultiClockHand</code>, l'autre simulation de la notion (étape "
                    "« Copier le tableau : frozen_copy() »), puis sa variante fautive.</li>"
                    "</ul>"
                    "Les deux simulations de l'exemple respectent le contrat. Les cinq variantes "
                    "sont fautives exprès. Chacune redéfinit un seul membre, par "
                    "<code>super()</code> quand elle a besoin de l'original : les attributs de "
                    "l'exemple sont privés, une sous-classe n'y accède pas."
                    "<ul>"
                    "<li><code>LooseStateHand</code> rend une copie modifiable de l'état, "
                    "<code>LooseClockHandState</code>, déclarée sans <code>frozen=True</code>. "
                    "Son type de retour change donc : un <code>LooseClockHandState</code> n'est "
                    "pas un <code>ClockHandState</code>. Un <b>vérificateur de types</b>, un outil "
                    "souvent intégré à l'éditeur de code, qui lit les annotations sans exécuter le "
                    "programme, signale cette redéfinition. Python, lui, "
                    "l'exécute sans rien vérifier : <code>check_simulation()</code> trouve la "
                    "faute à l'exécution, par la copie modifiable ;</li>"
                    "<li><code>SelfAdvancingHand</code> fait un pas à chaque "
                    "<code>frozen_state()</code> ;</li>"
                    "<li><code>ForgetfulHand</code> a un <code>reset()</code> qui ne fait "
                    "rien ;</li>"
                    "<li><code>NegativeDtHand</code> a un <code>dt</code> négatif ;</li>"
                    "<li><code>WritableHands</code> range dans l'état figé une copie modifiable des "
                    "angles, faite par la méthode <code>copy()</code> du tableau, au lieu de "
                    "<code>frozen_copy()</code>.</li>"
                    "</ul>"
                    "Chaque choix de la liste porte deux valeurs, attachées à sa création par la "
                    "méthode <code>addItem(texte, donnée)</code> de <code>QComboBox</code> : un "
                    "texte, le nom de la classe, qui s'affiche ; une donnée, la classe elle-même, "
                    "qui reste attachée au choix sans s'afficher. En Python, une classe est un "
                    "objet comme un autre : elle se range dans une liste ou se passe en argument, "
                    "et l'appeler crée une instance. La méthode <code>currentData()</code> rend la "
                    "donnée du choix courant, ici une classe, et <code>currentText()</code> son "
                    "texte."
                    "<br><br>Comme dans toute étape « À vous », la liste a été créée avec la page, "
                    "cachée ; ce guide appelle <code>connectControls()</code>, puis la montre. La "
                    "méthode "
                    "<code>checkChosenHand()</code> est un slot : <code>@Slot()</code>, de "
                    "<code>PySide6.QtCore</code>, le déclare. La liste émet le signal "
                    "<code>currentIndexChanged</code> quand le choix change, avec l'index du "
                    "nouveau choix, un <code>int</code>. Le slot n'en a pas besoin : "
                    "<code>currentData()</code> lui donne la classe choisie. Il ne prend donc aucun "
                    "paramètre, et <code>@Slot()</code> reste vide. Qt accepte ce branchement : il "
                    "ignore les arguments du signal que le slot ne prend pas. Le slot crée une "
                    "instance de la classe choisie, <code>handClass()</code>, et la vérifie."
                    "<br><br>Le signal n'est émis qu'à un changement de choix : le choix de départ "
                    "ne l'émet jamais. La méthode <code>connectControls()</code> appelle donc le "
                    "slot une fois, juste après le branchement, et la lecture donne déjà la "
                    "vérification de <code>ClockHand</code>. C'est le geste de tout branchement "
                    "tardif : mettre l'affichage à jour une fois, puis laisser le signal faire le "
                    "reste."
                    "<br><br>Choisissez chaque variante, et lisez la phrase de "
                    "<code>check_simulation()</code> : elle nomme la règle enfreinte. Ses phrases "
                    "sont en anglais, comme les commentaires de la bibliothèque."
                ),
                run=self._exploreRules,
                codeSource=(self.connectControls, self.checkChosenHand, LooseClockHandState,
                            LooseStateHand, SelfAdvancingHand, ForgetfulHand, NegativeDtHand, WritableHands),
                references=[
                    ("check_simulation", edustem_doc_url(Simulation, check_simulation)),
                    ("QComboBox.currentData", qt_doc_url("QtWidgets", "QComboBox", "currentData")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : step(), frozen_state(), reset()",
                explanation=(
                    "<b>Les essais de cette annexe ne font partie ni de la simulation ni du contrat.</b> Ils "
                    "appellent l'aiguille directement, sans moteur ni Qt, pour voir ce que fait "
                    "chacun de ses membres."
                    "<br><br>La classe <code>ClockHandTrials</code>, écrite pour ce guide, est dans le module de "
                    "cette notion. Chaque méthode fait un essai et rend la liste de ses lignes, "
                    "une <code>list[str]</code>, au format de la lecture. Chaque essai vérifie à "
                    "l'œil : on lit le résultat dans la lecture, sans <code>unittest</code> ni "
                    "moteur. Les tests automatiques d'une simulation viennent à la notion 3.2."
                    "<br><br>La méthode <code>tryContract()</code> crée un objet de la "
                    "classe, appelle l'essai, puis écrit ses lignes dans la lecture. La méthode "
                    "<code>join()</code> (étape « Plusieurs aiguilles ») les réunit, ici avec un "
                    "saut de ligne entre deux : <code>\"\\n\".join(lignes)</code>."
                    "<br><br>Le premier essai fait ce que fera le moteur, dans son fil : cent fois "
                    "<code>step()</code>, <code>frozen_state()</code>, puis <code>reset()</code> et "
                    "<code>frozen_state()</code> encore. Cent pas de 0,01 s font une seconde "
                    "simulée : l'aiguille avance de 6°, et <code>reset()</code> la ramène à midi. "
                    "Une classe de données s'écrit avec ses champs : "
                    "<code>ClockHandState(angle=…)</code>."
                    "<br><br>La lecture donne <code>5.99999999999999</code>, et non "
                    "<code>6.0</code> : cent additions de 0,06 en nombres à virgule flottante "
                    "accumulent une petite erreur d'arrondi."
                ),
                run=self._tryContractAlone,
                codeSource=(ClockHandTrials.call_contract, self.tryContract),
                appendix=trials,
                references=[("Simulation.step", edustem_doc_url(Simulation, "step"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : le réglage set_rate()",
                explanation=(
                    "L'essai <code>change_rate()</code> est une méthode de <code>ClockHandTrials</code>, "
                    "comme le précédent ; <code>tryRate()</code>, de la page, écrit ses lignes dans "
                    "la lecture."
                    "<br><br>Cet essai règle la vitesse, comme le fera une modification "
                    "(notion 1.2). Après <code>set_rate(60.0)</code> et <code>reset()</code>, cent "
                    "pas avancent l'aiguille de 60° : le réglage survit à <code>reset()</code>. Le "
                    "format <code>:.1f</code>, dans une f-string, écrit un nombre avec une décimale."
                    "<br><br>Puis l'essai tente <code>set_rate(math.nan)</code>, où "
                    "<code>math.nan</code> est la valeur NaN. Le refus se lit dans la lecture, avec "
                    "son message, et un pas de plus "
                    "avance encore l'aiguille de 0,6° : la vitesse est restée de 60° par seconde. "
                    "Le refus est celui de l'étape « Un réglage de la simulation »."
                ),
                run=self._tryRateAlone,
                codeSource=(ClockHandTrials.change_rate, self.tryRate),
                appendix=trials,
                references=[("ClockHand.set_rate", edustem_doc_url(ClockHand, "set_rate"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : partagé ou copié",
                explanation=(
                    "L'essai <code>freeze_array()</code> est une méthode de <code>ClockHandTrials</code>, "
                    "comme les précédents ; <code>tryFrozenCopy()</code>, de la page, écrit ses "
                    "lignes dans la lecture."
                    "<br><br>Cet essai montre pourquoi <code>MultiClockHand</code> copie son tableau "
                    "(étape « Copier le tableau : frozen_copy() »). Il range le même tableau de quatre "
                    "angles dans deux <code>MultiClockHandState</code>. Le premier, <code>shared</code>, "
                    "reçoit le tableau tel quel : il le partage avec la simulation, et n'a d'état "
                    "figé que le nom. Le second, <code>frozen</code>, un vrai état figé, reçoit une "
                    "copie, par "
                    "<code>frozen_copy()</code>. Puis la simulation avance son tableau en place, "
                    "comme le fait <code>step()</code> : <code>shared</code> change avec lui, ses "
                    "flèches aussi, <code>frozen</code> non. La lecture donne aussi "
                    "<code>flags.writeable</code> pour chacun : vrai pour le tableau partagé, faux "
                    "pour la copie."
                    "<br><br><i>Pour l'exemple</i> : quatre angles à 15 secondes d'écart, et l'avance "
                    "de la simulation réduite à une addition de 45°."
                ),
                run=self._tryFrozenCopyAlone,
                codeSource=(ClockHandTrials.freeze_array, self.tryFrozenCopy),
                appendix=trials,
                references=[
                    ("frozen_copy", edustem_doc_url(Simulation, frozen_copy)),
                    ("ndarray.flags", numpy_doc_url("ndarray.flags")),
                ],
            ),
        ]
