"""Notion 4.1 : un tableau de bord, la synthèse du guide.

Contexte : une plaque de 40 cm × 30 cm est chauffée par deux éléments. Le
premier chauffe sans varier ; le second suit un cycle de 8 s. Un capteur,
posé entre les deux, mesure la température 20 fois par seconde. Le tableau
de bord réunit, dans une seule grille de graphiques, la carte de la plaque
et l'historique du capteur, avec un seuil d'alerte, la moyenne et l'écart
type des dix dernières secondes.

Les gestes du guide (D-039) : la grille de graphiques (1.5), la carte de
chaleur et sa barre de couleurs (2.4, 2.5), un nuage d'un point (1.2), le
tampon et le minuteur (1.4), la ligne déplaçable (1.3), la moyenne et
l'écart type (1.6), les axes fixes sans grille et deux minuteurs à deux
rythmes (1.9). Chaque étape renvoie à sa notion d'origine. Deux réglages
de Qt sont nouveaux, chacun à son étape. La lecture prend une taille fixe,
mesurée sur son texte le plus long, parce que son texte change plusieurs
fois par seconde (T-596). Le minuteur des mesures devient précis
(`Qt.TimerType.PreciseTimer`) : ordinaire, il n'appelle son slot
qu'environ 16 fois par seconde sous Windows au lieu de 20, et le temps du
tableau de bord prend du retard sur l'horloge (T-597). Une petite variante
s'explique sur place (T-597) : l'axe du temps du capteur, relatif à
l'instant présent, de -10 à 0 s, la condition d'un axe fixe.

Chaque étape est une méthode de `QTopicDashboardTab`. La pause quand la
page est cachée est de la plomberie (`pauseWhileHidden`), dite en mots.
"""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt, QTimer, Slot
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..common.doc_urls import numpy_doc_url, pyqtgraph_doc_url, qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from ..common.q_timer_pause import pauseWhileHidden
from .plot_reset import removeLayoutItems, resetPlotItem

_ImageItemPage = "api_reference/graphicsItems/imageitem"


def plateTemperature(x: float | np.ndarray, y: float | np.ndarray, t: float | np.ndarray) -> float | np.ndarray:
    """La température en (x, y), en °C, à l'instant t, en secondes.

    20 °C partout, plus une bosse en cloche par élément chauffant : celui
    de gauche, en (10, 15), ajoute 40 °C en son centre ; celui de droite,
    en (30, 15), ajoute entre 5 et 55 °C, sur un cycle de 8 s. `x`, `y` et
    `t` sont des réels, ou des tableaux de même forme ; le résultat a cette
    forme.
    """
    left = 40 * np.exp(-((x - 10) ** 2 + (y - 15) ** 2) / 98)
    right = (
        (30 + 25 * np.sin(2 * np.pi * t / 8))
        * np.exp(-((x - 30) ** 2 + (y - 15) ** 2) / 98)
    )
    return 20 + left + right


def temperatureGrid(t: float) -> np.ndarray:
    """La température de la plaque à l'instant t, sur une grille de 81 × 61 points.

    Un point tous les 0,5 cm.

    Rend un tableau de réels de forme (81, 61) : grid[i, j] vaut la
    température en (xs[i], ys[j]).
    """
    xs = np.linspace(0, 40, 81)
    ys = np.linspace(0, 30, 61)
    gridX, gridY = np.meshgrid(xs, ys, indexing="ij")
    return plateTemperature(gridX, gridY, t)


class QTopicDashboardTab(QWidget):
    """Onglet de la notion 4.1 : un tableau de bord qui surveille une plaque chauffée.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        layoutWidget, mapPlot, sensorPlot: La grille de graphiques et ses
            deux graphiques, créés une seule fois.
        readout: La lecture sous la grille (outil présenté en 1.5) ; sa
            taille, fixée par une étape, redevient libre avant chaque rejeu.
        timer, readoutTimer: Les minuteurs des mesures et de la lecture,
            créés une seule fois, arrêtés avant chaque rejeu.
        controls: Les contrôles des étapes « À vous » (plomberie).
        pauseButton: Le bouton de pause et de reprise.
        time: L'instant présent du tableau de bord, en secondes.
        image: L'image de la plaque, ou None.
        rng: Le générateur du bruit du capteur, ou None.
        sensorPoint: Le point du capteur sur la carte, ou None.
        times, temperatures: Le tampon des mesures, ou None.
        curve: La courbe des mesures, ou None.
        threshold: Le seuil d'alerte, en °C.
        thresholdLine: La ligne du seuil, ou None.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Un tableau de bord"
    TabToolTip = "Une carte, un capteur en temps réel, un seuil et des statistiques, dans une seule grille"
    RecommendedPanelWidth = 640
    Objective = (
        "Réunir dans un tableau de bord les gestes du guide : la carte d'une plaque chauffée, "
        "la température d'un capteur en temps réel, un seuil d'alerte, la moyenne et l'écart "
        "type des 10 dernières secondes, le tout mis à jour par deux minuteurs : celui des "
        "mesures, et celui, plus lent, de la lecture. La lecture garde une taille fixe, et le "
        "minuteur des mesures, précis, tient son intervalle."
    )
    KeyConcepts = [
        "Un tableau de bord est une grille de graphiques : chaque graphique répond à une "
        "question, et tous montrent le même instant.",
        "La carte montre la plaque entière à un instant ; la courbe montre un seul point au fil "
        "du temps. Les deux se complètent.",
        "Un seuil d'alerte se compare à la dernière mesure ; une couleur le signale d'un coup "
        "d'œil.",
        "La moyenne et l'écart type résument la fenêtre glissante : ils changent avec elle.",
        "Un graphique qui suit le temps peut garder des axes fixes, le temps compté depuis "
        "l'instant présent : la courbe glisse, et les graduations ne se redessinent pas à chaque "
        "mesure.",
        "Une étiquette dont le texte change souvent prend une taille fixe, mesurée sur son texte "
        "le plus long : Qt n'a plus à revoir la mise en page de la fenêtre à chaque texte.",
        "Deux minuteurs font tout avancer : celui des mesures met à jour la carte, la courbe et "
        "l'alerte à chaque mesure ; celui de la lecture, plus lent, laisse le temps de lire.",
        "Un minuteur ordinaire peut appeler son slot en retard ; un minuteur précis tient son "
        "intervalle.",
    ]
    KeyApis = [
        "GraphicsLayoutWidget.addPlot", "ImageItem.setImage", "ColorBarItem", "ScatterPlotItem.setBrush",
        "InfiniteLine", "InfiniteLine.sigPositionChanged", "numpy.mean", "numpy.std",
        "QWidget.fontMetrics", "QFontMetrics.horizontalAdvance", "QFontMetrics.lineSpacing",
        "QWidget.setFixedSize", "QTimer", "QTimer.setTimerType",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.time = 0.0
        self.image: pg.ImageItem | None = None
        self.rng: np.random.Generator | None = None
        self.sensorPoint: pg.ScatterPlotItem | None = None
        self.times: np.ndarray | None = None
        self.temperatures: np.ndarray | None = None
        self.curve: pg.PlotDataItem | None = None
        self.threshold = 0.0
        self.thresholdLine: pg.InfiniteLine | None = None

        self.createLayout()
        self.readout = QReadoutLabel()
        self.createTimers()
        pauseWhileHidden(self, self.timer)
        pauseWhileHidden(self, self.readoutTimer)
        self.controls = QControlPanel()
        self.pauseButton = self.controls.addButton("Pause")

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.layoutWidget, 1)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)

    def _resetState(self) -> None:
        """Arrête les minuteurs, vide les graphiques et la lecture, et remet les contrôles à zéro.

        La lecture retrouve aussi une taille libre, et le minuteur des mesures
        son type ordinaire, comme avant les étapes qui les changent.
        """
        self.timer.stop()
        self.timer.setTimerType(Qt.TimerType.CoarseTimer)
        self.readoutTimer.stop()
        self.controls.resetControls()
        self.pauseButton.setText("Pause")
        self.readout.clear()
        self.readout.setMinimumSize(0, 0)
        self.readout.setMaximumSize(16_777_215, 16_777_215)  # QWIDGETSIZE_MAX, absent de PySide6
        removeLayoutItems(self.layoutWidget, keep=(self.mapPlot, self.sensorPlot))
        resetPlotItem(self.mapPlot)
        resetPlotItem(self.sensorPlot)
        self.time = 0.0
        self.image = None
        self.rng = None
        self.sensorPoint = None
        self.times = None
        self.temperatures = None
        self.curve = None
        self.threshold = 0.0
        self.thresholdLine = None

    # -- Étapes ------------------------------------------------------------------------------------

    def createLayout(self) -> None:
        """Crée la grille : la carte en haut à gauche, l'historique du capteur en bas.

        L'historique s'étend sur deux colonnes.
        """
        self.layoutWidget = pg.GraphicsLayoutWidget()
        self.mapPlot = self.layoutWidget.addPlot(row=0, col=0)
        self.sensorPlot = self.layoutWidget.addPlot(row=1, col=0, colspan=2)

    def setUpPlots(self) -> None:
        """Titres et axes des deux graphiques.

        Échelle égale pour la carte. Pour le capteur, deux axes fixes, sans
        grille : le temps relatif va de -10 s à l'instant présent, 0.
        """
        self.mapPlot.setTitle("Température de la plaque")
        self.mapPlot.setLabel("bottom", "x", units="cm")
        self.mapPlot.setLabel("left", "y", units="cm")
        self.mapPlot.setAspectLocked(True)
        self.sensorPlot.setTitle("Capteur : les 10 dernières secondes")
        self.sensorPlot.setLabel("bottom", "Temps relatif à l'instant présent", units="s")
        self.sensorPlot.setLabel("left", "Température", units="°C")
        self.sensorPlot.setXRange(-10, 0)
        self.sensorPlot.setYRange(25, 60, padding=0)

    def showMap(self) -> None:
        """L'instant présent, t = 10 s.

        Ensuite, la température de la plaque à cet instant, en image.
        """
        self.time = 10.0
        self.image = pg.ImageItem(temperatureGrid(self.time))
        step = 0.5
        self.image.setRect(QRectF(-step / 2, -step / 2, 40 + step, 30 + step))
        self.mapPlot.addItem(self.image)

    def addColorBar(self) -> None:
        """La palette « plasma », de 20 à 80 °C, et sa barre de couleurs.

        La barre va dans la deuxième colonne.
        """
        colorMap = pg.colormap.get("plasma")
        self.image.setColorMap(colorMap)
        self.image.setLevels((20, 80))
        colorBar = pg.ColorBarItem(
            values=(20, 80), colorMap=colorMap, label="Température (°C)"
        )
        colorBar.setImageItem(self.image)
        self.layoutWidget.addItem(colorBar, row=0, col=1)

    def addSensor(self) -> None:
        """Le capteur en (22, 12) : un point vert sur la carte et son nom.

        Ensuite, le générateur de son bruit.
        """
        self.sensorPoint = pg.ScatterPlotItem(
            [22], [12], size=14, brush=pg.mkBrush("g"), pen=pg.mkPen("w")
        )
        self.mapPlot.addItem(self.sensorPoint)
        label = pg.TextItem("capteur", color="w", anchor=(0.5, 1.4))
        label.setPos(22, 12)
        self.mapPlot.addItem(label)
        self.rng = np.random.default_rng(3)

    def readSensor(self, t: float | np.ndarray) -> float | np.ndarray:
        """La température lue par le capteur à l'instant t.

        C'est celle de la plaque en (22, 12), plus un bruit.

        `t` est un instant en secondes, ou un tableau d'instants de forme
        (n,) ; le résultat est un réel, ou un tableau de réels de même forme.
        """
        return plateTemperature(22, 12, t) + self.rng.normal(0, 0.3, np.shape(t))

    def createHistory(self) -> None:
        """Le tampon : 200 mesures, une tous les 0,05 s, jusqu'à l'instant présent.

        Ensuite, leur courbe, en temps relatif à l'instant présent.
        """
        self.times = (np.arange(200) + 1) / 20
        self.temperatures = self.readSensor(self.times)
        self.curve = self.sensorPlot.plot(
            self.times - self.time, self.temperatures, pen=pg.mkPen("y", width=2)
        )

    def addThreshold(self) -> None:
        """Le seuil, 45 °C ; sa ligne, horizontale et déplaçable.

        Ensuite, la couleur du capteur selon le seuil.
        """
        self.threshold = 45.0
        self.thresholdLine = pg.InfiniteLine(
            pos=self.threshold, angle=0, movable=True,
            pen=pg.mkPen("r", width=2, style=Qt.PenStyle.DashLine),
            label="Seuil : {value:.0f} °C",
        )
        self.sensorPlot.addItem(self.thresholdLine)
        self.updateAlarm()

    def updateAlarm(self) -> None:
        """Le point du capteur devient rouge si la dernière mesure dépasse le seuil.

        Sinon, il devient vert.
        """
        if self.temperatures[-1] > self.threshold:
            self.sensorPoint.setBrush(pg.mkBrush("r"))
        else:
            self.sensorPoint.setBrush(pg.mkBrush("g"))

    @Slot()
    def showStatistics(self) -> None:
        """Écrit dans la lecture la dernière mesure, la moyenne et l'écart type.

        Sur deux lignes ; la moyenne et l'écart type portent sur les 10
        dernières secondes.
        """
        mean = np.mean(self.temperatures)
        sigma = np.std(self.temperatures, ddof=1)
        text = (f"t = {self.time:.1f} s ; mesure : {self.temperatures[-1]:.1f} °C\n"
                f"sur 10 s : moyenne {mean:.1f} °C, écart type {sigma:.1f} °C")
        self.readout.setText(text.replace(".", ","))

    def fixReadoutSize(self) -> None:
        """Fixe la taille de la lecture, dans les deux sens.

        C'est celle de son texte le plus long. La deuxième ligne est la plus
        longue : des 9 y remplacent les chiffres.
        """
        metrics = self.readout.fontMetrics()
        longestLine = "sur 10 s : moyenne 99,9 °C, écart type 99,9 °C"
        width = metrics.horizontalAdvance(longestLine)
        height = 2 * metrics.lineSpacing()
        self.readout.setFixedSize(width, height)

    def pushSample(self, t: float) -> None:
        """Décale le tampon d'une case.

        Écrit ensuite dans la dernière la mesure de l'instant t, puis retrace
        la courbe en temps relatif à t.
        """
        self.times[:-1] = self.times[1:]
        self.temperatures[:-1] = self.temperatures[1:]
        self.times[-1] = t
        self.temperatures[-1] = self.readSensor(t)
        self.curve.setData(self.times - t, self.temperatures)

    def createTimers(self) -> None:
        """Crée les deux minuteurs : celui des mesures, et celui de la lecture.

        Relie le signal timeout de chacun à son slot.
        """
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advanceTime)
        self.readoutTimer = QTimer(self)
        self.readoutTimer.timeout.connect(self.showStatistics)

    @Slot()
    def advanceTime(self) -> None:
        """Avance de 0,05 s.

        Ajoute une mesure, puis met à jour la carte et l'alerte.
        """
        self.time += 0.05
        self.pushSample(self.time)
        self.image.setImage(temperatureGrid(self.time), levels=(20, 80))
        self.updateAlarm()

    def startDashboard(self) -> None:
        """Démarre les minuteurs : mesures toutes les 50 ms, lecture toutes les 200 ms."""
        self.timer.start(50)
        self.readoutTimer.start(200)

    def makeTimerPrecise(self) -> None:
        """Rend précis le minuteur des mesures, puis le relance.

        Le type d'un minuteur compte à son démarrage : `start(50)` le relance
        avec son nouveau type.
        """
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.start(50)

    def connectPauseButton(self) -> None:
        """Relie le bouton au slot qui met en pause ou relance."""
        self.pauseButton.clicked.connect(self.togglePause)

    @Slot()
    def togglePause(self) -> None:
        """Arrête ou relance les deux minuteurs, et change le texte du bouton.

        À la pause, la lecture écrit d'abord l'instant figé.
        """
        if self.timer.isActive():
            self.timer.stop()
            self.readoutTimer.stop()
            self.showStatistics()
            self.pauseButton.setText("Reprendre")
        else:
            self.timer.start(50)
            self.readoutTimer.start(200)
            self.pauseButton.setText("Pause")

    def connectThresholdLine(self) -> None:
        """Relie le déplacement de la ligne du seuil au slot qui change le seuil."""
        self.thresholdLine.sigPositionChanged.connect(self.setThreshold)

    @Slot()
    def setThreshold(self) -> None:
        """Le seuil prend la position de la ligne, et l'alerte est revue aussitôt."""
        self.threshold = self.thresholdLine.value()
        self.updateAlarm()

    def _exploreThreshold(self) -> None:
        """Connecte la ligne du seuil."""
        self.connectThresholdLine()

    def _explorePause(self) -> None:
        """Connecte le bouton, puis le révèle."""
        self.connectPauseButton()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        return [
            QStepWalkthrough.Step(
                title="La grille du tableau de bord",
                explanation=(
                    "Cette notion réunit les gestes du guide dans un seul tableau de bord. Chaque "
                    "étape dit d'où vient chacun ; une petite variante, comme <code>colspan</code> "
                    "plus bas, s'explique sur place. Deux réglages sont vraiment nouveaux, de Qt "
                    "plutôt que de PyQtGraph : la taille fixe d'une étiquette dont le texte change "
                    "souvent, et un minuteur précis. La notion repart de zéro : pas d'étape de "
                    "récapitulatif."
                    "<br><br>Une plaque de 40 cm × 30 cm est chauffée par deux éléments. Celui de "
                    "gauche chauffe sans varier ; celui de droite suit un cycle de 8 s. Un "
                    "capteur, posé entre les deux, mesure la température. Le tableau de bord "
                    "répond à deux questions : où la plaque est-elle chaude, et que mesure le "
                    "capteur ?"
                    "<br><br>Une grille de graphiques (notion 1.5) : "
                    "<code>addPlot(row=0, col=0)</code> crée la carte en haut à gauche. "
                    "<code>colspan=2</code> étend le graphique du capteur, en bas, sur deux "
                    "colonnes, comme <code>rowspan</code> l'étendait sur deux rangées. En haut, "
                    "la cellule de droite reste libre : elle recevra la barre de couleurs. La "
                    "page appelle <code>createLayout()</code> une seule fois, dans son "
                    "constructeur, à sa création : la grille existe déjà. À cette étape "
                    "s'exécute <code>setUpPlots()</code>, qui donne aux graphiques leurs titres "
                    "et le nom de leurs axes, avec leur unité (<code>setTitle()</code>, "
                    "<code>setLabel(…, units=…)</code>, notion 1.1). L'échelle égale garde ses "
                    "proportions à la plaque (notion 1.7)."
                    "<br><br>Le graphique du capteur a deux axes fixes, comme l'axe vertical de la "
                    "notion 1.9 : ses graduations ne bougeront pas quand les mesures arriveront, "
                    "et ne seront pas redessinées à chaque mesure. À la verticale, "
                    "<code>setYRange(25, 60, padding=0)</code> va de 25 à 60 °C, sans marge. À "
                    "l'horizontale, <code>setXRange()</code> (notion 1.2) va de −10 à 0 s : le "
                    "temps s'y compte depuis l'instant présent, placé à 0. Une mesure prise 4 s "
                    "plus tôt est à −4 s. Cet axe n'a pas <code>padding=0</code> : la petite "
                    "marge de PyQtGraph (notion 1.2) laisse la place aux nombres −10 et 0, aux "
                    "deux bouts."
                    "<br><br>Ce temps relatif est la condition d'un axe fixe. Avec le vrai temps, "
                    "l'axe devrait suivre la fenêtre : ses nombres changeraient à chaque mesure. "
                    "Compté depuis l'instant présent, il reste de −10 à 0 ; c'est la courbe qui "
                    "glisse. L'étape « Dix secondes d'historique » y placera les mesures."
                    "<br><br>Le graphique du capteur n'a pas non plus de grille, comme en notion "
                    "1.9 : redessinée chaque fois que la courbe change, c'est elle qui coûtait le "
                    "plus cher, de tout le graphique. Mesuré ici, avec la "
                    "grille, chaque mesure demanderait deux à trois fois plus de travail."
                ),
                run=self.setUpPlots,
                codeSource=(self.createLayout, self.setUpPlots),
                references=[
                    ("GraphicsLayout.addPlot", pyqtgraph_doc_url("api_reference/graphicsItems/graphicslayout",
                                                                 "GraphicsLayout.addPlot")),
                    ("ViewBox.setXRange", pyqtgraph_doc_url("api_reference/graphicsItems/viewbox",
                                                            "ViewBox.setXRange")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La plaque, en image",
                explanation=(
                    "<code>plateTemperature(x, y, t)</code> rend la température en un point, à un "
                    "instant : 20 °C, plus une bosse en cloche par élément chauffant. "
                    "<code>np.exp(-d² / 98)</code> vaut 1 au centre de l'élément et diminue avec "
                    "la distance d ; 98, en cm², règle la largeur de la bosse. À d = √98, "
                    "environ 10 cm, la bosse est tombée à 37 % de sa hauteur ; à 20 cm, à 2 %. "
                    "L'élément de droite chauffe plus ou moins selon "
                    "<code>np.sin()</code>, sur un cycle de 8 s."
                    "<br><br><code>temperatureGrid(t)</code> la calcule d'un coup sur une grille de points "
                    "de 81 × 61 points, un tous les 0,5 cm, avec <code>np.meshgrid</code>, comme "
                    "le potentiel de la notion 2.4. <code>showMap()</code> fixe l'instant "
                    "présent du tableau de bord, t = 10 s, et montre la plaque à cet instant : "
                    "une <code>ImageItem</code> placée par <code>setRect()</code>, une case par "
                    "pixel (notion 2.4)."
                    "<br><br>À gauche, deux taches claires : les deux éléments. Sans palette, "
                    "l'image est en niveaux de gris."
                ),
                run=self.showMap,
                codeSource=(plateTemperature, temperatureGrid, self.showMap),
                references=[
                    ("numpy.exp", numpy_doc_url("exp")),
                    ("ImageItem", pyqtgraph_doc_url(_ImageItemPage, "ImageItem")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La palette et la barre de couleurs",
                explanation=(
                    "La palette « plasma » (notion 2.5) va du violet sombre au jaune : plus c'est "
                    "clair, plus c'est chaud. <code>setLevels((20, 80))</code> fixe ses bouts à "
                    "20 et 80 °C : une couleur garde le même sens à tout instant. La barre de "
                    "couleurs (notion 2.4) prend la deuxième colonne du haut, que "
                    "<code>colspan</code> avait laissée libre en bas."
                    "<br><br>À gauche, à cet instant, l'élément de droite est au sommet de son cycle : "
                    "sa tache est la plus claire, près de 76 °C en son centre."
                ),
                run=self.addColorBar,
                references=[
                    ("ImageItem.setLevels", pyqtgraph_doc_url(_ImageItemPage, "ImageItem.setLevels")),
                    ("ColorBarItem", pyqtgraph_doc_url("api_reference/graphicsItems/colorbaritem", "ColorBarItem")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le capteur, sur la carte",
                explanation=(
                    "Le capteur est en (22, 12), entre les deux éléments. Sur la carte, un nuage "
                    "d'un seul point (<code>ScatterPlotItem</code>, notion 1.2), vert, et son nom "
                    "(<code>TextItem</code>, notion 2.4)."
                    "<br><br>Il est simulé comme le pendule de la notion 1.4 : "
                    "<code>readSensor(t)</code> rend la température de la plaque en (22, 12), "
                    "plus un bruit d'environ ±0,3 °C, tiré par un générateur à graine fixe. Pour "
                    "un tableau d'instants, elle rend une mesure par instant."
                ),
                run=self.addSensor,
                codeSource=(self.addSensor, self.readSensor),
                references=[
                    ("ScatterPlotItem", pyqtgraph_doc_url("api_reference/graphicsItems/scatterplotitem",
                                                          "ScatterPlotItem")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Dix secondes d'historique",
                explanation=(
                    "Le tampon de la notion 1.4 : 200 cases, une mesure tous les 0,05 s, soit "
                    "10 s. Ici, il se remplit d'un seul coup. "
                    "<code>(np.arange(200) + 1) / 20</code> rend les instants 0,05 ; 0,1 ; … ; "
                    "10 s, et <code>readSensor()</code> les mesure tous d'un appel. La dernière "
                    "mesure est celle de l'instant présent."
                    "<br><br>La courbe ne trace pas ces instants tels quels, mais leur temps "
                    "relatif à l'instant présent : <code>self.times - self.time</code> retire "
                    "10 s à chacun, d'un coup, pour tout le tableau. Les mesures vont donc de "
                    "−9,95 à 0 s, sur l'axe fixe de l'étape « La grille du tableau de bord » : "
                    "sur l'axe, l'instant présent t est à 0. <code>plot()</code> rend la courbe "
                    "(notion 1.2), gardée dans <code>self.curve</code> ; "
                    "<code>setData()</code> (notion 1.3) la retracera à chaque mesure."
                    "<br><br>Le tampon, lui, garde les vrais instants. L'instant présent avance : "
                    "le temps relatif d'une mesure change à chaque mesure, son vrai instant "
                    "jamais. Seule la courbe reçoit le temps relatif."
                    "<br><br>À gauche, la courbe du capteur monte et descend avec le cycle de "
                    "l'élément de droite : la carte montre la plaque entière à un instant, la "
                    "courbe un seul point au fil du temps."
                ),
                run=self.createHistory,
                references=[("numpy.arange", numpy_doc_url("arange"))],
            ),
            QStepWalkthrough.Step(
                title="Le seuil d'alerte",
                explanation=(
                    "<code>self.threshold</code> fixe le seuil d'alerte à 45 °C. Une ligne "
                    "horizontale le montre : une "
                    "<code>InfiniteLine</code> (notion 1.3), avec <code>angle=0</code> au lieu de "
                    "90. Son étiquette affiche sa position. <code>movable=True</code> la rend "
                    "déjà déplaçable, mais rien ne réagit encore : l'étape « À vous » s'en "
                    "chargera."
                    "<br><br><code>updateAlarm()</code> compare la dernière mesure, "
                    "<code>self.temperatures[-1]</code>, au seuil, et colore le point du capteur "
                    "par <code>setBrush()</code> (notion 1.2) : rouge au-dessus, vert sinon. Une "
                    "couleur se lit d'un coup d'œil, sans lire de nombre."
                    "<br><br>À gauche, à t = 10 s, la mesure dépasse le seuil : le point devient "
                    "rouge."
                ),
                run=self.addThreshold,
                codeSource=(self.addThreshold, self.updateAlarm),
                references=[
                    ("InfiniteLine", pyqtgraph_doc_url("api_reference/graphicsItems/infiniteline", "InfiniteLine")),
                    ("ScatterPlotItem.setBrush", pyqtgraph_doc_url("api_reference/graphicsItems/scatterplotitem",
                                                                   "ScatterPlotItem.setBrush")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La moyenne et l'écart type de la fenêtre",
                explanation=(
                    "La lecture sous la grille de graphiques (présentée en notion 1.5) résume la fenêtre : la "
                    "dernière mesure, puis la moyenne et l'écart type des 200 mesures du tampon "
                    "(notion 1.6). Le texte s'écrit en deux f-strings, l'une sous l'autre, entre "
                    "parenthèses : Python colle deux chaînes voisines en une seule. Le "
                    "<code>\\n</code> qui finit la première passe à la ligne (notion 1.3) : la "
                    "lecture tient sur deux lignes. "
                    "<code>np.mean()</code> rend la moyenne, et "
                    "<code>np.std(…, ddof=1)</code> l'écart type. Le tampon couvre un cycle "
                    "complet et un quart : l'écart type mesure ici surtout le cycle de l'élément, "
                    "bien plus que le bruit du capteur."
                    "<br><br>Les nombres prennent la virgule décimale par "
                    "<code>replace(\".\", \",\")</code>, comme en notion 1.3. La méthode "
                    "<code>showStatistics()</code> porte <code>@Slot()</code> : à l'étape « Tout "
                    "s'anime : deux minuteurs », le minuteur de la lecture l'appellera."
                ),
                run=self.showStatistics,
                references=[
                    ("numpy.mean", numpy_doc_url("mean")),
                    ("numpy.std", numpy_doc_url("std")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une lecture de taille fixe",
                explanation=(
                    "Une fois le tableau de bord animé, la lecture changera de texte plusieurs fois "
                    "par seconde. Or, chaque fois que le texte d'une étiquette change, Qt revoit la "
                    "<b>mise en page</b> de la fenêtre : il recalcule la taille et la place de "
                    "chaque widget, au cas où l'étiquette aurait grandi ou rétréci. Si sa taille "
                    "a changé, ses voisins bougent et se redessinent aussi. Répété plusieurs fois "
                    "par seconde, ce travail occupe l'application, le plus souvent pour rien."
                    "<br><br>Une étiquette de <b>taille fixe</b> coupe court : sa taille ne peut "
                    "plus changer, Qt ne revoit plus la mise en page, et seule la zone de "
                    "l'étiquette se redessine. Il faut fixer les deux sens, même la hauteur d'un "
                    "texte qui a toujours deux lignes : Qt ne saute la mise en page que si la "
                    "taille minimale égale la taille maximale en largeur et en hauteur. Sinon, "
                    "chaque nouveau texte la lui fait revoir. Le gain est du travail en moins "
                    "pour l'application, pas une différence visible."
                    "<br><br>La lecture (notion 1.5) est une étiquette de Qt, une "
                    "<code>QLabel</code> : elle a donc les méthodes de tout widget. Elle est "
                    "réglée pour ce guide : sa police est à chasse fixe, où tous les caractères "
                    "ont la même largeur. Le code s'en sert ainsi :"
                    "<ul>"
                    "<li>la méthode <code>fontMetrics()</code> d'un widget rend un "
                    "<code>QFontMetrics</code> : les mesures d'un texte dans la police du "
                    "widget ;</li>"
                    "<li>la méthode <code>horizontalAdvance(texte)</code> de "
                    "<code>QFontMetrics</code> rend la largeur du texte, en pixels, et "
                    "<code>lineSpacing()</code> la hauteur d'une ligne, en pixels, espace entre "
                    "deux lignes compris ;</li>"
                    "<li>la méthode <code>setFixedSize(largeur, hauteur)</code> d'un widget fixe "
                    "sa taille, en pixels : sa taille minimale et sa taille maximale prennent "
                    "ces deux valeurs, et le layout ne peut plus la changer.</li>"
                    "</ul>"
                    "La taille vient d'un <b>gabarit</b> : le texte le plus long que la lecture "
                    "écrira, mesuré dans sa police. Chaque nombre y prend son plus grand nombre "
                    "de chiffres, avec des 9. La deuxième ligne est la plus longue : même quand t "
                    "dépasse 1000 s, la première garde plus de dix caractères de moins. La "
                    "deuxième donne donc la largeur, et deux lignes donnent la hauteur. Mesurer "
                    "le gabarit, plutôt qu'écrire un nombre de pixels, garde la bonne taille "
                    "quand la police change d'un écran à l'autre. La lecture n'a ni marge ni "
                    "cadre : sa taille est exactement celle de son texte. Sa police est posée dès "
                    "sa création, avec la page : la mesure se fait donc dans la bonne police."
                    "<br><br>La méthode <code>fixReadoutSize()</code> s'exécute une seule fois, à "
                    "cette étape, avant que le tableau de bord ne s'anime. À gauche, la lecture "
                    "garde son allure : seule sa taille est maintenant fixée."
                ),
                run=self.fixReadoutSize,
                references=[
                    ("QWidget.fontMetrics", qt_doc_url("QtWidgets", "QWidget", "fontMetrics")),
                    ("QFontMetrics.horizontalAdvance",
                     qt_doc_url("QtGui", "QFontMetrics", "horizontalAdvance")),
                    ("QFontMetrics.lineSpacing", qt_doc_url("QtGui", "QFontMetrics", "lineSpacing")),
                    ("QWidget.setFixedSize", qt_doc_url("QtWidgets", "QWidget", "setFixedSize")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Tout s'anime : deux minuteurs",
                explanation=(
                    "Deux minuteurs (<code>QTimer</code>), comme en notion 1.9. "
                    "<code>QTimer(self)</code> fait de chacun un enfant de la page (notion 1.4) : "
                    "elle le garde, et le détruit avec elle."
                    "<ul>"
                    "<li><code>timer</code>, celui des mesures, appelle <code>advanceTime()</code> "
                    "toutes les 50 ms. Ce slot avance l'instant présent de 0,05 s. Il ajoute une "
                    "mesure par <code>pushSample(t)</code>, la fenêtre glissante de la notion 1.4, "
                    "qui reçoit ici l'instant en paramètre au lieu de le compter elle-même. Elle "
                    "retrace la courbe en temps relatif à cet instant, <code>self.times - t</code> : "
                    "la courbe glisse vers la gauche, et l'axe ne bouge pas. Puis le slot "
                    "montre la carte de cet instant par <code>setImage()</code> (notion 2.5), "
                    "qui garde les bouts de la palette avec <code>levels</code> : sans lui, "
                    "<code>setImage()</code> recalculerait les bouts sur chaque image. Enfin, il "
                    "revoit l'alerte ;</li>"
                    "<li><code>readoutTimer</code>, celui de la lecture, appelle "
                    "<code>showStatistics()</code> toutes les 200 ms, cinq fois par seconde.</li>"
                    "</ul>"
                    "Pourquoi la lecture a son minuteur, plus lent : un nombre qui change près de "
                    "vingt fois par seconde ne se lit pas. Cinq fois par seconde, l'œil suit encore la "
                    "mesure, et la lecture se redessine quatre fois moins souvent. Sa taille fixe, "
                    "à l'étape précédente, évite déjà la mise en page à chaque texte : le minuteur "
                    "rend le texte lisible et réduit encore le travail."
                    "<br><br>Les graphiques, eux, suivent chaque mesure. La notion 1.9 retraçait "
                    "sa courbe à son rythme, environ 15 fois par seconde, parce que ses mesures "
                    "arrivaient 50 fois par seconde et que sa série croissait sans fin. Ici, les "
                    "mesures sont demandées 20 fois par seconde, à peine plus que ces 15, et le "
                    "tampon garde 200 mesures : un minuteur de plus pour les graphiques ne "
                    "gagnerait presque rien."
                    "<br><br>La méthode <code>createTimers()</code> est affichée pour être lue : la "
                    "page l'appelle une seule fois, à sa création. À cette étape s'exécute "
                    "<code>startDashboard()</code> : <code>start(50)</code> demande une mesure "
                    "toutes les 50 ms, et <code>start(200)</code> une lecture toutes les 200 ms."
                    "<br><br>À gauche, tout bouge ensemble : la tache de droite pâlit puis "
                    "s'éclaire, la courbe glisse, et le point du capteur rougit quand la mesure "
                    "dépasse 45 °C. La carte, la courbe et le point montrent toujours le même "
                    "instant ; la lecture le rattrape cinq fois par seconde."
                    "<br><br>Quand on quitte la page de cette notion, le guide arrête les "
                    "minuteurs en marche, et relance au retour ceux qu'il a arrêtés."
                ),
                run=self.startDashboard,
                codeSource=(self.createTimers, self.advanceTime, self.pushSample, self.startDashboard),
                references=[
                    ("QTimer", qt_doc_url("QtCore", "QTimer")),
                    ("ImageItem.setImage", pyqtgraph_doc_url(_ImageItemPage, "ImageItem.setImage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Un minuteur à l'heure",
                explanation=(
                    "La lecture écrit l'instant présent, t = … s. À l'étape précédente, le "
                    "minuteur des mesures était ordinaire. Y noter t au départ d'un chronomètre, "
                    "puis 30 s plus tard : sous Windows, t n'avance que d'environ 24 s. Le "
                    "tableau de bord prend du retard sur l'horloge. Sur un autre système, le "
                    "retard peut être moindre."
                    "<br><br>La cause : un minuteur ordinaire peut appeler son slot en retard. "
                    "Sous Windows, ses 50 ms deviennent environ 62 ms, soit environ 16 appels "
                    "par seconde au lieu de 20. Or chaque appel n'avance le temps que de "
                    "0,05 s : le tableau de bord ne vit qu'environ 0,8 s par seconde réelle. Les "
                    "mesures restent espacées de 0,05 s : la courbe et les statistiques restent "
                    "justes, elles arrivent seulement moins vite."
                    "<br><br><code>setTimerType()</code>, une méthode de <code>QTimer</code>, "
                    "reçoit le type du minuteur, une valeur de l'énumération "
                    "<code>Qt.TimerType</code>, et ne rend rien :"
                    "<ul>"
                    "<li><code>Qt.TimerType.CoarseTimer</code>, le type par défaut : un minuteur "
                    "approximatif, qui peut décaler ses appels pour ménager le processeur ;</li>"
                    "<li><code>Qt.TimerType.PreciseTimer</code> : un minuteur précis, qui tient "
                    "son intervalle à la milliseconde près.</li>"
                    "</ul>"
                    "Le type compte au démarrage du minuteur : changé en marche, il n'agit "
                    "qu'au prochain <code>start()</code>. À cette étape s'exécute "
                    "<code>makeTimerPrecise()</code> : elle relance donc le minuteur des mesures "
                    "par <code>start(50)</code>. Sur un minuteur en marche, <code>start()</code> "
                    "l'arrête puis le relance : il n'y a toujours qu'un minuteur. Il garde "
                    "ensuite son "
                    "type, même quand la pause l'arrête puis le relance. La lecture garde un "
                    "minuteur ordinaire : à 200 ms, un retard de quelques millisecondes ne s'y "
                    "voit pas."
                    "<br><br>À gauche, rien ne change d'allure. Mais refaire la mesure au "
                    "chronomètre : t le suit maintenant, avec 20 mesures par seconde et 1 s de "
                    "tableau de bord par seconde réelle."
                ),
                run=self.makeTimerPrecise,
                references=[
                    ("QTimer.setTimerType", qt_doc_url("QtCore", "QTimer", "setTimerType")),
                    ("Qt.TimerType", qt_doc_url("QtCore", "Qt", "TimerType")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : déplacer le seuil",
                explanation=(
                    "<code>connectThresholdLine()</code> relie le signal "
                    "<code>sigPositionChanged</code> de la ligne du seuil (notion 1.3) au slot "
                    "<code>setThreshold()</code>. Celui-ci lit la position de la ligne par "
                    "<code>value()</code>, en fait le nouveau seuil, et revoit aussitôt "
                    "l'alerte."
                    "<br><br>Faire glisser la ligne rouge à la souris, vers 35 °C : le point du "
                    "capteur rougit presque tout le temps. Vers 55 °C, il ne rougit plus jamais. "
                    "Chercher le seuil qui ne déclenche l'alerte qu'au sommet du cycle."
                ),
                run=self._exploreThreshold,
                codeSource=(self.connectThresholdLine, self.setThreshold),
                references=[("InfiniteLine.sigPositionChanged",
                             pyqtgraph_doc_url("api_reference/graphicsItems/infiniteline",
                                               "InfiniteLine"))],
            ),
            QStepWalkthrough.Step(
                title="À vous : pause et reprise",
                explanation=(
                    "Un bouton paraît sous la lecture : <code>pauseButton</code>, « Pause », comme "
                    "en notion 1.4. La méthode <code>connectPauseButton()</code> relie son signal "
                    "<code>clicked</code> au slot <code>togglePause()</code>. Celui-ci arrête ou "
                    "relance les deux minuteurs, celui des mesures et celui de la lecture, et "
                    "change le texte du bouton. À la pause, il appelle d'abord une dernière fois "
                    "<code>showStatistics()</code> : la lecture écrit l'instant où tout s'arrête."
                    "<br><br>Mettre en pause quand le point est rouge : la carte, la courbe et la "
                    "lecture restent figées au même instant. Comparer la couleur de la carte "
                    "sous le capteur avec la dernière mesure de la courbe, puis reprendre. Une "
                    "pause dure aussi quand on quitte la page et qu'on y revient."
                ),
                run=self._explorePause,
                codeSource=(self.connectPauseButton, self.togglePause),
                references=[("QTimer", qt_doc_url("QtCore", "QTimer"))],
            ),
        ]
