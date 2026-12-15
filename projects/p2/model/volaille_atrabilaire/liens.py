import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Liens:
    def __init__(self, liaisons : NDArray[np.int32]):
        self.__liaison_initiales : NDArray[np.int32] = liaisons
        self.__liaisons : NDArray[np.int32] = liaisons.copy()

    @property
    def liaisons(self) -> NDArray[np.int32]:
        return self.__liaisons

    def reset(self) -> None:
        self.__liaisons = self.__liaison_initiales.copy()
