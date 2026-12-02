"""Notion 3.6 : les erreurs de la simulation, de l'exception au panneau, et la seule façon d'en sortir.

La page assemble l'application du trafic à coup de frein (notion 3.3) comme
la fenêtre des balles et celle du trafic, puis provoque des erreurs : une
valeur qui n'est pas une fonction, une modification invalide, un paramètre
que la réinitialisation ne supporte pas, un pas qui lève. Le journal suit
les signaux d'erreur et d'état de marche ; le panneau montre la trace.

Étapes couvertes : récapitulatif, l'application du trafic ; écouter
`errorOccurred` et relire `errorMessage()` ; `TypeError` immédiat de
`modify()` ; une `ValueError` dans une modification ; les commandes ignorées
en Erreur, `modify(…, reset=True)` comprise, et les paramètres retenus ;
sortir par `reset()` ; un paramètre que `reset()` refuse, et la sortie par
`restoreDefaults()` ; une erreur dans `step()` et sa trace. L'étape « À vous »
fait provoquer une erreur pendant la marche, puis réinitialiser.

Code propre à la notion, au niveau du module : `FragileTraffic` et
`BrokenTraffic`, deux simulations fautives exprès. `BrakingTraffic` vient de
la notion 3.3.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, remet
son contenu au défaut, arrête et détruit les moteurs, remplace la vue par
une vue neuve, créée par la méthode montrée `createView()`, et vide le
journal.

Chaque étape est une méthode de `QTopicErrorsTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from typing import override

import numpy as np
from PySide6.QtCore import Slot
from PySide6.QtWidgets import QHBoxLayout, QTextEdit, QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.examples.traffic.q_traffic_view import QTrafficView
from ...simulab.examples.traffic.q_traffic_window import QTrafficWindow
from ...simulab.examples.traffic.traffic import Traffic
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url
from ..common.q_control_panel import QControlPanel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .topic_3_3_modify import BrakingTraffic
from .uml_diagrams import uml_diagram

# The commands in each run state of the engine: from the docstring of QSimulationEngine,
# « Les commandes et l'état de marche »,
# and from those of togglePause() and shutdown().
_CommandsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Commande</th><th>Arrêté</th><th>Arrêté, simulation finie</th><th>En marche</th>"
    "<th>Erreur</th></tr>"
    "<tr><td><code>start()</code></td><td>passe En marche</td><td>ignorée</td><td>ignorée</td>"
    "<td>ignorée</td></tr>"
    "<tr><td><code>pause()</code></td><td>ignorée</td><td>ignorée</td><td>passe Arrêté</td>"
    "<td>ignorée</td></tr>"
    "<tr><td><code>togglePause()</code></td><td>passe En marche</td><td>ignorée</td><td>passe Arrêté</td>"
    "<td>ignorée</td></tr>"
    "<tr><td><code>stepOnce()</code></td><td>un pas</td><td>ignorée</td><td>ignorée</td><td>ignorée</td></tr>"
    "<tr><td><code>modify()</code></td><td>appliquée</td><td>appliquée</td><td>appliquée entre deux tics</td>"
    "<td>ignorée</td></tr>"
    "<tr><td><code>modify(…, reset=True)</code></td><td>appliquée, réinitialise</td><td>appliquée, "
    "réinitialise ; la simulation n'est plus finie</td><td>appliquée entre deux tics, réinitialise, passe "
    "Arrêté</td><td>ignorée, sans réinitialisation</td></tr>"
    "<tr><td><code>changeParameters()</code>, <code>setParameters()</code></td><td>appliqués ; un champ "
    "<code>reset</code> réinitialise</td><td>appliqués ; la simulation reste finie, sauf si un champ "
    "<code>reset</code> réinitialise</td><td>appliqués entre deux tics ; un champ <code>reset</code> "
    "réinitialise et passe Arrêté</td><td>retenus seulement, pour la prochaine "
    "réinitialisation</td></tr>"
    "<tr><td><code>reset()</code></td><td>réinitialise</td><td>réinitialise ; la simulation n'est plus "
    "finie</td><td>passe Arrêté, réinitialise</td><td>passe Arrêté si la réinitialisation réussit</td></tr>"
    "<tr><td><code>shutdown()</code></td><td>arrête pour de bon</td><td>arrête pour de bon</td><td>passe "
    "Arrêté, arrête pour de bon</td><td>passe Arrêté, arrête pour de bon</td></tr>"
    "</table>"
)


class FragileTraffic(Traffic):
    """Fautive exprès : reset() refuse plus de 300 voitures.

    Pourtant, TrafficParameters accepte jusqu'au nombre de cases, 400 par défaut.
    """

    @override
    def reset(self) -> None:
        """Refuse plus de 300 voitures, puis recrée l'état comme Traffic."""
        count = self.parameters().count
        if count > 300:
            # la faute : une limite que TrafficParameters ne vérifie pas
            raise ValueError(f"FragileTraffic supports at most 300 cars, got {count}")
        super().reset()


class BrokenTraffic(Traffic):
    """Fautive exprès : nextSpeeds() lit les cases libres par une tranche décalée.

    Chaque voiture est comparée aux cases libres d'une autre.
    """

    @override
    def nextSpeeds(self, speeds: np.ndarray, gaps: np.ndarray, dawdle: np.ndarray) -> np.ndarray:
        """Rend les vitesses du pas suivant, avec une faute à la règle 2.

        Applique les règles 1 à 3. Reçoit trois tableaux de forme (n,) : les
        vitesses et les cases libres, entiers, puis un booléen par voiture.
        `gaps[1:]` a la forme (n - 1,) : la règle 2 lève une `ValueError`, et
        rien n'est rendu.
        """
        speeds = np.minimum(speeds + 1, self.parameters().maxSpeed)
        # la faute : gaps[1:] a une voiture de moins que speeds
        speeds = np.minimum(speeds, gaps[1:])
        slowed = dawdle & (speeds > 0)
        speeds[slowed] -= 1
        return speeds


class QTopicErrorsTab(QWidget):
    """Onglet de la notion 3.6 : les erreurs de la simulation, leur trace, et la sortie de l'état de marche Erreur.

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
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, sans moteur.
        journal: Le journal des signaux, un `QTextEdit` en lecture seule,
            caché jusqu'à l'étape « Écouter les erreurs ».
        controls: Le panneau des contrôles de l'étape « À vous » (plomberie).
        sourceCombo, validateCheck, breakButton: La liste, la case et le
            bouton de l'étape « À vous ».
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Les erreurs"
    TabToolTip = "errorOccurred, errorMessage(), l'état de marche Erreur et reset() ; lire la trace d'une erreur dans step()"
    RecommendedPanelWidth = 720
    Objective = (
        "Suivre une exception de la simulation jusqu'à l'interface, lire sa trace, en sortir par la "
        "seule commande qui le permet, et reconnaître les erreurs dont on ne sort pas."
    )
    KeyConcepts = [
        "Une exception levée dans le fil du moteur fait passer le moteur à l'état de marche Erreur.",
        "Le message, la trace de l'exception, arrive avant l'annonce de l'état.",
        "En Erreur, le moteur ignore toutes les commandes sauf la réinitialisation et l'arrêt définitif. "
        "La réinitialisation efface aussi l'état de la simulation.",
        "En Erreur, de nouveaux paramètres sont retenus pour la prochaine réinitialisation.",
        "Un paramètre que la réinitialisation ne supporte pas la fait échouer à chaque fois : sa limite "
        "se déclare dans les paramètres, et le retour aux défauts en sort.",
        "Une trace se lit de bas en haut : l'exception, puis la ligne fautive, puis le chemin pour y "
        "arriver.",
        "Une erreur du fil de l'interface lève aussitôt une exception, sans passer par l'état de "
        "marche Erreur.",
        "Personne n'attrape l'exception d'un slot : on valide avant d'agir, ou on entoure l'appel "
        "risqué d'un try ciblé.",
        "La réinitialisation d'une simulation ne doit jamais lever.",
    ]
    KeyApis = [
        "QSimulationEngine.errorOccurred", "QSimulationEngine.errorMessage", "QSimulationEngine.RunState",
        "QSimulationEngine.reset", "QSimulationEngine.modify", "QSimulationControlPanel.Block",
        "QSimulationControlPanel.setVisibleBlocks", "QSimulationControlPanel.visibleBlocks",
        "QSimulationEngine.changeParameters", "QSimulationEngine.restoreDefaults",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[Traffic] | None = None

        self.createView()
        self.createPanel()
        self.journal = QTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setVisible(False)
        # The control of the « À vous » step: created once, hidden, connected by connectControls().
        self.controls = QControlPanel()
        self.sourceCombo = self.controls.addComboBox("Erreur", [
            ("Une modification invalide", "modify"), ("Une erreur dans step()", "step"),
            ("Un paramètre que reset() refuse", "reset"),
        ])
        self.validateCheck = self.controls.addCheckBox("Valider avant d'envoyer")
        self.breakButton = self.controls.addButton("Provoquer")

        # Side by side, as in the window of the example: the view takes the free space.
        self.applicationRow = QHBoxLayout()
        self.applicationRow.addWidget(self.view, 1)
        self.applicationRow.addWidget(self.panel)
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.applicationRow, 3)
        contentLayout.addWidget(self.journal, 1)
        contentLayout.addWidget(self.controls)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Débranche le panneau, arrête et détruit les moteurs, remplace la vue, vide et cache le journal."""
        self.controls.resetControls()
        self.panel.setEngine(None)
        self.panel.setView(None)
        self.panel.setDetail(QSimulationControlPanel.Detail.Partial)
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
        """Crée le moteur du trafic à coup de frein, puis branche la vue et le panneau.

        Fait ensuite compter les images. Le tic est celui que propose le trafic.
        """
        self.engine = QSimulationEngine(BrakingTraffic(), self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.panel.setEngine(self.engine)
        self.panel.setView(self.view)

    def connectErrors(self) -> None:
        """Branche le journal sur les erreurs du moteur.

        Le branche aussi sur ses changements d'état de marche.
        """
        self.engine.errorOccurred.connect(self.showError)
        self.engine.runStateChanged.connect(self.showRunState)

    @Slot(str)
    def showError(self, message: str) -> None:
        """Ajoute au journal la dernière ligne de la trace.

        Cette ligne donne le type de l'exception et son message.
        """
        self.journal.append(f"errorOccurred : {message.splitlines()[-1]}")

    @Slot(QSimulationEngine.RunState)
    def showRunState(self, runState: QSimulationEngine.RunState) -> None:
        """Ajoute au journal l'état de marche atteint.

        En Erreur, relit aussi la dernière ligne du message.
        """
        self.journal.append(f"runStateChanged : {runState}")
        if runState is QSimulationEngine.RunState.Error:
            self.journal.append(f"errorMessage(), dernière ligne : "
                                f"{self.engine.errorMessage().splitlines()[-1]}")

    def _connectErrorsAndShowJournal(self) -> None:
        """Branche le journal, puis le montre."""
        self.connectErrors()
        self.journal.show()

    def passNonFunction(self) -> None:
        """Passe à modify() un nombre au lieu d'une fonction, puis note l'exception."""
        try:
            self.engine.modify(1.5)
        except TypeError as error:
            self.journal.append(f"TypeError : {error}")

    def requestInvalidBrake(self) -> None:
        """Envoie au fil du moteur un coup de frein invalide.

        Le numéro de la voiture n'est pas validé avant l'envoi.
        """
        self.engine.modify(lambda traffic: traffic.brake(-1))

    def tryCommands(self) -> None:
        """Envoie cinq commandes au moteur en Erreur, puis un paramètre."""
        self.engine.start()
        self.engine.pause()
        self.engine.stepOnce()
        self.engine.modify(lambda traffic: traffic.brake(3))
        self.engine.modify(lambda traffic: traffic.brake(3), reset=True)
        self.engine.changeParameters(slowdown=0.5)

    def recover(self) -> None:
        """Réinitialise le moteur.

        C'est la seule commande qui fait sortir de l'état de marche Erreur.
        """
        self.engine.reset()

    def useSimulation(self, simulation: Traffic) -> None:
        """Arrête et détruit le moteur, puis vide le journal.

        Branche ensuite un moteur neuf sur *simulation*.
        """
        self.engine.shutdown()
        self.engine.deleteLater()
        self.journal.clear()
        self.engine = QSimulationEngine(simulation, self)
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        self.connectErrors()
        self.panel.setEngine(self.engine)

    def breakResetForGood(self) -> None:
        """Demande 400 voitures à FragileTraffic : sa réinitialisation les refuse."""
        self.useSimulation(FragileTraffic())
        self.engine.changeParameters(count=400)

    def restoreFragileDefaults(self) -> None:
        """Rend au moteur sa configuration et ses paramètres par défaut."""
        self.engine.restoreDefaults()

    def breakStep(self) -> None:
        """Montre la trace dans le panneau, puis démarre une simulation fautive.

        Le pas de cette simulation lève une exception.
        """
        Block = QSimulationControlPanel.Block
        self.panel.setVisibleBlocks(self.panel.visibleBlocks() | Block.ErrorTrace)
        self.useSimulation(BrokenTraffic())
        self.engine.start()

    def connectControls(self) -> None:
        """Relie le bouton au slot qui provoque l'erreur choisie."""
        self.breakButton.clicked.connect(self.breakSimulation)

    @Slot()
    def breakSimulation(self) -> None:
        """Refait un moteur neuf, puis provoque l'erreur choisie.

        Valide ou non les valeurs envoyées, selon la case à cocher.
        """
        source = self.sourceCombo.currentData()
        car, count = -1, 400
        if self.validateCheck.isChecked():
            # borner les valeurs dans le fil de l'interface, avant de les envoyer
            car, count = max(0, car), min(count, 300)
        if source == "modify":
            self.useSimulation(BrakingTraffic())
            self.engine.start()
            self.engine.modify(lambda traffic: traffic.brake(car))
        elif source == "reset":
            self.useSimulation(FragileTraffic())
            self.engine.changeParameters(count=count)
        else:
            self.useSimulation(BrokenTraffic())
            self.engine.start()

    def _exploreErrors(self) -> None:
        """Connecte le bouton, puis révèle les trois contrôles."""
        self.connectControls()
        self.controls.reveal()

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Engine = QSimulationEngine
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
                    "<li>le moteur, sur <code>BrakingTraffic</code>, le trafic à coup de frein de la "
                    "notion 3.3, avec les paramètres par défaut : 400 cases, 80 voitures ;</li>"
                    "<li>la vue branchée sur la livraison dans la méthode qui construit le moteur "
                    "(règle du branchement, notion 2.2), le panneau branché sur le moteur, et le "
                    "compte des images par <code>setView()</code> (notion 2.3) ;</li>"
                    "<li>le tic que propose le trafic, 60 Hz, un pas par seconde à ×1 ; la livraison "
                    "garde son défaut, 16 ms (notion 1.2).</li>"
                    "</ul>"
                    "Le moteur est arrêté."
                ),
                run=self.setUpTraffic,
                codeSource=(self.createView, self.createPanel, self.setUpTraffic),
                references=[("QTrafficWindow", edustem_doc_url(QTrafficWindow))],
            ),
            QStepWalkthrough.Step(
                title="Écouter les erreurs : errorOccurred et errorMessage()",
                explanation=(
                    "Une exception levée par la simulation, dans le fil du moteur, ne remonte pas "
                    "jusqu'au code de l'interface : aucun <code>try</code> ne peut l'y attraper. Le "
                    "moteur l'attrape lui-même, s'arrête, et passe à l'état de marche Erreur, "
                    "<code>RunState.Error</code> (notion 1.2). Il l'annonce par deux signaux, dans cet "
                    "ordre :"
                    "<ul>"
                    "<li>le signal <code>errorOccurred(message)</code> transmet la trace de "
                    "l'exception, en texte ;</li>"
                    "<li>le signal <code>runStateChanged(runState)</code> annonce l'état de marche Erreur.</li>"
                    "</ul>" + QStepWalkthrough.DiagramMarker +
                    "La méthode <code>errorMessage()</code> rend la même trace, gardée par le moteur jusqu'à la "
                    "réinitialisation suivante. Elle est déjà là quand <code>runStateChanged</code> "
                    "arrive : un slot de l'état de marche peut la relire. Sans panneau, la trace resterait "
                    "invisible : le moteur la garde, mais rien ne l'affiche. Une ligne la montre, "
                    "<code>self.engine.errorOccurred.connect(print)</code>, qui l'écrit dans la "
                    "console ; le module <code>logging</code> de Python peut aussi "
                    "la ranger dans un fichier."
                    "<br><br>Le <b>journal</b> (<code>self.journal</code>, notion 1.2) apparaît sous "
                    "la vue. Le slot <code>showError()</code> y écrit la dernière ligne de la trace, "
                    "obtenue par <code>splitlines()</code> : le type de l'exception et son message. "
                    "Le slot <code>showRunState()</code> y écrit chaque état de marche, puis relit le message "
                    "en Erreur."
                ),
                run=self._connectErrorsAndShowJournal,
                diagram=uml_diagram("engine-errors"),
                codeSource=(self.connectErrors, self.showError, self.showRunState),
                references=[
                    ("QSimulationEngine.errorOccurred", edustem_doc_url(Engine, "errorOccurred")),
                    ("QSimulationEngine.errorMessage", edustem_doc_url(Engine, "errorMessage")),
                ],
            ),
            QStepWalkthrough.Step(
                title="modify() refuse une non-fonction : TypeError",
                explanation=(
                    "Une première erreur, qui n'est pas celle de la simulation. La méthode "
                    "<code>modify()</code> attend une fonction (notion 1.2). Elle vérifie son "
                    "argument tout de suite, dans le fil de l'interface, avant de l'envoyer au fil "
                    "du moteur. Un nombre lève donc <code>TypeError</code> pendant l'appel, et le "
                    "<code>try</code> du code appelant l'attrape. Le moteur n'en sait rien : son "
                    "état de marche ne change pas, et aucun signal ne part."
                    "<br><br>La règle générale : une erreur dans le fil de l'interface lève une "
                    "exception ordinaire, là où l'appel est écrit. Seule une erreur dans le fil du "
                    "moteur passe par l'état de marche Erreur."
                    "<br><br>Une exception levée dans un slot de l'interface ne passe donc jamais "
                    "par cet état de marche. Si personne ne l'attrape, PySide écrit sa trace dans la console, "
                    "la suite du slot ne s'exécute pas, et la boucle d'événements continue. La "
                    "règle pratique : dans un slot, valider avant d'agir, ou entourer d'un "
                    "<code>try</code> ciblé l'appel qui peut échouer, comme ici."
                ),
                run=self.passNonFunction,
                references=[("QSimulationEngine.modify", edustem_doc_url(Engine, "modify"))],
            ),
            QStepWalkthrough.Step(
                title="Une ValueError dans une modification",
                explanation=(
                    "La modification fait freiner la voiture -1, sans validation dans "
                    "l'interface. La méthode <code>brake()</code> la refuse par "
                    "<code>ValueError</code> (notion 3.3). L'exception est levée dans le fil du "
                    "moteur : le journal reçoit <code>errorOccurred</code>, puis "
                    "<code>runStateChanged</code> avec <code>RunState.Error</code>. Le bandeau du panneau "
                    "passe à <b>Error</b>, et la dernière ligne de la trace s'affiche dessous ; son "
                    "infobulle donne la trace complète."
                    "<br><br>Une trace énumère des <b>cadres</b>. Un cadre est un appel en cours au "
                    "moment de l'exception : un fichier, une ligne et le nom de la fonction. La "
                    "trace complète a ici deux cadres. Le premier est la fonction passée à "
                    "<code>modify()</code>, la <code>lambda</code> de cette page. Le second est "
                    "<code>brake()</code>, dans le module de la notion 3.3, à la ligne du "
                    "<code>raise</code>. D'où la règle : valider la valeur dans le fil de "
                    "l'interface, avant <code>modify()</code>. Un paramètre, lui, n'a pas ce "
                    "risque : <code>changeParameters()</code> le valide pendant l'appel, dans le "
                    "fil de l'interface (notion 3.3)."
                ),
                run=self.requestInvalidBrake,
                references=[("QSimulationEngine.modify", edustem_doc_url(Engine, "modify"))],
            ),
            QStepWalkthrough.Step(
                title="Ce qui est ignoré en Erreur",
                explanation=(
                    "En Erreur, le moteur ignore <code>start()</code>, <code>pause()</code>, "
                    "<code>stepOnce()</code> et <code>modify()</code>. Il ignore aussi une "
                    "modification envoyée avec <code>reset=True</code>, en entier : ni la "
                    "modification ni la réinitialisation n'ont lieu. Hors d'Erreur, la "
                    "réinitialisation effacerait d'ailleurs ce coup de frein : la commande ne sert "
                    "ici qu'à montrer qu'elle est ignorée. Aucune ligne ne s'ajoute au "
                    "journal, et le bandeau reste à <b>Error</b>. Le panneau grise <b>Start</b> et "
                    "<b>Step</b>, et leur infobulle dit « Reset to restart ». Deux commandes "
                    "agissent encore : la réinitialisation, à l'étape suivante, et l'arrêt "
                    "définitif, <code>shutdown()</code> (notion 3.7)."
                    "<br><br>Les paramètres, eux, sont retenus : la probabilité 0,5 envoyée par "
                    "<code>changeParameters()</code> est gardée, sans réinitialisation ni "
                    "publication. Le prochain <code>reset()</code> part de ces paramètres. Retenir un "
                    "objet figé ne touche pas l'état cassé de la simulation."
                    "<br><br>Une simulation arrivée à sa fin (notion 1.2) donne le même grisé et la "
                    "même infobulle : elle aussi ne sort de sa fin que par une réinitialisation. Son "
                    "moteur reste pourtant à l'état de marche Arrêté, et accepte <code>modify()</code>. "
                    "L'effet de chaque commande selon l'état de marche, tiré de la documentation du "
                    "moteur, avec une colonne pour la fin :<br>"
                    + _CommandsTable
                ),
                run=self.tryCommands,
                references=[("QSimulationEngine.RunState.Error", edustem_doc_url(Engine, "RunState.Error"))],
            ),
            QStepWalkthrough.Step(
                title="Sortir : reset()",
                explanation=(
                    "Seule la réinitialisation fait sortir de l'état de marche Erreur. Le moteur appelle "
                    "<code>reset()</code> de la simulation, remet son horloge à zéro, passe à "
                    "<code>RunState.Stopped</code> et publie un instantané de l'état initial. Le journal reçoit "
                    "<code>runStateChanged</code> avec <code>RunState.Stopped</code>, et "
                    "<code>errorMessage()</code> rend une chaîne vide, comme avant toute erreur."
                    "<br><br>Le prix : l'état de la simulation est effacé, et le trafic repart du "
                    "début, à 0 s. Les paramètres, eux, restent (notion 3.1) : la probabilité de "
                    "ralentir vaut 0,5, celle retenue en Erreur. Le coup de frein invalide n'a "
                    "jamais été rangé, et les deux modifications envoyées en Erreur ont été "
                    "ignorées."
                    "<br><br>La règle de <code>reset()</code> : si la réinitialisation de la "
                    "simulation lève à son tour, le moteur passe ou reste en Erreur, avec la "
                    "nouvelle trace. D'où une règle pour toute simulation : son <code>reset()</code> "
                    "ne doit jamais lever. L'étape suivante montre ce qui arrive sinon."
                ),
                run=self.recover,
                references=[("QSimulationEngine.reset", edustem_doc_url(Engine, "reset"))],
            ),
            QStepWalkthrough.Step(
                title="Un paramètre que reset() refuse",
                explanation=(
                    "La classe <code>FragileTraffic</code> est fautive exprès. Sa redéfinition de "
                    "<code>reset()</code> refuse plus de 300 voitures, par <code>ValueError</code>, "
                    "puis recrée l'état par <code>super().reset()</code>. Les paramètres, eux, "
                    "acceptent jusqu'à 400 voitures, le nombre de cases : la limite de "
                    "<code>reset()</code> leur échappe."
                    "<br><br>La méthode <code>useSimulation(simulation)</code> remplace le moteur. "
                    "Changer de simulation demande un moteur neuf : elle arrête l'ancien par "
                    "<code>shutdown()</code>, déjà vu à la fermeture de la fenêtre (notion 2.3, "
                    "détails en 3.7), puis le détruit par <code>deleteLater()</code>, comme "
                    "<code>applyWiring()</code> en 2.3 : un projet qui change de moteur fait de même. "
                    "Elle vide le journal, puis refait les branchements du récapitulatif, et ceux "
                    "des erreurs. Le moteur neuf prend le tic que propose le trafic."
                    "<br><br>Le code demande 400 voitures. Les paramètres les acceptent : "
                    "<code>changeParameters()</code> ne lève rien. Le champ <code>count</code> "
                    "recrée l'état (notion 3.3) : le moteur retient les paramètres, puis "
                    "réinitialise, et <code>reset()</code> lève. Le moteur passe en Erreur. Chaque "
                    "réinitialisation lèvera de même, puisque les paramètres restent 400 voitures."
                    "<br><br>Deux sorties, puisque les paramètres sont retenus en Erreur (étape « Ce "
                    "qui est ignoré en Erreur ») : demander un nombre que <code>reset()</code> "
                    "supporte, <code>changeParameters(count=80)</code>, puis <code>reset()</code> ; "
                    "ou revenir aux défauts, par <code>restoreDefaults()</code> : la configuration "
                    "par défaut, les paramètres par défaut, puis <code>reset()</code> (notion 3.3). "
                    "L'étape suivante le fait. La leçon : <code>reset()</code> ne doit jamais lever, "
                    "et toute limite d'un paramètre se déclare dans la validation des paramètres, "
                    "<code>__post_init__()</code> (notion 2.1)."
                    "<br><br><i>Essai</i> : <b>Reset</b> dans le panneau. Une nouvelle trace "
                    "arrive, et l'état de marche reste Erreur : le journal reçoit "
                    "<code>errorOccurred</code>, sans <code>runStateChanged</code>."
                ),
                run=self.breakResetForGood,
                codeSource=(FragileTraffic, self.useSimulation, self.breakResetForGood),
                references=[
                    ("QSimulationEngine.changeParameters", edustem_doc_url(Engine, "changeParameters")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Revenir aux défauts : restoreDefaults()",
                explanation=(
                    "Le slot <code>restoreDefaults()</code> du moteur (notion 3.3) rend la "
                    "configuration par défaut, puis les paramètres par défaut, 80 voitures, "
                    "retenus en Erreur, puis appelle <code>reset()</code>. Cette fois, "
                    "<code>reset()</code> réussit : le moteur passe à Arrêté, et le journal reçoit "
                    "<code>runStateChanged</code> avec <code>RunState.Stopped</code>."
                    "<br><br>C'est la commande <b>Restore defaults</b> du menu de <b>Reset</b>, "
                    "dans le panneau (notion 1.3) : elle reste active en Erreur, puisqu'elle finit "
                    "par la seule commande qui en sort."
                ),
                run=self.restoreFragileDefaults,
                references=[("QSimulationEngine.restoreDefaults", edustem_doc_url(Engine, "restoreDefaults"))],
            ),
            QStepWalkthrough.Step(
                title="Une erreur dans step() : lire la trace",
                explanation=(
                    "La classe <code>BrokenTraffic</code> est fautive exprès. Elle redéfinit "
                    "<code>nextSpeeds()</code> (notion 3.1) avec une tranche décalée : "
                    "le tableau <code>gaps[1:]</code> a une voiture de moins que <code>speeds</code>. "
                    "numpy ne "
                    "peut pas les comparer élément par élément, et lève <code>ValueError</code>."
                    "<br><br>Le bloc <code>Block.ErrorTrace</code> du panneau montre la trace "
                    "complète sous le bandeau, en texte copiable. La méthode "
                    "<code>visibleBlocks()</code> rend les blocs visibles, et l'opérateur "
                    "<code>|</code> y ajoute ce bloc (notion 1.3). Le moteur démarre : à la "
                    "première seconde, le premier pas lève."
                    "<br><br><b>Lire la trace, de bas en haut.</b>"
                    "<ul>"
                    "<li>La dernière ligne dit quoi : <code>ValueError: operands could not be "
                    "broadcast together with shapes (80,) (79,)</code>. Les deux formes trahissent "
                    "la tranche décalée.</li>"
                    "<li>Le cadre juste au-dessus dit où : le fichier de cette notion, la ligne de "
                    "<code>np.minimum(speeds, gaps[1:])</code>, dans <code>nextSpeeds</code>. "
                    "C'est la ligne à corriger.</li>"
                    "<li>Le cadre du haut dit d'où l'on vient : <code>step()</code>, dans "
                    "<code>traffic.py</code>, à la ligne qui appelle <code>nextSpeeds()</code>.</li>"
                    "</ul>"
                    "La trace commence au code de la simulation : le moteur retire ses propres "
                    "cadres, qui n'aideraient pas à corriger. Sous une ligne, des <code>~</code> et "
                    "des <code>^</code> soulignent parfois l'expression en cause."
                ),
                run=self.breakStep,
                codeSource=(BrokenTraffic, self.breakStep),
                references=[
                    ("QSimulationControlPanel.Block.ErrorTrace", edustem_doc_url(Panel, "Block.ErrorTrace")),
                    ("Traffic.step", edustem_doc_url(Traffic, "step")),
                ],
            ),
            QStepWalkthrough.Step(
                title="À vous : provoquer et réparer",
                explanation=(
                    "Trois contrôles :"
                    "<ul>"
                    "<li>une liste déroulante (<code>QComboBox</code>), « Erreur » "
                    "(<code>self.sourceCombo</code>), dont <code>currentData()</code> rend la "
                    "source de l'erreur : <code>\"modify\"</code> (une modification invalide, "
                    "le choix de départ), <code>\"step\"</code> (une erreur dans "
                    "<code>step()</code>, <code>BrokenTraffic</code>) ou <code>\"reset\"</code> "
                    "(un paramètre que <code>reset()</code> refuse, <code>FragileTraffic</code>) ;</li>"
                    "<li>une case à cocher (<code>QCheckBox</code>), « Valider avant d'envoyer » "
                    "(<code>self.validateCheck</code>), décochée au départ ; "
                    "la méthode <code>isChecked()</code> rend son état ;</li>"
                    "<li>un bouton (<code>QPushButton</code>), « Provoquer » "
                    "(<code>self.breakButton</code>), relié au slot "
                    "<code>breakSimulation()</code>.</li>"
                    "</ul>"
                    "Le slot lit la liste et la case au moment du clic. Il part de la voiture -1 et "
                    "de 400 voitures. Case cochée, il borne d'abord ces valeurs : la voiture à 0 au "
                    "moins, le nombre à 300 au plus, la limite de <code>FragileTraffic</code>. Puis, "
                    "selon la source, il refait un moteur neuf par <code>useSimulation()</code> :"
                    "<ul>"
                    "<li><code>\"modify\"</code> : sur une <code>BrakingTraffic</code>, démarre le "
                    "moteur, puis envoie <code>brake(car)</code> par <code>modify()</code> ;</li>"
                    "<li><code>\"reset\"</code> : sur un <code>FragileTraffic</code>, demande le "
                    "nombre de voitures par <code>changeParameters()</code> ;</li>"
                    "<li><code>\"step\"</code> : sur un <code>BrokenTraffic</code>, démarre le "
                    "moteur. Les valeurs n'y servent pas.</li>"
                    "</ul>"
                    "Pour chaque source, cliquez sur <b>Provoquer</b>, lisez la trace "
                    "dans le panneau et le journal, puis réparez :"
                    "<ul>"
                    "<li>une modification invalide : <b>Reset</b> sort de l'erreur, mais la vraie "
                    "réparation est la validation. Cochez la case, et provoquez de nouveau : plus "
                    "d'erreur, la voiture 0 freine net, et un bouchon naît derrière elle ;</li>"
                    "<li>une erreur dans <code>step()</code> : <b>Reset</b>, puis <b>Start</b>, "
                    "et l'erreur revient au premier pas. La case n'y peut rien : seule la "
                    "correction de la ligne que la trace désigne répare ;</li>"
                    "<li>un paramètre que <code>reset()</code> refuse : <b>Reset</b> échoue de "
                    "nouveau ; <b>Restore defaults</b>, dans le menu de <b>Reset</b>, en sort. Case "
                    "cochée, le nombre est borné à 300 avant d'être envoyé, et la réinitialisation "
                    "réussit : la case contourne la faute, sans la réparer. La réparation est de "
                    "déclarer la limite dans la validation des paramètres, "
                    "<code>__post_init__()</code>, qui refuserait alors 400 voitures dès "
                    "<code>changeParameters()</code>.</li>"
                    "</ul>"
                ),
                run=self._exploreErrors,
                codeSource=(self.connectControls, self.breakSimulation),
                references=[("QSimulationEngine.restoreDefaults", edustem_doc_url(Engine, "restoreDefaults"))],
            ),
        ]
