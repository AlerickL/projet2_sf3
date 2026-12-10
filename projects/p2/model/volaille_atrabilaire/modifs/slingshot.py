from typing import override
import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau



class Slingshot(Modificateur):

    @override
    def appliquer(self, params : VolailleParams, sujet : ObjetSimule) -> None:
        distance_slingshot = params.distance_slingshot

        if isinstance(sujet, Oiseau) and sujet.position[0, 0] < distance_slingshot:
            p_slingshot : NDArray = np.array([distance_slingshot, params.hauteur_slingshot])
            d : NDArray = p_slingshot - sujet.position[0]            
            sujet.forces[:] += params.constante_rappel *  d
            sujet.forces[:, 1] += params.gravite * sujet.masse(params)
  
        