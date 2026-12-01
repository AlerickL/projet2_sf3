"""Démo : des QSegmentedBar alimentées plusieurs fois par seconde, avec leurs réglages.

Trois sources de données. L'énergie d'un pendule amorti se partage entre cinétique, potentielle
et dissipée. L'air sec au niveau de la mer compte huit gaz, dont plusieurs à l'état de traces :
la légende ne tient plus sur une rangée de largeur raisonnable. Deux circuits d'une installation
électrique, chacun protégé à 16 A, partagent une alimentation de 20 A : quand la somme de leurs
courants dépasse 20 A, le programme impose le niveau critique aux deux barres, ce qu'aucune ne
sait seule. Un repère marque le seuil d'avertissement de chaque circuit, à 80 % de 16 A.
"""

from __future__ import annotations

import math
import sys

from PySide6.QtCore import Slot, Qt, QElapsedTimer, QTimer
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QSpinBox,
    QStyleFactory, QVBoxLayout, QWidget,
)

from ..q_segmented_bar import QSegmentedBar

_Content = QSegmentedBar.TextContent
_ValueAndAffixes = _Content.Value | _Content.Affixes

_Mass = 0.2  # kg
_Length = 0.5  # m
_Gravity = 9.81  # m/s²
_Amplitude = math.radians(20.0)
_Damping = 0.15  # 1/s, decay rate of the amplitude
_InitialEnergy = 1000.0 * _Mass * _Gravity * _Length * (1.0 - math.cos(_Amplitude))  # mJ
_AngularFrequency = math.sqrt(_Gravity / _Length)  # rad/s
_RestartRatio = 0.05  # The pendulum is released again below this fraction of mechanical energy.

_DryAir = {  # gas: (partial pressure at sea level in kPa, color)
    "N₂": (79.119, "#1565c0"),
    "O₂": (21.223, "#2e7d32"),
    "Ar": (0.9464, "#6a1b9a"),
    "CO₂": (0.0426, "#5d4037"),
    "Ne": (0.00184, "#d84315"),
    "He": (0.000531, "#f9a825"),
    "CH₄": (0.000193, "#00838f"),
    "Kr": (0.000116, "#ad1457"),
}

_BranchRating = 16.0  # A, the breaker of each circuit
_SupplyRating = 20.0  # A, shared by both circuits
_Devices = {  # name: (circuit, current in A, color)
    "Kettle": (0, 10.9, "#e65100"),
    "Lamp": (0, 0.4, "#fbc02d"),
    "Heater": (1, 8.7, "#c2185b"),
    "Fridge": (1, 0.8, "#0288d1"),
}

_UpdateInterval = 50  # ms: twenty updates per second


def _pendulumEnergies(time: float) -> list[float]:
    """Les énergies cinétique, potentielle et dissipée du pendule, en mJ, à l'instant *time* (s)."""
    mechanical = _InitialEnergy * math.exp(-2.0 * _Damping * time)
    phase = _AngularFrequency * time
    return [mechanical * math.sin(phase) ** 2, mechanical * math.cos(phase) ** 2, _InitialEnergy - mechanical]


def _buildWindow() -> QWidget:
    energyBar = QSegmentedBar("Energy of a damped pendulum")
    energyBar.setMaximum(_InitialEnergy)
    energyBar.setSuffix(" mJ")
    energyBar.setTotalContent(_ValueAndAffixes)
    energyBar.setDecimals(1)
    energyBar.addSegment("Kinetic", "#1e88e5")
    energyBar.addSegment("Potential", "#43a047")
    energyBar.addSegment("Dissipated", "#8d6e63")
    energyBar.setSegmentSuffix(2, " mJ (heat)")

    airBar = QSegmentedBar("Dry air at sea level, partial pressures")
    airBar.setMaximum(math.fsum(pressure for pressure, _ in _DryAir.values()))
    airBar.setSuffix(" kPa")
    airBar.setTotalContent(_ValueAndAffixes)
    airBar.setDecimals(4)
    for gas, (_, color) in _DryAir.items():
        airBar.addSegment(gas, color)
    airBar.setValues([pressure for pressure, _ in _DryAir.values()])

    circuitBars = [QSegmentedBar(), QSegmentedBar()]
    for bar in circuitBars:
        bar.setDisplayMode(QSegmentedBar.DisplayMode.Compact)
        bar.setLevelIndication(QSegmentedBar.LevelIndication.DotAndTrack)
        bar.setLevelText(QSegmentedBar.Level.Critical, "Overload")
        bar.setMaximum(_BranchRating)
        bar.setSuffix(" A")
        bar.setTotalContent(_ValueAndAffixes)
        bar.setDecimals(1)
    deviceChecks: dict[str, QCheckBox] = {}
    for name, (circuit, _, color) in _Devices.items():
        circuitBars[circuit].addSegment(name, color)
        deviceChecks[name] = QCheckBox(name)
        deviceChecks[name].setChecked(name != "Heater")
    supplyLabel = QLabel()

    clock = QElapsedTimer()
    clock.start()

    @Slot()
    def measure() -> None:
        time = clock.elapsed() / 1000.0
        energies = _pendulumEnergies(time)
        if energies[0] + energies[1] < _RestartRatio * _InitialEnergy:
            clock.restart()
            energies = _pendulumEnergies(0.0)
        energyBar.setValues(energies)

        currents: list[list[float]] = [[], []]
        for name, (circuit, current, _) in _Devices.items():
            ripple = 1.0 + 0.02 * math.sin(2.0 * math.pi * 0.7 * time + current)
            currents[circuit].append(current * ripple if deviceChecks[name].isChecked() else 0.0)
        for bar, values in zip(circuitBars, currents):
            bar.setValues(values)
        supply = circuitBars[0].total() + circuitBars[1].total()
        override = QSegmentedBar.Level.Critical if supply > _SupplyRating else None
        for bar in circuitBars:
            bar.setLevelOverride(override)
        supplyLabel.setText(f"Supply: {supply:.1f} A of {_SupplyRating:.0f} A"
                            + (", both circuits overloaded" if override else ""))

    timer = QTimer(energyBar)
    timer.setInterval(_UpdateInterval)
    timer.timeout.connect(measure)
    timer.start()
    measure()

    bars: list[QSegmentedBar] = [energyBar, airBar, *circuitBars]
    detailedBars: list[QSegmentedBar] = [energyBar, airBar]

    # ------------------------------------------------------------- settings
    measuringCheck = QCheckBox("Measuring")
    measuringCheck.setChecked(True)

    @Slot(bool)
    def setMeasuring(measuring: bool) -> None:
        if measuring:
            timer.start()
            measure()
            airBar.setValues([pressure for pressure, _ in _DryAir.values()])
        else:
            timer.stop()
            for bar in bars:
                bar.clearValues()
        supplyLabel.setEnabled(measuring)

    measuringCheck.toggled.connect(setMeasuring)

    trackCombo = QComboBox()
    for trackStyle in QSegmentedBar.TrackStyle:
        trackCombo.addItem(trackStyle.name, trackStyle)

    @Slot()
    def applyTrackStyle() -> None:
        for bar in bars:
            bar.setTrackStyle(trackCombo.currentData())

    trackCombo.currentIndexChanged.connect(applyTrackStyle)

    contentChecks: dict[QSegmentedBar.TextContent, QCheckBox] = {
        _Content.Name: QCheckBox("Name"),
        _Content.Value: QCheckBox("Value"),
        _Content.Affixes: QCheckBox("Prefix and suffix"),
        _Content.PercentOfMaximum: QCheckBox("% of maximum"),
        _Content.PercentOfTotal: QCheckBox("% of total"),
    }
    for flag in (_Content.Name, _Content.Value, _Content.Affixes):
        contentChecks[flag].setChecked(True)

    @Slot()
    def applyLegendContent() -> None:
        contentChecks[_Content.Affixes].setEnabled(contentChecks[_Content.Value].isChecked())
        content = _Content(0)
        for flag, check in contentChecks.items():
            if check.isChecked():
                content |= flag
        for bar in bars:
            bar.setLegendContent(content)

    for check in contentChecks.values():
        check.toggled.connect(applyLegendContent)
    applyLegendContent()

    totalChecks: dict[QSegmentedBar.TextContent, QCheckBox] = {
        _Content.Value: QCheckBox("Value"),
        _Content.Affixes: QCheckBox("Prefix and suffix"),
        _Content.PercentOfMaximum: QCheckBox("% of maximum"),
    }
    for flag in (_Content.Value, _Content.Affixes):
        totalChecks[flag].setChecked(True)

    @Slot()
    def applyTotalContent() -> None:
        totalChecks[_Content.Affixes].setEnabled(totalChecks[_Content.Value].isChecked())
        content = _Content(0)
        for flag, check in totalChecks.items():
            if check.isChecked():
                content |= flag
        for bar in bars:
            bar.setTotalContent(content)

    for check in totalChecks.values():
        check.toggled.connect(applyTotalContent)

    overflowCombo = QComboBox()
    for overflow in QSegmentedBar.LegendOverflow:
        overflowCombo.addItem(overflow.name, overflow)

    @Slot()
    def applyOverflow() -> None:
        for bar in detailedBars:
            bar.setLegendOverflow(overflowCombo.currentData())

    overflowCombo.currentIndexChanged.connect(applyOverflow)

    spacingSpin = QSpinBox()
    spacingSpin.setRange(-1, 80)
    spacingSpin.setSpecialValueText("Style default")
    spacingSpin.setSuffix(" px")
    spacingSpin.setValue(-1)

    @Slot(int)
    def applySpacing(spacing: int) -> None:
        for bar in detailedBars:
            bar.setLegendSpacing(spacing)

    spacingSpin.valueChanged.connect(applySpacing)

    alignmentCombo = QComboBox()
    for name, alignment in (("Left", Qt.AlignmentFlag.AlignLeft), ("Right", Qt.AlignmentFlag.AlignRight),
                            ("Center", Qt.AlignmentFlag.AlignHCenter), ("Justify", Qt.AlignmentFlag.AlignJustify)):
        alignmentCombo.addItem(name, alignment)

    @Slot()
    def applyAlignment() -> None:
        for bar in detailedBars:
            bar.setLegendAlignment(alignmentCombo.currentData())

    alignmentCombo.currentIndexChanged.connect(applyAlignment)

    modeCombo = QComboBox()
    for mode in QSegmentedBar.DisplayMode:
        modeCombo.addItem(mode.name, mode)

    @Slot()
    def applyMode() -> None:
        for bar in detailedBars:
            bar.setDisplayMode(modeCombo.currentData())

    modeCombo.currentIndexChanged.connect(applyMode)

    indicationCombo = QComboBox()
    for indication in QSegmentedBar.LevelIndication:
        indicationCombo.addItem(indication.name, indication)
    indicationCombo.setCurrentIndex(2)

    @Slot()
    def applyIndication() -> None:
        for bar in circuitBars:
            bar.setLevelIndication(indicationCombo.currentData())

    indicationCombo.currentIndexChanged.connect(applyIndication)

    shapesCheck = QCheckBox("Shapes")

    @Slot(bool)
    def applyLevelShapes(shapes: bool) -> None:
        for bar in circuitBars:
            bar.setLevelShapes(shapes)

    shapesCheck.toggled.connect(applyLevelShapes)

    markChecks: dict[QSegmentedBar.ThresholdMark, QCheckBox] = {
        QSegmentedBar.ThresholdMark.Warning: QCheckBox("Warning"),
        QSegmentedBar.ThresholdMark.Critical: QCheckBox("Critical"),
    }
    markChecks[QSegmentedBar.ThresholdMark.Warning].setChecked(True)

    @Slot()
    def applyThresholdMarks() -> None:
        marks = QSegmentedBar.ThresholdMark(0)
        for mark, check in markChecks.items():
            if check.isChecked():
                marks |= mark
        for bar in circuitBars:
            bar.setThresholdMarks(marks)

    for check in markChecks.values():
        check.toggled.connect(applyThresholdMarks)
    applyThresholdMarks()

    enabledCheck = QCheckBox("Enabled")
    enabledCheck.setChecked(True)
    rightToLeftCheck = QCheckBox("Right to left")

    @Slot()
    def applyStates() -> None:
        for bar in bars:
            bar.setEnabled(enabledCheck.isChecked())
            bar.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rightToLeftCheck.isChecked()
                                   else Qt.LayoutDirection.LeftToRight)

    enabledCheck.toggled.connect(applyStates)
    rightToLeftCheck.toggled.connect(applyStates)

    styleCombo = QComboBox()
    styleCombo.addItems(QStyleFactory.keys())
    current = QApplication.style().name().lower()  # QStyle.name() may differ in case from the factory key
    styleCombo.setCurrentIndex(next(
        (index for index, key in enumerate(QStyleFactory.keys()) if key.lower() == current), 0))
    styleCombo.textActivated.connect(QApplication.setStyle)

    schemeCombo = QComboBox()
    for name, scheme in (("System", Qt.ColorScheme.Unknown), ("Light", Qt.ColorScheme.Light),
                         ("Dark", Qt.ColorScheme.Dark)):
        schemeCombo.addItem(name, scheme)

    @Slot()
    def applyColorScheme() -> None:
        QApplication.styleHints().setColorScheme(schemeCombo.currentData())

    schemeCombo.currentIndexChanged.connect(applyColorScheme)

    # --------------------------------------------------------------- layout
    energyBox = QGroupBox("Detailed bar")
    energyLayout = QVBoxLayout(energyBox)
    energyLayout.addWidget(energyBar)
    energyLayout.addWidget(QLabel("The total stays at the initial energy: the parts trade places.\n"
                                  "The dissipated part has its own suffix."))

    airBox = QGroupBox("Many parts: the legend overflows")
    airLayout = QVBoxLayout(airBox)
    airLayout.addWidget(airBar)
    airNote = QLabel("Trace gases are narrower than a pixel: only the legend and the tooltip show them. "
                     "Narrow the window to see the legend overflow.")
    airNote.setWordWrap(True)
    airLayout.addWidget(airNote)

    circuitBox = QGroupBox("Two compact bars, with an imposed level")
    circuitForm = QFormLayout(circuitBox)
    circuitForm.addRow("Circuit 1", circuitBars[0])
    circuitForm.addRow("Circuit 2", circuitBars[1])
    circuitForm.addRow(supplyLabel)
    devices = QHBoxLayout()
    for check in deviceChecks.values():
        devices.addWidget(check)
    devices.addStretch(1)
    circuitForm.addRow("Devices", devices)

    settingsBox = QGroupBox("Settings")
    settings = QFormLayout(settingsBox)
    settings.addRow("Source", measuringCheck)
    settings.addRow("Track style", trackCombo)
    legend = QGridLayout()
    for position, check in enumerate(contentChecks.values()):
        legend.addWidget(check, position // 3, position % 3)
    settings.addRow("Legend", legend)
    settings.addRow("Legend overflow", overflowCombo)
    legendPlacement = QHBoxLayout()
    legendPlacement.addWidget(spacingSpin)
    legendPlacement.addWidget(alignmentCombo)
    legendPlacement.addStretch(1)
    settings.addRow("Legend placement", legendPlacement)
    total = QHBoxLayout()
    for check in totalChecks.values():
        total.addWidget(check)
    total.addStretch(1)
    settings.addRow("Total", total)
    settings.addRow("Detailed bars mode", modeCombo)
    level = QHBoxLayout()
    level.addWidget(indicationCombo)
    level.addWidget(shapesCheck)
    level.addStretch(1)
    settings.addRow("Circuit level", level)
    marks = QHBoxLayout()
    for check in markChecks.values():
        marks.addWidget(check)
    marks.addStretch(1)
    settings.addRow("Circuit threshold marks", marks)
    states = QHBoxLayout()
    states.addWidget(enabledCheck)
    states.addWidget(rightToLeftCheck)
    states.addStretch(1)
    settings.addRow("State", states)
    settings.addRow("Style", styleCombo)
    settings.addRow("Color scheme", schemeCombo)

    window = QWidget()
    layout = QVBoxLayout(window)
    layout.addWidget(energyBox)
    layout.addWidget(airBox)
    layout.addWidget(circuitBox)
    layout.addWidget(settingsBox)
    layout.addWidget(QLabel("Hover a bar: its tooltip details the parts and the total."))
    layout.addStretch(1)
    window.setWindowTitle("QSegmentedBar Demo")
    return window


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = _buildWindow()
    window.resize(640, window.sizeHint().height())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())


# -----------------------------------------------------------------------------
# Execution (from new/sf3/, the root of the edustem package):
#   python -m edustem.pyside6.widgets.demo.demo_q_segmented_bar
# -----------------------------------------------------------------------------
