from __future__ import annotations
import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.liens import Liens
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
import json

class Structure:
    def __init__(self, points : Points, liens : Liens, chemin : str) -> None:
        """Initialise structure.

        Args:
            points (Points): les points
            liens (Liens): les liens entre les points
            chemin (str): le chemin vers le fichier

        Il y a l'attribut __donnees en supplément. C'est un ndarray en une dimension représentant la distance entre les points dans l'ordre de celui des liens.
        """
        self.__points : Points = points
        self.__liens : Liens = liens
        self.__masque : NDArray[np.bool] = liens.masque
        self.__chemin : str = chemin
        self.__donnees : NDArray[np.float64] = np.linalg.norm(self.__points.position[self.__liens.liaisons[:,1]]-self.__points.position[self.__liens.liaisons[:,0]], axis=1)

    @property
    def points(self) -> Points:
        return self.__points

    @property
    def liens(self) -> Liens:
        return self.__liens

    @property
    def chemin(self) -> str | None:
        return self.__chemin

    @chemin.setter
    def chemin(self, chemin : str) -> None:
        if chemin is None:
            pass
        self.__chemin = chemin

    @staticmethod
    def charger(chemin : str) -> Structure:
        with open(chemin) as fp:
            decoder = json.load(fp)
            points : NDArray[np.float64] = np.array(decoder["points"])
            liens : NDArray[np.int32] = np.array(decoder["liens"])

        struct = Structure(Points(points), Liens(liens), chemin)
        struct.chemin = chemin

        return struct

    @staticmethod
    def vide() -> Structure:
        pts = np.empty((0,0), dtype=np.float64)
        liens = np.empty((0,0), dtype=np.int32)
        return Structure(Points(pts), Liens(liens), "")

    @staticmethod
    def construire_structure(colonnes : int, rangees : int, origine_x : float, origine_y : float, taille_bloc : float) -> Structure:
        # Holy numpy hell

        # Meshgrid -> points en grille
        pts = np.array(np.meshgrid(np.arange(origine_x, origine_x + colonnes * taille_bloc, taille_bloc, dtype=np.float64), np.arange(origine_y, origine_y + rangees * taille_bloc, taille_bloc, dtype=np.float64))).T.reshape(-1, 2)
        # i <-> i + 1 à l'intérieur de chaque colonne. Prochaine colonne : i' = i + rangees
        liens_colonnes = np.c_[np.arange(0, rangees - 1, dtype=np.int32).repeat(colonnes),
                               np.arange(1, rangees, dtype=np.int32).repeat(colonnes)] + (np.arange(0, (rangees - 1) * colonnes, dtype=np.int32) % colonnes * rangees)[:, np.newaxis]
        # i <-> i + rangees à l'intérieur de chaque rangée. Prochaine rangée : i' = i + 1
        liens_rangees = np.c_[(np.arange(0, colonnes - 1, dtype=np.int32) * rangees).repeat(rangees), (np.arange(1, colonnes, dtype=np.int32) * rangees).repeat(rangees)] + (np.arange(0, (colonnes - 1) * rangees, dtype=np.int32) % rangees)[:, np.newaxis]
        # i <-> i + rangees + 1 à l'intérieur de chaque colonne. Prochaine colonne : i' = i + rangees
        liens_diagonals1 = np.c_[np.arange(0, rangees - 1, dtype=np.int32).repeat(colonnes - 1), np.arange(rangees + 1, 2 * rangees, dtype=np.int32).repeat(colonnes - 1)] + (np.arange(0, (colonnes - 1) * (rangees - 1), dtype=np.int32) % (colonnes - 1) * rangees)[:, np.newaxis]
        # i + 1 <-> i + rangees à l'intérieur de chaque colonne. Prochaine colonne : i' = i + rangees
        liens_diagonals2 = np.c_[np.arange(1, rangees, dtype=np.int32).repeat(colonnes - 1), np.arange(rangees, 2 * rangees - 1, dtype=np.int32).repeat(colonnes - 1)] + (np.arange(0, (colonnes - 1) * (rangees - 1), dtype=np.int32) % (colonnes - 1) * rangees)[:, np.newaxis]
        liens = np.r_[liens_colonnes, liens_rangees, liens_diagonals1, liens_diagonals2]
        return Structure(Points(pts), Liens(liens), "")

    @staticmethod
    def construire_base() -> Structure:
        pts = np.array([[50,10],[50,50],[10,50],[10,10]], dtype = np.float64)
        liens = np.array([[0,1],[1,2],[2,3],[3,0],[1,3]], dtype = np.int32)
        return Structure(Points(pts), Liens(liens), "")

    def step(self, params : VolailleParams) -> None:
        self.points.step(params)
        self.appliquer_liens(params)

    def appliquer_liens(self, params : VolailleParams) -> None:
        premiers_points = self.liens.liaisons[:,0]
        seconds_points = self.liens.liaisons[:,1]
        pos_points_a = self.points.position[premiers_points]
        pos_points_b = self.points.position[seconds_points]

        variation = pos_points_b - pos_points_a
        distance = np.linalg.vector_norm(pos_points_b-pos_points_a,axis=1)
        masque = distance != 0
        vecteur_unitaire = np.zeros_like(variation, dtype=np.float64)
        vecteur_unitaire[masque, :] = variation[masque] / distance[masque, np.newaxis]

        etirement = self.__donnees[self.__masque] - distance

        masque_0dechirure = distance / self.__donnees[self.__masque] <= params.etirementCritique
        premiers_points = premiers_points[masque_0dechirure]
        seconds_points = seconds_points[masque_0dechirure]
        vecteur_unitaire = vecteur_unitaire[masque_0dechirure]

        vitesse_rel1 = np.vecdot(self.points.vitesse[premiers_points, :], vecteur_unitaire, dtype=np.float64)
        vitesse_rel2 = np.vecdot(self.points.vitesse[seconds_points, :], vecteur_unitaire, dtype=np.float64)
        vitesse_rel = vitesse_rel2 - vitesse_rel1

        Fr = (etirement[masque_0dechirure] * params.rappelStructure - vitesse_rel * params.amortissementStructure * self.points.masse(params) / params.dt)[:, np.newaxis] * vecteur_unitaire
        np.add.at(self.points.forces, premiers_points, -Fr)
        np.add.at(self.points.forces, seconds_points, Fr)

        self.liens.garder_liaisons(masque_0dechirure)

    def reset(self) -> None:
        self.points.reset()
        self.liens.reset()
