from dataclasses import dataclass, field
from typing import ClassVar
import numpy as np
from numpy.typing import NDArray
from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy


@dataclass(frozen=True)
class VolailleParams:
    coefficientTraineeOiseau : ClassVar[float] = 0.47
    """Utilisé pour le calcul du vent et de trainée"""
    coefficientTraineeMur : ClassVar[float] = 1.05
    """Utilisé pour le calcul du vent et de trainée"""
    aireMur : ClassVar[float] = 0.5
    """Aire estimée de chaque mur, pour le vent et la trainée"""

    graviteMax : ClassVar[float] = 50.0
    graviteMin : ClassVar[float] = -50.0
    dtMin : ClassVar[float] = 0.001
    dtMax : ClassVar[float] = 0.1
    rayonOiseauMax : ClassVar[float] = 5.0
    rayonOiseauMin : ClassVar[float] = 0.3
    graisseOiseauMax : ClassVar[float] = 10
    graisseOiseauMin : ClassVar[float] = 0.01
    densiteAirMax : ClassVar[float] = 2.0
    densiteAirMin : ClassVar[float] = 0.0
    ventMin : ClassVar[float] = 0.0
    ventMax : ClassVar[float] = 100.0
    massePointsMax:ClassVar[float] = 1000.0
    massePointsMin : ClassVar[float] = 0.1
    constanteRappelMax : ClassVar[float] = 200.0
    constanteRappelMin : ClassVar[float] = 0.01
    distanceSlingshotMin : ClassVar[float] = 1.0
    distanceSlingshotMax : ClassVar[float] = 10.0
    hauteurSlingshotMin : ClassVar[float] = 1.0
    hauteurSlingshotMax : ClassVar[float] = 10.0


    gravite:float = 9.81
    """La gravité qui s'applique ; quand elle est positive, elle est dirigée vers le bas."""
    densiteAir:float = 0.123

    vent:tuple[float, float] = (0.0, 0.0)
    """Vecteur représentant la direction du vent"""

    rayonOiseau:float = field(default=1.0,metadata={"reset":True})
    graisseOiseau:float = 1.0
    """Correspond à sa masse volumique, car nous avons approximé les oiseaux comme des boules remplies de graisses. En réalité, c'ets une autre approximation, car ils sont en réalité rempli de bile."""

    massePoints:float = 1.0
    """masse partagée par l'intégralité des points"""

    dt:float = field(default=0.01,metadata={"reset":True})
    """pas de temps"""

    constanteRappel : float = 10.0
    """La constante de rappel du slingshot."""

    distanceSlingshot : float = field(default=5.0, metadata={"reset":True})
    """La distance du slingshot à l'oiseau horizontalement."""

    hauteurSlingshot : float = field(default=3.5, metadata={"reset":True})
    """La hauteur du slingshot depuis le sol."""

    def __post_init__(self) -> None:
        if self.graviteMax<self.gravite:
            raise ValueError(f"gravite ne peut pas être plus grand que {self.graviteMax}. A reçu {self.gravite}")
        if self.graviteMin>self.gravite:
            raise ValueError(f"gravite ne peut pas être plus petit que {self.graviteMin}. A reçu {self.gravite}")
        if self.densiteAir>self.densiteAirMax:
            raise ValueError(f"densite ne peut pas être plus grand que {self.densiteAirMax}. A reçu {self.densiteAir}")
        if self.densiteAir<self.densiteAirMin:
            raise ValueError(f"densite ne peut pas être plus petit que {self.densiteAirMin}. A reçu {self.densiteAir}")
        if self.graisseOiseau>self.graisseOiseauMax:
            raise ValueError(f"graisse_oiseau ne peut pas être plus grand que {self.graisseOiseauMax}. A reçu {self.graisseOiseau}")
        if self.graisseOiseau<self.graisseOiseauMin:
            raise ValueError(f"graisse_oiseau ne peut pas être plus petit que {self.graisseOiseauMin}. A reçu {self.graisseOiseau}")
        if self.rayonOiseau>self.rayonOiseauMax:
            raise ValueError(f"rayon_oiseau ne peut pas être plus grand que {self.rayonOiseauMax}. A reçu {self.rayonOiseau}")
        if self.rayonOiseau<self.rayonOiseauMin:
            raise ValueError(f"rayon_oiseau ne peut pas être plus petit que {self.rayonOiseauMin}. A reçu {self.rayonOiseau}")
        if self.dt>self.dtMax:
            raise ValueError(f"dt ne peut pas être plus grand que {self.dtMax}. A reçu {self.dt}")
        if self.dt<self.dtMin:
            raise ValueError(f"dt ne peut pas être plus petit que {self.dtMin}. A reçu {self.dt}")
        if self.massePoints<self.massePointsMin:
            raise ValueError(f"masse_points ne peut pas être plus petit que {self.massePointsMin}. A reçu {self.massePoints}")
        if self.massePoints>self.massePointsMax:
            raise ValueError(f"masse_points ne peut pas être plus grand que {self.massePointsMax}. A reçu {self.massePoints}")
