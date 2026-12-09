from typing import override

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import QPointF, QRectF, QSizeF, QSize, Qt, Slot, QRect
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QImage, QPalette, QPen, QPolygonF, QStaticText, QTextItem

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState

class QVolailleVue(QSimulationView[VolailleState]):
    CENTRE_INITIAL : tuple[float, float] = (0, 0)
    ZOOM_INITIAL : float = 15

    def __init__(self, parent:QWidget|None = None):
        super().__init__(VolailleState, parent)
        self.setAutoFillBackground(True)

        self.__centreCamera : tuple[float, float] = self.CENTRE_INITIAL
        self.__aspectRatio : float = self.width() / self.height()
        self.__zoom : float = self.ZOOM_INITIAL
        self.__tailleCamera : tuple[float, float] = (self.__zoom * self.__aspectRatio, self.__zoom)

        self.__volailleDeCouleursAssorties : QImage = QImage("projects/p2/assets/sprites/gros_gras.png")
    
    def centreCamera(self) -> tuple[float, float]:
        return self.__centreCamera
    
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
    
    def __updateEcran(self, state : VolailleState) -> None:
        self.__aspectRatio : float = self.width() / self.height()
        self.__tailleCamera = (self.__zoom * self.__aspectRatio, self.__zoom)
        self.__centreCamera = (self.__centreCamera[0] + (state.position_oiseau[0, 0] + 10 - self.__centreCamera[0]) * 0.01, self.__centreCamera[1])
    
    @Slot()
    def resetVue(self) -> None:
        self.__centreCamera = self.CENTRE_INITIAL
        self.__zoom = self.ZOOM_INITIAL

    def transformerCoordonees(self, x : float, y : float) -> QPointF:
        return QPointF((x - self.__centreCamera[0]) / self.__tailleCamera[0] * self.width() + self.width() / 2, -(y - self.__centreCamera[1]) / self.__tailleCamera[1] * self.height() + self.height() / 2)

    def transformerTaille(self, largeur : float, hauteur : float) -> QSizeF:
        return QSizeF(largeur / self.__tailleCamera[0] * self.width(), hauteur / self.__tailleCamera[1] * self.height())
    
    def transformerRectangle(self, x : float, y : float, w : float, h : float) -> QRectF:
        pos : QPointF = self.transformerCoordonees(x, y)
        taille : QSizeF = self.transformerTaille(w, h)
        rectF : QRectF = QRectF(pos - QPointF(taille.width() / 2, taille.height() / 2), taille)
        return rectF

    def __dessiner_oiseau(self, painter : QPainter, state : VolailleState) -> None:
        rect : QRectF = self.transformerRectangle(state.position_oiseau[0, 0], state.position_oiseau[0, 1], state.rayon_oiseau * 2, state.rayon_oiseau * 2)
        painter.drawImage(rect, self.__volailleDeCouleursAssorties)

    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        self.__updateEcran(state)
        rect : QRectF = self.transformerRectangle(10, 0, 5, 5)
        painter.setBrush(QColor(128, 128, 128))
        painter.drawRect(int(rect.x()), int(rect.y()), int(rect.width()), int(rect.height()))
        self.__dessiner_oiseau(painter, state)
        
    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 520)



        
