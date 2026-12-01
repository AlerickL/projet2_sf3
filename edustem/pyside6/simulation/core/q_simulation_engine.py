"""Moteur de simulation : une simulation exécutée dans un fil secondaire, pilotée depuis l'interface.

`QSimulationEngine` exécute une `Simulation` dans son propre fil et livre
ses instantanés à l'interface. Il ne connaît la simulation que par son
contrat. `periodForRate` convertit une fréquence en période, pour ses
réglages.

Dépendances locales : le contrat (`simulation_contract`) et les outils
partagés entre les fils (`snapshot_mailbox`, `window_meter`), tous sans Qt.
Le worker privé (`_QSimulationWorker`) vit dans le fil du moteur, et lui seul
touche la simulation. Il communique avec la façade par des signaux en file
d'attente et par une boîte à une case (`SnapshotMailbox`).
"""

from __future__ import annotations

import math
import numbers
import sys
import threading
import time
import traceback
from collections.abc import Callable
from enum import Enum
from functools import partial
from typing import Any, Final

import shiboken6
from PySide6.QtCore import (QCoreApplication, QMetaObject, QObject, Qt, QThread, QTimer, Signal, SignalInstance,
                            Slot, qWarning)

from .simulation_contract import Simulation, Snapshot
from .snapshot_mailbox import SnapshotMailbox
from .window_meter import WindowMeter


class QSimulationEngine[Sim: Simulation[Any]](QObject):
    """Le moteur qui exécute une `Simulation` dans un fil secondaire et livre ses instantanés à l'interface.

    Un calcul long, fait dans le fil de l'interface, gèle les fenêtres
    jusqu'à sa fin. Le moteur déplace donc la simulation dans un fil à lui,
    la fait avancer pas à pas et livre son état à l'interface par
    `snapshotReady`. L'interface pilote le moteur par des commandes
    (`start`, `pause`, `stepOnce`, `reset`) et le suit par ses signaux.
    Elle ne sait rien du fil : le moteur vit dans le fil de l'interface, et
    tous ses signaux y sont émis.

    La simulation n'est jamais appelée depuis le fil de l'interface. Ce que
    l'interface affiche vient des instantanés, et ce qu'elle change passe
    par `modify`. Un branchement minimal : ::

        engine = QSimulationEngine(MySimulation(), window)
        engine.snapshotReady.connect(view.showSnapshot)
        engine.start()

    .. rubric:: Les commandes et l'état de marche

    Les commandes sont des demandes, transmises au fil du moteur. Leur effet
    dépend de l'état de marche du moteur au moment où il les traite :

    .. list-table::
       :header-rows: 1

       * - Commande
         - `RunState.Stopped`
         - `RunState.Running`
         - `RunState.Error`
       * - `start`
         - passe à `RunState.Running`
         - ignorée
         - ignorée
       * - `pause`
         - ignorée
         - passe à `RunState.Stopped`, publie
         - ignorée
       * - `stepOnce`
         - un pas, publie
         - ignorée
         - ignorée
       * - `reset`
         - publie
         - passe à `RunState.Stopped`, publie
         - passe à `RunState.Stopped` si la réinitialisation réussit
       * - `modify`
         - appliquée, publie
         - appliquée entre deux tics
         - ignorée
       * - `modify` avec *reset* vrai
         - appliquée, réinitialise, publie
         - appliquée entre deux tics, réinitialise, passe à `RunState.Stopped`, publie
         - ignorée, sans réinitialisation

    « Publie » veut dire que le fil du moteur fige l'état de la simulation
    (`Simulation.frozen_state`) et l'emballe dans un instantané, qui part
    vers l'interface. `runState` rapporte l'état de marche atteint par le
    fil du moteur. Il suit une commande avec un tour de boucle d'événements
    de retard, et `runStateChanged` annonce chaque changement. Pour la même
    raison, l'instantané final d'une pause peut arriver juste avant
    `runStateChanged`.

    Une réinitialisation, par `reset` ou par `modify` avec *reset* vrai,
    émet aussi `simulationReset`. Seul ce signal en dit la cause : en
    marche, `runStateChanged` annonce le même passage à `RunState.Stopped`
    pour une pause et pour une réinitialisation, et rien du tout à l'arrêt.

    .. rubric:: Modifier la simulation

    `modify` reçoit une fonction et la fait exécuter par le fil du moteur,
    entre deux tics, jamais pendant les pas d'un tic : ::

        engine.modify(lambda simulation: simulation.set_mass(mass))

    La fonction s'exécute dans un autre fil. Elle ne capture donc que des
    variables locales, jamais un widget ni le moteur. Elle n'appelle aucune
    méthode du moteur. Une modification qui recrée l'état de la simulation
    demande l'option *reset* : ::

        engine.modify(lambda simulation: simulation.set_count(count), reset=True)

    Le moteur réinitialise alors la simulation et son horloge juste après la
    modification, sans aucun pas entre les deux. Sinon, le temps et le
    nombre de pas du moteur ne correspondent plus à l'état.

    Le paramètre de type *Sim* est la classe de la simulation, déduite de
    l'argument du constructeur. `modify` attend donc une fonction de cette
    classe : un vérificateur de types signale une méthode mal nommée avant
    l'exécution. `snapshotReady` et `lastSnapshot` restent des
    `Snapshot` sans type d'état précis.

    .. rubric:: Le tic et la vitesse

    Le tic fait avancer la simulation. À chaque période du tic
    (`setTickPeriod`), le moteur calcule les pas dus au temps écoulé,
    multiplié par la vitesse (`setSpeed`). La vitesse est le nombre de
    secondes simulées par seconde réelle. Le calcul d'un tic ne dépasse pas
    la période elle-même : les pas qui n'y tiennent pas sont abandonnés, et
    `Snapshot.lagging` le signale. Une période de ``0`` calcule un seul pas
    par tic, au plus vite, sans tenir compte de la vitesse.

    .. rubric:: La livraison des instantanés

    Un instantané fait deux étapes. Le fil du moteur le publie : il copie
    l'état et dépose la copie dans une boîte. Puis le moteur le livre :
    il l'émet par `snapshotReady`, dans le fil de l'interface.

    La livraison a son propre rythme, distinct du tic : la période de
    livraison (`setDeliveryPeriod`). C'est l'intervalle auquel le fil de
    l'interface relève la boîte et émet `snapshotReady` avec l'instantané
    en attente ; dans le flux tiré, il demande d'abord la copie au fil du
    moteur. Le flux synchrone l'ignore. Elle ne règle ni le calcul
    ni le rafraîchissement de l'écran : une vue redessine quand elle reçoit
    un instantané. Le moteur part à `DefaultDeliveryPeriod`, 16 ms, un peu
    moins que l'intervalle d'un écran à 60 Hz (16,7 ms) : une livraison
    plus fréquente ne se verrait pas. Une période de ``0`` livre au plus
    vite. `setDeliveryPolicy` choisit comment l'interface obtient
    ses instantanés, parmi les trois flux de `DeliveryPolicy`.

    Aucune livraison n'a lieu pendant l'appel d'une méthode du moteur. La
    première arrive au plus tôt au tour de boucle d'événements qui suit la
    construction. L'ordre entre le branchement de `snapshotReady` et les
    réglages ne compte donc pas, s'ils sont faits dans le même bloc de code :
    le slot reçoit l'état initial.

    Le moteur ne garde que le dernier instantané en attente. Une interface
    plus lente que le moteur ne reçoit donc jamais d'état périmé : les
    instantanés intermédiaires sont écrasés, jamais livrés en retard. Seul
    le flux `DeliveryPolicy.Lockstep` livre chaque pas. Chaque instantané
    reçu y est acquitté, et le pas suivant attend cet accusé de réception.
    Un `stepOnce` demandé avant l'accusé est ignoré.

    `deliveryRate` et `deliveryLoad` mesurent la livraison du côté de
    l'interface. Les mesures du fil du moteur voyagent dans chaque
    `Snapshot`.

    .. rubric:: Les erreurs

    Toute exception levée par la simulation fait passer le moteur à
    `RunState.Error`. `errorOccurred` porte alors la trace de l'exception, et
    `errorMessage` la garde. Seul `reset` sort de cet état.

    .. rubric:: L'arrêt

    `shutdown` arrête le moteur et son fil. Il est appelé de lui-même à la
    fin de l'application (`QCoreApplication.aboutToQuit`), si l'application
    existe à la construction du moteur. À la destruction du moteur, seul son
    fil est arrêté, sans signal. L'appeler dans le ``closeEvent`` de la fenêtre
    rend l'arrêt explicite. Le moteur ne peut pas interrompre un pas : un
    `Simulation.step` qui ne rend jamais la main bloque la fermeture.
    `shutDownChanged` annonce l'arrêt, même pour un moteur déjà arrêté, que
    `runStateChanged` ne signale pas.

    .. rubric:: Le mode sans fil

    Avec *threaded* faux, la simulation reste dans le fil de l'interface,
    pour la suivre au débogueur avec des points d'arrêt. Le comportement est
    le même. Mais un pas long gèle alors l'interface, et un tic au plus vite
    la ralentit aussi.

    Le mode se choisit à la construction et ne change plus. Changer de mode
    oblige à créer un autre moteur et à y recopier les réglages à la main :
    un réglage oublié serait perdu sans bruit.

    See Also:
        `Simulation`, `Snapshot`, `QSimulationControlPanel`.
    """

    class RunState(Enum):
        """L'état de marche du moteur, tel que l'atteint son fil."""

        Stopped = 0
        """Arrêté : aucun tic ne tourne. C'est l'état de marche initial, et celui qui suit `shutdown`."""
        Running = 1
        """En marche : les tics font avancer la simulation."""
        Error = 2
        """En erreur : la simulation a levé une exception. Seul `reset` en sort."""

    class DeliveryPolicy(Enum):
        """La façon dont l'interface obtient ses instantanés."""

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

    DefaultDeliveryPeriod: Final[int] = 16
    """La période de livraison d'un moteur neuf, en millisecondes.

    Un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms) : l'écran
    reçoit au moins un instantané par image, sans copie de l'état qu'il ne
    pourrait pas montrer.
    """

    snapshotReady = Signal(Snapshot, arguments=["snapshot"])
    """Émis avec chaque instantané livré à l'interface.

    Il n'est jamais émis pendant l'appel d'une méthode du moteur, mais
    depuis la boucle d'événements du fil de l'interface.

    Args:
        snapshot: L'instantané, figé : il se garde sans copie.
    """
    runStateChanged = Signal(RunState, arguments=["runState"])
    """Émis quand l'état de marche atteint par le fil du moteur change.

    En `RunState.Error`, `errorMessage` est déjà renseigné quand le signal arrive.

    Args:
        runState: Le nouvel état de marche.
    """
    errorOccurred = Signal(str, arguments=["message"])
    """Émis quand la simulation lève une exception.

    Args:
        message: La trace de l'exception, qui montre d'abord le code de la simulation.
    """
    simulationReset = Signal()
    """Émis après chaque réinitialisation de la simulation, quelle qu'en soit la commande.

    `reset` et `modify` avec *reset* vrai l'émettent tous les deux, en marche
    comme à l'arrêt. Il précède immédiatement le `snapshotReady` du premier
    état qui suit la réinitialisation, et `lastSnapshot` rend déjà cet
    état. Aucun `snapshotReady` ne porte ensuite un état d'avant : une vue
    ou un graphique qui accumule des valeurs dans le temps peut s'y vider
    sans risque, puis repartir de l'instantané qui suit.

    Comme cet instantané, il peut arriver juste avant le `runStateChanged`
    de la réinitialisation. Une réinitialisation qui lève une exception ne
    l'émet pas. Plusieurs réinitialisations entre deux livraisons n'en
    émettent qu'un.
    """
    settingsChanged = Signal()
    """Émis quand un réglage demandé change : la vitesse, une période ou le flux de livraison."""
    shutDownChanged = Signal()
    """Émis une seule fois, quand `shutdown` a arrêté le moteur, après un éventuel `runStateChanged`."""

    # Internal signals towards the worker, always queued.
    __startRequested = Signal()
    __pauseRequested = Signal()
    __togglePauseRequested = Signal()
    __stepRequested = Signal()
    __resetRequested = Signal()
    __speedRequested = Signal(float)
    __tickPeriodRequested = Signal(int)
    __deliveryPolicyRequested = Signal(DeliveryPolicy)
    __modificationRequested = Signal(object, bool)
    __acknowledgeRequested = Signal(int)
    __snapshotRequested = Signal()
    # Internal signal towards the facade itself, queued: drains the box at the next turn of the event loop.
    __drainRequested = Signal()

    def __init__(self, simulation: Sim, parent: QObject | None = None, *, threaded: bool = True) -> None:
        """Construit un moteur arrêté qui exécute *simulation*, et démarre son fil.

        Le moteur demande aussitôt un premier instantané : l'interface reçoit
        l'état initial sans rien demander. La livraison périodique démarre
        aussi, à `DefaultDeliveryPeriod`. Rien n'est livré avant le tour de
        boucle d'événements suivant : un slot branché juste après la
        construction, même après des réglages, reçoit l'état initial.

        Args:
            simulation: La simulation à exécuter. Le moteur la possède : elle ne
                s'appelle plus directement ensuite.
            parent: Le parent Qt du moteur.
            threaded: Faux pour garder la simulation dans le fil de
                l'interface, en débogage.
        """
        super().__init__(parent)
        self.__mailbox: SnapshotMailbox = SnapshotMailbox()
        self.__worker: _QSimulationWorker = _QSimulationWorker(simulation, self.__mailbox)
        self.__thread: QThread | None = QThread(self) if threaded else None
        self.__runState: QSimulationEngine.RunState = QSimulationEngine.RunState.Stopped
        self.__errorMessage: str = ""
        self.__lastSnapshot: Snapshot[Any] | None = None
        self.__speed: float = 1.0
        self.__tickPeriodMs: int = 0
        self.__deliveryPeriodMs: int = max(int(self.DefaultDeliveryPeriod), 0)
        self.__policy: QSimulationEngine.DeliveryPolicy = QSimulationEngine.DeliveryPolicy.OnDemand
        self.__requestPending: bool = False
        self.__drainPending: bool = False
        self.__shutDown: bool = False
        self.__deliveryMeter: WindowMeter = WindowMeter()
        self.__deliveryTimer: QTimer = QTimer(self)
        self.__deliveryTimer.setTimerType(Qt.TimerType.PreciseTimer)
        self.__deliveryTimer.timeout.connect(self.__pollDelivery)

        if self.__thread is not None:
            self.__worker.moveToThread(self.__thread)
            self.__thread.finished.connect(self.__worker.deleteLater)
            # A forgotten engine must not kill the process when it is destroyed.
            self.destroyed.connect(partial(_stopEngineThread, self.__thread, self.__worker))
        else:
            self.__worker.setParent(self)

        queued = Qt.ConnectionType.QueuedConnection
        worker = self.__worker
        self.__startRequested.connect(worker.startRunning, queued)
        self.__pauseRequested.connect(worker.pauseRunning, queued)
        self.__togglePauseRequested.connect(worker.togglePause, queued)
        self.__stepRequested.connect(worker.stepOnce, queued)
        self.__resetRequested.connect(worker.resetSimulation, queued)
        self.__speedRequested.connect(worker.setSpeed, queued)
        self.__tickPeriodRequested.connect(worker.setTickPeriod, queued)
        self.__deliveryPolicyRequested.connect(worker.setDeliveryPolicy, queued)
        self.__modificationRequested.connect(worker.modifySimulation, queued)
        self.__acknowledgeRequested.connect(worker.acknowledgeSnapshot, queued)
        self.__snapshotRequested.connect(worker.deliverOnDemand, queued)
        self.__drainRequested.connect(self.__drainMailbox, queued)
        worker.deliveryReady.connect(self.__deliverNotifiedSnapshot, queued)
        worker.runStateChanged.connect(self.__recordRunState, queued)
        worker.errorOccurred.connect(self.__recordError, queued)

        application = QCoreApplication.instance()
        if application is not None:
            application.aboutToQuit.connect(self.shutdown)
        if self.__thread is not None:
            self.__thread.start()
        # The periodic delivery runs from the start: without it, the pulled
        # flow would deliver the initial state, then nothing more.
        if self.__deliveryPeriodMs > 0:
            self.__deliveryTimer.start(self.__deliveryPeriodMs)
        self.__requestSnapshot()

    # ====== API état ======

    def runState(self) -> QSimulationEngine.RunState:
        """L'état de marche atteint par le fil du moteur, en retard d'un tour de boucle sur une commande."""
        return self.__runState

    def errorMessage(self) -> str:
        """Rend la trace de la dernière erreur, ou une chaîne vide depuis la dernière réinitialisation."""
        return self.__errorMessage

    def lastSnapshot(self) -> Snapshot[Any] | None:
        """Rend le dernier instantané livré par `snapshotReady`, ou ``None`` avant le premier."""
        return self.__lastSnapshot

    def isThreaded(self) -> bool:
        """Vrai si la simulation s'exécute dans un fil secondaire, faux en mode sans fil."""
        return self.__thread is not None

    def isShutDown(self) -> bool:
        """Vrai après `shutdown` : le moteur ignore alors toute commande et ne livre plus rien."""
        return self.__shutDown

    # ====== API commandes ======

    @Slot()
    def start(self) -> None:
        """Démarre les tics, si le moteur est arrêté."""
        self.__send(self.__startRequested)

    @Slot()
    def pause(self) -> None:
        """Arrête les tics, si le moteur est en marche, et publie un instantané de l'état où la simulation s'est arrêtée."""
        self.__send(self.__pauseRequested)

    @Slot()
    def togglePause(self) -> None:
        """Démarre un moteur arrêté ou arrête un moteur en marche, selon l'état de marche qu'a atteint son fil."""
        self.__send(self.__togglePauseRequested)

    @Slot()
    def stepOnce(self) -> None:
        """Calcule un seul pas et le publie, si le moteur est arrêté."""
        self.__send(self.__stepRequested)

    @Slot()
    def reset(self) -> None:
        """Réinitialise la simulation et l'horloge, arrête le moteur et publie l'état initial.

        C'est la seule commande qui sort de `RunState.Error`. Si la
        réinitialisation lève une exception, le moteur passe ou reste à
        `RunState.Error`.
        """
        self.__send(self.__resetRequested)

    @Slot(object)
    def modify(self, modification: Callable[[Sim], object], *, reset: bool = False) -> None:
        """Fait exécuter ``modification(simulation)`` par le fil du moteur, entre deux tics.

        Elle ne s'exécute jamais pendant les pas d'un tic. À l'arrêt, le
        moteur publie ensuite un instantané ; en marche, le tic suivant le
        fait. La fonction s'exécute dans le fil du moteur : elle ne capture
        que des variables locales, jamais un widget ni le moteur. Elle
        n'appelle aucune méthode du moteur. Elle est ignorée en
        `RunState.Error`, avec sa réinitialisation.

        Une modification qui recrée l'état de la simulation demande *reset*.
        Le moteur réinitialise alors la simulation juste après la
        modification, comme `reset`, sans aucun pas entre les deux : il
        s'arrête et publie l'état initial, une seule fois. Si la modification
        lève une exception, la réinitialisation n'a pas lieu. Un réglage
        changé par la modification reste, puisque `Simulation.reset` ne
        remet que l'état à son point de départ : ::

            engine.modify(lambda balls: balls.set_count(count), reset=True)

        Args:
            modification: La fonction à exécuter, qui reçoit la simulation.
            reset: Vrai pour réinitialiser la simulation et l'horloge juste
                après la modification.

        Raises:
            TypeError: *modification* n'est pas appelable.
        """
        if not callable(modification):
            raise TypeError(f"modification must be callable, got {modification!r}")
        # One signal for both: two signals in a row could let a tick in between.
        self.__send(self.__modificationRequested, modification, bool(reset))

    @Slot()
    def shutdown(self) -> None:
        """Arrête le moteur et son fil, et attend la fin du tic en cours.

        Un tic en cours s'arrête à la fin du pas en cours. Un tic déjà échu
        à l'appel ne fait aucun pas. Une modification en cours est attendue
        jusqu'à sa fin, sans limite. Un `Simulation.step` ou une
        modification qui ne rend jamais la main bloque donc la fermeture, et
        un avertissement Qt le signale à chaque seconde. Le moteur passe
        ensuite à `RunState.Stopped`, et plus rien n'est livré. Les appels
        suivants sont sans effet.

        Appelé dans le même tour de boucle d'événements que la construction,
        il jette l'instantané initial. Aucun instantané n'est livré :
        `lastSnapshot` reste ``None`` et la vue reste vide.

        Appelé depuis le fil du moteur (dans une modification), il émet un
        avertissement et ne fait rien : le fil ne peut pas s'attendre
        lui-même.
        """
        if self.__shutDown:
            return
        if self.__thread is not None and QThread.currentThread() is self.__thread:
            qWarning("QSimulationEngine.shutdown() ignored: called from the engine thread")
            return
        self.__shutDown = True
        self.__deliveryTimer.stop()
        if self.__thread is not None:
            _stopEngineThread(self.__thread, self.__worker)
        else:
            self.__worker.halt()
        if self.__runState is not QSimulationEngine.RunState.Stopped:
            self.__runState = QSimulationEngine.RunState.Stopped
            self.runStateChanged.emit(self.__runState)
        self.shutDownChanged.emit()

    # ====== API rythmes ======

    def speed(self) -> float:
        """La vitesse demandée, en secondes simulées par seconde réelle.

        Elle ne compte que si le tic a une période. Une valeur négative,
        infinie ou NaN vaut ``0`` : à cette vitesse, un moteur en marche reste
        en marche sans avancer.

        Par défaut : ``1.0``.
        """
        return self.__speed

    @Slot(float)
    def setSpeed(self, factor: float) -> None:
        self.__speed = _sanitizedSpeed(factor)
        self.__send(self.__speedRequested, self.__speed)
        self.settingsChanged.emit()

    def tickPeriod(self) -> int:
        """La période demandée du tic, en millisecondes ; ``0`` pour un pas par tic, au plus vite.

        Une valeur négative vaut ``0``.

        Par défaut : ``0``.
        """
        return self.__tickPeriodMs

    @Slot(int)
    def setTickPeriod(self, milliseconds: int) -> None:
        self.__tickPeriodMs = max(int(milliseconds), 0)
        self.__send(self.__tickPeriodRequested, self.__tickPeriodMs)
        self.settingsChanged.emit()

    def deliveryPeriod(self) -> int:
        """La période de livraison demandée, en millisecondes ; ``0`` pour livrer au plus vite.

        La livraison remet un instantané au fil de l'interface : le moteur y
        émet `snapshotReady`. Cette période sépare deux livraisons. Elle ne
        règle pas le calcul, que dicte la période du tic (`tickPeriod`), ni
        l'écran, que la vue redessine à chaque instantané reçu. Une valeur
        négative vaut ``0``. La période est sans effet en flux
        `DeliveryPolicy.Lockstep` : le tic dicte alors la livraison.

        Par défaut : `DefaultDeliveryPeriod`, ``16``. C'est un peu moins que
        l'intervalle d'un écran à 60 Hz (16,7 ms) : une livraison plus
        fréquente ne se verrait pas, et ``0`` coûterait un aller-retour entre
        les fils à chaque instantané.
        """
        return self.__deliveryPeriodMs

    @Slot(int)
    def setDeliveryPeriod(self, milliseconds: int) -> None:
        self.__deliveryPeriodMs = max(int(milliseconds), 0)
        self.__restartDelivery()
        self.settingsChanged.emit()

    def deliveryPolicy(self) -> QSimulationEngine.DeliveryPolicy:
        """Le flux de livraison demandé : la façon dont l'interface obtient ses instantanés.

        Par défaut : `DeliveryPolicy.OnDemand`.
        """
        return self.__policy

    @Slot(DeliveryPolicy)
    def setDeliveryPolicy(self, policy: QSimulationEngine.DeliveryPolicy) -> None:
        """Choisit le flux de livraison.

        Un instantané qui attend dans la boîte est livré au tour de boucle
        d'événements suivant, jamais pendant l'appel.

        Args:
            policy: Le nouveau flux.

        Raises:
            TypeError: *policy* n'est pas un `DeliveryPolicy`.
        """
        if not isinstance(policy, QSimulationEngine.DeliveryPolicy):
            raise TypeError(f"policy must be a QSimulationEngine.DeliveryPolicy, got {policy!r}")
        self.__policy = policy
        self.__requestPending = False
        self.__send(self.__deliveryPolicyRequested, policy)
        self.__restartDelivery()
        self.settingsChanged.emit()

    # ====== API mesures ======

    def deliveryRate(self) -> float:
        """Rend le nombre d'instantanés livrés par seconde, mesuré sur une fenêtre d'une demi-seconde."""
        return self.__deliveryMeter.rate

    def deliveryLoad(self) -> float:
        """Rend la part du temps de l'interface passée dans les slots de `snapshotReady`, de 0 à 1."""
        return self.__deliveryMeter.load

    # ====== privé ======

    def __send(self, signal: SignalInstance, *arguments: Any) -> None:
        if not self.__shutDown:
            signal.emit(*arguments)

    def __restartDelivery(self) -> None:
        # Deliver what waits in the box: a box left full would silence the
        # notifications of the new configuration. The delivery waits for the
        # next turn of the event loop: snapshotReady is never emitted inside a
        # public call, so a slot connected right after a setting still gets it.
        self.__scheduleDrain()
        if self.__deliveryPeriodMs > 0 and self.__policy is not QSimulationEngine.DeliveryPolicy.Lockstep:
            self.__deliveryTimer.start(self.__deliveryPeriodMs)
        else:
            self.__deliveryTimer.stop()
        if self.__policy is QSimulationEngine.DeliveryPolicy.OnDemand and self.__deliveryPeriodMs == 0:
            self.__requestSnapshot()

    def __requestSnapshot(self) -> None:
        if not self.__requestPending:
            self.__requestPending = True
            self.__send(self.__snapshotRequested)

    def __scheduleDrain(self) -> None:
        # One drain at most waits in the queue, whatever the number of settings.
        if not self.__drainPending:
            self.__drainPending = True
            self.__send(self.__drainRequested)

    @Slot()
    def __drainMailbox(self) -> None:
        self.__drainPending = False
        if not self.__shutDown:
            self.__forwardSnapshot()

    def __forwardSnapshot(self) -> None:
        snapshot, afterReset = self.__mailbox.take_with_reset()
        if snapshot is None:
            return
        self.__lastSnapshot = snapshot
        if afterReset:
            self.simulationReset.emit()
        start = time.perf_counter()
        self.snapshotReady.emit(snapshot)
        self.__deliveryMeter.add(time.perf_counter() - start)
        if self.__policy is QSimulationEngine.DeliveryPolicy.Lockstep:
            # The slots of snapshotReady have run: the next tick may start.
            self.__send(self.__acknowledgeRequested, snapshot.step_count)

    @Slot()
    def __deliverNotifiedSnapshot(self) -> None:
        Policy = QSimulationEngine.DeliveryPolicy
        if self.__shutDown or (self.__policy is Policy.Latest and self.__deliveryPeriodMs > 0):
            return
        self.__forwardSnapshot()
        if self.__policy is Policy.OnDemand:
            self.__requestPending = False
            if self.__deliveryPeriodMs == 0:
                self.__requestSnapshot()

    @Slot()
    def __pollDelivery(self) -> None:
        if self.__policy is QSimulationEngine.DeliveryPolicy.Latest:
            self.__forwardSnapshot()
        elif self.__policy is QSimulationEngine.DeliveryPolicy.OnDemand:
            self.__requestSnapshot()

    @Slot(RunState)
    def __recordRunState(self, runState: QSimulationEngine.RunState) -> None:
        if self.__shutDown:
            return
        if runState is QSimulationEngine.RunState.Running:
            self.__deliveryMeter.reset()
        elif runState is QSimulationEngine.RunState.Stopped:
            self.__errorMessage = ""
        self.__runState = runState
        self.runStateChanged.emit(runState)

    @Slot(str)
    def __recordError(self, message: str) -> None:
        if self.__shutDown:
            return
        self.__errorMessage = message
        self.errorOccurred.emit(message)


class _QSimulationWorker(QObject):
    """Seul objet qui touche la simulation ; vit dans le fil du moteur.

    Ses slots s'exécutent entre deux tics, jamais au milieu d'un pas. Les
    tests le construisent directement, avec une horloge factice, et appellent
    ses slots un à un.
    """

    deliveryReady = Signal()
    runStateChanged = Signal(QSimulationEngine.RunState)
    errorOccurred = Signal(str)

    def __init__(self, simulation: Simulation[Any], mailbox: SnapshotMailbox, *,
                 clock: Callable[[], int] = time.perf_counter_ns) -> None:
        """Construit un worker arrêté qui possède *simulation*.

        Args:
            simulation: La simulation possédée.
            mailbox: La boîte où déposer les instantanés.
            clock: L'horloge, en nanosecondes entières ; `time.perf_counter_ns` par défaut.
        """
        super().__init__()
        self.__simulation: Simulation[Any] = simulation
        self.__mailbox: SnapshotMailbox = mailbox
        self.__clock: Callable[[], int] = clock
        self.__timer: QTimer = QTimer(self)
        self.__timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.__timer.timeout.connect(self.runTick)
        self.__runState: QSimulationEngine.RunState = QSimulationEngine.RunState.Stopped
        self.__policy: QSimulationEngine.DeliveryPolicy = QSimulationEngine.DeliveryPolicy.OnDemand
        self.__speed: float = 1.0
        self.__tickPeriodMs: int = 0
        self.__stepCount: int = 0
        self.__time: float = 0.0
        self.__accumulatorNs: int = 0
        self.__lastTickNs: int = 0
        self.__lagging: bool = False
        self.__awaitingAck: bool = False
        self.__requested: bool = False
        self.__publishedStep: int = -1
        # True from a successful reset until the next publication.
        self.__resetPending: bool = False
        self.__halted: bool = False
        self.__haltDone: threading.Event = threading.Event()
        seconds: Callable[[], float] = lambda: clock() / 1e9
        self.__stepMeter: WindowMeter = WindowMeter(clock=seconds)
        self.__copyMeter: WindowMeter = WindowMeter(clock=seconds)

    # ====== API état (tests et façade) ======

    def runState(self) -> QSimulationEngine.RunState:
        """État de marche courant."""
        return self.__runState

    def stepCount(self) -> int:
        """Pas calculés depuis la dernière réinitialisation."""
        return self.__stepCount

    def simulatedTime(self) -> float:
        """Temps simulé depuis la dernière réinitialisation, en secondes."""
        return self.__time

    def accumulatorNs(self) -> int:
        """Temps simulé dû et pas encore calculé, en nanosecondes."""
        return self.__accumulatorNs

    def isLagging(self) -> bool:
        """Vrai si le dernier tic n'a pas pu calculer tous les pas dus."""
        return self.__lagging

    def isTicking(self) -> bool:
        """Vrai si le timer du tic est actif."""
        return self.__timer.isActive()

    def isAwaitingAcknowledgement(self) -> bool:
        """Vrai si, en flux synchrone, le dernier instantané attend son accusé."""
        return self.__awaitingAck

    def publishedStep(self) -> int:
        """Nombre de pas du dernier instantané publié, ou -1 avant le premier."""
        return self.__publishedStep

    def isSnapshotRequested(self) -> bool:
        """Vrai si, en flux tiré, une demande attend un pas neuf."""
        return self.__requested

    def isHalted(self) -> bool:
        """Vrai après `halt` : plus rien ne s'exécute."""
        return self.__halted

    def waitUntilHalted(self, seconds: float) -> bool:
        """Attend, depuis un autre fil, que `halt` ait été exécuté ; vrai s'il l'a été à temps."""
        return self.__haltDone.wait(seconds)

    # ====== API commandes ======

    @Slot()
    def startRunning(self) -> None:
        """Passe de `Stopped` à `Running` et démarre le timer, sauf si un accusé est attendu."""
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Stopped:
            return
        self.__accumulatorNs = 0
        self.__lastTickNs = self.__clock()
        self.__lagging = False
        self.__resetMeters()
        self.__setRunState(QSimulationEngine.RunState.Running)
        if not self.__awaitingAck:
            self.__timer.start(self.__tickPeriodMs)

    @Slot()
    def pauseRunning(self) -> None:
        """Passe de `Running` à `Stopped` et publie l'état atteint."""
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Running:
            return
        self.__timer.stop()
        self.__lagging = False
        self.__resetMeters()
        self.__setRunState(QSimulationEngine.RunState.Stopped)
        try:
            self.__publish()
        except Exception:
            self.__fail()

    @Slot()
    def togglePause(self) -> None:
        """Démarre si arrêté, arrête si en marche ; rien en erreur."""
        if self.__runState is QSimulationEngine.RunState.Running:
            self.pauseRunning()
        else:
            self.startRunning()

    @Slot()
    def stepOnce(self) -> None:
        """Calcule un pas et le publie, seulement à l'arrêt ; en flux synchrone, après l'accusé du précédent."""
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Stopped or self.__awaitingAck:
            return
        try:
            self.__advance(1, self.__readDt(), None)
            self.__publish()
        except Exception:
            self.__fail()

    @Slot()
    def resetSimulation(self) -> None:
        """Réinitialise la simulation et les compteurs, passe à `Stopped` et publie."""
        if self.__halted:
            return
        self.__timer.stop()
        try:
            self.__simulation.reset()
        except Exception:
            self.__fail()
            return
        self.__stepCount = 0
        self.__time = 0.0
        self.__accumulatorNs = 0
        self.__lagging = False
        self.__awaitingAck = False
        self.__publishedStep = -1
        self.__resetMeters()
        self.__setRunState(QSimulationEngine.RunState.Stopped)
        # The mark travels with the next published snapshot, through the
        # mailbox: the facade announces the reset right before delivering it.
        self.__resetPending = True
        try:
            self.__publish()
        except Exception:
            self.__fail()

    @Slot(object, bool)
    def modifySimulation(self, modification: Callable[[Any], object], reset: bool = False) -> None:
        """Applique `modification(simulation)`, puis réinitialise si *reset* ; publie ensuite seulement à l'arrêt.

        Avec *reset*, la réinitialisation suit dans le même appel : aucun tic
        ne s'insère entre les deux, et elle publie une seule fois. Une
        modification qui lève n'est pas suivie de la réinitialisation.
        """
        if self.__halted or self.__runState is QSimulationEngine.RunState.Error:
            return
        try:
            modification(self.__simulation)
        except Exception:
            self.__fail()
            return
        if reset:
            self.resetSimulation()
            return
        try:
            if self.__runState is QSimulationEngine.RunState.Stopped:
                self.__publish()
        except Exception:
            self.__fail()

    @Slot(float)
    def setSpeed(self, factor: float) -> None:
        """Mémorise la vitesse du mode cadencé ; effet au tic suivant."""
        self.__speed = _sanitizedSpeed(factor)

    @Slot(int)
    def setTickPeriod(self, milliseconds: int) -> None:
        """Change la période du tic, sans rattraper le temps écoulé avant le changement."""
        self.__tickPeriodMs = max(int(milliseconds), 0)
        self.__accumulatorNs = 0
        self.__lastTickNs = self.__clock()
        if self.__timer.isActive():
            self.__timer.start(self.__tickPeriodMs)

    @Slot(QSimulationEngine.DeliveryPolicy)
    def setDeliveryPolicy(self, policy: QSimulationEngine.DeliveryPolicy) -> None:
        """Change de flux ; un accusé attendu est considéré comme reçu."""
        self.__policy = policy
        self.__requested = False
        self.__acceptAcknowledgement()

    @Slot(int)
    def acknowledgeSnapshot(self, stepCount: int) -> None:
        """Flux synchrone : l'interface a reçu l'instantané de `stepCount` pas ; le tic suivant peut partir.

        Un accusé qui ne porte pas sur le dernier instantané publié est
        ignoré : sinon, un instantané pourrait ne jamais être vu.
        """
        if stepCount == self.__publishedStep:
            self.__acceptAcknowledgement()

    @Slot()
    def deliverOnDemand(self) -> None:
        """Flux tiré : publie pour la livraison demandée s'il y a un pas neuf, sinon après le prochain pas."""
        if self.__halted or self.__runState is QSimulationEngine.RunState.Error or self.__requested:
            return
        if self.__stepCount == self.__publishedStep:
            self.__requested = True
            return
        try:
            self.__publish()
        except Exception:
            self.__fail()

    @Slot()
    def runTick(self) -> None:
        """Un tic : calcule les pas dus, dans la limite de la période, puis publie selon le flux.

        Un tic servi après une demande d'interruption du fil ne fait ni pas
        ni publication.
        """
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Running or self.__awaitingAck:
            return
        # A tick that fell due before the halt command is served first: it must not start a step.
        if QThread.currentThread().isInterruptionRequested():
            return
        Policy = QSimulationEngine.DeliveryPolicy
        try:
            dt = self.__readDt()
            if self.__policy is Policy.Lockstep or self.__tickPeriodMs == 0:
                done = self.__advance(1, dt, None)
                self.__lagging = False
            else:
                dtNs = round(dt * 1e9)
                now = self.__clock()
                self.__accumulatorNs += round((now - self.__lastTickNs) * self.__speed)
                self.__lastTickNs = now
                owed = self.__accumulatorNs // dtNs
                # The budget of a tick is its own period: at least one step, then the deadline rules.
                done = self.__advance(owed, dt, now + self.__tickPeriodMs * 1_000_000)
                self.__accumulatorNs -= done * dtNs
                self.__lagging = done < owed
                if self.__lagging:
                    self.__accumulatorNs %= dtNs
            if done > 0 and (self.__policy is not Policy.OnDemand or self.__requested):
                self.__publish()
        except Exception:
            self.__fail()

    @Slot()
    def halt(self) -> None:
        """Arrête définitivement le timer ; toute commande suivante est ignorée."""
        self.__halted = True
        self.__timer.stop()
        self.__haltDone.set()

    # ====== privé ======

    def __readDt(self) -> float:
        dt = self.__simulation.dt
        if isinstance(dt, bool) or not isinstance(dt, numbers.Real) or not math.isfinite(dt) or dt <= 0.0:
            raise ValueError(f"Simulation.dt must be a positive finite number of seconds, got {dt!r}")
        if round(dt * 1e9) == 0:
            raise ValueError(f"Simulation.dt must be at least one nanosecond, got {dt!r}")
        return float(dt)

    def __advance(self, count: int, dt: float, deadlineNs: int | None) -> int:
        thread = QThread.currentThread()
        start = self.__clock()
        done = 0
        try:
            while done < count:
                self.__simulation.step()
                done += 1
                if deadlineNs is not None and self.__clock() >= deadlineNs:
                    break
                if thread.isInterruptionRequested():
                    break
        finally:
            self.__stepCount += done
            self.__time += done * dt
            self.__stepMeter.add((self.__clock() - start) / 1e9, done)
        return done

    def __publish(self) -> None:
        dt = self.__readDt()
        start = self.__clock()
        frozenState = self.__simulation.frozen_state()
        self.__copyMeter.add((self.__clock() - start) / 1e9)
        snapshot = Snapshot(self.__time, self.__stepCount, dt, frozenState, self.__stepMeter.rate, self.__lagging,
                            self.__stepMeter.load, self.__copyMeter.load)
        self.__publishedStep = self.__stepCount
        self.__requested = False
        if self.__policy is QSimulationEngine.DeliveryPolicy.Lockstep:
            self.__awaitingAck = True
            self.__timer.stop()
        notify = self.__mailbox.put(snapshot, after_reset=self.__resetPending)
        self.__resetPending = False
        # The synchronous and pulled flows are already bounded by the
        # acknowledgement or the request: they always notify, so that a box
        # left full by the pushed flow cannot block them.
        if notify or self.__policy is not QSimulationEngine.DeliveryPolicy.Latest:
            self.deliveryReady.emit()

    def __acceptAcknowledgement(self) -> None:
        self.__awaitingAck = False
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Running or self.__timer.isActive():
            return
        self.__accumulatorNs = 0
        self.__lastTickNs = self.__clock()
        self.__timer.start(self.__tickPeriodMs)

    def __resetMeters(self) -> None:
        self.__stepMeter.reset()
        self.__copyMeter.reset()

    def __fail(self) -> None:
        self.__timer.stop()
        self.__awaitingAck = False
        # The message first: a slot of runStateChanged(Error) can read it.
        self.errorOccurred.emit(_simulationTraceback())
        self.__setRunState(QSimulationEngine.RunState.Error)

    def __setRunState(self, runState: QSimulationEngine.RunState) -> None:
        if runState is not self.__runState:
            self.__runState = runState
            self.runStateChanged.emit(runState)


def periodForRate(hertz: float) -> int:
    """Rend la période d'une fréquence, en millisecondes arrondies.

    C'est la valeur à donner à `QSimulationEngine.setTickPeriod` ou à
    `QSimulationEngine.setDeliveryPeriod` pour une fréquence voulue. Une
    fréquence nulle ou négative rend ``0``.

    >>> periodForRate(60), periodForRate(120), periodForRate(0)
    (17, 8, 0)

    Args:
        hertz: La fréquence, en hertz.

    Returns:
        La période, en millisecondes entières ; ``0`` si *hertz* n'est pas positif.
    """
    return round(1000.0 / hertz) if hertz > 0.0 else 0


def _stopEngineThread(thread: QThread, worker: _QSimulationWorker) -> None:
    """Arrête le fil du moteur : interrompt le tic, arrête le timer dans son fil, puis attend la fin.

    L'attente n'a pas de limite : une modification en cours va jusqu'au bout.
    Un avertissement Qt est émis à chaque seconde d'attente.
    """
    if not thread.isRunning():
        return
    if not shiboken6.isValid(worker):
        thread.quit()
        thread.wait()
        return
    thread.requestInterruption()
    # The timer must be stopped in its own thread, before the event loop quits.
    QMetaObject.invokeMethod(worker, "halt", Qt.ConnectionType.QueuedConnection)
    while not worker.waitUntilHalted(1.0):
        qWarning("QSimulationEngine: still waiting for the engine thread to finish")
    thread.quit()
    while not thread.wait(1000):
        qWarning("QSimulationEngine: still waiting for the engine thread to finish")


def _simulationTraceback() -> str:
    """Trace de l'exception en cours, sans les cadres du moteur : le code de la simulation vient d'abord."""
    error = sys.exception()
    assert error is not None
    frames = [frame for frame in traceback.extract_tb(error.__traceback__) if frame.filename != __file__]
    return ("Traceback (most recent call last):\n" + "".join(traceback.format_list(frames))
            + "".join(traceback.format_exception_only(error)))


def _sanitizedSpeed(factor: float) -> float:
    """Ramène une vitesse invalide (négative, infinie, NaN) à 0."""
    return float(factor) if math.isfinite(factor) and factor > 0.0 else 0.0
