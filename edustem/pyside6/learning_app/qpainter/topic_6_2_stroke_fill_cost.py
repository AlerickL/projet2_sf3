"""Notion 6.2 : ce que coûtent le stylo et le pinceau.

Contexte : avec la mesure de la notion 6.1, on compare les choix du stylo et
du pinceau. Le plus fort écart vient d'un geste anodin : un trait épais
tracé d'un seul tenant en zigzag serré, comme le tracé d'un signal
comprimé dans un graphique.

Étapes couvertes : le récapitulatif (surface prémultipliée, 500 segments,
la mesure de 6.1), le prix de l'anticrénelage, l'épaisseur qui compte peu,
un zigzag d'un seul trait contre les mêmes segments, l'amplitude du
zigzag, une courbe sans sommets aigus, le stylo cosmétique, un dégradé
linéaire, radial et conique, un texte préparé (`QStaticText`), puis le
tracé et le pinceau réglés à la main.

Chaque étape est une méthode de `QTopicStrokeFillCostTab`. Les fonctions
du module qui calculent des points ou créent un pinceau sont du code du
sujet, montrées à leur première étape. `medianDuration` et `durationText`
viennent de la notion 6.1.
"""

from __future__ import annotations

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt, Slot
from PySide6.QtGui import (
    QBrush, QColor, QConicalGradient, QFont, QImage, QLinearGradient, QPainter, QPen, QRadialGradient,
    QStaticText,
)
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..common.doc_urls import qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_drawing_canvas import QDrawingCanvas
from .topic_2_3_colors import realText
from .topic_6_1_measure import durationText, medianDuration


def zigzagPoints(amplitude: float) -> list[QPointF]:
    """Les 20 sommets d'un zigzag autour de y = 180, d'amplitude donnée en pixels."""
    points = []
    for index in range(20):
        y = 180 - amplitude if index % 2 == 0 else 180 + amplitude
        points.append(QPointF(20 + index * 440 / 19, y))
    return points


def wavePoints() -> list[QPointF]:
    """Les 480 points d'une sinusoïde d'amplitude 150, un par colonne de pixels."""
    return [QPointF(x, 180 + 150 * math.sin(x / 15)) for x in range(480)]


def linearGradientBrush() -> QBrush:
    """Un pinceau de dégradé linéaire, de l'or au rouge tomate, en diagonale."""
    gradient = QLinearGradient(QPointF(0, 0), QPointF(480, 360))
    gradient.setColorAt(0, QColor("gold"))
    gradient.setColorAt(1, QColor("tomato"))
    return QBrush(gradient)


def radialGradientBrush() -> QBrush:
    """Un pinceau de dégradé radial, centré, de rayon 200."""
    gradient = QRadialGradient(QPointF(240, 180), 200)
    gradient.setColorAt(0, QColor("gold"))
    gradient.setColorAt(1, QColor("tomato"))
    return QBrush(gradient)


def conicalGradientBrush() -> QBrush:
    """Un pinceau de dégradé conique, centré, qui part de l'angle 0."""
    gradient = QConicalGradient(QPointF(240, 180), 0)
    gradient.setColorAt(0, QColor("gold"))
    gradient.setColorAt(1, QColor("tomato"))
    return QBrush(gradient)


class QTopicStrokeFillCostTab(QWidget):
    """Onglet de la notion 6.2 : le coût de l'anticrénelage, du tracé, des dégradés et du texte.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        canvas: Le canevas qui affiche l'image (outil présenté en 1.1).
        readout: La lecture sous le canevas (outil présenté en 1.3).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        oneLineCheck, widthCombo, amplitudeSlider, brushCombo: Le tracé
            du zigzag (d'un seul trait ou en segments), l'épaisseur du
            stylo, l'amplitude et le pinceau des cartes.
        image: La surface de la notion, ou None avant le récapitulatif.
        segments: Les 500 segments du récapitulatif, ou None avant lui.
        labelTexts, labelPositions, staticLabels: Les 240 étiquettes, leurs
            positions et leurs `QStaticText`, ou None avant l'étape du texte
            préparé.
    """

    TabTitle = "Le stylo et le pinceau"
    TabToolTip = "Ce que coûtent l'anticrénelage, un trait épais d'un seul tenant, les dégradés et le texte"
    RecommendedPanelWidth = 640
    Objective = (
        "Reconnaître les traits et les remplissages qui coûtent cher, et les remplacer par un geste "
        "équivalent qui coûte moins."
    )
    KeyConcepts = [
        "L'anticrénelage coûte plusieurs fois le trait crénelé ; l'épaisseur d'un trait épais "
        "compte peu.",
        "Un trait épais tracé d'un seul tenant devient une seule forme à remplir : en zigzag serré, "
        "cette forme coûte des dizaines de fois plus que les mêmes segments un à un.",
        "Le stylo cosmétique trace un trait d'un pixel par un chemin rapide, même d'un seul tenant.",
        "Un dégradé coûte plus qu'une couleur unie ; le conique, bien plus que les autres.",
        "Un texte préparé une fois (QStaticText) se redessine plus vite qu'un texte recalculé à "
        "chaque dessin.",
    ]
    KeyApis = [
        "QPainter.drawPolyline", "QPainter.drawLine", "QPen", "QConicalGradient", "QRadialGradient",
        "QStaticText", "QPainter.drawStaticText",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.image: QImage | None = None
        self.segments: list[tuple[QPointF, QPointF]] | None = None
        self.labelTexts: list[str] | None = None
        self.labelPositions: list[QPointF] | None = None
        self.staticLabels: list[QStaticText] | None = None

        self.canvas = QDrawingCanvas()
        self.readout = QReadoutLabel()
        self.controls = QControlPanel()
        self.oneLineCheck = self.controls.addCheckBox("D'un seul trait, drawPolyline()", checked=True)
        self.widthCombo = self.controls.addComboBox("Épaisseur", [
            ("0 (cosmétique)", 0), ("1 pixel", 1), ("2 pixels", 2), ("8 pixels", 8),
        ], currentIndex=2)
        self.amplitudeSlider = self.controls.addSlider("Amplitude", 10, 150, 150, suffix=" px")
        self.brushCombo = self.controls.addComboBox("Pinceau", [
            ("Couleur unie", "solid"), ("Dégradé linéaire", "linear"), ("Dégradé radial", "radial"),
            ("Dégradé conique", "conical"), ("Motif Dense4Pattern", "pattern"),
        ])
        self.controls.setMaximumWidth(480)

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.canvas)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)
        contentLayout.addStretch(1)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)

    def _resetState(self) -> None:
        """Ramène le canevas, la lecture et les contrôles à leur état de départ, avant chaque rejeu."""
        self.controls.resetControls()
        self.readout.clear()
        self.canvas.setImage(QImage())
        self.image = None
        self.segments = None
        self.labelTexts = None
        self.labelPositions = None
        self.staticLabels = None

    # -- Étapes -------------------------------------------------------------------------------

    def createSurface(self) -> None:
        """Crée une surface prémultipliée et blanche de 480 × 360 pixels, et la montre."""
        self.image = QImage(480, 360, QImage.Format.Format_ARGB32_Premultiplied)
        self.image.fill(Qt.GlobalColor.white)
        self.canvas.setImage(self.image)

    def createSegments(self) -> None:
        """Tire 500 segments, toujours les mêmes (graine fixe)."""
        generator = random.Random(7)
        self.segments = []
        for _ in range(500):
            start = QPointF(generator.uniform(0, 480), generator.uniform(0, 360))
            end = QPointF(generator.uniform(0, 480), generator.uniform(0, 360))
            self.segments.append((start, end))

    def drawSegments(self, painter: QPainter, width: float, antialiased: bool) -> None:
        """Trace les 500 segments, avec l'épaisseur et l'anticrénelage reçus."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, antialiased)
        painter.setPen(QPen(QColor(29, 53, 87), width))
        for start, end in self.segments:
            painter.drawLine(start, end)

    def _recap(self) -> None:
        """Crée la surface et les segments."""
        self.createSurface()
        self.createSegments()

    def compareAntialiasing(self) -> None:
        """Mesure les segments de 2 pixels, sans puis avec anticrénelage ; le rapport."""
        aliased = medianDuration(lambda painter: self.drawSegments(painter, 2, False),
                                 self.image)
        smooth = medianDuration(lambda painter: self.drawSegments(painter, 2, True),
                                self.image)
        with QPainter(self.image) as painter:
            self.drawSegments(painter, 2, True)
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"Sans : {durationText(aliased)} · avec : {durationText(smooth)}"
            f" · rapport {realText(smooth / aliased)}"
        )

    def compareWidths(self) -> None:
        """Mesure les segments anticrénelés de 2 puis de 8 pixels, et affiche le rapport."""
        thin = medianDuration(lambda painter: self.drawSegments(painter, 2, True),
                              self.image)
        thick = medianDuration(lambda painter: self.drawSegments(painter, 8, True),
                               self.image)
        self.readout.setText(
            f"2 pixels : {durationText(thin)} · 8 pixels : {durationText(thick)}"
            f" · rapport {realText(thick / thin)}"
        )

    def drawAsSegments(self, painter: QPainter, points: list[QPointF], width: float) -> None:
        """Trace le chemin des points en segments séparés, anticrénelés."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(29, 53, 87), width))
        for start, end in zip(points[:-1], points[1:]):
            painter.drawLine(start, end)

    def drawAsPolyline(self, painter: QPainter, points: list[QPointF], width: float) -> None:
        """Trace le même chemin d'un seul trait, drawPolyline(), anticrénelé."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(29, 53, 87), width))
        painter.drawPolyline(points)

    def tracingRatio(self, points: list[QPointF], width: float) -> float:
        """Le rapport des durées : un seul trait sur segments séparés."""
        separate = medianDuration(
            lambda painter: self.drawAsSegments(painter, points, width), self.image)
        oneLine = medianDuration(
            lambda painter: self.drawAsPolyline(painter, points, width), self.image, 3)
        return oneLine / separate

    def compareZigzag(self) -> None:
        """Repart du blanc, trace le zigzag d'un seul trait, et mesure les deux tracés."""
        points = zigzagPoints(150)
        self.image.fill(Qt.GlobalColor.white)
        with QPainter(self.image) as painter:
            self.drawAsPolyline(painter, points, 2)
        self.canvas.setImage(self.image)
        ratio = self.tracingRatio(points, 2)
        self.readout.setText(f"Un seul trait / segments : rapport {realText(ratio)}")

    def compareAmplitudes(self) -> None:
        """Mesure le rapport des deux tracés pour deux amplitudes, et les affiche."""
        texts = []
        for amplitude in [150, 10]:
            ratio = self.tracingRatio(zigzagPoints(amplitude), 2)
            texts.append(f"{amplitude} px : {realText(ratio)}")
        self.readout.setText("Rapport selon l'amplitude : " + " · ".join(texts))

    def compareWave(self) -> None:
        """Repart du blanc, trace une sinusoïde d'un seul trait ; mesure les deux tracés."""
        points = wavePoints()
        self.image.fill(Qt.GlobalColor.white)
        with QPainter(self.image) as painter:
            self.drawAsPolyline(painter, points, 2)
        self.canvas.setImage(self.image)
        ratio = self.tracingRatio(points, 2)
        self.readout.setText(f"Sinusoïde, un trait / segments : rapport {realText(ratio)}")

    def compareCosmetic(self) -> None:
        """Repart du blanc, trace le zigzag au stylo cosmétique ; mesure les deux stylos."""
        points = zigzagPoints(150)
        self.image.fill(Qt.GlobalColor.white)
        with QPainter(self.image) as painter:
            self.drawAsPolyline(painter, points, 0)
        self.canvas.setImage(self.image)
        cosmetic = medianDuration(
            lambda painter: self.drawAsPolyline(painter, points, 0), self.image)
        thick = medianDuration(
            lambda painter: self.drawAsPolyline(painter, points, 2), self.image, 3)
        self.readout.setText(
            f"Cosmétique : {durationText(cosmetic)} · 2 pixels : {durationText(thick)}"
            f" · rapport {realText(thick / cosmetic)}"
        )

    def drawCards(self, painter: QPainter, brush: QBrush) -> None:
        """Remplit 20 cartes de 400 × 300 pixels, en décalé, avec le pinceau reçu."""
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(brush)
        for index in range(20):
            painter.drawRect(QRectF(10 + 3 * index, 10 + 2 * index, 400, 300))

    def compareLinearGradient(self) -> None:
        """Mesure les cartes en couleur unie puis en dégradé linéaire ; le rapport."""
        solidBrush = QBrush(QColor("tomato"))
        solid = medianDuration(lambda painter: self.drawCards(painter, solidBrush),
                               self.image)
        linear = medianDuration(
            lambda painter: self.drawCards(painter, linearGradientBrush()), self.image)
        with QPainter(self.image) as painter:
            self.drawCards(painter, linearGradientBrush())
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"Unie : {durationText(solid)} · linéaire : {durationText(linear)}"
            f" · rapport {realText(linear / solid)}"
        )

    def compareOtherGradients(self) -> None:
        """Mesure les cartes en dégradé radial et conique, rapportés à la couleur unie."""
        solidBrush = QBrush(QColor("tomato"))
        solid = medianDuration(lambda painter: self.drawCards(painter, solidBrush),
                               self.image)
        radial = medianDuration(
            lambda painter: self.drawCards(painter, radialGradientBrush()), self.image)
        conical = medianDuration(
            lambda painter: self.drawCards(painter, conicalGradientBrush()), self.image, 3)
        with QPainter(self.image) as painter:
            self.drawCards(painter, conicalGradientBrush())
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"Rapport à la couleur unie : radial {realText(radial / solid)}"
            f" · conique {realText(conical / solid)}"
        )

    def createLabels(self) -> None:
        """Crée 240 étiquettes (0,0 à 23,9), leurs positions, et leurs QStaticText."""
        self.labelTexts = [f"{index / 10:.1f}".replace(".", ",") for index in range(240)]
        self.labelPositions = [QPointF(10 + (index % 10) * 46, 22 + (index // 10) * 14)
                               for index in range(240)]
        self.staticLabels = [QStaticText(text) for text in self.labelTexts]

    def drawPlainLabels(self, painter: QPainter) -> None:
        """Écrit les étiquettes par drawText(), la ligne de base sur chaque position."""
        painter.setFont(QFont("Georgia", 8))
        for text, position in zip(self.labelTexts, self.labelPositions):
            painter.drawText(position, text)

    def drawPreparedLabels(self, painter: QPainter) -> None:
        """Écrit les mêmes étiquettes par leurs QStaticText, au même endroit."""
        painter.setFont(QFont("Georgia", 8))
        ascent = painter.fontMetrics().ascent()
        for staticText, position in zip(self.staticLabels, self.labelPositions):
            painter.drawStaticText(position - QPointF(0, ascent), staticText)

    def compareStaticText(self) -> None:
        """Crée les étiquettes, mesure les deux écritures, et montre la seconde."""
        self.createLabels()
        plain = medianDuration(self.drawPlainLabels, self.image)
        prepared = medianDuration(self.drawPreparedLabels, self.image)
        self.image.fill(Qt.GlobalColor.white)
        with QPainter(self.image) as painter:
            self.drawPreparedLabels(painter)
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"drawText : {durationText(plain)} · QStaticText : {durationText(prepared)}"
            f" · rapport {realText(plain / prepared)}"
        )

    def createBrush(self, kind: str) -> QBrush:
        """Le pinceau d'un choix de la liste : couleur unie, trois dégradés ou motif."""
        if kind == "linear":
            return linearGradientBrush()
        if kind == "radial":
            return radialGradientBrush()
        if kind == "conical":
            return conicalGradientBrush()
        if kind == "pattern":
            return QBrush(QColor("tomato"), Qt.BrushStyle.Dense4Pattern)
        return QBrush(QColor("tomato"))

    def drawZigzag(self, painter: QPainter, points: list[QPointF], width: float,
                   oneLine: bool) -> None:
        """Trace les points d'un seul trait, ou en segments séparés."""
        if oneLine:
            self.drawAsPolyline(painter, points, width)
        else:
            self.drawAsSegments(painter, points, width)

    def connectControls(self) -> None:
        """Relie les quatre contrôles au slot qui redessine et remesure."""
        self.oneLineCheck.toggled.connect(self.redrawCost)
        self.widthCombo.currentIndexChanged.connect(self.redrawCost)
        self.amplitudeSlider.valueChanged.connect(self.redrawCost)
        self.brushCombo.currentIndexChanged.connect(self.redrawCost)

    @Slot()
    def redrawCost(self) -> None:
        """Lit les contrôles, puis mesure et dessine les cartes et le zigzag."""
        self.drawCost(
            self.oneLineCheck.isChecked(), self.widthCombo.currentData(),
            self.amplitudeSlider.value(), self.brushCombo.currentData(),
        )

    def drawCost(self, oneLine: bool, width: int, amplitude: int, brushKind: str) -> None:
        """Mesure le pinceau et le tracé choisis, puis dessine les cartes et le zigzag."""
        brush = self.createBrush(brushKind)
        points = zigzagPoints(amplitude)
        filling = medianDuration(lambda painter: self.drawCards(painter, brush),
                                 self.image, 3)
        tracing = medianDuration(
            lambda painter: self.drawZigzag(painter, points, width, oneLine), self.image, 3)
        self.image.fill(Qt.GlobalColor.white)
        with QPainter(self.image) as painter:
            self.drawCards(painter, brush)
            self.drawZigzag(painter, points, width, oneLine)
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"Pinceau : {durationText(filling)} · tracé : {durationText(tracing)}"
        )

    def _exploreCost(self) -> None:
        """Connecte les contrôles, les révèle, puis fait une première mesure."""
        self.connectControls()
        self.controls.reveal()
        self.redrawCost()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : une surface prémultipliée et 500 segments",
                explanation=(
                    "Rien de nouveau. <code>createSurface()</code> crée une surface blanche au "
                    "format prémultiplié, celui de la fin de la notion 6.1. "
                    "<code>createSegments()</code> tire 500 segments d'un générateur à graine "
                    "fixe, comme les étoiles de 6.1 : chaque segment est un tuple de deux "
                    "<code>QPointF</code>. <code>drawSegments()</code> reçoit le peintre, "
                    "l'épaisseur et l'anticrénelage, et trace les segments. Le canevas reste "
                    "blanc : rien n'est encore dessiné."
                    "<br><br>Les mesures emploient les deux fonctions de la notion 6.1, importées "
                    "de son module : <code>medianDuration(draw, surface, repeats)</code>, la "
                    "médiane de <code>repeats</code> dessins sur des copies de la surface, et "
                    "<code>durationText()</code>, une durée écrite en millisecondes. Le code de "
                    "<code>medianDuration()</code> est rappelé ci-dessous tel qu'en 6.1 : il "
                    "n'est pas redéfini ici. <code>realText()</code> (notion 2.3) écrit les "
                    "rapports."
                ),
                run=self._recap,
                codeSource=(self.createSurface, self.createSegments, self.drawSegments, medianDuration),
                references=[("QPainter.drawLine", qt_doc_url("QtGui", "QPainter", "drawLine"))],
            ),
            QStepWalkthrough.Step(
                title="L'anticrénelage a un prix",
                explanation=(
                    "Sans anticrénelage, chaque pixel du trait est plein ou vide (notion 1.3). "
                    "Avec lui, le peintre calcule pour chaque pixel du bord la part que le trait "
                    "en couvre, puis mélange les couleurs. Ce travail se paie : sur la machine "
                    "où ce guide a été écrit, les 500 segments de 2 pixels coûtent de deux à cinq "
                    "fois plus avec anticrénelage."
                    "<br><br><code>drawSegments()</code> prend trois arguments, alors que "
                    "<code>medianDuration()</code> appelle <code>draw(painter)</code> avec le "
                    "seul peintre. Une <code>lambda</code> fait le lien : "
                    "<code>lambda painter: self.drawSegments(painter, 2, False)</code> est une "
                    "fonction qui reçoit le peintre et appelle <code>drawSegments()</code> avec "
                    "les deux autres valeurs."
                ),
                run=self.compareAntialiasing,
                references=[
                    ("QPainter.setRenderHint", qt_doc_url("QtGui", "QPainter", "setRenderHint")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'épaisseur, presque rien",
                explanation=(
                    "Quadrupler l'épaisseur ne quadruple pas le coût. Les mêmes segments "
                    "anticrénelés, de 2 puis de 8 pixels, coûtent du même ordre : le rapport est "
                    "proche de 1. Pour un stylo de plus d'un pixel, le peintre calcule le contour "
                    "de chaque trait, puis le remplit : ce calcul pèse plus que le nombre de "
                    "pixels couverts. Un stylo d'un pixel suit un autre chemin, plus rapide, que "
                    "l'étape « Le stylo cosmétique » présente : on ne le compare donc pas ici."
                ),
                run=self.compareWidths,
                references=[("QPen", qt_doc_url("QtGui", "QPen"))],
            ),
            QStepWalkthrough.Step(
                title="Un zigzag d'un seul trait",
                explanation=(
                    "La fonction <code>zigzagPoints(amplitude)</code>, écrite pour cette notion, "
                    "rend les 20 sommets d'un zigzag : un sommet sur deux à "
                    "<code>amplitude</code> pixels au-dessus de y = 180, l'autre autant "
                    "au-dessous. C'est l'allure du tracé d'un signal bruité, comprimé dans un "
                    "graphique étroit. Ici, l'amplitude vaut 150 : chaque segment traverse "
                    "presque toute la hauteur."
                    "<br><br>Deux façons de le tracer, avec un stylo de 2 pixels : "
                    "<code>drawAsSegments()</code> trace 19 segments séparés ; "
                    "<code>drawAsPolyline()</code> trace un seul trait, "
                    "<code>drawPolyline()</code> (notion 1.2). La méthode "
                    "<code>tracingRatio()</code> mesure les deux, et rend le rapport du seul "
                    "trait sur les segments. Le seul trait est mesuré par 3 dessins, et non 11 : "
                    "il est lent. Le rapport attendu : <b>des dizaines de fois</b>, une "
                    "cinquantaine sur la machine où ce guide a été écrit."
                    "<br><br>La raison : pour un stylo de plus d'un pixel, le peintre calcule le "
                    "contour du trait entier, puis le remplit comme une seule forme. À chaque "
                    "sommet aigu, le trait fait demi-tour, et ce contour se replie sur lui-même. "
                    "La forme qui en résulte, haute et pleine de replis, est longue à remplir "
                    "avec anticrénelage. Des segments séparés sont autant de petites formes "
                    "simples. Ce qui se passe dans le peintre en détail n'est pas montré ici ; "
                    "les mesures, elles, le situent : sans anticrénelage, l'écart tombe à quelques "
                    "fois, et une courbe sans demi-tour coûte peu (étape « Une courbe sans "
                    "sommets aigus »). Pour reconnaître le cas dans un autre dessin : un trait "
                    "épais, d'un seul tenant, qui fait de nombreux demi-tours."
                    "<br><br>À l'œil, c'est le même trait. Seuls les sommets diffèrent un peu : "
                    "des segments séparés y finissent chacun par son extrémité (notion 2.1), au "
                    "lieu d'une jonction. Ailleurs, les pixels du bord diffèrent de quelques "
                    "unités sur 255 au plus. Pour un trait translucide, en revanche, les "
                    "segments séparés se superposent aux sommets, et s'y foncent."
                ),
                run=self.compareZigzag,
                codeSource=(zigzagPoints, self.drawAsSegments, self.drawAsPolyline, self.tracingRatio,
                            self.compareZigzag),
                references=[
                    ("QPainter.drawPolyline", qt_doc_url("QtGui", "QPainter", "drawPolyline")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Plus haut, plus cher",
                explanation=(
                    "Le même zigzag de 20 sommets, haut de 150 pixels, puis de 10 seulement. Plus "
                    "le zigzag est bas, plus le rapport baisse : d'une cinquantaine à une dizaine "
                    "ou moins, sur la machine où ce guide a été écrit. Le nombre de points est le "
                    "même : c'est la hauteur des replis qui coûte. Plus chaque demi-tour est "
                    "long, plus le contour replié s'étend. Un graphique qui comprime une longue "
                    "série dans peu de pixels produit justement ce zigzag pleine hauteur."
                ),
                run=self.compareAmplitudes,
                references=[
                    ("QPainter.drawPolyline", qt_doc_url("QtGui", "QPainter", "drawPolyline")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une courbe sans sommets aigus",
                explanation=(
                    "La fonction <code>wavePoints()</code> rend 480 points d'une sinusoïde, un "
                    "par colonne de pixels : <code>math.sin()</code>, comme le ciel de la "
                    "notion 5.1. Tracée d'un seul trait, elle ne coûte que deux à trois fois les "
                    "segments séparés, loin des dizaines du zigzag : elle tourne doucement, sans "
                    "demi-tour, et son contour ne se replie pas. Le seul trait reste un peu plus "
                    "cher que les segments ; c'est en zigzag serré qu'il devient très cher."
                    "<br><br>En 6.1, un seul appel, <code>drawPoints()</code>, était le bon "
                    "geste ; ici, c'est le seul appel qui coûte. Les deux se concilient : un seul "
                    "appel épargne le coût fixe de chaque appel, ce qui compte pour des dessins "
                    "minuscules comme des points. Ici, ce qui coûte n'est pas l'appel : c'est le "
                    "contour d'un trait épais d'un seul tenant, à remplir d'un bloc."
                ),
                run=self.compareWave,
                codeSource=(wavePoints, self.compareWave),
                references=[
                    ("QPainter.drawPolyline", qt_doc_url("QtGui", "QPainter", "drawPolyline")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le stylo cosmétique",
                explanation=(
                    "Un stylo d'épaisseur 0 est cosmétique (notion 3.2) : il trace toujours un "
                    "pixel. Le peintre le trace par un chemin rapide, sans calculer de contour, "
                    "même d'un seul trait. Le zigzag de 150 pixels coûte alors de cinquante à "
                    "cent fois moins qu'au stylo de 2 pixels, du même ordre que ses segments "
                    "séparés de 2 pixels. Ce qu'on perd : l'épaisseur. Le trait n'a plus qu'un "
                    "pixel."
                    "<br><br>Sur cette surface, un stylo de 1 pixel prend le même chemin rapide. "
                    "Quand le dessin est agrandi, par exemple pour un écran à haute densité où "
                    "chaque pixel du dessin en couvre plusieurs de l'écran, ce stylo devient plus "
                    "épais que le chemin rapide ne le permet, et le perd ; le stylo cosmétique, "
                    "toujours d'un pixel, le garde."
                ),
                run=self.compareCosmetic,
                references=[("QPen", qt_doc_url("QtGui", "QPen"))],
            ),
            QStepWalkthrough.Step(
                title="Un dégradé dans le pinceau",
                explanation=(
                    "La méthode <code>drawCards()</code> remplit 20 cartes de 400 × 300 pixels, "
                    "empilées en décalé, avec le pinceau reçu, sans contour. "
                    "<code>linearGradientBrush()</code> rend un pinceau de dégradé linéaire "
                    "(notion 2.4). Pour une couleur unie, le peintre copie la même couleur dans "
                    "chaque pixel. Pour un dégradé, il calcule la couleur de chaque pixel selon "
                    "sa position. Le rapport attendu : de quatre à dix fois."
                ),
                run=self.compareLinearGradient,
                codeSource=(self.drawCards, linearGradientBrush, self.compareLinearGradient),
                references=[("QLinearGradient", qt_doc_url("QtGui", "QLinearGradient"))],
            ),
            QStepWalkthrough.Step(
                title="Radial et conique",
                explanation=(
                    "Les deux autres dégradés de la notion 2.4, dans les mêmes cartes. Le radial "
                    "calcule une distance au centre pour chaque pixel : un peu plus que le "
                    "linéaire, plusieurs fois la couleur unie. Le conique calcule un angle autour "
                    "du centre, un calcul bien plus lourd qu'une distance : plusieurs dizaines de "
                    "fois la couleur unie. Il est mesuré par 3 dessins, car il est lent."
                ),
                run=self.compareOtherGradients,
                codeSource=(radialGradientBrush, conicalGradientBrush, self.compareOtherGradients),
                references=[
                    ("QRadialGradient", qt_doc_url("QtGui", "QRadialGradient")),
                    ("QConicalGradient", qt_doc_url("QtGui", "QConicalGradient")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le texte préparé : QStaticText",
                explanation=(
                    "À chaque <code>drawText()</code>, le peintre recalcule la mise en page du "
                    "texte : la place de chaque caractère. Un <code>QStaticText</code> garde un "
                    "texte et sa mise en page : <code>QStaticText(texte)</code> le crée, le "
                    "premier dessin calcule la mise en page, les suivants la réemploient. "
                    "<code>drawStaticText(point, texteStatique)</code> le dessine. Pour des "
                    "graduations redessinées souvent, c'est une fois et demie à deux fois moins "
                    "cher."
                    "<br><br>Attention au point : <code>drawText()</code> pose la ligne de base "
                    "sur le point (notion 3.1), <code>drawStaticText()</code> y pose le coin "
                    "haut gauche du texte. Pour placer les deux au même endroit, on remonte le "
                    "point de la hauteur au-dessus de la ligne de base, "
                    "<code>fontMetrics().ascent()</code> (notion 3.1)."
                    "<br><br><i>Pour l'exemple</i> : <code>createLabels()</code> crée 240 "
                    "étiquettes, de 0,0 à 23,9, leurs positions et leurs "
                    "<code>QStaticText</code>, gardés dans des attributs. "
                    "<code>drawPlainLabels()</code> et <code>drawPreparedLabels()</code> les "
                    "écrivent des deux façons, et se passent à <code>medianDuration()</code> "
                    "comme <code>drawStars()</code> en 6.1."
                ),
                run=self.compareStaticText,
                codeSource=(self.createLabels, self.drawPlainLabels, self.drawPreparedLabels,
                            self.compareStaticText),
                references=[
                    ("QStaticText", qt_doc_url("QtGui", "QStaticText")),
                    ("QPainter.drawStaticText", qt_doc_url("QtGui", "QPainter", "drawStaticText")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : tracer et remplir",
                explanation=(
                    "Quatre contrôles paraissent sous le canevas :"
                    "<ul>"
                    "<li>une case à cocher, <code>oneLineCheck</code>, cochée au départ, trace "
                    "le zigzag d'un seul trait ; décochée, en segments séparés ;</li>"
                    "<li>une liste déroulante, <code>widthCombo</code>, choisit l'épaisseur du "
                    "stylo : 0 (cosmétique), 1, 2 (le départ) ou 8 pixels ;</li>"
                    "<li>un sélecteur numérique, <code>amplitudeSlider</code>, règle l'amplitude "
                    "du zigzag, de 10 à 150 pixels, et part de 150 ;</li>"
                    "<li>une liste déroulante, <code>brushCombo</code>, choisit le pinceau des "
                    "cartes, par un mot : <code>\"solid\"</code> (couleur unie, le départ), "
                    "<code>\"linear\"</code>, <code>\"radial\"</code>, <code>\"conical\"</code> "
                    "(les trois dégradés) ou <code>\"pattern\"</code> (le motif "
                    "<code>Dense4Pattern</code>, notion 2.2 ; mesuré pour ce guide, il coûte "
                    "plusieurs fois la couleur unie).</li>"
                    "</ul>"
                    "Le slot <code>redrawCost()</code> lit les contrôles et appelle "
                    "<code>drawCost()</code>. Celle-ci crée le pinceau par "
                    "<code>createBrush()</code>, puis mesure séparément le remplissage des cartes "
                    "et le tracé du zigzag, et dessine les deux. <code>drawZigzag()</code> "
                    "choisit entre <code>drawAsPolyline()</code> et "
                    "<code>drawAsSegments()</code>, selon la case. Chaque mesure se fait par 3 "
                    "dessins, pour que la page réponde vite : la médiane de 3 écarte déjà une "
                    "valeur isolée, mais varie plus que celle de 11."
                    "<br><br>Essayer le seul trait avec chaque épaisseur, puis décocher la case. "
                    "Baisser l'amplitude. Puis changer le pinceau : le conique se voit dans la "
                    "lecture."
                ),
                run=self._exploreCost,
                codeSource=(self.connectControls, self.redrawCost, self.drawCost, self.drawZigzag,
                            self.createBrush),
                references=[
                    ("QPainter.drawPolyline", qt_doc_url("QtGui", "QPainter", "drawPolyline")),
                    ("QBrush", qt_doc_url("QtGui", "QBrush")),
                ],
            ),
        ]
