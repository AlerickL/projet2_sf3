import numpy as np
from numpy.typing import NDArray
from objet_sim import ObjetSim

class Points(ObjetSim):
    def __init__(self, pos : NDArray[np.float64], masse : float):
        self.__pos : NDArray[np.float64] = pos
        self.__masse : float = masse


    