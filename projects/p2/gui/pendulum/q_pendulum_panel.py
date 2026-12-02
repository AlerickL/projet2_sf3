"""Le panneau de l'exemple du projet : le pendule à un ou deux nœuds, ses réglages, sa vue et ses graphiques.

`QPendulumPanel` dérive de `QSimulationPanel`, la base de tout panneau de
Simulab. C'est l'exemple complet du projet : chaque méthode abstraite y rend
une valeur, jamais ``None``, et chaque méthode redéfinissable y est
redéfinie, sous sa forme la plus simple.

Dépendances locales : la base des panneaux, `QSimulationPanel` d'edustem
(`edustem.pyside6.simulab.widgets.q_simulation_panel`), la vue
(`q_pendulum_view.py`), le modèle (`model/pendulum/pendulum.py`), le moteur
de simulation d'edustem (`q_simulation_engine`, `simulation_contract`), la vue de base
(`q_simulation_view`), l'aide des infobulles (`panel_tool_tip`) et PyQtGraph, pour les graphiques.
"""

from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
from typing import Any, Final, override

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QEvent, QPointF, QSize, Qt, QTimer, Slot
from PySide6.QtGui import QColor, QHideEvent, QIcon, QImage, QPainter, QPalette, QPen, QPixmap, QShowEvent
from PySide6.QtWidgets import (QCheckBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QSpinBox, QSplitter,
                               QVBoxLayout, QWidget)

from edustem.pyside6.simulab.core.q_simulation_engine import QSimulationEngine
from edustem.pyside6.simulab.core.simulation_contract import Snapshot
from edustem.pyside6.simulab.widgets.panel_tool_tip import panelToolTip
from edustem.pyside6.simulab.widgets.q_simulation_panel import QSimulationPanel
from edustem.pyside6.simulab.widgets.q_simulation_view import QSimulationView

from ...model.pendulum.pendulum import Pendulum, PendulumParameters, PendulumState
from .q_pendulum_view import QPendulumView


class QPendulumPanel(QSimulationPanel[Pendulum]):
    """Panneau du pendule : les réglages à gauche, la vue au centre, les graphiques à droite.

    Le panneau crée sa simulation, un `Pendulum` aux paramètres par défaut,
    et la passe à la base, qui crée le moteur. Il ne règle pas le moteur :
    le pendule propose lui-même un tic de 60 Hz, par
    `Pendulum.engineConfig`. Le reste est son interface, dans un
    `QSplitter` : les réglages, la vue, `QPendulumView`, et deux graphiques
    PyQtGraph.

    .. rubric:: Les réglages

    Chaque boîte montre un champ de `PendulumParameters`, dans l'unité de
    l'écran : les angles en degrés, alors que le modèle les garde en
    radians. Ses bornes sont celles du champ (`PendulumParameters.MaxAngle`,
    `PendulumParameters.MinMass`, `PendulumParameters.MaxMass`,
    `PendulumParameters.MaxGravity`). Un réglage change son champ par
    ``engine().changeParameters(...)``, puis émet `parameterChanged`. Le
    nombre de masses, les angles de départ et les masses portent la
    métadonnée ``reset`` : le moteur réinitialise la simulation, et en
    marche, `updateSettings` les grise. L'angle et la masse du second nœud
    sont aussi grisés avec une seule masse. La gravité s'applique en direct.

    Les angles et les masses sont des couples, une boîte par élément. Une
    boîte ne change que son élément : le couple part des paramètres du
    moteur, et l'autre élément garde sa valeur exacte.

    `showParameters` montre les paramètres du moteur dans les boîtes, leurs
    signaux bloqués, chaque fois qu'ils changent sans elles : par un
    fichier, par *Restore defaults*. Le constructeur l'appelle en dernier :
    les boîtes partent des valeurs de la simulation. Une boîte arrondit ce
    qu'elle montre à ses décimales : une gravité de 9,815 m/s² venue d'un
    fichier s'y lit 9,82, mais le moteur garde 9,815, tant que la boîte ne
    change pas.

    Les boîtes numériques n'appliquent leur valeur qu'à la fin de la
    saisie (`QAbstractSpinBox.keyboardTracking` faux) : taper « 12 » ne
    réinitialise pas la simulation deux fois.

    Chaque infobulle vient de `panelToolTip`, l'aide de Simulab, comme
    celle de l'étiquette de sa boîte. Elle donne les bornes, le pas et la
    valeur par défaut de la boîte, lus de la boîte elle-même : elle ne peut
    pas les contredire.

    .. rubric:: Les options d'affichage

    Les deux cases d'affichage, la trace et les forces, ne changent pas le
    problème : elles ne touchent que la vue, ne passent pas par le moteur et
    n'émettent pas `parameterChanged`. `exportView` et `importView` les
    rangent dans la section ``view`` du fichier de l'expérience, sous les
    clés ``showTrace`` et ``showForces``.

    .. rubric:: Les graphiques

    Deux graphiques suivent la simulation : les énergies Ec, Ep et E, et la
    tension de chaque tige. Leurs données viennent de l'historique de l'état
    figé, `PendulumState.history`, qui garde chaque pas. Chaque instantané
    n'y ajoute que les pas plus récents que le dernier tracé : les
    graphiques voient chaque pas. Les échantillons s'ajoutent à des tableaux
    à capacité doublée, que gardent les exportations. Les courbes se tracent
    d'une enveloppe bornée : au plus `_Envelope.Columns` colonnes, 500,
    chacune avec le minimum et le maximum d'un bloc d'échantillons, soit
    1 000 points au plus par courbe. Leur coût reste
    le même, quelle que soit la durée de la simulation, et aucun pic ne se
    perd. Un minuteur retrace les graphiques à `PlotRefreshRate` hertz,
    découplé des instantanés. Il ne tourne que pendant que le panneau est
    visible : `QWidget.showEvent` le démarre, `QWidget.hideEvent` l'arrête.
    Dans un onglet caché, il ne coûte rien. Les échantillons s'y ajoutent
    toujours, et les graphiques les montrent au premier retraçage après le
    retour. Les courbes ont un trait d'un pixel, opaque et
    sans lissage. Sur une longue série, un trait lissé d'un pixel coûte
    déjà de 1,4 à 1,8 fois plus cher à dessiner ; un trait lissé de deux
    pixels, plus de cent fois plus cher. Les graphiques prennent les
    couleurs de la palette, claire ou sombre, et les reprennent quand elle
    change.

    À chaque réinitialisation, le signal `QSimulationEngine.simulationReset`
    appelle `clearPlots` : les graphiques se vident, et leurs axes, temps et
    valeurs, reviennent à leur étendue de départ, même après un zoom à la
    souris. Sans cela, une course aux grandes valeurs laisserait sa hauteur
    à la suivante. L'instantané de l'état initial, au pas 0, recommence
    aussi les graphiques : la gravité, réglée avant le départ, change cet
    état sans réinitialiser la simulation.

    Les graphiques n'ont pas de grille, et leurs axes ne suivent pas les
    données à chaque retraçage : un axe dont la plage change recalcule et
    redessine toutes ses graduations, le plus gros coût d'un graphique
    après ses courbes. L'axe du temps va de 0 à `TimeAxisStart` secondes,
    puis double chaque fois que la simulation le dépasse. L'axe des valeurs
    couvre, avec une marge, tout ce que montre le graphique depuis la
    dernière réinitialisation, et ne s'élargit que lorsqu'une valeur sort
    de la marge. Les énergies restent entre 0 et l'énergie totale, constante
    sans frottement : leur axe ne change plus après le départ, sauf si la
    gravité augmente en cours de route.

    .. rubric:: Exportations et importations

    `exportStateTable` rend une ligne par masse : sa position, sa vitesse et
    la tension de la tige du dessus. `exportPlotTables` rend une table par
    graphique, sous la clé de son image. `exportImages` rend la vue et les
    deux graphiques. Le fichier de l'expérience vient de la base : les
    paramètres du pendule, en unités du modèle, et les deux options
    d'affichage.

    See Also:
        `QSimulationPanel`, `QPendulumView`, `Pendulum`, `PendulumParameters`.
    """

    PlotRefreshRate: Final[float] = 15.0
    """La fréquence à laquelle les graphiques se retracent, en hertz.

    Un graphique se lit sur des secondes : 15 retraçages par seconde
    suffisent à le suivre, et coûtent deux fois moins que 30 au fil de
    l'interface.
    """
    TimeAxisStart: Final[float] = 10.0
    """La durée que couvre l'axe du temps au départ, en secondes.

    Elle double chaque fois que la simulation la dépasse : l'axe change
    neuf fois en une heure, et non à chaque retraçage.
    """
    ImageSize: Final[QSize] = QSize(800, 600)
    """La taille des images exportées, en pixels, la même sur tout écran."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit le panneau, sa simulation aux paramètres par défaut, sa vue et ses graphiques.

        Args:
            parent: Le widget parent.
        """
        # The defaults live in PendulumParameters; the pendulum proposes its own tick of 60 Hz (engineConfig).
        super().__init__(Pendulum(), parent)

        self.__view: QPendulumView = QPendulumView()
        self.__series: QPendulumPanel._Series = QPendulumPanel._Series(_SeriesRows)
        self.__envelope: QPendulumPanel._Envelope = QPendulumPanel._Envelope(_SeriesRows[1:])
        self.__tensionCount: int = self.engine().parameters().nodeCount
        self.__plotsDirty: bool = False

        # The settings that reset the simulation, then gravity, which applies live, then the display. The boxes
        # take the bounds of their fields; their values come from showParameters(), at the end.
        maxDegrees = math.degrees(PendulumParameters.MaxAngle)
        self.__nodeCountBox: QSpinBox = QSpinBox()
        self.__angleBoxes: tuple[QDoubleSpinBox, QDoubleSpinBox] = (
            _spinBox(-maxDegrees, maxDegrees, 1, 5.0, " °"), _spinBox(-maxDegrees, maxDegrees, 1, 5.0, " °"))
        self.__massBoxes: tuple[QDoubleSpinBox, QDoubleSpinBox] = (
            _spinBox(PendulumParameters.MinMass, PendulumParameters.MaxMass, 2, 0.1, " kg"),
            _spinBox(PendulumParameters.MinMass, PendulumParameters.MaxMass, 2, 0.1, " kg"))
        self.__gravityBox: QDoubleSpinBox = _spinBox(0.0, PendulumParameters.MaxGravity, 2, 0.1, " m/s²")
        self.__traceBox: QCheckBox = QCheckBox(self.tr("Show the trace"))
        self.__forcesBox: QCheckBox = QCheckBox(self.tr("Show the forces"))

        self.__plotTitles: dict[str, str] = {"energyPlot": self.tr("Energies"), "tensionPlot": self.tr("Tensions")}
        self.__legendNames: tuple[str, ...] = (self.tr("Kinetic Ec"), self.tr("Potential Ep"), self.tr("Total E"),
                                                "T₁", "T₂")
        self.__plots: QPendulumPanel._Plots = QPendulumPanel._Plots(self.__plotTitles, self.__legendNames)
        self.__plots.energy.setToolTip(panelToolTip(
            self.__plotTitles["energyPlot"], self.tr("Without friction, the total energy E should stay flat.")))
        self.__plots.tension.setToolTip(panelToolTip(
            self.__plotTitles["tensionPlot"],
            self.tr("The tension of each rod: positive when it pulls, negative when it pushes."),
            detail=self.tr("At rest, rod 1 carries both masses.")))
        self.__plots.applyColors(self.palette())
        self.__layOut()

        engine = self.engine()
        engine.snapshotReady.connect(self.__view.showSnapshot)
        engine.snapshotReady.connect(self.__appendSamples)
        engine.simulationReset.connect(self.clearPlots)
        self.__refreshTimer: QTimer = QTimer(self)
        self.__refreshTimer.setInterval(round(1000.0 / self.PlotRefreshRate))
        self.__refreshTimer.timeout.connect(self.__refreshPlots)
        # The timer starts when the panel is shown, not here (showEvent).
        self.showParameters(self.engine().parameters())

    # ====== API identity ======

    @override
    def shortTitle(self) -> str:
        return self.tr("Pendulum")

    @override
    def longTitle(self) -> str:
        return self.tr("Pendulum: one or two masses on rigid rods, moved by the sum of the forces")

    @override
    def summary(self) -> str:
        return self.tr("See the weight and the tension of the rods act on each mass, and the energy stay "
                       "constant.")

    @override
    def description(self) -> str:
        """La description, lue du fichier ``description.md`` placé à côté du module, en français."""
        return Path(__file__).with_name("description.md").read_text(encoding="utf-8")

    @override
    def icon(self) -> QIcon | None:
        """Une icône dessinée : un pivot, deux tiges, la dernière masse en ambre."""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        with QPainter(pixmap) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pivot, middle, end = QPointF(32.0, 8.0), QPointF(16.0, 30.0), QPointF(42.0, 50.0)
            painter.setPen(QPen(QColor("#8a96a3"), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawPolyline([pivot, middle, end])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#8a96a3"))
            painter.drawEllipse(middle, 6.0, 6.0)
            painter.setBrush(QColor("#ffb21e"))
            painter.drawEllipse(end, 10.0, 10.0)
        return QIcon(pixmap)

    @override
    def exportedFilePrefix(self) -> str:
        """``pendulum``, fixe : le nom des fichiers ne change pas avec la langue de l'interface."""
        return "pendulum"

    # ====== API engine ======

    @override
    def view(self) -> QSimulationView[Any] | None:
        return self.__view

    @override
    @Slot(QSimulationEngine.RunState)
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        stopped = runState is QSimulationEngine.RunState.Stopped
        twoMasses = self.__nodeCountBox.value() == 2
        self.__nodeCountBox.setEnabled(stopped)
        self.__angleBoxes[0].setEnabled(stopped)
        self.__massBoxes[0].setEnabled(stopped)
        self.__angleBoxes[1].setEnabled(stopped and twoMasses)
        self.__massBoxes[1].setEnabled(stopped and twoMasses)
        self.__gravityBox.setEnabled(runState is not QSimulationEngine.RunState.Error)

    # ====== API plots ======

    @Slot()
    def clearPlots(self) -> None:
        """Vide les graphiques et ramène leurs axes au départ, à chaque `QSimulationEngine.simulationReset`.

        L'axe du temps revient à `TimeAxisStart` secondes, même après un
        zoom à la souris. Celui des valeurs oublie sa plage : le premier
        point la refait. Le signal précède l'instantané du premier état
        réinitialisé : ce point, au temps 0, arrive ensuite et repeuple les
        graphiques.
        """
        self.__series.clear()
        self.__envelope.clear()
        self.__plots.resetAxes()
        self.__plotsDirty = True
        self.__refreshPlots()

    # ====== API exports and imports ======

    @override
    def exportStateTable(self, state: PendulumState) -> dict[str, np.ndarray] | None:
        return {"x": state.position[:, 0], "y": state.position[:, 1], "vx": state.velocity[:, 0],
                "vy": state.velocity[:, 1], "tension": state.tension}

    @override
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        series = self.__series
        tensions = {f"tension{rod}": series.row(f"tension{rod}").copy() for rod in range(1, self.__tensionCount + 1)}
        return {"energy-plot": {name: series.row(name).copy() for name in ("time", "kinetic", "potential", "energy")},
                "tension-plot": {"time": series.row("time").copy()} | tensions}

    @override
    def exportImages(self) -> dict[str, QImage] | None:
        """La vue et les deux graphiques, chacun à `ImageSize`, quel que soit l'affichage.

        Un graphique à l'écran n'a pas de taille fiable dans un onglet jamais
        visité : chaque image vient d'un second graphique, jamais affiché,
        mis à la taille de l'image, qui reçoit les mêmes échantillons.
        """
        images = {"view": self.__view.renderImage(self.ImageSize)}
        export = QPendulumPanel._Plots(self.__plotTitles, self.__legendNames)
        export.applyColors(self.palette())
        export.setData(self.__envelope, self.__tensionCount)
        for key, plot in (("energy-plot", export.energy), ("tension-plot", export.tension)):
            plot.resize(self.ImageSize)
            image = QImage(self.ImageSize, QImage.Format.Format_ARGB32_Premultiplied)
            image.fill(Qt.GlobalColor.transparent)
            # QWidget.render, not plot.render: a PlotWidget is a QGraphicsView, whose render() hides that of QWidget.
            QWidget.render(plot, image)
            images[key] = image
            plot.deleteLater()
        return images

    # ====== API parameters ======

    @override
    @Slot(object)
    def showParameters(self, parameters: PendulumParameters) -> None:
        """Montre *parameters* dans les boîtes, leurs signaux bloqués : une valeur montrée ne repart pas au moteur.

        Les angles passent des radians du modèle aux degrés de l'écran. Le
        grisage du second nœud suit ensuite le nombre de masses, dont le
        signal était bloqué.
        """
        boxes = (self.__nodeCountBox, *self.__angleBoxes, *self.__massBoxes, self.__gravityBox)
        for box in boxes:
            box.blockSignals(True)
        self.__nodeCountBox.setValue(parameters.nodeCount)
        for box, angle in zip(self.__angleBoxes, parameters.initialAngles):
            box.setValue(math.degrees(angle))
        for box, mass in zip(self.__massBoxes, parameters.masses):
            box.setValue(mass)
        self.__gravityBox.setValue(parameters.gravity)
        for box in boxes:
            box.blockSignals(False)
        self.updateSettings(self.engine().runState())

    # ====== API display options ======

    @override
    def exportView(self) -> dict[str, object] | None:
        """Les deux options d'affichage : ``showTrace``, la trace, et ``showForces``, les forces."""
        return {"showTrace": self.__traceBox.isChecked(), "showForces": self.__forcesBox.isChecked()}

    @override
    def importView(self, values: dict[str, object]) -> None:
        """Applique des options d'affichage, après les avoir toutes vérifiées : une erreur n'en applique aucune.

        Args:
            values: Les options, telles que les rend `exportView`, complètes
                ou partielles.

        Raises:
            ValueError: Une clé est inconnue, ou une valeur n'est pas un
                booléen.
        """
        for key, value in values.items():
            if key not in ("showTrace", "showForces"):
                raise ValueError(f"unknown display option {key!r}")
            if not isinstance(value, bool):
                raise ValueError(f"display option {key!r} must be true or false, got {value!r}")
        if "showTrace" in values:
            self.__traceBox.setChecked(bool(values["showTrace"]))
        if "showForces" in values:
            self.__forcesBox.setChecked(bool(values["showForces"]))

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

    class _Envelope:
        """Les courbes du temps, réduites à au plus `Columns` colonnes : le minimum et le maximum de chacune.

        Chaque colonne couvre un bloc d'échantillons consécutifs. Elle garde
        le temps du premier et, pour chaque grandeur, la plus petite et la
        plus grande valeur du bloc. Un bloc compte d'abord un seul
        échantillon : tant que les colonnes ne sont pas pleines, les courbes
        montrent chaque échantillon. Quand elles le sont, les colonnes
        voisines fusionnent deux à deux : un bloc double, et la moitié des
        colonnes se libère.

        Ajouter un échantillon coûte donc le même temps, quelle que soit la
        durée de la simulation, et une courbe ne dépasse jamais deux points
        par colonne : au plus 1 000 points. Un graphique n'a que quelques
        centaines de colonnes de pixels : l'œil ne voit, dans chacune, que
        l'écart entre la plus petite et la plus grande valeur, que
        l'enveloppe garde.
        """

        Columns: Final[int] = 500
        """Le nombre de colonnes auquel les blocs voisins fusionnent.

        Les colonnes fermées restent sous ce nombre, et le bloc en cours en
        ajoute une : une courbe compte au plus ``2 * Columns`` points, soit
        1 000.
        """

        def __init__(self, names: tuple[str, ...]) -> None:
            """Construit une enveloppe vide.

            Args:
                names: Le nom de chaque grandeur, sans le temps.
            """
            self.__rows: dict[str, int] = {name: index for index, name in enumerate(names)}
            self.__time: np.ndarray = np.empty(self.Columns)
            self.__low: np.ndarray = np.empty((len(names), self.Columns))
            self.__high: np.ndarray = np.empty((len(names), self.Columns))
            # The closed columns, the samples per block, and the block being filled: its start, low and high.
            self.__columns: int = 0
            self.__block: int = 1
            self.__filled: int = 0
            self.__openTime: float = 0.0
            self.__openLow: np.ndarray = np.empty(len(names))
            self.__openHigh: np.ndarray = np.empty(len(names))

        def append(self, time: np.ndarray, **quantities: np.ndarray) -> None:
            """Ajoute des échantillons : leurs temps, puis un tableau par grandeur, toutes présentes."""
            values = np.array([quantities[name] for name in self.__rows])
            index, count = 0, len(time)
            # One block at a time: a block that closes may fill the columns and double the next one.
            while index < count:
                take = min(self.__block - self.__filled, count - index)
                chunk = values[:, index:index + take]
                if self.__filled == 0:
                    self.__openTime = float(time[index])
                    self.__openLow = chunk.min(axis=1)
                    self.__openHigh = chunk.max(axis=1)
                else:
                    self.__openLow = np.minimum(self.__openLow, chunk.min(axis=1))
                    self.__openHigh = np.maximum(self.__openHigh, chunk.max(axis=1))
                self.__filled += take
                index += take
                if self.__filled == self.__block:
                    self.__closeBlock()

        def curve(self, name: str) -> tuple[np.ndarray, np.ndarray]:
            """Les temps et les valeurs de la grandeur *name*, à tracer.

            Tant qu'un bloc compte un seul échantillon, ce sont les
            échantillons eux-mêmes. Ensuite, chaque colonne donne deux points
            au même temps, son minimum puis son maximum : un trait vertical.
            """
            row = self.__rows[name]
            time, low, high = self.__time[:self.__columns], self.__low[row, :self.__columns], \
                self.__high[row, :self.__columns]
            if self.__filled > 0:
                time = np.append(time, self.__openTime)
                low = np.append(low, self.__openLow[row])
                high = np.append(high, self.__openHigh[row])
            if self.__block == 1:
                return time.copy(), low.copy()
            return np.repeat(time, 2), np.column_stack((low, high)).ravel()

        def clear(self) -> None:
            """Vide l'enveloppe : un bloc compte de nouveau un seul échantillon."""
            self.__columns = 0
            self.__block = 1
            self.__filled = 0

        def __closeBlock(self) -> None:
            column = self.__columns
            self.__time[column] = self.__openTime
            self.__low[:, column] = self.__openLow
            self.__high[:, column] = self.__openHigh
            self.__columns += 1
            self.__filled = 0
            if self.__columns == self.Columns:
                half = self.Columns // 2
                self.__time[:half] = self.__time[0::2].copy()
                self.__low[:, :half] = np.minimum(self.__low[:, 0::2], self.__low[:, 1::2])
                self.__high[:, :half] = np.maximum(self.__high[:, 0::2], self.__high[:, 1::2])
                self.__columns = half
                self.__block *= 2

    class _Plots:
        """Les deux graphiques et leurs courbes : ceux de l'écran, ou ceux d'une exportation.

        Le panneau construit un jeu pour l'écran. Chaque exportation en
        construit un second, jamais affiché, qui reçoit les mêmes données et
        se met en page à la taille de l'image.
        """

        def __init__(self, titles: dict[str, str], legendNames: tuple[str, ...]) -> None:
            """Construit les graphiques, sans données.

            Args:
                titles: Le titre de chaque graphique, par nom d'objet.
                legendNames: Les noms de Ec, Ep, E, T₁ et T₂ dans les légendes.
            """
            self.titles: dict[str, str] = titles
            self.energy: pg.PlotWidget = _createPlot("energyPlot")
            self.tension: pg.PlotWidget = _createPlot("tensionPlot")
            colors = ("#d1495b", "#2e86ab", None, "#2e86ab", "#e07a1f")
            plots = (self.energy, self.energy, self.energy, self.tension, self.tension)
            # The colour of the total energy, None here, is the text colour of the palette (applyColors). Every pen
            # is one pixel wide, opaque and not smoothed: a smoothed line of one pixel already costs 1.4 to 1.8 times
            # as much to draw, and a smoothed line of two pixels over a hundred times as much on a long series.
            self.curves: list[pg.PlotDataItem] = [
                plot.plot(pen=None if color is None else pg.mkPen(color), antialias=False)
                for plot, color in zip(plots, colors)]
            # The range of the time axis, from 0, then that of the values of each plot, None before any data.
            self.__timeSpan: float = QPendulumPanel.TimeAxisStart
            self.__valueRanges: list[tuple[float, float] | None] = [None, None]
            self.resetAxes()
            # Each legend in one row under its plot, outside the curves: it hides none of them.
            self.legends: list[pg.LegendItem] = []
            for plot, curves, names in ((self.energy, self.curves[:3], legendNames[:3]),
                                        (self.tension, self.curves[3:], legendNames[3:])):
                item = plot.getPlotItem()
                legend = pg.LegendItem(colCount=3)
                legend.setParentItem(item)
                item.layout.addItem(legend, 4, 1)
                for curve, name in zip(curves, names):
                    legend.addItem(curve, name)
                self.legends.append(legend)

        def applyColors(self, palette: QPalette) -> None:
            """Donne aux graphiques les couleurs de *palette* ; seules les courbes ont des couleurs à elles."""
            text = palette.color(QPalette.ColorRole.Text).name()
            for plot in (self.energy, self.tension):
                plot.setBackground(palette.color(QPalette.ColorRole.Base))
                plot.setTitle(self.titles[plot.objectName()], color=text)
                for side in ("left", "bottom"):
                    plot.getAxis(side).setPen(text)
                    plot.getAxis(side).setTextPen(text)
                plot.setLabel("bottom", "t", units="s", color=text)
            self.energy.setLabel("left", "E", units="J", color=text)
            self.tension.setLabel("left", "T", units="N", color=text)
            self.curves[2].setPen(pg.mkPen(text))
            for legend in self.legends:
                legend.setLabelTextColor(text)
                # setLabelTextColor only keeps the colour: each label applies it when its text is set again.
                for _, label in legend.items:
                    label.setText(label.text)

        def setData(self, envelope: QPendulumPanel._Envelope, tensionCount: int) -> None:
            """Trace les courbes de *envelope* : les énergies, et les *tensionCount* premières tensions.

            Les axes s'élargissent si une courbe en sort ; sinon, ils ne
            changent pas.
            """
            data = [envelope.curve(name) for name in ("kinetic", "potential", "energy", "tension1", "tension2")]
            for curve, (time, values) in zip(self.curves, data):
                curve.setData(time, values)
            # With one mass, rod 2 does not exist: its curve and its legend entry go.
            self.curves[4].setVisible(tensionCount == 2)
            self.legends[1].items[1][0].setVisible(tensionCount == 2)
            self.legends[1].items[1][1].setVisible(tensionCount == 2)
            self.__fitAxes(data[:3], data[3:3 + tensionCount])

        def resetAxes(self) -> None:
            """Ramène l'axe du temps à `TimeAxisStart` secondes ; celui des valeurs suivra les prochaines données."""
            self.__timeSpan = QPendulumPanel.TimeAxisStart
            self.__valueRanges = [None, None]
            for plot in (self.energy, self.tension):
                plot.setXRange(0.0, self.__timeSpan, padding=0.0)

        def __fitAxes(self, energies: list[tuple[np.ndarray, np.ndarray]],
                      tensions: list[tuple[np.ndarray, np.ndarray]]) -> None:
            time = energies[0][0]
            if len(time) == 0:
                return
            # The time axis doubles: it changes a few times in a run, never at each refresh.
            if time[-1] > self.__timeSpan:
                while time[-1] > self.__timeSpan:
                    self.__timeSpan *= 2.0
                for plot in (self.energy, self.tension):
                    plot.setXRange(0.0, self.__timeSpan, padding=0.0)
            for index, (plot, curves) in enumerate(((self.energy, energies), (self.tension, tensions))):
                values = np.concatenate([curveValues for _, curveValues in curves])
                low, high = float(values.min()), float(values.max())
                # A simulation that diverges gives values that are not finite: the axis keeps its range.
                if not (math.isfinite(low) and math.isfinite(high)):
                    continue
                grown = _grownRange(self.__valueRanges[index], low, high)
                if grown is not None:
                    self.__valueRanges[index] = grown
                    plot.setYRange(*grown, padding=0.0)

    def __layOut(self) -> None:
        settings = QWidget()
        column = QVBoxLayout(settings)

        parameters = QGroupBox(self.tr("Pendulum"))
        form = QFormLayout(parameters)
        self.__nodeCountBox.setRange(1, 2)
        self.__nodeCountBox.setKeyboardTracking(False)
        for label, widget in ((self.tr("Masses N"), self.__nodeCountBox),
                              (self.tr("Angle θ₁"), self.__angleBoxes[0]), (self.tr("Angle θ₂"), self.__angleBoxes[1]),
                              (self.tr("Mass m₁"), self.__massBoxes[0]), (self.tr("Mass m₂"), self.__massBoxes[1]),
                              (self.tr("Gravity g"), self.__gravityBox)):
            form.addRow(label, widget)

        display = QGroupBox(self.tr("Display"))
        box = QVBoxLayout(display)
        self.__traceBox.setChecked(True)
        box.addWidget(self.__traceBox)
        box.addWidget(self.__forcesBox)

        column.addWidget(parameters)
        column.addWidget(display)
        column.addStretch()
        plots = QSplitter(Qt.Orientation.Vertical)
        plots.addWidget(self.__plots.energy)
        plots.addWidget(self.__plots.tension)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        for widget in (settings, self.__view, plots):
            splitter.addWidget(widget)
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([settings.sizeHint().width(), 600, 420])
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

        # Object names let the tests find the widgets, as a user finds them by their label.
        for name, widget in (("nodeCountBox", self.__nodeCountBox), ("angle1Box", self.__angleBoxes[0]),
                             ("angle2Box", self.__angleBoxes[1]), ("mass1Box", self.__massBoxes[0]),
                             ("mass2Box", self.__massBoxes[1]), ("gravityBox", self.__gravityBox),
                             ("traceBox", self.__traceBox), ("forcesBox", self.__forcesBox)):
            widget.setObjectName(name)

        # The tool tips, once the ranges, decimals, steps and suffixes are set: each one reads them from its widget.
        # The defaults are those of the parameters, in the units of the boxes. A label of the form takes the tool tip
        # of its field.
        defaults = PendulumParameters()
        resets = self.tr("Changing it resets the simulation.")
        length = self.locale().toString(Pendulum.Length, "g", 3)
        for title, widget, summary, default, detail in (
                (self.tr("Masses N"), self.__nodeCountBox,
                 self.tr("One or two masses, each hanging from a rigid rod of {0} m.").format(length),
                 defaults.nodeCount, resets),
                (self.tr("Angle θ₁"), self.__angleBoxes[0], self.tr("Starting angle of rod 1, from the vertical."),
                 math.degrees(defaults.initialAngles[0]), resets),
                (self.tr("Angle θ₂"), self.__angleBoxes[1], self.tr("Starting angle of rod 2, from the vertical."),
                 math.degrees(defaults.initialAngles[1]), resets),
                (self.tr("Mass m₁"), self.__massBoxes[0], self.tr("Mass of the first node."), defaults.masses[0],
                 resets),
                (self.tr("Mass m₂"), self.__massBoxes[1], self.tr("Mass of the second node."), defaults.masses[1],
                 resets),
                (self.tr("Gravity g"), self.__gravityBox, self.tr("Acceleration of gravity."), defaults.gravity,
                 self.tr("Applies at once, without a reset."))):
            toolTip = panelToolTip(title, summary, widget, default=default, detail=detail)
            widget.setToolTip(toolTip)
            label = form.labelForField(widget)
            if label is not None:
                label.setToolTip(toolTip)
        self.__traceBox.setToolTip(panelToolTip(
            self.__traceBox.text(),
            self.tr("Draws the path of the last mass over the last {0:g} s.").format(QPendulumView.TraceSeconds)))
        self.__forcesBox.setToolTip(panelToolTip(
            self.__forcesBox.text(),
            self.tr("Draws, on each mass, its weight, the force of each rod and their sum; the pendulum fades.")))

        self.__nodeCountBox.valueChanged.connect(self.__applyNodeCount)
        self.__angleBoxes[0].valueChanged.connect(self.__applyFirstAngle)
        self.__angleBoxes[1].valueChanged.connect(self.__applySecondAngle)
        self.__massBoxes[0].valueChanged.connect(self.__applyFirstMass)
        self.__massBoxes[1].valueChanged.connect(self.__applySecondMass)
        self.__gravityBox.valueChanged.connect(self.__applyGravity)
        self.__traceBox.toggled.connect(self.__view.setTraceVisible)
        self.__forcesBox.toggled.connect(self.__view.setForcesVisible)

    @override
    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # A new palette, for instance when the system goes from the light theme to the dark one.
        if event.type() == QEvent.Type.PaletteChange:
            self.__plots.applyColors(self.palette())

    @override
    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self.__refreshTimer.start()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        self.__refreshTimer.stop()
        super().hideEvent(event)

    @Slot(Snapshot)
    def __appendSamples(self, snapshot: Snapshot[Any]) -> None:
        state = snapshot.state
        history = state.history
        if snapshot.stepCount == 0:
            # The initial state starts the plots over. The gravity may have changed it since the reset: the history
            # keeps the energies and the tensions of the reset, the state has the current ones.
            self.clearPlots()
            history = replace(history, kinetic=np.array([state.kinetic]), potential=np.array([state.potential]),
                              tension=state.tension[:, np.newaxis])
        # Only the steps after the last one plotted: two snapshots may share steps of the history.
        start = 0
        if self.__series.count() > 0:
            start = int(np.searchsorted(history.time, self.__series.row("time")[-1], side="right"))
        if start >= len(history.time):
            return
        self.__tensionCount = len(history.tension)
        # With one mass, the row of rod 2 is filled with 0: the plot hides its curve.
        tension2 = history.tension[1, start:] if self.__tensionCount == 2 else np.zeros(len(history.time) - start)
        kinetic, potential = history.kinetic[start:], history.potential[start:]
        samples = {"kinetic": kinetic, "potential": potential, "energy": kinetic + potential,
                   "tension1": history.tension[0, start:], "tension2": tension2}
        self.__series.append(time=history.time[start:], **samples)
        self.__envelope.append(history.time[start:], **samples)
        self.__plotsDirty = True

    @Slot()
    def __refreshPlots(self) -> None:
        if self.__plotsDirty:
            self.__plotsDirty = False
            self.__plots.setData(self.__envelope, self.__tensionCount)

    # Each slot sends its field to the engine, in the units of the model; the fields marked reset restart the
    # simulation, which the engine does itself.

    @Slot(int)
    def __applyNodeCount(self, count: int) -> None:
        self.__change(self.tr("Number of masses"), str(count), nodeCount=count)

    @Slot(float)
    def __applyFirstAngle(self, degrees: float) -> None:
        self.__changeAngle(0, degrees)

    @Slot(float)
    def __applySecondAngle(self, degrees: float) -> None:
        self.__changeAngle(1, degrees)

    @Slot(float)
    def __applyFirstMass(self, mass: float) -> None:
        self.__changeMass(0, mass)

    @Slot(float)
    def __applySecondMass(self, mass: float) -> None:
        self.__changeMass(1, mass)

    # A tuple starts from the parameters of the engine, never from the other box: only the element of the box that
    # changed is replaced, and the other keeps its exact value, even one finer than its box shows.

    def __changeAngle(self, rod: int, degrees: float) -> None:
        angles = list(self.engine().parameters().initialAngles)
        angles[rod] = math.radians(degrees)
        shown = [self.__formatted(math.degrees(angle), 1) for angle in angles]
        self.__change(self.tr("Angles"), f"{shown[0]} °, {shown[1]} °", initialAngles=tuple(angles))

    def __changeMass(self, node: int, mass: float) -> None:
        masses = list(self.engine().parameters().masses)
        masses[node] = mass
        shown = [self.__formatted(value, 2) for value in masses]
        self.__change(self.tr("Masses"), f"{shown[0]} kg, {shown[1]} kg", masses=tuple(masses))

    @Slot(float)
    def __applyGravity(self, gravity: float) -> None:
        self.__change(self.tr("Gravity"), f"{self.__formatted(gravity, 2)} m/s²", gravity=gravity)

    def __change(self, label: str, value: str, **changes: object) -> None:
        try:
            self.engine().changeParameters(**changes)
        except ValueError as error:
            # A value the parameters refuse: the boxes show those of the engine again.
            self.showParameters(self.engine().parameters())
            self.messageRequested.emit(str(error))
            return
        self.parameterChanged.emit(label, value)

    def __formatted(self, value: float, decimals: int) -> str:
        # The decimal separator of the locale, as in the spin boxes: "1,20" in French.
        return self.locale().toString(value, "f", decimals)


_SeriesRows: Final[tuple[str, ...]] = ("time", "kinetic", "potential", "energy", "tension1", "tension2")
"""Les lignes de la série des graphiques, une par grandeur."""


def _createPlot(name: str) -> pg.PlotWidget:
    """Un graphique vide, sans parent ; ses couleurs viennent ensuite de la palette (`QPendulumPanel._Plots.applyColors`)."""
    plot = pg.PlotWidget()
    plot.setObjectName(name)
    plot.setMinimumHeight(120)
    # No grid, and axes set by _Plots, never by the data: an axis whose range changes redraws all its ticks.
    plot.getPlotItem().disableAutoRange()
    # The curves are reduced to the pixels, extremes kept, and only the visible part is drawn.
    plot.getPlotItem().setDownsampling(auto=True, mode="peak")
    plot.getPlotItem().setClipToView(True)
    return plot


def _grownRange(current: tuple[float, float] | None, low: float, high: float) -> tuple[float, float] | None:
    """La plage *current* élargie pour couvrir *low* à *high*, avec une marge ; ``None`` si elle les couvre déjà.

    Seul le côté dépassé s'élargit. La marge, un dixième de la plus grande
    des valeurs absolues et de l'écart, laisse de la place aux petites
    variations : la plage ne s'élargit pas à chaque nouvel extrême,
    seulement quand une valeur sort de la marge.

    Args:
        current: La plage actuelle, ou ``None`` avant la première donnée.
        low: La plus petite des valeurs à couvrir.
        high: La plus grande des valeurs à couvrir.
    """
    if current is not None and current[0] <= low and high <= current[1]:
        return None
    margin = 0.1 * max(high - low, abs(low), abs(high), 1e-9)
    grown = (low - margin, high + margin)
    if current is not None:
        grown = (current[0] if low >= current[0] else grown[0], current[1] if high <= current[1] else grown[1])
    return grown


def _spinBox(minimum: float, maximum: float, decimals: int, step: float, suffix: str) -> QDoubleSpinBox:
    """Une boîte de réel bornée, qui n'applique sa valeur qu'à la fin de la saisie ; `showParameters` la remplit."""
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(decimals)
    box.setSingleStep(step)
    box.setSuffix(suffix)
    box.setKeyboardTracking(False)
    return box
