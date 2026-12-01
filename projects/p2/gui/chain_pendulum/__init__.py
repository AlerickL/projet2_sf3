"""Interface de la démo de Simulab : le panneau du pendule à N nœuds.

``q_chain_pendulum_panel.py`` porte le panneau, `QChainPendulumPanel`, et
``q_chain_pendulum_view.py`` sa vue, `QChainPendulumView`.
``description.md`` est le texte du bouton « Détails… ». Le modèle est dans
``model/chain_pendulum/``.

Le panneau s'ajoute à Simulab par une ligne, dans le point d'entrée : ::

    window.addSimulationPanel(QChainPendulumPanel())

Les tests, depuis ``new/sf3`` : ::

    python -m unittest discover -s projects/p2/gui/chain_pendulum -p "test_*.py" -t .
"""
