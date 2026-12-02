"""Montrer d'un coup d'œil l'état de plusieurs sources : appareils, liaisons, mesures.

`QStateIndicatorBar` aligne de petits repères colorés, un par source, comme les voyants d'un
tableau de bord. C'est la classe à connaître : elle crée les indicateurs, reçoit leurs états et
les dessine.

`QStateSet` décrit les états possibles d'un indicateur : un nom et une couleur pour chacun, et au
besoin un clignotement ou une image. Ses fonctions statiques créent les jeux courants, comme
`QStateSet.onOff` ou `QStateSet.trafficLight`.

Dépendances locales : aucune. Le module n'importe que PySide6.
"""

from __future__ import annotations

import html
import operator
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar, Final, overload, override

from PySide6.QtCore import (
    Signal, Slot, Qt, QCoreApplication, QEvent, QPoint, QPointF, QRect, QRectF, QSize, QSizeF, QTimer,
)
from PySide6.QtGui import (
    QBrush, QColor, QFontMetrics, QHelpEvent, QHideEvent, QIcon, QLinearGradient, QMouseEvent, QPainter,
    QPainterPath, QPaintEvent, QPalette, QPen, QPixmap, QPolygonF, QRadialGradient, QShowEvent, QTransform, qGray,
)
from PySide6.QtWidgets import QSizePolicy, QStyle, QStyleOptionButton, QToolTip, QWidget


class QStateIndicatorBar(QWidget):
    """Widget qui montre l'état de plusieurs sources par une rangée de repères colorés.

    Un programme suit souvent plusieurs sources à la fois : des appareils qui démarrent ou
    s'arrêtent, une liaison avec un capteur, une mesure qui franchit un seuil. `QStateIndicatorBar`
    résume ces états d'un coup d'œil, comme les voyants d'un tableau de bord. Chaque source a son
    indicateur : un repère coloré, de la taille de l'indicateur d'un bouton radio, suivi de son
    nom.

    Le widget ne connaît pas les sources et ne les interroge jamais. Le programme lui pousse chaque
    nouvel état par `setState` ou `setStates`, au moment qu'il choisit. Le widget ne change jamais
    un état de lui-même : un clic sur un indicateur est seulement signalé par `indicatorClicked`.

    .. rubric:: Indicateurs

    Le widget porte un nombre quelconque d'indicateurs, repérés par leur index. Chacun a un nom, un
    jeu d'états possibles, un état courant, une forme et une activation propre. `addIndicator` et
    `insertIndicator` en créent un, et `addIndicators` en crée plusieurs semblables, un par nom.
    `removeIndicator` et `clear` les retirent. `count` donne leur nombre, et `indexOf` retrouve un
    indicateur par son nom. Un index qui ne désigne aucun indicateur lève `IndexError`.

    Chaque constituant d'un indicateur se règle à trois portées, nommées de la même façon.

    .. list-table::
       :header-rows: 1
       :widths: 30 35 35

       * - Portée
         - Forme
         - Exemple
       * - Un indicateur
         - ``setIndicatorX(index, valeur)``
         - `setIndicatorShape`
       * - Une valeur par indicateur
         - ``setIndicatorXs(valeurs)``
         - `setIndicatorShapes`
       * - La même valeur pour tous
         - ``setAllIndicatorXs(valeur)``
         - `setAllIndicatorShapes`

    Le nom n'a pas la troisième portée : donner le même nom à tous n'aurait pas de sens.
    L'activation suit le même plan, avec `setIndicatorEnabled`, `setIndicatorsEnabled` et
    `setAllIndicatorsEnabled`. L'état courant a des noms courts, qui répondent aux signaux :
    `setState`, `setStates` et `clearStates`. Une liste de valeurs doit compter exactement `count`
    éléments, sinon elle lève `ValueError`. Elle est vérifiée en entier avant tout changement : une
    liste refusée ne change rien.

    .. rubric:: États

    Les états possibles d'un indicateur forment un `QStateSet` : chacun a un nom et une couleur.
    L'état courant est le rang d'un état dans ce jeu. Tant que la source n'a rien fourni, il vaut
    `NoState`, et le repère est dessiné vide. `stateName` donne le nom de l'état courant, et
    `stateIndexOf` le rang d'un état d'après son nom, ce qui permet de piloter un indicateur par
    les noms de ses états.

    Un même jeu peut servir à plusieurs indicateurs, car le widget en garde sa propre copie.
    `indicatorStateSet` rend une copie, et `setIndicatorStateSet` en prend une, comme
    `QWidget.palette` et `QWidget.setPalette`. Pour changer un état possible, on prend le jeu, on
    le modifie, puis on le redonne : ::

        states = bar.indicatorStateSet(0)
        states.replace(1, QStateSet.State("Chauffe", "#ef6c00"))
        bar.setIndicatorStateSet(0, states)

    Quand les états possibles changent, l'état courant est conservé s'il désigne encore un état du
    nouveau jeu. Sinon, il revient à `NoState`.

    .. rubric:: Signaux d'état

    `stateChanged` est émis pour chaque indicateur dont l'état change réellement, quelle qu'en soit
    la cause : `setState`, `setStates`, `clearStates` ou un nouveau jeu d'états. `statesChanged`
    suit, une seule fois par appel, quand tous les états de l'appel sont appliqués. Il convient à
    qui recalcule un résumé de l'ensemble. Redonner le même état n'émet rien. La création d'un
    indicateur n'émet rien non plus : il naît avec son état initial. Pour mettre le widget à jour
    sans émettre de signal, on bloque ses signaux le temps de l'appel, avec `QSignalBlocker`.

    .. rubric:: Texte et infobulle

    Le nom d'un indicateur s'affiche à côté de son repère selon `textMode` : toujours, jamais, ou
    seulement quand la place le permet. Dans ce dernier mode, `TextMode.Collapsible`, le widget
    accepte de rétrécir jusqu'aux repères seuls, et les noms reparaissent tous ensemble dès qu'ils
    tiennent. `isTextShown` dit s'ils sont affichés en ce moment. Un nom vide n'affiche rien et ne
    prend aucune place.

    Le survol d'un indicateur, repère ou texte, affiche une infobulle. Elle donne le nom de
    l'indicateur en gras et le nom de son état courant, puis la liste de ses états possibles,
    chacun précédé d'une puce de sa couleur, l'état courant en gras. La puce a la forme du repère
    quand la police de l'infobulle la fournit ; sinon, c'est un pavé de couleur. Le texte, en HTML,
    vient de `toolTipText`, qu'une classe dérivée peut redéfinir. Hors de tout indicateur,
    l'infobulle ordinaire du widget s'applique (`QWidget.toolTip`).

    .. rubric:: Apparence

    La forme du repère (`Shape`) se choisit pour chaque indicateur. Elle distingue des familles
    d'indicateurs autrement que par la couleur. Deux réglages valent pour tout le widget : le
    biseau (`bevel`) ne touche que le contour, et le fini (`finish`) que la surface. Tous deux se
    calculent à partir de la seule couleur de l'état, éclairée d'en haut à gauche. Le contour est
    une teinte grisée de cette couleur : plus sombre qu'elle, ou plus claire si la couleur est
    elle-même très sombre. Un indicateur sans état reste une forme vide, sans biseau ni fini.

    Un état peut aussi porter une image à la place du dessin (`QStateSet.State.setIcon`). L'image
    est toujours ajustée au carré du repère, proportions gardées, quitte à l'agrandir. Selon
    `QStateSet.State.imageMode`, elle est le repère entier, avec sa propre silhouette et sans
    biseau, ou bien elle remplit la forme de l'indicateur, biseau compris. Le fini s'applique dans
    les deux cas, limité aux pixels opaques de l'image dans le premier.

    Chaque repère distinct est dessiné une seule fois, puis réutilisé : un changement d'état
    fréquent ne recalcule aucun dégradé.

    .. rubric:: Clignotement

    Un état marqué clignotant attire l'œil (`QStateSet.State.setBlinking`), comme l'état
    « Critical » de `QStateSet.severity`. Il alterne entre sa couleur et une couleur d'alternance :
    celle que donne l'état (`QStateSet.State.blinkColor`), ou sinon sa couleur assombrie selon
    `blinkDarkening`. Une image alterne de même avec son image d'alternance, ou sinon avec
    elle-même assombrie. Tous les indicateurs clignotent à l'unisson, à la période `blinkPeriod`,
    d'un coup ou en fondu selon `blinkTransition`.

    Le clignotement ne sert qu'à l'affichage : il ne change aucun état et n'émet aucun signal. Un
    indicateur désactivé ne clignote pas. Le minuteur interne ne tourne que si le widget est
    visible et qu'un indicateur doit clignoter.

    .. rubric:: Clignotement et accessibilité

    Les systèmes d'exploitation offrent un réglage d'accessibilité qui demande aux applications de
    réduire les animations : « Effets d'animation » sous Windows, « Réduire les animations » sous
    macOS. Une personne que le mouvement ou le clignotement à l'écran gêne, ou met en danger,
    l'active pour ne plus y être exposée.

    Le widget ne consulte pas ce réglage : il clignote même quand la personne l'a activé. Qt ne
    donne pas de moyen de le lire qui vaille pour tous les systèmes, et `QStyleHints` ne renseigne
    que sur le contraste. C'est donc à l'application de respecter ce réglage. Elle le lit par le
    moyen propre à son système, ou l'offre dans ses propres préférences, puis appelle
    ``setBlinkEnabled(False)``. Les états clignotants s'affichent alors fixes, dans leur couleur.

    Deux protections ne dépendent pas de l'application. La période ne descend jamais sous
    `MinimumBlinkPeriod`, soit trois clignotements par seconde au plus. Et le clignotement n'est
    jamais seul à porter l'information : le nom de l'état reste dans l'infobulle et dans
    `summaryText`.

    .. rubric:: Activation

    Un indicateur désactivé garde son état et continue de le recevoir. Sa couleur reste, mais
    atténuée, et son texte prend l'aspect désactivé de la palette. Il ne clignote plus et ne
    signale plus les clics. `setIndicatorEnabled` désactive un seul indicateur, sans toucher au
    widget, et `QWidget.setEnabled` désactive le widget entier. Un indicateur est dessiné activé
    seulement si le widget et lui-même le sont.

    .. rubric:: Disposition

    Les indicateurs se suivent sur une rangée ou sur une colonne, selon `orientation`, séparés par
    `spacing`. Le repère se place avant, après, au-dessus ou au-dessous de son texte, selon
    `markerPosition`, à la distance `textSpacing`. Ces deux écarts valent pour tout le widget, et
    l'écart entre deux indicateurs n'est jamais plus petit que celui entre un repère et son texte.
    Quand le widget est plus grand que son contenu, `alignment` y place le bloc des indicateurs. Le
    tout s'inverse en disposition de droite à gauche.

    `indicatorRect`, `markerRect` et `textRect` donnent la place de chaque partie d'un indicateur,
    et `indicatorAt` l'indicateur situé sous un point. Ils servent à superposer une annotation à
    un repère, ou à réagir au survol.

    .. rubric:: Accessibilité

    `summaryText` donne en texte brut l'état de tous les indicateurs, une entrée par indicateur,
    comme ``Pompe: Running, Capteur: Online``. Le widget le recopie dans
    `QWidget.accessibleDescription` à chaque changement, pour les lecteurs d'écran : il ne faut
    donc pas y écrire soi-même.

    See Also:
        `QStateSet`, `QSignalBlocker`, `QRadioButton`.
    """

    class Shape(Enum):
        """La forme d'un repère, inscrite dans le carré de l'indicateur d'un bouton radio."""

        Circular = 0
        """Un disque."""
        Rectangular = 1
        """Un carré aux coins à peine arrondis."""
        Diamond = 2
        """Un losange, pointes sur les quatre côtés."""
        TriangleUp = 3
        """Un triangle, pointe en haut."""
        TriangleDown = 4
        """Un triangle, pointe en bas."""

    class Bevel(Enum):
        """Le contour d'un repère. Voir `bevel`."""

        Flat = 0
        """Un trait uni."""
        Raised = 1
        """Un bord en relief, clair en haut à gauche."""
        Sunken = 2
        """Un bord en creux, sombre en haut à gauche."""

    class Finish(Enum):
        """La surface d'un repère. Voir `finish`."""

        Matte = 0
        """Une couleur unie, sans effet."""
        Glossy = 1
        """Un reflet clair sur la moitié haute, comme sur du verre."""
        Specular = 2
        """Un petit point de lumière, entouré d'un halo diffus."""

    class MarkerPosition(Enum):
        """La position du repère par rapport à son texte. Voir `markerPosition`."""

        BeforeText = 0
        """Le repère du côté où la lecture commence."""
        AfterText = 1
        """Le repère du côté où la lecture finit."""
        AboveText = 2
        """Le repère centré au-dessus du texte."""
        BelowText = 3
        """Le repère centré au-dessous du texte."""

    class TextMode(Enum):
        """L'affichage du nom des indicateurs à côté de leur repère. Voir `textMode`."""

        Hidden = 0
        """Jamais. Le widget a la taille des repères seuls."""
        Visible = 1
        """Toujours. Le widget ne rétrécit pas sous cette taille."""
        Collapsible = 2
        """Quand la place le permet. La taille préférée compte les noms, la taille minimale les
        repères seuls. Les noms s'affichent tous, ou aucun."""

    class BlinkTransition(Enum):
        """Le passage d'une couleur à l'autre pendant le clignotement. Voir `blinkTransition`."""

        Step = 0
        """D'un coup, à chaque demi-période."""
        Fade = 1
        """En fondu, par quelques paliers."""

    NoState: Final[int] = -1
    """L'état courant d'un indicateur tant que la source n'a rien fourni. Le repère est dessiné vide."""
    MinimumBlinkPeriod: Final[int] = 334
    """La plus courte période de clignotement, en millisecondes : trois clignotements par seconde au plus."""

    stateChanged = Signal(int, int, arguments=["index", "state"])
    """Émis quand l'état courant d'un indicateur change réellement, quelle qu'en soit la cause.

    Un appel qui change plusieurs états émet ce signal pour chacun, dans l'ordre des index, puis
    `statesChanged` une seule fois.

    Args:
        index: L'index de l'indicateur.
        state: Son nouvel état, `NoState` compris.
    """
    statesChanged = Signal()
    """Émis une seule fois après tout appel qui a changé au moins un état, après ses `stateChanged`.

    Tous les états de l'appel sont alors appliqués. Ce signal convient à qui recalcule un résumé de
    l'ensemble.
    """
    indicatorClicked = Signal(int, arguments=["index"])
    """Émis quand l'utilisateur clique sur un indicateur activé, repère ou texte.

    Seul le bouton gauche compte, et il doit s'enfoncer et se relâcher sur le même indicateur. Le
    clic ne change aucun état.

    Args:
        index: L'index de l'indicateur.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit une barre sans indicateur.

        Comme `QSlider`, le constructeur a deux formes : ``QStateIndicatorBar(parent)`` et
        ``QStateIndicatorBar(orientation, parent)``. Un premier argument qui est un widget, ou
        ``None``, est le parent. Sans orientation, la barre est horizontale.

        Args:
            orientation: La disposition des indicateurs : une rangée ou une colonne.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if orientation is None or isinstance(orientation, QWidget):  # the parent alone, as QSlider(parent)
            if parent is not None:
                raise TypeError("QStateIndicatorBar(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        super().__init__(parent)
        self.__indicators: list[QStateIndicatorBar._Indicator] = []
        self.__orientation: Qt.Orientation = orientation
        self.__alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        self.__markerPosition: QStateIndicatorBar.MarkerPosition = self.MarkerPosition.BeforeText
        self.__spacing: int = -1
        self.__textSpacing: int = -1
        self.__textMode: QStateIndicatorBar.TextMode = self.TextMode.Visible
        self.__bevel: QStateIndicatorBar.Bevel = self.Bevel.Flat
        self.__finish: QStateIndicatorBar.Finish = self.Finish.Matte
        self.__blinkEnabled: bool = True
        self.__blinkPeriod: int = 1000
        self.__blinkTransition: QStateIndicatorBar.BlinkTransition = self.BlinkTransition.Step
        self.__blinkDarkening: int = 250
        self.__blinkTick: int = 0
        self.__blinkTimer: QTimer = QTimer(self)
        self.__blinkTimer.timeout.connect(self.__advanceBlink)
        self.__pressedIndex: int = -1
        self.__markerCache: dict[tuple[object, ...], QPixmap] = {}

        self.__applySizePolicy()

    # ============================================================== indicators

    def count(self) -> int:
        """Le nombre d'indicateurs."""
        return len(self.__indicators)

    @Slot(str, object, result=int)
    def addIndicator(self, name: str, stateSet: QStateSet, state: int = NoState,
                     shape: Shape = Shape.Circular) -> int:
        """Ajoute un indicateur après les autres.

        Args:
            name: Le nom de l'indicateur, affiché à côté de son repère.
            stateSet: Les états possibles de l'indicateur. Le jeu est copié.
            state: L'état courant initial.
            shape: La forme du repère.

        Returns:
            L'index du nouvel indicateur.

        Raises:
            TypeError: Si *name* n'est pas une chaîne, si *stateSet* n'est pas un `QStateSet`, ou si
                *shape* n'est pas une `Shape`.
            ValueError: Si *state* ne désigne ni un état de *stateSet* ni `NoState`.
        """
        return self.insertIndicator(len(self.__indicators), name, stateSet, state, shape)

    @Slot(int, str, object, result=int)
    def insertIndicator(self, index: int, name: str, stateSet: QStateSet, state: int = NoState,
                        shape: Shape = Shape.Circular) -> int:
        """Insère un indicateur à la position *index*. Les suivants avancent d'un index.

        L'indicateur naît avec son état initial : aucun signal d'état n'est émis.

        Args:
            index: La position d'insertion, ramenée entre ``0`` et `count`.
            name: Le nom de l'indicateur, affiché à côté de son repère.
            stateSet: Les états possibles de l'indicateur. Le jeu est copié : le même `QStateSet`
                peut servir à plusieurs indicateurs.
            state: L'état courant initial.
            shape: La forme du repère.

        Returns:
            L'index réel du nouvel indicateur.

        Raises:
            TypeError: Si *name* n'est pas une chaîne, si *stateSet* n'est pas un `QStateSet`, ou si
                *shape* n'est pas une `Shape`.
            ValueError: Si *state* ne désigne ni un état de *stateSet* ni `NoState`.
        """
        _checkNames([name])
        self.__checkDefinition(stateSet, state, shape)

        index = max(0, min(index, len(self.__indicators)))
        self.__indicators.insert(index, self._Indicator(name, stateSet.copy(), state, True, shape))
        self.__indicatorsChanged()
        return index

    @Slot(list, object, result=list)
    def addIndicators(self, names: Sequence[str], stateSet: QStateSet, state: int = NoState,
                      shape: Shape = Shape.Circular) -> list[int]:
        """Ajoute après les autres plusieurs indicateurs semblables, un par nom.

        Les arguments sont vérifiés en entier avant tout ajout : en cas d'erreur, aucun indicateur
        n'est créé. Aucun signal d'état n'est émis.

        Args:
            names: Le nom de chaque indicateur à créer. Une liste vide ne crée rien.
            stateSet: Les états possibles, communs à tous. Chaque indicateur en reçoit sa propre
                copie.
            state: L'état courant initial, commun à tous.
            shape: La forme des repères.

        Returns:
            L'index de chaque indicateur créé, dans l'ordre de *names*.

        Raises:
            TypeError: Si *names* est une chaîne seule ou contient autre chose que des chaînes, si
                *stateSet* n'est pas un `QStateSet`, ou si *shape* n'est pas une `Shape`.
            ValueError: Si *state* ne désigne ni un état de *stateSet* ni `NoState`.
        """
        _checkNames(names)
        self.__checkDefinition(stateSet, state, shape)

        first = len(self.__indicators)
        for name in names:
            self.__indicators.append(self._Indicator(name, stateSet.copy(), state, True, shape))
        if names:
            self.__indicatorsChanged()
        return list(range(first, len(self.__indicators)))

    @Slot(int)
    def removeIndicator(self, index: int) -> None:
        """Retire l'indicateur *index*. Les suivants reculent d'un index.

        Args:
            index: L'index de l'indicateur.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        self.__checkIndex(index)
        del self.__indicators[index]
        self.__indicatorsChanged()

    @Slot()
    def clear(self) -> None:
        """Retire tous les indicateurs."""
        if self.__indicators:
            self.__indicators.clear()
            self.__indicatorsChanged()

    def indexOf(self, name: str) -> int:
        """L'index du premier indicateur nommé *name*, ou ``-1`` si aucun ne porte ce nom.

        La casse compte.

        Args:
            name: Le nom cherché.

        Returns:
            L'index, ou ``-1``.
        """
        for index, indicator in enumerate(self.__indicators):
            if indicator.name == name:
                return index
        return -1

    # ------------------------------------------------------------------- name

    def indicatorName(self, index: int) -> str:
        """Le nom de l'indicateur *index*, affiché à côté de son repère.

        Un nom vide n'affiche rien et ne prend aucune place. Un *index* qui ne désigne aucun
        indicateur lève `IndexError`.

        Par défaut : le nom donné à la création.
        """
        return self.__indicator(index).name

    @Slot(int, str)
    def setIndicatorName(self, index: int, name: str) -> None:
        """Renomme l'indicateur *index*.

        Args:
            index: L'index de l'indicateur.
            name: Le nouveau nom.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
            TypeError: Si *name* n'est pas une chaîne.
        """
        indicator = self.__indicator(index)
        _checkNames([name])
        if indicator.name != name:
            indicator.name = name
            self.__indicatorsChanged()

    def indicatorNames(self) -> list[str]:
        """Le nom de chaque indicateur, dans l'ordre des index.

        Par défaut : les noms donnés à la création.
        """
        return [indicator.name for indicator in self.__indicators]

    @Slot(list)
    def setIndicatorNames(self, names: Sequence[str]) -> None:
        """Renomme chaque indicateur en un appel.

        Args:
            names: Un nom par indicateur, dans l'ordre des index.

        Raises:
            TypeError: Si *names* est une chaîne seule ou contient autre chose que des chaînes.
            ValueError: Si *names* n'a pas `count` éléments.
        """
        _checkNames(names)
        if len(names) != len(self.__indicators):
            raise ValueError(f"expected {len(self.__indicators)} names, got {len(names)}")
        if list(names) != self.indicatorNames():
            for indicator, name in zip(self.__indicators, names):
                indicator.name = name
            self.__indicatorsChanged()

    # -------------------------------------------------------------- state set

    def indicatorStateSet(self, index: int) -> QStateSet:
        """Les états possibles de l'indicateur *index*.

        La fonction rend une copie : la modifier ne change pas l'indicateur. Pour changer ses états
        possibles, on redonne la copie modifiée à `setIndicatorStateSet`. Un *index* qui ne désigne
        aucun indicateur lève `IndexError`.

        Par défaut : le jeu donné à la création.
        """
        return self.__indicator(index).stateSet.copy()

    @Slot(int, object)
    def setIndicatorStateSet(self, index: int, stateSet: QStateSet) -> None:
        """Remplace les états possibles de l'indicateur *index*.

        L'état courant est conservé s'il désigne encore un état du nouveau jeu. Sinon, il revient
        à `NoState`, et les signaux d'état sont émis.

        Args:
            index: L'index de l'indicateur.
            stateSet: Les nouveaux états possibles. Le jeu est copié.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
            TypeError: Si *stateSet* n'est pas un `QStateSet`.
        """
        self.__checkIndex(index)
        _checkStateSet(stateSet)
        self.__finishStateChanges(self.__applyStateSet(index, stateSet), repaint=True)

    def indicatorStateSets(self) -> list[QStateSet]:
        """Les états possibles de chaque indicateur, une copie par indicateur, dans l'ordre des index.

        Par défaut : les jeux donnés à la création.
        """
        return [indicator.stateSet.copy() for indicator in self.__indicators]

    @Slot(list)
    def setIndicatorStateSets(self, stateSets: Sequence[QStateSet]) -> None:
        """Remplace les états possibles de chaque indicateur en un appel.

        Chaque état courant est conservé s'il désigne encore un état de son nouveau jeu. Sinon, il
        revient à `NoState`.

        Args:
            stateSets: Un jeu par indicateur, dans l'ordre des index. Les jeux sont copiés.

        Raises:
            TypeError: Si un élément n'est pas un `QStateSet`.
            ValueError: Si *stateSets* n'a pas `count` éléments.
        """
        _checkCount(stateSets, len(self.__indicators), "state sets")
        for stateSet in stateSets:
            _checkStateSet(stateSet)
        # A list, not a generator: every indicator must be updated, whatever the first results.
        changes = [self.__applyStateSet(index, stateSet) for index, stateSet in enumerate(stateSets)]
        self.__finishStateChanges(any(changes), repaint=True)

    @Slot(object)
    def setAllIndicatorStateSets(self, stateSet: QStateSet) -> None:
        """Donne les mêmes états possibles à tous les indicateurs actuels.

        Chaque état courant est conservé s'il désigne encore un état du nouveau jeu. Sinon, il
        revient à `NoState`.

        Args:
            stateSet: Les nouveaux états possibles. Chaque indicateur en reçoit sa propre copie.

        Raises:
            TypeError: Si *stateSet* n'est pas un `QStateSet`.
        """
        _checkStateSet(stateSet)
        # A list, not a generator: every indicator must be updated, whatever the first results.
        changes = [self.__applyStateSet(index, stateSet) for index in range(len(self.__indicators))]
        self.__finishStateChanges(any(changes), repaint=True)

    def indicatorStateNames(self, index: int) -> list[str]:
        """Le nom de chaque état possible de l'indicateur *index*, dans l'ordre de son jeu.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Un nom par état possible.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        return self.__indicator(index).stateSet.names()

    def stateIndexOf(self, index: int, stateName: str) -> int:
        """Le rang de l'état possible nommé *stateName* dans le jeu de l'indicateur *index*.

        Le résultat se passe tel quel à `setState`, ce qui permet de piloter un indicateur par les
        noms de ses états. La casse compte. Un nom inconnu donne `NoState`.

        Args:
            index: L'index de l'indicateur.
            stateName: Le nom de l'état cherché.

        Returns:
            Le rang du premier état de ce nom, ou `NoState`.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        return self.__indicator(index).stateSet.indexOf(stateName)

    # ------------------------------------------------------------------ shape

    def indicatorShape(self, index: int) -> Shape:
        """La forme du repère de l'indicateur *index*.

        Toutes les formes occupent le même carré : changer de forme ne change pas la taille du
        widget. Un *index* qui ne désigne aucun indicateur lève `IndexError`.

        Par défaut : la forme donnée à la création, `Shape.Circular` sinon.
        """
        return self.__indicator(index).shape

    @Slot(int, Shape)
    def setIndicatorShape(self, index: int, shape: Shape) -> None:
        """Change la forme du repère de l'indicateur *index*.

        Args:
            index: L'index de l'indicateur.
            shape: La nouvelle forme.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
            TypeError: Si *shape* n'est pas une `Shape`.
        """
        indicator = self.__indicator(index)
        _checkShape(shape)
        if indicator.shape != shape:
            indicator.shape = shape
            self.update()

    def indicatorShapes(self) -> list[Shape]:
        """La forme du repère de chaque indicateur, dans l'ordre des index.

        Par défaut : les formes données à la création.
        """
        return [indicator.shape for indicator in self.__indicators]

    @Slot(list)
    def setIndicatorShapes(self, shapes: Sequence[Shape]) -> None:
        """Change la forme du repère de chaque indicateur en un appel.

        Args:
            shapes: Une forme par indicateur, dans l'ordre des index.

        Raises:
            TypeError: Si un élément n'est pas une `Shape`.
            ValueError: Si *shapes* n'a pas `count` éléments.
        """
        _checkCount(shapes, len(self.__indicators), "shapes")
        for shape in shapes:
            _checkShape(shape)
        for indicator, shape in zip(self.__indicators, shapes):
            indicator.shape = shape
        self.update()

    @Slot(Shape)
    def setAllIndicatorShapes(self, shape: Shape) -> None:
        """Donne la même forme au repère de tous les indicateurs actuels.

        Un indicateur ajouté ensuite reçoit la forme donnée à sa création.

        Args:
            shape: La nouvelle forme.

        Raises:
            TypeError: Si *shape* n'est pas une `Shape`.
        """
        _checkShape(shape)
        for indicator in self.__indicators:
            indicator.shape = shape
        self.update()

    # ---------------------------------------------------------------- enabled

    def isIndicatorEnabled(self, index: int) -> bool:
        """Vrai si l'indicateur *index* est activé par son réglage propre.

        Ce réglage ne tient pas compte de l'activation du widget lui-même. L'indicateur n'est
        dessiné activé que si le widget et lui le sont. Un *index* qui ne désigne aucun indicateur
        lève `IndexError`.

        Par défaut : ``True``.
        """
        return self.__indicator(index).enabled

    @Slot(int, bool)
    def setIndicatorEnabled(self, index: int, enabled: bool) -> None:
        """Active ou désactive l'indicateur *index*, sans toucher au widget ni aux autres.

        Un indicateur désactivé garde son état et continue de le recevoir. Son dessin s'atténue, il
        ne clignote plus et ne signale plus les clics.

        Args:
            index: L'index de l'indicateur.
            enabled: ``True`` pour l'activer.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
            TypeError: Si *enabled* n'est pas un booléen.
        """
        indicator = self.__indicator(index)
        _checkBool(enabled)
        if indicator.enabled != enabled:
            indicator.enabled = enabled
            self.__updateBlinkTimer()
            self.update()

    def indicatorsEnabled(self) -> list[bool]:
        """Le réglage propre d'activation de chaque indicateur, dans l'ordre des index.

        Voir `isIndicatorEnabled`.

        Par défaut : ``True`` pour chaque indicateur.
        """
        return [indicator.enabled for indicator in self.__indicators]

    @Slot(list)
    def setIndicatorsEnabled(self, enabled: Sequence[bool]) -> None:
        """Active ou désactive chaque indicateur en un appel.

        Args:
            enabled: Un booléen par indicateur, dans l'ordre des index.

        Raises:
            TypeError: Si *enabled* est un booléen seul, ou contient autre chose que des booléens.
                Pour donner la même valeur à tous, on appelle `setAllIndicatorsEnabled`.
            ValueError: Si *enabled* n'a pas `count` éléments.
        """
        if isinstance(enabled, bool):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("expected one boolean per indicator, got a single boolean")
        _checkCount(enabled, len(self.__indicators), "booleans")
        for value in enabled:
            _checkBool(value)
        for indicator, value in zip(self.__indicators, enabled):
            indicator.enabled = value
        self.__updateBlinkTimer()
        self.update()

    @Slot(bool)
    def setAllIndicatorsEnabled(self, enabled: bool) -> None:
        """Active ou désactive chacun des indicateurs actuels.

        Contrairement à `QWidget.setEnabled`, le widget lui-même reste activé : c'est le réglage
        propre de chaque indicateur qui change.

        Args:
            enabled: ``True`` pour les activer.

        Raises:
            TypeError: Si *enabled* n'est pas un booléen.
        """
        _checkBool(enabled)
        for indicator in self.__indicators:
            indicator.enabled = enabled
        self.__updateBlinkTimer()
        self.update()

    # =================================================================== state

    def state(self, index: int) -> int:
        """L'état courant de l'indicateur *index* : le rang d'un état de son jeu, ou `NoState`.

        Un *index* qui ne désigne aucun indicateur lève `IndexError`.

        Par défaut : l'état donné à la création, `NoState` sinon.
        """
        return self.__indicator(index).state

    @Slot(int, int)
    def setState(self, index: int, state: int) -> None:
        """Change l'état courant de l'indicateur *index*.

        S'il change réellement, `stateChanged` est émis, puis `statesChanged`.

        Args:
            index: L'index de l'indicateur.
            state: Le rang d'un état de son jeu, ou `NoState`.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
            TypeError: Si *state* n'est pas un entier.
            ValueError: Si *state* ne désigne ni un état du jeu ni `NoState`.
        """
        _checkState(state, self.__indicator(index).stateSet.count())
        self.__finishStateChanges(self.__applyState(index, state))

    def states(self) -> list[int]:
        """L'état courant de chaque indicateur, dans l'ordre des index.

        Par défaut : les états donnés à la création, `NoState` sinon.
        """
        return [indicator.state for indicator in self.__indicators]

    @Slot(list)
    def setStates(self, states: Sequence[int]) -> None:
        """Change l'état courant de chaque indicateur en un appel.

        `stateChanged` est émis pour chaque indicateur qui change, puis `statesChanged` une seule
        fois.

        Args:
            states: Un état par indicateur, dans l'ordre des index.

        Raises:
            TypeError: Si *states* est un entier seul, ou contient autre chose que des entiers.
                Pour un seul indicateur, on appelle `setState`.
            ValueError: Si *states* n'a pas `count` éléments, ou si un état ne désigne ni un état
                possible ni `NoState`.
        """
        if isinstance(states, str) or not hasattr(states, "__len__"):
            raise TypeError(f"expected one state per indicator, got {type(states).__name__}")
        _checkCount(states, len(self.__indicators), "states")
        for indicator, state in zip(self.__indicators, states):
            _checkState(state, indicator.stateSet.count())
        # A list, not a generator: every indicator must be updated, whatever the first results.
        changes = [self.__applyState(index, state) for index, state in enumerate(states)]
        self.__finishStateChanges(any(changes))

    @Slot()
    def clearStates(self) -> None:
        """Remet tous les indicateurs sans état (`NoState`)."""
        changes = [self.__applyState(index, self.NoState) for index in range(len(self.__indicators))]
        self.__finishStateChanges(any(changes))

    def stateName(self, index: int) -> str:
        """Le nom de l'état courant de l'indicateur *index*, vide sans état.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Le nom de l'état courant, ou une chaîne vide.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        current = self.__indicator(index).currentState()
        return "" if current is None else current.name()

    def summaryText(self) -> str:
        """L'état de tous les indicateurs, en texte brut, pour les lecteurs d'écran.

        Le texte compte une entrée par indicateur, et les entrées sont séparées par des virgules.
        Chacune donne le nom de l'indicateur et celui de son état courant, ou un seul des deux si
        l'autre est vide. Un indicateur sans nom ni état est omis. Le widget recopie ce texte dans
        `QWidget.accessibleDescription` à chaque changement.
        """
        entries: list[str] = []
        for index, indicator in enumerate(self.__indicators):
            stateName = self.stateName(index)
            if indicator.name and stateName:
                entries.append(self.tr("{name}: {state}").format(name=indicator.name, state=stateName))
            elif indicator.name or stateName:
                entries.append(indicator.name or stateName)
        return self.tr(", ").join(entries)

    # ================================================================== layout

    def orientation(self) -> Qt.Orientation:
        """La disposition des indicateurs : une rangée (``Horizontal``) ou une colonne (``Vertical``).

        Par défaut : l'orientation donnée au constructeur, une rangée sinon.
        """
        return self.__orientation

    @Slot(Qt.Orientation)
    def setOrientation(self, orientation: Qt.Orientation) -> None:
        if self.__orientation != orientation:
            self.__orientation = orientation
            self.__applySizePolicy()
            self.__refreshGeometry()

    def alignment(self) -> Qt.AlignmentFlag:
        """La place du bloc des indicateurs dans le widget.

        L'alignement n'a d'effet visible que si le widget est plus grand que son contenu. Sans
        composante horizontale, le bloc va du côté où la lecture commence. Sans composante
        verticale, il va en haut.

        Par défaut : à gauche et centré verticalement.
        """
        return self.__alignment

    @Slot(Qt.AlignmentFlag)
    def setAlignment(self, alignment: Qt.AlignmentFlag) -> None:
        if self.__alignment != alignment:
            self.__alignment = alignment
            self.update()

    def markerPosition(self) -> MarkerPosition:
        """La position du repère par rapport à son texte, pour tous les indicateurs.

        Les repères restent alignés entre eux le long de la rangée ou de la colonne, même si
        certains indicateurs n'affichent pas de texte.

        Par défaut : `MarkerPosition.BeforeText`.
        """
        return self.__markerPosition

    @Slot(MarkerPosition)
    def setMarkerPosition(self, position: MarkerPosition) -> None:
        if self.__markerPosition != position:
            self.__markerPosition = position
            self.__refreshGeometry()

    def spacing(self) -> int:
        """L'écart demandé entre deux indicateurs voisins, en pixels, ou ``-1`` pour celui du style.

        L'écart appliqué n'est jamais plus petit que `textSpacing` : un texte resterait sinon plus
        près du repère voisin que du sien. La valeur demandée est conservée, et reprend effet si
        `textSpacing` diminue.

        Par défaut : ``-1``, l'écart du style courant.
        """
        return self.__spacing

    @Slot(int)
    def setSpacing(self, spacing: int) -> None:
        """Fixe l'écart entre deux indicateurs voisins.

        Args:
            spacing: L'écart en pixels. Une valeur négative rend le choix au style courant.
        """
        spacing = max(-1, spacing)
        if self.__spacing != spacing:
            self.__spacing = spacing
            self.__refreshGeometry()

    def textSpacing(self) -> int:
        """L'écart demandé entre un repère et son texte, en pixels, ou ``-1`` pour celui du style.

        Cet écart vaut pour tous les indicateurs. C'est aussi le plus petit écart possible entre
        deux indicateurs (voir `spacing`).

        Par défaut : ``-1``, l'écart que le style courant donne à un bouton radio.
        """
        return self.__textSpacing

    @Slot(int)
    def setTextSpacing(self, spacing: int) -> None:
        """Fixe l'écart entre un repère et son texte.

        Args:
            spacing: L'écart en pixels. Une valeur négative rend le choix au style courant.
        """
        spacing = max(-1, spacing)
        if self.__textSpacing != spacing:
            self.__textSpacing = spacing
            self.__refreshGeometry()

    def textMode(self) -> TextMode:
        """L'affichage du nom des indicateurs à côté de leur repère.

        Le mode fixe aussi la politique de taille du widget. En `TextMode.Collapsible`, il accepte
        de rétrécir sous sa taille préférée, jusqu'aux repères seuls.

        Par défaut : `TextMode.Visible`.
        """
        return self.__textMode

    @Slot(TextMode)
    def setTextMode(self, mode: TextMode) -> None:
        if self.__textMode != mode:
            self.__textMode = mode
            self.__applySizePolicy()
            self.__refreshGeometry()

    def isTextShown(self) -> bool:
        """Vrai si les noms sont affichés en ce moment.

        C'est toujours vrai en `TextMode.Visible`, et jamais en `TextMode.Hidden`. En
        `TextMode.Collapsible`, c'est vrai si tous les noms tiennent dans la taille actuelle du
        widget.
        """
        if self.__textMode != self.TextMode.Collapsible:
            return self.__textMode == self.TextMode.Visible
        metrics = self.__metrics()
        needed = self.__contentSize(self.__itemSizes(metrics, True), metrics)
        available = self.contentsRect().size()
        return needed.width() <= available.width() and needed.height() <= available.height()

    # ================================================================ rendering

    def bevel(self) -> Bevel:
        """Le contour des repères, pour tous les indicateurs.

        Par défaut : `Bevel.Flat`.
        """
        return self.__bevel

    @Slot(Bevel)
    def setBevel(self, bevel: Bevel) -> None:
        if self.__bevel != bevel:
            self.__bevel = bevel
            self.__markerCache.clear()
            self.update()

    def finish(self) -> Finish:
        """La surface des repères, pour tous les indicateurs.

        Par défaut : `Finish.Matte`.
        """
        return self.__finish

    @Slot(Finish)
    def setFinish(self, finish: Finish) -> None:
        if self.__finish != finish:
            self.__finish = finish
            self.__markerCache.clear()
            self.update()

    def isBlinkEnabled(self) -> bool:
        """Vrai si les états clignotants clignotent.

        Coupé, le clignotement laisse chaque état clignotant fixe, dans sa couleur. C'est le moyen
        de respecter le réglage du système qui demande de réduire les animations : le widget ne
        le lit pas lui-même, c'est à l'application d'appeler `setBlinkEnabled`.

        Par défaut : ``True``.
        """
        return self.__blinkEnabled

    @Slot(bool)
    def setBlinkEnabled(self, enabled: bool) -> None:
        if self.__blinkEnabled != enabled:
            self.__blinkEnabled = enabled
            self.__updateBlinkTimer()
            self.update()

    def blinkPeriod(self) -> int:
        """La durée d'un cycle complet de clignotement, en millisecondes.

        Un cycle montre la couleur de l'état, puis la couleur d'alternance.

        Par défaut : ``1000``.
        """
        return self.__blinkPeriod

    @Slot(int)
    def setBlinkPeriod(self, period: int) -> None:
        """Fixe la durée d'un cycle complet de clignotement.

        Une durée sous `MinimumBlinkPeriod` y est ramenée. Au-delà de trois clignotements par
        seconde, un affichage peut déclencher une crise chez une personne épileptique
        photosensible.

        Args:
            period: La durée en millisecondes.
        """
        period = max(self.MinimumBlinkPeriod, period)
        if self.__blinkPeriod != period:
            self.__blinkPeriod = period
            self.__updateBlinkTimer()

    def blinkTransition(self) -> BlinkTransition:
        """Le passage d'une couleur à l'autre pendant le clignotement.

        Par défaut : `BlinkTransition.Step`.
        """
        return self.__blinkTransition

    @Slot(BlinkTransition)
    def setBlinkTransition(self, transition: BlinkTransition) -> None:
        if self.__blinkTransition != transition:
            self.__blinkTransition = transition
            self.__blinkTick = 0
            self.__updateBlinkTimer()
            self.update()

    def blinkDarkening(self) -> int:
        """L'assombrissement qui donne la couleur d'alternance d'un état clignotant qui n'en a pas.

        Le facteur suit la convention de `QColor.darker` : ``100`` ne change rien, ``200`` rend la
        couleur deux fois plus sombre. Il vaut aussi pour une image sans image d'alternance.

        Par défaut : ``250``.
        """
        return self.__blinkDarkening

    @Slot(int)
    def setBlinkDarkening(self, factor: int) -> None:
        """Fixe l'assombrissement qui donne la couleur d'alternance.

        Args:
            factor: Le facteur, selon la convention de `QColor.darker`. Une valeur sous ``100`` y
                est ramenée : l'alternance n'est jamais plus claire que l'état.
        """
        factor = max(100, factor)
        if self.__blinkDarkening != factor:
            self.__blinkDarkening = factor
            self.__markerCache.clear()
            self.update()

    # ================================================================= geometry

    def indicatorRect(self, index: int) -> QRect:
        """La zone de l'indicateur *index*, repère et texte, en coordonnées du widget.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Le rectangle de l'indicateur.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        self.__checkIndex(index)
        return self.__layoutItems()[index].item

    def markerRect(self, index: int) -> QRect:
        """Le carré du repère de l'indicateur *index*, en coordonnées du widget.

        Il a la taille de l'indicateur d'un bouton radio, quelle que soit la forme. Il sert à
        superposer une annotation au repère, ou à l'animer.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Le carré du repère.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        self.__checkIndex(index)
        return self.__layoutItems()[index].indicator

    def textRect(self, index: int) -> QRect:
        """La zone du texte de l'indicateur *index*, en coordonnées du widget.

        Le rectangle est vide si le texte n'est pas affiché : nom vide, `TextMode.Hidden`, ou noms
        repliés en `TextMode.Collapsible`.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Le rectangle du texte, vide s'il n'est pas affiché.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        self.__checkIndex(index)
        return self.__layoutItems()[index].text

    def indicatorAt(self, position: QPoint) -> int:
        """L'index de l'indicateur situé à *position*, ou ``-1`` s'il n'y en a aucun.

        Args:
            position: La position, en coordonnées du widget.

        Returns:
            L'index de l'indicateur dont la zone contient la position, ou ``-1``.
        """
        for index, geometry in enumerate(self.__layoutItems()):
            if geometry.item.contains(position):
                return index
        return -1

    def toolTipText(self, index: int) -> str:
        """Le texte de l'infobulle de l'indicateur *index*, en HTML.

        La première ligne donne le nom de l'indicateur en gras et le nom de son état courant, ou
        un seul des deux si l'autre est vide. Les lignes suivantes listent les états possibles,
        chacun avec une puce de sa couleur, l'état courant en gras. Les noms sont échappés.

        Une classe dérivée peut redéfinir cette fonction pour composer un autre texte, brut ou
        HTML. Une chaîne vide n'affiche aucune infobulle.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Le texte, vide si l'indicateur n'a ni nom ni état possible.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        indicator = self.__indicator(index)
        name = f"<b>{html.escape(indicator.name)}</b>" if indicator.name else ""
        stateName = html.escape(self.stateName(index))
        if name and stateName:
            title = self.tr("{name}: {state}").format(name=name, state=stateName)
        else:
            title = name or stateName

        lines = [title] if title else []
        for rank, state in enumerate(indicator.stateSet.states()):
            label = html.escape(state.name())
            if rank == indicator.state:
                label = f"<b>{label}</b>"
            lines.append(f"{self.__stateBullet(state.color(), indicator.shape)}&nbsp;{label}")
        if not lines:
            return ""
        return f'<div style="white-space: nowrap;">{"<br>".join(lines)}</div>'

    @override
    def sizeHint(self) -> QSize:
        """La taille exacte des indicateurs, écarts et marges compris.

        Les noms sont comptés, sauf en `TextMode.Hidden`.
        """
        return self.__hintSize(self.__textMode != self.TextMode.Hidden)

    @override
    def minimumSizeHint(self) -> QSize:
        """La taille minimale des indicateurs, écarts et marges compris.

        Les noms ne comptent qu'en `TextMode.Visible`, car aucun nom n'est jamais élidé. En
        `TextMode.Collapsible`, les noms se replient tous ensemble.
        """
        return self.__hintSize(self.__textMode == self.TextMode.Visible)

    # ================================================================== events

    @override
    def event(self, event: QEvent) -> bool:
        # Shows the tooltip of the hovered indicator.
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            index = self.indicatorAt(event.pos())
            if index >= 0:
                text = self.toolTipText(index)
                if text:
                    # The rect makes Qt hide the tip as soon as the cursor leaves this indicator.
                    QToolTip.showText(event.globalPos(), text, self, self.indicatorRect(index))
                else:
                    QToolTip.hideText()
                    event.ignore()
                return True
        return super().event(event)

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Remembers the indicator under the left button.
        if event.button() == Qt.MouseButton.LeftButton:
            self.__pressedIndex = self.__clickableIndexAt(event.position().toPoint())
        super().mousePressEvent(event)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        # A click counts only when the left button is released over the indicator where it was pressed.
        if event.button() == Qt.MouseButton.LeftButton:
            pressed = self.__pressedIndex
            self.__pressedIndex = -1
            if pressed >= 0 and pressed == self.__clickableIndexAt(event.position().toPoint()):
                self.indicatorClicked.emit(pressed)
        super().mouseReleaseEvent(event)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.__updateBlinkTimer()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        self.__updateBlinkTimer()

    @override
    def changeEvent(self, event: QEvent) -> None:
        # Follows the changes of style, font, layout direction, palette and enabled state.
        super().changeEvent(event)
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.PaletteChange):
            self.__markerCache.clear()
        if event.type() in (QEvent.Type.StyleChange, QEvent.Type.FontChange, QEvent.Type.LayoutDirectionChange):
            self.__refreshGeometry()
        if event.type() == QEvent.Type.EnabledChange:
            self.__updateBlinkTimer()

    @override
    def paintEvent(self, _: QPaintEvent) -> None:
        # Each indicator: its marker, then its text.
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            for indicator, geometry in zip(self.__indicators, self.__layoutItems()):
                enabled = self.isEnabled() and indicator.enabled
                palette = QPalette(self.palette())
                palette.setCurrentColorGroup(QPalette.ColorGroup.Normal if enabled else QPalette.ColorGroup.Disabled)

                marker = geometry.indicator
                painter.drawPixmap(marker.topLeft(), self.__markerPixmap(indicator, palette, enabled, marker.size()))

                if not geometry.text.isEmpty():
                    self.style().drawItemText(
                        painter, geometry.text, Qt.AlignmentFlag.AlignCenter, palette, enabled, indicator.name,
                        QPalette.ColorRole.WindowText,
                    )

    # ========================================================== implementation

    @dataclass
    class _Indicator:
        name: str
        stateSet: QStateSet
        state: int
        enabled: bool
        shape: QStateIndicatorBar.Shape

        def currentState(self) -> QStateSet.State | None:
            if self.state < 0:
                return None
            return self.stateSet._QStateSet__stateAt(self.state)  # pyright: ignore[reportPrivateUsage]

    @dataclass(frozen=True)
    class _Geometry:
        item: QRect
        indicator: QRect
        text: QRect

    @dataclass(frozen=True)
    class _Metrics:
        indicatorSize: QSize
        labelSpacing: int
        itemSpacing: int

    _FrameContrast: Final[float] = 0.65  # Frame color between the background (0) and the text color (1).
    _DisabledDesaturation: Final[float] = 0.6  # Blend toward gray when disabled (0: none, 1: full gray).
    _DisabledFade: Final[float] = 0.5  # Blend toward the window background when disabled.
    _DisabledHighlight: Final[float] = 0.5  # Strength of the white highlights when disabled.
    _BevelWidth: Final[float] = 0.12  # Width of a raised or sunken contour, as a fraction of the marker size.
    _BevelLight: Final[float] = 0.65  # Blend of the lit edge toward white.
    _BevelShade: Final[float] = 0.6  # Blend of the shaded edge toward black.
    _BevelLightest: Final[float] = 88.0  # Highest L* allowed for the lit edge.
    _BevelDarkest: Final[float] = 14.0  # Lowest L* allowed for the shaded edge.
    _BevelClamp: Final[float] = 0.22  # Blend away from the extreme, for an edge beyond those limits.
    _BulletContrast: Final[float] = 18.0  # Smallest L* gap between a tooltip bullet and the tooltip background.
    _GlossScale: Final[float] = 0.78  # Size of the glossy reflection, relative to a non circular shape.
    # (position along the halo radius, white opacity out of 255)
    _SpecularFalloff: Final[tuple[tuple[float, float], ...]] = (
        (0.0, 255), (0.1, 240), (0.28, 100), (0.6, 32), (1.0, 0),
    )
    _FadeSteps: Final[int] = 6  # Levels between the two colors of a fading blink: few, so that markers stay cached.

    def __paintMarker(self, painter: QPainter, rect: QRect, indicator: QStateIndicatorBar._Indicator,
                      palette: QPalette, enabled: bool) -> None:
        """Dessine le repère d'un indicateur : sa forme, son image, son fini et son contour.

        Le widget garde chaque repère dessiné en cache. La clé du cache retient la forme, la
        couleur de remplissage, l'activation, la taille et l'image de l'état : un dessin qui
        dépendrait d'autre chose ne serait pas refait.

        Args:
            painter: Le peintre, actif sur une image transparente, anticrénelage activé.
            rect: Le carré du repère.
            indicator: L'indicateur à dessiner.
            palette: La palette, déjà réglée sur le groupe de couleurs à employer.
            enabled: ``True`` si l'indicateur est dessiné activé.
        """
        area = QRectF(rect).adjusted(0.5, 0.5, -0.5, -0.5)
        level = self.__blinkLevelOf(indicator, enabled)
        color = self.__fillColor(indicator, palette, enabled, level)
        shape = indicator.shape
        joined = (Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap, Qt.PenJoinStyle.RoundJoin)

        current = indicator.currentState()
        if current is None:
            painter.setPen(QPen(self.__frameColor(palette), 1.0, *joined))
            painter.setBrush(color)
            painter.drawPath(_shapePath(shape, area))
            return

        highlight = 1.0 if enabled else self._DisabledHighlight
        framed = current.imageMode() == QStateSet.State.ImageMode.Framed
        hasImage = not current.icon().isNull()

        if hasImage and not framed:
            # The image is the whole marker: the finish only lands on its opaque pixels.
            self.__paintImage(painter, rect, current, enabled, level)
            whole = QPainterPath()
            whole.addRect(area)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            self.__paintFinish(painter, whole, area, self.Shape.Rectangular, highlight)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            return

        # The contour is centered on the path: a wider one must not spill out of the marker square.
        flat = self.__bevel == self.Bevel.Flat
        contourWidth = 1.0 if flat else max(1.5, area.width() * self._BevelWidth)
        inset = (contourWidth - 1.0) / 2
        area = area.adjusted(inset, inset, -inset, -inset)
        path = _shapePath(shape, area)

        painter.setPen(Qt.PenStyle.NoPen)
        if self.__finish == self.Finish.Matte:
            painter.setBrush(color)
        else:
            # Wide enough to reach the corners of the non circular shapes.
            body = QRadialGradient(area.center(), area.width() / 2 * 1.35, _lightPoint(shape, area))
            if self.__finish == self.Finish.Glossy:
                body.setColorAt(0.0, color.lighter(120))
                body.setColorAt(1.0, color.darker(125))
            else:
                body.setColorAt(0.0, color)
                body.setColorAt(1.0, color.darker(140))
            painter.setBrush(body)
        painter.drawPath(path)

        if hasImage:
            painter.save()
            painter.setClipPath(path)
            self.__paintImage(painter, rect, current, enabled, level)
            painter.restore()

        self.__paintFinish(painter, path, area, shape, highlight)

        if flat:
            contour = QBrush(_edgeColor(color, _outlineTarget(color), _OutlineContrast))
        else:
            lit = _edgeColor(color, QColor(Qt.GlobalColor.white), self._BevelLight)
            shaded = _edgeColor(color, QColor(Qt.GlobalColor.black), self._BevelShade)
            # A near white lit edge, or a near black shaded one, would vanish on a window of that tone:
            # keep both away from the extremes, the lit edge still being the lighter of the two.
            if _lightness(lit) > self._BevelLightest:
                lit = _edgeColor(color, QColor(Qt.GlobalColor.black), self._BevelClamp)
            if _lightness(shaded) < self._BevelDarkest:
                shaded = _edgeColor(color, QColor(Qt.GlobalColor.white), self._BevelClamp)
            first, second = (lit, shaded) if self.__bevel == self.Bevel.Raised else (shaded, lit)
            edge = QLinearGradient(area.topLeft(), area.bottomRight())
            edge.setColorAt(0.0, first)
            edge.setColorAt(0.3, first)
            edge.setColorAt(0.7, second)
            edge.setColorAt(1.0, second)
            contour = QBrush(edge)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(contour, contourWidth, *joined))
        painter.drawPath(path)

    def __checkIndex(self, index: int) -> None:
        """Vérifie que *index* désigne un indicateur.

        Args:
            index: L'index à vérifier.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        if not 0 <= index < len(self.__indicators):
            raise IndexError(f"indicator index {index} out of range (count: {len(self.__indicators)})")

    def __indicator(self, index: int) -> QStateIndicatorBar._Indicator:
        """Les données de l'indicateur *index*, sans copie.

        Args:
            index: L'index de l'indicateur.

        Returns:
            Les données elles-mêmes, modifiables sur place.

        Raises:
            IndexError: Si *index* ne désigne aucun indicateur.
        """
        self.__checkIndex(index)
        return self.__indicators[index]

    @Slot()
    def __advanceBlink(self) -> None:
        """Avance le clignotement d'un pas et redessine le widget.

        Le minuteur interne du clignotement appelle cette fonction.
        """
        self.__blinkTick += 1
        self.update()

    def __blinkLevel(self) -> float:
        """L'avancement du clignotement, de ``0.0`` à ``1.0``.

        ``0.0`` donne la couleur de l'état et ``1.0`` la couleur d'alternance. Une valeur
        intermédiaire ne paraît que pendant un fondu (`BlinkTransition.Fade`).
        """
        if self.__blinkTransition == self.BlinkTransition.Step:
            return float(self.__blinkTick % 2)
        position = self.__blinkTick % (2 * self._FadeSteps)
        return min(position, 2 * self._FadeSteps - position) / self._FadeSteps

    def __frameColor(self, palette: QPalette) -> QColor:
        """La couleur du contour d'un repère sans état.

        Elle se situe entre le fond de la fenêtre et la couleur du texte. Elle contraste donc en
        thème clair comme en thème sombre, et pâlit avec le groupe désactivé de la palette.

        Args:
            palette: La palette, déjà réglée sur le groupe de couleurs à employer.

        Returns:
            La couleur du contour.
        """
        return _blended(
            palette.color(QPalette.ColorRole.Window), palette.color(QPalette.ColorRole.WindowText),
            self._FrameContrast,
        )

    def __fillColor(self, indicator: QStateIndicatorBar._Indicator, palette: QPalette, enabled: bool,
                   level: float) -> QColor:
        """La couleur de remplissage du repère d'un indicateur.

        C'est la couleur de l'état courant, tirée vers sa couleur d'alternance selon *level*, puis
        atténuée si l'indicateur est désactivé. Sans état, c'est la couleur de fond des champs de
        saisie (`QPalette.ColorRole.Base`).

        Args:
            indicator: L'indicateur à dessiner.
            palette: La palette, déjà réglée sur le groupe de couleurs à employer.
            enabled: ``True`` si l'indicateur est dessiné activé.
            level: L'avancement du clignotement, de ``0.0`` à ``1.0`` (voir `__blinkLevel`).

        Returns:
            La couleur de remplissage.
        """
        current = indicator.currentState()
        if current is None:
            return palette.color(QPalette.ColorRole.Base)
        color = current.color()
        if level > 0.0:
            alternate = current.blinkColor()
            if not alternate.isValid():
                alternate = color.darker(self.__blinkDarkening)
            color = _blended(color, alternate, level)
        if enabled:
            return color
        gray = qGray(color.rgb())
        desaturated = _blended(color, QColor(gray, gray, gray, color.alpha()), self._DisabledDesaturation)
        return _blended(desaturated, palette.color(QPalette.ColorRole.Window), self._DisabledFade)

    def __paintFinish(self, painter: QPainter, path: QPainterPath, area: QRectF, shape: QStateIndicatorBar.Shape,
                     highlight: float) -> None:
        """Dessine les reflets du fini (`finish`) par-dessus une surface déjà peinte.

        Le fini `Finish.Matte` ne dessine rien.

        Args:
            painter: Le peintre actif.
            path: Le tracé de la surface.
            area: Le carré dans lequel le tracé est inscrit.
            shape: La forme du tracé, qui fixe la place de la lumière.
            highlight: La force des reflets, de ``0.0`` à ``1.0``.
        """
        center = area.center()
        painter.setPen(Qt.PenStyle.NoPen)
        if self.__finish == self.Finish.Glossy:
            if shape == self.Shape.Circular:
                gloss = QPainterPath()
                gloss.addEllipse(QRectF(
                    area.left() + area.width() * 0.2, area.top() + area.height() * 0.06,
                    area.width() * 0.6, area.height() * 0.45,
                ))
            else:
                # The upper part of a shrunk copy of the shape, cut along a curve.
                shrink = QTransform()
                shrink.translate(center.x(), center.y())
                shrink.scale(self._GlossScale, self._GlossScale)
                shrink.translate(-center.x(), -center.y())
                cut = QPainterPath()
                cut.addEllipse(QRectF(
                    area.left() - area.width() * 0.2, area.top() - area.height() * 0.45,
                    area.width() * 1.4, area.height() * 0.97,
                ))
                gloss = shrink.map(path).intersected(cut)
            bounds = gloss.boundingRect()
            shine = QLinearGradient(bounds.topLeft(), bounds.bottomLeft())
            shine.setColorAt(0.0, _white(210 * highlight))
            shine.setColorAt(1.0, _white(20 * highlight))
            painter.setBrush(shine)
            painter.drawPath(gloss)

        elif self.__finish == self.Finish.Specular:
            # A tight white core, then a long faint halo, cut by the shape itself.
            spot = QRadialGradient(_lightPoint(shape, area), area.width() / 2 * 0.95)
            for position, alpha in self._SpecularFalloff:
                spot.setColorAt(position, _white(alpha * highlight))
            painter.setBrush(spot)
            painter.drawPath(path)

    def __paintImage(self, painter: QPainter, rect: QRect, state: QStateSet.State, enabled: bool,
                    level: float) -> None:
        """Dessine l'image d'un état, ajustée au carré du repère, proportions gardées.

        Pendant le clignotement, l'image laisse place à l'image d'alternance de l'état. Sans image
        d'alternance, elle s'assombrit selon `blinkDarkening`.

        Args:
            painter: Le peintre actif.
            rect: Le carré du repère.
            state: L'état dont l'image est à dessiner.
            enabled: ``True`` pour la variante activée de l'image, ``False`` pour sa variante
                désactivée.
            level: L'avancement du clignotement, de ``0.0`` à ``1.0``.
        """
        icon = state.icon()
        darkened = 0.0
        if level > 0.0:
            alternate = state.blinkIcon()
            if alternate.isNull():
                darkened = level * (1.0 - 100.0 / self.__blinkDarkening)
            elif level >= 0.5:
                icon = alternate

        mode = QIcon.Mode.Normal if enabled else QIcon.Mode.Disabled
        pixmap = icon.pixmap(rect.size(), painter.device().devicePixelRatioF(), mode)
        if pixmap.isNull():
            return
        # QIcon never scales up: do it here, so that a small image still fills the marker.
        fitted = pixmap.deviceIndependentSize().scaled(QSizeF(rect.size()), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRectF(
            rect.x() + (rect.width() - fitted.width()) / 2, rect.y() + (rect.height() - fitted.height()) / 2,
            fitted.width(), fitted.height(),
        )
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(target, pixmap, QRectF(pixmap.rect()))
        if darkened > 0.0:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            painter.fillRect(target, QColor(0, 0, 0, round(255 * darkened)))
        painter.restore()

    def __stateBullet(self, color: QColor, shape: QStateIndicatorBar.Shape) -> str:
        """La puce d'un état dans l'infobulle, en HTML.

        La puce est le caractère de la forme (``●``, ``■``, ``◆``, ``▲`` ou ``▼``), dans la couleur
        de l'état. Elle reçoit un fond contrastant si cette couleur se confond avec le fond de
        l'infobulle. Si la police de l'infobulle n'a pas ce caractère, la puce est un pavé de la
        couleur de l'état.

        Args:
            color: La couleur de l'état.
            shape: La forme du repère de l'indicateur.

        Returns:
            Un élément ``<span>``.
        """
        glyph = _ShapeGlyphs[shape]
        if not self.__isGlyphAvailable(glyph):
            return f'<span style="background-color: {color.name()};">&nbsp;&nbsp;&nbsp;</span>'
        style = f"color: {color.name()};"
        background = QToolTip.palette().color(QPalette.ColorRole.ToolTipBase)
        if abs(_lightness(color) - _lightness(background)) < self._BulletContrast:
            style += f" background-color: {_outlineColor(color).name()};"
        return f'<span style="{style}">{glyph}</span>'

    def __isGlyphAvailable(self, glyph: str) -> bool:
        """Vrai si la police de l'infobulle (`QToolTip.font`) contient le caractère *glyph*.

        Args:
            glyph: Le caractère cherché.

        Returns:
            ``True`` si la police contient le caractère.
        """
        return QFontMetrics(QToolTip.font()).inFontUcs4(ord(glyph))

    def __checkDefinition(self, stateSet: QStateSet, state: int, shape: QStateIndicatorBar.Shape) -> None:
        _checkStateSet(stateSet)
        _checkState(state, stateSet.count())
        _checkShape(shape)

    def __applyState(self, index: int, state: int) -> bool:
        indicator = self.__indicators[index]
        if indicator.state == state:
            return False
        indicator.state = state
        self.stateChanged.emit(index, state)
        return True

    def __applyStateSet(self, index: int, stateSet: QStateSet) -> bool:
        indicator = self.__indicators[index]
        indicator.stateSet = stateSet.copy()
        return indicator.state >= stateSet.count() and self.__applyState(index, self.NoState)

    def __finishStateChanges(self, changed: bool, repaint: bool = False) -> None:
        if repaint:
            self.__markerCache.clear()  # keeps the cache bounded when colors are redefined over and over
        if changed or repaint:
            self.update()
            self.__syncAccessibleDescription()
            self.__updateBlinkTimer()
        if changed:
            self.statesChanged.emit()

    def __indicatorsChanged(self) -> None:
        self.__syncAccessibleDescription()
        self.__updateBlinkTimer()
        self.__refreshGeometry()

    def __syncAccessibleDescription(self) -> None:
        self.setAccessibleDescription(self.summaryText())

    def __clickableIndexAt(self, position: QPoint) -> int:
        index = self.indicatorAt(position)
        return index if index >= 0 and self.__indicators[index].enabled else -1

    def __blinks(self, indicator: QStateIndicatorBar._Indicator, enabled: bool) -> bool:
        current = indicator.currentState()
        return enabled and self.__blinkEnabled and current is not None and current.isBlinking()

    def __blinkLevelOf(self, indicator: QStateIndicatorBar._Indicator, enabled: bool) -> float:
        return self.__blinkLevel() if self.__blinks(indicator, enabled) else 0.0

    def __updateBlinkTimer(self) -> None:
        needed = self.isVisible() and self.isEnabled() and any(
            self.__blinks(indicator, indicator.enabled) for indicator in self.__indicators
        )
        if needed:
            fading = self.__blinkTransition == self.BlinkTransition.Fade
            self.__blinkTimer.setInterval(self.__blinkPeriod // (2 * (self._FadeSteps if fading else 1)))
            if not self.__blinkTimer.isActive():
                self.__blinkTimer.start()
        elif self.__blinkTimer.isActive():
            # Stops on the state's own color, never on the alternate one.
            self.__blinkTimer.stop()
            self.__blinkTick = 0
            self.update()

    def __refreshGeometry(self) -> None:
        self.updateGeometry()
        self.update()

    def __applySizePolicy(self) -> None:
        if self.__textMode == self.TextMode.Collapsible:
            # May shrink below the size hint, down to the markers alone.
            policy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        else:
            policy = QSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)
            if self.__orientation == Qt.Orientation.Vertical:
                policy.transpose()
        self.setSizePolicy(policy)

    def __metrics(self) -> QStateIndicatorBar._Metrics:
        style = self.style()
        option = QStyleOptionButton()
        option.initFrom(self)

        indicatorSize = QSize(
            style.pixelMetric(QStyle.PixelMetric.PM_ExclusiveIndicatorWidth, option, self),
            style.pixelMetric(QStyle.PixelMetric.PM_ExclusiveIndicatorHeight, option, self),
        )
        labelSpacing = self.__textSpacing
        if labelSpacing < 0:
            labelSpacing = style.pixelMetric(QStyle.PixelMetric.PM_RadioButtonLabelSpacing, option, self)

        # Both spacing queries may answer -1 (left to the layout by the style).
        radioButton = QSizePolicy.ControlType.RadioButton
        itemSpacing = self.__spacing
        if itemSpacing < 0:
            itemSpacing = style.layoutSpacing(radioButton, radioButton, self.__orientation, option, self)
        if itemSpacing < 0:
            horizontal = self.__orientation == Qt.Orientation.Horizontal
            itemSpacing = style.pixelMetric(
                QStyle.PixelMetric.PM_LayoutHorizontalSpacing if horizontal
                else QStyle.PixelMetric.PM_LayoutVerticalSpacing,
                option, self,
            )
        if itemSpacing < 0:
            itemSpacing = indicatorSize.width() // 2
        # A text must never sit closer to the next marker than to its own.
        itemSpacing = max(itemSpacing, labelSpacing)

        return self._Metrics(indicatorSize, labelSpacing, itemSpacing)

    def __textWidth(self, indicator: QStateIndicatorBar._Indicator, withText: bool) -> int:
        if not withText or not indicator.name:
            return 0
        return self.fontMetrics().horizontalAdvance(indicator.name)

    def __isStacked(self) -> bool:
        return self.__markerPosition in (self.MarkerPosition.AboveText, self.MarkerPosition.BelowText)

    def __itemSizes(self, metrics: QStateIndicatorBar._Metrics, withText: bool) -> list[QSize]:
        marker = metrics.indicatorSize
        textHeight = self.fontMetrics().height()
        stacked = self.__isStacked()

        sizes: list[QSize] = []
        for indicator in self.__indicators:
            textWidth = self.__textWidth(indicator, withText)
            if not textWidth:
                sizes.append(QSize(marker))
            elif stacked:
                sizes.append(QSize(
                    max(marker.width(), textWidth), marker.height() + metrics.labelSpacing + textHeight,
                ))
            else:
                sizes.append(QSize(
                    marker.width() + metrics.labelSpacing + textWidth, max(marker.height(), textHeight),
                ))

        # A shared cross size keeps the markers aligned along the bar.
        if self.__orientation == Qt.Orientation.Horizontal:
            height = max((size.height() for size in sizes), default=0)
            return [QSize(size.width(), height) for size in sizes]
        width = max((size.width() for size in sizes), default=0)
        return [QSize(width, size.height()) for size in sizes]

    def __contentSize(self, sizes: list[QSize], metrics: QStateIndicatorBar._Metrics) -> QSize:
        gaps = max(0, len(sizes) - 1) * metrics.itemSpacing
        if self.__orientation == Qt.Orientation.Horizontal:
            return QSize(
                sum(size.width() for size in sizes) + gaps, max((size.height() for size in sizes), default=0),
            )
        return QSize(
            max((size.width() for size in sizes), default=0), sum(size.height() for size in sizes) + gaps,
        )

    def __hintSize(self, withText: bool) -> QSize:
        metrics = self.__metrics()
        return self.__contentSize(self.__itemSizes(metrics, withText), metrics).grownBy(self.contentsMargins())

    def __placeParts(self, item: QRect, textWidth: int, metrics: QStateIndicatorBar._Metrics) -> tuple[QRect, QRect]:
        marker = metrics.indicatorSize
        textHeight = self.fontMetrics().height()
        centeredX = item.left() + (item.width() - marker.width()) // 2
        centeredY = item.top() + (item.height() - marker.height()) // 2
        stackedTextWidth = item.width() if textWidth else 0

        position = self.__markerPosition
        if position == self.MarkerPosition.BeforeText:
            markerRect = QRect(QPoint(item.left(), centeredY), marker)
            textRect = QRect(markerRect.right() + 1 + metrics.labelSpacing, item.top(), textWidth, item.height())
        elif position == self.MarkerPosition.AfterText:
            markerRect = QRect(QPoint(item.right() + 1 - marker.width(), centeredY), marker)
            textRect = QRect(
                markerRect.left() - metrics.labelSpacing - textWidth, item.top(), textWidth, item.height(),
            )
        elif position == self.MarkerPosition.AboveText:
            markerRect = QRect(QPoint(centeredX, item.top()), marker)
            textRect = QRect(item.left(), item.bottom() + 1 - textHeight, stackedTextWidth, textHeight)
        else:
            markerRect = QRect(QPoint(centeredX, item.bottom() + 1 - marker.height()), marker)
            textRect = QRect(item.left(), item.top(), stackedTextWidth, textHeight)
        return markerRect, textRect

    def __layoutItems(self) -> list[QStateIndicatorBar._Geometry]:
        metrics = self.__metrics()
        withText = self.isTextShown()
        sizes = self.__itemSizes(metrics, withText)
        direction = self.layoutDirection()
        horizontal = self.__orientation == Qt.Orientation.Horizontal
        block = QStyle.alignedRect(
            direction, self.__alignment, self.__contentSize(sizes, metrics), self.contentsRect(),
        )

        x = block.left()
        y = block.top()
        geometries: list[QStateIndicatorBar._Geometry] = []
        for indicator, size in zip(self.__indicators, sizes):
            item = QRect(QPoint(x, y), size)
            rects = (item, *self.__placeParts(item, self.__textWidth(indicator, withText), metrics))
            # Laid out left to right, then mirrored as a whole when right to left.
            geometries.append(self._Geometry(*(QStyle.visualRect(direction, block, rect) for rect in rects)))
            if horizontal:
                x += size.width() + metrics.itemSpacing
            else:
                y += size.height() + metrics.itemSpacing
        return geometries

    def __markerPixmap(self, indicator: QStateIndicatorBar._Indicator, palette: QPalette, enabled: bool,
                       size: QSize) -> QPixmap:
        # A marker only depends on this key: each distinct one is rendered once, then reused by every paint.
        ratio = self.devicePixelRatioF()
        level = self.__blinkLevelOf(indicator, enabled)
        color = self.__fillColor(indicator, palette, enabled, level)
        current = indicator.currentState()
        image: tuple[object, ...] = ()
        if current is not None and not current.icon().isNull():
            # The fill color already carries the blink level, an image does not.
            image = (current.icon().cacheKey(), current.blinkIcon().cacheKey(), current.imageMode(), level)
        key = (indicator.shape, current is None, color.rgba(), enabled, size.width(), size.height(), ratio, image)
        pixmap = self.__markerCache.get(key)
        if pixmap is None:
            pixmap = QPixmap(size * ratio)
            pixmap.setDevicePixelRatio(ratio)
            pixmap.fill(Qt.GlobalColor.transparent)
            with QPainter(pixmap) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                self.__paintMarker(painter, QRect(QPoint(0, 0), size), indicator, palette, enabled)
            self.__markerCache[key] = pixmap
        return pixmap

    # -- Reached by their mangled name ---------------------------------------------
    # The tests reach these private members. Python mangles a private name with the class it is
    # written in: outside this class, `__blinkLevel` is `_QStateIndicatorBar__blinkLevel`. Pyright
    # does not mangle: each line below, a no-op at run time, declares the mangled name to it. Like a
    # friend declaration, the list says who reaches in.

    # By the tests only (they also redefine `__isGlyphAvailable`, to choose the bullet drawn).
    _QStateIndicatorBar__advanceBlink = __advanceBlink
    _QStateIndicatorBar__blinkLevel = __blinkLevel
    _QStateIndicatorBar__isGlyphAvailable = __isGlyphAvailable


class QStateSet:
    """Les états possibles d'un indicateur : une suite ordonnée d'états, chacun avec son nom et sa couleur.

    Un indicateur de `QStateIndicatorBar` passe d'un état à l'autre, et chaque état a son nom et
    sa couleur : « Stopped » en rouge, « Running » en vert. `QStateSet` décrit ces états possibles,
    dans l'ordre. Le rang d'un état dans le jeu est la valeur que reçoit
    `QStateIndicatorBar.setState`. Chaque état est un `State`, qui peut aussi clignoter ou porter
    une image.

    C'est une classe valeur, comme `QPalette` : un widget n'en garde et n'en rend que des copies.
    Pour changer les états d'un indicateur, on prend son jeu, on le modifie, puis on le lui
    redonne. `copy` donne une copie indépendante. Deux jeux sont égaux quand ils ont des états
    égaux, dans le même ordre. Modifiable, un jeu n'est pas hachable, comme une liste : il ne sert
    pas de clé de dictionnaire.

    .. rubric:: Construction

    Un jeu se construit vide puis se remplit par `append` ou `insert`, ou d'un coup à partir
    d'une suite d'états. `fromColors` est la forme courte, quand chaque état se résume à un nom
    et une couleur. `replace`, `removeAt` et `clear` modifient le jeu. Le jeu copie chaque état
    qu'il reçoit, et `state` et `states` rendent des copies : pour changer un état du jeu, on le
    redonne par `replace`.

    >>> states = QStateSet.fromColors(["gray", "green"], ["Off", "On"])
    >>> states.append(QStateSet.State("Fault", "red", blinking=True))
    >>> states.count(), states.names(), states.indexOf("Fault")
    (3, ['Off', 'On', 'Fault'], 2)
    >>> states.state(2).isBlinking(), states == states.copy()
    (True, True)

    .. rubric:: Jeux courants

    Des fonctions statiques créent les jeux les plus fréquents.

    .. list-table::
       :header-rows: 1
       :widths: 25 75

       * - Fonction
         - États, dans l'ordre
       * - `onOff`
         - Off (gris), On (vert)
       * - `connection`
         - Offline (gris), Online (bleu)
       * - `trafficLight`
         - Stop (rouge), Caution (ambre), Go (vert)
       * - `severity`
         - Ok (vert), Warning (ambre), Error (rouge), Critical (rouge sombre, clignotant)
       * - `activity`
         - Stopped (rouge), Starting (ambre), Running (vert)
       * - `passFail`
         - Fail (rouge), Pass (vert)

    Les noms sont en anglais et passent par le système de traduction de Qt, dans le contexte
    ``QStateSet`` : une application qui installe une traduction les affiche dans sa langue.
    Chaque appel crée un nouveau jeu.

    .. rubric:: Jeux calculés

    Deux fonctions statiques calculent les couleurs d'après les noms donnés, un état par nom.
    `gradient` fait progresser les couleurs entre deux extrêmes. Il convient à une grandeur
    ordonnée : un niveau, une température, une charge. `categorical` donne des couleurs bien
    distinctes, pour des catégories sans ordre.

    >>> levels = QStateSet.gradient("#000000", "#ffffff", ["Vide", "Moitié", "Plein"])
    >>> [color.name() for color in levels.colors()]
    ['#000000', '#808080', '#ffffff']

    See Also:
        `QStateIndicatorBar`, `QPalette`.
    """

    class State:
        """Un état possible d'un indicateur : un nom, une couleur et, au besoin, un clignotement ou une image.

        Seuls le nom et la couleur sont requis. Un état est une valeur : il se compare par ``==``
        et se copie par `State.copy`. Deux états sont égaux quand tous leurs constituants le
        sont. Modifiable, un état n'est pas hachable. Ses couleurs et ses images sont copiées à l'entrée comme à la sortie. Une couleur
        s'y donne sous toute forme que `QColor` accepte : un `QColor`, une `Qt.GlobalColor` ou un
        nom, comme ``"#2e7d32"`` ou ``"green"``. Une couleur invalide lève `ValueError`. ::

            QStateSet.State("Surchauffe", "#c62828", blinking=True)

        .. list-table::
           :header-rows: 1
           :widths: 22 48 30

           * - Constituant
             - Rôle
             - Fonctions
           * - Nom
             - Affiché dans l'infobulle et dans `QStateIndicatorBar.summaryText`. Requis.
             - `State.name`, `State.setName`
           * - Couleur
             - La couleur du repère et de la puce d'infobulle. Requise.
             - `State.color`, `State.setColor`
           * - Clignotement
             - Vrai si l'état clignote. Par défaut : ``False``.
             - `State.isBlinking`, `State.setBlinking`
           * - Couleur d'alternance
             - La couleur avec laquelle l'état alterne quand il clignote. Par défaut : invalide,
               et le widget assombrit la couleur de l'état
               (`QStateIndicatorBar.blinkDarkening`).
             - `State.blinkColor`, `State.setBlinkColor`
           * - Image
             - Une image dessinée à la place du repère. Par défaut : aucune.
             - `State.icon`, `State.setIcon`
           * - Image d'alternance
             - L'image avec laquelle l'image alterne quand l'état clignote. Par défaut : aucune,
               et le widget assombrit l'image.
             - `State.blinkIcon`, `State.setBlinkIcon`
           * - Mode d'image
             - La façon dont l'image occupe le repère. Avec ``ImageMode.Standalone``, le défaut,
               l'image est le repère entier, avec sa propre silhouette, sans forme ni biseau :
               cela convient à un pictogramme détouré. Avec ``ImageMode.Framed``, l'image
               remplit la forme de l'indicateur, qui la découpe et reçoit le biseau : cela
               convient à une texture.
             - `State.imageMode`, `State.setImageMode`
        """

        class ImageMode(Enum):
            """La façon dont l'image d'un état occupe le repère."""

            Standalone = 0
            """L'image est le repère entier, avec sa propre silhouette. La forme et le biseau ne
            s'appliquent pas. Convient à un pictogramme détouré."""
            Framed = 1
            """L'image remplit la forme de l'indicateur, qui la découpe et reçoit le biseau.
            Convient à une texture."""

        def __init__(self, name: str, color: QColor | Qt.GlobalColor | str, blinking: bool = False,
                     blinkColor: QColor | Qt.GlobalColor | str | None = None, icon: QIcon | None = None,
                     blinkIcon: QIcon | None = None, imageMode: ImageMode = ImageMode.Standalone) -> None:
            """Construit un état.

            Args:
                name: Le nom de l'état.
                color: La couleur de l'état.
                blinking: ``True`` si l'état clignote.
                blinkColor: La couleur d'alternance, ou ``None`` pour laisser le widget la calculer.
                icon: L'image dessinée à la place du repère, ou ``None``.
                blinkIcon: L'image d'alternance, ou ``None`` pour laisser le widget assombrir
                    l'image.
                imageMode: La façon dont l'image occupe le repère.

            Raises:
                TypeError: Si *name* n'est pas une chaîne, ou *imageMode* pas un `ImageMode`.
                ValueError: Si une couleur donnée est invalide.
            """
            self.__name: str = ""
            self.__color: QColor = QColor()
            self.__blinking: bool = False
            self.__blinkColor: QColor = QColor()
            self.__icon: QIcon = QIcon()
            self.__blinkIcon: QIcon = QIcon()
            self.__imageMode: QStateSet.State.ImageMode = imageMode

            self.setName(name)
            self.setColor(color)
            self.setBlinking(blinking)
            self.setBlinkColor(blinkColor)
            self.setIcon(icon)
            self.setBlinkIcon(blinkIcon)
            self.setImageMode(imageMode)

        def name(self) -> str:
            """Le nom de l'état, affiché dans l'infobulle et dans le résumé de la barre."""
            return self.__name

        def setName(self, name: str) -> None:
            """Change le nom de l'état.

            Args:
                name: Le nouveau nom.

            Raises:
                TypeError: Si *name* n'est pas une chaîne.
            """
            _checkNames([name])
            self.__name = name

        def color(self) -> QColor:
            """La couleur de l'état, celle du repère et de la puce d'infobulle. La fonction rend une copie."""
            return QColor(self.__color)

        def setColor(self, color: QColor | Qt.GlobalColor | str) -> None:
            """Change la couleur de l'état.

            Une couleur refusée laisse l'état inchangé.

            Args:
                color: La nouvelle couleur. Elle est copiée.

            Raises:
                ValueError: Si la couleur est invalide.
            """
            self.__color = _validatedColor(color)

        def isBlinking(self) -> bool:
            """Vrai si l'état clignote. Par défaut : ``False``."""
            return self.__blinking

        def setBlinking(self, blinking: bool) -> None:
            """Fait clignoter l'état, ou non.

            Args:
                blinking: ``True`` pour qu'il clignote.
            """
            self.__blinking = bool(blinking)

        def blinkColor(self) -> QColor:
            """La couleur avec laquelle l'état alterne quand il clignote. La fonction rend une copie.

            Une couleur invalide laisse le widget la calculer, en assombrissant la couleur de l'état
            selon `QStateIndicatorBar.blinkDarkening`. Par défaut : une couleur invalide.
            """
            return QColor(self.__blinkColor)

        def setBlinkColor(self, color: QColor | Qt.GlobalColor | str | None) -> None:
            """Change la couleur d'alternance du clignotement.

            Args:
                color: La nouvelle couleur, ou ``None`` pour laisser le widget la calculer.

            Raises:
                ValueError: Si la couleur donnée est invalide.
            """
            self.__blinkColor = QColor() if color is None else _validatedColor(color)

        def icon(self) -> QIcon:
            """L'image dessinée à la place du repère, nulle quand le repère est dessiné.

            Par défaut : une image nulle.
            """
            return QIcon(self.__icon)

        def setIcon(self, icon: QIcon | None) -> None:
            """Change l'image dessinée à la place du repère.

            Args:
                icon: La nouvelle image, ou ``None`` pour revenir au dessin.
            """
            self.__icon = QIcon() if icon is None else QIcon(icon)

        def blinkIcon(self) -> QIcon:
            """L'image avec laquelle `State.icon` alterne quand l'état clignote.

            Une image nulle laisse le widget assombrir `State.icon`. Par défaut : une image nulle.
            """
            return QIcon(self.__blinkIcon)

        def setBlinkIcon(self, icon: QIcon | None) -> None:
            """Change l'image d'alternance du clignotement.

            Args:
                icon: La nouvelle image, ou ``None`` pour laisser le widget assombrir `State.icon`.
            """
            self.__blinkIcon = QIcon() if icon is None else QIcon(icon)

        def imageMode(self) -> ImageMode:
            """La façon dont l'image occupe le repère. Sans image, le mode est sans effet.

            Par défaut : `ImageMode.Standalone`.
            """
            return self.__imageMode

        def setImageMode(self, mode: ImageMode) -> None:
            """Change la façon dont l'image occupe le repère.

            Args:
                mode: Le nouveau mode.

            Raises:
                TypeError: Si *mode* n'est pas un `ImageMode`.
            """
            if not isinstance(mode, QStateSet.State.ImageMode):  # pyright: ignore[reportUnnecessaryIsInstance]
                raise TypeError(f"expected a QStateSet.State.ImageMode, got {type(mode).__name__}")
            self.__imageMode = mode

        def copy(self) -> QStateSet.State:
            """Rend une copie indépendante de l'état, égale à lui."""
            return QStateSet.State(
                self.__name, self.__color, self.__blinking,
                self.__blinkColor if self.__blinkColor.isValid() else None,
                self.__icon, self.__blinkIcon, self.__imageMode,
            )

        @override
        def __eq__(self, other: object) -> bool:
            if not isinstance(other, QStateSet.State):
                return NotImplemented
            return self.__identity() == other.__identity()

        __hash__: ClassVar[None] = None  # type: ignore[assignment]  # mutable: unhashable, as a list

        @override
        def __repr__(self) -> str:
            details = f"{self.__name!r}, {self.__color.name(QColor.NameFormat.HexArgb)!r}"
            if self.__blinking:
                details += ", blinking=True"
            return f"QStateSet.State({details})"

        def __identity(self) -> tuple[object, ...]:
            """Les valeurs qui décident de l'égalité de deux états.

            Ce sont les sept constituants. Une image y compte par sa clé de cache
            (`QIcon.cacheKey`) : deux copies d'une même image sont égales.
            """
            return (
                self.__name, self.__color.rgba(), self.__blinking,
                self.__blinkColor.rgba() if self.__blinkColor.isValid() else None,
                self.__icon.cacheKey(), self.__blinkIcon.cacheKey(), self.__imageMode,
            )

    def __init__(self, states: Iterable[State] = ()) -> None:
        """Construit un jeu à partir d'une suite d'états, vide par défaut.

        Args:
            states: Les états du jeu, dans l'ordre. Ils sont copiés.

        Raises:
            TypeError: Si un élément n'est pas un `State`.
        """
        self.__states: list[QStateSet.State] = []
        for state in states:
            self.append(state)

    # ================================================================== content

    def count(self) -> int:
        """Le nombre d'états du jeu."""
        return len(self.__states)

    def isEmpty(self) -> bool:
        """Vrai si le jeu n'a aucun état."""
        return not self.__states

    def state(self, index: int) -> State:
        """L'état de rang *index*.

        La fonction rend une copie : la modifier ne change pas le jeu. Pour changer l'état, on
        redonne la copie modifiée à `replace`.

        Args:
            index: Le rang de l'état.

        Returns:
            Une copie de l'état.

        Raises:
            IndexError: Si *index* ne désigne aucun état du jeu.
        """
        return self.__stateAt(index).copy()

    def states(self) -> list[State]:
        """Une copie de chaque état, dans l'ordre du jeu."""
        return [state.copy() for state in self.__states]

    def names(self) -> list[str]:
        """Le nom de chaque état, dans l'ordre du jeu."""
        return [state.name() for state in self.__states]

    def colors(self) -> list[QColor]:
        """La couleur de chaque état, dans l'ordre du jeu. Les couleurs sont des copies."""
        return [state.color() for state in self.__states]

    def indexOf(self, name: str) -> int:
        """Le rang du premier état nommé *name*, ou ``-1`` si aucun ne porte ce nom.

        La casse compte.

        Args:
            name: Le nom cherché.

        Returns:
            Le rang, ou ``-1``.
        """
        for index, state in enumerate(self.__states):
            if state.name() == name:
                return index
        return -1

    # ================================================================== edition

    def append(self, state: State) -> None:
        """Ajoute un état à la fin du jeu.

        Args:
            state: L'état à ajouter. Il est copié.

        Raises:
            TypeError: Si *state* n'est pas un `State`.
        """
        self.insert(len(self.__states), state)

    def insert(self, index: int, state: State) -> None:
        """Insère un état au rang *index*. Les suivants avancent d'un rang.

        Args:
            index: Le rang d'insertion, ramené entre ``0`` et `count`.
            state: L'état à insérer. Il est copié.

        Raises:
            TypeError: Si *state* n'est pas un `State`.
        """
        _checkStateType(state)
        self.__states.insert(max(0, min(index, len(self.__states))), state.copy())

    def replace(self, index: int, state: State) -> None:
        """Remplace l'état de rang *index*.

        Args:
            index: Le rang de l'état à remplacer.
            state: Le nouvel état. Il est copié.

        Raises:
            IndexError: Si *index* ne désigne aucun état du jeu.
            TypeError: Si *state* n'est pas un `State`.
        """
        self.__stateAt(index)
        _checkStateType(state)
        self.__states[index] = state.copy()

    def removeAt(self, index: int) -> None:
        """Retire l'état de rang *index*. Les suivants reculent d'un rang.

        Args:
            index: Le rang de l'état à retirer.

        Raises:
            IndexError: Si *index* ne désigne aucun état du jeu.
        """
        self.__stateAt(index)
        del self.__states[index]

    def clear(self) -> None:
        """Retire tous les états du jeu."""
        self.__states.clear()

    def copy(self) -> QStateSet:
        """Rend une copie indépendante du jeu, égale à lui."""
        return QStateSet(self.__states)

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, QStateSet):
            return NotImplemented
        return self.__states == other.__states

    __hash__: ClassVar[None] = None  # type: ignore[assignment]  # mutable: unhashable, as a list

    @override
    def __repr__(self) -> str:
        return f"QStateSet({self.__states!r})"

    # ============================================================== common sets

    @staticmethod
    def fromColors(colors: Sequence[QColor | Qt.GlobalColor | str], names: Sequence[str]) -> QStateSet:
        """Crée un jeu d'états simples, chacun fait d'une couleur et d'un nom.

        Args:
            colors: La couleur de chaque état, sous toute forme que `QColor` accepte.
            names: Le nom de chaque état, autant que de couleurs.

        Returns:
            Le jeu, d'autant d'états que de noms.

        Raises:
            TypeError: Si *names* est une chaîne seule ou contient autre chose que des chaînes.
            ValueError: Si les deux listes n'ont pas la même longueur, ou si une couleur est
                invalide.
        """
        _checkNames(names)
        if len(colors) != len(names):
            raise ValueError(f"colors and names must have the same length ({len(colors)} != {len(names)})")
        return QStateSet(QStateSet.State(name, color) for name, color in zip(names, colors))

    @staticmethod
    def onOff() -> QStateSet:
        """Crée le jeu d'un élément éteint ou allumé : Off (gris), On (vert)."""
        return QStateSet.fromColors([_Gray, _Green], [_translated("Off"), _translated("On")])

    @staticmethod
    def connection() -> QStateSet:
        """Crée le jeu d'une liaison : Offline (gris), Online (bleu)."""
        return QStateSet.fromColors([_Gray, _Blue], [_translated("Offline"), _translated("Online")])

    @staticmethod
    def trafficLight() -> QStateSet:
        """Crée le jeu d'un feu de circulation : Stop (rouge), Caution (ambre), Go (vert)."""
        return QStateSet.fromColors(
            [_Red, _Amber, _Green], [_translated("Stop"), _translated("Caution"), _translated("Go")],
        )

    @staticmethod
    def severity() -> QStateSet:
        """Crée le jeu d'un niveau de gravité croissant.

        Les quatre états sont Ok (vert), Warning (ambre), Error (rouge) et Critical (rouge sombre).
        Seul Critical clignote.
        """
        states = QStateSet.fromColors(
            [_Green, _Amber, _Red], [_translated("Ok"), _translated("Warning"), _translated("Error")],
        )
        states.append(QStateSet.State(_translated("Critical"), _DarkRed, blinking=True))
        return states

    @staticmethod
    def activity() -> QStateSet:
        """Crée le jeu d'un appareil qui démarre et s'arrête : Stopped (rouge), Starting (ambre), Running (vert)."""
        return QStateSet.fromColors(
            [_Red, _Amber, _Green], [_translated("Stopped"), _translated("Starting"), _translated("Running")],
        )

    @staticmethod
    def passFail() -> QStateSet:
        """Crée le jeu d'un résultat de vérification : Fail (rouge), Pass (vert)."""
        return QStateSet.fromColors([_Red, _Green], [_translated("Fail"), _translated("Pass")])

    # ============================================================ computed sets

    @staticmethod
    def gradient(start: QColor | Qt.GlobalColor | str, end: QColor | Qt.GlobalColor | str,
                 names: Sequence[str]) -> QStateSet:
        """Crée un jeu dont les couleurs progressent de *start* à *end*.

        Le jeu convient à une grandeur ordonnée : un niveau, une température, une charge. Les
        couleurs sont réparties également en teinte, saturation et clarté (TSL, ou HSL en
        anglais). La teinte suit le plus court chemin sur le cercle des couleurs. Une extrémité
        grise n'a pas de teinte : elle prend celle de l'autre extrémité. Les deux extrémités sont
        exactement *start* et *end*.

        Args:
            start: La couleur du premier état.
            end: La couleur du dernier état.
            names: Le nom de chaque état. Leur nombre fixe le nombre de couleurs. Un seul nom
                reçoit *start*.

        Returns:
            Le jeu, d'autant d'états que de noms.

        Raises:
            TypeError: Si *names* est une chaîne seule ou contient autre chose que des chaînes.
            ValueError: Si *start* ou *end* est une couleur invalide.
        """
        _checkNames(names)
        first = _validatedColor(start)
        last = _validatedColor(end)
        # One accessor per component rather than getHslF(), which the PySide6 stub types as
        # an object: the values are the same.
        firstHue, firstSaturation = first.hslHueF(), first.hslSaturationF()
        firstLightness, firstAlpha = first.lightnessF(), first.alphaF()
        lastHue, lastSaturation = last.hslHueF(), last.hslSaturationF()
        lastLightness, lastAlpha = last.lightnessF(), last.alphaF()
        # An achromatic color reports a hue of -1.
        if firstHue < 0:
            firstHue = max(lastHue, 0.0)
        if lastHue < 0:
            lastHue = firstHue
        turn = lastHue - firstHue
        if turn > 0.5:
            turn -= 1.0
        elif turn < -0.5:
            turn += 1.0

        colors: list[QColor] = []
        for position in range(len(names)):
            amount = position / (len(names) - 1) if len(names) > 1 else 0.0
            colors.append(QColor.fromHslF(
                (firstHue + turn * amount) % 1.0,
                firstSaturation + (lastSaturation - firstSaturation) * amount,
                firstLightness + (lastLightness - firstLightness) * amount,
                firstAlpha + (lastAlpha - firstAlpha) * amount,
            ).toRgb())
        # The round trip through HSL may shift a channel by one: both ends stay exactly as given.
        if colors:
            colors[0] = first
        if len(colors) > 1:
            colors[-1] = last
        return QStateSet.fromColors(colors, names)

    @staticmethod
    def categorical(names: Sequence[str], saturation: float = 0.65, lightness: float = 0.45) -> QStateSet:
        """Crée un jeu de couleurs bien distinctes, sans ordre entre elles.

        Le jeu convient à des catégories : des modes, des zones, des équipes. Les teintes sont
        réparties également autour du cercle des couleurs, à partir du rouge.

        Args:
            names: Le nom de chaque état. Leur nombre fixe le nombre de couleurs.
            saturation: La saturation commune, de ``0.0`` à ``1.0``.
            lightness: La clarté commune, de ``0.0`` à ``1.0``.

        Returns:
            Le jeu, d'autant d'états que de noms.

        Raises:
            TypeError: Si *names* est une chaîne seule ou contient autre chose que des chaînes.
            ValueError: Si *saturation* ou *lightness* sort de l'intervalle de ``0.0`` à ``1.0``.
        """
        _checkNames(names)
        if not (0.0 <= saturation <= 1.0 and 0.0 <= lightness <= 1.0):
            raise ValueError(f"saturation and lightness must be within 0.0 and 1.0 ({saturation}, {lightness})")
        colors = [
            QColor.fromHslF(position / len(names), saturation, lightness).toRgb() for position in range(len(names))
        ]
        return QStateSet.fromColors(colors, names)

    # ========================================================== implementation

    def __stateAt(self, index: int) -> State:
        """L'état de rang *index* lui-même, sans copie, à ne pas modifier.

        Le widget s'en sert pour lire ses propres jeux à chaque dessin, sans copier d'état.

        Args:
            index: Le rang de l'état.

        Returns:
            L'état lui-même.

        Raises:
            IndexError: Si *index* ne désigne aucun état du jeu.
        """
        if not 0 <= index < len(self.__states):
            raise IndexError(f"state {index} out of range (state count: {len(self.__states)})")
        return self.__states[index]

    # -- Reached by their mangled name ---------------------------------------------
    # Python mangles a private name with the class it is written in: outside this class, `__stateAt`
    # is `_QStateSet__stateAt`. Pyright does not mangle: the line below, a no-op at run time,
    # declares the mangled name to it. Like a friend declaration, the list says who reaches in.

    # By `QStateIndicatorBar._Indicator`, which reads its own state set at each paint.
    _QStateSet__stateAt = __stateAt


_Gray: Final[str] = "#9e9e9e"
_Green: Final[str] = "#2e7d32"
_Blue: Final[str] = "#1565c0"
_Amber: Final[str] = "#f9a825"
_Red: Final[str] = "#c62828"
_DarkRed: Final[str] = "#7f0000"

_OutlineLightnessThreshold: Final[float] = 33.0  # Below this L*, a darker outline would not show: lighten instead.
_OutlineContrast: Final[float] = 0.45  # Blend of the outline toward black or white.
_CornerRadius: Final[float] = 0.14  # Corner radius of the rectangular shape, as a fraction of its size.

# Position of the light inside each shape, from its center, as fractions of its half size.
# Toward the top left, but pulled in where the shape is narrow there.
_LightOffsets: Final[dict[QStateIndicatorBar.Shape, tuple[float, float]]] = {
    QStateIndicatorBar.Shape.Circular: (-0.35, -0.35),
    QStateIndicatorBar.Shape.Rectangular: (-0.42, -0.42),
    QStateIndicatorBar.Shape.Diamond: (-0.24, -0.24),
    QStateIndicatorBar.Shape.TriangleUp: (-0.2, 0.2),
    QStateIndicatorBar.Shape.TriangleDown: (-0.3, -0.5),
}

# Characters drawing each shape, for the colored bullets of the tooltip.
_ShapeGlyphs: Final[dict[QStateIndicatorBar.Shape, str]] = {
    QStateIndicatorBar.Shape.Circular: "●",
    QStateIndicatorBar.Shape.Rectangular: "■",
    QStateIndicatorBar.Shape.Diamond: "◆",
    QStateIndicatorBar.Shape.TriangleUp: "▲",
    QStateIndicatorBar.Shape.TriangleDown: "▼",
}


def _validatedColor(color: QColor | Qt.GlobalColor | str) -> QColor:
    """Renvoie une copie validée d'une couleur.

    Args:
        color: Couleur, sous l'une des formes que `QColor` accepte.

    Returns:
        La couleur, convertie en `QColor`.

    Raises:
        ValueError: Si la couleur est invalide.
    """
    result = QColor(color)
    if not result.isValid():
        raise ValueError(f"invalid color: {color!r}")
    return result


def _lightPoint(shape: QStateIndicatorBar.Shape, area: QRectF) -> QPointF:
    """Renvoie la position de la lumière dans une forme de repère.

    Args:
        shape: Forme du repère.
        area: Carré dans lequel la forme est inscrite.

    Returns:
        Le point éclairé, vers le haut à gauche et à l'intérieur de la forme.
    """
    offset = _LightOffsets[shape]
    radius = area.width() / 2
    return area.center() + QPointF(offset[0] * radius, offset[1] * radius)


def _checkNames(names: Sequence[str]) -> None:
    """Lève `TypeError` si `names` n'est pas une suite de chaînes.

    Une chaîne seule est refusée : elle se parcourt lettre par lettre, et
    créerait un élément par lettre.

    Args:
        names: Suite à vérifier.
    """
    if isinstance(names, str):
        raise TypeError("expected a sequence of names, got a single string")
    for name in names:
        if not isinstance(name, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"expected every name to be a string, got {type(name).__name__}")


def _checkCount(values: Sequence[object], expected: int, what: str) -> None:
    """Lève `ValueError` si une liste n'a pas un élément par indicateur.

    Args:
        values: Liste à vérifier.
        expected: Nombre d'indicateurs.
        what: Nom des éléments, pour le message.
    """
    if len(values) != expected:
        raise ValueError(f"expected {expected} {what}, got {len(values)}")


def _checkShape(shape: QStateIndicatorBar.Shape) -> None:
    """Lève `TypeError` si `shape` n'est pas une `QStateIndicatorBar.Shape`.

    Args:
        shape: Objet à vérifier.
    """
    if not isinstance(shape, QStateIndicatorBar.Shape):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"expected a QStateIndicatorBar.Shape, got {type(shape).__name__}")


def _checkBool(value: bool) -> None:
    """Lève `TypeError` si `value` n'est pas un booléen.

    Args:
        value: Objet à vérifier.
    """
    if not isinstance(value, bool):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"expected a boolean, got {type(value).__name__}")


def _checkStateType(state: QStateSet.State) -> None:
    """Lève `TypeError` si `state` n'est pas un `QStateSet.State`.

    Args:
        state: Objet à vérifier.
    """
    if not isinstance(state, QStateSet.State):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"expected a QStateSet.State, got {type(state).__name__}")


def _checkStateSet(stateSet: QStateSet) -> None:
    """Lève `TypeError` si `stateSet` n'est pas un `QStateSet`.

    Args:
        stateSet: Objet à vérifier.
    """
    if not isinstance(stateSet, QStateSet):  # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"expected a QStateSet, got {type(stateSet).__name__}")


def _translated(text: str) -> str:
    """Renvoie la traduction d'un nom d'état des jeux courants.

    Args:
        text: Nom en anglais.

    Returns:
        Le nom traduit, ou `text` sans traduction installée.
    """
    return QCoreApplication.translate("QStateSet", text)


def _checkState(state: int, stateCount: int) -> None:
    """Lève `TypeError` si *state* n'est pas un entier, `ValueError` s'il ne désigne ni un état possible ni ``NoState``.

    Un entier de NumPy est accepté, comme tout objet qui se convertit en index (`operator.index`).

    Args:
        state: État à vérifier.
        stateCount: Nombre d'états possibles.
    """
    try:
        operator.index(state)
    except TypeError:
        raise TypeError(f"expected an integer state, got {type(state).__name__}") from None
    if not QStateIndicatorBar.NoState <= state < stateCount:
        raise ValueError(f"state {state} out of range (state count: {stateCount})")


def _blended(start: QColor, end: QColor, amount: float) -> QColor:
    """Renvoie le mélange linéaire de deux couleurs.

    Args:
        start: Couleur obtenue pour `amount` à 0.0.
        end: Couleur obtenue pour `amount` à 1.0.
        amount: Proportion de `end`.

    Returns:
        La couleur mélangée, avec l'alpha de `start`.
    """
    return QColor(
        round(start.red() + (end.red() - start.red()) * amount),
        round(start.green() + (end.green() - start.green()) * amount),
        round(start.blue() + (end.blue() - start.blue()) * amount),
        start.alpha(),
    )


def _outlineColor(color: QColor) -> QColor:
    """Renvoie la couleur du contour d'un repère coloré.

    Le sens du contraste suit la clarté perçue de la couleur (L* de CIE, de
    0 à 100), et non sa moyenne RVB : l'œil juge un bleu pur bien plus sombre
    qu'un vert pur de même intensité.

    Args:
        color: Couleur de remplissage du repère.

    Returns:
        Une teinte à demi grisée de `color`, assombrie, ou éclaircie si
        `color` est très sombre.
    """
    return _edgeColor(color, _outlineTarget(color), _OutlineContrast)


def _outlineTarget(color: QColor) -> QColor:
    """Renvoie la couleur vers laquelle tirer le contour d'un repère.

    Args:
        color: Couleur de remplissage du repère.

    Returns:
        Le blanc si `color` est très sombre, sinon le noir.
    """
    return QColor(Qt.GlobalColor.white if _lightness(color) < _OutlineLightnessThreshold else Qt.GlobalColor.black)


def _edgeColor(color: QColor, target: QColor, amount: float) -> QColor:
    """Renvoie une teinte de bord dérivée d'une couleur de remplissage.

    Args:
        color: Couleur de remplissage du repère.
        target: Couleur vers laquelle tirer, le blanc ou le noir.
        amount: Proportion de `target`.

    Returns:
        La couleur tirée vers `target`, puis à demi grisée.
    """
    shifted = _blended(color, target, amount)
    gray = qGray(shifted.rgb())
    return _blended(shifted, QColor(gray, gray, gray), 0.5)


def _shapePath(shape: QStateIndicatorBar.Shape, area: QRectF) -> QPainterPath:
    """Renvoie le tracé d'une forme de repère.

    Args:
        shape: Forme voulue.
        area: Carré dans lequel inscrire la forme.

    Returns:
        Le tracé fermé de la forme.
    """
    shapes = QStateIndicatorBar.Shape
    center = area.center()
    path = QPainterPath()
    if shape == shapes.Circular:
        path.addEllipse(area)
    elif shape == shapes.Rectangular:
        radius = area.width() * _CornerRadius
        path.addRoundedRect(area, radius, radius)
    else:
        if shape == shapes.Diamond:
            points = [
                QPointF(center.x(), area.top()), QPointF(area.right(), center.y()),
                QPointF(center.x(), area.bottom()), QPointF(area.left(), center.y()),
            ]
        elif shape == shapes.TriangleUp:
            points = [QPointF(center.x(), area.top()), area.bottomRight(), area.bottomLeft()]
        else:
            points = [area.topLeft(), area.topRight(), QPointF(center.x(), area.bottom())]
        path.addPolygon(QPolygonF(points))
        path.closeSubpath()
    return path


def _lightness(color: QColor) -> float:
    """Renvoie la clarté perçue d'une couleur.

    Args:
        color: Couleur sRGB.

    Returns:
        La clarté L* de CIE, de 0.0 (noir) à 100.0 (blanc).
    """
    def linear(channel: float) -> float:
        return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4

    luminance = (
        0.2126 * linear(color.redF()) + 0.7152 * linear(color.greenF()) + 0.0722 * linear(color.blueF())
    )
    return 116 * luminance ** (1 / 3) - 16 if luminance > 0.008856 else 903.3 * luminance


def _white(alpha: float) -> QColor:
    """Renvoie un blanc translucide.

    Args:
        alpha: Opacité, de 0 à 255.

    Returns:
        Le blanc d'opacité `alpha`.
    """
    return QColor(255, 255, 255, round(alpha))
