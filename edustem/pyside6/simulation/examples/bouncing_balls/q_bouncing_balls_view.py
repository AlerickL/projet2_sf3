"""La vue de l'exemple : un widget qui dessine les balles du dernier instantané reçu.

`QBouncingBallsView` ne connaît que les instantanés. Elle ne lit jamais la
simulation, qui vit dans le fil du moteur. Les démos de la bibliothèque
(``simulation/widgets/demo``) s'en servent aussi.

Dépendances locales : la vue de base (``simulation/widgets``), le contrat
(``simulation/core``, pour `Snapshot`) et la simulation de l'exemple
(``bouncing_balls``).
"""

from __future__ import annotations

from typing import Any, Final, override

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPalette, QPen, QResizeEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...core import Snapshot
from ...widgets import QSimulationView
from .bouncing_balls import BouncingBallsState


class QBouncingBallsView(QSimulationView[BouncingBallsState]):
    """Widget qui dessine les balles du dernier instantané, jamais la simulation.

    La vue dérive de `QSimulationView`. La base reçoit les instantanés par
    `showSnapshot`, garde le dernier dont l'état est un
    `BouncingBallsState` et demande un dessin. Son ``paintEvent`` ouvre le
    peintre, appelle `paintState` avec l'état figé, puis ferme le peintre :
    les transformations du peintre ne durent qu'un dessin. Elle mesure
    aussi la durée de chaque dessin, que le panneau de commande affiche.
    La vue n'ajoute que le dessin de l'état, `paintState`, et l'échelle de
    ce dessin.

    .. rubric:: L'échelle

    La boîte garde ses proportions et se centre dans le widget, à une
    marge fixe de 10 pixels des bords. Le dessin se fait en mètres : deux
    transformations du peintre, une translation puis une mise à l'échelle,
    passent des mètres de la simulation aux pixels du widget et retournent
    l'axe vertical. `pixelsPerMetre` rend l'échelle, en pixels par mètre.
    Elle change avec la taille du widget et avec celle de la boîte, et
    `pixelsPerMetreChanged` l'annonce : une barre d'état peut l'afficher.

    La vue se branche sur le moteur, puis sur le panneau de commande, qui
    compte ses images : ::

        engine.snapshotReady.connect(view.showSnapshot)
        panel.setView(view)

    See Also:
        `BouncingBallsState`, `QSimulationView`, `QSimulationEngine`.
    """

    # arguments= names the value the signal carries, as the parameter of a C++ signature would.
    pixelsPerMetreChanged = Signal(float, arguments=["pixelsPerMetre"])
    """Émis quand l'échelle du dessin change.

    Elle change à un redimensionnement, ou avec la taille de la boîte.

    Args:
        pixelsPerMetre: La nouvelle échelle, en pixels par mètre.
    """

    BackgroundColor: Final[QColor] = QColor("#10141c")
    """La couleur du fond du widget."""
    BallColor: Final[QColor] = QColor("#f5b041")
    """La couleur de remplissage des balles."""
    BoxColor: Final[QColor] = QColor("#5d6d7e")
    """La couleur du contour de la boîte."""
    # The space left between the box and the edges of the widget, in pixels. Protected: a detail of the layout,
    # for this class and its subclasses; the public API gives its result, pixelsPerMetre(). The tests read it.
    _Margin: Final[int] = 10

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une vue vide, qui attend son premier instantané.

        Args:
            parent: Le widget parent.
        """
        # The base keeps only the snapshots whose state is a BouncingBallsState.
        # The type is passed here although it already appears in
        # QSimulationView[BouncingBallsState]: a type parameter is gone at run time.
        super().__init__(BouncingBallsState, parent)
        self.__pixelsPerMetre: float = 0.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # With autoFillBackground on, Qt paints the Window colour of the palette
        # before each paintEvent(): the view never paints its background itself,
        # and the background shows even before the first snapshot.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, self.BackgroundColor)
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    # ====== scale ======

    def pixelsPerMetre(self) -> float:
        """L'échelle du dessin, en pixels par mètre ; ``0.0`` sans instantané.

        La boîte occupe le plus grand carré qui tient dans le widget, à une
        marge fixe de 10 pixels des bords.
        """
        snapshot = self.snapshot()
        if snapshot is None:
            return 0.0
        # At least one pixel: a widget smaller than its margins
        # never gives a zero or negative scale.
        side = max(min(self.width(), self.height()) - 2 * self._Margin, 1)
        return side / snapshot.state.box_size

    # ====== snapshot ======

    @override
    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[Any]) -> None:
        """Garde l'instantané comme la base, puis annonce l'échelle si elle change.

        Comme la base, la vue garde l'instantané et demande un dessin. Un
        instantané dont l'état n'est pas un `BouncingBallsState` est
        ignoré, et la vue garde le précédent.

        Args:
            snapshot: L'instantané livré par le moteur.
        """
        super().showSnapshot(snapshot)
        # The base may have ignored it: the scale follows only a snapshot that was kept.
        if self.snapshot() is snapshot:
            self.__updatePixelsPerMetre()

    # ====== drawing ======

    @override
    def paintState(self, painter: QPainter, state: BouncingBallsState) -> None:
        # 1. From metres to pixels, by two transformations of the painter: what
        #    follows is drawn in metres.
        #    translate() moves the origin to the bottom left corner of the box,
        #    a square centred in the widget.
        #    scale() turns metres into pixels; its negative y flips the axis,
        #    which points up as in the simulation.
        scale = self.pixelsPerMetre()
        side = state.box_size * scale
        painter.translate((self.width() - side) / 2.0, (self.height() + side) / 2.0)
        painter.scale(scale, -scale)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 2. The walls of the box: an outline, no fill. A cosmetic pen keeps its
        #    width in pixels, whatever the scale; an ordinary pen would be scaled
        #    too, and its width of 1.5 would mean 1.5 metres.
        pen = QPen(self.BoxColor, 1.5)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(QRectF(0.0, 0.0, state.box_size, state.box_size))

        # 3. The balls: a fill, no outline. Unlike the simulation, the drawing
        #    needs a loop: QPainter has no call that draws many ellipses from an
        #    array.
        #    A ball keeps at least one pixel of radius: 1 / scale metres.
        #    tolist() turns the array into plain Python floats, faster to iterate
        #    than the numpy rows.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.BallColor)
        radius = max(state.radius, 1.0 / scale)
        for x, y in state.positions.tolist():
            painter.drawEllipse(QPointF(x, y), radius, radius)

    # ====== events ======

    @override
    def sizeHint(self) -> QSize:
        return QSize(480, 480)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.__updatePixelsPerMetre()

    # ====== private ======

    def __updatePixelsPerMetre(self) -> None:
        # The scale depends on the size of the widget and on the box:
        # it is checked when either changes.
        pixelsPerMetre = self.pixelsPerMetre()
        if pixelsPerMetre != self.__pixelsPerMetre:
            self.__pixelsPerMetre = pixelsPerMetre
            self.pixelsPerMetreChanged.emit(pixelsPerMetre)
