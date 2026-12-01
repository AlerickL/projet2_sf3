"""Exemple : le trafic sur une route circulaire, au-delà de l'usage minimal du moteur de simulation.

L'application fait rouler des voitures sur un anneau, où des bouchons
naissent sans cause. Elle reprend le patron de l'exemple des balles et y
ajoute ce qu'une application réelle demande : un hasard qui se rejoue après
chaque réinitialisation, un historique circulaire copié dans chaque
instantané, des réglages validés qui changent en marche, et un diagramme
dessiné d'un coup par une `QImage` construite depuis numpy.

.. rubric:: Les fichiers, dans l'ordre de lecture

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Fichier
     - Rôle
   * - ``traffic.py``
     - La simulation, sans aucun code Qt : `Traffic` implémente le
       contrat, `TrafficState` est son instantané figé.
   * - ``q_traffic_view.py``
     - La vue : un widget qui dessine la route et son diagramme
       espace-temps, d'après le dernier instantané reçu. Elle dérive de la
       vue de base, `QSimulationView`, comme celle des balles.
   * - ``q_traffic_window.py``
     - La fenêtre principale : elle crée le moteur, place la vue et le
       panneau, et ajoute les réglages, les menus et la barre d'état.
   * - ``__main__.py``
     - Le point d'entrée : l'application Qt et la fenêtre.
   * - ``q_traffic_panel.py``
     - Le panneau de Simulab : la même simulation et la même vue, dans un
       onglet de Simulab. Il dérive de
       `~edustem.pyside6.simulation.widgets.q_simulation_panel.QSimulationPanel` et lit sa
       description dans ``description.md``. La fenêtre de l'exemple ne s'en
       sert pas.
   * - ``tests/``
     - Les tests : la simulation contre le contrat (`~edustem.pyside6.simulation.core.simulation_check.check_simulation`)
       et ses invariants, puis la vue, la fenêtre et le panneau de Simulab.

.. rubric:: Lancer l'exemple

Depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulation.examples.traffic

Les tests, depuis le même dossier : ::

    python -m unittest discover -s edustem/pyside6/simulation/examples/traffic -p "test_*.py" -t .
"""
