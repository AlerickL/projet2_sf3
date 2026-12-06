from __future__ import annotations
import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.liens import Liens
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
import json

class Structure:
    def __init__(self, points : Points, liens : Liens, chemin : str) -> None:
        self.__points : Points = points
        self.__liens : Liens = liens
        self.__chemin : str = chemin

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
        return Structure(Points(pts), Liens(liens, pts), "")

    def step(self, params : VolailleParams) -> None:
        self.liens.appliquer(self.points, params)
        self.points.step(params)

    def reset(self) -> None:
        self.points.reset()
        self.liens.reset()
    
