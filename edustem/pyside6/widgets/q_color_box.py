"""Choisir une couleur dans une interface Qt.

`QColorBox` est un petit bouton qui affiche une couleur. Un clic ouvre le dialogue de couleur de
Qt, et une pipette prend une couleur n'importe où à l'écran. C'est la seule classe du module.

Dépendances locales : la pipette, `QScreenColorPicker` et `EyedropperButton`
(``q_screen_color_picker.py``), un outil partagé avec `QColorEdit`. Le module en reprend aussi le
calcul de la hauteur d'un `QLineEdit`, pour que la pipette et le widget mesurent de la même façon.
"""

from __future__ import annotations

from typing import Final, overload, override

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt, Signal, Slot
from PySide6.QtGui import (QColor, QEnterEvent, QHelpEvent, QKeyEvent, QMouseEvent, QPainter, QPainterPath, QPaintEvent, QPalette,
                           qGray)
from PySide6.QtWidgets import QAbstractButton, QApplication, QColorDialog, QSizePolicy, QStyle, QStyleOptionFocusRect, QToolTip, QWidget

from .q_screen_color_picker import EyedropperButton, QScreenColorPicker, lineEditHeight


class QColorBox(QAbstractButton):
    """Bouton qui affiche une couleur et ouvre un dialogue pour la changer.

    `QColorDialog` fait choisir une couleur dans une fenêtre à part. Qt n'offre pourtant pas de
    widget qui montre la couleur retenue dans un formulaire et rouvre ce dialogue au clic.
    `QColorBox` comble ce manque. C'est un petit bouton de la hauteur d'un `QLineEdit`, rempli de
    la couleur courante. Un clic ouvre le dialogue de couleur de Qt sur cette couleur. La couleur
    choisie remplace la couleur courante, et un dialogue annulé ne change rien. Une pipette,
    lancée depuis un coin du bouton, prend aussi une couleur n'importe où à l'écran.

    `QColorBox` dérive de `QAbstractButton`. Il en hérite le signal `clicked`, le focus clavier,
    l'activation par la barre d'espace et l'état désactivé. Pour suivre la couleur, on se connecte
    à `colorChanged`, émis que la couleur vienne du dialogue, de la pipette ou de `setColor`.

    .. rubric:: Couleur et transparence

    `color` rend une copie de la couleur, et `setColor` copie celle qu'il reçoit : le `QColor` de
    l'appelant reste indépendant du widget. Une couleur invalide est ignorée. Une couleur transparente s'affiche sur un damier gris,
    qui rend la transparence visible.

    `useAlpha` dit si le widget tient compte du canal alpha. Sans lui, la couleur s'affiche opaque
    et le dialogue n'offre pas de canal alpha. L'alpha de la couleur stockée, lui, ne change pas.
    Pour une couleur toujours opaque, comme celle d'une grille ou d'une courbe, on passe
    ``useAlpha=False`` au constructeur.

    .. rubric:: Pipette

    `eyedropperButton` choisit la commande qui lance la pipette, parmi les valeurs de
    `EyedropperButton`.

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Commande
         - Forme
       * - `EyedropperButton.Corner`
         - Un coin replié, en bas à droite de la couleur, porte l'icône d'une pipette. Il ne prend
           aucune place en plus. Sa taille ne suit pas celle du widget : elle vient de la hauteur
           d'un `QLineEdit`. C'est la commande par défaut.
       * - `EyedropperButton.Section`
         - Une section à part, à droite de la couleur, dans le même cadre. Le widget s'élargit
           d'autant.
       * - `EyedropperButton.Hidden`
         - Aucune commande.

    Un clic sur la commande lance la pipette au lieu d'ouvrir le dialogue : l'écran se fige, et un
    clic y prend une couleur. On peut aussi appuyer sur la commande, glisser jusqu'à la couleur et
    relâcher. Quand le widget a le focus, la touche I lance aussi la pipette. `pickScreenColor` la
    lance par programme, quelle que soit la commande. La couleur prise garde l'alpha de la couleur
    courante : seuls le rouge, le vert et le bleu changent.

    La pipette est un `QScreenColorPicker`, que rend `screenColorPicker`. Le widget la crée à sa
    première utilisation et en reste propriétaire. On y règle, par exemple, le zoom de sa loupe :
    le réglage vaut pour toutes les prises suivantes.

    .. rubric:: Widget désactivé

    Désactivé, le widget ne laisse plus l'utilisateur changer la couleur : ni dialogue, ni pipette,
    ni focus clavier. Le programme le peut toujours, par `setColor`. La couleur reste affichée
    telle quelle, car c'est l'information que montre le widget : seul le cadre devient gris. Au
    survol, la couleur affichée se désature et s'estompe, pour rappeler qu'elle ne peut pas changer
    depuis là. La couleur stockée, elle, ne change pas.

    .. rubric:: Taille

    Le widget prend la hauteur d'un `QLineEdit` du style courant, pour s'aligner sur les champs
    d'un formulaire. Dans un layout, il s'élargit volontiers, mais ne descend jamais sous
    `sizeHint` : `minimumSizeHint` lui est égal.

    See Also:
        `QColorDialog`, `QScreenColorPicker`, `QColorEdit`.
    """

    EyedropperButton = EyedropperButton

    colorChanged = Signal(QColor, arguments=["color"])
    """Émis quand la couleur change, par le dialogue, la pipette ou `setColor`.

    Args:
        color: La nouvelle couleur, en copie.
    """
    useAlphaChanged = Signal(bool, arguments=["useAlpha"])
    """Émis quand le widget se met à tenir compte du canal alpha, ou cesse de le faire.

    Args:
        useAlpha: ``True`` si le widget tient compte du canal alpha.
    """
    eyedropperButtonChanged = Signal(EyedropperButton, arguments=["button"])
    """Émis quand la commande qui lance la pipette change.

    Args:
        button: La nouvelle commande.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /, *, useAlpha: bool = True,
                 eyedropperButton: EyedropperButton = EyedropperButton.Corner) -> None: ...

    @overload
    def __init__(self, initColor: QColor | None = None, useAlpha: bool = True, parent: QWidget | None = None, *,
                 eyedropperButton: EyedropperButton = EyedropperButton.Corner) -> None: ...

    def __init__(self, initColor: QColor | QWidget | None = None, useAlpha: bool = True,
                 parent: QWidget | None = None, *,
                 eyedropperButton: EyedropperButton = EyedropperButton.Corner) -> None:
        """Construit un bouton qui affiche la couleur *initColor*, ou le blanc quand le parent vient seul.

        Comme `QPushButton`, le constructeur a deux formes : ``QColorBox(parent)`` et
        ``QColorBox(initColor, useAlpha, parent)``. Un premier argument qui est un widget est le
        parent. ``None`` en premier argument ne donne aucune couleur : ``QColorBox(None)`` est un
        bouton blanc, sans parent. *eyedropperButton* se donne seulement par mot-clé.

        Args:
            initColor: La couleur affichée, copiée. ``None`` donne le blanc opaque.
            useAlpha: Vrai pour tenir compte du canal alpha. Voir `useAlpha`.
            parent: Le widget parent.
            eyedropperButton: La commande qui lance la pipette.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if isinstance(initColor, QWidget):  # QColorBox(parent), as QPushButton(parent)
            if parent is not None:
                raise TypeError("QColorBox(parent) prend le parent seul")
            initColor, parent = None, initColor
        super().__init__(parent)
        self.__useAlpha: bool = True
        self.__color: QColor = QColor(255, 255, 255)
        self.__eyedropperButton: EyedropperButton = eyedropperButton
        self.__picker: QScreenColorPicker | None = None
        self.__picking: bool = False
        self.__buttonHovered: bool = False
        self.__buttonPressed: bool = False
        self.__dragging: bool = False
        self.__pressPosition: QPoint = QPoint()

        # Proper initialization via mutators (keeps their own logic, e.g. update()).
        self.setUseAlpha(useAlpha)
        if initColor is not None:
            self.setColor(initColor)

        self.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Preferred)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.clicked.connect(self.__chooseColor)

    # =================================================================== state

    def useAlpha(self) -> bool:
        """Vrai si le widget tient compte du canal alpha de la couleur.

        Faux, la couleur s'affiche opaque et le dialogue n'offre pas de canal alpha. La couleur
        stockée garde pourtant son alpha, et le retrouve à l'affichage si la propriété redevient
        vraie.

        Par défaut : ``True``, sauf si le constructeur reçoit ``useAlpha=False``.
        """
        return self.__useAlpha

    @Slot(bool)
    def setUseAlpha(self, value: bool) -> None:
        if self.__useAlpha != value:
            self.__useAlpha = value
            self.update()
            self.useAlphaChanged.emit(value)

    def color(self) -> QColor:
        """La couleur affichée, en copie.

        Modifier la copie rendue ne change pas la couleur du widget.

        Par défaut : la couleur passée au constructeur, le blanc opaque sinon.
        """
        return QColor(self.__color)

    @Slot(QColor)
    def setColor(self, newColor: QColor) -> None:
        """Fixe la couleur affichée à une copie de *newColor*.

        L'appelant peut continuer à modifier son propre `QColor` sans effet sur le widget. Une
        couleur invalide est ignorée : la couleur affichée ne change pas.

        Args:
            newColor: La nouvelle couleur.
        """
        if newColor.isValid() and self.__color != newColor:
            self.__color = QColor(newColor)
            self.colorChanged.emit(self.color())
            self.update()

    # ============================================================== eyedropper

    def eyedropperButton(self) -> EyedropperButton:
        """La commande qui lance la pipette.

        Avec `EyedropperButton.Section`, le widget s'élargit de la section de la pipette.

        Par défaut : `EyedropperButton.Corner`, sauf si le constructeur en reçoit une autre.
        """
        return self.__eyedropperButton

    @Slot(EyedropperButton)
    def setEyedropperButton(self, button: EyedropperButton) -> None:
        if button != self.__eyedropperButton:
            self.__eyedropperButton = button
            self.__buttonHovered = False
            self.updateGeometry()
            self.update()
            self.eyedropperButtonChanged.emit(button)

    def screenColorPicker(self) -> QScreenColorPicker:
        """Rend la pipette du widget, créée au premier appel.

        Le widget en reste propriétaire. On s'en sert pour régler la pipette, par exemple le zoom
        de sa loupe. Les réglages valent pour toutes les prises suivantes.
        """
        if self.__picker is None:
            self.__picker = QScreenColorPicker(self)
            self.__picker.colorSelected.connect(self.__takeColor)
            self.__picker.activeChanged.connect(self.__showPicking)
        return self.__picker

    @Slot()
    def pickScreenColor(self) -> None:
        """Lance la pipette, quelle que soit la commande affichée.

        Sans effet si le widget est désactivé ou si une prise est déjà en cours. La pipette reçoit
        la couleur courante comme couleur de référence (`QScreenColorPicker.setReferenceColor`).
        La couleur prise garde l'alpha de la couleur courante.
        """
        picker = self.screenColorPicker()
        if not self.isEnabled() or picker.isActive():
            return
        self.__buttonHovered = False
        QToolTip.hideText()
        self.update()
        picker.setReferenceColor(self.__color)
        picker.start()

    # =================================================================== taille

    @override
    def sizeHint(self) -> QSize:
        """La taille naturelle du widget, tirée de la hauteur d'un `QLineEdit`.

        La hauteur est celle d'un `QLineEdit` du style courant, pour la police du widget. La largeur
        lui ajoute la marge d'un bouton du style (`QStyle.PixelMetric.PM_ButtonMargin`), et la
        section de la pipette avec `EyedropperButton.Section`.
        """
        height = lineEditHeight(self)
        width = height + self.style().pixelMetric(QStyle.PixelMetric.PM_ButtonMargin)
        if self.__eyedropperButton == EyedropperButton.Section:
            width += self.__sectionWidth() + 1
        return QSize(width, height)

    @override
    def minimumSizeHint(self) -> QSize:
        """La plus petite taille utile du widget : `sizeHint`, car il n'en a pas de plus petite."""
        return self.sizeHint()

    # ==================================================================== events

    @override
    def hitButton(self, pos: QPoint) -> bool:
        """Vrai si le point *pos* actionne le bouton, c'est-à-dire ouvre le dialogue.

        La commande de la pipette n'en fait pas partie : un clic y lance la pipette. Avec
        `EyedropperButton.Corner`, seul le triangle du coin replié est exclu.

        Args:
            pos: Le point, en coordonnées du widget.

        Returns:
            ``True`` si le point est dans le widget, hors de la commande de la pipette.
        """
        return super().hitButton(pos) and not self.__hitsEyedropper(QPointF(pos))

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        self.update()

    @override
    def leaveEvent(self, event: QEvent) -> None:
        super().leaveEvent(event)
        self.__buttonHovered = False
        self.update()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        # On the eyedropper's control, starts the picker; elsewhere, behaves as a button.
        if event.button() == Qt.MouseButton.LeftButton and self.__hitsEyedropper(event.position()) and self.isEnabled():
            event.accept()
            self.__buttonPressed = self.__dragging = True
            self.__pressPosition = event.globalPosition().toPoint()
            self.pickScreenColor()
            self.update()
            return
        super().mousePressEvent(event)

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        # While dragging from the control, moves the crosshair; otherwise, tracks the control's hover.
        if self.__dragging:
            self.screenColorPicker().moveTo(event.globalPosition().toPoint())
            return
        hovered = self.__hitsEyedropper(event.position())
        if hovered != self.__buttonHovered:
            self.__buttonHovered = hovered
            self.update()
        super().mouseMoveEvent(event)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        # At the end of a drag from the control, picks the colour under the pointer; after a plain
        # click, the picker stays open.
        if self.__buttonPressed and event.button() == Qt.MouseButton.LeftButton:
            event.accept()
            self.__buttonPressed = self.__dragging = False
            moved = (event.globalPosition().toPoint() - self.__pressPosition).manhattanLength()
            if moved >= QApplication.startDragDistance():
                picker = self.screenColorPicker()
                picker.moveTo(event.globalPosition().toPoint())
                picker.select()
            self.update()
            return
        super().mouseReleaseEvent(event)

    @override
    def event(self, e: QEvent) -> bool:
        # Gives the eyedropper's control its tooltip.
        if e.type() == QEvent.Type.ToolTip and isinstance(e, QHelpEvent) and self.__hitsEyedropper(QPointF(e.pos())):
            QToolTip.showText(e.globalPos(), self.tr("Eyedropper: pick a colour on screen\n\nClick · Press, drag, release · I"),
                              self)
            return True
        return super().event(e)

    @override
    def keyPressEvent(self, e: QKeyEvent) -> None:
        # The I key starts the picker; other keys are those of a button (Space opens the dialog).
        if e.key() == Qt.Key.Key_I and not e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier:
            self.pickScreenColor()
            return
        super().keyPressEvent(e)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        # Paints the colour, the checkerboard when needed, the eyedropper's control, the frame,
        # then the focus.
        color = QColor(self.__color)  # copy: the caller may keep modifying its own QColor while processing it
        if not self.__useAlpha:
            color.setAlpha(255)

        frame = self.rect().adjusted(0, 0, -1, -1)
        inner = self.__colorRect()

        # The colour is shown as is, even when disabled (it is the information being displayed),
        # except while hovered when disabled, to tell the user that it cannot be changed.
        dimmed = not self.isEnabled() and self.underMouse()
        if dimmed:
            color = _desaturated(color, self._DisabledHoverDesaturation)

        with QPainter(self) as painter:
            painter.save()
            painter.setClipRect(inner)
            if dimmed:
                painter.setOpacity(self._DisabledHoverOpacity)
            if color.alpha() < 255:
                self.__paintCheckerboard(painter)
            painter.fillRect(inner, color)
            painter.setOpacity(1.0)
            if self.__eyedropperButton == EyedropperButton.Corner:
                self.__paintCorner(painter)
            painter.restore()
            if self.__eyedropperButton == EyedropperButton.Section:
                self.__paintSection(painter)

            painter.setPen(self.__frameColor())
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRect(frame)

            if self.hasFocus():
                focus = QStyleOptionFocusRect()
                focus.initFrom(self)
                focus.rect = inner.toRect()
                focus.backgroundColor = self.palette().color(QPalette.ColorRole.Window)
                self.style().drawPrimitive(QStyle.PrimitiveElement.PE_FrameFocusRect, focus, painter, self)

    # ============================================================= implementation

    _GridSize: Final[int] = 8  # Size of a checkerboard square, in pixels.
    _FrameContrast: Final[float] = 0.65  # Frame colour between the background (0) and the text colour (1).
    _DisabledHoverDesaturation: Final[float] = 0.5  # Blend toward gray when disabled and hovered (0: none, 1: full gray).
    _DisabledHoverOpacity: Final[float] = 0.8  # Opacity of the colour when disabled and hovered.
    _CornerRatio: Final[float] = 1.0  # Side of the eyedropper's corner, from the inner height of a line edit.
    _CornerIconRatio: Final[float] = 0.58  # Side of the icon, from the corner's.
    _CornerIconCentre: Final[float] = 0.64  # Centre of the icon from the corner's top left, along each side.
    _SectionRatio: Final[float] = 0.85  # Width of the eyedropper's section, from the height of a line edit.
    _SectionIconRatio: Final[float] = 0.62  # Side of the icon, from the section's least side.

    def __frameColor(self) -> QColor:
        """Rend la couleur du cadre, entre le fond et le texte de la palette.

        Elle se place à 65 % du chemin qui va de la couleur du fond (`QPalette.ColorRole.Window`) à
        celle du texte (`QPalette.ColorRole.WindowText`). Un rôle fixe comme
        `QPalette.ColorRole.Mid` se confond presque avec le fond dans certains thèmes. Ce mélange,
        lui, contraste avec le fond en thème clair comme en thème sombre. La palette suit l'état du
        widget : le cadre devient gris quand le widget est désactivé.
        """
        palette = self.palette()
        background = palette.color(QPalette.ColorRole.Window)
        text = palette.color(QPalette.ColorRole.WindowText)
        t = self._FrameContrast
        return QColor(
            round(background.red() + (text.red() - background.red()) * t),
            round(background.green() + (text.green() - background.green()) * t),
            round(background.blue() + (text.blue() - background.blue()) * t),
        )

    def __paintCheckerboard(self, painter: QPainter) -> None:
        """Peint sur tout le widget le damier gris qui rend la transparence visible.

        Les cases mesurent 8 pixels de côté. Seule la zone de découpe de *painter* est peinte : le
        widget la restreint à la place de la couleur (`__colorRect`).

        Args:
            painter: Le `QPainter` actif sur ce widget.
        """
        rect = self.rect()
        size = self._GridSize
        painter.fillRect(rect, Qt.GlobalColor.lightGray)
        for row, y in enumerate(range(rect.top(), rect.bottom() + 1, size)):
            for col, x in enumerate(range(rect.left(), rect.right() + 1, size)):
                if (row + col) % 2:
                    painter.fillRect(x, y, size, size, Qt.GlobalColor.darkGray)

    def __colorRect(self) -> QRectF:
        """Rend la place de la couleur, à l'intérieur du cadre.

        Avec `EyedropperButton.Section`, la section de la pipette est à sa droite, hors de cette
        place. Avec `EyedropperButton.Corner`, le coin replié se peint par-dessus la couleur.
        """
        inner = QRectF(self.rect().adjusted(1, 1, -1, -1))
        if self.__eyedropperButton == EyedropperButton.Section:
            inner.setRight(inner.right() - self.__sectionWidth() - 1)
        return inner

    def __eyedropperRect(self) -> QRectF:
        """Rend la place de la commande de la pipette, vide avec `EyedropperButton.Hidden`.

        Avec `EyedropperButton.Corner`, c'est le carré du bas à droite de la couleur. Le coin
        replié en occupe la moitié sous la diagonale qui va du haut à droite au bas à gauche. Son
        côté vient de la hauteur d'un `QLineEdit`, et non de la taille du widget, qui ne le réduit
        que si elle est plus petite. Avec `EyedropperButton.Section`, c'est la section à droite de
        la couleur, sur toute la hauteur.
        """
        inner = QRectF(self.rect().adjusted(1, 1, -1, -1))
        if self.__eyedropperButton == EyedropperButton.Corner:
            side = min(inner.width(), inner.height(), round(self._CornerRatio * (lineEditHeight(self) - 2)))
            return QRectF(inner.right() - side, inner.bottom() - side, side, side)
        if self.__eyedropperButton == EyedropperButton.Section:
            width = self.__sectionWidth()
            return QRectF(inner.right() - width, inner.top(), width, inner.height())
        return QRectF()

    @Slot()
    def __chooseColor(self) -> None:
        options = QColorDialog.ColorDialogOption.ShowAlphaChannel if self.__useAlpha else QColorDialog.ColorDialogOption(0)
        chosen = QColorDialog.getColor(self.__color, self, "", options)
        if chosen.isValid():
            self.setColor(chosen)

    @Slot(QColor)
    def __takeColor(self, picked: QColor) -> None:
        color = QColor(picked)
        color.setAlpha(self.__color.alpha())
        self.setColor(color)

    @Slot(bool)
    def __showPicking(self, active: bool) -> None:
        self.__picking = active
        if not active:
            self.__dragging = self.__buttonPressed = False
        self.update()

    def __hitsEyedropper(self, point: QPointF) -> bool:
        rect = self.__eyedropperRect()
        if not rect.contains(point):
            return False
        if self.__eyedropperButton == EyedropperButton.Corner:
            return (point.x() - rect.left()) + (point.y() - rect.top()) >= rect.width()
        return True

    def __tint(self) -> QColor | None:
        """The tint of the eyedropper's button, when hovered, pressed or picking; None otherwise."""
        if not self.isEnabled() or not (self.__buttonHovered or self.__buttonPressed or self.__picking):
            return None
        tint = QColor(self.palette().color(QPalette.ColorRole.Highlight))
        tint.setAlphaF(0.45 if self.__buttonPressed or self.__picking else 0.25)
        return tint

    def __paintCorner(self, painter: QPainter) -> None:
        corner = self.__eyedropperRect()
        if corner.isEmpty():
            return
        palette = self.palette()
        triangle = QPainterPath()
        triangle.moveTo(corner.topRight())
        triangle.lineTo(corner.bottomRight())
        triangle.lineTo(corner.bottomLeft())
        triangle.closeSubpath()
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(triangle, palette.color(QPalette.ColorRole.Button))
        tint = self.__tint()
        if tint is not None:
            painter.fillPath(triangle, tint)
        painter.setPen(self.__frameColor())
        painter.drawLine(corner.topRight(), corner.bottomLeft())
        painter.restore()
        side = corner.width() * self._CornerIconRatio
        centre = corner.topLeft() + QPointF(corner.width(), corner.height()) * self._CornerIconCentre
        QScreenColorPicker.paintIcon(painter, QRectF(centre.x() - side / 2, centre.y() - side / 2, side, side),
                                     palette.color(QPalette.ColorRole.ButtonText))

    def __paintSection(self, painter: QPainter) -> None:
        section = self.__eyedropperRect()
        if section.isEmpty():
            return
        palette = self.palette()
        painter.fillRect(QRectF(section.left() - 1, section.top(), 1, section.height()), self.__frameColor())
        painter.fillRect(section, palette.color(QPalette.ColorRole.Button))
        tint = self.__tint()
        if tint is not None:
            painter.fillRect(section, tint)
        side = min(section.width(), section.height()) * self._SectionIconRatio
        centre = section.center()
        QScreenColorPicker.paintIcon(painter, QRectF(centre.x() - side / 2, centre.y() - side / 2, side, side),
                                     palette.color(QPalette.ColorRole.ButtonText))

    def __sectionWidth(self) -> int:
        return round(self._SectionRatio * lineEditHeight(self))

    # -- Reached by their mangled name ---------------------------------------------
    # The tests reach these private members. Python mangles a private name with the class it is
    # written in: outside this class, `__colorRect` is `_QColorBox__colorRect`. Pyright does not
    # mangle: each line below, a no-op at run time, declares the mangled name to it. Like a friend
    # declaration, the list says who reaches in.

    # By the tests only.
    _QColorBox__colorRect = __colorRect
    _QColorBox__eyedropperRect = __eyedropperRect


def _desaturated(color: QColor, amount: float) -> QColor:
    """Rend une copie de *color* mélangée vers son niveau de gris.

    L'alpha est conservé. `QColorBox` s'en sert pour la couleur d'un widget désactivé, au survol.

    Args:
        color: La couleur à désaturer.
        amount: La part du gris, de ``0.0`` (couleur inchangée) à ``1.0`` (gris pur).

    Returns:
        La couleur désaturée.
    """
    gray = qGray(color.rgb())
    return QColor(
        round(color.red() * (1 - amount) + gray * amount),
        round(color.green() * (1 - amount) + gray * amount),
        round(color.blue() * (1 - amount) + gray * amount),
        color.alpha(),
    )
