"""Tests of `QChainPendulumPanel` and `QChainPendulumView`: the panel contract, then the settings and the plots.

Run (from new/sf3, with the project venv):
    python -m unittest discover -s projects/p2/gui/chain_pendulum -p "test_*.py" -t .
"""

from __future__ import annotations

import json
import math
import unittest
from typing import Any, override

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QImage, QPainter, QPalette
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QLabel, QPushButton, QSlider, QSpinBox,
                               QWidget)

from edustem.pyside6.simulation.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulation.widgets import PanelTestCase

from ....model.chain_pendulum.chain_pendulum import ChainPendulum
from ..q_chain_pendulum_panel import QChainPendulumPanel
from ..q_chain_pendulum_view import QChainPendulumView

RunState = QSimulationEngine.RunState

ResetNames = ("integratorBox", "stepBox", "nodeCountBox", "lengthBox", "massBox", "angleBox")
LiveNames = ("gravityBox", "dampingBox")
DisplayNames = ("traceBox", "allTracesBox", "traceNodeSlider", "clearTraceButton", "transparencySlider")


def child(panel: QChainPendulumPanel, name: str) -> QWidget:
    """The child widget of *panel* named *name*."""
    widget = panel.findChild(QWidget, name)
    assert widget is not None, name
    return widget


def curve(panel: QChainPendulumPanel, plotName: str, index: int = 0) -> pg.PlotDataItem:
    """The curve *index* of the plot *plotName*."""
    plot = panel.findChild(pg.PlotWidget, plotName)
    assert plot is not None, plotName
    return plot.getPlotItem().listDataItems()[index]


def plottedTimes(panel: QChainPendulumPanel) -> np.ndarray:
    """The times of the kinetic energy curve, as given to the plot (before any downsampling)."""
    data = curve(panel, "energyPlot").xData
    return np.empty(0) if data is None else np.asarray(data)


class ContractTest(PanelTestCase):
    """The panel against the contract of its base, by `assert_follows_contract`."""

    def testCheckPanelFindsNoProblem(self) -> None:
        panel = self.track(QChainPendulumPanel())
        changes = {"integrator": "semi-implicit-euler", "dt": 0.002, "nodeCount": 3, "length": 0.75,
                   "mass": 2.0, "initialAngle": 90.0, "gravity": 5.0, "damping": 0.1, "allNodeTraces": True,
                   "pendulumTransparency": 40}
        self.assert_follows_contract(panel, changes=changes)

    def testEveryMethodReturnsAValue(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.assertTrue(self.wait_until(lambda: panel.engine().lastSnapshot() is not None))
        self.assertIsInstance(panel.view(), QChainPendulumView)
        table = panel.exportStateTable(panel.engine().lastSnapshot().state)
        self.assertEqual(list(table), ["theta", "omega", "x", "y"])
        self.assertTrue(all(len(field) == QChainPendulumPanel.DefaultNodeCount for field in table.values()))
        tables = panel.exportPlotTables()
        self.assertEqual({key: list(table) for key, table in tables.items()},
                         {"energy-plot": ["time", "kinetic", "potential", "energy"], "drift-plot": ["time", "drift"],
                          "phase-plot": ["time", "theta1", "omega1"]})
        images = panel.exportImages()
        self.assertEqual(list(images), ["view", "energy-plot", "drift-plot", "phase-plot"])
        self.assertTrue(set(tables) < set(images), "a plot file sits beside its image")
        self.assertTrue(all(not image.isNull() for image in images.values()))
        self.assertIsNotNone(panel.exportParameters())
        icon = panel.icon()
        self.assertIsNotNone(icon)
        self.assertFalse(icon.isNull())
        self.assertEqual(panel.exportedFilePrefix(), "chain-pendulum")

    def testIdentityTexts(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.assertEqual(panel.shortTitle(), "N-node pendulum")
        self.assertTrue(panel.longTitle().startswith(panel.shortTitle()))
        self.assertNotIn("\n", panel.summary())
        self.assertTrue(panel.description().startswith("# Pendule à N nœuds"))

    def testEngineTickIsPaced(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.assertGreater(panel.engine().tickPeriod(), 0)


class SettingsTest(PanelTestCase):
    """updateSettings, and the parameters to and from the widgets."""

    def assertEnabled(self, panel: QChainPendulumPanel, names: tuple[str, ...], enabled: bool) -> None:
        for name in names:
            with self.subTest(name=name, enabled=enabled):
                self.assertEqual(child(panel, name).isEnabled(), enabled)

    def testUpdateSettingsFollowsTheAdvisedRule(self) -> None:
        panel = self.track(QChainPendulumPanel())
        expected = {RunState.Stopped: (True, True), RunState.Running: (False, True), RunState.Error: (False, False)}
        for runState, (resetting, live) in expected.items():
            panel.updateSettings(runState)
            self.assertEnabled(panel, ResetNames, resetting)
            self.assertEnabled(panel, LiveNames, live)
            self.assertEnabled(panel, DisplayNames, True)

    def testUpdateSettingsFollowsTheEngine(self) -> None:
        panel = self.track(QChainPendulumPanel())
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.runState() is RunState.Running))
        self.assertEnabled(panel, ResetNames, False)
        self.assertEnabled(panel, LiveNames, True)
        engine.pause()
        self.assertTrue(self.wait_until(lambda: engine.runState() is RunState.Stopped))
        self.assertEnabled(panel, ResetNames, True)

    def testDefaultParameters(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.assertEqual(panel.exportParameters(), {
            "integrator": "rk4", "dt": 0.005, "nodeCount": 4, "length": 1.0, "mass": 1.0, "initialAngle": 120.0,
            "gravity": 9.81, "damping": 0.0, "allNodeTraces": False, "pendulumTransparency": 0})

    def testParametersRoundTripThroughJson(self) -> None:
        panel = self.track(QChainPendulumPanel())
        values = {"integrator": "explicit-euler", "dt": 0.0003, "nodeCount": 7, "length": 0.35, "mass": 4.5,
                  "initialAngle": -45.5, "gravity": 1.62, "damping": 0.125, "allNodeTraces": True,
                  "pendulumTransparency": 65}
        panel.importParameters(json.loads(json.dumps(values)))
        self.assertEqual(panel.exportParameters(), values)
        self.assertEqual(json.loads(json.dumps(panel.exportParameters())), values)

    def testPartialParametersChangeOnlyTheirKeys(self) -> None:
        panel = self.track(QChainPendulumPanel())
        before = panel.exportParameters()
        panel.importParameters({"mass": 3.0})
        self.assertEqual(panel.exportParameters(), before | {"mass": 3.0})

    def testInvalidParametersApplyNone(self) -> None:
        cases: list[dict[str, object]] = [
            {"nodeCount": 3, "mass": -1.0}, {"nodeCount": 3, "colour": "red"}, {"nodeCount": 3.0},
            {"nodeCount": True}, {"nodeCount": ChainPendulum.MAX_NODE_COUNT + 1}, {"integrator": "verlet"},
            {"integrator": 2}, {"dt": 0.05}, {"dt": "0.005"}, {"gravity": float("nan")}, {"damping": False},
            {"nodeCount": 3, "allNodeTraces": 1}, {"pendulumTransparency": 101}, {"pendulumTransparency": -1},
            {"pendulumTransparency": True}, {"pendulumTransparency": 50.0},
        ]
        for values in cases:
            with self.subTest(values=values):
                panel = self.track(QChainPendulumPanel())
                before = panel.exportParameters()
                with self.assertRaises(ValueError):
                    panel.importParameters(values)
                self.assertEqual(panel.exportParameters(), before)

    def testChangeReachesTheSimulationAndIsAnnounced(self) -> None:
        panel = self.track(QChainPendulumPanel())
        announced: list[tuple[str, str]] = []
        panel.parameterChanged.connect(lambda label, value: announced.append((label, value)))
        panel.importParameters({"nodeCount": 2, "length": 0.5})
        engine = panel.engine()
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot() is not None
                                  and engine.lastSnapshot().state.node_count == 2
                                  and engine.lastSnapshot().state.length == 0.5))
        # The value follows the decimal separator of the locale, as the spin boxes do.
        self.assertEqual(announced, [("Nodes", "2"), ("Length", f"{panel.locale().toString(0.5, 'f', 2)} m")])

    def testLiveSettingKeepsTheRunGoing(self) -> None:
        panel = self.track(QChainPendulumPanel())
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.runState() is RunState.Running))
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot().step_count > 20))
        panel.importParameters({"gravity": 3.0})
        steps = engine.lastSnapshot().step_count
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot().step_count > steps + 20))
        self.assertIs(engine.runState(), RunState.Running)


class PlotsTest(PanelTestCase):
    """The plots: every step, and emptied by every reset."""

    def runFor(self, panel: QChainPendulumPanel, seconds: float) -> None:
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot() is not None
                                        and engine.lastSnapshot().time > seconds))
        engine.pause()
        self.assertTrue(self.wait_until(lambda: engine.runState() is RunState.Stopped))

    def waitForPlottedTimes(self, panel: QChainPendulumPanel, condition: Any) -> np.ndarray:
        self.assertTrue(self.wait_until(lambda: condition(plottedTimes(panel))), plottedTimes(panel))
        return plottedTimes(panel)

    def testInitialStateIsPlotted(self) -> None:
        panel = self.track(QChainPendulumPanel())
        times = self.waitForPlottedTimes(panel, lambda times: len(times) == 1)
        self.assertEqual(times.tolist(), [0.0])

    def testPlotsShowEveryStep(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.runFor(panel, 0.5)
        last = panel.engine().lastSnapshot()
        times = self.waitForPlottedTimes(panel, lambda times: len(times) == last.step_count + 1)
        np.testing.assert_allclose(np.diff(times), 0.005, rtol=1e-6)
        self.assertAlmostEqual(times[-1], last.time, places=9)
        # Every curve has one sample per step; the phase space covers the whole run, shorter than its window.
        for plotName, count in (("energyPlot", 3), ("driftPlot", 1), ("phasePlot", 1)):
            for index in range(count):
                with self.subTest(plot=plotName, curve=index):
                    self.assertEqual(len(curve(panel, plotName, index).xData), len(times))

    def testResetClearsThePlots(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.runFor(panel, 0.3)
        self.waitForPlottedTimes(panel, lambda times: len(times) > 10)
        panel.engine().reset()
        times = self.waitForPlottedTimes(panel, lambda times: len(times) == 1)
        self.assertEqual(times.tolist(), [0.0])

    def testResettingSettingClearsThePlots(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.runFor(panel, 0.3)
        self.waitForPlottedTimes(panel, lambda times: len(times) > 10)
        panel.importParameters({"integrator": "semi-implicit-euler"})
        times = self.waitForPlottedTimes(panel, lambda times: len(times) == 1)
        self.assertEqual(times.tolist(), [0.0])

    def testResetWhileRunningClearsThePlots(self) -> None:
        panel = self.track(QChainPendulumPanel())
        engine = panel.engine()
        engine.start()
        self.waitForPlottedTimes(panel, lambda times: len(times) > 10)
        engine.reset()
        # The reset stops the engine; the plots start over from the initial state.
        times = self.waitForPlottedTimes(panel, lambda times: len(times) == 1)
        self.assertEqual(times.tolist(), [0.0])
        self.assertTrue(self.wait_until(lambda: engine.runState() is RunState.Stopped))

    def testClearPlotsEmptiesThemAtOnce(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.waitForPlottedTimes(panel, lambda times: len(times) == 1)
        panel.clearPlots()
        self.assertEqual(len(plottedTimes(panel)), 0)


class PlotLookTest(PanelTestCase):
    """The legend of the energies stays off the curves; the plots follow the palette."""

    def testEnergyLegendSitsUnderTheCurves(self) -> None:
        panel = self.track(QChainPendulumPanel())
        panel.resize(1200, 700)
        panel.show()
        self.assertTrue(self.wait_until(lambda: panel.isVisible()))
        item = panel.findChild(pg.PlotWidget, "energyPlot").getPlotItem()
        legends = [child for child in item.childItems() if isinstance(child, pg.LegendItem)]
        self.assertEqual(len(legends), 1)
        legend = legends[0]
        self.assertEqual([label.text for _, label in legend.items], ["Kinetic Ec", "Potential Ep", "Total E"])
        view = item.getViewBox().sceneBoundingRect()
        self.assertGreaterEqual(legend.sceneBoundingRect().top(), view.bottom(), "the legend is under the curves")

    def testPlotsFollowAPaletteChange(self) -> None:
        panel = self.track(QChainPendulumPanel())
        palette = panel.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor("#101820"))
        palette.setColor(QPalette.ColorRole.Text, QColor("#f0e0c0"))
        panel.setPalette(palette)
        for plotName in ("energyPlot", "driftPlot", "phasePlot"):
            with self.subTest(plot=plotName):
                plot = panel.findChild(pg.PlotWidget, plotName)
                self.assertEqual(plot.backgroundBrush().color().name(), "#101820")
                self.assertEqual(plot.getAxis("left").textPen().color().name(), "#f0e0c0")
        self.assertEqual(curve(panel, "energyPlot", 2).opts["pen"].color().name(), "#f0e0c0", "the total energy")


class DisplayTest(PanelTestCase):
    """The display settings: they act on the view, and announce themselves."""

    def testClearingTheTraceAnnouncesItself(self) -> None:
        panel = self.track(QChainPendulumPanel())
        messages: list[str] = []
        panel.messageRequested.connect(messages.append)
        child(panel, "clearTraceButton").click()
        self.assertEqual(messages, ["Trace cleared"])

    def testTraceBoxShowsAndHidesTheTrace(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        box = child(panel, "traceBox")
        assert isinstance(box, QCheckBox)
        self.assertTrue(view.isTraceVisible())
        box.setChecked(False)
        self.assertFalse(view.isTraceVisible())

    def testTheSliderChoosesTheTracedNode(self) -> None:
        # Session 5, C10: a display setting, through the view only; at the end, the last node.
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        slider = child(panel, "traceNodeSlider")
        assert isinstance(slider, QSlider)
        self.assertEqual((slider.minimum(), slider.maximum(), slider.value()), (1, 4, 4))
        self.assertEqual(view.traceNode(), -1)
        slider.setValue(2)
        self.assertEqual(view.traceNode(), 1)
        slider.setValue(4)
        self.assertEqual(view.traceNode(), -1)

    def testTheLastNodeStaysTheLastWhenNChanges(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        slider = child(panel, "traceNodeSlider")
        nodes = child(panel, "nodeCountBox")
        assert isinstance(slider, QSlider) and isinstance(nodes, QSpinBox)
        nodes.setValue(6)
        self.assertEqual((slider.maximum(), slider.value(), view.traceNode()), (6, 6, -1), "at the end, it follows N")
        slider.setValue(3)
        nodes.setValue(8)
        self.assertEqual((slider.value(), view.traceNode()), (3, 2), "elsewhere, it keeps its rank")
        nodes.setValue(2)
        self.assertEqual((slider.value(), view.traceNode()), (2, -1), "brought back to N, it is at the end")

    def testDisplaySettingsBypassTheEngine(self) -> None:
        # T-313: display settings act on the view only; they neither call modify() nor emit parameterChanged.
        panel = self.track(QChainPendulumPanel())
        engine = panel.engine()
        announced: list[tuple[str, str]] = []
        modifications: list[object] = []
        panel.parameterChanged.connect(lambda label, value: announced.append((label, value)))
        originalModify = engine.modify

        def recordingModify(*args: Any, **kwargs: Any) -> None:
            modifications.append(args)
            originalModify(*args, **kwargs)

        engine.modify = recordingModify  # type: ignore[method-assign]
        try:
            panel.importParameters({"allNodeTraces": True, "pendulumTransparency": 70})
            box = child(panel, "allTracesBox")
            slider = child(panel, "transparencySlider")
            assert isinstance(box, QCheckBox) and isinstance(slider, QSlider)
            box.setChecked(False)
            slider.setValue(10)
        finally:
            del engine.modify
        self.assertEqual((announced, modifications), ([], []))

    def testAllTracesBoxReachesTheView(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        box = child(panel, "allTracesBox")
        trace = child(panel, "traceBox")
        assert isinstance(box, QCheckBox) and isinstance(trace, QCheckBox)
        self.assertEqual((box.isChecked(), view.isAllTracesVisible()), (False, False))
        box.setChecked(True)
        self.assertTrue(view.isAllTracesVisible())
        # The traces of all nodes extend the trace: greyed while it is hidden.
        trace.setChecked(False)
        self.assertFalse(box.isEnabled())
        trace.setChecked(True)
        self.assertTrue(box.isEnabled())

    def testTransparencySliderReachesTheView(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        slider = child(panel, "transparencySlider")
        assert isinstance(slider, QSlider)
        self.assertEqual((slider.minimum(), slider.maximum(), slider.value()), (0, 100, 0))
        self.assertEqual(view.pendulumOpacity(), 1.0)
        slider.setValue(35)
        self.assertAlmostEqual(view.pendulumOpacity(), 0.65)
        slider.setValue(100)
        self.assertEqual(view.pendulumOpacity(), 0.0)
        labels = [label.text() for label in panel.findChildren(QLabel) if label.text().endswith("%")]
        self.assertEqual(labels, ["100 %"])

    def testWidgetsHaveTheirTypes(self) -> None:
        panel = self.track(QChainPendulumPanel())
        for name, kind in (("integratorBox", QComboBox), ("nodeCountBox", QSpinBox), ("stepBox", QDoubleSpinBox),
                           ("clearTraceButton", QPushButton)):
            with self.subTest(name=name):
                self.assertIsInstance(child(panel, name), kind)


class ViewTest(PanelTestCase):
    """The view alone: a drawing with its trace."""

    def testDrawsARunningChain(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        view.resize(300, 300)
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot() is not None and engine.lastSnapshot().time > 0.3))
        for size in (None, QSize(200, 120)):
            with self.subTest(size=size):
                image = view.renderImage(size)
                self.assertEqual(image.size(), QSize(300, 300) if size is None else size)
                # The last node is drawn in amber somewhere in the image.
                colors = {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())}
                self.assertIn(QChainPendulumView.TracedNodeColor.name(), colors)
        view.clearTrace()
        self.assertFalse(view.renderImage().isNull())

    def testTheTraceFollowsTheChosenNode(self) -> None:
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        view.resize(300, 300)
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot() is not None and engine.lastSnapshot().time > 0.3))
        engine.pause()
        self.assertTrue(self.wait_until(lambda: engine.runState() is QSimulationEngine.RunState.Stopped))
        amber = QChainPendulumView.TracedNodeColor.name()

        def amberPixels() -> set[tuple[int, int]]:
            image = view.renderImage()
            return {(x, y) for x in range(0, image.width(), 2) for y in range(0, image.height(), 2)
                    if image.pixelColor(x, y).name() == amber}

        last = amberPixels()
        view.setTraceNode(0)
        first = amberPixels()
        self.assertTrue(first and last and first != last, "the marker and the trace move to the first node")
        view.setTraceNode(99)
        self.assertEqual(amberPixels(), last, "a rank beyond the chain traces the last node")
        with self.assertRaises(ValueError):
            view.setTraceNode(-2)

    def stoppedView(self, panel: QChainPendulumPanel) -> QChainPendulumView:
        """The view of *panel*, 300 x 300, after 0.3 simulated seconds, the engine stopped."""
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        view.resize(300, 300)
        engine = panel.engine()
        engine.start()
        self.assertTrue(self.wait_until(lambda: engine.lastSnapshot() is not None and engine.lastSnapshot().time > 0.3))
        engine.pause()
        self.assertTrue(self.wait_until(lambda: engine.runState() is QSimulationEngine.RunState.Stopped))
        self.assertTrue(self.wait_until(lambda: view.snapshot() is not None and view.snapshot().time > 0.3))
        return view

    def testAllTracesDrawOneTracePerNode(self) -> None:
        # T-313: one trace per node, each in its colour; the traced node keeps the colour of the trace.
        panel = self.track(QChainPendulumPanel())
        view = self.stoppedView(panel)
        snapshot = view.snapshot()
        assert snapshot is not None
        nodeCount = snapshot.state.node_count

        def traceColors() -> list[str]:
            image = QImage(view.size(), QImage.Format.Format_ARGB32_Premultiplied)
            painter = _QRecordingPainter(image)
            view.paintState(painter, snapshot.state)
            painter.end()
            return sorted(set(painter.colors) - {QChainPendulumView.RodColor.name()})

        traced = QChainPendulumView.TracedNodeColor.name()
        self.assertEqual(traceColors(), [traced])
        view.setAllTracesVisible(True)
        # The last node is the traced one: the others take the colours of ranks 0 to N - 2.
        others = {QChainPendulumView.OtherTraceColors[node].name() for node in range(nodeCount - 1)}
        self.assertEqual(len(traceColors()), nodeCount)
        self.assertEqual(set(traceColors()), others | {traced})
        view.setTraceVisible(False)
        self.assertEqual(traceColors(), [], "without the trace, no trace at all")

    def testOpacityFadesThePendulumOnly(self) -> None:
        # T-313: the rods and the masses fade; the pivot keeps its colour.
        panel = self.track(QChainPendulumPanel())
        view = self.stoppedView(panel)
        view.setTraceVisible(False)
        pivot = QChainPendulumView.PivotColor.name()

        def colors() -> set[str]:
            image = view.renderImage()
            return {image.pixelColor(x, y).name() for x in range(image.width()) for y in range(image.height())}

        opaque = colors()
        self.assertTrue({QChainPendulumView.TracedNodeColor.name(), QChainPendulumView.RodColor.name(),
                         pivot} <= opaque)
        view.setPendulumOpacity(0.5)
        half = colors()
        self.assertNotIn(QChainPendulumView.TracedNodeColor.name(), half)
        self.assertNotIn(QChainPendulumView.RodColor.name(), half)
        self.assertIn(pivot, half)
        view.setPendulumOpacity(0.0)
        invisible = colors()
        self.assertIn(pivot, invisible)
        self.assertLess(len(invisible), len(half), "the faded chain is still drawn; the invisible one is not")
        with self.assertRaises(ValueError):
            view.setPendulumOpacity(1.5)

    def testRenderImageOfAViewNeverShown(self) -> None:
        view = QChainPendulumView()
        self.addCleanup(view.deleteLater)
        # A top-level widget has a default size before it is shown; the image takes it, background only.
        image = view.renderImage()
        self.assertEqual(image.size(), view.size())
        self.assertEqual(image.pixelColor(0, 0), QChainPendulumView.BackgroundColor)

    def testRenderImageOfAPanelNeverShown(self) -> None:
        # Inside a panel never shown, the view has no size yet: the view alone takes its size hint.
        panel = self.track(QChainPendulumPanel())
        view = panel.view()
        assert isinstance(view, QChainPendulumView)
        self.assertTrue(self.wait_until(lambda: view.snapshot() is not None))
        self.assertTrue(view.size().isEmpty())
        self.assertEqual(view.renderImage().size(), view.sizeHint())

    def testImagesHaveTheChosenSizeWhateverTheDisplay(self) -> None:
        # T-285: the view and the three plots at ImageSize, in a panel never shown as on screen.
        panel = self.track(QChainPendulumPanel())
        self.assertTrue(self.wait_until(lambda: panel.engine().lastSnapshot() is not None))
        images = panel.exportImages()
        assert images is not None
        self.assertEqual(sorted(images), ["drift-plot", "energy-plot", "phase-plot", "view"])
        for key, image in images.items():
            with self.subTest(key=key):
                self.assertEqual(image.size(), QChainPendulumPanel.ImageSize)
                self.assertEqual(image.devicePixelRatio(), 1.0)
        # The export plots are not children of the panel: the panel keeps its three plots.
        self.assertEqual(len(panel.findChildren(pg.PlotWidget)), 3)

    def testDefaultInitialAngleIsUsed(self) -> None:
        panel = self.track(QChainPendulumPanel())
        self.assertTrue(self.wait_until(lambda: panel.engine().lastSnapshot() is not None))
        np.testing.assert_allclose(panel.engine().lastSnapshot().state.theta,
                                   [math.radians(QChainPendulumPanel.DefaultInitialAngle)] * 4)


class _QRecordingPainter(QPainter):
    """A painter that records the colour of the pen of each polyline, opacity aside."""

    def __init__(self, image: QImage) -> None:
        super().__init__(image)
        self.colors: list[str] = []

    @override
    def drawPolyline(self, *args: Any) -> None:  # type: ignore[override]
        self.colors.append(self.pen().color().name())
        super().drawPolyline(*args)


if __name__ == "__main__":
    unittest.main()
