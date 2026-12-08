from typing import override

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Slot, QRect
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QImage, QPalette, QPen, QPolygonF, QStaticText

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
        self.sprite : QImage = QImage("projects\\p2\\assets\\sprites\\petit_monsieur_rouge.png")


    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        for i in range(state.position_oiseau.shape[0]):
            pos : QPointF = QPointF(state.position_oiseau[i,0], state.position_oiseau[i,1])
            taille : QSize = QSize(50, 50)
            rectF : QRectF = QRectF(pos, taille)
            painter.setClipPath(self.avoirPainterPath(pos, taille))

            painter.drawImage(rectF, self.sprite)
            # painter.drawEllipse(QPointF(state.position_oiseau[i,0], state.position_oiseau[i,1]), 10, 10)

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



        
