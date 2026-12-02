"""Choisir un nombre avec un curseur et une boîte numérique liés.

`QSliderSpinBox` place un curseur et une boîte numérique côte à côte, toujours synchronisés.
L'utilisateur choisit un entier d'un geste ou au clavier, et le programme ne voit qu'un widget,
une valeur et un signal. C'est la classe à connaître. `QRealSliderSpinBox` fait de même avec un
nombre réel, à un nombre de décimales choisi.

`QAbstractSliderSpinBox` est leur base commune. Elle porte toute l'interface, et sert à écrire
une autre combinaison d'un curseur et d'une boîte numérique.

Dépendances locales : ce fichier compose ``QRealSlider`` (``q_real_slider.py``) et hérite de
``QAbstractWidget`` (``q_abstract_widget.py``). C'est sa raison d'être.
"""

from __future__ import annotations

import math
from abc import abstractmethod
from collections.abc import Callable
from typing import TYPE_CHECKING, ClassVar, Protocol, cast, overload

from PySide6.QtCore import QSignalBlocker, Qt, Signal, SignalInstance, Slot
from PySide6.QtWidgets import QAbstractSpinBox, QBoxLayout, QDoubleSpinBox, QSizePolicy, QSlider, QSpinBox, QWidget

from .q_abstract_widget import QAbstractWidget
from .q_real_slider import QRealSlider


class QAbstractSliderSpinBox[T: (int, float)](QAbstractWidget):
    """Base abstraite d'un curseur et d'une boîte numérique côte à côte, qui portent une seule valeur.

    Qt offre deux widgets pour choisir un nombre. Un `QSlider` se règle d'un geste, mais sa
    position reste approximative. Un `QSpinBox` reçoit une valeur exacte, tapée au clavier, mais se
    parcourt lentement. Les placer côte à côte demande de les relier dans les deux sens, sans
    boucle ni signal en double. `QAbstractSliderSpinBox` fait ce travail : le programme ne voit
    qu'un widget, une valeur et un seul signal ``valueChanged``.

    Les deux widgets internes ne sont pas exposés. L'interface reprend les noms de Qt (`value`,
    `setRange`, `singleStep`, `suffix`, `tickInterval`…), avec le type de nombre de la classe
    concrète, noté ``T``. `QSliderSpinBox` porte un entier, avec un `QSlider` et un `QSpinBox`.
    `QRealSliderSpinBox` porte un réel, avec un `QRealSlider` et un `QDoubleSpinBox`. On se sert
    de l'une ou de l'autre. Cette base sert à écrire une autre combinaison.

    .. rubric:: Valeur et intervalle

    Le curseur interne sert de référence. `setValue`, `setRange`, `setMinimum` et `setMaximum`
    suivent ses règles, celles de `QAbstractSlider`. La valeur est bornée à l'intervalle, et un
    maximum inférieur au minimum devient le minimum. `setMinimum` et `setMaximum` déplacent
    l'autre borne au besoin. En réels, les bornes et la valeur sont aussi arrondies aux décimales.
    La boîte numérique reçoit ensuite exactement ce que le curseur a retenu. Une opération refusée
    lève une exception, et ne change ni l'un ni l'autre.

    .. rubric:: Pas

    Le pas simple, `singleStep`, est commun aux deux widgets en échelle linéaire. Il sert aux
    flèches de la boîte numérique, ainsi qu'aux flèches du clavier et à la molette sur le curseur.
    Le pas de page, `pageStep`, ne concerne que le curseur : les touches de page et un clic dans la
    piste. En entiers comme en réels, un pas négatif est pris en valeur absolue, comme dans
    `QSlider`, et un pas nul vaut le plus petit pas, une résolution : ``1`` en entiers, et
    `QRealSliderSpinBox.resolution` en réels, comme dans `QRangeSlider`.

    .. rubric:: Synchronisation et signaux

    Le curseur et la boîte numérique affichent toujours la même valeur, quelle que soit la source
    du changement : l'un ou l'autre widget, un mutateur, un bornage ou un arrondi. Le signal
    ``valueChanged`` est émis une seule fois par changement, et jamais quand la valeur ne change
    pas. Quand les bornes et la valeur changent ensemble, ``rangeChanged`` est émis avant
    ``valueChanged``, comme dans `QAbstractSlider`. Ces deux signaux portent des valeurs de type
    ``T`` : chaque classe concrète les déclare, comme `QSliderSpinBox.valueChanged`.

    .. rubric:: Suivi

    `setTracking` règle à la fois le suivi du curseur (`QAbstractSlider.setTracking`) et celui du
    clavier dans la boîte numérique (`QAbstractSpinBox.setKeyboardTracking`). Avec le suivi, le
    réglage par défaut, la valeur change pendant le glissement de la poignée et à chaque touche
    tapée. Sans le suivi, la boîte numérique montre la position de la poignée pendant le
    glissement, mais la valeur ne change qu'au relâchement. Un nombre tapé ne compte qu'à la
    touche Entrée ou à la perte du focus. Dans les deux cas, les flèches, les touches de page et la
    molette changent la valeur aussitôt, comme dans Qt.

    `editingFinished` marque la fin d'une interaction. Il est émis au relâchement de la poignée,
    après le ``valueChanged`` que ce relâchement provoque. Il est aussi émis quand la boîte
    numérique termine une saisie, à la touche Entrée ou à la perte du focus, comme
    `QAbstractSpinBox.editingFinished`.

    .. rubric:: Affichage et disposition

    La boîte numérique affiche la valeur entre `prefix` et `suffix`, par exemple suivie d'une
    unité. `specialValueText` remplace le minimum par un texte, comme « Auto ». Avec `wrapping`,
    les flèches de la boîte numérique passent d'une borne à l'autre, et le curseur suit. Le
    curseur montre des graduations selon `tickPosition`, espacées de `tickInterval`, en unités de
    valeur.

    `orientation` règle le curseur et la disposition. À l'horizontale, la boîte numérique est à
    droite du curseur. À la verticale, elle est au-dessous. Le widget délègue son focus à la boîte
    numérique (`QWidget.setFocusProxy`) : lui donner le focus le donne à la boîte numérique.

    .. rubric:: Écrire une autre combinaison

    Une classe dérivée fournit deux choses. D'abord ses deux widgets internes : elle les crée dans
    son constructeur, les règle au besoin, puis les passe à celui de cette base. Le curseur est un
    `QSlider`, ou une classe qui en dérive, et la boîte numérique un `QSpinBox` ou un
    `QDoubleSpinBox`. Le constructeur les annonce par deux protocoles, `ValueSlider` et
    `ValueControl`, qui nomment leurs membres porteurs d'une valeur de type ``T``. Les bornes, la
    valeur et les pas du curseur deviennent ceux du widget, et la boîte numérique garde ses autres
    réglages, comme son suffixe. Ensuite ses deux
    signaux typés, ``valueChanged`` et ``rangeChanged``, déclarés comme attributs de classe. Ce
    sont les membres abstraits de la base : tant que l'un d'eux manque, instancier la classe lève
    `TypeError` en le nommant (voir `QAbstractWidget`). Pour un pourcentage entier : ::

        class QPercentSliderSpinBox(QAbstractSliderSpinBox[int]):
            valueChanged = Signal(int, arguments=["value"])
            rangeChanged = Signal(int, int, arguments=["minimum", "maximum"])

            def __init__(self, parent: QWidget | None = None) -> None:
                slider = QSlider()
                slider.setRange(0, 100)
                spinBox = QSpinBox()
                spinBox.setSuffix(" %")
                super().__init__(slider, spinBox, parent=parent)

    Une classe qui dérive d'une classe concrète hérite de ses signaux, et n'a rien à redéclarer.

    See Also:
        `QSliderSpinBox`, `QRealSliderSpinBox`, `QAbstractWidget`, `QSlider`, `QSpinBox`.
    """

    # =================================================================== types

    class ValueControl[V](Protocol):
        """Protocole des membres qui portent une valeur de type ``V``, communs aux deux widgets internes.

        Les types de Qt ne disent pas le type de la valeur. `QSlider.value` rend un ``int``, même
        quand `QRealSlider` le redéfinit pour rendre un ``float``. `QSpinBox` et `QDoubleSpinBox`
        n'ont pas d'ancêtre commun qui porte une valeur. Ce protocole nomme les membres qu'ils
        partagent, avec le type ``V`` de leur valeur. `QSlider` et `QSpinBox` le satisfont avec
        ``int``, `QRealSlider` et `QDoubleSpinBox` avec ``float``.

        Le protocole est structurel : un widget le satisfait par ses membres, sans en hériter. Le
        constructeur de `QAbstractSliderSpinBox` type ainsi sa boîte numérique, comme
        ``ValueControl[T]``. Il sert au contrôle des types. À l'exécution, le constructeur vérifie
        plutôt la classe Qt du widget.

        See Also:
            `QAbstractSliderSpinBox.ValueSlider`, `QAbstractSliderSpinBox`.
        """

        def value(self) -> V:
            """La valeur du widget.

            Par défaut : celle du widget qui satisfait le protocole, ``0`` pour un `QSpinBox` neuf.
            """
            ...

        def setValue(self, value: V, /) -> None: ...

        def minimum(self) -> V:
            """La borne inférieure de l'intervalle."""
            ...

        def maximum(self) -> V:
            """La borne supérieure de l'intervalle."""
            ...

        def setRange(self, minimum: V, maximum: V, /) -> None:
            """Fixe les deux bornes de l'intervalle.

            Args:
                minimum: La borne inférieure.
                maximum: La borne supérieure.
            """

        def singleStep(self) -> V:
            """Le pas simple, celui des flèches.

            Par défaut : celui du widget qui satisfait le protocole, ``1`` pour un `QSpinBox` neuf.
            """
            ...

        def setSingleStep(self, step: V, /) -> None: ...

    class ValueSlider[V](ValueControl[V], Protocol):
        """Protocole des membres qui portent une valeur de type ``V``, propres au curseur interne.

        Il ajoute à `QAbstractSliderSpinBox.ValueControl` la position de la poignée, le pas de
        page et l'écart des graduations. `QSlider` le satisfait avec ``int``, `QRealSlider` avec
        ``float``. Le constructeur de `QAbstractSliderSpinBox` type ainsi son curseur, comme
        ``ValueSlider[T]``.

        See Also:
            `QAbstractSliderSpinBox.ValueControl`, `QAbstractSliderSpinBox`.
        """

        def sliderPosition(self) -> V:
            """La position de la poignée, qui diffère de la valeur pendant un glissement sans suivi."""
            ...

        def pageStep(self) -> V:
            """Le pas de page, celui des touches de page et d'un clic dans la piste.

            Par défaut : celui du widget qui satisfait le protocole, ``10`` pour un `QSlider` neuf.
            """
            ...

        def setPageStep(self, step: V, /) -> None: ...

        def tickInterval(self) -> V:
            """L'écart entre deux graduations, ``0`` pour un écart que le curseur choisit.

            Par défaut : celui du widget qui satisfait le protocole, ``0`` pour un `QSlider` neuf.
            """
            ...

        def setTickInterval(self, interval: V, /) -> None: ...

    # ================================================================= signals

    editingFinished = Signal()
    """Émis à la fin d'une interaction : au relâchement de la poignée, ou quand la boîte numérique
    termine une saisie (touche Entrée, perte du focus)."""

    # Abstract members: the typed signals, which a generic base cannot declare (`Signal(T)` does
    # not exist). At run time, an abstract property is the standard way to require an attribute
    # from a subclass, which replaces it with its `Signal` (these bodies never run). A type
    # checker rejects a `Signal` replacing a property, so it is shown the class attribute instead.
    # That declaration carries the docstring of the signal, for the hover and the site.
    if TYPE_CHECKING:
        valueChanged: ClassVar[Signal]
        """Émis une seule fois à chaque changement de la valeur, quelle qu'en soit la cause.

        Args:
            value: La nouvelle valeur.
        """
        rangeChanged: ClassVar[Signal]
        """Émis quand les bornes changent, avant `valueChanged` si la valeur change aussi.

        Args:
            minimum: La nouvelle borne inférieure.
            maximum: La nouvelle borne supérieure.
        """
    else:
        @property
        @abstractmethod
        def valueChanged(self) -> SignalInstance:
            """Le signal ``valueChanged(T)``, que chaque classe concrète déclare."""

        @property
        @abstractmethod
        def rangeChanged(self) -> SignalInstance:
            """Le signal ``rangeChanged(T, T)``, que chaque classe concrète déclare."""

    def __init__(self, slider: QAbstractSliderSpinBox.ValueSlider[T],
                 spinBox: QAbstractSliderSpinBox.ValueControl[T],
                 orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit le widget à partir des deux widgets internes que fournit la classe dérivée.

        Les bornes, la valeur et les pas initiaux sont ceux du curseur, que la boîte numérique
        reprend. Les deux widgets deviennent des enfants de ce widget, qui ne les expose pas.

        Args:
            slider: Le curseur interne, un `QSlider` qui porte des valeurs de type ``T`` (voir
                `ValueSlider`).
            spinBox: La boîte numérique interne, un `QSpinBox` ou un `QDoubleSpinBox` qui porte
                des valeurs de type ``T`` (voir `ValueControl`).
            orientation: L'orientation du curseur, qui fixe aussi la disposition.
            parent: Le widget parent, ou ``None``.

        Raises:
            TypeError: Si *slider* n'est pas un `QSlider`, ou si *spinBox* n'est ni un `QSpinBox`
                ni un `QDoubleSpinBox`.
        """
        super().__init__(parent)
        # Two views of each internal widget: the protocol types the members that carry a T
        # (QSlider alone would say int), the Qt type the members that carry no value. The
        # protocol views are taken first: the isinstance checks below narrow the arguments to
        # their Qt types, which say int or float instead of T.
        self.__slider: QAbstractSliderSpinBox.ValueSlider[T] = slider
        self.__spinBox: QAbstractSliderSpinBox.ValueControl[T] = spinBox
        if not isinstance(slider, QSlider):
            raise TypeError("slider must be a QSlider.")
        if not isinstance(spinBox, (QSpinBox, QDoubleSpinBox)):
            raise TypeError("spinBox must be a QSpinBox or a QDoubleSpinBox.")
        self.__sliderWidget: QSlider = slider
        self.__spinBoxWidget: QSpinBox | QDoubleSpinBox = spinBox

        self.__layout: QBoxLayout = QBoxLayout(QBoxLayout.Direction.LeftToRight, self)
        self.__layout.setContentsMargins(0, 0, 0, 0)
        self.__layout.addWidget(slider, 1)
        self.__layout.addWidget(spinBox)
        self.setFocusProxy(spinBox)

        self.__syncSpinBox()
        slider.valueChanged.connect(self.__copySliderValue)
        slider.sliderMoved.connect(self.__showSliderPosition)
        slider.sliderReleased.connect(self.__commitSliderPosition)
        spinBox.valueChanged.connect(self.__copySpinBoxValue)
        spinBox.editingFinished.connect(self.editingFinished)
        self.setOrientation(orientation)

    # ============================================================ value, range

    def value(self) -> T:
        """La valeur du widget.

        Sans le suivi, c'est la valeur retenue, et non la position de la poignée pendant un
        glissement. Voir `hasTracking`.

        Par défaut : celle du curseur interne, ``0`` dans `QSliderSpinBox` et ``0.0`` dans
        `QRealSliderSpinBox`.
        """
        return self.__slider.value()

    # Slots typed `object`: the slot is shared by the int and the float subclasses.
    @Slot(object)
    def setValue(self, value: T) -> None:
        """Fixe la valeur, bornée à l'intervalle. En réels, elle est aussi arrondie aux décimales.

        Args:
            value: La nouvelle valeur.

        Raises:
            TypeError: Si *value* n'est pas un nombre.
            OverflowError: En entiers, si *value* ne tient pas dans un ``int`` C++ de 32 bits,
                NaN compris.
            ValueError: En réels, si *value* est NaN ou infini.
        """
        self._applyAndReport(lambda: self.__slider.setValue(value))

    def minimum(self) -> T:
        """La borne inférieure de l'intervalle.

        Par défaut : celle du curseur interne, ``0`` dans `QSliderSpinBox` et ``0.0`` dans
        `QRealSliderSpinBox`.
        """
        return self.__slider.minimum()

    @Slot(object)
    def setMinimum(self, minimum: T) -> None:
        """Fixe la borne inférieure. Si elle dépasse le maximum, le maximum la rejoint.

        Args:
            minimum: La nouvelle borne inférieure.

        Raises:
            TypeError: Si *minimum* n'est pas un nombre.
            OverflowError: En entiers, si *minimum* ne tient pas dans un ``int`` C++ de 32 bits.
            ValueError: En réels, si *minimum* n'est pas fini, ou si l'intervalle compterait trop
                de pas.
        """
        self.setRange(minimum, max(self.maximum(), minimum))

    def maximum(self) -> T:
        """La borne supérieure de l'intervalle.

        Par défaut : celle du curseur interne, ``99`` dans `QSliderSpinBox` et ``1.0`` dans
        `QRealSliderSpinBox`.
        """
        return self.__slider.maximum()

    @Slot(object)
    def setMaximum(self, maximum: T) -> None:
        """Fixe la borne supérieure. Si elle est sous le minimum, le minimum la rejoint.

        Args:
            maximum: La nouvelle borne supérieure.

        Raises:
            TypeError: Si *maximum* n'est pas un nombre.
            OverflowError: En entiers, si *maximum* ne tient pas dans un ``int`` C++ de 32 bits.
            ValueError: En réels, si *maximum* n'est pas fini, ou si l'intervalle compterait trop
                de pas.
        """
        self.setRange(min(self.minimum(), maximum), maximum)

    @Slot(object, object)
    def setRange(self, minimum: T, maximum: T) -> None:
        """Fixe les deux bornes de l'intervalle.

        Un maximum inférieur au minimum devient le minimum, comme dans `QAbstractSlider.setRange`.
        La valeur est bornée au nouvel intervalle. ``rangeChanged`` puis ``valueChanged`` sont
        émis, chacun seulement si ce qu'il rapporte a changé.

        Args:
            minimum: La borne inférieure.
            maximum: La borne supérieure.

        Raises:
            TypeError: Si une borne n'est pas un nombre.
            OverflowError: En entiers, si une borne ne tient pas dans un ``int`` C++ de 32 bits.
            ValueError: En réels, si une borne n'est pas finie, ou si l'intervalle compterait trop
                de pas.
        """
        self._applyAndReport(lambda: self.__slider.setRange(minimum, max(minimum, maximum)))

    # =================================================================== steps

    def singleStep(self) -> T:
        """Le pas simple, commun aux deux widgets.

        Il sert aux flèches de la boîte numérique, ainsi qu'aux flèches du clavier et à la molette
        sur le curseur. En réels, c'est le pas appliqué, qui vaut au moins
        `QRealSliderSpinBox.resolution`. En échelle logarithmique, il se mesure en décades, vaut
        au moins ``0.001`` et ne règle que le curseur (voir `QRealSliderSpinBox`).

        Par défaut : ``1`` dans `QSliderSpinBox` et ``0.01`` dans `QRealSliderSpinBox`.
        """
        return self.__slider.singleStep()

    @Slot(object)
    def setSingleStep(self, step: T) -> None:
        """Fixe le pas simple des deux widgets.

        Un pas négatif est pris en valeur absolue, comme dans `QSlider`, et un pas nul vaut une
        résolution. En réels, le pas vaut au moins un pas de la résolution. Le pas demandé est
        gardé : il revient si les décimales augmentent.

        Args:
            step: Le nouveau pas.

        Raises:
            TypeError: Si *step* n'est pas un nombre.
            OverflowError: En entiers, si *step* ne tient pas dans un ``int`` C++ de 32 bits, NaN
                compris.
            ValueError: En réels, si *step* n'est pas fini.
        """
        checked = self.__checkedStep(step)
        self._applyAndReport(lambda: self.__slider.setSingleStep(checked))

    def pageStep(self) -> T:
        """Le pas de page du curseur, pour les touches de page et un clic dans la piste.

        La boîte numérique ne s'en sert pas. En réels, c'est le pas appliqué, qui vaut au moins
        `QRealSliderSpinBox.resolution`. En échelle logarithmique, il se mesure en décades et vaut
        au moins ``0.001``.

        Par défaut : ``10`` dans `QSliderSpinBox` et ``0.1`` dans `QRealSliderSpinBox`.
        """
        return self.__slider.pageStep()

    @Slot(object)
    def setPageStep(self, step: T) -> None:
        """Fixe le pas de page du curseur.

        Un pas négatif est pris en valeur absolue, et un pas nul vaut une résolution. En réels, le
        pas vaut au moins un pas de la résolution, et le pas demandé est gardé pour un changement
        de décimales.

        Args:
            step: Le nouveau pas de page.

        Raises:
            TypeError: Si *step* n'est pas un nombre.
            OverflowError: En entiers, si *step* ne tient pas dans un ``int`` C++ de 32 bits, NaN
                compris.
            ValueError: En réels, si *step* n'est pas fini.
        """
        self.__slider.setPageStep(self.__checkedStep(step))

    # ================================================================ tracking

    def hasTracking(self) -> bool:
        """Vrai si la valeur suit le glissement de la poignée et la frappe au clavier.

        Le réglage vaut pour les deux widgets. Voir la description détaillée, « Suivi ».

        Par défaut : ``True``.
        """
        return self.__sliderWidget.hasTracking()

    @Slot(bool)
    def setTracking(self, enable: bool) -> None:
        self.__sliderWidget.setTracking(enable)
        self.__spinBoxWidget.setKeyboardTracking(enable)

    # ========================================================= spin box display

    def prefix(self) -> str:
        """Le texte affiché devant la valeur, dans la boîte numérique.

        Par défaut : une chaîne vide.
        """
        return self.__spinBoxWidget.prefix()

    @Slot(str)
    def setPrefix(self, text: str) -> None:
        self.__spinBoxWidget.setPrefix(text)

    def suffix(self) -> str:
        """Le texte affiché après la valeur, dans la boîte numérique, souvent une unité.

        Par défaut : une chaîne vide.
        """
        return self.__spinBoxWidget.suffix()

    @Slot(str)
    def setSuffix(self, text: str) -> None:
        self.__spinBoxWidget.setSuffix(text)

    def specialValueText(self) -> str:
        """Le texte que la boîte numérique affiche à la place du minimum, comme « Auto ».

        Une chaîne vide affiche le minimum comme toute autre valeur.

        Par défaut : une chaîne vide.
        """
        return self.__spinBoxWidget.specialValueText()

    @Slot(str)
    def setSpecialValueText(self, text: str) -> None:
        self.__spinBoxWidget.setSpecialValueText(text)

    def wrapping(self) -> bool:
        """Vrai si les flèches de la boîte numérique passent d'une borne à l'autre.

        Le curseur suit la boîte numérique.

        Par défaut : ``False``.
        """
        return self.__spinBoxWidget.wrapping()

    @Slot(bool)
    def setWrapping(self, enable: bool) -> None:
        self.__spinBoxWidget.setWrapping(enable)

    # =========================================================== slider display

    def orientation(self) -> Qt.Orientation:
        """L'orientation du curseur, qui fixe aussi la disposition.

        Par défaut : celle que reçoit le constructeur, `Qt.Orientation.Horizontal` s'il n'en
        reçoit pas.
        """
        return self.__sliderWidget.orientation()

    @Slot(Qt.Orientation)
    def setOrientation(self, orientation: Qt.Orientation) -> None:
        """Oriente le curseur et la disposition.

        À l'horizontale, la boîte numérique est à droite du curseur, et le widget ne s'étire
        qu'en largeur. À la verticale, elle est au-dessous, et le widget ne s'étire qu'en hauteur.
        Comme `QAbstractSlider.setOrientation`, cette fonction remplace la politique de taille du
        widget.

        Args:
            orientation: La nouvelle orientation.
        """
        self.__sliderWidget.setOrientation(orientation)
        if orientation == Qt.Orientation.Horizontal:
            self.__layout.setDirection(QBoxLayout.Direction.LeftToRight)
            self.__layout.setAlignment(self.__sliderWidget, Qt.AlignmentFlag(0))
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        else:
            self.__layout.setDirection(QBoxLayout.Direction.TopToBottom)
            self.__layout.setAlignment(self.__sliderWidget, Qt.AlignmentFlag.AlignHCenter)
            self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def tickPosition(self) -> QSlider.TickPosition:
        """La position des graduations du curseur.

        Par défaut : `QSlider.TickPosition.NoTicks`, sans graduations.
        """
        return self.__sliderWidget.tickPosition()

    @Slot(QSlider.TickPosition)
    def setTickPosition(self, position: QSlider.TickPosition) -> None:
        self.__sliderWidget.setTickPosition(position)

    def tickInterval(self) -> T:
        """L'écart entre deux graduations du curseur, en unités de valeur.

        Avec ``0``, le curseur choisit lui-même l'écart, comme `QSlider`.

        Par défaut : ``0``.
        """
        return self.__slider.tickInterval()

    @Slot(object)
    def setTickInterval(self, interval: T) -> None:
        """Fixe l'écart entre deux graduations du curseur.

        Un écart négatif vaut ``0``. En réels, un écart positif vaut au moins un pas de la
        résolution, et l'écart demandé est gardé pour un changement de décimales.

        Args:
            interval: Le nouvel écart.

        Raises:
            TypeError: Si *interval* n'est pas un nombre.
            ValueError: En réels, si *interval* n'est pas fini.
        """
        self.__slider.setTickInterval(interval)

    # ================================================================ protected

    def _applyAndReport(self, change: Callable[[], object], announce: Callable[[], object] | None = None) -> None:
        """Applique une modification au curseur interne, puis émet ce qui a changé.

        Les deux widgets internes n'émettent rien pendant la modification. La boîte numérique
        reprend ensuite les bornes, le pas simple et la valeur du curseur, même si la
        modification lève une exception. Enfin, ``rangeChanged`` puis ``valueChanged`` sont
        émis, chacun seulement si ce qu'il rapporte a changé. Si la modification lève, rien
        n'est émis et l'exception se propage. Une classe dérivée passe par cette fonction pour
        toute modification qui peut changer les bornes ou la valeur.

        Args:
            change: La modification, appliquée au curseur interne et, au besoin, à la boîte
                numérique.
            announce: Appelé après la modification, avant ``rangeChanged`` et ``valueChanged``.
                `QRealSliderSpinBox.setDecimals` s'en sert pour émettre
                `QRealSliderSpinBox.decimalsChanged` en premier.
        """
        oldRange = (self.minimum(), self.maximum())
        oldValue = self.value()
        with QSignalBlocker(self.__sliderWidget), QSignalBlocker(self.__spinBoxWidget):
            try:
                change()
            finally:
                self.__syncSpinBox()
        if announce is not None:
            announce()
        newRange = (self.minimum(), self.maximum())
        if newRange != oldRange:
            self.rangeChanged.emit(*newRange)
        if self.value() != oldValue:
            self.valueChanged.emit(self.value())

    # ================================================================== private

    def __checkedStep(self, step: T) -> T:
        """Rend la valeur absolue du pas *step* ; un pas nul devient le plus petit pas, une résolution."""
        if step != 0:
            # abs() keeps the type of each constraint, but pyright widens its result to float.
            # Spelling it `-step if step < 0 else step` would type, but turns abs(True) into True.
            return cast(T, abs(step))
        if isinstance(self.__spinBoxWidget, QSpinBox):
            return cast(T, 1)
        # Below any resolution: the real slider rounds it up to one resolution, at any decimals
        # and on either scale, and keeps it as the requested step, as the range widgets keep 0.
        return cast(T, math.ulp(0.0))

    def __syncSpinBox(self) -> None:
        """Recopie dans la boîte numérique les bornes, le pas et la valeur retenus par le curseur."""
        self.__spinBox.setRange(self.__slider.minimum(), self.__slider.maximum())
        self.__spinBox.setSingleStep(self.__slider.singleStep())
        self.__spinBox.setValue(self.__slider.value())

    @Slot(object)
    def __copySliderValue(self, v: T) -> None:
        with QSignalBlocker(self.__spinBoxWidget):
            self.__spinBox.setValue(v)
        self.valueChanged.emit(v)

    @Slot(object)
    def __showSliderPosition(self, position: T) -> None:
        with QSignalBlocker(self.__spinBoxWidget):   # shows the position, even without tracking
            self.__spinBox.setValue(position)

    @Slot()
    def __commitSliderPosition(self) -> None:
        # Qt reports the release before committing the position (without tracking): committing
        # it here keeps valueChanged ahead of editingFinished.
        self.__slider.setValue(self.__slider.sliderPosition())
        self.editingFinished.emit()

    @Slot(object)
    def __copySpinBoxValue(self, v: T) -> None:
        # With keyboard tracking, Qt emits valueChanged again on Enter, unchanged.
        old = self.value()
        with QSignalBlocker(self.__sliderWidget):
            self.__slider.setValue(v)
        if self.value() != old:
            self.valueChanged.emit(self.value())


# -----------------------------------------------------------------------------
#                              Concrete classes
# -----------------------------------------------------------------------------

class QSliderSpinBox(QAbstractSliderSpinBox[int]):
    """Un curseur et une boîte numérique côte à côte, qui portent un seul entier.

    `QSliderSpinBox` réunit un `QSlider` et un `QSpinBox`, toujours synchronisés. L'utilisateur
    choisit un entier en glissant la poignée, ou en le tapant quand il le connaît exactement. Le
    programme lit `value` et se connecte à `valueChanged`, émis une seule fois par changement.
    Toute l'interface vient de `QAbstractSliderSpinBox`, qui décrit la synchronisation, le suivi
    et l'affichage.

    Les valeurs initiales sont celles de `QSlider` : l'intervalle ``[0, 99]``, la valeur ``0``,
    un pas simple de ``1`` et un pas de page de ``10``.

    .. rubric:: Limites

    Ce sont celles de `QSlider` sous PySide6. Une valeur qui ne tient pas dans un ``int`` C++ de
    32 bits, NaN compris, lève `OverflowError`, précédée d'un `RuntimeWarning` de PySide6. Une
    valeur qui n'est pas un nombre lève `TypeError`. Le widget reste alors inchangé. Pour une
    valeur réelle, on emploie `QRealSliderSpinBox`.

    See Also:
        `QRealSliderSpinBox`, `QAbstractSliderSpinBox`, `QSlider`, `QSpinBox`.
    """

    valueChanged = Signal(int, arguments=["value"])
    """Émis une seule fois à chaque changement de la valeur, quelle qu'en soit la cause.

    Args:
        value: La nouvelle valeur.
    """
    rangeChanged = Signal(int, int, arguments=["minimum", "maximum"])
    """Émis quand les bornes changent, avant `valueChanged` si la valeur change aussi.

    Args:
        minimum: La nouvelle borne inférieure.
        maximum: La nouvelle borne supérieure.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit un curseur et une boîte numérique entiers.

        Comme `QSlider`, le constructeur a deux formes : ``QSliderSpinBox(parent)`` et
        ``QSliderSpinBox(orientation, parent)``. Un premier argument qui est un widget, ou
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
                raise TypeError("QSliderSpinBox(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        super().__init__(QSlider(), QSpinBox(), orientation, parent)


class QRealSliderSpinBox(QAbstractSliderSpinBox[float]):
    r"""Un curseur et une boîte numérique côte à côte, qui portent un seul réel.

    `QRealSliderSpinBox` réunit un `QRealSlider`, le curseur réel d'edustem, et un
    `QDoubleSpinBox`, toujours synchronisés. L'utilisateur choisit un réel en glissant la poignée,
    ou en le tapant quand il le connaît exactement. Le programme lit `value` et se connecte à
    `valueChanged`, émis une seule fois par changement. Toute l'interface commune vient de
    `QAbstractSliderSpinBox`, qui décrit la synchronisation, le suivi et l'affichage.

    Les valeurs initiales sont celles de `QRealSlider` : l'intervalle ``[0.0, 1.0]``, la valeur
    ``0.0``, 2 décimales, un pas simple de ``0.01`` et un pas de page de ``0.1``.

    .. rubric:: Décimales et arrondi

    `decimals` fixe la résolution des deux widgets : avec 2 décimales, la valeur avance par pas de
    ``0.01``. `resolution` donne la taille de ce pas. Les deux widgets arrondissent de la même
    façon, celle de `QDoubleSpinBox`. L'arrondi porte sur la valeur binaire du ``float``, et non
    sur son écriture décimale. Avec 2 décimales, ``setValue(2.675)`` retient ``2.67``, car le
    ``float`` 2.675 vaut en réalité 2.67499…

    Changer les décimales exprime les bornes et la valeur dans la nouvelle résolution, en les
    arrondissant au besoin. `decimalsChanged`, `rangeChanged` et `valueChanged` sont alors émis,
    dans cet ordre, chacun seulement si ce qu'il rapporte a changé. Les pas demandés sont gardés :
    un pas simple de ``0.05`` devient ``0.1`` avec 1 décimale, puis redevient ``0.05`` avec
    2 décimales.

    .. rubric:: Échelle logarithmique

    Un réglage qui couvre plusieurs ordres de grandeur, comme une vitesse de ×0.01 à ×1000, se
    lit mieux sur une échelle logarithmique, où chaque décade a la même longueur. `setScale` la
    choisit pour le curseur, une fois le minimum rendu strictement positif : ::

        box.setRange(0.01, 1000.0)
        box.setScale(QRealSliderSpinBox.Scale.Logarithmic)

    Les règles sont celles de `QRealSlider`, décrites dans `QRealSliderMixin`. La valeur garde
    son sens, et la boîte numérique la montre exactement : une valeur tapée est retenue telle
    quelle, arrondie aux décimales. Seule la poignée se place selon le logarithme de la valeur.
    `singleStep` et `pageStep` se mesurent alors en décades, et ne règlent que le curseur. Les
    flèches de la boîte numérique avancent d'un pas adaptatif
    (`QAbstractSpinBox.StepType.AdaptiveDecimalStepType`) : un dixième de la puissance de 10 de
    la valeur, ``0.1`` de ``1`` à ``10``, puis ``1`` de ``10`` à ``100``.

    .. rubric:: Limites

    Ce sont celles de `QRealSlider`, qui travaille en dessous avec des entiers de 32 bits. Les
    bornes, comptées en pas de la résolution, et leur écart doivent tenir dans
    :math:`\pm(2^{31} - 1)`. Les décimales vont de 0 à 15. Au-delà, `ValueError` est levée et le
    widget reste inchangé. Plus l'intervalle est grand, moins il admet de décimales. NaN et
    l'infini lèvent aussi `ValueError`, et une valeur qui n'est pas un nombre lève `TypeError`.

    See Also:
        `QSliderSpinBox`, `QAbstractSliderSpinBox`, `QDoubleSpinBox`.
    """

    Scale = QRealSlider.Scale

    valueChanged = Signal(float, arguments=["value"])
    """Émis une seule fois à chaque changement de la valeur, quelle qu'en soit la cause.

    Un bornage ou un arrondi qui change la valeur l'émet aussi.

    Args:
        value: La nouvelle valeur.
    """
    rangeChanged = Signal(float, float, arguments=["minimum", "maximum"])
    """Émis quand les bornes changent, avant `valueChanged` si la valeur change aussi.

    Args:
        minimum: La nouvelle borne inférieure.
        maximum: La nouvelle borne supérieure.
    """
    decimalsChanged = Signal(int, arguments=["decimals"])
    """Émis quand le nombre de décimales change, avant `rangeChanged` et `valueChanged`.

    Args:
        decimals: Le nouveau nombre de décimales.
    """
    scaleChanged = Signal(QRealSlider.Scale, arguments=["scale"])
    """Émis quand l'échelle du curseur change. La valeur et les bornes restent les mêmes.

    Args:
        scale: La nouvelle échelle.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, orientation: Qt.Orientation = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None: ...

    def __init__(self, orientation: Qt.Orientation | QWidget | None = Qt.Orientation.Horizontal,
                 parent: QWidget | None = None) -> None:
        """Construit un curseur et une boîte numérique réels, à 2 décimales.

        Comme `QSlider`, le constructeur a deux formes : ``QRealSliderSpinBox(parent)`` et
        ``QRealSliderSpinBox(orientation, parent)``. Un premier argument qui est un widget, ou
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
                raise TypeError("QRealSliderSpinBox(parent) prend le parent seul")
            orientation, parent = Qt.Orientation.Horizontal, orientation
        slider = QRealSlider()
        spinBox = QDoubleSpinBox()
        spinBox.setDecimals(slider.decimals())
        super().__init__(slider, spinBox, orientation, parent)
        self.__realSlider: QRealSlider = slider
        self.__doubleSpinBox: QDoubleSpinBox = spinBox

    # ================================================================ decimals

    def decimals(self) -> int:
        """Le nombre de décimales des deux widgets, de 0 à 15.

        Il fixe la résolution : la valeur, les bornes et les pas en sont des multiples.

        Par défaut : ``2``.
        """
        return self.__realSlider.decimals()

    @Slot(int)
    def setDecimals(self, decimals: int) -> None:
        """Fixe le nombre de décimales des deux widgets.

        Les bornes, la valeur et les pas sont exprimés dans la nouvelle résolution, et arrondis
        au besoin. Voir la description détaillée, « Décimales et arrondi ».

        Args:
            decimals: Le nouveau nombre de décimales.

        Raises:
            TypeError: Si *decimals* n'est pas un entier.
            ValueError: Si *decimals* n'est pas entre 0 et 15, ou si l'intervalle compterait trop
                de pas.
        """
        old = self.decimals()

        def change() -> None:
            self.__realSlider.setDecimals(decimals)    # validates first: raises before any change
            self.__doubleSpinBox.setDecimals(decimals)

        def announce() -> None:
            if self.decimals() != old:
                self.decimalsChanged.emit(self.decimals())

        self._applyAndReport(change, announce)

    def resolution(self) -> float:
        """La taille d'un pas de la résolution, :math:`10^{-n}` pour *n* décimales.

        Avec 2 décimales, elle vaut ``0.01``.
        """
        return self.__realSlider.resolution()

    # =================================================================== scale

    def scale(self) -> QRealSlider.Scale:
        """L'échelle du curseur, linéaire ou logarithmique.

        Voir la description détaillée, « Échelle logarithmique ».

        Par défaut : `Scale.Linear`.
        """
        return self.__realSlider.scale()

    @Slot(QRealSlider.Scale)
    def setScale(self, scale: QRealSlider.Scale) -> None:
        """Fixe l'échelle du curseur.

        La valeur et les bornes ne changent pas. En logarithmique, les flèches de la boîte
        numérique avancent d'un pas adaptatif. `scaleChanged` est émis si l'échelle change.

        Args:
            scale: La nouvelle échelle.

        Raises:
            TypeError: Si *scale* n'est pas une valeur de `Scale`.
            ValueError: Si *scale* est `Scale.Logarithmic` et que le minimum est nul ou
                négatif. Le widget reste alors inchangé.
        """
        old = self.scale()

        def change() -> None:
            self.__realSlider.setScale(scale)        # validates first: raises before any change
            self.__doubleSpinBox.setStepType(
                QAbstractSpinBox.StepType.AdaptiveDecimalStepType
                if scale is QRealSlider.Scale.Logarithmic else QAbstractSpinBox.StepType.DefaultStepType)

        def announce() -> None:
            if self.scale() != old:
                self.scaleChanged.emit(self.scale())

        self._applyAndReport(change, announce)
