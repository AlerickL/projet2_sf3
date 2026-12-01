"""Point d'entrée de Simulab : crée l'application Qt, la fenêtre, puis ajoute chaque panneau de simulation.

Lancement, depuis le dossier ``sf3`` : ::

    python p2_main.py

ou ::

    python -m projects.p2

Simulab vient d'edustem : sa fenêtre, `QSimulabWindow`, la base des panneaux,
`QSimulationPanel`, et ses deux panneaux minimaux, rangés à côté de leur
exemple (``edustem.pyside6.simulation.examples``) : les balles et le trafic.
Le projet fournit un exemple complet, le pendule à N nœuds, rangé dans
``model/chain_pendulum/`` et ``gui/chain_pendulum/``. L'équipe ajoute son
propre panneau, rangé dans ``gui/<nom>/``.

Ce fichier est la seule liste des panneaux. L'équipe y ajoute une ligne,
``window.addSimulationPanel(...)``, pour son panneau, et l'importation de sa
classe. L'ordre des lignes est l'ordre des onglets.

Il fixe aussi la langue de l'interface. `LANGUAGES` associe un code à
chaque langue offerte : ``"fr"``, le français, et ``"en"``, l'anglais, qui
garde les textes du code. `START_LANGUAGE` choisit la langue du démarrage :
``"fr"`` par défaut.
`install_translations` d'edustem charge les traductions de Qt, d'edustem et
de Simulab. Un panneau qui écrit ses textes en anglais, par ``tr()``, range
sa traduction dans son dossier et la passe aussi à `install_translations` :
`CHAIN_PENDULUM_TRANSLATION` pour le pendule.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QApplication

from edustem.pyside6.simulation.core.simulation_translation import install_translations
from edustem.pyside6.simulation.examples.bouncing_balls.q_bouncing_balls_panel import QBouncingBallsPanel
from edustem.pyside6.simulation.examples.traffic.q_traffic_panel import QTrafficPanel
from edustem.pyside6.simulation.widgets import QSimulabWindow

from .gui.chain_pendulum.chain_pendulum_translation import CHAIN_PENDULUM_TRANSLATION
from .gui.chain_pendulum.q_chain_pendulum_panel import QChainPendulumPanel
# from .gui.my_simulation.q_my_simulation_panel import QMySimulationPanel

LANGUAGES: dict[str, QLocale] = {
    "fr": QLocale(QLocale.Language.French, QLocale.Country.Canada),
    "en": QLocale(QLocale.Language.English, QLocale.Country.Canada),
}
"""Les langues de l'interface, par code : textes traduits et écriture des nombres."""

START_LANGUAGE = "fr"
"""Le code, dans `LANGUAGES`, de la langue de l'interface au démarrage."""


def main() -> int:
    """Lance Simulab et rend son code de sortie."""
    # The application exists before the panels: each engine then stops itself when the application quits.
    app = QApplication(sys.argv)
    # Before the window: each widget reads its translated texts when it is built.
    # Each panel translated by tr() adds its translation file, after the pendulum's.
    install_translations(LANGUAGES[START_LANGUAGE], app, CHAIN_PENDULUM_TRANSLATION)
    window = QSimulabWindow()

    # One line per simulation panel, in the order of the tabs.
    window.addSimulationPanel(QBouncingBallsPanel())
    window.addSimulationPanel(QTrafficPanel())
    window.addSimulationPanel(QChainPendulumPanel())
    # window.addSimulationPanel(QMySimulationPanel())

    # The configuration of the last session: the window, the control and the simulation shown.
    # The first time, there is none: the window takes a default size.
    if not window.restoreSettings():
        window.resize(1200, 800)
    window.show()
    # The event loop runs until the window closes; its result is the exit code of the process.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
