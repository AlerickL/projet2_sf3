"""Règles d'un intervalle choisi entre deux limites, communes aux widgets à intervalle.

`IntervalRules` décide où s'arrête un intervalle qu'on modifie : une borne déplacée, l'intervalle
glissé, centré, allongé ou élargi. `QRangeSlider`, `QRangeSpinBox` et `QRangeSliderSpinBox`, en
version entière comme réelle, comptent leurs valeurs en nombres entiers de pas et appliquent tous
ces règles. Pour une même opération sur un même état, ils retiennent donc le même intervalle.

Dépendances locales : `rounded_to_steps` (`core/real_steps`), qui valide le centre que reçoit
`IntervalRules.centered_on` : un `int` ou un `float` fini.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .real_steps import rounded_to_steps


@dataclass(frozen=True)
class IntervalRules:
    """Les limites d'un intervalle et ses règles de rencontre, en nombres entiers de pas.

    Un widget à intervalle garde deux bornes, ``lower`` et ``upper``, entre deux limites,
    `minimum` et `maximum`. Il compte ces quatre valeurs en nombres entiers de pas, ce qui rend
    les comparaisons exactes, même pour un widget réel. Chaque méthode reçoit un intervalle légal
    et rend l'intervalle légal le plus proche de ce qui est demandé. Un intervalle
    ``(lower, upper)`` est légal quand ``minimum <= lower <= upper <= maximum`` et
    ``upper - lower >= gap``. `gap_for` choisit `gap` pour qu'un tel intervalle existe toujours.

    C'est une classe valeur immuable : on ne la modifie pas, on en construit une autre quand les
    limites ou le mode changent. Deux règles sont égales quand leurs quatre champs le sont.

    .. rubric:: Ce que garde chaque opération

    Chaque opération garde une quantité et en vise une autre. Ce qu'elle garde n'est jamais
    modifié : c'est sa cible qui s'arrête aux limites.

    .. list-table::
       :header-rows: 1

       * - Opération
         - Garde
         - S'arrête
       * - `with_lower`, `with_upper`
         - l'autre borne
         - contre l'autre borne
       * - `resolved`
         - rien
         - chaque borne à sa limite
       * - `moved_to`, `shifted`, `centered_on`
         - la longueur
         - contre une limite
       * - `with_length`
         - la borne inférieure
         - au maximum, ou à la longueur `gap`
       * - `widened`
         - le centre
         - dès qu'une borne touche sa limite, ou à la plus petite longueur permise qui garde le
           centre

    Ici, le centre 7 est gardé. La borne inférieure touche sa limite après deux pas, et les deux
    bornes s'arrêtent :

    >>> rules = IntervalRules(minimum=0, maximum=20, gap=0, pushing=False)
    >>> rules.widened(2, 12, 5)
    (0, 14)

    .. rubric:: Le mode de collision

    Le champ `pushing` reproduit le mode de collision du widget. Faux, c'est le mode
    ``Blocking`` : une borne que déplace `with_lower` ou `with_upper` s'arrête contre l'autre,
    à `gap` près. Vrai, c'est le mode ``Pushing``, la seule exception à la règle du tableau : la
    borne déplacée pousse l'autre, jusqu'à la limite. Les autres opérations ignorent ce champ.

    >>> rules.with_lower(4, 10, 15)
    (10, 10)
    >>> IntervalRules(minimum=0, maximum=20, gap=0, pushing=True).with_lower(4, 10, 15)
    (15, 15)

    See Also:
        `rounded_to_steps`, `QRangeSlider`, `QRangeSpinBox`.
    """

    minimum: int
    """La limite inférieure, en pas."""
    maximum: int
    """La limite supérieure, en pas.

    Les méthodes la supposent au moins égale à `minimum`, sans le vérifier.
    """
    gap: int
    """La plus petite longueur permise, en pas : ``0`` si les bornes peuvent être égales.

    `gap_for` la calcule.
    """
    pushing: bool
    """Vrai en mode ``Pushing`` : une borne déplacée pousse l'autre au lieu de s'arrêter contre elle."""

    @staticmethod
    def gap_for(minimum: int, maximum: int, overlap_allowed: bool) -> int:
        """Calcule la plus petite longueur permise entre deux limites.

        Args:
            minimum: La limite inférieure, en pas.
            maximum: La limite supérieure, en pas.
            overlap_allowed: Vrai si les deux bornes peuvent être égales.

        Returns:
            ``0`` si *overlap_allowed* est vrai ou si les limites sont réduites à un point,
            ``1`` sinon.
        """
        return 0 if overlap_allowed else min(1, maximum - minimum)

    def resolved(self, lower: int, upper: int) -> tuple[int, int]:
        """Ramène deux valeurs libres à un intervalle légal.

        Les deux valeurs sont ramenées dans les limites, puis triées. Si elles sont plus proches
        que `gap`, la borne supérieure monte. S'il n'y a plus de place pour elle, l'intervalle
        finit au maximum et la borne inférieure descend.

        Args:
            lower: La première valeur, en pas.
            upper: La seconde valeur, en pas. Elle peut être plus petite que *lower*.

        Returns:
            L'intervalle ``(lower, upper)``.
        """
        lo, hi, gap = self.minimum, self.maximum, self.gap
        lower, upper = sorted((max(lo, min(lower, hi)), max(lo, min(upper, hi))))
        if upper - lower < gap:
            if lower + gap <= hi:
                upper = lower + gap
            else:
                lower, upper = hi - gap, hi
        return lower, upper

    def with_lower(self, lower: int, upper: int, target: int) -> tuple[int, int]:
        """Déplace la borne inférieure vers *target*, selon le mode de collision.

        La cible est d'abord ramenée entre `minimum` et ``maximum - gap``. En mode ``Blocking``,
        la borne s'arrête ensuite à ``upper - gap``, et la borne supérieure ne bouge pas. En mode
        ``Pushing``, la borne atteint la cible et pousse la borne supérieure s'il le faut.

        Args:
            lower: La borne inférieure actuelle, en pas. Elle n'influe pas sur le résultat.
            upper: La borne supérieure actuelle, en pas.
            target: La borne inférieure visée, en pas.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        target = max(self.minimum, min(target, self.maximum - self.gap))
        if self.pushing:
            return target, max(upper, target + self.gap)
        return min(target, upper - self.gap), upper

    def with_upper(self, lower: int, upper: int, target: int) -> tuple[int, int]:
        """Déplace la borne supérieure vers *target*, selon le mode de collision.

        La cible est d'abord ramenée entre ``minimum + gap`` et `maximum`. En mode ``Blocking``,
        la borne s'arrête ensuite à ``lower + gap``, et la borne inférieure ne bouge pas. En mode
        ``Pushing``, la borne atteint la cible et pousse la borne inférieure s'il le faut.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas. Elle n'influe pas sur le résultat.
            target: La borne supérieure visée, en pas.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        target = min(self.maximum, max(target, self.minimum + self.gap))
        if self.pushing:
            return min(lower, target - self.gap), target
        return lower, max(target, lower + self.gap)

    def moved_to(self, lower: int, upper: int, target: int) -> tuple[int, int]:
        """Déplace l'intervalle pour que sa borne inférieure soit *target*, à longueur constante.

        L'intervalle s'arrête contre la limite qu'il rencontre : sa borne inférieure reste entre
        `minimum` et ``maximum - (upper - lower)``.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas.
            target: La borne inférieure visée, en pas.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        width = upper - lower
        lower = max(self.minimum, min(target, self.maximum - width))
        return lower, lower + width

    def shifted(self, lower: int, upper: int, offset: int) -> tuple[int, int]:
        """Déplace l'intervalle de *offset* pas, à longueur constante.

        Comme avec `moved_to`, l'intervalle s'arrête contre la limite qu'il rencontre.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas.
            offset: Le déplacement, en pas. Négatif, il déplace l'intervalle vers le minimum.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        return self.moved_to(lower, upper, lower + offset)

    def centered_on(self, lower: int, upper: int, center: float, decimals: int) -> tuple[int, int]:
        """Déplace l'intervalle pour que son centre soit au plus près de *center*, à longueur constante.

        La borne inférieure visée, soit *center* converti en pas moins la demi-longueur
        ``(upper - lower) / 2``, est arrondie comme le fait `rounded_to_steps` : sur la valeur
        binaire exacte du `float`, une égalité en s'éloignant de zéro. L'intervalle s'y déplace ensuite comme avec `moved_to`, et s'arrête
        contre la limite qu'il rencontre.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas.
            center: Le centre visé, en unités de valeur et non en pas.
            decimals: Le nombre de décimales d'un pas, ``0`` pour des entiers.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.

        Raises:
            TypeError: Si *center* n'est ni un `int` ni un `float`, ou si c'est un `bool`.
            ValueError: Si *center* n'est pas fini.
        """
        rounded_to_steps(center, decimals)      # validates the value
        exact = Decimal(center).scaleb(decimals) - Decimal(upper - lower) / 2
        target = int(exact.to_integral_value(rounding=ROUND_HALF_UP))
        return self.moved_to(lower, upper, target)

    def with_length(self, lower: int, upper: int, length: int) -> tuple[int, int]:
        """Donne à l'intervalle la longueur *length*, à borne inférieure constante.

        La longueur s'arrête à ``maximum - lower`` et ne descend pas sous `gap`. Une longueur
        négative donne donc `gap`.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas. Elle n'influe pas sur le résultat.
            length: La longueur visée, en pas.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        length = max(self.gap, min(length, self.maximum - lower))
        return lower, lower + length

    def widened(self, lower: int, upper: int, offset: int) -> tuple[int, int]:
        """Écarte chaque borne de *offset* pas, à centre constant.

        En s'écartant, les deux bornes s'arrêtent ensemble dès que l'une touche sa limite. Un
        *offset* négatif rapproche les bornes. Elles s'arrêtent alors à la plus petite longueur
        qui garde le centre sans descendre sous `gap`.

        Args:
            lower: La borne inférieure actuelle, en pas.
            upper: La borne supérieure actuelle, en pas.
            offset: Le déplacement de chaque borne, en pas.

        Returns:
            Le nouvel intervalle ``(lower, upper)``.
        """
        if offset >= 0:
            change = min(offset, lower - self.minimum, self.maximum - upper)
        else:
            change = -min(-offset, (upper - lower - self.gap) // 2)
        return lower - change, upper + change
