"""La simulation de l'exemple : des balles qui rebondissent dans une boîte, sans aucun code Qt.

`BouncingBalls` implémente le contrat
`~edustem.pyside6.simulation.core.simulation_contract.Simulation`. Elle
fait avancer l'état pas à pas et rend, à la demande, un état figé :
`BouncingBallsState`. Elle ne sait rien du moteur, du fil qui l'exécute ni
de la fenêtre qui l'affiche. Elle se teste donc sans Qt.

La physique reste simple. Les balles sont indépendantes : elles tombent
sous la pesanteur et rebondissent sans perte sur les parois, mais ne se
touchent pas entre elles.

Dépendances locales : le contrat (`simulation/core/simulation_contract`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

import numpy as np

from ...core.simulation_contract import Simulation, frozen_copy


@dataclass(frozen=True)
class BouncingBallsState:
    """L'état figé des balles, que rend `BouncingBalls.frozen_state`.

    Le moteur ne livre pas cet objet seul. Il l'emballe dans un instantané,
    un `Snapshot`, avec le temps simulé et le nombre de pas : la vue le lit
    dans ``snapshot.state``.

    L'état figé est une classe de données figée, et ses tableaux sont des
    copies en lecture seule (`frozen_copy`). L'interface le lit dans son fil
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
    box_size: float
    """Le côté de la boîte carrée, dont le coin inférieur gauche est l'origine."""
    gravity: float
    """L'accélération de la pesanteur, vers le bas, en mètres par seconde carrée."""

    @property
    def count(self) -> int:
        """Le nombre de balles."""
        return len(self.positions)

    def mechanical_energy(self) -> float:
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


class BouncingBalls(Simulation[BouncingBallsState]):
    """Des balles indépendantes, sous la pesanteur, qui rebondissent dans une boîte.

    Le contrat `Simulation` impose quatre membres, que le moteur appelle
    toujours dans son propre fil : ``dt``, le pas de temps ; ``reset``,
    le retour à l'état initial ; ``step``, un pas de calcul ; ``frozen_state``,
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

    La boîte est un carré de côté *box_size*, 5 m par défaut, et chaque
    balle a un rayon de 5 cm (`RADIUS`). Une boîte plus grande donne plus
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

    .. rubric:: Modifier la simulation

    `set_count` change le nombre de balles. L'interface ne l'appelle jamais
    directement : elle passe par `QSimulationEngine.modify`, qui l'exécute
    dans le fil du moteur, entre deux tics. `set_count` recrée déjà l'état
    des balles. L'interface ajoute pourtant ``reset=True`` à la même
    commande : le moteur remet alors aussi son horloge à zéro, le temps
    simulé et le nombre de pas. Sans cette option, l'horloge ne
    correspondrait plus au nouvel état.

    See Also:
        `BouncingBallsState`, `Simulation`.
    """

    RADIUS: Final[float] = 0.05
    """Le rayon de chaque balle, en mètres."""
    GRAVITY: Final[float] = 9.81
    """La pesanteur, en mètres par seconde carrée, dirigée vers le bas."""

    def __init__(self, count: int = 50, dt: float = 0.001, seed: int = 0, box_size: float = 5.0) -> None:
        """Construit une simulation de *count* balles.

        Args:
            count: Le nombre de balles, positif ou nul. Le défaut, 50, sert
                aux essais et aux tests. La fenêtre de l'exemple passe le
                sien, `QBouncingBallsWindow.InitialBallCount` (200).
            dt: Le pas de temps simulé, en secondes, strictement positif.
            seed: La graine du tirage des positions et des vitesses initiales.
            box_size: Le côté de la boîte carrée, en mètres, plus grand que
                le diamètre d'une balle.

        Raises:
            ValueError: Si *count* est négatif, si *dt* n'est pas positif, ou
                si *box_size* n'est pas plus grand que le diamètre d'une balle.
        """
        # The arguments are checked here, in the caller's thread,
        # where an error is easy to trace.
        # "not x > 0.0" rejects NaN too: every comparison with NaN is False,
        # so "x <= 0.0" would let it through.
        if count < 0:
            raise ValueError(f"count must be non-negative, got {count}")
        if not dt > 0.0:
            raise ValueError(f"dt must be positive, got {dt!r}")
        if not box_size > 2.0 * self.RADIUS:
            raise ValueError("box_size must exceed the diameter of a ball, "
                             f"got {box_size!r}")

        # The settings: they survive a reset. The box spans [0, box_size] on both axes.
        self.__dt: float = dt
        self.__seed: int = seed
        self.__count: int = count
        self.__box_size: float = box_size

        # The state: one row per ball, the columns are x and y. reset() fills it.
        self.__positions: np.ndarray = np.empty((0, 2))
        self.__velocities: np.ndarray = np.empty((0, 2))
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread.

    @property
    @override
    def dt(self) -> float:
        return self.__dt

    @override
    def reset(self) -> None:
        # A new generator with the same seed: every reset draws the same initial state.
        rng = np.random.default_rng(self.__seed)
        # The centres stay one radius away from the walls, so no ball starts across one.
        # The velocities are drawn between -2 and 2 m/s on each axis.
        low, high = self.RADIUS, self.__box_size - self.RADIUS
        self.__positions = rng.uniform(low, high, size=(self.__count, 2))
        self.__velocities = rng.uniform(-2.0, 2.0, size=(self.__count, 2))

    @override
    def step(self) -> None:
        # 1. Semi-implicit Euler: the velocity first, then the position with the
        #    new velocity. Gravity acts on the y column only; each line updates
        #    every ball at once.
        self.__velocities[:, 1] -= self.GRAVITY * self.__dt
        self.__positions += self.__velocities * self.__dt

        # 2. The walls. A comparison on the whole array gives a boolean mask of
        #    the same shape (n, 2): True where a coordinate went past a wall.
        #    Both masks are taken before any coordinate is mirrored back: the
        #    velocity flip below needs them, and a mirrored coordinate would no
        #    longer be past the wall.
        low, high = self.RADIUS, self.__box_size - self.RADIUS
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
    def frozen_state(self) -> BouncingBallsState:
        # frozen_state() copies, it never computes: the GUI thread derives what
        # it needs from the frozen state.
        # The engine then wraps this frozen state in a Snapshot, the object the
        # view receives.
        return BouncingBallsState(frozen_copy(self.__positions),
                                  frozen_copy(self.__velocities),
                                  self.RADIUS, self.__box_size, self.GRAVITY)

    # ====== settings ======
    # Called through QSimulationEngine.modify only, so in the engine thread, between two ticks.

    @property
    def count(self) -> int:
        """Le nombre de balles demandé, le réglage que change `set_count`.

        Seuls les tests le lisent. L'interface n'appelle jamais la
        simulation : elle lit le nombre de balles de l'état figé,
        `BouncingBallsState.count`, et garde sa propre copie du réglage.
        """
        return self.__count

    def set_count(self, count: int) -> None:
        """Change le nombre de balles et recrée l'état initial.

        Args:
            count: Le nouveau nombre de balles, positif ou nul.

        Raises:
            ValueError: Si *count* est négatif.
        """
        if count < 0:
            raise ValueError(f"count must be non-negative, got {count}")
        self.__count = count
        self.reset()
