"""Moteur de simulation : une simulation exécutée dans un fil secondaire, pilotée depuis une interface Qt.

Une simulation fait avancer un état dans le temps, pas après pas : des
balles qui tombent, un pendule, une population. Calculée dans le fil de
l'interface, elle gèle la fenêtre jusqu'à la fin de chaque calcul. Ce
paquet l'exécute dans un fil secondaire. Ni la simulation ni l'interface
n'ont à gérer ce fil : la simulation implémente un contrat sans aucun code
Qt, et l'interface parle à un objet Qt ordinaire, qui vit dans son fil.

Trois rôles se partagent le travail. La *simulation* implémente le contrat
`~edustem.pyside6.simulation.core.simulation_contract.Simulation`. Le *moteur*,
`~edustem.pyside6.simulation.core.q_simulation_engine.QSimulationEngine`, l'exécute dans son fil.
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
   * - `~edustem.pyside6.simulation.core.simulation_contract.Simulation`
     - Le contrat qu'une simulation implémente.
   * - `~edustem.pyside6.simulation.core.simulation_contract.Snapshot`
     - Ce que le moteur livre à l'interface : l'état figé, l'horloge et
       les mesures.
   * - `~edustem.pyside6.simulation.core.simulation_contract.frozen_copy`
     - La copie en lecture seule d'un tableau numpy, pour un état figé.
   * - `~edustem.pyside6.simulation.core.simulation_check.check_simulation`
     - La vérification d'une simulation contre le contrat, dans ses tests.
   * - `~edustem.pyside6.simulation.core.q_simulation_engine.QSimulationEngine`
     - Le moteur : il exécute la simulation dans son fil et livre ses
       instantanés à l'interface.
   * - `~edustem.pyside6.simulation.core.q_simulation_engine.periodForRate`
     - La période d'une fréquence, pour régler les rythmes du moteur.
   * - `~edustem.pyside6.simulation.widgets.q_simulation_view.QSimulationView`
     - La base facultative d'une vue : elle garde le dernier instantané et
       mesure chaque dessin. La classe dérivée ne fait que dessiner l'état.
   * - `~edustem.pyside6.simulation.widgets.q_simulation_control_panel.QSimulationControlPanel`
     - Un panneau de commande prêt à l'emploi, qui pilote le moteur et
       montre ce qu'il fait.
   * - `~edustem.pyside6.simulation.widgets.q_simulab_window.QSimulabWindow`
     - Simulab, une application à onglets : une simulation par onglet, un
       seul panneau de commande, des menus, une barre d'état et des
       exportations.
   * - `~edustem.pyside6.simulation.widgets.q_simulation_panel.QSimulationPanel`
     - La base d'un onglet de Simulab : elle porte la simulation et son
       moteur, et déclare ce que la fenêtre attend d'un panneau.
   * - `~edustem.pyside6.simulation.widgets.panel_check.check_panel`
     - La vérification d'un panneau de Simulab contre sa base, dans ses
       tests.
   * - `~edustem.pyside6.simulation.widgets.panel_test_case.PanelTestCase`
     - Le cas de test d'un panneau de Simulab : l'application Qt, l'arrêt
       des panneaux, l'attente et la vérification par ``check_panel``.

La couche ``core`` n'importe rien de plus lourd que ``QtCore``, et le
contrat se teste même sans Qt. Elle porte aussi la traduction des widgets
et le choix de la langue d'une application (``simulation_translation``).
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

    from edustem.pyside6.simulation.core import (QSimulationEngine, Simulation, check_simulation,
                                                 frozen_copy, periodForRate)
    from edustem.pyside6.simulation.widgets import (PanelTestCase, QSimulabWindow, QSimulationControlPanel,
                                                    QSimulationPanel, QSimulationView, check_panel)

Le paquet ``simulation`` lui-même ne réexporte rien : importer la
couche ``core`` ne charge donc pas la couche ``widgets`` du paquet.

.. rubric:: Écrire une simulation

Une simulation dérive de `~edustem.pyside6.simulation.core.simulation_contract.Simulation`
et rend son état figé dans une classe de données figée : ::

    @dataclass(frozen=True)
    class BallsState:
        positions: np.ndarray

    class Balls(Simulation[BallsState]):
        def __init__(self, count: int = 10) -> None:
            self.__count = count
            self.__gravity = 9.81
            self.reset()

        @property
        @override
        def dt(self) -> float:
            return 0.001

        @override
        def reset(self) -> None:
            self.__positions = np.zeros((self.__count, 2))
            self.__velocities = np.zeros((self.__count, 2))

        @override
        def step(self) -> None:  # vectorised, no Qt, no I/O
            self.__velocities[:, 1] -= self.__gravity * self.dt
            self.__positions += self.__velocities * self.dt

        @override
        def frozen_state(self) -> BallsState:  # copies, never computes
            return BallsState(frozen_copy(self.__positions))

        def set_count(self, count: int) -> None:
            self.__count = count  # the next reset() applies it

        def set_gravity(self, gravity: float) -> None:
            self.__gravity = gravity

Ses tests la vérifient contre le contrat : ::

    self.assertEqual(check_simulation(Balls()), [])

.. rubric:: Écrire une vue

Une vue dérive de `~edustem.pyside6.simulation.widgets.q_simulation_view.QSimulationView`. Elle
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
panneau, puis passe chaque modification par
`~edustem.pyside6.simulation.core.q_simulation_engine.QSimulationEngine.modify` : ::

    engine = QSimulationEngine(Balls(200), window)  # the window owns the engine
    view = QBallsView()
    panel = QSimulationControlPanel(engine)
    panel.setView(view)  # the panel counts the frames of the view
    engine.snapshotReady.connect(view.showSnapshot)  # the view draws the last snapshot
    engine.setTickPeriod(periodForRate(120))
    gravitySpin.valueChanged.connect(
        lambda gravity: engine.modify(lambda balls: balls.set_gravity(gravity)))
    countSpin.valueChanged.connect(
        lambda count: engine.modify(lambda balls: balls.set_count(count), reset=True))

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
     - La simulation vit dans un autre fil. On passe par ``modify`` et par
       les instantanés.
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
   * - La période du tic est réglée.
     - Le tic part à ``0`` : un pas par tic, au plus vite, sans tenir
       compte de la vitesse. La livraison, elle, part à 16 ms, un peu moins
       que l'intervalle d'un écran à 60 Hz.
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

.. rubric:: Les exemples et les démos

L'exemple ``examples/clock_hand`` est la plus petite application
possible : une aiguille des secondes, dont l'état tient en un seul nombre,
dessinée par un caractère à côté du panneau de commande. L'exemple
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

    python -m edustem.pyside6.simulation.examples.clock_hand
    python -m edustem.pyside6.simulation.examples.bouncing_balls
    python -m edustem.pyside6.simulation.examples.traffic
    python -m edustem.pyside6.simulation.widgets.demo.demo_q_simulation_engine
    python -m edustem.pyside6.simulation.widgets.demo.demo_q_simulation_view
    python -m edustem.pyside6.simulation.widgets.demo.demo_q_simulation_control_panel
    python -m edustem.pyside6.simulation.widgets.demo.demo_q_simulab_window

Dépendances locales : hors du paquet, des modules de la bibliothèque,
``widgets/q_abstract_widget`` (base de la vue et des panneaux de Simulab),
``widgets/q_segmented_bar`` (dans le panneau de commande),
``widgets/q_text_label`` (le sommaire d'un onglet de Simulab) et, dans
``core``, les fichiers de traduction. Tests, depuis ``new/sf3`` :
``python -m unittest discover -s edustem/pyside6/simulation -p "test_*.py" -t .``.
``core/tests`` couvre les parties sans Qt (contrat, vérification, boîte,
mesure), le worker seul sous une horloge factice
(``test_q_simulation_worker``), la façade sans fil (``test_q_simulation_engine``)
et le fil réel (``test_q_simulation_engine_threaded``). ``widgets/tests``
couvre la vue de base et le panneau, sur un faux moteur puis sur un vrai,
puis Simulab : la fenêtre, les onglets, la base des panneaux,
``check_panel`` et ``PanelTestCase``, sur de faux panneaux
(``q_fake_panel.py``) et leur simulation (``panel_support.py``).
Chaque exemple a ses propres tests, dans son dossier. ``tests/support.py``
réunit les doublures et les attentes sans sommeil fixe, communes aux deux
couches, et ``tests/test_reexports.py`` vérifie les réexports des deux
couches. Les cliquets du dépôt (nommage, couches, ``@Slot``, ``@override``)
couvrent aussi le paquet.
"""
