"""La fenêtre de l'exemple : quatre aiguilles dessinées par des flèches, et le panneau de commande.

`QClockHandWindow` assemble les pièces de la bibliothèque. Elle crée la
simulation et le moteur, place les aiguilles et le panneau de commande côte à
côte, puis relie le tout. Elle ne contient aucun calcul de simulation.

Dépendances locales : le moteur et son contrat (``simulab/core``), le
panneau de commande (``simulab/widgets``) et la simulation de
l'exemple (``clock_hand``).
"""

from __future__ import annotations

from typing import Final, override

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QCloseEvent, QFont, QFontMetrics
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from ...core import QSimulationEngine, Snapshot, periodForRate
from ...widgets import QSimulationControlPanel
from .clock_hand import MultiClockHand, MultiClockHandState


class QClockHandWindow(QWidget):
    """Fenêtre qui fait tourner quatre aiguilles des secondes avec le moteur de simulation.

    C'est le plus petit usage complet de la bibliothèque : une simulation
    sans Qt (`MultiClockHand`), un moteur qui l'exécute dans son fil
    (`QSimulationEngine`) et un panneau qui pilote ce moteur
    (`QSimulationControlPanel`). La fenêtre possède le moteur : il est son
    enfant Qt, et elle l'arrête à sa fermeture.

    À gauche, un `QLabel` montre les `HandCount` aiguilles (``4``) en
    grand : une flèche par aiguille, `MultiClockHandState.arrows`, en
    `HandPointSize` points (``64``). Le label a une taille fixe, celle des
    flèches les plus larges : la mise en page ne bouge pas quand les
    aiguilles tournent. À droite, le panneau pilote le moteur.

    Le label n'est pas une vue de simulation : un slot de la fenêtre reçoit
    chaque instantané et écrit ses flèches, sans base de vue ni compteur
    d'images. Il en tient pourtant le rôle, et suit donc chaque instantané,
    comme une vue : il montre le mouvement. Son texte ne change que quand
    une aiguille passe d'une flèche à la suivante, et `QLabel.setText` d'un
    texte inchangé ne fait rien. Sa taille fixe, dans les deux sens, évite
    qu'un nouveau texte relance la mise en page de la fenêtre.

    .. rubric:: Les deux sens de la communication

    Le moteur parle à l'interface par ses signaux. Chaque instantané arrive
    par `QSimulationEngine.snapshotReady`, et la fenêtre en affiche les
    flèches. L'interface parle au moteur par ses commandes, ici les
    boutons du panneau. Elle n'appelle jamais la simulation, qui vit dans
    un autre fil.

    See Also:
        `MultiClockHand`, `QSimulationEngine`, `QSimulationControlPanel`.
    """

    TickRate: Final[float] = 100.0
    """La fréquence du tic, en hertz : à la vitesse ×1, un pas de 0,01 s par tic."""
    HandCount: Final[int] = 4
    """Le nombre d'aiguilles de la simulation."""
    HandPointSize: Final[int] = 64
    """La taille des flèches du label, en points."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit la fenêtre, sa simulation et son moteur, à l'arrêt.

        Args:
            parent: Le widget parent, en général aucun.
        """
        super().__init__(parent)
        self.setWindowTitle(self.tr("Clock hands"))

        # -- 1. The simulation and its engine ------------------------------------------------------
        # The simulation is handed to the engine and never called directly again.
        # The window owns the engine: the engine is a child of the window and lives in the GUI thread,
        # while the simulation it runs lives in the engine's own thread.
        self.__engine: QSimulationEngine[MultiClockHand] = QSimulationEngine(
            MultiClockHand(self.HandCount), self)

        # -- 2. The hands and the control panel, side by side --------------------------------------
        # The hands are arrows, one per hand, drawn large.
        font = QFont()
        font.setPointSize(self.HandPointSize)
        self.__handLabel: QLabel = QLabel()
        self.__handLabel.setFont(font)
        self.__handLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # A fixed size in both directions, that of the widest arrows: a new text repaints the label alone, and the
        # layout stays still while the hands turn.
        metrics = QFontMetrics(font)
        widest = max("↑↗→↘↓↙←↖", key=metrics.horizontalAdvance)
        self.__handLabel.setFixedSize(metrics.horizontalAdvance(" ".join([widest] * self.HandCount)),
                                      metrics.height())
        # The panel drives the engine on its own: its buttons and settings need no code here.
        self.__panel: QSimulationControlPanel = QSimulationControlPanel(self.__engine)
        layout = QHBoxLayout(self)
        layout.addWidget(self.__handLabel)
        layout.addWidget(self.__panel)

        # -- 3. The connection ---------------------------------------------------------------------
        # From the engine to the label: a slot of the window writes the arrows of each snapshot.
        self.__engine.snapshotReady.connect(self.__showHand)

        # -- 4. The configuration of the engine ----------------------------------------------------
        # MultiClockHand proposes no configuration (engineConfig), so the engine ticks as fast as possible by
        # default: a paced tick runs the simulation in real time.
        # The delivery keeps its default period, 16 ms, a little less than the interval of a 60 Hz screen.
        self.__engine.setTickPeriod(periodForRate(self.TickRate))

    # ====== API parts ======
    # The parts of the window, for the tests and for code that extends the example.

    def engine(self) -> QSimulationEngine[MultiClockHand]:
        """Le moteur qui exécute la simulation, enfant de la fenêtre."""
        return self.__engine

    def handLabel(self) -> QLabel:
        """Le label qui montre les aiguilles, à gauche du panneau."""
        return self.__handLabel

    def panel(self) -> QSimulationControlPanel:
        """Le panneau de commande du moteur, à droite des aiguilles."""
        return self.__panel

    # ====== events ======

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        # The engine would also stop when the application quits; stopping it here makes it explicit.
        self.__engine.shutdown()
        super().closeEvent(event)

    # ====== private ======

    @Slot(Snapshot)
    def __showHand(self, snapshot: Snapshot[MultiClockHandState]) -> None:
        # The snapshot is a frozen copy: the simulation itself is never read.
        self.__handLabel.setText(snapshot.state.arrows)
