from typing import override
import numpy as np
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau

class Trainee(Modificateur):
    @override
    def appliquer(self, params:VolailleParams) -> None:
        for sujet in self.sujets:
            vitesse_relative = params.vent - sujet.vitesse
            v = np.linalg.vector_norm(vitesse_relative)
            if isinstance(sujet, Oiseau):
                f = 0.5 * params.densite_air * 2*np.pi*params.rayon_oiseau**2 * params.coefficient_trainee * v**2
                sujet.forces += (vitesse_relative / v) * f
            else:
                c_x = 1.05
                f = 0.5 * params.densite_air * params.aire_mur * c_x * v**2
                sujet.forces += (vitesse_relative / v)