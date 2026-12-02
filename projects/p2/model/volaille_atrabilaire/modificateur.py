from abc import ABC, abstractmethod
from information import Information
from parametre import Parametre
from objet_physique import ObjetPhysique

class Modificateur(ABC):
    def __init__(self, info : Information, params : list[Parametre]):
        self.__info = info
        self.__params = params

    @abstractmethod
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass
    
    def reset(self) -> None:
        for param in self.__params:
            param.reset()