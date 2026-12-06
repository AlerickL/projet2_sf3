import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.structure import Structure
from projects.p2.model.volaille_atrabilaire.liens import Liens
from projects.p2.model.volaille_atrabilaire.points import Points

from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy, periodForRate
from dataclasses import dataclass
from typing import override
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.modificateurs_concrets import *

@dataclass(frozen=True)
class VolailleState:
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


class VolailleAtrabilaireSim(Simulation[VolailleState, VolailleParams]):
    def __init__(self, parametres : VolailleParams = VolailleParams()):
        super().__init__(parametres)
        self.__structure : Structure = Structure(Points(np.array([[]])),Liens(np.array([]),np.array([])),"")
        self.__oiseau : Oiseau = Oiseau(np.array([[100,100]],dtype=np.float64))
        self.__modificateurs : list[Modificateur] = [Gravite(), Trainee()] # TODO : Ajouter les modificateurs additionels
        self.__modificateurs[0].ajouter_sujet(self.__oiseau)
        
        self.reset()

    @property
    @override
    def dt(self) -> float:
        return self.parameters().dt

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

    @override
    def frozenState(self) -> VolailleState:
        p = self.parameters()
        return VolailleState(frozenCopy(self.__structure.points),frozenCopy(self.__structure.liens),frozenCopy(self.__oiseau.position),frozenCopy(self.__oiseau.vitesse),self.oiseau.masse(p),frozenCopy(self.oiseau.avoir_acceleration(p)),p.gravite)

    @override
    def step(self) -> None:
        params = self.parameters()
        for modificateur in self.__modificateurs:
            modificateur.appliquer(params)
        self.oiseau.step(params)
        self.structure.step(params)

    @override
    def reset(self) -> None:
        pass

    @override
    def engineConfig(self) -> EngineConfig:
        return EngineConfig(tickPeriod=periodForRate(60))