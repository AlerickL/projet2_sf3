from typing import override

from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtCore import QPointF, QRectF, QSizeF, QSize, Qt, Slot, QRect
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QImage, QPalette, QPen, QPolygonF, QStaticText, QTextItem

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState

import numpy as np
from numpy.typing import NDArray

class QVolailleVue(QSimulationView[VolailleState]):
    DECALAGE_CAMERA : float = 1.5
    CENTRE_INITIAL : tuple[float, float] = (0, 4)
    ZOOM_INITIAL : float = 10
    VITESSE_CAMERA : float = 0.5

    RAYON_POINT_STRUCTURE : float =0.5

    def __init__(self, parent:QWidget|None = None):
        super().__init__(VolailleState, parent)
        self.setAutoFillBackground(True)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(self.sizeHint())

        self.__centreCamera : tuple[float, float] = (self.CENTRE_INITIAL[0] + self.DECALAGE_CAMERA, self.CENTRE_INITIAL[1])
        self.__aspectRatio : float = self.width() / self.height()
        self.__zoom : float = self.ZOOM_INITIAL
        self.__tailleCamera : tuple[float, float] = (self.__zoom * self.__aspectRatio, self.__zoom)

        self.__volailleDeCouleursAssorties : QImage = QImage("projects/p2/assets/sprites/gros_gras.png")

    def centreCamera(self) -> tuple[float, float]:
        return self.__centreCamera

    @Slot(str)
    def setVolailleSprite(self, path : str) -> None:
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

    def __zoomPourX(self, x : float, rayon : float = 0.0) -> float:
        return 2 * (abs(x - self.__centreCamera[0]) + rayon)

    def __zoomPourY(self, y : float, rayon : float = 0.0) -> float:
        return 2 * (abs(y - self.CENTRE_INITIAL[1]) + rayon)

    def __avoirZoomVertical(self, state : VolailleState) -> float:
        zoom_oiseau = self.__zoomPourY(state.position_oiseau[0, 1], state.rayon_oiseau)
        zoom_slingshot = self.__zoomPourY(state.position_slingshot[1])
        return max(zoom_oiseau, zoom_slingshot)

    def __avoirZoomHorizontal(self, state : VolailleState) -> float:
        zoom_oiseau = self.__zoomPourX((state.position_oiseau[0, 0]+np.mean(state.position_structure, axis=0)[0])/2, state.rayon_oiseau)
        zoom_slingshot = self.__zoomPourX(state.position_slingshot[0]) if state.position_oiseau[0, 0] <= state.position_slingshot[0] else 0
        zoom_batiment = self.__zoomPourX(np.mean(state.position_structure, axis=0)[0])
        return max(zoom_oiseau, zoom_slingshot, zoom_batiment)

    def __avoirZoomOptimal(self, state : VolailleState) -> float:
        return max(self.ZOOM_INITIAL, self.__avoirZoomHorizontal(state), self.__avoirZoomVertical(state))

    def __avoirCentreCamera(self, state : VolailleState) -> tuple[float, float]:
        def lerp(a : float, b : float, t : float) -> float:
            return a + (b - a) * t
        x = lerp(self.__centreCamera[0], state.position_oiseau[0, 0] + self.DECALAGE_CAMERA, self.VITESSE_CAMERA)
        y = lerp(self.__centreCamera[1], self.CENTRE_INITIAL[1] + (self.__zoom - self.ZOOM_INITIAL) / 2, self.VITESSE_CAMERA)
        return (x, y)

    def __updateEcran(self, state : VolailleState) -> None:
        self.__aspectRatio : float = self.width() / self.height()
        self.__zoom : float = self.__avoirZoomOptimal(state)
        self.__tailleCamera = (self.__zoom * self.__aspectRatio, self.__zoom)
        self.__centreCamera = self.__avoirCentreCamera(state)

    @Slot()
    def resetVue(self) -> None:
        self.__centreCamera = (self.CENTRE_INITIAL[0] + self.DECALAGE_CAMERA, self.CENTRE_INITIAL[1])
        self.__zoom = self.ZOOM_INITIAL

    def transformerCoordonnees(self, x : float, y : float) -> QPointF:
        """Transformation des coordonnées du référentiel physique à celui du dessin. """
        return QPointF((x - self.__centreCamera[0]) / self.__tailleCamera[0] * self.width() + self.width() / 2, -(y - self.__centreCamera[1]) / self.__tailleCamera[1] * self.height() + self.height() / 2)

    def transformerTaille(self, largeur : float, hauteur : float) -> QSizeF:
        """Comme transformationCoordonnees mais avec des longueurs et largeurs"""
        return QSizeF(largeur / self.__tailleCamera[0] * self.width(), hauteur / self.__tailleCamera[1] * self.height())

    def transformerRectangle(self, x : float, y : float, w : float, h : float) -> QRectF:
        """Traduit les coordonnées du référentiel physique au référentiel du dessin et le centre"""
        pos : QPointF = self.transformerCoordonnees(x, y)
        taille : QSizeF = self.transformerTaille(w, h)
        rectF : QRectF = QRectF(pos - QPointF(taille.width() / 2, taille.height() / 2), taille)
        return rectF


    def __dessinerOiseau(self, painter : QPainter, state : VolailleState) -> None:
        rect : QRectF = self.transformerRectangle(state.position_oiseau[0, 0], state.position_oiseau[0, 1], state.rayon_oiseau * 2, state.rayon_oiseau * 2)
        painter.drawImage(rect, self.__volailleDeCouleursAssorties)

    def __dessinerSlingshot(self, painter : QPainter, state : VolailleState) -> None:
        """Dessine le slingshot et sa corde"""
        rect : QRectF = self.transformerRectangle(state.position_slingshot[0], state.position_slingshot[1] / 2, 0.25, state.position_slingshot[1])
        painter.setBrush(QColor("#D7BA89"))
        painter.drawRect(rect)

        if state.position_oiseau[0, 0] < state.position_slingshot[0]:
            painter.setPen(QColor("#91042f"))
            oiseau : QPointF = self.transformerCoordonnees(state.position_oiseau[0, 0], state.position_oiseau[0, 1])
            for i in range(4):
                painter.drawLine(rect.topLeft() + QPointF(0, i), oiseau + QPointF(0, i))
            painter.setPen(QColor(0, 0, 0, 0))

    def __dessinerSol(self, painter : QPainter, state : VolailleState) -> None:
        """Dessine un gros rectangle qui prend toute la place d'en bas"""
        pos : QPointF = self.transformerCoordonnees(0, 0)
        rect : QRectF = QRectF(0, pos.y(), self.width(), self.height() - pos.y())
        painter.setBrush(QColor("#138510"))
        painter.drawRect(rect)

    def __dessinerPoints(self, painter: QPainter, state : VolailleState) -> None:
        painter.setBrush(QColor("#818181"))
        for i in range(state.position_structure.shape[0]):
            rect: QRectF = self.transformerRectangle(state.position_structure[i,0],state.position_structure[i,1],self.RAYON_POINT_STRUCTURE,self.RAYON_POINT_STRUCTURE)
            painter.drawEllipse(rect)

    def __dessinerLiens(self,painter:QPainter,state:VolailleState) -> None:
        painter.setPen(QColor("#818181"))
        for i in range(state.liens_structure.shape[0]):
            painter.drawLine(self.transformerCoordonnees(state.position_structure[state.liens_structure[i,0],0],state.position_structure[state.liens_structure[i,0],1]),self.transformerCoordonnees(state.position_structure[state.liens_structure[i,1],0],state.position_structure[state.liens_structure[i,1],1]))


    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        painter.fillRect(QRect(0, 0, self.width(), self.height()), QColor("#87CEEB"))
        painter.setPen(QColor(0, 0, 0, 0))
        self.__updateEcran(state)
        self.__dessinerSol(painter, state)
        self.__dessinerSlingshot(painter, state)
        self.__dessinerOiseau(painter, state)
        self.__dessinerPoints(painter,state)
        self.__dessinerLiens(painter,state)

    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 520)
