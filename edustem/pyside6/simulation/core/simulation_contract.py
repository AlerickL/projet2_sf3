"""Contrat d'une simulation exécutée par le moteur, sans aucun code Qt.

`Simulation` est ce qu'une simulation implémente. `Snapshot` est ce que le
moteur publie vers l'interface. `frozen_copy` rend un tableau numpy sûr à
partager entre deux fils. Ce module se teste sans `QApplication`.

Dépendances locales : aucune.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np


class Simulation[S](ABC):
    """Le contrat qu'une simulation implémente pour être exécutée par `QSimulationEngine`.

    Une simulation fait avancer un état dans le temps, pas après pas. Le
    moteur l'exécute dans son propre fil, pour que l'interface reste
    fluide pendant le calcul. Ce contrat sépare les deux mondes : la
    simulation ne contient aucun code Qt, et l'interface ne l'appelle jamais
    directement. L'interface lit des instantanés, reçus par
    `QSimulationEngine.snapshotReady`, et demande ses modifications par
    `QSimulationEngine.modify`.

    Le paramètre de type *S* est le type de l'état figé que rend
    `frozen_state`. Le moteur l'emballe dans un instantané, un `Snapshot`,
    avec l'horloge et les mesures.

    .. rubric:: Les règles du contrat

    `dt` ne change que par `QSimulationEngine.modify`, entre deux tics. Le
    moteur le relit au début de chaque tic, et s'en sert pour tous les pas
    de ce tic. `reset` remet l'état à son point de départ. Les réglages
    changés par `QSimulationEngine.modify` restent : une simulation de
    balles dont on a changé le nombre repart avec ce nombre. `step` ne fait aucune entrée ni sortie, et
    profite de numpy pour traiter tous les éléments d'un coup. Il rend
    toujours la main : le moteur ne peut pas interrompre un pas en cours.

    `frozen_state` copie et ne calcule pas. Il rend un objet figé : une classe
    de données déclarée avec ``@dataclass(frozen=True)``, dont les tableaux
    viennent de `frozen_copy`. L'interface lit cet objet dans son fil
    pendant que la simulation continue d'avancer dans le sien.

    .. rubric:: Vérifier une simulation

    `check_simulation` exécute quelques pas et rend la liste des règles
    enfreintes. On l'appelle dans les tests de la simulation, qui suivent
    ainsi le contrat sans en recopier les règles.

    See Also:
        `Snapshot`, `QSimulationEngine`, `check_simulation`.
    """

    @property
    @abstractmethod
    def dt(self) -> float:
        """Le pas de temps simulé d'un pas, en secondes, strictement positif."""

    @abstractmethod
    def reset(self) -> None:
        """Remet l'état à son point de départ. Les réglages changés par `QSimulationEngine.modify` restent.

        Un état tiré au hasard recrée son générateur avec la même graine,
        par exemple ``np.random.default_rng(seed)`` : chaque
        réinitialisation tire alors le même état initial. Sinon,
        `check_simulation` signale que `reset` n'a pas restauré l'état
        initial.
        """

    @abstractmethod
    def step(self) -> None:
        """Avance la simulation de `dt`."""

    @abstractmethod
    def frozen_state(self) -> S:
        """Rend l'état figé : une copie immuable de l'état, sûre à lire depuis un autre fil."""


@dataclass(frozen=True)
class Snapshot[S]:
    """Ce que le moteur publie vers l'interface après un ou plusieurs pas.

    Un instantané réunit l'état figé de la simulation, son horloge et les
    mesures du moteur. Il est figé, comme l'état qu'il porte : l'interface
    le garde aussi longtemps qu'elle veut, sans copie. Le moteur le livre
    par `QSimulationEngine.snapshotReady`.

    .. rubric:: L'horloge et les mesures

    `time` et `step_count` repartent de zéro à chaque réinitialisation du
    moteur. Le moteur accumule `time` pas à pas : il reste juste même si
    `dt` change en cours de route. Les mesures (`steps_per_second`,
    `compute_load`, `copy_load`) portent sur la dernière fenêtre de mesure
    complète, et valent ``0`` avant la première. `lagging` signale un
    moteur qui n'arrive pas à suivre la vitesse demandée.

    See Also:
        `Simulation`, `frozen_copy`, `QSimulationEngine`.
    """

    time: float
    """Le temps simulé depuis la dernière réinitialisation, en secondes."""
    step_count: int
    """Le nombre de pas calculés depuis la dernière réinitialisation."""
    dt: float
    """Le pas de temps simulé lu au moment de la publication, en secondes."""
    state: S
    """L'état figé rendu par `Simulation.frozen_state`."""
    steps_per_second: float = 0.0
    """Les pas calculés par seconde, mesurés par le moteur."""
    lagging: bool = False
    """Vrai si le dernier tic n'a pas pu calculer tous les pas dus."""
    compute_load: float = 0.0
    """La part du temps du fil du moteur passée à calculer, de 0 à 1."""
    copy_load: float = 0.0
    """La part du temps du fil du moteur passée à copier l'état, de 0 à 1."""


def frozen_copy(array: np.ndarray) -> np.ndarray:
    """Rend une copie en lecture seule d'un tableau numpy.

    La copie est indépendante de l'original : la simulation peut continuer
    à modifier son tableau pendant que l'interface lit la copie. C'est
    l'outil de `Simulation.frozen_state`.

    >>> import numpy as np
    >>> original = np.zeros(3)
    >>> copy = frozen_copy(original)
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
