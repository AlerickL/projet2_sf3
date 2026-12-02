"""Montrer un total décomposé en parts colorées : une charge, un budget, une énergie, un mélange.

`QSegmentedBar` est la seule classe du module. Elle dessine une piste remplie de segments, un par
part du total, affiche ce total en texte et peut le comparer à des seuils pour en tirer un niveau.

Dépendances locales : aucune. Le module n'importe que PySide6 et la bibliothèque standard.
"""

from __future__ import annotations

import html
import math
import operator
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum, Flag
from typing import Final, overload, override

from PySide6.QtCore import (
    Signal, Slot, Qt, QBuffer, QByteArray, QEvent, QIODevice, QLocale, QPointF, QRect, QRectF, QSize,
)
from PySide6.QtGui import (
    QColor, QFontMetricsF, QHelpEvent, QImage, QPainter, QPainterPath, QPaintEvent, QPalette, QPen, QPixmap, QPolygonF,
    qGray,
)
from PySide6.QtWidgets import (
    QProgressBar, QSizePolicy, QStyle, QStyleOptionButton, QStyleOptionProgressBar, QToolTip, QWidget,
)


class QSegmentedBar(QWidget):
    """Widget qui montre un total décomposé en parts colorées, et le niveau de ce total.

    Une barre de progression montre une seule quantité. Bien des mesures sont pourtant des sommes :
    l'énergie d'un système est cinétique, potentielle et dissipée ; le temps d'un calcul se partage
    entre plusieurs étapes ; une solution mélange plusieurs composés. `QSegmentedBar` montre la
    somme et sa composition d'un coup d'œil. Chaque part occupe un segment de la piste, dans sa
    couleur, et le texte à côté de la piste donne le total.

    Le widget ne mesure rien lui-même. Le programme lui pousse les valeurs par `setValues`, au
    rythme qu'il choisit, même plusieurs fois par seconde : un tel appel redessine le widget sans
    recalculer la mise en page.

    .. rubric:: Segments et valeurs

    Chaque segment représente une part du total. Il a un nom, une couleur et une valeur, et il est
    repéré par son index. `addSegment` et `insertSegment` en créent un, de valeur nulle ;
    `removeSegment` et `clear` les retirent. `count` donne leur nombre, et `indexOf` retrouve un
    segment par son nom. Un index qui ne désigne aucun segment lève `IndexError`. Les segments se
    suivent sur la piste dans l'ordre des index.

    Les valeurs sont positives ou nulles, dans l'étendue de ``0`` à `maximum`. `setValues` les fixe
    toutes en un seul appel ; la liste compte exactement `count` éléments. `setValue` en fixe une
    seule. Une valeur négative, infinie ou ``NaN`` lève `ValueError`, et une liste refusée ne change
    rien. `total` donne la somme des valeurs.

    Le widget naît sans mesure : la piste est vide et le total s'affiche « — ». `clearValues` y
    ramène, par exemple quand la source s'arrête, et `hasValues` dit si une mesure est affichée.
    Après `clearValues`, toutes les valeurs valent ``0`` : un `setValue` seul laisse donc les
    autres à ``0``.

    .. rubric:: Dépassement

    Le total peut dépasser le maximum, comme une charge de 130 %. Les segments sont alors mis à
    l'échelle du total : ils remplissent toute la piste et gardent leurs proportions. Un trait
    vertical marque la position du maximum, et ce qui se trouve au-delà est le dépassement. Le
    texte donne toujours la vraie valeur du total.

    .. rubric:: Niveau

    Le total, comparé à deux seuils, donne un niveau (`Level`). Il est `Level.Critical` s'il
    atteint ``criticalThreshold × maximum``, sinon `Level.Warning` s'il atteint
    ``warningThreshold × maximum``, sinon `Level.Normal`. Les seuils sont des fractions du
    maximum : ``0.8`` veut dire 80 %. `math.inf` désactive un seuil. Aucun ordre n'est imposé entre
    les deux ; si le seuil de `Level.Warning` dépasse celui de `Level.Critical`, il n'est jamais
    atteint.

    Une condition que le widget ne connaît pas peut aussi fixer le niveau. Par exemple, deux
    barres qui montrent deux charges d'une même ressource sont toutes deux critiques quand leur
    somme dépasse la ressource, ce qu'aucune ne sait seule. `setLevelOverride` impose alors un
    niveau, qui remplace celui des seuils, plus haut ou plus bas ; `None` rend la main aux seuils.
    `level` donne le niveau effectif, et `levelChanged` en signale chaque changement. Sans mesure,
    le niveau vaut `Level.Normal` ; un niveau imposé reste mémorisé et reprend effet avec la
    mesure suivante.

    `levelIndication` dit où le niveau se voit : nulle part (le défaut), sur une pastille à côté
    du total, ou aussi sur le contour de la piste. Le contour ne change qu'au-dessus de
    `Level.Normal`. Chaque niveau a sa couleur (`setLevelColor`) et son nom (`setLevelText`).
    L'infobulle et la description accessible en donnent aussi le nom.

    Par défaut, à l'écran, seule la couleur distingue les niveaux. `setLevelShapes` donne en plus
    à la pastille une forme par niveau : un disque pour `Level.Normal`, un triangle pour
    `Level.Warning`, un losange pour `Level.Critical`. Les niveaux se distinguent alors sans la
    couleur, pour qui la perçoit mal ou sur une impression en noir et blanc. La pastille garde
    cette forme quelle que soit la piste, et celle de l'infobulle aussi.

    Sans ces formes, la pastille suit la piste (`trackStyle`). À côté d'une piste en bloc, c'est
    un disque. À côté d'une piste native, tout dépend de la bande que le style remplit. Une bande
    fine, au plus la moitié de la hauteur de la pastille, donne un court tronçon de cette bande,
    centré sur elle et arrondi comme elle. Il a son épaisseur, mais 4 pixels au moins, pour que
    sa couleur se lise. Une bande épaisse ressemble à un bloc : la pastille est alors un disque.
    Sans mesure, la pastille est vide, un disque avec les formes. Elle occupe la même place
    quelle que soit sa forme. Les
    pastilles de la légende suivent la même règle : un tronçon de bande à côté d'une bande fine,
    centré sur son étiquette, un carré sinon.

    Les seuils peuvent aussi se lire sur la piste, comme la graduation d'une jauge.
    `setThresholdMarks` choisit les seuils qui y ont un repère : deux courtes encoches face à face,
    de part et d'autre du milieu de la bande, qui laissent voir les segments. Une encoche est un
    trait de la couleur du texte (`QPalette.ColorRole.WindowText`), bordé de la couleur de fond
    des champs (`QPalette.ColorRole.Base`) : elle se lit sur un segment de toute couleur comme
    sur la piste vide, en thème clair comme en thème sombre. Les repères sont à l'échelle des segments,
    et se rapprochent donc du début de la piste quand le total dépasse le maximum. Un seuil
    infini, ou qui ne tombe pas à l'intérieur de la piste, n'a pas de repère : un seuil de
    `Level.Critical` à ``1.0`` n'en a qu'en dépassement, sous le trait du maximum.

    Un total qui ne diffère d'un seuil que par l'arrondi des réels est tenu pour l'atteindre :
    ``0.7 + 0.1`` atteint ``0.8``, comme le texte « 80% » le laisse lire. La même tolérance vaut
    pour le dépassement du maximum.

    .. rubric:: Texte

    Le total et chaque segment ont un texte, composé selon des drapeaux `TextContent` : le nom,
    la valeur absolue avec ou sans ses affixes, la part du maximum, la part du total. La part du
    maximum est la place du segment sur la piste ; la part du total est la composition, dont la
    somme fait 100 %. La valeur vient d'abord, puis les pourcentages entre parenthèses, comme
    ``21.4 mJ (36%)``.

    `totalContent` règle le texte du total, à côté de la piste. Par défaut, il donne la part du
    maximum, comme une `QProgressBar`. Sans aucun drapeau, le total n'a pas de texte et ne prend
    aucune place. `legendContent` règle le texte de chaque segment, dans la légende et
    l'infobulle ; `segmentText` le rend, sans le nom. Une classe dérivée redéfinit `textFromValue`
    pour un texte du total que les drapeaux n'expriment pas.

    Une valeur absolue peut porter un préfixe et un suffixe, comme dans une `QDoubleSpinBox` :
    `setSuffix` avec ``" mJ"`` donne ``"21.4 mJ"``. Un segment peut avoir les siens
    (`setSegmentPrefix`, `setSegmentSuffix`), sinon il suit ceux du widget. `decimals` fixe le
    nombre de décimales des valeurs et des pourcentages, et les séparateurs suivent la
    `QWidget.locale` du widget. Le signe des pourcentages et les noms des niveaux passent par
    ``tr()`` : une fois chargée la traduction des widgets d'edustem
    (``core/widgets_translation.py``), le français écrit ``"22 %"``, avec une espace insécable.

    La largeur réservée au texte ne dépend pas de la valeur affichée : elle suffit pour tout total
    jusqu'à dix fois le maximum. Un total qui passe de 7 % à 130 % ne déplace donc rien. Un total
    plus grand encore agrandit la réserve, que les valeurs suivantes ne réduisent plus. Un
    changement de maximum, de contenu, d'affixes, de décimales, de police, de style ou de langue
    la recalcule, total affiché compris. Le texte de chaque segment suit la même règle.

    .. rubric:: Modes d'affichage

    En mode `DisplayMode.Detailed`, le titre occupe une première rangée, la piste et le total la
    deuxième, et la légende la suite : pour chaque segment, une étiquette faite d'une pastille de
    sa couleur, de son nom et de son texte. En mode `DisplayMode.Compact`, tout tient sur une
    rangée : titre, piste, total. Le détail des segments passe alors dans l'infobulle. Un titre
    vide ne prend aucune place.

    .. rubric:: Légende

    Quand les étiquettes ne tiennent pas sur une rangée, `legendOverflow` décide. La largeur
    minimale du widget en dépend, jamais les valeurs affichées.

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Comportement
         - Effet
       * - `LegendOverflow.Collapse`
         - Une rangée. Les textes disparaissent par étapes, pour toutes les étiquettes à la fois :
           les pourcentages, puis la valeur, puis le nom, jusqu'aux seules pastilles. La largeur
           minimale est celle des pastilles.
       * - `LegendOverflow.Wrap`
         - Plusieurs rangées, comme un texte. La hauteur suit la largeur (`heightForWidth`). La
           largeur minimale est celle de la plus large étiquette ; plus étroite, une étiquette
           est élidée.
       * - `LegendOverflow.Elide`
         - Une rangée. Chaque étiquette se raccourcit, terminée par « … », à proportion de sa
           longueur.

    `legendSpacing` fixe l'écart entre deux étiquettes, et `legendAlignment` leur place dans
    chaque rangée : au début, à la fin, au centre, ou réparties sur toute la largeur avec
    `Qt.AlignmentFlag.AlignJustify`. L'écart réglé est alors un minimum.

    Pour aligner plusieurs barres compactes les unes sous les autres, on les place dans un
    `QFormLayout`, sans titre, avec leur nom en libellé : ::

        form.addRow("Kinetic", kineticBar)
        form.addRow("Potential", potentialBar)

    .. rubric:: Rendu

    La piste a la hauteur et la police d'une `QProgressBar` du style courant. Une `QProgressBar`
    ne sait pas peindre plusieurs couleurs, et certains styles ignorent même la sienne : le widget
    dessine donc lui-même ses segments. `trackStyle` choisit leur apparence.

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Apparence
         - Rendu
       * - `TrackStyle.Native`
         - Celui d'une `QProgressBar` du style courant. Le style dessine la piste vide, et les
           segments occupent la bande que le style remplit : une ligne fine dans certains styles,
           un bloc dans d'autres. La bande se mesure sur une vraie `QProgressBar`, rendue vide
           puis pleine, une fois par hauteur de piste. La pastille du niveau est un court tronçon
           de cette bande si elle est fine, un disque sinon ; celles de la légende, un tronçon ou
           un carré. Le contour du niveau entoure la bande à un pixel d'elle, sur des pixels
           entiers.
       * - `TrackStyle.Block`
         - Un bloc de toute la hauteur de la piste, quel que soit le style. Le fond et le contour
           viennent de la palette, et contrastent en thème clair comme en thème sombre. La
           pastille du niveau est un disque, celles de la légende des carrés.

    Les couleurs des segments viennent du programme. Un widget désactivé atténue toutes ses
    couleurs. En disposition de droite à gauche, la piste se remplit de droite à gauche.

    Les traits et les bords des segments tombent sur des pixels entiers de l'écran, même à un
    facteur d'échelle fractionnaire. À 1,25, un trait de 2 px y fait ainsi 3 pixels nets, et non
    2,5 pixels flous.

    .. rubric:: Infobulle et accessibilité

    Le survol du widget affiche une infobulle, que compose `toolTipText` : le titre, le total et
    son niveau, puis chaque segment avec sa valeur. Si le programme fixe lui-même
    `QWidget.toolTip`, ce texte l'emporte. `summaryText` donne le même résumé en texte brut. Le
    widget le recopie dans `QWidget.accessibleDescription`, pour les lecteurs d'écran : il ne faut
    donc pas y écrire soi-même. La copie suit la première mesure, chaque changement de niveau et
    chaque réglage, comme le titre, les segments ou les textes. Elle ne suit pas chaque valeur :
    un lecteur d'écran n'est pas sollicité au rythme des mesures. Entre deux changements de
    niveau, la description garde donc les valeurs de sa dernière copie. Le titre sert de
    `QWidget.accessibleName`, tant que le programme n'en fixe pas un autre.

    See Also:
        `QProgressBar`, `QStateIndicatorBar`.
    """

    class Level(Enum):
        """Le niveau du total. Voir `level`."""

        Normal = 0
        """Sous les deux seuils."""
        Warning = 1
        """Le seuil `warningThreshold` atteint."""
        Critical = 2
        """Le seuil `criticalThreshold` atteint."""

    class LevelIndication(Enum):
        """Où le niveau se voit. Voir `levelIndication`."""

        Hidden = 0
        """Nulle part. Le niveau reste disponible par `level`."""
        Dot = 1
        """Sur une pastille de la couleur du niveau, à côté du total. Sa forme suit la piste : un
        court tronçon de bande en `TrackStyle.Native` quand la bande est fine, un disque sinon.
        Avec `hasLevelShapes`, elle est celle du niveau."""
        DotAndTrack = 2
        """Sur la pastille, et sur le contour de la piste au-dessus de `Level.Normal`. En
        `TrackStyle.Native`, le contour entoure la bande remplie."""

    class ThresholdMark(Flag):
        """Les seuils qui ont un repère sur la piste. Voir `thresholdMarks`.

        Les drapeaux se combinent par ``|``. Aucun drapeau, ``ThresholdMark(0)``, ne trace aucun
        repère.
        """

        Warning = 1
        """Un repère à la position de `warningThreshold`."""
        Critical = 2
        """Un repère à la position de `criticalThreshold`."""

    class DisplayMode(Enum):
        """La disposition du widget. Voir `displayMode`."""

        Detailed = 0
        """Trois rangées : le titre, la piste et le total, puis la légende des segments."""
        Compact = 1
        """Une rangée : le titre, la piste et le total. Le détail passe dans l'infobulle."""

    class TrackStyle(Enum):
        """L'apparence de la piste. Voir `trackStyle`."""

        Native = 0
        """Celle d'une `QProgressBar` du style courant : le style dessine la piste vide, et les
        segments occupent la bande que le style remplit. Une ligne fine dans certains styles."""
        Block = 1
        """Un bloc de la hauteur de la piste, avec un contour tiré de la palette, quel que soit le
        style."""

    class TextContent(Flag):
        """Ce que montre un texte : celui de chaque segment, ou celui du total.

        Voir `legendContent` et `totalContent`. Les drapeaux se combinent par ``|``. Aucun drapeau,
        ``TextContent(0)``, ne montre rien.
        """

        Name = 1
        """Le nom du segment, dans la légende. Sans effet sur le total ; l'infobulle donne
        toujours le nom."""
        Value = 2
        """La valeur absolue, avec les décimales de `decimals`."""
        Affixes = 4
        """Le préfixe et le suffixe autour de la valeur absolue. Sans effet sans `TextContent.Value`."""
        PercentOfMaximum = 8
        """La part du maximum, en pourcentage : la place sur la piste."""
        PercentOfTotal = 16
        """La part du total, en pourcentage : la composition, dont la somme fait 100 %. Sans effet
        sur le total."""

    class LegendOverflow(Enum):
        """Ce que fait la légende quand ses étiquettes ne tiennent pas sur une rangée.

        Voir `legendOverflow`.
        """

        Collapse = 0
        """Une rangée ; les textes disparaissent par étapes, jusqu'aux seules pastilles."""
        Wrap = 1
        """Plusieurs rangées ; la hauteur suit la largeur."""
        Elide = 2
        """Une rangée ; chaque étiquette se raccourcit, terminée par « … »."""

    levelChanged = Signal(Level, arguments=["level"])
    """Émis quand le niveau effectif change, quelle qu'en soit la cause.

    Les valeurs, le maximum, les seuils, un niveau imposé, le retrait d'un segment ou `clearValues`
    peuvent le changer.
    Redonner le même niveau n'émet rien.

    Args:
        level: Le nouveau niveau.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, title: str = "", parent: QWidget | None = None) -> None: ...

    def __init__(self, title: str | QWidget | None = "", parent: QWidget | None = None) -> None:
        """Construit une barre sans segment et sans mesure.

        Comme `QGroupBox`, le constructeur a deux formes : ``QSegmentedBar(parent)`` et
        ``QSegmentedBar(title, parent)``. Un premier argument qui est un widget, ou ``None``, est
        le parent.

        Args:
            title: Le titre, vide pour n'en afficher aucun.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if title is None or isinstance(title, QWidget):  # QSegmentedBar(parent), as QGroupBox(parent)
            if parent is not None:
                raise TypeError("QSegmentedBar(parent) prend le parent seul")
            title, parent = "", title
        super().__init__(parent)
        self.__segments: list[QSegmentedBar._Segment] = []
        self.__hasValues: bool = False
        self.__maximum: float = 1.0
        self.__warningThreshold: float = 0.8
        self.__criticalThreshold: float = 1.0
        self.__levelOverride: QSegmentedBar.Level | None = None
        self.__level: QSegmentedBar.Level = self.Level.Normal
        self.__levelColors: dict[QSegmentedBar.Level, QColor] = {
            self.Level.Normal: QColor(_Green), self.Level.Warning: QColor(_Amber), self.Level.Critical: QColor(_Red),
        }
        # None stands for the translated default, which follows a change of language.
        self.__levelTexts: dict[QSegmentedBar.Level, str | None] = dict.fromkeys(self.Level)
        self.__levelIndication: QSegmentedBar.LevelIndication = self.LevelIndication.Hidden
        self.__levelShapes: bool = False
        self.__thresholdMarks: QSegmentedBar.ThresholdMark = self.ThresholdMark(0)
        self.__displayMode: QSegmentedBar.DisplayMode = self.DisplayMode.Detailed
        self.__title: str = ""
        self.__decimals: int = 0
        self.__textReserve: int = -1
        self.__prefix: str = ""
        self.__suffix: str = ""
        self.__totalContent: QSegmentedBar.TextContent = self.TextContent.PercentOfMaximum
        self.__legendContent: QSegmentedBar.TextContent = self.TextContent.Name | self.TextContent.PercentOfMaximum
        self.__legendReserves: dict[int, list[int]] = {}  # reserved text widths, by content
        self.__legendOverflow: QSegmentedBar.LegendOverflow = self.LegendOverflow.Collapse
        self.__legendSpacing: int = -1
        self.__legendAlignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft
        self.__trackStyle: QSegmentedBar.TrackStyle = self.TrackStyle.Native
        self.__nativeBands: dict[tuple[object, ...], QRectF] = {}
        self.__nativeGrooves: dict[tuple[object, ...], QPixmap] = {}
        # Where the origin falls within a device pixel, measured at each paint: a child widget may
        # start inside a device pixel at a fractional ratio.
        self.__deviceOffset: QPointF = QPointF()

        self.__applySizePolicy()
        self.setTitle(title)
        self.__syncAccessibleDescription()

    # ================================================================ segments

    def count(self) -> int:
        """Le nombre de segments."""
        return len(self.__segments)

    @Slot(str, object, result=int)
    def addSegment(self, name: str, color: QColor | Qt.GlobalColor | str) -> int:
        """Ajoute un segment de valeur nulle, après les autres.

        Args:
            name: Le nom du segment, dans la légende et l'infobulle.
            color: La couleur du segment.

        Returns:
            L'index du nouveau segment.

        Raises:
            ValueError: Si *color* n'est pas une couleur valide.
        """
        return self.insertSegment(len(self.__segments), name, color)

    @Slot(int, str, object, result=int)
    def insertSegment(self, index: int, name: str, color: QColor | Qt.GlobalColor | str) -> int:
        """Insère un segment de valeur nulle à l'index *index*.

        Les segments suivants avancent d'un index.

        Args:
            index: L'index du nouveau segment, de ``0`` à `count` compris.
            name: Le nom du segment.
            color: La couleur du segment.

        Returns:
            L'index du nouveau segment.

        Raises:
            IndexError: Si *index* est hors de ``0`` à `count`.
            ValueError: Si *color* n'est pas une couleur valide.
        """
        if not 0 <= index <= len(self.__segments):
            raise IndexError(f"segment index {index} out of range 0..{len(self.__segments)}")
        self.__segments.insert(index, self._Segment(name, _checkedColor(color)))
        self.__segmentsChanged()
        return index

    @Slot(int)
    def removeSegment(self, index: int) -> None:
        """Retire le segment *index*. Le total et le niveau en tiennent compte.

        Args:
            index: L'index du segment.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
        """
        self.__checkIndex(index)
        del self.__segments[index]
        self.__segmentsChanged()
        self.__refreshLevel()

    @Slot()
    def clear(self) -> None:
        """Retire tous les segments. L'état de mesure ne change pas."""
        if self.__segments:
            self.__segments.clear()
            self.__segmentsChanged()
            self.__refreshLevel()

    def indexOf(self, name: str) -> int:
        """Rend l'index du premier segment nommé *name*.

        Args:
            name: Le nom cherché.

        Returns:
            L'index du segment, ou ``-1`` si aucun ne porte ce nom.
        """
        return next((index for index, segment in enumerate(self.__segments) if segment.name == name), -1)

    def segmentName(self, index: int) -> str:
        """Le nom du segment *index*, dans la légende et l'infobulle.

        Un *index* qui ne désigne aucun segment lève `IndexError`.

        Par défaut : le nom donné à la création.
        """
        self.__checkIndex(index)
        return self.__segments[index].name

    @Slot(int, str)
    def setSegmentName(self, index: int, name: str) -> None:
        """Fixe le nom du segment *index*.

        Args:
            index: L'index du segment.
            name: Son nouveau nom.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
        """
        self.__checkIndex(index)
        if self.__segments[index].name != name:
            self.__segments[index].name = name
            self.__segmentsChanged()

    def segmentColor(self, index: int) -> QColor:
        """La couleur du segment *index*, en copie.

        Un *index* qui ne désigne aucun segment lève `IndexError`.

        Par défaut : la couleur donnée à la création.
        """
        self.__checkIndex(index)
        return QColor(self.__segments[index].color)

    @Slot(int, object)
    def setSegmentColor(self, index: int, color: QColor | Qt.GlobalColor | str) -> None:
        """Fixe la couleur du segment *index*.

        Args:
            index: L'index du segment.
            color: Sa nouvelle couleur.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
            ValueError: Si *color* n'est pas une couleur valide.
        """
        self.__checkIndex(index)
        self.__segments[index].color = _checkedColor(color)
        self.update()

    def segmentPrefix(self, index: int) -> str | None:
        """Le préfixe propre au segment *index*, ou `None` s'il suit `prefix`.

        Un *index* qui ne désigne aucun segment lève `IndexError`.

        Par défaut : `None`.
        """
        self.__checkIndex(index)
        return self.__segments[index].prefix

    @Slot(int, object)
    def setSegmentPrefix(self, index: int, prefix: str | None) -> None:
        """Fixe le préfixe propre au segment *index*.

        Args:
            index: L'index du segment.
            prefix: Son préfixe, ou `None` pour suivre `prefix`.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
        """
        self.__checkIndex(index)
        self.__segments[index].prefix = prefix
        self.__legendChanged()

    def segmentSuffix(self, index: int) -> str | None:
        """Le suffixe propre au segment *index*, ou `None` s'il suit `suffix`.

        Un *index* qui ne désigne aucun segment lève `IndexError`.

        Par défaut : `None`.
        """
        self.__checkIndex(index)
        return self.__segments[index].suffix

    @Slot(int, object)
    def setSegmentSuffix(self, index: int, suffix: str | None) -> None:
        """Fixe le suffixe propre au segment *index*.

        Args:
            index: L'index du segment.
            suffix: Son suffixe, ou `None` pour suivre `suffix`.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
        """
        self.__checkIndex(index)
        self.__segments[index].suffix = suffix
        self.__legendChanged()

    def segmentText(self, index: int) -> str:
        """Rend le texte du segment *index*, sans son nom, d'après `legendContent`.

        La valeur absolue vient d'abord, puis les pourcentages entre parenthèses, comme
        ``21.4 mJ (36%)``. Sans valeur absolue, les pourcentages viennent seuls. Sans mesure, le
        texte est « — », ou vide si `legendContent` ne demande ni valeur ni pourcentage.

        Args:
            index: L'index du segment.

        Returns:
            Le texte du segment.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
        """
        self.__checkIndex(index)
        return self.__segmentTextFor(index, self.__legendContent)

    # ================================================================== values

    def values(self) -> list[float]:
        """Les valeurs des segments, dans l'ordre des index.

        Par défaut : ``0`` pour chacun, comme après `clearValues`.
        """
        return [segment.value for segment in self.__segments]

    @Slot(list)
    def setValues(self, values: Sequence[float]) -> None:
        """Fixe les valeurs de tous les segments, en un seul appel.

        La liste est vérifiée en entier avant tout changement. Le widget quitte l'état sans mesure.

        Args:
            values: Une valeur par segment, dans l'ordre des index.

        Raises:
            ValueError: Si la liste ne compte pas `count` éléments, ou si une valeur est négative,
                infinie ou ``NaN``.
        """
        if len(values) != len(self.__segments):
            raise ValueError(f"expected {len(self.__segments)} values, got {len(values)}")
        checked = [_checkedValue(value) for value in values]
        for segment, value in zip(self.__segments, checked):
            segment.value = value
        self.__valuesChanged()

    def value(self, index: int) -> float:
        """La valeur du segment *index*.

        Un *index* qui ne désigne aucun segment lève `IndexError`.

        Par défaut : ``0``, comme après `clearValues`.
        """
        self.__checkIndex(index)
        return self.__segments[index].value

    @Slot(int, float)
    def setValue(self, index: int, value: float) -> None:
        """Fixe la valeur du segment *index*. Le widget quitte l'état sans mesure.

        Args:
            index: L'index du segment.
            value: Sa nouvelle valeur.

        Raises:
            IndexError: Si *index* ne désigne aucun segment.
            ValueError: Si *value* est négative, infinie ou ``NaN``.
        """
        self.__checkIndex(index)
        self.__segments[index].value = _checkedValue(value)
        self.__valuesChanged()

    @Slot()
    def clearValues(self) -> None:
        """Passe à l'état sans mesure : piste vide, total « — », toutes les valeurs à ``0``."""
        for segment in self.__segments:
            segment.value = 0.0
        self.__hasValues = False
        self.update()
        self.__syncAccessibleDescription()
        self.__refreshLevel()

    def hasValues(self) -> bool:
        """Vrai si une mesure est affichée, faux dans l'état sans mesure, celui où le widget naît."""
        return self.__hasValues

    def total(self) -> float:
        """La somme des valeurs des segments, nulle sans mesure."""
        return math.fsum(segment.value for segment in self.__segments)

    def maximum(self) -> float:
        """Le haut de l'étendue des valeurs, celui d'une piste pleine et de 100 %.

        Par défaut : ``1.0``.
        """
        return self.__maximum

    @Slot(float)
    def setMaximum(self, maximum: float) -> None:
        """Fixe le haut de l'étendue des valeurs.

        Args:
            maximum: Le nouveau maximum.

        Raises:
            ValueError: Si *maximum* n'est pas un nombre fini strictement positif.
        """
        maximum = float(maximum)
        if not (math.isfinite(maximum) and maximum > 0.0):
            raise ValueError(f"maximum must be finite and positive, got {maximum}")
        if maximum != self.__maximum:
            self.__maximum = maximum
            self.__textChanged()
            self.__refreshLevel()

    # =================================================================== level

    def level(self) -> Level:
        """Le niveau effectif : celui qui est imposé, sinon celui des seuils.

        Sans mesure, il vaut `Level.Normal`.
        """
        return self.__level

    def warningThreshold(self) -> float:
        """Le seuil de `Level.Warning`, en fraction du maximum.

        Par défaut : ``0.8``.
        """
        return self.__warningThreshold

    @Slot(float)
    def setWarningThreshold(self, threshold: float) -> None:
        """Fixe le seuil de `Level.Warning`.

        Args:
            threshold: Une fraction du maximum, ou `math.inf` pour désactiver ce niveau.

        Raises:
            ValueError: Si *threshold* est négatif ou ``NaN``.
        """
        self.__warningThreshold = _checkedThreshold(threshold)
        if self.__thresholdMarks:
            self.update()
        self.__refreshLevel()

    def criticalThreshold(self) -> float:
        """Le seuil de `Level.Critical`, en fraction du maximum.

        Par défaut : ``1.0``.
        """
        return self.__criticalThreshold

    @Slot(float)
    def setCriticalThreshold(self, threshold: float) -> None:
        """Fixe le seuil de `Level.Critical`.

        Args:
            threshold: Une fraction du maximum, ou `math.inf` pour désactiver ce niveau.

        Raises:
            ValueError: Si *threshold* est négatif ou ``NaN``.
        """
        self.__criticalThreshold = _checkedThreshold(threshold)
        if self.__thresholdMarks:
            self.update()
        self.__refreshLevel()

    def levelOverride(self) -> Level | None:
        """Le niveau imposé de l'extérieur, ou `None` si les seuils décident.

        Par défaut : `None`.
        """
        return self.__levelOverride

    @Slot(object)
    def setLevelOverride(self, level: Level | None) -> None:
        """Impose un niveau, qui remplace celui des seuils, ou rend la main aux seuils.

        Args:
            level: Le niveau imposé, ou `None`.

        Raises:
            TypeError: Si *level* n'est ni un `Level` ni `None`.
        """
        if level is not None:
            _checkEnum(level, self.Level)
        if level != self.__levelOverride:
            self.__levelOverride = level
            self.__refreshLevel()

    def levelColor(self, level: Level) -> QColor:
        """La couleur du niveau *level*.

        Par défaut : vert ``#2e7d32``, ambre ``#f9a825`` et rouge ``#c62828``, du plus bas au plus
        haut.

        Args:
            level: Le niveau.

        Returns:
            Une copie de sa couleur.

        Raises:
            TypeError: Si *level* n'est pas un `Level`.
        """
        _checkEnum(level, self.Level)
        return QColor(self.__levelColors[level])

    @Slot(Level, object)
    def setLevelColor(self, level: Level, color: QColor | Qt.GlobalColor | str) -> None:
        """Fixe la couleur du niveau *level*.

        Args:
            level: Le niveau.
            color: Sa nouvelle couleur.

        Raises:
            TypeError: Si *level* n'est pas un `Level`.
            ValueError: Si *color* n'est pas une couleur valide.
        """
        _checkEnum(level, self.Level)
        self.__levelColors[level] = _checkedColor(color)
        self.update()

    def levelText(self, level: Level) -> str:
        """Le nom du niveau *level*, dans l'infobulle et la description accessible.

        Par défaut : « Normal », « Warning » et « Critical », traduits dans la langue courante.

        Args:
            level: Le niveau.

        Returns:
            Son nom.

        Raises:
            TypeError: Si *level* n'est pas un `Level`.
        """
        _checkEnum(level, self.Level)
        text = self.__levelTexts[level]
        if text is not None:
            return text
        match level:
            case self.Level.Normal:
                return self.tr("Normal")
            case self.Level.Warning:
                return self.tr("Warning")
            case self.Level.Critical:
                return self.tr("Critical")

    @Slot(Level, str)
    def setLevelText(self, level: Level, text: str) -> None:
        """Fixe le nom du niveau *level*, par exemple « Overload » pour un courant.

        Le nom fixé ne suit plus un changement de langue.

        Args:
            level: Le niveau.
            text: Son nouveau nom.

        Raises:
            TypeError: Si *level* n'est pas un `Level`.
        """
        _checkEnum(level, self.Level)
        self.__levelTexts[level] = text
        self.__syncAccessibleDescription()

    def levelIndication(self) -> LevelIndication:
        """Où le niveau se voit : nulle part, sur une pastille, ou aussi sur la piste.

        Par défaut : `LevelIndication.Hidden`.
        """
        return self.__levelIndication

    @Slot(LevelIndication)
    def setLevelIndication(self, indication: LevelIndication) -> None:
        """Fixe où le niveau se voit.

        Args:
            indication: La nouvelle indication.

        Raises:
            TypeError: Si *indication* n'est pas un `LevelIndication`.
        """
        _checkEnum(indication, self.LevelIndication)
        if indication != self.__levelIndication:
            self.__levelIndication = indication
            self.__syncAccessibleDescription()
            self.__refreshGeometry()

    def hasLevelShapes(self) -> bool:
        """Vrai si la pastille du niveau a une forme par niveau, en plus de sa couleur.

        Un disque pour `Level.Normal`, un triangle pour `Level.Warning`, un losange pour
        `Level.Critical` : les niveaux se distinguent sans la couleur. La forme vaut à côté de
        toute piste, une bande native fine comprise, et dans l'infobulle. Sans mesure, la pastille
        est un disque vide. Sans effet si `levelIndication` vaut `LevelIndication.Hidden`.

        Par défaut : ``False``, la couleur seule.
        """
        return self.__levelShapes

    @Slot(bool)
    def setLevelShapes(self, shapes: bool) -> None:
        """Donne ou retire une forme par niveau à la pastille du niveau.

        Args:
            shapes: Vrai pour une forme par niveau, faux pour la couleur seule.
        """
        shapes = bool(shapes)
        if shapes != self.__levelShapes:
            self.__levelShapes = shapes
            self.update()

    def thresholdMarks(self) -> ThresholdMark:
        """Les seuils qui ont un repère sur la piste, comme la graduation d'une jauge.

        Le repère d'un seuil se place à ``seuil × maximum``, à l'échelle des segments. Un seuil
        infini, ou qui ne tombe pas à l'intérieur de la piste, n'a pas de repère.

        Par défaut : ``ThresholdMark(0)``, aucun repère.
        """
        return self.__thresholdMarks

    @Slot(ThresholdMark)
    def setThresholdMarks(self, marks: ThresholdMark) -> None:
        """Fixe les seuils qui ont un repère sur la piste.

        Args:
            marks: Une combinaison de drapeaux `ThresholdMark`.

        Raises:
            TypeError: Si *marks* n'est pas un `ThresholdMark`.
        """
        _checkEnum(marks, self.ThresholdMark)
        if marks != self.__thresholdMarks:
            self.__thresholdMarks = marks
            self.update()

    # ==================================================================== text

    def title(self) -> str:
        """Le titre, avant la piste ou au-dessus d'elle selon `displayMode`.

        Un titre vide ne prend aucune place. Par défaut : vide.
        """
        return self.__title

    @Slot(str)
    def setTitle(self, title: str) -> None:
        """Fixe le titre.

        Le titre devient aussi `QWidget.accessibleName`, sauf si le programme a fixé un autre nom.

        Args:
            title: Le nouveau titre.
        """
        if self.accessibleName() == self.__title:
            self.setAccessibleName(title)
        self.__title = title
        self.__syncAccessibleDescription()
        self.__refreshGeometry()

    def decimals(self) -> int:
        """Le nombre de décimales des valeurs absolues et des pourcentages.

        Par défaut : ``0``.
        """
        return self.__decimals

    @Slot(int)
    def setDecimals(self, decimals: int) -> None:
        """Fixe le nombre de décimales.

        Args:
            decimals: Le nouveau nombre.

        Raises:
            TypeError: Si *decimals* n'est pas un entier.
            ValueError: Si *decimals* est négatif.
        """
        decimals = operator.index(decimals)
        if decimals < 0:
            raise ValueError(f"decimals must not be negative, got {decimals}")
        self.__decimals = decimals
        self.__textChanged()

    def textFromValue(self, value: float) -> str:
        """Rend le texte du total *value*, d'après `totalContent`.

        La valeur absolue vient d'abord, puis la part du maximum entre parenthèses, comme
        ``59.2 mJ (100%)``. Les nombres suivent la `QWidget.locale` du widget, sans séparateur de
        milliers. Une classe dérivée peut redéfinir cette fonction pour un texte que les drapeaux
        n'expriment pas. Le widget s'en sert pour le total et pour mesurer sa place, sauf si
        `totalContent` est vide : le total n'a alors aucun texte.

        Args:
            value: Le total, dans l'unité des valeurs.

        Returns:
            Son texte.
        """
        content = self.__totalContent & ~(self.TextContent.Name | self.TextContent.PercentOfTotal)
        return self.__composeText(value, 1.0, content, self.__prefix, self.__suffix)

    def displayMode(self) -> DisplayMode:
        """La disposition : détaillée, avec la légende, ou compacte, sur une rangée.

        Par défaut : `DisplayMode.Detailed`.
        """
        return self.__displayMode

    @Slot(DisplayMode)
    def setDisplayMode(self, mode: DisplayMode) -> None:
        """Fixe la disposition.

        Args:
            mode: La nouvelle disposition.

        Raises:
            TypeError: Si *mode* n'est pas un `DisplayMode`.
        """
        _checkEnum(mode, self.DisplayMode)
        if mode != self.__displayMode:
            self.__displayMode = mode
            self.__applySizePolicy()
            self.__refreshGeometry()

    def prefix(self) -> str:
        """Le texte placé avant chaque valeur absolue, comme `QDoubleSpinBox.prefix`.

        Il précède la valeur du total, et celle de chaque segment qui n'a pas son propre préfixe
        (`setSegmentPrefix`). Il ne paraît qu'avec `TextContent.Affixes`. Par défaut : vide.
        """
        return self.__prefix

    @Slot(str)
    def setPrefix(self, prefix: str) -> None:
        self.__prefix = prefix
        self.__textChanged()

    def suffix(self) -> str:
        """Le texte placé après chaque valeur absolue, comme `QDoubleSpinBox.suffix`.

        Une unité s'y écrit avec son espace : ``" mJ"``. Il suit la valeur du total, et celle de
        chaque segment qui n'a pas son propre suffixe (`setSegmentSuffix`). Il ne paraît qu'avec
        `TextContent.Affixes`.

        Par défaut : vide.
        """
        return self.__suffix

    @Slot(str)
    def setSuffix(self, suffix: str) -> None:
        self.__suffix = suffix
        self.__textChanged()

    def totalContent(self) -> TextContent:
        """Ce que montre le texte du total, à côté de la piste.

        Sans aucun drapeau, le total n'a pas de texte et ne prend aucune place. `TextContent.Name`
        et `TextContent.PercentOfTotal` sont sans effet sur lui.

        Par défaut : `TextContent.PercentOfMaximum`.
        """
        return self.__totalContent

    @Slot(TextContent)
    def setTotalContent(self, content: TextContent) -> None:
        """Fixe ce que montre le texte du total.

        Args:
            content: Une combinaison de drapeaux `TextContent`.

        Raises:
            TypeError: Si *content* n'est pas un `TextContent`.
        """
        _checkEnum(content, self.TextContent)
        if content != self.__totalContent:
            self.__totalContent = content
            self.__textChanged()

    def legendContent(self) -> TextContent:
        """Ce que montre le texte de chaque segment, dans la légende et l'infobulle.

        Par défaut : ``TextContent.Name | TextContent.PercentOfMaximum``.
        """
        return self.__legendContent

    @Slot(TextContent)
    def setLegendContent(self, content: TextContent) -> None:
        """Fixe ce que montre le texte de chaque segment.

        Args:
            content: Une combinaison de drapeaux `TextContent`.

        Raises:
            TypeError: Si *content* n'est pas un `TextContent`.
        """
        _checkEnum(content, self.TextContent)
        if content != self.__legendContent:
            self.__legendContent = content
            self.__legendChanged()

    def legendOverflow(self) -> LegendOverflow:
        """Ce que fait la légende quand ses étiquettes ne tiennent pas sur une rangée.

        Par défaut : `LegendOverflow.Collapse`.
        """
        return self.__legendOverflow

    @Slot(LegendOverflow)
    def setLegendOverflow(self, overflow: LegendOverflow) -> None:
        """Fixe ce que fait la légende quand ses étiquettes ne tiennent pas sur une rangée.

        Args:
            overflow: Le nouveau comportement.

        Raises:
            TypeError: Si *overflow* n'est pas un `LegendOverflow`.
        """
        _checkEnum(overflow, self.LegendOverflow)
        if overflow != self.__legendOverflow:
            self.__legendOverflow = overflow
            self.__applySizePolicy()
            self.__refreshGeometry()

    def legendSpacing(self) -> int:
        """L'écart entre deux étiquettes de la légende, en pixels, ou ``-1`` pour celui du style.

        Avec `Qt.AlignmentFlag.AlignJustify`, c'est un écart minimal. Par défaut : ``-1``.
        """
        return self.__legendSpacing

    @Slot(int)
    def setLegendSpacing(self, spacing: int) -> None:
        """Fixe l'écart entre deux étiquettes de la légende.

        Args:
            spacing: L'écart en pixels, ou ``-1`` pour celui du style.

        Raises:
            ValueError: Si *spacing* est inférieur à ``-1``.
        """
        if spacing < -1:
            raise ValueError(f"spacing must be -1 or more, got {spacing}")
        if spacing != self.__legendSpacing:
            self.__legendSpacing = spacing
            self.__refreshGeometry()

    def legendAlignment(self) -> Qt.AlignmentFlag:
        """La place des étiquettes dans chaque rangée de la légende.

        `Qt.AlignmentFlag.AlignLeft`, `Qt.AlignmentFlag.AlignRight` et
        `Qt.AlignmentFlag.AlignHCenter` placent les étiquettes au début, à la fin ou au centre ;
        la gauche et la droite s'inversent en disposition de droite à gauche.
        `Qt.AlignmentFlag.AlignJustify` répartit l'espace libre entre elles, dans toutes les
        rangées. Une rangée d'une seule étiquette commence alors au début.

        Par défaut : `Qt.AlignmentFlag.AlignLeft`.
        """
        return self.__legendAlignment

    @Slot(Qt.AlignmentFlag)
    def setLegendAlignment(self, alignment: Qt.AlignmentFlag) -> None:
        """Fixe la place des étiquettes dans chaque rangée de la légende.

        Args:
            alignment: Un alignement horizontal parmi les quatre de `legendAlignment`.

        Raises:
            ValueError: Si *alignment* n'est pas l'un de ces quatre alignements.
        """
        if alignment not in _LegendAlignments:
            raise ValueError(f"expected AlignLeft, AlignRight, AlignHCenter or AlignJustify, got {alignment!r}")
        if alignment != self.__legendAlignment:
            self.__legendAlignment = alignment
            self.update()

    def trackStyle(self) -> TrackStyle:
        """L'apparence de la piste : celle d'une `QProgressBar` du style courant, ou un bloc.

        Par défaut : `TrackStyle.Native`.
        """
        return self.__trackStyle

    @Slot(TrackStyle)
    def setTrackStyle(self, style: TrackStyle) -> None:
        """Fixe l'apparence de la piste.

        Args:
            style: La nouvelle apparence.

        Raises:
            TypeError: Si *style* n'est pas un `TrackStyle`.
        """
        _checkEnum(style, self.TrackStyle)
        if style != self.__trackStyle:
            self.__trackStyle = style
            self.update()

    # ========================================================== accessibility

    def summaryText(self) -> str:
        """Le résumé du widget en texte brut, pour les lecteurs d'écran.

        Il donne le titre, le total, le niveau s'il se voit (`levelIndication`), puis chaque
        segment avec son nom et son texte (`segmentText`), comme ``Energy: 59.2 mJ. Kinetic: 21.4
        mJ, Potential: 18.7 mJ, Dissipated: 19.1 mJ``. Il donne toujours les valeurs courantes. Le
        widget le recopie dans `QWidget.accessibleDescription` à la première mesure, à chaque
        changement de niveau et à chaque réglage, mais pas à chaque valeur.
        """
        total = self.__quantityText(self.total())
        if self.__isLevelShown():
            level = self.levelText(self.__level)
            total = self.tr("{total} ({level})").format(total=total, level=level) if total else level
        if self.__title:
            total = self.tr("{title}: {total}").format(title=self.__title, total=total) if total else self.__title
        if not self.__segments:
            return total
        entries: list[str] = []
        for index, segment in enumerate(self.__segments):
            text = self.segmentText(index)
            entries.append(self.tr("{name}: {value}").format(name=segment.name, value=text) if text
                           else segment.name)
        parts = self.tr(", ").join(entries)
        return self.tr("{total}. {parts}").format(total=total, parts=parts) if total else parts

    def toolTipText(self) -> str:
        """Le texte de l'infobulle, en HTML.

        La première ligne donne le titre en gras ; la deuxième, le total et le nom de son niveau
        s'il se voit, précédé de la pastille du niveau. Un tableau suit, une rangée par segment :
        sa pastille, son nom et son texte (`segmentText`). Les pastilles sont celles du widget,
        de même forme, en images. Les textes sont échappés.

        Une classe dérivée peut redéfinir cette fonction pour composer un autre texte, brut ou
        HTML. Une chaîne vide n'affiche aucune infobulle.

        Returns:
            Le texte de l'infobulle.
        """
        lines: list[str] = []
        if self.__title:
            lines.append(f"<b>{html.escape(self.__title)}</b>")
        total = self.tr("Total: {total}").format(total=html.escape(self.__quantityText(self.total())))
        if self.__isLevelShown():
            level = html.escape(self.levelText(self.__level))
            total = f"{self.__swatchHtml(None)}&nbsp;" + self.tr("{total} ({level})").format(
                total=total, level=level,
            )
        lines.append(total)
        text = "<br>".join(lines)
        if self.__segments:
            rows = "".join(
                f"<tr><td>{self.__swatchHtml(segment.color)}</td><td>{html.escape(segment.name)}</td>"
                f'<td align="right">{html.escape(self.segmentText(index))}</td></tr>'
                for index, segment in enumerate(self.__segments)
            )
            text += f'<table cellspacing="0" cellpadding="1">{rows}</table>'
        return f'<div style="white-space: nowrap;">{text}</div>'

    # ================================================================ geometry

    @override
    def sizeHint(self) -> QSize:
        """La taille du contenu, avec une piste de la largeur préférée d'une `QProgressBar`."""
        return self.__hintSize(minimum=False)

    @override
    def minimumSizeHint(self) -> QSize:
        """La taille du contenu, avec une piste à sa largeur minimale.

        La légende y compte selon `legendOverflow` : ses seules pastilles, sa plus large étiquette
        ou ses étiquettes réduites à « … ». Le titre n'est jamais élidé.
        """
        return self.__hintSize(minimum=True)

    @override
    def hasHeightForWidth(self) -> bool:
        """Vrai si la hauteur dépend de la largeur : légende détaillée en `LegendOverflow.Wrap`."""
        return (self.__displayMode == self.DisplayMode.Detailed
                and self.__legendOverflow == self.LegendOverflow.Wrap and bool(self.__segments))

    @override
    def heightForWidth(self, width: int) -> int:
        """La hauteur pour la largeur *width* : autant de rangées de légende qu'il en faut.

        Args:
            width: La largeur du widget.

        Returns:
            Sa hauteur, ou ``-1`` si elle ne dépend pas de la largeur.
        """
        if not self.hasHeightForWidth():
            return -1
        margins = self.contentsMargins()
        content = width - margins.left() - margins.right()
        return self.__contentHeight(content, self.__metrics()) + margins.top() + margins.bottom()

    # ================================================================== events

    @override
    def event(self, event: QEvent) -> bool:
        # The tooltip is composed on demand, never at each value.
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent) and not self.toolTip():
            text = self.toolTipText()
            if text:
                QToolTip.showText(event.globalPos(), text, self, self.rect())
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        # Texts and their widths depend on the font, the style, the locale and the language;
        # positions on the direction; the native track on the style and the font.
        super().changeEvent(event)
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self.__nativeBands.clear()
            self.__nativeGrooves.clear()
        if event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.LocaleChange,
                            QEvent.Type.LanguageChange):
            self.__textChanged()
        elif event.type() == QEvent.Type.LayoutDirectionChange:
            self.update()

    @override
    def paintEvent(self, _: QPaintEvent) -> None:
        # Title, track, level marker and total, then the legend.
        layout = self.__layout()
        enabled = self.isEnabled()
        palette = QPalette(self.palette())
        palette.setCurrentColorGroup(QPalette.ColorGroup.Normal if enabled else QPalette.ColorGroup.Disabled)
        style = self.style()
        metrics = self.fontMetrics()
        direction = self.layoutDirection()
        start = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        end = QStyle.visualAlignment(direction, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        text = QPalette.ColorRole.WindowText
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            transform = painter.deviceTransform()
            self.__deviceOffset = QPointF(transform.dx() % 1.0, transform.dy() % 1.0)
            if not layout.title.isEmpty():
                title = metrics.elidedText(self.__title, Qt.TextElideMode.ElideRight, layout.title.width())
                style.drawItemText(painter, layout.title, start, palette, enabled, title, text)
            self.__paintTrack(painter, layout.track, palette)
            if not layout.dot.isEmpty():
                self.__paintLevelMarker(painter, layout.dot, layout.track, palette)
            if not layout.total.isEmpty():
                style.drawItemText(painter, layout.total, end, palette, enabled, self.__quantityText(self.total()),
                                   text)
            for item in layout.legend:
                self.__paintSwatch(painter, item.swatch, layout.track, self.__segments[item.index].color, palette)
                for rect, label in ((item.name, item.nameText), (item.text, item.valueText)):
                    if not rect.isEmpty() and label:
                        shown = metrics.elidedText(label, Qt.TextElideMode.ElideRight, rect.width())
                        style.drawItemText(painter, rect, start, palette, enabled, shown, text)

    # ========================================================== implementation

    @dataclass
    class _Segment:
        name: str
        color: QColor
        value: float = 0.0
        prefix: str | None = None  # None follows the prefix of the widget
        suffix: str | None = None

    @dataclass
    class _Metrics:
        trackHeight: int
        trackWidth: int  # preferred width of the track, that of a QProgressBar
        trackMinimumWidth: int
        dotSize: int
        spacing: int  # between the title, the track and the total
        legendSpacing: int  # between two legend items
        labelSpacing: int  # between a dot or a swatch and its text
        rowSpacing: int
        textWidth: int  # reserved for the total, zero without a total text
        textHeight: int

    @dataclass
    class _Placed:
        # A legend item in a row, before it is positioned.
        index: int
        width: int
        nameWidth: int
        textWidth: int
        content: QSegmentedBar.TextContent
        elided: bool = False  # the name and the text share one elided label, of nameWidth

    @dataclass
    class _LegendItem:
        index: int
        swatch: QRect
        name: QRect
        text: QRect
        nameText: str
        valueText: str

    @dataclass
    class _Layout:
        title: QRect = field(default_factory=QRect)
        track: QRect = field(default_factory=QRect)
        dot: QRect = field(default_factory=QRect)
        total: QRect = field(default_factory=QRect)
        # A typed factory: a bare `list` leaves the element type unknown to a checker. The lambda
        # defers the name, which a nested class body cannot reach while QSegmentedBar is being built.
        legend: list[QSegmentedBar._LegendItem] = field(default_factory=lambda: list[QSegmentedBar._LegendItem]())

    _FrameContrast: Final[float] = 0.65  # Frame color between the background (0) and the text color (1).
    _DisabledDesaturation: Final[float] = 0.6  # Blend toward gray when disabled (0: none, 1: full gray).
    _DisabledFade: Final[float] = 0.5  # Blend toward the window background when disabled.
    _TriangleBaseRaise: Final[float] = 0.07  # Raise of the base of the Warning triangle, as a fraction of its box.
    _LevelFrameWidth: Final[float] = 2.0  # Width of the track frame that shows a level above Normal.
    _OverflowMarkWidth: Final[float] = 2.0  # Width of the line at the position of the maximum.
    _CornerRadius: Final[float] = 3.0
    _SeparatedWidth: Final[int] = 3  # Narrower segments get no separator, which would hide them.
    _NativeMarkRatio: Final[float] = 0.6  # Least height of the overflow line, as a fraction of the track.
    _ThresholdMarkRatio: Final[float] = 0.25  # Length of each notch of a threshold mark, as a fraction of that line.
    _NativeOutlineClearance: Final[float] = 1.0  # Clear room between the band and its level outline.
    # Least height of the level marker beside a native track. A thinner band, such as the line of
    # some styles, would leave too few pixels of the level color to tell the levels apart.
    _BandMarkerMinimumHeight: Final[float] = 4.0
    _NativeProbeWidth: Final[int] = 100  # Width of the QProgressBar that measures the band.
    _NativeCacheSize: Final[int] = 8  # Rendered empty tracks kept, one per size and state.
    _ReserveFactor: Final[float] = 10.0  # The reserved text width fits any total up to this many maximums.
    _Ellipsis: Final[str] = "…"

    def __checkIndex(self, index: int) -> None:
        if not 0 <= index < len(self.__segments):
            raise IndexError(f"segment index {index} out of range 0..{len(self.__segments) - 1}")

    def __segmentsChanged(self) -> None:
        self.__legendChanged()

    def __legendChanged(self) -> None:
        self.__legendReserves.clear()
        if self.__hasValues:
            self.__growTextReserve()
        self.__syncAccessibleDescription()
        self.__refreshGeometry()

    def __valuesChanged(self) -> None:
        # The description follows the first measure and each change of level, never each value:
        # a screen reader would otherwise be notified at the rate of the measures.
        first = not self.__hasValues
        self.__hasValues = True
        self.__growTextReserve()
        self.update()
        if not self.__refreshLevel() and first:
            self.__syncAccessibleDescription()

    def __textChanged(self) -> None:
        self.__textReserve = -1
        self.__legendReserves.clear()
        if self.__hasValues:
            self.__growTextReserve()  # the displayed total may exceed ten maximums
        self.__syncAccessibleDescription()
        self.__refreshGeometry()

    def __refreshGeometry(self) -> None:
        self.updateGeometry()
        self.update()

    def __applySizePolicy(self) -> None:
        # A wrapped legend makes the height depend on the width, as a QLabel with word wrap.
        wraps = self.__displayMode == self.DisplayMode.Detailed and self.__legendOverflow == self.LegendOverflow.Wrap
        policy = QSizePolicy(QSizePolicy.Policy.Expanding,
                             QSizePolicy.Policy.Preferred if wraps else QSizePolicy.Policy.Fixed)
        policy.setHeightForWidth(wraps)
        self.setSizePolicy(policy)

    def __refreshLevel(self) -> bool:
        # True if the level changed; the description has then followed.
        level = self.__effectiveLevel()
        if level == self.__level:
            return False
        self.__level = level
        self.update()
        self.__syncAccessibleDescription()
        self.levelChanged.emit(level)
        return True

    def __effectiveLevel(self) -> QSegmentedBar.Level:
        if not self.__hasValues:
            return self.Level.Normal
        if self.__levelOverride is not None:
            return self.__levelOverride
        total = self.total()
        if _reaches(total, self.__criticalThreshold * self.__maximum):
            return self.Level.Critical
        if _reaches(total, self.__warningThreshold * self.__maximum):
            return self.Level.Warning
        return self.Level.Normal

    def __isLevelShown(self) -> bool:
        return self.__hasValues and self.__levelIndication != self.LevelIndication.Hidden

    def __syncAccessibleDescription(self) -> None:
        self.setAccessibleDescription(self.summaryText())

    # ------------------------------------------------------------------ text

    def __showsText(self, content: QSegmentedBar.TextContent) -> bool:
        return bool(content & (self.TextContent.Value | self.TextContent.PercentOfMaximum
                               | self.TextContent.PercentOfTotal))

    def __showsTotal(self) -> bool:
        return bool(self.__totalContent & (self.TextContent.Value | self.TextContent.PercentOfMaximum))

    def __quantityText(self, value: float) -> str:
        if not self.__showsTotal():
            return ""
        return self.textFromValue(value) if self.__hasValues else self.tr("—")

    def __number(self, quantity: float) -> str:
        locale = QLocale(self.locale())
        locale.setNumberOptions(locale.numberOptions() | QLocale.NumberOption.OmitGroupSeparator)
        return locale.toString(quantity, "f", self.__decimals)

    def __composeText(self, value: float, shareOfTotal: float, content: QSegmentedBar.TextContent, prefix: str,
                      suffix: str) -> str:
        text = ""
        if content & self.TextContent.Value:
            text = self.__number(value)
            if content & self.TextContent.Affixes:
                text = f"{prefix}{text}{suffix}"
        percents: list[str] = []
        if content & self.TextContent.PercentOfMaximum:
            percents.append(self.tr("{percent}%").format(percent=self.__number(value / self.__maximum * 100.0)))
        if content & self.TextContent.PercentOfTotal:
            percents.append(self.tr("{percent}%").format(percent=self.__number(shareOfTotal * 100.0)))
        if not percents:
            return text
        joined = self.tr(", ").join(percents)
        return self.tr("{value} ({percents})").format(value=text, percents=joined) if text else joined

    def __segmentAffixes(self, index: int) -> tuple[str, str]:
        segment = self.__segments[index]
        return (self.__prefix if segment.prefix is None else segment.prefix,
                self.__suffix if segment.suffix is None else segment.suffix)

    def __segmentTextFor(self, index: int, content: QSegmentedBar.TextContent) -> str:
        if not self.__showsText(content):
            return ""
        if not self.__hasValues:
            return self.tr("—")
        total = self.total()
        value = self.__segments[index].value
        return self.__composeText(value, value / total if total > 0.0 else 0.0, content,
                                  *self.__segmentAffixes(index))

    # ------------------------------------------------------------ text width

    def __advance(self, text: str) -> int:
        # Rounded up: a width rounded to the nearest pixel may elide a text that it should fit.
        return math.ceil(QFontMetricsF(self.font()).horizontalAdvance(text))

    def __measuredWidth(self, text: str) -> int:
        # Every digit counts as the widest one, so that the width never depends on the digits shown.
        metrics = QFontMetricsF(self.font())
        digitWidth = max(metrics.horizontalAdvance(digit) for digit in "0123456789")
        others = "".join(character for character in text if not character.isdigit())
        return math.ceil(metrics.horizontalAdvance(others) + digitWidth * (len(text) - len(others)))

    def __textWidth(self) -> int:
        if self.__textReserve < 0:
            self.__textReserve = 0
            if self.__showsTotal():
                self.__textReserve = max(
                    self.__measuredWidth(self.tr("—")),
                    self.__measuredWidth(self.textFromValue(self.__maximum)),
                    self.__measuredWidth(self.textFromValue(self._ReserveFactor * self.__maximum)),
                )
        return self.__textReserve

    def __legendTextWidths(self, content: QSegmentedBar.TextContent) -> list[int]:
        # The rule of the total: room for any value up to ten maximums, whole share of the total.
        reserves = self.__legendReserves.get(content.value)
        if reserves is None:
            reserves = [0] * len(self.__segments)
            if self.__showsText(content):
                for index in range(len(self.__segments)):
                    affixes = self.__segmentAffixes(index)
                    reserves[index] = max(
                        self.__measuredWidth(self.tr("—")),
                        self.__measuredWidth(self.__composeText(self.__maximum, 1.0, content, *affixes)),
                        self.__measuredWidth(self.__composeText(
                            self._ReserveFactor * self.__maximum, 1.0, content, *affixes)),
                    )
            self.__legendReserves[content.value] = reserves
        return reserves

    def __growTextReserve(self) -> None:
        # Grows the reserves, never shrinks them, when a text no longer fits.
        grown = False
        if self.__showsTotal():
            widest = self.__measuredWidth(self.textFromValue(self.total()))
            if widest > self.__textWidth():
                self.__textReserve = widest
                grown = True
        for key, reserves in self.__legendReserves.items():
            content = self.TextContent(key)
            for index in range(len(self.__segments)):
                width = self.__measuredWidth(self.__segmentTextFor(index, content))
                if width > reserves[index]:
                    reserves[index] = width
                    grown = True
        if grown:
            self.updateGeometry()

    # ---------------------------------------------------------------- layout

    def __metrics(self) -> QSegmentedBar._Metrics:
        style = self.style()
        metrics = self.fontMetrics()

        # The measures of QProgressBar.sizeHint, through the current style.
        progress = QStyleOptionProgressBar()
        progress.initFrom(self)
        progress.state |= QStyle.StateFlag.State_Horizontal
        chunkWidth = style.pixelMetric(QStyle.PixelMetric.PM_ProgressBarChunkWidth, progress, self)
        track = style.sizeFromContents(
            QStyle.ContentsType.CT_ProgressBar, progress,
            QSize(max(9, chunkWidth) * 7 + metrics.horizontalAdvance("0") * 4, metrics.height() + 8), self,
        )

        button = QStyleOptionButton()
        button.initFrom(self)
        indicator = style.pixelMetric(QStyle.PixelMetric.PM_ExclusiveIndicatorWidth, button, self)
        if indicator <= 0:
            # A style that takes the size from a native theme may give none, as windowsvista
            # offscreen once a window has been shown: the height of a line of text stands in.
            indicator = metrics.height()
        dotSize = min(indicator, track.height())
        labelSpacing = style.pixelMetric(QStyle.PixelMetric.PM_RadioButtonLabelSpacing, button, self)
        spacing = style.pixelMetric(QStyle.PixelMetric.PM_LayoutHorizontalSpacing, None, self)
        if spacing < 0:
            spacing = metrics.horizontalAdvance("0") * 3 // 2
        rowSpacing = style.pixelMetric(QStyle.PixelMetric.PM_LayoutVerticalSpacing, None, self)
        rowSpacing = max(2, (rowSpacing if rowSpacing >= 0 else spacing) // 2)

        return self._Metrics(
            trackHeight=track.height(), trackWidth=track.width(), trackMinimumWidth=track.height() * 2,
            dotSize=dotSize, spacing=spacing,
            legendSpacing=self.__legendSpacing if self.__legendSpacing >= 0 else spacing,
            labelSpacing=max(labelSpacing, 2), rowSpacing=rowSpacing,
            textWidth=self.__textWidth(), textHeight=metrics.height(),
        )

    def __titleWidth(self) -> int:
        return self.__advance(self.__title) if self.__title else 0

    def __totalWidth(self, metrics: QSegmentedBar._Metrics) -> int:
        # The dot and the total, after the track and its spacing; zero when there is neither.
        width = metrics.textWidth
        if self.__levelIndication != self.LevelIndication.Hidden:
            width += metrics.dotSize + (metrics.labelSpacing if metrics.textWidth else 0)
        return width + metrics.spacing if width else 0

    def __placedItems(self, content: QSegmentedBar.TextContent,
                      metrics: QSegmentedBar._Metrics) -> list[QSegmentedBar._Placed]:
        showsName = bool(content & self.TextContent.Name)
        items: list[QSegmentedBar._Placed] = []
        for index, (segment, textWidth) in enumerate(zip(self.__segments, self.__legendTextWidths(content))):
            nameWidth = self.__advance(segment.name) if showsName and segment.name else 0
            width = metrics.dotSize + sum(metrics.labelSpacing + part for part in (nameWidth, textWidth) if part)
            items.append(self._Placed(index, width, nameWidth, textWidth, content))
        return items

    def __rowWidth(self, row: list[QSegmentedBar._Placed], metrics: QSegmentedBar._Metrics) -> int:
        return sum(item.width for item in row) + metrics.legendSpacing * max(0, len(row) - 1)

    def __elided(self, item: QSegmentedBar._Placed, width: int,
                 metrics: QSegmentedBar._Metrics) -> QSegmentedBar._Placed:
        # The name and the text in one label, shortened to the given item width.
        if item.width <= width or item.width == metrics.dotSize:
            return item
        least = metrics.dotSize + metrics.labelSpacing + self.__advance(self._Ellipsis)
        width = max(width, least)
        return self._Placed(item.index, width, width - metrics.dotSize - metrics.labelSpacing, 0, item.content, True)

    def __collapseStages(self) -> list[QSegmentedBar.TextContent]:
        # The percentages go first, then the value, then the name.
        content = self.__legendContent
        percents = self.TextContent.PercentOfMaximum | self.TextContent.PercentOfTotal
        stages: list[QSegmentedBar.TextContent] = []
        for stage in (content, content & ~percents, content & self.TextContent.Name, self.TextContent(0)):
            if stage not in stages:
                stages.append(stage)
        return stages

    def __legendRows(self, available: int, metrics: QSegmentedBar._Metrics) -> list[list[QSegmentedBar._Placed]]:
        if not self.__segments:
            return []
        if self.__legendOverflow == self.LegendOverflow.Collapse:
            stages = self.__collapseStages()
            for stage in stages:
                row = self.__placedItems(stage, metrics)
                if self.__rowWidth(row, metrics) <= available or stage == stages[-1]:
                    return [row]
        items = self.__placedItems(self.__legendContent, metrics)
        if self.__legendOverflow == self.LegendOverflow.Wrap:
            rows: list[list[QSegmentedBar._Placed]] = [[]]
            used = 0
            for item in items:
                item = self.__elided(item, available, metrics)
                needed = used + metrics.legendSpacing + item.width if rows[-1] else item.width
                if rows[-1] and needed > available:
                    rows.append([item])
                    used = item.width
                else:
                    rows[-1].append(item)
                    used = needed
            return rows
        if self.__rowWidth(items, metrics) <= available:
            return [items]
        # Elide: each label shrinks in proportion to its length.
        labels = [item.width - metrics.dotSize for item in items]
        budget = max(0, available - metrics.dotSize * len(items) - metrics.legendSpacing * (len(items) - 1))
        total = sum(labels)
        if total == 0:
            return [items]
        return [[self.__elided(item, metrics.dotSize + label * budget // total, metrics)
                 for item, label in zip(items, labels)]]

    def __rowPositions(self, row: list[QSegmentedBar._Placed], available: int,
                       metrics: QSegmentedBar._Metrics) -> list[int]:
        extra = max(0, available - self.__rowWidth(row, metrics))
        gap = float(metrics.legendSpacing)
        x = 0.0
        if self.__legendAlignment == Qt.AlignmentFlag.AlignRight:
            x = float(extra)
        elif self.__legendAlignment == Qt.AlignmentFlag.AlignHCenter:
            x = extra / 2
        elif self.__legendAlignment == Qt.AlignmentFlag.AlignJustify and len(row) > 1:
            gap += extra / (len(row) - 1)
        positions: list[int] = []
        for item in row:
            positions.append(round(x))
            x += item.width + gap
        return positions

    def __legendMinimumWidth(self, metrics: QSegmentedBar._Metrics) -> int:
        if not self.__segments:
            return 0
        match self.__legendOverflow:
            case self.LegendOverflow.Collapse:
                return self.__rowWidth(self.__placedItems(self.__collapseStages()[-1], metrics), metrics)
            case self.LegendOverflow.Wrap:
                return max(item.width for item in self.__placedItems(self.__legendContent, metrics))
            case self.LegendOverflow.Elide:
                items = [self.__elided(item, 0, metrics) for item in self.__placedItems(self.__legendContent, metrics)]
                return self.__rowWidth(items, metrics)

    def __contentHeight(self, width: int, metrics: QSegmentedBar._Metrics) -> int:
        # The height of the content for a given content width.
        height = max(metrics.trackHeight, metrics.textHeight, metrics.dotSize)
        if self.__displayMode == self.DisplayMode.Compact:
            return height
        if self.__title:
            height += metrics.textHeight + metrics.rowSpacing
        rows = len(self.__legendRows(width, metrics))
        if rows:
            itemHeight = max(metrics.textHeight, metrics.dotSize)
            height += rows * (metrics.rowSpacing + itemHeight)
        return height

    def __hintSize(self, minimum: bool) -> QSize:
        metrics = self.__metrics()
        trackRow = (metrics.trackMinimumWidth if minimum else metrics.trackWidth) + self.__totalWidth(metrics)
        if self.__displayMode == self.DisplayMode.Compact:
            titleWidth = self.__titleWidth()
            width = trackRow + (titleWidth + metrics.spacing if titleWidth else 0)
        else:
            legend = (self.__legendMinimumWidth(metrics) if minimum
                      else self.__rowWidth(self.__placedItems(self.__legendContent, metrics), metrics))
            width = max(trackRow, self.__titleWidth(), legend)
        # A wrapped legend at its minimum width takes one row here: the layout asks heightForWidth.
        height = self.__contentHeight(width if not minimum else max(width, self.__hintSize(False).width()), metrics)
        margins = self.contentsMargins()
        return QSize(width + margins.left() + margins.right(), height + margins.top() + margins.bottom())

    def __layout(self) -> QSegmentedBar._Layout:
        # Computed from left to right, then mirrored for a right-to-left direction.
        metrics = self.__metrics()
        area = self.contentsRect()
        layout = self._Layout()
        rowHeight = max(metrics.trackHeight, metrics.textHeight, metrics.dotSize)
        left, top = area.left(), area.top()
        right = area.right() + 1

        titleWidth = self.__titleWidth()
        if self.__displayMode == self.DisplayMode.Compact:
            if titleWidth:
                titleWidth = min(titleWidth, max(0, right - left - metrics.trackMinimumWidth - self.__totalWidth(metrics)
                                                 - metrics.spacing))
                layout.title = QRect(left, top, titleWidth, rowHeight)
                left += titleWidth + metrics.spacing
        elif self.__title:
            layout.title = QRect(left, top, area.width(), metrics.textHeight)
            top += metrics.textHeight + metrics.rowSpacing

        textLeft = right - metrics.textWidth
        if metrics.textWidth:
            layout.total = QRect(textLeft, top, metrics.textWidth, rowHeight)
        if self.__levelIndication != self.LevelIndication.Hidden:
            dotLeft = textLeft - (metrics.labelSpacing if metrics.textWidth else 0) - metrics.dotSize
            layout.dot = QRect(dotLeft, top + (rowHeight - metrics.dotSize) // 2, metrics.dotSize, metrics.dotSize)
        trackRight = right - self.__totalWidth(metrics)
        layout.track = QRect(left, top + (rowHeight - metrics.trackHeight) // 2,
                             max(0, trackRight - left), metrics.trackHeight)

        if self.__displayMode == self.DisplayMode.Detailed:
            itemHeight = max(metrics.textHeight, metrics.dotSize)
            for row in self.__legendRows(area.width(), metrics):
                top += (rowHeight if not layout.legend else itemHeight) + metrics.rowSpacing
                rowHeight = itemHeight
                for item, x in zip(row, self.__rowPositions(row, area.width(), metrics)):
                    layout.legend.append(self.__legendItem(item, area.left() + x, top, itemHeight, metrics))

        direction = self.layoutDirection()

        def visual(rect: QRect) -> QRect:
            return QStyle.visualRect(direction, area, rect) if rect.isValid() else rect

        layout.title, layout.track = visual(layout.title), visual(layout.track)
        layout.dot, layout.total = visual(layout.dot), visual(layout.total)
        layout.legend = [self._LegendItem(item.index, visual(item.swatch), visual(item.name), visual(item.text),
                                          item.nameText, item.valueText) for item in layout.legend]
        return layout

    def __legendItem(self, item: QSegmentedBar._Placed, x: int, top: int, height: int,
                     metrics: QSegmentedBar._Metrics) -> QSegmentedBar._LegendItem:
        segment = self.__segments[item.index]
        swatch = QRect(x, top + (height - metrics.dotSize) // 2, metrics.dotSize, metrics.dotSize)
        x += metrics.dotSize + metrics.labelSpacing
        name = segment.name if item.content & self.TextContent.Name else ""
        text = self.__segmentTextFor(item.index, item.content)
        if item.elided:
            label = " ".join(part for part in (name, text) if part)
            return self._LegendItem(item.index, swatch, QRect(x, top, item.nameWidth, height), QRect(), label, "")
        nameRect = textRect = QRect()
        if item.nameWidth:
            nameRect = QRect(x, top, item.nameWidth, height)
            x += item.nameWidth + metrics.labelSpacing
        if item.textWidth:
            textRect = QRect(x, top, item.textWidth, height)
        return self._LegendItem(item.index, swatch, nameRect, textRect, name, text)

    # -------------------------------------------------------------- painting

    def __paintTrack(self, painter: QPainter, track: QRect, palette: QPalette) -> None:
        if track.width() < 3:
            return
        if self.__trackStyle == self.TrackStyle.Native:
            self.__paintNativeTrack(painter, track, palette)
        else:
            self.__paintBlockTrack(painter, track, palette)

    def __paintBlockTrack(self, painter: QPainter, track: QRect, palette: QPalette) -> None:
        # The frame lies on whole device pixels, whatever the device pixel ratio.
        outer = self.__deviceAlignedRect(QRectF(track))
        outline = QPainterPath()
        outline.addRoundedRect(outer.adjusted(0.5, 0.5, -0.5, -0.5), self._CornerRadius, self._CornerRadius)
        painter.fillPath(outline, palette.color(QPalette.ColorRole.Base))

        thin = self.__deviceWidth(1.0)
        inner = outer.adjusted(thin, thin, -thin, -thin)
        self.__paintSegments(painter, inner, self._CornerRadius - 1, palette)

        frameColor = _blended(palette.color(QPalette.ColorRole.Window), palette.color(QPalette.ColorRole.WindowText),
                              self._FrameContrast)
        frameWidth = thin
        if self.__isTrackMarked():
            frameColor = self.__paintedColor(self.__levelColors[self.__level], palette)
            frameWidth = self.__deviceWidth(self._LevelFrameWidth)
        frame = QPainterPath()
        inset = frameWidth / 2
        frame.addRoundedRect(outer.adjusted(inset, inset, -inset, -inset), self._CornerRadius, self._CornerRadius)
        painter.setPen(QPen(frameColor, frameWidth))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(frame)
        self.__paintScaleMarks(painter, inner, palette, inner.top(), inner.bottom())

    def __paintNativeTrack(self, painter: QPainter, track: QRect, palette: QPalette) -> None:
        # The empty track is a real QProgressBar at 0 %; the segments fill the band that the style fills.
        origin = QPointF(self.__deviceAligned(track.left(), vertical=False),
                         self.__deviceAligned(track.top(), vertical=True))
        painter.drawPixmap(origin, self.__nativeGroove(track.size()))
        left, top, right, height = self.__nativeBand(track.height())
        band = QRectF(origin.x() + left, origin.y() + top, track.width() - left - right, height)
        if band.width() <= 0.0 or band.height() <= 0.0:
            return
        radius = min(band.height() / 2, self._CornerRadius - 1)
        markHeight = max(band.height(), track.height() * self._NativeMarkRatio)
        markTop = band.center().y() - markHeight / 2
        self.__paintSegments(painter, band, radius, palette)

        if self.__isTrackMarked():
            # The band is outlined in the color of the level, within the track, on whole pixels.
            width = self.__deviceWidth(self._LevelFrameWidth)
            gap = self.__deviceWidth(self._NativeOutlineClearance) + width / 2
            inset = width / 2
            outline = band.adjusted(-gap, -gap, gap, gap).intersected(
                QRectF(track).adjusted(inset, inset, -inset, -inset))
            outline = QRectF(
                QPointF(self.__strokeAligned(outline.left(), width, vertical=False),
                        self.__strokeAligned(outline.top(), width, vertical=True)),
                QPointF(self.__strokeAligned(outline.right(), width, vertical=False),
                        self.__strokeAligned(outline.bottom(), width, vertical=True)))
            path = QPainterPath()
            path.addRoundedRect(outline, radius + gap, radius + gap)
            painter.setPen(QPen(self.__paintedColor(self.__levelColors[self.__level], palette), width))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
        self.__paintScaleMarks(painter, band, palette, markTop, markTop + markHeight)

    def __deviceWidth(self, width: float) -> float:
        # The nearest width of whole device pixels, one at least: 2 px make 3 device pixels at 1.25.
        ratio = self.devicePixelRatioF()
        return max(1, math.floor(width * ratio + 0.5)) / ratio

    def __deviceAligned(self, position: float, *, vertical: bool, centered: bool = False) -> float:
        # The nearest device pixel boundary along an axis, or the nearest middle of a device pixel
        # if centered, counted from where the origin of the widget falls in the device. A half
        # rounds up, never to even, so that a shape lands alike wherever it is drawn.
        ratio = self.devicePixelRatioF()
        offset = self.__deviceOffset.y() if vertical else self.__deviceOffset.x()
        device = position * ratio + offset
        snapped = math.floor(device) + 0.5 if centered else math.floor(device + 0.5)
        return (snapped - offset) / ratio

    def __deviceAlignedRect(self, rect: QRectF) -> QRectF:
        return QRectF(QPointF(self.__deviceAligned(rect.left(), vertical=False),
                              self.__deviceAligned(rect.top(), vertical=True)),
                      QPointF(self.__deviceAligned(rect.right(), vertical=False),
                              self.__deviceAligned(rect.bottom(), vertical=True)))

    def __strokeAligned(self, position: float, width: float, *, vertical: bool) -> float:
        # The nearest position where a line of width, in whole device pixels, covers whole device
        # pixels: on a pixel boundary for an even width, in the middle of a pixel for an odd one.
        odd = bool(round(width * self.devicePixelRatioF()) % 2)
        return self.__deviceAligned(position, vertical=vertical, centered=odd)

    def __trackScale(self) -> float:
        # The quantity of a full track: the maximum, or the total once it exceeds the maximum.
        total = self.total()
        return total if self.__hasValues and _exceeds(total, self.__maximum) else self.__maximum

    def __paintSegments(self, painter: QPainter, area: QRectF, radius: float, palette: QPalette) -> None:
        if not (self.__hasValues and self.total() > 0.0) or area.width() < 1.0:
            return
        clip = QPainterPath()
        clip.addRoundedRect(area, radius, radius)
        painter.save()
        painter.setClipPath(clip)
        scale = self.__trackScale()
        mirrored = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        separator = palette.color(QPalette.ColorRole.Base)
        # Edges are counted in device pixels, so that none falls inside a pixel at a fractional ratio.
        ratio = self.devicePixelRatioF()
        left = self.__deviceAligned(area.left(), vertical=False)
        width = round(area.width() * ratio)
        line = round(self.__deviceWidth(1.0) * ratio)
        cumulative = 0.0
        previousEnd = -1
        for segment in self.__segments:
            start = round(width * cumulative / scale)
            cumulative += segment.value
            end = round(width * cumulative / scale)
            if end <= start:
                continue
            offset = width - end if mirrored else start
            painter.fillRect(QRectF(left + offset / ratio, area.top(), (end - start) / ratio, area.height()),
                             self.__paintedColor(segment.color, palette))
            if previousEnd == start and end - start >= self._SeparatedWidth * ratio:
                # A one-pixel line keeps two adjacent segments of close colors apart.
                edge = width - start - line if mirrored else start
                painter.fillRect(QRectF(left + edge / ratio, area.top(), line / ratio, area.height()), separator)
            previousEnd = end
        painter.restore()

    def __paintScaleMarks(self, painter: QPainter, area: QRectF, palette: QPalette, markTop: float,
                          markBottom: float) -> None:
        # The threshold marks, then the line of the maximum, over the segments and the frame.
        if area.width() < 1.0:
            return
        scale = self.__trackScale()
        width = round(area.width())
        mirrored = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self.__paintThresholdMarks(painter, area, scale, palette, markTop, markBottom)
        if scale != self.__maximum:
            # The line straddles the pixel boundary at the position of the maximum, on whole
            # device pixels.
            position = round(width * self.__maximum / scale)
            lineWidth = self.__deviceWidth(self._OverflowMarkWidth)
            x = self.__strokeAligned(area.left() + (width - position if mirrored else position), lineWidth,
                                     vertical=False)
            pen = QPen(palette.color(QPalette.ColorRole.WindowText), lineWidth)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, self.__deviceAligned(markTop, vertical=True)),
                             QPointF(x, self.__deviceAligned(markBottom, vertical=True)))

    def __paintThresholdMarks(self, painter: QPainter, area: QRectF, scale: float, palette: QPalette,
                              markTop: float, markBottom: float) -> None:
        # Each mark is a pair of notches, from the top and the bottom of the room of the overflow
        # line toward the band, like the graduation of a gauge: a thin band stays clear between
        # them. A one-pixel line in the text color, edged in the base color on both sides, reads
        # on any segment color and on the empty track, in a light or a dark palette.
        if not self.__thresholdMarks:
            return
        width = round(area.width())
        top, bottom = round(markTop), round(markBottom)
        length = max(2, round((bottom - top) * self._ThresholdMarkRatio))
        pixel = self.__deviceWidth(1.0)  # one device pixel at a fractional ratio, for a crisp line
        mirrored = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        core = palette.color(QPalette.ColorRole.WindowText)
        edge = palette.color(QPalette.ColorRole.Base)
        for mark, threshold in ((self.ThresholdMark.Warning, self.__warningThreshold),
                                (self.ThresholdMark.Critical, self.__criticalThreshold)):
            if not (mark & self.__thresholdMarks and math.isfinite(threshold)):
                continue
            position = round(width * threshold * self.__maximum / scale)
            if not 0 < position < width:
                continue
            x = self.__deviceAligned(area.left() + (width - position - 1 if mirrored else position), vertical=False)
            for y in (top, bottom - length):
                notch = self.__deviceAlignedRect(QRectF(x, y, pixel, length))
                painter.fillRect(notch.adjusted(-pixel, 0.0, pixel, 0.0), edge)
                painter.fillRect(notch, core)

    def __isTrackMarked(self) -> bool:
        return (self.__levelIndication == self.LevelIndication.DotAndTrack and self.__hasValues
                and self.__level != self.Level.Normal)

    def __renderedProgressBar(self, size: QSize, value: int) -> QImage:
        # A real QProgressBar of the current style, drawn without its window background.
        probe = QProgressBar()
        probe.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        probe.setStyle(self.style())
        probe.setFont(self.font())
        probe.setPalette(self.palette())
        probe.setEnabled(self.isEnabled())
        probe.setTextVisible(False)
        probe.setRange(0, 100)
        probe.setValue(value)
        probe.resize(size)
        ratio = self.devicePixelRatioF()
        image = QImage(max(1, round(size.width() * ratio)), max(1, round(size.height() * ratio)),
                       QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        probe.render(image, renderFlags=QWidget.RenderFlag.DrawChildren)
        return image

    def __nativeGroove(self, size: QSize) -> QPixmap:
        key = (size.width(), size.height(), self.devicePixelRatioF(), self.isEnabled(), self.palette().cacheKey())
        groove = self.__nativeGrooves.get(key)
        if groove is None:
            if len(self.__nativeGrooves) >= self._NativeCacheSize:
                self.__nativeGrooves.clear()
            groove = QPixmap.fromImage(self.__renderedProgressBar(size, 0))
            self.__nativeGrooves[key] = groove
        return groove

    def __nativeBand(self, height: int) -> tuple[float, float, float, float]:
        # Left inset, top, right inset and height of the band that the style fills: the pixels that
        # differ between a QProgressBar at 0 % and at 100 %. Measured once per height.
        ratio = self.devicePixelRatioF()
        key = (height, ratio)
        band = self.__nativeBands.get(key)
        if band is None:
            size = QSize(self._NativeProbeWidth, height)
            empty, full = self.__renderedProgressBar(size, 0), self.__renderedProgressBar(size, 100)
            columns: list[int] = []
            rows: list[int] = []
            for y in range(empty.height()):
                for x in range(empty.width()):
                    if empty.pixel(x, y) != full.pixel(x, y):
                        columns.append(x)
                        rows.append(y)
            if rows:
                band = QRectF(min(columns) / ratio, min(rows) / ratio,
                              (empty.width() - 1 - max(columns)) / ratio, (max(rows) - min(rows) + 1) / ratio)
            else:
                band = QRectF(1.0, 1.0, 1.0, height - 2.0)  # a style that draws no fill: inside the frame
            self.__nativeBands[key] = band
        return band.x(), band.y(), band.width(), band.height()

    def __paintLevelMarker(self, painter: QPainter, rect: QRect, track: QRect, palette: QPalette) -> None:
        # The marker takes the nature of the track: a piece of the band beside a thin native band,
        # a disc beside a block, whether drawn by the widget or filled by the style. The shapes of
        # the levels take precedence over the nature of the track.
        if self.__isBandMarker(track, rect):
            self.__paintBandMarker(painter, rect, track, palette)
        else:
            self.__paintDot(painter, rect, palette)

    def __isBandMarker(self, track: QRect, marker: QRect) -> bool:
        return (not self.__levelShapes and self.__trackStyle == self.TrackStyle.Native
                and self.__isThinBand(track, marker))

    def __isThinBand(self, track: QRect, marker: QRect) -> bool:
        return 2 * self.__nativeBand(track.height())[3] <= marker.height()

    def __paintDot(self, painter: QPainter, rect: QRect, palette: QPalette) -> None:
        # A disc, or the shape of the level with hasLevelShapes.
        area = QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)
        if self.__hasValues:
            fill = self.__paintedColor(self.__levelColors[self.__level], palette)
            painter.setPen(QPen(fill.darker(140), 1.0))
            painter.setBrush(fill)
        else:
            painter.setPen(QPen(self.__emptyMarkerFrame(palette), 1.0))
            painter.setBrush(palette.color(QPalette.ColorRole.Base))
        if not (self.__levelShapes and self.__hasValues) or self.__level == self.Level.Normal:
            painter.drawEllipse(area)
            return
        center = area.center()
        if self.__level == self.Level.Warning:
            # A triangle on its base, the base raised a little: its weight then sits near the
            # middle, as that of a disc.
            base = area.bottom() - area.height() * self._TriangleBaseRaise
            points = [QPointF(center.x(), area.top()), QPointF(area.right(), base), QPointF(area.left(), base)]
        else:
            points = [QPointF(center.x(), area.top()), QPointF(area.right(), center.y()),
                      QPointF(center.x(), area.bottom()), QPointF(area.left(), center.y())]
        painter.drawPolygon(QPolygonF(points))

    def __paintBandMarker(self, painter: QPainter, rect: QRect, track: QRect, palette: QPalette) -> None:
        # A short piece of the band, as wide as the reserved room and centered on the band of the track.
        _, top, _, height = self.__nativeBand(track.height())
        center = self.__deviceAligned(track.top(), vertical=True) + top + height / 2
        area, radius = self.__bandPiece(rect, center, track)
        path = QPainterPath()
        if self.__hasValues:
            path.addRoundedRect(area, radius, radius)
            painter.fillPath(path, self.__paintedColor(self.__levelColors[self.__level], palette))
            return
        inner = area.adjusted(0.5, 0.5, -0.5, -0.5)
        path.addRoundedRect(inner, max(0.0, radius - 0.5), max(0.0, radius - 0.5))
        painter.setPen(QPen(self.__emptyMarkerFrame(palette), 1.0))
        painter.setBrush(palette.color(QPalette.ColorRole.Base))
        painter.drawPath(path)

    def __bandPiece(self, rect: QRect, center: float, track: QRect) -> tuple[QRectF, float]:
        # A short piece of the band that the style fills, as wide as rect and vertically centered on
        # center, on whole device pixels; its ends are rounded as those of the band. Returns its
        # area and the radius of its corners.
        height = self.__nativeBand(track.height())[3]
        thickness = min(self.__bandMarkerThickness(height), float(track.height()), float(rect.height()))
        top = self.__deviceAligned(center - thickness / 2, vertical=True)
        bandRadius = self._CornerRadius - 1
        radius = thickness / 2 if height / 2 <= bandRadius else bandRadius
        return QRectF(rect.left(), top, rect.width(), thickness), radius

    def __bandMarkerThickness(self, bandHeight: float) -> float:
        if bandHeight >= self._BandMarkerMinimumHeight:
            return bandHeight
        # Grown by an even number of device pixels, so that its edges fall on whole pixels as
        # those of the band it is centered on. The tolerance absorbs the rounding of a band
        # measured in device pixels.
        ratio = self.devicePixelRatioF()
        extra = math.ceil((self._BandMarkerMinimumHeight - bandHeight) * ratio - 1e-6)
        return bandHeight + (extra + extra % 2) / ratio

    def __emptyMarkerFrame(self, palette: QPalette) -> QColor:
        return _blended(palette.color(QPalette.ColorRole.Window), palette.color(QPalette.ColorRole.WindowText),
                        self._FrameContrast)

    def __paintSwatch(self, painter: QPainter, rect: QRect, track: QRect, color: QColor, palette: QPalette) -> None:
        # The swatch takes the nature of the track, as the level marker: a piece of the band beside
        # a thin native band, a square beside a block.
        fill = self.__paintedColor(color, palette)
        if self.__trackStyle == self.TrackStyle.Native and self.__isThinBand(track, rect):
            area, radius = self.__bandPiece(rect, rect.top() + rect.height() / 2, track)
            path = QPainterPath()
            path.addRoundedRect(area, radius, radius)
            painter.fillPath(path, fill)
            return
        painter.setPen(QPen(fill.darker(140), 1.0))
        painter.setBrush(fill)
        painter.drawRoundedRect(QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5), 2.0, 2.0)

    def __swatchHtml(self, color: QColor | None) -> str:
        # The swatch of a segment, or the level marker without a color, painted for the tooltip as
        # an inline image: its shape follows the track, as on the widget.
        metrics = self.__metrics()
        size = metrics.dotSize
        ratio = self.devicePixelRatioF()
        image = QImage(max(1, round(size * ratio)), max(1, round(size * ratio)),
                       QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(ratio)
        image.fill(Qt.GlobalColor.transparent)
        rect = QRect(0, 0, size, size)
        track = QRect(0, 0, metrics.trackWidth, metrics.trackHeight)
        palette = self.palette()
        self.__deviceOffset = QPointF()  # the image starts on a pixel; the next paint measures again
        with QPainter(image) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            if color is not None:
                self.__paintSwatch(painter, rect, track, color, palette)
            elif self.__isBandMarker(track, rect):
                self.__paintSwatch(painter, rect, track, self.__levelColors[self.__level], palette)
            else:
                self.__paintDot(painter, rect, palette)
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        # The PySide6 stub types the format as bytes, but the binding rejects bytes and takes a str.
        image.save(buffer, "PNG")  # pyright: ignore[reportArgumentType, reportCallIssue]
        encoded = bytes(data.toBase64().data()).decode("ascii")
        return (f'<img src="data:image/png;base64,{encoded}" width="{size}" height="{size}"'
                ' style="vertical-align: middle;">')

    def __paintedColor(self, color: QColor, palette: QPalette) -> QColor:
        # A disabled widget draws its colors grayed and faded toward the window background.
        if self.isEnabled():
            return color
        gray = qGray(color.rgb())
        desaturated = _blended(color, QColor(gray, gray, gray, color.alpha()), self._DisabledDesaturation)
        return _blended(desaturated, palette.color(QPalette.ColorRole.Window), self._DisabledFade)


# ============================================================== private helpers

_Green: Final[str] = "#2e7d32"
_Amber: Final[str] = "#f9a825"
_Red: Final[str] = "#c62828"
_LegendAlignments: Final[tuple[Qt.AlignmentFlag, ...]] = (
    Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight, Qt.AlignmentFlag.AlignHCenter,
    Qt.AlignmentFlag.AlignJustify,
)
_Tolerance: Final[float] = 1e-9  # Relative gap below which two totals differ only by rounding.


def _reaches(total: float, limit: float) -> bool:
    """Vrai si *total* atteint *limit*, à l'arrondi des réels près.

    Args:
        total: Le total.
        limit: La limite, éventuellement `math.inf`.

    Returns:
        ``True`` si *total* est supérieur ou égal à *limit*, ou s'il n'en diffère que par l'arrondi.
    """
    return total >= limit or math.isclose(total, limit, rel_tol=_Tolerance)


def _exceeds(total: float, limit: float) -> bool:
    """Vrai si *total* dépasse *limit* de plus que l'arrondi des réels.

    Args:
        total: Le total.
        limit: La limite.

    Returns:
        ``True`` si *total* est plus grand que *limit* et n'en diffère pas que par l'arrondi.
    """
    return total > limit and not math.isclose(total, limit, rel_tol=_Tolerance)


def _checkedColor(color: QColor | Qt.GlobalColor | str) -> QColor:
    """Rend une copie valide de *color*.

    Args:
        color: Une couleur, un nom de couleur ou une couleur globale de Qt.

    Returns:
        La couleur.

    Raises:
        ValueError: Si *color* n'est pas une couleur valide.
    """
    checked = QColor(color)
    if not checked.isValid():
        raise ValueError(f"invalid color: {color!r}")
    return checked


def _checkedValue(value: float) -> float:
    """Rend *value* en réel, après l'avoir vérifiée.

    Args:
        value: La valeur d'un segment.

    Returns:
        La valeur, en réel.

    Raises:
        ValueError: Si *value* est négative, infinie ou ``NaN``.
    """
    value = float(value)
    if not (math.isfinite(value) and value >= 0.0):
        raise ValueError(f"a value must be finite and not negative, got {value}")
    return value


def _checkedThreshold(threshold: float) -> float:
    """Rend *threshold* en réel, après l'avoir vérifié.

    Args:
        threshold: Un seuil, en fraction du maximum.

    Returns:
        Le seuil, en réel.

    Raises:
        ValueError: Si *threshold* est négatif ou ``NaN``.
    """
    threshold = float(threshold)
    if math.isnan(threshold) or threshold < 0.0:
        raise ValueError(f"a threshold must not be negative or NaN, got {threshold}")
    return threshold


def _checkEnum(value: object, enum: type[Enum]) -> None:
    """Lève `TypeError` si *value* n'est pas un membre de *enum*.

    Args:
        value: La valeur reçue.
        enum: L'énumération attendue.

    Raises:
        TypeError: Si *value* n'est pas un membre de *enum*.
    """
    if not isinstance(value, enum):
        raise TypeError(f"expected a {enum.__qualname__}, got {type(value).__name__}")


def _blended(start: QColor, end: QColor, amount: float) -> QColor:
    """Rend le mélange linéaire de deux couleurs.

    Args:
        start: La couleur obtenue pour *amount* à ``0.0``.
        end: La couleur obtenue pour *amount* à ``1.0``.
        amount: La proportion de *end*.

    Returns:
        La couleur mélangée, avec l'alpha de *start*.
    """
    return QColor(
        round(start.red() + (end.red() - start.red()) * amount),
        round(start.green() + (end.green() - start.green()) * amount),
        round(start.blue() + (end.blue() - start.blue()) * amount),
        start.alpha(),
    )
