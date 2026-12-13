import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from typing import override
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Oiseau(ObjetSimule):
    def volume(self, params : VolailleParams) -> float:
        return (4/3) * np.pi * params.rayonOiseau ** 3

    def aire(self, params : VolailleParams) -> float:
        return 4 * np.pi * params.rayonOiseau ** 2

    @override
    def masse(self, params : VolailleParams) -> float:
        return self.volume(params) * params.graisseOiseau
