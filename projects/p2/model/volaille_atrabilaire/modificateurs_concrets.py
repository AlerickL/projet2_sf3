from typing import override
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Gravite(Modificateur):

    @override
    def appliquer(self,params:VolailleParams) -> None:
        p = params
        for sujet in self.sujets: 
            sujet.forces[:,1] -= p.gravite * sujet.masse(p)

        
