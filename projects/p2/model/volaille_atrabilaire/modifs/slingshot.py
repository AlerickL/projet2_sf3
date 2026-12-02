from modificateur import Modificateur
from objet_physique import ObjetPhysique
from information import Information
from parametre import Parametre

class Slingshot(Modificateur):
    def __init__(self, info : Information, params : list[Parametre]):
        super().__init__(info, params)
    
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass