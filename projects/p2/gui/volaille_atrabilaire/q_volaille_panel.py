from typing import override

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLayout, QDoubleSpinBox
from PySide6.QtCore import QEvent, QPoint, QSize, QRect, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue
from projects.p2.gui.volaille_atrabilaire.q_graphique import QGraphique
from projects.p2.gui.volaille_atrabilaire.q_params import QParams

import pyqtgraph as pg

class QVolaillePanel(QSimulationPanel[VolailleAtrabilaireSim]):

    def __init__(self,parent: QWidget|None = None):
        super().__init__(VolailleAtrabilaireSim(VolailleParams()),parent)

        self.__graphEnergie = QGraphique("Graphique de l'énergie de l'oiseau",["Énergie potentielle","Énergie cinétique"],[], (0, 200))
        self.__graphTraj = QGraphique("Graphique de la trajectoire",["Trajectoire"],[], (0, 100))

        self.__vue = QVolailleVue()
        
        engine = self.engine()
        engine.snapshotReady.connect(self.__vue.showSnapshot)
        engine.snapshotReady.connect(self.__actualiser)
        engine.simulationReset.connect(self.__vue.resetVue)
        engine.simulationReset.connect(self.__graphEnergie.reset)
        engine.simulationReset.connect(self.__graphTraj.reset)

        self.__params = QParams(engine.parameters())

        self.__params.graviteChange.connect(self.changerGravite)

        self.__rafraichissementTemps = QTimer(self)
        self.__rafraichissementTemps.setInterval(round(1000/15))
        self.__rafraichissementTemps.timeout.connect(self.__rafraichirPlots)
        self.__faireLayout()

        self.showParameters(self.engine().parameters())

    @Slot(float)
    def changerGravite(self,valeur:float):
        self.engine().changeParameters(gravite=valeur)



    def __faireLayout(self):
        principalLayout = QHBoxLayout(self)

        graphiqueLayout = QVBoxLayout()
        graphiqueLayout.addWidget(self.__graphEnergie)
        graphiqueLayout.addWidget(self.__graphTraj)
        
        for objet in (self.__params,self.__vue, graphiqueLayout):
            if isinstance(objet, QWidget):
                principalLayout.addWidget(objet)
            else:
                principalLayout.addLayout(objet)
    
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
        with QPainter(pixmap) as painter:
            painter.drawImage(QRect(QPoint(0, 0), QSize(64, 64)), QImage("projects/p2/assets/sprites/petit_monsieur_rouge.png"))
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

    @Slot(Snapshot)
    def __actualiser(self,snapshot:Snapshot):

        etat:VolailleState = snapshot.state

        temps = snapshot.time
        energiePotentielle = etat.energie_potentielle()
        energieCinetique = etat.energie_cinetique()
        hauteurOiseau = etat.position_oiseau[0,1]

        self.__graphEnergie.ajouterPoints(temps, [energiePotentielle, energieCinetique])
        self.__graphTraj.ajouterPoints(temps,[hauteurOiseau])

    @staticmethod
    def __creerGraphique(nom: str) -> pg.PlotWidget:
        """Un graphique vide, sans parent ; ses couleurs viennent ensuite de la palette (`QPendulumPanel._Plots.applyColors`)."""
        graphique = pg.PlotWidget()
        graphique.setObjectName(nom)
        graphique.setMinimumHeight(120)

        graphique.getPlotItem().disableAutoRange()

        graphique.getPlotItem().setDownsampling(auto=True, mode="peak")
        graphique.getPlotItem().setClipToView(True)
        return graphique