from typing import override
import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau



class Slingshot(Modificateur):
    def __init__(self) -> None:
        super().__init__()
        self.__slingshot_termine : bool = False

    @override
    def appliquer(self, params : VolailleParams, sujet : ObjetSimule) -> None:
        distance_slingshot = params.distanceSlingshot

        if isinstance(sujet, Oiseau):
            if sujet.position[0, 0] < distance_slingshot and not self.__slingshot_termine:
                p_slingshot : NDArray = np.array([distance_slingshot, params.hauteurSlingshot])
                d : NDArray = p_slingshot - sujet.position[0]
                sujet.forces[:] += params.rappelSlingshot *  d
                sujet.forces[:, 1] += params.gravite * sujet.masse(params)
            elif sujet.position[0, 0] > distance_slingshot:
                self.__slingshot_termine = True

    @override
    def reset(self) -> None:
        self.__slingshot_termine = False
