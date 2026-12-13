from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau
from projects.p2.model.volaille_atrabilaire.structure import Structure, Points, Liens
from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.collision import DetectionCollision, InfoCollision

from numpy.typing import NDArray
import numpy as np

class AppliquerCollision:
    def __init__(self, sim : VolailleAtrabilaireSim) -> None:
        self.__sim : VolailleAtrabilaireSim = sim

    @property
    def sim(self) -> VolailleAtrabilaireSim:
        return self.__sim

    def __appliquer_sol(self, objet : ObjetSimule, r : float, restitution : float, params : VolailleParams) -> None:
        collision : InfoCollision | None = DetectionCollision.collision_cercles_sol(objet.position[:, 1], r, params.hauteurSol)
        if collision is None:
            return

        vitesse_sep : float = collision.calculer_vitesse_separation(objet.vitesse)
        if vitesse_sep < 0:
            sep = -vitesse_sep * restitution
            delta_v = sep - vitesse_sep
            impulsion = delta_v * collision.normale
            objet.vitesse[:, :] += impulsion / objet.masse(params)


    def appliquer_sol(self, params : VolailleParams) -> None:
        collision_oiseau : InfoCollision | None = DetectionCollision.collision_cercle_sol(self.sim.oiseau.position[0, 1], params.rayonOiseau, params.hauteurSol)
        if collision_oiseau:
            self.sim.oiseau.position[0, :] += collision_oiseau.normale * collision_oiseau.penetration
            self.sim.oiseau.vitesse[0, :] +=

    def appliquer_oiseau_murs(self, params : VolailleParams) -> None:
        pass

    def appliquer_murs_murs(self, params : VolailleParams) -> None:
        pass
