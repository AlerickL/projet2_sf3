"""La vue du pendule : un widget qui dessine le pendule du dernier instantané reçu, sa trace et ses forces.

`QPendulumView` dérive de `QSimulationView`, la vue de base du moteur
d'edustem. Elle ne lit jamais la simulation : seulement l'état figé,
`PendulumState`.

Dépendances locales : la vue de base (`edustem.pyside6.simulab.widgets`)
et le modèle (`model/pendulum/pendulum.py`) : l'état figé et la longueur des tiges.
"""

from __future__ import annotations

import math
from typing import Final, override

import numpy as np
from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Slot
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPalette, QPen, QPolygonF, QStaticText
from PySide6.QtWidgets import QSizePolicy, QWidget

from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from ...model.pendulum.pendulum import Pendulum, PendulumState


class QPendulumView(QSimulationView[PendulumState]):
    """Widget qui dessine le pendule, la trace de sa dernière masse et, au choix, les forces sur chaque masse.

    La vue reçoit les instantanés par `showSnapshot`, comme toute
    `QSimulationView`, et dessine leur état dans `paintState`. Le pivot est
    au centre. La portée du pendule tendu, N longueurs de tige, occupe la
    part `ReachShare` du plus petit côté, un peu moins de la moitié : le
    pendule tient toujours dans la vue. Le pendule garde cette taille, que
    les forces soient dessinées ou non. Seul le nombre de masses la change.

    .. rubric:: La trace

    La trace suit la dernière masse pendant les `TraceSeconds` dernières
    secondes. Elle vient de l'historique de l'état figé,
    `PendulumState.history`, qui garde chaque pas : elle reste continue,
    même quand les instantanés arrivent à intervalle irrégulier.
    `setTraceVisible` la montre ou la cache.

    La trace s'estompe avec l'âge. Elle se coupe en `TraceBands` tronçons
    d'égale durée, chacun d'une couleur opaque : un mélange de la couleur
    de la masse et de celle du fond. Le plus récent a les trois quarts de
    la couleur de la masse, le plus ancien presque celle du fond. Chaque
    tronçon se dessine d'un trait d'un pixel, sans lissage ni transparence.
    Un tel trait reste rapide même quand la trace se replie sur elle-même.
    Un trait plus épais, lissé ou translucide, d'un chemin qui se recoupe
    coûterait jusqu'à cent fois plus cher à dessiner.

    .. rubric:: Les forces

    `setForcesVisible` dessine, sur chaque masse, une flèche par force,
    partie de la masse, son point d'application : le poids P, la force de
    chaque tige qui la touche, T, et leur somme, ΣF. Les flèches ont un
    trait opaque de `ArrowWidth` pixels. Le pendule passe alors derrière
    elles : ses tiges s'affinent à `ForcesRodWidth` pixels, à l'opacité
    `ForcesRodOpacity`, et ses masses s'estompent à `FadedOpacity`. Une
    tige reste ainsi visible sous les flèches, sans se confondre avec la
    flèche blanche ΣF. La vue ne bouge pas : son cadrage ne réserve pas de
    marge aux flèches. Une flèche partie d'une masse au bord de la portée,
    comme le poids de la dernière masse au point bas, peut sortir du cadre.

    Les flèches sont proportionnelles aux forces, à une échelle fixe pour
    un jeu de masses : le poids de toutes les masses, sous g₀ =
    `StandardGravity`, mesure `WeightArrowLength` longueur de tige.
    `newtonsPerRod` donne la force d'une flèche longue d'une tige.
    L'échelle ne dépend ni du mouvement ni de la gravité choisie : une
    flèche deux fois plus longue est une force deux fois plus grande, d'une
    image à l'autre. La flèche ΣF est la somme vraie des forces, calculée
    par la simulation : les flèches d'une masse, mises bout à bout, mènent
    au bout de ΣF. Une très grande tension, au bas d'un grand balancement,
    peut sortir du cadre.

    Trois blocs accompagnent les flèches, chacun dans un coin, à 12 pixels
    des bords.

    - **Le tableau des forces**, en haut à gauche : une ligne par masse,
      une colonne par force, P, T₁, T₂ et ΣF, où T₁ est la force de la
      tige du pivot et T₂ celle de la tige 2. Chaque case donne la norme,
      en newtons, et l'orientation, en degrés, depuis la verticale
      descendante, dans le sens trigonométrique, comme les angles θ des
      réglages : le poids est à 0°. L'orientation d'une force nulle, à
      l'arrondi près, reste en blanc. Le tableau a une police à chasse
      fixe, Consolas, ou à défaut celle du système, à la taille de la
      police de la vue. Chaque valeur a une largeur et un nombre de
      décimales fixes, alignée à droite : aucun caractère ne change de
      place d'une image à l'autre. Une case vide, comme T₁ sur la masse 2,
      garde sa place. Tout le tableau a une seule couleur, celle de la
      légende : les couleurs des forces restent aux flèches.
    - **La légende**, en bas à gauche : une ligne par couleur, sa flèche
      et son nom.
    - **L'échelle et les axes**, en bas à droite, l'un au-dessus de
      l'autre. L'échelle est un segment de la longueur d'une force ronde,
      1, 2 ou 5 × 10ᵏ newtons, avec sa valeur. C'est la plus grande force
      ronde qui ne dépasse pas le poids de toutes les masses sous g₀. Elle
      est alignée à droite, une demi-ligne au-dessus des axes. Les axes
      donnent la convention des angles du tableau. Les demi-axes positifs,
      fléchés, se nomment x, vers la droite, et y, vers le haut ; les
      demi-axes négatifs sont plus pâles et plus fins. Au bout de chaque
      demi-axe, un angle de référence : 0° en bas, 90° à droite, 180° en
      haut, −90° à gauche. Un quart de cercle fléché, de 0° vers 90°,
      montre le sens positif. Chaque demi-axe mesure `AxisLength` pixels.
      La place de ce bloc ne dépend que de la taille de la vue.

    Le tableau change à chaque image. Il se dessine par
    `QPainter.drawText`, seize appels à deux masses : chaque case commence
    à une position fixe, comptée en caractères. Mesuré dans une image de
    900 × 900 pixels, il coûte 0,2 ms par image, sur 1,3 ms pour tout
    `paintState`. Les autres textes sont des `QStaticText` : chacun est mis
    en page une seule fois, puis redessiné tel quel à chaque image, plus
    vite qu'un `QPainter.drawText`, qui refait la mise en page à chaque
    appel. Le texte de l'échelle ne se refait que lorsque les masses
    changent, ou les paramètres régionaux de la vue, `QWidget.locale`. Les
    nombres suivent aussi ces paramètres régionaux. Les axes, leurs six
    textes compris, coûtent 0,1 ms par image : ils se redessinent à chaque
    image, sans cache.

    See Also:
        `QSimulationView`, `PendulumState`, `QPendulumPanel`.
    """

    # The colours of the drawing, on a dark background whatever the theme.
    BackgroundColor: Final[QColor] = QColor("#10141c")
    RodColor: Final[QColor] = QColor("#e8f0fa")
    PivotColor: Final[QColor] = QColor("#9fb8d6")
    EndMassColor: Final[QColor] = QColor("#ffb21e")
    """La couleur de la dernière masse et de sa trace."""
    WeightColor: Final[QColor] = QColor("#ff6b9a")
    """La couleur des poids."""
    TensionColor: Final[QColor] = QColor("#4ea8ff")
    """La couleur des forces des tiges."""
    NetForceColor: Final[QColor] = QColor("#f4f4f4")
    """La couleur des sommes des forces."""
    FadedOpacity: Final[float] = 0.3
    """L'opacité des masses quand les forces sont dessinées."""
    RodWidth: Final[float] = 3.0
    """L'épaisseur des tiges, en pixels, quand les forces sont cachées."""
    ForcesRodWidth: Final[float] = 1.5
    """L'épaisseur des tiges, en pixels, quand les forces sont dessinées : un trait fin, sous les flèches."""
    ForcesRodOpacity: Final[float] = 0.6
    """L'opacité des tiges quand les forces sont dessinées."""
    ArrowWidth: Final[float] = 1.5
    """L'épaisseur du trait des flèches, en pixels."""
    AxisLength: Final[float] = 36.0
    """La longueur de chaque demi-axe du système d'axes, en pixels."""
    TraceSeconds: Final[float] = 2.0
    """La durée de la trace, en secondes simulées."""
    TraceBands: Final[int] = 16
    """Le nombre de tronçons de la trace, chacun d'une couleur, de plus en plus proche du fond avec l'âge."""
    StandardGravity: Final[float] = 9.81
    """La gravité g₀ de l'échelle des flèches, en mètres par seconde carrée."""
    WeightArrowLength: Final[float] = 0.5
    """La longueur de la flèche du poids de toutes les masses, sous g₀, en longueurs de tige."""
    ReachShare: Final[float] = 0.46
    """La portée du pendule tendu, N longueurs de tige, en part du plus petit côté de la vue."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une vue vide, qui attend son premier instantané.

        Args:
            parent: Le widget parent.
        """
        super().__init__(PendulumState, parent)
        self.__traceVisible: bool = True
        self.__forcesVisible: bool = False
        # One opaque pen per band of the trace, newest first: the colour of the mass mixed with the background, at
        # three quarters for the newest band, which stays apart from the mass itself.
        self.__tracePens: list[QPen] = []
        for band in range(self.TraceBands):
            pen = QPen(_mixed(self.EndMassColor, self.BackgroundColor,
                              0.75 * (self.TraceBands - band) / self.TraceBands), 1.0)
            # Cosmetic: one pixel wide on the screen, whatever the transformation from metres to pixels.
            pen.setCosmetic(True)
            self.__tracePens.append(pen)
        # The texts of the legend, laid out once: a QStaticText keeps its layout from one image to the next.
        self.__legendTexts: list[QStaticText] = [
            QStaticText(text) for text in (self.tr("Weight P"), self.tr("Force of a rod T"),
                                           self.tr("Sum of the forces ΣF"))]
        # The names of the axes and the four reference angles, the same in every language.
        self.__axisTexts: dict[str, QStaticText] = {
            text: QStaticText(text) for text in ("x", "y", "0°", "90°", "180°", "−90°")}
        # The scale changes with the masses and the locale only: laid out again then. The key is the newtons of a
        # rod and the name of the locale it was written for.
        self.__scaleText: QStaticText = QStaticText()
        self.__scaleKey: tuple[float, str] = (math.nan, "")
        # The table of the forces, in a fixed-pitch font, every character as wide as the others: Consolas, asked by
        # its name, found even offscreen; else the fixed-pitch font of the system. At the size of the font of the view.
        self.__tableFont: QFont = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        if QFontDatabase.hasFamily("Consolas"):
            self.__tableFont.setFamily("Consolas")
        self.__tableFont.setPointSizeF(self.font().pointSizeF())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        palette = self.palette()
        palette.setColor(QPalette.ColorRole.Window, self.BackgroundColor)
        self.setPalette(palette)
        self.setAutoFillBackground(True)

    # ====== API display ======

    def isTraceVisible(self) -> bool:
        """Vrai si la trace de la dernière masse est dessinée.

        Par défaut : ``True``.
        """
        return self.__traceVisible

    @Slot(bool)
    def setTraceVisible(self, visible: bool) -> None:
        self.__traceVisible = visible
        self.update()

    def isForcesVisible(self) -> bool:
        """Vrai si les forces sur chaque masse sont dessinées, le pendule estompé.

        Par défaut : ``False``.
        """
        return self.__forcesVisible

    @Slot(bool)
    def setForcesVisible(self, visible: bool) -> None:
        self.__forcesVisible = visible
        self.update()

    def newtonsPerRod(self, state: PendulumState) -> float:
        """L'échelle des flèches pour les masses de *state* : la force, en newtons, d'une flèche longue d'une tige."""
        return float(state.mass.sum()) * self.StandardGravity / self.WeightArrowLength

    # ====== drawing ======

    @override
    def paintState(self, painter: QPainter, state: PendulumState) -> None:
        # 1. From metres to pixels: a square box centred on the pivot; the reach of the straight pendulum, N rods, is
        #    ReachShare of the smaller side: the half side of the box is the reach over
        #    twice that share. The arrows do not change it. y points up, as in the simulation.
        half = state.nodeCount * Pendulum.Length / (2.0 * self.ReachShare)
        viewport = QRectF(0.0, 0.0, float(self.width()), float(self.height()))
        scale = self._fitInView(painter, QRectF(-half, -half, 2.0 * half, 2.0 * half), viewport)

        # 2. The trace of the last mass over the last TraceSeconds, before smoothing is turned on: its pens are
        #    one pixel wide, opaque and not smoothed, the fast path even where the path crosses itself.
        history = state.history
        if self.__traceVisible and len(history.time) > 1:
            self.__paintTrace(painter, history.time, history.endX, history.endY)

        # 3. The pivot, then the pendulum. With the forces, the rods are thin and a little faded, under the arrows,
        #    and the masses more faded.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.PivotColor)
        painter.drawEllipse(QPointF(0.0, 0.0), 5.0 / scale, 5.0 / scale)
        points = [QPointF(0.0, 0.0)] + [QPointF(x, y) for x, y in state.position.tolist()]
        rodPen = QPen(self.RodColor, self.ForcesRodWidth if self.__forcesVisible else self.RodWidth,
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        rodPen.setCosmetic(True)
        painter.setPen(rodPen)
        painter.setOpacity(self.ForcesRodOpacity if self.__forcesVisible else 1.0)
        painter.drawPolyline(points)
        painter.setOpacity(self.FadedOpacity if self.__forcesVisible else 1.0)
        painter.setPen(Qt.PenStyle.NoPen)
        for index, point in enumerate(points[1:]):
            painter.setBrush(self.EndMassColor if index == state.nodeCount - 1 else self.RodColor)
            painter.drawEllipse(point, 9.0 / scale, 9.0 / scale)
        painter.setOpacity(1.0)

        # 4. The forces: the arrows, then, in pixels, the table top left, the legend bottom left, and bottom right
        #    the axes with the scale above them.
        if self.__forcesVisible:
            self.__paintForces(painter, state)
            self.__paintTable(painter, state)
            self.__paintLegend(painter)
            axesTop = self.__paintAxes(painter)
            self.__paintScale(painter, state, scale, axesTop)

    # ====== events ======

    @override
    def sizeHint(self) -> QSize:
        return QSize(520, 520)

    # ====== private ======

    def __paintTrace(self, painter: QPainter, time: np.ndarray, x: np.ndarray, y: np.ndarray) -> None:
        """Dessine la trace, du tronçon le plus ancien au plus récent, chacun de sa couleur."""
        last = float(time[-1])
        bandSeconds = self.TraceSeconds / self.TraceBands
        # The first sample of each band, oldest first: band b starts at the age of TraceBands - b band durations.
        starts = np.searchsorted(time, last - bandSeconds * np.arange(self.TraceBands, 0, -1)).tolist()
        # A comprehension: QPainter draws from a list of QPointF, never from a numpy array.
        first = starts[0]
        points = [QPointF(px, py) for px, py in zip(x[first:].tolist(), y[first:].tolist())]
        for band, (start, end) in enumerate(zip(starts, starts[1:] + [len(time)])):
            # Each band ends on the first point of the next one: the trace has no gap.
            segment = points[start - first:end - first + 1]
            if len(segment) > 1:
                painter.setPen(self.__tracePens[self.TraceBands - 1 - band])
                painter.drawPolyline(segment)

    def __paintForces(self, painter: QPainter, state: PendulumState) -> None:
        """Dessine les flèches des forces de chaque masse, puis laisse le peintre en pixels."""
        metresPerNewton = Pendulum.Length / self.newtonsPerRod(state)
        # The arrows are drawn in pixels: their heads keep their size whatever the scale.
        toPixels = painter.transform()
        painter.resetTransform()
        # A loop over the masses, two at most: three or four arrows each, the sum last, over the others.
        for index, (x, y) in enumerate(state.position.tolist()):
            forces = [(state.weight[index], self.WeightColor), (state.pullAbove[index], self.TensionColor)]
            if index < state.nodeCount - 1:
                forces.append((state.pullBelow[index], self.TensionColor))
            forces.append((state.netForce[index], self.NetForceColor))
            start = toPixels.map(QPointF(x, y))
            for (fx, fy), color in forces:
                end = toPixels.map(QPointF(x + fx * metresPerNewton, y + fy * metresPerNewton))
                _paintArrow(painter, start, end, color, self.ArrowWidth)

    def __paintScale(self, painter: QPainter, state: PendulumState, scale: float, axesTop: float) -> None:
        """Dessine l'échelle, alignée à droite, au-dessus de *axesTop* : la valeur d'une force ronde, son segment dessous."""
        newtonsPerRod = self.newtonsPerRod(state)
        force = _roundForce(self.WeightArrowLength * newtonsPerRod)
        # Its text changes only with the masses and the locale: laid out again only then.
        locale = self.locale()
        if (newtonsPerRod, locale.name()) != self.__scaleKey:
            self.__scaleKey = (newtonsPerRod, locale.name())
            self.__scaleText.setText(f"{locale.toString(force, 'g', 3)} N")
        # The segment, right-aligned, with a tick at each end; scale is the number of pixels of a metre.
        right = self.width() - 12.0
        left = right - force / newtonsPerRod * Pendulum.Length * scale
        metrics = painter.fontMetrics()
        y = axesTop - metrics.height() / 2.0 - 4.0
        top = y - 5.0 - metrics.height()
        painter.setPen(QPen(self.PivotColor, 2.0))
        painter.drawLine(QPointF(left, y), QPointF(right, y))
        painter.drawLine(QPointF(left, y - 4.0), QPointF(left, y + 4.0))
        painter.drawLine(QPointF(right, y - 4.0), QPointF(right, y + 4.0))
        painter.drawStaticText(QPointF(right - metrics.horizontalAdvance(self.__scaleText.text()), top),
                               self.__scaleText)

    def __paintTable(self, painter: QPainter, state: PendulumState) -> None:
        """Dessine le tableau des forces, en haut à gauche : une ligne par masse, une case par force."""
        painter.setFont(self.__tableFont)
        metrics = painter.fontMetrics()
        character = metrics.horizontalAdvance("0")
        decimalPoint = self.locale().decimalPoint()
        nodeCount = state.nodeCount
        # The columns P, T1, T2 with two masses, then ΣF. A missing force leaves its cell empty: every cell keeps its
        # place, at a fixed number of characters. The symbol and the values are placed apart: a subscript may come
        # from another font, of another width. A loop over the masses, two at most.
        painter.setPen(self.PivotColor)
        for index in range(nodeCount):
            cells = [(0, "P", state.weight[index]), (index + 1, ("T₁", "T₂")[index], state.pullAbove[index])]
            if index < nodeCount - 1:
                cells.append((index + 2, "T₂", state.pullBelow[index]))
            cells.append((nodeCount + 1, "ΣF", state.netForce[index]))
            baseline = 12.0 + metrics.ascent() + index * (metrics.height() + 2.0)
            painter.drawText(QPointF(12.0, baseline), ("m₁", "m₂")[index])
            for column, symbol, (fx, fy) in cells:
                x = 12.0 + (_TableLabelCharacters + column * _TableCellCharacters) * character
                painter.drawText(QPointF(x, baseline), symbol)
                painter.drawText(QPointF(x + _TableSymbolCharacters * character, baseline),
                                 _forceText(float(fx), float(fy), decimalPoint))
        painter.setFont(self.font())

    def __paintLegend(self, painter: QPainter) -> None:
        """Dessine la légende, en bas à gauche : une ligne par couleur, sa flèche puis son nom."""
        # Row r is centred on its arrow; a static text is placed by its top left corner, half an ascent and a pixel
        # above that centre.
        metrics = painter.fontMetrics()
        lineHeight = metrics.height() + 4.0
        top = self.height() - 12.0 - len(self.__legendTexts) * lineHeight
        colors = (self.WeightColor, self.TensionColor, self.NetForceColor)
        for row, (text, color) in enumerate(zip(self.__legendTexts, colors)):
            y = top + row * lineHeight + metrics.ascent() / 2.0 + 1.0
            _paintArrow(painter, QPointF(12.0, y), QPointF(40.0, y), color, self.ArrowWidth)
            painter.setPen(self.PivotColor)
            painter.drawStaticText(QPointF(48.0, top + row * lineHeight), text)

    def __paintAxes(self, painter: QPainter) -> float:
        """Dessine le système d'axes, en bas à droite : les axes x et y, les quatre angles de référence, le sens positif.

        Returns:
            L'ordonnée, en pixels, du haut de son texte le plus haut, « 180° ».
        """
        metrics = painter.fontMetrics()
        height = metrics.height()
        a = self.AxisLength
        # The centre: the angle 90° on the right and the angle 0° at the bottom stay 12 pixels inside the view.
        cx = self.width() - 12.0 - metrics.horizontalAdvance("90°") - 4.0 - a
        cy = self.height() - 12.0 - height - 2.0 - a
        centre = QPointF(cx, cy)
        # The negative half-axes, thin and pale, without a head; the positive ones, arrows.
        painter.setPen(QPen(_mixed(self.PivotColor, self.BackgroundColor, 0.5), 1.0))
        painter.drawLine(QPointF(cx - a, cy), centre)
        painter.drawLine(centre, QPointF(cx, cy + a))
        _paintArrow(painter, centre, QPointF(cx + a, cy), self.PivotColor, self.ArrowWidth)
        _paintArrow(painter, centre, QPointF(cx, cy - a), self.PivotColor, self.ArrowWidth)
        # The positive sense of the angles: a quarter of a circle from 0°, at the bottom, to 90°, on the right, its
        # head pointing up. Qt counts the arc from 3 o'clock, counterclockwise, in sixteenths of a degree.
        radius = a / 2.0
        painter.setPen(QPen(self.PivotColor, 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(cx - radius, cy - radius, 2.0 * radius, 2.0 * radius), 270 * 16, 80 * 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.PivotColor)
        painter.drawPolygon(QPolygonF([QPointF(cx + radius, cy - 1.0), QPointF(cx + radius - 3.0, cy + 5.0),
                                       QPointF(cx + radius + 3.0, cy + 5.0)]))
        # The names beside the positive arrows, the angles beyond the four ends.
        top = cy - a - 2.0 - height
        places = {"x": (cx + a - metrics.horizontalAdvance("x") - 2.0, cy - height - 3.0),
                  "y": (cx + 6.0, cy - a),
                  "90°": (cx + a + 4.0, cy - height / 2.0),
                  "−90°": (cx - a - 4.0 - metrics.horizontalAdvance("−90°"), cy - height / 2.0),
                  "180°": (cx - metrics.horizontalAdvance("180°") / 2.0, top),
                  "0°": (cx - metrics.horizontalAdvance("0°") / 2.0, cy + a + 2.0)}
        painter.setPen(self.PivotColor)
        for text, (x, y) in places.items():
            painter.drawStaticText(QPointF(x, y), self.__axisTexts[text])
        return top


_TableLabelCharacters: Final[int] = 3
"""La largeur, en caractères, du nom de la masse en tête de chaque ligne du tableau, « m₁ » et une espace."""
_TableSymbolCharacters: Final[int] = 2
"""La largeur, en caractères, du symbole d'une force dans sa case, « P », « T₁ » ou « ΣF »."""
_TableCellCharacters: Final[int] = 20
"""La largeur, en caractères, d'une case du tableau : le symbole, ses valeurs entre crochets, une espace."""


def _forceText(fx: float, fy: float, decimalPoint: str) -> str:
    """Les valeurs d'une case du tableau, « [  19,6 N,  -12°] » : 17 caractères, jusqu'à 9999,9 N.

    La norme, en newtons, tient sur 6 caractères, avec une décimale ;
    l'orientation, en degrés entiers, sur 5, signe compris. Chacune est
    alignée à droite. Au-delà de 9999,9 N, la norme prend plus de place et
    la case s'élargit : seuls des réglages extrêmes y mènent. Une masse de
    0,5 kg qui retient une masse de 5 kg sous 30 m/s², lâchées à 120° et
    120°, subit près de 20 000 N en une minute. L'orientation se mesure
    depuis la verticale descendante, dans le sens trigonométrique, dans
    ]−180°, 180°]. Celle d'une force nulle à l'arrondi près reste en blanc :
    elle n'aurait pas de sens.
    """
    norm = math.hypot(fx, fy)
    if norm < 0.05:
        angle = 6 * " "
    else:
        # From (0, -1), counterclockwise: atan2 of the x and the -y of the force. A rounding to -180 is shown as 180.
        degrees = round(math.degrees(math.atan2(fx, -fy)))
        angle = f"{degrees + 360 if degrees <= -180 else degrees:5d}°"
    return f"[{norm:6.1f}".replace(".", decimalPoint) + f" N,{angle}]"


def _roundForce(limit: float) -> float:
    """La plus grande force ronde, 1, 2 ou 5 × 10ᵏ newtons, qui ne dépasse pas *limit*, strictement positive."""
    power = 10.0 ** math.floor(math.log10(limit))
    return next(mantissa * power for mantissa in (5.0, 2.0, 1.0) if mantissa * power <= limit)


def _mixed(first: QColor, second: QColor, weight: float) -> QColor:
    """La couleur opaque faite de *weight* de *first* et de 1 − *weight* de *second*."""
    return QColor.fromRgbF(*(weight * a + (1.0 - weight) * b for a, b in zip(first.getRgbF()[:3],
                                                                               second.getRgbF()[:3])))


def _paintArrow(painter: QPainter, start: QPointF, end: QPointF, color: QColor, width: float) -> None:
    """Dessine une flèche de *start* à *end*, en pixels, d'un trait de *width* pixels, sa pointe pleine ; rien si elle
    fait moins d'un pixel."""
    dx, dy = end.x() - start.x(), end.y() - start.y()
    length = math.hypot(dx, dy)
    if length < 1.0:
        return
    painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    # The head: 10 pixels long at most, and never longer than half the arrow.
    head = min(10.0, length / 2.0)
    ux, uy = dx / length, dy / length
    base = QPointF(end.x() - head * ux, end.y() - head * uy)
    painter.drawLine(start, base)
    painter.setBrush(color)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon(QPolygonF([end, QPointF(base.x() - 0.45 * head * uy, base.y() + 0.45 * head * ux),
                                   QPointF(base.x() + 0.45 * head * uy, base.y() - 0.45 * head * ux)]))
