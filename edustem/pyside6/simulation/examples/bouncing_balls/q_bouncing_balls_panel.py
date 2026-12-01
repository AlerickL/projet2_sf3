"""Le panneau de Simulab qui fait rebondir des balles : l'exemple des balles, dans un onglet.

`QBouncingBallsPanel` enveloppe une simulation qui existe déjà : celle de
cet exemple. Il en importe la simulation, `BouncingBalls`, et la vue,
`QBouncingBallsView`, sans rien copier. Il reprend aussi les réglages de la fenêtre de l'exemple,
`QBouncingBallsWindow` : le nombre de balles, son maximum et le rythme du
moteur. Le texte de ``description.md``, à côté de ce module, sert de
description.

Dépendances locales : le moteur de simulation (``simulation/core``), la vue
de base (``q_simulation_view``) et la base des panneaux
(``q_simulation_panel``), de la couche widgets, puis la simulation
(``bouncing_balls``), la vue (``q_bouncing_balls_view``) et la fenêtre
(``q_bouncing_balls_window``) de l'exemple.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt, Slot
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFormLayout, QGroupBox, QHBoxLayout, QLabel, QSpinBox, QVBoxLayout, QWidget

from ...core import QSimulationEngine, Snapshot, periodForRate
from ...widgets.q_simulation_panel import QSimulationPanel
from ...widgets.q_simulation_view import QSimulationView
from .bouncing_balls import BouncingBalls, BouncingBallsState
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
    (``200``), et le moteur tique à `QBouncingBallsWindow.TickRate` Hz
    (``125``), comme dans la fenêtre de l'exemple : la simulation avance
    alors en temps réel.

    .. rubric:: Le réglage

    `BouncingBalls` n'offre qu'un réglage modifiable, le nombre de balles,
    entre ``0`` et `QBouncingBallsWindow.MaximumBallCount` (``5000``). Il
    recrée l'état initial : il passe par ``engine().modify(..., reset=True)``
    et réinitialise la simulation. La pesanteur, le pas de temps, la graine du
    tirage et la taille de la boîte sont fixés par la simulation : aucun
    réglage ne s'applique en direct.

    `updateSettings` suit la règle de `QSimulationPanel` : le
    nombre de balles n'est actif qu'à l'arrêt, `QSimulationEngine.RunState.Stopped`.
    En marche, un changement perdrait la course en cours ; en erreur, le
    moteur l'ignorerait. La boîte de saisie n'applique une valeur tapée
    qu'à la touche Entrée ou à la perte du focus : chaque chiffre tapé ne
    réinitialise pas la simulation.

    .. rubric:: Les mesures

    Le groupe des mesures reprend la barre d'état de la fenêtre de
    l'exemple. Le nombre de balles et l'énergie mécanique totale
    (`BouncingBallsState.mechanical_energy`) se lisent dans chaque
    instantané. L'échelle du dessin, en pixels par mètre, vient de
    `QBouncingBallsView.pixelsPerMetreChanged`.

    .. rubric:: Les exportations

    `exportStateTable` rend une table à quatre champs, une ligne par balle :
    sa position ``x``, ``y`` et sa vitesse ``vx``, ``vy``. `exportImages`
    rend la vue, sous la clé ``view``, à `ImageSize`. `exportParameters`
    rend le nombre de balles, sous la clé ``ballCount``.

    See Also:
        `QSimulationPanel`, `BouncingBalls`, `QBouncingBallsView`,
        `QBouncingBallsWindow`.
    """

    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille de l'image exportée de la vue, en pixels, la même sur tout écran."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation de `QBouncingBallsWindow.InitialBallCount` balles et son moteur, à l'arrêt.

        Args:
            parent: Le parent Qt du panneau.
        """
        super().__init__(BouncingBalls(QBouncingBallsWindow.InitialBallCount), parent)
        # The rhythm of the example window: the simulation runs in real time.
        self.engine().setTickPeriod(periodForRate(QBouncingBallsWindow.TickRate))

        # -- The view, drawn from the snapshots only ------------------------------------------------
        self.__view: QBouncingBallsView = QBouncingBallsView()

        # -- The setting --------------------------------------------------------------------------------
        self.__ballCountBox: QSpinBox = QSpinBox()
        self.__ballCountBox.setRange(0, QBouncingBallsWindow.MaximumBallCount)
        self.__ballCountBox.setValue(QBouncingBallsWindow.InitialBallCount)
        # Without keyboard tracking, a typed value applies on Enter or on focus loss, not at each digit.
        self.__ballCountBox.setKeyboardTracking(False)
        self.__ballCountBox.setToolTip(self.tr("Number of balls in the box, drawn again at random. Changing it "
                                               "restarts the simulation."))
        settingsGroup = QGroupBox(self.tr("Settings"))
        settingsLayout = QFormLayout(settingsGroup)
        settingsLayout.addRow(self.tr("Ball count"), self.__ballCountBox)
        settingsLayout.labelForField(self.__ballCountBox).setToolTip(self.__ballCountBox.toolTip())

        # -- The measures ------------------------------------------------------------------------------
        self.__ballsLabel: QLabel = QLabel()
        self.__energyLabel: QLabel = QLabel()
        self.__scaleLabel: QLabel = QLabel()
        measuresGroup = QGroupBox(self.tr("Measures"))
        measuresLayout = QFormLayout(measuresGroup)
        measuresLayout.addRow(self.tr("Balls"), self.__ballsLabel)
        measuresLayout.addRow(self.tr("Energy"), self.__energyLabel)
        measuresLayout.addRow(self.tr("Scale"), self.__scaleLabel)
        # The count of balls needs no tooltip: its label says it all.
        for label, text in ((self.__energyLabel, self.tr("Total mechanical energy of the balls, kinetic plus "
                                                          "potential. The bounces lose nothing: it should stay "
                                                          "constant, and its slow drift is the error of the "
                                                          "computation.")),
                            (self.__scaleLabel, self.tr("Pixels per metre of the drawing. The box fills the view: "
                                                        "the scale follows the size of the window."))):
            label.setToolTip(text)
            measuresLayout.labelForField(label).setToolTip(text)

        # -- The layout: the view on the left, the groups on the right --------------------------------
        sideLayout = QVBoxLayout()
        sideLayout.addWidget(settingsGroup)
        sideLayout.addWidget(measuresGroup)
        sideLayout.addStretch(1)
        layout = QHBoxLayout(self)
        layout.addWidget(self.__view, 1)
        layout.addLayout(sideLayout)

        # -- The connections ----------------------------------------------------------------------------
        self.engine().snapshotReady.connect(self.__view.showSnapshot)
        self.engine().snapshotReady.connect(self.__showMeasures)
        self.__view.pixelsPerMetreChanged.connect(self.__showScale)
        self.__ballCountBox.valueChanged.connect(self.__applyBallCount)
        self.__icon: QIcon | None = None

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

    # ====== API exportations et importations ======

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

    @override
    def exportParameters(self) -> dict[str, object] | None:
        """Le nombre de balles, sous la clé ``ballCount``."""
        return {"ballCount": self.__ballCountBox.value()}

    @override
    def importParameters(self, values: dict[str, object]) -> None:
        """Applique le nombre de balles, sous la clé ``ballCount``, et réinitialise la simulation s'il change.

        Toutes les valeurs sont vérifiées avant d'en appliquer une. Le
        nombre de balles s'applique même en marche, grisé ou non : la
        simulation revient alors à son état initial et s'arrête.

        Args:
            values: Les paramètres à appliquer, tels que les rend
                `exportParameters`.

        Raises:
            ValueError: Une clé est inconnue, ou ``ballCount`` n'est pas un
                entier entre ``0`` et `QBouncingBallsWindow.MaximumBallCount`.
        """
        if (unknown := [key for key in values if key != "ballCount"]):
            raise ValueError(f"unknown parameters: {unknown!r}")
        if "ballCount" in values:
            count = values["ballCount"]
            # bool is a subclass of int: True would otherwise pass as 1.
            if (not isinstance(count, int) or isinstance(count, bool)
                    or not 0 <= count <= QBouncingBallsWindow.MaximumBallCount):
                raise ValueError(f"ballCount must be an int between 0 and "
                                 f"{QBouncingBallsWindow.MaximumBallCount}, got {count!r}")
            # The box emits valueChanged when the value changes: __applyBallCount() goes through the engine.
            self.__ballCountBox.setValue(count)

    # ====== private ======

    @Slot(int)
    def __applyBallCount(self, count: int) -> None:
        # The modification runs later, in the engine thread: it captures the int, never the box.
        # reset=True: the state is recreated, and the engine clock starts over with it.
        self.engine().modify(lambda simulation: simulation.set_count(count), reset=True)
        self.parameterChanged.emit(self.tr("Ball count"), str(count))

    @Slot(Snapshot)
    def __showMeasures(self, snapshot: Snapshot[Any]) -> None:
        # The measures come from the frozen state of the snapshot: the simulation is never read.
        state = snapshot.state
        if not isinstance(state, BouncingBallsState):
            return
        self.__ballsLabel.setText(str(state.count))
        self.__energyLabel.setText(self.tr("{0} J").format(self.locale().toString(state.mechanical_energy(), "f", 2)))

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
