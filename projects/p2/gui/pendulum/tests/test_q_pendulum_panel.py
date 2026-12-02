"""Tests du panneau du pendule et de sa vue : le contrat de la base, les réglages, les graphiques, le dessin.

Lancement, depuis sf3, avec le venv du projet :
    python -m unittest discover -s projects/p2/gui/pendulum -p "test_*.py" -t .
"""

from __future__ import annotations

import json
import math
import unittest

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRect, QRectF, QSize, QTimer
# Qt of QtGui: the one of QtCore, with mightBeRichText.
from PySide6.QtGui import QColor, QImage, QPainter, Qt
from PySide6.QtWidgets import QCheckBox, QDoubleSpinBox, QSpinBox, QTabWidget, QWidget

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.widgets import PanelTestCase
from edustem.pyside6.simulab.widgets.panel_tool_tip import toolTipBounds

from ....model.pendulum.pendulum import Pendulum, PendulumParameters
from ..q_pendulum_panel import QPendulumPanel, _grownRange  # pyright: ignore[reportPrivateUsage]
from ..q_pendulum_view import QPendulumView, _forceText, _roundForce  # pyright: ignore[reportPrivateUsage]

RunState = QSimulationEngine.RunState


def child(panel: QPendulumPanel, name: str) -> QWidget:
    """Le widget enfant de *panel* nommé *name*."""
    widget = panel.findChild(QWidget, name)
    assert widget is not None, name
    return widget


def curves(panel: QPendulumPanel, plotName: str) -> list[pg.PlotDataItem]:
    """Les courbes du graphique *plotName*."""
    plot = panel.findChild(pg.PlotWidget, plotName)
    assert plot is not None, plotName
    return plot.getPlotItem().listDataItems()


def shownPanel(test: PanelTestCase) -> QPendulumPanel:
    """Un panneau suivi par *test* et montré : son minuteur retrace les graphiques, comme dans un onglet visible."""
    panel = test.track(QPendulumPanel())
    panel.show()
    return panel


def plottedTimes(panel: QPendulumPanel) -> np.ndarray:
    """Les temps de la courbe de l'énergie cinétique, tels que le graphique les a reçus."""
    data = curves(panel, "energyPlot")[0].xData
    return np.empty(0) if data is None else np.asarray(data)


def refreshedTimes(panel: QPendulumPanel) -> np.ndarray:
    """Les temps tracés après un rafraîchissement des graphiques, appelé ici : le test n'attend pas le minuteur."""
    panel._QPendulumPanel__refreshPlots()  # pyright: ignore[reportAttributeAccessIssue]
    return plottedTimes(panel)


def plotsShowEveryStep(panel: QPendulumPanel) -> bool:
    """Vrai si les graphiques, rafraîchis ici, montrent chaque pas jusqu'au dernier instantané livré.

    L'instantané est relu à chaque appel, jamais retenu : celui d'une
    pause, par exemple, peut arriver après le `runStateChanged` de l'arrêt.
    """
    last = panel.engine().lastSnapshot()
    return last is not None and len(refreshedTimes(panel)) == last.stepCount + 1


def plotState(panel: QPendulumPanel) -> str:
    """Le nombre d'échantillons tracés et le dernier instantané livré, pour le message d'un échec."""
    last = panel.engine().lastSnapshot()
    reached = "no snapshot" if last is None else f"last snapshot at step {last.stepCount}, t = {last.time:.3f} s"
    return f"{len(plottedTimes(panel))} samples plotted, {reached}, {panel.engine().runState().name}"


def stepUntil(test: PanelTestCase, panel: QPendulumPanel, seconds: float) -> None:
    """Calcule pas à pas jusqu'à *seconds* de temps simulé, puis attend que les graphiques montrent chaque pas.

    Une commande `QSimulationEngine.stepOnce` par pas : le nombre de pas est
    connu d'avance. Une marche, arrêtée quand l'interface voit le temps
    dépasser *seconds*, en compte d'autant plus que la machine est chargée.
    Au-delà de `QPendulumPanel._Envelope.Columns` pas, les courbes
    réduites ne montreraient plus chaque pas.
    """
    engine = panel.engine()
    test.assertTrue(test.waitUntil(lambda: engine.lastSnapshot() is not None))
    target = round(seconds / engine.lastSnapshot().dt)
    for _ in range(target - engine.lastSnapshot().stepCount):
        engine.stepOnce()
    # One snapshot per step: a loaded machine may take a few seconds to compute and deliver them.
    test.assertTrue(test.waitUntil(lambda: engine.lastSnapshot().stepCount == target and plotsShowEveryStep(panel),
                                    20000), plotState(panel))


def axisRanges(panel: QPendulumPanel) -> dict[str, list[list[float]]]:
    """Les étendues des axes de chaque graphique, par nom, après un rafraîchissement des graphiques, appelé ici."""
    panel._QPendulumPanel__refreshPlots()  # pyright: ignore[reportAttributeAccessIssue]
    return {plot.objectName(): plot.getPlotItem().getViewBox().viewRange()
            for plot in panel.findChildren(pg.PlotWidget)}


def zoom(panel: QPendulumPanel) -> None:
    """Zoome et déplace chaque graphique comme la souris, puis l'ajuste aux données comme le bouton « A »."""
    for plot in panel.findChildren(pg.PlotWidget):
        box = plot.getPlotItem().getViewBox()
        box.scaleBy((0.5, 0.5))
        box.translateBy(x=1.0, y=1.0)
        box.enableAutoRange()


def colors(view: QPendulumView, top: int = 0) -> set[str]:
    """Les couleurs des pixels d'une image de *view*, de la ligne *top* vers le bas."""
    image = view.renderImage()
    return {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(top, image.height())}


class ContractTest(PanelTestCase):
    """Le panneau contre le contrat de sa base."""

    def testCheckPanelFindsNoProblem(self) -> None:
        panel = self.track(QPendulumPanel())
        changes = {"nodeCount": 1, "initialAngles": [math.radians(45.0), math.radians(-30.0)], "masses": [2.0, 0.5],
                   "gravity": 3.7}
        self.assertFollowsContract(panel, changes=changes, viewChanges={"showTrace": False, "showForces": True})

    def testTheSimulationProposesTheConfiguration(self) -> None:
        panel = self.track(QPendulumPanel())
        self.assertEqual(panel.engine().config(), panel.engine().defaultConfig())
        self.assertEqual(panel.engine().config(), Pendulum().engineConfig())

    def testEveryMethodReturnsAValue(self) -> None:
        panel = self.track(QPendulumPanel())
        self.assertTrue(self.waitUntil(lambda: panel.engine().lastSnapshot() is not None))
        self.assertIsInstance(panel.view(), QPendulumView)
        table = panel.exportStateTable(panel.engine().lastSnapshot().state)
        self.assertEqual(list(table), ["x", "y", "vx", "vy", "tension"])
        self.assertTrue(all(len(field) == 2 for field in table.values()))
        tables = panel.exportPlotTables()
        self.assertEqual({key: list(table) for key, table in tables.items()},
                         {"energy-plot": ["time", "kinetic", "potential", "energy"],
                          "tension-plot": ["time", "tension1", "tension2"]})
        images = panel.exportImages()
        self.assertEqual(list(images), ["view", "energy-plot", "tension-plot"])
        for key, image in images.items():
            with self.subTest(key=key):
                self.assertEqual(image.size(), QPendulumPanel.ImageSize)
        self.assertEqual(len(panel.findChildren(pg.PlotWidget)), 2, "the export plots are not kept")
        self.assertFalse(panel.icon().isNull())
        self.assertEqual(panel.exportedFilePrefix(), "pendulum")
        self.assertTrue(panel.description().startswith("# Pendule"))
        self.assertGreater(panel.engine().tickPeriod(), 0)


class SettingsTest(PanelTestCase):
    """`updateSettings`, et les paramètres des boîtes vers le moteur et du moteur vers les boîtes."""

    def testUpdateSettingsGreysWhatResets(self) -> None:
        panel = self.track(QPendulumPanel())
        resetting = ("nodeCountBox", "angle1Box", "angle2Box", "mass1Box", "mass2Box")
        for runState, (reset, live) in {RunState.Stopped: (True, True), RunState.Running: (False, True),
                                        RunState.Error: (False, False)}.items():
            panel.updateSettings(runState)
            for name in resetting:
                with self.subTest(runState=runState, name=name):
                    self.assertEqual(child(panel, name).isEnabled(), reset)
            self.assertEqual(child(panel, "gravityBox").isEnabled(), live)

    def testOneMassGreysTheSecondNode(self) -> None:
        panel = self.track(QPendulumPanel())
        panel.importParameters({"nodeCount": 1})
        self.assertEqual((child(panel, "angle2Box").isEnabled(), child(panel, "mass2Box").isEnabled()),
                         (False, False))
        self.assertTrue(self.waitUntil(lambda: (last := panel.engine().lastSnapshot()) is not None
                                        and last.state.nodeCount == 1))
        panel.importParameters({"nodeCount": 2})
        self.assertTrue(child(panel, "angle2Box").isEnabled())

    def testDefaultParameters(self) -> None:
        panel = self.track(QPendulumPanel())
        self.assertEqual(panel.exportParameters(), {
            "nodeCount": 2, "initialAngles": [math.radians(120.0)] * 2, "masses": [1.0, 1.0], "gravity": 9.81})
        self.assertEqual(panel.exportView(), {"showTrace": True, "showForces": False})
        shown = [child(panel, name).value() for name in  # type: ignore[attr-defined]
                 ("nodeCountBox", "angle1Box", "angle2Box", "mass1Box", "mass2Box", "gravityBox")]
        self.assertEqual(shown, [2, 120.0, 120.0, 1.0, 1.0, 9.81])

    def testBoxesTakeTheBoundsOfTheFields(self) -> None:
        panel = self.track(QPendulumPanel())
        for name, low, high in (("angle1Box", -180.0, 180.0), ("angle2Box", -180.0, 180.0),
                                ("mass1Box", PendulumParameters.MinMass, PendulumParameters.MaxMass),
                                ("mass2Box", PendulumParameters.MinMass, PendulumParameters.MaxMass),
                                ("gravityBox", 0.0, PendulumParameters.MaxGravity)):
            box = child(panel, name)
            assert isinstance(box, QDoubleSpinBox)
            with self.subTest(name=name):
                self.assertEqual((box.minimum(), box.maximum()), (low, high))
        self.assertEqual(math.radians(180.0), PendulumParameters.MaxAngle, "the angle boxes stop at the bound")

    def testExperimentRoundTripsThroughJson(self) -> None:
        panel = self.track(QPendulumPanel())
        document = {"format": "simulab-experiment", "version": 1, "simulation": "Pendulum",
                    "parameters": {"nodeCount": 1, "initialAngles": [-0.5, 0.25], "masses": [4.5, 0.75],
                                   "gravity": 1.62},
                    "view": {"showTrace": False, "showForces": True}}
        panel.importExperiment(json.loads(json.dumps(document)))
        self.assertEqual(panel.exportExperiment(), document)
        self.assertEqual(child(panel, "angle1Box").value(), round(math.degrees(-0.5), 1))  # type: ignore[attr-defined]
        self.assertEqual(child(panel, "mass1Box").value(), 4.5)  # type: ignore[attr-defined]
        self.assertFalse(child(panel, "angle2Box").isEnabled(), "one mass greys the second node")

    def testInvalidExperimentAppliesNothing(self) -> None:
        cases: list[dict[str, object]] = [
            {"parameters": {"nodeCount": 3}}, {"parameters": {"nodeCount": 2.0}}, {"parameters": {"nodeCount": True}},
            {"parameters": {"masses": [0.0, 1.0]}}, {"parameters": {"initialAngles": [0.0, 4.0]}},
            {"parameters": {"gravity": "9.81"}}, {"parameters": {"masses": [1.0]}},
            {"parameters": {"nodeCount": 1, "colour": "red"}}, {"view": {"showForces": 1}},
            {"parameters": {"nodeCount": 1}, "view": {"showGrid": True}},
        ]
        for section in cases:
            with self.subTest(section=section):
                panel = self.track(QPendulumPanel())
                before = panel.exportExperiment()
                with self.assertRaises(ValueError):
                    panel.importExperiment(before | section)
                self.assertEqual(panel.exportExperiment(), before)

    def testMassesGoFromHalfAKilogramToFive(self) -> None:
        panel = self.track(QPendulumPanel())
        bounds = (PendulumParameters.MinMass, PendulumParameters.MaxMass)
        self.assertEqual(bounds, (0.5, 5.0))
        for name in ("mass1Box", "mass2Box"):
            box = child(panel, name)
            assert isinstance(box, QDoubleSpinBox)
            with self.subTest(name=name):
                self.assertEqual((box.minimum(), box.maximum()), bounds)
        for masses in ([0.4, 1.0], [1.0, 5.5], [0.1, 10.0]):
            with self.subTest(masses=masses), self.assertRaises(ValueError):
                panel.importParameters({"masses": masses})
        self.assertEqual(panel.engine().parameters().masses, (1.0, 1.0))

    def testChangeReachesTheSimulationAndIsAnnounced(self) -> None:
        panel = self.track(QPendulumPanel())
        announced: list[tuple[str, str]] = []
        panel.parameterChanged.connect(lambda label, value: announced.append((label, value)))
        box = child(panel, "mass2Box")
        assert isinstance(box, QDoubleSpinBox)
        box.setValue(3.0)
        self.assertEqual(panel.engine().parameters().masses, (1.0, 3.0))
        self.assertTrue(self.waitUntil(lambda: (last := panel.engine().lastSnapshot()) is not None
                                        and last.state.mass[1] == 3.0))
        self.assertEqual(announced, [("Masses", "1.00 kg, 3.00 kg")])

    def testABoxChangesOnlyItsElementOfTheTuple(self) -> None:
        panel = self.track(QPendulumPanel())
        # Values finer than the boxes: the other element keeps its exact value, never the one its box shows.
        panel.importParameters({"initialAngles": [0.5, 0.25], "masses": [1.234, 2.0]})
        angle2, mass2 = child(panel, "angle2Box"), child(panel, "mass2Box")
        assert isinstance(angle2, QDoubleSpinBox) and isinstance(mass2, QDoubleSpinBox)
        angle2.setValue(30.0)
        mass2.setValue(3.0)
        parameters = panel.engine().parameters()
        self.assertEqual(parameters.initialAngles, (0.5, math.radians(30.0)))
        self.assertEqual(parameters.masses, (1.234, 3.0))

    def testRestoredDefaultsReturnToTheBoxes(self) -> None:
        panel = self.track(QPendulumPanel())
        panel.importParameters({"nodeCount": 1, "gravity": 3.7})
        panel.engine().restoreDefaults()
        shown = (child(panel, "nodeCountBox").value(), child(panel, "gravityBox").value())  # type: ignore[attr-defined]
        self.assertEqual(shown, (2, 9.81))
        self.assertTrue(child(panel, "angle2Box").isEnabled())

    def testDisplaySettingsReachTheViewOnly(self) -> None:
        panel = self.track(QPendulumPanel())
        view = panel.view()
        assert isinstance(view, QPendulumView)
        announced: list[object] = []
        panel.parameterChanged.connect(lambda *values: announced.append(values))
        for name, read in (("traceBox", view.isTraceVisible), ("forcesBox", view.isForcesVisible)):
            box = child(panel, name)
            assert isinstance(box, QCheckBox)
            box.setChecked(not box.isChecked())
            self.assertEqual(read(), box.isChecked())
        self.assertEqual(announced, [])

    def testWidgetsHaveTheirTypes(self) -> None:
        panel = self.track(QPendulumPanel())
        self.assertIsInstance(child(panel, "nodeCountBox"), QSpinBox)
        self.assertIsInstance(child(panel, "angle1Box"), QDoubleSpinBox)

    def testToolTipsAreRichAndGiveTheBoundsOfTheBoxes(self) -> None:
        panel = self.track(QPendulumPanel())
        for name in ("nodeCountBox", "angle1Box", "angle2Box", "mass1Box", "mass2Box", "gravityBox", "traceBox",
                     "forcesBox", "energyPlot", "tensionPlot"):
            widget = child(panel, name)
            toolTip = widget.toolTip()
            with self.subTest(name=name):
                self.assertTrue(Qt.mightBeRichText(toolTip), "written by panelToolTip, which Qt wraps")
                bounds = toolTipBounds(widget)
                if bounds is not None:
                    self.assertTrue(all(item in toolTip for item in bounds), toolTip)
                    self.assertIn("Default", toolTip)
        self.assertIn(" 2 m.", child(panel, "nodeCountBox").toolTip(), "the length of the rods, Pendulum.Length")


class PlotsTest(PanelTestCase):
    """Les graphiques : chaque pas, les tensions, et vidés à chaque réinitialisation."""

    def runFor(self, panel: QPendulumPanel, seconds: float) -> None:
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.waitUntil(lambda: engine.lastSnapshot() is not None
                                        and engine.lastSnapshot().time > seconds))
        engine.pause()
        self.assertTrue(self.waitUntil(lambda: engine.runState() is RunState.Stopped))

    def testPlotsShowEveryStep(self) -> None:
        panel = self.track(QPendulumPanel())
        stepUntil(self, panel, 0.3)
        last = panel.engine().lastSnapshot()
        np.testing.assert_allclose(np.diff(plottedTimes(panel)), 0.002, rtol=1e-6)
        tension = curves(panel, "tensionPlot")
        self.assertEqual([len(curve.yData) for curve in tension], [last.stepCount + 1] * 2)
        self.assertAlmostEqual(float(tension[1].yData[-1]), float(last.state.tension[1]))

    def testOneMassHidesTheSecondTension(self) -> None:
        panel = shownPanel(self)
        panel.importParameters({"nodeCount": 1})
        self.assertTrue(self.waitUntil(lambda: not curves(panel, "tensionPlot")[1].isVisible()))
        self.assertEqual(list(panel.exportPlotTables()["tension-plot"]), ["time", "tension1"])

    def testResetClearsThePlots(self) -> None:
        panel = shownPanel(self)
        self.runFor(panel, 0.2)
        self.assertTrue(self.waitUntil(lambda: len(plottedTimes(panel)) > 10))
        panel.engine().reset()
        self.assertTrue(self.waitUntil(lambda: plottedTimes(panel).tolist() == [0.0]))


class RefreshTimerTest(PanelTestCase):
    """Le minuteur des graphiques : il ne tourne que pendant que le panneau est visible.

    Les tests lisent l'état du minuteur, `QTimer.isActive`, sans jamais
    attendre qu'il expire : ils ne dépendent pas de la charge de la machine.
    """

    def refreshTimer(self, panel: QPendulumPanel) -> QTimer:
        """Le minuteur privé de *panel*, atteint par son nom mangé."""
        return panel._QPendulumPanel__refreshTimer  # pyright: ignore[reportAttributeAccessIssue]

    def testRunsOnlyWhileShown(self) -> None:
        panel = self.track(QPendulumPanel())
        timer = self.refreshTimer(panel)
        self.assertFalse(timer.isActive(), "a panel never shown")
        panel.show()
        self.assertTrue(timer.isActive())
        panel.hide()
        self.assertFalse(timer.isActive())
        panel.show()
        self.assertTrue(timer.isActive())

    def testStopsInAHiddenTab(self) -> None:
        panel = self.track(QPendulumPanel())
        timer = self.refreshTimer(panel)
        tabs = QTabWidget()
        tabs.addTab(panel, "pendulum")
        tabs.addTab(QWidget(), "other")
        tabs.show()
        self.assertTrue(timer.isActive())
        tabs.setCurrentIndex(1)
        self.assertFalse(timer.isActive(), "the tab is hidden")
        tabs.setCurrentIndex(0)
        self.assertTrue(timer.isActive())
        # The panel leaves the tabs before they are deleted: track() deletes it after the test.
        tabs.removeTab(0)
        panel.setParent(None)
        tabs.deleteLater()


class EnvelopeTest(PanelTestCase):
    """L'enveloppe des courbes : chaque échantillon d'abord, puis une taille bornée qui garde les extrêmes."""

    Envelope = QPendulumPanel._Envelope  # pyright: ignore[reportPrivateUsage]

    def testHas500Columns(self) -> None:
        self.assertEqual(self.Envelope.Columns, 500)

    def testNeverExceeds1000Points(self) -> None:
        envelope = self.Envelope(("value",))
        longest = 0
        for start in range(0, 20 * self.Envelope.Columns, 7):
            time = np.arange(start, start + 7) * 0.002
            envelope.append(time, value=np.cos(time))
            plottedTime, plotted = envelope.curve("value")
            self.assertEqual(len(plottedTime), len(plotted))
            longest = max(longest, len(plotted))
        self.assertEqual(longest, 1000)

    def testShowsEverySampleUntilTheColumnsAreFull(self) -> None:
        envelope = self.Envelope(("value",))
        time = np.arange(self.Envelope.Columns - 1) * 0.002
        envelope.append(time, value=np.sin(time))
        plottedTime, plotted = envelope.curve("value")
        np.testing.assert_array_equal(plotted, np.sin(time))
        np.testing.assert_array_equal(plottedTime, time)

    def testStaysBoundedAndKeepsTheExtremes(self) -> None:
        envelope = self.Envelope(("value",))
        count = 37 * self.Envelope.Columns + 11
        time = np.arange(count) * 0.002
        values = np.sin(time)
        values[count // 3] = 50.0
        values[count // 3 + 1] = -50.0
        for start in range(0, count, 13):
            envelope.append(time[start:start + 13], value=values[start:start + 13])
        plottedTime, plotted = envelope.curve("value")
        self.assertLessEqual(len(plotted), 1000, "1000 points at most per curve")
        self.assertEqual((float(plotted.max()), float(plotted.min())), (50.0, -50.0))
        self.assertTrue(np.all(np.diff(plottedTime) >= 0.0))
        envelope.clear()
        self.assertEqual(len(envelope.curve("value")[1]), 0)

    def testEveryCurveHasAOnePixelPen(self) -> None:
        panel = self.track(QPendulumPanel())
        for plotName in ("energyPlot", "tensionPlot"):
            for curve in curves(panel, plotName):
                with self.subTest(plot=plotName):
                    pen = pg.mkPen(curve.opts["pen"])
                    self.assertLessEqual(pen.widthF(), 1.0)
                    self.assertEqual(pen.color().alpha(), 255, "opaque")
                    self.assertFalse(curve.opts["antialias"], "not smoothed")


class AxesTest(PanelTestCase):
    """Les axes : sans grille, réglés par le panneau, élargis seulement quand une courbe en sort."""

    Plots = QPendulumPanel._Plots  # pyright: ignore[reportPrivateUsage]
    Envelope = QPendulumPanel._Envelope  # pyright: ignore[reportPrivateUsage]

    def testNoGridAndNoAutoRange(self) -> None:
        panel = self.track(QPendulumPanel())
        for plot in panel.findChildren(pg.PlotWidget):
            item = plot.getPlotItem()
            with self.subTest(plot=plot.objectName()):
                self.assertFalse(any(item.getAxis(side).grid for side in ("left", "bottom")))
                self.assertEqual(item.getViewBox().state["autoRange"], [False, False])
                self.assertEqual(item.getViewBox().viewRange()[0], [0.0, QPendulumPanel.TimeAxisStart])

    def testEnergyAxisCoversTheEnergiesThenStays(self) -> None:
        panel = self.track(QPendulumPanel())
        plot = panel.findChild(pg.PlotWidget, "energyPlot")
        assert plot is not None
        box = plot.getPlotItem().getViewBox()
        stepUntil(self, panel, 0.3)
        first = box.viewRange()[1]
        self.assertLess(first[0], 0.0)
        self.assertGreater(first[1], panel.engine().lastSnapshot().state.energy)
        stepUntil(self, panel, 0.8)
        self.assertEqual(box.viewRange()[1], first, "the energies stay from 0 to E")

    def testEachResetBringsBackTheStartingAxes(self) -> None:
        panel = self.track(QPendulumPanel())
        stepUntil(self, panel, 0.0)
        start = axisRanges(panel)
        # A run with large values, zoomed with the mouse, then the starting gravity, live, and a reset.
        gravity = child(panel, "gravityBox")
        assert isinstance(gravity, QDoubleSpinBox)
        gravity.setValue(30.0)
        stepUntil(self, panel, 0.6)
        self.assertNotEqual(axisRanges(panel), start)
        zoom(panel)
        gravity.setValue(PendulumParameters().gravity)
        panel.engine().reset()
        self.assertTrue(self.waitUntil(lambda: panel.engine().lastSnapshot().stepCount == 0
                                        and axisRanges(panel) == start), axisRanges(panel))
        for plot in panel.findChildren(pg.PlotWidget):
            self.assertEqual(plot.getPlotItem().getViewBox().state["autoRange"], [False, False])

    def testTheGravityBeforeTheStartRestartsThePlots(self) -> None:
        panel = self.track(QPendulumPanel())
        stepUntil(self, panel, 0.0)
        start = axisRanges(panel)
        gravity = child(panel, "gravityBox")
        assert isinstance(gravity, QDoubleSpinBox)
        gravity.setValue(30.0)
        self.assertTrue(self.waitUntil(lambda: axisRanges(panel)["energyPlot"][1][1]
                                        > 2.0 * start["energyPlot"][1][1]), axisRanges(panel))
        # Back to the starting gravity: the axes are those of the start again, not those of g = 30.
        gravity.setValue(PendulumParameters().gravity)
        self.assertTrue(self.waitUntil(lambda: axisRanges(panel) == start), axisRanges(panel))
        self.assertEqual(plottedTimes(panel).tolist(), [0.0])

    def testTimeAxisDoublesAndResets(self) -> None:
        plots = self.Plots({"energyPlot": "E", "tensionPlot": "T"}, ("Ec", "Ep", "E", "T1", "T2"))
        envelope = self.Envelope(("kinetic", "potential", "energy", "tension1", "tension2"))
        time = np.arange(0.0, 25.0, 0.01)
        envelope.append(time, kinetic=np.sin(time) ** 2, potential=np.cos(time) ** 2, energy=np.ones(len(time)),
                        tension1=10.0 * np.cos(time), tension2=5.0 * np.sin(time))
        plots.setData(envelope, 2)
        boxes = [plot.getPlotItem().getViewBox() for plot in (plots.energy, plots.tension)]
        for box in boxes:
            self.assertEqual(box.viewRange()[0], [0.0, 4.0 * QPendulumPanel.TimeAxisStart], "doubled twice")
        low, high = boxes[1].viewRange()[1]
        self.assertTrue(low < -9.99 and high > 9.99)
        plots.resetAxes()
        for box in boxes:
            self.assertEqual(box.viewRange()[0], [0.0, QPendulumPanel.TimeAxisStart])
        for plot in (plots.energy, plots.tension):
            plot.deleteLater()

    def testGrownRangeWidensOnlyTheSideExceeded(self) -> None:
        self.assertEqual(_grownRange(None, 0.0, 10.0), (-1.0, 11.0))
        self.assertIsNone(_grownRange((-1.0, 11.0), 0.0, 10.5))
        self.assertEqual(_grownRange((-1.0, 11.0), 0.0, 20.0), (-1.0, 22.0))
        grown = _grownRange(None, 0.0, 0.0)
        assert grown is not None
        self.assertLess(grown[0], grown[1])


class ViewTest(PanelTestCase):
    """La vue : le pendule, sa trace et ses forces."""

    def stoppedView(self, panel: QPendulumPanel, seconds: float = 0.3) -> QPendulumView:
        """La vue de *panel*, en 400 × 400, après *seconds* de temps simulé, le moteur arrêté."""
        view = panel.view()
        assert isinstance(view, QPendulumView)
        view.resize(400, 400)
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.waitUntil(lambda: engine.lastSnapshot() is not None
                                        and engine.lastSnapshot().time > seconds))
        engine.pause()
        self.assertTrue(self.waitUntil(lambda: engine.runState() is RunState.Stopped))
        self.assertTrue(self.waitUntil(lambda: view.snapshot() is not None and view.snapshot().time > seconds))
        return view

    def testDrawsThePendulumAndItsTrace(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel)
        drawn = colors(view)
        self.assertTrue({QPendulumView.EndMassColor.name(), QPendulumView.RodColor.name()} <= drawn)
        for size in (QSize(200, 120), QSize(300, 300)):
            self.assertEqual(view.renderImage(size).size(), size)

    def testTraceIsOpaqueAndFades(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel, 1.0)
        mass, background = QPendulumView.EndMassColor, QPendulumView.BackgroundColor
        count = QPendulumView.TraceBands
        bands = {QColor.fromRgbF(*(weight * a + (1.0 - weight) * b for a, b in zip(
            mass.getRgbF()[:3], background.getRgbF()[:3]))).name() for weight in
            (0.75 * (count - band) / count for band in range(count))}
        withTrace = view.renderImage()
        view.setTraceVisible(False)
        without = view.renderImage()
        changed = [withTrace.pixelColor(x, y).name() for x in range(withTrace.width())
                   for y in range(withTrace.height()) if withTrace.pixel(x, y) != without.pixel(x, y)]
        self.assertGreater(len(changed), 100)
        # Without smoothing, the trace adds only the colours of its bands, except under the edges of the pendulum.
        self.assertGreater(sum(color in bands for color in changed) / len(changed), 0.9)
        self.assertGreaterEqual(len(bands & set(changed)), 6, "one second of trace: about eight bands")

    def testForcesDrawTheArrowsAndFadeThePendulum(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel)
        arrows = {QPendulumView.WeightColor.name(), QPendulumView.TensionColor.name(),
                  QPendulumView.NetForceColor.name()}
        self.assertFalse(arrows & colors(view))
        view.setForcesVisible(True)
        self.assertTrue(arrows <= colors(view))
        # Below the table of the forces, drawn in the colour of the legend.
        self.assertNotIn(QPendulumView.EndMassColor.name(), colors(view, 50), "the pendulum is faded")

    def testArrowScaleFollowsTheMasses(self) -> None:
        panel = self.track(QPendulumPanel())
        panel.importParameters({"masses": [2.0, 3.0]})
        view = panel.view()
        assert isinstance(view, QPendulumView)
        self.assertTrue(self.waitUntil(lambda: view.snapshot() is not None
                                        and view.snapshot().state.mass.tolist() == [2.0, 3.0]))
        self.assertAlmostEqual(view.newtonsPerRod(view.snapshot().state),
                               5.0 * QPendulumView.StandardGravity / QPendulumView.WeightArrowLength)

    def testPendulumKeepsItsSizeWithTheForces(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel)
        boxes: list[QRectF] = []
        fitInView = view._fitInView  # pyright: ignore[reportPrivateUsage]

        def recordingFitInView(painter: QPainter, rect: QRectF, viewport: QRectF | None = None, margin: float = 0.0,
                               yUp: bool = True) -> float:
            boxes.append(QRectF(rect))
            return fitInView(painter, rect, viewport, margin, yUp)

        view._fitInView = recordingFitInView  # type: ignore[method-assign]
        for visible in (False, True, False):
            view.setForcesVisible(visible)
            view.renderImage()
        self.assertEqual(len(boxes), 3)
        self.assertTrue(boxes[0] == boxes[1] == boxes[2], "the same box, with or without the forces")
        nodeCount = view.snapshot().state.nodeCount
        # The reach of the straight pendulum is ReachShare of the side of the box.
        self.assertAlmostEqual(nodeCount * Pendulum.Length / boxes[0].width(), QPendulumView.ReachShare)

    def blockBoxes(self, view: QPendulumView, size: QSize) -> dict[str, QRect]:
        """La boîte des pixels de chaque bloc des forces, dessiné seul à la taille *size* : le tableau, la légende,
        et la section des axes et de l'échelle."""
        scales: list[float] = []
        fitInView = view._fitInView  # pyright: ignore[reportPrivateUsage]

        def recordingFitInView(painter: QPainter, rect: QRectF, viewport: QRectF | None = None, margin: float = 0.0,
                               yUp: bool = True) -> float:
            scales.append(fitInView(painter, rect, viewport, margin, yUp))
            return scales[-1]

        view._fitInView = recordingFitInView  # type: ignore[method-assign]
        try:
            view.renderImage(size)
        finally:
            del view._fitInView
        state = view.snapshot().state
        paints = {
            "table": lambda painter: view._QPendulumView__paintTable(  # pyright: ignore[reportAttributeAccessIssue]
                painter, state),
            "legend": lambda painter: view._QPendulumView__paintLegend(  # pyright: ignore[reportAttributeAccessIssue]
                painter),
            "section": lambda painter: view._QPendulumView__paintScale(  # pyright: ignore[reportAttributeAccessIssue]
                painter, state, scales[0],
                view._QPendulumView__paintAxes(painter))}  # pyright: ignore[reportAttributeAccessIssue]
        background = np.uint32(QPendulumView.BackgroundColor.rgba())
        boxes: dict[str, QRect] = {}
        previous = view.size()
        view.resize(size)
        try:
            for name, paint in paints.items():
                image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
                image.fill(QPendulumView.BackgroundColor)
                with QPainter(image) as painter:
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    painter.setFont(view.font())
                    paint(painter)
                pixels = np.frombuffer(image.constBits(), np.uint32).reshape(size.height(), size.width())
                rows, columns = np.nonzero(pixels != background)
                boxes[name] = QRect(int(columns.min()), int(rows.min()), int(columns.max() - columns.min()) + 1,
                                    int(rows.max() - rows.min()) + 1)
        finally:
            view.resize(previous)
        return boxes

    def testBlocksTakeTheirCornersWithoutOverlap(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel)
        for size in (QSize(520, 520), QSize(600, 600), QSize(520, 400), QSize(600, 400)):
            with self.subTest(size=size):
                boxes = self.blockBoxes(view, size)
                table, legend, section = boxes["table"], boxes["legend"], boxes["section"]
                width, height = size.width(), size.height()
                self.assertTrue(table.left() >= 10 and table.top() >= 10, "the table, top left")
                # The last line of the legend ends 12 pixels above the bottom, its glyphs a few pixels higher.
                self.assertTrue(legend.left() >= 10 and height - 26 <= legend.bottom() <= height - 10,
                                "the legend, bottom left")
                self.assertTrue(width - 14 <= section.right() <= width - 10
                                and height - 26 <= section.bottom() <= height - 10, "the section, bottom right")
                self.assertLess(legend.right() + 12, section.left(), "the legend left of the section")
                self.assertLess(table.bottom() + 12, section.top(), "the table above the section")
                self.assertLess(table.bottom() + 12, legend.top(), "the table above the legend")
                self.assertTrue(60 <= section.width() <= 180 and 100 <= section.height() <= 200, section)

    def testLegendHasNoLineOfAnglesAndTheAxesTellThem(self) -> None:
        panel = self.track(QPendulumPanel())
        view = panel.view()
        assert isinstance(view, QPendulumView)
        legend = [text.text() for text in view._QPendulumView__legendTexts]  # pyright: ignore[reportAttributeAccessIssue]
        self.assertEqual(legend, ["Weight P", "Force of a rod T", "Sum of the forces ΣF"])
        axes = set(view._QPendulumView__axisTexts)  # pyright: ignore[reportAttributeAccessIssue]
        self.assertEqual(axes, {"x", "y", "0°", "90°", "180°", "−90°"})

    def testTableScaleAndLegendTakeTheirCorners(self) -> None:
        panel = self.track(QPendulumPanel())
        view = self.stoppedView(panel)
        view.setTraceVisible(False)
        background = QPendulumView.BackgroundColor.name()
        # The scale, right-aligned, above the axes, bottom right; the axes under it, in the corner.
        corners = {"table": (12, 200, 8, 40), "scale": (330, 390, 235, 275), "axes": (290, 390, 280, 390),
                   "legend": (12, 45, 320, 390)}

        def corner(image: QImage, name: str) -> set[str]:
            left, right, top, bottom = corners[name]
            return {image.pixelColor(x, y).name() for x in range(left, right) for y in range(top, bottom)}

        hidden = view.renderImage()
        self.assertEqual(set.union(*(corner(hidden, name) for name in corners)), {background})
        view.setForcesVisible(True)
        shown = view.renderImage()
        self.assertIn(QPendulumView.PivotColor.name(), corner(shown, "table"),
                      "the table of the forces, top left, in the colour of the legend")
        self.assertFalse({QPendulumView.WeightColor.name(), QPendulumView.TensionColor.name()} & corner(shown, "table"),
                         "the colours of the forces stay with the arrows")
        self.assertIn(QPendulumView.PivotColor.name(), corner(shown, "scale"), "the scale, bottom right")
        self.assertIn(QPendulumView.PivotColor.name(), corner(shown, "axes"), "the axes, bottom right")
        legend = corner(shown, "legend")
        self.assertTrue({QPendulumView.WeightColor.name(), QPendulumView.TensionColor.name(),
                         QPendulumView.NetForceColor.name()} <= legend, "the legend, bottom left")

    def testScaleIsTheLargestRoundForceUnderTheWeight(self) -> None:
        for limit, force in ((19.62, 10.0), (29.43, 20.0), (0.981, 0.5), (20.0, 20.0), (100.0, 100.0),
                             (196.2, 100.0), (5.0, 5.0), (4.99, 2.0)):
            with self.subTest(limit=limit):
                self.assertAlmostEqual(_roundForce(limit), force)

    def testForceTextKeepsEveryCharacterInPlace(self) -> None:
        texts = {(0.0, -9.81): "[   9.8 N,    0°]", (1.0, 0.0): "[   1.0 N,   90°]",
                 (-2.0, 0.0): "[   2.0 N,  -90°]", (0.0, 5.0): "[   5.0 N,  180°]",
                 (-1e-12, 5.0): "[   5.0 N,  180°]", (0.0, 0.0): "[   0.0 N,      ]",
                 (9999.9, 0.0): "[9999.9 N,   90°]", (-0.5, -0.5): "[   0.7 N,  -45°]",
                 (48975.6, 0.0): "[48975.6 N,   90°]"}
        for (fx, fy), text in texts.items():
            with self.subTest(force=(fx, fy)):
                self.assertEqual(_forceText(fx, fy, "."), text)
        self.assertEqual(_forceText(0.0, -9.81, ","), "[   9,8 N,    0°]", "the decimal point of the locale")

    def testRenderImageOfAPanelNeverShown(self) -> None:
        panel = self.track(QPendulumPanel())
        view = panel.view()
        assert isinstance(view, QPendulumView)
        self.assertTrue(self.waitUntil(lambda: view.snapshot() is not None))
        self.assertEqual(view.renderImage().size(), view.sizeHint())


if __name__ == "__main__":
    unittest.main()
