from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau
from projects.p2.model.volaille_atrabilaire.structure import Structure, Points, Liens
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

from dataclasses import dataclass
import numpy as np
from numpy.typing import NDArray

@dataclass
class InfoCollision:
    """Informations sur une collision entre un objet A et un ou plusieurs objets B."""

    normale : NDArray[np.float64]
    """La normale unitaire de la collision pour l'objet A."""
    penetration : float | NDArray[np.float64]
    """La pénétration des deux objets entre eux."""
    masque : NDArray[np.bool] | None = None
    """Le masque des objets B concernés."""

    def calculer_vitesse_separation(self, v0 : NDArray[np.float64], v1 : NDArray[np.float64] | float = 0) -> float | NDArray[np.float64]:
        if self.masque is not None:
            vitesse_relative = v0[:, np.newaxis] - v1
        else:
            vitesse_relative = v0 - v1
        return np.dot(vitesse_relative, self.normale)

class DetectionCollision:
    """Classe utilitaire qui contient plusieurs staticmethod. Chacune revoit une InfoCollision.
    La nomenclature est la suivante : collision_(sujet)_(objet).
    le nom est au pluriel si il y a plusieurs choses."""

    @staticmethod
    def collision_cercle_sol(cy : float, r : float, h : float) -> InfoCollision | None:
        if cy - h <= r:
            return InfoCollision(np.array([0, 1]), r - (cy - h))

    @staticmethod
    def collision_cercles_sol(cy : NDArray[np.float64], r : float, h : float) -> InfoCollision | None:
        masque : NDArray[np.bool] = cy - h <= r
        if not np.any(masque):
            return None
        return InfoCollision(np.array([0, 1], np.float64), r - (cy - h), masque)

    @staticmethod
    def collision_segment_segments(x1 : float, y1 : float, x2 : float, y2 : float, x3 : NDArray[np.float64], y3 : NDArray[np.float64], x4 : NDArray[np.float64], y4 : NDArray[np.float64]) -> InfoCollision | None:
        denominateur : NDArray[np.float64] = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
        if np.all(denominateur == 0):
            return None

        u_a : NDArray[np.float64] = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denominateur
        u_b : NDArray[np.float64] = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / denominateur

        intersections : NDArray[np.bool] = (u_a >= 0) & (u_a <= 1) & (u_b >= 0) & (u_b <= 1)

        return InfoCollision(np.array([x2 - x1, y2 - y1]) / np.sqrt((x2 - x1)**2 + (y2 - y1)**2), u_a, intersections)

    @staticmethod
    def collision_segment_segment(x1 : float, y1 : float, x2 : float, y2 : float, x3 : float, y3 : float, x4 : float, y4 : float) -> InfoCollision | None:
        denominateur = (y4 - y3) * (x2 - x1) - (x4 - x3) * (y2 - y1)
        if denominateur:
            return None

        u_a : float = ((x4 - x3) * (y1 - y3) - (y4 - y3) * (x1 - x3)) / denominateur
        u_b : float = ((x2 - x1) * (y1 - y3) - (y2 - y1) * (x1 - x3)) / denominateur

        if 0 <= u_a <= 1 and 0 <= u_b <= 1:
            x = x1 + u_a * (x2 - x1)
            y = y1 + u_b * (y2 - y1)
            return InfoCollision(np.array([x2 - x1, y2 - y1]) / np.sqrt((x2 - x1)**2 + (y2 - y1)**2), np.abs(u_a - 0.5))

    @staticmethod
    def points_plus_proches(cx : float, cy : float, x1 : NDArray[np.float64], y1 : NDArray[np.float64], x2 : NDArray[np.float64], y2 : NDArray[np.float64]) -> NDArray[np.float64]:
        a1 : NDArray[np.float64] = y2 - y1
        b1 : NDArray[np.float64] = x1 - x2
        c1 : NDArray[np.float64] = a1 * x1 + b1 * y1
        c2 : NDArray[np.float64] = -b1*cx + a1*cy
        det : NDArray[np.float64] = a1*a1 - b1*b1

        masque = det != 0
        resultat : NDArray[np.float64] = np.empty((x1.shape[0], 2), np.float64)
        resultat[masque, 0] = (a1[masque] * c1[masque] - b1[masque] * c2[masque]) / det[masque]
        resultat[masque, 1] = (a1[masque] * c2[masque] + b1[masque] * c1[masque]) / det[masque]
        resultat[np.logical_not(masque), 0] = cx
        resultat[np.logical_not(masque), 1] = cy
        return resultat

    @staticmethod
    def collision_cercle_segments(cx : float, cy : float, r : float, x1 : NDArray[np.float64], y1 : NDArray[np.float64], x2 : NDArray[np.float64], y2 : NDArray[np.float64]) -> InfoCollision | None:
        """Detecte les collisions entre un cercle et un groupe de segments.
        Un segment est compose de deux points extremes.
        Args:
            - cx (float) : Centre du cercle en x
            - cy (float) : Centre du cercle en y
            - r (float) : Rayon du cercle
            - x1 (NDArray[np.float64]) : Les positions en x des premiers points des segments
            - y1 (NDArray[np.float64]) : Les positions en y des premiers points des segments
            - x2 (NDArray[np.float64]) : Les positions en x des seconds points des segments
            - y2 (NDArray[np.float64]) : Les positions en y des seconds points des segments
        Returns:
            InfoCollision : L'information des collisions ou None s'il y en a aucune."""
        pt : NDArray[np.float64] = DetectionCollision.points_plus_proches(cx, cy, x1, y1, x2, y2)
        v = np.c_[cx - x1, cy - y1]
        u = np.c_[x2 - x1, y2 - y1] / np.sqrt((x2 - x1)**2 + (y2 - y1)**2)[:, np.newaxis]
        v_u = np.vecdot(v, u, dtype=np.float64)
        dp : NDArray[np.float64] = np.array([cx, cy])[:, np.newaxis] - pt
        d : NDArray[np.float64] = np.linalg.vector_norm(dp)

        masque : NDArray[np.bool] = np.logical_and(d <= r, v_u >= 0, v_u <= 1)
        if not np.any(masque):
            return None

        return InfoCollision(dp / d, r-d, masque)
