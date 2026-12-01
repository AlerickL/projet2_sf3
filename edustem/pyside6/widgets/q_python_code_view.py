"""Afficher du code Python, coloré et numéroté, dans une interface Qt.

`QPythonCodeView` affiche un extrait de code Python en lecture seule, avec la coloration
syntaxique et les numéros de ligne. C'est la classe à connaître : elle suffit pour montrer du
code à côté de ce qu'il produit.

`QPythonSyntaxHighlighter` fait la coloration. La vue en crée une pour son document. On ne s'en
sert directement que pour colorer le document d'un autre widget de texte.

Dépendances locales : aucune. Le module n'importe que PySide6 (QtCore, QtGui et QtWidgets).
"""

from __future__ import annotations

import re
from typing import Final, override

from PySide6.QtCore import QRect, QSize, Qt, Slot
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QPainter, QPaintEvent, QResizeEvent, QSyntaxHighlighter, QTextCharFormat, QTextDocument,
)
from PySide6.QtWidgets import QPlainTextEdit, QWidget


class QPythonSyntaxHighlighter(QSyntaxHighlighter):
    """La coloration syntaxique de Python, pour le document d'un widget de texte.

    `QSyntaxHighlighter` est la base que Qt donne à toute coloration : Qt lui confie chaque ligne
    du document à colorer, puis de nouveau chaque ligne qui change. `QPythonSyntaxHighlighter`
    reconnaît dans la ligne les éléments de Python et leur donne une couleur. `QPythonCodeView`
    en crée une pour son document. On l'attache aussi bien au document d'un autre widget de
    texte, par exemple un `QPlainTextEdit` modifiable : ::

        editor = QPlainTextEdit()
        highlighter = QPythonSyntaxHighlighter(editor.document())

    .. rubric:: Ce qui est coloré

    .. list-table::
       :header-rows: 1
       :widths: 30 40 30

       * - Élément
         - Exemple
         - Couleur
       * - Mots-clés et constantes
         - ``def``, ``for``, ``return``, ``await``, ``None``, ``True``
         - ``#569cd6``
       * - Fonctions et types intégrés
         - ``print``, ``len``, ``range``, ``float``, ``list``
         - ``#4ec9b0``
       * - ``self``
         - ``self.x``
         - ``#9cdcfe``, en italique
       * - Nom défini par ``def`` ou ``class``
         - ``def newton``
         - ``#dcdcaa``, en gras
       * - Décorateur
         - ``@override``, ``@functools.cache``
         - ``#dcdcaa``
       * - Nombres
         - ``42``, ``3.14``, ``1e-6``, ``0xff``
         - ``#b5cea8``
       * - Chaînes
         - ``"m/s"``, ``'x'``, ``f"{x}"``, une chaîne à triples guillemets
         - ``#ce9178``
       * - Commentaires
         - ``# en mètres``
         - ``#6a9955``, en italique

    Une chaîne garde sa couleur sur toute sa longueur : un mot-clé ou un ``#`` écrit dans une
    chaîne n'y est pas coloré. De même, des guillemets écrits dans un commentaire ou dans une
    autre chaîne n'ouvrent pas de chaîne. Une chaîne à triples guillemets, doubles ou simples, se
    prolonge sur plusieurs lignes. Les fonctions intégrées reconnues sont ``print``,
    ``len``, ``range``, ``str``, ``int``, ``float``, ``list``, ``dict``, ``set``, ``tuple`` et
    ``round``. Les couleurs sont fixes et pensées pour un fond sombre, celui de `QPythonCodeView`.

    .. rubric:: Limites

    La coloration n'analyse pas le programme. Elle cherche des motifs, ligne par ligne, avec des
    expressions régulières. Cela suffit pour un extrait bien formé, mais quelques cas échappent :

    - ``match`` et ``case`` ne sont des mots-clés qu'en tête d'une instruction : ils ne sont
      colorés qu'au début d'une ligne qui finit par un deux-points ;
    - les expressions entre accolades d'une f-chaîne prennent la couleur de la chaîne ;
    - une chaîne simple, entre ``"`` ou ``'``, s'arrête à la fin de la ligne, même prolongée par
      une barre oblique inverse.

    See Also:
        `QPythonCodeView`, `QSyntaxHighlighter`.
    """

    # Block states: the triple-quoted string still open at the end of a line, if any.
    _Normal, _InTripleString, _InTripleSingleQuotedString = 0, 1, 2

    # Python keywords and built-in functions recognized for syntax highlighting.
    _Keywords: tuple[str, ...] = (
        "def", "class", "return", "if", "elif", "else", "for", "while", "import", "from", "as",
        "with", "in", "not", "and", "or", "is", "None", "True", "False", "pass", "break", "continue",
        "lambda", "try", "except", "finally", "raise", "yield", "global", "nonlocal", "assert", "del",
        "async", "await",
    )
    _Builtins: tuple[str, ...] = (
        "print", "len", "range", "str", "int", "float", "list", "dict", "set", "tuple", "round",
    )

    def __init__(self, document: QTextDocument) -> None:
        """Construit la coloration Python de *document*.

        Le document devient le parent de la coloration : elle vit aussi longtemps que lui.

        Args:
            document: Le document à colorer, par exemple celui que rend `QPlainTextEdit.document`.
        """
        super().__init__(document)

        def formatFor(color: str, *, bold: bool = False, italic: bool = False) -> QTextCharFormat:
            format_ = QTextCharFormat()
            format_.setForeground(QColor(color))
            format_.setFontWeight(QFont.Weight.Bold if bold else QFont.Weight.Normal)
            format_.setFontItalic(italic)
            return format_

        self.__keywordFormat: QTextCharFormat = formatFor(_QDarkTheme.Keyword)
        self.__builtinFormat: QTextCharFormat = formatFor(_QDarkTheme.Builtin)
        self.__selfFormat: QTextCharFormat = formatFor(_QDarkTheme.Self, italic=True)
        self.__stringFormat: QTextCharFormat = formatFor(_QDarkTheme.String)
        self.__commentFormat: QTextCharFormat = formatFor(_QDarkTheme.Comment, italic=True)
        self.__numberFormat: QTextCharFormat = formatFor(_QDarkTheme.Number)
        self.__decoratorFormat: QTextCharFormat = formatFor(_QDarkTheme.Decorator)
        self.__definitionNameFormat: QTextCharFormat = formatFor(_QDarkTheme.Decorator, bold=True)

        self.__keywordPattern: re.Pattern[str] = re.compile(r"\b(" + "|".join(self._Keywords) + r")\b")
        # match and case are keywords only when they start a statement, which ends with a colon.
        self.__softKeywordPattern: re.Pattern[str] = re.compile(
            r"^\s*(match|case)\b(?!\s*[=.,:)\]])(?=.*:\s*(?:#.*)?$)"
        )
        self.__builtinPattern: re.Pattern[str] = re.compile(r"\b(" + "|".join(self._Builtins) + r")\b")
        self.__selfPattern: re.Pattern[str] = re.compile(r"\bself\b")
        self.__numberPattern: re.Pattern[str] = re.compile(
            r"\b0[xX][0-9a-fA-F_]+|\b0[oO][0-7_]+|\b0[bB][01_]+"
            r"|(?:\b\d[\d_]*\.?[\d_]*|(?<![\w.])\.\d[\d_]*)(?:[eE][+-]?\d[\d_]*)?[jJ]?"
        )
        self.__decoratorPattern: re.Pattern[str] = re.compile(r"@\w+(?:\s*\.\s*\w+)*")
        self.__definitionPattern: re.Pattern[str] = re.compile(r"\b(?:def|class)\s+(\w+)")

    @override
    def highlightBlock(self, text: str) -> None:  # noqa: D102 (Qt override)
        for pattern, format_ in (
            (self.__numberPattern, self.__numberFormat),
            (self.__builtinPattern, self.__builtinFormat),
            (self.__keywordPattern, self.__keywordFormat),
            (self.__selfPattern, self.__selfFormat),
            (self.__decoratorPattern, self.__decoratorFormat),
        ):
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), format_)

        for match in self.__softKeywordPattern.finditer(text):
            self.setFormat(match.start(1), match.end(1) - match.start(1), self.__keywordFormat)

        for match in self.__definitionPattern.finditer(text):
            self.setFormat(match.start(1), match.end(1) - match.start(1), self.__definitionNameFormat)

        # Strings are colored after keywords/numbers/etc.: their format overwrites, across their
        # whole span, any false positive found inside (e.g. "self" within a string). The same
        # spans are reused below for the comment: they let a `#` inside a string be skipped
        # instead of mistakenly starting a real comment. Triple-quoted strings come last.
        spans, _ = _scanStrings(text, self.__openQuote())
        for start, end, triple in spans:
            if not triple:
                self.setFormat(start, end - start, self.__stringFormat)

        commentStart = _findCommentStart(text, [(start, end) for start, end, _ in spans])
        if commentStart >= 0:
            self.setFormat(commentStart, len(text) - commentStart, self.__commentFormat)

        self.__highlightTripleQuotedStrings(text)

    def __highlightTripleQuotedStrings(self, text: str) -> None:
        """Colore, dans la ligne *text*, les chaînes à triples guillemets, doubles ou simples.

        Une telle chaîne peut s'étendre sur plusieurs lignes. L'état de la ligne
        (`QSyntaxHighlighter.setCurrentBlockState`) retient qu'une chaîne reste ouverte à sa fin :
        la ligne suivante commence alors dans la chaîne. Des guillemets triples écrits dans un
        commentaire ou dans une chaîne simple n'ouvrent pas de chaîne. Sur toute la chaîne, cette
        couleur remplace celles posées avant elle.

        Args:
            text: La ligne à colorer.
        """
        spans, openQuote = _scanStrings(text, self.__openQuote())
        for start, end, triple in spans:
            if triple:
                self.setFormat(start, end - start, self.__stringFormat)
        states = {None: self._Normal, _TripleDouble: self._InTripleString, _TripleSingle: self._InTripleSingleQuotedString}
        self.setCurrentBlockState(states[openQuote])

    def __openQuote(self) -> str | None:
        """The triple quote of the string still open at the end of the previous line, if any."""
        states = {self._InTripleString: _TripleDouble, self._InTripleSingleQuotedString: _TripleSingle}
        return states.get(self.previousBlockState())


class QPythonCodeView(QPlainTextEdit):
    """Widget qui affiche du code Python, coloré et numéroté, en lecture seule.

    `QPlainTextEdit` affiche du texte brut : ni couleurs, ni numéros de ligne. Pour montrer du
    code, il manque donc l'essentiel. `QPythonCodeView` l'ajoute : la coloration syntaxique de
    Python, une gouttière de numéros de ligne et une police à chasse fixe. On s'en sert comme d'un
    `QPlainTextEdit` : `QPlainTextEdit.setPlainText` donne le code, `QPlainTextEdit.toPlainText`
    le relit. La vue convient aux extraits courts, montrés à côté de ce qu'ils produisent : une
    fonction, une boucle de calcul, un programme de quelques dizaines de lignes.

    .. rubric:: Coloration syntaxique

    La vue confie la coloration à un `QPythonSyntaxHighlighter`, qu'elle crée pour son document.
    Mots-clés, fonctions intégrées, chaînes, nombres, commentaires et décorateurs prennent chacun
    leur couleur, et le nom qui suit ``def`` ou ``class`` passe en gras. La coloration suit chaque
    changement du texte.

    Elle repère des motifs, ligne par ligne, sans analyser le programme. Un extrait bien formé
    s'affiche correctement, mais quelques écritures plus rares échappent à la coloration, comme
    les expressions entre accolades d'une f-chaîne. La page de `QPythonSyntaxHighlighter` donne le
    détail des couleurs et de ces limites.

    .. rubric:: Apparence

    La vue a un thème sombre : texte ``#d4d4d4`` sur fond ``#1e1e1e``, dans une bordure grise aux
    coins arrondis qui la détache d'une fenêtre sombre. Ces couleurs viennent d'une feuille de
    style posée par le constructeur. Elles ne suivent donc pas la palette, et la vue reste sombre
    dans une fenêtre claire. La police est Consolas, en 10 points, ou à défaut la police à chasse
    fixe du système (`QFontDatabase.SystemFont.FixedFont`).

    Les lignes ne sont jamais coupées : une ligne plus large que la vue fait apparaître la barre de
    défilement horizontale. Chaque ligne du programme occupe ainsi une seule ligne à l'écran, en
    face de son numéro.

    .. rubric:: Numéros de ligne

    Une gouttière, à gauche du texte, numérote les lignes à partir de 1. Elle suit le défilement,
    et sa largeur s'adapte au nombre de chiffres du plus grand numéro. Le paramètre
    *showLineNumbers* du constructeur la retire, par exemple pour un extrait de deux ou trois
    lignes. Ce choix est définitif : aucune fonction ne la montre ou ne la cache ensuite.

    .. rubric:: Lecture seule

    L'utilisateur peut sélectionner le code à la souris et le copier, mais pas le modifier.
    ``setReadOnly(False)`` (`QPlainTextEdit.setReadOnly`) rend la vue modifiable, et la coloration
    suit alors la saisie. La vue reste un afficheur : elle n'offre ni indentation automatique, ni
    complétion, et elle n'exécute pas le code.

    See Also:
        `QPythonSyntaxHighlighter`, `QPlainTextEdit`.
    """

    def __init__(self, parent: QWidget | None = None, *, showLineNumbers: bool = True) -> None:
        """Construit une vue de code vide, en lecture seule.

        Comme pour les widgets de Qt, *parent* se donne par position ou par mot-clé.
        *showLineNumbers* se donne seulement par mot-clé.

        Args:
            parent: Le widget parent.
            showLineNumbers: ``True`` pour afficher la gouttière des numéros de ligne.
        """
        super().__init__(parent)
        self.setReadOnly(True)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        font = QFont()
        font.setFamilies(["Consolas", QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()])
        font.setPointSize(10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        self.setFont(font)
        # A visible border: with a dark theme, the window background is as dark as the code
        # and a borderless view would vanish into it.
        self.setStyleSheet(f"QPlainTextEdit {{ background-color: {_QDarkTheme.Background}; "
                           f"color: {_QDarkTheme.Text}; border: 1px solid {_QDarkTheme.Border}; border-radius: 4px; }}")
        self.__highlighter: QPythonSyntaxHighlighter = QPythonSyntaxHighlighter(self.document())

        self.__lineNumberArea: _QLineNumberArea = _QLineNumberArea(self)
        self.__lineNumberArea.setVisible(showLineNumbers)
        self.blockCountChanged.connect(self.__updateLineNumberAreaWidth)
        self.updateRequest.connect(self.__updateLineNumberArea)
        self.__updateLineNumberAreaWidth(0)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: D102 (Qt override)
        super().resizeEvent(event)
        rect = self.contentsRect()
        self.__lineNumberArea.setGeometry(QRect(rect.left(), rect.top(), self.__lineNumberAreaWidth(), rect.height()))

    def __lineNumberAreaWidth(self) -> int:
        """Calcule la largeur de la gouttière des numéros de ligne, en pixels.

        La largeur fait place au plus grand numéro, plus une petite marge. Elle vaut ``0`` quand
        la gouttière est retirée.
        """
        # isHidden(), not isVisible(): isVisible() stays False until the view itself is first
        # shown, which would drop the margin until then.
        if self.__lineNumberArea.isHidden():
            return 0
        digitCount = len(str(max(1, self.blockCount())))
        return 8 + self.fontMetrics().horizontalAdvance("9") * digitCount

    @Slot(int)
    def __updateLineNumberAreaWidth(self, _newBlockCount: int) -> None:
        """Réserve, à gauche du texte, la largeur de la gouttière.

        La largeur suit le nombre de chiffres du plus grand numéro de ligne : une ligne de plus
        peut demander un chiffre de plus.

        Args:
            _newBlockCount: Le nouveau nombre de lignes, inutilisé : la largeur se recalcule.
        """
        self.setViewportMargins(self.__lineNumberAreaWidth(), 0, 0, 0)

    @Slot(QRect, int)
    def __updateLineNumberArea(self, rect: QRect, dy: int) -> None:
        """Garde la gouttière en accord avec une partie de la zone de texte qui défile ou se redessine.

        La gouttière défile avec le texte, ou se redessine sur la hauteur de *rect*. Quand
        *rect* couvre toute la zone visible, la largeur de la gouttière est recalculée.

        Args:
            rect: La partie de la zone de texte à redessiner.
            dy: Le défilement vertical, en pixels, ou ``0`` sans défilement.
        """
        if dy:
            self.__lineNumberArea.scroll(0, dy)
        else:
            self.__lineNumberArea.update(0, rect.y(), self.__lineNumberArea.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.__updateLineNumberAreaWidth(0)

    def __paintLineNumberArea(self, event: QPaintEvent) -> None:
        """Peint les numéros des lignes visibles dans la gouttière.

        La gouttière ne connaît pas la position des lignes : elle délègue sa peinture à la vue.

        Args:
            event: L'événement de peinture de la gouttière, qui donne la zone à peindre.
        """
        painter = QPainter(self.__lineNumberArea)
        painter.fillRect(event.rect(), QColor(_QDarkTheme.Background))
        block = self.firstVisibleBlock()
        blockNumber = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        areaWidth = self.__lineNumberArea.width()
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.setPen(QColor(_QDarkTheme.LineNumber))
                painter.drawText(0, top, areaWidth - 4, self.fontMetrics().height(),
                                  Qt.AlignmentFlag.AlignRight, str(blockNumber + 1))
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            blockNumber += 1

    # -- Reached by their mangled name ---------------------------------------------
    # As in C++, the gutter reaches the view's private members. Python mangles a private name with
    # the class it is written in: outside this class, `__paintLineNumberArea` is
    # `_QPythonCodeView__paintLineNumberArea`. Pyright does not mangle: each line below, a no-op at
    # run time, declares the mangled name to it. Like a friend declaration, the list says who
    # reaches in.

    # By `_QLineNumberArea`.
    _QPythonCodeView__lineNumberAreaWidth = __lineNumberAreaWidth
    _QPythonCodeView__paintLineNumberArea = __paintLineNumberArea


class _QLineNumberArea(QWidget):
    """La gouttière des numéros de ligne d'un `QPythonCodeView`.

    Elle ne peint rien elle-même : elle délègue sa peinture à la vue, car seule la vue connaît la
    position des lignes.
    """

    def __init__(self, codeView: QPythonCodeView) -> None:
        super().__init__(codeView)
        self.__codeView: QPythonCodeView = codeView

    @override
    def sizeHint(self) -> QSize:  # noqa: D102 (Qt override)
        # The gutter is the view's own helper: it uses the view's private members by design.
        return QSize(self.__codeView._QPythonCodeView__lineNumberAreaWidth(), 0)  # pyright: ignore[reportPrivateUsage]

    @override
    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: D102 (Qt override)
        self.__codeView._QPythonCodeView__paintLineNumberArea(event)  # pyright: ignore[reportPrivateUsage]


class _QDarkTheme:
    """Les couleurs fixes du thème sombre : celles de la vue, de sa gouttière et de la coloration."""

    Background: Final[str] = "#1e1e1e"
    Text: Final[str] = "#d4d4d4"
    Border: Final[str] = "#5c6773"
    LineNumber: Final[str] = "#6e7681"
    Keyword: Final[str] = "#569cd6"
    Builtin: Final[str] = "#4ec9b0"
    Self: Final[str] = "#9cdcfe"
    String: Final[str] = "#ce9178"
    Comment: Final[str] = "#6a9955"
    Number: Final[str] = "#b5cea8"
    Decorator: Final[str] = "#dcdcaa"


_TripleDouble: Final[str] = '"""'
_TripleSingle: Final[str] = "'''"
# A comment, or the quotes that open a string, after an optional prefix (r, b, f, u, rb...).
_StringStart: Final[re.Pattern[str]] = re.compile(r"""#|(?:(?<!\w)[rRbBuUfF]{1,2})?("{3}|'{3}|"|')""")


def _scanStrings(text: str, openQuote: str | None) -> tuple[list[tuple[int, int, bool]], str | None]:
    """Les chaînes d'une ligne, lue de gauche à droite jusqu'au commentaire qui la finit.

    Args:
        text: La ligne.
        openQuote: Les guillemets triples de la chaîne encore ouverte au début de la ligne, ou
            ``None``.

    Returns:
        Chaque chaîne (début, fin exclue, vrai si triple), puis les guillemets triples de la
        chaîne encore ouverte à la fin de la ligne, ou ``None``.
    """
    spans: list[tuple[int, int, bool]] = []
    index = 0
    if openQuote is not None:
        end = _closingQuote(text, 0, openQuote)
        if end < 0:
            return [(0, len(text), True)], openQuote
        spans.append((0, end, True))
        index = end
    while (match := _StringStart.search(text, index)) is not None:
        quote = match.group(1)
        if quote is None:                       # a comment: the rest of the line
            break
        end = _closingQuote(text, match.end(), quote)
        triple = len(quote) == 3
        if end < 0:
            spans.append((match.start(), len(text), triple))
            return spans, quote if triple else None
        spans.append((match.start(), end, triple))
        index = end
    return spans, None


def _closingQuote(text: str, index: int, quote: str) -> int:
    """La position qui suit les guillemets *quote* fermant une chaîne, cherchés dès *index*.

    Une barre oblique inverse protège le caractère qui la suit, même dans une chaîne brute.
    Rend ``-1`` si la chaîne ne se ferme pas sur la ligne.
    """
    while index < len(text):
        if text[index] == "\\":
            index += 2
        elif text.startswith(quote, index):
            return index + len(quote)
        else:
            index += 1
    return -1


def _findCommentStart(text: str, stringSpans: list[tuple[int, int]]) -> int:
    """Cherche, dans la ligne *text*, le premier ``#`` qui commence un vrai commentaire.

    Un ``#`` écrit dans une chaîne, comme dans la couleur ``"#2b2b2b"``, ne commence pas un
    commentaire. Il est sauté au profit du ``#`` suivant, s'il y en a un.

    Args:
        text: La ligne à examiner.
        stringSpans: Les chaînes de la ligne, chacune donnée par sa position de début et sa
            position de fin, exclue.

    Returns:
        La position du ``#``, ou ``-1`` si la ligne n'a pas de commentaire.
    """
    index = text.find("#")
    while index >= 0:
        if not any(start <= index < end for start, end in stringSpans):
            return index
        index = text.find("#", index + 1)
    return -1
