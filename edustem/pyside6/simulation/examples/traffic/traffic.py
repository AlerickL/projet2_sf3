"""La simulation de l'exemple : des voitures sur une route circulaire, sans aucun code Qt.

`Traffic` implémente le contrat
`~edustem.pyside6.simulation.core.simulation_contract.Simulation`. Elle
fait avancer les voitures pas à pas et rend, à la demande, son état
figé : `TrafficState`. Elle ne sait rien du moteur, du fil qui l'exécute ni
de la fenêtre qui l'affiche. Elle se teste donc sans Qt.

Le modèle est celui de Nagel et Schreckenberg. La route est découpée en
cases, et chaque voiture applique à chaque pas quatre règles simples :
accélérer, freiner, ralentir parfois au hasard, avancer. Des bouchons
naissent alors sans aucune cause extérieure.

Dépendances locales : le contrat (`simulation/core/simulation_contract`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

import numpy as np

from ...core.simulation_contract import Simulation, frozen_copy


@dataclass(frozen=True)
class TrafficState:
    """L'état figé de la route, que rend `Traffic.frozen_state`.

    Le moteur le livre à l'interface dans un instantané, un `Snapshot`.
    L'état figé est une classe de données figée, et ses tableaux sont des
    copies en lecture seule (`frozen_copy`). L'interface le lit dans son fil
    pendant que la simulation continue d'avancer dans le sien. Les
    positions se comptent en cases et les vitesses en cases par pas. Un pas
    dure une seconde, et une case mesure `cell_length` mètres.

    .. rubric:: L'historique circulaire

    `history` garde la vitesse de chaque case pour les derniers pas, un
    rang par pas. Le tableau s'écrit en rond : `head` désigne le rang du
    prochain pas, qui écrase le plus ancien quand l'historique est plein.
    `ordered_history` remet les rangs dans l'ordre du temps.
    """

    positions: np.ndarray
    """Les cases des voitures, de forme (n,), entiers.

    La voiture ``i + 1`` (modulo n) est devant la voiture ``i``.
    """
    speeds: np.ndarray
    """Les vitesses des voitures, en cases par pas, de forme (n,), entiers."""
    history: np.ndarray
    """L'historique circulaire, de forme (``HISTORY_LENGTH``, `road_length`).

    Des ``int8`` : la vitesse de la voiture de chaque case, ``-1`` pour une
    case vide ; un rang par pas.
    """
    head: int
    """Le rang du prochain pas ; le plus ancien rang quand l'historique est plein."""
    filled: int
    """Le nombre de rangs déjà écrits, au plus ``HISTORY_LENGTH``."""
    road_length: int
    """Le nombre de cases de l'anneau."""
    max_speed: int
    """La vitesse maximale, en cases par pas."""
    cell_length: float
    """La longueur d'une case, en mètres."""

    @property
    def count(self) -> int:
        """Le nombre de voitures."""
        return len(self.positions)

    def ordered_history(self) -> np.ndarray:
        """Rend les rangs écrits, du plus ancien au plus récent.

        Le résultat est une copie de forme (`filled`, `road_length`), de
        type ``int8``. Le calcul se fait dans le fil de l'interface, à partir
        de l'état figé : la simulation n'est jamais appelée.

        Returns:
            Les rangs de l'historique dans l'ordre du temps.
        """
        # The rows head - filled, ..., head - 1, modulo the length: the oldest first.
        rows = np.arange(self.head - self.filled, self.head) % len(self.history)
        return self.history[rows]

    def mean_speed(self) -> float:
        """Rend la vitesse moyenne, en mètres par seconde ; ``0.0`` sans voiture."""
        if self.count == 0:
            return 0.0
        # A step lasts one second: one cell per step is cell_length metres per second.
        return float(self.speeds.mean()) * self.cell_length

    def stopped_count(self) -> int:
        """Rend le nombre de voitures arrêtées."""
        return int((self.speeds == 0).sum())


class Traffic(Simulation[TrafficState]):
    """Des voitures sur un anneau, selon le modèle de Nagel et Schreckenberg.

    La route est un anneau de `road_length` cases. Une case contient au
    plus une voiture. Chaque pas dure une seconde : à la vitesse ``×1`` du
    moteur, la simulation suit la montre. À chaque pas, toutes les voitures
    appliquent les mêmes règles en même temps :

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Règle
         - Effet
       * - 1. Accélérer
         - La vitesse augmente d'une case par pas, jusqu'à `max_speed`.
       * - 2. Freiner
         - La vitesse ne dépasse pas le nombre de cases libres devant :
           aucune voiture ne touche celle qui la précède.
       * - 3. Ralentir au hasard
         - Avec la probabilité `slowdown`, une voiture qui roule perd une
           case par pas.
       * - 4. Avancer
         - La voiture avance de sa vitesse, modulo la longueur de
           l'anneau.

    Le calcul est vectorisé avec numpy : un pas traite toutes les voitures
    d'un coup, sans boucle Python. Personne ne dépasse, et l'ordre de la
    file se garde.

    .. rubric:: Le hasard

    La règle 3 tire un nombre au hasard par voiture et par pas. Le
    générateur a une graine fixe, et `reset` le recrée. La même trajectoire
    se rejoue donc après chaque réinitialisation. Un générateur créé une
    seule fois, dans le constructeur, continuerait sa suite : la
    trajectoire changerait à chaque réinitialisation.

    .. rubric:: L'historique

    Chaque pas écrit un rang dans un historique de ``HISTORY_LENGTH``
    rangs : la vitesse de la voiture de chaque case. L'historique est un
    tableau numpy écrit en rond, jamais une liste. Un pas écrit un seul
    rang, sans rien copier ni décaler. L'état figé copie le tableau entier
    par `frozen_copy`, et `TrafficState.ordered_history` le remet dans
    l'ordre du temps, dans le fil de l'interface.

    .. rubric:: Modifier la simulation

    L'interface n'appelle jamais ces réglages directement : elle passe par
    `QSimulationEngine.modify`, qui les exécute dans le fil du moteur,
    entre deux tics. `set_max_speed` et `set_slowdown` agissent dès le pas
    suivant, sans réinitialiser. `set_count` recrée l'état : l'interface
    demande aussi la réinitialisation, dans la même commande
    (``reset=True``), pour que l'horloge du moteur reparte de zéro avec lui. Chaque réglage refuse une valeur invalide
    par `ValueError`. L'interface valide la valeur avant de l'envoyer : une
    exception levée dans le fil du moteur le ferait passer en erreur.

    .. rubric:: Étendre la simulation

    Les règles 1 à 3 sont dans `next_speeds`, une méthode publique qui
    reçoit des tableaux et rend un tableau. Une sous-classe la redéfinit
    pour changer le comportement des conducteurs. Elle se teste aussi
    seule, sans hasard.

    See Also:
        `TrafficState`, `Simulation`.
    """

    CELL_LENGTH: Final[float] = 7.5
    """La longueur d'une case, en mètres."""
    HISTORY_LENGTH: Final[int] = 300
    """Le nombre de rangs de l'historique, un par pas."""
    # The history stores the speeds as int8: SPEED_LIMIT keeps them far within its range.
    SPEED_LIMIT: Final[int] = 9
    """La plus grande vitesse maximale permise, en cases par pas."""

    def __init__(self, count: int = 80, road_length: int = 400, max_speed: int = 5, slowdown: float = 0.25,
                 seed: int = 0) -> None:
        """Construit un anneau de *road_length* cases et *count* voitures.

        Args:
            count: Le nombre de voitures, de ``0`` à *road_length*.
            road_length: Le nombre de cases de l'anneau, strictement positif.
            max_speed: La vitesse maximale, en cases par pas, de ``1`` à
                `SPEED_LIMIT`.
            slowdown: La probabilité qu'une voiture ralentisse à un pas, de
                ``0`` à ``1``.
            seed: La graine du générateur de la règle 3.

        Raises:
            ValueError: Si un argument sort de son intervalle.
        """
        # The arguments are checked here, in the caller's thread,
        # where an error is easy to trace.
        if road_length < 1:
            raise ValueError(f"road_length must be positive, got {road_length}")
        if not 0 <= count <= road_length:
            raise ValueError("count must be between 0 and road_length "
                             f"({road_length}), got {count}")
        if not 1 <= max_speed <= self.SPEED_LIMIT:
            raise ValueError(f"max_speed must be between 1 and {self.SPEED_LIMIT}, "
                             f"got {max_speed}")
        # Written this way, the test also rejects NaN,
        # for which every comparison is false.
        if not 0.0 <= slowdown <= 1.0:
            raise ValueError(f"slowdown must be between 0 and 1, got {slowdown!r}")

        # The settings: they survive a reset.
        self.__road_length: int = road_length
        self.__count: int = count
        self.__max_speed: int = max_speed
        self.__slowdown: float = slowdown
        self.__seed: int = seed

        # The state: reset() fills it.
        self.__rng: np.random.Generator = np.random.default_rng(seed)
        self.__positions: np.ndarray = np.empty(0, dtype=np.int64)
        self.__speeds: np.ndarray = np.empty(0, dtype=np.int64)
        self.__history: np.ndarray = np.empty((0, 0), dtype=np.int8)
        self.__head: int = 0
        self.__filled: int = 0
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread.

    @property
    @override
    def dt(self) -> float:
        # One step: one second of traffic.
        return 1.0

    @override
    def reset(self) -> None:
        # A new generator with the same seed: without it,
        # each reset would replay another trajectory.
        self.__rng = np.random.default_rng(self.__seed)
        # The cars start evenly spaced and stopped: chance only acts in step().
        self.__positions = (np.arange(self.__count) * self.__road_length
                            // max(self.__count, 1))
        self.__speeds = np.zeros(self.__count, dtype=np.int64)
        # An empty history, -1 in every cell, then the first row: the initial state.
        self.__history = np.full((self.HISTORY_LENGTH, self.__road_length), -1,
                                 dtype=np.int8)
        self.__head = 0
        self.__filled = 0
        self.__record()

    @override
    def step(self) -> None:
        # 0. The free cells in front of each car. np.roll(positions, -1)[i] is
        #    the position of car i + 1, the car in front; the modulo closes the
        #    ring, so the last car sees the first one.
        gaps = ((np.roll(self.__positions, -1) - self.__positions - 1)
                % self.__road_length)

        # 1 to 3. The new speeds.
        # One random draw per car decides who slows down at random.
        dawdle = self.__rng.random(self.__count) < self.__slowdown
        self.__speeds = self.next_speeds(self.__speeds, gaps, dawdle)

        # 4. Every car moves by its speed, around the ring.
        self.__positions = (self.__positions + self.__speeds) % self.__road_length
        self.__record()

    @override
    def frozen_state(self) -> TrafficState:
        # The frozen state copies, it never computes: the GUI thread derives
        # what it needs from the copy.
        return TrafficState(frozen_copy(self.__positions), frozen_copy(self.__speeds),
                            frozen_copy(self.__history), self.__head, self.__filled,
                            self.__road_length, self.__max_speed, self.CELL_LENGTH)

    # ====== rules ======

    def next_speeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        """Rend les vitesses du pas suivant, par les règles 1 à 3.

        Les trois tableaux ont la forme (n,) : les vitesses actuelles et les
        cases libres devant chaque voiture, entiers, puis un booléen par
        voiture, vrai si elle ralentit au hasard. Les arguments ne sont pas
        modifiés. Une sous-classe peut redéfinir cette méthode pour changer
        les règles ; `step` s'en sert à chaque pas.

        Args:
            speeds: Les vitesses actuelles, en cases par pas.
            gaps: Le nombre de cases libres devant chaque voiture.
            dawdle: Vrai pour chaque voiture qui ralentit au hasard.

        Returns:
            Les vitesses du pas suivant, dans un tableau neuf de forme (n,).
        """
        # 1. Accelerate, up to the maximum speed. speeds + 1 is a new array:
        #    the argument stays as it was.
        speeds = np.minimum(speeds + 1, self.__max_speed)
        # 2. Brake: never more cells than the free ones,
        #    so no car reaches the one in front.
        speeds = np.minimum(speeds, gaps)
        # 3. Slow down at random, by indexing with a boolean mask;
        #    a stopped car stays stopped.
        slowed = dawdle & (speeds > 0)
        speeds[slowed] -= 1
        return speeds

    # ====== settings ======
    # Called through QSimulationEngine.modify only, so in the engine thread, between two steps.

    @property
    def count(self) -> int:
        """Le nombre de voitures."""
        return self.__count

    @property
    def road_length(self) -> int:
        """Le nombre de cases de l'anneau."""
        return self.__road_length

    @property
    def max_speed(self) -> int:
        """La vitesse maximale, en cases par pas."""
        return self.__max_speed

    @property
    def slowdown(self) -> float:
        """La probabilité qu'une voiture ralentisse à un pas."""
        return self.__slowdown

    def set_max_speed(self, max_speed: int) -> None:
        """Change la vitesse maximale ; effet au pas suivant.

        L'état n'est pas recréé : une voiture plus rapide que la nouvelle
        limite y revient au pas suivant.

        Args:
            max_speed: La nouvelle vitesse maximale, en cases par pas, de
                ``1`` à `SPEED_LIMIT`.

        Raises:
            ValueError: Si *max_speed* sort de cet intervalle.
        """
        if not 1 <= max_speed <= self.SPEED_LIMIT:
            raise ValueError(f"max_speed must be between 1 and {self.SPEED_LIMIT}, "
                             f"got {max_speed}")
        self.__max_speed = max_speed

    def set_slowdown(self, slowdown: float) -> None:
        """Change la probabilité de ralentir ; effet au pas suivant.

        Args:
            slowdown: La nouvelle probabilité, de ``0`` à ``1``.

        Raises:
            ValueError: Si *slowdown* sort de cet intervalle, ou vaut NaN.
        """
        if not 0.0 <= slowdown <= 1.0:
            raise ValueError(f"slowdown must be between 0 and 1, got {slowdown!r}")
        self.__slowdown = slowdown

    def set_count(self, count: int) -> None:
        """Change le nombre de voitures et recrée l'état initial.

        Args:
            count: Le nouveau nombre de voitures, de ``0`` à `road_length`.

        Raises:
            ValueError: Si *count* sort de cet intervalle.
        """
        if not 0 <= count <= self.__road_length:
            raise ValueError("count must be between 0 and road_length "
                             f"({self.__road_length}), got {count}")
        self.__count = count
        self.reset()

    # ====== private ======

    def __record(self) -> None:
        # The history is written in a circle: one row per step,
        # no copy and no shift of the older rows.
        row = self.__history[self.__head]
        row[:] = -1
        # Fancy indexing writes the speed of each car into the cell it occupies.
        row[self.__positions] = self.__speeds
        self.__head = (self.__head + 1) % self.HISTORY_LENGTH
        self.__filled = min(self.__filled + 1, self.HISTORY_LENGTH)
