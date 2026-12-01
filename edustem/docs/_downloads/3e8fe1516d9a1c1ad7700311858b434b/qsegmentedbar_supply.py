"""Deux circuits de 16 A sur une alimentation de 20 A : leur somme la dépasse, les deux sont en surcharge."""

import sys

from PySide6.QtWidgets import QApplication, QFormLayout, QWidget

from edustem.pyside6.widgets.q_segmented_bar import QSegmentedBar


def build() -> QWidget:
    window = QWidget()
    form = QFormLayout(window)
    circuits: list[QSegmentedBar] = []
    for name, devices in (("Circuit 1", [("Bouilloire", "#e65100"), ("Lampe", "#fbc02d")]),
                          ("Circuit 2", [("Chauffage", "#c2185b"), ("Réfrigérateur", "#0288d1")])):
        bar = QSegmentedBar()
        bar.setDisplayMode(QSegmentedBar.DisplayMode.Compact)
        bar.setLevelIndication(QSegmentedBar.LevelIndication.DotAndTrack)
        bar.setLevelText(QSegmentedBar.Level.Critical, "Surcharge")
        bar.setThresholdMarks(QSegmentedBar.ThresholdMark.Warning)  # 80 % of 16 A
        bar.setMaximum(16.0)
        bar.setSuffix(" A")
        bar.setTotalContent(QSegmentedBar.TextContent.Value | QSegmentedBar.TextContent.Affixes)
        bar.setDecimals(1)
        for device, color in devices:
            bar.addSegment(device, color)
        form.addRow(name, bar)
        circuits.append(bar)

    circuits[0].setValues([10.9, 0.4])
    circuits[1].setValues([8.7, 0.8])

    # Neither bar knows the other: the program imposes the level on both.
    overloaded = circuits[0].total() + circuits[1].total() > 20.0
    for bar in circuits:
        bar.setLevelOverride(QSegmentedBar.Level.Critical if overloaded else None)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QSegmentedBar")
    window.show()
    sys.exit(app.exec())
