"""Garde des moteurs de simulation d'une page : pause quand elle est cachée, arrêt au rejeu.

Plomberie de l'application `simulab` de `learning_app`, sur le patron de
`common/q_timer_pause.py` : un moteur en marche ne tourne pas pendant que
l'étudiant lit une autre notion, et le rejeu des étapes ne laisse aucun
moteur derrière lui. Décrite en mots dans l'explication de la première
étape qui crée un moteur, jamais montrée.

Dépendance locale assumée : le moteur de simulation d'edustem
(`simulation/core/q_simulation_engine.py`), que cet outil garde.
"""

from __future__ import annotations

from typing import Any, override

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QWidget
from shiboken6 import isValid

from ...simulation.core.q_simulation_engine import QSimulationEngine


class QEngineGuard(QObject):
    """Filtre d'événements qui met en pause les moteurs d'une page cachée, et relance au retour ceux qui tournaient.

    Les moteurs gardés sont les enfants Qt de la page, à toute profondeur,
    trouvés au moment de chaque événement : un moteur créé par une étape
    est gardé sans être déclaré.

    .. rubric:: Au masquage

    À l'événement `Hide` de la page, chaque moteur dont l'état de marche
    est `QSimulationEngine.RunState.Running` est retenu. Tous les moteurs qui ne
    sont pas arrêtés pour de bon reçoivent ensuite `pause()`. Un moteur
    arrêté l'ignore ; mais une commande `start()` encore en route vers son
    fil est ainsi suivie d'une pause, et aucun moteur ne tourne pendant que
    la page est cachée. L'état de marche d'un moteur suit une commande avec un tour
    de boucle d'événements de retard : un tel moteur n'est pas retenu, et
    reste arrêté au retour.

    .. rubric:: Au retour

    À l'événement `Show`, seuls les moteurs retenus repartent, par
    `start()`. Un moteur arrêté par la notion elle-même reste arrêté. Un
    moteur détruit ou arrêté pour de bon (`shutdown()`) entre-temps est
    oublié. `pausedEngines()` rend les moteurs qui attendent le retour de
    la page.

    .. rubric:: Durée de vie

    Enfant Qt de la page, installé comme filtre sur elle : détruit avec
    elle, sans autre gestion.

    See Also:
        `pauseEnginesWhileHidden`, `shutDownEngines`.
    """

    def __init__(self, page: QWidget) -> None:
        """Installe le filtre sur *page*.

        Args:
            page: La page de la notion, parent des moteurs qu'elle crée.
        """
        super().__init__(page)
        self.__page: QWidget = page
        self.__pausedEngines: list[QSimulationEngine[Any]] = []
        page.installEventFilter(self)

    # ====== API: state ======

    def pausedEngines(self) -> list[QSimulationEngine[Any]]:
        """Les moteurs mis en pause par le masquage de la page, qui repartiront à son retour."""
        return list(self.__pausedEngines)

    # ====== Events ======

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.Hide:
            self.__pauseEngines()
        elif event.type() == QEvent.Type.Show:
            self.__resumeEngines()
        return False

    # ====== Private ======

    def __pauseEngines(self) -> None:
        children: list[QSimulationEngine[Any]] = self.__page.findChildren(QSimulationEngine)
        engines = [engine for engine in children if not engine.isShutDown()]
        for engine in engines:
            if engine.runState() is QSimulationEngine.RunState.Running and engine not in self.__pausedEngines:
                self.__pausedEngines.append(engine)
            # Also cancels a start() still queued towards the engine thread: commands run in order.
            engine.pause()

    def __resumeEngines(self) -> None:
        engines, self.__pausedEngines = self.__pausedEngines, []
        for engine in engines:
            if isValid(engine) and not engine.isShutDown():
                engine.start()


def pauseEnginesWhileHidden(page: QWidget) -> QEngineGuard:
    """Met en pause les moteurs de *page* tant qu'elle est cachée ; appelée une fois, dans `__init__` de la notion.

    Args:
        page: La page de la notion, parent des moteurs qu'elle crée.

    Returns:
        Le filtre installé, enfant de *page*.
    """
    return QEngineGuard(page)


def shutDownEngines(page: QWidget) -> None:
    """Arrête pour de bon et détruit chaque moteur enfant de *page* ; appelée par `_resetState`.

    Chaque moteur est arrêté par `shutdown()`, qui attend la fin du pas en
    cours, puis retiré de la page et détruit au prochain tour de boucle
    d'événements. Un moteur déjà arrêté pour de bon est seulement détruit.

    Args:
        page: La page de la notion, parent des moteurs qu'elle crée.
    """
    engines: list[QSimulationEngine[Any]] = page.findChildren(QSimulationEngine)
    for engine in engines:
        engine.shutdown()
        engine.setParent(None)
        engine.deleteLater()
