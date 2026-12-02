"""Vérification d'un panneau de Simulab contre le contrat de sa base, dans les tests.

`checkPanel` exerce un `QSimulationPanel` comme le ferait l'application et
rend la liste des règles enfreintes, en phrases lisibles. C'est, pour un
panneau, ce que `checkSimulation` est pour une simulation. Les tests
l'appellent par l'assertion de
`~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase`.

`checkPanelCost` signale à part, sans rien faire échouer, les causes
connues du coût d'affichage d'un panneau, comptées pendant une marche
courte du moteur.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), le
contrat (`core/simulation_contract.py`), pour lire et comparer les
paramètres, la vue de base (`q_simulation_view`), `q_simulation_panel`, la
base des panneaux, et `panel_tool_tip`, l'aide des infobulles. Des widgets
d'edustem, `widgets/q_slider_spin_box.py` : un curseur doublé d'une boîte
est un seul widget de valeur.
"""

from __future__ import annotations

import copy
import dataclasses
import html
import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final, override

import numpy as np
from PySide6.QtCore import QCoreApplication, QEvent, QEventLoop, QObject, QSize, QTimer
# Qt of QtGui: the one of QtCore, with mightBeRichText.
from PySide6.QtGui import QImage, Qt
from PySide6.QtWidgets import (QAbstractButton, QAbstractSlider, QAbstractSpinBox, QComboBox, QDoubleSpinBox, QLabel,
                               QSpinBox, QTabWidget, QWidget)

from ...widgets.q_slider_spin_box import QAbstractSliderSpinBox

from ..core.q_simulation_engine import QSimulationEngine
from ..core.simulation_contract import needsReset, parametersFromDict, parametersToDict
# The rule of the tool tips reads the bounds as the help writes them: one format, in one module.
from .panel_tool_tip import toolTipBounds
from .q_simulation_panel import QSimulationPanel
from .q_simulation_view import QSimulationView


def checkPanel(panel: QSimulationPanel[Any], changes: dict[str, object] | None = None,
               viewChanges: dict[str, object] | None = None) -> list[str]:
    r"""Vérifie un panneau contre le contrat de `QSimulationPanel` et rend les problèmes trouvés.

    La fonction appelle les méthodes du panneau comme le ferait
    l'application. Elle rend une phrase par règle enfreinte, en anglais,
    comme un message d'assertion. Une liste vide veut dire que rien n'a été
    détecté. On l'appelle dans les tests du panneau, avec des paramètres
    et des options d'affichage différents de ceux de départ. Le plus simple
    passe par l'assertion de
    `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase`,
    qui fournit aussi l'application Qt et arrête le moteur après le test : ::

        panel = self.track(QMyPanel())
        self.assertFollowsContract(panel, changes={"count": 5}, viewChanges={"showTrace": False})

    Les règles vérifiées :

    - `QSimulationPanel.shortTitle`, `QSimulationPanel.longTitle`,
      `QSimulationPanel.summary` et `QSimulationPanel.description` rendent
      un texte non vide ; les trois premiers tiennent sur une ligne ;
    - `QSimulationPanel.exportedFilePrefix` rend un texte non vide, sans
      espace ni caractère interdit dans un nom de fichier
      (``/ \ : * ? " < > |``) ;
    - la simulation de départ est acceptée par `checkSimulation`, par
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
    - les paramètres et les réglages suivent les règles de la rubrique
      suivante ;
    - les infobulles suivent la rubrique « Les infobulles » ;
    - `QSimulationPanel.exportView` rend ``None``, ou un dictionnaire aux
      clés en camelCase qui revient identique d'un aller-retour en JSON.
      `QSimulationPanel.importView` de ce dictionnaire le laisse inchangé.
      Avec *viewChanges*, `QSimulationPanel.importView` les applique, et
      `QSimulationPanel.exportView` les rend ensuite. `QSimulationPanel.importView`
      n'appelle jamais le moteur.

    *changes* manquant pour une simulation qui a des paramètres est un
    problème, comme *changes* donné pour une simulation qui n'en a pas.
    De même pour *viewChanges* et les options d'affichage.

    .. rubric:: Les paramètres et les réglages

    Un réglage du panneau est un widget de saisie : boîte numérique, liste,
    curseur ou case à cocher. Un widget caché (`QWidget.isVisibleTo` faux)
    n'est pas un réglage : les widgets internes d'une liste ou d'un
    graphique ne comptent pas. La fonction change chaque réglage d'un cran,
    note ce que reçoit le moteur, puis remet sa valeur. Les règles :

    .. list-table::
       :header-rows: 1

       * - Règle
         - Vérification
       * - état de départ
         - avant tout cran, `QSimulationPanel.showParameters` des paramètres
           du moteur ne change la valeur d'aucun réglage : le constructeur
           finit par cet appel
       * - sans retour
         - `QSimulationPanel.showParameters` n'envoie rien au moteur, ni au
           départ ni pendant `QSimulationPanel.importParameters` : elle
           bloque les signaux des widgets
       * - paramètres
         - `QSimulationPanel.importParameters` de *changes* les applique, et
           `QSimulationPanel.exportParameters` les rend ensuite
       * - widgets à jour
         - après *changes*, pour chaque champ changé, au moins un des
           réglages qui l'envoient montre une autre valeur qu'avant
       * - `QSimulationPanel.parameterChanged`
         - un réglage dont le cran change les paramètres l'émet
       * - valeur refusée
         - aucun cran n'envoie une valeur que les paramètres refusent
       * - grisage
         - voir le tableau suivant

    Un réglage réinitialise la simulation si son cran change un champ
    marqué ``reset``
    (`~edustem.pyside6.simulab.core.simulation_contract.needsReset`) ou appelle
    ``engine().modify(..., reset=True)``. Il s'applique en direct s'il ne
    change que des champs en direct, ou appelle ``engine().modify`` sans
    réinitialisation. Un réglage qui n'appelle pas le moteur, comme
    l'affichage d'une trace, n'est pas vérifié. Après
    `QSimulationPanel.updateSettings` de chaque état de marche,
    `QWidget.isEnabled` doit suivre la règle du moteur :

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

    .. rubric:: Les infobulles

    Qt ne coupe les lignes que d'une infobulle en texte riche : une
    infobulle en texte brut s'étend sur toute la largeur de l'écran. Le
    panneau écrit donc ses infobulles par
    `~edustem.pyside6.simulab.widgets.panel_tool_tip.panelToolTip`, et la
    règle C10 le vérifie, sur le panneau et tous ses widgets, cachés
    compris :

    .. list-table::
       :header-rows: 1

       * - Règle
         - Vérification
       * - texte riche
         - chaque infobulle non vide, et celle de chaque élément d'une
           liste, est du texte riche (`Qt.mightBeRichText`)
       * - bornes
         - l'infobulle d'un widget de valeur, boîte numérique ou curseur,
           contient son minimum et son maximum tels que l'aide les écrit
           au moment de la vérification
           (`~edustem.pyside6.simulab.widgets.panel_tool_tip.toolTipBounds`) :
           une infobulle écrite avant un changement de plage est refusée

    Une barre de défilement n'est pas un widget de valeur. Un curseur
    doublé d'une boîte d'edustem (`QSliderSpinBox`, `QRealSliderSpinBox`)
    en est un seul : son infobulle compte, ses widgets internes ne sont pas
    vérifiés. Une boîte en lecture seule est un affichage, pas un réglage :
    elle n'a pas à dire ses bornes. Une infobulle riche écrite à la main
    passe si elle contient les bornes, quels que soient ses espaces :
    ``Min: 0``, ``Min:&nbsp;0`` ou ``Min:0``. Une unité peut suivre un
    nombre.

    .. rubric:: Le déroulement

    Une exception levée par une méthode du panneau devient un problème de
    la liste, avec son type et son message. Les vérifications qui n'en
    dépendent pas se poursuivent.

    La vérification des images selon l'affichage ne se fait que pour un
    panneau sans parent et jamais affiché, comme dans un test : la fonction
    le place un moment dans une fenêtre d'onglets, puis le rend sans parent.

    La fonction exige une `QApplication` existante, celle qu'a déjà exigée
    la construction du panneau. Elle fait tourner la boucle d'événements le
    temps que le moteur livre son premier instantané, cinq secondes au plus.
    Les événements de l'utilisateur, clavier et souris, restent en file
    pendant ce temps : ils sont traités après la vérification.
    Elle ne démarre jamais le moteur. Elle laisse le panneau comme elle l'a
    trouvé : ses réglages suivent l'état de marche courant, et ses
    paramètres et ses options d'affichage de départ sont rétablis.

    Le coût d'affichage ne fait pas partie du contrat : `checkPanelCost`
    le vérifie à part, sans changer ce verdict.

    Args:
        panel: le panneau à vérifier.
        changes: des paramètres partiels, aux noms des champs et en unités
            du modèle, dont chaque valeur diffère de la valeur courante ;
            ``None`` si la simulation n'a pas de paramètres.
        viewChanges: des options d'affichage partielles, aux clés de
            `QSimulationPanel.exportView`, dont chaque valeur diffère de la
            valeur courante ; ``None`` si le panneau n'en a pas.

    Returns:
        Les problèmes trouvés, une phrase chacun ; une liste vide si aucun.
    """
    problems: list[str] = []
    problems.extend(_identityProblems(panel))
    problems.extend(_filePrefixProblems(panel))
    problems.extend(_simulationProblems(panel))
    problems.extend(_viewProblems(panel))
    problems.extend(_toolTipProblems(panel))
    engine = panel.engine()
    startingParameters = engine.parameters()
    problems.extend(_startupProblems(panel))
    nudges = _nudgedSettings(panel)
    problems.extend(_nudgeProblems(panel, nudges))
    resetting = [nudge.widget for nudge in nudges if nudge.resets()]
    live = [nudge.widget for nudge in nudges if nudge.appliesLive()]
    problems.extend(_settingsProblems(panel, resetting, live))
    problems.extend(_stateTableProblems(panel))
    problems.extend(_plotTableProblems(panel))
    problems.extend(_imageProblems(panel))
    problems.extend(_parameterProblems(panel, changes, nudges))
    # Leaves the panel with its starting parameters, whatever a setting or a change did.
    if startingParameters is not None and engine.parameters() != startingParameters:
        _call(problems, "setParameters(starting parameters)", engine.setParameters, startingParameters)
    problems.extend(_displayOptionProblems(panel, viewChanges))
    # A fault seen at two moments, at startup and during a change, is reported once.
    return list(dict.fromkeys(problems))


def checkPanelCost(panel: QSimulationPanel[Any]) -> list[str]:
    """Compte, pendant une marche courte du moteur, les causes connues du coût d'affichage d'un panneau.

    Un panneau peut suivre le contrat de `QSimulationPanel` et coûter cher
    au fil de l'interface. Les causes connues tiennent à ses cadences,
    décrites dans la rubrique « Les cadences » de `QSimulationPanel`. La
    fonction les compte et rend une phrase par cause trouvée, en anglais,
    avec son remède. Ce sont des avertissements : un panneau qui en reçoit
    reste valide pour `checkPanel`. On l'appelle dans les tests du
    panneau. Le plus simple passe par
    `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase.warnAboutCost`,
    qui émet chaque phrase sans faire échouer le test : ::

        panel = self.track(QMyPanel())
        self.warnAboutCost(panel)

    Les causes cherchées :

    .. list-table::
       :header-rows: 1

       * - Cause
         - Ce qui est compté
         - Signalée quand
       * - une étiquette, `QLabel` ou `QMeasureLabel`, dont le texte change
           à chaque instantané
         - les instantanés après lesquels son texte a changé, contre les
           instantanés livrés
         - plus de la moitié des instantanés, et plus de 12 changements
           par seconde
       * - une demande de mise en page qui sort du panneau
         - les événements `QEvent.Type.LayoutRequest` reçus par le parent
           du panneau pendant la marche
         - plus de deux
       * - un minuteur qui tourne dans un onglet caché
         - les `QTimer` du panneau encore actifs une fois le panneau caché
         - dès un

    Une étiquette lue sur un minuteur à 10 Hz change au plus dix fois par
    seconde. Elle n'atteint jamais le second seuil, même quand une machine
    chargée ralentit les livraisons et rapproche les deux comptes. Une
    étiquette changée à chaque instantané d'un moteur qui en livre moins de
    12 par seconde suit déjà la cadence d'un minuteur : elle n'est pas
    signalée.

    Un `QLabel` ordinaire prend la taille de son texte. Chaque texte neuf
    demande une mise en page, qui remonte de parent en parent et sort du
    panneau. Un `QMeasureLabel` a une taille fixe : sa demande ne sort pas.
    Une demande isolée, celle d'un texte qui change une fois, n'est pas
    signalée ; celles d'un `QLabel` lu à 4 Hz le sont. La phrase nomme les
    étiquettes de taille variable dont le texte a changé.

    Les minuteurs vérifiés sont ceux du panneau : ses enfants directs,
    comme ``QTimer(self)``, et ceux que gardent ses attributs. Ceux d'un
    widget d'une bibliothèque, comme un graphique, ne comptent pas.

    .. rubric:: La marche

    La fonction place le panneau dans une fenêtre d'onglets qui ne
    s'affiche pas à l'écran (`Qt.WidgetAttribute.WA_DontShowOnScreen`), le
    montre, démarre le moteur et fait tourner la boucle d'événements
    pendant une seconde. Elle réinitialise ensuite le moteur, qui s'arrête,
    puis passe à l'autre onglet, ce qui cache le panneau, comme Simulab
    quand on change d'onglet. Elle laisse le panneau sans parent et caché,
    le moteur arrêté et la simulation dans son état initial.

    Les comptes ne dépendent que de ce que fait le panneau. La fonction ne
    chronomètre rien : seule la durée de la marche sert, pour compter les
    changements par seconde. Hors de l'écran, une durée ne dirait rien du
    coût réel. Elle ne voit pas non plus ce qui coûte sans se compter,
    comme un dessin lent de la vue ou un graphique trop chargé. Ses
    phrases sont des indices, jamais une mesure.

    La vérification demande un panneau sans parent et caché, dont le moteur
    est arrêté, comme dans un test, après `checkPanel` ou non. Sinon, la
    fonction rend une seule phrase qui le dit. Elle exige une
    `QApplication` existante. Les événements de l'utilisateur, clavier et
    souris, restent en file pendant la marche.

    Args:
        panel: le panneau à vérifier.

    Returns:
        Les avertissements, une phrase chacun ; une liste vide si aucun.
    """
    engine = panel.engine()
    if panel.parentWidget() is not None or panel.isVisible():
        return ["cost not checked: the panel must be without parent and hidden, as built in a test"]
    if engine.isShutDown():
        return ["cost not checked: the engine is shut down"]
    if engine.runState() is not QSimulationEngine.RunState.Stopped:
        return [f"cost not checked: the engine must be stopped, its run state is {engine.runState().name}"]
    tabs = QTabWidget()
    tabs.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    tabs.addTab(QWidget(), "other")
    tabs.addTab(panel, "panel")
    tabs.setCurrentIndex(1)
    tabs.resize(_HostSize)
    tabs.show()
    try:
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        warnings = _runWarnings(panel)
        engine.reset()
        _waitUntil(lambda: engine.runState() is QSimulationEngine.RunState.Stopped, _SnapshotTimeoutS)
        tabs.setCurrentIndex(0)
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        return warnings + _hiddenTimerWarnings(panel)
    finally:
        tabs.removeTab(1)
        panel.setParent(None)
        tabs.deleteLater()


_SnapshotTimeoutS: Final[float] = 5.0
"""The longest wait for the first snapshot of the engine, in seconds."""

_HostSize: Final[QSize] = QSize(1000, 700)
"""The size of the window of tabs that holds the panel while its images or its cost are checked."""

_CostRunMs: Final[int] = 1000
"""The length of the run of `checkPanelCost`, in milliseconds."""

_LabelSnapshotShare: Final[float] = 0.5
"""The share of the snapshots after which a label must change its text to be reported."""

_LabelRateLimitHz: Final[float] = 12.0
"""The rate of text changes a label must exceed to be reported, in changes per second; a timer at 10 Hz stays under."""

_LayoutRequestLimit: Final[int] = 2
"""The layout requests the parent of the panel may receive during the run without a warning."""

_Cadences: Final[str] = "see « Les cadences » in the documentation of QSimulationPanel"
"""Where a warning of `checkPanelCost` sends the reader."""

_ForbiddenFileNameCharacters: Final[str] = '/\\:*?"<>|'
"""The characters that Windows, macOS or Linux refuse in a file name."""

_CamelCase: Final[re.Pattern[str]] = re.compile(r"[a-z][A-Za-z0-9]*")
"""A key of the display options: camelCase, like the fields of the parameters."""

_SentBack: Final[str] = ("showParameters() sent a change back to the engine: block the signals of the widgets while it "
                         "shows the parameters")
"""The problem of a `QSimulationPanel.showParameters` whose widgets call the engine."""

_WriteToolTip: Final[str] = "write it with panelToolTip() (edustem.pyside6.simulab.widgets.panel_tool_tip)"
"""The remedy of a tool tip that `checkPanel` refuses."""



class _Failed:
    """The result of a call that raised: the problem is already reported."""


_Failure: Final[_Failed] = _Failed()


def _call(problems: list[str], description: str, function: Callable[..., Any], *args: Any) -> Any:
    """Le résultat de ``function(*args)``, ou `_Failure` après avoir rapporté l'exception levée."""
    try:
        return function(*args)
    except Exception as error:
        problems.append(f"{description} raised {type(error).__name__}: {error}")
        return _Failure


def _identityProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des quatre textes d'identité."""
    problems: list[str] = []
    texts: list[tuple[str, Callable[[], str], bool]] = [
        ("shortTitle()", panel.shortTitle, True),
        ("longTitle()", panel.longTitle, True),
        ("summary()", panel.summary, True),
        ("description()", panel.description, False),
    ]
    for description, method, singleLine in texts:
        text = _call(problems, description, method)
        if text is _Failure:
            continue
        if not isinstance(text, str):
            problems.append(f"{description} must return a str, got {type(text).__name__}")
        elif not text.strip():
            problems.append(f"{description} must not be empty")
        elif singleLine and ("\n" in text or "\r" in text):
            problems.append(f"{description} must fit on one line, without line breaks: got {text!r}")
    return problems


def _filePrefixProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes du préfixe du nom des fichiers exportés."""
    problems: list[str] = []
    prefix = _call(problems, "exportedFilePrefix()", panel.exportedFilePrefix)
    if prefix is _Failure:
        return problems
    if not isinstance(prefix, str):
        problems.append(f"exportedFilePrefix() must return a str, got {type(prefix).__name__}")
    elif not prefix:
        problems.append("exportedFilePrefix() must not be empty")
    elif (unsafe := _unsafeCharacters(prefix)):
        problems.append(f"exportedFilePrefix() returned {prefix!r}, with characters not allowed in a file name: "
                        f"{unsafe}")
    return problems


def _simulationProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la simulation de départ, rapportés par `checkSimulation`."""
    problems: list[str] = []
    found = _call(problems, "checkSimulation()", panel.checkSimulation)
    if found is not _Failure:
        problems.extend(f"simulation: {problem}" for problem in found)
    return problems


def _viewProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la vue de la simulation."""
    problems: list[str] = []
    view = _call(problems, "view()", panel.view)
    if view is not _Failure and view is not None and not isinstance(view, QSimulationView):
        problems.append(f"view() must return None or a QSimulationView, got {type(view).__name__}")
    return problems


def _settingsProblems(panel: QSimulationPanel[Any], resetting: list[QWidget], live: list[QWidget]) -> list[str]:
    """Problèmes de `QSimulationPanel.updateSettings`, appelée avec chaque état de marche : exceptions et grisage."""
    problems: list[str] = []
    RunState = QSimulationEngine.RunState
    # Whether each kind of setting must be enabled in each run state: (resetting, live).
    expected = {RunState.Stopped: (True, True), RunState.Running: (False, True), RunState.Error: (False, False)}
    for runState in RunState:
        description = f"updateSettings(RunState.{runState.name})"
        if _call(problems, description, panel.updateSettings, runState) is _Failure:
            continue
        resettingEnabled, liveEnabled = expected[runState]
        for widgets, enabled, kind in ((resetting, resettingEnabled, "resets the simulation"),
                                       (live, liveEnabled, "applies live")):
            for widget in widgets:
                if widget.isEnabled() != enabled:
                    state = "enabled" if widget.isEnabled() else "greyed"
                    wanted = "enable" if enabled else "grey"
                    problems.append(f"{description} left {_widgetName(widget, panel)} {state}, but it {kind}: "
                                    f"{wanted} it in this run state")
    # Back to the settings of the current run state. It is one of the three
    # states above: an exception here is already reported.
    _call([], "updateSettings()", panel.updateSettings, panel.engine().runState())
    return problems


def _nudgePreparation(widget: QWidget) -> tuple[Callable[[], None], Callable[[], None]] | None:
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


def _widgetName(widget: QWidget, panel: QWidget) -> str:
    """Le nom d'un réglage dans un message, et sa classe.

    Son nom d'objet, sinon son nom accessible, sinon le texte de son étiquette (le `QLabel` dont il
    est le compagnon, comme dans une ligne de `QFormLayout`), sinon son propre texte.
    """
    name = _givenName(widget, panel)
    if not name and isinstance(widget, QAbstractButton):
        name = widget.text().replace("&", "")
    kind = type(widget).__name__
    return f"{name!r} ({kind})" if name else f"a {kind} without name"


def _givenName(widget: QWidget, panel: QWidget) -> str:
    """Le nom d'objet de *widget*, sinon son nom accessible, sinon le texte du `QLabel` dont il est le compagnon."""
    name = widget.objectName() or widget.accessibleName()
    if not name:
        labels = [label.text() for label in panel.findChildren(QLabel) if label.buddy() is widget]
        name = labels[0].replace("&", "").rstrip(" :") if labels else ""
    return name


def _stateTableProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de la table de l'état, calculée sur le dernier instantané du moteur."""
    engine = panel.engine()
    if engine.isShutDown() and engine.lastSnapshot() is None:
        return ["no snapshot arrived: the engine is shut down, exportStateTable() could not be checked"]
    if not _waitUntil(lambda: engine.lastSnapshot() is not None, _SnapshotTimeoutS):
        return [f"no snapshot arrived within {_SnapshotTimeoutS:g} s: exportStateTable() could not be checked"]
    snapshot = engine.lastSnapshot()
    assert snapshot is not None
    problems: list[str] = []
    table = _call(problems, "exportStateTable(state)", panel.exportStateTable, snapshot.state)
    if table is _Failure or table is None:
        return problems
    if not isinstance(table, dict):
        return [f"exportStateTable() must return None or a dict, got {type(table).__name__}"]
    if not table:
        return ["exportStateTable() returned an empty dict: return None when the panel exports no state"]
    return problems + _tableProblems("exportStateTable()", table)


def _plotTableProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des tables des graphiques : une table par graphique."""
    problems: list[str] = []
    tables = _call(problems, "exportPlotTables()", panel.exportPlotTables)
    if tables is _Failure or tables is None:
        return problems
    if not isinstance(tables, dict):
        return [f"exportPlotTables() must return None or a dict, got {type(tables).__name__}"]
    if not tables:
        return ["exportPlotTables() returned an empty dict: return None when the panel has no plot"]
    for key, table in tables.items():
        if not isinstance(key, str) or not key:
            problems.append(f"exportPlotTables() keys must be non-empty str, got {key!r}")
            continue
        if (unsafe := _unsafeCharacters(key)):
            problems.append(f"exportPlotTables() key {key!r} has characters not allowed in a file name: {unsafe}")
        if not isinstance(table, dict):
            problems.append(f"exportPlotTables() plot {key!r} must be a table, a dict of fields, "
                            f"got {type(table).__name__}")
        elif not table:
            problems.append(f"exportPlotTables() plot {key!r} has no field")
        else:
            problems.extend(_tableProblems(f"exportPlotTables() plot {key!r}:", table))
    return problems


def _tableProblems(where: str, table: dict[Any, Any]) -> list[str]:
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


def _imageProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des images exportées."""
    problems: list[str] = []
    images = _call(problems, "exportImages()", panel.exportImages)
    if images is _Failure or images is None:
        return problems
    if not isinstance(images, dict):
        return [f"exportImages() must return None or a dict, got {type(images).__name__}"]
    if not images:
        return ["exportImages() returned an empty dict: return None when the panel exports no image"]
    for key, image in images.items():
        if not isinstance(key, str) or not key:
            problems.append(f"exportImages() keys must be non-empty str, got {key!r}")
            continue
        if (unsafe := _unsafeCharacters(key)):
            problems.append(f"exportImages() key {key!r} has characters not allowed in a file name: {unsafe}")
        if not isinstance(image, QImage):
            problems.append(f"exportImages() value {key!r} must be a QImage, got {type(image).__name__}")
        elif image.isNull():
            problems.append(f"exportImages() image {key!r} is null: draw or grab a non-empty image")
    if not problems:
        problems.extend(_displayProblems(panel, images))
    return problems


def _displayProblems(panel: QSimulationPanel[Any], images: dict[str, QImage]) -> list[str]:
    """Problèmes des images qui dépendent de l'affichage : onglet jamais visité, puis visité."""
    if panel.parentWidget() is not None or panel.isVisible():
        return []
    tabs = QTabWidget()
    tabs.addTab(QWidget(), "first")
    tabs.addTab(panel, "panel")
    tabs.resize(_HostSize)
    tabs.show()
    try:
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        problems: list[str] = []
        hidden = _call(problems, "exportImages() in a tab never visited", panel.exportImages)
        tabs.setCurrentIndex(1)
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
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


class _EngineCalls:
    """Les appels qu'un panneau fait à son moteur pendant un bloc ``with`` : paramètres et modifications.

    Un attribut d'instance cache la méthode du moteur, pour les appels du panneau seulement, jusqu'à la fin
    du bloc. `QSimulationEngine.changeParameters` appelle `QSimulationEngine.setParameters` : un changement
    par un réglage se note donc ``changeParameters`` puis ``setParameters``.
    """

    def __init__(self, engine: QSimulationEngine[Any]) -> None:
        self.engine: QSimulationEngine[Any] = engine
        self.names: list[str] = []
        self.resetFlags: list[bool] = []
        self.refusals: list[str] = []

    def __enter__(self) -> _EngineCalls:
        engine = self.engine
        modify, changeParameters, setParameters = engine.modify, engine.changeParameters, engine.setParameters

        def recordingModify(modification: Any, *, reset: bool = False) -> None:
            self.names.append("modify")
            self.resetFlags.append(reset)
            modify(modification, reset=reset)

        def recordingChangeParameters(**changes: object) -> None:
            self.names.append("changeParameters")
            try:
                changeParameters(**changes)
            except ValueError as error:
                self.refusals.append(str(error))
                raise

        def recordingSetParameters(parameters: Any) -> None:
            self.names.append("setParameters")
            setParameters(parameters)

        engine.modify = recordingModify  # type: ignore[method-assign]
        engine.changeParameters = recordingChangeParameters  # type: ignore[method-assign]
        engine.setParameters = recordingSetParameters  # type: ignore[method-assign]
        return self

    def __exit__(self, *exception: object) -> None:
        del self.engine.modify
        del self.engine.changeParameters
        del self.engine.setParameters


@dataclass
class _Nudge:
    """Ce que le cran d'un réglage a envoyé au moteur."""

    widget: QWidget
    old: Any
    new: Any
    resetFlags: list[bool]
    emitted: bool
    refusals: list[str]

    def changedFields(self) -> list[str]:
        """Les champs des paramètres que le cran a changés."""
        if self.old is None or self.new is None or self.old == self.new:
            return []
        return [field.name for field in dataclasses.fields(self.old)
                if getattr(self.old, field.name) != getattr(self.new, field.name)]

    def changesParameters(self) -> bool:
        """Vrai si le cran a changé les paramètres du moteur."""
        return self.old != self.new

    def resets(self) -> bool:
        """Vrai si le cran réinitialise : un champ ``reset`` changé, ou une modification qui réinitialise."""
        changedReset = self.changesParameters() and needsReset(self.old, self.new)
        return not self.refusals and (any(self.resetFlags) or changedReset)

    def appliesLive(self) -> bool:
        """Vrai si le cran s'applique en direct : des champs en direct seuls, ou une modification sans réinitialiser."""
        return not self.refusals and not self.resets() and (bool(self.resetFlags) or self.changesParameters())


def _settingWidgets(panel: QSimulationPanel[Any]) -> list[QWidget]:
    """Les réglages du panneau : ses widgets de saisie visibles."""
    return [widget for widget in panel.findChildren(QWidget)
            if widget.isVisibleTo(panel) and _nudgePreparation(widget) is not None]


def _widgetValue(widget: QWidget) -> object:
    """La valeur que montre un réglage : le nombre d'une boîte ou d'un curseur, l'élément d'une liste, la case."""
    if isinstance(widget, (QSpinBox, QDoubleSpinBox, QAbstractSlider)):
        return widget.value()
    if isinstance(widget, QComboBox):
        return widget.currentIndex()
    if isinstance(widget, QAbstractButton):
        return widget.isChecked()
    return None


def _startupProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes de l'état de départ : les réglages montrent déjà les paramètres, et les montrer n'envoie rien."""
    problems: list[str] = []
    engine = panel.engine()
    settings = _settingWidgets(panel)
    before = {widget: _widgetValue(widget) for widget in settings}
    with _EngineCalls(engine) as calls:
        _call(problems, "showParameters(engine().parameters())", panel.showParameters, engine.parameters())
    if calls.names:
        problems.append(_SentBack)
    for widget in settings:
        after = _widgetValue(widget)
        if after != before[widget]:
            problems.append(f"setting {_widgetName(widget, panel)} showed {before[widget]!r} instead of {after!r} at "
                            f"startup: end the constructor with self.showParameters(self.engine().parameters())")
    return problems


def _nudgedSettings(panel: QSimulationPanel[Any]) -> list[_Nudge]:
    """Chaque réglage, changé d'un cran puis remis : ce que le moteur a reçu, et le signal émis."""
    engine = panel.engine()
    nudges: list[_Nudge] = []
    for widget in _settingWidgets(panel):
        preparation = _nudgePreparation(widget)
        assert preparation is not None
        nudge, undo = preparation
        emissions: list[tuple[str, str]] = []

        def recordEmission(label: str, value: str) -> None:
            emissions.append((label, value))

        old = engine.parameters()
        panel.parameterChanged.connect(recordEmission)
        try:
            with _EngineCalls(engine) as calls:
                try:
                    nudge()
                except Exception:
                    # A setting that raises: the refusal, if any, is noted; other checks report the rest.
                    pass
                new = engine.parameters()
        finally:
            panel.parameterChanged.disconnect(recordEmission)
        try:
            undo()
        except Exception:
            pass
        if engine.parameters() != old:
            # The undo did not bring the parameters back, a refused value for instance: the check does.
            engine.setParameters(old)
        nudges.append(_Nudge(widget, old, new, list(calls.resetFlags), bool(emissions), list(calls.refusals)))
    return nudges


def _nudgeProblems(panel: QSimulationPanel[Any], nudges: list[_Nudge]) -> list[str]:
    """Problèmes des crans : une valeur refusée, un changement sans `QSimulationPanel.parameterChanged`."""
    problems: list[str] = []
    for nudge in nudges:
        name = _widgetName(nudge.widget, panel)
        if nudge.refusals:
            problems.append(f"setting {name} sends a value the parameters refuse ({nudge.refusals[0]}): bound the "
                            f"widget to the domain of the field, or catch ValueError and call showParameters()")
        elif nudge.changesParameters() and not nudge.emitted:
            problems.append(f"setting {name} changes the parameters without emitting parameterChanged: emit it "
                            f"after engine().changeParameters()")
    return problems


def _parameterProblems(panel: QSimulationPanel[Any], changes: dict[str, object] | None,
                       nudges: list[_Nudge]) -> list[str]:
    """Problèmes des paramètres : *changes* appliqués et lus, sans retour au moteur, et montrés par les réglages."""
    engine = panel.engine()
    starting = engine.parameters()
    if starting is None:
        return [] if changes is None else ["changes were given, but the simulation declares no parameters"]
    if changes is None:
        return ["changes are missing: pass changes={...}, with values that differ from exportParameters()"]
    if not isinstance(changes, dict) or not changes:
        return [f"changes must be a non-empty dict of parameters, got {changes!r}"]
    original = parametersToDict(starting)
    if (unknown := [key for key in changes if key not in original]):
        return [f"changes has keys that are not parameters: {unknown!r}"]
    try:
        expected = parametersToDict(parametersFromDict(starting, changes))
    except ValueError as error:
        return [f"importParameters(changes) raised ValueError: {error}"]
    if (unchanged := [key for key in changes if expected[key] == original[key]]):
        return [f"changes must differ from the current parameters, but {unchanged!r} keep their values"]

    problems: list[str] = []
    shown = {nudge.widget: _widgetValue(nudge.widget) for nudge in nudges}
    with _EngineCalls(engine) as calls:
        applied = _call(problems, "importParameters(changes)", panel.importParameters, copy.deepcopy(changes))
    if applied is _Failure:
        return problems
    if calls.names != ["setParameters"]:
        problems.append(_SentBack)
    after = _call(problems, "exportParameters()", panel.exportParameters)
    if after is _Failure:
        return problems
    for key in changes:
        if after.get(key) != expected[key]:
            problems.append(f"after importParameters(changes), exportParameters()[{key!r}] is {after.get(key)!r}, "
                            f"expected {expected[key]!r}")
    for key in changes:
        senders = [nudge.widget for nudge in nudges if key in nudge.changedFields()]
        if senders and all(_widgetValue(widget) == shown[widget] for widget in senders):
            names = ", ".join(_widgetName(widget, panel) for widget in senders)
            problems.append(f"after the parameter {key!r} changed, no setting that sends it shows another value "
                            f"({names}): showParameters() must show every parameter in its widget")
    return problems


def _displayOptionProblems(panel: QSimulationPanel[Any], viewChanges: dict[str, object] | None) -> list[str]:
    """Problèmes des options d'affichage : JSON, aller-retour, *viewChanges*, et aucun appel au moteur."""
    problems: list[str] = []
    original = _call(problems, "exportView()", panel.exportView)
    if original is _Failure:
        return problems
    if original is None:
        return [] if viewChanges is None else ["viewChanges were given, but exportView() returns None"]
    if not isinstance(original, dict):
        return [f"exportView() must return None or a dict, got {type(original).__name__}"]
    if (badKeys := [key for key in original if not (isinstance(key, str) and _CamelCase.fullmatch(key))]):
        return [f"exportView() keys must be str in camelCase, got {badKeys!r}"]
    try:
        roundTrip = json.loads(json.dumps(original, allow_nan=False))
    except (TypeError, ValueError) as error:
        problems.append(f"exportView() must survive a JSON round trip unchanged: {original!r} came back as "
                        f"{type(error).__name__}: {error}")
    else:
        if roundTrip != original:
            problems.append(f"exportView() must survive a JSON round trip unchanged: {original!r} came back as "
                            f"{roundTrip!r}")
    engine = panel.engine()
    with _EngineCalls(engine) as calls:
        if _call(problems, "importView(exportView())", panel.importView, copy.deepcopy(original)) is not _Failure:
            after = _call(problems, "exportView()", panel.exportView)
            if after is not _Failure and after != original:
                problems.append(f"importView(exportView()) changed the display options: {original!r} became "
                                f"{after!r}")
        if viewChanges is None:
            problems.append("viewChanges are missing: pass viewChanges={...}, with values that differ from "
                            "exportView()")
        elif _call(problems, "importView(viewChanges)", panel.importView, copy.deepcopy(viewChanges)) is not _Failure:
            after = _call(problems, "exportView()", panel.exportView)
            if after is not _Failure and isinstance(after, dict):
                for key, value in viewChanges.items():
                    if after.get(key) != value:
                        problems.append(f"after importView(viewChanges), exportView()[{key!r}] is "
                                        f"{after.get(key)!r}, expected {value!r}")
        # Leaves the panel with its starting display options.
        _call(problems, "importView(starting display options)", panel.importView, copy.deepcopy(original))
    if calls.names:
        problems.append("importView() called the engine: display options never change the simulation")
    return problems


def _runWarnings(panel: QSimulationPanel[Any]) -> list[str]:
    """Avertissements d'une marche courte du panneau affiché : étiquettes changées à chaque instantané, mises en page.

    Le moteur démarre et la boucle d'événements tourne `_CostRunMs` millisecondes. Après chaque
    instantané, une fois les slots du panneau passés, le texte de chaque étiquette visible est comparé
    à celui de l'instantané précédent. Le parent du panneau compte les demandes de mise en page qu'il
    reçoit.
    """
    engine = panel.engine()
    host = panel.parentWidget()
    assert host is not None
    labels = [label for label in panel.findChildren(QLabel) if label.isVisibleTo(panel)]
    shown = {label: label.text() for label in labels}
    changes = dict.fromkeys(labels, 0)
    snapshots = 0

    def sampleLabels(_snapshot: object) -> None:
        nonlocal snapshots
        snapshots += 1
        for label in labels:
            text = label.text()
            if text != shown[label]:
                shown[label] = text
                changes[label] += 1

    class QLayoutRequestCounter(QObject):
        """Compte les demandes de mise en page que reçoit l'objet observé."""

        def __init__(self) -> None:
            super().__init__()
            self.count = 0

        @override
        def eventFilter(self, watched: QObject, event: QEvent) -> bool:
            if event.type() == QEvent.Type.LayoutRequest:
                self.count += 1
            return False

    counter = QLayoutRequestCounter()
    loop = QEventLoop()
    # Connected after the panel's own slots, the sampling sees the texts they leave.
    engine.snapshotReady.connect(sampleLabels)
    host.installEventFilter(counter)
    started = time.monotonic()
    try:
        engine.start()
        # A local loop, rather than a poller: the GUI thread sleeps in Qt between events (R-13).
        QTimer.singleShot(_CostRunMs, loop.quit)
        loop.exec(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
    finally:
        elapsed = time.monotonic() - started
        host.removeEventFilter(counter)
        engine.snapshotReady.disconnect(sampleLabels)

    warnings: list[str] = []
    for label, count in changes.items():
        # A rate counted over a run gets one change more than its length allows, the one at its very start.
        if count > _LabelSnapshotShare * snapshots and count > _LabelRateLimitHz * elapsed + 1:
            warnings.append(f"label {_labelName(label, panel)} changed its text at {count} of {snapshots} "
                            f"snapshots: read it from engine().lastSnapshot() on a timer at 4-10 Hz, started in "
                            f"showEvent() and stopped in hideEvent() ({_Cadences})")
    if counter.count > _LayoutRequestLimit:
        growing = [_labelName(label, panel) for label, count in changes.items()
                   if count and label.minimumSize() != label.maximumSize()]
        if growing:
            cause = (f"the size of {', '.join(growing)} follows the text; show each measure in a QMeasureLabel, "
                     f"whose size is fixed")
        else:
            cause = ("a widget changes its size hint as the simulation runs; give it a fixed size, and show a "
                     "measure in a QMeasureLabel")
        warnings.append(f"the panel sent {counter.count} layout requests to its parent during a run of {snapshots} "
                        f"snapshots, each one a new layout of the window: {cause} ({_Cadences})")
    return warnings


def _hiddenTimerWarnings(panel: QSimulationPanel[Any]) -> list[str]:
    """Avertissements des minuteurs du panneau caché encore actifs : enfants directs et attributs du panneau."""
    timers: dict[QTimer, str] = {}
    for attribute, value in vars(panel).items():
        if isinstance(value, QTimer):
            # A private attribute is stored as _Class__name: its name in the code is the part after __.
            timers.setdefault(value, attribute.rpartition("__")[2] or attribute)
    for timer in panel.findChildren(QTimer, options=Qt.FindChildOption.FindDirectChildrenOnly):
        timers.setdefault(timer, "")
    warnings: list[str] = []
    for timer, attribute in timers.items():
        try:
            if not timer.isActive():
                continue
            name = timer.objectName() or attribute
            interval = timer.interval()
        except RuntimeError:  # deleted on the C++ side: it no longer runs
            continue
        timerName = f"timer {name!r}" if name else "a timer without name"
        warnings.append(f"{timerName} ({interval} ms) still runs while the panel is hidden: start it in "
                        f"showEvent() and stop it in hideEvent() ({_Cadences})")
    return warnings


def _labelName(label: QLabel, panel: QWidget) -> str:
    """Le nom d'une étiquette dans un message, et sa classe ; son texte si elle n'a pas de nom."""
    name = _givenName(label, panel)
    kind = type(label).__name__
    return f"{name!r} ({kind})" if name else f"{label.text()!r} ({kind} without name)"


def _toolTipProblems(panel: QSimulationPanel[Any]) -> list[str]:
    """Problèmes des infobulles (C10) : un texte brut, un widget de valeur dont l'infobulle ne dit pas ses bornes.

    Le panneau compte, tous ses widgets aussi, cachés compris, et les éléments de ses listes. Une seule phrase
    par widget : une infobulle en texte brut ne fait pas vérifier ses bornes, le remède est le même.
    """
    problems: list[str] = []
    composites = panel.findChildren(QAbstractSliderSpinBox)
    for widget in [panel, *panel.findChildren(QWidget)]:
        if any(composite is not widget and composite.isAncestorOf(widget) for composite in composites):
            # A slider doubled by a box is one widget of value: its own tool tip shows over its inner widgets.
            continue
        if widget is panel:
            name = "the panel"
        else:
            name = _labelName(widget, panel) if isinstance(widget, QLabel) else _widgetName(widget, panel)
        toolTip = widget.toolTip()
        if toolTip and not Qt.mightBeRichText(toolTip):
            problems.append(f"the tool tip of {name} is plain text, which Qt never wraps: {_WriteToolTip}")
        elif (bounds := toolTipBounds(widget)) is not None and not _isReadOnly(widget):
            shown = [_plainText(item) for item in bounds]
            if not all(_containsBound(toolTip, bound) for bound in shown):
                problems.append(f"the tool tip of {name} does not give its bounds ({', '.join(shown)}), as read "
                                f"from the widget: {_WriteToolTip}, with the widget, once its range is set")
        if isinstance(widget, QComboBox):
            for index in range(widget.count()):
                itemToolTip = widget.itemData(index, Qt.ItemDataRole.ToolTipRole)
                if isinstance(itemToolTip, str) and itemToolTip and not Qt.mightBeRichText(itemToolTip):
                    problems.append(f"the tool tip of the item {widget.itemText(index)!r} of {name} is plain text, "
                                    f"which Qt never wraps: {_WriteToolTip}")
    return problems


def _isReadOnly(widget: QWidget) -> bool:
    """Vrai si *widget* est une boîte en lecture seule : un affichage, pas un réglage."""
    return isinstance(widget, QAbstractSpinBox) and widget.isReadOnly()


def _plainText(text: str) -> str:
    """*text*, en HTML, en texte brut : une ligne par bloc, balises retirées, entités lues, espaces réduites.

    Un paragraphe, un saut de ligne ou une cellule commence une ligne ; une autre balise, comme ``<b>``,
    disparaît. Chaque suite d'espaces d'une ligne, insécables comprises, devient une espace.
    """
    lines = re.sub(r"<[^>]*>", "", re.sub(r"(?i)<(?:/?p|br|/?tr|/?td|/?div|/?table|/?li)\b[^>]*>", "\n", text))
    return "\n".join(" ".join(line.split()) for line in html.unescape(lines).split("\n"))


def _containsBound(toolTip: str, bound: str) -> bool:
    """Vrai si *toolTip* contient *bound*, quels que soient ses espaces, et sans chiffre de plus.

    Les espaces de *bound* admettent toute espace, insécable comprise, ou aucune : « Min: 0 », « Min:&nbsp;0 »
    et « Min:0 ». Un chiffre qui suit sur la même ligne, même après une espace ou un séparateur, prolongerait
    le nombre : « Max: 1 » n'est lu ni dans « Max: 12 », ni dans « Max: 1.5 », ni dans « Max: 1 000 ». Une
    unité peut suivre, collée ou non ; un paragraphe suivant peut commencer par un chiffre.
    """
    # A space of the bound is any run of spaces on the same line, or none; a digit after the bound, on its line,
    # would go on with the number.
    pattern = "[ ]?".join(re.escape(word) for word in bound.split())
    return re.search(pattern + r"(?![ ]?\d)(?![.,'’]\d)", _plainText(toolTip)) is not None


def _unsafeCharacters(name: str) -> str:
    """Les caractères de *name* interdits dans un nom de fichier, espaces compris, sans doublon ; vide si aucun."""
    unsafe = dict.fromkeys(character for character in name
                           if character in _ForbiddenFileNameCharacters or character.isspace()
                           or not character.isprintable())
    return " ".join(repr(character) for character in unsafe)


def _waitUntil(condition: Callable[[], bool], timeoutS: float) -> bool:
    """Fait tourner la boucle d'événements jusqu'à ce que *condition* soit vraie, *timeoutS* secondes au plus."""
    deadline = time.monotonic() + timeoutS
    while not condition():
        if time.monotonic() > deadline:
            return condition()
        QCoreApplication.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents, 20)
        time.sleep(0.001)
    return True
