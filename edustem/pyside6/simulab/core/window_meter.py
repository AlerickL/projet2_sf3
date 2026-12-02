"""Mesure d'une cadence et d'une charge par fenêtres de temps successives, sans aucun code Qt.

`WindowMeter` ne fait pas partie du contrat d'une simulation : le moteur et
le panneau de commande s'en servent.

Dépendances locales : aucune.
"""

from __future__ import annotations

import time
from collections.abc import Callable


class WindowMeter:
    """Mesure une cadence et une charge sur des fenêtres de temps successives.

    Chaque appel à `add` compte des événements et du temps de travail dans
    la fenêtre courante. Les fenêtres se suivent sans se chevaucher : elles
    ne glissent pas. Le premier `add` qui arrive après la durée d'une
    fenêtre la ferme. La cadence (événements par seconde) et la charge
    (part du temps mur passée à travailler) se calculent alors sur le temps
    réellement écoulé, puis restent figées jusqu'à la fermeture suivante.
    Une mesure change donc par sauts, au plus une fois par fenêtre, et
    décrit la fenêtre précédente. Sans `add`, la fenêtre reste ouverte et
    la dernière mesure ne change pas. Une instance n'est utilisée que par un
    seul fil : elle n'a pas de verrou.

    Args:
        window: durée d'une fenêtre, en secondes, strictement positive.
        clock: horloge en secondes ; `time.perf_counter` par défaut. Les tests
            en fournissent une autre pour être déterministes.

    >>> now = [0.0]
    >>> meter = WindowMeter(0.5, clock=lambda: now[0])
    >>> now[0] = 0.25; meter.add(0.05, 10)
    >>> meter.rate
    0.0
    >>> now[0] = 0.5; meter.add(0.05, 10)
    >>> meter.rate, round(meter.load, 6)
    (40.0, 0.2)
    """

    def __init__(self, window: float = 0.5, clock: Callable[[], float] = time.perf_counter) -> None:
        if not window > 0.0:
            raise ValueError(f"window must be positive, got {window!r}")
        self.__window: float = window
        self.__clock: Callable[[], float] = clock
        self.__rate: float = 0.0
        self.__load: float = 0.0
        self.__start: float = 0.0
        self.__count: int = 0
        self.__busy: float = 0.0
        self.restart()

    @property
    def window(self) -> float:
        """Durée d'une fenêtre, en secondes."""
        return self.__window

    @property
    def rate(self) -> float:
        """Événements par seconde sur la dernière fenêtre complète, 0 avant la première."""
        return self.__rate

    @property
    def load(self) -> float:
        """Part du temps mur passée à travailler sur la dernière fenêtre complète, de 0 à 1.

        Mesurée en temps mur, elle compte aussi l'attente du verrou global de
        Python : la somme des charges de deux fils peut dépasser 1.
        """
        return self.__load

    def restart(self) -> None:
        """Commence une nouvelle fenêtre, sans effacer la dernière mesure."""
        self.__start = self.__clock()
        self.__count = 0
        self.__busy = 0.0

    def reset(self) -> None:
        """Efface les mesures et commence une nouvelle fenêtre."""
        self.__rate = 0.0
        self.__load = 0.0
        self.restart()

    def add(self, busy: float, count: int = 1) -> None:
        """Ajoute `count` événements et `busy` secondes de travail à la fenêtre courante."""
        self.__count += count
        self.__busy += busy
        elapsed = self.__clock() - self.__start
        if elapsed >= self.__window:
            self.__rate = self.__count / elapsed
            self.__load = min(self.__busy / elapsed, 1.0)
            self.restart()
