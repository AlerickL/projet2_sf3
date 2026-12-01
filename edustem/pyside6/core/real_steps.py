"""Arrondi d'un nombre réel en un nombre entier de pas, commun aux widgets réels.

Un widget réel de la bibliothèque, comme `QRealSlider`, `QRealRangeSlider` ou
`QRealRangeSpinBox`, compte ses valeurs en pas de ``10**-decimals``. Tous arrondissent par
`rounded_to_steps`, qui suit la règle de `QDoubleSpinBox`. Pour un même nombre et les mêmes
décimales, ils retiennent donc la même valeur.

Dépendances locales : aucune.
"""

from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal


def rounded_to_steps(value: float, decimals: int) -> int:
    """Arrondit un réel en un nombre entier de pas de ``10**-decimals``, comme `QDoubleSpinBox`.

    L'arrondi porte sur la valeur binaire exacte du `float`, et une égalité s'arrondit en
    s'éloignant de zéro. Ainsi ``0.125``, exact en binaire, donne 13 centièmes. Mais ``2.675``
    vaut en réalité ``2.67499…`` et donne 267 centièmes :

    >>> rounded_to_steps(0.125, 2), rounded_to_steps(2.675, 2), rounded_to_steps(-0.5, 0)
    (13, 267, -1)

    Args:
        value: Le nombre à arrondir, un `float` ou un `int`.
        decimals: Le nombre de décimales d'un pas.

    Returns:
        Le nombre de pas, sans borne.

    Raises:
        TypeError: Si *value* n'est ni un `int` ni un `float`, ou si c'est un `bool`.
        ValueError: Si *value* n'est pas fini.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)): # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"A real value must be an int or a float, got {type(value).__name__}.")
    if not math.isfinite(value):
        raise ValueError("A real value must be finite.")
    return int(Decimal(value).scaleb(decimals).to_integral_value(rounding=ROUND_HALF_UP))
