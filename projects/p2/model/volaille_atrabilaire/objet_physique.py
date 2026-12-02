from abc import ABC, abstractmethod

import numpy as np
from numpy.typing import NDArray

class ObjetPhysique(ABC):
    def __init__(self, pos : NDArray[np.float64]):
        self.__position_initale : NDArray[np.float64] = pos
        self._position : NDArray[np.float64] = pos.copy()
        self._vitesse : NDArray[np.float64] = np.zeros_like(pos)
        self._forces : NDArray[np.float64] = np.zeros_like(pos)

    @property
    def position(self) -> NDArray[np.float64]:
        return self._position

    @property
    def vitesse(self) -> NDArray[np.float64]:
        return self._vitesse

    @property
    def forces(self) -> NDArray[np.float64]:
        return self._forces

    @abstractmethod
    @property
    def masse(self) -> float:
        pass

    def step(self, dt : float) -> None:
        self.vitesse += self.forces / self.masse * dt
        self.pos += self.vitesse * dt
        self.forces[:, :] = 0

    def reset(self) -> None:
        self.position[:, :] = self.__position_initale
        self.vitesse[:, :] = 0
        self.forces[:, :] = 0