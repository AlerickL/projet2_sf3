import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Liens: 
    def __init__(self, liaisons : NDArray[np.int32]):
        self.__liaisons : NDArray[np.int32] = liaisons

    @property
    def liaisons(self) -> NDArray[np.int32]:
        return self.__liaisons

    def appliquer(self, points : Points, params : VolailleParams) -> None:
        pass

    def reset(self) -> None:
        pass