"""Notion 2.2 : la vue, d'abord la base de la bibliothèque, puis la vue des balles qui en dérive.

Le code montré est le source réel de deux modules. `q_simulation_view.py`,
dans `edustem.pyside6.simulation.widgets` : `QSimulationView`, la base de
toute vue, qui garde le dernier instantané, demande un dessin et le mesure.
`q_bouncing_balls_view.py`, dans l'exemple
`edustem.pyside6.simulation.examples.bouncing_balls` : `QBouncingBallsView`,
qui en dérive et fournit le dessin des balles, en mètres. Le protocole
d'une vue se lit une seule fois, dans la base ; la vue des balles en est un
cas. Elle se branche ensuite sur la livraison du moteur selon la règle du
branchement (`lastSnapshot()`).

Étapes couvertes : récapitulatif, un moteur de deux cents balles ; le plan
de la base ; la réception (`showSnapshot`) ; le dessin (`paintEvent`) ; la
vue des balles, une sous-classe ; des mètres aux pixels (`paintState`,
`translate()`, `scale()`, crayon cosmétique) ; le branchement sur
`snapshotReady` ; l'échelle annoncée (`pixelsPerMetreChanged`,
`resizeEvent`) ; la vue qui suit le moteur. Pas d'étape « À vous » : la
notion lit du code. L'annexe « Vérification explicite, hors du moteur » la ferme : la vue
essayée sans moteur, par la fonction `show_snapshot_without_engine()` du module.

Plomberie, jamais montrée : `pauseEnginesWhileHidden` met le moteur en
pause quand la page est cachée ; `_resetState` arrête et détruit le
moteur, puis remplace la vue par une vue neuve, créée par la méthode
montrée `createView()` : une vue ne peut pas oublier son instantané.

Chaque étape est une méthode de `QTopicViewTab` : elle lit et modifie
directement les attributs de la page, sans objet de contexte intermédiaire
(voir le SKILL "interactive-walkthrough-app", §2).
"""

from __future__ import annotations

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ...simulation.core.q_simulation_engine import QSimulationEngine
from ...simulation.core.simulation_contract import Snapshot
from ...simulation.examples.bouncing_balls.bouncing_balls import BouncingBalls
from ...simulation.examples.bouncing_balls.q_bouncing_balls_view import QBouncingBallsView
from ...simulation.widgets.q_simulation_view import QSimulationView
from ...widgets.q_abstract_widget import QAbstractWidget
from ..common.doc_urls import edustem_doc_url, qt_doc_url
from ..common.private_members import private_member
from ..common.q_readout_label import QReadoutLabel
from ..common.q_step_walkthrough import QStepWalkthrough, createSplitterLayout
from .q_engine_guard import pauseEnginesWhileHidden, shutDownEngines
from .uml_diagrams import uml_diagram


def show_snapshot_without_engine() -> list[str]:
    """Donne à une vue neuve, sans moteur, un instantané construit dans le code.

    Lit ensuite ce qu'elle garde.
    """
    view = QBouncingBallsView()
    view.resize(480, 480)
    lines = [f"view.snapshot() -> {view.snapshot()}",
             f"view.pixelsPerMetre() -> {view.pixelsPerMetre()}"]
    balls = BouncingBalls(20)
    snapshot = Snapshot(time=0.0, step_count=0, dt=balls.dt, state=balls.frozen_state())
    view.showSnapshot(snapshot)
    lines += [f"view.snapshot().state.count -> {view.snapshot().state.count}",
              f"view.pixelsPerMetre() -> {view.pixelsPerMetre()}"]
    return lines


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
        "dessiner, puis la vue des balles, qui en dérive et dessine en mètres ; la brancher au moteur."
    )
    KeyConcepts = [
        "<b>Vue</b> : le widget qui dessine les instantanés ; elle n'appelle jamais la simulation.",
        "<b>Base des vues</b> : la classe de la bibliothèque qui garde le dernier instantané, demande "
        "un dessin et le mesure ; une vue y ajoute au moins le dessin de l'état.",
        "<b>Demande de dessin</b> : la vue garde l'instantané reçu et demande un dessin ; Qt dessine "
        "plus tard, et fusionne les demandes rapprochées.",
        "<b>Transformation du peintre</b> : une translation, puis une mise à l'échelle, font passer "
        "des mètres aux pixels et retournent l'axe vertical.",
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
        "QBouncingBallsView", "QBouncingBallsView.pixelsPerMetreChanged", "QBouncingBallsView.pixelsPerMetre",
        "QBouncingBallsView.sizeHint", "QBouncingBallsView.resizeEvent",
        "QPainter.translate", "QPainter.scale", "QPen.setCosmetic", "QPalette", "QWidget.setAutoFillBackground",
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
        """Crée un moteur sur deux cents balles, avec un tic de 10 ms."""
        self.engine = QSimulationEngine(BouncingBalls(200), self)
        self.engine.setTickPeriod(10)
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

    def _viewAlreadyCreated(self) -> None:
        """Montre la vue, créée avec la page."""
        self.view.show()

    def _paintStateOnly(self) -> None:
        """Deux méthodes de la vue : rien ne s'exécute."""

    def connectView(self) -> None:
        """Branche la vue sur la livraison.

        Lui donne ensuite l'instantané déjà livré, s'il y en a un.
        """
        self.engine.snapshotReady.connect(self.view.showSnapshot)
        snapshot = self.engine.lastSnapshot()
        if snapshot is not None:
            self.view.showSnapshot(snapshot)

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

    def startBalls(self) -> None:
        """Démarre les tics du moteur."""
        self.engine.start()

    def showSnapshotWithoutEngine(self) -> None:
        """Fait l'essai de la vue sans moteur, puis écrit ses lignes dans la lecture."""
        lines = show_snapshot_without_engine()
        self.readout.setText("\n".join(lines))

    def _buildSteps(self) -> list[QStepWalkthrough.Step]:
        """Construit la séquence d'étapes de la notion, dans l'ordre."""
        Base = QSimulationView
        View = QBouncingBallsView
        return [
            QStepWalkthrough.Step(
                title="Récapitulatif : le moteur des balles",
                explanation=(
                    "Rien de nouveau : la simulation des balles (notion 2.1), la construction du "
                    "moteur et la période du tic (notion 1.2). Deux cents balles, confiées au "
                    "moteur dès sa construction : la page ne les appelle plus. Le tic bat toutes "
                    "les 10 ms : les balles suivront la montre (étape « Démarrer »)."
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
                    "<code>q_simulation_view.py</code> de <code>simulation.widgets</code>. Une vue "
                    "en dérive et fournit au moins le dessin de l'état, <code>paintState()</code>."
                    + QStepWalkthrough.DiagramMarker +
                    "Le code montre le plan de la base, dans l'ordre :"
                    "<ul>"
                    "<li><code>framePainted(seconds)</code>, un signal, émis après chaque image "
                    "dessinée avec la durée du dessin en secondes ; il servira en notion 2.3. "
                    "L'argument <code>arguments=[\"seconds\"]</code> nomme le paramètre du "
                    "signal ;</li>"
                    "<li><code>__init__(stateType, parent=None)</code>, en entier : il range le type "
                    "de l'état figé que la vue dessine, puis un instantané <code>None</code> : la vue "
                    "naît vide ;</li>"
                    "<li><code>snapshot()</code> rend le dernier instantané gardé, ou "
                    "<code>None</code> avant le premier ; il ne copie rien ;</li>"
                    "<li><code>showSnapshot(snapshot)</code>, un slot, garde un instantané et "
                    "demande un dessin (étape « Recevoir ») ;</li>"
                    "<li><code>paintState(painter, state)</code> dessine l'état figé que porte "
                    "l'instantané, son champ <code>state</code> : la seule méthode "
                    "qu'une vue doit fournir (étape « Des mètres aux pixels ») ;</li>"
                    "<li><code>paintEvent(event)</code>, une redéfinition, que Qt appelle quand la "
                    "vue doit être dessinée (étape « Dessiner »).</li>"
                    "</ul>"
                    "<b>Une classe générique.</b> Comme <code>Simulation[S]</code> (notion 1.1), "
                    "<code>QSimulationView[S]</code> est générique : <code>S</code> est le type de "
                    "l'état figé que la vue dessine. À l'exécution, une vue ne sait pas quel type a pris "
                    "<code>S</code> : <code>isinstance()</code> ne peut pas le tester. Le type passe "
                    "donc aussi au constructeur, <code>stateType</code>."
                    "<br><br><b>Une classe abstraite.</b> La méthode <code>paintState()</code> porte "
                    "<code>@abstractmethod</code> : Python refuse de créer une vue qui ne la fournit "
                    "pas. La classe <code>QSimulationView</code> dérive pour cela de "
                    "<code>QAbstractWidget</code>, une classe d'edustem hors du moteur, en pointillé "
                    "dans le diagramme comme toute classe hors du moteur : un <code>QWidget</code> "
                    "où <code>@abstractmethod</code> agit. Sur un <code>QWidget</code> seul, le "
                    "décorateur reste sans effet : Python créerait la vue quand même. On admet ici "
                    "ce mécanisme sans détail. Dans les diagrammes, le violet est la couleur des vues."
                ),
                run=self._baseOnly,
                # The members this step explains; the protected framing, _fitInView(), waits for T-260.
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
                    "est du type passé au constructeur. Sinon, la vue garde le précédent."
                    "<br><br>Le slot garde l'instantané, puis <code>update()</code> demande un "
                    "dessin, sans dessiner : Qt appellera <code>paintEvent()</code> au prochain tour "
                    "de la boucle d'événements. Qt fusionne aussi les demandes rapprochées : "
                    "plusieurs <code>update()</code> avant ce tour ne donnent qu'un dessin. Si les "
                    "instantanés arrivent plus vite que la vue ne se dessine, seul le dernier se "
                    "dessine. La méthode <code>snapshot()</code> rend l'instantané gardé, par exemple pour lire "
                    "le temps simulé."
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
                    "redimensionnement. La base mesure la durée de son dessin, entre deux appels de "
                    "<code>time.perf_counter()</code>, puis ouvre un peintre sur la vue, dans un "
                    "bloc <code>with</code>."
                    "<br><br>S'il y a un instantané, la base appelle <code>paintState()</code> avec "
                    "le peintre et l'état figé de cet instantané. Sinon, elle ne dessine rien. Enfin, "
                    "<code>framePainted.emit()</code> émet la durée de l'image."
                    "<br><br>Le fond n'est pas dessiné ici : Qt le peint avant "
                    "<code>paintEvent()</code>, de la couleur que la vue choisit (étape suivante). "
                    "Une vue ne redéfinit pas <code>paintEvent()</code> : elle écrit son dessin dans "
                    "<code>paintState()</code>, qui reçoit le peintre déjà ouvert. Le peintre se "
                    "ferme après l'appel : ses transformations ne durent que le temps d'un dessin."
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
                    "Le code montre son plan ; son constructeur et <code>sizeHint()</code> y sont "
                    "en entier, les autres corps se lisent aux étapes suivantes :"
                    "<ul>"
                    "<li><code>pixelsPerMetreChanged(pixelsPerMetre)</code>, un signal, émis quand "
                    "l'échelle du dessin change (étape « L'échelle annoncée ») ;</li>"
                    "<li><code>BackgroundColor</code>, <code>BallColor</code> et "
                    "<code>BoxColor</code>, trois couleurs de classe : le fond, les balles, les "
                    "parois. L'appel <code>QColor(\"#10141c\")</code> crée une couleur de son code "
                    "hexadécimal, rouge, vert et bleu. La constante <code>_Margin</code> est la marge entre la "
                    "boîte et les bords, en pixels. Ces constantes s'écrivent comme un nom de "
                    "classe, et non en majuscules comme <code>RADIUS</code> (notion 2.1) : dans une "
                    "classe de Qt, on suit la norme de Qt, et non PEP 8. Un seul souligné dit « usage interne », par convention, sans que "
                    "Python le protège ; deux soulignés rendent un nom privé, comme "
                    "<code>self.__rate</code> (notion 1.1) ;</li>"
                    "<li><code>__init__(parent=None)</code> passe <code>BouncingBallsState</code> au "
                    "constructeur de la base, puis règle la vue ;</li>"
                    "<li><code>pixelsPerMetre()</code> et <code>paintState()</code> : l'échelle et "
                    "le dessin (étape suivante) ;</li>"
                    "<li><code>showSnapshot()</code>, une redéfinition du slot de la base, et "
                    "<code>resizeEvent()</code> suivent l'échelle (étape « L'échelle "
                    "annoncée ») ;</li>"
                    "<li><code>sizeHint()</code> rend la taille préférée de la vue, 480 × 480 "
                    "pixels.</li>"
                    "</ul>"
                    "Le constructeur règle deux choses. D'abord la politique de taille "
                    "<code>QSizePolicy.Policy.Expanding</code>, "
                    "dans les deux directions : la vue prend toute la place qu'on lui laisse. Puis "
                    "le fond. La <b>palette</b> d'un widget, un <code>QPalette</code>, associe une "
                    "couleur à chaque rôle ; le rôle <code>Window</code> est celui du fond. Le "
                    "constructeur copie la palette, y met <code>BackgroundColor</code> pour ce rôle "
                    "et la rend à la vue. La méthode <code>setAutoFillBackground(True)</code> demande ensuite "
                    "à Qt de peindre ce fond avant chaque dessin. La vue n'a donc rien à peindre "
                    "pour son fond."
                    "<br><br>Dans le diagramme, le gris est la couleur du code de l'exemple."
                    "<br><br>La page crée sa vue une seule fois, à sa construction, par "
                    "<code>createView()</code> : ce code ne se rejoue pas d'une étape à l'autre. La vue paraît à gauche : sans instantané, la base n'appelle pas "
                    "<code>paintState()</code>, et seul le fond paraît."
                ),
                run=self._viewAlreadyCreated,
                codeSource=(QStepWalkthrough.ClassOutline(View, complete=["__init__", "sizeHint"],
                                                          bodyComment="étapes suivantes"),
                            self.createView),
                diagram=uml_diagram("view-balls"),
                references=[
                    ("QBouncingBallsView", edustem_doc_url(View)),
                    ("QWidget.autoFillBackground", qt_doc_url("QtWidgets", "QWidget", "autoFillBackground")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Des mètres aux pixels : paintState()",
                explanation=(
                    "La méthode <code>paintState(painter, state)</code> de la vue des balles reçoit "
                    "le peintre, déjà ouvert, et l'état figé du dernier instantané, un "
                    "<code>BouncingBallsState</code>. Par défaut, un peintre compte en pixels : "
                    "l'origine est le coin supérieur gauche du widget, et l'axe y descend. La "
                    "simulation compte en mètres : l'origine est le coin inférieur gauche de la "
                    "boîte, et l'axe y monte. Plutôt que de convertir chaque coordonnée, la vue "
                    "change le repère du peintre, une fois, avant de dessiner. Les commentaires "
                    "numérotent trois temps."
                    "<br><br><b>L'échelle.</b> La méthode <code>pixelsPerMetre()</code> la calcule. La boîte "
                    "occupe le plus grand carré qui tient dans la vue, à <code>_Margin</code> "
                    "pixels des bords, 10. La variable <code>side</code> est le côté de ce carré, en pixels, "
                    "et l'échelle vaut <code>side / box_size</code>. À la taille préférée, "
                    "480 × 480 pixels : (480 − 2 × 10) / 5 = 92 pixels par mètre. "
                    "L'appel <code>max(…, 1)</code> garde un côté d'au moins un pixel dans une vue "
                    "minuscule. Avant le premier instantané, la vue ne connaît pas la boîte : "
                    "l'échelle vaut 0."
                    "<br><br><b>1.</b> Les deux transformations, dans l'ordre des appels :"
                    "<ul>"
                    "<li><code>painter.translate(dx, dy)</code> déplace l'origine de dx pixels "
                    "vers la droite et de dy vers le bas : ici, au coin inférieur gauche de la "
                    "boîte, centrée dans la vue. Le carré centré laisse (largeur − côté) / 2 pixels "
                    "à sa gauche : c'est dx. Son bord inférieur est à mi-hauteur, plus un "
                    "demi-côté, puisque l'axe y du widget descend : dy vaut (hauteur + côté) / 2 ;</li>"
                    "<li><code>painter.scale(sx, sy)</code> multiplie ensuite les coordonnées, x "
                    "par sx et y par sy. Avec <code>scale(scale, -scale)</code>, un mètre devient "
                    "<code>scale</code> pixels, et le signe moins retourne l'axe y : il monte, "
                    "comme dans la simulation.</li>"
                    "</ul>"
                    "Un point (x, y), en mètres, atterrit donc au pixel "
                    "(dx + scale × x, dy − scale × y). Tout ce qui suit se dessine en mètres, "
                    "sans conversion : la boîte par <code>QRectF(0.0, 0.0, box_size, "
                    "box_size)</code>, chaque balle à son centre <code>QPointF(x, y)</code>."
                    "<br><br><b>2.</b> Les parois : un contour, sans remplissage. Le stylo "
                    "(<code>QPen</code>, par <code>setPen()</code>) trace les contours ; la "
                    "brosse (<code>setBrush()</code>) remplit l'intérieur, et "
                    "<code>Qt.BrushStyle.NoBrush</code> n'en met aucune. La mise à "
                    "l'échelle agit aussi sur l'épaisseur des traits : un stylo de largeur 1,5 "
                    "tracerait 1,5 m, soit 138 pixels à 92 pixels par mètre. "
                    "L'appel <code>pen.setCosmetic(True)</code> rend le stylo <b>cosmétique</b> : sa "
                    "largeur reste en pixels, quelle que soit la transformation."
                    "<br><br><b>3.</b> Les balles : un remplissage, sans contour, "
                    "<code>Qt.PenStyle.NoPen</code> retirant le stylo. "
                    "La méthode <code>drawEllipse(centre, rx, ry)</code> dessine une ellipse de deux rayons, "
                    "ici égaux : un disque. À 92 pixels "
                    "par mètre, une balle de 5 cm a 4,6 pixels de rayon. Dans une petite vue, "
                    "elle tomberait sous le pixel et disparaîtrait : "
                    "<code>max(state.radius, 1.0 / scale)</code> lui garde au moins un pixel de "
                    "rayon, soit <code>1.0 / scale</code> mètre. La méthode <code>tolist()</code> rend les "
                    "nombres de Python que <code>QPointF</code> reçoit, et seuls les appels de "
                    "dessin restent dans une boucle. L'anticrénelage (<code>Antialiasing</code>), "
                    "demandé par <code>setRenderHint()</code>, lisse les bords. "
                    "Les méthodes <code>self.width()</code> et <code>self.height()</code> rendent la taille de la "
                    "vue, en pixels."
                ),
                run=self._paintStateOnly,
                codeSource=(View.pixelsPerMetre, View.paintState),
                references=[
                    ("QBouncingBallsView.paintState", edustem_doc_url(View, "paintState")),
                    ("QPainter.translate", qt_doc_url("QtGui", "QPainter", "translate")),
                    ("QPainter.scale", qt_doc_url("QtGui", "QPainter", "scale")),
                    ("QPen.setCosmetic", qt_doc_url("QtGui", "QPen", "setCosmetic")),
                ],
            ),
            QStepWalkthrough.Step(
                title="Brancher la vue : snapshotReady et lastSnapshot()",
                explanation=(
                    "La vue se branche sur la livraison du moteur comme la lecture de la notion "
                    "1.2 : <code>snapshotReady</code> vers le slot <code>showSnapshot()</code>. Les "
                    "deux cents balles du moteur paraissent dans la vue, à leur état initial."
                    "<br><br><b>La règle du branchement</b> (notion 1.2). Brancher dans la "
                    "méthode qui construit le moteur ; sinon, lire <code>lastSnapshot()</code>. Le "
                    "moteur livre en effet son instantané 0 au plus tôt quand le fil de l'interface revient "
                    "à sa boucle d'événements : un slot branché plus tard l'a manqué."
                    "<br><br>Cette page est dans ce cas. Elle a construit le moteur au "
                    "récapitulatif, et le fil de l'interface est revenu à sa boucle d'événements "
                    "avant cette étape. L'instantané 0 a peut-être déjà été livré, alors que rien "
                    "n'était branché : <code>lastSnapshot()</code> le rend alors. S'il rend <code>None</code>, "
                    "l'instantané 0 n'est pas encore livré, et le signal l'apportera."
                ),
                run=self.connectView,
                references=[
                    ("QSimulationEngine.snapshotReady", edustem_doc_url(QSimulationEngine, "snapshotReady")),
                    ("QSimulationEngine.lastSnapshot", edustem_doc_url(QSimulationEngine, "lastSnapshot")),
                ],
            ),
            QStepWalkthrough.Step(
                title="L'échelle annoncée : pixelsPerMetreChanged et resizeEvent()",
                explanation=(
                    "L'échelle dépend de la taille de la vue et du côté de la boîte, qui vient de "
                    "l'instantané. La vue l'annonce chaque fois qu'elle change :"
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
                    "Seule exception à l'ordre des décorateurs : sous <code>@property</code> "
                    "(notion 1.1), <code>@override</code> vient après, pour marquer la fonction "
                    "avant que <code>@property</code> ne la transforme."
                    "<br><br>La page branche ce signal sur son slot <code>showScale(pixelsPerMetre)</code>, "
                    "qui écrit l'échelle dans la lecture. Le décorateur <code>@Slot(float)</code> déclare le "
                    "type du nombre reçu. Le signal n'annonce que les changements à venir : "
                    "<code>connectScale()</code> écrit donc aussi l'échelle actuelle, une "
                    "première fois. Le format <code>:.1f</code>, dans une f-string, écrit un nombre avec "
                    "une décimale."
                    "<br><br><i>Essai</i> : déplacez la séparation entre la vue et le panneau "
                    "d'étapes, ou redimensionnez la fenêtre. La boîte suit la vue, et la lecture "
                    "suit l'échelle."
                ),
                run=self.connectScale,
                codeSource=(View.showSnapshot, View.resizeEvent, private_member(View, "updatePixelsPerMetre"),
                            self.connectScale, self.showScale),
                references=[
                    ("QBouncingBallsView.pixelsPerMetreChanged",
                     edustem_doc_url(View, "pixelsPerMetreChanged")),
                    ("QWidget.resizeEvent", qt_doc_url("QtWidgets", "QWidget", "resizeEvent")),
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
                    "<br><br>Le tic a une période de 10 ms depuis le récapitulatif. À chaque tic, "
                    "le moteur calcule les pas dus au temps réel écoulé : une dizaine de pas de "
                    "1 ms. Les balles suivent donc la montre : une balle lâchée du haut de la "
                    "boîte, à 5 m, touche le sol en une seconde environ. Sans période, le tic "
                    "ferait un pas au plus vite, et les balles iraient aussi vite que la machine "
                    "le permet, plusieurs fois trop vite selon la machine (notion 1.2)."
                    "<br><br>La livraison garde sa période par défaut, 16 ms (notion 1.2) : "
                    "environ soixante instantanés par seconde, un par image d'un écran à 60 Hz. La "
                    "notion 2.3 règle le tic d'une vraie application."
                ),
                run=self.startBalls,
                references=[("QSimulationEngine.start", edustem_doc_url(QSimulationEngine, "start"))],
            ),
            QStepWalkthrough.Step(
                title="Vérifier : la vue sans moteur",
                explanation=(
                    "Cet essai donne à la vue un instantané, sans moteur. <b>Il ne fait partie ni "
                    "de la vue ni du contrat</b> : il montre que la vue se teste seule."
                    "<br><br>La fonction <code>show_snapshot_without_engine()</code> a été écrite pour ce "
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
                    "<code>frozen_state()</code>, est celui "
                    "de vingt balles, au temps 0. Après <code>showSnapshot()</code>, la vue garde "
                    "les vingt balles, et l'échelle vaut 92 pixels par mètre : (480 − 2 × 10) / 5."
                    "<br><br>La vue de la page, à gauche, ne change pas : elle suit toujours le "
                    "moteur. Le slot <code>showScale()</code> reste branché : un redimensionnement "
                    "remplace les lignes de l'essai par l'échelle. Revenir à cette étape les "
                    "réécrit."
                ),
                run=self.showSnapshotWithoutEngine,
                appendix="Vérification explicite, hors du moteur",
                codeSource=(show_snapshot_without_engine, self.showSnapshotWithoutEngine),
                references=[("QSimulationView.showSnapshot", edustem_doc_url(Base, "showSnapshot"))],
            ),
        ]
