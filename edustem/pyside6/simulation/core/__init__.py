"""Couche ``core`` du moteur de simulation : le contrat, la vérification et le moteur.

Réexporte ce qu'une application importe, pour un seul import court. Les
modules de cette couche n'importent que ``QtCore``.
"""

from .q_simulation_engine import QSimulationEngine, periodForRate
from .simulation_check import check_simulation
from .simulation_contract import Simulation, Snapshot, frozen_copy

__all__ = ["QSimulationEngine", "Simulation", "Snapshot", "check_simulation", "frozen_copy", "periodForRate"]
