from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from projects.p2.model.volaille_atrabilaire.structure import Structure
from projects.p2.model.volaille_atrabilaire.oiseau import Oiseau
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from edustem.pyside6.simulab.core.simulation_contract import EngineConfig, Simulation, frozenCopy, periodForRate
from dataclasses import dataclass
from typing import override
from projects.p2.model.volaille_atrabilaire.modificateur import Modificateur
from projects.p2.model.volaille_atrabilaire.modificateurs_concrets import *
from projects.p2.model.volaille_atrabilaire.collision import InfoCollision, DetectionCollision
from projects.p2.model.volaille_atrabilaire.objet_simule import ObjetSimule

@dataclass(frozen=True)
class VolailleState:
    position_structure : NDArray[np.float64]
    liens_structure : NDArray[np.int32]
    position_oiseau : NDArray[np.float64]
    vitesse_oiseau : NDArray[np.float64]
    acceleration_oiseau : NDArray[np.float64]
    masse_oiseau : float
    gravite : float
    rayon_oiseau : float
    position_slingshot : tuple[float, float]

    def energie_cinetique(self) -> float:
        return 0.5 * self.masse_oiseau * np.linalg.norm(self.vitesse_oiseau[0]) ** 2

    def energie_potentielle(self) -> float:
        return self.masse_oiseau * self.gravite * (self.position_oiseau[0,1] - self.rayon_oiseau)


class AppliquerCollision:
    FACTEUR_OISEAU : float = 5.0
    """Facteur avec lequel l'oiseau à une priorité sur le bâtiment lors du déplacement durant les collisions entre l'oiseau et le mur."""

    def __init__(self, sim : VolailleAtrabilaireSim) -> None:
        self.__sim : VolailleAtrabilaireSim = sim

    @property
    def sim(self) -> VolailleAtrabilaireSim:
        return self.__sim

    def __appliquer_sol(self, objet : ObjetSimule, r : float, restitution : float, params : VolailleParams) -> None:
        collision : InfoCollision | None = DetectionCollision.collision_cercles_sol(objet.position[:, 1], r, params.hauteurSol)
        if collision is None:
            return

        vitesse_separation : NDArray[np.float64] = np.dot(objet.vitesse, collision.normale)
        masque = (vitesse_separation < 0) & (collision.masque)
        if not np.any(masque):
            return
        nouvelle_separation = -vitesse_separation[masque] * restitution
        delta_v = nouvelle_separation - vitesse_separation[masque]
        impulsion = delta_v[:, np.newaxis] * collision.normale + collision.normale * collision.penetration[masque, np.newaxis]
        objet.vitesse[masque, :] += impulsion
        objet.position[masque, :] += collision.normale * collision.penetration[masque, np.newaxis]

        forces_uc = np.zeros((masque.shape[0],), dtype=np.float64)
        forces_uc[masque] = params.frictionCinetique * -objet.forces[masque, 1]

        masque_us = masque & (np.abs(objet.vitesse[:, 0]) < forces_uc * params.dt) & (np.abs(objet.forces[:, 0]) <= params.frictionStatique) # Friction statique
        masque_uc = masque & (np.abs(objet.vitesse[:, 0]) > 0) & (~masque_us) # Friction cinétique

        objet.vitesse[masque_us, 0] = 0
        objet.forces[masque_us, 0] = 0
        objet.forces[masque_uc, 0] += -np.sign(objet.vitesse[masque_uc, 0]) * forces_uc[masque_uc]

    def appliquer_sol(self, params : VolailleParams) -> None:
        self.__appliquer_sol(self.sim.oiseau, params.rayonOiseau, params.restitutionOiseau, params)
        self.__appliquer_sol(self.sim.structure.points, params.rayonPoints, params.restitutionStructure, params)

    def appliquer_oiseau_murs(self, params : VolailleParams) -> None:
        liens = self.sim.structure.liens.liaisons
        points = self.sim.structure.points
        oiseau = self.sim.oiseau
        collision : InfoCollision | None = DetectionCollision.collision_cercle_segments(oiseau.position[0, :], params.rayonOiseau, points.position[liens[:, 0]], points.position[liens[:, 1]])
        if collision is None:
            return

        m_points = points.masse(params)
        m_oiseau = oiseau.masse(params)

        deplacement = collision.normale * collision.penetration[:, np.newaxis]
        
        # Enlevé car sinon rend la simulation instable
        #deplacement_points = deplacement / m_points
        #points.position[liens[collision.masque, 0], :] -= deplacement_points
        #points.position[liens[collision.masque, 1], :] -= deplacement_points

        deplacement_oiseau_x = deplacement[np.abs(deplacement[:, 0]).argmax(), 0]
        deplacement_oiseau_y = deplacement[np.abs(deplacement[:, 1]).argmax(), 1]
        oiseau.position[:, 0] += deplacement_oiseau_x
        oiseau.position[:, 1] += deplacement_oiseau_y

        vitesses_liens = (points.vitesse[liens[collision.masque, 0]] + points.vitesse[liens[collision.masque, 1]]) / 2
        vitesses_separation = np.sum((oiseau.vitesse - vitesses_liens) * collision.normale, axis=1)
        masque_vsep = (vitesses_separation < 0)

        if not np.any(masque_vsep):
            return

        somme_resitution = max(params.restitutionStructure + params.restitutionOiseau, 0.01)
        nouvelle_sep = -vitesses_separation[masque_vsep] * (m_oiseau + m_points) / somme_resitution
        delta_v_points = nouvelle_sep * params.restitutionStructure / m_points - vitesses_separation[masque_vsep]
        delta_v_oiseau = nouvelle_sep * params.restitutionOiseau / m_oiseau - vitesses_separation[masque_vsep]
        impulsion_points = -delta_v_points[:, np.newaxis]  * collision.normale[masque_vsep]
        impulsion_oiseau = delta_v_oiseau[:, np.newaxis] * collision.normale[masque_vsep]

        force_impact = np.linalg.vector_norm(impulsion_points, axis=1) / params.dt
        masque_0bris = force_impact < params.forceCritique
        masque_total = collision.masque.copy()
        masque_vsep_0bris = masque_vsep.copy()
        masque_vsep_0bris[masque_vsep] = masque_0bris
        masque_total[collision.masque] = masque_vsep_0bris
        np.add.at(points.vitesse, liens[masque_total, 0], impulsion_points[masque_0bris])
        np.add.at(points.vitesse, liens[masque_total, 1], impulsion_points[masque_0bris])

        masque_bris = ~masque_0bris
        masque_vsep[masque_vsep] = masque_bris
        masque_total[collision.masque] = masque_vsep
        impulsion_restante = impulsion_points[masque_bris, :] / force_impact[masque_bris, np.newaxis] * (force_impact[masque_bris, np.newaxis] - params.forceCritique)
        np.add.at(points.vitesse, liens[masque_total, 0], impulsion_restante)
        np.add.at(points.vitesse, liens[masque_total, 1], impulsion_restante)
        self.sim.structure.liens.detruire_liaisons(masque_total)

        oiseau.vitesse[0, :] += np.sum(impulsion_oiseau, axis=0)

    # def appliquer_murs_murs(self, params : VolailleParams) -> None:
    #     pass


class VolailleAtrabilaireSim(Simulation[VolailleState, VolailleParams]):
    def __init__(self, parametres : VolailleParams = VolailleParams()):
        super().__init__(parametres)
        self.__structure : Structure = Structure.construire_structure(parametres.longueurBatiment + 1, parametres.hauteurBatiment, 20, parametres.rayonPoints, parametres.tailleBoite)
        self.__oiseau : Oiseau = Oiseau(np.array([[0, 2]], np.float64))
        self.__modificateurs : list[Modificateur] = [Gravite(), Trainee(), Slingshot()]
        self.__collisions : AppliquerCollision = AppliquerCollision(self)
        self.__appliquerModificateursSurTout()
        self.reset()

    @property
    @override
    def dt(self) -> float:
        return self.parameters().dt

    @property
    def structure(self) -> Structure:
        return self.__structure

    @structure.setter
    def structure(self, structure : Structure) -> None:
        self.__structure = structure

    @property
    def oiseau(self) -> Oiseau:
        return self.__oiseau

    @oiseau.setter
    def oiseau(self, oiseau : Oiseau) -> None:
        self.__oiseau = oiseau

    @override
    def engineConfig(self) -> EngineConfig:
        return EngineConfig(tickPeriod=periodForRate(60.0))

    @override
    def frozenState(self) -> VolailleState:
        p = self.parameters()
        return VolailleState(frozenCopy(self.__structure.points.position),
                             frozenCopy(self.__structure.liens.liaisons),
                             frozenCopy(self.__oiseau.position),
                             frozenCopy(self.__oiseau.vitesse),
                             frozenCopy(self.oiseau.avoir_acceleration(p)),
                             self.oiseau.masse(p),
                             p.gravite,
                             p.rayonOiseau,
                             (p.distanceSlingshot, p.hauteurSlingshot))

    @override
    def step(self) -> None:
        params = self.parameters()

        # On applique les forces en premier pour que les collisions
        # puissent les prendre en compte
        for modificateur in self.__modificateurs:
            modificateur.appliquer_tout(params)
        self.structure.appliquer_liens(params)

        # On applique les collisions
        self.__collisions.appliquer_oiseau_murs(params)
        self.__collisions.appliquer_sol(params)

        # On calcule l'étape
        self.oiseau.step(params)
        self.structure.step(params)

    @override
    def reset(self) -> None:
        self.__oiseau.reset()
        self.__structure : Structure = Structure.construire_structure(self.parameters().longueurBatiment + 1, self.parameters().hauteurBatiment + 1, 20, self.parameters().rayonPoints, self.parameters().tailleBoite)
        for mod in self.__modificateurs:
            mod.reset()
        self.__appliquerModificateursSurTout()

    def __appliquerModificateursSurTout(self) -> None:
        for mod in self.__modificateurs:
            mod.ajouter_sujet(self.oiseau)
            mod.ajouter_sujet(self.structure.points)

