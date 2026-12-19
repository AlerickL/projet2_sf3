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
    penetration : NDArray[np.float64]
    """La pénétration des deux objets entre eux."""
    masque : NDArray[np.bool] | None = None
    """Le masque des objets B concernés."""

class DetectionCollision:
    """Classe utilitaire qui contient plusieurs staticmethod. Chacune renvoit une InfoCollision.
    La nomenclature est la suivante : collision_(sujet)_(objet).
    le nom est au pluriel si il y a plusieurs choses."""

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
    def collision_cercle_segments(centre : NDArray[np.float64], r : float, p1s : NDArray[np.float64], p2s : NDArray[np.float64]) -> InfoCollision | None:
        """Detecte les collisions entre un cercle et un groupe de segments.
        Un segment est compose de deux points à ses extremes.
        Args:
            - centre (NDArray[np.float64]) : Le centre du cercle. (1d)
            - r (float) : Rayon du cercle.
            - p1s (NDArray[np.float64]) : Les positions des premiers points des segments. (2d)
            - p2s (NDArray[np.float64]) : Les positions des seconds points des segments. (2d)
        Returns:
            InfoCollision : L'information des collisions ou None s'il y en a aucune."""

        # Bounding rectangles -> On utilise des rectangles qui englobent les segments entièrement pour rapidement voir si le cercle peut les toucher.
        xs, ys = np.c_[p1s[:, 0], p2s[:, 0]], np.c_[p1s[:, 1], p2s[:, 1]]
        bounds_x : NDArray[np.float64] = np.c_[np.min(xs, axis=1), np.max(xs, axis=1)]
        bounds_y : NDArray[np.float64] = np.c_[np.min(ys, axis=1), np.max(ys, axis=1)]
        masque_bounds = (centre[0] + r >= bounds_x[:, 0]) & (centre[0] - r <= bounds_x[:, 1]) & (centre[1] + r >= bounds_y[:, 0]) & (centre[1] - r <= bounds_y[:, 1])
        if not np.any(masque_bounds):
            return
        masque = masque_bounds

        # Soit u, projection du vecteur p1->centre avec v (p1->p2).
        # On vérifie 0 < ±||u|| < ||v|| pour voir si le cercle est dans l'intervale du segment.
        v = p2s[masque, :] - p1s[masque, :]                                             # utilise masque_bounds
        v_norme = np.linalg.vector_norm(v, axis=1)                                      # utilise masque_bounds
        masque_vn0 = v_norme != 0                                                       # Masque v non zéro
        masque[masque] = masque_vn0
        v_normalise = v / v_norme[masque_vn0, np.newaxis]                               # utilise masque_vn0
        p1_centre = np.array([centre], np.float64) - p1s[masque, :]                     # utilise masque_vn0
        u_norme = np.sum(p1_centre * v_normalise, axis=1)                               # utilise masque_vn0
        masque_interieur = (u_norme >= 0) & (u_norme <= v_norme[masque_vn0])            # Masque u à l'intérieur
        if not np.any(masque_interieur):
            return
        masque[masque] = masque_interieur

        # On trouve p_u = p1 + u, qui nous donnera le point le plus proche du cercle
        # Si la distance ||centre - p_u|| <= r, on sait que le cercle rentre en collision avec le segment.
        # Soit la normale n = centre - p_u.
        u = v_normalise[masque_interieur, :] * u_norme[masque_interieur, np.newaxis] # utilise masque_interieur
        delta_p = p1_centre[masque_interieur, :] - u[:, :]
        d = np.linalg.vector_norm(delta_p, axis=1)             # utilise masque_interieur
        masque_collision = d <= r                                   # Masque collision
        if not np.any(masque_collision):
            return
        masque[masque] = masque_collision
        normales = delta_p[masque_collision, :] / d[masque_collision, np.newaxis]
        return InfoCollision(normales, r - d[masque_collision], masque)
