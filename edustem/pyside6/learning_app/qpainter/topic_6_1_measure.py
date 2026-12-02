"""Notion 6.1 : mesurer un dessin.

Contexte : avant de dire qu'un dessin coûte cher, il faut savoir le mesurer.
Cette notion chronomètre un ciel de 5000 étoiles, montre qu'une mesure
seule varie, la résume par une médiane, isole le premier passage d'un
texte, puis compare deux dessins par un rapport. Elle finit sur la
découverte qui guide tout le chapitre : le format de la surface change le
coût de tout ce qu'on y dessine.

Étapes couvertes : le récapitulatif (une surface de nuit, 5000 étoiles
tirées d'un générateur à graine fixe), `time.perf_counter()` autour du
bloc du peintre, cinq mesures qui varient, la médiane de onze
(`medianDuration`, réemployée par les notions suivantes), le premier
passage d'un texte, le rapport de deux dessins (`drawPoint` un à un contre
`drawPoints`), le format de la surface (`Format_ARGB32` contre
`Format_ARGB32_Premultiplied`), puis une mesure réglée à la main.

Chaque étape est une méthode de `QTopicMeasureTab`. Les deux fonctions du
module, `durationText` et `medianDuration`, sont du code du sujet : elles
sont montrées, et les notions suivantes du chapitre les réemploient.
"""

from __future__ import annotations

import random
import statistics
import time

from PySide6.QtCore import QPointF, Slot
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..common.doc_urls import qt_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_drawing_canvas import QDrawingCanvas
from .topic_2_3_colors import realText

# Python documentation (outside the Qt documentation): written in clear, as the skill asks.
_PerfCounterUrl = "https://docs.python.org/3/library/time.html#time.perf_counter"
_MedianUrl = "https://docs.python.org/3/library/statistics.html#statistics.median"


def durationText(seconds: float) -> str:
    """Une durée en secondes, écrite en millisecondes : 0.0056 donne « 5,600 ms »."""
    return f"{realText(seconds * 1000)} ms"


def medianDuration(draw, surface: QImage, repeats: int = 11) -> float:
    """Dessine draw(painter) sur repeats copies de surface ; rend la médiane (s)."""
    durations = []
    for _ in range(repeats):
        image = surface.copy()
        start = time.perf_counter()
        with QPainter(image) as painter:
            draw(painter)
        durations.append(time.perf_counter() - start)
    return statistics.median(durations)


class QTopicMeasureTab(QWidget):
    """Onglet de la notion 6.1 : chronométrer un dessin, la médiane, le rapport, le format.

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
        drawingCombo, premultipliedCheck, repeatsSlider, remeasureButton: Le
            dessin mesuré, le format de la surface, le nombre de répétitions
            et le bouton qui remesure.
        image: La surface de la notion, ou None avant le récapitulatif.
        stars: Les 5000 positions des étoiles, ou None avant le récapitulatif.
    """

    TabTitle = "Mesurer un dessin"
    TabToolTip = "Chronométrer un dessin, la médiane de plusieurs mesures, le rapport de deux dessins"
    RecommendedPanelWidth = 640
    Objective = (
        "Mesurer la durée d'un dessin de façon fiable, et comparer deux dessins par le rapport de "
        "leurs durées plutôt que par les durées elles-mêmes."
    )
    KeyConcepts = [
        "Une durée se mesure avec une horloge fine, lue juste avant et juste après le dessin.",
        "Une mesure seule varie d'un essai à l'autre ; la médiane de plusieurs mesures est stable.",
        "Le premier passage d'un dessin peut payer des préparatifs, comme le chargement d'une "
        "police.",
        "Deux dessins se comparent par le rapport de leurs durées : il change bien moins d'un "
        "ordinateur à l'autre que les durées.",
        "Chaque appel de dessin a un petit coût fixe : il compte quand chaque dessin est minuscule.",
        "Le format de la surface change le coût de ce qu'on y dessine, souvent à la baisse, "
        "parfois à la hausse.",
    ]
    KeyApis = [
        "QImage.Format", "QImage.copy", "QPainter.drawPoint", "QPainter.drawPoints",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.image: QImage | None = None
        self.stars: list[QPointF] | None = None

        self.canvas = QDrawingCanvas()
        self.readout = QReadoutLabel()
        self.controls = QControlPanel()
        self.drawingCombo = self.controls.addComboBox("Dessin", [
            ("Étoiles, une à une", self.drawStars),
            ("Étoiles, d'un seul appel", self.drawStarsAtOnce),
            ("Réseau de 200 segments", self.drawNetwork),
            ("200 numéros", self.drawLabels),
        ])
        self.premultipliedCheck = self.controls.addCheckBox("Surface prémultipliée", checked=True)
        self.repeatsSlider = self.controls.addSlider("Répétitions", 1, 21, 11)
        self.remeasureButton = self.controls.addButton("Mesurer encore")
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
        self.stars = None

    # -- Étapes -------------------------------------------------------------------------------

    def createSurface(self) -> None:
        """Crée la surface de 480 × 360 pixels, d'un bleu de nuit, et la montre."""
        self.image = QImage(480, 360, QImage.Format.Format_ARGB32)
        self.image.fill(QColor(16, 24, 48))
        self.canvas.setImage(self.image)

    def createStars(self) -> None:
        """Tire les positions de 5000 étoiles, toujours les mêmes (graine fixe)."""
        generator = random.Random(7)
        self.stars = [QPointF(generator.uniform(0, 480), generator.uniform(0, 360))
                      for _ in range(5000)]

    def drawStars(self, painter: QPainter) -> None:
        """Dessine les étoiles, un appel de drawPoint() par étoile."""
        painter.setPen(QPen(QColor(255, 236, 170), 1))
        for star in self.stars:
            painter.drawPoint(star)

    def showStars(self) -> None:
        """Dessine les étoiles sur la surface, et la montre."""
        with QPainter(self.image) as painter:
            self.drawStars(painter)
        self.canvas.setImage(self.image)

    def _recap(self) -> None:
        """Crée la surface et les étoiles, puis les dessine."""
        self.createSurface()
        self.createStars()
        self.showStars()

    def timeStars(self) -> None:
        """Chronomètre un dessin des étoiles, et affiche sa durée."""
        start = time.perf_counter()
        with QPainter(self.image) as painter:
            self.drawStars(painter)
        duration = time.perf_counter() - start
        self.canvas.setImage(self.image)
        self.readout.setText(f"Étoiles : {durationText(duration)}")

    def timeStarsFiveTimes(self) -> None:
        """Chronomètre cinq fois de suite le même dessin, et affiche les cinq durées."""
        texts = []
        for _ in range(5):
            start = time.perf_counter()
            with QPainter(self.image) as painter:
                self.drawStars(painter)
            texts.append(durationText(time.perf_counter() - start))
        self.canvas.setImage(self.image)
        self.readout.setText("Cinq mesures : " + " · ".join(texts))

    def measureStarsMedian(self) -> None:
        """Mesure les étoiles par la médiane de onze dessins, et l'affiche."""
        duration = medianDuration(self.drawStars, self.image)
        self.readout.setText(f"Étoiles, médiane de 11 : {durationText(duration)}")

    def drawLabels(self, painter: QPainter) -> None:
        """Numérote les 200 premières étoiles, en Georgia de 9 points."""
        painter.setFont(QFont("Georgia", 9))
        painter.setPen(QColor(150, 190, 255))
        for number in range(200):
            painter.drawText(self.stars[number] + QPointF(3, -3), str(number))

    def compareFirstPass(self) -> None:
        """Chronomètre le premier dessin des numéros, puis les suivants."""
        start = time.perf_counter()
        with QPainter(self.image) as painter:
            self.drawLabels(painter)
        first = time.perf_counter() - start
        following = medianDuration(self.drawLabels, self.image)
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"Premier passage : {durationText(first)} · ensuite : {durationText(following)}"
        )

    def drawStarsAtOnce(self, painter: QPainter) -> None:
        """Dessine les mêmes étoiles d'un seul appel, drawPoints()."""
        painter.setPen(QPen(QColor(255, 236, 170), 1))
        painter.drawPoints(self.stars)

    def compareStarDrawings(self) -> None:
        """Mesure les deux façons de dessiner les étoiles, et affiche leur rapport."""
        oneByOne = medianDuration(self.drawStars, self.image)
        atOnce = medianDuration(self.drawStarsAtOnce, self.image)
        self.readout.setText(
            f"Une à une : {durationText(oneByOne)} · d'un appel : {durationText(atOnce)}"
            f" · rapport {realText(oneByOne / atOnce)}"
        )

    def drawNetwork(self, painter: QPainter) -> None:
        """Relie les 201 premières étoiles par 200 segments anticrénelés."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(120, 160, 230), 1))
        for start, end in zip(self.stars[:200], self.stars[1:201]):
            painter.drawLine(start, end)

    def compareFormats(self) -> None:
        """Mesure le réseau sur deux formats de surface, puis affiche le rapport."""
        plain = QImage(480, 360, QImage.Format.Format_ARGB32)
        plain.fill(QColor(16, 24, 48))
        premultiplied = QImage(480, 360, QImage.Format.Format_ARGB32_Premultiplied)
        premultiplied.fill(QColor(16, 24, 48))
        plainDuration = medianDuration(self.drawNetwork, plain)
        premultipliedDuration = medianDuration(self.drawNetwork, premultiplied)
        with QPainter(self.image) as painter:
            self.drawNetwork(painter)
        self.canvas.setImage(self.image)
        self.readout.setText(
            f"ARGB32 : {durationText(plainDuration)}"
            f" · prémultiplié : {durationText(premultipliedDuration)}"
            f" · rapport {realText(plainDuration / premultipliedDuration)}"
        )

    def connectControls(self) -> None:
        """Relie les quatre contrôles au slot qui remesure."""
        self.drawingCombo.currentIndexChanged.connect(self.remeasure)
        self.premultipliedCheck.toggled.connect(self.remeasure)
        self.repeatsSlider.valueChanged.connect(self.remeasure)
        self.remeasureButton.clicked.connect(self.remeasure)

    @Slot()
    def remeasure(self) -> None:
        """Lit les contrôles, puis mesure le dessin choisi."""
        imageFormat = QImage.Format.Format_ARGB32
        if self.premultipliedCheck.isChecked():
            imageFormat = QImage.Format.Format_ARGB32_Premultiplied
        draw = self.drawingCombo.currentData()
        self.measureDrawing(draw, imageFormat, self.repeatsSlider.value())

    def measureDrawing(self, draw, imageFormat: QImage.Format, repeats: int) -> None:
        """Mesure draw sur une surface neuve, la montre, et affiche la médiane."""
        surface = QImage(480, 360, imageFormat)
        surface.fill(QColor(16, 24, 48))
        duration = medianDuration(draw, surface, repeats)
        with QPainter(surface) as painter:
            draw(painter)
        self.image = surface
        self.canvas.setImage(self.image)
        self.readout.setText(f"Médiane de {repeats} : {durationText(duration)}")

    def _exploreMeasure(self) -> None:
        """Connecte les contrôles, les révèle, puis fait une première mesure."""
        self.connectControls()
        self.controls.reveal()
        self.remeasure()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : un ciel de 5000 étoiles",
                explanation=(
                    "Rien de nouveau. <code>createSurface()</code> crée l'image de 480 × 360 "
                    "pixels, comme à la notion 1.1, et la remplit d'un bleu de nuit : "
                    "<code>fill()</code> accepte une <code>QColor</code> (notion 1.3). "
                    "<code>createStars()</code> tire 5000 positions d'un générateur à graine fixe, "
                    "<code>random.Random(7)</code>, comme le ciel de la notion 5.1 : les étoiles "
                    "restent les mêmes à chaque passage. <code>drawStars()</code> dessine un point "
                    "par étoile, <code>drawPoint()</code> (notion 1.2)."
                    "<br><br>La méthode <code>drawStars()</code> reçoit le peintre en paramètre, comme "
                    "<code>drawIcons()</code> à la notion 4.3 : elle dessine avec n'importe quel "
                    "peintre actif, sur n'importe quelle image. Le reste de la notion s'en sert "
                    "pour chronométrer ce même dessin."
                ),
                run=self._recap,
                codeSource=(self.createSurface, self.createStars, self.drawStars, self.showStars),
                references=[
                    ("QPainter.drawPoint", qt_doc_url("QtGui", "QPainter", "drawPoint")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Chronométrer : time.perf_counter()",
                explanation=(
                    "La fonction <code>time.perf_counter()</code> lit une horloge très fine, en "
                    "secondes. Une seule lecture ne veut rien dire : c'est la différence entre deux "
                    "lectures qui donne une durée. On lit l'horloge juste avant le bloc "
                    "<code>with</code>, puis juste après. La durée couvre ainsi tout le travail du "
                    "dessin, du début du peintre à sa fin, boucle Python de "
                    "<code>drawStars()</code> comprise."
                    "<br><br>La fonction <code>durationText()</code>, écrite pour ce chapitre, "
                    "reçoit une durée en secondes et rend un texte en millisecondes : elle "
                    "multiplie par 1000, puis met la virgule par <code>realText()</code> "
                    "(notion 2.3). Une milliseconde est un millième de seconde."
                    "<br><br>Les étoiles sont redessinées par-dessus elles-mêmes : l'image ne "
                    "change pas. La durée affichée est celle de cet ordinateur, à cet instant."
                ),
                run=self.timeStars,
                codeSource=(durationText, self.timeStars),
                references=[("time.perf_counter", _PerfCounterUrl)],
            ),
            QStepWalkthrough.Step(
                title="Une mesure varie",
                explanation=(
                    "Le même dessin, chronométré cinq fois de suite, ne donne pas cinq fois la "
                    "même durée. Pendant le dessin, l'ordinateur fait aussi autre chose : "
                    "d'autres programmes, le système. Une mesure peut donc être gonflée par un "
                    "travail qui n'a rien à voir avec le dessin. Les écarts sont plus grands sur "
                    "une machine occupée."
                    "<br><br>Le code garde le texte de chaque durée dans la liste "
                    "<code>texts</code>. La méthode <code>join()</code> d'une chaîne relie les "
                    "textes d'une liste, en plaçant cette chaîne entre deux : ici "
                    "<code>\" · \"</code>."
                    "<br><br><i>Essai</i> : revenir à l'étape précédente, puis à celle-ci. Les "
                    "cinq durées changent à chaque passage."
                ),
                run=self.timeStarsFiveTimes,
                references=[("time.perf_counter", _PerfCounterUrl)],
            ),
            QStepWalkthrough.Step(
                title="La médiane de plusieurs mesures",
                explanation=(
                    "Pour une mesure stable, on dessine plusieurs fois et on garde la "
                    "<b>médiane</b> : la valeur du milieu, une fois les durées triées. Une mesure "
                    "gonflée par un autre travail tombe au bout de la liste triée, et ne déplace "
                    "pas le milieu. La moyenne, elle, en serait tirée vers le haut. "
                    "<code>statistics.median(durations)</code> rend cette médiane."
                    "<br><br>La fonction <code>medianDuration()</code>, écrite pour ce chapitre, "
                    "le fait une fois pour toutes. Elle reçoit :"
                    "<ul>"
                    "<li><code>draw</code>, la méthode qui dessine. On la passe sans "
                    "parenthèses, <code>self.drawStars</code>, et <code>draw(painter)</code> "
                    "l'appelle ;</li>"
                    "<li><code>surface</code>, l'image sur laquelle mesurer ;</li>"
                    "<li><code>repeats</code>, le nombre de dessins, 11 par défaut : un nombre "
                    "impair, pour qu'une seule durée soit au milieu.</li>"
                    "</ul>"
                    "Elle rend la médiane, en secondes. Chaque dessin se fait sur une copie neuve de "
                    "la surface : la méthode <code>copy()</code> d'une <code>QImage</code> rend une "
                    "image indépendante, de même taille, de même format et de même contenu. Ainsi, "
                    "chaque dessin part du même état, et les onze ne s'empilent pas sur l'image : "
                    "un dessin translucide, empilé onze fois, deviendrait opaque, et on ne "
                    "mesurerait plus le même dessin. La copie est faite avant de lire l'horloge : "
                    "elle n'entre pas dans la durée. Les notions suivantes du chapitre réemploient "
                    "cette fonction."
                    "<br><br><i>Essai</i> : revenir à l'étape précédente, puis à celle-ci, "
                    "plusieurs fois. La médiane varie bien moins que les mesures seules."
                ),
                run=self.measureStarsMedian,
                codeSource=(medianDuration, self.measureStarsMedian),
                references=[
                    ("statistics.median", _MedianUrl),
                    ("QImage.copy", qt_doc_url("QtGui", "QImage", "copy")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le premier passage",
                explanation=(
                    "La méthode <code>drawLabels()</code> écrit le numéro des 200 premières "
                    "étoiles, en Georgia de 9 points, une police que le guide n'a pas encore "
                    "employée à cette taille. <code>drawText()</code> et <code>QFont</code> sont "
                    "ceux de la notion 3.1. Une somme de deux <code>QPointF</code> est un "
                    "<code>QPointF</code> : ici, chaque numéro se place 3 pixels à droite de son "
                    "étoile et 3 pixels au-dessus."
                    "<br><br>Le premier dessin est chronométré seul, puis "
                    "<code>medianDuration()</code> mesure les suivants. Le premier passage est "
                    "plus lent : le peintre prépare d'abord l'image de chaque chiffre dans cette "
                    "police, puis la garde pour les dessins suivants. D'autres préparatifs "
                    "existent, comme le premier dégradé dessiné par l'application. Une mesure "
                    "sérieuse met donc le premier passage à part, ou s'appuie sur une médiane, "
                    "qu'une seule valeur isolée ne déplace pas."
                    "<br><br><i>Essai</i> : revenir à l'étape précédente, puis à celle-ci. Le "
                    "premier passage coûte maintenant autant que les suivants : la police est déjà "
                    "prête."
                ),
                run=self.compareFirstPass,
                codeSource=(self.drawLabels, self.compareFirstPass),
                references=[("QPainter.drawText", qt_doc_url("QtGui", "QPainter", "drawText"))],
            ),
            QStepWalkthrough.Step(
                title="Un rapport : un appel par étoile, ou un seul",
                explanation=(
                    "Une durée dépend de l'ordinateur, de sa charge, de l'instant. Pour comparer "
                    "deux dessins, on mesure les deux, puis on divise : le <b>rapport</b> dit "
                    "combien de fois l'un coûte plus que l'autre. Il change bien moins d'un "
                    "ordinateur à l'autre que les durées."
                    "<br><br>Ici, les mêmes étoiles, de deux façons : 5000 appels de "
                    "<code>drawPoint()</code>, ou un seul appel de <code>drawPoints()</code>, "
                    "qui reçoit toute la liste (notion 1.2). Le dessin d'un point est minuscule. "
                    "Chaque appel d'une méthode du peintre depuis Python a aussi un petit coût "
                    "fixe, une fraction de microseconde (un millionième de seconde). Pour 5000 "
                    "points, ces coûts fixes l'emportent : le rapport attendu est de quelques "
                    "fois, de deux à six selon la machine et sa charge. Pour des dessins plus "
                    "gros, l'écart disparaît : mesuré pour ce guide, <code>drawLines()</code> "
                    "(notion 1.2) ne gagne presque rien sur 1000 appels de "
                    "<code>drawLine()</code>."
                    "<br><br><code>medianDuration()</code> mesure tout le premier dessin, puis "
                    "tout le second. Si la charge de l'ordinateur change entre les deux, le "
                    "rapport en est faussé. Quand un rapport surprend, on mesure les deux tour à "
                    "tour, plusieurs fois."
                ),
                run=self.compareStarDrawings,
                codeSource=(self.drawStarsAtOnce, self.compareStarDrawings),
                references=[("QPainter.drawPoints", qt_doc_url("QtGui", "QPainter", "drawPoints"))],
            ),
            QStepWalkthrough.Step(
                title="Le format de la surface",
                explanation=(
                    "Une <code>QImage</code> range ses pixels dans un <b>format</b>, choisi à sa "
                    "création. Le guide a toujours employé <code>Format_ARGB32</code> : chaque "
                    "pixel garde son rouge, son vert, son bleu et son alpha, tels quels. Le format "
                    "<code>Format_ARGB32_Premultiplied</code> garde les mêmes quatre nombres, mais "
                    "chaque composante y est déjà multipliée par l'alpha : un rouge à demi "
                    "transparent, (255, 0, 0) d'alpha 128, y est rangé (128, 0, 0) d'alpha 128. "
                    "Le peintre fait ses mélanges dans ce format prémultiplié. Sur une surface "
                    "<code>Format_ARGB32</code>, il convertit donc chaque pixel qu'il touche, à "
                    "l'aller puis au retour. Pour une couleur opaque, l'image affichée est la "
                    "même ; <code>pixelColor()</code> rend toujours la vraie couleur (notion 4.3). "
                    "Aucun format n'est imposé : on le choisit à la création de l'image. Le guide "
                    "a pris le plus simple à lire pixel par pixel."
                    "<br><br><code>drawNetwork()</code> relie les 201 premières étoiles par 200 "
                    "segments anticrénelés : <code>zip()</code> associe chaque étoile à la "
                    "suivante. Le même réseau est mesuré sur deux surfaces neuves, une par "
                    "format. Le rapport attendu est de plusieurs fois : de cinq à dix sur la "
                    "machine où ce guide a été écrit. D'autres dessins, mesurés pour ce guide, "
                    "gagnent autrement : des rectangles opaques, environ quatre fois ; des "
                    "rectangles translucides, à peine ; une image posée par "
                    "<code>drawImage()</code>, peu si elle-même est en <code>Format_ARGB32</code>, "
                    "beaucoup si elle est prémultipliée. Des points isolés y sont même un peu plus "
                    "lents : l'étape « À vous » le montre. Un rapport se mesure pour chaque "
                    "dessin, il ne se devine pas."
                    "<br><br>La suite du chapitre dessine donc sur des surfaces "
                    "<code>Format_ARGB32_Premultiplied</code>. Les chapitres précédents gardent "
                    "<code>Format_ARGB32</code> : leurs dessins sont assez petits pour que cela "
                    "ne compte pas."
                    "<br><br><i>Pour l'exemple</i> : le réseau est aussi dessiné une fois sur "
                    "l'image du canevas, pour le voir."
                ),
                run=self.compareFormats,
                codeSource=(self.drawNetwork, self.compareFormats),
                references=[
                    ("QImage.Format", qt_doc_url("QtGui", "QImage", "Format")),
                    ("QImage", qt_doc_url("QtGui", "QImage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : mesurer",
                explanation=(
                    "Quatre contrôles paraissent sous le canevas. Comme dans tout le guide, ils "
                    "existent depuis la création de la page ; <code>connectControls()</code> les "
                    "relie au slot <code>remeasure()</code>."
                    "<ul>"
                    "<li>une liste déroulante (<code>QComboBox</code>), "
                    "<code>drawingCombo</code>, choisit le dessin mesuré : les étoiles une à une "
                    "(le départ), les étoiles d'un seul appel, le réseau de segments ou les "
                    "numéros. Chaque choix porte une valeur, ici la méthode qui dessine, donnée "
                    "avec son texte à la création de la liste (<code>addItem(texte, "
                    "valeur)</code>), comme les couleurs de la notion 1.3 ; "
                    "<code>currentData()</code> la rend ;</li>"
                    "<li>une case à cocher (<code>QCheckBox</code>), "
                    "<code>premultipliedCheck</code>, cochée au départ, choisit une surface "
                    "<code>Format_ARGB32_Premultiplied</code> ; décochée, "
                    "<code>Format_ARGB32</code> ;</li>"
                    "<li>un sélecteur numérique (<code>QSlider</code>), "
                    "<code>repeatsSlider</code>, règle le nombre de répétitions, de 1 à 21, et "
                    "part de 11 ;</li>"
                    "<li>un bouton (<code>QPushButton</code>), <code>remeasureButton</code>, "
                    "« Mesurer encore », refait la même mesure : son signal <code>clicked</code> "
                    "est émis à chaque clic.</li>"
                    "</ul>"
                    "Le slot lit les contrôles, puis appelle <code>measureDrawing()</code>. "
                    "Celle-ci crée une surface neuve du format choisi, la mesure par "
                    "<code>medianDuration()</code>, y dessine une fois pour la montrer, puis "
                    "affiche la médiane. Le paramètre <code>imageFormat</code> est annoté "
                    "<code>QImage.Format</code>, le type des formats."
                    "<br><br>Essayer une répétition, puis cliquer plusieurs fois sur « Mesurer "
                    "encore » : la durée saute. Avec 21 répétitions, elle bouge à peine. Puis "
                    "comparer les quatre dessins sur les deux formats : le réseau anticrénelé "
                    "est celui que le format change le plus. Les étoiles, elles, sont même un peu "
                    "plus lentes sur la surface prémultipliée : un rapport se mesure pour chaque "
                    "dessin, il ne se devine pas."
                ),
                run=self._exploreMeasure,
                codeSource=(self.connectControls, self.remeasure, self.measureDrawing),
                references=[
                    ("QImage.Format", qt_doc_url("QtGui", "QImage", "Format")),
                    ("QComboBox.currentData", qt_doc_url("QtWidgets", "QComboBox", "currentData")),
                ],
            ),
        ]
