"""Vérification d'un panneau de Simulab contre le contrat de sa base, dans les tests.

`check_panel` exerce un `QSimulationPanel` comme le ferait l'application et
rend la liste des règles enfreintes, en phrases lisibles. C'est, pour un
panneau, ce que `check_simulation` est pour une simulation. Les tests
l'appellent par l'assertion de
`~edustem.pyside6.simulation.widgets.panel_test_case.PanelTestCase`.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), la vue de
base (`q_simulation_view`) et `q_simulation_panel`, la base des panneaux.
"""

from __future__ import annotations

import copy
import json
import time
from collections.abc import Callable
from typing import Any, Final

import numpy as np
from PySide6.QtCore import QCoreApplication, QEventLoop, QSize
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (QAbstractButton, QAbstractSlider, QComboBox, QDoubleSpinBox, QLabel, QSpinBox,
                               QTabWidget, QWidget)

from ..core.q_simulation_engine import QSimulationEngine
from .q_simulation_panel import QSimulationPanel
from .q_simulation_view import QSimulationView


def check_panel(panel: QSimulationPanel[Any], changes: dict[str, object] | None = None) -> list[str]:
    r"""Vérifie un panneau contre le contrat de `QSimulationPanel` et rend les problèmes trouvés.

    La fonction appelle les méthodes du panneau comme le ferait
    l'application. Elle rend une phrase par règle enfreinte, en anglais,
    comme un message d'assertion. Une liste vide veut dire que rien n'a été
    détecté. On l'appelle dans les tests du panneau, avec des paramètres
    différents de ceux de départ. Le plus simple passe par l'assertion de
    `~edustem.pyside6.simulation.widgets.panel_test_case.PanelTestCase`,
    qui fournit aussi l'application Qt et arrête le moteur après le test : ::

        panel = self.track(QMyPanel())
        self.assert_follows_contract(panel, changes={"count": 5})

    Les règles vérifiées :

    - `QSimulationPanel.shortTitle`, `QSimulationPanel.longTitle`,
      `QSimulationPanel.summary` et `QSimulationPanel.description` rendent
      un texte non vide ; les trois premiers tiennent sur une ligne ;
    - `QSimulationPanel.exportedFilePrefix` rend un texte non vide, sans
      espace ni caractère interdit dans un nom de fichier
      (``/ \ : * ? " < > |``) ;
    - la simulation de départ est acceptée par `check_simulation`, par
      `QSimulationPanel.checkSimulation`. Chacun de ses problèmes est
      rapporté, précédé de ``simulation:`` ;
    - `QSimulationPanel.view` rend ``None`` ou une `QSimulationView` ;
    - `QSimulationPanel.updateSettings` accepte les trois états de marche
      de `QSimulationEngine.RunState` sans exception, et suit la règle du
      grisage (voir plus bas) ;
    - `QSimulationPanel.exportStateTable`, appelée avec l'état du dernier
      instantané du moteur, rend ``None`` ou une table non vide. Les noms
      de ses champs sont des textes non vides, leurs valeurs des tableaux
      numpy numériques à une dimension, tous de même longueur ;
    - `QSimulationPanel.exportPlotTables` rend ``None`` ou un dictionnaire
      non vide. Ses clés sont des textes sûrs pour un nom de fichier, ses
      valeurs des tables de graphique, non vides, aux mêmes règles que celle
      de l'état ;
    - `QSimulationPanel.exportImages` rend ``None`` ou un dictionnaire non
      vide.
      Ses clés sont des textes sûrs pour un nom de fichier, ses valeurs des
      `QImage` non nulles. Les images ne dépendent pas de l'affichage : le
      panneau, placé dans un onglet jamais visité d'une fenêtre affichée,
      rend des images non nulles, de mêmes clés et de mêmes tailles qu'une
      fois l'onglet visité. `QWidget.grab` y échoue : le widget n'a jamais
      été mis en page. Le remède : une taille choisie, par
      `QSimulationView.renderImage` ou par un graphique d'export ;
    - `QSimulationPanel.exportParameters` rend ``None``, ou un dictionnaire
      à clés textuelles qui revient identique d'un aller-retour en JSON.
      `QSimulationPanel.importParameters` de ce dictionnaire le laisse
      inchangé ;
    - un changement de paramètres par `QSimulationPanel.importParameters`
      émet `QSimulationPanel.parameterChanged`, appelle
      `QSimulationEngine.modify` et se lit ensuite dans
      `QSimulationPanel.exportParameters`.

    La dernière règle demande *changes*. Si le panneau a des paramètres et
    que *changes* manque, la vérification le rapporte. Si le panneau n'a
    pas de paramètres, *changes* donné est aussi un problème.

    .. rubric:: La règle du grisage

    Un réglage du panneau est un widget de saisie : boîte numérique, liste,
    curseur ou case à cocher. La fonction change chacun d'eux d'un cran,
    note ce que reçoit le moteur, puis remet sa valeur. Un réglage qui
    appelle ``engine().modify(..., reset=True)`` réinitialise la simulation ;
    un réglage qui l'appelle sans réinitialisation s'applique en direct ; un réglage
    qui ne l'appelle pas, comme l'affichage d'une trace, n'est pas vérifié.
    Ensuite, après `QSimulationPanel.updateSettings` de chaque état de
    marche, `QWidget.isEnabled` doit suivre la règle du moteur :

    .. list-table::
       :header-rows: 1

       * - État de marche
         - Réglages qui réinitialisent
         - Réglages en direct
       * - `QSimulationEngine.RunState.Stopped`
         - actifs
         - actifs
       * - `QSimulationEngine.RunState.Running`
         - grisés
         - actifs
       * - `QSimulationEngine.RunState.Error`
         - grisés
         - grisés

    Un widget caché (`QWidget.isVisibleTo` faux) n'est pas un réglage : les
    widgets internes d'une liste ou d'un graphique ne comptent pas.

    Une exception levée par une méthode du panneau devient un problème de
    la liste, avec son type et son message. Les vérifications qui n'en
    dépendent pas se poursuivent.

    La vérification des images selon l'affichage ne se fait que pour un
    panneau sans parent et jamais affiché, comme dans un test : la fonction
    le place un moment dans une fenêtre d'onglets, puis le rend sans parent.

    La fonction exige une `QApplication` existante, celle qu'a déjà exigée
    la construction du panneau. Elle fait tourner la boucle d'événements le
    temps que le moteur livre son premier instantané, cinq secondes au plus.
    Elle ne démarre jamais le moteur. Elle laisse le panneau comme elle l'a
    trouvé : ses réglages suivent l'état de marche courant, et ses
    paramètres de départ sont rétablis.

    Args:
        panel: le panneau à vérifier.
        changes: des paramètres partiels, dont chaque valeur diffère de la
            valeur courante ; ``None`` si le panneau n'a pas de paramètres.

    Returns:
        Les problèmes trouvés, une phrase chacun ; une liste vide si aucun.
    """
    problems: list[str] = []
    problems.extend(_identity_problems(panel))
    problems.extend(_file_prefix_problems(panel))
    problems.extend(_simulation_problems(panel))
    problems.extend(_view_problems(panel))
    problems.extend(_settings_problems(panel))
    problems.extend(_state_table_problems(panel))
    problems.extend(_plot_table_problems(panel))
    problems.extend(_image_problems(panel))
    problems.extend(_parameter_problems(panel, changes))
    return problems


_SNAPSHOT_TIMEOUT_S: Final[float] = 5.0
"""The longest wait for the first snapshot of the engine, in seconds."""

_HOST_SIZE: Final[QSize] = QSize(1000, 700)
"""The size of the window of tabs that holds the panel while its images are checked."""

_FORBIDDEN_FILE_NAME_CHARACTERS: Final[str] = '/\\:*?"<>|'
"""The characters that Windows, macOS or Linux refuse in a file name."""


class _Failed:
    """The result of a call that raised: the problem is already reported."""


_FAILED: Final[_Failed] = _Failed()


def _call(problems: list[str], description: str, function: Callable[..., Any], *args: Any) -> Any:
    """Le résultat de ``function(*args)``, ou `_FAILED` après avoir rapporté l'exception levée."""
    try:
        return function(*args)
    except Exception as error:
        problems.append(f"{description} raised {type(error).__name__}: {error}")
        return _FAILED


def _identity_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des quatre textes d'identité."""
    problems: list[str] = []
    texts: list[tuple[str, Callable[[], str], bool]] = [
        ("shortTitle()", panel.shortTitle, True),
        ("longTitle()", panel.longTitle, True),
        ("summary()", panel.summary, True),
        ("description()", panel.description, False),
    ]
    for description, method, single_line in texts:
        text = _call(problems, description, method)
        if text is _FAILED:
            continue
        if not isinstance(text, str):
            problems.append(f"{description} must return a str, got {type(text).__name__}")
        elif not text.strip():
            problems.append(f"{description} must not be empty")
        elif single_line and ("\n" in text or "\r" in text):
            problems.append(f"{description} must fit on one line, without line breaks: got {text!r}")
    return problems


def _file_prefix_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes du préfixe du nom des fichiers exportés."""
    problems: list[str] = []
    prefix = _call(problems, "exportedFilePrefix()", panel.exportedFilePrefix)
    if prefix is _FAILED:
        return problems
    if not isinstance(prefix, str):
        problems.append(f"exportedFilePrefix() must return a str, got {type(prefix).__name__}")
    elif not prefix:
        problems.append("exportedFilePrefix() must not be empty")
    elif (unsafe := _unsafe_characters(prefix)):
        problems.append(f"exportedFilePrefix() returned {prefix!r}, with characters not allowed in a file name: "
                        f"{unsafe}")
    return problems


def _simulation_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la simulation de départ, rapportés par `check_simulation`."""
    problems: list[str] = []
    found = _call(problems, "checkSimulation()", panel.checkSimulation)
    if found is not _FAILED:
        problems.extend(f"simulation: {problem}" for problem in found)
    return problems


def _view_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la vue de la simulation."""
    problems: list[str] = []
    view = _call(problems, "view()", panel.view)
    if view is not _FAILED and view is not None and not isinstance(view, QSimulationView):
        problems.append(f"view() must return None or a QSimulationView, got {type(view).__name__}")
    return problems


def _settings_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de `QSimulationPanel.updateSettings`, appelée avec chaque état de marche : exceptions et grisage."""
    problems: list[str] = []
    resetting, live = _classified_settings(panel)
    RunState = QSimulationEngine.RunState
    # Whether each kind of setting must be enabled in each run state: (resetting, live).
    expected = {RunState.Stopped: (True, True), RunState.Running: (False, True), RunState.Error: (False, False)}
    for run_state in RunState:
        description = f"updateSettings(RunState.{run_state.name})"
        if _call(problems, description, panel.updateSettings, run_state) is _FAILED:
            continue
        resetting_enabled, live_enabled = expected[run_state]
        for widgets, enabled, kind in ((resetting, resetting_enabled, "resets the simulation"),
                                       (live, live_enabled, "applies live")):
            for widget in widgets:
                if widget.isEnabled() != enabled:
                    state = "enabled" if widget.isEnabled() else "greyed"
                    wanted = "enable" if enabled else "grey"
                    problems.append(f"{description} left {_widget_name(widget, panel)} {state}, but it {kind}: "
                                    f"{wanted} it in this run state")
    # Back to the settings of the current run state. It is one of the three
    # states above: an exception here is already reported.
    _call([], "updateSettings()", panel.updateSettings, panel.engine().runState())
    return problems


def _classified_settings(panel: QSimulationPanel[Any]) -> tuple[list[QWidget], list[QWidget]]:
    """Les réglages du panneau qui réinitialisent la simulation, puis ceux qui s'appliquent en direct.

    Chaque widget de saisie visible est changé d'un cran, puis remis : les appels de
    ``engine().modify`` pendant le changement disent sa sorte.
    """
    engine = panel.engine()
    original_modify = engine.modify
    resets: list[bool] = []

    def recording_modify(modification: Any, *, reset: bool = False) -> None:
        resets.append(reset)
        original_modify(modification, reset=reset)

    resetting: list[QWidget] = []
    live: list[QWidget] = []
    for widget in panel.findChildren(QWidget):
        if not widget.isVisibleTo(panel):
            continue
        restore = _nudge_preparation(widget)
        if restore is None:
            continue
        nudge, undo = restore
        resets.clear()
        # An instance attribute hides the method, for the panel's calls only, until it is deleted.
        engine.modify = recording_modify  # type: ignore[method-assign]
        try:
            nudge()
        except Exception:
            # The setting fails: other checks report the methods of the panel; this one leaves it out.
            resets.clear()
        finally:
            del engine.modify
        found = list(resets)
        try:
            undo()
        except Exception:
            pass
        if any(found):
            resetting.append(widget)
        elif found:
            live.append(widget)
    return resetting, live


def _nudge_preparation(widget: QWidget) -> tuple[Callable[[], None], Callable[[], None]] | None:
    """Les deux gestes qui changent *widget* d'un cran puis le remettent ; ``None`` si ce n'est pas un réglage."""
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        value = widget.value()
        step = 1 if value < widget.maximum() else -1
        return (lambda: widget.stepBy(step)), (lambda: widget.setValue(value))
    if isinstance(widget, QComboBox) and widget.count() > 1:
        index = widget.currentIndex()
        return (lambda: widget.setCurrentIndex((index + 1) % widget.count())), (lambda: widget.setCurrentIndex(index))
    if isinstance(widget, QAbstractSlider):
        value = widget.value()
        step = widget.singleStep() if value < widget.maximum() else -widget.singleStep()
        return (lambda: widget.setValue(value + step)), (lambda: widget.setValue(value))
    if isinstance(widget, QAbstractButton) and widget.isCheckable():
        checked = widget.isChecked()
        return (lambda: widget.setChecked(not checked)), (lambda: widget.setChecked(checked))
    return None


def _widget_name(widget: QWidget, panel: QWidget) -> str:
    """Le nom d'un réglage dans un message, et sa classe.

    Son nom d'objet, sinon son nom accessible, sinon le texte de son étiquette (le `QLabel` dont il
    est le compagnon, comme dans une ligne de `QFormLayout`), sinon son propre texte.
    """
    name = widget.objectName() or widget.accessibleName()
    if not name:
        labels = [label.text() for label in panel.findChildren(QLabel) if label.buddy() is widget]
        name = labels[0].replace("&", "").rstrip(" :") if labels else ""
    if not name and isinstance(widget, QAbstractButton):
        name = widget.text().replace("&", "")
    kind = type(widget).__name__
    return f"{name!r} ({kind})" if name else f"a {kind} without name"


def _state_table_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la table de l'état, calculée sur le dernier instantané du moteur."""
    engine = panel.engine()
    if engine.isShutDown() and engine.lastSnapshot() is None:
        return ["no snapshot arrived: the engine is shut down, exportStateTable() could not be checked"]
    if not _wait_until(lambda: engine.lastSnapshot() is not None, _SNAPSHOT_TIMEOUT_S):
        return [f"no snapshot arrived within {_SNAPSHOT_TIMEOUT_S:g} s: exportStateTable() could not be checked"]
    snapshot = engine.lastSnapshot()
    assert snapshot is not None
    problems: list[str] = []
    table = _call(problems, "exportStateTable(state)", panel.exportStateTable, snapshot.state)
    if table is _FAILED or table is None:
        return problems
    if not isinstance(table, dict):
        return [f"exportStateTable() must return None or a dict, got {type(table).__name__}"]
    if not table:
        return ["exportStateTable() returned an empty dict: return None when the panel exports no state"]
    return problems + _table_problems("exportStateTable()", table)


def _plot_table_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des tables des graphiques : une table par graphique."""
    problems: list[str] = []
    tables = _call(problems, "exportPlotTables()", panel.exportPlotTables)
    if tables is _FAILED or tables is None:
        return problems
    if not isinstance(tables, dict):
        return [f"exportPlotTables() must return None or a dict, got {type(tables).__name__}"]
    if not tables:
        return ["exportPlotTables() returned an empty dict: return None when the panel has no plot"]
    for key, table in tables.items():
        if not isinstance(key, str) or not key:
            problems.append(f"exportPlotTables() keys must be non-empty str, got {key!r}")
            continue
        if (unsafe := _unsafe_characters(key)):
            problems.append(f"exportPlotTables() key {key!r} has characters not allowed in a file name: {unsafe}")
        if not isinstance(table, dict):
            problems.append(f"exportPlotTables() plot {key!r} must be a table, a dict of fields, "
                            f"got {type(table).__name__}")
        elif not table:
            problems.append(f"exportPlotTables() plot {key!r} has no field")
        else:
            problems.extend(_table_problems(f"exportPlotTables() plot {key!r}:", table))
    return problems


def _table_problems(where: str, table: dict[Any, Any]) -> list[str]:
    """Problèmes des champs d'une table : noms non vides, tableaux numpy numériques à une dimension, même longueur."""
    problems: list[str] = []
    lengths: dict[str, int] = {}
    for key, field in table.items():
        if not isinstance(key, str) or not key:
            problems.append(f"{where} field names must be non-empty str, got {key!r}")
            continue
        if not isinstance(field, np.ndarray):
            problems.append(f"{where} field {key!r} must be a numpy array, got {type(field).__name__}")
            continue
        if field.dtype.kind not in "biuf":
            problems.append(f"{where} field {key!r} must be numeric, got dtype {field.dtype}")
        if field.ndim != 1:
            problems.append(f"{where} field {key!r} must be one-dimensional, got shape {field.shape}")
        else:
            lengths[key] = len(field)
    if len(set(lengths.values())) > 1:
        problems.append(f"{where} fields must all have the same length, got {lengths}")
    return problems


def _image_problems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des images exportées."""
    problems: list[str] = []
    images = _call(problems, "exportImages()", panel.exportImages)
    if images is _FAILED or images is None:
        return problems
    if not isinstance(images, dict):
        return [f"exportImages() must return None or a dict, got {type(images).__name__}"]
    if not images:
        return ["exportImages() returned an empty dict: return None when the panel exports no image"]
    for key, image in images.items():
        if not isinstance(key, str) or not key:
            problems.append(f"exportImages() keys must be non-empty str, got {key!r}")
            continue
        if (unsafe := _unsafe_characters(key)):
            problems.append(f"exportImages() key {key!r} has characters not allowed in a file name: {unsafe}")
        if not isinstance(image, QImage):
            problems.append(f"exportImages() value {key!r} must be a QImage, got {type(image).__name__}")
        elif image.isNull():
            problems.append(f"exportImages() image {key!r} is null: draw or grab a non-empty image")
    if not problems:
        problems.extend(_display_problems(panel, images))
    return problems


def _display_problems(panel: QSimulationPanel[Any], images: dict[str, QImage]) -> list[str]:
    """Problèmes des images qui dépendent de l'affichage : onglet jamais visité, puis visité."""
    if panel.parentWidget() is not None or panel.isVisible():
        return []
    tabs = QTabWidget()
    tabs.addTab(QWidget(), "first")
    tabs.addTab(panel, "panel")
    tabs.resize(_HOST_SIZE)
    tabs.show()
    try:
        QCoreApplication.processEvents()
        problems: list[str] = []
        hidden = _call(problems, "exportImages() in a tab never visited", panel.exportImages)
        tabs.setCurrentIndex(1)
        QCoreApplication.processEvents()
        shown = _call(problems, "exportImages() in a tab visited", panel.exportImages)
        if problems or not isinstance(hidden, dict) or not isinstance(shown, dict):
            return problems or ["exportImages() returns no dict once the panel is in a tab"]
        if set(hidden) != set(shown) or set(shown) != set(images):
            return [f"exportImages() keys change with the display: {sorted(hidden)} in a tab never visited, "
                    f"{sorted(shown)} once visited"]
        for key in shown:
            before, after = hidden[key], shown[key]
            if before.isNull() or before.size() != after.size():
                problems.append(
                    f"exportImages() image {key!r} depends on the display: {before.width()} x {before.height()} "
                    f"in a tab never visited, {after.width()} x {after.height()} once visited; render it at a "
                    f"chosen size (QSimulationView.renderImage, or a plot of its own, never shown)")
        return problems
    finally:
        tabs.removeTab(1)
        panel.setParent(None)
        tabs.deleteLater()


def _parameter_problems(panel: QSimulationPanel[Any], changes: dict[str, object] | None) -> list[str]:
    """Problèmes des paramètres : JSON, aller-retour par `QSimulationPanel.importParameters`, puis *changes*."""
    problems: list[str] = []
    original = _call(problems, "exportParameters()", panel.exportParameters)
    if original is _FAILED:
        return problems
    if original is None:
        if changes is not None:
            problems.append("changes were given, but exportParameters() returns None: the panel has no parameters")
        return problems
    if not isinstance(original, dict):
        return [f"exportParameters() must return None or a dict, got {type(original).__name__}"]
    if (bad_keys := [key for key in original if not isinstance(key, str)]):
        return [f"exportParameters() keys must be str, got {bad_keys!r}"]
    try:
        round_trip = json.loads(json.dumps(original, allow_nan=False))
    except (TypeError, ValueError) as error:
        problems.append(f"exportParameters() must be JSON-serializable: {type(error).__name__}: {error}")
    else:
        if round_trip != original:
            problems.append(f"exportParameters() must survive a JSON round trip unchanged: {original!r} came back as "
                            f"{round_trip!r} (use lists, not tuples, and str keys)")

    if _call(problems, "importParameters(exportParameters())", panel.importParameters,
             copy.deepcopy(original)) is not _FAILED:
        after = _call(problems, "exportParameters()", panel.exportParameters)
        if after is not _FAILED and after != original:
            problems.append(f"importParameters(exportParameters()) changed the parameters: {original!r} became "
                            f"{after!r}")

    if changes is None:
        problems.append("changes are missing: pass changes={...}, with values that differ from exportParameters(), "
                        "to check that a change emits parameterChanged and goes through engine().modify()")
    else:
        problems.extend(_change_problems(panel, original, changes))

    # Leaves the panel with its starting parameters.
    if _call(problems, "importParameters(starting parameters)", panel.importParameters,
             copy.deepcopy(original)) is not _FAILED:
        restored = _call(problems, "exportParameters()", panel.exportParameters)
        if restored is not _FAILED and restored != original:
            problems.append(f"importParameters() did not restore the starting parameters {original!r}: "
                            f"got {restored!r}")
    return problems


def _change_problems(panel: QSimulationPanel[Any], original: dict[str, object],
                     changes: dict[str, object]) -> list[str]:
    """Problèmes d'un changement de paramètres : signal émis, moteur appelé, valeurs lues ensuite."""
    if not isinstance(changes, dict) or not changes:
        return [f"changes must be a non-empty dict of parameters, got {changes!r}"]
    if (unknown := [key for key in changes if key not in original]):
        return [f"changes has keys that exportParameters() does not return: {unknown!r}"]
    if (unchanged := [key for key, value in changes.items() if original[key] == value]):
        return [f"changes must differ from the current parameters, but {unchanged!r} keep their values"]

    problems: list[str] = []
    emissions: list[tuple[str, str]] = []
    modifications: list[object] = []
    engine = panel.engine()
    original_modify = engine.modify

    def record_emission(label: str, value: str) -> None:
        emissions.append((label, value))

    def counting_modify(*args: Any, **kwargs: Any) -> None:
        modifications.append(args)
        original_modify(*args, **kwargs)

    panel.parameterChanged.connect(record_emission)
    # An instance attribute hides the method, for the panel's calls only, until it is deleted.
    engine.modify = counting_modify  # type: ignore[method-assign]
    try:
        applied = _call(problems, "importParameters(changes)", panel.importParameters, copy.deepcopy(changes))
    finally:
        del engine.modify
        panel.parameterChanged.disconnect(record_emission)
    if applied is _FAILED:
        return problems
    if not emissions:
        problems.append("importParameters(changes) did not emit parameterChanged: emit it after each engine().modify()")
    if not modifications:
        problems.append("importParameters(changes) did not call engine().modify(): every change must go through "
                        "the engine")
    after = _call(problems, "exportParameters()", panel.exportParameters)
    if after is _FAILED:
        return problems
    if not isinstance(after, dict):
        return problems + [f"exportParameters() must return a dict after importParameters(changes), got {after!r}"]
    for key, value in changes.items():
        if key not in after or after[key] != value:
            problems.append(f"after importParameters(changes), exportParameters()[{key!r}] is {after.get(key)!r}, "
                            f"expected {value!r}")
    return problems


def _unsafe_characters(name: str) -> str:
    """Les caractères de *name* interdits dans un nom de fichier, espaces compris, sans doublon ; vide si aucun."""
    unsafe = dict.fromkeys(character for character in name
                           if character in _FORBIDDEN_FILE_NAME_CHARACTERS or character.isspace()
                           or not character.isprintable())
    return " ".join(repr(character) for character in unsafe)


def _wait_until(condition: Callable[[], bool], timeout_s: float) -> bool:
    """Fait tourner la boucle d'événements jusqu'à ce que *condition* soit vraie, *timeout_s* secondes au plus."""
    deadline = time.monotonic() + timeout_s
    while not condition():
        if time.monotonic() > deadline:
            return condition()
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 20)
        time.sleep(0.001)
    return True
