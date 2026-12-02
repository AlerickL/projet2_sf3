"""Couche ``core`` du moteur de simulation : le contrat, la vérification, le moteur et la mesure du fil de l'interface.

Réexporte ce qu'une application importe, pour un seul import court. Les
modules de cette couche n'importent que ``QtCore``.
"""

from .q_simulation_engine import QSimulationEngine
from .q_thread_load_meter import QThreadLoadMeter
from .simulation_check import checkSimulation
from .simulation_contract import (DeliveryPolicy, EngineConfig, Simulation, Snapshot, frozenCopy, needsReset,
                                  parametersFromDict, parametersToDict, periodForRate)

__all__ = ["DeliveryPolicy", "EngineConfig", "QSimulationEngine", "QThreadLoadMeter", "Simulation", "Snapshot",
           "checkSimulation", "frozenCopy", "needsReset", "parametersFromDict", "parametersToDict", "periodForRate"]
