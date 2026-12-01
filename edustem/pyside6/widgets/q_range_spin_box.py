"""Choisir un intervalle de nombres au clavier, dans un seul champ.

`QRangeSpinBox` choisit un intervalle d'entiers, comme ``[20, 80]``, là où `QSpinBox` choisit un
seul nombre. C'est la classe à connaître. `QRealRangeSpinBox` fait de même avec des réels, comme
`QDoubleSpinBox`. `QAbstractRangeSpinBox` est leur base commune : elle porte toute l'API, des
limites aux gestes du clavier.

Ces boîtes complètent les curseurs à intervalle, `QRangeSlider` et `QRealRangeSlider`, quand il
faut une valeur précise : mêmes règles, même vocabulaire, même notation (`QIntervalFormat`).

Dépendances locales : la métaclasse abstraite, ``QABCMeta``, vient de ``core/q_abstract_object`` ;
l'énumération ``CollisionMode`` vient de ``q_range_slider``, pour que les deux familles partagent
le même type ; la notation vient de ``QIntervalFormat`` (``core/q_interval_format``), les règles
de l'intervalle de ``IntervalRules`` (``core/interval_rules``) et l'arrondi des réels de
``rounded_to_steps`` (``core/real_steps``).
"""

from __future__ import annotations

import copy
from abc import abstractmethod
from collections.abc import Callable
from enum import Enum
from typing import TYPE_CHECKING, Any, ClassVar, Final, cast, override

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, Signal, SignalInstance, Slot
from PySide6.QtGui import (QFocusEvent, QKeyEvent, QKeySequence, QPainter, QPaintEvent, QPalette, QResizeEvent,
                           QValidator, QWheelEvent)
from PySide6.QtWidgets import QAbstractSpinBox, QStyle, QStyleOptionSpinBox, QWidget

from ..core.interval_rules import IntervalRules
from ..core.q_abstract_object import QABCMeta
from ..core.q_interval_format import QIntervalFormat
from ..core.real_steps import rounded_to_steps
from .q_range_slider import QAbstractRangeSlider


class QAbstractRangeSpinBox[T: (int, float)](QAbstractSpinBox, metaclass=QABCMeta):
    """Base abstraite des boîtes numériques qui choisissent un intervalle de nombres.

    `QSpinBox` et `QDoubleSpinBox` choisissent un seul nombre. Pour choisir un intervalle avec
    elles, il faut deux boîtes, et rien ne garde alors la borne inférieure sous la borne
    supérieure. Une boîte à intervalle porte les deux bornes dans un seul champ, de la hauteur
    d'un `QDoubleSpinBox`, et garde toujours leur ordre. Elle complète les curseurs à
    intervalle, `QRangeSlider` et `QRealRangeSlider`, quand il faut une valeur précise : mêmes
    règles, même vocabulaire, même notation.

    Cette base porte toute l'API commune : les limites, les bornes, le champ, la saisie, le
    clavier, la molette et la piste. Elle ne s'instancie pas. On emploie `QRangeSpinBox` pour
    des entiers et `QRealRangeSpinBox` pour des réels. Chacune déclare les signaux des bornes
    avec le type de ses nombres : `lowerValueChanged`, `upperValueChanged`, `rangeChanged` et
    `limitsChanged`.

    .. rubric:: Limites et intervalle choisi

    Deux intervalles sont en jeu. Les limites, `limits`, forment l'intervalle possible, de
    `minimum` à `maximum`. L'intervalle choisi, `range`, va de `lowerValue` à `upperValue` :
    c'est la donnée que produit le widget. L'ordre
    ``minimum <= lowerValue <= upperValue <= maximum`` est toujours vrai.

    `setLimits` fixe les deux limites, puis ramène l'intervalle choisi à l'intérieur.
    `setMinimum` et `setMaximum` déplacent l'autre limite au besoin, comme
    `QSpinBox.setMinimum`. `setRange` fixe les deux bornes d'un coup : il les trie, puis les
    ramène dans les limites. `setLowerValue` et `setUpperValue` déplacent une seule borne.

    Un changement émet les signaux de ce qui a vraiment changé, dans cet ordre :
    `limitsChanged`, puis `lowerValueChanged` et `upperValueChanged`, puis `rangeChanged`, une
    seule fois pour les deux bornes. Le champ montre déjà la nouvelle valeur quand ces signaux
    sont émis. Redonner la même valeur n'émet rien.

    .. rubric:: Rencontre des deux bornes

    `overlapAllowed` décide si les deux bornes peuvent porter la même valeur, ce qui est permis
    par défaut. Si l'égalité est interdite, un pas au moins sépare les bornes. L'interdire
    alors que les bornes se touchent fait monter la borne supérieure d'un pas, ou descendre la
    borne inférieure s'il n'y a plus de place. Des limites réduites à un point font
    exception : les deux bornes y prennent la même valeur, faute d'autre choix.

    `collisionMode` règle ce que fait une borne qui rencontre l'autre quand on la déplace
    seule : par `setLowerValue`, `setUpperValue`, les flèches ou la molette. En mode
    ``Blocking``, le mode par défaut, elle s'arrête contre l'autre. En mode ``Pushing``, elle
    pousse l'autre devant elle, jusqu'à la limite. `setRange` ignore ce mode. Le type
    `CollisionMode` est celui des curseurs, `QAbstractRangeSlider.CollisionMode`, et les règles
    sont les mêmes : une boîte et un curseur qui reçoivent les mêmes appels choisissent le même
    intervalle.

    .. rubric:: Tout l'intervalle

    Certaines opérations agissent sur l'intervalle entier. Leur vocabulaire est celui de
    `QRect`, qui distingue les fonctions qui changent la taille de celles qui la gardent. La
    taille d'un intervalle est sa longueur, `length`, comme dans `QLineF`. `center` donne son
    centre, un `float` qui peut tomber entre deux pas : ``3.5`` pour ``[2, 5]``.

    Chaque opération garde une quantité et en vise une autre. Ce qu'elle garde n'est jamais
    modifié : c'est sa cible qui s'arrête aux limites.

    .. list-table::
       :header-rows: 1
       :widths: 35 20 45

       * - Fonctions
         - Garde
         - S'arrête
       * - `setLength`
         - la borne inférieure
         - quand la borne supérieure atteint le maximum
       * - `widenBy`
         - le centre
         - dès qu'une borne touche sa limite, ou, en resserrant, à la plus petite longueur qui
           garde le centre
       * - `moveLowerValue`, `moveUpperValue`, `moveCenter`, `shiftBy`
         - la longueur
         - contre une limite

    `widenBy` et `shiftBy` comptent en pas simples (`singleStep`). Si l'égalité des bornes est
    interdite, la longueur ne descend jamais sous un pas.

    .. rubric:: Le champ

    Le champ écrit l'intervalle choisi entre un préfixe et un suffixe, `prefix` et `suffix`,
    qui portent sur tout l'intervalle : ``x ∈ [-2.50, 3.75] cm``. Les délimiteurs et le
    séparateur viennent du format, `intervalFormat`, un `QIntervalFormat` partagé avec les
    curseurs à intervalle. Les nombres suivent la langue du widget (`QWidget.locale`). Quand la
    virgule y est la marque décimale, comme en français, le séparateur automatique devient le
    point-virgule : ``[-2,50; 3,75]``. Un changement de langue réécrit le champ.

    `textFromRange` écrit un intervalle sans le préfixe ni le suffixe, comme
    `QSpinBox.textFromValue`, et `rangeFromText` lit un texte tapé, avec ou sans eux.
    `QAbstractSpinBox.text` rend le texte du champ, préfixe et suffixe compris, et `cleanText`
    le rend sans eux. Chaque changement du texte, frappe comprise, émet `textChanged`.

    .. rubric:: Édition structurée

    Comme dans `QDateTimeEdit`, le champ a deux sections : la borne inférieure et la borne
    supérieure. Seules les sections s'éditent. Le préfixe, les délimiteurs, le séparateur et le
    suffixe sont protégés : une frappe qui les toucherait est refusée, et le curseur de texte
    revient dans la section la plus proche. La section courante, `currentSection`, est celle du
    curseur de texte. Taper le séparateur dans la borne inférieure, ``,`` ou ``;`` selon la
    langue, passe à la borne supérieure.

    Les bornes tapées dans le désordre sont remises dans l'ordre, et une valeur hors des
    limites y est ramenée. Avec le suivi du clavier (`QAbstractSpinBox.keyboardTracking`, vrai
    par défaut), un texte complet et dans les limites s'applique à chaque frappe, sans que le
    champ soit réécrit. Sinon, il s'applique à Entrée ou à la perte du focus, par
    `interpretText`, qui réécrit alors le champ dans le format. Un texte qui ne se lit pas est
    remplacé par l'intervalle choisi. Les nombres se tapent dans la langue du widget, ou avec
    un point décimal.

    .. rubric:: Saisie libre

    Quand tout le texte est sélectionné, taper, coller par Ctrl+V ou effacer ouvre la saisie
    libre. Elle accepte d'autres notations, avec ou sans délimiteurs, préfixe et suffixe :

    - deux bornes séparées par le séparateur du format, ``,`` (sauf si la virgule est la
      marque décimale), ``;``, ``..``, ``…`` ou des espaces : ``-2.5, 3.75`` ou
      ``-2.5 .. 3.75`` ;
    - un centre et une demi-longueur, séparés par ``±``, ``+/-`` ou ``+-`` : ``0.625 ± 3.125``
      donne ``[-2.50, 3.75]``.

    La saisie libre se referme à Entrée ou à la perte du focus : le texte est lu, puis réécrit
    dans le format. `setFreeEntryEnabled` la coupe, pour une édition strictement structurée.
    Un collage par le menu contextuel n'ouvre pas la saisie libre : il n'est lu que s'il est
    écrit dans le format.

    .. rubric:: Clavier et molette

    Les gestes de `QSpinBox` gardent leur sens. Maj, qui n'en a aucun dans `QSpinBox`, agit
    sur la longueur. Une sélection de tout le texte fait agir les gestes sur tout l'intervalle.

    .. list-table::
       :header-rows: 1
       :widths: 35 65

       * - Geste
         - Effet
       * - Flèche haut ou bas, boutons du champ
         - La section courante avance d'un pas simple (`singleStep`).
       * - Page précédente, Page suivante
         - La section courante avance de dix pas simples.
       * - Ctrl + flèche
         - Dix pas simples au lieu d'un, comme dans `QSpinBox`. Le modificateur vient du style
           (`QStyle.StyleHint.SH_SpinBox_StepModifier`). Il vaut aussi avec Maj et avec une
           sélection de tout le texte.
       * - Maj + flèche ou touche de page
         - L'intervalle s'élargit ou se resserre autour de son centre (`widenBy`).
       * - Flèche ou touche de page, tout le texte sélectionné (Ctrl+A)
         - Tout l'intervalle se déplace, à longueur constante (`shiftBy`). La sélection reste
           entière.
       * - Tab, Maj+Tab
         - Tab passe de la borne inférieure à la borne supérieure, Maj+Tab revient. Au-delà, le
           focus quitte le widget. Entrer par Tab sélectionne la borne inférieure, revenir par
           Maj+Tab la borne supérieure.
       * - Molette
         - La borne sous le pointeur avance d'un pas simple par cran et devient la section
           courante. Avec Ctrl, elle avance de dix pas. Avec Maj, l'intervalle s'élargit ou se
           resserre. Quand tout le texte est sélectionné, tout l'intervalle se déplace.

    Une boîte en lecture seule (`QAbstractSpinBox.isReadOnly`) ignore ces gestes. La molette
    est aussi ignorée quand les limites sont réduites à un point.

    .. rubric:: Piste

    Une ligne fine au bas du champ situe l'intervalle choisi dans les limites, comme un curseur
    en miniature. Elle prend la couleur d'accent de la palette (`QPalette.ColorRole.Accent`).
    `setTrackVisible` la masque.

    .. rubric:: Classes dérivées

    La base compte tout en nombres entiers de pas, ce qui rend les comparaisons exactes, même
    pour des réels. Une classe concrète fournit la conversion entre ses nombres et ces pas,
    `_toBase` et `_fromBase`, et le nombre de décimales d'un pas s'il en a, `_stepDecimals`.
    Elle fournit aussi l'écriture et la lecture d'un nombre, `textFromValue` et
    `valueFromText`, et déclare les quatre signaux des bornes avec le type de ses nombres.
    Tant qu'un de ces membres manque, instancier la classe lève `TypeError`, qui les nomme.

    Le constructeur de la base écrit déjà le champ : un état dont dépendent ces fonctions se
    fixe avant ``super().__init__()``. `_rebase` change la conversion en gardant les valeurs,
    comme le fait `QRealRangeSpinBox.setDecimals`.

    See Also:
        `QSpinBox`, `QDoubleSpinBox`, `QRangeSlider`, `QIntervalFormat`.
    """

    class Section(Enum):
        """Une section du champ, c'est-à-dire une borne de l'intervalle. Voir `currentSection`."""

        Lower = 0
        """La borne inférieure."""
        Upper = 1
        """La borne supérieure."""

    CollisionMode = QAbstractRangeSlider.CollisionMode

    textChanged = Signal(str, arguments=["text"])
    """Émis quand le texte du champ change, frappe comprise.

    Args:
        text: Le nouveau texte, préfixe et suffixe compris.
    """

    # Abstract members: the typed signals, which a generic base cannot declare. See
    # `QAbstractRangeSlider`, which does the same, for why a property stands for them.
    if TYPE_CHECKING:
        lowerValueChanged: ClassVar[Signal]
        """Émis quand la borne inférieure change, avant `rangeChanged`.

        Args:
            lower: La nouvelle borne inférieure.
        """
        upperValueChanged: ClassVar[Signal]
        """Émis quand la borne supérieure change, avant `rangeChanged`.

        Args:
            upper: La nouvelle borne supérieure.
        """
        rangeChanged: ClassVar[Signal]
        """Émis une seule fois quand l'une des bornes ou les deux changent.

        Il suit `lowerValueChanged` et `upperValueChanged`. C'est le signal à suivre pour réagir
        à l'intervalle choisi.

        Args:
            lower: La borne inférieure.
            upper: La borne supérieure.
        """
        limitsChanged: ClassVar[Signal]
        """Émis quand les limites changent, avant les signaux des bornes qu'elles déplacent.

        Args:
            minimum: La nouvelle limite inférieure.
            maximum: La nouvelle limite supérieure.
        """
    else:
        @property
        @abstractmethod
        def lowerValueChanged(self) -> SignalInstance:
            """Le signal de la borne inférieure, que déclare chaque classe concrète."""

        @property
        @abstractmethod
        def upperValueChanged(self) -> SignalInstance:
            """Le signal de la borne supérieure, que déclare chaque classe concrète."""

        @property
        @abstractmethod
        def rangeChanged(self) -> SignalInstance:
            """Le signal de l'intervalle choisi, que déclare chaque classe concrète."""

        @property
        @abstractmethod
        def limitsChanged(self) -> SignalInstance:
            """Le signal des limites, que déclare chaque classe concrète."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une boîte dont l'intervalle choisi couvre toutes les limites.

        Args:
            parent: Le widget parent.
        """
        super().__init__(parent)
        self.__minimum: int = 0                       # everything below is counted in steps
        self.__maximum: int = self._DefaultStepCount
        self.__lower: int = self.__minimum
        self.__upper: int = self.__maximum
        self.__requestedSingleStep: T = cast(T, 1)    # 1 or 1.0, as QSpinBox and QDoubleSpinBox
        self.__overlapAllowed: bool = True
        self.__collisionMode: QAbstractRangeSlider.CollisionMode = QAbstractRangeSlider.CollisionMode.Blocking
        self.__currentSection: QAbstractRangeSpinBox.Section = QAbstractRangeSpinBox.Section.Lower
        self.__prefix: str = ""
        self.__suffix: str = ""
        self.__format: QIntervalFormat = QIntervalFormat()
        self.__freeEntryEnabled: bool = True
        self.__freeEntry: bool = False                # the text was replaced whole: any notation, until committed
        self.__trackVisible: bool = True
        self.__typing: bool = False                   # the range follows typed text: do not rewrite it
        self.__refreshing: bool = False               # the text or the cursor is moved by the widget itself
        self.__wheelRemainder: int = 0
        self.__track: QAbstractRangeSpinBox._Track = QAbstractRangeSpinBox._Track(self)

        edit = self.lineEdit()
        edit.textEdited.connect(self.__applyTypedText)
        edit.textChanged.connect(self.textChanged)
        edit.cursorPositionChanged.connect(self.__followCursor)
        self.editingFinished.connect(self.interpretText)
        self.__refreshText()

    # ================================================================== limits

    def minimum(self) -> T:
        """La limite inférieure, le plus petit nombre que peut prendre une borne.

        Par défaut : ``0``, comme dans `QSpinBox` et `QDoubleSpinBox`.
        """
        return self._fromBase(self.__minimum)

    # Slots typed `object`: the slot is shared by the int and the float subclasses.
    @Slot(object)
    def setMinimum(self, minimum: T) -> None:
        """Fixe la limite inférieure, en montant la limite supérieure au besoin.

        Comme `QSpinBox.setMinimum` : si *minimum* dépasse le maximum, le maximum le rejoint.

        Args:
            minimum: La nouvelle limite inférieure.

        Raises:
            TypeError: Si *minimum* n'est pas un nombre accepté par la boîte.
            ValueError: Si *minimum* est infini ou NaN.
        """
        self.setLimits(minimum, max(self.maximum(), minimum))

    def maximum(self) -> T:
        """La limite supérieure, le plus grand nombre que peut prendre une borne.

        Par défaut : ``99`` pour `QRangeSpinBox` et ``99.99`` pour `QRealRangeSpinBox`, comme
        dans `QSpinBox` et `QDoubleSpinBox`.
        """
        return self._fromBase(self.__maximum)

    @Slot(object)
    def setMaximum(self, maximum: T) -> None:
        """Fixe la limite supérieure, en descendant la limite inférieure au besoin.

        Comme `QSpinBox.setMaximum` : si *maximum* passe sous le minimum, le minimum le rejoint.

        Args:
            maximum: La nouvelle limite supérieure.

        Raises:
            TypeError: Si *maximum* n'est pas un nombre accepté par la boîte.
            ValueError: Si *maximum* est infini ou NaN.
        """
        self.setLimits(min(self.minimum(), maximum), maximum)

    def limits(self) -> tuple[T, T]:
        """Les limites, l'intervalle possible, sous la forme ``(minimum, maximum)``.

        Par défaut : ``(0, 99)`` pour `QRangeSpinBox` et ``(0.0, 99.99)`` pour
        `QRealRangeSpinBox`.
        """
        return self.minimum(), self.maximum()

    @Slot(object, object)
    def setLimits(self, minimum: T, maximum: T) -> None:
        """Fixe les deux limites, puis ramène l'intervalle choisi à l'intérieur.

        Un *maximum* plus petit que *minimum* prend la valeur de *minimum*. `limitsChanged`
        est émis, puis les signaux des bornes qui ont changé.

        Args:
            minimum: La nouvelle limite inférieure.
            maximum: La nouvelle limite supérieure.

        Raises:
            TypeError: Si une limite n'est pas un nombre accepté par la boîte.
            ValueError: Si une limite est infinie ou NaN.
        """
        lo = self._toBase(minimum)
        hi = max(lo, self._toBase(maximum))

        def change() -> None:
            self.__minimum, self.__maximum = lo, hi
            self.__lower, self.__upper = self.__resolved(None, self.__lower, self.__upper)

        self._applyAndReport(change)

    # =================================================================== range

    def lowerValue(self) -> T:
        """La borne inférieure de l'intervalle choisi.

        Par défaut : la limite inférieure, ``0``.
        """
        return self._fromBase(self.__lower)

    @Slot(object)
    def setLowerValue(self, lower: T) -> None:
        """Déplace la borne inférieure vers *lower*, selon le mode de collision.

        La borne s'arrête aux limites. Si elle rencontre la borne supérieure, elle s'arrête
        contre elle (``Blocking``) ou la pousse (``Pushing``) : voir `collisionMode`.

        Args:
            lower: La borne inférieure visée.

        Raises:
            TypeError: Si *lower* n'est pas un nombre accepté par la boîte.
            ValueError: Si *lower* est infini ou NaN.
        """
        self.__moveTo(QAbstractRangeSpinBox.Section.Lower, self._toBase(lower))

    def upperValue(self) -> T:
        """La borne supérieure de l'intervalle choisi.

        Par défaut : la limite supérieure, ``99`` ou ``99.99``.
        """
        return self._fromBase(self.__upper)

    @Slot(object)
    def setUpperValue(self, upper: T) -> None:
        """Déplace la borne supérieure vers *upper*, selon le mode de collision.

        La borne s'arrête aux limites. Si elle rencontre la borne inférieure, elle s'arrête
        contre elle (``Blocking``) ou la pousse (``Pushing``) : voir `collisionMode`.

        Args:
            upper: La borne supérieure visée.

        Raises:
            TypeError: Si *upper* n'est pas un nombre accepté par la boîte.
            ValueError: Si *upper* est infini ou NaN.
        """
        self.__moveTo(QAbstractRangeSpinBox.Section.Upper, self._toBase(upper))

    def range(self) -> tuple[T, T]:
        """L'intervalle choisi, sous la forme ``(lowerValue, upperValue)``.

        Par défaut : les limites entières, ``(0, 99)`` ou ``(0.0, 99.99)``.
        """
        return self.lowerValue(), self.upperValue()

    @Slot(object, object)
    def setRange(self, lower: T, upper: T) -> None:
        """Fixe les deux bornes d'un coup, triées puis ramenées dans les limites.

        Le mode de collision ne joue pas ici. Si l'égalité des bornes est interdite et que
        les bornes se touchent, la borne supérieure monte d'un pas, ou la borne inférieure
        descend s'il n'y a plus de place. `rangeChanged` n'est émis qu'une fois.

        Args:
            lower: La première borne.
            upper: La seconde borne. Elle peut être plus petite que *lower*.

        Raises:
            TypeError: Si une borne n'est pas un nombre accepté par la boîte.
            ValueError: Si une borne est infinie ou NaN.
        """
        lo, up = self.__resolved(None, self._toBase(lower), self._toBase(upper))
        self._applyAndReport(lambda: self.__setBoth(lo, up))

    # ========================================================== whole interval

    def length(self) -> T:
        """La longueur de l'intervalle choisi, ``upperValue - lowerValue``.

        Elle est calculée en pas entiers : exacte, sans erreur d'arrondi, même pour des réels.

        Par défaut : la longueur des limites, ``99`` ou ``99.99``.
        """
        return self._fromBase(self.__upper - self.__lower)

    @Slot(object)
    def setLength(self, length: T) -> None:
        """Change la longueur de l'intervalle choisi, à borne inférieure constante.

        Comme `QLineF.setLength`. La longueur s'arrête à ``maximum - lowerValue``. Elle ne
        descend pas sous ``0``, ni sous un pas si l'égalité des bornes est interdite.

        Args:
            length: La longueur visée.

        Raises:
            TypeError: Si *length* n'est pas un nombre accepté par la boîte.
            ValueError: Si *length* est infini ou NaN.
        """
        self.__applyBounds(self.__rules().with_length(self.__lower, self.__upper, self._toBase(length)))

    @Slot(int)
    def widenBy(self, steps: int) -> None:
        """Écarte chaque borne de *steps* pas simples, à centre constant.

        Un nombre négatif rapproche les bornes. En s'écartant, les deux bornes s'arrêtent
        ensemble dès que l'une touche sa limite. En se rapprochant, elles s'arrêtent à la plus
        petite longueur permise qui garde le centre.

        Args:
            steps: Le nombre de pas simples dont chaque borne s'éloigne du centre.
        """
        self.__applyBounds(self.__rules().widened(self.__lower, self.__upper, steps * self.__baseSingleStep()))

    def center(self) -> float:
        """Rend le centre de l'intervalle choisi.

        C'est un `float`, même pour `QRangeSpinBox`, car il peut tomber entre deux pas :
        ``3.5`` pour ``[2, 5]``.
        """
        return (self.__lower + self.__upper) / 2 / 10 ** self._stepDecimals()

    @Slot(float)
    def moveCenter(self, center: float) -> None:
        """Déplace tout l'intervalle pour que son centre soit au plus près de *center*.

        Comme `QRect.moveCenter`, la longueur ne change pas. La borne inférieure qui en
        découle est arrondie au pas, une égalité en s'éloignant de zéro. L'intervalle s'arrête
        contre une limite.

        Args:
            center: Le centre visé, un `int` ou un `float`.

        Raises:
            TypeError: Si *center* n'est ni un `int` ni un `float`, ou si c'est un `bool`.
            ValueError: Si *center* est infini ou NaN.
        """
        self.__applyBounds(self.__rules().centered_on(self.__lower, self.__upper, center, self._stepDecimals()))

    @Slot(object)
    def moveLowerValue(self, lower: T) -> None:
        """Déplace tout l'intervalle pour que sa borne inférieure soit *lower*.

        Comme `QRect.moveLeft`, la longueur ne change pas. L'intervalle s'arrête contre une
        limite.

        Args:
            lower: La borne inférieure visée.

        Raises:
            TypeError: Si *lower* n'est pas un nombre accepté par la boîte.
            ValueError: Si *lower* est infini ou NaN.
        """
        self.__applyBounds(self.__rules().moved_to(self.__lower, self.__upper, self._toBase(lower)))

    @Slot(object)
    def moveUpperValue(self, upper: T) -> None:
        """Déplace tout l'intervalle pour que sa borne supérieure soit *upper*.

        Comme `QRect.moveRight`, la longueur ne change pas. L'intervalle s'arrête contre une
        limite.

        Args:
            upper: La borne supérieure visée.

        Raises:
            TypeError: Si *upper* n'est pas un nombre accepté par la boîte.
            ValueError: Si *upper* est infini ou NaN.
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

    # =================================================================== steps

    def resolution(self) -> T:
        """Rend la taille d'un pas, la plus petite distance entre deux valeurs.

        Elle vaut ``1`` pour `QRangeSpinBox`, et ``10**-decimals`` pour `QRealRangeSpinBox`.
        """
        return self._fromBase(1)

    def singleStep(self) -> T:
        """Le pas simple, dont avancent les flèches, les boutons et la molette.

        Il est arrondi au pas (`resolution`) et vaut au moins un pas. Un pas simple négatif est
        pris en valeur absolue.

        Par défaut : ``1``, ou ``1.0``, comme dans `QSpinBox` et `QDoubleSpinBox`.
        """
        return self._fromBase(self.__baseSingleStep())

    @Slot(object)
    def setSingleStep(self, step: T) -> None:
        """Fixe le pas simple.

        Args:
            step: Le nouveau pas simple.

        Raises:
            TypeError: Si *step* n'est pas un nombre accepté par la boîte.
            ValueError: Si *step* est infini ou NaN.
        """
        self._toBase(step)
        self.__requestedSingleStep = step
        self.update()

    # ===================================================================== text

    def prefix(self) -> str:
        """Le texte placé avant l'intervalle, comme ``x ∈``.

        Par défaut : vide.
        """
        return self.__prefix

    @Slot(str)
    def setPrefix(self, prefix: str) -> None:
        self.__prefix = prefix
        self.__refreshText()
        self.updateGeometry()

    def suffix(self) -> str:
        """Le texte placé après l'intervalle, souvent une unité, comme ``cm``.

        Par défaut : vide.
        """
        return self.__suffix

    @Slot(str)
    def setSuffix(self, suffix: str) -> None:
        self.__suffix = suffix
        self.__refreshText()
        self.updateGeometry()

    def intervalFormat(self) -> QIntervalFormat:
        """Le format de l'intervalle : ses délimiteurs et son séparateur.

        La boîte rend une copie. Pour changer la notation, on modifie la copie, puis on la
        redonne à `setIntervalFormat`.

        Par défaut : un `QIntervalFormat` construit sans argument, qui écrit ``[a, b]`` avec le
        séparateur automatique.
        """
        return copy.copy(self.__format)

    @Slot(QIntervalFormat)
    def setIntervalFormat(self, intervalFormat: QIntervalFormat) -> None:
        """Fixe le format de l'intervalle et réécrit le champ.

        La boîte garde une copie de *intervalFormat* : le modifier ensuite ne change pas le
        champ. Si la langue du widget change plus tard et rend le séparateur ambigu, le
        séparateur automatique le remplace (voir `QIntervalFormat.separatorFor`).

        Args:
            intervalFormat: Le nouveau format.

        Raises:
            ValueError: Si le séparateur contient la marque décimale de la langue du widget.
        """
        if not intervalFormat.isValidFor(self.locale()):
            raise ValueError(f"The separator {intervalFormat.separator()!r} contains the decimal point of "
                             f"the locale {self.locale().name()}.")
        self.__format = copy.copy(intervalFormat)
        self.__refreshText()
        self.updateGeometry()

    def cleanText(self) -> str:
        """Rend le texte du champ sans le préfixe, le suffixe ni les espaces qui l'entourent.

        Comme `QSpinBox.cleanText` : ``x ∈ [5.00, 15.00] cm`` donne ``[5.00, 15.00]``.
        """
        text = self.text()
        if self.__prefix and text.startswith(self.__prefix):
            text = text[len(self.__prefix):]
        if self.__suffix and text.endswith(self.__suffix):
            text = text[:-len(self.__suffix)]
        return text.strip()

    def textFromRange(self, lower: T, upper: T) -> str:
        """Écrit un intervalle dans le format et la langue du widget, sans préfixe ni suffixe.

        Comme `QSpinBox.textFromValue`, elle ne rend que l'intervalle : ``[5.00, 15.00]``. Le
        champ ajoute le préfixe et le suffixe autour de ce texte.

        Args:
            lower: La première borne.
            upper: La seconde borne.

        Returns:
            Le texte de l'intervalle, sans préfixe ni suffixe.
        """
        return self.__format.toString(self.textFromValue(lower), self.textFromValue(upper), self.locale())

    def rangeFromText(self, text: str) -> tuple[T, T] | None:
        """Lit un intervalle écrit dans le format ou dans une notation de la saisie libre.

        Le préfixe et le suffixe sont facultatifs. La notation ``c ± h`` donne
        ``(c - |h|, c + |h|)``.

        Args:
            text: Le texte à lire.

        Returns:
            Les deux bornes, dans l'ordre du texte, sans arrondi ni retour dans les limites. Ou
            ``None`` si le texte ne se lit pas.
        """
        parts = self.__structuredParts(text) or self.__freeParts(text)
        if parts is None:
            return None
        first, second = self.valueFromText(parts.lower.strip()), self.valueFromText(parts.upper.strip())
        if first is None or second is None:
            return None
        if parts.centered:
            return cast(tuple[T, T], (first - abs(second), first + abs(second)))
        return first, second

    @abstractmethod
    def textFromValue(self, value: T) -> str:
        """Écrit un nombre dans la langue du widget, comme le champ l'affiche.

        Chaque classe concrète la fournit.

        Args:
            value: Le nombre à écrire.

        Returns:
            Le texte du nombre, sans préfixe ni suffixe.
        """

    @abstractmethod
    def valueFromText(self, text: str) -> T | None:
        """Lit un nombre écrit dans la langue du widget, ou avec un point décimal.

        Chaque classe concrète la fournit.

        Args:
            text: Le texte d'un seul nombre.

        Returns:
            Le nombre, ou ``None`` si le texte ne se lit pas.
        """

    @override
    @Slot()
    def interpretText(self) -> None:
        """Applique le texte du champ, puis le réécrit dans le format.

        Cela referme la saisie libre. Un texte qui ne se lit pas est remplacé par l'intervalle
        choisi. La boîte appelle cette fonction à Entrée et à la perte du focus.
        """
        parsed = self.rangeFromText(self.text())
        self.__freeEntry = False
        if parsed is not None:
            self.setRange(*parsed)
        self.__refreshText()

    @override
    def validate(self, input: str, pos: int, /) -> tuple[QValidator.State, str, int]:
        """Juge un texte en cours de frappe.

        En édition structurée, une frappe qui touche au préfixe, aux délimiteurs, au
        séparateur ou au suffixe est refusée, comme un caractère qui ne peut pas faire partie
        d'un nombre. En saisie libre, tout caractère d'une notation acceptée passe.

        Args:
            input: Le texte à juger.
            pos: La position du curseur de texte.

        Returns:
            Le triplet ``(état, texte, position)``, le texte et la position inchangés. L'état
            vaut ``Acceptable`` pour un intervalle lisible et dans les limites,
            ``Intermediate`` pour un texte incomplet ou hors des limites, ``Invalid`` pour un
            texte refusé.
        """
        State = QValidator.State
        if self.__freeEntry:
            return self.__judgeFreeText(input), input, pos
        parts = self.__structuredParts(input)
        if parts is None:
            return State.Invalid, input, pos
        locale = self.locale()
        if not all(QIntervalFormat.isNumberCharacter(c, locale) for c in parts.lower + parts.upper):
            return State.Invalid, input, pos
        return self.__judgeRange(self.rangeFromText(input)), input, pos

    def isFreeEntryEnabled(self) -> bool:
        """Vrai si remplacer tout le texte ouvre la saisie libre.

        Faux, l'édition reste strictement structurée.

        Par défaut : ``True``.
        """
        return self.__freeEntryEnabled

    @Slot(bool)
    def setFreeEntryEnabled(self, enabled: bool) -> None:
        """Permet ou coupe la saisie libre.

        Couper une saisie libre ouverte la referme comme Entrée : le texte est lu, puis réécrit
        dans le format (`interpretText`).

        Args:
            enabled: ``True`` pour la permettre.
        """
        self.__freeEntryEnabled = enabled
        if not enabled and self.__freeEntry:
            self.interpretText()

    # ================================================================ sections

    def currentSection(self) -> Section:
        """La section courante, la borne que les flèches et les boutons font avancer.

        Elle suit le curseur de texte, et la molette la change pour la borne sous le pointeur.

        Par défaut : `Section.Lower`.
        """
        return self.__currentSection

    @Slot(Section)
    def setCurrentSection(self, section: Section) -> None:
        """Choisit la section courante et sélectionne le texte de sa borne.

        Args:
            section: La nouvelle section courante.
        """
        self.__currentSection = section
        self.__selectSection(section)
        self.update()

    # ==================================================================== track

    def isTrackVisible(self) -> bool:
        """Vrai si la piste, qui situe l'intervalle choisi dans les limites, est affichée.

        Par défaut : ``True``.
        """
        return self.__trackVisible

    @Slot(bool)
    def setTrackVisible(self, visible: bool) -> None:
        self.__trackVisible = visible
        self.__track.setVisible(visible)

    # =============================================================== collision

    def overlapAllowed(self) -> bool:
        """Vrai si les deux bornes peuvent porter la même valeur.

        Faux, un pas au moins les sépare, sauf si les limites sont réduites à un point.

        Par défaut : ``True``.
        """
        return self.__overlapAllowed

    @Slot(bool)
    def setOverlapAllowed(self, allowed: bool) -> None:
        """Permet ou interdit l'égalité des deux bornes.

        Si l'égalité devient interdite alors que les bornes se touchent, la borne supérieure
        monte d'un pas, ou la borne inférieure descend s'il n'y a plus de place.

        Args:
            allowed: Vrai pour permettre l'égalité.
        """
        def change() -> None:
            self.__overlapAllowed = allowed
            self.__lower, self.__upper = self.__resolved(None, self.__lower, self.__upper)

        self._applyAndReport(change)

    def collisionMode(self) -> CollisionMode:
        """Ce que fait une borne qui rencontre l'autre : s'arrêter contre elle, ou la pousser.

        Le mode vaut pour `setLowerValue`, `setUpperValue`, les flèches et la molette, mais pas
        pour `setRange`.

        Par défaut : ``CollisionMode.Blocking``.
        """
        return self.__collisionMode

    @Slot(CollisionMode)
    def setCollisionMode(self, mode: CollisionMode) -> None:
        self.__collisionMode = mode
        self.update()

    # ===================================================================== size

    @override
    def sizeHint(self) -> QSize:
        """Rend la taille recommandée, assez large pour l'intervalle le plus long à écrire.

        La largeur est celle de la plus large des deux limites, écrite aux deux bornes, avec le
        préfixe et le suffixe.
        """
        self.ensurePolished()
        metrics = self.fontMetrics()
        widest = max((self.textFromValue(value) for value in self.limits()), key=metrics.horizontalAdvance)
        text = f"{self.__prefix}{self.__format.toString(widest, widest, self.locale())}{self.__suffix} "
        size = QSize(metrics.horizontalAdvance(text) + 2, self.lineEdit().sizeHint().height())  # +2: the cursor
        option = QStyleOptionSpinBox()
        self.initStyleOption(option)
        return self.style().sizeFromContents(QStyle.ContentsType.CT_SpinBox, option, size, self)

    @override
    def minimumSizeHint(self) -> QSize:
        """Rend la taille minimale recommandée : la taille recommandée, pour que tout l'intervalle reste lisible."""
        return self.sizeHint()

    # ================================================================== events

    @override
    def stepBy(self, steps: int) -> None:
        """Fait avancer la section courante de *steps* pas simples.

        Un texte modifié au clavier est d'abord appliqué. La borne avance selon le mode de
        collision, et son texte reste sélectionné.

        Args:
            steps: Le nombre de pas simples, négatif pour reculer.
        """
        if self.__textWasEdited():
            self.interpretText()
        section = self.__currentSection
        self.__step(section, steps * self.__baseSingleStep())
        self.__selectSection(section)

    @override
    def stepEnabled(self) -> QAbstractSpinBox.StepEnabledFlag:
        Flag = QAbstractSpinBox.StepEnabledFlag
        if self.isReadOnly():
            return Flag.StepNone
        rules = self.__rules()
        pushing, gap = rules.pushing, rules.gap
        if self.__currentSection == QAbstractRangeSpinBox.Section.Lower:
            up = self.__lower < (self.__maximum - gap if pushing else self.__upper - gap)
            down = self.__lower > self.__minimum
        else:
            up = self.__upper < self.__maximum
            down = self.__upper > (self.__minimum + gap if pushing else self.__lower + gap)
        flags = Flag.StepNone
        if up:
            flags |= Flag.StepUpEnabled
        if down:
            flags |= Flag.StepDownEnabled
        return flags

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        steps = self._KeySteps.get(event.key())
        modifiers = event.modifiers()
        widen = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        if steps is not None and not self.isReadOnly() and (widen or self.__isAllSelected()):
            if abs(steps) == 1 and modifiers & self.__stepModifier():
                steps *= 10             # as QAbstractSpinBox: the step modifier multiplies an arrow, not a page
            self.__moveWholeInterval(steps, widen)
            event.accept()
            return
        if not self.__freeEntry and not self.isReadOnly():
            if self.__freeEntryEnabled and self.__replacesAllText(event):
                self.__freeEntry = True
            elif self.__jumpsToUpper(event):
                self.interpretText()
                self.setCurrentSection(QAbstractRangeSpinBox.Section.Upper)
                event.accept()
                return
        super().keyPressEvent(event)

    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.angleDelta().x()
        if self.isReadOnly() or delta == 0 or self.__minimum == self.__maximum:
            event.ignore()
            return
        event.accept()
        self.__wheelRemainder += -delta if event.inverted() else delta
        notches = int(self.__wheelRemainder / self._WheelNotch)
        if notches == 0:
            return
        self.__wheelRemainder -= notches * self._WheelNotch
        modifiers = event.modifiers()
        if modifiers & self.__stepModifier():
            notches *= 10
        widen = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        if widen or self.__isAllSelected():
            self.__moveWholeInterval(notches, widen)
            return
        if self.__textWasEdited():
            self.interpretText()
        section = self.__sectionAtPoint(event.position().toPoint())
        self.__currentSection = section
        self.__step(section, notches * self.__baseSingleStep())
        self.__selectSection(section)

    @override
    def focusInEvent(self, event: QFocusEvent) -> None:
        super().focusInEvent(event)
        if event.reason() == Qt.FocusReason.TabFocusReason:
            self.setCurrentSection(QAbstractRangeSpinBox.Section.Lower)
        elif event.reason() == Qt.FocusReason.BacktabFocusReason:
            self.setCurrentSection(QAbstractRangeSpinBox.Section.Upper)

    @override
    def focusNextPrevChild(self, next: bool) -> bool:
        """Fait passer Tab d'une borne à l'autre avant de quitter le widget.

        Comme dans `QDateTimeEdit`, Tab va de la borne inférieure à la borne supérieure, et
        Maj+Tab revient. Le texte modifié au clavier est appliqué au passage.

        Args:
            next: Vrai pour Tab, faux pour Maj+Tab.

        Returns:
            ``True`` si le focus a trouvé où aller, comme avec `QWidget.focusNextPrevChild`.
        """
        Section = QAbstractRangeSpinBox.Section
        target = Section.Upper if next else Section.Lower
        if self.hasFocus() and self.__currentSection != target:
            self.interpretText()
            self.setCurrentSection(target)
            return True
        return super().focusNextPrevChild(next)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self.__placeTrack()

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        kind = event.type()
        if kind == QEvent.Type.LocaleChange:
            self.__refreshText()
            self.updateGeometry()
        elif kind in (QEvent.Type.FontChange, QEvent.Type.StyleChange):
            self.updateGeometry()
            self.__placeTrack()
        elif kind in (QEvent.Type.EnabledChange, QEvent.Type.PaletteChange):
            self.__track.update()

    # ================================================================ protected

    _DefaultStepCount: ClassVar[int] = 99   # initial limits, in steps: [0, 99], as QSpinBox
    _WheelNotch: Final[int] = 120           # eighths of a degree for one notch of a wheel
    _TrackHeight: Final[int] = 2
    _KeySteps: Final[dict[int, int]] = {   # QKeyEvent.key() is an int
        Qt.Key.Key_Up.value: 1, Qt.Key.Key_Down.value: -1, Qt.Key.Key_PageUp.value: 10, Qt.Key.Key_PageDown.value: -10,
    }

    @abstractmethod
    def _toBase(self, value: T) -> int:
        """Convertit un nombre de la boîte en un nombre entier de pas, sans le ramener dans les limites.

        Chaque classe concrète la fournit. La conversion valide son argument : toutes les
        fonctions qui reçoivent un nombre passent par elle.

        Args:
            value: Le nombre à convertir.

        Returns:
            Le nombre de pas, arrondi au besoin.

        Raises:
            TypeError: Si *value* n'est pas un nombre accepté par la boîte.
            ValueError: Si *value* est infini ou NaN.
        """

    @abstractmethod
    def _fromBase(self, steps: int) -> T:
        """Convertit un nombre entier de pas en un nombre de la boîte.

        Chaque classe concrète la fournit.

        Args:
            steps: Le nombre de pas.

        Returns:
            Le nombre, un `int` ou un `float` selon la classe concrète.
        """

    def _stepDecimals(self) -> int:
        """Rend le nombre de décimales d'un pas.

        La base rend ``0``, pour des entiers. `QRealRangeSpinBox` la redéfinit.
        """
        return 0

    def _trackSpan(self) -> tuple[float, float] | None:
        """Rend la place de l'intervalle choisi dans les limites, que dessine la piste.

        Returns:
            Le début et la fin de l'intervalle choisi, en fractions des limites, de ``0`` à
            ``1``. Ou ``None`` si les limites sont réduites à un point.
        """
        width = self.__maximum - self.__minimum
        if width == 0:
            return None
        return (self.__lower - self.__minimum) / width, (self.__upper - self.__minimum) / width

    def _applyAndReport(self, change: Callable[[], object], announce: Callable[[], object] | None = None) -> None:
        """Applique *change*, réécrit le champ, puis émet les signaux de ce qui a changé.

        Les signaux suivent l'ordre de toute la famille : `limitsChanged`, puis
        `lowerValueChanged` et `upperValueChanged`, puis `rangeChanged`. Une classe dérivée
        passe par cette fonction pour toute modification de l'état qui touche les limites ou
        les bornes.

        Args:
            change: La modification de l'état. Si elle lève une exception, rien n'est émis.
            announce: Appelée après la modification, avant `limitsChanged` et les signaux des
                bornes. `QRealRangeSpinBox` s'en sert pour émettre
                `QRealRangeSpinBox.decimalsChanged` en premier.
        """
        oldLimits, oldRange = self.limits(), self.range()
        change()
        if not self.__typing:
            self.__refreshText()
        self.__track.update()
        self.update()
        newLimits, newRange = self.limits(), self.range()
        if announce is not None:
            announce()
        if newLimits != oldLimits:
            self.updateGeometry()
            self.limitsChanged.emit(*newLimits)
        if newRange[0] != oldRange[0]:
            self.lowerValueChanged.emit(newRange[0])
        if newRange[1] != oldRange[1]:
            self.upperValueChanged.emit(newRange[1])
        if newRange != oldRange:
            self.rangeChanged.emit(*newRange)

    def _rebase(self, change: Callable[[], object], announce: Callable[[], object] | None = None) -> None:
        """Change la conversion entre nombres et pas, en gardant les limites et l'intervalle choisi.

        Les limites et les bornes sont lues avant le changement, puis reconverties après,
        arrondies au besoin. Les signaux de ce qui a changé sont émis comme par
        `_applyAndReport`.

        Args:
            change: Modifie ce dont `_toBase` et `_fromBase` dépendent.
            announce: Appelée avant les autres signaux, comme dans `_applyAndReport`.
        """
        minimum, maximum, lower, upper = self.minimum(), self.maximum(), self.lowerValue(), self.upperValue()

        def apply() -> None:
            change()
            self.__minimum = self._toBase(minimum)
            self.__maximum = max(self.__minimum, self._toBase(maximum))
            self.__lower, self.__upper = self.__resolved(None, self._toBase(lower), self._toBase(upper))

        self._applyAndReport(apply, announce)
        self.updateGeometry()

    # ================================================================== private

    class _Track(QWidget):
        """La piste : une ligne fine qui situe l'intervalle choisi dans les limites.

        Posée sur le champ de texte, elle laisse passer la souris.
        """

        def __init__(self, spinBox: QAbstractRangeSpinBox[Any]) -> None:
            super().__init__(spinBox)
            self.__spinBox: QAbstractRangeSpinBox[Any] = spinBox
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        @override
        def paintEvent(self, event: QPaintEvent) -> None:
            spinBox = self.__spinBox
            palette = spinBox.palette()
            group = QPalette.ColorGroup.Active if spinBox.isEnabled() else QPalette.ColorGroup.Disabled
            painter = QPainter(self)
            area = self.rect()
            rail = palette.color(group, QPalette.ColorRole.Text)
            rail.setAlpha(self._RailAlpha)      # a faint rail reads in light and dark themes alike
            painter.fillRect(QRect(area.left(), area.bottom(), area.width(), 1), rail)
            span = spinBox._trackSpan()
            if span is None:
                return
            start, stop = span
            if spinBox.isRightToLeft():
                start, stop = 1 - stop, 1 - start
            left = area.left() + round(start * area.width())
            width = max(self._MinSegment, round(stop * area.width()) - round(start * area.width()))
            left = min(left, area.right() - width + 1)
            painter.fillRect(QRect(left, area.top(), width, area.height()),
                             palette.color(group, QPalette.ColorRole.Accent))

        _MinSegment: Final[int] = 2         # an empty interval still shows where it is
        _RailAlpha: Final[int] = 70

    def __refreshText(self) -> None:
        """Réécrit le champ d'après l'intervalle choisi, puis sélectionne la section courante si la boîte a le focus."""
        self.__refreshing = True
        try:
            edit = self.lineEdit()
            edit.setText(self.__fieldText())
            # setText leaves the cursor after the suffix: a click there would not move it, and
            # nothing would bring it back into a section. It waits at the end of the upper bound.
            parts = self.__structuredParts(edit.text())
            if parts is not None:
                edit.setCursorPosition(parts.upperSpan[1])
        finally:
            self.__refreshing = False
        if self.hasFocus():
            self.__selectSection(self.__currentSection)

    def __fieldText(self) -> str:
        """Le texte du champ pour l'intervalle choisi : préfixe, intervalle, puis suffixe."""
        return f"{self.__prefix}{self.textFromRange(self.lowerValue(), self.upperValue())}{self.__suffix}"

    def __stepModifier(self) -> Qt.KeyboardModifier:
        """Le modificateur qui fait compter dix pas simples au lieu d'un, fixé par le style pour `QAbstractSpinBox`."""
        return Qt.KeyboardModifier(self.style().styleHint(QStyle.StyleHint.SH_SpinBox_StepModifier))

    def __isAllSelected(self) -> bool:
        """Vrai si la sélection du champ couvre tout son texte, qui n'est pas vide."""
        edit = self.lineEdit()
        return edit.hasSelectedText() and len(edit.selectedText()) == len(edit.text())

    def __moveWholeInterval(self, steps: int, widen: bool) -> None:
        """Élargit l'intervalle choisi (`widenBy`) ou le déplace (`shiftBy`) de *steps* pas simples.

        Un texte modifié au clavier est d'abord appliqué. Tout le texte reste sélectionné s'il
        l'était. Sinon, la section courante est sélectionnée.
        """
        whole = self.__isAllSelected()
        if self.__textWasEdited():
            self.interpretText()
        if widen:
            self.widenBy(steps)
        else:
            self.shiftBy(steps)
        if whole:
            self.__refreshing = True
            try:
                self.lineEdit().selectAll()
            finally:
                self.__refreshing = False
        else:
            self.__selectSection(self.__currentSection)

    def __textWasEdited(self) -> bool:
        """Vrai si le texte du champ n'est plus celui de l'intervalle choisi : il a été modifié sans être appliqué."""
        return self.text() != self.__fieldText()

    def __replacesAllText(self, event: QKeyEvent) -> bool:
        """Vrai si une frappe remplace tout le texte : taper, coller ou effacer quand tout est sélectionné."""
        edit = self.lineEdit()
        if not edit.hasSelectedText() or len(edit.selectedText()) != len(edit.text()):
            return False
        if event.matches(QKeySequence.StandardKey.Paste):
            return True
        if event.key() in (Qt.Key.Key_Backspace.value, Qt.Key.Key_Delete.value):
            return True
        commands = (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier
                    | Qt.KeyboardModifier.MetaModifier)
        return bool(event.text()) and event.text().isprintable() and not event.modifiers() & commands

    def __jumpsToUpper(self, event: QKeyEvent) -> bool:
        """Vrai si une frappe tape le séparateur alors que la section courante est la borne inférieure.

        Seul compte le premier caractère visible du séparateur : ``,`` pour ``", "``.
        """
        mark = self.__format.separatorFor(self.locale()).strip()[:1]
        return bool(mark) and event.text() == mark and self.__currentSection == QAbstractRangeSpinBox.Section.Lower

    def __judgeRange(self, parsed: tuple[T, T] | None) -> QValidator.State:
        """Juge l'intervalle *parsed*, lu dans le texte du champ, pour la validation.

        ``Acceptable`` si ses deux nombres se convertissent en pas et tombent dans les limites,
        dans un ordre quelconque. ``Intermediate`` sinon. ``None``, un texte qui ne se lit pas,
        donne aussi ``Intermediate``.
        """
        State = QValidator.State
        if parsed is None:
            return State.Intermediate
        try:
            lo, hi = sorted(self._toBase(value) for value in parsed)
        except (TypeError, ValueError):
            return State.Intermediate
        return State.Acceptable if self.__minimum <= lo and hi <= self.__maximum else State.Intermediate

    def __judgeFreeText(self, text: str) -> QValidator.State:
        """Juge un texte tapé en saisie libre, pour la validation.

        Un texte qui se lit comme un intervalle est jugé par `__judgeRange`. Sinon, il vaut
        ``Intermediate`` s'il n'a que des caractères d'une saisie possible : chiffres, signes,
        délimiteurs, séparateur, préfixe et suffixe. Un autre caractère le rend ``Invalid``.
        """
        parsed = self.rangeFromText(text)
        if parsed is not None:
            return self.__judgeRange(parsed)
        locale = self.locale()
        allowed = set(" \t;…[]()/±") | set(self.__prefix) | set(self.__suffix) | set(
            self.__format.openingDelimiter()) | set(self.__format.closingDelimiter()) | set(
            self.__format.separatorFor(locale))
        if all(c in allowed or QIntervalFormat.isNumberCharacter(c, locale) for c in text):
            return QValidator.State.Intermediate
        return QValidator.State.Invalid

    @Slot(str)
    def __applyTypedText(self, text: str) -> None:
        """Applique l'intervalle tapé dans le champ, si le suivi du clavier est actif.

        Un texte hors du format ouvre la saisie libre, si elle est permise : c'est un intervalle
        collé par le menu contextuel. Le texte n'est appliqué que s'il est valide et se lit comme
        un intervalle.
        """
        if self.__structuredParts(text) is None and self.__freeEntryEnabled:
            self.__freeEntry = True     # a whole interval pasted by the context menu
        if not self.keyboardTracking() or self.validate(text, 0)[0] != QValidator.State.Acceptable:
            return
        parsed = self.rangeFromText(text)
        if parsed is None:
            return
        self.__typing = True
        try:
            self.setRange(*parsed)
        finally:
            self.__typing = False

    @Slot(int, int)
    def __followCursor(self, old: int, new: int) -> None:
        """Garde le curseur de texte dans une section, et fait de celle-ci la section courante.

        Le curseur n'est ramené dans la section la plus proche qu'en édition structurée, sans
        sélection. Un déplacement fait par le widget lui-même est ignoré.
        """
        if self.__refreshing:
            return
        edit = self.lineEdit()
        if not self.__freeEntry and not edit.hasSelectedText():
            parts = self.__structuredParts(self.text())
            if parts is not None:
                inside = _nearestInside(new, parts.lowerSpan, parts.upperSpan)
                if inside != new:
                    self.__refreshing = True
                    try:
                        edit.setCursorPosition(inside)
                    finally:
                        self.__refreshing = False
                    new = inside
        self.__currentSection = self.__sectionAt(new)
        self.update()

    def __structuredParts(self, text: str) -> QIntervalFormat.Parts | None:
        """Les deux nombres d'un texte écrit exactement dans le format, avec le préfixe et le suffixe.

        Leur place se compte depuis le début du texte, préfixe compris. ``None`` si le texte ne suit
        pas le format.
        """
        prefix, suffix = self.__prefix, self.__suffix
        if len(text) < len(prefix) + len(suffix) or not text.startswith(prefix) or not text.endswith(suffix):
            return None
        parts = self.__format.structuredParts(text[len(prefix):len(text) - len(suffix)], self.locale())
        return None if parts is None else _shifted(parts, len(prefix))

    def __freeParts(self, text: str) -> QIntervalFormat.Parts | None:
        """Les deux nombres d'un texte dans l'une des notations acceptées, avec ou sans le préfixe et le suffixe.

        Leur place se compte depuis le début du texte, préfixe compris. ``None`` si le texte ne se
        coupe pas en deux.
        """
        start, stop = 0, len(text)
        if self.__prefix and text.startswith(self.__prefix):
            start = len(self.__prefix)
        if self.__suffix and text.endswith(self.__suffix) and stop - len(self.__suffix) >= start:
            stop -= len(self.__suffix)
        parts = self.__format.freeParts(text[start:stop], self.locale())
        return None if parts is None else _shifted(parts, start)

    def __sectionAt(self, position: int) -> Section:
        """La section du champ à la position de texte *position*.

        C'est la borne supérieure à partir du début de son nombre, la borne inférieure avant. Un
        texte qui ne se coupe pas en deux donne la borne inférieure.
        """
        Section = QAbstractRangeSpinBox.Section
        text = self.text()
        parts = self.__structuredParts(text) or self.__freeParts(text)
        if parts is None:
            return Section.Lower
        return Section.Lower if position < parts.upperSpan[0] else Section.Upper

    def __sectionAtPoint(self, point: QPoint) -> Section:
        """La section du champ sous *point*, en coordonnées du widget."""
        edit = self.lineEdit()
        return self.__sectionAt(edit.cursorPositionAt(edit.mapFrom(self, point)))

    def __selectSection(self, section: Section) -> None:
        """Sélectionne dans le champ le nombre de la section *section*.

        Rien ne se passe si le texte ne se coupe pas en deux. Le déplacement du curseur qui en
        résulte est ignoré par `__followCursor`.
        """
        text = self.text()
        parts = self.__structuredParts(text) or self.__freeParts(text)
        if parts is None:
            return
        start, stop = parts.lowerSpan if section == QAbstractRangeSpinBox.Section.Lower else parts.upperSpan
        self.__refreshing = True
        try:
            self.lineEdit().setSelection(start, stop - start)
        finally:
            self.__refreshing = False

    def __placeTrack(self) -> None:
        """Place la piste au bas du champ, sur sa largeur moins deux pixels de chaque côté.

        Elle est montrée ou cachée selon le réglage de la piste, et passe devant le champ.
        """
        edit = self.lineEdit().geometry()
        height = self._TrackHeight
        self.__track.setGeometry(edit.left() + 2, edit.bottom() - height, max(0, edit.width() - 4), height)
        self.__track.setVisible(self.__trackVisible)
        self.__track.raise_()

    def __baseSingleStep(self) -> int:
        """Le pas simple, en pas : le pas demandé converti, au moins 1."""
        return max(1, abs(self._toBase(self.__requestedSingleStep)))

    def __rules(self) -> IntervalRules:
        """Les règles de bornage : les limites, l'écart minimal entre les bornes et le mode de collision."""
        lo, hi = self.__minimum, self.__maximum
        pushing = self.__collisionMode == QAbstractRangeSlider.CollisionMode.Pushing
        return IntervalRules(lo, hi, IntervalRules.gap_for(lo, hi, self.__overlapAllowed), pushing)

    def __resolved(self, moved: Section | None, lower: int, upper: int) -> tuple[int, int]:
        """Les bornes permises les plus proches d'une demande, selon la borne qui demande à bouger.

        La borne nommée par *moved* rencontre l'autre selon le mode de collision. La valeur
        demandée pour l'autre borne est alors ignorée. Avec ``None``, *lower* et *upper* sont
        deux valeurs libres, ramenées dans les limites puis triées.
        """
        Section = QAbstractRangeSpinBox.Section
        rules = self.__rules()
        if moved == Section.Lower:
            return rules.with_lower(self.__lower, self.__upper, lower)
        if moved == Section.Upper:
            return rules.with_upper(self.__lower, self.__upper, upper)
        return rules.resolved(lower, upper)

    def __setBoth(self, lower: int, upper: int) -> None:
        """Fixe ensemble les deux bornes, sans rien émettre."""
        self.__lower, self.__upper = lower, upper

    def __applyBounds(self, bounds: tuple[int, int]) -> None:
        """Retient de nouvelles bornes, puis réécrit le champ et émet les signaux de ce qui a changé."""
        self._applyAndReport(lambda: self.__setBoth(*bounds))

    def __moveTo(self, section: Section, target: int) -> None:
        """Déplace la borne de *section* vers la position *target*, en pas, puis retient les bornes."""
        self.__applyBounds(self.__resolved(section, target, target))

    def __step(self, section: Section, offset: int) -> None:
        """Déplace la borne de *section* de *offset* pas depuis sa valeur, comme `__moveTo`."""
        origin = self.__upper if section == QAbstractRangeSpinBox.Section.Upper else self.__lower
        self.__moveTo(section, origin + offset)


# -----------------------------------------------------------------------------
#                              Concrete classes
# -----------------------------------------------------------------------------

class QRangeSpinBox(QAbstractRangeSpinBox[int]):
    """Boîte numérique qui choisit un intervalle d'entiers.

    `QRangeSpinBox` est à `QSpinBox` ce qu'un intervalle est à un nombre. Un seul champ
    montre les deux bornes, comme ``[300, 3400] Hz``, et chacune s'édite comme la valeur d'une
    `QSpinBox` : au clavier, par les flèches ou à la molette. La boîte garde toujours la borne
    inférieure sous la borne supérieure, et les deux bornes dans les limites. Elle convient à
    toute plage de valeurs entières : des années, des indices, une bande de fréquences.

    Ses valeurs initiales sont celles de `QSpinBox` : des limites de 0 à 99 et un pas simple
    de 1. L'intervalle choisi couvre d'abord toutes les limites. Les nombres sont des `int` :
    un `float` ou un `bool` lève `TypeError`, et un nombre à décimales tapé dans le champ ne
    se lit pas.

    Toute l'API vient de `QAbstractRangeSpinBox` : les limites, les bornes, les opérations sur
    tout l'intervalle, le champ et ses gestes. Cette classe déclare les signaux, avec des
    entiers.

    .. rubric:: Écrire et lire un intervalle

    `setRange` trie les bornes et les ramène dans les limites. Le champ les écrit dans le
    format, et `rangeFromText` lit aussi les notations de la saisie libre :

    >>> from PySide6.QtCore import QLocale
    >>> box = QRangeSpinBox()
    >>> box.setLocale(QLocale.c())
    >>> box.setLimits(0, 10)
    >>> box.setRange(8, 3)
    >>> box.text()
    '[3, 8]'
    >>> box.rangeFromText("5 ± 2")
    (3, 7)

    See Also:
        `QRealRangeSpinBox`, `QSpinBox`, `QRangeSlider`.
    """

    lowerValueChanged = Signal(int, arguments=["lower"])
    """Émis quand la borne inférieure change, avant `rangeChanged`.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(int, arguments=["upper"])
    """Émis quand la borne supérieure change, avant `rangeChanged`.

    Args:
        upper: La nouvelle borne supérieure.
    """
    rangeChanged = Signal(int, int, arguments=["lower", "upper"])
    """Émis une seule fois quand l'une des bornes ou les deux changent.

    Il suit `lowerValueChanged` et `upperValueChanged`. C'est le signal à suivre pour réagir
    à l'intervalle choisi.

    Args:
        lower: La borne inférieure.
        upper: La borne supérieure.
    """
    limitsChanged = Signal(int, int, arguments=["minimum", "maximum"])
    """Émis quand les limites changent, avant les signaux des bornes qu'elles déplacent.

    Args:
        minimum: La nouvelle limite inférieure.
        maximum: La nouvelle limite supérieure.
    """

    @override
    def textFromValue(self, value: int) -> str:
        return QIntervalFormat.textFromNumber(value, self.locale(), None)

    @override
    def valueFromText(self, text: str) -> int | None:
        value = QIntervalFormat.numberFromText(text, self.locale(), None)
        return None if value is None else int(value)

    @override
    def _toBase(self, value: int) -> int:
        """Rend l'entier lui-même : un pas vaut 1.

        Args:
            value: L'entier à convertir.

        Returns:
            Le même entier.

        Raises:
            TypeError: Si *value* n'est pas un `int`, ou si c'est un `bool`.
        """
        if isinstance(value, bool) or not isinstance(value, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"An integer value must be an int, got {type(value).__name__}.")
        return value

    @override
    def _fromBase(self, steps: int) -> int:
        return steps


class QRealRangeSpinBox(QAbstractRangeSpinBox[float]):
    """Boîte numérique qui choisit un intervalle de nombres réels.

    `QRealRangeSpinBox` est la version réelle de `QRangeSpinBox`, comme `QDoubleSpinBox` est
    celle de `QSpinBox`. Un seul champ montre les deux bornes, comme ``[-3.14, 3.14]``, avec un
    nombre fixe de décimales. Elle convient à un domaine de fonction, à une plage de mesures ou
    à une tolérance, qui s'écrit aussi ``2.5 ± 0.1`` dans la saisie libre.

    Ses valeurs initiales sont celles de `QDoubleSpinBox` : 2 décimales, des limites de 0.0 à
    99.99 et un pas simple de 1.0. L'intervalle choisi couvre d'abord toutes les limites. Les
    nombres sont des `float`, et un `int` est accepté aussi. Un `bool`, ou ce qui n'est pas un
    nombre, lève `TypeError`. NaN et l'infini lèvent `ValueError`.

    Toute l'API vient de `QAbstractRangeSpinBox` : les limites, les bornes, les opérations sur
    tout l'intervalle, le champ et ses gestes. Cette classe déclare les signaux, avec des
    réels, et ajoute les décimales.

    .. rubric:: Décimales et arrondi

    Le nombre de décimales, `decimals`, fixe la taille d'un pas (`resolution`) et l'écriture
    des nombres, comme dans `QDoubleSpinBox`. Avec 2 décimales, un pas vaut 0.01. Toute
    valeur reçue est arrondie au pas. L'arrondi porte sur la valeur binaire exacte du `float`,
    et une égalité s'arrondit en s'éloignant de zéro : ``0.125`` donne 0.13, mais ``2.675``,
    qui vaut en réalité 2.67499…, donne 2.67. `QRealRangeSlider` et `QRealSlider` arrondissent
    de la même façon : pour les mêmes décimales, ils retiennent la même valeur.

    Changer les décimales réexprime les limites, les bornes et le pas simple, arrondis au
    besoin. `decimalsChanged` est émis d'abord, puis `limitsChanged` et les signaux des bornes
    qui ont changé.

    .. rubric:: Écrire et lire un intervalle

    `setRange` trie les bornes et les ramène dans les limites. Le champ les écrit avec le
    nombre de décimales, et `rangeFromText` lit aussi la notation centre et demi-longueur :

    >>> from PySide6.QtCore import QLocale
    >>> box = QRealRangeSpinBox()
    >>> box.setLocale(QLocale.c())
    >>> box.setLimits(-10.0, 10.0)
    >>> box.setRange(3.75, -2.5)
    >>> box.text()
    '[-2.50, 3.75]'
    >>> box.rangeFromText("0.625 ± 3.125")
    (-2.5, 3.75)

    See Also:
        `QRangeSpinBox`, `QDoubleSpinBox`, `QRealRangeSlider`.
    """

    lowerValueChanged = Signal(float, arguments=["lower"])
    """Émis quand la borne inférieure change, avant `rangeChanged`.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(float, arguments=["upper"])
    """Émis quand la borne supérieure change, avant `rangeChanged`.

    Args:
        upper: La nouvelle borne supérieure.
    """
    rangeChanged = Signal(float, float, arguments=["lower", "upper"])
    """Émis une seule fois quand l'une des bornes ou les deux changent.

    Il suit `lowerValueChanged` et `upperValueChanged`. C'est le signal à suivre pour réagir
    à l'intervalle choisi.

    Args:
        lower: La borne inférieure.
        upper: La borne supérieure.
    """
    limitsChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les limites changent, avant les signaux des bornes qu'elles déplacent.

    Args:
        minimum: La nouvelle limite inférieure.
        maximum: La nouvelle limite supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change, avant `limitsChanged` et les signaux des bornes.

    Args:
        decimals: Le nouveau nombre de décimales.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit une boîte à 2 décimales, dont l'intervalle choisi couvre les limites, de 0.0 à 99.99.

        Args:
            parent: Le widget parent.
        """
        self.__decimals: int = self._DefaultDecimals   # set first: the base writes the field
        super().__init__(parent)

    # ================================================================ decimals

    def decimals(self) -> int:
        """Le nombre de décimales, qui fixe la taille d'un pas et l'écriture des nombres.

        Il va de 0 à 15.

        Par défaut : ``2``, comme dans `QDoubleSpinBox`.
        """
        return self.__decimals

    @Slot(int)
    def setDecimals(self, digits: int) -> None:
        """Fixe le nombre de décimales, en réexprimant les limites, les bornes et le pas simple.

        Les valeurs sont arrondies au nouveau pas. `decimalsChanged` est émis, puis
        `limitsChanged` et les signaux des bornes si l'arrondi les a changés. Redonner le même
        nombre n'émet rien.

        Args:
            digits: Le nouveau nombre de décimales.

        Raises:
            TypeError: Si *digits* n'est pas un `int`, ou si c'est un `bool`.
            ValueError: Si *digits* n'est pas entre 0 et 15.
        """
        if isinstance(digits, bool) or not isinstance(digits, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"decimals must be an int, got {type(digits).__name__}.")
        if not 0 <= digits <= self._MaxDecimals:
            raise ValueError(f"decimals must be between 0 and {self._MaxDecimals}.")
        if digits == self.__decimals:
            return

        def change() -> None:
            self.__decimals = digits

        self._rebase(change, lambda: self.decimalsChanged.emit(digits))

    @override
    def textFromValue(self, value: float) -> str:
        return QIntervalFormat.textFromNumber(value, self.locale(), self.__decimals)

    @override
    def valueFromText(self, text: str) -> float | None:
        value = QIntervalFormat.numberFromText(text, self.locale(), self.__decimals)
        return None if value is None else float(value)

    # ================================================================ protected

    _DefaultDecimals: Final[int] = 2
    _MaxDecimals: Final[int] = 15
    _DefaultStepCount: ClassVar[int] = 9999   # initial limits: [0.0, 99.99], as QDoubleSpinBox

    @override
    def _toBase(self, value: float) -> int:
        """Arrondit un réel en un nombre entier de pas de ``10**-decimals``, comme `QDoubleSpinBox`.

        Args:
            value: Le nombre à convertir, un `float` ou un `int`.

        Returns:
            Le nombre de pas.

        Raises:
            TypeError: Si *value* n'est ni un `int` ni un `float`, ou si c'est un `bool`.
            ValueError: Si *value* est infini ou NaN.
        """
        return rounded_to_steps(value, self.__decimals)

    @override
    def _fromBase(self, steps: int) -> float:
        return steps / 10 ** self.__decimals

    @override
    def _stepDecimals(self) -> int:
        """Rend le nombre de décimales d'un pas, celui de `decimals`."""
        return self.__decimals


def _shifted(parts: QIntervalFormat.Parts, offset: int) -> QIntervalFormat.Parts:
    """Une copie de *parts*, la place des deux nombres décalée de *offset* caractères."""
    return parts._replace(lowerSpan=(parts.lowerSpan[0] + offset, parts.lowerSpan[1] + offset),
                          upperSpan=(parts.upperSpan[0] + offset, parts.upperSpan[1] + offset))


def _nearestInside(position: int, lowerSpan: tuple[int, int], upperSpan: tuple[int, int]) -> int:
    """La position du curseur de texte la plus proche qui tombe dans l'une des deux sections.

    Entre les deux sections, à égale distance, la fin de la borne inférieure l'emporte.
    """
    if position < lowerSpan[0]:
        return lowerSpan[0]
    if lowerSpan[1] < position < upperSpan[0]:
        return lowerSpan[1] if position - lowerSpan[1] <= upperSpan[0] - position else upperSpan[0]
    if position > upperSpan[1]:
        return upperSpan[1]
    return position
