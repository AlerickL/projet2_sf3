"""Afficher une mesure qui change souvent, dans un label de taille fixe.

`QMeasureLabel` est un `QLabel` dont la taille ne dépend jamais de son texte : elle se règle sur un
gabarit, le plus long texte attendu. Changer son texte ne relance pas la mise en page de la
fenêtre.

Dépendances locales : `q_text_label` (`QTextLabel.elided`, l'élision à trois points des labels
d'edustem, appliquée à l'identique).
"""

from __future__ import annotations

import numbers
from typing import Final, overload, override

from PySide6.QtCore import QEvent, QLocale, Qt, Slot
from PySide6.QtGui import QFontMetricsF, QHelpEvent
from PySide6.QtWidgets import QLabel, QToolTip, QWidget

from .q_text_label import QTextLabel


class QMeasureLabel(QLabel):
    r"""Label de taille fixe qui affiche une mesure, réglée sur un gabarit.

    Un `QLabel` prend la taille de son texte. Quand ce texte change, sa taille conseillée change
    aussi, et le label demande une nouvelle mise en page à son parent. La demande remonte de
    parent en parent. Dans un `QTabWidget`, elle fait redessiner tout l'onglet. Une mesure
    affichée des dizaines de fois par seconde, comme le temps d'une simulation, coûte alors
    plusieurs millisecondes à chaque changement.

    `QMeasureLabel` a une taille fixe dans les deux sens : sa taille minimale est égale à sa taille
    maximale. Qt ne demande alors aucune mise en page quand le texte change ; seul le label se
    redessine. Une largeur minimale ne suffit pas, ni une politique de taille
    `QSizePolicy.Policy.Fixed` : la demande remonte encore. La taille se calcule à partir d'un
    gabarit (`template`), le plus long texte attendu, comme ``"-0000.000 s"``. Le label prend la
    taille qu'aurait un `QLabel` qui afficherait ce gabarit, marges et retrait compris.

    Le label s'emploie comme un `QLabel` : `setText`, `setNum` et `clear` gardent leur nom et leur
    sens. Il affiche du texte brut, aligné à droite par défaut : les chiffres d'une valeur qui
    change restent en colonne, sans danser. `QLabel.setAlignment` change cet alignement.

    .. rubric:: Gabarit

    Le gabarit se donne au constructeur, ou par `setTemplate`. Il compte un caractère par position
    du plus long texte attendu, signe et unité compris : ``"-0000.000 s"`` convient à un temps
    entre -9999,999 et 9999,999 secondes. Dans la plupart des polices, les chiffres ont tous la
    même largeur ; un ``0`` vaut donc n'importe quel chiffre. Un gabarit écrit avec ``M`` ou
    ``W`` réserve plus de place pour un texte fait de lettres. Plusieurs lignes, séparées par
    ``\n``, donnent un label de plusieurs lignes.

    La taille fixe se recalcule quand ce qui la détermine change : la police (`QEvent.Type.FontChange`),
    le style ou la feuille de style (`QEvent.Type.StyleChange`), la langue
    (`QEvent.Type.LocaleChange`, `QEvent.Type.LanguageChange`), les marges ou le cadre
    (`QEvent.Type.ContentsRectChange`, `setMargin`, `setIndent`), l'écran ou sa densité de pixels
    (`QEvent.Type.ScreenChangeInternal`, `QEvent.Type.DevicePixelRatioChange`). Ces changements
    sont rares : la mise en page qu'ils demandent est voulue. Le label fixe lui-même sa taille
    minimale et sa taille maximale : `QWidget.setFixedSize` ou `QWidget.setMinimumWidth` sont
    remplacés au prochain recalcul. Pour changer sa taille, on change le gabarit.

    Un gabarit vide donne la taille d'un `QLabel` vide : aucun texte n'y tient.

    .. rubric:: Élision

    Un texte plus long que le gabarit ne change jamais la taille du label. Il est élidé à droite,
    par trois points ``...`` comme dans `QTextLabel`, et `isElided` est vrai. Quand le texte est
    élidé et que le label n'a pas d'infobulle à lui (`QWidget.toolTip` vide), son infobulle montre
    le texte complet. `text` rend toujours le texte complet ; `displayedText` rend le texte
    affiché. Chaque ligne du texte est élidée à la largeur de la plus longue ligne du gabarit ; les
    lignes en trop sont coupées par le bas du label.

    Un nombre élidé, comme ``123...``, trompe le lecteur : un texte élidé signale un gabarit trop
    court, qu'on allonge.

    .. rubric:: Mise à jour

    `setText` d'un texte égal au texte actuel ne fait rien. `setNum` écrit le nombre comme
    `QLabel.setNum` : un entier tel quel, un réel avec six chiffres significatifs et un point
    décimal, quelle que soit la langue. Pour une mesure lisible, on écrit plutôt le texte
    soi-même, avec ses décimales et son unité : ::

        label = QMeasureLabel("-0000.000 s")
        label.setText(f"{seconds:.3f} s")

    Une mesure qui change à chaque instant reste coûteuse à redessiner, et illisible au-delà de
    quelques changements par seconde : on la lit sur un minuteur de 4 à 10 Hz (`QTimer`), plutôt
    qu'à chaque nouvelle valeur.

    See Also:
        `QLabel`, `QTextLabel`, `QWidget.setFixedSize`, `QFontMetricsF.horizontalAdvance`.
    """

    @overload
    def __init__(self, parent: QWidget | None = None, /) -> None: ...

    @overload
    def __init__(self, template: str = "", parent: QWidget | None = None) -> None: ...

    def __init__(self, template: str | QWidget | None = "", parent: QWidget | None = None) -> None:
        """Construit un label vide, dont la taille est celle de *template*.

        Comme `QLabel`, le constructeur a deux formes : ``QMeasureLabel(parent)`` et
        ``QMeasureLabel(template, parent)``. Un premier argument qui est un widget, ou ``None``,
        est le parent ; le gabarit est alors vide.

        Args:
            template: Le gabarit, le plus long texte attendu.
            parent: Le widget parent.

        Raises:
            TypeError: Si *template* n'est ni une chaîne ni un widget, ou si le parent est donné
                deux fois.
        """
        if template is None or isinstance(template, QWidget):  # QMeasureLabel(parent), as QLabel(parent)
            if parent is not None:
                raise TypeError("QMeasureLabel(parent) takes the parent alone.")
            template, parent = "", template
        if not isinstance(template, str): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"The template must be a str, got {type(template).__name__}.")
        super().__init__(parent)
        self.__template: str = template
        self.__text: str = ""
        self.__elided: bool = False
        self.__metrics: QFontMetricsF = QFontMetricsF(self.font())
        self.__room: float = 0.0
        self.__lineCount: int = 1
        self.__fitting: bool = False
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.__fitTemplate()

    # ====================================================================== API template

    def template(self) -> str:
        """Le gabarit : le plus long texte attendu, qui donne au label sa taille fixe.

        Par défaut : vide.
        """
        return self.__template

    @Slot(str)
    def setTemplate(self, template: str) -> None:
        """Change le gabarit, puis recalcule la taille fixe du label.

        Le texte affiché est élidé de nouveau à la nouvelle largeur.

        Args:
            template: Le nouveau gabarit.

        Raises:
            TypeError: Si *template* n'est pas une chaîne.
        """
        if not isinstance(template, str): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"The template must be a str, got {type(template).__name__}.")
        if template != self.__template:
            self.__template = template
            self.__fitTemplate()

    # ====================================================================== API content

    @override
    def text(self) -> str:
        """Le texte complet du label, jamais élidé.

        Par défaut : vide.
        """
        return self.__text

    @override
    @Slot(str)
    def setText(self, text: str) -> None:
        """Remplace le texte du label, élidé s'il est plus long que le gabarit.

        La taille du label ne change pas. Un texte égal au texte actuel ne fait rien.

        Args:
            text: Le nouveau texte.

        Raises:
            TypeError: Si *text* n'est pas une chaîne.
        """
        if not isinstance(text, str): # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError(f"The text must be a str, got {type(text).__name__}.")
        if text != self.__text:
            self.__text = text
            self.__display()

    @override
    @Slot(int)
    @Slot(float)
    def setNum(self, number: float) -> None:
        """Affiche *number*, écrit comme `QLabel.setNum` l'écrirait.

        Un entier s'écrit tel quel. Un réel s'écrit avec six chiffres significatifs, en notation
        scientifique au besoin, avec un point décimal quelle que soit la langue.

        Args:
            number: Le nombre, entier ou réel, de Python ou de NumPy.

        Raises:
            TypeError: Si *number* n'est pas un nombre réel.
        """
        if isinstance(number, numbers.Integral):
            self.setText(str(int(number)))
        elif isinstance(number, numbers.Real):
            self.setText(QLocale.c().toString(float(number), "g", 6))
        else:
            raise TypeError(f"The number must be a real number, got {type(number).__name__}.")

    @override
    @Slot()
    def clear(self) -> None:
        """Vide le label, comme ``setText("")``. Sa taille ne change pas."""
        self.setText("")

    # ====================================================================== API display

    def displayedText(self) -> str:
        """Le texte tel qu'il est affiché : le texte complet, ou élidé s'il est plus long que le gabarit."""
        return super().text()

    def isElided(self) -> bool:
        """Vrai si une partie du texte n'est pas affichée : une ligne élidée, ou des lignes en trop."""
        return self.__elided

    # ====================================================================== API margins

    @override
    @Slot(int)
    def setMargin(self, margin: int) -> None:
        """Fixe la marge de `QLabel`, puis recalcule la taille fixe du label.

        Args:
            margin: La marge autour du texte, en pixels.
        """
        super().setMargin(margin)
        self.__fitTemplate()

    @override
    @Slot(int)
    def setIndent(self, indent: int) -> None:
        """Fixe le retrait de `QLabel`, puis recalcule la taille fixe du label.

        Args:
            indent: Le retrait du texte, en pixels, ou ``-1`` pour le retrait par défaut.
        """
        super().setIndent(indent)
        self.__fitTemplate()

    # ====================================================================== events

    @override
    def event(self, event: QEvent) -> bool:
        """Montre le texte complet en infobulle s'il est élidé, et recalcule la taille quand ce qui la règle change."""
        kind = event.type()
        if kind == QEvent.Type.ToolTip and self.__elided and not self.toolTip():
            assert isinstance(event, QHelpEvent)
            QToolTip.showText(event.globalPos(), self.__text, self)
            return True
        handled = super().event(event)
        if kind in _RefitEvents and not self.__fitting:
            self.__fitTemplate()
        return handled

    # ====================================================================== private

    def __fitTemplate(self) -> None:
        """Fixe la taille du label à celle d'un `QLabel` qui afficherait le gabarit, puis réaffiche le texte."""
        self.__fitting = True
        try:
            # QLabel.sizeHint grows to the minimum size: the bounds are released before the measure.
            self.setMinimumSize(0, 0)
            self.setMaximumSize(_WidgetSizeMax, _WidgetSizeMax)
            QLabel.setText(self, self.__template)
            size = self.sizeHint()
            self.__metrics = QFontMetricsF(self.font())
            lines = self.__template.split("\n")
            self.__room = max(self.__metrics.horizontalAdvance(line) for line in lines)
            self.__lineCount = len(lines)
            self.setFixedSize(size)
        finally:
            self.__fitting = False
        self.__display()

    def __display(self) -> None:
        """Affiche le texte, chaque ligne élidée à la largeur du gabarit."""
        lines = self.__text.split("\n")
        elided = len(lines) > self.__lineCount
        shown: list[str] = []
        for line in lines:
            if self.__metrics.horizontalAdvance(line) > self.__room + _WidthTolerance:
                line = QTextLabel.elided(line, self.__metrics, Qt.TextElideMode.ElideRight, self.__room)
                elided = True
            shown.append(line)
        self.__elided = elided
        QLabel.setText(self, "\n".join(shown))


_WidgetSizeMax: Final[int] = (1 << 24) - 1  # QWIDGETSIZE_MAX
_WidthTolerance: Final[float] = 0.01        # pixels: rounding of the advances
_RefitEvents: Final[frozenset[QEvent.Type]] = frozenset({
    QEvent.Type.FontChange, QEvent.Type.StyleChange, QEvent.Type.LocaleChange, QEvent.Type.LanguageChange,
    QEvent.Type.ContentsRectChange, QEvent.Type.ScreenChangeInternal, QEvent.Type.DevicePixelRatioChange,
})
