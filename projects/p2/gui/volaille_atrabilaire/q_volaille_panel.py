from typing import override

from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QSizePolicy
from PySide6.QtCore import QEvent, QPoint, QSize, QRect, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from projects.p2.gui.volaille_atrabilaire import q_params
from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue
from projects.p2.gui.volaille_atrabilaire.q_graphique import QGraphique
from projects.p2.gui.volaille_atrabilaire.q_params import QParams

import pyqtgraph as pg

from numpy.typing import NDArray
import numpy as np

class QVolaillePanel(QSimulationPanel[VolailleAtrabilaireSim]):

    TAILLE_IMAGE : QSize = QSize(800, 600)

    def __init__(self,parent: QWidget|None = None):
        super().__init__(VolailleAtrabilaireSim(VolailleParams()),parent)

        self.__toggleGraphiques : QPushButton = QPushButton("Afficher/masquer", checkable=True)
        self.__graphEnergie : QGraphique = QGraphique("Graphique de l'énergie de l'oiseau (J)",["Ug","K","E"], (0, 1000))
        self.__graphTraj : QGraphique = QGraphique("Graphique de la trajectoire (m)",["h(t)","x(t)"], (0, 200))

        self.__toggleGraphiques.toggled.connect(self.__graphEnergie.toggleGraphique)
        self.__toggleGraphiques.toggled.connect(self.__graphTraj.toggleGraphique)

        self.__vue = QVolailleVue()

        engine = self.engine()
        engine.snapshotReady.connect(self.__vue.showSnapshot)
        engine.snapshotReady.connect(self.__actualiser)
        engine.simulationReset.connect(self.__vue.resetVue)
        engine.simulationReset.connect(self.__graphEnergie.reset)
        engine.simulationReset.connect(self.__graphTraj.reset)

        self.__params = QParams(engine)
        self.__params.changerVolaille.connect(self.changerVolaille)
        self.__params.changerZoom.connect(self.__vue.setModifZoom)
        self.__params.changerAffichageVitesse.connect(self.__vue.setVitesseVisible)
        self.__params.changerAffichageArrierePlan.connect(self.__vue.setArrierePlanVisible)

#        self.__rafraichissementTemps = QTimer(self)
#        self.__rafraichissementTemps.setInterval(round(1000/15))
        # self.__rafraichissementTemps.timeout.connect(self.__rafraichirPlots)
        self.__faireLayout()

 #       self.showParameters(self.engine().parameters())

    def __faireLayout(self):
        principalLayout = QHBoxLayout(self)

        graphiqueLayout = QVBoxLayout()
        graphiqueLayout.addWidget(self.__toggleGraphiques)
        graphiqueLayout.addWidget(self.__graphEnergie)
        graphiqueLayout.addWidget(self.__graphTraj)

        for objet in (self.__params, self.__vue, graphiqueLayout):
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
        return self.tr("Une simulation de volailles variées, mais de très mauvais humeur, qui détruisent la propriété de l'état comme seul moyen de pression dans une société oligarche où le prolétariat n'a aucun pouvoir. Les bâtiments sont des masses reliées par des ressorts amortis et les oiseaux sont des boules remplies de bile (noire).")

    @override
    def icon(self) -> QIcon:
        pixmap = QPixmap(64,64)
        with QPainter(pixmap) as painter:
            painter.fillRect(QRect(0, 0, 64, 64), QColor("#87CEEB"))
            painter.drawImage(QRect(QPoint(0, 0), QSize(64, 64)), QImage("projects/p2/assets/sprites/oiseau/John.png"))
        return QIcon(pixmap)

    @override
    def exportedFilePrefix(self) -> str:
        return "vol"

    @override
    def view(self):
        return self.__vue

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState : QSimulationEngine.RunState) -> None:
        drapeau : bool = runState is QSimulationEngine.RunState.Running
        self.__params.updateSettings(drapeau)

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        images = {"view": self.__vue.renderImage(QVolaillePanel.TAILLE_IMAGE)}
        return images

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return {"energies":{"U_g": self.__graphEnergie.valeurs()[:, 0].copy(), "K":self.__graphEnergie.valeurs()[:, 1].copy()}, "trajectoire":{"x":self.__graphTraj.valeurs()[:, 1].copy(), "y":self.__graphTraj.valeurs()[:, 0].copy()}}

    @override
    def exportStateTable(self, state : VolailleState) -> dict[str, np.ndarray] | None:
        return {
            "oiseau_pos":state.position_oiseau[0, :],
            "oiseau_vitesse":state.vitesse_oiseau[0, :],
            "oiseau_acceleration":state.acceleration_oiseau[0, :],
            "oiseau_masse":np.array([state.masse_oiseau], np.float64),
            "oiseau_rayon":np.array([state.masse_oiseau], np.float64),
            "structure_x":state.position_structure[:, 0],
            "structure_y":state.position_structure[:, 1],
            "liens_a":state.liens_structure[:, 0],
            "liens_b":state.liens_structure[:, 1],
            "slingshot_pos":np.array(state.position_slingshot, np.float64),
            "gravite":np.array([state.gravite], np.float64)
        }

    @override
    def exportView(self) -> dict[str, object] | None:
        """L'option d'affichage afficherVitesse"""
        return {"afficherVitesse": self.__vue.vitesseChanger()}


    @override
    def importView(self, valeur: dict[str, object]) -> None:
        """Applique des options d'affichage, après les avoir toutes vérifiées : une erreur n'en applique aucune.

        Args:
            valeur: Les options, telles que les rend `exportView`, complètes
                ou partielles.

        Raises:
            ValueError: Une clé est inconnue, ou une valeur n'est pas un
                booléen.
        """
        for cle, valeurCle in valeur.items():
            if cle not in ("showTrace", "showForces"):
                raise ValueError(f"Une clé est inconnu")
            if not isinstance(valeurCle, bool):
                raise ValueError(f"La valeurCle doit être un bool")
        if "afficherVitesse" in valeur:
            self.__vue.mettreVitesseChanger(bool(valeur["afficherVitesse"]))

    @Slot(int)
    def changerVolaille(self, i : int) -> None:
        """Change le sprite de l'oiseau"""

        self.__vue.changerVolaille(q_params.avoirListeSprites()[i])
        self.engine().reset()

    @Slot(Snapshot)
    def __actualiser(self,snapshot:Snapshot):
        etat:VolailleState = snapshot.state

        if not np.all(np.isfinite(etat.position_structure)):
            self.engine().reset()

        temps = snapshot.time
        energiePotentielle = etat.energie_potentielle()
        energieCinetique = etat.energie_cinetique()
        hauteurOiseau = etat.position_oiseau[0,1]
        xOiseau = etat.position_oiseau[0, 0]

        if energiePotentielle + energieCinetique > self.__graphEnergie.rangeY()[1]:
            self.__graphEnergie.setRangeY(0, energiePotentielle + energieCinetique)

        self.__graphEnergie.ajouterPoints(temps, [energiePotentielle, energieCinetique, energieCinetique + energiePotentielle])
        self.__graphTraj.ajouterPoints(temps,[hauteurOiseau, xOiseau])
