"""Point d'entrée de l'exemple : crée l'application Qt et montre la fenêtre des balles.

Lancement, depuis le dossier qui contient le paquet ``edustem`` : ::

    python -m edustem.pyside6.simulation.examples.bouncing_balls
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .q_bouncing_balls_window import QBouncingBallsWindow


def main() -> int:
    """Lance l'application et rend son code de sortie."""
    # The application exists before the engine:
    # the engine then stops itself when the application quits.
    app = QApplication(sys.argv)
    window = QBouncingBallsWindow()
    window.resize(1000, 640)
    window.show()
    # The event loop runs until the last window closes;
    # its result is the exit code of the process.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
