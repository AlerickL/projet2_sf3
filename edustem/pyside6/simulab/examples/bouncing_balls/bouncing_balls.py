"""La simulation de l'exemple : des balles qui rebondissent dans une boîte, sans aucun code Qt.

`BouncingBalls` implémente le contrat
`~edustem.pyside6.simulab.core.simulation_contract.Simulation`. Elle
fait avancer l'état pas à pas et rend, à la demande, un état figé :
`BouncingBallsState`. Ses paramètres, ceux qui définissent l'expérience,
sont déclarés dans `BouncingBallsParameters`. Elle ne sait rien du moteur,
du fil qui l'exécute ni de la fenêtre qui l'affiche. Elle se teste donc
sans Qt.

La physique reste simple. Les balles sont indépendantes : elles tombent
sous la pesanteur et rebondissent sans perte sur les parois, mais ne se
touchent pas entre elles.

Dépendances locales : le contrat (`simulab/core/simulation_contract`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import ClassVar, Final, override

import numpy as np

from ...core.simulation_contract import (EngineConfig, Simulation, frozenCopy,
                                         periodForRate)


@dataclass(frozen=True)
class BouncingBallsParameters:
    """Les paramètres des balles, que rend `BouncingBalls.parameters`. Unités du SI.

    Une classe de données figée : un champ par grandeur qui définit
    l'expérience, chacun avec son défaut. ``BouncingBallsParameters()``
    donne donc les paramètres par défaut de `BouncingBalls`. Un changement
    passe par une copie, ``dataclasses.replace(parameters, count=200)``, et
    `__post_init__` refuse toute valeur hors de son domaine par
    `ValueError`.

    Le nombre de balles, la graine et la boîte recréent l'état : leur champ
    porte la métadonnée ``reset``. Le pas de temps s'applique en direct, au
    pas suivant.
    """

    BallRadius: ClassVar[float] = 0.05
    """Le rayon de chaque balle, en mètres : la borne du côté de la boîte."""
    MaxCount: ClassVar[int] = 5000
    """Le plus grand nombre de balles, celui que permet le réglage du panneau."""
    MinTimeStep: ClassVar[float] = 0.0001
    """Le plus petit pas de temps, en secondes : 0,1 ms."""
    MaxTimeStep: ClassVar[float] = 0.01
    """Le plus grand pas de temps, en secondes : 10 ms."""

    count: int = field(default=50, metadata={"reset": True})
    """Le nombre de balles, de ``0`` à `MaxCount`. Le changer recrée l'état."""
    dt: float = 0.001
    """Le pas de temps simulé, en secondes, de `MinTimeStep` à `MaxTimeStep`.

    En direct : un changement s'applique au pas suivant.
    """
    seed: int = field(default=0, metadata={"reset": True})
    """La graine du tirage des positions et des vitesses initiales, positive ou nulle.

    La changer recrée l'état.
    """
    boxSize: float = field(default=5.0, metadata={"reset": True})
    """Le côté de la boîte carrée, en mètres, plus grand que le diamètre d'une balle.

    Le changer recrée l'état.
    """

    def __post_init__(self) -> None:
        # The domain of each field. "not x > 0.0" rejects NaN too: every comparison
        # with NaN is False, so "x <= 0.0" would let it through.
        if self.count < 0:
            raise ValueError(f"count must be non-negative, got {self.count}")
        if self.count > self.MaxCount:
            raise ValueError(f"count must be at most {self.MaxCount}, got {self.count}")
        # A step too small asks for more steps than a tick can compute: the
        # simulation lags. A step too large lets a fast ball go far past a wall
        # in one step, and the bounce loses its accuracy.
        if not self.MinTimeStep <= self.dt <= self.MaxTimeStep:
            raise ValueError(f"dt must be between {self.MinTimeStep} and "
                             f"{self.MaxTimeStep} s, got {self.dt!r}")
        # numpy refuses a negative seed.
        if self.seed < 0:
            raise ValueError(f"seed must be non-negative, got {self.seed}")
        if not (self.boxSize > 2.0 * self.BallRadius and math.isfinite(self.boxSize)):
            raise ValueError("boxSize must exceed the diameter of a ball and be "
                             f"finite, got {self.boxSize!r}")


@dataclass(frozen=True)
class BouncingBallsState:
    """L'état figé des balles, que rend `BouncingBalls.frozenState`.

    Le moteur ne livre pas cet objet seul. Il l'emballe dans un instantané,
    un `Snapshot`, avec le temps simulé et le nombre de pas : la vue le lit
    dans ``snapshot.state``.

    L'état figé est une classe de données figée, et ses tableaux sont des
    copies en lecture seule (`frozenCopy`). L'interface le lit dans son fil
    pendant que la simulation continue d'avancer dans le sien. Les unités
    sont le mètre et la seconde. Pour l'énergie, chaque balle a une masse
    d'un kilogramme.
    """

    positions: np.ndarray
    """Les centres des balles, de forme (n, 2), en lecture seule."""
    velocities: np.ndarray
    """Les vitesses des balles, de forme (n, 2), en lecture seule."""
    radius: float
    """Le rayon commun des balles."""
    boxSize: float
    """Le côté de la boîte carrée, dont le coin inférieur gauche est l'origine."""
    gravity: float
    """L'accélération de la pesanteur, vers le bas, en mètres par seconde carrée."""

    @property
    def count(self) -> int:
        """Le nombre de balles."""
        return len(self.positions)

    def mechanicalEnergy(self) -> float:
        """Rend l'énergie mécanique totale, cinétique et potentielle, en joules.

        Chaque balle a une masse d'un kilogramme. L'énergie potentielle est
        nulle au fond de la boîte. Sans frottement, cette énergie devrait
        rester constante. Elle dérive pourtant un peu : la méthode d'Euler
        de `BouncingBalls` avance par pas finis, et sa dérive mesure
        l'erreur de ce calcul pas à pas. La fenêtre appelle cette méthode
        dans le fil de l'interface, sur l'état figé : la simulation n'est
        jamais appelée.
        """
        kinetic = 0.5 * float((self.velocities ** 2).sum())
        potential = self.gravity * float(self.positions[:, 1].sum())
        return kinetic + potential


class BouncingBalls(Simulation[BouncingBallsState, BouncingBallsParameters]):
    """Des balles indépendantes, sous la pesanteur, qui rebondissent dans une boîte.

    Le contrat `Simulation` impose quatre membres, que le moteur appelle
    toujours dans son propre fil : ``dt``, le pas de temps ; ``reset``,
    le retour à l'état initial ; ``step``, un pas de calcul ; ``frozenState``,
    la copie figée de l'état. Le reste de la classe est propre à l'exemple.

    Chaque pas applique la méthode d'Euler semi-implicite : la vitesse
    change d'abord, puis la position avance avec la nouvelle vitesse. Le
    calcul est vectorisé avec numpy : un pas traite toutes les balles d'un
    coup, sans boucle Python.

    Pourquoi cet ordre ? En vol, chaque pas fait perdre à une balle
    ½ g² dt² d'énergie. L'ordre inverse, la méthode d'Euler explicite, lui
    en fait gagner autant. Au rebond sur le fond, la symétrie remonte le
    centre de deux fois son dépassement : la balle regagne, en moyenne, ce
    qu'elle a perdu pendant son vol. Avec cet ordre, les deux effets se
    compensent et l'énergie reste presque constante. Avec l'ordre inverse,
    ils s'additionnent. Mesuré sur 200 balles, avec le pas de 1 ms, pendant
    60 s simulées : l'énergie varie de moins de 0,1 % dans le premier cas,
    et croît d'environ 22 % dans le second.

    Les positions et les vitesses initiales sont tirées au hasard, avec une
    graine fixe. `reset` refait donc toujours le même tirage.

    La boîte est un carré de côté ``boxSize``, 5 m par défaut, et chaque
    balle a un rayon de 5 cm (`Radius`). Une boîte plus grande donne plus
    d'espace aux mêmes vitesses : à l'écran, les balles paraissent plus
    lentes.

    .. rubric:: Les rebonds

    Une balle touche une paroi quand son centre passe à moins d'un rayon
    de celle-ci. Le centre ne doit donc pas franchir une ligne tracée à un
    rayon de chaque paroi. Un centre qui l'a franchie pendant le pas est
    ramené à l'intérieur, par symétrie par rapport à cette ligne, et la
    vitesse de la balle s'inverse dans cette direction. Le test se fait sur tout le tableau,
    jamais avec un ``if`` par balle : une comparaison comme
    ``positions < low`` rend un masque booléen de même forme, et
    l'indexation par ce masque, ``positions[below]``, ne lit ou n'écrit que
    les coordonnées qui ont traversé.

    .. rubric:: Les paramètres

    Les paramètres sont déclarés dans `BouncingBallsParameters`. Le
    constructeur les reçoit, ``BouncingBalls(BouncingBallsParameters(count=200))``,
    et la simulation les relit par `parameters` dans `dt`, `reset`, `step`
    et `frozenState`. Elle n'en garde aucune copie : seul le moteur les
    change, entre deux tics, par `QSimulationEngine.setParameters` ou
    `QSimulationEngine.changeParameters`. Un changement de ``count``, de
    ``seed`` ou de ``boxSize`` recrée l'état : le moteur réinitialise alors
    la simulation, horloge comprise. Un changement de ``dt`` s'applique au
    pas suivant.

    `engineConfig` propose au moteur un tic de 125 Hz, soit 8 ms sans
    arrondi : à la vitesse ``×1``, les balles suivent l'horloge.

    See Also:
        `BouncingBallsParameters`, `BouncingBallsState`, `Simulation`.
    """

    Radius: Final[float] = BouncingBallsParameters.BallRadius
    """Le rayon de chaque balle, en mètres : `BouncingBallsParameters.BallRadius`."""
    Gravity: Final[float] = 9.81
    """La pesanteur, en mètres par seconde carrée, dirigée vers le bas."""

    def __init__(
            self, parameters: BouncingBallsParameters = BouncingBallsParameters()
    ) -> None:
        """Construit une simulation de balles selon ses *parameters*.

        Args:
            parameters: Les paramètres de la simulation ; par défaut,
                ``BouncingBallsParameters()``, 50 balles.
        """
        super().__init__(parameters)
        # The state: one row per ball, the columns are x and y. reset() fills it.
        self.__positions: np.ndarray = np.empty((0, 2))
        self.__velocities: np.ndarray = np.empty((0, 2))
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread,
    # and the configuration it reads once, in its constructor.

    @property
    @override
    def dt(self) -> float:
        # A parameter applied live: the engine reads dt again at each tick.
        return self.parameters().dt

    @override
    def engineConfig(self) -> EngineConfig:
        """Propose un tic de 125 Hz, 8 ms sans arrondi, pour suivre l'horloge."""
        # A paced tick: at the speed ×1, the balls follow the clock.
        return EngineConfig(tickPeriod=periodForRate(125.0))

    @override
    def reset(self) -> None:
        p = self.parameters()
        # A new generator with the same seed: every reset draws the same initial state.
        rng = np.random.default_rng(p.seed)
        # The centres stay one radius away from the walls, so no ball starts across one.
        # The velocities are drawn between -2 and 2 m/s on each axis.
        low, high = self.Radius, p.boxSize - self.Radius
        self.__positions = rng.uniform(low, high, size=(p.count, 2))
        self.__velocities = rng.uniform(-2.0, 2.0, size=(p.count, 2))

    @override
    def step(self) -> None:
        # Read at each step: a new dt applies at the next one.
        p = self.parameters()
        # 1. Semi-implicit Euler: the velocity first, then the position with the
        #    new velocity. Gravity acts on the y column only; each line updates
        #    every ball at once.
        self.__velocities[:, 1] -= self.Gravity * p.dt
        self.__positions += self.__velocities * p.dt

        # 2. The walls. A comparison on the whole array gives a boolean mask of
        #    the same shape (n, 2): True where a coordinate went past a wall.
        #    Both masks are taken before any coordinate is mirrored back: the
        #    velocity flip below needs them, and a mirrored coordinate would no
        #    longer be past the wall.
        low, high = self.Radius, p.boxSize - self.Radius
        below = self.__positions < low
        above = self.__positions > high

        # 3. The bounces. Indexing by a mask reads or writes the masked elements only.
        #    A coordinate past a wall is mirrored back inside, across that wall...
        self.__positions[below] = 2.0 * low - self.__positions[below]
        self.__positions[above] = 2.0 * high - self.__positions[above]
        #    ...and the velocity flips along the same axis only: a ball hitting
        #    the floor keeps its x velocity.
        #    "below | above" is the element-wise "or" of the two masks.
        self.__velocities[below | above] *= -1.0

    @override
    def frozenState(self) -> BouncingBallsState:
        # frozenState() copies, it never computes: the GUI thread derives what
        # it needs from the frozen state.
        # The engine then wraps this frozen state in a Snapshot, the object the
        # view receives.
        return BouncingBallsState(frozenCopy(self.__positions),
                                  frozenCopy(self.__velocities),
                                  self.Radius, self.parameters().boxSize, self.Gravity)
