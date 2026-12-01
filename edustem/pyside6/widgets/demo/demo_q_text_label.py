"""Démo : un QTextLabel dans un séparateur, avec ses réglages, au-dessus d'un QLabel.

On choisit un texte (une phrase, un chemin de fichier, une adresse, plusieurs lignes) ou un
nombre, puis on déplace la poignée du séparateur. Le `QTextLabel` du haut élide le texte, le coupe
en lignes ou réduit sa police ; le `QLabel` du bas, avec le même texte, montre ce que fait Qt sans
aide. Sa taille minimale est ignorée, sinon il empêcherait le séparateur de se déplacer : il est
coupé net. La ligne du bas donne l'état du label : élidé ou non, police employée, tailles
annoncées, et la largeur minimale qu'aurait demandée le `QLabel`.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QLocale, QTimer, Qt, Slot
from PySide6.QtGui import QFontMetricsF, QTextOption
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QGroupBox, QLabel, QLineEdit, QSlider,
    QSizePolicy, QSpinBox, QSplitter, QVBoxLayout, QWidget,
)

from ...core.q_number_format import QNumberFormat
from ..q_text_label import QTextLabel

_Samples = {
    "Sentence": "The damped oscillator loses a fixed fraction of its energy at every period, "
                "so its amplitude decays exponentially with time.",
    "File path": "C:/Users/student/Documents/lab/pendulum/measurements_of_the_pendulum_2026-11-23.csv",
    "Web address": "https://example.org/physics/mechanics/oscillations/damped-harmonic-oscillator/notes.html",
    "Several lines": "Step 1: measure the period.\nStep 2: compute the damping ratio.\nStep 3: compare with "
                     "the model.\nStep 4: write the report.",
    "Number (slider)": "",
}
_ElideModes = {
    "Right": Qt.TextElideMode.ElideRight,
    "Middle": Qt.TextElideMode.ElideMiddle,
    "Left": Qt.TextElideMode.ElideLeft,
    "None": Qt.TextElideMode.ElideNone,
}
_WrapModes = {
    "No wrap": QTextOption.WrapMode.NoWrap,
    "Word wrap": QTextOption.WrapMode.WordWrap,
    "Word or anywhere": QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere,
    "Anywhere": QTextOption.WrapMode.WrapAnywhere,
}
_Alignments = {
    "Left": Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
    "Center": Qt.AlignmentFlag.AlignCenter,
    "Right": Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
    "Top left": Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
}
_Locales = {
    "French (Canada)": QLocale(QLocale.Language.French, QLocale.Country.Canada),
    "English (Canada)": QLocale(QLocale.Language.English, QLocale.Country.Canada),
    "C": QLocale.c(),
}
_RefreshInterval = 200  # ms, for the state readout


def _keepExtension(text: str, metrics: QFontMetricsF, width: float) -> str:
    """Élide un nom de fichier en gardant son extension."""
    stem, dot, extension = text.rpartition(".")
    if not dot:
        return metrics.elidedText(text, Qt.TextElideMode.ElideRight, width)
    tail = dot + extension
    return metrics.elidedText(stem, Qt.TextElideMode.ElideRight, width - metrics.horizontalAdvance(tail)) + tail


class _QDemo(QSplitter):
    """La fenêtre de la démo : les labels à gauche, les réglages à droite."""

    def __init__(self) -> None:
        super().__init__(Qt.Orientation.Horizontal)
        self.__label = QTextLabel()
        self.__label.setFrameShape(QFrame.Shape.Box)
        self.__plain = QLabel()
        self.__plain.setFrameShape(QFrame.Shape.Box)
        self.__plain.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.__state = QTextLabel()
        self.__state.setWrapMode(QTextOption.WrapMode.WordWrap)

        labels = QWidget()
        column = QVBoxLayout(labels)
        column.addWidget(QLabel("QTextLabel"))
        column.addWidget(self.__label)
        column.addWidget(QLabel("QLabel, same text, minimum size ignored"))
        column.addWidget(self.__plain)
        column.addStretch(1)
        column.addWidget(self.__state)
        self.addWidget(labels)
        self.addWidget(self.__settings())
        self.setStretchFactor(0, 1)

        self.__timer = QTimer(self)
        self.__timer.timeout.connect(self.refreshState)
        self.__timer.start(_RefreshInterval)
        self.chooseSample(self.__sample.currentText())

    def __settings(self) -> QWidget:
        """Le panneau des réglages."""
        self.__sample = QComboBox()
        self.__sample.addItems(list(_Samples))
        self.__sample.currentTextChanged.connect(self.chooseSample)
        self.__elide = QComboBox()
        self.__elide.addItems(list(_ElideModes))
        self.__elide.currentTextChanged.connect(self.chooseElideMode)
        self.__keepExtension = QCheckBox("Keep the file extension")
        self.__keepExtension.toggled.connect(self.chooseElideFunction)
        self.__wrap = QComboBox()
        self.__wrap.addItems(list(_WrapModes))
        self.__wrap.currentTextChanged.connect(self.chooseWrapMode)
        self.__lines = QSpinBox()
        self.__lines.setRange(0, 10)
        self.__lines.setSpecialValueText("No limit")
        self.__lines.valueChanged.connect(self.__label.setMaximumLineCount)
        self.__scaling = QComboBox()
        self.__scaling.addItems([scaling.name for scaling in QTextLabel.FontScaling])
        self.__scaling.currentIndexChanged.connect(self.chooseFontScaling)
        self.__minimumPointSize = QDoubleSpinBox()
        self.__minimumPointSize.setRange(1.0, 72.0)
        self.__minimumPointSize.setValue(self.__label.minimumFontPointSize())
        self.__minimumPointSize.valueChanged.connect(self.__label.setMinimumFontPointSize)
        self.__alignment = QComboBox()
        self.__alignment.addItems(list(_Alignments))
        self.__alignment.currentTextChanged.connect(self.chooseAlignment)

        layout = QFormLayout()
        layout.addRow("Content", self.__sample)
        layout.addRow("Elide mode", self.__elide)
        layout.addRow("", self.__keepExtension)
        layout.addRow("Wrap mode", self.__wrap)
        layout.addRow("Maximum lines", self.__lines)
        layout.addRow("Font scaling", self.__scaling)
        layout.addRow("Smallest font (pt)", self.__minimumPointSize)
        layout.addRow("Alignment", self.__alignment)
        text = QGroupBox("Text")
        text.setLayout(layout)

        self.__value = QSlider(Qt.Orientation.Horizontal)
        self.__value.setRange(-1000, 1000)
        self.__value.setValue(314)
        self.__value.valueChanged.connect(self.showValue)
        self.__notation = QComboBox()
        self.__notation.addItems([notation.name for notation in QNumberFormat.Notation])
        self.__notation.setCurrentIndex(QNumberFormat.Notation.Auto)
        self.__notation.currentIndexChanged.connect(self.applyNumberFormat)
        self.__precision = QSpinBox()
        self.__precision.setRange(0, 12)
        self.__precision.setValue(QNumberFormat.DefaultPrecision)
        self.__precision.valueChanged.connect(self.applyNumberFormat)
        self.__suffix = QLineEdit(" m/s")
        self.__suffix.textChanged.connect(self.applyNumberFormat)
        self.__locale = QComboBox()
        self.__locale.addItems(list(_Locales))
        self.__locale.currentTextChanged.connect(self.chooseLocale)

        layout = QFormLayout()
        layout.addRow("Value / 100", self.__value)
        layout.addRow("Notation", self.__notation)
        layout.addRow("Precision", self.__precision)
        layout.addRow("Suffix", self.__suffix)
        layout.addRow("Locale", self.__locale)
        number = QGroupBox("Number")
        number.setLayout(layout)

        panel = QWidget()
        column = QVBoxLayout(panel)
        column.addWidget(text)
        column.addWidget(number)
        column.addStretch(1)
        self.applyNumberFormat()
        self.chooseLocale(self.__locale.currentText())
        return panel

    @Slot(str)
    def chooseSample(self, name: str) -> None:
        if _Samples[name]:
            self.__label.setText(_Samples[name])
            self.__plain.setText(_Samples[name])
        else:
            self.showValue(self.__value.value())

    @Slot(int)
    def showValue(self, value: int) -> None:
        if not _Samples[self.__sample.currentText()]:
            self.__label.setNum(value / 100)
            self.__plain.setNum(value / 100)

    @Slot()
    def applyNumberFormat(self) -> None:
        self.__label.setNumberFormat(QNumberFormat(QNumberFormat.Notation(self.__notation.currentIndex()),
                                                   self.__precision.value(), suffix=self.__suffix.text()))

    @Slot(str)
    def chooseLocale(self, name: str) -> None:
        self.__label.setLocale(_Locales[name])

    @Slot(str)
    def chooseElideMode(self, name: str) -> None:
        self.__label.setElideMode(_ElideModes[name])

    @Slot(bool)
    def chooseElideFunction(self, keep: bool) -> None:
        self.__label.setElideFunction(_keepExtension if keep else None)

    @Slot(str)
    def chooseWrapMode(self, name: str) -> None:
        mode = _WrapModes[name]
        self.__label.setWrapMode(mode)
        self.__plain.setWordWrap(mode != QTextOption.WrapMode.NoWrap)

    @Slot(int)
    def chooseFontScaling(self, index: int) -> None:
        self.__label.setFontScaling(QTextLabel.FontScaling(index))

    @Slot(str)
    def chooseAlignment(self, name: str) -> None:
        self.__label.setAlignment(_Alignments[name])
        self.__plain.setAlignment(_Alignments[name])

    @Slot()
    def refreshState(self) -> None:
        label = self.__label
        hint, minimum = label.sizeHint(), label.minimumSizeHint()
        self.__state.setText(
            f"Elided: {'yes' if label.isElided() else 'no'} · font {label.effectiveFont().pointSizeF():.1f} pt · "
            f"size {label.width()} × {label.height()} · hint {hint.width()} × {hint.height()} · "
            f"minimum {minimum.width()} × {minimum.height()} (QLabel minimum: "
            f"{self.__plain.minimumSizeHint().width()} × {self.__plain.minimumSizeHint().height()})")


def main() -> None:
    """Lance la démo."""
    app = QApplication(sys.argv)
    demo = _QDemo()
    demo.setWindowTitle("QTextLabel")
    demo.resize(900, 420)
    demo.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
