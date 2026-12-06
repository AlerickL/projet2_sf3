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
            V = np.linalg.vector_norm(vitesse_relative)
            if isinstance(sujet, Oiseau):
                Fx = 0.5 * params.densite_air * 2*np.pi*params.rayon_oiseau**2 * params.coefficient_trainee * V**2
                sujet.forces += (vitesse_relative / V) * Fx
            else:
                Cx = 1.05
                Fx = 0.5 * params.densite_air * params.aire_mur * Cx * V**2
                sujet.forces += (vitesse_relative / V)