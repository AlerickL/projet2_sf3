"""Modèle de l'exemple du projet : le pendule à un ou deux nœuds, sans aucun code Qt.

``pendulum.py`` porte la simulation, `Pendulum`, ses paramètres,
`PendulumParameters`, son état figé, `PendulumState`, et l'historique de
ses derniers pas, `PendulumHistory`.
L'interface du panneau est dans ``gui/pendulum/`` ; ce paquet ne l'importe
jamais.

Les tests, depuis ``sf3`` : ::

    python -m unittest discover -s projects/p2/model/pendulum -p "test_*.py" -t .
"""
