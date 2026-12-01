"""La simulation de la démo de Simulab : le pendule à N nœuds, sans aucun code Qt.

`ChainPendulum` implémente le contrat `Simulation` du moteur d'edustem. Elle
fait avancer une chaîne de N masses, reliées par des tiges rigides, et rend
à la demande un état figé, `ChainPendulumState`. Cet état porte un
historique des derniers pas, `ChainPendulumHistory` : la position de
chaque nœud, d'où l'on tire une trace, et les grandeurs que tracent les
graphiques, à chaque pas.

Ce module n'importe jamais l'interface (``gui/``). Il se teste sans
`QApplication`.

Dépendances locales : le contrat du moteur
(`edustem.pyside6.simulation.core.simulation_contract`). Son paquet charge
``QtCore``, sans rien exiger de plus.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import Final, override

import numpy as np

from edustem.pyside6.simulation.core.simulation_contract import Simulation, frozen_copy


@dataclass(frozen=True)
class ChainPendulumHistory:
    """L'historique des derniers pas du pendule, du plus ancien au plus récent.

    Les instantanés arrivent à l'interface au rythme de la livraison, pas à
    chaque pas. Un graphique qui ne lirait que l'état courant n'en verrait
    qu'un échantillon, à intervalle variable. La simulation garde donc les
    `ChainPendulum.HISTORY_CAPACITY` derniers pas dans un tampon circulaire,
    et l'état figé en porte une copie. Tant que l'interface reçoit un
    instantané avant que le tampon ait fait un tour, elle voit chaque pas.

    Tous les champs sont des tableaux en lecture seule, d'un élément par
    pas : à une dimension, sauf les positions, qui ont une ligne par nœud.
    L'historique repart vide à chaque réinitialisation, avec le seul état
    initial.
    """

    time: np.ndarray
    """Le temps simulé de chaque pas, en secondes, croissant."""
    x: np.ndarray
    """L'abscisse de chaque nœud, en mètres, depuis le pivot, de forme (N, pas) : ``x[-1]`` suit le dernier nœud."""
    y: np.ndarray
    """L'ordonnée de chaque nœud, en mètres, vers le haut depuis le pivot, de forme (N, pas)."""
    kinetic: np.ndarray
    """L'énergie cinétique de la chaîne, en joules."""
    potential: np.ndarray
    """L'énergie potentielle de la chaîne, en joules, nulle quand la chaîne pend au repos."""
    drift: np.ndarray
    """La dérive relative de l'énergie, (E − E₀) / E₀, sans unité ; ``0`` si E₀ est nulle."""
    theta1: np.ndarray
    """L'angle du premier segment, en radians, depuis la verticale."""
    omega1: np.ndarray
    """La vitesse angulaire du premier segment, en radians par seconde."""


@dataclass(frozen=True)
class ChainPendulumState:
    """L'état figé du pendule, que rend la méthode ``frozen_state`` de `ChainPendulum`.

    Le moteur l'emballe dans un instantané, un `Snapshot`, avec le temps
    simulé et le nombre de pas : la vue et les graphiques le lisent dans
    ``snapshot.state``. Les tableaux sont des copies en lecture seule
    (`frozen_copy`). Les unités sont celles du SI. Les angles se mesurent
    depuis la verticale descendante, dans le sens trigonométrique.
    """

    theta: np.ndarray
    """L'angle de chaque segment, en radians, de forme (N,), du pivot vers le bout."""
    omega: np.ndarray
    """La vitesse angulaire de chaque segment, en radians par seconde, de forme (N,)."""
    x: np.ndarray
    """L'abscisse de chaque nœud, en mètres, depuis le pivot, de forme (N,)."""
    y: np.ndarray
    """L'ordonnée de chaque nœud, en mètres, vers le haut depuis le pivot, de forme (N,)."""
    kinetic: float
    """L'énergie cinétique de la chaîne, en joules."""
    potential: float
    """L'énergie potentielle de la chaîne, en joules, nulle quand la chaîne pend au repos."""
    reference_energy: float
    """L'énergie de référence E₀, en joules : celle de l'état initial, corrigée à chaque changement de gravité."""
    length: float
    """La longueur d'un segment, en mètres."""
    history: ChainPendulumHistory
    """Les derniers pas : la position de chaque nœud et les grandeurs des graphiques."""

    @property
    def node_count(self) -> int:
        """Le nombre de nœuds N."""
        return len(self.theta)

    @property
    def energy(self) -> float:
        """L'énergie mécanique de la chaîne, cinétique et potentielle, en joules."""
        return self.kinetic + self.potential


class ChainPendulum(Simulation[ChainPendulumState]):
    r"""Une chaîne de N masses égales, reliées par des tiges rigides sans masse et accrochée à un pivot fixe.

    Chaque segment a la même longueur ℓ et porte à son bout une masse m.
    L'état est l'angle θᵢ de chaque segment, mesuré depuis la verticale, et
    sa vitesse angulaire ωᵢ. Dès deux nœuds, le mouvement est chaotique :
    deux départs presque identiques finissent par se séparer.

    .. rubric:: Les équations du mouvement

    Les équations de Lagrange donnent, pour chaque segment i (indices à
    partir de 0), avec μᵢⱼ = N − max(i, j), le nombre de masses portées par
    le plus bas des deux segments :

    :math:`\sum_j \mu_{ij}\cos(\theta_i-\theta_j)\,\ddot\theta_j
    = -\sum_j \mu_{ij}\sin(\theta_i-\theta_j)\,\omega_j^2
    - \frac{g}{\ell}(N-i)\sin\theta_i`

    C'est un système linéaire en les accélérations angulaires : `step` le
    résout par `numpy.linalg.solve`, pour tous les segments d'un coup.
    L'amortissement est un frottement visqueux sur chaque masse, de force
    −b·v. Il ajoute exactement −(b/m)·ωᵢ à chaque accélération angulaire.

    .. rubric:: Les intégrateurs

    `Integrator` en offre trois : Euler explicite, Euler semi-implicite et
    Runge-Kutta 4. Les accélérations dépendent des vitesses angulaires (les
    termes en ω²). Verlet-vitesse ne s'applique donc pas sous sa forme
    habituelle, et Euler semi-implicite perd ici la tenue de l'énergie qu'il
    a sur un oscillateur. Mesuré à 4 nœuds, θ₀ = 120°, pas de 5 ms, sur
    13 s : |ΔE/E₀| atteint 3·10⁻⁵ avec Runge-Kutta 4, 0,3 avec Euler
    semi-implicite et 0,7 avec Euler explicite.

    .. rubric:: L'énergie et sa dérive

    L'énergie potentielle est nulle quand la chaîne pend au repos : elle
    reste positive, et l'énergie de référence E₀ ne s'annule que pour une
    chaîne immobile à la verticale. Sans amortissement, l'énergie se
    conserve : sa dérive relative, (E − E₀) / E₀, mesure l'erreur de
    l'intégrateur. Un changement de gravité change l'énergie potentielle
    d'un coup ; `set_gravity` corrige E₀ d'autant, et la dérive continue de
    ne mesurer que l'erreur du calcul. L'amortissement, lui, fait baisser
    l'énergie pour de bon : la dérive devient négative.

    .. rubric:: Les réglages

    Le nombre de nœuds, la longueur, la masse et l'angle initial décrivent
    l'état de départ : leurs mutateurs réinitialisent la simulation.
    L'intégrateur et le pas changent le calcul des pas suivants. La gravité
    et l'amortissement s'appliquent en direct. L'interface ne les appelle
    jamais directement : elle passe par `QSimulationEngine.modify`, avec
    ``reset=True`` pour les six premiers, pour que l'horloge du moteur
    reparte aussi de zéro.

    See Also:
        `ChainPendulumState`, `ChainPendulumHistory`, `Simulation`.
    """

    class Integrator(Enum):
        """La méthode qui avance l'état d'un pas."""

        EXPLICIT_EULER = "explicit-euler"
        """Euler explicite : la position et la vitesse avancent avec les valeurs du début du pas. Ordre 1."""
        SEMI_IMPLICIT_EULER = "semi-implicit-euler"
        """Euler semi-implicite : la vitesse d'abord, puis la position avec la nouvelle vitesse. Ordre 1."""
        RK4 = "rk4"
        """Runge-Kutta 4 : quatre évaluations des accélérations par pas. Ordre 4."""

    HISTORY_CAPACITY: Final[int] = 2048
    """Le nombre de pas que garde l'historique."""
    MAX_NODE_COUNT: Final[int] = 12
    """Le plus grand nombre de nœuds accepté."""

    def __init__(self, node_count: int = 4, length: float = 1.0, mass: float = 1.0,
                 initial_angle: float = math.radians(120.0), gravity: float = 9.81, damping: float = 0.0,
                 dt: float = 0.005, integrator: Integrator = Integrator.RK4) -> None:
        """Construit un pendule à *node_count* nœuds, lâché au repos, chaîne droite inclinée de *initial_angle*.

        Args:
            node_count: Le nombre de nœuds N, de 1 à `MAX_NODE_COUNT`.
            length: La longueur ℓ de chaque segment, en mètres, strictement positive.
            mass: La masse m de chaque nœud, en kilogrammes, strictement positive.
            initial_angle: L'angle θ₀ de tous les segments au départ, en radians.
            gravity: L'accélération de la pesanteur g, en mètres par seconde carrée, positive ou nulle.
            damping: Le coefficient de frottement b de chaque masse, en kilogrammes par seconde, positif ou nul.
            dt: Le pas de temps, en secondes, strictement positif.
            integrator: La méthode d'intégration.

        Raises:
            ValueError: Un argument est hors de son domaine.
        """
        # Placeholders, replaced by the checked values below; reset() then builds the state.
        self.__node_count: int = 1
        self.__length: float = 1.0
        self.__mass: float = 1.0
        self.__initial_angle: float = 0.0
        self.__gravity: float = 0.0
        self.__damping: float = 0.0
        self.__dt: float = 1.0
        self.__integrator: ChainPendulum.Integrator = integrator
        self.__check_node_count(node_count)
        self.__check_positive("length", length)
        self.__check_positive("mass", mass)
        self.__check_finite("initial_angle", initial_angle)
        self.__check_non_negative("gravity", gravity)
        self.__check_non_negative("damping", damping)
        self.__check_positive("dt", dt)
        self.__check_integrator(integrator)
        self.__node_count = node_count
        self.__length = float(length)
        self.__mass = float(mass)
        self.__initial_angle = float(initial_angle)
        self.__gravity = float(gravity)
        self.__damping = float(damping)
        self.__dt = float(dt)

        # The state and what step() derives from it; reset() fills them all.
        self.__theta: np.ndarray = np.empty(0)
        self.__omega: np.ndarray = np.empty(0)
        self.__x: np.ndarray = np.empty(0)
        self.__y: np.ndarray = np.empty(0)
        self.__kinetic: float = 0.0
        self.__potential: float = 0.0
        self.__reference_energy: float = 0.0
        self.__time: float = 0.0
        # Constants of the equations for the current N: mu[i, j] = N - max(i, j), and N - i.
        self.__mu: np.ndarray = np.empty((0, 0))
        self.__carried: np.ndarray = np.empty(0)
        # The circular buffers of the history, one column per step: one row per scalar field of
        # ChainPendulumHistory, in _SCALAR_FIELDS order, and the x and y of each node, sized by reset().
        # __slot is the column written next, __count the number of columns written.
        self.__history: np.ndarray = np.empty((len(_SCALAR_FIELDS), self.HISTORY_CAPACITY))
        self.__positions: np.ndarray = np.empty((2, 0, self.HISTORY_CAPACITY))
        self.__slot: int = 0
        self.__count: int = 0
        self.reset()

    # ====== contract ======
    # The four members the engine calls, always from its own thread.

    @property
    @override
    def dt(self) -> float:
        return self.__dt

    @override
    def reset(self) -> None:
        n = self.__node_count
        index = np.arange(n)
        self.__mu = (n - np.maximum.outer(index, index)).astype(float)
        self.__carried = (n - index).astype(float)
        # Released at rest, as a straight chain tilted by the initial angle.
        self.__theta = np.full(n, self.__initial_angle)
        self.__omega = np.zeros(n)
        self.__time = 0.0
        self.__update_observables()
        self.__reference_energy = self.__kinetic + self.__potential
        # N may have changed: the positions take one row per node.
        self.__positions = np.empty((2, n, self.HISTORY_CAPACITY))
        self.__slot = 0
        self.__count = 0
        self.__record()

    @override
    def step(self) -> None:
        h = self.__dt
        theta, omega = self.__theta, self.__omega
        accelerations = self.__accelerations
        if self.__integrator is ChainPendulum.Integrator.EXPLICIT_EULER:
            # Both from the values at the start of the step.
            self.__theta, self.__omega = theta + h * omega, omega + h * accelerations(theta, omega)
        elif self.__integrator is ChainPendulum.Integrator.SEMI_IMPLICIT_EULER:
            # The velocity first, then the angle with the new velocity.
            self.__omega = omega + h * accelerations(theta, omega)
            self.__theta = theta + h * self.__omega
        else:
            k1_theta, k1_omega = omega, accelerations(theta, omega)
            k2_theta = omega + h / 2 * k1_omega
            k2_omega = accelerations(theta + h / 2 * k1_theta, k2_theta)
            k3_theta = omega + h / 2 * k2_omega
            k3_omega = accelerations(theta + h / 2 * k2_theta, k3_theta)
            k4_theta = omega + h * k3_omega
            k4_omega = accelerations(theta + h * k3_theta, k4_theta)
            self.__theta = theta + h / 6 * (k1_theta + 2 * k2_theta + 2 * k3_theta + k4_theta)
            self.__omega = omega + h / 6 * (k1_omega + 2 * k2_omega + 2 * k3_omega + k4_omega)
        self.__time += h
        self.__update_observables()
        self.__record()

    @override
    def frozen_state(self) -> ChainPendulumState:
        # Each row of the read-only copies becomes one field: the rows are read-only views of them.
        scalars = self.__chronological(self.__history)
        positions = self.__chronological(self.__positions)
        history = ChainPendulumHistory(x=positions[0], y=positions[1], **dict(zip(_SCALAR_FIELDS, scalars)))
        return ChainPendulumState(frozen_copy(self.__theta), frozen_copy(self.__omega), frozen_copy(self.__x),
                                  frozen_copy(self.__y), self.__kinetic, self.__potential,
                                  self.__reference_energy, self.__length, history)

    # ====== settings ======
    # Called through QSimulationEngine.modify only, so in the engine thread, between two ticks.

    @property
    def node_count(self) -> int:
        """Le nombre de nœuds N."""
        return self.__node_count

    def set_node_count(self, node_count: int) -> None:
        """Change le nombre de nœuds et réinitialise la simulation.

        Raises:
            ValueError: *node_count* n'est pas un entier de 1 à `MAX_NODE_COUNT`.
        """
        self.__check_node_count(node_count)
        self.__node_count = node_count
        self.reset()

    @property
    def length(self) -> float:
        """La longueur ℓ d'un segment, en mètres."""
        return self.__length

    def set_length(self, length: float) -> None:
        """Change la longueur des segments et réinitialise la simulation.

        Raises:
            ValueError: *length* n'est pas strictement positive.
        """
        self.__check_positive("length", length)
        self.__length = float(length)
        self.reset()

    @property
    def mass(self) -> float:
        """La masse m d'un nœud, en kilogrammes."""
        return self.__mass

    def set_mass(self, mass: float) -> None:
        """Change la masse des nœuds et réinitialise la simulation.

        Raises:
            ValueError: *mass* n'est pas strictement positive.
        """
        self.__check_positive("mass", mass)
        self.__mass = float(mass)
        self.reset()

    @property
    def initial_angle(self) -> float:
        """L'angle θ₀ de tous les segments au départ, en radians."""
        return self.__initial_angle

    def set_initial_angle(self, angle: float) -> None:
        """Change l'angle de départ et réinitialise la simulation.

        Raises:
            ValueError: *angle* n'est pas un nombre fini.
        """
        self.__check_finite("initial_angle", angle)
        self.__initial_angle = float(angle)
        self.reset()

    @property
    def integrator(self) -> ChainPendulum.Integrator:
        """La méthode d'intégration."""
        return self.__integrator

    def set_integrator(self, integrator: ChainPendulum.Integrator) -> None:
        """Change la méthode d'intégration des pas suivants.

        Raises:
            ValueError: *integrator* n'est pas un `Integrator`.
        """
        self.__check_integrator(integrator)
        self.__integrator = integrator

    def set_dt(self, dt: float) -> None:
        """Change le pas de temps des pas suivants.

        Raises:
            ValueError: *dt* n'est pas strictement positif.
        """
        self.__check_positive("dt", dt)
        self.__dt = float(dt)

    @property
    def gravity(self) -> float:
        """L'accélération de la pesanteur g, en mètres par seconde carrée."""
        return self.__gravity

    def set_gravity(self, gravity: float) -> None:
        """Change la gravité en direct et corrige l'énergie de référence du saut d'énergie potentielle.

        L'énergie potentielle est proportionnelle à g : elle change d'un
        coup, sans que l'intégrateur y soit pour rien. E₀ change d'autant,
        et la dérive continue de ne mesurer que l'erreur du calcul.

        Raises:
            ValueError: *gravity* est négative ou n'est pas un nombre fini.
        """
        self.__check_non_negative("gravity", gravity)
        old_potential = self.__potential
        self.__gravity = float(gravity)
        self.__update_observables()
        self.__reference_energy += self.__potential - old_potential

    @property
    def damping(self) -> float:
        """Le coefficient de frottement b de chaque masse, en kilogrammes par seconde."""
        return self.__damping

    def set_damping(self, damping: float) -> None:
        """Change l'amortissement en direct.

        Raises:
            ValueError: *damping* est négatif ou n'est pas un nombre fini.
        """
        self.__check_non_negative("damping", damping)
        self.__damping = float(damping)

    # ====== private ======

    def __accelerations(self, theta: np.ndarray, omega: np.ndarray) -> np.ndarray:
        # The Lagrange equations, a linear system in the angular accelerations (see the class docstring).
        # difference[i, j] = theta[i] - theta[j], for every pair of segments at once.
        difference = theta[:, None] - theta[None, :]
        right = (-(self.__mu * np.sin(difference)) @ (omega * omega)
                 - self.__gravity / self.__length * self.__carried * np.sin(theta))
        # A viscous drag -b v on each mass adds exactly -(b / m) omega to each angular acceleration.
        return np.linalg.solve(self.__mu * np.cos(difference), right) - self.__damping / self.__mass * omega

    def __update_observables(self) -> None:
        # Node i hangs at the end of segments 0..i: its position and velocity are cumulative sums.
        length, mass = self.__length, self.__mass
        sin, cos = np.sin(self.__theta), np.cos(self.__theta)
        self.__x = length * np.cumsum(sin)
        self.__y = -length * np.cumsum(cos)
        vx = length * np.cumsum(cos * self.__omega)
        vy = length * np.cumsum(sin * self.__omega)
        self.__kinetic = 0.5 * mass * float(vx @ vx + vy @ vy)
        # Heights above the rest position, where node i hangs at -(i + 1) length.
        heights = self.__y + length * np.arange(1, self.__node_count + 1)
        self.__potential = mass * self.__gravity * float(heights.sum())

    def __chronological(self, buffer: np.ndarray) -> np.ndarray:
        """A read-only copy of *buffer* in chronological order, its last axis one step per column."""
        # Once the buffer is full, the oldest column is the one written next.
        if self.__count < self.HISTORY_CAPACITY:
            ordered = buffer[..., :self.__count].copy()
        else:
            ordered = np.concatenate((buffer[..., self.__slot:], buffer[..., :self.__slot]), axis=-1)
        ordered.flags.writeable = False
        return ordered

    def __record(self) -> None:
        energy = self.__kinetic + self.__potential
        reference = self.__reference_energy
        drift = (energy - reference) / reference if reference > 0.0 else 0.0
        # One column per step, written in the order of _SCALAR_FIELDS; the positions of every node beside.
        self.__history[:, self.__slot] = (self.__time, self.__kinetic, self.__potential, drift, self.__theta[0],
                                          self.__omega[0])
        self.__positions[0, :, self.__slot] = self.__x
        self.__positions[1, :, self.__slot] = self.__y
        self.__slot = (self.__slot + 1) % self.HISTORY_CAPACITY
        self.__count = min(self.__count + 1, self.HISTORY_CAPACITY)

    # The arguments are checked in the caller's thread, where an error is easy to trace.
    # "not x > 0.0" rejects NaN too: every comparison with NaN is False.

    def __check_node_count(self, node_count: int) -> None:
        if isinstance(node_count, bool) or not isinstance(node_count, int) \
                or not 1 <= node_count <= self.MAX_NODE_COUNT:
            raise ValueError(f"node_count must be an int from 1 to {self.MAX_NODE_COUNT}, got {node_count!r}")

    @staticmethod
    def __check_positive(name: str, value: float) -> None:
        if not (value > 0.0 and math.isfinite(value)):
            raise ValueError(f"{name} must be a positive finite number, got {value!r}")

    @staticmethod
    def __check_non_negative(name: str, value: float) -> None:
        if not (value >= 0.0 and math.isfinite(value)):
            raise ValueError(f"{name} must be a non-negative finite number, got {value!r}")

    @staticmethod
    def __check_finite(name: str, value: float) -> None:
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number, got {value!r}")

    @staticmethod
    def __check_integrator(integrator: ChainPendulum.Integrator) -> None:
        if not isinstance(integrator, ChainPendulum.Integrator):
            raise ValueError(f"integrator must be a ChainPendulum.Integrator, got {integrator!r}")


_SCALAR_FIELDS: Final[tuple[str, ...]] = ("time", "kinetic", "potential", "drift", "theta1", "omega1")
"""The fields of the history with one value per step, in order: one row of the circular buffer each."""
