"""Choisir un intervalle de nombres avec un curseur à deux poignées.

`QRangeSlider` est un curseur semblable à `QSlider`, mais avec deux poignées. L'utilisateur y
choisit un intervalle d'entiers à l'intérieur de limites fixées. C'est la classe à connaître.
`QRealRangeSlider` fait de même avec des nombres réels, à un nombre de décimales donné.

`QAbstractRangeSlider` est leur base commune et porte toute leur interface : les limites,
l'intervalle choisi, les déplacements de tout l'intervalle, la souris, le clavier et le dessin.
Chaque classe dérivée n'y ajoute que le type de ses nombres et les signaux qui les portent.

Dépendances locales : `QAbstractRangeSlider` hérite de `QAbstractWidget`
(`q_abstract_widget`) ; l'arrondi des réels vient de `rounded_to_steps` (`core/real_steps`),
partagé avec les autres widgets réels ; les règles de l'intervalle viennent de `IntervalRules`
(`core/interval_rules`) et sa notation de `QIntervalFormat` (`core/q_interval_format`), toutes
deux partagées avec `QRangeSpinBox`.
"""

from __future__ import annotations

import copy
from abc import abstractmethod
from collections.abc import Callable
from enum import Enum
from typing import TYPE_CHECKING, ClassVar, Final, overload, override

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal, SignalInstance, Slot
from PySide6.QtGui import QHoverEvent, QKeyEvent, QMouseEvent, QPaintEvent, QWheelEvent
from PySide6.QtWidgets import QApplication, QSizePolicy, QSlider, QStyle, QStyleOptionSlider, QStylePainter, QWidget

from ..core.interval_rules import IntervalRules
from ..core.q_interval_format import QIntervalFormat
from ..core.real_steps import rounded_to_steps
from .q_abstract_widget import QAbstractWidget


class QAbstractRangeSlider[T: (int, float)](QAbstractWidget):
    """Base abstraite des curseurs à deux poignées, qui choisissent un intervalle de nombres.

    Un `QSlider` choisit une seule valeur. Pour choisir un intervalle, comme le domaine d'une
    fonction ou une bande de fréquences, il faudrait deux curseurs, et les garder dans l'ordre.
    `QAbstractRangeSlider` réunit les deux dans un seul curseur à deux poignées. La poignée
    inférieure fixe la borne inférieure, la poignée supérieure la borne supérieure, et la portion
    colorée de la rainure va de l'une à l'autre. Le style courant dessine le curseur avec les
    mesures d'un `QSlider` : il prend place dans une interface sans détonner.

    Cette base est générique : ``T`` est le type de ses nombres. Elle fait le dessin, gère la
    souris, le clavier et la molette, et applique toutes les règles. On ne l'instancie pas : on
    emploie `QRangeSlider` pour des entiers, ou `QRealRangeSlider` pour des réels.

    .. rubric:: Limites et intervalle choisi

    Le curseur manipule deux intervalles. Les limites, `minimum` et `maximum`, forment
    l'intervalle possible ; `setLimits` les fixe ensemble. L'intervalle choisi, de `lowerValue` à
    `upperValue`, est la donnée que le widget produit ; `range` le lit et `setRange` le fixe.
    L'ordre ``minimum <= lowerValue <= upperValue <= maximum`` est toujours vrai. Les poignées ne
    se croisent jamais : chacune garde son rôle.

    Attention au vocabulaire. Dans un `QSlider`, ``setRange`` fixe les limites. Ici, *range*
    désigne l'intervalle choisi, comme l'annonce le nom de la classe, et les limites se fixent
    par `setLimits`. Le tableau donne les correspondances.

    .. list-table::
       :header-rows: 1
       :widths: 40 60

       * - `QSlider`
         - Ici
       * - ``setRange(min, max)``
         - `setLimits`
       * - ``rangeChanged(min, max)``
         - ``limitsChanged(minimum, maximum)``
       * - ``value``, ``setValue``
         - `lowerValue`, `upperValue`, `range`, `setRange`
       * - ``valueChanged(value)``
         - ``lowerValueChanged(lower)``, ``upperValueChanged(upper)``, ``rangeChanged(lower, upper)``
       * - ``sliderPosition``
         - `lowerSliderPosition`, `upperSliderPosition`
       * - ``sliderMoved(position)``
         - ``sliderMoved(lower, upper)``
       * - orientation verticale par défaut
         - orientation horizontale par défaut

    .. rubric:: Ordre des signaux

    Les signaux qui portent des nombres sont déclarés, et décrits, par chaque classe dérivée.

    Une modification émet ses signaux dans un ordre fixe : ``limitsChanged`` d'abord, puis
    ``lowerValueChanged`` et ``upperValueChanged`` pour chaque borne qui a changé, puis
    ``rangeChanged`` une seule fois, même si les deux bornes ont changé. Une modification sans
    effet n'émet rien.

    .. rubric:: Rencontre des deux poignées

    Deux propriétés règlent la rencontre des poignées. Avec `overlapAllowed`, vrai par défaut,
    les deux bornes peuvent porter la même valeur ; sinon, un pas au moins les sépare. Avec
    `collisionMode`, une poignée qui rencontre l'autre s'arrête contre elle
    (`CollisionMode.Blocking`, le défaut) ou la pousse jusqu'à la limite
    (`CollisionMode.Pushing`). La poignée poussée ne revient pas d'elle-même. Ces deux règles
    valent pour la souris, le clavier, la molette, `setLowerValue` et `setUpperValue`.

    `setRange` fixe les deux bornes d'un coup, sans tenir compte du mode de collision. Il trie
    ses arguments et les ramène dans les limites. Si l'égalité est interdite et que les deux
    bornes se touchent, la borne supérieure monte d'un pas, ou la borne inférieure descend s'il
    n'y a plus de place. Quand les limites sont égales, les deux bornes prennent leur valeur,
    même si l'égalité est interdite : il n'existe pas d'autre choix.

    .. rubric:: Tout l'intervalle

    D'autres opérations agissent sur tout l'intervalle choisi. Leur vocabulaire est celui de
    `QRect`, qui distingue ce qui change la taille (``setLeft``) de ce qui la garde
    (``moveLeft``, ``moveCenter``). La taille d'un intervalle est sa longueur, comme en
    mathématiques et dans `QLineF` : ``width`` désigne déjà la largeur du widget en pixels.

    `length` lit la longueur et `center` le centre. Le centre est un `float` pour les deux
    classes dérivées, car il peut tomber entre deux pas : ``3.5`` pour ``[2, 5]``. `setLength`
    change la longueur à borne inférieure constante. `widenBy` écarte les deux bornes d'un
    nombre de pas simples à centre constant, ou les rapproche si ce nombre est négatif.
    `moveLowerValue`, `moveUpperValue` et `moveCenter` déplacent tout l'intervalle à longueur
    constante, et `shiftBy` le déplace d'un nombre de pas simples.

    Une opération ne modifie jamais ce qu'elle garde : c'est sa cible qui s'arrête aux limites.
    Déplacé, l'intervalle s'arrête contre une limite. Élargi, il s'arrête dès qu'une borne
    touche sa limite, pour garder son centre. `setLength` s'arrête quand la borne supérieure
    atteint le maximum. Seul le mode `CollisionMode.Pushing` fait exception, et c'est son rôle :
    une borne pousse l'autre. Ces règles sont communes à toute la famille des widgets à
    intervalle, dont `QRangeSpinBox`.

    .. rubric:: Pas

    Un pas est la plus petite distance entre deux valeurs, que donne `resolution` : ``1`` pour
    des entiers, ``0.01`` pour des réels à deux décimales. `stepCount` compte les pas entre les
    deux limites. Le pas simple, `singleStep`, sert aux
    flèches et à la molette. Le pas de page, `pageStep`, sert aux touches de page et aux clics
    dans la rainure. Tous deux valent un pas au moins, et un pas demandé négatif est pris en
    valeur absolue.

    .. rubric:: Souris

    Glisser une poignée la déplace. Glisser le segment entre les deux poignées déplace tout
    l'intervalle, sans changer sa longueur, jusqu'à une limite. Selon le style, un pointeur qui
    s'éloigne trop du curseur pendant le glissement ramène la poignée à sa position de départ,
    comme dans `QSlider`.

    Un clic dans la rainure, hors du segment, agit sur la poignée la plus proche. Selon le style
    et le bouton, la poignée saute au point cliqué, puis se glisse, ou avance d'un pas de page
    vers lui. Comme dans `QSlider`, le pas de page demande un clic dans la rainure elle-même : à
    côté d'elle, dans l'épaisseur du widget, le clic est sans effet. Le saut, lui, ne regarde que
    la position le long du curseur. Dans ce second cas, un bouton maintenu répète le pas, comme dans `QSlider` : une
    demi-seconde après le clic, puis toutes les 50 ms. Si le style le demande, comme Fusion et
    les styles Windows et macOS, la répétition s'arrête sous le pointeur : quand le pas suivant
    mènerait la poignée à moins de deux pas de page du point cliqué, elle s'y pose et ne bouge
    plus. Sinon, la répétition se poursuit tant que le bouton reste enfoncé. Le relâchement
    l'arrête toujours. Quand les limites sont égales, le curseur ignore la
    souris et la molette.

    Désactiver le curseur pendant un glissement le relâche, comme `QSlider` : les positions des
    poignées sont retenues, puis ``sliderReleased`` est émis.

    .. rubric:: Clavier et molette

    Le widget n'a qu'un arrêt de tabulation. Une poignée est donc courante, `currentHandle` :
    celle que la souris a saisie ou fait avancer en dernier, ou `Handle.Both` après un
    glissement du segment. La touche Espace passe à la suivante, dans l'ordre inférieure,
    supérieure, les deux. Les flèches déplacent la poignée courante d'un pas simple. Page
    précédente et Page suivante la déplacent d'un pas de page. Début et Fin la mènent aux
    limites. Avec `Handle.Both`, ces touches déplacent tout l'intervalle. Avec Maj, elles
    écartent ou rapprochent les deux bornes autour du centre, comme `widenBy` et comme Maj et une
    flèche dans `QRangeSpinBox`.

    La molette agit sur ce qui est sous le pointeur : une poignée, ou le segment, donc tout
    l'intervalle. Ailleurs, elle agit sur la poignée courante. Un cran avance de
    `QApplication.wheelScrollLines` pas simples, sans dépasser un pas de page. Avec Ctrl ou
    Maj, un cran avance d'un pas de page, comme dans `QSlider`. `invertedControls` inverse le
    sens du clavier et de la molette.

    .. rubric:: Suivi

    Avec le suivi, `hasTracking`, vrai par défaut, les valeurs changent pendant le glissement.
    Sans suivi, seules les positions des poignées changent, `lowerSliderPosition` et
    `upperSliderPosition`, et `sliderMoved` les annonce. Les valeurs sont retenues au
    relâchement. Le clavier, la molette et les mutateurs changent les valeurs aussitôt, avec ou
    sans suivi.

    .. rubric:: Apparence

    Le style courant dessine tout avec les mesures de `QSlider` : rainure, poignées, graduations
    et taille recommandée. `tickPosition`, `tickInterval`, `invertedAppearance` et
    `invertedControls` ont le même sens que dans `QSlider`. Tant que l'on n'a pas fixé soi-même
    la politique de taille, changer l'orientation la transpose, comme le fait `QSlider`. Une
    feuille de style ``QSlider::handle`` ne s'applique pas : le widget n'est pas un `QSlider`.

    Deux poignées qui se recouvrent restent à leur position exacte, mais chacune n'est dessinée
    qu'en partie. La borne inférieure garde le côté des petites valeurs, la borne supérieure
    l'autre. Entre les deux, un petit dégagement laisse voir la rainure, colorée comme
    l'intervalle choisi, même quand les deux bornes sont égales. On saisit chaque poignée par sa
    partie visible. Dès que les poignées se séparent, elles se dessinent entières.

    .. rubric:: Texte

    Le curseur n'affiche pas de texte, mais il sait écrire son intervalle choisi, comme
    `QProgressBar` écrit sa valeur. `text` rend par exemple ``[-2.50, 3.75]``, pour un label ou
    une infobulle. La notation vient de `intervalFormat`, un `QIntervalFormat` que partagent
    tous les widgets à intervalle. Les nombres suivent la langue du widget, `QWidget.locale`.
    `textFromRange` écrit un intervalle quelconque de la même façon.

    .. rubric:: Limites techniques

    Le style compte les positions avec un ``int`` C++ de 32 bits. Comptées en pas, les limites
    doivent donc tenir entre ``-(2**31 - 1)`` et ``2**31 - 1``, et leur différence aussi.
    Au-delà, `ValueError` est levée et le widget reste inchangé.

    .. rubric:: Classes dérivées

    Une classe dérivée fournit la conversion entre ses nombres et un nombre entier de pas,
    `_toBase` et `_fromBase`, et l'écriture d'un nombre, `textFromValue`. Pour des réels, elle
    donne aussi le nombre de décimales d'un pas, `_stepDecimals`. Elle déclare enfin les cinq
    signaux qui portent ses nombres. Tant qu'un de ces membres manque, instancier la classe lève
    `TypeError`, qui le nomme. `_rebase` change la conversion en gardant les limites et
    l'intervalle choisi, comme le fait `QRealRangeSlider.setDecimals`.

    See Also:
        `QSlider`, `QRangeSlider`, `QRealRangeSlider`, `QRangeSpinBox`, `QIntervalFormat`.
    """

    class Handle(Enum):
        """Une poignée du curseur, ou les deux ensemble. Voir `currentHandle` et `pressedHandle`."""

        NoHandle = 0
        """Aucune poignée."""
        Lower = 1
        """La poignée de la borne inférieure."""
        Upper = 2
        """La poignée de la borne supérieure."""
        Both = 3
        """Les deux poignées ensemble : le segment qui les relie, donc tout l'intervalle."""

    class CollisionMode(Enum):
        """Ce que fait une poignée qui rencontre l'autre. Voir `collisionMode`."""

        Blocking = 0
        """Elle s'arrête contre l'autre."""
        Pushing = 1
        """Elle pousse l'autre jusqu'à la limite. La poignée poussée ne revient pas d'elle-même."""

    sliderPressed = Signal(Handle, arguments=["handle"])
    """Émis quand l'utilisateur saisit une poignée ou le segment à la souris.

    Args:
        handle: La poignée saisie, ou `Handle.Both` pour le segment.
    """
    sliderReleased = Signal(Handle, arguments=["handle"])
    """Émis quand l'utilisateur relâche la souris, après les signaux des bornes.

    Il l'est aussi quand le curseur est désactivé pendant un glissement.

    Args:
        handle: La poignée relâchée, ou `Handle.Both` pour le segment.
    """

    # Abstract members: the typed signals, which a generic base cannot declare (`Signal(T)` does
    # not exist). At run time, an abstract property is the standard way to require an attribute
    # from a subclass, which replaces it with its `Signal` (these bodies never run). A type
    # checker rejects a `Signal` replacing a property, so it is shown the class attribute instead.
    # That declaration carries the docstring of the signal, for the hover and the site.
    if TYPE_CHECKING:
        lowerValueChanged: ClassVar[Signal]
        """Émis quand la borne inférieure de l'intervalle choisi change.

        Args:
            lower: La nouvelle borne inférieure.
        """
        upperValueChanged: ClassVar[Signal]
        """Émis quand la borne supérieure de l'intervalle choisi change.

        Args:
            upper: La nouvelle borne supérieure.
        """
        rangeChanged: ClassVar[Signal]
        """Émis une seule fois quand l'intervalle choisi change, après les signaux des bornes.

        Args:
            lower: La nouvelle borne inférieure.
            upper: La nouvelle borne supérieure.
        """
        limitsChanged: ClassVar[Signal]
        """Émis quand les limites changent, avant les signaux des bornes.

        Args:
            minimum: La nouvelle limite inférieure.
            maximum: La nouvelle limite supérieure.
        """
        sliderMoved: ClassVar[Signal]
        """Émis quand l'utilisateur déplace une poignée ou le segment à la souris, avec ou sans suivi.

        Args:
            lower: La nouvelle position de la poignée inférieure.
            upper: La nouvelle position de la poignée supérieure.
        """
    else:
        @property
        @abstractmethod
        def lowerValueChanged(self) -> SignalInstance:
            """Signal(T), déclaré par chaque classe concrète."""

        @property
        @abstractmethod
        def upperValueChanged(self) -> SignalInstance:
            """Signal(T), déclaré par chaque classe concrète."""

        @property
        @abstractmethod
        def rangeChanged(self) -> SignalInstance:
            """Signal(T, T), déclaré par chaque classe concrète."""

        @property
        @abstractmethod
        def limitsChanged(self) -> SignalInstance:
            """Signal(T, T), déclaré par chaque classe concrète."""

        @property
        @abstractmethod
        def sliderMoved(self) -> SignalInstance:
            """Signal(T, T), déclaré par chaque classe concrète."""

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit un curseur dont l'intervalle choisi couvre toutes les limites.

        Comme `QSlider`, le constructeur a deux formes : ``QRangeSlider(parent)`` et
        ``QRangeSlider(orientation, parent)``. Un premier argument qui est un widget, ou ``None``,
        est le parent. Sans orientation, le curseur est horizontal, alors que `QSlider` est
        vertical.

        Args:
            orientation: L'orientation du curseur.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if orientation is None or isinstance(orientation, QWidget):  # the parent alone, as QSlider(parent)
            if parent is not None:
                raise TypeError(f"{type(self).__name__}(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        super().__init__(parent)
        self.__minimum: int = 0                      # everything below is counted in steps
        self.__maximum: int = self._DefaultStepCount
        self.__lower: int = self.__minimum
        self.__upper: int = self.__maximum
        self.__lowerPosition: int = self.__lower
        self.__upperPosition: int = self.__upper
        self.__requestedSingleStep: T | None = None   # what was asked; None: one step
        self.__requestedPageStep: T | None = None     # None: ten steps
        self.__requestedTickInterval: T | None = None  # None: automatic
        self.__tickPosition: QSlider.TickPosition = QSlider.TickPosition.NoTicks
        self.__orientation: Qt.Orientation = orientation
        self.__tracking: bool = True
        self.__invertedAppearance: bool = False
        self.__invertedControls: bool = False
        self.__overlapAllowed: bool = True
        self.__collisionMode: QAbstractRangeSlider.CollisionMode = QAbstractRangeSlider.CollisionMode.Blocking
        self.__format: QIntervalFormat = QIntervalFormat()

        Handle = QAbstractRangeSlider.Handle
        self.__currentHandle: QAbstractRangeSlider.Handle = Handle.Lower
        self.__pressedHandle: QAbstractRangeSlider.Handle = Handle.NoHandle
        self.__hoverHandle: QAbstractRangeSlider.Handle = Handle.NoHandle
        self.__clickOffset: int = 0                   # pixels from the handle's leading edge to the press
        self.__pressPositions: tuple[int, int] = (self.__lower, self.__upper)
        self.__pressValue: int = 0                    # value under the press, for a drag of the segment
        self.__wheelRemainder: int = 0
        self.__pagedHandle: QAbstractRangeSlider.Handle = Handle.NoHandle   # moved by a held press in the groove
        self.__pagingForward: bool = True
        self.__pagingTarget: int = 0                  # value under that press
        self.__pagingTimer: QTimer = QTimer(self)
        self.__pagingTimer.timeout.connect(self.__repeatPageStep)

        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed, QSizePolicy.ControlType.Slider)
        if orientation == Qt.Orientation.Vertical:
            policy.transpose()
        self.setSizePolicy(policy)
        self.setAttribute(Qt.WidgetAttribute.WA_WState_OwnSizePolicy, False)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)    # styles only set it on a real QSlider
        self.setFocusPolicy(Qt.FocusPolicy(self.style().styleHint(QStyle.StyleHint.SH_Button_FocusPolicy)))

    # ================================================================== limits

    def minimum(self) -> T:
        """La limite inférieure de l'intervalle possible.

        Par défaut : ``0``.
        """
        return self._fromBase(self.__minimum)

    # Slots typed `object`: the slot is shared by the int and the float subclasses.
    @Slot(object)
    def setMinimum(self, minimum: T) -> None:
        """Fixe la limite inférieure, et monte la limite supérieure si elle passe dessous.

        Comme `QSlider.setMinimum`. Voir `setLimits`.

        Args:
            minimum: La nouvelle limite inférieure.

        Raises:
            TypeError: Si *minimum* n'est pas un nombre du type attendu.
            ValueError: Si *minimum* n'est pas fini, ou si les limites comptent trop de pas.
        """
        self.setLimits(minimum, max(self.maximum(), minimum))

    def maximum(self) -> T:
        """La limite supérieure de l'intervalle possible.

        Par défaut : ``99`` pour `QRangeSlider`, ``1.0`` pour `QRealRangeSlider`.
        """
        return self._fromBase(self.__maximum)

    @Slot(object)
    def setMaximum(self, maximum: T) -> None:
        """Fixe la limite supérieure, et descend la limite inférieure si elle passe dessus.

        Comme `QSlider.setMaximum`. Voir `setLimits`.

        Args:
            maximum: La nouvelle limite supérieure.

        Raises:
            TypeError: Si *maximum* n'est pas un nombre du type attendu.
            ValueError: Si *maximum* n'est pas fini, ou si les limites comptent trop de pas.
        """
        self.setLimits(min(self.minimum(), maximum), maximum)

    def limits(self) -> tuple[T, T]:
        """L'intervalle possible, ``(minimum, maximum)``.

        Par défaut : ``(0, 99)`` pour `QRangeSlider`, ``(0.0, 1.0)`` pour `QRealRangeSlider`.
        """
        return self.minimum(), self.maximum()

    @Slot(object, object)
    def setLimits(self, minimum: T, maximum: T) -> None:
        """Fixe l'intervalle possible.

        Un *maximum* inférieur au *minimum* devient le *minimum*. L'intervalle choisi est ramené
        dans les nouvelles limites. ``limitsChanged`` est émis, puis les signaux des bornes,
        pour ce qui change.

        Args:
            minimum: La nouvelle limite inférieure.
            maximum: La nouvelle limite supérieure.

        Raises:
            TypeError: Si une limite n'est pas un nombre du type attendu.
            ValueError: Si une limite n'est pas finie, ou si les limites comptent trop de pas
                (voir « Limites techniques »). Le widget reste alors inchangé.
        """
        lo = self._toBase(minimum)
        hi = max(lo, self._toBase(maximum))
        self.__checkLimits(lo, hi)

        def change() -> None:
            self.__minimum, self.__maximum = lo, hi
            self.__setBoth(*self.__resolved(QAbstractRangeSlider.Handle.Both, self.__lower, self.__upper))

        self._applyAndReport(change)

    # =================================================================== range

    def lowerValue(self) -> T:
        """La borne inférieure de l'intervalle choisi.

        C'est la valeur retenue. Sans suivi, elle reste en arrière de la poignée pendant un
        glissement : voir `lowerSliderPosition`.

        Par défaut : la limite inférieure, ``0``.
        """
        return self._fromBase(self.__lower)

    @Slot(object)
    def setLowerValue(self, lower: T) -> None:
        """Fixe la borne inférieure, ramenée dans les limites.

        Si elle rencontre la borne supérieure, le mode de collision décide : avec
        `CollisionMode.Blocking`, elle s'arrête contre elle ; avec `CollisionMode.Pushing`, elle
        la pousse.

        Args:
            lower: La nouvelle borne inférieure.

        Raises:
            TypeError: Si *lower* n'est pas un nombre du type attendu.
            ValueError: Si *lower* n'est pas fini.
        """
        self.__moveTo(QAbstractRangeSlider.Handle.Lower, self._toBase(lower))

    def upperValue(self) -> T:
        """La borne supérieure de l'intervalle choisi.

        C'est la valeur retenue. Sans suivi, elle reste en arrière de la poignée pendant un
        glissement : voir `upperSliderPosition`.

        Par défaut : la limite supérieure, ``99`` pour `QRangeSlider` et ``1.0`` pour
        `QRealRangeSlider`.
        """
        return self._fromBase(self.__upper)

    @Slot(object)
    def setUpperValue(self, upper: T) -> None:
        """Fixe la borne supérieure, ramenée dans les limites.

        Si elle rencontre la borne inférieure, le mode de collision décide : avec
        `CollisionMode.Blocking`, elle s'arrête contre elle ; avec `CollisionMode.Pushing`, elle
        la pousse.

        Args:
            upper: La nouvelle borne supérieure.

        Raises:
            TypeError: Si *upper* n'est pas un nombre du type attendu.
            ValueError: Si *upper* n'est pas fini.
        """
        self.__moveTo(QAbstractRangeSlider.Handle.Upper, self._toBase(upper))

    def range(self) -> tuple[T, T]:
        """L'intervalle choisi, ``(lowerValue, upperValue)``.

        Par défaut : toutes les limites, ``(0, 99)`` pour `QRangeSlider` et ``(0.0, 1.0)``
        pour `QRealRangeSlider`.
        """
        return self.lowerValue(), self.upperValue()

    @Slot(object, object)
    def setRange(self, lower: T, upper: T) -> None:
        """Fixe les deux bornes de l'intervalle choisi d'un seul coup.

        Les deux valeurs sont triées, puis ramenées dans les limites. Le mode de collision ne
        joue pas ici. ``rangeChanged`` n'est émis qu'une fois, même si les deux bornes changent.

        Args:
            lower: Une borne.
            upper: L'autre borne.

        Raises:
            TypeError: Si une borne n'est pas un nombre du type attendu.
            ValueError: Si une borne n'est pas finie.
        """
        lo, up = self.__resolved(QAbstractRangeSlider.Handle.Both, self._toBase(lower), self._toBase(upper))
        self._applyAndReport(lambda: self.__setBoth(lo, up))

    # ========================================================== whole interval

    def length(self) -> T:
        """La longueur de l'intervalle choisi, ``upperValue() - lowerValue()``.

        Elle est calculée en pas, donc sans erreur d'arrondi, même pour des réels.

        Par défaut : toute la longueur des limites, ``99`` pour `QRangeSlider` et ``1.0`` pour
        `QRealRangeSlider`.
        """
        return self._fromBase(self.__upper - self.__lower)

    @Slot(object)
    def setLength(self, length: T) -> None:
        """Fixe la longueur de l'intervalle choisi, à borne inférieure constante.

        Comme `QLineF.setLength`. La longueur s'arrête à ``maximum() - lowerValue()``. Elle ne
        descend pas sous ``0``, ni sous un pas si l'égalité des bornes est interdite.

        Args:
            length: La nouvelle longueur.

        Raises:
            TypeError: Si *length* n'est pas un nombre du type attendu.
            ValueError: Si *length* n'est pas fini.
        """
        self.__applyBounds(self.__rules().with_length(self.__lower, self.__upper, self._toBase(length)))

    @Slot(int)
    def widenBy(self, steps: int) -> None:
        """Écarte chaque borne de *steps* pas simples, à centre constant.

        Un nombre négatif rapproche les bornes. En s'écartant, les deux bornes s'arrêtent dès que
        l'une touche sa limite. En se rapprochant, elles s'arrêtent à la plus petite longueur
        permise qui garde le centre.

        Args:
            steps: Le nombre de pas simples dont chaque borne s'écarte.
        """
        self.__applyBounds(self.__rules().widened(self.__lower, self.__upper, steps * self.__baseSingleStep()))

    def center(self) -> float:
        """Calcule le centre de l'intervalle choisi.

        Le centre est un `float`, même pour des entiers, car il peut tomber entre deux pas :
        ``3.5`` pour ``[2, 5]``.
        """
        return (self.__lower + self.__upper) / 2 / 10 ** self._stepDecimals()

    @Slot(float)
    def moveCenter(self, center: float) -> None:
        """Déplace tout l'intervalle, à longueur constante, pour que son centre soit au plus près de *center*.

        Comme `QRect.moveCenter`. La borne inférieure qui en découle est arrondie au pas, les
        égalités en s'éloignant de zéro. L'intervalle s'arrête contre une limite.

        Args:
            center: Le centre visé.

        Raises:
            TypeError: Si *center* n'est pas un nombre.
            ValueError: Si *center* n'est pas fini.
        """
        self.__applyBounds(self.__rules().centered_on(self.__lower, self.__upper, center, self._stepDecimals()))

    @Slot(object)
    def moveLowerValue(self, lower: T) -> None:
        """Déplace tout l'intervalle, à longueur constante, pour que sa borne inférieure soit *lower*.

        Comme `QRect.moveLeft`. L'intervalle s'arrête contre une limite.

        Args:
            lower: La borne inférieure visée.

        Raises:
            TypeError: Si *lower* n'est pas un nombre du type attendu.
            ValueError: Si *lower* n'est pas fini.
        """
        self.__applyBounds(self.__rules().moved_to(self.__lower, self.__upper, self._toBase(lower)))

    @Slot(object)
    def moveUpperValue(self, upper: T) -> None:
        """Déplace tout l'intervalle, à longueur constante, pour que sa borne supérieure soit *upper*.

        Comme `QRect.moveRight`. L'intervalle s'arrête contre une limite.

        Args:
            upper: La borne supérieure visée.

        Raises:
            TypeError: Si *upper* n'est pas un nombre du type attendu.
            ValueError: Si *upper* n'est pas fini.
        """
        target = self._toBase(upper) - (self.__upper - self.__lower)
        self.__applyBounds(self.__rules().moved_to(self.__lower, self.__upper, target))

    @Slot(int)
    def shiftBy(self, steps: int) -> None:
        """Déplace tout l'intervalle de *steps* pas simples, à longueur constante.

        Un nombre négatif le déplace vers le minimum. L'intervalle s'arrête contre une limite.

        Args:
            steps: Le nombre de pas simples du déplacement.
        """
        self.__applyBounds(self.__rules().shifted(self.__lower, self.__upper, steps * self.__baseSingleStep()))

    # ================================================================= sliding

    def lowerSliderPosition(self) -> T:
        """La position de la poignée inférieure.

        Avec le suivi, elle vaut toujours `lowerValue`. Sans suivi, elle la devance pendant un
        glissement, jusqu'au relâchement.
        """
        return self._fromBase(self.__lowerPosition)

    def upperSliderPosition(self) -> T:
        """La position de la poignée supérieure.

        Avec le suivi, elle vaut toujours `upperValue`. Sans suivi, elle la devance pendant un
        glissement, jusqu'au relâchement.
        """
        return self._fromBase(self.__upperPosition)

    def isSliderDown(self) -> bool:
        """Vrai si l'utilisateur tient une poignée ou le segment à la souris."""
        return self.__pressedHandle != QAbstractRangeSlider.Handle.NoHandle

    def pressedHandle(self) -> Handle:
        """La poignée que l'utilisateur tient à la souris.

        `Handle.Both` désigne le segment, et `Handle.NoHandle` signifie que rien n'est tenu.
        """
        return self.__pressedHandle

    def hasTracking(self) -> bool:
        """Vrai si les valeurs suivent les poignées pendant un glissement.

        Sans suivi, seules les positions changent, et les valeurs sont retenues au relâchement.

        Par défaut : ``True``.
        """
        return self.__tracking

    @Slot(bool)
    def setTracking(self, enable: bool) -> None:
        self.__tracking = enable

    def currentHandle(self) -> Handle:
        """La poignée que le clavier déplace : `Handle.Lower`, `Handle.Upper` ou `Handle.Both`.

        La souris la change aussi : voir « Clavier et molette ».

        Par défaut : `Handle.Lower`.
        """
        return self.__currentHandle

    @Slot(Handle)
    def setCurrentHandle(self, handle: Handle) -> None:
        """Choisit la poignée que le clavier déplace.

        Args:
            handle: La poignée, ou `Handle.Both` pour tout l'intervalle.

        Raises:
            ValueError: Si *handle* vaut `Handle.NoHandle`.
        """
        if handle == QAbstractRangeSlider.Handle.NoHandle:
            raise ValueError("The current handle must be Lower, Upper or Both.")
        self.__currentHandle = handle
        self.update()

    # =================================================================== steps

    def resolution(self) -> T:
        """La taille d'un pas, la plus petite distance entre deux valeurs.

        Elle vaut ``1`` pour des entiers, et ``10**-decimals`` pour des réels : ``0.01`` avec
        deux décimales.
        """
        return self._fromBase(1)

    def stepCount(self) -> int:
        """Compte les pas de `resolution` entre les deux limites, ``0`` si elles sont égales.

        Aux limites par défaut : ``99`` pour `QRangeSlider` et ``100`` pour `QRealRangeSlider`.
        """
        return self.__maximum - self.__minimum

    def singleStep(self) -> T:
        """Le pas simple, dont avancent les flèches et la molette.

        C'est le pas effectif : un pas au moins, arrondi au pas.

        Par défaut : un pas, ``1`` pour `QRangeSlider` et ``0.01`` pour `QRealRangeSlider`.
        """
        return self._fromBase(self.__baseSingleStep())

    @Slot(object)
    def setSingleStep(self, step: T) -> None:
        """Fixe le pas simple. Un pas négatif est pris en valeur absolue.

        Args:
            step: Le nouveau pas simple.

        Raises:
            TypeError: Si *step* n'est pas un nombre du type attendu.
            ValueError: Si *step* n'est pas fini.
        """
        self._toBase(step)
        self.__requestedSingleStep = step

    def pageStep(self) -> T:
        """Le pas de page, dont avancent les touches de page et un clic dans la rainure.

        C'est le pas effectif : un pas au moins, arrondi au pas.

        Par défaut : dix pas, ``10`` pour `QRangeSlider` et ``0.1`` pour `QRealRangeSlider`.
        """
        return self._fromBase(self.__basePageStep())

    @Slot(object)
    def setPageStep(self, step: T) -> None:
        """Fixe le pas de page. Un pas négatif est pris en valeur absolue.

        Args:
            step: Le nouveau pas de page.

        Raises:
            TypeError: Si *step* n'est pas un nombre du type attendu.
            ValueError: Si *step* n'est pas fini.
        """
        self._toBase(step)
        self.__requestedPageStep = step

    # ============================================================== appearance

    def orientation(self) -> Qt.Orientation:
        """L'orientation du curseur.

        Par défaut : celle que reçoit le constructeur, `Qt.Orientation.Horizontal` sinon.
        """
        return self.__orientation

    @Slot(Qt.Orientation)
    def setOrientation(self, orientation: Qt.Orientation) -> None:
        """Fixe l'orientation du curseur.

        Comme `QSlider.setOrientation`, elle transpose aussi la politique de taille, sauf si on
        l'a fixée soi-même par `QWidget.setSizePolicy`.

        Args:
            orientation: La nouvelle orientation.
        """
        if orientation == self.__orientation:
            return
        self.__orientation = orientation
        if not self.testAttribute(Qt.WidgetAttribute.WA_WState_OwnSizePolicy):
            self.setSizePolicy(self.sizePolicy().transposed())
            self.setAttribute(Qt.WidgetAttribute.WA_WState_OwnSizePolicy, False)
        self.update()
        self.updateGeometry()

    def tickPosition(self) -> QSlider.TickPosition:
        """La position des graduations, comme dans `QSlider`.

        Par défaut : `QSlider.TickPosition.NoTicks`, aucune graduation.
        """
        return self.__tickPosition

    @Slot(QSlider.TickPosition)
    def setTickPosition(self, position: QSlider.TickPosition) -> None:
        self.__tickPosition = position
        self.update()
        self.updateGeometry()

    def tickInterval(self) -> T:
        """L'écart entre deux graduations, dans l'unité des valeurs.

        ``0`` laisse le style choisir l'écart. Sinon, l'écart rendu est celui qui s'applique : en
        valeur absolue, et plafonné à ce que Qt peut compter, :math:`2^{31} - 1` pas.

        Par défaut : ``0``.
        """
        return self._fromBase(self.__baseTickInterval())

    @Slot(object)
    def setTickInterval(self, interval: T) -> None:
        """Fixe l'écart entre deux graduations. ``0`` laisse le style choisir.

        Un écart négatif est pris en valeur absolue. Un écart de plus de :math:`2^{31} - 1` pas y
        est ramené, sans erreur : `tickInterval` rend l'écart appliqué.

        Args:
            interval: Le nouvel écart.

        Raises:
            TypeError: Si *interval* n'est pas un nombre du type attendu.
            ValueError: Si *interval* n'est pas fini.
        """
        self._toBase(interval)
        self.__requestedTickInterval = interval
        self.update()

    def invertedAppearance(self) -> bool:
        """Vrai si le dessin est inversé : le minimum à droite, ou en haut.

        Par défaut : ``False``.
        """
        return self.__invertedAppearance

    @Slot(bool)
    def setInvertedAppearance(self, inverted: bool) -> None:
        self.__invertedAppearance = inverted
        self.update()

    def invertedControls(self) -> bool:
        """Vrai si le sens du clavier et de la molette est inversé.

        Par défaut : ``False``.
        """
        return self.__invertedControls

    @Slot(bool)
    def setInvertedControls(self, inverted: bool) -> None:
        self.__invertedControls = inverted

    # =============================================================== collision

    def overlapAllowed(self) -> bool:
        """Vrai si les deux bornes peuvent porter la même valeur.

        Sinon, un pas au moins les sépare, sauf quand les limites sont égales.

        Par défaut : ``True``.
        """
        return self.__overlapAllowed

    @Slot(bool)
    def setOverlapAllowed(self, allowed: bool) -> None:
        """Permet ou interdit l'égalité des deux bornes.

        Si l'égalité devient interdite alors que les bornes se touchent, la borne supérieure
        monte d'un pas, ou la borne inférieure descend s'il n'y a plus de place.

        Args:
            allowed: ``True`` pour permettre l'égalité.
        """
        def change() -> None:
            self.__overlapAllowed = allowed
            self.__setBoth(*self.__resolved(QAbstractRangeSlider.Handle.Both, self.__lower, self.__upper))

        self._applyAndReport(change)

    def collisionMode(self) -> CollisionMode:
        """Ce que fait une poignée qui rencontre l'autre : s'arrêter ou la pousser.

        Par défaut : `CollisionMode.Blocking`.
        """
        return self.__collisionMode

    @Slot(CollisionMode)
    def setCollisionMode(self, mode: CollisionMode) -> None:
        self.__collisionMode = mode

    # ==================================================================== text

    def text(self) -> str:
        """Écrit l'intervalle choisi dans la notation et la langue du widget, comme ``[-2.50, 3.75]``."""
        return self.textFromRange(self.lowerValue(), self.upperValue())

    def textFromRange(self, lower: T, upper: T) -> str:
        """Écrit l'intervalle de *lower* à *upper* dans la notation et la langue du widget."""
        return self.__format.toString(self.textFromValue(lower), self.textFromValue(upper), self.locale())

    @abstractmethod
    def textFromValue(self, value: T) -> str:
        """Écrit le nombre *value* dans la langue du widget. Chaque classe dérivée la fournit."""

    def intervalFormat(self) -> QIntervalFormat:
        """La notation de l'intervalle : ses délimiteurs et son séparateur.

        C'est une copie : la modifier ne change pas le widget. Pour changer la notation, on
        redonne la copie modifiée à `setIntervalFormat`.

        Par défaut : un `QIntervalFormat` construit sans argument, qui écrit ``[a, b]``, ou
        ``[a; b]`` dans une langue où la virgule est la marque décimale.
        """
        return copy.copy(self.__format)

    @Slot(QIntervalFormat)
    def setIntervalFormat(self, intervalFormat: QIntervalFormat) -> None:
        """Fixe la notation de l'intervalle. Le widget en garde une copie.

        Si la langue change ensuite et rend le séparateur ambigu, le séparateur automatique le
        remplace : voir `QIntervalFormat.separatorFor`.

        Args:
            intervalFormat: La nouvelle notation.

        Raises:
            ValueError: Si le séparateur contient la marque décimale de la langue du widget.
        """
        if not intervalFormat.isValidFor(self.locale()):
            raise ValueError(f"The separator {intervalFormat.separator()!r} contains the decimal point of "
                             f"the locale {self.locale().name()}.")
        self.__format = copy.copy(intervalFormat)

    # ==================================================================== size

    @override
    def sizeHint(self) -> QSize:
        """La taille recommandée, calculée comme celle de `QSlider`, graduations comprises."""
        self.ensurePolished()
        option = self._styleOption(self.__lowerPosition)
        thickness = self.style().pixelMetric(QStyle.PixelMetric.PM_SliderThickness, option, self)
        if self.__tickPosition.value & QSlider.TickPosition.TicksAbove.value:
            thickness += self._TickSpace
        if self.__tickPosition.value & QSlider.TickPosition.TicksBelow.value:
            thickness += self._TickSpace
        size = QSize(self._HintLength, thickness)
        if self.__orientation == Qt.Orientation.Vertical:
            size.transpose()
        return self.style().sizeFromContents(QStyle.ContentsType.CT_Slider, option, size, self)

    @override
    def minimumSizeHint(self) -> QSize:
        """La taille minimale recommandée : la place de deux poignées dans le sens du curseur."""
        size = self.sizeHint()
        option = self._styleOption(self.__lowerPosition)
        length = 2 * self.style().pixelMetric(QStyle.PixelMetric.PM_SliderLength, option, self)
        if self.__orientation == Qt.Orientation.Horizontal:
            size.setWidth(length)
        else:
            size.setHeight(length)
        return size

    # ================================================================== events

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        Handle = QAbstractRangeSlider.Handle
        Control, Sub = QStyle.ComplexControl.CC_Slider, QStyle.SubControl
        painter = QStylePainter(self)

        # The style fills a groove from the minimum end up to the handle. Three clipped passes
        # put that fill between the two handles instead. Each outer zone uses a groove whose
        # empty fill starts at the opposite end, so that no stub of it shows.
        a, b = sorted((self.__pick(self.__handleRect(self.__lowerPosition).center()),
                       self.__pick(self.__handleRect(self.__upperPosition).center())))
        spans = self.__visibleSpans()
        if self.__handlesOverlap():
            # The clearance between two overlapping handles is part of the chosen range: it is
            # filled too, even when the two centers meet.
            a, b = min(a, spans[0][2]), max(b, spans[1][1])
        end = self.width() if self.__orientation == Qt.Orientation.Horizontal else self.height()
        for start, stop, position, upsideDown in ((0, a, self.__minimum, True), (b, end, self.__minimum, False),
                                                  (a, b, self.__maximum, False)):
            if stop <= start:
                continue
            option = self._styleOption(position)
            option.upsideDown = upsideDown
            option.subControls = Sub.SC_SliderGroove
            option.state &= ~QStyle.StateFlag.State_HasFocus
            painter.save()
            painter.setClipRect(self.__alongRect(start, stop))
            painter.drawComplexControl(Control, option)
            painter.restore()

        if self.__tickPosition != QSlider.TickPosition.NoTicks:
            option = self._styleOption(self.__minimum)
            option.subControls = Sub.SC_SliderTickmarks
            painter.drawComplexControl(Control, option)

        active = self.__pressedHandle if self.isSliderDown() else self.__hoverHandle
        # Each handle is clipped to its visible span: two handles that overlap show a part each.
        for handle, start, stop in spans:
            option = self._styleOption(self.__lowerPosition if handle == Handle.Lower else self.__upperPosition)
            option.subControls = Sub.SC_SliderHandle
            if active in (handle, Handle.Both):
                option.activeSubControls = Sub.SC_SliderHandle
                if self.isSliderDown():
                    option.state |= QStyle.StateFlag.State_Sunken
            else:
                option.state &= ~QStyle.StateFlag.State_MouseOver
            if self.__currentHandle not in (handle, Handle.Both):
                option.state &= ~QStyle.StateFlag.State_HasFocus
            painter.save()
            painter.setClipRect(self.__alongRect(start, stop))
            painter.drawComplexControl(Control, option)
            painter.restore()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        Handle = QAbstractRangeSlider.Handle
        button = event.button()
        absolute = self.__matches(button, QStyle.StyleHint.SH_Slider_AbsoluteSetButtons)
        page = self.__matches(button, QStyle.StyleHint.SH_Slider_PageSetButtons)
        if (self.__minimum == self.__maximum or event.buttons() != button
                or not (absolute or page or button == Qt.MouseButton.LeftButton)):
            event.ignore()
            return
        event.accept()
        self.__stopPaging()
        position = event.position().toPoint()
        self.__pressPositions = (self.__lowerPosition, self.__upperPosition)
        hit = self.__handleAt(position)

        if hit == Handle.Both:
            self.__pressValue = self.__valueAt(self.__pick(position) - self.__handleLength() // 2)
            self.__press(Handle.Both)
        elif hit != Handle.NoHandle:
            rect = self.__handleRect(self.__lowerPosition if hit == Handle.Lower else self.__upperPosition)
            self.__clickOffset = self.__pick(position) - self.__pick(rect.topLeft())
            self.__press(hit)
        else:
            value = self.__valueAt(self.__pick(position) - self.__handleLength() // 2)
            nearest = self.__nearestHandle(value)
            if absolute:
                self.__clickOffset = self.__handleLength() // 2
                self.__press(nearest)
                self.__drag(nearest, value)
            elif page:
                if not self.__grooveRect().contains(position):
                    return          # beside the groove: QSlider's hit test finds no subcontrol
                self.__currentHandle = nearest
                if value != self.__positionOf(nearest):
                    self.__startPaging(nearest, value)
            else:
                event.ignore()

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        Handle = QAbstractRangeSlider.Handle
        if not self.isSliderDown():
            event.ignore()
            return
        event.accept()
        position = event.position().toPoint()
        if self.__pressedHandle == Handle.Both:
            value = self.__valueAt(self.__pick(position) - self.__handleLength() // 2)
            if self.__strayed(position):
                value = self.__pressValue
            self.__drag(Handle.Both, self.__pressPositions[0] + value - self.__pressValue)
            return
        value = self.__valueAt(self.__pick(position) - self.__clickOffset)
        if self.__strayed(position):
            value = self.__pressPositions[0 if self.__pressedHandle == Handle.Lower else 1]
        self.__drag(self.__pressedHandle, value)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        NoHandle = QAbstractRangeSlider.Handle.NoHandle
        if (event.buttons() != Qt.MouseButton.NoButton
                or (self.__pressedHandle == NoHandle and self.__pagedHandle == NoHandle)):
            event.ignore()
            return
        event.accept()
        self.__stopPaging()
        self.__release()

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        Handle = QAbstractRangeSlider.Handle
        key = event.key()
        single, page = self.__baseSingleStep(), self.__basePageStep()
        forward = -1 if self.__invertedControls else 1
        sideways = -forward if self.isRightToLeft() else forward
        offsets: dict[int, int] = {
            Qt.Key.Key_Left: -sideways * single, Qt.Key.Key_Right: sideways * single,
            Qt.Key.Key_Down: -forward * single, Qt.Key.Key_Up: forward * single,
            Qt.Key.Key_PageDown: -forward * page, Qt.Key.Key_PageUp: forward * page,
            Qt.Key.Key_Home: self.__minimum - self.__maximum, Qt.Key.Key_End: self.__maximum - self.__minimum,
        }
        if key == Qt.Key.Key_Space:
            following = {Handle.Lower: Handle.Upper, Handle.Upper: Handle.Both, Handle.Both: Handle.Lower}
            self.setCurrentHandle(following[self.__currentHandle])
        elif key in offsets and event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.__applyBounds(self.__rules().widened(self.__lower, self.__upper, offsets[key]))
        elif key in offsets:
            self.__step(self.__currentHandle, offsets[key])
        else:
            event.ignore()
            return
        event.accept()

    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        Handle = QAbstractRangeSlider.Handle
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta == 0 or self.__minimum == self.__maximum:
            event.ignore()
            return
        event.accept()
        self.__wheelRemainder += -delta if event.inverted() else delta
        notches = int(self.__wheelRemainder / self._WheelNotch)
        if notches == 0:
            return
        self.__wheelRemainder -= notches * self._WheelNotch
        page = self.__basePageStep()
        if event.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            offset = notches * page
        else:
            offset = notches * self.__baseSingleStep() * max(1, QApplication.wheelScrollLines())
            offset = max(-page, min(page, offset))
        under = self.__handleAt(event.position().toPoint())
        handle = under if under != Handle.NoHandle else self.__currentHandle
        self.__step(handle, -offset if self.__invertedControls else offset)

    @override
    def event(self, event: QEvent) -> bool:
        kind = event.type()
        if kind in (QEvent.Type.HoverEnter, QEvent.Type.HoverMove) and isinstance(event, QHoverEvent):
            self.__setHoverHandle(self.__handleAt(event.position().toPoint()))
        elif kind == QEvent.Type.HoverLeave:
            self.__setHoverHandle(QAbstractRangeSlider.Handle.NoHandle)
        return super().event(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.EnabledChange and not self.isEnabled():
            # A disabled widget never gets the release: let go now, as QAbstractSlider does.
            self.__stopPaging()
            self.__release()
        super().changeEvent(event)

    # ================================================================ protected

    _DefaultStepCount: ClassVar[int] = 99      # initial limits, in steps: [0, 99], as QSlider
    _IntMax: Final[int] = 2**31 - 1            # a C++ int, which is what a QStyleOptionSlider holds
    _HintLength: Final[int] = 84               # as QSlider::sizeHint
    _TickSpace: Final[int] = 5                 # as QSlider::sizeHint
    _WheelNotch: Final[int] = 120              # eighths of a degree for one notch of a wheel
    _PagingDelay: Final[int] = 500             # ms before a held press in the groove repeats its page step,
    _PagingInterval: Final[int] = 50           # then between steps: QAbstractSlider::setRepeatAction's defaults
    _SplitGapRatio: Final[float] = 0.2         # clearance between two stacked handles, in handle lengths
    _MinSplitGap: Final[int] = 2               # and in pixels at least: one pixel does not read as a gap

    @abstractmethod
    def _toBase(self, value: T) -> int:
        """Convertit le nombre *value* en un nombre entier de pas, sans le borner.

        Chaque classe dérivée la fournit, et la conversion vérifie son argument.

        Args:
            value: Le nombre à convertir.

        Returns:
            Le nombre de pas, arrondi au besoin.

        Raises:
            TypeError: Si *value* n'est pas un nombre du type attendu.
            ValueError: Si *value* n'est pas fini.
        """

    @abstractmethod
    def _fromBase(self, steps: int) -> T:
        """Convertit un nombre entier de pas, *steps*, en un nombre. Chaque classe dérivée la fournit."""

    def _stepDecimals(self) -> int:
        """Rend le nombre de décimales d'un pas, ``0`` pour des entiers.

        Une classe dérivée pour des réels la redéfinit. `center` et `moveCenter` s'en servent.
        """
        return 0

    def _styleOption(self, position: int) -> QStyleOptionSlider:
        """Construit l'option de style d'un `QSlider` dont la poignée serait à *position*.

        L'option est remplie comme le fait ``QSlider::initStyleOption`` en C++, sans
        sous-contrôle. Une classe dérivée s'en sert pour dessiner ou mesurer le curseur avec le
        style courant.

        Args:
            position: La position de la poignée, en pas.

        Returns:
            L'option, prête pour `QStyle.drawComplexControl` ou `QStyle.subControlRect`.
        """
        option = QStyleOptionSlider()
        option.initFrom(self)
        option.subControls = QStyle.SubControl.SC_None
        option.activeSubControls = QStyle.SubControl.SC_None
        option.orientation = self.__orientation
        option.minimum = self.__minimum
        option.maximum = self.__maximum
        option.tickPosition = self.__tickPosition
        option.tickInterval = self.__baseTickInterval()
        option.upsideDown = self.__upsideDown()
        option.direction = Qt.LayoutDirection.LeftToRight    # upsideDown carries the direction, as in QSlider
        option.sliderPosition = position
        option.sliderValue = position
        option.singleStep = self.__baseSingleStep()
        option.pageStep = self.__basePageStep()
        if self.__orientation == Qt.Orientation.Horizontal:
            option.state |= QStyle.StateFlag.State_Horizontal
        return option

    def _applyAndReport(self, change: Callable[[], object], announce: Callable[[], object] | None = None) -> None:
        """Applique une modification, redessine, puis émet les signaux de ce qui a changé.

        Les signaux suivent l'ordre décrit dans « Ordre des signaux ». Une classe dérivée y passe toute
        modification des limites ou des bornes qu'elle fait elle-même.

        Args:
            change: La modification de l'état. Si elle lève une exception, rien n'est émis.
            announce: Appelé après la modification, avant ``limitsChanged`` et les signaux des
                bornes, par exemple pour émettre ``decimalsChanged`` en premier.
        """
        oldLimits, oldRange = self.limits(), self.range()
        change()
        self.update()
        newLimits, newRange = self.limits(), self.range()
        if announce is not None:
            announce()
        if newLimits != oldLimits:
            self.limitsChanged.emit(*newLimits)
        if newRange[0] != oldRange[0]:
            self.lowerValueChanged.emit(newRange[0])
        if newRange[1] != oldRange[1]:
            self.upperValueChanged.emit(newRange[1])
        if newRange != oldRange:
            self.rangeChanged.emit(*newRange)

    def _rebase(self, change: Callable[[], object], revert: Callable[[], object],
                announce: Callable[[], object] | None = None) -> None:
        """Change la conversion entre nombres et pas, en gardant les limites et l'intervalle choisi.

        Les limites et les bornes sont lues avant le changement, puis reconverties après,
        arrondies au besoin. Les signaux de ce qui a changé suivent, comme pour
        `_applyAndReport`.

        Args:
            change: Modifie ce dont `_toBase` et `_fromBase` dépendent.
            revert: Défait *change*. Appelé si les limites ne tiennent plus.
            announce: Voir `_applyAndReport`.

        Raises:
            ValueError: Si les limites comptent trop de pas après le changement. Le widget
                reste alors inchangé.
        """
        minimum, maximum, lower, upper = self.minimum(), self.maximum(), self.lowerValue(), self.upperValue()

        def apply() -> None:
            change()
            try:
                lo = self._toBase(minimum)
                hi = max(lo, self._toBase(maximum))
                self.__checkLimits(lo, hi)
            except ValueError:
                revert()
                raise
            self.__minimum, self.__maximum = lo, hi
            self.__setBoth(*self.__resolved(QAbstractRangeSlider.Handle.Both, self._toBase(lower), self._toBase(upper)))

        self._applyAndReport(apply, announce)

    # ================================================================== private

    def __checkLimits(self, lo: int, hi: int) -> None:
        """Lève `ValueError` si les limites *lo* et *hi*, en pas, dépassent ce que gère un curseur.

        Chaque limite, et leur écart, tient en `_IntMax` pas au plus.
        """
        limit = self._IntMax
        if abs(lo) > limit or abs(hi) > limit or hi - lo > limit:
            raise ValueError(
                f"The limits [{self._fromBase(lo)}, {self._fromBase(hi)}] exceed what a slider supports "
                f"(bounds within +-{limit} steps, difference too).")

    def __baseSingleStep(self) -> int:
        """Le pas simple, en pas : le pas demandé converti, au moins 1, ou 1 sans demande."""
        requested = self.__requestedSingleStep
        return 1 if requested is None else max(1, abs(self._toBase(requested)))

    def __basePageStep(self) -> int:
        """Le pas de page, en pas : le pas demandé converti, au moins 1, ou 10 sans demande."""
        requested = self.__requestedPageStep
        return 10 if requested is None else max(1, abs(self._toBase(requested)))

    def __baseTickInterval(self) -> int:
        """L'intervalle des graduations, en pas : celui demandé converti, au plus `_IntMax`, ou 0 sans demande."""
        requested = self.__requestedTickInterval
        return 0 if requested is None else min(self._IntMax, abs(self._toBase(requested)))

    def __rules(self) -> IntervalRules:
        """Les règles de bornage : les limites, l'écart minimal entre les bornes et le mode de collision."""
        lo, hi = self.__minimum, self.__maximum
        pushing = self.__collisionMode == QAbstractRangeSlider.CollisionMode.Pushing
        return IntervalRules(lo, hi, IntervalRules.gap_for(lo, hi, self.__overlapAllowed), pushing)

    def __resolved(self, moved: Handle, lower: int, upper: int) -> tuple[int, int]:
        """Les positions permises les plus proches d'une demande, selon la poignée qui demande à bouger.

        Avec `Handle.Lower` ou `Handle.Upper`, la poignée nommée par *moved* va vers la valeur
        demandée pour elle. L'autre part de sa position actuelle, et le mode de collision règle
        leur rencontre. La valeur demandée pour l'autre poignée est ignorée. Avec `Handle.Both`,
        *lower* et *upper* sont deux valeurs libres, ramenées dans les limites puis triées.
        """
        Handle = QAbstractRangeSlider.Handle
        rules = self.__rules()
        if moved == Handle.Lower:
            return rules.with_lower(self.__lowerPosition, self.__upperPosition, lower)
        if moved == Handle.Upper:
            return rules.with_upper(self.__lowerPosition, self.__upperPosition, upper)
        return rules.resolved(lower, upper)

    def __setBoth(self, lower: int, upper: int) -> None:
        """Fixe ensemble les bornes et la position des deux poignées, sans rien émettre."""
        self.__lower = self.__lowerPosition = lower
        self.__upper = self.__upperPosition = upper

    def __applyBounds(self, bounds: tuple[int, int]) -> None:
        """Retient de nouvelles bornes, puis redessine et émet les signaux de ce qui a changé."""
        self._applyAndReport(lambda: self.__setBoth(*bounds))

    def __moveTo(self, handle: Handle, target: int) -> None:
        """Déplace une poignée vers la position *target*, puis retient les bornes.

        Avec `Handle.Both`, l'extrémité inférieure du segment va à *target*, à longueur constante.
        """
        if handle == QAbstractRangeSlider.Handle.Both:
            lower, upper = self.__rules().moved_to(self.__lowerPosition, self.__upperPosition, target)
        else:
            lower, upper = self.__resolved(handle, target, target)
        self.__applyBounds((lower, upper))

    def __positionOf(self, handle: Handle) -> int:
        """La position d'une poignée, en pas. Pour `Handle.Both`, celle de l'extrémité inférieure du segment."""
        return self.__upperPosition if handle == QAbstractRangeSlider.Handle.Upper else self.__lowerPosition

    def __step(self, handle: Handle, offset: int) -> None:
        """Déplace une poignée de *offset* pas depuis sa position, comme `__moveTo`."""
        self.__moveTo(handle, self.__positionOf(handle) + offset)

    def __startPaging(self, handle: Handle, target: int) -> None:
        """Déplace une poignée d'un pas de page vers *target*, puis répète ce pas tant que le bouton reste enfoncé.

        La répétition part après le délai `_PagingDelay`, et `__repeatPageStep` la conduit.
        """
        page = self.__basePageStep()
        self.__pagedHandle = handle
        self.__pagingForward = target > self.__positionOf(handle)
        self.__pagingTarget = target
        self.__step(handle, page if self.__pagingForward else -page)
        self.__pagingTimer.start(self._PagingDelay)

    @Slot()
    def __repeatPageStep(self) -> None:
        """Répète le pas de page de la poignée qui avance par pages, comme l'action répétée de `QAbstractSlider`.

        Les pas suivants viennent à l'intervalle `_PagingInterval`. Avec un style qui active
        `SH_Slider_StopMouseOverSlider`, la répétition s'arrête sur la position pressée, dès
        qu'un pas tomberait à moins de deux pas de page de celle-ci.
        """
        self.__pagingTimer.setInterval(self._PagingInterval)
        handle = self.__pagedHandle
        page = self.__basePageStep()
        target = self.__positionOf(handle) + (page if self.__pagingForward else -page)
        stops = self.style().styleHint(QStyle.StyleHint.SH_Slider_StopMouseOverSlider, None, self)
        if stops and abs(target - self.__pagingTarget) < 2 * page:
            self.__pagingTimer.stop()
            target = self.__pagingTarget
        self.__moveTo(handle, target)

    def __stopPaging(self) -> None:
        """Arrête la répétition du pas de page et oublie la poignée qui avançait par pages."""
        self.__pagingTimer.stop()
        self.__pagedHandle = QAbstractRangeSlider.Handle.NoHandle

    def __press(self, handle: Handle) -> None:
        """Prend la poignée *handle* : elle devient la poignée tenue et la poignée courante.

        Le widget se redessine, puis `sliderPressed` est émis.
        """
        self.__pressedHandle = handle
        self.__currentHandle = handle
        self.update()
        self.sliderPressed.emit(handle)

    def __release(self) -> None:
        """Lâche la poignée tenue, s'il y en a une.

        Les positions des poignées deviennent les bornes, et les signaux de ce qui a changé sont
        émis. `sliderReleased` vient en dernier.
        """
        if not self.isSliderDown():
            return
        released = self.__pressedHandle
        self.__pressedHandle = QAbstractRangeSlider.Handle.NoHandle
        self._applyAndReport(lambda: self.__setBoth(self.__lowerPosition, self.__upperPosition))
        self.sliderReleased.emit(released)

    def __drag(self, handle: Handle, target: int) -> None:
        """Déplace la poignée tenue vers la position *target*, et émet `sliderMoved`.

        Avec `Handle.Both`, le segment part de sa place au moment de la pression. Les bornes ne
        suivent que si le suivi est actif (`hasTracking`). Rien ne se passe si les positions ne
        changent pas.
        """
        if handle == QAbstractRangeSlider.Handle.Both:
            lower, upper = self.__rules().moved_to(*self.__pressPositions, target)
        else:
            lower, upper = self.__resolved(handle, target, target)
        if (lower, upper) == (self.__lowerPosition, self.__upperPosition):
            return
        self.__lowerPosition, self.__upperPosition = lower, upper
        self.update()
        self.sliderMoved.emit(self._fromBase(lower), self._fromBase(upper))
        if self.__tracking:
            self._applyAndReport(lambda: self.__setBoth(lower, upper))

    def __setHoverHandle(self, handle: Handle) -> None:
        """Retient la poignée survolée, et redessine le widget si elle change."""
        if handle != self.__hoverHandle:
            self.__hoverHandle = handle
            self.update()

    def __matches(self, button: Qt.MouseButton, hint: QStyle.StyleHint) -> bool:
        """Vrai si *button* est l'un des boutons que nomme l'indication de style *hint*."""
        return button != Qt.MouseButton.NoButton and (button.value & self.style().styleHint(hint)) == button.value

    def __upsideDown(self) -> bool:
        """Vrai si les petites valeurs sont du côté des grands pixels.

        À l'horizontale, cela dépend du sens de lecture et de `invertedAppearance`. À la verticale,
        c'est le cas par défaut : les petites valeurs sont en bas.
        """
        if self.__orientation == Qt.Orientation.Horizontal:
            return self.__invertedAppearance != self.isRightToLeft()
        return not self.__invertedAppearance

    def __pick(self, point: QPoint) -> int:
        """La coordonnée de *point* dans le sens du curseur : x à l'horizontale, y à la verticale."""
        return point.x() if self.__orientation == Qt.Orientation.Horizontal else point.y()

    def __alongRect(self, start: int, stop: int) -> QRect:
        """La tranche du widget entre les pixels *start* et *stop*, dans le sens du curseur, sur toute son épaisseur."""
        if self.__orientation == Qt.Orientation.Horizontal:
            return QRect(start, 0, stop - start, self.height())
        return QRect(0, start, self.width(), stop - start)

    def __handleRect(self, position: int) -> QRect:
        """Le rectangle d'une poignée à la position *position*, en pas, tel que le style le dessine."""
        return self.style().subControlRect(QStyle.ComplexControl.CC_Slider, self._styleOption(position),
                                           QStyle.SubControl.SC_SliderHandle, self)

    def __grooveRect(self) -> QRect:
        """Le rectangle de la rainure, tel que le style le dessine."""
        return self.style().subControlRect(QStyle.ComplexControl.CC_Slider, self._styleOption(self.__minimum),
                                           QStyle.SubControl.SC_SliderGroove, self)

    def __handleLength(self) -> int:
        """La longueur d'une poignée, en pixels, dans le sens du curseur."""
        rect = self.__handleRect(self.__minimum)
        return rect.width() if self.__orientation == Qt.Orientation.Horizontal else rect.height()

    def __valueAt(self, pixel: int) -> int:
        """La position, en pas, d'une poignée dont le bord gauche ou haut est au pixel *pixel*, comme dans `QSlider`."""
        option = self._styleOption(self.__minimum)
        groove = self.__grooveRect()
        length = self.__handleLength()
        if self.__orientation == Qt.Orientation.Horizontal:
            first, last = groove.x(), groove.right() - length + 1
        else:
            first, last = groove.y(), groove.bottom() - length + 1
        return QStyle.sliderValueFromPosition(self.__minimum, self.__maximum, pixel - first, last - first,
                                              option.upsideDown)

    def __handleAt(self, point: QPoint) -> Handle:
        """Ce qui se trouve sous *point* : une poignée, le segment entre les deux (`Handle.Both`) ou rien.

        Quand les poignées se chevauchent, l'écart entre elles revient pour moitié à chacune.
        """
        Handle = QAbstractRangeSlider.Handle
        lowerRect, upperRect = self.__handleRect(self.__lowerPosition), self.__handleRect(self.__upperPosition)
        if not lowerRect.united(upperRect).contains(point):
            return Handle.NoHandle
        (first, _, firstStop), (second, secondStart, _) = self.__visibleSpans()
        along = self.__pick(point)
        if along < firstStop:
            return first
        if along >= secondStart:
            return second
        if self.__handlesOverlap():
            # The clearance between two overlapping handles: each side of its middle takes its handle.
            return first if 2 * along < firstStop + secondStart else second
        return Handle.Both

    def __spanStart(self, rect: QRect) -> int:
        """Le premier pixel de *rect* dans le sens du curseur : son bord gauche ou son bord haut."""
        return rect.x() if self.__orientation == Qt.Orientation.Horizontal else rect.y()

    def __handlesOverlap(self) -> bool:
        """Vrai si les deux poignées se chevauchent à l'écran."""
        lowerStart = self.__spanStart(self.__handleRect(self.__lowerPosition))
        upperStart = self.__spanStart(self.__handleRect(self.__upperPosition))
        return abs(upperStart - lowerStart) < self.__handleLength()

    def __visibleSpans(self) -> tuple[tuple[Handle, int, int], tuple[Handle, int, int]]:
        """La partie de chaque poignée qui est dessinée et qui se saisit, en pixels dans le sens du curseur.

        Chaque partie est un triplet ``(poignée, début, fin)``. Écartées, les poignées se
        montrent entières. Quand elles se chevauchent, elles se partagent le chevauchement. Un
        écart s'ouvre en son milieu, de la largeur que rend `__splitGap`, sans dépasser le
        chevauchement. Chaque poignée garde ce qui est de son côté. Le premier triplet est celui
        du côté des plus petits pixels.
        """
        Handle = QAbstractRangeSlider.Handle
        length = self.__handleLength()
        lowerStart = self.__spanStart(self.__handleRect(self.__lowerPosition))
        upperStart = self.__spanStart(self.__handleRect(self.__upperPosition))
        if self.__upsideDown():     # the lower bound is at the higher pixels
            first, firstStart, second, secondStart = Handle.Upper, upperStart, Handle.Lower, lowerStart
        else:
            first, firstStart, second, secondStart = Handle.Lower, lowerStart, Handle.Upper, upperStart
        overlap = firstStart + length - secondStart
        if overlap <= 0:
            return (first, firstStart, firstStart + length), (second, secondStart, secondStart + length)
        gap = min(self.__splitGap(length), overlap)
        gapStart = secondStart + (overlap - gap) // 2
        return (first, firstStart, gapStart), (second, gapStart + gap, secondStart + length)

    def __splitGap(self, length: int) -> int:
        """L'écart entre deux poignées superposées, longues de *length* pixels.

        Il vaut au moins `_MinSplitGap` pixels. Il a la parité de *length*, pour laisser deux
        parts égales de chaque côté.
        """
        gap = max(self._MinSplitGap, round(length * self._SplitGapRatio))
        return gap + (length - gap) % 2

    def __nearestHandle(self, value: int) -> Handle:
        """La poignée la plus proche de la position *value*, en pas. À égalité, la poignée inférieure."""
        Handle = QAbstractRangeSlider.Handle
        if value <= self.__lowerPosition:
            return Handle.Lower
        if value >= self.__upperPosition:
            return Handle.Upper
        return Handle.Lower if value - self.__lowerPosition <= self.__upperPosition - value else Handle.Upper

    def __strayed(self, point: QPoint) -> bool:
        """Vrai si le pointeur, pendant un glissement, s'est éloigné du curseur plus que le style ne le permet.

        Si le style rend une distance négative, il n'impose aucune limite.
        """
        distance = self.style().pixelMetric(QStyle.PixelMetric.PM_MaximumDragDistance,
                                            self._styleOption(self.__minimum), self)
        return distance >= 0 and not self.rect().adjusted(-distance, -distance, distance, distance).contains(point)


# -----------------------------------------------------------------------------
#                              Concrete classes
# -----------------------------------------------------------------------------

class QRangeSlider(QAbstractRangeSlider[int]):
    """Curseur à deux poignées qui choisit un intervalle d'entiers.

    `QRangeSlider` s'emploie comme un `QSlider` à deux poignées. On fixe les limites par
    `setLimits`, puis on lit l'intervalle choisi par `range`, ou on suit ses changements par
    `rangeChanged`. Toute l'interface vient de `QAbstractRangeSlider`, qui la décrit en détail.
    Cette classe fixe le type des nombres, ``int``, et déclare les signaux qui les portent.

    Au départ, les limites sont ``[0, 99]``, comme celles d'un `QSlider`, et l'intervalle
    choisi les couvre. Le pas simple vaut ``1`` et le pas de page ``10``.

    .. rubric:: Nombres acceptés

    Une valeur doit être un ``int`` : un ``float`` ou un ``bool`` lève `TypeError`, même
    ``2.0`` ou ``True``. Les limites doivent tenir dans un ``int`` C++ de 32 bits ; au-delà,
    `ValueError` est levée. `text` écrit les nombres dans la langue du widget, sans séparateur
    de milliers.

    .. rubric:: Bornes et collisions

    `setRange` trie ses arguments. Avec `CollisionMode.Blocking`, le mode par défaut, une borne
    s'arrête contre l'autre. Avec `CollisionMode.Pushing`, elle la pousse :

    >>> slider = QRangeSlider()
    >>> slider.setLimits(0, 10)
    >>> slider.setRange(8, 3)
    >>> slider.range()
    (3, 8)
    >>> slider.setLowerValue(9)
    >>> slider.range()
    (8, 8)
    >>> slider.setCollisionMode(QRangeSlider.CollisionMode.Pushing)
    >>> slider.setLowerValue(9)
    >>> slider.range()
    (9, 9)

    See Also:
        `QRealRangeSlider`, `QSlider`, `QRangeSpinBox`.
    """

    lowerValueChanged = Signal(int, arguments=["lower"])
    """Émis quand la borne inférieure de l'intervalle choisi change.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(int, arguments=["upper"])
    """Émis quand la borne supérieure de l'intervalle choisi change.

    Args:
        upper: La nouvelle borne supérieure.
    """
    rangeChanged = Signal(int, int, arguments=["lower", "upper"])
    """Émis une seule fois quand l'intervalle choisi change, après les signaux des bornes.

    Args:
        lower: La nouvelle borne inférieure.
        upper: La nouvelle borne supérieure.
    """
    limitsChanged = Signal(int, int, arguments=["minimum", "maximum"])
    """Émis quand les limites changent, avant les signaux des bornes.

    Args:
        minimum: La nouvelle limite inférieure.
        maximum: La nouvelle limite supérieure.
    """
    sliderMoved = Signal(int, int, arguments=["lower", "upper"])
    """Émis quand l'utilisateur déplace une poignée ou le segment à la souris, avec ou sans suivi.

    Args:
        lower: La nouvelle position de la poignée inférieure.
        upper: La nouvelle position de la poignée supérieure.
    """

    @override
    def _toBase(self, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"An integer value must be an int, got {type(value).__name__}.")
        return value

    @override
    def textFromValue(self, value: int) -> str:
        """Écrit l'entier *value* dans la langue du widget, sans séparateur de milliers."""
        return QIntervalFormat.textFromNumber(value, self.locale(), None)

    @override
    def _fromBase(self, steps: int) -> int:
        return steps


class QRealRangeSlider(QAbstractRangeSlider[float]):
    """Curseur à deux poignées qui choisit un intervalle de nombres réels.

    `QRealRangeSlider` choisit un intervalle de réels, comme le domaine d'une fonction, à un
    nombre de décimales donné. Toute l'interface vient de `QAbstractRangeSlider`, qui la décrit
    en détail. Cette classe fixe le type des nombres, ``float``, ajoute les décimales et déclare
    les signaux qui portent ses nombres.

    Au départ, le curseur a deux décimales et les limites ``[0.0, 1.0]``, et l'intervalle
    choisi les couvre. Le pas simple vaut ``0.01`` et le pas de page ``0.1``.

    .. rubric:: Décimales et arrondi

    Le nombre de décimales, `decimals`, fixe la taille d'un pas, comme dans `QDoubleSpinBox` et
    `QRealSlider` : avec deux décimales, une poignée avance par pas de ``0.01``. Le curseur
    compte en pas entiers : ses bornes et sa longueur n'accumulent donc aucune erreur
    d'arrondi. Un nombre reçu est arrondi au pas comme le fait `QDoubleSpinBox`, sur la valeur
    binaire exacte du ``float``, les égalités en s'éloignant de zéro. ``0.125`` donne ``0.13``,
    mais ``2.675``, qui vaut en réalité ``2.67499…``, donne ``2.67``. Ce que l'on relit est ce
    que le curseur retient. Avec une décimale, ``1.25`` devient ainsi ``1.3`` :

    >>> slider = QRealRangeSlider()
    >>> slider.setLimits(-5.0, 5.0)
    >>> slider.setDecimals(1)
    >>> slider.setRange(1.25, -2.0)
    >>> slider.range()
    (-2.0, 1.3)

    Changer les décimales exprime de nouveau les limites et les bornes dans la nouvelle taille
    de pas, en les arrondissant au besoin. `decimalsChanged` est émis d'abord, puis
    `limitsChanged` et les signaux des bornes pour ce qui a changé. Un pas demandé est gardé
    tel quel : ``0.05`` donne un pas simple de ``0.1`` avec une décimale, et redevient ``0.05``
    avec deux. Quand l'égalité des bornes est interdite, un pas au moins les sépare, soit
    `resolution`.

    .. rubric:: Nombres acceptés

    Une valeur peut être un ``float`` ou un ``int``. Un ``bool``, ou ce qui n'est pas un
    nombre, lève `TypeError`. NaN et l'infini lèvent `ValueError`. Les décimales vont de ``0`` à
    ``15``. Comptées en pas, les limites doivent tenir dans un ``int`` C++ de 32 bits : avec
    deux décimales, elles restent entre ``-21474836.47`` et ``21474836.47``.

    See Also:
        `QRangeSlider`, `QRealSlider`, `QDoubleSpinBox`, `QRealRangeSpinBox`.
    """

    lowerValueChanged = Signal(float, arguments=["lower"])
    """Émis quand la borne inférieure de l'intervalle choisi change.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(float, arguments=["upper"])
    """Émis quand la borne supérieure de l'intervalle choisi change.

    Args:
        upper: La nouvelle borne supérieure.
    """
    rangeChanged = Signal(float, float, arguments=["lower", "upper"])
    """Émis une seule fois quand l'intervalle choisi change, après les signaux des bornes.

    Args:
        lower: La nouvelle borne inférieure.
        upper: La nouvelle borne supérieure.
    """
    limitsChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les limites changent, avant les signaux des bornes.

    Lors d'un changement de décimales, il suit `decimalsChanged`.

    Args:
        minimum: La nouvelle limite inférieure.
        maximum: La nouvelle limite supérieure.
    """
    sliderMoved = Signal(float, float, arguments=["lower", "upper"])
    """Émis quand l'utilisateur déplace une poignée ou le segment à la souris, avec ou sans suivi.

    Args:
        lower: La nouvelle position de la poignée inférieure.
        upper: La nouvelle position de la poignée supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change, avant `limitsChanged` et les signaux des bornes.

    Args:
        decimals: Le nouveau nombre de décimales.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit un curseur à deux décimales, de limites ``[0.0, 1.0]``.

        Comme `QSlider`, le constructeur a deux formes : ``QRealRangeSlider(parent)`` et
        ``QRealRangeSlider(orientation, parent)``. Un premier argument qui est un widget, ou
        ``None``, est le parent. Sans orientation, le curseur est horizontal, alors que `QSlider`
        est vertical.

        Args:
            orientation: L'orientation du curseur.
            parent: Le widget parent.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if orientation is None or isinstance(orientation, QWidget):  # the parent alone, as QSlider(parent)
            if parent is not None:
                raise TypeError("QRealRangeSlider(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        super().__init__(orientation, parent)
        self.__decimals: int = self._DefaultDecimals

    # ================================================================ decimals

    def decimals(self) -> int:
        """Le nombre de décimales des valeurs, qui fixe la taille d'un pas.

        Par défaut : ``2``.
        """
        return self.__decimals

    @Slot(int)
    def setDecimals(self, decimals: int) -> None:
        """Fixe le nombre de décimales, et exprime de nouveau les limites, les bornes et les pas.

        Émet `decimalsChanged`, puis `limitsChanged` et les signaux des bornes si l'arrondi
        les a changés.

        Args:
            decimals: Le nouveau nombre de décimales, de ``0`` à ``15``.

        Raises:
            TypeError: Si *decimals* n'est pas un ``int``.
            ValueError: Si *decimals* n'est pas dans ``[0, 15]``, ou si les limites compteraient
                trop de pas. Le curseur reste alors inchangé.
        """
        if isinstance(decimals, bool) or not isinstance(decimals, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"decimals must be an int, got {type(decimals).__name__}.")
        if not 0 <= decimals <= self._MaxDecimals:
            raise ValueError(f"decimals must be between 0 and {self._MaxDecimals}.")
        if decimals == self.__decimals:
            return
        old = self.__decimals

        def change() -> None:
            self.__decimals = decimals

        def revert() -> None:
            self.__decimals = old

        self._rebase(change, revert, lambda: self.decimalsChanged.emit(decimals))

    @override
    def textFromValue(self, value: float) -> str:
        """Écrit *value* avec `decimals` décimales, dans la langue du widget."""
        return QIntervalFormat.textFromNumber(value, self.locale(), self.__decimals)

    # ================================================================ protected

    _DefaultDecimals: Final[int] = 2
    _MaxDecimals: Final[int] = 15
    _DefaultStepCount: ClassVar[int] = 10 ** _DefaultDecimals   # initial limits: [0.0, 1.0]

    @override
    def _toBase(self, value: float) -> int:
        return rounded_to_steps(value, self.__decimals)

    @override
    def _fromBase(self, steps: int) -> float:
        return steps / 10 ** self.__decimals

    @override
    def _stepDecimals(self) -> int:
        return self.__decimals
