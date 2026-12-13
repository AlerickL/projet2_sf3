from dataclasses import dataclass, field 
from typing import ClassVar
import numpy as np
from numpy.typing import NDArray
from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy


@dataclass(frozen=True)
class VolailleParams:

    coefficient_trainee_oiseau : ClassVar[float] = 0.47
    """Utilisé pour le calcul du vent et de trainée"""
    coefficient_trainee_mur : ClassVar[float] = 1.05
    """Utilisé pour le calcul du vent et de trainée"""
    aire_mur : ClassVar[float] = 0.5
    """Aire estimée de chaque mur, pour le vent et la trainée"""

    gravite_max : ClassVar[float] = 50.0
    gravite_min : ClassVar[float] = -50.0
    dt_min : ClassVar[float] = 0.0001
    dt_max : ClassVar[float] = 0.01
    rayon_oiseau_max : ClassVar[float] = 5.0
    rayon_oiseau_min : ClassVar[float] = 0.3
    graisse_oiseau_max : ClassVar[float] = 10
    graisse_oiseau_min : ClassVar[float] = 0.01
    densite_air_max : ClassVar[float] = 2000.0
    densite_air_min : ClassVar[float] = 0.1
    masse_points_max:ClassVar[float] = 1000.0
    masse_points_min : ClassVar[float] = 0.1
    constante_rappel_max : ClassVar[float] = 200.0
    constante_rappel_min : ClassVar[float] = 0.01
    distance_slingshot_min : ClassVar[float] = 1.0
    distance_slingshot_max : ClassVar[float] = 10.0
    hauteur_slingshot_min : ClassVar[float] = 1.0
    hauteur_slingshot_max : ClassVar[float] = 10.0
    

    gravite:float = field(default=9.81, metadata={"reset":False})
    """La gravité qui s'applique ; quand elle est positive, elle est dirigée vers le bas."""
    densite_air:float = field(default=123.0, metadata={"reset":False})

    vent:tuple[float, float] = (0.0, 0.0)
    """Vecteur représentant la direction du vent"""

    rayon_oiseau:float = field(default=1.0,metadata={"reset":True})
    graisse_oiseau:float = field(default=1.0,metadata={"reset":False})
    """Correspond à sa masse volumique, car nous avons approximé les oiseaux comme des boules remplies de graisses. En réalité, c'ets une autre approximation, car ils sont en réalité rempli de bile."""

    masse_points:float = field(default=1.0,metadata={"reset":False})
    """masse partagée par l'intégralité des points"""

    dt:float = field(default=0.01,metadata={"reset":False})
    """pas de temps"""

    constante_rappel : float = field(default=10.0, metadata={"reset":False})
    """La constante de rappel du slingshot."""

    distance_slingshot : float = field(default=5.0, metadata={"reset":True})
    """La distance du slingshot à l'oiseau horizontalement."""

    hauteur_slingshot : float = field(default=3.5, metadata={"reset":True})
    """La hauteur du slingshot depuis le sol."""

    def __post_init__(self) -> None:
        if self.gravite_max<self.gravite:
            raise ValueError(f"gravite ne peut pas être plus grand que {self.gravite_max}. A reçu {self.gravite}")
        if self.gravite_min>self.gravite:
            raise ValueError(f"gravite ne peut pas être plus petit que {self.gravite_min}. A reçu {self.gravite}")
        if self.densite_air>self.densite_air_max:
            raise ValueError(f"densite ne peut pas être plus grand que {self.densite_air_max}. A reçu {self.densite_air}")
        if self.densite_air<self.densite_air_min:
            raise ValueError(f"densite ne peut pas être plus petit que {self.densite_air_min}. A reçu {self.densite_air}")   
        if self.graisse_oiseau>self.graisse_oiseau_max:
            raise ValueError(f"graisse_oiseau ne peut pas être plus grand que {self.graisse_oiseau_max}. A reçu {self.graisse_oiseau}") 
        if self.graisse_oiseau<self.graisse_oiseau_min:
            raise ValueError(f"graisse_oiseau ne peut pas être plus petit que {self.graisse_oiseau_min}. A reçu {self.graisse_oiseau}") 
        if self.rayon_oiseau>self.rayon_oiseau_max:
            raise ValueError(f"rayon_oiseau ne peut pas être plus grand que {self.rayon_oiseau_max}. A reçu {self.rayon_oiseau}") 
        if self.rayon_oiseau<self.rayon_oiseau_min:
            raise ValueError(f"rayon_oiseau ne peut pas être plus petit que {self.rayon_oiseau_min}. A reçu {self.rayon_oiseau}") 
        if self.dt>self.dt_max:
            raise ValueError(f"dt ne peut pas être plus grand que {self.dt_max}. A reçu {self.dt}") 
        if self.dt<self.dt_min:
            raise ValueError(f"dt ne peut pas être plus petit que {self.dt_min}. A reçu {self.dt}") 
        if self.masse_points<self.masse_points_min:
            raise ValueError(f"masse_points ne peut pas être plus petit que {self.masse_points_min}. A reçu {self.masse_points}") 
        if self.masse_points>self.masse_points_max:
            raise ValueError(f"masse_points ne peut pas être plus grand que {self.masse_points_max}. A reçu {self.masse_points}")               
               
    def reset(self) -> None:
        pass