"""Vérification d'une simulation contre le contrat du moteur, sans Qt.

`check_simulation` exécute quelques pas d'une `Simulation` et rend la liste
des règles enfreintes, en phrases lisibles. `SIMULATION_RULES` donne les
règles qu'elle vérifie.

Dépendances locales : le contrat qu'elle vérifie (`simulation_contract`).
"""

from __future__ import annotations

import copy
import dataclasses
import math
import numbers
from typing import Any, Final

import numpy as np

from .simulation_contract import Simulation

SIMULATION_RULES: Final[tuple[str, ...]] = (
    "dt is a finite number of seconds, strictly positive",
    "frozen_state() does not change the simulation",
    "the frozen state is really frozen: a frozen dataclass whose numpy arrays are read-only and share no "
    "memory with the simulation",
    "the frozen state does not change when the simulation steps",
    "step() changes the state, without raising an exception",
    "reset() restores the initial state",
)
"""Les règles que vérifie `check_simulation`, une phrase chacune, en anglais, dans l'ordre de la vérification.

Une application les montre quand une simulation passe, par exemple dans une
fenêtre de résultat, et les traduit au besoin.
"""


def check_simulation(simulation: Simulation[Any], steps: int = 5) -> list[str]:
    """Vérifie une simulation contre le contrat et rend les problèmes trouvés.

    La fonction exerce la simulation comme le ferait le moteur : elle lit
    `Simulation.dt`, réinitialise, prend des états figés et calcule *steps*
    pas. Elle rend une phrase par règle enfreinte, en anglais, comme un
    message d'assertion. Une liste vide veut dire que rien n'a été
    détecté. On l'appelle dans les tests de la simulation : ::

        self.assertEqual(check_simulation(MySimulation()), [])

    Les règles vérifiées :

    - `Simulation.dt` est un nombre réel fini, strictement positif ;
    - `Simulation.frozen_state` ne modifie pas la simulation : deux appels de
      suite donnent le même état ;
    - l'état figé l'est vraiment : une classe de données déclarée avec
      ``@dataclass(frozen=True)``, dont les tableaux numpy, à toute
      profondeur (classe de données, tuple, liste, dictionnaire), sont en
      lecture seule et ne partagent pas la mémoire de la simulation ;
    - l'état figé ne change pas quand la simulation avance ;
    - `Simulation.step` fait évoluer l'état, sans lever d'exception ;
    - `Simulation.reset` restaure l'état initial.

    ``SIMULATION_RULES``, une constante du même module, donne ces règles en
    anglais, une phrase chacune, dans cet ordre.

    Le figement ne se vérifie que sur les tableaux numpy. Une liste, un
    dictionnaire ou une ``deque`` copiés restent modifiables dans
    l'état figé, et passent sans alerte. On leur préfère un tuple, ou un
    autre type figé.

    Une exception levée par la simulation devient un problème de la liste,
    et la vérification s'arrête là. La simulation est réinitialisée au début
    et à la fin.

    Args:
        simulation: la simulation à vérifier.
        steps: le nombre de pas calculés pour les vérifications.

    Returns:
        Les problèmes trouvés, une phrase chacun ; une liste vide si aucun.
    """
    problems: list[str] = []
    try:
        dt = simulation.dt
    except Exception as error:
        return [f"reading dt raised {type(error).__name__}: {error}"]
    if isinstance(dt, bool) or not isinstance(dt, numbers.Real) or not math.isfinite(dt) or dt <= 0:
        problems.append(f"dt must be a positive finite number of seconds, got {dt!r}")

    try:
        simulation.reset()
        initial = simulation.frozen_state()
        again = simulation.frozen_state()
    except Exception as error:
        return problems + [f"reset() or frozen_state() raised {type(error).__name__}: {error}"]
    if not _same(initial, again):
        problems.append("two frozen_state() calls in a row differ: frozen_state() must not change the simulation")
    problems.extend(_frozen_problems(initial))
    kept = copy.deepcopy(initial)

    try:
        for _ in range(steps):
            simulation.step()
        after = simulation.frozen_state()
    except Exception as error:
        return problems + [f"step() raised {type(error).__name__}: {error}"]
    if not _same(initial, kept):
        problems.append("a frozen state changed after step(): it must be a copy, not a view of the live state")
    # Compared to the deep copy: a frozen state that shares the live state has moved with it.
    if steps > 0 and _same(kept, after):
        problems.append(f"the frozen state did not change after {steps} steps: does step() update the state?")
    if _shares_memory(initial, after):
        problems.append("two frozen states share memory: each frozen_state() must copy its arrays")

    try:
        simulation.reset()
        restored = simulation.frozen_state()
    except Exception as error:
        return problems + [f"reset() raised {type(error).__name__}: {error}"]
    if not _same(kept, restored):
        problems.append("reset() did not restore the initial state")
    return problems


def _frozen_problems(frozen: Any) -> list[str]:
    """Problèmes de figement d'un état figé."""
    problems: list[str] = []
    if not dataclasses.is_dataclass(frozen) or isinstance(frozen, type):
        problems.append(f"frozen_state() should return a frozen dataclass, got {type(frozen).__name__}")
    elif not type(frozen).__dataclass_params__.frozen:  # type: ignore[attr-defined]
        problems.append(f"{type(frozen).__name__} must be declared with @dataclass(frozen=True)")
    for name, array in _arrays(frozen):
        if array.flags.writeable:
            problems.append(f"array {name} of the frozen state is writable: use frozen_copy()")
    return problems


def _parts(value: Any) -> list[tuple[str, Any]]:
    """Champs d'une dataclass, éléments d'un tuple, d'une liste ou d'un dictionnaire, ou la valeur elle-même."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return [(field.name, getattr(value, field.name)) for field in dataclasses.fields(value)]
    if isinstance(value, (tuple, list)):
        return [(f"[{index}]", item) for index, item in enumerate(value)]
    if isinstance(value, dict):
        return [(f"[{key!r}]", item) for key, item in value.items()]
    return [("state", value)]


def _arrays(value: Any, path: str = "", depth: int = 0) -> list[tuple[str, np.ndarray]]:
    """Tous les tableaux numpy d'un état figé, à toute profondeur, avec leur chemin (`inner.positions`)."""
    if isinstance(value, np.ndarray):
        return [(path or "state", value)]
    parts = _parts(value)
    if depth > 16 or parts == [("state", value)]:
        return []
    found: list[tuple[str, np.ndarray]] = []
    for name, item in parts:
        child = name if not path else (path + name if name.startswith("[") else f"{path}.{name}")
        found.extend(_arrays(item, child, depth + 1))
    return found


def _same(first: Any, second: Any) -> bool:
    """Égalité de valeur entre deux états figés, tableaux numpy compris."""
    if isinstance(first, np.ndarray) or isinstance(second, np.ndarray):
        return isinstance(first, np.ndarray) and isinstance(second, np.ndarray) and \
            first.shape == second.shape and bool(np.array_equal(first, second, equal_nan=first.dtype.kind in "fc"))
    first_parts, second_parts = _parts(first), _parts(second)
    if first_parts == [("state", first)]:
        try:
            return bool(first == second)
        except Exception:
            return first is second
    return len(first_parts) == len(second_parts) and all(
        _same(a, b) for (_, a), (_, b) in zip(first_parts, second_parts))


def _shares_memory(first: Any, second: Any) -> bool:
    """Vrai si deux états figés partagent un tableau numpy."""
    first_arrays = [array for _, array in _arrays(first)]
    second_arrays = [array for _, array in _arrays(second)]
    return any(np.shares_memory(a, b) for a in first_arrays for b in second_arrays)
