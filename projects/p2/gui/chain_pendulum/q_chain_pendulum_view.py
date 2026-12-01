"""La vue du pendule à N nœuds : un widget qui dessine la chaîne du dernier instantané reçu, avec la trace de ses nœuds.

`QChainPendulumView` dérive de `QSimulationView`, la vue de base du moteur
d'edustem. Elle ne lit jamais la simulation : seulement l'état figé,
`ChainPendulumState`.

Dépendances locales : la vue de base (`edustem.pyside6.simulation.widgets`)
et l'état figé du modèle (`model/chain_pendulum`).
"""

from __future__ import annotations

import math
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Slot
from PySide6.QtGui import QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from edustem.pyside6.simulation.core.simulation_contract import Snapshot
from edustem.pyside6.simulation.widgets.q_simulation_view import QSimulationView

from ...model.chain_pendulum.chain_pendulum import ChainPendulumState


class QChainPendulumView(QSimulationView[ChainPendulumState]):
    """Widget qui dessine la chaîne du pendule et la trace de ses nœuds, d'après le dernier instantané.

    La vue reçoit les instantanés par `showSnapshot`, comme toute
    `QSimulationView`, et dessine leur état dans `paintState` : le pivot,
    les tiges, les nœuds, et la trace du nœud suivi. Elle ne lit jamais
    la simulation, qui vit dans le fil du moteur.

    .. rubric:: L'échelle

    La chaîne tendue tient toujours dans le widget, quel que soit le nombre
    de nœuds ou la longueur des segments : le pivot est au centre, et la
    portée de la chaîne, N·ℓ, occupe un peu moins de la moitié du plus petit
    côté. La vue cadre pour cela une boîte carrée centrée sur le pivot, par
    `QSimulationView._fitInView`. Le pivot est fixe et la chaîne ne s'en
    éloigne jamais de plus de N·ℓ : rien ne sort du cadre, et la vue n'a
    besoin ni de zoom ni de déplacement.

    .. rubric:: La trace

    La trace suit un nœud pendant les `TraceSeconds` dernières secondes :
    le dernier par défaut, ou celui que choisit `setTraceNode`. Ce nœud est
    marqué de la couleur de la trace. Elle vient de l'historique de l'état
    figé, `ChainPendulumState.history`, qui garde la position de chaque
    nœud à chaque pas. Changer de nœud montre donc aussitôt les dernières
    secondes du nouveau, sans rien demander au moteur. Elle reste lisse,
    même quand les instantanés arrivent à intervalle irrégulier. Son tracé
    s'estompe du plus récent au plus ancien. `setTraceVisible` la montre ou
    la cache, et `clearTrace` l'efface : seuls les pas suivants la
    redessinent. Une réinitialisation de la simulation la fait repartir,
    elle aussi.

    `setAllTracesVisible` ajoute la trace de chacun des autres nœuds, sur
    la même durée, quand la trace est montrée. Ces traces prennent des
    teintes atténuées, une par nœud, tirées de `OtherTraceColors`. Elles se
    dessinent sous celle du nœud suivi, qui garde sa couleur. Le fond de la
    vue reste sombre, quel que soit le thème : ces teintes restent lisibles
    en thème clair comme en thème sombre.

    .. rubric:: L'opacité du pendule

    `setPendulumOpacity` estompe les tiges et les nœuds, d'opaques, à
    ``1``, jusqu'à invisibles, à ``0``. Le pivot et les traces gardent leur
    opacité : on peut ne regarder que les trajectoires.

    .. rubric:: L'image exportée

    `QSimulationView.renderImage` dessine la vue dans une image, à la taille
    choisie, par le même `paintState` : la chaîne tendue tient dans l'image
    comme dans le widget. Sans taille, l'image prend celle du widget, ou
    `sizeHint` dans un panneau jamais affiché.

    See Also:
        `QSimulationView`, `ChainPendulumState`, `QChainPendulumPanel`.
    """

    # The colours of the drawing, on a dark background whatever the theme.
    BackgroundColor: Final[QColor] = QColor("#10141c")
    RodColor: Final[QColor] = QColor("#e8f0fa")
    NodeColor: Final[QColor] = QColor("#e8f0fa")
    PivotColor: Final[QColor] = QColor("#9fb8d6")
    TracedNodeColor: Final[QColor] = QColor("#ffb21e")
    """La couleur du nœud suivi et de sa trace."""
    OtherTraceColors: Final[tuple[QColor, ...]] = (QColor("#6f9fd8"), QColor("#6cc2b0"), QColor("#a5c46e"),
                                                    QColor("#b29be0"), QColor("#e08fae"), QColor("#8fb3c9"))
    """Les teintes des traces des autres nœuds, une par rang depuis le pivot, reprises au-delà du sixième."""
    OtherTraceOpacity: Final[float] = 0.55
    """L'opacité des traces des autres nœuds, à leur bout le plus récent : elles s'effacent devant celle du nœud suivi."""
    TraceSeconds: Final[float] = 2.0
    """La durée de la trace, en secondes simulées."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une vue vide, qui attend son premier instantané.

        Args:
            parent: Le widget parent.
        """
        super().__init__(ChainPendulumState, parent)
        self.__traceVisible: bool = True
        self.__allTracesVisible: bool = False
        self.__pendulumOpacity: float = 1.0
        # The traced node: an index from the pivot, or -1 for the last node, whatever N.
        self.__traceNode: int = -1
        # The trace shows only the steps after this time: -inf shows them all.
        self.__traceStart: float = -math.inf
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, self.BackgroundColor)
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    # ====== API trace ======

    def isTraceVisible(self) -> bool:
        """Vrai si la trace du nœud suivi est dessinée.

        Par défaut : ``True``.
        """
        return self.__traceVisible

    @Slot(bool)
    def setTraceVisible(self, visible: bool) -> None:
        self.__traceVisible = visible
        self.update()

    def traceNode(self) -> int:
        """Le nœud que suit la trace : son rang depuis le pivot, à partir de 0, ou ``-1`` pour le dernier.

        Par défaut : ``-1``. Le dernier nœud reste ainsi suivi quand N change.
        """
        return self.__traceNode

    def isAllTracesVisible(self) -> bool:
        """Vrai si la trace de chaque nœud est dessinée, et pas seulement celle du nœud suivi.

        Ces traces ne se dessinent que si la trace est montrée
        (`isTraceVisible`). Par défaut : ``False``.
        """
        return self.__allTracesVisible

    @Slot(bool)
    def setAllTracesVisible(self, visible: bool) -> None:
        self.__allTracesVisible = visible
        self.update()

    @Slot(int)
    def setTraceNode(self, node: int) -> None:
        """Fait suivre à la trace le nœud *node*, son rang depuis le pivot, ou le dernier avec ``-1``.

        Un rang au-delà de la chaîne suit le dernier nœud.

        Args:
            node: Le rang du nœud, à partir de 0, ou ``-1``.

        Raises:
            ValueError: *node* est inférieur à ``-1``.
        """
        if node < -1:
            raise ValueError(f"node must be -1 or a rank from 0, got {node}")
        self.__traceNode = node
        self.update()

    @Slot()
    def clearTrace(self) -> None:
        """Efface la trace : seuls les pas qui suivent le dernier instantané reçu la redessinent."""
        snapshot = self.snapshot()
        self.__traceStart = snapshot.time if snapshot is not None else -math.inf
        self.update()

    # ====== API pendule ======

    def pendulumOpacity(self) -> float:
        """L'opacité des tiges et des nœuds, de ``0``, invisibles, à ``1``, opaques.

        Le pivot et les traces n'en dépendent pas. Par défaut : ``1``.
        """
        return self.__pendulumOpacity

    @Slot(float)
    def setPendulumOpacity(self, opacity: float) -> None:
        """Règle l'opacité des tiges et des nœuds.

        Args:
            opacity: L'opacité, de ``0``, invisibles, à ``1``, opaques.

        Raises:
            ValueError: *opacity* sort de [0, 1].
        """
        if not 0.0 <= opacity <= 1.0:
            raise ValueError(f"opacity must be from 0 to 1, got {opacity}")
        self.__pendulumOpacity = opacity
        self.update()

    # ====== snapshot ======

    @override
    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[Any]) -> None:
        """Garde l'instantané et demande un dessin, comme la base ; un temps qui recule fait repartir la trace.

        Args:
            snapshot: L'instantané livré par le moteur.
        """
        # After a reset, the time starts over below the time of a clearTrace(): the whole new trace shows.
        if snapshot.time < self.__traceStart:
            self.__traceStart = -math.inf
        super().showSnapshot(snapshot)

    # ====== drawing ======

    @override
    def paintState(self, painter: QPainter, state: ChainPendulumState) -> None:
        self.__paintScene(painter, state, self.size())

    # ====== events ======

    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 520)

    # ====== private ======

    _TraceBands: Final[int] = 16
    # The trace is drawn in bands of growing opacity; it keeps at most this many points per frame.
    _MaximumTracePoints: Final[int] = 640

    def __paintScene(self, painter: QPainter, state: ChainPendulumState, size: QSize) -> None:
        # 1. From metres to pixels: a square box centred on the pivot, fitted in the image; y points up, as in
        #    the simulation. The reach of the straight chain, N times the length, is 46 % of the smaller side:
        #    the half side of the box is the reach over 0.92.
        half = state.node_count * state.length / 0.92
        viewport = QRectF(0.0, 0.0, float(size.width()), float(size.height()))
        scale = self._fitInView(painter, QRectF(-half, -half, 2.0 * half, 2.0 * half), viewport)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self.__traceVisible:
            self.__paintTraces(painter, state)

        # 2. The pivot: radii in pixels, converted to metres. It keeps its opacity, a fixed landmark.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.PivotColor)
        painter.drawEllipse(QPointF(0.0, 0.0), 5.0 / scale, 5.0 / scale)
        if self.__pendulumOpacity == 0.0:
            return
        painter.setOpacity(self.__pendulumOpacity)

        # 3. The rods, from the pivot to each node. Cosmetic pens keep their width in pixels, whatever the scale.
        xs = np.concatenate(([0.0], state.x)).tolist()
        ys = np.concatenate(([0.0], state.y)).tolist()
        rodPen = QPen(self.RodColor, 3.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        rodPen.setCosmetic(True)
        painter.setPen(rodPen)
        painter.drawPolyline([QPointF(x, y) for x, y in zip(xs, ys)])

        # 4. The nodes, over the rods.
        painter.setPen(Qt.PenStyle.NoPen)
        traced = self.__tracedIndex(state.node_count)
        # A loop: QPainter has no call that draws many ellipses from an array; N is 12 at most.
        for index, (x, y) in enumerate(zip(xs[1:], ys[1:])):
            if index == traced:
                painter.setBrush(self.TracedNodeColor)
                painter.drawEllipse(QPointF(x, y), 9.0 / scale, 9.0 / scale)
            else:
                painter.setBrush(self.NodeColor)
                painter.drawEllipse(QPointF(x, y), 6.0 / scale, 6.0 / scale)

    def __tracedIndex(self, nodeCount: int) -> int:
        """Le rang du nœud suivi dans une chaîne de *nodeCount* nœuds : le dernier pour -1 ou un rang trop grand."""
        return self.__traceNode if 0 <= self.__traceNode < nodeCount else nodeCount - 1

    def __paintTraces(self, painter: QPainter, state: ChainPendulumState) -> None:
        history = state.history
        count = len(history.time)
        # The steps of the last TraceSeconds, strictly after the last clearTrace(); the times are increasing.
        start = max(int(np.searchsorted(history.time, history.time[-1] - self.TraceSeconds, side="left")),
                    int(np.searchsorted(history.time, self.__traceStart, side="right")))
        if count - start < 2:
            return
        # At most _MaximumTracePoints points, and always the last one: the trace ends on the node.
        stride = math.ceil((count - start) / self._MaximumTracePoints)
        indices = np.arange(start, count, stride)
        if indices[-1] != count - 1:
            indices = np.append(indices, count - 1)
        # Only the sampled steps of the history, every node at once: one list of coordinates per node.
        xs, ys = history.x[:, indices].tolist(), history.y[:, indices].tolist()
        traced = self.__tracedIndex(len(xs))
        if self.__allTracesVisible:
            # The other nodes first, under the traced one; a loop over N nodes, 12 at most.
            for node, (nodeXs, nodeYs) in enumerate(zip(xs, ys)):
                if node != traced:
                    color = self.OtherTraceColors[node % len(self.OtherTraceColors)]
                    self.__paintTrace(painter, nodeXs, nodeYs, color, self.OtherTraceOpacity, 0.6)
        self.__paintTrace(painter, xs[traced], ys[traced], self.TracedNodeColor, 1.0, 1.0)

    def __paintTrace(self, painter: QPainter, xs: list[float], ys: list[float], baseColor: QColor,
                     maximumOpacity: float, widthFactor: float) -> None:
        """Dessine une trace, qui s'estompe du point le plus récent, le dernier, au plus ancien."""
        # A comprehension: QPainter draws from a list of QPointF, never from a numpy array.
        points = [QPointF(x, y) for x, y in zip(xs, ys)]
        # A loop over a few bands: one pen per band, each band a polyline that shares its first point with the
        # previous band. The opacity grows towards the most recent band.
        bands = np.linspace(0, len(points) - 1, min(self._TraceBands, len(points) - 1) + 1).round().astype(int)
        for band, (first, last) in enumerate(zip(bands[:-1].tolist(), bands[1:].tolist())):
            opacity = ((band + 1) / (len(bands) - 1)) ** 1.5
            color = QColor(baseColor)
            color.setAlphaF(maximumOpacity * opacity)
            pen = QPen(color, widthFactor * (1.0 + 2.0 * opacity), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.drawPolyline(points[first:last + 1])
