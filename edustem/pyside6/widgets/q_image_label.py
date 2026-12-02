"""Afficher une image qui s'adapte au rectangle de son widget.

`QImageLabel` affiche un `QPixmap` comme un `QLabel`, mais il le met à l'échelle sans le déformer,
suit le redimensionnement de la fenêtre et reste net sur les écrans à haute densité.

Dépendances locales : aucune.
"""

from __future__ import annotations

import enum
import math
from typing import Final, overload, override

from PySide6.QtCore import Property, QRectF, QSize, QSizeF, Qt, Signal, Slot
from PySide6.QtGui import QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QFrame, QStyle, QWidget


class QImageLabel(QFrame):
    """Widget qui affiche une image mise à l'échelle de son rectangle, sans la déformer.

    `QLabel` affiche une image à sa taille d'origine. Si son rectangle est trop petit, l'image est
    coupée ; avec `QLabel.setScaledContents`, elle remplit le rectangle mais se déforme. De plus,
    sa taille minimale est celle de l'image : une grande image empêche la fenêtre de rétrécir.
    `QImageLabel` règle ces trois défauts. Il s'emploie comme un `QLabel` : on le place dans un
    layout et on lui donne une image par `setPixmap`. L'image suit ensuite la taille du label,
    sans code de plus.

    Le label garde l'image d'origine et ne la modifie jamais : `pixmap` la rend telle qu'elle a
    été donnée. Chaque fois qu'il se peint, il calcule la place de l'image dans son rectangle. Une
    image réduite est peinte depuis une copie à la bonne taille, gardée en cache tant que cette
    place ne change pas. Une image agrandie est peinte directement depuis l'original : l'agrandir
    d'avance n'ajouterait aucun détail.

    .. rubric:: Mise à l'échelle

    `scaleMode` décide de ce que fait l'image quand le rectangle du label ne lui convient pas. Le
    rectangle est celui du contenu, sans le cadre ni les marges (`QWidget.contentsRect`).

    .. list-table::
       :header-rows: 1
       :widths: 20 20 60

       * - Mode
         - Proportions
         - Effet
       * - `ScaleMode.Natural`
         - conservées
         - L'image garde sa taille. Ce qui dépasse est coupé.
       * - `ScaleMode.ShrinkToFit`
         - conservées
         - L'image rétrécit pour tenir dans le rectangle, sans jamais grandir. C'est le défaut.
       * - `ScaleMode.Fit`
         - conservées
         - L'image grandit ou rétrécit pour tenir dans le rectangle.
       * - `ScaleMode.Fill`
         - conservées
         - L'image couvre tout le rectangle. Ce qui dépasse d'un côté est coupé.
       * - `ScaleMode.Stretch`
         - perdues
         - L'image remplit exactement le rectangle, comme avec `QLabel.setScaledContents`.

    `alignment` place l'image dans le rectangle, au centre par défaut, et non à gauche comme dans
    `QLabel` : en `ScaleMode.Natural`, c'est donc le centre d'une grande image qui se voit. Avec
    `ScaleMode.Fill`, il
    choisit aussi la partie gardée : `Qt.AlignmentFlag.AlignTop` garde le haut de l'image.
    `imageRect` donne le rectangle où l'image est peinte.

    .. rubric:: Qualité de la mise à l'échelle

    `transformationMode` choisit comment les pixels de l'image deviennent ceux de l'écran. Par
    défaut, `Qt.TransformationMode.SmoothTransformation` mélange les pixels voisins : une photo
    ou une carte de champ reste douce. `Qt.TransformationMode.FastTransformation` reprend le
    pixel le plus proche : chaque cellule d'une grille de simulation agrandie reste un carré net,
    sans flou entre les cellules. Avec un facteur d'agrandissement non entier, les cellules n'ont
    pas toutes la même taille, à un pixel près. Un rectangle du contenu multiple de la taille de
    l'image les rend égales : sans cadre ni marges, c'est la taille du label
    (`QWidget.setFixedSize`). Le facteur compte en pixels physiques : à un rapport d'écran non
    entier, comme 1,25, un facteur 6 en pixels logiques en donne 7,5, et l'égalité se perd.

    Changer d'image à chaque pas d'une simulation coûte peu. Une image agrandie est peinte
    directement depuis l'original, sans copie. Une image réduite est recopiée une fois à la
    bonne taille, puis gardée jusqu'au prochain changement d'image ou de taille.

    .. rubric:: Taille et mise en page

    La politique de taille est `QSizePolicy.Policy.Preferred` dans les deux directions, comme celle
    de `QLabel`. `sizeHint` annonce la taille de l'image, cadre et marges compris. Une fenêtre qui
    ne contient qu'une grande image s'ouvre donc à sa taille, que Qt borne aux deux tiers de
    l'écran. Une petite image, comme une grille de 40 × 30 cellules, donne un petit label : on
    l'agrandit avec `QWidget.setMinimumSize` ou par le layout, en `ScaleMode.Fit`, `ScaleMode.Fill`
    ou `ScaleMode.Stretch`. Avec le mode par défaut, `ScaleMode.ShrinkToFit`, le label grandit,
    mais pas l'image.

    `minimumSizeHint` est la taille de l'image seulement avec `ScaleMode.Natural`, car l'image ne
    rétrécit pas. Avec les autres modes, c'est une petite taille fixe : une grande image n'empêche
    plus la fenêtre de rétrécir.

    Avec `ScaleMode.Fit`, la hauteur du label suit sa largeur (`heightForWidth`), pour garder les
    proportions de l'image sans bandes vides au-dessus et au-dessous. Les layouts de Qt en tiennent
    compte. Un `QVBoxLayout` donne pourtant au label toute la hauteur qui reste libre, et l'image
    s'y centre entre deux bandes : un ressort sous le label les retire. ::

        column.addWidget(imageLabel)
        column.addStretch(1)

    Une fenêtre de premier niveau, elle, ne règle pas sa hauteur sur sa largeur. Trop basse,
    elle réduit l'image à sa hauteur, entre deux bandes vides à gauche et à droite ; seul
    l'utilisateur, ou un `QWidget.resize`, lui donne la hauteur voulue.

    .. rubric:: Écrans à haute densité

    Un écran à haute densité compte plusieurs pixels physiques par pixel logique, comme deux sur un
    écran Retina. Le label met l'image à l'échelle en pixels physiques, au rapport de l'écran où
    il s'affiche (`QWidget.devicePixelRatioF`), et refait sa copie réduite quand ce rapport change,
    par exemple quand la fenêtre passe sur un autre écran. Une image assez grande reste donc nette.

    La taille d'une image se compte en pixels logiques. Une image sans rapport mesure autant de
    pixels logiques qu'elle a de pixels : sur un écran de rapport 2, chacun de ses pixels en
    couvre quatre, et elle paraît floue. Aucun mode ne la ramène d'office à sa taille en pixels
    physiques. Pour une image nette, on fournit deux fois plus de
    pixels et on lui donne le rapport 2 (`QPixmap.setDevicePixelRatio`) : ::

        pixmap = QPixmap("field@2x.png")    # 1600 × 1200 pixels
        pixmap.setDevicePixelRatio(2.0)     # 800 × 600 pixels logiques
        imageLabel.setPixmap(pixmap)

    See Also:
        `QLabel`, `QPixmap`, `QLatexLabel`.
    """

    class ScaleMode(enum.IntEnum):
        """Ce que fait l'image quand le rectangle du label ne convient pas à sa taille."""

        Natural = 0
        """L'image garde sa taille. Ce qui dépasse est coupé."""
        ShrinkToFit = 1
        """L'image rétrécit pour tenir dans le rectangle, sans jamais grandir. Ses proportions sont conservées."""
        Fit = 2
        """L'image grandit ou rétrécit pour tenir dans le rectangle. Ses proportions sont conservées."""
        Fill = 3
        """L'image couvre tout le rectangle, et ce qui dépasse est coupé. Ses proportions sont conservées."""
        Stretch = 4
        """L'image remplit exactement le rectangle. Ses proportions sont perdues."""

    pixmapChanged = Signal()
    """Émis quand l'image change, par `setPixmap` ou `clear`."""
    scaleModeChanged = Signal(ScaleMode, arguments=["mode"])
    """Émis quand le mode de mise à l'échelle change.

    Args:
        mode: Le nouveau mode.
    """
    transformationModeChanged = Signal(Qt.TransformationMode, arguments=["mode"])
    """Émis quand la qualité de la mise à l'échelle change.

    Args:
        mode: Le nouveau mode de transformation.
    """
    alignmentChanged = Signal(Qt.AlignmentFlag, arguments=["alignment"])
    """Émis quand la position de l'image dans le label change.

    Args:
        alignment: Le nouvel alignement.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, pixmap: QPixmap | None = None, parent: QWidget | None = None) -> None: ...

    def __init__(self, pixmap: QPixmap | QWidget | None = None, parent: QWidget | None = None) -> None:
        """Construit un label qui affiche *pixmap*, ou un label vide quand le parent vient seul.

        Comme `QLabel`, le constructeur a deux formes : ``QImageLabel(parent)`` et
        ``QImageLabel(pixmap, parent)``. Un premier argument qui est un widget est le parent.
        ``None`` en premier argument ne donne aucune image : ``QImageLabel(None)`` est un label
        vide, sans parent.

        Args:
            pixmap: L'image à afficher, ou ``None`` pour un label vide.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if isinstance(pixmap, QWidget):  # QImageLabel(parent), as QLabel(parent)
            if parent is not None:
                raise TypeError("QImageLabel(parent) prend le parent seul")
            pixmap, parent = None, pixmap
        super().__init__(parent)
        self.__pixmap: QPixmap = QPixmap()
        self.__scaleMode: QImageLabel.ScaleMode = QImageLabel.ScaleMode.ShrinkToFit
        self.__transformation: Qt.TransformationMode = Qt.TransformationMode.SmoothTransformation
        self.__alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter
        self.__cache: QPixmap | None = None
        self.__cacheKey: tuple[int, int, float, Qt.TransformationMode] | None = None
        if pixmap is not None:
            self.setPixmap(pixmap)

    # ====== API contenu ======

    def pixmap(self) -> QPixmap:
        """L'image d'origine, telle que donnée à `setPixmap`, jamais mise à l'échelle.

        Par défaut : un `QPixmap` nul.
        """
        return QPixmap(self.__pixmap)

    @Slot(QPixmap)
    def setPixmap(self, pixmap: QPixmap) -> None:
        """Change l'image affichée.

        Le label garde l'image d'origine. Un `QPixmap` nul vide le label, comme `clear`.

        Args:
            pixmap: La nouvelle image.
        """
        pixmap = QPixmap(pixmap)
        if pixmap.cacheKey() == self.__pixmap.cacheKey():
            return
        if pixmap.isNull() and self.__pixmap.isNull():
            return
        self.__pixmap = pixmap
        self.__cache = self.__cacheKey = None
        self.updateGeometry()
        self.update()
        self.pixmapChanged.emit()

    @Slot()
    def clear(self) -> None:
        """Vide le label."""
        self.setPixmap(QPixmap())

    def hasPixmap(self) -> bool:
        """Vrai si le label affiche une image."""
        return not self.__pixmap.isNull()

    # ====== API disposition ======

    def scaleMode(self) -> QImageLabel.ScaleMode:
        """Ce que fait l'image quand le rectangle du label ne convient pas à sa taille.

        Par défaut : `ScaleMode.ShrinkToFit`.
        """
        return self.__scaleMode

    @Slot(ScaleMode)
    def setScaleMode(self, mode: QImageLabel.ScaleMode) -> None:
        """Choisit ce que fait l'image quand le rectangle du label ne convient pas à sa taille.

        Args:
            mode: Le nouveau mode.

        Raises:
            ValueError: Si *mode* n'est pas une valeur de `ScaleMode`.
        """
        mode = QImageLabel.ScaleMode(mode)
        if mode != self.__scaleMode:
            self.__scaleMode = mode
            self.updateGeometry()
            self.update()
            self.scaleModeChanged.emit(mode)

    def transformationMode(self) -> Qt.TransformationMode:
        """La qualité de la mise à l'échelle : lissée, ou rapide et sans lissage.

        Par défaut : `Qt.TransformationMode.SmoothTransformation`.
        """
        return self.__transformation

    @Slot(Qt.TransformationMode)
    def setTransformationMode(self, mode: Qt.TransformationMode) -> None:
        mode = Qt.TransformationMode(mode)
        if mode != self.__transformation:
            self.__transformation = mode
            self.__cache = self.__cacheKey = None
            self.update()
            self.transformationModeChanged.emit(mode)

    def alignment(self) -> Qt.AlignmentFlag:
        """La position de l'image dans le rectangle du label.

        Seuls comptent les drapeaux horizontaux (gauche, droite, centre) et verticaux (haut, bas,
        centre). En écriture de droite à gauche (`QWidget.layoutDirection`), la gauche et la
        droite s'inversent, comme dans tout widget de Qt, sauf avec
        `Qt.AlignmentFlag.AlignAbsolute`.

        Par défaut : `Qt.AlignmentFlag.AlignCenter`.
        """
        return self.__alignment

    @Slot(Qt.AlignmentFlag)
    def setAlignment(self, alignment: Qt.AlignmentFlag) -> None:
        alignment = Qt.AlignmentFlag(alignment)
        if alignment != self.__alignment:
            self.__alignment = alignment
            self.update()
            self.alignmentChanged.emit(alignment)

    # ====== API état ======

    def imageRect(self) -> QRectF:
        """Le rectangle où l'image est peinte, en pixels logiques, dans les coordonnées du label.

        Avec `ScaleMode.Natural` et `ScaleMode.Fill`, il peut déborder du rectangle du contenu :
        la partie qui déborde n'est pas peinte. Sans image, ou si le rectangle du contenu est
        vide, c'est un rectangle vide.
        """
        placement = self.__placement()
        return QRectF() if placement is None else placement

    # ====== Dimensions ======

    @override
    def sizeHint(self) -> QSize:
        """La taille logique de l'image, cadre et marges compris.

        Sans image, ce sont le cadre et les marges seuls.
        """
        natural = self.__naturalSize()
        return QSize(math.ceil(natural.width()), math.ceil(natural.height())) + self.__marginsSize()

    @override
    def minimumSizeHint(self) -> QSize:
        """La plus petite taille utile du label.

        Avec `ScaleMode.Natural`, ou sans image, c'est `sizeHint`. Avec les autres modes, c'est une
        petite taille fixe, de 12 pixels au plus de chaque côté, car l'image rétrécit pour tenir.
        """
        hint = self.sizeHint()
        if self.__scaleMode == QImageLabel.ScaleMode.Natural or not self.hasPixmap():
            return hint
        margins = self.__marginsSize()
        content = hint - margins
        return QSize(min(content.width(), self._MinimumContent),
                     min(content.height(), self._MinimumContent)) + margins

    @override
    def hasHeightForWidth(self) -> bool:
        """Vrai avec `ScaleMode.Fit` quand le label affiche une image.

        La hauteur du label suit alors sa largeur, pour garder les proportions de l'image dans un
        layout.
        """
        return self.__scaleMode == QImageLabel.ScaleMode.Fit and self.hasPixmap()

    @override
    def heightForWidth(self, width: int) -> int:
        """La hauteur qui garde les proportions de l'image pour la largeur *width*.

        La largeur reçue et la hauteur rendue comptent le cadre et les marges. Sans
        `ScaleMode.Fit` ou sans image, c'est la réponse de `QWidget`, ``-1``.
        """
        natural = self.__naturalSize()
        if not self.hasHeightForWidth() or natural.width() <= 0:
            return super().heightForWidth(width)
        margins = self.contentsMargins()
        available = max(0, width - margins.left() - margins.right())
        return margins.top() + margins.bottom() + math.ceil(available * natural.height() / natural.width())

    # ====== Événements Qt ======

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        rect = self.__placement()
        if rect is None:
            return
        with QPainter(self) as painter:
            painter.setClipRect(self.contentsRect())
            scaled = self.__reducedPixmap(rect.width(), rect.height())
            if scaled is not None:
                painter.drawPixmap(rect.topLeft(), scaled)
                return
            # Enlarging adds no detail: the painter scales the source, with no oversized cache.
            smooth = self.__transformation == Qt.TransformationMode.SmoothTransformation
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, smooth)
            painter.drawPixmap(rect, self.__pixmap, QRectF(self.__pixmap.rect()))

    # ====== Propriétés Qt ======

    imagePixmap = Property(QPixmap, pixmap, setPixmap, notify=pixmapChanged)
    imageScaleMode = Property(int, scaleMode, setScaleMode, notify=scaleModeChanged)
    imageTransformationMode = Property(Qt.TransformationMode, transformationMode, setTransformationMode,
                                       notify=transformationModeChanged)
    imageAlignment = Property(Qt.AlignmentFlag, alignment, setAlignment, notify=alignmentChanged)

    # ====== Privé ======

    _MinimumContent: Final[int] = 12
    """Le côté du plus petit contenu utile, en pixels, quand l'image peut rétrécir."""

    def __naturalSize(self) -> QSizeF:
        """La taille logique de l'image : sa taille en pixels divisée par son rapport."""
        return self.__pixmap.deviceIndependentSize()

    def __marginsSize(self) -> QSize:
        margins = self.contentsMargins()
        return QSize(margins.left() + margins.right(), margins.top() + margins.bottom())

    def __placement(self) -> QRectF | None:
        """Le rectangle où peindre l'image, en pixels logiques ; `None` s'il n'y a rien à peindre."""
        natural = self.__naturalSize()
        area = QRectF(self.contentsRect())
        if self.__pixmap.isNull() or natural.isEmpty() or area.isEmpty():
            return None
        mode = self.__scaleMode
        if mode == QImageLabel.ScaleMode.Stretch:
            return area
        widthRatio, heightRatio = area.width() / natural.width(), area.height() / natural.height()
        if mode == QImageLabel.ScaleMode.Natural:
            scale = 1.0
        elif mode == QImageLabel.ScaleMode.ShrinkToFit:
            scale = min(1.0, widthRatio, heightRatio)
        elif mode == QImageLabel.ScaleMode.Fit:
            scale = min(widthRatio, heightRatio)
        else:
            scale = max(widthRatio, heightRatio)
        width, height = natural.width() * scale, natural.height() * scale
        alignment = QStyle.visualAlignment(self.layoutDirection(), self.__alignment)
        x, y = area.x(), area.y()
        if alignment & Qt.AlignmentFlag.AlignRight:
            x += area.width() - width
        elif alignment & Qt.AlignmentFlag.AlignHCenter:
            x += (area.width() - width) / 2
        if alignment & Qt.AlignmentFlag.AlignBottom:
            y += area.height() - height
        elif alignment & Qt.AlignmentFlag.AlignVCenter:
            y += (area.height() - height) / 2
        return QRectF(x, y, width, height)

    def __reducedPixmap(self, width: float, height: float) -> QPixmap | None:
        """L'image réduite à cette taille logique, au rapport de l'écran, gardée en cache.

        `None` quand l'image n'est réduite dans aucune direction : la peindre telle quelle suffit.
        """
        ratio = self.devicePixelRatioF()
        source = self.__pixmap
        key = (max(1, round(width * ratio)), max(1, round(height * ratio)), ratio, self.__transformation)
        if key[0] >= source.width() and key[1] >= source.height():
            return None
        if self.__cache is None or self.__cacheKey != key:
            scaled = source.scaled(key[0], key[1], Qt.AspectRatioMode.IgnoreAspectRatio, self.__transformation)
            scaled.setDevicePixelRatio(ratio)
            self.__cache, self.__cacheKey = scaled, key
        return self.__cache
