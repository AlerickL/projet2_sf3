"""La vue de l'exemple : un widget qui dessine la route et son diagramme espace-temps, d'après le dernier instantané reçu.

`QTrafficView` ne connaît que les instantanés. Elle ne lit jamais la
simulation, qui vit dans le fil du moteur.

Dépendances locales : la vue de base (``simulab/widgets``) et la
simulation de l'exemple (``traffic``).
"""

from __future__ import annotations

import math
from typing import Final, override

import numpy as np
from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPalette, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from ...widgets import QSimulationView
from .traffic import TrafficParameters, TrafficState


class QTrafficView(QSimulationView[TrafficState]):
    """Widget qui dessine la route et son diagramme espace-temps.

    À gauche, l'anneau : chaque voiture est un disque, placé sur le cercle
    selon sa case. À droite, le diagramme espace-temps : une colonne par
    case, un rang par pas, le temps qui descend. La couleur dit la vitesse,
    du rouge (à l'arrêt) au vert (à la vitesse maximale), dans les deux
    dessins.

    La vue dérive de `QSimulationView`. Elle dessine le dernier instantané
    reçu, jamais la simulation. La base garde le dernier instantané
    dont l'état est un `TrafficState`, demande un dessin et mesure chaque
    image. La vue n'ajoute que le dessin de l'état, `paintState`.

    .. rubric:: Lire le diagramme

    Une voiture trace une ligne qui descend vers la droite : plus elle
    roule vite, plus la ligne penche. Un bouchon est une bande rouge, où les
    lignes deviennent verticales. La bande remonte vers la gauche avec le
    temps : les voitures sortent du bouchon par l'avant, et d'autres y
    entrent par l'arrière.

    .. rubric:: Dessiner par images

    Le diagramme compte une case par voiture et par pas : des dizaines de
    milliers de rectangles. La vue ne les dessine pas un à un. Elle ne
    calcule même pas une couleur par case. L'historique est déjà une
    image : un octet par case, la vitesse de la voiture ou ``-1``. Une
    `QImage` au format `QImage.Format.Format_Indexed8` lit ces octets sans
    les copier, et sa table de couleurs donne la couleur de chaque valeur.
    `QPainter.drawImage` dessine l'image à l'échelle du widget, en un seul
    appel. Qt traduit les octets en couleurs pendant le dessin, en C++.

    Les voitures de l'anneau suivent la même voie. numpy écrit la vitesse
    de chaque voiture dans les pixels de son disque, puis l'image entière
    se dessine d'un coup. Le coût du dessin dépend ainsi de la taille du
    widget, et presque pas du nombre de voitures. Un appel de dessin par
    voiture coûterait des millisecondes sur une longue route, et prendrait
    au calcul le verrou global de Python.

    La vue se branche sur le moteur, puis sur le panneau de commande, qui
    compte ses images : ::

        engine.snapshotReady.connect(view.showSnapshot)
        panel.setView(view)

    See Also:
        `TrafficState`, `QSimulationView`, `QSimulationEngine`.
    """

    BackgroundColor: Final[QColor] = QColor("#10141c")
    """La couleur du fond du widget."""
    RoadColor: Final[QColor] = QColor("#5d6d7e")
    """La couleur de la route : le cercle de l'anneau et le cadre du diagramme."""
    SpeedColors: Final[tuple[QColor, ...]] = (QColor("#e74c3c"), QColor("#e67e22"),
                                              QColor("#f1c40f"), QColor("#9acd32"),
                                              QColor("#2ecc71"))
    """Les couleurs des vitesses, de l'arrêt (rouge) à la vitesse maximale (vert)."""
    # The space left around and between the two drawings, in pixels.
    _Margin: Final[int] = 10

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une vue vide, qui attend son premier instantané.

        Args:
            parent: Le widget parent.
        """
        # The base keeps only the snapshots whose state is a TrafficState.
        super().__init__(TrafficState, parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # The background is the Window colour of the palette,
        # which Qt paints before each drawing.
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, self.BackgroundColor)
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    # ====== drawing ======

    @override
    def paintState(self, painter: QPainter, state: TrafficState) -> None:
        # The ring on the left, the diagram on the right;
        # both leave the background where there is no car.
        ring, diagram = self.__areas()
        self.__paintRing(painter, ring, state)
        self.__paintDiagram(painter, diagram, state)

    # ====== events ======

    @override
    def sizeHint(self) -> QSize:
        # An arbitrary choice: a 400-pixel square for the ring, and as much again
        # for the diagram. It is only the size the view asks for first; the layout
        # may stretch it (Expanding), and the drawings follow any size.
        # Other values would only change the window at its opening: smaller, the
        # ring is hard to read; larger, the window may not fit a laptop screen.
        return QSize(800, 400)

    # ====== private ======

    def __areas(self) -> tuple[QRectF, QRectF]:
        # A square on the left for the ring, centred vertically;
        # the rest on the right for the diagram.
        margin = self._Margin
        side = max(min(self.height() - 2 * margin, (self.width() - 3 * margin) / 2), 1)
        ring = QRectF(margin, (self.height() - side) / 2.0, side, side)
        diagramLeft = 2 * margin + side
        diagram = QRectF(diagramLeft, margin,
                         max(self.width() - margin - diagramLeft, 1),
                         max(self.height() - 2 * margin, 1))
        return ring, diagram

    def __colorTable(self, maxSpeed: int) -> list[int]:
        # The colour of each value of a byte, 256 in all: a byte from 0 to
        # SpeedLimit is the speed of a car, coloured from stopped (red) to
        # maxSpeed (green); any other byte is transparent, so the background
        # shows.
        # np.minimum keeps a speed above maxSpeed, an older one in the history,
        # within the colours.
        last = len(self.SpeedColors) - 1
        colorIndices = np.minimum(
            np.arange(TrafficParameters.SpeedLimit + 1) * last // maxSpeed, last
        )
        table = [QColor(Qt.GlobalColor.transparent).rgba()] * 256
        for speed, index in enumerate(colorIndices.tolist()):
            table[speed] = self.SpeedColors[index].rgb()
        return table

    def __paintRing(self, painter: QPainter, rect: QRectF, state: TrafficState) -> None:
        # The ring: the road as a circle, each car as a disk coloured by its speed.
        side = rect.width()
        radius = 0.42 * side

        # 1. The road: a circle outline, no fill.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(self.RoadColor, max(0.03 * side, 2.0)))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect.center(), radius, radius)

        # 2. The cars are drawn as one image, whatever their number: one drawing
        #    call per car would cost far more on a long road. The image covers
        #    the square, one byte per pixel of the screen (ratio: the pixels of
        #    the screen per pixel of the widget), and 255, transparent, everywhere.
        ratio = self.devicePixelRatioF()
        size = max(round(side * ratio), 1)
        pixels = np.full((size, size), 255, dtype=np.uint8)

        # 3. The centre of each car, clockwise from twelve o'clock, in pixels of
        #    the image. numpy places all the cars at once; the y axis of Qt points
        #    down, hence the minus sign.
        angles = 2.0 * math.pi * state.positions / state.roadLength
        xs = np.rint(size / 2.0 + radius * ratio * np.sin(angles)).astype(np.intp)
        ys = np.rint(size / 2.0 - radius * ratio * np.cos(angles)).astype(np.intp)

        # 4. A disk of pixels around each centre, written in one assignment: dy
        #    and dx are the offsets of the pixels of a disk, shape (m,).
        #    Broadcasting turns ys[:, None] + dy into shape (n, m), one row per
        #    car, and each car writes its speed, the byte of its colour, into its
        #    m pixels.
        carRadius = max(round(0.012 * side * ratio), 2)
        dy, dx = np.mgrid[-carRadius:carRadius + 1, -carRadius:carRadius + 1]
        inside = dx ** 2 + dy ** 2 <= carRadius ** 2
        dy, dx = dy[inside], dx[inside]
        # np.clip keeps every pixel within the image,
        # even in a widget too small for the disks.
        rows = np.clip(ys[:, None] + dy, 0, size - 1)
        columns = np.clip(xs[:, None] + dx, 0, size - 1)
        pixels[rows, columns] = state.speeds[:, None]

        # 5. The image reads the buffer of pixels without copying it,
        #    as the diagram does.
        image = QImage(pixels.data, size, size, pixels.strides[0],
                       QImage.Format.Format_Indexed8)
        image.setColorTable(self.__colorTable(state.maxSpeed))
        painter.drawImage(rect, image)

    def __paintDiagram(self, painter: QPainter, rect: QRectF, state: TrafficState) -> None:
        # The space-time diagram: the whole history drawn as one image, then its frame.
        # 1. One row per step, the oldest first; one column per cell; one byte
        #    per cell. view() reads the same bytes as unsigned integers, without
        #    copying them: a speed stays itself, -1 (an empty cell) becomes 255.
        cells = state.orderedHistory().view(np.uint8)
        height, width = cells.shape

        if height > 0:
            # 2. An 8-bit indexed QImage reads the buffer of cells without
            #    copying it: cells must live until drawImage(). Each byte is an
            #    index in the colour table, and Qt turns it into a colour as it
            #    draws: no colour is computed cell by cell in Python, nor even
            #    with numpy.
            image = QImage(cells.data, width, height, cells.strides[0],
                           QImage.Format.Format_Indexed8)
            image.setColorTable(self.__colorTable(state.maxSpeed))
            # 3. The image is stretched to the width of the diagram; its height
            #    grows with the filled rows, so time goes down. A jam is a red
            #    band that moves back to the left.
            target = QRectF(rect.left(), rect.top(), rect.width(),
                            rect.height() * height / len(state.history))
            painter.drawImage(target, image)

        # 4. The frame of the whole diagram, drawn last, over the edges of the image.
        painter.setPen(QPen(self.RoadColor, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(rect)
