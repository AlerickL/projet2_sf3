"""Boîte aux lettres entre le fil du moteur et celui de l'interface, sans aucun code Qt.

`SnapshotMailbox` ne fait pas partie du contrat d'une simulation : seul le
moteur s'en sert.

Dépendances locales : le contrat (`simulation_contract`, pour `Snapshot`).
"""

from __future__ import annotations

import threading

from .simulation_contract import Snapshot


class SnapshotMailbox:
    """Boîte à une case entre le fil du moteur et celui de l'interface.

    Le dernier instantané déposé écrase le précédent : l'interface n'est
    jamais inondée d'états périmés. Une seule notification reste en attente
    à la fois : `put` ne demande de prévenir l'interface que si la
    précédente notification a été consommée par `take`. C'est le seul chemin
    des instantanés entre les deux fils, protégé par un seul verrou.
    La notification, elle, est un signal en file : elle ne porte aucune
    donnée et passe par la file d'événements du fil de l'interface.

    Un instantané déposé après une réinitialisation porte une marque. Elle
    survit à l'écrasement : si un instantané plus récent remplace l'état
    réinitialisé avant d'être retiré, il hérite de la marque.
    `take_with_reset` rend l'instantané et la marque ensemble, sous le même
    verrou. Le moteur annonce ainsi la réinitialisation juste avant de
    livrer le premier état qui la suit, jamais après.

    >>> box = SnapshotMailbox()
    >>> box.put(Snapshot(0.0, 0, 0.1, None)), box.put(Snapshot(0.1, 1, 0.1, None))
    (True, False)
    >>> box.take().step_count, box.take()
    (1, None)
    >>> box.put(Snapshot(0.0, 0, 0.1, None), after_reset=True), box.put(Snapshot(0.1, 1, 0.1, None))
    (True, False)
    >>> snapshot, after_reset = box.take_with_reset()
    >>> snapshot.step_count, after_reset, box.take_with_reset()
    (1, True, (None, False))
    """

    def __init__(self) -> None:
        self.__lock: threading.Lock = threading.Lock()
        self.__snapshot: Snapshot | None = None
        self.__pending: bool = False
        self.__after_reset: bool = False

    def put(self, snapshot: Snapshot, *, after_reset: bool = False) -> bool:
        """Dépose un instantané. Retourne vrai si l'interface doit être prévenue.

        Avec *after_reset* vrai, l'instantané est le premier publié après une
        réinitialisation : la boîte garde la marque jusqu'au prochain retrait.
        """
        with self.__lock:
            self.__snapshot = snapshot
            self.__after_reset = self.__after_reset or after_reset
            notify = not self.__pending
            self.__pending = True
        return notify

    def take(self) -> Snapshot | None:
        """Retire l'instantané en attente, ou retourne None s'il n'y a rien de neuf.

        La marque de réinitialisation est retirée avec lui, et perdue.
        """
        return self.take_with_reset()[0]

    def take_with_reset(self) -> tuple[Snapshot | None, bool]:
        """Retire l'instantané en attente et sa marque de réinitialisation.

        Rend ``(None, False)`` s'il n'y a rien de neuf. Le booléen est vrai si
        une réinitialisation a eu lieu depuis le retrait précédent.
        """
        with self.__lock:
            snapshot, self.__snapshot = self.__snapshot, None
            after_reset, self.__after_reset = self.__after_reset, False
            self.__pending = False
        return snapshot, after_reset

    def clear(self) -> None:
        """Vide la boîte sans rien retourner."""
        self.take()
