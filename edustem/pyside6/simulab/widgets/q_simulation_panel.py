"""Panneau de simulation de Simulab : la base abstraite de chaque onglet.

`QSimulationPanel` est la classe dont dérive chaque panneau. Elle
porte le moteur de la simulation et déclare ce que l'application attend d'un
panneau. La fenêtre de Simulab ne connaît que cette base.

Dépendances locales : le moteur (`core/q_simulation_engine.py`), la
vérification (`core/simulation_check.py`), le contrat
(`core/simulation_contract.py`), la vue de base (`q_simulation_view`) et
`widgets/q_abstract_widget.py` d'edustem, qui rend effectives les méthodes
abstraites d'un widget.
"""

from __future__ import annotations

import copy
import re
import unicodedata
from abc import abstractmethod
from typing import Any, Final, final

import numpy as np
from PySide6.QtCore import Signal, Slot
from PySide6.QtGui import QIcon, QImage
from PySide6.QtWidgets import QWidget

from ...widgets.q_abstract_widget import QAbstractWidget
from ..core.q_simulation_engine import QSimulationEngine
from ..core.simulation_check import checkSimulation
from ..core.simulation_contract import Simulation, parametersFromDict, parametersToDict
from .q_simulation_view import QSimulationView


class QSimulationPanel[Sim: Simulation[Any, Any]](QAbstractWidget):
    """La base d'un panneau de Simulab : un onglet qui porte une simulation, son moteur et son interface.

    Simulab montre plusieurs simulations, une par onglet. Chaque onglet est un
    panneau, écrit pour sa simulation : la simulation, sa vue, ses réglages et
    ses graphiques. L'application, elle, fournit ce qui est commun : les menus,
    le contrôle du moteur, la barre d'état, les exportations. Pour cela, elle
    a besoin de quelques renseignements sur chaque panneau, et le moteur
    impose quelques règles. `QSimulationPanel` réunit les deux : on en dérive
    pour écrire un panneau.

    La base est mince. Elle crée le moteur et le garde. Elle n'ajoute aucun
    widget et n'impose aucune disposition : le panneau organise son interface
    comme il le veut. Seul un en-tête, ajouté par l'application au-dessus
    du panneau, montre `summary` et ouvre `description`.

    .. rubric:: Les trois sortes de méthodes

    En Python, une classe dérivée peut redéfinir toute méthode. Ce qui compte
    est donc l'intention de la base, que dit un décorateur. Chaque docstring
    de méthode commence par sa sorte : **Abstraite.**, **Redéfinissable.** ou
    **Fournie.**

    .. list-table::
       :header-rows: 1

       * - Sorte
         - Dans la base
         - Dans le panneau
         - Si on l'oublie
         - Méthodes
       * - **abstraite** : à redéfinir
         - ``@abstractmethod``, corps vide
         - obligatoire, avec ``@override``
         - Python refuse d'instancier le panneau et nomme la méthode
         - `shortTitle`, `longTitle`, `summary`, `description`, `view`,
           `updateSettings`, `exportStateTable`, `exportPlotTables`,
           `exportImages`
       * - **redéfinissable** : comportement par défaut
         - un corps qui fait le défaut
         - facultative, avec ``@override`` ; peut appeler ``super()``
         - le défaut s'applique
         - `icon`, `exportedFilePrefix`, `showParameters`, `exportView`,
           `importView`
       * - **fournie** : à ne pas redéfinir
         - ``@final``
         - jamais redéfinie, seulement appelée
         - sans objet
         - `engine`, `checkSimulation`, `shutdown`, `exportParameters`,
           `importParameters`, `exportExperiment`, `importExperiment`

    ``@final`` n'empêche rien à l'exécution. Il documente l'intention, et un
    vérificateur de types (Pylance, pyright) signale la redéfinition. Dans le
    panneau, ``@override`` marque chaque redéfinition : un nom mal écrit
    devient une erreur signalée, au lieu d'une méthode de plus que
    l'application n'appelle jamais.

    Une méthode abstraite qui rend une valeur peut rendre ``None`` quand le
    panneau n'offre pas ce service : rien à exporter, aucune vue comptée.
    Les quatre textes d'identité font exception : `shortTitle`,
    `longTitle`, `summary` et `description` rendent toujours un texte.

    .. rubric:: Construire un panneau

    Le constructeur du panneau crée sa simulation, avec ses paramètres de
    départ, et la passe à la base en premier. La base crée alors le moteur et
    le garde : `engine` le rend. Elle garde aussi une copie de la simulation
    de départ, pour `checkSimulation`. Le panneau ne règle pas le moteur :
    la simulation propose elle-même sa configuration, par
    `Simulation.engineConfig`. Le reste est libre : widgets, disposition,
    connexions, y compris aux signaux du moteur. Le schéma d'un panneau
    relie sa vue à `QSimulationEngine.snapshotReady` et lit ses mesures sur
    un minuteur, selon la rubrique « Les cadences » : ::

        class QBouncingBallsPanel(QSimulationPanel[BouncingBalls]):
            def __init__(self, parent: QWidget | None = None) -> None:
                super().__init__(BouncingBalls(), parent)
                self.__view = QBouncingBallsView()
                self.__energyLabel = QMeasureLabel("-00000.00 J")
                self.__measureTimer = QTimer(self)
                self.__measureTimer.setInterval(200)
                self.__measureTimer.timeout.connect(self.__showMeasures)
                self.engine().snapshotReady.connect(self.__view.showSnapshot)

            @Slot()
            def __showMeasures(self) -> None:
                snapshot = self.engine().lastSnapshot()
                if snapshot is not None:
                    self.__energyLabel.setText(f"{snapshot.state.mechanicalEnergy():.2f} J")

    Deux panneaux complets, rangés chacun à côté de son exemple, servent de
    modèles : celui des balles,
    `~edustem.pyside6.simulab.examples.bouncing_balls.q_bouncing_balls_panel.QBouncingBallsPanel`,
    et celui du trafic,
    `~edustem.pyside6.simulab.examples.traffic.q_traffic_panel.QTrafficPanel`.
    Ils rendent ``None`` pour ce qu'ils n'offrent pas.

    Le panneau ne garde aucune référence à la simulation qu'il passe. La
    simulation vit ensuite dans le fil du moteur, et l'interface n'y touche
    que par le moteur : ses paramètres par
    `QSimulationEngine.changeParameters`, une action ponctuelle par
    `QSimulationEngine.modify`. Le paramètre de type *Sim*, la classe de la
    simulation, sert au vérificateur de types : il connaît alors la classe
    que reçoit une modification.

    .. rubric:: Les cadences

    Le fil de l'interface fait tout le travail d'un panneau, avec la mise
    en page et le dessin de la fenêtre. Ce que le panneau fait à chaque
    instantané s'y répète des dizaines de fois par seconde. Chaque élément
    suit donc sa propre cadence :

    .. list-table::
       :header-rows: 1

       * - Élément
         - Mis à jour
         - Raison
       * - la vue
         - à chaque instantané, par `QSimulationEngine.snapshotReady`
         - elle montre le mouvement ; chaque image coûte le temps de
           `QSimulationView.paintState`
       * - les étiquettes de mesure, des `QMeasureLabel`
         - par un minuteur à 4-10 Hz (`QTimer`), qui lit
           `QSimulationEngine.lastSnapshot`
         - un texte changé coûte un redessin, et l'œil ne lit pas un nombre
           qui change plus vite
       * - les graphiques
         - par leur propre minuteur, vers 15 Hz
         - un graphique redessine toute sa courbe quand ses données changent

    Un `QLabel` ordinaire prend la taille de son texte : chaque changement
    demande une mise en page, qui remonte de parent en parent. Un
    `QMeasureLabel` a une taille fixe, réglée sur un gabarit : seul le label
    se redessine. Même ainsi, un texte changé à chaque instantané coûte un
    redessin par instantané, pour une valeur que personne n'a le temps de
    lire. Le minuteur borne ce coût. Un `QMeasureLabel` s'aligne à droite
    par défaut. Dans un formulaire (`QFormLayout`), où chaque mesure a son
    propre gabarit, l'alignement à gauche (`QLabel.setAlignment`) garde la
    colonne des valeurs droite.

    Un graphique accumule ses valeurs à chaque instantané, sans rien
    dessiner, et ne reçoit ses données que sur son minuteur. Ses traits
    ont 1 px, sans lissage ni transparence : le lissage et la transparence
    coûtent cher, et plus encore sur un trait épais. Quand le sujet le
    permet, des axes fixes et sans grille allègent encore le dessin.

    À chaque `QSimulationEngine.simulationReset`, un graphique se vide, et
    ses axes, temps et valeurs, reviennent à leur étendue de départ, même
    après un zoom à la souris. Sans cela, la plage d'une course aux grandes
    valeurs écrase la suivante.

    Un minuteur ne tourne que pendant que le panneau est visible :
    `QWidget.showEvent` le démarre, `QWidget.hideEvent` l'arrête. Dans un
    onglet caché, il ne coûte alors rien, et Simulab suspend d'ailleurs le
    moteur de l'onglet qu'on quitte. À l'arrêt du moteur, le minuteur ne
    coûte presque rien : `QMeasureLabel.setText` d'un texte inchangé ne fait
    rien. Un minuteur qui suivrait seulement la marche
    (`QSimulationEngine.runStateChanged`) ne suffirait pas : une
    réinitialisation, un pas ou une modification livrent encore un
    instantané à l'arrêt, que les étiquettes doivent montrer. ::

        @override
        def showEvent(self, event: QShowEvent) -> None:
            super().showEvent(event)
            self.__measureTimer.start()

        @override
        def hideEvent(self, event: QHideEvent) -> None:
            self.__measureTimer.stop()
            super().hideEvent(event)

    .. rubric:: Les paramètres

    Les paramètres de la simulation vivent dans le moteur : une dataclass
    figée, que rend `QSimulationEngine.parameters`. Les widgets du panneau
    les montrent et les changent, sans en garder de copie.

    Un réglage change un paramètre par
    ``engine().changeParameters(champ=valeur)``, puis émet
    `parameterChanged`, que la barre d'état annonce. Un champ marqué
    ``reset``, comme un nombre de nœuds, réinitialise la simulation : le
    moteur s'en charge. Un champ lu à chaque pas, comme la gravité,
    s'applique en direct. Une valeur que les paramètres refusent lève
    `ValueError` : le panneau remontre alors les paramètres du moteur et
    annonce la raison par `messageRequested` : ::

        @Slot(float)
        def __applyGravity(self, gravity: float) -> None:
            try:
                self.engine().changeParameters(gravity=gravity)
            except ValueError as error:
                self.showParameters(self.engine().parameters())
                self.messageRequested.emit(str(error))
            else:
                self.parameterChanged.emit(self.tr("Gravity"), f"{gravity:.2f} m/s²")

    Les paramètres changent aussi sans les widgets : par un fichier, par
    *Restore defaults*. La base relie donc
    `QSimulationEngine.parametersChanged` à `showParameters`, que le panneau
    redéfinit. Elle montre chaque paramètre dans son widget, les signaux du
    widget bloqués : une valeur montrée ne repart pas au moteur. Ce qu'un
    signal bloqué aurait fait d'autre, un grisage qui suit un autre réglage
    par exemple, se refait là. Le panneau l'appelle lui-même en dernière
    ligne de son constructeur,
    ``self.showParameters(self.engine().parameters())`` : ses widgets
    partent ainsi des valeurs de la simulation. ::

        @override
        @Slot(object)
        def showParameters(self, parameters: PendulumParameters) -> None:
            self.__gravityBox.blockSignals(True)
            self.__gravityBox.setValue(parameters.gravity)
            self.__gravityBox.blockSignals(False)

    La base ne peut pas forcer l'émission d'un signal ni le blocage des
    widgets : `checkPanel` les vérifie dans les tests du panneau, avec
    l'appel de la fin du constructeur.

    Une action ponctuelle, qui ne définit pas l'expérience, passe par
    ``engine().modify(...)`` : frapper une balle au clic, ajouter un
    élément. La fonction passée s'exécute dans le fil du moteur : elle
    capture une valeur, jamais un widget.

    .. rubric:: Réglages actifs ou grisés

    La base relie `QSimulationEngine.runStateChanged` à `updateSettings`, et
    l'application l'appelle une première fois à l'ajout du panneau. Le
    panneau y active ou grise ses widgets selon l'état de marche. Lui seul
    sait quels réglages réinitialisent sa simulation. La règle découle
    du moteur, et `checkPanel` la vérifie :

    .. list-table::
       :header-rows: 1

       * - État de marche
         - Réglages qui réinitialisent
         - Réglages en direct
         - Raison
       * - `QSimulationEngine.RunState.Stopped`, en pause comprise
         - actifs
         - actifs
         - l'utilisateur a lui-même interrompu la course : tout changement
           est sûr
       * - `QSimulationEngine.RunState.Running`
         - grisés
         - actifs
         - une réinitialisation arrête le moteur et revient à l'état
           initial : un clic effacerait la course sous les yeux de
           l'utilisateur
       * - `QSimulationEngine.RunState.Error`
         - grisés
         - grisés
         - le moteur ignore toute modification ; seule une réinitialisation
           en sort

    Un réglage réinitialise s'il change un champ marqué ``reset``. Une
    simulation finie (`QSimulationEngine.isFinished`) est à l'arrêt : ses
    réglages suivent la ligne de `QSimulationEngine.RunState.Stopped`. Un
    réglage qui réinitialise la fait d'ailleurs sortir de sa fin.

    .. rubric:: Les infobulles

    Chaque réglage, chaque mesure et chaque graphique porte une infobulle.
    `~edustem.pyside6.simulab.widgets.panel_tool_tip.panelToolTip` l'écrit,
    toujours de la même façon : le titre en gras, une phrase, les valeurs du
    widget, puis le détail s'il y en a. Le texte est riche, de largeur
    bornée : Qt ne coupe les lignes que d'une infobulle en texte riche. Pour
    une boîte numérique ou un curseur, l'aide lit les bornes, l'unité et le
    pas du widget lui-même, dans sa locale. Le panneau l'appelle donc après
    ``setRange`` et ``setSuffix`` : ::

        self.__gravityBox.setToolTip(panelToolTip(
            self.tr("Gravity"), self.tr("Acceleration of gravity, applied at once."), self.__gravityBox,
            default=PendulumParameters.gravity))

    L'infobulle rendue est figée : un widget dont la plage change en reçoit
    une neuve. `checkPanel` le vérifie (règle C10) : il refuse une
    infobulle en texte brut, et un widget de valeur dont l'infobulle ne dit
    pas ses bornes du moment.

    .. rubric:: Démarrer et arrêter depuis le panneau

    Le contrôle de l'application démarre, suspend et réinitialise le moteur.
    Le panneau peut le faire aussi, en réponse à une action qui lui est
    propre : ``engine().start()``, ``engine().pause()``,
    ``engine().reset()``. Le contrôle, les menus et la barre d'état suivent
    d'eux-mêmes, par `QSimulationEngine.runStateChanged`. Un jeu qui lance un
    projectile change le paramètre du tir, réinitialise, puis démarre. Le
    fil du moteur traite les commandes dans l'ordre d'envoi. Le ``reset()``
    sert quand la vitesse du tir n'a pas changé : un changement nul ne
    réinitialise pas, et une simulation finie ignore ``start()``. ::

        @Slot(float, float)
        def __launch(self, vx: float, vy: float) -> None:
            engine = self.engine()
            engine.changeParameters(launchVelocity=(vx, vy))
            engine.reset()
            engine.start()

    Pour s'arrêter d'elle-même, la simulation rend `Simulation.finished`
    vraie : le moteur s'arrête au pas exact de la fin. Le panneau n'appelle
    pas ``pause()`` sur un instantané qui montre la fin, car le moteur aurait
    déjà calculé d'autres pas. Il réagit à
    `QSimulationEngine.simulationFinished`, par exemple pour annoncer
    l'issue par `messageRequested`. Une simulation finie ignore ``start()``
    jusqu'à sa réinitialisation.

    .. rubric:: Exportations et importations

    Le panneau rend le contenu, l'application fait le fichier : nom, dossier,
    écriture et erreurs. Le nom d'une méthode d'exportation commence par
    ``export``, celui d'une méthode d'importation par ``import``.
    `exportStateTable` rend l'état en une table, `exportPlotTables` une table
    par graphique, `exportImages` les images du panneau.
    `exportedFilePrefix` donne le début du nom des fichiers exportés.

    Une table est un dictionnaire de tableaux numpy à une dimension, tous de
    même longueur. Chaque entrée est un champ : sa clé nomme le champ, son
    tableau en donne les valeurs. L'application écrit une table dans un
    fichier CSV, un champ par colonne et une ligne par élément, comme un
    nœud, une balle ou un pas de temps.

    .. rubric:: Le fichier de l'expérience

    Une expérience se range dans un fichier JSON : les paramètres de la
    simulation, les options d'affichage du panneau et une version. La base
    l'écrit et le lit, par `exportExperiment` et `importExperiment`. ::

        {
          "format": "simulab-experiment",
          "version": 1,
          "simulation": "Pendulum",
          "parameters": {"nodeCount": 2, "gravity": 9.81},
          "view": {"showTrace": true}
        }

    ``format`` vaut toujours `ExperimentFormat`, ``version``
    `ExperimentVersion`, ``simulation`` le nom de la classe de la simulation
    de départ. ``parameters`` est présent si la simulation a des paramètres,
    tels que les rend `exportParameters` : une clé par champ, en unités du
    modèle. ``view`` est présent si le panneau a des options d'affichage,
    telles que les rend `exportView`. La configuration du moteur n'y va
    pas : elle change l'allure de la simulation, pas son résultat.

    Une option d'affichage ne change pas le problème : une trace, des
    flèches de forces, un mode d'échelle. Elle reste au panneau, hors du
    moteur. Le panneau qui en a redéfinit `exportView` et `importView`. Son
    défaut est la valeur que lui laisse le constructeur du panneau.

    La page :ref:`simulab-experiment` donne le format complet : ses clés,
    les cas où la lecture refuse un fichier, et son schéma JSON.

    .. rubric:: Les valeurs par défaut

    La commande *Restore defaults* remet la simulation telle qu'au départ.
    Le moteur rétablit sa configuration et ses paramètres par défaut, puis
    réinitialise la simulation (`QSimulationEngine.restoreDefaults`). Les
    paramètres par défaut sont ceux de la simulation passée au
    constructeur ; la configuration par défaut, celle que propose
    `Simulation.engineConfig`. Simulab rétablit aussi les options
    d'affichage, telles que les rendait `exportView` à l'ajout du panneau.

    Reset, lui, ne rétablit rien de tout cela : il ramène la simulation à son
    état initial, avec les réglages actuels.

    .. rubric:: Vérifier un panneau

    `checkPanel` exerce un panneau comme l'application et rend la liste des
    règles enfreintes. Les tests du panneau dérivent de
    `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase`,
    qui fournit l'application Qt et arrête le moteur après chaque test. Son
    assertion appelle `checkPanel` : ::

        class BallsPanelTest(PanelTestCase):

            def testFollowsTheContract(self) -> None:
                panel = self.track(QBallsPanel())
                self.assertFollowsContract(panel, changes={"count": 5}, viewChanges={"showTrace": False})

    `checkPanelCost` signale en plus, sans faire échouer le test, ce qui
    enfreint les cadences : une étiquette changée à presque chaque
    instantané, une demande de mise en page qui sort du panneau, un
    minuteur qui tourne quand le panneau est caché. L'aide
    `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase.warnAboutCost`
    en fait des avertissements.

    `checkSimulation` vérifie la simulation de départ contre le contrat du
    moteur, sans toucher la simulation en cours.

    .. rubric:: Un exemple complet : le panneau du ressort

    Le panneau du ressort amorti, dont la simulation est l'exemple de
    `Simulation` : deux réglages, sans vue. Le constructeur crée la
    simulation sans régler le moteur ; la plage de chaque boîte est le
    domaine de son champ, que dit son infobulle. ``showParameters`` montre
    les paramètres, signaux bloqués. Chaque boîte change son champ par ``changeParameters``, puis
    émet `parameterChanged` ; une valeur refusée remet les boîtes et
    s'annonce par `messageRequested`. Les identités et les exportations,
    qui rendent un texte ou ``None``, sont omises : ::

        class QSpringPanel(QSimulationPanel[Spring]):

            def __init__(self, parent: QWidget | None = None) -> None:
                super().__init__(Spring(), parent)
                # The range of each box is the domain of its field.
                self.__stretchBox: QDoubleSpinBox = QDoubleSpinBox()
                self.__stretchBox.setRange(-SpringParameters.MaxStretch, SpringParameters.MaxStretch)
                self.__stretchBox.setSingleStep(0.05)
                self.__stretchBox.setKeyboardTracking(False)
                self.__dampingBox: QDoubleSpinBox = QDoubleSpinBox()
                self.__dampingBox.setRange(0.0, SpringParameters.MaxDamping)
                self.__dampingBox.setSingleStep(0.1)
                self.__dampingBox.setKeyboardTracking(False)
                # Written once the ranges are set: the help reads them from the boxes.
                self.__stretchBox.setToolTip(panelToolTip(
                    self.tr("Initial stretch"), self.tr("Stretch of the spring at the start."), self.__stretchBox))
                self.__dampingBox.setToolTip(panelToolTip(
                    self.tr("Damping"), self.tr("Friction of the mass, applied at once."), self.__dampingBox))
                form = QFormLayout(self)
                form.addRow(self.tr("Initial stretch:"), self.__stretchBox)
                form.addRow(self.tr("Damping:"), self.__dampingBox)
                self.__stretchBox.valueChanged.connect(self.__applyStretch)
                self.__dampingBox.valueChanged.connect(self.__applyDamping)
                # Last: the boxes show the parameters of the simulation.
                self.showParameters(self.engine().parameters())

            @override
            @Slot(QSimulationEngine.RunState)
            def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
                # initialStretch resets the simulation: only when stopped. damping applies live: unless in error.
                self.__stretchBox.setEnabled(runState is QSimulationEngine.RunState.Stopped)
                self.__dampingBox.setEnabled(runState is not QSimulationEngine.RunState.Error)

            @override
            @Slot(object)
            def showParameters(self, parameters: SpringParameters) -> None:
                # Blocked: a value shown must not go back to the engine.
                with QSignalBlocker(self.__stretchBox), QSignalBlocker(self.__dampingBox):
                    self.__stretchBox.setValue(parameters.initialStretch)
                    self.__dampingBox.setValue(parameters.damping)

            @Slot(float)
            def __applyStretch(self, stretch: float) -> None:
                # initialStretch carries the metadata reset: the engine restarts the simulation itself.
                self.__change(self.tr("Initial stretch"), f"{stretch:.2f} m", initialStretch=stretch)

            @Slot(float)
            def __applyDamping(self, damping: float) -> None:
                self.__change(self.tr("Damping"), f"{damping:.2f} 1/s", damping=damping)

            def __change(self, label: str, value: str, **changes: object) -> None:
                try:
                    self.engine().changeParameters(**changes)
                except ValueError as error:
                    # Back to the parameters the engine keeps, and the reason in the status bar.
                    self.showParameters(self.engine().parameters())
                    self.messageRequested.emit(str(error))
                else:
                    self.parameterChanged.emit(label, value)

    Son test : ::

        class SpringPanelTest(PanelTestCase):

            def testFollowsTheContract(self) -> None:
                panel = self.track(QSpringPanel())
                self.assertFollowsContract(panel, changes={"initialStretch": 0.3, "damping": 0.5})

    See Also:
        `QSimulationEngine`, `QSimulationView`, `QMeasureLabel`, `checkPanel`,
        `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase`, `checkSimulation`,
        `~edustem.pyside6.simulab.widgets.panel_tool_tip.panelToolTip`.
    """

    ExperimentFormat: Final[str] = "simulab-experiment"
    """La valeur de la clé ``format`` d'un fichier d'expérience."""

    ExperimentVersion: Final[int] = 1
    """La version du format d'un fichier d'expérience, la valeur de sa clé ``version``."""

    parameterChanged = Signal(str, str, arguments=["label", "value"])
    """Émis par le panneau après chaque changement de paramètre fait par un réglage. Obligatoire.

    La barre d'état l'annonce par un message temporaire, comme « Longueur :
    1,20 m ».

    Args:
        label: Le nom du paramètre, tel que l'utilisateur le lit.
        value: La nouvelle valeur, mise en forme, avec son unité.
    """
    messageRequested = Signal(str, arguments=["text"])
    """Émis par le panneau pour annoncer une action qui lui est propre. Facultatif.

    La barre d'état l'affiche par un message temporaire, comme « Trace effacée ».

    Args:
        text: Le message, sur une ligne.
    """

    def __init__(self, simulation: Sim, parent: QWidget | None = None) -> None:
        """Construit un panneau qui exécute *simulation* dans son propre moteur.

        La base garde une copie de *simulation* pour `checkSimulation`, et le
        nom de sa classe pour le fichier de l'expérience. Elle crée ensuite le
        moteur, arrêté, à la configuration que propose
        `Simulation.engineConfig`. Elle relie son
        `QSimulationEngine.runStateChanged` à `updateSettings` et son
        `QSimulationEngine.parametersChanged` à `showParameters`.

        Args:
            simulation: La simulation, créée par le panneau. Le moteur la
                possède : le panneau n'en garde aucune référence.
            parent: Le parent Qt du panneau.
        """
        super().__init__(parent)
        # Copied before the engine takes it: the copy is the simulation as it starts.
        self.__initialSimulation: Sim = copy.deepcopy(simulation)
        self.__simulationName: str = type(simulation).__name__
        self.__engine: QSimulationEngine[Sim] = QSimulationEngine(simulation, self)
        self.__engine.runStateChanged.connect(self.updateSettings)
        self.__engine.parametersChanged.connect(self.showParameters)

    # ====== API identité ======

    @abstractmethod
    def shortTitle(self) -> str:
        """**Abstraite.** Le titre court, de quelques mots.

        L'application l'affiche dans l'onglet, dans le menu *Affichage* et
        dans la barre d'état. Jamais vide.
        """

    @abstractmethod
    def longTitle(self) -> str:
        """**Abstraite.** Le titre complet, sur une ligne.

        L'application l'affiche dans l'infobulle de l'onglet et dans le titre
        de la fenêtre des détails. Jamais vide.
        """

    @abstractmethod
    def summary(self) -> str:
        """**Abstraite.** Le sommaire : ce que le panneau permet d'observer, en une phrase.

        L'application l'affiche dans l'en-tête du panneau, sur une seule
        ligne. Jamais vide, sans saut de ligne.
        """

    @abstractmethod
    def description(self) -> str:
        """**Abstraite.** La description complète du panneau, en Markdown.

        L'application l'affiche dans une fenêtre, par le bouton « Détails… »
        de l'en-tête et par le menu *Aide*. Jamais vide. Un texte long se lit
        souvent d'un fichier ``description.md`` placé à côté du module.
        """

    def icon(self) -> QIcon | None:
        """**Redéfinissable.** L'icône du panneau, ou ``None`` pour aucune icône.

        L'application l'affiche dans l'onglet et dans le menu *Affichage*.
        Par défaut : ``None``.
        """
        return None

    def exportedFilePrefix(self) -> str:
        """**Redéfinissable.** Le préfixe du nom des fichiers exportés.

        Un fichier exporté se nomme ``<préfixe>_<date>_<heure>_<suffixe>``.
        Par défaut : `shortTitle` en minuscules, sans accents, chaque suite
        d'autres caractères qu'une lettre ou un chiffre remplacée par un
        trait d'union. « Pendule à N nœuds » donne ``pendule-a-n-noeuds``.
        """
        return _filePrefixFromTitle(self.shortTitle())

    # ====== API moteur ======

    @final
    def engine(self) -> QSimulationEngine[Sim]:
        """**Fournie.** Le moteur du panneau, seul chemin vers la simulation.

        Le panneau s'en sert pour changer les paramètres de la simulation
        (`QSimulationEngine.changeParameters`), pour une action ponctuelle
        (`QSimulationEngine.modify`) et pour suivre ses instantanés
        (`QSimulationEngine.snapshotReady`). L'application s'en sert pour le
        contrôle, les commandes du menu et la barre d'état.
        """
        return self.__engine

    @abstractmethod
    def view(self) -> QSimulationView[Any] | None:
        """**Abstraite.** La vue de la simulation, ou ``None``.

        Le contrôle compte les images que dessine cette vue, pour afficher
        leur fréquence. ``None`` : aucune image n'est comptée, par exemple
        pour une vue qui ne dérive pas de `QSimulationView`.
        """

    @Slot(QSimulationEngine.RunState)
    @abstractmethod
    def updateSettings(self, runState: QSimulationEngine.RunState) -> None:
        """**Abstraite.** Active ou grise les réglages du panneau selon l'état de marche du moteur.

        La base l'appelle à chaque `QSimulationEngine.runStateChanged`, et
        l'application une première fois à l'ajout du panneau. La règle à
        suivre, que vérifie `checkPanel`, est dans la description de la
        classe.

        Args:
            runState: L'état de marche que vient d'atteindre le moteur.
        """

    @final
    def checkSimulation(self) -> list[str]:
        """**Fournie.** Vérifie la simulation de départ contre le contrat du moteur et rend les problèmes.

        La vérification porte sur une copie neuve de la simulation passée au
        constructeur, avec ses paramètres de départ. La simulation du moteur
        n'est ni touchée ni suspendue : `checkSimulation` la ferait avancer
        et la réinitialiserait, depuis le mauvais fil.

        Returns:
            Les problèmes trouvés par `checkSimulation`, une phrase en
            anglais chacun ; une liste vide si aucun.
        """
        return checkSimulation(copy.deepcopy(self.__initialSimulation))

    @final
    @Slot()
    def shutdown(self) -> None:
        """**Fournie.** Arrête le moteur et son fil, pour de bon.

        L'application l'appelle à la fermeture de la fenêtre. Le moteur
        n'accepte ensuite plus aucune commande.
        """
        self.__engine.shutdown()

    # ====== API exportations et importations ======

    @abstractmethod
    def exportStateTable(self, state: Any) -> dict[str, np.ndarray] | None:
        """**Abstraite.** L'état de la simulation en une table, ou ``None`` si le panneau n'exporte pas d'état.

        L'application l'appelle pour *Exporter l'état*, avec l'état figé du
        dernier instantané. Chaque champ de la table devient une colonne du
        fichier CSV, nommée par sa clé. Tous les champs ont la même
        longueur : une ligne par élément, comme un nœud, une balle ou une
        particule.

        Args:
            state: L'état figé du dernier instantané, `Snapshot.state`.

        Returns:
            La table, dont les champs sont des tableaux numpy à une dimension de
            même longueur, ou ``None`` si le panneau n'exporte pas d'état.
        """

    @abstractmethod
    def exportPlotTables(self) -> dict[str, dict[str, np.ndarray]] | None:
        """**Abstraite.** Les tables des graphiques du panneau, ou ``None`` s'il n'en a pas.

        L'application l'appelle pour *Exporter les données des graphiques* :
        un fichier CSV par graphique. La clé d'un graphique est le suffixe de
        son fichier. Si le panneau exporte aussi ses images, la même clé
        range ``energy-plot.csv`` à côté de ``energy-plot.png``. Chaque
        graphique rend sa table, comme `exportStateTable` : un nom par champ,
        des tableaux numpy à une dimension, de même longueur dans une table.
        Ce sont les données que le graphique montre, par exemple le temps et
        une énergie à chaque pas. ::

            return {"energy-plot": {"time": time, "kinetic": kinetic, "potential": potential}}

        Returns:
            Pour chaque graphique, sa table ; ``None`` si le panneau n'a
            aucun graphique.
        """

    @abstractmethod
    def exportImages(self) -> dict[str, QImage] | None:
        """**Abstraite.** Les images du panneau, ou ``None`` s'il n'en exporte pas.

        L'application l'appelle pour *Exporter les images*, un fichier PNG
        par entrée, dont la clé est le suffixe du nom. *Copier l'image* prend
        la première. Le panneau rend ses images comme il veut : par
        `QWidget.grab`, ou par un rendu à part, à plus haute résolution.

        `QWidget.grab` rend une image nulle pour un widget de taille nulle,
        par exemple un enfant d'un panneau jamais affiché, comme dans un
        test. `checkPanel` refuse cette image. Un rendu à part, à une taille
        fixée, n'a pas ce défaut.
        """

    # ====== API parameters ======

    @Slot(object)
    def showParameters(self, parameters: Any) -> None:
        """**Redéfinissable.** Montre *parameters* dans les widgets du panneau, sans les renvoyer au moteur.

        La base l'appelle à chaque `QSimulationEngine.parametersChanged` :
        après un changement par un réglage, par un fichier ou par *Restore
        defaults*. Le panneau l'appelle lui-même en dernière ligne de son
        constructeur. Elle montre chaque paramètre dans son widget, les
        signaux du widget bloqués (`QObject.blockSignals`), et refait ce que
        ces signaux auraient fait d'autre : un grisage, une étiquette, une
        borne. Par défaut : rien, pour un panneau sans réglage.

        Args:
            parameters: Les paramètres demandés au moteur,
                `QSimulationEngine.parameters` ; ``None`` sans paramètres.
        """

    @final
    def exportParameters(self) -> dict[str, object] | None:
        """**Fournie.** Les paramètres du moteur en dictionnaire, ou ``None`` si la simulation n'en a pas.

        Une clé par champ, dans l'ordre des champs, selon `parametersToDict` :
        un tuple devient une liste, un membre d'énumération son nom. Le
        dictionnaire s'écrit tel quel en JSON. Le fichier passe par
        `exportExperiment`, qui s'en sert.
        """
        parameters = self.__engine.parameters()
        return None if parameters is None else parametersToDict(parameters)

    @final
    def importParameters(self, values: dict[str, object]) -> None:
        """**Fournie.** Applique des paramètres, en tout ou en partie, tels que les rend `exportParameters`.

        Chaque valeur se convertit selon l'annotation de son champ
        (`parametersFromDict`), puis le moteur reçoit les paramètres entiers
        (`QSimulationEngine.setParameters`). Un dictionnaire partiel ne
        change que ses clés. Tout ou rien : une erreur ne change aucun
        paramètre.

        Args:
            values: Les paramètres à appliquer, aux noms des champs.

        Raises:
            ValueError: Une clé inconnue, une valeur d'un type refusé ou un
                domaine refusé ; pour une simulation sans paramètres,
                *values* non vide.
        """
        parameters = self.__engine.parameters()
        if parameters is None:
            if values:
                raise ValueError("this panel has no parameters")
            return
        self.__engine.setParameters(parametersFromDict(parameters, values))

    # ====== API display options ======

    def exportView(self) -> dict[str, object] | None:
        """**Redéfinissable.** Les options d'affichage du panneau, ou ``None`` s'il n'en a pas.

        Une option d'affichage ne change pas la simulation : une trace, des
        flèches de forces, un mode d'échelle. Le dictionnaire revient
        identique d'un aller-retour en JSON, et ses clés s'écrivent en
        camelCase. Il va dans la section ``view`` du fichier de
        l'expérience. Simulab le retient à l'ajout du panneau, pour
        *Restore defaults*. Par défaut : ``None``.
        """
        return None

    def importView(self, values: dict[str, object]) -> None:
        """**Redéfinissable.** Applique des options d'affichage, en tout ou en partie, telles que les rend `exportView`.

        Tout ou rien : elle vérifie toutes les valeurs, puis les applique.
        Elle ne touche jamais le moteur. La base ne l'appelle jamais si
        `exportView` rend ``None``. Par défaut : rien.

        Args:
            values: Les options à appliquer, aux clés de `exportView`.

        Raises:
            ValueError: Une clé inconnue ou une valeur invalide ; aucune
                option n'a alors changé.
        """

    # ====== API experiment ======

    @final
    def exportExperiment(self) -> dict[str, object]:
        """**Fournie.** Le contenu du fichier de l'expérience, prêt pour `json.dumps`.

        Les clés, dans cet ordre : ``format``, ``version``, ``simulation``,
        puis ``parameters`` si `exportParameters` ne rend pas ``None``, et
        ``view`` si `exportView` ne rend pas ``None``.
        """
        document: dict[str, object] = {"format": self.ExperimentFormat, "version": self.ExperimentVersion,
                                       "simulation": self.__simulationName}
        parameters = self.exportParameters()
        if parameters is not None:
            document["parameters"] = parameters
        view = self.exportView()
        if view is not None:
            document["view"] = view
        return document

    @final
    def importExperiment(self, document: object) -> None:
        """**Fournie.** Applique un fichier d'expérience, tel que le rend `exportExperiment`.

        Tout est vérifié avant le moindre changement. Puis les options
        d'affichage s'appliquent (`importView`), puis les paramètres
        (`QSimulationEngine.setParameters`). Une section absente ne change
        rien ; une section partielle ne change que ses clés. Un fichier
        d'une autre simulation, ou d'un autre format, est refusé.

        Args:
            document: Le contenu du fichier, lu par `json.loads`.

        Raises:
            ValueError: *document* n'est pas un objet JSON ; son ``format``,
                sa ``version`` ou sa ``simulation`` ne conviennent pas ; une
                clé est inconnue ; une section manque au panneau ; ou une
                valeur est refusée. Le message dit laquelle. Rien n'a alors
                changé.
        """
        if not isinstance(document, dict):
            raise ValueError("not a Simulab experiment: expected a JSON object")
        if document.get("format") != self.ExperimentFormat:
            raise ValueError(f'not a Simulab experiment: the key "format" must be "{self.ExperimentFormat}"')
        version = document.get("version")
        if type(version) is not int or version != self.ExperimentVersion:
            raise ValueError(f"experiment version {version!r} is not supported: expected {self.ExperimentVersion}")
        simulation = document.get("simulation")
        if simulation != self.__simulationName:
            raise ValueError(f"this file holds an experiment of {simulation}, not of {self.__simulationName}")
        for key in document:
            if key not in _ExperimentKeys:
                raise ValueError(f"unknown key {key!r} in the experiment")
        offered = {"parameters": self.exportParameters() is not None, "view": self.exportView() is not None}
        for section, present in offered.items():
            if section not in document:
                continue
            if not present:
                raise ValueError(f"this panel has no {section}")
            if not isinstance(document[section], dict):
                raise ValueError(f"{section} must be a JSON object")
        parameters: Any = None
        if "parameters" in document:
            try:
                parameters = parametersFromDict(self.__engine.parameters(), document["parameters"])
            except ValueError as error:
                raise ValueError(f"parameters: {error}") from error
        if "view" in document:
            try:
                self.importView(document["view"])
            except ValueError as error:
                raise ValueError(f"view: {error}") from error
        if parameters is not None:
            self.__engine.setParameters(parameters)


_ExperimentKeys: Final[tuple[str, ...]] = ("format", "version", "simulation", "parameters", "view")
"""Les clés d'un fichier d'expérience, dans leur ordre."""


def _filePrefixFromTitle(title: str) -> str:
    """Le titre en minuscules, sans accents, chaque suite d'autres caractères remplacée par un trait d'union."""
    # NFKD splits an accented letter into the letter and its accent; the ligatures need their own spelling.
    text = unicodedata.normalize("NFKD", title.casefold())
    text = "".join(character for character in text if not unicodedata.combining(character))
    text = text.replace("œ", "oe").replace("æ", "ae")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")
