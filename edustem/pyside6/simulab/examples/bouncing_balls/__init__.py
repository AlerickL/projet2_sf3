"""Exemple : des balles qui rebondissent, l'usage minimal et complet du moteur de simulation.

L'application fait tomber des balles dans une boîte. Elle se sert des
outils principaux de la bibliothèque, et seulement d'eux : le contrat
d'une simulation, le moteur qui l'exécute dans son fil, la vue de base qui
dessine ses instantanés, et le panneau de commande qui pilote ce moteur.
Le reste est du Qt ordinaire.

.. rubric:: Les mots du moteur

Les fichiers de l'exemple emploient ces mots sans les redéfinir.

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Mot
     - Sens
   * - contrat
     - La classe abstraite `Simulation`. Une simulation en dérive et fournit
       quatre membres : ``dt``, ``reset``, ``step`` et ``frozenState``. Un
       cinquième, ``finished``, est facultatif : une simulation qui a une
       fin le redéfinit. Les balles rebondissent sans fin et ne le
       redéfinissent pas.
   * - moteur
     - Le `QSimulationEngine`. Il exécute la simulation dans un fil
       secondaire, un ``QThread`` à lui, pour que l'interface reste fluide.
   * - pas
     - Un appel de ``step`` : la simulation avance de ``dt`` secondes.
   * - tic
     - Un réveil périodique du moteur. Chaque tic calcule les pas dus au
       temps écoulé depuis le précédent, souvent plusieurs. Une
       modification de la simulation passe entre deux tics.
   * - état figé
     - Ce que rend ``frozenState`` : ici, un `BouncingBallsState`. C'est une
       copie que l'interface lit sans risque pendant que la simulation
       avance dans son fil.
   * - instantané
     - Un `Snapshot`, ce que le moteur livre à l'interface. Il emballe
       l'état figé (``snapshot.state``) avec le temps simulé, le nombre de
       pas et des mesures du moteur.
   * - *snapshot*
     - Le mot anglais ne nomme que l'instantané :
       `QSimulationView.snapshot`, le signal
       `QSimulationEngine.snapshotReady` et le slot
       `QSimulationView.showSnapshot` le portent. Dans
       l'interface, on lit donc l'état d'un instantané :
       ``view.snapshot().state.positions``, jamais
       ``view.snapshot().positions``. Dans le code de l'exemple, une
       variable nommée ``state`` tient un état figé ; une variable nommée
       ``snapshot``, un instantané.
   * - livraison
     - L'envoi d'un instantané à l'interface, par le signal
       `QSimulationEngine.snapshotReady`. Elle a sa propre cadence, distincte
       de celle du tic.
   * - paramètres
     - Les grandeurs qui définissent l'expérience, réunies dans une classe
       de données figée : ici, `BouncingBallsParameters` (nombre de balles,
       pas de temps, graine, côté de la boîte). La simulation les lit, et
       seul le moteur les change, par
       `QSimulationEngine.changeParameters`.
   * - configuration du moteur
     - La vitesse, la période du tic, la période et le flux de la
       livraison, réunis dans un `EngineConfig`. La simulation propose sa vitesse et son tic,
       par `Simulation.engineConfig` : ici, un tic de 125 Hz.
   * - état de marche
     - Le cycle de vie du moteur, `QSimulationEngine.RunState` : arrêté,
       en marche ou en erreur. Le signal
       `QSimulationEngine.runStateChanged` en annonce chaque changement.
   * - panneau
     - Le `QSimulationControlPanel`, prêt à l'emploi. Ses boutons
       démarrent, avancent d'un pas ou réinitialisent le moteur, et il
       montre l'état de marche du moteur et ses mesures.

Tout l'exemple suit la norme de Qt. Les modules Qt, ``q_*.py``, la suivent
comme toute classe de Qt : ``showSnapshot``, ``BallColor``. Le module sans
Qt, ``bouncing_balls.py``, la suit aussi : sa simulation dérive de
`Simulation`, un point d'extension de Simulab, et suit la convention de ce
cadre : ``mechanicalEnergy``, ``Radius``.

.. rubric:: Les fichiers, dans l'ordre de lecture

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Fichier
     - Rôle
   * - ``bouncing_balls.py``
     - La simulation, sans aucun code Qt : `BouncingBalls` implémente le
       contrat, `BouncingBallsState` est son état figé.
   * - ``q_bouncing_balls_view.py``
     - La vue : un widget qui dessine le dernier instantané reçu. Elle
       dérive de la vue de base, `QSimulationView`, et n'écrit que le dessin.
   * - ``q_bouncing_balls_window.py``
     - La fenêtre principale : elle crée le moteur, place la vue et le
       panneau, et ajoute les menus et la barre d'état.
   * - ``__main__.py``
     - Le point d'entrée : l'application Qt et la fenêtre.
   * - ``q_bouncing_balls_panel.py``
     - Le panneau de Simulab : la même simulation et la même vue, dans un
       onglet de Simulab. Il dérive de
       `~edustem.pyside6.simulab.widgets.q_simulation_panel.QSimulationPanel` et lit sa
       description dans ``description.md``. La fenêtre de l'exemple ne s'en
       sert pas.
   * - ``tests/``
     - Les tests : la simulation contre le contrat (`~edustem.pyside6.simulab.core.simulation_check.checkSimulation`),
       puis la vue, la fenêtre et le panneau de Simulab.

.. rubric:: Lancer l'exemple

Depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulab.examples.bouncing_balls

Les tests, depuis le même dossier : ::

    python -m unittest discover -s edustem/pyside6/simulab/examples/bouncing_balls -p "test_*.py" -t .
"""
