"""Produit les images du catalogue des widgets.

Chaque widget visuel de `edustem.pyside6.widgets` est construit dans un usage
typique, puis rendu seul dans une image PNG du dossier `doc/catalog/images/`. Toutes
les images partagent la même échelle (`_PIXEL_RATIO`), la même marge et le
même fond : leurs tailles relatives restent fidèles d'un widget à l'autre.
Les contrôles horizontaux reçoivent une largeur commune (`_CONTROL_WIDTH`).

Le catalogue affiche chaque image à sa largeur logique, soit sa largeur en
pixels divisée par `_PIXEL_RATIO`. Sans cette largeur explicite, l'aperçu
réduirait les images larges et laisserait les petites à pleine taille : les
widgets ne paraîtraient plus à l'échelle d'une même application. Le script
met donc à jour l'attribut `width` de chaque `<img>` du catalogue, dans
l'index (`README.md`) et dans chaque fiche.

Les widgets de `_HOVERED` sont rendus comme survolés par la souris, sans que
le pointeur paraisse. Au repos, le style Windows 11 réduit `QRealScrollBar` à
un mince trait ; survolée, elle montre sa gouttière et ses flèches.

Les widgets de la simulation (`edustem.pyside6.simulab.widgets`) sont
branchés à un vrai `QSimulationEngine`, comme dans une application. Leur
simulation, `_Hands`, est définie ici : des aiguilles qui tournent. Le
moteur tourne pendant `_SETTLE_MS` avant la capture, puis s'arrête. Le
panneau montre donc un état de marche, un temps et une charge mesurés, et non des
valeurs inventées. Seule la charge du fil de l'interface est fixe
(`_GUI_THREAD_LOAD`, celle d'un panneau seul) : le vrai mesureur compterait
tous les widgets du script, et la part « Other » saturerait la barre.

La pipette, `QScreenColorPicker`, est un `QObject` : rien ne se voit au repos. Son
image montre une prise en cours, le réticule et le panneau, recadrée autour
d'eux. La pipette vise une fausse capture d'écran, la carte du potentiel
d'un dipôle (`_QSceneColorPicker`) : l'image ne montre jamais le vrai
écran. Sa fenêtre couvre l'écran principal le temps de la capture.

Le panneau de commande donne une série de six images : ses trois niveaux de
contenu, en colonne puis en bande. Les six panneaux pilotent le même moteur
et se rendent au même instant : seule leur mise en forme diffère. Le
catalogue affiche une série à l'échelle `_SERIES_SCALE`, pour que les trois
colonnes tiennent côte à côte. Deux autres images montrent le menu du bouton
Step, puis celui du bouton Reset, ouvert sous un panneau à l'arrêt
(`_command_menu`) : le menu est une fenêtre à lui, collée sur l'image du
panneau.

Simulab, `QSimulabWindow`, est rendue avec les panneaux minimaux des
exemples, les balles et le trafic, comme dans sa démo, mais sans traduction
ni configuration retenue : la fenêtre ne lit ni n'écrit les réglages de
l'utilisateur. Le trafic tourne pendant `_SETTLE_MS`, à la vitesse
`_SIMULAB_SPEED` : un pas de sa simulation dure une seconde, et le
diagramme espace-temps se remplit alors en quelques secondes. Le catalogue l'affiche
à l'échelle de la série du panneau de commande (`_SHOWN_SCALES`) : le
contrôle de la fenêtre y paraît à la taille des bandes de sa fiche.

La base des panneaux, `QSimulationPanel`, est abstraite : son image montre
un panneau concret, celui des balles, sous l'en-tête que Simulab ajoute
au-dessus de chaque panneau, la page d'un onglet de `QSimulationTabWidget`.

Lancer depuis `new/sf3`, sur la plateforme graphique réelle (pas
`offscreen`), pour obtenir le style natif et le rendu de `QLatexLabel` :

    python -m edustem.pyside6.widgets.doc.catalog.tools.make_images
    python -m edustem.pyside6.widgets.doc.catalog.tools.make_images QRealDial QLatexLabel
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast, override

import numpy as np
from PySide6.QtCore import QEventLoop, QLineF, QMargins, QPoint, QPointF, QRect, QSize, Qt, QTimer
from PySide6.QtGui import (QColor, QEnterEvent, QGuiApplication, QImage, QPainter, QPalette, QPen, QPixmap, QScreen,
                           QTextOption)
from PySide6.QtWidgets import QApplication, QFormLayout, QMenu, QToolButton, QVBoxLayout, QWidget

from .....gui.offscreen_font import use_windows_font
from ....q_color_box import QColorBox
from ....q_color_edit import QColorEdit
from ....q_domain_explorer_box import QDomainExplorerBox
from ....q_image_label import QImageLabel
from ....q_latex_label import QLatexLabel
from ....q_measure_label import QMeasureLabel
from ....q_python_code_view import QPythonCodeView
from ....q_screen_color_picker import QScreenColorPicker
from ....q_range_slider import QRangeSlider, QRealRangeSlider
from ....q_range_slider_spin_box import QRangeSliderSpinBox, QRealRangeSliderSpinBox
from ....q_range_spin_box import QRangeSpinBox, QRealRangeSpinBox
from ....q_real_slider import QRealDial, QRealScrollBar, QRealSlider
from ....q_segmented_bar import QSegmentedBar
from ....q_slider_spin_box import QRealSliderSpinBox, QSliderSpinBox
from ....q_state_indicator_bar import QStateIndicatorBar, QStateSet
from ....q_text_label import QTextLabel
from .....simulab.core import (EngineConfig, QSimulationEngine, QThreadLoadMeter, Simulation, frozenCopy,
                               periodForRate)
from .....simulab.examples.bouncing_balls.q_bouncing_balls_panel import QBouncingBallsPanel
from .....simulab.examples.traffic.q_traffic_panel import QTrafficPanel
from .....simulab.widgets import QSimulabWindow, QSimulationControlPanel, QSimulationView
from .....simulab.widgets.q_simulation_tab_widget import QSimulationTabWidget

_DOC_DIR = Path(__file__).resolve().parents[1]
_IMAGES_DIR = _DOC_DIR / "images"
_PIXEL_RATIO = 2.0      # same scale for every image, whatever the screen
_MARGIN = 12            # logical pixels around the widget
_CONTROL_WIDTH = 360    # common width of the horizontal controls
_LATEX_TIMEOUT_MS = 20000
_DIAL_SIZE = 50         # a dial as found in a settings panel
_HOVERED = {"QRealScrollBar"}
_HOVER_DELAY_MS = 600
_VIEW_SIZE = 160        # a small simulation view, square
# Time given to the engine before the capture: the panel reads its measures four times a second, over the last half
# second, which must leave out the construction and the first layouts.
_SETTLE_MS = {"QSimulationView": 300, "QSimulationControlPanel": 5000, "QSimulabWindow": 5000,
              "QSimulationPanel": 1500}
_PANEL_HAND_COUNT = 80_000  # a numpy workload, so that the load bar shows its parts
_PICKER_AIM = 36           # the pixel aimed by the eyedropper, in pixels of the screen above the positive charge
_PICKER_ROOM = 40          # logical pixels kept around the pixel aimed, for the centre of the crosshair
_SERIES_SCALE = 0.75        # the scale of a series, so that three columns of the panel fit side by side
# The scale of a single image shown smaller: Simulab, whose control then matches the bands of the series.
_SHOWN_SCALES = {"QSimulabWindow": _SERIES_SCALE}
# The load of the GUI thread read by the panels and by Simulab, measured for one control panel alone (T-531).
_GUI_THREAD_LOAD = 0.09
_SIMULAB_SPEED = 20.0  # the speed of the traffic in the capture of Simulab, shown by its control
_SIMULAB_SIZE = QSize(1000, 660)  # logical pixels: the menus, the tabs, a panel, the control in a band
_PANEL_PAGE_SIZE = QSize(640, 420)  # logical pixels: the header of Simulab and a minimal panel under it

_CODE_SAMPLE = '''import numpy as np

def derivative(f, x: float, h: float, alpha: float = 0.5) -> float:
    """Approximate f'(x) with a finite difference."""
    x_minus = x - alpha * h
    x_plus = x + (1.0 - alpha) * h
    return (f(x_plus) - f(x_minus)) / h

print(derivative(np.sin, 0.0, 0.1))'''


def _width(widget: QWidget, width: int = _CONTROL_WIDTH) -> QWidget:
    """Fixe la largeur commune d'un contrôle horizontal et rend le widget."""
    widget.setFixedWidth(width)
    return widget


def _color_box() -> QWidget:
    return QColorBox(QColor("#1e88e5"))


def _color_edit() -> QWidget:
    return _width(QColorEdit(QColor("#1e88e5")))


def _screen_color_picker() -> QWidget:
    """Rend une prise en cours, recadrée sur le réticule et le panneau.

    Le réticule vise un rouge franc, à `_PICKER_AIM` pixels de l'écran au-dessus
    de la charge positive : la loupe montre le dégradé autour. La référence, la
    couleur que la prise remplacerait, fait paraître la comparaison et le
    contraste dans le panneau.
    """

    class _QSceneColorPicker(QScreenColorPicker):
        """Une pipette qui vise une scène dessinée, à la place de l'écran principal ; les autres écrans sont écartés."""

        @override
        def _grabScreen(self, screen: QScreen) -> QPixmap:
            if screen is not QGuiApplication.primaryScreen():
                return QPixmap()
            # In pixels of the screen, with the ratio of the screen, as QScreen.grabWindow gives it.
            size = screen.geometry().size() * screen.devicePixelRatio()
            scene = _dipole_potential(size.width(), size.height())
            scene.setDevicePixelRatio(screen.devicePixelRatio())
            return scene

    picker = _QSceneColorPicker()
    picker.setReferenceColor(QColor("#1F6FB2"))
    screen = QGuiApplication.primaryScreen()
    origin, size, ratio = screen.geometry().topLeft(), screen.geometry().size(), screen.devicePixelRatio()
    # The positive charge of _dipole_potential, at (0.35, 0.5) of the scene.
    aim = origin + QPoint(round(0.35 * size.width()), round(0.5 * size.height() - _PICKER_AIM / ratio))
    picker.start()
    picker.moveTo(aim)
    _pause(QScreenColorPicker._GrabDelay + 200)  # pyright: ignore[reportPrivateUsage]
    overlays = [widget for widget in QApplication.topLevelWidgets()
                if isinstance(widget, QScreenColorPicker._Overlay) and widget.isVisible()]  # pyright: ignore[reportPrivateUsage]
    if not overlays:
        raise RuntimeError("the eyedropper did not open its window")
    shot = overlays[0].grab()
    picker.cancel()
    QApplication.processEvents()
    # The panel is the only area of the window colour, its frame 1 px around; the crop holds it and the centre
    # of the crosshair, _PICKER_ROOM logical pixels around the pixel aimed.
    ratio = shot.devicePixelRatio()
    centre = overlays[0].mapFromGlobal(aim) * ratio
    image = shot.toImage().convertToFormat(QImage.Format.Format_RGB32)
    pixels = np.frombuffer(image.constBits(), np.uint32).reshape(image.height(), image.bytesPerLine() // 4)
    window = QGuiApplication.palette().color(QPalette.ColorRole.Window).rgb()
    rows, columns = np.nonzero(pixels[:, :image.width()] == np.uint32(window))
    frame = round(ratio)
    panel = QRect(QPoint(int(columns.min()) - frame, int(rows.min()) - frame),
                  QPoint(int(columns.max()) + frame, int(rows.max()) + frame))
    room = round(_PICKER_ROOM * ratio)
    crosshair = QRect(centre.x() - room, centre.y() - room, 2 * room + 1, 2 * room + 1)
    pixmap = QPixmap.fromImage(image.copy(panel.united(crosshair)))
    pixmap.setDevicePixelRatio(ratio)
    label = QImageLabel(pixmap)
    label.setFixedSize((pixmap.deviceIndependentSize()).toSize())
    return label


def _latex_label() -> QWidget:
    label = QLatexLabel(r"f_c(x) = s_y\, f\!\left(\frac{x - \delta_x}{s_x}\right) + \delta_y")
    label.setZoomFactor(1.3)  # a formula shown as a heading, slightly above the text size
    return label


def _text_label() -> QWidget:
    label = QTextLabel("The damped oscillator loses a fixed fraction of its energy at every period, so its "
                       "amplitude decays exponentially with time, until friction stops it.")
    label.setWrapMode(QTextOption.WrapMode.WordWrap)
    label.setMaximumLineCount(2)
    label.setFrameShape(QTextLabel.Shape.StyledPanel)
    label.setContentsMargins(8, 3, 8, 3)
    return _width(label)


def _measure_label() -> QWidget:
    # The measures of a pendulum, framed to show the fixed size; the energy outgrows its template and is elided.
    measures = QWidget()
    form = QFormLayout(measures)
    form.setContentsMargins(0, 0, 0, 0)
    for name, template, text in (("Time", "-0000.000 s", "12.400 s"), ("Angle", "-000.0°", "-1.1°"),
                                 ("Energy", "000.0 mJ", "1234.5 mJ")):
        label = QMeasureLabel(template)
        label.setFrameShape(QMeasureLabel.Shape.StyledPanel)
        label.setText(text)
        form.addRow(name, label)
    return measures


def _image_label() -> QWidget:
    label = QImageLabel(_dipole_potential(240, 160))
    label.setFrameShape(QImageLabel.Shape.StyledPanel)
    label.setFixedSize(QSize(180, 100))  # wider than the image ratio: the image is centred, not stretched
    return label


def _dipole_potential(width: int, height: int) -> QPixmap:
    """Le potentiel de deux charges opposées : rouge où il est positif, bleu où il est négatif."""
    x, y = np.meshgrid(np.arange(width) + 0.5, np.arange(height) + 0.5)
    potential = np.zeros_like(x)
    for cx, charge in ((0.35 * width, 1.0), (0.65 * width, -1.0)):
        potential += charge / np.maximum(np.hypot(x - cx, y - 0.5 * height), 2.0)
    level = np.clip(25.0 * potential, -1.0, 1.0)
    fade = 1.0 - np.abs(level)
    red = np.where(level > 0, 1.0, fade)
    blue = np.where(level > 0, fade, 1.0)
    rgb = np.stack([red, fade, blue], axis=-1)
    pixels = np.ascontiguousarray((rgb * 255).round().astype(np.uint8))
    image = QImage(pixels.data, width, height, 3 * width, QImage.Format.Format_RGB888)
    return QPixmap.fromImage(image.copy())


def _python_code_view() -> QWidget:
    view = QPythonCodeView()
    view.setPlainText(_CODE_SAMPLE)
    view.setFixedSize(QSize(520, 165))
    return view


def _real_slider() -> QWidget:
    slider = QRealSlider(Qt.Orientation.Horizontal)
    slider.setRange(-5.0, 5.0)
    slider.setValue(1.25)
    return _width(slider)


def _real_scroll_bar() -> QWidget:
    bar = QRealScrollBar(Qt.Orientation.Horizontal)
    bar.setRange(0.0, 100.0)
    bar.setPageStep(20.0)
    bar.setValue(30.0)
    return _width(bar)


def _real_dial() -> QWidget:
    dial = QRealDial()
    dial.setRange(0.0, 360.0)
    dial.setValue(135.0)
    dial.setNotchesVisible(True)
    dial.setFixedSize(_DIAL_SIZE, _DIAL_SIZE)
    return dial


def _slider_spin_box() -> QWidget:
    widget = QSliderSpinBox()
    widget.setRange(1, 100)
    widget.setValue(8)
    widget.setPrefix("N = ")
    return _width(widget)


def _real_slider_spin_box() -> QWidget:
    widget = QRealSliderSpinBox()
    widget.setRange(-5.0, 5.0)
    widget.setValue(1.25)
    widget.setPrefix("x = ")
    return _width(widget)


def _range_slider() -> QWidget:
    slider = QRangeSlider()
    slider.setLimits(0, 100)
    slider.setRange(20, 65)
    return _width(slider)


def _real_range_slider() -> QWidget:
    slider = QRealRangeSlider()
    slider.setLimits(-5.0, 5.0)
    slider.setRange(-2.0, 3.0)
    return _width(slider)


def _range_spin_box() -> QWidget:
    spin_box = QRangeSpinBox()
    spin_box.setLimits(0, 100)
    spin_box.setRange(20, 65)
    return spin_box


def _real_range_spin_box() -> QWidget:
    spin_box = QRealRangeSpinBox()
    spin_box.setLimits(-5.0, 5.0)
    spin_box.setRange(-2.0, 3.0)
    return spin_box


def _range_slider_spin_box() -> QWidget:
    widget = QRangeSliderSpinBox()
    widget.setLimits(0, 100)
    widget.setRange(20, 65)
    return _width(widget)


def _real_range_slider_spin_box() -> QWidget:
    widget = QRealRangeSliderSpinBox()
    widget.setLimits(-5.0, 5.0)
    widget.setRange(-2.0, 3.0)
    return _width(widget)


def _state_indicator_bar() -> QWidget:
    bar = QStateIndicatorBar()
    bar.addIndicators(["Pump", "Heater", "Fan"], QStateSet.activity())
    bar.addIndicator("Network", QStateSet.connection(), shape=QStateIndicatorBar.Shape.Rectangular)
    bar.addIndicator("Alarm", QStateSet.severity(), shape=QStateIndicatorBar.Shape.TriangleUp)
    bar.setStates([2, 0, 1, 1, 1])
    return bar


def _domain_explorer_box() -> QWidget:
    box = QDomainExplorerBox()
    box.setMarkerCount(5)
    return _width(box)


def _segmented_bar() -> QWidget:
    bar = QSegmentedBar("Power budget")
    bar.setMaximum(3000.0)
    bar.setSuffix(" W")
    bar.setTotalContent(QSegmentedBar.TextContent.Value | QSegmentedBar.TextContent.Affixes)
    bar.addSegment("Heater", "#c2185b")
    bar.addSegment("Kettle", "#e65100")
    bar.addSegment("Lamp", "#fbc02d")
    bar.setValues([1500.0, 900.0, 60.0])
    bar.setLevelIndication(QSegmentedBar.LevelIndication.Dot)
    bar.setThresholdMarks(QSegmentedBar.ThresholdMark.Warning)
    return _width(bar)


@dataclass(frozen=True)
class _HandsState:
    """L'état figé des aiguilles : leurs angles, en degrés, dans le sens horaire depuis midi."""

    angles: np.ndarray


class _Hands(Simulation[_HandsState]):
    """Des aiguilles qui tournent, chacune à sa vitesse : la simulation des images du moteur."""

    def __init__(self, rates: np.ndarray, start: np.ndarray) -> None:
        """Construit les aiguilles, aux vitesses *rates* (degrés par seconde) et aux angles *start*."""
        self.__rates = np.asarray(rates, dtype=float)
        self.__start = np.asarray(start, dtype=float)
        self.__angles = self.__start.copy()

    @property
    @override
    def dt(self) -> float:
        return 0.01

    @override
    def reset(self) -> None:
        self.__angles = self.__start.copy()

    @override
    def step(self) -> None:
        self.__angles += self.__rates * self.dt
        np.mod(self.__angles, 360.0, out=self.__angles)

    @override
    def frozenState(self) -> _HandsState:
        return _HandsState(frozenCopy(self.__angles))

    @override
    def engineConfig(self) -> EngineConfig:
        # A tick of 60 Hz: the hands follow the clock, and the panels show the rates of a paced engine.
        return EngineConfig(tickPeriod=periodForRate(60.0))


def _hands_view(parent: QWidget | None = None) -> QSimulationView[_HandsState]:
    """Rend une vue qui dessine un cadran et ses trois premières aiguilles."""

    # Defined in a function: a module level class derived from Qt would ask for a q_*.py module.
    class _QHandsView(QSimulationView[_HandsState]):
        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(_HandsState, parent)
            palette = self.palette()
            palette.setColor(QPalette.ColorRole.Window, QColor("#10141c"))
            self.setPalette(palette)
            self.setAutoFillBackground(True)

        @override
        def paintState(self, painter: QPainter, state: _HandsState) -> None:
            radius = 0.42 * min(self.width(), self.height())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.translate(self.width() / 2.0, self.height() / 2.0)
            painter.setPen(QPen(QColor("#5d6d7e"), 2.0))
            painter.drawEllipse(QPointF(0.0, 0.0), radius, radius)
            for _ in range(12):
                painter.drawLine(QLineF(0.0, -0.86 * radius, 0.0, -0.96 * radius))
                painter.rotate(30.0)
            # Hour, minute and second hands: the shorter, the thicker.
            hands = (("#f5b041", 5.0, 0.5), ("#f5b041", 3.0, 0.75), ("#e74c3c", 1.5, 0.9))
            for angle, (color, width, length) in zip(state.angles[:3], hands):
                pen = QPen(QColor(color), width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.save()
                painter.rotate(float(angle))
                painter.drawLine(QLineF(0.0, 0.0, 0.0, -length * radius))
                painter.restore()

    return _QHandsView(parent)


# Engines to shut down once their widget is captured: a running engine thread must not outlive the script.
_engines: list[QSimulationEngine[Any]] = []
# Views shown beside the captured widgets, in windows of their own, to close once the widgets are captured.
_views: list[QWidget] = []


def _install_fixed_load_meter(app: QApplication) -> None:
    """Remplace le mesureur de charge du fil de l'interface par un mesureur à valeur fixe, `_GUI_THREAD_LOAD`.

    Le vrai mesureur compte tout le fil, donc les six panneaux d'une série
    et leur vue : la part « Other » saturerait la barre, ce qu'un panneau
    seul ne coûte pas. Une valeur fixe rend aussi les images stables d'une
    machine à l'autre. L'aide des tests (`QFixedLoadMeter`) ne sert pas
    ici : les tests ne sont pas distribués, l'outil l'est.
    """

    # Defined in a function: a module level class derived from Qt would ask for a q_*.py module.
    class _QFixedLoadMeter(QThreadLoadMeter):
        """Un mesureur dont la mesure est fixe : son témoin ne démarre jamais."""

        @override
        def hasMeasure(self) -> bool:
            return True

        @override
        def load(self) -> float:
            return _GUI_THREAD_LOAD

        @override
        def blockedRatio(self) -> float:
            return 0.0

        @override
        def longestBlock(self) -> float:
            return 0.0

    for meter in app.findChildren(QThreadLoadMeter, "", Qt.FindChildOption.FindDirectChildrenOnly):
        meter.setParent(None)
        meter.deleteLater()
    # forCurrentThread() returns the meter that is a child of the application.
    _QFixedLoadMeter(app)


def _simulation_view() -> QWidget:
    view = _hands_view()
    view.setFixedSize(_VIEW_SIZE, _VIEW_SIZE)
    # Ten past ten, and a few seconds: the hands do not overlap. The engine stays stopped.
    rates = np.array([360.0 / 43200.0, 360.0 / 3600.0, 6.0])
    engine = QSimulationEngine(_Hands(rates, np.array([305.0, 60.0, 222.0])), view)
    engine.snapshotReady.connect(view.showSnapshot)
    _engines.append(engine)
    return view


def _simulation_control_panels() -> dict[str, QWidget]:
    """Rend la série des panneaux : les trois niveaux de contenu, en colonne puis en bande.

    Les six panneaux pilotent le même moteur et comptent les images de la
    même vue : seule leur mise en forme change d'une image à l'autre. Les
    trois bandes partagent la largeur de la plus large.
    """
    rng = np.random.default_rng(1)
    simulation = _Hands(rng.uniform(-30.0, 30.0, _PANEL_HAND_COUNT), rng.uniform(0.0, 360.0, _PANEL_HAND_COUNT))
    # As in an application, a view beside the panels: here a window of its own, which is not captured.
    view = _hands_view()
    view.resize(_VIEW_SIZE * 2, _VIEW_SIZE * 2)
    engine = QSimulationEngine(simulation, view)
    engine.snapshotReady.connect(view.showSnapshot)
    panels: dict[str, QWidget] = {}
    bands: list[QSimulationControlPanel] = []
    for orientation, orientation_name in ((Qt.Orientation.Vertical, "vertical"),
                                          (Qt.Orientation.Horizontal, "horizontal")):
        for detail in QSimulationControlPanel.Detail:
            panel = QSimulationControlPanel(engine)
            panel.setDetail(detail)
            panel.setOrientation(orientation)
            panel.setView(view)
            panels[f"q_simulation_control_panel_{orientation_name}_{detail.name.lower()}.png"] = panel
            if orientation is Qt.Orientation.Horizontal:
                bands.append(panel)
    width = max(band.sizeHint().width() for band in bands)
    for band in bands:
        band.setFixedWidth(width)
    _views.append(view)
    view.show()
    engine.start()
    _engines.append(engine)
    return panels


def _command_menu(button_name: str) -> QPixmap:
    """Rend un panneau de commande en colonne, au niveau ``Minimal``, le menu de son bouton *button_name* ouvert.

    Le menu est une fenêtre à lui : le panneau se rend comme dans
    `_capture`, puis le menu se colle sous le bouton, à sa place à l'écran.
    Le moteur est à l'arrêt : les deux entrées de chaque menu, Step et Tick,
    ou Reset et Restore defaults, sont actives.
    """
    view = _hands_view()
    rng = np.random.default_rng(1)
    engine = QSimulationEngine(_Hands(rng.uniform(-30.0, 30.0, 3), rng.uniform(0.0, 360.0, 3)), view)
    panel = QSimulationControlPanel(engine)
    panel.setDetail(QSimulationControlPanel.Detail.Minimal)
    panel.setView(view)
    frame = QWidget()
    QVBoxLayout(frame).addWidget(panel, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    frame.show()
    _pause(300)
    frame.resize(frame.sizeHint())
    QApplication.processEvents()
    panel.refreshMeasures()
    button = cast(QToolButton, panel.findChild(QToolButton, button_name))
    menu = cast(QMenu, button.menu())
    menu.popup(button.mapToGlobal(QPoint(0, button.height())))
    _pause(300)
    at = button.mapTo(panel, QPoint(0, button.height())) + QPoint(_MARGIN, _MARGIN)
    size = panel.size().grownBy(QMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN))
    size = size.expandedTo(QSize(at.x() + menu.width() + _MARGIN, at.y() + menu.height() + _MARGIN))
    ratio = panel.devicePixelRatioF()
    pixmap = QPixmap(round(size.width() * ratio), round(size.height() * ratio))
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(panel.palette().window().color())
    panel.render(pixmap, QPoint(_MARGIN, _MARGIN))
    painter = QPainter(pixmap)
    painter.drawPixmap(at, menu.grab())
    painter.end()
    menu.hide()
    engine.shutdown()
    frame.close()
    frame.deleteLater()
    view.deleteLater()
    return pixmap


def _command_menus() -> dict[str, QPixmap]:
    """Rend les deux menus du panneau de commande, celui de Step puis celui de Reset, chacun ouvert sous son bouton."""
    return {"q_simulation_control_panel_step_menu.png": _command_menu("stepButton"),
            "q_simulation_control_panel_reset_menu.png": _command_menu("resetButton")}


# Class name -> builder of more images of its sheet, rendered apart, as a menu open over its widget.
_EXTRA_IMAGES: dict[str, Callable[[], dict[str, QPixmap]]] = {
    "QSimulationControlPanel": _command_menus,
}


def _simulab_window() -> QWidget:
    """Rend Simulab avec les panneaux des balles et du trafic, le trafic en marche dans l'onglet courant."""
    window = QSimulabWindow()
    traffic = QTrafficPanel()
    window.addSimulationPanel(QBouncingBallsPanel())
    window.addSimulationPanel(traffic)
    window.setCurrentPanel(traffic)
    window.setFixedSize(_SIMULAB_SIZE)
    _engines.extend(panel.engine() for panel in window.panels())
    traffic.engine().setSpeed(_SIMULAB_SPEED)
    traffic.engine().start()
    return window


def _simulation_panel() -> QWidget:
    """Rend le panneau des balles, en marche, sous l'en-tête que Simulab ajoute au-dessus de chaque panneau."""
    panel = QBouncingBallsPanel()
    panel.updateSettings(panel.engine().runState())
    # The page of a tab, as QSimulationTabWidget builds it: the header, its rule, then the panel.
    page = QSimulationTabWidget._PanelFrame(panel)  # pyright: ignore[reportPrivateUsage]
    page.setFixedSize(_PANEL_PAGE_SIZE)
    _engines.append(panel.engine())
    panel.engine().start()
    return page


# Class name -> builder, in the order of the catalogue. A builder renders one widget, or a series of widgets
# by the names of their images.
_BUILDERS: dict[str, Callable[[], QWidget | dict[str, QWidget]]] = {
    "QColorBox": _color_box,
    "QColorEdit": _color_edit,
    "QLatexLabel": _latex_label,
    "QTextLabel": _text_label,
    "QMeasureLabel": _measure_label,
    "QImageLabel": _image_label,
    "QPythonCodeView": _python_code_view,
    "QScreenColorPicker": _screen_color_picker,
    "QRealSlider": _real_slider,
    "QRealScrollBar": _real_scroll_bar,
    "QRealDial": _real_dial,
    "QSliderSpinBox": _slider_spin_box,
    "QRealSliderSpinBox": _real_slider_spin_box,
    "QRangeSlider": _range_slider,
    "QRealRangeSlider": _real_range_slider,
    "QRangeSpinBox": _range_spin_box,
    "QRealRangeSpinBox": _real_range_spin_box,
    "QRangeSliderSpinBox": _range_slider_spin_box,
    "QRealRangeSliderSpinBox": _real_range_slider_spin_box,
    "QStateIndicatorBar": _state_indicator_bar,
    "QDomainExplorerBox": _domain_explorer_box,
    "QSegmentedBar": _segmented_bar,
    "QSimulationControlPanel": _simulation_control_panels,
    "QSimulationView": _simulation_view,
    "QSimulabWindow": _simulab_window,
    "QSimulationPanel": _simulation_panel,
}


def image_name(class_name: str) -> str:
    """Rend le nom de fichier d'une classe : `QRealDial` donne `q_real_dial.png`."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", class_name).lower() + ".png"


def _pause(milliseconds: int) -> None:
    """Laisse tourner la boucle d'événements pendant la durée donnée."""
    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def _wait_for_latex(label: QLatexLabel) -> None:
    """Attend la fin du rendu d'un `QLatexLabel`, avec un délai maximal."""
    if label.renderState() != QLatexLabel.RenderState.Pending:
        return
    loop = QEventLoop()
    label.renderStateChanged.connect(loop.quit)
    QTimer.singleShot(_LATEX_TIMEOUT_MS, loop.quit)
    loop.exec()


def _capture(widgets: dict[str, QWidget], hovered: bool = False, settle_ms: int = 0) -> dict[str, QPixmap]:
    """Rend chaque widget seul, à sa taille naturelle, avec sa marge.

    Les widgets d'une série s'affichent ensemble et se rendent l'un après
    l'autre, sans événement entre deux rendus : ils montrent le même instant.

    Args:
        widgets: Les widgets à rendre, par le nom de leur image.
        hovered: Rendre les widgets comme survolés, sans pointeur visible.
        settle_ms: Le temps laissé aux widgets avant la capture, par exemple à un moteur de simulation.

    Returns:
        Les images, par leur nom.
    """
    # Each widget is shown in a window, but only the widget is rendered: the
    # minimum width of a window must not stretch it.
    frames: list[QWidget] = []
    for widget in widgets.values():
        frame = QWidget()
        layout = QVBoxLayout(frame)
        layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        frame.show()
        frames.append(frame)
    QApplication.processEvents()
    for widget, frame in zip(widgets.values(), frames):
        if isinstance(widget, QLatexLabel):
            _wait_for_latex(widget)
            # The rendered formula changes the size hint: the window must follow.
            frame.adjustSize()
            QApplication.processEvents()
    # No focus: no text cursor nor focus frame in the image.
    focused = QApplication.focusWidget()
    if focused is not None:
        focused.clearFocus()
    if hovered:
        for widget in widgets.values():
            # The style reads State_MouseOver from this attribute: no real pointer is needed.
            widget.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, True)
            QApplication.sendEvent(widget, QEnterEvent(QPointF(5, 5), QPointF(5, 5), QPointF(5, 5)))
            widget.update()
        _pause(_HOVER_DELAY_MS)  # the style animates the change of state
    if settle_ms > 0:
        _pause(settle_ms)
    QApplication.processEvents()
    # A size hint may grow once the widget is shown and polished, as that of a control panel in a column: each
    # widget takes its natural size again before it is rendered.
    # resize, not adjustSize: adjustSize keeps a window within a share of the screen, small offscreen.
    for frame in frames:
        frame.resize(frame.sizeHint())
    QApplication.processEvents()
    # A control panel reads its measures on its own timer: read now, the panels of a series show the same ones.
    for widget in widgets.values():
        if isinstance(widget, QSimulationControlPanel):
            widget.refreshMeasures()

    pixmaps: dict[str, QPixmap] = {}
    for name, widget in widgets.items():
        size = widget.size().grownBy(QMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN))
        ratio = widget.devicePixelRatioF()
        pixmap = QPixmap(round(size.width() * ratio), round(size.height() * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(widget.palette().window().color())
        widget.render(pixmap, QPoint(_MARGIN, _MARGIN))
        pixmaps[name] = pixmap
    for frame in frames:
        frame.close()
        frame.deleteLater()
    return pixmaps


def _update_catalogue(widths: dict[str, int]) -> None:
    """Règle la largeur d'affichage des images produites, dans l'index et dans chaque fiche du catalogue."""
    for page in sorted(_DOC_DIR.glob("*.md")):
        text = page.read_text(encoding="utf-8")
        for file_name, width in widths.items():
            pattern = rf'(<img src="images/{re.escape(file_name)}" width=")\d+(")'
            text = re.sub(pattern, rf"\g<1>{width}\g<2>", text)
        page.write_text(text, encoding="utf-8")


def main(names: list[str]) -> int:
    """Produit les images demandées, ou toutes si aucun nom n'est donné."""
    unknown = [name for name in names if name not in _BUILDERS]
    if unknown:
        print(f"Unknown widgets: {', '.join(unknown)}", file=sys.stderr)
        return 1
    # Same scale and same light theme on every machine: the images must not
    # depend on the screen nor on the system theme.
    # A 100 % screen (96 DPI) magnified by `_PIXEL_RATIO`.
    os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"
    os.environ["QT_FONT_DPI"] = "96"
    os.environ["QT_SCALE_FACTOR"] = str(_PIXEL_RATIO)
    # instance() is typed as a QCoreApplication; this script only ever creates a QApplication.
    app = cast(QApplication, QApplication.instance() or QApplication(sys.argv[:1]))
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    use_windows_font()  # natively nothing changes; offscreen, the font of Windows instead of none
    _install_fixed_load_meter(app)
    _IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    widths: dict[str, int] = {}
    for name in names or list(_BUILDERS):
        built = _BUILDERS[name]()
        widgets = built if isinstance(built, dict) else {image_name(name): built}
        pixmaps = _capture(widgets, name in _HOVERED, _SETTLE_MS.get(name, 0))
        if name in _EXTRA_IMAGES:
            pixmaps |= _EXTRA_IMAGES[name]()
        while _engines:
            _engines.pop().shutdown()
        while _views:
            view = _views.pop()
            view.close()
            view.deleteLater()
        # A series shows its images side by side or one under the other: all at the same reduced scale.
        scale = _SERIES_SCALE if isinstance(built, dict) else _SHOWN_SCALES.get(name, 1.0)
        for file_name, pixmap in pixmaps.items():
            path = _IMAGES_DIR / file_name
            if not pixmap.save(str(path)):
                print(f"Cannot write {path}", file=sys.stderr)
                return 1
            widths[path.name] = round(pixmap.width() / _PIXEL_RATIO * scale)
            print(f"{path.name}: {pixmap.width()} x {pixmap.height()}, shown {widths[path.name]} wide")
    _update_catalogue(widths)
    del app
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
