"""Le panneau de Simulab qui fait rebondir des balles : l'exemple des balles, dans un onglet.

`QBouncingBallsPanel` enveloppe une simulation qui existe déjà : celle de
cet exemple. Il en importe la simulation, `BouncingBalls`, et la vue,
`QBouncingBallsView`, sans rien copier. Il reprend aussi les réglages de la fenêtre de l'exemple,
`QBouncingBallsWindow` : le nombre de balles de départ et son maximum. Le
texte de ``description.md``, à côté de ce module, sert de description.

Dépendances locales : le moteur de simulation (``simulab/core``), la vue
de base (``q_simulation_view``) et la base des panneaux
(``q_simulation_panel``), de la couche widgets, puis la simulation
(``bouncing_balls``), la vue (``q_bouncing_balls_view``) et la fenêtre
(``q_bouncing_balls_window``) de l'exemple. Les étiquettes des mesures
viennent d'edustem (``q_measure_label``), les infobulles de l'aide de
Simulab (``panel_tool_tip``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPen, QPixmap, QShowEvent
from PySide6.QtWidgets import QFormLayout, QGroupBox, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from ....widgets.q_measure_label import QMeasureLabel
from ...core import QSimulationEngine
from ...widgets.panel_tool_tip import panelToolTip
from ...widgets.q_simulation_panel import QSimulationPanel
from ...widgets.q_simulation_view import QSimulationView
from .bouncing_balls import BouncingBalls, BouncingBallsParameters, BouncingBallsState
from .q_bouncing_balls_view import QBouncingBallsView
from .q_bouncing_balls_window import QBouncingBallsWindow


class QBouncingBallsPanel(QSimulationPanel[BouncingBalls]):
    """Panneau qui fait tomber et rebondir des balles dans une boîte, sans perte d'énergie.

    Le panneau reprend tel quel l'exemple du moteur d'edustem : la
    simulation `BouncingBalls` et la vue `QBouncingBallsView` viennent de
    l'exemple, sans copie. Il n'ajoute que ce que Simulab attend d'un
    panneau : les textes d'identité, un réglage, des mesures et les
    exportations. La vue occupe la gauche ; à droite, le réglage puis les
    mesures, chacun dans son groupe.

    La simulation part avec `QBouncingBallsWindow.InitialBallCount` balles
    (``200``), comme dans la fenêtre de l'exemple ; ses autres paramètres
    gardent les défauts de `BouncingBallsParameters`. Le panneau ne règle
    pas le moteur : il part de la configuration que propose
    `BouncingBalls.engineConfig`, un tic de 125 Hz. La simulation avance
    alors en temps réel.

    .. rubric:: Le réglage

    Le panneau n'offre qu'un réglage, le nombre de balles, le champ
    ``count`` de `BouncingBallsParameters`, entre ``0`` et
    `BouncingBallsParameters.MaxCount` (``5000``). Il passe par
    ``engine().changeParameters(count=...)``, puis émet `parameterChanged`.
    Le champ porte la métadonnée ``reset`` : le moteur recrée l'état initial
    et réinitialise la simulation. Le pas de temps, la graine du tirage et
    la taille de la boîte n'ont pas de réglage : seul un fichier
    d'expérience les change. La pesanteur est une constante de la
    simulation.

    `showParameters` montre le nombre de balles du moteur dans sa boîte, ses
    signaux bloqués : une valeur montrée ne repart pas au moteur. La base
    l'appelle à chaque changement des paramètres, par un fichier ou par
    *Restore defaults* ; le constructeur l'appelle en dernier.

    `updateSettings` suit la règle de `QSimulationPanel` : le
    nombre de balles n'est actif qu'à l'arrêt, `QSimulationEngine.RunState.Stopped`.
    En marche, un changement perdrait la course en cours ; en erreur, seule
    une réinitialisation en sort. La boîte de saisie n'applique une valeur tapée
    qu'à la touche Entrée ou à la perte du focus : chaque chiffre tapé ne
    réinitialise pas la simulation.

    Chaque infobulle vient de `panelToolTip`. Celle du nombre de balles dit
    ses bornes, lues de la boîte, et son défaut,
    `QBouncingBallsWindow.InitialBallCount`, celui que rétablit *Restore
    defaults*.

    .. rubric:: Les mesures

    Le groupe des mesures reprend la barre d'état de la fenêtre de
    l'exemple. Le nombre de balles et l'énergie mécanique totale
    (`BouncingBallsState.mechanicalEnergy`) se lisent dans le dernier
    instantané (`QSimulationEngine.lastSnapshot`), sur un minuteur, toutes
    les `MeasurePeriod` millisecondes (``200``). Le minuteur ne tourne que
    pendant que le panneau est visible. L'échelle du dessin, en pixels par
    mètre, vient de `QBouncingBallsView.pixelsPerMetreChanged`.

    Ce sont les cadences de `QSimulationPanel` : la vue suit chaque
    instantané, les mesures suivent le minuteur. Un texte changé coûte un
    redessin, et l'œil ne lit pas un nombre qui change plus vite. Chaque
    étiquette est un `QMeasureLabel`, de taille fixe, réglée sur le plus
    long texte attendu : un nouveau texte ne redessine que l'étiquette,
    sans nouvelle mise en page de l'onglet.

    .. rubric:: Les exportations

    `exportStateTable` rend une table à quatre champs, une ligne par balle :
    sa position ``x``, ``y`` et sa vitesse ``vx``, ``vy``. `exportImages`
    rend la vue, sous la clé ``view``, à `ImageSize`. Le fichier de
    l'expérience porte les quatre paramètres de `BouncingBallsParameters`,
    que la base exporte et importe. Le panneau n'a pas d'option
    d'affichage.

    See Also:
        `QSimulationPanel`, `BouncingBalls`, `BouncingBallsParameters`,
        `QBouncingBallsView`, `QBouncingBallsWindow`.
    """

    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille de l'image exportée de la vue, en pixels, la même sur tout écran."""
    MeasurePeriod: Final[int] = 200
    """La période de lecture des mesures, en millisecondes (5 Hz)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation de `QBouncingBallsWindow.InitialBallCount` balles et son moteur, à l'arrêt.

        Args:
            parent: Le parent Qt du panneau.
        """
        # The starting count of the example window; the other parameters keep their defaults.
        parameters = BouncingBallsParameters(count=QBouncingBallsWindow.InitialBallCount)
        super().__init__(BouncingBalls(parameters), parent)

        # -- The view, drawn from the snapshots only ------------------------------------------------
        self.__view: QBouncingBallsView = QBouncingBallsView()

        # -- The setting, without a value: showParameters() gives it -------------------------------------
        self.__ballCountBox: QSpinBox = QSpinBox()
        self.__ballCountBox.setRange(0, BouncingBallsParameters.MaxCount)
        # Without keyboard tracking, a typed value applies on Enter or on focus loss, not at each digit.
        self.__ballCountBox.setKeyboardTracking(False)
        # The tool tip reads the range of the box: it is written after setRange().
        self.__ballCountBox.setToolTip(panelToolTip(
            self.tr("Ball count"), self.tr("Number of balls in the box, drawn again at random."), self.__ballCountBox,
            default=QBouncingBallsWindow.InitialBallCount, detail=self.tr("Changing it restarts the simulation.")))
        settingsGroup = QGroupBox(self.tr("Settings"))
        settingsLayout = QFormLayout(settingsGroup)
        settingsLayout.addRow(self.tr("Ball count"), self.__ballCountBox)
        settingsLayout.labelForField(self.__ballCountBox).setToolTip(self.__ballCountBox.toolTip())

        # -- The measures, of a fixed size, read on a timer --------------------------------------------
        # Each label takes the size of its template, the longest text expected: a new text repaints the label
        # alone, without a new layout of the tab.
        self.__ballsLabel: QMeasureLabel = QMeasureLabel(str(BouncingBallsParameters.MaxCount))
        self.__energyLabel: QMeasureLabel = QMeasureLabel(self.__energyText(999999.99))
        self.__scaleLabel: QMeasureLabel = QMeasureLabel(self.tr("{0:.0f} px/m").format(9999))
        for label in (self.__ballsLabel, self.__energyLabel, self.__scaleLabel):
            # On the left, as the other values of the form, rather than on the right of the template.
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # The timer reads the measures at a rate the eye can follow: a text changed at every snapshot would cost
        # a repaint each time, for a number nobody has the time to read. showEvent() starts it.
        self.__measureTimer: QTimer = QTimer(self)
        self.__measureTimer.setInterval(self.MeasurePeriod)
        self.__measureTimer.timeout.connect(self.__showMeasures)
        measuresGroup = QGroupBox(self.tr("Measures"))
        measuresLayout = QFormLayout(measuresGroup)
        measuresLayout.addRow(self.tr("Balls"), self.__ballsLabel)
        measuresLayout.addRow(self.tr("Energy"), self.__energyLabel)
        measuresLayout.addRow(self.tr("Scale"), self.__scaleLabel)
        # The count of balls needs no tooltip: its label says it all.
        self.__energyLabel.setToolTip(panelToolTip(
            self.tr("Energy"), self.tr("Total mechanical energy of the balls, kinetic plus potential."),
            detail=self.tr("The bounces lose nothing: it should stay constant, and its slow drift is the error of "
                           "the computation.")))
        self.__scaleLabel.setToolTip(panelToolTip(
            self.tr("Scale"), self.tr("Pixels per metre of the drawing."),
            detail=self.tr("The box fills the view: the scale follows the size of the window.")))
        for label in (self.__energyLabel, self.__scaleLabel):
            measuresLayout.labelForField(label).setToolTip(label.toolTip())

        # -- The layout: the view on the left, the groups on the right --------------------------------
        sideLayout = QVBoxLayout()
        sideLayout.addWidget(settingsGroup)
        sideLayout.addWidget(measuresGroup)
        sideLayout.addStretch(1)
        layout = QHBoxLayout(self)
        layout.addWidget(self.__view, 1)
        layout.addLayout(sideLayout)

        # -- The connections: the view follows each snapshot, the measures follow the timer -------------
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.__view.pixelsPerMetreChanged.connect(self.__showScale)
        self.__ballCountBox.valueChanged.connect(self.__applyBallCount)
        self.__icon: QIcon | None = None

        # -- Last: the box shows the parameters of the simulation ---------------------------------------
        self.showParameters(self.engine().parameters())

    # ====== API identité ======

    @override
    def shortTitle(self) -> str:
        return self.tr("Bouncing balls")

    @override
    def longTitle(self) -> str:
        return self.tr("Bouncing balls: independent balls under gravity, in a box")

    @override
    def summary(self) -> str:
        return self.tr("Watch balls fall and bounce off the walls, and the slow drift of their total energy.")

    @override
    def description(self) -> str:
        """Le texte de ``description.md``, placé à côté de ce module."""
        return Path(__file__).with_name("description.md").read_text(encoding="utf-8")

    @override
    def icon(self) -> QIcon | None:
        """Une icône dessinée : une boîte ouverte en haut et trois balles."""
        if self.__icon is None:
            self.__icon = _ballsIcon()
        return self.__icon

    # ====== API moteur ======

    @override
    def view(self) -> QSimulationView[Any] | None:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        """Active le nombre de balles à l'arrêt seulement ; il est grisé en marche et en erreur.

        Args:
            runState: L'état de marche que vient d'atteindre le moteur.
        """
        self.__ballCountBox.setEnabled(runState is QSimulationEngine.RunState.Stopped)

    # ====== API exportations ======

    @override
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        """La table de l'état, une ligne par balle : sa position ``x``, ``y`` et sa vitesse ``vx``, ``vy``.

        Args:
            state: L'état figé du dernier instantané.

        Returns:
            Les quatre champs, en mètres et en mètres par seconde ; ``None``
            si *state* n'est pas un `BouncingBallsState`.
        """
        if not isinstance(state, BouncingBallsState):
            return None
        return {"x": state.positions[:, 0], "y": state.positions[:, 1],
                "vx": state.velocities[:, 0], "vy": state.velocities[:, 1]}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        return None   # no plot

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        """La vue, sous la clé ``view``, à `ImageSize`, même dans un onglet jamais visité."""
        return {"view": self.__view.renderImage(self.ImageSize)}

    # ====== API paramètres ======

    @override
    @Slot(object)
    def showParameters(self, parameters: BouncingBallsParameters) -> None:
        """Montre le nombre de balles de *parameters* dans sa boîte, ses signaux bloqués.

        Args:
            parameters: Les paramètres du moteur, `QSimulationEngine.parameters`.
        """
        # Blocked: a value shown must not go back to the engine.
        self.__ballCountBox.blockSignals(True)
        self.__ballCountBox.setValue(parameters.count)
        self.__ballCountBox.blockSignals(False)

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
    def __applyBallCount(self, count: int) -> None:
        # count carries the metadata reset: the engine recreates the state, and its clock starts over with it.
        # The box stays within the domain of the field: the except is a safeguard, never reached by hand.
        try:
            self.engine().changeParameters(count=count)
        except ValueError as error:
            # Back to the parameters the engine keeps, and the reason in the status bar.
            self.showParameters(self.engine().parameters())
            self.messageRequested.emit(str(error))
            return
        self.parameterChanged.emit(self.tr("Ball count"), str(count))

    @Slot()
    def __showMeasures(self) -> None:
        # The measures come from the frozen state of the last snapshot: the simulation is never read. Stopped, the
        # timer still reads it, after a step or a reset; a text equal to the shown one changes nothing.
        snapshot = self.engine().lastSnapshot()
        if snapshot is None:
            return
        state = snapshot.state
        if not isinstance(state, BouncingBallsState):
            return
        self.__ballsLabel.setText(str(state.count))
        self.__energyLabel.setText(self.__energyText(state.mechanicalEnergy()))

    def __energyText(self, energy: float) -> str:
        return self.tr("{0} J").format(self.locale().toString(energy, "f", 2))

    @Slot(float)
    def __showScale(self, pixelsPerMetre: float) -> None:
        self.__scaleLabel.setText(self.tr("{0:.0f} px/m").format(pixelsPerMetre))


def _ballsIcon() -> QIcon:
    """L'icône du panneau : une boîte ouverte en haut et trois balles, à 16, 32 et 64 pixels."""
    icon = QIcon()
    for size in (16, 32, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        # Drawn in a 16 x 16 frame, scaled to the size.
        with QPainter(pixmap) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(size / 16.0, size / 16.0)
            painter.setPen(QPen(QColor("#8a96a3"), 1.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                Qt.PenJoinStyle.RoundJoin))
            painter.drawPolyline([QPointF(1.5, 3.0), QPointF(1.5, 14.5), QPointF(14.5, 14.5), QPointF(14.5, 3.0)])
            painter.setPen(Qt.PenStyle.NoPen)
            for centre, radius, color in ((QPointF(5.0, 11.8), 2.0, "#2e86ab"), (QPointF(10.6, 11.8), 2.0, "#d1495b"),
                                          (QPointF(8.2, 4.6), 2.4, "#ffb21e")):
                painter.setBrush(QColor(color))
                painter.drawEllipse(centre, radius, radius)
        icon.addPixmap(pixmap)
    return icon
