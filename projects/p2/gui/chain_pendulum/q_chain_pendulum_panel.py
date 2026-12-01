"""Le panneau de la démo de Simulab : le pendule à N nœuds, ses réglages, sa vue et ses graphiques.

`QChainPendulumPanel` dérive de `QSimulationPanel`, la base de tout panneau de
Simulab. C'est l'exemple de référence : chaque méthode abstraite y rend une
valeur, jamais ``None``, et chaque méthode redéfinissable y est redéfinie.

Dépendances locales : la base des panneaux, `QSimulationPanel` d'edustem
(`edustem.pyside6.simulation.widgets.q_simulation_panel`), la vue
(`q_chain_pendulum_view.py`), le modèle (`model/chain_pendulum`), le moteur
de simulation d'edustem et PyQtGraph, pour les graphiques.
"""

from __future__ import annotations

import html
import math
from pathlib import Path
from typing import Any, Final, override

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QSlider, QSpinBox, QSplitter, QVBoxLayout, QWidget)

from edustem.pyside6.simulation.core.q_simulation_engine import QSimulationEngine, periodForRate
from edustem.pyside6.simulation.core.simulation_contract import Snapshot
from edustem.pyside6.simulation.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulation.widgets.q_simulation_view import QSimulationView

from ...model.chain_pendulum.chain_pendulum import ChainPendulum, ChainPendulumState
from .q_chain_pendulum_view import QChainPendulumView


class QChainPendulumPanel(QSimulationPanel[ChainPendulum]):
    """Panneau du pendule à N nœuds : les réglages à gauche, la vue au centre, les graphiques à droite.

    Le panneau crée sa simulation, un `ChainPendulum`, et la passe à la base,
    qui crée le moteur. Il cadence ensuite le tic du moteur à 60 Hz : par
    défaut, le moteur ferait un pas par tic, au plus vite, et la simulation
    filerait bien plus vite que le temps réel. Le reste est son interface,
    dans un `QSplitter` : les réglages, la vue, `QChainPendulumView`, et
    trois graphiques PyQtGraph.

    .. rubric:: Les réglages

    Chaque réglage passe par ``engine().modify(...)`` et émet
    `parameterChanged`. L'intégrateur, le pas, le nombre de nœuds, la
    longueur, la masse et l'angle initial réinitialisent la simulation
    (``reset=True``) : le moteur s'arrête et revient à l'état initial. En
    marche, `updateSettings` les grise. La gravité et
    l'amortissement s'appliquent en direct, et restent actifs en marche.
    En erreur, tout est grisé. Les réglages d'affichage ne touchent que la
    vue, sans passer par le moteur ni émettre `parameterChanged` : la trace,
    les trajectoires de tous les nœuds, le nœud suivi, l'effacement de la
    trace et la transparence du pendule. Ils restent toujours actifs, sauf
    la case des trajectoires de tous les nœuds, grisée quand la trace est
    cachée. L'effacement annonce son effet par `messageRequested`.

    Le curseur du nœud suivi va du premier nœud au dernier. Au bout, il
    suit le dernier nœud, quel que soit N : passer de 4 à 6 nœuds garde la
    trace au bout de la chaîne. Ailleurs, il garde son rang, ramené à N si
    la chaîne raccourcit. L'historique de l'état figé garde la position de
    chaque nœud : changer de nœud montre aussitôt ses dernières secondes,
    sans passer par le moteur.

    Les boîtes numériques n'appliquent leur valeur qu'à la fin de la
    saisie (`QAbstractSpinBox.keyboardTracking` faux) : taper « 12 » ne
    réinitialise pas la simulation deux fois.

    .. rubric:: Les graphiques

    Trois graphiques suivent la simulation : les énergies Ec, Ep et E, la
    dérive ΔE/E₀, et l'espace des phases θ₁–ω₁ du premier segment, sur les
    `PhaseWindowSeconds` dernières secondes. Leurs données viennent de
    l'historique de l'état figé, `ChainPendulumState.history`, qui garde
    chaque pas. Chaque instantané n'y ajoute que les pas plus récents que
    le dernier tracé : les graphiques voient chaque pas, même si les
    instantanés arrivent à intervalle irrégulier. L'infobulle de chacun dit,
    un paragraphe à la fois, ce qu'il montre, comment le lire, et ce qu'on
    doit y voir si la simulation est juste.

    La méthode est celle d'une série qui ne cesse de croître : les
    échantillons s'ajoutent à des tableaux à capacité doublée, PyQtGraph
    réduit les courbes du temps au nombre de pixels (méthode ``peak``), et
    un minuteur retrace les graphiques à `PlotRefreshRate` hertz, découplé
    des instantanés. Le signal `QSimulationEngine.simulationReset` vide les
    graphiques à chaque réinitialisation, quelle qu'en soit la source :
    `clearPlots`.

    Les graphiques prennent les couleurs de la palette, claire ou sombre, et
    les reprennent quand elle change, par exemple au passage du thème clair
    au thème sombre. Seules les courbes ont des couleurs à elles. La
    légende des énergies se place sous le graphique, sur une ligne : elle
    ne cache aucune courbe.

    .. rubric:: Exportations et importations

    `exportStateTable` rend une table à quatre champs, une ligne par nœud :
    ``theta``, ``omega``, ``x`` et ``y``. `exportPlotTables` rend une table
    par graphique, sous la clé de son image. `exportImages` rend la vue et
    les trois graphiques. `exportParameters` rend les huit réglages de la
    simulation, en unités SI, sauf l'angle initial, en degrés, comme dans sa
    boîte. Il y ajoute deux réglages d'affichage : ``allNodeTraces``, un
    booléen, et ``pendulumTransparency``, un entier de 0 à 100, en pour
    cent, comme son curseur. `importParameters` les vérifie tous avant
    d'en appliquer un.

    See Also:
        `QSimulationPanel`, `QChainPendulumView`, `ChainPendulum`.
    """

    DefaultIntegrator: Final[ChainPendulum.Integrator] = ChainPendulum.Integrator.RK4
    """L'intégrateur de départ."""
    DefaultStepMs: Final[float] = 5.0
    """Le pas de temps de départ, en millisecondes."""
    DefaultNodeCount: Final[int] = 4
    """Le nombre de nœuds de départ."""
    DefaultLength: Final[float] = 1.0
    """La longueur de départ d'un segment, en mètres."""
    DefaultMass: Final[float] = 1.0
    """La masse de départ d'un nœud, en kilogrammes."""
    DefaultInitialAngle: Final[float] = 120.0
    """L'angle initial de départ, en degrés."""
    DefaultGravity: Final[float] = 9.81
    """La gravité de départ, en mètres par seconde carrée."""
    DefaultDamping: Final[float] = 0.0
    """L'amortissement de départ, en kilogrammes par seconde."""
    DefaultAllNodeTraces: Final[bool] = False
    """Vrai si la vue trace, au départ, la trajectoire de tous les nœuds."""
    DefaultPendulumTransparency: Final[int] = 0
    """La transparence de départ du pendule, en pour cent : opaque."""
    PlotRefreshRate: Final[float] = 30.0
    """La fréquence à laquelle les graphiques se retracent, en hertz."""
    PhaseWindowSeconds: Final[float] = 30.0
    """La durée que couvre l'espace des phases, en secondes simulées."""
    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille des images exportées, en pixels, la même sur tout écran."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation aux réglages de départ, sa vue et ses graphiques.

        Args:
            parent: Le widget parent.
        """
        # The class, not self: the Qt part of the object does not exist before the base constructor.
        panel = QChainPendulumPanel
        super().__init__(ChainPendulum(node_count=panel.DefaultNodeCount, length=panel.DefaultLength,
                                       mass=panel.DefaultMass, initial_angle=math.radians(panel.DefaultInitialAngle),
                                       gravity=panel.DefaultGravity, damping=panel.DefaultDamping,
                                       dt=panel.DefaultStepMs / 1000.0, integrator=panel.DefaultIntegrator), parent)
        engine = self.engine()
        # Without a period, the engine would run one step per tick, as fast as it can.
        engine.setTickPeriod(periodForRate(60.0))

        self.__icon: QIcon | None = None
        self.__view: QChainPendulumView = QChainPendulumView()
        self.__series: QChainPendulumPanel._Series = QChainPendulumPanel._Series(
            ("time", "kinetic", "potential", "energy", "drift", "theta1", "omega1"))
        self.__plotsDirty: bool = False

        # The settings that reset the simulation, then those that apply live.
        self.__integratorBox: QComboBox = QComboBox()
        self.__stepBox: QDoubleSpinBox = _spinBox(0.1, 20.0, 1, 0.5, self.DefaultStepMs, " ms")
        self.__nodeCountBox: QSpinBox = QSpinBox()
        self.__lengthBox: QDoubleSpinBox = _spinBox(0.1, 5.0, 2, 0.1, self.DefaultLength, " m")
        self.__massBox: QDoubleSpinBox = _spinBox(0.1, 10.0, 2, 0.1, self.DefaultMass, " kg")
        self.__angleBox: QDoubleSpinBox = _spinBox(-180.0, 180.0, 1, 5.0, self.DefaultInitialAngle, " °")
        self.__gravityBox: QDoubleSpinBox = _spinBox(0.0, 30.0, 2, 0.1, self.DefaultGravity, " m/s²")
        self.__dampingBox: QDoubleSpinBox = _spinBox(0.0, 5.0, 3, 0.05, self.DefaultDamping, " kg/s")
        self.__traceBox: QCheckBox = QCheckBox(self.tr("Show the trace"))
        self.__traceNodeSlider: QSlider = QSlider(Qt.Orientation.Horizontal)
        self.__traceNodeLabel: QLabel = QLabel()
        self.__allTracesBox: QCheckBox = QCheckBox(self.tr("Trajectories of all nodes"))
        self.__transparencySlider: QSlider = QSlider(Qt.Orientation.Horizontal)
        self.__transparencyLabel: QLabel = QLabel()
        # The real-valued parameters: their box, and the factor from the unit of exportParameters() to that of the box.
        self.__realBoxes: dict[str, tuple[QDoubleSpinBox, float]] = {
            "dt": (self.__stepBox, 1000.0), "length": (self.__lengthBox, 1.0), "mass": (self.__massBox, 1.0),
            "initialAngle": (self.__angleBox, 1.0), "gravity": (self.__gravityBox, 1.0),
            "damping": (self.__dampingBox, 1.0)}

        # The title of each plot: the colours of the palette apply to it again when the palette changes.
        self.__plotTitles: dict[str, str] = {"energyPlot": self.tr("Energies"),
                                             "driftPlot": self.tr("Energy drift ΔE/E₀"),
                                             "phasePlot": self.tr("Phase space θ₁–ω₁")}
        self.__legendNames: tuple[str, str, str] = (self.tr("Kinetic Ec"), self.tr("Potential Ep"),
                                                     self.tr("Total E"))
        self.__plots: QChainPendulumPanel._Plots = QChainPendulumPanel._Plots(self.__plotTitles, self.__legendNames)
        # Each plot says, one paragraph each: what it shows, how to read it, what to see if the simulation is right.
        plotToolTips = (
            (self.__plots.energy, self.tr(
                "Kinetic energy Ec, potential energy Ep and their sum E, the total, since the last reset.\n"
                "Ec and Ep trade places as the chain swings: Ep peaks when the nodes are high, Ec when they move "
                "fast.\n"
                "Without damping, E should stay flat; with damping, it should only go down. A change of g makes it "
                "jump.")),
            (self.__plots.drift, self.tr(
                "Relative drift of the total energy, (E − E₀)/E₀, since the last reset.\n"
                "0.01 means 1 % of energy gained. Without damping, it measures the error of the integrator alone: "
                "a change of g does not count.\n"
                "It should stay close to 0: with the starting settings and Runge-Kutta 4, under 10⁻⁴ for the first "
                "30 s; with either Euler method, over 0.1 within 10 s. With damping, it goes negative.")),
            (self.__plots.phase, self.tr(
                "Angle θ₁ and angular velocity ω₁ of the first rod, over the last {0:g} simulated seconds: one "
                "point per step.\n"
                "The point turns clockwise; θ₁ reaches its extremes where ω₁ crosses 0, as the rod turns back. If "
                "the rod goes over the top, θ₁ grows past π: the angle is never brought back.\n"
                "With one node and no damping, the curve should close on itself, an ellipse at small angles; with "
                "damping, it spirals in towards rest; with explicit Euler, it spirals out. With two nodes or more, "
                "it never repeats.\n"
                "The trace of the view follows the traced node over {1:g} s.").format(
                    self.PhaseWindowSeconds, QChainPendulumView.TraceSeconds)),
        )
        for plot, text in plotToolTips:
            # A plot is a graphics view: its scene shows the tooltip of the item under the cursor.
            plot.getPlotItem().setToolTip(_wrappedToolTip(text))
        self.__plots.applyColors(self.palette())
        self.__layOut()

        engine.snapshotReady.connect(self.__view.showSnapshot)
        engine.snapshotReady.connect(self.__appendSamples)
        engine.simulationReset.connect(self.clearPlots)
        # Technique 4 of a growing series: the plots redraw on their own timer, never on each snapshot.
        self.__refreshTimer: QTimer = QTimer(self)
        self.__refreshTimer.setInterval(round(1000.0 / self.PlotRefreshRate))
        self.__refreshTimer.timeout.connect(self.__refreshPlots)
        self.__refreshTimer.start()

    # ====== API identité ======

    @override
    def shortTitle(self) -> str:
        return self.tr("N-node pendulum")

    @override
    def longTitle(self) -> str:
        return self.tr("N-node pendulum: a chain of masses joined by rigid rods")

    @override
    def summary(self) -> str:
        return self.tr("Watch chaos appear, and whether the energy is conserved, depending on the integrator "
                       "and the time step.")

    @override
    def description(self) -> str:
        """La description, lue du fichier ``description.md`` placé à côté du module, en français."""
        return Path(__file__).with_name("description.md").read_text(encoding="utf-8")

    @override
    def icon(self) -> QIcon | None:
        """Une icône dessinée : une chaîne de deux segments, le dernier nœud en ambre."""
        if self.__icon is None:
            self.__icon = _pendulumIcon()
        return self.__icon

    @override
    def exportedFilePrefix(self) -> str:
        """``chain-pendulum``, fixe : le nom des fichiers ne change pas avec la langue de l'interface."""
        return "chain-pendulum"

    # ====== API moteur ======

    @override
    def view(self) -> QSimulationView[Any] | None:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        stopped = runState is QSimulationEngine.RunState.Stopped
        for widget in (self.__integratorBox, self.__stepBox, self.__nodeCountBox, self.__lengthBox,
                       self.__massBox, self.__angleBox):
            widget.setEnabled(stopped)
        for widget in (self.__gravityBox, self.__dampingBox):
            widget.setEnabled(runState is not QSimulationEngine.RunState.Error)

    # ====== API graphiques ======

    @Slot()
    def clearPlots(self) -> None:
        """Vide les graphiques ; le panneau l'appelle à chaque `QSimulationEngine.simulationReset`.

        Le signal précède l'instantané du premier état réinitialisé : ce
        point, au temps 0, arrive ensuite et repeuple les graphiques.
        """
        self.__series.clear()
        self.__plotsDirty = True
        self.__refreshPlots()

    # ====== API exportations et importations ======

    @override
    def exportStateTable(self, state: ChainPendulumState) -> dict[str, np.ndarray] | None:
        return {"theta": state.theta, "omega": state.omega, "x": state.x, "y": state.y}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        # Every sample received so far, as the plots show them; the phase space keeps its sliding window.
        series = self.__series
        time = series.row("time").copy()
        start = int(np.searchsorted(time, time[-1] - self.PhaseWindowSeconds)) if len(time) else 0
        return {
            "energy-plot": {"time": time, "kinetic": series.row("kinetic").copy(),
                            "potential": series.row("potential").copy(), "energy": series.row("energy").copy()},
            "drift-plot": {"time": time.copy(), "drift": series.row("drift").copy()},
            "phase-plot": {"time": time[start:].copy(), "theta1": series.row("theta1")[start:].copy(),
                           "omega1": series.row("omega1")[start:].copy()},
        }

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        """La vue et les trois graphiques, chacun à `ImageSize`, quel que soit l'affichage.

        Un graphique à l'écran n'a pas de taille fiable dans un onglet jamais
        visité : chaque image vient d'un second graphique, jamais affiché,
        mis en page à la taille de l'image, qui reçoit tous les échantillons
        reçus jusqu'ici.
        """
        images = {"view": self.__view.renderImage(self.ImageSize)}
        export = QChainPendulumPanel._Plots(self.__plotTitles, self.__legendNames)
        export.applyColors(self.palette())
        export.setData(self.__series, self.PhaseWindowSeconds)
        for key, plot in zip(("energy-plot", "drift-plot", "phase-plot"), export.widgets()):
            images[key] = _renderPlot(plot, self.ImageSize)
            plot.deleteLater()
        return images

    @override
    def exportParameters(self) -> dict[str, object] | None:
        return {"integrator": self.__integratorBox.currentData(), "dt": self.__stepBox.value() / 1000.0,
                "nodeCount": self.__nodeCountBox.value(), "length": self.__lengthBox.value(),
                "mass": self.__massBox.value(), "initialAngle": self.__angleBox.value(),
                "gravity": self.__gravityBox.value(), "damping": self.__dampingBox.value(),
                "allNodeTraces": self.__allTracesBox.isChecked(),
                "pendulumTransparency": self.__transparencySlider.value()}

    @override
    def importParameters(self, values: dict[str, object]) -> None:
        """Applique des paramètres, après les avoir tous vérifiés : une erreur n'en applique aucun.

        Args:
            values: Les paramètres, tels que les rend `exportParameters`,
                complets ou partiels.

        Raises:
            ValueError: Une clé est inconnue, ou une valeur n'a pas le bon
                type ou sort des bornes de sa boîte.
        """
        checked = {key: self.__checkedParameter(key, value) for key, value in values.items()}
        # Each change goes through the widget: its signal runs the same slot as a change made by hand.
        for key, value in checked.items():
            if key == "integrator":
                self.__integratorBox.setCurrentIndex(self.__integratorBox.findData(value))
            elif key == "nodeCount":
                self.__nodeCountBox.setValue(int(value))
            elif key == "allNodeTraces":
                self.__allTracesBox.setChecked(bool(value))
            elif key == "pendulumTransparency":
                self.__transparencySlider.setValue(int(value))
            else:
                box, factor = self.__realBoxes[key]
                box.setValue(float(value) * factor)

    # ====== private ======

    class _Series:
        """Les échantillons des graphiques, une ligne par grandeur, dans un tableau à capacité doublée.

        Ajouter un échantillon ne recopie pas les précédents : quand le
        tableau est plein, sa capacité double, et il ne se recopie qu'à ce
        moment. Une ligne se lit sans copie, par une vue.
        """

        def __init__(self, names: tuple[str, ...], capacity: int = 4096) -> None:
            """Construit une série vide.

            Args:
                names: Le nom de chaque grandeur, une ligne du tableau chacune.
                capacity: La capacité de départ, en échantillons.
            """
            self.__rows: dict[str, int] = {name: index for index, name in enumerate(names)}
            self.__data: np.ndarray = np.empty((len(names), capacity))
            self.__count: int = 0

        def count(self) -> int:
            """Le nombre d'échantillons."""
            return self.__count

        def row(self, name: str) -> np.ndarray:
            """Les échantillons de la grandeur *name*, une vue sans copie."""
            return self.__data[self.__rows[name], :self.__count]

        def append(self, **quantities: np.ndarray) -> None:
            """Ajoute des échantillons : un tableau par grandeur, tous de même longueur."""
            added = len(next(iter(quantities.values())))
            needed = self.__count + added
            if needed > self.__data.shape[1]:
                grown = np.empty((self.__data.shape[0], max(2 * self.__data.shape[1], needed)))
                grown[:, :self.__count] = self.__data[:, :self.__count]
                self.__data = grown
            for name, values in quantities.items():
                self.__data[self.__rows[name], self.__count:needed] = values
            self.__count = needed

        def clear(self) -> None:
            """Vide la série, sans rendre sa mémoire."""
            self.__count = 0

    class _Plots:
        """Les trois graphiques et leurs courbes : ceux de l'écran, ou ceux d'une exportation.

        Le panneau construit un jeu pour l'écran. Chaque exportation en
        construit un second, jamais affiché, qui reçoit les mêmes données et
        se met en page à la taille de l'image.
        """

        def __init__(self, titles: dict[str, str], legendNames: tuple[str, str, str]) -> None:
            """Construit les graphiques, sans données.

            Args:
                titles: Le titre de chaque graphique, par nom d'objet.
                legendNames: Les noms de Ec, Ep et E dans la légende.
            """
            self.titles: dict[str, str] = titles
            self.energy: pg.PlotWidget = _createPlot("energyPlot")
            self.drift: pg.PlotWidget = _createPlot("driftPlot")
            self.phase: pg.PlotWidget = _createPlot("phasePlot")
            self.kinetic: pg.PlotDataItem = self.energy.plot(pen=pg.mkPen("#d1495b", width=1.5), antialias=True)
            self.potential: pg.PlotDataItem = self.energy.plot(pen=pg.mkPen("#2e86ab", width=1.5), antialias=True)
            # The colour of the total energy is the text colour of the palette (applyColors).
            self.total: pg.PlotDataItem = self.energy.plot(antialias=True)
            # The legend in one row under the plot, outside the curves: it hides none of them.
            energyItem = self.energy.getPlotItem()
            self.legend: pg.LegendItem = pg.LegendItem(colCount=3)
            self.legend.setParentItem(energyItem)
            energyItem.layout.addItem(self.legend, 4, 1)
            for curve, name in zip((self.kinetic, self.potential, self.total), legendNames):
                self.legend.addItem(curve, name)
            self.driftCurve: pg.PlotDataItem = self.drift.plot(pen=pg.mkPen("#8f5bd1", width=1.5), antialias=True)
            self.phaseCurve: pg.PlotDataItem = self.phase.plot(pen=pg.mkPen("#e07a1f", width=1.2), antialias=True)

        def widgets(self) -> tuple[pg.PlotWidget, pg.PlotWidget, pg.PlotWidget]:
            """Les trois graphiques : les énergies, la dérive, l'espace des phases."""
            return self.energy, self.drift, self.phase

        def applyColors(self, palette: QPalette) -> None:
            """Donne aux graphiques les couleurs de *palette* ; seules les courbes ont des couleurs à elles."""
            text = palette.color(QPalette.ColorRole.Text).name()
            for plot in self.widgets():
                plot.setBackground(palette.color(QPalette.ColorRole.Base))
                plot.setTitle(self.titles[plot.objectName()], color=text)
                for side in ("left", "bottom"):
                    axis = plot.getAxis(side)
                    axis.setPen(text)
                    axis.setTextPen(text)
                for side, label, units in _AxisLabels[plot.objectName()]:
                    plot.setLabel(side, label, units=units, color=text)
            self.total.setPen(pg.mkPen(text, width=2.0))
            self.legend.setLabelTextColor(text)
            # setLabelTextColor only keeps the colour: each label applies it when its text is set again.
            for _, label in self.legend.items:
                label.setText(label.text)

        def setData(self, series: QChainPendulumPanel._Series, phaseWindowSeconds: float) -> None:
            """Trace les échantillons de *series* ; l'espace des phases n'en garde que les dernières secondes."""
            time = series.row("time")
            self.kinetic.setData(time, series.row("kinetic"))
            self.potential.setData(time, series.row("potential"))
            self.total.setData(time, series.row("energy"))
            self.driftCurve.setData(time, series.row("drift"))
            # Technique 2: the phase space shows a sliding window, the last seconds only.
            start = int(np.searchsorted(time, time[-1] - phaseWindowSeconds)) if len(time) else 0
            self.phaseCurve.setData(series.row("theta1")[start:], series.row("omega1")[start:])

    def __layOut(self) -> None:
        settings = QWidget()
        column = QVBoxLayout(settings)

        integration = QGroupBox(self.tr("Integration"))
        form = QFormLayout(integration)
        for integrator, text in ((ChainPendulum.Integrator.EXPLICIT_EULER, self.tr("Explicit Euler")),
                                 (ChainPendulum.Integrator.SEMI_IMPLICIT_EULER, self.tr("Semi-implicit Euler")),
                                 (ChainPendulum.Integrator.RK4, self.tr("Runge-Kutta 4"))):
            self.__integratorBox.addItem(text, integrator.value)
        self.__integratorBox.setCurrentIndex(self.__integratorBox.findData(self.DefaultIntegrator.value))
        form.addRow(self.tr("Integrator"), self.__integratorBox)
        form.addRow(self.tr("Time step dt"), self.__stepBox)

        parameters = QGroupBox(self.tr("Parameters"))
        form = QFormLayout(parameters)
        self.__nodeCountBox.setRange(1, ChainPendulum.MAX_NODE_COUNT)
        self.__nodeCountBox.setValue(self.DefaultNodeCount)
        self.__nodeCountBox.setKeyboardTracking(False)
        for label, widget in ((self.tr("Nodes N"), self.__nodeCountBox), (self.tr("Length ℓ"), self.__lengthBox),
                              (self.tr("Mass m"), self.__massBox), (self.tr("Initial angle θ₀"), self.__angleBox),
                              (self.tr("Gravity g"), self.__gravityBox), (self.tr("Damping b"), self.__dampingBox)):
            form.addRow(label, widget)
        note = QLabel(self.tr("While running, the greyed settings are locked: changing them resets the "
                              "simulation."))
        note.setWordWrap(True)
        note.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        form.addRow(note)

        display = QGroupBox(self.tr("Display"))
        box = QVBoxLayout(display)
        self.__traceBox.setChecked(True)
        clearButton = QPushButton(self.tr("Clear the trace"))
        # From the first node to the last; at the end, the last node, whatever N.
        self.__traceNodeSlider.setRange(1, self.DefaultNodeCount)
        self.__traceNodeSlider.setValue(self.DefaultNodeCount)
        self.__traceNodeSlider.setPageStep(1)
        self.__traceNodeSlider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.__traceNodeLabel.setText(str(self.DefaultNodeCount))
        # The width of the longest value: the slider does not move when the value grows a digit.
        self.__traceNodeLabel.setMinimumWidth(self.__traceNodeLabel.fontMetrics().horizontalAdvance(
            str(ChainPendulum.MAX_NODE_COUNT)))
        nodeTitle = QLabel(self.tr("Traced node"))
        nodeRow = QHBoxLayout()
        for widget in (nodeTitle, self.__traceNodeSlider, self.__traceNodeLabel):
            nodeRow.addWidget(widget)
        self.__allTracesBox.setChecked(self.DefaultAllNodeTraces)
        self.__view.setAllTracesVisible(self.DefaultAllNodeTraces)
        self.__transparencySlider.setRange(0, 100)
        self.__transparencySlider.setPageStep(10)
        self.__transparencySlider.setValue(self.DefaultPendulumTransparency)
        self.__transparencyLabel.setText(f"{self.DefaultPendulumTransparency} %")
        self.__transparencyLabel.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.__transparencyLabel.setMinimumWidth(self.__transparencyLabel.fontMetrics().horizontalAdvance("100 %"))
        transparencyTitle = QLabel(self.tr("Pendulum transparency"))
        transparencyRow = QHBoxLayout()
        for widget in (self.__transparencySlider, self.__transparencyLabel):
            transparencyRow.addWidget(widget)
        box.addWidget(self.__traceBox)
        box.addWidget(self.__allTracesBox)
        box.addLayout(nodeRow)
        box.addWidget(clearButton)
        # The title on its own line: the slider keeps the width of the column.
        box.addWidget(transparencyTitle)
        box.addLayout(transparencyRow)

        for group in (integration, parameters, display):
            column.addWidget(group)
        column.addStretch()
        scroll = QScrollArea()
        scroll.setWidget(settings)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        # The column scrolls down, never sideways: it is as wide as its settings and a vertical scroll bar.
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        columnWidth = settings.minimumSizeHint().width() + scroll.verticalScrollBar().sizeHint().width()
        scroll.setMinimumWidth(columnWidth)

        plots = QSplitter(Qt.Orientation.Vertical)
        for plot in self.__plots.widgets():
            plots.addWidget(plot)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        for widget in (scroll, self.__view, plots):
            splitter.addWidget(widget)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([columnWidth, 600, 420])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

        # Object names let the tests find the widgets, as a user finds them by their label.
        for name, widget in (("integratorBox", self.__integratorBox), ("stepBox", self.__stepBox),
                             ("nodeCountBox", self.__nodeCountBox), ("lengthBox", self.__lengthBox),
                             ("massBox", self.__massBox), ("angleBox", self.__angleBox),
                             ("gravityBox", self.__gravityBox), ("dampingBox", self.__dampingBox),
                             ("traceBox", self.__traceBox), ("traceNodeSlider", self.__traceNodeSlider),
                             ("clearTraceButton", clearButton), ("allTracesBox", self.__allTracesBox),
                             ("transparencySlider", self.__transparencySlider)):
            widget.setObjectName(name)

        resets = self.tr("Changing it resets the simulation.")
        live = self.tr("Applies at the next step, without resetting the simulation.")
        toolTips = (
            (self.__integratorBox, self.tr("How the motion advances from one step to the next: explicit Euler, "
                                           "semi-implicit Euler or Runge-Kutta 4. The drift plot shows how well "
                                           "each one keeps the energy. {0}").format(resets)),
            (self.__stepBox, self.tr("Simulated time between two steps. A smaller step is more accurate, and "
                                     "needs more steps per simulated second. {0}").format(resets)),
            (self.__nodeCountBox, self.tr("Number of masses in the chain, each hanging from the previous one by "
                                          "a rigid rod without mass. {0}").format(resets)),
            (self.__lengthBox, self.tr("Length of each rod. {0}").format(resets)),
            (self.__massBox, self.tr("Mass of each node. {0}").format(resets)),
            (self.__angleBox, self.tr("Starting angle of every rod from the vertical: the chain starts straight "
                                      "and at rest. {0}").format(resets)),
            (self.__gravityBox, self.tr("Acceleration of gravity. {0}").format(live)),
            (self.__dampingBox, self.tr("Viscous friction on each mass, a force −b·v opposed to its velocity. "
                                        "Without damping, the energy should stay constant. {0}").format(live)),
            (self.__traceBox, self.tr("Draws the path of the traced node over the last {0:g} simulated "
                                      "seconds.").format(QChainPendulumView.TraceSeconds)),
            (self.__traceNodeSlider, self.tr("The node whose path the trace draws, counted from the pivot. At the "
                                             "end, the last node, even when N changes.")),
            (clearButton, self.tr("Erases the trace; the next steps draw it again.")),
            (self.__allTracesBox, self.tr("Also draws the path of every other node over the same {0:g} s, in "
                                          "muted colours, under that of the traced node, which keeps its colour. "
                                          "Only while the trace is shown.").format(QChainPendulumView.TraceSeconds)),
            (self.__transparencySlider, self.tr("Fades the rods and the masses, from 0 %, opaque, to 100 %, "
                                                "invisible, to watch the paths alone. The pivot and the traces do "
                                                "not change.")),
        )
        for widget, text in toolTips:
            widget.setToolTip(_wrappedToolTip(text))
        # The label of a setting shows the same tooltip as its field.
        for form in (integration.layout(), parameters.layout()):
            assert isinstance(form, QFormLayout)
            for widget, text in toolTips:
                label = form.labelForField(widget)
                if label is not None:
                    label.setToolTip(_wrappedToolTip(text))
        for label, field in ((nodeTitle, self.__traceNodeSlider), (transparencyTitle, self.__transparencySlider)):
            label.setToolTip(field.toolTip())

        self.__integratorBox.currentIndexChanged.connect(self.__applyIntegrator)
        self.__stepBox.valueChanged.connect(self.__applyStep)
        self.__nodeCountBox.valueChanged.connect(self.__applyNodeCount)
        self.__traceNodeSlider.valueChanged.connect(self.__applyTraceNode)
        self.__lengthBox.valueChanged.connect(self.__applyLength)
        self.__massBox.valueChanged.connect(self.__applyMass)
        self.__angleBox.valueChanged.connect(self.__applyInitialAngle)
        self.__gravityBox.valueChanged.connect(self.__applyGravity)
        self.__dampingBox.valueChanged.connect(self.__applyDamping)
        self.__traceBox.toggled.connect(self.__view.setTraceVisible)
        # The traces of all nodes extend the trace: without it, they are not drawn.
        self.__traceBox.toggled.connect(self.__allTracesBox.setEnabled)
        self.__allTracesBox.toggled.connect(self.__view.setAllTracesVisible)
        self.__transparencySlider.valueChanged.connect(self.__applyTransparency)
        clearButton.clicked.connect(self.__clearTrace)

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # A new palette, for instance when the system goes from the light theme to the dark one.
        if event.type() == QEvent.Type.PaletteChange:
            self.__plots.applyColors(self.palette())

    @Slot(Snapshot)
    def __appendSamples(self, snapshot: Snapshot[Any]) -> None:
        history = snapshot.state.history
        # Only the steps after the last one plotted: two snapshots may share steps of the history.
        if self.__series.count() > 0:
            start = int(np.searchsorted(history.time, self.__series.row("time")[-1], side="right"))
        else:
            start = 0
        if start >= len(history.time):
            return
        kinetic, potential = history.kinetic[start:], history.potential[start:]
        self.__series.append(time=history.time[start:], kinetic=kinetic, potential=potential,
                             energy=kinetic + potential, drift=history.drift[start:],
                             theta1=history.theta1[start:], omega1=history.omega1[start:])
        self.__plotsDirty = True

    @Slot()
    def __refreshPlots(self) -> None:
        if not self.__plotsDirty:
            return
        self.__plotsDirty = False
        self.__plots.setData(self.__series, self.PhaseWindowSeconds)

    def __checkedParameter(self, key: str, value: object) -> object:
        if key == "integrator":
            if not isinstance(value, str) or value not in {item.value for item in ChainPendulum.Integrator}:
                raise ValueError(f"invalid parameter 'integrator': {value!r}")
            return value
        if key == "nodeCount":
            if isinstance(value, bool) or not isinstance(value, int) \
                    or not self.__nodeCountBox.minimum() <= value <= self.__nodeCountBox.maximum():
                raise ValueError(f"invalid parameter 'nodeCount': {value!r}")
            return value
        if key == "allNodeTraces":
            if not isinstance(value, bool):
                raise ValueError(f"invalid parameter 'allNodeTraces': {value!r}, expected true or false")
            return value
        if key == "pendulumTransparency":
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 100:
                raise ValueError(f"invalid parameter 'pendulumTransparency': {value!r}, expected an integer from "
                                 f"0 to 100")
            return value
        if key not in self.__realBoxes:
            raise ValueError(f"unknown parameter {key!r}")
        box, factor = self.__realBoxes[key]
        # A small tolerance: a bound read from JSON, divided then multiplied by the factor, may differ by a bit.
        tolerance = 1e-9 * max(abs(box.minimum()), abs(box.maximum()), 1.0)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) \
                or not box.minimum() - tolerance <= value * factor <= box.maximum() + tolerance:
            raise ValueError(f"invalid parameter {key!r}: {value!r}, expected a number from "
                             f"{box.minimum() / factor:g} to {box.maximum() / factor:g}")
        return value

    # Each slot captures a value, never a widget: the function passed to modify() runs in the engine thread.

    @Slot(int)
    def __applyIntegrator(self, index: int) -> None:
        integrator = ChainPendulum.Integrator(self.__integratorBox.itemData(index))
        self.engine().modify(lambda pendulum: pendulum.set_integrator(integrator), reset=True)
        self.parameterChanged.emit(self.tr("Integrator"), self.__integratorBox.itemText(index))

    @Slot(float)
    def __applyStep(self, milliseconds: float) -> None:
        seconds = milliseconds / 1000.0
        self.engine().modify(lambda pendulum: pendulum.set_dt(seconds), reset=True)
        self.parameterChanged.emit(self.tr("Time step"), self.__formatted(milliseconds, 1, "ms"))

    @Slot(int)
    def __applyNodeCount(self, count: int) -> None:
        self.engine().modify(lambda pendulum: pendulum.set_node_count(count), reset=True)
        self.parameterChanged.emit(self.tr("Nodes"), str(count))
        # The slider of the traced node follows N: at the end, it stays at the end; elsewhere, it keeps its rank.
        slider = self.__traceNodeSlider
        atEnd = slider.value() == slider.maximum()
        slider.setMaximum(count)
        if atEnd:
            slider.setValue(count)
        self.__applyTraceNode(slider.value())

    @Slot(int)
    def __applyTraceNode(self, node: int) -> None:
        slider = self.__traceNodeSlider
        # -1, the last node: the trace stays at the end of the chain whatever N.
        self.__view.setTraceNode(-1 if node == slider.maximum() else node - 1)
        self.__traceNodeLabel.setText(str(node))

    @Slot(float)
    def __applyLength(self, length: float) -> None:
        self.engine().modify(lambda pendulum: pendulum.set_length(length), reset=True)
        self.parameterChanged.emit(self.tr("Length"), self.__formatted(length, 2, "m"))

    @Slot(float)
    def __applyMass(self, mass: float) -> None:
        self.engine().modify(lambda pendulum: pendulum.set_mass(mass), reset=True)
        self.parameterChanged.emit(self.tr("Mass"), self.__formatted(mass, 2, "kg"))

    @Slot(float)
    def __applyInitialAngle(self, degrees: float) -> None:
        radians = math.radians(degrees)
        self.engine().modify(lambda pendulum: pendulum.set_initial_angle(radians), reset=True)
        self.parameterChanged.emit(self.tr("Initial angle"), self.__formatted(degrees, 1, "°"))

    @Slot(float)
    def __applyGravity(self, gravity: float) -> None:
        self.engine().modify(lambda pendulum: pendulum.set_gravity(gravity))
        self.parameterChanged.emit(self.tr("Gravity"), self.__formatted(gravity, 2, "m/s²"))

    @Slot(float)
    def __applyDamping(self, damping: float) -> None:
        self.engine().modify(lambda pendulum: pendulum.set_damping(damping))
        self.parameterChanged.emit(self.tr("Damping"), self.__formatted(damping, 3, "kg/s"))

    @Slot(int)
    def __applyTransparency(self, percent: int) -> None:
        # A display setting: the view only, never the engine.
        self.__view.setPendulumOpacity(1.0 - percent / 100.0)
        self.__transparencyLabel.setText(f"{percent} %")

    @Slot()
    def __clearTrace(self) -> None:
        self.__view.clearTrace()
        self.messageRequested.emit(self.tr("Trace cleared"))

    def __formatted(self, value: float, decimals: int, unit: str) -> str:
        # The decimal separator of the locale, as in the spin boxes: "1,20 m" in French.
        return f"{self.locale().toString(value, 'f', decimals)} {unit}"


# The labels of the axes of each plot: side, text, units.
_AxisLabels: Final[dict[str, tuple[tuple[str, str, str | None], ...]]] = {
    "energyPlot": (("bottom", "t", "s"), ("left", "E", "J")),
    "driftPlot": (("bottom", "t", "s"), ("left", "ΔE/E₀", None)),
    "phasePlot": (("bottom", "θ₁", "rad"), ("left", "ω₁", "rad/s")),
}


def _createPlot(name: str) -> pg.PlotWidget:
    """Un graphique vide, sans parent ; ses couleurs viennent ensuite de la palette (`_Plots.applyColors`)."""
    plot = pg.PlotWidget()
    plot.setObjectName(name)
    plot.showGrid(x=True, y=True, alpha=0.2)
    plot.setMinimumHeight(120)
    if name != "phasePlot":
        # Technique 3: the time curves are reduced to the pixels, extremes kept, and only the visible part.
        plot.getPlotItem().setDownsampling(auto=True, mode="peak")
        plot.getPlotItem().setClipToView(True)
    return plot


def _renderPlot(plot: pg.PlotWidget, size: QSize) -> QImage:
    """L'image d'un graphique jamais affiché, mis en page à la taille *size*, au rapport de pixels 1."""
    plot.resize(size)
    image = QImage(size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    # QWidget.render, not plot.render: a PlotWidget is a QGraphicsView, whose render() hides that of QWidget.
    QWidget.render(plot, image)
    return image


def _wrappedToolTip(text: str) -> str:
    """Le texte d'une infobulle en texte riche, un paragraphe par ligne de *text* : Qt le coupe à une largeur lisible.

    Une infobulle en texte simple tient sur une seule ligne, aussi large que
    l'écran s'il le faut.
    """
    return "".join(f"<p>{html.escape(line)}</p>" for line in text.split("\n"))


def _spinBox(minimum: float, maximum: float, decimals: int, step: float, value: float,
             suffix: str) -> QDoubleSpinBox:
    """Une boîte de réel bornée, qui n'applique sa valeur qu'à la fin de la saisie."""
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(decimals)
    box.setSingleStep(step)
    box.setValue(value)
    box.setSuffix(suffix)
    box.setKeyboardTracking(False)
    return box


def _pendulumIcon() -> QIcon:
    """L'icône du panneau : un pivot, deux segments, le dernier nœud en ambre, à 16, 32 et 64 pixels."""
    icon = QIcon()
    for size in (16, 32, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        # Drawn in a 16 x 16 frame, scaled to the size.
        with QPainter(pixmap) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.scale(size / 16.0, size / 16.0)
            pivot, middle, end = QPointF(8.0, 2.0), QPointF(4.0, 7.5), QPointF(10.5, 12.5)
            painter.setPen(QPen(QColor("#8a96a3"), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPolyline([pivot, middle, end])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#8a96a3"))
            painter.drawEllipse(middle, 1.6, 1.6)
            painter.setBrush(QColor("#ffb21e"))
            painter.drawEllipse(end, 2.6, 2.6)
        icon.addPixmap(pixmap)
    return icon
