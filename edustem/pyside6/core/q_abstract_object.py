"""Écrire un objet Qt abstrait, que Python refuse d'instancier tant qu'il lui manque une méthode.

`QAbstractObject` est la classe à connaître. On en dérive au lieu de `QObject`, et on marque du
décorateur `abc.abstractmethod` les méthodes que chaque classe dérivée doit fournir. Pour un
widget, `QAbstractWidget` joue le même rôle.

Le module contient aussi `QABCMeta`, la métaclasse qui fait ce travail pour toute classe de
PySide6. Les deux bases l'emploient déjà. On ne la nomme soi-même que pour rendre abstraite une
classe dérivée d'une autre classe de Qt.

Dépendances locales : aucune. Le module n'importe que `QObject`.
"""

from __future__ import annotations

from abc import ABCMeta
from typing import Any, cast

from PySide6.QtCore import QObject


# ABCMeta must come first: in the other order, its logic never runs and __abstractmethods__ is missing.
# type(QObject) is Shiboken's metaclass, shared by every PySide6 class, QObject or not.
class QABCMeta(ABCMeta, type(QObject)):
    """La métaclasse des classes abstraites de PySide6 : `ABCMeta` et la métaclasse de Shiboken réunies.

    Une classe qui dérive à la fois d'une classe de Qt et de la classe `abc.ABC` ne se définit
    pas : Python lève `TypeError` (*metaclass conflict*). `ABC` emploie `ABCMeta`, et toute classe
    de PySide6 emploie la métaclasse de Shiboken, l'outil de liaison de PySide6. C'est la même
    pour `QObject`, `QWidget` ou `QRunnable`. Cette métaclasse dérive des deux et lève le conflit.
    `ABCMeta` vient en premier : dans l'autre ordre, il ne calcule pas les méthodes abstraites.

    Cela ne suffit pas. `ABCMeta` calcule bien les méthodes abstraites de la classe
    (``__abstractmethods__``), mais c'est ``object.__new__`` qui refuse l'instanciation en Python
    pur, et PySide6 construit un objet sans passer par lui. Une classe abstraite s'instancierait
    alors sans erreur. Le test du module le vérifie avec PySide6 6.11. `__call__` fait donc la
    vérification lui-même, avant toute construction. Placée sur la métaclasse, elle vaut pour
    toutes les classes de la hiérarchie.

    On ne la nomme pas pour un objet ou un widget : `QAbstractObject` et `QAbstractWidget`
    l'emploient déjà. On la nomme pour rendre abstraite une classe dérivée d'une autre classe de
    Qt. Dans la bibliothèque, ``QAbstractRangeSpinBox`` dérive ainsi de `QAbstractSpinBox` : ::

        class QAbstractRangeSpinBox[T: (int, float)](QAbstractSpinBox, metaclass=QABCMeta):
            ...

    Comme elle dérive d'`ABCMeta`, les vérificateurs de types (pyright, Pylance) signalent eux
    aussi, dès l'écriture du code, l'instanciation d'une classe abstraite.

    See Also:
        `QAbstractObject`, `edustem.pyside6.widgets.q_abstract_widget.QAbstractWidget`.
    """

    # Typing cls as type[C] gives a call the instance type of its class. Returning Any made
    # every instance Any for a type checker, and checked the arguments against *args only.
    def __call__[C](cls: type[C], *args: Any, **kwargs: Any) -> C:
        """Construit une instance de *cls*, sauf s'il lui reste une méthode abstraite.

        Args:
            *args: Les arguments du constructeur.
            **kwargs: Les arguments nommés du constructeur.

        Returns:
            La nouvelle instance.

        Raises:
            TypeError: S'il reste une méthode abstraite à *cls*. Le message nomme la classe et ses
                méthodes abstraites, en ordre alphabétique.
        """
        # type[C] hides the metaclass, which the cast restores: cls is always a QABCMeta.
        abstractMethods = cast(QABCMeta, cls).__abstractmethods__
        if abstractMethods:
            methods = ", ".join(sorted(abstractMethods))
            raise TypeError(
                f"Cannot instantiate abstract class {cls.__name__} "
                f"with abstract methods: {methods}"
            )

        return super().__call__(*args, **kwargs)


class QAbstractObject(QObject, metaclass=QABCMeta):
    """Base d'un objet Qt abstrait, que Python refuse d'instancier tant qu'il lui reste une méthode abstraite.

    En Python, une classe abstraite dérive de la classe `abc.ABC` et marque du décorateur
    `abc.abstractmethod` les méthodes que ses classes dérivées doivent fournir. Python refuse alors
    de l'instancier. Ce mécanisme ne fonctionne pas avec un `QObject`.
    ``class QWorker(QObject, ABC)`` lève `TypeError` dès sa définition, car `QObject` et `abc.ABC`
    ont des métaclasses incompatibles. Et même une fois ce conflit levé, PySide6 construit l'objet
    sans la vérification de Python : un objet abstrait s'instancie sans erreur.

    `QAbstractObject` règle les deux problèmes. On en dérive au lieu de `QObject` pour écrire le
    contrat d'un objet sans interface graphique, qui a des signaux et des slots, mais dont chaque
    classe dérivée fournit sa version de quelques méthodes. Dans la bibliothèque,
    `QAbstractLatexRenderer`, le contrat d'un moteur de rendu de formules, en dérive.
    `QAbstractObject` est à `QObject` ce que `QAbstractWidget` est à `QWidget` : pour un widget, on
    dérive de `QAbstractWidget`.

    .. rubric:: Écrire un objet abstrait

    La classe abstraite s'écrit comme tout `QObject` : constructeur, signaux et slots. Chaque
    méthode à fournir porte le décorateur `abc.abstractmethod`. Le code de la base peut l'appeler :
    c'est la classe dérivée qui en donne le corps. Une classe dérivée qui les fournit toutes
    s'instancie normalement, et ses propres classes dérivées aussi. Une classe dérivée qui en oublie
    une reste abstraite. Python ne le signale pas à sa définition, mais à son instanciation.

    .. rubric:: Instanciation refusée

    Appeler une classe à qui il reste une méthode abstraite lève `TypeError`. Le message nomme la
    classe et ses méthodes abstraites, en ordre alphabétique. La vérification précède toute
    construction.

    >>> from abc import abstractmethod
    >>> class QWorker(QAbstractObject):
    ...     @abstractmethod
    ...     def run(self) -> str: ...
    >>> QWorker()
    Traceback (most recent call last):
        ...
    TypeError: Cannot instantiate abstract class QWorker with abstract methods: run

    `QAbstractObject` elle-même ne déclare aucune méthode abstraite : elle s'instancie, mais ne
    sert qu'à être dérivée.

    .. rubric:: Fonctionnement et limites

    Le travail revient à la métaclasse `QABCMeta`, qui réunit `ABCMeta` et la métaclasse de
    Shiboken, puis vérifie les méthodes abstraites à chaque appel de la classe. `QAbstractWidget`
    emploie la même.

    Les deux bases sont parallèles, comme `QObject` et `QWidget`. Un `QAbstractWidget` est un
    `QObject`, comme tout widget, mais pas un `QAbstractObject` : PySide6 ne permet pas à une
    classe de dériver de deux classes qui descendent chacune de `QObject`.

    La vérification a lieu à l'appel de la classe, ``QWorker()``. Un appel direct de
    ``QWorker.__new__(QWorker)`` la contourne, comme toute vérification faite par une métaclasse.
    Le code ordinaire ne le fait jamais.

    See Also:
        `QObject`, `QAbstractWidget`, `abc.ABC`.
    """
