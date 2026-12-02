"""Notion 2.2 : la vue, d'abord la base de la bibliothèque, puis la vue des balles qui en dérive.

Le code montré est le source réel de deux modules. `q_simulation_view.py`,
dans `edustem.pyside6.simulab.widgets` : `QSimulationView`, la base de
toute vue, qui garde le dernier instantané, demande un dessin et le mesure.
`q_bouncing_balls_view.py`, dans l'exemple
`edustem.pyside6.simulab.examples.bouncing_balls` : `QBouncingBallsView`,
qui en dérive et fournit le dessin des balles, en mètres. Le protocole
d'une vue se lit une seule fois, dans la base ; la vue des balles en est un
cas. Elle se branche ensuite sur la livraison du moteur selon la règle du
branchement (`lastSnapshot()`).

Étapes couvertes : récapitulatif, un moteur de deux cents balles ; le plan
de la base ; la réception (`showSnapshot`) ; le dessin (`paintEvent`) ; la
vue des balles, une sous-classe ; sa couleur de classe ; son constructeur,
la taille et le fond ; la transformation du peintre (`paintState`, son
premier temps, les membres protégés) ; le cadrage (`_fitInView()` de la
base) ; les parois (l'anticrénelage, le stylo cosmétique) ; les balles
(`drawEllipse`) ; le branchement sur `snapshotReady` ; l'échelle
(`pixelsPerMetre`) ; l'échelle annoncée (`pixelsPerMetreChanged`,
`resizeEvent`), lue dans le code ; l'échelle écrite dans la lecture
(`showScale`) ; la vue qui suit le moteur. Pas d'étape « À vous » : la
notion lit du code. L'annexe « Vérification explicite, hors du moteur » la ferme : la vue
essayée sans moteur, par la fonction `showSnapshotWithoutEngine()` du module.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` arrête et détruit le
moteur, puis remplace la vue par une vue neuve, créée par la méthode
montrée `createView()` : une vue ne peut pas oublier son instantané ;
`_paint_state_excerpt` tire du source réel de `paintState` le temps que
citent les étapes du cadrage et des parois.

Chaque étape est une méthode de `QTopicViewTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

import html
import inspect
import textwrap
from typing import Any

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulab.core.q_simulation_engine import QSimulationEngine
from ...simulab.core.simulation_contract import Snapshot
from ...simulab.examples.bouncing_balls.bouncing_balls import BouncingBalls, BouncingBallsParameters
from ...simulab.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulab.widgets.q_simulation_view import QSimulationView
from ...widgets.q_abstract_widget import QAbstractWidget
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.private_members import private_member
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram


def showSnapshotWithoutEngine() -> list[str]:
    """Donne à une vue neuve, sans moteur, un instantané construit dans le code.

    Lit ensuite ce qu'elle garde.
    """
    view = QBouncingBallsView()
    view.resize(480, 480)
    lines = [f"view.snapshot() -> {view.snapshot()}",
             f"view.pixelsPerMetre() -> {view.pixelsPerMetre()}"]
    balls = BouncingBalls(BouncingBallsParameters(count=20))
    snapshot = Snapshot(time=0.0, stepCount=0, dt=balls.dt, state=balls.frozenState())
    view.showSnapshot(snapshot)
    lines += [f"view.snapshot().state.count -> {view.snapshot().state.count}",
              f"view.pixelsPerMetre() -> {view.pixelsPerMetre()}"]
    return lines


def _paint_state_excerpt(first: str, last: str) -> str:
    """Une tranche du source réel de `QBouncingBallsView.paintState`, en HTML, pour une explication.

    La tranche va de la première ligne qui commence par *first* à la première
    ligne suivante qui commence par *last*, comprises, sans l'indentation du
    corps. Elle est lue par introspection, jamais recopiée : les étapes du
    cadrage et des parois montrent ainsi chacune son temps de la méthode,
    que l'étape des balles montre en entier.
    """
    lines = textwrap.dedent(inspect.getsource(QBouncingBallsView.paintState)).splitlines()
    start = next(index for index, line in enumerate(lines) if line.strip().startswith(first))
    end = next(index for index in range(start, len(lines)) if lines[index].strip().startswith(last))
    excerpt = textwrap.dedent("\n".join(lines[start:end + 1]))
    return f"<pre>{html.escape(excerpt, quote=False)}</pre>"


# The diagrams of 2.2 that show a protected member: the default note speaks of the public interface only.
_ProtectedDiagramNote = ("<b>Référence</b> : la partie de l'interface dont l'étape se sert, en UML, membres "
                         "protégés compris.")


class QTopicViewTab(QWidget):
    """Onglet de la notion 2.2 : la base des vues, puis la vue des balles, lues dans le source publié.

    Attributs de classe:
        TabTitle: Titre compact affiché dans l'arbre de navigation.
        TabToolTip: Texte descriptif affiché au survol.
        RecommendedPanelWidth: Largeur initiale, en pixels, du panneau
            d'étapes (voir `createSplitterLayout`).
        Objective, KeyConcepts, KeyApis: Contenu de l'étape "Vue d'ensemble",
            construite automatiquement par `QStepWalkthrough`.

    Attributs d'instance:
        engine: Le moteur des deux cents balles, créé par le récapitulatif,
            ou None avant lui.
        view: La vue des balles, créée par `createView`, cachée jusqu'à
            l'étape qui la présente ; remplacée par une vue neuve à chaque
            rejeu.
        readout: La lecture sous la vue (outil présenté en 1.1).
        walkthrough: Le panneau d'étapes.
    """

    TabTitle = "La vue : dessiner un instantané"
    TabToolTip = ("QSimulationView, la base de toute vue, puis QBouncingBallsView, qui en dérive et dessine les "
                  "balles en mètres")
    RecommendedPanelWidth = 700
    Objective = (
        "Lire la base des vues de la bibliothèque, qui garde le dernier instantané reçu et le fait "
        "dessiner, puis la vue des balles, qui en dérive et dessine en mètres ; la brancher au moteur, "
        "et suivre l'échelle de son dessin, en pixels par mètre."
    )
    KeyConcepts = [
        "<b>Vue</b> : le widget qui dessine les instantanés ; elle n'appelle jamais la simulation.",
        "<b>Base des vues</b> : la classe de la bibliothèque qui garde le dernier instantané, demande "
        "un dessin et le mesure ; une vue y ajoute au moins le dessin de l'état.",
        "<b>Demande de dessin</b> : la vue garde l'instantané reçu et demande un dessin ; Qt dessine "
        "plus tard, et fusionne les demandes rapprochées.",
        "<b>Transformation du peintre</b> : la règle qui change chaque coordonnée donnée au peintre en "
        "pixels du widget ; par défaut, elle ne change rien.",
        "<b>Cadrage</b> : la base règle la transformation du peintre pour qu'une boîte de la simulation "
        "tienne dans la vue, centrée et sans distorsion ; la vue dessine ensuite en mètres, l'axe "
        "vertical vers le haut.",
        "<b>Membre protégé</b> : un nom à un seul souligné, réservé à la classe et à ses classes "
        "dérivées.",
        "<b>Stylo cosmétique</b> : un trait dont la largeur reste en pixels, quelle que soit "
        "l'échelle.",
        "<b>Échelle</b> : le nombre de pixels par mètre ; il suit la taille de la vue, qui l'annonce "
        "par un signal.",
        "<b>Règle du branchement</b> : brancher dans la méthode qui construit le moteur ; sinon, lire "
        "le dernier instantané livré.",
        "<b>Vérification explicite</b>, en fin de notion : la vue essayée avec un instantané construit "
        "sans moteur.",
    ]
    KeyApis = [
        "QSimulationView", "QSimulationView.framePainted", "QSimulationView.snapshot",
        "QSimulationView.showSnapshot", "QSimulationView.paintEvent", "QSimulationView.paintState",
        "QSimulationView._fitInView",
        "QBouncingBallsView", "QBouncingBallsView.pixelsPerMetreChanged", "QBouncingBallsView.pixelsPerMetre",
        "QBouncingBallsView.sizeHint", "QBouncingBallsView.resizeEvent",
        "QPen.setCosmetic", "QPalette", "QWidget.setAutoFillBackground",
        "QResizeEvent", "QWidget.update",
        "QSimulationEngine.snapshotReady", "QSimulationEngine.lastSnapshot", "Snapshot",
    ]

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.engine: QSimulationEngine[BouncingBalls] | None = None

        self.createView()
        self.view.setVisible(False)
        self.readout = QReadoutLabel()
        contentColumn = QWidget()
        self.contentLayout = QVBoxLayout(contentColumn)
        self.contentLayout.addWidget(self.view, 1)
        self.contentLayout.addWidget(self.readout)

        # Built after the layout: its first replay already replaces the view in it.
        self.walkthrough = QStepWalkthrough(
            self._buildSteps(), self._resetState,
            objective=self.Objective, keyConcepts=self.KeyConcepts, keyApis=self.KeyApis, classHeaders=True,
        )
        createSplitterLayout(self, contentColumn, self.walkthrough, self.RecommendedPanelWidth)
        pauseEnginesWhileHidden(self)

    def _resetState(self) -> None:
        """Arrête et détruit le moteur, remplace la vue par une vue neuve et cachée, vide la lecture."""
        shutDownEngines(self)
        self.engine = None
        oldView = self.view
        self.createView()
        self.view.setVisible(False)
        self.contentLayout.replaceWidget(oldView, self.view)
        oldView.setParent(None)
        oldView.deleteLater()
        self.readout.clear()

    # -- Étapes ------------------------------------------------------------------------------------

    def setUpEngine(self) -> None:
        """Crée un moteur sur deux cents balles, au tic que proposent les balles."""
        parameters = BouncingBallsParameters(count=200)
        self.engine = QSimulationEngine(BouncingBalls(parameters), self)
        self.readout.setText(f"self.engine.runState() -> {self.engine.runState()}")

    def _baseOnly(self) -> None:
        """Le plan de la base : rien ne s'exécute."""

    def _showSnapshotOnly(self) -> None:
        """Deux méthodes de la base : rien ne s'exécute."""

    def _paintEventOnly(self) -> None:
        """Une méthode de la base : rien ne s'exécute."""

    def createView(self) -> None:
        """Crée la vue des balles, vide."""
        self.view = QBouncingBallsView()

    def _viewOutlineOnly(self) -> None:
        """Le plan de la vue des balles : rien ne s'exécute."""

    def _backgroundColorOnly(self) -> None:
        """La couleur du fond : rien ne s'exécute."""

    def _viewAlreadyCreated(self) -> None:
        """Montre la vue, créée avec la page."""
        self.view.show()

    def _painterTransformOnly(self) -> None:
        """La transformation du peintre : rien ne s'exécute."""

    def _fitInViewOnly(self) -> None:
        """Le cadrage de la base et le dessin de la vue : rien ne s'exécute."""

    def _wallsOnly(self) -> None:
        """Le dessin des parois : rien ne s'exécute."""

    def _paintStateOnly(self) -> None:
        """Le dessin de la vue : rien ne s'exécute."""

    def connectView(self) -> None:
        """Branche la vue sur la livraison.

        Lui donne ensuite l'instantané déjà livré, s'il y en a un.
        """
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        snapshot = self.engine.lastSnapshot()
        if snapshot is not None:
            self.view.showSnapshot(snapshot)

    def _pixelsPerMetreOnly(self) -> None:
        """L'échelle de la vue : rien ne s'exécute."""

    def connectScale(self) -> None:
        """Branche l'annonce de l'échelle sur la lecture.

        Écrit ensuite l'échelle actuelle dans la lecture.
        """
        self.view.pixelsPerMetreChanged.connect(self.showScale)
        self.showScale(self.view.pixelsPerMetre())

    @Slot(float)
    def showScale(self, pixelsPerMetre: float) -> None:
        """Écrit l'échelle du dessin, en pixels par mètre, dans la lecture."""
        self.readout.setText(f"pixelsPerMetre -> {pixelsPerMetre:.1f}")

    def _scaleAnnouncementOnly(self) -> None:
        """L'annonce de l'échelle par la vue : rien ne s'exécute."""

    def startBalls(self) -> None:
        """Démarre les tics du moteur."""
        self.engine.start()

    def showSnapshotWithoutEngine(self) -> None:
        """Fait l'essai de la vue sans moteur, puis écrit ses lignes dans la lecture."""
        lines = showSnapshotWithoutEngine()
        self.readout.setText("\n".join(lines))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        # The generic base, parameterized for the type checker only: its members read through the class
        # (Base.snapshot, Base.paintEvent) then have a known type. At run time, Base stays the class itself.
        Base: type[QSimulationView[Any]] = QSimulationView
        View = QBouncingBallsView
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le moteur des balles",
                explanation=(
                    "Rien de nouveau : la simulation des balles et ses paramètres (notion 2.1), la "
                    "construction du moteur (notion 1.2). Deux cents balles, confiées au moteur dès "
                    "sa construction : la page ne les appelle plus. Le moteur prend pour défaut la "
                    "configuration que proposent les balles (notion 2.1, étape « La configuration "
                    "proposée ») : un tic de 8 ms, à la vitesse ×1. Les balles suivront donc la "
                    "montre (étape « Démarrer »)."
                    "<br><br>Le moteur est arrêté. Dès sa construction, il demande à son fil "
                    "l'instantané 0, et rien n'est encore branché pour le recevoir à sa livraison. Ce guide, "
                    "l'application que vous lisez, met le moteur en pause quand on quitte cette "
                    "notion, et le relance au retour s'il tournait."
                ),
                run=self.setUpEngine,
                references=[("BouncingBalls", edustem_doc_url(BouncingBalls)),
                            ("QSimulationEngine", edustem_doc_url(QSimulationEngine))],
            ),
            QStepWalkthrough.Step(
                title="La base des vues : QSimulationView",
                explanation=(
                    "Une <b>vue</b> est le widget qui dessine les instantanés livrés par le moteur. "
                    "Elle ne connaît que les instantanés, jamais la simulation, qui vit dans le fil "
                    "du moteur. Toute vue répète le même travail : garder le dernier instantané, "
                    "demander un dessin, mesurer ce dessin. La bibliothèque le réunit dans une "
                    "classe de base, <code>QSimulationView</code>, du module "
                    "<code>edustem.pyside6.simulab.widgets.q_simulation_view</code>. Une vue "
                    "en dérive et fournit au moins le dessin de l'état, <code>paintState()</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Le diagramme se lit comme en notion 1.1. Le violet y est la couleur des vues ; "
                    "le pointillé, celle des classes hors du moteur."
                    "<br><br>Le code montre le plan de la base, dans l'ordre :"
                    "<ul>"
                    "<li><code>framePainted(seconds)</code>, un signal, émis après chaque image "
                    "dessinée, avec la durée du dessin en secondes ; il servira en notion 2.3. "
                    "L'argument <code>arguments=[\"seconds\"]</code> nomme le paramètre du "
                    "signal ;</li>"
                    "<li><code>__init__(stateType, parent=None)</code>, en entier : il range le type "
                    "de l'état figé que la vue dessine, puis un instantané <code>None</code> : la vue "
                    "naît vide ;</li>"
                    "<li><code>snapshot()</code> rend le dernier instantané gardé, ou "
                    "<code>None</code> avant le premier ;</li>"
                    "<li><code>showSnapshot(snapshot)</code>, un slot, garde un instantané et "
                    "demande un dessin (étape « Recevoir ») ;</li>"
                    "<li><code>paintState(painter, state)</code> dessine l'état figé que porte "
                    "l'instantané, son champ <code>state</code> : la seule méthode "
                    "qu'une vue doit fournir (étape « La transformation du peintre ») ;</li>"
                    "<li><code>paintEvent(event)</code>, une redéfinition, que Qt appelle quand la "
                    "vue doit être dessinée (étape « Dessiner »).</li>"
                    "</ul>"
                    "<b>Une classe générique.</b> Comme <code>Simulation[S]</code> (notion 1.1), "
                    "<code>QSimulationView[S]</code> est générique : <code>S</code> est le type de "
                    "l'état figé que la vue dessine. Ce paramètre n'existe plus à l'exécution. La "
                    "base reçoit donc aussi le type lui-même, <code>stateType</code>, pour le "
                    "tester à chaque instantané (étape « Recevoir »)."
                    "<br><br><b>Une classe abstraite.</b> La méthode <code>paintState()</code> porte "
                    "<code>@abstractmethod</code> : Python refuse de créer une vue qui ne la fournit "
                    "pas. Pour que le décorateur agisse sur un widget, la base dérive de "
                    "<code>QAbstractWidget</code>, une classe d'edustem hors du moteur. On admet ce "
                    "mécanisme sans détail."
                ),
                run=self._baseOnly,
                # The members this step explains: renderImage() waits for 4.3, the protected _fitInView() comes
                # with the drawing of the balls, and the private members are plumbing of the base.
                codeSource=(QStepWalkthrough.ClassOutline(
                    Base, ["framePainted", "__init__", "snapshot", "showSnapshot", "paintState", "paintEvent"],
                    complete=["__init__"], bodyComment="étapes suivantes"),),
                diagram=uml_diagram("view-base"),
                references=[
                    ("QSimulationView", edustem_doc_url(Base)),
                    ("QAbstractWidget", edustem_doc_url(QAbstractWidget)),
                ],
            ),
            QStepWalkthrough.Step(
                title="Recevoir : showSnapshot()",
                explanation=(
                    "Le slot <code>showSnapshot(snapshot)</code> reçoit un instantané. "
                    "Le décorateur <code>@Slot(Snapshot)</code> déclare le type que Qt lui transmet. "
                    "L'annotation <code>Snapshot[Any]</code> admet l'instantané de n'importe quelle "
                    "simulation ; le test <code>isinstance</code> ne garde que celui dont l'état figé "
                    "est du type passé au constructeur. Sinon, la vue garde le précédent : c'est le "
                    "cas d'une vue branchée par erreur sur le moteur d'une autre simulation."
                    "<br><br>Le slot garde l'instantané, puis <code>update()</code> demande un "
                    "dessin, sans dessiner : Qt appellera <code>paintEvent()</code> au prochain tour "
                    "de la boucle d'événements. Qt fusionne aussi les demandes rapprochées : "
                    "plusieurs <code>update()</code> avant ce tour ne donnent qu'un dessin. Si les "
                    "instantanés arrivent plus vite que la vue ne se dessine, seul le dernier se "
                    "dessine. La méthode <code>snapshot()</code> rend l'instantané gardé, sans le "
                    "copier, par exemple pour lire le temps simulé."
                ),
                run=self._showSnapshotOnly,
                codeSource=(Base.snapshot, Base.showSnapshot),
                references=[
                    ("QSimulationView.showSnapshot", edustem_doc_url(Base, "showSnapshot")),
                    ("QWidget.update", qt_doc_url("QtWidgets", "QWidget", "update")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Dessiner : paintEvent()",
                explanation=(
                    "Qt appelle <code>paintEvent()</code> chaque fois que la vue doit être "
                    "dessinée : après un <code>update()</code>, à son affichage, à un "
                    "redimensionnement. Il lui passe un <code>QPaintEvent</code>, l'événement de "
                    "dessin. La base mesure la durée de son dessin, entre deux appels de "
                    "<code>time.perf_counter()</code>, puis ouvre un peintre sur la vue, dans un "
                    "bloc <code>with</code>. Le peintre, un <code>QPainter</code>, dessine dans un "
                    "widget ou une image. Ces deux classes de Qt sont des prérequis, rappelés dans "
                    "la page « Prérequis »."
                    "<br><br>S'il y a un instantané, la base appelle <code>paintState()</code> avec "
                    "le peintre et l'état figé de cet instantané. Sinon, elle ne dessine rien. Enfin, "
                    "<code>framePainted.emit()</code> émet la durée de l'image."
                    "<br><br>Le fond n'est pas dessiné ici. Un widget peut demander à Qt de peindre "
                    "son fond avant chaque appel de <code>paintEvent()</code>, d'une couleur qu'il "
                    "choisit : la vue des balles le fait (étape « Le constructeur »). "
                    "Une vue ne redéfinit pas <code>paintEvent()</code> : elle écrit son dessin dans "
                    "<code>paintState()</code>, qui reçoit le peintre déjà ouvert. La sortie du bloc "
                    "<code>with</code> ferme le peintre, après l'appel."
                ),
                run=self._paintEventOnly,
                codeSource=(Base.paintEvent,),
                references=[
                    ("QSimulationView.paintEvent", edustem_doc_url(Base, "paintEvent")),
                    ("QPainter", qt_doc_url("QtGui", "QPainter")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La vue des balles : une sous-classe",
                explanation=(
                    "La classe <code>QBouncingBallsView</code>, du module "
                    "<code>q_bouncing_balls_view.py</code> de l'exemple, est la vue des balles. "
                    "Elle dérive de <code>QSimulationView[BouncingBallsState]</code> : le type "
                    "<code>S</code> de la base y devient l'état figé des balles (notion 2.1). Elle "
                    "n'écrit que ce qui lui est propre."
                    + QStepWalkthrough.DiagramMarker +
                    "Dans le diagramme, le gris est la couleur du code de l'exemple. Le signe "
                    "<code>#</code> marque un membre protégé, comme <code>_Margin</code> (étape « La "
                    "transformation du peintre »), et <code>+</code>, un membre public."
                    "<br><br>Le code montre son plan, sans les corps des méthodes, que les étapes "
                    "suivantes lisent :"
                    "<ul>"
                    "<li><code>pixelsPerMetreChanged(pixelsPerMetre)</code>, un signal, émis quand "
                    "l'échelle du dessin change (étape « L'échelle annoncée ») ;</li>"
                    "<li><code>BackgroundColor</code>, <code>BallColor</code> et "
                    "<code>BoxColor</code>, trois constantes de classe, les couleurs du fond, des "
                    "balles et des parois. Chacune se lit à l'étape qui s'en sert, le fond dès "
                    "l'étape suivante ;</li>"
                    "<li><code>_Margin</code>, une constante elle aussi : la marge entre la boîte et "
                    "les bords, en pixels (étape « Le cadrage ») ;</li>"
                    "<li><code>__init__(parent=None)</code> et <code>sizeHint()</code> règlent la "
                    "taille et le fond de la vue (étape « Le constructeur ») ;</li>"
                    "<li><code>pixelsPerMetre()</code> rend l'échelle du dessin, en pixels par "
                    "mètre (étape « L'échelle ») ;</li>"
                    "<li><code>paintState()</code> dessine la boîte et les balles (de l'étape « La "
                    "transformation du peintre » à l'étape « Les balles ») ; son commentaire « 1. » nomme "
                    "<code>_fitInView()</code>, une méthode de la base, présentée à l'étape « Le "
                    "cadrage » ;</li>"
                    "<li><code>showSnapshot()</code>, une redéfinition du slot de la base, "
                    "<code>resizeEvent()</code> et la méthode privée "
                    "<code>__updatePixelsPerMetre()</code> annoncent l'échelle quand elle change "
                    "(étape « L'échelle annoncée »).</li>"
                    "</ul>"
                    "Rien ne s'exécute : la vue reste cachée jusqu'à l'étape « Le constructeur »."
                ),
                run=self._viewOutlineOnly,
                codeSource=(QStepWalkthrough.ClassOutline(View, bodyComment="étapes suivantes"),),
                diagram=uml_diagram("view-balls"),
                diagramNote=_ProtectedDiagramNote,
                references=[("QBouncingBallsView", edustem_doc_url(View))],
            ),
            QStepWalkthrough.Step(
                title="Une couleur de classe : BackgroundColor",
                explanation=(
                    "Le code montre la constante <code>BackgroundColor</code>, la couleur du fond de la "
                    "vue. L'appel <code>QColor(\"#10141c\")</code> crée une couleur de son code "
                    "hexadécimal : deux chiffres pour le rouge, deux pour le vert, deux pour le bleu. "
                    "L'annotation <code>Final</code> la déclare constante (prérequis du chapitre)."
                    "<br><br>Son nom s'écrit comme un nom de classe, comme <code>Radius</code> "
                    "(notion 2.1) : la vue est une classe de Qt, et la simulation suit la même "
                    "convention. Les deux autres couleurs s'écrivent de même (étapes « Les parois » "
                    "et « Les balles »)."
                    "<br><br>Rien ne s'exécute : l'étape suivante se sert de cette couleur."
                ),
                run=self._backgroundColorOnly,
                codeSource=(QStepWalkthrough.ClassOutline(View, ["BackgroundColor"]),),
                references=[("QColor", qt_doc_url("QtGui", "QColor"))],
            ),
            QStepWalkthrough.Step(
                title="Le constructeur : la taille et le fond",
                explanation=(
                    "Le constructeur de la vue des balles passe d'abord "
                    "<code>BouncingBallsState</code> au constructeur de la base : la base ne garde que "
                    "les instantanés dont l'état figé est de ce type (étape « Recevoir »). Il range "
                    "ensuite 0.0 dans l'attribut privé <code>self.__pixelsPerMetre</code>, la "
                    "dernière échelle annoncée (étape « L'échelle annoncée »). Puis il règle deux "
                    "choses."
                    "<ul>"
                    "<li><b>La taille.</b> La politique de taille "
                    "<code>QSizePolicy.Policy.Expanding</code>, dans les deux directions : la vue "
                    "prend toute la place qu'on lui laisse. La méthode <code>sizeHint()</code>, une "
                    "redéfinition, rend la taille préférée de la vue, 480 × 480 pixels : celle que "
                    "la vue propose au layout. Avec <code>Expanding</code>, le layout lui en donne "
                    "plus si la place le permet, ou moins si elle manque.</li>"
                    "<li><b>Le fond.</b> La <b>palette</b> d'un widget, un <code>QPalette</code>, "
                    "associe une couleur à chaque rôle ; le rôle <code>Window</code> est celui du "
                    "fond. La méthode <code>palette()</code> rend une copie de la palette de la vue. "
                    "Le constructeur y met <code>BackgroundColor</code> (étape précédente) pour ce "
                    "rôle, puis la rend à la vue par <code>setPalette()</code> : modifier la copie "
                    "seule ne changerait rien. La méthode "
                    "<code>setAutoFillBackground(True)</code> demande ensuite à Qt de peindre ce "
                    "fond avant chaque appel de <code>paintEvent()</code>. La vue n'a donc rien à "
                    "peindre pour son fond.</li>"
                    "</ul>"
                    "La vue existe déjà : la page la crée par <code>createView()</code> "
                    "avant la première étape, et la garde cachée jusqu'ici. Cette étape la montre, à "
                    "gauche : sans instantané, la base n'appelle pas <code>paintState()</code>, et "
                    "seul le fond paraît."
                ),
                run=self._viewAlreadyCreated,
                codeSource=(QStepWalkthrough.ClassOutline(View, ["BackgroundColor", "__init__", "sizeHint"],
                                                          complete=["__init__", "sizeHint"]),
                            self.createView),
                references=[
                    ("QWidget.autoFillBackground", qt_doc_url("QtWidgets", "QWidget", "autoFillBackground")),
                    ("QPalette", qt_doc_url("QtGui", "QPalette")),
                ],
            ),
            QStepWalkthrough.Step(
                title="La transformation du peintre",
                explanation=(
                    "La méthode <code>paintState(painter, state)</code> de la vue des balles reçoit "
                    "le peintre, déjà ouvert, et l'état figé du dernier instantané, un "
                    "<code>BouncingBallsState</code>. Ses commentaires numérotent trois temps : le "
                    "cadrage, les parois, les balles. Cette étape et l'étape « Les parois » citent "
                    "chacune son temps, tiré du source de la méthode ; l'étape « Les balles » montre "
                    "la méthode en entier."
                    "<br><br><b>La transformation du peintre.</b> Un peintre a une "
                    "<b>transformation</b> : la règle qui change chaque coordonnée qu'on lui donne en "
                    "pixels du widget. Par défaut, elle ne change rien : une coordonnée est un pixel, "
                    "l'origine est le coin supérieur gauche du widget, et l'axe y descend. La "
                    "simulation compte en mètres : l'origine est le coin inférieur gauche de la "
                    "boîte, et l'axe y monte. Plutôt que de convertir chaque coordonnée, la vue "
                    "change la transformation, une fois, avant de dessiner. Le changement ne dure "
                    "que le temps d'un dessin : le peintre se ferme après "
                    "<code>paintState()</code> (étape « Dessiner »), et chaque dessin règle de "
                    "nouveau la transformation de son peintre."
                    "<br><br><b>1. Le cadrage.</b> Le premier temps de <code>paintState()</code> :"
                    + _paint_state_excerpt("# 1.", "scale =") +
                    "La variable <code>box</code>, un <code>QRectF</code>, est le carré de coin (0, 0) "
                    "et de côté <code>boxSize</code>, en mètres : la boîte des balles. La méthode "
                    "<code>_fitInView()</code>, de la base, remplace la transformation du peintre pour "
                    "que cette boîte tienne dans la vue, à <code>_Margin</code> pixels des bords : tout "
                    "ce que le peintre dessine ensuite passe des mètres aux pixels. Elle rend "
                    "l'échelle, en pixels par mètre, rangée dans <code>scale</code>. L'étape suivante "
                    "la lit en détail."
                    "<br><br><b>Les membres protégés.</b> Les noms <code>_fitInView</code> et "
                    "<code>_Margin</code> commencent par un seul souligné : par convention, ce sont "
                    "des membres <b>protégés</b>, réservés à la classe et à ses classes dérivées. "
                    "La vue des balles, dérivée de la base, appelle donc <code>_fitInView()</code>, "
                    "et une classe dérivée de la vue pourrait lire <code>_Margin</code>. Python "
                    "ne l'interdit pas aux autres classes ; la convention le leur déconseille. Deux "
                    "soulignés, eux, rendent un nom privé, comme <code>self.__rate</code> (notion "
                    "1.1)."
                    "<br><br>Rien ne change encore à gauche : la vue n'a pas d'instantané. Le dessin "
                    "paraît à l'étape « Brancher la vue », quand le premier instantané arrive."
                ),
                run=self._painterTransformOnly,
                codeSource=(),
                references=[
                    ("QBouncingBallsView.paintState", edustem_doc_url(View, "paintState")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Le cadrage : _fitInView()",
                explanation=(
                    "La méthode "
                    "<code>_fitInView(painter, rect, viewport=None, margin=0.0, yUp=True)</code>, "
                    "un membre protégé de la base, règle le peintre pour que la boîte "
                    "<code>rect</code>, en unités de la simulation, tienne dans la vue. Le code, sous "
                    "l'explication, montre sa signature ; son corps reste dans la bibliothèque, et sa "
                    "documentation le décrit (lien ci-dessous). La vue lui passe deux valeurs :"
                    "<ul>"
                    "<li><code>rect</code> : la boîte <code>box</code>, en mètres ;</li>"
                    "<li><code>margin</code> : l'espace laissé libre, au moins, entre la boîte et "
                    "chaque bord, en pixels. La vue passe sa constante <code>_Margin</code>, 10.</li>"
                    "</ul>"
                    "Les deux autres paramètres gardent leur défaut. Le paramètre <code>viewport</code> "
                    "est le rectangle où placer la boîte, en pixels ; son défaut, "
                    "<code>None</code>, désigne la vue entière. Le paramètre <code>yUp</code>, vrai par "
                    "défaut, met l'axe y vers le haut."
                    "<br><br>La boîte garde ses proportions : x et y ont la même échelle, la plus "
                    "grande qui fait tenir la boîte entière dans la vue, moins les marges. Le centre "
                    "de la boîte tombe au centre de la vue. Dans une vue qui n'est pas carrée, la "
                    "boîte, carrée, ne remplit donc pas le côté long : ses deux bords gardent plus "
                    "que la marge, à parts égales. La méthode rend cette échelle, en pixels par "
                    "mètre. Si la vue, moins ses marges, n'a plus de largeur ou plus de hauteur, "
                    "aucune échelle ne fait tenir la boîte : la méthode rend alors 1, une valeur de "
                    "repli."
                    "<br><br>À la taille préférée de la vue, 480 × 480 pixels, il reste "
                    "480 − 2 × 10 = 460 pixels pour la boîte de 5 m (notion 2.1) : 92 pixels par "
                    "mètre. Le centre de la boîte, (2,5 ; 2,5) en mètres, tombe au pixel (240, 240). "
                    "Un point (x, y), en mètres, atterrit au pixel "
                    "(240 + 92 × (x − 2,5), 240 − 92 × (y − 2,5)). Le signe moins vient de "
                    "<code>yUp</code>, vrai par défaut : il retourne l'axe y. Le coin (0, 0) de la "
                    "boîte atterrit ainsi au pixel (10, 470), en bas à gauche."
                    "<br><br>Rien ne change encore à gauche, pour la même raison qu'à l'étape "
                    "précédente."
                ),
                run=self._fitInViewOnly,
                codeSource=(QStepWalkthrough.ClassOutline(Base, ["_fitInView"],
                                                          bodyComment="corps non montré : sa documentation"),),
                diagram=uml_diagram("view-fit"),
                diagramNote=_ProtectedDiagramNote,
                references=[
                    ("QSimulationView._fitInView", edustem_doc_url(Base, "_fitInView")),
                    ("QBouncingBallsView.paintState", edustem_doc_url(View, "paintState")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les parois : un stylo cosmétique",
                explanation=(
                    "La suite de <code>paintState()</code>, après le cadrage :"
                    + _paint_state_excerpt("painter.setRenderHint", "painter.drawRect") +
                    "<b>L'anticrénelage.</b> La ligne qui suit l'appel de <code>_fitInView()</code>, "
                    "<code>setRenderHint()</code>, demande l'anticrénelage "
                    "(<code>Antialiasing</code>) : il lisse les bords de tout ce que le peintre "
                    "dessine ensuite, parois et balles. Il ne fait pas partie du cadrage, qui ne "
                    "change que la transformation."
                    "<br><br><b>2. Les parois</b>, dessinées en mètres par <code>box</code> : un "
                    "contour, sans remplissage. Le stylo (<code>QPen</code>, par "
                    "<code>setPen()</code>) trace les contours ; la brosse (<code>setBrush()</code>) "
                    "remplit l'intérieur, et <code>Qt.BrushStyle.NoBrush</code> n'en met aucune. "
                    "L'appel <code>QPen(self.BoxColor, 1.5)</code> crée un stylo de largeur 1,5, de "
                    "la couleur des parois : <code>BoxColor</code>, une couleur de classe, écrite "
                    "comme <code>BackgroundColor</code> (étape « Une couleur de classe »). L'appel "
                    "<code>drawRect(box)</code> trace le contour de la boîte."
                    "<br><br>La transformation du peintre agit aussi sur l'épaisseur des traits : un "
                    "stylo de largeur 1,5 tracerait 1,5 m, soit 138 pixels à 92 pixels par mètre. "
                    "L'appel <code>pen.setCosmetic(True)</code> rend le stylo <b>cosmétique</b> : sa "
                    "largeur reste en pixels, quelle que soit la transformation."
                    "<br><br>Rien ne change encore à gauche, pour la même raison qu'à l'étape "
                    "précédente."
                ),
                run=self._wallsOnly,
                codeSource=(),
                references=[
                    ("QPen.setCosmetic", qt_doc_url("QtGui", "QPen", "setCosmetic")),
                    ("QPainter.setRenderHint", qt_doc_url("QtGui", "QPainter", "setRenderHint")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Les balles : drawEllipse()",
                explanation=(
                    "Le code montre maintenant <code>paintState()</code> en entier : ses deux premiers "
                    "temps, lus aux étapes « La transformation du peintre » et « Les parois », puis le "
                    "troisième."
                    "<br><br>Le troisième temps dessine les balles, en mètres "
                    "lui aussi : un remplissage, sans contour, <code>Qt.PenStyle.NoPen</code> "
                    "retirant le stylo. La brosse prend la couleur des balles, <code>BallColor</code>, "
                    "la dernière couleur de classe. La méthode <code>drawEllipse(centre, rx, ry)</code> dessine "
                    "une ellipse de deux rayons, ici égaux : un disque, centré en "
                    "<code>QPointF(x, y)</code>."
                    "<br><br>À 92 pixels par mètre, une balle de 5 cm de rayon (<code>Radius</code>, "
                    "notion 2.1) a 4,6 pixels de rayon à l'écran. Le code lit ce rayon dans l'état "
                    "figé, par <code>state.radius</code> : <code>frozenState()</code> recopie "
                    "<code>Radius</code> dans ce champ (notion 2.1). Dans une petite vue, son rayon "
                    "tomberait sous le pixel : l'anticrénelage n'en peindrait qu'un point pâle, à "
                    "peine visible. <code>max(state.radius, 1.0 / scale)</code> lui garde au moins un "
                    "pixel de rayon, soit <code>1.0 / scale</code> mètre."
                    "<br><br>La boucle est nécessaire : <code>QPainter</code> n'a pas d'appel qui "
                    "dessine toutes les ellipses d'un tableau. La méthode <code>tolist()</code> "
                    "change le tableau des positions, de forme (n, 2), en une liste de n paires : "
                    "une liste <code>[x, y]</code> de deux nombres de Python par balle. L'en-tête "
                    "<code>for x, y in …</code> défait chaque paire en <code>x</code> et "
                    "<code>y</code>. La boucle parcourt cette liste plus vite que les rangées du "
                    "tableau numpy. Parcourir le tableau créerait, à chaque balle, un petit tableau "
                    "pour la rangée, puis deux nombres numpy. La méthode <code>tolist()</code> fait "
                    "toute la conversion en un seul appel, et la boucle ne manipule ensuite que des "
                    "nombres de Python."
                ),
                run=self._paintStateOnly,
                codeSource=(View.paintState,),
                references=[
                    ("QBouncingBallsView.paintState", edustem_doc_url(View, "paintState")),
                    ("QPainter.drawEllipse", qt_doc_url("QtGui", "QPainter", "drawEllipse")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Brancher la vue : snapshotReady et lastSnapshot()",
                explanation=(
                    "La vue se branche sur la livraison du moteur comme la lecture de la notion "
                    "1.2 : <code>snapshotReady</code> vers le slot <code>showSnapshot()</code>. Les "
                    "deux cents balles du moteur paraissent dans la vue, à leur état initial."
                    "<br><br><b>La règle du branchement</b> (notion 1.2). Le moteur livre son "
                    "instantané 0 au plus tôt quand le fil de l'interface revient à sa boucle "
                    "d'événements. Un branchement fait dans la méthode qui construit le moteur le "
                    "reçoit donc toujours. Un branchement fait plus tard l'a peut-être manqué : il "
                    "branche le signal, et lit en plus <code>lastSnapshot()</code>."
                    "<br><br>Cette page branche plus tard : elle a construit le moteur au "
                    "récapitulatif, et le fil de l'interface est revenu à sa boucle d'événements "
                    "avant cette étape. Elle fait donc les deux. Si l'instantané 0 a déjà été livré, "
                    "<code>lastSnapshot()</code> le rend. S'il rend <code>None</code>, l'instantané 0 "
                    "n'est pas encore livré, et le signal l'apportera."
                ),
                run=self.connectView,
                references=[
                    ("QSimulationEngine.snapshotReady", edustem_doc_url(QSimulationEngine, "snapshotReady")),
                    ("QSimulationEngine.lastSnapshot", edustem_doc_url(QSimulationEngine, "lastSnapshot")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'échelle : pixelsPerMetre()",
                explanation=(
                    "L'échelle du dessin, en pixels par mètre, dépend de la taille de la vue et du "
                    "côté de la boîte, qui vient de l'instantané. Une barre d'état peut l'afficher. "
                    "La méthode <code>_fitInView()</code> la calcule, mais seulement pendant un "
                    "dessin : elle a besoin du peintre, qui n'existe que le temps d'un dessin. Hors "
                    "du dessin, la vue ne peut donc pas l'appeler."
                    "<br><br>La méthode <code>pixelsPerMetre()</code> de la vue reprend donc la règle "
                    "de <code>_fitInView()</code> : si la règle de la base changeait, la vue devrait "
                    "la suivre. Pour une boîte carrée, la règle se réduit à une division :"
                    "<ul>"
                    "<li>la variable <code>side</code> est le côté du plus grand carré qui tient dans "
                    "la vue, moins les marges, en pixels. Les méthodes <code>self.width()</code> et "
                    "<code>self.height()</code> rendent la taille de la vue, en pixels ; le plus petit "
                    "des deux côtés décide, et le côté long garde plus que la marge (étape « Le "
                    "cadrage ») ;</li>"
                    "<li>l'échelle est <code>side</code> divisé par <code>boxSize</code>, le côté de "
                    "la boîte, en mètres : 92 à la taille préférée, (480 − 2 × 10) / 5.</li>"
                    "</ul>"
                    "Deux cas à part. Si le plus petit côté de la vue ne dépasse pas les deux marges, "
                    "20 pixels, il ne reste aucun carré : aucune échelle ne fait tenir la boîte. La "
                    "méthode rend alors 1, la valeur de repli de <code>_fitInView()</code> (étape « Le "
                    "cadrage »). Avant le premier instantané, la vue ne connaît pas la boîte : la "
                    "méthode rend 0."
                    "<br><br>Rien ne s'exécute : les deux étapes suivantes font suivre l'échelle à la "
                    "lecture."
                ),
                run=self._pixelsPerMetreOnly,
                codeSource=(View.pixelsPerMetre,),
                references=[
                    ("QBouncingBallsView.pixelsPerMetre", edustem_doc_url(View, "pixelsPerMetre")),
                    ("QSimulationView._fitInView", edustem_doc_url(Base, "_fitInView")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'échelle annoncée : pixelsPerMetreChanged et resizeEvent()",
                explanation=(
                    "L'échelle change à un redimensionnement de la vue, ou avec un instantané qui "
                    "porte une autre boîte. La vue l'annonce alors, par son signal "
                    "<code>pixelsPerMetreChanged</code>, avec la nouvelle valeur. Le code montre "
                    "comment, en trois méthodes de la vue :"
                    "<ul>"
                    "<li>la redéfinition de <code>showSnapshot()</code> porte <code>@override</code> en "
                    "premier, puis <code>@Slot(Snapshot)</code>, par convention de la bibliothèque. La "
                    "redéfinition appelle d'abord le slot de "
                    "la base, par <code>super()</code>. Si la base a gardé l'instantané, "
                    "<code>snapshot()</code> rend ce même objet, ce que vérifie <code>is</code> (le "
                    "même objet, et non seulement un objet égal) : "
                    "la vue vérifie alors l'échelle, car un instantané peut porter une autre "
                    "boîte. Un instantané ignoré par la base ne change rien ;</li>"
                    "<li>Qt appelle <code>resizeEvent(event)</code> à chaque changement de taille "
                    "du widget, avec un <code>QResizeEvent</code>, qui porte l'ancienne et la "
                    "nouvelle taille. La redéfinition appelle d'abord la méthode de base, par "
                    "<code>super()</code>, puis vérifie l'échelle ;</li>"
                    "<li><code>__updatePixelsPerMetre()</code> compare l'échelle à la dernière "
                    "annoncée, gardée dans <code>self.__pixelsPerMetre</code>. Si elle a changé, "
                    "elle la garde et émet <code>pixelsPerMetreChanged</code> avec la nouvelle "
                    "valeur.</li>"
                    "</ul>"
                    "Rien ne s'exécute : l'étape suivante branche ce signal sur la lecture."
                ),
                run=self._scaleAnnouncementOnly,
                codeSource=(View.showSnapshot, View.resizeEvent,
                            private_member(View, "updatePixelsPerMetre")),
                references=[
                    ("QBouncingBallsView.pixelsPerMetreChanged",
                     edustem_doc_url(View, "pixelsPerMetreChanged")),
                    ("QWidget.resizeEvent", qt_doc_url("QtWidgets", "QWidget", "resizeEvent")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'échelle dans la lecture : showScale()",
                explanation=(
                    "La page branche le signal <code>pixelsPerMetreChanged</code> (étape précédente) "
                    "sur son slot <code>showScale(pixelsPerMetre)</code>, qui écrit l'échelle dans la "
                    "lecture. Le décorateur <code>@Slot(float)</code> déclare le type du nombre reçu. "
                    "Le format <code>:.1f</code>, dans une f-string, écrit un nombre avec une "
                    "décimale."
                    "<br><br>Le signal n'annonce que les changements à venir : "
                    "<code>connectScale()</code> écrit donc aussi l'échelle actuelle, une première "
                    "fois, par <code>pixelsPerMetre()</code> (étape « L'échelle »). Si l'instantané 0 "
                    "n'est pas encore livré, elle écrit 0.0, et le signal apporte l'échelle à son "
                    "arrivée."
                    "<br><br><i>Essai</i> : déplacez la séparation entre la vue et le panneau "
                    "d'étapes, ou redimensionnez la fenêtre. La boîte suit la vue, et la lecture "
                    "suit l'échelle."
                ),
                run=self.connectScale,
                codeSource=(self.connectScale, self.showScale),
                references=[
                    ("QBouncingBallsView.pixelsPerMetreChanged",
                     edustem_doc_url(View, "pixelsPerMetreChanged")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Démarrer : la vue suit le moteur",
                explanation=(
                    "La commande <code>start()</code>, de la notion 1.2, démarre les tics. Le geste est connu ; la nouveauté "
                    "est la vue qui suit les livraisons. Chaque instantané livré passe par "
                    "<code>showSnapshot()</code>, qui demande un dessin (étape « Recevoir »). Son "
                    "contraire est <code>pause()</code>, de la notion 1.2 : cette page n'a pas de "
                    "bouton pour l'appeler, mais quitter la notion met le moteur en pause."
                    "<br><br>Le tic a la période de 8 ms que proposent les balles. À chaque tic, "
                    "le moteur calcule les pas dus au temps réel écoulé : huit pas de 1 ms, le pas "
                    "de temps des balles (notion 2.1). Les balles suivent donc la "
                    "montre : une balle lâchée du haut de la boîte, à 5 m, touche le sol en une seconde environ. Sans période, le tic "
                    "ferait un pas au plus vite, et les balles iraient aussi vite que la machine "
                    "le permet, plusieurs fois trop vite selon la machine (notion 1.2)."
                    "<br><br>La livraison garde sa période par défaut, 16 ms (notion 1.2) : "
                    "environ soixante instantanés par seconde, un par image d'un écran à 60 Hz. La "
                    "notion 2.3 montre la configuration d'une vraie application."
                ),
                run=self.startBalls,
                references=[("QSimulationEngine.start", edustem_doc_url(QSimulationEngine, "start"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : la vue sans moteur",
                explanation=(
                    "Cet essai donne à la vue un instantané, sans moteur. <b>Il ne fait partie ni "
                    "de la vue ni du contrat de la simulation</b> (notion 1.1) : il montre que la vue se teste seule."
                    "<br><br>La fonction <code>showSnapshotWithoutEngine()</code> a été écrite pour ce "
                    "guide, dans le module de cette notion. Elle rend ses lignes de lecture, une "
                    "liste de chaînes au format <code>appel -&gt; valeur</code>, que la page "
                    "réunit par <code>\"\\n\".join(lines)</code> (<code>join()</code>, notion 1.1, "
                    "étape « Plusieurs aiguilles » ; <code>\"\\n\"</code> est le saut de ligne) et "
                    "écrit dans la "
                    "lecture."
                    "<br><br>L'essai crée une vue neuve, qui n'est jamais affichée, et lui donne la "
                    "taille préférée par <code>resize(480, 480)</code>. Avant tout instantané, la "
                    "vue n'a ni instantané ni échelle. L'essai construit ensuite un instantané à la "
                    "main, par le constructeur de <code>Snapshot</code> (notion 1.2) : le temps, le "
                    "nombre de pas, le pas de temps et l'état figé. Les autres champs, des mesures du "
                    "moteur (notion 3.5), gardent leur valeur par défaut. L'état figé, que rend "
                    "<code>frozenState()</code>, est celui "
                    "de vingt balles, au temps 0. Après <code>showSnapshot()</code>, la vue garde "
                    "les vingt balles : <code>count</code>, une propriété de l'état figé (notion 2.1), "
                    "en donne le nombre, et l'échelle vaut 92 pixels par mètre : (480 − 2 × 10) / 5."
                    "<br><br>La vue de la page, à gauche, ne change pas : elle suit toujours le "
                    "moteur. Le slot <code>showScale()</code> reste branché : un redimensionnement "
                    "remplace les lignes de l'essai par l'échelle. Revenir à cette étape les "
                    "réécrit."
                ),
                run=self.showSnapshotWithoutEngine,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(showSnapshotWithoutEngine, self.showSnapshotWithoutEngine),
                references=[("QSimulationView.showSnapshot", edustem_doc_url(Base, "showSnapshot"))],
            ),
        ]
