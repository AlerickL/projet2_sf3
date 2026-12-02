"""L'infobulle d'un panneau de Simulab : un texte riche, de largeur bornée, à la présentation unique.

`panelToolTip` écrit l'infobulle d'un widget d'un panneau, ou de tout autre
élément qui en porte une. Elle lit les bornes, l'unité, le pas et l'écriture
des nombres du widget lui-même : l'infobulle ne peut pas les contredire.
`toolTipBounds` rend les bornes d'un widget telles qu'elle les écrit : la
vérification d'un panneau les cherche dans ses infobulles.

Dépendances locales : les widgets de valeur d'edustem qu'un panneau peut
prendre, pour lire leurs bornes : `widgets/q_real_slider.py`
(`QRealSliderMixin`) et `widgets/q_slider_spin_box.py`
(`QAbstractSliderSpinBox`, `QRealSliderSpinBox`, `QSliderSpinBox`).
"""

from __future__ import annotations

import html
import math
from collections.abc import Callable
from typing import Any, Final

from PySide6.QtCore import QCoreApplication, QLocale
from PySide6.QtGui import QFontMetrics, QTextDocument
from PySide6.QtWidgets import (QAbstractSlider, QAbstractSpinBox, QComboBox, QDoubleSpinBox, QScrollBar, QSpinBox,
                               QToolTip, QWidget)

from ...widgets.q_real_slider import QRealSliderMixin
from ...widgets.q_slider_spin_box import QAbstractSliderSpinBox, QRealSliderSpinBox, QSliderSpinBox

_LineCharacters: Final[int] = 60
"""The widest line of a tool tip, in average characters of the font of the tool tips."""

_ValueTextProperty: Final[str] = "panelToolTipValueText"
"""The dynamic property where a widget of value keeps the *valueText* of its last tool tip."""


def panelToolTip(title: str, summary: str, widget: QWidget | None = None, *, default: float | str | None = None,
                 unit: str = "", valueText: Callable[[float], str] | None = None, choices: bool = False,
                 detail: str = "") -> str:
    """Rend l'infobulle d'un élément d'un panneau : un texte riche, coupé à une largeur lisible.

    Qt ne coupe les lignes que d'une infobulle en texte riche. Une
    infobulle en texte brut tient sur une seule ligne, aussi large que
    l'écran s'il le faut. Le texte rendu tient dans une largeur d'environ
    soixante caractères de la police des infobulles, quel que soit l'écran.
    Un texte court garde sa largeur naturelle. L'infobulle a toujours la
    même présentation :

    .. list-table::
       :header-rows: 1

       * - Ligne
         - Contenu
         - Présente
       * - 1
         - *title*, en gras
         - toujours
       * - 2
         - vide
         - toujours
       * - 3
         - *summary*, l'explication en une phrase
         - toujours
       * - 4
         - les valeurs du widget
         - pour un widget de valeur, ou une liste avec *default* ou *choices*
       * - 5
         - vide
         - avec *detail*
       * - 6
         - *detail*, la description détaillée, un paragraphe par ligne
         - avec *detail*

    Un widget de valeur est une boîte numérique (`QSpinBox`,
    `QDoubleSpinBox`), un curseur (`QSlider`, `QDial`, et les curseurs réels
    d'edustem, comme `QRealSlider`) ou un curseur doublé d'une boîte
    (`QSliderSpinBox`, `QRealSliderSpinBox`). Ses valeurs sont lues du
    widget au moment de l'appel : le minimum, le maximum, *default* s'il
    est donné, puis le pas. Une boîte les écrit comme elle écrit sa valeur,
    par `QSpinBox.textFromValue`, dans sa locale (virgule en français) et
    avec ses décimales, son préfixe et son suffixe : le suffixe est
    l'unité. Le pas s'écrit sans le préfixe, qui n'est pas une unité. Un
    curseur écrit ses valeurs dans sa locale, avec ses décimales s'il est
    réel, suivies de *unit*. Une boîte à pas adaptatif n'écrit pas son pas,
    qui varie avec la valeur. Pour une liste (`QComboBox`), *choices* écrit ses éléments
    et *default* l'élément de départ.

    .. rubric:: Un widget non linéaire

    Les valeurs d'un curseur logarithmique sont des crans, pas des
    grandeurs : ses bornes brutes, 0 et 105, ne diraient rien. *valueText*
    écrit une valeur brute du widget, unité comprise. L'aide s'en sert pour
    le minimum, le maximum et *default*, qui est lui aussi une valeur brute.
    Elle n'écrit pas de pas, qui varie d'un cran à l'autre : le détail peut
    décrire l'échelle. ::

        self.__speedSlider.setToolTip(panelToolTip(
            self.tr("Speed"), self.tr("Simulated seconds per real second."), self.__speedSlider,
            valueText=lambda notch: f"×{Speeds[notch]:.2f}", default=Speeds.index(1.0),
            detail=self.tr("Round values on a logarithmic scale.")))

    Le widget garde *valueText* jusqu'à son infobulle suivante :
    `toolTipBounds`, donc `checkPanel`, écrit ses bornes de la même façon.

    Les textes de l'appelant sont déjà traduits, par ``tr()``. La fonction
    les échappe : ``<`` ou ``&`` s'y lisent tels quels. Les mots des valeurs
    (*Min*, *Max*, *Défaut*, *Pas*, *Choix*) suivent la traduction de
    l'application. Une valeur ne se coupe jamais de son unité. ::

        self.__gravityBox.setToolTip(panelToolTip(
            self.tr("Gravity g"), self.tr("Acceleration of gravity."), self.__gravityBox,
            default=PendulumParameters.gravity))

    La valeur rendue est figée : un widget dont la plage change reçoit une
    infobulle neuve, écrite après le changement. Une étiquette qui
    accompagne le widget, dans une ligne de `QFormLayout`, reçoit la même.
    La fonction exige une `QApplication` : elle mesure le texte dans la
    police des infobulles.

    Args:
        title: le titre, sur une ligne.
        summary: l'explication en une phrase, sur une ligne.
        widget: le widget dont les valeurs sont écrites ; ``None`` pour un
            élément sans valeur, comme un graphique ou une étiquette.
        default: la valeur par défaut, un nombre du domaine d'un widget de
            valeur, entier pour un widget entier, ou le texte d'un élément
            d'une liste.
        unit: l'unité d'un curseur, écrite comme un suffixe de boîte, espace
            comprise s'il en faut une : ``" %"``, ``"°"``. Une boîte a déjà
            la sienne, son suffixe.
        valueText: la fonction qui écrit une valeur brute d'un widget de
            valeur non linéaire, unité comprise ; ``None`` pour un widget
            linéaire, dont la valeur est la grandeur.
        choices: vrai pour écrire les éléments d'une liste.
        detail: la description détaillée ; vide s'il n'y en a pas.

    Returns:
        L'infobulle, en HTML de Qt.

    Raises:
        ValueError: *title* ou *summary* est vide ou tient sur plusieurs
            lignes ; *default*, *unit*, *valueText* ou *choices* ne convient
            pas au widget ; *default* sort du domaine du widget ou n'est pas un de
            ses éléments.
    """
    for name, text in (("title", title), ("summary", summary)):
        if not text.strip():
            raise ValueError(f"the {name} of a tool tip must not be empty")
        if "\n" in text or "\r" in text:
            raise ValueError(f"the {name} of a tool tip fits on one line, without line breaks: {text!r}")
    paragraphs = [f"<b>{_escaped(title)}</b>", _escaped(summary)]
    values = _valuesLine(widget, default, unit, valueText, choices)
    if values:
        paragraphs.append(values)
    paragraphs.extend(_escaped(line) for line in detail.splitlines() if line.strip())
    body = "".join(f"<p>{paragraph}</p>" for paragraph in paragraphs)
    # A table of a fixed width: Qt wraps the text inside it, and its own guess, which halves the width
    # of a short tool tip, cannot narrow it.
    return (f'<table width="{_bodyWidth(body)}" cellspacing="0" cellpadding="0"><tr><td>{body}</td></tr>'
            f"</table>")


def toolTipBounds(widget: QWidget) -> tuple[str, str] | None:
    """Rend le minimum et le maximum d'un widget de valeur, tels que `panelToolTip` les écrit, en HTML.

    Ils sont lus au moment de l'appel, dans la locale du widget :
    ``"Min:&nbsp;0.10&nbsp;kg"``. Un curseur les rend sans son unité, que le
    widget ne connaît pas. Un widget non linéaire les écrit par le
    *valueText* de sa dernière infobulle. Une barre de défilement n'est pas
    un widget de valeur. Les widgets internes d'un curseur doublé d'une
    boîte (`QSliderSpinBox`) n'en sont pas non plus : le widget composé en
    est un.

    Args:
        widget: le widget dont les bornes sont lues.

    Returns:
        Le minimum et le maximum ; ``None`` si *widget* n'est ni une boîte
        numérique ni un curseur.
    """
    if not _isValueWidget(widget):
        return None
    return _boundItems(widget, "", widget.property(_ValueTextProperty))


def _escaped(text: str) -> str:
    """*text* échappé pour le HTML de Qt."""
    return html.escape(text, quote=False)


def _bodyWidth(body: str) -> int:
    """La largeur du texte *body*, en pixels : sa largeur naturelle, au plus `_LineCharacters` caractères."""
    font = QToolTip.font()
    limit = QFontMetrics(font).averageCharWidth() * _LineCharacters
    document = QTextDocument()
    document.setDefaultFont(font)
    document.setDocumentMargin(0)
    document.setHtml(body)
    document.setTextWidth(limit)
    return min(limit, math.ceil(document.idealWidth()) + 1)


def _isValueWidget(widget: QWidget) -> bool:
    """Vrai si *widget* est un widget de valeur : une boîte, un curseur, un curseur doublé d'une boîte.

    Jamais une barre de défilement, ni un widget interne d'un curseur doublé d'une boîte.
    """
    if isinstance(widget, QAbstractSliderSpinBox):
        return True
    if not isinstance(widget, (QSpinBox, QDoubleSpinBox, QAbstractSlider)) or isinstance(widget, QScrollBar):
        return False
    return not isinstance(widget.parentWidget(), QAbstractSliderSpinBox)


def _isInteger(widget: QWidget) -> bool:
    """Vrai si les valeurs du widget de valeur *widget* sont des entiers."""
    if isinstance(widget, QAbstractSliderSpinBox):
        return isinstance(widget, QSliderSpinBox)
    return isinstance(widget, QSpinBox) or (isinstance(widget, QAbstractSlider)
                                            and not isinstance(widget, QRealSliderMixin))


def _boundItems(widget: QWidget, unit: str, valueText: Callable[[float], str] | None) -> tuple[str, str]:
    """Le minimum et le maximum d'un widget de valeur, tels que `panelToolTip` les écrit, en HTML."""
    assert isinstance(widget, (QSpinBox, QDoubleSpinBox, QAbstractSlider, QAbstractSliderSpinBox))
    # The context of the texts is the name of the function, written out: lupdate reads only literals.
    minimum = QCoreApplication.translate("panelToolTip", "Min: %1")
    maximum = QCoreApplication.translate("panelToolTip", "Max: %1")
    return (_item(minimum, _number(widget, widget.minimum(), unit, valueText)),
            _item(maximum, _number(widget, widget.maximum(), unit, valueText)))


def _item(template: str, value: str) -> str:
    """Un élément de la ligne des valeurs, en HTML : *template* rempli de *value*, sans coupure possible."""
    return _escaped(template.replace("%1", value)).replace(" ", "&nbsp;")


def _number(widget: QSpinBox | QDoubleSpinBox | QAbstractSlider | QAbstractSliderSpinBox[Any], value: float,
            unit: str, valueText: Callable[[float], str] | None, prefixed: bool = True) -> str:
    """*value* écrit par *valueText*, sinon comme l'écrit *widget* : locale, décimales, préfixe et suffixe.

    Sans le préfixe si *prefixed* est faux, pour le pas.
    """
    if valueText is not None:
        return valueText(value)
    if isinstance(widget, (QSpinBox, QDoubleSpinBox, QAbstractSliderSpinBox)):
        prefix = widget.prefix() if prefixed else ""
        if isinstance(widget, QSpinBox):
            return prefix + widget.textFromValue(round(value)) + widget.suffix()
        if isinstance(widget, QDoubleSpinBox):
            return prefix + widget.textFromValue(value) + widget.suffix()
        # A slider doubled by a box writes its values as its box does: without a group separator.
        locale = QLocale(widget.locale())
        locale.setNumberOptions(locale.numberOptions() | QLocale.NumberOption.OmitGroupSeparator)
        if isinstance(widget, QRealSliderSpinBox):
            return prefix + locale.toString(float(value), "f", widget.decimals()) + widget.suffix()
        return prefix + locale.toString(round(value)) + widget.suffix()
    if isinstance(widget, QRealSliderMixin):
        return widget.locale().toString(float(value), "f", widget.decimals()) + unit
    return widget.locale().toString(round(value)) + unit


def _valuesLine(widget: QWidget | None, default: float | str | None, unit: str,
                valueText: Callable[[float], str] | None, choices: bool) -> str:
    """La ligne des valeurs de *widget*, en HTML ; vide s'il n'en a pas."""
    if widget is not None and _isValueWidget(widget):
        return _valueWidgetLine(widget, default, unit, valueText, choices)
    if unit:
        raise ValueError("unit is the unit of a slider: a spin box writes its suffix, other widgets have no unit")
    if valueText is not None:
        raise ValueError("valueText writes the values of a widget of value: a spin box or a slider")
    if isinstance(widget, QComboBox):
        return _listLine(widget, default, choices)
    if default is not None or choices:
        raise ValueError("default and choices need a widget of value or a list")
    return ""


def _valueWidgetLine(widget: QWidget, default: float | str | None, unit: str,
                     valueText: Callable[[float], str] | None, choices: bool) -> str:
    """La ligne des valeurs d'une boîte numérique ou d'un curseur : minimum, maximum, défaut et pas.

    Le widget garde *valueText*, ou l'oublie s'il n'y en a pas, pour `toolTipBounds`.
    """
    assert isinstance(widget, (QSpinBox, QDoubleSpinBox, QAbstractSlider, QAbstractSliderSpinBox))
    if choices:
        raise ValueError("choices are the items of a list, not of a widget of value")
    if unit and valueText is not None:
        raise ValueError("valueText writes the unit with each value: give no unit")
    if unit and isinstance(widget, (QAbstractSpinBox, QAbstractSliderSpinBox)):
        raise ValueError("the unit of a spin box is its suffix: set it with setSuffix()")
    items = list(_boundItems(widget, unit, valueText))
    if default is not None:
        if isinstance(default, str) or not widget.minimum() <= default <= widget.maximum():
            raise ValueError(f"default {default!r} is not a number between the bounds of the widget, "
                             f"{widget.minimum()} and {widget.maximum()}")
        if _isInteger(widget) and not float(default).is_integer():
            raise ValueError(f"default {default!r} is not an integer, the values of the widget")
        items.append(_item(QCoreApplication.translate("panelToolTip", "Default: %1"),
                           _number(widget, default, unit, valueText)))
    # No step for a widget that is not linear, or whose step adapts to the value: it would be false.
    adaptive = QAbstractSpinBox.StepType.AdaptiveDecimalStepType
    if valueText is None and not (isinstance(widget, (QSpinBox, QDoubleSpinBox)) and widget.stepType() is adaptive):
        items.append(_item(QCoreApplication.translate("panelToolTip", "Step: %1"),
                           _number(widget, widget.singleStep(), unit, None, prefixed=False)))
    widget.setProperty(_ValueTextProperty, valueText)
    return _joined(items)


def _listLine(widget: QComboBox, default: float | str | None, choices: bool) -> str:
    """La ligne des valeurs d'une liste : ses éléments si *choices*, son élément par défaut si *default*."""
    texts = [widget.itemText(index) for index in range(widget.count())]
    items: list[str] = []
    if choices:
        choiceTemplate = QCoreApplication.translate("panelToolTip", "Choices: %1")
        items.append(_escaped(choiceTemplate.replace("%1", ", ".join(texts))))
    if default is not None:
        if not isinstance(default, str) or default not in texts:
            raise ValueError(f"default {default!r} is not the text of an item of the list: {texts!r}")
        items.append(_item(QCoreApplication.translate("panelToolTip", "Default: %1"), default))
    return _joined(items)


def _joined(items: list[str]) -> str:
    """Les éléments d'une ligne des valeurs, séparés par un point médian qui reste à la fin de la ligne coupée."""
    return "&nbsp;· ".join(items)

