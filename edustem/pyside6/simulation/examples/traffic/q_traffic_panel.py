"""Le panneau de l'anneau de trafic : l'exemple du trafic, dans un onglet de Simulab.

`QTrafficPanel` enveloppe une simulation existante. Il importe la simulation
(`Traffic`) et la vue (`QTrafficView`) de cet exemple, sans les copier, et
n'ajoute que ce que Simulab attend d'un panneau : les réglages, quelques
mesures, l'identité et les exportations.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), l'instantané
(`core/simulation_contract.py`), la vue de base (`q_simulation_view`) et la
base des panneaux (`q_simulation_panel`), de la couche widgets, puis la
simulation (`traffic`) et la vue (`q_traffic_view`) de l'exemple.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt, Slot
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout,
                               QWidget)

from ...core.q_simulation_engine import QSimulationEngine, periodForRate
from ...core.simulation_contract import Snapshot
from ...widgets.q_simulation_panel import QSimulationPanel
from ...widgets.q_simulation_view import QSimulationView
from .q_traffic_view import QTrafficView
from .traffic import Traffic, TrafficState


class QTrafficPanel(QSimulationPanel[Traffic]):
    """Panneau qui fait rouler des voitures sur une route circulaire, où des bouchons naissent sans cause.

    Le panneau montre qu'une simulation déjà écrite s'enveloppe sans être
    copiée. La simulation, `Traffic`, et sa vue, `QTrafficView`, viennent de
    l'exemple du trafic d'edustem. Le panneau crée la simulation, la passe à
    la base, puis branche la vue sur le moteur. Il n'y ajoute que ses
    réglages, ses mesures et ce que l'application lui demande.

    La disposition tient sur deux colonnes : à gauche, les réglages puis les
    mesures ; à droite, la vue, qui prend toute la place libre. Le tic du
    moteur suit `TickRate` (``60`` tics par seconde). Un pas de la
    simulation dure une seconde : à la vitesse ``×1``, le trafic suit la
    montre.

    .. rubric:: Les réglages

    Les trois réglages de la fenêtre de l'exemple, `QTrafficWindow`, passent
    par ``engine().modify(...)``. Chaque modification capture la valeur de
    la boîte, jamais la boîte. Les boîtes bornent déjà la valeur : aucune
    exception ne peut donc naître dans le fil du moteur.

    .. list-table::
       :header-rows: 1

       * - Réglage
         - Clé de `exportParameters`
         - Modification
         - Effet
       * - Nombre de voitures
         - ``count``
         - réinitialise (*reset* vrai)
         - recrée l'état : les voitures repartent arrêtées et régulièrement
           espacées
       * - Vitesse maximale
         - ``max_speed``
         - en direct
         - s'applique au pas suivant
       * - Probabilité de ralentir
         - ``slowdown``
         - en direct
         - s'applique au pas suivant

    `updateSettings` suit la règle de la base. En marche, le
    nombre de voitures est grisé : le changer arrêterait la course. En
    erreur, les trois réglages sont grisés. La longueur de la route,
    `RoadLength`, est fixe, comme dans l'exemple : la simulation n'offre
    aucun moyen de la changer.

    .. rubric:: Les mesures

    À chaque instantané, le panneau affiche le nombre de voitures, leur
    vitesse moyenne en kilomètres par heure (`TrafficState.mean_speed`) et
    le nombre de voitures arrêtées (`TrafficState.stopped_count`). Ces
    mesures se calculent dans le fil de l'interface, à partir de l'état
    figé.

    .. rubric:: Les exportations

    `exportStateTable` rend une table à quatre champs, une ligne par
    voiture : son rang, sa case, sa vitesse et le nombre de cases libres
    devant elle. `exportImages` rend la vue, sous la clé ``view``, à
    `ImageSize`. `exportParameters` rend les trois réglages, que
    `importParameters` accepte en tout ou en partie.

    See Also:
        `QSimulationPanel`, `Traffic`, `QTrafficView`, `QTrafficWindow`.
    """

    InitialCarCount: Final[int] = 80
    """Le nombre de voitures au départ."""
    RoadLength: Final[int] = 400
    """Le nombre de cases de l'anneau, fixe."""
    InitialMaxSpeed: Final[int] = 5
    """La vitesse maximale au départ, en cases par pas."""
    InitialSlowdown: Final[float] = 0.25
    """La probabilité de ralentir au départ."""
    TickRate: Final[float] = 60.0
    """Le nombre de tics du moteur par seconde."""
    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille de l'image exportée de la vue, en pixels, la même sur tout écran."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent.
        """
        # The panel keeps no reference to the simulation: the engine owns it from here on.
        super().__init__(Traffic(QTrafficPanel.InitialCarCount, QTrafficPanel.RoadLength,
                                 QTrafficPanel.InitialMaxSpeed, QTrafficPanel.InitialSlowdown), parent)

        # -- 1. The view of the example, fed by the engine ----------------------------------------
        self.__view: QTrafficView = QTrafficView()

        # -- 2. The settings: the starting values are set before the connections -----------------
        # keyboardTracking off: typing "120" applies 120 once, not 1, 12 and 120.
        self.__carCountBox: QSpinBox = QSpinBox()
        self.__carCountBox.setObjectName("carCountBox")
        self.__carCountBox.setRange(0, self.RoadLength)
        self.__carCountBox.setValue(self.InitialCarCount)
        self.__carCountBox.setKeyboardTracking(False)
        self.__carCountBox.setToolTip(self.tr("Number of cars on the ring road, placed again at random. "
                                              "Changing it restarts the simulation."))

        self.__maxSpeedBox: QSpinBox = QSpinBox()
        self.__maxSpeedBox.setObjectName("maxSpeedBox")
        self.__maxSpeedBox.setRange(1, Traffic.SPEED_LIMIT)
        self.__maxSpeedBox.setValue(self.InitialMaxSpeed)
        self.__maxSpeedBox.setSuffix(self.tr(" cells/s"))
        self.__maxSpeedBox.setKeyboardTracking(False)
        self.__maxSpeedBox.setToolTip(self.tr("Speed that no car exceeds. One cell per second is 27 km/h. "
                                              "Applies at the next step, without restarting the simulation."))

        self.__slowdownBox: QDoubleSpinBox = QDoubleSpinBox()
        self.__slowdownBox.setObjectName("slowdownBox")
        self.__slowdownBox.setRange(0.0, 1.0)
        self.__slowdownBox.setDecimals(2)
        self.__slowdownBox.setSingleStep(0.05)
        self.__slowdownBox.setValue(self.InitialSlowdown)
        self.__slowdownBox.setKeyboardTracking(False)
        self.__slowdownBox.setToolTip(self.tr("Probability that a moving car slows down at a step, for no "
                                              "reason: the source of the jams. Applies at the next step, without "
                                              "restarting the simulation."))

        # -- 3. The measures, read from each snapshot ----------------------------------------------
        self.__carsLabel: QLabel = QLabel()
        self.__carsLabel.setObjectName("carsLabel")
        self.__meanSpeedLabel: QLabel = QLabel()
        self.__meanSpeedLabel.setObjectName("meanSpeedLabel")
        self.__stoppedLabel: QLabel = QLabel()
        self.__stoppedLabel.setObjectName("stoppedLabel")

        # -- 4. The layout: settings and measures on the left, the view on the right -------------
        settingsBox = QGroupBox(self.tr("Settings"))
        settingsForm = QFormLayout(settingsBox)
        settingsForm.addRow(self.tr("Cars:"), self.__carCountBox)
        settingsForm.addRow(self.tr("Maximum speed:"), self.__maxSpeedBox)
        settingsForm.addRow(self.tr("Slowdown probability:"), self.__slowdownBox)

        measuresBox = QGroupBox(self.tr("Measures"))
        measuresForm = QFormLayout(measuresBox)
        measuresForm.addRow(self.tr("Cars:"), self.__carsLabel)
        measuresForm.addRow(self.tr("Mean speed:"), self.__meanSpeedLabel)
        measuresForm.addRow(self.tr("Stopped:"), self.__stoppedLabel)
        # The count of cars needs no tooltip: its label says it all.
        self.__meanSpeedLabel.setToolTip(self.tr("Mean speed of the cars in the last snapshot, stopped cars "
                                                 "included."))
        self.__stoppedLabel.setToolTip(self.tr("Number of cars at a standstill in the last snapshot: the cars "
                                               "caught in a jam."))
        for form, field in ((settingsForm, self.__carCountBox), (settingsForm, self.__maxSpeedBox),
                            (settingsForm, self.__slowdownBox), (measuresForm, self.__meanSpeedLabel),
                            (measuresForm, self.__stoppedLabel)):
            form.labelForField(field).setToolTip(field.toolTip())
        # The view holds a data plot, the space-time diagram: its tooltip says how to read it.
        self.__view.setToolTip(self.tr("Left, the ring road: each car is a disc on its cell. Right, the "
                                       "space-time diagram: one column per cell, one row per step, time going "
                                       "down. The colour gives the speed, from red (stopped) to green (maximum "
                                       "speed). A jam is a red band, which moves back against the traffic."))

        sideColumn = QVBoxLayout()
        sideColumn.addWidget(settingsBox)
        sideColumn.addWidget(measuresBox)
        sideColumn.addStretch(1)
        layout = QHBoxLayout(self)
        layout.addLayout(sideColumn)
        layout.addWidget(self.__view, 1)  # stretch 1: the view takes all the free space

        # -- 5. The connections ---------------------------------------------------------------------
        engine = self.engine()
        engine.snapshotReady.connect(self.__view.showSnapshot)
        engine.snapshotReady.connect(self.__showMeasures)
        self.__carCountBox.valueChanged.connect(self.__applyCarCount)
        self.__maxSpeedBox.valueChanged.connect(self.__applyMaxSpeed)
        self.__slowdownBox.valueChanged.connect(self.__applySlowdown)

        # -- 6. The rhythm of the engine: a paced tick, so that one step lasts one second at ×1 ----
        engine.setTickPeriod(periodForRate(self.TickRate))
        self.__icon: QIcon | None = None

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

    # ====== API exportations et importations ======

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
        gaps = (np.roll(positions, -1) - positions - 1) % state.road_length
        return {"car": np.arange(state.count), "position": positions, "speed": state.speeds, "gap": gaps}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return None   # no plot

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        # renderImage, not grab: in a tab never visited, the view has never been laid out.
        return {"view": self.__view.renderImage(self.ImageSize)}

    @override
    def exportParameters(self) -> dict[str, object] | None:
        """Les trois réglages : ``count``, ``max_speed`` et ``slowdown``, nommés comme les arguments de `Traffic`."""
        return {"count": self.__carCountBox.value(), "max_speed": self.__maxSpeedBox.value(),
                "slowdown": self.__slowdownBox.value()}

    @override
    def importParameters(self, values: dict[str, object]) -> None:
        """Applique des réglages, tels que les rend `exportParameters`, en tout ou en partie.

        Toutes les valeurs sont vérifiées avant qu'aucune ne s'applique : des
        paramètres invalides ne changent rien. Chaque valeur passe ensuite par
        sa boîte, comme un changement fait à la main. Une valeur égale à la
        valeur courante ne change rien et n'émet rien. La probabilité de
        ralentir est arrondie au centième.

        Args:
            values: Les réglages à appliquer, lus d'un fichier JSON.

        Raises:
            ValueError: Une clé est inconnue, ou une valeur n'est pas un
                nombre de son intervalle : ``count`` entier de ``0`` à
                `RoadLength`, ``max_speed`` entier de ``1`` à
                `Traffic.SPEED_LIMIT`, ``slowdown`` de ``0`` à ``1``.
        """
        if not isinstance(values, dict):
            raise ValueError(f"parameters must be a dict, got {type(values).__name__}")
        checked: dict[str, int | float] = {}
        for key, value in values.items():
            if key == "count":
                checked[key] = _checkedInteger(key, value, 0, self.RoadLength)
            elif key == "max_speed":
                checked[key] = _checkedInteger(key, value, 1, Traffic.SPEED_LIMIT)
            elif key == "slowdown":
                checked[key] = _checkedProbability(key, value)
            else:
                raise ValueError(f"unknown parameter {key!r}: expected 'count', 'max_speed' or 'slowdown'")
        # setValue() emits valueChanged, so each value goes through the engine as a change made by hand.
        if "count" in checked:
            self.__carCountBox.setValue(int(checked["count"]))
        if "max_speed" in checked:
            self.__maxSpeedBox.setValue(int(checked["max_speed"]))
        if "slowdown" in checked:
            self.__slowdownBox.setValue(float(checked["slowdown"]))

    # ====== private ======

    @Slot(int)
    def __applyCarCount(self, count: int) -> None:
        # reset=True: the state is recreated, so the engine clock starts over with it.
        self.engine().modify(lambda traffic: traffic.set_count(count), reset=True)
        self.parameterChanged.emit(self.tr("Cars"), str(count))

    @Slot(int)
    def __applyMaxSpeed(self, speed: int) -> None:
        self.engine().modify(lambda traffic: traffic.set_max_speed(speed))
        kilometresPerHour = speed * Traffic.CELL_LENGTH * 3.6
        self.parameterChanged.emit(self.tr("Maximum speed"),
                                   self.tr("{0} cells/s ({1:.0f} km/h)").format(speed, kilometresPerHour))

    @Slot(float)
    def __applySlowdown(self, probability: float) -> None:
        self.engine().modify(lambda traffic: traffic.set_slowdown(probability))
        self.parameterChanged.emit(self.tr("Slowdown probability"), f"{probability:.2f}")

    @Slot(Snapshot)
    def __showMeasures(self, snapshot: Snapshot[Any]) -> None:
        # The measures come from the frozen state, in the GUI thread: the simulation is never read.
        state = snapshot.state
        if not isinstance(state, TrafficState):
            return
        self.__carsLabel.setText(str(state.count))
        self.__meanSpeedLabel.setText(self.tr("{0:.0f} km/h").format(state.mean_speed() * 3.6))
        self.__stoppedLabel.setText(str(state.stopped_count()))


def _checkedInteger(key: str, value: object, low: int, high: int) -> int:
    """La valeur *value* du paramètre *key*, si c'est un entier de *low* à *high* ; sinon `ValueError`."""
    # bool is a subclass of int: true and false are refused, as in JSON.
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"parameter {key!r} must be an integer from {low} to {high}, got {value!r}")
    return value


def _checkedProbability(key: str, value: object) -> float:
    """La valeur *value* du paramètre *key*, si c'est un nombre de 0 à 1 ; sinon `ValueError`."""
    # Written this way, the test also refuses NaN, for which every comparison is false.
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0.0 <= value <= 1.0:
        raise ValueError(f"parameter {key!r} must be a number from 0 to 1, got {value!r}")
    return float(value)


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
