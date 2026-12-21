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
    rayonOiseauMax : ClassVar[float] = 2.0
    rayonOiseauMin : ClassVar[float] = 0.3
    graisseOiseauMax : ClassVar[float] = 10
    graisseOiseauMin : ClassVar[float] = 0.01
    densiteAirMax : ClassVar[float] = 2.0
    densiteAirMin : ClassVar[float] = 0.0
    ventMin : ClassVar[float] = 0.0
    ventMax : ClassVar[float] = 100.0
    massePointsMax:ClassVar[float] = 10.0
    massePointsMin : ClassVar[float] = 0.5
    rappelSlingshotMax : ClassVar[float] = 200.0
    rappelSlingshotMin : ClassVar[float] = 0.01
    distanceSlingshotMin : ClassVar[float] = 1.0
    distanceSlingshotMax : ClassVar[float] = 15.0
    hauteurSlingshotMin : ClassVar[float] = 2.0
    hauteurSlingshotMax : ClassVar[float] = 15.0
    hauteurSol : ClassVar[float] = 0.0
    rayonPoints : ClassVar[float] = 0.25
    restitutionOiseauMin : ClassVar[float] = 0.0
    restitutionOiseauMax : ClassVar[float] = 1.0
    restitutionStructureMin : ClassVar[float] = 0.0
    restitutionStructureMax : ClassVar[float] = 1.0
    frictionStatiqueMin : ClassVar[float] = 0.0
    frictionStatiqueMax : ClassVar[float] = 10.0
    frictionCinetiqueMin : ClassVar[float] = 0.0
    frictionCinetiqueMax : ClassVar[float] = 10.0
    rappelStructureMin : ClassVar[float] = 0.0
    rappelStructureMax : ClassVar[float] = 1000.0
    amortissementStructureMin : ClassVar[float] = 0.0
    amortissementStructureMax : ClassVar[float] = 0.25
    etirementCritiqueMax : ClassVar[float] = 10.0
    etirementCritiqueMin : ClassVar[float] = 1.0
    forceCritiqueMax : ClassVar[float] = 10000.0
    forceCritiqueMin : ClassVar[float] = 500.0
    longueurBatimentMin : ClassVar[int] = 1
    longueurBatimentMax : ClassVar[int] = 4
    hauteurBatimentMin : ClassVar[int] = 1
    hauteurBatimentMax : ClassVar[int] = 4
    tailleBoiteMin : ClassVar[float] = 1
    tailleBoiteMax : ClassVar[float] = 10


    gravite:float = 9.81
    """La gravité qui s'applique ; quand elle est positive, elle est dirigée vers le bas."""
    
    densiteAir:float = 0.123
    """La densité (masse volumique) de l'air."""

    vent:tuple[float, float] = (0.0, 0.0)
    """Vecteur représentant la direction du vent"""

    rayonOiseau:float = field(default=1.0,metadata={"reset":True})
    graisseOiseau:float = 1.0
    """Correspond à sa masse volumique, car nous avons approximé les oiseaux comme des boules remplies de graisses. En réalité, c'ets une autre approximation, car ils sont en réalité rempli de bile."""

    restitutionOiseau : float = 0.5
    """Correspond au coefficient de restitution de l'oiseau lors des collisions."""

    restitutionStructure : float = 0.5
    """Correspond au coefficient de restitution du batiment."""

    rappelStructure : float = 500.0

    amortissementStructure : float = 0.2

    massePoints:float = 1.0
    """masse partagée par l'intégralité des points"""

    dt:float = field(default=0.01,metadata={"reset":True})
    """pas de temps"""

    rappelSlingshot : float = 10.0
    """La constante de rappel du slingshot."""

    distanceSlingshot : float = field(default=5.0, metadata={"reset":True})
    """La distance du slingshot à l'oiseau horizontalement."""

    hauteurSlingshot : float = field(default=3.5, metadata={"reset":True})
    """La hauteur du slingshot depuis le sol."""

    frictionStatique : float = 0.54
    """Le coefficient de friction statique du sol."""

    frictionCinetique : float = 0.32
    """Le coefficient de friction cinétique du sol."""

    etirementCritique : float = field(default=1.5, metadata={"reset":True})
    """Étirement critique avant la déchirure"""

    forceCritique : float = field(default=600.0, metadata={"reset":True})
    """Force critique exercé sur un lien avant qu'il brise"""

    tailleBoite : float = field(default=4.0, metadata={"reset":True})
    """Taille de chaque boite du batiment"""

    longueurBatiment : int = field(default=2, metadata={"reset":True})
    """Le nombre de boites horizontales"""

    hauteurBatiment : int = field(default=3, metadata={"reset":True})
    """Le nombre de boites verticales"""

    def __post_init__(self) -> None:
        def check_parametre(nom : str):
            # Genre un espèce de macro pour rendre le code beaucoup plus court
            valeur = getattr(self, nom)
            min, max = getattr(self, nom+"Min"), getattr(self, nom+"Max")
            if not (min <= valeur <= max):
                raise ValueError(f"{nom} ne peut pas être hors de l'intervale [{min}, {max}]. A reçu {valeur!r}")
        
        check_parametre("gravite")
        check_parametre("densiteAir")
        check_parametre("graisseOiseau")
        check_parametre("rayonOiseau")
        check_parametre("restitutionOiseau")
        check_parametre("restitutionStructure")
        check_parametre("amortissementStructure")
        check_parametre("massePoints")
        check_parametre("dt")
        check_parametre("rappelSlingshot")
        check_parametre("distanceSlingshot")
        check_parametre("hauteurSlingshot")
        check_parametre("frictionStatique")
        check_parametre("frictionCinetique")
        check_parametre("etirementCritique")
        check_parametre('forceCritique')
        check_parametre("tailleBoite")
        check_parametre("hauteurBatiment")
        check_parametre("longueurBatiment")

        if not (self.ventMin - 0.001 <= (self.vent[0] ** 2 + self.vent[1]**2)**0.5 <= self.ventMax + 0.001):
            raise ValueError(f"La norme de vent doit rester dans l'intervale [{self.ventMin}, {self.ventMax}]. A reçu {self.vent} avec une norme de {(self.vent[0] ** 2 + self.vent[1] ** 2) ** 0.5}")
