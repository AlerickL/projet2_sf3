"""Notion 3.5 : mesurer le retard et la charge de l'application du trafic, puis réduire le coût du calcul et du dessin.

La page assemble l'application du trafic comme la fenêtre des balles et
celle du trafic, lit les mesures du dernier instantané sur un minuteur, puis les met à
l'épreuve : un pas écrit en Python pur, le même pas vectorisé, une vitesse
que le moteur ne suit plus, un dessin case par case, puis le dessin de la
vue de l'exemple, par une `QImage`. Le code du sujet est le source réel de
l'exemple `edustem.pyside6.simulab.examples.traffic`.

Étapes couvertes : récapitulatif, l'application du trafic ; les mesures d'un
instantané et de la livraison, lues sur un minuteur ; `Detail.Extended` ;
le coût d'une mesure affichée, la taille fixe et le minuteur ; le verrou global de
Python, un pas en Python pur puis vectorisé ; le retard ; le dessin case par
case ; le dessin par une `QImage` indexée. L'étape « À vous » fait choisir
la route, le pas et la vitesse.

Code propre à la notion, au niveau du module : `LoopTraffic`, le pas en
Python pur, et `QSlowDiagramView`, une vue lente exprès.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` arrête et détruit le
minuteur des mesures, débranche le panneau, remet
son contenu au défaut, arrête et détruit les moteurs, retire la vue lente et
remplace la vue par une vue neuve, créée par la méthode montrée
`createView()`.

Chaque étape est une méthode de `QTopicMeasuresTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from typing import override

import numpy as np
from PySide6.QtCore import QRectF, QTimer, Slot
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Snapshot
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.q_traffic_window import QTrafficWindow
from ...simulab.examples.traffic.traffic import Traffic, TrafficParameters, TrafficState
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ...widgets.q_measure_label import QMeasureLabel
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.private_members import private_member
from ..common.q_control_panel import QControlPanel
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram


class LoopTraffic(Traffic):
    """Lente exprès : le pas traite les voitures une à une, par une boucle Python."""

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        """Rend les vitesses du pas suivant, par les règles 1 à 3, voiture par voiture.

        Reçoit trois tableaux de forme (n,) : les vitesses et les cases libres,
        entiers, puis un booléen par voiture. Rend un tableau neuf de forme
        (n,), entiers. Le résultat est celui de `Traffic.nextSpeeds`.
        """
        result = np.empty_like(speeds)
        maxSpeed = self.parameters().maxSpeed  # lue une fois, hors de la boucle
        for car in range(len(speeds)):
            # 1. accélérer, jusqu'à la vitesse maximale
            speed = min(int(speeds[car]) + 1, maxSpeed)
            # 2. freiner : jamais plus de cases que les cases libres devant
            speed = min(speed, int(gaps[car]))
            # 3. ralentir au hasard, si la voiture roule
            if dawdle[car] and speed > 0:
                speed -= 1
            result[car] = speed
        return result


class QSlowDiagramView(QTrafficView):
    """Lente exprès : la vue de l'exemple, son diagramme espace-temps case par case."""

    @override
    def paintState(self, painter: QPainter, state: TrafficState) -> None:
        """Dessine l'historique, un fillRect() par voiture et par rang."""
        colors = self.SpeedColors
        last = len(colors) - 1
        cellWidth = self.width() / state.roadLength
        rowHeight = self.height() / len(state.history)
        # la lenteur : deux boucles Python, un appel de dessin par voiture et par rang
        for row, speeds in enumerate(state.orderedHistory().tolist()):
            for cell, speed in enumerate(speeds):
                if speed >= 0:
                    cellRect = QRectF(
                        cell * cellWidth, row * rowHeight, cellWidth, rowHeight
                    )
                    painter.fillRect(
                        cellRect, colors[min(speed * last // state.maxSpeed, last)]
                    )


class QTopicMeasuresTab(QWidget):
    """Onglet de la notion 3.5 : le retard et la charge, mesurés puis réduits.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur du trafic, créé par le récapitulatif et remplacé
            par `useSimulation`, ou None avant lui.
        view: La vue de l'exemple, créée par `createView` ; remplacée par
            une vue neuve à chaque rejeu.
        slowView: La vue lente, créée par l'étape « Le dessin lent » ; None
            avant elle, et de nouveau après l'étape du remède, qui la détruit.
        measureTimer: Le minuteur qui lit les mesures, créé par
            `connectMeasures`, ou None avant lui.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        applicationRow: Le layout qui range la vue et le panneau côte à côte.
        readout: La lecture sous la vue (outil présenté en 1.1).
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        roadCombo, stepCombo, speedCombo: Les trois listes de l'étape
            « À vous ».
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Mesurer : retard et charge"
    TabToolTip = "Les mesures de l'instantané et du panneau, le verrou global de Python, le dessin par QImage"
    RecommendedPanelWidth = 720
    Objective = (
        "Reconnaître un moteur qui ne suit pas et une interface trop chargée par les mesures, "
        "comprendre le rôle du verrou global de Python, puis réduire le coût du calcul et du dessin."
    )
    KeyConcepts = [
        "Chaque instantané porte les mesures du fil du moteur ; le moteur mesure lui-même la livraison, "
        "dans le fil de l'interface.",
        "La charge d'un fil est la part de son temps passée à travailler.",
        "Une mesure affichée se lit sur un minuteur, quelques fois par seconde, dans une étiquette de taille "
        "fixe : un texte changé à chaque instantané fait refaire la mise en page et le dessin.",
        "Un seul fil exécute du Python à la fois : un pas en Python pur qui sature son fil peut figer "
        "l'interface, même s'il a son propre fil.",
        "numpy traite tout un tableau d'un coup : le pas passe bien moins de temps en Python, et numpy "
        "relâche le verrou pendant certains calculs.",
        "Le retard : le moteur abandonne les pas entiers qu'un tic n'a pas le temps de calculer.",
        "Les mesures dépendent de la machine : on mesure sur celle où l'application tournera.",
        "Un dessin élément par élément coûte cher : la mesure le montre, contre le dessin par image "
        "de la notion 3.1.",
    ]
    KeyApis = [
        "Snapshot.stepsPerSecond", "Snapshot.lagging", "Snapshot.computeLoad", "Snapshot.copyLoad",
        "QSimulationEngine.deliveryRate", "QSimulationEngine.deliveryLoad", "QSimulationEngine.droppedTime",
        "QSimulationControlPanel.Detail", "QSimulationControlPanel.setDetail",
        "QSimulationControlPanel.setHighLoadThreshold", "Traffic.nextSpeeds", "QTrafficView",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None
        self.slowView: QSlowDiagramView | None = None
        self.measureTimer: QTimer | None = None

        self.createView()
        self.createPanel()
        self.readout = QReadoutLabel()
        # The controls of the « À vous » step: created once, hidden, connected by connectControls().
        self.controls = QControlPanel()
        self.roadCombo = self.controls.addComboBox("Route", [
            ("400 cases, 80 voitures", (400, 80)), ("2 000 cases, 1 000 voitures", (2000, 1000)),
            ("4 000 cases, 2 000 voitures", (4000, 2000)),
        ])
        self.stepCombo = self.controls.addComboBox("Pas", [
            ("numpy : Traffic", "numpy"), ("Python pur : LoopTraffic", "python"),
        ])
        self.speedCombo = self.controls.addComboBox("Vitesse", [
            ("×1", 1.0), ("×10", 10.0), ("×60", 60.0), ("×250", 250.0), ("×1000", 1000.0), ("×5000", 5000.0),
            ("×20000", 20000.0),
        ], currentIndex=2)

        # Side by side, as in the window of the example: the view takes the free space.
        self.applicationRow = QHBoxLayout()
        self.applicationRow.addWidget(self.view, 1)
        self.applicationRow.addWidget(self.panel)
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.applicationRow, 1)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.controls)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Arrête le minuteur, débranche le panneau, arrête les moteurs, retire la vue lente, remplace la vue.

        Vide ensuite la lecture.
        """
        self.controls.resetControls()
        if self.measureTimer is not None:
            self.measureTimer.stop()
            self.measureTimer.deleteLater()
            self.measureTimer = None
        self.panel.setEngine(None)
        self.panel.setView(None)
        self.panel.setDetail(QSimulationControlPanel.Detail.Partial)
        shutDownEngines(self)
        self.engine = None
        if self.slowView is not None:
            self.applicationRow.removeWidget(self.slowView)
            self.slowView.setParent(None)
            self.slowView.deleteLater()
            self.slowView = None
        oldView = self.view
        self.createView()
        self.applicationRow.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createView(self) -> None:
        """Crée la vue du trafic, vide (notion 3.1)."""
        self.view = QTrafficView()

    def createPanel(self) -> None:
        """Crée le panneau de commande, sans moteur : il reste inactif (notion 1.3)."""
        self.panel = QSimulationControlPanel()

    def setUpTraffic(self) -> None:
        """Crée le moteur du trafic, puis branche la vue et le panneau.

        Fait ensuite compter les images. Le tic est celui que propose le trafic.
        """
        self.engine = QSimulationEngine(Traffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)

    def connectMeasures(self) -> None:
        """Lit les mesures sur un minuteur, cinq fois par seconde."""
        self.measureTimer = QTimer(self)
        self.measureTimer.setInterval(200)
        self.measureTimer.timeout.connect(self.showMeasures)
        self.measureTimer.start()

    @Slot()
    def showMeasures(self) -> None:
        """Écrit les mesures du fil du moteur, puis celles de la livraison.

        Les mesures du fil du moteur sont portées par le dernier instantané.
        """
        snapshot = self.engine.lastSnapshot()
        if snapshot is None:
            return
        self.readout.setText(
            f"Fil du moteur : stepsPerSecond -> {snapshot.stepsPerSecond:.0f}, "
            f"lagging -> {snapshot.lagging}, "
            f"computeLoad -> {snapshot.computeLoad:.2f}, "
            f"copyLoad -> {snapshot.copyLoad:.2f}\n"
            "Fil de l'interface : "
            f"self.engine.deliveryRate() -> {self.engine.deliveryRate():.0f}, "
            f"self.engine.deliveryLoad() -> {self.engine.deliveryLoad():.2f}")

    def showEverything(self) -> None:
        """Montre tous les blocs du panneau."""
        self.panel.setDetail(QSimulationControlPanel.Detail.Extended)

    def _labelCostOnly(self) -> None:
        """Des mesures et une règle : rien ne s'exécute."""

    def useSimulation(self, simulation: Traffic) -> None:
        """Arrête et détruit le moteur, puis en crée un neuf sur *simulation*.

        Le moteur neuf est branché comme avant, au tic que propose la simulation.
        """
        self.engine.shutdown()
        self.engine.deleteLater()
        self.engine = QSimulationEngine(simulation, self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)

    def runLoopTraffic(self) -> None:
        """Fait tourner le pas en Python pur : grande route, mille voitures, à ×500."""
        self.useSimulation(LoopTraffic(TrafficParameters(count=1000, roadLength=2000)))
        self.engine.setSpeed(500.0)
        self.engine.start()

    def runVectorTraffic(self) -> None:
        """Fait tourner le pas vectorisé de l'exemple : même route, même vitesse."""
        self.useSimulation(Traffic(TrafficParameters(count=1000, roadLength=2000)))
        self.engine.setSpeed(500.0)
        self.engine.start()

    def overloadEngine(self) -> None:
        """Demande au pas vectorisé une vitesse qu'il ne suit plus."""
        self.engine.setSpeed(5000.0)

    def drawCellByCell(self) -> None:
        """Remplace la vue de l'exemple par la vue lente : route par défaut, à ×60."""
        self.useSimulation(Traffic())
        self.slowView = QSlowDiagramView()
        self.engine.snapshotReady.connect(self.slowView.showSnapshot)
        self.panel.setView(self.slowView)
        self.view.hide()
        self.applicationRow.insertWidget(0, self.slowView, 1)
        self.engine.setSpeed(60.0)
        self.engine.start()

    def drawWithImage(self) -> None:
        """Remet la vue de l'exemple, confiée au panneau, puis détruit la vue lente.

        Même moteur, même vitesse.
        """
        self.view.show()
        self.panel.setView(self.view)
        self.slowView.deleteLater()
        self.slowView = None

    def connectControls(self) -> None:
        """Relie les trois listes au slot qui refait le moteur."""
        self.roadCombo.currentIndexChanged.connect(self.applyLoad)
        self.stepCombo.currentIndexChanged.connect(self.applyLoad)
        self.speedCombo.currentIndexChanged.connect(self.applyLoad)

    @Slot()
    def applyLoad(self) -> None:
        """Refait le moteur sur la route, le pas et la vitesse choisis.

        Le démarre ensuite.
        """
        roadLength, count = self.roadCombo.currentData()
        parameters = TrafficParameters(count=count, roadLength=roadLength)
        if self.stepCombo.currentData() == "python":
            simulation = LoopTraffic(parameters)
        else:
            simulation = Traffic(parameters)
        self.useSimulation(simulation)
        self.engine.setSpeed(self.speedCombo.currentData())
        self.engine.start()

    def _exploreLoads(self) -> None:
        """Connecte les listes, puis les révèle."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Panel = QSimulationControlPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : l'application du trafic",
                explanation=(
                    "Rien de nouveau : l'application du trafic, assemblée sur la page comme la "
                    "fenêtre des balles (notion 2.3) et celle du trafic (notion 3.1)."
                    "<ul>"
                    "<li>La vue de l'exemple, créée avec la page par <code>createView()</code>, et le "
                    "panneau de commande, par <code>createPanel()</code>, sans moteur ;</li>"
                    "<li>le moteur, sur la route par défaut de <code>Traffic()</code> : 400 cases, "
                    "80 voitures ;</li>"
                    "<li>la vue branchée sur la livraison dans la méthode qui construit le moteur "
                    "(règle du branchement, notion 1.2), le panneau branché sur le moteur, et le "
                    "compte des images par <code>setView()</code> (notion 2.3) ;</li>"
                    "<li>le tic que propose le trafic, 60 Hz, un pas par seconde à ×1 ; la livraison garde son défaut, "
                    "16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Le moteur est arrêté."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QTrafficWindow", edustem_doc_url(QTrafficWindow))],
            ),
            QStepWalkthrough.Step(
                title="Les mesures d'un instantané",
                explanation=(
                    "Chaque instantané porte quatre mesures du fil du moteur :"
                    "<ul>"
                    "<li><code>stepsPerSecond</code> : les pas calculés par seconde ;</li>"
                    "<li><code>lagging</code> : vrai si le dernier tic n'a pas pu calculer tous les "
                    "pas dus, le <b>retard</b> ;</li>"
                    "<li><code>computeLoad</code> : la part du temps du fil du moteur passée à "
                    "calculer, de 0 à 1 ;</li>"
                    "<li><code>copyLoad</code> : la part passée à copier l'état, dans "
                    "<code>frozenState()</code>.</li>"
                    "</ul>"
                    "Le champ <code>lagging</code> porte sur le dernier tic. Les trois autres portent "
                    "sur la dernière fenêtre de mesure, une demi-seconde. Avant la première mesure, "
                    "les quatre valent 0, ou <code>False</code> pour <code>lagging</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "La <b>charge</b> d'un fil est la somme de ses parts : le temps passé à "
                    "travailler, rapporté au temps écoulé. Le fil de l'interface a ses propres "
                    "mesures, que l'instantané ne peut pas porter. Le moteur les prend lui-même, "
                    "dans le fil de l'interface. La méthode <code>deliveryRate()</code> rend les "
                    "instantanés livrés par seconde, et <code>deliveryLoad()</code> la part du temps "
                    "passée dans les slots de <code>snapshotReady</code>, de 0 à 1."
                    "<br><br>La méthode <code>connectMeasures()</code> lit les deux groupes sur un "
                    "minuteur, comme la barre d'état de la fenêtre des balles (notion 2.3). Le "
                    "minuteur <code>self.measureTimer</code>, un <code>QTimer</code> enfant de la "
                    "page, émet <code>timeout</code> toutes les 200 ms. Le slot "
                    "<code>showMeasures()</code> lit alors le dernier instantané, par "
                    "<code>lastSnapshot()</code>, puis écrit les deux groupes dans la lecture ; "
                    "avant la première livraison, il ne fait rien. La page démarre son minuteur à "
                    "l'étape même, sans <code>showEvent()</code> : quand on quitte la notion, ce "
                    "guide met le moteur en pause, et le texte, inchangé, ne coûte plus rien. Dans "
                    "votre panneau, ne faites pas ainsi : démarrez le minuteur dans "
                    "<code>showEvent()</code>, arrêtez-le dans <code>hideEvent()</code>, et écrivez "
                    "dans un <code>QMeasureLabel</code>, comme la fenêtre des balles (notion 2.3). La "
                    "lecture, elle, reste l'outil du guide, une étiquette ordinaire. Cinq lectures par seconde "
                    "suffisent : une mesure écrite à chaque livraison coûterait cher, pour un nombre "
                    "que personne n'a le temps de lire (étape « Une mesure affichée : taille fixe et "
                    "minuteur »). Le diagramme montre une troisième mesure du moteur, "
                    "<code>droppedTime()</code>, le temps simulé qu'il n'a pas pu calculer : l'étape "
                    "« Un moteur qui ne suit pas » la présente."
                    "<br><br>Chaque charge est une part de la barre <b>Load</b> du panneau "
                    "(notion 1.3) :"
                    "<ul>"
                    "<li><code>computeLoad</code> donne la part <b>Compute</b> ;</li>"
                    "<li><code>copyLoad</code>, la part <b>Copy</b> ;</li>"
                    "<li><code>deliveryLoad()</code>, la part <b>Slots</b> ;</li>"
                    "<li>la part <b>Drawing</b> ne vient pas du moteur : le panneau la tire de la "
                    "durée des images que la vue lui annonce, depuis <code>setView()</code> "
                    "(notion 2.3) ;</li>"
                    "<li>la part <b>Other</b> non plus : c'est le temps de processeur de tout le fil "
                    "de l'interface, moins <b>Slots</b> et <b>Drawing</b>. Elle compte la mise en "
                    "page, le dessin des autres widgets et le reste de l'application, et reste à 0 "
                    "les deux premières secondes d'une marche, le temps d'une première mesure. "
                    "Après une pause de moins de 4 s, la mesure est déjà là.</li>"
                    "</ul>"
                    "Le champ <code>lagging</code> reste faux dans deux cas : au tic le plus rapide, "
                    "qui fait un pas par tic sans rien devoir, et en flux synchrone, qui fait aussi "
                    "un pas par tic. Le retard se lit alors sur la vitesse effective du panneau "
                    "(<b>Effective speed</b>)."
                    "<br><br><i>Essai</i> : <b>Start</b>, puis ×10 dans le panneau (<b>Speed</b>). "
                    "Le champ <code>stepsPerSecond</code> avoisine 10, comme "
                    "<code>deliveryRate()</code> : "
                    "en flux tiré, un instantané ne part que s'il y a un pas neuf, et au plus un par "
                    "période de livraison. Les charges restent près de 0."
                ),
                run=self.connectMeasures,
                codeSource=(self.connectMeasures, self.showMeasures),
                diagram=uml_diagram("snapshot-measures"),
                references=[
                    ("Snapshot.computeLoad", edustem_doc_url(Snapshot, "computeLoad")),
                    ("QSimulationEngine.deliveryLoad", edustem_doc_url(QSimulationEngine, "deliveryLoad")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La barre Load et Detail.Extended",
                explanation=(
                    "La barre <b>Load</b> est déjà là au niveau par défaut, "
                    "<code>Detail.Partial</code> (notion 1.3). Ses parts <b>Compute</b> et "
                    "<b>Copy</b> sont la charge du fil du moteur ; <b>Slots</b>, <b>Drawing</b> et "
                    "<b>Other</b>, celle du fil de l'interface. Le pourcentage, à droite, est le total "
                    "des deux fils ; l'infobulle de la barre donne le total de chacun."
                    + QStepWalkthrough.DiagramMarker +
                    "La pastille ronde, à côté de la barre, dit le niveau de la charge. Elle compare "
                    "le total des deux fils à deux seuils :"
                    "<ul>"
                    "<li>verte, normal ;</li>"
                    "<li>orange, élevé, dès 70 %, le seuil que marque un repère sur la barre ;</li>"
                    "<li>rouge, saturé, dès 95 %, ou dès que le moteur prend du retard (étape "
                    "« Un moteur qui ne suit pas »).</li>"
                    "</ul>"
                    "La méthode <code>setHighLoadThreshold()</code> change le seuil élevé. Elle "
                    "reçoit une fraction, de 0 à 1 : <code>0.7</code> par défaut. Au tic le plus "
                    "rapide, la pastille ne compare que la part de l'interface, <b>Slots</b>, "
                    "<b>Drawing</b> et <b>Other</b>, aux mêmes seuils. Le moteur y prend par choix tout le temps "
                    "que l'interface lui laisse : un total élevé n'y signale aucun problème. "
                    "Au-dessus du niveau normal, le contour de la barre prend la couleur de la "
                    "pastille."
                    "<br><br>La méthode <code>setDetail(Detail.Extended)</code> montre tous les "
                    "blocs. S'y ajoutent :"
                    "<ul>"
                    "<li>les cadences (<b>Steps/s</b>, <b>Snapshots/s</b>, <b>Frames/s</b>) : les "
                    "pas par seconde, avec ceux qu'on attend de la vitesse demandée "
                    "(<b>expected</b>), les instantanés livrés et les images dessinées ;</li>"
                    "<li>la configuration du moteur : le flux, le fil, le pas de temps, "
                    "l'écran ;</li>"
                    "<li>la trace d'une erreur, sous le bandeau (notion 3.6) ;</li>"
                    "<li>les listes <b>Tick</b> et <b>Delivery</b>, sous la vitesse : les périodes du "
                    "tic et de la livraison, modifiables (notion 3.4).</li>"
                    "</ul>"
                    "Sous la barre, les cadences et la configuration se lisent par pages de trois. "
                    "Des pastilles mènent d'une page à l'autre. Quand la place le permet, les pages "
                    "se suivent plutôt toutes : l'une sous l'autre si le panneau est en colonne et "
                    "assez haut, en colonnes s'il est en bande et assez large. "
                    "Revenir au défaut : <code>setDetail(QSimulationControlPanel.Detail.Partial)"
                    "</code>."
                ),
                run=self.showEverything,
                diagram=uml_diagram("panel-detail"),
                references=[
                    ("QSimulationControlPanel.setDetail", edustem_doc_url(Panel, "setDetail")),
                    ("QSimulationControlPanel.setHighLoadThreshold",
                     edustem_doc_url(Panel, "setHighLoadThreshold")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Une mesure affichée : taille fixe et minuteur",
                explanation=(
                    "Une mesure affichée coûte au fil de l'interface, et ce coût tombe surtout dans "
                    "la part <b>Other</b>. Un <code>QLabel</code> ordinaire prend la taille de son "
                    "texte. Quand ce texte change, l'étiquette demande une nouvelle mise en page à "
                    "son parent, et la demande remonte de parent en parent. Dans Simulab, "
                    "l'application à onglets du chapitre 4, sans la protection décrite plus bas, "
                    "elle atteint le <code>QTabWidget</code>, "
                    "le widget de Qt qui range les pages dans des onglets : il redessine alors tout "
                    "l'onglet, puis l'image part à l'écran. Le slot qui a écrit le texte n'en paie "
                    "presque rien : la mise en page et le dessin viennent plus tard, dans la boucle "
                    "d'événements. Ils ne comptent donc pas dans <b>Slots</b>, mais dans "
                    "<b>Other</b>."
                    "<br><br>Mesuré sur la machine de mise au point, Simulab en plein écran, sans "
                    "cette protection : un seul <code>QLabel</code> changé à chaque instantané "
                    "coûtait environ 7 ms par "
                    "changement. À une soixantaine d'instantanés par seconde, c'est près de 40 % "
                    "d'un cœur, pour un nombre que personne n'a le temps de lire. Deux remèdes, "
                    "ensemble :"
                    "<ul>"
                    "<li><b>une taille fixe.</b> Un <code>QMeasureLabel</code> (notion 2.3) a une "
                    "taille minimale égale à sa taille maximale, réglée sur son gabarit. Qt ne "
                    "demande alors aucune mise en page quand le texte change : seule l'étiquette se "
                    "redessine. Dans un banc de mesure, soixante changements par seconde dans un "
                    "onglet en plein écran, le fil de l'interface passe de 87 % de son temps avec un "
                    "<code>QLabel</code> à 9 % avec un <code>QMeasureLabel</code>. Une largeur "
                    "minimale seule ne suffit pas, ni une politique de taille <code>Fixed</code> : "
                    "la politique empêche le layout d'étirer l'étiquette, mais sa taille conseillée "
                    "suit encore le texte, et la demande remonte. Le fil reste alors à 89 % et "
                    "79 %. Seules une taille minimale et une taille maximale égales l'arrêtent ;</li>"
                    "<li><b>un minuteur.</b> Même de taille fixe, une étiquette changée à chaque "
                    "instantané se redessine à chaque instantané. Lue quatre à dix fois par seconde "
                    "dans <code>lastSnapshot()</code>, comme la barre d'état des fenêtres d'exemple, "
                    "elle ne coûte presque plus rien.</li>"
                    "</ul>"
                    "Simulab suit la même règle pour ses propres étiquettes. Le temps simulé et le "
                    "nombre de pas du panneau de commande, et le temps de la barre d'état de Simulab, "
                    "sont des <code>QMeasureLabel</code> lus quatre fois par seconde. Ses onglets "
                    "arrêtent aussi une demande de mise en page qui ne change aucune de leurs "
                    "tailles : une étiquette fautive y coûte moins, mais pas rien. Mesuré dans "
                    "Simulab, en plein écran, et non dans le banc : le panneau des balles, la vue "
                    "figée, un <code>QLabel</code> d'énergie forcé à changer à chaque instantané. Le "
                    "fil de l'interface y passait 81 % de son temps sans cette protection, 33 % avec "
                    "elle ; le même panneau, sans étiquette changée, 13 %."
                    "<br><br>Ce que montre la barre <b>Load</b>, dès lors : une part <b>Other</b> "
                    "élevée se cherche d'abord hors de la vue. Une étiquette changée à chaque "
                    "instantané, un graphique redessiné trop souvent, ou le plein écran lui-même : "
                    "peindre le fond et envoyer l'image à l'écran coûte environ 20 % d'un cœur à "
                    "soixante images par seconde, quel que soit le contenu. Les valeurs dépendent de "
                    "la machine ; les rapports restent."
                ),
                run=self._labelCostOnly,
                codeSource=(),
                references=[("QMeasureLabel", edustem_doc_url(QMeasureLabel))],
            ),
            QStepWalkthrough.Step(
                title="Un pas en Python pur : le verrou global",
                explanation=(
                    "La classe <code>LoopTraffic</code> est lente exprès. Elle hérite de "
                    "<code>Traffic</code> et redéfinit <code>nextSpeeds()</code>, le point "
                    "d'extension de l'exemple (notion 3.1). Ses règles sont les mêmes, et son "
                    "résultat aussi. Mais elle traite les voitures une à une, par une boucle Python, "
                    "là où l'exemple traite tout le tableau d'un coup. Elle lit la vitesse maximale "
                    "dans les paramètres en vigueur, <code>self.parameters().maxSpeed</code>, comme "
                    "l'exemple (notion 3.1), une seule fois, avant la boucle : la mesure ne compte "
                    "ainsi que la boucle elle-même."
                    "<br><br>La méthode <code>useSimulation(simulation)</code> remplace le moteur, "
                    "comme celle de la notion 3.4 : elle arrête l'ancien par <code>shutdown()</code>, "
                    "le détruit par <code>deleteLater()</code>, puis en crée un neuf. Celle-ci "
                    "refait les branchements du récapitulatif ; le moteur neuf prend le tic que propose "
                    "la simulation. La lecture des "
                    "mesures suit d'elle-même : son minuteur lit <code>self.engine</code>, le moteur "
                    "neuf. Le compte des images reste aussi "
                    "branché : il relie la vue au panneau, sans passer par le moteur."
                    "<br><br>La méthode <code>runLoopTraffic()</code> fait tourner "
                    "<code>LoopTraffic</code> sur une route de 2 000 cases et 1 000 voitures, à "
                    "×500. La boucle coûte en proportion du nombre de voitures. Sur cette route, hors "
                    "du moteur, un pas de <code>LoopTraffic</code> coûte de l'ordre de 1 ms, et celui "
                    "de <code>Traffic</code> de l'ordre de 0,1 ms : environ dix fois moins. Ce sont "
                    "les mesures de la machine de mise au point : les vôtres différeront, l'écart "
                    "restera. À ×500, la boucle demande donc au moins une demi-seconde de calcul par "
                    "seconde, et davantage dans le moteur, où la vue lui dispute le verrou : la "
                    "charge compte aussi le temps passé à attendre ce verrou (étape « Le même pas, "
                    "vectorisé »). La part <b>Compute</b> de la barre <b>Load</b> approche 100 %, et "
                    "le bandeau passe à <b>Lagging</b>, au moins par moments : le retard, que l'étape "
                    "« Un moteur qui ne suit pas » explique. Ce bandeau est un affichage du panneau, "
                    "tiré du champ <code>Snapshot.lagging</code>. Ce n'est pas un état de marche du moteur : "
                    "l'énumération <code>RunState</code> n'a que les états de marche Arrêté, En marche et Erreur "
                    "(notion 1.2). Si le bandeau reste à "
                    "<b>Running</b> sur votre machine, montez la vitesse dans le panneau, jusqu'à "
                    "×1000."
                    "<br><br>Le calcul a son propre fil, et pourtant l'interface peut se figer par "
                    "moments quand la charge du fil du moteur approche 100 % : la vue saccade, et "
                    "<b>Frames/s</b> chute. La cause est le <b>verrou global de Python</b> : un seul "
                    "fil exécute du code Python à la fois. Python fait alterner les fils, toutes les "
                    "5 ms environ. Pendant que la boucle tourne, le fil de l'interface perd donc une "
                    "part de son temps, et dessine moins souvent."
                ),
                run=self.runLoopTraffic,
                codeSource=(LoopTraffic, self.useSimulation, self.runLoopTraffic),
                references=[
                    ("Traffic.nextSpeeds", edustem_doc_url(Traffic, "nextSpeeds")),
                    ("QSimulationEngine.shutdown", edustem_doc_url(QSimulationEngine, "shutdown")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le même pas, vectorisé",
                explanation=(
                    "La même route, la même vitesse, mais le pas de l'exemple : la méthode "
                    "<code>Traffic.nextSpeeds()</code> traite tout le tableau d'un coup, par "
                    "<code>np.minimum()</code> et un masque (notion 3.1). numpy fait sa boucle en "
                    "C, hors de l'interpréteur Python."
                    "<br><br>Le gain a deux causes, dans cet ordre :"
                    "<ul>"
                    "<li>le pas est environ dix fois plus court : le fil du moteur passe dix fois "
                    "moins de temps en Python, et le fil de l'interface en récupère d'autant ;</li>"
                    "<li>numpy relâche le verrou pendant certains calculs sur de grands tableaux : "
                    "l'autre fil peut alors exécuter du Python en même temps, sur un autre "
                    "cœur, le temps de ce calcul.</li>"
                    "</ul>"
                    "Le second gain reste modeste ici. Sur 1 000 voitures, les calculs que numpy "
                    "fait sans le verrou sont courts, et le fil qui l'a relâché doit ensuite le "
                    "reprendre : il attend son tour."
                    "<br><br>Cette attente compte dans la charge. Une charge se mesure en "
                    "<b>temps mur</b> : le temps écoulé à l'horloge, du début à la fin du travail, "
                    "attente du verrou comprise. Ce n'est donc pas seulement le temps où le "
                    "processeur travaille pour ce fil. Le maximum de la barre, 100 %, vaut un cœur "
                    "du processeur : tant que les deux fils exécutent du Python, le verrou n'en "
                    "laisse qu'un travailler à la fois, et ils se partagent ce cœur. Deux sortes de "
                    "travail en sortent, le temps qu'elles durent : les calculs que numpy fait sans "
                    "le verrou, et le travail que Qt fait en C++, hors du code Python. Le total "
                    "affiché peut dépasser 100 %. L'excès mêle alors l'attente du verrou, signe que "
                    "les deux fils se disputent le cœur, et ce travail fait hors du verrou : la "
                    "barre ne les distingue pas. Elle met ses parts à l'échelle, en gardant leurs "
                    "proportions, et marque le maximum d'un trait. Ce trait du maximum est distinct "
                    "du repère du seuil élevé, à 70 %."
                    "<br><br>Mesuré sur la machine de mise au point, sur cette route et à cette "
                    "vitesse, en deux essais de 4 s, la charge affichée comparée au temps de "
                    "processeur des deux fils :"
                    "<ul>"
                    "<li>avec le pas vectorisé, un total affiché de 74 à 104 %, pour 76 à 89 % d'un "
                    "cœur de temps de processeur : sous un cœur, puisque les calculs relâchés sont "
                    "courts ;</li>"
                    "<li>avec le pas en Python pur de l'étape précédente, 129 à 132 % affichés, pour "
                    "104 à 114 % de temps de processeur. Le fil du moteur exécute alors du Python "
                    "presque sans arrêt. Le temps de processeur dépasse pourtant un cœur, par le "
                    "travail fait hors du verrou. Le reste de l'excès affiché, une vingtaine de "
                    "points, est de l'attente du verrou.</li>"
                    "</ul>"
                    "<br><br>Dans le panneau, la part <b>Compute</b> retombe, la pastille revient "
                    "au vert ou à l'orange, le bandeau revient à <b>Running</b>, la vue redevient "
                    "fluide, et <b>Frames/s</b> remonte vers la fréquence de l'écran. La charge du "
                    "calcul ne tombe pas à zéro : la vue qui dessine garde elle aussi le verrou une "
                    "partie du temps, et la charge mesurée compte cette attente. Les valeurs "
                    "exactes dépendent de la machine : on mesure sur celle où l'application "
                    "tournera."
                    "<br><br>Python 3.13 et 3.14 existent aussi en version sans verrou global "
                    "(« free-threaded », 3.13t et 3.14t), où deux fils exécutent du Python en même "
                    "temps. C'est une version à part, que chaque bibliothèque doit prendre en "
                    "charge ; ce guide emploie la version ordinaire."
                ),
                run=self.runVectorTraffic,
                references=[("Traffic.nextSpeeds", edustem_doc_url(Traffic, "nextSpeeds"))],
            ),
            QStepWalkthrough.Step(
                title="Un moteur qui ne suit pas : le retard",
                explanation=(
                    "À ×5000, chaque tic de 17 ms doit 85 pas. Hors du moteur, le pas vectorisé "
                    "en ferait autant ; dans le moteur, la vue lui dispute le verrou, et il plafonne "
                    "entre un millier et deux milliers et demi de pas par seconde sur la machine de "
                    "mise au point : quinze à quarante pas par tic. Le calcul d'un tic ne dépasse "
                    "pas la période du tic : il fait au moins un pas, puis s'arrête à l'échéance. "
                    "Les pas "
                    "qui n'y tiennent pas sont <b>abandonnés</b> : ils ne seront jamais calculés, et "
                    "le temps simulé prend du retard sur le temps demandé."
                    "<br><br>Sans retard, le moteur garde pour le tic suivant la fraction de pas "
                    "qui reste : rien ne se perd (notion 1.2). En retard, il ne garde que cette "
                    "fraction, et abandonne les pas entiers qu'il n'a pas eu le temps de faire. Sur "
                    "une machine plus rapide, si le bandeau ne passe pas à <b>Lagging</b>, la "
                    "liste « Vitesse » de l'étape « À vous » va plus loin."
                    "<br><br>Quatre signes du retard :"
                    "<ul>"
                    "<li>le bandeau du panneau passe à <b>Lagging</b> ;</li>"
                    "<li><code>lagging -> True</code> dans la lecture ;</li>"
                    "<li>la vitesse effective (<b>Effective speed</b>) reste bien sous ×5000, et "
                    "<b>Steps/s</b> sous les pas attendus ;</li>"
                    "<li>en marche, l'infobulle de la barre <b>Load</b> donne le temps simulé abandonné "
                    "depuis la réinitialisation (« Not computed »), même s'il vaut 0. À la pause, "
                    "la barre se vide, et la ligne avec elle. La méthode <code>droppedTime()</code> du "
                    "moteur le rend, en secondes ; une réinitialisation le remet à 0.</li>"
                    "</ul>"
                    "Les remèdes : baisser la vitesse ; alléger le pas ; ou allonger <code>dt</code>, "
                    "si le modèle le permet, pour faire moins de pas par seconde simulée. Un pas plus "
                    "long que la période du tic ne suffit pas à faire prendre du retard : un tic fait "
                    "toujours au moins un pas, puis s'arrête à la fin de sa période. Le retard naît "
                    "quand un tic doit plus de pas qu'il n'en peut faire dans sa période. Le pas "
                    "lourd de la notion 3.4, à ×6, ne devait jamais plus d'un pas par tic : pas de "
                    "retard."
                ),
                run=self.overloadEngine,
                references=[("Snapshot.lagging", edustem_doc_url(Snapshot, "lagging")),
                            ("QSimulationEngine.droppedTime", edustem_doc_url(QSimulationEngine, "droppedTime"))],
            ),
            QStepWalkthrough.Step(
                title="Le dessin lent : une case à la fois",
                explanation=(
                    "La classe <code>QSlowDiagramView</code> est lente exprès. Elle dérive de la vue "
                    "de l'exemple, <code>QTrafficView</code>, et ne redéfinit que "
                    "<code>paintState()</code>, comme <code>LoopTraffic</code> ne redéfinit que "
                    "<code>nextSpeeds()</code>. Elle hérite donc tout le reste : de la base "
                    "<code>QSimulationView</code>, l'instantané gardé, la mesure de chaque image et "
                    "<code>framePainted</code> (notion 2.2) ; de <code>QTrafficView</code>, le fond, "
                    "la politique de taille et les couleurs <code>SpeedColors</code> (notion 3.1). "
                    "Seul le dessin change."
                    + QStepWalkthrough.DiagramMarker +
                    "Sa méthode <code>paintState()</code> peint l'historique case par case, sur "
                    "toute la vue, sans l'anneau. Une case a pour largeur celle de la vue divisée "
                    "par le nombre de cases de la route, et pour hauteur celle de la vue divisée "
                    "par les rangs de l'historique. Deux boucles Python parcourent les rangs, puis "
                    "les cases de chaque rang, après <code>tolist()</code> ; le test "
                    "<code>speed &gt;= 0</code> saute les cases vides, -1, et chaque voiture reçoit "
                    "son propre <code>fillRect()</code>, de la couleur de sa vitesse rapportée à la "
                    "vitesse maximale."
                    "<br><br>Le calcul <code>min(speed * last // state.maxSpeed, last)</code> "
                    "est la règle des couleurs de la vue de l'exemple (notion 3.1, étape « Le "
                    "diagramme : une QImage sur l'historique »), appliquée à une seule vitesse, en Python."
                    "<br><br>La méthode <code>drawCellByCell()</code> refait le moteur, puis branche "
                    "la vue lente sur la livraison et la confie au panneau par "
                    "<code>setView()</code>, qui cesse de compter les images de la vue de "
                    "l'exemple (notion 2.3). Le branchement arrive à temps : aucun retour à la "
                    "boucle d'événements depuis la construction du moteur, dans "
                    "<code>useSimulation()</code>."
                    "<br><br>Sur la route par défaut, l'historique plein compte 120 000 cases, et "
                    "environ 24 000 voitures à dessiner, une fois les 300 rangs remplis : 5 s à ×60. La part <b>Drawing</b> de la barre "
                    "<b>Load</b> monte près du maximum, la pastille passe à l'orange ou au rouge, et "
                    "<b>Frames/s</b> tombe bien sous la fréquence de l'écran. Le dessin tient le "
                    "verrou global : le calcul en souffre aussi."
                    "<br><br><i>Pour l'exemple</i> : la route par défaut, à ×60. La vue lente est "
                    "insérée dans <code>self.applicationRow</code>, le <code>QHBoxLayout</code> de "
                    "la page qui range la vue et le panneau côte à côte. L'appel "
                    "<code>insertWidget(0, widget, 1)</code> la place en premier, à gauche du "
                    "panneau, étirée ; la vue de l'exemple, cachée, ne dessine plus."
                ),
                run=self.drawCellByCell,
                codeSource=(QSlowDiagramView, self.drawCellByCell),
                diagram=uml_diagram("view-slow"),
                references=[("QPainter.fillRect", qt_doc_url("QtGui", "QPainter", "fillRect"))],
            ),
            QStepWalkthrough.Step(
                title="Le remède : une QImage construite depuis numpy",
                explanation=(
                    "La méthode <code>drawWithImage()</code> remet la vue de l'exemple, sur le même "
                    "moteur : cachée depuis l'étape précédente, elle est restée branchée sur "
                    "<code>snapshotReady</code> par <code>useSimulation()</code>. Elle la montre, et la confie au panneau par <code>setView(self.view)</code> : le "
                    "panneau compte de nouveau ses images. Elle détruit ensuite la vue lente par "
                    "<code>deleteLater()</code>, comme un moteur remplacé, et remet "
                    "<code>self.slowView</code> à <code>None</code>. Le layout retire de lui-même un "
                    "widget détruit, et Qt défait ses connexions : la vue lente ne reçoit plus "
                    "<code>snapshotReady</code>. Seul le dessin change."
                    "<br><br>La vue de l'exemple dessine ainsi depuis la notion 3.1 (étape « Le "
                    "diagramme : une QImage sur l'historique ») : le code de "
                    "<code>__paintDiagram()</code> est rappelé ici. Tout l'historique tient dans "
                    "une seule image, un octet par case. L'image ne recopie pas le tableau, aucune "
                    "couleur ne se calcule case par case, et un seul <code>drawImage()</code> "
                    "dessine le tout. Qt traduit les octets en couleurs pendant le dessin, en C++. "
                    "La vue lente ne dessinait que le diagramme, avec un <code>fillRect()</code> par "
                    "voiture et par rang ; celle de l'exemple dessine aussi l'anneau, et coûte "
                    "pourtant bien moins.<br><br>"
                    "Dans le panneau, la part <b>Drawing</b> de la barre <b>Load</b> retombe "
                    "nettement, et <b>Frames/s</b> revient près de la fréquence de l'écran. Le coût "
                    "ne dépend presque pas du nombre de voitures, mais de la taille du widget."
                ),
                run=self.drawWithImage,
                codeSource=(private_member(QTrafficView, "paintDiagram"), self.drawWithImage),
                references=[
                    ("QImage.setColorTable", qt_doc_url("QtGui", "QImage", "setColorTable")),
                    ("QPainter.drawImage", qt_doc_url("QtGui", "QPainter", "drawImage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : charge et vitesse",
                explanation=(
                    "Trois listes déroulantes (<code>QComboBox</code>) choisissent la charge. "
                    "Chaque choix porte une valeur, que <code>currentData()</code> rend :"
                    "<ul>"
                    "<li>« Route » (<code>self.roadCombo</code>) : un couple (longueur, nombre de "
                    "voitures), <code>(400, 80)</code>, <code>(2000, 1000)</code> ou "
                    "<code>(4000, 2000)</code> ; le premier au départ ;</li>"
                    "<li>« Pas » (<code>self.stepCombo</code>) : <code>\"numpy\"</code> au "
                    "départ, ou <code>\"python\"</code> ;</li>"
                    "<li>« Vitesse » (<code>self.speedCombo</code>) : la vitesse, de ×1 à ×20000 ; "
                    "×60 au départ.</li>"
                    "</ul>"
                    "Les valeurs de départ sont celles du moteur de la page. À chaque choix, le slot "
                    "<code>applyLoad()</code> refait le moteur par <code>useSimulation()</code>, "
                    "règle la vitesse et le démarre."
                    "<br><br>Cherchez où le moteur décroche : le bandeau <b>Lagging</b>, la vitesse "
                    "effective sous la vitesse demandée. Comparez les deux pas sur chaque route, et "
                    "notez quand l'interface se fige. Sur une grande route, le pas en Python pur "
                    "décroche bien avant le pas vectorisé."
                ),
                run=self._exploreLoads,
                codeSource=(self.connectControls, self.applyLoad),
                references=[("QSimulationEngine.setSpeed", edustem_doc_url(QSimulationEngine, "setSpeed"))],
            ),
        ]
