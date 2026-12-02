"""Onglets de Simulab : un panneau de simulation par onglet, chacun sous son en-tête.

`QSimulationTabWidget` range les panneaux (`QSimulationPanel`) en onglets.
Il ajoute à chacun l'en-tête imposé par l'application, et veille à ce qu'une
seule simulation tourne à la fois.

Dépendances locales : le moteur (`core/q_simulation_engine.py`),
`q_simulation_panel`, la base des panneaux, et `widgets/q_text_label.py`
d'edustem, qui élide le sommaire.
"""

from __future__ import annotations

from typing import Any, override

from PySide6.QtCore import QEvent, Qt, Signal, Slot
from PySide6.QtGui import QIcon, QPalette
from PySide6.QtWidgets import (QBoxLayout, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QPushButton, QTabWidget,
                               QTextBrowser, QVBoxLayout, QWidget)

from ...widgets.q_text_label import QTextLabel
from ..core.q_simulation_engine import QSimulationEngine
from .q_simulation_panel import QSimulationPanel


class QSimulationTabWidget(QTabWidget):
    """Onglets dont chaque page est un panneau de simulation, sous l'en-tête de l'application.

    Un `QTabWidget` ordinaire ignore ce que contiennent ses pages. Ici, chaque
    page est un `QSimulationPanel`, et deux règles s'ajoutent. D'abord,
    chaque panneau reçoit un en-tête : son sommaire, sur une ligne, et un
    bouton « Détails… » qui ouvre sa description. C'est le seul élément que
    l'application impose à l'écran d'un panneau. Ensuite, une seule
    simulation tourne à la fois : quitter un onglet suspend son moteur.

    `addPanel` ajoute un panneau. Le texte de l'onglet est
    `QSimulationPanel.shortTitle`, son infobulle `QSimulationPanel.longTitle`,
    son icône `QSimulationPanel.icon`. Les onglets ne se ferment pas et ne se
    déplacent pas : `panels` les rend dans l'ordre d'ajout.

    .. rubric:: Le panneau courant

    `currentPanel` rend le panneau de l'onglet courant, et non la page qui
    l'enveloppe avec son en-tête. Quand l'onglet courant change, le moteur
    du panneau quitté reçoit `QSimulationEngine.pause` : il s'arrête et
    garde son état, contrairement à `QSimulationPanel.shutdown`. Si ce
    panneau tournait, `panelPaused` l'annonce. Puis `currentPanelChanged`
    annonce le nouveau panneau, qui ne démarre pas de lui-même.

    .. rubric:: L'en-tête

    L'en-tête est un bandeau d'une ligne, sur le fond `QPalette.AlternateBase`,
    avec un filet dessous. Il ne prend que les couleurs de la palette : il
    suit le thème clair ou sombre. Le sommaire, un `QTextLabel`, prend la
    place libre. Il ne force pas la largeur de la fenêtre : un sommaire trop
    long est élidé, et son infobulle montre alors le texte entier.
    « Détails… » ouvre la
    description, en Markdown, dans une fenêtre titrée par
    `QSimulationPanel.longTitle`. `showDetails` fait de même pour le panneau
    courant.

    .. rubric:: Le widget de bord

    `setEdgeWidget` place un widget sur un bord de la page courante, sous la
    barre d'onglets : la fenêtre y met son contrôle du moteur. La barre
    d'onglets reste ainsi en haut, quel que soit le bord. Il n'y a qu'un
    widget de bord pour tous les onglets : à chaque changement d'onglet, il
    passe dans la nouvelle page. En haut, il se place entre les onglets et
    l'en-tête ; à gauche ou à droite, à côté de l'en-tête et du panneau.

    .. rubric:: La barrière de mise en page

    Quand une étiquette d'un panneau change de texte, sa demande de mise en
    page remonte de parent en parent jusqu'aux onglets. Un `QTabWidget` y
    répond toujours de la même façon : il replace sa barre et ses pages,
    puis se redessine en entier. L'onglet entier repart alors à l'écran,
    même si seule l'étiquette a changé. Ici, la demande ne passe que si une
    taille dont dépendent les onglets a changé : la taille conseillée des
    pages, leur taille minimale conseillée, celle de la barre d'onglets ou
    des widgets de coin. Sinon, elle s'arrête aux onglets, et seule
    l'étiquette se redessine. Un panneau qui grandit vraiment, par un widget
    ajouté ou une taille minimale plus grande, passe donc toujours : la
    fenêtre s'agrandit au besoin. Le redimensionnement et le changement de
    style suivent leur propre chemin, sans la barrière. Un changement
    d'onglet n'en a pas besoin : la page montrée prend la place de la
    précédente.

    .. rubric:: La fermeture

    `shutdownAll` arrête le moteur de chaque panneau, pour de bon. La fenêtre
    l'appelle à sa fermeture.

    See Also:
        `QSimulationPanel`, `QSimulationEngine`.
    """

    currentPanelChanged = Signal(QSimulationPanel, arguments=["panel"])
    """Émis quand le panneau courant change, après la suspension du panneau quitté.

    Il n'est jamais émis sans panneau.

    Args:
        panel: Le nouveau panneau courant.
    """
    panelPaused = Signal(QSimulationPanel, arguments=["panel"])
    """Émis quand un changement d'onglet suspend un panneau qui tournait, avant `currentPanelChanged`.

    Le moteur a reçu `QSimulationEngine.pause` ; son état de marche suit
    avec un tour de boucle d'événements de retard.

    Args:
        panel: Le panneau quitté, suspendu.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Construit des onglets vides.

        Args:
            parent: Le parent Qt des onglets.
        """
        super().__init__(parent)
        self.setMovable(False)
        self.setTabsClosable(False)
        self.__frames: list[QSimulationTabWidget._PanelFrame] = []
        self.__currentPanel: QSimulationPanel[Any] | None = None
        self.__edgeWidget: QWidget | None = None
        self.__edge: Qt.Edge = Qt.Edge.BottomEdge
        self.__lastLayoutHints: tuple[Any, ...] | None = None
        self.currentChanged.connect(self.__followCurrentTab)

    # ====== API panneaux ======

    def addPanel(self, panel: QSimulationPanel[Any]) -> int:
        """Ajoute *panel* dans un nouvel onglet, à la fin, sous son en-tête, et rend l'indice de l'onglet.

        Les onglets deviennent les parents du panneau. Le premier panneau
        ajouté devient le panneau courant, et `currentPanelChanged` l'annonce.

        Args:
            panel: Le panneau à ajouter.

        Returns:
            L'indice du nouvel onglet.

        Raises:
            ValueError: *panel* est déjà dans les onglets.
        """
        if panel in self.panels():
            raise ValueError(f"panel {panel.shortTitle()!r} is already in the tabs")
        frame = QSimulationTabWidget._PanelFrame(panel, self)
        frame.detailsRequested.connect(self.showDetails)
        self.__frames.append(frame)
        icon = panel.icon()
        index = self.addTab(frame, icon if icon is not None else QIcon(), panel.shortTitle())
        self.setTabToolTip(index, panel.longTitle())
        return index

    def panels(self) -> list[QSimulationPanel[Any]]:
        """Rend les panneaux, dans l'ordre des onglets."""
        return [frame.panel() for frame in self.__frames]

    def currentPanel(self) -> QSimulationPanel[Any] | None:
        """Le panneau de l'onglet courant, ou ``None`` sans panneau."""
        return self.__currentPanel

    @Slot(QSimulationPanel)
    def setCurrentPanel(self, panel: QSimulationPanel[Any]) -> None:
        """Fait de *panel* le panneau courant.

        Args:
            panel: Un panneau des onglets.

        Raises:
            ValueError: *panel* n'est pas dans les onglets.
        """
        panels = self.panels()
        if panel not in panels:
            raise ValueError("panel is not in the tabs")
        self.setCurrentIndex(panels.index(panel))

    def edgeWidget(self) -> QWidget | None:
        """Le widget placé sur un bord de la page courante, ou ``None``."""
        return self.__edgeWidget

    def edgeWidgetPosition(self) -> Qt.Edge:
        """Le bord de la page où se place le widget de bord.

        Par défaut : `Qt.Edge.BottomEdge`.
        """
        return self.__edge

    def setEdgeWidget(self, widget: QWidget | None, edge: Qt.Edge = Qt.Edge.BottomEdge) -> None:
        """Place *widget* sur le bord *edge* de la page courante, sous la barre d'onglets.

        Les onglets deviennent les parents du widget, qui suit l'onglet
        courant. ``None`` retire le widget de bord actuel, sans le détruire :
        il reste enfant des onglets, caché.

        Args:
            widget: Le widget de bord, ou ``None``.
            edge: Le bord de la page.
        """
        previous = self.__edgeWidget
        for frame in self.__frames:
            frame.setEdgeWidget(None, edge)
        if previous is not None and previous is not widget:
            previous.hide()
        self.__edgeWidget = widget
        self.__edge = edge
        if widget is not None:
            widget.setParent(self)
            self.__placeEdgeWidget()

    @Slot()
    def showDetails(self) -> None:
        """Ouvre la description du panneau courant dans une fenêtre, ou la ramène devant si elle est ouverte.

        Sans panneau, ne fait rien.
        """
        if self.__currentPanel is not None:
            self.__frames[self.currentIndex()].showDetails()

    @Slot()
    def shutdownAll(self) -> None:
        """Arrête pour de bon le moteur de chaque panneau, par `QSimulationPanel.shutdown`."""
        for panel in self.panels():
            panel.shutdown()

    # ====== Events ======

    @override
    def event(self, event: QEvent) -> bool:
        """Traite *event* comme `QTabWidget`, sauf une demande de mise en page qui ne change aucune taille.

        Une `QEvent.Type.LayoutRequest` passe à `QTabWidget` si une taille
        conseillée dont dépendent les onglets a changé depuis la dernière
        qui est passée. Sinon, elle est consommée : rien n'est remis en page
        ni redessiné.
        """
        if event.type() == QEvent.Type.LayoutRequest:
            hints = self.__layoutHints()
            if self.isVisible() and hints == self.__lastLayoutHints:
                event.accept()
                return True
            self.__lastLayoutHints = hints
        return super().event(event)

    # ====== Privé ======

    class _PanelFrame(QWidget):
        """La page d'un onglet : l'en-tête, son filet, puis le panneau, qui prend la place libre."""

        detailsRequested = Signal()

        def __init__(self, panel: QSimulationPanel[Any], parent: QWidget | None = None) -> None:
            super().__init__(parent)
            self.__panel: QSimulationPanel[Any] = panel
            self.__detailsDialog: QDialog | None = None

            band = QFrame()
            band.setAutoFillBackground(True)
            band.setBackgroundRole(QPalette.ColorRole.AlternateBase)
            # Elided on one line, its whole text in the tooltip when elided: a long summary never widens the window.
            self.__summaryLabel: QTextLabel = QTextLabel(panel.summary())
            self.__detailsButton: QPushButton = QPushButton(self.tr("Details…"))
            self.__detailsButton.setToolTip(self.tr("Show the description of this simulation"))
            self.__detailsButton.clicked.connect(self.showDetails)
            row = QHBoxLayout(band)
            row.addWidget(self.__summaryLabel, 1)
            row.addWidget(self.__detailsButton)

            rule = QFrame()
            rule.setFrameShape(QFrame.Shape.HLine)
            rule.setFrameShadow(QFrame.Shadow.Sunken)

            page = QWidget()
            column = QVBoxLayout(page)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            column.addWidget(band)
            column.addWidget(rule)
            column.addWidget(panel, 1)

            # The page first, then the edge widget, if this frame holds it: the direction puts it on its edge.
            self.__outer: QBoxLayout = QBoxLayout(QBoxLayout.Direction.TopToBottom, self)
            self.__outer.setContentsMargins(0, 0, 0, 0)
            self.__outer.setSpacing(0)
            self.__outer.addWidget(page, 1)
            self.__edgeWidget: QWidget | None = None

        def panel(self) -> QSimulationPanel[Any]:
            return self.__panel

        def edgeWidget(self) -> QWidget | None:
            return self.__edgeWidget

        def setEdgeWidget(self, widget: QWidget | None, edge: Qt.Edge) -> None:
            """Place *widget* sur le bord *edge* de la page, ou retire le widget de bord avec ``None``."""
            if self.__edgeWidget is not None and self.__edgeWidget is not widget:
                self.__outer.removeWidget(self.__edgeWidget)
            Direction = QBoxLayout.Direction
            directions = {Qt.Edge.TopEdge: Direction.BottomToTop, Qt.Edge.BottomEdge: Direction.TopToBottom,
                          Qt.Edge.LeftEdge: Direction.RightToLeft, Qt.Edge.RightEdge: Direction.LeftToRight}
            self.__outer.setDirection(directions[edge])
            if widget is not None and widget is not self.__edgeWidget:
                self.__outer.addWidget(widget)
                # A new parent hides a widget: it shows again in its new page.
                widget.show()
            self.__edgeWidget = widget

        def summaryLabel(self) -> QTextLabel:
            return self.__summaryLabel

        def detailsButton(self) -> QPushButton:
            return self.__detailsButton

        def detailsDialog(self) -> QDialog | None:
            return self.__detailsDialog

        @Slot()
        def showDetails(self) -> None:
            if self.__detailsDialog is None:
                self.__detailsDialog = self.__createDetailsDialog()
            self.__detailsDialog.show()
            self.__detailsDialog.raise_()
            self.__detailsDialog.activateWindow()

        def __createDetailsDialog(self) -> QDialog:
            dialog = QDialog(self)
            dialog.setWindowTitle(self.__panel.longTitle())
            browser = QTextBrowser()
            browser.setOpenExternalLinks(True)
            browser.setMarkdown(self.__panel.description())
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            buttons.rejected.connect(dialog.reject)
            layout = QVBoxLayout(dialog)
            layout.addWidget(browser)
            layout.addWidget(buttons)
            dialog.resize(640, 480)
            return dialog

    @Slot(int)
    def __followCurrentTab(self, index: int) -> None:
        panel = self.__frames[index].panel() if 0 <= index < len(self.__frames) else None
        previous = self.__currentPanel
        if panel is previous:
            return
        self.__currentPanel = panel
        if previous is not None and not previous.engine().isShutDown():
            wasRunning = previous.engine().runState() is QSimulationEngine.RunState.Running
            previous.engine().pause()
            if wasRunning:
                self.panelPaused.emit(previous)
        self.__placeEdgeWidget()
        if panel is not None:
            self.currentPanelChanged.emit(panel)

    def __layoutHints(self) -> tuple[Any, ...]:
        # What QTabWidget::setUpLayout() places the bar and the corners by, and what the parent reads of the tabs.
        hints: list[Any] = [self.sizeHint(), self.minimumSizeHint(),
                            self.heightForWidth(self.width()) if self.hasHeightForWidth() else -1]
        bar = self.tabBar()
        hints += [bar.isVisibleTo(self), bar.sizeHint()]
        for corner in (Qt.Corner.TopLeftCorner, Qt.Corner.TopRightCorner):
            widget = self.cornerWidget(corner)
            hints += [widget is not None and widget.isVisible(), widget.sizeHint() if widget is not None else None]
        return tuple(hints)

    def __placeEdgeWidget(self) -> None:
        # The edge widget moves into the current page, out of the one it was in.
        current = self.currentIndex()
        for index, frame in enumerate(self.__frames):
            if index != current and frame.edgeWidget() is not None:
                frame.setEdgeWidget(None, self.__edge)
        if self.__edgeWidget is not None and 0 <= current < len(self.__frames):
            self.__frames[current].setEdgeWidget(self.__edgeWidget, self.__edge)
