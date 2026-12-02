from dataclasses import dataclass
import numpy as np
from numpy.typing import NDArray

@dataclass(frozen=True)
class EtatSimulation():
    position_structure : NDArray[np.float64]
    liens_structure : NDArray[np.float64]
    position_oiseau : NDArray[np.float64]
    vitesse_oiseau : float
    masse_oiseau : float
    acceleration_oiseau : float
    gravite : float

    def energie_cinetique(self) -> float:
        return 0.5 * self.masse_oiseau * self.vitesse_oiseau ** 2

    def energie_potentielle(self) -> float:
        return self.masse_oiseau * self.gravite * self.position_oiseau[1]
        