from typing import override

from PySide6.QtWidgets import QWidget, QHBoxLayout
from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue

class QVolaillePanel(QSimulationPanel[VolailleAtrabilaireSim]):

    def __init__(self,parent: QWidget|None = None):
        super().__init__(VolailleAtrabilaireSim(VolailleParams()),parent)


        self.__vue = QVolailleVue()
        
        engine = self.engine()
        engine.snapshotReady.connect(self.__vue.showSnapshot)
        engine.simulationReset.connect(self.__vue.resetVue)

        self.__rafraichissementTemps = QTimer(self)
        self.__rafraichissementTemps.setInterval(round(1000/15))
        self.__rafraichissementTemps.timeout.connect(self.__rafraichirPlots)
        self.layOut()

        self.showParameters(self.engine().parameters())

    def layOut(self):
        for widget in (self.__vue,):
            layout = QHBoxLayout(self)
            layout.addWidget(widget)
    
    @override
    def shortTitle(self) -> str:
        return self.tr("Volaille")

    @override
    def longTitle(self) -> str:
        return self.tr("Volaille atrabillaire")

    @override
    def summary(self) ->str:
        return self.tr("Voir des volailles atrabillaires en pleine action. UNCENSORED!!!")

    @override
    def description(self) -> str:
        pass

    @override
    def icon(self) -> QIcon:
        pixmap = QPixmap(64,64)
        return QIcon(pixmap)
    
    def __rafraichirPlots(self):
        pass

    @override
    def exportedFilePrefix(self) ->str:
        return "vol"

    @override
    def view(self):
        return self.__vue

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState) -> None:
        pass

    @override
    def reset(self) -> None:
        pass

    @override
    def exportImages(self):
        pass

    @override
    def exportPlotTables(self):
        pass

    @override
    def exportStateTable(self):
        pass