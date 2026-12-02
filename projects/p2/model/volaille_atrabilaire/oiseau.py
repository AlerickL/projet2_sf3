import numpy as np
from numpy.typing import NDArray
from objet_sim import ObjetSim
from projects.p2.model.volaille_atrabilaire.parametre import Parametre, Information
from typing import override

class Oiseau(ObjetSim):
    def __init__(self, pos : NDArray[np.float64]):
        super().__init__(pos)
        self.__rayon : Parametre[float] = Parametre(Information("Rayon (m)"), 0.5, 1.0, 0.1)
        self.__graisse : Parametre[float] = Parametre(Information("Taux de graisse (kg/m^3)", "Nous approximons l'oiseau comme une boule de graisse."), 0.25, 100, 0.1)
        self._params.append(self.__rayon)
        self._params.append(self.__graisse)

    @property
    def volume(self) -> float:
        return (4/3) * np.pi * self.__rayon.valeur ** 3

    @property
    @override
    def masse(self) -> float:
        return self.volume * self.__graisse.valeur