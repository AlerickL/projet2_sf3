"""Notion 2.1 : la simulation des balles qui rebondissent, l'exemple publié avec le moteur.

Le code montré est le source réel de `bouncing_balls.py`, dans l'exemple
`edustem.pyside6.simulation.examples.bouncing_balls` : l'état figé
`BouncingBallsState` et la simulation `BouncingBalls`. Le contrat
`Simulation`, du moteur, paraît seulement en référence. Aucun moteur ni
aucun code Qt dans cette notion : la simulation se lit et se vérifie seule.

Étapes couvertes : récapitulatif du contrat ; l'état figé ; les
constantes, les réglages et `dt` ; `reset()` et sa graine ; `step()` et ses
rebonds par masque ; `frozen_state()` ; `set_count()`, qui recrée l'état ;
`check_simulation()`. Pas d'étape « À vous » : la notion lit du code.
L'annexe « Vérification explicite, hors du moteur » la ferme : quatre essais, chacun une méthode
de `BouncingBallsTrials`.

`BouncingBallsTrials` est écrite au niveau du module, hors de la page.

Chaque étape est une méthode de `QTopicBallsTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulation.core.simulation_check import check_simulation
from ...simulation.core.simulation_contract import Simulation
from ...simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsState
from ..common.doc_urls import edustem_doc_url, edustem_page_url, numpy_page_url
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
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


class BouncingBallsTrials:
    """Des vérifications explicites de l'exemple des balles, hors du moteur.

    Chacune rend ses lignes de lecture. Elles essaient la simulation. Ni la
    simulation ni le contrat n'en ont besoin. La page écrit leurs lignes dans
    la lecture, au format `appel -> valeur`.
    """

    def repeat_initial_state(self) -> list[str]:
        """Lit la première balle, fait dix pas, réinitialise, puis la relit."""
        balls = BouncingBalls(5)
        before = balls.frozen_state().positions[0]
        for _ in range(10):
            balls.step()
        moved = balls.frozen_state().positions[0]
        balls.reset()
        after = balls.frozen_state().positions[0]
        return [f"before -> {before}", f"moved -> {moved}", f"after -> {after}"]

    def step_hundred_times(self) -> list[str]:
        """Compare la première balle avant et après cent pas.

        Cent pas font un dixième de seconde simulée.
        """
        balls = BouncingBalls(5)
        first = balls.frozen_state()
        for _ in range(100):
            balls.step()
        last = balls.frozen_state()
        return [f"first.positions[0] -> {first.positions[0]}",
                f"first.velocities[0] -> {first.velocities[0]}",
                f"last.positions[0] -> {last.positions[0]}",
                f"last.velocities[0] -> {last.velocities[0]}"]

    def read_frozen_state(self) -> list[str]:
        """Prend l'état figé, puis lit ce que l'interface en tirera."""
        frozen = BouncingBalls(5).frozen_state()
        return [
            f"frozen.positions.flags.writeable -> {frozen.positions.flags.writeable}",
            f"frozen.positions.shape -> {frozen.positions.shape}",
            f"frozen.count -> {frozen.count}",
            f"frozen.mechanical_energy() -> {frozen.mechanical_energy():.3f}",
        ]

    def change_ball_count(self) -> list[str]:
        """Passe de cinq balles à trois, puis tente un nombre négatif."""
        balls = BouncingBalls(5)
        balls.set_count(3)
        lines = [f"balls.count -> {balls.count}",
                 f"balls.frozen_state().count -> {balls.frozen_state().count}"]
        try:
            balls.set_count(-1)
        except ValueError as error:
            lines.append(f"balls.set_count(-1) -> ValueError: {error}")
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
        "<b>État figé</b> : la copie de l'état que rend <code>frozen_state()</code>, une classe de "
        "données figée aux tableaux en lecture seule ; l'interface la lit dans l'instantané.",
        "<b>Réglage de la simulation</b> : un paramètre qui survit à la réinitialisation, "
        "contrairement à l'état.",
        "<b>Même tirage à chaque réinitialisation</b> : un générateur neuf, de même graine, à chaque "
        "<code>reset()</code>, comme le veut le contrat.",
        "<b>Euler semi-implicite</b> : la vitesse change d'abord, puis la position avance avec la "
        "nouvelle vitesse.",
        "<b>Vérification du contrat</b> : exercer la simulation sans moteur, avant de la lui confier.",
        "<b>Vérifications explicites</b>, en fin de notion : elles vérifient la simulation sans en faire partie.",
    ]
    KeyApis = [
        "BouncingBallsState", "BouncingBallsState.count", "BouncingBallsState.mechanical_energy",
        "BouncingBalls", "BouncingBalls.dt", "BouncingBalls.reset", "BouncingBalls.step",
        "BouncingBalls.frozen_state", "BouncingBalls.count", "BouncingBalls.set_count", "check_simulation",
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

    def _settingsOnly(self) -> None:
        """Un extrait de classe : rien ne s'exécute."""

    def _resetOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _stepOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _frozenStateOnly(self) -> None:
        """Une méthode de la simulation : rien ne s'exécute."""

    def _setCountOnly(self) -> None:
        """Une propriété et une méthode de la simulation : rien ne s'exécute."""

    def checkBalls(self) -> None:
        """Vérifie la simulation des balles contre le contrat."""
        problems = check_simulation(BouncingBalls())
        self.readout.setText(f"check_simulation(BouncingBalls()) -> {problems}")

    def repeatInitialState(self) -> None:
        """Fait l'essai de reset(), puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().repeat_initial_state()
        self.readout.setText("\n".join(lines))

    def stepHundredTimes(self) -> None:
        """Fait l'essai des cent pas, puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().step_hundred_times()
        self.readout.setText("\n".join(lines))

    def readFrozenState(self) -> None:
        """Fait l'essai de l'état figé, puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().read_frozen_state()
        self.readout.setText("\n".join(lines))

    def changeBallCount(self) -> None:
        """Fait l'essai de set_count(), puis écrit ses lignes dans la lecture."""
        lines = BouncingBallsTrials().change_ball_count()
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
                    "moteur quatre membres, et respecte une règle pour chacun :<br>"
                    + _RulesTable + QStepWalkthrough.DiagramMarker +
                    "<br>Le contrat ne l'exige pas, mais c'est une bonne pratique : traiter tous "
                    "les éléments d'un coup avec numpy (notion 3.5). Les balles la suivent."
                    "<br><br>Ce chapitre lit une simulation plus riche que l'aiguille : des balles qui "
                    "tombent et rebondissent dans une boîte. Son code est celui d'un <b>exemple</b> "
                    "publié avec le moteur de simulation, le paquet "
                    "<code>edustem.pyside6.simulation.examples.bouncing_balls</code>. Ce guide le "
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
                    "l'état figé que rend <code>frozen_state()</code>. C'est une classe de données "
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
                    "<li><code>box_size</code> : le côté de la boîte carrée, dont le coin "
                    "inférieur gauche est l'origine ;</li>"
                    "<li><code>gravity</code> : l'accélération de la pesanteur, vers le bas.</li>"
                    "</ul>"
                    "La chaîne sous chaque champ est sa documentation. Deux membres se calculent "
                    "à partir des champs :"
                    "<ul>"
                    "<li><code>count</code>, une propriété, rend le nombre de balles : le nombre "
                    "de rangées de <code>positions</code> ;</li>"
                    "<li><code>mechanical_energy()</code> rend l'énergie cinétique et potentielle "
                    "de toutes les balles, en joules, chacune d'une masse d'un kilogramme. "
                    "L'expression <code>positions[:, 1]</code> est la colonne y : toutes les rangées, la "
                    "colonne d'indice 1.</li>"
                    "</ul>"
                    "Ces deux membres s'appellent sur l'état figé, dans le fil de l'interface. "
                    "La méthode <code>frozen_state()</code> n'a donc rien à calculer : elle copie. La fenêtre de "
                    "l'exemple s'en sert pour sa barre d'état (notion 2.3)."
                ),
                run=self._stateOnly,
                codeSource=(BouncingBallsState,),
                references=[("BouncingBallsState", edustem_doc_url(BouncingBallsState))],
            ),
            QStepWalkthrough.Step(
                title="Les constantes, les réglages et dt",
                explanation=(
                    "La classe <code>BouncingBalls</code> hérite de "
                    "<code>Simulation[BouncingBallsState]</code>. Le code en montre un extrait : "
                    "ses deux constantes de classe, puis son constructeur et <code>dt</code>, en "
                    "entier. Les constantes sont le rayon des balles, <code>RADIUS</code>, 5 cm, "
                    "et la pesanteur, <code>GRAVITY</code>, 9,81 m/s². Leurs noms en majuscules "
                    "suivent la convention de Python pour les constantes (PEP 8), et l'annotation "
                    "<code>Final</code>, du module <code>typing</code>, les déclare constantes."
                    "<br><br>Le constructeur reçoit quatre arguments, chacun avec sa valeur par "
                    "défaut : le nombre de balles <code>count</code>, le pas de temps "
                    "<code>dt</code>, la graine du hasard <code>seed</code> et le côté de la "
                    "boîte <code>box_size</code>, 5 m. La boîte s'étend de 0 à "
                    "<code>box_size</code> sur les deux axes. Le constructeur fait trois "
                    "choses, dans l'ordre :"
                    "<ul>"
                    "<li>il vérifie ses arguments et lève <code>ValueError</code> s'ils sont "
                    "invalides ; la boîte, par exemple, doit être plus grande que le diamètre "
                    "d'une balle. Le commentaire en dit la raison : le constructeur s'exécute dans "
                    "le fil de l'interface, avant tout moteur ; une erreur y remonte à la ligne "
                    "fautive, au lieu de surgir plus tard dans le fil du moteur (notion 3.6). "
                    "L'expression <code>not dt &gt; 0.0</code> refuse aussi NaN, qu'aucune comparaison ne rend vraie ; dans le "
                    "message, <code>{dt!r}</code> écrit la valeur comme Python l'écrit (notion "
                    "1.1) ;</li>"
                    "<li>il range les <b>réglages de la simulation</b>, qui survivent à "
                    "<code>reset()</code> : le pas, la graine, le nombre de balles et le côté de "
                    "la boîte ;</li>"
                    "<li>il déclare l'<b>état</b>, deux tableaux vides de forme (0, 2), zéro rangée et deux colonnes "
                    "(<code>np.empty</code>), puis appelle <code>reset()</code>, qui les "
                    "remplit.</li>"
                    "</ul>"
                    "La propriété <code>dt</code> rend le pas rangé : il ne change plus pendant toute "
                    "l'exécution, comme le veut le contrat. Comme pour l'aiguille, "
                    "<code>@override</code> s'écrit sous <code>@property</code>."
                    "<br><br>Le côté de la boîte se compte en mètres, comme les positions. La vue "
                    "de la notion 2.2 dessine la boîte à la taille de la vue, quel que soit son "
                    "côté : dans une boîte deux fois plus grande, une balle parcourt deux fois "
                    "moins de pixels par seconde, et paraît plus lente."
                ),
                run=self._settingsOnly,
                codeSource=(Outline(BouncingBalls, members=["RADIUS", "GRAVITY", "__init__", "dt"],
                                    complete=["__init__", "dt"]),),
                references=[
                    ("BouncingBalls", edustem_doc_url(BouncingBalls)),
                    ("BouncingBalls.dt", edustem_doc_url(BouncingBalls, "dt")),
                ],
            ),
            QStepWalkthrough.Step(
                title="reset() : le même tirage à chaque fois",
                explanation=(
                    "La méthode <code>reset()</code> tire les positions et les vitesses initiales au hasard. "
                    "La fonction <code>np.random.default_rng(self.__seed)</code> crée un générateur neuf, "
                    "toujours de la même graine, <code>seed</code> : chaque <code>reset()</code> "
                    "refait le même tirage. Un "
                    "générateur créé une seule fois, dans le constructeur, aurait donné un autre "
                    "tirage à chaque <code>reset()</code>, et la règle du contrat aurait été "
                    "enfreinte."
                    "<br><br>La méthode <code>rng.uniform(low, high, size=(self.__count, 2))</code> rend un "
                    "tableau d'une rangée par balle et de deux colonnes, de nombres tirés entre "
                    "<code>low</code> et <code>high</code>. Ces deux bornes gardent les centres à un "
                    "rayon des parois : aucune balle ne commence à cheval sur l'une d'elles. Dans "
                    "la boîte de 5 m, <code>low</code> vaut 0,05 m et <code>high</code>, 4,95 m. Les "
                    "vitesses vont de −2 à 2 m/s sur chaque axe."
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
                    "temps, que ses commentaires numérotent."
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
                    "<code>edustem.pyside6.simulation.examples.bouncing_balls.bouncing_balls</code>, "
                    "crée <code>BouncingBalls(200)</code>, les autres arguments par défaut, puis lit "
                    "<code>mechanical_energy()</code> (étape « L'état figé ») sur l'état figé avant et "
                    "après 60 000 pas, soit 60 s simulées. L'énergie de départ vaut environ 5 317 J ; "
                    "avec cet ordre, l'énergie finale en reste à 0,1 % près."
                    "<br><br>Pour l'ordre inverse, copier le fichier de ce module, "
                    "<code>edustem/pyside6/simulation/examples/bouncing_balls/bouncing_balls.py</code>, "
                    "dans le dossier du script, sous le nom <code>explicit_balls.py</code>. Dans la "
                    "copie, échanger les deux premières instructions de <code>step()</code>, et "
                    "écrire en entier son seul import relatif : <code>from ...core.simulation_contract</code> "
                    "devient <code>from edustem.pyside6.simulation.core.simulation_contract</code>, car "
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
                title="frozen_state() : copier, jamais calculer",
                explanation=(
                    "La méthode <code>frozen_state()</code> rend un <code>BouncingBallsState</code> neuf, "
                    "l'état figé. Les "
                    "positions et les vitesses passent par <code>frozen_copy()</code> (notion "
                    "1.1) : des copies en lecture seule, que la simulation ne touchera plus. Le "
                    "rayon, le côté de la boîte et la pesanteur s'y ajoutent, pour que "
                    "l'état figé se suffise à lui-même : la vue le dessinera sans connaître la "
                    "simulation. Les commentaires le disent : <code>frozen_state()</code> copie, "
                    "sans jamais calculer, puis le moteur range l'état figé dans un instantané, "
                    "l'objet que la vue reçoit."
                ),
                run=self._frozenStateOnly,
                codeSource=(BouncingBalls.frozen_state,),
                references=[("BouncingBalls.frozen_state", edustem_doc_url(BouncingBalls, "frozen_state"))],
            ),
            QStepWalkthrough.Step(
                title="Un réglage qui recrée l'état : set_count()",
                explanation=(
                    "Le nombre de balles est un réglage de la simulation, comme "
                    "<code>set_rate()</code> pour l'aiguille (notion 1.1). La propriété "
                    "<code>count</code> de la simulation rend ce réglage, le nombre demandé ; les "
                    "tests la lisent. Celle de l'état figé, <code>BouncingBallsState.count</code> (étape "
                    "« L'état figé »), rend le nombre de rangées de ses tableaux : c'est elle que "
                    "lit l'interface, qui n'appelle jamais la simulation. "
                    "La méthode <code>set_count(count)</code> change le réglage en trois "
                    "temps : elle vérifie la valeur et lève <code>ValueError</code> si elle est "
                    "négative ; elle la range ; puis elle appelle elle-même "
                    "<code>self.reset()</code>. Un autre nombre de balles demande en effet "
                    "d'autres tableaux : l'état est recréé, par le même tirage."
                    "<br><br>Avec un moteur, l'interface n'appelle pas <code>set_count()</code> "
                    "elle-même : elle le confie au moteur par <code>modify(…, reset=True)</code> "
                    "(notion 1.2). Le moteur réinitialise alors aussi la simulation, et remet son "
                    "horloge à zéro : c'est pour l'horloge qu'on le demande. L'état est recréé deux "
                    "fois, par le même tirage : le résultat ne change pas, au prix d'un tirage de plus. La fenêtre de l'exemple le fait (notion 2.3), et la notion 3.3 en donne "
                    "le détail."
                ),
                run=self._setCountOnly,
                codeSource=(BouncingBalls.count, BouncingBalls.set_count),
                references=[("BouncingBalls.set_count", edustem_doc_url(BouncingBalls, "set_count"))],
            ),
            QStepWalkthrough.Step(
                title="check_simulation() : la simulation contre le contrat",
                explanation=(
                    "La fonction <code>check_simulation()</code>, de la notion 1.1, rend son "
                    "verdict sur les balles : la porte à passer avant tout moteur. Elle exerce la "
                    "simulation comme le ferait le moteur et rend la liste des règles enfreintes. "
                    "Pour les balles, la liste est vide : la simulation peut être "
                    "confiée au moteur. Les tests de l'exemple commencent par cet appel "
                    "(notion 3.2)."
                ),
                run=self.checkBalls,
                references=[("check_simulation", edustem_doc_url(Simulation, check_simulation))],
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
                    "<br><br>L'essai <code>repeat_initial_state()</code> lit la première balle, fait dix "
                    "pas, puis réinitialise : <code>before</code> et <code>after</code> sont "
                    "égaux, et <code>moved</code> en diffère. C'est la règle de "
                    "<code>reset()</code>, tenue grâce à la graine."
                    "<br><br><i>Pour l'exemple</i> : cinq balles, assez pour un tableau de "
                    "plusieurs rangées."
                ),
                run=self.repeatInitialState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Outline(Trials, members=["repeat_initial_state", "step_hundred_times",
                                                     "read_frozen_state", "change_ball_count"],
                                    complete=["repeat_initial_state"]),
                            self.repeatInitialState),
                references=[("BouncingBalls.reset", edustem_doc_url(BouncingBalls, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : cent pas de step()",
                explanation=(
                    "L'essai <code>step_hundred_times()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme le précédent, fait cent pas de 0,001 s, un dixième de "
                    "seconde simulée, et compare la première balle avant et après. Sa vitesse en "
                    "x ne change pas. Sa vitesse en y perd 0,981 m/s, soit 9,81 × 0,1, sans "
                    "rebond. Sa position en y descend de 1,37 m à 1,12 m, soit 0,25 m. La "
                    "balle partait déjà vers le bas, à −1,99 m/s : cette vitesse initiale compte "
                    "pour 0,20 m en 0,1 s. La pesanteur n'ajoute que ½ × 9,81 × 0,1², soit "
                    "0,05 m environ."
                ),
                run=self.stepHundredTimes,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.step_hundred_times, self.stepHundredTimes),
                references=[("BouncingBalls.step", edustem_doc_url(BouncingBalls, "step"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : ce que l'interface tire d'un état figé",
                explanation=(
                    "L'essai <code>read_frozen_state()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme les précédents, vérifie d'abord que le tableau des "
                    "positions est en lecture seule. Puis il lit ce que l'interface tirera de l'état "
                    "figé : ses dimensions (<code>shape</code>), le nombre de balles et l'énergie "
                    "mécanique, calculés à partir de l'état figé. Dans "
                    "l'interface, cet état figé arrive dans un instantané : on le lit par "
                    "<code>snapshot.state</code> (notion 1.2). "
                    "Le format <code>:.3f</code>, dans une f-string, écrit un nombre avec trois décimales."
                ),
                run=self.readFrozenState,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.read_frozen_state, self.readFrozenState),
                references=[("BouncingBalls.frozen_state", edustem_doc_url(BouncingBalls, "frozen_state"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : set_count() recrée l'état",
                explanation=(
                    "L'essai <code>change_ball_count()</code>, une méthode de "
                    "<code>BouncingBallsTrials</code> comme les précédents, passe de cinq balles à trois, puis tente un "
                    "nombre négatif. Deux <code>count</code> paraissent dans la lecture. Celui de "
                    "la simulation est le réglage. Celui de l'état figé se déduit de ses "
                    "tableaux : il dit combien de balles l'état figé contient vraiment. Après "
                    "<code>set_count()</code>, les deux coïncident ; ils ne diffèrent que pour un "
                    "état figé pris avant le dernier réglage. Le nombre "
                    "négatif lève <code>ValueError</code>, que l'essai attrape pour écrire son "
                    "message."
                ),
                run=self.changeBallCount,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(Trials.change_ball_count, self.changeBallCount),
                references=[("BouncingBalls.set_count", edustem_doc_url(BouncingBalls, "set_count"))],
            ),
        ]
