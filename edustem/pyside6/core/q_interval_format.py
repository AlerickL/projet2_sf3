"""Écrire et lire un intervalle de nombres, comme ``[2,5; 3,75]``.

`QIntervalFormat` fixe la notation d'un intervalle : ses délimiteurs et son séparateur. Les
widgets à intervalle (`QRangeSlider`, `QRangeSpinBox` et leurs versions réelles) s'en servent
pour afficher leur valeur et lire celle que l'on tape.

Dépendances locales : aucune. Le module n'importe que `QLocale`, pour écrire et lire les nombres
dans une langue.
"""

from __future__ import annotations

import math
from typing import NamedTuple, override

from PySide6.QtCore import QLocale


class QIntervalFormat:
    """La notation d'un intervalle de nombres : un délimiteur ouvrant, un séparateur, un délimiteur fermant.

    Un widget à intervalle affiche sa valeur sous forme de texte, comme ``[2, 8]``, et lit celle
    que l'utilisateur tape. `QIntervalFormat` décide de cette notation. C'est une classe valeur,
    comme `QFont` : un widget rend une copie de son format et en reçoit une copie. Pour changer la
    notation, on prend la copie, on la modifie, puis on la redonne au widget : ::

        fmt = slider.intervalFormat()
        fmt.setOpeningDelimiter("]")
        fmt.setClosingDelimiter("[")
        slider.setIntervalFormat(fmt)

    Deux formats sont égaux quand leurs délimiteurs et leur séparateur le sont.

    .. rubric:: Délimiteurs et séparateur

    Par défaut, un intervalle s'écrit ``[a, b]``. Les délimiteurs, `openingDelimiter` et
    `closingDelimiter`, peuvent être vides. Ce sont des signes d'écriture, sans effet sur le
    sens : ``]a; b[`` n'exclut pas les bornes.

    Le séparateur est automatique par défaut : il suit la langue. Il vaut ``", "``, ou ``"; "``
    quand la virgule est la marque décimale, comme en français, où ``[2,5, 3,75]`` serait
    ambigu. `setSeparator` fixe un séparateur explicite, et `resetSeparator` revient à
    l'automatique. `separatorFor` donne le séparateur réellement employé dans une langue. Un
    séparateur explicite qui contient la marque décimale d'une langue ne convient pas à cette
    langue (`isValidFor`) : le séparateur automatique le remplace alors.

    Ni un délimiteur ni le séparateur ne peut contenir un chiffre, un signe ou ``±``, car il
    commencerait ou couperait un nombre. Le séparateur ne peut pas non plus être vide.

    .. rubric:: Écrire et lire

    `toString` assemble deux nombres déjà écrits, et `textFromNumber` écrit un nombre dans une
    langue. Pour lire, `structuredParts` découpe un texte écrit exactement dans ce format. `freeParts`
    accepte aussi les autres notations courantes : les séparateurs ``,`` (sauf quand la virgule est
    la marque décimale), ``;``, ``..``, ``…`` ou une espace, et la notation centre et
    demi-longueur, ``c ± h``, ``c +/- h`` ou ``c +- h``, avec ou sans délimiteurs. Les deux rendent
    un `Parts`, qui garde le texte des deux nombres et leur place ; `numberFromText` convertit
    ensuite chaque texte en nombre.

    >>> fmt = QIntervalFormat()
    >>> fmt.toString("-2.50", "3.75", QLocale.c())
    '[-2.50, 3.75]'
    >>> fmt.freeParts("0.625 ± 3.125", QLocale.c())[:3]
    ('0.625', '3.125', True)

    See Also:
        `QLocale`, `QRangeSlider`, `QRangeSpinBox`.
    """

    class Parts(NamedTuple):
        """Les deux nombres d'un intervalle écrit, tels quels, et leur place dans le texte lu."""

        lower: str
        """Le texte du premier nombre, ou du centre pour la notation ``c ± h``."""
        upper: str
        """Le texte du second nombre, ou de la demi-longueur pour la notation ``c ± h``."""
        centered: bool
        """Vrai pour la notation ``c ± h``."""
        lowerSpan: tuple[int, int]
        """Le début et la fin du premier nombre dans le texte lu."""
        upperSpan: tuple[int, int]
        """Le début et la fin du second nombre dans le texte lu."""

    def __init__(self, openingDelimiter: str = "[", closingDelimiter: str = "]", separator: str | None = None) -> None:
        """Construit un format.

        Args:
            openingDelimiter: Le délimiteur ouvrant.
            closingDelimiter: Le délimiteur fermant.
            separator: Le séparateur, ou ``None`` pour le séparateur automatique.

        Raises:
            TypeError: Si un délimiteur ou le séparateur n'est pas une chaîne.
            ValueError: Si un délimiteur ou le séparateur n'est pas permis.
        """
        self.__opening: str = ""
        self.__closing: str = ""
        self.__separator: str | None = None
        self.setOpeningDelimiter(openingDelimiter)
        self.setClosingDelimiter(closingDelimiter)
        if separator is not None:
            self.setSeparator(separator)

    # ============================================================= delimiters

    def openingDelimiter(self) -> str:
        """Le délimiteur ouvrant. Il peut être vide.

        Par défaut : ``[``.
        """
        return self.__opening

    def setOpeningDelimiter(self, delimiter: str) -> None:
        """Change le délimiteur ouvrant.

        Args:
            delimiter: Le nouveau délimiteur, éventuellement vide.

        Raises:
            TypeError: Si *delimiter* n'est pas une chaîne.
            ValueError: S'il contient un chiffre, un signe ou ``±``.
        """
        self.__opening = _checkedText(delimiter, "opening delimiter", allowEmpty=True)

    def closingDelimiter(self) -> str:
        """Le délimiteur fermant. Il peut être vide.

        Par défaut : ``]``.
        """
        return self.__closing

    def setClosingDelimiter(self, delimiter: str) -> None:
        """Change le délimiteur fermant.

        Args:
            delimiter: Le nouveau délimiteur, éventuellement vide.

        Raises:
            TypeError: Si *delimiter* n'est pas une chaîne.
            ValueError: S'il contient un chiffre, un signe ou ``±``.
        """
        self.__closing = _checkedText(delimiter, "closing delimiter", allowEmpty=True)

    # ============================================================== separator

    def separator(self) -> str | None:
        """Le séparateur explicite, ou ``None`` quand il est automatique.

        Le séparateur réellement employé dans une langue est celui que donne `separatorFor`.

        Par défaut : ``None``, le séparateur automatique.
        """
        return self.__separator

    def setSeparator(self, separator: str) -> None:
        """Fixe un séparateur explicite, qui ne suit plus la langue.

        Args:
            separator: Le nouveau séparateur, espaces comprises.

        Raises:
            TypeError: Si *separator* n'est pas une chaîne.
            ValueError: S'il est vide, ou s'il contient un chiffre, un signe ou ``±``.
        """
        self.__separator = _checkedText(separator, "separator", allowEmpty=False)

    def resetSeparator(self) -> None:
        """Revient au séparateur automatique, qui suit la langue."""
        self.__separator = None

    def isSeparatorAutomatic(self) -> bool:
        """Vrai si le séparateur suit la langue, ce qui est le cas par défaut."""
        return self.__separator is None

    def separatorFor(self, locale: QLocale) -> str:
        """Le séparateur employé dans la langue *locale*.

        C'est le séparateur explicite s'il convient à cette langue (`isValidFor`). Sinon, c'est le
        séparateur automatique : ``"; "`` si la virgule est la marque décimale, ``", "`` sinon.

        Args:
            locale: La langue.

        Returns:
            Le séparateur, espaces comprises.
        """
        if self.__separator is not None and self.isValidFor(locale):
            return self.__separator
        return "; " if locale.decimalPoint() == "," else ", "

    def isValidFor(self, locale: QLocale) -> bool:
        """Vrai si le format se lit sans ambiguïté dans la langue *locale*.

        Seul un séparateur explicite peut poser problème : il ne doit pas contenir la marque
        décimale de la langue.

        Args:
            locale: La langue.

        Returns:
            ``True`` si le séparateur ne se confond pas avec la marque décimale.
        """
        return self.__separator is None or locale.decimalPoint() not in self.__separator

    # ======================================================= writing, reading

    def toString(self, lowerText: str, upperText: str, locale: QLocale) -> str:
        """Écrit un intervalle dont les deux nombres sont déjà écrits.

        Args:
            lowerText: Le premier nombre, déjà écrit.
            upperText: Le second nombre, déjà écrit.
            locale: La langue, qui fixe le séparateur automatique.

        Returns:
            L'intervalle écrit, comme ``[-2.50, 3.75]``.
        """
        return f"{self.__opening}{lowerText}{self.separatorFor(locale)}{upperText}{self.__closing}"

    def structuredParts(self, text: str, locale: QLocale) -> Parts | None:
        """Découpe un texte écrit exactement dans ce format.

        Les délimiteurs doivent être aux deux bouts, et le séparateur une seule fois entre les
        deux. Les nombres peuvent être incomplets, ou vides : c'est ce que voit un champ pendant
        la saisie.

        Args:
            text: Le texte à découper.
            locale: La langue, qui fixe le séparateur automatique.

        Returns:
            Les deux nombres et leur place dans *text*, ou ``None`` si la structure est rompue.
        """
        opening, closing, separator = self.__opening, self.__closing, self.separatorFor(locale)
        if len(text) < len(opening) + len(closing) or not text.startswith(opening) or not text.endswith(closing):
            return None
        start, stop = len(opening), len(text) - len(closing)
        inner = text[start:stop]
        if inner.count(separator) != 1:
            return None
        index = inner.index(separator)
        lowerSpan = (start, start + index)
        upperSpan = (start + index + len(separator), stop)
        return QIntervalFormat.Parts(text[slice(*lowerSpan)], text[slice(*upperSpan)], False, lowerSpan, upperSpan)

    def freeParts(self, text: str, locale: QLocale) -> Parts | None:
        """Lit un intervalle tapé dans l'une des notations acceptées.

        Les notations acceptées sont décrites dans la description détaillée, « Écrire et lire ».

        Args:
            text: Le texte à lire.
            locale: La langue, qui fixe la marque décimale et le séparateur automatique.

        Returns:
            Les deux nombres, sans espaces autour, et leur place dans *text*, ou ``None`` si le
            texte ne se coupe pas en deux.
        """
        surrounding = set(" \t[]()") | set(self.__opening) | set(self.__closing)
        start, stop = 0, len(text)
        while start < stop and text[start] in surrounding:
            start += 1
        while stop > start and text[stop - 1] in surrounding:
            stop -= 1
        body = text[start:stop]
        found = self.__splitIn(body, locale)
        if found is None:
            return None
        cut, resume, centered = found
        lowerText, upperText = body[:cut], body[resume:]
        lowerSpan = (start, start + len(lowerText.rstrip()))
        upperStart = start + resume + len(upperText) - len(upperText.lstrip())
        upperSpan = (upperStart, stop)
        if lowerSpan[0] == lowerSpan[1] or upperSpan[0] == upperSpan[1]:
            return None
        return QIntervalFormat.Parts(text[slice(*lowerSpan)], text[slice(*upperSpan)], centered, lowerSpan, upperSpan)

    # ================================================================ numbers

    @staticmethod
    def textFromNumber(value: float, locale: QLocale, decimals: int | None) -> str:
        """Écrit un nombre dans une langue, sans séparateur de milliers.

        Args:
            value: Le nombre.
            locale: La langue, qui fixe la marque décimale et les signes.
            decimals: Le nombre de décimales, ou ``None`` pour un entier.

        Returns:
            Le nombre écrit, comme ``-2,50`` en français.
        """
        written = QLocale(locale)
        written.setNumberOptions(QLocale.NumberOption.OmitGroupSeparator)
        if decimals is None:
            return written.toString(int(value))
        return written.toString(float(value), "f", decimals)

    @staticmethod
    def numberFromText(text: str, locale: QLocale, decimals: int | None) -> float | int | None:
        """Lit un nombre écrit dans une langue, ou avec un point décimal.

        Args:
            text: Le texte du nombre, sans espaces autour.
            locale: La langue.
            decimals: ``None`` pour lire un entier, un nombre de décimales pour lire un réel. Le
                nombre lu n'est pas arrondi.

        Returns:
            Le nombre, ou ``None`` si le texte ne se lit pas.
        """
        for reader in (QLocale(locale), QLocale.c()):
            reader.setNumberOptions(QLocale.NumberOption.RejectGroupSeparator)
            if decimals is None:
                integer, ok = reader.toLongLong(text)
                if ok:
                    return integer
            else:
                real, ok = reader.toDouble(text)
                if ok and math.isfinite(real):
                    return real
        return None

    @staticmethod
    def isNumberCharacter(character: str, locale: QLocale) -> bool:
        """Vrai si *character* peut faire partie d'un nombre écrit, même incomplet.

        Les chiffres, les signes, la marque décimale et l'exposant de la langue en font partie.

        Args:
            character: Le caractère.
            locale: La langue.

        Returns:
            ``True`` si le caractère peut appartenir à un nombre.
        """
        return character.isdigit() or character in _NumberCharacters or character in (
            locale.decimalPoint(), locale.negativeSign(), locale.positiveSign(), locale.exponential())

    # ================================================================== value

    @override
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, QIntervalFormat):
            return NotImplemented
        return (self.__opening, self.__closing, self.__separator) == (
            other.openingDelimiter(), other.closingDelimiter(), other.separator())

    @override
    def __hash__(self) -> int:
        return hash((self.__opening, self.__closing, self.__separator))

    @override
    def __repr__(self) -> str:
        return (f"QIntervalFormat({self.__opening!r}, {self.__closing!r}"
                f"{'' if self.__separator is None else f', {self.__separator!r}'})")

    # ================================================================ private

    def __splitIn(self, body: str, locale: QLocale) -> tuple[int, int, bool] | None:
        """Where the two numbers of a body split: `(cut, resume, centered)`."""
        for token in ("±", "+/-", "+-"):
            index = body.find(token, 1)
            if index > 0:
                return index, index + len(token), True
        tokens = [self.separatorFor(locale).strip(), ";", "..", "…"]
        if locale.decimalPoint() != ",":
            tokens.append(",")
        for token in tokens:
            index = body.find(token) if token else -1
            if index > 0:
                return index, index + len(token), False
        if " " in body:
            index = body.index(" ")
            return index, index + 1, False
        return None


_NumberCharacters = frozenset("+-.,eE")     # besides digits and the characters of the locale
_ForbiddenCharacters = frozenset("+-±")      # besides digits: they would start or split a number


def _checkedText(text: str, name: str, allowEmpty: bool) -> str:
    if not isinstance(text, str): # pyright: ignore[reportUnnecessaryIsInstance]
        raise TypeError(f"The {name} must be a str, got {type(text).__name__}.")
    if not text and not allowEmpty:
        raise ValueError(f"The {name} cannot be empty.")
    if any(c.isdigit() or c in _ForbiddenCharacters for c in text):
        raise ValueError(f"The {name} {text!r} cannot contain a digit, a sign or '±'.")
    return text
