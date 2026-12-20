from typing import override

from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtCore import QPointF, QRectF, QSizeF, QSize, Qt, Slot, QRect
from PySide6.QtGui import QColor, QPainter, QImage, QTransform

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState

import numpy as np
from numpy.typing import NDArray

from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams

class QVolailleVue(QSimulationView[VolailleState]):
    CENTRE_INITIAL : tuple[float, float] = (0, 4)
    ZOOM_INITIAL : float = 10
    ZOOM_MAX : float = 1000
    VITESSE_CAMERA : float = 0.75

    def __init__(self, parent:QWidget|None = None):
        super().__init__(VolailleState, parent)
        self.setAutoFillBackground(True)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(self.sizeHint())

        self.__centreCamera : tuple[float, float] = (self.CENTRE_INITIAL[0], self.CENTRE_INITIAL[1])
        self.__aspectRatio : float = self.width() / self.height()
        self.__zoom : float = self.ZOOM_INITIAL
        self.__modifZoom : float = 1.0
        self.__tailleCamera : tuple[float, float] = (self.__zoom * self.__aspectRatio, self.__zoom)

        self.__slingshotTermine : bool = False
        self.__vitesseAffiche : bool = False

        self.__volailleDeCouleursAssorties : QImage = QImage("projects/p2/assets/sprites/oiseau/John.png")
        self.__arrierePlan : QImage = QImage("projects/p2/assets/sprites/environnement/en_djarierre.jpg")
        self.__afficherArrierePlan : bool = True
        self.__slingshot : QImage = QImage("projects/p2/assets/sprites/environnement/Slingshot_Classic.webp")

    def vitesseChanger(self) -> bool : 
        return self.__vitesseAffiche

    def mettreVitesseChanger(self,valeur) ->None:
        self.__vitesseAffiche = valeur
        
    def centreCamera(self) -> tuple[float, float]:
        return self.__centreCamera

    @Slot(str)
    def changerVolaille(self, path : str) -> None:
        self.__volailleDeCouleursAssorties = QImage(path)

    @Slot(tuple)
    def setCentreCamera(self, value : tuple[float, float]) -> None:
        self.__centreCamera = value

    def aspectRatio(self) -> float:
        return self.__aspectRatio

    def tailleCamera(self) -> tuple[float, float]:
        return self.__tailleCamera

    @Slot(tuple)
    def setTailleCamera(self, value : tuple[float, float]) -> None:
        self.__tailleCamera = value

    @Slot(bool)
    def setArrierePlanVisible(self, visible : bool) -> None:
        self.__afficherArrierePlan = visible

    def arrierePlanVisible(self) -> bool:
        return self.__afficherArrierePlan

    @Slot(bool)
    def setVitesseVisible(self, visible : bool) -> None:
        self.__vitesseAffiche = visible

    def modifZoom(self) -> float:
        return self.__modifZoom

    @Slot(float)
    def setModifZoom(self, valeur : float) -> None:
        self.__modifZoom = valeur

    def __zoomPourX(self, x : float, rayon : float = 0.0) -> float:
        return 2 * (abs(x - self.__centreCamera[0]) + rayon)

    def __zoomPourY(self, y : float, rayon : float = 0.0) -> float:
        return 2 * (abs(y - self.CENTRE_INITIAL[1]) + rayon)

    def __avoirZoomVertical(self, state : VolailleState) -> float:
        zoom_oiseau = self.__zoomPourY(state.position_oiseau[0, 1], state.rayon_oiseau)
        zoom_slingshot = self.__zoomPourY(state.position_slingshot[1])
        zoom_batiment = self.__zoomPourY(np.max(state.position_structure[:, 1]))
        return max(zoom_oiseau, zoom_slingshot, zoom_batiment)

    def __avoirZoomHorizontal(self, state : VolailleState) -> float:
        zoom_oiseau = self.__zoomPourX((state.position_oiseau[0, 0]+np.mean(state.position_structure, axis=0)[0])/2, state.rayon_oiseau)
        zoom_slingshot = self.__zoomPourX(state.position_slingshot[0])
        centre_batiment = np.mean(state.position_structure[:, 0])
        zoom_batiment = self.__zoomPourX(centre_batiment, min(np.max(np.abs(state.position_structure[:, 0] - centre_batiment)), 200))
        return max(zoom_oiseau, zoom_slingshot, zoom_batiment)

    def __avoirZoomOptimal(self, state : VolailleState) -> float:
        return min(max(self.ZOOM_INITIAL, self.__avoirZoomHorizontal(state) / self.__aspectRatio + 4, self.__avoirZoomVertical(state) + 4), self.ZOOM_MAX)

    def __avoirCentreCamera(self, state : VolailleState) -> tuple[float, float]:
        def lerp(a : float, b : float, t : float) -> float:
            return a + (b - a) * t
        centre_batiment = np.mean(state.position_structure[:, 0])
        centre_scene = centre_batiment * 0.25 + state.position_slingshot[0] * 0.1 + state.position_oiseau[0, 0] * 0.5
        x = lerp(self.__centreCamera[0], centre_scene, self.VITESSE_CAMERA)
        y = lerp(self.__centreCamera[1], self.CENTRE_INITIAL[1] + (self.__zoom - self.ZOOM_INITIAL) / 2.5, self.VITESSE_CAMERA)
        return (x, y)

    def __updateEcran(self, state : VolailleState) -> None:
        self.__aspectRatio : float = self.width() / self.height()
        self.__zoom : float = self.__avoirZoomOptimal(state) / self.__modifZoom
        self.__tailleCamera = (self.__zoom * self.__aspectRatio, self.__zoom)
        self.__centreCamera = self.__avoirCentreCamera(state)

    @Slot()
    def resetVue(self) -> None:
        self.__centreCamera = (self.CENTRE_INITIAL[0], self.CENTRE_INITIAL[1])
        self.__zoom = self.ZOOM_INITIAL
        self.__slingshotTermine = False

    def transformerCoordonneesNumpy(self, x : NDArray[np.float64], y : NDArray[np.float64]) -> NDArray[np.float64]:
        return np.c_[(x - self.__centreCamera[0]) / self.__tailleCamera[0] * self.width() + self.width() / 2, -(y - self.__centreCamera[1]) / self.__tailleCamera[1] * self.height() + self.height() / 2]

    def transformerCoordonnees(self, x : float, y : float) -> QPointF:
        """Transformation des coordonnées du référentiel physique à celui du dessin. """
        return QPointF((x - self.__centreCamera[0]) / self.__tailleCamera[0] * self.width() + self.width() / 2, -(y - self.__centreCamera[1]) / self.__tailleCamera[1] * self.height() + self.height() / 2)

    def transformerTailleNumpy(self, largeur : NDArray[np.float64], hauteur : NDArray[np.float64]) -> NDArray[np.float64]:
        return np.c_[largeur / self.__tailleCamera[0] * self.width(), hauteur / self.__tailleCamera[1] * self.height()]

    def transformerTaille(self, largeur : float, hauteur : float) -> QSizeF:
        """Comme transformationCoordonnees mais avec des longueurs et largeurs"""
        return QSizeF(largeur / self.__tailleCamera[0] * self.width(), hauteur / self.__tailleCamera[1] * self.height())

    def transformerRectangleNumpy(self, x : NDArray[np.float64], y : NDArray[np.float64], w : NDArray[np.float64], h : NDArray[np.float64]) -> NDArray[np.float64]:
        pos : NDArray[np.float64] = self.transformerCoordonneesNumpy(x, y)
        taille : NDArray[np.float64] = self.transformerTailleNumpy(w, h)
        pos -= taille / 2
        return np.c_[pos, taille]

    def transformerRectangle(self, x : float, y : float, w : float, h : float) -> QRectF:
        """Traduit les coordonnées du référentiel physique au référentiel du dessin et le centre"""
        pos : QPointF = self.transformerCoordonnees(x, y)
        taille : QSizeF = self.transformerTaille(w, h)
        rectF : QRectF = QRectF(pos - QPointF(taille.width() / 2, taille.height() / 2), taille)
        return rectF

    def __dessinerOiseau(self, painter : QPainter, state : VolailleState) -> None:
        rect : QRectF = self.transformerRectangle(state.position_oiseau[0, 0], state.position_oiseau[0, 1], state.rayon_oiseau * 2, state.rayon_oiseau * 2)
        painter.drawImage(rect, self.__volailleDeCouleursAssorties)

    def __dessinerVitesse(self, painter : QPainter, state : VolailleState) -> None:
        boutModele : tuple[float, float] = (state.position_oiseau[0, 0] + state.vitesse_oiseau[0, 0],
                                state.position_oiseau[0, 1] + state.vitesse_oiseau[0, 1])
        bout : QPointF = self.transformerCoordonnees(boutModele[0], boutModele[1])
        centreOiseau : QPointF = self.transformerCoordonnees(state.position_oiseau[0, 0], state.position_oiseau[0, 1])
        diametreBout : float = state.rayon_oiseau / 3
        rect : QRectF = self.transformerRectangle(boutModele[0], boutModele[1], diametreBout, diametreBout)

        couleur : QColor = QColor("#9500FF")
        painter.setBrush(couleur)
        painter.setPen(couleur)
        painter.drawLine(centreOiseau, bout)
        painter.drawEllipse(rect)


    def __dessinerSlingshot(self, painter : QPainter, state : VolailleState) -> None:
        """Dessine le slingshot et sa corde"""

        slingshotLargeur = self.__slingshot.width() / self.__slingshot.height() * state.position_slingshot[1]
        rect : QRectF = self.transformerRectangle(state.position_slingshot[0], state.position_slingshot[1] / 2, slingshotLargeur, state.position_slingshot[1])
        painter.drawImage(rect, self.__slingshot)


        if state.position_oiseau[0, 0] < state.position_slingshot[0] and not self.__slingshotTermine:
            painter.setPen(QColor("#91042f"))
            oiseau : QPointF = self.transformerCoordonnees(state.position_oiseau[0, 0], state.position_oiseau[0, 1])
            for i in range(4):
                painter.drawLine(rect.topLeft() + QPointF(0, i), oiseau + QPointF(0, i))
            painter.setPen(QColor(0, 0, 0, 0))
        elif state.position_oiseau[0, 0] > state.position_slingshot[0]:
            self.__slingshotTermine = True

    def __dessinerSol(self, painter : QPainter, state : VolailleState) -> None:
        """Dessine un gros rectangle qui prend toute la place d'en bas"""
        pos : QPointF = self.transformerCoordonnees(0, 0)
        rect : QRectF = QRectF(0, pos.y(), self.width(), self.height() - pos.y())
        painter.setBrush(QColor("#138510"))
        painter.drawRect(rect)

    def __dessinerPoints(self, painter: QPainter, state : VolailleState) -> None:
        painter.setBrush(QColor("#818181"))
        tailles : NDArray[np.float64] = np.full((state.position_structure.shape[0]), 2 * VolailleParams.rayonPoints, dtype=np.float64)
        rectangles : NDArray[np.float64] = self.transformerRectangleNumpy(state.position_structure[:, 0], state.position_structure[:, 1], tailles, tailles)
        for i in range(state.position_structure.shape[0]):
            rect: QRectF = QRectF(*rectangles[i, :])
            painter.drawEllipse(rect)

    def __dessinerLiens(self,painter:QPainter,state:VolailleState) -> None:
        painter.setPen(QColor("#494949"))
        positions_a : NDArray[np.float64] = self.transformerCoordonneesNumpy(state.position_structure[state.liens_structure[:, 0], 0], state.position_structure[state.liens_structure[:, 0], 1])
        positions_b : NDArray[np.float64] = self.transformerCoordonneesNumpy(state.position_structure[state.liens_structure[:, 1], 0], state.position_structure[state.liens_structure[:, 1], 1])
        for i in range(state.liens_structure.shape[0]):
            painter.drawLine(QPointF(*positions_a[i, :]), QPointF(*positions_b[i, :]))

    def __dessinerArrierePlan(self, painter:QPainter) -> None:
        if self.__afficherArrierePlan:
            aspectRatio = self.__arrierePlan.width() / self.__arrierePlan.height()
            painter.drawImage(QRectF(-self.width() * aspectRatio / 4, 0, self.width() * aspectRatio, self.height() * 1.25), self.__arrierePlan)
        else:
            painter.fillRect(QRect(0, 0, self.width(), self.height()), QColor("#87CEFA"))

    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        painter.setPen(QColor(0, 0, 0, 0))
        self.__dessinerArrierePlan(painter)
        self.__updateEcran(state)
        self.__dessinerSol(painter, state)
        self.__dessinerSlingshot(painter, state)
        self.__dessinerOiseau(painter, state)
        self.__dessinerPoints(painter, state)
        self.__dessinerLiens(painter, state)
        if self.__vitesseAffiche:
            self.__dessinerVitesse(painter, state)

    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 520)
