"""Démo : Simulab, une `QSimulabWindow` avec les panneaux des balles et du trafic, en français.

La démo fait ce que fait le point d'entrée d'une application qui se sert de
Simulab. Elle crée l'application, installe les traductions françaises
(`install_translations`), crée la fenêtre, puis ajoute un panneau par
onglet, par `QSimulabWindow.addSimulationPanel`. Les deux panneaux sont les
panneaux minimaux, rangés à côté de leur exemple : les balles
(`QBouncingBallsPanel`) et le trafic (`QTrafficPanel`).

La fenêtre reprend la configuration de la dernière session, celle de toute
application Simulab : sa taille, la place du contrôle et la simulation
montrée. La première fois, elle prend une taille par défaut.

Depuis le dossier ``new/sf3`` : ::

    python -m edustem.pyside6.simulation.widgets.demo.demo_q_simulab_window
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication

from ...core.simulation_translation import install_translations
from ...examples.bouncing_balls.q_bouncing_balls_panel import QBouncingBallsPanel
from ...examples.traffic.q_traffic_panel import QTrafficPanel
from ..q_simulab_window import QSimulabWindow

StartLanguage = QLocale(QLocale.Language.French, QLocale.Country.Canada)


def main() -> int:
    # The application exists before the panels: each engine then stops itself when the application quits.
    app = QApplication(sys.argv)
    # Before the window: each widget reads its translated texts when it is built.
    install_translations(StartLanguage, app)
    window = QSimulabWindow()
    window.addSimulationPanel(QBouncingBallsPanel())
    window.addSimulationPanel(QTrafficPanel())
    if not window.restoreSettings():
        window.resize(1200, 800)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
