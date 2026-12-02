from modificateur import Modificateur
from objet_physique import ObjetPhysique
from parametre import Parametre, Information
from typing import override

class Gravite(Modificateur):
    def __init__(self):
        self.__g : Parametre[float] = Parametre(Information("Constante gravitationelle (m/s^2)"))
        super().__init__(Information(""), [self.__g])

    @override
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass