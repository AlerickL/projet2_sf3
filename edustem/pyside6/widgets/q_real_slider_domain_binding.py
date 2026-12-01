"""Liaison entre `QDomainExplorerBox` et un `QRealControl` : `QRealSliderDomainBinding`.

Dépendances locales : c'est un binding. Il relie `QDomainBinding`
(`q_domain_explorer_box`) à `QRealControl` (`q_real_slider`). Il écrit les
nombres de ses infobulles comme les widgets réels les écrivent, par
`QIntervalFormat.textFromNumber` (`core/q_interval_format`).
"""

from __future__ import annotations

from typing import override

from PySide6.QtCore import Slot

from ..core.q_interval_format import QIntervalFormat
from .q_domain_explorer_box import QDomainBinding
from .q_real_slider import QRealControl


class QRealSliderDomainBinding(QDomainBinding[QRealControl, float]):
    """Implémentation de `QDomainBinding` pour un `QRealControl` (`QRealSlider`,
    `QRealScrollBar`, `QRealDial`).

    Même forme que `QSliderDomainBinding`, mais transposée à un contrôle réel :
    la position dans le domaine correspond à la valeur exprimée en unités de
    résolution (`resolution()`) plutôt qu'à la valeur elle-même. Contrairement
    à `QDoubleSpinBoxDomainBinding`, aucun pas ne doit être fourni ni deviné :
    un `QRealControl` discrétise déjà sa propre plage
    (`decimals()`/`resolution()`). L'index est l'entier interne de Qt, obtenu
    par les conversions `baseFromValue()`/`valueFromBase()` du contrôle
    lui-même : la correspondance est exacte.

    La valeur d'une position est le réel du contrôle. La valeur par défaut se
    donne donc comme un réel, et suit un changement de plage ou de décimales :

    ```python
    slider = QRealSlider()
    slider.setRange(-5.0, 5.0)
    explorer = QDomainExplorerBox()
    explorer.setBinding(QRealSliderDomainBinding(slider, defaultValue=1.0))
    ```

    Le contrôle arrondit toute valeur à ses décimales, comme le fait
    `indexFromValue()` : la position la plus proche d'une valeur par défaut
    est exactement la valeur que le contrôle retiendrait.

    L'infobulle d'un repère est la valeur où il mène, seule, avec les décimales
    du contrôle et la marque décimale de sa langue (`QWidget.locale`) : ``2.50``
    pour deux décimales. Elle est composée au survol : elle suit un changement
    de plage ou de décimales.
    """

    @override
    def index(self) -> int:
        return self.indexFromValue(self.element().value())

    @override
    @Slot(int)
    def setIndex(self, index: int) -> None:
        self.element().setValue(self.valueFromIndex(index))

    @override
    def size(self) -> int:
        return self.element().stepCount() + 1

    @override
    def valueFromIndex(self, index: int) -> float:
        element = self.element()
        return element.valueFromBase(element.baseFromValue(element.minimum()) + index)

    @override
    def indexFromValue(self, value: float) -> int:
        element = self.element()
        return element.baseFromValue(value) - element.baseFromValue(element.minimum())

    @override
    def markerToolTip(self, index: int, markerCount: int) -> str | None:
        """Rend la valeur où mène le repère *index*, aux décimales du contrôle, comme ``2.50``."""
        position = self._markerIndex(index, markerCount)
        if position is None:
            return None
        element = self.element()
        return QIntervalFormat.textFromNumber(self.valueFromIndex(position), element.locale(), element.decimals())
