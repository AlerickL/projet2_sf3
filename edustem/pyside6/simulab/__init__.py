"""Moteur de simulation : une simulation exécutée dans un fil secondaire, pilotée depuis une interface Qt.

Une simulation fait avancer un état dans le temps, pas après pas : des
balles qui tombent, un pendule, une population. Calculée dans le fil de
l'interface, elle gèle la fenêtre jusqu'à la fin de chaque calcul. Ce
paquet l'exécute dans un fil secondaire. Ni la simulation ni l'interface
n'ont à gérer ce fil : la simulation implémente un contrat sans aucun code
Qt, et l'interface parle à un objet Qt ordinaire, qui vit dans son fil.

Trois rôles se partagent le travail. La *simulation* implémente le contrat
`~edustem.pyside6.simulab.core.simulation_contract.Simulation`. Le *moteur*,
`~edustem.pyside6.simulab.core.q_simulation_engine.QSimulationEngine`, l'exécute dans son fil.
Il en publie l'état : son fil en prend l'état figé, une copie immuable, et
l'emballe avec l'horloge dans un instantané. Puis il le livre : il émet cet
instantané dans le fil de l'interface. L'*interface*,
enfin, lit ces instantanés pour dessiner, et pilote le moteur par ses
commandes.

.. rubric:: Le contenu du paquet

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Élément
     - Rôle
   * - `~edustem.pyside6.simulab.core.simulation_contract.Simulation`
     - Le contrat qu'une simulation implémente : quatre membres
       abstraits, ses paramètres, une propriété facultative qui en signale
       la fin et la configuration qu'elle propose au moteur.
   * - `~edustem.pyside6.simulab.core.simulation_contract.Snapshot`
     - Ce que le moteur livre à l'interface : l'état figé, l'horloge, les
       mesures, la fin et les paramètres en vigueur.
   * - `~edustem.pyside6.simulab.core.simulation_contract.EngineConfig`
     - La configuration du moteur : sa vitesse, la période de son tic et
       sa livraison, dont le flux est un membre de
       `~edustem.pyside6.simulab.core.simulation_contract.DeliveryPolicy`.
   * - `~edustem.pyside6.simulab.core.simulation_contract.frozenCopy`
     - La copie en lecture seule d'un tableau numpy, pour un état figé.
   * - `~edustem.pyside6.simulab.core.simulation_contract.periodForRate`
     - La période d'une fréquence, pour régler le tic ou la livraison du
       moteur.
   * - `~edustem.pyside6.simulab.core.simulation_contract.parametersToDict`,
       `~edustem.pyside6.simulab.core.simulation_contract.parametersFromDict`
     - Les paramètres d'une simulation en dictionnaire, prêt pour un
       fichier JSON, et dans l'autre sens.
   * - `~edustem.pyside6.simulab.core.simulation_contract.needsReset`
     - Vrai si un changement de paramètres recrée l'état.
   * - `~edustem.pyside6.simulab.core.simulation_check.checkSimulation`
     - La vérification d'une simulation contre le contrat, dans ses tests.
   * - `~edustem.pyside6.simulab.core.q_simulation_engine.QSimulationEngine`
     - Le moteur : il exécute la simulation dans son fil, garde sa
       configuration et ses paramètres, et livre ses instantanés à
       l'interface.
   * - `~edustem.pyside6.simulab.core.q_thread_load_meter.QThreadLoadMeter`
     - La charge du fil de l'interface : son temps de processeur et sa
       réactivité.
   * - `~edustem.pyside6.simulab.widgets.q_simulation_view.QSimulationView`
     - La base facultative d'une vue : elle garde le dernier instantané et
       mesure chaque dessin. La classe dérivée ne fait que dessiner l'état.
   * - `~edustem.pyside6.simulab.widgets.q_simulation_control_panel.QSimulationControlPanel`
     - Un panneau de commande prêt à l'emploi, qui pilote le moteur et
       montre ce qu'il fait.
   * - `~edustem.pyside6.simulab.widgets.q_simulab_window.QSimulabWindow`
     - Simulab, une application à onglets : une simulation par onglet, un
       seul panneau de commande, des menus, une barre d'état et des
       exportations.
   * - `~edustem.pyside6.simulab.widgets.q_simulation_panel.QSimulationPanel`
     - La base d'un onglet de Simulab : elle porte la simulation et son
       moteur, et déclare ce que la fenêtre attend d'un panneau.
   * - `~edustem.pyside6.simulab.widgets.panel_check.checkPanel`
     - La vérification d'un panneau de Simulab contre sa base, dans ses
       tests.
   * - `~edustem.pyside6.simulab.widgets.panel_check.checkPanelCost`
     - Le relevé du coût d'un panneau, dans ses tests.
   * - `~edustem.pyside6.simulab.widgets.panel_tool_tip.panelToolTip`
     - L'infobulle d'un contrôle de panneau, avec son domaine.
   * - `~edustem.pyside6.simulab.widgets.panel_test_case.PanelTestCase`
     - Le cas de test d'un panneau de Simulab : l'application Qt, l'arrêt
       des panneaux, l'attente et la vérification par ``checkPanel``.

La couche ``core`` n'importe rien de plus lourd que ``QtCore``, et le
contrat se teste même sans Qt. Elle porte aussi la traduction des widgets
et le choix de la langue d'une application (``simulab_translation``).
La couche ``widgets`` porte la vue de base, le panneau de commande,
Simulab et les démos. Le dossier ``examples`` réunit des applications
complètes, qui se servent de toutes les couches sans appartenir à aucune.
Pour écrire une simulation, on lit le contrat, puis la vérification, puis
les sections qui suivent. Le reste est l'outillage du moteur : la boîte à
une case qui relie les deux fils (``SnapshotMailbox``) et la mesure des
cadences (``WindowMeter``). Il se lit par curiosité, jamais par nécessité.

.. rubric:: Les imports

Chaque couche réexporte ce qu'une application importe. Deux lignes
suffisent : ::

    from edustem.pyside6.simulab.core import (EngineConfig, QSimulationEngine, Simulation, checkSimulation,
                                                 frozenCopy, needsReset, periodForRate)
    from edustem.pyside6.simulab.widgets import (PanelTestCase, QSimulabWindow, QSimulationControlPanel,
                                                    QSimulationPanel, QSimulationView, checkPanel)

Le paquet ``simulab`` lui-même ne réexporte rien : importer la
couche ``core`` ne charge donc pas la couche ``widgets`` du paquet.

.. rubric:: Écrire une simulation

Une simulation dérive de `~edustem.pyside6.simulab.core.simulation_contract.Simulation`
et rend son état figé dans une classe de données figée. Ses paramètres,
ce qui définit l'expérience, se déclarent dans une autre classe de données
figée, dont chaque champ a un défaut. Un champ marqué ``reset`` recrée
l'état quand il change ; les autres s'appliquent en direct, au pas
suivant. La simulation reçoit ses paramètres à la construction et les
relit par ``parameters()``, sans en garder de copie : ::

    @dataclass(frozen=True)
    class BallsParameters:
        count: int = field(default=10, metadata={"reset": True})
        gravity: float = 9.81

        def __post_init__(self) -> None:  # checks the domain of each field, converts nothing
            if self.count < 0:
                raise ValueError(f"count must not be negative, got {self.count}")
            if not (self.gravity >= 0.0 and math.isfinite(self.gravity)):  # NaN fails the comparison
                raise ValueError(f"gravity must be finite and not negative, got {self.gravity!r}")

    @dataclass(frozen=True)
    class BallsState:
        positions: np.ndarray

    class Balls(Simulation[BallsState, BallsParameters]):
        def __init__(self, parameters: BallsParameters = BallsParameters()) -> None:
            super().__init__(parameters)  # first: parameters() reads what it keeps
            self.reset()

        @property
        @override
        def dt(self) -> float:
            return 0.001

        @override
        def engineConfig(self) -> EngineConfig:
            return EngineConfig(tickPeriod=periodForRate(60.0))  # follows the clock

        @override
        def reset(self) -> None:
            count = self.parameters().count
            self.__positions = np.zeros((count, 2))
            self.__velocities = np.zeros((count, 2))

        @override
        def step(self) -> None:  # vectorised, no Qt, no I/O
            self.__velocities[:, 1] -= self.parameters().gravity * self.dt
            self.__positions += self.__velocities * self.dt

        @override
        def frozenState(self) -> BallsState:  # copies, never computes
            return BallsState(frozenCopy(self.__positions))

Ses tests la vérifient contre le contrat, avec un changement de ses
paramètres : ::

    self.assertEqual(checkSimulation(Balls(), changes={"count": 5, "gravity": 1.62}), [])

`~edustem.pyside6.simulab.core.simulation_contract.Simulation.engineConfig`
propose au moteur sa vitesse et la période de son tic : ici un tic de
60 Hz, pour suivre l'horloge. Sans elle, le moteur fait un pas par tic,
au plus vite. Une simulation sans paramètres ne déclare que *S*,
``Simulation[ClockHandState]``, et n'appelle pas forcément
``super().__init__()``. Une simulation qui a une fin, comme un projectile
qui touche le sol, redéfinit en plus la propriété facultative
`~edustem.pyside6.simulab.core.simulation_contract.Simulation.finished`,
fausse par défaut : ``step`` la rend vraie au pas de la fin, ``reset`` la
rend de nouveau fausse. La page du contrat donne toutes les règles des
paramètres, avec un exemple complet.

.. rubric:: Écrire une vue

Une vue dérive de `~edustem.pyside6.simulab.widgets.q_simulation_view.QSimulationView`. Elle
passe le type de son état au constructeur de la base, et ne fait que
dessiner cet état : ::

    class QBallsView(QSimulationView[BallsState]):
        def __init__(self, parent: QWidget | None = None) -> None:
            super().__init__(BallsState, parent)

        @override
        def paintState(self, painter: QPainter, state: BallsState) -> None:
            painter.translate(self.width() / 2.0, self.height() / 2.0)
            for x, y in state.positions.tolist():
                painter.drawEllipse(QPointF(100.0 * x, -100.0 * y), 3.0, 3.0)

La base garde le dernier instantané, demande les dessins et mesure leur
durée. Une vue d'une autre nature, une ``QGraphicsView`` par exemple, se
branche à la main, comme le décrit la vue de base.

.. rubric:: Brancher le moteur

L'application crée le moteur, relie la vue à ses instantanés et au
panneau, puis change chaque paramètre par
`~edustem.pyside6.simulab.core.q_simulation_engine.QSimulationEngine.changeParameters` : ::

    engine = QSimulationEngine(Balls(BallsParameters(count=200)), window)  # the window owns the engine
    view = QBallsView()
    panel = QSimulationControlPanel(engine)
    panel.setView(view)  # the panel counts the frames of the view
    engine.snapshotReady.connect(view.showSnapshot)  # the view draws the last snapshot
    gravitySpin.valueChanged.connect(lambda gravity: engine.changeParameters(gravity=gravity))
    countSpin.valueChanged.connect(lambda count: engine.changeParameters(count=count))

Le moteur garde les paramètres et sa configuration. Il part de ceux de
la simulation reçue, et de la configuration qu'elle propose : ce sont ses
défauts. ``changeParameters`` change quelques champs : un nom de champ
inconnu, une valeur d'un type refusé ou hors de son domaine lève
`ValueError`, sans rien changer. ``setParameters`` reçoit des paramètres
entiers, déjà construits, donc validés : il lève `TypeError` s'ils ne
sont pas de la classe des paramètres de la simulation, ou si un champ n'a
pas exactement le type de son annotation. Le moteur réinitialise la simulation lui-même quand un champ
marqué ``reset`` change, et annonce tout changement par
``parametersChanged``, auquel un widget qui montre un paramètre se relie.
La configuration se change par ``setConfig``, ou champ par champ, par
``setSpeed`` et ``setTickPeriod`` par exemple ; ``configChanged`` l'annonce.
``restoreDefaults`` rétablit les deux défauts, puis réinitialise. Une
action ponctuelle, qui ne définit pas l'expérience, comme frapper une balle
au clic, passe par
`~edustem.pyside6.simulab.core.q_simulation_engine.QSimulationEngine.modify` :
la fonction passée s'exécute dans le fil du moteur.

Le moteur ne livre jamais d'instantané pendant l'appel d'une de ses
méthodes. L'ordre entre ``connect`` et les réglages ne compte donc pas,
s'ils sont faits dans le même bloc de code : la vue reçoit l'état
initial. Quelques règles tiennent l'ensemble :

.. list-table::
   :header-rows: 1
   :widths: 45 55

   * - Règle
     - Raison
   * - L'interface n'appelle jamais la simulation.
     - La simulation vit dans un autre fil. On passe par le moteur, pour
       ses paramètres ou une modification, et par les instantanés.
   * - La simulation ne garde aucune copie d'un paramètre ; ni ``reset``,
       ni ``step`` ne changent ses paramètres.
     - Seul le moteur les change, entre deux tics. Une copie deviendrait
       fausse au changement suivant ; ``checkSimulation`` le vérifie.
   * - Une vue qui dessine selon un paramètre le lit dans l'instantané,
       ``snapshot.parameters``.
     - Ce sont les paramètres du pas qu'elle dessine. Ceux du moteur
       portent peut-être déjà un changement pas encore appliqué.
   * - Une modification ne capture que des variables locales, jamais un
       widget ni le moteur. Elle n'appelle aucune méthode du moteur.
     - La fonction s'exécute dans le fil du moteur.
   * - Une modification qui recrée l'état demande ``reset=True``.
     - Le moteur réinitialise alors la simulation et son horloge juste
       après la modification, sans aucun pas entre les deux. Sinon,
       l'horloge du moteur (le temps et le nombre de pas) ne correspond
       plus à l'état.
   * - ``step`` rend toujours la main.
     - Le moteur ne peut pas interrompre un pas. Un pas sans fin bloque la
       fermeture.
   * - Une simulation qui a une fin le dit par ``finished``, sans attendre
       que l'interface la mette en pause.
     - Le moteur lit ``finished`` après chaque pas et s'arrête au pas exact
       de la fin. Une pause demandée par l'interface, à la vue d'un
       instantané qui montre la fin, arriverait après d'autres pas.
   * - Une simulation qui doit suivre l'horloge propose la période de son
       tic, par ``engineConfig``.
     - Sans elle, le tic part à ``0`` : un pas par tic, au plus vite, sans
       tenir compte de la vitesse. La livraison, elle, part à 16 ms, un peu
       moins que l'intervalle d'un écran à 60 Hz.
   * - Une image se dessine en moins d'une période de l'écran.
     - Le dessin occupe le fil de l'interface, et il dispute le verrou
       global de Python au calcul.

Le moteur s'arrête de lui-même à la fin de l'application, à une
condition : l'application existe déjà quand le moteur est construit.
L'arrêter dans le ``closeEvent`` de la fenêtre, par ``shutdown``, rend
l'arrêt explicite, sans dépendre de cette condition. L'arrêt est
définitif. Le moteur l'annonce une seule fois, par ``shutDownChanged``,
même s'il était déjà arrêté : ``runStateChanged`` ne signale que la fin de la
marche.

La fin d'une simulation arrête aussi la marche, sans arrêter le moteur.
Il passe à l'arrêt, publie l'état final et l'annonce par
``simulationFinished``, juste après le ``snapshotReady`` de cet état.
``start``, ``togglePause``, ``stepOnce`` et ``tickOnce`` sont ensuite
ignorées. Une
réinitialisation en sort : par ``reset``, par ``restoreDefaults``, par le
changement d'un paramètre marqué ``reset`` ou par ``modify`` avec
``reset=True``. ``simulationReset`` l'annonce.

.. rubric:: Les exemples et les démos

L'exemple ``examples/clock_hand`` est la plus petite application
possible : quatre aiguilles des secondes, dont l'état tient en un tableau
de quatre angles, dessinées par des flèches à côté du panneau de commande. L'exemple
``examples/bouncing_balls`` est une application complète et
minimale : des balles qui rebondissent dans une fenêtre principale, avec
des menus, une barre d'état et le panneau de commande à côté de la vue.
C'est le point de départ d'une application qui se sert du paquet.
L'exemple ``examples/traffic`` le prolonge : des voitures sur une route
circulaire, avec un hasard rejoué, un historique circulaire copié dans
chaque instantané, des réglages validés qui changent en marche et un
diagramme dessiné par une ``QImage`` construite depuis numpy.

Les balles et le trafic ont aussi leur panneau de Simulab, à côté de leur
fenêtre : ``q_bouncing_balls_panel.py`` et ``q_traffic_panel.py``. Ce sont
les panneaux minimaux, qui rendent ``None`` pour ce qu'ils n'offrent pas.

Quatre démos complètent les exemples. La première fait le branchement
minimal du moteur, sans fenêtre principale ni panneau, avec la simulation
et la vue des balles. La deuxième dérive une vue minimale de la vue de
base, pour l'aiguille de l'horloge. La troisième reprend les balles avec
le panneau, tous ses réglages, et des réglages qui éprouvent le moteur.
La quatrième lance Simulab, en français, avec les panneaux des balles et
du trafic.
Tous se lancent depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulab.examples.clock_hand
    python -m edustem.pyside6.simulab.examples.bouncing_balls
    python -m edustem.pyside6.simulab.examples.traffic
    python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulation_engine
    python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulation_view
    python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulation_control_panel
    python -m edustem.pyside6.simulab.widgets.demo.demo_q_simulab_window

Dépendances locales : hors du paquet, des modules de la bibliothèque,
``widgets/q_abstract_widget`` (base de la vue et des panneaux de Simulab),
``widgets/q_segmented_bar`` (dans le panneau de commande),
``widgets/q_measure_label`` (les mesures du panneau de commande et de la
barre d'état de Simulab), ``widgets/q_real_slider`` et
``widgets/q_slider_spin_box`` (les bornes lues par ``panelToolTip``),
``widgets/q_text_label`` (le sommaire d'un onglet de Simulab) et, dans
``core``, les fichiers de traduction. Tests, depuis ``new/sf3`` :
``python -m unittest discover -s edustem/pyside6/simulab -p "test_*.py" -t .``.
``core/tests`` couvre les parties sans Qt (contrat, vérification, boîte,
mesure), le worker seul sous une horloge factice
(``test_q_simulation_worker``), la façade sans fil (``test_q_simulation_engine``)
et le fil réel (``test_q_simulation_engine_threaded``). ``widgets/tests``
couvre la vue de base et le panneau, sur un faux moteur puis sur un vrai,
puis Simulab : la fenêtre, les onglets, la base des panneaux,
``checkPanel`` et ``PanelTestCase``, sur de faux panneaux
(``q_fake_panel.py``) et leur simulation (``panel_support.py``).
Chaque exemple a ses propres tests, dans son dossier. ``tests/support.py``
réunit les doublures et les attentes sans sommeil fixe, communes aux deux
couches, et ``tests/test_reexports.py`` vérifie les réexports des deux
couches. Les cliquets du dépôt (nommage, couches, ``@Slot``, ``@override``)
couvrent aussi le paquet.
"""
