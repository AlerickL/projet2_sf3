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

    
    def __appliquer_mur(self, objet : ObjetSimule, r : float, restitution : float, params : VolailleParams, structure : Structure) -> None:
            collision : InfoCollision | None = DetectionCollision.collision_cercle_segments(
                objet.position[:, 0],
                objet.position[:, 1], 
                r, 
                structure.points.position[structure.liens.liaisons[:, 0],0],
                structure.points.position[structure.liens.liaisons[:, 0],1],
                structure.points.position[structure.liens.liaisons[:, 1],0],
                structure.points.position[structure.liens.liaisons[:, 1],1])
            
            if collision is None:
                return
    
            vitesse_sep : NDArray[np.float64] = np.ravel(collision.calculer_vitesse_separation(objet.vitesse))
            masque = (vitesse_sep < 0) & (collision.masque)
            if not np.any(masque):
                return
            sep = -vitesse_sep[masque] * restitution
            delta_v = sep - vitesse_sep[masque]
            impulsion = delta_v[:, np.newaxis] * collision.normale + collision.normale * collision.penetration[masque, np.newaxis]
            objet.vitesse[masque, :] += impulsion
            objet.position[masque, :] += collision.normale * collision.penetration[masque, np.newaxis]
    
            masque_us = masque & (np.abs(objet.vitesse[:, 0]) < 1) & (np.abs(objet.forces[:, 0]) <= params.frictionStatique) # Friction statique
            masque_uc = masque & (np.abs(objet.vitesse[:, 0]) > 0) # Friction cinétique
    
            objet.vitesse[masque_us, 0] = 0
            objet.forces[masque_us, 0] = 0
            objet.forces[masque_uc, 0] -= np.sign(objet.vitesse[masque_uc, 0]) * params.frictionCinetique * objet.masse(params) * params.gravite
        

    def __appliquer_sol(self, objet : ObjetSimule, r : float, restitution : float, params : VolailleParams) -> None:
        collision : InfoCollision | None = DetectionCollision.collision_cercles_sol(objet.position[:, 1], r, params.hauteurSol)
        if collision is None:
            return

        vitesse_sep : NDArray[np.float64] = np.ravel(collision.calculer_vitesse_separation(objet.vitesse))
        masque = (vitesse_sep < 0) & (collision.masque)
        if not np.any(masque):
            return
        sep = -vitesse_sep[masque] * restitution
        delta_v = sep - vitesse_sep[masque]
        impulsion = delta_v[:, np.newaxis] * collision.normale + collision.normale * collision.penetration[masque, np.newaxis]
        objet.vitesse[masque, :] += impulsion
        objet.position[masque, :] += collision.normale * collision.penetration[masque, np.newaxis]

        masque_us = masque & (np.abs(objet.vitesse[:, 0]) < 1) & (np.abs(objet.forces[:, 0]) <= params.frictionStatique) # Friction statique
        masque_uc = masque & (np.abs(objet.vitesse[:, 0]) > 0) # Friction cinétique

        objet.vitesse[masque_us, 0] = 0
        objet.forces[masque_us, 0] = 0
        objet.forces[masque_uc, 0] -= np.sign(objet.vitesse[masque_uc, 0]) * params.frictionCinetique * objet.masse(params) * params.gravite

    def appliquer_sol(self, params : VolailleParams) -> None:
        self.__appliquer_sol(self.sim.oiseau, params.rayonOiseau, params.restitutionOiseau, params)
        self.__appliquer_sol(self.sim.structure.points, params.rayonPoints, params.restitutionStructure, params)

    def appliquer_mur(self, params : VolailleParams) -> None:
        # self.__appliquer_mur(self.sim.oiseau, params.rayonOiseau, params.restitutionOiseau, params, self.sim.structure)
        pass
    
    def appliquer_oiseau_murs(self, params : VolailleParams) -> None:
        pass

    def appliquer_murs_murs(self, params : VolailleParams) -> None:
        pass
