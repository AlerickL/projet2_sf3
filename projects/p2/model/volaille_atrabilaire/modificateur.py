from abc import ABC, abstractmethod
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Modificateur(ABC):
    def __init__(self):
        self.__sujets : list[ObjetSimule] = []

    @property
    def sujets(self) -> list[ObjetSimule]:
        return self.__sujets

    @abstractmethod
    def appliquer(self, params : VolailleParams) -> None:
        pass 

    def ajouter_sujet(self, sujet : ObjetSimule):
        if not isinstance(sujet, ObjetSimule):
            raise TypeError("sujet doit être de type ObjetSimule")
        if not (sujet in self.sujets):
            self.__sujets.append(sujet)

    def retirer_sujet(self, sujet : ObjetSimule):
        if not isinstance(sujet, ObjetSimule):
            raise TypeError("sujet doit être de type ObjetSimule")
        self.__sujets.remove(sujet)
    
    def reset(self) -> None:
        pass