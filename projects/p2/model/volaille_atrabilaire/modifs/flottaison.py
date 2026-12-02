from modificateur import Modificateur
from objet_physique import ObjetPhysique
from parametre import Parametre, Information
from typing import override

class flottaison(Modificateur):
    def __init__(self, info : Information, params : list[Parametre]):
        super().__init__(info, params)

    @override
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass