import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.points import Points
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Liens:
    def __init__(self, liaisons : NDArray[np.int32]):
        self.__masque : NDArray[np.bool] = np.full((liaisons.shape[0],), True, dtype=np.bool)
        self.__liaisons : NDArray[np.int32] = liaisons.copy()

    @property
    def liaisons(self) -> NDArray[np.int32]:
        return self.__liaisons[self.__masque]

    @property
    def masque(self) -> NDArray[np.bool]:
        return self.__masque

    def detruire_liaisons(self, masque : NDArray[np.bool]) -> None:
        self.__masque[self.masque] = ~masque

    def garder_liaisons(self, masque : NDArray[np.bool]) -> None:
        self.__masque[self.masque] = masque

    def reset(self) -> None:
        self.__masque[:] = True
