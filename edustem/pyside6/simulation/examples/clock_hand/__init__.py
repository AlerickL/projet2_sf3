"""Exemple : des aiguilles des secondes, la plus petite application du moteur de simulation.

L'application fait tourner quatre aiguilles, dessinées par des flèches. Son
état tient en un tableau de quatre angles : tout le reste est l'outillage
de la bibliothèque. Elle se sert du contrat d'une simulation, du moteur qui
l'exécute dans son fil et du panneau de commande qui pilote ce moteur. Le
reste est du Qt ordinaire : un slot de la fenêtre écrit chaque instantané
dans un label, sans vue de base.

.. rubric:: Les fichiers, dans l'ordre de lecture

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Fichier
     - Rôle
   * - ``clock_hand.py``
     - Les simulations, sans aucun code Qt : `ClockHand`, une aiguille,
       et `MultiClockHand`, plusieurs aiguilles, implémentent le contrat ;
       `ClockHandState` et `MultiClockHandState` sont leurs instantanés
       figés.
   * - ``q_clock_hand_window.py``
     - La fenêtre : elle crée le moteur, place les aiguilles et le panneau,
       et affiche chaque instantané.
   * - ``__main__.py``
     - Le point d'entrée : l'application Qt et la fenêtre.
   * - ``tests/``
     - Les tests : la simulation contre le contrat (`~edustem.pyside6.simulation.core.simulation_check.check_simulation`),
       puis la fenêtre.

.. rubric:: Lancer l'exemple

Depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulation.examples.clock_hand

Les tests, depuis le même dossier : ::

    python -m unittest discover -s edustem/pyside6/simulation/examples/clock_hand -p "test_*.py" -t .
"""
