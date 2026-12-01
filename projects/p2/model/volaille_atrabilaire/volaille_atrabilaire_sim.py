from etat_simulation import EtatSimulation 
from structure import Structure
from oiseau import Oiseau

from edustem.pyside6.simulation.core.simulation_contract import Simulation
class VolailleAtrabilaireSim(Simulation):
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