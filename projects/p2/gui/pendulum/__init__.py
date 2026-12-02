"""Interface de l'exemple du projet : le panneau du pendule à un ou deux nœuds.

``q_pendulum_panel.py`` porte le panneau, `QPendulumPanel`, et
``q_pendulum_view.py`` sa vue, `QPendulumView`. ``description.md`` est le
texte du bouton « Détails… ». ``translations/`` porte sa traduction
française, `PendulumTranslation`, et ses fichiers. Le modèle est dans
``model/pendulum/``.

Le panneau s'ajoute à Simulab par une ligne, dans le point d'entrée : ::

    window.addSimulationPanel(QPendulumPanel())

Les tests, depuis ``sf3`` : ::

    python -m unittest discover -s projects/p2/gui/pendulum -p "test_*.py" -t .
"""
