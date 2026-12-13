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

        struct = Structure(points, liens, chemin)
        struct.chemin = chemin

        return struct

    @staticmethod
    def vide() -> Structure:
        pts = np.empty((0,0), dtype=np.float64)
        liens = np.empty((0,0), dtype=np.int32)
        return Structure(Points(pts), Liens(liens), "")

    @staticmethod
    def construire_base() -> Structure:
        pts = np.array([[50,10],[50,50],[10,50],[10,10]], dtype = np.float64)
        liens = np.array([[0,1],[1,2],[2,0],[3,0],[3,2],[3,0]], dtype = np.int32)
        return Structure(Points(pts), Liens(liens),"")

    def step(self, params : VolailleParams) -> None:
        self.liens.appliquer(self.points, params)
        self.points.step(params)

    def reset(self) -> None:
        self.points.reset()
        self.liens.reset()

    def appliquer_liens(self) -> None:
        """en cour"""
        premiers_points = self.liens.liaisons[:,0]
        seconds_points = self.liens.liaisons[:,1]
        pos_points_a = self.points.position[premiers_points]
        pos_points_b = self.points.position[seconds_points]
        variation = pos_points_b-pos_points_a
        distance = np.linalg.norm(pos_points_b-pos_points_a,axis=1)
        vecteur_unitaire_x = variation[:,0]/distance
        vecteur_unitaire_y = variation[:,1]/distance
        etirement = -distance+self.__donnees
        self.points.forces[premiers_points,0] += etirement * vecteur_unitaire_x[premiers_points]
        self.points.forces[seconds_points,1] += etirement*vecteur_unitaire_y[seconds_points]



