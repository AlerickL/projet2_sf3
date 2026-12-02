"""L'UML de la fiche ``q_latex_label.md`` : `QLatexLabel`, ses énumérations et ses moteurs de rendu."""

from __future__ import annotations

from edustem.pyside6.uml.gui import (
    UmlClass, UmlDiagram, UmlEdge, enumeration_class, external_class, frames_gap, utility_class,
)

from . import edustem_frames

LATEX_LABEL = UmlClass("QLatexLabel", "widget", compartments=(
    ("signals", (
        "+ latexChanged : Signal(str)",
        "+ rendererChanged : Signal(QObject)",
        "+ displayModeChanged : Signal(bool)",
        "+ alignmentChanged : Signal(Qt.AlignmentFlag)",
        "+ scaleModeChanged : Signal(ScaleMode)",
        "+ errorModeChanged : Signal(ErrorMode)",
        "+ zoomFactorChanged : Signal(float)",
        "+ updateIntervalChanged : Signal(int)",
        "+ foregroundColorChanged : Signal(QColor)",
        "+ renderStateChanged : Signal(RenderState)",
        "+ errorChanged : Signal(str)",
        "+ renderStarted : Signal()",
        "+ renderFinished : Signal()",
        "+ renderFailed : Signal(str)",
    )),
    ("construction", (
        "+ __init__(parent : QWidget | None = None, /, *, renderer : QAbstractLatexRenderer | None = None, "
        "errorMode : ErrorMode = ErrorMode.Message)",
        "+ __init__(latex : str = \"\", parent : QWidget | None = None, *, renderer : QAbstractLatexRenderer | None = None, "
        "errorMode : ErrorMode = ErrorMode.Message)",
    )),
    ("source and renderer", (
        "+ latex() : str {query}",
        "+ setLatex(latex : str)",
        "+ clear()",
        "+ renderer() : QAbstractLatexRenderer | None {query}",
        "+ setRenderer(renderer : QAbstractLatexRenderer)",
        "+ refresh()",
    )),
    ("presentation", (
        "+ displayMode() : bool {query}",
        "+ setDisplayMode(display : bool)",
        "+ alignment() : Qt.AlignmentFlag {query}",
        "+ setAlignment(alignment : Qt.AlignmentFlag)",
        "+ scaleMode() : ScaleMode {query}",
        "+ setScaleMode(mode : ScaleMode)",
        "+ zoomFactor() : float {query}",
        "+ setZoomFactor(zoom : float)",
        "+ foregroundColor() : QColor {query}",
        "+ setForegroundColor(color : QColor)",
        "+ updateInterval() : int {query}",
        "+ setUpdateInterval(milliseconds : int)",
    )),
    ("rendering failure", (
        "+ errorMode() : ErrorMode {query}",
        "+ setErrorMode(mode : ErrorMode)",
        "+ errorString() : str {query}",
        "+ fallbackText() : str {query}",
    )),
    ("state and export", (
        "+ renderState() : RenderState {query}",
        "+ svgData() : bytes {query}",
        "+ mathML() : str {query}",
        "+ saveSvg(filename : str | Path) : bool",
        "+ copyLatex()",
        "+ copySvg()",
        "+ copyMathML()",
    )),
    ("geometry", (
        "+ ascent() : float {query}",
        "+ descent() : float {query}",
        "+ baselineOffset() : int {query}",
    )),
))

RENDER_STATE = enumeration_class("RenderState", ("Empty = 0", "Pending = 1", "Ready = 2", "Error = 3"), "widget")
SCALE_MODE = enumeration_class("ScaleMode", ("Natural = 0", "ShrinkToFit = 1", "Fit = 2"), "widget")
ERROR_MODE = enumeration_class("ErrorMode", ("Message = 0", "Raw = 1", "HideAndReport = 2", "Hide = 3"), "widget")

ABSTRACT_RENDERER = UmlClass("QAbstractLatexRenderer", "support", abstract=True, compartments=(
    ("signals", ("+ readyChanged : Signal(bool)",)),
    ("", (
        "{abstract} + submit(client : QLatexRenderClient, revision : int, request : QLatexRenderRequest)",
        "{abstract} + cancel(client : QLatexRenderClient)",
        "+ isReady() : bool {query}",
    )),
))

MATHJAX_RENDERER = UmlClass("QMathJaxRenderer", "support", compartments=(
    ("signals", ("+ engineFailed : Signal(str)",)),
    ("construction", (
        "+ __init__(parent : QObject | None = None, *, source : Source = Source.Local, "
        "localPath : str | Path | None = None, timeoutMs : int = 15000, cacheEntries : int = 128, "
        "cacheBytes : int = 8 * 1024 * 1024)",
    )),
    ("engine", (
        "+ source() : Source {query}",
        "+ scriptPath() : Path {query}",
        "+ timeout() : int {query}",
        "+ setTimeout(milliseconds : int)",
        "+ errorString() : str {query}",
        "+ isClosed() : bool {query}",
        "+ reload()",
        "+ close()",
    )),
    ("queue and cache", (
        "+ pendingCount() : int {query}",
        "+ conversionCount() : int {query}",
        "+ cacheEntryCount() : int {query}",
        "+ cacheByteCount() : int {query}",
        "+ clearCache()",
    )),
))

SOURCE = enumeration_class("Source", ('Local = "local"', 'Cdn = "cdn"'), "support")

FUNCTIONS = utility_class("q_latex_label", ("+ defaultLatexRenderer() : QMathJaxRenderer",), "support")

DIAGRAM = UmlDiagram(
    "q_latex_label",
    rows=(
        (external_class("QWidget", "PySide6.QtWidgets"), None),
        (LATEX_LABEL, (RENDER_STATE, SCALE_MODE, ERROR_MODE)),
        (ABSTRACT_RENDERER, None),
        (MATHJAX_RENDERER, SOURCE),
        (FUNCTIONS, None),
    ),
    edges=(
        UmlEdge("inherit", "QLatexLabel", "QWidget"),
        UmlEdge("nest", "RenderState", "QLatexLabel"),
        UmlEdge("nest", "ScaleMode", "QLatexLabel"),
        UmlEdge("nest", "ErrorMode", "QLatexLabel"),
        UmlEdge("assoc", "QLatexLabel", "QAbstractLatexRenderer"),
        UmlEdge("inherit", "QMathJaxRenderer", "QAbstractLatexRenderer"),
        UmlEdge("nest", "Source", "QMathJaxRenderer"),
        UmlEdge("depend", "q_latex_label", "QMathJaxRenderer"),
    ),
    grid=True,
    legend=True,
    # Under the base: three tabs open, then the arrow.
    row_gaps=(frames_gap(0, 3, 22.0),),
    packages=edustem_frames(
        ("widgets", (("q_latex_label", (
            "QLatexLabel", "RenderState", "ScaleMode", "ErrorMode",
            "QAbstractLatexRenderer", "QMathJaxRenderer", "Source", "q_latex_label",
        )),)),
    ),
)

DESCRIPTION = ("QLatexLabel hérite de QWidget et déclare les énumérations RenderState, ScaleMode et ErrorMode ; "
               "il confie le rendu à un QAbstractLatexRenderer. QMathJaxRenderer, le moteur par défaut, en hérite "
               "et déclare l'énumération Source ; la fonction defaultLatexRenderer rend le moteur partagé.")
