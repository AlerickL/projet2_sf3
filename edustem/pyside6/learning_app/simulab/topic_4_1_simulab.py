"""Notion 4.1 : Simulab, l'application à onglets du moteur, et la base de ses panneaux.

La page crée la fenêtre de Simulab, sans panneau, et la range dans sa zone
de gauche. Elle présente ensuite la base des panneaux, `QSimulationPanel`,
membre par membre, puis le polymorphisme : la fenêtre ne connaît que la
base et appelle ses méthodes, et chaque panneau les redéfinit. Elle finit
par le refus de Python : la base, puis un panneau incomplet, ne
s'instancient pas, et le message nomme les méthodes manquantes.

Étapes couvertes : récapitulatif, la fenêtre d'une seule simulation
(`QMinimalBallsWindow`, notion 2.3), en plan ; la fenêtre de Simulab ; la
base en UML et ses trois sortes de méthodes ; l'identité et l'en-tête ; le
moteur et les méthodes fournies, les commandes envoyées par un panneau et
la fin d'une simulation (`simulationFinished`, `isFinished`) ; la vue et
la règle du grisage ; les exportations ; les paramètres, les options
d'affichage et le fichier de l'expérience, fournis ou redéfinissables ;
les signaux ; le polymorphisme ; la base refusée ; un panneau incomplet
refusé.

Code propre à la notion, au niveau du module : `QIncompleteBallsPanel`, un
panneau incomplet exprès.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met en pause les
moteurs des panneaux quand la page est cachée ; `_resetState` arrête et
détruit ces moteurs, puis retire et détruit la fenêtre de Simulab.

Chaque étape est une méthode de `QTopicSimulabTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from typing import override

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls
from ...simulab.widgets.q_simulab_window import QSimulabWindow
from ...simulab.widgets.q_simulation_panel import QSimulationPanel
from ...widgets.q_abstract_widget import QAbstractWidget
from ..common.doc_urls import edustem_doc_url
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .topic_2_3_window import QMinimalBallsWindow
from .uml_diagrams import uml_diagram

_AbstractMethodUrl = "https://docs.python.org/3/library/abc.html#abc.abstractmethod"
_FinalUrl = "https://docs.python.org/3/library/typing.html#typing.final"

# The three kinds of methods of the base, as its docstring gives them.
_KindsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Sorte</th><th>Dans la base</th><th>Dans un panneau</th><th>Si on l'oublie</th></tr>"
    "<tr><td><b>abstraite</b> : à redéfinir</td><td><code>@abstractmethod</code>, un corps vide</td>"
    "<td>obligatoire, avec <code>@override</code></td><td>Python refuse de créer le panneau, et nomme la "
    "méthode</td></tr>"
    "<tr><td><b>redéfinissable</b> : un comportement par défaut</td><td>un corps qui fait le "
    "défaut</td><td>facultative, avec <code>@override</code> ; elle peut appeler <code>super()</code></td>"
    "<td>le défaut s'applique</td></tr>"
    "<tr><td><b>fournie</b> : à ne pas redéfinir</td><td><code>@final</code></td><td>jamais redéfinie, "
    "seulement appelée</td><td>sans objet</td></tr>"
    "</table>"
)

# Where the window shows each text of the identity of a panel.
_IdentityTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Méthode</th><th>Ce qu'elle rend</th><th>Où Simulab l'affiche</th></tr>"
    "<tr><td><code>shortTitle()</code></td><td>le titre court, de quelques mots</td><td>l'onglet, le "
    "sous-menu <i>View › Simulation</i>, le titre de la fenêtre et la barre d'état</td></tr>"
    "<tr><td><code>longTitle()</code></td><td>le titre complet, sur une ligne</td><td>l'infobulle de "
    "l'onglet et le titre de la fenêtre des détails</td></tr>"
    "<tr><td><code>summary()</code></td><td>ce que le panneau permet d'observer, en une phrase</td>"
    "<td>l'en-tête, au-dessus du panneau</td></tr>"
    "<tr><td><code>description()</code></td><td>la description complète, en Markdown</td><td>la fenêtre "
    "des détails, ouverte par le bouton <i>Details…</i> de l'en-tête ou par <i>Help › Panel "
    "details…</i></td></tr>"
    "<tr><td><code>icon()</code></td><td>une <code>QIcon</code>, ou <code>None</code> pour aucune "
    "icône</td><td>l'onglet et le sous-menu <i>View › Simulation</i></td></tr>"
    "</table>"
)

# The rule of the greying, as the engine imposes it.
_GreyingTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>État de marche</th><th>Réglages qui réinitialisent</th><th>Réglages en direct</th>"
    "<th>Raison</th></tr>"
    "<tr><td>Arrêté, <code>RunState.Stopped</code> : avant le premier démarrage, en pause, et à la fin "
    "d'une simulation</td>"
    "<td>actifs</td><td>actifs</td><td>le moteur ne tourne pas : tout changement est sûr</td></tr>"
    "<tr><td>En marche, <code>RunState.Running</code></td><td>grisés</td><td>actifs</td><td>une "
    "réinitialisation arrête le moteur et revient à l'état initial : un clic effacerait ce qui a été simulé sous "
    "les yeux de l'utilisateur</td></tr>"
    "<tr><td>Erreur, <code>RunState.Error</code></td><td>grisés</td><td>grisés</td><td>la simulation ne "
    "calcule plus : un réglage n'y aurait aucun effet visible ; seule une réinitialisation en sort, le "
    "bouton <b>Reset</b> du panneau de commande (notion 3.6)</td></tr>"
    "</table>"
)

# The methods of exportation and importation, and what the window does with each.
_ExportsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Méthode</th><th>Ce qu'elle rend</th><th>La commande de Simulab</th><th>Le fichier</th></tr>"
    "<tr><td><code>exportStateTable(state)</code></td><td>l'état figé <code>state</code> en une table, une "
    "ligne par élément (une balle, un nœud)</td><td><i>File › Export state</i></td><td>un CSV, suffixe "
    "<code>state</code></td></tr>"
    "<tr><td><code>exportPlotTables()</code></td><td>une table par graphique, sous une clé</td><td><i>File › "
    "Export plot data</i></td><td>un CSV par graphique, la clé pour suffixe</td></tr>"
    "<tr><td><code>exportImages()</code></td><td>des <code>QImage</code>, chacune sous une clé</td><td><i>File "
    "› Export images</i> ; <i>Edit › Copy image</i> prend la première</td><td>un PNG par image, la clé pour "
    "suffixe</td></tr>"
    "<tr><td><code>exportedFilePrefix()</code></td><td>le début du nom des fichiers</td><td>chaque "
    "exportation</td><td><code>&lt;préfixe&gt;_&lt;date&gt;_&lt;heure&gt;_&lt;suffixe&gt;</code></td></tr>"
    "</table>"
)

# The methods of the parameters.
_ParametersTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Méthode</th><th>Sorte</th><th>Ce qu'elle fait</th><th>La commande de Simulab</th></tr>"
    "<tr><td><code>showParameters(parameters)</code></td><td>redéfinissable, un slot</td><td>montre les "
    "paramètres reçus dans les widgets du panneau ; par défaut, rien</td><td>aucune : la base la branche "
    "sur <code>parametersChanged</code> du moteur</td></tr>"
    "<tr><td><code>exportParameters()</code></td><td>fournie</td><td>rend les paramètres du moteur en "
    "dictionnaire, ou <code>None</code> sans paramètres</td><td>aucune seule : le fichier de "
    "l'expérience les contient</td></tr>"
    "<tr><td><code>importParameters(values)</code></td><td>fournie</td><td>applique "
    "<code>values</code> au moteur, tout ou rien</td><td>aucune seule : un fichier les applique</td></tr>"
    "</table>"
)

# The methods of the display options and of the experiment file.
_ViewTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Méthode</th><th>Sorte</th><th>Ce qu'elle fait</th><th>La commande de Simulab</th></tr>"
    "<tr><td><code>exportView()</code></td><td>redéfinissable</td><td>rend les options d'affichage en "
    "dictionnaire ; par défaut, <code>None</code></td><td>à l'ajout, la fenêtre retient ces "
    "options</td></tr>"
    "<tr><td><code>importView(values)</code></td><td>redéfinissable</td><td>applique des options "
    "d'affichage ; par défaut, rien</td><td><i>Edit › Restore defaults</i> rétablit les options "
    "retenues</td></tr>"
    "<tr><td><code>exportExperiment()</code></td><td>fournie</td><td>rend le fichier de l'expérience : "
    "les paramètres, les options, une version</td><td><i>File › Export experiment…</i>, un JSON</td></tr>"
    "<tr><td><code>importExperiment(document)</code></td><td>fournie</td><td>vérifie un fichier, puis "
    "l'applique, tout ou rien</td><td><i>File › Import experiment…</i></td></tr>"
    "</table>"
)

# What the window calls, and when: the polymorphism in one table.
_CallsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Quand</th><th>La fenêtre appelle</th><th>Pour</th></tr>"
    "<tr><td>à l'ajout, <code>addSimulationPanel(panel)</code></td><td><code>exportView()</code>, "
    "<code>engine()</code>, <code>updateSettings(runState)</code>, <code>icon()</code>, "
    "<code>shortTitle()</code>, <code>longTitle()</code>, <code>summary()</code></td><td>retenir les "
    "options d'affichage de départ, griser les réglages, créer l'onglet, son en-tête et son entrée de "
    "menu ; brancher <code>parameterChanged</code> et <code>messageRequested</code> à la barre "
    "d'état</td></tr>"
    "<tr><td>quand l'onglet devient courant</td><td><code>engine()</code> du panneau quitté, puis "
    "<code>engine()</code>, <code>view()</code>, <code>shortTitle()</code>, "
    "<code>exportParameters()</code>, <code>exportView()</code> du nouveau</td><td>mettre en pause le "
    "moteur quitté ; brancher le panneau de commande sur le moteur et la vue ; titrer la fenêtre ; "
    "activer ou griser les commandes du fichier de l'expérience</td></tr>"
    "<tr><td><i>Edit › Restore defaults</i></td><td><code>restoreDefaults()</code> du panneau de "
    "commande, puis <code>importView()</code> du panneau</td><td>rétablir la configuration et les "
    "paramètres par défaut du moteur, réinitialiser, puis rétablir les options retenues à l'ajout</td></tr>"
    "<tr><td>à chaque commande d'un menu</td><td>la méthode de la commande : "
    "<code>exportStateTable()</code>, <code>exportImages()</code>, <code>checkSimulation()</code>, "
    "<code>description()</code>…</td><td>produire le contenu, que la fenêtre écrit ou affiche</td></tr>"
    "<tr><td>à la fermeture de la fenêtre</td><td><code>shutdown()</code>, de chaque panneau</td><td>arrêter "
    "chaque moteur pour de bon</td></tr>"
    "</table>"
)


class QIncompleteBallsPanel(QSimulationPanel[BouncingBalls]):
    """Incomplet exprès : il ne redéfinit que les quatre textes d'identité."""

    @override
    def shortTitle(self) -> str:
        return "Balles"

    @override
    def longTitle(self) -> str:
        return "Des balles qui rebondissent dans une boîte"

    @override
    def summary(self) -> str:
        return "Des balles tombent et rebondissent sur les parois d'une boîte."

    @override
    def description(self) -> str:
        return "# Des balles qui rebondissent"


class QTopicSimulabTab(QWidget):
    """Onglet de la notion 4.1 : Simulab et la base de ses panneaux.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        simulab: La fenêtre de Simulab, créée par `createSimulab`, ou None
            avant elle.
        simulabLayout: Le layout de la zone de gauche qui reçoit la fenêtre.
        readout: La lecture sous la fenêtre (outil présenté en 1.1).
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Simulab et la base des panneaux"
    TabToolTip = "QSimulabWindow et QSimulationPanel : la fenêtre ne connaît que la base, chaque panneau la redéfinit"
    RecommendedPanelWidth = 760
    Objective = (
        "Connaître Simulab, l'application à onglets du moteur, et la base de ses panneaux : ce que la "
        "fenêtre appelle, ce que chaque panneau redéfinit, et pourquoi Python refuse un panneau incomplet."
    )
    KeyConcepts = [
        "<b>Simulab</b> : une fenêtre, une simulation par onglet ; chaque onglet est un panneau.",
        "<b>Base des panneaux</b> : la classe abstraite dont dérive chaque panneau.",
        "<b>Méthode abstraite, redéfinissable, fournie</b> : ce qu'un panneau doit, peut, ne doit pas "
        "redéfinir.",
        "<b>En-tête</b> : le sommaire du panneau et son bouton de détails, ajoutés par la fenêtre.",
        "<b>Table et champ</b> : la forme d'une exportation, une colonne de fichier CSV par champ.",
        "<b>Fichier de l'expérience</b> : les paramètres et les options d'affichage, écrits et lus par la "
        "base.",
        "<b>Polymorphisme</b> : un appel écrit pour la base exécute la redéfinition du panneau réel.",
        "<b>Commandes d'un panneau</b> : un panneau peut démarrer, suspendre et réinitialiser son moteur ; "
        "une simulation qui a une fin s'arrête d'elle-même, et le moteur l'annonce.",
    ]
    KeyApis = [
        "QSimulabWindow", "QSimulabWindow.controlPanel", "QSimulationPanel", "QSimulationPanel.engine",
        "QSimulationPanel.checkSimulation", "QSimulationPanel.shutdown", "QSimulationPanel.view",
        "QSimulationPanel.updateSettings", "QSimulationPanel.exportStateTable",
        "QSimulationPanel.exportPlotTables", "QSimulationPanel.exportImages",
        "QSimulationPanel.showParameters", "QSimulationPanel.exportParameters",
        "QSimulationPanel.importParameters", "QSimulationPanel.exportView", "QSimulationPanel.importView",
        "QSimulationPanel.exportExperiment", "QSimulationPanel.importExperiment",
        "QSimulationPanel.exportedFilePrefix", "QSimulationPanel.parameterChanged",
        "QSimulationPanel.messageRequested", "QSimulationEngine.simulationFinished",
        "QSimulationEngine.isFinished",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.simulab: QSimulabWindow | None = None
        self.readout = QReadoutLabel()

        self.simulabLayout = QVBoxLayout()
        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addLayout(self.simulabLayout, 1)
        contentLayout.addWidget(self.readout)

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Arrête et détruit les moteurs des panneaux, puis retire et détruit la fenêtre de Simulab."""
        shutDownEngines(self)
        if self.simulab is not None:
            self.simulab.setParent(None)
            self.simulab.deleteLater()
        self.simulab = None
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def _recapOnly(self) -> None:
        """Un plan de classe : rien ne s'exécute."""

    def createSimulab(self) -> None:
        """Crée la fenêtre de Simulab, sans panneau, et la range dans la page."""
        self.simulab = QSimulabWindow()
        self.simulabLayout.addWidget(self.simulab)

    def _baseOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _identityOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _engineOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _settingsOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _exportsOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _parametersOnly(self) -> None:
        """Un tableau : rien ne s'exécute."""

    def _viewOnly(self) -> None:
        """Un tableau : rien ne s'exécute."""

    def _signalsOnly(self) -> None:
        """Un diagramme : rien ne s'exécute."""

    def _polymorphismOnly(self) -> None:
        """Un diagramme et un tableau : rien ne s'exécute."""

    def tryBasePanel(self) -> None:
        """Essaie de créer un panneau de la base, puis écrit l'erreur."""
        try:
            QSimulationPanel(BouncingBalls())
        except TypeError as error:
            self.readout.setText(
                f"QSimulationPanel(BouncingBalls()) -> TypeError : {error}"
            )

    def tryIncompletePanel(self) -> None:
        """Essaie de créer le panneau incomplet, puis écrit l'erreur dans la lecture."""
        try:
            QIncompleteBallsPanel(BouncingBalls())
        except TypeError as error:
            self.readout.setText(
                f"QIncompleteBallsPanel(BouncingBalls()) -> TypeError : {error}"
            )

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Outline = QStepWalkthrough.ClassOutline
        Panel = QSimulationPanel
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : une fenêtre pour une simulation",
                explanation=(
                    "Rien de nouveau : la fenêtre minimale de la notion 2.3, en plan. La classe "
                    "<code>QMinimalBallsWindow</code> crée un moteur, une vue et un panneau de "
                    "commande, les branche, puis arrête le moteur dans <code>closeEvent()</code>. Elle montre une seule simulation, et tout son code "
                    "lui est propre : une autre simulation demande une autre fenêtre."
                    "<br><br>Ce chapitre présente <b>Simulab</b>, l'application à onglets du "
                    "moteur : une fenêtre, une simulation par onglet. La fenêtre fournit une fois ce "
                    "qui est commun à toutes : les menus, le panneau de commande, la barre d'état, les "
                    "exportations. Chaque onglet fournit ce qui est propre à sa simulation. Simulab "
                    "réunit ainsi plusieurs simulations dans un même tableau : c'est le tableau "
                    "d'intégration du projet 2."
                ),
                run=self._recapOnly,
                codeSource=(Outline(QMinimalBallsWindow),),
            ),
            QStepWalkthrough.Step(
                title="La fenêtre de Simulab : QSimulabWindow",
                explanation=(
                    "La classe <code>QSimulabWindow</code>, du module "
                    "<code>edustem.pyside6.simulab.widgets.q_simulab_window</code>, est la fenêtre "
                    "de Simulab : une <code>QMainWindow</code>. Son constructeur ne reçoit que son "
                    "parent. Elle s'ouvre sans onglet : un texte d'accueil, en anglais comme tous ses "
                    "textes, dit d'ajouter chaque panneau par <code>addSimulationPanel()</code> "
                    "(notion 4.2)."
                    + QStepWalkthrough.DiagramMarker +
                    "Ce qu'elle contient déjà :"
                    "<ul>"
                    "<li>cinq menus, <i>File</i>, <i>Edit</i>, <i>Simulation</i>, <i>View</i> et "
                    "<i>Help</i>. Sans panneau, seules <i>Quit</i>, <i>Open export folder</i>, "
                    "<i>Keyboard shortcuts</i> et <i>About Simulab</i> sont actives ;</li>"
                    "<li>un seul panneau de commande, le <code>QSimulationControlPanel</code> de la "
                    "notion 1.3, en bande sous les onglets. Ses menus l'appellent <i>Control "
                    "panel</i>, et la méthode <code>controlPanel()</code> le rend. Il pilote le "
                    "moteur de l'onglet courant ; sans onglet, il reste inactif. La petite flèche de "
                    "son bouton <b>Reset</b> ouvre un menu (notion 1.3), dont la notion 4.3 montre "
                    "l'effet sur un panneau ;</li>"
                    "<li>une barre d'état, qui annoncera chaque action.</li>"
                    "</ul>"
                    "Les autres méthodes du diagramme gèrent les panneaux, un par onglet : "
                    "<code>panels()</code> les rend dans l'ordre des onglets, "
                    "<code>currentPanel()</code> rend celui de l'onglet courant, ou <code>None</code>, "
                    "et <code>setCurrentPanel(panel)</code> change d'onglet. Leur type, "
                    "<code>QSimulationPanel</code>, est la base des panneaux (étape suivante)."
                    "<br><br><i>Essai</i> : ouvrez les menus de la fenêtre, et repérez les commandes "
                    "grisées."
                    "<br><br><i>Pour l'exemple</i> : la page range la fenêtre dans "
                    "<code>self.simulabLayout</code>, un <code>QVBoxLayout</code> de sa zone de "
                    "gauche. Dans un layout, une <code>QMainWindow</code> devient un widget enfant, avec "
                    "ses menus et sa barre d'état. Dans une application, elle reste seule : "
                    "<code>show()</code> l'ouvre dans sa propre fenêtre. Ses raccourcis clavier "
                    "restent actifs tant que la page est visible : la barre d'espace, par exemple, "
                    "démarre ou arrête la simulation courante."
                ),
                run=self.createSimulab,
                diagram=uml_diagram("simulab-window"),
                references=[
                    ("QSimulabWindow", edustem_doc_url(QSimulabWindow)),
                    ("QSimulabWindow.controlPanel", edustem_doc_url(QSimulabWindow, "controlPanel")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La base des panneaux : QSimulationPanel",
                explanation=(
                    "Chaque onglet de Simulab est un <b>panneau</b>, un widget écrit pour sa "
                    "simulation : sa vue, ses réglages, ses mesures. Ce chapitre l'appelle le "
                    "<b>panneau de Simulab</b>, pour le distinguer du panneau de commande. Chaque "
                    "panneau dérive de la classe abstraite <code>QSimulationPanel</code>, du module "
                    "<code>edustem.pyside6.simulab.widgets.q_simulation_panel</code>. La fenêtre "
                    "ne connaît que cette base : elle n'a jamais importé un panneau particulier."
                    "<br><br>La base dérive de <code>QAbstractWidget</code> (notion 2.2), un "
                    "<code>QWidget</code> où <code>@abstractmethod</code> agit. Sur un "
                    "<code>QWidget</code> ordinaire, le décorateur reste sans effet : PySide6 créerait "
                    "l'objet sans vérifier ses méthodes abstraites. Elle est générique, "
                    "comme le moteur (notion 1.2) : son paramètre de type, <code>Sim</code>, est la "
                    "classe de la simulation, bornée par <code>Simulation[Any, Any]</code>, une "
                    "simulation quels que soient son état et ses paramètres (notion 2.1). Un panneau "
                    "des balles dérivera de <code>QSimulationPanel[BouncingBalls]</code>. La base est "
                    "mince : elle crée le moteur et le garde, sans ajouter aucun widget ni imposer "
                    "aucune disposition."
                    "<br><br><b>Trois sortes de méthodes.</b> En Python, une classe dérivée peut "
                    "redéfinir toute méthode. Ce qui compte est l'intention de la base, que dit un "
                    "décorateur :<br>" + _KindsTable +
                    "<br><br>Le contrat <code>Simulation</code> (notion 1.1) a déjà les deux "
                    "premières sortes : quatre membres abstraits, et une propriété redéfinissable, "
                    "<code>finished</code>, qui rend <code>False</code> par défaut." +
                    "<br><br>Le décorateur <code>@final</code>, du module <code>typing</code>, "
                    "n'empêche rien à l'exécution. Il documente l'intention, et un vérificateur de "
                    "types, comme celui d'un éditeur de code, signale la redéfinition. Le décorateur "
                    "<code>@override</code> (notion 1.1) marque chaque redéfinition du panneau. Comme "
                    "pour <code>@final</code>, c'est le vérificateur de types qui signale un nom mal "
                    "écrit ; Python n'en dit rien. À l'exécution, une méthode abstraite mal écrite "
                    "fait échouer la création du panneau (étape suivante) ; une méthode redéfinissable "
                    "mal écrite est ignorée sans bruit, et le défaut s'applique."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme range les méthodes par sorte, un compartiment chacune : "
                    "<i>abstract</i> (abstraites), en italique, <i>overridable</i> (redéfinissables) "
                    "et <i>provided</i> (fournies). Les diagrammes "
                    "ne montrent aucun décorateur : le titre du compartiment dit la sorte. Simulab a "
                    "sa couleur, olive. L'étape suivante montre ce que fait Python d'une classe à "
                    "qui il reste une méthode abstraite ; les autres présentent les méthodes par "
                    "groupe."
                ),
                run=self._baseOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel"),
                references=[
                    ("QSimulationPanel", edustem_doc_url(Panel)),
                    ("QAbstractWidget", edustem_doc_url(QAbstractWidget)),
                    ("abc.abstractmethod", _AbstractMethodUrl),
                    ("typing.final", _FinalUrl),
                ],
            ),
            QStepWalkthrough.Step(
                title="Python refuse la base",
                explanation=(
                    "Une classe à qui il reste une méthode abstraite ne s'instancie pas. La méthode "
                    "<code>tryBasePanel()</code> essaie de créer un panneau de la base elle-même, avec "
                    "une simulation des balles à ses paramètres par défaut (notion 2.1). L'appel lève "
                    "<code>TypeError</code> : le bloc <code>except</code> le reçoit et en écrit le "
                    "message dans la lecture (notion 1.1)."
                    "<br><br>Le message nomme la classe, puis ses méthodes abstraites, en ordre "
                    "alphabétique : les neuf de la base. La vérification précède toute construction : "
                    "aucun moteur n'est créé. Les méthodes redéfinissables et fournies n'y paraissent "
                    "pas : elles ont un corps. Les étapes suivantes présentent ces méthodes par "
                    "groupe ; la dernière revient au refus, sur un panneau à moitié écrit."
                ),
                run=self.tryBasePanel,
                references=[("abc.abstractmethod", _AbstractMethodUrl)],
            ),
            QStepWalkthrough.Step(
                title="L'identité et l'en-tête",
                explanation=(
                    "Quatre méthodes abstraites rendent les textes d'identité du panneau, et une "
                    "méthode redéfinissable rend son icône :<br>" + _IdentityTable +
                    "<br><br>Les quatre textes ne sont jamais vides. Les trois premiers tiennent sur "
                    "une ligne, sans saut de ligne. Une description longue se lit souvent d'un fichier "
                    "<code>description.md</code>, placé à côté du module du panneau : c'est le cas du "
                    "panneau rangé dans le paquet des balles (notion 2.3). Par défaut, "
                    "<code>icon()</code> rend <code>None</code> : l'onglet n'a pas d'icône."
                    + QStepWalkthrough.DiagramMarker +
                    "<b>L'en-tête.</b> Au-dessus de chaque panneau, la fenêtre ajoute un bandeau d'une "
                    "ligne : le sommaire, <code>summary()</code>, puis le bouton <i>Details…</i>. "
                    "C'est le seul élément que Simulab impose à l'écran d'un panneau. Un sommaire trop "
                    "long y est coupé, et son infobulle montre le texte entier."
                ),
                run=self._identityOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-identity"),
                references=[
                    ("QSimulationPanel.summary", edustem_doc_url(Panel, "summary")),
                    ("QSimulationPanel.description", edustem_doc_url(Panel, "description")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le moteur : créé par la base, et les méthodes fournies",
                explanation=(
                    "Le constructeur de la base reçoit la simulation, puis le parent Qt. Le "
                    "constructeur d'un panneau crée sa simulation et la passe à la base en premier, "
                    "par <code>super().__init__(simulation, parent)</code>. Le code de la base, dont "
                    "le panneau hérite, fait alors deux choses. Il range une copie de la simulation "
                    "de départ, faite par <code>copy.deepcopy()</code> de Python, une copie de "
                    "l'objet et de tout ce qu'il contient, tableaux compris : elle ne sert qu'à "
                    "<code>checkSimulation()</code>, plus bas. Puis il crée le moteur, qui reçoit la "
                    "simulation elle-même, et dont le panneau est le parent Qt. Le moteur part à "
                    "l'arrêt, à la configuration que propose la simulation par "
                    "<code>engineConfig()</code> (notion 2.1) : le panneau ne règle pas le moteur. "
                    "La base retient aussi le nom de la classe de la simulation, pour le fichier de "
                    "l'expérience (étape « Les options d'affichage et le fichier »). Le code que "
                    "vous écrivez dans le panneau ne doit garder aucune référence à la simulation : "
                    "elle vit dans le fil du moteur, et l'interface n'y touche que par le moteur, "
                    "<code>changeParameters()</code> pour un paramètre (notion 2.3), "
                    "<code>modify()</code> pour une action ponctuelle (notion 1.2)."
                    + QStepWalkthrough.DiagramMarker +
                    "Le losange plein marque une composition (synthèse du chapitre 2) : le panneau "
                    "crée le moteur et le garde seul, et le moteur disparaît avec lui. Le rôle "
                    "<code>- engine</code> nomme l'attribut privé qui le garde, <code>__engine</code> "
                    "dans le code, sans ses deux soulignés. Les deux <code>1</code> disent qu'un "
                    "panneau a exactement un moteur, et qu'un moteur a exactement un panneau "
                    "propriétaire. Trois méthodes fournies s'en servent :"
                    "<ul>"
                    "<li><code>engine()</code> rend le moteur, seul chemin vers la simulation. Le "
                    "panneau s'en sert pour modifier la simulation et suivre ses instantanés ; la "
                    "fenêtre, pour le panneau de commande, les menus et la barre d'état ;</li>"
                    "<li><code>checkSimulation()</code> vérifie la simulation de départ par "
                    "<code>checkSimulation()</code> (notion 1.1), et rend la liste des règles "
                    "enfreintes. Elle passe une copie neuve de la copie de départ : "
                    "<code>checkSimulation()</code> fait avancer et réinitialise ce qu'elle reçoit, "
                    "et la copie de départ doit rester intacte pour la vérification suivante. La "
                    "simulation du moteur n'est ni touchée ni suspendue. La commande <i>Simulation › "
                    "Check simulation…</i> l'appelle ;</li>"
                    "<li><code>shutdown()</code> arrête le moteur et son fil, pour de bon (notion "
                    "1.2). La fenêtre l'appelle pour chaque panneau à sa fermeture.</li>"
                    "</ul>"
                    "<b>Démarrer, suspendre, finir.</b> Le panneau de Simulab peut aussi démarrer, "
                    "suspendre ou réinitialiser son moteur, par <code>engine().start()</code>, "
                    "<code>pause()</code> ou <code>reset()</code> (notion 1.2) ; le panneau de "
                    "commande, les menus et la barre d'état suivent d'eux-mêmes, par "
                    "<code>runStateChanged</code>. Une simulation qui a une fin, par sa propriété "
                    "<code>finished</code>, s'arrête d'elle-même : le moteur émet alors son signal "
                    "<code>simulationFinished</code>, sa méthode <code>isFinished()</code> rend "
                    "<code>True</code> jusqu'à la livraison qui suit une réinitialisation (la notion 4.4 "
                    "dit pourquoi), et Simulab grise <i>Start</i>, <i>Step</i> et <i>Tick</i>."
                ),
                run=self._engineOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-engine"),
                references=[
                    ("QSimulationPanel.engine", edustem_doc_url(Panel, "engine")),
                    ("QSimulationPanel.checkSimulation", edustem_doc_url(Panel, "checkSimulation")),
                    ("QSimulationPanel.shutdown", edustem_doc_url(Panel, "shutdown")),
                    ("QSimulationEngine.simulationFinished",
                     edustem_doc_url(QSimulationEngine, "simulationFinished")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La vue et le grisage : view(), updateSettings()",
                explanation=(
                    "La méthode abstraite <code>view()</code> rend la vue de la simulation, une "
                    "<code>QSimulationView</code> (notion 2.2), ou <code>None</code>. La fenêtre la "
                    "passe au panneau de commande par <code>setView()</code>, qui compte ses images "
                    "(notion 2.3). Avec <code>None</code>, aucune image n'est comptée, par exemple "
                    "pour une vue d'une autre bibliothèque."
                    "<br><br>La méthode abstraite <code>updateSettings(runState)</code> active ou "
                    "grise les réglages du panneau selon l'état de marche du moteur (notion 1.2). "
                    "C'est un slot : la base le branche sur <code>runStateChanged</code>, et la "
                    "fenêtre l'appelle une première fois à l'ajout du panneau. Seul le panneau sait "
                    "quels widgets sont des réglages, et quel paramètre chacun change. Un réglage "
                    "<b>réinitialise</b> s'il change un champ marqué <code>reset</code> (notion 2.1) ; "
                    "sinon, il s'applique <b>en direct</b>, au pas suivant. Un réglage qui réinitialise "
                    "arrête le moteur, qui passe à l'état de marche Arrêté "
                    "(<code>RunState.Stopped</code>), et ramène la simulation à son état initial "
                    "(notion 1.2) : il ne la relance pas. La règle découle du moteur :<br>"
                    + _GreyingTable +
                    "<br><br>Un réglage qui réinitialise fait sortir une simulation finie de sa fin "
                    "(notion 4.4, étape « Lancer : changer le tir, réinitialiser, puis start() »)."
                ),
                run=self._settingsOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-settings"),
                references=[
                    ("QSimulationPanel.view", edustem_doc_url(Panel, "view")),
                    ("QSimulationPanel.updateSettings", edustem_doc_url(Panel, "updateSettings")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les exportations : tables et images",
                explanation=(
                    "Le panneau rend le contenu ; la fenêtre fait le fichier : son nom, son dossier, "
                    "son écriture et ses erreurs. Le nom d'une méthode d'exportation commence par "
                    "<code>export</code>, celui d'une méthode d'importation par <code>import</code>."
                    "<br><br><b>Table et champ.</b> Une <b>table</b> est un dictionnaire de tableaux "
                    "numpy à une dimension, tous de même longueur. Chaque entrée est un <b>champ</b> : "
                    "sa clé, un texte, nomme le champ, et son tableau en donne les valeurs. La fenêtre "
                    "écrit une table dans un fichier CSV, un champ par colonne, une ligne par élément "
                    "ou par instant :<br>" + _ExportsTable +
                    "<br><br>Une méthode abstraite qui rend une valeur peut rendre <code>None</code> "
                    "quand le panneau n'offre pas ce service : rien à exporter. Seuls les quatre textes "
                    "d'identité rendent toujours un texte. La fenêtre en tient compte : la commande "
                    "reste active, et un message de la barre d'état dit que le panneau n'exporte rien. "
                    "Le panneau de la notion 4.2 rend <code>None</code> partout ; celui de la notion 4.3 "
                    "rend chaque valeur. Une exception levée par une exportation n'arrête pas Simulab : "
                    "la barre d'état l'affiche en rouge."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme montre aussi, après les exportations, les méthodes des paramètres, "
                    "des options d'affichage et du fichier : les deux étapes suivantes les présentent."
                    "<br><br>La méthode redéfinissable <code>exportedFilePrefix()</code> rend, par défaut, "
                    "le titre court en minuscules, sans accents, chaque suite d'autres caractères "
                    "qu'une lettre ou un chiffre devenue un trait d'union, sans trait d'union au début "
                    "ni à la fin : « Balles (complet) » donne <code>balles-complet</code>."
                ),
                run=self._exportsOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-exports"),
                references=[
                    ("QSimulationPanel.exportStateTable", edustem_doc_url(Panel, "exportStateTable")),
                    ("QSimulationPanel.exportedFilePrefix", edustem_doc_url(Panel, "exportedFilePrefix")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les paramètres : fournis par la base",
                explanation=(
                    "Les paramètres de la simulation vivent dans le moteur, et la simulation les "
                    "déclare (notion 2.1). La base sait donc les écrire et les lire elle-même : un "
                    "panneau n'écrit rien pour eux, sauf leur affichage dans ses widgets. Trois "
                    "méthodes s'en occupent, aucune abstraite :<br>" + _ParametersTable +
                    "<br><br>Le moteur émet <code>parametersChanged</code> à chaque changement de ses "
                    "paramètres, quelle qu'en soit la cause : un réglage, un fichier, le retour aux "
                    "valeurs par défaut. La base y branche <code>showParameters()</code> : les widgets "
                    "suivent. La notion 4.2 la redéfinit ; la notion 4.3 se sert des deux méthodes "
                    "fournies. Une valeur refusée par <code>importParameters()</code> lève "
                    "<code>ValueError</code>, et rien n'est changé."
                ),
                run=self._parametersOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-parameters"),
                references=[
                    ("QSimulationPanel.showParameters", edustem_doc_url(Panel, "showParameters")),
                    ("QSimulationPanel.exportParameters", edustem_doc_url(Panel, "exportParameters")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les options d'affichage et le fichier",
                explanation=(
                    "Les options d'affichage d'un panneau lui sont propres : une trace, des flèches, un "
                    "fond. Elles ne changent jamais la simulation, et seul le panneau les connaît : la "
                    "base ne peut pas les écrire à sa place. Quatre méthodes, aucune abstraite, s'en "
                    "occupent, avec le fichier de l'expérience :<br>" + _ViewTable +
                    "<br><br><b>Le fichier de l'expérience.</b> Il décrit une expérience, en JSON : un "
                    "format et une version, le nom de la classe de la simulation, ses paramètres, et "
                    "les options d'affichage du panneau. La configuration du moteur n'y va pas : elle "
                    "change l'allure de la simulation, pas son résultat. La notion 4.3 en montre le "
                    "contenu. Les deux commandes sont actives pour un panneau qui a des paramètres ou "
                    "des options d'affichage ; l'importation, seulement à l'arrêt, car un paramètre "
                    "peut réinitialiser la simulation."
                    "<br><br><b>Les valeurs par défaut.</b> La commande <i>Edit › Restore "
                    "defaults</i> ramène la simulation telle qu'au départ : la configuration et les "
                    "paramètres par défaut du moteur, l'état initial, puis les options d'affichage que "
                    "le panneau avait à l'ajout. Le menu du bouton <b>Reset</b> du panneau de commande "
                    "offre la même commande (notion 4.3)."
                    "<br><br>Une exception levée par l'importation n'arrête pas Simulab : la barre "
                    "d'état l'affiche en rouge, et rien n'est changé. La notion 4.3 se sert de chaque "
                    "méthode du tableau."
                ),
                run=self._viewOnly,
                codeSource=(),
                references=[
                    ("QSimulationPanel.exportView", edustem_doc_url(Panel, "exportView")),
                    ("QSimulationPanel.exportExperiment", edustem_doc_url(Panel, "exportExperiment")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les signaux : parameterChanged et messageRequested",
                explanation=(
                    "La base déclare deux signaux, que le panneau émet et que la fenêtre relie à sa "
                    "barre d'état, à l'ajout du panneau :"
                    "<ul>"
                    "<li><code>parameterChanged(label, value)</code>, obligatoire : le slot d'un "
                    "réglage l'émet juste après avoir changé un paramètre par le moteur, "
                    "<code>engine().changeParameters(…)</code> (notion 2.3), avec le nom du paramètre "
                    "et sa nouvelle valeur, mise en forme. La barre d'état affiche un message "
                    "temporaire, <code>label: value</code> ;</li>"
                    "<li><code>messageRequested(text)</code>, facultatif : le panneau l'émet pour "
                    "annoncer une action qui lui est propre, comme « Trace effacée », ou une valeur "
                    "refusée. La barre d'état affiche le texte. Une telle annonce ne dit aucun "
                    "changement de paramètre : elle n'émet jamais <code>parameterChanged</code>.</li>"
                    "</ul>"
                    + QStepWalkthrough.DiagramMarker +
                    "La base ne peut pas forcer l'émission d'un signal. La fonction "
                    "<code>checkPanel()</code> la vérifie (notion 4.2). Les deux signaux portent des "
                    "textes : la fenêtre les affiche tels quels."
                ),
                run=self._signalsOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panel-signals"),
                references=[
                    ("QSimulationPanel.parameterChanged", edustem_doc_url(Panel, "parameterChanged")),
                    ("QSimulationPanel.messageRequested", edustem_doc_url(Panel, "messageRequested")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le polymorphisme : la fenêtre ne connaît que la base",
                explanation=(
                    "Le code de la fenêtre est écrit une fois, pour la base. Par exemple, "
                    "<i>File › Export state</i> exécute "
                    "<code>table = panel.exportStateTable(snapshot.state)</code>, où "
                    "<code>panel</code> est annoté <code>QSimulationPanel[Any]</code>. À l'appel, "
                    "Python cherche la méthode dans la classe réelle de l'objet, celle du panneau de "
                    "l'onglet courant, puis dans ses classes de base. Le même appel exécute donc la "
                    "redéfinition de chaque panneau : c'est le <b>polymorphisme</b>. Un panneau des "
                    "balles rend une table de balles, un panneau du trafic une table de voitures ; un "
                    "panneau qui n'exporte rien rend <code>None</code>, et la fenêtre l'annonce. "
                    "L'annotation <code>QSimulationPanel[Any]</code> ne joue aucun rôle à "
                    "l'exécution : elle dit au vérificateur de types que <code>panel</code> a les "
                    "méthodes de la base, et Python choisit la méthode d'après l'objet lui-même."
                    "<br><br>La base elle-même profite du polymorphisme. Son code appelle des "
                    "méthodes par <code>self</code>, et c'est la redéfinition du panneau qui "
                    "s'exécute. Elle branche <code>runStateChanged</code> sur "
                    "<code>self.updateSettings</code> : à chaque état de marche, c'est la règle du "
                    "grisage du panneau qui s'applique. Le défaut de "
                    "<code>exportedFilePrefix()</code> appelle <code>self.shortTitle()</code>, le titre "
                    "du panneau. La notion 4.3 le montre sur un panneau dérivé d'un autre."
                    "<br><br>Ce que la fenêtre appelle, et quand :<br>" + _CallsTable +
                    "<br><br>Ajouter une simulation à Simulab ne touche donc pas à la fenêtre : on "
                    "écrit un panneau, puis on l'ajoute. Le moteur fait de même avec une simulation : "
                    "il n'appelle que le contrat <code>Simulation</code> (notion 1.1)."
                    + QStepWalkthrough.DiagramMarker +
                    "La fenêtre possède ses panneaux : <code>addSimulationPanel()</code> les range "
                    "dans ses onglets, qui en deviennent les parents Qt, et ils disparaissent avec "
                    "elle. D'où le losange plein, et la multiplicité <code>0..*</code> du côté des "
                    "panneaux : aucun, un ou plusieurs."
                ),
                run=self._polymorphismOnly,
                codeSource=(),
                diagram=uml_diagram("simulab-panels"),
                references=[
                    ("QSimulabWindow.addSimulationPanel", edustem_doc_url(QSimulabWindow, "addSimulationPanel")),
                    ("QSimulabWindow.currentPanel", edustem_doc_url(QSimulabWindow, "currentPanel")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Python refuse un panneau incomplet",
                explanation=(
                    "La classe <code>QIncompleteBallsPanel</code>, écrite pour ce guide, est "
                    "incomplète exprès. Elle dérive de <code>QSimulationPanel[BouncingBalls]</code>, "
                    "et ne redéfinit que les quatre textes d'identité, chacun marqué "
                    "<code>@override</code>. Python accepte sa définition : il ne vérifie les "
                    "méthodes abstraites qu'à la création d'une instance. Sans constructeur à lui, "
                    "il hérite de celui de la base : il reçoit donc la simulation, contrairement aux "
                    "panneaux des notions 4.2 et 4.3, dont le constructeur ne prend que le parent. La "
                    "méthode <code>tryIncompletePanel()</code> essaie d'en créer une instance."
                    "<br><br>Le message nomme cette fois les cinq méthodes qui restent abstraites : "
                    "<code>shortTitle</code>, <code>longTitle</code>, <code>summary</code> et "
                    "<code>description</code> en ont disparu. Il dit ce qui manque encore au panneau. "
                    "Le panneau de la notion 4.2 redéfinit les neuf."
                ),
                run=self.tryIncompletePanel,
                codeSource=(QIncompleteBallsPanel, self.tryIncompletePanel),
                references=[("QSimulationPanel", edustem_doc_url(Panel))],
            ),
        ]

