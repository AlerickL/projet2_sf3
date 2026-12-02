"""Moteur de simulation : une simulation exécutée dans un fil secondaire, pilotée depuis l'interface.

`QSimulationEngine` exécute une `Simulation` dans son propre fil et livre
ses instantanés à l'interface. Il ne connaît la simulation que par son
contrat. Il réimporte `periodForRate` du contrat, qui convertit une
fréquence en période, pour sa configuration.

Dépendances locales : le contrat (`simulation_contract`) et les outils
partagés entre les fils (`snapshot_mailbox`, `window_meter`), tous sans Qt.
Le moteur atteint par le module du contrat ses deux aides réservées
(`_assignParameters`, `_parameterTypeProblems`) : il est seul, avec
`checkSimulation`, à changer les paramètres d'une simulation.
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
from dataclasses import replace
from enum import Enum
from functools import partial
from typing import Any, Final

import shiboken6
from PySide6.QtCore import (QCoreApplication, QMetaObject, QObject, Qt, QThread, QTimer, Signal, SignalInstance,
                            Slot, qWarning)

from . import simulation_contract
# periodForRate is re-exported: the code that sets the engine imports it with the engine.
from .simulation_contract import (DeliveryPolicy, EngineConfig, Simulation, Snapshot, needsReset, parametersFromDict,
                                  periodForRate)  # noqa: F401
from .snapshot_mailbox import SnapshotMailbox
from .window_meter import WindowMeter


class QSimulationEngine[Sim: Simulation[Any, Any]](QObject):
    """Le moteur qui exécute une `Simulation` dans un fil secondaire et livre ses instantanés à l'interface.

    Un calcul long, fait dans le fil de l'interface, gèle les fenêtres
    jusqu'à sa fin. Le moteur déplace donc la simulation dans un fil à lui,
    la fait avancer pas à pas et livre son état à l'interface par
    `snapshotReady`. L'interface pilote le moteur par des commandes
    (`start`, `pause`, `stepOnce`, `tickOnce`, `reset`) et le suit par ses
    signaux.
    Elle ne sait rien du fil : le moteur vit dans le fil de l'interface, et
    tous ses signaux y sont émis.

    La simulation n'est jamais appelée depuis le fil de l'interface. Ce que
    l'interface affiche vient des instantanés, et ce qu'elle change passe
    par les paramètres de la simulation (`changeParameters`) ou par
    `modify`. Un branchement minimal : ::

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
         - `RunState.Stopped`, simulation finie
         - `RunState.Running`
         - `RunState.Error`
       * - `start`
         - passe à `RunState.Running`
         - ignorée
         - ignorée
         - ignorée
       * - `pause`
         - ignorée
         - ignorée
         - passe à `RunState.Stopped`, publie
         - ignorée
       * - `stepOnce`
         - un pas, publie
         - ignorée
         - ignorée
         - ignorée
       * - `tickOnce`
         - les pas d'un tic, publie
         - ignorée
         - ignorée
         - ignorée
       * - `reset`
         - publie
         - publie ; la simulation n'est plus finie
         - passe à `RunState.Stopped`, publie
         - passe à `RunState.Stopped` si la réinitialisation réussit
       * - `modify`
         - appliquée, publie
         - appliquée, publie
         - appliquée entre deux tics
         - ignorée
       * - `modify` avec *reset* vrai
         - appliquée, réinitialise, publie
         - appliquée, réinitialise, publie ; la simulation n'est plus finie
         - appliquée entre deux tics, réinitialise, passe à `RunState.Stopped`, publie
         - ignorée, sans réinitialisation

    « Publie » veut dire que le fil du moteur fige l'état de la simulation
    (`Simulation.frozenState`) et l'emballe dans un instantané, qui part
    vers l'interface. `runState` rapporte l'état de marche atteint par le
    fil du moteur. Il suit une commande avec un tour de boucle d'événements
    de retard, et `runStateChanged` annonce chaque changement. Pour la même
    raison, l'instantané final d'une pause peut arriver juste avant
    `runStateChanged`.

    .. rubric:: La fin de la simulation

    Une simulation peut avoir une fin, comme un projectile qui touche sa
    cible : elle rend alors `Simulation.finished` vraie. Le fil du moteur
    lit cette propriété après chaque pas. Au pas qui la rend vraie, il
    s'arrête sans finir le tic, passe à `RunState.Stopped` et publie l'état
    final, même dans le flux tiré sans demande en attente. Aucun pas n'est
    calculé ensuite : le temps et le nombre de pas de l'instantané final
    sont ceux de la fin. Une modification sans *reset* qui rend la
    simulation finie l'arrête de la même façon.

    Une simulation finie reste à l'arrêt : `start`, `togglePause`,
    `stepOnce` et `tickOnce` sont ignorées, comme le montre la table. Seule une
    réinitialisation en sort, par `reset` ou par `modify` avec *reset*
    vrai. `Snapshot.finished` porte la fin dans chaque instantané,
    `simulationFinished` l'annonce et `isFinished` la rapporte.

    Un panneau qui démarre lui-même sa simulation, par exemple au tir d'un
    projectile, envoie ses commandes dans l'ordre voulu : le fil du moteur
    les traite dans l'ordre d'envoi. Il change le paramètre du tir, puis
    réinitialise toujours, puis démarre : un changement nul ne
    réinitialise pas, et une simulation finie ignore `start`. ::

        engine.changeParameters(launchVelocity=(vx, vy))
        engine.reset()
        engine.start()

    Une réinitialisation, par `reset` ou par `modify` avec *reset* vrai,
    émet aussi `simulationReset`. Seul ce signal en dit la cause : en
    marche, `runStateChanged` annonce le même passage à `RunState.Stopped`
    pour une pause, une réinitialisation et une fin, et rien du tout à
    l'arrêt. `simulationFinished` dit, de même, la cause d'une fin.

    .. rubric:: Modifier la simulation

    `modify` reçoit une fonction et la fait exécuter par le fil du moteur,
    entre deux tics, jamais pendant les pas d'un tic. Elle sert à une
    action ponctuelle, comme le coup de frein d'une voiture : ::

        engine.modify(lambda traffic: traffic.brake(car))

    La fonction s'exécute dans un autre fil. Elle ne capture donc que des
    variables locales, jamais un widget ni le moteur. Elle n'appelle aucune
    méthode du moteur. Une modification qui doit repartir de l'état initial
    demande l'option *reset*, comme le réglage d'une simulation sans
    paramètres, l'aiguille `ClockHand` : ::

        engine.modify(lambda hand: hand.setRate(rate), reset=True)

    Le moteur réinitialise alors la simulation et son horloge juste après la
    modification, sans aucun pas entre les deux. Sinon, le temps et le
    nombre de pas du moteur ne correspondent plus à l'état.

    `modify` sert aux actions ponctuelles, comme frapper une balle, et aux
    simulations sans paramètres. Un réglage durable de l'expérience est un
    paramètre, que changent les méthodes de la rubrique suivante.

    Le paramètre de type *Sim* est la classe de la simulation, déduite de
    l'argument du constructeur. `modify` attend donc une fonction de cette
    classe : un vérificateur de types signale une méthode mal nommée avant
    l'exécution. `snapshotReady` et `lastSnapshot` restent des
    `Snapshot` sans type d'état précis.

    .. rubric:: Les paramètres de la simulation

    Une simulation qui déclare des paramètres (`Simulation.parameters`) les
    reçoit du moteur. `defaultParameters` rend ceux de la simulation reçue
    à la construction, et `parameters` ceux qui sont demandés, à jour dès
    le retour d'un changement. `setParameters` remplace les paramètres
    entiers, `changeParameters` en change quelques champs, convertis comme
    ceux d'un fichier : ::

        engine.changeParameters(maxSpeed=3)

    La demande part au fil du moteur, dans l'ordre des autres commandes, et
    `parametersChanged` l'annonce aussitôt. Le fil l'applique entre deux
    tics, selon l'état de marche :

    .. list-table::
       :header-rows: 1

       * - État de marche
         - Un champ ``reset`` change (`needsReset`)
         - Seuls des champs en direct changent
       * - `RunState.Stopped`
         - réinitialise, publie
         - publie
       * - `RunState.Stopped`, simulation finie
         - réinitialise, publie ; la simulation n'est plus finie
         - publie ; la simulation reste finie
       * - `RunState.Running`
         - réinitialise, passe à `RunState.Stopped`, publie
         - effet au pas suivant
       * - `RunState.Error`
         - retient seulement
         - retient seulement

    En erreur, le moteur retient les paramètres sans réinitialiser : le
    prochain `reset` part d'eux. Chaque instantané porte les paramètres en
    vigueur à sa publication (`Snapshot.parameters`), ceux qu'une vue doit
    lire. `restoreDefaults` rétablit la configuration et les paramètres par
    défaut, puis réinitialise.

    .. rubric:: La configuration du moteur

    La configuration du moteur, un `EngineConfig`, réunit sa vitesse, la
    période de son tic, sa période de livraison et son flux de livraison.
    Le moteur part de sa configuration par défaut, `defaultConfig` : la
    vitesse et le tic que propose la simulation (`Simulation.engineConfig`),
    la livraison de ``EngineConfig()``. `config` rend la configuration
    demandée, que changent `setConfig` en entier, ou un champ à la fois
    `setSpeed`, `setTickPeriod`, `setDeliveryPeriod` et `setDeliveryPolicy`.
    `configChanged` annonce chaque changement. Le fil du moteur reçoit
    toujours la configuration entière, d'un seul coup : aucun tic ne tourne
    entre deux de ses champs.

    .. rubric:: Le tic et la vitesse

    Le tic fait avancer la simulation. À chaque période du tic
    (`setTickPeriod`), le moteur calcule les pas dus au temps écoulé,
    multiplié par la vitesse (`setSpeed`). La vitesse est le nombre de
    secondes simulées par seconde réelle. Le calcul d'un tic s'arrête au
    premier pas qui finit après la période : il la dépasse d'au plus un
    pas. Les pas dus qui n'y tiennent pas sont abandonnés, et
    `Snapshot.lagging` le signale. `droppedTime` cumule le temps simulé de
    ces pas abandonnés depuis la dernière réinitialisation : le retard que
    la simulation a pris sur le temps réel, multiplié par la vitesse. Le pas
    qui finit la simulation clôt aussi le tic avant ses pas dus, comme
    l'arrêt du moteur : ce n'est pas un abandon, et `droppedTime` ne le
    compte pas. Une période de ``0`` calcule un seul pas par tic, au plus
    vite, sans tenir compte de la vitesse : aucun pas n'y est dû d'avance,
    ni abandonné.

    À l'arrêt, `tickOnce` fait un seul tic, à la main : il ajoute la
    vitesse multipliée par la période du tic au temps dû et calcule les pas
    entiers qu'il contient. C'est ce qu'une image montrerait en marche. En
    ralenti, un tic peut ne calculer aucun pas, quand le temps dû reste
    sous un pas. Sans échéance, il n'abandonne aucun pas. `stepOnce`, lui,
    calcule toujours un seul pas.

    .. rubric:: La livraison des instantanés

    Un instantané fait deux étapes. Le fil du moteur le publie : il copie
    l'état et dépose la copie dans une boîte. Puis le moteur le livre :
    il l'émet par `snapshotReady`, dans le fil de l'interface.

    La livraison a sa propre cadence, distincte de celle du tic : la période de
    livraison (`setDeliveryPeriod`). C'est l'intervalle auquel le fil de
    l'interface relève la boîte et émet `snapshotReady` avec l'instantané
    en attente ; dans le flux tiré, il demande d'abord la copie au fil du
    moteur. Le flux synchrone l'ignore. Elle ne règle ni le calcul
    ni le rafraîchissement de l'écran : une vue redessine quand elle reçoit
    un instantané, même plus souvent que l'écran ne change d'image. Le
    moteur part à `DefaultDeliveryPeriod`, 16 ms, soit au plus 62,5
    livraisons par seconde. C'est un peu moins que l'intervalle d'un écran
    à 60 Hz (16,7 ms) : sur un tel écran, une livraison plus fréquente ne
    se verrait pas. Un écran plus rapide, à 120 ou 144 Hz, montre plus
    d'images que le moteur n'en livre : la vue y reste à environ 62 images
    par seconde, et une période plus courte, comme 8 ms, s'y verrait. Une
    période de ``0`` livre au plus vite. `setDeliveryPolicy` choisit
    comment l'interface obtient ses instantanés, parmi les trois flux de
    `DeliveryPolicy`.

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
    Un `stepOnce` ou un `tickOnce` demandé avant l'accusé est ignoré.

    `deliveryRate` et `deliveryLoad` mesurent la livraison du côté de
    l'interface. `deliveryLoad` ne compte que les slots de `snapshotReady` :
    ceux de `simulationReset` et de `simulationFinished` restent hors de
    toute mesure du moteur, un coût négligeable, puisqu'ils ne s'exécutent
    qu'une fois par réinitialisation ou par fin. Les mesures du fil du
    moteur voyagent dans chaque `Snapshot`, sauf le temps abandonné, que
    rend `droppedTime`.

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
    oblige à créer un autre moteur et à y recopier la configuration
    (`config`, `setConfig`) et les paramètres (`parameters`,
    `setParameters`).

    See Also:
        `Simulation`, `Snapshot`, `QSimulationControlPanel`.
    """

    class RunState(Enum):
        """L'état de marche du moteur, tel que l'atteint son fil."""

        Stopped = 0
        """Arrêté : aucun tic ne tourne. L'état initial, celui qui suit `shutdown` et celui d'une simulation finie."""
        Running = 1
        """En marche : les tics font avancer la simulation."""
        Error = 2
        """En erreur : la simulation a levé une exception. Seul `reset` en sort."""

    DeliveryPolicy = DeliveryPolicy
    """Un autre nom de `DeliveryPolicy`, l'énumération du contrat : le même objet."""

    DefaultDeliveryPeriod: Final[int] = EngineConfig.DefaultDeliveryPeriod
    """La période de livraison d'un moteur neuf, en millisecondes.

    Un peu moins que l'intervalle d'un écran à 60 Hz (16,7 ms) : chaque
    réveil demande un instantané, et l'écran en reçoit un par image dès que
    le tic produit un pas neuf assez souvent. Sur un tel écran, une période
    plus courte copierait des états que l'écran ne pourrait pas montrer. Sur
    un écran à 120 ou 144 Hz, cette période limite la vue à environ 62
    images par seconde.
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
    simulationFinished = Signal()
    """Émis quand la simulation arrive à sa fin (`Simulation.finished`).

    Il suit immédiatement le `snapshotReady` de l'instantané final, et
    `lastSnapshot` rend déjà cet instantané : le slot lit l'issue dans son
    état, déjà affiché par la vue. Comme cet instantané, il peut arriver
    juste avant le `runStateChanged` de l'arrêt. Une fin effacée par une
    réinitialisation avant sa livraison ne l'émet pas. `simulationReset`
    annonce la sortie de la fin.
    """
    configChanged = Signal(EngineConfig, arguments=["config"])
    """Émis quand la configuration demandée change, pendant l'appel qui la change.

    `setConfig`, `restoreDefaultConfig` et les quatre mutateurs d'un champ
    l'émettent, seulement si la configuration change.

    Args:
        config: La nouvelle configuration, celle que rend `config`.
    """
    parametersChanged = Signal(object, arguments=["parameters"])
    """Émis quand les paramètres demandés changent, pendant l'appel qui les change.

    `setParameters`, `changeParameters`, `restoreDefaultParameters` et
    `restoreDefaults` l'émettent, après l'envoi de la demande au fil du
    moteur. Une modification (`modify`) qui change les paramètres l'émet
    aussi, quand le fil l'annonce. Aucun ordre n'est garanti avec
    `snapshotReady` : une vue lit `Snapshot.parameters`.

    Args:
        parameters: Les nouveaux paramètres, ceux que rend `parameters`.
    """
    shutDownChanged = Signal()
    """Émis une seule fois, quand `shutdown` a arrêté le moteur, après un éventuel `runStateChanged`."""

    # Internal signals towards the worker, always queued.
    __startRequested = Signal()
    __pauseRequested = Signal()
    __togglePauseRequested = Signal()
    __stepRequested = Signal()
    __tickRequested = Signal()
    __resetRequested = Signal()
    __configRequested = Signal(EngineConfig)
    __parametersRequested = Signal(object, int)
    __modificationRequested = Signal(object, bool)
    __acknowledgeRequested = Signal(int)
    __snapshotRequested = Signal()
    # Internal signal towards the facade itself, queued: drains the box at the next turn of the event loop.
    __drainRequested = Signal()

    def __init__(self, simulation: Sim, parent: QObject | None = None, *, threaded: bool = True) -> None:
        """Construit un moteur arrêté qui exécute *simulation*, et démarre son fil.

        Avant de démarrer son fil, le moteur lit la configuration que propose
        la simulation (`Simulation.engineConfig`) et ses paramètres
        (`Simulation.parameters`) : ce sont ses défauts, `defaultConfig` et
        `defaultParameters`, et il part d'eux. Il demande aussitôt un premier
        instantané : l'interface reçoit l'état initial sans rien demander.
        La livraison périodique démarre aussi, à `DefaultDeliveryPeriod`.
        Rien n'est livré avant le tour de boucle d'événements suivant : un
        slot branché juste après la construction, même après des réglages,
        reçoit l'état initial.

        Args:
            simulation: La simulation à exécuter. Le moteur la possède : elle ne
                s'appelle plus directement ensuite.
            parent: Le parent Qt du moteur.
            threaded: Faux pour garder la simulation dans le fil de
                l'interface, en débogage.

        Raises:
            TypeError: `Simulation.engineConfig` ne rend pas un `EngineConfig`.
        """
        super().__init__(parent)
        preferred = simulation.engineConfig()
        if not isinstance(preferred, EngineConfig):
            raise TypeError(f"{type(simulation).__name__}.engineConfig() must return an EngineConfig, "
                            f"got {preferred!r}")
        # Only the speed and the tick come from the simulation: the delivery keeps the absolute default.
        self.__defaultConfig: EngineConfig = EngineConfig(speed=preferred.speed, tickPeriod=preferred.tickPeriod)
        self.__config: EngineConfig = self.__defaultConfig
        self.__mailbox: SnapshotMailbox = SnapshotMailbox()
        self.__worker: _QSimulationWorker = _QSimulationWorker(simulation, self.__mailbox, config=self.__config)
        self.__defaultParameters: Any = self.__worker.appliedParameters()
        self.__parameters: Any = self.__defaultParameters
        # The number of the last request of parameters sent to the worker.
        self.__parametersRequest: int = 0
        self.__thread: QThread | None = QThread(self) if threaded else None
        self.__runState: QSimulationEngine.RunState = QSimulationEngine.RunState.Stopped
        self.__errorMessage: str = ""
        self.__lastSnapshot: Snapshot[Any] | None = None
        self.__requestPending: bool = False
        self.__drainPending: bool = False
        self.__shutDown: bool = False
        self.__droppedTime: float = 0.0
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
        self.__tickRequested.connect(worker.tickOnce, queued)
        self.__resetRequested.connect(worker.resetSimulation, queued)
        self.__configRequested.connect(worker.applyConfig, queued)
        self.__parametersRequested.connect(worker.applyParameters, queued)
        self.__modificationRequested.connect(worker.modifySimulation, queued)
        self.__acknowledgeRequested.connect(worker.acknowledgeSnapshot, queued)
        self.__snapshotRequested.connect(worker.deliverOnDemand, queued)
        self.__drainRequested.connect(self.__drainMailbox, queued)
        worker.deliveryReady.connect(self.__deliverNotifiedSnapshot, queued)
        worker.runStateChanged.connect(self.__recordRunState, queued)
        worker.errorOccurred.connect(self.__recordError, queued)
        worker.droppedTimeChanged.connect(self.__recordDroppedTime, queued)
        worker.parametersAdopted.connect(self.__adoptParameters, queued)

        application = QCoreApplication.instance()
        if application is not None:
            application.aboutToQuit.connect(self.shutdown)
        if self.__thread is not None:
            self.__thread.start()
        # The periodic delivery runs from the start: without it, the pulled
        # flow would deliver the initial state, then nothing more.
        if self.__config.deliveryPeriod > 0:
            self.__deliveryTimer.start(self.__config.deliveryPeriod)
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

    def isFinished(self) -> bool:
        """Vrai si le dernier instantané livré est celui d'une simulation finie (`Snapshot.finished`).

        Il suit la livraison : vrai dès le `snapshotReady` de l'instantané
        final, faux dès celui qui suit une réinitialisation.
        """
        return self.__lastSnapshot is not None and self.__lastSnapshot.finished

    def isThreaded(self) -> bool:
        """Vrai si la simulation s'exécute dans un fil secondaire, faux en mode sans fil."""
        return self.__thread is not None

    def isShutDown(self) -> bool:
        """Vrai après `shutdown` : le moteur ignore alors toute commande et ne livre plus rien."""
        return self.__shutDown

    # ====== API commandes ======

    @Slot()
    def start(self) -> None:
        """Démarre les tics, si le moteur est arrêté et la simulation n'est pas finie."""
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
    def tickOnce(self) -> None:
        """Calcule les pas d'un tic, comme en marche, et publie, si le moteur est arrêté.

        Le tic ajoute au temps dû la vitesse multipliée par la période du
        tic (`speed`, `tickPeriod`), puis calcule les pas entiers que ce
        temps contient. Il montre donc ce qu'une image montrerait en marche,
        à la vitesse courante. En ralenti, il peut ne calculer aucun pas : à
        ×0.1, avec un tic de 16 ms et un pas de 10 ms, le premier pas vient
        au septième tic. Le reste, moins d'un pas, attend le tic suivant ;
        après une pause, le premier tic reprend le reste du dernier tic en
        marche. `start`, `reset` et un changement de la période du tic le
        remettent à zéro. Au tic le plus rapide, une période de ``0``, et en
        flux `DeliveryPolicy.Lockstep`, un tic calcule un seul pas, comme
        `stepOnce`.

        Un tic en marche s'arrête à la fin de sa période et abandonne les
        pas dus qui n'y tiennent pas. Celui-ci n'a pas d'échéance : il
        calcule tous ses pas dus, même s'ils prennent plus longtemps, et
        n'ajoute rien à `droppedTime`. Il publie ensuite, même sans pas
        calculé. Le pas qui finit la simulation clôt le tic. Il est ignoré
        dans les mêmes cas que `stepOnce` : en marche, en erreur, après la
        fin de la simulation, et en flux synchrone avant l'accusé du
        dernier instantané.
        """
        self.__send(self.__tickRequested)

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

            engine.modify(lambda hand: hand.setRate(rate), reset=True)

        Un paramètre de la simulation, lui, se change par `changeParameters`,
        qui réinitialise de lui-même si le champ le demande.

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

    # ====== API configuration ======

    def config(self) -> EngineConfig:
        """La configuration demandée du moteur, à jour dès le retour d'un mutateur.

        Le fil du moteur l'applique entre deux tics. Par défaut :
        `defaultConfig`.
        """
        return self.__config

    @Slot(object)
    def setConfig(self, config: EngineConfig) -> None:
        """Remplace la configuration entière du moteur.

        Une configuration égale à l'actuelle ne change rien et n'émet aucun
        signal. Sinon, le moteur la retient, l'envoie d'un seul coup au fil
        du moteur, relance la livraison si sa période ou son flux change,
        puis émet `configChanged`. Le fil du moteur ne remet son décompte
        des pas dus à zéro que si la période du tic change. Après
        `shutdown`, la configuration demandée change encore, sans plus rien
        atteindre.

        Args:
            config: La nouvelle configuration.

        Raises:
            TypeError: *config* n'est pas un `EngineConfig`.
        """
        if not isinstance(config, EngineConfig):
            raise TypeError(f"config must be an EngineConfig, got {config!r}")
        self.__applyConfig(config)

    def defaultConfig(self) -> EngineConfig:
        """Rend la configuration par défaut du moteur, qui ne change jamais.

        Ce sont la vitesse et la période du tic que propose la simulation
        reçue à la construction (`Simulation.engineConfig`), avec la
        livraison de ``EngineConfig()``.
        """
        return self.__defaultConfig

    @Slot()
    def restoreDefaultConfig(self) -> None:
        """Rétablit la configuration par défaut, `defaultConfig`, comme `setConfig`."""
        self.setConfig(self.__defaultConfig)

    def speed(self) -> float:
        """La vitesse demandée, en secondes simulées par seconde réelle.

        Elle ne compte que si le tic a une période. Une valeur négative,
        infinie ou NaN vaut ``0`` : à cette vitesse, un moteur en marche reste
        en marche sans avancer.

        Par défaut : celle de `defaultConfig`, ``1.0`` si la simulation n'en
        propose pas d'autre.
        """
        return self.__config.speed

    @Slot(float)
    def setSpeed(self, factor: float) -> None:
        self.__applyConfig(replace(self.__config, speed=_sanitizedSpeed(factor)))

    def tickPeriod(self) -> int:
        """La période demandée du tic, en millisecondes ; ``0`` pour un pas par tic, au plus vite.

        Une valeur négative vaut ``0``.

        Par défaut : celle de `defaultConfig`, ``0`` si la simulation n'en
        propose pas d'autre.
        """
        return self.__config.tickPeriod

    @Slot(int)
    def setTickPeriod(self, milliseconds: int) -> None:
        self.__applyConfig(replace(self.__config, tickPeriod=max(int(milliseconds), 0)))

    def deliveryPeriod(self) -> int:
        """La période de livraison demandée, en millisecondes ; ``0`` pour livrer au plus vite.

        La livraison remet un instantané au fil de l'interface : le moteur y
        émet `snapshotReady`. Cette période sépare deux livraisons. Elle ne
        règle pas le calcul, que dicte la période du tic (`tickPeriod`), ni
        l'écran, que la vue redessine à chaque instantané reçu. Une valeur
        négative vaut ``0``. La période est sans effet en flux
        `DeliveryPolicy.Lockstep` : le tic dicte alors la livraison.

        Par défaut : `DefaultDeliveryPeriod`, ``16``. C'est un peu moins que
        l'intervalle d'un écran à 60 Hz (16,7 ms) : sur un tel écran, une
        livraison plus fréquente ne se verrait pas. Sur un écran à 120 ou
        144 Hz, elle se verrait : ``16`` y limite la vue à environ 62 images
        par seconde. ``0`` coûterait un aller-retour entre les fils à chaque
        instantané.
        """
        return self.__config.deliveryPeriod

    @Slot(int)
    def setDeliveryPeriod(self, milliseconds: int) -> None:
        self.__applyConfig(replace(self.__config, deliveryPeriod=max(int(milliseconds), 0)))

    def deliveryPolicy(self) -> DeliveryPolicy:
        """Le flux de livraison demandé : la façon dont l'interface obtient ses instantanés.

        Par défaut : `DeliveryPolicy.OnDemand`.
        """
        return self.__config.deliveryPolicy

    @Slot(DeliveryPolicy)
    def setDeliveryPolicy(self, policy: DeliveryPolicy) -> None:
        """Choisit le flux de livraison.

        Un instantané qui attend dans la boîte est livré au tour de boucle
        d'événements suivant, jamais pendant l'appel.

        Args:
            policy: Le nouveau flux.

        Raises:
            TypeError: *policy* n'est pas un `DeliveryPolicy`.
        """
        if not isinstance(policy, DeliveryPolicy):
            raise TypeError(f"policy must be a DeliveryPolicy, got {policy!r}")
        self.__applyConfig(replace(self.__config, deliveryPolicy=policy))

    # ====== API parameters ======

    def parameters(self) -> Any:
        """Les paramètres demandés de la simulation, à jour dès le retour d'un changement.

        Le fil du moteur les applique entre deux tics : une vue lit plutôt
        ceux d'un instantané, `Snapshot.parameters`. ``None`` pour une
        simulation sans paramètres.

        Par défaut : `defaultParameters`.
        """
        return self.__parameters

    @Slot(object)
    def setParameters(self, parameters: Any) -> None:
        """Remplace les paramètres entiers de la simulation.

        Des paramètres égaux aux actuels ne changent rien et n'émettent
        aucun signal. Sinon, le moteur les retient, envoie la demande au fil
        du moteur, à la suite des commandes déjà envoyées, puis émet
        `parametersChanged`. Le fil les applique entre deux tics : il
        réinitialise la simulation si un champ marqué ``reset`` change
        (`needsReset`). Après `shutdown`, les paramètres demandés changent
        encore, sans plus rien atteindre.

        Args:
            parameters: Les nouveaux paramètres, du type de `defaultParameters`.

        Raises:
            TypeError: La simulation n'a pas de paramètres, *parameters*
                n'est pas du type des siens, ou un champ n'a pas exactement
                le type de son annotation (un réel écrit ``10`` au lieu de
                ``10.0``).
        """
        default = self.__defaultParameters
        if default is None:
            raise TypeError("the simulation declares no parameters")
        if type(parameters) is not type(default):
            raise TypeError(f"parameters must be a {type(default).__name__}, got {type(parameters).__name__}")
        problems = simulation_contract._parameterTypeProblems(parameters)  # pyright: ignore[reportPrivateUsage]
        if problems:
            raise TypeError("; ".join(problems))
        if parameters == self.__parameters:
            return
        self.__parameters = parameters
        self.__parametersRequest += 1
        self.__send(self.__parametersRequested, parameters, self.__parametersRequest)
        self.parametersChanged.emit(parameters)

    def changeParameters(self, **changes: object) -> None:
        """Change quelques champs des paramètres, par leur nom.

        Les changements s'appliquent aux paramètres demandés, `parameters` :
        deux appels de suite s'ajoutent. Chaque valeur se convertit comme
        celle d'un fichier (`parametersFromDict`) : un entier donné à un
        champ réel devient un réel. Puis `setParameters` reçoit le résultat.
        Sans argument, rien ne change. Un vérificateur de types ne connaît
        pas les noms des champs : une faute de frappe lève `ValueError`, qui
        nomme le champ. ::

            engine.changeParameters(gravity=9.81, count=40)

        Args:
            **changes: Les nouvelles valeurs, aux noms des champs.

        Raises:
            TypeError: La simulation n'a pas de paramètres.
            ValueError: Un nom de champ inconnu, une valeur d'un type refusé,
                ou un domaine refusé par la classe des paramètres. Rien ne
                change alors.
        """
        if self.__defaultParameters is None:
            raise TypeError("the simulation declares no parameters")
        if changes:
            self.setParameters(parametersFromDict(self.__parameters, changes))

    def defaultParameters(self) -> Any:
        """Rend les paramètres par défaut, ceux de la simulation reçue à la construction, qui ne changent jamais.

        ``None`` pour une simulation sans paramètres.
        """
        return self.__defaultParameters

    @Slot()
    def restoreDefaultParameters(self) -> None:
        """Rétablit les paramètres par défaut, `defaultParameters`, comme `setParameters` ; rien sans paramètres."""
        if self.__defaultParameters is not None:
            self.setParameters(self.__defaultParameters)

    @Slot()
    def restoreDefaults(self) -> None:
        """Rétablit la configuration et les paramètres par défaut, puis réinitialise la simulation.

        Elle appelle `restoreDefaultConfig`, `restoreDefaultParameters`, puis
        `reset` : la simulation repart de son état initial, comme au départ,
        même depuis `RunState.Error`. Si un champ marqué ``reset`` revient à
        son défaut, le fil du moteur réinitialise deux fois de suite, sans
        pas entre les deux. `simulationReset` peut alors être émis deux fois,
        si une livraison s'intercale ; l'état livré est le même.
        """
        self.restoreDefaultConfig()
        self.restoreDefaultParameters()
        self.reset()

    # ====== API mesures ======

    def deliveryRate(self) -> float:
        """Rend le nombre d'instantanés livrés par seconde, mesuré sur une fenêtre d'une demi-seconde."""
        return self.__deliveryMeter.rate

    def deliveryLoad(self) -> float:
        """Rend la part du temps de l'interface passée dans les slots de `snapshotReady`, de 0 à 1."""
        return self.__deliveryMeter.load

    def droppedTime(self) -> float:
        """Rend le temps simulé abandonné depuis la dernière réinitialisation, en secondes.

        Ce sont les pas dus qu'un tic en retard n'a pas pu calculer
        (`Snapshot.lagging`). À la vitesse ×1, c'est le retard pris sur le
        temps réel ; à ×N, N fois ce retard. La valeur revient à ``0`` à
        chaque réinitialisation, et `simulationReset` la trouve déjà à ``0``.
        La pause et le démarrage la gardent : le retard d'une marche reprise
        s'y ajoute. La fin de la simulation et l'arrêt du moteur n'y ajoutent
        rien, ni le tic le plus rapide, ni le flux `DeliveryPolicy.Lockstep`,
        qui ne doivent aucun pas d'avance. Comme `runState`, elle suit le fil
        du moteur avec un tour de boucle d'événements de retard.
        """
        return self.__droppedTime

    # ====== privé ======

    def __send(self, signal: SignalInstance, *arguments: Any) -> None:
        if not self.__shutDown:
            signal.emit(*arguments)

    def __applyConfig(self, config: EngineConfig) -> None:
        # The whole configuration in one signal: the worker applies its fields between two ticks, none in between.
        old = self.__config
        if config == old:
            return
        self.__config = config
        self.__send(self.__configRequested, config)
        if not self.__shutDown and (config.deliveryPeriod != old.deliveryPeriod
                                    or config.deliveryPolicy is not old.deliveryPolicy):
            if config.deliveryPolicy is not old.deliveryPolicy:
                # A request of the previous flow would never be served.
                self.__requestPending = False
            self.__restartDelivery()
        self.configChanged.emit(config)

    def __restartDelivery(self) -> None:
        # Deliver what waits in the box: a box left full would silence the
        # notifications of the new configuration. The delivery waits for the
        # next turn of the event loop: snapshotReady is never emitted inside a
        # public call, so a slot connected right after a setting still gets it.
        self.__scheduleDrain()
        period, policy = self.__config.deliveryPeriod, self.__config.deliveryPolicy
        if period > 0 and policy is not DeliveryPolicy.Lockstep:
            self.__deliveryTimer.start(period)
        else:
            self.__deliveryTimer.stop()
        if policy is DeliveryPolicy.OnDemand and period == 0:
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
        snapshot, afterReset = self.__mailbox.takeWithReset()
        if snapshot is None:
            return
        # A reset ends the previous run: its end, already announced, does not count.
        wasFinished = self.isFinished() and not afterReset
        self.__lastSnapshot = snapshot
        if afterReset:
            # The worker sends its 0 before this snapshot; a timer of this thread may deliver the snapshot first.
            self.__droppedTime = 0.0
            self.simulationReset.emit()
        start = time.perf_counter()
        self.snapshotReady.emit(snapshot)
        self.__deliveryMeter.add(time.perf_counter() - start)
        if snapshot.finished and not wasFinished:
            self.simulationFinished.emit()
        if self.__config.deliveryPolicy is QSimulationEngine.DeliveryPolicy.Lockstep:
            # The slots of snapshotReady have run: the next tick may start.
            self.__send(self.__acknowledgeRequested, snapshot.stepCount)

    @Slot()
    def __deliverNotifiedSnapshot(self) -> None:
        Policy = QSimulationEngine.DeliveryPolicy
        if self.__shutDown or (self.__config.deliveryPolicy is Policy.Latest and self.__config.deliveryPeriod > 0):
            return
        self.__forwardSnapshot()
        if self.__config.deliveryPolicy is Policy.OnDemand:
            self.__requestPending = False
            if self.__config.deliveryPeriod == 0:
                self.__requestSnapshot()

    @Slot()
    def __pollDelivery(self) -> None:
        if self.__config.deliveryPolicy is QSimulationEngine.DeliveryPolicy.Latest:
            self.__forwardSnapshot()
        elif self.__config.deliveryPolicy is QSimulationEngine.DeliveryPolicy.OnDemand:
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

    @Slot(float)
    def __recordDroppedTime(self, seconds: float) -> None:
        if not self.__shutDown:
            self.__droppedTime = seconds

    @Slot(object, int)
    def __adoptParameters(self, parameters: Any, request: int) -> None:
        # A modification changed the parameters. A later request, still on its way, replaces them anyway.
        if self.__shutDown or request != self.__parametersRequest or parameters == self.__parameters:
            return
        self.__parameters = parameters
        self.parametersChanged.emit(parameters)


class _QSimulationWorker(QObject):
    """Seul objet qui touche la simulation ; vit dans le fil du moteur.

    Ses slots s'exécutent entre deux tics, jamais au milieu d'un pas. Les
    tests le construisent directement, avec une horloge factice, et appellent
    ses slots un à un.
    """

    deliveryReady = Signal()
    runStateChanged = Signal(QSimulationEngine.RunState)
    errorOccurred = Signal(str)
    # In seconds: a Signal(int) carries a 32-bit C int, too small for the nanoseconds of a few seconds.
    droppedTimeChanged = Signal(float)
    # A modification changed the parameters: the new object, and the number of the last request received.
    parametersAdopted = Signal(object, int)

    def __init__(self, simulation: Simulation[Any, Any], mailbox: SnapshotMailbox, *,
                 clock: Callable[[], int] = time.perf_counter_ns, config: EngineConfig = EngineConfig()) -> None:
        """Construit un worker arrêté qui possède *simulation*, et lit ses paramètres.

        Args:
            simulation: La simulation possédée.
            mailbox: La boîte où déposer les instantanés.
            clock: L'horloge, en nanosecondes entières ; `time.perf_counter_ns` par défaut.
            config: La configuration de départ ; seuls la vitesse, le tic et le flux comptent ici.
        """
        super().__init__()
        self.__simulation: Simulation[Any, Any] = simulation
        # The parameters applied last, by a request or adopted after a modification.
        self.__appliedParameters: Any = simulation.parameters()
        # The number of the last request of parameters received, 0 before the first.
        self.__parametersRequest: int = 0
        self.__mailbox: SnapshotMailbox = mailbox
        self.__clock: Callable[[], int] = clock
        self.__timer: QTimer = QTimer(self)
        self.__timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.__timer.timeout.connect(self.runTick)
        self.__runState: QSimulationEngine.RunState = QSimulationEngine.RunState.Stopped
        self.__policy: DeliveryPolicy = config.deliveryPolicy
        self.__speed: float = config.speed
        self.__tickPeriodMs: int = config.tickPeriod
        self.__stepCount: int = 0
        self.__time: float = 0.0
        self.__accumulatorNs: int = 0
        self.__lastTickNs: int = 0
        self.__lagging: bool = False
        self.__droppedNs: int = 0
        self.__awaitingAck: bool = False
        self.__requested: bool = False
        self.__publishedStep: int = -1
        # True from a successful reset until the next publication.
        self.__resetPending: bool = False
        # Simulation.finished, read after each step, reset and modification, always in the engine thread. False at
        # first: by the contract, a simulation is not finished in its initial state.
        self.__finished: bool = False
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

    def droppedNs(self) -> int:
        """Temps simulé des pas dus abandonnés depuis la dernière réinitialisation, en nanosecondes."""
        return self.__droppedNs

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

    def isFinished(self) -> bool:
        """Vrai si la simulation est finie, d'après sa dernière lecture de `Simulation.finished`."""
        return self.__finished

    def appliedParameters(self) -> Any:
        """Les derniers paramètres appliqués à la simulation, ou adoptés après une modification."""
        return self.__appliedParameters

    def isHalted(self) -> bool:
        """Vrai après `halt` : plus rien ne s'exécute."""
        return self.__halted

    def waitUntilHalted(self, seconds: float) -> bool:
        """Attend, depuis un autre fil, que `halt` ait été exécuté ; vrai s'il l'a été à temps."""
        return self.__haltDone.wait(seconds)

    # ====== API commandes ======

    @Slot()
    def startRunning(self) -> None:
        """Passe de `Stopped` à `Running` et démarre le timer, sauf si un accusé est attendu ; rien si la simulation est finie."""
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Stopped or self.__finished:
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
        """Démarre si arrêté, arrête si en marche ; rien en erreur ni si la simulation est finie."""
        if self.__runState is QSimulationEngine.RunState.Running:
            self.pauseRunning()
        else:
            self.startRunning()

    @Slot()
    def stepOnce(self) -> None:
        """Calcule un pas et le publie, à l'arrêt et avant la fin ; en flux synchrone, après l'accusé du précédent."""
        if (self.__halted or self.__runState is not QSimulationEngine.RunState.Stopped or self.__awaitingAck
                or self.__finished):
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
            self.__finished = bool(self.__simulation.finished)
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
        # Before the publication: the facade must hold 0 when it announces the reset.
        self.__droppedNs = 0
        self.droppedTimeChanged.emit(0.0)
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
        Sans *reset*, une modification qui rend la simulation finie arrête
        le moteur en marche, comme une fin atteinte par un pas. Une
        modification qui change les paramètres est annoncée à la façade
        (`parametersAdopted`).
        """
        if self.__halted or self.__runState is QSimulationEngine.RunState.Error:
            return
        try:
            modification(self.__simulation)
        except Exception:
            self.__announceChangedParameters()
            self.__fail()
            return
        self.__announceChangedParameters()
        if reset:
            self.resetSimulation()
            return
        try:
            self.__finished = bool(self.__simulation.finished)
            if self.__finished and self.__runState is QSimulationEngine.RunState.Running:
                self.__stopAtEnd()
            elif self.__runState is QSimulationEngine.RunState.Stopped:
                self.__publish()
        except Exception:
            self.__fail()

    @Slot(object)
    def applyConfig(self, config: EngineConfig) -> None:
        """Applique les champs de *config* qui diffèrent des siens : la vitesse, le tic, le flux.

        La période de livraison ne concerne que la façade. Le décompte des
        pas dus ne repart de zéro que si la période du tic change.
        """
        if config.speed != self.__speed:
            self.setSpeed(config.speed)
        if config.tickPeriod != self.__tickPeriodMs:
            self.setTickPeriod(config.tickPeriod)
        if config.deliveryPolicy is not self.__policy:
            self.setDeliveryPolicy(config.deliveryPolicy)

    @Slot(object, int)
    def applyParameters(self, parameters: Any, request: int) -> None:
        """Retient les paramètres de la demande numéro *request*, et réinitialise si un champ ``reset`` change.

        Arrêté, le worker publie ensuite ; en marche, l'effet vient au pas
        suivant, et un changement en direct qui finit la simulation l'arrête.
        Une simulation finie le reste sans réinitialisation. En erreur, il
        retient seulement.
        """
        self.__parametersRequest = request
        if self.__halted:
            return
        Run = QSimulationEngine.RunState
        try:
            old = self.__simulation.parameters()
            simulation_contract._assignParameters(self.__simulation, parameters)  # pyright: ignore[reportPrivateUsage]
            self.__appliedParameters = parameters
            if self.__runState is Run.Error:
                return
            if needsReset(old, parameters):
                self.resetSimulation()
                return
            if self.__runState is Run.Running:
                self.__finished = bool(self.__simulation.finished)
                if self.__finished:
                    self.__stopAtEnd()
            else:
                # Only a reset leaves the end: a finished simulation stays finished, without reading finished.
                if not self.__finished:
                    self.__finished = bool(self.__simulation.finished)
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

    @Slot(DeliveryPolicy)
    def setDeliveryPolicy(self, policy: DeliveryPolicy) -> None:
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
        ni publication. Le pas qui finit la simulation clôt le tic : le
        moteur passe à `Stopped` et publie l'état final, quel que soit le
        flux.
        """
        if self.__halted or self.__runState is not QSimulationEngine.RunState.Running or self.__awaitingAck:
            return
        # A tick that fell due before the halt command is served first: it must not start a step.
        if QThread.currentThread().isInterruptionRequested():
            return
        Policy = QSimulationEngine.DeliveryPolicy
        try:
            done = self.__advanceTick(self.__readDt(), manual=False)
            if self.__finished:
                self.__stopAtEnd()
            elif done > 0 and (self.__policy is not Policy.OnDemand or self.__requested):
                self.__publish()
        except Exception:
            self.__fail()

    @Slot()
    def tickOnce(self) -> None:
        """Calcule les pas d'un tic et publie, à l'arrêt et avant la fin ; en flux synchrone, après l'accusé.

        Le tic ajoute la vitesse multipliée par sa période au temps dû,
        comme un tic en marche, puis calcule les pas entiers qu'il contient,
        le reste gardé. Il n'a pas d'échéance : aucun pas dû n'est
        abandonné. Au tic le plus rapide et en flux synchrone, il calcule un
        pas. Il publie même sans pas calculé.
        """
        if (self.__halted or self.__runState is not QSimulationEngine.RunState.Stopped or self.__awaitingAck
                or self.__finished):
            return
        try:
            self.__advanceTick(self.__readDt(), manual=True)
            # A tick at rest is never late; the end it may reach is not a delay either.
            self.__lagging = False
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

    def __advanceTick(self, dt: float, *, manual: bool) -> int:
        # The steps of one tick, running or manual. At the fastest tick and in lockstep, one step. Otherwise the
        # accumulator gains the time of the tick times the speed: the wall time elapsed since the last tick when
        # running, the tick period for a manual tick. A running tick stops at its deadline, its own period, and
        # drops the steps due that did not fit; a manual tick has no deadline, since no other tick waits for it.
        if self.__policy is DeliveryPolicy.Lockstep or self.__tickPeriodMs == 0:
            done = self.__advance(1, dt, None)
            self.__lagging = False
            return done
        dtNs = round(dt * 1e9)
        periodNs = self.__tickPeriodMs * 1_000_000
        if manual:
            elapsedNs, deadlineNs = periodNs, None
        else:
            now = self.__clock()
            elapsedNs, deadlineNs = now - self.__lastTickNs, now + periodNs
            self.__lastTickNs = now
        self.__accumulatorNs += round(elapsedNs * self.__speed)
        owed = self.__accumulatorNs // dtNs
        # The budget of a running tick is its own period: at least one step, then the deadline rules.
        done = self.__advance(owed, dt, deadlineNs)
        self.__accumulatorNs -= done * dtNs
        self.__lagging = done < owed
        if self.__lagging:
            self.__accumulatorNs %= dtNs
            # The end of the simulation and the halt of the thread also close the tick early: not a delay.
            if not self.__finished and not QThread.currentThread().isInterruptionRequested():
                self.__droppedNs += (owed - done) * dtNs
                self.droppedTimeChanged.emit(self.__droppedNs / 1e9)
        return done

    def __advance(self, count: int, dt: float, deadlineNs: int | None) -> int:
        thread = QThread.currentThread()
        start = self.__clock()
        done = 0
        try:
            while done < count and not self.__finished:
                self.__simulation.step()
                done += 1
                # Read after each step: no step follows the one that ends the simulation.
                self.__finished = bool(self.__simulation.finished)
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
        frozenState = self.__simulation.frozenState()
        self.__copyMeter.add((self.__clock() - start) / 1e9)
        snapshot = Snapshot(self.__time, self.__stepCount, dt, frozenState, self.__stepMeter.rate, self.__lagging,
                            self.__stepMeter.load, self.__copyMeter.load, self.__finished,
                            self.__simulation.parameters())
        self.__publishedStep = self.__stepCount
        self.__requested = False
        if self.__policy is QSimulationEngine.DeliveryPolicy.Lockstep:
            self.__awaitingAck = True
            self.__timer.stop()
        notify = self.__mailbox.put(snapshot, afterReset=self.__resetPending)
        self.__resetPending = False
        # The synchronous and pulled flows are already bounded by the
        # acknowledgement or the request: they always notify, so that a box
        # left full by the pushed flow cannot block them.
        if notify or self.__policy is not QSimulationEngine.DeliveryPolicy.Latest:
            self.deliveryReady.emit()

    def __announceChangedParameters(self) -> None:
        # A modification may assign new parameters: the facade adopts them, unless a later request replaces them.
        try:
            current = self.__simulation.parameters()
        except Exception:
            return
        if current is not self.__appliedParameters and current != self.__appliedParameters:
            self.__appliedParameters = current
            self.parametersAdopted.emit(current, self.__parametersRequest)

    def __stopAtEnd(self) -> None:
        # Like a pause, but the final state is published whatever the flow: the interface must see the end.
        self.__timer.stop()
        self.__lagging = False
        self.__resetMeters()
        self.__setRunState(QSimulationEngine.RunState.Stopped)
        self.__publish()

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
