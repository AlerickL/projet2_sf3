"""Annonce de la fin de chaque exécution d'un programme de l'atelier (notion 5.2).

Plomberie : `runDrawingProgram` (`drawing_sandbox.py`) émet
`RunNotifier.programFinished` après chaque exécution, avec son temps de
calcul, son temps écoulé et son temps de dessin. La barre du temps de calcul
de l'atelier (`QRunTimeBar`) s'y relie, sans que le code affiché de la notion
en dépende.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class QRunNotifier(QObject):
    """Émet les temps de chaque exécution terminée.

    Signaux:
        programFinished(float, float, float): Trois durées, en secondes. Le
            temps de calcul (`time.process_time()`), celui de la limite de
            temps : il dépasse la limite pour un programme interrompu. Le
            temps écoulé de l'exécution (`time.perf_counter()`). Le temps
            passé dans les appels de dessin du peintre, sur la même horloge
            que le temps écoulé, dont il est une part. Les trois valent 0
            pour un programme refusé avant d'être exécuté.
    """

    programFinished = Signal(float, float, float)


# The single notifier, which every run of runDrawingProgram goes through.
RunNotifier = QRunNotifier()
