"""Le membre privé d'une classe, lu par son nom transformé.

Plomberie partagée par les notions de `learning_app` qui montrent une méthode
privée d'une autre classe dans leur code affiché (`QStepWalkthrough.Step.codeSource`).
Python transforme le nom `__x`, écrit dans le corps de la classe `Owner`, en
`_Owner__x`. Écrire ce nom transformé dans une notion est fragile, et
pyright ne le résout pas : `private_member(Owner, "x")` le construit et le
lit. Le code affiché ne change pas : c'est le même objet.
"""

from __future__ import annotations

from collections.abc import Callable


def private_member(owner: type, name: str) -> Callable[..., object] | property:
    """Le membre privé `__name` de la classe `owner`, lu par son nom transformé.

    Le nom transformé est `_Owner__name`, où `Owner` est le nom de la classe
    sans ses soulignés de tête, comme le fait Python. Une classe dont le nom
    n'est fait que de soulignés ne transforme rien : le membre garde le nom
    `__name`.

    Args:
        owner: La classe dont le corps définit le membre.
        name: Le nom du membre, sans ses deux soulignés de tête (« paintRing »
            pour `__paintRing`).

    Returns:
        Le membre tel que la classe le rend : une fonction pour une méthode,
        l'objet `property` pour une propriété.

    Raises:
        AttributeError: La classe n'a pas ce membre privé.
        TypeError: Le membre n'est ni une fonction ni une propriété (une
            donnée de classe, par exemple).

    Exemple :
        >>> class _Sample:
        ...     def __hidden(self) -> int:
        ...         return 1
        >>> private_member(_Sample, "hidden") is _Sample._Sample__hidden
        True
    """
    class_name = owner.__name__.lstrip("_")
    mangled = f"_{class_name}__{name}" if class_name else f"__{name}"
    try:
        member: object = getattr(owner, mangled)
    except AttributeError:
        raise AttributeError(f"{owner.__qualname__} has no private member __{name} ({mangled})") from None
    if isinstance(member, property) or callable(member):
        return member
    raise TypeError(f"{owner.__qualname__}.__{name} is neither a function nor a property")
