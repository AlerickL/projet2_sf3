"""Prendre la couleur d'un pixel n'importe où à l'écran.

`QScreenColorPicker` est une pipette. Elle fige l'écran, suit le pointeur avec un réticule et
une loupe, puis rend la couleur du pixel choisi. Les widgets de couleur, `QColorBox` et
`QColorEdit`, s'en servent pour leur commande de pipette. Elle s'emploie aussi seule, lancée
par un bouton ou un raccourci.

`EyedropperButton` choisit la forme de cette commande dans les widgets de couleur.

Dépendances locales : aucune. Le module n'importe que PySide6.
"""

from __future__ import annotations

import math
from enum import Enum
from typing import ClassVar, Final, override

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer, Signal, Slot
from PySide6.QtGui import (QClipboard, QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QImage, QKeyEvent, QMouseEvent,
                           QPainter, QPainterPath, QPaintEvent, QPalette, QPen, QPixmap, QScreen, QWheelEvent)
from PySide6.QtWidgets import QApplication, QFrame, QStyle, QStyleOptionFrame, QWidget


class QScreenColorPicker(QObject):
    """Pipette qui prend la couleur d'un pixel n'importe où à l'écran.

    Un choix de couleur par valeurs ne suffit pas pour reprendre une couleur déjà affichée :
    celle d'une image, d'un graphique ou d'une autre application. Il faut la lire à l'écran.
    `QScreenColorPicker` le fait, sur tous les écrans à la fois. Ce n'est pas un widget mais un
    `QObject` : il n'a rien à placer dans un layout. `start` lance une prise, et le signal
    `colorSelected` livre la couleur choisie : ::

        picker = QScreenColorPicker(window)
        picker.colorSelected.connect(lambda color: label.setText(color.name()))
        button.clicked.connect(picker.start)

    `QColorBox` et `QColorEdit` ont déjà chacun leur pipette, qu'ils lancent par leur commande.
    Leur fonction `QColorBox.screenColorPicker` la rend, pour la régler sans en créer une autre.

    .. rubric:: Déroulement d'une prise

    `start` rend la main aussitôt et émet `activeChanged`. La pipette attend ensuite un court
    instant, le temps que l'appelant se redessine, puis capture chaque écran. Une fenêtre sans
    bord recouvre alors chaque écran de sa capture : l'écran paraît figé, et ce qui bouge
    derrière ne change pas la couleur. Le pointeur disparaît, remplacé par un réticule : deux
    lignes qui traversent l'écran, dégagées autour du pixel visé. Un panneau suit le réticule.

    Pendant la prise, `isActive` est vrai, et `currentColorChanged` suit la couleur proposée,
    `currentColor` : celle que la prise retiendrait.

    La prise se termine de deux façons. Retenir la couleur, par un clic gauche, Entrée ou
    `select`, l'ajoute à l'historique et émet `colorSelected`. Abandonner, par Échap, un clic
    droit ou `cancel`, émet `canceled`. Passer à une autre fenêtre, avec Alt+Tab, abandonne
    aussi. Dans les deux cas, les fenêtres de la pipette se ferment, puis
    `activeChanged` est émis. Si aucun écran ne se capture, la prise est abandonnée aussitôt.

    .. rubric:: La couleur prise

    La couleur se lit dans la capture, en pixels de l'écran, et non en pixels logiques : à une
    échelle d'affichage de 150 %, chaque pixel de l'écran se vise. La couleur prise est toujours
    opaque.

    `sampleSize` fait la moyenne d'une petite zone autour du pixel visé, utile sur une image
    bruitée ou tramée. Une taille impaire moyenne un carré de ce côté, et ``1``, le défaut,
    prend le pixel seul. Une taille paire moyenne un disque de ce rayon : les pixels dont le
    centre est à cette distance au plus. `sampleShape` donne la forme. La zone est rognée aux
    bords de l'écran.

    `setReferenceColor` donne la couleur qu'une prise remplacerait, en général la couleur
    actuelle du widget qui lance la pipette. Le panneau la montre à côté de la couleur visée,
    avec leur contraste. La référence permet aussi de ne prendre qu'une partie de la couleur
    (`PickMode`). Avec Alt, la prise retient la teinte seule ; la saturation et la luminosité
    restent celles de la référence. Avec Ctrl, elle retient la luminosité seule. Sans
    référence, Alt et Ctrl prennent toute la couleur. Un gris n'a pas de teinte : avec Alt sur
    un gris, la référence est gardée telle quelle.

    .. rubric:: Le panneau

    Le panneau se place à côté du réticule, décalé pour ne pas le cacher. Près d'un bord, il
    passe de l'autre côté. De haut en bas, il montre :

    - la couleur de référence et la couleur proposée, côte à côte, chacune avec son code ;
      sans référence, la seconde seule ;
    - la loupe : les pixels voisins, grossis `zoom` fois, la zone moyennée encadrée au centre ;
    - le widget d'aperçu, s'il y en a un (`previewWidget`) ;
    - la couleur écrite par `_colorText`, suivie de la zone moyennée quand elle dépasse un pixel ;
    - le rapport de contraste entre la couleur visée et la référence, selon les règles
      d'accessibilité du Web (WCAG), avec les seuils AA (4,5:1) et AAA (7:1) ;
    - l'historique, s'il n'est pas vide ;
    - un rappel des gestes.

    Le côté de la loupe, `loupeSize`, ne dépend pas du zoom : un fort grossissement montre
    moins de pixels. Il se mesure en hauteurs d'un `QLineEdit`, pour suivre la police et le
    style de l'application. `setPreviewWidget` ajoute un widget au panneau, par exemple un
    éditeur qui montre la couleur visée dans une autre notation. `QColorEdit` s'en sert ainsi.

    .. rubric:: Gestes

    Pendant une prise, la pipette répond aux gestes suivants.

    .. list-table::
       :header-rows: 1
       :widths: 30 70

       * - Geste
         - Effet
       * - Clic gauche, Entrée, Espace
         - Retient la couleur proposée (`select`).
       * - Échap, clic droit
         - Abandonne la prise (`cancel`).
       * - Flèches
         - Déplacent le réticule d'un pixel de l'écran ; avec Maj, de dix. Le réticule s'arrête
           aux bords de l'écran.
       * - Maj pendant un déplacement de la souris
         - Verrouille l'axe dominant, à partir du point où Maj a été enfoncée : le réticule ne
           suit plus que l'horizontale ou la verticale. L'axe se choisit après un déplacement de
           trois pixels, et sa ligne prend la couleur de sélection de la palette
           (`QPalette.ColorRole.Highlight`).
       * - Alt, Ctrl
         - Ne prennent que la teinte, ou que la luminosité (`PickMode`).
       * - 1 à 9
         - Fixent la zone moyennée (`setSampleSize`).
       * - Molette
         - Change le grossissement de la loupe d'un cran (`setZoom`).
       * - Tab, Maj+Tab
         - Parcourent l'historique : la couleur proposée est celle de l'historique. Un
           déplacement de la souris ou une flèche revient à l'écran.
       * - Ctrl+C
         - Copie la couleur écrite dans le presse-papiers, sans quitter la prise (`copy`).

    .. rubric:: Pilotage par programme

    `moveTo` place le réticule sur un point de l'écran, et `select` retient la couleur. Un
    widget s'en sert pour un geste d'un seul tenant : appuyer sur sa pipette, glisser jusqu'à la
    couleur, relâcher. Appelée entre `start` et la capture des écrans, `moveTo` fixe le point du
    premier réticule. Sans elle, le réticule part de la position du pointeur.

    .. rubric:: Historique

    Les couleurs retenues forment un historique commun à toutes les pipettes du programme.
    `history` rend les huit dernières, la plus récente d'abord, sans doublon. `clearHistory` le
    vide.

    .. rubric:: Personnalisation

    Une classe dérivée peut redéfinir trois fonctions protégées. `_colorText` écrit la couleur,
    pour le panneau et pour `copy` : ``#RRGGBB`` par défaut. `_grabScreen` capture un écran.
    `_paintPointer` dessine le réticule et le panneau, à l'aide de `_paintCrosshair`,
    `_loupeSide` et `_paintMagnified`. La fonction statique `paintIcon` dessine l'icône de la
    pipette, pour le bouton qui la lance.

    See Also:
        `QColorBox`, `QColorEdit`, `QColorDialog`.
    """

    class PickMode(Enum):
        """Ce que la prise retient de la couleur visée, d'après les touches enfoncées. Voir `pickMode`."""

        Color = 0
        """Toute la couleur. C'est le mode sans touche enfoncée, et le seul sans référence."""
        Hue = 1
        """La teinte seule, avec Alt. La saturation et la luminosité viennent de la référence."""
        Lightness = 2
        """La luminosité seule, avec Ctrl. La teinte et la saturation viennent de la référence."""

    class SampleShape(Enum):
        """La forme de la zone moyennée, d'après la parité de `sampleSize`."""

        Square = 0
        """Un carré, dont `sampleSize` est le côté. Pour une taille impaire."""
        Disc = 1
        """Un disque, dont `sampleSize` est le rayon. Pour une taille paire."""

    currentColorChanged = Signal(QColor, arguments=["color"])
    """Émis pendant une prise, quand la couleur proposée change.

    Elle change quand le réticule bouge, et aussi avec la zone moyennée, la référence, les
    touches Alt et Ctrl ou l'historique parcouru. À la fin d'une prise, `currentColor`
    redevient invalide : le signal est alors émis avec une couleur invalide, avant
    `colorSelected` ou `canceled`.

    Args:
        color: La nouvelle couleur, opaque ; invalide à la fin d'une prise.
    """
    colorSelected = Signal(QColor, arguments=["color"])
    """Émis quand une prise retient une couleur, avant `activeChanged`.

    Args:
        color: La couleur retenue, opaque.
    """
    canceled = Signal()
    """Émis quand une prise est abandonnée, avant `activeChanged`."""
    activeChanged = Signal(bool, arguments=["active"])
    """Émis quand une prise commence, par `start`, et quand elle se termine.

    Args:
        active: ``True`` au début de la prise, ``False`` à sa fin, retenue ou abandonnée.
    """

    def __init__(self, parent: QObject | None = None) -> None:
        """Construit une pipette inactive.

        Args:
            parent: L'objet parent, ou ``None``. Les fenêtres d'une prise en cours se ferment
                quand la pipette est détruite.
        """
        super().__init__(parent)
        self.__active: bool = False
        self.__overlays: list[QScreenColorPicker._Overlay] = []
        self.__target: QScreenColorPicker._Overlay | None = None
        self.__pendingPosition: QPoint | None = None
        self.__current: QColor = QColor()
        self.__zoom: int = self._DefaultZoom
        self.__sampleSize: int = 1
        self.__loupeSize: int = 0                     # 0: the default
        self.__referenceColor: QColor = QColor()
        self.__preview: QWidget | None = None
        self.__historyIndex: int = -1                 # -1: the colour on screen; else a rank in the history
        self.__lockAnchor: QPoint | None = None
        self.__lockAxis: Qt.Orientation | None = None
        self.__copied: bool = False
        self.__grabTimer: QTimer = QTimer(self)
        self.__grabTimer.setSingleShot(True)
        self.__grabTimer.timeout.connect(self.__grab)
        self.__copiedTimer: QTimer = QTimer(self)
        self.__copiedTimer.setSingleShot(True)
        self.__copiedTimer.timeout.connect(self.__clearCopied)

    # ================================================================== state

    def isActive(self) -> bool:
        """Vrai pendant une prise, de `start` jusqu'à la couleur retenue ou l'abandon.

        Il est vrai dès `start`, avant même la capture des écrans.
        """
        return self.__active

    def currentColor(self) -> QColor:
        """La couleur proposée : celle que la prise retiendrait si elle se terminait maintenant.

        Elle tient compte de la zone moyennée, de la référence et des touches Alt et Ctrl. Elle
        est invalide hors d'une prise et avant la capture des écrans.
        """
        return QColor(self.__current)

    def pickMode(self) -> PickMode:
        """Le mode de prise, d'après les touches enfoncées au moment de l'appel.

        Alt donne `PickMode.Hue`, Ctrl donne `PickMode.Lightness`, et Alt l'emporte si les deux
        sont enfoncées. Les touches se lisent sur le système, et non sur un événement. Sans
        référence, le mode n'a pas d'effet sur la couleur retenue.
        """
        modifiers = _heldModifiers()
        if modifiers & Qt.KeyboardModifier.AltModifier:
            return QScreenColorPicker.PickMode.Hue
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            return QScreenColorPicker.PickMode.Lightness
        return QScreenColorPicker.PickMode.Color

    def zoom(self) -> int:
        """Le grossissement de la loupe.

        Un pixel de l'écran occupe dans la loupe un carré de ce côté, en pixels de l'écran. Le
        côté de la loupe ne change pas avec le zoom : un fort grossissement montre moins de
        pixels. Pendant une prise, la molette le change d'un cran.

        Par défaut : ``8``.
        """
        return self.__zoom

    @Slot(int)
    def setZoom(self, zoom: int) -> None:
        """Fixe le grossissement de la loupe, ramené entre ``2`` et ``24``.

        Args:
            zoom: Le grossissement. Une valeur hors de ``[2, 24]`` est ramenée à la borne la plus
                proche.
        """
        self.__zoom = max(self._ZoomRange[0], min(self._ZoomRange[1], zoom))
        self.__refresh()

    def sampleSize(self) -> int:
        """La taille de la zone moyennée autour du pixel visé, en pixels de l'écran.

        Une taille impaire est le côté d'un carré, une taille paire le rayon d'un disque
        (`sampleShape`). Pendant une prise, les touches 1 à 9 la changent.

        Par défaut : ``1``, le pixel seul.
        """
        return self.__sampleSize

    def sampleShape(self) -> SampleShape:
        """La forme de la zone moyennée : `SampleShape.Square` pour une taille impaire, `SampleShape.Disc` sinon."""
        return QScreenColorPicker.SampleShape.Square if self.__sampleSize % 2 else QScreenColorPicker.SampleShape.Disc

    @Slot(int)
    def setSampleSize(self, size: int) -> None:
        """Fixe la taille de la zone moyennée, ramenée entre ``1`` et ``9``.

        Args:
            size: La taille, en pixels de l'écran. Une valeur hors de ``[1, 9]`` est ramenée à
                la borne la plus proche.
        """
        self.__sampleSize = max(self._SampleRange[0], min(self._SampleRange[1], size))
        self.__updateCurrent()

    def loupeSize(self) -> int:
        """Le côté de la loupe, en pixels logiques.

        Il se mesure en hauteurs d'un `QLineEdit` du style de l'application, pour suivre la
        police et le style. Le côté par défaut suit ces changements ; un côté fixé par
        `setLoupeSize` ne les suit pas.

        Par défaut : huit fois la hauteur d'un `QLineEdit`.
        """
        if self.__loupeSize > 0:
            return self.__loupeSize
        return self._DefaultLoupeSize * lineEditHeight()

    @Slot(int)
    def setLoupeSize(self, size: int) -> None:
        """Fixe le côté de la loupe, ramené entre `minimumLoupeSize` et `maximumLoupeSize`.

        Une valeur nulle ou négative redonne le côté par défaut.

        Args:
            size: Le côté, en pixels logiques.
        """
        self.__loupeSize = 0 if size <= 0 else max(self.minimumLoupeSize(), min(self.maximumLoupeSize(), size))
        self.__refresh()

    def minimumLoupeSize(self) -> int:
        """Le plus petit côté permis pour la loupe : quatre fois la hauteur d'un `QLineEdit`."""
        return self._LoupeSizeRange[0] * lineEditHeight()

    def maximumLoupeSize(self) -> int:
        """Le plus grand côté permis pour la loupe : seize fois la hauteur d'un `QLineEdit`."""
        return self._LoupeSizeRange[1] * lineEditHeight()

    def referenceColor(self) -> QColor:
        """La couleur qu'une prise remplacerait, ou une couleur invalide pour aucune.

        C'est en général la couleur du widget qui lance la pipette. Le panneau la montre à côté
        de la couleur visée, avec leur contraste. Les modes `PickMode.Hue` et
        `PickMode.Lightness` en tirent ce qu'ils ne prennent pas à l'écran. Sans référence, ni
        elle ni le contraste ne sont montrés, et Alt et Ctrl prennent toute la couleur.

        Par défaut : une couleur invalide.
        """
        return QColor(self.__referenceColor)

    @Slot(QColor)
    def setReferenceColor(self, color: QColor) -> None:
        self.__referenceColor = QColor(color)
        self.__updateCurrent()

    def previewWidget(self) -> QWidget | None:
        """Le widget d'aperçu, rendu dans le panneau sous la loupe, ou ``None``.

        Le widget n'est jamais montré : à chaque dessin, le panneau le rend à sa hauteur
        recommandée (`QWidget.sizeHint`), à la largeur du panneau. La pipette n'en prend pas
        possession et ne le tient pas à jour. On relie par exemple `currentColorChanged` à sa
        fonction `QColorEdit.setColor`.

        Par défaut : ``None``.
        """
        return self.__preview

    @Slot(object)
    def setPreviewWidget(self, widget: QWidget | None) -> None:
        self.__preview = widget
        self.__refresh()

    @staticmethod
    def history() -> list[QColor]:
        """Rend les dernières couleurs retenues, la plus récente d'abord.

        L'historique est commun à toutes les pipettes du programme. Il garde huit couleurs au
        plus, sans doublon : une couleur retenue de nouveau remonte en tête. La liste rendue est
        une copie.
        """
        return [QColor(color) for color in QScreenColorPicker._history]

    @staticmethod
    def clearHistory() -> None:
        """Vide l'historique commun à toutes les pipettes."""
        QScreenColorPicker._history.clear()

    # ================================================================ actions

    @Slot()
    def start(self) -> None:
        """Lance une prise ; sans effet si une prise est déjà en cours.

        La fonction rend la main aussitôt et émet `activeChanged`. Les écrans sont capturés un
        court instant plus tard, le temps que l'appelant se redessine : un widget peut d'abord
        cacher ce qui gênerait la prise, comme ses poignées. Si aucun écran ne se capture, la
        prise est abandonnée.
        """
        if self.__active:
            return
        self.__active = True
        self.__pendingPosition = None
        self.__historyIndex = -1
        self.activeChanged.emit(True)
        self.__grabTimer.start(self._GrabDelay)

    @Slot()
    def cancel(self) -> None:
        """Abandonne la prise en cours ; sans effet hors d'une prise.

        La pipette émet `canceled`, puis `activeChanged`. Avant la capture des écrans, l'abandon
        l'empêche.
        """
        if self.__active:
            self.__finish()
            self.canceled.emit()
            self.activeChanged.emit(False)

    @Slot()
    def select(self) -> None:
        """Retient la couleur proposée, `currentColor`, et termine la prise.

        La couleur entre en tête de l'historique, puis la pipette émet `colorSelected` et
        `activeChanged`. Avant la capture des écrans, rien n'est encore visé : la prise est
        alors abandonnée, comme par `cancel`. Sans effet hors d'une prise.
        """
        if not self.__active:
            return
        self.__updateCurrent()
        if not self.__current.isValid():
            self.cancel()
            return
        color = QColor(self.__current)
        history = QScreenColorPicker._history
        history[:] = [color] + [kept for kept in history if kept != color][:self._HistoryLength - 1]
        self.__finish()
        self.colorSelected.emit(QColor(color))
        self.activeChanged.emit(False)

    @Slot()
    def copy(self) -> None:
        """Copie dans le presse-papiers la couleur proposée, écrite par `_colorText`.

        La prise continue, et le panneau confirme la copie un court instant. Sans effet hors
        d'une prise, ou avant la capture des écrans.
        """
        if self.__active and self.__current.isValid():
            _clipboard().setText(self._colorText(self.__current))
            self.__copied = True
            self.__copiedTimer.start(self._CopiedDelay)
            self.__refresh()

    @Slot(QPoint)
    def moveTo(self, position: QPoint) -> None:
        """Place le réticule sur le pixel de l'écran sous *position*.

        Comme un déplacement de la souris, elle revient à l'écran si l'historique était
        parcouru. Appelée avant la capture des écrans, la fonction retient le point pour le
        premier réticule. Sans effet hors d'une prise, ou si le point n'est sur aucun écran.

        Args:
            position: Le point, en coordonnées globales (pixels logiques).
        """
        if not self.__active:
            return
        if not self.__overlays:
            self.__pendingPosition = QPoint(position)
            return
        overlay = self.__overlayAt(position)
        if overlay is not None:
            self.__historyIndex = -1
            self.__aim(overlay, overlay.mapFromGlobal(QPointF(position)))

    # ============================================================ presentation

    @staticmethod
    def paintIcon(painter: QPainter, rect: QRectF, color: QColor) -> None:
        """Dessine l'icône de la pipette, d'une seule couleur, centrée dans *rect*.

        Un widget qui lance la pipette s'en sert pour son bouton, comme `QColorBox` et
        `QColorEdit`. La pipette est couchée en diagonale : la pointe en bas à gauche, la poire
        en haut à droite. Elle occupe le plus grand carré du rectangle. Un rectangle vide ne
        reçoit rien. L'état de *painter* est rétabli au retour.

        Args:
            painter: Le peintre.
            rect: Le rectangle, dans les coordonnées de *painter*.
            color: La couleur de l'icône.
        """
        side = min(rect.width(), rect.height())
        if side <= 0:
            return
        # Along the pipette, from the tip (-0.5) to the end of the bulb (+0.5), on a unit length.
        shape = QPainterPath()
        shape.moveTo(-0.5, 0.0)
        shape.lineTo(-0.36, -0.065)
        shape.lineTo(0.1, -0.065)
        shape.lineTo(0.1, -0.17)
        shape.lineTo(0.2, -0.17)
        shape.lineTo(0.2, 0.17)
        shape.lineTo(0.1, 0.17)
        shape.lineTo(0.1, 0.065)
        shape.lineTo(-0.36, 0.065)
        shape.closeSubpath()
        shape.addRoundedRect(QRectF(0.18, -0.115, 0.32, 0.23), 0.115, 0.115)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(rect.center())
        painter.rotate(-45)
        painter.scale(side * math.sqrt(2) * 0.92, side * math.sqrt(2) * 0.92)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPath(shape.simplified())
        painter.restore()

    # ================================================================= events

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not isinstance(watched, QScreenColorPicker._Overlay):
            return super().eventFilter(watched, event)
        kind = event.type()
        if kind == QEvent.Type.MouseMove and isinstance(event, QMouseEvent):
            self.__historyIndex = -1
            self.__aim(watched, event.position())
        elif kind == QEvent.Type.MouseButtonRelease and isinstance(event, QMouseEvent):
            if event.button() == Qt.MouseButton.LeftButton:
                if self.__historyIndex < 0:
                    self.__aim(watched, event.position())
                self.select()
            elif event.button() == Qt.MouseButton.RightButton:
                self.cancel()
        elif kind == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            self.__press(event)
        elif kind == QEvent.Type.KeyRelease and isinstance(event, QKeyEvent):
            self.__updateCurrent()              # Alt or Ctrl released: the pick mode changes
        elif kind == QEvent.Type.Wheel and isinstance(event, QWheelEvent):
            delta = event.angleDelta().y() or event.angleDelta().x()
            if delta:
                self.setZoom(self.__zoom + (1 if delta > 0 else -1))
        elif kind == QEvent.Type.Enter:
            watched.activateWindow()
        elif kind == QEvent.Type.WindowDeactivate:
            QTimer.singleShot(0, self.__cancelIfLeft)
            return False
        else:
            return kind in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonDblClick, QEvent.Type.ShortcutOverride)
        return True

    # ============================================================== protected

    _history: ClassVar[list[QColor]] = []

    _GrabDelay: Final[int] = 120             # ms for the caller to repaint before the screens are captured
    _CopiedDelay: Final[int] = 1200          # ms the panel says the colour was copied
    _DefaultZoom: Final[int] = 8
    _ZoomRange: Final[tuple[int, int]] = (2, 24)
    _SampleRange: Final[tuple[int, int]] = (1, 9)
    _HistoryLength: Final[int] = 8
    _LockThreshold: Final[int] = 3           # screen pixels from the anchor before the dominant axis is chosen
    _DefaultLoupeSize: Final[int] = 8        # side of the loupe, in line-edit heights, as the plane's popup of QColorEdit
    _LoupeSizeRange: Final[tuple[int, int]] = (4, 16)
    _PanelOffset: Final[int] = 2             # distance from the crosshair to the panel, in text lines
    _GapLines: Final[float] = 1.0            # the crosshair's clear centre, in text lines from the pixel
    _SmallFontScale: Final[float] = 0.8
    _AaRatio: Final[float] = 4.5
    _AaaRatio: Final[float] = 7.0
    # Fixed whatever the theme: the crosshair must read on any colour, as the grips of QColorEdit.
    _CoreColor: Final[QColor] = QColor(250, 250, 250)
    _EdgeColor: Final[QColor] = QColor(24, 24, 24)

    def _grabScreen(self, screen: QScreen) -> QPixmap:
        """Capture un écran entier, en pixels de l'écran.

        Une classe dérivée la redéfinit pour capturer autrement. Un écran dont la capture est
        nulle est écarté de la prise ; sans aucune capture, la prise est abandonnée.

        Args:
            screen: L'écran à capturer.

        Returns:
            La capture, dont le rapport de pixels (`QPixmap.devicePixelRatio`) donne le nombre
            de pixels de l'écran par pixel logique ; une image nulle si l'écran ne se capture
            pas.
        """
        return _captureScreen(screen)

    def _colorText(self, color: QColor) -> str:
        """Écrit une couleur, pour le panneau et pour `copy`.

        Une classe dérivée la redéfinit pour une autre notation. `QColorEdit` y écrit la couleur
        dans sa propre notation.

        Args:
            color: La couleur à écrire.

        Returns:
            Par défaut, le code ``#RRGGBB``, en majuscules.
        """
        return color.name(QColor.NameFormat.HexRgb).upper()

    def _paintPointer(self, painter: QPainter, area: QRectF, scale: float, image: QImage, pixel: QPoint) -> None:
        """Dessine le réticule et le panneau sur la capture d'un écran.

        La fenêtre de la pipette appelle cette fonction après avoir peint la capture, tant
        qu'un pixel de son écran est visé. Une classe dérivée la redéfinit pour un autre
        réticule ou un autre panneau.

        Args:
            painter: Le peintre, sur la fenêtre de la pipette de cet écran.
            area: Le rectangle de cette fenêtre, en pixels logiques.
            scale: Le nombre de pixels de l'écran par pixel logique.
            image: La capture de cet écran, en pixels de l'écran.
            pixel: Le pixel visé, en pixels de l'écran.
        """
        palette = QGuiApplication.palette()
        metrics = QFontMetrics(painter.font())
        line = metrics.height()
        self._paintCrosshair(painter, area, scale, pixel, self._GapLines * line, self.__lockAxis)

        small = QFont(painter.font())
        small.setPointSizeF(painter.font().pointSizeF() * self._SmallFontScale)
        smallMetrics = QFontMetrics(small)
        smallLine = smallMetrics.height()
        hints = (self.tr("Click · Enter: pick    Esc: cancel    Ctrl+C: copy"),
                 self.tr("Alt: hue only    Ctrl: lightness only    Shift: lock axis"),
                 self.tr("Arrows: 1 px    1 3 5 7 9: square    2 4 6 8: disc    Wheel: zoom"),
                 self.tr("Tab: history"))
        preview = self.__preview
        side = self._loupeSide(scale, self.loupeSize())
        width = max(side, max(smallMetrics.horizontalAdvance(hint) for hint in hints) + line)
        previewHeight = 0
        if preview is not None:
            width = max(width, preview.minimumSizeHint().width())
            previewHeight = preview.sizeHint().height()
        pad = round(line / 3)
        reference = self.__referenceColor
        history = QScreenColorPicker._history
        heights = [round(1.6 * line), side, previewHeight, line, line if reference.isValid() else 0,
                   line if history else 0, 4 * smallLine]
        height = pad + sum(part + pad for part in heights if part)
        outer = width + 2 * pad

        centre = QPointF((pixel.x() + 0.5) / scale, (pixel.y() + 0.5) / scale)
        offset = self._PanelOffset * line
        x = centre.x() + offset if centre.x() + offset + outer <= area.right() else centre.x() - offset - outer
        y = centre.y() + offset if centre.y() + offset + height <= area.bottom() else centre.y() - offset - height
        panel = QRectF(round(max(area.left(), x) * scale) / scale, round(max(area.top(), y) * scale) / scale, outer, height)
        painter.fillRect(panel.adjusted(-1, -1, 1, 1), palette.color(QPalette.ColorRole.Mid))
        painter.fillRect(panel, palette.color(QPalette.ColorRole.Window))
        left = panel.left() + pad
        top = panel.top() + pad

        # Before | after.
        strip = round(1.6 * line)
        current = self.__current
        mode = self.pickMode() if reference.isValid() else QScreenColorPicker.PickMode.Color
        after = {QScreenColorPicker.PickMode.Color: self.tr("After"), QScreenColorPicker.PickMode.Hue: self.tr("Hue"),
                 QScreenColorPicker.PickMode.Lightness: self.tr("Lightness")}[mode]
        halves = [(QRectF(left, top, width / 2, strip), reference, self.tr("Before")),
                  (QRectF(left + width / 2, top, width / 2, strip), current, after)]
        if not reference.isValid():
            halves = [(QRectF(left, top, width, strip), current, after)]
        for rect, color, word in halves:
            if not color.isValid():
                continue
            painter.fillRect(rect, color)
            painter.setPen(_ink(color))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{word}  {color.name().upper()}")
        top += strip + pad

        loupe = QRectF(round((left + (width - side) / 2) * scale) / scale, top, side, side)
        self._paintMagnified(painter, loupe, scale, image, pixel)
        top += side + pad

        if preview is not None:
            preview.resize(round(width), previewHeight)
            preview.render(painter, QPoint(round(left), round(top)))
            top += previewHeight + pad

        painter.setPen(palette.color(QPalette.ColorRole.WindowText))
        if self.__copied:
            text = self.tr("Copied: {0}").format(self._colorText(current))
        else:
            text = self._colorText(current) if current.isValid() else ""
            if self.sampleShape() == QScreenColorPicker.SampleShape.Disc:
                text += "   " + self.tr("disc r {0}").format(self.__sampleSize)
            elif self.__sampleSize > 1:
                text += f"   {self.__sampleSize}×{self.__sampleSize}"
        painter.drawText(QRectF(left, top, width, line), Qt.AlignmentFlag.AlignCenter, text)
        top += line + pad

        if reference.isValid() and current.isValid():
            ratio = _contrastRatio(current, reference)
            marks = "  ".join(f"{name} {'✓' if ratio >= threshold else '✗'}"
                              for name, threshold in (("AA", self._AaRatio), ("AAA", self._AaaRatio)))
            painter.drawText(QRectF(left, top, width, line), Qt.AlignmentFlag.AlignCenter,
                             self.tr("Contrast {0}:1").format(f"{ratio:.2f}") + f"   {marks}")
            top += line + pad

        if history:
            chip = line * 0.8
            gap = line / 4
            start = left + (width - len(history) * (chip + gap) + gap) / 2
            for rank, color in enumerate(history):
                rect = QRectF(start + rank * (chip + gap), top + (line - chip) / 2, chip, chip)
                if rank == self.__historyIndex:
                    painter.fillRect(rect.adjusted(-2, -2, 2, 2), palette.color(QPalette.ColorRole.Highlight))
                painter.fillRect(rect.adjusted(-1, -1, 1, 1), palette.color(QPalette.ColorRole.Mid))
                painter.fillRect(rect, color)
            top += line + pad

        painter.setFont(small)
        painter.setPen(palette.color(QPalette.ColorRole.PlaceholderText))
        painter.drawText(QRectF(left, top, width, 4 * smallLine), Qt.AlignmentFlag.AlignCenter, "\n".join(hints))

    def _paintCrosshair(self, painter: QPainter, area: QRectF, scale: float, pixel: QPoint, gap: float,
                        locked: Qt.Orientation | None = None) -> None:
        """Dessine deux lignes qui traversent la fenêtre par le pixel visé, dégagées autour de lui.

        Chaque ligne a un cœur clair d'un pixel de l'écran, bordé de sombre d'un pixel de chaque
        côté : elle se lit sur toute couleur. Le cœur de la ligne d'un axe verrouillé prend la
        couleur de sélection de la palette (`QPalette.ColorRole.Highlight`).

        Args:
            painter: Le peintre.
            area: Le rectangle de la fenêtre, en pixels logiques.
            scale: Le nombre de pixels de l'écran par pixel logique.
            pixel: Le pixel visé, en pixels de l'écran.
            gap: Le rayon du centre dégagé, en pixels logiques.
            locked: L'axe verrouillé, ou ``None``.
        """
        clear = math.ceil(gap * scale)
        unit = 1 / scale
        accent = QGuiApplication.palette().color(QPalette.ColorRole.Highlight)
        x, y = pixel.x() / scale, pixel.y() / scale
        top, bottom = (pixel.y() - clear) / scale, (pixel.y() + 1 + clear) / scale
        left, right = (pixel.x() - clear) / scale, (pixel.x() + 1 + clear) / scale
        for extra, color in ((unit, self._EdgeColor), (0.0, self._CoreColor)):
            vertical = accent if extra == 0 and locked == Qt.Orientation.Vertical else color
            horizontal = accent if extra == 0 and locked == Qt.Orientation.Horizontal else color
            for first, last in ((area.top(), top), (bottom, area.bottom() + 1)):
                painter.fillRect(QRectF(x - extra, first, unit + 2 * extra, max(0.0, last - first)), vertical)
            for first, last in ((area.left(), left), (right, area.right() + 1)):
                painter.fillRect(QRectF(first, y - extra, max(0.0, last - first), unit + 2 * extra), horizontal)

    def _loupeSide(self, scale: float, wanted: float) -> float:
        """Calcule le côté d'une loupe proche de *wanted*, calé sur les pixels de l'écran.

        Le côté ne dépend pas du zoom. Il vaut au moins trois pixels de l'écran.

        Args:
            scale: Le nombre de pixels de l'écran par pixel logique.
            wanted: Le côté voulu, en pixels logiques.

        Returns:
            Le côté, en pixels logiques, multiple entier d'un pixel de l'écran.
        """
        return max(3, round(wanted * scale)) / scale

    def _paintMagnified(self, painter: QPainter, rect: QRectF, scale: float, image: QImage, pixel: QPoint) -> None:
        """Dessine la loupe : les pixels voisins du pixel visé, grossis, avec la zone moyennée marquée.

        Le carré garde sa taille : le zoom change le nombre de pixels montrés, rognés aux bords
        du carré. Le pixel visé reste au centre. La zone moyennée est encadrée si c'est un carré,
        cerclée si c'est un disque.

        Args:
            painter: Le peintre.
            rect: Le carré de la loupe, d'un côté donné par `_loupeSide`.
            scale: Le nombre de pixels de l'écran par pixel logique.
            image: La capture, en pixels de l'écran.
            pixel: Le pixel visé, en pixels de l'écran.
        """
        zoom = self.__zoom
        side = round(rect.width() * scale)
        half = (side // zoom) // 2 + 1                      # enough cells to cover the square, cut at its edges
        cells = 2 * half + 1
        source = image.copy(QRect(pixel.x() - half, pixel.y() - half, cells, cells))
        unit = 1 / scale
        cell = zoom * unit
        centre = QPointF(round(rect.left() * scale + (side - zoom) // 2) / scale,
                         round(rect.top() * scale + (side - zoom) // 2) / scale)
        size = self.__sampleSize
        painter.save()
        painter.setClipRect(rect)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        painter.drawImage(QRectF(centre.x() - half * cell, centre.y() - half * cell, cells * cell, cells * cell), source)
        if self.sampleShape() == QScreenColorPicker.SampleShape.Disc:
            # A circle through the outer edges of the pixels at the radius, light inside dark.
            middle = centre + QPointF(cell / 2, cell / 2)
            radius = (size + 0.5) * cell
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for extra, color, width in ((0.0, self._EdgeColor, 3 * unit), (0.0, self._CoreColor, unit)):
                painter.setPen(QPen(color, width))
                painter.drawEllipse(middle, radius + extra, radius + extra)
            painter.restore()
            return
        for inset, color in ((0.0, self._EdgeColor), (unit, self._CoreColor)):
            box = QRectF(centre.x() - (size // 2) * cell - unit + inset, centre.y() - (size // 2) * cell - unit + inset,
                         size * cell + 2 * unit - 2 * inset, size * cell + 2 * unit - 2 * inset)
            for edge in (QRectF(box.left(), box.top(), box.width(), unit), QRectF(box.left(), box.bottom() - unit, box.width(), unit),
                         QRectF(box.left(), box.top(), unit, box.height()), QRectF(box.right() - unit, box.top(), unit, box.height())):
                painter.fillRect(edge, color)
        painter.restore()

    # ================================================================ private

    @Slot()
    def __grab(self) -> None:
        if not self.__active:
            return
        for screen in QGuiApplication.screens():
            pixmap = self._grabScreen(screen)
            if pixmap.isNull():
                continue
            overlay = QScreenColorPicker._Overlay(self, screen, pixmap)
            overlay.installEventFilter(self)
            self.__overlays.append(overlay)
        if not self.__overlays:
            self.cancel()
            return
        for overlay in self.__overlays:
            overlay.show()
        position = self.__pendingPosition if self.__pendingPosition is not None else QCursor.pos()
        overlay = self.__overlayAt(position) or self.__overlays[0]
        overlay.activateWindow()
        overlay.setFocus()
        self.__aim(overlay, overlay.mapFromGlobal(QPointF(position)))

    def __overlayAt(self, position: QPoint) -> QScreenColorPicker._Overlay | None:
        screen = QGuiApplication.screenAt(position)
        return next((overlay for overlay in self.__overlays if overlay.screen() is screen), None)

    def __aim(self, overlay: _Overlay, position: QPointF) -> None:
        """Vise le pixel de l'écran sous un point d'une fenêtre de la pipette, axe verrouillé compris."""
        image = overlay.image
        pixel = QPoint(math.floor(position.x() * overlay.scale), math.floor(position.y() * overlay.scale))
        if _heldModifiers() & Qt.KeyboardModifier.ShiftModifier and overlay is self.__target:
            if self.__lockAnchor is None and overlay.pixel is not None:
                self.__lockAnchor = QPoint(overlay.pixel)
            anchor = self.__lockAnchor
            if anchor is not None:
                dx, dy = abs(pixel.x() - anchor.x()), abs(pixel.y() - anchor.y())
                if self.__lockAxis is None and max(dx, dy) >= self._LockThreshold:
                    self.__lockAxis = Qt.Orientation.Horizontal if dx >= dy else Qt.Orientation.Vertical
                if self.__lockAxis == Qt.Orientation.Horizontal:
                    pixel.setY(anchor.y())
                elif self.__lockAxis == Qt.Orientation.Vertical:
                    pixel.setX(anchor.x())
        else:
            self.__lockAnchor = self.__lockAxis = None
        pixel = QPoint(max(0, min(image.width() - 1, pixel.x())), max(0, min(image.height() - 1, pixel.y())))
        self.__setTarget(overlay, pixel)

    def __setTarget(self, overlay: _Overlay, pixel: QPoint) -> None:
        if self.__target is not None and self.__target is not overlay:
            self.__target.pixel = None
            self.__target.update()
        self.__target = overlay
        overlay.pixel = pixel
        self.__updateCurrent()

    def __updateCurrent(self) -> None:
        """Recompose la couleur qui serait retenue : la couleur visée, ou celle de l'historique, selon le mode."""
        if self.__target is None or self.__target.pixel is None:
            return
        history = QScreenColorPicker._history
        if 0 <= self.__historyIndex < len(history):
            picked = QColor(history[self.__historyIndex])
        else:
            picked = _averageColor(self.__target.image, self.__target.pixel, self.__sampleSize)
        color = _blend(picked, self.__referenceColor, self.pickMode())
        self.__target.update()
        if color != self.__current:
            self.__current = color
            self.currentColorChanged.emit(QColor(color))

    def __press(self, event: QKeyEvent) -> None:
        key = Qt.Key(event.key())
        modifiers = event.modifiers()
        steps = {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, -1), Qt.Key.Key_Down: (0, 1)}
        samples = {Qt.Key(Qt.Key.Key_0.value + digit): digit for digit in range(1, 10)}
        history = QScreenColorPicker._history
        if key == Qt.Key.Key_Escape:
            self.cancel()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.select()
        elif key == Qt.Key.Key_C and modifiers & Qt.KeyboardModifier.ControlModifier:
            self.copy()
        elif key in samples:
            self.setSampleSize(samples[key])
        elif key in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab) and history:
            forward = key == Qt.Key.Key_Tab and not modifiers & Qt.KeyboardModifier.ShiftModifier
            if self.__historyIndex < 0:
                self.__historyIndex = 0 if forward else len(history) - 1
            else:
                self.__historyIndex = (self.__historyIndex + (1 if forward else -1)) % len(history)
            self.__updateCurrent()
        elif key in steps and self.__target is not None and self.__target.pixel is not None:
            factor = 10 if modifiers & Qt.KeyboardModifier.ShiftModifier else 1
            dx, dy = steps[key]
            image = self.__target.image
            pixel = self.__target.pixel
            self.__historyIndex = -1
            self.__setTarget(self.__target, QPoint(max(0, min(image.width() - 1, pixel.x() + dx * factor)),
                                                   max(0, min(image.height() - 1, pixel.y() + dy * factor))))
        else:
            self.__updateCurrent()              # Alt or Ctrl pressed: the pick mode changes

    @Slot()
    def __cancelIfLeft(self) -> None:
        if self.__active and self.__overlays and not any(overlay.isActiveWindow() for overlay in self.__overlays):
            self.cancel()

    @Slot()
    def __clearCopied(self) -> None:
        self.__copied = False
        self.__refresh()

    def __refresh(self) -> None:
        if self.__target is not None:
            self.__target.update()

    def __finish(self) -> None:
        self.__active = False
        self.__grabTimer.stop()
        self.__copiedTimer.stop()
        self.__copied = False
        for overlay in self.__overlays:
            overlay.removeEventFilter(self)
            overlay.hide()
            overlay.deleteLater()
        self.__overlays.clear()
        self.__target = None
        self.__historyIndex = -1
        self.__lockAnchor = self.__lockAxis = None
        if self.__current.isValid():
            self.__current = QColor()
            self.currentColorChanged.emit(QColor())

    # ============================================================== overlay

    class _Overlay(QWidget):
        """Fenêtre sans bord qui recouvre un écran de sa capture, et y dessine le réticule et le panneau."""

        def __init__(self, picker: QScreenColorPicker, screen: QScreen, pixmap: QPixmap) -> None:
            super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                             | Qt.WindowType.Tool)
            self.picker: QScreenColorPicker = picker
            self.pixmap: QPixmap = pixmap
            self.image: QImage = pixmap.toImage()
            self.scale: float = pixmap.devicePixelRatio()
            self.pixel: QPoint | None = None
            self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self.setCursor(Qt.CursorShape.BlankCursor)
            self.setMouseTracking(True)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.setScreen(screen)
            self.setGeometry(screen.geometry())
            picker.destroyed.connect(self.close)      # a window without parent would outlive a destroyed picker

        @override
        def paintEvent(self, event: QPaintEvent) -> None:
            with QPainter(self) as painter:
                painter.drawPixmap(0, 0, self.pixmap)
                if self.pixel is not None:
                    self.picker._paintPointer(painter, QRectF(self.rect()), self.scale, self.image, self.pixel)  # pyright: ignore[reportPrivateUsage]


class EyedropperButton(Enum):
    """La forme de la commande qui lance la pipette dans un widget de couleur.

    `QColorBox` et `QColorEdit` l'offrent sous le même nom, comme `QColorBox.EyedropperButton`,
    et la règlent par leur fonction `QColorBox.setEyedropperButton`. Quelle que soit la
    commande, la pipette se lance aussi par programme, par `QColorBox.pickScreenColor`.
    """

    Hidden = 0
    """Aucune commande : la pipette ne se lance que par programme."""
    Corner = 1
    """Un coin replié, en bas à droite de la couleur. Il ne prend aucune place.

    Dans une mise en page de droite à gauche, `QColorEdit` le place en bas à gauche.
    """
    Section = 2
    """Une section à part, juste après la couleur. Dans `QColorEdit`, elle se range comme les bascules."""


def lineEditHeight(widget: QWidget | None = None) -> int:
    """Calcule la hauteur d'un `QLineEdit`, comme le fait son `QLineEdit.sizeHint`.

    Les widgets de couleur en tirent leurs dimensions, pour s'aligner sur les champs d'un
    formulaire : la hauteur de `QColorBox`, l'épaisseur de `QColorEdit`, le coin de la pipette.
    La pipette en tire l'unité des tailles de sa loupe.

    Args:
        widget: Le widget dont le style et la police comptent ; ``None`` pour ceux de
            l'application.

    Returns:
        La hauteur, en pixels logiques, d'un `QLineEdit` de ce style et de cette police.
    """
    style = widget.style() if widget is not None else QApplication.style()
    metrics = widget.fontMetrics() if widget is not None else QFontMetrics(QApplication.font())
    option = QStyleOptionFrame()
    if widget is not None:
        option.initFrom(widget)
    option.lineWidth = style.pixelMetric(QStyle.PixelMetric.PM_DefaultFrameWidth, option, widget)
    option.frameShape = QFrame.Shape.StyledPanel
    iconSize = style.pixelMetric(QStyle.PixelMetric.PM_SmallIconSize, None, widget)
    content = max(metrics.height(), _LineEditMinimumTextHeight, iconSize - 2) + 2 * _LineEditVerticalMargin
    return style.sizeFromContents(QStyle.ContentsType.CT_LineEdit, option, QSize(0, content), widget).height()


_LineEditVerticalMargin: Final[int] = 1      # both as QLineEdit::sizeHint, to get its exact height
_LineEditMinimumTextHeight: Final[int] = 14


def _averageColor(image: QImage, pixel: QPoint, size: int) -> QColor:
    """La couleur moyenne d'une zone centrée sur un pixel, rognée aux bords de l'image ; opaque.

    Une taille impaire est le côté d'un carré ; une taille paire, le rayon d'un disque : les
    pixels dont le centre est à cette distance au plus.
    """
    disc = size % 2 == 0
    half = size if disc else size // 2
    red = green = blue = count = 0
    for y in range(max(0, pixel.y() - half), min(image.height(), pixel.y() + half + 1)):
        for x in range(max(0, pixel.x() - half), min(image.width(), pixel.x() + half + 1)):
            if disc and (x - pixel.x()) ** 2 + (y - pixel.y()) ** 2 > size * size:
                continue
            color = image.pixelColor(x, y)
            red, green, blue, count = red + color.red(), green + color.green(), blue + color.blue(), count + 1
    if count == 0:
        return QColor()
    return QColor(round(red / count), round(green / count), round(blue / count))


def _captureScreen(screen: QScreen) -> QPixmap:
    """La capture d'un écran entier ; les tests remplacent cette fonction, jamais une classe de Qt."""
    return screen.grabWindow(0)


def _heldModifiers() -> Qt.KeyboardModifier:
    """Les touches de modification enfoncées, lues sur le système : un geste peut se finir dans un autre widget."""
    return QGuiApplication.queryKeyboardModifiers()


def _clipboard() -> QClipboard:
    """Le presse-papiers de l'application."""
    return QGuiApplication.clipboard()


def _blend(picked: QColor, reference: QColor, mode: QScreenColorPicker.PickMode) -> QColor:
    """La couleur retenue : la couleur prise, ou un seul de ses canaux TSL posé sur la référence (opaque).

    Une teinte prise sur un gris n'existe pas : la référence est alors gardée telle quelle.
    """
    Mode = QScreenColorPicker.PickMode
    if not picked.isValid() or not reference.isValid() or mode == Mode.Color:
        return QColor(picked)
    hue, saturation, lightness = reference.hslHueF(), reference.hslSaturationF(), reference.lightnessF()
    if mode == Mode.Hue:
        if picked.hslHueF() < 0:
            return QColor.fromHslF(max(0.0, hue), saturation, lightness, 1.0)
        hue = picked.hslHueF()
    else:
        lightness = picked.lightnessF()
    return QColor.fromHslF(max(0.0, hue), saturation, lightness, 1.0)


def _relativeLuminance(color: QColor) -> float:
    """La luminance relative d'une couleur sRGB, au sens des WCAG."""
    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF()) + 0.0722 * linear(color.blueF())


def _contrastRatio(first: QColor, second: QColor) -> float:
    """Le rapport de contraste WCAG de deux couleurs, de 1 à 21."""
    lighter, darker = sorted((_relativeLuminance(first), _relativeLuminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def _ink(color: QColor) -> QColor:
    """Une encre lisible sur une couleur : presque noire sur une couleur claire, presque blanche sinon."""
    return QColor(24, 24, 24) if _relativeLuminance(color) > 0.18 else QColor(250, 250, 250)
