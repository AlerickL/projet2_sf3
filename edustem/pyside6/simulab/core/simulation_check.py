"""Vérification d'une simulation contre le contrat du moteur, sans Qt.

`checkSimulation` exécute quelques pas d'une `Simulation` et rend la liste
des règles enfreintes, en phrases lisibles. `SimulationRules` donne les
règles qu'elle vérifie.

Dépendances locales : le contrat qu'elle vérifie (`simulation_contract`),
avec ses outils des paramètres. Elle atteint par le module du contrat ses
aides réservées (`_assignParameters` et la lecture des annotations), pour
changer les paramètres comme le moteur.
"""

from __future__ import annotations

import copy
import dataclasses
import json
import math
import numbers
import re
from collections.abc import Mapping
from typing import Any, Final

import numpy as np

from . import simulation_contract
from .simulation_contract import DeliveryPolicy, EngineConfig, Simulation, parametersFromDict, parametersToDict

SimulationRules: Final[tuple[str, ...]] = (
    "dt is a finite number of seconds, strictly positive",
    "frozenState() does not change the simulation",
    "the frozen state is really frozen: a frozen dataclass whose numpy arrays are read-only and share no "
    "memory with the simulation",
    "the frozen state does not change when the simulation steps",
    "step() changes the state, without raising an exception",
    "reset() restores the initial state",
    "finished is a boolean, false after reset()",
    "parameters() returns None or a frozen dataclass whose fields all have a default",
    "each parameter is named in camelCase, annotated as a bool, an int, a float, a str, an Enum or a tuple of them, "
    "and holds exactly that type",
    "the parameters survive a round trip through a JSON file",
    "engineConfig() returns an EngineConfig that sets only speed and tickPeriod",
    "reset() and step() keep the parameters: only the engine changes them",
    "after a change of parameters, reset() gives the state of a new simulation built with them",
)
"""Les règles que vérifie `checkSimulation`, une phrase chacune, en anglais, dans l'ordre de la vérification.

Une application les montre quand une simulation passe, par exemple dans une
fenêtre de résultat, et les traduit au besoin.
"""


def checkSimulation(simulation: Simulation[Any, Any], steps: int = 5,
                    changes: Mapping[str, object] | None = None) -> list[str]:
    """Vérifie une simulation contre le contrat et rend les problèmes trouvés.

    La fonction exerce la simulation comme le ferait le moteur : elle lit
    `Simulation.dt`, réinitialise, prend des états figés et calcule *steps*
    pas. Elle examine aussi ses paramètres et la configuration qu'elle
    propose au moteur. Elle rend une phrase par règle enfreinte, en
    anglais, comme un message d'assertion. Une liste vide veut dire que
    rien n'a été détecté. On l'appelle dans les tests de la simulation : ::

        self.assertEqual(checkSimulation(MySimulation()), [])

    Les règles vérifiées :

    - `Simulation.dt` est un nombre réel fini, strictement positif ;
    - `Simulation.frozenState` ne modifie pas la simulation : deux appels de
      suite donnent le même état ;
    - l'état figé l'est vraiment : une classe de données déclarée avec
      ``@dataclass(frozen=True)``, dont les tableaux numpy, à toute
      profondeur (classe de données, tuple, liste, dictionnaire), sont en
      lecture seule et ne partagent pas la mémoire de la simulation ;
    - l'état figé ne change pas quand la simulation avance ;
    - `Simulation.step` fait évoluer l'état, sans lever d'exception ;
    - `Simulation.reset` restaure l'état initial ;
    - `Simulation.finished` est un booléen, faux après `Simulation.reset` ;
    - `Simulation.parameters` rend ``None`` ou une classe de données figée,
      dont chaque champ a un défaut : ``P()`` se construit ;
    - chaque paramètre a un nom en camelCase, une annotation permise
      (``bool``, ``int``, ``float``, ``str``, une énumération ou un ``tuple``
      de ces types) et une valeur de ce type exact, défaut compris ; la
      seule métadonnée d'un champ est ``"reset"``, qui vaut ``True`` ;
    - les paramètres reviennent égaux d'un aller-retour par un fichier JSON
      (`parametersToDict`, `parametersFromDict`) ;
    - `Simulation.engineConfig` rend un `EngineConfig` qui ne règle que
      la vitesse et la période du tic ;
    - `Simulation.reset` et `Simulation.step` gardent les paramètres : seul
      le moteur les change ;
    - après un changement des paramètres, `Simulation.reset` donne l'état
      d'une simulation neuve, construite avec eux.

    ``SimulationRules``, une constante du même module, donne ces règles en
    anglais, une phrase chacune, dans cet ordre.

    La dernière règle ne se vérifie qu'avec *changes*, des valeurs aux noms
    des champs, comme celles de `QSimulationEngine.changeParameters`. La
    fonction applique ces changements comme le moteur, réinitialise et
    calcule *steps* pas. Puis elle compare l'état atteint à celui d'une
    simulation neuve, construite par ``type(simulation)(parameters)`` et
    avancée de même. Une différence trahit une copie d'un paramètre gardée
    par la simulation. Par exemple, pour le trafic, dont le nombre de
    voitures est un paramètre : ::

        self.assertEqual(checkSimulation(Traffic(), changes={"count": 10}), [])

    Une simulation sans paramètres passe les règles des paramètres sans
    rien, sauf si elle reçoit *changes* : la vérification le signale.

    Le figement ne se vérifie que sur les tableaux numpy. Une liste, un
    dictionnaire ou une ``deque`` copiés restent modifiables dans
    l'état figé, et passent sans alerte. On leur préfère un tuple, ou un
    autre type figé.

    Les pas s'arrêtent avant *steps* si la simulation finit, comme dans
    le moteur, qui n'avance jamais une simulation finie.

    Une exception levée par la simulation devient un problème de la liste,
    et les vérifications qui demandent des pas s'arrêtent là. La simulation
    est réinitialisée au début et à la fin, avec ses paramètres de départ.

    Args:
        simulation: la simulation à vérifier.
        steps: le nombre de pas calculés pour les vérifications.
        changes: des valeurs de paramètres aux noms des champs, pour la
            dernière règle ; ``None`` pour s'en passer.

    Returns:
        Les problèmes trouvés, une phrase chacun ; une liste vide si aucun.
    """
    # Read first: the steps of the first rules may change parameters that the rule 12 must report.
    parameters, parameterProblems, readable = _parametersProblems(simulation)
    problems, stepped = _contractProblems(simulation, steps)
    problems.extend(parameterProblems)
    problems.extend(_engineConfigProblems(simulation))
    if stepped and readable and parameters is not None:
        problems.extend(_keptParametersProblems(simulation, parameters, steps))
    elif readable and parameters is not None:
        _restore(simulation, parameters)
    if changes is not None:
        if parameters is None and readable:
            problems.append("changes were given, but the simulation declares no parameters")
        elif stepped and readable:
            problems.extend(_changesProblems(simulation, parameters, changes, steps))
    return problems


def _contractProblems(simulation: Simulation[Any, Any], steps: int) -> tuple[list[str], bool]:
    """Les problèmes des règles de l'état, et vrai si les pas ont pu se faire jusqu'au bout."""
    problems: list[str] = []
    try:
        dt = simulation.dt
    except Exception as error:
        return [f"reading dt raised {type(error).__name__}: {error}"], False
    if isinstance(dt, bool) or not isinstance(dt, numbers.Real) or not math.isfinite(dt) or dt <= 0:
        problems.append(f"dt must be a positive finite number of seconds, got {dt!r}")

    try:
        simulation.reset()
        initial = simulation.frozenState()
        again = simulation.frozenState()
    except Exception as error:
        return problems + [f"reset() or frozenState() raised {type(error).__name__}: {error}"], False
    if not _same(initial, again):
        problems.append("two frozenState() calls in a row differ: frozenState() must not change the simulation")
    problems.extend(_frozenProblems(initial))
    kept = copy.deepcopy(initial)

    finishedProblem = _finishedProblem(simulation)
    if finishedProblem:
        return problems + [finishedProblem], False

    try:
        done = _advance(simulation, steps)
        after = simulation.frozenState()
    except Exception as error:
        return problems + [f"step() raised {type(error).__name__}: {error}"], False
    if not _same(initial, kept):
        problems.append("a frozen state changed after step(): it must be a copy, not a view of the live state")
    # Compared to the deep copy: a frozen state that shares the live state has moved with it.
    if done > 0 and _same(kept, after):
        problems.append(f"the frozen state did not change after {done} steps: does step() update the state?")
    if _sharesMemory(initial, after):
        problems.append("two frozen states share memory: each frozenState() must copy its arrays")

    try:
        simulation.reset()
        restored = simulation.frozenState()
    except Exception as error:
        return problems + [f"reset() raised {type(error).__name__}: {error}"], False
    if not _same(kept, restored):
        problems.append("reset() did not restore the initial state")
    finishedProblem = _finishedProblem(simulation)
    if finishedProblem:
        problems.append(finishedProblem)
    return problems, True


def _parametersProblems(simulation: Simulation[Any, Any]) -> tuple[Any, list[str], bool]:
    """Les paramètres, les problèmes des règles 8 à 10, et vrai si les paramètres sont une classe de données lisible."""
    try:
        parameters = simulation.parameters()
    except Exception as error:
        return None, [f"parameters() raised {type(error).__name__}: {error}"], False
    if parameters is None:
        return None, [], True
    if not dataclasses.is_dataclass(parameters) or isinstance(parameters, type):
        return parameters, [f"parameters() must return None or a frozen dataclass, got {type(parameters).__name__}"], \
            False
    parametersType = type(parameters)
    name = parametersType.__name__
    problems: list[str] = []
    if not parametersType.__dataclass_params__.frozen:  # type: ignore[attr-defined]
        problems.append(f"{name} must be declared with @dataclass(frozen=True)")
    default: Any = None
    try:
        default = parametersType()
    except Exception as error:
        problems.append(f"{name}() raised {type(error).__name__}: {error}: every parameter needs a default, "
                        "accepted by __post_init__")
    try:
        hints = simulation_contract._parameterHints(parametersType)  # pyright: ignore[reportPrivateUsage]
    except Exception as error:
        return parameters, problems + [f"the annotations of {name} cannot be read: {type(error).__name__}: {error}"], \
            True
    supported = True
    for field in dataclasses.fields(parametersType):
        problems.extend(_fieldProblems(field, hints[field.name]))
        supported = supported and simulation_contract._isSupportedAnnotation(  # pyright: ignore[reportPrivateUsage]
            hints[field.name])
    for value in (parameters, default):
        if value is not None:
            problems.extend(problem for problem in simulation_contract._parameterTypeProblems(  # pyright: ignore[reportPrivateUsage]
                value) if problem not in problems)
    if supported:
        problems.extend(_roundTripProblems(parameters))
    return parameters, problems, True


def _fieldProblems(field: dataclasses.Field[Any], hint: Any) -> list[str]:
    """Les problèmes du nom, de l'annotation et des métadonnées d'un champ de paramètres (règle 9)."""
    problems: list[str] = []
    name = field.name
    if not _CamelCase.fullmatch(name):
        if name[:1].isupper():
            problems.append(f"parameter {name!r} looks like a constant: declare it as ClassVar, or name it in camelCase")
        else:
            problems.append(f"parameter {name!r} must be named in camelCase, like maxSpeed")
    if not simulation_contract._isSupportedAnnotation(hint):  # pyright: ignore[reportPrivateUsage]
        annotation = simulation_contract._annotationName(hint)  # pyright: ignore[reportPrivateUsage]
        problems.append(f"parameter {name!r} is annotated {annotation}: a parameter is a bool, an int, a float, a str, "
                        "an Enum or a tuple of them")
    for key, value in field.metadata.items():
        if key != "reset":
            problems.append(f"parameter {name!r}: unknown metadata key {key!r}, the only key is \"reset\"")
        elif value is not True:
            problems.append(f"parameter {name!r}: the metadata \"reset\" must be True, got {value!r}")
    return problems


def _roundTripProblems(parameters: Any) -> list[str]:
    """Le problème d'un aller-retour des paramètres par un fichier JSON (règle 10), s'il y en a un."""
    prefix = "the parameters do not survive a round trip through a JSON file"
    try:
        text = json.dumps(parametersToDict(parameters), allow_nan=False)
        back = parametersFromDict(parameters, json.loads(text))
    except Exception as error:
        return [f"{prefix}: {type(error).__name__}: {error}"]
    if back != parameters:
        return [f"{prefix}: {parameters!r} came back as {back!r}"]
    return []


def _engineConfigProblems(simulation: Simulation[Any, Any]) -> list[str]:
    """Les problèmes de la configuration que propose la simulation (règle 11)."""
    try:
        config = simulation.engineConfig()
    except Exception as error:
        return [f"engineConfig() raised {type(error).__name__}: {error}"]
    if not isinstance(config, EngineConfig):
        return [f"engineConfig() must return an EngineConfig, got {type(config).__name__}"]
    ignored = [name for name, default in (("deliveryPeriod", EngineConfig.DefaultDeliveryPeriod),
                                          ("deliveryPolicy", DeliveryPolicy.OnDemand))
               if getattr(config, name) != default]
    if ignored:
        return [f"engineConfig() sets {' and '.join(ignored)}, which the engine ignores: a simulation proposes only "
                "speed and tickPeriod"]
    return []


def _keptParametersProblems(simulation: Simulation[Any, Any], parameters: Any, steps: int) -> list[str]:
    """Le problème de paramètres changés par `Simulation.reset` ou `Simulation.step` (règle 12), s'il y en a un."""
    problems: list[str] = []
    try:
        simulation.reset()
        afterReset = simulation.parameters()
        _advance(simulation, steps)
        afterSteps = simulation.parameters()
    except Exception as error:
        problems.append(f"reset() or step() raised {type(error).__name__}: {error}")
    else:
        if afterReset is not parameters or afterSteps is not parameters:
            problems.append("parameters() changed during reset() or step(): only the engine changes the parameters")
    _restore(simulation, parameters)
    return problems


def _changesProblems(simulation: Simulation[Any, Any], parameters: Any, changes: Mapping[str, object],
                     steps: int) -> list[str]:
    """Le problème d'une simulation qui ne suit pas ses paramètres changés (règle 13), s'il y en a un."""
    try:
        changed = parametersFromDict(parameters, changes)
    except (TypeError, ValueError) as error:
        return [f"changes {changes!r} are refused: {error}"]
    try:
        simulation_contract._assignParameters(simulation, changed)  # pyright: ignore[reportPrivateUsage]
        simulation.reset()
        done = _advance(simulation, steps)
        reached = simulation.frozenState()
    except Exception as error:
        return [f"after the changes {changes!r}, reset() or step() raised {type(error).__name__}: {error}"]
    finally:
        _restore(simulation, parameters)
    simulationType = type(simulation)
    try:
        fresh = simulationType(changed)
    except Exception as error:
        return [f"a new {simulationType.__name__} cannot be built from its parameters alone: "
                f"{type(error).__name__}: {error}"]
    try:
        fresh.reset()
        _advance(fresh, done)
        expected = fresh.frozenState()
    except Exception as error:
        return [f"a new {simulationType.__name__} built with the changes {changes!r} raised "
                f"{type(error).__name__}: {error}"]
    if not _same(reached, expected):
        return [f"after the changes {changes!r}, reset() and {done} steps do not give the state of a new "
                f"{simulationType.__name__} built with these parameters: does the simulation keep a copy of a "
                "parameter?"]
    return []


_CamelCase: Final[re.Pattern[str]] = re.compile(r"[a-z][A-Za-z0-9]*")
"""Le nom d'un paramètre : une clé du fichier, en camelCase."""


def _advance(simulation: Simulation[Any, Any], steps: int) -> int:
    """Calcule au plus *steps* pas, sans dépasser la fin de la simulation ; rend le nombre de pas faits."""
    done = 0
    while done < steps and not simulation.finished:
        simulation.step()
        done += 1
    return done


def _restore(simulation: Simulation[Any, Any], parameters: Any) -> None:
    """Rétablit les paramètres de départ, puis réinitialise, sans lever."""
    try:
        if simulation.parameters() is not parameters:
            simulation_contract._assignParameters(simulation, parameters)  # pyright: ignore[reportPrivateUsage]
        simulation.reset()
    except Exception:
        pass


def _finishedProblem(simulation: Simulation[Any, Any]) -> str:
    """Le problème de `Simulation.finished` juste après une réinitialisation, ou une chaîne vide."""
    try:
        finished = simulation.finished
    except Exception as error:
        return f"reading finished raised {type(error).__name__}: {error}"
    if not isinstance(finished, (bool, np.bool_)):
        return f"finished must be a boolean, got {finished!r}"
    if finished:
        return "finished is true after reset(): reset() must make the simulation unfinished"
    return ""


def _frozenProblems(frozen: Any) -> list[str]:
    """Problèmes de figement d'un état figé."""
    problems: list[str] = []
    if not dataclasses.is_dataclass(frozen) or isinstance(frozen, type):
        problems.append(f"frozenState() should return a frozen dataclass, got {type(frozen).__name__}")
    elif not type(frozen).__dataclass_params__.frozen:  # type: ignore[attr-defined]
        problems.append(f"{type(frozen).__name__} must be declared with @dataclass(frozen=True)")
    for name, array in _arrays(frozen):
        if array.flags.writeable:
            problems.append(f"array {name} of the frozen state is writable: use frozenCopy()")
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
    firstParts, secondParts = _parts(first), _parts(second)
    if firstParts == [("state", first)]:
        try:
            return bool(first == second)
        except Exception:
            return first is second
    return len(firstParts) == len(secondParts) and all(
        _same(a, b) for (_, a), (_, b) in zip(firstParts, secondParts))


def _sharesMemory(first: Any, second: Any) -> bool:
    """Vrai si deux états figés partagent un tableau numpy."""
    firstArrays = [array for _, array in _arrays(first)]
    secondArrays = [array for _, array in _arrays(second)]
    return any(np.shares_memory(a, b) for a in firstArrays for b in secondArrays)
