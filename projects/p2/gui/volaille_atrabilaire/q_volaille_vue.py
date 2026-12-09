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

    def __init__(self, parent:QWidget|None = None):
        super().__init__(VolailleState, parent)
        self.setAutoFillBackground(True)

        self.__centre_camera : tuple[float, float] = (0, 0)
        self.__aspect_ratio : float = self.width() / self.height()
        self.__taille_camera : tuple[float, float] = (50 * self.__aspect_ratio, 50)

        self.__volaille_de_couleurs_assorties : QImage = QImage("projects\\p2\\assets\\sprites\\le_oizo_jaune.png")
    
    @property
    def centre_camera(self) -> tuple[float, float]:
        return self.__centre_camera
    
    @centre_camera.setter
    def centre_camera(self, value : tuple[float, float]) -> None:
        self.__centre_camera = value
    
    @property
    def aspect_ratio(self) -> float:
        return self.__aspect_ratio
    
    @property
    def taille_camera(self) -> tuple[float, float]:
        return self.__taille_camera
    
    @taille_camera.setter
    def taille_camera(self, value : tuple[float, float]) -> None:
        self.__taille_camera = value

    def transformer_coordonees(self, x : float, y : float) -> QPointF:
        return QPointF((x - self.__centre_camera[0]) / self.__taille_camera[0] * self.width() + self.width() / 2, (-y - self.__centre_camera[1]) / self.__taille_camera[1] * self.height() + self.height() / 2)

    def transformer_taille(self, largeur : float, hauteur : float) -> QSizeF:
        return QSizeF(largeur / self.__taille_camera[0] * self.width(), hauteur / self.__taille_camera[1] * self.height())

    def dessiner_oiseau(self, painter : QPainter, state : VolailleState) -> None:
        pos : QPointF = self.transformer_coordonees(state.position_oiseau[0, 0], state.position_oiseau[0, 1])
        taille : QSizeF = self.transformer_taille(state.rayon_oiseau, state.rayon_oiseau)
        rectF : QRectF = QRectF(pos, taille)
        painter.setClipPath(self.avoirPainterPath(pos, taille))
        painter.drawImage(rectF, self.__volaille_de_couleurs_assorties)

    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        self.dessiner_oiseau(painter, state)
        
    @override
    def sizeHint(self) -> QSize:
        return QSize(520,520)

    @staticmethod
    def avoirPainterPath(pos : QPointF, taille : QSize) -> QPainterPath:
        # La boite au tour du sprite
        rectangle_taille_sprite : QRectF =  QRectF(pos, taille)

        # un masque de la taille du sprite en forme de cercle
        masque_cercle : QPainterPath = QPainterPath()
        masque_cercle.addEllipse(rectangle_taille_sprite)

        return masque_cercle



        
