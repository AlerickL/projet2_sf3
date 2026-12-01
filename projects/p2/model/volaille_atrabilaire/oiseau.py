import numpy as np
from numpy.typing import NDArray
from objet_sim import ObjetSim

class Oiseau(ObjetSim):
    def __init__(self, pos : NDArray[np.float64]):
        super().__init__(pos)
