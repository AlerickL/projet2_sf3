from dataclasses import dataclass

@dataclass
class Information:
    nom: str
    description: str = ""

class Parametre[T]:
    def __init__(self, info : Information, valeur_initiale : T, maximum : T | None, minimum : T | None):
        self.__info = info
        self.__valeur : T = valeur_initiale
        self.__valeur_initiale : T = valeur_initiale
        self.__maximum : T | None = maximum
        self.__minimum : T | None = minimum
        self.__actif : bool = True

    @property
    def info(self) -> Information:
        return self.__info

    @property
    def valeur(self) -> T:
        return self.__valeur

    @valeur.setter
    def valeur(self, val : T) -> None:
        if self.maximum >= val >= self.minimum:
            self.__valeur = val

    @property
    def maximum(self) -> T | None:
        return self.__maximum

    @property
    def minimum(self) -> T | None:
        return self.__minimum
    
    @property
    def actif(self) -> bool:
        return self.__actif

    def reset(self) -> None:
        self.__valeur = self.__valeur_initiale
        self.__actif = True