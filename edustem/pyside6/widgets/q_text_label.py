"""Afficher un texte ou un nombre qui tient toujours dans son rectangle.

`QTextLabel` affiche un texte brut, comme un `QLabel`, mais le met en page lui-même : il l'élide
quand la place manque, le coupe en lignes, limite le nombre de lignes, ajuste au besoin la
taille de sa police, et écrit les nombres dans la langue du widget avec un `QNumberFormat`.

Dépendances locales : `core/q_number_format.py` (`QNumberFormat`, l'écriture des nombres que
reçoit `setNum`).
"""

from __future__ import annotations

import enum
import math
from collections.abc import Callable
from typing import Final, NamedTuple, SupportsFloat, overload, override

from PySide6.QtCore import Property, QEvent, QRect, QRectF, QSize, Qt, Signal, Slot
from PySide6.QtGui import (
    QFont, QFontInfo, QFontMetricsF, QHelpEvent, QPainter, QPaintEvent, QResizeEvent, QTextLayout, QTextOption,
)
from PySide6.QtWidgets import QFrame, QSizePolicy, QStyle, QToolTip, QWidget

from ..core.q_number_format import QNumberFormat


class QTextLabel(QFrame):
    r"""Widget qui affiche un texte ou un nombre, élidé ou coupé en lignes pour tenir dans son rectangle.

    Un `QLabel` affiche son texte tel quel. Quand la place manque, le texte est coupé net, ou
    bien le label refuse de rétrécir et bloque toute la fenêtre. `QTextLabel` met le texte en
    page lui-même : il l'élide avec des points de suspension, le coupe en lignes, même au milieu
    d'une adresse sans espace, limite le nombre de lignes, et peut réduire sa police. Sa taille
    minimale reste petite, si bien qu'un long texte n'empêche plus la fenêtre de rétrécir.

    Le label garde toujours le texte complet (`text`) ; seul l'affichage change
    (`displayedText`). Il reprend les noms de `QLabel` partout où le sens est le même : `setText`,
    `setNum`, `clear`, `setAlignment`. Le cadre et les marges sont ceux de `QFrame` (`setFrameShape`,
    `setContentsMargins`). Il affiche du texte brut seulement. Ses réglages de type Qt sont aussi
    des propriétés Qt, sous un nom préfixé (``labelText``, ``textElideMode``, ``textFontScaling``…) ;
    `numberFormat` et `elideFunction`, qui ne sont pas des types Qt, n'en ont pas.

    .. rubric:: Élision

    Quand une ligne ne tient pas dans la largeur du label, elle est élidée selon `elideMode` : les
    points de suspension remplacent la fin (`Qt.TextElideMode.ElideRight`, par défaut), le début
    ou le milieu du texte. Ce sont trois points distincts, ``...``, et non le caractère « … » de
    `QFontMetricsF.elidedText`, qui passe inaperçu dans une petite police (`elided`). `Qt.TextElideMode.ElideMiddle` garde le début et la fin, ce qui convient
    à un chemin de fichier. Avec `Qt.TextElideMode.ElideNone`, rien n'est élidé : ce qui déborde
    est coupé par le rectangle, comme dans `QLabel`.

    `isElided` dit si une partie du texte est cachée. Il se calcule pour la taille actuelle du
    label, même caché ; mais avant l'affichage, cette taille n'est pas encore celle que donnera
    le layout. `elisionChanged` annonce chaque changement de cet état, après un changement de
    texte, de police, de réglage ou de taille, y compris la première mise en place par le layout.
    On relie donc le signal avant l'affichage, et on lit `isElided` une fois pour l'état de
    départ. Quand le texte est caché en partie et que le label n'a pas
    d'infobulle à lui (`toolTip` vide), il montre le texte complet en infobulle.

    .. rubric:: Retour à la ligne et nombre de lignes

    Par défaut, chaque ligne du texte (``\n``) reste une seule ligne à l'écran. `setWrapMode` fait
    passer le texte à la ligne quand il atteint le bord, selon un `QTextOption.WrapMode`. Les
    coupures entre les mots suivent les règles d'Unicode : elles se font aussi après un trait
    d'union ou une barre oblique.

    .. list-table::
       :header-rows: 1

       * - Mode
         - Coupure
       * - `QTextOption.WrapMode.NoWrap`
         - Aucune. Par défaut.
       * - `QTextOption.WrapMode.WordWrap`
         - Entre les mots, et après ``/`` dans une adresse. Un mot plus large que le label est
           élidé.
       * - `QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere`
         - Entre les mots, ou n'importe où quand un mot est plus large que le label.
       * - `QTextOption.WrapMode.WrapAnywhere`
         - N'importe où, même au milieu d'un mot qui tiendrait sur la ligne suivante.

    `setMaximumLineCount` limite le nombre de lignes affichées. Quand le texte en demande plus, ou
    que la hauteur du label ne suffit pas, la dernière ligne visible reçoit tout le reste du texte,
    sur une seule ligne, ses sauts de ligne remplacés par des espaces. Ce reste est élidé selon
    `elideMode`, à droite comme à gauche ou au milieu. Avec `Qt.TextElideMode.ElideNone`, les lignes
    en trop sont simplement cachées. Dans `displayedText`, une coupure automatique et un saut de
    ligne du texte s'écrivent tous deux ``\n``. Avec `QTextOption.WrapMode.WordWrap`, un mot trop
    large est élidé sur sa ligne, et le texte reprend à la ligne suivante.

    .. rubric:: Police ajustée

    `fontScaling` permet au label de changer la taille de sa police pour que le texte tienne sans
    élision. Le label prend la plus grande taille permise pour laquelle aucune partie du texte
    n'est cachée. Une ligne seule ne compte que sa largeur : plus haute que la case, elle garde
    sa police et dépasse en hauteur, coupée par le rectangle, sans être tenue pour cachée.
    Plusieurs lignes doivent aussi tenir en hauteur, et dans `maximumLineCount`.

    .. list-table::
       :header-rows: 1
       :widths: 20 80

       * - Ajustement
         - Taille de la police
       * - `FontScaling.Natural`
         - Celle du label. Le texte est élidé dès qu'il ne tient pas. Par défaut.
       * - `FontScaling.ShrinkToFit`
         - Entre `minimumFontPointSize` et la police du label, ou `maximumFontPointSize` s'il est
           plus petit. Elle ne grandit jamais.
       * - `FontScaling.Fit`
         - Entre `minimumFontPointSize` et `maximumFontPointSize`. Sans maximum, jusqu'à la taille
           où une ligne emplit la hauteur du label.

    Si la plus petite taille ne suffit pas, le texte est ensuite élidé. Pour un nombre, un texte
    élidé comme ``101 3...`` trompe le lecteur : on donne à la case la largeur de la plus longue
    valeur à la plus petite police. `effectiveFont` donne la police réellement employée.

    .. rubric:: Nombres

    `setNum` affiche un nombre, entier ou réel. Le label garde le nombre (`number`) et l'écrit avec
    son `numberFormat`. Par défaut, un réel s'écrit avec six chiffres significatifs, comme dans
    `QLabel`, mais avec la marque décimale de la langue. Le texte est réécrit quand le format ou
    la langue change. Comme `setNum` est un slot, on y relie directement le signal d'un curseur
    réel, comme `QRealSlider`, ou d'une simulation : ::

        label.setNumberFormat(QNumberFormat(QNumberFormat.Notation.Fixed, 2, suffix=" m/s"))
        realSlider.valueChanged.connect(label.setNum)   # 12,35 m/s, en français

    Un entier, en revanche, s'écrit toujours en entier, quel que soit le format. Un `QSlider`
    émet des entiers : relié à ce label, il afficherait ``12 m/s``. Si sa valeur compte des
    centièmes, un slot appelle plutôt ``setNum(value / 100)``. `setText` remplace le nombre par un
    texte, et `number` vaut alors ``None``.

    La langue est celle du widget (`QWidget.locale`) : celle que fixe `QWidget.setLocale` sur le
    label ou sur une fenêtre qui le contient, sinon la langue par défaut. `QWidget.setLocale`
    réécrit aussitôt le nombre du label, et ceux de tous les labels de la fenêtre, y compris un
    label placé dans la fenêtre plus tard. `QLocale.setDefault`, lui, ne vaut que pour les widgets
    créés ensuite : on l'appelle au démarrage, avant de construire les fenêtres. Pour changer la
    langue d'une application déjà affichée, on appelle `QWidget.setLocale` sur chacune de ses
    fenêtres (`QApplication.topLevelWidgets`).

    .. rubric:: Taille et mise en page

    La politique de taille est `QSizePolicy.Policy.Preferred` dans les deux directions, comme celle
    de `QLabel`. `sizeHint` est la taille du texte entier dans la police du label. Avec un retour
    à la ligne, sa largeur se limite à environ 80 caractères, comme dans `QLabel`, et le label a
    une hauteur qui dépend de sa largeur (`heightForWidth`) : un layout lui donne la hauteur de
    ses lignes.

    Tant que le texte peut être élidé, c'est-à-dire avec tout autre mode que
    `Qt.TextElideMode.ElideNone`, `minimumSizeHint` reste petite : une ligne de trois caractères
    et les points de suspension. Avec `Qt.TextElideMode.ElideNone`, elle redevient celle de
    `QLabel`, et un long texte bloque de nouveau la fenêtre.

    `sizeHint` suit le texte : une valeur qui change de largeur à chaque `setNum` peut faire
    bouger ses voisins dans le layout. Une largeur minimale à la mesure de la plus longue valeur
    (`QWidget.setMinimumWidth`) l'évite.

    .. rubric:: Élision sur mesure

    `setElideFunction` remplace l'élision du label par une fonction de l'appelant. Elle reçoit le
    texte à raccourcir, la métrique de la police et la largeur disponible, et rend le texte
    raccourci. Elle sert à garder intacte la partie qui compte : l'extension d'un nom de fichier,
    ou, comme dans le premier exemple, le dernier dossier d'un chemin, repéré par une expression
    régulière. Pour la partie qu'elle raccourcit, elle appelle `elided`, l'élision du label. Une
    classe dérivée peut aussi redéfinir `_elidedText`.

    See Also:
        `QLabel`, `QNumberFormat`, `QRealSlider`, `QLatexLabel`, `QFontMetricsF.elidedText`,
        `QTextLayout`.
    """

    class FontScaling(enum.IntEnum):
        """Ce que fait la police quand le texte ne tient pas dans le label."""

        Natural = 0
        """La police du label, telle quelle. Le texte est élidé s'il ne tient pas."""
        ShrinkToFit = 1
        """La police rétrécit pour que le texte tienne, jusqu'à `minimumFontPointSize`. Elle ne grandit jamais, et ne dépasse pas `maximumFontPointSize`."""
        Fit = 2
        """La police grandit ou rétrécit pour que le texte remplisse le label, entre `minimumFontPointSize` et `maximumFontPointSize`."""

    DefaultMinimumFontPointSize: Final[float] = 6.0
    """La plus petite police par défaut d'un label dont la police s'ajuste, en points."""

    textChanged = Signal(str, arguments=["text"])
    """Émis quand le texte change, par `setText`, `setNum`, `clear`, ou quand un nombre est réécrit.

    Args:
        text: Le nouveau texte complet.
    """
    numberFormatChanged = Signal(object, arguments=["format"])
    """Émis quand le format des nombres change.

    Args:
        format: Une copie du nouveau `QNumberFormat`.
    """
    elideModeChanged = Signal(Qt.TextElideMode, arguments=["mode"])
    """Émis quand le mode d'élision change.

    Args:
        mode: Le nouveau mode.
    """
    wrapModeChanged = Signal(QTextOption.WrapMode, arguments=["mode"])
    """Émis quand le mode de retour à la ligne change.

    Args:
        mode: Le nouveau mode.
    """
    maximumLineCountChanged = Signal(int, arguments=["count"])
    """Émis quand le nombre maximal de lignes change.

    Args:
        count: Le nouveau nombre, ``0`` pour aucune limite.
    """
    fontScalingChanged = Signal(FontScaling, arguments=["scaling"])
    """Émis quand l'ajustement de la police change.

    Args:
        scaling: Le nouvel ajustement.
    """
    minimumFontPointSizeChanged = Signal(float, arguments=["pointSize"])
    """Émis quand la plus petite police permise change.

    Args:
        pointSize: La nouvelle taille, en points.
    """
    maximumFontPointSizeChanged = Signal(float, arguments=["pointSize"])
    """Émis quand la plus grande police permise change.

    Args:
        pointSize: La nouvelle taille, en points, ``0`` pour la valeur automatique.
    """
    alignmentChanged = Signal(Qt.AlignmentFlag, arguments=["alignment"])
    """Émis quand l'alignement change.

    Args:
        alignment: Le nouvel alignement.
    """
    elisionChanged = Signal(bool, arguments=["elided"])
    """Émis quand le texte devient caché en partie, ou redevient visible en entier.

    Args:
        elided: Vrai si une partie du texte est maintenant cachée.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None: ...

    def __init__(self, text: str | QWidget | None = "", parent: QWidget | None = None) -> None:
        """Construit un label qui affiche *text*, ou un label vide quand le parent vient seul.

        Comme `QLabel`, le constructeur a deux formes : ``QTextLabel(parent)`` et
        ``QTextLabel(text, parent)``. Un premier argument qui est un widget, ou ``None``, est
        le parent.

        Args:
            text: Le texte affiché.
            parent: Le widget parent.

        Raises:
            TypeError: Si *text* n'est ni une chaîne ni un widget, ou si le parent est donné deux fois.
        """
        if text is None or isinstance(text, QWidget):  # QTextLabel(parent), as QLabel(parent)
            if parent is not None:
                raise TypeError("QTextLabel(parent) prend le parent seul")
            text, parent = "", text
        super().__init__(parent)
        self.__text: str = ""
        self.__number: SupportsFloat | None = None
        self.__numberFormat: QNumberFormat = QNumberFormat()
        self.__elideMode: Qt.TextElideMode = Qt.TextElideMode.ElideRight
        self.__wrapMode: QTextOption.WrapMode = QTextOption.WrapMode.NoWrap
        self.__maximumLineCount: int = 0
        self.__fontScaling: QTextLabel.FontScaling = QTextLabel.FontScaling.Natural
        self.__minimumFontPointSize: float = QTextLabel.DefaultMinimumFontPointSize
        self.__maximumFontPointSize: float = 0.0
        self.__alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        self.__elideFunction: Callable[[str, QFontMetricsF, float], str] | None = None
        self.__layout: QTextLabel._Layout = QTextLabel._Layout((), False, QFont(self.font()))
        self.__layoutSize: QSize = QSize(-1, -1)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setText(text)

    # ====================================================================== API content

    def text(self) -> str:
        """Le texte complet du label, jamais élidé.

        Après `setNum`, c'est le nombre écrit avec `numberFormat`.

        Par défaut : vide.
        """
        return self.__text

    @Slot(str)
    def setText(self, text: str) -> None:
        r"""Remplace le contenu du label par *text*, et oublie le dernier nombre reçu.

        Args:
            text: Le nouveau texte, sur plusieurs lignes au besoin (``\n``).

        Raises:
            TypeError: Si *text* n'est pas une chaîne.
        """
        if not isinstance(text, str): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"The text must be a str, got {type(text).__name__}.")
        self.__number = None
        self.__showText(text)

    @Slot(int)
    @Slot(float)
    def setNum(self, number: SupportsFloat) -> None:
        """Affiche *number*, écrit avec `numberFormat` dans la langue du label.

        Le label garde le nombre, et le réécrit quand le format ou la langue change. Un entier,
        comme celui d'un `QSlider`, s'écrit sans décimales, quel que soit le format.

        Args:
            number: Le nombre, entier ou réel, de Python ou de NumPy, ou tout nombre convertible
                en réel.

        Raises:
            TypeError: Si *number* n'est pas un nombre réel.
        """
        text = self.__numberFormat.toString(number, self.locale())
        self.__number = number
        self.__showText(text)

    def number(self) -> SupportsFloat | None:
        """Le dernier nombre reçu par `setNum`, ou ``None`` si le texte vient de `setText`."""
        return self.__number

    @Slot()
    def clear(self) -> None:
        """Vide le label, comme ``setText("")``."""
        self.setText("")

    def numberFormat(self) -> QNumberFormat:
        """Une copie du format qui écrit les nombres reçus par `setNum`.

        Pour le changer, on modifie la copie, puis on la redonne à `setNumberFormat`.

        Par défaut : ``QNumberFormat()``, six chiffres significatifs en notation automatique.
        """
        return _copyOf(self.__numberFormat)

    @Slot(object)
    def setNumberFormat(self, numberFormat: QNumberFormat) -> None:
        """Change le format des nombres, et réécrit le dernier nombre reçu.

        Le label garde une copie de *numberFormat* : modifier l'objet ensuite n'a pas d'effet.

        Args:
            numberFormat: Le nouveau format.

        Raises:
            TypeError: Si *numberFormat* n'est pas un `QNumberFormat`.
        """
        if not isinstance(numberFormat, QNumberFormat): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"The number format must be a QNumberFormat, got {type(numberFormat).__name__}.")
        if numberFormat == self.__numberFormat:
            return
        self.__numberFormat = _copyOf(numberFormat)
        self.__rewriteNumber()
        self.numberFormatChanged.emit(_copyOf(numberFormat))

    # ====================================================================== API layout

    def elideMode(self) -> Qt.TextElideMode:
        """Où le texte est raccourci quand il ne tient pas : à droite, à gauche, au milieu, ou nulle part.

        Par défaut : `Qt.TextElideMode.ElideRight`.
        """
        return self.__elideMode

    @Slot(Qt.TextElideMode)
    def setElideMode(self, mode: Qt.TextElideMode) -> None:
        mode = Qt.TextElideMode(mode)
        if mode != self.__elideMode:
            self.__elideMode = mode
            self.__relayout(geometryChanged=True)
            self.elideModeChanged.emit(mode)

    def wrapMode(self) -> QTextOption.WrapMode:
        """Comment le texte passe à la ligne quand il atteint le bord du label.

        Par défaut : `QTextOption.WrapMode.NoWrap`.
        """
        return self.__wrapMode

    @Slot(QTextOption.WrapMode)
    def setWrapMode(self, mode: QTextOption.WrapMode) -> None:
        """Choisit comment le texte passe à la ligne.

        `QTextOption.WrapMode.ManualWrap` se comporte comme `QTextOption.WrapMode.NoWrap`.

        Args:
            mode: Le nouveau mode.

        Raises:
            ValueError: Si *mode* n'est pas un mode de `QTextOption.WrapMode`.
        """
        mode = QTextOption.WrapMode(mode)
        if mode != self.__wrapMode:
            self.__wrapMode = mode
            policy = self.sizePolicy()
            policy.setHeightForWidth(self.__wraps())
            self.setSizePolicy(policy)
            self.__relayout(geometryChanged=True)
            self.wrapModeChanged.emit(mode)

    def maximumLineCount(self) -> int:
        """Le nombre maximal de lignes affichées, ou ``0`` pour aucune limite.

        Au-delà, la dernière ligne visible reçoit le reste du texte, élidé.

        Par défaut : ``0``.
        """
        return self.__maximumLineCount

    @Slot(int)
    def setMaximumLineCount(self, count: int) -> None:
        """Limite le nombre de lignes affichées.

        Args:
            count: Le nombre maximal de lignes, ou ``0`` pour aucune limite.

        Raises:
            ValueError: Si *count* est négatif.
        """
        count = int(count)
        if count < 0:
            raise ValueError(f"The maximum line count must be positive or 0, got {count}.")
        if count != self.__maximumLineCount:
            self.__maximumLineCount = count
            self.__relayout(geometryChanged=True)
            self.maximumLineCountChanged.emit(count)

    def fontScaling(self) -> QTextLabel.FontScaling:
        """Ce que fait la police quand le texte ne tient pas dans le label.

        Par défaut : `FontScaling.Natural`.
        """
        return self.__fontScaling

    @Slot(FontScaling)
    def setFontScaling(self, scaling: QTextLabel.FontScaling) -> None:
        """Choisit ce que fait la police quand le texte ne tient pas.

        Args:
            scaling: Le nouvel ajustement.

        Raises:
            ValueError: Si *scaling* n'est pas un ajustement de `FontScaling`.
        """
        scaling = QTextLabel.FontScaling(scaling)
        if scaling != self.__fontScaling:
            self.__fontScaling = scaling
            self.__relayout(geometryChanged=True)
            self.fontScalingChanged.emit(scaling)

    def minimumFontPointSize(self) -> float:
        """La plus petite police permise quand la police s'ajuste, en points.

        Par défaut : `DefaultMinimumFontPointSize`, six points.
        """
        return self.__minimumFontPointSize

    @Slot(float)
    def setMinimumFontPointSize(self, pointSize: float) -> None:
        """Fixe la plus petite police permise quand la police s'ajuste.

        Args:
            pointSize: La taille, en points, strictement positive.

        Raises:
            ValueError: Si *pointSize* n'est pas un nombre fini strictement positif.
        """
        pointSize = float(pointSize)
        if not (math.isfinite(pointSize) and pointSize > 0):
            raise ValueError(f"The minimum font point size must be finite and positive, got {pointSize}.")
        if pointSize != self.__minimumFontPointSize:
            self.__minimumFontPointSize = pointSize
            self.__relayout(geometryChanged=True)
            self.minimumFontPointSizeChanged.emit(pointSize)

    def maximumFontPointSize(self) -> float:
        """La plus grande police permise quand la police s'ajuste, en points, ou ``0``.

        Avec ``0``, la borne est automatique. Pour `FontScaling.ShrinkToFit`, c'est la police du
        label. Pour `FontScaling.Fit`, c'est la taille où une ligne emplit la hauteur du label.
        `FontScaling.ShrinkToFit` ne dépasse jamais la police du label : un maximum plus grand n'y
        change rien, un maximum plus petit abaisse la borne.

        Par défaut : ``0``.
        """
        return self.__maximumFontPointSize

    @Slot(float)
    def setMaximumFontPointSize(self, pointSize: float) -> None:
        """Fixe la plus grande police permise quand la police s'ajuste.

        Args:
            pointSize: La taille, en points, ou ``0`` pour la borne automatique.

        Raises:
            ValueError: Si *pointSize* n'est pas un nombre fini positif ou nul.
        """
        pointSize = float(pointSize)
        if not (math.isfinite(pointSize) and pointSize >= 0):
            raise ValueError(f"The maximum font point size must be finite and positive or 0, got {pointSize}.")
        if pointSize != self.__maximumFontPointSize:
            self.__maximumFontPointSize = pointSize
            self.__relayout(geometryChanged=True)
            self.maximumFontPointSizeChanged.emit(pointSize)

    def alignment(self) -> Qt.AlignmentFlag:
        """La position du texte dans le rectangle du label.

        L'alignement horizontal place chaque ligne ; l'alignement vertical place le bloc des
        lignes. En écriture de droite à gauche (`QWidget.layoutDirection`), la gauche et la droite
        s'inversent, comme dans tout widget de Qt, sauf avec `Qt.AlignmentFlag.AlignAbsolute`.

        Par défaut : ``Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter``, comme `QLabel`.
        """
        return self.__alignment

    @Slot(Qt.AlignmentFlag)
    def setAlignment(self, alignment: Qt.AlignmentFlag) -> None:
        alignment = Qt.AlignmentFlag(alignment)
        if alignment != self.__alignment:
            self.__alignment = alignment
            self.update()
            self.alignmentChanged.emit(alignment)

    def elideFunction(self) -> Callable[[str, QFontMetricsF, float], str] | None:
        """La fonction qui raccourcit le texte à la place du label, ou ``None``.

        Par défaut : ``None``, l'élision du label (`elided`) selon `elideMode`.
        """
        return self.__elideFunction

    @Slot(object)
    def setElideFunction(self, function: Callable[[str, QFontMetricsF, float], str] | None) -> None:
        """Remplace l'élision du label par une fonction de l'appelant.

        La fonction reçoit trois arguments :

        - le texte à raccourcir, sans saut de ligne : une ligne trop large, ou tout le reste du
          texte à la dernière ligne visible ;
        - la métrique de la police employée, celle qu'a choisie `fontScaling` ;
        - la largeur disponible, en pixels.

        Elle rend le texte à afficher. Un résultat encore trop large est coupé par le rectangle,
        et `isElided` reste vrai. La fonction remplace le choix de `elideMode`, qui ne compte plus
        que par `Qt.TextElideMode.ElideNone` : avec lui, elle n'est jamais appelée. Elle ne l'est
        pas non plus pour un texte qui tient.

        Le label l'appelle quand il recalcule sa mise en page, après un changement de texte, de
        taille, de police ou de réglage, et il garde le résultat : jamais à chaque peinture. Avec
        une police ajustée, il l'appelle pour chaque taille essayée : elle doit rester rapide.

        Voici une fonction qui garde l'extension d'un nom de fichier, et revient à l'élision du
        label quand il n'y en a pas, ou qu'elle ne tient pas. Elle élide par `elided`, avec les
        trois points du label : ::

            def keepExtension(text: str, metrics: QFontMetricsF, width: float) -> str:
                stem, dot, extension = text.rpartition(".")
                tail = dot + extension
                room = width - metrics.horizontalAdvance(tail)
                right = Qt.TextElideMode.ElideRight
                if not dot or "/" in extension or room <= 0:
                    return QTextLabel.elided(text, metrics, right, width)
                return QTextLabel.elided(stem, metrics, right, room) + tail

            label.setElideFunction(keepExtension)

        Args:
            function: La fonction, ou ``None`` pour revenir à l'élision du label.

        Raises:
            TypeError: Si *function* n'est ni appelable ni ``None``.
        """
        if function is not None and not callable(function):
            raise TypeError(f"The elide function must be callable or None, got {type(function).__name__}.")
        if function is not self.__elideFunction:
            self.__elideFunction = function
            self.__relayout(geometryChanged=False)

    # ====================================================================== API state

    def isElided(self) -> bool:
        """Vrai si une partie du texte n'est pas visible : élidée, coupée par le rectangle ou sous la dernière ligne.

        L'état se calcule pour la taille actuelle du label, même caché.
        """
        return self.__currentLayout().elided

    def displayedText(self) -> str:
        r"""Le texte tel qu'il est affiché, ses lignes jointes par ``\n``.

        Une coupure automatique et un saut de ligne du texte s'y écrivent de la même façon. Avec
        `Qt.TextElideMode.ElideNone`, une ligne coupée par le rectangle y figure en entier, et les
        lignes cachées sous la dernière n'y sont pas.
        """
        return "\n".join(self.__currentLayout().lines)

    def effectiveFont(self) -> QFont:
        """La police réellement employée, après l'ajustement de `fontScaling`."""
        return QFont(self.__currentLayout().font)

    @staticmethod
    def elided(text: str, metrics: QFontMetricsF, mode: Qt.TextElideMode, width: float) -> str:
        """Raccourcit *text* pour qu'il tienne dans *width* pixels, avec trois points ``...``.

        C'est l'élision du label. Elle fait comme `QFontMetricsF.elidedText`, avec une différence :
        les points de suspension sont trois points distincts, et non le caractère unique « … »
        (U+2026). Dans une petite police, ce caractère n'a que la largeur d'une lettre étroite et
        passe inaperçu : on ne voit pas qu'il reste du texte. Une fonction d'élision de
        l'appelant (`setElideFunction`) s'en sert pour élider comme le label.

        Args:
            text: Le texte à raccourcir, sans saut de ligne.
            metrics: La métrique de la police employée.
            mode: Où couper : à droite, à gauche ou au milieu. Avec `Qt.TextElideMode.ElideNone`,
                le texte est rendu tel quel.
            width: La largeur disponible, en pixels.

        Returns:
            Le texte, tel quel s'il tient ; sinon raccourci, les trois points à la place de ce
            qui manque. Une chaîne vide si même les trois points ne tiennent pas.
        """
        mode = Qt.TextElideMode(mode)
        if mode == Qt.TextElideMode.ElideNone or metrics.horizontalAdvance(text) <= width + _WidthTolerance:
            return text
        if metrics.horizontalAdvance(_Ellipsis) > width + _WidthTolerance:
            return ""
        # Qt chooses the characters to keep, with its own ellipsis, in the room that the three dots leave.
        room = width - metrics.horizontalAdvance(_Ellipsis) + metrics.horizontalAdvance(_QtEllipsis)
        while room > 0:
            parts = _ellipsisParts(text, metrics.elidedText(text, mode, room))
            if parts is not None:
                shortened = parts[0] + _Ellipsis + parts[1]
                # Kerning may make the dots a little wider than measured alone.
                if metrics.horizontalAdvance(shortened) <= width + _WidthTolerance:
                    return shortened
            room -= 1.0
        return _Ellipsis

    # ====================================================================== dimensions

    @override
    def sizeHint(self) -> QSize:
        """La taille du texte entier dans la police du label, marges et cadre compris.

        Avec un retour à la ligne, la largeur se limite à environ 80 caractères, comme dans
        `QLabel`, et la hauteur est celle des lignes à cette largeur.
        """
        font = self.font()
        metrics = QFontMetricsF(font)
        if self.__wraps():
            natural = self.__naturalWidth(font)
            width = math.ceil(min(natural, 80 * metrics.averageCharWidth()))
            lineCount = len(self.__lines(font, float(width)))
        else:
            width = self.__naturalWidth(font)
            lineCount = len(self.__lines(font, math.inf))
        if self.__maximumLineCount:
            lineCount = min(lineCount, self.__maximumLineCount)
        return self.__withMargins(width, _blockHeight(metrics, max(lineCount, 1)))

    @override
    def minimumSizeHint(self) -> QSize:
        """La plus petite taille utile du label.

        Tant que le texte peut être élidé, avec tout autre mode que `Qt.TextElideMode.ElideNone`,
        c'est la place d'une ligne de trois caractères suivis de points de suspension : un long
        texte n'empêche plus la fenêtre de rétrécir. Avec `Qt.TextElideMode.ElideNone`, comme dans
        `QLabel`, c'est la taille du texte entier, ou de son mot le plus large avec un retour à la
        ligne. Ces tailles se mesurent à la plus petite police permise par `fontScaling`.
        """
        font = self.__minimumFont()
        metrics = QFontMetricsF(font)
        if self.__elideMode != Qt.TextElideMode.ElideNone:
            start = self.__text.split("\n")[0][:3]
            width = min(metrics.horizontalAdvance(start + _Ellipsis), self.__naturalWidth(font))
            return self.__withMargins(width, metrics.height())
        if self.__wraps():
            lines = self.__lines(font, 0.0)
            width = max((advance for _, advance, _ in lines), default=0.0)
            count = min(len(lines), self.__maximumLineCount) if self.__maximumLineCount else len(lines)
            return self.__withMargins(width, _blockHeight(metrics, max(count, 1)))
        lines = self.__lines(font, math.inf)
        count = min(len(lines), self.__maximumLineCount) if self.__maximumLineCount else len(lines)
        return self.__withMargins(self.__naturalWidth(font), _blockHeight(metrics, max(count, 1)))

    @override
    def hasHeightForWidth(self) -> bool:
        """Vrai quand le texte passe à la ligne : sa hauteur dépend alors de la largeur."""
        return self.__wraps()

    @override
    def heightForWidth(self, width: int) -> int:
        """La hauteur des lignes du texte quand le label a la largeur *width*, marges comprises.

        Le nombre de lignes est borné par `maximumLineCount`. Les lignes se mesurent dans la police
        du label, sans l'ajustement de `fontScaling`. Sans retour à la ligne, la hauteur ne dépend
        pas de la largeur : la méthode rend ``-1``, comme `QWidget`.

        Args:
            width: La largeur du label, cadre et marges compris.

        Returns:
            La hauteur, ou ``-1`` sans retour à la ligne.
        """
        if not self.__wraps():
            return -1
        margins = self.contentsMargins()
        contentWidth = max(0, width - margins.left() - margins.right())
        font = self.font()
        count = len(self.__lines(font, float(contentWidth)))
        if self.__maximumLineCount:
            count = min(count, self.__maximumLineCount)
        height = _blockHeight(QFontMetricsF(font), max(count, 1))
        return math.ceil(height) + margins.top() + margins.bottom()

    # ====================================================================== events

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.__relayout(geometryChanged=False)

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        kind = event.type()
        if kind == QEvent.Type.LocaleChange:
            self.__rewriteNumber()
        elif kind in (QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.LayoutDirectionChange):
            self.__relayout(geometryChanged=True)
        elif kind == QEvent.Type.ContentsRectChange:
            self.__relayout(geometryChanged=False)

    @override
    def event(self, event: QEvent) -> bool:
        """Montre le texte complet en infobulle quand il est caché en partie, sauf si le label a sa propre infobulle."""
        if event.type() == QEvent.Type.ToolTip and not self.toolTip() and self.__currentLayout().elided:
            assert isinstance(event, QHelpEvent)
            QToolTip.showText(event.globalPos(), self.__text, self)
            return True
        return super().event(event)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        laidOut = self.__currentLayout()
        lines = laidOut.lines
        if not lines:
            return
        area = self.contentsRect()
        metrics = QFontMetricsF(laidOut.font)
        alignment = QStyle.visualAlignment(self.layoutDirection(), self.__alignment)
        top = _blockTop(alignment, QRectF(area), _blockHeight(metrics, len(lines)))
        horizontal = alignment & Qt.AlignmentFlag.AlignHorizontal_Mask
        if horizontal & Qt.AlignmentFlag.AlignJustify:
            horizontal = Qt.AlignmentFlag.AlignLeft
        painter = QPainter(self)
        painter.setClipRect(area)
        painter.setFont(laidOut.font)
        for index, line in enumerate(lines):
            y = top + index * metrics.lineSpacing()
            rect = QRect(area.left(), math.floor(y), area.width(), math.ceil(metrics.height()))
            self.style().drawItemText(painter, rect, int(horizontal | Qt.AlignmentFlag.AlignVCenter), self.palette(),
                                      self.isEnabled(), line, self.foregroundRole())
        painter.end()

    # ====================================================================== protected

    def _elidedText(self, text: str, metrics: QFontMetricsF, width: float) -> str:
        """Raccourcit *text* pour qu'il tienne dans *width* pixels.

        C'est le point d'extension de l'élision. Le label l'appelle pour chaque ligne trop large,
        et pour le reste du texte à la dernière ligne visible quand il ne tient pas, sauf avec
        `Qt.TextElideMode.ElideNone`. L'implémentation par défaut appelle
        `elideFunction` si elle existe, et sinon `elided` selon `elideMode`.

        Args:
            text: Le texte trop large, sans saut de ligne.
            metrics: La métrique de la police employée.
            width: La largeur disponible, en pixels.

        Returns:
            Le texte à afficher.
        """
        if self.__elideFunction is not None:
            return self.__elideFunction(text, metrics, width)
        return QTextLabel.elided(text, metrics, self.__elideMode, width)

    # ====================================================================== private

    class _Layout(NamedTuple):
        """La mise en page affichée : les lignes, l'élision et la police employée."""

        lines: tuple[str, ...]
        """Les lignes telles qu'elles sont peintes."""
        elided: bool
        """Vrai si une partie du texte est cachée."""
        font: QFont
        """La police employée."""

    def __wraps(self) -> bool:
        """Vrai si le texte passe à la ligne au bord du label."""
        return self.__wrapMode not in (QTextOption.WrapMode.NoWrap, QTextOption.WrapMode.ManualWrap)

    def __showText(self, text: str) -> None:
        """Affiche *text* et annonce le changement."""
        if text != self.__text:
            self.__text = text
            self.__relayout(geometryChanged=True)
            self.textChanged.emit(text)

    def __rewriteNumber(self) -> None:
        """Réécrit le dernier nombre reçu, avec le format et la langue actuels."""
        if self.__number is not None:
            self.__showText(self.__numberFormat.toString(self.__number, self.locale()))

    def __relayout(self, geometryChanged: bool) -> None:
        """Recalcule la mise en page affichée, puis annonce un changement d'élision."""
        if geometryChanged:
            self.updateGeometry()
        wasElided = self.__layout.elided
        size = self.contentsRect().size()
        self.__layout = self.__laidOut(float(max(size.width(), 0)), float(max(size.height(), 0)))
        self.__layoutSize = size
        self.update()
        if self.__layout.elided != wasElided:
            self.elisionChanged.emit(self.__layout.elided)

    def __currentLayout(self) -> QTextLabel._Layout:
        """La mise en page affichée, recalculée si la taille du contenu a changé depuis.

        Un widget caché ne reçoit son `resizeEvent` qu'à son affichage : sans ce recalcul, ses
        accesseurs rendraient la mise en page de son ancienne taille.
        """
        if self.contentsRect().size() != self.__layoutSize:
            self.__relayout(geometryChanged=False)
        return self.__layout

    def __laidOut(self, width: float, height: float) -> QTextLabel._Layout:
        """La mise en page du texte dans un rectangle de *width* × *height* pixels."""
        if not self.__text:
            return QTextLabel._Layout((), False, QFont(self.font()))
        if self.__fontScaling == QTextLabel.FontScaling.Natural:
            return self.__layoutWith(self.font(), width, height)
        smallest, largest = self.__fontRange(height)
        if not self.__layoutWith(self.__sized(smallest), width, height).elided:
            low, high = smallest, largest
            if not self.__layoutWith(self.__sized(high), width, height).elided:
                low = high
            while high - low > _FontPointSizeTolerance:
                middle = (low + high) / 2
                if self.__layoutWith(self.__sized(middle), width, height).elided:
                    high = middle
                else:
                    low = middle
            return self.__layoutWith(self.__sized(low), width, height)
        return self.__layoutWith(self.__sized(smallest), width, height)

    def __layoutWith(self, font: QFont, width: float, height: float) -> QTextLabel._Layout:
        """La mise en page du texte avec la police *font*, dans un rectangle de *width* × *height*."""
        metrics = QFontMetricsF(font)
        wrapped = self.__lines(font, width if self.__wraps() else math.inf)
        visible = max(1, _fittingLineCount(metrics, height))
        if self.__maximumLineCount:
            visible = min(visible, self.__maximumLineCount)
        elideNone = self.__elideMode == Qt.TextElideMode.ElideNone
        lines: list[str] = []
        elided = False
        for index, (text, advance, start) in enumerate(wrapped[:visible]):
            if index == visible - 1 and len(wrapped) > visible:
                if elideNone:
                    lines.append(text)
                    elided = True
                    break
                rest = " ".join(self.__text.replace("\r\n", "\n")[start:].split())
                if metrics.horizontalAdvance(rest) <= width + _WidthTolerance:
                    lines.append(rest)
                else:
                    lines.append(self._elidedText(rest, metrics, width))
                    elided = True
                break
            if advance > width + _WidthTolerance:
                elided = True
                text = text if elideNone else self._elidedText(text, metrics, width)
            lines.append(text)
        return QTextLabel._Layout(tuple(lines), elided, font)

    def __lines(self, font: QFont, width: float) -> list[tuple[str, float, int]]:
        """Les lignes du texte coupé à *width* pixels : leur texte, leur largeur et leur début dans le texte."""
        if not self.__text:
            return []
        text = self.__text.replace("\r\n", "\n")
        layout = QTextLayout(text.replace("\n", _LineSeparator), font)
        option = QTextOption()
        option.setWrapMode(self.__wrapMode if self.__wraps() else QTextOption.WrapMode.NoWrap)
        layout.setTextOption(option)
        units = _QUtf16Text(text)
        lines: list[tuple[str, float, int]] = []
        layout.beginLayout()
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(min(width, _UnboundedWidth))
            start = units.index(line.textStart())
            stop = units.index(line.textStart() + line.textLength())
            lines.append((text[start:stop].rstrip("\n").rstrip(), line.naturalTextWidth(), start))
        layout.endLayout()
        return lines

    def __naturalWidth(self, font: QFont) -> float:
        """La largeur du texte sans retour à la ligne : celle de sa plus longue ligne."""
        return max((advance for _, advance, _ in self.__lines(font, math.inf)), default=0.0)

    def __fontRange(self, height: float) -> tuple[float, float]:
        """La plus petite et la plus grande taille de police essayées, en points."""
        natural = self.__pointSizeOf(self.font())
        smallest = self.__minimumFontPointSize
        if self.__fontScaling == QTextLabel.FontScaling.ShrinkToFit:
            largest = min(natural, self.__maximumFontPointSize) if self.__maximumFontPointSize > 0 else natural
        elif self.__maximumFontPointSize > 0:
            largest = self.__maximumFontPointSize
        else:
            largest = max(natural, natural * height / max(QFontMetricsF(self.font()).height(), 1.0))
        return min(smallest, largest), largest

    def __pointSizeOf(self, font: QFont) -> float:
        """La taille de *font* en points, même pour une police fixée en pixels."""
        size = font.pointSizeF()
        if size > 0:
            return size
        size = QFontInfo(font).pointSizeF()
        if size > 0:
            return size
        return QFontMetricsF(font).height() * 72 / max(self.logicalDpiY(), 1)

    def __minimumFont(self) -> QFont:
        """La police la plus petite que le label peut employer."""
        if self.__fontScaling == QTextLabel.FontScaling.Natural:
            return self.font()
        return self.__sized(self.__fontRange(0.0)[0])

    def __sized(self, pointSize: float) -> QFont:
        """La police du label, à la taille *pointSize*."""
        font = QFont(self.font())
        font.setPointSizeF(pointSize)
        return font

    def __withMargins(self, width: float, height: float) -> QSize:
        """La taille d'un contenu de *width* × *height* pixels, marges et cadre compris."""
        margins = self.contentsMargins()
        return QSize(math.ceil(width) + margins.left() + margins.right(),
                     math.ceil(height) + margins.top() + margins.bottom())

    labelText = Property(str, text, setText, notify=textChanged)
    textElideMode = Property(Qt.TextElideMode, elideMode, setElideMode, notify=elideModeChanged)
    textWrapMode = Property(QTextOption.WrapMode, wrapMode, setWrapMode, notify=wrapModeChanged)
    textMaximumLineCount = Property(int, maximumLineCount, setMaximumLineCount, notify=maximumLineCountChanged)
    textFontScaling = Property(int, fontScaling, setFontScaling, notify=fontScalingChanged)
    textMinimumFontPointSize = Property(float, minimumFontPointSize, setMinimumFontPointSize,
                                        notify=minimumFontPointSizeChanged)
    textMaximumFontPointSize = Property(float, maximumFontPointSize, setMaximumFontPointSize,
                                        notify=maximumFontPointSizeChanged)
    textAlignment = Property(Qt.AlignmentFlag, alignment, setAlignment, notify=alignmentChanged)


_Ellipsis: Final[str] = "..."             # three distinct dots: the single character is easily missed
_QtEllipsis: Final[str] = "…"        # the ellipsis of QFontMetricsF.elidedText
_LineSeparator: Final[str] = "\u2028"     # QTextLayout breaks a line on U+2028, not on "\n"
_UnboundedWidth: Final[float] = 1e7       # a line width that never wraps
_WidthTolerance: Final[float] = 0.01      # pixels: rounding of the advances
_FontPointSizeTolerance: Final[float] = 0.25


class _QUtf16Text:
    """Convertit les positions UTF-16 de Qt en positions d'une chaîne Python."""

    def __init__(self, text: str) -> None:
        self.__starts: list[int] = []
        for index, character in enumerate(text):
            self.__starts.append(index)
            if ord(character) > 0xFFFF:
                self.__starts.append(index)
        self.__length: int = len(text)

    def index(self, unit: int) -> int:
        """La position dans la chaîne Python de l'unité UTF-16 *unit*."""
        return self.__starts[unit] if unit < len(self.__starts) else self.__length


def _ellipsisParts(text: str, shortened: str) -> tuple[str, str] | None:
    """Ce que garde *shortened*, une élision de *text* par Qt : le début et la fin autour des points de suspension.

    Rend ``None`` si *shortened* n'élide rien, quand Qt a rendu le texte entier.
    """
    if not shortened:
        return "", ""
    # Qt writes "..." instead of its single character when the font lacks it.
    for marker in (_QtEllipsis, _Ellipsis):
        start = shortened.find(marker)
        while start >= 0:
            head, tail = shortened[:start], shortened[start + len(marker):]
            if text.startswith(head) and text.endswith(tail) and len(head) + len(tail) < len(text):
                return head, tail
            start = shortened.find(marker, start + 1)
    return None


def _copyOf(numberFormat: QNumberFormat) -> QNumberFormat:
    """Une copie indépendante de *numberFormat*."""
    return QNumberFormat(numberFormat.notation(), numberFormat.precision(), prefix=numberFormat.prefix(),
                         suffix=numberFormat.suffix(), groupSeparatorShown=numberFormat.isGroupSeparatorShown())


def _blockHeight(metrics: QFontMetricsF, lineCount: int) -> float:
    """La hauteur de *lineCount* lignes empilées."""
    return lineCount * metrics.height() + (lineCount - 1) * metrics.leading()


def _fittingLineCount(metrics: QFontMetricsF, height: float) -> int:
    """Le nombre de lignes entières qui tiennent dans *height* pixels."""
    return math.floor((height + metrics.leading() + _WidthTolerance) / metrics.lineSpacing())


def _blockTop(alignment: Qt.AlignmentFlag, area: QRectF, blockHeight: float) -> float:
    """L'ordonnée du haut d'un bloc de lignes aligné verticalement dans *area*."""
    if alignment & Qt.AlignmentFlag.AlignTop:
        return area.top()
    if alignment & Qt.AlignmentFlag.AlignBottom:
        return area.bottom() - blockHeight
    return area.top() + (area.height() - blockHeight) / 2
