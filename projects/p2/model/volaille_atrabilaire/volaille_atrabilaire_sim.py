import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.structure import Structure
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
    liens_structure : NDArray[np.int32]
    position_oiseau : NDArray[np.float64]
    vitesse_oiseau : NDArray[np.float64]
    acceleration_oiseau : NDArray[np.float64]
    masse_oiseau : float
    gravite : float
    rayon_oiseau : float
    position_slingshot : tuple[float, float]

    def energie_cinetique(self) -> float:
        return 0.5 * self.masse_oiseau * np.linalg.norm(self.vitesse_oiseau[0]) ** 2

    def energie_potentielle(self) -> float:
        return self.masse_oiseau * self.gravite * (self.position_oiseau[0,1] - self.rayon_oiseau)


class VolailleAtrabilaireSim(Simulation[VolailleState, VolailleParams]):
    def __init__(self, parametres : VolailleParams = VolailleParams()):
        from projects.p2.model.volaille_atrabilaire.application_collision import AppliquerCollision
        super().__init__(parametres)
        self.__structure : Structure = Structure.construire_structure(3, 7, 15, parametres.rayonPoints, 5)
        self.__oiseau : Oiseau = Oiseau(np.array([[0, 2]], np.float64))
        self.__modificateurs : list[Modificateur] = [Gravite(), Trainee(), Slingshot()]
        self.__collisions : AppliquerCollision = AppliquerCollision(self)
        for mod in self.__modificateurs:
            mod.ajouter_sujet(self.oiseau)
            mod.ajouter_sujet(self.structure.points)
        self.__modificateurs[0].ajouter_sujet(self.__structure.points)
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
    def engineConfig(self) -> EngineConfig:
        return EngineConfig(tickPeriod=periodForRate(60.0))

    @override
    def frozenState(self) -> VolailleState:
        p = self.parameters()
        return VolailleState(frozenCopy(self.__structure.points.position),
                             frozenCopy(self.__structure.liens.liaisons),
                             frozenCopy(self.__oiseau.position),
                             frozenCopy(self.__oiseau.vitesse),
                             frozenCopy(self.oiseau.avoir_acceleration(p)),
                             self.oiseau.masse(p),
                             p.gravite,
                             p.rayonOiseau,
                             (p.distanceSlingshot, p.hauteurSlingshot))

    @override
    def step(self) -> None:
        params = self.parameters()
        for modificateur in self.__modificateurs:
            modificateur.appliquer_tout(params)
        self.__collisions.appliquer_sol(params)
        self.__collisions.appliquer_mur(params)
        self.oiseau.step(params)
        self.structure.step(params)

    @override
    def reset(self) -> None:
        self.__oiseau.reset()
        self.__structure.reset()
        for mod in self.__modificateurs:
            mod.reset()
