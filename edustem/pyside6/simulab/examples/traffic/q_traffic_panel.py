"""Le panneau de l'anneau de trafic : l'exemple du trafic, dans un onglet de Simulab.

`QTrafficPanel` enveloppe une simulation existante. Il importe la simulation
(`Traffic`), ses paramètres (`TrafficParameters`) et la vue (`QTrafficView`)
de cet exemple, sans les copier, et n'ajoute que ce que Simulab attend d'un
panneau : les réglages, quelques mesures, l'identité et les exportations.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), la vue de
base (`q_simulation_view`) et la base des panneaux (`q_simulation_panel`), de la couche widgets, puis la
simulation (`traffic`) et la vue (`q_traffic_view`) de l'exemple. Les
étiquettes des mesures viennent d'edustem (`q_measure_label`), les
infobulles de l'aide de Simulab (`panel_tool_tip`).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPen, QPixmap, QShowEvent
from PySide6.QtWidgets import QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from ....widgets.q_measure_label import QMeasureLabel
from ...core.q_simulation_engine import QSimulationEngine
from ...widgets.panel_tool_tip import panelToolTip
from ...widgets.q_simulation_panel import QSimulationPanel
from ...widgets.q_simulation_view import QSimulationView
from .q_traffic_view import QTrafficView
from .traffic import Traffic, TrafficParameters, TrafficState


class QTrafficPanel(QSimulationPanel[Traffic]):
    """Panneau qui fait rouler des voitures sur une route circulaire, où des bouchons naissent sans cause.

    Le panneau montre qu'une simulation déjà écrite s'enveloppe sans être
    copiée. La simulation, `Traffic`, et sa vue, `QTrafficView`, viennent de
    l'exemple du trafic d'edustem. Le panneau crée la simulation, avec ses
    paramètres par défaut (`TrafficParameters`), la passe à la base, puis
    branche la vue sur le moteur. Il n'y ajoute que ses réglages, ses
    mesures et ce que l'application lui demande.

    La disposition tient sur deux colonnes : à gauche, les réglages puis les
    mesures ; à droite, la vue, qui prend toute la place libre. Le panneau
    ne règle pas le moteur : il part de la configuration que propose
    `Traffic.engineConfig`, un tic de 60 Hz. Un pas de la simulation dure
    une seconde : à la vitesse ``×1``, le trafic suit la montre.

    .. rubric:: Les réglages

    Trois réglages montrent et changent trois des paramètres de
    `TrafficParameters`. Chaque boîte passe par
    ``engine().changeParameters(...)``, puis émet `parameterChanged`. Le
    moteur décide lui-même de la réinitialisation, selon la métadonnée
    ``reset`` du champ changé.

    .. list-table::
       :header-rows: 1

       * - Réglage
         - Champ de `TrafficParameters`
         - Changement
         - Effet
       * - Nombre de voitures
         - ``count``
         - réinitialise (champ ``reset``)
         - recrée l'état : les voitures repartent arrêtées et régulièrement
           espacées
       * - Vitesse maximale
         - ``maxSpeed``
         - en direct
         - s'applique au pas suivant
       * - Probabilité de ralentir
         - ``slowdown``
         - en direct
         - s'applique au pas suivant

    Chaque boîte a la plage du domaine de son champ. Le nombre de voitures
    va de ``0`` à ``roadLength`` : `showParameters` règle sa borne sur la
    longueur de l'anneau. La longueur de l'anneau (``roadLength``) et la
    graine (``seed``) n'ont pas de réglage : seul un fichier d'expérience
    les change.

    Chaque infobulle vient de `panelToolTip`. Celle d'une boîte dit ses
    bornes, lues de la boîte, et son défaut, celui de `TrafficParameters`.
    Celle du nombre de voitures est récrite à chaque changement de sa
    borne ; elle ne dit son défaut que s'il tient sur l'anneau.

    `showParameters` montre les paramètres du moteur dans les boîtes, leurs
    signaux bloqués : une valeur montrée ne repart pas au moteur. La base
    l'appelle à chaque changement des paramètres, par un fichier ou par
    *Restore defaults* ; le constructeur l'appelle en dernier.

    `updateSettings` suit la règle de la base. En marche, le
    nombre de voitures est grisé : le changer arrêterait la course. En
    erreur, les trois réglages sont grisés.

    .. rubric:: Les mesures

    Le panneau affiche le nombre de voitures, leur vitesse moyenne en
    kilomètres par heure (`TrafficState.meanSpeed`) et le nombre de
    voitures arrêtées (`TrafficState.stoppedCount`). Ces mesures se
    calculent dans le fil de l'interface, à partir de l'état figé du
    dernier instantané (`QSimulationEngine.lastSnapshot`). Un minuteur les
    lit toutes les `MeasurePeriod` millisecondes (``200``), pendant que le
    panneau est visible.

    Ce sont les cadences de `QSimulationPanel` : la vue suit chaque
    instantané, les mesures suivent le minuteur. Un texte changé coûte un
    redessin, et l'œil ne lit pas un nombre qui change plus vite. Chaque
    étiquette est un `QMeasureLabel`, de taille fixe, réglée sur le plus
    long texte attendu : un nouveau texte ne redessine que l'étiquette,
    sans nouvelle mise en page de l'onglet. Le gabarit des deux comptes de
    voitures suit la longueur de l'anneau.

    .. rubric:: Les exportations

    `exportStateTable` rend une table à quatre champs, une ligne par
    voiture : son rang, sa case, sa vitesse et le nombre de cases libres
    devant elle. `exportImages` rend la vue, sous la clé ``view``, à
    `ImageSize`. Le fichier de l'expérience porte les cinq paramètres de
    `TrafficParameters`, que la base exporte et importe. Le panneau n'a pas
    d'option d'affichage.

    See Also:
        `QSimulationPanel`, `Traffic`, `TrafficParameters`, `QTrafficView`,
        `QTrafficWindow`.
    """

    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille de l'image exportée de la vue, en pixels, la même sur tout écran."""
    MeasurePeriod: Final[int] = 200
    """La période de lecture des mesures, en millisecondes (5 Hz)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent.
        """
        # The panel keeps no reference to the simulation: the engine owns it from here on.
        super().__init__(Traffic(), parent)

        # -- 1. The view of the example, fed by the engine ----------------------------------------
        self.__view: QTrafficView = QTrafficView()

        # -- 2. The settings: the range of each box is the domain of its field --------------------
        # No value here: showParameters() gives them, at the end of the constructor.
        # keyboardTracking off: typing "120" applies 120 once, not 1, 12 and 120.
        # The tool tip of a box reads its range: it is written after setRange(). The range of the car count
        # follows the road: showParameters() writes its tool tip.
        defaults = TrafficParameters()
        self.__carCountBox: QSpinBox = QSpinBox()
        self.__carCountBox.setObjectName("carCountBox")
        self.__carCountBox.setKeyboardTracking(False)

        self.__maxSpeedBox: QSpinBox = QSpinBox()
        self.__maxSpeedBox.setObjectName("maxSpeedBox")
        self.__maxSpeedBox.setRange(1, TrafficParameters.SpeedLimit)
        self.__maxSpeedBox.setSuffix(self.tr(" cells/s"))
        self.__maxSpeedBox.setKeyboardTracking(False)
        self.__maxSpeedBox.setToolTip(panelToolTip(
            self.tr("Maximum speed"), self.tr("Speed that no car exceeds."), self.__maxSpeedBox,
            default=defaults.maxSpeed, detail=self.tr("One cell per second is 27 km/h. Applies at the next step, "
                                                      "without restarting the simulation.")))

        self.__slowdownBox: QDoubleSpinBox = QDoubleSpinBox()
        self.__slowdownBox.setObjectName("slowdownBox")
        self.__slowdownBox.setRange(0.0, 1.0)
        self.__slowdownBox.setDecimals(2)
        self.__slowdownBox.setSingleStep(0.05)
        self.__slowdownBox.setKeyboardTracking(False)
        self.__slowdownBox.setToolTip(panelToolTip(
            self.tr("Slowdown probability"),
            self.tr("Probability that a moving car slows down at a step, for no reason: the source of the jams."),
            self.__slowdownBox, default=defaults.slowdown,
            detail=self.tr("Applies at the next step, without restarting the simulation.")))

        # -- 3. The measures, of a fixed size, read on a timer -------------------------------------
        # Each label takes the size of its template, the longest text expected: a new text repaints the label
        # alone, without a new layout of the tab. showParameters() fits the templates of the counts of cars to
        # the length of the ring.
        topSpeed = TrafficParameters.SpeedLimit * Traffic.CellLength * 3.6   # km/h
        self.__carsLabel: QMeasureLabel = QMeasureLabel()
        self.__carsLabel.setObjectName("carsLabel")
        self.__meanSpeedLabel: QMeasureLabel = QMeasureLabel(self.tr("{0:.0f} km/h").format(topSpeed))
        self.__meanSpeedLabel.setObjectName("meanSpeedLabel")
        self.__stoppedLabel: QMeasureLabel = QMeasureLabel()
        self.__stoppedLabel.setObjectName("stoppedLabel")
        for label in (self.__carsLabel, self.__meanSpeedLabel, self.__stoppedLabel):
            # On the left, as the other values of the form, rather than on the right of the template.
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # The timer reads the measures at a rate the eye can follow: a text changed at every snapshot would cost
        # a repaint each time, for a number nobody has the time to read. showEvent() starts it.
        self.__measureTimer: QTimer = QTimer(self)
        self.__measureTimer.setInterval(self.MeasurePeriod)
        self.__measureTimer.timeout.connect(self.__showMeasures)

        # -- 4. The layout: settings and measures on the left, the view on the right -------------
        settingsBox = QGroupBox(self.tr("Settings"))
        # A member: showParameters() writes the tool tip of the car count on the label of its row too.
        self.__settingsForm: QFormLayout = QFormLayout(settingsBox)
        self.__settingsForm.addRow(self.tr("Cars:"), self.__carCountBox)
        self.__settingsForm.addRow(self.tr("Maximum speed:"), self.__maxSpeedBox)
        self.__settingsForm.addRow(self.tr("Slowdown probability:"), self.__slowdownBox)

        measuresBox = QGroupBox(self.tr("Measures"))
        measuresForm = QFormLayout(measuresBox)
        measuresForm.addRow(self.tr("Cars:"), self.__carsLabel)
        measuresForm.addRow(self.tr("Mean speed:"), self.__meanSpeedLabel)
        measuresForm.addRow(self.tr("Stopped:"), self.__stoppedLabel)
        # The count of cars needs no tooltip: its label says it all.
        self.__meanSpeedLabel.setToolTip(panelToolTip(
            self.tr("Mean speed"), self.tr("Mean speed of the cars in the last snapshot, stopped cars included.")))
        self.__stoppedLabel.setToolTip(panelToolTip(
            self.tr("Stopped"),
            self.tr("Number of cars at a standstill in the last snapshot: the cars caught in a jam.")))
        for form, field in ((self.__settingsForm, self.__maxSpeedBox), (self.__settingsForm, self.__slowdownBox),
                            (measuresForm, self.__meanSpeedLabel), (measuresForm, self.__stoppedLabel)):
            form.labelForField(field).setToolTip(field.toolTip())
        # The view holds a data plot, the space-time diagram: its tooltip says how to read it.
        self.__view.setToolTip(panelToolTip(
            self.tr("Ring road and space-time diagram"),
            self.tr("The ring road on the left, its space-time diagram on the right."),
            # One paragraph per line of the detail.
            detail=self.tr("Ring road: each car is a disc on its cell.\n"
                           "Space-time diagram: one column per cell, one row per step, time going down.\n"
                           "The colour gives the speed, from red (stopped) to green (maximum speed). A jam is a "
                           "red band, which moves back against the traffic.")))

        sideColumn = QVBoxLayout()
        sideColumn.addWidget(settingsBox)
        sideColumn.addWidget(measuresBox)
        sideColumn.addStretch(1)
        layout = QHBoxLayout(self)
        layout.addLayout(sideColumn)
        layout.addWidget(self.__view, 1)  # stretch 1: the view takes all the free space

        # -- 5. The connections: the view follows each snapshot, the measures follow the timer -------
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.__carCountBox.valueChanged.connect(self.__applyCarCount)
        self.__maxSpeedBox.valueChanged.connect(self.__applyMaxSpeed)
        self.__slowdownBox.valueChanged.connect(self.__applySlowdown)
        self.__icon: QIcon | None = None

        # -- 6. Last: the boxes show the parameters of the simulation -------------------------------
        self.showParameters(self.engine().parameters())

    # ====== API identité ======

    @override
    def shortTitle(self) -> str:
        return self.tr("Traffic")

    @override
    def longTitle(self) -> str:
        return self.tr("Traffic on a ring road (Nagel-Schreckenberg model)")

    @override
    def summary(self) -> str:
        return self.tr("Watch traffic jams appear on a ring road, with no outside cause.")

    @override
    def description(self) -> str:
        """La description du panneau, lue du fichier ``description.md`` placé à côté du module."""
        return Path(__file__).with_name("description.md").read_text(encoding="utf-8")

    @override
    def icon(self) -> QIcon | None:
        """Une icône dessinée : la route en anneau et trois voitures, colorées selon leur vitesse."""
        if self.__icon is None:
            self.__icon = _trafficIcon()
        return self.__icon

    # ====== API moteur ======

    @override
    def view(self) -> QSimulationView[Any] | None:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        # The rule of the base: resetting settings only when stopped, live settings unless in error.
        stopped = runState is QSimulationEngine.RunState.Stopped
        failed = runState is QSimulationEngine.RunState.Error
        self.__carCountBox.setEnabled(stopped)
        self.__maxSpeedBox.setEnabled(not failed)
        self.__slowdownBox.setEnabled(not failed)

    # ====== API exportations ======

    @override
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        """La table de l'état de la route, une ligne par voiture, dans l'ordre de la file.

        Les champs : ``car``, le rang de la voiture ; ``position``, sa case ;
        ``speed``, sa vitesse en cases par pas ; ``gap``, le nombre de cases
        libres devant elle. Sans voiture, les champs sont vides.

        Args:
            state: L'état figé du dernier instantané, un `TrafficState`.

        Returns:
            Les quatre champs, des tableaux d'entiers de même longueur.
        """
        # The same gaps as Traffic.step: car i + 1 is in front of car i, and the modulo closes the ring.
        positions = state.positions
        gaps = (np.roll(positions, -1) - positions - 1) % state.roadLength
        return {"car": np.arange(state.count), "position": positions, "speed": state.speeds, "gap": gaps}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return None   # no plot

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        # renderImage, not grab: in a tab never visited, the view has never been laid out.
        return {"view": self.__view.renderImage(self.ImageSize)}

    # ====== API paramètres ======

    @override
    @Slot(object)
    def showParameters(self, parameters: TrafficParameters) -> None:
        """Montre *parameters* dans les trois boîtes, leurs signaux bloqués.

        La borne du nombre de voitures, son infobulle et le gabarit des
        comptes de voitures suivent la longueur de l'anneau.

        Args:
            parameters: Les paramètres du moteur, `QSimulationEngine.parameters`.
        """
        # Blocked: a value shown must not go back to the engine.
        boxes = (self.__carCountBox, self.__maxSpeedBox, self.__slowdownBox)
        for box in boxes:
            box.blockSignals(True)
        self.__carCountBox.setRange(0, parameters.roadLength)
        self.__showCarCountToolTip()
        self.__carCountBox.setValue(parameters.count)
        self.__maxSpeedBox.setValue(parameters.maxSpeed)
        self.__slowdownBox.setValue(parameters.slowdown)
        for box in boxes:
            box.blockSignals(False)
        # The longest count of cars: a full ring.
        for label in (self.__carsLabel, self.__stoppedLabel):
            label.setTemplate(str(parameters.roadLength))

    # ====== events ======

    @override
    def showEvent(self, event: QShowEvent) -> None:
        # The timer runs only while the panel is visible: in a hidden tab, it costs nothing.
        super().showEvent(event)
        self.__measureTimer.start()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        self.__measureTimer.stop()
        super().hideEvent(event)

    # ====== private ======

    @Slot(int)
    def __applyCarCount(self, count: int) -> None:
        # count carries the metadata reset: the engine restarts the simulation itself, clock included.
        self.__change(self.tr("Cars"), str(count), count=count)

    @Slot(int)
    def __applyMaxSpeed(self, speed: int) -> None:
        kilometresPerHour = speed * Traffic.CellLength * 3.6
        self.__change(self.tr("Maximum speed"), self.tr("{0} cells/s ({1:.0f} km/h)").format(speed, kilometresPerHour),
                      maxSpeed=speed)

    @Slot(float)
    def __applySlowdown(self, probability: float) -> None:
        self.__change(self.tr("Slowdown probability"), f"{probability:.2f}", slowdown=probability)

    def __showCarCountToolTip(self) -> None:
        # Written again at each change of the range, which the tool tip shows. The default count of cars fits
        # a road at least as long as the default one: on a shorter road, the tool tip gives no default.
        defaultCount: int | None = TrafficParameters().count
        if defaultCount > self.__carCountBox.maximum():
            defaultCount = None
        toolTip = panelToolTip(
            self.tr("Cars"), self.tr("Number of cars on the ring road, placed again evenly spaced and stopped."),
            self.__carCountBox, default=defaultCount, detail=self.tr("Changing it restarts the simulation."))
        self.__carCountBox.setToolTip(toolTip)
        self.__settingsForm.labelForField(self.__carCountBox).setToolTip(toolTip)

    def __change(self, label: str, value: str, **changes: object) -> None:
        # The boxes stay within the domain of their fields: the except is a safeguard, never reached by hand.
        try:
            self.engine().changeParameters(**changes)
        except ValueError as error:
            # Back to the parameters the engine keeps, and the reason in the status bar.
            self.showParameters(self.engine().parameters())
            self.messageRequested.emit(str(error))
            return
        self.parameterChanged.emit(label, value)

    @Slot()
    def __showMeasures(self) -> None:
        # The measures come from the frozen state of the last snapshot, in the GUI thread: the simulation is never
        # read. Stopped, the timer still reads it, after a step or a reset; a text equal to the shown one changes
        # nothing.
        snapshot = self.engine().lastSnapshot()
        if snapshot is None:
            return
        state = snapshot.state
        if not isinstance(state, TrafficState):
            return
        self.__carsLabel.setText(str(state.count))
        self.__meanSpeedLabel.setText(self.tr("{0:.0f} km/h").format(state.meanSpeed() * 3.6))
        self.__stoppedLabel.setText(str(state.stoppedCount()))


def _trafficIcon() -> QIcon:
    """L'icône du panneau : la route en anneau et trois voitures, du rouge (à l'arrêt) au vert, à 16, 32 et 64 pixels."""
    icon = QIcon()
    for size in (16, 32, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        # Drawn in a 16 x 16 frame, scaled to the size.
        with QPainter(pixmap) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(size / 16.0, size / 16.0)
            centre, radius = QPointF(8.0, 8.0), 5.6
            painter.setPen(QPen(QColor("#8a96a3"), 1.4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(centre, radius, radius)
            painter.setPen(Qt.PenStyle.NoPen)
            # Three cars on the ring, coloured by speed as in the view: stopped, slow, fast.
            colors = QTrafficView.SpeedColors
            for degrees, color in ((200.0, colors[0]), (250.0, colors[2]), (40.0, colors[-1])):
                angle = math.radians(degrees)
                car = QPointF(centre.x() + radius * math.cos(angle), centre.y() - radius * math.sin(angle))
                painter.setBrush(color)
                painter.drawEllipse(car, 2.1, 2.1)
        icon.addPixmap(pixmap)
    return icon
