import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from typing import override
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Points(ObjetSimule):
    @override
    def masse(self, params : VolailleParams) -> float:
        return params.massePoints

