"""Régler une valeur réelle avec un curseur, une barre de défilement ou un bouton rotatif.

`QRealSlider` est un `QSlider` dont la valeur est un nombre réel. C'est la classe à connaître.
Il s'emploie comme un `QSlider`, sous les mêmes noms, mais `~QRealSliderMixin.value`,
`~QRealSliderMixin.setRange` et `~QRealSlider.valueChanged` portent un `float`. `QRealScrollBar` et
`QRealDial` font de même pour `QScrollBar` et `QDial`.

`QRealSliderMixin` porte l'API commune aux trois classes : la valeur, l'intervalle, les pas,
le nombre de décimales et l'échelle, linéaire ou logarithmique. On ne s'en sert directement que
pour rendre réel un autre curseur de Qt. Pour annoter une variable qui reçoit l'un des trois curseurs, le module définit l'alias de
type ``QRealControl``.

Dépendances locales : ``core/real_steps.py``, dont la fonction ``rounded_to_steps`` arrondit
les réels. Les autres widgets réels de la bibliothèque s'en servent aussi, si bien qu'ils
retiennent tous la même valeur.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType
from typing import Final, cast, override

from PySide6.QtCore import Signal, SignalInstance, Slot
from PySide6.QtWidgets import QAbstractSlider, QDial, QScrollBar, QSlider

from ..core.real_steps import rounded_to_steps


# No explicit base (implicitly `object`): each Shiboken-wrapped Qt class fixes
# its own C-level instance layout, and CPython allows only one such base per
# MRO. Staying layout-free lets this mixin pair with QSlider, QScrollBar, or QDial.
#
# Since this is not an official Qt class, we cannot rely on Shiboken to handle the
# mixin's Signals. Therefore, each concrete subclass must redeclare them
# (this is checked when the subclass is created; see `__init_subclass__`).
class QRealSliderMixin:
    r"""Base commune des curseurs réels : la valeur, l'intervalle et les pas, en nombres réels.

    Les curseurs de Qt (`QSlider`, `QScrollBar`, `QDial`) dérivent de `QAbstractSlider`, qui ne
    connaît que les entiers. Pour régler un paramètre réel, comme une fréquence ou un
    coefficient, il faudrait convertir à la main entre la position entière et la valeur réelle.
    Cette classe fait ce travail. Elle garde les noms de Qt (`value`, `setValue`, `setRange`,
    `singleStep`…) mais leur donne un sens réel : chacun porte un `float`.

    Un curseur réel s'emploie donc comme un curseur de Qt, et il n'offre aucune API entière à
    côté de l'API réelle. Les membres qui ne portent pas de valeur restent ceux de Qt, tels
    quels : l'orientation, le suivi (`QAbstractSlider.setTracking`),
    `QAbstractSlider.triggerAction`, et les signaux `QAbstractSlider.sliderPressed` et
    `QAbstractSlider.sliderReleased`.

    Cette classe n'est pas un widget à elle seule. C'est un mixin, qu'on combine à une classe de
    Qt. On se sert de `QRealSlider`, `QRealScrollBar` ou `QRealDial`, qui en dérivent.

    .. rubric:: Décimales et arrondi

    Le nombre de décimales, `decimals`, fixe la résolution du curseur, comme pour un
    `QDoubleSpinBox` : avec 2 décimales, le défaut, la poignée avance par pas de ``0.01``.
    `resolution` donne ce pas, et `stepCount` le nombre de pas entre les bornes. Ainsi,
    l'intervalle ``[-5, 5]`` compte 1000 pas à 2 décimales.

    Toute grandeur reçue est arrondie aux décimales : la valeur, les bornes et les pas. Ce
    qu'on relit est ce que le curseur retient. Dans l'intervalle ``[0, 10]``, après
    ``setValue(3.14159)``, `value` rend ``3.14``. L'arrondi suit la règle de `QDoubleSpinBox` :
    il porte sur la valeur binaire exacte du `float`, et une égalité s'arrondit en s'éloignant
    de zéro. ``0.125``, exact en binaire, donne donc ``0.13``. Mais ``2.675`` vaut en réalité
    ``2.67499…`` et donne ``2.67``. Un curseur et un `QDoubleSpinBox` réglés aux mêmes
    décimales retiennent toujours la même valeur.

    `setDecimals` exprime à nouveau les bornes, la valeur et les pas dans la nouvelle
    résolution, en les arrondissant au besoin. À 1 décimale, ``0.25`` devient ``0.3``, mais
    ``0.95``, qui vaut en réalité ``0.94999…``, devient ``0.9``.

    .. rubric:: Intervalle et valeur

    Les règles sont celles de `QAbstractSlider`. La valeur reste dans l'intervalle, de
    `minimum` à `maximum` : `setValue` borne la valeur reçue, et un nouvel intervalle déplace
    au besoin la valeur courante. Pour `setRange`, un maximum inférieur au minimum devient le
    minimum. `setMinimum` et `setMaximum` déplacent l'autre borne au besoin. Un intervalle
    réduit à un point, où le minimum égale le maximum, est permis. Par défaut, l'intervalle va
    de ``0.0`` à ``1.0`` et la valeur vaut ``0.0``.

    Un curseur de Qt compte ses positions avec un entier signé de 32 bits. Comptées en pas de
    la résolution, les bornes et leur écart ne doivent donc pas dépasser ``2**31 - 1``. À 2
    décimales, l'intervalle peut aller jusqu'à ``[0, 2e7]``. Une opération qui dépasserait cette
    limite lève `ValueError` et laisse le curseur inchangé. Les décimales vont de 0 à 15, mais un
    intervalle large en limite le nombre : ``[0, 1]`` à 15 décimales compterait ``10**15``
    pas. Pour y arriver, on passe par des décimales intermédiaires et un intervalle plus étroit.

    Une valeur qui n'est pas finie (NaN, l'infini) lève `ValueError`. Une valeur qui n'est pas
    un nombre lève `TypeError`, de même qu'un `bool`.

    .. rubric:: Pas

    `singleStep` est le pas des flèches du clavier ; `pageStep`, celui des touches Page
    précédente et Page suivante, et d'un clic dans la piste. Par défaut, ils valent une et dix
    fois la résolution, et suivent les décimales. Un pas fixé par `setSingleStep` ou
    `setPageStep` vaut au moins la résolution. Le curseur garde pourtant le pas demandé, pour
    un changement de décimales : un pas de ``0.05`` s'applique comme ``0.1`` à 1 décimale, puis
    redevient ``0.05`` à 2 décimales. Les accesseurs rendent le pas appliqué.

    .. rubric:: Échelle logarithmique

    Par défaut, l'échelle est linéaire : la position de la poignée est proportionnelle à la
    valeur. Avec `Scale.Logarithmic`, elle devient proportionnelle au logarithme de la valeur.
    Chaque décade a alors la même longueur, de ``0.01`` à ``0.1`` comme de ``100`` à ``1000``.
    Cette échelle convient à un réglage qui couvre plusieurs ordres de grandeur, comme une
    vitesse de ×0.01 à ×1000. On fixe l'intervalle, puis l'échelle : ::

        slider.setRange(0.01, 1000.0)
        slider.setScale(QRealSlider.Scale.Logarithmic)

    La valeur, les bornes et leur arrondi gardent leur sens : ce sont des nombres dans l'unité
    de la valeur, arrondis aux décimales. Seule la position de la poignée change. Elle compte
    1000 positions par décade (`stepCount`). Une position ne tombe donc pas toujours sur une
    valeur exacte. Quand l'utilisateur déplace la poignée, la valeur devient celle de la
    position, arrondie aux décimales et bornée à l'intervalle. Une valeur reçue par `setValue`
    est retenue exactement, et la poignée se place à la position la plus proche.

    Le logarithme n'existe que pour un nombre strictement positif. En logarithmique, le
    minimum doit donc valoir au moins la résolution. `setScale` lève `ValueError` si le minimum
    est nul ou négatif. `setRange`, `setMinimum`, `setMaximum` et `setDecimals` font de même
    s'ils rendaient le minimum nul ou négatif. Le curseur reste alors inchangé. Une valeur
    reçue est bornée comme d'habitude : ``setValue(0)`` donne le minimum.

    Les pas changent d'unité. En logarithmique, `singleStep` et `pageStep` se mesurent en
    décades, la longueur qui multiplie la valeur par 10. Un pas est donc multiplicatif. Le pas
    simple par défaut, ``0.1``, multiplie la valeur par :math:`10^{0.1} \approx 1.26`. Le pas
    de page par défaut, ``1``, la multiplie par 10. Un pas fixé est arrondi au millième de
    décade et vaut au moins ``0.001``. Chaque échelle garde ses propres pas : ceux qu'on fixe en
    logarithmique ne changent pas ceux de l'échelle linéaire, qu'on retrouve en y revenant.

    Les limites restent celles de l'échelle linéaire, comptées en pas de la résolution. Le
    retour à l'échelle linéaire est ainsi toujours possible.

    .. rubric:: Rendre réel un autre curseur

    Pour rendre réel un autre curseur dérivé de `QAbstractSlider`, on dérive de cette classe,
    puis de la classe de Qt, dans cet ordre. On redéclare ensuite les cinq signaux réels,
    sous les noms de Qt. Cette classe les émet. Chacun n'est émis que si ce qu'il rapporte
    change, que la cause soit l'utilisateur, un mutateur, un bornage ou un arrondi. Ainsi,
    `~QRealSlider.valueChanged` suit une valeur que borne un nouvel intervalle, et
    `~QRealSlider.decimalsChanged` n'est pas émis si le nombre de décimales reste le même.
    `QRealScrollBar` est défini ainsi : ::

        class QRealScrollBar(QRealSliderMixin, QScrollBar):
            valueChanged = Signal(float, arguments=["value"])
            sliderMoved = Signal(float, arguments=["position"])
            rangeChanged = Signal(float, float, arguments=["minimum", "maximum"])
            decimalsChanged = Signal(int, arguments=["decimals"])
            scaleChanged = Signal(QRealSliderMixin.Scale, arguments=["scale"])

    Sans ces cinq signaux, la création de la classe lève `TypeError`. Il faut les redéclarer,
    car PySide6 n'examine pas les signaux d'un mixin, et trois de ces noms existent déjà, en
    entier, dans `QAbstractSlider`. Une classe dérivée d'un curseur réel en hérite et n'a rien à
    redéclarer. Une autre longueur propre à la classe de Qt se convertit dans
    `_applyBaseSteps`, par `_lengthToBase`, comme l'intervalle des graduations de `QRealSlider`.

    See Also:
        `QRealSlider`, `QRealScrollBar`, `QRealDial`, `QAbstractSlider`, `QDoubleSpinBox`.
    """

    class Scale(Enum):
        """La relation entre la position de la poignée et la valeur. Voir `scale`."""

        Linear = 0
        """La position est proportionnelle à la valeur : des écarts de valeur égaux ont la même
        longueur."""
        Logarithmic = 1
        """La position est proportionnelle au logarithme de la valeur : chaque décade a la même
        longueur. Le minimum doit être strictement positif."""

    _DefaultDecimals: Final[int] = 2
    _MaxDecimals: Final[int] = 15
    _IntMax: Final[int] = 2**31 - 1     # QAbstractSlider works with C++ `int`
    _RequiredSignals: Final[tuple[str, ...]] = (
        "valueChanged", "sliderMoved", "rangeChanged", "decimalsChanged", "scaleChanged",
    )
    # Logarithmic scale: Qt's integer position is log10(value) in thousandths of a decade, and
    # lengths along the slider (steps, tick interval, notch size) are counted in decades.
    _LogDecimals: Final[int] = 3
    _DefaultLogSingleStep: Final[float] = 0.1
    _DefaultLogPageStep: Final[float] = 1.0

    # Captured once here, valid for QSlider, QScrollBar and QDial alike (all three inherit
    # them, unmodified, from QAbstractSlider). Private (name-mangled): nothing outside this
    # class should reach Qt's own integer-valued implementation directly.
    #
    # Why giving Qt's own names a real meaning below is safe (verified, not assumed):
    # - value()/setValue() and the other accessors are not virtual in Qt's C++. Painting, the
    #   keyboard, triggerAction() and the rest of QAbstractSlider read and write its private
    #   integer state directly, never through the public accessor. Overriding them in Python
    #   only changes what Python callers see, this mixin included.
    # - These aliases bind Qt's original methods before the names are redefined: a later method
    #   named `value` does not affect `__baseValue`, a distinct name (checked for plain Python
    #   methods and Shiboken-wrapped ones alike).
    # - Signals are a second, independent channel: Qt emits its own valueChanged(int) whenever
    #   its private state changes. The mixin thus listens to `__baseValueChanged`, the original
    #   signal, not to the redeclared real one. Redeclaring `valueChanged = Signal(float)` under
    #   the name Qt already uses works cleanly, for plain receivers and @Slot(float) ones.
    __baseValue = QAbstractSlider.value
    __setBaseValue = QAbstractSlider.setValue
    __baseValueChanged = QAbstractSlider.valueChanged
    __baseMinimum = QAbstractSlider.minimum
    __baseMaximum = QAbstractSlider.maximum
    __setBaseRange = QAbstractSlider.setRange
    __baseRangeChanged = QAbstractSlider.rangeChanged
    __baseSliderPosition = QAbstractSlider.sliderPosition
    __setBaseSliderPosition = QAbstractSlider.setSliderPosition
    __baseSliderMoved = QAbstractSlider.sliderMoved
    __baseSingleStep = QAbstractSlider.singleStep
    __setBaseSingleStep = QAbstractSlider.setSingleStep
    __basePageStep = QAbstractSlider.pageStep
    __setBasePageStep = QAbstractSlider.setPageStep

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Refuse une classe concrète qui ne redéclare pas les quatre signaux réels.

        Args:
            **kwargs: Les arguments de la création de la classe.

        Raises:
            TypeError: Si `valueChanged`, `sliderMoved`, `rangeChanged` ou `decimalsChanged`
                n'est pas redéclaré.
        """
        super().__init_subclass__(**kwargs)
        # Identity, not hasattr: QAbstractSlider already has valueChanged, sliderMoved and
        # rangeChanged, so a name never redeclared resolves to the very same object. A
        # redeclaration in any ancestor gives a different one, inherited by later subclasses.
        # decimalsChanged is absent on both sides when never declared (None is None).
        missing = [name for name in cls._RequiredSignals
                   if getattr(cls, name, None) is getattr(QAbstractSlider, name, None)]
        if missing:
            raise TypeError(
                f"{cls.__name__} must declare the signal(s) {', '.join(missing)}: "
                "Shiboken does not inspect the signals of a mixin, and these names already "
                "exist on QAbstractSlider, so they must be genuinely redeclared here."
            )

    def __init__(self, *args: object, **kwargs: object) -> None:
        """Construit un curseur réel, de ``0.0`` à ``1.0``, à la valeur ``0.0`` et à 2 décimales.

        Les arguments vont tels quels au constructeur de la classe de Qt.

        Args:
            *args: Les arguments du constructeur de Qt, comme l'orientation d'un `QSlider`.
            **kwargs: Ses arguments nommés, comme *parent*.
        """
        super().__init__(*args, **kwargs)    # cooperative init, mandatory
        self._decimals: int = self._DefaultDecimals
        self.__unitsPerValue: int = 10 ** self._decimals
        self.__guard: bool = False            # True while a mutator re-expresses the base state itself
        # What was asked, per scale (their units differ); absent: the default of that scale.
        self.__requestedSingleSteps: dict[QRealSliderMixin.Scale, float] = {}
        self.__requestedPageSteps: dict[QRealSliderMixin.Scale, float] = {}
        self.__scale: QRealSliderMixin.Scale = QRealSliderMixin.Scale.Linear
        # Logarithmic scale only. Qt's integer state then holds positions, not values: the
        # exact bounds and value live here. `__logPinned` ties one position to the exact value
        # a mutator placed there, so that reading that position back gives that value.
        self.__logBounds: tuple[float, float] = (0.0, 0.0)
        self.__logValue: float = 0.0
        self.__logPinned: tuple[int, float] = (0, 0.0)

        self.__setBaseRange(0, self.__unitsPerValue)  # [0.0, 1.0]
        self.__setBaseValue(0)
        self._applyBaseSteps()
        self.__baseSignal("__baseValueChanged").connect(self.__relayValue)
        self.__baseSignal("__baseSliderMoved").connect(self.__relaySliderPosition)
        self.__baseSignal("__baseRangeChanged").connect(self.__relayRange)

    def __emit(self, signalName: str, *args: object) -> None:
        """Émet le signal réel *signalName*, que déclare la classe concrète, avec les arguments *args*."""
        cast(SignalInstance, getattr(self, signalName)).emit(*args)   # declared by the concrete subclass

    def __baseSignal(self, name: str) -> SignalInstance:
        """Rend le signal entier d'origine de `QAbstractSlider` que retient l'alias privé *name*, pour s'y connecter."""
        # A plain `self.__baseValueChanged` fails static type checking: the stub of
        # `Signal.__get__` requires an instance statically known to be a QObject, which this
        # base-less mixin is not (at runtime, it always is). The mangled name built here is
        # the one Python itself would use for `self.__baseValueChanged`.
        return cast(SignalInstance, getattr(self, f"_QRealSliderMixin{name}"))

    # -- Conversions ---------------------------------------------------------

    @staticmethod
    def _toBase(value: float, decimals: int) -> int:
        """Arrondit *value* en un nombre entier de pas de ``10**-decimals``, comme `QDoubleSpinBox`."""
        return rounded_to_steps(value, decimals)

    def baseFromValue(self, value: float) -> int:
        """Convertit une valeur réelle en la position entière que Qt emploie en dessous.

        La valeur est arrondie aux décimales, mais elle n'est pas bornée à l'intervalle. On
        n'en a besoin que pour lire ou écrire directement l'état entier de Qt, par exemple
        celui d'un `QStyleOptionSlider`. En linéaire, la position est le nombre de pas de la
        résolution. En logarithmique, c'est le logarithme décimal de la valeur, en millièmes de
        décade : ``-2000`` pour ``0.01``, ``3000`` pour ``1000``.

        Args:
            value: La valeur réelle.

        Returns:
            La position entière, ``30`` pour ``0.3`` à 2 décimales en linéaire.

        Raises:
            TypeError: Si *value* n'est pas un nombre.
            ValueError: Si *value* n'est pas fini, ou si, en logarithmique, il s'arrondit à zéro
                ou à un nombre négatif.
        """
        if self.__isLogarithmic():
            return self.__logPosition(self.__roundedValue(value))
        return self._toBase(value, self._decimals)

    def valueFromBase(self, position: int) -> float:
        """Convertit une position entière de Qt en valeur réelle, arrondie aux décimales.

        La valeur n'est pas bornée à l'intervalle. En logarithmique, pour la position
        :math:`p`, elle vaut :math:`10^{p/1000}`, arrondie aux décimales.

        Args:
            position: La position entière.

        Returns:
            La valeur réelle, ``-0.07`` pour ``-7`` à 2 décimales en linéaire.
        """
        if self.__isLogarithmic():
            return self._toBase(10.0 ** (position / 10 ** self._LogDecimals), self._decimals) / self.__unitsPerValue
        return position / self.__unitsPerValue

    def _lengthToBase(self, length: float) -> int:
        """Convertit une longueur le long du curseur en nombre entier de positions de Qt.

        Une longueur est un pas ou un intervalle de graduations. Elle se mesure dans l'unité
        de la valeur en linéaire, et en décades en logarithmique. Elle est arrondie à la
        résolution de l'échelle : ``10**-decimals`` en linéaire, un millième de décade en
        logarithmique. Une classe dérivée s'en sert dans `_applyBaseSteps` pour une longueur
        propre à la classe de Qt.

        Args:
            length: La longueur.

        Returns:
            Le nombre de positions, sans borne.

        Raises:
            TypeError: Si *length* n'est pas un nombre.
            ValueError: Si *length* n'est pas fini.
        """
        return self._toBase(length, self.__lengthDecimals())

    def _lengthFromBase(self, i: int) -> float:
        """Convertit un nombre entier de positions de Qt en longueur le long du curseur.

        C'est la conversion inverse de `_lengthToBase`.

        Args:
            i: Le nombre de positions.

        Returns:
            La longueur, dans l'unité de la valeur en linéaire, en décades en logarithmique.
        """
        return i / 10 ** self.__lengthDecimals()

    def __checkedBaseRange(self, minU: int, maxU: int, decimals: int) -> None:
        """Lève `ValueError` si les bornes *minU* et *maxU*, en pas de ``10**-decimals``, dépassent ce que Qt peut compter."""
        limit = self._IntMax
        if abs(minU) > limit or abs(maxU) > limit or maxU - minU > limit:
            raise ValueError(
                f"The range [{minU / 10 ** decimals}, {maxU / 10 ** decimals}] with {decimals} decimals "
                f"exceeds what a slider supports (integer bounds within +-{limit}, difference too)."
            )

    # -- Decimals, resolution ------------------------------------------------

    def decimals(self) -> int:
        """Le nombre de décimales, qui fixe la résolution du curseur.

        Par défaut : ``2``.
        """
        return self._decimals

    @Slot(int)
    def setDecimals(self, decimals: int) -> None:
        """Change le nombre de décimales.

        Les bornes, la valeur et les pas sont exprimés à nouveau dans la nouvelle résolution,
        et arrondis au besoin. `~QRealSlider.decimalsChanged` est émis d'abord, puis
        `~QRealSlider.rangeChanged` et `~QRealSlider.valueChanged` si les bornes ou la valeur ont
        changé.

        Args:
            decimals: Le nouveau nombre de décimales, de 0 à 15.

        Raises:
            TypeError: Si *decimals* n'est pas un `int`, ou si c'est un `bool`.
            ValueError: Si *decimals* n'est pas entre 0 et 15, si l'intervalle dépasserait, dans
                la nouvelle résolution, ce que Qt peut compter, ou si, en logarithmique, le
                minimum s'arrondirait à zéro. Le curseur reste alors inchangé.
        """
        if isinstance(decimals, bool) or not isinstance(decimals, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"decimals must be an int, got {type(decimals).__name__}.")
        if not 0 <= decimals <= self._MaxDecimals:
            raise ValueError(f"decimals must be between 0 and {self._MaxDecimals}.")
        if decimals == self._decimals:
            return

        oldMin, oldMax, oldValue = self.minimum(), self.maximum(), self.value()
        minU = self._toBase(oldMin, decimals)
        maxU = self._toBase(oldMax, decimals)
        valueU = max(minU, min(maxU, self._toBase(oldValue, decimals)))
        self.__checkedBaseRange(minU, maxU, decimals)
        if self.__isLogarithmic():
            self.__checkLogMinimum(minU / 10 ** decimals)

        self.__guard = True       # the base signals report the old units: re-emitted below in the new ones
        try:
            self._decimals = decimals
            self.__unitsPerValue = 10 ** decimals
            if self.__isLogarithmic():
                self.__setLogState(minU / self.__unitsPerValue, maxU / self.__unitsPerValue,
                                   valueU / self.__unitsPerValue)
            else:
                self.__setBaseRange(minU, maxU)
                self.__setBaseValue(valueU)
            self._applyBaseSteps()
        finally:
            self.__guard = False

        self.__emit("decimalsChanged", decimals)
        if (self.minimum(), self.maximum()) != (oldMin, oldMax):
            self.__emit("rangeChanged", self.minimum(), self.maximum())
        if self.value() != oldValue:
            self.__emit("valueChanged", self.value())

    def resolution(self) -> float:
        """La taille d'un pas du curseur : ``0.01`` à 2 décimales, ``0.001`` à 3 décimales."""
        return 1 / self.__unitsPerValue

    def stepCount(self) -> int:
        """Le nombre de positions de la poignée entre `minimum` et `maximum`.

        En linéaire, c'est le nombre de pas de la résolution. En logarithmique, la poignée
        compte 1000 positions par décade.
        """
        return self.__baseMaximum() - self.__baseMinimum()

    # -- Scale -----------------------------------------------------------------

    def scale(self) -> QRealSliderMixin.Scale:
        """L'échelle du curseur, linéaire ou logarithmique.

        Voir la description détaillée, « Échelle logarithmique ».

        Par défaut : `Scale.Linear`.
        """
        return self.__scale

    @Slot(Scale)
    def setScale(self, scale: QRealSliderMixin.Scale) -> None:
        """Change l'échelle du curseur.

        La valeur et les bornes ne changent pas : seule la position de la poignée suit la
        nouvelle échelle. Les pas et les autres longueurs deviennent ceux de la nouvelle
        échelle. `~QRealSlider.scaleChanged` est émis si l'échelle change.

        Args:
            scale: La nouvelle échelle.

        Raises:
            TypeError: Si *scale* n'est pas une valeur de `Scale`.
            ValueError: Si *scale* est `Scale.Logarithmic` et que le minimum est nul ou
                négatif. Le curseur reste alors inchangé.
        """
        if not isinstance(scale, QRealSliderMixin.Scale): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"scale must be a QRealSliderMixin.Scale, got {type(scale).__name__}.")
        if scale is self.__scale:
            return
        lo, hi, v = self.minimum(), self.maximum(), self.value()
        if scale is QRealSliderMixin.Scale.Logarithmic:
            self.__checkLogMinimum(lo)

        self.__guard = True       # value and bounds are unchanged: nothing to relay
        try:
            self.__scale = scale
            if self.__isLogarithmic():
                self.__setLogState(lo, hi, v)
            else:
                self.__setBaseRange(self._toBase(lo, self._decimals), self._toBase(hi, self._decimals))
                self.__setBaseValue(self._toBase(v, self._decimals))
            self._applyBaseSteps()
        finally:
            self.__guard = False
        self.__emit("scaleChanged", scale)

    # -- Range -----------------------------------------------------------------

    def minimum(self) -> float:
        """La borne inférieure de l'intervalle.

        Par défaut : ``0.0``.
        """
        if self.__isLogarithmic():
            return self.__logBounds[0]
        return self.valueFromBase(self.__baseMinimum())

    @Slot(float)
    def setMinimum(self, minimum: float) -> None:
        """Change la borne inférieure de l'intervalle.

        Si le maximum est plus petit que *minimum*, il devient égal à *minimum*, comme dans
        `QAbstractSlider.setMinimum`.

        Args:
            minimum: La nouvelle borne inférieure, arrondie aux décimales.

        Raises:
            TypeError: Si *minimum* n'est pas un nombre.
            ValueError: Si *minimum* n'est pas fini, si l'intervalle dépasserait ce que Qt peut
                compter, ou si, en logarithmique, *minimum* s'arrondit à zéro ou à un nombre
                négatif.
        """
        self.setRange(minimum, max(self.maximum(), minimum))

    def maximum(self) -> float:
        """La borne supérieure de l'intervalle.

        Par défaut : ``1.0``.
        """
        if self.__isLogarithmic():
            return self.__logBounds[1]
        return self.valueFromBase(self.__baseMaximum())

    @Slot(float)
    def setMaximum(self, maximum: float) -> None:
        """Change la borne supérieure de l'intervalle.

        Si le minimum est plus grand que *maximum*, il devient égal à *maximum*, comme dans
        `QAbstractSlider.setMaximum`.

        Args:
            maximum: La nouvelle borne supérieure, arrondie aux décimales.

        Raises:
            TypeError: Si *maximum* n'est pas un nombre.
            ValueError: Si *maximum* n'est pas fini, si l'intervalle dépasserait ce que Qt peut
                compter, ou si, en logarithmique, le minimum deviendrait nul ou négatif.
        """
        self.setRange(min(self.minimum(), maximum), maximum)

    @Slot(float, float)
    def setRange(self, minimum: float, maximum: float) -> None:
        """Change les deux bornes de l'intervalle.

        Les bornes sont arrondies aux décimales. Un *maximum* plus petit que *minimum* devient
        égal à *minimum*, comme dans `QAbstractSlider.setRange`. La valeur est ensuite bornée au
        nouvel intervalle.

        Args:
            minimum: La nouvelle borne inférieure.
            maximum: La nouvelle borne supérieure.

        Raises:
            TypeError: Si une borne n'est pas un nombre.
            ValueError: Si une borne n'est pas finie, si l'intervalle dépasse ce que Qt peut
                compter, ou si, en logarithmique, le minimum s'arrondit à zéro ou à un nombre
                négatif. Le curseur reste alors inchangé.
        """
        minU = self._toBase(minimum, self._decimals)
        maxU = max(minU, self._toBase(maximum, self._decimals))
        self.__checkedBaseRange(minU, maxU, self._decimals)
        if not self.__isLogarithmic():
            self.__setBaseRange(minU, maxU)
            return

        newMin, newMax = minU / self.__unitsPerValue, maxU / self.__unitsPerValue
        self.__checkLogMinimum(newMin)
        oldBounds, oldValue = self.__logBounds, self.__logValue
        self.__guard = True       # Qt reports positions: the real signals are emitted below
        try:
            self.__setLogState(newMin, newMax, max(newMin, min(newMax, oldValue)))
        finally:
            self.__guard = False
        if self.__logBounds != oldBounds:
            self.__emit("rangeChanged", newMin, newMax)
        if self.__logValue != oldValue:
            self.__emit("valueChanged", self.__logValue)

    # -- Value, position -----------------------------------------------------

    def value(self) -> float:
        """La valeur du curseur, arrondie aux décimales et comprise dans l'intervalle.

        Par défaut : ``0.0``.
        """
        if self.__isLogarithmic():
            return self.__logValue
        return self.valueFromBase(self.__baseValue())

    @Slot(float)
    def setValue(self, value: float) -> None:
        """Change la valeur du curseur.

        La valeur est arrondie aux décimales, puis bornée à l'intervalle.

        Args:
            value: La nouvelle valeur.

        Raises:
            TypeError: Si *value* n'est pas un nombre, ou si c'est un `bool`.
            ValueError: Si *value* n'est pas fini.
        """
        if not self.__isLogarithmic():
            self.__setBaseValue(self.__clampedBase(value))
            return
        exact = self.__clampedLogValue(value)
        position = self.__logPosition(exact)
        self.__logPinned = (position, exact)
        self.__setBaseValue(position)            # relays valueChanged if the position moves
        if self.__logValue != exact:             # same position, another exact value
            self.__logValue = exact
            self.__emit("valueChanged", exact)

    def sliderPosition(self) -> float:
        """La position de la poignée.

        Elle se confond avec `value`, sauf pendant un glissement sans suivi
        (`QAbstractSlider.setTracking`) : la valeur attend alors que l'utilisateur relâche la
        poignée. En logarithmique, c'est la valeur de la position, arrondie aux décimales et
        bornée à l'intervalle.

        Par défaut : ``0.0``.
        """
        if not self.__isLogarithmic():
            return self.valueFromBase(self.__baseSliderPosition())
        position = self.__baseSliderPosition()
        if position == self.__baseValue():
            return self.__logValue
        return self.__logValueAt(position)

    @Slot(float)
    def setSliderPosition(self, position: float) -> None:
        """Déplace la poignée.

        La position est arrondie aux décimales, puis bornée à l'intervalle.

        Args:
            position: La nouvelle position.

        Raises:
            TypeError: Si *position* n'est pas un nombre.
            ValueError: Si *position* n'est pas fini.
        """
        if not self.__isLogarithmic():
            self.__setBaseSliderPosition(self.__clampedBase(position))
            return
        exact = self.__clampedLogValue(position)
        position = self.__logPosition(exact)
        self.__logPinned = (position, exact)
        self.__setBaseSliderPosition(position)

    def __clampedBase(self, v: float) -> int:
        """Rend la position entière de *v*, arrondie aux décimales et bornée à l'intervalle."""
        return max(self.__baseMinimum(), min(self.__baseMaximum(), self._toBase(v, self._decimals)))

    # -- Steps -----------------------------------------------------------------

    def singleStep(self) -> float:
        """Le pas des flèches du clavier, tel qu'il s'applique : au moins la résolution.

        En logarithmique, il se mesure en décades et vaut au moins ``0.001``.

        Par défaut : la résolution, ``0.01`` à 2 décimales. En logarithmique, ``0.1``.
        """
        return self._lengthFromBase(self.__baseSingleStep())

    @Slot(float)
    def setSingleStep(self, step: float) -> None:
        """Change le pas des flèches du clavier, pour l'échelle courante.

        Le pas appliqué vaut au moins la résolution. Le pas demandé est gardé pour un
        changement de décimales, et pour un retour à cette échelle.

        Args:
            step: Le nouveau pas, en décades en logarithmique.

        Raises:
            TypeError: Si *step* n'est pas un nombre.
            ValueError: Si *step* n'est pas un nombre fini strictement positif.
        """
        self.__requestedSingleSteps[self.__scale] = self.__checkedStep(step)
        self._applyBaseSteps()

    def pageStep(self) -> float:
        """Le pas des touches de page et d'un clic dans la piste, tel qu'il s'applique.

        En logarithmique, il se mesure en décades et vaut au moins ``0.001``.

        Par défaut : dix fois la résolution, ``0.1`` à 2 décimales. En logarithmique, ``1.0``,
        une décade.
        """
        return self._lengthFromBase(self.__basePageStep())

    @Slot(float)
    def setPageStep(self, step: float) -> None:
        """Change le pas des touches de page et d'un clic dans la piste, pour l'échelle courante.

        Le pas appliqué vaut au moins la résolution. Le pas demandé est gardé pour un
        changement de décimales, et pour un retour à cette échelle.

        Args:
            step: Le nouveau pas, en décades en logarithmique.

        Raises:
            TypeError: Si *step* n'est pas un nombre.
            ValueError: Si *step* n'est pas un nombre fini strictement positif.
        """
        self.__requestedPageSteps[self.__scale] = self.__checkedStep(step)
        self._applyBaseSteps()

    def __checkedStep(self, s: float) -> float:
        """Rend le pas *s* s'il est un nombre fini strictement positif ; lève `TypeError` ou `ValueError` sinon."""
        self._toBase(s, self._decimals)       # type and finiteness
        if s <= 0:
            raise ValueError("A step must be strictly positive.")
        return s

    def _applyBaseSteps(self) -> None:
        """Transmet à Qt les pas demandés, convertis dans la résolution courante.

        Le curseur appelle cette fonction à la construction, à chaque changement d'un pas, de
        décimales ou d'échelle. Une classe dérivée qui porte une autre longueur la redéfinit et
        appelle d'abord celle de sa base : `QRealSlider` y convertit l'intervalle de ses
        graduations, par `_lengthToBase`. Le premier appel a lieu pendant le constructeur de
        cette classe : une donnée que la redéfinition lit doit donc avoir une valeur par défaut
        au niveau de la classe.
        """
        single = self.__requestedSingleSteps.get(self.__scale)
        page = self.__requestedPageSteps.get(self.__scale)
        if self.__isLogarithmic():
            single = self._DefaultLogSingleStep if single is None else single
            page = self._DefaultLogPageStep if page is None else page
        singleU = 1 if single is None else max(1, self._lengthToBase(single))     # linear default: one resolution
        pageU = 10 if page is None else max(1, self._lengthToBase(page))          # linear default: ten
        self.__setBaseSingleStep(min(singleU, self._IntMax))
        self.__setBasePageStep(min(pageU, self._IntMax))

    # -- Reacting to Qt's own signals, reported in real units -------------------

    @Slot(int)
    def __relayValue(self, i: int) -> None:
        if self.__guard:
            return
        if not self.__isLogarithmic():
            self.__emit("valueChanged", self.valueFromBase(i))
            return
        value = self.__logValueAt(i)
        if value != self.__logValue:             # two positions may round to the same value
            self.__logValue = value
            self.__emit("valueChanged", value)

    @Slot(int)
    def __relaySliderPosition(self, i: int) -> None:
        if not self.__guard:
            self.__emit("sliderMoved", self.__logValueAt(i) if self.__isLogarithmic() else self.valueFromBase(i))

    @Slot(int, int)
    def __relayRange(self, lo: int, hi: int) -> None:
        # Only the mixin changes the range; in the logarithmic scale it does so under the guard.
        if not self.__guard and not self.__isLogarithmic():
            self.__emit("rangeChanged", self.valueFromBase(lo), self.valueFromBase(hi))

    # -- Logarithmic scale -------------------------------------------------------

    def __isLogarithmic(self) -> bool:
        return self.__scale is QRealSliderMixin.Scale.Logarithmic

    def __lengthDecimals(self) -> int:
        """Les décimales d'une longueur : celles de la valeur en linéaire, des millièmes de décade en logarithmique."""
        return self._LogDecimals if self.__isLogarithmic() else self._decimals

    def __roundedValue(self, v: float) -> float:
        """Rend *v* arrondi aux décimales."""
        return self._toBase(v, self._decimals) / self.__unitsPerValue

    def __clampedLogValue(self, v: float) -> float:
        """Rend *v* arrondi aux décimales, puis borné à l'intervalle logarithmique."""
        lo, hi = self.__logBounds
        return max(lo, min(hi, self.__roundedValue(v)))

    def __logPosition(self, v: float) -> int:
        """Rend la position entière d'une valeur *v* déjà arrondie : son logarithme, en millièmes de décade."""
        if v <= 0:
            raise ValueError(f"A logarithmic scale needs a strictly positive value, got {v}.")
        return rounded_to_steps(math.log10(v), self._LogDecimals)

    def __logValueAt(self, position: int) -> float:
        """Rend la valeur d'une position entière : celle qu'un mutateur y a placée, sinon la sienne, bornée."""
        pinnedPosition, pinnedValue = self.__logPinned
        if position == pinnedPosition:
            return pinnedValue
        lo, hi = self.__logBounds
        return max(lo, min(hi, self.valueFromBase(position)))

    def __checkLogMinimum(self, lo: float) -> None:
        """Lève `ValueError` si le minimum *lo*, déjà arrondi, n'est pas strictement positif."""
        if lo <= 0:
            raise ValueError(
                f"A logarithmic scale needs a strictly positive minimum, got {lo}: "
                "set a minimum of at least the resolution first."
            )

    def __setLogState(self, lo: float, hi: float, v: float) -> None:
        """Fixe les bornes et la valeur exactes, et place Qt aux positions qui leur correspondent.

        Les nombres sont déjà arrondis et valides. L'appelant tient la garde levée.
        """
        self.__logBounds = (lo, hi)
        self.__logValue = v
        self.__logPinned = (self.__logPosition(v), v)
        self.__setBaseRange(self.__logPosition(lo), self.__logPosition(hi))
        self.__setBaseValue(self.__logPinned[0])


# -----------------------------------------------------------------------------
#                        Concrete Real Controls
# -----------------------------------------------------------------------------

class QRealSlider(QRealSliderMixin, QSlider):  # pyright: ignore[reportIncompatibleMethodOverride]
    """Curseur horizontal ou vertical dont la valeur est un nombre réel.

    `QSlider` ne porte que des entiers. Pour régler un paramètre réel, comme une fréquence ou un
    coefficient, il faudrait convertir à la main entre la position de la poignée et la valeur.
    `QRealSlider` fait ce travail. Il s'emploie comme un `QSlider`, sous les mêmes noms, mais
    `value`, `setValue`, `setRange` et `valueChanged` portent un nombre réel. Son constructeur
    est celui de `QSlider` : il reçoit l'orientation et le widget parent.

    Le nombre de décimales, `decimals`, fixe la résolution : à 2 décimales, le défaut, la
    poignée avance par pas de ``0.01``. Les valeurs reçues sont arrondies à cette résolution,
    comme dans un `QDoubleSpinBox`. La valeur, l'intervalle, les pas, les décimales, l'échelle
    et leurs règles sont communs aux curseurs réels, et décrits dans `QRealSliderMixin`.

    .. rubric:: Graduations

    `QRealSlider` rend aussi réel l'intervalle des graduations, propre à `QSlider`.
    `setTickInterval` le fixe dans l'unité de la valeur : ::

        slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        slider.setTickInterval(0.25)    # une graduation tous les 0.25

    Un intervalle nul, le défaut, laisse le curseur choisir entre le pas simple et le pas de
    page, comme dans `QSlider`. Un intervalle négatif compte comme nul. Un intervalle positif
    suit les règles des pas : il vaut au moins la résolution, et le curseur garde l'intervalle
    demandé pour un changement de décimales. Comme dans `QSlider`, aucun signal n'annonce un
    changement de l'intervalle des graduations.

    En échelle logarithmique, l'intervalle se mesure en décades, comme les pas, et chaque
    échelle garde le sien. Un intervalle nul y donne une graduation par décade, et
    `tickInterval` rend alors ``1.0``. Comme dans `QSlider`, la première graduation est au
    minimum : de ``0.01`` à ``1000``, les graduations tombent sur les puissances de 10.

    See Also:
        `QRealSliderMixin`, `QSlider`, `QDoubleSpinBox`, `QRealScrollBar`, `QRealDial`.
    """

    # To redeclare: Shiboken does not inspect the mixin, and these names already exist (as int)
    # on QAbstractSlider.
    valueChanged = Signal(float, arguments=["value"])
    """Émis quand la valeur change.

    La cause importe peu : l'utilisateur, `setValue`, un nouvel intervalle qui borne la valeur
    ou de nouvelles décimales qui l'arrondissent. Pendant un glissement sans suivi
    (`QAbstractSlider.setTracking`), il n'est émis qu'au relâchement de la poignée.

    Args:
        value: La nouvelle valeur.
    """
    sliderMoved = Signal(float, arguments=["position"])
    """Émis quand la poignée bouge pendant que l'utilisateur la tient, en la faisant glisser.

    Args:
        position: La nouvelle position de la poignée.
    """
    rangeChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les bornes changent, par un mutateur ou par un changement de décimales.

    Args:
        minimum: La nouvelle borne inférieure.
        maximum: La nouvelle borne supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change.

    `rangeChanged` et `valueChanged` suivent si les bornes ou la valeur ont été arrondies.

    Args:
        decimals: Le nouveau nombre de décimales.
    """
    scaleChanged = Signal(QRealSliderMixin.Scale, arguments=["scale"])
    """Émis quand l'échelle change. La valeur et les bornes restent les mêmes.

    Args:
        scale: La nouvelle échelle.
    """

    # -- Ticks -----------------------------------------------------------------

    # A real slider counts its ticks in the unit of its value, a float, where QSlider returns
    # an int: the incompatible override is the point of the class, as for `value`.
    @override
    def tickInterval(self) -> float:  # pyright: ignore[reportIncompatibleMethodOverride]
        """L'intervalle entre deux graduations, dans l'unité de la valeur.

        En logarithmique, il se mesure en décades. ``0.0`` laisse le curseur choisir entre le pas simple et le pas de page. Sinon,
        l'intervalle rendu est celui qui s'applique : arrondi aux décimales, au moins la
        résolution, et plafonné à ce que Qt peut compter.

        Par défaut : ``0.0``. En logarithmique, ``1.0``, une graduation par décade.
        """
        return self._lengthFromBase(self.__baseTickInterval())

    @override
    @Slot(float)
    def setTickInterval(self, interval: float) -> None:
        """Change l'intervalle entre deux graduations, pour l'échelle courante.

        ``0`` ou un intervalle négatif laisse le curseur choisir, ou donne une graduation par
        décade en logarithmique. Un intervalle positif vaut au moins la résolution. L'intervalle
        demandé est gardé pour un changement de décimales, et pour un retour à cette échelle.

        Args:
            interval: Le nouvel intervalle, dans l'unité de la valeur, en décades en
                logarithmique.

        Raises:
            TypeError: Si *interval* n'est pas un nombre, ou si c'est un `bool`.
            ValueError: Si *interval* n'est pas fini.
        """
        self._toBase(interval, self._decimals)       # type and finiteness
        self.__requestedTickIntervals = {**self.__requestedTickIntervals, self.scale(): max(0.0, float(interval))}
        self._applyBaseSteps()

    # -- Private ---------------------------------------------------------------

    # Class-level default: `_applyBaseSteps` reads it during the mixin's `__init__`, before any
    # instance attribute of this class could be set. Read-only: `setTickInterval` replaces it
    # with the instance's own mapping, one interval per scale (their units differ).
    __requestedTickIntervals: Mapping[QRealSliderMixin.Scale, float] = MappingProxyType({})

    # Same aliasing as in the mixin (see the comment above its aliases): tickInterval exists
    # only on QSlider.
    __baseTickInterval = QSlider.tickInterval
    __setBaseTickInterval = QSlider.setTickInterval

    @override
    def _applyBaseSteps(self) -> None:
        """Transmet à Qt les pas demandés, puis l'intervalle des graduations, dans la résolution courante."""
        super()._applyBaseSteps()
        t = self.__requestedTickIntervals.get(self.scale(), 0.0)
        if t == 0 and self.scale() is QRealSliderMixin.Scale.Logarithmic:
            t = 1.0                              # one tick per decade
        base = 0 if t == 0 else max(1, self._lengthToBase(t))
        self.__setBaseTickInterval(min(base, self._IntMax))


class QRealScrollBar(QRealSliderMixin, QScrollBar):  # pyright: ignore[reportIncompatibleMethodOverride]
    """Barre de défilement dont la valeur est un nombre réel.

    `QScrollBar` ne porte que des entiers. `QRealScrollBar` s'emploie comme lui, sous les mêmes
    noms, mais sa valeur, ses bornes et ses pas sont des nombres réels. Elle convient pour
    parcourir une grandeur continue, comme le temps d'un enregistrement ou l'abscisse d'un long
    tracé. Son constructeur est celui de `QScrollBar` : il reçoit l'orientation et le widget
    parent.

    Comme dans `QScrollBar`, `pageStep` fixe aussi la longueur de la poignée, qui représente la
    partie visible, dans l'unité de la valeur. Pour une fenêtre de largeur *w* qui parcourt une
    grandeur de longueur *L*, on règle l'intervalle de ``0`` à ``L - w`` et le pas de page à
    *w*. La valeur est alors le début de la fenêtre.

    La valeur, l'intervalle, les pas, les décimales, l'échelle et leurs règles sont communs aux
    curseurs réels, et décrits dans `QRealSliderMixin`.

    See Also:
        `QRealSliderMixin`, `QScrollBar`, `QRealSlider`, `QRealDial`.
    """

    valueChanged = Signal(float, arguments=["value"])
    """Émis quand la valeur change.

    La cause importe peu : l'utilisateur, `setValue`, un nouvel intervalle qui borne la valeur
    ou de nouvelles décimales qui l'arrondissent. Pendant un glissement sans suivi
    (`QAbstractSlider.setTracking`), il n'est émis qu'au relâchement de la poignée.

    Args:
        value: La nouvelle valeur.
    """
    sliderMoved = Signal(float, arguments=["position"])
    """Émis quand la poignée bouge pendant que l'utilisateur la tient, en la faisant glisser.

    Args:
        position: La nouvelle position de la poignée.
    """
    rangeChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les bornes changent, par un mutateur ou par un changement de décimales.

    Args:
        minimum: La nouvelle borne inférieure.
        maximum: La nouvelle borne supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change.

    `rangeChanged` et `valueChanged` suivent si les bornes ou la valeur ont été arrondies.

    Args:
        decimals: Le nouveau nombre de décimales.
    """
    scaleChanged = Signal(QRealSliderMixin.Scale, arguments=["scale"])
    """Émis quand l'échelle change. La valeur et les bornes restent les mêmes.

    Args:
        scale: La nouvelle échelle.
    """


class QRealDial(QRealSliderMixin, QDial):  # pyright: ignore[reportIncompatibleMethodOverride]
    """Bouton rotatif dont la valeur est un nombre réel.

    `QDial` ne porte que des entiers. `QRealDial` s'emploie comme lui, sous les mêmes noms,
    mais sa valeur, ses bornes et ses pas sont des nombres réels. Il convient à une consigne
    qu'on règle d'un geste, comme une température ou un volume. Son constructeur est celui de
    `QDial` : il reçoit le widget parent.

    La valeur, l'intervalle, les pas, les décimales, l'échelle et leurs règles sont communs aux
    curseurs réels, et décrits dans `QRealSliderMixin`.

    .. rubric:: Crans

    `QRealDial` rend aussi réel l'écart entre deux crans, propre à `QDial`. `notchSize` est en
    lecture seule, comme dans Qt : Qt le déduit de l'écart visé en pixels
    (`QDial.setNotchTarget`), de la taille du cadran, de l'intervalle et des pas. Il vaut
    toujours un multiple non nul de `singleStep`. L'écart visé reste en pixels : agrandir le
    cadran ou changer les pas change donc `notchSize`. `QDial.setNotchesVisible` affiche les
    crans. En échelle logarithmique, `notchSize` se mesure en décades, comme les pas.

    See Also:
        `QRealSliderMixin`, `QDial`, `QRealSlider`, `QRealScrollBar`.
    """

    valueChanged = Signal(float, arguments=["value"])
    """Émis quand la valeur change.

    La cause importe peu : l'utilisateur, `setValue`, un nouvel intervalle qui borne la valeur
    ou de nouvelles décimales qui l'arrondissent. Pendant une rotation sans suivi
    (`QAbstractSlider.setTracking`), il n'est émis qu'au relâchement du bouton.

    Args:
        value: La nouvelle valeur.
    """
    sliderMoved = Signal(float, arguments=["position"])
    """Émis quand le bouton tourne pendant que l'utilisateur le tient.

    Args:
        position: La nouvelle position du bouton.
    """
    rangeChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les bornes changent, par un mutateur ou par un changement de décimales.

    Args:
        minimum: La nouvelle borne inférieure.
        maximum: La nouvelle borne supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change.

    `rangeChanged` et `valueChanged` suivent si les bornes ou la valeur ont été arrondies.

    Args:
        decimals: Le nouveau nombre de décimales.
    """
    scaleChanged = Signal(QRealSliderMixin.Scale, arguments=["scale"])
    """Émis quand l'échelle change. La valeur et les bornes restent les mêmes.

    Args:
        scale: La nouvelle échelle.
    """

    # -- Notches ---------------------------------------------------------------

    # A real dial measures its notches in the unit of its value, a float, where QDial returns
    # an int: the incompatible override is the point of the class, as for `value`.
    @override
    def notchSize(self) -> float:  # pyright: ignore[reportIncompatibleMethodOverride]
        """L'écart entre deux crans, dans l'unité de la valeur : un multiple non nul de `singleStep`.

        En logarithmique, il se mesure en décades.
        """
        return self._lengthFromBase(self.__baseNotchSize())

    # -- Private ---------------------------------------------------------------

    # Same aliasing as in the mixin (see the comment above its aliases): notchSize exists
    # only on QDial.
    __baseNotchSize = QDial.notchSize


# For type checking only (no effect at runtime): "any of the three controls". The mixin has no Qt base,
# so this union is what lets a checker see both the real API and the Qt API (`setEnabled`, `connect`...).
type QRealControl = QRealSlider | QRealScrollBar | QRealDial
