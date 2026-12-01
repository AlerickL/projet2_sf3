"""Fonctions utilitaires sur les nombres.

`clamp` ramène une valeur entre deux limites, comme `Interval.clamp`, mais sans construire
d'intervalle.

Dépendances locales : `SupportsLessThan` (`generic/protocols`), qui décrit les valeurs
comparables par ``<``.
"""

from ..generic.protocols import SupportsLessThan


def clamp[T: SupportsLessThan](value: T, min_value: T, max_value: T) -> T:
    """Ramène une valeur entre un minimum et un maximum.

    La valeur est rendue telle quelle si elle est entre les deux limites, bornes comprises.
    Sinon, c'est la limite la plus proche. Les trois arguments sont du même type, comparable par
    ``<`` : des `int`, des `float`, ou tout autre type ordonné. ::

        clamp(15, 0, 10)        # 10
        clamp(-0.5, 0.0, 1.0)   # 0.0
        clamp(4, 0, 10)         # 4

    Si *min_value* dépasse *max_value*, la fonction ne lève rien : elle rend *min_value*.

    Args:
        value: La valeur à ramener.
        min_value: La limite inférieure.
        max_value: La limite supérieure.

    Returns:
        *value* si elle est entre les limites, sinon la limite la plus proche.
    """
    return max(min_value, min(value, max_value))

