"""Démo : un QMeasureLabel et un QLabel dans l'onglet d'un QTabWidget, mis à jour par un minuteur.

Les deux labels affichent un temps qui avance. Le compteur du bas donne, chaque seconde, le nombre
de demandes de mise en page (`QEvent.Type.LayoutRequest`) reçues par le `QTabWidget` : chacune
lui fait redessiner tout l'onglet. On choisit le label mis à jour : le `QLabel` en envoie à chaque
changement de largeur de son texte, le `QMeasureLabel` aucune. Les réglages changent le gabarit,
la police et le rythme, ou affichent un texte choisi, élidé s'il est plus long que le gabarit.
"""

from __future__ import annotations

import sys
from typing import override

from PySide6.QtCore import QElapsedTimer, QEvent, QObject, QTimer, Qt, Slot
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QSpinBox, QTabWidget,
    QVBoxLayout, QWidget,
)

from ..q_measure_label import QMeasureLabel

_Updated = ("QMeasureLabel", "QLabel", "Both", "None")
_CountInterval = 1000  # ms, for the count of layout requests


class _QLayoutRequestCounter(QObject):
    """Compte les demandes de mise en page reçues par l'objet qu'il filtre."""

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.count: int = 0

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.LayoutRequest:
            self.count += 1
        return False


class _QDemo(QWidget):
    """La fenêtre de la démo : l'onglet et ses deux labels à gauche, les réglages à droite."""

    def __init__(self) -> None:
        super().__init__()
        self.__measure = QMeasureLabel("-0000.000 s")
        self.__plain = QLabel()
        self.__plain.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.__clock = QElapsedTimer()
        self.__clock.start()
        self.__timer = QTimer(self)
        self.__timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.__timer.timeout.connect(self.showTime)
        self.__counter = _QLayoutRequestCounter(self)
        self.__countTimer = QTimer(self)
        self.__countTimer.timeout.connect(self.showCount)

        page = QWidget()
        form = QFormLayout(page)
        form.addRow("QMeasureLabel", self.__measure)
        form.addRow("QLabel", self.__plain)
        self.__tabs = QTabWidget()
        self.__tabs.addTab(page, "Simulation")
        self.__tabs.installEventFilter(self.__counter)

        self.__updated = QComboBox()
        self.__updated.addItems(_Updated)
        self.__rate = QSpinBox()
        self.__rate.setRange(1, 120)
        self.__rate.setSuffix(" Hz")
        self.__rate.setValue(60)
        self.__template = QLineEdit(self.__measure.template())
        self.__pointSize = QSpinBox()
        self.__pointSize.setRange(6, 40)
        self.__pointSize.setSuffix(" pt")
        self.__pointSize.setValue(max(6, round(self.__measure.font().pointSizeF())))
        self.__custom = QLineEdit()
        self.__custom.setPlaceholderText("A text to show, the timer stopped")
        self.__requests = QLabel()
        self.__state = QLabel()
        self.__state.setWordWrap(True)

        settings = QGroupBox("Settings")
        settingsForm = QFormLayout(settings)
        settingsForm.addRow("Updated label", self.__updated)
        settingsForm.addRow("Rate", self.__rate)
        settingsForm.addRow("Template", self.__template)
        settingsForm.addRow("Font", self.__pointSize)
        settingsForm.addRow("Text", self.__custom)

        left = QVBoxLayout()
        left.addWidget(self.__tabs)
        left.addWidget(self.__requests)
        left.addWidget(self.__state)
        layout = QHBoxLayout(self)
        layout.addLayout(left, 1)
        layout.addWidget(settings)

        self.__rate.valueChanged.connect(self.applyRate)
        self.__template.textChanged.connect(self.__measure.setTemplate)
        self.__template.textChanged.connect(self.showState)
        self.__pointSize.valueChanged.connect(self.applyPointSize)
        self.__custom.textChanged.connect(self.showCustomText)
        self.applyRate(self.__rate.value())
        self.__countTimer.start(_CountInterval)
        self.showState()

    @Slot(int)
    def applyRate(self, rate: int) -> None:
        self.__timer.start(round(1000 / rate))

    @Slot(int)
    def applyPointSize(self, pointSize: int) -> None:
        font = QFont(self.__tabs.font())
        font.setPointSize(pointSize)
        self.__tabs.setFont(font)
        self.showState()

    @Slot(str)
    def showCustomText(self, text: str) -> None:
        if text:
            self.__timer.stop()
            self.__measure.setText(text)
            self.__plain.setText(text)
        else:
            self.applyRate(self.__rate.value())
        self.showState()

    @Slot()
    def showTime(self) -> None:
        # A time whose width changes now and then, as the digits of a running simulation.
        text = f"{self.__clock.elapsed() / 1000 * 7.3:.3f} s"
        choice = self.__updated.currentText()
        if choice in ("QMeasureLabel", "Both"):
            self.__measure.setText(text)
        if choice in ("QLabel", "Both"):
            self.__plain.setText(text)

    @Slot()
    def showCount(self) -> None:
        self.__requests.setText(f"Layout requests received by the QTabWidget: {self.__counter.count} in the "
                                f"last second")
        self.__counter.count = 0

    @Slot()
    def showState(self) -> None:
        size = self.__measure.size()
        self.__state.setText(f"QMeasureLabel: {size.width()} × {size.height()} px, fixed; "
                             f"elided: {'yes' if self.__measure.isElided() else 'no'}")


def main() -> None:
    """Lance la démo."""
    app = QApplication(sys.argv)
    demo = _QDemo()
    demo.setWindowTitle("QMeasureLabel")
    demo.resize(760, 260)
    demo.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
