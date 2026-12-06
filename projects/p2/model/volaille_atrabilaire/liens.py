import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Liens: 
    def __init__(self, liaisons : NDArray[np.float64], points : NDArray[np.float64]):
        self.__liaisons : NDArray[np.float64] = liaisons
        self.__points : NDArray[np.float64] = points

    @property
    def liaisons(self) -> NDArray[np.float64]:
        return self.__liaisons

    @property
    def points(self) -> NDArray[np.float64]:
        return self.__points

    def appliquer(self, points : Points, params : VolailleParams) -> None:
        pass

    def reset(self) -> None:
        pass