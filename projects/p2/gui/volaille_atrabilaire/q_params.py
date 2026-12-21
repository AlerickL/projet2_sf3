from PySide6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QFormLayout, QDoubleSpinBox, QGroupBox, QSizePolicy, QLabel, QFrame, QScrollArea, QComboBox, QRadioButton, QCheckBox
from PySide6.QtCore import QEvent, QPointF, QSize, QRect, Qt, QTimer, Slot, Signal
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView
from edustem.pyside6.widgets.q_slider_spin_box import QRealSliderSpinBox, QSliderSpinBox
from edustem.pyside6.widgets.q_real_slider import QRealDial
from edustem.pyside6.widgets.q_abstract_widget import QAbstractWidget

from projects.p2.model.volaille_atrabilaire.volaille_atrabilaire_sim import VolailleAtrabilaireSim, VolailleState
from projects.p2.model.volaille_atrabilaire.volaille_params import VolailleParams
from projects.p2.gui.volaille_atrabilaire.q_volaille_vue import QVolailleVue

from numpy.typing import NDArray
import numpy as np

from typing import Any, override
from pathlib import Path
from abc import abstractmethod

from os import path

class QCustomParamWidget[T](QAbstractWidget):
    valueChanged : Signal = Signal(Any)

    @abstractmethod
    def value(self) -> T:
        pass

    @abstractmethod
    @Slot(Any)
    def setValue(self, value : T) -> None:
        pass

class QRealDialSpinBox(QWidget):
    valueChanged : Signal = Signal(float)

    def __init__(self, parent : QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QHBoxLayout(self)

        self.__dial : QRealDial = QRealDial()
        self.__dial.valueChanged.connect(self.__updateSpinBox)
        self.__dial.valueChanged.connect(self.valueChanged)
        layout.addWidget(self.__dial)

        self.__spinbox : QDoubleSpinBox = QDoubleSpinBox()
        self.__spinbox.valueChanged.connect(self.__updateDial)
        self.__spinbox.valueChanged.connect(self.valueChanged)
        self.__spinbox.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.__spinbox)

    @Slot(float)
    def __updateSpinBox(self, value : float) -> None:
        self.__dial.blockSignals(True)
        self.__dial.setValue(value)
        self.__dial.blockSignals(False)

    @Slot(float)
    def __updateDial(self, value : float) -> None:
        self.__spinbox.blockSignals(True)
        self.__spinbox.setValue(value)
        self.__spinbox.blockSignals(False)

    def value(self) -> float:
        return self.__dial.value()

    @Slot(float)
    def setValue(self, value : float) -> None:
        self.__dial.blockSignals(True)
        self.__dial.setValue(value)
        self.__dial.blockSignals(False)
        self.__spinbox.setValue(value)

    def setRange(self, min : float, max : float) -> None:
        self.__dial.setRange(min, max)
        self.__spinbox.setRange(min, max)

    def setDecimals(self, decimals : int) -> None:
        self.__dial.setDecimals(decimals)
        self.__spinbox.setDecimals(decimals)

    def setSuffix(self, suffix : str) -> None:
        self.__spinbox.setSuffix(suffix)

    def setWrapping(self, on : bool) -> None:
        self.__dial.setWrapping(on)

class QVentEditor(QCustomParamWidget[tuple[float, float]]):
    valueChanged : Signal = Signal(tuple)

    LARGEUR_GRAPHIQUE = 72
    HAUTEUR_GRAPHIQUE = 72

    def __init__(self, parent : QWidget | None = None) -> None:
        super().__init__(parent)

        self.setToolTip(panelToolTip("Modificateur de vent", "Permet de modifier le vent appliqué sur tout objet simulé. "))

        layout = QHBoxLayout(self)
        layout2 = QFormLayout()
        layout.addLayout(layout2)

        self.__directionSlider : QRealSliderSpinBox = QRealSliderSpinBox()
        self.__directionSlider.setValue(0)
        self.__directionSlider.setRange(-180, 180)
        self.__directionSlider.setWrapping(True)
        self.__directionSlider.setSuffix("°")
        self.__directionSlider.setWrapping(True)

        self.__normeSlider : QRealSliderSpinBox = QRealSliderSpinBox()
        self.__normeSlider.setValue(VolailleParams.ventMin)
        self.__normeSlider.setRange(VolailleParams.ventMin, VolailleParams.ventMax)
        self.__normeSlider.setSuffix("m/s")

        layout2.addRow("Direction", self.__directionSlider)
        layout2.addRow("Norme", self.__normeSlider)

        self.__graphiqueVent : QLabel = QLabel()
        self.__graphiqueVent.setMinimumSize(QVentEditor.LARGEUR_GRAPHIQUE, QVentEditor.HAUTEUR_GRAPHIQUE)
        layout.addWidget(self.__graphiqueVent)

        self.__directionSlider.valueChanged.connect(self.__emitValue)
        self.__normeSlider.valueChanged.connect(self.__emitValue)
        self.valueChanged.connect(self.updateGraphique)

    @Slot(tuple)
    def updateGraphique(self, vent : tuple[float, float]) -> None:
        w, h = QVentEditor.LARGEUR_GRAPHIQUE, QVentEditor.HAUTEUR_GRAPHIQUE
        pix : QPixmap = QPixmap(w, h)
        pix.fill(QColor(0, 0, 0, 0))
        with QPainter(pix) as painter:
            painter.setBrush(QColor("#007FFF"))
            painter.setPen(QColor("#007FFF"))
            centreX, centreY = w / 2, h / 2
            if vent[0] == 0 and vent[1] == 0:
                painter.drawEllipse(QPointF(centreX, centreY), 2, 2)
            else:
                multVent = np.sqrt(self.norme() / VolailleParams.ventMax) / self.norme() # Rend le vecteur de vent plus visible quand il est petit
                boutX, boutY = centreX + vent[0] * multVent * (w / 2 - 1), centreY - vent[1] * multVent * (h / 2 - 1)
                vX, vY = vent[0] / self.norme(), -vent[1] / self.norme()
                centre = QPointF(centreX, centreY)
                bout = QPointF(boutX, boutY)
                n = QPointF(-vY, vX)
                v = QPointF(vX, vY)
                painter.drawEllipse(centre, 1, 1)
                painter.drawLine(centre, bout)
                painter.drawPolygon([bout, bout + n * 3 - v * 4, bout - n * 3 - v * 4])
        self.__graphiqueVent.setPixmap(pix)

    def direction(self) -> float:
        return self.__directionSlider.value()

    @Slot(float)
    def setDirection(self, value : float) -> None:
        self.__directionSlider.setValue(value)

    def norme(self) -> float:
        return self.__normeSlider.value()

    @Slot(float)
    def setNorme(self, value : float) -> None:
        self.__normeSlider.setValue(value)

    @override
    def value(self) -> tuple[float, float]:
        x = self.norme() * np.cos(np.deg2rad(self.direction()))
        y = self.norme() * np.sin(np.deg2rad(self.direction()))
        return (float(x), float(y))

    @Slot(Any)
    def __emitValue(self, *_args) -> None:
        self.valueChanged.emit(self.value())

    @override
    @Slot(tuple)
    def setValue(self, value : tuple[float, float]) -> None:
        self.__directionSlider.blockSignals(True)
        direction = np.rad2deg(np.atan2(value[1], value[0]))
        self.setDirection(direction)
        self.__directionSlider.blockSignals(False)
        norme = np.sqrt(value[0] ** 2 + value[1] ** 2)
        self.setNorme(norme)
        self.updateGraphique(self.value())

type QGeneralParamWidget = QRealSliderSpinBox | QDoubleSpinBox | QRealDialSpinBox | QCustomParamWidget
class QParams(QScrollArea):
    changerVolaille = Signal(int)
    changerZoom : Signal = Signal(float)
    changerAffichageVitesse : Signal = Signal(bool)
    changerAffichageArrierePlan : Signal = Signal(bool)

    def __init__(self,engine:QSimulationEngine,parent:QWidget|None = None):
        super().__init__(parent)
        self.__engine : QSimulationEngine = engine

        # self.setTitle('Paramètres')
        widget = QWidget()
        widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.setWidgetResizable(True)
        self.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(widget)

        self.__principalLayout = QFormLayout(widget)
        # self.__principalLayout.setLabelAlignment(Qt.AlignmentFlag.AlignJustify)

        self.__parametres : dict[str, QGeneralParamWidget] = {}

        self.__ajouterSpinBoxParametre("dt", "Délai", unite="s", description="Le délai de temps entre chaque étape de simulation.", decimales=3)
        self.__ajouterSeparation()

        self.__ajouterSliderParametre("gravite", "Gravité", "m/s²", description="L'accélération gravitationelle verticale de la simulation.")
        self.__ajouterSliderParametre("densiteAir", "Densité de l'air", "kg/m³", description="La densité de l'air, utilisé pour la trainée et le vent. La valeur par défaut est la densité de l'air aux conditions normales au niveau de la mer.", decimales=4)

        _, vent = self.__ajouterGroupe("Vent")
        ventParam : QVentEditor = self.__ajouterParametreCustom("vent", QVentEditor(), layout=vent)
        ventParam.updateGraphique(ventParam.value())

        _, oiseau = self.__ajouterGroupe("Oiseau")
        self.__ajouterComboBoxSprites("Carcasse", description="Le sprite(l'image) représentant l'oiseau.", layout=oiseau)
        self.__ajouterSliderParametre("graisseOiseau", "Graisse", "kg/m³", description="Correspond à la masse volumique de l'oiseau, car nous avons approximé les oiseaux comme des boules remplies de graisses.En réalité, c'est une autre approximation, car ils sont en réalité rempli de bile.", layout=oiseau)
        self.__ajouterSliderParametre("rayonOiseau", "Rayon", "m", description="Le rayon de l'oiseau en mètres, car un oiseau est une boule de graisse.", layout=oiseau)
        self.__ajouterSliderParametre("restitutionOiseau", "Restitution", description="Le coefficient de restitution de l'oiseau.", layout=oiseau)

        _, slingshot = self.__ajouterGroupe("Slingshot")
        self.__ajouterSliderParametre("rappelSlingshot", "Rappel", "N/m", description="La constante de rappel de l'élastique du slingshot. Agît comme un contrôle de puissance du slingshot.", layout=slingshot)
        self.__ajouterSliderParametre("distanceSlingshot", "Distance", "m", description="La distance horizontale entre le slingshot et l'oiseau.", layout=slingshot)
        self.__ajouterSliderParametre("hauteurSlingshot", "Hauteur", "m", description="La distance verticale entre le dessus du slingshot et le sol.", layout=slingshot)

        _, building = self.__ajouterGroupe("Bâtiment")
        self.__ajouterSliderParametre("rappelStructure", "Rappel", "N/m", description="La constante de rappel des liens du bâtiment. Une plus haute constante de rappel crée des redressements plus rapides mais plus violents. Une constante de rappel petite crée des bâtiment mous et lents à se rétablir.", layout=building)
        self.__ajouterSliderParametre("amortissementStructure", "Amortissement", description="Permet de stabiliser les liaisons du bâtiment. Une haute constante d'amortissement crée un bâtiment raide, alors qu'une basse constante crée un bâtiment flexible et gellatineux.", layout=building)
        self.__ajouterSliderParametre("massePoints", "Masse / point", "kg", description="La masse de chaque point dans le bâtiment simulé.", layout=building)
        self.__ajouterSliderParametre("restitutionStructure", "Restitution", description="Le coefficient de restitution du bâtiment simulé. Lorsque la restitution est élevée, le bâtiment devient rebondissant.", layout=building)
        self.__ajouterSliderParametre("etirementCritique", "Etirement max", description="Le taux d'étirement maximal d'un lien avant qu'il se brise.", layout=building)
        self.__ajouterSliderParametre("forceCritique", "Impact max", "N", description="La force d'impact maximale qu'un lien peut survivre sans de briser.", layout=building)
        self.__ajouterSeparation(building)
        self.__ajouterIntSliderParametre("longueurBatiment", "Longueur", "boites", description="le nombre de boites horizontales dans le batiment", layout=building)
        self.__ajouterIntSliderParametre("hauteurBatiment", "Hauteur", "boites", description="le nombre de boites verticales dans le batiment", layout=building)
        self.__ajouterSliderParametre("tailleBoite", "Taille", "m", description="La taille de chaque boite", layout=building)


        _, sol = self.__ajouterGroupe("Sol")
        self.__ajouterSliderParametre("frictionStatique", "Friction statique", description="La friction statique du sol. La valeur par défaut est la friction statique du chêne.", layout=sol)
        self.__ajouterSliderParametre("frictionCinetique", "Friction cinétique", description="La friction cinétique du sol. La valeur par défaut est la friction statique du chêne.", layout=sol)

        _, affichage = self.__ajouterGroupe(self.tr("Affichage"))

        vitesseToggle = QCheckBox(self.tr(" Afficher"))
        vitesseToggle.setChecked(False)
        vitesseToggle.toggled.connect(self.changerAffichageVitesse)
        affichage.addRow(self.tr("Vitesse"), vitesseToggle)

        arrierePlanToggle = QCheckBox(self.tr(" Afficher"))
        arrierePlanToggle.setChecked(True)
        arrierePlanToggle.toggled.connect(self.changerAffichageArrierePlan)
        affichage.addRow(self.tr("Arrière plan"), arrierePlanToggle)

        zoomSlider = QRealSliderSpinBox()
        zoomSlider.setSuffix("x")
        zoomSlider.setRange(0.01, 10.0)
        zoomSlider.setValue(1.0)
        zoomSlider.valueChanged.connect(self.changerZoom)
        tooltip = panelToolTip("Zoom", self.tr("Contrôle la magnification de l'affichage de la simulation."), zoomSlider, default=1.0)
        zoomSlider.setToolTip(tooltip)
        affichage.addRow("Zoom", zoomSlider)
        affichage.labelForField(zoomSlider).setToolTip(tooltip)

        self.__engine.simulationReset.connect(self.chargerParametres)
        self.setMinimumWidth(widget.sizeHint().width())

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

    def updateSettings(self, simulation_roule : bool) -> None:
        for param in self.__parametres:
            # Lit le metadata de tous les paramètres pour voir s'ils ont reset=True
            # C'est vraiment bizarre mais c'est plus modulaire que devoir les écrire 1 par 1
            # Source : https://stackoverflow.com/questions/58725075/python-dataclass-getting-metadata-from-attribute-name
            reset : bool = VolailleParams.__dataclass_fields__[param].metadata.get("reset", False)
            if reset: self.__parametres[param].setEnabled(not simulation_roule)

    def __ajouterSliderParametre(self, membre : str, nom : str, unite : str = "", description : str = "", decimales : int = 2, layout : QFormLayout | None = None) -> QRealSliderSpinBox:
        slider = QRealSliderSpinBox()
        slider.setDecimals(decimales)
        nom = self.tr(nom)
        if unite: slider.setSuffix(" "+unite)
        # On utilise getattr et le standard de nomenclature adopté pour avoir les valeurs drette là
        slider.setRange(getattr(self.__engine.parameters(), membre+"Min"),getattr(self.__engine.parameters(), membre+"Max"))
        slider.setValue(getattr(self.__engine.parameters(), membre))
        self.__avoirLayout(layout).addRow(nom, slider)
        if description:
            tooltip = panelToolTip(nom, self.tr(description), slider, default=getattr(self.__engine.parameters(), membre))
            slider.setToolTip(tooltip)
            self.__avoirLayout(layout).labelForField(slider).setToolTip(tooltip)
        slider.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = slider
        return slider
    
    def __ajouterIntSliderParametre(self, membre : str, nom : str, unite : str = "", description : str = "", layout : QFormLayout | None = None) -> QRealSliderSpinBox:
            slider = QSliderSpinBox()
            nom = self.tr(nom)
            if unite: slider.setSuffix(" "+unite)
            slider.setRange(getattr(self.__engine.parameters(), membre+"Min"),getattr(self.__engine.parameters(), membre+"Max"))
            slider.setValue(getattr(self.__engine.parameters(), membre))
            self.__avoirLayout(layout).addRow(nom, slider)
            if description:
                tooltip = panelToolTip(nom, self.tr(description), slider, default=getattr(self.__engine.parameters(), membre))
                slider.setToolTip(tooltip)
                self.__avoirLayout(layout).labelForField(slider).setToolTip(tooltip)
            slider.valueChanged.connect(self.__changerParametres)
            self.__parametres[membre] = slider
            return slider

    def __ajouterComboBoxSprites(self, nom : str, description : str = "", layout : QFormLayout | None = None) -> QComboBox:
        comboBox = QComboBox()
        comboBox.setMinimumWidth(250)
        nom = self.tr(nom)

        i : int = 0
        for item in QParams.avoirListeSprites():
            i += 1
            item = path.basename(item).partition(".")[0]
            comboBox.addItem(item)

            if item == "John":
                comboBox.setCurrentIndex(i)
                comboBox.setCurrentText(item)

        if description: comboBox.setToolTip(panelToolTip(nom, self.tr(description)))
        self.__avoirLayout(layout).addRow(nom, comboBox)
        comboBox.currentIndexChanged.connect(self.changerVolaille)

        return comboBox

    def __ajouterSpinBoxParametre(self, membre : str, nom : str, prefixe : str = "", unite : str = "", description : str = "", decimales : int = 2, layout : QFormLayout | None = None) -> QDoubleSpinBox:
        spinbox = QDoubleSpinBox(decimals=decimales)
        if prefixe: spinbox.setPrefix(prefixe + " ")
        if unite: spinbox.setSuffix(" "+unite)
        nom = self.tr(nom)
        spinbox.setRange(getattr(self.__engine.parameters(), membre+"Min"),getattr(self.__engine.parameters(), membre+"Max"))
        spinbox.setValue(getattr(self.__engine.parameters(), membre))
        spinbox.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.__avoirLayout(layout).addRow(nom, spinbox)
        if description:
            tooltip = panelToolTip(nom, self.tr(description), spinbox, default=getattr(self.__engine.parameters(), membre))
            spinbox.setToolTip(tooltip)
            self.__avoirLayout(layout).labelForField(spinbox).setToolTip(tooltip)
        spinbox.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = spinbox
        return spinbox

    def __ajouterDialParametre(self, membre : str, nom : str, unite : str = "", description : str = "", decimales : int = 2, wrap : bool = False, layout : QFormLayout | None = None) -> QRealDialSpinBox:
        dial = QRealDialSpinBox()
        if unite: dial.setSuffix(unite)
        nom = self.tr(nom)
        dial.setRange(getattr(self.__engine.parameters(), membre+"Min"),getattr(self.__engine.parameters(), membre+"Max"))
        dial.setValue(getattr(self.__engine.parameters(), membre))
        dial.setDecimals(decimales)
        dial.setWrapping(wrap)
        self.__avoirLayout(layout).addRow(nom, dial)
        if description:
            tooltip = panelToolTip(nom, self.tr(description), dial, default=getattr(self.__engine.parameters(), membre))
            dial.setToolTip(tooltip)
            self.__avoirLayout(layout).labelForField(dial).setToolTip(tooltip)
        dial.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = dial
        return dial

    def __ajouterParametreCustom(self, membre : str, custom : QCustomParamWidget, layout : QFormLayout | None = None) -> QCustomParamWidget:
        custom.setValue(getattr(self.__engine.parameters(), membre))
        custom.valueChanged.connect(self.__changerParametres)
        self.__parametres[membre] = custom
        self.__avoirLayout(layout).addRow(custom)
        return custom

    def __ajouterGroupe(self, nom : str) -> tuple[QGroupBox, QFormLayout]:
        group : QGroupBox = QGroupBox()
        group.setTitle(nom)
        layout = QFormLayout()
        group.setLayout(layout)
        self.__principalLayout.addRow(group)
        return (group, layout)

    def __ajouterSeparation(self, layout : QFormLayout | None = None) -> None:
        self.__avoirLayout(layout).addRow(QFrame(frameShape=QFrame.Shape.HLine, frameShadow=QFrame.Shadow.Raised))

    def __avoirLayout(self, layout : QFormLayout | None = None) -> QFormLayout:
        return (self.__principalLayout if layout is None else layout)
    
    @staticmethod
    def avoirListeSprites() -> list[str]:
        """Retourne la liste des sprites disponibles pour l'oiseau"""

        fichiersSprites : Path = Path("projects/p2/assets/sprites/oiseau")
        listeSprites : list[str] = []

        for fichier in fichiersSprites.iterdir():
            listeSprites.append(str(fichier))

        return listeSprites
