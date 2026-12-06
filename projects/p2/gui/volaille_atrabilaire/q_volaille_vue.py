from typing import override

from PySide6.QtWidgets import QWidget
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Slot
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPalette, QPen, QPolygonF, QStaticText

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState

class QVolailleVue(QSimulationView[VolailleState]):
    
    def __init__(self, parent:QWidget|None = None):
        super().__init__(VolailleState,parent)
        self.setAutoFillBackground(True)

    @override
    def paintState(self, painter:QPainter, state:VolailleState):
        for i in range(state.position_oiseau.shape[0]):
            painter.drawEllipse(QPointF(state.position_oiseau[i,0],state.position_oiseau[i,1]),10,10)

    @override
    def sizeHint(self) -> QSize:
        return QSize(520,520)