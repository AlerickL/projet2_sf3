"""Écrire un widget abstrait, que Python refuse d'instancier tant qu'il lui manque une méthode.

`QAbstractWidget` est la classe à connaître. On en dérive au lieu de `QWidget`, et on marque du
décorateur `abc.abstractmethod` les méthodes que chaque classe dérivée doit fournir. Pour un objet
sans interface graphique, `QAbstractObject` joue le même rôle.

Dépendances locales : `core/q_abstract_object.py`, pour la métaclasse `QABCMeta`, que les deux
bases partagent. Le module n'importe de Qt que `QWidget`.
"""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from ..core.q_abstract_object import QABCMeta


class QAbstractWidget(QWidget, metaclass=QABCMeta):
    """Base d'un widget abstrait, que Python refuse d'instancier tant qu'il lui reste une méthode abstraite.

    En Python, une classe abstraite dérive de la classe `abc.ABC` et marque du décorateur
    `abc.abstractmethod` les méthodes que ses classes dérivées doivent fournir. Python refuse alors
    de l'instancier. Ce mécanisme ne fonctionne pas avec un widget. ``class QPanel(QWidget, ABC)``
    lève `TypeError` dès sa définition, car `QWidget` et `abc.ABC` ont des métaclasses
    incompatibles. Et même une fois ce conflit levé, PySide6 construit le widget sans la
    vérification de Python : un widget abstrait s'instancie sans erreur.

    `QAbstractWidget` règle les deux problèmes. On en dérive au lieu de `QWidget` pour écrire la
    base d'une famille de widgets : ils partagent une interface et une partie du code, mais chacun
    fournit sa version de quelques méthodes. Dans la bibliothèque, `QAbstractRangeSlider`,
    `QAbstractRangeSliderSpinBox` et `QAbstractSliderSpinBox` en dérivent. `QAbstractWidget` est à
    `QWidget` ce que `QAbstractObject` est à `QObject`.

    .. rubric:: Écrire un widget abstrait

    La classe abstraite s'écrit comme tout widget : constructeur, layout, signaux et slots. Chaque
    méthode à fournir porte le décorateur `abc.abstractmethod`. Le code de la base peut l'appeler :
    c'est la classe dérivée qui en donne le corps. Ici, la base affiche une valeur, et chaque
    classe dérivée l'écrit à sa manière : ::

        class QValueDisplay(QAbstractWidget):
            def __init__(self, parent: QWidget | None = None) -> None:
                super().__init__(parent)
                self.__label = QLabel(self)

            def setValue(self, value: float) -> None:
                self.__label.setText(self.textFromValue(value))

            @abstractmethod
            def textFromValue(self, value: float) -> str: ...

        class QPercentDisplay(QValueDisplay):
            @override
            def textFromValue(self, value: float) -> str:
                return f"{value:.0%}"

    ``QPercentDisplay()`` construit un widget ordinaire, et ses propres classes dérivées
    s'instancient aussi. Une classe dérivée qui oublie ``textFromValue`` reste abstraite. Python ne
    le signale pas à sa définition, mais à son instanciation. `QAbstractRangeSlider` suit ce
    patron : la base dessine le curseur, et chaque classe dérivée écrit ses nombres.

    .. rubric:: Instanciation refusée

    Appeler une classe à qui il reste une méthode abstraite lève `TypeError`. Le message nomme la
    classe et ses méthodes abstraites, en ordre alphabétique. La vérification précède toute
    construction : l'erreur survient même avant la création de la `QApplication`.

    >>> from abc import abstractmethod
    >>> class QPanel(QAbstractWidget):
    ...     @abstractmethod
    ...     def refresh(self) -> None: ...
    >>> QPanel()
    Traceback (most recent call last):
        ...
    TypeError: Cannot instantiate abstract class QPanel with abstract methods: refresh

    `QAbstractWidget` elle-même ne déclare aucune méthode abstraite : elle s'instancie, mais ne
    sert qu'à être dérivée.

    .. rubric:: Fonctionnement et limites

    Le travail revient à la métaclasse `QABCMeta`, qui réunit `abc.ABCMeta` et la métaclasse de
    Shiboken, puis vérifie les méthodes abstraites à chaque appel de la classe. `QAbstractObject`
    emploie la même. Pour rendre abstraite une classe dérivée d'un autre widget de Qt, on la nomme
    soi-même : ``QAbstractRangeSpinBox`` dérive ainsi de `QAbstractSpinBox` avec
    ``metaclass=QABCMeta``.

    Les deux bases sont parallèles, comme `QWidget` et `QObject`. Un `QAbstractWidget` est un
    `QObject` et un `QPaintDevice`, comme tout widget, mais pas un `QAbstractObject` : PySide6 ne
    permet pas à une classe de dériver de deux classes qui descendent chacune de `QObject`.

    La vérification a lieu à l'appel de la classe, ``QPanel()``. Un appel direct de
    ``QPanel.__new__(QPanel)`` la contourne, comme toute vérification faite par une métaclasse.
    Le code ordinaire ne le fait jamais.

    See Also:
        `QWidget`, `QAbstractObject`, `abc.ABC`.
    """
