"""Intervalles fermés de nombres, entiers ou réels.

`Interval` porte les opérations d'un intervalle ``[lower, upper]`` : l'appartenance d'une
valeur, le chevauchement, l'intersection et l'union. On s'en sert par ses deux classes
concrètes : `IntInterval` pour des bornes entières, `RealInterval` pour des bornes réelles.

Dépendances locales : aucune.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Self, cast, override
from collections.abc import Sequence

class Interval[T: (int, float)](ABC):
    """Intervalle fermé de nombres, entre une borne inférieure et une borne supérieure.

    `Interval` est la base abstraite de `IntInterval` et de `RealInterval`. Elle porte les
    opérations communes, et chaque classe dérivée vérifie le type de ses bornes. Le paramètre de
    type ``T`` est le type des bornes, `int` ou `float`.

    Un intervalle se modifie : par ses bornes, `lower` et `upper`, par les deux à la fois,
    `bounds`, ou par `set_bounds`. Dans tous les cas, la borne inférieure ne peut pas dépasser la
    borne supérieure : `ValueError` est levée sinon. Deux intervalles sont égaux quand leurs
    bornes le sont, quel que soit leur type : ``IntInterval(0, 1) == RealInterval(0, 1)`` est
    vrai. Comme un intervalle est modifiable, il n'est pas hachable : il ne sert pas de clé de
    dictionnaire.

    .. rubric:: Opérations

    ``value in interval`` est vrai quand la valeur est dans l'intervalle, bornes comprises.
    `clamp` ramène une valeur dans l'intervalle. `overlaps` dit si deux intervalles ont au moins
    un point commun ; deux intervalles qui se touchent par une borne en ont un. `intersection`
    et `union` rendent un nouvel intervalle, du type de celui sur lequel on les appelle. Elles
    rendent ``None`` quand le résultat n'est pas un intervalle : quand les deux intervalles sont
    disjoints. `replaced` rend une copie dont une borne ou les deux changent. ::

        a = IntInterval(0, 10)
        b = IntInterval(5, 20)
        a.intersection(b)       # [5, 10]
        a.union(b)              # [0, 20]
        a.clamp(15)             # 10

    .. rubric:: Classes dérivées

    Une classe dérivée redéfinit `set_bounds` pour vérifier le type des bornes, puis appelle
    celle de la classe `Interval`. Si elle porte une configuration de plus que les bornes, elle
    redéfinit aussi `_new`, pour que `intersection`, `union` et `replaced` la gardent.

    See Also:
        `IntInterval`, `RealInterval`, `edustem.math.utils.clamp`.
    """

    __slots__ = ("_lower", "_upper")

    def __init__(self, lower: T, upper: T) -> None:
        """Construit un intervalle.

        Args:
            lower: La borne inférieure.
            upper: La borne supérieure.

        Raises:
            ValueError: Si *lower* est plus grand que *upper*.
        """
        self._lower: T
        self._upper: T
        self.set_bounds(lower, upper)

    def _new(self, lower: T, upper: T) -> Self:
        """Construit un nouvel intervalle du même type, avec les bornes *lower* et *upper*.

        `intersection`, `union` et `replaced` construisent leur résultat par cette fonction. Elle
        appelle le constructeur de la classe avec les deux bornes seulement. Une classe dérivée
        qui porte une configuration de plus que les bornes la redéfinit, pour la transmettre.

        Args:
            lower: La borne inférieure.
            upper: La borne supérieure.

        Returns:
            Le nouvel intervalle.
        """
        return type(self)(lower, upper)

    def __repr__(self) -> str:
        return f"Interval(lower={self._lower}, upper={self._upper})"

    def __str__(self) -> str:
        return f"[{self._lower}, {self._upper}]"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Interval):
            return NotImplemented
        return self._lower == cast(Interval[T], other)._lower and self._upper == cast(Interval[T], other)._upper

    def __ne__(self, other: object) -> bool:
        return not self.__eq__(other)

    def __contains__(self, value: T) -> bool:
        return self._lower <= value <= self._upper

    @property
    def lower(self) -> T:
        """La borne inférieure.

        La modifier passe par `set_bounds`, qui vérifie son type et lève `TypeError` s'il ne
        convient pas à la classe dérivée. Elle ne peut pas dépasser `upper`.

        Par défaut : ``0`` pour un `IntInterval`, ``0.0`` pour un `RealInterval`.
        """
        return self._lower
    
    @lower.setter
    def lower(self, value: T) -> None:
        self.set_bounds(value, self._upper)

    @property
    def upper(self) -> T:
        """La borne supérieure.

        La modifier passe par `set_bounds`, qui vérifie son type et lève `TypeError` s'il ne
        convient pas à la classe dérivée. Elle ne peut pas descendre sous `lower`.

        Par défaut : ``100`` pour un `IntInterval`, ``1.0`` pour un `RealInterval`.
        """
        return self._upper
    
    @upper.setter
    def upper(self, value: T) -> None:
        self.set_bounds(self._lower, value)

    @property
    def length(self) -> T:
        """La longueur, ``upper - lower``."""
        return self._upper - self._lower

    @property
    def is_degenerate(self) -> bool:
        """Vrai si l'intervalle est réduit à un point : ses deux bornes sont égales."""
        return self._lower == self._upper

    @property
    def bounds(self) -> tuple[T, T]:
        """Les deux bornes, ``(lower, upper)``.

        On les fixe ensemble par une séquence de deux éléments, vérifiés par `set_bounds` : leur
        type et leur ordre. Une séquence d'une autre longueur lève `ValueError`, et une valeur
        qui n'est pas une séquence lève `TypeError`.
        """
        return (self._lower, self._upper)

    @bounds.setter
    def bounds(self, value: Sequence[T]) -> None:
        if not isinstance(value, Sequence): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("Bounds must be a sequence of exactly two elements.")
        if len(value) != 2:
            raise ValueError("Bounds must be a sequence of exactly two elements.")
        self.set_bounds(*value)

    @abstractmethod
    def set_bounds(self, lower: T, upper: T) -> None:
        """Fixe les deux bornes.

        Fonction abstraite : chaque classe dérivée la redéfinit pour vérifier le type des
        bornes, puis appelle celle de la classe `Interval`, qui vérifie leur ordre et les garde.

        Args:
            lower: La nouvelle borne inférieure.
            upper: La nouvelle borne supérieure.

        Raises:
            ValueError: Si *lower* est plus grand que *upper*.
        """
        if lower > upper:
            raise ValueError("Lower bound cannot be greater than upper bound.")
        self._lower = lower
        self._upper = upper

    def clamp(self, value: T) -> T:
        """Ramène *value* dans l'intervalle.

        Args:
            value: La valeur à ramener.

        Returns:
            *value* si elle est dans l'intervalle, bornes comprises, sinon la borne la plus
            proche.
        """
        return max(self._lower, min(self._upper, value))

    def overlaps(self, other: Interval[T]) -> bool:
        """Teste si cet intervalle et *other* ont au moins un point commun.

        Args:
            other: L'autre intervalle.

        Returns:
            ``True`` s'ils ont un point commun, même une seule borne.
        """
        return self._lower <= other._upper and other._lower <= self._upper

    def intersection(self, other: Interval[T]) -> Interval[T] | None:
        """Calcule l'intersection de cet intervalle et de *other*.

        Args:
            other: L'autre intervalle.

        Returns:
            Un nouvel intervalle du type de celui-ci, ou ``None`` s'ils n'ont aucun point
            commun.
        """
        new_lower = max(self._lower, other._lower)
        new_upper = min(self._upper, other._upper)
        if new_lower > new_upper:
            return None
        return self._new(new_lower, new_upper)

    def union(self, other: Interval[T]) -> Interval[T] | None:
        """Calcule l'union de cet intervalle et de *other*.

        Args:
            other: L'autre intervalle.

        Returns:
            Un nouvel intervalle du type de celui-ci, ou ``None`` s'ils n'ont aucun point
            commun : leur union n'est alors pas un intervalle.
        """
        if not self.overlaps(other):
            return None
        new_lower = min(self._lower, other._lower)
        new_upper = max(self._upper, other._upper)
        return self._new(new_lower, new_upper)

    def substracted(self, other: Interval[T]) -> Interval[T] | None:
        """Calcule la partie commune de cet intervalle et de *other*, comme `intersection`.

        Malgré son nom, la fonction ne retire pas *other* de cet intervalle : elle rend le même
        résultat que `intersection`.

        Args:
            other: L'autre intervalle.

        Returns:
            Un nouvel intervalle du type de celui-ci, ou ``None`` s'ils n'ont aucun point
            commun.
        """
        if not self.overlaps(other):
            return None
        new_lower = max(self._lower, other._lower)
        new_upper = min(self._upper, other._upper)
        return self._new(new_lower, new_upper)

    def replaced(self, *, lower: T | None = None, upper: T | None = None) -> Interval[T]:
        """Copie l'intervalle en changeant une borne ou les deux.

        Args:
            lower: La nouvelle borne inférieure, ou ``None`` pour garder celle-ci.
            upper: La nouvelle borne supérieure, ou ``None`` pour garder celle-ci.

        Returns:
            Un nouvel intervalle du type de celui-ci.

        Raises:
            TypeError: Si une borne n'a pas le type qu'exige la classe dérivée, par exemple un
                `float` pour un `IntInterval`.
            ValueError: Si la nouvelle borne inférieure dépasse la nouvelle borne supérieure.
        """
        new_lower = self._lower if lower is None else lower
        new_upper = self._upper if upper is None else upper
        return self._new(new_lower, new_upper)




class IntInterval(Interval[int]):
    """Intervalle fermé de nombres entiers.

    Ses bornes sont des `int` : un `float` est refusé, même ``2.0``. Par défaut, l'intervalle
    est ``[0, 100]``.

    See Also:
        `RealInterval`.
    """

    def __init__(self, lower: int = 0, upper: int = 100) -> None:
        """Construit un intervalle entier.

        Args:
            lower: La borne inférieure.
            upper: La borne supérieure.

        Raises:
            TypeError: Si une borne n'est pas un `int`.
            ValueError: Si *lower* est plus grand que *upper*.
        """
        super().__init__(lower, upper)

    @override
    def set_bounds(self, lower: int, upper: int) -> None:
        """Fixe les deux bornes, qui doivent être des `int`.

        Args:
            lower: La nouvelle borne inférieure.
            upper: La nouvelle borne supérieure.

        Raises:
            TypeError: Si une borne n'est pas un `int`.
            ValueError: Si *lower* est plus grand que *upper*.
        """
        if not isinstance(lower, int) or not isinstance(upper, int): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("IntInterval requires integer bounds.")
        super().set_bounds(lower, upper)        



class RealInterval(Interval[float]):
    """Intervalle fermé de nombres réels.

    Ses bornes sont des `float`. Un `int` est accepté et converti : la borne supérieure de
    ``RealInterval(0, 2)`` vaut ``2.0``. Par défaut, l'intervalle est ``[0.0, 1.0]``.

    See Also:
        `IntInterval`.
    """

    def __init__(self, lower: int | float = 0.0, upper: int | float = 1.0) -> None:
        """Construit un intervalle réel.

        Args:
            lower: La borne inférieure.
            upper: La borne supérieure.

        Raises:
            TypeError: Si une borne n'est ni un `int` ni un `float`.
            ValueError: Si *lower* est plus grand que *upper*.
        """
        super().__init__(lower, upper)

    @override
    def set_bounds(self, lower: int | float, upper: int | float) -> None:
        """Fixe les deux bornes, converties en `float`.

        Args:
            lower: La nouvelle borne inférieure.
            upper: La nouvelle borne supérieure.

        Raises:
            TypeError: Si une borne n'est ni un `int` ni un `float`.
            ValueError: Si *lower* est plus grand que *upper*.
        """
        if not isinstance(lower, (int, float)) or not isinstance(upper, (int, float)): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("RealInterval requires int or float bounds.")
        super().set_bounds(float(lower), float(upper))






