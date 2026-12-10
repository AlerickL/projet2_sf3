from typing import override

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QFormLayout, QDoubleSpinBox, QGroupBox, QSizePolicy
from PySide6.QtCore import QEvent, QPoint, QSize, QRect, Qt, QTimer, Slot, Signal
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView
from edustem.pyside6.widgets.q_slider_spin_box import QRealSliderSpinBox
from edustem.pyside6.widgets.q_abstract_widget import QAbstractWidget

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue

from typing import Any

class QParams(QGroupBox):

    def __init__(self,engine:QSimulationEngine,parent:QWidget|None = None):
        super().__init__(parent)
        self.__engine : QSimulationEngine = engine
        params = self.__engine.parameters()
        self.setToolTip(panelToolTip("Paramètres de la simulation", "Permet de modifier les conditions générales de la simulation."))

        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)

        self.setTitle('Paramètres')

        self.__principalLayout = QFormLayout(self)

        self.__parametres : dict[str, QRealSliderSpinBox | QDoubleSpinBox] = {}

        self.__ajouterSliderParametre("gravite", "Gravité", "m/s²")
        self.__ajouterSliderParametre("densite_air", "Densité de l'air", "g/m³")
        self.__ajouterSliderParametre("graisse_oiseau", "Taux de graisse", "kg/m³")
        self.__ajouterSliderParametre("rayon_oiseau", "Rayon de l'oiseau", "m")
        self.__ajouterSliderParametre("constante_rappel", "Rappel du slingshot", "N/m")

        self.__engine.simulationReset.connect(self.chargerParametres)
    
    @Slot()
    def __changerParametres(self, *_args) -> None:
        dico : dict[str, Any] = {name: param.value() for name, param in self.__parametres.items()}
        self.__engine.changeParameters(**dico)
    
    @Slot()
    def chargerParametres(self) -> None:
        for membre, param in self.__parametres.items():
            param.blockSignals(True)
            param.setValue(getattr(self.__engine.parameters(), membre))
            param.blockSignals(False)

    def __ajouterSliderParametre(self, membre : str, nom : str, suffixe : str = "") -> None:
        slider = QRealSliderSpinBox()
        slider.setMinimumWidth(250)
        if suffixe: slider.setSuffix(" "+suffixe)
        slider.setRange(getattr(self.__engine.parameters(), membre+"_min"),getattr(self.__engine.parameters(), membre+"_max"))
        slider.setValue(getattr(self.__engine.parameters(), membre))
        self.__principalLayout.addRow(nom, slider)
        slider.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = slider
    
    def __ajouterSpinBoxParametre(self, membre : str, nom : str, prefixe : str = "", suffixe : str = "") -> None:
        spinbox = QDoubleSpinBox()
        if prefixe: spinbox.setPrefix(prefixe + " ")
        if suffixe: spinbox.setSuffix(" "+suffixe)
        spinbox.setRange(getattr(self.__engine.parameters(), membre+"_min"),getattr(self.__engine.parameters(), membre+"_max"))
        spinbox.setValue(getattr(self.__engine.parameters(), membre))
        self.__principalLayout.addRow(nom, spinbox)
        spinbox.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = spinbox
        


        





