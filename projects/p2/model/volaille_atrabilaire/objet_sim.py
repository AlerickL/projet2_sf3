from abc import ABC
import numpy as np
from numpy.typing import NDArray
from parametre import Parametre
from modificateur import Modificateur
from objet_physique import ObjetPhysique

class ObjetSim(ObjetPhysique, ABC):
    def __init__(self, pos : NDArray[np.float64]):
        super().__init__(pos)
        self._params : list[Parametre] = []
        self._mods : list[Modificateur] = []

    @property
    def params(self) -> list[Parametre]:
        return self._params

    @property
    def mods(self) -> list[Modificateur]:
        return self._mods

    def reset(self) -> None:
        super().reset()
        for param in self.__params:
            param.reset()
