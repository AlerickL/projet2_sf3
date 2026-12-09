from typing import override
import numpy as np
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau

class Trainee(Modificateur):

    @override
    def appliquer(self, params : VolailleParams, sujet : ObjetSimule) -> None:
        vitesse_relative = params.vent - sujet.vitesse
        V = np.linalg.vector_norm(vitesse_relative, axis=1)
        mask = V != 0
        if not np.any(mask):
            return
        if isinstance(sujet, Oiseau):
            Fx = 0.5 * params.densite_air / 1e4 * 2 * np.pi * params.rayon_oiseau ** 2 * params.coefficient_trainee_oiseau * V[mask] ** 2
            sujet.forces[mask, :] += (vitesse_relative[mask, :] / V[mask]) * Fx
        else:
            Fx = 0.5 * params.densite_air / 1e4 * params.aire_mur * params.coefficient_trainee_mur * V[mask]**2
            sujet.forces[mask, :] += (vitesse_relative[mask, :] / V[mask]) * Fx