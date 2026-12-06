import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule
from typing import override
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class Oiseau(ObjetSimule):
    def __init__(self, pos : NDArray[np.float64]):
        super().__init__(pos)

    def volume(self, rayon : float) -> float:
        return (4/3) * np.pi * rayon ** 3

    def aire(self, rayon : float) -> float:
        return 4 * np.pi * rayon ** 2

    @override
    def masse(self, params : VolailleParams) -> float:
        return self.volume(params.rayon_oiseau) * params.graisse_oiseau