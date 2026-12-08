from typing import override
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule

class Gravite(Modificateur):

    @override
    def appliquer(self, params : VolailleParams, sujet : ObjetSimule) -> None:
        sujet.forces[:, 1] -= params.gravite * sujet.masse(params)