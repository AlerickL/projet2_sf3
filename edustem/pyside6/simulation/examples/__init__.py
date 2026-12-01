"""Les exemples du moteur de simulation : des applications complètes, une par dossier.

Un exemple montre la bibliothèque à l'œuvre dans une vraie application. Il
n'appartient à aucune couche : il se sert de toutes. Chaque dossier se
lance comme un module, et a ses propres tests.

- ``clock_hand`` : une aiguille des secondes, la plus petite application
  possible : un état d'un seul nombre, dessiné par un caractère, à côté du
  panneau de commande.
- ``bouncing_balls`` : des balles qui rebondissent, dans une fenêtre
  principale avec menus, barre d'état et panneau de commande.
- ``traffic`` : des voitures sur une route circulaire, avec un hasard
  rejoué, un historique circulaire, des réglages en marche et un diagramme
  espace-temps dessiné par une ``QImage``.

Les mêmes exemples servent ailleurs, sans copie. Le guide ``simulab``
(``learning_app/simulab``) se sert des trois. L'explainer du moteur
(``simulation/explainer``) se sert des balles. Simulab, l'application à
onglets de la couche ``widgets`` (`QSimulabWindow`), montre les balles et
le trafic par leurs panneaux minimaux, ``q_bouncing_balls_panel.py`` et
``q_traffic_panel.py``, rangés chacun à côté de son exemple. Sa démo
(``widgets/demo/demo_q_simulab_window.py``) les lance tous les deux. Un
projet y ajoute ses propres panneaux, comme le pendule à N nœuds du
projet 2.
"""
