import numpy as np
from numpy.typing import NDArray
from objet_sim import ObjetSim
from parametre import Parametre, Information
from typing import override

class Points(ObjetSim):
    def __init__(self, pos : NDArray[np.float64], masse : float):
        super().__init__(pos)
        self.__masse : Parametre[float] = Parametre(Information("masse (kg)", "La masse de chaque masse ponctuelle."), masse, 100, 0.1)
        self._params.append(self.__masse)

    @property
    @override
    def masse(self) -> float:
        return self.__masse.valeur
    