"""Contrat d'une simulation exécutée par le moteur, sans aucun code Qt.

`Simulation` est ce qu'une simulation implémente. `Snapshot` est ce que le
moteur publie vers l'interface. `EngineConfig` réunit la configuration du
moteur, et `DeliveryPolicy` en nomme les flux de livraison. `frozenCopy`
rend un tableau numpy sûr à partager entre deux fils. `periodForRate`
convertit une fréquence en période. `parametersToDict`,
`parametersFromDict` et `needsReset` servent les paramètres d'une
simulation : leur fichier et leur effet. Ce module se teste sans
`QApplication`.

Dépendances locales : aucune.
"""

from __future__ import annotations

import dataclasses
import math
import numbers
import types
import typing
import weakref
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any, ClassVar, final

import numpy as np


class Simulation[S, P = None](ABC):
    """Le contrat qu'une simulation implémente pour être exécutée par `QSimulationEngine`.

    Une simulation fait avancer un état dans le temps, pas après pas. Le
    moteur l'exécute dans son propre fil, pour que l'interface reste
    fluide pendant le calcul. Ce contrat sépare les deux mondes : la
    simulation ne contient aucun code Qt, et l'interface ne l'appelle jamais
    directement. L'interface lit des instantanés, reçus par
    `QSimulationEngine.snapshotReady`, et demande ses changements au moteur.

    Le paramètre de type *S* est le type de l'état figé que rend
    `frozenState`. Le moteur l'emballe dans un instantané, un `Snapshot`,
    avec l'horloge et les mesures. Le paramètre de type *P* est le type des
    paramètres de la simulation. Sans *P*, la simulation n'a pas de
    paramètres : ``Simulation[ClockHandState]``.

    La docstring de chaque méthode commence par sa sorte :
    **Abstraite.** (à écrire), **Redéfinissable.** (un défaut existe) ou
    **Fournie.** (à appeler sans la redéfinir).

    .. rubric:: Les règles du contrat

    `dt` ne change qu'entre deux tics : par un paramètre, ou par
    `QSimulationEngine.modify`. Le moteur le relit au début de chaque tic,
    et s'en sert pour tous les pas de ce tic. `reset` remet l'état à son
    point de départ, selon les paramètres en vigueur. `step` ne fait aucune
    entrée ni sortie, et profite de numpy pour traiter tous les éléments
    d'un coup. Il rend toujours la main : le moteur ne peut pas interrompre
    un pas en cours.

    `finished` signale une simulation arrivée à sa fin, comme un projectile
    qui touche sa cible. Le moteur la lit après chaque pas : il s'arrête
    au pas qui l'a rendue vraie et n'en calcule plus aucun. Elle reste
    vraie jusqu'au prochain `reset`. Facultative, elle est fausse par
    défaut : une simulation sans fin ne la redéfinit pas.

    `frozenState` copie et ne calcule pas. Il rend l'état figé, l'objet de
    la rubrique suivante.

    .. rubric:: L'état figé

    L'état figé est ce que l'interface voit de la simulation. `frozenState`
    le construit, le moteur l'emballe dans un `Snapshot`, et la vue le lit
    dans ``snapshot.state``. Elle le lit dans le fil de l'interface, pendant
    que la simulation continue d'avancer dans le sien. Il se déclare dans
    une classe de données figée, ``@dataclass(frozen=True)`` : chaque appel
    de `frozenState` en construit une instance neuve.

    Figé veut dire qu'aucune écriture ne l'atteint, ni de l'interface ni de
    la simulation. ``frozen=True`` refuse l'affectation d'un champ, mais
    pas l'écriture dans un tableau numpy. Chaque tableau passe donc par
    `frozenCopy`, qui le copie et le met en lecture seule. La règle vaut à
    toute profondeur, par exemple dans un historique, une autre classe de
    données figée rangée dans un champ. Les autres champs sont immuables
    d'eux-mêmes : un nombre, une chaîne, un ``tuple`` de nombres.

    `frozenState` copie et ne calcule pas. Le moteur l'appelle dans son fil
    à chaque instantané qu'il publie, et sa durée compte dans
    `Snapshot.copyLoad`. Deux appels de suite rendent deux états égaux, et
    un état rendu ne change plus quand la simulation avance. Deux états ne
    partagent aucun tableau, ni entre eux, ni avec la simulation.
    `checkSimulation` vérifie ces règles.

    L'état porte ce dont l'interface a besoin, et rien de plus. La vue ne
    fait aucune physique : une grandeur que le pas calcule déjà, comme une
    force ou une tension, est un champ, car la copier coûte moins que la
    recalculer. Une grandeur que le pas ne calcule pas, mais qui se combine
    des champs sans physique, comme une énergie totale ou un nombre
    d'éléments, est une propriété ou une méthode de la classe de données.
    Elle se calcule alors dans le fil de l'interface. Un paramètre dont la
    vue a besoin se lit dans `Snapshot.parameters`, qui porte ceux du pas
    livré. L'état le porte aussi s'il sert à une de ses propriétés.

    Chaque champ a une docstring qui dit son unité, son repère et, pour un
    tableau, sa forme : ``(N, 2)`` pour N positions dans le plan, une ligne
    par élément. Son nom est en camelCase, comme celui d'un paramètre.

    .. rubric:: Les paramètres

    Les paramètres d'une simulation définissent l'expérience : un nombre
    d'éléments, une gravité, une graine. Ils se déclarent dans une classe de
    données figée, ``@dataclass(frozen=True)``, dont chaque champ a un
    défaut : ``P()`` donne les paramètres par défaut. Un champ s'annote
    ``bool``, ``int``, ``float``, ``str``, une énumération (`Enum`) ou un
    ``tuple`` de ces types, et sa valeur a exactement ce type : un réel
    s'écrit ``0.0``, jamais ``0``. Son nom est en camelCase : c'est la clé
    du fichier (`parametersToDict`). Une constante de la classe de données
    s'annote ``ClassVar``, qui ne crée pas de champ. ``__post_init__``
    vérifie le domaine de chaque champ et les liens entre champs, sans rien
    convertir, et lève `ValueError` avec un message qui nomme le champ.

    Le domaine d'un champ égale la plage du widget qui le règle : une borne
    se déclare dans la classe de données, en ``ClassVar``
    (``MaxDamping: ClassVar[float] = 10.0``), et sert aux deux. Sans elle,
    un fichier ferait tourner la simulation à une valeur que l'écran ne peut
    pas montrer. Un choix fermé, comme une méthode d'intégration, est une
    énumération imbriquée dans la classe de données ; le fichier porte le
    nom du membre. Un champ est dans l'unité du modèle, le SI ou des
    radians, que dit sa docstring, avec son domaine. Le pas `dt` peut être
    un paramètre en direct : la propriété rend alors ``self.parameters().dt``.

    Un champ marqué ``field(default=..., metadata={"reset": True})`` recrée
    l'état quand il change : le moteur réinitialise alors la simulation
    (`needsReset`). Un champ sans cette marque est en direct : la
    simulation le lit à chaque pas, et son changement s'applique au pas
    suivant.

    Le constructeur d'une simulation avec paramètres prend ses paramètres,
    avec le défaut de leur classe, et appelle ``super().__init__(parameters)``
    en premier : ::

        def __init__(self, parameters: SpringParameters = SpringParameters()) -> None:
            super().__init__(parameters)
            self.reset()

    La simulation lit ses paramètres par `parameters`, dans `reset`, `step`,
    `frozenState` et `dt`, sans en garder de copie : seul le moteur les
    change (`QSimulationEngine.setParameters`), entre deux tics. Une
    simulation sans paramètres n'appelle pas forcément
    ``super().__init__()`` : `parameters` rend alors ``None``.

    .. rubric:: La configuration proposée

    `engineConfig` propose au moteur sa vitesse et la période de son tic,
    par exemple un tic de 60 Hz pour suivre l'horloge. Le moteur la lit une
    fois, à sa construction : c'est sa configuration par défaut.

    .. rubric:: Vérifier une simulation

    `checkSimulation` exécute quelques pas et rend la liste des règles
    enfreintes. On l'appelle dans les tests de la simulation, qui suivent
    ainsi le contrat sans en recopier les règles. Son argument *changes*
    change quelques paramètres, aux noms des champs : il vérifie alors que
    la simulation suit ses paramètres sans en garder de copie.

    .. rubric:: Un exemple complet : le ressort amorti

    Une masse au bout d'un ressort, freinée par un amortissement. L'étirement
    de départ recrée l'état ; l'amortissement s'applique en direct. Les
    paramètres, l'état figé et la simulation, où un commentaire tient lieu
    de la docstring de chaque champ et de chaque constante : ::

        @dataclass(frozen=True)
        class SpringParameters:
            MaxStretch: ClassVar[float] = 0.5  # m
            MaxDamping: ClassVar[float] = 10.0  # 1/s

            # The stretch at the start, in metres, from -MaxStretch to MaxStretch: it recreates the state.
            initialStretch: float = field(default=0.2, metadata={"reset": True})
            # The damping, in 1/s, from 0 to MaxDamping: live.
            damping: float = 0.1

            def __post_init__(self) -> None:
                if not (math.isfinite(self.initialStretch) and abs(self.initialStretch) <= self.MaxStretch):
                    raise ValueError(f"initialStretch must be within ±{self.MaxStretch} m, "
                                     f"got {self.initialStretch!r}")
                if not 0.0 <= self.damping <= self.MaxDamping:
                    raise ValueError(f"damping must be between 0 and {self.MaxDamping}, got {self.damping!r}")


        @dataclass(frozen=True)
        class SpringState:
            position: float  # m, from the rest
            velocity: float  # m/s


        class Spring(Simulation[SpringState, SpringParameters]):
            TimeStep: Final[float] = 0.001  # s
            Stiffness: Final[float] = 40.0  # the stiffness over the mass, in 1/s²

            def __init__(self, parameters: SpringParameters = SpringParameters()) -> None:
                super().__init__(parameters)
                self.__position: float = 0.0
                self.__velocity: float = 0.0
                self.reset()

            @property
            @override
            def dt(self) -> float:
                return self.TimeStep

            @override
            def engineConfig(self) -> EngineConfig:
                # A paced tick: the simulation follows the clock at the speed ×1.
                return EngineConfig(tickPeriod=periodForRate(60.0))

            @override
            def reset(self) -> None:
                self.__position = self.parameters().initialStretch
                self.__velocity = 0.0

            @override
            def step(self) -> None:
                # Read at each step: a new damping applies at the next one.
                damping = self.parameters().damping
                acceleration = -self.Stiffness * self.__position - damping * self.__velocity
                self.__velocity += acceleration * self.TimeStep
                self.__position += self.__velocity * self.TimeStep

            @override
            def frozenState(self) -> SpringState:
                return SpringState(self.__position, self.__velocity)

    Ses tests : ::

        self.assertEqual(checkSimulation(Spring(), changes={"initialStretch": -0.1, "damping": 0.5}), [])
        with self.assertRaises(ValueError):
            SpringParameters(initialStretch=1.0)
        self.assertTrue(needsReset(SpringParameters(), SpringParameters(initialStretch=0.1)))

    Son panneau, dans Simulab, est l'exemple de `QSimulationPanel`.

    See Also:
        `Snapshot`, `EngineConfig`, `QSimulationEngine`, `checkSimulation`, `needsReset`.
    """

    # Read by parameters() when no constructor stored any: a simulation without parameters needs no super().__init__().
    __parameters: Any = None

    def __init__(self, parameters: P | None = None) -> None:
        """Construit une simulation qui retient ses *parameters*.

        Une simulation avec paramètres l'appelle en premier, dans son propre
        constructeur : ``super().__init__(parameters)``.

        Args:
            parameters: Les paramètres de la simulation, une classe de
                données figée ; ``None`` pour une simulation sans paramètres.
        """
        self.__parameters = parameters

    @property
    @abstractmethod
    def dt(self) -> float:
        """**Abstraite.** Le pas de temps simulé d'un pas, en secondes, strictement positif."""

    @abstractmethod
    def reset(self) -> None:
        """**Abstraite.** Remet l'état à son point de départ, selon les paramètres en vigueur.

        Un état tiré au hasard recrée son générateur avec la même graine,
        par exemple ``np.random.default_rng(seed)`` : chaque
        réinitialisation tire alors le même état initial. Sinon,
        `checkSimulation` signale que `reset` n'a pas restauré l'état
        initial. `reset` ne change pas les paramètres.
        """

    @abstractmethod
    def step(self) -> None:
        """**Abstraite.** Avance la simulation de `dt`, sans changer ses paramètres."""

    @property
    def finished(self) -> bool:
        """**Redéfinissable.** Vrai quand la simulation est arrivée à sa fin, après quoi le moteur ne l'avance plus.

        Faux par défaut. Une simulation qui a une fin redéfinit cette
        propriété. `step` la rend vraie au pas qui termine la simulation, et
        `reset` la rend de nouveau fausse. Elle lit l'état sans rien
        calculer, comme `dt`.
        """
        return False

    @abstractmethod
    def frozenState(self) -> S:
        """**Abstraite.** Rend l'état figé : une copie immuable de l'état, sûre à lire depuis un autre fil."""

    @final
    def parameters(self) -> P:
        """**Fournie.** Rend les paramètres en vigueur, sans copie : ils sont figés.

        Une simulation sans paramètres rend ``None``. Seul le moteur change
        les paramètres, entre deux tics : la simulation les relit donc là où
        elle s'en sert, au lieu d'en garder une copie.

        Returns:
            Les paramètres reçus par le constructeur ou appliqués depuis par
            le moteur ; ``None`` sans paramètres.

        Raises:
            RuntimeError: La simulation déclare un type de paramètres (*P*),
                mais son constructeur n'a pas encore appelé
                ``super().__init__(parameters)``.
        """
        parameters = self.__parameters
        if parameters is None:
            declared = _declaredParametersType(type(self))
            if declared is not None:
                raise RuntimeError(f"{type(self).__name__} declares parameters of type {declared.__name__}, but none "
                                   "were given: call super().__init__(parameters) first in __init__")
        return parameters

    def engineConfig(self) -> EngineConfig:
        """**Redéfinissable.** Rend la configuration du moteur que propose la simulation.

        Seuls `EngineConfig.speed` et `EngineConfig.tickPeriod` comptent : la
        livraison reste au défaut du moteur. Le moteur appelle cette méthode
        une fois, dans son constructeur. Elle ne lit pas l'état et ne dépend
        pas des paramètres. Par défaut : ``EngineConfig()``, un pas par tic,
        au plus vite. Pour suivre l'horloge à la vitesse ×1 : ::

            return EngineConfig(tickPeriod=periodForRate(60.0))

        Returns:
            La configuration proposée.
        """
        return EngineConfig()


@dataclass(frozen=True)
class Snapshot[S, P = None]:
    """Ce que le moteur publie vers l'interface après un ou plusieurs pas.

    Un instantané réunit l'état figé de la simulation, son horloge, ses
    paramètres et les mesures du moteur. Il est figé, comme l'état qu'il
    porte : l'interface le garde aussi longtemps qu'elle veut, sans copie.
    Le moteur le livre par `QSimulationEngine.snapshotReady`.

    .. rubric:: L'horloge et les mesures

    `time` et `stepCount` repartent de zéro à chaque réinitialisation du
    moteur. Le moteur accumule `time` pas à pas : il reste juste même si
    `dt` change en cours de route. Les mesures (`stepsPerSecond`,
    `computeLoad`, `copyLoad`) portent sur la dernière fenêtre de mesure
    complète, et valent ``0`` avant la première. `lagging` signale un
    moteur qui n'arrive pas à suivre la vitesse demandée. `finished` recopie
    `Simulation.finished` au moment de la publication : l'instantané de la
    fin porte l'état atteint au dernier pas.

    .. rubric:: Les paramètres

    `parameters` porte les paramètres en vigueur à la publication : ceux
    avec lesquels se calcule le pas suivant. Une vue qui dessine selon un
    paramètre le lit là, et non dans `QSimulationEngine.parameters`, qui
    peut déjà porter un changement pas encore appliqué.

    See Also:
        `Simulation`, `frozenCopy`, `QSimulationEngine`.
    """

    time: float
    """Le temps simulé depuis la dernière réinitialisation, en secondes."""
    stepCount: int
    """Le nombre de pas calculés depuis la dernière réinitialisation."""
    dt: float
    """Le pas de temps simulé lu au moment de la publication, en secondes."""
    state: S
    """L'état figé rendu par `Simulation.frozenState`."""
    stepsPerSecond: float = 0.0
    """Les pas calculés par seconde, mesurés par le moteur."""
    lagging: bool = False
    """Vrai si le dernier tic n'a pas pu calculer tous les pas dus."""
    computeLoad: float = 0.0
    """La part du temps du fil du moteur passée à calculer, de 0 à 1."""
    copyLoad: float = 0.0
    """La part du temps du fil du moteur passée à copier l'état, de 0 à 1."""
    finished: bool = False
    """Vrai si la simulation était finie à la publication (`Simulation.finished`)."""
    parameters: P = None  # type: ignore[assignment]
    """Les paramètres en vigueur à la publication (`Simulation.parameters`), ``None`` sans paramètres."""


class DeliveryPolicy(Enum):
    """La façon dont l'interface obtient ses instantanés, un champ de `EngineConfig`.

    `QSimulationEngine.DeliveryPolicy` en est un autre nom.
    """

    Lockstep = 0
    """Synchrone : un pas par tic, et le tic suivant attend que l'interface ait reçu l'instantané.

    Aucun pas n'est sauté, au prix de la vitesse : pour suivre un calcul pas à pas.
    """
    Latest = 1
    """Poussé : chaque tic dépose un instantané, et l'interface prend le dernier."""
    OnDemand = 2
    """Tiré : l'interface demande un instantané, et le fil du moteur le copie entre deux tics.

    L'état n'est copié que lorsque l'interface en a besoin. C'est le flux par défaut.
    """


@dataclass(frozen=True)
class EngineConfig:
    """La configuration du moteur : sa vitesse, la période de son tic et sa livraison.

    Une configuration réunit ce que règle le contrôle d'un moteur. Elle est
    figée : un changement passe par une copie,
    ``dataclasses.replace(config, speed=2.0)``. Deux configurations dont
    les champs sont égaux sont égales, et une configuration se range dans
    un ensemble. La construction valide chaque champ et range un entier
    donné à `speed` en réel.

    Elle sert à trois niveaux. ``EngineConfig()`` est le défaut absolu. Une
    simulation propose sa vitesse et son tic par `Simulation.engineConfig`,
    et le moteur en fait sa configuration par défaut
    (`QSimulationEngine.defaultConfig`). `QSimulationEngine.config` rend la
    configuration actuelle, que change `QSimulationEngine.setConfig`.

    .. rubric:: Le tic

    Avec une période de tic non nulle, le moteur calcule à chaque tic les
    pas dus au temps écoulé multiplié par la vitesse, quel que soit `Simulation.dt` :
    la simulation suit l'horloge. Un tic de 60 Hz, ``periodForRate(60.0)``
    soit 17 ms, convient à presque toute simulation qui doit suivre
    l'horloge. Une période de ``0`` calcule un seul pas par tic, au plus
    vite, sans tenir compte de l'horloge ni de la vitesse.

    See Also:
        `QSimulationEngine`, `Simulation.engineConfig`, `periodForRate`.
    """

    DefaultDeliveryPeriod: ClassVar[int] = 16
    """La période de livraison par défaut, en millisecondes."""

    speed: float = 1.0
    """Les secondes simulées par seconde réelle, finies, nulles ou positives ; ne compte que si le tic a une période."""
    tickPeriod: int = 0
    """L'intervalle entre deux tics, en millisecondes, nul ou positif ; ``0`` pour un pas par tic, au plus vite."""
    deliveryPeriod: int = DefaultDeliveryPeriod
    """L'intervalle entre deux livraisons d'un instantané à l'interface, en millisecondes ; ``0`` pour livrer au plus vite."""
    deliveryPolicy: DeliveryPolicy = DeliveryPolicy.OnDemand
    """La façon dont l'interface obtient ses instantanés."""

    def __post_init__(self) -> None:
        """Valide chaque champ, et range en réel une vitesse donnée en entier.

        Raises:
            TypeError: Un champ n'a pas le type attendu (un booléen n'est ni un réel ni un entier).
            ValueError: Une vitesse négative, infinie ou NaN, ou une période négative.
        """
        speed: Any = self.speed
        if isinstance(speed, bool) or not isinstance(speed, numbers.Real):
            raise TypeError(f"speed must be a real number, got {speed!r}")
        if not (math.isfinite(speed) and speed >= 0.0):
            raise ValueError(f"speed must be finite and not negative, got {speed!r}")
        object.__setattr__(self, "speed", float(speed))
        for name in ("tickPeriod", "deliveryPeriod"):
            value: Any = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError(f"{name} must be an int, in milliseconds, got {value!r}")
            if value < 0:
                raise ValueError(f"{name} must not be negative, got {value!r}")
        if not isinstance(self.deliveryPolicy, DeliveryPolicy):
            raise TypeError(f"deliveryPolicy must be a DeliveryPolicy, got {self.deliveryPolicy!r}")


def frozenCopy(array: np.ndarray) -> np.ndarray:
    """Rend une copie en lecture seule d'un tableau numpy.

    La copie est indépendante de l'original : la simulation peut continuer
    à modifier son tableau pendant que l'interface lit la copie. C'est
    l'outil de `Simulation.frozenState`.

    >>> import numpy as np
    >>> original = np.zeros(3)
    >>> copy = frozenCopy(original)
    >>> original[0] = 1.0
    >>> float(copy[0]), copy.flags.writeable
    (0.0, False)

    Args:
        array: le tableau à copier.

    Returns:
        Une copie dont l'attribut ``flags.writeable`` est faux.
    """
    copy = np.array(array, copy=True)
    copy.flags.writeable = False
    return copy


def periodForRate(hertz: float) -> int:
    """Rend la période d'une fréquence, en millisecondes arrondies.

    C'est la valeur à donner à `EngineConfig.tickPeriod` ou à
    `EngineConfig.deliveryPeriod` pour une fréquence voulue. Une fréquence
    nulle ou négative rend ``0``.

    >>> periodForRate(60), periodForRate(120), periodForRate(0)
    (17, 8, 0)

    Args:
        hertz: La fréquence, en hertz.

    Returns:
        La période, en millisecondes entières ; ``0`` si *hertz* n'est pas positif.
    """
    return round(1000.0 / hertz) if hertz > 0.0 else 0


def parametersToDict(parameters: Any) -> dict[str, object]:
    """Rend les paramètres d'une simulation en dictionnaire, prêt pour un fichier JSON.

    Une clé par champ, dans l'ordre des champs. Un ``tuple`` devient une
    liste, et un membre d'une énumération son nom. Le dictionnaire passe
    tel quel à ``json.dumps(..., allow_nan=False)`` si les paramètres sont
    finis, et `parametersFromDict` le relit.

    >>> from dataclasses import dataclass
    >>> @dataclass(frozen=True)
    ... class BallParameters:
    ...     count: int = 10
    ...     masses: tuple[float, float] = (1.0, 2.0)
    >>> parametersToDict(BallParameters())
    {'count': 10, 'masses': [1.0, 2.0]}

    Args:
        parameters: Les paramètres, une instance de classe de données.

    Returns:
        Le dictionnaire des valeurs, aux noms des champs.

    Raises:
        TypeError: *parameters* n'est pas une instance de classe de données.
    """
    if not dataclasses.is_dataclass(parameters) or isinstance(parameters, type):
        raise TypeError(f"parameters must be a dataclass instance, got {parameters!r}")
    return {field.name: _exported(getattr(parameters, field.name)) for field in dataclasses.fields(parameters)}


def parametersFromDict[P](parameters: P, values: Mapping[str, object]) -> P:
    """Rend une copie des paramètres, dont les champs nommés par *values* changent.

    *values* peut être partiel : les champs absents gardent leur valeur.
    Chaque valeur se convertit selon l'annotation de son champ, comme celle
    d'un fichier JSON : un entier donné à un champ ``float`` devient un
    réel, une liste donnée à un champ ``tuple`` devient un tuple, le nom
    d'un membre donné à une énumération devient ce membre. Un booléen n'est
    jamais un nombre, et un réel n'est jamais un entier. La copie passe
    ensuite par ``__post_init__``, qui vérifie le domaine.

    >>> from dataclasses import dataclass
    >>> @dataclass(frozen=True)
    ... class FallParameters:
    ...     gravity: float = 9.81
    ...     count: int = 1
    >>> parametersFromDict(FallParameters(), {"gravity": 10})
    FallParameters(gravity=10.0, count=1)

    Args:
        parameters: Les paramètres de départ, une instance de classe de données figée.
        values: Les nouvelles valeurs, aux noms des champs.

    Returns:
        Les nouveaux paramètres, du même type que *parameters*.

    Raises:
        TypeError: *parameters* n'est pas une instance de classe de données,
            ou *values* n'est pas un dictionnaire.
        ValueError: Un nom de champ inconnu, une valeur d'un type refusé, ou
            un domaine refusé par ``__post_init__``. Le message commence par
            la clé en cause : ``"gravity: …"``.
    """
    if not dataclasses.is_dataclass(parameters) or isinstance(parameters, type):
        raise TypeError(f"parameters must be a dataclass instance, got {parameters!r}")
    if not isinstance(values, Mapping):
        raise TypeError(f"values must be a dict, got {values!r}")
    hints = _parameterHints(type(parameters))
    converted: dict[str, object] = {}
    for key, value in values.items():
        if not isinstance(key, str):
            raise ValueError(f"{key!r}: a parameter name is a string")
        if key not in hints:
            raise ValueError(f"{key}: {type(parameters).__name__} has no such parameter")
        try:
            converted[key] = _converted(value, hints[key])
        except ValueError as error:
            raise ValueError(f"{key}: {error}") from error
        except Exception as error:
            raise ValueError(f"{key}: {type(error).__name__}: {error}") from error
    try:
        return dataclasses.replace(parameters, **converted)  # type: ignore[type-var]
    except Exception as error:
        raise ValueError(f"{', '.join(converted) or 'parameters'}: {error}") from error


def needsReset(old: Any, new: Any) -> bool:
    """Vrai si passer des paramètres *old* aux paramètres *new* recrée l'état de la simulation.

    C'est le cas quand au moins un champ marqué ``metadata={"reset": True}``
    change de valeur. Un changement des seuls champs en direct ne recrée
    pas l'état. Deux fois ``None``, pour une simulation sans paramètres,
    rend faux.

    >>> from dataclasses import dataclass, field
    >>> @dataclass(frozen=True)
    ... class RoadParameters:
    ...     count: int = field(default=80, metadata={"reset": True})
    ...     slowdown: float = 0.25
    >>> needsReset(RoadParameters(), RoadParameters(slowdown=0.5)), needsReset(RoadParameters(), RoadParameters(count=8))
    (False, True)

    Args:
        old: Les paramètres en vigueur.
        new: Les paramètres qui les remplacent.

    Returns:
        Vrai si un champ marqué ``reset`` change.

    Raises:
        TypeError: *old* et *new* ne sont pas du même type, ou pas des instances de classe de données.
    """
    if type(old) is not type(new):
        raise TypeError(f"old and new must have the same type, got {type(old).__name__} and {type(new).__name__}")
    if old is None:
        return False
    if not dataclasses.is_dataclass(old) or isinstance(old, type):
        raise TypeError(f"parameters must be dataclass instances, got {old!r}")
    return any(field.metadata.get("reset") and getattr(old, field.name) != getattr(new, field.name)
               for field in dataclasses.fields(old))


def _assignParameters(simulation: Simulation[Any, Any], parameters: Any) -> None:
    """Retient *parameters* dans *simulation*, sans rien d'autre : ni validation, ni réinitialisation.

    Réservée au moteur, à `checkSimulation` et aux surfaces de transition
    des modèles ; jamais à un panneau ni à une simulation.

    Args:
        simulation: La simulation qui retient les paramètres.
        parameters: Les nouveaux paramètres, du type des siens.

    Raises:
        TypeError: La simulation n'a pas de paramètres, ou *parameters* n'est pas du type des siens.
    """
    current = simulation.parameters()
    if current is None:
        raise TypeError(f"{type(simulation).__name__} declares no parameters")
    if type(parameters) is not type(current):
        raise TypeError(f"parameters must be a {type(current).__name__}, got {type(parameters).__name__}")
    simulation._Simulation__parameters = parameters  # type: ignore[attr-defined]


def _parameterTypeProblems(parameters: Any) -> list[str]:
    """Chaque champ dont la valeur n'a pas exactement le type de son annotation, en une phrase.

    Les champs d'une annotation qui n'est pas permise sont laissés de côté :
    `checkSimulation` signale l'annotation elle-même.
    """
    hints = _parameterHints(type(parameters))
    problems: list[str] = []
    for name, hint in hints.items():
        value = getattr(parameters, name)
        if _isSupportedAnnotation(hint) and not _holdsExactly(value, hint):
            problem = (f"parameter {name!r} holds {value!r}, a {type(value).__name__}, but is annotated "
                       f"{_annotationName(hint)}")
            if hint is float and type(value) is int:
                problem += f": write {value}.0"
            problems.append(problem)
    return problems


_DeclaredParameterTypes: weakref.WeakKeyDictionary[type, type | None] = weakref.WeakKeyDictionary()
"""Le type des paramètres que déclare chaque classe de simulation, ``None`` sans paramètres."""

_ParameterHints: weakref.WeakKeyDictionary[type, dict[str, Any]] = weakref.WeakKeyDictionary()
"""Les annotations résolues des champs de chaque classe de paramètres."""

_Scalars: tuple[type, ...] = (bool, int, float, str)
"""Les types simples d'un paramètre, hors énumérations."""


def _declaredParametersType(simulationType: type) -> type | None:
    """Le second argument de ``Simulation[S, P]`` dans les bases d'origine de la classe, le long du MRO."""
    try:
        return _DeclaredParameterTypes[simulationType]
    except KeyError:
        pass
    declared: type | None = None
    for klass in simulationType.__mro__:
        bases = [base for base in types.get_original_bases(klass) if typing.get_origin(base) is Simulation]
        if bases:
            arguments = typing.get_args(bases[0])
            if len(arguments) == 2 and isinstance(arguments[1], type) and arguments[1] is not type(None):
                declared = arguments[1]
            break
    _DeclaredParameterTypes[simulationType] = declared
    return declared


def _parameterHints(parametersType: type) -> dict[str, Any]:
    """Les annotations résolues des champs d'une classe de paramètres, dans l'ordre des champs."""
    try:
        return _ParameterHints[parametersType]
    except KeyError:
        pass
    resolved = typing.get_type_hints(parametersType)
    hints = {field.name: resolved.get(field.name, Any) for field in dataclasses.fields(parametersType)}
    _ParameterHints[parametersType] = hints
    return hints


def _isScalarAnnotation(hint: Any) -> bool:
    """Vrai pour ``bool``, ``int``, ``float``, ``str`` et une énumération."""
    return hint in _Scalars or (isinstance(hint, type) and issubclass(hint, Enum))


def _isSupportedAnnotation(hint: Any) -> bool:
    """Vrai pour l'annotation d'un paramètre permis : un type simple, ou un tuple de types simples."""
    if typing.get_origin(hint) is tuple:
        arguments = typing.get_args(hint)
        if len(arguments) == 2 and arguments[1] is Ellipsis:
            return _isScalarAnnotation(arguments[0])
        return len(arguments) > 0 and all(_isScalarAnnotation(argument) for argument in arguments)
    return typing.get_origin(hint) is None and _isScalarAnnotation(hint)


def _holdsExactly(value: Any, hint: Any) -> bool:
    """Vrai si *value* a exactement le type de l'annotation permise *hint*, élément par élément pour un tuple."""
    if typing.get_origin(hint) is tuple:
        if type(value) is not tuple:
            return False
        arguments = typing.get_args(hint)
        if len(arguments) == 2 and arguments[1] is Ellipsis:
            return all(type(item) is arguments[0] for item in value)
        return len(value) == len(arguments) and all(type(item) is argument for item, argument in zip(value, arguments))
    return type(value) is hint


def _annotationName(hint: Any) -> str:
    """Le nom lisible d'une annotation : ``float``, ``tuple[float, ...]``, ``list[int]``."""
    if typing.get_origin(hint) is None and isinstance(hint, type):
        return hint.__name__
    return repr(hint).replace("typing.", "")


def _converted(value: object, hint: Any) -> object:
    """La valeur convertie selon l'annotation de son champ, comme celle d'un fichier JSON ; `ValueError` sinon."""
    if typing.get_origin(hint) is tuple:
        if not isinstance(value, (list, tuple)):
            raise ValueError(f"expected a list, got {value!r}")
        arguments = typing.get_args(hint)
        if len(arguments) == 2 and arguments[1] is Ellipsis:
            itemHints = (arguments[0],) * len(value)
        elif len(value) != len(arguments):
            raise ValueError(f"expected a list of {len(arguments)} values, got {len(value)}")
        else:
            itemHints = arguments
        items: list[object] = []
        for index, (item, itemHint) in enumerate(zip(value, itemHints)):
            try:
                items.append(_converted(item, itemHint))
            except ValueError as error:
                raise ValueError(f"[{index}]: {error}") from error
        return tuple(items)
    if hint is bool:
        if isinstance(value, (bool, np.bool_)):
            return bool(value)
        raise ValueError(f"expected true or false, got {value!r}")
    if hint is int:
        if isinstance(value, numbers.Integral) and not isinstance(value, bool):
            return int(value)
        raise ValueError(f"expected an integer, got {value!r}")
    if hint is float:
        if isinstance(value, numbers.Real) and not isinstance(value, bool):
            return float(value)
        raise ValueError(f"expected a number, got {value!r}")
    if hint is str:
        if isinstance(value, str):
            return value
        raise ValueError(f"expected a string, got {value!r}")
    if isinstance(hint, type) and issubclass(hint, Enum):
        if isinstance(value, hint):
            return value
        if isinstance(value, str) and value in hint.__members__:
            return hint[value]
        raise ValueError(f"expected one of {', '.join(hint.__members__)}, got {value!r}")
    raise ValueError(f"the annotation {_annotationName(hint)} is not allowed for a parameter")


def _exported(value: object) -> object:
    """Une valeur de paramètre pour un fichier JSON : un tuple en liste, un membre d'énumération par son nom."""
    if isinstance(value, Enum):
        return value.name
    if isinstance(value, (tuple, list)):
        return [_exported(item) for item in value]
    return value
