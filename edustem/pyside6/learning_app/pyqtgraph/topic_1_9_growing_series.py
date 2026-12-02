"""Notion 1.9 : une série qui croît sans fin.

Contexte : l'angle du pendule de la notion 1.4, mesuré 200 fois par seconde,
mais gardé depuis le départ plutôt que dans une fenêtre glissante. La série
ne cesse de croître ; un graphique qui la retrace en entier finit par
occuper toute l'application. La notion mesure le coût d'un rafraîchissement,
puis le borne, quelle que soit la durée.

Étapes couvertes : un tableau à capacité doublée, la mesure d'un
rafraîchissement (`time.perf_counter()`, `QApplication.processEvents()`),
le coût qui suit la longueur de la série, la réduction au nombre de pixels
(`setDownsampling`), le trait d'un pixel, l'enveloppe en
colonnes (l'ajout, puis la fusion par paires), deux minuteurs reliés par un
drapeau, les axes fixes et la grille. Deux « À vous » : le dessin, puis la
série et le rythme (avec `setClipToView`). Une annexe vérifie que
l'enveloppe garde les pics.

Les étapes 2 à 8 ajoutent des blocs de mesures d'un coup et font chacune un
rafraîchissement mesuré : les minuteurs n'arrivent qu'à l'étape « Retracer
à son rythme ». Chaque étape est une méthode de `QTopicGrowingSeriesTab` ;
l'enveloppe, `Envelope`, est une classe du module, au même algorithme que
celle du pendule du kit du projet 2. La pause quand la page est cachée est
de la plomberie (`pauseWhileHidden`), dite en mots.
"""

from __future__ import annotations

import time

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QEventLoop, QTimer, Slot
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from ..common.doc_urls import numpy_doc_url, pyqtgraph_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from ..common.q_timer_pause import pauseWhileHidden
from .plot_reset import resetPlotItem

_PlotItemPage = "api_reference/graphicsItems/plotitem"
_PlotDataItemPage = "api_reference/graphicsItems/plotdataitem"
# Hors des documentations de doc_urls : la page du module time de Python.
_PerfCounterUrl = "https://docs.python.org/3/library/time.html#time.perf_counter"


class Envelope:
    """Une série réduite en colonnes : le minimum et le maximum de chacune."""

    def __init__(self, columns: int = 1024, block: int = 1) -> None:
        """Des colonnes vides, de `block` mesures chacune ; `columns` est pair."""
        self.times = np.zeros(columns)  # l'instant de la 1re mesure de chaque colonne
        self.lows = np.zeros(columns)   # le plus petit angle de chaque colonne
        self.highs = np.zeros(columns)  # le plus grand
        self.count = 0                  # les colonnes fermées
        self.block = block              # les mesures par colonne
        self.filled = 0                 # les mesures déjà dans la colonne ouverte
        # La colonne ouverte : son instant, son minimum, son maximum.
        self.openTime = 0.0
        self.openLow = 0.0
        self.openHigh = 0.0

    def append(self, times: np.ndarray, angles: np.ndarray) -> None:
        """Range des mesures dans les colonnes, en remplissant la colonne ouverte.

        `times` et `angles` sont deux tableaux de réels de forme (n,).
        """
        index = 0
        while index < times.shape[0]:
            # Ce qui manque à la colonne ouverte, sans dépasser les mesures reçues.
            take = min(self.block - self.filled, times.shape[0] - index)
            chunk = angles[index:index + take]
            if self.filled == 0:
                self.openTime = times[index]
                self.openLow = chunk.min()
                self.openHigh = chunk.max()
            else:
                self.openLow = min(self.openLow, chunk.min())
                self.openHigh = max(self.openHigh, chunk.max())
            self.filled += take
            index += take
            if self.filled == self.block:
                self.closeColumn()

    def closeColumn(self) -> None:
        """Range la colonne ouverte à la suite ; pleines, les colonnes fusionnent."""
        self.times[self.count] = self.openTime
        self.lows[self.count] = self.openLow
        self.highs[self.count] = self.openHigh
        self.count += 1
        self.filled = 0
        if self.count == self.times.shape[0]:
            self.mergePairs()

    def mergePairs(self) -> None:
        """Fusionne les colonnes voisines deux à deux : la moitié se libère."""
        half = self.count // 2
        self.times[:half] = self.times[0::2]
        self.lows[:half] = np.minimum(self.lows[0::2], self.lows[1::2])
        self.highs[:half] = np.maximum(self.highs[0::2], self.highs[1::2])
        self.count = half
        self.block *= 2

    def curve(self) -> tuple[np.ndarray, np.ndarray]:
        """Les instants et les angles à tracer.

        Rend deux tableaux de réels de même forme (n,). Des colonnes d'une
        seule mesure donnent les mesures elles-mêmes ; sinon, chaque colonne
        donne deux points au même instant, son minimum puis son maximum.
        """
        times = self.times[:self.count]
        lows = self.lows[:self.count]
        highs = self.highs[:self.count]
        if self.filled > 0:
            times = np.append(times, self.openTime)
            lows = np.append(lows, self.openLow)
            highs = np.append(highs, self.openHigh)
        if self.block == 1:
            return times.copy(), lows.copy()
        return np.repeat(times, 2), np.column_stack((lows, highs)).ravel()


class QTopicGrowingSeriesTab(QWidget):
    """Onglet de la notion 1.9 : une série gardée depuis le départ, et le coût de son graphique.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        plotWidget: Le widget du graphique, créé une seule fois.
        readout: La lecture, sous le graphique (outil présenté en 1.5).
        timer, refreshTimer: Les minuteurs des mesures et du graphique, créés
            une seule fois, arrêtés avant chaque rejeu.
        controls: Le panneau des contrôles des étapes « À vous » (plomberie).
        widthSlider, antialiasCheck, gridCheck: Les contrôles du dessin.
        reductionCheck, envelopeCheck, rateCombo, forwardButton, restartButton:
            Les contrôles de la série et du rythme.
        rng: Le générateur du bruit du capteur, ou None.
        times, angles: Les tableaux de la série, ou None.
        count: Le nombre de mesures rangées.
        curve: La courbe, ou None.
        envelope: L'enveloppe, ou None.
        envelopeUsed: True quand la courbe trace l'enveloppe.
        curveDirty: True quand la courbe est à retracer.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Une série qui croît"
    TabToolTip = ("Garder toutes les mesures sans écraser l'affichage : mesurer, réduire, un trait d'un pixel, "
                  "une enveloppe, un rythme")
    RecommendedPanelWidth = 640
    Objective = (
        "Garder toutes les mesures depuis le départ sans que le graphique écrase l'application : mesurer "
        "le coût d'un rafraîchissement, puis le borner, quelle que soit la durée."
    )
    KeyConcepts = [
        "Un tableau à capacité doublée garde toute la série sans recopier les mesures à chaque ajout.",
        "Une courbe ne se dessine pas quand on lui donne ses données : le dessin vient plus tard, par la "
        "boucle d'événements. Le coût d'un rafraîchissement se lit donc après ce dessin.",
        "Le coût suit la longueur de la série. Mais un graphique n'a que quelques centaines de colonnes de "
        "pixels : réduire la série au nombre de pixels, extrêmes gardés, ne change pas l'image.",
        "Le coût d'un trait suit sa longueur. Une série comprimée devient un zigzag pleine hauteur, où un "
        "trait épais lissé ou transparent coûte des centaines de fois plus qu'un trait d'un pixel.",
        "Une enveloppe garde le minimum et le maximum de chaque colonne, et fusionne ses colonnes deux à "
        "deux : son coût reste le même à toute durée, et aucun pic ne se perd.",
        "Les mesures arrivent vite, le graphique se retrace à son rythme. Les axes et la grille se "
        "redessinent à chaque changement d'étendue.",
    ]
    KeyApis = [
        "time.perf_counter", "QApplication.processEvents", "QEventLoop", "PlotItem.setDownsampling",
        "PlotItem.setClipToView", "PlotDataItem.setPen", "PlotItem.showGrid", "QTimer.setInterval",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.rng: np.random.Generator | None = None
        self.times: np.ndarray | None = None
        self.angles: np.ndarray | None = None
        self.count = 0
        self.curve: pg.PlotDataItem | None = None
        self.envelope: Envelope | None = None
        self.envelopeUsed = False
        self.curveDirty = False

        self.createPlotWidget()
        self.readout = QReadoutLabel()
        self.createTimers()
        pauseWhileHidden(self, self.timer)
        pauseWhileHidden(self, self.refreshTimer)
        self.controls = QControlPanel()
        self.widthSlider = self.controls.addSlider("Épaisseur du trait", 1, 4, 1, suffix=" px")
        self.antialiasCheck = self.controls.addCheckBox("Anticrénelage", checked=False)
        self.gridCheck = self.controls.addCheckBox("Grille", checked=False)
        self.reductionCheck = self.controls.addCheckBox("Réduction au nombre de pixels", checked=True)
        self.envelopeCheck = self.controls.addCheckBox("Enveloppe", checked=True)
        self.rateCombo = self.controls.addComboBox(
            "Retracé", [("15 fois par seconde", 67), ("30 fois par seconde", 33), ("50 fois par seconde", 20)])
        self.forwardButton = self.controls.addButton("Avancer de 10 min")
        self.restartButton = self.controls.addButton("Recommencer")

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.plotWidget, 1)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)

    def _resetState(self) -> None:
        """Arrête les minuteurs, vide le graphique et la lecture, et remet les contrôles à zéro."""
        self.timer.stop()
        self.refreshTimer.stop()
        self.controls.resetControls()
        plotItem = self.plotWidget.getPlotItem()
        resetPlotItem(plotItem)
        # resetPlotItem() ne remet ni la réduction ni le découpage à la vue : seule cette notion les règle.
        plotItem.setDownsampling(ds=1, auto=False)
        plotItem.setClipToView(False)
        self.readout.clear()
        self.rng = None
        self.times = None
        self.angles = None
        self.count = 0
        self.curve = None
        self.envelope = None
        self.envelopeUsed = False
        self.curveDirty = False

    # -- Étapes ------------------------------------------------------------------------------------

    def createPlotWidget(self) -> None:
        """Crée le widget du graphique, vide."""
        self.plotWidget = pg.PlotWidget()

    def setUpPlot(self) -> None:
        """Titre, axes et grille ; les deux axes suivent les données."""
        self.plotWidget.setTitle("Angle d'un pendule, mesuré 200 fois par seconde")
        self.plotWidget.setLabel("bottom", "Temps", units="s")
        self.plotWidget.setLabel("left", "Angle", units="°")
        self.plotWidget.showGrid(x=True, y=True, alpha=0.3)

    def createSensor(self) -> None:
        """Le générateur du bruit du capteur, à graine fixe."""
        self.rng = np.random.default_rng(7)

    def readSensor(self, t: float | np.ndarray) -> float | np.ndarray:
        """L'angle du pendule, en degrés : 20·cos(πt), plus un bruit.

        `t` est un instant en secondes, ou un tableau d'instants de forme
        (n,) ; le résultat est un réel, ou un tableau de réels de même forme.
        """
        return 20 * np.cos(np.pi * t) + self.rng.normal(0, 0.5, np.shape(t))

    def prepareRecording(self) -> None:
        """Le graphique et le capteur, prêts."""
        self.setUpPlot()
        self.createSensor()

    def createSeries(self) -> None:
        """Une série vide : deux tableaux de 1024 cases, et une courbe sans données."""
        self.times = np.zeros(1024)
        self.angles = np.zeros(1024)
        self.count = 0
        self.curve = self.plotWidget.plot(pen=pg.mkPen("y", width=2))

    def appendSamples(self, times: np.ndarray, angles: np.ndarray) -> None:
        """Range des mesures à la suite ; double la capacité tant qu'elle manque.

        `times` et `angles` sont deux tableaux de réels de forme (n,).
        """
        needed = self.count + times.shape[0]
        capacity = self.times.shape[0]
        while needed > capacity:
            capacity *= 2
        if capacity > self.times.shape[0]:
            # De nouveaux tableaux, et une seule recopie des mesures déjà rangées.
            grownTimes = np.zeros(capacity)
            grownAngles = np.zeros(capacity)
            grownTimes[:self.count] = self.times[:self.count]
            grownAngles[:self.count] = self.angles[:self.count]
            self.times = grownTimes
            self.angles = grownAngles
        self.times[self.count:needed] = times
        self.angles[self.count:needed] = angles
        self.count = needed

    def recordSamples(self, sampleCount: int) -> tuple[np.ndarray, np.ndarray]:
        """Lit `sampleCount` mesures du capteur, et les range à la suite de la série.

        Rend leurs instants et leurs angles : deux tableaux de réels de
        forme (sampleCount,).
        """
        times = (self.count + np.arange(sampleCount)) / 200
        angles = self.readSensor(times)
        self.appendSamples(times, angles)
        return times, angles

    def recordFirstMinute(self) -> None:
        """Une série vide, une minute de mesures, et la courbe qui les trace."""
        self.createSeries()
        self.recordSamples(60 * 200)
        self.curve.setData(self.times[:self.count], self.angles[:self.count])

    def measureRefresh(self, times: np.ndarray, angles: np.ndarray) -> None:
        """Rafraîchit la courbe ; la lecture donne la durée de setData() et du dessin.

        `times` et `angles` sont deux tableaux de réels de forme (n,).
        """
        start = time.perf_counter()
        self.curve.setData(times, angles)
        dataTime = time.perf_counter() - start
        # Les clics et les touches attendent la fin de la mesure.
        waiting = QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents
        QApplication.processEvents(waiting)  # le dessin demandé par setData()
        QApplication.processEvents(waiting)  # le second, si l'étendue a changé
        drawTime = time.perf_counter() - start - dataTime
        text = (f"{self.count} mesures, {times.shape[0]} points donnés ; "
                f"setData : {dataTime * 1000:.1f} ms ; dessin : {drawTime * 1000:.0f} ms")
        self.readout.setText(text.replace(".", ","))

    def measureFirstMinute(self) -> None:
        """Un rafraîchissement mesuré de la série d'une minute."""
        self.measureRefresh(self.times[:self.count], self.angles[:self.count])

    def recordTenMinutes(self) -> None:
        """Dix minutes de mesures de plus, d'un coup, puis un rafraîchissement mesuré."""
        self.recordSamples(10 * 60 * 200)
        self.measureRefresh(self.times[:self.count], self.angles[:self.count])

    def reduceToPixels(self) -> None:
        """La courbe réduite au nombre de pixels, extrêmes gardés ; puis une mesure."""
        self.plotWidget.setDownsampling(auto=True, mode="peak")
        self.measureRefresh(self.times[:self.count], self.angles[:self.count])

    def thinPen(self) -> None:
        """Un trait d'un pixel, puis un rafraîchissement mesuré."""
        self.curve.setPen(pg.mkPen("y"))
        self.measureRefresh(self.times[:self.count], self.angles[:self.count])

    def useEnvelope(self) -> None:
        """L'enveloppe de la série, en colonnes de 256 mesures ; la courbe la trace."""
        self.envelope = Envelope(block=256)
        self.envelope.append(self.times[:self.count], self.angles[:self.count])
        self.envelopeUsed = True
        times, angles = self.envelope.curve()
        self.measureRefresh(times, angles)

    def recordTwentyMinutes(self) -> None:
        """Une enveloppe neuve de la série, et 20 min de plus : ses colonnes fusionnent."""
        self.envelope = Envelope()
        self.envelope.append(self.times[:self.count], self.angles[:self.count])
        times, angles = self.recordSamples(20 * 60 * 200)
        self.envelope.append(times, angles)
        times, angles = self.envelope.curve()
        self.measureRefresh(times, angles)

    def createTimers(self) -> None:
        """Crée les deux minuteurs : celui des mesures, et celui du graphique."""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advanceRecording)
        self.refreshTimer = QTimer(self)
        self.refreshTimer.timeout.connect(self.updateCurve)

    @Slot()
    def advanceRecording(self) -> None:
        """Range 4 mesures dans la série et dans l'enveloppe, et lève le drapeau."""
        times, angles = self.recordSamples(4)
        self.envelope.append(times, angles)
        self.curveDirty = True

    def curveData(self) -> tuple[np.ndarray, np.ndarray]:
        """Ce que la courbe trace : l'enveloppe, ou toute la série.

        Rend deux tableaux de réels de même forme (n,), les instants et les
        angles.
        """
        if self.envelopeUsed:
            return self.envelope.curve()
        return self.times[:self.count], self.angles[:self.count]

    @Slot()
    def updateCurve(self) -> None:
        """Si la courbe est à retracer, baisse le drapeau et la retrace, en mesurant."""
        if self.curveDirty:
            self.curveDirty = False
            times, angles = self.curveData()
            self.measureRefresh(times, angles)

    def startRecording(self) -> None:
        """Démarre les minuteurs : mesures toutes les 20 ms, courbe toutes les 67 ms."""
        self.timer.start(20)
        self.refreshTimer.start(67)

    def fixAxes(self) -> None:
        """L'angle fixé de −30° à 30°, et plus de grille ; le temps suit la série."""
        self.plotWidget.setYRange(-30, 30, padding=0)
        self.plotWidget.showGrid(x=False, y=False)

    def connectDrawingControls(self) -> None:
        """Relie à leur slot les trois contrôles du dessin."""
        self.widthSlider.valueChanged.connect(self.setPenWidth)
        self.antialiasCheck.toggled.connect(self.setAntialiasing)
        self.gridCheck.toggled.connect(self.setGridVisible)

    @Slot(int)
    def setPenWidth(self, width: int) -> None:
        """Donne à la courbe un stylo de `width` pixels."""
        self.curve.setPen(pg.mkPen("y", width=width))
        self.curveDirty = True

    @Slot(bool)
    def setAntialiasing(self, enabled: bool) -> None:
        """Active ou coupe l'anticrénelage de la courbe, en lui redonnant ses données."""
        times, angles = self.curveData()
        self.curve.setData(times, angles, antialias=enabled)
        self.curveDirty = True

    @Slot(bool)
    def setGridVisible(self, visible: bool) -> None:
        """Montre ou cache la grille."""
        self.plotWidget.showGrid(x=visible, y=visible, alpha=0.3)
        self.curveDirty = True

    def connectSeriesControls(self) -> None:
        """Relie à leur slot les cinq contrôles de la série et du rythme."""
        self.reductionCheck.toggled.connect(self.setReduction)
        self.envelopeCheck.toggled.connect(self.setEnvelopeUsed)
        self.rateCombo.currentIndexChanged.connect(self.setRefreshRate)
        self.forwardButton.clicked.connect(self.advanceTenMinutes)
        self.restartButton.clicked.connect(self.restartRecording)

    @Slot(bool)
    def setReduction(self, enabled: bool) -> None:
        """Active ou coupe la réduction au nombre de pixels, et le découpage à la vue."""
        if enabled:
            self.plotWidget.setDownsampling(auto=True, mode="peak")
        else:
            self.plotWidget.setDownsampling(ds=1, auto=False)
        self.plotWidget.setClipToView(enabled)
        self.curveDirty = True

    @Slot(bool)
    def setEnvelopeUsed(self, used: bool) -> None:
        """Trace l'enveloppe, ou toute la série."""
        self.envelopeUsed = used
        self.curveDirty = True

    @Slot()
    def setRefreshRate(self) -> None:
        """Donne au minuteur du graphique l'intervalle choisi, en millisecondes."""
        self.refreshTimer.setInterval(self.rateCombo.currentData())

    @Slot()
    def advanceTenMinutes(self) -> None:
        """Dix minutes de mesures de plus, d'un coup, dans la série et dans l'enveloppe."""
        times, angles = self.recordSamples(10 * 60 * 200)
        self.envelope.append(times, angles)
        self.curveDirty = True

    @Slot()
    def restartRecording(self) -> None:
        """Vide la série et l'enveloppe : l'enregistrement repart de zéro."""
        self.count = 0
        self.envelope = Envelope()
        self.curveDirty = True

    def _exploreDrawing(self) -> None:
        """Connecte les contrôles du dessin, puis les révèle."""
        self.connectDrawingControls()
        self.controls.reveal(self.widthSlider, self.antialiasCheck, self.gridCheck)

    def _exploreSeries(self) -> None:
        """Connecte les contrôles de la série et du rythme, puis les révèle."""
        self.connectSeriesControls()
        self.controls.reveal(self.reductionCheck, self.envelopeCheck, self.rateCombo, self.forwardButton,
                             self.restartButton)
        self.setReduction(self.reductionCheck.isChecked())

    def checkPeak(self) -> None:
        """30 min avec un choc isolé : un pas fixe le perd, l'enveloppe le garde."""
        self.timer.stop()  # l'enregistrement s'arrête : la lecture garde le résultat
        self.refreshTimer.stop()
        times = np.arange(30 * 60 * 200) / 200
        angles = 20 * np.cos(np.pi * times)
        angles[123456] = 60.0  # un choc : une seule mesure à 60°
        step = times.shape[0] // 1000
        envelope = Envelope()
        envelope.append(times, angles)
        envelopeTimes, envelopeAngles = envelope.curve()
        text = (f"Une mesure sur {step} : maximum {angles[::step].max():.1f}° ; enveloppe, "
                f"{envelopeAngles.shape[0]} points : maximum {envelopeAngles.max():.1f}°")
        self.readout.setText(text.replace(".", ","))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le graphique et le capteur",
                explanation=(
                    "Rien de nouveau : le widget du graphique, son titre, ses axes et sa grille "
                    "(notion 1.1), et le capteur simulé de la notion 1.4, le même angle, 20·cos(πt), "
                    "avec le même bruit. Il mesure cette fois 200 fois par seconde : un capteur plus "
                    "rapide que celui de la notion 1.4. Les deux axes restent automatiques : ils "
                    "suivront les données."
                    "<br><br>La notion 1.4 gardait les dix dernières secondes dans un tampon de taille "
                    "fixe. Celle-ci garde <b>toutes</b> les mesures depuis le départ, comme on le fait "
                    "pour suivre une dérive lente ou relire une expérience entière. La série ne cesse "
                    "donc de croître : après une heure, elle compte 720 000 mesures."
                    "<br><br>Sous le graphique, la lecture (notion 1.5) donnera le coût de chaque "
                    "rafraîchissement. Elle est vide pour l'instant."
                ),
                run=self.prepareRecording,
                codeSource=(self.createPlotWidget, self.setUpPlot, self.createSensor, self.readSensor,
                            self.prepareRecording),
                references=[("PlotDataItem.setData", pyqtgraph_doc_url(_PlotDataItemPage, "PlotDataItem.setData"))],
            ),
            QStepWalkthrough.Step(
                title="Une série qui croît : la capacité doublée",
                explanation=(
                    "Ajouter des mesures à un tableau numpy en crée un nouveau, et recopie toutes les "
                    "anciennes. À chaque ajout, la recopie s'allonge : à 50 paquets par seconde, elle "
                    "prend environ un quart du temps après une heure, la moitié après deux."
                    "<br><br>Un <b>tableau à capacité doublée</b> réserve plus de cases qu'il n'en "
                    "faut. Il retient sa <b>capacité</b>, le nombre de cases réservées "
                    "(<code>self.times.shape[0]</code>), et le <b>compte</b> des cases écrites "
                    "(<code>self.count</code>). Quand la place manque, il double sa capacité, autant de "
                    "fois qu'il faut, puis recopie une seule fois son contenu dans un tableau neuf :"
                    "<ul>"
                    "<li><code>createSeries()</code> réserve 1024 cases par tableau, toutes à zéro "
                    "(<code>np.zeros</code>, notion 1.4), et crée une courbe encore vide, avec le "
                    "stylo de 2 px de la notion 1.4 ;</li>"
                    "<li><code>appendSamples(times, angles)</code> calcule le compte qu'il faudrait, "
                    "<code>needed</code>. Tant qu'il dépasse <code>capacity</code>, celle-ci double. "
                    "Si elle a changé, deux tableaux neufs de cette taille reçoivent les mesures déjà "
                    "rangées, une seule recopie, et remplacent les anciens. Puis les nouvelles mesures "
                    "s'écrivent à la suite, d'un seul geste, dans les cases <code>self.count</code> à "
                    "<code>needed</code> ;</li>"
                    "<li><code>recordSamples(sampleCount)</code> lit les mesures du capteur, à la "
                    "façon de la notion 1.4 : la mesure de rang k arrive à l'instant k / 200, en "
                    "secondes. Il les range, puis les rend, pour qui voudrait aussi les ranger "
                    "ailleurs.</li>"
                    "</ul>"
                    "La courbe reçoit la partie écrite, <code>self.times[:self.count]</code> : une vue, "
                    "sans copie. Après un agrandissement, la courbe garde l'ancien tableau jusqu'au "
                    "<code>setData()</code> suivant, qui lui donne la vue du nouveau. "
                    "Chaque agrandissement recopie autant de cases que toutes les recopies d'avant "
                    "réunies : le travail total reste sous deux recopies de la série."
                    "<br><br><i>Pour l'exemple</i> : <code>recordFirstMinute()</code> range une minute "
                    "de mesures d'un seul coup, 12 000 mesures. La capacité double quatre fois, de 1024 à "
                    "16 384 cases. À gauche, la première minute : 30 périodes du pendule."
                ),
                run=self.recordFirstMinute,
                codeSource=(self.createSeries, self.appendSamples, self.recordSamples, self.recordFirstMinute),
                references=[("numpy.zeros", numpy_doc_url("zeros"))],
            ),
            QStepWalkthrough.Step(
                title="Mesurer un rafraîchissement",
                explanation=(
                    "Un <b>rafraîchissement</b>, c'est donner ses données à la courbe, puis la "
                    "redessiner. Le piège : <code>setData()</code> ne dessine pas. Il range les "
                    "données et <b>demande</b> un dessin. Le dessin a lieu plus tard, quand la boucle "
                    "d'événements de Qt reprend la main. Chronométrer <code>setData()</code> seul "
                    "oublierait presque tout le travail."
                    "<br><br><code>measureRefresh(times, angles)</code> fait le rafraîchissement et le "
                    "mesure :"
                    "<ul>"
                    "<li><code>time.perf_counter()</code> rend une horloge en secondes ; l'écart entre "
                    "deux lectures donne une durée ;</li>"
                    "<li><code>QApplication.processEvents()</code> traite tout de suite les événements "
                    "en attente, dont le dessin demandé, puis rend la main. Le dessin a donc lieu entre "
                    "les deux lectures de l'horloge. La documentation la range sous "
                    "<code>QCoreApplication</code>, dont <code>QApplication</code> hérite ;</li>"
                    "<li>il est appelé <b>deux fois</b>. Tant que l'ajustement automatique est actif "
                    "(notion 1.7), la zone visible applique la nouvelle étendue pendant le dessin, et en "
                    "demande souvent un second, aussi cher. Le second appel le compte aussi. Sans lui, "
                    "la lecture sous-estimerait jusqu'à deux fois ;</li>"
                    "<li><code>QEventLoop</code> est la classe de la boucle d'événements de Qt. Elle "
                    "définit les drapeaux de <code>processEvents()</code>. Celui-ci, "
                    "<code>QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents</code>, laisse les "
                    "clics et les touches en attente : un clic traité au milieu de la mesure "
                    "lancerait son action en plein rafraîchissement, et la lecture la compterait.</li>"
                    "</ul>"
                    "La lecture donne le nombre de mesures, le nombre de points donnés à la courbe, "
                    "puis les deux durées. Le dessin mesuré est celui de toute la fenêtre qui attendait, "
                    "graphique compris : la lecture elle-même, par exemple. <code>replace(\".\", \",\")</code> met la virgule décimale "
                    "(notion 1.3)."
                    "<br><br>Ces durées dépendent de la machine, de la taille de la fenêtre et de ce qui "
                    "tourne à côté : la même mesure varie facilement du simple au double. Seuls les "
                    "rapports d'une étape à l'autre comptent. Ici, <code>setData()</code> prend moins "
                    "d'une milliseconde, et le dessin des dizaines : c'est lui qui coûte."
                    "<br><br>Appeler <code>processEvents()</code> dans son propre code n'est pas un "
                    "geste ordinaire : c'est un outil de diagnostic, qu'on retire une fois le réglage "
                    "choisi. Il ne reste alors que <code>self.curve.setData(times, angles)</code>. "
                    "L'étape « Retracer à son rythme » dit pourquoi."
                ),
                run=self.measureFirstMinute,
                codeSource=(self.measureRefresh, self.measureFirstMinute),
                references=[
                    ("time.perf_counter", _PerfCounterUrl),
                    ("QCoreApplication.processEvents", qt_doc_url("QtCore", "QCoreApplication", "processEvents")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Dix minutes de plus : le coût suit la série",
                explanation=(
                    "Rien de nouveau dans le code : <code>recordTenMinutes()</code> range dix minutes de "
                    "mesures d'un coup, 120 000 de plus, puis mesure un rafraîchissement."
                    "<br><br>La lecture le montre : avec onze fois plus de mesures, le dessin coûte "
                    "plusieurs fois plus, de l'ordre de la centaine de millisecondes. "
                    "<code>setData()</code>, lui, reste de l'ordre de la milliseconde. Le coût suit la "
                    "longueur de la série : il ne cesse de croître. Retracé plusieurs dizaines de fois "
                    "par seconde, comme un graphique en temps réel, il occuperait tout le temps de "
                    "l'application, qui cesserait de répondre."
                    "<br><br>À gauche, la courbe n'est plus qu'une bande pleine : 330 périodes du "
                    "pendule sur quelques centaines de pixels de large. L'œil ne distingue plus une "
                    "oscillation, et pourtant chacune est dessinée."
                ),
                run=self.recordTenMinutes,
                references=[("PlotDataItem.setData", pyqtgraph_doc_url(_PlotDataItemPage, "PlotDataItem.setData"))],
            ),
            QStepWalkthrough.Step(
                title="Réduire au nombre de pixels",
                explanation=(
                    "Le graphique n'a que quelques centaines de colonnes de pixels. Dans chacune, l'œil "
                    "ne voit qu'un trait vertical, de la plus petite à la plus grande valeur de la "
                    "colonne. Dessiner les autres points ne change rien à l'image."
                    "<br><br><code>setDownsampling(auto=True, mode=\"peak\")</code>, une méthode du "
                    "graphique, réduit chaque courbe au nombre de pixels avant de la dessiner. "
                    "<code>auto=True</code> choisit le facteur de réduction selon l'étendue visible ; "
                    "sans lui, et sans facteur fixe donné par <code>ds</code>, rien n'est réduit. "
                    "<code>mode</code> dit ce qu'on garde de chaque paquet de points :"
                    "<ul>"
                    "<li><code>\"peak\"</code> : son minimum et son maximum. L'image ne change pas, et "
                    "aucun pic ne se perd ;</li>"
                    "<li><code>\"subsample\"</code> : son premier point, et <code>\"mean\"</code> : sa "
                    "moyenne. Plus rapides, ils perdent un pic plus étroit que le paquet.</li>"
                    "</ul>"
                    "Le widget relaie cette méthode du graphique (notion 1.7). Réglée sur le graphique, "
                    "elle vaut aussi pour les courbes ajoutées ensuite. Sur une seule courbe, la même "
                    "méthode nomme son paramètre <code>method</code>, et non <code>mode</code>, et se "
                    "règle après l'ajout : l'ajout impose à la courbe le réglage du graphique. La "
                    "réduction suppose des instants également espacés, comme ceux du capteur."
                    "<br><br>La lecture : le dessin baisse nettement, plusieurs fois. Les points "
                    "donnés restent les mêmes : la réduction se fait dans PyQtGraph. Il garde environ "
                    "cinq points par colonne de pixels, d'où quelques milliers de points tracés. "
                    "<code>setData()</code> monte un peu : la réduction parcourt toute la série à "
                    "chaque <code>setData()</code>. Ce travail-là croît encore avec la série."
                    "<br><br><i>Essai</i> : agrandir quelques secondes à la molette. Les oscillations "
                    "reparaissent, point par point. Revenir par le bouton « A » (notion 1.1)."
                ),
                run=self.reduceToPixels,
                references=[
                    ("PlotItem.setDownsampling", pyqtgraph_doc_url(_PlotItemPage, "PlotItem.setDownsampling")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le trait d'un pixel",
                explanation=(
                    "La série est réduite, mais très comprimée : chaque colonne de pixels couvre "
                    "plusieurs oscillations. Ses points font donc un <b>zigzag pleine hauteur</b> dans "
                    "chaque colonne, de −21° à 21° et retour : l'amplitude de 20°, plus le bruit. Le "
                    "nombre de points ne croît plus, mais presque chaque segment traverse maintenant "
                    "toute la hauteur du graphique : le trait est des dizaines de fois plus long que "
                    "celui d'une courbe lisible."
                    "<br><br><code>setPen()</code>, une méthode de la courbe, change son stylo. "
                    "<code>pg.mkPen(\"y\")</code> (notion 1.1) donne un trait d'un pixel. Trois façons "
                    "de dessiner un trait, de la plus rapide à la plus lente :"
                    "<ul>"
                    "<li>1 px : Qt trace une ligne d'un pixel de large par un chemin rapide, pixel "
                    "après pixel, lissée ou non ;</li>"
                    "<li>plus épais, opaque et sans anticrénelage : PyQtGraph découpe la courbe en "
                    "segments séparés, que Qt trace un à un. Environ 1,5 fois le coût d'un pixel ;</li>"
                    "<li>plus épais, et lissé ou transparent : les segments se chevaucheraient de "
                    "façon visible, et PyQtGraph trace alors la courbe d'un seul chemin. Qt en fait une "
                    "surface, qu'il remplit : le coût suit la surface d'encre. Sur un zigzag pleine "
                    "hauteur, c'est <b>100 à 300 fois</b> le coût d'un pixel.</li>"
                    "</ul>"
                    "Face au trait de 2 px opaque, le gain du pixel est donc modeste, d'un tiers environ "
                    "en moyenne : une seule lecture peut ne pas le montrer, tant la mesure varie. Le "
                    "1 px avec anticrénelage (bords adoucis) coûte lui aussi environ 1,5 fois. Une "
                    "couleur transparente se donne par un quatrième nombre, l'opacité : "
                    "<code>pg.mkPen((255, 255, 0, 150), width=2)</code>. Sur un écran mis à l'échelle "
                    "(150 %, 200 %), tout coûte plus cher ; les rapports restent."
                    "<br><br>L'anticrénelage se règle par courbe, <code>plot(…, antialias=True)</code>, ou pour "
                    "tout PyQtGraph, <code>pg.setConfigOptions(antialias=True)</code>. Ce réglage "
                    "global ne change que les courbes créées ensuite. Deux autres réglages coûtent sur "
                    "une longue série : un remplissage sous la courbe, de 1,5 à 2 fois, et des "
                    "symboles sur chaque point, 1,5 fois, avec un <code>setData()</code> plusieurs fois "
                    "plus long. PyQtGraph peut aussi dessiner par OpenGL (<code>useOpenGL</code>) : "
                    "une option avancée, qui dépend de la carte graphique, hors de ce guide."
                ),
                run=self.thinPen,
                references=[
                    ("PlotDataItem.setPen", pyqtgraph_doc_url(_PlotDataItemPage, "PlotDataItem.setPen")),
                    ("pg.setConfigOptions", pyqtgraph_doc_url("api_reference/config_options", "setConfigOptions")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'enveloppe : le minimum et le maximum de chaque colonne",
                explanation=(
                    "La réduction de PyQtGraph refait son travail sur toute la série à chaque "
                    "<code>setData()</code>. Pour une série qui croît sans fin, on réduit plutôt "
                    "<b>en amont</b>, au fil des mesures, dans une <b>enveloppe</b> : des colonnes qui "
                    "gardent chacune le minimum et le maximum d'un bloc de mesures consécutives."
                    "<br><br>Le code montre la classe <code>Envelope</code> en plan : tous ses "
                    "membres en entier, sauf <code>mergePairs()</code>, réduite à sa signature et à la "
                    "première ligne de sa docstring. <code>...</code> remplace son corps, montré à "
                    "l'étape suivante."
                    "<ul>"
                    "<li><code>__init__</code> prépare <code>columns</code> colonnes, 1024 par défaut, "
                    "de <code>block</code> mesures chacune. Trois tableaux les gardent : l'instant de "
                    "la première mesure, le minimum, le maximum. La colonne en cours de remplissage, "
                    "la colonne <b>ouverte</b>, a ses trois valeurs à part. Attention : "
                    "<code>count</code> y compte des colonnes, et non des mesures comme dans la "
                    "page ;</li>"
                    "<li><code>append(times, angles)</code> remplit la colonne ouverte avec ce qui lui "
                    "manque, <code>take</code> mesures. <code>chunk.min()</code> et "
                    "<code>chunk.max()</code> rendent le plus petit et le plus grand élément du "
                    "tableau <code>chunk</code>. Une colonne pleine se ferme ;</li>"
                    "<li><code>closeColumn()</code> range la colonne ouverte à la suite. Quand les "
                    "colonnes sont pleines, elle appelle <code>mergePairs()</code> ;</li>"
                    "<li><code>curve()</code> rend les points à tracer. Pour chaque colonne, deux "
                    "points au même instant, son minimum puis son maximum : un trait vertical. "
                    "<code>np.repeat(times, 2)</code> écrit chaque instant deux fois ; "
                    "<code>np.column_stack((lows, highs)).ravel()</code> range les minimums et les "
                    "maximums côte à côte, puis les lit ligne par ligne. "
                    "<code>np.append</code> y ajoute la colonne ouverte. Des colonnes d'une seule "
                    "mesure donnent les mesures elles-mêmes, en copies (<code>copy()</code>) : la "
                    "courbe ne garde ainsi aucune vue sur des tableaux que l'enveloppe récrira.</li>"
                    "</ul>"
                    "<code>useEnvelope()</code> crée une enveloppe de 256 mesures par colonne, y range "
                    "toute la série d'un seul appel, et la donne à la courbe. Onze minutes font 516 "
                    "colonnes : elles ne sont pas pleines. <code>self.envelopeUsed</code> retient que la "
                    "courbe trace l'enveloppe."
                    "<br><br>La lecture : environ un millier de points donnés au lieu de 132 000, et un "
                    "<code>setData()</code> de l'ordre de la milliseconde. À gauche, la même image. "
                    "Agrandie, en revanche, l'enveloppe ne montre que ses colonnes, en dents de scie, "
                    "et non les oscillations : elle sert à voir toute la série d'un coup."
                    "<br><br>Le pendule du kit du projet 2 emploie le même algorithme "
                    "(<code>_Envelope</code>), pour plusieurs grandeurs à la fois. Il n'a pas le "
                    "paramètre <code>block</code> : ses colonnes partent toujours d'une mesure, et "
                    "s'élargissent par la fusion de l'étape suivante."
                ),
                run=self.useEnvelope,
                codeSource=(Outline(Envelope, complete=["__init__", "append", "closeColumn", "curve"],
                                    bodyComment="étape suivante"),
                            self.useEnvelope),
                references=[
                    ("numpy.repeat", numpy_doc_url("repeat")),
                    ("numpy.column_stack", numpy_doc_url("column_stack")),
                    ("numpy.append", numpy_doc_url("append")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Quand les colonnes sont pleines : la fusion par paires",
                explanation=(
                    "Avec des blocs fixes, les colonnes finiraient par manquer. "
                    "<code>mergePairs()</code> les fusionne deux à deux : chaque paire de colonnes "
                    "voisines devient une seule, qui garde le plus petit des deux minimums et le plus "
                    "grand des deux maximums. La moitié des colonnes se libère, et chaque colonne "
                    "comptera désormais deux fois plus de mesures (<code>self.block *= 2</code>)."
                    "<ul>"
                    "<li><code>self.lows[0::2]</code> désigne les colonnes paires, "
                    "<code>self.lows[1::2]</code> les impaires : les deux membres de chaque paire ;</li>"
                    "<li><code>np.minimum(a, b)</code> et <code>np.maximum(a, b)</code> rendent, case "
                    "par case, le plus petit et le plus grand de deux tableaux ;</li>"
                    "<li>l'instant d'une paire est celui de sa première colonne. Les cases lues et "
                    "les cases écrites se chevauchent, mais numpy lit toute la source avant "
                    "d'écrire.</li>"
                    "</ul>"
                    "<code>recordTwentyMinutes()</code> crée une enveloppe neuve, d'une mesure par "
                    "colonne, comme le pendule du kit : tant que ses 1024 colonnes ne sont pas pleines, "
                    "la courbe trace les mesures telles quelles. Elle y range toute la série, puis "
                    "vingt minutes de plus. Les colonnes fusionnent neuf fois : 512 mesures par "
                    "colonne."
                    "<br><br>La lecture : la série a presque triplé, mais les points donnés restent "
                    "entre 1 000 et 2 000, et le rafraîchissement ne coûte pas plus. Ajouter une mesure "
                    "coûte aussi le même temps à toute durée. Et aucun pic ne se perd : un maximum "
                    "reste le maximum de sa colonne, à chaque fusion. L'annexe le vérifie."
                ),
                run=self.recordTwentyMinutes,
                codeSource=(Envelope.mergePairs, self.recordTwentyMinutes),
                references=[
                    ("numpy.minimum", numpy_doc_url("minimum")),
                    ("numpy.maximum", numpy_doc_url("maximum")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Retracer à son rythme",
                explanation=(
                    "Place au temps réel, comme à la notion 1.4, avec deux minuteurs "
                    "(<code>QTimer</code>) au lieu d'un :"
                    "<ul>"
                    "<li><code>timer</code>, celui des mesures, appelle "
                    "<code>advanceRecording()</code> toutes les 20 ms. Le capteur livre un paquet de 4 "
                    "mesures, soit 200 par seconde. Le slot les range dans la série et dans "
                    "l'enveloppe, puis lève un <b>drapeau</b> : <code>self.curveDirty</code>, vrai quand "
                    "la courbe est à retracer, faux au départ. Il ne dessine rien ;</li>"
                    "<li><code>refreshTimer</code>, celui du graphique, appelle "
                    "<code>updateCurve()</code> toutes les 67 ms, environ 15 fois par seconde. Si le "
                    "drapeau est levé, le slot le baisse et retrace la courbe, en mesurant ;</li>"
                    "<li><code>curveData()</code> rend ce que la courbe trace : l'enveloppe, ou toute "
                    "la série.</li>"
                    "</ul>"
                    "Les mesures arrivent 50 fois par seconde ; le graphique se retrace à son rythme. "
                    "Un graphique se lit sur des secondes : 15 rafraîchissements par seconde suffisent. "
                    "Mesuré dans cette notion : demander 50 retracés par seconde occupe l'application "
                    "presque deux fois plus que 15, et non trois fois plus. Chaque retracé dure des "
                    "dizaines de millisecondes : l'application n'en obtient que 20 à 30 par seconde. Un "
                    "minuteur en retard ne rattrape pas ses appels manqués, et une part du travail, "
                    "ranger les mesures, ne dépend pas du rythme du graphique."
                    "<br><br>Ce même retard touche le minuteur des mesures. Ici, l'instant d'une mesure "
                    "se compte en appels (<code>self.count / 200</code>) : sous une forte charge, le "
                    "temps tracé prendrait du retard sur l'horloge. Une vraie mesure tient son instant "
                    "de sa source, jamais du nombre d'appels d'un minuteur."
                    "<br><br>Pendant les deux <code>processEvents()</code> de la mesure, le minuteur des "
                    "mesures peut ranger un paquet : la lecture compte ces quelques microsecondes. Un "
                    "minuteur ne se rappelle jamais lui-même pendant son propre slot. Mais un slot relié "
                    "à un signal venu d'un autre fil d'exécution, comme les livraisons d'un calcul fait "
                    "à part, <b>est</b> rappelé pendant ses propres <code>processEvents()</code>, "
                    "l'un dans l'autre. La mesure reste donc un diagnostic. Dans une application, "
                    "<code>updateCurve()</code> garde seulement "
                    "<code>self.curve.setData(times, angles)</code>, sans mesure."
                    "<br><br><code>createTimers()</code> est affichée pour être lue : elle s'est "
                    "exécutée une seule fois, à la création de la page. À cette étape s'exécute "
                    "<code>startRecording()</code>. Quand on quitte cette notion, le guide arrête les "
                    "minuteurs, et les relance au retour."
                ),
                run=self.startRecording,
                codeSource=(self.createTimers, self.advanceRecording, self.curveData, self.updateCurve,
                            self.startRecording),
                references=[("QTimer", qt_doc_url("QtCore", "QTimer"))],
            ),
            QStepWalkthrough.Step(
                title="Les axes : une plage fixe contre l'ajustement automatique",
                explanation=(
                    "Il reste un coût fixe, qui ne dépend pas de la courbe : les graduations, leurs "
                    "nombres et la grille. Ils se redessinent chaque fois que l'étendue change. Avec "
                    "l'ajustement automatique (notion 1.7), elle change à presque chaque "
                    "rafraîchissement."
                    "<ul>"
                    "<li><code>setYRange(-30, 30, padding=0)</code> (notion 1.2) fixe l'angle : "
                    "l'amplitude est connue, ±20° et le bruit. Les graduations de gauche ne bougent "
                    "plus. Une plage fixe suppose des valeurs bornées : elle cacherait tout ce qui en "
                    "sort, comme le choc à 60° de l'annexe. Sinon, on l'élargit quand l'enveloppe en "
                    "sort (<code>self.envelope.highs</code>) ;</li>"
                    "<li><code>showGrid(x=False, y=False)</code>, le contraire du geste de la notion "
                    "1.1, retire la grille. Redessinée avec les graduations, elle coûtait le plus : "
                    "sans elle, le dessin baisse de moitié, ou plus.</li>"
                    "</ul>"
                    "Mesuré, les deux ensemble : deux à quatre fois moins de dessin. Le temps, lui, doit "
                    "suivre la série : son axe reste automatique, et son étendue change toujours. On pourrait aussi le faire avancer par bonds, de dix "
                    "minutes en dix minutes, par un <code>setXRange()</code> quand la série dépasse."
                    "<br><br>L'axe du temps s'écrit en « ks », des milliers de secondes : PyQtGraph "
                    "ajoute le préfixe à l'unité (notion 1.1)."
                ),
                run=self.fixAxes,
                references=[
                    ("ViewBox.setYRange", pyqtgraph_doc_url("api_reference/graphicsItems/viewbox",
                                                            "ViewBox.setYRange")),
                    ("PlotItem.showGrid", pyqtgraph_doc_url(_PlotItemPage, "PlotItem.showGrid")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : le dessin",
                explanation=(
                    "Trois contrôles paraissent sous la lecture. "
                    "<code>connectDrawingControls()</code> les relie à leur slot. Chacun lève le "
                    "drapeau : le prochain rafraîchissement mesure le nouveau réglage."
                    "<ul>"
                    "<li>le sélecteur numérique (un curseur, <code>QSlider</code>) "
                    "<code>widthSlider</code>, « Épaisseur du trait », de "
                    "1 à 4 px, à 1 px au départ. <code>setPenWidth()</code> donne à la courbe un "
                    "stylo de cette largeur ;</li>"
                    "<li>la case à cocher <code>antialiasCheck</code>, « Anticrénelage », décochée. "
                    "Nouveau : <code>setData(…, antialias=…)</code> règle l'anticrénelage d'une "
                    "courbe. Donné sans données, il viderait la courbe : "
                    "<code>setAntialiasing()</code> redonne donc les siennes ;</li>"
                    "<li>la case à cocher <code>gridCheck</code>, « Grille », décochée. Cochée, elle "
                    "remet la grille de la notion 1.1.</li>"
                    "</ul>"
                    "Cocher « Anticrénelage » : le dessin croît un peu. Monter l'épaisseur à 2 px, "
                    "anticrénelage coché : le dessin explose, des secondes par rafraîchissement, et le "
                    "guide répond mal. Revenir à 1 px. Cocher « Grille », lire, puis décocher."
                ),
                run=self._exploreDrawing,
                codeSource=(self.connectDrawingControls, self.setPenWidth, self.setAntialiasing,
                            self.setGridVisible),
                references=[("PlotDataItem.setData", pyqtgraph_doc_url(_PlotDataItemPage, "PlotDataItem.setData"))],
            ),
            QStepWalkthrough.Step(
                title="À vous : la série et le rythme",
                explanation=(
                    "Cinq contrôles de plus. <code>connectSeriesControls()</code> les relie à leur "
                    "slot."
                    "<ul>"
                    "<li>la case <code>reductionCheck</code>, « Réduction au nombre de pixels », "
                    "cochée. Décochée, <code>setDownsampling(ds=1, auto=False)</code> coupe la "
                    "réduction : un facteur fixe de 1, un point sur un. Nouveau : "
                    "<code>setClipToView(True)</code>, une méthode du graphique comme la réduction, ne "
                    "garde que les points de l'étendue visible. Sans effet sur la vue entière, il "
                    "compte quand on agrandit, et suppose des instants croissants ;</li>"
                    "<li>la case <code>envelopeCheck</code>, « Enveloppe », cochée. Décochée, la "
                    "courbe trace toute la série ;</li>"
                    "<li>la liste déroulante <code>rateCombo</code>, « Retracé », sur « 15 fois par "
                    "seconde ». Chaque choix porte, depuis la création de la liste, l'intervalle du "
                    "minuteur du graphique, en millisecondes : 67, 33 ou 20. Le slot ignore l'indice "
                    "que le signal envoie, et lit <code>currentData()</code> (notion 1.7). Nouveau : "
                    "<code>setInterval()</code> change l'intervalle d'un minuteur, en marche ou "
                    "non ;</li>"
                    "<li>le bouton <code>forwardButton</code>, « Avancer de 10 min », range 120 000 "
                    "mesures d'un coup, dans la série et dans l'enveloppe ;</li>"
                    "<li>le bouton <code>restartButton</code>, « Recommencer », vide les deux : le "
                    "compte revient à 0, et une enveloppe neuve remplace l'ancienne. Les tableaux "
                    "gardent leur capacité.</li>"
                    "</ul>"
                    "<b>Quand prendre l'enveloppe, quand la réduction ?</b>"
                    "<ul>"
                    "<li>l'enveloppe, pour regarder en entier une série qui croît sans fin : son coût "
                    "ne dépend pas de la durée ;</li>"
                    "<li>la réduction et le découpage à la vue, pour une série de taille bornée, ou "
                    "pour agrandir : la série entière, gardée dans le tableau à capacité doublée, "
                    "montre alors le détail que l'enveloppe a perdu ;</li>"
                    "<li>les deux ensemble ne coûtent ni ne gagnent rien de mesurable : sur un ou deux "
                    "milliers de points, la réduction n'a presque rien à faire.</li>"
                    "</ul>"
                    "Pour permettre d'agrandir, on trace donc l'enveloppe à la vue entière, et la série "
                    "entière réduite dès que l'utilisateur agrandit : "
                    "<code>sigRangeChangedManually</code> (notion 1.7) le signale."
                    "<br><br>Avancer plusieurs fois de dix minutes : les durées de la lecture ne "
                    "bougent pas. Décocher « Enveloppe » : <code>setData()</code> croît avec la série, "
                    "le dessin reste raisonnable. Décocher aussi « Réduction » : le dessin croît à "
                    "chaque avance. Cliquer « Recommencer » pour retrouver un guide qui répond. "
                    "Choisir « 50 fois par seconde » : on demande trois fois plus de retracés, mais "
                    "l'application n'en obtient pas autant (étape « Retracer à son rythme »)."
                    "<br><br><i>Essai</i> : décocher « Enveloppe », puis agrandir une seconde à la "
                    "molette : la série réduite montre les oscillations, que l'enveloppe ne montre "
                    "pas."
                ),
                run=self._exploreSeries,
                codeSource=(self.connectSeriesControls, self.setReduction, self.setEnvelopeUsed,
                            self.setRefreshRate, self.advanceTenMinutes, self.restartRecording),
                references=[
                    ("PlotItem.setClipToView", pyqtgraph_doc_url(_PlotItemPage, "PlotItem.setClipToView")),
                    ("QTimer.setInterval", qt_doc_url("QtCore", "QTimer", "setInterval")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : l'enveloppe garde les pics",
                explanation=(
                    "Une enveloppe ne vaut que si elle garde les extrêmes. <code>checkPeak()</code> "
                    "le vérifie sur une série à part, sans le graphique : 30 minutes de l'angle, sans "
                    "bruit, et un <b>choc</b>, une seule mesure à 60°."
                    "<ul>"
                    "<li><code>angles[::step]</code> garde une mesure sur <code>step</code>, ici une "
                    "sur 360 : une réduction à mille points par un <b>pas fixe</b>. Son maximum, "
                    "<code>max()</code>, manque le choc ;</li>"
                    "<li>l'enveloppe de la même série le garde : son maximum vaut 60°.</li>"
                    "</ul>"
                    "Le minuteur des mesures et celui du graphique s'arrêtent d'abord : sinon, le "
                    "rafraîchissement suivant récrirait la lecture. Revenir à une étape précédente "
                    "relance l'enregistrement."
                ),
                run=self.checkPeak,
                appendix="Vérification explicite, hors du graphique",
            ),
        ]
