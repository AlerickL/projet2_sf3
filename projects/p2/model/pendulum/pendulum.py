"""La simulation de l'exemple du projet : le pendule à un ou deux nœuds, calculé par la somme des forces, sans Qt.

`Pendulum` implémente le contrat `Simulation` du moteur d'edustem. Elle fait
avancer une ou deux masses, reliées par des tiges rigides, et rend à la
demande un état figé, `PendulumState`. Cet état porte les forces qui
s'exercent sur chaque masse, et un historique des derniers pas,
`PendulumHistory`, pour la trace et les graphiques. Ses paramètres, le
nombre de masses, les angles de départ, les masses et la gravité, sont
déclarés dans `PendulumParameters`.

Ce module n'importe jamais l'interface (``gui/``). Il se teste sans
`QApplication`.

Dépendances locales : le contrat du moteur
(`edustem.pyside6.simulab.core.simulation_contract`). Son paquet charge
``QtCore``, sans rien exiger de plus.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import ClassVar, Final, override

import numpy as np

from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy, periodForRate


@dataclass(frozen=True)
class PendulumParameters:
    """Les paramètres du pendule, que rend la méthode ``parameters`` de `Pendulum`. Unités du SI, angles en radians.

    Une classe de données figée : on en fait une copie changée par
    ``dataclasses.replace``, et deux paramètres sont égaux quand tous leurs
    champs le sont. ``PendulumParameters()`` donne les paramètres de départ.
    Chaque champ est aussi une clé du fichier de l'expérience.

    Les trois premiers champs décrivent l'état de départ : les changer
    réinitialise la simulation (métadonnée ``reset``). La gravité
    s'applique en direct, au pas suivant. Le domaine de chaque champ est
    celui de sa boîte dans le panneau : ``__post_init__`` refuse toute autre
    valeur, par `ValueError`.
    """

    MaxAngle: ClassVar[float] = math.pi
    """Le plus grand angle de départ, en radians, en valeur absolue : un demi-tour."""
    MinMass: ClassVar[float] = 0.5
    """La plus petite masse d'un nœud, en kilogrammes.

    Avec `MaxMass`, elle borne le rapport des masses à 10 : au-delà, le pas
    de 2 ms ne suit plus (voir `Pendulum`, « La dérive des longueurs »).
    """
    MaxMass: ClassVar[float] = 5.0
    """La plus grande masse d'un nœud, en kilogrammes."""
    MaxGravity: ClassVar[float] = 30.0
    """La plus forte gravité, en mètres par seconde carrée."""

    nodeCount: int = field(default=2, metadata={"reset": True})
    """Le nombre de masses N, 1 ou 2. Le changer réinitialise la simulation."""
    initialAngles: tuple[float, float] = field(default=(math.radians(120.0),) * 2, metadata={"reset": True})
    """L'angle de départ de chaque tige, en radians, depuis la verticale descendante, dans le sens trigonométrique,
    de -`MaxAngle` à `MaxAngle` ; le second ne sert qu'à deux masses. Les changer réinitialise la simulation."""
    masses: tuple[float, float] = field(default=(1.0, 1.0), metadata={"reset": True})
    """La masse de chaque nœud, en kilogrammes, de `MinMass` à `MaxMass` ; la seconde ne sert qu'à deux masses. Les
    changer réinitialise la simulation."""
    gravity: float = 9.81
    """L'accélération de la pesanteur g, en mètres par seconde carrée, de 0 à `MaxGravity`. En direct."""

    def __post_init__(self) -> None:
        # Each test is written so that it also rejects NaN: every comparison with NaN is false.
        if self.nodeCount not in (1, 2):
            raise ValueError(f"nodeCount must be 1 or 2, got {self.nodeCount!r}")
        if not all(-self.MaxAngle <= angle <= self.MaxAngle for angle in self.initialAngles):
            raise ValueError(f"initialAngles must be between -{self.MaxAngle} and {self.MaxAngle} radians, "
                             f"got {self.initialAngles!r}")
        if not all(self.MinMass <= mass <= self.MaxMass for mass in self.masses):
            raise ValueError(f"masses must be between {self.MinMass} and {self.MaxMass} kg, got {self.masses!r}")
        if not 0.0 <= self.gravity <= self.MaxGravity:
            raise ValueError(f"gravity must be between 0 and {self.MaxGravity} m/s², got {self.gravity!r}")


@dataclass(frozen=True)
class PendulumHistory:
    """L'historique des derniers pas du pendule, du plus ancien au plus récent.

    Les instantanés arrivent à l'interface à la cadence de la livraison, pas à
    chaque pas. La simulation garde donc les `Pendulum.HistoryCapacity`
    derniers pas dans un tampon circulaire, et l'état figé en porte une
    copie : la trace et les graphiques voient chaque pas. Tous les champs
    sont des tableaux en lecture seule, d'un élément par pas. L'historique
    repart vide à chaque réinitialisation, avec le seul état initial.
    """

    time: np.ndarray
    """Le temps simulé de chaque pas, en secondes, croissant."""
    endX: np.ndarray
    """L'abscisse de la dernière masse, en mètres, depuis le pivot."""
    endY: np.ndarray
    """L'ordonnée de la dernière masse, en mètres, vers le haut depuis le pivot."""
    kinetic: np.ndarray
    """L'énergie cinétique, en joules."""
    potential: np.ndarray
    """L'énergie potentielle, en joules, nulle quand le pendule pend au repos."""
    tension: np.ndarray
    """La tension de chaque tige, en newtons, de forme (N, pas) : ``tension[0]`` suit la tige du pivot."""


@dataclass(frozen=True)
class PendulumState:
    """L'état figé du pendule, que rend la méthode ``frozenState`` de `Pendulum`.

    Le moteur l'emballe dans un instantané, un `Snapshot` : la vue et les
    graphiques le lisent dans ``snapshot.state``. Les tableaux sont des
    copies en lecture seule (`frozenCopy`), d'une ligne par masse, de la
    plus proche du pivot à la dernière. Les vecteurs ont deux colonnes, x et
    y, y vers le haut. Les unités sont celles du SI.

    Les quatre champs de forces sont celles que la simulation a utilisées
    pour calculer les accélérations de ce pas. Leur somme, sur une ligne,
    donne `netForce`.
    """

    position: np.ndarray
    """La position de chaque masse, en mètres, depuis le pivot, de forme (N, 2)."""
    velocity: np.ndarray
    """La vitesse de chaque masse, en mètres par seconde, de forme (N, 2)."""
    mass: np.ndarray
    """La masse de chaque nœud, en kilogrammes, de forme (N,)."""
    tension: np.ndarray
    """La tension de chaque tige, en newtons, de forme (N,) : positive quand la tige tire, négative quand elle
    pousse."""
    weight: np.ndarray
    """Le poids de chaque masse, m·g, en newtons, de forme (N, 2)."""
    pullAbove: np.ndarray
    """La force de la tige du dessus sur chaque masse, en newtons, de forme (N, 2)."""
    pullBelow: np.ndarray
    """La force de la tige du dessous sur chaque masse, en newtons, de forme (N, 2) ; nulle pour la dernière."""
    netForce: np.ndarray
    """La somme des forces sur chaque masse, en newtons, de forme (N, 2)."""
    kinetic: float
    """L'énergie cinétique, en joules."""
    potential: float
    """L'énergie potentielle, en joules, nulle quand le pendule pend au repos."""
    history: PendulumHistory
    """Les derniers pas : la position de la dernière masse, les énergies et les tensions."""

    @property
    def nodeCount(self) -> int:
        """Le nombre de masses N, 1 ou 2."""
        return len(self.position)

    @property
    def energy(self) -> float:
        """L'énergie mécanique, cinétique et potentielle, en joules."""
        return self.kinetic + self.potential


class Pendulum(Simulation[PendulumState, PendulumParameters]):
    """Un pendule à une ou deux masses, reliées par des tiges rigides sans masse de longueur `Length`.

    L'état est la position et la vitesse de chaque masse, en coordonnées
    cartésiennes. Chaque masse subit son poids et la force de chaque tige
    qui la touche. Une tige tire ses deux bouts l'un vers l'autre avec la
    même tension, positive quand elle tire, négative quand elle pousse. La
    deuxième loi de Newton donne alors l'accélération de chaque masse.

    .. rubric:: Les tensions

    Une tige rigide n'a pas de loi de force : sa tension est celle qui
    garde sa longueur. Avec une masse, elle se calcule en une ligne :
    T₁ = m₁ (g⃗·u₁ + |v₁|²/ℓ), où u₁ est le vecteur unitaire de la tige, du
    pivot vers la masse. Avec deux masses, chaque tension dépend de l'autre.
    Le calcul part du bout libre : la tige 2 donne T₂ en fonction de T₁,
    puis la tige 1, accrochée au pivot fixe, donne T₁. On redescend
    ensuite pour obtenir T₂. Les deux tensions viennent du même état :
    elles appartiennent au même instant.

    Le vecteur unitaire de chaque tige se calcule avec sa longueur
    courante, tirée des positions. Le terme |v|²/ℓ la prend aussi. Après
    chaque pas, cette longueur vaut `Length` : voir la rubrique « La dérive
    des longueurs ». Elle n'en diffère qu'à l'intérieur d'un pas, dans les
    états intermédiaires de Runge-Kutta. Mettre `Length` dans |v|²/ℓ
    donnerait presque le même résultat.

    .. rubric:: L'intégrateur

    Runge-Kutta 4, au pas fixe `TimeStep`. La tension dépend des vitesses : une
    méthode qui ne calcule pas la force avec les vitesses du même instant
    dérive. Mesuré sur 20 s, deux masses de 1 kg lâchées à 120°, sous
    9,81 m/s², sans la correction des longueurs de la rubrique suivante.
    Avec Verlet-vitesse, la force de la fin du pas calculée avec une
    vitesse prédite, v + h·a, l'énergie dérive de 2,7 % au pas de 1 ms et
    de 8,5 % au pas de 2 ms. Runge-Kutta 4, au pas de 2 ms, reste à
    0,00014 % de l'énergie de départ.

    .. rubric:: La dérive des longueurs

    Les tensions fixent la dérivée seconde de chaque longueur, pas la
    longueur elle-même. L'erreur de l'intégrateur, à chaque pas, déplace un
    peu les longueurs, et aucune force ne la corrige. Laissée à elle-même,
    elle s'accumule : les tiges raccourcissent. Le plus souvent, lentement.
    Mais une masse légère sous une forte gravité, qui retient une masse
    lourde, fouette vite, et l'erreur grossit d'autant. Une tige finit par
    devenir presque nulle. Son vecteur unitaire et le terme |v|²/ℓ divisent
    alors par presque zéro, les nombres débordent, et la simulation donne
    NaN.

    Après chaque pas, `step` remet donc chaque tige à `Length`, en
    corrigeant les positions et les vitesses. La méthode privée
    ``__restoreLengths`` décrit la correction et son coût. Mesuré au pas
    de 2 ms, deux masses lâchées au repos à 120° et 120° :

    .. list-table::
       :header-rows: 1

       * - Masses et gravité
         - Temps simulé
         - Sans correction : écart de la tige 2
         - Sans correction : écart d'énergie
         - Avec correction : écart d'énergie
       * - 1 kg, 1 kg, 9,81 m/s², le départ du panneau
         - 20 s
         - 0,003 mm
         - 0,00014 %
         - 0,000001 %
       * - 1 kg, 1 kg, 9,81 m/s²
         - 10 min
         - 7,4 mm
         - 0,27 %
         - 0,000017 %
       * - 0,5 kg, 5 kg, 30 m/s², le pire cas des bornes des masses et de la gravité
         - 30 s
         - 80 cm
         - 51 %
         - 0,25 %
       * - 0,5 kg, 5 kg, 30 m/s²
         - 1 min
         - NaN à 32 s
         - NaN à 32 s
         - 0,58 %

    Chaque écart est le plus grand depuis le départ. Juste avant le NaN, la
    tige 2 ne mesure plus que 4 cm. Avec 0,5 kg, 5 kg et 9,81 m/s², la
    simulation sans correction donne NaN à 147 s. Avec la correction, les
    longueurs restent à `Length` aux arrondis près, à 10⁻¹⁵ m. Leur écart,
    nul par construction, ne juge plus la simulation : l'énergie reste le
    seul contrôle. La courbe E du panneau doit rester plate.

    Le pas `TimeStep` a une limite : le rapport des masses. Une masse
    légère, entre le pivot et une masse lourde, subit d'énormes
    accélérations, et la correction retire l'erreur sous forme d'énergie.
    Lâché à 120° et 120°, avec la correction : à m₂/m₁ = 10, 0,5 et 5 kg,
    l'énergie perd 0,58 % en 60 s sous 30 m/s² ; à m₂/m₁ = 100, 0,1 et
    10 kg, 32 % en 5 s sous 9,81 m/s². Les paramètres bornent donc chaque
    masse de `PendulumParameters.MinMass` à `PendulumParameters.MaxMass`,
    0,5 à 5 kg : le rapport ne dépasse jamais 10.

    .. rubric:: Les paramètres

    La simulation lit ses paramètres, `PendulumParameters`, par
    ``self.parameters()``, là où elle s'en sert, sans en garder de copie.
    Seul le moteur les change, entre deux tics : l'interface lui demande un
    changement par `QSimulationEngine.changeParameters`. Le nombre de
    masses, les angles de départ et les masses décrivent l'état de départ :
    leur changement réinitialise la simulation. La gravité s'applique en
    direct, au pas suivant.

    .. rubric:: La configuration proposée au moteur

    Sans période de tic, le moteur calculerait un pas par tic, au plus
    vite : bien plus vite que le temps réel. `engineConfig` lui propose donc
    un tic de 60 Hz. À chaque tic, il calcule les pas que demande le temps
    écoulé, et le pendule suit l'horloge, à la vitesse ×1.

    See Also:
        `PendulumParameters`, `PendulumState`, `PendulumHistory`, `Simulation`.
    """

    Length: Final[float] = 2.0
    """La longueur de chaque tige, en mètres."""
    TimeStep: Final[float] = 0.002
    """Le pas de temps, en secondes."""
    HistoryCapacity: Final[int] = 2048
    """Le nombre de pas que garde l'historique."""

    def __init__(self, parameters: PendulumParameters = PendulumParameters()) -> None:
        """Construit un pendule lâché au repos, chaque tige inclinée de son angle de départ.

        Args:
            parameters: Les paramètres de la simulation.
        """
        super().__init__(parameters)
        # The state, (N, 2) each, and the time; reset() fills them.
        self.__position: np.ndarray = np.empty((0, 2))
        self.__velocity: np.ndarray = np.empty((0, 2))
        self.__time: float = 0.0
        # The circular buffer of the history: one row per value of _HistoryRows, one column per step, HistoryCapacity
        # columns. __slot is the column where __record() writes the next step; it then moves one column to the right,
        # back to 0 after the last one. Once the buffer is full, each step thus overwrites the oldest one, and __slot
        # is also the oldest column: frozenState() starts reading there, so the history comes out in time order.
        # __count is the number of columns written, at most HistoryCapacity. Until the buffer is full, the columns 0
        # to __count - 1 are already in time order, and __slot equals __count.
        self.__history: np.ndarray = np.empty((len(_HistoryRows), self.HistoryCapacity))
        self.__slot: int = 0
        self.__count: int = 0
        self.reset()

    # ====== contract ======
    # The members the simulation engine calls: engineConfig() once, in its constructor; the others always from its own thread.

    @property
    @override
    def dt(self) -> float:
        return self.TimeStep

    @override
    def engineConfig(self) -> EngineConfig:
        # Without a period, the engine would run one step per tick, far faster than real time.
        return EngineConfig(tickPeriod=periodForRate(60.0))

    @override
    def reset(self) -> None:
        p = self.parameters()
        angles = np.array(p.initialAngles[:p.nodeCount])
        # Each rod tilted by its angle, released at rest: the position of a mass adds up the rods above it.
        rods = self.Length * np.column_stack((np.sin(angles), -np.cos(angles)))
        self.__position = np.cumsum(rods, axis=0)
        self.__velocity = np.zeros((p.nodeCount, 2))
        self.__time = 0.0
        self.__slot = 0
        self.__count = 0
        self.__record()

    @override
    def step(self) -> None:
        # Runge-Kutta 4: four evaluations of the accelerations, each from its own intermediate state.
        h = self.TimeStep
        r, v = self.__position, self.__velocity
        k1R, k1V = v, self.__accelerations(r, v)
        k2R, k2V = v + h / 2 * k1V, self.__accelerations(r + h / 2 * k1R, v + h / 2 * k1V)
        k3R, k3V = v + h / 2 * k2V, self.__accelerations(r + h / 2 * k2R, v + h / 2 * k2V)
        k4R, k4V = v + h * k3V, self.__accelerations(r + h * k3R, v + h * k3V)
        self.__position = r + h / 6 * (k1R + 2 * k2R + 2 * k3R + k4R)
        self.__velocity = v + h / 6 * (k1V + 2 * k2V + 2 * k3V + k4V)
        self.__restoreLengths()
        self.__time += h
        self.__record()

    @override
    def frozenState(self) -> PendulumState:
        n = len(self.__position)
        tension, weight, pullAbove, pullBelow = self.__forces(self.__position, self.__velocity)
        kinetic, potential = self.__energies()
        # Once the buffer is full, the oldest column is the one written next.
        if self.__count < self.HistoryCapacity:
            columns = self.__history[:, :self.__count].copy()
        else:
            columns = np.concatenate((self.__history[:, self.__slot:], self.__history[:, :self.__slot]), axis=1)
        columns.flags.writeable = False
        time, endX, endY, kineticHistory, potentialHistory = columns[:5]
        history = PendulumHistory(time, endX, endY, kineticHistory, potentialHistory, columns[5:5 + n])
        mass = np.array(self.parameters().masses[:n])
        return PendulumState(frozenCopy(self.__position), frozenCopy(self.__velocity), frozenCopy(mass),
                             frozenCopy(tension), frozenCopy(weight), frozenCopy(pullAbove),
                             frozenCopy(pullBelow), frozenCopy(weight + pullAbove + pullBelow), kinetic,
                             potential, history)

    # ====== private ======
    # The number of masses is that of the state, len(position), and not parameters().nodeCount: both agree after
    # each reset, and only the state tells how many rows its arrays have.

    def __forces(self, r: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Les tensions, puis le poids et la force de chaque tige sur chaque masse, pour l'état (*r*, *v*)."""
        p = self.parameters()
        n = len(r)
        m = np.array(p.masses[:n])
        g = np.array([0.0, -p.gravity])
        # 0. The geometry: each rod, from the pivot or the mass above, its unit vector u, and, for each rod,
        #    b = |relative velocity|² / length, plus g·u for the rod of the pivot.
        #    The current length of each rod, from the positions: the unit vector needs it. __restoreLengths puts it
        #    back to Length after each step: it differs from Length only within a step.
        rods = np.diff(r, axis=0, prepend=np.zeros((1, 2)))
        length = np.linalg.norm(rods, axis=1)
        u = rods / length[:, None]
        relative = np.diff(v, axis=0, prepend=np.zeros((1, 2)))
        b = (relative * relative).sum(axis=1) / length
        b[0] += g @ u[0]
        if n == 1:
            tension = m * b
        else:
            # 1. Up from the free end: rod 2 gives T2 as a rule in T1, T2 = alpha T1 + beta.
            c = u[0] @ u[1]
            alpha = c * m[1] / (m[0] + m[1])
            beta = m[0] * m[1] / (m[0] + m[1]) * b[1]
            # 2. At the fixed pivot, T1 is a number. 3. Down again: T2 from T1.
            t1 = (m[0] * b[0] + c * beta) / (1.0 - c * alpha)
            tension = np.array([t1, alpha * t1 + beta])
        # 4. The forces: the rod above pulls a mass towards the pivot; the rod below pulls the mass above
        #    towards the mass below, with the same tension (third law).
        weight = m[:, None] * g
        pullAbove = -tension[:, None] * u
        pullBelow = np.zeros((n, 2))
        pullBelow[:-1] = -pullAbove[1:]
        return tension, weight, pullAbove, pullBelow

    def __accelerations(self, r: np.ndarray, v: np.ndarray) -> np.ndarray:
        """L'accélération de chaque masse, la somme de ses forces divisée par sa masse (deuxième loi)."""
        _, weight, pullAbove, pullBelow = self.__forces(r, v)
        m = np.array(self.parameters().masses[:len(r)])
        return (weight + pullAbove + pullBelow) / m[:, None]

    def __restoreLengths(self) -> None:
        """Remet chaque tige à la longueur `Length`, après chaque pas, en corrigeant les positions et les vitesses.

        Le problème. Une tige rigide n'impose pas sa longueur : sa tension
        fixe seulement la dérivée seconde de la longueur, à la valeur qui la
        garderait constante. Runge-Kutta 4 fait, à chaque pas, une petite
        erreur sur les positions et les vitesses. La longueur d'une tige
        s'écarte donc un peu de `Length`, et aucune force ne la ramène : les
        écarts s'accumulent, pas après pas, et les tiges raccourcissent.
        Avec les réglages de départ du panneau, la tige 2 perd 7,4 mm en
        10 min. Une masse légère qui retient une masse lourde, sous une forte
        gravité, fouette vite, et la dérive s'emballe. Avec m₁ = 0,5 kg,
        m₂ = 5 kg et g = 30 m/s², lâchées au repos à 120° et 120°, la tige 2
        perd 80 cm en 30 s. Elle ne mesure plus que 4 cm à 32 s. Son vecteur
        unitaire, la tige divisée par sa longueur, et le terme |v|²/ℓ
        débordent alors : ils deviennent NaN, et toute la simulation avec
        eux. Avec g = 9,81 m/s², le NaN arrive à 147 s.

        La correction. Elle va du pivot vers le bout libre. Chaque masse est
        replacée sur la droite de sa tige, à `Length` de la masse du dessus,
        déjà corrigée ; pour la première, le pivot, fixe. La composante de sa
        vitesse relative le long de la tige, ((vᵢ − vᵢ₋₁)·uᵢ) uᵢ, est
        retirée : la tige ne s'allonge plus et ne raccourcit plus. Les
        longueurs valent ensuite `Length` aux arrondis près, à 10⁻¹⁵ m.

        Ce qu'elle ne fait pas. Elle ne touche pas aux forces du pas, déjà
        utilisées par Runge-Kutta. Au pas suivant, les tensions se calculent
        à partir de l'état corrigé.

        Son coût. La vitesse retirée ne vient d'aucune force calculée. Elle
        équivaut à une petite impulsion le long de la tige, appliquée à la
        seule masse du dessous, sans tenir compte des masses. Elle est de
        l'ordre de l'erreur de Runge-Kutta sur un pas. Elle n'apparaît dans
        aucune flèche de la vue. L'écart de longueur, nul par construction,
        ne juge plus la simulation : l'énergie reste le seul contrôle. Avec
        les réglages de départ, elle s'écarte de 0,000017 % en 10 min ; dans
        le cas extrême ci-dessus, de 0,58 % en 1 min.
        """
        # A loop from the pivot down, over two masses at most: each mass is placed from the mass above it, which is
        # already corrected.
        abovePosition, aboveVelocity = np.zeros(2), np.zeros(2)
        for i in range(len(self.__position)):
            u = self.__position[i] - abovePosition
            u /= np.linalg.norm(u)
            self.__position[i] = abovePosition + self.Length * u
            self.__velocity[i] -= ((self.__velocity[i] - aboveVelocity) @ u) * u
            abovePosition, aboveVelocity = self.__position[i], self.__velocity[i]

    def __energies(self) -> tuple[float, float]:
        """L'énergie cinétique et l'énergie potentielle, celle-ci nulle quand le pendule pend au repos."""
        p = self.parameters()
        n = len(self.__position)
        m = np.array(p.masses[:n])
        kinetic = 0.5 * float(m @ (self.__velocity * self.__velocity).sum(axis=1))
        # Heights above the rest position, where mass i hangs at -(i + 1) length.
        heights = self.__position[:, 1] + self.Length * np.arange(1, n + 1)
        return kinetic, p.gravity * float(m @ heights)

    def __record(self) -> None:
        tension = self.__forces(self.__position, self.__velocity)[0]
        kinetic, potential = self.__energies()
        # One column per step, in the order of _HistoryRows; the tension of a missing rod is 0.
        self.__history[:, self.__slot] = (self.__time, *self.__position[-1], kinetic, potential,
                                          *np.pad(tension, (0, 2 - len(tension))))
        self.__slot = (self.__slot + 1) % self.HistoryCapacity
        self.__count = min(self.__count + 1, self.HistoryCapacity)


_HistoryRows: Final[tuple[str, ...]] = ("time", "endX", "endY", "kinetic", "potential", "tension1", "tension2")
"""Les lignes du tampon circulaire de l'historique, dans l'ordre."""
