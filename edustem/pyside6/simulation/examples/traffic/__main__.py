"""Point d'entrée de l'exemple : crée l'application Qt et montre la fenêtre du trafic.

Lancement, depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulation.examples.traffic
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .q_traffic_window import QTrafficWindow


def main() -> int:
    """Lance l'application et rend son code de sortie."""
    # The application exists before the engine:
    # the engine then stops itself when the application quits.
    app = QApplication(sys.argv)
    window = QTrafficWindow()
    window.resize(1100, 600)
    window.show()
    # The event loop runs until the last window closes;
    # its result is the exit code of the process.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
