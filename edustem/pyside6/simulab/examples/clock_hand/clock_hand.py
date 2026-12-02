"""Les simulations de l'exemple : une aiguille des secondes, puis plusieurs, sans aucun code Qt.

Deux simulations implémentent le contrat
`~edustem.pyside6.simulab.core.simulation_contract.Simulation`.

- `ClockHand` est la plus petite simulation possible : son état tient en
  un seul nombre, l'angle de l'aiguille. Son état figé est
  `ClockHandState`.
- `MultiClockHand` fait tourner plusieurs aiguilles à la fois, décalées de
  15 secondes quand elles sont quatre. Son état est un tableau numpy :
  son état figé, `MultiClockHandState`, en garde une copie en lecture
  seule, faite par
  `~edustem.pyside6.simulab.core.simulation_contract.frozenCopy`.

Elles ne savent rien du moteur, du fil qui les exécute ni de la fenêtre
qui les affiche. Elles se testent donc sans Qt.

Dépendances locales : le contrat (`simulab/core/simulation_contract`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import override

import numpy as np

from ...core.simulation_contract import Simulation, frozenCopy


@dataclass(frozen=True)
class ClockHandState:
    r"""L'état figé de l'aiguille, que rend `ClockHand.frozenState`.

    Le moteur le livre à l'interface dans un instantané, un `Snapshot`.
    L'état figé est une classe de données figée : l'interface le lit dans
    son fil pendant que la simulation continue d'avancer dans le sien. Il
    ne stocke qu'un nombre, l'angle. La flèche qui dessine l'aiguille,
    `arrow`, se calcule à la lecture, à partir de cet angle.

    L'aiguille se dessine avec une seule flèche, celle de la plus proche
    de huit directions espacées de 45° :

    .. list-table::
       :header-rows: 1

       * - Angle
         - 0°
         - 45°
         - 90°
         - 135°
         - 180°
         - 225°
         - 270°
         - 315°
       * - Flèche
         - ↑
         - ↗
         - →
         - ↘
         - ↓
         - ↙
         - ←
         - ↖
    """

    angle: float
    """L'angle de l'aiguille, en degrés, dans le sens horaire depuis midi."""

    @property
    def arrow(self) -> str:
        """La flèche de l'aiguille, celle de la direction la plus proche de l'angle.

        Un angle à mi-chemin entre deux directions prend la suivante, dans
        le sens horaire : 22,5° donne ``↗``.
        """
        # The nearest of the eight directions, 45 degrees apart. floor(x + 0.5)
        # sends a tie to the next direction; round() would send it to the even one.
        direction = math.floor(self.angle / 45.0 + 0.5)
        return "↑↗→↘↓↙←↖"[direction % 8]


class ClockHand(Simulation[ClockHandState]):
    """Une aiguille des secondes : un angle qui avance à vitesse constante.

    Chaque pas avance l'angle de la vitesse multipliée par `dt`, modulo
    360°. Par défaut, l'aiguille fait un tour par minute de temps simulé :
    6° par seconde.

    .. rubric:: Le réglage et l'état

    La simulation garde deux sortes de valeurs. Le réglage, la vitesse,
    se change par `setRate` et survit à `reset`. L'état, l'angle,
    avance à chaque pas et revient à midi à chaque `reset`. L'interface
    n'appelle jamais `setRate` directement : elle passe par
    `QSimulationEngine.modify`, qui l'exécute dans le fil du moteur, entre
    deux tics.

    .. rubric:: Le contrat minimal

    L'aiguille ne déclare pas de paramètres : elle dérive de
    ``Simulation[ClockHandState]``, sans second type, et `parameters` rend
    ``None``. Elle ne redéfinit pas non plus `engineConfig` : sans autre
    réglage, le moteur l'avance d'un pas par tic, au plus vite.

    See Also:
        `ClockHandState`, `MultiClockHand`, `Simulation`.
    """

    def __init__(self) -> None:
        """Construit une aiguille à midi, qui fait un tour par minute."""
        # The setting: the speed, in degrees per simulated second. It survives a reset.
        self.__rate: float = 6.0
        # The state: the angle, in degrees. reset() sets it.
        self.__angle: float = 0.0
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread.

    @property
    @override
    def dt(self) -> float:
        # One step is a hundredth of a simulated second.
        return 0.01

    @override
    def reset(self) -> None:
        # The state goes back to noon; the setting stays.
        self.__angle = 0.0

    @override
    def step(self) -> None:
        self.__angle = (self.__angle + self.__rate * self.dt) % 360.0

    @override
    def frozenState(self) -> ClockHandState:
        # A float is immutable: the frozen dataclass alone makes the copy safe.
        return ClockHandState(self.__angle)

    # ====== settings ======
    # Called through QSimulationEngine.modify only, so in the engine thread, between two ticks.

    def setRate(self, degreesPerSecond: float) -> None:
        """Change la vitesse de l'aiguille, sans toucher à son angle.

        Une vitesse négative fait tourner l'aiguille dans le sens
        antihoraire.

        Args:
            degreesPerSecond: La nouvelle vitesse, en degrés par seconde
                simulée.

        Raises:
            ValueError: Si *degreesPerSecond* est infinie ou NaN. La
                vitesse précédente reste alors en vigueur.
        """
        if not math.isfinite(degreesPerSecond):
            raise ValueError(f"rate must be finite, got {degreesPerSecond!r}")
        self.__rate = degreesPerSecond


@dataclass(frozen=True)
class MultiClockHandState:
    """L'état figé de plusieurs aiguilles, que rend `MultiClockHand.frozenState`.

    Il porte un tableau numpy, les angles des aiguilles. ``frozen=True``
    empêche de remplacer le champ, mais pas d'écrire dans le tableau : la
    simulation y range donc une copie en lecture seule, faite par
    `~edustem.pyside6.simulab.core.simulation_contract.frozenCopy`.
    Les flèches qui dessinent les aiguilles, `arrows`, se calculent à la
    lecture.
    """

    angles: np.ndarray
    """Les angles des aiguilles en degrés, de forme (n,), copiés en lecture seule."""

    @property
    def arrows(self) -> str:
        """Les flèches des aiguilles, une par aiguille, séparées par une espace.

        Chaque flèche est celle de `ClockHandState.arrow` pour l'angle de
        son aiguille.
        """
        # A string is built one character at a time: a short loop over the n angles.
        return " ".join(ClockHandState(float(angle)).arrow for angle in self.angles)


class MultiClockHand(Simulation[MultiClockHandState]):
    """Des aiguilles des secondes, décalées d'un angle égal, qui tournent ensemble.

    À la réinitialisation, les *count* aiguilles se répartissent sur le
    cadran : quatre aiguilles sont décalées de 90°, soit 15 secondes.
    Chaque pas les avance toutes de la vitesse multipliée par `dt`, modulo
    360°, d'un seul calcul numpy et en place, dans le même tableau.

    .. rubric:: Le tableau de l'état et l'état figé

    Le tableau des angles change à chaque pas, en place. Un état figé
    qui le garderait tel quel changerait avec lui, pendant que
    l'interface le lit. `frozenState` y range donc une copie en lecture
    seule, faite par
    `~edustem.pyside6.simulab.core.simulation_contract.frozenCopy`.

    .. rubric:: Le réglage et l'état

    Comme pour `ClockHand`, la vitesse est un réglage, changé par
    `setRate`, qui survit à `reset`. Le nombre d'aiguilles est fixé à la
    construction. Comme elle, cette simulation ne déclare pas de
    paramètres et ne redéfinit pas `engineConfig`.

    See Also:
        `MultiClockHandState`, `ClockHand`, `Simulation`.
    """

    def __init__(self, count: int = 4) -> None:
        """Construit *count* aiguilles réparties, qui font un tour par minute.

        Args:
            count: Le nombre d'aiguilles, au moins une.

        Raises:
            ValueError: Si *count* est inférieur à 1.
        """
        if count < 1:
            raise ValueError(f"count must be at least 1, got {count!r}")
        self.__count: int = count
        # The setting: the speed, in degrees per simulated second. It survives a reset.
        self.__rate: float = 6.0
        # The state: the angles, in degrees, of shape (count,). reset() sets them.
        self.__angles: np.ndarray = np.zeros(count)
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread.

    @property
    @override
    def dt(self) -> float:
        # One step is a hundredth of a simulated second.
        return 0.01

    @override
    def reset(self) -> None:
        # Spread evenly over the dial: 0, 90, 180 and 270 degrees for four hands.
        self.__angles = np.arange(self.__count) * (360.0 / self.__count)

    @override
    def step(self) -> None:
        # Every hand at once, in place: the array of the state changes at each step.
        self.__angles += self.__rate * self.dt
        self.__angles %= 360.0

    @override
    def frozenState(self) -> MultiClockHandState:
        # The array changes in place at each step:
        # the frozen state keeps a read-only copy.
        return MultiClockHandState(frozenCopy(self.__angles))

    # ====== settings ======
    # Called through QSimulationEngine.modify only, so in the engine thread, between two ticks.

    def setRate(self, degreesPerSecond: float) -> None:
        """Change la vitesse de toutes les aiguilles, sans toucher à leurs angles.

        Args:
            degreesPerSecond: La nouvelle vitesse, en degrés par seconde
                simulée.

        Raises:
            ValueError: Si *degreesPerSecond* est infinie ou NaN. La
                vitesse précédente reste alors en vigueur.
        """
        if not math.isfinite(degreesPerSecond):
            raise ValueError(f"rate must be finite, got {degreesPerSecond!r}")
        self.__rate = degreesPerSecond
