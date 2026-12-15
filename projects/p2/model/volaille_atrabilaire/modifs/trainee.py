from typing import override
import numpy as np
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau

class Trainee(Modificateur):
    @override
    def appliquer(self, params : VolailleParams, sujet : ObjetSimule) -> None:
        vitesse_relative = (np.array([params.vent]) - sujet.vitesse) / 1000.0
        V = np.linalg.vector_norm(vitesse_relative, axis=1)
        mask = V != 0
        if not np.any(mask):
            return
        if isinstance(sujet, Oiseau):
            Fx = 500 * params.densiteAir * 2 * np.pi * params.rayonOiseau ** 2 * params.coefficientTraineeOiseau * V[mask] ** 2
            sujet.forces[mask, :] += (vitesse_relative[mask, :] / V[mask, np.newaxis]) * Fx[:, np.newaxis]
        else:
            Fx = 500 * params.densiteAir * params.aireMur * params.coefficientTraineeMur * V[mask]**2
            sujet.forces[mask, :] += (vitesse_relative[mask, :] / V[mask, np.newaxis]) * Fx[:, np.newaxis]
