"""La simulation de l'exemple : des voitures sur une route circulaire, sans aucun code Qt.

`Traffic` implémente le contrat
`~edustem.pyside6.simulab.core.simulation_contract.Simulation`. Elle
fait avancer les voitures pas à pas et rend, à la demande, son état
figé : `TrafficState`. Ses paramètres, ceux qui définissent l'expérience,
sont déclarés dans `TrafficParameters`. Elle ne sait rien du moteur, du fil
qui l'exécute ni de la fenêtre qui l'affiche. Elle se teste donc sans Qt.

Le modèle est celui de Nagel et Schreckenberg. La route est découpée en
cases, et chaque voiture applique à chaque pas quatre règles simples :
accélérer, freiner, ralentir parfois au hasard, avancer. Des bouchons
naissent alors sans aucune cause extérieure.

Dépendances locales : le contrat (`simulab/core/simulation_contract`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, Final, override

import numpy as np

from ...core.simulation_contract import (EngineConfig, Simulation, frozenCopy,
                                         periodForRate)


@dataclass(frozen=True)
class TrafficParameters:
    """Les paramètres du trafic, que rend `Traffic.parameters`.

    Une classe de données figée : un champ par grandeur qui définit
    l'expérience, chacun avec son défaut. ``TrafficParameters()`` donne
    donc les paramètres par défaut de `Traffic`. Un changement passe par
    une copie, ``dataclasses.replace(parameters, maxSpeed=3)``, et
    `__post_init__` refuse toute valeur hors de son domaine par
    `ValueError`.

    Le nombre de voitures, la longueur de l'anneau et la graine recréent
    l'état : leur champ porte la métadonnée ``reset``. La vitesse
    maximale et la probabilité de ralentir s'appliquent en direct, au pas
    suivant.
    """

    # The history stores the speeds as int8: SpeedLimit keeps them far within its range.
    SpeedLimit: ClassVar[int] = 9
    """La plus grande vitesse maximale permise, en cases par pas."""

    count: int = field(default=80, metadata={"reset": True})
    """Le nombre de voitures, de ``0`` à `roadLength`. Le changer recrée l'état."""
    roadLength: int = field(default=400, metadata={"reset": True})
    """Le nombre de cases de l'anneau, au moins ``1``. Le changer recrée l'état."""
    maxSpeed: int = 5
    """La vitesse maximale, en cases par pas, de ``1`` à `SpeedLimit`. En direct."""
    slowdown: float = 0.25
    """La probabilité qu'une voiture qui roule ralentisse à un pas, de ``0`` à ``1``.

    En direct : un changement s'applique au pas suivant.
    """
    seed: int = field(default=0, metadata={"reset": True})
    """La graine du générateur de la règle 3, positive ou nulle.

    La changer recrée l'état.
    """

    def __post_init__(self) -> None:
        # The domain of each field, and the link between count and roadLength.
        if self.roadLength < 1:
            raise ValueError(f"roadLength must be positive, got {self.roadLength}")
        if not 0 <= self.count <= self.roadLength:
            raise ValueError("count must be between 0 and roadLength "
                             f"({self.roadLength}), got {self.count}")
        if not 1 <= self.maxSpeed <= self.SpeedLimit:
            raise ValueError(f"maxSpeed must be between 1 and {self.SpeedLimit}, "
                             f"got {self.maxSpeed}")
        # Written this way, the test also rejects NaN,
        # for which every comparison is false.
        if not 0.0 <= self.slowdown <= 1.0:
            raise ValueError(f"slowdown must be between 0 and 1, got {self.slowdown!r}")
        # numpy refuses a negative seed.
        if self.seed < 0:
            raise ValueError(f"seed must be non-negative, got {self.seed}")


@dataclass(frozen=True)
class TrafficState:
    """L'état figé de la route, que rend `Traffic.frozenState`.

    Le moteur le livre à l'interface dans un instantané, un `Snapshot`.
    L'état figé est une classe de données figée, et ses tableaux sont des
    copies en lecture seule (`frozenCopy`). L'interface le lit dans son fil
    pendant que la simulation continue d'avancer dans le sien. Les
    positions se comptent en cases et les vitesses en cases par pas. Un pas
    dure une seconde, et une case mesure `cellLength` mètres.

    .. rubric:: L'historique circulaire

    `history` garde la vitesse de chaque case pour les derniers pas, un
    rang par pas. Le tableau s'écrit en rond : `head` désigne le rang du
    prochain pas, qui écrase le plus ancien quand l'historique est plein.
    `orderedHistory` remet les rangs dans l'ordre du temps.
    """

    positions: np.ndarray
    """Les cases des voitures, de forme (n,), entiers.

    La voiture ``i + 1`` (modulo n) est devant la voiture ``i``.
    """
    speeds: np.ndarray
    """Les vitesses des voitures, en cases par pas, de forme (n,), entiers."""
    history: np.ndarray
    """L'historique circulaire, de forme (``HistoryLength``, `roadLength`).

    Des ``int8`` : la vitesse de la voiture de chaque case, ``-1`` pour une
    case vide ; un rang par pas.
    """
    head: int
    """Le rang du prochain pas ; le plus ancien rang quand l'historique est plein."""
    filled: int
    """Le nombre de rangs déjà écrits, au plus ``HistoryLength``."""
    roadLength: int
    """Le nombre de cases de l'anneau."""
    maxSpeed: int
    """La vitesse maximale, en cases par pas."""
    cellLength: float
    """La longueur d'une case, en mètres."""

    @property
    def count(self) -> int:
        """Le nombre de voitures."""
        return len(self.positions)

    def orderedHistory(self) -> np.ndarray:
        """Rend les rangs écrits, du plus ancien au plus récent.

        Le résultat est une copie de forme (`filled`, `roadLength`), de
        type ``int8``. Le calcul se fait dans le fil de l'interface, à partir
        de l'état figé : la simulation n'est jamais appelée.

        Returns:
            Les rangs de l'historique dans l'ordre du temps.
        """
        # The rows head - filled, ..., head - 1, modulo the length: the oldest first.
        rows = np.arange(self.head - self.filled, self.head) % len(self.history)
        return self.history[rows]

    def meanSpeed(self) -> float:
        """Rend la vitesse moyenne, en mètres par seconde ; ``0.0`` sans voiture."""
        if self.count == 0:
            return 0.0
        # A step lasts one second: one cell per step is cellLength metres per second.
        return float(self.speeds.mean()) * self.cellLength

    def stoppedCount(self) -> int:
        """Rend le nombre de voitures arrêtées."""
        return int((self.speeds == 0).sum())


class Traffic(Simulation[TrafficState, TrafficParameters]):
    """Des voitures sur un anneau, selon le modèle de Nagel et Schreckenberg.

    La route est un anneau de ``roadLength`` cases. Une case contient au
    plus une voiture. Chaque pas dure une seconde : à la vitesse ``×1`` du
    moteur, la simulation suit la montre. À chaque pas, toutes les voitures
    appliquent les mêmes règles en même temps :

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Règle
         - Effet
       * - 1. Accélérer
         - La vitesse augmente d'une case par pas, jusqu'à ``maxSpeed``.
       * - 2. Freiner
         - La vitesse ne dépasse pas le nombre de cases libres devant :
           aucune voiture ne touche celle qui la précède.
       * - 3. Ralentir au hasard
         - Avec la probabilité ``slowdown``, une voiture qui roule perd une
           case par pas.
       * - 4. Avancer
         - La voiture avance de sa vitesse, modulo la longueur de
           l'anneau.

    Le calcul est vectorisé avec numpy : un pas traite toutes les voitures
    d'un coup, sans boucle Python. Personne ne dépasse, et l'ordre de la
    file se garde.

    .. rubric:: Les paramètres

    Les paramètres sont déclarés dans `TrafficParameters`. Le constructeur
    les reçoit, ``Traffic(TrafficParameters(count=40))``, et la simulation
    les relit par `parameters` dans `reset`, `step`, `frozenState` et
    `nextSpeeds`. Elle n'en garde aucune copie : seul le moteur les change,
    entre deux tics, par `QSimulationEngine.setParameters` ou
    `QSimulationEngine.changeParameters`. Un changement de ``maxSpeed`` ou
    de ``slowdown`` agit dès le pas suivant, sans réinitialiser. Un
    changement de ``count``, de ``roadLength`` ou de ``seed`` recrée l'état :
    le moteur réinitialise alors la simulation, horloge comprise.

    Un pas dure une seconde : `engineConfig` propose au moteur un tic de
    60 Hz, pour que la simulation suive l'horloge à la vitesse ``×1``.

    .. rubric:: Le hasard

    La règle 3 tire un nombre au hasard par voiture et par pas. Le
    générateur a une graine fixe, et `reset` le recrée. La même trajectoire
    se rejoue donc après chaque réinitialisation. Un générateur créé une
    seule fois, dans le constructeur, continuerait sa suite : la
    trajectoire changerait à chaque réinitialisation.

    .. rubric:: L'historique

    Chaque pas écrit un rang dans un historique de ``HistoryLength``
    rangs : la vitesse de la voiture de chaque case. L'historique est un
    tableau numpy écrit en rond, jamais une liste. Un pas écrit un seul
    rang, sans rien copier ni décaler. L'état figé copie le tableau entier
    par `frozenCopy`, et `TrafficState.orderedHistory` le remet dans
    l'ordre du temps, dans le fil de l'interface.

    .. rubric:: Étendre la simulation

    Les règles 1 à 3 sont dans `nextSpeeds`, une méthode publique qui
    reçoit des tableaux et rend un tableau. Une sous-classe la redéfinit
    pour changer le comportement des conducteurs. Elle se teste aussi
    seule, sans hasard.

    See Also:
        `TrafficParameters`, `TrafficState`, `Simulation`.
    """

    CellLength: Final[float] = 7.5
    """La longueur d'une case, en mètres."""
    HistoryLength: Final[int] = 300
    """Le nombre de rangs de l'historique, un par pas."""

    def __init__(self, parameters: TrafficParameters = TrafficParameters()) -> None:
        """Construit un anneau de voitures selon ses *parameters*.

        Args:
            parameters: Les paramètres de la simulation ; par défaut,
                ``TrafficParameters()``.
        """
        super().__init__(parameters)
        # The state: reset() fills it.
        self.__rng: np.random.Generator = np.random.default_rng(parameters.seed)
        self.__positions: np.ndarray = np.empty(0, dtype=np.int64)
        self.__speeds: np.ndarray = np.empty(0, dtype=np.int64)
        self.__history: np.ndarray = np.empty((0, 0), dtype=np.int8)
        self.__head: int = 0
        self.__filled: int = 0
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread,
    # and the configuration it reads once, in its constructor.

    @property
    @override
    def dt(self) -> float:
        # One step: one second of traffic.
        return 1.0

    @override
    def engineConfig(self) -> EngineConfig:
        """Propose un tic de 60 Hz : à la vitesse ``×1``, le trafic suit l'horloge."""
        # One step lasts one second: a paced tick follows the clock at ×1.
        return EngineConfig(tickPeriod=periodForRate(60.0))

    @override
    def reset(self) -> None:
        p = self.parameters()
        # A new generator with the same seed: without it,
        # each reset would replay another trajectory.
        self.__rng = np.random.default_rng(p.seed)
        # The cars start evenly spaced and stopped: chance only acts in step().
        self.__positions = np.arange(p.count) * p.roadLength // max(p.count, 1)
        self.__speeds = np.zeros(p.count, dtype=np.int64)
        # An empty history, -1 in every cell, then the first row: the initial state.
        self.__history = np.full((self.HistoryLength, p.roadLength), -1, dtype=np.int8)
        self.__head = 0
        self.__filled = 0
        self.__record()

    @override
    def step(self) -> None:
        # Read at each step: a new slowdown or maxSpeed applies at the next one.
        p = self.parameters()
        # 0. The free cells in front of each car. np.roll(positions, -1)[i] is
        #    the position of car i + 1, the car in front; the modulo closes the
        #    ring, so the last car sees the first one.
        gaps = (np.roll(self.__positions, -1) - self.__positions - 1) % p.roadLength

        # 1 to 3. The new speeds.
        # One random draw per car decides who slows down at random.
        # As many draws as cars: len(), not p.count, which changes only with a reset.
        dawdle = self.__rng.random(len(self.__positions)) < p.slowdown
        self.__speeds = self.nextSpeeds(self.__speeds, gaps, dawdle)

        # 4. Every car moves by its speed, around the ring.
        self.__positions = (self.__positions + self.__speeds) % p.roadLength
        self.__record()

    @override
    def frozenState(self) -> TrafficState:
        # The frozen state copies, it never computes: the GUI thread derives
        # what it needs from the copy.
        p = self.parameters()
        return TrafficState(frozenCopy(self.__positions), frozenCopy(self.__speeds),
                            frozenCopy(self.__history), self.__head, self.__filled,
                            p.roadLength, p.maxSpeed, self.CellLength)

    # ====== rules ======

    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        """Rend les vitesses du pas suivant, par les règles 1 à 3.

        Les trois tableaux ont la forme (n,) : les vitesses actuelles et les
        cases libres devant chaque voiture, entiers, puis un booléen par
        voiture, vrai si elle ralentit au hasard. Les arguments ne sont pas
        modifiés. La vitesse maximale est celle des paramètres en vigueur.
        Une sous-classe peut redéfinir cette méthode pour changer les
        règles ; `step` s'en sert à chaque pas.

        Args:
            speeds: Les vitesses actuelles, en cases par pas.
            gaps: Le nombre de cases libres devant chaque voiture.
            dawdle: Vrai pour chaque voiture qui ralentit au hasard.

        Returns:
            Les vitesses du pas suivant, dans un tableau neuf de forme (n,).
        """
        # 1. Accelerate, up to the maximum speed. speeds + 1 is a new array:
        #    the argument stays as it was.
        speeds = np.minimum(speeds + 1, self.parameters().maxSpeed)
        # 2. Brake: never more cells than the free ones,
        #    so no car reaches the one in front.
        speeds = np.minimum(speeds, gaps)
        # 3. Slow down at random, by indexing with a boolean mask;
        #    a stopped car stays stopped.
        slowed = dawdle & (speeds > 0)
        speeds[slowed] -= 1
        return speeds

    # ====== private ======

    def __record(self) -> None:
        # The history is written in a circle: one row per step,
        # no copy and no shift of the older rows.
        row = self.__history[self.__head]
        row[:] = -1
        # Fancy indexing writes the speed of each car into the cell it occupies.
        row[self.__positions] = self.__speeds
        self.__head = (self.__head + 1) % self.HistoryLength
        self.__filled = min(self.__filled + 1, self.HistoryLength)

