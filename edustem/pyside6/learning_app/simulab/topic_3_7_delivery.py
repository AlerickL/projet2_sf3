"""Notion 3.7 : arrêter le moteur, le déboguer sans fil, reconnaître les pannes et relire le projet distribué.

La page assemble l'application du trafic comme la fenêtre des balles et
celle du trafic, suit l'annonce de l'arrêt dans un journal, arrête le
moteur pour de bon, puis le remplace par un moteur sans fil. Le code du
sujet est le source réel de `q_traffic_window.py` (`closeEvent()`) et de
`__main__.py` (`main()`), dans l'exemple
`edustem.pyside6.simulab.examples.traffic`.

Étapes couvertes : récapitulatif, l'application du trafic ;
`shutDownChanged` ; `shutdown()` et `isShutDown()` ; les commandes après
l'arrêt ; `closeEvent()` et l'arrêt automatique ; le mode sans fil ; le
tableau des pannes ; le bloc d'imports et les plans du projet. Pas d'étape
« À vous » : la notion lit du code et arrête le moteur pour de bon.

Le bloc d'imports de l'application paraît en texte, dans l'explication
(`_ImportsBlock`).

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, arrête
et détruit les moteurs, remplace la vue par une vue neuve, créée par la
méthode montrée `createView()`, et vide le journal.

Chaque étape est une méthode de `QTopicDeliveryTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QTextEdit, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Simulation
from ...simulab.examples.traffic.__main__ import main
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.q_traffic_window import QTrafficWindow
from ...simulab.examples.traffic.traffic import Traffic, TrafficParameters, TrafficState
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url, edustem_page_url, qt_doc_url
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The frequent failures: symptom, likely cause, correction, and the topic that shows them (plan T-150, 3.7).
_FailuresTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Symptôme</th><th>Cause probable</th><th>Correction</th><th>Notion</th></tr>"
    "<tr><td>La vue reste vide jusqu'au premier <b>Start</b>.</td><td>La vue est branchée après "
    "un retour à la boucle d'événements : l'instantané 0 est parti avant.</td><td>Brancher la vue "
    "dans la méthode qui construit le moteur, dans n'importe quel ordre ; sinon, lire "
    "<code>lastSnapshot()</code>.</td><td>2.2</td></tr>"
    "<tr><td>La vue reste vide, ou figée sur une ancienne image, pendant que le panneau avance."
    "</td><td><code>snapshotReady</code> n'est pas relié à la vue.</td>"
    "<td><code>engine.snapshotReady.connect(view.showSnapshot)</code></td><td>2.3</td></tr>"
    "<tr><td><b>Frames/s</b> reste à 0, et la part <b>Drawing</b> de la barre <b>Load</b> reste "
    "vide.</td><td>Le panneau ne compte pas les images de la vue.</td>"
    "<td><code>panel.setView(view)</code></td><td>2.3</td></tr>"
    "<tr><td>Même symptôme, avec une vue d'une autre bibliothèque, qui ne dérive pas de "
    "<code>QSimulationView</code>.</td><td><code>setView()</code> attend une "
    "<code>QSimulationView</code>.</td><td>Un signal de durée à la vue, relié à "
    "<code>panel.countFrame</code>.</td><td>2.3</td></tr>"
    "<tr><td>Le temps simulé ne suit pas la montre ; la vitesse est grisée, « Ignored at the "
    "fastest tick ».</td><td>La simulation ne propose pas de tic, et le tic garde le défaut "
    "absolu, la période 0.</td><td>Redéfinir <code>engineConfig()</code> dans la simulation, ou "
    "<code>setTickPeriod(…)</code></td><td>1.2, 2.1</td></tr>"
    "<tr><td>Panneau gris, « No engine ».</td><td>Le panneau n'a pas de moteur.</td>"
    "<td><code>QSimulationControlPanel(engine)</code> ou <code>setEngine(engine)</code></td>"
    "<td>1.3</td></tr>"
    "<tr><td><code>checkSimulation()</code> signale un tableau inscriptible.</td>"
    "<td><code>frozenState()</code> copie sans <code>frozenCopy()</code>.</td><td><code>frozenCopy()"
    "</code> pour chaque tableau.</td><td>1.1, 2.3</td></tr>"
    "<tr><td><code>reset()</code> ne rejoue pas la même trajectoire.</td><td>Le générateur est créé "
    "une seule fois.</td><td><code>np.random.default_rng(seed)</code> dans <code>reset()</code>."
    "</td><td>3.2</td></tr>"
    "<tr><td>Une action envoyée par <code>modify()</code> applique une autre valeur que "
    "prévu.</td><td>La fonction capture une "
    "variable locale réaffectée ensuite, par exemple dans une boucle.</td><td>Une fonction par "
    "valeur : la variable locale d'un slot, ou un paramètre.</td><td>3.3</td></tr>"
    "<tr><td>Une modification applique la dernière valeur demandée, pas celle du clic.</td><td>La "
    "fonction lit un attribut, <code>self.x</code>, au moment où elle s'exécute.</td><td>Copier "
    "l'attribut dans une variable locale du slot, et capturer celle-ci.</td><td>3.3</td></tr>"
    "<tr><td>Aucun symptôme sûr : une valeur incohérente, un plantage rare.</td><td>La fonction "
    "passée à <code>modify()</code> lit un widget, depuis le fil du moteur.</td><td>Lire le widget "
    "dans le slot, et ne passer que sa valeur.</td><td>3.3</td></tr>"
    "<tr><td>Le temps et le nombre de pas ne repartent pas de zéro après un changement du nombre de "
    "voitures.</td><td>Le champ <code>count</code> n'a pas la métadonnée <code>reset</code>.</td>"
    "<td><code>field(default=…, metadata={\"reset\": True})</code></td><td>2.1, 3.3</td></tr>"
    "<tr><td>Un paramètre changé ne change rien à l'écran, ou seulement après "
    "<b>Reset</b>.</td><td>La simulation garde une copie du paramètre, au lieu de relire "
    "<code>self.parameters()</code> ; <code>checkSimulation()</code> avec <code>changes</code> le "
    "signale.</td><td>Relire <code>self.parameters()</code> là où le paramètre sert.</td><td>2.1, "
    "3.2</td></tr>"
    "<tr><td><code>ValueError</code> à l'appel de <code>changeParameters()</code>.</td><td>Une valeur "
    "hors du domaine du champ, ou un nom de champ mal écrit.</td><td>Borner la valeur dans le slot, "
    "ou attraper l'exception et le dire à l'utilisateur.</td><td>3.3</td></tr>"
    "<tr><td>En flux synchrone, la simulation ralentit.</td><td>Un slot de "
    "<code>snapshotReady</code> lent : le pas suivant attend l'accusé de réception.</td><td>Alléger "
    "le slot, ou choisir un autre flux.</td><td>3.4</td></tr>"
    "<tr><td>La part <b>Compute</b> de la barre <b>Load</b> approche 100 %, et l'interface se fige "
    "par moments.</td>"
    "<td>Un pas en Python pur : le verrou global.</td><td>Vectoriser le pas avec numpy.</td>"
    "<td>3.5</td></tr>"
    "<tr><td>Bandeau « Lagging », vitesse effective sous la vitesse demandée.</td><td>Un pas trop "
    "lourd pour la vitesse demandée.</td><td>Baisser la vitesse, alléger le pas, ou allonger "
    "<code>dt</code>.</td><td>3.5</td></tr>"
    "<tr><td>La part <b>Drawing</b> est élevée, et <b>Frames/s</b> faible.</td><td>Un dessin élément par "
    "élément.</td><td>Un dessin groupé, un seul appel de dessin pour beaucoup d'éléments ; une "
    "<code>QImage</code> construite depuis numpy.</td>"
    "<td>3.5</td></tr>"
    "<tr><td><code>TypeError</code> à l'appel de <code>modify()</code>.</td><td>L'argument n'est "
    "pas une fonction.</td><td>Passer une fonction, souvent une <code>lambda</code>.</td>"
    "<td>3.6</td></tr>"
    "<tr><td>Une trace dans la console ; un geste de l'interface reste sans effet, et le moteur "
    "continue.</td><td>Une exception levée dans un slot de l'interface, que personne "
    "n'attrape.</td><td>Valider avant d'agir, ou un <code>try</code> ciblé.</td><td>3.6</td></tr>"
    "<tr><td>Bandeau « Error » après une action.</td><td>Une valeur invalide envoyée par "
    "<code>modify()</code>.</td><td>Valider la valeur dans le slot, avant <code>modify()</code> ; "
    "<code>reset()</code> pour sortir de l'erreur.</td><td>3.6</td></tr>"
    "<tr><td>Bandeau « Error » après <b>Reset</b>, à chaque <b>Start</b>.</td><td>Une exception dans "
    "<code>step()</code>.</td><td>Lire la trace, corriger la ligne qu'elle désigne, puis "
    "<code>reset()</code>.</td><td>3.6</td></tr>"
    "<tr><td>Bandeau « Error » : une modification envoyée avec <code>reset=True</code> reste sans "
    "effet.</td><td>En Erreur, <code>modify()</code> est ignorée en entier, réinitialisation "
    "comprise.</td><td><code>reset()</code> d'abord.</td><td>3.6</td></tr>"
    "<tr><td><code>reset()</code> ne sort plus de l'erreur.</td><td>Un paramètre que "
    "<code>reset()</code> ne supporte pas, accepté par la validation des paramètres.</td><td>Déclarer "
    "la limite dans <code>__post_init__()</code> ; en attendant, <b>Restore defaults</b>, "
    "<code>restoreDefaults()</code>.</td><td>3.6</td></tr>"
    "<tr><td>Bandeau gris « Shut down » ; plus rien ne répond.</td><td>Le moteur est arrêté pour "
    "de bon.</td><td>Un moteur neuf.</td><td>3.7</td></tr>"
    "<tr><td>La fermeture se bloque, avec un avertissement à chaque seconde.</td><td>Un "
    "<code>step()</code> ou une modification qui ne rend jamais la main.</td><td>Un "
    "<code>step()</code> qui rend toujours la main.</td><td>3.7</td></tr>"
    "</table>"
)


# The import block of the traffic application and its tests, shown as text in the step « Le projet entier ».
_ImportsBlock = (
    "<pre>"
    "from __future__ import annotations\n\n"
    "import math\n"
    "import sys\n"
    "import unittest\n"
    "from dataclasses import dataclass, field\n"
    "from typing import ClassVar, Final, override\n\n"
    "import numpy as np\n"
    "from PySide6.QtCore import QRectF, QSize, Qt, QTimer, Slot\n"
    "from PySide6.QtGui import (QAction, QCloseEvent, QColor, QHideEvent, QImage, QKeySequence, QPainter,\n"
    "                           QPalette, QPen, QShowEvent)\n"
    "from PySide6.QtWidgets import (QApplication, QHBoxLayout, QInputDialog, QMainWindow, QMessageBox,\n"
    "                               QSizePolicy, QWidget)\n\n"
    "from edustem.pyside6.simulab.core import (EngineConfig, QSimulationEngine, Simulation, Snapshot,\n"
    "                                             checkSimulation, frozenCopy, needsReset, periodForRate)\n"
    "from edustem.pyside6.simulab.widgets import QSimulationControlPanel, QSimulationView\n"
    "from edustem.pyside6.widgets.q_measure_label import QMeasureLabel"
    "</pre>"
)


class QTopicDeliveryTab(QWidget):
    """Onglet de la notion 3.7 : l'arrêt du moteur, le mode sans fil, les pannes et le projet distribué.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur du trafic, créé par le récapitulatif et remplacé
            par l'étape « Déboguer », ou None avant lui.
        view: La vue de l'exemple, créée par `createView` ; remplacée par
            une vue neuve à chaque rejeu.
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        journal: Le journal des signaux, un `QTextEdit` en lecture seule,
            caché jusqu'à l'étape « L'annonce de l'arrêt ».
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Arrêter, déboguer, distribuer"
    TabToolTip = "shutdown(), closeEvent() et l'arrêt automatique, le mode sans fil, les pannes fréquentes"
    RecommendedPanelWidth = 720
    Objective = (
        "Arrêter le moteur proprement, savoir quand l'arrêt automatique suffit, déboguer sans fil, "
        "reconnaître les pannes fréquentes à leur symptôme, et relire le projet complet."
    )
    KeyConcepts = [
        "L'arrêt est bloquant et définitif : le tic en cours s'arrête à la fin de son pas en cours, puis "
        "plus rien ne s'exécute.",
        "L'annonce de l'arrêt arrive une fois, même pour un moteur déjà arrêté.",
        "Le moteur s'arrête de lui-même à la sortie de l'application, si elle existe avant lui.",
        "Une fenêtre qui se ferme sans quitter l'application arrête elle-même son moteur.",
        "Sans fil, la simulation s'exécute dans le fil de l'interface, pour le débogage et les tests.",
        "Une panne se reconnaît à son symptôme.",
    ]
    KeyApis = [
        "QSimulationEngine.shutDownChanged", "QSimulationEngine.shutdown", "QSimulationEngine.isShutDown",
        "QTrafficWindow.closeEvent", "QCoreApplication.aboutToQuit", "QSimulationEngine.isThreaded",
        "TrafficState", "Traffic", "QTrafficView", "QTrafficWindow",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None

        self.createView()
        self.createPanel()
        self.journal = QTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setVisible(False)

        # Side by side, as in the window of the example: the view takes the free space.
        self.applicationRow = QHBoxLayout()
        self.applicationRow.addWidget(self.view, 1)
        self.applicationRow.addWidget(self.panel)
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.applicationRow, 3)
        contentLayout.addWidget(self.journal, 1)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Débranche le panneau, arrête et détruit les moteurs, remplace la vue, vide et cache le journal."""
        self.panel.setEngine(None)
        self.panel.setView(None)
        shutDownEngines(self)
        self.engine = None
        oldView = self.view
        self.createView()
        self.applicationRow.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.journal.clear()
        self.journal.setVisible(False)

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

    def connectShutDown(self) -> None:
        """Branche le journal sur l'annonce de l'arrêt du moteur.

        Le branche aussi sur ses changements d'état de marche.
        """
        self.engine.shutDownChanged.connect(self.logShutDown)
        self.engine.runStateChanged.connect(self.logRunState)

    @Slot()
    def logShutDown(self) -> None:
        """Ajoute au journal l'annonce de l'arrêt."""
        self.journal.append("shutDownChanged")

    @Slot(QSimulationEngine.RunState)
    def logRunState(self, runState: QSimulationEngine.RunState) -> None:
        """Ajoute au journal l'état de marche que le fil du moteur vient d'atteindre."""
        self.journal.append(f"runStateChanged : {runState}")

    def _connectShutDownAndShowJournal(self) -> None:
        """Branche le journal, puis le montre."""
        self.connectShutDown()
        self.journal.show()

    def shutDownEngine(self) -> None:
        """Arrête le moteur pour de bon, puis lit isShutDown()."""
        self.engine.shutdown()
        self.journal.append(f"self.engine.isShutDown() -> {self.engine.isShutDown()}")

    def tryAfterShutdown(self) -> None:
        """Demande au moteur arrêté de démarrer, puis lit son état."""
        self.engine.start()
        self.journal.append(f"self.engine.runState() -> {self.engine.runState()}")

    def _closeEventOnly(self) -> None:
        """Une redéfinition et une fonction : rien ne s'exécute."""

    def createUnthreadedEngine(self) -> None:
        """Remplace le moteur arrêté par un moteur sans fil.

        Le moteur neuf est branché comme au récapitulatif.
        """
        # Le moteur arrêté ne sert plus : il est détruit, comme en notion 3.5.
        self.engine.deleteLater()
        self.engine = QSimulationEngine(Traffic(), self, threaded=False)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.journal.append(f"self.engine.isThreaded() -> {self.engine.isThreaded()}")

    def _failuresOnly(self) -> None:
        """Un tableau : rien ne s'exécute."""

    def _projectOnly(self) -> None:
        """Quatre plans et une fonction : rien ne s'exécute."""

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Engine = QSimulationEngine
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
                    "(règle du branchement, notion 2.2), le panneau branché sur le moteur, et le "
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
                title="L'annonce de l'arrêt : shutDownChanged",
                explanation=(
                    "Le signal <code>shutDownChanged</code>, sans argument, annonce l'arrêt "
                    "définitif du moteur, une seule fois. Il part même pour un moteur déjà arrêté, "
                    "que <code>runStateChanged</code> ne signale pas : son état de marche ne change pas. "
                    "Un moteur en marche, lui, passe d'abord à Arrêté : <code>runStateChanged</code>, puis "
                    "<code>shutDownChanged</code>."
                    "<br><br>Le <b>journal</b> (<code>self.journal</code>, notion 1.2) apparaît sous "
                    "la vue. Le slot <code>logShutDown()</code> y note l'annonce, et "
                    "<code>logRunState()</code> chaque état de marche, comme en 1.2. Le décorateur "
                    "<code>@Slot()</code>, sans type, déclare un slot qui ne reçoit rien."
                ),
                run=self._connectShutDownAndShowJournal,
                codeSource=(self.connectShutDown, self.logShutDown, self.logRunState),
                references=[("QSimulationEngine.shutDownChanged", edustem_doc_url(Engine, "shutDownChanged"))],
            ),
            QStepWalkthrough.Step(
                title="Arrêter : shutdown()",
                explanation=(
                    "La méthode <code>shutdown()</code> arrête le moteur et son fil, pour de bon. "
                    "L'appel est "
                    "bloquant : il attend la fin du tic en cours, et un tic en cours s'arrête à la fin "
                    "du pas en cours, sans faire les suivants. Le délai de l'arrêt ne dépend donc "
                    "que de ce pas. Un tic dû, mais pas encore commencé au moment de l'appel, ne "
                    "fait aucun pas. Le moteur passe ensuite à "
                    "l'état de marche Arrêté, annonce l'arrêt, et ne livre plus rien. La méthode "
                    "<code>isShutDown()</code> rend alors <code>True</code>. Un second appel est sans "
                    "effet."
                    "<br><br>Ici, le moteur était déjà à l'état de marche Arrêté : le journal reçoit "
                    "<code>shutDownChanged</code>, sans <code>runStateChanged</code>. Le moteur est "
                    "maintenant arrêté pour de bon. Le bandeau du panneau passe au gris, "
                    "<b>Shut down</b>. La vue garde le dernier instantané reçu : l'arrêt du moteur "
                    "ne l'efface pas."
                    "<br><br>Deux limites. Le moteur ne peut pas interrompre un pas : un "
                    "<code>step()</code>, ou une modification, qui ne rend jamais la main bloque "
                    "l'arrêt. Le moteur émet alors un avertissement de Qt à chaque seconde "
                    "d'attente : une ligne dans la console. Et le fil du moteur ne peut pas "
                    "s'attendre lui-même : la méthode <code>shutdown()</code>, appelée dans une "
                    "modification, est ignorée, avec un avertissement."
                ),
                run=self.shutDownEngine,
                diagram=uml_diagram("engine-shutdown"),
                references=[
                    ("QSimulationEngine.shutdown", edustem_doc_url(Engine, "shutdown")),
                    ("QSimulationEngine.isShutDown", edustem_doc_url(Engine, "isShutDown")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Après l'arrêt",
                explanation=(
                    "Toute commande est ignorée après l'arrêt : la méthode <code>start()</code> ne "
                    "démarre rien, aucun signal ne part, et <code>runState()</code> reste "
                    "<code>RunState.Stopped</code>. Le panneau grise ses trois commandes, et leur "
                    "infobulle dit « Engine shut down ». Un moteur arrêté ne repart jamais : pour "
                    "reprendre, on en crée un neuf."
                ),
                run=self.tryAfterShutdown,
                references=[("QSimulationEngine.isShutDown", edustem_doc_url(Engine, "isShutDown"))],
            ),
            QStepWalkthrough.Step(
                title="Fermer : closeEvent(), et quand l'arrêt automatique suffit",
                explanation=(
                    "La fenêtre de l'exemple arrête son moteur dans <code>closeEvent()</code>, comme "
                    "celle des balles (notion 2.3). Son commentaire le dit : le moteur s'arrêterait "
                    "aussi de lui-même. Voici quand."
                    "<br><br><b>L'arrêt automatique.</b> À sa construction, le moteur relie "
                    "<code>shutdown()</code> au signal <code>aboutToQuit</code> de l'application, "
                    "émis quand sa boucle d'événements va se terminer. "
                    "La classe <code>QCoreApplication</code>, la classe de base de "
                    "<code>QApplication</code>, le déclare. Cela suppose que l'application existe "
                    "déjà : c'est l'ordre de <code>main()</code>, qui la crée avant la fenêtre et son "
                    "moteur."
                    "<br><br><b>Quand il suffit.</b> Une application d'une seule fenêtre, qui vit "
                    "jusqu'à la sortie : fermer la dernière fenêtre quitte l'application, et "
                    "<code>aboutToQuit</code> arrête le moteur."
                    "<br><br><b>Quand <code>closeEvent()</code> devient nécessaire.</b>"
                    "<ul>"
                    "<li>La fenêtre peut se fermer sans quitter l'application, parce que d'autres "
                    "fenêtres restent ouvertes. Fermer une fenêtre la cache, sans la détruire : son "
                    "moteur, son enfant, continuerait de calculer.</li>"
                    "<li>Le moteur peut survivre à la fenêtre, par exemple s'il n'a pas de parent. "
                    "La fenêtre détruite, il continue de calculer, pour rien, jusqu'à la sortie de "
                    "l'application : plus aucune vue ne le montre, et plus aucun panneau ne le "
                    "pilote.</li>"
                    "<li>Le moteur peut être détruit avec sa fenêtre, son parent, sans arrêt "
                    "explicite. Sa destruction n'arrête que son fil, sans aucun signal : un slot "
                    "branché sur <code>runStateChanged</code> ou <code>shutDownChanged</code> ne "
                    "saura jamais que le moteur s'est arrêté.</li>"
                    "</ul>"
                    "L'arrêt écrit dans <code>closeEvent()</code> ne coûte rien, et rend l'arrêt "
                    "explicite : l'exemple le garde."
                ),
                run=self._closeEventOnly,
                codeSource=(QTrafficWindow.closeEvent, main),
                references=[
                    ("QTrafficWindow.closeEvent", edustem_doc_url(QTrafficWindow, "closeEvent")),
                    ("QCoreApplication.aboutToQuit", qt_doc_url("QtCore", "QCoreApplication", "aboutToQuit")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Déboguer : le mode sans fil",
                explanation=(
                    "Le moteur arrêté est détruit par <code>deleteLater()</code>, comme en "
                    "notion 3.5, puis remplacé par un moteur neuf, construit avec "
                    "<code>threaded=False</code> : le <b>mode sans fil</b>. La simulation reste "
                    "dans le fil de l'interface. Le comportement est le même : mêmes commandes, "
                    "mêmes signaux, mêmes cadences. Comme avec un fil, aucune livraison n'arrive "
                    "pendant l'appel d'une commande ou d'un mutateur : elle attend le tour suivant de "
                    "la boucle d'événements. Ce qui change : avec la plupart des débogueurs, un "
                    "point d'arrêt posé dans <code>step()</code> n'arrête le programme que si "
                    "<code>step()</code> s'exécute dans le fil de l'interface, celui que le "
                    "débogueur suit. Le mode sans fil le permet. La méthode "
                    "<code>isThreaded()</code> rend <code>False</code>. La fenêtre de l'exemple "
                    "offre ce mode par son paramètre <code>threaded</code> : "
                    "<code>QTrafficWindow(threaded=False)</code>."
                    "<br><br>La barre <b>Load</b> garde ses cinq parts, mais un seul fil fait "
                    "tout : calcul, copie, slots, dessin et le reste. Son total est donc la charge de ce seul "
                    "fil : aucune attente du verrou entre deux fils ne s'y ajoute. Son infobulle le "
                    "rappelle : le moteur n'a pas de fil propre, et calcule dans le fil de "
                    "l'interface, entre les slots et le dessin. Le prix : un pas long gèle l'interface "
                    "pendant sa durée, et un tic au plus vite la ralentit aussi, puisqu'il enchaîne "
                    "les pas dans le même fil. On s'en sert "
                    "pour déboguer et pour tester (notion 3.2), jamais pour distribuer."
                    "<br><br><i>Essai</i> : <b>Start</b>, puis ×10 dans le panneau. Survolez la "
                    "barre : son infobulle détaille les cinq parts."
                ),
                run=self.createUnthreadedEngine,
                references=[("QSimulationEngine.isThreaded", edustem_doc_url(Engine, "isThreaded"))],
            ),
            QStepWalkthrough.Step(
                title="Les pannes fréquentes",
                explanation=(
                    "Une panne se reconnaît d'abord à son symptôme, à l'écran. Le tableau réunit les "
                    "principales pannes, avec la notion qui les montre :<br>"
                    + _FailuresTable
                ),
                run=self._failuresOnly,
                codeSource=(),
            ),
            QStepWalkthrough.Step(
                title="Le projet entier : imports et plans",
                explanation=(
                    "L'application du trafic, réunie en un seul code : un bloc d'imports, les "
                    "plans de cinq classes et <code>main()</code>. Elle suit le patron de celle "
                    "des balles (notion 2.3), et y ajoute ce qu'une application qu'on distribue "
                    "demande."
                    "<br><br><b>Le bloc d'imports.</b> La bibliothèque s'importe comme au "
                    "chapitre 2, par les réexports de ses deux paquets, "
                    "<code>edustem.pyside6.simulab.core</code> et "
                    "<code>edustem.pyside6.simulab.widgets</code>, puis <code>QMeasureLabel</code> "
                    "de son propre module (notion 2.3). S'y ajoutent, "
                    "pour le trafic, <code>QImage</code>, et "
                    "<code>unittest</code> pour ses tests (notion 3.2). Les lignes vont en tête "
                    "du fichier, après sa docstring et <code>from __future__ import "
                    "annotations</code>. Chaque module n'importe que ce qu'il emploie. Le bloc "
                    "réunit ici les besoins des quatre modules de l'exemple, <code>traffic.py</code>, "
                    "<code>q_traffic_view.py</code>, <code>q_traffic_window.py</code> et "
                    "<code>__main__.py</code>, et ceux de ses tests :"
                    + _ImportsBlock +
                    "<b>Les plans</b>, module par module :"
                    "<ul>"
                    "<li>dans <code>traffic.py</code>, la classe <code>TrafficParameters</code>, les "
                    "paramètres, la classe <code>TrafficState</code>, l'état figé et son historique "
                    "circulaire, et la classe <code>Traffic</code>, rien de nouveau : le contrat de "
                    "la notion 1.1, implémenté, avec sa configuration proposée et "
                    "<code>nextSpeeds()</code> ;</li>"
                    "<li>dans <code>q_traffic_view.py</code>, la classe <code>QTrafficView</code>, "
                    "la vue ;</li>"
                    "<li>dans <code>q_traffic_window.py</code>, la classe "
                    "<code>QTrafficWindow</code>, la fenêtre, qui borne chaque paramètre avant de "
                    "le demander au moteur. Sa barre "
                    "d'état suit la recette de celle des balles (notion 2.3) : trois "
                    "<code>QMeasureLabel</code>, lus par <code>__showMeasures()</code> sur un "
                    "minuteur, toutes les <code>MeasurePeriod</code> millisecondes, que "
                    "<code>showEvent()</code> démarre et <code>hideEvent()</code> arrête ;</li>"
                    "<li>dans <code>__main__.py</code>, la fonction <code>main()</code>.</li>"
                    "</ul>"
                    "L'exemple se lance par "
                    "<code>python -m edustem.pyside6.simulab.examples.traffic</code>, depuis le "
                    "dossier qui contient le paquet <code>edustem</code>."
                ),
                run=self._projectOnly,
                codeSource=(Outline(TrafficParameters), Outline(TrafficState), Outline(Traffic),
                            Outline(QTrafficView), Outline(QTrafficWindow),
                            main),
                references=[
                    ("Simulation", edustem_doc_url(Simulation)),
                    ("L'exemple du trafic", edustem_page_url("traffic_example")),
                ],
            ),
        ]
