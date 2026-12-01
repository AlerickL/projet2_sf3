"""L'énergie d'un pendule amorti, partagée entre cinétique, potentielle et dissipée."""

import sys

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from edustem.pyside6.widgets.q_segmented_bar import QSegmentedBar


def build() -> QWidget:
    # A 0.2 kg pendulum, 0.5 m long, released at 20°: 59.2 mJ at the start.
    bar = QSegmentedBar("Énergie du pendule")
    bar.setMaximum(59.2)
    bar.setSuffix(" mJ")
    content = QSegmentedBar.TextContent
    bar.setTotalContent(content.Value | content.Affixes)
    bar.setLegendContent(content.Name | content.Value | content.Affixes | content.PercentOfTotal)
    bar.setDecimals(1)
    bar.addSegment("Cinétique", "#1e88e5")
    bar.addSegment("Potentielle", "#43a047")
    bar.addSegment("Dissipée", "#8d6e63")

    bar.setValues([21.4, 18.7, 19.1])

    window = QWidget()
    layout = QVBoxLayout(window)
    layout.addWidget(bar)
    return window


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = build()
    window.setWindowTitle("QSegmentedBar")
    window.show()
    sys.exit(app.exec())
