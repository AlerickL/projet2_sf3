from modificateur import Modificateur
from objet_physique import ObjetPhysique
from parametre import Parametre, Information
from typing import override

class Flottaison(Modificateur):
    def __init__(self):
        self.__h : Parametre[float] = Parametre(Information("Hauteur de l'eau (m)"))
        super().__init__(Information(""), [self.__h])

    @override
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass