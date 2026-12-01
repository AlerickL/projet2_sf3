"""Protocoles de comparaison, pour borner un paramètre de type.

Chaque protocole décrit un type dont les valeurs se comparent entre elles par un opérateur :
``<``, ``<=``, ``>`` ou ``>=``. On s'en sert comme borne d'un paramètre de type, comme
`clamp` le fait avec `SupportsLessThan`. `int`, `float` et `str` y conviennent sans en
hériter : un protocole se vérifie par la forme du type, pas par son héritage. La vérification
a lieu à l'analyse statique, par exemple dans Pyright. Ces protocoles ne sont pas
``runtime_checkable`` : `isinstance` ne les accepte pas.

Dépendances locales : aucune.
"""

from typing import Protocol, Self


class SupportsLessThan(Protocol):
    """Type dont les valeurs se comparent entre elles par ``<``."""

    def __lt__(self, other: Self, /) -> bool: ...

class SupportsLessEqualThan(Protocol):
    """Type dont les valeurs se comparent entre elles par ``<=``."""

    def __le__(self, other: Self, /) -> bool: ...

class SupportsGreaterThan(Protocol):
    """Type dont les valeurs se comparent entre elles par ``>``."""

    def __gt__(self, other: Self, /) -> bool: ...

class SupportsGreaterEqualThan(Protocol):
    """Type dont les valeurs se comparent entre elles par ``>=``."""

    def __ge__(self, other: Self, /) -> bool: ...

