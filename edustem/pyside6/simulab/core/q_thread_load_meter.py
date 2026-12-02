"""Mesure de la charge du fil principal d'une application Qt : son temps de processeur et sa réactivité.

`QThreadLoadMeter` mesure tout le travail du fil de l'interface, quel qu'en
soit l'auteur : un mesureur unique par application, créé à la demande par
`QThreadLoadMeter.forCurrentThread`, que chaque lecteur partage.

Dépendances locales : aucune.
"""

from __future__ import annotations

import ctypes
import math
import sys
import time
from collections import deque
from collections.abc import Callable
from typing import Final

from PySide6.QtCore import QCoreApplication, QObject, Qt, QThread, QTimer, Slot


def _windowsCycleClock() -> Callable[[], float] | None:
    """L'horloge des cycles du fil appelant, en secondes, sous Windows ; ``None`` ailleurs ou si elle manque."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        from ctypes import wintypes
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            megahertz, _ = winreg.QueryValueEx(key, "~MHz")
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        currentThread = kernel32.GetCurrentThread
        currentThread.argtypes = ()
        currentThread.restype = wintypes.HANDLE
        queryCycles = kernel32.QueryThreadCycleTime
        queryCycles.argtypes = (wintypes.HANDLE, ctypes.POINTER(ctypes.c_uint64))
        queryCycles.restype = wintypes.BOOL
    except (ImportError, OSError, AttributeError):
        return None
    if not isinstance(megahertz, int) or megahertz <= 0:
        return None
    hertz = megahertz * 1e6

    def cycleClock() -> float:
        # A buffer per call: the clock may be read from several threads at once.
        cycles = ctypes.c_uint64()
        if not queryCycles(currentThread(), ctypes.byref(cycles)):
            raise OSError(ctypes.get_last_error(), "QueryThreadCycleTime failed")
        return cycles.value / hertz

    try:
        cycleClock()
    except OSError:
        return None
    return cycleClock


# The clock of QThreadLoadMeter.threadTime, chosen once, at import.
_PlatformThreadClock: Final[Callable[[], float]] = _windowsCycleClock() or time.thread_time


class QThreadLoadMeter(QObject):
    """Mesureur de la charge du fil principal : la part de son temps de processeur et la réactivité de sa boucle.

    Le fil de l'interface fait bien plus que ce qu'un programme compte
    lui-même : la mise en page, le dessin de tous les widgets, les minuteurs
    et les slots de chacun. Un widget qui ne mesure que ses propres appels ne
    voit pas ce travail. Le mesureur, lui, lit le temps de processeur du fil
    entier, Qt en C++ compris. Il ne dépend d'aucune bibliothèque de
    simulation : toute application Qt peut s'en servir.

    Un seul mesureur sert le fil principal. `forCurrentThread` le rend, et le
    crée au premier appel, enfant de l'application. Ses lecteurs partagent
    donc la même mesure : ::

        meter = QThreadLoadMeter.forCurrentThread()
        if meter.hasMeasure():
            print(f"{meter.load():.0%} of a core, blocked {meter.blockedRatio():.0%} of the time")

    .. rubric:: Ce qu'il mesure

    `load` est la part du temps passée à travailler par le fil : son temps de
    processeur (`threadTime`) rapporté au temps écoulé, de 0 à 1. Le
    sommeil et l'attente d'un verrou n'y comptent pas, puisque le fil ne
    consomme alors rien.

    `blockedRatio` et `longestBlock` disent la réactivité. Un minuteur
    témoin, réveillé toutes les `ProbeInterval` millisecondes, note de
    combien chaque réveil arrive en retard. Un retard de plus de 2 ms
    signale une boucle d'événements bloquée pendant tout ce retard.
    `blockedRatio` est la part du temps où la boucle n'a pas répondu ;
    `longestBlock`, le plus long de ces retards, en secondes. Un fil peut
    être bloqué sans travailler : il attend alors le verrou global de
    Python pendant qu'un autre fil s'en sert. Le témoin le voit, `load` non.

    Un blocage plus court que la période du témoin lui échappe en partie :
    `blockedRatio` mesure la réactivité, pas la charge. Le plus long blocage
    est juste, à une période près. C'est lui qui dit ce que l'utilisateur
    ressent.

    .. rubric:: La fenêtre

    Les trois mesures portent sur une fenêtre glissante de `Window`
    secondes, faite de quatre pas. Elles changent à la fin de chaque pas,
    donc toutes les demi-secondes, et restent figées entre deux pas. La
    première arrive une fenêtre entière après le début de la mesure ;
    avant, `hasMeasure` est faux et les mesures valent ``0``.

    L'horloge du temps de processeur est `threadTime`. Sous Windows, elle
    compte les cycles du fil : `time.thread_time` y est échantillonné, et
    ne voit presque pas un travail calé sur un minuteur. Dans le cyclotron
    du projet 2, elle donnait 5 à 9 % d'un cœur au lieu de 27 %.

    .. rubric:: Le témoin ne tourne que s'il est lu

    Le témoin coûte environ 2 % d'un cœur, et cent réveils par seconde. Il
    ne démarre donc qu'à la première lecture d'une mesure (`hasMeasure`,
    `load`, `blockedRatio`, `longestBlock`). Il s'arrête deux fenêtres
    après la dernière lecture, et la mesure s'efface : la lecture suivante
    repart de zéro. `isProbing` dit s'il tourne. Pendant qu'il tourne, son
    propre coût entre dans `load`.

    .. rubric:: Le fil mesuré

    Seul le fil principal est servi : `forCurrentThread` lève
    `RuntimeError` dans tout autre fil, et sans application. Le mesureur se
    lit depuis ce fil seulement : il y vit, et son témoin y tourne. Il
    disparaît avec l'application.

    Les horloges se remplacent à la construction, pour un test
    déterministe. Un test qui veut des mesures connues crée son mesureur,
    enfant de l'application, après avoir détruit celui qui existe :
    `forCurrentThread` rend alors le sien.

    L'exemple suppose une application Qt : sans elle, le témoin ne démarre
    pas.

    >>> now = [0.0]
    >>> meter = QThreadLoadMeter(clock=lambda: now[0], threadClock=lambda: 0.0)
    >>> meter.isProbing()
    False
    >>> meter.hasMeasure(), meter.load()
    (False, 0.0)
    >>> meter.isProbing()
    True

    See Also:
        `threadTime`, `QTimer`.
    """

    Window: Final[float] = 2.0
    """La durée de la fenêtre glissante des mesures, en secondes."""

    ProbeInterval: Final[int] = 10
    """La période du minuteur témoin, en millisecondes."""

    def __init__(self, parent: QObject | None = None, *, clock: Callable[[], float] = time.perf_counter,
                 threadClock: Callable[[], float] | None = None) -> None:
        """Construit un mesureur du fil où il vit, sans mesure, son témoin arrêté.

        Une application se sert plutôt de `forCurrentThread`, qui partage un
        seul mesureur entre tous ses lecteurs.

        Args:
            parent: Le parent Qt du mesureur.
            clock: L'horloge du temps écoulé, en secondes ; `time.perf_counter` par défaut.
            threadClock: L'horloge du temps de processeur du fil, en secondes ; ``None``, le défaut, pour
                `threadTime`.
        """
        super().__init__(parent)
        self.__clock: Callable[[], float] = clock
        self.__threadClock: Callable[[], float] = threadClock if threadClock is not None else self.threadTime
        self.__probeTimer: QTimer = QTimer(self)
        self.__probeTimer.setTimerType(Qt.TimerType.PreciseTimer)
        self.__probeTimer.setInterval(self.ProbeInterval)
        self.__probeTimer.timeout.connect(self.__takeSample)
        # One entry per closed step: elapsed time, thread time, blocked time, longest block, in seconds.
        self.__steps: deque[tuple[float, float, float, float]] = deque(maxlen=_StepsPerWindow)
        self.__hasMeasure: bool = False
        self.__load: float = 0.0
        self.__blockedRatio: float = 0.0
        self.__longestBlock: float = 0.0
        self.__lastRead: float = 0.0
        self.__lastWake: float = 0.0
        self.__stepStart: float = 0.0
        self.__stepThreadStart: float = 0.0
        self.__stepBlocked: float = 0.0
        self.__stepLongest: float = 0.0

    @staticmethod
    def threadTime() -> float:
        """Rend le temps de processeur du fil appelant, en secondes : l'horloge par défaut du mesureur.

        Seules les différences entre deux lectures dans le même fil ont un
        sens, comme avec `time.thread_time`.

        Sous Windows, c'est le compteur de cycles du fil
        (``QueryThreadCycleTime``), divisé par la fréquence nominale du
        processeur, lue une fois dans le registre (``~MHz``). Ce compteur
        avance à cette fréquence fixe pendant que le fil tourne, quelle que
        soit la vitesse réelle du cœur. `time.thread_time`, lui, n'y avance
        que par tics de 15,6 ms, et chaque tic compte entier pour le fil qui
        tourne à cet instant. Un travail calé sur un minuteur commence juste
        après un tic et finit avant le suivant : il n'est presque jamais
        compté. Ailleurs, ou si le compteur ou la fréquence manquent, c'est
        `time.thread_time`, précis à la nanoseconde.

        Returns:
            Le temps de processeur du fil appelant, en secondes, depuis une origine arbitraire.
        """
        return _PlatformThreadClock()

    @staticmethod
    def forCurrentThread() -> QThreadLoadMeter:
        """Rend le mesureur du fil principal, créé au premier appel, enfant de l'application.

        Returns:
            Le même mesureur à chaque appel, tant que l'application vit.

        Raises:
            RuntimeError: Il n'y a pas d'application, ou l'appel vient d'un autre fil que le fil principal.
        """
        application = QCoreApplication.instance()
        if application is None:
            raise RuntimeError("QThreadLoadMeter.forCurrentThread() needs a QCoreApplication")
        if not QThread.isMainThread():
            raise RuntimeError("QThreadLoadMeter.forCurrentThread() serves the main thread only")
        meter = application.findChild(QThreadLoadMeter, "", Qt.FindChildOption.FindDirectChildrenOnly)
        return meter if isinstance(meter, QThreadLoadMeter) else QThreadLoadMeter(application)

    # ====== API measures ======

    def hasMeasure(self) -> bool:
        """Vrai dès que la première fenêtre entière est mesurée ; démarre le témoin s'il est arrêté."""
        self.__follow()
        return self.__hasMeasure

    def load(self) -> float:
        """Rend la part du temps de processeur du fil sur la fenêtre, de 0 à 1 ; ``0`` sans mesure.

        La lecture démarre le témoin s'il est arrêté.
        """
        self.__follow()
        return self.__load

    def blockedRatio(self) -> float:
        """Rend la part du temps où la boucle d'événements n'a pas répondu, de 0 à 1 ; ``0`` sans mesure.

        Elle porte sur la fenêtre. La lecture démarre le témoin s'il est arrêté.
        """
        self.__follow()
        return self.__blockedRatio

    def longestBlock(self) -> float:
        """Rend le plus long blocage de la boucle d'événements sur la fenêtre, en secondes ; ``0`` sans mesure.

        La lecture démarre le témoin s'il est arrêté.
        """
        self.__follow()
        return self.__longestBlock

    def isProbing(self) -> bool:
        """Vrai tant que le minuteur témoin tourne, de la première lecture à deux fenêtres après la dernière."""
        return self.__probeTimer.isActive()

    # ====== private ======

    def __follow(self) -> None:
        self.__lastRead = self.__clock()
        if not self.__probeTimer.isActive():
            self.__lastWake = self.__stepStart = self.__lastRead
            self.__stepThreadStart = self.__threadClock()
            self.__stepBlocked = self.__stepLongest = 0.0
            self.__probeTimer.start()

    @Slot()
    def __takeSample(self) -> None:
        now = self.__clock()
        lateness = now - self.__lastWake - self.ProbeInterval / 1000.0
        self.__lastWake = now
        if lateness > _LatenessTolerance:
            self.__stepBlocked += lateness
            self.__stepLongest = max(self.__stepLongest, lateness)
        if now - self.__lastRead >= 2.0 * self.Window:
            self.__stopProbing()
            return
        elapsed = now - self.__stepStart
        if elapsed < self.Window / _StepsPerWindow:
            return
        threadNow = self.__threadClock()
        self.__steps.append((elapsed, threadNow - self.__stepThreadStart, self.__stepBlocked, self.__stepLongest))
        self.__stepStart, self.__stepThreadStart = now, threadNow
        self.__stepBlocked = self.__stepLongest = 0.0
        if len(self.__steps) == _StepsPerWindow:
            # The steps follow one another from wake to wake: their elapsed times add up to the whole window, and the
            # blocked time, a part of the gaps between wakes, never exceeds it.
            total = math.fsum(step[0] for step in self.__steps)
            self.__load = min(max(math.fsum(step[1] for step in self.__steps) / total, 0.0), 1.0)
            self.__blockedRatio = min(math.fsum(step[2] for step in self.__steps) / total, 1.0)
            self.__longestBlock = max(step[3] for step in self.__steps)
            self.__hasMeasure = True

    def __stopProbing(self) -> None:
        self.__probeTimer.stop()
        self.__steps.clear()
        self.__hasMeasure = False
        self.__load = self.__blockedRatio = self.__longestBlock = 0.0


# The sliding window is made of this many steps: the measures change at the end of each one.
_StepsPerWindow = 4

# A wake of the probe later than this, in seconds, counts as a blocked event loop: below it, a free loop jitters.
_LatenessTolerance = 0.002
