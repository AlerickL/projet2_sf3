from __future__ import annotations
from abc import ABC, abstractmethod
import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class ObjetSimule(ABC):
    def __init__(self, position : NDArray[np.float64]) -> None:
        self.__position_de_base : NDArray[np.float64] = position.copy()
        self._position : NDArray[np.float64] = position.copy()
        self._vitesse : NDArray[np.float64] = np.zeros_like(position, dtype=np.float64)
        self._forces : NDArray[np.float64] = np.zeros_like(position, dtype=np.float64)
    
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
    def masse(self, params : VolailleParams) -> float:
        pass

    def step(self, params : VolailleParams) -> None:
        self._vitesse[:, :] += self.avoir_acceleration(params) * params.dt
        self._position[:, :] += self._vitesse[:, :] * params.dt
        self._forces[:, :] = 0.0
    
    def reset(self) -> None:
        self._vitesse[:, :] = 0.0
        self._forces[:, :] = 0.0
        self._position[:, :] = self.__position_de_base.copy()

    def avoir_acceleration(self, params):
        return self._forces / self.masse(params) 
