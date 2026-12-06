import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from typing import override
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Points(ObjetSimule):
    def __init__(self, pos : NDArray[np.float64]):
        super().__init__(pos.copy())
        self.__positions_initales : NDArray[np.float64] = pos
    
    @override
    def masse(self, params : VolailleParams) -> float:
        return params.masse_points
    
    def reset(self) -> None:
        self.positions[:, :] =  self.__positions_initales[:, :]
