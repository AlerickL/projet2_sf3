"""Choisir un intervalle de nombres avec un curseur à deux poignées et une boîte à intervalle liés.

`QRangeSliderSpinBox` place un curseur à deux poignées, `QRangeSlider`, et une boîte à
intervalle, `QRangeSpinBox`, côte à côte, toujours synchronisés. L'utilisateur choisit un
intervalle d'entiers en glissant les poignées, ou en le tapant quand il le connaît exactement.
Le programme ne voit qu'un widget, un intervalle et un signal. C'est la classe à connaître.
`QRealRangeSliderSpinBox` fait de même avec des réels, à un nombre de décimales choisi. Pour un
domaine en mètres : ::

    box = QRealRangeSliderSpinBox()
    box.setLimits(-10.0, 10.0)
    box.setRange(-2.5, 3.75)
    box.setSuffix(" m")
    box.rangeChanged.connect(print)

`QAbstractRangeSliderSpinBox` est leur base commune. Elle porte toute l'interface, et sert à
écrire une autre combinaison d'un curseur à deux poignées et d'une boîte à intervalle.

Dépendances locales : ce fichier compose `QRangeSlider` (`q_range_slider`) et `QRangeSpinBox`
(`q_range_spin_box`), et hérite de `QAbstractWidget` (`q_abstract_widget`). C'est sa raison
d'être. La notation vient de `QIntervalFormat` (`core/q_interval_format`).
"""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, ClassVar, overload

from PySide6.QtCore import QSignalBlocker, Qt, Signal, SignalInstance, Slot
from PySide6.QtWidgets import QBoxLayout, QSizePolicy, QSlider, QWidget

from ..core.q_interval_format import QIntervalFormat
from .q_abstract_widget import QAbstractWidget
from .q_range_slider import QAbstractRangeSlider, QRangeSlider, QRealRangeSlider
from .q_range_spin_box import QAbstractRangeSpinBox, QRangeSpinBox, QRealRangeSpinBox


class QAbstractRangeSliderSpinBox[T: (int, float)](QAbstractWidget):
    """Base abstraite d'un curseur à deux poignées et d'une boîte à intervalle liés en un widget.

    Qt n'offre aucun widget pour choisir un intervalle. Un `QRangeSlider` le choisit d'un geste,
    mais ses bornes restent approximatives. Un `QRangeSpinBox` reçoit des bornes exactes,
    tapées au clavier, mais se parcourt lentement. Les placer côte à côte demande de les relier
    dans les deux sens, sans boucle ni signal en double. `QAbstractRangeSliderSpinBox` fait ce
    travail : le programme ne voit qu'un widget, un intervalle et un seul signal `rangeChanged`.

    Les deux widgets internes ne sont pas exposés. L'interface reprend les noms de
    `QAbstractRangeSlider` (`limits`, `range`, `lowerValue`, `collisionMode`…), avec le type de
    nombre de la classe concrète, noté ``T``. `QRangeSliderSpinBox` porte des entiers, avec un
    `QRangeSlider` et un `QRangeSpinBox`. `QRealRangeSliderSpinBox` porte des réels, avec un
    `QRealRangeSlider` et un `QRealRangeSpinBox`. On se sert de l'une ou de l'autre. Cette base
    sert à écrire une autre combinaison.

    .. rubric:: Limites et intervalle choisi

    Deux intervalles sont en jeu, comme dans `QAbstractRangeSlider`. Les limites, `limits`,
    forment l'intervalle possible, de `minimum` à `maximum`. L'intervalle choisi, `range`, va
    de `lowerValue` à `upperValue` : c'est la donnée que produit le widget. L'ordre
    ``minimum <= lowerValue <= upperValue <= maximum`` est toujours vrai.

    Le curseur interne sert de référence. Les mutateurs suivent ses règles : bornage, arrondi,
    rencontre des bornes (`overlapAllowed`, `collisionMode`), pas minimal et nombre de pas
    permis. La boîte reçoit ensuite exactement ce que le curseur a retenu. Une opération
    refusée lève une exception, et ne change ni l'un ni l'autre.

    Les réglages dont dépendent ces règles sont toujours les mêmes dans les deux widgets : les
    limites, le pas simple, `overlapAllowed`, `collisionMode`, le format de l'intervalle et, en
    réels, les décimales. Une borne poussée au clavier dans la boîte suit donc la même règle
    qu'une poignée glissée.

    .. rubric:: Tout l'intervalle

    Certaines opérations agissent sur l'intervalle entier, avec le vocabulaire de `QRect`,
    comme dans `QAbstractRangeSlider`. `length` et `center` le mesurent. Le centre est un
    `float`, qui peut tomber entre deux pas. `setLength`, à borne inférieure constante, et
    `widenBy`, à centre constant, changent la longueur. `moveLowerValue`, `moveUpperValue`,
    `moveCenter` et `shiftBy` déplacent tout l'intervalle, à longueur constante. Ce qu'une
    opération garde n'est jamais modifié : c'est sa cible qui s'arrête aux limites (voir
    `IntervalRules`).

    Les gestes sont ceux des deux widgets internes, qui gardent les conventions de `QSlider` et
    de `QSpinBox`. Maj + flèche élargit ou resserre l'intervalle dans l'un et l'autre. Tout
    l'intervalle se déplace quand on glisse le segment du curseur ou que sa poignée courante
    est `QAbstractRangeSlider.Handle.Both`, ou quand tout le texte de la boîte est sélectionné.

    .. rubric:: Pas

    Le pas simple, `singleStep`, est commun aux deux widgets. Il sert aux flèches de la boîte,
    ainsi qu'aux flèches du clavier et à la molette sur le curseur. `widenBy` et `shiftBy`
    comptent aussi en pas simples. Le pas de page, `pageStep`, ne concerne que le curseur : les
    touches de page et un clic dans la rainure.

    .. rubric:: Synchronisation et signaux

    Le curseur et la boîte affichent toujours le même intervalle, quelle que soit la source du
    changement : l'un ou l'autre widget, un mutateur, un bornage ou un arrondi. Chaque signal
    est émis une seule fois par changement, et jamais quand ce qu'il rapporte ne change pas.
    `limitsChanged` précède `lowerValueChanged` et `upperValueChanged`, qui précèdent
    `rangeChanged`, comme dans `QAbstractRangeSlider`. Ces quatre signaux portent des nombres
    de type ``T`` : chaque classe concrète les déclare, comme `QRangeSliderSpinBox.rangeChanged`.

    .. rubric:: Suivi

    `setTracking` règle à la fois le suivi du curseur (`QAbstractRangeSlider.setTracking`) et
    celui du clavier dans la boîte (`QAbstractSpinBox.setKeyboardTracking`). Avec le suivi, le
    réglage par défaut, l'intervalle change pendant le glissement et à chaque touche tapée.
    Sans le suivi, la boîte montre la position des poignées pendant le glissement, mais
    l'intervalle ne change qu'au relâchement. Un intervalle tapé ne compte qu'à la touche
    Entrée ou à la perte du focus. Dans les deux cas, les flèches, les touches de page et la
    molette changent l'intervalle aussitôt.

    `editingFinished` marque la fin d'une interaction. Il est émis au relâchement d'une poignée
    ou du segment, après les signaux de l'intervalle que ce relâchement provoque. Il est aussi
    émis quand la boîte termine une saisie, à la touche Entrée ou à la perte du focus, comme
    `QAbstractSpinBox.editingFinished`.

    .. rubric:: Affichage et disposition

    La boîte écrit l'intervalle entre `prefix` et `suffix`, par exemple suivi d'une unité.
    `isFreeEntryEnabled` dit si elle accepte la saisie libre (voir `QAbstractRangeSpinBox`). Sa
    piste est masquée : le curseur montre déjà où se trouve l'intervalle. Le curseur montre des
    graduations selon `tickPosition`, espacées de `tickInterval`, en unités de valeur.

    `text` écrit l'intervalle choisi dans le format, sans préfixe ni suffixe, comme
    `QAbstractRangeSlider.text`. `textFromRange` écrit n'importe quel intervalle de la même
    façon. Le format, `intervalFormat`, sert aux deux widgets. Les nombres suivent la langue du
    widget (`QWidget.locale`), que les deux widgets internes reprennent.

    `orientation` règle le curseur et la disposition. À l'horizontale, la boîte est à droite du
    curseur. À la verticale, elle est au-dessous. Le widget délègue son focus à la boîte
    (`QWidget.setFocusProxy`) : lui donner le focus le donne à la boîte.

    .. rubric:: Écrire une autre combinaison

    Une classe dérivée fournit deux choses. D'abord ses deux widgets internes : elle les crée
    dans son constructeur, puis les passe à celui de cette base. Le curseur est un
    `QAbstractRangeSlider` et la boîte un `QAbstractRangeSpinBox`, qui portent des nombres de
    type ``T``. La base recopie dans la boîte les réglages du curseur. Les décimales, propres
    aux réels, sont l'affaire de la classe concrète. Ensuite ses quatre signaux typés,
    `lowerValueChanged`, `upperValueChanged`, `rangeChanged` et `limitsChanged`, déclarés comme
    attributs de classe. Ce sont les membres abstraits de la base : tant que l'un d'eux manque,
    instancier la classe lève `TypeError` en le nommant (voir `QAbstractWidget`).

    See Also:
        `QRangeSliderSpinBox`, `QRealRangeSliderSpinBox`, `QAbstractRangeSlider`,
        `QAbstractRangeSpinBox`, `QAbstractSliderSpinBox`.
    """

    CollisionMode = QAbstractRangeSlider.CollisionMode

    editingFinished = Signal()
    """Émis à la fin d'une interaction : au relâchement d'une poignée ou du segment, ou quand la
    boîte termine une saisie (touche Entrée, perte du focus).

    Au relâchement, il suit les signaux de l'intervalle que le glissement provoque.
    """

    # Abstract members: the typed signals, which a generic base cannot declare. See
    # `QAbstractSliderSpinBox`, which does the same, for why a property stands for them.
    # The declaration shown to a type checker carries the docstring of the signal.
    if TYPE_CHECKING:
        lowerValueChanged: ClassVar[Signal]
        """Émis quand la borne inférieure de l'intervalle choisi change, une seule fois par changement.

        Args:
            lower: La nouvelle borne inférieure.
        """
        upperValueChanged: ClassVar[Signal]
        """Émis quand la borne supérieure de l'intervalle choisi change, une seule fois par changement.

        Args:
            upper: La nouvelle borne supérieure.
        """
        rangeChanged: ClassVar[Signal]
        """Émis une seule fois quand l'intervalle choisi change, après les signaux des bornes.

        Le curseur et la boîte affichent déjà le nouvel intervalle, quelle que soit la source
        du changement.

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
    else:
        @property
        @abstractmethod
        def lowerValueChanged(self) -> SignalInstance:
            """Le signal ``lowerValueChanged(T)``, que chaque classe concrète déclare."""

        @property
        @abstractmethod
        def upperValueChanged(self) -> SignalInstance:
            """Le signal ``upperValueChanged(T)``, que chaque classe concrète déclare."""

        @property
        @abstractmethod
        def rangeChanged(self) -> SignalInstance:
            """Le signal ``rangeChanged(T, T)``, que chaque classe concrète déclare."""

        @property
        @abstractmethod
        def limitsChanged(self) -> SignalInstance:
            """Le signal ``limitsChanged(T, T)``, que chaque classe concrète déclare."""

    def __init__(self, slider: QAbstractRangeSlider[T], spinBox: QAbstractRangeSpinBox[T],
                 orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit le widget à partir des deux widgets internes que fournit la classe dérivée.

        Les limites, l'intervalle choisi et les réglages initiaux sont ceux du curseur, comme
        les limites ``[0, 99]`` d'un `QRangeSlider` ou ``[0.0, 1.0]`` d'un `QRealRangeSlider`.
        La boîte les reprend. Les deux widgets deviennent des enfants de ce widget, qui ne les
        expose pas.

        Args:
            slider: Le curseur interne, qui porte des nombres de type ``T``.
            spinBox: La boîte à intervalle interne, qui porte des nombres de type ``T``.
            orientation: L'orientation du curseur, qui fixe aussi la disposition.
            parent: Le widget parent, ou ``None``.

        Raises:
            TypeError: Si *slider* n'est pas un `QAbstractRangeSlider`, ou si *spinBox* n'est
                pas un `QAbstractRangeSpinBox`.
        """
        super().__init__(parent)
        if not isinstance(slider, QAbstractRangeSlider):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("slider must be a QAbstractRangeSlider.")
        if not isinstance(spinBox, QAbstractRangeSpinBox):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("spinBox must be a QAbstractRangeSpinBox.")
        self.__slider: QAbstractRangeSlider[T] = slider
        self.__spinBox: QAbstractRangeSpinBox[T] = spinBox

        self.__layout: QBoxLayout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self.__layout.setContentsMargins(0, 0, 0, 0)
        self.__layout.addWidget(slider, 1)
        self.__layout.addWidget(spinBox)
        self.setFocusProxy(spinBox)

        with QSignalBlocker(spinBox):
            spinBox.setTrackVisible(False)
            spinBox.setKeyboardTracking(slider.hasTracking())
            spinBox.setOverlapAllowed(slider.overlapAllowed())
            spinBox.setCollisionMode(slider.collisionMode())
            spinBox.setIntervalFormat(slider.intervalFormat())
            self.__syncSpinBox()
        self.__reportedLimits: tuple[T, T] = slider.limits()
        self.__reportedRange: tuple[T, T] = slider.range()

        slider.rangeChanged.connect(self.__copySliderRange)
        slider.sliderMoved.connect(self.__showSliderPositions)
        slider.sliderReleased.connect(self.__finishEditing)
        spinBox.rangeChanged.connect(self.__copySpinBoxRange)
        spinBox.editingFinished.connect(self.editingFinished)
        self.setOrientation(orientation)

    # ================================================================== limits

    def minimum(self) -> T:
        """La limite inférieure de l'intervalle possible.

        Par défaut : ``0`` dans `QRangeSliderSpinBox` et ``0.0`` dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.minimum()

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

        Par défaut : ``99`` dans `QRangeSliderSpinBox` et ``1.0`` dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.maximum()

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

        Par défaut : ``(0, 99)`` dans `QRangeSliderSpinBox` et ``(0.0, 1.0)`` dans
        `QRealRangeSliderSpinBox`.
        """
        return self.__slider.limits()

    @Slot(object, object)
    def setLimits(self, minimum: T, maximum: T) -> None:
        """Fixe l'intervalle possible.

        Un *maximum* inférieur au *minimum* devient le *minimum*. L'intervalle choisi est ramené
        dans les nouvelles limites. `limitsChanged` est émis, puis les signaux des bornes, pour
        ce qui change.

        Args:
            minimum: La nouvelle limite inférieure.
            maximum: La nouvelle limite supérieure.

        Raises:
            TypeError: Si une limite n'est pas un nombre du type attendu.
            ValueError: Si une limite n'est pas finie, ou si les limites comptent trop de pas
                pour le curseur (voir `QAbstractRangeSlider`). Le widget reste alors inchangé.
        """
        self._applyAndReport(lambda: self.__slider.setLimits(minimum, maximum))

    # =================================================================== range

    def lowerValue(self) -> T:
        """La borne inférieure de l'intervalle choisi.

        C'est la valeur retenue. Sans suivi, elle reste en arrière de la poignée pendant un
        glissement. Voir `hasTracking`.

        Par défaut : la limite inférieure, ``0`` dans `QRangeSliderSpinBox` et ``0.0`` dans
        `QRealRangeSliderSpinBox`.
        """
        return self.__slider.lowerValue()

    @Slot(object)
    def setLowerValue(self, lower: T) -> None:
        """Fixe la borne inférieure, ramenée dans les limites.

        Si elle rencontre la borne supérieure, le mode de collision décide : voir
        `collisionMode`.

        Args:
            lower: La nouvelle borne inférieure.

        Raises:
            TypeError: Si *lower* n'est pas un nombre du type attendu.
            ValueError: Si *lower* n'est pas fini.
        """
        self._applyAndReport(lambda: self.__slider.setLowerValue(lower))

    def upperValue(self) -> T:
        """La borne supérieure de l'intervalle choisi.

        C'est la valeur retenue. Sans suivi, elle reste en arrière de la poignée pendant un
        glissement. Voir `hasTracking`.

        Par défaut : la limite supérieure, ``99`` dans `QRangeSliderSpinBox` et ``1.0`` dans
        `QRealRangeSliderSpinBox`.
        """
        return self.__slider.upperValue()

    @Slot(object)
    def setUpperValue(self, upper: T) -> None:
        """Fixe la borne supérieure, ramenée dans les limites.

        Si elle rencontre la borne inférieure, le mode de collision décide : voir
        `collisionMode`.

        Args:
            upper: La nouvelle borne supérieure.

        Raises:
            TypeError: Si *upper* n'est pas un nombre du type attendu.
            ValueError: Si *upper* n'est pas fini.
        """
        self._applyAndReport(lambda: self.__slider.setUpperValue(upper))

    def range(self) -> tuple[T, T]:
        """L'intervalle choisi, ``(lowerValue, upperValue)``.

        Par défaut : toutes les limites, ``(0, 99)`` dans `QRangeSliderSpinBox` et
        ``(0.0, 1.0)`` dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.range()

    @Slot(object, object)
    def setRange(self, lower: T, upper: T) -> None:
        """Fixe les deux bornes de l'intervalle choisi d'un seul coup.

        Les deux valeurs sont triées, puis ramenées dans les limites. Le mode de collision ne
        joue pas ici. `rangeChanged` n'est émis qu'une fois, même si les deux bornes changent.

        Args:
            lower: Une borne.
            upper: L'autre borne.

        Raises:
            TypeError: Si une borne n'est pas un nombre du type attendu.
            ValueError: Si une borne n'est pas finie.
        """
        self._applyAndReport(lambda: self.__slider.setRange(lower, upper))

    # ========================================================== whole interval

    def length(self) -> T:
        """La longueur de l'intervalle choisi, ``upperValue() - lowerValue()``.

        Elle est calculée en pas, donc sans erreur d'arrondi, même pour des réels.

        Par défaut : toute la longueur des limites, ``99`` dans `QRangeSliderSpinBox` et ``1.0``
        dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.length()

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
        self._applyAndReport(lambda: self.__slider.setLength(length))

    @Slot(int)
    def widenBy(self, steps: int) -> None:
        """Écarte chaque borne de *steps* pas simples, à centre constant.

        Un nombre négatif rapproche les bornes. En s'écartant, les deux bornes s'arrêtent dès que
        l'une touche sa limite. En se rapprochant, elles s'arrêtent à la plus petite longueur
        permise qui garde le centre.

        Args:
            steps: Le nombre de pas simples dont chaque borne s'écarte.
        """
        self._applyAndReport(lambda: self.__slider.widenBy(steps))

    def center(self) -> float:
        """Calcule le centre de l'intervalle choisi.

        Le centre est un `float`, même pour des entiers, car il peut tomber entre deux pas :
        ``3.5`` pour ``[2, 5]``.
        """
        return self.__slider.center()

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
        self._applyAndReport(lambda: self.__slider.moveCenter(center))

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
        self._applyAndReport(lambda: self.__slider.moveLowerValue(lower))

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
        self._applyAndReport(lambda: self.__slider.moveUpperValue(upper))

    @Slot(int)
    def shiftBy(self, steps: int) -> None:
        """Déplace tout l'intervalle de *steps* pas simples, à longueur constante.

        Un nombre négatif le déplace vers le minimum. L'intervalle s'arrête contre une limite.

        Args:
            steps: Le nombre de pas simples du déplacement.
        """
        self._applyAndReport(lambda: self.__slider.shiftBy(steps))

    # =================================================================== steps

    def resolution(self) -> T:
        """La taille d'un pas, la plus petite distance entre deux valeurs.

        Elle vaut ``1`` pour des entiers, et ``10**-decimals`` pour des réels : ``0.01`` avec
        deux décimales.
        """
        return self.__slider.resolution()

    def singleStep(self) -> T:
        """Le pas simple, commun aux deux widgets.

        Il sert aux flèches de la boîte, ainsi qu'aux flèches du clavier et à la molette sur le
        curseur. C'est le pas effectif : un pas au moins, arrondi au pas.

        Par défaut : ``1`` dans `QRangeSliderSpinBox` et ``0.01`` dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.singleStep()

    @Slot(object)
    def setSingleStep(self, step: T) -> None:
        """Fixe le pas simple des deux widgets.

        Un pas négatif est pris en valeur absolue. En réels, le pas demandé est gardé : il
        revient si les décimales augmentent.

        Args:
            step: Le nouveau pas simple.

        Raises:
            TypeError: Si *step* n'est pas un nombre du type attendu.
            ValueError: Si *step* n'est pas fini.
        """
        self._applyAndReport(lambda: self.__slider.setSingleStep(step))

    def pageStep(self) -> T:
        """Le pas de page du curseur, pour les touches de page et un clic dans la rainure.

        La boîte ne s'en sert pas. C'est le pas effectif : un pas au moins, arrondi au pas.

        Par défaut : ``10`` dans `QRangeSliderSpinBox` et ``0.1`` dans `QRealRangeSliderSpinBox`.
        """
        return self.__slider.pageStep()

    @Slot(object)
    def setPageStep(self, step: T) -> None:
        """Fixe le pas de page du curseur. Un pas négatif est pris en valeur absolue.

        Args:
            step: Le nouveau pas de page.

        Raises:
            TypeError: Si *step* n'est pas un nombre du type attendu.
            ValueError: Si *step* n'est pas fini.
        """
        self.__slider.setPageStep(step)

    # ================================================================ tracking

    def hasTracking(self) -> bool:
        """Vrai si l'intervalle suit le glissement des poignées et la frappe au clavier.

        Le réglage vaut pour les deux widgets. Voir la description détaillée, « Suivi ».

        Par défaut : ``True``.
        """
        return self.__slider.hasTracking()

    @Slot(bool)
    def setTracking(self, enable: bool) -> None:
        self.__slider.setTracking(enable)
        self.__spinBox.setKeyboardTracking(enable)

    # =============================================================== collision

    def overlapAllowed(self) -> bool:
        """Vrai si les deux bornes peuvent porter la même valeur.

        Sinon, un pas au moins les sépare, sauf quand les limites sont égales. Le réglage vaut
        pour les deux widgets.

        Par défaut : ``True``.
        """
        return self.__slider.overlapAllowed()

    @Slot(bool)
    def setOverlapAllowed(self, allowed: bool) -> None:
        """Permet ou interdit l'égalité des deux bornes, dans les deux widgets.

        Si l'égalité devient interdite alors que les bornes se touchent, la borne supérieure
        monte d'un pas, ou la borne inférieure descend s'il n'y a plus de place.

        Args:
            allowed: ``True`` pour permettre l'égalité.
        """
        def change() -> None:
            self.__slider.setOverlapAllowed(allowed)
            self.__spinBox.setOverlapAllowed(allowed)

        self._applyAndReport(change)

    def collisionMode(self) -> CollisionMode:
        """Ce que fait une borne qui rencontre l'autre : s'arrêter ou la pousser.

        Le mode joue quand une seule borne se déplace : par `setLowerValue`, `setUpperValue`,
        une poignée, les flèches ou la molette. `setRange` l'ignore. Le réglage vaut pour les
        deux widgets.

        Par défaut : `CollisionMode.Blocking`.
        """
        return self.__slider.collisionMode()

    @Slot(CollisionMode)
    def setCollisionMode(self, mode: CollisionMode) -> None:
        self.__slider.setCollisionMode(mode)
        self.__spinBox.setCollisionMode(mode)

    # ==================================================================== text

    def text(self) -> str:
        """Écrit l'intervalle choisi dans le format et la langue du widget, comme ``[-2.50, 3.75]``.

        Le texte ne contient ni le préfixe ni le suffixe de la boîte, comme
        `QAbstractRangeSlider.text`.
        """
        return self.__slider.text()

    def textFromRange(self, lower: T, upper: T) -> str:
        """Écrit l'intervalle de *lower* à *upper* dans le format et la langue du widget.

        Le texte ne contient ni le préfixe ni le suffixe, comme
        `QAbstractRangeSpinBox.textFromRange`.

        Args:
            lower: La première borne.
            upper: La seconde borne.

        Returns:
            Le texte de l'intervalle.
        """
        return self.__slider.textFromRange(lower, upper)

    def intervalFormat(self) -> QIntervalFormat:
        """Le format de l'intervalle, commun aux deux widgets : ses délimiteurs et son séparateur.

        C'est une copie : la modifier ne change pas le widget. Pour changer la notation, on
        redonne la copie modifiée à `setIntervalFormat`.

        Par défaut : un `QIntervalFormat` construit sans argument, qui écrit ``[a, b]``, ou
        ``[a; b]`` dans une langue où la virgule est la marque décimale.
        """
        return self.__slider.intervalFormat()

    @Slot(QIntervalFormat)
    def setIntervalFormat(self, intervalFormat: QIntervalFormat) -> None:
        """Fixe le format de l'intervalle des deux widgets. Le widget en garde une copie.

        Args:
            intervalFormat: Le nouveau format.

        Raises:
            ValueError: Si le séparateur contient la marque décimale de la langue du widget. Le
                widget reste alors inchangé.
        """
        self.__slider.setIntervalFormat(intervalFormat)      # validates first: raises before any change
        self.__spinBox.setIntervalFormat(intervalFormat)

    # ================================================================ spin box

    def prefix(self) -> str:
        """Le texte que la boîte écrit avant l'intervalle, comme ``x ∈``.

        Par défaut : une chaîne vide.
        """
        return self.__spinBox.prefix()

    @Slot(str)
    def setPrefix(self, prefix: str) -> None:
        self.__spinBox.setPrefix(prefix)

    def suffix(self) -> str:
        """Le texte que la boîte écrit après l'intervalle, souvent une unité.

        Par défaut : une chaîne vide.
        """
        return self.__spinBox.suffix()

    @Slot(str)
    def setSuffix(self, suffix: str) -> None:
        self.__spinBox.setSuffix(suffix)

    def isFreeEntryEnabled(self) -> bool:
        """Vrai si remplacer tout le texte de la boîte ouvre la saisie libre.

        Faux, l'édition reste strictement structurée. Voir la saisie libre dans
        `QAbstractRangeSpinBox`.

        Par défaut : ``True``.
        """
        return self.__spinBox.isFreeEntryEnabled()

    @Slot(bool)
    def setFreeEntryEnabled(self, enabled: bool) -> None:
        self.__spinBox.setFreeEntryEnabled(enabled)

    # ================================================================== slider

    def orientation(self) -> Qt.Orientation:
        """L'orientation du curseur, qui fixe aussi la disposition.

        Par défaut : celle que reçoit le constructeur, `Qt.Orientation.Horizontal` s'il n'en
        reçoit pas.
        """
        return self.__slider.orientation()

    @Slot(Qt.Orientation)
    def setOrientation(self, orientation: Qt.Orientation) -> None:
        """Oriente le curseur et la disposition.

        À l'horizontale, la boîte est à droite du curseur, et le widget ne s'étire qu'en
        largeur. À la verticale, elle est au-dessous, et le widget ne s'étire qu'en hauteur.
        Comme `QSlider.setOrientation`, cette fonction remplace la politique de taille du
        widget.

        Args:
            orientation: La nouvelle orientation.
        """
        self.__slider.setOrientation(orientation)
        if orientation == Qt.Orientation.Horizontal:
            self.__layout.setDirection(QBoxLayout.Direction.LeftToRight)
            self.__layout.setAlignment(self.__slider, Qt.AlignmentFlag(0))
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            self.__layout.setDirection(QBoxLayout.Direction.TopToBottom)
            self.__layout.setAlignment(self.__slider, Qt.AlignmentFlag.AlignHCenter)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def tickPosition(self) -> QSlider.TickPosition:
        """La position des graduations du curseur.

        Par défaut : `QSlider.TickPosition.NoTicks`, sans graduations.
        """
        return self.__slider.tickPosition()

    @Slot(QSlider.TickPosition)
    def setTickPosition(self, position: QSlider.TickPosition) -> None:
        self.__slider.setTickPosition(position)

    def tickInterval(self) -> T:
        """L'écart entre deux graduations du curseur, en unités de valeur.

        Avec ``0``, le style choisit l'écart. Sinon, c'est l'écart appliqué, comme le rend
        `QAbstractRangeSlider.tickInterval`.

        Par défaut : ``0``.
        """
        return self.__slider.tickInterval()

    @Slot(object)
    def setTickInterval(self, interval: T) -> None:
        """Fixe l'écart entre deux graduations du curseur. ``0`` laisse le style choisir.

        Un écart négatif est pris en valeur absolue.

        Args:
            interval: Le nouvel écart.

        Raises:
            TypeError: Si *interval* n'est pas un nombre du type attendu.
            ValueError: Si *interval* n'est pas fini.
        """
        self.__slider.setTickInterval(interval)

    # ================================================================ protected

    def _applyAndReport(self, change: Callable[[], object], announce: Callable[[], object] | None = None) -> None:
        """Applique une modification au curseur interne, puis émet ce qui a changé.

        Les deux widgets internes n'émettent rien pendant la modification. La boîte reprend
        ensuite les limites, le pas simple et l'intervalle du curseur, même si la modification
        lève une exception. Enfin, `limitsChanged` puis les signaux des bornes sont émis, chacun
        seulement si ce qu'il rapporte a changé. Si la modification lève, rien n'est émis et
        l'exception se propage. Une classe dérivée passe par cette fonction pour toute
        modification qui peut changer les limites ou l'intervalle.

        Args:
            change: La modification, appliquée au curseur interne et, au besoin, à la boîte.
            announce: Appelé après la modification, avant `limitsChanged` et les signaux des
                bornes. `QRealRangeSliderSpinBox.setDecimals` s'en sert pour émettre
                `QRealRangeSliderSpinBox.decimalsChanged` en premier.
        """
        with QSignalBlocker(self.__slider), QSignalBlocker(self.__spinBox):
            try:
                change()
            finally:
                self.__syncSpinBox()
        if announce is not None:
            announce()
        self.__report()

    # ================================================================== private

    def __syncSpinBox(self) -> None:
        """Recopie dans la boîte les limites, le pas simple et l'intervalle retenus par le curseur."""
        slider, spinBox = self.__slider, self.__spinBox
        spinBox.setLimits(*slider.limits())
        spinBox.setSingleStep(slider.singleStep())
        spinBox.setRange(*slider.range())

    def __report(self) -> None:
        """Émet, dans l'ordre de `QAbstractRangeSlider`, ce qui a changé depuis le dernier rapport."""
        limits, (lower, upper) = self.limits(), self.range()
        oldLimits, (oldLower, oldUpper) = self.__reportedLimits, self.__reportedRange
        self.__reportedLimits, self.__reportedRange = limits, (lower, upper)
        if limits != oldLimits:
            self.limitsChanged.emit(*limits)
        if lower != oldLower:
            self.lowerValueChanged.emit(lower)
        if upper != oldUpper:
            self.upperValueChanged.emit(upper)
        if (lower, upper) != (oldLower, oldUpper):
            self.rangeChanged.emit(lower, upper)

    @Slot(object, object)
    def __copySliderRange(self, lower: T, upper: T) -> None:
        self.__showSliderPositions(lower, upper)
        self.__report()

    @Slot(object, object)
    def __showSliderPositions(self, lower: T, upper: T) -> None:
        with QSignalBlocker(self.__spinBox):    # shows the positions, even without tracking
            self.__spinBox.setRange(lower, upper)

    @Slot(object, object)
    def __copySpinBoxRange(self, lower: T, upper: T) -> None:
        # The spin box is not written back: it may be in the middle of a typed text.
        with QSignalBlocker(self.__slider):
            self.__slider.setRange(lower, upper)
        self.__report()

    @Slot(QAbstractRangeSlider.Handle)
    def __finishEditing(self, handle: QAbstractRangeSlider.Handle) -> None:
        self.editingFinished.emit()


# -----------------------------------------------------------------------------
#                              Concrete classes
# -----------------------------------------------------------------------------

class QRangeSliderSpinBox(QAbstractRangeSliderSpinBox[int]):
    """Un curseur à deux poignées et une boîte à intervalle liés, qui choisissent un intervalle d'entiers.

    `QRangeSliderSpinBox` réunit un `QRangeSlider` et un `QRangeSpinBox`, toujours
    synchronisés. L'utilisateur choisit un intervalle d'entiers en glissant les poignées, ou en
    le tapant quand il le connaît exactement. Le programme lit `range` et se connecte à
    `rangeChanged`, émis une seule fois par changement. Toute l'interface vient de
    `QAbstractRangeSliderSpinBox`, qui décrit la synchronisation, le suivi et l'affichage.

    Les valeurs initiales sont celles de `QRangeSlider` : les limites ``[0, 99]``, l'intervalle
    choisi ``(0, 99)``, un pas simple de ``1`` et un pas de page de ``10``.

    .. rubric:: Nombres acceptés

    Une valeur doit être un ``int`` : un ``float`` ou un ``bool`` lève `TypeError`, même
    ``2.0`` ou ``True``. Des limites qui ne tiennent pas dans un ``int`` C++ de 32 bits lèvent
    `ValueError`. Le widget reste alors inchangé.

    .. rubric:: Bornes et collisions

    `setRange` trie ses arguments. Avec `CollisionMode.Pushing`, une borne qui rencontre l'autre
    la pousse :

    >>> box = QRangeSliderSpinBox()
    >>> box.setLimits(0, 10)
    >>> box.setRange(8, 3)
    >>> box.range()
    (3, 8)
    >>> box.setCollisionMode(QRangeSliderSpinBox.CollisionMode.Pushing)
    >>> box.setLowerValue(9)
    >>> box.range()
    (9, 9)

    See Also:
        `QRealRangeSliderSpinBox`, `QAbstractRangeSliderSpinBox`, `QRangeSlider`, `QRangeSpinBox`.
    """

    lowerValueChanged = Signal(int, arguments=["lower"])
    """Émis quand la borne inférieure de l'intervalle choisi change, une seule fois par changement.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(int, arguments=["upper"])
    """Émis quand la borne supérieure de l'intervalle choisi change, une seule fois par changement.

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

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit un curseur à deux poignées et une boîte à intervalle entiers.

        Comme `QSlider`, le constructeur a deux formes : ``QRangeSliderSpinBox(parent)`` et
        ``QRangeSliderSpinBox(orientation, parent)``. Un premier argument qui est un widget, ou
        ``None``, est le parent. Sans orientation, le curseur est horizontal, alors que celui de
        `QSlider` est vertical.

        Args:
            orientation: L'orientation du curseur, qui fixe aussi la disposition.
            parent: Le widget parent, ou ``None``.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if orientation is None or isinstance(orientation, QWidget):  # the parent alone, as QSlider(parent)
            if parent is not None:
                raise TypeError("QRangeSliderSpinBox(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        super().__init__(QRangeSlider(), QRangeSpinBox(), orientation, parent)


class QRealRangeSliderSpinBox(QAbstractRangeSliderSpinBox[float]):
    """Un curseur à deux poignées et une boîte à intervalle liés, qui choisissent un intervalle de réels.

    `QRealRangeSliderSpinBox` réunit un `QRealRangeSlider` et un `QRealRangeSpinBox`, toujours
    synchronisés. L'utilisateur choisit un intervalle de réels en glissant les poignées, ou en
    le tapant quand il le connaît exactement. Le programme lit `range` et se connecte à
    `rangeChanged`, émis une seule fois par changement. Toute l'interface commune vient de
    `QAbstractRangeSliderSpinBox`, qui décrit la synchronisation, le suivi et l'affichage.

    Les valeurs initiales sont celles de `QRealRangeSlider` : 2 décimales, les limites
    ``[0.0, 1.0]``, l'intervalle choisi ``(0.0, 1.0)``, un pas simple de ``0.01`` et un pas de
    page de ``0.1``.

    .. rubric:: Décimales et arrondi

    `decimals` fixe la résolution des deux widgets : avec 2 décimales, une borne avance par pas
    de ``0.01``. `resolution` donne la taille de ce pas. Les deux widgets arrondissent de la
    même façon, celle de `QDoubleSpinBox`, et les règles sont celles de `QRealRangeSlider`.
    Avec une décimale, ``1.25`` devient ainsi ``1.3`` :

    >>> box = QRealRangeSliderSpinBox()
    >>> box.setLimits(-5.0, 5.0)
    >>> box.setDecimals(1)
    >>> box.setRange(1.25, -2.0)
    >>> box.range()
    (-2.0, 1.3)

    Changer les décimales exprime de nouveau les limites et les bornes dans la nouvelle
    résolution, en les arrondissant au besoin. `decimalsChanged`, `limitsChanged` et les signaux
    des bornes sont alors émis, dans cet ordre, chacun seulement si ce qu'il rapporte a changé.
    Un pas demandé est gardé : un pas simple de ``0.05`` devient ``0.1`` avec 1 décimale, puis
    redevient ``0.05`` avec 2 décimales.

    .. rubric:: Limites

    Ce sont celles de `QRealRangeSlider`. Les limites comptent au plus ``2**31 - 1`` pas, et les
    décimales vont de 0 à 15. Au-delà, `ValueError` est levée et le widget reste inchangé. NaN
    et l'infini lèvent `ValueError`. Un ``bool``, ou ce qui n'est pas un nombre, lève
    `TypeError`.

    See Also:
        `QRangeSliderSpinBox`, `QAbstractRangeSliderSpinBox`, `QRealRangeSlider`,
        `QRealRangeSpinBox`.
    """

    lowerValueChanged = Signal(float, arguments=["lower"])
    """Émis quand la borne inférieure de l'intervalle choisi change, une seule fois par changement.

    Args:
        lower: La nouvelle borne inférieure.
    """
    upperValueChanged = Signal(float, arguments=["upper"])
    """Émis quand la borne supérieure de l'intervalle choisi change, une seule fois par changement.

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

    Args:
        minimum: La nouvelle limite inférieure.
        maximum: La nouvelle limite supérieure.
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
        """Construit un curseur à deux poignées et une boîte à intervalle réels, à 2 décimales.

        Comme `QSlider`, le constructeur a deux formes : ``QRealRangeSliderSpinBox(parent)`` et
        ``QRealRangeSliderSpinBox(orientation, parent)``. Un premier argument qui est un widget,
        ou ``None``, est le parent. Sans orientation, le curseur est horizontal, alors que celui
        de `QSlider` est vertical.

        Args:
            orientation: L'orientation du curseur, qui fixe aussi la disposition.
            parent: Le widget parent, ou ``None``.

        Raises:
            TypeError: Si le parent est donné deux fois.
        """
        if orientation is None or isinstance(orientation, QWidget):  # the parent alone, as QSlider(parent)
            if parent is not None:
                raise TypeError("QRealRangeSliderSpinBox(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        slider = QRealRangeSlider()
        spinBox = QRealRangeSpinBox()
        spinBox.setDecimals(slider.decimals())
        super().__init__(slider, spinBox, orientation, parent)
        self.__realSlider: QRealRangeSlider = slider
        self.__realSpinBox: QRealRangeSpinBox = spinBox

    # ================================================================ decimals

    def decimals(self) -> int:
        """Le nombre de décimales des deux widgets, de 0 à 15.

        Il fixe la résolution : les limites, les bornes et les pas en sont des multiples.

        Par défaut : ``2``.
        """
        return self.__realSlider.decimals()

    @Slot(int)
    def setDecimals(self, decimals: int) -> None:
        """Fixe le nombre de décimales des deux widgets.

        Les limites, les bornes et les pas sont exprimés dans la nouvelle résolution, et
        arrondis au besoin. Voir la description détaillée, « Décimales et arrondi ».

        Args:
            decimals: Le nouveau nombre de décimales.

        Raises:
            TypeError: Si *decimals* n'est pas un ``int``.
            ValueError: Si *decimals* n'est pas entre 0 et 15, ou si les limites compteraient
                trop de pas. Le widget reste alors inchangé.
        """
        old = self.decimals()

        def change() -> None:
            self.__realSlider.setDecimals(decimals)    # validates first: raises before any change
            self.__realSpinBox.setDecimals(decimals)

        def announce() -> None:
            if self.decimals() != old:
                self.decimalsChanged.emit(self.decimals())

        self._applyAndReport(change, announce)
