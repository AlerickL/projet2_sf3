from modificateur import Modificateur
from objet_physique import ObjetPhysique
from parametre import Parametre, Information
from typing import override

class Trainee(Modificateur):
    def __init__(self):
        super().__init__(Information("Trainée", "Applique la friction de l'air sur les éléments en mouvement de la simulation."), [])

    @override
    def appliquer(self, objet : ObjetPhysique, dt : float) -> None:
        pass