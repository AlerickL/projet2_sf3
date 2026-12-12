from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau
from projects.p2.model.volaille_atrabilaire.structure import Structure, Points, Liens
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.model.volaille_atrabilaire.collision import InfoCollision

class AppliquerCollision:
    """Classe qui est une collection de staticmethod"""
    @staticmethod
    def appliquer_collision_cercle_mur(info_collision:InfoCollision, objet_sim:ObjetSimule):
        objet_sim.position[:,1] += info_collision.normale * info_collision.penetration
        return objet_sim