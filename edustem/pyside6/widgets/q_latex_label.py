"""Afficher des formules mathématiques dans une interface Qt.

`QLatexLabel` affiche une formule écrite en LaTeX, nette à toute taille, comme un `QLabel`
affiche du texte. C'est la classe à connaître : elle suffit pour afficher, mettre en page et
exporter une formule.

Les autres classes du module servent au rendu. `QMathJaxRenderer` est le moteur par défaut, que
`defaultLatexRenderer` partage entre tous les labels. `QAbstractLatexRenderer` est le contrat d'un
moteur, avec `QLatexRenderRequest`, `QLatexRenderResult` et `QLatexRenderClient`. On ne s'en sert
que pour régler le moteur ou en écrire un autre.

Dépendances locales : `core/q_abstract_object.py` (base d'un `QObject`
abstrait, pour `QAbstractLatexRenderer`) et la ressource
`assets/mathjax/tex-svg-full.js` (MathJax 3.2.2, licence Apache 2.0 dans
`assets/mathjax/LICENSE`), à côté de ce fichier. Nécessite PySide6 avec
QtWebEngine et QtSvg.
"""

from __future__ import annotations

import enum
import json
import logging
import math
from abc import abstractmethod
from collections import OrderedDict
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Final, NotRequired, TypedDict, cast, overload, override

import shiboken6
from PySide6.QtCore import (
    Property, QByteArray, QEvent, QMimeData, QObject, QRect, QRectF, QSize, Qt, QTimer, QUrl, Signal,
    Slot,
)
from PySide6.QtGui import QAction, QColor, QPainter, QPaintEvent, QPalette, QPixmap, QShowEvent
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import (
    QWebEngineCertificateError, QWebEnginePage, QWebEngineProfile, QWebEngineSettings, QWebEngineUrlRequestInfo,
    QWebEngineUrlRequestInterceptor,
)
from PySide6.QtWidgets import QApplication, QFileDialog, QSizePolicy, QWidget

from ..core.q_abstract_object import QAbstractObject


class QLatexLabel(QWidget):
    r"""Widget qui affiche une formule mathématique écrite en LaTeX.

    `QLabel` affiche du texte et des images, mais pas de mathématiques : son texte enrichi ne
    connaît ni fractions, ni indices empilés, ni grands opérateurs. `QLatexLabel` comble ce
    manque. Il s'emploie comme un `QLabel` : on le place dans un layout, on lui donne une source,
    et il suit la police, la palette et les marges du widget. La source s'écrit en LaTeX, sans
    délimiteurs ni document : ``\frac{1}{2}`` affiche :math:`\frac{1}{2}`.

    Le rendu passe par MathJax, la bibliothèque de mathématiques du Web, exécutée hors ligne dans
    une page QtWebEngine invisible. MathJax convertit la source en SVG, que le label peint ensuite
    avec QtSvg. La formule reste donc nette à toute taille, et elle s'exporte en SVG ou en
    MathML.

    .. rubric:: Rendu asynchrone

    Le rendu n'est pas immédiat. Le moteur se charge avec le premier label du programme, puis
    convertit les formules une à une. Le label ne bloque donc jamais l'interface : `setLatex`
    enregistre la source, programme le rendu et rend la main aussitôt.

    `renderState` suit chaque source de bout en bout. Un label sans source est à l'état
    `RenderState.Empty`. Une nouvelle source le fait passer à `RenderState.Pending`, puis à
    `RenderState.Ready` quand la formule s'affiche, ou à `RenderState.Error` si elle est
    invalide. Chaque passage émet `renderStateChanged`. Les signaux `renderStarted`,
    `renderFinished` et `renderFailed` marquent aussi le début et la fin de chaque rendu. Pour
    agir sur une formule dès qu'elle est prête, on se connecte à `renderFinished` : ::

        label.renderFinished.connect(lambda: label.saveSvg("formule.svg"))
        label.setLatex(r"e^{i\pi} + 1 = 0")

    Pendant l'attente, le label affiche toujours quelque chose : « … » avant sa toute première
    formule, puis la formule précédente jusqu'à l'arrivée de la nouvelle. Une source qui change
    sans arrêt, comme celle d'un champ de saisie, ne déclenche pas un rendu par frappe. Le label
    demande au plus un rendu par délai `updateInterval`, et seule la source la plus récente est
    rendue. Le résultat d'une source dépassée n'est jamais affiché.

    .. rubric:: Moteur de rendu

    Par défaut, tous les labels partagent le moteur que crée `defaultLatexRenderer` au premier
    appel. Ce moteur, un `QMathJaxRenderer`, exécute MathJax à partir d'une copie livrée avec
    edustem : aucune connexion n'est nécessaire, et aucune donnée ne quitte le programme. Il
    garde en cache les dernières formules rendues, si bien qu'une formule déjà vue s'affiche
    aussitôt.

    `setRenderer` donne un autre moteur au label, par exemple un moteur réglé autrement ou une
    classe dérivée de `QAbstractLatexRenderer`. Le label ne possède jamais son moteur et ne le
    détruit pas. Si le moteur tombe en panne puis redevient prêt, les labels en erreur retentent
    leur rendu d'eux-mêmes.

    .. rubric:: Taille et mise en page

    La taille de la formule suit la taille de la police du label, réglée par `QWidget.setFont`
    ou par une feuille de style. Les symboles, eux, restent ceux de MathJax : seule la taille de
    la police compte. `displayMode` choisit entre les deux styles de LaTeX. Hors texte, le style
    par défaut, les grands opérateurs sont plus grands et leurs bornes se placent au-dessus et
    au-dessous : :math:`\displaystyle\sum_{i=0}^{n} x_i`. En ligne, la formule est plus compacte,
    pour accompagner du texte : :math:`\sum_{i=0}^{n} x_i`. `foregroundColor` fixe la couleur des
    symboles ; par défaut, elle suit la couleur de texte de la palette.

    Dans un layout, le label annonce la taille naturelle de la formule par `sizeHint`, marges
    comprises. Quand le rectangle du label ne convient pas, `scaleMode` décide du sort de la
    formule, toujours sans la déformer : `ScaleMode.Natural` la coupe, `ScaleMode.ShrinkToFit` la
    réduit au besoin, et `ScaleMode.Fit` l'ajuste dans les deux sens. Avec `ScaleMode.Fit`, le
    label règle aussi sa hauteur sur sa largeur (`heightForWidth`), pour garder les proportions.
    `zoomFactor` agrandit la formule déjà rendue, sans nouveau rendu. `alignment` place la
    formule dans son rectangle, au centre par défaut.

    Pour aligner une formule sur le texte d'un `QLabel` voisin, on emploie
    `Qt.AlignmentFlag.AlignBaseline` : la ligne de base de la formule se place alors sur celle
    d'une ligne de texte de la police du label. `ascent`, `descent` et `baselineOffset` donnent
    les mesures en jeu, pour un alignement fait à la main.

    .. rubric:: Formules invalides

    Une source invalide ne produit pas de formule, par exemple une accolade non fermée ou un
    argument manquant, comme dans ``\frac{1}``. Le label passe alors à l'état
    `RenderState.Error`. `errorString` garde le message d'erreur de MathJax, et les signaux
    `renderFailed` et `errorChanged` le transmettent.

    Ce que montre le label dépend de `errorMode`. Avec `ErrorMode.Message`, le défaut, il affiche
    le message dans une couleur d'avertissement. Avec `ErrorMode.Raw`, il affiche la source
    brute, ce qui convient pendant la saisie. Avec `ErrorMode.HideAndReport` ou `ErrorMode.Hide`,
    il se cache, avec ou sans message dans le journal (`logging`) : c'est le choix d'une
    interface terminée, où une formule fautive ne doit pas paraître. `fallbackText` donne le
    texte affiché à la place de la formule.

    Un label caché par son mode d'erreur réapparaît de lui-même dès qu'une formule valide
    s'affiche ou que la source est effacée. Un label caché par `setVisible`, au contraire, reste
    caché : le choix de l'appelant l'emporte toujours.

    .. rubric:: Export

    Une formule affichée, à l'état `RenderState.Ready`, s'exporte sous trois formes.

    .. list-table::
       :header-rows: 1
       :widths: 15 55 30

       * - Forme
         - Contenu
         - Fonctions
       * - LaTeX
         - La source, telle que donnée à `setLatex`.
         - `latex`, `copyLatex`
       * - SVG
         - Un document SVG autonome, sur fond transparent. Les symboles y sont des tracés : aucune
           police n'est à installer. Sa taille est celle du rendu, sans le zoom, et sa couleur est
           celle du rendu, sans la transparence.
         - `svgData`, `saveSvg`, `copySvg`
       * - MathML
         - La structure de la formule dans le langage mathématique du Web, que lisent les
           navigateurs et plusieurs traitements de texte.
         - `mathML`, `copyMathML`

    Hors de l'état `RenderState.Ready`, l'export ne produit rien : `svgData` et `mathML` sont
    vides, `saveSvg` rend ``False`` sans rien écrire, et les copies sont sans effet. `copySvg`
    place le SVG dans le presse-papiers sous deux formats : en image, pour les logiciels de dessin
    et de présentation, et en texte. Le menu contextuel du label offre les mêmes actions sans code
    de plus : copier la source, copier en SVG, copier en MathML et enregistrer en SVG. Seule la
    copie de la source reste offerte quand la formule n'est pas prête.

    See Also:
        `QLabel`, `QAbstractLatexRenderer`, `QMathJaxRenderer`, `defaultLatexRenderer`.
    """

    class RenderState(enum.IntEnum):
        """L'état du rendu de la source courante. Voir `renderState`."""

        Empty = 0
        """Aucune source : le label n'affiche rien."""
        Pending = 1
        """Un rendu est demandé. La dernière formule valide reste affichée en attendant."""
        Ready = 2
        """La formule est affichée et peut s'exporter."""
        Error = 3
        """Le rendu est impossible. Voir `errorMode`."""

    class ScaleMode(enum.IntEnum):
        """Ce que fait le label quand son rectangle ne convient pas à la taille de la formule."""

        Natural = 0
        """La formule garde sa taille naturelle. Ce qui dépasse est coupé."""
        ShrinkToFit = 1
        """La formule rétrécit pour tenir dans le rectangle, sans jamais grandir. Ses proportions sont conservées."""
        Fit = 2
        """La formule grandit ou rétrécit pour remplir le rectangle. Ses proportions sont conservées."""

    class ErrorMode(enum.IntEnum):
        """Ce que montre le label quand le rendu est impossible. Voir `errorMode`."""

        Message = 0
        """Le message d'erreur, précédé de « ⚠ », dans une couleur d'avertissement."""
        Raw = 1
        """La source LaTeX telle quelle, comme un `QLabel`."""
        HideAndReport = 2
        """Le label se cache, et le message est journalisé par le module `logging`."""
        Hide = 3
        """Le label se cache, sans rien journaliser."""

    latexChanged = Signal(str, arguments=["latex"])
    """Émis quand la source change, par `setLatex` ou `clear`.

    Args:
        latex: La nouvelle source, vide après `clear`.
    """
    rendererChanged = Signal(QObject, arguments=["renderer"])
    """Émis quand le label change de moteur.

    Args:
        renderer: Le nouveau moteur, un `QAbstractLatexRenderer`.
    """
    displayModeChanged = Signal(bool, arguments=["display"])
    """Émis quand le style de la formule change. Un nouveau rendu suit.

    Args:
        display: ``True`` pour le style hors texte, ``False`` pour le style en ligne.
    """
    alignmentChanged = Signal(Qt.AlignmentFlag, arguments=["alignment"])
    """Émis quand la position de la formule dans le label change.

    Args:
        alignment: Le nouvel alignement.
    """
    scaleModeChanged = Signal(ScaleMode, arguments=["mode"])
    """Émis quand le mode d'ajustement de la formule change.

    Args:
        mode: Le nouveau mode.
    """
    errorModeChanged = Signal(ErrorMode, arguments=["mode"])
    """Émis quand le traitement des formules invalides change.

    Args:
        mode: Le nouveau mode.
    """
    zoomFactorChanged = Signal(float, arguments=["zoom"])
    """Émis quand le facteur d'agrandissement change.

    Args:
        zoom: Le nouveau facteur, strictement positif.
    """
    updateIntervalChanged = Signal(int, arguments=["milliseconds"])
    """Émis quand le délai minimal entre deux rendus change.

    Args:
        milliseconds: Le nouveau délai, en millisecondes.
    """
    foregroundColorChanged = Signal(QColor, arguments=["color"])
    """Émis quand la couleur de la formule change. Un nouveau rendu suit.

    Args:
        color: La nouvelle couleur, invalide pour suivre la palette.
    """
    renderStateChanged = Signal(RenderState, arguments=["state"])
    """Émis à chaque changement d'état du rendu.

    Args:
        state: Le nouvel état.
    """
    errorChanged = Signal(str, arguments=["message"])
    """Émis quand le message d'erreur change : à un échec, puis à son effacement.

    Args:
        message: Le nouveau message, vide après un rendu réussi ou quand la source est effacée.
    """
    renderStarted = Signal()
    """Émis quand le label soumet une demande de rendu à son moteur."""
    renderFinished = Signal()
    """Émis quand un rendu réussit, une fois la nouvelle formule affichée."""
    renderFailed = Signal(str, arguments=["message"])
    """Émis quand un rendu échoue, quel que soit `errorMode`.

    Args:
        message: Le message d'erreur du moteur.
    """

    # Qt may call setVisible() and changeEvent() during QWidget.__init__, before any instance
    # attribute exists: these class-level defaults keep both overrides safe until then.
    __autoHidden: bool = False
    __initialized: bool = False

    @overload
    def __init__(
        self,
        parent: QWidget | None = None,
        /,
        *,
        renderer: QAbstractLatexRenderer | None = None,
        errorMode: ErrorMode = ErrorMode.Message,
    ) -> None: ...

    @overload
    def __init__(
        self,
        latex: str = "",
        parent: QWidget | None = None,
        *,
        renderer: QAbstractLatexRenderer | None = None,
        errorMode: ErrorMode = ErrorMode.Message,
    ) -> None: ...

    def __init__(
        self,
        latex: str | QWidget | None = "",
        parent: QWidget | None = None,
        *,
        renderer: QAbstractLatexRenderer | None = None,
        errorMode: ErrorMode = ErrorMode.Message,
    ) -> None:
        """Construit un label qui affiche la formule *latex*, ou un label vide quand le parent vient seul.

        Comme `QLabel`, le constructeur a deux formes : ``QLatexLabel(parent)`` et
        ``QLatexLabel(latex, parent)``. Un premier argument qui est un widget, ou ``None``, est
        le parent. *renderer* et *errorMode* se donnent seulement par mot-clé.

        Args:
            latex: La source LaTeX, sans délimiteurs.
            parent: Le widget parent.
            renderer: Le moteur de rendu. Par défaut, le moteur partagé de `defaultLatexRenderer`.
            errorMode: Ce que montre le label quand le rendu est impossible.

        Raises:
            TypeError: Si *latex* n'est ni une chaîne ni un widget, ou si le parent est donné deux fois.
        """
        if latex is None or isinstance(latex, QWidget):  # QLatexLabel(parent), as QLabel(parent)
            if parent is not None:
                raise TypeError("QLatexLabel(parent) prend le parent seul")
            latex, parent = "", latex
        super().__init__(parent)
        self.__latex: str = ""
        self.__display: bool = True
        self.__alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter
        self.__scaleMode: QLatexLabel.ScaleMode = QLatexLabel.ScaleMode.ShrinkToFit
        self.__errorMode: QLatexLabel.ErrorMode = QLatexLabel.ErrorMode(errorMode)
        self.__zoom: float = 1.0
        self.__foreground: QColor = QColor()
        self.__state: QLatexLabel.RenderState = QLatexLabel.RenderState.Empty
        self.__error: str = ""
        self.__revision: int = 0
        self.__renderer: QAbstractLatexRenderer | None = None
        self.__result: QLatexRenderResult | None = None
        self.__svg: QSvgRenderer = QSvgRenderer(self)
        self.__pixmap: QPixmap | None = None
        self.__pixmapKey: tuple[int, int, float] | None = None

        self.__client: QLatexRenderClient = QLatexRenderClient(self)
        self.__client.succeeded.connect(self.__accept)
        self.__client.failed.connect(self.__reject)

        self.__updateTimer: QTimer = QTimer(self)
        self.__updateTimer.setSingleShot(True)
        self.__updateTimer.setInterval(16)
        self.__updateTimer.timeout.connect(self.__submit)

        self.__copyLatexAction: QAction = QAction(self.tr("Copy LaTeX source"), self)
        self.__copySvgAction: QAction = QAction(self.tr("Copy as SVG"), self)
        self.__copyMathMLAction: QAction = QAction(self.tr("Copy as MathML"), self)
        self.__saveSvgAction: QAction = QAction(self.tr("Save as SVG..."), self)
        self.__copyLatexAction.triggered.connect(self.copyLatex)
        self.__copySvgAction.triggered.connect(self.copySvg)
        self.__copyMathMLAction.triggered.connect(self.copyMathML)
        self.__saveSvgAction.triggered.connect(self.__saveSvgInteractively)
        self.addActions([self.__copyLatexAction, self.__copySvgAction, self.__copyMathMLAction,
                         self.__saveSvgAction])
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

        self.setContentsMargins(6, 6, 6, 6)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.__initialized = True
        self.setRenderer(renderer if renderer is not None else defaultLatexRenderer())
        self.setLatex(latex)
        self.__updateActions()

    # ====== API source ======

    def latex(self) -> str:
        """La source LaTeX de la formule, sans délimiteurs.

        Chaque changement de source programme un rendu.

        Par défaut : la source passée au constructeur, vide sinon.
        """
        return self.__latex

    @Slot(str)
    def setLatex(self, latex: str) -> None:
        """Remplace la source et programme son rendu.

        Args:
            latex: La nouvelle source.

        Raises:
            TypeError: Si *latex* n'est pas une chaîne.
        """
        if not isinstance(latex, str):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("latex must be a str")
        if latex == self.__latex:
            return
        self.__latex = latex
        self.setAccessibleName(latex)
        self.__schedule(sourceChanged=True)
        self.latexChanged.emit(latex)

    @Slot()
    def clear(self) -> None:
        """Efface la source. Le label passe à l'état `RenderState.Empty` et n'affiche plus rien."""
        self.setLatex("")

    # ====== API moteur ======

    def renderer(self) -> QAbstractLatexRenderer | None:
        """Le moteur qui rend les formules du label.

        Plusieurs labels peuvent partager un même moteur. Le label ne détruit jamais son moteur :
        un moteur doit vivre au moins aussi longtemps que ses labels.

        Par défaut : le moteur partagé de `defaultLatexRenderer`, sauf si le constructeur en reçoit
        un autre.
        """
        return self.__renderer

    @Slot(QObject)
    def setRenderer(self, renderer: QAbstractLatexRenderer) -> None:
        """Change de moteur et relance le rendu.

        La demande en cours auprès de l'ancien moteur est annulée.

        Args:
            renderer: Le nouveau moteur.

        Raises:
            TypeError: Si *renderer* ne dérive pas de `QAbstractLatexRenderer`.
        """
        if not isinstance(renderer, QAbstractLatexRenderer):  # pyright: ignore[reportUnnecessaryIsInstance]
            raise TypeError("renderer must derive from QAbstractLatexRenderer")
        if renderer is self.__renderer:
            return
        previous = self.__renderer
        if previous is not None and shiboken6.isValid(previous):
            previous.cancel(self.__client)
            previous.readyChanged.disconnect(self.__retryIfReady)
        self.__renderer = renderer
        renderer.readyChanged.connect(self.__retryIfReady)
        self.__schedule(sourceChanged=False)
        self.rendererChanged.emit(renderer)

    # ====== API présentation ======

    def displayMode(self) -> bool:
        r"""Vrai si la formule est rendue hors texte, faux si elle est rendue en ligne.

        Hors texte, les grands symboles (``\sum``, ``\int``) sont plus grands, et leurs bornes se
        placent au-dessus et au-dessous. En ligne, la formule est plus compacte, pour accompagner
        du texte. Changer ce mode relance le rendu.

        Par défaut : ``True``.
        """
        return self.__display

    @Slot(bool)
    def setDisplayMode(self, display: bool) -> None:
        display = bool(display)
        if display != self.__display:
            self.__display = display
            self.__schedule(sourceChanged=False)
            self.displayModeChanged.emit(display)

    def alignment(self) -> Qt.AlignmentFlag:
        """La position de la formule dans le rectangle du label.

        Avec `Qt.AlignmentFlag.AlignBaseline`, la ligne de base de la formule se place sur celle
        de la police du label. Voir la description détaillée, « Géométrie et ligne de base ».

        Par défaut : `Qt.AlignmentFlag.AlignCenter`.
        """
        return self.__alignment

    @Slot(Qt.AlignmentFlag)
    def setAlignment(self, alignment: Qt.AlignmentFlag) -> None:
        alignment = Qt.AlignmentFlag(alignment)
        if alignment != self.__alignment:
            self.__alignment = alignment
            self.updateGeometry()
            self.update()
            self.alignmentChanged.emit(alignment)

    def scaleMode(self) -> QLatexLabel.ScaleMode:
        """Ce que fait le label quand son rectangle ne convient pas à la taille de la formule.

        Par défaut : `ScaleMode.ShrinkToFit`.
        """
        return self.__scaleMode

    @Slot(ScaleMode)
    def setScaleMode(self, mode: QLatexLabel.ScaleMode) -> None:
        """Choisit ce que fait le label quand son rectangle ne convient pas à la formule.

        Args:
            mode: Le nouveau mode.

        Raises:
            ValueError: Si *mode* n'est pas une valeur de `ScaleMode`.
        """
        mode = QLatexLabel.ScaleMode(mode)
        if mode != self.__scaleMode:
            self.__scaleMode = mode
            self.updateGeometry()
            self.update()
            self.scaleModeChanged.emit(mode)

    def zoomFactor(self) -> float:
        """Le facteur d'agrandissement de la formule.

        Le zoom agrandit la formule déjà rendue, sans nouveau rendu. Elle reste nette, car elle
        est vectorielle. Le zoom s'applique avant `scaleMode`.

        Par défaut : ``1.0``.
        """
        return self.__zoom

    @Slot(float)
    def setZoomFactor(self, zoom: float) -> None:
        """Change le facteur d'agrandissement de la formule.

        Args:
            zoom: Le nouveau facteur.

        Raises:
            ValueError: Si *zoom* n'est pas un nombre fini strictement positif.
        """
        zoom = float(zoom)
        if not math.isfinite(zoom) or zoom <= 0:
            raise ValueError("zoom must be finite and strictly positive")
        if zoom != self.__zoom:
            self.__zoom = zoom
            self.updateGeometry()
            self.update()
            self.zoomFactorChanged.emit(zoom)

    def foregroundColor(self) -> QColor:
        """La couleur de la formule.

        Une couleur invalide désigne la couleur de texte de la palette du label : la formule suit
        alors les changements de palette. La transparence est respectée. Changer la couleur
        relance le rendu.

        Par défaut : une couleur invalide.
        """
        return QColor(self.__foreground)

    @Slot(QColor)
    def setForegroundColor(self, color: QColor) -> None:
        color = QColor(color)
        if color != self.__foreground:
            self.__foreground = color
            self.__schedule(sourceChanged=False)
            self.foregroundColorChanged.emit(QColor(color))

    def updateInterval(self) -> int:
        """Le délai minimal entre deux rendus, en millisecondes.

        Des changements rapprochés sont regroupés : le label demande au plus un rendu par délai,
        même sous un flot continu de changements.

        Par défaut : ``16``, soit environ 60 rendus par seconde.
        """
        return self.__updateTimer.interval()

    @Slot(int)
    def setUpdateInterval(self, milliseconds: int) -> None:
        """Change le délai minimal entre deux rendus.

        Args:
            milliseconds: Le nouveau délai, en millisecondes.

        Raises:
            ValueError: Si *milliseconds* est négatif.
        """
        if milliseconds < 0:
            raise ValueError("update interval cannot be negative")
        if milliseconds != self.__updateTimer.interval():
            active = self.__updateTimer.isActive()
            self.__updateTimer.setInterval(milliseconds)
            if active:
                self.__updateTimer.start()
            self.updateIntervalChanged.emit(milliseconds)

    # ====== API rendu impossible ======

    def errorMode(self) -> QLatexLabel.ErrorMode:
        """Ce que montre le label quand le rendu est impossible.

        Par défaut : `ErrorMode.Message`, sauf si le constructeur reçoit un autre mode.
        """
        return self.__errorMode

    @Slot(ErrorMode)
    def setErrorMode(self, mode: QLatexLabel.ErrorMode) -> None:
        """Choisit ce que montre le label quand le rendu est impossible.

        Si le label est déjà en erreur, le nouveau mode s'applique tout de suite. Avec
        `ErrorMode.HideAndReport`, le message est alors journalisé.

        Args:
            mode: Le nouveau mode.

        Raises:
            ValueError: Si *mode* n'est pas une valeur de `ErrorMode`.
        """
        mode = QLatexLabel.ErrorMode(mode)
        if mode != self.__errorMode:
            self.__errorMode = mode
            if self.__state == QLatexLabel.RenderState.Error:
                self.__presentError(report=True)
            self.errorModeChanged.emit(mode)

    def fallbackText(self) -> str:
        """Le texte affiché à la place de la formule quand le rendu est impossible.

        C'est le message d'erreur, précédé de « ⚠ », avec `ErrorMode.Message`, et la source avec
        `ErrorMode.Raw`. La chaîne est vide hors de l'état `RenderState.Error`, et avec les modes
        qui cachent le label.
        """
        if self.__state != QLatexLabel.RenderState.Error:
            return ""
        match self.__errorMode:
            case QLatexLabel.ErrorMode.Message:
                return self.tr("⚠ {0}").format(self.__error)
            case QLatexLabel.ErrorMode.Raw:
                return self.__latex
            case QLatexLabel.ErrorMode.HideAndReport | QLatexLabel.ErrorMode.Hide:
                return ""

    # ====== API état et export ======

    def renderState(self) -> QLatexLabel.RenderState:
        """L'état du rendu de la source courante.

        Un nouveau label sans source est à l'état `RenderState.Empty`.
        """
        return self.__state

    def errorString(self) -> str:
        """Le message du dernier rendu impossible.

        La chaîne est vide après un rendu réussi, ou quand la source est effacée.
        """
        return self.__error

    def svgData(self) -> bytes:
        """Le document SVG autonome de la formule affichée.

        Les octets sont vides hors de l'état `RenderState.Ready`.
        """
        if self.__state == QLatexLabel.RenderState.Ready and self.__result is not None:
            return self.__result.svg
        return b""

    def mathML(self) -> str:
        """Le MathML de la formule affichée.

        La chaîne est vide hors de l'état `RenderState.Ready`.
        """
        if self.__state == QLatexLabel.RenderState.Ready and self.__result is not None:
            return self.__result.mathml
        return ""

    @Slot(str)
    def saveSvg(self, filename: str | Path) -> bool:
        """Enregistre le SVG de la formule affichée.

        Args:
            filename: Le chemin du fichier à écrire.

        Returns:
            ``True`` si le fichier est écrit, ``False`` si aucune formule n'est prête. Rien n'est
            alors écrit.

        Raises:
            OSError: Si l'écriture du fichier échoue.
        """
        data = self.svgData()
        if not data:
            return False
        Path(filename).write_bytes(data)
        return True

    @Slot()
    def copyLatex(self) -> None:
        """Copie la source LaTeX dans le presse-papiers."""
        QApplication.clipboard().setText(self.__latex)

    @Slot()
    def copySvg(self) -> None:
        """Copie le SVG de la formule dans le presse-papiers.

        Le SVG est offert sous deux formes : en image (``image/svg+xml``) et en texte. Sans effet
        hors de l'état `RenderState.Ready`.
        """
        data = self.svgData()
        if not data:
            return
        mime = QMimeData()
        mime.setData("image/svg+xml", QByteArray(data))
        mime.setText(data.decode("utf-8"))
        QApplication.clipboard().setMimeData(mime)

    @Slot()
    def copyMathML(self) -> None:
        """Copie le MathML de la formule dans le presse-papiers.

        Sans effet hors de l'état `RenderState.Ready`.
        """
        if mathml := self.mathML():
            QApplication.clipboard().setText(mathml)

    @Slot()
    def refresh(self) -> None:
        """Redemande le rendu de la source courante. Le moteur peut y répondre depuis son cache."""
        self.__schedule(sourceChanged=False)

    # ====== API géométrie ======

    def ascent(self) -> float:
        """La hauteur de la formule au-dessus de sa ligne de base, en pixels, zoom compris.

        Vaut ``0.0`` sans formule affichée.
        """
        return self.__result.ascent * self.__zoom if self.__result is not None else 0.0

    def descent(self) -> float:
        """La hauteur de la formule au-dessous de sa ligne de base, en pixels, zoom compris.

        Vaut ``0.0`` sans formule affichée.
        """
        if self.__result is None:
            return 0.0
        return (self.__result.height - self.__result.ascent) * self.__zoom

    def baselineOffset(self) -> int:
        """La position verticale de la ligne de base de la formule, dans le widget.

        Returns:
            La coordonnée y en pixels, telle que la formule est peinte, ou ``-1`` sans formule.
        """
        result = self.__result
        placement = self.__placement()
        if result is None or placement is None:
            return -1
        rect, scale = placement
        return round(rect.top() + result.ascent * self.__zoom * scale)

    @override
    def sizeHint(self) -> QSize:
        """La taille naturelle de la formule, zoom et marges compris.

        Avec `Qt.AlignmentFlag.AlignBaseline`, la hauteur réserve aussi la place d'une ligne de
        texte de la police du label. Sans formule, c'est la taille du texte affiché à sa place.
        """
        margins = self.contentsMargins()
        extra = QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        if self.__result is not None:
            width = math.ceil(self.__result.width * self.__zoom)
            if self.__alignment & Qt.AlignmentFlag.AlignBaseline:
                metrics = self.fontMetrics()
                height = math.ceil(max(self.ascent(), metrics.ascent()) + max(self.descent(), metrics.descent()))
            else:
                height = math.ceil(self.__result.height * self.__zoom)
            size = QSize(width, height)
        elif text := self.__fallbackOrPending():
            size = self.fontMetrics().boundingRect(
                QRect(0, 0, self._MessageWidthHint, 2000), self.__textFlags(), text).size()
        else:
            size = QSize(self._EmptyWidthHint, self.fontMetrics().height())
        return size + extra

    @override
    def minimumSizeHint(self) -> QSize:
        """La plus petite taille utile du label.

        Avec `ScaleMode.Natural`, c'est `sizeHint`, car la formule ne rétrécit pas. Avec les autres
        modes, c'est une petite taille fixe, car la formule rétrécit pour tenir.
        """
        if self.__scaleMode == QLatexLabel.ScaleMode.Natural:
            return self.sizeHint()
        margins = self.contentsMargins()
        return QSize(margins.left() + margins.right() + self._MinimumContent,
                     margins.top() + margins.bottom() + self._MinimumContent)

    @override
    def hasHeightForWidth(self) -> bool:
        """Vrai avec `ScaleMode.Fit` quand une formule est affichée.

        La hauteur du label suit alors sa largeur, pour garder les proportions de la formule dans
        un layout.
        """
        return self.__scaleMode == QLatexLabel.ScaleMode.Fit and self.__result is not None

    @override
    def heightForWidth(self, width: int) -> int:
        """La hauteur qui garde les proportions de la formule pour la largeur *width*."""
        result = self.__result
        if result is None or not self.hasHeightForWidth():
            return super().heightForWidth(width)
        margins = self.contentsMargins()
        available = max(0, width - margins.left() - margins.right())
        return margins.top() + margins.bottom() + math.ceil(available * result.height / result.width)

    # ====== Événements Qt ======

    @override
    def setVisible(self, visible: bool) -> None:
        """Montre ou cache le label, par choix de l'appelant.

        Ce choix l'emporte sur `errorMode` : un label caché ainsi ne réapparaît jamais de lui-même.
        """
        # An explicit choice by the caller always wins over automatic hiding.
        self.__autoHidden = False
        super().setVisible(visible)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        # A label in error shown for the first time must hide again. The context object cancels
        # the call if the label is destroyed first.
        if self.__state == QLatexLabel.RenderState.Error and self.__errorMode in self._HidingModes:
            QTimer.singleShot(0, self, lambda: self.__presentError(report=False))

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if not self.__initialized:
            return
        eventType = event.type()
        if eventType in (QEvent.Type.FontChange, QEvent.Type.ApplicationFontChange):
            self.__schedule(sourceChanged=False)
            self.updateGeometry()
        elif eventType in (QEvent.Type.PaletteChange, QEvent.Type.ApplicationPaletteChange):
            if not self.__foreground.isValid():
                self.__schedule(sourceChanged=False)
            self.update()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.contentsRect())
        painter.setClipRect(area)
        placement = self.__placement()
        if placement is None:
            self.__paintFallback(painter, area)
            return
        rect, _scale = placement
        painter.setOpacity(self.__effectiveColor().alphaF())
        painter.drawPixmap(rect.topLeft(), self.__formulaPixmap(rect.width(), rect.height()))

    # ====== Propriétés Qt ======

    latexSource = Property(str, latex, setLatex, notify=latexChanged)
    mathDisplayMode = Property(bool, displayMode, setDisplayMode, notify=displayModeChanged)
    mathAlignment = Property(Qt.AlignmentFlag, alignment, setAlignment, notify=alignmentChanged)
    mathScaleMode = Property(int, scaleMode, setScaleMode, notify=scaleModeChanged)
    mathErrorMode = Property(int, errorMode, setErrorMode, notify=errorModeChanged)
    mathZoomFactor = Property(float, zoomFactor, setZoomFactor, notify=zoomFactorChanged)
    mathForeground = Property(QColor, foregroundColor, setForegroundColor, notify=foregroundColorChanged)
    renderInterval = Property(int, updateInterval, setUpdateInterval, notify=updateIntervalChanged)

    # ====== Privé ======

    _HidingModes: Final[frozenset[QLatexLabel.ErrorMode]] = frozenset({ErrorMode.HideAndReport, ErrorMode.Hide})
    _MessageWidthHint: Final[int] = 400  # reference width of the fallback text, for sizeHint()
    _EmptyWidthHint: Final[int] = 80
    _MinimumContent: Final[int] = 12

    def __setState(self, state: QLatexLabel.RenderState) -> None:
        if state != self.__state:
            self.__state = state
            self.__updateActions()
            self.renderStateChanged.emit(state)

    def __setError(self, message: str) -> None:
        if message != self.__error:
            self.__error = message
            self.errorChanged.emit(message)

    def __updateActions(self) -> None:
        ready = self.__state == QLatexLabel.RenderState.Ready
        self.__copyLatexAction.setEnabled(bool(self.__latex))
        for action in (self.__copySvgAction, self.__copyMathMLAction, self.__saveSvgAction):
            action.setEnabled(ready)

    def __schedule(self, *, sourceChanged: bool) -> None:
        """Programme un rendu. Seul un changement de source fait quitter l'état `Ready`."""
        self.__revision += 1
        if self.__renderer is not None:
            self.__renderer.cancel(self.__client)
        if not self.__latex.strip():
            self.__updateTimer.stop()
            self.__result = None
            self.__pixmap = None
            self.__setError("")
            self.__setAutoHidden(False)
            self.__setState(QLatexLabel.RenderState.Empty)
            self.updateGeometry()
        else:
            if sourceChanged or self.__state != QLatexLabel.RenderState.Ready:
                self.__setError("")
                self.__setState(QLatexLabel.RenderState.Pending)
            # Throttle, not debounce: under a continuous stream of changes, never postpone forever.
            if not self.__updateTimer.isActive():
                self.__updateTimer.start()
        self.__updateActions()
        self.update()

    @Slot()
    def __submit(self) -> None:
        if not self.__latex.strip() or self.__renderer is None:
            return
        pixels = float(self.font().pixelSize())
        if pixels <= 0:
            pixels = self.font().pointSizeF() * self.logicalDpiY() / 72.0
        # The engine receives an opaque #rrggbb color: the alpha is applied when painting.
        request = QLatexRenderRequest(self.__latex, self.__display, max(1.0, pixels), self.__effectiveColor().name())
        self.__renderer.submit(self.__client, self.__revision, request)
        self.renderStarted.emit()

    def __effectiveColor(self) -> QColor:
        if self.__foreground.isValid():
            return QColor(self.__foreground)
        return self.palette().color(QPalette.ColorRole.WindowText)

    @Slot(int, object)
    def __accept(self, revision: int, result: QLatexRenderResult) -> None:
        if revision != self.__revision:
            return
        if not self.__svg.load(QByteArray(result.svg)):
            self.__reject(revision, self.tr("The SVG produced is not accepted by Qt"))
            return
        self.__result = result
        self.__pixmap = None
        self.__setError("")
        self.__setAutoHidden(False)
        self.__setState(QLatexLabel.RenderState.Ready)
        self.updateGeometry()
        self.update()
        self.renderFinished.emit()

    @Slot(int, str)
    def __reject(self, revision: int, message: str) -> None:
        if revision != self.__revision:
            return
        self.__result = None
        self.__pixmap = None
        self.__setError(message)
        self.__setState(QLatexLabel.RenderState.Error)
        self.__presentError(report=True)
        self.renderFailed.emit(message)

    @Slot(bool)
    def __retryIfReady(self, ready: bool) -> None:
        if ready and self.__state == QLatexLabel.RenderState.Error:
            self.__schedule(sourceChanged=False)

    def __presentError(self, *, report: bool) -> None:
        """Applique `errorMode()` à l'état d'erreur courant."""
        self.__setAutoHidden(self.__errorMode in self._HidingModes)
        if report and self.__errorMode == QLatexLabel.ErrorMode.HideAndReport:
            _Log.warning("QLatexLabel: %s (source: %s)", self.__error, self.__latex)
        self.updateGeometry()
        self.update()

    def __setAutoHidden(self, hidden: bool) -> None:
        """Cache le label à cause d'une erreur, ou lui rend la visibilité que ce mécanisme lui a retirée."""
        if hidden:
            if not self.__autoHidden and not self.isHidden():
                self.__autoHidden = True
                super().setVisible(False)
        elif self.__autoHidden:
            self.__autoHidden = False
            super().setVisible(True)

    @Slot()
    def __saveSvgInteractively(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(self, self.tr("Save formula"), "formula.svg",
                                                  self.tr("SVG images (*.svg)"))
        if filename:
            self.saveSvg(filename)

    def __textFlags(self) -> int:
        horizontal = self.__alignment & Qt.AlignmentFlag.AlignHorizontal_Mask
        vertical = self.__alignment & (Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignBottom
                                       | Qt.AlignmentFlag.AlignVCenter)
        return int(horizontal.value | (vertical.value or Qt.AlignmentFlag.AlignTop.value)
                   | Qt.TextFlag.TextWordWrap.value)

    def __fallbackOrPending(self) -> str:
        if self.__state == QLatexLabel.RenderState.Pending and self.__result is None:
            return self.tr("…")
        return self.fallbackText()

    def __placement(self) -> tuple[QRectF, float] | None:
        """Le rectangle où peindre la formule, et l'échelle appliquée ; `None` sans formule."""
        if self.__result is None:
            return None
        area = QRectF(self.contentsRect())
        width = self.__result.width * self.__zoom
        height = self.__result.height * self.__zoom
        if width <= 0 or height <= 0 or area.isEmpty():
            return None
        scale = 1.0
        if self.__scaleMode != QLatexLabel.ScaleMode.Natural:
            scale = min(area.width() / width, area.height() / height)
            if self.__scaleMode == QLatexLabel.ScaleMode.ShrinkToFit:
                scale = min(1.0, scale)
        width, height = width * scale, height * scale
        x, y = area.x(), area.y()
        if self.__alignment & Qt.AlignmentFlag.AlignRight:
            x += area.width() - width
        elif self.__alignment & Qt.AlignmentFlag.AlignHCenter:
            x += (area.width() - width) / 2
        if self.__alignment & Qt.AlignmentFlag.AlignBaseline:
            baseline = max(float(self.fontMetrics().ascent()), self.__result.ascent * self.__zoom * scale)
            y += baseline - self.__result.ascent * self.__zoom * scale
        elif self.__alignment & Qt.AlignmentFlag.AlignBottom:
            y += area.height() - height
        elif self.__alignment & Qt.AlignmentFlag.AlignVCenter:
            y += (area.height() - height) / 2
        return QRectF(x, y, width, height), scale

    def __formulaPixmap(self, width: float, height: float) -> QPixmap:
        """La formule rendue à cette taille, mise en cache au rapport de pixels de l'écran."""
        ratio = self.devicePixelRatioF()
        key = (round(width * ratio), round(height * ratio), ratio)
        if self.__pixmap is None or self.__pixmapKey != key:
            pixmap = QPixmap(max(1, key[0]), max(1, key[1]))
            pixmap.setDevicePixelRatio(ratio)
            pixmap.fill(Qt.GlobalColor.transparent)
            with QPainter(pixmap) as painter:
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                self.__svg.render(painter, QRectF(0, 0, key[0] / ratio, key[1] / ratio))
            self.__pixmap, self.__pixmapKey = pixmap, key
        return self.__pixmap

    def __warningColor(self) -> QColor:
        light = self.palette().color(QPalette.ColorRole.Window).lightness() > 128
        return QColor("#c62828") if light else QColor("#ef9a9a")

    def __paintFallback(self, painter: QPainter, area: QRectF) -> None:
        """Ce qui remplace la formule : l'attente, le message d'erreur ou la source."""
        if self.__state == QLatexLabel.RenderState.Pending:
            painter.setPen(self.palette().color(QPalette.ColorRole.WindowText))
            painter.drawText(area, Qt.AlignmentFlag.AlignCenter, self.tr("…"))
            return
        text = self.fallbackText()
        if not text:
            return
        painter.setPen(self.__warningColor() if self.__errorMode == QLatexLabel.ErrorMode.Message
                       else self.palette().color(QPalette.ColorRole.WindowText))
        painter.drawText(area, self.__textFlags(), text)


@dataclass(frozen=True, slots=True)
class QLatexRenderRequest:
    """Une demande de rendu : la source LaTeX et les paramètres qui fixent son apparence.

    `QLatexLabel` en compose une à chaque rendu et la soumet à son moteur par
    `QAbstractLatexRenderer.submit`. La demande est immuable et sert de clé : deux demandes égales
    donnent la même formule, ce qui permet à un moteur de garder ses résultats en cache.
    """

    latex: str
    """La source LaTeX, sans délimiteurs."""
    display: bool = True
    """``True`` pour le style hors texte, ``False`` pour le style en ligne."""
    fontPixels: float = 20.0
    """La taille de la police, en pixels : la hauteur d'un em."""
    color: str = "#000000"
    """La couleur des symboles, au format ``#rrggbb``, sans transparence."""


@dataclass(frozen=True, slots=True)
class QLatexRenderResult:
    """Le résultat d'un rendu réussi : la formule en SVG, avec ses mesures.

    Un moteur le livre par le signal `QLatexRenderClient.succeeded`. Les mesures sont en pixels, à
    la taille de police demandée, sans zoom. `QLatexLabel` s'en sert pour peindre la formule, la
    placer sur sa ligne de base et l'exporter.
    """

    svg: bytes
    """Le document SVG autonome, encodé en UTF-8. Il doit être lisible par QtSvg."""
    width: float
    """La largeur de la formule, en pixels."""
    height: float
    """La hauteur de la formule, en pixels."""
    ascent: float = 0.0
    """La distance entre le haut de la formule et sa ligne de base, en pixels."""
    mathml: str = ""
    """La même formule en MathML, ou une chaîne vide si le moteur ne le fournit pas."""


class QLatexRenderClient(QObject):
    """Le jeton par lequel un moteur répond à un demandeur, et à lui seul.

    Chaque `QLatexLabel` possède le sien et le joint à chacune de ses demandes. Le moteur répond
    par les signaux de ce jeton, jamais par une diffusion à tous les labels. Quand le jeton est
    détruit, avec son label, le moteur oublie ses demandes.
    """

    succeeded = Signal(int, object, arguments=["revision", "result"])
    """Émis quand un rendu demandé avec ce jeton réussit.

    Args:
        revision: Le numéro de révision joint à la demande.
        result: Le résultat, un `QLatexRenderResult`.
    """
    failed = Signal(int, str, arguments=["revision", "message"])
    """Émis quand un rendu demandé avec ce jeton échoue.

    Args:
        revision: Le numéro de révision joint à la demande.
        message: Le message d'erreur.
    """


class QAbstractLatexRenderer(QAbstractObject):
    """Le contrat d'un moteur de rendu LaTeX : tout moteur qu'accepte `QLatexLabel` en dérive.

    Le label ne connaît pas MathJax : il parle à son moteur par ce contrat. Pour rendre les
    formules autrement, par exemple avec un autre programme, on dérive cette classe et on donne le
    nouveau moteur au label par `QLatexLabel.setRenderer`. Le moteur par défaut,
    `QMathJaxRenderer`, en est l'exemple complet.

    .. rubric:: Ce qu'une classe dérivée doit faire

    Une classe dérivée implémente `submit` et `cancel`. `submit` reçoit une demande
    (`QLatexRenderRequest`), le jeton du demandeur (`QLatexRenderClient`) et un numéro de
    révision. Le moteur rend la formule, puis répond par `_deliverSuccess` ou `_deliverFailure`
    en rappelant ce numéro : le label ignore toute réponse à une révision dépassée. La réponse
    doit toujours venir plus tard, de la boucle d'événements, et jamais de `submit` lui-même.
    `cancel` oublie les demandes en attente d'un jeton.

    .. rubric:: Moteur avec temps de chargement

    Par défaut, un moteur est prêt dès sa création. Un moteur qui doit d'abord se charger
    redéfinit `isReady` et émet `readyChanged` quand il devient prêt ou cesse de l'être. Un label
    en erreur retente alors son rendu de lui-même.

    Le moteur appartient à l'application : un label ne le détruit jamais, même quand il en change.

    See Also:
        `QMathJaxRenderer`, `QLatexLabel.setRenderer`.
    """

    readyChanged = Signal(bool, arguments=["ready"])
    """Émis quand le moteur devient prêt, ou cesse de l'être.

    Args:
        ready: ``True`` si le moteur peut rendre dès maintenant.
    """

    @abstractmethod
    def submit(self, client: QLatexRenderClient, revision: int, request: QLatexRenderRequest) -> None:
        """Demande le rendu de *request* pour le demandeur *client*.

        La réponse vient plus tard, par `_deliverSuccess` ou `_deliverFailure`, avec le même
        numéro de révision.

        Args:
            client: Le jeton du demandeur, à qui répondre.
            revision: Le numéro de la demande, rappelé dans la réponse.
            request: La source et les paramètres du rendu.
        """

    @abstractmethod
    def cancel(self, client: QLatexRenderClient) -> None:
        """Oublie les demandes en attente de *client* : aucune ne recevra de réponse.

        Args:
            client: Le jeton du demandeur.
        """

    def isReady(self) -> bool:
        """Vrai si le moteur peut rendre dès maintenant.

        Un moteur qui a un temps de chargement redéfinit cette fonction, et émet `readyChanged`
        à chaque changement.

        Par défaut : ``True``.
        """
        return True

    def _deliverSuccess(self, client: QLatexRenderClient, revision: int, result: QLatexRenderResult) -> None:
        """Livre un résultat à *client*, par son signal `QLatexRenderClient.succeeded`.

        Un jeton déjà détruit est ignoré, sans erreur.

        Args:
            client: Le jeton du demandeur.
            revision: Le numéro de la demande.
            result: Le résultat du rendu.
        """
        if shiboken6.isValid(client):
            client.succeeded.emit(revision, result)

    def _deliverFailure(self, client: QLatexRenderClient, revision: int, message: str) -> None:
        """Livre un échec à *client*, par son signal `QLatexRenderClient.failed`.

        Un jeton déjà détruit est ignoré, sans erreur.

        Args:
            client: Le jeton du demandeur.
            revision: Le numéro de la demande.
            message: Le message d'erreur.
        """
        if shiboken6.isValid(client):
            client.failed.emit(revision, message)


class QMathJaxRenderer(QAbstractLatexRenderer):
    """Le moteur de rendu par défaut : MathJax, exécuté dans une page QtWebEngine invisible.

    MathJax est la bibliothèque qui affiche les mathématiques sur le Web. Ce moteur l'exécute dans
    une page web cachée, sans serveur ni Node.js. Il lui fait convertir chaque source LaTeX en un
    SVG autonome, lisible par QtSvg, et en MathML. Un seul moteur suffit à tout le programme :
    `defaultLatexRenderer` le crée au premier besoin, et tous les labels le partagent.

    .. rubric:: Hors ligne par défaut

    Avec `Source.Local`, le défaut, le moteur charge la copie de MathJax livrée avec edustem
    (version 3.2.2) et bloque tout accès réseau : aucune donnée ne quitte le programme. Le
    paramètre *localPath* du constructeur désigne une autre copie du fichier ``tex-svg-full.js``.
    Avec `Source.Cdn`, le moteur télécharge MathJax depuis le site jsDelivr, et seulement depuis
    lui.

    .. rubric:: File d'attente et cache

    Le moteur fait une conversion à la fois. Il garde au plus une demande en attente par
    demandeur : une nouvelle demande remplace la précédente, et le résultat d'une demande
    dépassée n'est jamais livré. Les résultats vont dans un cache, borné à la fois en nombre de
    formules et en volume de SVG (paramètres *cacheEntries* et *cacheBytes* du constructeur). Une
    formule déjà rendue, à la même taille et dans la même couleur, revient donc sans nouvelle
    conversion. `cacheEntryCount`, `cacheByteCount` et `conversionCount` mesurent le cache et son
    effet, et `clearCache` le vide.

    .. rubric:: Pannes et fermeture

    Le chargement de MathJax et chaque conversion ont un délai maximal, `timeout`. Un délai
    dépassé, un script introuvable ou une réponse invalide met le moteur en panne : il émet
    `engineFailed`, `errorString` garde le message, et toutes les demandes échouent jusqu'à
    `reload`. Si le processus de QtWebEngine s'interrompt, le moteur se recharge une fois de
    lui-même.

    QtWebEngine doit être libéré avant l'application. Il faut donc appeler `close` avant la fin
    du programme, par exemple en le reliant au signal `QCoreApplication.aboutToQuit`.
    `defaultLatexRenderer` le fait pour le moteur partagé. Une fois fermé, le moteur refuse toute
    demande.

    See Also:
        `QLatexLabel`, `QAbstractLatexRenderer`.
    """

    class Source(enum.Enum):
        """La provenance du script MathJax."""

        Local = "local"
        """La copie livrée avec edustem, ou celle de *localPath*. Aucun accès réseau."""
        Cdn = "cdn"
        """Le site jsDelivr, par Internet. Seul ce site est autorisé."""

    engineFailed = Signal(str, arguments=["message"])
    """Émis quand le moteur tombe en panne. Toutes les demandes en cours échouent avec ce message.

    Args:
        message: La cause de la panne.
    """

    def __init__(
        self,
        parent: QObject | None = None,
        *,
        source: QMathJaxRenderer.Source = Source.Local,
        localPath: str | Path | None = None,
        timeoutMs: int = 15000,
        cacheEntries: int = 128,
        cacheBytes: int = 8 * 1024 * 1024,
    ) -> None:
        """Construit un moteur. Le chargement de MathJax commence dès le retour à la boucle d'événements.

        Le moteur n'est prêt qu'une fois MathJax chargé, ce que `readyChanged` annonce. Les
        demandes reçues entre-temps attendent leur tour.

        Args:
            parent: L'objet parent.
            source: La provenance du script MathJax.
            localPath: Une autre copie de ``tex-svg-full.js``, avec `Source.Local`. Par défaut,
                celle livrée avec edustem.
            timeoutMs: Le délai maximal du chargement et de chaque conversion, en millisecondes.
            cacheEntries: Le nombre maximal de formules en cache ; ``0`` désactive le cache.
            cacheBytes: Le volume maximal de SVG en cache, en octets.

        Raises:
            ValueError: Si *source* n'est pas une valeur de `Source`, ou si un délai ou une limite
                de cache est invalide.
        """
        super().__init__(parent)
        self.__source: QMathJaxRenderer.Source = QMathJaxRenderer.Source(source)
        if timeoutMs <= 0 or cacheEntries < 0 or cacheBytes < 0:
            raise ValueError("invalid timeout or cache limits")
        self.__path: Path = Path(localPath or DefaultMathJaxScript).resolve()
        self.__ready: bool = False
        self.__error: str = ""
        self.__closed: bool = False
        self.__generation: int = 0
        self.__ticket: int = 0
        self.__conversions: int = 0
        self.__reloadedAfterCrash: bool = False
        self.__active: QMathJaxRenderer._ActiveJob | None = None
        self.__pending: OrderedDict[QLatexRenderClient, tuple[int, QLatexRenderRequest]] = OrderedDict()
        self.__latest: dict[QLatexRenderClient, int] = {}
        self.__cache: OrderedDict[QLatexRenderRequest, QLatexRenderResult] = OrderedDict()
        self.__cacheBytes: int = 0
        self.__maxEntries: int = cacheEntries
        self.__maxBytes: int = cacheBytes
        self.__page: QWebEnginePage | None = None
        self.__profile: QWebEngineProfile = QWebEngineProfile(self)  # off the record
        self.__policy: QMathJaxRenderer._NetworkPolicy = QMathJaxRenderer._NetworkPolicy(
            self.__source == QMathJaxRenderer.Source.Local, self.__profile)
        self.__profile.setUrlRequestInterceptor(self.__policy)
        self.__timeout: QTimer = QTimer(self)
        self.__timeout.setSingleShot(True)
        self.__timeout.setInterval(timeoutMs)
        self.__timeout.timeout.connect(self.__reportTimeout)
        QTimer.singleShot(0, self, self.reload)

    # ====== API état ======

    def source(self) -> QMathJaxRenderer.Source:
        """La provenance du script MathJax, fixée à la construction."""
        return self.__source

    def scriptPath(self) -> Path:
        """Le script MathJax local, utilisé avec `Source.Local`."""
        return self.__path

    @override
    def isReady(self) -> bool:
        """Vrai une fois MathJax chargé, tant que le moteur n'est ni en panne ni fermé."""
        return self.__ready

    def isClosed(self) -> bool:
        """Vrai une fois le moteur fermé par `close`."""
        return self.__closed

    def errorString(self) -> str:
        """La cause de la panne du moteur, ou une chaîne vide s'il fonctionne."""
        return self.__error

    def timeout(self) -> int:
        """Le délai maximal du chargement de MathJax et de chaque conversion, en millisecondes.

        Par défaut : ``15000``, sauf si le constructeur reçoit un autre délai.
        """
        return self.__timeout.interval()

    @Slot(int)
    def setTimeout(self, milliseconds: int) -> None:
        """Change le délai maximal. Il s'applique au prochain chargement ou à la prochaine conversion.

        Args:
            milliseconds: Le nouveau délai, en millisecondes.

        Raises:
            ValueError: Si *milliseconds* n'est pas strictement positif.
        """
        if milliseconds <= 0:
            raise ValueError("timeout must be strictly positive")
        self.__timeout.setInterval(milliseconds)

    def pendingCount(self) -> int:
        """Le nombre de demandes en attente, sans compter la conversion en cours.

        Chaque demandeur a au plus une demande en attente.
        """
        return len(self.__pending)

    def conversionCount(self) -> int:
        """Le nombre de conversions faites par MathJax depuis la création du moteur.

        Les réponses tirées du cache ne comptent pas : l'écart avec le nombre de demandes mesure
        l'effet du cache.
        """
        return self.__conversions

    def cacheEntryCount(self) -> int:
        """Le nombre de formules en cache."""
        return len(self.__cache)

    def cacheByteCount(self) -> int:
        """Le volume de SVG en cache, en octets."""
        return self.__cacheBytes

    # ====== API contrat du moteur ======

    @override
    def submit(self, client: QLatexRenderClient, revision: int, request: QLatexRenderRequest) -> None:
        """Demande le rendu de *request* pour le demandeur *client*.

        La demande remplace celle du même demandeur qui attend encore son tour.

        Args:
            client: Le jeton du demandeur, à qui répondre.
            revision: Le numéro de la demande, rappelé dans la réponse.
            request: La source et les paramètres du rendu.

        Raises:
            RuntimeError: Si le moteur est fermé.
        """
        if self.__closed:
            raise RuntimeError("renderer is closed")
        if client not in self.__latest:
            def forget(_: object = None, forgotten: QLatexRenderClient = client) -> None:
                self.cancel(forgotten)

            client.destroyed.connect(forget)
        self.__latest[client] = revision
        self.__pending[client] = (revision, request)
        # Never deliver from submit() itself: always from the event loop.
        QTimer.singleShot(0, self, self.__pump)

    @override
    def cancel(self, client: QLatexRenderClient) -> None:
        self.__latest.pop(client, None)
        self.__pending.pop(client, None)

    # ====== API gestion du moteur ======

    @Slot()
    def clearCache(self) -> None:
        """Vide le cache. Les formules suivantes seront de nouveau converties par MathJax."""
        self.__cache.clear()
        self.__cacheBytes = 0

    @Slot()
    def reload(self) -> None:
        """Recharge MathJax dans une nouvelle page, par exemple après une panne.

        Les demandes non terminées sont conservées, et reprises une fois le moteur prêt. Sans effet
        après `close`.
        """
        if self.__closed:
            return
        if self.__active is not None:
            active = self.__active
            if self.__latest.get(active.client) == active.revision:
                self.__pending.setdefault(active.client, (active.revision, active.request))
        self.__active = None
        self.__generation += 1
        generation = self.__generation
        self.__timeout.stop()
        self.__setReady(False)
        self.__error = ""
        if self.__page is not None:
            self.__page.deleteLater()
            self.__page = None
        if self.__source == QMathJaxRenderer.Source.Local and not self.__path.is_file():
            self.__fatal(f"local MathJax script not found: {self.__path}")
            return

        page = QWebEnginePage(self.__profile, self)
        settings = page.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
                              self.__source == QMathJaxRenderer.Source.Cdn)
        channel = QWebChannel(page)
        bridge = QMathJaxRenderer._Bridge(channel)
        channel.registerObject("bridge", bridge)
        page.setWebChannel(channel)

        # Each callback knows the generation that created it: a page replaced by reload()
        # can no longer change anything.
        def reportCertificateError(error: QWebEngineCertificateError) -> None:
            self.__reportError(generation, f"TLS certificate rejected: {error.description()}")

        def reportTermination(status: QWebEnginePage.RenderProcessTerminationStatus, code: int) -> None:
            self.__recoverFromCrash(generation, code)

        page.certificateError.connect(reportCertificateError)
        page.renderProcessTerminated.connect(reportTermination)
        def reportBridgeError(message: str) -> None:
            self.__reportError(generation, message)

        def deliverResult(payload: str) -> None:
            self.__deliverResult(generation, payload)

        bridge.ready.connect(lambda: self.__finishLoading(generation))
        bridge.error.connect(reportBridgeError)
        bridge.result.connect(deliverResult)
        self.__page = page

        scriptUrl = (QUrl.fromLocalFile(str(self.__path)).toString()
                     if self.__source == QMathJaxRenderer.Source.Local else MathJaxCdnUrl)
        html = _EngineHtml.replace("__MATHJAX_URL__", escape(scriptUrl, quote=True))
        self.__timeout.start()
        page.setHtml(html, QUrl.fromLocalFile(str(self.__path.parent) + "/"))

    @Slot()
    def close(self) -> None:
        """Ferme le moteur et libère sa page QtWebEngine.

        À appeler avant la destruction de l'application. Les demandes en attente sont abandonnées,
        sans réponse. Une fois le moteur fermé, `submit` lève une exception.
        """
        if self.__closed:
            return
        self.__closed = True
        self.__generation += 1
        self.__timeout.stop()
        self.__pending.clear()
        self.__latest.clear()
        self.__active = None
        self.__setReady(False)
        # The page must be destroyed before the WebEngine profile, immediately.
        if self.__page is not None:
            shiboken6.delete(self.__page)
            self.__page = None

    # ====== Privé ======

    class _NetworkPolicy(QWebEngineUrlRequestInterceptor):
        """Bloque tout ce qui n'est pas local ; en mode CDN, autorise en plus jsDelivr seulement."""

        def __init__(self, localOnly: bool, parent: QObject) -> None:
            super().__init__(parent)
            self.__localOnly: bool = localOnly

        @override
        def interceptRequest(self, info: QWebEngineUrlRequestInfo) -> None:  # noqa: D102 (Qt override)
            url = info.requestUrl()
            allowed = url.scheme() in ("file", "qrc", "data", "about")
            if not self.__localOnly:
                allowed = allowed or (url.scheme() == "https" and url.host() == "cdn.jsdelivr.net")
            info.block(not allowed)

    class _Bridge(QObject):
        """Pont QWebChannel : ses slots sont appelés par la page du moteur."""

        ready = Signal()
        error = Signal(str)
        result = Signal(str)

        @Slot()
        def engineReady(self) -> None:
            self.ready.emit()

        @Slot(str)
        def engineError(self, message: str) -> None:
            self.error.emit(message)

        @Slot(str)
        def completed(self, payload: str) -> None:
            self.result.emit(payload)

    class _ResultPayload(TypedDict):
        """Réponse JSON de la page : `svg`, dimensions et MathML en cas de succès, `error` sinon."""

        ticket: int
        svg: NotRequired[str]
        width: NotRequired[float]
        height: NotRequired[float]
        ascent: NotRequired[float]
        mathml: NotRequired[str]
        error: NotRequired[str]

    @dataclass(frozen=True, slots=True)
    class _ActiveJob:
        client: QLatexRenderClient
        revision: int
        request: QLatexRenderRequest
        ticket: int

    def __setReady(self, value: bool) -> None:
        if self.__ready != value:
            self.__ready = value
            self.readyChanged.emit(value)

    def __finishLoading(self, generation: int) -> None:
        if generation != self.__generation or self.__closed or self.__error:
            return
        self.__timeout.stop()
        self.__reloadedAfterCrash = False
        self.__setReady(True)
        self.__pump()

    def __reportError(self, generation: int, message: str) -> None:
        if generation == self.__generation and not self.__closed:
            self.__fatal(message)

    def __recoverFromCrash(self, generation: int, code: int) -> None:
        if generation != self.__generation or self.__closed:
            return
        self.__fatal(f"WebEngine process terminated ({code})")
        if not self.__reloadedAfterCrash:
            self.__reloadedAfterCrash = True
            QTimer.singleShot(0, self, self.reload)

    @Slot()
    def __reportTimeout(self) -> None:
        self.__fatal("render timed out" if self.__active is not None else "MathJax load timed out")

    def __fatal(self, message: str) -> None:
        """Panne du moteur : toutes les demandes en cours échouent avec ce message."""
        self.__timeout.stop()
        self.__generation += 1  # also ignores late answers from the page
        self.__error = message
        self.__setReady(False)
        jobs = list(self.__pending.items())
        self.__pending.clear()
        if self.__active is not None:
            active = self.__active
            jobs.insert(0, (active.client, (active.revision, active.request)))
            self.__active = None
        self.engineFailed.emit(message)
        for client, (revision, _request) in jobs:
            if self.__latest.get(client) == revision:
                self._deliverFailure(client, revision, message)

    def __pump(self) -> None:
        if self.__closed or self.__active is not None:
            return
        if self.__error:
            jobs = list(self.__pending.items())
            self.__pending.clear()
            for client, (revision, _request) in jobs:
                if self.__latest.get(client) == revision:
                    self._deliverFailure(client, revision, self.__error)
            return
        if not self.__ready or not self.__pending or self.__page is None:
            return
        client, (revision, request) = self.__pending.popitem(last=False)
        cached = self.__cache.get(request)
        if cached is not None:
            self.__cache.move_to_end(request)
            if self.__latest.get(client) == revision:
                self._deliverSuccess(client, revision, cached)
            QTimer.singleShot(0, self, self.__pump)
            return
        self.__ticket += 1
        self.__active = QMathJaxRenderer._ActiveJob(client, revision, request, self.__ticket)
        # The keys are those read by the page. JSON, never LaTeX interpolated into JavaScript.
        payload = {"ticket": self.__ticket, "latex": request.latex, "display": request.display,
                   "pixels": request.fontPixels, "color": request.color}
        self.__timeout.start()
        self.__page.runJavaScript("window.renderEquation(" + json.dumps(payload) + ");")

    def __deliverResult(self, generation: int, data: str) -> None:
        active = self.__active
        if generation != self.__generation or active is None or self.__closed:
            return
        try:
            payload = cast(QMathJaxRenderer._ResultPayload, json.loads(data))
            if payload["ticket"] != active.ticket:
                return
            error = payload.get("error", "")
            result: QLatexRenderResult | None = None
            if not error:
                svg, width, height = payload.get("svg"), payload.get("width"), payload.get("height")
                if svg is None or width is None or height is None:
                    raise KeyError("svg, width or height")
                result = QLatexRenderResult(svg.encode("utf-8"), float(width), float(height),
                                      float(payload.get("ascent", height)), payload.get("mathml", ""))
        except (ValueError, KeyError, TypeError) as exception:
            self.__fatal(f"invalid MathJax answer: {exception}")
            return

        self.__timeout.stop()
        self.__active = None
        self.__conversions += 1
        if result is not None:
            self.__store(active.request, result)
            if self.__latest.get(active.client) == active.revision:
                self._deliverSuccess(active.client, active.revision, result)
        elif self.__latest.get(active.client) == active.revision:
            self._deliverFailure(active.client, active.revision, error)
        QTimer.singleShot(0, self, self.__pump)

    def __store(self, request: QLatexRenderRequest, result: QLatexRenderResult) -> None:
        """Ajoute un résultat au cache, en respectant ses deux bornes (entrées, octets)."""
        if not self.__maxEntries or len(result.svg) > self.__maxBytes:
            return
        previous = self.__cache.pop(request, None)
        if previous is not None:
            self.__cacheBytes -= len(previous.svg)
        self.__cache[request] = result
        self.__cacheBytes += len(result.svg)
        while len(self.__cache) > self.__maxEntries or self.__cacheBytes > self.__maxBytes:
            _request, old = self.__cache.popitem(last=False)
            self.__cacheBytes -= len(old.svg)


def defaultLatexRenderer() -> QMathJaxRenderer:
    """Le moteur partagé par tous les labels qui n'en reçoivent pas d'autre.

    Le moteur est créé au premier appel, comme enfant de l'application, et fermé automatiquement
    quand l'application se termine. S'il a été fermé ou détruit, l'appel suivant en crée un
    nouveau.

    Returns:
        Le moteur partagé.

    Raises:
        RuntimeError: Si aucune `QApplication` n'existe encore.
    """
    global _defaultRenderer
    application = QApplication.instance()
    if application is None:
        raise RuntimeError("create a QApplication before any QLatexLabel")
    renderer = _defaultRenderer
    if renderer is None or not shiboken6.isValid(renderer) or renderer.isClosed():
        renderer = QMathJaxRenderer(application)
        application.aboutToQuit.connect(renderer.close)
        _defaultRenderer = renderer
    return renderer


MathJaxVersion: Final[str] = "3.2.2"
MathJaxCdnUrl: Final[str] = f"https://cdn.jsdelivr.net/npm/mathjax@{MathJaxVersion}/es5/tex-svg-full.js"
DefaultMathJaxScript: Final[Path] = Path(__file__).parent / "assets" / "mathjax" / "tex-svg-full.js"

_Log: Final[logging.Logger] = logging.getLogger(__name__)
_defaultRenderer: QMathJaxRenderer | None = None

# The engine page. MathJax uses an explicit set of TeX packages, identical locally and on the
# CDN, without any network autoload; user macros are disabled. The ascent comes from the SVG
# viewBox (its minimum y is minus the ascent, in thousandths of an em).
_EngineHtml: Final[str] = """<!doctype html>
<html><head><meta charset="utf-8">
<style>html,body{margin:0;padding:0} #stage{display:inline-block}</style>
<script src="qrc:///qtwebchannel/qwebchannel.js"></script>
<script>
"use strict";
window.MathJax = {
  loader: {load: []},
  tex: {
    packages: ['base', 'ams', 'boldsymbol', 'mhchem'],
    maxBuffer: 32768, maxMacros: 1000,
    formatError: (_jax, error) => {throw error;}
  },
  svg: {fontCache: 'none'},
  options: {enableMenu: false},
  startup: {typeset: false}
};
window.engineScriptFailed = false;
</script>
<script src="__MATHJAX_URL__" onerror="window.engineScriptFailed=true"></script>
</head><body><div id="stage"></div>
<script>
new QWebChannel(qt.webChannelTransport, async function(channel) {
  const bridge = channel.objects.bridge;
  const stage = document.getElementById('stage');
  try {
    if (window.engineScriptFailed || !MathJax.startup)
      throw new Error('cannot load the MathJax component');
    await MathJax.startup.promise;
    window.renderEquation = async function(request) {
      try {
        stage.replaceChildren();
        stage.style.fontSize = request.pixels + 'px';
        MathJax.texReset();
        const node = await MathJax.tex2svgPromise(request.latex, {
          display: request.display, em: request.pixels,
          ex: request.pixels * 0.442, containerWidth: 100000
        });
        const invalid = node.querySelector('[data-mml-node="merror"]');
        if (invalid) throw new Error(invalid.textContent || 'invalid LaTeX expression');
        stage.appendChild(node);
        const svg = node.querySelector('svg');
        if (!svg) throw new Error('no SVG produced');
        const box = svg.viewBox.baseVal;
        const scale = request.pixels / 1000;
        const width = Math.max(1, box.width * scale);
        const height = Math.max(1, box.height * scale);
        const ascent = Math.min(height, Math.max(0, -box.y * scale));
        svg.setAttribute('width', width + 'px');
        svg.setAttribute('height', height + 'px');
        svg.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        svg.removeAttribute('style');
        // Invisible characters (such as U+2061, emitted after \\sin or \\log) come as empty
        // paths, which Qt SVG reports as "Invalid path data". They draw nothing: drop them.
        svg.querySelectorAll('path:not([d]), path[d=""]').forEach(path => path.remove());
        // Qt SVG does not inherit currentColor from the HTML page.
        const serialized = new XMLSerializer().serializeToString(svg)
          .replace(/currentColor/g, request.color);
        MathJax.texReset();
        const mathml = await MathJax.tex2mmlPromise(request.latex, {display: request.display});
        bridge.completed(JSON.stringify({ticket: request.ticket, svg: serialized, width, height,
                                         ascent, mathml}));
      } catch (error) {
        bridge.completed(JSON.stringify({ticket: request.ticket, error: String(error.message || error)}));
      } finally {
        stage.replaceChildren();
      }
    };
    bridge.engineReady();
  } catch (error) {
    bridge.engineError(String(error.message || error));
  }
});
</script></body></html>
"""
