"""Relier un `QDomainExplorerBox` à un widget à intervalle : `QRangeDomainBinding`.

Une seule liaison sert toute la famille : `QRangeSlider`, `QRangeSpinBox`, `QRangeSliderSpinBox`
et leurs versions réelles. Le domaine pilote une propriété de l'intervalle choisi : sa borne
inférieure, sa borne supérieure ou son centre. Ici, l'explorateur balaie l'intervalle sans
changer sa longueur : ::

    box = QRealRangeSliderSpinBox()
    box.setLimits(-5.0, 5.0)
    explorer = QDomainExplorerBox()
    explorer.setBinding(QRangeDomainBinding(box))

Dépendances locales : c'est un binding. Il relie `QDomainBinding` (`q_domain_explorer_box`) à
la famille des widgets à intervalle, dont il emprunte le type
`QAbstractRangeSlider.CollisionMode` (`q_range_slider`). Il écrit les nombres de ses
infobulles comme la famille les écrit, par `QIntervalFormat.textFromNumber`
(`core/q_interval_format`).
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Protocol, override, runtime_checkable

from PySide6.QtCore import QLocale, QObject, Slot

from ..core.q_interval_format import QIntervalFormat
from .q_domain_explorer_box import QDomainBinding
from .q_range_slider import QAbstractRangeSlider


# Defined before the binding, which names it in its base class (evaluated at its creation).
class _QRangeElement(Protocol):
    """Ce qu'une liaison lit et règle dans un widget à intervalle, entier ou réel.

    `QRangeSlider`, `QRangeSpinBox`, `QRangeSliderSpinBox` et leurs versions réelles le
    satisfont, sans ancêtre commun qui le dise.
    """

    def locale(self) -> QLocale: ...
    def limits(self) -> tuple[float, float]: ...
    def range(self) -> tuple[float, float]: ...
    def resolution(self) -> float: ...
    def overlapAllowed(self) -> bool: ...
    def collisionMode(self) -> QAbstractRangeSlider.CollisionMode: ...
    def setLowerValue(self, lower: float, /) -> None: ...
    def setUpperValue(self, upper: float, /) -> None: ...
    def moveLowerValue(self, lower: float, /) -> None: ...


class QRangeDomainBinding(QDomainBinding[_QRangeElement, float]):
    """Le binding d'un widget à intervalle : il balaie une borne ou le centre de l'intervalle choisi.

    La cible, `target`, dit quelle propriété de l'intervalle choisi le domaine pilote. Elle se
    choisit à la construction, `Target.Center` par défaut, et se change à tout moment par
    `setTarget`. Le domaine s'y adapte aussitôt, puisque `QDomainExplorerBox` relit sa taille et
    sa position à chaque usage.

    .. list-table::
       :header-rows: 1
       :widths: 25 30 45

       * - Cible
         - Mutateur du widget
         - Longueur de l'intervalle
       * - `Target.Center`
         - ``moveLowerValue``
         - Gardée : tout l'intervalle se déplace.
       * - `Target.LowerValue`
         - ``setLowerValue``
         - Change.
       * - `Target.UpperValue`
         - ``setUpperValue``
         - Change.

    .. rubric:: Positions

    Le domaine compte une position par pas du widget, sa résolution : ``1`` en entier,
    ``10 ** -decimals`` en réel. Il ne compte que les positions atteignables, pour que
    l'aller-retour ``setIndex(i)`` puis `index` redonne exactement *i*.

    Avec `Target.Center`, une position est un placement de l'intervalle entre les limites, à
    longueur constante. Le domaine compte ``(maximum - minimum - length) / resolution + 1``
    positions, et change quand la longueur change. Avec `Target.LowerValue`, le domaine va du
    minimum jusqu'à la borne supérieure en mode ``Blocking``, moins un pas si l'égalité est
    interdite, et jusqu'au maximum en mode ``Pushing``. Dans ce mode, la borne poussée ne revient
    pas d'elle-même : un balayage aller-retour rétrécit l'intervalle. C'est la règle du widget.
    `Target.UpperValue` est symétrique.

    .. rubric:: Valeurs

    La valeur d'une position est celle de la propriété visée : la borne inférieure, la borne
    supérieure ou le centre. Le centre peut tomber entre deux pas, comme 3.5 pour [2, 5]. La
    valeur par défaut se donne donc dans l'unité de la cible, et elle est gardée telle quelle : un
    changement de cible ne l'efface pas, mais change son sens. Non définie, elle suit la première
    position.

    Toute modification passe par un mutateur du widget : celui-ci émet ses signaux une seule fois
    par déplacement.

    .. rubric:: Infobulles des repères

    L'infobulle d'un repère nomme la cible et donne la valeur où il la mène : « center = 2.5 »,
    « lower = 1 » ou « upper = 4.25 ». Le nombre a les décimales du widget, une de plus pour un
    centre qui tombe entre deux pas, et la marque décimale de sa langue, `QWidget.locale`.

    Le suffixe d'une boîte à intervalle, souvent une unité, suit le nombre : « center = 2.5 Hz ».
    Le préfixe n'est pas repris. Dans la boîte, il précède l'intervalle entier et le nomme souvent,
    comme ``x ∈`` : placé devant un seul nombre, il dirait autre chose. Un `QRangeSlider` n'a ni
    préfixe ni suffixe.

    L'infobulle est composée au survol : elle suit un changement de cible, de longueur, de
    décimales, de limites ou de suffixe.

    See Also:
        `QDomainExplorerBox`, `QDomainBinding`.
    """

    class Target(Enum):
        """La propriété de l'intervalle choisi que pilote le domaine."""

        LowerValue = 0
        """La borne inférieure ; la longueur change."""
        UpperValue = 1
        """La borne supérieure ; la longueur change."""
        Center = 2
        """Le centre ; la longueur est gardée."""

    def __init__(self, element: _QRangeElement, *, target: Target = Target.Center,
                 defaultValue: float | None = None, parent: QObject | None = None) -> None:
        """Construit le binding du widget à intervalle *element*.

        Args:
            element: Le widget à intervalle lié.
            target: La propriété que le domaine pilote.
            defaultValue: La valeur par défaut, dans l'unité de la cible, ou ``None`` pour la
                laisser non définie. Voir `QDomainBinding.setDefaultValue`.
            parent: L'objet parent.
        """
        super().__init__(element, defaultValue=defaultValue, parent=parent)
        self.__target: QRangeDomainBinding.Target = target

    def target(self) -> Target:
        """La propriété de l'intervalle que pilote le domaine.

        Changer de cible adapte aussitôt la taille et la position du domaine.

        Par défaut : `Target.Center`.
        """
        return self.__target

    @Slot(Target)
    def setTarget(self, target: Target) -> None:
        self.__target = target

    # ================================================================== domain

    @override
    def index(self) -> int:
        """La position de la cible, comptée en pas depuis sa première position atteignable.

        Par défaut : celle de l'intervalle choisi du widget.
        """
        lower, upper = self.__steps(self.element().range())
        first, _ = self.__reach()
        return (upper if self.__target == QRangeDomainBinding.Target.UpperValue else lower) - first

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        Target = QRangeDomainBinding.Target
        element = self.element()
        value = self.__valueOf(self.__reach()[0] + index)
        if self.__target == Target.Center:
            element.moveLowerValue(value)
        elif self.__target == Target.LowerValue:
            element.setLowerValue(value)
        else:
            element.setUpperValue(value)

    @override
    def size(self) -> int:
        """Rend le nombre de positions atteignables par la cible."""
        first, last = self.__reach()
        return last - first + 1

    @override
    def valueFromIndex(self, index: int) -> float:
        """Rend la valeur de la cible à la position *index* : une borne, ou le centre."""
        steps = self.__reach()[0] + index
        if self.__target == QRangeDomainBinding.Target.Center:
            lower, upper = self.__steps(self.element().range())
            return (2 * steps + upper - lower) / 2 / 10 ** self.__decimals()
        return self.__valueOf(steps)

    @override
    def indexFromValue(self, value: float) -> int:
        """Rend la position la plus proche de la valeur *value* de la cible."""
        exact = Decimal(value).scaleb(self.__decimals())
        if self.__target == QRangeDomainBinding.Target.Center:
            lower, upper = self.__steps(self.element().range())
            exact -= Decimal(upper - lower) / 2     # the lower bound of an interval centred on value
        return _rounded(exact) - self.__reach()[0]

    # ================================================================ tooltips

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend la cible et la valeur où la mène le repère *index*, comme « center = 2.5 Hz »."""
        position = self._markerIndex(index, markerCount)
        if position is None:
            return None
        Target = QRangeDomainBinding.Target
        steps = self.__reach()[0] + position
        if self.__target == Target.Center:
            lower, upper = self.__steps(self.element().range())
            return self.tr("center = {}").format(self.__text(2 * steps + upper - lower, halves=True))
        label = self.tr("lower = {}") if self.__target == Target.LowerValue else self.tr("upper = {}")
        return label.format(self.__text(steps, halves=False))

    # ================================================================== private

    def __text(self, count: int, *, halves: bool) -> str:
        """Writes *count* steps, or half-steps, as the widget writes a number, suffix included."""
        decimals = self.__decimals()
        value = count / 10 ** decimals
        if halves:
            value /= 2
            if count % 2:
                decimals += 1     # a center between two steps: one more digit, always a 5
        element = self.element()
        suffix = element.suffix() if isinstance(element, _QSuffixedElement) else ""
        return QIntervalFormat.textFromNumber(value, element.locale(), decimals or None) + suffix

    def __decimals(self) -> int:
        """The decimals of a step: 0 for integers."""
        resolution = self.element().resolution()
        return 0 if resolution >= 1 else round(-math.log10(resolution))

    def __steps(self, values: tuple[float, float]) -> tuple[int, int]:
        decimals = self.__decimals()
        return _rounded(Decimal(values[0]).scaleb(decimals)), _rounded(Decimal(values[1]).scaleb(decimals))

    def __valueOf(self, steps: int) -> float:
        """A value in the element's own kind of number: an int for an integer widget."""
        decimals = self.__decimals()
        return steps if decimals == 0 else steps / 10 ** decimals

    def __reach(self) -> tuple[int, int]:
        """The first and last reachable positions of the target, in steps."""
        Target = QRangeDomainBinding.Target
        element = self.element()
        minimum, maximum = self.__steps(element.limits())
        lower, upper = self.__steps(element.range())
        gap = 0 if element.overlapAllowed() else min(1, maximum - minimum)
        pushing = element.collisionMode() == QAbstractRangeSlider.CollisionMode.Pushing
        if self.__target == Target.Center:
            return minimum, maximum - (upper - lower)
        if self.__target == Target.LowerValue:
            return minimum, (maximum if pushing else upper) - gap
        return (minimum if pushing else lower) + gap, maximum


@runtime_checkable
class _QSuffixedElement(Protocol):
    """Un widget à intervalle qui écrit un suffixe après l'intervalle : les boîtes à intervalle.

    `QRangeSpinBox` et `QRangeSliderSpinBox`, entiers ou réels, l'offrent ; `QRangeSlider` non.
    """

    def suffix(self) -> str: ...


def _rounded(exact: Decimal) -> int:
    """Rounds to an integer, ties away from zero, as the real widgets do."""
    return int(exact.to_integral_value(rounding=ROUND_HALF_UP))
