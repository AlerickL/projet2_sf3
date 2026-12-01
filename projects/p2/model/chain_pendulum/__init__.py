"""Modèle de la démo de Simulab : le pendule à N nœuds, sans aucun code Qt.

``chain_pendulum.py`` porte la simulation, `ChainPendulum`, son état figé,
`ChainPendulumState`, et l'historique de ses derniers pas,
`ChainPendulumHistory`. L'interface du panneau est dans
``gui/chain_pendulum/`` ; ce paquet ne l'importe jamais.

Les tests, depuis ``new/sf3`` : ::

    python -m unittest discover -s projects/p2/model/chain_pendulum -p "test_*.py" -t .
"""
