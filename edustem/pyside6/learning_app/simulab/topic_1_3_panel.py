"""Notion 1.3 : ce que le panneau de commande fournit, branché sur le moteur des aiguilles.

Le panneau de commande (`QSimulationControlPanel`) pilote un moteur et
montre ce qu'il fait. Il est créé une seule fois, avec la page, sans
moteur ; les aiguilles, leur lecture et leur moteur viennent de la notion
1.2.

Étapes couvertes : récapitulatif du moteur des aiguilles ; le panneau et
son diagramme UML ; le branchement (`setEngine`) ; le contenu
(`setDetail`) ; les réglages du moteur offerts (`setVisibleSettings`) et
ce qui reste à faire dans le code ; la présentation (`setOrientation`,
`setCompact`). Pas d'étape « À vous » : le panneau est son propre
contrôle.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` débranche le panneau, lui
rend sa présentation de départ, puis arrête et détruit le moteur.

Chaque étape est une méthode de `QTopicPanelTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Snapshot
from ...simulab.examples.clock_hand.clock_hand import MultiClockHand, MultiClockHandState
from ...simulab.widgets.q_simulation_control_panel import QSimulationControlPanel
from ..common.doc_urls import edustem_doc_url
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram

# The content levels of the panel and their blocks, from the docstring of QSimulationControlPanel.
_DetailTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Niveau</th><th>Blocs affichés</th></tr>"
    "<tr><td><code>Detail.Minimal</code></td><td><code>Block.Simulation</code>, le bloc de "
    "l'horloge de la simulation : le temps simulé et le nombre de pas</td></tr>"
    "<tr><td><code>Detail.Partial</code> (par défaut)</td><td>s'y ajoutent "
    "<code>Block.EffectiveSpeed</code>, la vitesse effective, c'est-à-dire le temps simulé par "
    "seconde réelle, mesuré ; et <code>Block.Loads</code>, la <b>barre Load</b>, la charge des "
    "deux fils (sous le tableau)</td></tr>"
    "<tr><td><code>Detail.Extended</code></td><td>tous les blocs : s'y ajoutent "
    "<code>Block.Rates</code>, les cadences, c'est-à-dire les pas, les instantanés et les images "
    "dessinées par une vue (notion 2.3), par seconde ; <code>Block.Configuration</code>, la configuration du moteur, qui montre aussi "
    "en lecture seule les valeurs de la configuration que le panneau n'offre pas ; "
    "<code>Block.ErrorTrace</code>, la trace d'une erreur. Ce niveau offre aussi les réglages du tic "
    "et de la livraison, présentés à l'étape « Les réglages du moteur offerts »</td></tr>"
    "</table>"
)

# Where each setting is changed: offered by the panel (Setting), or done in the code.
_SettingsTable = (
    "<table border='1' cellspacing='0' cellpadding='3'>"
    "<tr><th>Réglage</th><th>À faire dans le code</th></tr>"
    "<tr><td>le flux de livraison, quatrième valeur de la configuration du moteur (notion 1.2)"
    "</td><td>par son mutateur, présenté en notion 3.4</td></tr>"
    "<tr><td>un réglage de la simulation, comme <code>setRate()</code></td><td>par "
    "<code>modify()</code>, qui l'exécute dans le fil du moteur (notion 1.2)</td></tr>"
    "<tr><td>un paramètre déclaré de la simulation (notion 2.1)</td><td>par "
    "<code>changeParameters()</code> du moteur (notion 2.3)</td></tr>"
    "</table>"
)


class QTopicPanelTab(QWidget):
    """Onglet de la notion 1.3 : le panneau de commande, branché sur le moteur des aiguilles.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur des aiguilles, créé par le récapitulatif, ou None
            avant lui.
        readout: La lecture sous la zone de contenu (outil présenté en 1.1).
        panel: Le panneau de commande, créé une seule fois par
            `createPanel`, caché jusqu'à l'étape qui le présente.
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "Le panneau de commande : ce qu'il fournit"
    TabToolTip = "Le panneau de commande QSimulationControlPanel : branchement, contenu et présentation"
    RecommendedPanelWidth = 660
    Objective = (
        "Brancher le panneau de commande sur un moteur, puis choisir ce qu'il montre, ce qu'il "
        "offre de régler et sa présentation."
    )
    KeyConcepts = [
        "Le panneau de commande : un widget tout fait qui pilote un moteur et montre ce qu'il fait.",
        "Le branchement : sans moteur, le panneau est inactif ; branché, il suit le moteur de lui-même.",
        "Un bloc : une partie du contenu du panneau, choisie par niveaux tout faits ou une à une.",
        "Un réglage offert : une valeur de la configuration du moteur que l'utilisateur change dans "
        "le panneau.",
        "La présentation : une colonne ou une bande, aérée ou resserrée.",
    ]
    KeyApis = [
        "QSimulationControlPanel", "QSimulationControlPanel.setEngine", "QSimulationControlPanel.Detail",
        "QSimulationControlPanel.setDetail", "QSimulationControlPanel.Block",
        "QSimulationControlPanel.setVisibleBlocks", "QSimulationControlPanel.Setting",
        "QSimulationControlPanel.setVisibleSettings", "QSimulationControlPanel.setOrientation",
        "QSimulationControlPanel.setCompact", "QSimulationControlPanel.CompactGroup",
        "QSimulationControlPanel.setCompactGroups",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[MultiClockHand] | None = None

        self.readout = QReadoutLabel()
        self.createPanel()
        self.panel.setVisible(False)

        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )

        contentColumn = QWidget()
        contentLayout = QVBoxLayout(contentColumn)
        contentLayout.addWidget(self.readout)
        contentLayout.addWidget(self.panel)
        contentLayout.addStretch(1)
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Débranche et cache le panneau, lui rend sa présentation de départ, arrête et détruit le moteur, vide la lecture."""
        Panel = QSimulationControlPanel
        self.panel.setEngine(None)
        self.panel.setDetail(Panel.Detail.Partial)
        self.panel.setVisibleSettings(Panel.Setting.Speed)
        self.panel.setOrientation(Qt.Orientation.Vertical)
        self.panel.setCompactGroups(Panel.CompactGroup.Bars)
        self.panel.setVisible(False)
        shutDownEngines(self)
        self.engine = None
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def createEngine(self) -> None:
        """Crée le moteur des aiguilles (notion 1.2)."""
        self.engine = QSimulationEngine(MultiClockHand(), self)

    def connectSnapshots(self) -> None:
        """Branche la lecture sur la livraison (notion 1.2).

        Lit ensuite l'instantané déjà livré, s'il y en a un.
        """
        self.engine.snapshotReady.connect(self.showSnapshot)
        snapshot = self.engine.lastSnapshot()
        if snapshot is not None:
            self.showSnapshot(snapshot)

    @Slot(Snapshot)
    def showSnapshot(self, snapshot: Snapshot[MultiClockHandState]) -> None:
        """Écrit le temps simulé et le nombre de pas d'un instantané.

        Écrit aussi les angles et les flèches des aiguilles.
        """
        self.readout.setText(
            f"snapshot.time -> {snapshot.time:.2f}\n"
            f"snapshot.stepCount -> {snapshot.stepCount}\n"
            f"snapshot.state.angles -> {snapshot.state.angles.round(1)}\n"
            f"snapshot.state.arrows -> {snapshot.state.arrows}"
        )

    def paceHands(self) -> None:
        """Règle la période du tic à 10 ms (notion 1.2).

        Le moteur fait alors cent tics par seconde réelle.
        """
        self.engine.setTickPeriod(10)

    def setUpEngine(self) -> None:
        """Crée le moteur des aiguilles, branche la lecture et règle le tic."""
        self.createEngine()
        self.connectSnapshots()
        self.paceHands()

    def createPanel(self) -> None:
        """Crée le panneau de commande, sans moteur : il reste inactif."""
        self.panel = QSimulationControlPanel()

    def _panelAlreadyCreated(self) -> None:
        """Montre le panneau, créé avec la page."""
        self.panel.show()

    def attachEngine(self) -> None:
        """Branche le panneau sur le moteur des aiguilles."""
        self.panel.setEngine(self.engine)

    def showMinimalDetail(self) -> None:
        """Ne garde que le temps simulé et le nombre de pas."""
        self.panel.setDetail(QSimulationControlPanel.Detail.Minimal)

    def offerTickPeriod(self) -> None:
        """Offre à l'utilisateur la période du tic, en plus de la vitesse."""
        Setting = QSimulationControlPanel.Setting
        self.panel.setVisibleSettings(Setting.Speed | Setting.TickPeriod)

    def layOutAsBand(self) -> None:
        """Passe le panneau en bande horizontale, ses groupes resserrés."""
        self.panel.setOrientation(Qt.Orientation.Horizontal)
        self.panel.setCompact(True)

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le moteur des aiguilles",
                explanation=(
                    "Rien de nouveau : les gestes de la notion 1.2, regroupés. Le moteur reçoit "
                    "les quatre aiguilles, la lecture se branche sur sa livraison, et le tic prend "
                    "une période de 10 ms. Le moteur reste arrêté. La méthode <code>connectSnapshots()</code> "
                    "lit encore <code>lastSnapshot()</code>, sans effet ici : la même méthode "
                    "convient quand on branche plus tard que la construction."
                    "<br><br>Ce guide, l'application que vous lisez, met le moteur en pause quand "
                    "on quitte cette notion, et le relance au retour s'il tournait."
                ),
                run=self.setUpEngine,
                codeSource=(self.createEngine, self.connectSnapshots, self.showSnapshot, self.paceHands,
                            self.setUpEngine),
                references=[("QSimulationEngine", edustem_doc_url(QSimulationEngine))],
            ),
            QStepWalkthrough.Step(
                title="Le panneau, créé avec la page",
                explanation=(
                    "Après le contrat et le moteur, la bibliothèque du moteur de simulation fournit un "
                    "troisième élément, prêt à l'emploi, le <b>panneau de commande</b> : la classe "
                    "<code>QSimulationControlPanel</code>, du "
                    "module <code>edustem.pyside6.simulab.widgets.q_simulation_control_panel</code>. "
                    "C'est un widget qui pilote un moteur et montre ce qu'il fait. Il ne connaît que "
                    "le moteur, jamais la simulation."
                    "<br><br>La méthode <code>createPanel()</code> s'exécute une seule fois, à la "
                    "construction de la page, avant la première étape : son code est montré "
                    "ici, mais il n'est pas exécuté de nouveau à chaque étape. Il crée le panneau "
                    "sans parent : le layout qui l'accueille lui en donne un par "
                    "<code>addWidget()</code>, le widget qui porte ce layout. Le panneau a été créé sans moteur : il est inactif. "
                    "Son bandeau, en tête du panneau, affiche l'état de marche du moteur : il est gris et dit "
                    "« No engine ». Ses commandes sont grisées. "
                    "Ses textes sont en anglais, comme tous ceux de la bibliothèque."
                    + QStepWalkthrough.DiagramMarker +
                    "Le panneau dérive de <code>QWidget</code> : le diagramme, en bleu, la couleur "
                    "du panneau dans les diagrammes, ne garde que sa construction et son moteur. Chaque étape suivante "
                    "montre les membres qu'elle emploie."
                ),
                run=self._panelAlreadyCreated,
                codeSource=(self.createPanel,),
                diagram=uml_diagram("panel"),
                references=[("QSimulationControlPanel", edustem_doc_url(QSimulationControlPanel))],
            ),
            QStepWalkthrough.Step(
                title="Brancher le moteur : setEngine()",
                explanation=(
                    "La méthode <code>setEngine(engine)</code> branche le panneau sur un moteur. Le panneau "
                    "relie lui-même les signaux du moteur à ses propres slots : il suit l'état de "
                    "marche, les instantanés, les erreurs et la configuration du moteur, sans autre ligne de code. Au "
                    "branchement, il lit <code>lastSnapshot()</code> : c'est la règle du "
                    "branchement de la notion 1.2. Il ne possède pas le moteur : "
                    "<code>setEngine(None)</code> l'en débranche, sans l'arrêter ni le détruire."
                    "<br><br>Le bandeau dit maintenant « Stopped », et les commandes sont "
                    "actives, chacune un bouton à icône et à texte : <b>Start</b> (ou <b>Pause</b>), "
                    "<b>Step</b> et <b>Reset</b>, "
                    "les slots <code>togglePause()</code>, <code>stepOnce()</code> et "
                    "<code>reset()</code> du moteur. À la fin d'une simulation qui en a une (notion "
                    "1.2), le bandeau dit « Finished » : <b>Start</b> et <b>Step</b> restent grisés "
                    "jusqu'à <b>Reset</b>, et leur infobulle dit « Reset to restart ». La petite "
                    "flèche de <b>Reset</b> ouvre un menu de deux commandes : <b>Reset</b>, le même "
                    "geste que le bouton, et <b>Restore defaults</b>, le retour au défaut du moteur "
                    "(notion 1.2, étape « Le défaut à trois niveaux ») et aux paramètres par défaut "
                    "de la simulation, s'il y en a (notion 2.1), puis à l'état initial. Cette "
                    "seconde commande est active à l'arrêt et en erreur, grisée en marche. La vitesse "
                    "(<b>Speed</b>) se règle dans le panneau. Le constructeur accepte aussi le moteur, "
                    "<code>QSimulationControlPanel(engine)</code> : c'est la forme courte du "
                    "même branchement."
                    "<br><br><b>Le menu de Step : Tick.</b> La flèche de <b>Step</b> ouvre de même "
                    "deux commandes : <b>Step</b>, un pas, et <b>Tick</b>, un tic, grisé comme "
                    "<b>Step</b>. <b>Tick</b> appelle <code>tickOnce()</code>, une commande du moteur "
                    "que la notion 1.2 n'a pas montrée, sans argument, comme <code>stepOnce()</code>. "
                    "Moteur arrêté, un tic fait ce que fait un tic en marche (notion 1.2, étape « Le "
                    "temps réel »), la période du tic tenant lieu de temps réel écoulé : il ajoute au "
                    "compte la période multipliée par la vitesse, calcule autant de pas entiers que le "
                    "compte contient de <code>dt</code>, et garde le reste. Il ne calcule donc aucun "
                    "pas quand le compte reste sous <code>dt</code>. Cela arrive quand la période "
                    "multipliée par la vitesse est plus courte que <code>dt</code>, par exemple au "
                    "ralenti, une vitesse plus petite que 1. Avec une période de 0, un tic calcule un "
                    "pas. <b>Reset</b> et <b>Start</b> vident le compte. Le panneau montre le nombre "
                    "de pas calculés sous le libellé <b>Steps</b>."
                    "<br><br><i>Essai</i> : Start, puis Pause, Step et Reset. La lecture et le "
                    "panneau suivent le même moteur. Puis la vitesse à ×0,5 et deux <b>Tick</b> : le "
                    "tic de 10 ms ne met que 5 ms au compte, sous le <code>dt</code> de 10 ms des "
                    "aiguilles. Le premier ne calcule aucun pas : le nombre de pas (<b>Steps</b>) ne change pas. Le "
                    "second en calcule un. Essayez aussi <b>Restore defaults</b> : les "
                    "aiguilles ne proposent pas de configuration, et le défaut du moteur est donc le "
                    "défaut absolu, un pas par tic au plus vite (notion 1.2). Le tic de 10 ms du "
                    "récapitulatif est perdu, et les aiguilles filent dès <b>Start</b>. Rejouer "
                    "l'étape le rétablit ; l'étape « Les réglages du moteur offerts » offre aussi "
                    "le tic dans le panneau."
                ),
                run=self.attachEngine,
                references=[("QSimulationControlPanel.setEngine",
                             edustem_doc_url(QSimulationControlPanel, "setEngine"))],
            ),
            QStepWalkthrough.Step(
                title="Le contenu : setDetail()",
                explanation=(
                    "Sous ses commandes, le panneau montre des <b>blocs</b>, chacun un membre de "
                    "<code>Block</code>. Un niveau de contenu, membre de <code>Detail</code>, en "
                    "est une combinaison toute faite :<br>" + _DetailTable +
                    "<br><br><b>La barre Load</b> montre la charge des fils : la part de leur temps passée à "
                    "travailler. Sa référence, 100 %, vaut un cœur du processeur ; le total peut la "
                    "dépasser. Ses parts Compute et "
                    "Copy, en bleus, sont celles du fil du moteur, qui calcule les pas et copie l'état ; "
                    "Slots, Drawing et Other, en violets, celles du fil de l'interface, qui exécute les "
                    "slots branchés sur <code>snapshotReady</code>, dessine la vue et fait tout le reste "
                    "de son travail (Other). La notion 3.5 la lit en "
                    "détail, total au-delà de 100 % compris. Par défaut, elle est resserrée (étape "
                    "« La présentation ») : sa légende est dans son infobulle. La part Drawing reste "
                    "vide tant qu'aucune vue n'est confiée au panneau (notion 2.3) : le dessin compte "
                    "alors dans Other."
                    "<br><br>L'appel <code>setDetail(Detail.Minimal)</code> ne garde que le temps simulé et "
                    "le nombre de pas : de quoi faire tourner une simulation. Le niveau se "
                    "nomme par sa classe : <code>QSimulationControlPanel.Detail.Minimal</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Les deux énumérations sont imbriquées dans le panneau. L'énumération "
                    "<code>Block</code> est un <code>Flag</code>, du module <code>enum</code> de "
                    "Python : ses membres valent 1, 2, 4, 8…, un bit chacun, et se combinent par "
                    "l'opérateur <code>|</code>. La méthode <code>setVisibleBlocks(blocks)</code> "
                    "choisit ainsi les blocs un à un, comme "
                    "<code>Block.Simulation | Block.Loads</code> : une combinaison de membres est "
                    "encore un <code>Block</code>. L'énumération <code>Detail</code> "
                    "est ordinaire : un seul niveau à la fois. La méthode <code>detail()</code> rend "
                    "<code>None</code> quand les blocs et les réglages affichés ne forment aucun niveau. "
                    "Revenir au "
                    "niveau de départ : <code>setDetail(Detail.Partial)</code>."
                ),
                run=self.showMinimalDetail,
                diagram=uml_diagram("panel-detail"),
                references=[
                    ("QSimulationControlPanel.setDetail", edustem_doc_url(QSimulationControlPanel, "setDetail")),
                    ("QSimulationControlPanel.Block", edustem_doc_url(QSimulationControlPanel, "Block")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les réglages du moteur offerts : setVisibleSettings()",
                explanation=(
                    "Le panneau peut offrir à l'utilisateur trois réglages du moteur, les membres "
                    "de <code>Setting</code> : <code>Speed</code>, la vitesse ; "
                    "<code>TickPeriod</code>, la période du tic ; <code>DeliveryPeriod</code>, "
                    "la période de livraison. Par défaut, il n'offre que la vitesse. La méthode "
                    "<code>setVisibleSettings(settings)</code> choisit ceux qu'il offre, "
                    "combinés par <code>|</code>. Pour ne pas répéter le nom de la classe, le "
                    "code range <code>QSimulationControlPanel.Setting</code> dans une variable "
                    "locale, <code>Setting</code>. Revenir à la valeur par défaut : "
                    "<code>setVisibleSettings(Setting.Speed)</code>."
                    "<br><br>La méthode <code>setDetail()</code> règle aussi ce choix : "
                    "<code>Detail.Minimal</code> et <code>Detail.Partial</code> n'offrent que la vitesse, "
                    "<code>Detail.Extended</code> offre les trois réglages. Appelée ensuite, "
                    "<code>setVisibleSettings()</code> retouche ce choix, et <code>detail()</code> rend "
                    "alors <code>None</code>, comme ici."
                    + QStepWalkthrough.DiagramMarker +
                    "L'énumération <code>Setting</code> est un <code>Flag</code>, comme "
                    "<code>Block</code>."
                    "<br><br>Le panneau n'offre pas tout. Ce qu'il n'offre pas se fait dans le "
                    "code :<br>" + _SettingsTable +
                    "<br><br>La liste <b>Tick</b> s'ajoute sous la vitesse. Elle propose <b>Fastest</b>, "
                    "le tic le plus rapide, puis des fréquences, en hertz : 10, 30, 60 et 120 Hz. "
                    "Une fréquence de f Hz donne une période de 1000 ÷ f ms, arrondie. Elle "
                    "affiche « 10 ms », la période réglée au récapitulatif : aucune de ses "
                    "fréquences ne la donne, et la liste l'ajoute alors en millisecondes. L'élément "
                    "ajouté reste dans la liste : on peut y revenir."
                    "<br><br><b>Fastest est la période 0 : un pas par tic, au plus vite, et la "
                    "vitesse est ignorée.</b> Le panneau grise alors la vitesse, et son infobulle "
                    "le dit. À la vitesse ×1, les aiguilles filent donc bien plus vite que la montre : "
                    "ce n'est pas un défaut (notion 1.2, étape « Le temps réel »)."
                    "<br><br><i>Essai</i> : choisissez Fastest, puis Start. Revenez ensuite à une "
                    "fréquence."
                ),
                run=self.offerTickPeriod,
                diagram=uml_diagram("panel-settings"),
                references=[("QSimulationControlPanel.setVisibleSettings",
                             edustem_doc_url(QSimulationControlPanel, "setVisibleSettings"))],
            ),
            QStepWalkthrough.Step(
                title="La présentation : setOrientation() et setCompact()",
                explanation=(
                    "Par défaut, le panneau est une colonne (<code>Qt.Orientation.Vertical</code>), "
                    "à placer à côté du dessin de la simulation (notion 2.3). L'appel "
                    "<code>setOrientation(Qt.Orientation.Horizontal)</code> en fait une bande, à "
                    "placer dessous : le bandeau et les commandes, le temps simulé, puis les "
                    "réglages du moteur s'y suivent de gauche à droite, chacun dans son cadre titré. "
                    "Seul le bloc de l'horloge paraît, le temps simulé et le nombre de pas : le niveau "
                    "<code>Detail.Minimal</code> de l'étape "
                    "« Le contenu » reste en place."
                    "<br><br>Le panneau se resserre par groupes d'éléments : resserrer un groupe "
                    "réduit ses marges et ses tailles. L'énumération <code>CompactGroup</code>, "
                    "imbriquée dans le panneau, nomme les quatre groupes : <code>Bars</code>, la "
                    "barre Load, dont la légende passe alors en infobulle ; <code>Details</code>, les "
                    "blocs des cadences et de la configuration ; "
                    "<code>Buttons</code>, les boutons ; <code>Spacing</code>, les marges et les "
                    "espacements. Le groupe <code>Details</code> n'a pas de lien avec "
                    "l'énumération <code>Detail</code> de l'étape « Le contenu ». Par défaut, seule "
                    "la barre Load est resserrée. L'appel <code>setCompact(True)</code> resserre "
                    "tous les groupes, et <code>isCompact()</code> rend alors <code>True</code> : "
                    "elle n'est vraie que si tous les groupes sont resserrés, et rend donc "
                    "<code>False</code> par défaut. Ici, les boutons n'affichent "
                    "plus que leur icône, leur texte passant en infobulle, et les marges se "
                    "réduisent. Le contenu et les réglages du moteur offerts ne changent pas."
                    + QStepWalkthrough.DiagramMarker +
                    "Les méthodes de présentation vont par paires, un accesseur et un mutateur ; "
                    "l'énumération <code>CompactGroup</code> est un <code>Flag</code>. Le diagramme "
                    "montre aussi <code>zoneStyle()</code> et <code>setZoneStyle()</code> : le "
                    "style des zones du panneau, des membres de l'énumération <code>ZoneStyle</code>. "
                    "Le guide n'en a pas besoin : la synthèse du chapitre renvoie à la documentation "
                    "du panneau."
                    "<br><br>Revenir à la colonne : "
                    "<code>setOrientation(Qt.Orientation.Vertical)</code>. "
                    "L'appel <code>setCompact(False)</code> desserre tous les groupes, barre Load "
                    "comprise : ce n'est pas l'état de départ. Celui-ci se retrouve par "
                    "<code>setCompactGroups(QSimulationControlPanel.CompactGroup.Bars)</code>, qui "
                    "ne resserre que la barre Load."
                ),
                run=self.layOutAsBand,
                diagram=uml_diagram("panel-layout"),
                references=[
                    ("QSimulationControlPanel.setOrientation",
                     edustem_doc_url(QSimulationControlPanel, "setOrientation")),
                    ("QSimulationControlPanel.setCompact", edustem_doc_url(QSimulationControlPanel, "setCompact")),
                ],
            ),
        ]
