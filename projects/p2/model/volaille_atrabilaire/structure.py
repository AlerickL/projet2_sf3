from __future__ import annotations
from projects.p2.model.volaille_atrabilaire.liens import Liens
from projects.p2.model.volaille_atrabilaire.points import Points

class Structure:
    def __init__(self, points : Points, liens : Liens, chemin : str) -> None:
        self.__points : Points = points
        self.__liens : Liens = liens
        self.__chemin : str = chemin

    @property
    def points(self) -> Points:
        return self.__points

    @property
    def liens(self) -> Liens:
        return self.__liens

    @property
    def chemin(self) -> str | None:
        return self.__chemin

    @chemin.setter
    def chemin(self, chemin : str) -> None:
        if chemin is None:
            pass
        self.__chemin = chemin

    @staticmethod
    def charger(chemin : str | None) -> Structure:

        # DEFINIR AVEC LE CHEMIN DU FICHIER DE STRUCTURE
        __points : Points = None
        __liens : Liens = None

        __struct = Structure(__points, __liens, chemin)
        __struct.chemin = chemin

        return __struct

    def step(self, dt : float) -> None:
        pass

    def reset(self) -> None:
        self = self.charger()

    
