from abc import ABC

import numpy as np
from numpy.typing import NDArray

class ObjetPhysique(ABC):
    def __init__(self, pos : NDArray[np.float64]):
        self._pos : NDArray[np.float64] = pos
        self._vitesse : NDArray[np.float64] = np.zeros_like(2)
        self._forces : NDArray[np.float64] = np.zeros_like(2)
        self._masse : float = 0.0

    @property
    def pos(self) -> NDArray[np.float64]:
        return self._pos    

    @property
    def vitesse(self) -> NDArray[np.float64]:
        return self._vitesse

    @property
    def forces(self) -> NDArray[np.float64]:
        return self._forces

    @property
    def masse(self) -> float:
        return self._masse

    def step(self, dt : float) -> None:
        pass

    def reset(self) -> None:
        pass