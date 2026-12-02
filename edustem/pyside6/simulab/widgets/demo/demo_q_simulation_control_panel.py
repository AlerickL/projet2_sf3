"""Démo : un `QSimulationControlPanel` qui pilote le moteur d'une simulation de balles.

La fenêtre a deux parties. À gauche, la vue des balles et le panneau, qui
ne vise que le moteur : une colonne à côté de la vue, ou une bande sous
elle, selon l'orientation du panneau. À droite, trois groupes de contrôles,
hors du panneau.

- Simulation : le nombre de balles, un paramètre de la simulation, passe
  par `QSimulationEngine.changeParameters`. Son changement réinitialise la
  simulation. Un coût artificiel par pas et une panne au pas suivant
  passent par `QSimulationEngine.modify`, avec des valeurs capturées. Ils
  ne servent qu'à éprouver le moteur : la démo les ajoute aux balles de
  l'exemple par une sous-classe, `_StressedBouncingBalls`. Ce ne sont pas
  des paramètres.
- Engine : le moteur dans le fil de l'interface plutôt que dans son propre
  fil. Le moteur est alors recréé, avec la même configuration et les mêmes
  paramètres.
- Panel : l'affichage du panneau. Les blocs visibles, un à un
  (`setVisibleBlocks`) ou par niveau de contenu (`setDetail`), les réglages
  visibles (`setVisibleSettings`), la compacité par groupe
  (`setCompactGroups`) ou de tous les groupes d'un coup (`setCompact`),
  l'éditeur de la vitesse (`setSpeedEditor`), l'orientation
  (`setOrientation`) et le style des zones, titres ou cadres
  (`setZoneStyle`). Un clic sur le libellé « Speed » du panneau change
  aussi d'éditeur : la liste de la démo le suit, par `speedEditorChanged`. Un
  niveau règle les blocs et les réglages : la liste des niveaux et les cases
  des blocs et des réglages se suivent, et une combinaison libre affiche
  « Custom ».

Le bouton Reset du panneau porte un menu, ouvert par sa flèche : « Reset »
et « Restore defaults ». Ce dernier rétablit la configuration par défaut
du moteur, le tic de 125 Hz que proposent les balles, et leurs paramètres
de départ, 200 balles, puis réinitialise la simulation. Il est grisé en
marche. Le nombre de balles de la démo suit `parametersChanged`, et une
ligne de la démo répond à `defaultsRestored`.

Le bouton Step porte aussi un menu, ouvert par sa flèche : « Step », un
pas, et « Tick », un tic comme en marche (`QSimulationEngine.tickOnce`).
Au tic de 125 Hz des balles, un tic avance de 8 ms multipliées par la
vitesse. À ×0.01, il avance de 0,08 ms : le pas de 1 ms des balles ne
vient qu'au douzième ou au treizième tic. C'est le ralenti, tel qu'une
image en marche le montrerait. L'infobulle de « Tick » donne ce temps à
la configuration courante.

En bande, le panneau masque lui-même ses éléments les moins importants
quand la largeur manque. Rétrécir la fenêtre le montre. Les informations
sous la charge passent des pages aux colonnes quand la fenêtre s'élargit.

La simulation et la vue des balles viennent de l'exemple des balles
(`edustem.pyside6.simulab.examples.bouncing_balls`).
"""

from __future__ import annotations

import sys
import time
from typing import override

from PySide6.QtCore import QTime, Qt, Slot
from PySide6.QtWidgets import (QApplication, QBoxLayout, QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
                               QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QSpinBox,
                               QVBoxLayout, QWidget)

from ...core import QSimulationEngine
from ...examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from ...examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from .. import QSimulationControlPanel

_InitialBallCount = 200

_Details: tuple[tuple[str, QSimulationControlPanel.Detail], ...] = (
    ("Minimal", QSimulationControlPanel.Detail.Minimal),
    ("Partial", QSimulationControlPanel.Detail.Partial),
    ("Extended", QSimulationControlPanel.Detail.Extended),
)
_Blocks: tuple[tuple[str, QSimulationControlPanel.Block], ...] = (
    ("Simulated time and steps", QSimulationControlPanel.Block.Simulation),
    ("Effective speed", QSimulationControlPanel.Block.EffectiveSpeed),
    ("Load", QSimulationControlPanel.Block.Loads),
    ("Rates", QSimulationControlPanel.Block.Rates),
    ("Configuration", QSimulationControlPanel.Block.Configuration),
    ("Error trace", QSimulationControlPanel.Block.ErrorTrace),
)
_CustomDetail = "Custom"
_Settings: tuple[tuple[str, QSimulationControlPanel.Setting], ...] = (
    ("Speed", QSimulationControlPanel.Setting.Speed),
    ("Tick period", QSimulationControlPanel.Setting.TickPeriod),
    ("Delivery period", QSimulationControlPanel.Setting.DeliveryPeriod),
)
_CompactGroups: tuple[tuple[str, QSimulationControlPanel.CompactGroup], ...] = (
    ("Bars", QSimulationControlPanel.CompactGroup.Bars),
    ("Details", QSimulationControlPanel.CompactGroup.Details),
    ("Buttons", QSimulationControlPanel.CompactGroup.Buttons),
    ("Spacing", QSimulationControlPanel.CompactGroup.Spacing),
)
_SpeedEditors: tuple[tuple[str, QSimulationControlPanel.SpeedEditor, str], ...] = (
    ("Spin box", QSimulationControlPanel.SpeedEditor.SpinBox, "SpeedEditor.SpinBox: a spin box, x0.01 to x1000."),
    ("Slider", QSimulationControlPanel.SpeedEditor.Slider,
     "SpeedEditor.Slider: a logarithmic slider, x0.01 to x1000,\n"
     "21 round steps per decade (1, 1.1, 1.2 ... 8, 9), the value beside it."),
    ("Presets", QSimulationControlPanel.SpeedEditor.Presets, "SpeedEditor.Presets: a list of speeds, x0.1 to x100."),
)
_Orientations: tuple[tuple[str, Qt.Orientation], ...] = (
    ("Vertical: column beside the view", Qt.Orientation.Vertical),
    ("Horizontal: band under the view", Qt.Orientation.Horizontal),
)
_ZoneStyles: tuple[tuple[str, QSimulationControlPanel.ZoneStyle, str], ...] = (
    ("Headings", QSimulationControlPanel.ZoneStyle.Headings,
     "ZoneStyle.Headings: a bold title per zone;\nspace and indent in a column, rules in a band."),
    ("Group boxes", QSimulationControlPanel.ZoneStyle.GroupBoxes,
     "ZoneStyle.GroupBoxes: a titled frame around each zone,\nin a column as in a band."),
)

# Tooltips of the demo controls: the member of the panel's API each one drives, and its effect.
_DetailTips: dict[QSimulationControlPanel.Detail, str] = {
    QSimulationControlPanel.Detail.Minimal: "Detail.Minimal: the simulated time and the steps; the speed.",
    QSimulationControlPanel.Detail.Partial: "Detail.Partial: adds the effective speed and the load; the speed.",
    QSimulationControlPanel.Detail.Extended: "Detail.Extended: every block; the speed, the tick and the delivery.",
}
_BlockTips: dict[QSimulationControlPanel.Block, str] = {
    QSimulationControlPanel.Block.Simulation: "Block.Simulation: the simulated time and the number of steps.",
    QSimulationControlPanel.Block.EffectiveSpeed:
        "Block.EffectiveSpeed: the measured simulated seconds per real second.",
    QSimulationControlPanel.Block.Loads:
        "Block.Loads: the load of the engine thread and of the GUI thread,\n"
        "in one segmented bar: 100 % is one CPU core.",
    QSimulationControlPanel.Block.Rates: "Block.Rates: steps, snapshots and frames per second.",
    QSimulationControlPanel.Block.Configuration:
        "Block.Configuration: flow, thread, time step, screen,\nand the hidden settings, read only.",
    QSimulationControlPanel.Block.ErrorTrace:
        "Block.ErrorTrace: the full trace of an error, under the banner.\nClick \"Fail next step\" to see it.",
}
_SettingTips: dict[QSimulationControlPanel.Setting, str] = {
    QSimulationControlPanel.Setting.Speed: "Setting.Speed: simulated seconds per real second.",
    QSimulationControlPanel.Setting.TickPeriod: "Setting.TickPeriod: the period of the engine tick.",
    QSimulationControlPanel.Setting.DeliveryPeriod:
        "Setting.DeliveryPeriod: the period of the snapshots sent to the view.",
}
_HiddenSettingTip = "Unchecked, the setting shows read only in the configuration block."
_CompactTips: dict[QSimulationControlPanel.CompactGroup, str] = {
    QSimulationControlPanel.CompactGroup.Bars:
        "CompactGroup.Bars: the load bar on one row,\nthe detail in its tooltip.",
    QSimulationControlPanel.CompactGroup.Details:
        "CompactGroup.Details: the rates and the configuration as one short text each,\n"
        "the detail in a tooltip.",
    QSimulationControlPanel.CompactGroup.Buttons: "CompactGroup.Buttons: icons only, the name in the tooltip.",
    QSimulationControlPanel.CompactGroup.Spacing: "CompactGroup.Spacing: tighter margins and spacing.",
}


class QSimulationControlPanelDemo(QWidget):
    """Fenêtre de la démo : la vue et le panneau, puis les contrôles de la simulation, du moteur et du panneau."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.__view: QBouncingBallsView = QBouncingBallsView()

        # -- Simulation parameters ----------------------------------------------
        self.__ballCountSpin: QSpinBox = QSpinBox()
        self.__ballCountSpin.setRange(0, 20_000)
        self.__ballCountSpin.setValue(_InitialBallCount)
        self.__ballCountSpin.setKeyboardTracking(False)
        self.__ballCountSpin.setToolTip("Number of balls, a parameter of the simulation: engine.changeParameters.\n"
                                        "A change resets the simulation. Restore defaults brings back "
                                        f"{_InitialBallCount}.")
        self.__costSpin: QDoubleSpinBox = QDoubleSpinBox()
        self.__costSpin.setRange(0.0, 500.0)
        self.__costSpin.setDecimals(1)
        self.__costSpin.setSuffix(" ms")
        self.__costSpin.setKeyboardTracking(False)
        self.__costSpin.setToolTip("Busy wait added to each step, to load the engine.")
        failButton = QPushButton("Fail next step")
        failButton.setToolTip("The next step raises an exception: the engine stops in error.")

        # -- Engine and panel ---------------------------------------------------
        # The engine starts at the configuration the balls propose: a tick of 125 Hz, the default delivery.
        self.__engine: QSimulationEngine = self.__createEngine(threaded=True)
        self.__panel: QSimulationControlPanel = QSimulationControlPanel(self.__engine)
        self.__panel.setView(self.__view)
        self.__restoredLabel: QLabel = QLabel()
        self.__restoredLabel.setWordWrap(True)
        self.__restoredLabel.setToolTip("Restore defaults, in the menu of the Reset button of the panel (its arrow),\n"
                                        "brings back the default configuration of the engine and the default\n"
                                        "parameters, then resets. The panel then emits defaultsRestored.\n"
                                        "The extra cost and the failure are not parameters: they stay.")
        self.__showRestoredDefaults("Restore defaults: open the menu of Reset, by its arrow.")
        tickLabel = QLabel("Tick: open the menu of Step, by its arrow. At x0.01, a tick advances 0.08 ms: the 1 ms "
                           "step comes at the 12th or 13th tick, slow motion as a frame of the run would show it.")
        tickLabel.setWordWrap(True)
        tickLabel.setToolTip("Tick, in the menu of the Step button of the panel (its arrow), runs one tick at rest:\n"
                             "speed x tick period of simulated time, in whole steps, the rest kept for the next tick\n"
                             "(engine.tickOnce). Step always computes one step.")
        self.__unthreadedCheck: QCheckBox = QCheckBox("Engine in the GUI thread")
        self.__unthreadedCheck.setToolTip("Recreates the engine without its own thread.\n"
                                          "A long step then freezes the interface.")

        # -- Panel display ------------------------------------------------------
        self.__detailCombo: QComboBox = QComboBox()
        for label, detail in _Details:
            self.__detailCombo.addItem(label)
            self.__detailCombo.setItemData(self.__detailCombo.count() - 1, _DetailTips[detail],
                                           Qt.ItemDataRole.ToolTipRole)
        self.__detailCombo.addItem(_CustomDetail)
        self.__detailCombo.setItemData(self.__detailCombo.count() - 1,
                                       "The checked blocks and settings match no level.", Qt.ItemDataRole.ToolTipRole)
        self.__detailCombo.setToolTip("setDetail: a ready-made set of blocks and settings.\n"
                                      "Custom: the blocks and settings checked below match no level.")
        self.__blockChecks: list[QCheckBox] = []
        for label, block in _Blocks:
            check = QCheckBox(label)
            check.setToolTip(_BlockTips[block])
            self.__blockChecks.append(check)
        self.__speedEditorCombo: QComboBox = QComboBox()
        for label, _, tip in _SpeedEditors:
            self.__speedEditorCombo.addItem(label)
            self.__speedEditorCombo.setItemData(self.__speedEditorCombo.count() - 1, tip,
                                                Qt.ItemDataRole.ToolTipRole)
        self.__speedEditorCombo.setToolTip("setSpeedEditor: how the speed is edited.\n"
                                           "A click on the \"Speed\" label of the panel switches it too.")
        self.__showSpeedEditor(self.__panel.speedEditor())
        self.__orientationCombo: QComboBox = QComboBox()
        for label, _ in _Orientations:
            self.__orientationCombo.addItem(label)
        self.__orientationCombo.setToolTip("setOrientation: a column beside the view, or a band under it.\n"
                                           "The demo moves the panel accordingly.")
        self.__orientationCombo.setCurrentIndex(
            [orientation for _, orientation in _Orientations].index(self.__panel.orientation()))
        self.__zoneStyleCombo: QComboBox = QComboBox()
        for label, style, tip in _ZoneStyles:
            self.__zoneStyleCombo.addItem(label)
            self.__zoneStyleCombo.setItemData(self.__zoneStyleCombo.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
            if style is self.__panel.zoneStyle():
                self.__zoneStyleCombo.setCurrentIndex(self.__zoneStyleCombo.count() - 1)
        self.__zoneStyleCombo.setToolTip("setZoneStyle: how the zones of the panel stand apart.")
        self.__settingChecks: list[QCheckBox] = []
        for label, setting in _Settings:
            check = QCheckBox(label)
            check.setToolTip(f"{_SettingTips[setting]}\n{_HiddenSettingTip}")
            self.__settingChecks.append(check)
        self.__compactChecks: list[QCheckBox] = [QCheckBox(label) for label, _ in _CompactGroups]
        self.__allCompactCheck: QCheckBox = QCheckBox("All groups")
        self.__allCompactCheck.setToolTip("setCompact: compacts every group, or none.")
        self.__showBlocks()

        # -- Layout -------------------------------------------------------------
        simulationForm = QFormLayout()
        simulationForm.addRow("Balls", self.__ballCountSpin)
        simulationForm.addRow("Extra cost per step", self.__costSpin)
        simulationForm.addRow(failButton)
        simulationBox = QGroupBox("Simulation")
        simulationBox.setLayout(simulationForm)

        engineLayout = QVBoxLayout()
        engineLayout.addWidget(self.__unthreadedCheck)
        engineLayout.addWidget(self.__restoredLabel)
        engineLayout.addWidget(tickLabel)
        engineBox = QGroupBox("Engine")
        engineBox.setLayout(engineLayout)

        blocksLayout = _checkGrid(self.__blockChecks)
        settingsLayout = _checkGrid(self.__settingChecks)
        compactLayout = _checkGrid([*self.__compactChecks, self.__allCompactCheck])
        bandNote = QLabel("In a band, the panel hides its least important elements "
                          "when the width runs short: narrow the window to see it.")
        bandNote.setWordWrap(True)
        panelForm = QFormLayout()
        panelForm.addRow("Detail", self.__detailCombo)
        panelForm.addRow("Blocks", blocksLayout)
        panelForm.addRow("Settings", settingsLayout)
        panelForm.addRow("Compact", compactLayout)
        panelForm.addRow("Speed editor", self.__speedEditorCombo)
        panelForm.addRow("Orientation", self.__orientationCombo)
        panelForm.addRow("Zone style", self.__zoneStyleCombo)
        panelForm.addRow(bandNote)
        panelBox = QGroupBox("Panel")
        panelBox.setLayout(panelForm)

        controls = QWidget()
        controls.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        controlsLayout = QVBoxLayout(controls)
        controlsLayout.setContentsMargins(0, 0, 0, 0)
        controlsLayout.addWidget(simulationBox)
        controlsLayout.addWidget(engineBox)
        controlsLayout.addWidget(panelBox)
        controlsLayout.addStretch(1)
        bandNote.setFixedWidth(panelBox.sizeHint().width())
        self.__restoredLabel.setFixedWidth(panelBox.sizeHint().width())
        tickLabel.setFixedWidth(panelBox.sizeHint().width())

        # The view is the first item: right to left puts the panel beside it, top to bottom under it.
        self.__stageLayout: QBoxLayout = QBoxLayout(QBoxLayout.Direction.RightToLeft)
        self.__stageLayout.addWidget(self.__view, 1)
        self.__stageLayout.addWidget(self.__panel)
        layout = QHBoxLayout(self)
        layout.addLayout(self.__stageLayout, 1)
        layout.addWidget(controls)

        # -- Connections --------------------------------------------------------
        self.__ballCountSpin.valueChanged.connect(self.__applyBallCount)
        self.__costSpin.valueChanged.connect(self.__applyCost)
        failButton.clicked.connect(self.__failNextStep)
        self.__unthreadedCheck.toggled.connect(self.__applyThreading)
        self.__panel.defaultsRestored.connect(self.__announceRestoredDefaults)
        self.__detailCombo.activated.connect(self.__applyDetail)
        for check in self.__blockChecks:
            check.clicked.connect(self.__applyVisibleBlocks)
        self.__orientationCombo.currentIndexChanged.connect(self.__applyOrientation)
        self.__zoneStyleCombo.activated.connect(self.__applyZoneStyle)
        self.__speedEditorCombo.activated.connect(self.__applySpeedEditor)
        self.__panel.speedEditorChanged.connect(self.__showSpeedEditor)
        for check in self.__settingChecks:
            check.clicked.connect(self.__applyVisibleSettings)
        for check in self.__compactChecks:
            check.clicked.connect(self.__applyCompactGroups)
        self.__allCompactCheck.clicked.connect(self.__applyCompact)

    def panel(self) -> QSimulationControlPanel:
        """Le panneau de la démo."""
        return self.__panel

    def engine(self) -> QSimulationEngine:
        """Le moteur que pilote le panneau ; il change quand on le place dans le fil de l'interface ou l'en retire."""
        return self.__engine

    # ====== simulation ======

    # The count is a parameter marked reset: the engine resets the simulation when it changes.
    @Slot(int)
    def __applyBallCount(self, count: int) -> None:
        self.__engine.changeParameters(count=count)

    # The parameters change by the demo, or by Restore defaults in the menu of the panel.
    @Slot(object)
    def __showParameters(self, parameters: BouncingBallsParameters) -> None:
        self.__ballCountSpin.blockSignals(True)
        self.__ballCountSpin.setValue(parameters.count)
        self.__ballCountSpin.blockSignals(False)

    # The values are captured: the modification runs in the engine thread.

    @Slot(float)
    def __applyCost(self, milliseconds: float) -> None:
        self.__engine.modify(lambda simulation: simulation.setCostMs(milliseconds))

    @Slot()
    def __failNextStep(self) -> None:
        self.__engine.modify(lambda simulation: simulation.failNextStep())

    # ====== engine ======

    # The simulation is built with the parameters of the start, so the defaults of every engine are the same.
    def __createEngine(self, threaded: bool) -> QSimulationEngine:
        simulation = _StressedBouncingBalls(BouncingBallsParameters(count=_InitialBallCount))
        simulation.setCostMs(self.__costSpin.value())
        engine = QSimulationEngine(simulation, self, threaded=threaded)
        engine.snapshotReady.connect(self.__view.showSnapshot)
        engine.parametersChanged.connect(self.__showParameters)
        return engine

    # The new engine starts from the initial state, with the configuration and the parameters of the previous one.
    @Slot(bool)
    def __applyThreading(self, unthreaded: bool) -> None:
        previous = self.__engine
        self.__engine = self.__createEngine(threaded=not unthreaded)
        self.__engine.setConfig(previous.config())
        self.__engine.setParameters(previous.parameters())
        self.__panel.setEngine(self.__engine)
        previous.shutdown()
        previous.deleteLater()

    @Slot()
    def __announceRestoredDefaults(self) -> None:
        config = self.__engine.config()
        self.__showRestoredDefaults(
            f"defaultsRestored at {QTime.currentTime().toString('HH:mm:ss')}: speed x{config.speed:g}, "
            f"tick {config.tickPeriod} ms, {self.__engine.parameters().count} balls.")

    def __showRestoredDefaults(self, text: str) -> None:
        self.__restoredLabel.setText(text)

    # ====== panel ======

    @Slot(int)
    def __applyDetail(self, index: int) -> None:
        if index < len(_Details):
            self.__panel.setDetail(_Details[index][1])
        self.__showBlocks()

    @Slot()
    def __applyVisibleBlocks(self) -> None:
        blocks = QSimulationControlPanel.Block(0)
        for check, (_, block) in zip(self.__blockChecks, _Blocks):
            if check.isChecked():
                blocks |= block
        self.__panel.setVisibleBlocks(blocks)
        self.__showBlocks()

    def __showBlocks(self) -> None:
        # The combo box applies a level on activation only: setting its index here emits nothing it listens to.
        # A level sets the settings too: their boxes follow, as those of the blocks.
        blocks = self.__panel.visibleBlocks()
        for check, (_, block) in zip(self.__blockChecks, _Blocks):
            check.setChecked(bool(blocks & block))
        settings = self.__panel.visibleSettings()
        for check, (_, setting) in zip(self.__settingChecks, _Settings):
            check.setChecked(bool(settings & setting))
        detail = self.__panel.detail()
        details = [level for _, level in _Details]
        self.__detailCombo.setCurrentIndex(details.index(detail) if detail is not None else len(_Details))
        self.__showCompactGroups()

    @Slot()
    def __applyVisibleSettings(self) -> None:
        settings = QSimulationControlPanel.Setting(0)
        for check, (_, setting) in zip(self.__settingChecks, _Settings):
            if check.isChecked():
                settings |= setting
        self.__panel.setVisibleSettings(settings)
        self.__showBlocks()

    @Slot()
    def __applyCompactGroups(self) -> None:
        groups = QSimulationControlPanel.CompactGroup(0)
        for check, (_, group) in zip(self.__compactChecks, _CompactGroups):
            if check.isChecked():
                groups |= group
        self.__panel.setCompactGroups(groups)
        self.__showCompactGroups()

    @Slot(bool)
    def __applyCompact(self, compact: bool) -> None:
        self.__panel.setCompact(compact)
        self.__showCompactGroups()

    def __showCompactGroups(self) -> None:
        # Checking a box by program emits no clicked signal: no feedback loop.
        groups = self.__panel.compactGroups()
        for check, (_, group) in zip(self.__compactChecks, _CompactGroups):
            check.setChecked(bool(groups & group))
        self.__allCompactCheck.setChecked(self.__panel.isCompact())
        # A group with nothing to compact is greyed, with the reason in its tooltip.
        Block = QSimulationControlPanel.Block
        blocks = self.__panel.visibleBlocks()
        band = self.__panel.orientation() is Qt.Orientation.Horizontal
        reasons = {
            QSimulationControlPanel.CompactGroup.Bars:
                "Always compact in a band." if band
                else "" if Block.Loads in blocks else "Shown with the load block.",
            QSimulationControlPanel.CompactGroup.Details:
                "" if blocks & (Block.Rates | Block.Configuration) else "Shown with the rates or configuration block.",
        }
        for check, (_, group) in zip(self.__compactChecks, _CompactGroups):
            reason = reasons.get(group, "")
            check.setEnabled(not reason)
            check.setToolTip(f"{_CompactTips[group]}\n{reason}" if reason else _CompactTips[group])

    @Slot(int)
    def __applySpeedEditor(self, index: int) -> None:
        self.__panel.setSpeedEditor(_SpeedEditors[index][1])

    @Slot(QSimulationControlPanel.SpeedEditor)
    def __showSpeedEditor(self, editor: QSimulationControlPanel.SpeedEditor) -> None:
        self.__speedEditorCombo.setCurrentIndex([entry for _, entry, _ in _SpeedEditors].index(editor))

    @Slot(int)
    def __applyOrientation(self, index: int) -> None:
        orientation = _Orientations[index][1]
        self.__panel.setOrientation(orientation)
        self.__stageLayout.setDirection(QBoxLayout.Direction.TopToBottom if orientation is Qt.Orientation.Horizontal
                                        else QBoxLayout.Direction.RightToLeft)
        self.__showCompactGroups()

    @Slot(int)
    def __applyZoneStyle(self, index: int) -> None:
        self.__panel.setZoneStyle(_ZoneStyles[index][1])


class _SimulatedFailure(RuntimeError):
    """Panne provoquée volontairement par `_StressedBouncingBalls.failNextStep`."""


class _StressedBouncingBalls(BouncingBalls):
    """Les balles de l'exemple, avec deux réglages qui éprouvent le moteur.

    Un coût artificiel par pas simule un modèle lourd. Une panne provoquée
    au pas suivant montre l'état d'erreur du moteur. `reset` annule une
    panne demandée. Ni l'un ni l'autre n'est un paramètre de la simulation.

    Args:
        parameters: les paramètres des balles.
    """

    def __init__(self, parameters: BouncingBallsParameters) -> None:
        # Set before the base constructor, which calls reset(), and so this class's reset().
        self.__costMs: float = 0.0
        self.__failNextStep: bool = False
        super().__init__(parameters)

    @override
    def reset(self) -> None:
        # Back to the initial state: a requested failure is part of the state, so it is cancelled.
        super().reset()
        self.__failNextStep = False

    @override
    def step(self) -> None:
        # A requested failure raises once, before the step: the engine goes to RunState.Error.
        if self.__failNextStep:
            self.__failNextStep = False
            raise _SimulatedFailure("failure requested by failNextStep()")
        # The physics of the example, unchanged, then the artificial cost of a heavy model.
        super().step()
        if self.__costMs > 0.0:
            _busy_wait(self.__costMs / 1000.0)

    def setCostMs(self, costMs: float) -> None:
        """Ajoute à chaque pas une attente active de *costMs* millisecondes, ``0`` pour aucune."""
        self.__costMs = max(costMs, 0.0)

    def failNextStep(self) -> None:
        """Fait lever `_SimulatedFailure` au prochain pas."""
        self.__failNextStep = True


def _busy_wait(seconds: float) -> None:
    """Attend activement, en gardant le verrou global de Python, comme un pas Python lourd."""
    deadline = time.perf_counter() + seconds
    while time.perf_counter() < deadline:
        pass


def _checkGrid(checks: list[QCheckBox]) -> QGridLayout:
    """Grille de cases à cocher sur deux colonnes, pour garder la colonne des contrôles basse."""
    grid = QGridLayout()
    for index, check in enumerate(checks):
        grid.addWidget(check, index // 2, index % 2)
    return grid


def main() -> int:
    app = QApplication(sys.argv)
    window = QSimulationControlPanelDemo()
    window.setWindowTitle("QSimulationControlPanel Demo")
    window.resize(1300, 760)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
