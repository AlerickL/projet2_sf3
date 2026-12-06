from typing import override
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Flottaison(Modificateur):
    @override
    def appliquer(self, params:VolailleParams) -> None:
        # TODO : Ajoutons la flottaison si nous avons le temps
        pass