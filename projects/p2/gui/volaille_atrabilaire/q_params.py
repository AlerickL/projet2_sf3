from typing import override

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLayout, QDoubleSpinBox, QGroupBox
from PySide6.QtCore import QEvent, QPoint, QSize, QRect, Qt, QTimer, Slot, Signal
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue

class QParams(QGroupBox):

    graviteChange = Signal(float)

    def __init__(self,params:VolailleParams,parent:QWidget|None = None):
        super().__init__(parent)
        self.setTitle('Réglage')

        principalLayout = QVBoxLayout(self)

        self.__gravite = QDoubleSpinBox()
        self.__gravite.setPrefix("Gravité ")
        self.__gravite.setSuffix(" m/s^2")
        self.__gravite.setRange(params.gravite_min,params.gravite_max)

        self.__densiteAir = QDoubleSpinBox()
        self.__densiteAir.setPrefix("Densité de l'air ")
        self.__densiteAir.setSuffix(" kg/m^2")
        self.__densiteAir.setRange(params.densite_air_min,params.densite_air_max)

        self.__rayonOiseau = QDoubleSpinBox()
        self.__rayonOiseau.setPrefix("Rayon de l'oiseau ")
        self.__rayonOiseau.setSuffix(" m")
        self.__rayonOiseau.setRange(params.rayon_oiseau_min,params.rayon_oiseau_max)

        self.__constanteRappel = QDoubleSpinBox()
        self.__constanteRappel.setPrefix("constante de rappel ")
        self.__constanteRappel.setSuffix(" N/m")
        self.__constanteRappel.setRange(params.constante_rappel_min,params.constante_rappel_max)

        principalLayout.addWidget(self.__gravite)
        principalLayout.addWidget(self.__densiteAir)
        principalLayout.addWidget(self.__rayonOiseau)
        principalLayout.addWidget(self.__constanteRappel)

        self.__gravite.setValue(params.gravite)
        self.__densiteAir.setValue(params.densite_air)
        self.__rayonOiseau.setValue(params.rayon_oiseau)
        self.__constanteRappel.setValue(params.constante_rappel)

        self.__gravite.valueChanged.connect(self.graviteChange)


    def __mettreValeurs(self,params:VolailleParams):
        self.__gravite.setValue(params.gravite)


        





