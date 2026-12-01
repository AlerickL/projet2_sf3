"""Écrire un nombre dans une langue, avec une notation et une précision.

`QNumberFormat` fixe la façon d'écrire un nombre : la notation (virgule fixe, scientifique ou
automatique), la précision, un préfixe, un suffixe comme une unité, et le séparateur de
milliers. `QTextLabel` s'en sert pour écrire les nombres que reçoit `QTextLabel.setNum`.

Dépendances locales : aucune. Le module n'importe que `QLocale`, pour écrire les nombres dans une
langue.
"""

from __future__ import annotations

import enum
import numbers
from typing import Final, SupportsFloat, override

from PySide6.QtCore import QLocale


class QNumberFormat:
    r"""La notation d'un nombre : notation, précision, préfixe, suffixe et séparateur de milliers.

    Un widget qui affiche un nombre doit décider de son écriture : combien de décimales, quand
    passer à la notation scientifique, quelle marque décimale, quelle unité. `QNumberFormat`
    réunit ces choix, et `toString` écrit un nombre selon eux, dans une langue donnée. C'est une
    classe valeur, comme `QFont` : un widget rend une copie de son format et en reçoit une
    copie. Deux formats sont égaux quand tous leurs réglages le sont.

    Par défaut, un réel s'écrit comme le ferait `QLabel.setNum`, mais dans la langue reçue : six
    chiffres significatifs, en notation automatique.

    >>> fmt = QNumberFormat()
    >>> fmt.toString(1 / 3, QLocale.c()), fmt.toString(1234567.0, QLocale.c())
    ('0.333333', '1.23457e+06')

    .. rubric:: Notation et précision

    La notation dit comment s'écrit un réel, et le sens de la précision en dépend.

    .. list-table::
       :header-rows: 1

       * - Notation
         - Précision
         - ``1234.5678``, précision 2
       * - `Notation.Fixed`
         - le nombre de décimales
         - ``1234.57``
       * - `Notation.Scientific`
         - le nombre de décimales de la mantisse
         - ``1.23e+03``
       * - `Notation.Auto`
         - le nombre de chiffres significatifs
         - ``1.2e+03``

    `Notation.Auto` choisit la virgule fixe ou la notation scientifique selon la grandeur du
    nombre, comme ``%g`` en C. La notation est scientifique quand l'exposant est inférieur à
    ``-4``, ou au moins égal à la précision. Elle retire aussi les zéros inutiles à droite. Une
    précision de ``0`` y compte pour un chiffre significatif.

    >>> fmt = QNumberFormat()
    >>> fmt.toString(123456.0, QLocale.c()), fmt.toString(1234567.0, QLocale.c())
    ('123456', '1.23457e+06')
    >>> fmt.toString(0.0001, QLocale.c()), fmt.toString(0.00001, QLocale.c())
    ('0.0001', '1e-05')

    `ShortestPrecision` demande l'écriture la plus courte qui redonne exactement le même réel,
    comme `repr` en Python : autant de décimales qu'il en faut avec `Notation.Fixed`, autant de
    chiffres dans la mantisse avec `Notation.Scientific`. Avec `Notation.Auto`, la règle de
    ``%g`` ne s'applique plus : le format garde la plus courte des deux écritures.

    >>> shortest = QNumberFormat.ShortestPrecision
    >>> QNumberFormat(QNumberFormat.Notation.Fixed, shortest).toString(1e-7, QLocale.c())
    '0.0000001'
    >>> QNumberFormat(QNumberFormat.Notation.Scientific, shortest).toString(1234.5, QLocale.c())
    '1.2345e+03'
    >>> fmt = QNumberFormat(QNumberFormat.Notation.Auto, shortest)
    >>> fmt.toString(0.0001, QLocale.c()), fmt.toString(1234567.0, QLocale.c())
    ('1e-04', '1234567')

    La langue fixe la marque décimale, même dans la mantisse : ``1,23e+03`` en français.

    L'arrondi est celui de `QLocale` et de `QDoubleSpinBox` : il porte sur la valeur binaire
    exacte du réel, et une moitié exacte s'arrondit en s'éloignant de zéro. ``2.675`` s'écrit
    ``2.67`` à deux décimales, car sa valeur binaire est un peu sous ``2.675`` ; ``0.125`` s'écrit
    ``0.13``. Un nombre qui s'arrondit à zéro s'écrit sans signe : ``-0.001`` donne ``0.00``.

    >>> QNumberFormat(QNumberFormat.Notation.Fixed, 2).toString(-0.001, QLocale.c())
    '0.00'

    .. rubric:: Entiers

    Un entier s'écrit toujours en entier, chiffre par chiffre, quelles que soient la notation et
    la précision, comme `QSpinBox`. Le format reconnaît les entiers de Python et ceux de NumPy.
    Tout autre nombre convertible en réel, comme une fraction, s'écrit comme un réel. Le
    préfixe, le suffixe et le séparateur de milliers s'appliquent aux entiers comme aux réels.
    Pour écrire un entier avec des décimales, on le convertit d'abord en réel.

    >>> fmt = QNumberFormat(QNumberFormat.Notation.Fixed, 2, suffix=" m/s")
    >>> fmt.toString(12, QLocale.c()), fmt.toString(12.0, QLocale.c())
    ('12 m/s', '12.00 m/s')

    .. rubric:: Préfixe, suffixe et séparateur de milliers

    Le préfixe et le suffixe entourent le nombre tels quels, comme dans `QSpinBox` : un suffixe
    d'unité porte donc son espace, comme ``" m/s"``. Dans un texte qui passe à la ligne, une
    espace ordinaire peut séparer le nombre de son unité ; une espace insécable, ``"\u00a0m/s"``,
    les garde ensemble. Le séparateur de milliers suit la langue, une espace insécable en
    français ; il est absent par défaut (`setGroupSeparatorShown`).

    >>> fmt = QNumberFormat(QNumberFormat.Notation.Fixed, 1, suffix=" m/s")
    >>> fmt.toString(9.81, QLocale(QLocale.Language.French, QLocale.Country.Canada))
    '9,8 m/s'

    Les réels non finis s'écrivent ``nan``, ``inf`` et ``-inf``, avec le préfixe et le suffixe.

    See Also:
        `QLocale`, `QTextLabel`, `QIntervalFormat`.
    """

    class Notation(enum.IntEnum):
        """La façon d'écrire un réel. Les entiers s'écrivent toujours en entier."""

        Fixed = 0
        """Virgule fixe, comme ``1234.57`` : la précision est le nombre de décimales."""
        Scientific = 1
        """Mantisse et exposant, comme ``1.23e+03`` : la précision est le nombre de décimales de la mantisse."""
        Auto = 2
        """Virgule fixe ou scientifique selon la grandeur : la précision est le nombre de chiffres significatifs."""

    ShortestPrecision: Final[int] = int(QLocale.FloatingPointPrecisionOption.FloatingPointShortest)
    """La précision qui demande l'écriture la plus courte redonnant exactement le même réel."""

    DefaultPrecision: Final[int] = 6
    """La précision par défaut : six chiffres significatifs, comme `QLabel.setNum`."""

    def __init__(self, notation: Notation = Notation.Auto, precision: int = DefaultPrecision, *, prefix: str = "",
                 suffix: str = "", groupSeparatorShown: bool = False) -> None:
        """Construit un format.

        Args:
            notation: La notation des réels.
            precision: La précision, dont le sens dépend de *notation*.
            prefix: Le texte écrit avant le nombre.
            suffix: Le texte écrit après le nombre, comme une unité.
            groupSeparatorShown: Vrai pour séparer les milliers.

        Raises:
            ValueError: Si *notation* n'est pas une notation, ou si *precision* est négative et
                différente de `ShortestPrecision`.
            TypeError: Si *precision* n'est pas un entier, ou si *prefix* ou *suffix* n'est pas
                une chaîne.
        """
        self.__notation: QNumberFormat.Notation = QNumberFormat.Notation.Auto
        self.__precision: int = QNumberFormat.DefaultPrecision
        self.__prefix: str = ""
        self.__suffix: str = ""
        self.__groupSeparatorShown: bool = bool(groupSeparatorShown)
        self.setNotation(notation)
        self.setPrecision(precision)
        self.setPrefix(prefix)
        self.setSuffix(suffix)

    # ================================================================ notation

    def notation(self) -> QNumberFormat.Notation:
        """La notation des réels.

        Par défaut : `Notation.Auto`.
        """
        return self.__notation

    def setNotation(self, notation: Notation) -> None:
        """Change la notation des réels.

        Args:
            notation: La nouvelle notation.

        Raises:
            ValueError: Si *notation* n'est pas une notation.
        """
        self.__notation = QNumberFormat.Notation(notation)

    def precision(self) -> int:
        """La précision, dont le sens dépend de la notation, ou `ShortestPrecision`.

        Par défaut : `DefaultPrecision`, six.
        """
        return self.__precision

    def setPrecision(self, precision: int) -> None:
        """Change la précision.

        Args:
            precision: Un entier positif ou nul, ou `ShortestPrecision`.

        Raises:
            TypeError: Si *precision* n'est pas un entier.
            ValueError: Si *precision* est négative et différente de `ShortestPrecision`.
        """
        if isinstance(precision, bool) or not isinstance(precision, numbers.Integral):
            raise TypeError(f"The precision must be an int, got {type(precision).__name__}.")
        precision = int(precision)
        if precision < 0 and precision != QNumberFormat.ShortestPrecision:
            raise ValueError(f"The precision must be positive or ShortestPrecision, got {precision}.")
        self.__precision = precision

    # ======================================================== prefix, suffix

    def prefix(self) -> str:
        """Le texte écrit avant le nombre.

        Par défaut : vide.
        """
        return self.__prefix

    def setPrefix(self, prefix: str) -> None:
        """Change le texte écrit avant le nombre.

        Args:
            prefix: Le nouveau préfixe, éventuellement vide.

        Raises:
            TypeError: Si *prefix* n'est pas une chaîne.
        """
        self.__prefix = _checkedText(prefix, "prefix")

    def suffix(self) -> str:
        """Le texte écrit après le nombre, comme une unité, espace comprise.

        Par défaut : vide.
        """
        return self.__suffix

    def setSuffix(self, suffix: str) -> None:
        """Change le texte écrit après le nombre.

        Args:
            suffix: Le nouveau suffixe, éventuellement vide.

        Raises:
            TypeError: Si *suffix* n'est pas une chaîne.
        """
        self.__suffix = _checkedText(suffix, "suffix")

    def isGroupSeparatorShown(self) -> bool:
        """Vrai si les milliers sont séparés, selon la langue.

        Par défaut : ``False``.
        """
        return self.__groupSeparatorShown

    def setGroupSeparatorShown(self, shown: bool) -> None:
        self.__groupSeparatorShown = bool(shown)

    # ================================================================ writing

    def toString(self, value: SupportsFloat, locale: QLocale) -> str:
        """Écrit un nombre dans une langue, avec ce format.

        Args:
            value: Le nombre : un entier ou un réel de Python ou de NumPy, ou tout nombre
                convertible en réel, comme une `fractions.Fraction`.
            locale: La langue, qui fixe la marque décimale, les signes et le séparateur de
                milliers.

        Returns:
            Le nombre écrit, préfixe et suffixe compris.

        Raises:
            TypeError: Si *value* n'est pas un nombre réel.
        """
        written = QLocale(locale)
        written.setNumberOptions(QLocale.NumberOption.DefaultNumberOptions if self.__groupSeparatorShown
                                 else QLocale.NumberOption.OmitGroupSeparator)
        if isinstance(value, numbers.Integral):
            number = _integerText(int(value), written)
        elif isinstance(value, (str, bytes)) or not hasattr(type(value), "__float__"):
            raise TypeError(f"The value must be a real number, got {type(value).__name__}.")
        else:
            text = written.toString(float(value), _FormatLetters[self.__notation], self.__precision)
            number = _withoutSignedZero(text, written)
        return f"{self.__prefix}{number}{self.__suffix}"

    # ================================================================== value

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, QNumberFormat):
            return NotImplemented
        return self.__key() == other.__key()

    @override
    def __hash__(self) -> int:
        return hash(self.__key())

    @override
    def __repr__(self) -> str:
        return (f"QNumberFormat(QNumberFormat.Notation.{self.__notation.name}, {self.__precision}, "
                f"prefix={self.__prefix!r}, suffix={self.__suffix!r}, "
                f"groupSeparatorShown={self.__groupSeparatorShown})")

    # ================================================================ private

    def __key(self) -> tuple[QNumberFormat.Notation, int, str, str, bool]:
        """Les réglages qui font l'égalité de deux formats."""
        return self.__notation, self.__precision, self.__prefix, self.__suffix, self.__groupSeparatorShown


_FormatLetters: Final[dict[QNumberFormat.Notation, str]] = {
    QNumberFormat.Notation.Fixed: "f",
    QNumberFormat.Notation.Scientific: "e",
    QNumberFormat.Notation.Auto: "g",
}

_Int64Bound: Final[int] = 2 ** 63   # QLocale.toString(int) overflows beyond a signed 64-bit integer


def _checkedText(text: str, name: str) -> str:
    """Rend *text*, après avoir vérifié que c'est une chaîne."""
    if not isinstance(text, str): # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"The {name} must be a str, got {type(text).__name__}.")
    return text


def _integerText(value: int, locale: QLocale) -> str:
    """Écrit un entier dans une langue, même au-delà de 64 bits."""
    if -_Int64Bound <= value < _Int64Bound:
        return locale.toString(value)
    digits = str(abs(value))
    if not locale.numberOptions() & QLocale.NumberOption.OmitGroupSeparator:
        head = len(digits) % 3 or 3
        digits = locale.groupSeparator().join([digits[:head]] + [digits[i:i + 3] for i in range(head, len(digits), 3)])
    zero = locale.zeroDigit()
    if zero != "0":
        digits = "".join(chr(ord(zero) + int(d)) if d.isdigit() else d for d in digits)
    return (locale.negativeSign() if value < 0 else "") + digits


def _withoutSignedZero(text: str, locale: QLocale) -> str:
    """Retire le signe d'un nombre écrit qui ne compte que des zéros, comme ``-0,00``."""
    sign = locale.negativeSign()
    if not text.startswith(sign):
        return text
    zero = locale.zeroDigit()
    mantissa = text.lower().split(locale.exponential().lower())[0]
    digits = [c for c in mantissa if c.isdigit()]
    if digits and all(c == zero for c in digits):
        return text[len(sign):]
    return text
