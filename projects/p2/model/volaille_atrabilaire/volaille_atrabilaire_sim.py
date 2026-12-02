import numpy as np
from numpy.typing import NDArray
from structure import Structure
from oiseau import Oiseau
from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy, periodForRate
from dataclasses import dataclass

@dataclass(frozen=True)
class EtatSimulation:
    position_structure : NDArray[np.float64]
    liens_structure : NDArray[np.float64]
    position_oiseau : NDArray[np.float64]
    vitesse_oiseau : float
    masse_oiseau : float
    acceleration_oiseau : float
    gravite : float

    def energie_cinetique(self) -> float:
        return 0.5 * self.masse_oiseau * self.vitesse_oiseau ** 2

    def energie_potentielle(self) -> float:
        return self.masse_oiseau * self.gravite * self.position_oiseau[1]

@dataclass(frozen=True)
class ParametresSimulation:
    pass

class VolailleAtrabilaireSim(Simulation[EtatSimulation]):
    def __init__(self):
        super().__init__()
        self.__dt : float = 0
        self.__structure : Structure = None
        self.__oiseau : Oiseau = None
        
        self.lancement_sim()

    @property
    def dt(self) -> float:
        return self.__dt

    @property
    def structure(self) -> Structure:
        return self.__structure

    @structure.setter
    def structure(self, structure : Structure) -> None:
        self.__structure = structure

    @property
    def oiseau(self) -> Oiseau:
        return self.__oiseau

    @oiseau.setter
    def oiseau(self, oiseau : Oiseau) -> None:
        self.__oiseau = oiseau

    def lancement_sim(self) -> None:
        pass

    def frozen_state(self) -> EtatSimulation:
        pass

    def step(self) -> None:
        pass

    def reset(self) -> None:
        pass